# 한의대 오계내과 교과서 처방 체질 비율 분석기 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 5개 한의대 내과학 교과서 처방 CSV + 한약재 정보 CSV + 의가별 체질분류표를 하나의 `ogye-db.json`으로 합치고, 기존 UI(index.html + constitution-ratio.js)를 확장해 계(간/심/비/폐/신) 필터가 있는 검색형 체질 비율 분석기를 만든다.

**Architecture:** Python 빌드 파이프라인(`ogye/` 패키지 + `build_ogye_db.py`)이 정적 JSON(`ogye-db.json`)을 생성하고, 브라우저는 그 JSON을 fetch해서 순수 클라이언트 사이드로 렌더링한다. 서버 없음, 빌드 시점과 런타임이 분리된 정적 사이트 구조.

**Tech Stack:** Python 3 stdlib(`csv`, `json`, `re`, `unittest`) + `openpyxl`(이미 설치됨), 바닐라 JS(프레임워크 없음), `python -m http.server`로 로컬 서빙.

## Global Constraints

- 새 Python 모듈은 stdlib만 사용한다(pytest 등 새 의존성 추가 금지) — 테스트는 `unittest`로 작성.
- 모든 명령은 프로젝트 루트(`C:\Users\KIM YE CHAN\Desktop\처방 체질 비율 분석기`)에서 실행한다.
- 텍스트북 CSV는 `utf-8-sig`, 정부 한약재 CSV는 `cp949`로 읽는다(인코딩이 다름, 확인됨).
- 기존 상한론 113처방 프로젝트 파일은 삭제하지 않고 `sanghanlon-113/`로 이동해 보존한다.
- `constitution-ratio.js`는 두 프로젝트가 공유하므로 루트에 남긴다.
- 원본 CSV 6개는 `.gitignore`에 이미 등록되어 있어 커밋되지 않는다 — 정상 동작이다.

---

## Task 0: 기존 프로젝트 아카이브

**Files:**
- Create: `sanghanlon-113/` (디렉터리)
- Modify: `sanghanlon-113/index.html` (이동 후 스크립트 경로 수정)
- Move: `herb-db.json`, `formulas.json`, `index.html`, `build_db.py` → `sanghanlon-113/`

**Interfaces:**
- Consumes: 없음 (파일 이동 작업)
- Produces: `sanghanlon-113/` 폴더에 기존 4개 파일. 루트에는 `constitution-ratio.js`만 남음(공유 파일).

- [ ] **Step 1: 폴더 생성 및 파일 이동**

```bash
mkdir sanghanlon-113
git mv herb-db.json sanghanlon-113/herb-db.json
git mv formulas.json sanghanlon-113/formulas.json
git mv build_db.py sanghanlon-113/build_db.py
git mv index.html sanghanlon-113/index.html
```

- [ ] **Step 2: 이동한 index.html의 스크립트 경로 수정**

`sanghanlon-113/index.html`에서 (한 줄 전부):

```html
<script src="constitution-ratio.js"></script>
```

를 다음으로 변경 (constitution-ratio.js가 이제 한 단계 위 루트에 있음, herb-db.json은 같은 폴더라 경로 변경 불필요):

```html
<script src="../constitution-ratio.js"></script>
```

- [ ] **Step 3: 검증**

```bash
cd sanghanlon-113 && python -m http.server 8843
```

브라우저 없이 확인: 새 터미널에서

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8843/index.html
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8843/herb-db.json
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8843/../constitution-ratio.js
```

세 응답 모두 `200`이어야 한다. 확인 후 서버 종료(Ctrl+C 또는 백그라운드 프로세스 종료).

- [ ] **Step 4: 커밋**

```bash
git add -A
git commit -m "chore: archive sanghanlon-113 project, keep constitution-ratio.js shared at root"
```

---

## Task 1: 교과서 CSV 로더

**Files:**
- Create: `ogye/__init__.py` (빈 파일)
- Create: `ogye/textbook_loader.py`
- Test: `ogye/test_textbook_loader.py`

**Interfaces:**
- Produces: `load_textbook_formulas(path: str, book_label: str) -> list[dict]`
  각 dict: `{"id": str, "name": str, "source": str, "herbs": [{"name": str, "grams": float|None, "unit": str}]}`

- [ ] **Step 1: 빈 패키지 파일 생성**

```bash
mkdir ogye
```

`ogye/__init__.py` 내용 (빈 파일):

```python
```

- [ ] **Step 2: 실패하는 테스트 작성**

`ogye/test_textbook_loader.py`:

```python
import csv
import os
import tempfile
import unittest

