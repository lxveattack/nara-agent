"""정답 판정용 시트와 업종별 요약 만들기.

data/eval/candidates.csv의 공고마다 면허 제한, 참가 가능 지역, 지역 판단 기준, 추정가격,
마감일, 원문 링크를 저장본(data/raw/)에서 다시 읽어 data/eval/labeling_sheet.csv로 저장한다.
'정답', '근거' 열은 비워 둔다 (사람이 직접 판정).
업종별 면허·지역 요약은 docs/candidate_stats.md로 저장한다.

해석 규칙 (docs/worklog.md 2026-12-16 참고):
- 면허 제한: 같은 lmtGrpNo 안은 '그리고', 그룹 사이는 '또는'
- 참가가능지역 행이 없으면 '제한 없음'
- 소재지 판단 기준(rgnLmtBidLocplcJdgmBssNm)은 수의계약에만 채워진다. 지역 행은 있는데
  기준이 비어 있으면 '기준 정보 없음(원문 확인)'

실행: python scripts/make_labeling_sheet.py
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

import collect_candidates as cc  # noqa: E402

CANDIDATES = ROOT / "data" / "eval" / "candidates.csv"
SHEET = ROOT / "data" / "eval" / "labeling_sheet.csv"
STATS = ROOT / "docs" / "candidate_stats.md"


def license_text(lic, with_permitted=True):
    groups = defaultdict(list)
    for x in sorted(lic, key=lambda x: (int(x["lmtGrpNo"] or 0), int(x["lmtSno"] or 0))):
        t = x["lcnsLmtNm"]
        if with_permitted and x.get("permsnIndstrytyList"):
            t += f" (허용업종: {x['permsnIndstrytyList']})"
        groups[x["lmtGrpNo"]].append(t)
    parts = [" 그리고 ".join(v) for v in groups.values()]
    if len(parts) > 1:
        parts = [f"({p})" for p in parts]
    return " 또는 ".join(parts)


def region_info(it, rgn):
    names = ", ".join(sorted({x["prtcptPsblRgnNm"] for x in rgn}))
    basis = it.get("rgnLmtBidLocplcJdgmBssNm", "")
    if not rgn:
        kind = "제한 없음"
    elif basis:
        kind = "제한 있음"
    else:
        kind = "제한 있음 (판단 기준 정보 없음, 원문 확인)"
    return names, basis, kind


def sido(name):
    return name.split()[0] if name else name


def main():
    notices, licenses, regions = cc.load()
    key_of = lambda it: (it["bidNtceNo"], it["bidNtceOrd"])  # noqa: E731

    rows = []
    for c in csv.DictReader(CANDIDATES.open(encoding="utf-8-sig")):
        no, ord_ = c["공고번호"].rsplit("-", 1)
        it = notices[no]
        assert it["bidNtceOrd"] == ord_, c["공고번호"]
        lic, rgn = licenses.get(key_of(it), []), regions.get(key_of(it), [])
        names, basis, kind = region_info(it, rgn)
        rows.append({
            "업종": c["업종"],
            "공고번호": c["공고번호"],
            "공고명": c["공고명"],
            "공고기관": c["공고기관"],
            "면허 제한": license_text(lic) or "없음",
            "참가 가능 지역": names,
            "지역 판단 기준": basis,
            "지역 제한 구분": kind,
            "추정가격": it.get("presmptPrce", ""),
            "마감일": it.get("bidClseDt", ""),
            "공고 원문 링크": it.get("bidNtceDtlUrl") or it.get("bidNtceUrl", ""),
            "정답": "",
            "근거": "",
        })
    with SHEET.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"저장: {SHEET.relative_to(ROOT)} ({len(rows)}건)")
    print("지역 제한 구분:", Counter(r["지역 제한 구분"] for r in rows))

    # 업종별 요약: 후보 풀 전체(분류 + 자격·지역 정보 있음) 기준
    pool = defaultdict(list)
    for it in notices.values():
        cat = cc.classify(it["bidNtceNm"])
        lic, rgn = licenses.get(key_of(it), []), regions.get(key_of(it), [])
        if cat and (lic or rgn or it.get("rgnLmtBidLocplcJdgmBssNm") or it.get("bidPrtcptLmtYn") == "Y"):
            pool[cat].append((it, lic, rgn))

    lines = ["# 후보 풀 업종별 요약", "",
             "`scripts/make_labeling_sheet.py`가 생성. 2026-11-18~12-15 용역 공고 중 업종 분류된 후보 풀 기준 (재공고 중복 미제거라 candidates 풀 수보다 조금 많음).",
             "면허는 그 면허를 요구한 공고 수(어느 그룹에든 포함되면 1건). 지역은 참가가능지역의 시·도 기준.", ""]
    for cat, (label, _) in cc.CATEGORIES.items():
        items = pool[cat]
        n = len(items)
        lic_cnt = Counter()
        for _, lic, _ in items:
            lic_cnt.update({x["lcnsLmtNm"] for x in lic})
        no_lic = sum(not lic for _, lic, _ in items)
        rgn_cnt = Counter()
        for _, _, rgn in items:
            rgn_cnt.update({sido(x["prtcptPsblRgnNm"]) for x in rgn})
        no_rgn = sum(not rgn for _, _, rgn in items)
        prices = sorted(int(it["presmptPrce"]) for it, _, _ in items if it.get("presmptPrce", "").isdigit())
        median = prices[len(prices) // 2] if prices else 0

        lines += [f"## {cat}: {label} (후보 풀 {n}건)", "", "| 순위 | 면허 | 공고 수 | 비율 |", "|---|---|---|---|"]
        lines += [f"| {i} | {name} | {k} | {k / n:.0%} |" for i, (name, k) in enumerate(lic_cnt.most_common(5), 1)]
        lines += [f"", f"면허 제한 없음: {no_lic}건 ({no_lic / n:.0%})", "",
                  f"지역 제한 없음: {no_rgn}건 ({no_rgn / n:.0%}). 제한 있는 공고의 시·도 상위:", ""]
        lines += ["| 시·도 | 공고 수 |", "|---|---|"]
        lines += [f"| {r} | {k} |" for r, k in rgn_cnt.most_common(8)]
        lines += ["", f"추정가격 중앙값: {median:,}원", ""]
    STATS.write_text("\n".join(lines), encoding="utf-8")
    print(f"저장: {STATS.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
