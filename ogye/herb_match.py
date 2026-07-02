import csv

# 관찰된 상위 미매칭 사례에서 확인된 포제 접두어 / 부위 접미어.
# 데이터 기반으로 골랐고, 매칭 성공 시에만 적용되므로(대상 이름 집합에 실제로 있어야 함)
# 오탐 위험은 낮다. 커버리지 리포트를 보고 필요하면 추가한다.
PREFIXES = ["생", "적"]
SUFFIXES = ["육", "신", "피", "상", "용", "미", "인"]

# 접두/접미어 정규화로 풀리지 않는, 사용 빈도 상위 본초의 수작업 별칭.
# 정부 한약재 CSV는 이미 현대 표준명을 쓰고 있어 아래 별칭이 거의 필요 없지만,
# 의가별 체질분류.xlsx는 옛 이표기/오탈자를 그대로 쓴 경우가 많아 주로 그쪽 매칭에 쓰인다.
HERB_ALIASES = {
    "패모": "절패모",
    "귤홍": "진피",
    "두중": "두충",
    "죽엽": "담죽엽",
    "천초": "산초",
    "작약": "백작약",
    "맥문동": "맥문등",
    "대추": "대조",
    "감국": "국화",
    "괄루인": "과루인",
    "신곡": "신국",
}

# 정규화/별칭으로도 안 풀리는 고빈도 항목의 참고 사유 (매칭 결과에는 영향 없음, note로만 노출)
UNMATCHED_NOTES = {
    "서각": "동물성(코뿔소 뿔, CITES 규제종 추정) 미등재",
    "봉밀": "식품(꿀) 미등재",
    "괄루": "CSV 미등재(과루 계열 전체 없음)",
    "앵속각": "규제 물질(양귀비 열매껍질) 미등재 추정",
    "웅황": "광물(雄黃) 미등재",
    "해합분": "광물/패각분말 미등재",
    "경분": "광물(輕粉, 독성물질) 미등재",
    "호초": "식품(후추) 미등재",
    "청염": "광물/식품(암염) 미등재",
    "사당": "식품(설탕) 미등재",
    "청몽석": "광물(靑礞石) 미등재",
    "호골": "동물성(호랑이 뼈, CITES 규제종) 미등재",
    "나미": "식품(찹쌀) 미등재",
    "자하거": "동물성(태반) 미등재",
    "이진탕": "본초 아님 - 처방명이 재료로 사용됨",
    "다엽": "식품/음료(찻잎) 미등재",
}


def load_gov_herb_master(path):
    with open(path, encoding="cp949", newline="") as f:
        rows = list(csv.DictReader(f))
    by_name = {}
    for row in rows:
        by_name.setdefault(row["일반명"], row)
    return by_name


def normalize_candidates(name):
    """접두/접미어를 벗긴 후보 이름들을 반환한다(순서: 접미어 우선, 접두어 다음)."""
    candidates = []
    for suf in SUFFIXES:
        if name.endswith(suf) and len(name) > len(suf):
            candidates.append(name[: -len(suf)])
    for pre in PREFIXES:
        if name.startswith(pre) and len(name) > len(pre):
            candidates.append(name[len(pre):])
    return candidates


def match_herb(name, target_names):
    """(matched_name, match_type)를 반환한다. match_type: exact/normalized/alias/None."""
    if name in target_names:
        return name, "exact"
    for cand in normalize_candidates(name):
        if cand in target_names:
            return cand, "normalized"
    alias = HERB_ALIASES.get(name)
    if alias and alias in target_names:
        return alias, "alias"
    return None, None
