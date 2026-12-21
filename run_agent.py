"""회사 프로필 하나로 gold.csv의 해당 업종 공고를 판정한다.

에이전트에게는 공고번호와 프로필만 준다. gold.csv의 정답·근거 열은 읽지 않는다.
결과: results/pred_agent_<프로필>.csv (score.py 입력), logs/agent_<프로필>_<시각>.json (도구 호출 순서와 결과)

실행:
  python run_agent.py --profile A              # A 업종 10건
  python run_agent.py --profile A --limit 1    # 1건만 시험
  python run_agent.py --profile all            # A, B, C 모두 + results/pred_agent.csv

시연 (공고 1건, 진행 과정을 터미널에 자세히 출력):
  python run_agent.py --profile B --bid R26BK01866891 --no-cache   # 모델을 새로 호출 (응답은 캐시에 저장)
  python run_agent.py --profile B --bid R26BK01866891 --replay     # 모델 호출 없이 캐시로 재생
--bid나 --limit로 일부만 돌리면 results/pred_agent_<프로필>.csv를 덮어쓰지 않는다 (로그만 저장).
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


def short(v, n=60):
    v = str(v)
    return v if len(v) <= n else v[:n] + "…"


def tool_summary(name, text):
    """도구 결과 한두 줄 요약."""
    d = json.loads(text)
    if "error" in d:
        return [f"오류: {short(d['error'], 100)}"]
    items = d.get("items") or []
    out = [f"{d.get('totalCount', len(items))}건"]
    if name == "search_bids":
        for it in items[:3]:
            out.append(f"{it.get('bidNtceNo')}-{it.get('bidNtceOrd')} {short(it.get('bidNtceNm'), 40)} / {it.get('ntceInsttNm')}")
            if len(items) == 1:
                out.append(f"지역 판단 기준: {it.get('rgnLmtBidLocplcJdgmBssNm') or '(빈 값)'} / 공동수급: {it.get('cmmnSpldmdMethdNm')}")
        if len(items) > 3:
            out.append(f"… 외 {len(items) - 3}건")
    elif name == "get_license_limits":
        groups = {}
        for it in items:
            groups.setdefault(it.get("lmtGrpNo"), []).append(it.get("lcnsLmtNm"))
        out += [f"그룹 {g}: {' 그리고 '.join(v)}" for g, v in sorted(groups.items())] or ["면허 제한 없음"]
    elif name == "get_region_limits":
        out.append(", ".join(it.get("prtcptPsblRgnNm", "") for it in items) if items else "지역 제한 없음")
    return out


def show(rec):
    """시연용: 도구 호출 순서, 결과 요약, 최종 판정과 근거."""
    line = "=" * 70
    print(line)
    print(f"공고 {rec['bid_no']}-{rec['bid_ord']}")
    print(line)
    for s in rec["steps"]:
        if s["type"] == "llm":
            src = "캐시" if s["cached"] else "새 호출"
            if s["tool_calls"]:
                print(f"\n[모델 {s['turn'] + 1}] ({src}) 도구 선택: {', '.join(s['tool_calls'])}")
            else:
                print(f"\n[모델 {s['turn'] + 1}] ({src}) 최종 답 작성")
        else:
            args = ", ".join(f"{k}={v}" for k, v in (s["args"] or {}).items())
            print(f"  {s['n']}. {s['name']}({args})" + ("  [API 저장본]" if s["api_cached"] else ""))
            for t in tool_summary(s["name"], s["result"]):
                print(f"     - {t}")
    f = rec["final"]
    print(f"\n{line}\n판정: {f['판정']}" + (f"   ({rec['규칙_보정']})" if rec.get("규칙_보정") else ""))
    print(f"요약: {f.get('요약', '')}")
    if f.get("추론"):
        print(f"추론: {f['추론']}")
    mark = {"일치": "✓ 일치", "빈 값": "✓ 빈 값 확인", "불일치": "✗ 불일치"}
    if rec["quote_check"]:
        print("근거 (도구 결과 인용, 코드로 확인):")
        for fact, q in zip(f.get("사실") or [], rec["quote_check"]):
            fact = fact if isinstance(fact, dict) else {}
            quote = f'"{q["인용"]}"' if q["인용"] else f'{q["필드"]} = (빈 값)'
            print(f"  [{mark[q['결과']]}] {q['도구'] or '-'}: {quote}  → {fact.get('의미', '')}")
    print(f"도구 {rec['tool_calls']}회, 종료 {rec['stop_reason']}\n{line}")


def run(profile_key, limit=None, bid=None, use_cache=True, cache_only=False, verbose=False):
    profile = json.loads(PROFILES.read_text(encoding="utf-8"))[profile_key]
    nos = targets(profile_key)
    if bid:
        nos = [n for n in nos if n.startswith(bid)]
        if not nos:   # 평가 세트에 없는 공고도 시연할 수 있게 그대로 사용
            nos = [bid if "-" in bid else f"{bid}-000"]
    if limit:
        nos = nos[:limit]

    started = datetime.now()
    records = []
    stopped = None
    for no in nos:
        bid_no, bid_ord = no.rsplit("-", 1)
        try:
            rec = agent.judge(bid_no, bid_ord, profile, use_cache=use_cache, cache_only=cache_only)
        except RuntimeError as e:   # OpenRouter 429 등이 재시도 후에도 계속되면 멈추고 끝난 건까지 저장
            stopped = f"{no}에서 멈춤: {e}"
            print(stopped)
            break
        rec["공고번호"] = no
        records.append(rec)
        if verbose:
            show(rec)
        print(f"{no}: {rec['final']['판정']} (도구 {rec['tool_calls']}회 {' > '.join(rec['tool_order'])}, "
              f"인용 불일치 {rec['인용_불일치']}, 종료 {rec['stop_reason']})")

    LOGS.mkdir(exist_ok=True)
    log = LOGS / f"agent_{profile_key}_{started:%Y%m%d-%H%M%S}.json"
    log.write_text(json.dumps({"profile": profile_key, "model": llm.model_name(), "started": started.isoformat(),
                               "finished": datetime.now().isoformat(), "stopped": stopped,
                               "done": len(records), "total": len(nos), "records": records},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"완료 {len(records)}/{len(nos)}건. 로그: {log.relative_to(ROOT)}")

    if bid or limit:   # 일부만 돌렸으면 전체 결과 파일을 덮어쓰지 않음
        return None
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
    ap.add_argument("--bid", help="이 공고번호로 시작하는 공고만 (평가 세트에 없으면 그 번호 그대로, 차수 기본 000)")
    cache = ap.add_mutually_exclusive_group()
    cache.add_argument("--no-cache", action="store_true", help="모델 응답 캐시를 쓰지 않고 새로 호출 (응답은 캐시에 저장)")
    cache.add_argument("--replay", action="store_true", help="모델을 부르지 않고 캐시된 응답으로만 재생")
    ap.add_argument("--verbose", action="store_true", help="도구 호출 과정과 근거를 자세히 출력 (--bid면 자동)")
    args = ap.parse_args()

    keys = ["A", "B", "C"] if args.profile == "all" else [args.profile]
    verbose = args.verbose or bool(args.bid)
    preds = [run(k, args.limit, args.bid, not args.no_cache, args.replay, verbose) for k in keys]
    if args.profile == "all" and all(preds):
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
