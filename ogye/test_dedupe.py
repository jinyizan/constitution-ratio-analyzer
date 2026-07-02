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
