import {category, escapeHTML as html, number} from "./format.mjs";

const SHORT = {flipper_length_mm: "Cánh bơi", bill_length_mm: "Dài mỏ", bill_depth_mm: "Sâu mỏ"};

export function warning(evidence, mode, values) {
  const species = category(values.species);
  const support = evidence.support[mode][values.species];
  const fields = [];
  for (const key of evidence.numeric) {
    const value = values[key];
    const field = support?.fields[key];
    if (value == null || !field || (value >= field.min && value <= field.max)) continue;
    const [current, low, high] = [value, field.min, field.max].map(v => number(v).replace(/,0$/, ""));
    const range = `${low}–${high} mm`;
    fields.push({key, current, range, count: field.n,
      text: `${SHORT[key]} ${current} mm nằm ngoài khoảng quan sát của ${species} (${range}).`});
  }
  if (!fields.length) return {html: "", text: "", summary: ""};
  const sample = mode === "conformal" ? "tập huấn luyện riêng" : "toàn bộ tập huấn luyện";
  const source = `Đối chiếu ${support.n} cá thể ${species} trong ${sample}.`;
  const scope = "Các biên mô tả từng biến riêng lẻ. Một tổ hợp nằm trong các biên vẫn có thể hiếm.";
  const valuesHTML = fields.map(({key, current, range, count}) =>
    `<li><button type="button" data-edit-field="${key}">${html(evidence.labels[key].replace(" (mm)", ""))}
      <b>${current} mm</b></button><span>quan sát ${range}${count < support.n ? ` · ${count}/${support.n} cá thể có số đo` : ""}</span></li>`).join("");
  return {
    html: `<section class="pg-warning"><h4>Số đo ngoài phạm vi của ${html(species)}</h4>
      <ul>${valuesHTML}</ul><details><summary>Phạm vi đối chiếu</summary>${html(source)} ${scope}</details></section>`,
    text: fields.map(field => field.text).join(" ") + ` ${source} ${scope}`,
    summary: fields.length === 1 ? fields[0].text : `${fields.length} số đo nằm ngoài khoảng quan sát của ${species}.`,
  };
}

function band(title, bounds, point, domain) {
  const [low, high] = bounds;
  const min = 500 * Math.floor(Math.min(domain[0], low) / 500);
  const max = Math.max(min + 500, 500 * Math.ceil(Math.max(domain[1], high) / 500));
  const at = value => 100 * (value - min) / (max - min);
  return `<div class="pg-band"><div>${title}</div><span class="pg-bounds">${number(low)}–${number(high)} g</span>
    <div class="pg-track" aria-hidden="true"><i style="left:${at(low)}%;width:${at(high) - at(low)}%"></i>
    <b style="left:${at(point)}%"></b></div><div class="pg-scale"><span>${number(min, 0)} g</span><span>${number(max, 0)} g</span></div></div>`;
}

