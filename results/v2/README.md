# v2 시점 결과 보존 (2026-12-20)

에이전트 v3 수정 전 결과. 같은 평가 세트(gold 30건)로 채점.

| 파일 | 내용 |
|---|---|
| pred_agent_A_v1.csv, score_agent_A_v1.json | A, 에이전트 v1 (정확도 9/10) |
| pred_agent_B.csv, score_agent_B.json | B, 에이전트 v2 (정확도 8/10) |
| pred_agent_C.csv, score_agent_C.json | C, 에이전트 v2 (정확도 7/10) |
| summary.md | 키워드 / 구조화 규칙 / 에이전트 결과표 (에이전트 전체 24/30) |
| error_tests.json | 오류 테스트 5건, 에이전트 v2 (통과 4/5, empty_search 실패) |

로그: `logs/agent_A_20261219-190725.json`, `logs/agent_B_20261219-191954.json`, `logs/agent_C_20261220-172340.json`, `logs/error_tests_20261220-181040.json` (logs/는 커밋하지 않음)
