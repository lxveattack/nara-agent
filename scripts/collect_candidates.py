"""평가용 공고 후보 수집.

최근 4주치 용역 공고 목록, 면허제한, 참가가능지역을 7일 단위로 나눠 call()로 조회하고
(응답은 data/raw/에 저장됨), 공고명 키워드로 세 업종으로 나눠 업종별 후보를
data/eval/candidates.csv로 저장한다. 참여 가능 여부 판정은 하지 않는다.

실행: python scripts/collect_candidates.py
"""
import csv
import random
import re
import sys
import time
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nara_agent.api import call  # noqa: E402

END = date(2026, 12, 15)   # 조회 마지막 날 (재현성을 위해 고정)
WEEKS = 4
ROWS = 999                 # 한 페이지 최대 건수
PER_CATEGORY = 20
SEED = 42
OUT = ROOT / "data" / "eval" / "candidates.csv"

IT_TERMS = r"시스템|소프트웨어|SW|S/W|전산|정보화|홈페이지|누리집|웹사이트|서버|네트워크|DB|데이터베이스|플랫폼|ERP|그룹웨어|정보보호|보안관제|IT"
CATEGORIES = {
    "A": ("IT 유지관리·소프트웨어",
          re.compile(rf"(({IT_TERMS}).*(유지관리|유지보수|운영|고도화|구축|개발))|소프트웨어|정보시스템")),
    "B": ("홍보영상·디자인 제작",
          re.compile(r"홍보영상|(영상|동영상|홍보물|홍보 ?콘텐츠|리플렛|리플릿|브로슈어|포스터|디자인).{0,15}(제작|촬영)"
                     r"|편집 ?디자인|디자인 ?(용역|개발)")),
    "C": ("시설관리·청소·경비",
          re.compile(r"시설관리|시설물 ?관리|시설 ?종합관리|청사관리|건물관리|청소(?!년)|미화|경비|방호|당직")),
}
# 키워드는 맞지만 업종이 다른 공고 (방과후 프로그램, 측량 GIS, 의료영상 판독, 영상관제, 학교 이름 등)
EXCLUDE = re.compile(r"방과후|GIS|측량|판독|관제|영상기록장치|영상시설|체험학습|수련|캡스톤|여행|급식|수질|시설 ?유지보수")


def windows():
    """END에서 거꾸로 7일씩 WEEKS개 구간 (각 구간은 7일 이내)."""
    for w in range(WEEKS):
        last = END - timedelta(days=7 * w)
        first = last - timedelta(days=6)
        yield first.strftime("%Y%m%d") + "0000", last.strftime("%Y%m%d") + "2359"


def fetch_all(name, bgn, end):
    items, page = [], 1
    while True:
        for attempt in range(4):   # 큰 페이지는 가끔 타임아웃이 난다
            try:
                d = call(name, numOfRows=ROWS, pageNo=page, inqryDiv=1, inqryBgnDt=bgn, inqryEndDt=end)
                break
            except requests.RequestException as e:
                if attempt == 3:
                    raise
                print(f"  재시도 {attempt + 1}: {type(e).__name__}")
                time.sleep(5 * (attempt + 1))
        resp = d.get("response")
        if not resp or resp["header"]["resultCode"] != "00":
            raise RuntimeError(f"{name} {bgn}~{end} p{page}: {str(d)[:300]}")
        body = resp["body"]
        got = body.get("items") or []
        items += got
        print(f"  {name} {bgn[:8]}~{end[:8]} p{page}: {len(got)} / {body['totalCount']}")
        if page * ROWS >= int(body["totalCount"]) or not got:
            return items
        page += 1
        time.sleep(0.3)


def load():
    """4주치 용역 공고, 면허제한, 참가가능지역을 읽는다 (저장본이 있으면 저장본 사용)."""
    notices, licenses, regions = {}, defaultdict(list), defaultdict(list)
    for bgn, end in windows():
        for it in fetch_all("bid_list_servc", bgn, end):
            key = it["bidNtceNo"]
            # 같은 공고번호는 가장 높은 차수만 남긴다
            if key not in notices or it["bidNtceOrd"] > notices[key]["bidNtceOrd"]:
                notices[key] = it
        for it in fetch_all("bid_license_limit", bgn, end):
            licenses[(it["bidNtceNo"], it["bidNtceOrd"])].append(it)
        for it in fetch_all("bid_region_limit", bgn, end):
            regions[(it["bidNtceNo"], it["bidNtceOrd"])].append(it)

    notices = {k: v for k, v in notices.items() if "취소" not in v["ntceKindNm"]}
    return notices, licenses, regions


