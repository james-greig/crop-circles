"""The outer ring's edge (src/geometry/ringedge.py) against known truth, and what it does for the camera.

Each synthetic photo is given two sets of ring marks: careful clicks, and rough marks like those the first
automatic pass left on seven saved formations (about 60 points scattered over the ring, the design inside it and
the crop outside it). For each set the edge is found, and the camera fitted twice: to the marks as they are, and
to the edge found.
  edge_rms_px, edge_bias_px, edge_max_px   the found points' distance from the true outline as photographed
                                           (+ outside)
  seen                                     how much of the way round the edge was found
  scale_err_pct, shape_rms_m               the camera's errors over the formation, as in camera_bench.py
  z                                        the scale error in its own stated sd
Synthetic designs only. Needs the tracing environment.

    python src/benchmark/ring_bench.py all --jobs 6 --seeds 1-4 --out <dir>
    python src/benchmark/ring_bench.py report <dir> [--csv <file>] [--md <file>]
"""
import argparse
import csv
import json
import statistics
import subprocess
import sys
import tempfile
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))
from benchmark import camera_bench, designs, render, run, score  # noqa: E402
from geometry import camera, rectify  # noqa: E402

CASES = ("ring_6_discs", "star", "out_of_round", "thin_outer_ring", "concentric_rings", "spokes")
CONDITIONS = ("typical", "hard")
STARTS = ("clicks", "rough")
FIELDS = ("case", "condition", "seed", "marks", "found", "why", "seen", "half_px", "size_apart_pct", "edge_rms_px",
          "edge_bias_px", "edge_max_px", "marks_scale_err_pct", "edge_scale_err_pct", "marks_shape_rms_m",
          "edge_shape_rms_m", "marks_z", "edge_z", "marks_refused", "edge_refused")


def true_outline(case, cam, n=720):
    """The design's largest circular edge as built and photographed: (n, 2) photo px."""
    cx, cy, r = render.outer_edge(case)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.column_stack(render.ground_to_photo(cam, *render._built(case, cx + r * np.cos(a), cy + r * np.sin(a))))


def outside(P, T):
    """How far each of P lies outside the closed outline T (px; negative inside)."""
    P = np.asarray(P, float)
    j = np.linalg.norm(P[:, None] - T[None], axis=2).argmin(1)
    tan = np.roll(T, -1, 0) - np.roll(T, 1, 0)
    N = np.stack([tan[:, 1], -tan[:, 0]], 1)
    N /= np.linalg.norm(N, axis=1)[:, None]
    N *= np.sign(((T - T.mean(0)) * N).sum(1))[:, None]
    return ((P - T[j]) * N[j]).sum(1)


def rough_marks(T, seed, n=60):
    """Marks as poor as the saved ones: up to 5% wrong in size, 4.5% scatter, and off centre."""
    rng = np.random.default_rng(seed * 7 + 1)
    k, c = rng.integers(0, len(T), n), T.mean(0)
    size = 1 + rng.uniform(-.05, .05) + rng.normal(0, .045, n)
    return c + (T[k] - c) * size[:, None] + rng.normal(0, .025, 2) * np.ptp(T, 0) / 2


def fit(path, area, ring, marks, w, h, cam):
    """The camera fitted as rectify does it (area: where the formation is; ring: the points used), scored."""
    snapped = rectify.snap_tramlines(path, w, h, area, marks["tramlines"], marks["even"])
    tracks = [e["tracks_px"] for g in snapped for e in g if e.get("ok") and e.get("tracks_px")]
    sol = camera.solve(tracks, ring, w, h, even=bool(marks["even"][0]))
    truth = camera_bench._truth_points()
    P = np.column_stack(render.ground_to_photo(cam, truth[:, 0], truth[:, 1]))
    f = sol["ring_assumed"]
    out = camera_bench.compare(truth, camera.to_ground(f["p"], np.array(f["centre"]), f["R"], P)
                               * camera.metres_per_unit(f))
    sd = camera.describe(sol)["ring_assumed"]["scale_sd_pct"]
    return dict(out, z=round(out["scale_err_pct"] / max(sd, 1e-9), 2), sd_pct=sd, tramlines=len(tracks),
                refused="; ".join(camera.doubts(sol)) or None)


