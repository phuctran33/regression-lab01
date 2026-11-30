// The two sets of normalized mark positions come from the rendered Matplotlib axes.
function render({ model, el, drawPlot }) {
  const frame = document.createElement("div");
  frame.className = "pg-inspector";
  frame.lang = "vi";
  frame.innerHTML = `
    <div class="pg-plot-stage">${drawPlot ? '<div class="pg-vector"></div>' : '<img alt="">'}<span class="pg-halo" aria-hidden="true"></span>
      <span class="pg-point-tag" aria-hidden="true" hidden></span></div>
    <div class="pg-inspect-tools"><div class="pg-picker-field"><label>Điểm dữ liệu</label><select></select></div>
      <button type="button" class="pg-pin" aria-pressed="false">Ghim điểm</button>
      <button type="button" class="pg-expand">Mở rộng biểu đồ</button></div>
    <div class="pg-tip"></div><details class="pg-point-detail"><summary>Phần dư, sai số và độ rộng</summary><p></p></details>
    <span class="pg-sr-only" role="status" aria-live="polite"></span>`;
  const dialog = document.createElement("dialog");
  dialog.className = "pg-chart-dialog";
  dialog.setAttribute("aria-label", "Biểu đồ mở rộng");
  const close = document.createElement("button");
  close.type = "button";
  close.textContent = "Đóng biểu đồ";
  const heading = document.createElement("h3");
  heading.id = "pg-focus-" + crypto.getRandomValues(new Uint32Array(4)).join("-");
  const header = document.createElement("header");
  header.className = "pg-dialog-head";
  header.append(heading, close);
  dialog.setAttribute("aria-describedby", heading.id);
  dialog.append(header);
  el.append(frame, dialog);
  const stage = frame.querySelector(".pg-plot-stage");
  const img = stage.querySelector("img");
  const vector = stage.querySelector(".pg-vector");
  const empty = {};
  let previousGraph, previousLayout, vectorPositions = [];
  const halo = stage.querySelector(".pg-halo");
  const tag = stage.querySelector(".pg-point-tag");
  const picker = frame.querySelector("select");
  picker.id = "pg-point-" + crypto.getRandomValues(new Uint32Array(4)).join("-");
  frame.querySelector("label").htmlFor = picker.id;
  const expand = frame.querySelector(".pg-expand");
  const tip = frame.querySelector(".pg-tip");
  const status = frame.querySelector("[role=status]");
  const pin = frame.querySelector(".pg-pin");
  // Keep a quantity and its unit together in narrow chart readouts.
  const joinUnits = text => text.replace(/(\d) (g|mm)\b/g, "$1\u00a0$2");
  let pinned = false;
  function setPinned(value) {
    pinned = value;
    pin.setAttribute("aria-pressed", String(value));
    pin.textContent = value ? "Bỏ ghim" : "Ghim điểm";
    tag.hidden = !value;
  }
  let payload, currentBytes, url, positions = [], index = 0, lastObservation, contact;
  let summary;
  const resultChanges = new MutationObserver(() => {
    if (model.get("prediction_revision")) update();
  });
  function locate(i, announce = false, reveal = false) {
    if (!positions.length || !payload.labels[i]) return;
    index = i;
    picker.value = String(i);
    const [x, y] = positions[i];
    halo.style.left = (100*x) + "%";
    halo.style.top = (100*y) + "%";
    const [title, detail] = payload.labels[i];
    if (reveal) tag.hidden = false;
    const observation = payload.observations?.[i];
    frame.classList.toggle("pg-observation", Boolean(observation));
    if (observation && observation !== lastObservation) {
      const heading = document.createElement("b");
      heading.textContent = observation.heading + " · " + observation.status;
      const values = document.createElement("dl");
      for (const [label, value] of observation.values) {
        const pair = document.createElement("div");
        const term = document.createElement("dt");
        const amount = document.createElement("dd");
        term.textContent = label;
        amount.textContent = value;
        pair.append(term, amount);
        values.append(pair);
      }
      tip.replaceChildren(heading, values);
      const short = document.createElement("small");
      short.textContent = observation.values.slice(0, 3).map(([k, v]) => k + " " + v).join(" · ")
        + " · Khoảng " + observation.values[3][1] + " – " + observation.values[4][1];
      tag.replaceChildren(heading.cloneNode(true), short);
    } else if (!observation) {
      tag.textContent = title;
      tip.textContent = joinUnits(detail);
    }
    lastObservation = observation;
    tag.style.left = (100*x) + "%";
    tag.style.top = (100*y) + "%";
    tag.dataset.side = x > .5 ? "left" : "right";
    tag.dataset.below = String(y < .15);
    const extra = frame.querySelector(".pg-point-detail");
    extra.hidden = !payload.extra?.[i];
    extra.querySelector("p").textContent = payload.extra?.[i] || "";
    if (announce) status.textContent = observation ? observation.heading + ". " + observation.status + ". " + observation.values.map(pair => pair.join(" ")).join(". ") : title + ". " + detail;
  }
  function update() {
    const panel = el.closest(".penguin-panel");
    if (panel) {
      panel.lang = "vi";
      panel.setAttribute("role", "region");
      panel.setAttribute("aria-label", "Dự đoán khối lượng chim cánh cụt");
      const current = panel.querySelector(".pg-summary");
      if (!drawPlot && current && current !== summary) {
        summary = current;
        resultChanges.disconnect();
        resultChanges.observe(summary, {childList:true, subtree:true});
      }
    }
    const revision = model.get("prediction_revision");
    const answer = summary?.querySelector(".pg-answer");
    const wide = model.get("value");
    const graph = drawPlot ? model.get("graph") : null;
    const description = model.get("description");
    const visible = drawPlot ? Boolean(graph) :
      wide.byteLength && (!revision || answer?.dataset.predictionRevision === String(revision));
    if (!visible && dialog.open) dialog.close();
    frame.hidden = !visible;
    const compact = stage.clientWidth < 440;
    const layout = compact ? "compact" : "wide";
    if (img) {
      img.hidden = !visible;
      img.alt = description;
      img.dataset.layout = layout;
    }
    const next = model.get("inspection") || empty;
    if (payload !== next) {
      payload = next;
      contact = null;
      lastObservation = undefined;
      setPinned(false);
      index = payload.selected || 0;
      const options = (payload.labels || []).map(([title], i) =>
        new Option((i+1) + ". " + title + (payload.outside?.includes(i) ? " · × Ngoài khoảng" : ""), i));
      picker.replaceChildren(...options);
      tag.hidden = true;
      tip.textContent = status.textContent = "";
    }
    if (drawPlot) {
      if (graph !== previousGraph || layout !== previousLayout) {
        previousGraph = graph;
        previousLayout = layout;
        const plot = graph && drawPlot(graph, compact, description);
        vector.replaceChildren(...(plot ? [plot.node] : []));
        vectorPositions = plot ? plot.positions : [];
      }
      positions = vectorPositions;
    } else {
      positions = payload[layout] || [];
      const bytes = compact && wide.byteLength ? model.get("compact") : wide;
      if (currentBytes !== bytes) {
        currentBytes = bytes;
        if (url) URL.revokeObjectURL(url);
        url = bytes.byteLength ? URL.createObjectURL(new Blob([bytes], {type:"image/png"})) : null;
        if (url) img.src = url;
        else img.removeAttribute("src");
      }
    }
    frame.querySelector(".pg-inspect-tools").hidden = !positions.length;
    halo.hidden = !positions.length;
    locate(index);
  }
  function point(event, commit) {
    const box = stage.getBoundingClientRect();
    const px = event.clientX-box.left, py = event.clientY-box.top;
    let best = -1, distance = commit ? 34 : 23;
    positions.forEach(([x,y], i) => {
      const d = Math.hypot(x*box.width-px, y*box.height-py);
      if (d < distance) { best = i; distance = d; }
    });
    if (best >= 0) {
      const same = best === index;
      locate(best, commit, true);
      if (commit) setPinned(!pinned || !same);
    } else if (!pinned) tag.hidden = true;
  }
  function withinTap(event) {
    return contact?.id === event.pointerId && Math.hypot(event.clientX-contact.x, event.clientY-contact.y) <= 8;
  }
  stage.addEventListener("pointerdown", event => {
    contact = event.isPrimary && event.button === 0
      ? {id:event.pointerId, x:event.clientX, y:event.clientY} : null;
  });
  stage.addEventListener("pointermove", event => {
    if (contact && !withinTap(event)) contact = null;
    if (event.pointerType !== "touch" && !event.buttons && !pinned) point(event, false);
  });
  stage.addEventListener("pointerup", event => {
    if (withinTap(event)) point(event, true);
    contact = null;
  });
  stage.addEventListener("pointercancel", () => { contact = null; });
  stage.addEventListener("pointerleave", () => {
    contact = null;
    if (!pinned) tag.hidden = true;
  });
  pin.addEventListener("click", () => setPinned(!pinned));
  picker.addEventListener("change", () => locate(+picker.value, true, true));
  frame.addEventListener("keydown", e => {
    if (e.key === "Escape") setPinned(false);
    else e.stopPropagation();
  });
  expand.addEventListener("click", () => {
    heading.textContent = el.closest(".pg-view")?.querySelector("h3")?.textContent || model.get("description");
    dialog.showModal();
    close.focus();
    dialog.append(frame);
    expand.hidden = true;
    update();
  });
  close.addEventListener("click", () => dialog.close());
  dialog.addEventListener("close", () => {
    el.insertBefore(frame, dialog);
    expand.hidden = false;
    update();
    if (!frame.hidden) expand.focus();
  });
  let resizeFrame;
  const ro = new ResizeObserver(() => {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(update);
  });
  function reset() {
    if (dialog.open) dialog.close();
    setPinned(false);
    frame.querySelector(".pg-point-detail").open = false;
    locate(payload?.selected || 0);
  }
  ro.observe(stage);
  model.on("change", update);
  model.on("change:reset_count", reset);
  update();
  return () => {
    ro.disconnect();
    resultChanges.disconnect();
    cancelAnimationFrame(resizeFrame);
    model.off("change", update);
    model.off("change:reset_count", reset);
    if (url) URL.revokeObjectURL(url);
  };
}
export default { render };
