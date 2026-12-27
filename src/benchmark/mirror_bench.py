"""Does it help that a mirror line is refused where the turns' own average contradicts it? The tidied layer with and
without that test, from the same photo.

    python src/benchmark/mirror_bench.py one <case> <condition> --seed N --out DIR
    python src/benchmark/mirror_bench.py all [--jobs 4] --out DIR          (runs already in DIR are left as they are)
    python src/benchmark/mirror_bench.py report DIR [--csv FILE] [--md FILE]

The designs, the runs and what must hold were fixed before any photo was made: docs/notes/mirror-lines-2026-12.md.
"""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from benchmark import (finer_centre_bench as fb, render, run, score, symmetry_bench as sb, symmetry_rule_bench as rb,  # noqa: E402
                       thin_ends_bench as te, tidied_gap_bench as tb)
from benchmark.designs import OUTER, _discs, case, circle, path, polar, polygon, ring  # noqa: E402
from geometry import vectorise as vz  # noqa: E402

WAYS = ("old", "new")
CONDITIONS = rb.CONDITIONS
NEW_SEEDS, OLD_SEED = (8, 9), 8


# ---------------------------------------------------------------- the designs

def new():
    """New designs: {name: (case, kind)}. Kinds: "leans" (turns, no mirror line, though much of it has one), "slight" (the
    same, by so little that it may not be seen), "mirrored" (turns, and has mirror lines)."""
    out = {}

    def add(name, kind, shapes):
        out[name] = (case(name, "mirror lines", [ring(*OUTER)] + shapes, tags=["symmetry"]), kind)
    every = lambda n, turn=0.0: [turn + 360 * k / n for k in range(n)]  # noqa: E731
    blade = rb._blade

    def box(a, r, long, wide, tilt=0.0, aside=0.0):
        """A box with its middle r out along angle a and aside metres to the left, its long side tilt degrees off the radius."""
        c = te._turn((r, aside), a)
        return polygon([tuple(np.add(c, te._turn(p, a + tilt))) for p in ((-long / 2, -wide / 2), (long / 2, -wide / 2), (long / 2, wide / 2), (-long / 2, wide / 2))])
    # -- large parts with a mirror line, and a smaller part that leans
    add("two_discs_slid_bars", "leans", _discs(2, 17.0, 6.0, turn=20) + [box(a, 14.0, 12.0, 2.2, aside=4.0) for a in every(2, 110)] + [circle(0, 0, 5.0)])
    add("three_discs_and_tails", "leans", _discs(3, 17.0, 6.0, turn=35) + [box(a, 17.0, 8.0, 1.2, tilt=40.0) for a in every(3, 88)] + [circle(0, 0, 5.0)])
    add("four_discs_small_hooks", "leans", _discs(4, 17.0, 5.5, turn=10)
        + [polygon([polar(8.0, a), polar(20.0, a + 6), polar(15.0, a + 16)]) for a in every(4, 47)])
    add("five_tilted_squares", "leans", [box(a, 17.0, 7.5, 7.5, tilt=18.0) for a in every(5, 28)] + [circle(0, 0, 7.0)])
    add("six_discs_one_side", "leans", _discs(6, 18.0, 5.0, turn=5) + [circle(*polar(11.0, a), 1.6) for a in every(6, 24)] + [circle(0, 0, 6.0)])
    add("four_leaning_in_twelve", "leans", _discs(12, 23.5, 2.6, turn=4)
        + [polygon([polar(4.0, a), polar(17.0, a - 8), polar(15.0, a + 26)]) for a in every(4, 15)])
    add("three_thin_swirl", "leans", _discs(3, 18.0, 5.5, turn=70) + [path([polar(5.0, a), polar(15.0, a + 18), polar(26.0, a + 20)], 0.7) for a in every(3, 115)]
        + [circle(0, 0, 5.0)])
    # -- hardly leaning: reported, and no part of the marks
    add("six_blades_4_degrees", "slight", [polygon([polar(8.0, a - 9), polar(24.0, a + 4 - 6), polar(24.0, a + 4 + 6), polar(8.0, a + 9)]) for a in every(6, 13)])
    add("eight_with_a_speck", "slight", _discs(8, 19.0, 4.2, turn=6) + [circle(*polar(12.0, a), 0.8) for a in every(8, 17)] + [circle(0, 0, 7.0)])
    # -- with mirror lines
    add("two_discs_and_bars", "mirrored", _discs(2, 18.0, 5.0, turn=65) + [box(a, 15.0, 16.0, 3.0) for a in every(2, 155)] + [circle(0, 0, 4.5)])
    add("two_fans", "mirrored", [polygon([polar(5.0, a), polar(24.0, a - 24), polar(24.0, a + 24)]) for a in every(2, 12)] + _discs(2, 14.0, 3.5, turn=102))
    add("three_kites", "mirrored", [polygon([polar(4.0, a), polar(14.0, a - 22), polar(26.0, a), polar(14.0, a + 22)]) for a in every(3, 51)])
    add("four_boxes_in_eight", "mirrored", _discs(8, 22.5, 3.2, turn=9) + [box(a, 11.0, 8.0, 5.0) for a in every(4, 9)])
    add("six_thin_vees", "mirrored", [path([polar(10.0, a), polar(25.0, a + s * 14)], 0.8) for a in every(6, 27) for s in (-1, 1)] + [circle(0, 0, 6.0)])
    return out


