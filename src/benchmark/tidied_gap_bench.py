"""Why does the tidied layer overlap the true design less than the measured one? Measures only; the tracer is not changed.

    python src/benchmark/symmetry_rule_bench.py all --cases ... --seeds 1-2 --conditions clean,typical --out RUNS --keep KEEP
    python src/benchmark/tidied_gap_bench.py one KEEP/<photo>.pkl --out DIR
    python src/benchmark/tidied_gap_bench.py all KEEP [--jobs 4] [--match clean.1] --out DIR
    python src/benchmark/tidied_gap_bench.py report DIR [--csv FILE] [--md FILE]

Each kept file holds what the tracer was given for one photo. The tracer is run on it again with one of its steps changed at a time
(changes()), so what each step costs is the overlap that comes back. Two drawings no tracer made are scored too, to tell what
the correction and the centre cost by themselves: the true design laid on the trace as well as one turn, size and place can, about its true
centre ("best possible") and about the centre the tracer found ("moved to the centre found").
Written up in docs/notes/symmetry-rule-2026-12.md.
"""

import argparse
import csv
import json
import math
import pickle
import statistics
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from benchmark import render, run, score, symmetry_bench as sb, symmetry_rule_bench as rb  # noqa: E402
from geometry import trace, vectorise as vz  # noqa: E402

MIRROR_SAME = 0.02      # a design has a mirror line if a flip in it moves no more than this share of its area by over 0.15 m


def load(path):
    """What was kept of one photo, with the true design's map on the ground and the true centre in the trace's metres."""
    k = pickle.loads(Path(path).read_bytes())
    c = rb.cases()[k["case"]]
    k["to"] = run._to_trace(run._corrected(k["camera"], k["H"], k["lens"]), k["frame"], k["A"])
    k["X"], k["Y"] = render.ground_xy(k["gppm"], k["half"])
    k["inside"] = np.hypot(k["X"], k["Y"]) <= score.shapes_extent(c) + 3.0
    k["shapes"] = c["design"]["shapes"]
    k["truth"] = render.paint_design(k["shapes"], k["gppm"], k["half"], build=c["build"]).astype(bool) & k["inside"]
    x, y = k["to"](np.zeros(1), np.zeros(1))
    k["centre"] = (float(x[0]), float(y[0]))
    return k


def overlap(k, shapes, to=None):
    """The overlap score.score gives: shapes against the true design, on the ground."""
    t = score.trace_mask(shapes, k["X"], k["Y"], to or k["to"]).astype(bool) & k["inside"]
    return round(float((t & k["truth"]).sum() / max((t | k["truth"]).sum(), 1)), 4)


def laid_on(k, centre):
    """The overlap of the true design itself, drawn in the trace's metres with its own symmetry whole, about centre: turned and sized as the trace is
    there, but not bent as a small fault of the correction bends the trace."""
    J = score.jacobian(k["to"])
    U, s, Vt = np.linalg.svd(J)
    S = np.linalg.inv(U @ Vt * math.sqrt(s[0] * s[1]))

    def to(X, Y):
        u, v = k["to"](X, Y)
        return S[0, 0] * (u - centre[0]) + S[0, 1] * (v - centre[1]), S[1, 0] * (u - centre[0]) + S[1, 1] * (v - centre[1])
    return overlap(k, k["shapes"], to)


def has_mirror(shapes, ppm=8.0, half=32.0, edge=0.15):
    """Whether a design has a mirror line through its centre."""
    m = render.paint_design(shapes, ppm, half).astype(np.float32)
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(edge * ppm)) + 1,) * 2)
    return min(cv2.erode(((vz._turn(m, 0, a) >= 0.5) != (m >= 0.5)).astype(np.uint8), ker).sum() for a in np.arange(0, 180, 0.5)) <= MIRROR_SAME * m.sum()


# ---------------------------------------------------------------- the tracer with a step changed

