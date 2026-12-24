import { drawSheet, drawStrip, nearest } from "./chart.js";
import { drawTraffic, fillTable } from "./traffic.js";

const root = document.body.dataset.root;
const texts = JSON.parse(document.getElementById("texts").textContent);
const language = document.documentElement.lang;
const $ = (id) => document.getElementById(id);
const load = (name) =>
  fetch(`${root}data/${name}.json`).then((r) => {
    if (!r.ok) throw new Error(`${name}: ${r.status}`);
    return r.json();
  });

const calendar = new Intl.DateTimeFormat(language === "ar" ? "ar-EG-u-nu-latn" : "en-GB", {
  day: "numeric",
  month: "long",
  year: "numeric",
  timeZone: "UTC",
});
const written = (day) => calendar.format(new Date(`${day}T00:00:00Z`));
const say = (text, values) => text.replace(/\{(\w+)\}/g, (_, k) => values[k]);

/** Arabic counts one, two, a few and many with different words; English has two forms. */
const plural = new Intl.PluralRules(language);
const some = (n, forms) => say(forms[plural.select(n)] ?? forms.other, { n });

// Two photographs, ten days apart.
const wipe = $("wipe");
const at = $("wipe-at");
const slide = () => wipe.style.setProperty("--at", `${at.value}%`);
at.addEventListener("input", slide);
slide();

function markShips(data) {
  const tall = matchMedia("(max-width: 860px)");
  // The photographs start south of the counted water's north edge.
  const south = (data.box[3] - 3311250) / 10;
  const views = [["2021-03-29", ".found.a"], ["2021-03-19", ".found.b"]].map(([day, name]) => {
    const svg = wipe.querySelector(name);
    const ships = data.ships[data.days.indexOf(day)];
    for (let k = 0; k < ships.length; k += 4) {
      const ring = document.createElementNS(svg.namespaceURI, "circle");
      ring.setAttribute("cx", ships[k]);
      ring.setAttribute("cy", ships[k + 1] - south);
      ring.setAttribute("r", 12 + ships[k + 2] / 16);
      svg.append(ring);
    }
    return svg;
  });
  const frame = () => {
    for (const svg of views) svg.setAttribute("viewBox", tall.matches ? "0 0 1900 2025" : "0 0 3600 2025");
  };
  frame();
  tall.addEventListener("change", frame);
  $("mark").addEventListener("click", (event) => {
    const on = event.currentTarget.getAttribute("aria-pressed") !== "true";
    event.currentTarget.setAttribute("aria-pressed", String(on));
    for (const svg of views) svg.toggleAttribute("hidden", !on);
  });
}

// The chart, one day at a time.
const state = { area: "anchorage", index: 0, all: false, data: {} };

function show() {
  const data = state.data[state.area];
  const ships = data.ships[state.index];
  const day = data.days[state.index];
  const giants = ships.filter((v, k) => k % 4 === 2 && v >= 290).length;
  const slider = $("day");
  slider.value = state.index;
  slider.setAttribute("aria-valuetext", written(day));
  const line = document.createElement("b");
  line.textContent = state.all ? some(data.days.length, texts.days) : some(ships.length / 4, texts.ships);
  const where = texts[state.area];
  const rest = state.all
    ? say(texts.all_note, { where, from: written(data.days[0]), to: written(data.days.at(-1)) })
    : say(giants ? texts.day_note : texts.day_note_none, {
        where,
        day: written(day),
        time: data.times[state.index],
        giants: some(giants, texts.giants),
      });
  $("now").replaceChildren(line, rest);
  drawSheet($("sheet"), data, state, texts);
  drawStrip($("strip"), data, state, texts);
  $("tip").hidden = true;
}

function go(index) {
  const last = state.data[state.area].days.length - 1;
  state.index = Math.max(0, Math.min(last, index));
  state.all = false;
  $("all").setAttribute("aria-pressed", "false");
  show();
}

async function choose(area, day) {
  state.data[area] ??= await load(area);
  const data = state.data[area];
  const wanted = day ?? state.data[state.area].days[state.index];
  state.area = area;
  $("day").max = data.days.length - 1;
  document.querySelector(`input[name="area"][value="${area}"]`).checked = true;
  go(nearest(data.days, wanted));
}

