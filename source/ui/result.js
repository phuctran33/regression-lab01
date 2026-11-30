async function render({ model, el }) {
  el.setAttribute("data-lm-suppress-shortcuts", "true");
  el.addEventListener("keydown", (event) => {
    if (event.target.matches("summary, .pg-jump") && [" ", "Enter"].includes(event.key)) event.stopPropagation();
  });
  const abort = new AbortController();
  const standalone = Boolean(el.ownerDocument.body.dataset.voila);
  const storageKey = "palmer-voila-form";
  const recoveryVersion = model.get("recovery_version");
  const measurementKeys = ["flipper_length_mm", "bill_length_mm", "bill_depth_mm"];
  // The form widgets and button use independent comms. Wait for the kernel to apply edits.
  const pendingInputs = new Map();
  let queuedPrediction = false, enabling;
  const panel = () => el.closest(".pg-summary")?.closest(".penguin-panel");
  let connection = "ready", request = null, recoveryTimer, waitTimer;
  let restoreOnConnect = null;
  const available = () => connection === "ready" || connection === "recovered";
  const waitingForInputs = () => pendingInputs.size || panel()?.querySelector("[data-syncing]");
  function stopWaiting() {
    clearTimeout(waitTimer);
    enabling?.disconnect();
    enabling = null;
  }
  function forwardPrediction() {
    if (!queuedPrediction || waitingForInputs() || !available()) return;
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
    stopWaiting();
    button.click();
  }
  el.ownerDocument.addEventListener("pg-measurement-applied", event => {
    if (panel()?.contains(event.target)) acknowledgeInputs();
  }, {signal:abort.signal});
  el.ownerDocument.addEventListener("pg-measurement-input", event => {
    if (!panel()?.contains(event.target)) return;
    const {key, value} = event.detail;
    pendingInputs.set(key, value);
    acknowledgeInputs();
  }, {signal:abort.signal});
  // Send directly on the shell channel, like measurements. A missing idle reply
  // must not leave a second native index patch buffered behind it.
  const selectIds = Object.entries(model.get("select_ids") || {});
  const selects = new Map(await Promise.all(selectIds.map(async ([label, id]) =>
    [label, await model.widget_manager.get_model(id)])));
  const selectEdits = new WeakMap();
  el.ownerDocument.addEventListener("change", event => {
    const select = event.target;
    if (!select.matches("select") || !panel()?.contains(select)) return;
    const control = selects.get(select.labels?.[0]?.textContent.trim());
    if (!control) return;
    event.stopPropagation();
    if (!available() || control.get("index") === select.selectedIndex) return;
    const revision = Symbol();
    selectEdits.set(select, revision);
    select.dataset.syncing = "";
    const index = select.selectedIndex;
    control.set_state({index});
    control.comm.send({method:"update", state:{index}, buffer_paths:[]}, {iopub:{status(reply) {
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
    saveInputs();
    updateSupport();
  }
  el.ownerDocument.addEventListener("input", event => {
    if (!panel()?.contains(event.target)) return;
    queuedPrediction = false;
    stopWaiting();
    const select = event.target.closest(".pg-form select,.pg-command select");
    if (select) {
      const label = select.labels?.[0]?.textContent.trim();
      if (select.closest(".pg-preset")) {
        pendingInputs.clear();
        if (select.selectedIndex === 0) return;
      }
      if (label) pendingInputs.set(label, select.value);
      updateSupport();
    }
  }, {capture:true, signal:abort.signal});
  el.ownerDocument.addEventListener("click", event => {
    const group = panel();
    if (!group?.contains(event.target)) return;
    if (event.target.closest(".pg-reset")) {
      queuedPrediction = false;
      stopWaiting();
      if (!available() || connection === "recovered" || waitingForInputs()) {
        event.preventDefault();
        event.stopImmediatePropagation();
        if (available()) requestInputs(true);
        return;
      }
    }
    if (!event.target.closest(".pg-predict")) return;
    queuedPrediction = false;
    acknowledgeInputs();
    if (!waitingForInputs() && available()) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    queuedPrediction = available();
    if (queuedPrediction) {
      stopWaiting();
      waitTimer = setTimeout(() => {
        if (queuedPrediction && available()) requestInputs(false);
      }, 5000);
    }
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
  let shownValue;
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
  const descriptions = document.createElement("div");
  descriptions.className = "pg-sr-only";
  el.append(output, status, descriptions);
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
    const html = model.get("value");
    if (html === shownValue) return;
    // Editing a measurement must not move the form underneath the pointer.
    const wasOpen = output.querySelector("details")?.open;
    output.innerHTML = html;
    shownValue = html;
    const exportLink = output.querySelector(".pg-export");
    if (exportLink && waitingForInputs()) {
      const snapshot = JSON.parse(exportLink.dataset.inputs || "{}");
      if (panel()?.querySelector("[data-syncing]") || [...pendingInputs].some(([key, value]) => snapshot[key] !== value)) {
        showNotice("Khối lượng dự đoán", "Số liệu cá thể đã đổi. Bấm Dự đoán để cập nhật.");
        return;
      }
    }
    connectSettings(output.querySelector(".pg-settings-toggle"));
    const details = output.querySelector("details");
    if (details && wasOpen) details.open = true;
    updateSupport();
  }
  let warningKey = "", warningTimer;
  function updateSupport() {
    const group = panel();
    if (!group) return;
    const support = available() && !pendingInputs.size ? model.get("support") : {};
    const fields = support.fields || {};
    const summary = output.querySelector(".pg-answer, .pg-notice");
    const previous = summary?.querySelector(".pg-support-summary");
    const same = previous && previous.querySelector("p").textContent === support.summary &&
      [...previous.querySelectorAll("button")].map(button => button.dataset.editField).join() === Object.keys(fields).join();
    if (!same) {
      previous?.remove();
      insertSupport(summary, support, fields);
    }
    for (const input of group.querySelectorAll(".pg-measure input")) {
      const key = input.closest("[data-field]").dataset.field;
      const id = settingsId + "-support-" + key;
      const ids = (input.getAttribute("aria-describedby") || "").split(/\s+/).filter(v => v && v !== id);
      if (fields[key]) ids.push(id);
      if (ids.length) input.setAttribute("aria-describedby", ids.join(" "));
      else input.removeAttribute("aria-describedby");
    }
    descriptions.replaceChildren(...Object.entries(fields).map(([key, field]) => {
      const text = document.createElement("span");
      text.id = settingsId + "-support-" + key;
      text.textContent = field.text;
      return text;
    }));
  }
  function insertSupport(summary, support, fields) {
    if (support.summary && summary && connection === "ready") {
      const warning = document.createElement("div"), text = document.createElement("p");
      warning.className = "pg-support-summary";
      text.textContent = support.summary;
      warning.append(text);
      for (const [key, field] of Object.entries(fields)) {
        const edit = document.createElement("button");
        edit.type = "button";
        edit.dataset.editField = key;
        edit.textContent = "Chỉnh " + field.label.toLowerCase();
        warning.append(edit);
      }
      const reading = summary.querySelector(".pg-reading");
      summary.insertBefore(warning, reading);
    }
  }
  function speak(message) {
    if (status.textContent !== message) status.textContent = message;
  }
  function supportChanged() {
    updateSupport();
    if (connection !== "ready") return;
    const support = model.get("support");
    // Changes within the same range condition remain available at the field,
    // without repeating a warning for every digit the user types.
    const key = support.summary ? JSON.stringify([support.species, support.sample,
      Object.entries(support.fields).map(([name, field]) => [name, field.range])]) : "";
    if (key === warningKey) return;
    warningKey = key;
    clearTimeout(warningTimer);
    warningTimer = setTimeout(() => {
      const current = model.get("support");
      if (pendingInputs.size) return;
      const invalid = panel()?.querySelector('.pg-measure input[aria-invalid="true"]');
      speak(current.summary || (invalid ? "Kiểm tra ô số đo đang báo lỗi." :
        "Các số đo hợp lệ hiện không có cảnh báo ngoài phạm vi."));
    }, 500);
  }
  function announce() {
    if (connection !== "ready" || !output.querySelector(".pg-answer")) return;
    const announcement = model.get("announcement");
    if (!announcement.includes("khối lượng dự đoán")) return;
    clearTimeout(warningTimer);
    speak(announcement);
  }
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
    shownValue = undefined;
    if (connection === "ready") updateSupport();
    speak(message);
  }
  function savedInputs() {
    if (!standalone || !recoveryVersion) return null;
    try {
      const saved = JSON.parse(sessionStorage.getItem(storageKey));
      return saved?.version === recoveryVersion ? saved : null;
    } catch {
      return null;
    }
  }
  function saveInputs() {
    if (!standalone || !recoveryVersion || connection !== "ready") return;
    const inputs = model.get("applied_inputs");
    if (pendingInputs.size || !measurementKeys.every(key => Number.isFinite(inputs[key]))) return;
    try {
      sessionStorage.setItem(storageKey, JSON.stringify({version: recoveryVersion, inputs}));
    } catch {
      // Prediction remains available when storage is disabled.
    }
  }
  function lockInputs(lock) {
    const group = panel();
    if (lock) group?.setAttribute("data-kernel-pending", "");
    for (const part of group?.querySelectorAll(".pg-form, .pg-command, .pg-atlas, .pg-switch") || []) {
      part.inert = lock;
    }
  }
  function restart(message) {
    connection = "ended";
    request = null;
    clearTimeout(recoveryTimer);
    lockInputs(true);
    updateSupport();
    showNotice("Kết nối mô hình", message + (standalone ? "" : " Khởi động lại kernel và chạy lại các ô trong notebook."),
      standalone ? "Mở lại ứng dụng" : null, () => location.reload());
  }
  function requestInputs(reset, restore = null) {
    stopWaiting();
    clearTimeout(warningTimer);
    clearTimeout(recoveryTimer);
    queuedPrediction = false;
    connection = "reconciling";
    lockInputs(true);
    updateSupport();
    const message = restore ? "Đang khôi phục số đo đã xác nhận." :
      reset ? "Đang đặt lại số đo." : "Đang xác nhận số đo với kernel.";
    showNotice("Kết nối mô hình", message);
    request = crypto.getRandomValues(new Uint32Array(4)).join("-");
    model.send({reconcile:request, reset, restore});
    recoveryTimer = setTimeout(() => restart("Kernel chưa xác nhận số đo. Cần mở lại phiên."), 12000);
  }
  async function reconciled(message) {
    if (!request || message.reconciled !== request) return;
    await Promise.all([...selects.values()].map(control => control.state_change));
    if (message.reconciled !== request || connection !== "reconciling") return;
    clearTimeout(recoveryTimer);
    request = null;
    pendingInputs.clear();
    for (const select of panel()?.querySelectorAll("select[data-syncing]") || []) {
      selectEdits.delete(select);
      delete select.dataset.syncing;
    }
    for (const measurement of panel()?.querySelectorAll(".pg-measure") || []) {
      measurement.dispatchEvent(new CustomEvent("pg-reconciled-measurement", {detail:message.inputs[measurement.dataset.field]}));
    }
    lockInputs(false);
    if (message.reset || message.session_replaced) {
      connection = "ready";
      saveInputs();
      complete();
    } else {
      connection = "recovered";
      showNotice("Kết nối mô hình", "Đã xác nhận đầu vào với kernel. Biểu mẫu hiển thị các giá trị kernel đã nhận.",
        "Tính lại kết quả", () => panel()?.querySelector(".pg-predict")?.click());
    }
  }
  function updateConnection() {
    const ended = kernel.isDisposed || ["dead", "restarting", "autorestarting"].includes(kernel.status);
    if (connection === "ended") return;
    const interrupted = ended || kernel.connectionStatus !== "connected";
    if (interrupted) {
      const state = ended ? "ended" : "lost";
      if (connection === state) return;
      if (ended) {
        restart("Phiên mô hình đã dừng.");
        return;
      }
      connection = state;
      queuedPrediction = false;
      request = null;
      stopWaiting();
      clearTimeout(warningTimer);
      clearTimeout(recoveryTimer);
      updateSupport();
      lockInputs(true);
      showNotice("Kết nối mô hình", "Mất kết nối với kernel. Đang thử kết nối lại.",
        standalone ? "Mở lại ứng dụng" : null, () => location.reload());
    } else if (connection === "lost") {
      const restore = restoreOnConnect;
      restoreOnConnect = null;
      requestInputs(false, restore);
    }
  }
  function complete() {
    if (connection === "recovered") connection = "ready";
    if (connection !== "ready") return;
    panel()?.removeAttribute("data-kernel-pending");
    // A result and its completion arrive in one widget update. Render once even
    // when the completion listener runs before the value listener.
    show();
    announce();
    revealResult();
  }
  kernel?.connectionStatusChanged.connect(updateConnection);
  kernel?.statusChanged.connect(updateConnection);
  kernel?.disposed.connect(updateConnection);
  if (kernel && (kernel.isDisposed || kernel.connectionStatus !== "connected")) updateConnection();
  model.on("change:value", show);
  model.on("change:announcement", announce);
  model.on("change:support", supportChanged);
  model.on("msg:custom", reconciled);
  model.on("change:completed", complete);
  model.on("change:reset_count", closeDetails);
  show();
  announce();
  const saved = savedInputs();
  if (saved && kernel?.connectionStatus === "connected") requestInputs(false, saved);
  else if (saved && kernel) restoreOnConnect = saved;
  else saveInputs();
  return () => {
    abort.abort();
    model.off("change:value", show);
    model.off("change:announcement", announce);
    model.off("change:completed", complete);
    kernel?.connectionStatusChanged.disconnect(updateConnection);
    kernel?.statusChanged.disconnect(updateConnection);
    kernel?.disposed.disconnect(updateConnection);
    stopWaiting();
    clearTimeout(warningTimer);
    clearTimeout(recoveryTimer);
    model.off("change:support", supportChanged);
    model.off("msg:custom", reconciled);
    model.off("change:applied_inputs", acknowledgeInputs);
    model.off("change:reset_count", closeDetails);
  };
}
export default { render };