NEW = {n: k for n, (_, k) in new().items()}


def cases():
    return dict(te.cases(), **{n: c for n, (c, _) in new().items()})


def order(name):
    """The orders that are right for a design: laid out, and exact."""
    lead = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "eight": 8, "twelve": 12}
    if name == "four_boxes_in_eight":
        return 8, 4
    if name == "four_leaning_in_twelve":
        return 12, 4
    if name in NEW or name in te.NEW:
        n = lead[name.split("_")[0]]
        return n, n
    return rb.truth(name)


def runs():
    """Every run of the check: the new designs on every kind of photo; each older design on one kind, taken in turn."""
    return ([(c, k, s) for s in NEW_SEEDS for c in NEW for k in CONDITIONS]
            + [(c, CONDITIONS[(i + 1) % len(CONDITIONS)], OLD_SEED) for i, c in enumerate(fb.names() + list(te.NEW))])


# ---------------------------------------------------------------- the two ways

def trace_ways(args):
    """{way: tidied trace, or None where no order is taken}, and the patch found for each mirror line put to the test (m2).
    Where no line is refused both ways are one drawing, by the same code from the same map."""
    real, seen = vz.mirror_denied, []

    def spy(*a):
        seen.append(round(real(*a), 2))
        return seen[-1]
    with mock.patch.object(vz, "mirror_denied", spy):
        r = vz.vectorise(*args, idealise=True)
    if not r["info"]["symmetry"]["applied"] and not any(p >= vz.MIRROR_PATCH_M2 for p in seen):
        return dict.fromkeys(WAYS), seen
    out = {"new": r, "old": r}
    if any(p >= vz.MIRROR_PATCH_M2 for p in seen):
        with mock.patch.object(vz, "mirror_denied", lambda *a: 0.0):
            out["old"] = vz.vectorise(*args, idealise=True)
    return {w: r if r["info"]["symmetry"]["applied"] else None for w, r in out.items()}, seen


def mirrors(r):
    """The mirror lines a tidied trace was averaged over: the design's, and those of rings with an order of their own."""
    s = r["info"]["symmetry"]
    return [m for m in [s["mirror"]] + [q["mirror"] for q in s.get("ring_orders", [])] if m is not None]


