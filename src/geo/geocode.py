"""Place names to coordinates, offline, with a measured precision.

    python3 -I src/geo/geocode.py      # needs the gazetteers in $CC_CACHE/gazetteer

Writes, for every formation:
  data/geo/geocodes.csv     the match (or why there is none)
  data/geo/calibration.csv  how far matches fall from coordinates the
                            archives give, by kind of match

build.py reads geocodes.csv to fill in lat/lon for formations with no
coordinates from any archive, so the build does not need the gazetteers.

How a record is matched:
1. Its place and region text is split into names (places.parts).
2. A name that is an area in the gazetteer (a county, district, state) is a
   constraint: the match must lie in it. Historical UK counties stand for the
   areas that replaced them.
3. Every other name that is found is a possible location. The first one is
   tried, place names before region names, and names that are not also
   areas before names that are (so "Varano, Ancona" finds the village, not
   the city). Other names that are found are constraints too: the match must
   be within 25 km of one of their places ("Litchfield, North of
   Winchester").
4. What is left is grouped: places within 2 km of each other count as one.
   One group: resolved. Several: ambiguous, and no coordinates are given.

Precision is measured, not assumed: every formation that has coordinates
from an archive is matched as well, and each kind of match gets the 90th
percentile of its errors (at least 500 m). A formation is near the named
place, not at it, so even a village match is a few kilometres.
"""

import csv
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from geo.gazetteer import Gazetteer  # noqa: E402
from geo.places import parts, subphrases  # noqa: E402

REPO = SRC.parent
FORMATIONS = REPO / "data" / "index" / "formations.csv"
OUT = REPO / "data" / "geo"
CACHE = Path(os.environ.get("CC_CACHE", Path.home() / "research" / "crop-circles-cache"))
GAZ = CACHE / "gazetteer"

NEAR_KM = 25
SAME_KM = 2
MIN_PRECISION_M = 500
MIN_CALIBRATION = 20
# Used only where fewer than MIN_CALIBRATION formations measure a kind of match.
DEFAULT_PRECISION_M = {"city": 10000, "town": 5000, "village": 3000, "hamlet": 2000,
                       "landform": 2000, "wood": 2000, "site": 2000, "municipality": 8000}
NEAR_EXTRA_M = 3000
KIND_RANK = ["village", "hamlet", "town", "city", "landform", "wood", "site", "municipality"]

# Records use the countries' own codes where they differ; YU is former Yugoslavia.
COUNTRY_SEARCH = {"YU": ["RS", "HR", "BA", "SI", "ME", "MK"]}

# Historical UK counties (as archives wrote them) -> the areas that replaced them, normalised.
GB_HISTORIC = {
    "avon": ["city of bristol", "bristol", "bath and north east somerset", "north somerset",
             "south gloucestershire"],
    "humberside": ["east riding of yorkshire", "north lincolnshire", "north east lincolnshire",
                   "city of kingston upon hull", "kingston upon hull"],
    "hereford and worcester": ["herefordshire", "county of herefordshire", "worcestershire"],
    "cleveland": ["middlesbrough", "redcar and cleveland", "stockton on tees", "hartlepool"],
    "berkshire": ["west berkshire", "reading", "wokingham", "bracknell forest",
                  "windsor and maidenhead", "slough"],
    "sussex": ["east sussex", "west sussex", "brighton and hove"],
    "yorkshire": ["north yorkshire", "east riding of yorkshire", "south yorkshire",
                  "west yorkshire", "yorkshire and the humber"],
    "south humberside": ["north lincolnshire", "north east lincolnshire"],
    "north humberside": ["east riding of yorkshire", "city of kingston upon hull"],
}

FIELDS = ["formation_id", "place", "region", "status", "matched", "kind", "near", "part", "checked",
          "lat", "lon", "precision_m", "gazetteer", "gazetteer_ref", "n_groups", "source_lat",
          "source_lon", "error_m"]


