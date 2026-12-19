"""나라장터 공공데이터 API 클라이언트.

모든 응답을 data/raw/ 에 저장해 두고, 같은 요청은 저장본을 다시 쓴다.
(API 장애에 대비하고, 같은 조건으로 반복 실험하기 위해서)
"""
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import unquote

import requests
from dotenv import load_dotenv

load_dotenv()

BASE = "https://apis.data.go.kr/1230000"
# 경로 끝 버전 번호는 바뀔 수 있으니 공공데이터포털 상세 페이지의 "요청주소"와 맞춰 보세요.
ENDPOINTS = {
    "bid_list_servc": f"{BASE}/ad/BidPublicInfoService02/getBidPblancListInfoServc02",  # 용역 공고 목록
    "bid_search_servc": f"{BASE}/ad/BidPublicInfoService02/getBidPblancListInfoServcPPSSrch02",  # 용역 공고 조건 검색 (공고명 등)
    "bid_license_limit": f"{BASE}/ad/BidPublicInfoService02/getBidPblancListInfoLicenseLimit02",  # 면허(업종) 제한
    "bid_region_limit": f"{BASE}/ad/BidPublicInfoService02/getBidPblancListInfoPrtcptPsblRgn02",  # 참가가능지역
}

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"


def _cache_path(name: str, params: dict) -> Path:
    key = json.dumps({"name": name, **params}, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]
    return RAW_DIR / f"{name}_{digest}.json"


def call(name: str, use_cache: bool = True, **params) -> dict:
    """API를 호출하고 JSON을 돌려준다. use_cache=True면 저장본을 먼저 찾는다."""
    path = _cache_path(name, params)
    if use_cache and path.exists():
        return json.loads(path.read_text(encoding="utf-8"))

    key = os.getenv("NARA_API_KEY")
    if not key:
        raise RuntimeError(".env 파일에 NARA_API_KEY(Decoding 키)를 넣어 주세요.")
    # Encoding 키(%2B 등)가 들어와도 Decoding 키로 바꾼다. requests가 다시 인코딩하므로
    # Decoding 키는 그대로 두고 Encoding 키만 풀리게 된다 (이중 인코딩 방지).
    key = unquote(key.strip())

    query = {"serviceKey": key, "type": "json", "pageNo": 1, "numOfRows": 10, **params}
    resp = requests.get(ENDPOINTS[name], params=query, timeout=30)
    resp.raise_for_status()
    try:
        data = resp.json()
    except ValueError:
        # 인증 오류 등은 JSON이 아니라 XML로 오는 경우가 있다
        raise RuntimeError(f"JSON이 아닌 응답:\n{resp.text[:500]}")

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data
