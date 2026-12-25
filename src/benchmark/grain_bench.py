"""Does the crop map (geometry/cropmap.py) read the grain of standing crop as flattened? Truth known.

On two of the real photos most of what map version 6 added over version 5 was standing crop, round bright specks
(docs/notes/map-lean-2026-12.md, "Correction"). The other synthetic photos do not show it: the grain of their standing
crop is about 0.1 of the step in brightness between the two crops, those photos' nearly 0.5. So these are drawn with
grain like theirs. GRAINS holds what was measured on the two, on ground the map reads as broad flattened or as
standing crop. Nothing else is taken from them, and no setting of the map is.

Each photo is an exact overhead view at PPM, with no wheel tracks, camera or correction. The colour mix is the one
recorded for the real photo the grain was measured on. (One learnt afresh from the synthetic photo cancels most of the
grain, and the fault hardly shows.) The designs all have a good deal of flattened crop: with little of it, grain like
this makes the map say "low contrast" everywhere, and nothing is read. What is counted, inside the ring, on the pixels
the map reads:
  speck_m2, speck_pct  standing crop over CLEAR_M from any flattened crop that is read as flattened, and its share of
                       that ground
  edge_false_pct       standing crop nearer than that read as flattened, as a share of true flattened crop
  missed_pct           flattened crop read as standing, as a share of true flattened crop
  err_pct              pixels wrong
  narrow_pct           of flattened crop under NARROW_M wide, the share read as flattened
  gaps_pct             of standing crop under NARROW_M wide, the share read as standing
  found, pieces        thin paths and small discs of which at least half is read as flattened, and how many there are
  read_pct             of the ground inside the ring, the share the map reads

    ~/research/crop-circles-env/bin/python src/benchmark/grain_bench.py --seeds 1-2 --jobs 3 --out DIR
"""

import argparse
import csv
import functools
import json
import math
import multiprocessing
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2                                          # noqa: E402
import numpy as np                                  # noqa: E402

from benchmark import designs, map_bench, render    # noqa: E402
from geometry import cropmap                        # noqa: E402

PPM, HALF_M = 10.0, 45.0            # the two real photos' scale, and how far the picture reaches
CLEAR_M, NARROW_M = 0.3, 1.0
SLOW_M, SHEEN, JPEG = 3.0, 0.06, 95     # slower change in the light, laid crop's shading, the photo's JPEG quality
# mix: the colour mix (R, G, B). standing, field, flat: BGR of standing crop inside the ring, of the field outside it
# and of flattened crop. sd: the grain's spread in brightness on each; px: its size (Gaussian sd) on standing and on
# flattened crop; blue: how much more blue swings with it than green and red do on flattened crop. colour: the spread of
# the noise in colour alone (blue, red) on standing and on flattened crop; colour_px: its size. slow: the slower change.
GRAINS = {
    "strong": {"mix": (0.762, 0.082, -0.642), "standing": (96, 124, 132), "field": (96, 124, 129),
               "flat": (177, 203, 206), "sd": (38, 34, 19), "px": (0.61, 0.66), "blue": 0.18,
               "colour": ((4.4, 2.4), (6.4, 1.9)), "colour_px": 1.0, "slow": 5},
    "close": {"mix": (-0.212, 0.851, -0.481), "standing": (96, 113, 120), "field": (73, 89, 96),
              "flat": (144, 160, 165), "sd": (23, 17, 20), "px": (0.61, 0.6), "blue": 0.03,
              "colour": ((1.0, 0.3), (1.5, 0.9)), "colour_px": 1.4, "slow": 5},
}


def at(r, a):
    return [r * math.cos(math.radians(a)), r * math.sin(math.radians(a))]


def disc(r, a, size):
    x, y = at(r, a)
    return {"type": "circle", "cx": x, "cy": y, "r": size}


