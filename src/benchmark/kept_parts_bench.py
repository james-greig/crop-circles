"""Does the tidied layer drop parts that were found? The tracer as it was on 2026-12-31 against the tracer now, on the same photos.

    python src/benchmark/kept_parts_bench.py one <case> <condition> --seed 1 --out DIR
    python src/benchmark/kept_parts_bench.py all [--jobs 6] --out DIR               (the check: runs())
    python src/benchmark/kept_parts_bench.py all --seeds 1-2 [--cases a,b] [--conditions ...] --out DIR
    python src/benchmark/kept_parts_bench.py report DIR [--csv FILE]

A run is one of held_drawings_bench.py's (photo, correction, trace, the tidied layer both ways) with other designs and another old way.
What had to hold was settled before the check: docs/notes/kept-parts-2026-12.md.
"""

import argparse
import csv
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from benchmark import finer_centre_bench as fb, held_drawings_bench as hd, run, symmetry_bench as sb, symmetry_rule_bench as rb  # noqa: E402
from benchmark.designs import OUTER, arc, case, circle, path, polar, polygon, ring  # noqa: E402
from geometry import vectorise as vz  # noqa: E402

CONDITIONS = hd.CONDITIONS
OWN_SEEDS = range(420, 440)                         # the check's, used once
SEEDS_OPEN = (1, 2, 3, 4) + tuple(OWN_SEEDS)


def new():
    """New designs with parts of the two kinds that were dropped: {name: case}. The kinds are taken from CC-2023-GB-0023 and CC-2024-GB-0007, no size or count is."""
    out = {}

    def add(name, shapes):
        out[name] = case(name, "kept parts", [ring(*OUTER)] + shapes, tags=["symmetry"])
    every = lambda n, turn=0.0: [turn + 360 * k / n for k in range(n)]  # noqa: E731
    thin = lambda d, a, r, w: arc(r - w / 2, r + w / 2, 0, 359.999, *(round(v, 4) for v in polar(d, a)))  # noqa: E731  (a ring would paint standing crop over what it crosses)
    # small rings about points round the centre: crossing a middle ring, clear of everything, and with a disc inside
    add("four_rings_crossing", [thin(0, 0, 14.0, 0.9)] + [thin(14.0, a, 7.0, 0.9) for a in every(4, 20)])
    add("five_rings_apart", [circle(0, 0, 4.0)] + [thin(17.0, a, 6.5, 1.0) for a in every(5, 9)])
    add("three_rings_with_discs", [thin(15.0, a, 8.0, 1.0) for a in every(3, 50)] + [circle(*polar(15.0, a), 3.5) for a in every(3, 50)])
    # a flattened disc with a standing star on it, crossed by thin paths that run on into the flattened crop
    for name, n, turn, r0, r1 in (("four_paths_in_star", 4, 12, 15.0, 24.0), ("five_paths_in_star", 5, 33, 16.0, 25.0)):
        add(name, [circle(0, 0, 26.0), polygon([polar(r1 if k % 2 else r0, turn + 180 * k / n) for k in range(2 * n)], "standing")]
            + [path([(0, 0), polar(r0 + 0.8, a)], 0.7) for a in every(n, turn)])
    # the same with paths that cross off the centre, each from a notch to a notch. The star's points and notches differ in turn: with
    # nine alike the outer part is averaged nine ways, and that takes the paths' ends away (the note, "Left as it is")
    add("three_paths_across_star", [circle(0, 0, 26.0), polygon([polar((16.0, 25.0, 19.0, 22.5, 16.0, 24.0)[k % 6], 10 + 20 * k) for k in range(18)], "standing")]
        + [path([polar(16.8, 10 + 120 * k), polar(16.8, 10 + 120 * k + 200)], 0.7) for k in range(3)])
    return out


NEW = tuple(new())


def cases():
    return dict(rb.cases(), **new())


def runs():
    """Every run of the check: the new designs on every kind of photo, three seeds; each older design on one kind, taken in turn."""
    seeds = list(OWN_SEEDS)
    return ([(c, k, s) for s in seeds[:3] for c in NEW for k in CONDITIONS]
            + [(c, CONDITIONS[(i + 1) % 4], seeds[3 + i % 17]) for i, c in enumerate(fb.names())])


def as_it_was():
    """Patches that draw the tidied layer as it was before: every circle about copies of one centre given one radius, and paths
    brought back only from under areas that hide them whole."""
    whole = vz.repaint_covered
    return dict(_one_radius=lambda shapes, sis, tol: [sis], repaint_covered=lambda *a, each=False: whole(*a))