from textbook_loader import load_textbook_formulas

HEADER = ["처방아이디", "처방한글명", "처방한자명", "출전", "출처", "페이지", "증상한글명",
          "증상한자명", "일반인설명", "약재한글명", "약재한자명", "약재이명", "약재타입",
          "수치법", "약용부위", "귀경", "성", "미", "독성", "분류", "과명", "용량", "단위"]


def _row(pid, name, herb, dose, unit):
    row = {h: "" for h in HEADER}
    row.update({"처방아이디": pid, "처방한글명": name, "약재한글명": herb, "용량": dose, "단위": unit})
    return row


class TestLoadTextbookFormulas(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        with open(self.path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=HEADER)
            writer.writeheader()
            writer.writerow(_row("FO1", "계지탕", "계지", "9", "g"))
            writer.writerow(_row("FO1", "계지탕", "작약", "9", "g"))
            writer.writerow(_row("FO1", "계지탕", "", "", ""))  # 패딩 행 - 제거되어야 함
            writer.writerow(_row("FO2", "십조탕", "대극", "1", "각등분"))

    def tearDown(self):
        os.remove(self.path)

    def test_filters_blank_herb_rows_and_groups_by_id(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["id"], "FO1")
        self.assertEqual(result[0]["name"], "계지탕")
        self.assertEqual(result[0]["source"], "간계내과학")
        self.assertEqual(result[0]["herbs"], [
            {"name": "계지", "grams": 9.0, "unit": "g"},
            {"name": "작약", "grams": 9.0, "unit": "g"},
        ])

    def test_non_gram_unit_keeps_herb_but_grams_is_none(self):
        result = load_textbook_formulas(self.path, "간계내과학")
        self.assertEqual(result[1]["herbs"], [
            {"name": "대극", "grams": None, "unit": "각등분"},
        ])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: 테스트 실행해서 실패 확인**

```bash
python ogye/test_textbook_loader.py
```

Expected: `ModuleNotFoundError: No module named 'textbook_loader'`

- [ ] **Step 4: 구현 작성**

`ogye/textbook_loader.py`:

```python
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
```

- [ ] **Step 5: 테스트 실행해서 통과 확인**

```bash
python ogye/test_textbook_loader.py
```

Expected: `OK` (2 tests)

- [ ] **Step 6: 커밋**

```bash
git add ogye/__init__.py ogye/textbook_loader.py ogye/test_textbook_loader.py
git commit -m "feat: add textbook CSV loader with blank-row filtering"
```

---

## Task 2: 처방 중복 병합/태깅

**Files:**
- Create: `ogye/dedupe.py`
- Test: `ogye/test_dedupe.py`

**Interfaces:**
- Consumes: Task 1의 레코드 형태 `{"name", "source", "herbs": [{"name","grams","unit"}]}`
- Produces: `dedupe_formulas(records: list[dict]) -> list[dict]`
  각 dict: `{"name": str, "displayName": str, "source": list[str], "herbs": [{"name","grams","unit"}]}`

- [ ] **Step 1: 실패하는 테스트 작성**

`ogye/test_dedupe.py`:

```python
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
```

- [ ] **Step 2: 테스트 실행해서 실패 확인**

```bash
python ogye/test_dedupe.py
```

Expected: `ModuleNotFoundError: No module named 'dedupe'`

- [ ] **Step 3: 구현 작성**

`ogye/dedupe.py`:

```python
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
    # 순번을 덧붙여 구분한다. tag가 None인 항목이 여럿 남으면(원문 자체에 구분할 정보가 없는 진짜
    # 동률) 그마저도 순번을 붙인다 - 그렇지 않으면 UI에서 둘 다 같은 이름이 되어 하나를 영영
    # 선택할 수 없게 된다. tag가 None인 항목이 딱 하나뿐이면(완전히 대표값인 변형) 그대로 둔다.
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
```

- [ ] **Step 4: 테스트 실행해서 통과 확인**

```bash
python ogye/test_dedupe.py
```

Expected: `OK` (5 tests)

- [ ] **Step 5: 커밋**

```bash
git add ogye/dedupe.py ogye/test_dedupe.py
git commit -m "feat: add formula dedup/tagging logic for repeated citations"
```

---

## Task 3: 본초 매칭 (직접/정규화/별칭)

**Files:**
- Create: `ogye/herb_match.py`
- Test: `ogye/test_herb_match.py`

**Interfaces:**
- Produces:
  - `load_gov_herb_master(path: str) -> dict[str, dict]` (일반명 → CSV row)
  - `normalize_candidates(name: str) -> list[str]`
  - `match_herb(name: str, target_names: set[str]) -> tuple[str|None, str|None]` (matched_name, match_type)
  - `HERB_ALIASES: dict[str, str]`, `UNMATCHED_NOTES: dict[str, str]`

- [ ] **Step 1: 실패하는 테스트 작성**

`ogye/test_herb_match.py`:

```python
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
```

- [ ] **Step 2: 테스트 실행해서 실패 확인**

```bash
python ogye/test_herb_match.py
```

Expected: `ModuleNotFoundError: No module named 'herb_match'`

- [ ] **Step 3: 구현 작성**

`ogye/herb_match.py`:

```python
import csv

# 관찰된 상위 미매칭 사례에서 확인된 포제 접두어 / 부위 접미어.
# 데이터 기반으로 골랐고, 매칭 성공 시에만 적용되므로(대상 이름 집합에 실제로 있어야 함)
# 오탐 위험은 낮다. 커버리지 리포트를 보고 필요하면 추가한다.
PREFIXES = ["생", "적"]
SUFFIXES = ["육", "신", "피", "상", "용", "미", "인"]

# 접두/접미어 정규화로 풀리지 않는, 사용 빈도 상위 본초의 수작업 별칭
HERB_ALIASES = {
    "패모": "절패모",
    "귤홍": "진피",
    "두중": "두충",
    "죽엽": "담죽엽",
    "천초": "산초",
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
```

- [ ] **Step 4: 테스트 실행해서 통과 확인**

```bash
python ogye/test_herb_match.py
```

Expected: `OK` (6 tests)

- [ ] **Step 5: 커밋**

```bash
git add ogye/herb_match.py ogye/test_herb_match.py
git commit -m "feat: add herb name matching (exact/normalized/alias) for gov CSV and constitution table"
```

---

## Task 4: 체질분류 로더

**Files:**
- Create: `ogye/constitution.py`
- Test: `ogye/test_constitution.py`

**Interfaces:**
- Produces: `load_constitution_effective(path="의가별 체질분류.xlsx") -> dict[doctor, dict[herb, constitution]]`, `DOCTORS: list[str]`

- [ ] **Step 1: 실패하는 테스트 작성**

`ogye/test_constitution.py` (실제 xlsx 파일을 읽는 스모크 테스트 — 프로젝트 루트에서 실행한다는 전제):

```python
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
```

- [ ] **Step 2: 테스트 실행해서 실패 확인 (프로젝트 루트에서)**

```bash
python ogye/test_constitution.py
```

Expected: `ModuleNotFoundError: No module named 'constitution'`

- [ ] **Step 3: 구현 작성**

`ogye/constitution.py`:

```python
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
```

- [ ] **Step 4: 테스트 실행해서 통과 확인 (프로젝트 루트에서)**

```bash
python ogye/test_constitution.py
```

Expected: `OK` (2 tests)

- [ ] **Step 5: 커밋**

```bash
git add ogye/constitution.py ogye/test_constitution.py
git commit -m "feat: add constitution classification loader (moved from sanghanlon build_db.py)"
```

---

## Task 5: 빌드 오케스트레이터

**Files:**
- Create: `build_ogye_db.py`

**Interfaces:**
- Consumes: `ogye.textbook_loader.load_textbook_formulas`, `ogye.dedupe.dedupe_formulas`,
  `ogye.herb_match.{load_gov_herb_master, match_herb, UNMATCHED_NOTES}`,
  `ogye.constitution.{load_constitution_effective, DOCTORS}`
- Produces: `ogye-db.json` — `{"herbs": [...], "formulas": [...]}` (형식은 기존 `herb-db.json`과 동일 +
  `formulas[].displayName`/`source`, `herbs[].grams`/`unit`가 항상 객체 형태)

- [ ] **Step 1: 구현 작성**

`build_ogye_db.py`:

```python
import json

from ogye.constitution import DOCTORS, load_constitution_effective
from ogye.dedupe import dedupe_formulas
from ogye.herb_match import UNMATCHED_NOTES, load_gov_herb_master, match_herb
from ogye.textbook_loader import load_textbook_formulas

BOOKS = [
    ("간계내과학", "한국한의학연구원_한의대 간계내과학 교과서 처방 데이터_20241126.csv"),
    ("심계내과학", "한국한의학연구원_한의대 심계내과학 교과서 처방 데이터_20241126.csv"),
    ("비계내과학", "한국한의학연구원_한의대 비계내과학 교과서 처방 데이터_20241126.csv"),
    ("폐계내과학", "한국한의학연구원_한의대 폐계내과학 교과서 처방 데이터_20241126.csv"),
    ("신계내과학", "한국한의학연구원_한의대 신계내과학 교과서 처방 데이터_20241126.csv"),
]

GOV_CSV_PATH = "한국한의약진흥원_한약재 정보_20251202.csv"
OUT_PATH = "ogye-db.json"


def build_herbs(formulas, gov_master, constitution_effective):
    gov_names = set(gov_master.keys())
    constitution_names = set(constitution_effective["이제마"].keys())
    for doctor in DOCTORS[1:]:
        constitution_names |= set(constitution_effective[doctor].keys())

    all_herb_names = sorted({h["name"] for f in formulas for h in f["herbs"]})

    herbs = []
    matched_count = 0
    for name in all_herb_names:
        gov_match, gov_type = match_herb(name, gov_names)
        const_match, const_type = match_herb(name, constitution_names)

        if gov_match:
            row = gov_master[gov_match]
            entry = {
                "name": name,
                "csvId": row["한약재아이디"],
                "csvName": row["일반명"],
                "englishName": row["영문명"] or None,
                "latinName": row["라틴명"] or None,
                "originSpecies": row["기원종목록"] or None,
                "scientificNames": row["학명목록"] or None,
                "part": row["약용부위"] or None,
                "matched": True,
                "matchType": gov_type,
            }
            matched_count += 1
        else:
            entry = {
                "name": name, "csvId": None, "csvName": None, "englishName": None,
                "latinName": None, "originSpecies": None, "scientificNames": None,
                "part": None, "matched": False, "matchType": "unmatched",
                "note": UNMATCHED_NOTES.get(name, "미확인"),
            }

        constitutions = {
            doctor: (constitution_effective[doctor].get(const_match) if const_match else None)
            for doctor in DOCTORS
        }
        entry["constitutions"] = constitutions
        entry["constitutionMatchType"] = (
            "unclassified" if all(v is None for v in constitutions.values()) else const_type
        )
        herbs.append(entry)

    return herbs, matched_count


def main():
    records = []
    for book_label, path in BOOKS:
        records.extend(load_textbook_formulas(path, book_label))
    print(f"원본 처방 인용 수: {len(records)}")

    formulas = dedupe_formulas(records)
    print(f"중복 병합 후 처방 수: {len(formulas)}")

    gov_master = load_gov_herb_master(GOV_CSV_PATH)
    constitution_effective = load_constitution_effective()

    herbs, matched_count = build_herbs(formulas, gov_master, constitution_effective)
    classified = sum(1 for h in herbs if h["constitutionMatchType"] != "unclassified")
    print(f"본초 {len(herbs)}개 중 CSV 매칭 {matched_count}개, 체질 분류 {classified}개")

    json.dump(
        {"herbs": herbs, "formulas": formulas},
        open(OUT_PATH, "w", encoding="utf-8"),
        ensure_ascii=False,
        indent=2,
    )
    print(f"wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 실행**

```bash
python build_ogye_db.py
```

Expected (대략적인 숫자 — 정확한 값은 실행 결과로 확인하고 이 스텝의 "실패 조건"만 지킨다):
- 콘솔에 4줄 출력, 에러 없이 종료
- 처방 수: 원본 인용 수(수천) → 병합 후 수(대략 1,500~2,500 사이)로 크게 줄어듦
- 본초 CSV 매칭률이 대략 90% 이상(직접 373개 + 정규화/별칭으로 상당수 추가 복구)

실패 조건: 스택트레이스가 나오거나, 병합 후 처방 수가 원본 인용 수와 같으면(중복 제거가 전혀
안 된 것) 버그다 — Task 2로 돌아가 점검한다.

- [ ] **Step 3: 산출물 스키마 확인**

```bash
python -c "
import json
d = json.load(open('ogye-db.json', encoding='utf-8'))
print('herbs:', len(d['herbs']), 'formulas:', len(d['formulas']))
sample = d['formulas'][0]
assert 'displayName' in sample and 'source' in sample and isinstance(sample['source'], list)
assert all(isinstance(h, dict) and 'grams' in h and 'unit' in h for h in sample['herbs'])
print('schema OK, sample:', sample['displayName'], sample['source'])
"
```

Expected: `schema OK, sample: ...` 에러 없이 출력.

- [ ] **Step 4: 커밋**

```bash
git add build_ogye_db.py ogye-db.json
git commit -m "feat: build ogye-db.json from 5 textbook CSVs + gov herb CSV + constitution table"
```

---

## Task 6: constitution-ratio.js를 다중 동명 처방 데이터셋에 안전하게 만들기

새 데이터셋은 서로 다른 `displayName`을 가진 여러 처방이 같은 `name`을 공유할 수 있다(예:
"소청룡탕(계지)"와 "소청룡탕(육계)"는 둘 다 `name: "소청룡탕"`). 현재 `constitution-ratio.js`는
`f.name`으로만 처방을 찾기 때문에 이런 경우 항상 첫 번째 항목만 찾는 버그가 있다.

**Files:**
- Modify: `constitution-ratio.js:13-15` (`calcConstitutionRatio`의 조회 로직)
- Modify: `constitution-ratio.js:43-49` (`calcAllFormulaRatios`의 반환 형태)
- Modify: `constitution-ratio.js:60-91` (자가 점검 블록 전체 교체)

**Interfaces:**
- `calcConstitutionRatio(db, formulaName, opts)`의 시그니처는 그대로. 이제 `formulaName`은
  `displayName`(있으면) 또는 `name`(없으면, 기존 상한론 데이터 호환)과 매칭한다.
- `calcAllFormulaRatios(db, opts)`의 반환 타입이 `object`에서 `Array<{name, ratios}>`로 바뀐다
  (이 함수를 쓰는 곳은 이 파일의 자가 점검뿐이라 외부 영향 없음).

- [ ] **Step 1: 처방 조회 로직 수정**

현재:
```js
  const formula = db.formulas.find((f) => f.name === formulaName);
```

변경:
```js
  const formula = db.formulas.find((f) => (f.displayName || f.name) === formulaName);
```

- [ ] **Step 2: `calcAllFormulaRatios` 반환 형태 변경**

현재:
```js
function calcAllFormulaRatios(db, opts = {}) {
  const out = {};
  for (const formula of db.formulas) {
    out[formula.name] = calcConstitutionRatio(db, formula.name, opts);
  }
  return out;
}
```

변경:
```js
function calcAllFormulaRatios(db, opts = {}) {
  return db.formulas.map((formula) => {
    const key = formula.displayName || formula.name;
    return { name: key, ratios: calcConstitutionRatio(db, key, opts) };
  });
}
```

- [ ] **Step 3: 자가 점검을 데이터셋-무관하게 교체**

현재 파일 끝의 `if (typeof require !== "undefined" && require.main === module) { ... }` 블록
전체를 다음으로 교체한다(더 이상 "계지탕"을 하드코딩하지 않고, 인자로 받은 아무 DB 파일에 대해
동작한다. 기본값은 새 프로젝트의 `ogye-db.json`):

```js
if (typeof require !== "undefined" && require.main === module) {
  const fs = require("fs");
  const assert = require("assert");
  const dbPath = process.argv[2] || "ogye-db.json";
  const db = JSON.parse(fs.readFileSync(dbPath, "utf8"));

  assert(db.formulas.length > 0, "처방이 비어 있음");
  assert(db.herbs.length > 0, "본초가 비어 있음");

  // 카테고리별 개수 합 = total 이 항상 성립해야 함 (개수 기반 모드)
  const all = calcAllFormulaRatios(db);
  for (const { name, ratios } of all) {
    for (const doctor of DOCTORS) {
      const r = ratios[doctor];
      const sum = CATEGORIES.reduce((s, c) => s + r.counts[c], 0);
      assert.strictEqual(sum, r.total, `${name}/${doctor}: 합계 불일치`);
    }
  }

  // 약재량이 있는 처방 하나를 찾아 가중 계산도 합계가 맞는지 검증
  const dosedFormula = db.formulas.find((f) => formulaHasDosage(f));
  if (dosedFormula) {
    const key = dosedFormula.displayName || dosedFormula.name;
    const weighted = calcConstitutionRatio(db, key, { weighted: true });
    for (const doctor of DOCTORS) {
      const r = weighted[doctor];
      assert.strictEqual(r.weighted, true, `${key}/${doctor}: weighted 플래그`);
      const weightSum = CATEGORIES.reduce((s, c) => s + r.weight[c], 0);
      assert.strictEqual(weightSum, r.total, `${key}/${doctor}: 가중치 합계 불일치`);
    }
    console.log(`가중치 검증에 사용된 처방: ${key} (총 ${weighted["이제마"].total}g)`);
  } else {
    console.log("경고: 약재량(g) 데이터가 있는 처방이 하나도 없음 - 가중치 로직 미검증");
  }

  console.log(`OK: ${dbPath} 기준 처방 ${db.formulas.length}개, 본초 ${db.herbs.length}개 - 합계 검증 통과`);
}
```

- [ ] **Step 4: 실행해서 확인**

```bash
node constitution-ratio.js ogye-db.json
```

Expected: `가중치 검증에 사용된 처방: ...` 와 `OK: ogye-db.json 기준 처방 N개, 본초 M개 - 합계 검증 통과`
가 에러 없이 출력된다.

기존 상한론 데이터로도 여전히 동작하는지 확인(하위 호환 검증):

```bash
node constitution-ratio.js sanghanlon-113/herb-db.json
```

Expected: 마찬가지로 `OK: sanghanlon-113/herb-db.json 기준 처방 113개, ...` 출력.

- [ ] **Step 5: 커밋**

```bash
git add constitution-ratio.js
git commit -m "fix: support formulas sharing the same name via displayName, make self-check dataset-agnostic"
```

---

## Task 7: index.html — 계 필터 + 새 스키마 대응

기존 `sanghanlon-113/index.html`을 베이스로 새 루트 `index.html`을 만든다. 차트/툴팁/표
보기/약재량 토글 로직은 그대로 재사용하고, 아래 변경만 적용한다.

**Files:**
- Create: `index.html` (`sanghanlon-113/index.html`을 복사한 뒤 아래 diff 적용)

**Interfaces:**
- Consumes: `constitution-ratio.js`의 `calcConstitutionRatio`, `calcAllFormulaRatios`,
  `formulaHasDosage`, `normalizeHerbEntry`, `DOCTORS`, `CONSTITUTIONS`, `CATEGORIES` (변경 없음)
- Consumes: `ogye-db.json`의 `formulas[].{name, displayName, source, herbs}`

- [ ] **Step 1: 파일 복사**

```bash
cp sanghanlon-113/index.html index.html
```

- [ ] **Step 2: fetch 경로 변경**

`index.html`에서:
```js
    const res = await fetch("herb-db.json");
    if (!res.ok) throw new Error(`herb-db.json ${res.status}`);
```
을
```js
    const res = await fetch("ogye-db.json");
    if (!res.ok) throw new Error(`ogye-db.json ${res.status}`);
```
로 변경. 같은 함수의 에러 메시지 문자열도 `"herb-db.json을 불러오지 못했습니다..."` →
`"ogye-db.json을 불러오지 못했습니다..."`로 변경.

- [ ] **Step 3: 제목/부제 변경**

```html
<title>처방 체질 비율 분석기</title>
```
을
```html
<title>한의대 오계내과 처방 체질 비율 분석기</title>
```
로 변경.

```html
  <h1>처방 체질 비율 분석기</h1>
  <p class="subtitle">상한론 처방 113개 · 이제마·원지상·김주·손영석·류주열 5개 의가 기준 체질본초 비율</p>
```
을
```html
  <h1>한의대 오계내과 교과서 처방 체질 비율 분석기</h1>
  <p class="subtitle">간계·심계·비계·폐계·신계내과학 교과서 처방 · 이제마·원지상·김주·손영석·류주열 5개 의가 기준 체질본초 비율</p>
```
로 변경.

- [ ] **Step 4: 계 필터 칩 마크업 추가**

검색창 `<div class="controls">` 바로 앞에 추가:

```html
  <div class="chip-row" id="chip-row">
    <button type="button" class="chip" data-book="" aria-pressed="true">전체</button>
    <button type="button" class="chip" data-book="간계내과학" aria-pressed="false">간계</button>
    <button type="button" class="chip" data-book="심계내과학" aria-pressed="false">심계</button>
    <button type="button" class="chip" data-book="비계내과학" aria-pressed="false">비계</button>
    <button type="button" class="chip" data-book="폐계내과학" aria-pressed="false">폐계</button>
    <button type="button" class="chip" data-book="신계내과학" aria-pressed="false">신계</button>
  </div>
```

- [ ] **Step 5: 칩 CSS 추가**

`</style>` 바로 앞에 추가:

```css
  .chip-row { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
  .chip {
    font-size: 13px; padding: 6px 12px; border-radius: 999px;
    border: 1px solid var(--border); background: var(--surface-1);
    color: var(--text-secondary); cursor: pointer;
  }
  .chip[aria-pressed="true"] {
    background: var(--text-primary); color: var(--surface-1); border-color: var(--text-primary);
  }
```

- [ ] **Step 6: 콤보박스가 표시 이름 + 계 필터를 쓰도록 로직 수정**

`main()` 안의 다음 블록을 찾는다:

```js
  const input = document.getElementById("formula-input");
  const listbox = document.getElementById("formula-listbox");
  const weightToggle = document.getElementById("weight-toggle");
  const weightToggleLabel = document.getElementById("weight-toggle-label");
  const allNames = db.formulas.map((f) => f.name);
  let currentNames = [];
  let activeIndex = -1;
```

다음으로 교체(처방 조회를 `displayName` 기준으로 바꾸고, 계 필터에 따라 풀을 다시 계산):

```js
  const input = document.getElementById("formula-input");
  const listbox = document.getElementById("formula-listbox");
  const weightToggle = document.getElementById("weight-toggle");
  const weightToggleLabel = document.getElementById("weight-toggle-label");
  let activeBook = "";
  let pool = [];
  let currentNames = [];
  let activeIndex = -1;

  function displayNameOf(f) {
    return f.displayName || f.name;
  }
  function refreshPool() {
    pool = db.formulas
      .filter((f) => !activeBook || f.source.includes(activeBook))
      .map(displayNameOf);
  }
  refreshPool();
```

- [ ] **Step 7: 처방 조회를 name → displayName 기준으로 수정**

```js
  function renderFormula(name) {
    const formula = db.formulas.find((f) => f.name === name);
    if (!formula) return;
```

를

```js
  function renderFormula(name) {
    const formula = db.formulas.find((f) => displayNameOf(f) === name);
    if (!formula) return;
```

로 변경.

- [ ] **Step 8: `orderedNames`가 `allNames` 대신 `pool`을 쓰고, 결과를 상위 200개로 제한하도록 수정**

```js
  function orderedNames(query) {
    const q = query.trim().toLowerCase();
    if (!q) return allNames;
    const matches = allNames.filter((n) => n.toLowerCase().includes(q));
    const rest = allNames.filter((n) => !n.toLowerCase().includes(q));
    return [...matches, ...rest];
  }
```

를

```js
  function orderedNames(query) {
    const q = query.trim().toLowerCase();
    const ordered = !q
      ? pool
      : [
          ...pool.filter((n) => n.toLowerCase().includes(q)),
          ...pool.filter((n) => !n.toLowerCase().includes(q)),
        ];
    return ordered.slice(0, 200);
  }
```

로 변경.

- [ ] **Step 9: 칩 클릭 핸들러와 초기 렌더링 연결**

```js
  input.value = db.formulas[0].name;
  renderFormula(input.value);
```

를 (표시 이름 기준 초기값 + 칩 이벤트 등록)

```js
  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll(".chip").forEach((c) => c.setAttribute("aria-pressed", "false"));
      chip.setAttribute("aria-pressed", "true");
      activeBook = chip.dataset.book;
      refreshPool();
      input.value = pool[0] || "";
      renderListbox(input.value);
      closeListbox();
      renderFormula(input.value);
    });
  });

  input.value = displayNameOf(db.formulas[0]);
  renderFormula(input.value);
