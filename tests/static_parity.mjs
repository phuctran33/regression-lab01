import {createEngine} from "../web/inference.mjs";

export function verify(model, golden, create = createEngine) {
  const engine = create(model);
  const maxima = {};
  let comparisons = 0;
  const compare = (key, actual, expected, label) => {
    const error = Math.abs(actual - expected);
    if (!Number.isFinite(error) || error > 1e-6) {
      throw new Error(`${key} ${label}: got ${actual}, expected ${expected}, difference ${error}`);
    }
    maxima[key] = Math.max(maxima[key] ?? 0, error);
    comparisons++;
  };
  const equal = (actual, expected, label) => {
    if (JSON.stringify(actual) !== JSON.stringify(expected)) {
      throw new Error(`${label}: ${JSON.stringify(actual)} ≠ ${JSON.stringify(expected)}`);
    }
  };
  const rows = golden.rows.map(values => Object.fromEntries(golden.features.map((feature, i) => [feature, values[i]])));
  for (let i = 0; i < rows.length; i++) {
    const row = rows[i], label = golden.labels[i];
    for (const name of model.models) {
      const benchmark = engine.predict("full", name, row);
      compare(`full/${name}/point`, benchmark.point, golden.expected.full[name][i], label);
      if (name === "OLS") {
        const [meanLow, meanHigh, piLow, piHigh] = golden.ols[i];
        compare("full/OLS/mean CI", benchmark.meanCI[0], meanLow, label);
        compare("full/OLS/mean CI", benchmark.meanCI[1], meanHigh, label);
        compare("full/OLS/individual PI", benchmark.bounds[0], piLow, label);
        compare("full/OLS/individual PI", benchmark.bounds[1], piHigh, label);
      } else if (benchmark.bounds || benchmark.meanCI) throw new Error(`Unexpected Benchmark interval for ${name}`);
      for (const level of model.levels) {
        const result = engine.predict("conformal", name, row, level);
        const expected = golden.expected.conformal[name][level];
        compare(`conformal/${name}/point`, result.point, expected.point[i], label);
        compare(`conformal/${name}/interval`, result.bounds[0], expected.low[i], label);
        compare(`conformal/${name}/interval`, result.bounds[1], expected.high[i], label);
      }
    }
  }
  for (const name of model.models) {
    for (const level of model.levels) {
      const baseline = golden.intervals[`${name}/${level}`];
      const ranked = golden.test.ids.map((id, i) => {
        const {point, bounds, radius} = engine.predict("conformal", name, rows[i], level);
        compare(`conformal/${name}/radius`, radius, baseline.radii, id);
        const actual = golden.test.actual[i];
        return {id, point, inside: bounds[0] <= actual && actual <= bounds[1], species: golden.test.species[i]};
      }).sort((a, b) => a.point - b.point);
      equal(ranked.map(row => row.id), baseline.ids, `${name}/${level} test ID order`);
      equal(ranked.filter(row => !row.inside).map(row => row.id), baseline.outside, `${name}/${level} outside IDs`);
      for (const [species, expected] of Object.entries(baseline.groups)) {
        const group = ranked.filter(row => row.species === species);
        equal([group.filter(row => row.inside).length, group.length], expected, `${name}/${level}/${species} coverage`);
      }
    }
  }
  return {rows: rows.length, comparisons, maxErrorGram: Math.max(...Object.values(maxima)), maxima,
    counts: Object.fromEntries(["test", "train", "preset", "group", "seed", "missing", "unknown", "knot"]
      .map(prefix => [prefix, golden.labels.filter(label => label.startsWith(prefix + ":")).length]))};
}

if (typeof process !== "undefined" && process.argv[1] &&
    import.meta.url === (await import("node:url")).pathToFileURL(process.argv[1]).href) {
  const {throws} = await import("node:assert/strict");
  const {readFileSync} = await import("node:fs");
  const [model, golden] = process.argv.slice(2).map(path => JSON.parse(readFileSync(path, "utf8")));
  const engine = createEngine(model);
  for (const invalid of [NaN, Infinity, -Infinity, "abc"]) {
    throws(() => engine.predict("full", "OLS", {flipper_length_mm: invalid}), TypeError);
  }
  throws(() => engine.predict("conformal", "OLS", {}, 0.99), RangeError);
  console.log(JSON.stringify(verify(model, golden), null, 2));
}
