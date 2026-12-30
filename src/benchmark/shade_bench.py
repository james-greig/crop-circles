#!/usr/bin/env python3
"""The tracer with and without its rule for shades (vectorise.only_shade), on the same photo (docs/notes/wobbly-outlines-2026-12.md).

    shade_bench.py keys --seeds 231-249 [--hard 231-234] [--typical 231]
    shade_bench.py one KEY --out DIR          make the photo, trace it both ways, score both: DIR/KEY.json
    shade_bench.py report DIR [--csv FILE]

KEY is NAME.CONDITION.SEED. The whole pipeline is run once; the measured layer is traced twice from what it was given. Each piece the rule leaves
out is compared with the field: "flattened" is the share of it that truly is flattened crop. Scores as in rough_bench.py."""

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
from geometry import trace, vectorise as vz  # noqa: E402


def one(key, folder):
    name, cond, seed = key.rsplit(".", 2)
    rb.open_seed(int(seed))
    cv2.setNumThreads(1)
    shot, given, left, traced = {}, {}, [], {}
    take, whole, judge = render.photo, vz.vectorise, vz.only_shade

    def photo(*a, **k):
        shot.update(take(*a, **k))
        return dict(shot)

    def seen(colour, flat, c, colours, ppm):
        hit = judge(colour, flat, c, colours, ppm)
        if hit:
            left.append(c[:, 0, :].astype(float))
        return hit

    def both(bgr, f, *a, **k):
        given.update(f=dict(f, A=None, Ainv=None))
        with mock.patch.object(vz, "crop_colours", lambda *a: None):
            traced["old"] = whole(bgr, f, *a, **k)
        with mock.patch.object(vz, "only_shade", seen):
            traced["new"] = whole(bgr, f, *a, **k)
        return traced["new"]
    sc = render.scene(bench.case_named(name), cond, int(seed))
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
        for v, res in traced.items():
            tr = rb.Truth(dict(about, today={"shapes": res["shapes"], "A": res["round_affine"], "frame": f}), sc["damage_mask"].astype(bool), key)
            now = rb.today_edges(tr)
            found = rb.edges_found(tr, now)
            row[v] = {"edges": found, "shapes": rb.shapes_found([dict(e, found=q) for e, q in zip(tr.edges, found)]),
                      "metres": rb.metres(tr, now, rb.shown(res["shapes"])), "traced": res["shapes"]}
        A, go = traced["new"]["round_affine"], bench._corrected(tr.cam, about["H"], about["lens"])
        go, g, half, row["left_out"] = bench._to_trace(go, f, A), about["gppm"], about["half"], []
        for P in left:
            G = score.to_ground(go, np.array([trace.to_m(f, p) for p in P]))
            m = np.zeros(tr.design.shape, np.uint8)
            cv2.fillPoly(m, [np.round(np.c_[(G[:, 0] + half) * g, (half - G[:, 1]) * g]).astype(np.int32)], 1)
            row["left_out"].append({"m2": float(m.sum()) / g ** 2, "flattened": float(((tr.design > 0) | tr.damage)[m > 0].mean())})
    except (Exception, SystemExit) as e:
        row = {"key": key, "error": f"{type(e).__name__}: {e}"[:300]}
    Path(folder).mkdir(parents=True, exist_ok=True)
    (Path(folder) / f"{key}.json").write_text(json.dumps(score.plain(row)))
    return row


def report(folder, out=None):
    rows = [json.loads(p.read_text()) for p in sorted(Path(folder).glob("*.json"))]
    bad, rows = [r for r in rows if "error" in r], [r for r in rows if "error" not in r]
    for cond in sorted({r["key"].split(".")[1] for r in rows}):
        rs = [r for r in rows if r["key"].split(".")[1] == cond]
        gone = [q for r in rs for q in r["left_out"]]
        print(f"\n{cond}: {len(rs)} photos, traced the same on {sum(r['old']['traced'] == r['new']['traced'] for r in rs)}")
        for what in ("shapes", "edges"):
            print(f"  {what} found, of {sum(len(r['old'][what]) for r in rs)}: " + " -> ".join(str(sum(sum(r[v][what]) for r in rs)) for v in ("old", "new")))
        for u in rb.UNDER:
            print(f"  line on {u}, m: " + " -> ".join(f"{sum(r[v]['metres'][u] for r in rs):.0f}" for v in ("old", "new")))
        print(f"  pieces left out: {len(gone)} on {sum(bool(r['left_out']) for r in rs)} photos, {sum(q['m2'] for q in gone):.0f} m2; "
              f"at least 70% flattened crop in the field: {sum(q['flattened'] >= 0.7 for q in gone)}")
    for r in rows:
        for what in ("shapes", "edges"):
            if sum(r["new"][what]) < sum(r["old"][what]):
                print(f"fewer {what} on {r['key']}: {sum(r['old'][what])} -> {sum(r['new'][what])}")
    for r in bad:
        print("failed:", r["key"], r["error"])
    if out:
        with open(out, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["photo"] + [f"{v}_{k}" for v in ("old", "new") for k in ("shapes", "edges", *(u.replace(" ", "_") + "_m" for u in rb.UNDER))] + ["left_out", "left_out_m2", "error"])
            for r in rows:
                w.writerow([r["key"]] + [x for v in ("old", "new") for x in (sum(r[v]["shapes"]), sum(r[v]["edges"]), *(round(r[v]["metres"][u], 1) for u in rb.UNDER))]
                           + [len(r["left_out"]), round(sum(q["m2"] for q in r["left_out"]), 1), ""])
            for r in bad:
                w.writerow([r["key"]] + [""] * 14 + [r["error"]])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("keys")
    p.add_argument("--seeds", type=bench.seeds_arg, default=[])
    p.add_argument("--hard", type=bench.seeds_arg, default=[])
    p.add_argument("--typical", type=bench.seeds_arg, default=[])
    p = sub.add_parser("one")
    p.add_argument("key")
    p.add_argument("--out", required=True)
    p = sub.add_parser("report")
    p.add_argument("dir")
    p.add_argument("--csv")
    a = ap.parse_args()
    if a.cmd == "keys":
        suite = [c["name"] for c in designs.library()]
        print("\n".join(rb.keys(a.seeds) + [f"{n}.{c}.{s}" for c, ss in (("hard", a.hard), ("typical", a.typical)) for s in ss for n in suite]))
    elif a.cmd == "one":
        r = one(a.key, a.out)
        if "error" in r:
            raise SystemExit(f"{a.key}: {r['error']}")
    else:
        report(a.dir, a.csv)


if __name__ == "__main__":
    main()
