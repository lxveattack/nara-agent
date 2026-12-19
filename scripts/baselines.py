"""두 기준선을 돌려 results/에 판정 CSV와 점수를 저장한다.

1. 키워드 기준선: 공고명에 회사 업종 키워드가 있으면 추천, 없으면 불가.
   키워드는 profiles.json의 '업종'을 '·'와 공백으로 나눈 단어 (예: IT, 유지관리, 소프트웨어).
2. 구조화 규칙 기준선: docs/labeling_rules.md 규칙을 API의 면허 제한·참가가능지역 필드에 적용.
   - 면허: 같은 lmtGrpNo 안은 '그리고', 그룹 사이는 '또는'. 프로필 '보유 면허'에 없는 코드는 미보유로 본다.
     허용업종(permsnIndstrytyList)에 있는 코드를 보유해도 그 면허를 충족한 것으로 본다.
   - 지역: 참가가능지역이 없으면 제한 없음. 시·도 단위 제한은 회사 시·도, 시·군 단위 제한은 회사 시·군이
     있어야 포함. 프로필 A(서울특별시)는 서울 안의 구 단위 제한을 서울 전체로 본다.
   - 판정 순서:
     1) 어떤 면허 그룹도 충족 못 함 -> 불가 (단, 공동수급 허용이고 그룹 일부를 보유하면 사람확인)
     2) 지역 제한에 회사 소재지가 없음 -> 불가
     3) 지역 제한에 소재지가 있으나 판단 기준(rgnLmtBidLocplcJdgmBssNm)이 없음 -> 사람확인
     4) 나머지 -> 추천

공고 정보는 저장본(data/raw/)에서 읽는다. data/eval/ 파일은 읽기만 한다.

실행: python scripts/baselines.py
"""
import contextlib
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

import collect_candidates as cc  # noqa: E402
from score import RESULTS, read_csv, report, score  # noqa: E402

GOLD = ROOT / "data" / "eval" / "gold.csv"
PROFILES = ROOT / "data" / "eval" / "profiles.json"


def code_of(text):
    return text.rsplit("/", 1)[-1].strip()


def keyword_judge(it, prof):
    words = [w for w in re.split(r"[·\s]+", prof["업종"]) if w]
    hit = [w for w in words if w in it["bidNtceNm"]]
    if hit:
        return "추천", f"공고명에 업종 키워드 {', '.join(hit)} 있음"
    return "불가", f"공고명에 업종 키워드({', '.join(words)}) 없음"


def license_check(lic, held):
    """(충족 그룹 번호 또는 None, 일부만 보유한 그룹이 있는지, 설명)"""
    if not lic:
        return "없음", False, "면허 제한 없음"
    groups = {}
    for x in lic:
        ok_codes = {code_of(x["lcnsLmtNm"])} | set(re.findall(r"/(\w+)\]", x.get("permsnIndstrytyList", "")))
        groups.setdefault(x["lmtGrpNo"], []).append((code_of(x["lcnsLmtNm"]), bool(ok_codes & held)))
    partial = False
    for g, items in sorted(groups.items()):
        if all(ok for _, ok in items):
            return g, False, f"면허 그룹{g}({'+'.join(c for c, _ in items)}) 충족"
        partial |= any(ok for _, ok in items)
    need = " 또는 ".join("+".join(c for c, _ in items) for _, items in sorted(groups.items()))
    return None, partial, f"면허 미충족 (필요: {need})"


def region_check(it, rgn, prof):
    """(소재지 포함 여부 또는 None=제한 없음, 설명)"""
    if not rgn:
        return None, "지역 제한 없음"
    loc = prof["본사 소재지"].split()
    sido, sigun = loc[0], (loc[1] if len(loc) > 1 else None)
    names = sorted({x["prtcptPsblRgnNm"].strip() for x in rgn})
    for name in names:
        parts = name.split()
        if parts[0] != sido:
            continue
        if len(parts) == 1:
            return True, f"지역 제한 {', '.join(names)}에 소재지 포함"
        if sigun is None and sido == "서울특별시":   # A: 서울 안의 구 단위 제한은 없다고 봄
            return True, f"지역 제한 {', '.join(names)}에 소재지 포함 (서울 구 단위)"
        if sigun is not None and parts[1] == sigun:
            return True, f"지역 제한 {', '.join(names)}에 소재지 포함"
    return False, f"지역 제한 {', '.join(names)}에 소재지({prof['본사 소재지']}) 없음"


def rule_judge(it, lic, rgn, prof):
    held = {x["코드"] for x in prof["보유 면허"]}
    grp, partial, lic_msg = license_check(lic, held)
    joint_ok = "불허" not in it.get("cmmnSpldmdMethdNm", "")
    if grp is None:
        if partial and joint_ok:
            return "사람확인", f"{lic_msg}, 그룹 일부 보유·공동수급 허용({it['cmmnSpldmdMethdNm']})"
        return "불가", lic_msg
    inside, rgn_msg = region_check(it, rgn, prof)
    if inside is False:
        return "불가", f"{lic_msg}, {rgn_msg}"
    if inside and not it.get("rgnLmtBidLocplcJdgmBssNm"):
        return "사람확인", f"{lic_msg}, {rgn_msg}, 지역 판단 기준 없음(원문 확인)"
    return "추천", f"{lic_msg}, {rgn_msg}"


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        notices, licenses, regions = cc.load()
    profiles = json.loads(PROFILES.read_text(encoding="utf-8"))
    gold = read_csv(GOLD)

    preds = {"keyword": [], "rules": []}
    for g in gold:
        no, ord_ = g["공고번호"].rsplit("-", 1)
        it = notices[no]
        prof = profiles[g["업종"][0]]
        key = (no, ord_)
        for name, (label, why) in (
            ("keyword", keyword_judge(it, prof)),
            ("rules", rule_judge(it, licenses.get(key, []), regions.get(key, []), prof)),
        ):
            preds[name].append({"공고번호": g["공고번호"], "판정": label, "근거": why})

    RESULTS.mkdir(exist_ok=True)
    scores = []
    for name, rows in preds.items():
        path = RESULTS / f"pred_{name}.csv"
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["공고번호", "판정", "근거"])
            w.writeheader()
            w.writerows(rows)
        r = score(path, name)
        report(r)
        print()
        scores.append(r)

    lines = ["| 방식 | 기준1 불가인데 추천 (≤2) | 기준2 추천 재현율 (≥70%) | 전체 정확도 |", "|---|---|---|---|"]
    label = {"keyword": "키워드 기준선", "rules": "구조화 규칙 기준선"}
    for r in scores:
        a, b = r["기준2_분자_분모"]
        c, d = r["정확도_분자_분모"]
        lines.append(f"| {label[r['name']]} | {r['기준1_불가인데_추천']}/{r['n']} | {a}/{b} ({r['기준2_추천_재현율']:.0%}) | {c}/{d} ({r['정확도']:.1%}) |")
    table = "\n".join(lines)
    (RESULTS / "baselines.md").write_text("# 기준선 점수\n\n`scripts/baselines.py`가 생성.\n\n" + table + "\n", encoding="utf-8")
    print(table)


if __name__ == "__main__":
    main()
