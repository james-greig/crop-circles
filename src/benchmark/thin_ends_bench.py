"""Do thin bars keep their area in the tidied layer? The tracer as it was against the tracer that never puts two points of one
shape in one place (vectorise.exact_symmetry), on the same photos.

    python src/benchmark/thin_ends_bench.py one <case> <condition> [--seed 6] --out DIR
    python src/benchmark/thin_ends_bench.py all [--jobs 4] --out DIR
    python src/benchmark/thin_ends_bench.py report DIR [--csv FILE] [--md FILE]

One run photographs a design, corrects and traces it as a real one goes (run.stage_b), and draws the tidied layer both ways. Where the
two put every point in the same place the drawing is the same, and is made once.
The new designs and what had to hold were settled before any run: docs/notes/thin-bars-2026-12.md.
"""

import argparse
import csv
import json
import math
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from benchmark import finer_centre_bench as fb, render, run, score, symmetry_bench as sb, symmetry_rule_bench as rb  # noqa: E402
from benchmark.designs import OUTER, arc, case, circle, path, polar, polygon, ring  # noqa: E402
from geometry import shapes as shp, vectorise as vz  # noqa: E402

WAYS = ("old", "new")
CONDITIONS = rb.CONDITIONS
NEW_SEEDS, OLD_SEED = (6, 7), 6


# ---------------------------------------------------------------- the designs

def new():
    """New designs with thin or finely stepped parts, not used to find the fault: {name: case}."""
    out = {}

    def add(name, shapes):
        out[name] = case(name, "thin bars", [ring(*OUTER)] + shapes, tags=["symmetry"])
    every = lambda n, turn=0.0: [turn + 360 * k / n for k in range(n)]  # noqa: E731

    def slat(a, r0, r1, wide, aside=0.0, wide1=None):
        """A straight bar from r0 to r1 out along angle a, aside metres to one side, wide (at its end wide1) metres across."""
        t = math.radians(a)
        at = lambda x, y: (x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t))  # noqa: E731
        w1 = wide if wide1 is None else wide1
        return polygon([at(r0, aside - wide / 2), at(r1, aside - w1 / 2), at(r1, aside + w1 / 2), at(r0, aside + wide / 2)])
    add("three_slats", [slat(a, 6.0, 25.0, 0.45) for a in every(3, 14)] + [circle(0, 0, 3.5)])
    add("five_slats_aside", [slat(a, 4.0, 22.0, 0.4, aside=6.0) for a in every(5, 40)])
    add("six_needles", [slat(a, 9.0, 26.0, 0.7, wide1=0.3) for a in every(6, 21)] + [circle(0, 0, 5.0)])
    add("eight_spokes", [slat(a, 7.0, 27.0, 0.35) for a in every(8, 9)] + [circle(0, 0, 4.0)])
    add("two_long_bars", [slat(a, -20.0, 24.0, 0.5, aside=7.0) for a in (33, 213)] + [circle(*polar(17.0, a), 3.0) for a in (123, 303)])
    add("four_thin_arcs", [arc(17.0, 17.5, a, a + 65) for a in every(4, 25)] + [circle(*polar(10.0, a), 2.5) for a in every(4, 25)])
    add("three_thin_corners", [path([polar(5.0, a), polar(16.0, a + 35), polar(26.0, a)], 0.45) for a in every(3, 52)])
    add("twelve_slivers", [slat(a, 12.0, 26.0, 1.0, wide1=0.1) for a in every(12, 3)] + [circle(0, 0, 8.0)])
    # wide parts with corners close together: a step of 0.4 m in a side, and parts 0.4 m from one another
    add("four_steps", [polygon([_turn(p, a) for p in ((8, -4), (24, -4), (24, 4), (16, 4), (16, 3.6), (8, 3.6))]) for a in every(4, 17)])
    add("six_close", [polygon([_turn(p, a) for p in ((x, -5), (x + 6, -5), (x + 6, 5), (x, 5))]) for a in every(3, 70) for x in (11.0, 17.4)])
    return out