def finer_centre(flat, C, R, ppm, coarse=vz.symmetry_centre):
    """symmetry_centre, then on from its 0.1 m grid by steps of 5, 2 and 1 cm to where the order taken scores best."""
    P = coarse(flat, C, R, ppm)
    n = vz.choose_symmetry(vz.symmetry_scores(flat, P, R, ppm))["order"]
    if n == 1:
        return P
    memo = {}

    def z(q):
        if q not in memo:
            memo[q] = vz._centre_score(flat, q, R, ppm, vz.SYM_PX, (n,))[0]
        return memo[q]
    P = (round(P[0], 4), round(P[1], 4))
    for step in (0.05, 0.02, 0.01):
        while True:
            best = max([P] + [(round(P[0] + i * step * ppm, 4), round(P[1] + j * step * ppm, 4)) for i in (-1, 0, 1) for j in (-1, 0, 1)], key=z)
            if z(best) <= z(P) + 1e-9:
                break
            P = best
    return P


def firmer_mirror(scores, accept=vz.SYM_ACCEPT, was=vz.choose_symmetry):
    """choose_symmetry, a mirror line being taken only if it also scores SYM_OVER_DIVISORS of the turns' score."""
    s = was(scores, accept)
    return dict(s, mirror=None) if s["mirror"] is not None and s["mirror_score"] < vz.SYM_OVER_DIVISORS * s["score"] else s


def no_mirror(scores, accept=vz.SYM_ACCEPT, was=vz.choose_symmetry):
    return dict(was(scores, accept), mirror=None)


AS_FOUND = lambda flat, P, *a: P  # noqa: E731


def changes(k, false_mirror):
    """{name: what is put in the tracer's place}"""
    O = trace.to_px(dict(k["args"][1], A=None, Ainv=None), k["centre"])
    centre = {"symmetry_centre": lambda *a: O}
    mirror = {"choose_symmetry": no_mirror} if false_mirror else {}
    average = {"symmetrise_bands": lambda img, *a, **q: img.astype(np.float32)}
    exact = {"replicate": lambda *a, **q: 0, "exact_arcs": lambda *a, **q: 0, "exact_symmetry": lambda *a, **q: {"points": 0, "distinct": 0}}
    out = {"today": {}, "true centre": centre, "no false mirror": mirror, "true centre, no false mirror": {**centre, **mirror},
            "both, not averaged": {**centre, **mirror, **average}, "both, not made exact": {**centre, **mirror, **exact},
            "finer centre": {"symmetry_centre": finer_centre}, "finer centre, firmer mirror": {"symmetry_centre": finer_centre, "choose_symmetry": firmer_mirror}}
    # the tracer has followed the centre on by itself since 2026-12-27 (vz.finer_centre): "today" is the day before
    return {name: dict(p, finer_centre=AS_FOUND) for name, p in out.items()}


