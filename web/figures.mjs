import {category, escapeHTML as html, number, table} from "./format.mjs";

const COLORS = {OLS: "#0d6870", M1: "#845126", M2: "#805184", M3: "#395b94", M4: "#75473e"};
const DASHES = {M1: "6 4", M2: "2 4", M3: "7 3 2 3", M4: "5 3"};
const SHAPES = {OLS: "circle", M1: "square", M2: "triangle", M3: "diamond", M4: "cross"};
const STAR = "#aa5408";
const seen = "#355b60", other = "#717d7a", teal = "#23646a", rust = "#994015";
const line = (data, color, dash) => ({kind: "line", data, color, dash, width: 2});
const points = (data, color, shape, radius = 3, fill = color) => ({kind: "points", data, color, fill, shape, radius});
const segments = (data, color, width = 1.5, dash) => ({kind: "segments", data, color, width, dash});
const rect = (data, fill, color) => ({kind: "rect", data, fill, color});
const mark = (x, y, title, detail) => ({x, y, title, detail});
const percent = level => `${level * 100}%`;
const pair = (values, results) => values.map((value, i) => [value, results[i]]);
const gram = value => `${number(value)} g`;

function chart(graph, takeaway, caption, selected = 0, inspection = {}) {
  const marks = [...graph.marks, ...(graph.secondary?.marks || [])];
  return {graph, takeaway, caption, inspection: {labels: marks.map(({title, detail}) => [title, detail]), selected, ...inspection}};
}

function trainingScope(data, protocol, feature, species) {
  const rows = data.training[protocol].filter(row => row[feature] != null);
  const own = rows.filter(row => row.species === species);
  const scope = data.evidence.support[protocol][species].fields[feature];
  return {rows, own, scope};
}

