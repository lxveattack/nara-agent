"""회사 프로필 하나로 gold.csv의 해당 업종 공고를 판정한다.

에이전트에게는 공고번호와 프로필만 준다. gold.csv의 정답·근거 열은 읽지 않는다.
결과: results/pred_agent_<프로필>.csv (score.py 입력), logs/agent_<프로필>_<시각>.json (도구 호출 순서와 결과)

실행:
  python run_agent.py --profile A              # A 업종 10건
  python run_agent.py --profile A --limit 1    # 1건만 시험
  python run_agent.py --profile all            # A, B, C 모두 + results/pred_agent.csv
"""
import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from nara_agent import agent, llm  # noqa: E402

GOLD = ROOT / "data" / "eval" / "gold.csv"
PROFILES = ROOT / "data" / "eval" / "profiles.json"
RESULTS = ROOT / "results"
LOGS = ROOT / "logs"


def targets(profile_key):
    """gold.csv에서 공고번호만 읽는다 (정답·근거 열은 쓰지 않음)."""
    with GOLD.open(encoding="utf-8-sig", newline="") as f:
        return [r["공고번호"] for r in csv.DictReader(f) if r["업종"].startswith(profile_key)]


def run(profile_key, limit=None, bid=None, use_cache=True):
    profile = json.loads(PROFILES.read_text(encoding="utf-8"))[profile_key]
    nos = targets(profile_key)
    if bid:
        nos = [n for n in nos if n.startswith(bid)]
    if limit:
        nos = nos[:limit]

    started = datetime.now()
    records = []
    stopped = None
    for no in nos:
        bid_no, bid_ord = no.rsplit("-", 1)
        try:
            rec = agent.judge(bid_no, bid_ord, profile, use_cache=use_cache)
        except RuntimeError as e:   # OpenRouter 429 등이 재시도 후에도 계속되면 멈추고 끝난 건까지 저장
            stopped = f"{no}에서 멈춤: {e}"
            print(stopped)
            break
        rec["공고번호"] = no
        records.append(rec)
        print(f"{no}: {rec['final']['판정']} (도구 {rec['tool_calls']}회 {' > '.join(rec['tool_order'])}, "
              f"인용 불일치 {rec['인용_불일치']}, 종료 {rec['stop_reason']})")

    LOGS.mkdir(exist_ok=True)
    log = LOGS / f"agent_{profile_key}_{started:%Y%m%d-%H%M%S}.json"
    log.write_text(json.dumps({"profile": profile_key, "model": llm.model_name(), "started": started.isoformat(),
                               "finished": datetime.now().isoformat(), "stopped": stopped,
                               "done": len(records), "total": len(nos), "records": records},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"완료 {len(records)}/{len(nos)}건. 로그: {log.relative_to(ROOT)}")

    RESULTS.mkdir(exist_ok=True)
    pred = RESULTS / f"pred_agent_{profile_key}.csv"
    with pred.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["공고번호", "판정", "근거"])
        w.writeheader()
        for rec in records:
            w.writerow({"공고번호": rec["공고번호"], "판정": rec["final"]["판정"], "근거": agent.evidence_text(rec)})
    print(f"판정: {pred.relative_to(ROOT)}")
    return pred


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", required=True, choices=["A", "B", "C", "all"])
    ap.add_argument("--limit", type=int)
    ap.add_argument("--bid", help="이 공고번호로 시작하는 공고만")
    ap.add_argument("--no-cache", action="store_true", help="모델 응답 캐시를 쓰지 않음")
    args = ap.parse_args()

    keys = ["A", "B", "C"] if args.profile == "all" else [args.profile]
    preds = [run(k, args.limit, args.bid, not args.no_cache) for k in keys]
    if args.profile == "all":
        out = RESULTS / "pred_agent.csv"
        rows = []
        for p in preds:
            with p.open(encoding="utf-8-sig", newline="") as f:
                rows += list(csv.DictReader(f))
        with out.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["공고번호", "판정", "근거"])
            w.writeheader()
            w.writerows(rows)
        print(f"전체 판정: {out.relative_to(ROOT)} ({len(rows)}건)")


if __name__ == "__main__":
    main()
