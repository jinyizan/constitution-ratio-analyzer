import csv


def load_textbook_formulas(path, book_label):
    """CSV 한 권 분량을 읽어 처방아이디별로 그룹핑한 레코드 리스트를 반환한다.
    약재한글명이 빈 문자열인 패딩 행은 제거한다.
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
        grams = None
        if unit == "g":
            try:
                amount = float(row["용량"].strip())
                if amount > 0:
                    grams = amount
            except ValueError:
                grams = None
        groups[pid]["herbs"].append({"name": herb_name, "grams": grams, "unit": unit})

    return [groups[pid] for pid in order]
