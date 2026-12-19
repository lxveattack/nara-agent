# 나라장터 입찰공고 매칭 에이전트

Business Agent Design, Fall 2026 · Project 2

## 목적과 사용자

공공조달은 중소기업에게 진입 장벽이 높다. 매일 올라오는 나라장터 공고를 확인하고 자격 요건까지 따져볼 전담 인력이 없기 때문이다. 이 에이전트는 회사 프로필을 받아 공고마다 참여 가능 여부를 '추천', '불가', '사람 확인' 중 하나로 판정하고, API로 확인한 사실과 추론을 나눠 원문 인용과 함께 보여 준다. 애매한 공고는 억지로 판정하지 않고 사람에게 넘긴다.

- 주 사용자: 소규모 기업의 대표나 영업 담당자
- 조회만 하며 입찰 신청 같은 행동은 하지 않는다
- 제안서 원문: [docs/proposal.md](docs/proposal.md), 이후 바뀐 계획: [docs/changes.md](docs/changes.md)

## 실행 방법

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # NARA_API_KEY, OPENROUTER_API_KEY, OPENROUTER_MODEL 입력
python scripts/test_api.py         # resultCode 00이면 나라장터 키 정상
```

| 작업 | 명령 | 결과 |
|---|---|---|
| 공고 후보 수집 | `python scripts/collect_candidates.py` | `data/eval/candidates.csv` |
| 판정용 시트 | `python scripts/make_labeling_sheet.py` | `data/eval/labeling_sheet.csv` |
| 평가용 30건 선택 | `python scripts/make_gold.py` | `data/eval/gold.csv` |
| 기준선 2개 | `python scripts/baselines.py` | `results/pred_keyword.csv`, `results/pred_rules.csv` |
| 에이전트 실행 | `python run_agent.py --profile A` (A/B/C/all) | `results/pred_agent_<프로필>.csv`, `logs/agent_*.json` |
| 채점 | `python scripts/score.py <판정.csv> [--profile A]` | `results/score_<이름>.json` |
| 오류 테스트 5건 | `python scripts/run_error_tests.py` | `results/error_tests.json` |
| 면허 갭 분석 | `python scripts/gap_analysis.py` | `results/gap_analysis.md` |
| 결과표 | `python scripts/summary.py` | `results/summary.md` |

```
nara-agent/
├─ run_agent.py      에이전트 실행
├─ src/nara_agent/   api.py(API 호출·응답 저장), tools.py(도구 3개), agent.py(도구 호출 루프), llm.py(OpenRouter·응답 캐시)
├─ scripts/          수집, 정답 시트, 기준선, 채점, 오류 테스트, 갭 분석
├─ data/raw/         API 응답 저장본 (깃 제외)
├─ data/llm_cache/   모델 응답 캐시 (깃 제외)
├─ data/eval/        후보, 회사 프로필 3개, 정답 판정 (확정 후 수정 금지)
├─ results/          판정 결과, 점수, 요약
├─ logs/             실행별 도구 호출 로그 (깃 제외)
└─ docs/             제안서, 변경 사항, 판정 규칙, 작업 일지
```

## 수용 기준별 결과

정답: `data/eval/gold.csv` 30건 (업종별 10건). 업종별 상세: [results/summary.md](results/summary.md)

| 수용 기준 | 목표 | 결과 |
|---|---|---|
| 1. 참여할 수 없는 공고 추천 | 30건 중 2건 이하 | |
| 2. 상세 조회 뒤 판정, 무작위 10건 근거가 원문과 일치 | 전부 | |
| 3. API 오류·빈 결과 테스트 5건 | 멈추지 않고 조건 변경 또는 사람에게 넘김 | |
| 4. 키워드 기준선 대비 판정 정확도 | 10%p 이상 높음 | |
| 추가. 정답이 추천인 공고 중 추천한 비율 | 70% 이상 | |

| 방식 | 기준1 | 기준2(추천 재현율) | 정확도 |
|---|---|---|---|
| 키워드 기준선 | | | |
| 구조화 규칙 기준선 (참고) | | | |
| 에이전트 | | | |

## 작업 과정

날짜별 기록: [docs/worklog.md](docs/worklog.md). 판정 규칙: [docs/labeling_rules.md](docs/labeling_rules.md)

## 사용한 AI와 검증 방법

## 한계

- 정답을 구조화 필드(면허 제한, 참가 가능 지역)로 만들었기 때문에, 이번 평가로는 공고 본문 조건을 해석하는 능력을 측정하지 못한다.
