function render({ model, el }) {
  el.setAttribute("data-lm-suppress-shortcuts", "true");
  el.addEventListener("keydown", (event) => {
    if (event.target.matches("summary, .pg-jump") && [" ", "Enter"].includes(event.key)) event.stopPropagation();
  });
  const abort = new AbortController();
  // The form widgets and the button have independent Jupyter comms. Honor a click
  // after the kernel has applied the visible selections and measurements.
  const pendingInputs = new Map();
  let queuedPrediction = false, enabling;
  const panel = () => el.closest(".pg-summary")?.closest(".penguin-panel");
  function forwardPrediction() {
    if (!queuedPrediction || pendingInputs.size) return;
    const button = panel()?.querySelector(".pg-predict");
    if (!button) return;
    if (button.disabled) {
      if (!enabling) {
        enabling = new MutationObserver(forwardPrediction);
        enabling.observe(button, {attributes:true, attributeFilter:["disabled"]});
      }
      return;
    }
    queuedPrediction = false;
    enabling?.disconnect();
    enabling = null;
    button.click();
  }
  function acknowledgeInputs() {
    const applied = model.get("applied_inputs");
    for (const [key, value] of pendingInputs) {
      if (applied[key] === value) pendingInputs.delete(key);
    }
    forwardPrediction();
  }
  el.ownerDocument.addEventListener("input", event => {
    if (!panel()?.contains(event.target)) return;
    queuedPrediction = false;
    const select = event.target.closest(".pg-form select,.pg-command select");
    if (select) {
      const label = select.labels?.[0]?.textContent.trim();
      if (select.closest(".pg-preset")) {
        pendingInputs.clear();
        if (select.selectedIndex === 0) return;
      }
      if (label) pendingInputs.set(label, select.value);
    } else if (event.target.matches(".pg-measure input")) {
      const key = event.target.closest("[data-field]").dataset.field;
      const raw = event.target.value.trim();
      pendingInputs.set(key, raw ? Number(raw.replace(",", ".")) : null);
    }
  }, {capture:true, signal:abort.signal});
  el.ownerDocument.addEventListener("click", event => {
    const group = panel();
    if (!group?.contains(event.target)) return;
    if (event.target.closest(".pg-reset")) {
      queuedPrediction = false;
      pendingInputs.clear();
    }
    if (!event.target.closest(".pg-predict")) return;
    queuedPrediction = false;
    acknowledgeInputs();
    if (!pendingInputs.size) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    queuedPrediction = true;
  }, {capture:true, signal:abort.signal});
  model.on("change:applied_inputs", acknowledgeInputs);
  function invalidateExport(event) {
    if (!event.target.closest(".pg-form select,.pg-form input,.pg-command select")) return;
    if (!el.closest(".penguin-panel")?.contains(event.target)) return;
    const link = el.querySelector(".pg-export");
    if (!link) return;
    if (event.target.closest(".pg-preset") && event.target.selectedIndex === 0) return;
    const field = event.target.closest("[data-field]")?.dataset.field;
    const raw = event.target.value.trim();
    if (field && /^[+-]?\d+(?:[.,]\d+)?$/.test(raw) &&
        Number(raw.replace(",", ".")) === JSON.parse(link.dataset.measurements)[field]) return;
    link.remove();
  }
  el.ownerDocument.addEventListener("input", invalidateExport, {capture:true, signal:abort.signal});
  const output = document.createElement("div");
  const settingsId = "pg-settings-" + crypto.getRandomValues(new Uint32Array(2)).join("-");
  function connectSettings(toggle) {
    const field = panel()?.querySelector(".pg-field");
    const settings = field?.querySelector(".pg-command");
    if (!settings || !toggle) return;
    settings.id = settingsId;
    toggle.setAttribute("aria-controls", settingsId);
    toggle.setAttribute("aria-expanded", String(field.dataset.settings === "open"));
  }
  let reveal = false;
  el.ownerDocument.addEventListener("click", event => {
    if (!el.closest(".pg-summary")) return;
    const panel = el.closest(".penguin-panel");
    if (panel?.contains(event.target) && event.target.closest(".pg-switch")) {
      panel.querySelector(".pg-view h3")?.focus();
    }
    const predict = event.target.closest(".pg-predict");
    reveal = Boolean(predict && panel?.contains(predict) && panel.clientWidth <= 850 &&
                     panel.querySelector('.pg-nav input[value="predict"]')?.checked);
  }, {capture:true, signal:abort.signal});
  el.ownerDocument.addEventListener("input", () => { reveal = false; }, {signal:abort.signal});
  function revealResult() {
    const title = output.querySelector(".pg-answer h3");
    if (title && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      output.querySelector(".pg-mass")?.animate(
        [{transform:"translateY(3px)"}, {transform:"translateY(0)"}], {duration:220, easing:"ease-out"}
      );
    }
    if (title && reveal) { reveal = false; title.focus(); }
  }
  const status = document.createElement("div");
  status.className = "pg-sr-only";
  status.setAttribute("role", "status");
  status.setAttribute("aria-atomic", "true");
  el.append(output, status);
  output.addEventListener("click", (event) => {
    const toggle = event.target.closest(".pg-settings-toggle");
    if (toggle) {
      const field = toggle.closest(".pg-field");
      field.dataset.settings = field.dataset.settings === "open" ? "closed" : "open";
      connectSettings(toggle);
      return;
    }
    if (event.target.closest(".pg-edit")) {
      const radio = el.closest(".penguin-panel").querySelector('.pg-nav input[value="predict"]');
      radio.click();
      radio.focus();
      const preset = el.closest(".penguin-panel").querySelector(".pg-preset select");
      if (!preset) return;
      const focusField = () => {
        if (!preset.getClientRects().length || !radio.checked) return;
        observer.disconnect();
        if (document.activeElement === radio) preset.focus();
      };
      const observer = new ResizeObserver(focusField);
      observer.observe(preset);
      focusField();
      setTimeout(() => observer.disconnect(), 3000);
      return;
    }
    const jump = event.target.closest(".pg-jump");
    if (!jump) return;
    const targets = {chart: ".pg-view .pg-views input:checked"};
    const panel = el.closest(".penguin-panel");
    const visible = [...panel.querySelectorAll(targets[jump.dataset.target])].find(node => node.getClientRects().length);
    (visible || panel.querySelector(".pg-view h3"))?.focus();
  });
  function show() {
    // Editing a measurement must not move the form underneath the pointer.
    const wasOpen = output.querySelector("details")?.open;
    output.innerHTML = model.get("value");
    connectSettings(output.querySelector(".pg-settings-toggle"));
    const details = output.querySelector("details");
    if (details && wasOpen) details.open = true;
  }
  function announce() { status.textContent = model.get("announcement"); }
  function closeDetails() {
    for (const details of output.querySelectorAll("details[open]")) details.open = false;
  }
  model.on("change:value", show);
  model.on("change:announcement", announce);
  model.on("change:completed", revealResult);
  model.on("change:reset_count", closeDetails);
  show();
  announce();
  return () => {
    abort.abort();
    model.off("change:value", show);
    model.off("change:announcement", announce);
    model.off("change:completed", revealResult);
    enabling?.disconnect();
    model.off("change:applied_inputs", acknowledgeInputs);
    model.off("change:reset_count", closeDetails);
  };
}
export default { render };