function trend(data, state, result) {
  const {feature, values, model, protocol, compare} = state;
  const {engine, evidence, names} = data;
  const categorical = Object.hasOwn(evidence.categories, feature);
  const label = evidence.labels[feature], species = category(values.species);
  const limits = evidence.ranges[feature];
  const valuesX = categorical ? evidence.categories[feature] :
    Array.from({length: 100}, (_, i) => limits.min + (limits.max - limits.min) * i / 99);
  const nameOrder = [model, ...names.filter(name => compare && name !== model)];
  const x = categorical ? value => valuesX.indexOf(value) : value => value;
  const displayX = categorical ? category : value => number(value);
  const {rows, own, scope} = trainingScope(data, protocol, feature, values.species);
  const outside = value => scope && (value < scope.min || value > scope.max);
  const xSpecimen = x(values[feature]);
  const {point, bounds} = result;
  const layers = [], curve = {};
  const legend = [[species, seen, "circle"], ["Loài khác", other, "circle"], ["Đang xét", STAR, "star"]];
  const marks = [mark(xSpecimen, point, `${model} · cá thể đang khảo sát`,
    `Dự đoán ${gram(point)}${bounds ? ` · Khoảng ${number(bounds[0])}–${gram(bounds[1])}` : ""}`)];
  const groupPoints = group => group.map(row => [x(row[feature]), row.actual]);
  const xDomain = categorical ? [-.52, valuesX.length - .48] :
    [limits.min - (limits.max - limits.min) * .035, limits.max + (limits.max - limits.min) * .035];
  const yValues = [...rows.map(row => row.actual), ...(bounds || [point])];
  const dots = [points(groupPoints(rows.filter(row => row.species !== values.species)), other, "circle", 2.6, "#f4f2ea"),
    points(groupPoints(own), seen, "circle", 2.8)];
  for (const [i, name] of nameOrder.entries()) {
    const ys = valuesX.map(value => engine.point(protocol, name, {...values, [feature]: value}));
    curve[name] = ys;
    yValues.push(...ys);
    const offset = categorical ? (i - (nameOrder.length - 1) / 2) * .10 : 0;
    const xy = valuesX.map((value, j) => [x(value) + offset, ys[j]]);
    layers.push(categorical ? points(xy, COLORS[name], SHAPES[name], 4.3) : line(xy, COLORS[name], DASHES[name]));
    legend.push([name, COLORS[name], categorical ? SHAPES[name] : undefined]);
    for (const [j, value] of valuesX.entries()) {
      marks.push(mark(xy[j][0], ys[j], `${name} · ${displayX(value)}`,
        `${label} ${displayX(value)} · Dự đoán ${gram(ys[j])}${outside(value) ? ` · Ngoài khoảng quan sát của ${species}` : ""}`));
    }
  }
  for (const row of rows) {
    marks.push(mark(x(row[feature]), row.actual, `Train · ID ${row.id} · ${category(row.species)}`,
      `${label} ${displayX(row[feature])} · Thực tế ${gram(row.actual)}`));
  }
  const pad = (Math.max(...yValues) - Math.min(...yValues)) * .045;
  const yDomain = [Math.min(...yValues) - pad, Math.max(...yValues) + pad];
  const rangeBand = range => scope ? [rect([[scope.min, range[0], scope.max, range[1]]], "#dfe8dd"),
    segments([scope.min, scope.max].map(v => [v, range[0], v, range[1]]), "#728578", 1, "3 3")] : [];
  const caps = (xDomain[1] - xDomain[0]) * .012;
  if (bounds) layers.push(segments([[xSpecimen, bounds[0], xSpecimen, bounds[1]], ...bounds.map(
    bound => [xSpecimen - caps, bound, xSpecimen + caps, bound])], "#263d4e"));
  layers.push(points([[xSpecimen, point]], "#412b1b", "star", 8, STAR));
  const graph = {marks, layers: [...rangeBand(yDomain), ...dots, ...layers], xDomain, yDomain, legend,
    xLabel: label, yLabel: "Khối lượng (g)", xTicks: categorical ? valuesX.map((v, i) => [i, category(v)]) : null};
  if (!categorical && curve.OLS && curve.M3) {
    const differences = curve.M3.map((value, i) => value - curve.OLS[i]);
    const range = [Math.min(0, ...differences) - 10, Math.max(0, ...differences) + 10];
    graph.secondary = {yDomain: range, yLabel: "M3 − OLS (g)",
      layers: [...rangeBand(range), line([[xDomain[0], 0], [xDomain[1], 0]], "#556a70", "2 4"),
        line(pair(valuesX, differences), COLORS.M3)],
      marks: differences.map((value, i) => mark(valuesX[i], value, "M3 − OLS",
        `${label} ${number(valuesX[i])} · Chênh lệch ${gram(value)}`))};
  }
  const indices = categorical ? valuesX.map((_, i) => i) : [0, 50, 99];
  const caption = `Chấm đặc biểu thị loài đang chọn, vòng rỗng biểu thị loài khác. ${scope ?
    `Hai nét đứt đánh dấu miền của ${html(species)} (${number(scope.min)}–${number(scope.max)} mm). ` : ""}
    Mỗi kịch bản thay một biến và giữ cố định các đầu vào còn lại.${bounds ? " Vạch qua dấu sao là khoảng của cá thể." : ""}
    ${graph.secondary ? " Ô dưới biểu thị chênh lệch M3 trừ OLS." : ""}${table(
    [label, ...nameOrder.map(name => `${name} (g)`)],
    indices.map(i => [displayX(valuesX[i]), ...nameOrder.map(name => number(curve[name][i]))]))}`;
  return chart(graph, `Dự đoán theo ${label}. Dấu sao ứng với ${model}, ${gram(point)}.`, caption);
}

function heldoutRows(data, protocol, model) {
  const summary = data.evidence.statistics[protocol][model];
  return data.test.map((row, i) => ({
    ...row, point: summary.predictions[i], residual: row.actual - summary.predictions[i],
  })).sort((a, b) => a.point - b.point);
}

