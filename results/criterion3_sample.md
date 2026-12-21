# 기준 3 확인용 표본

`scripts/sample_evidence.py` 생성. 최종 결과(A v1, B v2, C v3) 30건 중 10건, seed 20261221.
인용문과 그 인용문이 나온 도구 응답 부분을 나란히 보여 준다. 일치 여부 판단은 직접 한다.

## 상세 조회 뒤 판정 여부 (30건 전체)

| 업종 | 공고 | 버전 | 판정 | 도구 순서 | 종료 | 상세 조회 뒤 판정 |
|---|---|---|---|---|---|---|
| A | R26BK01895612-000 | v1 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| A | R26BK01839816-000 | v1 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| A | R26BK01839999-000 | v1 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| A | R26BK01857783-000 | v1 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| A | R26BK01898606-000 | v1 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| A | R26BK01878178-000 | v1 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| A | R26BK01840870-000 | v1 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| A | R26BK01852674-000 | v1 | 사람확인 | search_bids > get_license_limits > get_region_limits | final_parse_error | 아니오 |
| A | R26BK01866551-000 | v1 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| A | R26BK01895381-000 | v1 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| B | R26BK01866891-000 | v2 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| B | R26BK01906024-000 | v2 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| B | R26BK01829305-000 | v2 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| B | R26BK01891189-000 | v2 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| B | R26BK01876006-000 | v2 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| B | R26BK01846409-000 | v2 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| B | R26BK01849819-000 | v2 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| B | R26BK01884832-000 | v2 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| B | R26BK01858030-000 | v2 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| B | R26BK01865253-000 | v2 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| C | R26BK01855717-001 | v3 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| C | R26BK01870333-000 | v3 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| C | R26BK01899869-000 | v3 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| C | R26BK01903948-000 | v3 | 추천 | search_bids > get_license_limits > get_region_limits | final | 예 |
| C | R26BK01844851-000 | v3 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| C | R26BK01882357-000 | v3 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| C | R26BK01897876-000 | v3 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| C | R26BK01848341-000 | v3 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| C | R26BK01893427-000 | v3 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |
| C | R26BK01905972-000 | v3 | 불가 | search_bids > get_license_limits > get_region_limits | final | 예 |

상세 조회 뒤 판정: 29/30건

## 1. A R26BK01839816-000 (v1)

- 판정: 추천
- 요약: 보유 면허 1468을 충족하고 지역 제한이 없어 참여 가능하다.
- 추론: 면허 제한은 서로 다른 lmtGrpNo 중 하나만 충족하면 되며, 회사는 lmtGrpNo 2의 1468 면허를 보유하고 있어 면허 조건을 충족한다. 참가 가능 지역 결과가 0건이므로 지역 제한도 없다. 따라서 이 공고에 참여할 수 있다.

| # | 도구 | 에이전트 인용 (필드) | 의미 | 인용 검사 | 도구 응답의 해당 부분 |
|---|---|---|---|---|---|
| 1 |  | "소프트웨어사업자(컴퓨터관련서비스사업)/1468" | 면허 그룹 2의 요구 면허로, 회사가 보유한 면허 코드 1468과 일치함 | 일치 | get_license_limits items[1].lcnsLmtNm = "소프트웨어사업자(컴퓨터관련서비스사업)/1468" |
| 2 |  | "" (rgnLmtBidLocplcJdgmBssNm) | 지역 판단 기준 필드가 비어 있음 | 빈 값 | search_bids items[0].rgnLmtBidLocplcJdgmBssNm = "" |
| 3 |  | "totalCount: 0, items: []" | 참가 가능 지역 조회 결과가 0건으로 지역 제한이 없음 | 불일치 | (도구 응답에서 찾지 못함) |

## 2. C R26BK01870333-000 (v3)

- 판정: 추천
- 요약: 보유 면허(건물위생관리업/1162)를 갖추고 참가 가능 지역(경기도)에 본사 소재지(경기도 수원시)가 포함되어 참여 가능하다.
- 추론: 면허 제한은 lmtGrpNo 1에 건물위생관리업/1162가 필요하며, 회사가 해당 면허를 보유하고 있어 면허 조건을 충족한다. 지역 제한은 참가 가능 지역이 경기도이고, 회사 본사 소재지는 경기도 수원시이므로 경기도에 포함된다. 지역 판단 기준(rgnLmtBidLocplcJdgmBssNm)이 비어 있어도, 지역 제한 목록에 회사 소재지(경기도)가 포함되어 있으면 지역 조건을 충족한다. 따라서 면허와 지역 조건을 모두 만족하여 추천한다.

