from __future__ import annotations

from typing import Any

import numpy as np

from marsa import scenes
from marsa.areas import ANCHORAGE, LAKES


def item(day: str, tile: str, version: str = "05.00", wall: bool = False) -> dict[str, Any]:
    start = "s3://paid/" if wall else "https://open/"
    return {
        "id": f"S2B_{tile}_{day}_{version}",
        "properties": {
            "datetime": f"{day}T08:42:11.024000Z",
            "grid:code": f"MGRS-{tile}",
            "s2:processing_baseline": version,
        },
        "assets": {k: {"href": f"{start}{day}/{tile}/{version}/{k}"} for k in ("nir", "scl")},
    }


def test_the_newer_processing_of_a_tile_is_used() -> None:
    old, new = item("2020-05-01", "36RVU", "02.14"), item("2020-05-01", "36RVU", "05.00")
    for order in ([old, new], [new, old]):
        (scene,) = scenes.choose(order, LAKES)
        assert "05.00" in scene.near_infrared["36RVU"]
        assert scene.satellite == "S2B"
        assert scene.time == "2020-05-01T08:42:11Z"


def test_a_day_needs_all_tiles_of_the_area() -> None:
    whole = [item("2020-05-01", "36RVT"), item("2020-05-01", "36RVU")]
    half = [item("2020-05-06", "36RVT")]
    assert [s.day for s in scenes.choose(whole + half, ANCHORAGE)] == ["2020-05-01"]


def test_files_behind_a_payment_wall_are_skipped() -> None:
    assert scenes.choose([item("2017-01-01", "36RVU", wall=True)], LAKES) == []


def test_eight_bit_keeps_zero_for_land_and_for_no_data() -> None:
    reflectance = np.array([[0, 3, 200], [900, 5000, 200]], np.int16)
    water = np.array([[True, True, True], [True, True, False]])
    assert scenes.eight_bit(reflectance, water).tolist() == [[0, 1, 25], [112, 255, 0]]


def test_the_search_follows_the_pages(monkeypatch) -> None:
    pages = [
        {"features": [1, 2], "links": [{"rel": "next", "body": {"token": "b"}}]},
        {"features": [3], "links": [{"rel": "self"}]},
    ]
    asked = []

    def answer(body: dict[str, Any]) -> dict[str, Any]:
        asked.append(body)
        return pages[len(asked) - 1]

    monkeypatch.setattr(scenes, "_ask", answer)
    assert list(scenes.items(LAKES, "2020-01-01", "2020-02-01")) == [1, 2, 3]
    assert asked[0]["query"] == {"grid:code": {"in": ["MGRS-36RVU"]}}
    assert asked[1] == {"token": "b"}