function listEvents() {
  $("events").replaceChildren(
    ...texts.events.map(({ day, area, text }) => {
      const item = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      const time = document.createElement("time");
      time.dateTime = day;
      time.textContent = written(day);
      button.append(time, text);
      button.addEventListener("click", () => choose(area, day));
      item.append(button);
      return item;
    }),
  );
}

function pointAt(event) {
  const data = state.data[state.area];
  const canvas = $("sheet");
  const box = canvas.getBoundingClientRect();
  const x = event.clientX - box.left;
  const y = event.clientY - box.top;
  const { place } = canvas;
  const ships = data.ships[state.index];
  let best = 26;
  let found = -1;
  for (let k = 0; !state.all && k < ships.length; k += 4) {
    const [px, py] = place(ships[k], ships[k + 1]);
    const far = Math.hypot(px - x, py - y);
    if (far < best) [best, found] = [far, k];
  }
  const tip = $("tip");
  tip.hidden = found < 0;
  if (found >= 0) {
    const [px, py] = place(ships[found], ships[found + 1]);
    tip.textContent = say(texts.length, { n: ships[found + 2] });
    tip.style.left = `${Math.max(50, Math.min(box.width - 50, px))}px`;
    tip.style.top = `${py}px`;
  }
}

async function startChart() {
  await choose("anchorage", "2021-03-29");
  markShips(state.data.anchorage);
  listEvents();
  $("day").addEventListener("input", (e) => go(Number(e.target.value)));
  $("back").addEventListener("click", () => go(state.index - 1));
  $("next").addEventListener("click", () => go(state.index + 1));
  $("all").addEventListener("click", () => {
    state.all = !state.all;
    $("all").setAttribute("aria-pressed", String(state.all));
    show();
  });
  for (const input of document.querySelectorAll('input[name="area"]')) {
    input.addEventListener("change", () => choose(input.value));
  }
  $("sheet").addEventListener("pointermove", pointAt);
  $("sheet").addEventListener("pointerdown", pointAt);
  $("sheet").addEventListener("pointerleave", () => ($("tip").hidden = true));
  let width = 0;
  new ResizeObserver(() => {
    if (width !== innerWidth) {
      width = innerWidth;
      show();
    }
  }).observe(document.body);
  document.fonts.ready.then(show);
}

// The ship that was held.
async function startHeld() {
  const days = await load("held");
  const big = $("held-big");
  const pick = (k) => {
    const { day, length } = days[k];
    const image = big.querySelector("img");
    image.src = `${root}pictures/held-${day}.webp`;
    image.alt = say(texts.held_alt, { day: written(day) });
    const gone = k === days.length - 1;
    big.querySelector("figcaption").textContent = gone
      ? say(texts.held_gone, { day: written(day) })
      : length
        ? say(texts.held_day, { day: written(day), n: length })
        : say(texts.held_glare, { day: written(day) });
    for (const [i, b] of [...$("held-all").querySelectorAll("button")].entries()) {
      b.setAttribute("aria-pressed", String(i === k));
    }
  };
  $("held-all").replaceChildren(
    ...days.map(({ day }, k) => {
      const item = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      const image = document.createElement("img");
      image.src = `${root}pictures/held-${day}.webp`;
      image.width = image.height = 320;
      image.loading = "lazy";
      image.alt = "";
      const label = document.createElement("span");
      label.textContent = new Intl.DateTimeFormat(calendar.resolvedOptions().locale, {
        day: "numeric",
        month: "short",
        timeZone: "UTC",
      }).format(new Date(`${day}T00:00:00Z`));
      button.append(image, label);
      button.addEventListener("click", () => pick(k));
      item.append(button);
      return item;
    }),
  );
  pick(0);
}

async function startTraffic() {
  const data = await load("series");
  const draw = () => drawTraffic($("traffic"), data, texts, written);
  draw();
  let width = innerWidth;
  addEventListener("resize", () => {
    if (width !== innerWidth) {
      width = innerWidth;
      draw();
    }
  });
  fillTable($("years"), data, texts);
}

const failed = (error) => {
  console.error(error);
  $("now").textContent = texts.failed;
};
startChart().catch(failed);
startHeld().catch(failed);
startTraffic().catch(failed);
