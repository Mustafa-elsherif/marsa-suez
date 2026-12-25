from __future__ import annotations

import numpy as np
import pytest

from marsa import study
from marsa.count import Day


def day(name: str, ships: int, usable: bool = True) -> Day:
    return Day(name, "", "S2A", 1.0, 0.0, 0.0, usable, ships, 0)


def test_the_range_of_a_mean_holds_the_truth_about_95_times_in_100() -> None:
    rng = np.random.default_rng(0)
    held = 0
    for k in range(200):
        a = study.average(rng.poisson(30, 40), seed=k)
        held += a.low <= 30 <= a.high
    assert 180 <= held <= 199


def test_a_change_that_is_there_is_found_and_one_that_is_not_is_not() -> None:
    rng = np.random.default_rng(1)
    before, after, same = rng.poisson(38, 30), rng.poisson(17, 30), rng.poisson(38, 30)
    drop, p = study.change(before, after)
    assert drop == pytest.approx(17 / 38 - 1, abs=0.08)
    assert p < 0.001
    assert study.change(before, same)[1] > 0.05


def test_days_that_cannot_be_trusted_are_left_out() -> None:
    days = [day("2020-01-05", 10), day("2020-02-05", 90, usable=False), day("2021-01-05", 20)]
    means = study.by_year(days)
    assert {y: a.mean for y, a in means.items()} == {2020: 10.0, 2021: 20.0}


def test_official_figures_become_ships_a_day() -> None:
    assert study.Official("2023", 365, "").a_day == 1
    assert study.Official("2024", 366, "").a_day == 1
    assert study.Official("2025-02", 28, "").a_day == 1


def test_the_gauge_finds_a_straight_line() -> None:
    days = [
        day(f"{y}-01-0{k}", s)
        for y, s in zip(range(2017, 2023), range(10, 70, 10), strict=True)
        for k in (1, 6)
    ]
    known = [study.Official(str(y), 0, "") for y in range(2017, 2023)]
    known = [
        study.Official(
            o.period, round((20 + 1.5 * s) * (366 if int(o.period) % 4 == 0 else 365)), ""
        )
        for o, s in zip(known, range(10, 70, 10), strict=True)
    ]
    g = study.gauge(days, known)
    assert (g.base, g.slope) == pytest.approx((20, 1.5), abs=0.01)
    assert g.correlation == pytest.approx(1)
    assert g.miss < 0.01
    assert g.a_day(40) == pytest.approx(80, abs=0.1)


def test_a_gauge_needs_enough_years() -> None:
    with pytest.raises(ValueError, match="four years"):
        study.gauge([day("2020-01-05", 1)], [study.Official("2020", 1, "")])


def test_the_official_table_has_a_source_for_every_figure() -> None:
    rows = study.official()
    assert len(rows) >= 9
    assert all(r.source.startswith("https://") for r in rows)
    assert all(20 < r.a_day < 90 for r in rows)


def test_the_latest_day_is_one_that_can_be_counted() -> None:
    days = [day(f"2026-01-{d:02}", d) for d in range(1, 10)] + [day("2026-01-20", 99, usable=False)]
    said = study.latest(days, back=4)
    assert (said["day"], said["ships"], said["mean_before"]) == ("2026-01-09", 9, 6.5)
    assert study.latest(days[:1])["mean_before"] is None
    with pytest.raises(ValueError, match="no day"):
        study.latest(days[-1:])
