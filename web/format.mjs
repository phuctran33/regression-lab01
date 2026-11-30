const formats = new Map();

export function number(value, digits = 1) {
  if (!formats.has(digits)) {
    formats.set(digits, new Intl.NumberFormat("vi-VN", {
      useGrouping: true, minimumFractionDigits: digits, maximumFractionDigits: digits,
    }));
  }
  return formats.get(digits).format(value);
}

export function escapeHTML(value) {
  const escapes = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"};
  return String(value).replace(/[&<>"']/g, match => escapes[match]);
}

export function table(headers, rows, summary = "Xem số liệu của biểu đồ", note = "") {
  const heading = headers.map(cell => `<th scope="col">${escapeHTML(cell)}</th>`).join("");
  const body = rows.map(row => `<tr>${row.map(cell => `<td>${escapeHTML(cell)}</td>`).join("")}</tr>`).join("");
  return `<details><summary>${escapeHTML(summary)}</summary>${note ? `<p>${escapeHTML(note)}</p>` : ""}
    <div class="pg-table-scroll" role="region" aria-label="Bảng số liệu · ${escapeHTML(headers[0])}" tabindex="0">
    <table><thead><tr>${heading}</tr></thead><tbody>${body}</tbody></table></div></details>`;
}

export function category(value) {
  return ({Adelie: "Adélie", female: "Cái", male: "Đực"})[value] || value || "Thiếu";
}
