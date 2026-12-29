"""Does the tidied layer draw false details? The tracer as it was on 2026-12-28 against the tracer now, on the same photos.

    python src/benchmark/held_drawings_bench.py one <case> <condition> --seed 5 --out DIR
    python src/benchmark/held_drawings_bench.py all [--jobs 4] --out DIR            (the check: runs())
    python src/benchmark/held_drawings_bench.py all --seeds 1-3 [--cases a,b] [--conditions ...] --out DIR
    python src/benchmark/held_drawings_bench.py report DIR [--csv FILE] [--md FILE]

One run photographs a design, corrects and traces it as a real one goes (run.stage_b), and draws the tidied layer both ways.
Overlap hardly sees a knob on a point or a gap at a corner, so the edges are measured too (edge_off).
What had to hold was settled before the check: docs/notes/held-drawings-2026-12.md.
"""

import argparse
import csv
import json
import math
import pickle
import statistics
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
from geometry import vectorise as vz  # noqa: E402

WAYS = ("old", "new")
CONDITIONS = ("clean", "typical", "hard", "rough")
OWN_SEEDS = range(204, 223)                         # the check's, used once
SEEDS_OPEN = tuple(rb.SEEDS_ALLOWED) + tuple(OWN_SEEDS)
OFF_M = 0.3                                         # an edge further than this from any true edge is a false detail
CLEAR_OFF = 1.0                                     # clearly better or worse: this many per cent of the edges


# ---------------------------------------------------------------- the designs

def new():
    """New designs built as the held formations are: {name: case}. The kind of part is taken from them, no size or count is."""
    out = {}

    def add(name, shapes):
        out[name] = case(name, "held drawings", [ring(*OUTER)] + shapes, tags=["symmetry"])
    every = lambda n, turn=0.0: [turn + 360 * k / n for k in range(n)]  # noqa: E731
    # cells of two straight walls and a curved end that joins them (CC-2020-GB-0005)
    add("ten_walled_cells", [q for a in every(10, 7) for q in (path([polar(9.0, a - 14), polar(25.0, a - 8)], 1.0), path([polar(9.0, a + 14), polar(25.0, a + 8)], 1.0),
                                                              arc(24.0, 25.2, a - 9, a + 9))] + [circle(0, 0, 5.0)])
    # triangles that meet at their points, in a ring of them (CC-2021-GB-0004)
    add("six_touching_points", [polygon([polar(13.0, a - 30), polar(13.0, a + 30), polar(27.0, a)]) for a in every(6, 11)])
    # triangles with one point on a disc and two on their neighbours (CC-2021-GB-0010)
    add("seven_on_a_disc", [polygon([polar(6.0, a), polar(18.0, a - 180 / 7), polar(18.0, a + 180 / 7)]) for a in every(7, 20)] + [circle(0, 0, 6.3)])
    # short standing cells in a wide ring, round inside and out (CC-2021-GB-0017)
    add("twelve_cells_in_ring", [ring(11.0, 22.0)] + [arc(14.0, 17.5, a - 11, a + 11, fill="standing") for a in every(12, 4)])
    # standing slivers between a ring and the straight sides within it (CC-2023-XX-0002)
    add("six_slivers", [circle(0, 0, 25.0)] + [dict(polygon([polar(23.5, a - 29), polar(23.5, a + 29)] + [polar(23.5, a + 29 - 58 * k / 40) for k in range(1, 40)], "standing"))
                                              for a in every(6, 33)])
    # long tapering strips either side of a slanting band (CC-2021-GB-0015)
    strips = []
    for k in range(5):
        y = 3.0 + 4.0 * k
        strips.append(polygon([(-17 + 4.5 * k, y), (19 - 1.5 * k, y + 0.4), (19 - 1.5 * k, y + 2.2), (-15 + 4.5 * k, y + 2.0)]))
    add("two_banks_of_strips", strips + [polygon([(-x, -y) for x, y in s["points"]]) for s in strips])
    # rows of triangles with straight sides, touching (CC-2022-GB-0011)
    add("five_rows_of_triangles", [polygon([_spun(p, a) for p in t]) for a in every(5, 40)
                                   for t in (((6, -4.2), (6, 4.2), (13, 0)), ((13, -6.0), (13, 0), (20, 0)), ((13, 0), (13, 6.0), (20, 0)), ((20, -5.0), (20, 5.0), (27.5, 0)))])
    return out


