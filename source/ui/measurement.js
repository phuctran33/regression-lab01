// Keep the editable spelling separate from the validated measurement sent to the kernel.
function render({ model, el, onEdit }) {
  const title = model.get("description");
  const key = model.get("field");
  const id = "measure-" + crypto.getRandomValues(new Uint32Array(4)).join("-");
  const fmt = new Intl.NumberFormat("vi-VN", {useGrouping:false});
  const min = model.get("min"), max = model.get("max"), step = model.get("step");
  el.classList.add("pg-measure");
  el.dataset.field = key;
  el.lang = "vi";
  el.setAttribute("data-lm-suppress-shortcuts", "true");
  el.innerHTML = '<div class="pg-measure-title"><label></label><button type="button" class="pg-map-link">Sơ đồ</button></div>' +
    '<div class="pg-measure-value"><input type="text" inputmode="decimal" autocomplete="off" spellcheck="false" required><small aria-hidden="true"></small></div>' +
    '<div class="pg-slider-row"><span aria-hidden="true"></span><input type="range"><span class="pg-graduations" aria-hidden="true"></span><span class="pg-ruler-name" aria-hidden="true"></span><span aria-hidden="true"></span></div>' +
    '<span class="pg-field-error" aria-live="polite"></span>';
  const label = el.querySelector("label"), input = el.querySelector('[type="text"]');
  const range = el.querySelector('[type="range"]'), hint = el.querySelector(".pg-field-error");
  label.htmlFor = input.id = id;
  const short = {flipper_length_mm:"Cánh bơi", bill_length_mm:"Dài mỏ", bill_depth_mm:"Sâu mỏ"}[key];
  if (short) {
    const printed = document.createElement("span"), name = document.createElement("span");
    printed.textContent = short;
    printed.setAttribute("aria-hidden", "true");
    name.className = "pg-sr-only";
    name.textContent = title;
    label.append(printed, name);
    el.querySelector(".pg-measure-value small").textContent = "mm";
  } else {
    label.textContent = title;
  }
  hint.id = id + "-error";
  input.setAttribute("aria-describedby", hint.id);
  Object.assign(range, {min, max, step});
  range.setAttribute("aria-label", title + " · thanh trượt");
  const ticks = el.querySelectorAll(".pg-slider-row > span:not(.pg-graduations)");
  ticks[0].textContent = fmt.format(min);
  ticks[1].textContent = (short || title) + " · mm";
  ticks[2].textContent = fmt.format(max);
  const scale = el.querySelector(".pg-graduations");
  const division = key === "flipper_length_mm" ? 2 : key === "bill_depth_mm" ? .2 : 1;
  for (let i = Math.ceil(min / division); i * division < max; i++) {
    const value = i * division;
    const at = (value - min) / (max - min);
    const tick = document.createElement("i");
    tick.style.left = (100 * at) + "%";
    if (i % 5 === 0) {
      tick.className = "pg-major";
      if (at > .06 && at < .94) tick.textContent = fmt.format(value);
    }
    scale.append(tick);
  }
  const link = el.querySelector(".pg-map-link");
  link.setAttribute("aria-label", "Xem trên sơ đồ · " + title);
  link.addEventListener("click", () => el.closest(".penguin-panel")?.querySelector('.pg-scene [data-measure="'+key+'"]')?.focus());
  el.addEventListener("keydown", e => {
    if (!(e.ctrlKey || e.metaKey || e.altKey) && e.key !== "Escape") e.stopPropagation();
  });
  function error(text) {
    hint.textContent = text;
    input.setAttribute("aria-invalid", String(Boolean(text)));
    input.setCustomValidity(text);
  }
  function updatePreview() {
    el.dispatchEvent(new Event("pg-measurement", {bubbles:true}));
  }
  let editNumber = 0, current = model.get("value"), valid = model.get("valid");
  function commit(raw) {
    const spelling = raw.trim();
    const value = Number(spelling.replace(",", "."));
    let message = "";
    if (!spelling) message = "Nhập số đo bằng mm.";
    else if (!/^[+-]?\d+(?:[.,]\d+)?$/.test(spelling) || !Number.isFinite(value))
      message = "Dùng chữ số và một dấu thập phân, ví dụ 44,7.";
    else if (value < min || value > max) message = `Nhập từ ${fmt.format(min)} đến ${fmt.format(max)} mm.`;
    else if (Math.abs((value-min)/step - Math.round((value-min)/step)) > 1e-7)
      message = `Nhập theo bước ${fmt.format(step)} mm.`;
    error(message);
    const changed = valid !== !message || (!message && current !== value);
    valid = !message;
    if (!message) {
      range.value = value;
      current = value;
    }
    if (changed && onEdit) {
      onEdit(key, valid ? current : null);
    } else if (changed) {
      const edit = ++editNumber;
      el.dataset.syncing = "";
      // Send every edit on the shell channel. The widget throttle would keep a
      // newer patch in memory if the previous idle reply never arrived.
      const measurement = valid ? {valid, value:current} : {valid};
      model.send({measurement}, {iopub:{status(reply) {
        if (reply.content.execution_state !== "idle" || edit !== editNumber) return;
        delete el.dataset.syncing;
        el.dispatchEvent(new Event("pg-measurement-applied", {bubbles:true}));
      }}});
    }
    updatePreview();
    el.dispatchEvent(new CustomEvent("pg-measurement-input",
      {bubbles:true, detail:{key, value:valid ? current : null}}));
  }
  input.addEventListener("input", () => commit(input.value));
  range.addEventListener("input", () => {
    input.value = fmt.format(Number(range.value));
    commit(input.value);
  });
  function restore(value) {
    editNumber++;
    delete el.dataset.syncing;
    current = value;
    valid = true;
    range.value = value;
    input.value = fmt.format(value);
    error("");
    updatePreview();
  }
  const reset = () => {
    if (!el.hasAttribute("data-syncing")) restore(model.get("value"));
  };
  function sync() {
    if (el.hasAttribute("data-syncing")) return;
    current = model.get("value");
    range.value = current;
    if (document.activeElement !== input) input.value = fmt.format(current);
    updatePreview();
  }
  const reconcile = event => restore(event.detail);
  el.addEventListener("pg-reconciled-measurement", reconcile);
  model.on("change:value", sync);
  model.on("change:reset_count", reset);
  reset();
  return () => {
    el.removeEventListener("pg-reconciled-measurement", reconcile);
    model.off("change:value", sync);
    model.off("change:reset_count", reset);
  };
}
export default {render};
