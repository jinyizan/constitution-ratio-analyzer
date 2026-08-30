import csv
import re

L_TO_G = 1000  # "L" 단위는 1L=1000g으로 환산한다(물 밀도 기준 근사치).

# 무게로 환산할 수 없는 단위(소량/合/개/cm)는 약재량 반영 계산에서 0g으로 취급한다 -
# 실제 0g이라는 뜻이 아니라 "계산에는 포함하되 무게는 없는 것으로 친다"는 사용자 지정 규칙.
# 단, PIECE_TO_GRAM에 등록된 본초(생강/대조)는 "개" 단위여도 1개당 g 단가로 환산한다.
# "각등분"만 예외로 남긴다 - 등분 기준이 되는 총량 자체가 없어 0으로도 표현할 수 없다.
ZERO_WEIGHT_UNITS = {"소량", "合", "개", "cm"}

# "개" 단위 본초의 1개당 g 환산 단가 (한의학 공용 감량 기준).
# 화면 표시용 amount(원문 개수)는 그대로 두고 계산(가중치)에만 환산값을 쓴다.
PIECE_TO_GRAM = {
    "생강": 1.25,   # 생강 1편 ≈ 1.25g (3편 = 3.75g)
    "대조": 1.875,  # 대조 1매 ≈ 1.875g (2매 = 3.75g)
}

_RANGE_PATTERN = re.compile(r"^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)$")


def _parse_gram_amount(raw_amount):
    """"g"/"L" 단위의 용량 문자열을 계산용 숫자로 변환한다. 파싱 불가하면 None.

    - "4,200"처럼 쉼표가 천단위 구분자로 쓰인 경우 제거하고 숫자로 읽는다.
    - "7.5-11.25"처럼 범위로 기재된 경우(연령/체중별 가감으로 추정) 최솟값과
      최댓값의 중간값(평균)을 대표값으로 쓴다 - 어느 한쪽으로도 치우치지 않는
      선택. 다른 대표값(최솟값/최댓값)이 필요하면 이 함수만 바꾸면 된다.
    """
    cleaned = raw_amount.replace(",", "")
    match = _RANGE_PATTERN.fullmatch(cleaned)
    if match:
        low, high = float(match.group(1)), float(match.group(2))
        return (low + high) / 2
    try:
        return float(cleaned)
    except ValueError:
        return None


def _infer_uniform_blank_dose(herbs):
    """단위가 비어 있어(공백) grams를 알 수 없는 본초가 있을 때, 같은 처방을
    이루는 실측 용량(g/L 단위) 본초들의 grams가 전부 동일하면 그 값을 공백
    본초의 계산용 grams로도 채운다. 화면에는 여전히 공백으로 표기해야 하므로
    unit/amount는 건드리지 않고 "inferred" 플래그만 남긴다(계산에만 쓰인다).
    """
    known = [h["grams"] for h in herbs if h["unit"] in ("g", "L") and h["grams"] is not None]
    if not known or len(set(known)) != 1:
        return
    shared = known[0]
    for h in herbs:
        if h["unit"] == "" and h["grams"] is None:
            h["grams"] = shared
            h["inferred"] = True


def load_textbook_formulas(path, book_label):
    """CSV 한 권 분량을 읽어 처방아이디별로 그룹핑한 레코드 리스트를 반환한다.
    약재한글명이 빈 문자열인 패딩 행은 제거한다.

    herb 항목의 "grams"는 약재량 반영(가중치) 계산에 쓰는 g 환산값이고,
    "amount"는 화면 표시용 원본 용량 문자열이다(단위가 g/L/ZERO_WEIGHT_UNITS 중 하나가
    아니면 grams는 None으로 남고 amount만 보존된다).
    """
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    groups = {}
    order = []
    for row in rows:
        herb_name = row["약재한글명"].strip()
        if not herb_name:
            continue
        pid = row["처방아이디"]
        if pid not in groups:
            groups[pid] = {
                "id": pid,
                "name": row["처방한글명"].strip(),
                "source": book_label,
                "herbs": [],
            }
            order.append(pid)

        unit = row["단위"].strip()
        raw_amount = row["용량"].strip()
        amount = raw_amount or None

        grams = None
        if unit in ZERO_WEIGHT_UNITS:
            # "개" 단위여도 환산 단가가 등록된 본초(생강/대조)는 개수×단가로 계산한다.
            piece_gram = PIECE_TO_GRAM.get(herb_name)
            if piece_gram is not None and raw_amount:
                value = _parse_gram_amount(raw_amount)
                grams = value * piece_gram if value is not None else 0.0
            else:
                grams = 0.0
        elif unit in ("g", "L") and raw_amount:
            value = _parse_gram_amount(raw_amount)
            if value is not None and value > 0:
                grams = value * L_TO_G if unit == "L" else value

        groups[pid]["herbs"].append({
            "name": herb_name, "grams": grams, "unit": unit, "amount": amount,
        })

    result = [groups[pid] for pid in order]
    for formula in result:
        _infer_uniform_blank_dose(formula["herbs"])
    return result
