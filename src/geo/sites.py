"""Build T-B3's fixed list of military and research sites from OpenStreetMap.

The rules are in docs/hypotheses.md (change log, 2026-12-20):

1. Military: every node, way or relation tagged landuse=military, or
   military = airfield, barracks, base, danger_area, naval_base, range or
   training_area, unless also tagged disused:*, abandoned:*, historic or
   abandoned=yes.
2. Research: fourteen named defence and intelligence research sites,
   found by name in the same extract (RESEARCH below; the OSM features
   chosen for each are pinned in RESEARCH_IDS after review).

    python3 -I src/geo/sites.py extract   # three passes over the extract -> candidates in the cache
    python3 -I src/geo/sites.py build     # apply the rules -> the fixed list and its checksum

Geometry stays in the cache (OpenStreetMap data, ODbL); the repo keeps one
row per site (data/geo/sites.csv) and the geometry file's sha256.
"""

import csv
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geo import osm_pbf  # noqa: E402
from geo.footpaths import CACHE, DEFAULT_PBF, locate_nodes, MISSING  # noqa: E402

from array import array  # noqa: E402
from bisect import bisect_left  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT_DIR = CACHE / "context" / "osm"
CANDIDATES = OUT_DIR / "site-candidates-2026-12-01.json.gz"
SITES = OUT_DIR / "sites-2026-12-01.json.gz"
SITES_CSV = REPO / "data" / "geo" / "sites.csv"

MILITARY = frozenset({"airfield", "barracks", "base", "danger_area", "naval_base", "range", "training_area"})
NOT_ROADS = ("highway", "railway", "waterway", "route", "public_transport", "type=route")

RESEARCH = [  # (site, agency, name pattern)
    ("Porton Down", "Dstl", r"porton down"),
    ("Portsdown West", "Dstl", r"portsdown west"),
    ("Fort Halstead", "Dstl", r"fort halstead"),
    ("AWE Aldermaston", "AWE", r"aldermaston"),
    ("AWE Burghfield", "AWE", r"burghfield"),
    ("GCHQ Cheltenham", "GCHQ", r"\bgchq\b(?!.*(bude|scarborough))|government communications headquarters"),
    ("GCHQ Bude", "GCHQ", r"gchq.*bude|bude.*gchq|composite signals"),
    ("GCHQ Scarborough", "GCHQ", r"gchq.*scarborough|scarborough.*gchq"),
    ("MoD Boscombe Down", "MoD", r"boscombe down"),
    ("RAF Menwith Hill", "US/UK intelligence", r"menwith hill"),
    ("RAF Croughton", "US/UK intelligence", r"croughton"),
    ("RAF Fylingdales", "UK early warning", r"fylingdales"),
    ("QinetiQ Malvern (formerly RSRE)", "former defence research", r"qinetiq|royal radar|\brsre\b|royal signals and radar"),
    ("Farnborough (formerly RAE)", "former defence research", r"royal aircraft establishment|farnborough airport"),
]
# The OSM features chosen for each research site after reviewing the name
# matches (2026-12-20): the establishment's own site outline, not villages,
# shops or works that share the name. Most are military land already.
RESEARCH_IDS = {
    "Porton Down": ["way/28121567", "way/306868679", "way/913291049"],
    "Portsdown West": ["way/196383900"],
    "Fort Halstead": ["way/19046331"],
    "AWE Aldermaston": ["way/307145173"],
    "AWE Burghfield": ["way/393262705"],
    "GCHQ Cheltenham": ["relation/21382211"],
    "GCHQ Bude": ["way/79137091"],
    "GCHQ Scarborough": ["way/188914574"],
    "MoD Boscombe Down": ["way/121206744"],
    "RAF Menwith Hill": ["way/25030890"],
    "RAF Croughton": ["way/103214450"],
    "RAF Fylingdales": ["way/630358917"],
    "QinetiQ Malvern (formerly RSRE)": ["way/40446540"],
    "Farnborough (formerly RAE)": ["way/1500208246"],
}
_PATTERNS = [(site, re.compile(p, re.I)) for site, _, p in RESEARCH]
NAME_KEYS = ("name", "official_name", "alt_name", "old_name", "operator")


def is_military(tags):
    if "historic" in tags or tags.get("abandoned") == "yes" or \
            any(k.startswith(("disused:", "abandoned:")) for k in tags):
        return False
    return tags.get("landuse") == "military" or tags.get("military") in MILITARY


def research_match(tags):
    """The research sites whose name pattern matches, ignoring roads, routes and stops."""
    if any(k in tags for k in ("highway", "railway", "waterway", "public_transport")) or tags.get("type") == "route":
        return []
    text = " | ".join(tags[k] for k in NAME_KEYS if k in tags)
    return [site for site, pat in _PATTERNS if text and pat.search(text)]


