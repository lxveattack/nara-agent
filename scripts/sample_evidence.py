"""기준 3 확인용: 최종 에이전트 결과 30건 중 무작위 10건의 인용문과 도구 응답을 나란히 보여 준다.
모델은 호출하지 않는다. 판단은 사람이 한다.

- 표본: seed 고정 random.sample
- 인용문마다 그 도구 응답에서 인용문이 들어 있는 항목(필드: 값)을 찾아 보여 준다
- 30건 모두 상세 조회(면허 제한·참가 가능 지역 조회, 대상 공고번호) 뒤에 판정했는지 로그로 확인한다

실행: python scripts/sample_evidence.py   결과: results/criterion3_sample.md
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261221
N = 10
# 최종 결과에 쓴 실행 로그 (A v1, B v2, C v3)
RUNS = {
    "A": ("v1", ROOT / "logs/agent_A_20261219-190725.json"),
    "B": ("v2", ROOT / "logs/agent_B_20261219-191954.json"),
    "C": ("v3", ROOT / "logs/agent_C_20261221-115801.json"),
}
OUT = ROOT / "results/criterion3_sample.md"


def leaves(obj, path=""):
    """JSON의 (경로, 값) 목록."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from leaves(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        if not obj:
            yield path, obj
        for i, v in enumerate(obj):
            yield from leaves(v, f"{path}[{i}]")
    else:
        yield path, obj


def matches(quote, field, tool, tool_steps):
    """인용문이 나온 도구 응답 부분 (경로: 값)."""
    out = []
    for s in tool_steps:
        if tool and s["name"] != tool:
            continue
        if s["error"]:
            out.append(f"{s['name']} 오류 응답: {s['result'][:150]}")
            continue
        for path, v in leaves(json.loads(s["result"])):
            name = path.split(".")[-1].split("[")[0]
            if quote and isinstance(v, str) and quote in v:
                out.append(f"{s['name']} {path} = {json.dumps(v, ensure_ascii=False)}")
            elif not quote and field and name == field:
                out.append(f"{s['name']} {path} = {json.dumps(v, ensure_ascii=False)}")
    return out or ["(도구 응답에서 찾지 못함)"]


def detail_check(rec):
    """대상 공고번호로 면허 제한·참가 가능 지역 조회가 성공한 뒤 최종 답을 냈는지."""
    ok = {"get_license_limits": False, "get_region_limits": False}
    for s in rec["steps"]:
        if s["type"] == "tool" and s["name"] in ok and not s["error"] and (s["args"] or {}).get("bid_no") == rec["bid_no"]:
            ok[s["name"]] = True
    return all(ok.values()) and rec["stop_reason"] == "final", ok


def main():
    recs = []
    for prof, (ver, path) in RUNS.items():
        for r in json.loads(path.read_text(encoding="utf-8"))["records"]:
            recs.append((prof, ver, r))

    lines = ["# 기준 3 확인용 표본", "",
             f"`scripts/sample_evidence.py` 생성. 최종 결과(A v1, B v2, C v3) {len(recs)}건 중 {N}건, seed {SEED}.",
             "인용문과 그 인용문이 나온 도구 응답 부분을 나란히 보여 준다. 일치 여부 판단은 직접 한다.", "",
             "## 상세 조회 뒤 판정 여부 (30건 전체)", "",
             "| 업종 | 공고 | 버전 | 판정 | 도구 순서 | 종료 | 상세 조회 뒤 판정 |", "|---|---|---|---|---|---|---|"]
    for prof, ver, r in recs:
        ok, _ = detail_check(r)
        lines.append(f"| {prof} | {r['bid_no']}-{r['bid_ord']} | {ver} | {r['final']['판정']} | "
                     f"{' > '.join(r['tool_order'])} | {r['stop_reason']} | {'예' if ok else '아니오'} |")
    n_ok = sum(detail_check(r)[0] for _, _, r in recs)
    lines += ["", f"상세 조회 뒤 판정: {n_ok}/{len(recs)}건", ""]

    random.seed(SEED)
    for i, (prof, ver, r) in enumerate(random.sample(recs, N), 1):
        tool_steps = [s for s in r["steps"] if s["type"] == "tool"]
        f = r["final"]
        lines += [f"## {i}. {prof} {r['bid_no']}-{r['bid_ord']} ({ver})", "",
                  f"- 판정: {f['판정']}", f"- 요약: {f.get('요약', '')}", f"- 추론: {f.get('추론', '')}", "",
                  "| # | 도구 | 에이전트 인용 (필드) | 의미 | 인용 검사 | 도구 응답의 해당 부분 |", "|---|---|---|---|---|---|"]
        checks = r["quote_check"]
        for j, fact in enumerate(f.get("사실") or []):
            fact = fact if isinstance(fact, dict) else {"인용": fact}
            q, field, tool = str(fact.get("인용", "")), fact.get("필드", ""), fact.get("도구", "")
            src = "<br>".join(matches(q, field, tool, tool_steps)).replace("|", "\\|")
            label = (f'"{q}"' if q else '""') + (f" ({field})" if field else "")
            res = checks[j]["결과"] if j < len(checks) else ""
            lines.append(f"| {j + 1} | {tool} | {label.replace('|', chr(92) + '|')} | {fact.get('의미', '')} | {res} | {src} |")
        if not f.get("사실"):
            lines.append(f"| - | - | (인용 없음, 종료 사유 {r['stop_reason']}) | | | |")
        lines.append("")

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
