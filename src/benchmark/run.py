"""Run the tracing pipeline on the benchmark's synthetic photos and score it against the truth.

    python src/benchmark/run.py one <case> <condition> <stage> [--seed N] [--out DIR]
    python src/benchmark/run.py all [--jobs 6] [--seeds 1-4] [--conditions typical,hard] [--out DIR]
    python src/benchmark/run.py report DIR                        # tables from a run's results

Two stages:
  A (vectoriser)  the exact overhead corrected image and its frame, the true outer ring and tramlines:
                  what the vectoriser alone does with a perfect correction;
  B (pipeline)    a camera photo and the marks a person would click on it: perspective correction
                  (rectify.py), automatic scale from the wheel gauge and tracing (trace.py), then the
                  vectoriser, exactly as a real formation goes.
Each run scores the trace as measured and, where the vectoriser idealised it, the idealised trace.
Synthetic photos and working files go to the private cache (BENCH_ROOT); one JSON of scores per run
goes to the output folder. Needs the tracing environment (numpy, OpenCV).
"""

import argparse
import copy
import csv
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from benchmark import designs, render, score  # noqa: E402
from geometry import rectify, trace  # noqa: E402
from geometry import vectorise as vz  # noqa: E402
import photo_fetch  # noqa: E402

REPO = SRC.parent
BENCH_ROOT = photo_fetch.CACHE_ROOT / "benchmark"
STAGES = {"A": ("clean", "typical"), "B": ("clean", "typical", "hard")}
SUPPORTED_FID = "CC-0000-BM-{:04d}"


def _frame_metres(f, u, v):
    return render.frame_to_ground(f, u, v)


def _to_trace(corrected_from_ground, f, A):
    """ground m -> trace m: through the corrected image, the vectoriser's rounding A (2x3) and frame f."""
    def go(X, Y):
        u, v = corrected_from_ground(np.asarray(X, float), np.asarray(Y, float))
        if A is not None:
            u, v = A[0][0] * u + A[0][1] * v + A[0][2], A[1][0] * u + A[1][1] * v + A[1][2]
        return _frame_metres(f, u, v)
    return go


def _layers(design):
    out = {"measured": design.get("measured", {}).get("shapes") if design.get("idealised") else design["shapes"]}
    if design.get("idealised"):
        out["idealised"] = design["shapes"]
    return out


def ring_of(case):
    """The largest ring or circle: (r_in, r_out) as vectorise.outer_ring gives them, and its centre, which is
    not the design's in a pictogram (as in map_bench.py)."""
    s = max((s for s in case["design"]["shapes"] if s["type"] in ("ring", "circle")),
            key=lambda s: s.get("r_out", s.get("r", 0)))
    return (s.get("r_in", 0.8 * s.get("r", 0)), s.get("r_out", s.get("r"))), (s["cx"], s["cy"])


def about(f, centre, tramlines):
    """The frame f and tramlines with their metres counted from centre (metres in f), not from f's own centre."""
    x, y = centre
    return (dict(f, cx=f["cx"] + x * f["work"], cy=f["cy"] - y * f["work"]),
            [dict(t, points=[[p[0] - x, p[1] - y] for p in t["points"]]) for t in tramlines])


def stage_a(sc):
    ov = render.overhead(sc)
    ring_m, centre = ring_of(sc["case"])
    # The vectoriser takes the ring to be about its frame's centre, and a real trace's frame is centred on the
    # ring that was marked: here too, or a pictogram's crop is read about a point with no ring round it
    f, tramlines = about(ov["frame"], centre, ov["tramlines"])
    res = vz.vectorise(ov["image"], f, None, ring_m, tramlines)
    layers = {"measured": (res["shapes"], res["round_affine"])}
    info = {"symmetry": res["info"]["symmetry"], "out_of_round_pct": res["info"].get("out_of_round_pct")}
    if res["info"]["symmetry"]["order"] > 1:
        ideal = vz.vectorise(ov["image"], f, None, ring_m, tramlines, idealise=True)
        layers["idealised"] = (ideal["shapes"], ideal["round_affine"])
    corrected = lambda X, Y: trace.to_px(ov["frame"], (X, Y))  # noqa: E731
    return {k: (sh, _to_trace(corrected, f, A)) for k, (sh, A) in layers.items()}, info


