"""Does it help that a symmetry order must score nearly as well as the best order of all? The tracer as it was against the
tracer with that rule, on the same photos.

    python src/benchmark/symmetry_rule_bench.py one <case> <condition> [--seed N] --out DIR [--keep DIR]
    python src/benchmark/symmetry_rule_bench.py all [--jobs 4] [--seeds 1-4] [--conditions ...] [--cases a,b] --out DIR [--keep DIR]
    python src/benchmark/symmetry_rule_bench.py report DIR [--csv FILE] [--md FILE]

One run photographs a design, corrects and traces it as a real one goes (run.stage_b), and draws the tidied layer under each
rule. Where both rules take the same order the two layers are the same drawing, made by the same code from the same map.

The designs were fixed before any was traced, and the idea came from none of them. What had to hold was settled at the same
time: docs/notes/symmetry-rule-2026-12.md. --keep stores what the tracer was given, for tidied_gap_bench.py.
"""

import argparse
import csv
import json
import pickle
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

from benchmark import render, run, score, symmetry_bench as sb  # noqa: E402
from benchmark.designs import OUTER, _discs, arc, case, circle, path, polar, polygon, ring  # noqa: E402
from geometry import vectorise as vz  # noqa: E402

CONDITIONS = sb.CONDITIONS
SEEDS_ALLOWED = range(1, 15)
RULES = ("main", "rule")
# what counts as clearly worse, for one run's tidied layer
WORSE_IOU, WORSE_STRAY_M2, WORSE_LOST = 0.005, 1.0, 1


# ---------------------------------------------------------------- the designs

def _blade(a, r0, r1, half0, half1):
    """A four-cornered blade pointing along angle a, half0 and half1 degrees wide either side at its ends."""
    return polygon([polar(r0, a - half0), polar(r1, a - half1), polar(r1, a + half1), polar(r0, a + half0)])


