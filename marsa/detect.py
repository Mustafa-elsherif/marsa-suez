"""Finds bright things on dark water and measures them.

Water absorbs near-infrared light, steel and paint send it back. A hull is therefore a small
bright bar on an even background, and a bar has a centre, a length, a width and a heading.
Clouds, foam and piers are bright as well; the judge in judge.py tells them apart.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage

from marsa.areas import PIXEL

BLOCK = 32  # pixels to a side of the squares whose median is the local background
CHIP = 48  # pixels to a side of the cut-out that the judge sees
SHORTEST = 55.0  # metres; smaller marks are boats, foam or noise
EIGHT = np.ones((3, 3), dtype=int)
HULL = 0.35  # share of a patch's brightness above which a pixel is hull and not wake


@dataclass(frozen=True)
class Mark:
    x: float  # pixels from the west edge
    y: float  # pixels from the north edge
    length: float  # metres
    width: float  # metres
    heading: float  # degrees clockwise from north, 0 to 180: bow and stern look alike
    pixels: int


def background(picture: np.ndarray, water: np.ndarray) -> tuple[np.ndarray, np.ndarray] | None:
    """Median and spread of open water around every pixel, or None for a picture without any."""
    rows, cols = picture.shape
    high, wide = -(-rows // BLOCK), -(-cols // BLOCK)
    padded = np.full((high * BLOCK, wide * BLOCK), 255, np.uint8)
    usable = water & (picture > 0) & (picture < 255)
    padded[:rows, :cols] = np.where(usable, picture, 255)
    blocks = padded.reshape(high, BLOCK, wide, BLOCK).transpose(0, 2, 1, 3)
    blocks = np.sort(blocks.reshape(high, wide, -1), axis=-1)
    count = (blocks < 255).sum(-1)

    def quantile(share: float) -> np.ndarray:
        at = (count * share).astype(int).clip(0, BLOCK * BLOCK - 1)
        return np.asarray(np.take_along_axis(blocks, at[..., None], -1)[..., 0], np.float32)

    low, middle, top = quantile(0.16), quantile(0.5), quantile(0.84)
    empty = count < 0.12 * BLOCK * BLOCK
    if empty.all():
        return None
    # A block without water borrows from its nearest neighbour that has some.
    near = ndimage.distance_transform_edt(empty, return_distances=False, return_indices=True)
    middle = ndimage.median_filter(middle[tuple(near)], 3)
    spread = ndimage.median_filter(((top - low) / 2)[tuple(near)], 3)

    def stretch(coarse: np.ndarray) -> np.ndarray:
        fine = ndimage.zoom(coarse, BLOCK, order=1, grid_mode=True, mode="nearest")
        return np.asarray(fine[:rows, :cols])

    return stretch(middle), stretch(np.maximum(spread, 0.8))


def measure(rows: np.ndarray, cols: np.ndarray, weight: np.ndarray) -> tuple[float, ...]:
    """Centre, length, width and heading of a bright patch from its moments.

    A uniform bar of length L has variance L²/12 along its axis, whatever way it points.
    """
    weight = weight / weight.sum()
    cy, cx = float((rows * weight).sum()), float((cols * weight).sum())
    dy, dx = rows - cy, cols - cx
    sxx, syy, sxy = ((weight * a).sum() for a in (dx * dx, dy * dy, dx * dy))
    values, vectors = np.linalg.eigh(np.array([[sxx, sxy], [sxy, syy]]))
    width, length = (float(np.sqrt(12 * max(v, 0.0))) * PIXEL for v in values)
    east, south = vectors[:, 1]
    heading = float(np.degrees(np.arctan2(east, -south)) % 180)
    return cx, cy, length, width, heading


def hull(patch: np.ndarray, above: np.ndarray) -> np.ndarray:
    """The solid part of a patch. A ship under way drags a wake that is fainter than she is.

    A dark deck can lie between a bright bow and a bright bridge, so parts that are up to
    five pixels apart belong together.
    """
    strong = min(float(np.percentile(above[patch], 90)), 150.0)
    core = patch & (above > HULL * strong)
    around = np.pad(core, 3)
    joined = ndimage.binary_closing(around, EIGHT, iterations=3)[3:-3, 3:-3] & patch
    parts, count = ndimage.label(joined | core, EIGHT)
    if count > 1:
        light = ndimage.sum_labels(above * core, parts, np.arange(1, count + 1))
        core &= parts == 1 + int(np.argmax(light))
    return np.asarray(core)


def marks(
    picture: np.ndarray,
    water: np.ndarray,
    open_water: np.ndarray,
    ground: tuple[np.ndarray, np.ndarray] | None = None,
) -> list[Mark]:
    """Bright patches on the open water that could be ships."""
    ground = ground or background(picture, water)
    if ground is None:
        return []
    above = picture - ground[0]
    clear = above / ground[1]
    # A patch starts where it is certain and grows while it still stands out.
    loose = (clear > 5) & (above > 7) & open_water
    certain = loose & (clear > 10) & (above > 14)
    labels, _ = ndimage.label(loose, EIGHT)
    seeded = set(np.unique(labels[certain])) - {0}
    found = []
    for number, box in enumerate(ndimage.find_objects(labels), 1):
        if number not in seeded:
            continue
        patch = labels[box] == number
        pixels = int(patch.sum())
        if pixels < 8:
            continue
        core = hull(patch, above[box])
        rows, cols = np.nonzero(core)
        weight = np.clip(above[box][core], 0, 120)
        cx, cy, length, width, heading = measure(rows, cols, weight)
        if length >= SHORTEST:
            left, top = box[1].start, box[0].start
            found.append(Mark(left + cx, top + cy, length, width, heading, pixels))
    return found


def chips(picture: np.ndarray, found: list[Mark]) -> np.ndarray:
    """A square cut-out around every mark, zero where the picture ends."""
    half = CHIP // 2
    padded = np.pad(picture, half)
    out = np.zeros((len(found), CHIP, CHIP), np.uint8)
    for k, mark in enumerate(found):
        x, y = round(mark.x), round(mark.y)
        out[k] = padded[y : y + CHIP, x : x + CHIP]
    return out


def cloudy(classes: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """Clouds and their shadows from the archive's 20 metre classification.

    It often calls a bright ship a cloud, so patches smaller than 3.6 hectares are ignored:
    the largest container ship covers 2.4.
    """
    cloud = np.isin(classes, (3, 8, 9, 10))
    labels, count = ndimage.label(cloud, EIGHT)
    if count:
        large = np.bincount(labels.ravel()) >= 90
        large[0] = False
        cloud = ndimage.binary_dilation(large[labels], iterations=8)
    return np.kron(cloud, np.ones((2, 2), bool))[: shape[0], : shape[1]]
