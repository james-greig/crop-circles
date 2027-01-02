#!/usr/bin/env python3
"""The tracer with and without the field's help in telling flattened crop from standing, on the same photo: where flattened crop shines unevenly
(vectorise.shine_level, docs/notes/uneven-shine-2027-01.md), or where light changes across the field (field_level, docs/notes/light-on-laid-crop-2026-12.md).

    light_bench.py keys [--lit 440-444] [--rough 440-444] [--hard 440] [--typical 440]
    light_bench.py one KEY --out DIR [--without field_level]    make the photo, trace it both ways, score both: DIR/KEY.json
    light_bench.py report DIR [--csv FILE]

KEY is NAME.CONDITION.SEED. Two conditions of its own, the typical photo with a fault seen on real ones, its strength drawn for each seed:
  glare   flattened crop shines by the way it was laid: it goes up and down by GLARE of the difference between the crops
  slant   the crops look more alike than usual, and the light changes across the main ring by SLANT of the difference between them
Both change the light along the colour that parts the crops: light that brightens every colour alike is cancelled by the tracer's colour mix.
Besides rough_bench.py's scores, "overlap" is the flattened area drawn against the true design (area in both over area in either)."""

import argparse
import csv
import json
import sys
import tempfile
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from benchmark import designs, render, rough_bench as rb, run as bench, score  # noqa: E402
from geometry import vectorise as vz  # noqa: E402

# As measured in the tracer's own colour mix on the photos that failed: the flattened crop's spread 0.27 to 0.7 of what parts the crops (a swing's spread is
# 0.7 of it), the light's change across the ring 0.6 to 1.05 of it, on photos where the crops are 3 to 4 of the standing crop's spreads apart
GLARE, SLANT = (0.4, 0.9), (0.6, 1.1)
APART = {"glare": (0.6, 1.0), "slant": (0.3, 0.5)}          # the crops' difference, as a share of a typical photo's
LIT = ("glare", "slant")
WHOLE = "whole_disc"        # nothing but one flattened disc in its ring's place


_named = bench.case_named


def case_named(name):
    if name != WHOLE:
        return _named(name)
    case = dict(_named("bare_ring"))
    ring = max((s for s in case["design"]["shapes"] if s["type"] == "ring"), key=lambda s: s["r_out"])
    disc = {k: v for k, v in ring.items() if k not in ("r_in", "r_out")}
    return dict(case, name=WHOLE, design=dict(case["design"], shapes=[dict(disc, type="circle", r=ring["r_out"])]))


def scene(name, cond, seed):
    case = case_named(name)
    if cond not in LIT:
        return render.scene(case, cond, seed)
    rng = np.random.default_rng([seed, 4401])
    apart = rng.uniform(*APART[cond])
    towards = (apart * (render.FLAT_BGR - render.STANDING_BGR)).astype(np.float32)
    with mock.patch.object(render, "FLAT_BGR", render.STANDING_BGR + towards):
        sc = render.scene(case, "typical", seed)            # the camera, too, is a typical photo's
    shapes, g, half = case["design"]["shapes"], sc["gppm"], sc["half"]
    if cond == "glare":
        lay = render.lay_angle(shapes, g, half, build=case["build"])
        sun = rng.uniform(0, np.pi)
        light = np.where(np.isnan(lay), 0, rng.uniform(*GLARE) * np.cos(2 * (np.nan_to_num(lay) - sun)))
        light = light * render.cover(shapes, g, half, build=case["build"])      # lay_angle speaks for standing shapes too; only flattened crop shines
    else:
        r = max(s.get("r_out", s.get("r", 0)) for s in shapes)
        (X, Y), a = render.ground_xy(g, half), rng.uniform(0, 2 * np.pi)
        light = rng.uniform(*SLANT) * (X * np.cos(a) + Y * np.sin(a)) / (2 * r)
    return dict(sc, ground=sc["ground"] + light.astype(np.float32)[..., None] * towards)


TOLD = {"shine_level": "level_from_shine", "field_level": "level_from_field"}         # the step left out of the "old" trace, and what it writes in info


