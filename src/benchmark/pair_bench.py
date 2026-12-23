"""Pair correction against known truth: two synthetic photos of one field, corrected alone and together.

Both photos show the same ground (design, crop, tramlines, damage) from different places. Each is corrected
on its own (rectify.solve_photo, with the camera), then the two together (pair.correct_pair). Every
correction is scored by the true ground carried through the true camera and then through the correction:
  scale_err_pct   size error;
  shape_rms_m     rms left over the formation after the best similarity;
  oval_m          how far the true outer ring is left from a circle (largest, m), its size taken out.
The stated size uncertainty is checked too: how often the error is within twice it. In one condition and
seed every design is photographed by the same two cameras, so pairs that differ only in design are not
independent.
Synthetic designs only. Needs the tracing environment.

    python src/benchmark/pair_bench.py all --jobs 6 --seeds 1-4 --out <dir>
    python src/benchmark/pair_bench.py report <dir> [--csv <file>] [--md <file>]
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
from geometry import homography as hg, pair, rectify  # noqa: E402

CASES = ("ring_6_discs", "star", "out_of_round", "thin_outer_ring", "missing_disc")
CONDITIONS = ("typical", "hard")
BENCH_ROOT = run.BENCH_ROOT
KEYS = ("photo1", "photo2", "joint1", "joint2")
MEASURES = ("scale_err_pct", "shape_rms_m", "oval_m")


def judge(cam, case, lens, H, px_per_m):
    """One correction (lens, then H: lens-free photo px to corrected px, px_per_m) against the truth."""
    def go(X, Y):
        uv = np.column_stack(render.ground_to_photo(cam, X, Y))
        return pair.apply(H, pair.lens_free(lens, uv)) / px_per_m
    truth = camera_bench._truth_points()
    out = camera_bench.compare(truth, go(truth[:, 0], truth[:, 1]))
    cx, cy, r = render.outer_edge(case)
    a = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    q = go(cx + r * np.cos(a), cy + r * np.sin(a))           # the ring as laid out: round, whatever its build
    c = np.linalg.lstsq(np.column_stack([2 * q, np.ones(len(q))]), (q ** 2).sum(1), rcond=None)[0][:2]
    d = np.hypot(*(q - c).T)
    return dict(out, oval_m=round(float(np.abs(d / d.mean() - 1).max() * r), 4))


def run_one(name, cond, seed, out_dir):
    t0 = time.time()
    result = {"case": name, "condition": cond, "seed": seed}
    try:
        case = designs.by_name()[name]
        sc = render.scene(case, cond, seed)
        shots = [render.photo(sc), render.photo(sc)]         # the scene's own random stream: two camera places
        recs, imgs, tracks = [], [], []
        BENCH_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(BENCH_ROOT)) as tmp:
            work = Path(tmp)
            rectify.OUT_DIR, rectify.IMAGES = work, work
            for i, ph in enumerate(shots):
                fid, path = f"CC-0000-BM-000{i + 1}", work / f"photo{i + 1}.jpg"
                cv2.imwrite(str(path), ph["image"], [cv2.IMWRITE_JPEG_QUALITY, 92])
                rec = rectify.solve_photo(fid, f"synthetic:{i + 1}", "", path, *ph["size"], ph["marks"])
                cam = rec["result"]["camera"]
                if not cam["used"]:
                    raise ValueError(f"photo {i + 1}: no camera, so no scale to score ({cam['why']})")
                result[f"photo{i + 1}"] = dict(
                    judge(ph["camera"], case, rec["result"]["lens"], rec["result"]["H"], cam["px_per_m"]),
                    tramlines=len(cam["kept"]), sd_pct=cam["ring_assumed"]["scale_sd_pct"])
                recs.append(rec)
                imgs.append(cv2.imread(str(work / f"{fid}.jpg")))
                tracks.append(rectify.camera_tracks(rec, path))
        rep = pair.correct_pair(recs[0], imgs[0], recs[1], imgs[1], *tracks)
        result["registration"] = {k: rep["registration"].get(k) for k in ("ok", "why", "edge_match", "turn_deg",
                                                                          "residual", "turn_by")}
        result["registration_err_px"] = registration_error(shots, rep)
        if rep["joint"]:
            result["merged"] = rep["merged"]
            for i, ph in enumerate(shots):
                result[f"joint{i + 1}"] = dict(
                    judge(ph["camera"], case, rep[f"lens{i + 1}"], rep[f"h_out{i + 1}"], rep["camera"]["px_per_m"]),
                    tramlines=len(rep["camera"]["kept"]), sd_pct=rep["distance_error_pct"])
        result["ok"] = True
    except (Exception, SystemExit) as e:
        result.update({"ok": False, "error": f"{type(e).__name__}: {e}"[:300], "traceback": traceback.format_exc()[-1500:]})
    result["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.{cond}.{seed}.json").write_text(json.dumps(score.plain(result)) + "\n")
    return result


def registration_error(shots, rep):
    """How far photo 2's points land from where the same ground is in photo 1, photo 1 px (rms), over the
    formation."""
    t = camera_bench._truth_points()
    a = np.column_stack(render.ground_to_photo(shots[0]["camera"], t[:, 0], t[:, 1]))
    b = np.column_stack(render.ground_to_photo(shots[1]["camera"], t[:, 0], t[:, 1]))
    got = [hg.distort(rep["lens1"], q) for q in pair.apply(rep["G"], pair.lens_free(rep["lens2"], b)).tolist()]
    e = [np.hypot(*(np.array(q) - p)) for q, p in zip(got, a) if q is not None]
    return round(float(np.sqrt(np.mean(np.square(e)))), 3)


def run_all(out_dir, jobs=6, seeds=(1, 2, 3, 4)):
    todo = [(c, k, s) for s in seeds for k in CONDITIONS for c in CASES if not (out_dir / f"{c}.{k}.{s}.json").exists()]

    def one(a):
        subprocess.run([sys.executable, __file__, "one", a[0], a[1], "--seed", str(a[2]), "--out", str(out_dir)],
                       capture_output=True, check=False)
    with ThreadPoolExecutor(jobs) as ex:
        list(ex.map(one, todo))


def report(out_dir, csv_path=None, md_path=None):
    rs = [json.loads(p.read_text()) for p in sorted(Path(out_dir).glob("*.json"))]
    rows = [dict({"case": r["case"], "condition": r["condition"], "seed": r["seed"], "correction": k,
                  "registration_err_px": r.get("registration_err_px"), "error": r.get("error", "")},
                 **{m: (r.get(k) or {}).get(m) for m in MEASURES + ("tramlines", "sd_pct")}) for r in rs for k in KEYS]
    if csv_path:
        with open(csv_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    places = len({(r["condition"], r["seed"]) for r in rs})
    out = ["# Pair correction", "", f"{len(rs)} pairs ({places} independent pairs of cameras), {sum(not r['ok'] for r in rs)} failed, "
           f"{sum(bool(r.get('ok')) and 'joint1' not in r for r in rs)} not lined up (each photo keeps its own).", "",
           "Medians (largest) of the absolute error, over pairs that lined up. Both photos of a pair count.", "",
           "| Condition | Correction | Scale, % | Shape, m | Outer ring left out of round, m | Scale error within 2 stated sd, "
           "round designs |", "|---|---|---|---|---|---|"]
    for cond in CONDITIONS:
        sel = [r for r in rs if r["condition"] == cond and "joint1" in r]
        for label, ks in (("each alone", KEYS[:2]), ("together", KEYS[2:])):
            cells = []
            for m in MEASURES:
                v = [abs(r[k][m]) for r in sel for k in ks]
                cells.append(f"{statistics.median(v):.3f} ({max(v):.3f})" if v else "")
            z = [abs(r[k]["scale_err_pct"]) / r[k]["sd_pct"] for r in sel for k in ks if r["case"] != "out_of_round"]
            cells.append(f"{sum(v <= 2 for v in z)} of {len(z)}")
            out.append(f"| {cond} | {label} | " + " | ".join(cells) + " |")
    text = "\n".join(out) + "\n"
    if md_path:
        Path(md_path).write_text(text)
    return rs, text


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    one = sub.add_parser("one")
    one.add_argument("case")
    one.add_argument("condition", choices=CONDITIONS)
    one.add_argument("--seed", type=int, default=1)
    al = sub.add_parser("all")
    al.add_argument("--jobs", type=int, default=6)
    al.add_argument("--seeds", type=run.seeds_arg, default=[1, 2, 3, 4])
    for p in (one, al):
        p.add_argument("--out", default=str(BENCH_ROOT / "pairs"))
    rp = sub.add_parser("report")
    rp.add_argument("dir")
    rp.add_argument("--csv")
    rp.add_argument("--md")
    a = ap.parse_args()
    if a.command == "one":
        r = run_one(a.case, a.condition, a.seed, Path(a.out))
        print(json.dumps({k: v for k, v in r.items() if k != "traceback"}, default=float))
    elif a.command == "all":
        run_all(Path(a.out), a.jobs, a.seeds)
    else:
        print(report(a.dir, a.csv, a.md)[1])


if __name__ == "__main__":
    main()