def _turn(p, deg):
    a = math.radians(deg)
    return (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))


NEW = tuple(new())


def cases():
    return dict(rb.cases(), **new())


def runs():
    """Every run of the check: the new designs on every kind of photo; each older design on one kind, taken in turn."""
    return ([(c, k, s) for s in NEW_SEEDS for c in NEW for k in CONDITIONS]
            + [(c, CONDITIONS[i % len(CONDITIONS)], OLD_SEED) for i, c in enumerate(fb.names())])


# ---------------------------------------------------------------- the two ways

def exact_as_it_was(shapes, centre, n, mirror_dir=None, tol=vz.EXACT_TOL_M, only=None):
    """vectorise.exact_symmetry as it was until 2026-12-27: any points within tol were put in one place. Kept to compare with."""
    O = np.asarray(centre, float)
    G = vz._group(n, mirror_dir)
    refs = []           # (shape index, key, index) for every point that moves
    pts = []
    for si, sh in enumerate(shapes):
        if only is not None and si not in only:
            continue
        if sh["type"] in ("polygon", "path"):
            for k, p in enumerate(sh["points"]):
                refs.append((si, "points", k)); pts.append(p)
            for k, m in enumerate(sh.get("mids") or []):
                if m is not None:
                    refs.append((si, "mids", k)); pts.append(m)
        elif sh["type"] in ("circle", "ring", "arc"):
            refs.append((si, "centre", 0)); pts.append((sh["cx"], sh["cy"]))
    if not pts:
        return {"points": 0, "distinct": 0}
    P = np.asarray(pts, float) - O
    clusters = []       # [sum of aligned points, count, first aligned point]
    member = []         # (cluster, map g with g p ~ cluster point)
    for p in P:
        if np.hypot(*p) < tol:
            member.append((None, None))
            continue
        imgs = [g @ p for g in G]
        best = None
        for ci, (tot, cnt, first) in enumerate(clusters):
            m = tot / cnt
            d = [float(np.hypot(*(q - m))) for q in imgs]
            j = int(np.argmin(d))
            if d[j] < tol and (best is None or d[j] < best[0]):
                best = (d[j], ci, j)
        if best is None:
            clusters.append([imgs[0].copy(), 1, imgs[0]])
            member.append((len(clusters) - 1, 0))
        else:
            _, ci, j = best
            clusters[ci][0] += imgs[j]
            clusters[ci][1] += 1
            member.append((ci, j))
    radii = {}
    for (si, key, k), (ci, j) in zip(refs, member):
        if key == "centre" and ci is not None:
            radii.setdefault(ci, []).append(si)
    for (si, key, k), (ci, j) in zip(refs, member):
        sh = shapes[si]
        q = O if ci is None else O + G[j].T @ (clusters[ci][0] / clusters[ci][1])
        q = [round(float(q[0]), 3), round(float(q[1]), 3)]
        if key == "centre":
            sh["cx"], sh["cy"] = q
        else:
            sh[key][k] = q
    for ci, sis in radii.items():
        if len(sis) > 1:
            for key in ("r", "r_in", "r_out"):
                vals = [shapes[i][key] for i in sis if key in shapes[i]]
                if len(vals) == len(sis):
                    for i in sis:
                        shapes[i][key] = round(float(np.mean(vals)), 3)
    return {"points": len(pts), "distinct": len(clusters) + any(c is None for c, _ in member)}


def area(s):
    p = shp.outline(s, 0.1) if any(s.get("mids") or []) else s["points"]
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, list(p[1:]) + [p[0]]))) / 2


def crosses_itself(points):
    """Whether two sides of an outline that do not touch cross."""
    n, side = len(points), lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    e = [(points[i], points[(i + 1) % n]) for i in range(n)]
    return any(side(*e[i], e[j][0]) * side(*e[i], e[j][1]) < 0 and side(*e[j], e[i][0]) * side(*e[j], e[i][1]) < 0
               for i in range(n) for j in range(i + 2, n) if (i, j) != (0, n - 1))


