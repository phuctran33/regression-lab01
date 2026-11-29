// Coordinates in each original illustration. A single projection registers every overlay with the photograph-like plate.
const plates = {
  Adelie: {name: "Adélie", latin: "Pygoscelis adeliae", size: [1922, 818], eye: [1337, 156],
    wing: [[1229, 312], [1166, 595]], bill: [[1407, 143], [1464, 165], [1407, 178]]},
  Chinstrap: {name: "Chinstrap", latin: "Pygoscelis antarcticus", size: [1921, 819], eye: [1340, 151],
    wing: [[1209, 288], [1097, 590]], bill: [[1405, 146], [1467, 165], [1405, 173]]},
  Gentoo: {name: "Gentoo", latin: "Pygoscelis papua", size: [1921, 819], eye: [1357, 124],
    wing: [[1265, 269], [1155, 578]], bill: [[1403, 124], [1492, 140], [1403, 147]]},
};
// Each encounter has its own landmarks; the shoulder marker leads to the complete wing on the wide plate.
const encounters = {
  Adelie: {size: [1942, 809], eye: [439, 304],
    bill: [[642, 297], [747, 420], [642, 379]], wing: [[192, 514], [192, 514]]},
  Chinstrap: {size: [1942, 809], eye: [446, 306],
    bill: [[633, 309], [715, 452], [633, 409]], wing: [[219, 535], [219, 535]]},
  Gentoo: {size: [1942, 809], eye: [478, 263],
    bill: [[683, 272], [802, 398], [683, 366]], wing: [[187, 537], [187, 537]]},
};
const names = {flipper_length_mm: "Chiều dài cánh bơi", bill_length_mm: "Chiều dài mỏ", bill_depth_mm: "Độ sâu mỏ"};
const motionAllowed = () => !matchMedia("(prefers-reduced-motion: reduce)").matches;

