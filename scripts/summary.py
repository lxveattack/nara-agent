"""지금까지의 결과표를 results/summary.md로 만든다. 모델은 호출하지 않는다.

키워드 기준선, 구조화 규칙 기준선, 에이전트를 업종별·전체로 채점한다.
에이전트 판정 파일은 AGENT_RUNS에서 업종별로 지정한다. 없는 업종은 '진행 중'으로 표시한다.

실행: python scripts/summary.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from score import read_csv, score  # noqa: E402

RESULTS = ROOT / "results"
OUT = RESULTS / "summary.md"

BASELINES = {"키워드 기준선": RESULTS / "pred_keyword.csv", "구조화 규칙 기준선": RESULTS / "pred_rules.csv"}
# 업종별 에이전트 판정 파일과 설명 (None이면 진행 중)
AGENT_RUNS = {
    "A": (RESULTS / "pred_agent_A_v1.csv", "v1 (1차)"),
    "B": (RESULTS / "pred_agent_B.csv", "v2"),
    "C": (RESULTS / "v3" / "pred_agent_C.csv", "v3"),
}
# 비교용으로 함께 싣는 이전 버전 결과 (전체 합계에는 넣지 않음)
AGENT_PREVIOUS = {
    "C": [(RESULTS / "v2" / "pred_agent_C.csv", "v2 (이전)")],
}


def cell(r):
    a, b = r["기준2_분자_분모"]
    c, d = r["정확도_분자_분모"]
    return (f"{r['기준1_불가인데_추천']}", f"{a}/{b} ({r['기준2_추천_재현율']:.0%})", f"{c}/{d} ({r['정확도']:.0%})")


def quote_stats(path):
    rows = read_csv(path)
    return sum(r["근거"].count("[인용 불일치]") for r in rows), sum("[상세 조회 없이 판정]" in r["근거"] for r in rows)


def merged_agent_pred():
    """끝난 업종의 에이전트 판정을 합친 임시 파일."""
    import csv
    rows = []
    for path, _ in AGENT_RUNS.values():
        if path and path.exists():
            rows += read_csv(path)
    tmp = RESULTS / ".pred_agent_partial.csv"
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["공고번호", "판정", "근거"])
        w.writeheader()
        w.writerows(rows)
    return tmp, len(rows)


def main():
    lines = ["# 결과 요약", "", "`scripts/summary.py`가 생성. 정답은 `data/eval/gold.csv` 30건(업종별 10건).", "",
             "- 기준1: 정답이 불가인데 추천한 수 (전체 목표 2건 이하)",
             "- 기준2: 정답이 추천인 공고 중 추천한 비율 (목표 70% 이상)",
             "- 정확도: 판정이 정답과 같은 비율. 기준5는 에이전트 정확도가 키워드 기준선보다 10%p 이상 높은지",
             "- 에이전트 버전: " + ", ".join(f"{k} {nt}" for k, (_, nt) in AGENT_RUNS.items())
             + ". 업종마다 버전이 다르고, 전체 줄은 이 버전들을 합친 결과",
             "- v3는 같은 평가 세트(v2까지의 결과)를 본 뒤 규칙을 고친 버전이라 점수가 낙관적일 수 있음 (`docs/changes.md` 4절)", ""]

    for key in ["A", "B", "C", "전체"]:
        profile = None if key == "전체" else key
        lines += [f"## {key}", "", "| 방식 | 기준1 | 기준2 | 정확도 | 비고 |", "|---|---|---|---|---|"]
        for name, path in BASELINES.items():
            lines.append("| {} | {} | {} | {} | |".format(name, *cell(score(path, profile=profile, save=False))))
        if profile:
            path, note = AGENT_RUNS[key]
            if path and path.exists():
                mis, nodetail = quote_stats(path)
                lines.append("| 에이전트 | {} | {} | {} | {}, 인용 불일치 {}건, 상세 조회 없는 판정 {}건 |".format(
                    *cell(score(path, profile=profile, save=False)), note, mis, nodetail))
            else:
                lines.append(f"| 에이전트 | - | - | - | {note} |")
            for prev, pnote in AGENT_PREVIOUS.get(key, []):
                mis, nodetail = quote_stats(prev)
                lines.append("| 에이전트 | {} | {} | {} | {}, 인용 불일치 {}건, 상세 조회 없는 판정 {}건 |".format(
                    *cell(score(prev, profile=profile, save=False)), pnote, mis, nodetail))
        else:
            tmp, n = merged_agent_pred()
            done = [k for k, (p, _) in AGENT_RUNS.items() if p and p.exists()]
            if len(done) == 3:
                notes = ", ".join(f"{k} {nt}" for k, (_, nt) in AGENT_RUNS.items())
                lines.append("| 에이전트 | {} | {} | {} | {} |".format(*cell(score(tmp, save=False)), notes))
            else:
                r = score(tmp, save=False)
                answered = [x for x in r["틀린_공고"] if x["판정"] != "(없음)"]
                correct = n - len(answered)
                lines.append(f"| 에이전트 | - | - | - | 진행 중 ({'+'.join(done)} {n}건 끝남: 불가인데 추천 "
                             f"{r['기준1_불가인데_추천']}, 정확도 {correct}/{n}) |")
            tmp.unlink()
        lines.append("")

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