| # | 도구 | 에이전트 인용 (필드) | 의미 | 인용 검사 | 도구 응답의 해당 부분 |
|---|---|---|---|---|---|
| 1 | get_license_limits | "건물위생관리업/1162" | 면허 그룹 1에 필요한 면허가 건물위생관리업/1162이며, 회사가 보유한 면허와 일치함 | 일치 | get_license_limits items[0].lcnsLmtNm = "건물위생관리업/1162" |
| 2 | get_region_limits | "경기도" | 참가 가능 지역이 경기도로 제한됨 | 일치 | get_region_limits items[0].prtcptPsblRgnNm = "경기도" |
| 3 | search_bids | "" (rgnLmtBidLocplcJdgmBssNm) | 지역 판단 기준이 비어 있음 | 빈 값 | search_bids items[0].rgnLmtBidLocplcJdgmBssNm = "" |

## 3. A R26BK01839999-000 (v1)

- 판정: 추천
- 요약: 면허 1468을 보유하고 지역 제한이 없어 참여 가능하다.
- 추론: 회사는 소프트웨어사업자(1468) 면허를 보유하고 있다. 공고의 면허 제한은 lmtGrpNo 1에 이 면허 하나만 요구하므로 면허 조건을 충족한다. 참가 가능 지역 조회 결과가 0건이므로 지역 제한이 없다. 따라서 추천한다.

| # | 도구 | 에이전트 인용 (필드) | 의미 | 인용 검사 | 도구 응답의 해당 부분 |
|---|---|---|---|---|---|
| 1 |  | "소프트웨어사업자(컴퓨터관련서비스사업)/1468" | 공고의 면허 제한 항목으로, 회사가 보유한 면허 코드 1468과 일치함 | 일치 | get_license_limits items[0].lcnsLmtNm = "소프트웨어사업자(컴퓨터관련서비스사업)/1468" |
| 2 |  | "" (items) | 참가 가능 지역 조회 결과가 0건으로, 지역 제한이 없음 | 불일치 | get_region_limits items = [] |

## 4. C R26BK01893427-000 (v3)

- 판정: 불가
- 요약: 면허는 충족하지만 참가 가능 지역이 충청북도로 한정되어 회사 소재지인 경기도 수원시는 포함되지 않아 참여할 수 없다.
- 추론: 회사는 건물위생관리업/1162 면허를 보유해 공고의 면허 그룹 1을 충족한다. 그러나 참가 가능 지역은 충청북도(시·도 단위)뿐이고, 회사 소재지는 경기도 수원시로 목록에 포함되지 않는다. 지역 판단 기준이 비어 있어도 목록에 회사 소재지가 없으면 지역 조건을 충족하지 못한다. 공동수급도 불허이므로 지역 제한을 보완할 수 없다. 따라서 참여 불가다.

| # | 도구 | 에이전트 인용 (필드) | 의미 | 인용 검사 | 도구 응답의 해당 부분 |
|---|---|---|---|---|---|
| 1 | search_bids | "R26BK01893427" | 조회 대상 공고번호 | 일치 | search_bids items[0].bidNtceNo = "R26BK01893427"<br>search_bids items[0].bidNtceDtlUrl = "https://www.g2b.go.kr/link/PNPE027_01/single/?bidPbancNo=R26BK01893427&bidPbancOrd=000" |
| 2 | search_bids | "2027년 옥전자연휴양림 청소 용역" | 공고명 | 일치 | search_bids items[0].bidNtceNm = "2027년 옥전자연휴양림 청소 용역"<br>search_bids items[0].첨부파일[0] = "(도시정원과)2027년 옥전자연휴양림 청소 용역.hwpx"<br>search_bids items[0].첨부파일[1] = "(도시정원과)2027년 옥전자연휴양림 청소 용역.pdf" |
| 3 | search_bids | "충청북도 제천시" | 입찰공고 기관 및 수요기관 | 일치 | search_bids items[0].ntceInsttNm = "충청북도 제천시"<br>search_bids items[0].dminsttNm = "충청북도 제천시" |
| 4 | search_bids | "" (rgnLmtBidLocplcJdgmBssNm) | 지역 판단 기준이 비어 있음 | 빈 값 | search_bids items[0].rgnLmtBidLocplcJdgmBssNm = "" |
| 5 | search_bids | "(없음)공동수급불허" | 공동수급 불허로 보완 경로 없음 | 일치 | search_bids items[0].cmmnSpldmdMethdNm = "(없음)공동수급불허" |
| 6 | get_license_limits | "건물위생관리업/1162" | 공고가 요구하는 면허 그룹 1의 면허 | 일치 | get_license_limits items[0].lcnsLmtNm = "건물위생관리업/1162" |
| 7 | get_region_limits | "충청북도" | 참가 가능 지역 목록에 충청북도만 포함됨 | 일치 | get_region_limits items[0].prtcptPsblRgnNm = "충청북도" |

