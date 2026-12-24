/** The nautical chart: shore, ships at their true places and headings, and a graduated frame. */

const COLOURS = {
  deep: "#fff",
  shoal: "#cbe5f1",
  land: "#f6e5ae",
  line: "#7f7a66",
  ink: "#17191c",
  soft: "#4b5056",
  note: "#a5246f",
};
// Hulls are drawn larger than the chart's scale, or most would be thinner than a pixel.
export const ENLARGED = 3;

export function nearest(days, day) {
  const wanted = Date.parse(day);
  let best = 0;
  for (let k = 1; k < days.length; k++) {
    if (Math.abs(Date.parse(days[k]) - wanted) < Math.abs(Date.parse(days[best]) - wanted)) best = k;
  }
  return best;
}

function prepare(canvas, width, height) {
  const sharp = Math.min(3, devicePixelRatio || 1);
  canvas.width = Math.round(width * sharp);
  canvas.height = Math.round(height * sharp);
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  const pen = canvas.getContext("2d");
  pen.setTransform(sharp, 0, 0, sharp, 0, 0);
  pen.clearRect(0, 0, width, height);
  return pen;
}

const face = (size, lean = false) => {
  const family = getComputedStyle(document.body).fontFamily;
  return `${lean ? "oblique 12deg " : ""}${size}px ${family}`;
};

/** A hull seen from above: a bar with a point. Which end is the bow cannot be known. */
function hull(pen, x, y, length, heading) {
  const half = length / 2;
  const beam = Math.max(1.1, length / 13);
  pen.save();
  pen.translate(x, y);
  pen.rotate((heading * Math.PI) / 180);
  pen.beginPath();
  pen.moveTo(0, -half);
  pen.lineTo(beam, -half * 0.72);
  pen.lineTo(beam, half * 0.92);
  pen.lineTo(beam * 0.6, half);
  pen.lineTo(-beam * 0.6, half);
  pen.lineTo(-beam, half * 0.92);
  pen.lineTo(-beam, -half * 0.72);
  pen.closePath();
  pen.fill();
  pen.restore();
}

/** Minutes of latitude and longitude in alternating black and white, as on every sea chart. */
function frame(pen, width, height, edge, [west, south, east, north]) {
  const inner = { x: edge, y: edge, w: width - 2 * edge, h: height - 2 * edge };
  const bar = 6;
  pen.lineWidth = 1;
  pen.strokeStyle = COLOURS.ink;
  pen.fillStyle = COLOURS.ink;
  const x = (l) => inner.x + ((l - west) / (east - west)) * inner.w;
  const y = (l) => inner.y + ((north - l) / (north - south)) * inner.h;
  const ticks = (from, to, draw) => {
    for (let m = Math.floor(from * 60); m < Math.ceil(to * 60); m++) {
      draw(Math.max(from, m / 60), Math.min(to, (m + 1) / 60), m);
    }
  };
  ticks(west, east, (a, b, m) => {
    if (m % 2 === 0) {
      pen.fillRect(x(a), inner.y - bar, x(b) - x(a), bar);
      pen.fillRect(x(a), inner.y + inner.h, x(b) - x(a), bar);
    }
  });
  ticks(south, north, (a, b, m) => {
    if (m % 2 === 0) {
      pen.fillRect(inner.x - bar, y(b), bar, y(a) - y(b));
      pen.fillRect(inner.x + inner.w, y(b), bar, y(a) - y(b));
    }
  });
  pen.strokeRect(inner.x - 0.5, inner.y - 0.5, inner.w + 1, inner.h + 1);
  pen.strokeRect(inner.x - bar - 0.5, inner.y - bar - 0.5, inner.w + 2 * bar + 1, inner.h + 2 * bar + 1);
  pen.font = face(12);
  pen.textAlign = "center";
  pen.textBaseline = "alphabetic";
  const name = (l) => `${Math.floor(l / 60)}°${String(Math.round(l % 60)).padStart(2, "0")}′`;
  for (let m = Math.ceil((west * 60) / 5) * 5; m / 60 < east; m += 5) {
    if (x(m / 60) > edge + 14 && x(m / 60) < width - edge - 14) {
      pen.fillText(name(m), x(m / 60), inner.y - bar - 5);
    }
  }
  pen.textBaseline = "middle";
  for (let m = Math.ceil((south * 60) / 5) * 5; m / 60 < north; m += 5) {
    const place = y(m / 60);
    if (place < edge + 16 || place > height - edge - 16) continue;
    pen.save();
    pen.translate(inner.x - bar - 9, place);
    pen.rotate(-Math.PI / 2);
    pen.fillText(name(m), 0, 0);
    pen.restore();
  }
}

const shores = new Map();

