"""What does the finer centre (vectorise.finer_centre) do to the tidied layer? The tracer without it against the tracer with it, on the same photos.

    python src/benchmark/finer_centre_bench.py one <case> <condition> [--seed 5] --out DIR
    python src/benchmark/finer_centre_bench.py all [--jobs 4] [--seeds 5] [--conditions ...] [--cases a,b] --out DIR
    python src/benchmark/finer_centre_bench.py report DIR [--csv FILE] [--md FILE]

One run photographs a design, corrects and traces it as a real one goes (run.stage_b), and draws the tidied layer both ways. The search for the
centre starts from a place moved by chance (start()), the same for both: all the benchmark's photos are framed alike, which put the true centre
at nearly the same place between the points of the 0.1 m grid each time, a bad one on clean photos and a lucky one on hard ones.
What had to hold was settled before any run: docs/notes/finer-centre-2026-12.md.
"""

import argparse
import csv
import json
import math
import random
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

from benchmark import render, run, score, symmetry_bench as sb, symmetry_rule_bench as rb, tidied_gap_bench as tb  # noqa: E402
from geometry import vectorise as vz  # noqa: E402

WAYS = ("old", "new")
CONDITIONS = rb.CONDITIONS
START_M = 0.15          # the start is moved up to this far each way: half the first grid's step, so any place is as likely as another
BETTER = {"iou": 0.005, "stray_m2": 1.0, "lost_shapes": 1}      # clearly better or worse, as in symmetry_rule_bench


def names():
    """The designs that turn, or are laid out to: the finer centre does nothing where no order is taken. The two with no symmetry that have been
    read as having one are here too. The twins, small changes of a few designs, are left out."""
    turns = [n for n in rb.cases() if rb.truth(n)[0] != sb.ROUND and max(rb.truth(n)) > 1 and not n.startswith("twin_")]
    return turns + ["five_round_a_bar", "three_and_four"]


def start(name, cond, seed):
    """How far the start of the search is moved, in metres."""
    g = random.Random(f"{name} {cond} {seed}")
    return g.uniform(-START_M, START_M), g.uniform(-START_M, START_M)


def trace_ways(args, moved):
    """{way: tidied trace, or None where no order is taken}"""
    was, out = vz.symmetry_centre, {}

    def begin(flat, C, R, ppm):
        return was(flat, (C[0] + moved[0] * ppm, C[1] + moved[1] * ppm), R, ppm)
    for way in WAYS:
        with mock.patch.multiple(vz, symmetry_centre=begin, **({"finer_centre": tb.AS_FOUND} if way == "old" else {})):
            r = vz.vectorise(*args, idealise=True)
        if not r["info"]["symmetry"]["applied"]:
            return dict.fromkeys(WAYS)
        out[way] = r
    return out


def run_one(name, cond, seed, out_dir):
    if seed not in rb.SEEDS_ALLOWED:
        raise SystemExit("only seeds 1 to 14 may be used here")
    cv2.setNumThreads(1)
    c, t0 = rb.cases()[name], time.time()
    out = {"case": name, "condition": cond, "seed": seed, "start": start(name, cond, seed)}
    got, real = {}, vz.vectorise

    def spy(*a, **k):
        with mock.patch.object(vz, "vectorise", real):
            got["measured"], got["tidied"] = vz.vectorise(*a), trace_ways(a, out["start"])
        return got["measured"]
    try:
        sc = render.scene(c, cond, seed)
        run.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(run.BENCH_ROOT)) as tmp, mock.patch.object(vz, "vectorise", spy):
            layers, _ = run.stage_b(sc, Path(tmp), run.SUPPORTED_FID.format(seed), idealise=False)
        shapes, to = layers["measured"]
        elems = score.elements(c, sc["gppm"], sc["half"], c["build"])
        u, v = to(np.zeros(1), np.zeros(1))
        out["measured"], out["tidied"] = sb.judge(sc, shapes, to, elems), {}
        for way, r in got["tidied"].items():
            if r is None:
                out["tidied"][way] = None
                continue
            if r["round_affine"] != got["measured"]["round_affine"]:
                raise RuntimeError("the tidied trace was rounded otherwise than the measured one")
            s = r["info"]["symmetry"]
            out["tidied"][way] = dict(sb.judge(sc, r["shapes"], to, elems), order=s["order"], mirror=s["mirror"],
                                      off_m=round(math.dist(s["centre"], (float(u[0]), float(v[0]))), 4))
        out["ok"] = True
    except (Exception, SystemExit) as e:    # a run that fails is a result too
        out.update(ok=False, error=f"{type(e).__name__}: {e}"[:300], traceback=traceback.format_exc()[-1500:])
    out["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.{cond}.{seed}.json").write_text(json.dumps(out) + "\n")
    return out