def _spun(p, deg):
    a = math.radians(deg)
    return (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))


NEW = tuple(new())
TRUE_NUMBERS = {"six_touching_points": 36, "seven_on_a_disc": 42, "twelve_cells_in_ring": 120, "six_slivers": 30}      # outline_numbers of the design as built


def cases():
    return dict(rb.cases(), **new())


def runs():
    """Every run of the check: the new designs on every kind of photo, each time a seed of its own kind; each older design on one kind, taken in turn."""
    seeds = list(OWN_SEEDS)
    return ([(c, k, s) for s in seeds[:2] for c in NEW for k in CONDITIONS]
            + [(c, CONDITIONS[i % 4], seeds[2 + i % 17]) for i, c in enumerate(fb.names())])


# ---------------------------------------------------------------- the two ways

def as_it_was():
    """Patches that draw the tidied layer as it was before: the copy that fits the averaged map best stands for its set, and
    a short curved edge is kept."""
    smooth = vz.smooth
    return dict(copy_price=lambda *a: None, smooth=lambda *a, averaged=False, **k: smooth(*a, **k))


def asked_once(find):
    """find, not worked out again for the very same input: both ways look for circles on the same maps, half the time a trace takes."""
    seen = {}

    def ask(*a, rings=None, **k):
        key = pickle.dumps((a, sorted(k.items()), rings is None))
        if key not in seen:
            more = None if rings is None else []        # find_circles adds to the list given as rings
            seen[key] = pickle.dumps((find(*a, **k, rings=more), more))
        out, more = pickle.loads(seen[key])
        if rings is not None:
            rings += more
        return out
    return ask


def trace_ways(args):
    """{way: tidied trace, or None where no order is taken}"""
    out, circles = {}, asked_once(vz.find_circles)
    for way in WAYS:
        with mock.patch.multiple(vz, find_circles=circles, **(as_it_was() if way == "old" else {})):
            out[way] = vz.vectorise(*args, idealise=True)
        if not out[way]["info"]["symmetry"]["applied"]:
            return dict.fromkeys(WAYS)
    return out


def outline_numbers(sh):
    """How many numbers a polygon takes to draw: two a corner, one more a curved edge. A false detail costs some."""
    return 2 * len(sh["points"]) + sum(m is not None for m in sh.get("mids") or [])


def edge_off(sc, shapes, to_trace):
    """Per cent of the edges drawn that lie over OFF_M from any true edge, with those true edges that lie so far from any drawn."""
    X, Y = render.ground_xy(sc["gppm"], sc["half"])
    near = np.hypot(X, Y) <= score.shapes_extent(sc["case"]) + 3.0
    a, b = (score._edges((m > 0) & near) for m in (score.trace_mask(shapes, X, Y, to_trace), sc["design_mask"]))
    far = lambda p, q: int((cv2.distanceTransform((~q).astype(np.uint8), cv2.DIST_L2, 5)[p] > OFF_M * sc["gppm"]).sum())  # noqa: E731
    return round(100 * (far(a, b) + far(b, a)) / max(int(a.sum() + b.sum()), 1), 2)


