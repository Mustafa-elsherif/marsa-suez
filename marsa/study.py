"""What the counts say: how good a gauge they are, and what happened to the canal."""

from __future__ import annotations

import csv
from calendar import monthrange
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from marsa.book import DATA
from marsa.count import Day

DRAWS = 4000


@dataclass(frozen=True)
class Average:
    """A mean of daily counts with the range that 95 of 100 repeats would fall in."""

    days: int
    mean: float
    low: float
    high: float


@dataclass(frozen=True)
class Official:
    period: str  # a year, or a year and a month
    ships: int
    source: str

    @property
    def a_day(self) -> float:
        year = int(self.period[:4])
        if len(self.period) == 4:
            return self.ships / (366 if monthrange(year, 2)[1] == 29 else 365)
        return self.ships / monthrange(year, int(self.period[5:]))[1]


@dataclass(frozen=True)
class Gauge:
    """Ships a day through the canal, from the ships seen in the lakes at one moment."""

    base: float
    slope: float
    correlation: float
    # The typical miss when a year is predicted from the other years, ships a day.
    miss: float

    def a_day(self, seen: float) -> float:
        return self.base + self.slope * seen


def official(data: Path = DATA) -> list[Official]:
    with (data / "transits.csv").open(newline="", encoding="utf-8") as f:
        return [Official(r["period"], int(r["ships"]), r["source"]) for r in csv.DictReader(f)]


def usable(days: Sequence[Day], start: str = "", end: str = "9999") -> list[Day]:
    """Days on which the count holds, from start up to but not including end."""
    return [d for d in days if d.usable and start <= d.day < end]


def average(values: Sequence[float], seed: int = 7) -> Average:
    """The mean, and its range from drawing the days again with replacement."""
    x = np.asarray(values, float)
    if len(x) == 0:
        raise ValueError("no days to average")
    rng = np.random.default_rng(seed)
    means = x[rng.integers(0, len(x), (DRAWS, len(x)))].mean(1)
    low, high = np.quantile(means, (0.025, 0.975))
    return Average(len(x), float(x.mean()), float(low), float(high))


def change(before: Sequence[float], after: Sequence[float], seed: int = 7) -> tuple[float, float]:
    """The relative change of the mean, and how often chance alone would do as much.

    The days are dealt again into two groups of the same sizes; the share of deals with a
    difference at least as large is the p-value.
    """
    a, b = np.asarray(before, float), np.asarray(after, float)
    gap = abs(b.mean() - a.mean())
    both = np.concatenate([a, b])
    rng = np.random.default_rng(seed)
    mixed = rng.permuted(np.broadcast_to(both, (DRAWS, len(both))), axis=1)
    gaps = np.abs(mixed[:, : len(a)].mean(1) - mixed[:, len(a) :].mean(1))
    return float(b.mean() / a.mean() - 1), float(((gaps >= gap - 1e-12).sum() + 1) / (DRAWS + 1))


def by_year(
    days: Sequence[Day], value: Callable[[Day], float] = lambda d: d.ships
) -> dict[int, Average]:
    years = sorted({int(d.day[:4]) for d in usable(days)})
    return {y: average([value(d) for d in usable(days, f"{y}", f"{y + 1}")]) for y in years}


def gauge(days: Sequence[Day], known: Sequence[Official]) -> Gauge:
    """Fits the official yearly transits to the yearly mean of ships seen in the lakes."""
    means = by_year(days)
    pairs = [
        (means[int(o.period)].mean, o.a_day)
        for o in known
        if len(o.period) == 4 and int(o.period) in means
    ]
    if len(pairs) < 4:
        raise ValueError("a gauge needs at least four years with official figures")
    x, y = np.array(pairs).T
    slope, base = np.polyfit(x, y, 1)
    misses = []
    for k in range(len(x)):
        rest = np.arange(len(x)) != k
        s, b = np.polyfit(x[rest], y[rest], 1)
        misses.append(y[k] - (b + s * x[k]))
    return Gauge(
        float(base),
        float(slope),
        float(np.corrcoef(x, y)[0, 1]),
        float(np.sqrt(np.mean(np.square(misses)))),
    )


def latest(days: Sequence[Day], back: int = 6) -> dict[str, object]:
    """The last day that can be counted, beside the ones before it, for whoever wants one number."""
    good = usable(days)
    if not good:
        raise ValueError("no day can be counted")
    last, before = good[-1], good[-1 - back : -1]
    return {
        "day": last.day,
        "time": last.time,
        "ships": last.ships,
        "giants": last.giants,
        "mean_before": round(sum(d.ships for d in before) / len(before), 1) if before else None,
        "days_before": len(before),
    }
