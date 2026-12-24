"""Cuts the page's pictures out of the satellite archive and writes them to site/pictures/.

They change only when the page does, so this runs by hand:

python tools/pictures.py
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageDraw, ImageFont
from rasterio.windows import from_bounds

from marsa import detect, judge, scenes
from marsa.areas import LAKES, PIXEL
from marsa.count import open_water

OUT = Path(__file__).resolve().parent.parent / "site" / "pictures"
Box = tuple[int, int, int, int]
SUEZ: Box = (446_000, 3_291_000, 482_000, 3_311_250)
HELD: Box = (439_100, 3_358_000, 442_300, 3_361_200)
HOW: Box = (440_100, 3_354_250, 444_900, 3_357_850)
HELD_DAYS = (
    "2021-04-03",
    "2021-04-08",
    "2021-04-13",
    "2021-04-28",
    "2021-05-03",
    "2021-05-08",
    "2021-05-13",
    "2021-05-18",
    "2021-05-23",
    "2021-05-28",
    "2021-06-02",
    "2021-06-07",
    "2021-06-12",
    "2021-06-17",
    "2021-06-22",
    "2021-06-27",
    "2021-07-02",
    "2021-07-07",
    "2021-07-12",
)
MAGENTA = (165, 36, 111)


def colour(day: str, box: Box, tiles: tuple[str, ...]) -> Image.Image:
    """The archive's own true-colour picture, not retouched."""
    entries = scenes.items(LAKES, day, day) if tiles == LAKES.tiles else _both(day)
    best: dict[str, scenes.Entry] = {}
    for item in entries:
        tile = item["properties"]["grid:code"]
        version = item["properties"].get("s2:processing_baseline") or ""
        old = best.get(tile)
        if old is None or version > (old["properties"].get("s2:processing_baseline") or ""):
            best[tile] = item
    picture: np.ndarray | None = None
    with rasterio.Env(**scenes.OPTIONS):
        for item in best.values():
            with rasterio.open(item["assets"]["visual"]["href"]) as source:
                window = from_bounds(*box, source.transform)
                part = source.read(window=window, boundless=True, fill_value=0)
            picture = part if picture is None else np.where(picture == 0, part, picture)
    if picture is None:
        raise SystemExit(f"The archive has no picture of {day}.")
    return Image.fromarray(picture.transpose(1, 2, 0))


def _both(day: str) -> list[scenes.Entry]:
    from marsa.areas import ANCHORAGE

    return list(scenes.items(ANCHORAGE, day, day))


def save(picture: Image.Image, name: str, quality: int = 90) -> None:
    data = BytesIO()
    picture.save(data, "WEBP", quality=quality, method=6)
    (OUT / f"{name}.webp").write_bytes(data.getvalue())
    print(f"{name}  {picture.size}  {len(data.getvalue()) // 1024} kB")


def how(day: str) -> None:
    """The same water three times: in colour, in infrared, and with the program's opinion."""
    save(colour(day, HOW, LAKES.tiles), "how-colour", 92)
    (scene,) = scenes.choose(scenes.items(LAKES, day, day), LAKES)
    water, clear = open_water(LAKES)
    view = scenes.eight_bit(scenes.read(scene.near_infrared.values(), LAKES), water)
    left, top = (HOW[0] - LAKES.box[0]) // PIXEL, (LAKES.box[3] - HOW[3]) // PIXEL
    right, bottom = left + (HOW[2] - HOW[0]) // PIXEL, top + (HOW[3] - HOW[1]) // PIXEL
    part = view[top:bottom, left:right].astype(float)
    grey = Image.fromarray(np.uint8(np.clip(part * 1.7, 0, 255)))
    save(grey, "how-infrared", 92)
    found = detect.marks(view, water, clear)
    chance = judge.ship_probability(detect.chips(view, found))
    scale = 2
    # Dark on light, as on a chart.
    canvas = Image.fromarray(np.uint8(255 - np.clip((part - 12) * 1.15, 0, 235))).convert("RGB")
    canvas = canvas.resize((grey.width * scale, grey.height * scale), Image.Resampling.LANCZOS)
    pen = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(22)
    for mark, sure in zip(found, chance, strict=True):
        x, y = (mark.x - left) * scale, (mark.y - top) * scale
        if not (0 < x < canvas.width and 0 < y < canvas.height):
            continue
        r = max(20, mark.length / PIXEL * scale * 0.72)
        if sure > 0.5:
            pen.ellipse((x - r, y - r, x + r, y + r), outline=MAGENTA, width=4)
            pen.text((x + r + 6, y - 14), f"{mark.length:.0f} m", MAGENTA, font)
        else:
            pen.line((x - 9, y - 9, x + 9, y + 9), (60, 70, 78), 3)
            pen.line((x - 9, y + 9, x + 9, y - 9), (60, 70, 78), 3)
    save(canvas, "how-marks", 90)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    how("2025-11-13")
    for day in HELD_DAYS:
        save(colour(day, HELD, LAKES.tiles), f"held-{day}", 94)
    for day in ("2021-03-19", "2021-03-29"):
        wide = colour(day, SUEZ, ("36RVT", "36RVU"))
        for size in (1400, 2400, 3600):
            view = wide.resize((size, round(size * wide.height / wide.width)))
            save(view, f"suez-{day}-{size}")
        save(wide.crop((0, 0, 1900, wide.height)).resize((1000, 1066)), f"suez-{day}-tall")


if __name__ == "__main__":
    main()
