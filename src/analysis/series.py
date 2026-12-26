"""T-M4a: do formations form series beyond copying? Pairs close in time and place with alike designs.

Frozen setting (docs/hypotheses.md): sample, formations with an image embedding or vector
geometry; measure, pairs within 14 days and 100 km whose similarity is in the top 5% of all
pairs; baseline, designs shuffled among formations of the same year and country; counts as a
result, at least 1.5 times the shuffled count, and above the copying baseline. Primary, one-sided.

What the frozen text leaves open is settled here as proposed in docs/analysis.md (T-M4a):
1. Sample. A design vector (embed_checks.py: the formation's photos of the whole design from the
   air); date appeared if a source gives it to the day, else date found, to the day; location
   precision at most 5,000 m; country known. Records marked "not a crop formation" (scope) and
   location errors (data/geo/disagreements.csv) are left out. Each split group once, at its
   member with the finest location precision (ties: lowest ID).
2. Similarity. The dot product of two design vectors (each of length 1).
3. Top 5%. Among all pairs of the sample, whatever their dates and places: a pair is alike when
   its similarity is at least that of the pair ranked ceil(5% of the pairs).
4. Close. Dates at most 14 days apart (across a new year too) and at most 100 km apart
   (great circle).
5. Statistic. The number of close pairs that are alike.
6. Baseline. 10,000 draws seeded with confirm.py's seed; each shuffles the design vectors among
   the sample's formations of the same calendar year and country, dates and places staying put.
   Baseline: the draws' median. p: (1 + draws with at least the real count) / (1 + draws).
7. Counts as a result: at least 1.5 times the baseline. The copying baseline needs 30 formations
   by known teams with evidence dated before; with fewer it is "not available" (half weight).

Standard library only: the vectors are read from the bundle's design_vectors.csv, or passed in.
"""

import csv
import math
import random
import sqlite3
import sys
from array import array
from collections import defaultdict
from datetime import date
from operator import mul
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

MAX_PRECISION_M = 5000
MAX_DAYS = 14
MAX_KM = 100.0
TOP_SHARE = 0.05
DRAWS = 10_000
SEED = 20261219                        # confirm.py's seed
MIN_GROUPS = 30
EFFECT = 1.5
DISAGREEMENTS = SRC.parent / "data" / "geo" / "disagreements.csv"


def ids_in(path):
    """The formation_id column of a CSV as a set; empty if there is no such file."""
    if path is None or not Path(path).exists():
        return set()
    with Path(path).open(newline="") as f:
        return {r["formation_id"] for r in csv.DictReader(f)}