def trace_ways(args):
    """{way: (tidied trace, areas lost to the exact step, outlines newly crossing themselves)}, None where no order is taken; whether they differ"""
    real, out = {"old": exact_as_it_was, "new": vz.exact_symmetry}, {}
    differ = []
    for way in ("new", "old"):
        said = {"thinned": 0, "crossed": 0}

        def step(shapes, *a, **k):
            was = json.loads(json.dumps(shapes))
            r = real[way](shapes, *a, **k)      # noqa: B023
            if way == "new":                    # noqa: B023
                other = json.loads(json.dumps(was))
                exact_as_it_was(other, *a, **k)
                differ.append(other != shapes)
            for x, y in zip(was, shapes):
                if x["type"] == "polygon":
                    said["thinned"] += area(y) < 0.5 * area(x)      # noqa: B023
                    said["crossed"] += crosses_itself(y["points"]) and not crosses_itself(x["points"])     # noqa: B023
            return r
        if way == "old" and not any(differ):
            out["old"] = out["new"]
            break
        with mock.patch.object(vz, "exact_symmetry", step):
            r = vz.vectorise(*args, idealise=True)
        if not r["info"]["symmetry"]["applied"]:
            return dict.fromkeys(WAYS), False
        out[way] = (r, said)
    return out, any(differ)


def run_one(name, cond, seed, out_dir):
    if seed not in rb.SEEDS_ALLOWED:
        raise SystemExit("only seeds 1 to 14 may be used here")
    cv2.setNumThreads(1)
    c, t0 = cases()[name], time.time()
    out = {"case": name, "condition": cond, "seed": seed}
    got, real = {}, vz.vectorise

    def spy(*a, **k):
        with mock.patch.object(vz, "vectorise", real):
            got["measured"], (got["tidied"], out["differ"]) = vz.vectorise(*a), trace_ways(a)
        return got["measured"]
    try:
        sc = render.scene(c, cond, seed)
        run.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(run.BENCH_ROOT)) as tmp, mock.patch.object(vz, "vectorise", spy):
            layers, _ = run.stage_b(sc, Path(tmp), run.SUPPORTED_FID.format(seed), idealise=False)
        shapes, to = layers["measured"]
        elems = score.elements(c, sc["gppm"], sc["half"], c["build"])
        out["measured"], out["tidied"] = sb.judge(sc, shapes, to, elems), {}
        for way in WAYS:
            if got["tidied"][way] is None:
                out["tidied"][way] = None
                continue
            r, said = got["tidied"][way]
            if r["round_affine"] != got["measured"]["round_affine"]:
                raise RuntimeError("the tidied trace was rounded otherwise than the measured one")
            s = r["info"]["symmetry"]
            out["tidied"][way] = dict(sb.judge(sc, r["shapes"], to, elems), order=s["order"], mirror=s["mirror"], **said)
        out["ok"] = True
    except (Exception, SystemExit) as e:    # a run that fails is a result too
        out.update(ok=False, error=f"{type(e).__name__}: {e}"[:300], traceback=traceback.format_exc()[-1500:])
    out["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.{cond}.{seed}.json").write_text(json.dumps(out) + "\n")
    return out


# ---------------------------------------------------------------- the report

def marks(rs):
    """The note's marks 1 to 4 over the runs with a tidied layer: {mark: (kept, figures)}."""
    say = lambda r: f"{r['case']} {r['condition']} {r['seed']}"  # noqa: E731
    kinds = {k: [say(r) for r in rs if fb.compared(r) in k.split()] for k in ("better", "worse both")}
    n = {w: sum(r["tidied"][w]["thinned"] for r in rs) for w in WAYS}
    crossed = [say(r) for r in rs if r["tidied"]["new"]["crossed"] > r["tidied"]["old"]["crossed"]]
    deep = [say(r) for r in rs if r["tidied"]["new"]["iou"] < r["tidied"]["old"]["iou"] - 0.02]
    sym = [say(r) for r in rs if any(r["tidied"]["old"][k] != r["tidied"]["new"][k] for k in ("order", "mirror"))]
    return {"1. no shape loses over half its area to the exact step": (n["new"] == 0, n),
            "2. no outline newly crosses itself": (not crossed, crossed),
            "3. more better than worse, at most 2% worse, none by 0.02": (len(kinds["better"]) > len(kinds["worse both"]) and len(kinds["worse both"]) <= 0.02 * len(rs) and not deep,
                                                                       {"runs": len(rs), **kinds, "0.02 worse": deep}),
            "4. no order or mirror line changes": (not sym, sym)}