function heldout(data, {model, level}) {
  const radius = data.radii[model][level];
  const rows = heldoutRows(data, "conformal", model).map((r, i) => ({
    ...r, x: i + 1, low: r.point - radius, high: r.point + radius, inside: r.actual >= r.point - radius && r.actual <= r.point + radius,
  }));
  const inside = rows.filter(r => r.inside), outside = rows.filter(r => !r.inside);
  const graph = {
    layers: [{kind: "band", data: rows.map(r => [r.x, r.low, r.high]), fill: "#c4d9d9"},
      line(rows.map(r => [r.x, r.point]), "#234d60"),
      points(inside.map(r => [r.x, r.actual]), "#245c65", "circle", 2.5, "#fff"),
      points(outside.map(r => [r.x, r.actual]), rust, "cross", 4.2)],
    legend: [["Khoảng cá thể", "#9abfc1"], ["Dự đoán", "#234d60"], ["Trong khoảng", teal, "circle"], ["Ngoài khoảng", rust, "cross"]],
    xLabel: "Thứ tự theo dự đoán tăng dần", yLabel: "Khối lượng (g)",
    marks: rows.map(r => mark(r.x, r.actual, `${model} · ID ${r.id} · ${category(r.species)}`,
      `Thực ${gram(r.actual)} · Dự đoán ${gram(r.point)} · Khoảng ${number(r.low)}–${gram(r.high)}`)),
  };
  const groups = [...new Set(rows.map(r => r.species))].sort().map(species => {
    const group = rows.filter(r => r.species === species);
    const covered = group.filter(r => r.inside).length;
    return [category(species), `${covered}/${group.length}`, number(100 * covered / group.length) + "%"];
  });
  const caption = "Dấu × đánh dấu cá thể ngoài khoảng. Thứ tự trên trục ngang và trong bảng xếp theo dự đoán, từ nhẹ đến nặng." +
    table(["ID", "Thực (g)", "Dự đoán (g)", "Dưới (g)", "Trên (g)", "Vị trí"],
      rows.map(r => [r.id, number(r.actual), number(r.point), number(r.low), number(r.high), r.inside ? "Trong" : "Ngoài"])) +
    table(["Loài", "Trong khoảng / n", "Bao phủ test"], groups, "Theo loài",
      "Mục tiêu conformal áp dụng chung. Tỷ lệ quan sát có thể khác ở từng loài, đặc biệt khi nhóm có ít cá thể test.");
  const observations = rows.map(r => ({heading: `ID ${r.id} · ${category(r.species)}`,
    status: r.inside ? "Trong khoảng" : "Ngoài khoảng", values: [
      ["Thực tế", gram(r.actual)], ["Dự đoán", gram(r.point)], ["Sai số tuyệt đối", gram(Math.abs(r.residual))],
      ["Cận dưới", gram(r.low)], ["Cận trên", gram(r.high)], ["Phần dư", gram(r.residual)],
    ]}));
  return chart(graph, `${inside.length}/${rows.length} trong khoảng · ${outside.length} ngoài khoảng (${model}, mục tiêu ${percent(level)}).`,
    caption, 0, {observations, outside: outside.map(row => row.x - 1),
      extra: rows.map(row => `Phần dư ${gram(row.residual)} · Sai số tuyệt đối ${gram(Math.abs(row.residual))} · Độ rộng ${gram(2 * radius)}`)});
}

