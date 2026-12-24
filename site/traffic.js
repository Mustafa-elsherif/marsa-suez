/** Ships a day through the canal: read from the pictures, and as the canal reports them. */

const NS = "http://www.w3.org/2000/svg";
const make = (name, attributes, text) => {
  const node = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attributes)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
};
const when = (day) => {
  const start = Date.UTC(Number(day.slice(0, 4)), 0, 1);
  const end = Date.UTC(Number(day.slice(0, 4)) + 1, 0, 1);
  return Number(day.slice(0, 4)) + (Date.parse(`${day}T00:00:00Z`) - start) / (end - start);
};

export function drawTraffic(place, data, texts, written) {
  const width = Math.max(320, place.clientWidth);
  const small = width < 640;
  const height = small ? 330 : 440;
  const edge = { left: 34, right: 8, top: 12, bottom: 30 };
  const first = 2017;
  const last = Number(data.days.at(-1)[0].slice(0, 4)) + 1;
  const most = 110;
  const x = (t) => edge.left + ((t - first) / (last - first)) * (width - edge.left - edge.right);
  const y = (v) => height - edge.bottom - (Math.min(v, most) / most) * (height - edge.top - edge.bottom);
  const svg = make("svg", { viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": texts.traffic_alt });
  for (let v = 0; v <= 100; v += 25) {
    svg.append(make("line", { class: "grid", x1: edge.left, x2: width - edge.right, y1: y(v), y2: y(v) }));
    svg.append(make("text", { class: "quiet", x: edge.left - 7, y: y(v) + 5, "text-anchor": "end" }, v));
  }
  for (let year = first; year < last; year++) {
    const name = small ? `’${String(year).slice(2)}` : year;
    svg.append(make("text", { class: "quiet", x: x(year + 0.5), y: height - 8, "text-anchor": "middle" }, name));
  }
  for (const [year, , low, high] of data.years) {
    svg.append(
      make("rect", { class: "band", x: x(year) + 2, width: x(year + 1) - x(year) - 4, y: y(high), height: y(low) - y(high) }),
    );
  }
  const dots = make("g", {});
  for (const [day, value, ships] of data.days) {
    const dot = make("circle", { class: "dot", cx: x(when(day)), cy: y(value), r: small ? 2.1 : 3 });
    dot.append(make("title", {}, `${written(day)}: ${ships}`));
    dots.append(dot);
  }
  svg.append(dots);
  for (const [year, mean] of data.years) {
    svg.append(make("line", { class: "mean", x1: x(year) + 2, x2: x(year + 1) - 2, y1: y(mean), y2: y(mean) }));
  }
  for (const [period, value] of data.official) {
    const year = Number(period.slice(0, 4));
    if (period.length === 4) {
      svg.append(make("line", { class: "official", x1: x(year) + 2, x2: x(year + 1) - 2, y1: y(value), y2: y(value) }));
    } else {
      const month = Number(period.slice(5)) - 0.5;
      const point = make("circle", { class: "month", cx: x(year + month / 12), cy: y(value), r: small ? 3.5 : 5 });
      point.append(make("title", {}, `${period}: ${value}`));
      svg.append(point);
    }
  }
  place.replaceChildren(svg);
}

export function fillTable(table, data, texts) {
  const official = new Map(data.official.map(([period, value]) => [period, value]));
  const head = document.createElement("thead");
  const row = head.insertRow();
  for (const name of texts.table) {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = name;
    row.append(cell);
  }
  const body = document.createElement("tbody");
  for (const [year, mean, low, high, days] of data.years) {
    const line = body.insertRow();
    const cells = [year, days, mean, `${low} – ${high}`, official.get(String(year)) ?? "–"];
    cells.forEach((value, k) => {
      const cell = document.createElement(k ? "td" : "th");
      if (!k) cell.scope = "row";
      const text = document.createElement("bdi");
      text.textContent = value;
      cell.append(text);
      line.append(cell);
    });
  }
  table.replaceChildren(head, body);
}
