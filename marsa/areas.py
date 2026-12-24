"""The two stretches of water that are counted, on the satellite's own 10 metre grid."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PIXEL = 10  # metres
CRS = "EPSG:32636"


@dataclass(frozen=True)
class Area:
    name: str
    title: str
    title_ar: str
    # West, south, east and north in metres, UTM zone 36 north.
    box: tuple[int, int, int, int]
    tiles: tuple[str, ...]
    # Pixels kept clear of the shore, where piers and shallow water shine.
    shore: int

    @property
    def shape(self) -> tuple[int, int]:
        west, south, east, north = self.box
        return (north - south) // PIXEL, (east - west) // PIXEL

    def water(self) -> np.ndarray:
        """Open water in the median of ten clear days, true where ships can float."""
        with np.load(HERE / "masks" / f"{self.name}.npz") as z:
            return np.unpackbits(z["water"], axis=1)[:, : self.shape[1]].astype(bool)

    def metres(self, x: float, y: float) -> tuple[float, float]:
        """Pixel coordinates to metres east and north."""
        return self.box[0] + (x + 0.5) * PIXEL, self.box[3] - (y + 0.5) * PIXEL


ANCHORAGE = Area(
    name="anchorage",
    title="Suez anchorage",
    title_ar="مخطاف السويس",
    box=(446_000, 3_262_000, 474_000, 3_314_000),
    tiles=("36RVT", "36RVU"),
    shore=25,
)
LAKES = Area(
    name="lakes",
    title="Bitter Lakes",
    title_ar="البحيرات المُرّة",
    box=(431_000, 3_339_000, 462_000, 3_370_000),
    tiles=("36RVU",),
    shore=6,
)
AREAS = {a.name: a for a in (ANCHORAGE, LAKES)}
