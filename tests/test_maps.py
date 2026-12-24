from __future__ import annotations

import pytest

from marsa import maps


# Corners of the two areas and a far point, projected with PROJ (EPSG:32636).
@pytest.mark.parametrize(
    ("east", "north", "longitude", "latitude"),
    [
        (446_000, 3_262_000, 32.44296181, 29.48634825),
        (474_000, 3_314_000, 32.73054165, 29.95653840),
        (431_000, 3_370_000, 32.28125607, 30.46019610),
        (700_000, 2_700_000, 34.97224958, 24.40058099),
    ],
)
def test_degrees_and_back(east, north, longitude, latitude) -> None:
    assert maps.degrees(east, north) == pytest.approx((longitude, latitude), abs=1e-7)
    assert maps.metres(longitude, latitude) == pytest.approx((east, north), abs=0.01)
