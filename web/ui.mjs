import anatomy from "./anatomy.mjs";
import measurement from "./measurement.mjs";
import picker from "./figure-picker.mjs";
import inspector from "./chart.mjs";
import {createEngine} from "./inference.mjs";
import {figure} from "./figures.mjs";
import {drawPlot} from "./plot.mjs";
import {renderResult, warning} from "./result.mjs";
import {category, escapeHTML} from "./format.mjs";

const MODEL_NAMES = {OLS: "OLS · Tuyến tính", M1: "M1 · Ridge", M2: "M2 · Spline cơ sở",
  M3: "M3 · Spline làm mượt", M4: "M4 · Huber"};
const VIEWS = {trend: "Xu hướng", hist: "Phần dư", box: "Sai số theo loài", actual: "Thực tế và dự đoán"};
const TITLES = {...VIEWS, trend: "Xu hướng khối lượng", hist: "Phân bố phần dư"};
const SECTIONS = {predict: "Dự đoán cá thể", compare: "So sánh mô hình", verify: "Kiểm chứng khoảng", method: "Phương pháp"};
const HELP = {
  compare: ["Độ rộng và MAE", "Độ rộng là khoảng cách giữa hai cận. MAE là trung bình độ lệch tuyệt đối trên test."],
  bootstrap: ["ΔMAE và CI bootstrap", "Mỗi lượt bootstrap lấy lại cùng ID cho cả hai mô hình. CI chứa 0 nếu dữ liệu tương thích với chênh lệch bằng 0."],
  verify: ["Mục tiêu và bao phủ thực nghiệm", "Bao phủ thực nghiệm là tỷ lệ khối lượng thật nằm giữa hai cận trên các cá thể test."],
  method: ["Hiệu chỉnh khoảng", "Tập hiệu chỉnh được giữ riêng trong bước chọn biến, cấu hình và fit. Hạng sai số tuyệt đối xác định bán kính."],
  actual: ["MAE, RMSE và R²", "MAE đo độ lệch trung bình. RMSE cho trọng số lớn hơn với sai lệch lớn. R² so sai số bình phương với mốc dự đoán trung bình."],
  hist: ["Dấu của phần dư", "Thực tế trừ dự đoán. Phần dư dương là trường hợp mô hình dự đoán thấp."],
  box: ["Cách đọc hộp", "Hai mép hộp là Q1 và Q3. Vạch giữa là trung vị sai số tuyệt đối của loài."],
  trend: ["Cách đọc xu hướng", "Mỗi dự đoán trên đường chỉ thay một biến. Điểm quan sát train có thể khác nhau ở cả năm biến."],
};

const panel = document.querySelector("#palmer");
const find = selector => panel.querySelector(selector);
const show = (node, visible) => { node.hidden = !visible; };
const local = name => new URL(name, import.meta.url).href;

async function asset(name, format = "json") {
  const response = await fetch(local(name));
  if (!response.ok) throw new Error(`HTTP ${response.status} · ${name}`);
  return response[format]();
}

// The shared views also run inside the notebook. Browser changes take effect locally in the same event.
function viewState(initial, save = () => {}) {
  const listeners = new Map();
  let values = {...initial};
  function notify(event) {
    for (const callback of listeners.get(event) || []) callback();
  }
  function update(next) {
    const changed = Object.keys(next).filter(key => values[key] !== next[key]);
    values = {...values, ...next};
    for (const key of changed) notify("change:" + key);
    if (changed.length) notify("change");
  }
  return {
    get: key => values[key], set: (key, value) => update({[key]: value}), update,
    save_changes: () => save(values.value),
    on(event, callback) {
      if (!listeners.has(event)) listeners.set(event, new Set());
      listeners.get(event).add(callback);
    },
    off: (event, callback) => listeners.get(event)?.delete(callback),
  };
}

function select(host, id, label, entries, onChange) {
  host.classList.add("widget-dropdown");
  const title = document.createElement("label"), field = document.createElement("select");
  field.id = id;
  title.htmlFor = id;
  title.textContent = label;
  field.append(...entries.map(([name, value]) => new Option(name, value)));
  field.addEventListener("change", () => onChange(field.value));
  host.append(title, field);
  return field;
}

function controlHost(className) {
  const node = document.createElement("div");
  if (className) node.className = className;
  return node;
}

function button(label, type, className) {
  const node = document.createElement("button");
  node.type = type;
  node.className = "widget-button " + className;
  node.textContent = label;
  return node;
}