def run_one(name, cond, seed, out_dir):
    if seed not in rb.SEEDS_ALLOWED:
        raise SystemExit("only seeds 1 to 14 may be used here")
    cv2.setNumThreads(1)
    c, t0 = cases()[name], time.time()
    out = {"case": name, "condition": cond, "seed": seed, "has_mirror": bool(tb.has_mirror(c["design"]["shapes"]))}
    got, real = {}, vz.vectorise

    def spy(*a, **k):
        with mock.patch.object(vz, "vectorise", real):
            got["measured"], (got["tidied"], out["patches"]) = vz.vectorise(*a), trace_ways(a)
        return got["measured"]
    try:
        sc = render.scene(c, cond, seed)
        run.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(run.BENCH_ROOT)) as tmp, mock.patch.object(vz, "vectorise", spy):
            layers, _ = run.stage_b(sc, Path(tmp), run.SUPPORTED_FID.format(seed), idealise=False)
        shapes, to = layers["measured"]
        elems = score.elements(c, sc["gppm"], sc["half"], c["build"])
        out["measured"], out["tidied"] = sb.judge(sc, shapes, to, elems), {}
        for way, r in got["tidied"].items():
            if r is None:
                out["tidied"][way] = None
                continue
            if r["round_affine"] != got["measured"]["round_affine"]:
                raise RuntimeError("the tidied trace was rounded otherwise than the measured one")
            out["tidied"][way] = dict(sb.judge(sc, r["shapes"], to, elems), order=r["info"]["symmetry"]["order"], mirrors=mirrors(r))
        out["ok"] = True
    except (Exception, SystemExit) as e:    # a run that fails is a result too
        out.update(ok=False, error=f"{type(e).__name__}: {e}"[:300], traceback=traceback.format_exc()[-1500:])
    out["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.{cond}.{seed}.json").write_text(json.dumps(out) + "\n")
    return out


# ---------------------------------------------------------------- the report

def tidied(r):
    return r["ok"] and all(r["tidied"].get(w) for w in WAYS)


def right(r):
    return tidied(r) and r["tidied"]["new"]["order"] in order(r["case"])


def label(r):
    return f"{r['case']} {r['condition']} {r['seed']}"


def marks(rs):
    """Each mark: (what it says, whether it holds, the figures)."""
    t = [r for r in rs if tidied(r)]
    lean = [r for r in t if NEW.get(r["case"]) == "leans" and right(r)]
    false = {w: [label(r) for r in lean if r["tidied"][w]["mirrors"]] for w in WAYS}
    true = [r for r in t if r["has_mirror"] and right(r)]
    lost = [label(r) for r in true if len(r["tidied"]["new"]["mirrors"]) < len(r["tidied"]["old"]["mirrors"])]
    plain, rough = [r for r in t if r["condition"] != "hard"], [r for r in t if r["condition"] == "hard"]
    better = {c: [label(r) for r in q if fb.compared(r) == "better"] for c, q in (("plain", plain), ("hard", rough))}
    worse = {c: [label(r) for r in q if fb.compared(r) in ("worse", "both")] for c, q in (("plain", plain), ("hard", rough))}
    far = {c: [label(r) for r in q if r["tidied"]["new"]["iou"] < r["tidied"]["old"]["iou"] - 0.02] for c, q in (("plain", plain), ("hard", rough))}
    order_ = [label(r) for r in rs if r["ok"] and ((r["tidied"]["new"] is None) != (r["tidied"]["old"] is None)
                                                  or tidied(r) and r["tidied"]["new"]["order"] != r["tidied"]["old"]["order"])]
    hard = [n for n in false["new"] if " hard " in n]
    return [("1. leaning designs keep no false mirror line: none on clean and typical photos, at most 1 in 10 on hard ones",
             len(false["new"]) == len(hard) and len(hard) <= 0.1 * sum(r["condition"] == "hard" for r in lean),
             {"runs": len(lean), "old": len(false["old"]), "old designs": sorted({n.split()[0] for n in false["old"]}), "new": false["new"]}),
            ("2. no true mirror line is lost", not lost, {"runs with one": sum(bool(r["tidied"]["old"]["mirrors"]) for r in true), "lost": lost}),
            ("3. clean and typical photos: more better than worse, at most 2% worse, none by over 0.02",
             len(better["plain"]) > len(worse["plain"]) <= 0.02 * len(plain) and not far["plain"],
             {"runs": len(plain), "better": len(better["plain"]), "worse": worse["plain"], "over 0.02": far["plain"]}),
            ("4. hard photos: more better than worse", len(better["hard"]) > len(worse["hard"]),
             {"runs": len(rough), "better": len(better["hard"]), "worse": worse["hard"], "over 0.02": far["hard"]}),
            ("5. no order changes, and no design loses its tidied layer", not order_, order_)]


