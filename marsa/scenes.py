"""Finds Sentinel-2 pictures in the open archive and reads the part that is needed."""

from __future__ import annotations

import json
import time
import urllib.request
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import rasterio
from rasterio.windows import from_bounds

from marsa.areas import Area

SEARCH = "https://earth-search.aws.element84.com/v1/search"
COLLECTION = "sentinel-2-l2a"
Entry = dict[str, Any]
# What reading a file over HTTP needs: no directory listings, and patience.
OPTIONS = {
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "GDAL_HTTP_MAX_RETRY": "6",
    "GDAL_HTTP_RETRY_DELAY": "2",
    "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
}


@dataclass
class Scene:
    """One day's picture of an area, from one or two tiles of the same pass."""

    day: str
    time: str
    satellite: str
    near_infrared: dict[str, str] = field(default_factory=dict)
    classes: dict[str, str] = field(default_factory=dict)


def _ask(body: Entry) -> Entry:
    request = urllib.request.Request(
        SEARCH, json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=90) as answer:
                page: Entry = json.load(answer)
                return page
        except OSError:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    raise AssertionError("unreachable")


def items(area: Area, start: str, end: str) -> Iterable[Entry]:
    """Every archive entry whose tile belongs to the area, page by page."""
    body: Entry | None = {
        "collections": [COLLECTION],
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
        "query": {"grid:code": {"in": [f"MGRS-{t}" for t in area.tiles]}},
        "limit": 200,
    }
    while body:
        page = _ask(body)
        yield from page["features"]
        body = next((link["body"] for link in page["links"] if link["rel"] == "next"), None)


def choose(features: Iterable[Entry], area: Area) -> list[Scene]:
    """One scene a day. Of two versions of a tile the newer processing is used."""
    best: dict[tuple[str, str], tuple[str, Entry]] = {}
    for item in features:
        info, assets = item["properties"], item["assets"]
        # Some early entries point to files behind a payment wall.
        if not all(assets[k]["href"].startswith("https://") for k in ("nir", "scl")):
            continue
        key = info["datetime"][:10], info["grid:code"].removeprefix("MGRS-")
        version = info.get("s2:processing_baseline") or "00.00"
        if key not in best or version > best[key][0]:
            best[key] = (version, item)
    days: dict[str, Scene] = {}
    for (day, tile), (_, item) in sorted(best.items()):
        scene = days.setdefault(
            day, Scene(day, item["properties"]["datetime"][:19] + "Z", item["id"][:3])
        )
        scene.near_infrared[tile] = item["assets"]["nir"]["href"]
        scene.classes[tile] = item["assets"]["scl"]["href"]
    return [s for s in days.values() if set(s.near_infrared) == set(area.tiles)]


def read(urls: Iterable[str], area: Area) -> np.ndarray:
    """The area's window of each tile, laid over one another. Zero means no data."""
    picture: np.ndarray | None = None
    with rasterio.Env(**OPTIONS):
        for url in urls:
            with rasterio.open(url) as source:
                window = from_bounds(*area.box, source.transform)
                part = source.read(1, window=window, boundless=True, fill_value=0)
            picture = part if picture is None else np.where(picture == 0, part, picture)
    if picture is None:
        raise ValueError("a scene needs at least one tile")
    return picture


def eight_bit(reflectance: np.ndarray, water: np.ndarray) -> np.ndarray:
    """Near-infrared as 1 to 255 in steps of 0.0008, zero on land and outside the picture.

    Open water lies near 25 and most hulls and decks above 100, so nothing is lost that
    tells them apart.
    """
    scaled = np.clip(np.rint(reflectance / 8), 1, 255).astype(np.uint8)
    return np.where((reflectance > 0) & water, scaled, 0).astype(np.uint8)
