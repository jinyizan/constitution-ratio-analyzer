from collections import Counter, defaultdict

CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩"


def composition_signature(herbs):
    # amount(원본 용량 문자열)도 포함한다 - 合/개/cm처럼 grams가 항상 None인 단위는
    # amount가 달라도 grams만 보면 같은 조성으로 잘못 합쳐질 수 있다(예: 두시 1合 vs 10合).
    # inferred(공백 본초에 형제 본초 용량을 추론해 채운 것)도 포함한다 - 표시상으로는
    # 똑같이 공백이라도 계산에 쓰이는 grams 출처가 다르면 다른 조성으로 취급한다.
    return frozenset(
        (h["name"], h["grams"], h["unit"], h.get("amount"), h.get("inferred", False))
        for h in herbs
    )


def _diff_tag_by_name(core_names, herbs):
    distinguishing = sorted(h["name"] for h in herbs if h["name"] not in core_names)
    return "·".join(distinguishing) if distinguishing else None


def _diff_tag_by_dose(mode_dose, herbs):
    best = None
    best_gap = -1
    for h in herbs:
        ref = mode_dose.get(h["name"])
        if ref is None or h["grams"] is None:
            continue
        gap = abs(h["grams"] - ref)
        if gap > best_gap:
            best_gap = gap
            best = h
    if best is None or best_gap <= 0:
        return None
    return f"{best['name']}{best['grams']:g}{best['unit']}"


def _assign_tags(subgroups):
    """subgroups: [{"herbs": [...]}, ...]. 각 항목에 "tag" 키를 채워 넣는다(제자리 수정).

    이름 차이 태그를 먼저 전 항목에 매긴 뒤, 이름 차이가 없는(= core와 동일한) 항목들끼리만
    따로 용량 차이로 재구분한다. 전체를 "이름 차이가 하나라도 있으면 용량 비교를 아예 건너뛴다"는
    전역 플래그로 게이팅하면, 이름이 다른 변형과 이름이 같은(용량만 다른) 변형이 한 그룹에 섞일 때
    후자끼리 전부 tag=None이 되어 서로 구분 안 된 채 조용히 충돌한다(실제 교과서 데이터의 "생맥산"
    사례에서 관찰됨: 부자·산수유가 추가된 변형 때문에 나머지 4개의 용량-차이 변형이 전부 태그 없이
    "생맥산"으로 뭉쳐버림). 이름 차이 유무를 "이름이 같은 항목들끼리의" 지역적 판단으로 바꿔 해결한다.
    """
    if len(subgroups) == 1:
        subgroups[0]["tag"] = None
        return

    name_sets = [set(h["name"] for h in sg["herbs"]) for sg in subgroups]
    core_names = set.intersection(*name_sets)

    for sg in subgroups:
        sg["tag"] = _diff_tag_by_name(core_names, sg["herbs"])

    # 이름 차이로 구분되지 않은(core와 동일한 이름 구성) 항목이 둘 이상이면, 그들끼리만 용량 차이로 재구분
    untagged = [sg for sg in subgroups if sg["tag"] is None]
    if len(untagged) > 1:
        dose_lists = defaultdict(list)
        for sg in untagged:
            for h in sg["herbs"]:
                if h["grams"] is not None:
                    dose_lists[h["name"]].append(h["grams"])
        mode_dose = {name: Counter(doses).most_common(1)[0][0] for name, doses in dose_lists.items()}
        for sg in untagged:
            sg["tag"] = _diff_tag_by_dose(mode_dose, sg["herbs"])

    # 용량 차이로도 못 가른(둘 다 tag=None인) 완전 동률이 남으면, "용량 정보가 아예 없는" 항목과
    # "있는" 항목으로 최후 구분한다 - 책마다 용량을 명시하거나 각등분/공란으로 남기는 실제 사례
    # (예: 사군자탕)에서 발생. 한쪽에만 용량 정보가 있을 때만 적용한다(둘 다 없으면 구분할 정보 자체가 없음).
    still_tied = [sg for sg in untagged if sg["tag"] is None]
    if len(still_tied) > 1:
        no_dose = [sg for sg in still_tied if not any(h["grams"] is not None for h in sg["herbs"])]
        has_dose = [sg for sg in still_tied if any(h["grams"] is not None for h in sg["herbs"])]
        if no_dose and has_dose:
            for sg in no_dose:
                sg["tag"] = "용량미상"

    # 위 전체-처방 단위 판정으로도 못 가른 경우(둘 다 "용량이 있긴 있음")가 남을 수 있다 - 예:
    # 대함흉환은 두 변형 모두 대부분 본초에 용량이 있지만 "감수" 하나만 한쪽엔 있고 한쪽엔 없다.
    # 이런 케이스는 본초 단위로 유무를 비교해 그 본초명을 태그로 쓴다(예: "감수2g" vs "감수미상").
    still_tied = [sg for sg in untagged if sg["tag"] is None]
    if len(still_tied) > 1:
        herb_names = [h["name"] for h in still_tied[0]["herbs"]]
        for name in herb_names:
            values = []
            for sg in still_tied:
                h = next((h for h in sg["herbs"] if h["name"] == name), None)
                values.append(h["grams"] if h else None)
            if any(v is None for v in values) and any(v is not None for v in values):
                for sg, v in zip(still_tied, values):
                    sg["tag"] = f"{name}{v:g}g" if v is not None else f"{name}미상"
                break

    # 같은 태그가 여러 항목에 붙으면(예: 감초 용량만 다른 두 변형이 둘 다 "계지"로 구분되는 경우)
    # 순번을 덧붙여 구분한다. tag가 None인 항목(용량 정보 자체가 없어 끝까지 구분 못한 변형)도
    # 2개 이상 모이면 순번만으로 구분한다(선택 UI에서 첫 항목만 찾아지는 것을 방지).
    by_tag = defaultdict(list)
    for sg in subgroups:
        by_tag[sg["tag"]].append(sg)
    for tag, group in by_tag.items():
        if len(group) > 1:
            prefix = tag if tag is not None else ""
            for i, sg in enumerate(group):
                sg["tag"] = f"{prefix}{CIRCLED[i]}"


def dedupe_formulas(records):
    by_name = defaultdict(list)
    for r in records:
        by_name[r["name"]].append(r)

    result = []
    for name, recs in by_name.items():
        by_sig = {}
        order = []
        for r in recs:
            sig = composition_signature(r["herbs"])
            if sig not in by_sig:
                by_sig[sig] = {"herbs": r["herbs"], "records": []}
                order.append(sig)
            by_sig[sig]["records"].append(r)

        subgroups = [by_sig[sig] for sig in order]
        _assign_tags(subgroups)

        for sg in subgroups:
            sources = sorted({rec["source"] for rec in sg["records"]})
            display_name = f"{name}({sg['tag']})" if sg["tag"] else name
            result.append({
                "name": name,
                "displayName": display_name,
                "source": sources,
                "herbs": sg["herbs"],
            })

    return result