def one(key, folder, without="shine_level"):
    name, cond, seed = key.rsplit(".", 2)
    rb.open_seed(int(seed))
    cv2.setNumThreads(1)
    shot, given, traced = {}, {}, {}
    take, whole = render.photo, vz.vectorise

    def photo(*a, **k):
        shot.update(take(*a, **k))
        return dict(shot)

    def both(bgr, f, *a, **k):
        given.update(f=dict(f, A=None, Ainv=None))
        traced["new"] = whole(bgr, f, *a, **k)
        if TOLD[without] in traced["new"]["info"]:
            with mock.patch.object(vz, without, lambda *a: None):
                traced["old"] = whole(bgr, f, *a, **k)
        else:
            traced["old"] = traced["new"]
        return traced["new"]
    sc = scene(name, cond, int(seed))
    bench.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
    row = {"key": key}
    try:
        with tempfile.TemporaryDirectory(dir=str(bench.BENCH_ROOT)) as tmp, mock.patch.object(render, "photo", photo), \
                mock.patch.object(vz, "vectorise", both):
            got = bench.stage_b(sc, Path(tmp), bench.SUPPORTED_FID.format(int(seed) % 10000), idealise=False)[1]["traced"]
        cam, f = shot["camera"], given["f"]
        about = {"case": name, "condition": cond, "seed": int(seed), "H": got["H"], "lens": got["lens"], "gppm": sc["gppm"], "half": sc["half"],
                 "camera": {"H": np.asarray(cam["H"]).tolist(), "k": float(cam["k"]), "centre": np.asarray(cam["centre"]).tolist(),
                            "diag": float(cam["diag"]), "size": [int(v) for v in cam["size"]]},
                 "tramlines": [[p.tolist(), u.tolist()] for p, u in sc["tramlines"]]}
        row["used"] = traced["new"]["info"].get(TOLD[without])
        with mock.patch.object(bench, "case_named", case_named):
            for v, res in traced.items():
                tr = rb.Truth(dict(about, today={"shapes": res["shapes"], "A": res["round_affine"], "frame": f}), sc["damage_mask"].astype(bool), key)
                now = rb.today_edges(tr)
                found = rb.edges_found(tr, now)
                go = bench._to_trace(bench._corrected(tr.cam, about["H"], about["lens"]), f, res["round_affine"])
                row[v] = {"edges": found, "shapes": rb.shapes_found([dict(e, found=q) for e, q in zip(tr.edges, found)]),
                          "metres": rb.metres(tr, now, rb.shown(res["shapes"])), "overlap": score.score(sc, res["shapes"], go)["iou"]}
    except (Exception, SystemExit) as e:
        import traceback
        row = {"key": key, "error": f"{type(e).__name__}: {e}"[:300], "where": traceback.format_exc()[-900:]}
    Path(folder).mkdir(parents=True, exist_ok=True)
    (Path(folder) / f"{key}.json").write_text(json.dumps(score.plain(row)))
    return row


def report(folder, out=None):
    rows = [json.loads(p.read_text()) for p in sorted(Path(folder).glob("*.json"))]
    bad, rows = [r for r in rows if "error" in r], [r for r in rows if "error" not in r]
    two = ("old", "new")
    for cond in sorted({r["key"].split(".")[1] for r in rows}):
        rs = [r for r in rows if r["key"].split(".")[1] == cond]
        used = [r for r in rs if r["used"]]
        print(f"\n{cond}: {len(rs)} photos, the field used on {len(used)}")
        print("  overlap, mean: " + " -> ".join(f"{np.mean([r[v]['overlap'] for r in rs]):.3f}" for v in two)
              + "; under 0.7 on " + " -> ".join(str(sum(r[v]["overlap"] < 0.7 for r in rs)) for v in two)
              + f"; where used, better by 0.01 on {sum(r['new']['overlap'] > r['old']['overlap'] + 0.01 for r in used)}, "
              f"worse on {sum(r['new']['overlap'] < r['old']['overlap'] - 0.01 for r in used)}")
        for what in ("shapes", "edges"):
            print(f"  {what} found, of {sum(len(r['old'][what]) for r in rs)}: " + " -> ".join(str(sum(sum(r[v][what]) for r in rs)) for v in two))
        for u in rb.UNDER:
            print(f"  line on {u}, m: " + " -> ".join(f"{sum(r[v]['metres'][u] for r in rs):.0f}" for v in two))
    for r in rows:
        if r["new"]["overlap"] < r["old"]["overlap"] - 0.01 or sum(r["new"]["shapes"]) < sum(r["old"]["shapes"]):
            print(f"worse on {r['key']}: overlap {r['old']['overlap']:.3f} -> {r['new']['overlap']:.3f}, shapes {sum(r['old']['shapes'])} -> {sum(r['new']['shapes'])}; {r['used']}")
    for r in bad:
        print("failed:", r["key"], r["error"])
    if out:
        with open(out, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            cols = ("overlap", "shapes", "edges", *(u.replace(" ", "_") + "_m" for u in rb.UNDER))
            w.writerow(["photo", "used"] + [f"{v}_{k}" for v in two for k in cols] + ["error"])
            for r in rows:
                w.writerow([r["key"], (r["used"] or {}).get("why", "")] + [x for v in two for x in (
                    round(r[v]["overlap"], 4), sum(r[v]["shapes"]), sum(r[v]["edges"]), *(round(r[v]["metres"][u], 1) for u in rb.UNDER))] + [""])
            for r in bad:
                w.writerow([r["key"], ""] + [""] * 2 * len(cols) + [r["error"]])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("keys")
    for c in ("lit", "rough", "hard", "typical"):
        p.add_argument(f"--{c}", type=bench.seeds_arg, default=[])
    p = sub.add_parser("one")
    p.add_argument("key")
    p.add_argument("--out", required=True)
    p.add_argument("--without", choices=sorted(TOLD), default="shine_level")
    p = sub.add_parser("report")
    p.add_argument("dir")
    p.add_argument("--csv")
    a = ap.parse_args()
    if a.cmd == "keys":
        suite = [c["name"] for c in designs.library() if "empty" not in c["tags"]]
        some = [WHOLE, "pinwheel", "standing_islands", "star", "flower", "spokes", "concentric_rings", "ring_6_discs"]
        print("\n".join([f"{n}.{c}.{s}" for s in a.lit for c in LIT for n in some] + rb.keys(a.rough)
                        + [f"{n}.{c}.{s}" for c, ss in (("hard", a.hard), ("typical", a.typical)) for s in ss for n in suite]))
    elif a.cmd == "one":
        r = one(a.key, a.out, a.without)
        if "error" in r:
            raise SystemExit(f"{a.key}: {r['error']}")
    else:
        report(a.dir, a.csv)


if __name__ == "__main__":
    main()
