// One native radio group per notebook output; arrow keys select a figure.
function render({ model, el }) {
  const group = document.createElement("fieldset");
  const legend = document.createElement("legend");
  legend.textContent = model.get("legend");
  legend.className = "pg-sr-only";
  group.className = "pg-views";
  group.lang = "vi";
  group.append(legend);
  const name = "figure-" + crypto.getRandomValues(new Uint32Array(4)).join("-");
  for (const [title, value] of model.get("options")) {
    const label = document.createElement("label");
    const radio = document.createElement("input");
    radio.type = "radio";
    radio.name = name;
    radio.value = value;
    const text = document.createElement("span");
    text.textContent = title;
    label.append(radio, text);
    if (model.get("fullscreen")) {
      label.dataset.short = {predict:"Dự đoán", compare:"So sánh", verify:"Kiểm chứng", method:"Phương pháp"}[value];
      radio.setAttribute("aria-label", title);
    }
    group.append(label);
  }
  group.addEventListener("keydown", (event) => {
    if (["ArrowRight", "ArrowLeft", "ArrowUp", "ArrowDown", " "].includes(event.key)) event.stopPropagation();
  });
  group.addEventListener("change", (event) => {
    model.set("value", event.target.value);
    model.save_changes();
  });
  function sync() {
    for (const radio of group.querySelectorAll("input")) radio.checked = radio.value === model.get("value");
  }
  model.on("change:value", sync);
  sync();
  el.append(group);
  const abort = new AbortController();
  let reflow, styleChanges, sizeFrame;
  if (model.get("fullscreen")) {
    // Some engines evaluate container queries at the unzoomed width of a notebook output.
    // The accessible working area is the panel's layout width in local CSS pixels.
    let panel;
    const updateSize = () => {
      const current = el.closest(".penguin-panel");
      if (!current) return;
      if (current !== panel) {
        panel = current;
        reflow.observe(panel);
        styleChanges.observe(panel, {attributes: true, attributeFilter: ["style"]});
      }
      panel.toggleAttribute("data-compact", panel.clientWidth <= 850);
    };
    const scheduleSize = () => {
      cancelAnimationFrame(sizeFrame);
      sizeFrame = requestAnimationFrame(updateSize);
    };
    reflow = new ResizeObserver(scheduleSize);
    styleChanges = new MutationObserver(scheduleSize);
    reflow.observe(el);
    updateSize();
  }
  if (model.get("fullscreen") && el.ownerDocument.fullscreenEnabled) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "pg-fullscreen";
    button.setAttribute("aria-label", "Toàn màn hình");
    button.title = "Toàn màn hình";
    const doc = el.ownerDocument;
    let active = false;
    function syncFullscreen() {
      const wasActive = active;
      active = doc.fullscreenElement === el.closest(".penguin-panel");
      button.title = active ? "Thoát toàn màn hình" : "Toàn màn hình";
      button.setAttribute("aria-label", button.title);
      if (wasActive && !active) button.focus();
    }
    button.addEventListener("click", async () => {
      try {
        if (active) await doc.exitFullscreen();
        else await el.closest(".penguin-panel").requestFullscreen();
      } catch {
        button.title = "Trình duyệt chưa cho phép toàn màn hình trong cửa sổ này.";
      }
    }, {signal:abort.signal});
    doc.addEventListener("fullscreenchange", syncFullscreen, {signal:abort.signal});
    el.append(button);
  }
  return () => {
    abort.abort();
    cancelAnimationFrame(sizeFrame);
    reflow?.disconnect();
    styleChanges?.disconnect();
    model.off("change:value", sync);
  };
}
export default { render };
