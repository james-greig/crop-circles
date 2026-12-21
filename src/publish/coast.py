"""Make the coastlines and borders the catalogue's globe draws.

    python3 src/publish/coast.py countries-50m.json

Input: Natural Earth 1:50m countries (public domain) as TopoJSON, from the
world-atlas package (https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-50m.json).
Output: site/public/formations/coast.json, committed, since it changes only
if we change the input:

    {"scale": 100, "coast": [line, ...], "borders": [line, ...]}

Each line is a flat list [lon0, lat0, dlon1, dlat1, ...] in hundredths of a
degree, the first point absolute and the rest differences from the one before.
An arc used by one country is coast; one shared by two is a land border.
"""

import json
import sys
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "site" / "public" / "formations" / "coast.json"
SCALE = 100  # hundredths of a degree, about 1 km: finer than 1:50m data


def decode_arcs(topo):
    """TopoJSON quantised, delta-encoded arcs -> lists of (lon, lat)."""
    t = topo.get("transform")
    out = []
    for arc in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy, *_ in arc:
            if t:
                x, y = x + dx, y + dy
                pts.append((x * t["scale"][0] + t["translate"][0], y * t["scale"][1] + t["translate"][1]))
            else:
                pts.append((dx, dy))
        out.append(pts)
    return out


def arc_uses(topo):
    uses = Counter()

    def walk(arcs):
        for a in arcs:
            if isinstance(a, list):
                walk(a)
            else:
                uses[a if a >= 0 else ~a] += 1

    for g in topo["objects"]["countries"]["geometries"]:  # not "land", which repeats the coast
        walk(g.get("arcs", []))
    return uses


def encode(pts):
    flat, px, py = [], 0, 0
    for i, (lon, lat) in enumerate(pts):
        x, y = round(lon * SCALE), round(lat * SCALE)
        if i and (x, y) == (px, py):
            continue
        flat += [x, y] if i == 0 else [x - px, y - py]
        px, py = x, y
    return flat


def build(topo):
    arcs = decode_arcs(topo)
    uses = arc_uses(topo)
    coast, borders = [], []
    for i, pts in enumerate(arcs):
        line = encode(pts)
        if len(line) >= 4:
            (borders if uses[i] > 1 else coast).append(line)
    return {"scale": SCALE, "source": "Natural Earth 1:50m (public domain), via world-atlas 2.0.2",
            "coast": coast, "borders": borders}


if __name__ == "__main__":
    data = build(json.loads(Path(sys.argv[1]).read_text()))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, separators=(",", ":")))
    print(f"{OUT.relative_to(OUT.parents[3])}: {len(data['coast'])} coast and "
          f"{len(data['borders'])} border lines, {OUT.stat().st_size / 1e3:.0f} kB")