def new():
    """New designs, not used to think of the rule: {name: (case, layout order, exact order)}. 1 is no symmetry."""
    out = {}

    def add(name, layout, exact, shapes):
        out[name] = (case(name, "symmetry rule", [ring(*OUTER)] + shapes, tags=["symmetry"]), layout, exact)
    every = lambda n, turn=0.0: [turn + 360 * k / n for k in range(n)]  # noqa: E731
    # -- one true order all through
    add("two_horns", 2, 2, [arc(11.0, 15.0, a, a + 125) for a in (10, 190)] + [circle(*polar(21.5, a + 150), 3.4) for a in (10, 190)]
        + [circle(0, 0, 3.5)])
    add("three_leaves", 3, 3, [polygon([polar(5.0, a), polar(15.0, a - 27), polar(25.0, a + 6), polar(16.0, a + 24)]) for a in every(3, 40)]
        + [circle(0, 0, 2.6)])
    add("four_sails", 4, 4, [polygon([polar(4.0, a), polar(24.0, a + 8), polar(14.0, a + 52)]) for a in every(4, 12)])
    add("five_paths", 5, 5, [circle(*polar(20.0, a), 3.0) for a in every(5, 18)]
        + [path([polar(20.0, a), polar(20.0, a + 144)], 0.8) for a in every(5, 18)])
    add("six_hooks", 6, 6, [arc(16.0, 18.5, a, a + 34) for a in every(6, 5)] + [circle(*polar(12.0, a + 5), 2.4) for a in every(6, 5)]
        + [circle(0, 0, 5.0)])
    add("twelve_rays", 12, 12, [_blade(a, 9.0, 24.0, 5.0, 2.5) for a in every(12, 7)] + [circle(0, 0, 6.0)])
    # -- an outer part laid out with one order, an inner part with a lower one dividing it
    add("two_in_six_arcs", 6, 2, _discs(6, 24.0, 2.2, turn=15) + [arc(12.0, 17.0, a - 50, a + 50) for a in (60, 240)] + [circle(0, 0, 4.0)])
    add("two_in_ten", 10, 2, _discs(10, 23.0, 2.6) + [_blade(a, 3.0, 16.0, 40.0, 14.0) for a in (25, 205)])
    add("two_in_twelve", 12, 2, _discs(12, 24.5, 2.0) + [circle(*polar(9.0, a), 6.0) for a in (75, 255)])
    add("three_in_twelve", 12, 3, _discs(12, 24.5, 2.0) + [circle(*polar(11.0, a), 5.2) for a in every(3, 20)])
    add("three_in_twelve_rays", 12, 3, [_blade(a, 19.5, 26.5, 5.0, 5.0) for a in every(12)] + [arc(8.0, 14.0, a, a + 62) for a in every(3, 33)])
    add("three_in_six_wide", 6, 3, _discs(6, 23.5, 2.8, turn=10) + [polygon([polar(17.0, a) for a in every(3, 50)])])
    add("four_in_twelve", 12, 4, _discs(12, 24.5, 2.2) + [_blade(a, 5.0, 18.0, 20.0, 12.0) for a in every(4, 9)])
    # -- one part unlike its partners
    add("six_one_square", 6, 1, _discs(6, 18.0, 4.0, skip={2})
        + [polygon([(polar(18.0, 120)[0] + 3.5 * sx, polar(18.0, 120)[1] + 3.5 * sy) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]),
           circle(0, 0, 5.0)])
    add("five_one_large", 5, 1, _discs(5, 18.0, 3.6, sizes={3: 5.4}, turn=25) + [circle(0, 0, 4.0)])
    add("four_one_missing", 4, 1, [_blade(a, 6.0, 24.0, 16.0, 9.0) for a in every(4, 20)[:3]] + [circle(0, 0, 4.0)])
    add("three_one_turned", 3, 1, [arc(12.0, 17.0, a, a + 60) for a in (0, 120, 252)] + [circle(*polar(23.0, a + 30), 2.6) for a in every(3)])
    add("twelve_one_long", 12, 1, [_blade(a, 12.0, 27.0 if k == 4 else 20.0, 5.0, 4.0) for k, a in enumerate(every(12, 11))] + [circle(0, 0, 8.0)])
    # -- none: parts with orders that share nothing, or no order at all
    add("five_round_a_bar", 1, 1, _discs(5, 21.5, 3.4, turn=33) + [path([(-13.0, 4.0), (13.0, -4.0)], 5.0)])
    add("three_and_four", 1, 1, _discs(4, 21.0, 4.0, turn=30) + _discs(3, 9.0, 3.6, turn=10))
    add("strewn_polygons", 1, 1, [polygon([polar(12.0, 10), polar(25.0, 25), polar(22.0, 62)]), polygon([polar(6.0, 120), polar(20.0, 105), polar(18.0, 150)]),
                                  polygon([polar(9.0, 200), polar(26.0, 215), polar(25.0, 232), polar(12.0, 235)]), circle(*polar(15.0, 300), 5.5)])
    add("leaning_fan", 1, 1, [circle(*polar(12.0, 250), 4.5)] + [path([polar(12.0, 250), polar(27.0, a)], 1.1) for a in (20, 45, 75, 110, 150)])
    return out


TRUTH = {k: (layout, exact) for k, (_, layout, exact) in new().items()}
OLD = ("two_in_six", "strip_ring")          # earlier designs whose order the scores of the earlier work say the rule changes, seeds 1 to 4


def cases():
    return dict({k: c for k, (c, _, _) in new().items()}, **sb.cases())


def truth(name):
    return TRUTH.get(name) or sb.TRUTH[name]


def verdict(name, order):
    """What it means that the tracer takes this order, or none (1). Stricter than sb.outcome: an order is true of a design only
    if it divides its exact order, or is the order it was laid out with."""
    layout, exact = truth(name)
    if layout == sb.ROUND:
        return "right"
    if order <= 1:
        return "right" if exact == 1 else "refused"
    if order in (layout, exact):
        return "right"                      # of a flawed design: read as laid out
    return "too low" if exact % order == 0 else "untrue"


