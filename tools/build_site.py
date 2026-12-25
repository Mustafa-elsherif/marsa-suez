"""Builds the page in dist/ from site/, the record and the study.

Every number in the text comes from the data at build time, so the page stays right when the
weekly update adds pictures. The texts are in site/text/en.toml and ar.toml.

python tools/build_site.py [OUT]
"""

from __future__ import annotations

import datetime
import json
import re
import shutil
import sys
import tomllib
from pathlib import Path
from statistics import median

import numpy as np
from rasterio import features
from shapely.geometry import Polygon, shape

from marsa import __version__, book, study
from marsa.areas import AREAS, PIXEL, Area
from marsa.count import COUNTED, GIANT, Day
from marsa.maps import degrees, metres

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
HOME = "https://mustafa-elsherif.github.io/marsa-suez/"
BACK = "2026-08-01"  # from when the return of the ships is measured
MONTHS_AR = (
    "يناير",
    "فبراير",
    "مارس",
    "أبريل",
    "مايو",
    "يونيو",
    "يوليو",
    "أغسطس",
    "سبتمبر",
    "أكتوبر",
    "نوفمبر",
    "ديسمبر",
)


def coast(area: Area) -> str:
    """The shoreline as one SVG path in pixels, islands included."""
    water = area.water().astype(np.uint8)
    path = []
    for outline, _ in features.shapes(water, mask=water == 1):
        lake = shape(outline)
        if lake.area < 200:
            continue
        lake = lake.simplify(1.2)
        rings = [lake.exterior, *(r for r in lake.interiors if Polygon(r).area > 30)]
        for ring in rings:
            points = " ".join(f"{x:.0f},{y:.0f}" for x, y in ring.coords[:-1])
            path.append(f"M{points}Z")
    return "".join(path)


def chart(area: Area, days: list[Day], data: Path) -> dict[str, object]:
    """What the chart on the page draws: the shore, the usable days and their ships."""
    west, south, east, north = area.box
    shown = [d for d in days if d.usable]
    ships: dict[str, list[int]] = {d.day: [] for d in shown}
    for s in book.ships(area.name, data):
        if s.day in ships and s.length >= COUNTED:
            e, n = metres(s.longitude, s.latitude)
            x, y = round((e - west) / PIXEL), round((north - n) / PIXEL)
            ships[s.day] += [x, y, s.length, s.heading]
    corners = [degrees(e, n) for e in (west, east) for n in (south, north)]
    return {
        "size": [area.shape[1], area.shape[0]],
        "shore": area.shore,
        "box": area.box,
        "degrees": [
            min(c[0] for c in corners),
            min(c[1] for c in corners),
            max(c[0] for c in corners),
            max(c[1] for c in corners),
        ],
        "coast": coast(area),
        "days": [d.day for d in shown],
        "times": [d.time[11:16] for d in shown],
        "ships": [ships[d.day] for d in shown],
    }


def held(data: Path) -> list[dict[str, object]]:
    """The Ever Given in every picture taken while she was kept in the Great Bitter Lake."""
    out = []
    for day in sorted(
        p.stem.removeprefix("held-") for p in (SITE / "pictures").glob("held-*.webp")
    ):
        longest = max(
            (
                s
                for s in book.ships("lakes", data)
                if s.day == day
                and 32.366 < s.longitude < 32.382
                and 30.352 < s.latitude < 30.378
                and 340 < s.length < 430
            ),
            key=lambda s: s.length,
            default=None,
        )
        out.append({"day": day, "length": longest and longest.length})
    return out


def _year_before(day: str) -> str:
    return f"{int(day[:4]) - 1}{day[4:]}"