def run_one(name, cond, seed, out_dir):
    if seed not in SEEDS_OPEN:
        raise SystemExit("only seeds 1 to 14 and 204 to 222 may be used here")
    cv2.setNumThreads(1)
    c, t0 = cases()[name], time.time()
    out = {"case": name, "condition": cond, "seed": seed}
    got, real = {}, vz.vectorise

    def spy(*a, **k):
        with mock.patch.object(vz, "vectorise", real):
            got["measured"], got["tidied"] = vz.vectorise(*a), trace_ways(a)
        return got["measured"]
    try:
        sc = render.scene(c, cond, seed)
        run.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(run.BENCH_ROOT)) as tmp, mock.patch.object(vz, "vectorise", spy):
            layers, _ = run.stage_b(sc, Path(tmp), run.SUPPORTED_FID.format(seed), idealise=False)
        shapes, to = layers["measured"]
        elems = score.elements(c, sc["gppm"], sc["half"], c["build"])
        out["measured"], out["tidied"] = dict(sb.judge(sc, shapes, to, elems), edge_off=edge_off(sc, shapes, to)), {}
        for way, r in got["tidied"].items():
            if r is None:
                out["tidied"][way] = None
                continue
            if r["round_affine"] != got["measured"]["round_affine"]:
                raise RuntimeError("the tidied trace was rounded otherwise than the measured one")
            s = r["info"]["symmetry"]
            out["tidied"][way] = dict(sb.judge(sc, r["shapes"], to, elems), order=s["order"], mirror=s["mirror"], edge_off=edge_off(sc, r["shapes"], to),
                                      numbers=sum(outline_numbers(q) for q in r["shapes"] if q["type"] == "polygon"))
            out["tidied"][way]["shapes"] = r["shapes"]
        out["ok"] = True
    except (Exception, SystemExit) as e:    # a run that fails is a result too
        out.update(ok=False, error=f"{type(e).__name__}: {e}"[:300], traceback=traceback.format_exc()[-1500:])
    out["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.{cond}.{seed}.json").write_text(json.dumps(out, default=float) + "\n")
    return out


# ---------------------------------------------------------------- the report

def changed(r):
    """How a run's edges changed: 'worse', 'better' or 'same', by CLEAR_OFF."""
    d = r["tidied"]["old"]["edge_off"] - r["tidied"]["new"]["edge_off"]
    return "better" if d > CLEAR_OFF else "worse" if d < -CLEAR_OFF else "same"


def tag(r):
    return f"{r['case']} {r['condition']} {r['seed']}"


def marks(rs):
    """The note's marks 1 to 5 over the runs with a tidied layer: {mark: (kept, figures)}."""
    mean = lambda q, w, k: round(statistics.mean(r["tidied"][w][k] for r in q), 4) if q else 0.0  # noqa: E731
    own, other = [r for r in rs if r["case"] in NEW], [r for r in rs if r["case"] not in NEW]
    edge, area = [changed(r) for r in rs], [fb.compared(r) for r in rs]
    bad = [r for r, k in zip(rs, area) if k in ("worse", "both")]
    deep = [tag(r) for r in rs if r["tidied"]["new"]["iou"] < r["tidied"]["old"]["iou"] - 0.02]
    sym = [tag(r) for r in rs if any(r["tidied"]["old"][k] != r["tidied"]["new"][k] for k in ("order", "mirror"))]
    clean = [r for r in own if r["case"] in TRUE_NUMBERS]
    right = {w: sum(r["tidied"][w]["numbers"] == TRUE_NUMBERS[r["case"]] for r in clean) for w in WAYS}
    n, e = [mean(own, w, "numbers") for w in WAYS], [mean(own, w, "edge_off") for w in WAYS]
    designs = {c: (mean(q, "old", "edge_off"), mean(q, "new", "edge_off")) for c in NEW for q in [[r for r in own if r["case"] == c]] if q}
    oe, oi = [mean(other, w, "edge_off") for w in WAYS], [mean(other, w, "iou") for w in WAYS]
    return {
        "1. faults gone: right number of corners on 75% of the runs of the four designs": (right["new"] >= 0.75 * len(clean), dict(right, runs=len(clean))),
        "2. new designs: a tenth fewer numbers, false edges no higher, no design up by over 0.25": (
            n[1] <= 0.9 * n[0] and e[1] <= e[0] and all(b <= a + 0.25 for a, b in designs.values()), {"numbers": n, "false edges": e, "by design": designs}),
        "3. edges: at most 2% clearly worse, and no more than are clearly better": (
            edge.count("worse") <= min(0.02 * len(rs), edge.count("better")), {"runs": len(rs), "better": edge.count("better"), "worse": [tag(r) for r, k in zip(rs, edge) if k == "worse"]}),
        "4. older designs no worse on average": (oe[1] <= oe[0] + 0.05 and oi[1] >= oi[0] - 0.0005, {"false edges": oe, "overlap": oi}),
        "5. overlap: at most 2% clearly worse, none 0.02 worse, no order or mirror changed": (
            len(bad) <= 0.02 * len(rs) and not deep and not sym, {"better": area.count("better"), "worse": [tag(r) for r in bad], "0.02 worse": deep, "symmetry": sym})}