def windows():
    """A flattened disc with standing windows in it, every other one striped, as CC-2021-GB-0017 has."""
    broad = [{"type": "ring", "cx": 0, "cy": 0, "r_in": 29.0, "r_out": 30.0}, disc(0, 0, 19.0)]
    thin = []
    for k in range(16):
        a = 22.5 * k
        broad.append({"type": "polygon", "fill": "standing",
                      "points": [at(11, a - 8.5), at(11, a + 8.5), at(14.2, a + 8.5), at(14.2, a - 8.5)]})
        if k % 2:
            thin += [{"type": "path", "width": 0.4, "points": [at(r, a - 7), at(r, a + 7)]} for r in (12.0, 13.2)]
    return broad, thin + [disc(23, a, r) for a, r in ((20, 3.0), (110, 1.5), (200, 1.0), (290, 0.6))]


def paths():
    """A broad disc, and round it thin paths and small discs of every size, standing alone."""
    thin = [{"type": "path", "width": w, "points": [at(20.5, a), at(27, a)]}
            for a, w in zip(range(0, 360, 45), (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0))]
    thin += [disc(24, a + 22.5, r) for a, r in zip(range(0, 360, 45), (0.3, 0.4, 0.5, 0.6, 0.75, 0.9, 1.1, 1.3))]
    return [{"type": "ring", "cx": 0, "cy": 0, "r_in": 29.0, "r_out": 30.0}, disc(0, 0, 18.0)], thin


def bands():
    """Broad flattened rings with standing gaps between them from 0.4 to 3 m wide."""
    broad, r = [{"type": "ring", "cx": 0, "cy": 0, "r_in": 28.9, "r_out": 30.0}], 27.9
    for gap in (0.4, 0.6, 0.8, 1.2, 2.0, 3.0):
        broad.append({"type": "ring", "cx": 0, "cy": 0, "r_in": r - 2.2, "r_out": r})
        r -= 2.2 + gap
    return broad, [disc(0, 0, 1.0)]


OWN = {"windows": windows, "paths": paths, "bands": bands}      # each: (broad shapes, thin or small ones)
DESIGNS = (*OWN, "standing_islands", "flower")


def case(name):
    if name not in OWN:
        return designs.by_name()[name]
    broad, thin = OWN[name]()
    return {"name": name, "design": {"shapes": broad + thin}, "build": None}


