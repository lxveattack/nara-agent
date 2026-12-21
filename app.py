"""시연용 웹 화면 (Streamlit). 회사 프로필과 공고번호를 고르면 에이전트로 판정한다.

기본은 replay 모드: 모델을 부르지 않고 캐시된 응답으로만 재생한다 (캐시가 없으면 멈춤).
'실시간 실행'을 켜면 모델을 새로 호출한다 (OpenRouter 무료 한도 사용).
실행할 때마다 기록을 logs/app_<프로필>_<시각>.json에 남긴다.

실행: streamlit run app.py
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import run_agent  # noqa: E402
from nara_agent import agent, llm  # noqa: E402

MARK = {"일치": "✓ 일치", "빈 값": "✓ 빈 값 확인", "불일치": "✗ 불일치"}

st.set_page_config(page_title="나라장터 입찰공고 매칭 에이전트", layout="wide")
st.title("나라장터 입찰공고 매칭 에이전트")

profiles = json.loads(run_agent.PROFILES.read_text(encoding="utf-8"))
key = st.selectbox("회사 프로필", list(profiles), format_func=lambda k: f"{k}: {profiles[k]['업종']}")
profile = profiles[key]
st.caption(f"보유 면허: {', '.join(m['코드'] + ' ' + m['이름'] for m in profile['보유 면허'])} · "
           f"본사: {profile['본사 소재지']} · 지사: {profile.get('지사', '-')}")

bid = st.selectbox("공고번호 (평가 세트)", run_agent.targets(key))
live = st.checkbox("실시간 실행 (모델을 새로 호출, 무료 한도 사용)", value=False)

if st.button("판정 실행", type="primary"):
    bid_no, bid_ord = bid.rsplit("-", 1)
    mode = "실시간" if live else "replay"
    try:
        with st.spinner(f"{mode} 실행 중..."):
            rec = agent.judge(bid_no, bid_ord, profile, use_cache=not live, cache_only=not live)
    except llm.CacheMiss:
        st.error("저장된 모델 응답이 없어 재생할 수 없습니다. '실시간 실행'을 켜거나 "
                 f"`python run_agent.py --profile {key} --bid {bid_no} --no-cache`로 먼저 실행하세요.")
        st.stop()
    except RuntimeError as e:
        st.error(f"실행 실패: {e}")
        st.stop()

    run_agent.LOGS.mkdir(exist_ok=True)
    (run_agent.LOGS / f"app_{key}_{datetime.now():%Y%m%d-%H%M%S}.json").write_text(
        json.dumps({"profile": key, "mode": mode, "model": llm.model_name(), "record": rec},
                   ensure_ascii=False, indent=1), encoding="utf-8")

    st.subheader("도구 호출 순서")
    st.write(" → ".join(rec["tool_order"]) or "(없음)")
    for s in rec["steps"]:
        if s["type"] != "tool":
            continue
        args = ", ".join(f"{k}={v}" for k, v in (s["args"] or {}).items())
        with st.container(border=True):
            st.markdown(f"**{s['n']}. {s['name']}**({args})")
            for t in run_agent.tool_summary(s["name"], s["result"]):
                st.markdown(f"- {t}")

    f = rec["final"]
    st.subheader("최종 판정")
    color = {"추천": "green", "불가": "red", "사람확인": "orange"}[f["판정"]]
    st.markdown(f"### :{color}[{f['판정']}]")
    st.write(f.get("요약", ""))
    if rec.get("규칙_보정"):
        st.warning(rec["규칙_보정"])

    st.subheader("근거 인용 (코드로 검사)")
    rows = []
    for fact, q in zip(f.get("사실") or [], rec["quote_check"]):
        fact = fact if isinstance(fact, dict) else {}
        rows.append({"검사": MARK[q["결과"]], "도구": q["도구"] or "-",
                     "인용": q["인용"] if q["인용"] else f"{q['필드']} = (빈 값)", "의미": fact.get("의미", "")})
    if rows:
        st.table(rows)
    else:
        st.write(f"(인용 없음, 종료 사유 {rec['stop_reason']})")
