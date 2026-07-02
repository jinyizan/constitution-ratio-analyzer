"""
formulas.json (113개 상한론 처방) + 한국한의약진흥원 한약재 정보 CSV
+ 의가별 체질분류.xlsx 를 묶어 herb-db.json 하나로 만드는 빌드 스크립트.

원본 데이터가 갱신되면 이 스크립트만 다시 실행하면 herb-db.json이 갱신된다.
    python build_db.py
"""
import csv
import json
import re

import openpyxl

CSV_PATH = "한국한의약진흥원_한약재 정보_20251202.csv"
CONSTITUTION_PATH = "의가별 체질분류.xlsx"
FORMULAS_PATH = "formulas.json"
OUT_PATH = "herb-db.json"

DOCTORS = ["이제마", "원지상", "김주", "손영석", "류주열"]

# 처방 원문 표기 -> CSV 일반명 (오표기/이표기/한자 별칭 보정)
ALIASES = {
    "대조": "대추",       # 大棗, 한자음 표기
    "향시": "두시",       # 香豉
    "정력": "정력자",     # 종자 형태 명칭 차이
    "마자인": "마인",     # 麻子仁 = 마인(대마 씨앗)
    "생재백피": "상백피",  # 생상백피의 오표기, 桑白皮
    "저담즙": "저담",     # 저담(돼지쓸개)을 짜낸 즙
    "촉초": "산초",       # 蜀椒 = 산초(화초)
    "위유": "옥죽",       # 萎蕤 = 옥죽, 동일 기원식물 이명
    "상륙근": "상륙",     # 상륙의 뿌리
    "죽엽": "담죽엽",     # CSV엔 담죽엽으로만 등재
    "촉칠": "상산",       # 상산의 어린가지/잎으로 추정 (완전 동일 항목 아님, 근연)
    "패모": "절패모",     # CSV엔 절패모/천패모로만 등재, 절패모를 대표값으로 사용
}

# CSV에 없는, 비식물성/비등재 재료에 대한 참고 분류
NON_HERB_NOTES = {
    "연단": "광물(사산화삼납, 미등재)",
    "과루실": "CSV 미등재(과루 계열 전체 없음)",
    "과루근": "CSV 미등재(과루 계열 전체 없음)",
    "우여량": "광물(禹餘糧, 미등재)",
    "식밀": "식품(꿀, 미등재)",
    "토과근": "CSV 미등재",
    "봉밀": "식품(꿀, 미등재)",
    "계자황": "동물성(달걀노른자, 미등재)",
    "저부": "동물성(돼지 조직 관련, 미등재)",
    "백밀": "식품(꿀, 미등재)",
    "백분": "미상(미등재)",
    "식초": "식품(미등재)",
    "인뇨": "인체 유래(사람 오줌, 미등재)",
    "속옷": "포목류(소곤산에 쓰인 헌 잠방이, 본초 아님)",
}

# 처방 원문 표기 -> 의가별 체질분류.xlsx 표기 (오탈자/이표기 보정)
CONSTITUTION_ALIASES = {
    "마자인": "마인",
    "촉초": "산초",
    "촉칠": "상산",       # 상산의 어린가지(근연, 완전히 동일한 항목은 아님)
    "생재백피": "상백피",
    "위유": "옥죽",
    "저담즙": "저담",
    "정력": "정력자",
    "패모": "절패모",     # 절패모/천패모 분류가 동일해 대표값 사용
    "맥문동": "맥문등",   # 원문 표기
    "천문동": "천문등",   # 원문 표기
    "작약": "백작약",     # 이제마 기준. 후대 의가가 추가한 적작약도 결과 동일(소음인)
    "과루실": "과루인",   # 과루의 씨(근연, 과루실=열매 전체는 아님)
}


def load_constitution_effective():
    """의가별 체질분류.xlsx -> {의가: {본초명: 체질}}.

    2행 이제마가 기본 분류이고, 3행부터는 의가 자신의 행에 실린 본초만
    이제마 분류를 덮어쓰거나 새로 추가한다 (의가별 체질분류.md 참고).
    """
    wb = openpyxl.load_workbook(CONSTITUTION_PATH, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    constitutions = rows[0][1:5]

    raw = {}
    for row in rows[1:]:
        doctor = row[0]
        if not doctor:
            continue
        raw[doctor] = {}
        for const, cell in zip(constitutions, row[1:5]):
            if not cell:
                continue
            text = re.sub(r"\(총\d+종\)", "", cell)
            for token in text.split():
                herb = token.strip("*")
                if herb:
                    raw[doctor][herb] = const

    effective = {}
    effective["이제마"] = dict(raw.get("이제마", {}))
    for doctor in DOCTORS[1:]:
        effective[doctor] = dict(effective["이제마"])
        effective[doctor].update(raw.get(doctor, {}))
    return effective


def load_csv():
    with open(CSV_PATH, encoding="cp949", newline="") as f:
        rows = list(csv.DictReader(f))
    by_name = {}
    for row in rows:
        by_name.setdefault(row["일반명"], row)
    return by_name


def main():
    herb_master = load_csv()
    constitution_effective = load_constitution_effective()
    formulas = json.load(open(FORMULAS_PATH, encoding="utf-8"))["formulas"]

    all_herb_names = sorted({h for f in formulas for h in f["herbs"]})

    herbs = []
    for name in all_herb_names:
        lookup_name = ALIASES.get(name, name)
        record = herb_master.get(lookup_name)
        if record:
            herb = {
                "name": name,
                "csvId": record["한약재아이디"],
                "csvName": record["일반명"],
                "englishName": record["영문명"] or None,
                "latinName": record["라틴명"] or None,
                "originSpecies": record["기원종목록"] or None,
                "scientificNames": record["학명목록"] or None,
                "part": record["약용부위"] or None,
                "matched": True,
                "matchType": "exact" if lookup_name == name else "alias",
            }
        else:
            herb = {
                "name": name,
                "csvId": None,
                "csvName": None,
                "englishName": None,
                "latinName": None,
                "originSpecies": None,
                "scientificNames": None,
                "part": None,
                "matched": False,
                "matchType": "unmatched",
                "note": NON_HERB_NOTES.get(name, "미확인"),
            }

        const_lookup = CONSTITUTION_ALIASES.get(name, name)
        constitutions = {
            doctor: constitution_effective[doctor].get(const_lookup)
            for doctor in DOCTORS
        }
        herb["constitutions"] = constitutions
        herb["constitutionMatchType"] = (
            "unclassified" if all(v is None for v in constitutions.values())
            else ("alias" if const_lookup != name else "exact")
        )
        herbs.append(herb)

    matched = sum(1 for h in herbs if h["matched"])
    classified = sum(1 for h in herbs if h["constitutionMatchType"] != "unclassified")
    print(f"herbs: {len(herbs)} total, {matched} CSV-matched, {classified} constitution-classified")

    json.dump(
        {"herbs": herbs, "formulas": formulas},
        open(OUT_PATH, "w", encoding="utf-8"),
        ensure_ascii=False,
        indent=2,
    )
    print(f"wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