function coverage(data, {model, level}) {
  const rows = data.names.flatMap(name => data.levels.map(level => ({
    name, level, ...data.evidence.statistics.conformal[name].levels[level],
  })));
  const width = rows.map(row => row.width_g);
  const xDomain = [Math.min(...width) - 30, Math.max(...width) + 60];
  const levels = data.levels.map(level => segments([[xDomain[0], 100 * level, xDomain[1], 100 * level]], "#657585", 1, "3 3"));
  const layers = [...levels];
  const ys = rows.map(row => row.coverage * 100);
  const legend = data.names.map(name => [name, COLORS[name], SHAPES[name]]);
  for (const name of data.names) {
    const group = rows.filter(row => row.name === name).map(row => [row.width_g, 100 * row.coverage]);
    layers.push(line(group, COLORS[name], DASHES[name]), points(group, COLORS[name], SHAPES[name], name === model ? 5 : 3.4));
  }
  const marks = rows.map(row => mark(row.width_g, 100 * row.coverage, `${row.name} · mục tiêu ${percent(row.level)}`,
    `Bao phủ ${number(100 * row.coverage)}% · Rộng ${gram(row.width_g)} · Ngoài ${row.outside}/${row.n}`));
  const [lo, hi] = rows.filter(row => row.name === model);
  return chart({layers, legend, marks, xDomain, yDomain: [Math.min(88, ...ys) - 1, Math.max(96, ...ys) + 1],
    xLabel: "Độ rộng khoảng (g)", yLabel: "Bao phủ thực nghiệm (%)"},
  `${model}: từ 90% lên 95%, khoảng rộng thêm ${gram(hi.width_g - lo.width_g)}. Số ngoài khoảng lần lượt là ${lo.outside} và ${hi.outside} trên ${hi.n} mẫu.`,
  "Mỗi đường nối hai mức của một mô hình. Hai đường ngang đánh dấu mục tiêu 90% và 95%." +
    table(["Mô hình", "Mục tiêu", "Bao phủ test", "Rộng (g)", "Ngoài", "n"],
      rows.map(r => [r.name, percent(r.level), number(100 * r.coverage) + "%", number(r.width_g), r.outside, r.n])),
  rows.findIndex(row => row.name === model && row.level === level));
}

function method(data, {model, level}) {
  const stats = data.evidence.statistics.conformal[model];
  const rows = stats.calibration.slice().sort((a, b) => a[1] - b[1]);
  const summary = stats.levels[level], radius = data.radii[model][level];
  const n = rows.length, train = data.training.full.length, proper = data.training.conformal.length;
  const test = data.test.length, rank = summary.rank, total = train + test;
  const fields = data.evidence.calibratedFeatures.map(key => html(data.evidence.labels[key])).join(", ");
  const split = `<div class="pg-split" style="--train:${100 * train / total}%;--proper:${100 * proper / total}%;--calib:${100 * n / total}%">
      <h4>${total} cá thể có nhãn</h4><div class="pg-allocation-key"><span>${train} train</span><span>${test} test giữ riêng</span></div>
      <ol class="pg-stages"><li><strong>${proper}</strong> huấn luyện</li><li><strong>${n}</strong> hiệu chỉnh</li>
      <li><strong>${test}</strong> kiểm tra</li></ol></div>
    <ol class="pg-calibrate"><li>Chọn biến, cấu hình và fit ${model} trên ${proper} cá thể.</li>
    <li>Tính ${n} sai số tuyệt đối trên tập hiệu chỉnh.</li>
    <li>Lấy sai số hạng ${rank} làm bán kính <b>${gram(radius)}</b>.</li><li>Lập khoảng dự đoán điểm ± ${gram(radius)}.</li>
    <li>Đếm được <b>${test - summary.outside}/${test}</b> cá thể test nằm trong khoảng.</li></ol>`;
  return {...chart({
    layers: [line(rows.map((row, i) => [i + 1, row[1]]), "#285772"),
      segments([[1, radius, n, radius]], "#8b4c27", 1, "2 4"), points([[rank, radius]], rust, "diamond", 4.5)],
    legend: [["Sai số hiệu chỉnh", "#285772"], [`Hạng ${rank}`, rust, "diamond"]],
    xLabel: "Hạng sai số tuyệt đối tăng dần", yLabel: "Sai số tuyệt đối (g)",
    marks: rows.map(([id, score], i) => mark(i + 1, score, `${model} · hạng ${i + 1}/${n} · ID ${id}`,
      `Sai số hiệu chỉnh ${gram(score)}${i + 1 === rank ? " · Bán kính đã chọn" : ""}`)),
  }, `${model} · mục tiêu ${percent(level)}, hạng ${rank}/${n}, bán kính ${gram(radius)}.`,
  `Bán kính lấy ở hạng làm tròn lên của (${n} + 1) × mức mục tiêu. ` +
    "Bao phủ biên đòi hỏi tính trao đổi và quy trình dự đoán độc lập với nhãn hiệu chỉnh. Tỷ lệ có thể khác theo loài. " +
    "Kết quả bao phủ dùng lại các ID test đã được nhóm xem trong quá trình phát triển. Đổi predictor cần hiệu chỉnh lại khoảng. " +
    "Bộ biến chọn: " + fields + "." +
    table(["Hạng", "ID", "|Phần dư| (g)"], rows.map(([id, score], i) => [i + 1, id, number(score)])), rank - 1), split};
}