def km(a, b):
    """Great-circle distance in km between two (lat, lon)."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(min(1, h)))


SETTLEMENTS = {"city", "town", "village", "hamlet"}


def area_labels(gaz, countries, name, role="region"):
    """The area labels a name stands for: exact matches, historical counties, and, for
    region names only, areas whose name contains it as whole words ("sussex" covers
    "east sussex")."""
    out = set()
    for cc in countries:
        labels = gaz.labels[cc]
        if name in labels:
            out.add(name)
        if len(name) >= 4 and role == "region":
            out |= {lab for lab in labels if f" {name} " in f" {lab} "}
        if cc == "GB":
            out |= {lab for lab in GB_HISTORIC.get(name, ()) if lab in labels}
    return out


def groups(features):
    """Features within SAME_KM of each other, as lists, best kind first."""
    out = []
    for f in sorted(features, key=lambda f: KIND_RANK.index(f.kind)):
        for g in out:
            if km((f.lat, f.lon), (g[0].lat, g[0].lon)) <= SAME_KM:
                g.append(f)
                break
        else:
            out.append([f])
    return out


def resolve(gaz, country, place, region, name=""):
    """One record -> dict with status, and the match when resolved."""
    countries = COUNTRY_SEARCH.get(country, [country])
    if not country or country == "XX":
        return {"status": "unknown_country"}
    ps = parts(place, region, name)
    if not ps:
        return {"status": "no_text"}

    info = []   # (name, role, near, area labels, candidate features)
    for n, role, near in ps:
        cands = [f for cc in countries for f in gaz.lookup(cc, n)]
        areas = area_labels(gaz, countries, n, role)
        if areas:
            # A name that is also an area stands for a settlement of that name, or a place
            # inside the area (Winchester in Winchester), never a hill or farm far away.
            cands = [f for f in cands if f.kind in SETTLEMENTS or f.labels & areas]
        info.append((n, role, near, areas, cands))
        if not cands and not areas:
            # "East Field Alton Barnes": try shorter runs; the formation is near what they name
            for sub in subphrases(n):
                sub_cands = [f for cc in countries for f in gaz.lookup(cc, sub)]
                if sub_cands and not area_labels(gaz, countries, sub, role):
                    info.append((sub, role, "part", set(), sub_cands))
                    break

    # Location candidates: names found as places; areas that are only areas are constraints.
    def is_location(i):
        return any(f.kind != "municipality" for f in i[4]) or (i[4] and not i[3])
    order = sorted((i for i in info if is_location(i)),
                   key=lambda i: (bool(i[3]), i[1] != "place"))
    if not order:
        return {"status": "area_only" if any(i[3] for i in info) else "not_found"}

    conflict = None
    for main in order:
        cands = list(main[4])
        checked = False
        areas = [i[3] for i in info if i is not main and i[3]]
        if areas:
            both = [f for f in cands if all(f.labels & a for a in areas)]
            either = both or [f for f in cands if any(f.labels & a for a in areas)]
            if either:
                cands, checked = either, True
        for other in info:
            if other is main or other[3] or not other[4]:
                continue
            close = [f for f in cands
                     if any(km((f.lat, f.lon), (o.lat, o.lon)) <= NEAR_KM for o in other[4])]
            if close:
                cands, checked = close, True
        if (areas or any(o is not main and not o[3] and o[4] for o in info)) and not checked:
            conflict = conflict or main
            continue
        gs = groups(cands)
        if len(gs) > 1:
            return {"status": "ambiguous", "matched": main[0], "n_groups": len(gs)}
        best = gs[0][0]
        return {"status": "resolved", "matched": main[0], "kind": best.kind,
                "near": main[2] is True, "part": main[2] == "part", "checked": checked,
                "lat": best.lat, "lon": best.lon, "gazetteer": best.source,
                "gazetteer_ref": best.ref, "n_groups": 1}
    return {"status": "conflict", "matched": conflict[0] if conflict else ""}


MAX_PRECISION_M = 25000


def match_class(r):
    """e.g. 'village', 'village+near', 'village+part' (matched on some of the words),
    'landform unchecked'."""
    checked = r["checked"] in (True, "yes")
    near = "+near" if r["near"] in (True, "yes") else ""
    part = "+part" if r.get("part") in (True, "yes") else ""
    return f"{r['kind']}{near}{part}{'' if checked else ' unchecked'}"


DISAGREE_KM = 100


def disagrees(r):
    """The record's county or a nearby place confirms the match, yet the archive's
    coordinates are more than DISAGREE_KM away. Either the archive's coordinates or the
    match is wrong; data/geo/disagreements.csv lists them for checking by hand."""
    return r.get("error_m") not in (None, "") and r["checked"] in (True, "yes") \
        and r["error_m"] > DISAGREE_KM * 1000


def calibrate(rows):
    """{class: (n, median_m, p90_m, precision_m)} from formations with archive coordinates.
    Disagreements stay in: some are the geocoder's errors, and leaving them out would
    make the precision look better than it is."""
    errs = defaultdict(list)
    for r in rows:
        if r.get("error_m") not in (None, ""):
            errs[match_class(r)].append(r["error_m"])
    out = {}
    for cls, e in errs.items():
        e.sort()
        p90 = e[min(len(e) - 1, int(math.ceil(0.9 * len(e))) - 1)]
        out[cls] = (len(e), e[len(e) // 2], p90, max(MIN_PRECISION_M, round(p90, -2)))
    return out


def precision(cls, kind, near, cal):
    """Measured where MIN_CALIBRATION formations measure it. Otherwise the default, or the
    few measurements there are if they are worse; None (not used) for unchecked matches
    without enough measurements."""
    if cls in cal and cal[cls][0] >= MIN_CALIBRATION:
        return cal[cls][3]
    if cls.endswith(" unchecked"):
        return None
    default = DEFAULT_PRECISION_M[kind] + (NEAR_EXTRA_M if near or "+part" in cls else 0)
    return max(default, cal[cls][3]) if cls in cal else default


def has_source_coords(f):
    # inferred squares used the gazetteer, so they cannot measure it
    return f["lat"] and f["location_method"] not in ("gazetteer", "os_grid_ref_inferred", "") and \
        float(f["location_precision_m"] or 0) <= 1000


def run(gaz, formations):
    rows = []
    for f in formations:
        r = resolve(gaz, f["country"], f["place"], f["region"], f["name"])
        r.update({"formation_id": f["id"], "place": f["place"], "region": f["region"]})
        if r["status"] == "resolved" and has_source_coords(f):
            r["source_lat"], r["source_lon"] = float(f["lat"]), float(f["lon"])
            r["error_m"] = round(1000 * km((r["lat"], r["lon"]), (r["source_lat"], r["source_lon"])))
        rows.append(r)
    cal = calibrate(rows)
    for r in rows:
        if r["status"] == "resolved":
            p = precision(match_class(r), r["kind"], r["near"], cal)
            if p is None or p > MAX_PRECISION_M:
                r["status"] = "too_coarse"     # kept for the record, never applied
            r["precision_m"] = p
    return rows, cal


def load_gazetteers(formations):
    wanted = set()
    for f in formations:
        for n, _, _ in parts(f["place"], f["region"], f["name"]):
            wanted.add(n)
            wanted.update(subphrases(n))
    countries = sorted({cc for f in formations
                        for cc in COUNTRY_SEARCH.get(f["country"], [f["country"]]) if cc != "XX"})
    gaz = Gazetteer()
    gaz.load_os(GAZ / "os_open_names" / "opname_csv_gb.zip", wanted)
    gaz.load_geonames(GAZ / "geonames", countries, wanted)
    return gaz


def main():
    with FORMATIONS.open(newline="") as f:
        formations = list(csv.DictReader(f))
    gaz = load_gazetteers(formations)
    rows, cal = run(gaz, formations)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "geocodes.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in sorted(rows, key=lambda r: r["formation_id"]):
            w.writerow({k: ("yes" if v is True else "no" if v is False else v)
                        for k, v in r.items()})
    with (OUT / "calibration.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["match", "n", "median_error_m", "p90_error_m", "precision_m"])
        for cls in sorted(cal):
            w.writerow([cls, *cal[cls]])
    with (OUT / "disagreements.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["formation_id", "place", "region", "source_lat", "source_lon",
                    "gazetteer_lat", "gazetteer_lon", "matched", "distance_km"])
        for r in sorted(rows, key=lambda r: r["formation_id"]):
            if disagrees(r):
                w.writerow([r["formation_id"], r["place"], r["region"], r["source_lat"],
                            r["source_lon"], r["lat"], r["lon"], r["matched"],
                            round(r["error_m"] / 1000, 1)])
    with (OUT / "gazetteer_versions.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["gazetteer", "file"])
        w.writerows(sorted(gaz.versions.items()))
    status = defaultdict(int)
    for r in rows:
        status[r["status"]] += 1
    print("geocodes:", dict(status), "->", (OUT / "geocodes.csv").relative_to(REPO))


if __name__ == "__main__":
    main()