# ---------------------------------------------------------------- the report

def compared(r):
    """How a run's tidied layer changed: 'worse', 'better', 'both' or 'same', by any of the three measures."""
    a, b = r["tidied"]["old"], r["tidied"]["new"]
    d = {"iou": b["iou"] - a["iou"], "stray_m2": a["stray_m2"] - b["stray_m2"], "lost_shapes": a["lost_shapes"] - b["lost_shapes"]}  # + is better
    up = d["iou"] > BETTER["iou"] or d["stray_m2"] > BETTER["stray_m2"] or d["lost_shapes"] >= 1
    down = d["iou"] < -BETTER["iou"] or d["stray_m2"] < -BETTER["stray_m2"] or d["lost_shapes"] <= -1
    return "both" if up and down else "better" if up else "worse" if down else "same"


def right(r):
    """Whether the design has a true symmetry and it was read rightly: only there is a true centre the thing to find."""
    return rb.truth(r["case"])[1] > 1 and rb.verdict(r["case"], r["tidied"]["old"]["order"]) == "right"


def figures(rs):
    """{condition: figures over the runs with a tidied layer}"""
    out = {}
    for c in CONDITIONS:
        q = [r for r in rs if r["condition"] == c and right(r)]
        if q:
            out[c] = {"photos": len(q)}
            for w in WAYS:
                off, gap = [r["tidied"][w]["off_m"] for r in q], [r["measured"]["iou"] - r["tidied"][w]["iou"] for r in q]
                out[c][w] = {"off_middle": statistics.median(off), "off_most": max(off), "off_within_2cm": sum(v <= 0.02 for v in off) / len(q),
                             "gap_middle": statistics.median(gap), "gap_mean": statistics.mean(gap)}
    return out


def marks(rs):
    """The note's marks 1 to 5 over the runs with a tidied layer: {mark: (kept, figures)}."""
    f, kinds = figures(rs), [compared(r) for r in rs]
    bad = [r for r, k in zip(rs, kinds) if k in ("worse", "both")]
    good = kinds.count("better")
    deep = [f"{r['case']} {r['condition']} {r['seed']}" for r in rs if r["tidied"]["new"]["iou"] < r["tidied"]["old"]["iou"] - 0.02]
    sym = [f"{r['case']} {r['condition']} {r['seed']}" for r in rs if any(r["tidied"]["old"][k] != r["tidied"]["new"][k] for k in ("order", "mirror"))]
    easy = [f[c] for c in ("clean", "typical") if c in f]
    return {
        "1. centre within 2 cm on 95% of clean and typical photos": (all(q["new"]["off_within_2cm"] >= 0.95 for q in easy), [round(q["new"]["off_within_2cm"], 3) for q in easy]),
        "2. middle shortfall at most 0.010, mean lower by 0.010": (all(q["new"]["gap_middle"] <= 0.010 and q["old"]["gap_mean"] - q["new"]["gap_mean"] >= 0.010 for q in easy),
                                                                  [[round(q[w][k], 4) for w in WAYS for k in ("gap_middle", "gap_mean")] for q in easy]),
        "3. hard photos no worse on average": ("hard" not in f or f["hard"]["new"]["gap_mean"] <= f["hard"]["old"]["gap_mean"], [round(f["hard"][w]["gap_mean"], 4) for w in WAYS] if "hard" in f else []),
        "4. at most 5% clearly worse, five times as many better, none 0.02 worse": (len(bad) <= 0.05 * len(rs) and good >= 5 * len(bad) and not deep,
                                                                                    {"runs": len(rs), "better": good, "worse": len(bad), "0.02 worse": deep}),
        "5. no order or mirror line changes": (not sym, sym)}