function compareModels(data, state) {
  const {model, protocol, level, values} = state;
  const isConformal = protocol === "conformal";
  const rows = isConformal ? data.names.map(name => {
    const prediction = data.engine.predict(protocol, name, values, level);
    const stats = data.evidence.statistics.conformal[name];
    return {name, point: prediction.point, low: prediction.bounds[0], high: prediction.bounds[1],
      width: 2 * prediction.radius, coverage: stats.levels[level].coverage, mae: stats.metrics["MAE (g)"]};
  }) : Object.entries(data.evidence.benchmark.paired).map(([name, contrast]) =>
    ({name, point: contrast.delta_g, low: contrast.ci_low_g, high: contrast.ci_high_g}));
  const range = (Math.max(...rows.map(row => row.high)) - Math.min(...rows.map(row => row.low))) * .012;
  const reverse = index => rows.length - 1 - index;
  const layers = [];
  if (!isConformal) layers.push(segments([[0, -.45, 0, rows.length - .55]], "#263c38", 2, "5 4"));
  for (const [i, row] of rows.entries()) {
    const y = reverse(i), color = COLORS[row.name];
    layers.push(segments([[row.low, y, row.high, y], ...[row.low, row.high].map(v => [v, y - .10, v, y + .10])], color, 2.4),
      points([[row.point, y]], color, SHAPES[row.name], row.name === model ? 5.5 : 4.2));
  }
  const marks = rows.map((row, i) => mark(row.point, reverse(i), isConformal ? `${row.name} · mục tiêu ${percent(level)}` : `${row.name} so với OLS`,
    isConformal ? `${gram(row.point)} · Khoảng ${number(row.low)}–${gram(row.high)} · Rộng ${gram(row.width)} · Bao phủ ${number(100 * row.coverage)}% · MAE ${gram(row.mae)}`
      : `ΔMAE ${number(row.point, 2)} g · CI 95% [${number(row.low, 2)}; ${number(row.high, 2)}] g`));
  const graph = {layers, marks, yDomain: [-.55, rows.length - .45], yTicks: rows.map((row, i) => [reverse(i), row.name]),
    xLabel: isConformal ? "Khối lượng cá thể (g)" : "ΔMAE so với OLS (g)"};
  if (isConformal) {
    const widths = rows.map(row => row.width);
    return chart(graph, `Điểm dự đoán chênh tối đa ${gram(Math.max(...rows.map(r => r.point)) - Math.min(...rows.map(r => r.point)))}. Độ rộng từ ${gram(Math.min(...widths))} đến ${gram(Math.max(...widths))}.`,
      "Ký hiệu là dự đoán điểm, hai đầu là cận. Khoảng hẹp có thể bỏ sót nhiều cá thể hơn. Chọn Benchmark để đối chiếu CV và bootstrap." +
      table(["Mô hình", "Điểm (g)", "Cận dưới (g)", "Cận trên (g)", "Rộng (g)", "Bao phủ test", "MAE (g)"],
        rows.map(r => [r.name, number(r.point), number(r.low), number(r.high), number(r.width), number(r.coverage * 100) + "%", number(r.mae)])),
      rows.findIndex(row => row.name === model));
  }
  const containing = rows.filter(row => row.low <= 0 && row.high >= 0).length;
  const metrics = data.names.map(name => {
    const stats = data.evidence.statistics.full[name].metrics, cv = data.evidence.benchmark.cv[name];
    return [name, number(stats["MAE (g)"]), number(stats["MSE (g²)"]), number(stats["RMSE (g)"]),
      number(stats["R²"], 3), number(cv.fixed), number(cv.nested)];
  });
  const periods = data.evidence.benchmark.temporal;
  const temporal = table(["Mô hình", ...periods.map(period => `${period.year} · n=${period.n}`)],
    data.names.map(name => [name, ...periods.map(period => number(period.mae[name]))]),
    "MAE (g) khi chỉ huấn luyện từ các năm trước");
  graph.xDomain = [Math.min(0, ...rows.map(row => row.low)) - range * 4, Math.max(0, ...rows.map(row => row.high)) + range * 4];
  return chart(graph, `Benchmark trên ${data.test.length} cá thể. ${containing}/${rows.length} khoảng bootstrap ghép cặp 95% của ΔMAE chứa 0.`,
    "Δ âm là giảm MAE. CV cố định dùng cấu hình đã chọn trên toàn tập train. CV lồng nhau chọn lại bộ biến và cấu hình bên trong mỗi tập huấn luyện ngoài. Đánh giá theo năm dùng dữ liệu Palmer hồi cứu." +
    table(["Mô hình", "MAE (g)", "MSE (g²)", "RMSE (g)", "R²", "CV cố định MAE (g)", "Nested CV MAE (g)"], metrics, "Chỉ số test và MAE trung bình các fold") +
    temporal +
    table(["So với OLS", "ΔMAE (g)", "CI dưới (g)", "CI trên (g)"],
      rows.map(r => [r.name, number(r.point, 2), number(r.low, 2), number(r.high, 2)])));
}

