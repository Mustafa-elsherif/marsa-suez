"""What the README says is what the record holds."""

import re
from pathlib import Path

import pytest

from marsa import book, study

ROOT = Path(__file__).parents[1]
README = re.sub(r"\s+", " ", (ROOT / "README.md").read_text("utf-8"))
ANCHORAGE = {d.day: d for d in book.days("anchorage")}
LAKES = book.days("lakes")


def mean(start: str, end: str) -> float:
    days = study.usable(LAKES, start, end)
    return sum(d.ships for d in days) / len(days)


def test_the_queue_of_the_ever_given() -> None:
    before, blocked = ANCHORAGE["2021-03-19"].ships, ANCHORAGE["2021-03-29"].ships
    assert f"{before} ships lay at anchor" in README
    assert f"and {blocked} on 29 March" in README


def test_the_canal_emptied_and_fills_again() -> None:
    fell = 1 - mean("2024-02-01", "2025-12-31") / mean("2023-01-01", "2023-12-31")
    assert fell == pytest.approx(0.64, abs=0.01)
    assert "64% fewer ships than in 2023" in README


def test_the_ships_come_back() -> None:
    # Up to the last day that both years have. New weeks move this a little.
    last = study.usable(LAKES)[-1].day
    end = min(last, "2026-12-31")[5:]
    before, now = mean("2025-08-01", f"2025-{end}"), mean("2026-08-01", f"2026-{end}")
    assert 1.75 < now / before < 2.1
    assert "nearly twice as many ships" in README


def test_the_lakes_follow_the_official_figures() -> None:
    gauge = study.gauge(LAKES, study.official())
    assert f"{gauge.correlation:.2f}" in README
