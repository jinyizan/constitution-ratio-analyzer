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

    def tearDown(self):
        os.remove(self.path)

    def test_filters_blank_herb_rows_and_groups_by_id(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        self.assertEqual(len(result), 7)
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

    def test_count_unit_counts_as_zero_grams_but_keeps_amount(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        self.assertEqual(result[4]["herbs"], [
            {"name": "생강", "grams": 0.0, "unit": "개", "amount": "3"},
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


if __name__ == "__main__":
    unittest.main()