def classify(name):
    """공고명으로 업종(A/B/C)을 정한다. 하나로 정해지지 않으면 None."""
    if EXCLUDE.search(name):
        return None
    cats = [c for c, (_, pat) in CATEGORIES.items() if pat.search(name)]
    return cats[0] if len(cats) == 1 else None


def main():
    notices, licenses, regions = load()
    print(f"\n용역 공고 {len(notices)}건 (취소공고 제외, 최신 차수)")

    rows_by_cat = defaultdict(list)
    stats = defaultdict(int)
    for it in notices.values():
        key = (it["bidNtceNo"], it["bidNtceOrd"])
        lic, rgn = licenses.get(key, []), regions.get(key, [])
        rgn_basis = it.get("rgnLmtBidLocplcJdgmBssNm", "")
        stats["license_empty"] += not lic
        stats["region_empty"] += not rgn
        stats["rgn_basis_empty"] += not rgn_basis
        stats["price_empty"] += not it.get("presmptPrce")
        stats["close_empty"] += not it.get("bidClseDt")
        stats["no_attachment"] += not it.get("ntceSpecFileNm1")

        cats = [c for c, (_, pat) in CATEGORIES.items() if pat.search(it["bidNtceNm"])]
        if EXCLUDE.search(it["bidNtceNm"]):
            continue
        if len(cats) != 1:          # 어느 업종에도 안 맞거나 여러 업종에 걸치면 제외
            stats["multi_cat"] += len(cats) > 1
            continue
        if not lic and not rgn and not rgn_basis and it.get("bidPrtcptLmtYn") != "Y":
            stats["dropped_no_info"] += 1
            continue

        groups = defaultdict(list)
        for x in sorted(lic, key=lambda x: (int(x["lmtGrpNo"] or 0), int(x["lmtSno"] or 0))):
            text = x["lcnsLmtNm"]
            if x.get("permsnIndstrytyList"):
                text += f" (허용업종: {x['permsnIndstrytyList']})"
            groups[x["lmtGrpNo"]].append(text)
        qual = " / ".join(f"[그룹{g}] " + "; ".join(v) for g, v in groups.items())

        rgn_text = ", ".join(sorted({x["prtcptPsblRgnNm"] for x in rgn}))
        if rgn_basis:
            rgn_text = f"{rgn_text} ({rgn_basis})" if rgn_text else f"({rgn_basis})"

        rows_by_cat[cats[0]].append({
            "업종": f"{cats[0]}: {CATEGORIES[cats[0]][0]}",
            "공고번호": f"{it['bidNtceNo']}-{it['bidNtceOrd']}",
            "공고명": it["bidNtceNm"].strip(),
            "공고기관": it["ntceInsttNm"],
            "지역 제한": rgn_text,
            "참가 자격 관련 내용": qual,
            "추정가격": it.get("presmptPrce", ""),
            "마감일": it.get("bidClseDt", ""),
        })

    # 재공고로 공고번호만 다른 같은 공고는 하나만 남긴다
    for c in rows_by_cat:
        seen, uniq = set(), []
        for r in sorted(rows_by_cat[c], key=lambda r: r["공고번호"], reverse=True):
            k = (r["공고명"].replace("(재공고)", "").strip(), r["공고기관"])
            if k not in seen:
                seen.add(k)
                uniq.append(r)
        rows_by_cat[c] = uniq

    rng = random.Random(SEED)
    out = []
    for c in CATEGORIES:
        pool = sorted(rows_by_cat[c], key=lambda r: r["공고번호"])
        picked = rng.sample(pool, min(PER_CATEGORY, len(pool)))
        out += sorted(picked, key=lambda r: r["공고번호"])
        print(f"{c}: 후보 풀 {len(pool)}건 -> {len(picked)}건 선택")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"저장: {OUT.relative_to(ROOT)} ({len(out)}건)")

    n = len(notices)
    print("\n전체 용역 공고 기준 빈 필드 비율")
    for k, label in [("license_empty", "면허제한 없음"), ("region_empty", "참가가능지역 없음"),
                     ("rgn_basis_empty", "지역제한 소재지 기준 없음"), ("price_empty", "추정가격 없음"),
                     ("close_empty", "마감일 없음"), ("no_attachment", "첨부파일 없음")]:
        print(f"  {label}: {stats[k]}/{n} ({stats[k] / n:.1%})")
    print(f"  여러 업종에 걸쳐 제외: {stats['multi_cat']}, 자격·지역 정보 없어 제외: {stats['dropped_no_info']}")


if __name__ == "__main__":
    main()
