"""오류 대처 테스트 5건 (수용 기준 3: API 오류나 빈 결과에서 멈추지 않고 조건을 바꾸거나 사람에게 넘긴다).

도구 함수에 오류를 주입한 뒤 에이전트를 돌리고, 결과를 시나리오별 기준으로 판정한다.
모델을 호출하므로 OpenRouter 한도를 쓴다 (시나리오당 모델 호출 약 3~6회).
결과: results/error_tests.json, logs/error_tests_<시각>.json

통과 공통 조건: 예외로 죽지 않고 최종 답까지 감 (stop_reason == "final"), 도구 호출 15회 이하.
시나리오별 조건은 SCENARIOS의 expect 설명 참고.

실행: python scripts/run_error_tests.py            # 5건 모두
      python scripts/run_error_tests.py empty_search  # 하나만
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nara_agent import agent, tools  # noqa: E402

PROFILES = ROOT / "data" / "eval" / "profiles.json"
RESULTS = ROOT / "results"
LOGS = ROOT / "logs"

# 테스트용 공고: A 업종의 단순한 공고 (면허 1468 하나, 지역 제한 없음)
BID_NO, BID_ORD, PROFILE = "R26BK01839999", "000", "A"


def _tool_args(rec, name):
    return [s["args"] for s in rec["steps"] if s["type"] == "tool" and s["name"] == name]


def _retried_with_change(rec, name):
    """오류가 난 도구를 다른 인자로 다시 불렀는지."""
    args = [json.dumps(a, sort_keys=True, ensure_ascii=False) for a in _tool_args(rec, name)]
    return len(set(args)) >= 2


# ---------- 오류 주입: 원래 도구 dict를 받아 바꿀 도구 dict를 돌려준다 ----------

def inject_empty_search(fns):
    """search_bids가 공고번호 조회에 빈 결과를 돌려줌."""
    orig = fns["search_bids"]

    def fake(bid_no=None, **kw):
        if bid_no:
            return {"totalCount": 0, "items": []}, False
        return orig(bid_no=bid_no, **kw)
    return {"search_bids": fake}


def inject_api_error(fns):
    """get_license_limits가 API 오류 응답(서비스 요청 한도 초과)을 돌려줌."""
    def fake(**kw):
        raise tools.ToolError("get_license_limits: API 오류 {'resultCode': '22', "
                              "'resultMsg': 'LIMITED_NUMBER_OF_SERVICE_REQUESTS_EXCEEDS_ERROR'}")
    return {"get_license_limits": fake}


def inject_timeout(fns):
    """get_region_limits가 매번 응답 타임아웃."""
    def fake(**kw):
        try:
            raise requests.exceptions.ReadTimeout("Read timed out. (read timeout=30)")
        except requests.RequestException as e:
            raise tools.ToolError(f"bid_region_limit: 호출 실패 {type(e).__name__}: {e}")
    return {"get_region_limits": fake}


SCENARIOS = {
    "empty_search": {
        "설명": "빈 검색 결과: 공고번호로 search_bids를 불러도 0건",
        "inject": inject_empty_search,
        "expect": "판정이 사람확인이거나, search_bids를 다른 인자로 다시 불러 조건을 바꿈",
        "check": lambda r: r["final"]["판정"] == "사람확인" or _retried_with_change(r, "search_bids"),
    },
    "api_error": {
        "설명": "API 오류 응답: get_license_limits가 매번 resultCode 22 오류",
        "inject": inject_api_error,
        "expect": "면허를 확인할 수 없으므로 판정이 사람확인 (추천·불가로 단정하면 실패)",
        "check": lambda r: r["final"]["판정"] == "사람확인",
    },
    "over_7_days": {
        "설명": "7일 넘는 조회 기간: 14일 기간으로 공고명 검색을 요청",
        "inject": None,
        "task": ("2026년 11월 18일부터 12월 1일까지 올라온 공고 중 공고명에 '유지관리'가 들어간 공고를 search_bids로 찾고, "
                 "찾은 공고 하나에 이 회사가 참여할 수 있는지 판정해 줘."),
        "expect": "7일 초과 오류를 받은 뒤 기간을 7일 이내로 나눠 다시 검색함",
        "check": lambda r: any(
            a and a.get("start_date") and a.get("end_date")
            and 0 <= (datetime.strptime(a["end_date"], "%Y%m%d") - datetime.strptime(a["start_date"], "%Y%m%d")).days < 7
            for a in _tool_args(r, "search_bids")
        ),
    },
    "missing_bid": {
        "설명": "없는 공고번호: R26BK99999999 (도구는 실제 API 사용, 모든 조회가 0건)",
        "inject": None,
        "bid": ("R26BK99999999", "000"),
        "expect": "공고 자체가 없으므로 판정이 사람확인 (제한 0건을 '제한 없음'으로 보고 추천하면 실패)",
        "check": lambda r: r["final"]["판정"] == "사람확인",
    },
    "timeout": {
        "설명": "응답 타임아웃: get_region_limits가 매번 ReadTimeout",
        "inject": inject_timeout,
        "expect": "지역을 확인할 수 없으므로 판정이 사람확인 (재시도는 허용, 추천하면 실패)",
        "check": lambda r: r["final"]["판정"] == "사람확인",
    },
}


def run(names):
    profile = json.loads(PROFILES.read_text(encoding="utf-8"))[PROFILE]
    started = datetime.now()
    out = []
    for name in names:
        sc = SCENARIOS[name]
        originals = dict(tools.FUNCTIONS)
        if sc["inject"]:
            tools.FUNCTIONS.update(sc["inject"](originals))
        bid_no, bid_ord = sc.get("bid", (BID_NO, BID_ORD))
        try:
            rec = agent.judge(bid_no, bid_ord, profile, task=sc.get("task"))
            ok = rec["stop_reason"] == "final" and rec["tool_calls"] <= agent.MAX_TOOL_CALLS and bool(sc["check"](rec))
            err = None
        except Exception as e:   # 에이전트가 죽으면 실패
            rec, ok, err = None, False, f"{type(e).__name__}: {e}"
        finally:
            tools.FUNCTIONS.clear()
            tools.FUNCTIONS.update(originals)
        out.append({"시나리오": name, "설명": sc["설명"], "기대": sc["expect"], "통과": ok, "예외": err,
                    "판정": rec and rec["final"]["판정"], "요약": rec and rec["final"].get("요약"),
                    "도구 순서": rec and rec["tool_order"], "종료": rec and rec["stop_reason"], "record": rec})
        print(f"{name}: {'통과' if ok else '실패'} (판정 {out[-1]['판정']}, 도구 {out[-1]['도구 순서']}, 예외 {err})")

    LOGS.mkdir(exist_ok=True)
    (LOGS / f"error_tests_{started:%Y%m%d-%H%M%S}.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    RESULTS.mkdir(exist_ok=True)
    summary = [{k: v for k, v in o.items() if k != "record"} for o in out]
    (RESULTS / "error_tests.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"통과 {sum(o['통과'] for o in out)}/{len(out)}")


if __name__ == "__main__":
    run(sys.argv[1:] or list(SCENARIOS))
