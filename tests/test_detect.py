from __future__ import annotations

import numpy as np
import pytest
from conftest import draw, ever_given

from marsa import detect


@pytest.mark.parametrize("heading", [0, 30, 77, 90, 120, 165])
@pytest.mark.parametrize("length", [120, 230, 400])
def test_a_bar_is_measured_whatever_way_it_points(sea, water, length, heading) -> None:
    draw(sea, 100.3, 140.7, length / 10, 3.5, heading, 170)
    (mark,) = detect.marks(sea, water, water)
    assert mark.x == pytest.approx(100.3, abs=0.4)
    assert mark.y == pytest.approx(140.7, abs=0.4)
    assert mark.length == pytest.approx(length, abs=14)
    assert abs((mark.heading - heading + 90) % 180 - 90) < 3


def test_an_empty_sea_has_no_marks(sea, water) -> None:
    assert detect.marks(sea, water, water) == []


def test_a_wake_is_not_part_of_the_ship(sea, water) -> None:
    draw(sea, 120, 100, 20, 3.5, 0, 170)
    draw(sea, 120, 125, 30, 2.5, 0, 28)
    (mark,) = detect.marks(sea, water, water)
    assert mark.length == pytest.approx(200, abs=15)


def test_a_dark_deck_does_not_cut_a_ship_in_two(sea, water) -> None:
    draw(sea, 120, 100, 14, 3.5, 0, 35)
    draw(sea, 120, 95.5, 5, 3.5, 0, 170)
    draw(sea, 120, 104.5, 5, 3.5, 0, 170)
    (mark,) = detect.marks(sea, water, water)
    assert mark.length > 105


def test_a_mark_near_the_shore_is_left_out(sea, water) -> None:
    draw(sea, 10, 100, 20, 3.5, 0, 170)
    clear = water.copy()
    clear[:, :25] = False
    assert detect.marks(sea, water, clear) == []


def test_two_ships_side_by_side_are_two(sea, water) -> None:
    draw(sea, 100, 100, 20, 3, 10, 170)
    draw(sea, 112, 100, 20, 3, 10, 170)
    assert len(detect.marks(sea, water, water)) == 2


def test_the_background_follows_a_bright_sea(water) -> None:
    ramp = np.tile(np.linspace(20, 120, 256), (256, 1))
    middle, _ = detect.background(ramp.astype(np.uint8), water) or (None, None)
    assert middle is not None
    assert np.abs(middle[:, 40:216] - ramp[:, 40:216]).max() < 8


def test_a_picture_without_water_has_no_background(sea) -> None:
    dry = np.zeros((256, 256), bool)
    assert detect.background(sea, dry) is None
    assert detect.marks(sea, dry, dry) == []


def test_chips_are_centred_and_zero_past_the_edge(sea) -> None:
    mark = detect.Mark(3, 200, 100, 30, 0, 20)
    (chip,) = detect.chips(sea, [mark])
    assert chip.shape == (detect.CHIP, detect.CHIP)
    assert (chip[:, : detect.CHIP // 2 - 3] == 0).all()
    assert chip[detect.CHIP // 2, detect.CHIP // 2] == sea[200, 3]


def test_a_ship_that_the_archive_calls_a_cloud_stays() -> None:
    classes = np.full((100, 100), 6, np.uint8)
    classes[10:14, 10:30] = 9  # 80 cells of 20 metres: smaller than any cloud that matters
    assert not detect.cloudy(classes, (200, 200)).any()
    classes[50:80, 50:80] = 9
    cloud = detect.cloudy(classes, (200, 200))
    assert cloud[130, 130]
    assert not cloud[30, 40]


def test_ever_given_is_four_hundred_metres_long() -> None:
    _, ship = ever_given()
    # 399.94 m by her papers. A blurred picture of a bar with rounded ends reads a little less.
    assert ship.length == pytest.approx(399.94, abs=16)