def tables(rs):
    ok = [r for r in rs if r["ok"]]
    q = [r for r in ok if r["tidied"]["old"]]
    lines = [f"{len(ok)} runs of {len(rs)} gave a trace; {len(q)} have a tidied layer; in {sum(r['differ'] for r in q)} of those a point is put elsewhere than before.",
             "", "| Mark | Kept | Figures |", "|---|---|---|"]
    lines += [f"| {k} | {'yes' if a else 'NO'} | {b} |" for k, (a, b) in marks(q).items()]
    lines += ["", "Every run whose drawing differs.", "",
              "| Design | Photos | Seed | Order | Overlap measured | old | new | Invented (m2) old | new | Lost old | new | Shapes thinned old | new | Changed |", "|" + "---|" * 14]
    for r in q:
        a, b = r["tidied"]["old"], r["tidied"]["new"]
        if r["differ"]:
            lines.append(f"| {r['case']} | {r['condition']} | {r['seed']} | {a['order']} | {r['measured']['iou']:.3f} | {a['iou']:.3f} | {b['iou']:.3f} | {a['stray_m2']} | {b['stray_m2']} | "
                         f"{a['lost_shapes']} | {b['lost_shapes']} | {a['thinned']} | {b['thinned']} | {fb.compared(r)} |")
    return lines + [f"| failed: {r['case']} {r['condition']} {r['seed']} | {r['error']} |" for r in rs if not r["ok"]]


def row(r):
    out = {k: r.get(k) for k in ("case", "condition", "seed", "ok", "error", "differ")}
    if r["ok"]:
        for k, s in [("measured", r["measured"])] + [(w, r["tidied"][w] or {}) for w in WAYS]:
            out.update({f"{k}_{m}": s.get(m) for m in ("order", "mirror", "iou", "stray_m2", "lost_shapes", "thinned", "crossed") if k != "measured" or m in s})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    one, al, rp = sub.add_parser("one"), sub.add_parser("all"), sub.add_parser("report")
    one.add_argument("case")
    one.add_argument("condition", choices=CONDITIONS)
    one.add_argument("--seed", type=int, default=OLD_SEED)
    al.add_argument("--jobs", type=int, default=4)
    for p in (one, al):
        p.add_argument("--out", required=True)
    rp.add_argument("dir")
    rp.add_argument("--csv")
    rp.add_argument("--md")
    a = ap.parse_args()
    if a.command == "one":
        r = run_one(a.case, a.condition, a.seed, Path(a.out))
        print(json.dumps({k: r.get(k) for k in ("ok", "error", "seconds", "differ")}))
    elif a.command == "all":
        todo = [(c, k, s) for c, k, s in runs() if not (Path(a.out) / f"{c}.{k}.{s}.json").exists()]
        going = []
        while todo or going:
            while todo and len(going) < a.jobs:
                c, k, s = todo.pop(0)
                going.append(subprocess.Popen([sys.executable, __file__, "one", c, k, "--seed", str(s), "--out", a.out], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            time.sleep(0.5)
            going = [p for p in going if p.poll() is None]
    else:
        rs = sb.load(a.dir)
        md = "\n".join(tables(rs)) + "\n"
        if a.csv:
            rows = [row(r) for r in rs]
            with open(a.csv, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for q in rows for k in q)), lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
        if a.md:
            Path(a.md).write_text(md)
        print(md)


if __name__ == "__main__":
    main()