def stage_b(sc, work, fid):
    ph = render.photo(sc)
    for sub in ("rectify", "rectified", "drafts", "final", "photos"):
        (work / sub).mkdir(parents=True, exist_ok=True)
    rectify.OUT_DIR, rectify.IMAGES = work / "rectify", work / "rectified"
    photo_fetch.CACHE_ROOT = work
    trace.DRAFTS, trace.FINAL = work / "drafts", work / "final"
    trace.check_side = lambda *a, **k: None            # synthetic: not in the split
    path = work / "photos" / f"{fid}.jpg"
    cv2.imwrite(str(path), ph["image"], [cv2.IMWRITE_JPEG_QUALITY, 100])
    w, h = ph["size"]
    rec = rectify.solve_photo(fid, f"synthetic:{sc['case']['name']}/{sc['cond']}/{sc['seed']}", "", path, w, h,
                              ph["marks"])
    rec["status"] = "accepted"
    rectify.save(rec)
    d = trace.trace_formation(fid, method="mask")
    cam, H = ph["camera"], np.array(rec["result"]["H"], float)

    lens = rec["result"].get("lens")

    def corrected(X, Y):
        u, v = render.ground_to_photo(cam, X, Y)
        if lens and lens.get("k"):
            dx, dy = (u - lens["centre"][0]) / lens["R"], (v - lens["centre"][1]) / lens["R"]
            f = 1 + lens["k"] * (dx * dx + dy * dy)
            u, v = lens["centre"][0] + lens["R"] * dx / f, lens["centre"][1] + lens["R"] * dy / f
        z = H[2, 0] * u + H[2, 1] * v + H[2, 2]
        return (H[0, 0] * u + H[0, 1] * v + H[0, 2]) / z, (H[1, 0] * u + H[1, 1] * v + H[1, 2]) / z

    wk = d["work"]
    f = {"cx": wk["centre_px"][0], "cy": wk["centre_px"][1], "s": wk["scale_from_corrected"],
         "work": wk.get("px_per_m", trace.WORK)}
    A = wk.get("round_affine")
    info = {"symmetry": (wk.get("vectorise") or {}).get("symmetry"),
            "out_of_round_pct": (wk.get("vectorise") or {}).get("out_of_round_pct"),
            "scale_method": d["design"]["source"].get("method", "")[:200],
            "correction": {k: rec["result"].get(k) for k in ("projective", "distance_error_pct", "constraints")},
            # the trace itself, to draw it: shapes in trace metres, and the way back to the photo
            "traced": {"layers": _layers(d["design"]), "frame": f, "A": A, "H": rec["result"]["H"], "lens": lens}}
    return {k: (sh, _to_trace(corrected, f, A)) for k, sh in _layers(d["design"]).items()}, info


def run_one(name, cond, stage, seed, out_dir):
    case = designs.by_name()[name]
    key = f"{name}.{cond}.{stage}.{seed}"
    t0 = time.time()
    result = {"case": name, "family": case["family"], "tags": case["tags"], "condition": cond, "stage": stage,
              "seed": seed}
    try:
        sc = render.scene(case, cond, seed)
        if stage == "A":
            layers, info = stage_a(sc)
        else:
            BENCH_ROOT.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=str(BENCH_ROOT)) as tmp:
                layers, info = stage_b(sc, Path(tmp), SUPPORTED_FID.format(seed % 10000))
        elems = score.elements(case, sc["gppm"], sc["half"], case["build"])
        result["info"] = score.plain(info)
        result["layers"] = {k: score.score(sc, sh, to, elems) for k, (sh, to) in layers.items()}
        result["ok"] = True
    except (Exception, SystemExit) as e:   # a run that fails is a result too
        result["ok"] = False
        result["error"] = f"{type(e).__name__}: {e}"[:300]
        result["traceback"] = traceback.format_exc()[-1500:]
    result["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{key}.json").write_text(json.dumps(result, indent=1) + "\n")
    return result


def seeds_arg(text):
    """'1-4' or '1,3,5' -> [1, 2, 3, 4] / [1, 3, 5]"""
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def suite(seeds=(1,), conditions=None):
    return [(c["name"], cond, stage, seed) for seed in seeds for c in designs.library()
            for stage, conds in STAGES.items() for cond in conds if not conditions or cond in conditions]


