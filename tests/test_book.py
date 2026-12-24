from __future__ import annotations

from marsa import book
from marsa.count import Day, Ship


def day(name: str, ships: int = 1) -> Day:
    return Day(name, f"{name}T08:42:00Z", "S2A", 1.0, 0.01, 0.1, ships > 0, ships, 0)


def test_the_record_comes_back_as_it_was_written(tmp_path) -> None:
    ship = Ship("2020-01-05", 32.5, 29.9, 230, 145, 0.98)
    book.add("lakes", [(day("2020-01-05"), [ship])], tmp_path)
    assert book.days("lakes", tmp_path) == [day("2020-01-05")]
    assert book.ships("lakes", tmp_path) == [ship]


def test_a_day_counted_again_replaces_the_old_count(tmp_path) -> None:
    old = [
        Ship("2020-01-05", 32.5, 29.9, 230, 145, 0.98),
        Ship("2020-01-05", 32.6, 29.8, 90, 1, 0.6),
    ]
    book.add("lakes", [(day("2020-01-05", 2), old), (day("2020-01-10", 0), [])], tmp_path)
    book.add("lakes", [(day("2020-01-05", 1), old[:1])], tmp_path)
    assert [(d.day, d.ships) for d in book.days("lakes", tmp_path)] == [
        ("2020-01-05", 1),
        ("2020-01-10", 0),
    ]
    assert book.ships("lakes", tmp_path) == old[:1]


def test_an_area_without_a_record_is_empty(tmp_path) -> None:
    assert book.days("lakes", tmp_path) == []
    assert book.ships("lakes", tmp_path) == []
