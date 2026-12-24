from __future__ import annotations

import numpy as np
from conftest import draw, ever_given, ships_in

from marsa import detect, judge


def test_no_chips_no_answers() -> None:
    assert judge.ship_probability(np.zeros((0, 48, 48), np.uint8)).shape == (0,)


def test_a_ship_is_a_ship_and_foam_is_not(sea, water) -> None:
    draw(sea, 60, 60, 22, 3.6, 40, 180)
    ship = detect.chips(sea, detect.marks(sea, water, water))
    foam = np.full((1, 48, 48), 24, np.uint8)
    rng = np.random.default_rng(3)
    for _ in range(60):
        r, c = 24 + rng.normal(0, 8, 2)
        foam[0, int(np.clip(r, 0, 47)), int(np.clip(c, 0, 47))] = 60
    a, b = judge.ship_probability(np.concatenate([ship, foam]))
    assert a > 0.9
    assert b < 0.2


def test_the_answer_does_not_depend_on_the_company() -> None:
    lake, found = ships_in("ever-given-2021-04-13.png")
    chips = detect.chips(lake, found)
    together = judge.ship_probability(chips)
    alone = np.concatenate([judge.ship_probability(chips[k : k + 1]) for k in range(len(chips))])
    np.testing.assert_allclose(together, alone, atol=1e-5)


def test_ever_given_is_a_ship() -> None:
    lake, ship = ever_given()
    assert judge.ship_probability(detect.chips(lake, [ship]))[0] > 0.9


def test_clouds_are_not_ships() -> None:
    sky, found = ships_in("clouds-2025-11-13.png")
    assert len(found) > 10
    chance = judge.ship_probability(detect.chips(sky, found))
    assert (chance > 0.5).mean() < 0.1