function actual(data, {model, protocol}) {
  const rows = heldoutRows(data, protocol, model);
  const min = Math.min(...rows.flatMap(row => [row.actual, row.point]));
  const max = Math.max(...rows.flatMap(row => [row.actual, row.point]));
  const {metrics} = data.evidence.statistics[protocol][model];
  const worst = rows.reduce((a, b) => Math.abs(a.residual) >= Math.abs(b.residual) ? a : b);
  return chart({
    xLabel: "Khối lượng thực tế (g)", yLabel: "Khối lượng dự đoán (g)",
    layers: [line([[min, min], [max, max]], "#936037", "6 4"),
      points(rows.map(r => [r.actual, r.point]), teal, "circle", 3.1)],
    legend: [["y = x", "#936037"], [model, teal, "circle"]],
    marks: rows.map(r => mark(r.actual, r.point, `${model} · ID ${r.id} · ${category(r.species)}`,
      `Thực ${gram(r.actual)} · Dự đoán ${gram(r.point)} · Phần dư ${gram(r.residual)}`)),
  }, `${model} · ${rows.length} cá thể. MAE ${gram(metrics["MAE (g)"])}, RMSE ${gram(metrics["RMSE (g)"])}, R² ${number(metrics["R²"], 3)}.`,
  `Điểm dưới đường chéo là dự đoán thấp. Sai lệch lớn nhất ${gram(Math.abs(worst.residual))} ở ID ${worst.id}.` +
    table(["ID", "Thực (g)", "Dự đoán (g)", "Phần dư (g)"], rows.map(r => [r.id, number(r.actual), number(r.point), number(r.residual)])));
}

