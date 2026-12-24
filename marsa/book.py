"""The record: one table of days and one of ships for each area, as plain CSV."""

from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import astuple, fields
from pathlib import Path
from typing import Any

from marsa.count import Day, Ship

DATA = Path("data")


def _cast(kind: object, text: str) -> object:
    if kind in (bool, "bool"):
        return text == "yes"
    return {"int": int, "float": float, "str": str}[str(kind)](text)


def _write(path: Path, kind: type, rows: Iterable[Day | Ship]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow([c.name for c in fields(kind)])
        for row in rows:
            out.writerow(
                [("yes" if v else "no") if isinstance(v, bool) else v for v in astuple(row)]
            )


def _read(path: Path, kind: type) -> list[Any]:
    if not path.exists():
        return []
    columns = fields(kind)
    with path.open(newline="", encoding="utf-8") as f:
        return [
            kind(**{c.name: _cast(c.type, row[c.name]) for c in columns})
            for row in csv.DictReader(f)
        ]


def days(area: str, data: Path = DATA) -> list[Day]:
    return _read(data / area / "days.csv", Day)


def ships(area: str, data: Path = DATA) -> list[Ship]:
    return _read(data / area / "ships.csv", Ship)


def add(area: str, found: list[tuple[Day, list[Ship]]], data: Path = DATA) -> None:
    """Adds days to the record. A day that is already there is replaced."""
    new = {d.day for d, _ in found}
    all_days = [d for d in days(area, data) if d.day not in new] + [d for d, _ in found]
    all_ships = [s for s in ships(area, data) if s.day not in new]
    all_ships += [s for _, some in found for s in some]
    _write(data / area / "days.csv", Day, sorted(all_days, key=lambda d: d.day))
    _write(
        data / area / "ships.csv",
        Ship,
        sorted(all_ships, key=lambda s: (s.day, -s.latitude, s.longitude)),
    )
