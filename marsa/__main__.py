"""python -m marsa update   counts the days since the last one in the record
python -m marsa study    prints what the record says
python -m marsa day      counts one day and prints every ship"""

from __future__ import annotations

import argparse
import datetime
import sys
from pathlib import Path

from marsa import __version__, book, scenes, study
from marsa.areas import AREAS, Area
from marsa.count import Day, Ship, look

FIRST = "2017-01-01"


def count(scene: scenes.Scene, area: Area) -> tuple[Day, list[Ship]]:
    water = area.water()
    reflectance = scenes.read(scene.near_infrared.values(), area)
    classes = scenes.read(scene.classes.values(), area)
    picture = scenes.eight_bit(reflectance, water)
    return look(picture, classes, area, scene.day, scene.time, scene.satellite)


def update(area: Area, start: str | None, end: str | None, data: Path) -> None:
    known = {d.day for d in book.days(area.name, data)}
    # New pictures can arrive days late, so the last two weeks are always looked at again.
    last = max(known, default=FIRST)
    since = start or str(datetime.date.fromisoformat(last) - datetime.timedelta(days=14))
    until = end or str(datetime.datetime.now(datetime.UTC).date())
    found = scenes.choose(scenes.items(area, since, until), area)
    for scene in found:
        if scene.day in known and not start:
            continue
        day, ships = count(scene, area)
        book.add(area.name, [(day, ships)], data)
        note = "" if day.usable else f"  not counted: cloud {day.cloud:.0%}, glare {day.glare:.0%}"
        print(f"{area.name}  {day.day}  {day.ships:3d} ships  {day.giants:2d} giants{note}")


def show(data: Path) -> None:
    for area in AREAS.values():
        days = book.days(area.name, data)
        good = study.usable(days)
        print(f"{area.title}: {len(days)} days with a picture, {len(good)} of them usable")
        for year, a in study.by_year(days).items():
            print(f"  {year}  {a.mean:5.1f} ships  ({a.low:.1f} to {a.high:.1f}, {a.days} days)")
    lakes = book.days("lakes", data)
    g = study.gauge(lakes, study.official(data))
    print(
        f"A day's transits are about {g.base:.1f} + {g.slope:.2f} for each ship in the lakes "
        f"(r = {g.correlation:.2f}, typical miss {g.miss:.1f} ships a day)"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        "marsa", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--data", type=Path, default=book.DATA, help="where the record is kept")
    sub = parser.add_subparsers(dest="job", required=True)
    up = sub.add_parser("update", help="count the days since the last one in the record")
    up.add_argument("--area", choices=AREAS, action="append", help="only this area")
    up.add_argument("--start", help="count again from this day, YYYY-MM-DD")
    up.add_argument("--end", help="up to and including this day")
    sub.add_parser("study", help="print what the record says")
    one = sub.add_parser("day", help="count one day and print every ship")
    one.add_argument("area", choices=AREAS)
    one.add_argument("day")
    args = parser.parse_args(argv)
    if args.job == "update":
        for name in args.area or AREAS:
            update(AREAS[name], args.start, args.end, args.data)
    elif args.job == "study":
        show(args.data)
    else:
        area = AREAS[args.area]
        found = scenes.choose(scenes.items(area, args.day, args.day), area)
        if not found:
            print(f"No picture of {area.title} on {args.day}.", file=sys.stderr)
            return 1
        day, ships = count(found[0], area)
        print(f"{day.day} {day.time[11:16]} UTC, {day.ships} ships of 100 m or more")
        for s in ships:
            print(
                f"  {s.latitude:.4f} N {s.longitude:.4f} E  {s.length:3d} m  heading {s.heading:3d}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
