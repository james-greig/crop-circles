"""The camera on the benchmark's synthetic photos: the new fit (src/geometry/camera.py) and the correction
before it (rectify.py's homography solve, with rectify.USE_CAMERA off, and trace.wheel_gauge), each against
the truth.

    python src/benchmark/camera_bench.py all [--jobs 6] [--seeds 1-4] [--out DIR]
    python src/benchmark/camera_bench.py one <case> <condition> [--seed N] [--out DIR]
    python src/benchmark/camera_bench.py report DIR [--csv FILE] [--md FILE]
    python src/benchmark/camera_bench.py real [--tries 4] [--jobs 4] [--out DIR]   # real photos, nudged marks
    python src/benchmark/camera_bench.py real-report DIR [--md FILE]

For each photo: the tracks are snapped from the clicked marks as a real correction does
(rectify.snap_tramlines), the camera is fitted, and compared with the camera that took the photo:
  k                the lens term, and its error in its own stated sd (z);
  across           metres per photo px across the tramlines at the formation (the scale the wheel gauge
                   measures directly), error % and z;
  overall          metres per photo px at the formation (needs the stretch, so the ring assumed), error % and z;
  shape_rms_m      over the formation (rings of points out to 30 m), the position error left after the best
                   rotation, shift and scale: what the camera gets wrong besides scale;
  scale_err_pct    the formation's size, from the same comparison with the scale kept.
The current correction gets the same comparison where it applies. A z within 2 means the stated
uncertainty covers the error.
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

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from benchmark import designs, render, run, score  # noqa: E402
from geometry import camera, rectify, trace  # noqa: E402
from geometry import homography as hg  # noqa: E402

CASES = ("ring_6_discs", "star", "out_of_round")
CONDITIONS = ("clean", "typical", "hard")
BENCH_ROOT = run.BENCH_ROOT


def _truth_points():
    th = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    rr = np.concatenate([np.full(72, r) for r in (5.0, 15.0, 25.0, 30.0)])
    return np.column_stack([rr * np.tile(np.cos(th), 4), rr * np.tile(np.sin(th), 4)])


def compare(truth, est):
    """est (n, 2) metres against truth (n, 2): size error % and the rms left after the best similarity (a
    mirror allowed: photo rows run down, so a fitted ground can be the truth's mirror image)."""
    tc, ec = truth - truth.mean(0), est - est.mean(0)
    U, S, Vt = np.linalg.svd(tc.T @ ec)
    Rm = U @ Vt
    s = S.sum() / (tc ** 2).sum()
    res = ec - s * tc @ Rm
    return {"scale_err_pct": round(100 * (s - 1), 3), "shape_rms_m": round(float(np.sqrt((res ** 2).sum(1).mean())), 4)}


def true_scale(cam, pt, normal, h=1.0):
    """At photo point pt: true metres per photo px across the tramlines (ground normal) and overall."""
    def g(q):
        X, Y = render.photo_to_ground(cam, np.array([q[0]]), np.array([q[1]]))
        return np.array([X[0], Y[0]])
    G = g(pt)
    gx, gy = (g(pt + [h, 0]) - G) / h, (g(pt + [0, h]) - G) / h
    return {"across": float(math.hypot(gx @ normal, gy @ normal)),
            "overall": float(math.sqrt(abs(gx[0] * gy[1] - gx[1] * gy[0])))}


def run_one(name, cond, seed, out_dir):
    t0 = time.time()
    result = {"case": name, "condition": cond, "seed": seed}
    try:
        sc = render.scene(designs.by_name()[name], cond, seed)
        ph = render.photo(sc)
        cam, (w, h) = ph["camera"], ph["size"]
        BENCH_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(BENCH_ROOT)) as tmp:
            work = Path(tmp)
            path = work / "photo.jpg"
            cv2.imwrite(str(path), ph["image"], [cv2.IMWRITE_JPEG_QUALITY, 100])
            marks = rectify.clean_marks(ph["marks"], w, h)
            circles = [c for c in marks["circles"] if len(c) >= hg.MIN_POINTS]
            snapped = rectify.snap_tramlines(path, w, h, circles, marks["tramlines"], marks["even"])
            tracks = [e["tracks_px"] for g in snapped for e in g if e.get("ok") and e.get("tracks_px")]
            t1 = time.time()
            sol = camera.solve(tracks, circles[0], w, h, even=bool(marks["even"][0]))
            result["camera_seconds"] = round(time.time() - t1, 1)
            # the current correction, on the same marks
            rectify.OUT_DIR, rectify.IMAGES, rectify.USE_CAMERA = work, work, False     # the old correction
            rec = rectify.solve_photo("CC-0000-BM-0000", "synthetic", "", path, w, h, ph["marks"])
        d = camera.describe(sol)
        pt = np.array(sol["at"])
        u = sc["tramlines"][0][1]
        tru = true_scale(cam, pt, np.array([-u[1], u[0]]))
        truth = _truth_points()
        P = np.column_stack(render.ground_to_photo(cam, truth[:, 0], truth[:, 1]))
        result.update({"tramlines": len(tracks), "kept": len(sol["kept"]), "notes": d["notes"],
                       "true_k": cam["k"], "gauges_m": d["gauges_m"]})
        for name_, key in (("tracks_only", "tracks"), ("ring_assumed", "ring")):
            if name_ not in d:
                continue
            x = d[name_]
            r = {"k": x["k"], "k_sd": x["k_sd"], "k_z": round((x["k"] - cam["k"]) / max(x["k_sd"], 1e-9), 2),
                 "across_err_pct": round(100 * (x["m_per_px_across"] / tru["across"] - 1), 3),
                 "across_sd_pct": x["across_sd_pct"], "not_measured": x["not_measured"], "strays": x["strays"],
                 "track_rms": x["track_rms"]}
            r["across_z"] = round(r["across_err_pct"] / max(x["across_sd_pct"], 1e-9), 2)
            if key == "ring":
                f = sol["ring_assumed"]
                est = camera.to_ground(f["p"], np.array(f["centre"]), f["R"], P) * camera.metres_per_unit(f)
                r.update(compare(truth, est))
                r["overall_err_pct"] = round(100 * (x["m_per_px"] / tru["overall"] - 1), 3)
                r["overall_sd_pct"] = x["scale_sd_pct"]
                r["overall_z"] = round(r["overall_err_pct"] / max(x["scale_sd_pct"], 1e-9), 2)
            result[key] = r
        gpx, ng = trace.wheel_gauge(rec)
        if gpx:
            H = np.array(rec["result"]["H"])
            q = np.column_stack([P, np.ones(len(P))]) @ H.T
            result["current"] = dict(compare(truth, q[:, :2] / q[:, 2:] * trace.GAUGE_M / gpx), tramlines=ng)
        result["ok"] = True
    except (Exception, SystemExit) as e:
        result.update({"ok": False, "error": f"{type(e).__name__}: {e}"[:300], "traceback": traceback.format_exc()[-1500:]})
    result["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.{cond}.{seed}.json").write_text(json.dumps(score.plain(result)) + "\n")
    return result