def run_all(out_dir, jobs=6, seeds=(1,), conditions=None):
    BENCH_ROOT.mkdir(parents=True, exist_ok=True)
    todo = [r for r in suite(seeds, conditions) if not (out_dir / f"{r[0]}.{r[1]}.{r[2]}.{r[3]}.json").exists()]
    procs, done = [], 0
    while todo or procs:
        while todo and len(procs) < jobs:
            name, cond, stage, s = todo.pop(0)
            procs.append(subprocess.Popen([sys.executable, __file__, "one", name, cond, stage, "--seed", str(s),
                                           "--out", str(out_dir)], stdout=subprocess.DEVNULL,
                                          stderr=subprocess.DEVNULL))
        time.sleep(1)
        for p in [p for p in procs if p.poll() is not None]:
            procs.remove(p)
            done += 1
        print(f"\r{done} done, {len(procs)} running, {len(todo)} to go", end="", flush=True)
    print()


# ---------------------------------------------------------------- report

COLUMNS = ["case", "condition", "stage", "seed", "layer", "ok", "shapes", "recall", "precision", "missed_m2", "invented_m2",
           "damage_traced_m2", "area_err_pct", "iou", "edge_med_m", "edge_p90_m", "radius_err_med_pct",
           "radius_err_max_pct", "roundness_pct", "scale_err_pct", "anisotropy_pct", "probes_passed",
           "probes", "symmetry_order", "error"]


def rows(out_dir):
    out = []
    for p in sorted(Path(out_dir).glob("*.json")):
        r = json.loads(p.read_text())
        sym = ((r.get("info") or {}).get("symmetry") or {}).get("order")
        base = {"case": r["case"], "condition": r["condition"], "stage": r["stage"], "seed": r["seed"], "ok": r["ok"],
                "symmetry_order": sym, "error": r.get("error", "")}
        if not r["ok"]:
            out.append(dict(base, layer=""))
            continue
        for layer, s in r["layers"].items():
            out.append(dict(base, layer=layer, **{k: s.get(k) for k in COLUMNS if k in s and k != "probes"},
                            probes=len(s["probes"])))
    return out


