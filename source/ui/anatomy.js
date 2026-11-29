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
    '<figcaption><div class="pg-taxonomy"><strong></strong><i></i></div>' +
    '<div class="pg-species-choices" role="group" aria-label="Chọn loài để quan sát"></div></figcaption>' +
    '<div class="pg-imprint"><button type="button" class="pg-framing"></button><span class="pg-source"><span class="pg-locality"></span> · <span class="pg-credit"></span></span></div></figure>';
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
    resize,
    liveValue;

  for (const [species, plate] of Object.entries(plates)) {
    if (!model.get("available_species").includes(species)) continue;
    const button = document.createElement("button"),
      thumb = document.createElement("img"),
      title = document.createElement("span");
    button.type = "button";
    button.dataset.species = species;
    button.setAttribute("aria-label", "Quan sát " + plate.name);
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
    const scale = whole
      ? Math.min((width * 0.9) / (r - l), (height * 0.88) / (b - t))
      : Math.max(
          width / iw,
          height / ih,
          Math.min(width * 0.29, height * 0.48) / plate.headWidth,
        );
    const x = whole ? (l + r) / 2 : plate.eye[0],
      y = whole ? (t + b) / 2 : plate.eye[1];
    function origin(size, image, anchor, fraction) {
      if (image * scale < size) return (size - image * scale) / 2;
      return clamp(size * fraction - anchor * scale, size - image * scale, 0);
    }
    return [
      scale,
      origin(width, iw, x, whole ? 0.49 : 0.39),
      origin(height, ih, y, whole ? 0.5 : 0.35),
    ];
  }

  function drawLens(plate, width, height) {
    const lens = svg.querySelector(".pg-optics");
    const visible = whole && active !== "flipper_length_mm";
    lens.style.display = visible ? "" : "none";
    if (!visible) return;
    const [root, tip, base] = plate.bill,
      [ex, ey] = plate.eye;
    const radius = Math.min(67, height * 0.143, width * 0.11),
      cx = width * 0.824,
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
    const end = active === "bill_length_mm" ? tip : base;
    lens
      .querySelector("path")
      .setAttribute(
        "d",
        `M${dx + root[0] * scale} ${dy + root[1] * scale} L${dx + end[0] * scale} ${dy + end[1] * scale}`,
      );
  }

  function draw(plate, width, height) {
    const [s, dx, dy] = position,
      project = ([x, y]) => [dx + x * s, dy + y * s];
    habitat.setAttribute("transform", `translate(${dx} ${dy}) scale(${s})`);
    const [root, tip, lower] = plate.bill;
    const lines = [plate.wing, [root, tip], [root, lower]];
    spots.forEach((mark, index) => {
      const selected = mark.dataset.measure === active;
      const [a, b] = lines[index].map(project);
      const cx = index === 1 ? b[0] : (a[0] + b[0]) / 2,
        cy = index === 1 ? b[1] : (a[1] + b[1]) / 2;
      let hx = cx,
        hy = cy;
      if (index === 2) {
        hx -= 12;
        hy -= 13;
      }
      const onPlate =
        hx >= 16 && hx <= width - 16 && hy >= 16 && hy <= height - 16;
      mark.style.visibility = onPlate ? "visible" : "hidden";
      if (!onPlate) return;
      if (
        index === 2 &&
        Math.hypot(hx - project(tip)[0], hy - project(tip)[1]) < 32
      )
        hy -= 16;
      const right = hx < width * 0.63,
        gap = Math.min(width * 0.16, 105);
      const lx = clamp(right ? hx + gap : hx - gap - 84, 9, width - 91);
      const ly = clamp(
        hy + (index === 2 ? -57 : index === 0 ? 25 : -36),
        8,
        height - 43,
      );
      const endX = right ? lx - 5 : lx + 80;
      mark.querySelector(".pg-dimension").setAttribute("d", `M${a} L${b}`);
      mark
        .querySelector(".pg-leader")
        .setAttribute(
          "d",
          selected
            ? `M${cx} ${cy} L${endX + (right ? -12 : 12)} ${ly + 13} H${endX}`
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
    for (const mark of spots) {
      const key = mark.dataset.measure,
        selected = key === active;
      const value =
        selected && liveValue !== undefined
          ? liveValue
          : model.get("values")[key];
      const amount = mark.querySelector(".pg-annotation"),
        label = mark.querySelector(".pg-legend");
      amount.textContent =
        value == null ? "Kiểm tra ô" : value.toLocaleString("vi-VN") + " mm";
      label.id = `label-${uid}-${key}`;
      amount.id = `value-${uid}-${key}`;
      mark.classList.toggle("pg-chosen", selected);
      mark.setAttribute("aria-labelledby", label.id + " " + amount.id);
      mark.setAttribute(
        "aria-description",
        names[key] + ". Giá trị từ ô nhập. Chọn để chỉnh.",
      );
    }
    const group = panel();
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
    liveValue = undefined;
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
    if (!panel()?.contains(event.target)) return;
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
    const field = event.target.closest("[data-field]");
    if (!field || !panel()?.contains(field)) return;
    const raw = event.target.value.trim().replace(",", ".");
    liveValue =
      !raw ||
      !Number.isFinite(Number(raw)) ||
      event.target.getAttribute("aria-invalid") === "true"
        ? null
        : Number(raw);
    markValues();
  }
  function sync() {
    liveValue = undefined;
    markValues();
  }
  const reset = () => {
    liveValue = undefined;
    choose("bill_length_mm", false);
    markValues();
  };
  for (const name of ["focusin", "pointerover"])
    el.ownerDocument.addEventListener(name, identify, { signal: abort.signal });
  el.ownerDocument.addEventListener("input", preview, { signal: abort.signal });
  for (const name of ["keydown", "click"])
    svg.addEventListener(name, edit, { signal: abort.signal });
  const observer = new ResizeObserver(() => {
    cancelAnimationFrame(resize);
    resize = requestAnimationFrame(() => frame());
  });
  observer.observe(svg);
  model.on("change:species", species);
  model.on("change:values", sync);
  model.on("change:reset_count", reset);
  species();
  return () => {
    observer.disconnect();
    cancelAnimationFrame(resize);
    cancelAnimationFrame(animation);
    abort.abort();
    model.off("change:species", species);
    model.off("change:values", sync);
    model.off("change:reset_count", reset);
  };
}
export default { render };
