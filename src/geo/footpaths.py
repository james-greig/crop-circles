"""Extract footpaths from an OpenStreetMap extract, as the frozen plan defines them.

Definition (docs/hypotheses.md, change log 2026-12-20): an OSM way tagged
highway = footway, path, bridleway, steps, cycleway, pedestrian or track, or
any way with a public right-of-way designation; ways tagged access = private
or no are left out unless they carry such a designation.

Two passes keep memory small: the first keeps matching ways and the node
ids they use; the second walks the (id-sorted) nodes once and keeps only
those nodes' coordinates. Output goes to the cache, not the repo (it is
OpenStreetMap data, under the ODbL):

    $CC_CACHE/context/osm/footpaths-<date>.tsv.gz
        way_id, highway, designation, access, coords ("lat,lon;lat,lon;...")

    python3 -I src/geo/footpaths.py [path/to/extract.osm.pbf]
"""

import gzip
import json
import os
import sys
import time
from array import array
from bisect import bisect_left, bisect_right
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geo import osm_pbf  # noqa: E402

CACHE = Path(os.environ.get("CC_CACHE", Path.home() / "research" / "crop-circles-cache"))
DEFAULT_PBF = CACHE / "context" / "osm" / "united-kingdom-261201.osm.pbf"
REPO = Path(__file__).resolve().parents[2]

HIGHWAYS = frozenset({"footway", "path", "bridleway", "steps", "cycleway", "pedestrian", "track"})
PUBLIC = frozenset({"public_footpath", "public_bridleway", "restricted_byway", "byway_open_to_all_traffic"})
CLOSED = frozenset({"private", "no"})
MISSING = -(1 << 31)


def is_footpath(tags):
    if tags.get("designation") in PUBLIC:
        return True
    return tags.get("highway") in HIGHWAYS and tags.get("access") not in CLOSED


def collect_ways(pbf):
    """Pass 1: matching ways as (ids, labels, offsets, refs)."""
    way_ids, labels, offsets, refs = array("q"), [], array("Q", [0]), array("q")
    interned = {}
    for wid, tags, nodes in osm_pbf.ways(pbf, keep=is_footpath):
        label = "\t".join((tags.get("highway", ""), tags.get("designation", ""), tags.get("access", "")))
        way_ids.append(wid)
        labels.append(interned.setdefault(label, label))
        refs.extend(nodes)
        offsets.append(len(refs))
    return way_ids, labels, offsets, refs


def locate_nodes(pbf, need):
    """Pass 2: lat/lon (1e-7 degrees) for each id in the sorted array need."""
    lat = array("i", [MISSING]) * len(need)
    lon = array("i", [MISSING]) * len(need)
    for ids, lats, lons in osm_pbf.dense_nodes(pbf):
        if not ids:
            continue
        lo, hi = bisect_left(need, min(ids)), bisect_right(need, max(ids))
        if lo == hi:
            continue
        if ids == sorted(ids):  # Geofabrik extracts are sorted by id
            for j in range(lo, hi):
                k = bisect_left(ids, need[j])
                if k < len(ids) and ids[k] == need[j]:
                    lat[j], lon[j] = lats[k], lons[k]
        else:
            where = {nid: k for k, nid in enumerate(ids)}
            for j in range(lo, hi):
                k = where.get(need[j])
                if k is not None:
                    lat[j], lon[j] = lats[k], lons[k]
    return lat, lon


def extract(pbf, out):
    t0 = time.time()
    way_ids, labels, offsets, refs = collect_ways(pbf)
    t1 = time.time()
    need = array("q", sorted(set(refs)))
    lat, lon = locate_nodes(pbf, need)
    t2 = time.time()
    stats = Counter()
    kinds = Counter()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part")
    with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=6) as f:
        f.write("way_id\thighway\tdesignation\taccess\tcoords\n")
        for w, wid in enumerate(way_ids):
            pts = []
            for r in refs[offsets[w]:offsets[w + 1]]:
                j = bisect_left(need, r)
                if lat[j] == MISSING:
                    stats["nodes_missing"] += 1
                    continue
                pts.append(f"{lat[j] / 1e7:.7f},{lon[j] / 1e7:.7f}")
            if len(pts) < 2:
                stats["ways_dropped_too_few_nodes"] += 1
                continue
            f.write(f"{wid}\t{labels[w]}\t{';'.join(pts)}\n")
            stats["ways_written"] += 1
            highway, designation, _ = labels[w].split("\t")
            kinds[highway or f"(none; {designation})"] += 1
    tmp.replace(out)
    stats.update(ways_matched=len(way_ids), nodes_needed=len(need),
                 seconds_pass1=round(t1 - t0), seconds_pass2=round(t2 - t1), seconds_total=round(time.time() - t0))
    return dict(stats), dict(kinds)


def main():
    pbf = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PBF
    head = osm_pbf.header(pbf)
    when = time.strftime("%Y-%m-%d", time.gmtime(head.get("replication_timestamp", 0)))
    out = pbf.parent / f"footpaths-{when}.tsv.gz"
    stats, kinds = extract(pbf, out)
    summary = {"source": pbf.name, "osm_data_as_of": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                   time.gmtime(head.get("replication_timestamp", 0))),
               "output": str(out.relative_to(CACHE)), "stats": stats, "by_highway": dict(sorted(kinds.items()))}
    (REPO / "data" / "geo" / "footpaths_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
