from __future__ import annotations

import numpy as np
import pytest
from conftest import draw

from marsa import count, detect
from marsa.areas import AREAS, LAKES
from marsa.maps import metres


@pytest.fixture
def lake() -> np.ndarray:
    """The Bitter Lakes on an invented day with four ships in the fairway."""
    noise = np.random.default_rng(2).normal(24, 1.2, LAKES.shape)
    view = np.clip(np.rint(noise), 1, 255).astype(np.uint8)
    for k, (x, y, length) in enumerate([(960, 1050, 40), (1200, 1450, 20), (1050, 1250, 14)]):
        part = view[y - 60 : y + 60, x - 60 : x + 60]
        draw(part, 60, 60, length, 3 + k % 2, 145, 180)
    draw(view[1540:1660, 1240:1360], 60, 60, 7.5, 2, 145, 180)
    view[~LAKES.water()] = 0
    return view


CLEAR = np.full((LAKES.shape[0] // 2, LAKES.shape[1] // 2), 6, np.uint8)


def test_a_clear_day(lake) -> None:
    day, ships = count.look(lake, CLEAR, LAKES, "2030-01-01", known=())
    assert (day.ships, day.giants, day.usable) == (3, 1, True)
    assert sorted(s.length >= count.COUNTED for s in ships) == [False, True, True, True]
    giant = max(ships, key=lambda s: s.length)
    east, north = metres(giant.longitude, giant.latitude)
    assert (east, north) == pytest.approx(LAKES.metres(960, 1050), abs=10)
    assert giant.heading == pytest.approx(145, abs=2)


def test_a_cloudy_day_is_recorded_and_not_used(lake) -> None:
    classes = CLEAR.copy()
    classes[400:900, 300:800] = 9
    day, _ = count.look(lake, classes, LAKES, "2030-01-01", known=())
    assert day.cloud > count.MOST_CLOUD
    assert not day.usable


def test_a_picture_that_ends_in_the_lake_is_not_used(lake) -> None:
    lake[1500:] = 0
    day, _ = count.look(lake, CLEAR, LAKES, "2030-01-01", known=())
    assert day.seen < count.LEAST_SEEN
    assert not day.usable


def test_glare_makes_a_day_unusable(lake) -> None:
    shine = np.random.default_rng(5).normal(40, 14, LAKES.shape)
    lake = np.where(lake > 0, np.clip(lake + shine, 1, 254), 0).astype(np.uint8)
    day, _ = count.look(lake, CLEAR, LAKES, "2030-01-01", known=())
    assert day.glare > count.MOST_GLARE
    assert not day.usable


def test_a_fixed_thing_is_not_counted(lake) -> None:
    known = (count.Spot(1200, 1450, 200, 145),)
    day, ships = count.look(lake, CLEAR, LAKES, "2030-01-01", known=known)
    assert day.ships == 2
    assert all(abs(s.length - 200) > 20 for s in ships)


def test_a_ship_that_lies_across_a_fixed_thing_is_counted() -> None:
    pier = (count.Spot(50, 50, 120, 20),)
    assert count.is_fixed(detect.Mark(51, 52, 125, 30, 14, 40), pier)
    assert not count.is_fixed(detect.Mark(51, 52, 125, 30, 80, 40), pier)
    assert not count.is_fixed(detect.Mark(51, 52, 190, 30, 14, 40), pier)
    assert not count.is_fixed(detect.Mark(58, 52, 125, 30, 14, 40), pier)
    islet = (count.Spot(50, 50, 120, None),)
    assert count.is_fixed(detect.Mark(51, 52, 190, 30, 80, 40), islet)


@pytest.mark.parametrize("name", AREAS)
def test_every_area_has_water_and_spots(name) -> None:
    area = AREAS[name]
    assert area.water().shape == area.shape
    assert 0.1 < area.water().mean() < 0.9
    assert all(s.length > 0 for s in count.spots(name))
