"""T-M3a: are formations found on astronomical dates more often than chance?

Settings are those drafted in docs/hypotheses.md (T-M3a). This module only
computes; a test counts only once a script calling it is registered with
confirm.py and run once on the holdout.

Sample: formations with a day-precise date (date appeared if given, else
date found) in the Northern Hemisphere.

Statistic: how many fall within WINDOW_DAYS of an event in their year:
  solstice_equinox  either solstice or either equinox
  full_moon         a full moon
  new_moon          a new moon
(eclipses need a catalogue that is not yet in the cache.)

Baseline: each formation's date is replaced by a random date in the same
year, drawn from its country's seasonal pattern (all sample formations of
that country, day of year smoothed over +-SMOOTH_DAYS) and moved to the
nearest day of a weekday drawn from the country's weekday pattern. Each
formation's chance of a hit under that baseline is computed exactly, and
the number of hits then follows a Poisson-binomial distribution, which
gives the p-value without simulation.

Near-duplicates count once: when the bundle has groups.csv (split.py's
groups), each group is represented by its member in the sample with the
smallest formation ID, a choice that does not depend on dates. With fewer
than MIN_GROUPS groups the test is not run (p = 1, not_run = 1).

Countries with fewer than MIN_COUNTRY formations share one pooled
pattern. The pattern is learned from the same sample, so a real excess on
a single day is partly absorbed by the smoothing: the test is
conservative.
"""

import math
import sqlite3
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

from analysis import astro

WINDOW_DAYS = 1
SMOOTH_DAYS = 15
MIN_COUNTRY = 30
MIN_GROUPS = 30
SOUTHERN = {"AU", "NZ", "AR", "BR", "ZA", "CL", "UY", "PY", "BO", "PE"}
EVENTS = ("solstice_equinox", "full_moon", "new_moon")


def event_days(year, kind):
    """Calendar days (UTC) of the events of one kind in a year."""
    if kind == "solstice_equinox":
        return [d.date() for d in astro.seasons(year).values()]
    if kind in ("full_moon", "new_moon"):
        return [d.date() for d in astro.moon_phases(year, full=(kind == "full_moon"))]
    raise ValueError(kind)


def hit_days(year, kind, window=WINDOW_DAYS):
    """Every day within `window` days of an event (events near New Year included)."""
    days = set()
    for y in (year - 1, year, year + 1):
        for d in event_days(y, kind):
            for k in range(-window, window + 1):
                days.add(d + timedelta(days=k))
    return {d for d in days if d.year == year}


def one_per_group(rows, group_of):
    """Keep the smallest-ID member of each group (formations missing from group_of stand alone)."""
    best = {}
    for row in rows:
        g = group_of.get(row[0], row[0])
        if g not in best or row[0] < best[g][0]:
            best[g] = row
    return sorted(best.values())


def read_groups(path):
    import csv
    with open(path, newline="") as f:
        return {r["formation_id"]: r["group_key"] for r in csv.DictReader(f)}


def sample(db):
    """[(formation_id, date, country)] for day-precise, Northern Hemisphere formations."""
    conn = sqlite3.connect(db)
    rows = conn.execute("""
        SELECT id, CASE WHEN date_appeared_precision = 'day' THEN date_appeared ELSE date_found END,
               country, lat
        FROM formations
        WHERE date_appeared_precision = 'day' OR date_found_precision = 'day'""").fetchall()
    conn.close()
    out = []
    for fid, d, cc, lat in rows:
        if cc in SOUTHERN or (lat is not None and lat < 0):
            continue
        out.append((fid, date.fromisoformat(d), cc or "XX"))
    return out


def _doy(d):
    return d.timetuple().tm_yday - 1     # 0..365


def patterns(rows):
    """{group: (day-of-year weights[366], weekday weights[7])}, smoothed, normalised."""
    counts = Counter(cc for _, _, cc in rows)
    group = {cc: (cc if n >= MIN_COUNTRY else "pooled") for cc, n in counts.items()}
    doy = defaultdict(lambda: [0.0] * 366)
    wd = defaultdict(lambda: [0.0] * 7)
    for _, d, cc in rows:
        g = group[cc]
        doy[g][_doy(d)] += 1
        wd[g][d.weekday()] += 1
    out = {}
    kernel = [SMOOTH_DAYS + 1 - abs(k) for k in range(-SMOOTH_DAYS, SMOOTH_DAYS + 1)]
    for g in doy:
        smooth = [sum(kernel[j] * doy[g][(i + j - SMOOTH_DAYS) % 366] for j in range(len(kernel)))
                  for i in range(366)]
        s, w = sum(smooth), sum(wd[g])
        out[g] = ([x / s for x in smooth], [x / w for x in wd[g]])
    return out, group


def _nearest_with_weekday(d, weekday):
    shift = (weekday - d.weekday()) % 7
    return d + timedelta(days=shift if shift <= 3 else shift - 7)


def hit_probability(year, doy_w, wd_w, hits):
    """Chance a baseline date in `year` lands on one of `hits`."""
    start = date(year, 1, 1)
    n_days = 366 if (date(year, 12, 31) - start).days == 365 else 365
    p = 0.0
    for i in range(n_days):
        pd = doy_w[i]
        if pd == 0:
            continue
        d = start + timedelta(days=i)
        for w in range(7):
            if wd_w[w] and _nearest_with_weekday(d, w) in hits:
                p += pd * wd_w[w]
    total = sum(doy_w[:n_days])
    return p / total if total else 0.0


def poisson_binomial(ps):
    """P(count = k) for k = 0..n, for independent events with chances ps."""
    dist = [1.0]
    for p in ps:
        nxt = [0.0] * (len(dist) + 1)
        for k, v in enumerate(dist):
            nxt[k] += v * (1 - p)
            nxt[k + 1] += v * p
        dist = nxt
    return dist


def test(rows, kind, two_sided=False):
    """{n, hits, expected, ratio, p} for one kind of event."""
    pats, group = patterns(rows)
    cache = {}
    ps, hits = [], 0
    for _, d, cc in rows:
        g = group[cc]
        key = (d.year, g)
        if key not in cache:
            hd = hit_days(d.year, kind)
            cache[key] = (hit_probability(d.year, *pats[g], hd), hd)
        p, hd = cache[key]
        ps.append(p)
        hits += d in hd
    dist = poisson_binomial(ps)
    expected = sum(ps)
    upper = min(1.0, sum(dist[hits:]))
    if two_sided:
        lower = min(1.0, sum(dist[:hits + 1]))
        p_value = min(1.0, 2 * min(upper, lower))
    else:
        p_value = upper
    return {"n": len(rows), "hits": hits, "expected": round(expected, 2),
            "ratio": round(hits / expected, 3) if expected else math.nan, "p": p_value}


def run(bundle, kind="solstice_equinox"):
    """Entry point in the form confirm.py expects: run(bundle folder) -> dict with p."""
    bundle = Path(bundle)
    rows = sample(bundle / "index.sqlite")
    if (bundle / "groups.csv").exists():
        rows = one_per_group(rows, read_groups(bundle / "groups.csv"))
    if len(rows) < MIN_GROUPS:
        return {"n": len(rows), "p": 1.0, "not_run": 1}
    return test(rows, kind, two_sided=kind in ("full_moon", "new_moon"))