function csv(record) {
  const cell = value => {
    const text = String(value ?? "");
    return /[",\r\n]/.test(text) ? '"' + text.replaceAll('"', '""') + '"' : text;
  };
  return "\ufeff" + [Object.keys(record), Object.values(record)].map(row => row.map(cell).join(",")).join("\r\n") + "\r\n";
}

export function renderResult(evidence, manifest, snapshot, prediction, alternatives, support) {
  const {values, model, protocol, level, section, revision} = snapshot;
  const {point, bounds, meanCI} = prediction;
  const conformal = protocol === "conformal";
  const test = evidence.statistics[protocol][model];
  const summary = test.levels?.[level];
  const trainSize = manifest.splits[conformal ? "proper" : "train"].ids.length;
  const calibrationSize = manifest.splits.calibration.ids.length;
  const species = html(category(values.species)), sex = html(category(values.sex));
  const mass = `<strong class="pg-mass">${number(point)} <small>g</small></strong>`;
  const intervalName = conformal ? `Khoảng cá thể · mục tiêu ${level * 100}%` : "PI 95% cho cá thể";
  let intervalText = "Benchmark trả về dự đoán điểm cho mô hình này.";
  let detail = `Chế độ benchmark sử dụng toàn bộ ${trainSize} mẫu train.`;
  let proof = "";
  if (conformal) {
    intervalText = `Khoảng cá thể ${level * 100}% từ ${number(bounds[0])} đến ${number(bounds[1])} g.`;
    detail = `Split conformal dùng mô hình học từ ${trainSize} cá thể và hiệu chỉnh trên ${calibrationSize} cá thể khác. Mức ${level * 100}% là mục tiêu bao phủ chung cho các cá thể có thể trao đổi được. Độ rộng ${number(summary.width_g)} g cố định với mô hình và mức đã chọn. Tỷ lệ quan sát dùng ${summary.n} mẫu test, có thể khác giữa các loài.`;
    proof = `<div><dt>Bao phủ thực nghiệm</dt><dd><b>${summary.n - summary.outside}/${summary.n}</b> <span>(${number(100 * summary.coverage)}%)</span></dd></div>`;
  } else if (meanCI) {
    intervalText = `PI 95% cho cá thể từ ${number(bounds[0])} đến ${number(bounds[1])} g.`;
    detail += " PI cổ điển gồm thêm phương sai của cá thể mới và dựa trên giả định OLS.";
    proof = `<div><dt>CI 95% cho trung bình</dt><dd>${number(meanCI[0])} đến ${number(meanCI[1])} g</dd></div>`;
  } else detail += " Chọn Khoảng cá thể để xem khoảng conformal.";
  proof += `<div><dt>MAE trên tập test</dt><dd><b>${number(test.metrics["MAE (g)"])} g</b></dd></div>`;
  const record = {
    ...values, model, protocol, train_n: trainSize, prediction_g: point,
    interval_type: conformal ? "split conformal" : bounds ? "OLS classical PI" : "",
    nominal_coverage: conformal ? level : bounds ? 0.95 : "",
    lower_g: bounds?.[0], upper_g: bounds?.[1], width_g: bounds ? bounds[1] - bounds[0] : "",
    mean_ci_lower_g: meanCI?.[0], mean_ci_upper_g: meanCI?.[1],
    empirical_coverage: summary?.coverage, test_n: evidence.test.length,
    "MAE (g)": test.metrics["MAE (g)"], "RMSE (g)": test.metrics["RMSE (g)"], "R²": test.metrics["R²"],
    interpretation: detail, warning: support.text,
  };
  const href = "data:text/csv;charset=utf-8," + encodeURIComponent(csv(record)).replaceAll("'", "%27");
  detail = `Khối lượng dự đoán ${number(point)} g. ${detail} MAE là độ lớn sai số trung bình theo gram trên tập test.`;
  if (conformal) detail += " Mức mục tiêu và tỷ lệ bao phủ quan sát đều mô tả nhiều cá thể. Với cá thể đang nhập, hãy đọc hai cận theo gram.";
  if (meanCI && section !== "predict") {
    detail += ` CI 95% cho trung bình ${number(meanCI[0])} đến ${number(meanCI[1])} g. ${intervalText}`;
  }
  const reading = `<div class="pg-reading"><details><summary>Cách đọc kết quả</summary>${html(detail)}</details>
    <a class="pg-export" download="palmer-${model}.csv" href="${html(href)}">Tải CSV</a>
    <button type="button" class="pg-jump" data-target="chart">Xem biểu đồ</button></div>`;
  const other = Object.entries(alternatives).filter(([name]) => name !== model);
  const together = other.length ? `<p class="pg-alternatives">Cùng đầu vào · ${other.map(([name, value]) =>
    `${name} ${number(value)} g`).join(" · ")}</p>` : "";
  const body = section === "predict"
    ? `<div class="pg-readout"><div class="pg-point"><h3 tabindex="-1">${model} · khối lượng dự đoán</h3>${mass}
      <span>${species} · ${sex}</span></div>${bounds ? band(intervalName, bounds, point, evidence.mass) : ""}
      <dl class="pg-evidence">${proof}</dl></div>${together}`
    : `<div><h3 tabindex="-1">${model} · ${conformal ? `Conformal ${level * 100}%` : "Benchmark"}</h3>
      <span>${species} · ${sex} · </span>${mass}</div>
      <div class="pg-context-actions"><button type="button" class="pg-edit">Chỉnh số đo</button>
      <button type="button" class="pg-settings-toggle" aria-expanded="false">${conformal ? "Mô hình và mức bao phủ" : "Mô hình và chế độ"}</button></div>`;
  return {html: `<section class="pg-answer${section === "predict" ? "" : " pg-context"}"
    data-prediction-revision="${revision}" data-release="${manifest.release}">${body}${reading}</section>`,
  announcement: [`${model}, khối lượng dự đoán ${number(point)} g.`, intervalText, support.summary].filter(Boolean).join(" ")};
}