export function drawSheet(canvas, data, state, texts) {
  const [cols, rows] = data.size;
  const edge = 26;
  const column = canvas.parentElement.parentElement.clientWidth;
  const narrow = matchMedia("(max-width: 860px)").matches;
  const room = narrow ? column : Math.min(column * 0.56, cols > rows * 0.9 ? 660 : 500);
  const scale = Math.min((room - 2 * edge) / cols, (Math.max(560, Math.min(innerHeight * 0.95, 860)) - 2 * edge) / rows);
  const width = Math.round(cols * scale + 2 * edge);
  const height = Math.round(rows * scale + 2 * edge);
  const pen = prepare(canvas, width, height);
  const place = (x, y) => [edge + x * scale, edge + y * scale];
  canvas.place = place;

  if (!shores.has(state.area)) shores.set(state.area, new Path2D(data.coast));
  const water = shores.get(state.area);
  pen.save();
  pen.beginPath();
  pen.rect(edge, edge, cols * scale, rows * scale);
  pen.clip();
  pen.fillStyle = COLOURS.land;
  pen.fillRect(edge, edge, cols * scale, rows * scale);
  pen.translate(edge, edge);
  pen.scale(scale, scale);
  pen.fillStyle = COLOURS.deep;
  pen.fill(water, "evenodd");
  pen.save();
  pen.clip(water, "evenodd");
  pen.strokeStyle = COLOURS.shoal;
  pen.lineWidth = 2 * Math.max(data.shore, 2.5 / scale);
  pen.stroke(water);
  pen.restore();
  pen.strokeStyle = COLOURS.ink;
  pen.lineWidth = 1 / scale;
  pen.stroke(water);
  pen.restore();

  // Waters lean, land stands upright.
  for (const { x, y, text, water: wet, size = 15, align = "center" } of texts.places[state.area]) {
    const [px, py] = place(x, y);
    pen.font = face(size * (narrow ? 0.86 : 1), wet);
    pen.fillStyle = wet ? COLOURS.soft : COLOURS.ink;
    pen.textAlign = align;
    pen.textBaseline = "middle";
    text.split("\n").forEach((line, k) => pen.fillText(line, px, py + k * size * 1.15));
  }

  pen.save();
  pen.beginPath();
  pen.rect(edge, edge, cols * scale, rows * scale);
  pen.clip();
  const enlarged = (ENLARGED * scale) / 10;
  if (state.all) {
    pen.lineWidth = 1;
    for (const wantGiant of [false, true]) {
      pen.strokeStyle = wantGiant ? "rgb(165 36 111 / 0.5)" : "rgb(23 25 28 / 0.17)";
      pen.beginPath();
      for (const ships of data.ships) {
        for (let k = 0; k < ships.length; k += 4) {
          if (ships[k + 2] >= 290 !== wantGiant) continue;
          const [px, py] = place(ships[k], ships[k + 1]);
          const half = Math.max(1.6, (ships[k + 2] * enlarged) / 3);
          const turn = (ships[k + 3] * Math.PI) / 180;
          pen.moveTo(px - half * Math.sin(turn), py + half * Math.cos(turn));
          pen.lineTo(px + half * Math.sin(turn), py - half * Math.cos(turn));
        }
      }
      pen.stroke();
    }
  } else {
    const ships = data.ships[state.index];
    for (let k = 0; k < ships.length; k += 4) {
      const [px, py] = place(ships[k], ships[k + 1]);
      pen.fillStyle = ships[k + 2] >= 290 ? COLOURS.note : COLOURS.ink;
      hull(pen, px, py, Math.max(5.5, ships[k + 2] * enlarged), ships[k + 3]);
    }
  }
  pen.restore();
  frame(pen, width, height, edge, data.degrees);
}

/** Every usable day as a thin column, as high as its ships are many. */
export function drawStrip(canvas, data, state, texts) {
  const box = canvas.parentElement.getBoundingClientRect();
  const height = 152;
  const width = box.width;
  const pen = prepare(canvas, width, height);
  const counts = data.ships.map((s) => s.length / 4);
  const most = Math.max(...counts);
  const floor = height - 24;
  const n = counts.length;
  const x = (k) => 8 + (k / (n - 1)) * (width - 16);
  const y = (c) => floor - (c / most) * (floor - 20);
  const step = (width - 16) / (n - 1);
  pen.font = face(13);
  pen.textBaseline = "alphabetic";
  let label = -99;
  data.days.forEach((day, k) => {
    const first = k === 0 || day.slice(0, 4) !== data.days[k - 1].slice(0, 4);
    if (!first) return;
    pen.fillStyle = COLOURS.line;
    pen.fillRect(Math.round(x(k) - step / 2), 6, 1, height - 6);
    if (x(k) - label > 38) {
      pen.fillStyle = COLOURS.soft;
      pen.textAlign = "left";
      pen.fillText(day.slice(0, 4), x(k) - step / 2 + 4, height - 7);
      label = x(k);
    }
  });
  pen.fillStyle = COLOURS.line;
  pen.fillRect(0, floor, width, 1);
  const wide = Math.max(1, step * 0.62);
  counts.forEach((c, k) => {
    pen.fillStyle = !state.all && k === state.index ? COLOURS.note : COLOURS.ink;
    pen.fillRect(x(k) - wide / 2, y(c), wide, floor - y(c));
  });
  if (!state.all) {
    const here = x(state.index);
    pen.fillStyle = COLOURS.note;
    pen.fillRect(here - 1, 6, 2, floor - 6);
    pen.beginPath();
    pen.moveTo(here, floor - 1);
    pen.lineTo(here + 8, floor + 9);
    pen.lineTo(here - 8, floor + 9);
    pen.fill();
    pen.font = face(15);
    const text = String(counts[state.index]);
    const flip = here > width - 46;
    pen.textAlign = flip ? "right" : "left";
    pen.fillText(text, here + (flip ? -7 : 7), 18);
  }
}
