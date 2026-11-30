const names = {
  flipper_length_mm: "Chiều dài cánh bơi",
  bill_length_mm: "Chiều dài mỏ",
  bill_depth_mm: "Độ sâu mỏ",
};
const clamp = (value, low, high) => Math.max(low, Math.min(value, high));
const motion = () => !matchMedia("(prefers-reduced-motion: reduce)").matches;

function render({ model, el }) {
  const uid = crypto.getRandomValues(new Uint32Array(2)).join("-");
  el.classList.add("pg-atlas");
  el.innerHTML =
    '<figure><div class="pg-aperture">' +
    model.get("svg").replaceAll("__ID__", uid) +
    "</div>" +
    '<figcaption><div class="pg-taxonomy"><strong></strong><i></i><button type="button" class="pg-framing"></button></div>' +
    '<div class="pg-species-choices" role="group" aria-label="Chọn loài để quan sát"></div></figcaption>' +
    '<div class="pg-imprint"><span class="pg-source"><span class="pg-locality"></span> · <span class="pg-credit"></span></span><small class="pg-anatomy-note">Ảnh chỉ vị trí đo. Số mm lấy từ ô nhập.</small></div></figure>';
  const svg = el.querySelector("svg"),
    photo = svg.querySelector("image"),
    habitat = svg.querySelector(".pg-habitat");
  const framing = el.querySelector(".pg-framing"),
    choices = el.querySelector(".pg-species-choices");
  const spots = [...svg.querySelectorAll("[data-measure]")];
  const plates = model.get("plates"),
    abort = new AbortController();
  const panel = () => el.closest(".penguin-panel");
  const current = () => plates[model.get("species")];
  let active = "bill_length_mm",
    whole = false,
    position,
    animation,
    resize;

  for (const [species, plate] of Object.entries(plates)) {
    if (!model.get("available_species").includes(species)) continue;
    const button = document.createElement("button"),
      thumb = document.createElement("img"),
      title = document.createElement("span");
    button.type = "button";
    button.dataset.species = species;
    button.setAttribute("aria-label", "Quan sát " + plate.name);
    Object.assign(thumb, {width: 180, height: 125, loading: "lazy", decoding: "async"});
    thumb.src = model.get("portraits")[species];
    thumb.alt = "";
    title.textContent = plate.name;
    button.append(thumb, title);
    button.addEventListener(
      "click",
      () => {
        const select = panel()?.querySelector(".pg-pair select");
        if (!select || select.value === species) return;
        select.value = species;
        select.dispatchEvent(new Event("input", { bubbles: true }));
        select.dispatchEvent(new Event("change", { bubbles: true }));
      },
      { signal: abort.signal },
    );
    choices.append(button);
  }

  function view(plate, width, height) {
    const [iw, ih] = plate.size,
      [l, t, r, b] = plate.extent;
    const compact = width <= 720;
    const horizontal = whole ? (l + r) / 2 : plate.eye[0];
    const vertical = whole ? (t + b) / 2 : plate.eye[1];
    let scale = whole
      ? Math.min(width * (compact ? 0.63 : 0.53) / (r-l), height * 0.86 / (b-t))
      : Math.max(width / iw, height / ih,
          Math.min(width * (compact ? 0.29 : 0.19), height * (compact ? 0.39 : 0.37)) / plate.headWidth);
    // A portrait of the flipper includes both endpoints and the eye. The body
    // framing additionally includes the feet and the surrounding shore.
    const wingPortrait = !whole && active === "flipper_length_mm";
    const wingSpan = Math.max(...plate.wing.map(point => point[1])) - plate.eye[1];
    if (wingPortrait) scale = Math.min(scale, height * .70 / wingSpan);
    function origin(size, pixels, anchor, fraction) {
      const offset = size * fraction - anchor * scale;
      if (compact && pixels * scale < size) return (size - pixels * scale) / 2;
      return pixels * scale >= size ? clamp(offset, size - pixels * scale, 0) : offset;
    }
    return [scale, origin(width, iw, horizontal, compact ? 0.64 : 0.69),
            origin(height, ih, vertical, whole ? 0.50 : wingPortrait ? .17 : compact ? 0.40 : 0.24)];
  }

  function drawLens(plate, width, height) {
    const lens = svg.querySelector(".pg-optics");
    const visible = whole && active !== "flipper_length_mm";
    lens.style.display = visible ? "" : "none";
    if (!visible) return;
    const [root, tip] = plate.bill,
      [ex, ey] = plate.eye;
    const radius = Math.min(77, height * 0.15, width * 0.116),
      cx = width * 0.855,
      cy = height * 0.73;
    const scale = (1.52 * radius) / Math.hypot(tip[0] - ex, tip[1] - ey);
    const dx = cx - ((ex + tip[0]) / 2) * scale,
      dy = cy - ((ey + tip[1]) / 2) * scale;
    for (const circle of lens.querySelectorAll("circle")) {
      circle.setAttribute("cx", cx);
      circle.setAttribute("cy", cy);
      circle.setAttribute("r", radius);
    }
    const clip = svg.querySelector(".pg-lens-clip");
    clip.setAttribute("cx", cx);
    clip.setAttribute("cy", cy);
    clip.setAttribute("r", radius);
    lens
      .querySelector("use")
      .setAttribute("transform", `translate(${dx} ${dy}) scale(${scale})`);
    const [start, end] = active === "bill_length_mm" ? [root, tip] : plate.depth;
    lens
      .querySelector("path")
      .setAttribute(
        "d",
        `M${dx + start[0] * scale} ${dy + start[1] * scale} L${dx + end[0] * scale} ${dy + end[1] * scale}`,
      );
  }

  // Sample the local photograph once per species. A light sky takes dark ink,
  // while the same annotation over shaded feathers takes light ink.
  const samples = new Map();
  function prepareSample(name) {
    if (samples.has(name)) return;
    samples.set(name, null);
    const image = new Image();
    image.onload = () => {
      if (abort.signal.aborted) return;
      const canvas = document.createElement("canvas");
      canvas.width = 192;
      canvas.height = Math.max(1, Math.round(192 * image.naturalHeight / image.naturalWidth));
      const ctx = canvas.getContext("2d");
      ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
      samples.set(name, ctx.getImageData(0, 0, canvas.width, canvas.height));
      if (model.get("species") === name) frame();
    };
    image.src = model.get("art")[name];
  }
  function labelInk(plate, x, y) {
    const sample = samples.get(model.get("species"));
    if (!sample) return "light";
    const [scale, dx, dy] = position;
    const u = ((x - dx) / scale) / plate.size[0];
    const v = ((y - dy) / scale) / plate.size[1];
    if (u < 0 || v < 0 || u >= 1 || v >= 1) return "light";
    const pixel = 4 * (Math.floor(v*sample.height)*sample.width + Math.floor(u*sample.width));
    const [r, g, b] = sample.data.subarray(pixel, pixel+3);
    return .2126*r + .7152*g + .0722*b >= 130 ? "dark" : "light";
  }
  function draw(plate, width, height) {
    const [s, dx, dy] = position,
      project = ([x, y]) => [dx + x * s, dy + y * s];
    // At a wide aspect ratio a contained photograph can end under the readout.
    // Feather just that exposed edge, in source coordinates, away from the bird.
    const fadeLeft = width > 720 && dx > 1;
    const fadeRight = width > 720 && dx + plate.size[0] * s < width - 1;
    if (fadeLeft || fadeRight) {
      svg.querySelector(".pg-photo-edge-left").setAttribute("stop-color", fadeLeft ? "black" : "white");
      svg.querySelector(".pg-photo-edge-right").setAttribute("stop-color", fadeRight ? "black" : "white");
      habitat.setAttribute("mask", `url(#photo-matte-${uid})`);
    } else {
      habitat.removeAttribute("mask");
    }
    habitat.setAttribute("transform", `translate(${dx} ${dy}) scale(${s})`);
    const [root, tip] = plate.bill;
    const lines = [plate.wing, [root, tip], plate.depth];
    spots.forEach((mark, index) => {
      const selected = mark.dataset.measure === active;
      const [a, b] = lines[index].map(project);
      const cx = index === 1 ? b[0] : (a[0] + b[0]) / 2,
        cy = index === 1 ? b[1] : (a[1] + b[1]) / 2;
      const onPlate = cx > 0 && cx < width && cy > 0 && cy < height;
      mark.style.visibility = onPlate ? "visible" : "hidden";
      if (!onPlate) return;
      // Keep a reachable target beside the bill depth without moving either anatomical endpoint.
      const hx = clamp(cx - (index === 2 ? 12 : 0), 16, width - 16);
      let hy = clamp(cy - (index === 2 ? 13 : 0), 16, height - 16);
      const billTip = project(tip);
      if (index === 2 && Math.hypot(hx - billTip[0], hy - billTip[1]) < 32)
        hy = clamp(billTip[1] > 49 ? billTip[1] - 34 : billTip[1] + 34, 16, height - 16);
      const narrow = width < 720;
      const toRight = narrow || hx < width - 115;
      const reach = Math.min(width * 0.125, 99);
      const lx = clamp(toRight ? hx + reach : hx - reach - 80, 8, width - 86);
      let ly = narrow
        ? clamp(hy + (index === 0 ? -38 : 24), 26, height - 70)
        : clamp(hy + (index === 2 ? -49 : index === 0 ? 24 : -36), 12, height - 48);
      const landmarks = [project(plate.eye), project(root), billTip, a, b, [cx, cy]];
      const adjacent = landmarks.filter(([x]) => x >= lx - 4 && x <= lx + 83);
      if (adjacent.some(([, y]) => y >= ly - 4 && y <= ly + 40)) {
        const above = Math.min(...adjacent.map(([, y]) => y)) - 48;
        const below = Math.max(...adjacent.map(([, y]) => y)) + 12;
        ly = below + 40 <= height ? below : clamp(above, 4, height - 40);
      }
      const endX = toRight ? lx - 5 : lx + 80;
      if (selected) {
        const marker = mark.querySelector(".pg-marker");
        const ink = labelInk(plate, lx + 28, ly + 17);
        marker.dataset.ink = ink;
        marker.querySelector("ellipse").setAttribute("fill", "url(#"+(ink === "dark" ? "paper-" : "legend-")+uid+")");
      }
      mark.querySelector(".pg-dimension").setAttribute("d", `M${a} L${b}`);
      mark
        .querySelector(".pg-leader")
        .setAttribute(
          "d",
          selected
            ? `M${cx} ${cy} L${endX + (toRight ? -11 : 11)} ${ly + 13} H${endX}`
            : `M${cx} ${cy} L${hx} ${hy}`,
        );
      mark.querySelectorAll(".pg-end").forEach((circle, i) => {
        circle.setAttribute("cx", i ? b[0] : a[0]);
        circle.setAttribute("cy", i ? b[1] : a[1]);
      });
      const dot = mark.querySelector(".pg-beacon"),
        target = mark.querySelector(".pg-target");
      dot.setAttribute("cx", hx);
      dot.setAttribute("cy", hy);
      target.setAttribute("x", hx - 16);
      target.setAttribute("y", hy - 16);
      mark
        .querySelector(".pg-marker")
        .setAttribute("transform", `translate(${lx} ${ly})`);
    });
    drawLens(plate, width, height);
  }

  function frame(animate = false) {
    cancelAnimationFrame(animation);
    const plate = current(),
      w = svg.clientWidth,
      h = svg.clientHeight;
    if (!plate || !w || !h) return;
    const host = panel();
    if (host) host.dataset.measure = active;
    svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
    const to = view(plate, w, h),
      from = position;
    if (!from || !animate || !motion()) {
      position = to;
      draw(plate, w, h);
      return;
    }
    const start = performance.now();
    function tick(now) {
      const progress = clamp((now - start) / 350, 0, 1),
        k = 1 - Math.pow(1 - progress, 3);
      position = to.map((v, i) => from[i] + (v - from[i]) * k);
      draw(plate, w, h);
      if (progress < 1) animation = requestAnimationFrame(tick);
    }
    animation = requestAnimationFrame(tick);
  }
  function markValues() {
    const group = panel();
    for (const mark of spots) {
      const key = mark.dataset.measure,
        selected = key === active;
      // The editable field owns its preview even while a kernel update is in flight.
      // Before all widgets have mounted, the server snapshot supplies its initial value.
      const input = group?.querySelector(`[data-field="${key}"] input[inputmode]`);
      const value = !input ? model.get("values")[key]
        : input.getAttribute("aria-invalid") === "true" || !input.value.trim()
          ? null : Number(input.value.trim().replace(",", "."));
      const amount = mark.querySelector(".pg-annotation"),
        label = mark.querySelector(".pg-legend");
      amount.textContent =
        Number.isFinite(value) ? value.toLocaleString("vi-VN") + " mm" : "Kiểm tra ô";
      label.id = `label-${uid}-${key}`;
      amount.id = `value-${uid}-${key}`;
      mark.classList.toggle("pg-chosen", selected);
      mark.setAttribute("aria-labelledby", label.id + " " + amount.id);
      mark.setAttribute(
        "aria-description",
        names[key] + ". Giá trị từ ô nhập. Chọn để chỉnh.",
      );
    }
    if (group) group.dataset.measure = active;
  }
  function framingLabel() {
    el.dataset.frame = whole ? "body" : "encounter";
    framing.textContent = whole ? "Xem chân dung" : "Đo trên toàn thân";
    framing.setAttribute("aria-label", framing.textContent);
    framing.setAttribute("aria-pressed", String(whole));
  }
  function choose(key, open) {
    const changed = whole !== open || active !== key;
    if (!changed) return;
    const reframed = whole !== open;
    active = key;
    whole = open;
    framingLabel();
    markValues();
    frame(reframed);
  }
  framing.addEventListener("click", () => choose(active, !whole), {
    signal: abort.signal,
  });
  function species() {
    const plate = current();
    if (!plate) return;
    const name = model.get("species");
    el.dataset.species = name;
    prepareSample(name);
    for (const b of choices.children)
      b.setAttribute("aria-pressed", String(b.dataset.species === name));
    el.querySelector(".pg-taxonomy strong").textContent = plate.name;
    el.querySelector(".pg-taxonomy i").textContent = plate.latin;
    el.querySelector(".pg-locality").textContent = plate.place;
    const source = document.createElement("a"),
      license = document.createElement("a");
    source.href = plate.url;
    source.textContent = plate.credit;
    license.href = plate.licenseUrl;
    license.textContent = plate.license;
    for (const a of [source, license]) {
      a.target = "_blank";
      a.rel = "noopener noreferrer";
    }
    el.querySelector(".pg-credit").replaceChildren(
      "Ảnh ",
      source,
      " · ",
      license,
    );
    photo.setAttribute("width", plate.size[0]);
    photo.setAttribute("height", plate.size[1]);
    photo.setAttribute("href", model.get("art")[name]);
    framingLabel();
    markValues();
    frame();
  }
  function identify(event) {
    const group = panel();
    if (!group?.contains(event.target)) return;
    if (event.type === "pointerover" && group.querySelector(".pg-measure input:focus")) return;
    const field = event.target.closest("[data-field]"),
      mark = event.target.closest("[data-measure][role=button]");
    if (
      field &&
      (event.type === "focusin" || !event.target.closest(".pg-slider-row"))
    )
      choose(field.dataset.field, event.type === "focusin" ? true : whole);
    else if (mark && event.type === "focusin")
      choose(mark.dataset.measure, whole);
  }
  function edit(event) {
    const mark = event.target.closest("[data-measure][role=button]");
    if (!mark) return;
    if (event.type === "keydown") {
      if (!["Enter", " "].includes(event.key)) return;
      event.preventDefault();
      event.stopPropagation();
    }
    choose(mark.dataset.measure, true);
    panel()
      ?.querySelector(`[data-field="${active}"] input[inputmode]`)
      ?.focus({ preventScroll: el.clientWidth > 650 });
  }
  function preview(event) {
    if (panel()?.contains(event.target)) markValues();
  }
  const reset = () => {
    choose("bill_length_mm", false);
    markValues();
  };
  for (const name of ["focusin", "pointerover"])
    el.ownerDocument.addEventListener(name, identify, { signal: abort.signal });
  el.ownerDocument.addEventListener("pg-measurement", preview, { signal: abort.signal });
  for (const name of ["keydown", "click"])
    svg.addEventListener(name, edit, { signal: abort.signal });
  const observer = new ResizeObserver(() => {
    cancelAnimationFrame(resize);
    resize = requestAnimationFrame(() => frame());
  });
  observer.observe(svg);
  model.on("change:species", species);
  model.on("change:values", markValues);
  model.on("change:reset_count", reset);
  species();
  return () => {
    observer.disconnect();
    cancelAnimationFrame(resize);
    cancelAnimationFrame(animation);
    abort.abort();
    model.off("change:species", species);
    model.off("change:values", markValues);
    model.off("change:reset_count", reset);
  };
}
export default { render };