```

로 변경.

- [ ] **Step 10: 목록 항목에 출처 태그 표시**

`renderListbox` 안의 옵션 생성 부분:

```js
      li.appendChild(highlightMatch(name, query));
```

바로 다음 줄에 출처 태그를 추가:

```js
      const formula = db.formulas.find((f) => displayNameOf(f) === name);
      if (formula) {
        const tag = document.createElement("span");
        tag.className = "combobox-option-source";
        tag.textContent = ` [${formula.source.join(", ")}]`;
        li.appendChild(tag);
      }
```

그리고 CSS에 다음을 추가:

```css
  .combobox-option-source { color: var(--text-muted); font-size: 12px; }
```

- [ ] **Step 11: 정적 검사**

```bash
python -c "
import re
html = open('index.html', encoding='utf-8').read()
scripts = re.findall(r'<script>(.*?)</script>', html, re.S)
open('_inline_check.js', 'w', encoding='utf-8').write(scripts[0])
"
node --check _inline_check.js && echo "syntax OK"
rm _inline_check.js
```

Expected: `syntax OK`

- [ ] **Step 12: 커밋**

```bash
git add index.html
git commit -m "feat: add ogye index.html with book filter chips and displayName-based lookup"
```

---

## Task 8: 통합 검증

**Files:** 없음 (검증만)

- [ ] **Step 1: 로컬 서버 구동**

```bash
python -m http.server 8844
```

- [ ] **Step 2: 파일 서빙 확인**

새 터미널에서:

```bash
curl -s -o /dev/null -w "index: %{http_code}\n" http://localhost:8844/index.html
curl -s -o /dev/null -w "db: %{http_code}\n" http://localhost:8844/ogye-db.json
curl -s -o /dev/null -w "js: %{http_code}\n" http://localhost:8844/constitution-ratio.js
```

Expected: 세 줄 모두 `200`.

- [ ] **Step 3: 브라우저로 수동 확인**

`http://localhost:8844/`을 열어:
1. 계 필터 칩 클릭 시 검색 목록이 해당 계 처방으로만 좁혀지는지
2. 검색창에 "소청룡탕" 입력 시 계지/육계 변형이 각각 다른 항목으로 나오는지
3. 약재량이 g로만 구성된 처방(예: 위 검증에서 `가중치 검증에 사용된 처방`으로 출력된 이름)에서
   "약재량(g) 반영" 체크박스가 활성화되고 체크 시 비율이 바뀌는지
4. 표 보기 토글, 툴팁 호버가 기존과 동일하게 동작하는지

브라우저 확장이 연결되지 않으면 이 스텝은 사용자가 직접 확인하고 결과를 알려달라고 요청한다.

- [ ] **Step 4: 최종 커밋**

```bash
git add -A
git commit -m "chore: verify ogye formula analyzer end-to-end"
```