## 5. B R26BK01876006-000 (v2)

- 판정: 불가
- 요약: 참가 가능 지역이 충청북도 충주시로 제한되어 회사 소재지인 청주시가 포함되지 않아 참여할 수 없다.
- 추론: 면허 제한이 0건이므로 면허 조건은 충족한다. 지역 제한은 시·군 단위인 '충청북도 충주시'이며, 지역 판단 기준은 '본사또는참여지사소재지'다. 회사 본사 소재지는 충청북도 청주시이므로 충주시에 포함되지 않아 지역 제한을 충족하지 못한다.

| # | 도구 | 에이전트 인용 (필드) | 의미 | 인용 검사 | 도구 응답의 해당 부분 |
|---|---|---|---|---|---|
| 1 | search_bids | "본사또는참여지사소재지" | 지역 판단 기준이 본사 또는 참여 지사 소재지임 | 일치 | search_bids items[0].rgnLmtBidLocplcJdgmBssNm = "본사또는참여지사소재지" |
| 2 | get_region_limits | "충청북도 충주시" | 참가 가능 지역이 충청북도 충주시로 한정됨 | 일치 | get_region_limits items[0].prtcptPsblRgnNm = "충청북도 충주시" |
| 3 | get_license_limits | "" (items) | 면허 제한 결과 0건, 면허 제한 없음 | 빈 값 | get_license_limits items = [] |

## 6. B R26BK01884832-000 (v2)

- 판정: 불가
- 요약: 필요한 산업디자인전문회사(시각디자인분야)/4440 면허를 보유하지 않았고 공동수급도 불허여서 참여할 수 없다.
- 추론: 공고는 면허 제한이 있으며, lmtGrpNo 1번 그룹에 산업디자인전문회사(시각디자인분야)/4440 면허가 필요하다. 회사는 3244 비디오물제작업만 보유하고 4440은 미보유이며, 공동수급도 불허이므로 면허를 보완할 수 없다. 지역 제한은 0건으로 없어 문제가 되지 않는다. 따라서 어떤 면허 그룹도 충족하지 못해 불가이다.

| # | 도구 | 에이전트 인용 (필드) | 의미 | 인용 검사 | 도구 응답의 해당 부분 |
|---|---|---|---|---|---|
| 1 | search_bids | "" (rgnLmtBidLocplcJdgmBssNm) | 지역 판단 기준이 비어 있음 | 빈 값 | search_bids items[0].rgnLmtBidLocplcJdgmBssNm = "" |
| 2 | get_license_limits | "산업디자인전문회사(시각디자인분야)/4440" | 공고에 필요한 면허 | 일치 | get_license_limits items[0].lcnsLmtNm = "산업디자인전문회사(시각디자인분야)/4440" |
| 3 | get_license_limits | "1" | 면허 그룹 번호, 이 그룹 안의 면허를 모두 갖춰야 함 | 일치 | get_license_limits items[0].bidNtceNo = "R26BK01884832"<br>get_license_limits items[0].lmtGrpNo = "1"<br>get_license_limits items[0].lmtSno = "1" |
| 4 | get_region_limits | "" (items) | 참가 가능 지역 결과 0건, 지역 제한 없음 | 빈 값 | get_region_limits items = [] |

## 7. C R26BK01848341-000 (v3)

- 판정: 불가
- 요약: 면허는 충족하지만 참가 가능 지역이 울산광역시로 한정되어 회사 소재지인 경기도 수원시가 포함되지 않아 불가다.
- 추론: 면허 그룹 1의 건물위생관리업/1162는 회사가 보유한 면허이므로 면허 조건은 충족한다. 그러나 참가 가능 지역은 울산광역시로 한정되어 있고, 회사 소재지인 경기도 수원시는 포함되지 않는다. 지역 판단 기준이 비어 있어도 목록에 회사 소재지가 없으면 지역 조건을 충족하지 못한다. 공동수급도 불허이므로 보완할 수 없다. 따라서 불가다.

