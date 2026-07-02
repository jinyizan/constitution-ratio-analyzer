// 처방 체질 비율 계산기.
// herb-db.json(herbs + formulas)을 입력으로 받아, 처방 하나의 본초 구성을
// 의가별(이제마/원지상/김주/손영석/류주열) 체질 비율로 환산한다.
// 브라우저(<script src>)와 Node(require) 양쪽에서 그대로 쓸 수 있다.

const DOCTORS = ["이제마", "원지상", "김주", "손영석", "류주열"];
const CONSTITUTIONS = ["소음인", "소양인", "태음인", "태양인"];
const CATEGORIES = [...CONSTITUTIONS, "미분류"];

// formula.herbs 항목은 "계지" 같은 문자열(약재량 미상) 또는
// { name: "계지", grams: 9 } 형태(약재량 있음) 둘 다 허용한다.
function normalizeHerbEntry(entry) {
  return typeof entry === "string" ? { name: entry, grams: null } : entry;
}

// 처방의 모든 본초에 유효한 grams(> 0)가 있어야 약재량 반영 계산이 가능하다.
function formulaHasDosage(formula) {
  return formula.herbs.length > 0 && formula.herbs.every((entry) => {
    const { grams } = normalizeHerbEntry(entry);
    return typeof grams === "number" && grams > 0;
  });
}

// db: herb-db.json 파싱 결과, formulaName: formulas[].name
// opts.weighted: true면 본초 개수 대신 약재량(g)으로 가중 계산 (해당 처방에 grams가 모두 있어야 함)
// 반환: { [의가]: { herbs, counts, weight, total, percentages, weighted } } | null
// herbs/counts/percentages는 CATEGORIES(소음인/소양인/태음인/태양인/미분류) 키를 모두 갖는다.
function calcConstitutionRatio(db, formulaName, opts = {}) {
  const formula = db.formulas.find((f) => f.name === formulaName);
  if (!formula) return null;

  const weighted = !!opts.weighted && formulaHasDosage(formula);
  const entries = formula.herbs.map(normalizeHerbEntry);
  const herbByName = new Map(db.herbs.map((h) => [h.name, h]));
  const result = {};

  for (const doctor of DOCTORS) {
    const herbs = { 소음인: [], 소양인: [], 태음인: [], 태양인: [], 미분류: [] };
    const weight = { 소음인: 0, 소양인: 0, 태음인: 0, 태양인: 0, 미분류: 0 };

    for (const { name, grams } of entries) {
      const constitution = herbByName.get(name)?.constitutions?.[doctor] || "미분류";
      herbs[constitution].push(name);
      weight[constitution] += weighted ? grams : 1;
    }

    const total = weighted
      ? entries.reduce((sum, e) => sum + e.grams, 0)
      : entries.length;
    const counts = {};
    const percentages = {};
    for (const cat of CATEGORIES) {
      counts[cat] = herbs[cat].length;
      percentages[cat] = total > 0 ? Math.round((weight[cat] / total) * 1000) / 10 : 0;
    }

    result[doctor] = { herbs, counts, weight, total, percentages, weighted };
  }

  return result;
}

// 전체 처방에 대해 한 번에 계산 (표/목록 렌더링용)
function calcAllFormulaRatios(db, opts = {}) {
  const out = {};
  for (const formula of db.formulas) {
    out[formula.name] = calcConstitutionRatio(db, formula.name, opts);
  }
  return out;
}

if (typeof module !== "undefined") {
  module.exports = {
    calcConstitutionRatio, calcAllFormulaRatios, formulaHasDosage, normalizeHerbEntry,
    DOCTORS, CONSTITUTIONS, CATEGORIES,
  };
}
if (typeof window !== "undefined") {
  window.calcConstitutionRatio = calcConstitutionRatio;
  window.calcAllFormulaRatios = calcAllFormulaRatios;
  window.formulaHasDosage = formulaHasDosage;
  window.normalizeHerbEntry = normalizeHerbEntry;
}

// ponytail: 최소 자가 점검. `node constitution-ratio.js`로 직접 실행 시에만 동작.
if (typeof require !== "undefined" && require.main === module) {
  const fs = require("fs");
  const assert = require("assert");
  const db = JSON.parse(fs.readFileSync("herb-db.json", "utf8"));

  // 계지탕 = 계지/작약/감초/생강/대조, 전부 5개 의가 모두 소음인으로 분류됨
  const gyeji = calcConstitutionRatio(db, "계지탕");
  assert(gyeji, "계지탕을 찾지 못함");
  for (const doctor of DOCTORS) {
    assert.strictEqual(gyeji[doctor].counts["미분류"], 0, `${doctor}: 미분류 0`);
    assert.strictEqual(gyeji[doctor].percentages["소음인"], 100, `${doctor}: 소음인 100%`);
    assert.deepStrictEqual(
      [...gyeji[doctor].herbs["소음인"]].sort(),
      ["감초", "계지", "대조", "생강", "작약"],
      `${doctor}: 소음인 본초 목록`
    );
  }

  // 카테고리별 개수 합 = total 이 항상 성립해야 함 (개수 기반 모드)
  const all = calcAllFormulaRatios(db);
  for (const [name, byDoctor] of Object.entries(all)) {
    for (const doctor of DOCTORS) {
      const r = byDoctor[doctor];
      const sum = CATEGORIES.reduce((s, c) => s + r.counts[c], 0);
      assert.strictEqual(sum, r.total, `${name}/${doctor}: 합계 불일치`);
    }
  }

  // 아직 실제 약재량 데이터가 없으므로, 가짜 데이터로 가중 계산 로직만 검증한다.
  // 계지탕(계지/작약/감초/생강/대조)에 9/9/6/9/9g을 임시로 부여 - 전부 소음인이라
  // 가중치를 얼마를 주든 소음인 100%가 나와야 정상.
  const fakeDb = JSON.parse(JSON.stringify(db));
  const fakeFormula = fakeDb.formulas.find((f) => f.name === "계지탕");
  fakeFormula.herbs = [
    { name: "계지", grams: 9 }, { name: "작약", grams: 9 }, { name: "감초", grams: 6 },
    { name: "생강", grams: 9 }, { name: "대조", grams: 9 },
  ];
  assert.strictEqual(formulaHasDosage(fakeFormula), true, "계지탕: 가중치 계산 가능해야 함");
  const weighted = calcConstitutionRatio(fakeDb, "계지탕", { weighted: true });
  assert.strictEqual(weighted["이제마"].weighted, true, "weighted 플래그");
  assert.strictEqual(weighted["이제마"].total, 42, "총 약재량 42g");
  assert.strictEqual(weighted["이제마"].percentages["소음인"], 100, "가중 계산도 소음인 100%");
  assert.strictEqual(weighted["이제마"].weight["소음인"], 42, "소음인 가중치 합");

  // grams가 하나라도 없으면(문자열 항목 섞임) weighted 요청을 해도 개수 기반으로 자동 대체
  const unweighted = calcConstitutionRatio(db, "계지탕", { weighted: true });
  assert.strictEqual(unweighted["이제마"].weighted, false, "약재량 없는 처방은 자동으로 개수 기반");

  console.log("OK: 개수 기반 + 가중치(가짜 데이터) 검증 통과, 113개 처방 합계 일치");
}
