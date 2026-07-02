import re

import openpyxl

DOCTORS = ["이제마", "원지상", "김주", "손영석", "류주열"]


def load_constitution_effective(path="의가별 체질분류.xlsx"):
    """xlsx -> {의가: {본초명: 체질}}.

    2행 이제마가 기본 분류이고, 3행부터는 의가 자신의 행에 실린 본초만
    이제마 분류를 덮어쓰거나 새로 추가한다.
    """
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    constitutions = rows[0][1:5]

    raw = {}
    for row in rows[1:]:
        doctor = row[0]
        if not doctor:
            continue
        raw[doctor] = {}
        for const, cell in zip(constitutions, row[1:5]):
            if not cell:
                continue
            text = re.sub(r"\(총\d+종\)", "", cell)
            for token in text.split():
                herb = token.strip("*")
                if herb:
                    raw[doctor][herb] = const

    effective = {"이제마": dict(raw.get("이제마", {}))}
    for doctor in DOCTORS[1:]:
        effective[doctor] = dict(effective["이제마"])
        effective[doctor].update(raw.get(doctor, {}))
    return effective