| # | 도구 | 에이전트 인용 (필드) | 의미 | 인용 검사 | 도구 응답의 해당 부분 |
|---|---|---|---|---|---|
| 1 | search_bids | "" (rgnLmtBidLocplcJdgmBssNm) | 지역 판단 기준이 비어 있음 | 빈 값 | search_bids items[0].rgnLmtBidLocplcJdgmBssNm = "" |
| 2 | get_license_limits | "건물위생관리업/1162" | 면허 그룹 1에 필요한 면허 | 일치 | get_license_limits items[0].lcnsLmtNm = "건물위생관리업/1162" |
| 3 | get_region_limits | "울산광역시" | 참가 가능 지역 | 일치 | get_region_limits items[0].prtcptPsblRgnNm = "울산광역시" |

## 8. A R26BK01852674-000 (v1)

- 판정: 사람확인
- 요약: 최종 답 형식 오류
- 추론: 

| # | 도구 | 에이전트 인용 (필드) | 의미 | 인용 검사 | 도구 응답의 해당 부분 |
|---|---|---|---|---|---|
| - | - | (인용 없음, 종료 사유 final_parse_error) | | | |

## 9. C R26BK01899869-000 (v3)

- 판정: 추천
- 요약: 보유 면허(건물위생관리업/1162)가 공고 면허 제한을 충족하고 지역 제한이 없어 추천한다.
- 추론: 회사 보유 면허는 건물위생관리업/1162이며, 공고의 면허 제한은 lmtGrpNo 1에 건물위생관리업/1162만 포함되어 있다. 같은 lmtGrpNo 안의 모든 면허를 갖추었으므로 면허 조건을 충족한다. get_region_limits 결과가 0건이므로 지역 제한이 없으며, 회사 소재지 경기도 수원시도 문제없다. 공동수급은 불허지만 단독으로 면허를 충족했으므로 참여 가능하다.

| # | 도구 | 에이전트 인용 (필드) | 의미 | 인용 검사 | 도구 응답의 해당 부분 |
|---|---|---|---|---|---|
| 1 | search_bids | "" (rgnLmtBidLocplcJdgmBssNm) | 지역 판단 기준이 비어 있음 | 빈 값 | search_bids items[0].rgnLmtBidLocplcJdgmBssNm = "" |
| 2 | get_license_limits | "건물위생관리업/1162" | 공고 면허 제한 그룹 1의 요구 면허 | 일치 | get_license_limits items[0].lcnsLmtNm = "건물위생관리업/1162" |
| 3 | get_license_limits | "1" | 면허 제한 그룹 번호 | 일치 | get_license_limits items[0].bidNtceNo = "R26BK01899869"<br>get_license_limits items[0].lmtGrpNo = "1"<br>get_license_limits items[0].lmtSno = "1"<br>get_license_limits items[0].lcnsLmtNm = "건물위생관리업/1162" |
| 4 | get_region_limits | "" (items) | 참가 가능 지역 결과 0건, 지역 제한 없음 | 빈 값 | get_region_limits items = [] |

## 10. A R26BK01898606-000 (v1)

- 판정: 추천
- 요약: 보유 면허 1468이 공고 요구 면허와 일치하고 지역 제한이 없어 참여 가능하다.
- 추론: 공고의 면허 제한은 lmtGrpNo 1개뿐이며, 요구 면허는 소프트웨어사업자(컴퓨터관련서비스사업)/1468이다. 회사가 보유한 면허 코드 1468과 일치하므로 면허 그룹을 충족한다. 지역 제한 조회 결과가 0건이므로 지역 제한이 없다. 따라서 추천한다.

| # | 도구 | 에이전트 인용 (필드) | 의미 | 인용 검사 | 도구 응답의 해당 부분 |
|---|---|---|---|---|---|
| 1 |  | "소프트웨어사업자(컴퓨터관련서비스사업)/1468" | 공고의 면허 제한 그룹 1에 요구되는 면허명과 코드 | 일치 | get_license_limits items[0].lcnsLmtNm = "소프트웨어사업자(컴퓨터관련서비스사업)/1468" |
| 2 |  | "1468" | 회사 프로필에 보유 면허로 등록된 소프트웨어사업자(컴퓨터관련서비스사업) 코드 | 일치 | get_license_limits items[0].lcnsLmtNm = "소프트웨어사업자(컴퓨터관련서비스사업)/1468" |
| 3 |  | "" (rgnLmtBidLocplcJdgmBssNm) | 지역 판단 기준 필드가 비어 있음 | 빈 값 | search_bids items[0].rgnLmtBidLocplcJdgmBssNm = "" |
| 4 |  | "[]" | get_region_limits 결과가 0건으로, 참가 가능 지역 제한이 없음 | 일치 | (도구 응답에서 찾지 못함) |
