// Keep the editable spelling separate from the validated measurement sent to the kernel.
function render({ model, el }) {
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
    '<input type="text" inputmode="decimal" autocomplete="off" spellcheck="false" required>' +
    '<div class="pg-slider-row"><span aria-hidden="true"></span><input type="range"><span aria-hidden="true"></span></div>' +
    '<span class="pg-field-error" aria-live="polite"></span>';
  const label = el.querySelector("label"), input = el.querySelector('[type="text"]');
  const range = el.querySelector('[type="range"]'), hint = el.querySelector(".pg-field-error");
  label.htmlFor = input.id = id;
  label.textContent = title;
  hint.id = id + "-error";
  input.setAttribute("aria-describedby", hint.id);
  Object.assign(range, {min, max, step});
  range.setAttribute("aria-label", title + " · thanh trượt");
  el.querySelectorAll(".pg-slider-row span").forEach((span,i) => span.textContent = fmt.format(i ? max : min));
  const link = el.querySelector(".pg-map-link");
  link.setAttribute("aria-label", "Xem trên sơ đồ · " + title);
  link.addEventListener("click", () => el.closest(".penguin-panel")?.querySelector('[data-measure="'+key+'"]')?.focus());
  el.addEventListener("keydown", e => {
    if (!(e.ctrlKey || e.metaKey || e.altKey) && e.key !== "Escape") e.stopPropagation();
  });
  function error(text) {
    hint.textContent = text;
    input.setAttribute("aria-invalid", String(Boolean(text)));
    input.setCustomValidity(text);
  }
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
    model.set("valid", !message);
    if (!message) {
      range.value = value;
      model.set("value", value);
    }
    model.save_changes();
  }
  input.addEventListener("input", () => commit(input.value));
  range.addEventListener("input", () => {
    input.value = fmt.format(Number(range.value));
    commit(input.value);
  });
  function reset() {
    range.value = model.get("value");
    input.value = fmt.format(model.get("value"));
    error("");
  }
  function sync() {
    range.value = model.get("value");
    if (document.activeElement !== input) input.value = fmt.format(model.get("value"));
  }
  model.on("change:value", sync);
  model.on("change:reset_count", reset);
  reset();
  return () => { model.off("change:value", sync); model.off("change:reset_count", reset); };
}
export default {render};
