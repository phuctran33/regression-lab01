const plates = {
  // Landmarks in each original plate: shoulder, flipper tip, exposed upper bill base,
  // bill tip and lower bill base. Both views use the same image and coordinates.
  Adelie: {name:"Adélie", latin:"Pygoscelis adeliae", size:[1086,1448], eyeX:833, wing:[[586,428],[325,1034]], bill:[[989,107],[1074,142],[989,157]]},
  Chinstrap: {name:"Chinstrap", latin:"Pygoscelis antarcticus", size:[1199,1312], eyeX:948, wing:[[614,397],[310,978]], bill:[[1065,85],[1186,124],[1065,145]]},
  Gentoo: {name:"Gentoo", latin:"Pygoscelis papua", size:[1024,1536], eyeX:719, wing:[[519,525],[313,1109]], bill:[[846,101],[992,135],[846,157]]}
};
const notes = {
  flipper_length_mm:"Chiều dài cánh bơi từ vai đến chóp cánh.",
  bill_length_mm:"Chiều dài mỏ từ chân phần sống mỏ lộ ra đến chóp.",
  bill_depth_mm:"Độ sâu mỏ theo chiều đứng tại gốc phần mỏ lộ ra."
};
function render({model, el}) {
  const id = crypto.getRandomValues(new Uint32Array(2)).join("-");
  el.classList.add("pg-atlas");
  el.innerHTML = '<figure><figcaption><span><strong></strong> <i></i></span><small>Minh họa loài · không theo tỷ lệ</small></figcaption>' +
    model.get("svg").replaceAll("__ID__", id) + '<p class="pg-anatomy-note"></p></figure>';
  const svg = el.querySelector("svg"), panel = () => el.closest(".penguin-panel");
  const abort = new AbortController();
  let active = "flipper_length_mm";
  function updatePreview() {
    const species = model.get("species"), preview = panel()?.querySelector(".pg-preview");
    if (!plates[species] || !preview || preview.dataset.species === species) return;
    preview.dataset.species = species;
    preview.querySelector("img").src = model.get("art")[species];
    preview.setAttribute("aria-label", "Xem các phép đo trên mẫu " + plates[species].name);
    preview.onclick = () => svg.querySelector(".pg-chosen")?.focus();
  }
  function geometry() {
    const species = model.get("species"), plate = plates[species];
    el.dataset.species = species;
    el.querySelector("strong").textContent = plate?.name || species;
    el.querySelector("i").textContent = plate?.latin || "";
    svg.style.visibility = plate ? "visible" : "hidden";
    if (!plate) return;
    const [w,h] = plate.size, scale = 284/h, left = 238-w*scale/2;
    const [base,tip] = plate.bill, zoom = 141/(tip[0]-plate.eyeX);
    const tx = 581-tip[0]*zoom, ty = 142-base[1]*zoom;
    const body = ([x,y]) => [left+x*scale, 6+y*scale];
    const lens = ([x,y]) => [tx+x*zoom, ty+y*zoom];
    const image = svg.querySelector("image");
    image.setAttribute("width",w); image.setAttribute("height",h);
    image.setAttribute("href", model.get("art")[species]);
    updatePreview();
    svg.querySelector(".pg-whole").setAttribute("transform",`translate(${left} 6) scale(${scale})`);
    svg.querySelector(".pg-magnified").setAttribute("transform",`translate(${tx} ${ty}) scale(${zoom})`);
    const head = body(tip);
    svg.querySelector(".pg-body-bill").setAttribute("d", `M${body(base)} L${head}`);
    svg.querySelector(".pg-lens-link").setAttribute("d",`M${head} L402 109`);
    const [shoulder,end] = plate.wing.map(body);
    const [top,point,bottom] = plate.bill.map(lens);
    function dimension(key, from, to, guide, hit) {
      const group = svg.querySelector('[data-measure="'+key+'"]');
      group.querySelector(".pg-rule").setAttribute("d",`M${from} L${to}`);
      group.querySelector(".pg-hit").setAttribute("d",hit);
      group.querySelector(".pg-guide").setAttribute("d",guide);
      group.querySelectorAll("circle").forEach((circle,i) => {
        const [x,y] = i ? to : from;
        circle.setAttribute("cx",x); circle.setAttribute("cy",y);
      });
    }
    const mid = [(shoulder[0]+end[0])/2,(shoulder[1]+end[1])/2];
    dimension("flipper_length_mm",shoulder,end,`M12 171 H114 L${mid}`,`M${shoulder} L${end}`);
    const a = [top[0],top[1]-26], b = [point[0],point[1]-26];
    dimension("bill_length_mm",a,b,`M${top} L${a} M${point} L${b} M508 53 V91 L${a}`,`M${top} L${point} M${a} L${b}`);
    const x = 595;
    dimension("bill_depth_mm",[x,top[1]],[x,bottom[1]],
      `M${top} H${x} M${bottom} H${x} M${x} ${(top[1]+bottom[1])/2} H608`,
      `M${top} L${bottom} M${x} ${top[1]} V${bottom[1]}`);
  }
  function annotate() {
    for (const mark of svg.querySelectorAll("[data-measure]")) {
      const key = mark.dataset.measure, value = model.get("values")[key];
      mark.classList.toggle("pg-chosen", key === active);
      mark.querySelector(".pg-annotation").textContent = value == null ? "Kiểm tra ô" : value.toLocaleString("vi-VN")+" mm";
      mark.setAttribute("aria-description", "Chọn để sửa số đo");
    }
    el.querySelector(".pg-anatomy-note").textContent = notes[active];
  }
  function identify(e) {
    if (!panel()?.contains(e.target)) return;
    const marker = e.target.closest("[data-measure],[data-field]");
    const key = marker?.dataset.measure || marker?.dataset.field;
    if (notes[key] && active !== key) { active = key; annotate(); }
  }
  function edit(e) {
    const mark = e.target.closest("[data-measure],[data-shortcut]");
    if (!mark) return;
    if (e.type === "keydown") {
      if (!["Enter"," "].includes(e.key)) return;
      e.preventDefault(); e.stopPropagation();
    }
    panel()?.querySelector('[data-field="'+(mark.dataset.measure || mark.dataset.shortcut)+'"] input[inputmode=decimal]')?.focus();
  }
  for (const type of ["focusin","pointerover","pointerdown"])
    el.ownerDocument.addEventListener(type,identify,{signal:abort.signal});
  el.addEventListener("click",edit,{signal:abort.signal}); el.addEventListener("keydown",edit,{signal:abort.signal});
  let resizeFrame;
  function sizePlate() {
    // The notebook can render the anatomy view before attaching its sibling header.
    updatePreview();
    const narrow = svg.clientWidth > 0 && svg.clientWidth < 480;
    if (narrow === svg.classList.contains("pg-compact")) return;
    svg.setAttribute("viewBox", narrow ? "0 0 350 482" : "0 0 710 302");
    svg.classList.toggle("pg-compact", narrow);
  }
  const resize = new ResizeObserver(() => {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(sizePlate);
  });
  resize.observe(svg);
  function reset() { active = "flipper_length_mm"; annotate(); }
  model.on("change:species",geometry); model.on("change:values",annotate); model.on("change:reset_count",reset);
  geometry(); annotate();
  return () => { resize.disconnect(); cancelAnimationFrame(resizeFrame); abort.abort(); model.off("change:species",geometry); model.off("change:values",annotate); model.off("change:reset_count",reset); };
}
export default {render};