function createApp(model, manifest, evidence, svg, plates, glossary) {
  if (model.schemaVersion !== manifest.schemaVersion || evidence.schemaVersion !== manifest.schemaVersion ||
      local("manifest.json") !== new URL(manifest.path + "manifest.json", document.baseURI).href) {
    throw new Error("Các tệp dự đoán thuộc những phiên bản khác nhau.");
  }
  const engine = createEngine(model);
  const names = model.models, levels = model.levels;
  const columns = ["id", ...model.features, "actual"];
  const toRow = values => Object.fromEntries(columns.map((name, i) => [name, values[i]]));
  const train = evidence.train.map(toRow);
  const properIDs = new Set(manifest.splits.proper.ids);
  const data = {engine, evidence, names, levels, test: evidence.test.map(toRow),
    training: {full: train, conformal: train.filter(row => properIDs.has(row.id))},
    radii: Object.fromEntries(names.map(name =>
      [name, Object.fromEntries(levels.map((level, i) => [level, model.predictors.conformal[name].radii[i]]))]))};

  const initial = () => ({values: {...evidence.defaults}, model: names[0], protocol: "conformal",
    level: levels.at(-1), section: "predict", feature: evidence.numeric[0], view: "trend",
    reliability: "individual", compare: false});
  let state = initial();
  let revision = 0, animation, committed = true;
  const summary = find(".pg-summary"), fieldset = find(".pg-field"), form = find(".pg-form"),
    command = find(".pg-command"), atlas = find(".pg-atlas"), view = find(".pg-view"),
    supportNote = find(".pg-support-note"), status = find("#pg-status");
  const levelHost = controlHost("pg-interval-control"), levelsControl = controlHost();
  const fixed = controlHost("pg-fixed-level");
  fixed.innerHTML = "<span>PI cá thể OLS</span><strong>95% cố định</strong>";
  const predict = button("Dự đoán", "submit", "pg-predict");
  predict.setAttribute("form", form.id);
  const reset = button("Đặt lại", "button", "pg-reset");
  const [modelHost, protocolHost] = [controlHost(), controlHost()];
  levelHost.append(levelsControl, fixed);
  command.append(modelHost, protocolHost, levelHost, predict, reset);

  const setChoice = (key, value) => {
    if (value === state[key]) return;
    state[key] = value;
    committed = false;
    update();
  };
  const modelField = select(modelHost, "pg-model", "Mô hình",
    names.map(name => [MODEL_NAMES[name], name]), value => setChoice("model", value));
  const protocolField = select(protocolHost, "pg-protocol", "Chế độ",
    [["Khoảng cá thể", "conformal"], ["Benchmark", "full"]], value => setChoice("protocol", value));
  const levelField = select(levelsControl, "pg-level", "Mức bao phủ",
    levels.map(level => [`${100 * level}%`, level]), value => setChoice("level", Number(value)));
  const presetField = select(find(".pg-preset"), "pg-preset", "Chọn cá thể mẫu",
    [["Tùy chỉnh", ""], ...evidence.presets.map(({label, id}) => [label, id])], value => {
      if (!value) return;
      const preset = evidence.presets.find(row => row.id === Number(value));
      fill(preset.values);
      committed = false;
      update();
    });
  const categoryFields = {};
  for (const [key, choices] of Object.entries(evidence.categories)) {
    const host = controlHost();
    find(".pg-pair").append(host);
    categoryFields[key] = select(host, "pg-" + key, evidence.labels[key],
      choices.map(value => [category(value), value]), value => edit(key, value));
  }
  const feature = select(find(".pg-feature"), "pg-feature", "Biến trên biểu đồ",
    model.features.map(key => [evidence.labels[key], key]), value => {
      state.feature = value;
      update();
    });
  const compare = find(".pg-compare input");
  compare.addEventListener("change", () => { state.compare = compare.checked; update(); });
  const measurements = {};
  for (const key of evidence.numeric) {
    const host = controlHost();
    find(".pg-calipers").append(host);
    measurements[key] = viewState({field: key, description: evidence.labels[key],
      value: state.values[key], valid: true, reset_count: 0, ...evidence.ranges[key]});
    measurement.render({model: measurements[key], el: host, onEdit: edit});
  }

  const species = evidence.categories.species;
  const imageURLs = suffix => Object.fromEntries(species.map(name => [name, local(name.toLowerCase() + suffix + ".webp")]));
  const anatomyView = viewState({svg, plates, species: state.values.species, art: imageURLs(""),
    portraits: imageURLs("-detail"), available_species: species, values: state.values, reset_count: 0});
  anatomy.render({model: anatomyView, el: atlas});

  const makePicker = (selector, key, options, legend, fullscreen = false) => {
    const localState = viewState({options: Object.entries(options).map(([id, label]) => [label, id]),
      legend, fullscreen, value: state[key]}, value => {
      state[key] = value;
      delete fieldset.dataset.settings;
      update();
    });
    picker.render({model: localState, el: find(selector)});
    return localState;
  };
  const section = makePicker(".pg-nav", "section", SECTIONS, "Không gian phân tích", true);
  const graphView = makePicker(".pg-view-picker", "view", VIEWS, "Biểu đồ");
  const reliability = makePicker(".pg-reliability", "reliability",
    {individual: "Cá thể test", width: "Bao phủ và độ rộng"}, "Kiểm chứng khoảng");
  const chart = viewState({graph: null, description: "", inspection: null, reset_count: 0});
  inspector.render({model: chart, el: find(".pg-chart"), drawPlot});

  function edit(key, value) {
    if (value === state.values[key]) return;
    state.values[key] = value;
    presetField.value = "";
    committed = false;
    update();
  }

  function fill(values) {
    state.values = {...values};
    for (const key of evidence.numeric) {
      const measure = measurements[key];
      measure.update({value: values[key], reset_count: measure.get("reset_count") + 1});
    }
  }

  function configure() {
    const {protocol, model, section: active, view: activeView} = state;
    const predictSection = active === "predict", conformal = protocol === "conformal";
    const trend = predictSection && activeView === "trend";
    const title = {predict: TITLES[activeView], compare: conformal ? "Khoảng dự đoán theo mô hình" : "Chênh lệch MAE so với OLS",
      verify: state.reliability === "width" ? "Bao phủ và độ rộng" : "Khoảng dự đoán trên tập test",
      method: "Từ sai số hiệu chỉnh đến khoảng cá thể"}[active];
    const meta = {compare: `${names.length} mô hình`, verify: `${data.test.length} cá thể test`, method: "Split conformal"}[active];
    const chapter = find(".pg-chapter");
    if (chapter.dataset.title !== title) {
      chapter.dataset.title = title;
      chapter.innerHTML = `${meta ? `<span class="pg-figure-context">${meta}</span>` : ""}
        <h3 id="pg-figure-heading" tabindex="-1">${title}</h3>`;
    }
    find(".pg-layout").className = "pg-layout pg-page-" + active + (predictSection ? "" : " pg-analysis");
    show(atlas, predictSection);
    show(form, predictSection);
    show(find(".pg-view-picker"), predictSection);
    show(find(".pg-feature"), trend);
    show(find(".pg-compare"), trend);
    show(find(".pg-reliability"), active === "verify" && conformal);
    show(find(".pg-switch"), (active === "verify" || active === "method") && !conformal);
    show(levelHost, conformal || model === "OLS");
    show(levelsControl, conformal);
    show(fixed, !conformal && model === "OLS");
    modelField.value = model;
    protocolField.value = protocol;
    levelField.value = state.level;
    feature.value = state.feature;
    compare.checked = state.compare;
    section.set("value", active);
    graphView.set("value", activeView);
    reliability.set("value", state.reliability);
    for (const [key, input] of Object.entries(categoryFields)) input.value = state.values[key];
    anatomyView.update({species: state.values.species, values: {...state.values}});
  }

  function update(activate = false) {
    const snapshot = {...state, values: {...state.values}, revision: ++revision};
    configure();
    const support = warning(evidence, snapshot.protocol, snapshot.values);
    supportNote.innerHTML = support.html;
    show(supportNote, Boolean(support.html));
    const invalid = model.features.some(key => snapshot.values[key] == null);
    predict.disabled = invalid;
    let result;
    if (committed && !invalid) {
      result = engine.predict(snapshot.protocol, snapshot.model, snapshot.values, snapshot.level);
      const alternatives = {};
      if (snapshot.compare && snapshot.section === "predict" && snapshot.view === "trend") {
        for (const name of names) alternatives[name] = engine.point(snapshot.protocol, name, snapshot.values);
      }
      const answer = renderResult(evidence, manifest, snapshot, result, alternatives, support);
      summary.innerHTML = answer.html;
      status.textContent = answer.announcement;
      summary.querySelector(".pg-settings-toggle")?.setAttribute("aria-expanded", String(fieldset.dataset.settings === "open"));
      if (activate && panel.hasAttribute("data-compact")) summary.querySelector("h3").focus();
    } else {
      const message = invalid ? "Kiểm tra số đo được đánh dấu trước khi dự đoán." :
        "Số liệu cá thể đã đổi. Bấm Dự đoán để cập nhật.";
      summary.innerHTML = `<section class="pg-notice"><h3>Khối lượng dự đoán</h3><p>${message}</p></section>`;
      status.textContent = [message, support.summary].filter(Boolean).join(" ");
    }
    cancelAnimationFrame(animation);
    chart.update({graph: null, description: "", inspection: null});
    find(".pg-chart-caption").replaceChildren();
    const reading = find(".pg-takeaway");
    reading.textContent = result ? "Đang vẽ biểu đồ…" : "Bấm Dự đoán để xem biểu đồ của cá thể này.";
    animation = requestAnimationFrame(() => {
      if (revision !== snapshot.revision) return;
      const output = figure(data, snapshot, result);
      if (!output) return;
      reading.innerHTML = (output.split || "") + `<p>${escapeHTML(output.takeaway)}</p>`;
      if (output.graph) {
        const key = snapshot.section === "predict" ? snapshot.view :
          snapshot.section === "compare" && snapshot.protocol === "full" ? "bootstrap" : snapshot.section;
        const [help, detail] = HELP[key];
        find(".pg-chart-caption").innerHTML = `<div class="pg-caption">${output.caption}
          <details class="pg-help"><summary>${help}</summary>${detail}</details></div>`;
        chart.update({graph: output.graph, description: output.takeaway, inspection: output.inspection});
        find(".pg-chart").dataset.predictionRevision = snapshot.revision;
      }
    });
  }

  form.addEventListener("submit", event => {
    event.preventDefault();
    if (predict.disabled) return;
    committed = true;
    update(true);
  });
  reset.addEventListener("click", () => {
    state = initial();
    fill(state.values);
    presetField.value = "";
    delete fieldset.dataset.settings;
    anatomyView.update({reset_count: anatomyView.get("reset_count") + 1});
    chart.update({reset_count: chart.get("reset_count") + 1});
    for (const details of find(".pg-glossary-host").querySelectorAll("details")) details.open = false;
    committed = true;
    update();
  });
  find(".pg-switch").addEventListener("click", () => {
    state.protocol = "conformal";
    update();
    protocolField.focus();
  });
  panel.addEventListener("click", event => {
    if (event.target.closest(".pg-settings-toggle")) {
      const toggle = event.target.closest(".pg-settings-toggle");
      const open = fieldset.dataset.settings !== "open";
      fieldset.dataset.settings = open ? "open" : "";
      toggle.setAttribute("aria-expanded", String(open));
      if (open) modelField.focus();
      return;
    }
    if (event.target.closest(".pg-jump")) {
      find("#pg-figure-heading").focus();
      return;
    }
    const key = event.target.closest("[data-edit-field]")?.dataset.editField;
    if (key || event.target.closest(".pg-edit")) {
      state.section = "predict";
      update();
      find(`[data-field="${key || evidence.numeric[0]}"] input[type=text]`).focus();
    }
  });

  find(".pg-glossary-host").innerHTML = glossary +
    `<p class="pg-build"><a href="./manifest.json">Phiên bản dữ liệu và mô hình</a> · <a href="${local("font-licenses.txt")}">Giấy phép phông chữ</a></p>`;
  show(command, true);
  show(view, true);
  update();
  panel.dataset.release = manifest.release;
}

async function start() {
  try {
    createApp(...await Promise.all([asset("models.json"), asset("manifest.json"), asset("evidence.json"),
      asset("anatomy.svg", "text"), asset("plates.json"), asset("glossary.html", "text")]));
  } catch (error) {
    console.error(error);
    find(".pg-summary").innerHTML = '<section class="pg-notice"><h3>Khối lượng dự đoán</h3>' +
      '<p role="status">Chưa tải được dữ liệu dự đoán. Kiểm tra kết nối và thử lại.</p></section>';
    const retry = button("Tải lại", "button", "pg-status-error");
    retry.addEventListener("click", () => location.reload());
    find(".pg-notice").append(retry);
  }
}

start();
