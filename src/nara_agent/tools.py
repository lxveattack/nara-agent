"""에이전트 도구 3개. 모두 api.call()을 쓰므로 응답이 data/raw/에 저장되고, 저장본이 있으면 재사용한다.

도구 결과는 모델에게 JSON 문자열로 보낸다. 근거 인용 검사도 이 문자열을 기준으로 한다.
"""
import json
from datetime import datetime

import requests

from . import api

MAX_DAYS = 7   # 나라장터 API 조회 기간 최대 7일

NOTICE_FIELDS = [
    "bidNtceNo", "bidNtceOrd", "ntceKindNm", "bidNtceNm", "ntceInsttNm", "dminsttNm",
    "srvceDivNm", "cntrctCnclsMthdNm", "bidMethdNm", "bidNtceDt", "bidClseDt", "presmptPrce",
    "bidPrtcptLmtYn", "indstrytyLmtYn", "rgnLmtBidLocplcJdgmBssNm", "cmmnSpldmdMethdNm",
    "cmmnSpldmdCorpRgnLmtYn", "bidNtceDtlUrl",
]

SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_bids",
            "description": (
                "나라장터 용역 입찰공고를 찾는다. bid_no를 주면 그 공고의 기본 정보(공고명, 기관, 계약방법, "
                "마감일, 추정가격, 지역제한 판단기준, 공동수급 방식, 첨부파일명)를 돌려준다. "
                "bid_no 없이 keyword와 기간(start_date, end_date, YYYYMMDD, 최대 7일)을 주면 공고명으로 검색한다. "
                "결과가 없거나 너무 많으면 조건을 바꿔 다시 호출할 수 있다."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "bid_no": {"type": "string", "description": "입찰공고번호, 예: R26BK01866891"},
                    "keyword": {"type": "string", "description": "공고명 검색어"},
                    "start_date": {"type": "string", "description": "검색 시작일 YYYYMMDD"},
                    "end_date": {"type": "string", "description": "검색 종료일 YYYYMMDD (시작일부터 최대 7일)"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_license_limits",
            "description": (
                "공고의 면허(업종) 제한을 조회한다. 각 행의 lcnsLmtNm은 '면허명/업종코드'. "
                "같은 lmtGrpNo 안의 면허는 모두 갖춰야 하고(그리고), 서로 다른 lmtGrpNo 사이는 하나만 충족하면 된다(또는). "
                "permsnIndstrytyList는 그 면허 대신 인정되는 허용업종. 결과가 0건이면 면허 제한이 없다."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "bid_no": {"type": "string", "description": "입찰공고번호"},
                    "bid_ord": {"type": "string", "description": "공고차수, 예: 000"},
                },
                "required": ["bid_no", "bid_ord"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_region_limits",
            "description": (
                "공고의 참가 가능 지역을 조회한다. prtcptPsblRgnNm이 참가 가능 지역(시·도 또는 시·군·구). "
                "결과가 0건이면 지역 제한이 없다. 소재지 판단 기준(본사소재지, 본사또는참여지사소재지)은 "
                "search_bids 결과의 rgnLmtBidLocplcJdgmBssNm에 있고, 비어 있을 수 있다."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "bid_no": {"type": "string", "description": "입찰공고번호"},
                    "bid_ord": {"type": "string", "description": "공고차수, 예: 000"},
                },
                "required": ["bid_no", "bid_ord"],
            },
        },
    },
]


class ToolError(Exception):
    """모델에게 그대로 알려 줄 오류 (잘못된 인자, API 오류 등)."""


def _body(d, name):
    resp = d.get("response")
    if not resp:
        raise ToolError(f"{name}: API 오류 응답 {json.dumps(d, ensure_ascii=False)[:200]}")
    if resp["header"]["resultCode"] != "00":
        raise ToolError(f"{name}: API 오류 {resp['header']}")
    return resp["body"]


def _call(name, **params):
    """api.call() + 저장본 사용 여부."""
    cached = api._cache_path(name, params).exists()
    try:
        return api.call(name, **params), cached
    except (requests.RequestException, RuntimeError) as e:
        raise ToolError(f"{name}: 호출 실패 {type(e).__name__}: {str(e)[:200]}")


def _notice(it):
    out = {k: it.get(k, "") for k in NOTICE_FIELDS}
    out["첨부파일"] = [it[f"ntceSpecFileNm{i}"] for i in range(1, 11) if it.get(f"ntceSpecFileNm{i}")]
    return out


def search_bids(bid_no=None, keyword=None, start_date=None, end_date=None):
    if bid_no:
        d, cached = _call("bid_list_servc", inqryDiv=2, bidNtceNo=bid_no.strip())
        body = _body(d, "search_bids")
        items = body.get("items") or []
        return {"totalCount": body.get("totalCount", 0), "items": [_notice(i) for i in items]}, cached
    if not (keyword and start_date and end_date):
        raise ToolError("search_bids: bid_no 또는 keyword+start_date+end_date가 필요합니다.")
    try:
        bgn, end = datetime.strptime(start_date, "%Y%m%d"), datetime.strptime(end_date, "%Y%m%d")
    except ValueError:
        raise ToolError("search_bids: 날짜는 YYYYMMDD 형식이어야 합니다.")
    if not 0 <= (end - bgn).days < MAX_DAYS:
        raise ToolError(f"search_bids: 조회 기간은 시작일부터 최대 {MAX_DAYS}일입니다. 기간을 나눠 다시 호출하세요.")
    d, cached = _call("bid_search_servc", inqryDiv=1, inqryBgnDt=start_date + "0000",
                      inqryEndDt=end_date + "2359", bidNtceNm=keyword, numOfRows=10)
    body = _body(d, "search_bids")
    items = body.get("items") or []
    return {"totalCount": body.get("totalCount", 0), "items": [_notice(i) for i in items]}, cached


def _limits(name, fields, bid_no, bid_ord):
    d, cached = _call(name, inqryDiv=2, bidNtceNo=bid_no.strip(), bidNtceOrd=bid_ord.strip(), numOfRows=100)
    body = _body(d, name)
    items = [{k: i.get(k, "") for k in fields} for i in (body.get("items") or [])]
    return {"totalCount": body.get("totalCount", 0), "items": items}, cached


def get_license_limits(bid_no, bid_ord):
    return _limits("bid_license_limit", ["bidNtceNo", "bidNtceOrd", "lmtGrpNo", "lmtSno", "lcnsLmtNm",
                                         "permsnIndstrytyList"], bid_no, bid_ord)


def get_region_limits(bid_no, bid_ord):
    return _limits("bid_region_limit", ["bidNtceNo", "bidNtceOrd", "lmtSno", "prtcptPsblRgnNm"], bid_no, bid_ord)


FUNCTIONS = {
    "search_bids": search_bids,
    "get_license_limits": get_license_limits,
    "get_region_limits": get_region_limits,
}


def run_tool(name, args):
    """(모델에게 보낼 결과 문자열, 저장본 사용 여부, 오류 여부)"""
    if name not in FUNCTIONS:
        return json.dumps({"error": f"없는 도구: {name}"}, ensure_ascii=False), False, True
    try:
        result, cached = FUNCTIONS[name](**args)
        return json.dumps(result, ensure_ascii=False), cached, False
    except TypeError as e:
        return json.dumps({"error": f"{name}: 인자 오류 {e}"}, ensure_ascii=False), False, True
    except ToolError as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False), False, True
