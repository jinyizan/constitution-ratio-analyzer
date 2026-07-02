from collections import Counter, defaultdict

CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩"


def composition_signature(herbs):
    return frozenset((h["name"], h["grams"], h["unit"]) for h in herbs)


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
    """subgroups: [{"herbs": [...]}, ...]. 각 항목에 "tag" 키를 채워 넣는다(제자리 수정)."""
    if len(subgroups) == 1:
        subgroups[0]["tag"] = None
        return

    name_sets = [set(h["name"] for h in sg["herbs"]) for sg in subgroups]
    core_names = set.intersection(*name_sets)

    any_name_diff = False
    for sg in subgroups:
        tag = _diff_tag_by_name(core_names, sg["herbs"])
        sg["tag"] = tag
        if tag:
            any_name_diff = True

    if not any_name_diff:
        # 본초 구성(이름)은 같고 용량만 다름 - 본초별 최빈 용량과 가장 차이나는 항목을 태그로 사용
        dose_lists = defaultdict(list)
        for sg in subgroups:
            for h in sg["herbs"]:
                if h["grams"] is not None:
                    dose_lists[h["name"]].append(h["grams"])
        mode_dose = {name: Counter(doses).most_common(1)[0][0] for name, doses in dose_lists.items()}
        for sg in subgroups:
            sg["tag"] = _diff_tag_by_dose(mode_dose, sg["herbs"])

    # 같은 태그가 여러 항목에 붙으면(예: 감초 용량만 다른 두 변형이 둘 다 "계지"로 구분되는 경우)
    # 순번을 덧붙여 구분한다. tag가 None인 항목(용량까지 완전히 대표값인 변형)은 그대로 둔다.
    by_tag = defaultdict(list)
    for sg in subgroups:
        by_tag[sg["tag"]].append(sg)
    for tag, group in by_tag.items():
        if tag is not None and len(group) > 1:
            for i, sg in enumerate(group):
                sg["tag"] = f"{tag}{CIRCLED[i]}"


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