def run_all(out_dir, jobs=6, seeds=(1, 2, 3, 4)):
    todo = [(c, cond, s) for s in seeds for c in CASES for cond in CONDITIONS
            if not (out_dir / f"{c}.{cond}.{s}.json").exists()]
    procs = []
    while todo or procs:
        while todo and len(procs) < jobs:
            c, cond, s = todo.pop(0)
            procs.append(subprocess.Popen([sys.executable, __file__, "one", c, cond, "--seed", str(s), "--out",
                                           str(out_dir)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        time.sleep(1)
        procs = [p for p in procs if p.poll() is None]


# ---------------------------------------------------------------- real photos: how much a click moves the scale

def real_one(fid, k, out_dir):
    """One exploration formation, its marks nudged as in repeat.py (try 0: as saved): the new camera's scale at
    the formation, and the current correction's, both in metres per photo px."""
    from benchmark import repeat
    import photo_fetch
    t0 = time.time()
    result = {"formation": fid, "try": k}
    try:
        saved = json.loads((repeat.RECORDS / f"{fid}.json").read_text())
        trace.check_side(fid, False)
        url, m = rectify.picked_photo(fid)
        if not m or m.get("outcome") != "ok":
            raise ValueError("no picked photo in the cache")
        path = photo_fetch.DIR / m["path"]
        w, h = saved["photo_size"]
        marks = rectify.clean_marks(repeat.nudge(saved["marks"], w, h, k, fid), w, h)
        circles = [c for c in marks["circles"] if len(c) >= hg.MIN_POINTS]
        even = bool(marks["even"][0]) if marks["even"] else False
        snapped = rectify.snap_tramlines(path, w, h, circles, marks["tramlines"], marks["even"])
        tracks = [e["tracks_px"] for g in snapped for e in g if e.get("ok") and e.get("tracks_px")]
        result["tramlines"] = len(tracks)
        if tracks:
            sol = camera.solve(tracks, circles[0], w, h, even=even, samples=10)
            d = camera.describe(sol)
            result["new"] = {"across": d["tracks_only"]["m_per_px_across"], "across_sd_pct": d["tracks_only"]["across_sd_pct"],
                             "overall": d.get("ring_assumed", {}).get("m_per_px"),
                             "overall_sd_pct": d.get("ring_assumed", {}).get("scale_sd_pct"),
                             "k": d["tracks_only"]["k"], "k_sd": d["tracks_only"]["k_sd"], "kept": len(sol["kept"]),
                             "gauges_m": d["gauges_m"], "notes": d["notes"], "strays": d["tracks_only"]["strays"]}
            pt = np.array(sol["at"])
        BENCH_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(BENCH_ROOT)) as tmp:
            rectify.OUT_DIR, rectify.IMAGES, rectify.USE_CAMERA = Path(tmp), Path(tmp), False   # the old one
            rec = rectify.solve_photo(fid, url, saved["photo_sha256"], path, w, h, marks)
        gpx, ng = trace.wheel_gauge(rec)
        if gpx and tracks:
            H = np.array(rec["result"]["H"])
            def to_c(q):
                v = H @ [q[0], q[1], 1.0]
                return v[:2] / v[2]
            c0, cx, cy = to_c(pt), to_c(pt + [1, 0]), to_c(pt + [0, 1])
            det = abs((cx - c0)[0] * (cy - c0)[1] - (cx - c0)[1] * (cy - c0)[0])
            result["current"] = {"overall": math.sqrt(det) * trace.GAUGE_M / gpx, "gauge_px": gpx, "tramlines": ng}
        result["ok"] = True
    except (Exception, SystemExit) as e:
        result.update({"ok": False, "error": f"{type(e).__name__}: {e}"[:300], "traceback": traceback.format_exc()[-1500:]})
    result["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{fid}.{k}.json").write_text(json.dumps(score.plain(result)) + "\n")
    return result


def real_all(out_dir, tries=4, jobs=4):
    from benchmark import repeat
    todo = [(f, k) for f in repeat.formations() for k in range(tries + 1) if not (out_dir / f"{f}.{k}.json").exists()]
    procs = []
    while todo or procs:
        while todo and len(procs) < jobs:
            f, k = todo.pop(0)
            procs.append(subprocess.Popen([sys.executable, __file__, "real-one", f, str(k), "--out", str(out_dir)],
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        time.sleep(1)
        procs = [p for p in procs if p.poll() is None]


def real_md(out_dir):
    by = {}
    for p in sorted(Path(out_dir).glob("*.json")):
        r = json.loads(p.read_text())
        by.setdefault(r["formation"], []).append(r)
    lines = ["| Formation | Tries | New: scale across tracks, spread % | New: stated sd %, median (max) "
             "| Stated sd covers the try | New: scale (ring assumed), spread % | Current: scale, spread % | Lens k "
             "| Tramlines kept | Notes |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    def spread(v):
        v = [x for x in v if x]
        return f"{100 * (max(v) - min(v)) / float(np.median(v)):.1f}" if len(v) > 1 else "–"
    for fid, rs in sorted(by.items()):
        ok = [r for r in rs if r["ok"] and r.get("new")]
        if not ok:
            err = next((r.get("error") for r in rs if r.get("error")), "no tramline snapped")
            lines.append(f"| {fid} | 0 of {len(rs)} | {str(err)[:80].replace('|', '/')} |||||||| ")
            continue
        new = [r["new"] for r in ok]
        cur = [r.get("current", {}).get("overall") for r in ok]
        notes = sorted({n for x in new for n in x["notes"]})
        # a try is covered when it lies within 2 of its own stated sd of the median of the other tries
        cov = sum(abs(x["across"] / float(np.median([y["across"] for y in new if y is not x])) - 1) * 100
                  <= 2 * x["across_sd_pct"] for x in new) if len(new) > 1 else None
        lines.append(f"| {fid} | {len(ok)} | {spread([x['across'] for x in new])} "
                     f"| {np.median([x['across_sd_pct'] for x in new]):.1f} ({max(x['across_sd_pct'] for x in new):.1f}) "
                     f"| {'–' if cov is None else f'{cov} of {len(new)}'} | {spread([x['overall'] for x in new])} "
                     f"| {spread(cur)} | {np.median([x['k'] for x in new]):+.3f} "
                     f"| {', '.join(sorted({str(x['kept']) for x in new}))} of {', '.join(sorted({str(r['tramlines']) for r in ok}))} "
                     f"| {'; '.join(notes)[:120]} |")
    lines += ["", "Spread: highest minus lowest over the tries, as a share of the median. Scale is metres per photo "
              "pixel at the formation. Tries: the saved marks and four nudged by click error (as in repeat.py).", ""]
    return "\n".join(lines) + "\n"


COLUMNS = ["case", "condition", "seed", "ok", "tramlines", "kept", "true_k",
           "tracks_k", "tracks_k_sd", "tracks_k_z", "tracks_across_err_pct", "tracks_across_sd_pct", "tracks_across_z",
           "ring_across_err_pct", "ring_overall_err_pct", "ring_overall_sd_pct", "ring_overall_z", "ring_scale_err_pct",
           "ring_shape_rms_m", "current_scale_err_pct", "current_shape_rms_m", "strays", "notes", "error"]


def rows(out_dir):
    out = []
    for p in sorted(Path(out_dir).glob("*.json")):
        r = json.loads(p.read_text())
        row = {k: r.get(k) for k in ("case", "condition", "seed", "ok", "tramlines", "kept", "true_k", "error")}
        row["notes"] = "; ".join(r.get("notes") or [])
        for key in ("tracks", "ring", "current"):
            for k, v in (r.get(key) or {}).items():
                row[f"{key}_{k}"] = v
        row["strays"] = (r.get("tracks") or {}).get("strays")
        out.append(row)
    return out


def _med(v):
    v = [x for x in v if x is not None]
    return float(np.median(v)) if v else None


def _f(v, nd=2):
    return "–" if v is None else f"{v:.{nd}f}"


def summary_md(rs):
    lines = ["| Condition | Photos | Lens k error (median abs) | Scale across tracks error % (median, range) "
             "| Scale error %, ring assumed (median, range) | Current scale error % (median, range) "
             "| Shape rms m, new / current | Stated sd covers error (abs z ≤ 2) |",
             "|---|---|---|---|---|---|---|---|"]
    for cond in CONDITIONS:
        g = [r for r in rs if r["condition"] == cond and r["ok"]]
        if not g:
            continue
        def rng(k, nd=2):
            v = [r.get(k) for r in g if r.get(k) is not None]
            return f"{_f(_med(v), nd)} ({_f(min(v), nd)} to {_f(max(v), nd)})" if v else "–"
        zs = [abs(r[k]) for r in g for k in ("tracks_k_z", "tracks_across_z", "ring_overall_z") if r.get(k) is not None]
        lines.append(
            f"| {cond} | {len(g)} | {_f(_med([abs(r['tracks_k'] - r['true_k']) for r in g if r.get('tracks_k') is not None]), 4)}"
            f" | {rng('tracks_across_err_pct')} | {rng('ring_scale_err_pct')} | {rng('current_scale_err_pct')}"
            f" | {_f(_med([r.get('ring_shape_rms_m') for r in g]), 3)} / {_f(_med([r.get('current_shape_rms_m') for r in g]), 3)}"
            f" | {sum(z <= 2 for z in zs)} of {len(zs)} |")
    fails = [r for r in rs if not r["ok"]]
    if fails:
        lines += ["", "Failed: " + "; ".join(f"{r['case']} {r['condition']} {r['seed']}: {r['error'][:100]}" for r in fails)]
    return "\n".join(lines) + "\n"


def report(out_dir, csv_path=None, md_path=None):
    rs = rows(out_dir)
    if csv_path:
        with open(csv_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
            w.writeheader()
            w.writerows(rs)
    md = summary_md(rs)
    if md_path:
        Path(md_path).write_text(md)
    return rs, md


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    one = sub.add_parser("one")
    one.add_argument("case")
    one.add_argument("condition", choices=list(render.CONDITIONS))
    one.add_argument("--seed", type=int, default=1)
    one.add_argument("--out", default=str(BENCH_ROOT / "camera"))
    al = sub.add_parser("all")
    al.add_argument("--jobs", type=int, default=6)
    al.add_argument("--seeds", type=run.seeds_arg, default=[1, 2, 3, 4])
    al.add_argument("--out", default=str(BENCH_ROOT / "camera"))
    ro = sub.add_parser("real-one")
    ro.add_argument("formation")
    ro.add_argument("try_", metavar="try", type=int)
    ro.add_argument("--out", default=str(BENCH_ROOT / "camera-real"))
    ra = sub.add_parser("real")
    ra.add_argument("--tries", type=int, default=4)
    ra.add_argument("--jobs", type=int, default=4)
    ra.add_argument("--out", default=str(BENCH_ROOT / "camera-real"))
    rr = sub.add_parser("real-report")
    rr.add_argument("dir")
    rr.add_argument("--md")
    rp = sub.add_parser("report")
    rp.add_argument("dir")
    rp.add_argument("--csv")
    rp.add_argument("--md")
    a = ap.parse_args()
    if a.command == "one":
        r = run_one(a.case, a.condition, a.seed, Path(a.out))
        print(json.dumps({k: v for k, v in r.items() if k != "traceback"}))
    elif a.command == "all":
        run_all(Path(a.out), a.jobs, a.seeds)
    elif a.command == "real-one":
        r = real_one(a.formation, a.try_, Path(a.out))
        print(json.dumps({k: v for k, v in r.items() if k != "traceback"}))
    elif a.command == "real":
        real_all(Path(a.out), a.tries, a.jobs)
    elif a.command == "real-report":
        md = real_md(a.dir)
        if a.md:
            Path(a.md).write_text(md)
        print(md)
    else:
        print(report(a.dir, a.csv, a.md)[1])


if __name__ == "__main__":
    main()
