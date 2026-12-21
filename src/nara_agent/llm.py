"""OpenRouter chat completions 클라이언트 + 응답 캐시.

같은 (모델, 메시지, 도구, 온도) 요청은 data/llm_cache/에 저장한 응답을 다시 쓴다.
API 키는 출력하지 않는다.
"""
import hashlib
import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

URL = "https://openrouter.ai/api/v1/chat/completions"
CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "llm_cache"


def model_name():
    m = os.getenv("OPENROUTER_MODEL")
    if not m:
        raise RuntimeError(".env에 OPENROUTER_MODEL을 넣어 주세요.")
    return m


class CacheMiss(RuntimeError):
    """cache_only 모드에서 저장된 응답이 없음."""


def chat(messages, tools, temperature=0.0, use_cache=True, cache_only=False):
    """(assistant message dict, 캐시 사용 여부, usage). cache_only면 모델을 부르지 않고 캐시에 없으면 CacheMiss."""
    payload = {"model": model_name(), "messages": messages, "tools": tools, "temperature": temperature}
    key = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:24]
    path = CACHE_DIR / f"{key}.json"
    if use_cache and path.exists():
        d = json.loads(path.read_text(encoding="utf-8"))
        return d["message"], True, d.get("usage")
    if cache_only:
        raise CacheMiss("저장된 모델 응답이 없음 (재생 모드라 모델을 부르지 않음). 먼저 --no-cache로 한 번 실행하세요.")

    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError(".env에 OPENROUTER_API_KEY를 넣어 주세요.")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "X-Title": "nara-agent"}

    last = None
    for attempt in range(5):
        try:
            r = requests.post(URL, headers=headers, json=payload, timeout=180)
        except requests.RequestException as e:
            last = f"{type(e).__name__}"
        else:
            if r.status_code == 200:
                d = r.json()
                if d.get("choices"):
                    msg = d["choices"][0]["message"]
                    CACHE_DIR.mkdir(parents=True, exist_ok=True)
                    path.write_text(json.dumps({"model": payload["model"], "message": msg, "usage": d.get("usage")},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
                    return msg, False, d.get("usage")
                last = f"choices 없음: {json.dumps(d.get('error', d), ensure_ascii=False)[:300]}"
            elif r.status_code in (429, 500, 502, 503, 504):
                last = f"HTTP {r.status_code}: {r.text[:200]}"
            else:
                raise RuntimeError(f"OpenRouter HTTP {r.status_code}: {r.text[:300]}")
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"OpenRouter 호출 실패: {last}")
