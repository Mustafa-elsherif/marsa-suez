"""Metres on the UTM grid of zone 36 north to longitude and latitude, and back.

Kruger's series to the third order, which is exact to a millimetre inside the zone. The
satellite's pictures come on this grid, and one formula is not worth a projection library.
"""

from __future__ import annotations

from math import asin, atan2, atanh, cos, cosh, radians, sin, sinh
from math import degrees as _deg

FLATTENING = 1 / 298.257223563
RADIUS = 6_378_137.0
SCALE = 0.9996
EAST = 500_000.0
MERIDIAN = 33.0  # degrees east, the middle of zone 36

_n = FLATTENING / (2 - FLATTENING)
_A = RADIUS / (1 + _n) * (1 + _n**2 / 4 + _n**4 / 64)
_ALPHA = (
    _n / 2 - 2 * _n**2 / 3 + 5 * _n**3 / 16,
    13 * _n**2 / 48 - 3 * _n**3 / 5,
    61 * _n**3 / 240,
)
_BETA = (
    _n / 2 - 2 * _n**2 / 3 + 37 * _n**3 / 96,
    _n**2 / 48 + _n**3 / 15,
    17 * _n**3 / 480,
)
_DELTA = (
    2 * _n - 2 * _n**2 / 3 - 2 * _n**3,
    7 * _n**2 / 3 - 8 * _n**3 / 5,
    56 * _n**3 / 15,
)


def metres(longitude: float, latitude: float) -> tuple[float, float]:
    """Degrees to metres east and north."""
    phi, lam = radians(latitude), radians(longitude - MERIDIAN)
    e = 2 * _n**0.5 / (1 + _n)
    t = sinh(atanh(sin(phi)) - e * atanh(e * sin(phi)))
    xi, eta = atan2(t, cos(lam)), atanh(sin(lam) / (1 + t * t) ** 0.5)
    east, north = eta, xi
    for j, a in enumerate(_ALPHA, 1):
        east += a * cos(2 * j * xi) * sinh(2 * j * eta)
        north += a * sin(2 * j * xi) * cosh(2 * j * eta)
    return EAST + SCALE * _A * east, SCALE * _A * north


def degrees(east: float, north: float) -> tuple[float, float]:
    """Metres east and north to longitude and latitude."""
    xi, eta = north / (SCALE * _A), (east - EAST) / (SCALE * _A)
    x, y = xi, eta
    for j, b in enumerate(_BETA, 1):
        x -= b * sin(2 * j * xi) * cosh(2 * j * eta)
        y -= b * cos(2 * j * xi) * sinh(2 * j * eta)
    chi = asin(sin(x) / cosh(y))
    phi = chi + sum(d * sin(2 * j * chi) for j, d in enumerate(_DELTA, 1))
    return MERIDIAN + _deg(atan2(sinh(y), cos(x))), _deg(phi)
