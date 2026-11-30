import {number} from "./format.mjs";

const NS = "http://www.w3.org/2000/svg";

function element(tag, attributes = {}, text) {
  const node = document.createElementNS(NS, tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, String(value));
  if (text != null) node.textContent = text;
  return node;
}

function ticks(domain, wanted) {
  const step = (domain[1] - domain[0]) / wanted;
  const magnitude = 10 ** Math.floor(Math.log10(step));
  const spacing = [1, 2, 2.5, 5, 10].find(value => value >= step / magnitude) * magnitude;
  const values = [];
  for (let i = Math.ceil(domain[0] / spacing); i * spacing <= domain[1] + 1e-8; i++) {
    const value = i * spacing;
    values.push([value, number(value, Number.isInteger(value) ? 0 : 1)]);
  }
  return values;
}

function domain(layers, marks, axis) {
  let min = Infinity, max = -Infinity;
  const take = value => {
    min = Math.min(min, value);
    max = Math.max(max, value);
  };
  for (const {kind, data} of layers) {
    for (const datum of data) {
      take(datum[axis]);
      if (kind === "rect" || kind === "segments") take(datum[axis + 2]);
      if (kind === "band" && axis === 1) take(datum[2]);
    }
  }
  for (const mark of marks) take(axis ? mark.y : mark.x);
  const pad = Math.max((max - min) * .06, .1);
  return [min - pad, max + pad];
}

function path(points, x, y) {
  return points.map(([a, b], i) => `${i ? "L" : "M"}${x(a).toFixed(2)},${y(b).toFixed(2)}`).join("");
}

function marker(shape, x, y, radius, style) {
  if (shape === "square") {
    return element("rect", {x: x - radius, y: y - radius, width: 2 * radius, height: 2 * radius, ...style});
  }
  if (shape === "cross") {
    return element("path", {d: `M${x-radius},${y-radius}l${2*radius},${2*radius}m0,${-2*radius}l${-2*radius},${2*radius}`, ...style});
  }
  if (shape === "diamond") {
    return element("path", {d: `M${x},${y-radius}l${radius},${radius}l${-radius},${radius}l${-radius},${-radius}Z`, ...style});
  }
  if (shape === "triangle") {
    return element("path", {d: `M${x},${y-radius}l${radius},${2*radius}h${-2*radius}Z`, ...style});
  }
  if (shape === "star") {
    const points = Array.from({length: 10}, (_, i) => {
      const angle = i * Math.PI / 5 - Math.PI / 2, r = i % 2 ? radius * .44 : radius;
      return [x + r * Math.cos(angle), y + r * Math.sin(angle)];
    });
    return element("polygon", {points: points.map(point => point.join(",")).join(" "), ...style});
  }
  return element("circle", {cx: x, cy: y, r: radius, ...style});
}

function series(target, layer, x, y) {
  const {kind, data, color, fill = "none", dash, width = 1.5, shape, radius = 3} = layer;
  const style = {stroke: color || "none", fill, "stroke-width": width};
  if (dash) style["stroke-dasharray"] = dash;
  switch (kind) {
    case "line":
      target.append(element("path", {d: path(data, x, y), ...style}));
      break;
    case "band": {
      const top = data.map(([a, , high]) => [a, high]);
      const bottom = data.map(([a, low]) => [a, low]).reverse();
      target.append(element("path", {d: path([...top, ...bottom], x, y) + "Z", ...style}));
      break;
    }
    case "segments":
      for (const [a, b, c, d] of data) target.append(element("line", {x1: x(a), y1: y(b), x2: x(c), y2: y(d), ...style}));
      break;
    case "rect":
      for (const [a, b, c, d] of data) target.append(element("rect", {
        x: Math.min(x(a), x(c)), y: Math.min(y(b), y(d)),
        width: Math.abs(x(a) - x(c)), height: Math.abs(y(b) - y(d)), ...style,
      }));
      break;
    case "points":
      for (const [a, b] of data) target.append(marker(shape, x(a), y(b), radius, style));
      break;
    default:
      throw new Error(`Kiểu đường vẽ không hợp lệ: ${kind}`);
  }
}

export function drawPlot(graph, compact, description) {
  const width = compact ? 350 : 760;
  const height = graph.secondary ? (compact ? 404 : 364) : compact ? 340 : 314;
  const legend = graph.legend || [];
  const columns = compact ? 2 : 5;
  const legendHeight = 18 * Math.ceil(legend.length / columns);
  const left = compact ? 56 : 72, right = width - (compact ? 16 : 23);
  const top = 16 + legendHeight, bottom = height - 47;
  const yEnd = graph.secondary ? bottom - 90 : bottom;
  const xDomain = graph.xDomain || domain(graph.layers, graph.marks, 0);
  const x = value => left + (value - xDomain[0]) * (right - left) / (xDomain[1] - xDomain[0]);
  const node = element("svg", {
    viewBox: `0 0 ${width} ${height}`, width, height, role: "img", "aria-label": description,
    "data-chart-ready": "", class: "pg-plot-text",
  });
  const textStyle = {fill: "#3d5052", "font-size": compact ? 12 : 13};
  for (const [i, [label, color, shape]] of legend.entries()) {
    const lx = left + i % columns * (right - left) / columns;
    const ly = 12 + Math.floor(i / columns) * 18;
    node.append(shape ? marker(shape, lx + 6, ly - 2, 3.5, {stroke: color, fill: color}) :
      element("line", {x1: lx, x2: lx + 12, y1: ly - 2, y2: ly - 2, stroke: color, "stroke-width": 2}));
    node.append(element("text", {x: lx + 17, y: ly + 2, ...textStyle}, label));
  }

  function axes(plot, start, end, showX) {
    const yDomain = plot.yDomain || domain(plot.layers, plot.marks, 1);
    const y = value => end - (value - yDomain[0]) * (end - start) / (yDomain[1] - yDomain[0]);
    const yTicks = plot.yTicks || ticks(yDomain, showX ? 4 : 5);
    const xTicks = graph.xTicks || ticks(xDomain, compact ? 3 : 6);
    for (const [value, label] of yTicks) {
      const yy = y(value);
      node.append(element("line", {x1: left, x2: right, y1: yy, y2: yy, stroke: "#d8dad0"}));
      node.append(element("text", {x: left - 7, y: yy + 4, "text-anchor": "end", ...textStyle}, label));
    }
    const layerGroup = element("g");
    for (const layer of plot.layers) series(layerGroup, layer, x, y);
    node.append(layerGroup, element("line", {x1: left, x2: right, y1: end, y2: end, stroke: "#8a9690"}));
    if (plot.yLabel) {
      const mid = (start + end) / 2;
      node.append(element("text", {x: 14, y: mid, transform: `rotate(-90 14 ${mid})`, "text-anchor": "middle", ...textStyle}, plot.yLabel));
    }
    if (showX) {
      for (const [value, label] of xTicks) {
        node.append(element("text", {x: x(value), y: end + 18, "text-anchor": "middle", ...textStyle}, label));
      }
      node.append(element("text", {x: (left + right) / 2, y: end + 37, "text-anchor": "middle", ...textStyle}, graph.xLabel));
    }
    return plot.marks.map(mark => [x(mark.x) / width, y(mark.y) / height]);
  }

  const positions = axes(graph, top, yEnd, !graph.secondary);
  if (graph.secondary) positions.push(...axes(graph.secondary, yEnd + 19, bottom, true));
  return {node, positions};
}