def wanted(tags):
    return is_military(tags) or bool(research_match(tags))


def extract(pbf=DEFAULT_PBF, out=CANDIDATES):
    """Three passes: relations, then ways (their own and relations' members), then nodes."""
    rels = [(rid, tags, mem) for rid, tags, mem in osm_pbf.relations(pbf, keep=wanted)]
    member_ways = frozenset(m for _, _, mem in rels for t, m, _ in mem if t == "way")
    ways = {wid: (tags, refs) for wid, tags, refs in osm_pbf.ways(pbf, keep=wanted, also=member_ways)}
    need = array("q", sorted({r for _, refs in ways.values() for r in refs}))
    lat, lon = locate_nodes(pbf, need)

    def coords(refs):
        pts = []
        for r in refs:
            j = bisect_left(need, r)
            if j < len(need) and need[j] == r and lat[j] != MISSING:
                pts.append([lat[j] / 1e7, lon[j] / 1e7])
        return pts

    feats = []
    for rid, tags, mem in rels:
        lines = [coords(ways[m][1]) for t, m, _ in mem if t == "way" and m in ways]
        feats.append({"osm": f"relation/{rid}", "tags": tags, "lines": [ln for ln in lines if ln],
                      "members_missing": sum(1 for t, m, _ in mem if t == "way" and m not in ways)})
    for wid, (tags, refs) in ways.items():
        if wanted(tags):
            feats.append({"osm": f"way/{wid}", "tags": tags, "lines": [coords(refs)],
                          "closed": len(refs) > 3 and refs[0] == refs[-1]})
    for nid, tags, la, lo in osm_pbf.tagged_nodes(pbf, keep=wanted):
        feats.append({"osm": f"node/{nid}", "tags": tags, "lines": [[[la / 1e7, lo / 1e7]]]})
    with gzip.open(out, "wt", encoding="utf-8") as f:
        for ft in feats:
            f.write(json.dumps(ft, sort_keys=True) + "\n")
    return feats


def build(candidates=CANDIDATES, out=SITES, csv_path=SITES_CSV):
    """Apply the rules to the candidates; returns (sites, sha256 of the uncompressed geometry)."""
    with gzip.open(candidates, "rt", encoding="utf-8") as f:
        feats = {ft["osm"]: ft for ft in map(json.loads, f)}
    research = {osm: site for site, ids in RESEARCH_IDS.items() for osm in ids}
    missing = sorted(set(research) - set(feats))
    if missing:
        raise SystemExit(f"research features not in the candidates: {missing}")
    chosen = []
    for osm in sorted(feats, key=lambda k: (k.split("/")[0], int(k.split("/")[1]))):
        ft = feats[osm]
        mil, site = is_military(ft["tags"]), research.get(osm, "")
        if not (mil or site):
            continue
        tags = ft["tags"]
        chosen.append({"osm": osm, "category": "military" if mil and not site else "research" if not mil else "military;research",
                       "research_site": site, "landuse": tags.get("landuse", ""), "military": tags.get("military", ""),
                       "name": tags.get("name", ""), "lines": ft["lines"]})
    body = "".join(json.dumps(s, sort_keys=True, ensure_ascii=False) + "\n" for s in chosen).encode("utf-8")
    digest = hashlib.sha256(body).hexdigest()
    with open(out, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        gz.write(body)
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["osm", "category", "research_site", "landuse", "military", "name", "lat", "lon", "n_points"])
        for s in chosen:
            pts = [p for line in s["lines"] for p in line]
            w.writerow([s["osm"], s["category"], s["research_site"], s["landuse"], s["military"], s["name"],
                        f"{sum(p[0] for p in pts) / len(pts):.4f}", f"{sum(p[1] for p in pts) / len(pts):.4f}", len(pts)])
    return chosen, digest


def main():
    if sys.argv[1:] == ["build"]:
        chosen, digest = build()
        cats = {}
        for s in chosen:
            cats[s["category"]] = cats.get(s["category"], 0) + 1
        print(f"sites: {len(chosen)} {cats}; research sites covered: "
              f"{len({s['research_site'] for s in chosen if s['research_site']})}/14")
        print(f"geometry sha256 (uncompressed): {digest} -> {SITES}")
    elif sys.argv[1:] == ["extract"]:
        feats = extract()
        mil = sum(1 for f in feats if is_military(f["tags"]))
        print(f"candidates: {len(feats)} ({mil} military by tag) -> {CANDIDATES}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
