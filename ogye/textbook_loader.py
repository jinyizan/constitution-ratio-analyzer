import csv

L_TO_G = 1000  # "L" 단위는 1L=1000g으로 환산한다(물 밀도 기준 근사치).

# 무게로 환산할 수 없는 단위(소량/合/개/cm)는 약재량 반영 계산에서 0g으로 취급한다 -
# 실제 0g이라는 뜻이 아니라 "계산에는 포함하되 무게는 없는 것으로 친다"는 사용자 지정 규칙.
# "각등분"만 예외로 남긴다 - 등분 기준이 되는 총량 자체가 없어 0으로도 표현할 수 없다.
ZERO_WEIGHT_UNITS = {"소량", "合", "개", "cm"}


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
            grams = 0.0
        elif unit in ("g", "L"):
            try:
                value = float(raw_amount)
                if value > 0:
                    grams = value * L_TO_G if unit == "L" else value
            except ValueError:
                grams = None

        groups[pid]["herbs"].append({
            "name": herb_name, "grams": grams, "unit": unit, "amount": amount,
        })

    return [groups[pid] for pid in order]
