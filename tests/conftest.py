from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from scipy import ndimage

from marsa import detect

PICTURES = Path(__file__).parent / "pictures"


def draw(
    canvas: np.ndarray, x: float, y: float, length: float, width: float, heading: float, light: int
) -> None:
    """Paints a bar given in pixels, with soft edges as a camera would show them."""
    fine = 5
    rows, cols = canvas.shape
    sub = (np.arange(rows * fine) + 0.5) / fine - 0.5
    subx = (np.arange(cols * fine) + 0.5) / fine - 0.5
    yy, xx = np.meshgrid(sub, subx, indexing="ij")
    a = np.radians(heading)
    along = (xx - x) * np.sin(a) - (yy - y) * np.cos(a)
    across = (xx - x) * np.cos(a) + (yy - y) * np.sin(a)
    inside = (np.abs(along) <= length / 2) & (np.abs(across) <= width / 2)
    cover = inside.reshape(rows, fine, cols, fine).mean((1, 3))
    canvas[:] = np.clip(canvas + cover * light, 1, 255).astype(np.uint8)


@pytest.fixture
def sea() -> np.ndarray:
    """A calm, dark sea with the camera's own noise."""
    noise = np.random.default_rng(1).normal(24, 1.2, (256, 256))
    return np.clip(np.rint(noise), 1, 255).astype(np.uint8)


@pytest.fixture
def water() -> np.ndarray:
    return np.ones((256, 256), bool)


def picture(name: str) -> np.ndarray:
    return np.asarray(Image.open(PICTURES / name))


def ships_in(name: str) -> tuple[np.ndarray, list[detect.Mark]]:
    """A real picture and the marks on it, away from the shore as the areas do it."""
    view = picture(name)
    return view, detect.marks(view, view > 0, ndimage.binary_erosion(view > 0, iterations=6))


def ever_given() -> tuple[np.ndarray, detect.Mark]:
    """The Great Bitter Lake on 13 April 2021, and the ship that was held there."""
    view, found = ships_in("ever-given-2021-04-13.png")
    return view, max(found, key=lambda m: m.length)
