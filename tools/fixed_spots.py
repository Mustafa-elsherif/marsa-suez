"""Finds the things that are always there and writes marsa/fixed.json.

A pier head looks like a ship, but it is in the same place, equally long and turned the same
way on day after day. This reads a record that was made without the list (count.look with
known=()) and lists every spot that is taken on at least one day in twenty.

python tools/fixed_spots.py RECORD
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from marsa import book
from marsa.areas import AREAS, PIXEL, Area
from marsa.count import FIXED
from marsa.maps import metres

OFTEN = 0.05  # share of all days
NEAR = 2.5  # pixels
# Islets change their outline with the light, so there the heading says nothing.
TURNING = {"lakes"}


def spots(area: Area, record: Path) -> list[list[float | None]]:
    ships = book.ships(area.name, record)
    days = len(book.days(area.name, record))
    west, _, _, north = area.box
    where = np.array([metres(s.longitude, s.latitude) for s in ships])
    x = (where[:, 0] - west) / PIXEL - 0.5
    y = (north - where[:, 1]) / PIXEL - 0.5
    length = np.array([s.length for s in ships], float)
    heading = np.array([s.heading for s in ships], float)
    day = np.array([s.day for s in ships])
    places = np.column_stack([x, y])
    near = cKDTree(places).query_ball_point(places, NEAR)
    share = np.zeros(len(ships))
    for k, some in enumerate(near):
        i = np.array(some)
        same = np.abs(length[i] / length[k] - 1) < 0.25
        if area.name not in TURNING:
            same &= np.abs((heading[i] - heading[k] + 90) % 180 - 90) < 15
        share[k] = len(set(day[i[same]])) / days
    found: list[list[float | None]] = []
    tree = cKDTree(places)
    while len(share) and share.max() >= OFTEN:
        k = int(share.argmax())
        some = near[k]
        turned = None if area.name in TURNING else round(float(np.median(heading[some])), 1)
        middle = np.median(places[some], axis=0)
        found.append(
            [
                round(float(middle[0]), 1),
                round(float(middle[1]), 1),
                round(float(np.median(length[some])), 1),
                turned,
            ]
        )
        share[tree.query_ball_point(places[k], 4)] = 0
    return found


def main() -> None:
    record = Path(sys.argv[1])
    found = {name: spots(area, record) for name, area in AREAS.items()}
    FIXED.write_text(json.dumps(found, indent=1) + "\n", "utf-8")
    print({name: len(some) for name, some in found.items()})


if __name__ == "__main__":
    main()