# ---------------------------------------------------------------- the two rules

def by_divisors(scores, accept=vz.SYM_ACCEPT):
    """The tracer's choice of an order as it was until 2026-12-27: an order was held to its own divisors only. Kept to compare with."""
    rot = scores["rotation"]

    def counts(n):
        divs = [rot[d] for d in range(2, n) if n % d == 0 and d in rot]
        return rot[n] >= accept and (not divs or rot[n] >= vz.SYM_OVER_DIVISORS * max(divs))
    n = max((n for n in rot if counts(n)), default=1)
    mirror = n > 1 and scores["mirror"][1] >= vz.SYM_MIRROR
    return {"order": n, "mirror": scores["mirror"][0] if mirror else None, "score": rot.get(n), "mirror_score": scores["mirror"][1]}


def trace_both(args, new_rule=None):
    """(measured trace, scores, {rule: symmetry}, {rule: tidied trace or None}). args: vectorise's."""
    kept, seen = {}, {}
    real = {k: getattr(vz, k) for k in ("symmetry_centre", "symmetry_scores")}
    rules = {"main": by_divisors, "rule": new_rule or vz.choose_symmetry}

    def once(name):
        def go(flat, *a):                   # the same map gives the same answer: worked out once
            key = (name, flat.tobytes(), repr(a))
            if key not in kept:
                kept[key] = real[name](flat, *a)
            if name == "symmetry_scores":
                seen["scores"] = kept[key]
            return kept[key]
        return go
    with mock.patch.object(vz, "symmetry_centre", once("symmetry_centre")), mock.patch.object(vz, "symmetry_scores", once("symmetry_scores")):
        measured = vz.vectorise(*args)
        syms, tidied = {k: f(seen["scores"]) for k, f in rules.items()}, {}
        for k in RULES:
            if syms[k]["order"] == 1:
                tidied[k] = None
            elif k == "rule" and syms[k] == syms["main"]:
                tidied[k] = tidied["main"]
            else:
                with mock.patch.object(vz, "choose_symmetry", rules[k]):
                    tidied[k] = vz.vectorise(*args, idealise=True)
    return measured, seen["scores"], syms, tidied


# ---------------------------------------------------------------- one run

def run_one(name, cond, seed, out_dir, keep=None):
    if seed not in SEEDS_ALLOWED:
        raise SystemExit("only seeds 1 to 14 may be used here")
    cv2.setNumThreads(1)
    c, t0 = cases()[name], time.time()
    out = {"case": name, "condition": cond, "seed": seed}
    got, real = {}, vz.vectorise

    def spy(*a, **k):
        got["args"] = a
        with mock.patch.object(vz, "vectorise", real):
            got["measured"], got["scores"], got["syms"], got["tidied"] = trace_both(a)
        return got["measured"]
    try:
        sc = render.scene(c, cond, seed)
        run.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(run.BENCH_ROOT)) as tmp, mock.patch.object(vz, "vectorise", spy):
            layers, info = run.stage_b(sc, Path(tmp), run.SUPPORTED_FID.format(seed), idealise=False)
        shapes, to = layers["measured"]
        elems = score.elements(c, sc["gppm"], sc["half"], c["build"])
        A = got["measured"]["round_affine"]
        if any(r and r["round_affine"] != A for r in got["tidied"].values()):
            raise RuntimeError("the tidied trace was rounded otherwise than the measured one")
        out["scores"] = {str(n): v for n, v in got["scores"]["rotation"].items()}
        out["orders"] = {k: s["order"] for k, s in got["syms"].items()}
        out["measured"] = sb.judge(sc, shapes, to, elems)
        out["tidied"] = {}
        for k in RULES:
            r = got["tidied"][k]
            out["tidied"][k] = (None if r is None else out["tidied"]["main"] if k == "rule" and r is got["tidied"]["main"]
                                else dict(sb.judge(sc, r["shapes"], to, elems),
                                          ring_orders=[b["order"] for b in r["info"]["symmetry"].get("ring_orders", [])]))
        if keep:
            Path(keep).mkdir(parents=True, exist_ok=True)
            tr = info["traced"]
            cam = render.photo(render.scene(c, cond, seed))["camera"]
            with open(Path(keep) / f"{name}.{cond}.{seed}.pkl", "wb") as f:
                pickle.dump({"case": name, "condition": cond, "seed": seed, "args": got["args"], "camera": cam, "H": tr["H"], "lens": tr["lens"],
                             "frame": tr["frame"], "A": tr["A"], "order": got["syms"]["rule"]["order"], "gppm": sc["gppm"], "half": sc["half"]}, f)
        out["ok"] = True
    except (Exception, SystemExit) as e:    # a run that fails is a result too
        out.update(ok=False, error=f"{type(e).__name__}: {e}"[:300], traceback=traceback.format_exc()[-1500:])
    out["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.{cond}.{seed}.json").write_text(json.dumps(out) + "\n")
    return out


