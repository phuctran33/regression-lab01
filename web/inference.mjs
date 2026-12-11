export const SCHEMA = 1;

function dot(a, b) {
  return a.reduce((sum, value, index) => sum + value * b[index], 0);
}

export function evaluateSpline(component, x) {
  const {breaks, coefficients, endValues, endSlopes, center} = component;
  const last = breaks.length - 1;
  if (x <= breaks[0]) return endValues[0] + (x - breaks[0]) * endSlopes[0] - center;
  if (x >= breaks[last]) return endValues[1] + (x - breaks[last]) * endSlopes[1] - center;
  let left = 0;
  let right = last;
  while (right - left > 1) {
    const middle = (left + right) >>> 1;
    if (x < breaks[middle]) right = middle;
    else left = middle;
  }
  const offset = x - breaks[left];
  return coefficients[left].reduce((sum, coefficient) => sum * offset + coefficient, 0) - center;
}

function design(predictor, row) {
  const numeric = predictor.numeric.map((feature, index) => row[feature] ?? predictor.impute[index]);
  if (!numeric.every(Number.isFinite)) throw new TypeError("Số đo phải là số hữu hạn.");
  const categories = predictor.categorical.flatMap(({feature, impute, categories, drop}) => {
    const value = row[feature] ?? impute;
    return categories.filter((_, index) => index !== drop).map(category => Number(category === value));
  });
  return {numeric, categories};
}

export function createEngine(artifact) {
  if (artifact.schemaVersion !== SCHEMA) throw new Error("Phiên bản mô hình không tương thích.");

  function estimate(mode, name, row) {
    const model = artifact.predictors[mode][name];
    const {numeric, categories} = design(model, row);
    if (model.kind === "basis") {
      const effects = model.components.map((component, index) => evaluateSpline(component, numeric[index]));
      return {point: model.intercept + dot(model.categoricalCoefficients, categories) +
        effects.reduce((sum, effect) => sum + effect, 0)};
    }
    const scaled = numeric.map((value, index) => (value - model.mean[index]) / model.scale[index]);
    const transformed = [...scaled, ...categories];
    if (model.kind === "additive") {
      const linear = model.linearIndices.map(index => transformed[index]);
      const point = model.components.reduce((sum, component) =>
        sum + evaluateSpline(component, scaled[component.index]), model.intercept + dot(model.coefficients, linear));
      return {point};
    }
    return {point: model.intercept + dot(model.coefficients, transformed), transformed};
  }

  function predict(mode, name, row, level = 0.95) {
    const {point, transformed} = estimate(mode, name, row);
    if (mode === "conformal") {
      const index = artifact.levels.indexOf(level);
      if (index < 0) throw new RangeError("Mức bao phủ chưa được hiệu chỉnh.");
      const radius = artifact.predictors[mode][name].radii[index];
      return {point, radius, bounds: [point - radius, point + radius]};
    }
    if (name === "OLS") {
      const design = [1, ...transformed];
      const {beta, covariance, residualVariance, critical} = artifact.ols;
      const mean = dot(design, beta);
      const variance = dot(design, covariance.map(row => dot(row, design)));
      const meanRadius = critical * Math.sqrt(variance);
      const individualRadius = critical * Math.sqrt(variance + residualVariance);
      return {point, bounds: [mean - individualRadius, mean + individualRadius],
        meanCI: [mean - meanRadius, mean + meanRadius]};
    }
    return {point};
  }

  return {predict, point: (mode, name, row) => estimate(mode, name, row).point};
}