def run_one(name, cond, seed, out_dir):
    with mock.patch.multiple(hd, SEEDS_OPEN=SEEDS_OPEN, cases=cases, as_it_was=as_it_was):
        return hd.run_one(name, cond, seed, out_dir)


# ---------------------------------------------------------------- the report

def marks(rs):
    """The note's marks 1 to 4 over the runs with a tidied layer: {mark: (kept, figures)}."""
    own, other = [r for r in rs if r["case"] in NEW], [r for r in rs if r["case"] not in NEW]
    lost = {w: sum(r["tidied"][w]["lost_shapes"] for r in own) for w in hd.WAYS}
    worse = lambda q: [hd.tag(r) for r in q if fb.compared(r) in ("worse", "both")]  # noqa: E731
    deep = [hd.tag(r) for r in rs if r["tidied"]["new"]["iou"] < r["tidied"]["old"]["iou"] - 0.02]
    sym = [hd.tag(r) for r in rs if any(r["tidied"]["old"][k] != r["tidied"]["new"][k] for k in ("order", "mirror"))]
    mean = lambda q, w, k: round(statistics.mean(r["tidied"][w][k] for r in q), 4) if q else 0.0  # noqa: E731
    e = {w: mean(rs, w, "edge_off") for w in hd.WAYS}
    bad = [hd.tag(r) for r in rs if hd.changed(r) == "worse"]
    return {
        "1. parts kept: true shapes lost on the new designs at least halved": (lost["new"] <= 0.5 * lost["old"], dict(lost, runs=len(own))),
        "2. new designs: overlap higher on average, at most 2% clearly worse": (
            mean(own, "new", "iou") > mean(own, "old", "iou") and len(worse(own)) <= 0.02 * len(own), {w: mean(own, w, "iou") for w in hd.WAYS} | {"worse": worse(own)}),
        "3. older designs: at most 2% clearly worse; nowhere 0.02 worse, no order or mirror changed": (
            len(worse(other)) <= 0.02 * len(other) and not deep and not sym, {"runs": len(other), "changed": sum(r["tidied"]["old"]["shapes"] != r["tidied"]["new"]["shapes"] for r in other),
                                                                             "worse": worse(other), "0.02 worse": deep, "symmetry": sym}),
        "4. false edges no higher on average, at most 2% clearly worse": (e["new"] <= e["old"] and len(bad) <= 0.02 * len(rs), dict(e, worse=bad))}


def tables(rs):
    ok = [r for r in rs if r["ok"]]
    q = [r for r in ok if r["tidied"]["old"]]
    lines = [f"{len(ok)} runs of {len(rs)} gave a trace; {len(q)} have a tidied layer.", "", "| Mark | Kept | Figures |", "|---|---|---|"]
    lines += [f"| {k} | {'yes' if a else 'NO'} | {b} |" for k, (a, b) in marks(q).items()]
    lines += ["", "Runs whose tidied layer changed:", "", "| Design | Photos | Seed | Order | Overlap measured | old | new | Lost old | new | False edges old | new |", "|" + "---|" * 11]
    for r in q:
        m, a, b = r["measured"], r["tidied"]["old"], r["tidied"]["new"]
        if a["shapes"] != b["shapes"]:
            lines.append(f"| {r['case']} | {r['condition']} | {r['seed']} | {a['order']} | {m['iou']:.3f} | {a['iou']:.3f} | {b['iou']:.3f} | {a['lost_shapes']} | {b['lost_shapes']} | {a['edge_off']} | {b['edge_off']} |")
    lines += [f"\nNo tidied layer: {hd.tag(r)}" for r in ok if not r["tidied"]["old"]]
    return lines + [f"\nFailed: {hd.tag(r)}: {r['error']}" for r in rs if not r["ok"]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    one, al, rp = sub.add_parser("one"), sub.add_parser("all"), sub.add_parser("report")
    one.add_argument("case")
    one.add_argument("condition", choices=CONDITIONS)
    one.add_argument("--seed", type=int, required=True)
    al.add_argument("--jobs", type=int, default=6)
    al.add_argument("--seeds", type=run.seeds_arg)
    al.add_argument("--conditions", type=lambda t: t.split(","), default=list(CONDITIONS))
    al.add_argument("--cases", type=lambda t: t.split(","), default=list(NEW))
    for p in (one, al):
        p.add_argument("--out", required=True)
    rp.add_argument("dir")
    rp.add_argument("--csv")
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
        if a.csv:
            rows = [hd.row(r) for r in rs]
            with open(a.csv, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for q in rows for k in q)), lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
        print("\n".join(tables(rs)))


if __name__ == "__main__":
    main()