# ---------------------------------------------------------------- the report

def drawn(r, k):
    """The layer that would be drawn under rule k: the tidied one, or the measured one where there is none."""
    return r["tidied"][k] or r["measured"]


def clearly_worse(r):
    """Whether the rule's drawing is clearly worse than main's, by any of the three measures; and by how much."""
    a, b = drawn(r, "main"), drawn(r, "rule")
    d = {"iou": round(b["iou"] - a["iou"], 4), "stray_m2": round(b["stray_m2"] - a["stray_m2"], 2), "lost_shapes": b["lost_shapes"] - a["lost_shapes"]}
    return d["iou"] < -WORSE_IOU or d["stray_m2"] > WORSE_STRAY_M2 or d["lost_shapes"] >= WORSE_LOST, d


def marks(rs):
    """The note's pass marks 1 to 4 over the runs rs that gave a trace: {mark: (kept, figures)}."""
    v = {k: [verdict(r["case"], r["orders"][k]) for r in rs] for k in RULES}
    harmed = [f"{r['case']} {r['condition']} {r['seed']}" for r, a, b in zip(rs, v["main"], v["rule"]) if a == "right" and b != "right"]
    mended = {}
    for r, a, b in zip(rs, v["main"], v["rule"]):
        if r["case"] in TRUTH:
            m = mended.setdefault(r["case"], [0, 0])
            m[0] += a != "right"
            m[1] += a != "right" and b == "right"
    helped = [n for n, (was, now) in mended.items() if was and now >= was / 2]
    worse = [f"{r['case']} {r['condition']} {r['seed']} {clearly_worse(r)[1]}" for r in rs if r["orders"]["main"] != r["orders"]["rule"] and clearly_worse(r)[0]]
    wrong = {k: sum(x != "right" for x in v[k]) for k in RULES}
    return {"no right order lost": (not harmed, harmed), "fewer wrong orders": (wrong["rule"] < wrong["main"], wrong),
            "at least two new designs mended": (len(helped) >= 2, helped), "no tidied layer clearly worse": (not worse, worse)}