function render({model, el}) {
  const uid = crypto.getRandomValues(new Uint32Array(2)).join("-");
  el.classList.add("pg-atlas");
  el.innerHTML = '<figure>' + model.get("svg").replaceAll("__ID__", uid) +
    '<figcaption><span class="pg-location">Quần đảo Palmer</span><strong></strong><i></i></figcaption>' +
    '<button type="button" class="pg-framing"></button>' +
    '<div class="pg-species-choices" role="group" aria-label="Chọn loài để quan sát"></div>' +
    '<small class="pg-art-note">Minh họa loài · vị trí đo không theo tỷ lệ</small></figure>';
  const svg = el.querySelector("svg");
  const photo = svg.querySelector("image");
  const marks = [...svg.querySelectorAll("[data-measure]")];
  const choices = el.querySelector(".pg-species-choices");
  const abort = new AbortController();
  const panel = () => el.closest(".penguin-panel");
  const framing = el.querySelector(".pg-framing");
  let active = "bill_length_mm", fullBody = false, frame;
  const currentPlate = () => (fullBody ? plates : encounters)[model.get("species")];

  for (const [species, plate] of Object.entries(plates)) {
    if (!model.get("available_species").includes(species)) continue;
    const button = document.createElement("button"), thumb = document.createElement("img");
    button.type = "button";
    button.dataset.species = species;
    button.setAttribute("aria-label", "Quan sát " + plate.name);
    thumb.src = model.get("portraits")[species];
    thumb.alt = "";
    button.append(thumb, document.createTextNode(plate.name));
    button.addEventListener("click", () => {
      const select = panel()?.querySelector(".pg-pair select");
      if (!select || select.value === species) return;
      select.value = species;
      select.dispatchEvent(new Event("input", {bubbles: true}));
      select.dispatchEvent(new Event("change", {bubbles: true}));
    }, {signal: abort.signal});
    choices.append(button);
  }

  function drawLens(plate, width, height, compact) {
    const lens = svg.querySelector(".pg-optics");
    const visible = active !== "flipper_length_mm";
    lens.style.display = visible ? "" : "none";
    if (!visible) return;
    const [root, tip, base] = plate.bill;
    const radius = compact ? Math.min(35, width * .105) : Math.min(72, width * .06);
    const cx = width * (compact ? .17 : .906), cy = height * (compact ? .64 : .73);
    const scale = (2 * radius * .81) / (tip[0] - plate.eye[0]);
    const dx = cx - (plate.eye[0] + tip[0]) / 2 * scale, dy = cy - plate.eye[1] * scale;
    for (const circle of svg.querySelectorAll(".pg-lens-clip,.pg-lens-ring")) {
      circle.setAttribute("cx", cx);
      circle.setAttribute("cy", cy);
      circle.setAttribute("r", radius);
    }
    svg.querySelector(".pg-magnified").setAttribute("transform", `translate(${dx} ${dy}) scale(${scale})`);
    const end = active === "bill_length_mm" ? tip : base;
    svg.querySelector(".pg-lens-rule").setAttribute("d",
      `M${dx + root[0]*scale} ${dy + root[1]*scale} L${dx + end[0]*scale} ${dy + end[1]*scale}`);
  }

  function draw() {
    const plate = currentPlate(), width = svg.clientWidth, height = svg.clientHeight;
    if (!plate || !width || !height) return;
    const compact = width < 650, [iw, ih] = plate.size;
    const scale = Math.max(width / iw, height / ih);
    const anchor = compact ? .65 : .52;
    const dx = compact && !fullBody
      ? Math.max(width - iw * scale, Math.min(0, width * .25 - plate.eye[0] * scale))
      : (width - iw * scale) * anchor;
    const dy = (height - ih * scale) * .48;
    const project = ([x, y]) => [dx + x * scale, dy + y * scale];
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.querySelector(".pg-habitat").setAttribute("transform", `translate(${dx} ${dy}) scale(${scale})`);
    const [base, tip, lower] = plate.bill;
    const landmarks = [plate.wing, [base, tip], [base, lower]];
    const labels = compact ? [[9, height-51], [width*.36, height-51], [width*.70, height-51]]
      : fullBody ? [[width*.471, height*.61], [width*.822, height*.22], [width*.842, height*.405]]
      : [[width*.06, height*.78], [width*.355, height*.59], [width*.38, height*.42]];
    marks.forEach((mark, index) => {
      const [start, end] = landmarks[index].map(project);
      const [x, y] = labels[index];
      const mx = (start[0] + end[0])/2, my = (start[1] + end[1])/2;
      const labelWidth = compact ? Math.min(104, width * .29) : 100;
      mark.classList.toggle("pg-shoulder", !fullBody && index === 0);
      for (const path of mark.querySelectorAll(".pg-dimension,.pg-hit")) path.setAttribute("d", `M${start} L${end}`);
      for (const point of mark.querySelectorAll(".pg-beacon,.pg-probe")) {
        point.setAttribute("cx", mx);
        point.setAttribute("cy", my);
      }
      mark.querySelectorAll(".pg-end").forEach((circle, i) => {
        const [cx, cy] = i ? end : start;
        circle.setAttribute("cx", cx);
        circle.setAttribute("cy", cy);
      });
      mark.querySelector(".pg-marker").setAttribute("transform", `translate(${x} ${y})`);
      const anchor = compact ? x + labelWidth/2 : (x < mx ? x + labelWidth : x);
      const leader = compact ? `M${mx} ${my} L${anchor} ${y}` : `M${mx} ${my} L${(anchor + mx)/2} ${y+21} H${anchor}`;
      mark.querySelector(".pg-leader").setAttribute("d", leader);
      mark.querySelector("rect").setAttribute("width", labelWidth);
    });
    if (fullBody) drawLens(plate, width, height, compact);
    else svg.querySelector(".pg-optics").style.display = "none";
  }

  function annotate() {
    for (const mark of marks) {
      const key = mark.dataset.measure, value = model.get("values")[key];
      const text = value == null ? "Kiểm tra ô" : value.toLocaleString("vi-VN") + " mm";
      const label = mark.querySelector(".pg-legend"), amount = mark.querySelector(".pg-annotation");
      amount.textContent = text;
      label.id = `label-${uid}-${key}`;
      amount.id = `value-${uid}-${key}`;
      mark.classList.toggle("pg-chosen", key === active);
      mark.setAttribute("aria-labelledby", label.id + " " + amount.id);
      mark.setAttribute("aria-description", names[key] + ". Chọn để sửa số đo.");
    }
    draw();
  }

  function frameSpecimen(whole) {
    if (whole === fullBody) return;
    fullBody = whole;
    changeSpecies();
  }
  framing.addEventListener("click", () => frameSpecimen(!fullBody), {signal:abort.signal});

  function changeSpecies() {
    const species = model.get("species"), plate = currentPlate();
    if (!plate) return;
    for (const button of choices.children) button.setAttribute("aria-pressed", String(button.dataset.species === species));
    const nextFrame = fullBody ? "body" : "encounter";
    if (el.dataset.species && (el.dataset.species !== species || el.dataset.frame !== nextFrame) && motionAllowed()) {
      svg.querySelector(".pg-habitat").animate([{opacity:.7}, {opacity:1}], {duration:220});
    }
    el.dataset.species = species;
    el.dataset.frame = nextFrame;
    framing.textContent = fullBody ? "Xem chân dung" : "Đo trên toàn thân";
    framing.setAttribute("aria-label", framing.textContent);
    el.querySelector("strong").textContent = plates[species].name;
    el.querySelector("i").textContent = plates[species].latin;
    photo.setAttribute("href", model.get(fullBody ? "art" : "encounters")[species]);
    photo.setAttribute("width", plate.size[0]);
    photo.setAttribute("height", plate.size[1]);
    draw();
  }

  function identify(event) {
    if (!panel()?.contains(event.target)) return;
    const mark = event.target.closest("[data-measure],[data-field]");
    const key = mark?.dataset.measure || mark?.dataset.field;
    if (key && event.type === "focusin" && mark.dataset.field) frameSpecimen(true);
    if (key && key !== active) { active = key; annotate(); }
  }
  function edit(event) {
    const mark = event.target.closest("[data-measure]");
    if (!mark) return;
    if (event.type === "keydown") {
      if (!["Enter", " "].includes(event.key)) return;
      event.preventDefault();
      event.stopPropagation();
    }
    active = mark.dataset.measure;
    frameSpecimen(true);
    annotate();
    panel()?.querySelector(`[data-field="${active}"] input[inputmode]`)?.focus();
  }
  const reset = () => { active = "bill_length_mm"; frameSpecimen(false); annotate(); };
  for (const type of ["focusin", "pointerover", "pointerdown"]) el.ownerDocument.addEventListener(type, identify, {signal:abort.signal});
  for (const type of ["click", "keydown"]) svg.addEventListener(type, edit, {signal:abort.signal});
  const observer = new ResizeObserver(() => { cancelAnimationFrame(frame); frame = requestAnimationFrame(draw); });
  observer.observe(svg);
  model.on("change:species", changeSpecies);
  model.on("change:values", annotate);
  model.on("change:reset_count", reset);
  changeSpecies();
  annotate();
  return () => {
    observer.disconnect();
    cancelAnimationFrame(frame);
    abort.abort();
    model.off("change:species", changeSpecies);
    model.off("change:values", annotate);
    model.off("change:reset_count", reset);
  };
}
export default {render};