def tables(rs):
    ok = [r for r in rs if r["ok"]]
    q = [r for r in ok if r["tidied"]["old"]]
    lines = [f"{len(ok)} runs of {len(rs)} gave a trace; {len(q)} have a tidied layer.", "", "| Mark | Kept | Figures |", "|---|---|---|"]
    lines += [f"| {k} | {'yes' if a else 'NO'} | {b} |" for k, (a, b) in marks(q).items()]
    lines += ["", "Designs with a true symmetry, read rightly. Shortfall: overlap below the measured layer's.", "",
              "| Photos | Runs | Centre off, middle (m) old | new | At most old | new | Shortfall, middle old | new | mean old | new |", "|" + "---|" * 10]
    for c, f in figures(q).items():
        lines.append(f"| {c} | {f['photos']} | " + " | ".join(f"{f[w][k]:.4f}" for k in ("off_middle", "off_most", "gap_middle", "gap_mean") for w in WAYS) + " |")
    lines += ["", "| Design | Photos | Seed | Order | Centre off old | new | Overlap measured | old | new | Invented (m2) old | new | Lost old | new | Changed |", "|" + "---|" * 14]
    for r in q:
        a, b = r["tidied"]["old"], r["tidied"]["new"]
        lines.append(f"| {r['case']} | {r['condition']} | {r['seed']} | {a['order']} | {a['off_m']:.3f} | {b['off_m']:.3f} | {r['measured']['iou']:.3f} | {a['iou']:.3f} | {b['iou']:.3f} | "
                     f"{a['stray_m2']} | {b['stray_m2']} | {a['lost_shapes']} | {b['lost_shapes']} | {compared(r)} |")
    return lines + [f"| failed: {r['case']} {r['condition']} {r['seed']} | {r['error']} |" for r in rs if not r["ok"]]


def row(r):
    out = {k: r.get(k) for k in ("case", "condition", "seed", "ok", "error")}
    if r["ok"]:
        out["start_x_m"], out["start_y_m"] = (round(v, 4) for v in r["start"])
        for k, s in [("measured", r["measured"])] + [(w, r["tidied"][w] or {}) for w in WAYS]:
            out.update({f"{k}_{m}": s.get(m) for m in ("order", "mirror", "off_m", "iou", "stray_m2", "lost_shapes") if k != "measured" or m in s})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    one, al, rp = sub.add_parser("one"), sub.add_parser("all"), sub.add_parser("report")
    one.add_argument("case")
    one.add_argument("condition", choices=CONDITIONS)
    one.add_argument("--seed", type=int, default=5)
    al.add_argument("--jobs", type=int, default=4)
    al.add_argument("--seeds", type=run.seeds_arg, default=[5])
    al.add_argument("--conditions", type=lambda t: t.split(","), default=list(CONDITIONS))
    al.add_argument("--cases", type=lambda t: t.split(","), default=names())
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
        if not set(a.seeds) <= set(rb.SEEDS_ALLOWED):
            raise SystemExit("only seeds 1 to 14 may be used here")
        todo = [(c, k, s) for s in a.seeds for c in a.cases for k in a.conditions if not (Path(a.out) / f"{c}.{k}.{s}.json").exists()]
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