def distance_km(lat1, lon1, lat2, lon2):
    a, b = math.radians(lat1), math.radians(lat2)
    h = (math.sin((b - a) / 2) ** 2
         + math.cos(a) * math.cos(b) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * 6371.0088 * math.asin(min(1.0, math.sqrt(h)))


def sample(bundle, with_vector, left_out=frozenset()):
    """([{id, group, day, lat, lon, country, precision}], {reason: count left out}).

    with_vector: IDs that have a design vector. left_out: IDs out of scope or wrongly located.
    """
    bundle = Path(bundle)
    conn = sqlite3.connect(bundle / "index.sqlite")
    rows = conn.execute("SELECT id, country, lat, lon, location_precision_m, date_found, date_found_precision, "
                        "date_appeared, date_appeared_precision FROM formations ORDER BY id").fetchall()
    conn.close()
    with (bundle / "groups.csv").open(newline="") as f:
        group_of = {r["formation_id"]: r["group_key"] for r in csv.DictReader(f)}
    out, best = defaultdict(int), {}
    for fid, country, lat, lon, prec, found, found_p, appeared, appeared_p in rows:
        day = appeared if appeared_p == "day" else found if found_p == "day" else None
        if fid in left_out:
            out["out of scope or location error"] += 1
        elif fid not in with_vector:
            out["no design vector"] += 1
        elif not day:
            out["no day-precise date"] += 1
        elif lat is None or lon is None or prec is None or prec > MAX_PRECISION_M:
            out["location worse than 5 km"] += 1
        elif not country or country == "XX":
            out["no country"] += 1
        else:
            r = {"id": fid, "group": group_of[fid], "day": date.fromisoformat(day[:10]), "lat": lat, "lon": lon,
                 "country": country, "precision": prec}
            old = best.get(r["group"])
            if old:
                out["another member of a group already in"] += 1
            if old is None or (prec, fid) < (old["precision"], old["id"]):
                best[r["group"]] = r
    return sorted(best.values(), key=lambda r: r["id"]), dict(out)


def close_pairs(rows, days=MAX_DAYS, km=MAX_KM):
    """[(i, j)] of rows at most `days` and `km` apart."""
    order = sorted(range(len(rows)), key=lambda i: rows[i]["day"])
    out = []
    for a, i in enumerate(order):
        for j in order[a + 1:]:
            if (rows[j]["day"] - rows[i]["day"]).days > days:
                break
            if distance_km(rows[i]["lat"], rows[i]["lon"], rows[j]["lat"], rows[j]["lon"]) <= km:
                out.append((min(i, j), max(i, j)))
    return out


def alike_matrix(vectors, share=TOP_SHARE):
    """(n x n bytearray, 1 where a pair is alike; the similarity of the last alike pair)."""
    n = len(vectors)
    sims = array("d")
    for i in range(n):
        v = vectors[i]
        sims.extend(sum(map(mul, v, vectors[j])) for j in range(i + 1, n))
    if not sims:
        return bytearray(n * n), None
    cut = sorted(sims, reverse=True)[math.ceil(share * len(sims)) - 1]
    m, k = bytearray(n * n), 0
    for i in range(n):
        for j in range(i + 1, n):
            if sims[k] >= cut:
                m[i * n + j] = m[j * n + i] = 1
            k += 1
    return m, cut


def shuffle_test(rows, pairs, alike, draws=DRAWS, seed=SEED, strata=None):
    """Count of alike close pairs, against vectors shuffled within year and country (or `strata`)."""
    n = len(rows)
    keys = strata or [(r["day"].year, r["country"]) for r in rows]
    members = defaultdict(list)
    for i, k in enumerate(keys):
        members[k].append(i)
    pools = [m for _, m in sorted(members.items(), key=lambda kv: str(kv[0])) if len(m) > 1]
    real = sum(alike[i * n + j] for i, j in pairs)
    rng = random.Random(seed)
    counts = []
    at = list(range(n))
    for _ in range(draws):
        for m in pools:
            new = m[:]
            rng.shuffle(new)
            for i, k in zip(m, new):
                at[i] = k
        counts.append(sum([alike[at[i] * n + at[j]] for i, j in pairs]))
    counts.sort()
    null = counts[len(counts) // 2] if len(counts) % 2 else (counts[len(counts) // 2 - 1]
                                                             + counts[len(counts) // 2]) / 2
    return {"n": n, "close_pairs": len(pairs), "real": real, "null_median": null,
            "ratio": real / null if null else None,
            "p": (1 + sum(c >= real for c in counts)) / (1 + draws),
            "null_low": counts[int(0.025 * draws)], "null_high": counts[min(draws - 1, int(0.975 * draws))],
            "movable": sum(len(m) for m in pools)}


def test(rows, vectors, draws=DRAWS, days=MAX_DAYS, km=MAX_KM, share=TOP_SHARE, strata=None):
    """The whole test on a sample and its {id: vector}."""
    if len(rows) < MIN_GROUPS:
        return {"p": 1.0, "n": len(rows), "not_run": 1}
    alike, cut = alike_matrix([vectors[r["id"]] for r in rows], share)
    res = shuffle_test(rows, close_pairs(rows, days, km), alike, draws, strata=strata)
    res["cut"] = cut
    res["meets_effect"] = int(res["ratio"] is not None and res["ratio"] >= EFFECT)
    return res
