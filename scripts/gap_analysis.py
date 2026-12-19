"""면허 갭 분석: 회사마다 면허 하나를 추가하면 '불가'가 '추천'으로 바뀌는 공고가 몇 건인지.

대상: data/eval/labeling_sheet.csv 60건 중 그 회사 업종의 공고이면서 사람 판정(정답)이 '불가'인 공고.
방법: 공고에 나온 면허 코드마다 프로필 보유 면허에 그 코드 하나를 더한 뒤, 구조화 규칙
(scripts/baselines.py의 rule_judge)으로 다시 판정한다. 모델은 호출하지 않는다.
결과: results/gap_analysis.md

실행: python scripts/gap_analysis.py
"""
import contextlib
import copy
import csv
import io
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

import collect_candidates as cc  # noqa: E402
from baselines import code_of, rule_judge  # noqa: E402

SHEET = ROOT / "data" / "eval" / "labeling_sheet.csv"
PROFILES = ROOT / "data" / "eval" / "profiles.json"
OUT = ROOT / "results" / "gap_analysis.md"


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        notices, licenses, regions = cc.load()
    profiles = json.loads(PROFILES.read_text(encoding="utf-8"))
    with SHEET.open(encoding="utf-8-sig", newline="") as f:
        sheet = list(csv.DictReader(f))

    lines = ["# 면허 갭 분석", "",
             "`scripts/gap_analysis.py`가 생성. `labeling_sheet.csv` 60건 중 회사 업종 공고(회사별 20건)에서 "
             "정답이 '불가'인 공고를 대상으로, 면허 하나를 추가했을 때 구조화 규칙 판정이 '추천'으로 바뀌는 공고 수.",
             "지역 제한 때문에 불가인 공고는 면허를 추가해도 바뀌지 않는다. 면허 추가 전후로 규칙 판정이 바뀐 경우만 세며, "
             "바뀐 결과가 '사람확인'인 공고(공동수급 가능, 지역 판단 기준 없음 등)는 따로 센다.", ""]

    for key, prof in profiles.items():
        rows = [r for r in sheet if r["업종"].startswith(key)]
        denied = [r for r in rows if r["정답"] == "불가"]
        held = {x["코드"] for x in prof["보유 면허"]}

        def judge_with(r, extra):
            no, ord_ = r["공고번호"].rsplit("-", 1)
            p = copy.deepcopy(prof)
            if extra:
                p["보유 면허"].append({"코드": extra, "이름": ""})
            return rule_judge(notices[no], licenses.get((no, ord_), []), regions.get((no, ord_), []), p)[0]

        names = {}
        for r in denied:
            no, ord_ = r["공고번호"].rsplit("-", 1)
            for x in licenses.get((no, ord_), []):
                names[code_of(x["lcnsLmtNm"])] = x["lcnsLmtNm"].rsplit("/", 1)[0]

        base = {r["공고번호"]: judge_with(r, None) for r in denied}   # 면허 추가 전 규칙 판정
        to_rec, to_human = defaultdict(list), defaultdict(list)
        for code in sorted(set(names) - held):
            for r in denied:
                after = judge_with(r, code)
                if after == base[r["공고번호"]]:
                    continue                     # 판정이 바뀐 경우만 센다
                if after == "추천":
                    to_rec[code].append(r["공고번호"])
                elif after == "사람확인":
                    to_human[code].append(r["공고번호"])
        fixed_any = {n for v in to_rec.values() for n in v}
        region_only = [r for r in denied if r["공고번호"] not in fixed_any]

        lines += [f"## {key}: {prof['업종']} (보유 {', '.join(sorted(held))}, 본사 {prof['본사 소재지']})", "",
                  f"회사 업종 공고 {len(rows)}건 중 정답 불가 {len(denied)}건. "
                  f"면허 하나로 추천이 되는 공고 {len(fixed_any)}건, 어떤 면허 하나로도 추천이 안 되는 공고 {len(region_only)}건.", "",
                  "| 추가 면허 | 불가 → 추천 | 불가 → 사람확인 | 추천으로 바뀌는 공고 |", "|---|---|---|---|"]
        ranked = sorted(set(to_rec) | set(to_human), key=lambda c: (-len(to_rec[c]), -len(to_human[c]), c))
        for code in ranked:
            lines.append(f"| {names[code]}/{code} | {len(to_rec[code])} | {len(to_human[code])} | "
                         f"{', '.join(to_rec[code]) or '-'} |")
        if not ranked:
            lines.append("| (없음) | 0 | 0 | - |")
        lines.append("")

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