function histogram(data, {model, protocol}) {
  const {median, counts, edges} = data.evidence.statistics[protocol][model].histogram;
  const rows = counts.map((count, i) => [edges[i], edges[i + 1], count]);
  const max = Math.max(...counts);
  return chart({
    xLabel: "Thực tế − dự đoán (g)", yLabel: "Số cá thể", yDomain: [0, max * 1.14],
    layers: [rect(rows.map(([a, b, n]) => [a, 0, b, n]), "#36848a", "#f4f2ea"),
      segments([[0, 0, 0, max * 1.08]], "#5f3219", 1.8, "5 4")],
    legend: [["Sai số bằng 0", "#5f3219"]],
    marks: rows.map(([a, b, n]) => mark((a + b) / 2, n, `${model} · ${n} cá thể`, `Phần dư từ ${number(a)} đến ${gram(b)}`)),
  }, `Histogram phần dư ${model}, ${data.test.length} cá thể test. Trung vị ${gram(median)}.`,
  (median ? `Dấu của trung vị cho thấy xu hướng dự đoán ${median > 0 ? "thấp" : "cao"} trên tập này. ` : "") +
    "Phần dư dương nghĩa là mô hình ước lượng thấp hơn cân nặng thực." +
    table(["Từ (g)", "Đến (g)", "Số cá thể"], rows.map(([a, b, n]) => [number(a), number(b), n])));
}

function box(data, {model, protocol}) {
  const rows = Object.entries(data.evidence.statistics[protocol][model].box);
  const layers = [], marks = [];
  for (const [i, [species, group]] of rows.entries()) {
    const {q1, med, q3, whislo, whishi, fliers, n} = group;
    layers.push(segments([[whislo, i, whishi, i], ...[whislo, whishi].map(value => [value, i - .15, value, i + .15])], teal),
      rect([[q1, i - .23, q3, i + .23]], "#b2d9ce", "#22575d"),
      segments([[med, i - .23, med, i + .23]], "#103e46", 2.3),
      points(fliers.map(value => [value, i]), "#704218", "circle", 2.5, "#f4f2ea"));
    marks.push(mark(med, i, `${model} · ${category(species)} · ${n} cá thể`,
      `Q1 ${gram(q1)} · Trung vị ${gram(med)} · Q3 ${gram(q3)}`));
  }
  return chart({layers, marks, xLabel: "Sai số tuyệt đối (g)", yLabel: "",
    xDomain: [0, Math.max(...rows.flatMap(([, r]) => [r.whishi, ...r.fliers])) * 1.07],
    yTicks: rows.map(([name], i) => [i, category(name)]), yDomain: [-.56, rows.length - .44]},
  `Sai số tuyệt đối của ${model} theo loài trên ${data.test.length} cá thể test.`,
  "Hộp chứa 50% giá trị giữa. Vạch trong hộp là trung vị. Số cá thể mỗi loài khác nhau." +
    table(["Loài", "n", "Q1 (g)", "Trung vị (g)", "Q3 (g)"],
      rows.map(([name, r]) => [category(name), r.n, number(r.q1), number(r.med), number(r.q3)])));
}

export function figure(data, state, result) {
  const {section, protocol, view, reliability} = state;
  if ((section === "verify" || section === "method") && protocol === "full") {
    return {takeaway: "Benchmark dùng toàn bộ 273 mẫu train. Chuyển chế độ để xem các khoảng đã hiệu chỉnh."};
  }
  if (section === "verify") return reliability === "width" ? coverage(data, state) : heldout(data, state);
  if (section === "method") return method(data, state);
  if (section === "compare") return protocol === "full" || result ? compareModels(data, state) : null;
  if (view === "actual") return actual(data, state);
  if (view === "hist") return histogram(data, state);
  if (view === "box") return box(data, state);
  return result ? trend(data, state, result) : null;
}