@functools.lru_cache(2)
def drawn(name):
    """(share of each pixel flattened, direction of lay, each thin or small piece alone) at PPM."""
    c, up = case(name), 2
    cut = lambda a: a[(d := (len(a) - int(2 * HALF_M * PPM * up)) // 2):len(a) - d, d:len(a) - d]  # noqa: E731
    shapes = c["design"]["shapes"]
    small = lambda a: cv2.resize(a, None, fx=1 / up, fy=1 / up, interpolation=cv2.INTER_AREA)  # noqa: E731
    share = lambda q: small(cut(render.cover(q, PPM * up, build=c["build"])).astype(np.float32))  # noqa: E731
    lay = cut(render.lay_angle(shapes, PPM * up, build=c["build"]))[::up, ::up]
    return share(shapes), lay, [np.nonzero(share([s]) > 0.5) for s in (OWN[name]()[1] if name in OWN else [])]


def photo(name, grain, seed):
    """{"image", "flat" (truth), "frame", "ring", "centre", "inside", "mix", "pieces"} of one photo."""
    g, (share, lay, pieces) = GRAINS[grain], drawn(name)
    n = len(share)
    rng = np.random.default_rng([seed, 79])
    f = render.overhead_frame(PPM, (n, n))
    ring, centre = map_bench.ring_of(case(name))
    X, Y = render.frame_to_ground(f, *np.meshgrid(np.arange(n, dtype=float), np.arange(n, dtype=float)))
    inside = np.hypot(X - centre[0], Y - centre[1]) < ring[0]

    def field(px):
        a = render._noise_field(rng, (n, n), px, 1.0)
        return a / a.std()
    stand = np.where(inside[..., None], g["standing"], g["field"]).astype(np.float32)
    sheen = np.where(np.isnan(lay), 0.0, np.cos(2 * (np.nan_to_num(lay) - 0.6))) * SHEEN
    s = share[..., None]
    img = stand * (1 - s) + np.array(g["flat"], np.float32) * (1 + sheen[..., None]) * s
    fine, laid = field(g["px"][0]), g["sd"][2] * field(g["px"][1])
    img += (np.where(inside, g["sd"][0], g["sd"][1]) * fine * (1 - share) + laid * share
            + g["slow"] * field(SLOW_M * PPM))[..., None]
    img[..., 0] += g["blue"] * laid * share
    for c, stands, lies in zip((0, 2), *g["colour"]):       # blue, red
        img[..., c] += (stands * (1 - share) + lies * share) * field(g["colour_px"])
    ok, buf = cv2.imencode(".jpg", np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, JPEG])
    return {"image": cv2.imdecode(buf, cv2.IMREAD_COLOR), "flat": share > 0.5, "frame": f, "ring": ring,
            "centre": centre, "inside": inside, "mix": g["mix"], "pieces": pieces}


def count(m, ph):
    flat, read = ph["flat"], np.isfinite(m["p_flat"]) & ph["inside"]
    on = np.nan_to_num(m["p_flat"]) > 0.5
    clear = cv2.distanceTransform((~flat).astype(np.uint8), cv2.DIST_L2, 5) > CLEAR_M * PPM
    brush = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(NARROW_M * PPM) + 1,) * 2)
    broad = lambda a: cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_OPEN, brush).astype(bool)  # noqa: E731
    thin, gaps = flat & ~broad(flat) & read, ~flat & ~broad(~flat) & read
    share = lambda a, b: round(100 * float(a.sum()) / max(1, int(b.sum())), 3)  # noqa: E731
    speck, ground, true = on & clear & read, clear & read, flat & read
    return {"speck_m2": round(float(speck.sum()) / PPM ** 2, 2), "speck_pct": share(speck, ground),
            "edge_false_pct": share(on & ~flat & ~clear & read, true), "missed_pct": share(~on & true, true),
            "err_pct": share((on != flat) & read, read),
            "narrow_pct": share(on & thin, thin) if thin.sum() > 50 else None,
            "gaps_pct": share(~on & gaps, gaps) if gaps.sum() > 50 else None,
            "found": sum(bool(on[q].mean() >= 0.5) for q in ph["pieces"]), "pieces": len(ph["pieces"]),
            "read_pct": share(read, ph["inside"])}


def run(name, grain, seed, odds=None):
    """The counts for one photo, by map version: {version: count}. odds: {version: an edge step in place of
    cropmap.edge_odds} (default: the map as it is)."""
    ph = photo(name, grain, seed)
    out, own = {}, cropmap.edge_odds
    try:
        for v, step in (odds or {str(cropmap.VERSION): own}).items():
            cropmap.edge_odds = step
            m = cropmap.crop_map(ph["image"], ph["frame"], ph["mix"], ph["ring"], [], centre_m=ph["centre"])
            out[v] = count(m, ph)
    finally:
        cropmap.edge_odds = own
    return out


def _job(a):
    cv2.setNumThreads(1)
    name, grain, seed, out = a
    rows = [dict(design=name, grain=grain, seed=seed, version=v, **c) for v, c in run(name, grain, seed).items()]
    (Path(out) / f"{name}.{grain}.{seed}.json").write_text(json.dumps(rows))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", default="1-2")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    lo, _, hi = a.seeds.partition("-")
    Path(a.out).mkdir(parents=True, exist_ok=True)
    jobs = [(d, g, s, a.out) for s in range(int(lo), int(hi or lo) + 1) for g in GRAINS for d in DESIGNS]
    with multiprocessing.get_context("spawn").Pool(a.jobs) as pool:
        rows = [r for q in pool.imap_unordered(_job, jobs) for r in q]
    rows.sort(key=lambda r: (r["grain"], r["design"], r["seed"], r["version"]))
    with open(Path(a.out) / "grain.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for g in GRAINS:
        q = [r for r in rows if r["grain"] == g]
        mean = lambda k: np.mean([r[k] for r in q if r[k] is not None])  # noqa: E731
        print(g, len(q), "photos:", ", ".join(f"{k} {mean(k):.2f}" for k in q[0] if k.endswith(("_m2", "_pct"))),
              f"found {sum(r['found'] for r in q)} of {sum(r['pieces'] for r in q)}")


if __name__ == "__main__":
    main()