def tables(rs):
    t = [r for r in rs if tidied(r)]
    out = [f"{sum(r['ok'] for r in rs)} runs of {len(rs)} gave a trace; {len(t)} have a tidied layer.", "", "| Mark | Kept | Figures |", "|---|---|---|"]
    out += [f"| {a} | {'yes' if b else '**no**'} | {c} |" for a, b, c in marks(rs)]
    out += ["", "Every run in which a mirror line is refused.", "",
            "| Design | Kind | Photos | Seed | Order | Truly mirrored | Patch (m2) | Measured | Old | New | Invented (m2) old | new |", "|" + "---|" * 12]
    for r in sorted(t, key=label):
        o, n = r["tidied"]["old"], r["tidied"]["new"]
        if o["mirrors"] != n["mirrors"]:
            out.append(f"| {r['case']} | {NEW.get(r['case'], 'older')} | {r['condition']} | {r['seed']} | {n['order']} | {'yes' if r['has_mirror'] else 'no'} | {max(r['patches'])} | "
                       f"{r['measured']['iou']:.3f} | {o['iou']:.3f} | {n['iou']:.3f} | {o['stray_m2']} | {n['stray_m2']} |")
    out += ["", "Runs where a mirror line is kept on a design without one.", ""]
    out += [f"- {label(r)}: order {r['tidied']['new']['order']}, largest patch {max(r['patches'], default=0)} m2" for r in sorted(t, key=label)
            if r["tidied"]["new"]["mirrors"] and not r["has_mirror"]]
    out += [""] + [f"- failed: {label(r)}: {r['error']}" for r in rs if not r["ok"]]
    return "\n".join(out).rstrip() + "\n"


def row(r):
    d = {k: r.get(k) for k in ("case", "condition", "seed", "ok", "error", "has_mirror")}
    d.update(kind=NEW.get(r["case"], "older"), patches=" ".join(map(str, r.get("patches", []))), measured_iou=(r.get("measured") or {}).get("iou"))
    for w in WAYS:
        x = (r.get("tidied") or {}).get(w) or {}
        d.update({f"{w}_order": x.get("order"), f"{w}_mirrors": " ".join(map(str, x.get("mirrors", []))), f"{w}_iou": x.get("iou"),
                  f"{w}_stray_m2": x.get("stray_m2"), f"{w}_lost_shapes": x.get("lost_shapes")})
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("one")
    p.add_argument("case"), p.add_argument("condition", choices=CONDITIONS), p.add_argument("--seed", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("all")
    p.add_argument("--jobs", type=int, default=4), p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("report")
    p.add_argument("dir", type=Path), p.add_argument("--csv", type=Path), p.add_argument("--md", type=Path)
    a = ap.parse_args()
    if a.cmd == "one":
        r = run_one(a.case, a.condition, a.seed, a.out)
        print(label(r), "ok" if r["ok"] else r["error"], r["seconds"], flush=True)
    elif a.cmd == "all":
        todo = [q for q in runs() if not (a.out / f"{q[0]}.{q[1]}.{q[2]}.json").exists()]

        def go(q):
            subprocess.run([sys.executable, __file__, "one", q[0], q[1], "--seed", str(q[2]), "--out", str(a.out)], check=False)
        with ThreadPoolExecutor(a.jobs) as ex:
            list(ex.map(go, todo))
    else:
        rs = [json.loads(q.read_text()) for q in sorted(a.dir.glob("*.json"))]
        text = tables(rs)
        print(text)
        if a.md:
            a.md.write_text(text)
        if a.csv:
            with a.csv.open("w", newline="") as f:
                rows = [row(r) for r in rs]
                w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                w.writeheader(), w.writerows(rows)


if __name__ == "__main__":
    main()
