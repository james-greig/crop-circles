"""British National Grid references (e.g. "SU 633202") to WGS84 latitude/longitude.

Uses the Ordnance Survey's transverse Mercator formulae (OSGB36, Airy 1830)
and a 7-parameter Helmert transform to WGS84, which is accurate to about 5 m:
far finer than the 100 m squares most crop-circle grid refs give.
"""

import math
import re

# Airy 1830 ellipsoid and National Grid projection
A, B = 6377563.396, 6356256.909
F0 = 0.9996012717
LAT0, LON0 = math.radians(49), math.radians(-2)
N0, E0 = -100000, 400000
E2 = 1 - (B * B) / (A * A)
N = (A - B) / (A + B)

# GRS80 / WGS84
A84, B84 = 6378137.0, 6356752.3141
E2_84 = 1 - (B84 * B84) / (A84 * A84)

# OSGB36 -> WGS84 Helmert parameters
TX, TY, TZ = 446.448, -125.157, 542.060
S = -20.4894e-6
RX, RY, RZ = (math.radians(v / 3600) for v in (0.1502, 0.2470, 0.8421))

GRID_RE = re.compile(r"^\s*([A-HJ-Z])([A-HJ-Z])\s*(\d+)\s*(\d*)\s*$", re.I)


def parse(ref):
    """Grid ref -> (easting, northing, precision_m) at the centre of the square.

    Returns None if it is not a two-letter GB grid ref with an even number of
    digits.
    """
    m = GRID_RE.match(ref or "")
    if not m:
        return None
    l1 = ord(m.group(1).upper()) - ord("A")
    l2 = ord(m.group(2).upper()) - ord("A")
    if l1 > 7:
        l1 -= 1                     # the grid skips "I"
    if l2 > 7:
        l2 -= 1
    e100 = ((l1 - 2) % 5) * 5 + (l2 % 5)
    n100 = (19 - (l1 // 5) * 5) - (l2 // 5)
    if not (0 <= e100 <= 7 and 0 <= n100 <= 12):
        return None
    digits = m.group(3) + m.group(4)
    if m.group(4) and len(m.group(3)) != len(m.group(4)):
        return None
    if len(digits) % 2 or not 2 <= len(digits) <= 10:
        return None
    half = len(digits) // 2
    precision = 10 ** (5 - half)                    # size of the square in metres
    e = e100 * 100000 + int(digits[:half]) * precision + precision / 2
    n = n100 * 100000 + int(digits[half:]) * precision + precision / 2
    return e, n, precision


def _meridional_arc(lat):
    d, s = lat - LAT0, lat + LAT0
    return B * F0 * (
        (1 + N + 1.25 * N**2 + 1.25 * N**3) * d
        - (3 * N + 3 * N**2 + 2.625 * N**3) * math.sin(d) * math.cos(s)
        + (1.875 * N**2 + 1.875 * N**3) * math.sin(2 * d) * math.cos(2 * s)
        - (35 / 24) * N**3 * math.sin(3 * d) * math.cos(3 * s)
    )


def en_to_osgb36(e, n):
    """Easting/northing -> OSGB36 (lat, lon) in degrees."""
    lat, M = LAT0, 0.0
    while True:
        lat = (n - N0 - M) / (A * F0) + lat
        M = _meridional_arc(lat)
        if abs(n - N0 - M) < 1e-5:
            break
    sin, cos, tan = math.sin(lat), math.cos(lat), math.tan(lat)
    nu = A * F0 / math.sqrt(1 - E2 * sin * sin)
    rho = A * F0 * (1 - E2) / (1 - E2 * sin * sin) ** 1.5
    eta2 = nu / rho - 1
    sec = 1 / cos
    VII = tan / (2 * rho * nu)
    VIII = tan / (24 * rho * nu**3) * (5 + 3 * tan**2 + eta2 - 9 * tan**2 * eta2)
    IX = tan / (720 * rho * nu**5) * (61 + 90 * tan**2 + 45 * tan**4)
    X = sec / nu
    XI = sec / (6 * nu**3) * (nu / rho + 2 * tan**2)
    XII = sec / (120 * nu**5) * (5 + 28 * tan**2 + 24 * tan**4)
    XIIA = sec / (5040 * nu**7) * (61 + 662 * tan**2 + 1320 * tan**4 + 720 * tan**6)
    de = e - E0
    lat = lat - VII * de**2 + VIII * de**4 - IX * de**6
    lon = LON0 + X * de - XI * de**3 + XII * de**5 - XIIA * de**7
    return math.degrees(lat), math.degrees(lon)


def osgb36_to_wgs84(lat, lon):
    lat, lon = math.radians(lat), math.radians(lon)
    sin = math.sin(lat)
    nu = A / math.sqrt(1 - E2 * sin * sin)
    x = nu * math.cos(lat) * math.cos(lon)
    y = nu * math.cos(lat) * math.sin(lon)
    z = (1 - E2) * nu * sin
    x2 = TX + (1 + S) * x - RZ * y + RY * z
    y2 = TY + RZ * x + (1 + S) * y - RX * z
    z2 = TZ - RY * x + RX * y + (1 + S) * z
    p = math.hypot(x2, y2)
    lat2 = math.atan2(z2, p * (1 - E2_84))
    for _ in range(10):
        nu2 = A84 / math.sqrt(1 - E2_84 * math.sin(lat2) ** 2)
        lat2 = math.atan2(z2 + E2_84 * nu2 * math.sin(lat2), p)
    return math.degrees(lat2), math.degrees(math.atan2(y2, x2))


def wgs84_to_osgb36(lat, lon):
    """WGS84 (lat, lon) -> OSGB36 (lat, lon), by the inverse of the Helmert transform above."""
    lat, lon = math.radians(lat), math.radians(lon)
    sin = math.sin(lat)
    nu = A84 / math.sqrt(1 - E2_84 * sin * sin)
    x = nu * math.cos(lat) * math.cos(lon)
    y = nu * math.cos(lat) * math.sin(lon)
    z = (1 - E2_84) * nu * sin
    x, y, z = x - TX, y - TY, z - TZ
    x2 = (1 - S) * x + RZ * y - RY * z
    y2 = -RZ * x + (1 - S) * y + RX * z
    z2 = RY * x - RX * y + (1 - S) * z
    p = math.hypot(x2, y2)
    lat2 = math.atan2(z2, p * (1 - E2))
    for _ in range(10):
        nu2 = A / math.sqrt(1 - E2 * math.sin(lat2) ** 2)
        lat2 = math.atan2(z2 + E2 * nu2 * math.sin(lat2), p)
    return math.degrees(lat2), math.degrees(math.atan2(y2, x2))


def osgb36_to_en(lat, lon):
    """OSGB36 (lat, lon) -> (easting, northing) in metres (OS transverse Mercator)."""
    lat, lon = math.radians(lat), math.radians(lon)
    sin, cos, tan = math.sin(lat), math.cos(lat), math.tan(lat)
    nu = A * F0 / math.sqrt(1 - E2 * sin * sin)
    rho = A * F0 * (1 - E2) / (1 - E2 * sin * sin) ** 1.5
    eta2 = nu / rho - 1
    M = _meridional_arc(lat)
    I = M + N0
    II = nu / 2 * sin * cos
    III = nu / 24 * sin * cos**3 * (5 - tan**2 + 9 * eta2)
    IIIA = nu / 720 * sin * cos**5 * (61 - 58 * tan**2 + tan**4)
    IV = nu * cos
    V = nu / 6 * cos**3 * (nu / rho - tan**2)
    VI = nu / 120 * cos**5 * (5 - 18 * tan**2 + tan**4 + 14 * eta2 - 58 * tan**2 * eta2)
    dl = lon - LON0
    n = I + II * dl**2 + III * dl**4 + IIIA * dl**6
    e = E0 + IV * dl + V * dl**3 + VI * dl**5
    return e, n


def wgs84_to_en(lat, lon):
    """WGS84 (lat, lon) -> British National Grid (easting, northing), accurate to about 5 m."""
    return osgb36_to_en(*wgs84_to_osgb36(lat, lon))


def square(e, n, size=10000):
    """The National Grid square holding (e, n): size 100000 -> "SU", 10000 -> "SU14", 1000 -> "SU1243".

    None outside the grid's lettered squares.
    """
    e100, n100 = int(e // 100000), int(n // 100000)
    if not (0 <= e100 <= 6 and 0 <= n100 <= 12):
        return None
    l1 = (19 - n100) // 5 * 5 + (e100 + 10) // 5
    l2 = (19 - n100) * 5 % 25 + e100 % 5
    letters = "".join(chr(ord("A") + (x + 1 if x > 7 else x)) for x in (l1, l2))
    if size >= 100000:
        return letters
    digits = len(str(100000 // size)) - 1
    return f"{letters}{int(e % 100000 // size):0{digits}d}{int(n % 100000 // size):0{digits}d}"


def to_wgs84(ref):
    """Grid ref -> (lat, lon, precision_m) in WGS84, or None."""
    parsed = parse(ref)
    if not parsed:
        return None
    e, n, precision = parsed
    lat, lon = osgb36_to_wgs84(*en_to_osgb36(e, n))
    return round(lat, 6), round(lon, 6), precision
