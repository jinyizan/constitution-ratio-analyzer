import csv
import os
import tempfile
import unittest

from textbook_loader import load_textbook_formulas

HEADER = ["처방아이디", "처방한글명", "처방한자명", "출전", "출처", "페이지", "증상한글명",
          "증상한자명", "일반인설명", "약재한글명", "약재한자명", "약재이명", "약재타입",
          "수치법", "약용부위", "귀경", "성", "미", "독성", "분류", "과명", "용량", "단위"]


def _row(pid, name, herb, dose, unit):
    row = {h: "" for h in HEADER}
    row.update({"처방아이디": pid, "처방한글명": name, "약재한글명": herb, "용량": dose, "단위": unit})
    return row


class TestLoadTextbookFormulas(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        with open(self.path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=HEADER)
            writer.writeheader()
            writer.writerow(_row("FO1", "계지탕", "계지", "9", "g"))
            writer.writerow(_row("FO1", "계지탕", "작약", "9", "g"))
            writer.writerow(_row("FO1", "계지탕", "", "", ""))  # 패딩 행 - 제거되어야 함
            writer.writerow(_row("FO2", "십조탕", "대극", "1", "각등분"))
            writer.writerow(_row("FO3", "모모탕", "백주", "0.5", "L"))
            writer.writerow(_row("FO4", "모모산", "사향", "", "소량"))
            writer.writerow(_row("FO5", "모모환", "생강", "3", "개"))
            writer.writerow(_row("FO6", "모모탕2", "두시", "1", "合"))
            writer.writerow(_row("FO7", "모모산2", "저대장", "60-100", "cm"))
            writer.writerow(_row("FO8", "모모탕3", "당귀", "7.5-11.25", "g"))
            writer.writerow(_row("FO9", "모모환2", "복령", "4,200", "g"))
            writer.writerow(_row("FO10", "모모산3", "인삼", "9", "g"))
            writer.writerow(_row("FO10", "모모산3", "감초", "9", "g"))
            writer.writerow(_row("FO10", "모모산3", "생강", "", ""))
            writer.writerow(_row("FO11", "모모탕4", "인삼", "9", "g"))
            writer.writerow(_row("FO11", "모모탕4", "감초", "6", "g"))
            writer.writerow(_row("FO11", "모모탕4", "생강", "", ""))
            writer.writerow(_row("FO12", "모모환3", "인삼", "", ""))
            writer.writerow(_row("FO12", "모모환3", "감초", "", ""))
            writer.writerow(_row("FO13", "모모환4", "대조", "2", "개"))

    def tearDown(self):
        os.remove(self.path)

    def test_filters_blank_herb_rows_and_groups_by_id(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        self.assertEqual(len(result), 13)
        self.assertEqual(result[0]["id"], "FO1")
        self.assertEqual(result[0]["name"], "계지탕")
        self.assertEqual(result[0]["source"], "간계내과학")
        self.assertEqual(result[0]["herbs"], [
            {"name": "계지", "grams": 9.0, "unit": "g", "amount": "9"},
            {"name": "작약", "grams": 9.0, "unit": "g", "amount": "9"},
        ])

    def test_non_gram_unit_keeps_herb_but_grams_is_none(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        self.assertEqual(result[1]["herbs"], [
            {"name": "대극", "grams": None, "unit": "각등분", "amount": "1"},
        ])

    def test_liter_unit_converts_to_grams(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        self.assertEqual(result[2]["herbs"], [
            {"name": "백주", "grams": 500.0, "unit": "L", "amount": "0.5"},
        ])

    def test_socryang_unit_counts_as_zero_grams(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        self.assertEqual(result[3]["herbs"], [
            {"name": "사향", "grams": 0.0, "unit": "소량", "amount": None},
        ])

    def test_count_unit_of_known_herb_converts_to_grams(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        # 생강(개)은 1개 = 1.25g 환산 규칙 적용 - 화면 표시용 amount(원문 개수)는 보존한다.
        self.assertEqual(result[4]["herbs"], [
            {"name": "생강", "grams": 3.75, "unit": "개", "amount": "3"},
        ])

    def test_count_unit_of_daejo_converts_to_grams(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        # 대조(개)은 1매 = 1.875g 환산 규칙 적용 (2매 = 3.75g)
        self.assertEqual(result[12]["herbs"], [
            {"name": "대조", "grams": 3.75, "unit": "개", "amount": "2"},
        ])

    def test_hap_unit_counts_as_zero_grams_but_keeps_amount(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        self.assertEqual(result[5]["herbs"], [
            {"name": "두시", "grams": 0.0, "unit": "合", "amount": "1"},
        ])

    def test_cm_unit_counts_as_zero_grams_but_keeps_amount(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        self.assertEqual(result[6]["herbs"], [
            {"name": "저대장", "grams": 0.0, "unit": "cm", "amount": "60-100"},
        ])

    def test_range_amount_uses_midpoint(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        self.assertEqual(result[7]["herbs"], [
            {"name": "당귀", "grams": 9.375, "unit": "g", "amount": "7.5-11.25"},
        ])

    def test_comma_thousands_separator_is_stripped(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        self.assertEqual(result[8]["herbs"], [
            {"name": "복령", "grams": 4200.0, "unit": "g", "amount": "4,200"},
        ])

    def test_uniform_sibling_dose_is_inferred_for_blank_unit(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        herbs = {h["name"]: h for h in result[9]["herbs"]}
        self.assertEqual(herbs["인삼"], {"name": "인삼", "grams": 9.0, "unit": "g", "amount": "9"})
        self.assertEqual(herbs["감초"], {"name": "감초", "grams": 9.0, "unit": "g", "amount": "9"})
        # 계산용 grams는 채워지지만(형제 본초와 동일한 9g), 표시용 unit/amount는
        # 원문 그대로 공백으로 남아야 한다 - "inferred" 플래그로만 구분한다.
        self.assertEqual(herbs["생강"], {
            "name": "생강", "grams": 9.0, "unit": "", "amount": None, "inferred": True,
        })

    def test_non_uniform_sibling_dose_is_not_inferred(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        herbs = {h["name"]: h for h in result[10]["herbs"]}
        self.assertEqual(herbs["생강"], {"name": "생강", "grams": None, "unit": "", "amount": None})

    def test_all_blank_has_nothing_to_infer_from(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        for h in result[11]["herbs"]:
            self.assertIsNone(h["grams"])
            self.assertNotIn("inferred", h)


if __name__ == "__main__":
    unittest.main()