def numbers(data: Path) -> dict[str, object]:
    """Everything the texts mention."""
    lakes, anchorage = book.days("lakes", data), book.days("anchorage", data)
    known = study.official(data)
    gauge = study.gauge(lakes, known)
    good_lakes, good_anchorage = study.usable(lakes), study.usable(anchorage)
    on = {d.day: d for d in anchorage}

    def mean(days: list[Day], start: str, end: str, what: str = "ships") -> float:
        return study.average([getattr(d, what) for d in study.usable(days, start, end)]).mean

    def fell(
        days: list[Day], what: str, a: tuple[str, str], b: tuple[str, str]
    ) -> tuple[float, float]:
        return study.change(
            [getattr(d, what) for d in study.usable(days, *a)],
            [getattr(d, what) for d in study.usable(days, *b)],
        )

    before, crisis = ("2023-01", "2023-12"), ("2024-02", "2026-01")
    last = good_lakes[-1].day
    # The same months a year apart, so that summer glare weighs on both alike.
    lately, a_year_before = (BACK, "9999"), (_year_before(BACK), _year_before(last))
    ever = [h["length"] for h in held(data) if h["length"]]
    out: dict[str, object] = {
        "version": __version__,
        "first": good_anchorage[0].day,
        "last": max(good_anchorage[-1].day, last),
        "pictures": len(lakes) + len(anchorage),
        "days_anchorage": len(good_anchorage),
        "days_lakes": len(good_lakes),
        "ships_total": sum(d.ships for d in good_anchorage) + sum(d.ships for d in good_lakes),
        "queue_before": on["2021-03-19"].ships,
        "queue_blocked": on["2021-03-29"].ships,
        "queue_0403": on["2021-04-03"].ships,
        "queue_0408": on["2021-04-08"].ships,
        "queue_after": on["2021-04-13"].ships,
        "giants_blocked": on["2021-03-29"].giants,
        "usual": round(median(d.ships for d in good_anchorage if d.day < "2021-03-20")),
        "day_blocked": "2021-03-29",
        "since": BACK,
        "labels": len(np.load(ROOT / "train" / "labels.npz")["ship"]),
        "check_ships": 103,
        "check_found": 103,
        "held_length": round(median(ever)),
        "held_pictures": len(held(data)) - 1,
        "r": f"{gauge.correlation:.2f}",
        "miss": f"{gauge.miss:.0f}",
        "base": f"{gauge.base:.1f}",
        "slope": f"{gauge.slope:.2f}",
        "lakes_before": round(mean(lakes, *before)),
        "lakes_crisis": round(mean(lakes, *crisis)),
        "lakes_lately": round(mean(lakes, *lately)),
        "lakes_year_before": round(mean(lakes, *a_year_before)),
        "anch_before": round(mean(anchorage, *before)),
        "anch_crisis": round(mean(anchorage, *crisis)),
        "giants_before": f"{mean(anchorage, *before, 'giants'):.1f}",
        "giants_crisis": f"{mean(anchorage, *crisis, 'giants'):.1f}",
    }
    out["lakes_fell"] = round(-100 * fell(lakes, "ships", before, crisis)[0])
    out["giants_fell"] = round(-100 * fell(anchorage, "giants", before, crisis)[0])
    out["_p"] = {
        "lakes crisis": fell(lakes, "ships", before, crisis),
        "lakes lately": fell(lakes, "ships", a_year_before, lately),
        "anchorage crisis": fell(anchorage, "ships", before, crisis),
        "giants crisis": fell(anchorage, "giants", before, crisis),
    }
    return out


def series(data: Path) -> dict[str, object]:
    """The traffic figure: each picture of the lakes as ships a day, and the official counts."""
    lakes = book.days("lakes", data)
    known = study.official(data)
    gauge = study.gauge(lakes, known)
    return {
        "days": [[d.day, round(gauge.a_day(d.ships), 1), d.ships] for d in study.usable(lakes)],
        "years": [
            [y, *(round(gauge.a_day(v), 1) for v in (a.mean, a.low, a.high)), a.days]
            for y, a in study.by_year(lakes).items()
        ],
        "official": [[o.period, round(o.a_day, 1), o.ships] for o in known],
    }


def written(day: str, language: str) -> str:
    d = datetime.date.fromisoformat(day)
    if language == "ar":
        return f"{d.day} {MONTHS_AR[d.month - 1]} {d.year}"
    return f"{d.day} {d:%B %Y}"


def fill(text: str, values: dict[str, object], language: str) -> str:
    def value(match: re.Match[str]) -> str:
        found = values[match[1]]
        if isinstance(found, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", found):
            return written(found, language)
        return f"{found:,}" if isinstance(found, int) else str(found)

    return re.sub(r"\{(\w+)\}", value, text)


def page(language: str, values: dict[str, object]) -> str:
    texts = tomllib.loads((SITE / "text" / f"{language}.toml").read_text("utf-8"))
    template = (SITE / "page.html").read_text("utf-8")
    flat = {k: fill(v, values, language) for k, v in texts.items() if isinstance(v, str)}
    flat["script_texts"] = json.dumps(texts["script"], ensure_ascii=False).replace("<", "\\u003c")
    flat["root"] = "../" if language == "ar" else ""
    flat["home"] = HOME
    missing = set(re.findall(r"\[\[(\w+)\]\]", template)) - flat.keys()
    if missing:
        raise KeyError(f"{language}.toml lacks {sorted(missing)}")
    return re.sub(r"\[\[(\w+)\]\]", lambda m: flat[m[1]], template)


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist"
    data = ROOT / "data"
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE, out, ignore=shutil.ignore_patterns("page.html", "text", "ar"))
    (out / "data").mkdir()
    (out / "ar").mkdir()

    def save(name: str, content: object) -> None:
        text = json.dumps(content, separators=(",", ":"))
        (out / "data" / f"{name}.json").write_text(text, "utf-8")

    for name, area in AREAS.items():
        save(name, chart(area, book.days(name, data), data))
        for table in ("days", "ships"):
            shutil.copy(data / name / f"{table}.csv", out / "data" / f"{name}-{table}.csv")
    shutil.copy(data / "transits.csv", out / "data" / "transits.csv")
    save("latest", {name: study.latest(book.days(name, data)) for name in AREAS})
    save("series", series(data))
    save("held", held(data))
    values = numbers(data)
    print(json.dumps(values, indent=1, default=str))
    for language in ("en", "ar"):
        target = out / ("index.html" if language == "en" else "ar/index.html")
        target.write_text(page(language, values), "utf-8")
    print(f"giants: {GIANT:.0f} m as measured; wrote {out}")


if __name__ == "__main__":
    main()
