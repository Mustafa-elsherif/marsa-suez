"""Counts the ships in one picture and says how far the picture can be trusted."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
from scipy import ndimage

from marsa import detect, judge
from marsa.areas import Area
from marsa.maps import degrees

FIXED = Path(__file__).resolve().parent / "fixed.json"
SURE = 0.5  # what the judge has to say for a mark to be a ship
COUNTED = 100.0  # metres; shorter hulls are recorded, but the counts are of these and longer
GIANT = 290.0  # metres as measured, which is about 300 in truth (docs/method.md)

# A picture counts when nearly all of the water can be seen and the sea is dark enough.
# Past these limits the number of ships found falls although the ships are there.
MOST_CLOUD = 0.10
MOST_GLARE = 0.45
LEAST_SEEN = 0.95


@dataclass(frozen=True)
class Ship:
    day: str
    longitude: float
    latitude: float
    length: int  # metres
    heading: int  # degrees, bow and stern are not told apart
    sure: float


@dataclass(frozen=True)
class Day:
    day: str
    time: str
    satellite: str
    seen: float  # share of the open water inside the picture
    cloud: float  # share of it under cloud or cloud shadow
    glare: float  # share of it where sunlight on the waves hides faint things
    usable: bool
    ships: int
    giants: int


@dataclass(frozen=True)
class Spot:
    """Something that is always there: a pier head, an islet, a moored barge."""

    x: float
    y: float
    length: float
    heading: float | None  # None where the thing shows a different side on different days


@cache
def spots(area: str) -> tuple[Spot, ...]:
    found = json.loads(FIXED.read_text("utf-8"))[area]
    return tuple(Spot(*s) for s in found)


def is_fixed(mark: detect.Mark, known: tuple[Spot, ...]) -> bool:
    for spot in known:
        if (mark.x - spot.x) ** 2 + (mark.y - spot.y) ** 2 > 16:
            continue
        if spot.heading is None:
            return True
        turned = abs((mark.heading - spot.heading + 90) % 180 - 90)
        if turned < 20 and abs(mark.length / spot.length - 1) < 0.3:
            return True
    return False


def glare(ground: tuple[np.ndarray, np.ndarray] | None, open_water: np.ndarray) -> float:
    """Share of the open water whose brightness is uneven even without ships."""
    if ground is None:
        return 1.0
    middle = slice(detect.BLOCK // 2, None, detect.BLOCK)
    here = open_water[middle, middle]
    return float((ground[1][middle, middle][here] > 4).mean())


@cache
def open_water(area: Area) -> tuple[np.ndarray, np.ndarray]:
    """All water, and the part of it that is clear of the shore."""
    water = area.water()
    return water, ndimage.binary_erosion(water, iterations=area.shore)


def look(
    picture: np.ndarray,
    classes: np.ndarray,
    area: Area,
    day: str,
    time: str = "",
    satellite: str = "",
    known: tuple[Spot, ...] | None = None,
) -> tuple[Day, list[Ship]]:
    """Counts one day. The picture is eight-bit near-infrared, zero on land."""
    water, clear = open_water(area)
    ground = detect.background(picture, water)
    found = detect.marks(picture, water, clear, ground)
    chance = judge.ship_probability(detect.chips(picture, found))
    known = spots(area.name) if known is None else known
    ships = []
    for mark, sure in zip(found, chance, strict=True):
        if sure <= SURE or is_fixed(mark, known):
            continue
        longitude, latitude = degrees(*area.metres(mark.x, mark.y))
        ships.append(
            Ship(
                day,
                round(longitude, 5),
                round(latitude, 5),
                round(mark.length),
                round(mark.heading) % 180,
                round(float(sure), 2),
            )
        )
    size = clear.sum()
    seen = float((clear & (picture > 0)).sum() / size)
    cloud = float((clear & detect.cloudy(classes, picture.shape)).sum() / size)
    shine = glare(ground, clear)
    usable = seen >= LEAST_SEEN and cloud < MOST_CLOUD and shine < MOST_GLARE
    counted = [s for s in ships if s.length >= COUNTED]
    return (
        Day(
            day,
            time,
            satellite,
            round(seen, 3),
            round(cloud, 3),
            round(shine, 3),
            usable,
            len(counted),
            sum(s.length >= GIANT for s in counted),
        ),
        ships,
    )
