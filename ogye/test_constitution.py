import unittest

from constitution import load_constitution_effective, DOCTORS


class TestLoadConstitutionEffective(unittest.TestCase):
    def test_known_herb_classification_for_every_doctor(self):
        effective = load_constitution_effective("의가별 체질분류.xlsx")
        for doctor in DOCTORS:
            self.assertEqual(effective[doctor].get("감초"), "소음인")

    def test_later_doctor_can_override_base(self):
        effective = load_constitution_effective("의가별 체질분류.xlsx")
        # load_constitution_effective는 원문 그대로의 토큰만 키로 갖는다(별칭 해석은 하지 않음).
        # 원문에는 "패모"라는 토큰이 없고 "절패모"/"천패모"만 있다 - 이제마 기준 소양인인데
        # 류주열이 태음인으로 재분류함(실제 xlsx 직접 확인된 사실).
        self.assertEqual(effective["이제마"].get("절패모"), "소양인")
        self.assertEqual(effective["류주열"].get("절패모"), "태음인")


if __name__ == "__main__":
    unittest.main()
