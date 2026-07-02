"""
보험한약-56종-조성.xlsx + 한국한의약진흥원 한약재 정보 CSV + 의가별 체질분류.xlsx를
묶어 boheom-db.json 하나로 만드는 빌드 스크립트.

원본 xlsx 구조: 처방 하나가 여러 행에 걸쳐 나온다.
- 시작행 A열: "1. 加味逍遙散(가미소요산)" (번호. 한자명(한글명)) - B~D열엔 이미 첫 본초 데이터가 있다.
- 다음 행 A열: 보통 "(원전 : 方藥合編)" 형태의 출전 표기. 다만 일부(4건)는 한글명이 한 줄
  아래로 밀려 "(가미소요산)"처럼만 나오고 원전 표기가 아예 없다.
- 그 다음부터 B열=본초한글명, C열=한자명, D열=g 단위 용량인 행이 이어지다가
  B열이 "계"인 합계 행에서 그 처방이 끝난다.
전체 548행에 처방 56개, 본초 합계와 개별 용량 합이 정확히 일치함을 확인했다(오차 0.02 이내).

원본 데이터가 갱신되면 이 스크립트만 다시 실행하면 boheom-db.json이 갱신된다.
    python boheom-56/build_db.py   (프로젝트 루트에서 실행해도, 어디서 실행해도 무방)
"""
import json
import os
import re
import sys

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from ogye.constitution import DOCTORS, load_constitution_effective  # noqa: E402
from ogye.herb_match import UNMATCHED_NOTES, load_gov_herb_master, match_herb  # noqa: E402

XLSX_PATH = os.path.join(ROOT, "보험한약-56종-조성.xlsx")
GOV_CSV_PATH = os.path.join(ROOT, "한국한의약진흥원_한약재 정보_20251202.csv")
CONSTITUTION_PATH = os.path.join(ROOT, "의가별 체질분류.xlsx")
OUT_PATH = os.path.join(HERE, "boheom-db.json")

_HEADER_PATTERN = re.compile(r"^(\d+)\.\s*(.+)$")
_ORIGIN_PATTERN = re.compile(r"^\(원전\s*[:：]\s*(.+)\)$")
_PAREN_SUFFIX = re.compile(r"^(.+?)\((.+)\)$")
_PAREN_ONLY = re.compile(r"^\((.+)\)$")


def parse_formulas(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))

    starts = [i for i, r in enumerate(rows)
              if r[0] and isinstance(r[0], str) and _HEADER_PATTERN.match(r[0].strip())]
    totals = [i for i, r in enumerate(rows) if r[1] == "계"]
    if len(starts) != len(totals):
        raise ValueError(f"처방 시작 행({len(starts)})과 합계 행({len(totals)}) 개수가 다릅니다")

    formulas = []
    for start, total_idx in zip(starts, totals):
        header = rows[start][0].strip()
        number, rest = _HEADER_PATTERN.match(header).groups()

        next_cell = rows[start + 1][0]
        next_cell = next_cell.strip() if isinstance(next_cell, str) else ""
        origin_match = _ORIGIN_PATTERN.match(next_cell)
        if origin_match:
            origin = origin_match.group(1)
            name_match = _PAREN_SUFFIX.match(rest)
            korean = name_match.group(2) if name_match else rest
        else:
            origin = None
            paren_match = _PAREN_ONLY.match(next_cell)
            korean = paren_match.group(1) if paren_match else rest

        # 검증: 합계 행 값과 개별 본초 용량 합이 일치하는지(원본 데이터 신뢰성 확인)
        computed_total = sum(r[3] for r in rows[start:total_idx] if r[3] is not None)
        stated_total = rows[total_idx][3]
        if stated_total is not None and abs(computed_total - stated_total) > 0.02:
            raise ValueError(
                f"{korean}: 본초 용량 합({computed_total})이 합계 행({stated_total})과 다릅니다"
            )

        herbs = []
        for row in rows[start:total_idx]:
            herb_name, grams = row[1], row[3]
            if not herb_name or grams is None:
                continue
            herbs.append({
                "name": herb_name.rstrip("*"),
                "grams": float(grams),
                "unit": "g",
                "amount": None,
            })

        formulas.append({
            "number": int(number),
            "name": korean,
            "displayName": korean,
            "origin": origin,
            "herbs": herbs,
        })

    return formulas


def build_herbs(formulas, gov_master, constitution_effective):
    gov_names = set(gov_master.keys())
    constitution_names = set(constitution_effective["이제마"].keys())
    for doctor in DOCTORS[1:]:
        constitution_names |= set(constitution_effective[doctor].keys())

    all_herb_names = sorted({h["name"] for f in formulas for h in f["herbs"]})

    herbs = []
    matched_count = 0
    for name in all_herb_names:
        gov_match, gov_type = match_herb(name, gov_names)
        const_match, const_type = match_herb(name, constitution_names)

        if gov_match:
            row = gov_master[gov_match]
            entry = {
                "name": name,
                "csvId": row["한약재아이디"],
                "csvName": row["일반명"],
                "englishName": row["영문명"] or None,
                "latinName": row["라틴명"] or None,
                "originSpecies": row["기원종목록"] or None,
                "scientificNames": row["학명목록"] or None,
                "part": row["약용부위"] or None,
                "matched": True,
                "matchType": gov_type,
            }
            matched_count += 1
        else:
            entry = {
                "name": name, "csvId": None, "csvName": None, "englishName": None,
                "latinName": None, "originSpecies": None, "scientificNames": None,
                "part": None, "matched": False, "matchType": "unmatched",
                "note": UNMATCHED_NOTES.get(name, "미확인"),
            }

        constitutions = {
            doctor: (constitution_effective[doctor].get(const_match) if const_match else None)
            for doctor in DOCTORS
        }
        entry["constitutions"] = constitutions
        entry["constitutionMatchType"] = (
            "unclassified" if all(v is None for v in constitutions.values()) else const_type
        )
        herbs.append(entry)

    return herbs, matched_count


def main():
    formulas = parse_formulas(XLSX_PATH)
    print(f"처방 수: {len(formulas)}")

    gov_master = load_gov_herb_master(GOV_CSV_PATH)
    constitution_effective = load_constitution_effective(CONSTITUTION_PATH)

    herbs, matched_count = build_herbs(formulas, gov_master, constitution_effective)
    classified = sum(1 for h in herbs if h["constitutionMatchType"] != "unclassified")
    print(f"본초 {len(herbs)}개 중 CSV 매칭 {matched_count}개, 체질 분류 {classified}개")

    json.dump(
        {"herbs": herbs, "formulas": formulas},
        open(OUT_PATH, "w", encoding="utf-8"),
        ensure_ascii=False,
        indent=2,
    )
    print(f"wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
