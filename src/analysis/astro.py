"""Dates of solstices, equinoxes, new moons and full moons (offline).

Formulas from Jean Meeus, Astronomical Algorithms (2nd ed., 1998):
chapter 27 for equinoxes and solstices (accurate to about a minute for
years 1000-3000) and chapter 49 for moon phases, with the main periodic
terms (accurate to well under an hour). Times are in Terrestrial Time,
which differs from UTC by about a minute in this period: far less than the
one-day windows the date tests use.
"""

import math
from datetime import datetime, timedelta

JD_UNIX = 2440587.5     # 1970-01-01 00:00 UTC

SEASON_JDE0 = {   # March equinox, June solstice, September equinox, December solstice
    "march_equinox": (2451623.80984, 365242.37404, 0.05169, -0.00411, -0.00057),
    "june_solstice": (2451716.56767, 365241.62603, 0.00325, 0.00888, -0.00030),
    "september_equinox": (2451810.21715, 365242.01767, -0.11575, 0.00337, 0.00078),
    "december_solstice": (2451900.05952, 365242.74049, -0.06223, -0.00823, 0.00032),
}
SEASON_TERMS = [
    (485, 324.96, 1934.136), (203, 337.23, 32964.467), (199, 342.08, 20.186),
    (182, 27.85, 445267.112), (156, 73.14, 45036.886), (136, 171.52, 22518.443),
    (77, 222.54, 65928.934), (74, 296.72, 3034.906), (70, 243.58, 9037.513),
    (58, 119.81, 33718.147), (52, 297.17, 150.678), (50, 21.02, 2281.226),
    (45, 247.54, 29929.562), (44, 325.15, 31555.956), (29, 60.93, 4443.417),
    (18, 155.12, 67555.328), (17, 288.79, 4562.452), (16, 198.04, 62894.029),
    (14, 199.76, 31436.921), (12, 95.39, 14577.848), (12, 287.11, 31931.756),
    (12, 320.81, 34777.259), (9, 227.73, 1222.114), (8, 15.45, 16859.074),
]


def jd_to_datetime(jd):
    return datetime(1970, 1, 1) + timedelta(days=jd - JD_UNIX)


def season(year, name):
    """Instant (datetime, TT) of an equinox or solstice in a year."""
    a0, a1, a2, a3, a4 = SEASON_JDE0[name]
    y = (year - 2000) / 1000
    jde0 = a0 + a1 * y + a2 * y ** 2 + a3 * y ** 3 + a4 * y ** 4
    t = (jde0 - 2451545.0) / 36525
    w = math.radians(35999.373 * t - 2.47)
    dl = 1 + 0.0334 * math.cos(w) + 0.0007 * math.cos(2 * w)
    s = sum(a * math.cos(math.radians(b + c * t)) for a, b, c in SEASON_TERMS)
    return jd_to_datetime(jde0 + 0.00001 * s / dl)


def seasons(year):
    return {name: season(year, name) for name in SEASON_JDE0}


def _phase(k, full):
    t = k / 1236.85
    jde = (2451550.09766 + 29.530588861 * k + 0.00015437 * t ** 2
           - 0.000000150 * t ** 3 + 0.00000000073 * t ** 4)
    e = 1 - 0.002516 * t - 0.0000074 * t ** 2
    r = math.radians
    m = r(2.5534 + 29.10535670 * k - 0.0000014 * t ** 2 - 0.00000011 * t ** 3)
    mp = r(201.5643 + 385.81693528 * k + 0.0107582 * t ** 2 + 0.00001238 * t ** 3
           - 0.000000058 * t ** 4)
    f = r(160.7108 + 390.67050284 * k - 0.0016118 * t ** 2 - 0.00000227 * t ** 3
          + 0.000000011 * t ** 4)
    om = r(124.7746 - 1.56375588 * k + 0.0020672 * t ** 2 + 0.00000215 * t ** 3)
    c1, c2 = (-0.40614, 0.17302) if full else (-0.40720, 0.17241)
    c3, c4, c5 = (0.01614, 0.01043, 0.00734) if full else (0.01608, 0.01039, 0.00739)
    c6, c7 = (-0.00515, 0.00209) if full else (-0.00514, 0.00208)
    corr = (c1 * math.sin(mp) + c2 * e * math.sin(m) + c3 * math.sin(2 * mp)
            + c4 * math.sin(2 * f) + c5 * e * math.sin(mp - m) + c6 * e * math.sin(mp + m)
            + c7 * e * e * math.sin(2 * m) - 0.00111 * math.sin(mp - 2 * f)
            - 0.00057 * math.sin(mp + 2 * f) + 0.00056 * e * math.sin(2 * mp + m)
            - 0.00042 * math.sin(3 * mp) + 0.00042 * e * math.sin(m + 2 * f)
            + 0.00038 * e * math.sin(m - 2 * f) - 0.00024 * e * math.sin(2 * mp - m)
            - 0.00017 * math.sin(om))
    return jd_to_datetime(jde + corr)


def moon_phases(year, full):
    """Every new (full=False) or full (full=True) moon instant (TT) in a calendar year."""
    k0 = math.floor((year - 2000) * 12.3685) - 1
    out = []
    for k in range(k0, k0 + 16):
        when = _phase(k + (0.5 if full else 0.0), full)
        if when.year == year:
            out.append(when)
    return out