def tables(rs):
    ok = [r for r in rs if r["ok"]]
    q = [r for r in ok if r["tidied"]["old"]]
    lines = [f"{len(ok)} runs of {len(rs)} gave a trace; {len(q)} have a tidied layer.", "", "| Mark | Kept | Figures |", "|---|---|---|"]
    lines += [f"| {k} | {'yes' if a else 'NO'} | {b} |" for k, (a, b) in marks(q).items()]
    lines += ["", f"False edges: per cent of the edges over {OFF_M} m from the true ones, or true ones that far from any drawn. Numbers: two a corner, one more a curved edge.", "",
              "| Design | Photos | Seed | Order | False edges measured | old | new | Overlap measured | old | new | Invented (m2) old | new | Lost old | new | Numbers old | new | Edges | Overlap |", "|" + "---|" * 18]
    for r in q:
        m, a, b = r["measured"], r["tidied"]["old"], r["tidied"]["new"]
        lines.append(f"| {r['case']} | {r['condition']} | {r['seed']} | {a['order']} | {m['edge_off']} | {a['edge_off']} | {b['edge_off']} | {m['iou']:.3f} | {a['iou']:.3f} | {b['iou']:.3f} | {a['stray_m2']} | {b['stray_m2']} | "
                     f"{a['lost_shapes']} | {b['lost_shapes']} | {a['numbers']} | {b['numbers']} | {changed(r)} | {fb.compared(r)} |")
    lines += [f"\nNo tidied layer: {tag(r)}" for r in ok if not r["tidied"]["old"]]
    return lines + [f"\nFailed: {tag(r)}: {r['error']}" for r in rs if not r["ok"]]


def row(r):
    out = {k: r.get(k) for k in ("case", "condition", "seed", "ok", "error")}
    if r["ok"]:
        for k, s in [("measured", r["measured"])] + [(w, r["tidied"][w] or {}) for w in WAYS]:
            out.update({f"{k}_{m}": s.get(m) for m in ("order", "mirror", "edge_off", "iou", "stray_m2", "lost_shapes", "numbers") if k != "measured" or m in s})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    one, al, rp = sub.add_parser("one"), sub.add_parser("all"), sub.add_parser("report")
    one.add_argument("case")
    one.add_argument("condition", choices=CONDITIONS)
    one.add_argument("--seed", type=int, required=True)
    al.add_argument("--jobs", type=int, default=4)
    al.add_argument("--seeds", type=run.seeds_arg)
    al.add_argument("--conditions", type=lambda t: t.split(","), default=list(CONDITIONS))
    al.add_argument("--cases", type=lambda t: t.split(","), default=list(NEW))
    for p in (one, al):
        p.add_argument("--out", required=True)
    rp.add_argument("dir")
    rp.add_argument("--csv")
    rp.add_argument("--md")
    a = ap.parse_args()
    if a.command == "one":
        r = run_one(a.case, a.condition, a.seed, Path(a.out))
        print(json.dumps({k: r.get(k) for k in ("ok", "error", "seconds")}))
    elif a.command == "all":
        todo = [(c, k, s) for s in a.seeds for c in a.cases for k in a.conditions] if a.seeds else runs()
        todo = [q for q in todo if not (Path(a.out) / f"{q[0]}.{q[1]}.{q[2]}.json").exists()]
        going = []
        while todo or going:
            while todo and len(going) < a.jobs:
                c, k, s = todo.pop(0)
                going.append(subprocess.Popen([sys.executable, __file__, "one", c, k, "--seed", str(s), "--out", a.out], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            time.sleep(0.2)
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
