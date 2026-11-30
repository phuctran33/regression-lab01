async function render({ model, el }) {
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
  let connection = "ready";
  const waitingForInputs = () => pendingInputs.size || panel()?.querySelector("[data-syncing]");
  function forwardPrediction() {
    if (!queuedPrediction || waitingForInputs() || connection === "lost" || connection === "ended") return;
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
  el.ownerDocument.addEventListener("pg-measurement-applied", event => {
    if (panel()?.contains(event.target)) acknowledgeInputs();
  }, {signal:abort.signal});
  // A rapid return to the previous selection also needs an acknowledgment. Use the
  // native dropdown's index patch and idle callback, just like the measurement widget.
  const selectIds = Object.entries(model.get("select_ids") || {});
  const selects = new Map(await Promise.all(selectIds.map(async ([label, id]) =>
    [label, await model.widget_manager.get_model(id)])));
  const selectEdits = new WeakMap();
  el.ownerDocument.addEventListener("change", event => {
    const select = event.target;
    if (!select.matches("select") || !panel()?.contains(select)) return;
    const control = selects.get(select.labels?.[0]?.textContent.trim());
    if (!control || control.get("index") === select.selectedIndex) return;
    const revision = (selectEdits.get(select) || 0) + 1;
    selectEdits.set(select, revision);
    select.dataset.syncing = "";
    control.set("index", select.selectedIndex);
    control.save_changes({iopub:{status(reply) {
      if (reply.content.execution_state !== "idle" || selectEdits.get(select) !== revision) return;
      delete select.dataset.syncing;
      acknowledgeInputs();
    }}});
  }, {capture:true, signal:abort.signal});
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
    if (!waitingForInputs() && connection !== "lost" && connection !== "ended") return;
    event.preventDefault();
    event.stopImmediatePropagation();
    queuedPrediction = connection !== "lost" && connection !== "ended";
  }, {capture:true, signal:abort.signal});
  model.on("change:applied_inputs", acknowledgeInputs);
  function invalidateResult(event) {
    if (!panel()?.contains(event.target) || !event.target.matches(".pg-form select,.pg-form input,.pg-command select")) return;
    const link = el.querySelector(".pg-export");
    if (!link) return;
    if (event.target.matches("select")) {
      const label = event.target.labels?.[0]?.textContent.trim();
      if (JSON.parse(link.dataset.inputs || "{}")[label] === event.target.value) return;
    }
    if (event.target.closest(".pg-preset") && event.target.selectedIndex === 0) return;
    const field = event.target.closest("[data-field]")?.dataset.field;
    const raw = event.target.value.trim();
    if (field && /^[+-]?\d+(?:[.,]\d+)?$/.test(raw) &&
        Number(raw.replace(",", ".")) === JSON.parse(link.dataset.measurements)[field]) return;
    showNotice("Khối lượng dự đoán", "Số liệu cá thể đã đổi. Bấm Dự đoán để cập nhật.");
  }
  el.ownerDocument.addEventListener("input", invalidateResult, {capture:true, signal:abort.signal});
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
    const editField = event.target.closest("[data-edit-field]")?.dataset.editField;
    const toggle = event.target.closest(".pg-settings-toggle");
    if (toggle) {
      const field = toggle.closest(".pg-field");
      field.dataset.settings = field.dataset.settings === "open" ? "closed" : "open";
      connectSettings(toggle);
      return;
    }
    if (editField || event.target.closest(".pg-edit")) {
      const panel = el.closest(".penguin-panel");
      const control = panel.querySelector(editField
        ? `[data-field="${CSS.escape(editField)}"] input[inputmode]` : ".pg-preset select");
      if (!control) return;
      const radio = panel.querySelector('.pg-nav input[value="predict"]');
      if (radio.checked && control.getClientRects().length) {
        control.focus();
        return;
      }
      radio.click();
      radio.focus();
      const focusField = () => {
        if (!control.getClientRects().length || !radio.checked) return;
        observer.disconnect();
        if (document.activeElement === radio) control.focus();
      };
      const observer = new ResizeObserver(focusField);
      observer.observe(control);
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
    if (connection !== "ready") return;
    // Editing a measurement must not move the form underneath the pointer.
    const wasOpen = output.querySelector("details")?.open;
    output.innerHTML = model.get("value");
    const exportLink = output.querySelector(".pg-export");
    if (exportLink && pendingInputs.size) {
      const snapshot = JSON.parse(exportLink.dataset.inputs || "{}");
      if ([...pendingInputs].some(([key, value]) => snapshot[key] !== value)) {
        showNotice("Khối lượng dự đoán", "Số liệu cá thể đã đổi. Bấm Dự đoán để cập nhật.");
        return;
      }
    }
    connectSettings(output.querySelector(".pg-settings-toggle"));
    const details = output.querySelector("details");
    if (details && wasOpen) details.open = true;
  }
  function announce() { if (connection === "ready") status.textContent = model.get("announcement"); }
  function closeDetails() {
    for (const details of output.querySelectorAll("details[open]")) details.open = false;
  }
  // Both JupyterLab and Voilà expose their session's native kernel through the widget manager.
  // Only the prediction summary has applied inputs; captions and glossary share this renderer.
  const kernel = selectIds.length || Object.keys(model.get("applied_inputs")).length ? model.widget_manager?.kernel : null;
  function showNotice(heading, message, action, callback) {
    const notice = document.createElement("section"), title = document.createElement("h3");
    notice.className = "pg-notice";
    notice.lang = "vi";
    title.textContent = heading;
    const description = document.createElement("p");
    description.textContent = message;
    notice.append(title, description);
    if (action) {
      const retry = document.createElement("button");
      retry.type = "button";
      retry.className = "pg-reconnect";
      retry.textContent = action;
      retry.addEventListener("click", callback);
      notice.append(retry);
    }
    output.replaceChildren(notice);
    status.textContent = message;
  }
  function updateConnection() {
    const ended = kernel.isDisposed || ["dead", "restarting", "autorestarting"].includes(kernel.status);
    if (connection === "ended") return;
    const interrupted = ended || kernel.connectionStatus !== "connected";
    if (interrupted) {
      const state = ended ? "ended" : "lost";
      if (connection === state) return;
      connection = state;
      queuedPrediction = false;
      const standalone = Boolean(el.ownerDocument.body.dataset.voila);
      const message = ended ? "Phiên mô hình đã dừng." : "Mất kết nối với kernel. Đang thử kết nối lại.";
      showNotice("Kết nối mô hình", message + (ended && !standalone ? " Khởi động lại kernel và chạy lại các ô trong notebook." : ""),
        standalone ? "Mở lại ứng dụng" : null, () => location.reload());
    } else if (connection === "lost") {
      connection = "recovered";
      showNotice("Kết nối mô hình", "Đã kết nối lại. Tính lại dự đoán từ số liệu hiện tại.",
        "Tính lại kết quả", () => panel()?.querySelector(".pg-predict")?.click());
    } else {
      return;
    }
    const group = panel();
    for (const part of group?.querySelectorAll(".pg-form, .pg-command, .pg-atlas") || []) {
      part.inert = interrupted;
    }
  }
  function complete() {
    if (connection === "recovered") connection = "ready";
    if (connection !== "ready") return;
    // An accepted repeat prediction can yield byte-identical HTML, so the
    // value-change handler alone cannot restore a locally retired result.
    if (!output.querySelector(".pg-answer")) show();
    announce();
    revealResult();
  }
  kernel?.connectionStatusChanged.connect(updateConnection);
  kernel?.statusChanged.connect(updateConnection);
  kernel?.disposed.connect(updateConnection);
  if (kernel && (kernel.isDisposed || kernel.connectionStatus !== "connected")) updateConnection();
  model.on("change:value", show);
  model.on("change:announcement", announce);
  model.on("change:completed", complete);
  model.on("change:reset_count", closeDetails);
  show();
  announce();
  return () => {
    abort.abort();
    model.off("change:value", show);
    model.off("change:announcement", announce);
    model.off("change:completed", complete);
    kernel?.connectionStatusChanged.disconnect(updateConnection);
    kernel?.statusChanged.disconnect(updateConnection);
    kernel?.disposed.disconnect(updateConnection);
    enabling?.disconnect();
    model.off("change:applied_inputs", acknowledgeInputs);
    model.off("change:reset_count", closeDetails);
  };
}
export default { render };
