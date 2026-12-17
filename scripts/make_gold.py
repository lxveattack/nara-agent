"""labeling_sheet.csv(사람이 판정한 60건)에서 평가용 30건을 골라 data/eval/gold.csv로 저장.

행은 시트에서 그대로 복사한다. 정답·근거를 바꾸지 않는다.
고른 기준 (2026-12-17):
- 반드시 포함: 시·군 단위 지역(청주·충주), 사람확인 2건, 경기 제한·판단 기준 없음, 면허 제한 없음 2건
- A·B: 추천과 불가를 비슷하게 (B는 사람확인 2건이 있어 추천 4, 불가 4)
- C: 추천 4건 전부 + 불가 6건
- 불가는 면허 때문인 것과 지역 때문인 것을 섞음

실행: python scripts/make_gold.py
"""
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHEET = ROOT / "data" / "eval" / "labeling_sheet.csv"
GOLD = ROOT / "data" / "eval" / "gold.csv"

PICK = {
    "A": [
        # 추천
        "R26BK01895612",  # 면허 제한 없음
        "R26BK01839816",  # 면허 그룹 '또는' (1426 또는 1468)
        "R26BK01839999",
        "R26BK01857783",
        "R26BK01898606",
        # 불가
        "R26BK01878178",  # 지역 (경북)
        "R26BK01840870",  # 면허 0036 + 지역 (창원시)
        "R26BK01852674",  # 면허 0036
        "R26BK01866551",  # 면허 3572·6146 등
        "R26BK01895381",  # 면허 6146
    ],
    "B": [
        # 추천
        "R26BK01866891",  # 시 단위 지역, 소재지 포함 (청주시)
        "R26BK01906024",  # 시·도 지역 제한, 소재지 포함 (충북)
        "R26BK01829305",  # 면허 그룹 '또는' (3230 또는 3244)
        "R26BK01891189",
        # 불가
        "R26BK01876006",  # 지역 (충주시)
        "R26BK01846409",  # 지역 (세종), 면허 제한 없음
        "R26BK01849819",  # 면허 9902
        "R26BK01884832",  # 면허 4440
        # 사람확인
        "R26BK01858030",
        "R26BK01865253",
    ],
    "C": [
        # 추천 (전부)
        "R26BK01855717",
        "R26BK01870333",  # 경기 제한, 판단 기준 없음
        "R26BK01899869",
        "R26BK01903948",  # 면허 제한 없음, 경기 제한
        # 불가
        "R26BK01844851",  # 면허 1164 (지역 경기는 충족)
        "R26BK01882357",  # 면허 1164
        "R26BK01897876",  # 면허 그룹 '그리고' (1260 그리고 1162)
        "R26BK01848341",  # 지역 (울산)
        "R26BK01893427",  # 지역 (충북)
        "R26BK01905972",  # 지역 (아산시)
    ],
}


def main():
    with SHEET.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        by_no = {r["공고번호"].rsplit("-", 1)[0]: r for r in reader}

    out = []
    for cat, nos in PICK.items():
        assert len(nos) == len(set(nos)) == 10, cat
        for no in nos:
            r = by_no[no]
            assert r["업종"].startswith(cat), (no, r["업종"])
            assert r["정답"] in ("추천", "불가", "사람확인"), (no, r["정답"])
            out.append(r)

    with GOLD.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out)
    print(f"저장: {GOLD.relative_to(ROOT)} ({len(out)}건)")
    for cat in PICK:
        print(cat, dict(Counter(r["정답"] for r in out if r["업종"].startswith(cat))))


if __name__ == "__main__":
    main()