def run_one(path, out_dir):
    cv2.setNumThreads(1)
    k, t0 = load(path), time.time()
    out = {x: k[x] for x in ("case", "condition", "seed", "order")}
    if k["order"] > 1:
        measured = vz.vectorise(*k["args"])
        sym = measured["info"]["symmetry"]
        out.update(centre=k["centre"], centre_found=sym["centre"], off_m=round(math.dist(sym["centre"], k["centre"]), 3), score=sym["score"],
                   mirror_score=sym["mirror_score"], mirror_taken=sym["mirror"] is not None, mirror_true=bool(has_mirror(k["shapes"])))
        out["overlap"] = {"measured": overlap(k, measured["shapes"]), "best possible": laid_on(k, k["centre"]),
                          "moved to the centre found": laid_on(k, sym["centre"])}
        false_mirror, done = out["mirror_taken"] and not out["mirror_true"], {}
        for name, p in changes(k, false_mirror).items():
            same = tuple(sorted((a, id(b)) for a, b in p.items()))
            if same not in done:
                with mock.patch.multiple(vz, **p) if p else mock.MagicMock():
                    r = vz.vectorise(*k["args"], idealise=True)
                done[same] = overlap(k, r["shapes"]), round(math.dist(r["info"]["symmetry"]["centre"], k["centre"]), 3), p
            out["overlap"][name] = done[same][0]
            if name.startswith("finer centre"):
                out["off_finer_m"] = done[same][1]
    out["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / (Path(path).stem + ".json")).write_text(json.dumps(out) + "\n")
    return out


# ---------------------------------------------------------------- the report

LAYERS = ("measured", "best possible", "moved to the centre found", "today", "true centre", "no false mirror", "true centre, no false mirror", "both, not averaged",
          "both, not made exact", "finer centre", "finer centre, firmer mirror")


def usable(rs):
    """The photos whose order was read rightly: elsewhere the tidied layer is wrong for another reason."""
    return [r for r in rs if r["order"] > 1 and rb.verdict(r["case"], r["order"]) == "right" and sb.ROUND not in rb.truth(r["case"]) and rb.truth(r["case"])[1] > 1]


def tables(rs):
    ok = usable(rs)
    lines = [f"{len(ok)} photos of {len(rs)} with a true symmetry, read rightly."]
    for title, q in [(c, [r for r in ok if r["condition"] == c]) for c in rb.CONDITIONS] + [
            (f"{c}, a false mirror line taken", [r for r in ok if r["condition"] == c and r["mirror_taken"] and not r["mirror_true"]]) for c in rb.CONDITIONS]:
        if not q:
            continue
        lines += ["", f"{title}: {len(q)} photos of {len({r['case'] for r in q})} designs. Below the measured layer:", "", "| Drawing | Middle | Mean | Worst |", "|---|---|---|---|"]
        for n in LAYERS:
            d = [r["overlap"]["measured"] - r["overlap"][n] for r in q]
            lines.append(f"| {n} | {statistics.median(d):.4f} | {statistics.mean(d):.4f} | {max(d):.4f} |")
        lines.append(f"\nCentre off by {statistics.median(r['off_m'] for r in q):.3f} m in the middle, {max(r['off_m'] for r in q):.3f} at most; "
                     f"finer, {statistics.median(r['off_finer_m'] for r in q):.3f} and {max(r['off_finer_m'] for r in q):.3f}.")
    lines += ["", "| Design | Photos | Seed | Centre off (m) | Finer | Turn score | Mirror score | Mirror taken | True | " + " | ".join(LAYERS) + " |", "|" + "---|" * (9 + len(LAYERS))]
    for r in ok:
        lines.append(f"| {r['case']} | {r['condition']} | {r['seed']} | {r['off_m']:.3f} | {r['off_finer_m']:.3f} | {r['score']} | {r['mirror_score']} | "
                     f"{'yes' if r['mirror_taken'] else 'no'} | {'yes' if r['mirror_true'] else 'no'} | " + " | ".join(f"{r['overlap'][n]:.3f}" for n in LAYERS) + " |")
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    one, al, rp = sub.add_parser("one"), sub.add_parser("all"), sub.add_parser("report")
    one.add_argument("file")
    al.add_argument("dir")
    al.add_argument("--jobs", type=int, default=4)
    al.add_argument("--match", default="", help="only files with this in their name; several, with commas")
    for p in (one, al):
        p.add_argument("--out", required=True)
    rp.add_argument("dir")
    rp.add_argument("--csv")
    rp.add_argument("--md")
    a = ap.parse_args()
    if a.command == "one":
        print(json.dumps(run_one(a.file, Path(a.out))))
    elif a.command == "all":
        todo = [p for p in sorted(Path(a.dir).glob("*.pkl")) if any(m in p.name for m in a.match.split(",")) and not (Path(a.out) / f"{p.stem}.json").exists()]
        going = []
        while todo or going:
            while todo and len(going) < a.jobs:
                going.append(subprocess.Popen([sys.executable, __file__, "one", str(todo.pop(0)), "--out", a.out], stdout=subprocess.DEVNULL))
            time.sleep(0.5)
            going = [p for p in going if p.poll() is None]
    else:
        rs = sb.load(a.dir)
        md = "\n".join(tables(rs)) + "\n"
        if a.csv:
            with open(a.csv, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=["case", "condition", "seed", "order", "score", "mirror_score", "mirror_taken", "mirror_true", "off_m", "off_finer_m"] + list(LAYERS),
                                   extrasaction="ignore", lineterminator="\n")
                w.writeheader()
                w.writerows(dict(r, **r.get("overlap", {})) for r in rs)
        if a.md:
            Path(a.md).write_text(md)
        print(md)


if __name__ == "__main__":
    main()