def tables(rs):
    ok = [r for r in rs if r["ok"]]
    lines = [f"{len(ok)} runs of {len(rs)} gave a trace.", "", "| Mark | Kept | Figures |", "|---|---|---|"]
    lines += [f"| {k} | {'yes' if a else 'NO'} | {b} |" for k, (a, b) in marks(ok).items()]
    lines += ["", "| Design | Laid out | Exact | Runs | Orders, main | Orders, rule | Right, main | Right, rule |", "|---|---|---|---|---|---|---|---|"]
    for n in dict.fromkeys(r["case"] for r in ok):
        q = [r for r in ok if r["case"] == n]
        say = lambda k: ", ".join(f"{o if o > 1 else 'none'} x{c}" for o, c in sorted({o: [r["orders"][k] for r in q].count(o) for o in {r["orders"][k] for r in q}}.items()))  # noqa: E731,B023
        lines.append(f"| {n} | {truth(n)[0]} | {truth(n)[1]} | {len(q)} | {say('main')} | {say('rule')} | "
                     + " | ".join(str(sum(verdict(n, r["orders"][k]) == "right" for r in q)) for k in RULES) + " |")
    lines += ["", "Every run whose order changes. Overlap, invented area (m2) and lost shapes of the drawing.", "",
              "| Design | Photos | Seed | Order | Verdict | Overlap measured | main | rule | Invented main | rule | Lost main | rule | Clearly worse |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in ok:
        a, b = r["orders"]["main"], r["orders"]["rule"]
        if a != b:
            x, y = drawn(r, "main"), drawn(r, "rule")
            lines.append(f"| {r['case']} | {r['condition']} | {r['seed']} | {a} to {b} | {verdict(r['case'], a)} to {verdict(r['case'], b)} | {r['measured']['iou']:.3f} | "
                         f"{x['iou']:.3f} | {y['iou']:.3f} | {x['stray_m2']} | {y['stray_m2']} | {x['lost_shapes']} | {y['lost_shapes']} | {'YES' if clearly_worse(r)[0] else 'no'} |")
    return lines + [f"| failed: {r['case']} {r['condition']} {r['seed']} | {r['error']} |" for r in rs if not r["ok"]]


def row(r):
    out = {k: r.get(k) for k in ("case", "condition", "seed", "ok", "error")}
    out["layout"], out["exact"] = truth(r["case"])
    if r["ok"]:
        top = sorted(r["scores"].items(), key=lambda q: -q[1])[:3]
        out["best_scores"] = "; ".join(f"{n}: {v}" for n, v in top)
        for k in RULES:
            out[f"order_{k}"], out[f"verdict_{k}"] = r["orders"][k], verdict(r["case"], r["orders"][k])
            out[f"score_{k}"] = r["scores"].get(str(r["orders"][k]))
        for k, s in [("measured", r["measured"])] + [(f"tidied_{k}", r["tidied"][k] or {}) for k in RULES]:
            out.update({f"{k}_{m}": s.get(m) for m in ("iou", "stray_m2", "lost_shapes")})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    one, al, rp = sub.add_parser("one"), sub.add_parser("all"), sub.add_parser("report")
    one.add_argument("case")
    one.add_argument("condition", choices=CONDITIONS)
    one.add_argument("--seed", type=int, default=1)
    al.add_argument("--jobs", type=int, default=4)
    al.add_argument("--seeds", type=run.seeds_arg, default=[1, 2, 3, 4])
    al.add_argument("--conditions", type=lambda t: t.split(","), default=list(CONDITIONS))
    al.add_argument("--cases", type=lambda t: t.split(","), default=list(TRUTH) + list(OLD))
    for p in (one, al):
        p.add_argument("--out", required=True)
        p.add_argument("--keep")
    rp.add_argument("dir")
    rp.add_argument("--csv")
    rp.add_argument("--md")
    a = ap.parse_args()
    if a.command == "one":
        r = run_one(a.case, a.condition, a.seed, Path(a.out), a.keep)
        print(json.dumps({k: r.get(k) for k in ("ok", "error", "seconds", "orders")}))
    elif a.command == "all":
        if not set(a.seeds) <= set(SEEDS_ALLOWED):
            raise SystemExit("only seeds 1 to 14 may be used here")
        todo = [(c, k, s) for s in a.seeds for c in a.cases for k in a.conditions if not (Path(a.out) / f"{c}.{k}.{s}.json").exists()]
        going = []
        while todo or going:
            while todo and len(going) < a.jobs:
                c, k, s = todo.pop(0)
                going.append(subprocess.Popen([sys.executable, __file__, "one", c, k, "--seed", str(s), "--out", a.out] + (["--keep", a.keep] if a.keep else []),
                                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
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