def run_one(name, cond, seed, start, out_dir):
    t0 = time.time()
    res = {"case": name, "condition": cond, "seed": seed, "marks": start}
    try:
        case = designs.by_name()[name]
        ph = render.photo(render.scene(case, cond, seed))
        cam, (w, h), T = ph["camera"], ph["size"], true_outline(case, ph["camera"])
        run.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(run.BENCH_ROOT)) as tmp:
            path = Path(tmp) / "photo.jpg"
            cv2.imwrite(str(path), ph["image"], [cv2.IMWRITE_JPEG_QUALITY, 92])
            given = dict(ph["marks"])
            if start == "rough":
                given["circles"] = [rough_marks(T, seed).tolist()]
            marks = rectify.clean_marks(given, w, h)
            circles = marks["circles"]
            t1 = time.time()
            ring, used = rectify.snap_ring(path, circles)
            res.update({k: ring.get(k) for k in ("found", "why", "seen", "half_px", "size_apart_pct")})
            res["find_seconds"] = round(time.time() - t1, 1)
            if ring["found"]:
                e = outside(used[0], T)
                res.update(edge_rms_px=round(float(np.sqrt((e ** 2).mean())), 3), edge_bias_px=round(float(e.mean()), 3),
                           edge_max_px=round(float(np.abs(e).max()), 2))
            for tag, area, pts in (("marks", circles, circles[0]),
                                   ("edge", rectify.with_outline(ring, used), used[0])):
                res.update({f"{tag}_{k}": v for k, v in fit(path, area, pts, marks, w, h, cam).items()})
        res["ok"] = True
    except (Exception, SystemExit) as e:
        res.update({"ok": False, "error": f"{type(e).__name__}: {e}"[:300], "traceback": traceback.format_exc()[-1500:]})
    res["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.{cond}.{seed}.{start}.json").write_text(json.dumps(score.plain(res)) + "\n")
    return res


def rows(out_dir):
    return [json.loads(p.read_text()) for p in sorted(Path(out_dir).glob("*.json"))]


def _med(rs, key):
    v = [abs(r[key]) for r in rs if r.get(key) is not None]
    return f"{statistics.median(v):.3f}" if v else "-"


def summary_md(rs):
    done = [r for r in rs if r.get("ok")]
    out = [f"{len(rs)} runs, {len(rs) - len(done)} failed.", "",
           "| Condition | Marks | Runs | Edge found | Edge rms px (median, worst) | Scale error %, marks → edge | "
           "Shape error m, marks → edge | Within 2 sd, marks → edge | Refused, marks → edge |",
           "|---|---|---|---|---|---|---|---|---|"]
    for cond in CONDITIONS:
        for start in STARTS:
            g = [r for r in done if r["condition"] == cond and r["marks"] == start]
            if not g:
                continue
            rms = [r["edge_rms_px"] for r in g if r.get("found")]
            within = [sum(abs(r[f"{t}_z"]) <= 2 for r in g) for t in ("marks", "edge")]
            ref = [sum(bool(r[f"{t}_refused"]) for r in g) for t in ("marks", "edge")]
            out.append(f"| {cond} | {start} | {len(g)} | {len(rms)} | "
                       + (f"{statistics.median(rms):.2f}, {max(rms):.2f}" if rms else "-")
                       + f" | {_med(g, 'marks_scale_err_pct')} → {_med(g, 'edge_scale_err_pct')}"
                       f" | {_med(g, 'marks_shape_rms_m')} → {_med(g, 'edge_shape_rms_m')}"
                       f" | {within[0]} → {within[1]} | {ref[0]} → {ref[1]} |")
    out += ["", "The errors are medians of their sizes, refused fits counted too."]
    return "\n".join(out) + "\n"


def report(out_dir, csv_path=None, md_path=None):
    rs = rows(out_dir)
    if csv_path:
        with open(csv_path, "w", newline="") as f:
            w = csv.DictWriter(f, FIELDS, extrasaction="ignore", lineterminator="\n")
            w.writeheader()
            w.writerows(rs)
    md = summary_md(rs)
    if md_path:
        Path(md_path).write_text(md)
    print(md)
    for r in rs:
        if not r.get("ok"):
            print(r["case"], r["condition"], r["seed"], r["marks"], r.get("error"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("all")
    a.add_argument("--jobs", type=int, default=6)
    a.add_argument("--seeds", default="1-4")
    a.add_argument("--out", type=Path, required=True)
    o = sub.add_parser("one")
    o.add_argument("case")
    o.add_argument("condition")
    o.add_argument("seed", type=int)
    o.add_argument("marks", choices=STARTS)
    o.add_argument("--out", type=Path, required=True)
    r = sub.add_parser("report")
    r.add_argument("dir", type=Path)
    r.add_argument("--csv")
    r.add_argument("--md")
    args = ap.parse_args()
    if args.cmd == "one":
        cv2.setNumThreads(1)
        res = run_one(args.case, args.condition, args.seed, args.marks, args.out)
        print({k: v for k, v in res.items() if k != "traceback"})
    elif args.cmd == "report":
        report(args.dir, args.csv, args.md)
    else:
        lo, _, hi = args.seeds.partition("-")
        todo = [(c, k, str(s), m) for s in range(int(lo), int(hi or lo) + 1) for c in CASES for k in CONDITIONS
                for m in STARTS if not (args.out / f"{c}.{k}.{s}.{m}.json").exists()]
        with ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(lambda t: subprocess.run([sys.executable, __file__, "one", *t, "--out", str(args.out)],
                                                   stdout=subprocess.DEVNULL), todo))
        report(args.out)


if __name__ == "__main__":
    main()