def report(out_dir, csv_path=None):
    rs = rows(out_dir)
    if csv_path:
        with open(csv_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
            w.writeheader()
            w.writerows(rs)
    return rs


def _med(vals):
    vals = sorted(v for v in vals if v is not None)
    if not vals:
        return None
    k = len(vals) // 2
    return vals[k] if len(vals) % 2 else (vals[k - 1] + vals[k]) / 2


def _fmt(v, nd=2):
    return "–" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def _range(vals, nd=1):
    vals = [v for v in vals if v is not None]
    return "–" if not vals else (f"{min(vals):.{nd}f}" if len(vals) == 1 else f"{min(vals):.{nd}f} to {max(vals):.{nd}f}")


def summary_md(out_dir):
    """Markdown tables: scores by stage, condition and layer; their spread over seeds; probes by case; failed runs."""
    results = [json.loads(p.read_text()) for p in sorted(Path(out_dir).glob("*.json"))]
    lines = ["| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % "
             "| Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    order = [(st, c) for st, cs in STAGES.items() for c in cs]
    for st, cond in order:
        rs = [r for r in results if r["stage"] == st and r["condition"] == cond]
        failed = sum(not r["ok"] for r in rs)
        for layer in ("measured", "idealised"):
            ls = [r["layers"][layer] for r in rs if r["ok"] and layer in r["layers"]]
            if not ls:
                continue
            pp = sum(x["probes_passed"] for x in ls)
            pt = sum(len(x["probes"]) for x in ls)
            lines.append(
                f"| {st} | {cond} | {layer} | {len(ls)}" + (f" (+{failed} failed)" if failed and layer == "measured"
                                                             else "")
                + f" | {_fmt(_med([x['recall'] for x in ls]))} | {_fmt(_med([x['precision'] for x in ls]))}"
                + f" | {_fmt(_med([x['missed_m2'] for x in ls]), 1)} | {_fmt(_med([x['invented_m2'] for x in ls]), 1)}"
                + f" | {_fmt(_med([x['area_err_pct'] for x in ls]), 1)} | {_fmt(_med([x['edge_med_m'] for x in ls]))}"
                + f" | {_fmt(_med([x['radius_err_med_pct'] for x in ls]))} | {_fmt(_med([x['roundness_pct'] for x in ls]))}"
                + f" | {_fmt(_med([x['scale_err_pct'] for x in ls]), 1)} | {pp} of {pt} |")
    lines += ["", "Medians over every run (designs and seeds). Probes passed are totals.", ""]
    seeds = sorted({r["seed"] for r in results})
    if len(seeds) > 1:
        lines += ["Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. "
                  "A seed draws a new camera position, tramlines, noise and damage.", "",
                  "| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m "
                  "| Radius err median % | Recall | Damage traced m² |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for st, cond in order:
            per = {}
            for r in results:
                if r["stage"] == st and r["condition"] == cond and r["ok"] and "unsupported" not in r["tags"]:
                    per.setdefault(r["seed"], []).append(r["layers"]["measured"])
            if not per:
                continue
            col = lambda k: [_med([x[k] for x in ls]) for ls in per.values()]  # noqa: E731
            lines.append(f"| {st} | {cond} | {len(per)} | {_range(col('scale_err_pct'))} | {_range(col('anisotropy_pct'))}"
                         f" | {_range(col('area_err_pct'))} | {_range(col('edge_med_m'), 2)}"
                         f" | {_range(col('radius_err_med_pct'), 2)} | {_range(col('recall'), 2)}"
                         f" | {_range(col('damage_traced_m2'))} |")
        lines += ["", "The pictogram (no outer ring, not supported) is left out of the spread.", ""]
    lines += ["| Case | Probe | " + " | ".join(f"{st} {c}" for st, c in order) + " |",
              "|---|---|" + "---|" * len(order)]
    by = {}
    for r in results:
        by.setdefault((r["case"], r["stage"], r["condition"]), []).append(r)
    for c in designs.library():
        for i, p in enumerate(c["probes"]):
            cells = []
            for st, cond in order:
                rs = by.get((c["name"], st, cond), [])
                if not rs:
                    cells.append("")
                    continue
                cell = []
                if any(not r["ok"] for r in rs):
                    cell.append(f"{sum(not r['ok'] for r in rs)} failed")
                for layer, tag in (("measured", "M"), ("idealised", "I")):
                    qs = [r["layers"][layer]["probes"][i] for r in rs if r["ok"] and layer in r["layers"]]
                    if not qs:
                        continue
                    ok = sum(q["pass"] for q in qs)
                    bad = next((q["measured"] for q in qs if not q["pass"]), None)
                    mark = "✓" if ok == len(qs) else "✗"
                    cell.append(f"{tag} {mark}" + ("" if len(qs) == 1 and ok else f" {ok}/{len(qs)}")
                                + (f" ({bad})" if bad else ""))
                cells.append("<br>".join(cell))
            lines.append(f"| {c['name']} | {p['name']} | " + " | ".join(cells) + " |")
    lines += ["", "M: measured trace; I: idealised trace (only where the vectoriser idealised). "
              "n/m: passed in n of m runs; in brackets, one failing run's measurement.", ""]
    fails = [r for r in results if not r["ok"]]
    if fails:
        lines += ["| Failed run | Error |", "|---|---|"]
        lines += [f"| {r['case']} {r['condition']} {r['stage']} seed {r['seed']} | {r['error'][:140].replace('|', '/')} |"
                  for r in fails]
    return "\n".join(lines) + "\n"

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    one = sub.add_parser("one")
    one.add_argument("case")
    one.add_argument("condition", choices=list(render.CONDITIONS))
    one.add_argument("stage", choices=list(STAGES))
    one.add_argument("--seed", type=int, default=1)
    one.add_argument("--out", default=str(BENCH_ROOT / "results"))
    al = sub.add_parser("all")
    al.add_argument("--jobs", type=int, default=6)
    al.add_argument("--seeds", type=seeds_arg, default=[1], help="e.g. 1-4 or 1,3")
    al.add_argument("--conditions", type=lambda t: t.split(","), help="e.g. typical,hard (default all)")
    al.add_argument("--out", default=str(BENCH_ROOT / "results"))
    rp = sub.add_parser("report")
    rp.add_argument("dir")
    rp.add_argument("--csv")
    rp.add_argument("--md", help="write the summary tables to this file")
    a = ap.parse_args()
    if a.command == "one":
        r = run_one(a.case, a.condition, a.stage, a.seed, Path(a.out))
        print(json.dumps({k: v for k, v in r.items() if k not in ("traceback",)})[:2000])
    elif a.command == "all":
        run_all(Path(a.out), a.jobs, a.seeds, a.conditions)
    else:
        rs = report(a.dir, a.csv)
        md = summary_md(a.dir)
        if a.md:
            Path(a.md).write_text(md)
        print(md if not a.csv else f"{len(rs)} rows -> {a.csv}")


if __name__ == "__main__":
    main()
