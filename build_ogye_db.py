import json

from ogye.constitution import DOCTORS, load_constitution_effective
from ogye.dedupe import dedupe_formulas
from ogye.herb_match import UNMATCHED_NOTES, load_gov_herb_master, match_herb
from ogye.textbook_loader import load_textbook_formulas

BOOKS = [
    ("간계내과학", "한국한의학연구원_한의대 간계내과학 교과서 처방 데이터_20241126.csv"),
    ("심계내과학", "한국한의학연구원_한의대 심계내과학 교과서 처방 데이터_20241126.csv"),
    ("비계내과학", "한국한의학연구원_한의대 비계내과학 교과서 처방 데이터_20241126.csv"),
    ("폐계내과학", "한국한의학연구원_한의대 폐계내과학 교과서 처방 데이터_20241126.csv"),
    ("신계내과학", "한국한의학연구원_한의대 신계내과학 교과서 처방 데이터_20241126.csv"),
]

GOV_CSV_PATH = "한국한의약진흥원_한약재 정보_20251202.csv"
OUT_PATH = "ogye-db.json"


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
    records = []
    for book_label, path in BOOKS:
        records.extend(load_textbook_formulas(path, book_label))
    print(f"원본 처방 인용 수: {len(records)}")

    formulas = dedupe_formulas(records)
    print(f"중복 병합 후 처방 수: {len(formulas)}")

    gov_master = load_gov_herb_master(GOV_CSV_PATH)
    constitution_effective = load_constitution_effective()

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
