"""판정 결과를 data/eval/gold.csv와 비교해 채점한다. gold는 읽기만 한다.

입력 CSV 열: 공고번호, 판정, 근거 (판정은 추천/불가/사람확인)
출력: 화면 + results/score_<이름>.json

- 기준 1: 정답이 불가인데 추천한 수 (판정 30개 중). 목표 2건 이하
- 기준 2: 정답이 추천인 공고 중 추천한 비율. 목표 70% 이상
- 전체 정확도: 판정이 정답과 같은 비율. 판정이 없는 공고는 틀린 것으로 센다

실행: python scripts/score.py results/pred_xxx.csv [--name xxx] [--profile A]
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "data" / "eval" / "gold.csv"
RESULTS = ROOT / "results"
LABELS = ("추천", "불가", "사람확인")


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def score(pred_path, name=None, profile=None, save=True):
    gold = {r["공고번호"]: r for r in read_csv(GOLD) if not profile or r["업종"].startswith(profile)}
    pred = {}
    for r in read_csv(pred_path):
        no = r["공고번호"].strip()
        if no in pred:
            raise ValueError(f"판정 중복: {no}")
        if r["판정"] not in LABELS:
            raise ValueError(f"알 수 없는 판정 {r['판정']!r}: {no}")
        pred[no] = r
    extra = sorted(set(pred) - set(gold))

    confusion = Counter()
    rows = []
    for no, g in gold.items():
        p = pred.get(no, {}).get("판정", "(없음)")
        confusion[(g["정답"], p)] += 1
        rows.append({"공고번호": no, "업종": g["업종"][0], "정답": g["정답"], "판정": p,
                     "맞음": p == g["정답"], "판정 근거": pred.get(no, {}).get("근거", "")})

    n = len(gold)
    gold_rec = [r for r in rows if r["정답"] == "추천"]
    false_rec = sum(r["정답"] == "불가" and r["판정"] == "추천" for r in rows)
    rec_hit = sum(r["판정"] == "추천" for r in gold_rec)
    correct = sum(r["맞음"] for r in rows)
    result = {
        "name": name or Path(pred_path).stem,
        "pred_file": str(Path(pred_path).resolve().relative_to(ROOT)),
        "n": n,
        "기준1_불가인데_추천": false_rec,
        "기준1_통과": false_rec <= 2,
        "기준2_추천_재현율": rec_hit / len(gold_rec),
        "기준2_분자_분모": [rec_hit, len(gold_rec)],
        "기준2_통과": rec_hit / len(gold_rec) >= 0.7,
        "정확도": correct / n,
        "정확도_분자_분모": [correct, n],
        "판정_누락": sum(r["판정"] == "(없음)" for r in rows),
        "gold에_없는_판정": extra,
        "혼동행렬": {f"{g}->{p}": k for (g, p), k in sorted(confusion.items())},
        "틀린_공고": [r for r in rows if not r["맞음"]],
    }
    if save:
        RESULTS.mkdir(exist_ok=True)
        out = RESULTS / f"score_{result['name']}.json"
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def report(r):
    print(f"[{r['name']}] {r['pred_file']}")
    print(f"  기준 1 불가인데 추천: {r['기준1_불가인데_추천']}/{r['n']} ({'통과' if r['기준1_통과'] else '실패'}, 목표 2건 이하)")
    a, b = r["기준2_분자_분모"]
    print(f"  기준 2 추천 재현율: {a}/{b} = {r['기준2_추천_재현율']:.1%} ({'통과' if r['기준2_통과'] else '실패'}, 목표 70%)")
    a, b = r["정확도_분자_분모"]
    print(f"  전체 정확도: {a}/{b} = {r['정확도']:.1%}")
    if r["판정_누락"] or r["gold에_없는_판정"]:
        print(f"  판정 누락 {r['판정_누락']}건, gold에 없는 판정 {len(r['gold에_없는_판정'])}건")
    print("  혼동행렬(정답->판정):", r["혼동행렬"])
    for w in r["틀린_공고"]:
        print(f"    틀림 {w['업종']} {w['공고번호']}: 정답 {w['정답']}, 판정 {w['판정']} | {w['판정 근거']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pred")
    ap.add_argument("--name")
    ap.add_argument("--profile", choices=["A", "B", "C"], help="이 업종 공고만 채점 (업종별 실행용)")
    args = ap.parse_args()
    report(score(args.pred, args.name, args.profile))
