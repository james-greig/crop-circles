"""Darkness and moonlight on the night before a formation was found.

    python3 src/analysis/sky.py     # data/index/index.sqlite -> data/analysis/sky.csv

The sun uses the standard sunrise equation (accurate to about a minute away
from the poles). The moon's lit fraction uses its mean age since a known new
moon, accurate to about a day of age, which is enough to tell a bright night
from a dark one; it does not say whether the moon was above the horizon.

The night used ends on the morning of the date (date appeared if a source
gives one, else date found), so it is the last night the formation could
have been made in. It may be older; see docs/analysis.md.
"""

import csv
import math
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DB = REPO / "data" / "index" / "index.sqlite"
OUT = REPO / "data" / "analysis" / "sky.csv"

SUNSET = -0.833      # sun's centre at the horizon, with refraction and its radius
CIVIL = -6.0
NAUTICAL = -12.0

J2000 = 2451545.0
NEW_MOON_JD = 2451550.26     # 2000-01-06 18:14 UTC
SYNODIC = 29.530588853


def _jd_to_dt(jd):
    return datetime(2000, 1, 1, 12) + timedelta(days=jd - J2000)


def sun(day, lat, lon, altitude=SUNSET):
    """(rise, set) in UTC on a date, for the sun crossing `altitude` degrees.

    Returns "up" if the sun stays above that altitude all day, "down" if it
    stays below. Longitude east positive.
    """
    n = day.toordinal() - date(2000, 1, 1).toordinal()
    j_star = n - lon / 360.0
    m = math.radians((357.5291 + 0.98560028 * j_star) % 360)
    c = 1.9148 * math.sin(m) + 0.0200 * math.sin(2 * m) + 0.0003 * math.sin(3 * m)
    lam = math.radians((math.degrees(m) + c + 180 + 102.9372) % 360)
    transit = J2000 + j_star + 0.0053 * math.sin(m) - 0.0069 * math.sin(2 * lam)
    sin_d = math.sin(lam) * math.sin(math.radians(23.4397))
    cos_d = math.sqrt(1 - sin_d * sin_d)
    phi = math.radians(lat)
    cos_w = (math.sin(math.radians(altitude)) - math.sin(phi) * sin_d) / (math.cos(phi) * cos_d)
    if cos_w < -1:
        return "up"
    if cos_w > 1:
        return "down"
    w = math.degrees(math.acos(cos_w)) / 360
    return _jd_to_dt(transit - w), _jd_to_dt(transit + w)


def dark_hours(morning, lat, lon, altitude=SUNSET):
    """Hours the sun is below `altitude` on the night that ends on the morning of `morning`.

    0 when it never gets that low (e.g. no nautical darkness in a Scottish
    midsummer); 24 in polar night.
    """
    evening, dawn = sun(morning - timedelta(days=1), lat, lon, altitude), sun(morning, lat, lon, altitude)
    if "up" in (evening, dawn):
        return 0.0
    if evening == "down" and dawn == "down":
        return 24.0
    if "down" in (evening, dawn):
        return 12.0      # edge of polar night: rare at crop latitudes
    return max(0.0, (dawn[0] - evening[1]).total_seconds() / 3600)


def moon_lit(when):
    """Fraction of the moon's disc lit (0 new, 1 full) at a UTC datetime."""
    jd = J2000 + (when - datetime(2000, 1, 1, 12)).total_seconds() / 86400
    age = (jd - NEW_MOON_JD) % SYNODIC
    return (1 - math.cos(2 * math.pi * age / SYNODIC)) / 2


def night(morning, lat, lon):
    evening, dawn = sun(morning - timedelta(days=1), lat, lon), sun(morning, lat, lon)
    set_ = evening[1] if isinstance(evening, tuple) else None
    rise = dawn[0] if isinstance(dawn, tuple) else None
    midnight = datetime(morning.year, morning.month, morning.day) - timedelta(hours=lon / 15)
    return {
        "sunset_utc": set_.isoformat(timespec="minutes") if set_ else "",
        "sunrise_utc": rise.isoformat(timespec="minutes") if rise else "",
        "dark_hours_sun": round(dark_hours(morning, lat, lon, SUNSET), 2),
        "dark_hours_civil": round(dark_hours(morning, lat, lon, CIVIL), 2),
        "dark_hours_nautical": round(dark_hours(morning, lat, lon, NAUTICAL), 2),
        "moon_lit": round(moon_lit(midnight), 2),
    }


def main(db=DB, out=OUT):
    if not db.exists():
        sys.exit(f"{db} missing: run python3 src/db/build.py first")
    conn = sqlite3.connect(db)
    rows = conn.execute("""
        SELECT id, date_found, date_found_precision, date_appeared, date_appeared_precision,
               lat, lon, location_precision_m
        FROM formations WHERE lat IS NOT NULL AND lon IS NOT NULL ORDER BY id""").fetchall()
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with out.open("w", newline="") as f:
        w = None
        for fid, found, found_p, appeared, appeared_p, lat, lon, prec in rows:
            if appeared and appeared_p == "day":
                basis, day = "appeared", appeared
            elif found and found_p == "day":
                basis, day = "found", found
            else:
                continue
            row = {"formation_id": fid, "morning": day, "date_basis": basis, "lat": lat, "lon": lon,
                   "location_precision_m": prec, **night(date.fromisoformat(day), lat, lon)}
            if w is None:
                w = csv.DictWriter(f, fieldnames=list(row))
                w.writeheader()
            w.writerow(row)
            n += 1
    print(f"sky: {n} of {len(rows)} located formations have a day-precise date -> {out.relative_to(REPO)}")


if __name__ == "__main__":
    main()
