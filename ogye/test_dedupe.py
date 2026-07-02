import unittest

from dedupe import dedupe_formulas, _assign_tags, composition_signature


class TestComposition(unittest.TestCase):
    def test_signature_ignores_order(self):
        a = [{"name": "감초", "grams": 3, "unit": "g"}, {"name": "계지", "grams": 4, "unit": "g"}]
        b = [{"name": "계지", "grams": 4, "unit": "g"}, {"name": "감초", "grams": 3, "unit": "g"}]
        self.assertEqual(composition_signature(a), composition_signature(b))


class TestDedupeFormulas(unittest.TestCase):
    def test_merges_identical_composition_across_books(self):
        records = [
            {"name": "사물탕", "source": "간계내과학",
             "herbs": [{"name": "당귀", "grams": 5.0, "unit": "g"}, {"name": "천궁", "grams": 5.0, "unit": "g"}]},
            {"name": "사물탕", "source": "심계내과학",
             "herbs": [{"name": "당귀", "grams": 5.0, "unit": "g"}, {"name": "천궁", "grams": 5.0, "unit": "g"}]},
        ]
        result = dedupe_formulas(records)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["displayName"], "사물탕")
        self.assertEqual(result[0]["source"], ["간계내과학", "심계내과학"])

    def test_tags_herb_substitution_variants(self):
        records = [
            {"name": "소청룡탕", "source": "폐계내과학",
             "herbs": [{"name": "마황", "grams": 6, "unit": "g"}, {"name": "계지", "grams": 4, "unit": "g"}]},
            {"name": "소청룡탕", "source": "폐계내과학",
             "herbs": [{"name": "마황", "grams": 6, "unit": "g"}, {"name": "육계", "grams": 4, "unit": "g"}]},
        ]
        result = dedupe_formulas(records)
        display_names = sorted(r["displayName"] for r in result)
        self.assertEqual(display_names, ["소청룡탕(계지)", "소청룡탕(육계)"])
        for r in result:
            self.assertEqual(r["source"], ["폐계내과학"])

    def test_tags_dose_only_variant(self):
        records = [
            {"name": "이중탕", "source": "비계내과학",
             "herbs": [{"name": "인삼", "grams": 6, "unit": "g"}, {"name": "건강", "grams": 6, "unit": "g"}]},
            {"name": "이중탕", "source": "비계내과학",
             "herbs": [{"name": "인삼", "grams": 9, "unit": "g"}, {"name": "건강", "grams": 6, "unit": "g"}]},
        ]
        result = dedupe_formulas(records)
        display_names = sorted(r["displayName"] for r in result)
        self.assertEqual(display_names, ["이중탕", "이중탕(인삼9g)"])

    def test_mixed_name_and_dose_variants_all_get_distinct_tags(self):
        # 실제 교과서 데이터에서 발견된 사례(생맥산): 이름이 다른 변형(부자/산수유 추가)이 하나
        # 섞여 있으면, 나머지 이름은 같고 용량만 다른 변형들이 전부 태그 없이 뭉쳐버리면 안 된다.
        records = [
            {"name": "생맥산", "source": "간계내과학",
             "herbs": [{"name": "맥문동", "grams": 7.5, "unit": "g"}, {"name": "인삼", "grams": 3.75, "unit": "g"}, {"name": "오미자", "grams": 3.75, "unit": "g"}]},
            {"name": "생맥산", "source": "심계내과학",
             "herbs": [{"name": "맥문동", "grams": 8.0, "unit": "g"}, {"name": "인삼", "grams": 4.0, "unit": "g"}, {"name": "오미자", "grams": 4.0, "unit": "g"}]},
            {"name": "생맥산", "source": "폐계내과학",
             "herbs": [{"name": "맥문동", "grams": None, "unit": ""}, {"name": "인삼", "grams": None, "unit": ""}, {"name": "오미자", "grams": None, "unit": ""}]},
            {"name": "생맥산", "source": "폐계내과학",
             "herbs": [{"name": "오미자", "grams": 8.0, "unit": "g"}, {"name": "맥문동", "grams": 4.0, "unit": "g"}, {"name": "인삼", "grams": 4.0, "unit": "g"}]},
            {"name": "생맥산", "source": "폐계내과학",
             "herbs": [{"name": "맥문동", "grams": 8.0, "unit": "g"}, {"name": "인삼", "grams": 4.0, "unit": "g"}, {"name": "오미자", "grams": 4.0, "unit": "g"},
                       {"name": "부자", "grams": None, "unit": ""}, {"name": "산수유", "grams": None, "unit": ""}]},
        ]
        result = dedupe_formulas(records)
        display_names = [r["displayName"] for r in result]
        self.assertEqual(len(display_names), len(set(display_names)), f"duplicate display names: {display_names}")
        self.assertEqual(len(result), 5)
        self.assertIn("생맥산(부자·산수유)", display_names)

    def test_dose_present_vs_dose_missing_variants_get_distinct_tags(self):
        # 실제 교과서 데이터에서 발견된 사례(사군자탕): 한 책은 용량을 명시하고 다른 책은
        # 전혀 명시하지 않으면(각등분), 용량 차이 계산이 아예 불가능해 둘 다 tag=None으로
        # 조용히 충돌해서는 안 된다.
        records = [
            {"name": "사군자탕", "source": "간계내과학",
             "herbs": [{"name": "인삼", "grams": 4.7, "unit": "g"}, {"name": "백출", "grams": 4.7, "unit": "g"},
                       {"name": "복령", "grams": 4.7, "unit": "g"}, {"name": "감초", "grams": 4.7, "unit": "g"}]},
            {"name": "사군자탕", "source": "비계내과학",
             "herbs": [{"name": "인삼", "grams": None, "unit": "각등분"}, {"name": "백출", "grams": None, "unit": "각등분"},
                       {"name": "복령", "grams": None, "unit": "각등분"}, {"name": "감초", "grams": None, "unit": "각등분"}]},
        ]
        result = dedupe_formulas(records)
        display_names = sorted(r["displayName"] for r in result)
        self.assertEqual(display_names, ["사군자탕", "사군자탕(용량미상)"])


class TestAssignTagsCollision(unittest.TestCase):
    def test_collision_gets_circled_suffix(self):
        subgroups = [
            {"herbs": [{"name": "감초", "grams": 3, "unit": "g"}, {"name": "계지", "grams": 4, "unit": "g"}]},
            {"herbs": [{"name": "감초", "grams": 5, "unit": "g"}, {"name": "계지", "grams": 4, "unit": "g"}]},
            {"herbs": [{"name": "감초", "grams": 3, "unit": "g"}, {"name": "목통", "grams": 4, "unit": "g"}]},
        ]
        _assign_tags(subgroups)
        tags = [sg["tag"] for sg in subgroups]
        self.assertEqual(tags, ["계지①", "계지②", "목통"])


if __name__ == "__main__":
    unittest.main()
