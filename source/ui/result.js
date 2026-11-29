function render({ model, el }) {
  el.setAttribute("data-lm-suppress-shortcuts", "true");
  el.addEventListener("keydown", (event) => {
    if (event.target.matches("summary, .pg-jump") && [" ", "Enter"].includes(event.key)) event.stopPropagation();
  });
  const abort = new AbortController();
  // A widget may still have a newer preset in its comm buffer when the user presses Predict.
  // Wait for the kernel to acknowledge that exact row before forwarding the click.
  let requestedPreset = null, queuedPrediction = false;
  const panel = () => el.closest(".pg-summary")?.closest(".penguin-panel");
  el.ownerDocument.addEventListener("input", event => {
    if (!panel()?.contains(event.target)) return;
    if (event.target.matches(".pg-preset select")) {
      requestedPreset = event.target.value;
    } else {
      requestedPreset = null;
    }
    queuedPrediction = false;
  }, {capture:true, signal:abort.signal});
  el.ownerDocument.addEventListener("click", event => {
    const group = panel();
    if (!group?.contains(event.target) || !event.target.closest(".pg-predict") || requestedPreset === null) return;
    if (requestedPreset !== model.get("applied_preset") && requestedPreset !== group.querySelector(".pg-preset select").options[0].value) {
      event.preventDefault();
      event.stopImmediatePropagation();
      queuedPrediction = true;
    }
  }, {capture:true, signal:abort.signal});
  function acknowledgePreset() {
    if (requestedPreset !== model.get("applied_preset")) return;
    requestedPreset = null;
    if (queuedPrediction) {
      queuedPrediction = false;
      panel()?.querySelector(".pg-predict")?.click();
    }
  }
  model.on("change:applied_preset", acknowledgePreset);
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
  let reveal = false;
  el.ownerDocument.addEventListener("click", event => {
    if (!el.closest(".pg-summary")) return;
    const panel = el.closest(".penguin-panel");
    if (panel?.contains(event.target) && event.target.closest(".pg-switch")) {
      panel.querySelector(".pg-view h3")?.focus();
    }
    const predict = event.target.closest(".pg-predict");
    reveal = Boolean(predict && panel?.contains(predict) && panel.clientWidth <= 760 &&
                     panel.querySelector('.pg-nav input[value="predict"]')?.checked);
  }, {capture:true, signal:abort.signal});
  el.ownerDocument.addEventListener("input", () => { reveal = false; }, {signal:abort.signal});
  function revealResult() {
    const title = output.querySelector(".pg-answer h3");
    if (title && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      output.querySelector(".pg-mass")?.animate([{opacity:.35}, {opacity:1}], {duration:240});
    }
    if (title && reveal) { reveal = false; title.focus(); }
  }
  const status = document.createElement("div");
  status.className = "pg-sr-only";
  status.setAttribute("role", "status");
  status.setAttribute("aria-atomic", "true");
  el.append(output, status);
  output.addEventListener("click", (event) => {
    if (event.target.closest(".pg-edit")) {
      const radio = el.closest(".penguin-panel").querySelector('.pg-nav input[value="predict"]');
      radio.click();
      radio.focus();
      const form = el.closest(".penguin-panel").querySelector(".pg-form");
      const focusField = () => {
        if (!form.getClientRects().length || !radio.checked) return;
        observer.disconnect();
        if (document.activeElement === radio) form.querySelector("select")?.focus();
      };
      const observer = new ResizeObserver(focusField);
      observer.observe(form);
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
    model.off("change:applied_preset", acknowledgePreset);
    model.off("change:reset_count", closeDetails);
  };
}
export default { render };
