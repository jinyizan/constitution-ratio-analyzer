import unittest

from herb_match import normalize_candidates, match_herb


class TestNormalizeCandidates(unittest.TestCase):
    def test_strips_known_suffixes(self):
        self.assertIn("당귀", normalize_candidates("당귀신"))
        self.assertIn("정향", normalize_candidates("정향피"))

    def test_strips_known_prefixes(self):
        self.assertIn("작약", normalize_candidates("적작약"))
        self.assertIn("감초", normalize_candidates("생감초"))


class TestMatchHerb(unittest.TestCase):
    def setUp(self):
        self.names = {"계지", "작약", "감초", "당귀", "절패모", "진피", "두충", "담죽엽", "산초"}

    def test_exact_match(self):
        self.assertEqual(match_herb("계지", self.names), ("계지", "exact"))

    def test_normalized_match(self):
        self.assertEqual(match_herb("적작약", self.names), ("작약", "normalized"))

    def test_alias_match(self):
        self.assertEqual(match_herb("패모", self.names), ("절패모", "alias"))

    def test_no_match_returns_none(self):
        self.assertEqual(match_herb("서각", self.names), (None, None))


if __name__ == "__main__":
    unittest.main()
