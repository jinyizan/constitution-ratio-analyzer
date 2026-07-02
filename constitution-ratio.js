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

// 처방의 모든 본초에 grams 값이 정해져 있어야 약재량 반영 계산이 가능하다.
// "소량"은 grams=0으로 취급된다(실제 0g이 아니라 "계산엔 포함하되 무게는 0"이라는
// 지정 규칙) - 0도 유효한 값이므로 grams>0이 아니라 숫자인지만 확인한다.
function formulaHasDosage(formula) {
  return formula.herbs.length > 0 && formula.herbs.every((entry) => {
    const { grams } = normalizeHerbEntry(entry);
    return typeof grams === "number";
  });
}

// 소수 덧셈에서 생기는 이진 부동소수점 표현 오차를 제거한다
// (예: 3.75+3.75+1.88 계산 시 9.379999999999999가 되는 문제).
// 실제 약재 용량 데이터는 소수점 6자리보다 훨씬 낮은 정밀도이므로, 1e-6 단위로
// 반올림해도 진짜 값(정수든, 소수점 3자리든)은 그대로 보존되고 노이즈만 사라진다.
function roundGrams(value) {
  return Math.round(value * 1e6) / 1e6;
}

// db: herb-db.json 파싱 결과, formulaName: formulas[].name
// opts.weighted: true면 본초 개수 대신 약재량(g)으로 가중 계산 (해당 처방에 grams가 모두 있어야 함)
// 반환: { [의가]: { herbs, counts, weight, total, percentages, weighted } } | null
// herbs/counts/percentages는 CATEGORIES(소음인/소양인/태음인/태양인/미분류) 키를 모두 갖는다.
function calcConstitutionRatio(db, formulaName, opts = {}) {
  const formula = db.formulas.find((f) => (f.displayName || f.name) === formulaName);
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
    for (const cat of CATEGORIES) {
      weight[cat] = roundGrams(weight[cat]);
    }

    const total = roundGrams(
      weighted ? entries.reduce((sum, e) => sum + e.grams, 0) : entries.length
    );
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
  return db.formulas.map((formula) => {
    const key = formula.displayName || formula.name;
    return { name: key, ratios: calcConstitutionRatio(db, key, opts) };
  });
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

// ponytail: 최소 자가 점검. `node constitution-ratio.js [db경로]`로 직접 실행 시에만 동작.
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

  // 약재량이 있는 처방 전부에 대해 가중 계산 합계와 표시값에 부동소수점 노이즈가
  // 없는지 검증한다. weightSum은 이미 반올림된 카테고리별 값을 다시 더한 것이라
  // 재합산 과정에서 1e-6 미만의 새 오차가 생길 수 있으므로 엡실론 허용 비교를 쓴다.
  const dosedFormulas = db.formulas.filter((f) => formulaHasDosage(f));
  if (dosedFormulas.length > 0) {
    for (const f of dosedFormulas) {
      const key = f.displayName || f.name;
      const weighted = calcConstitutionRatio(db, key, { weighted: true });
      for (const doctor of DOCTORS) {
        const r = weighted[doctor];
        assert.strictEqual(r.weighted, true, `${key}/${doctor}: weighted 플래그`);
        for (const c of CATEGORIES) {
          assert(String(r.weight[c]).length <= 10, `${key}/${doctor}/${c}: 부동소수점 노이즈 (${r.weight[c]})`);
        }
        assert(String(r.total).length <= 10, `${key}/${doctor}: total에 부동소수점 노이즈 (${r.total})`);
        const weightSum = CATEGORIES.reduce((s, c) => s + r.weight[c], 0);
        assert(Math.abs(weightSum - r.total) < 1e-6, `${key}/${doctor}: 가중치 합계 불일치 (${weightSum} vs ${r.total})`);
      }
    }
    const sample = dosedFormulas[0].displayName || dosedFormulas[0].name;
    const sampleRatio = calcConstitutionRatio(db, sample, { weighted: true });
    console.log(`가중치 검증: 약재량 있는 처방 ${dosedFormulas.length}개 전수 통과 (예시: ${sample}, 총 ${sampleRatio["이제마"].total}g)`);
  } else {
    console.log("경고: 약재량(g) 데이터가 있는 처방이 하나도 없음 - 가중치 로직 미검증");
  }

  console.log(`OK: ${dbPath} 기준 처방 ${db.formulas.length}개, 본초 ${db.herbs.length}개 - 합계 검증 통과`);
}
