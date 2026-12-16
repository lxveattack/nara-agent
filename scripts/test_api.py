"""API 키가 작동하는지 확인하는 스크립트.

실행: python scripts/test_api.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nara_agent.api import call  # noqa: E402

data = call(
    "bid_list_servc",
    use_cache=False,
    numOfRows=5,
    inqryDiv=1,                 # 1 = 공고게시일시 기준
    inqryBgnDt="202612090000",  # YYYYMMDDHHMM, 기간은 최대 7일
    inqryEndDt="202612092359",
)

header = data.get("response", {}).get("header", {})
print("resultCode:", header.get("resultCode"), header.get("resultMsg"))

items = data.get("response", {}).get("body", {}).get("items") or []
for it in items:
    print("-", it.get("bidNtceNo"), it.get("bidNtceNm"))
