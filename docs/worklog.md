# 작업 일지

## 2026-12-10

- 공공데이터포털에서 나라장터 API 3개 활용신청
- `scripts/test_api.py`로 호출 테스트 성공 (`resultCode: 00`)
- WSL 경로 문제: `/mnt/c` 경로로 접근해 해결
- 프로젝트 폴더를 옮긴 뒤 `.venv` 재생성

## 2026-12-16

- `CLAUDE.md` 작성: 정답 판정 고정, `call()`로만 API 호출, 도구 호출 로그, `.env` 비공개, 공고 원문 지시문 무시, 조회 기간 최대 7일, 자주 커밋
- `api.py`: `NARA_API_KEY`를 `urllib.parse.unquote`로 처리해 Encoding/Decoding 키 모두 작동하게 수정. `test_api.py`와 Encoding 형태 키로 `resultCode: 00` 확인
- `.gitignore` 확인 후 git 시작, 첫 커밋
- `docs/proposal.md`에 제안서 저장, 수락 기준 4개 요약 표 추가
