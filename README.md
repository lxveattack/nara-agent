# 나라장터 입찰공고 매칭 에이전트

Business Agent Design, Fall 2026 · Project 2

## 폴더 구조

```
nara-agent/
├─ src/nara_agent/   에이전트 코드 (api.py: API 클라이언트 + 응답 저장)
├─ scripts/          실행 스크립트 (test_api.py: 키 확인)
├─ data/raw/         API 응답 저장본 (반복 실험용, 깃 제외)
├─ data/eval/        공고 30건 목록, 가상 회사 프로필 3개, 정답 판정
├─ logs/             실행별 도구 호출 로그
└─ tests/            채점·근거 검사 코드
```

## 시작하기

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # 그다음 .env에 Decoding 인증키를 넣기
python scripts/test_api.py
```

`resultCode: 00`과 공고 목록이 나오면 준비가 끝난 것입니다.

## 진행 순서

1. API 키 발급과 호출 테스트
2. 공고 30건 수집 (`data/raw/`)
3. 가상 회사 프로필 3개와 정답 판정 확정 (`data/eval/`). 확정한 뒤에는 고치지 않음
4. 키워드 기준선
5. 에이전트 구현
6. 전체 실행, 채점, 수정 기록
