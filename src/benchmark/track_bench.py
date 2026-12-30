"""The tramline finders against known wheel tracks, and what they do for the camera.

Each synthetic photo is given its true outer ring and no tramline marks (as most saved photos were corrected),
and its tramlines are looked for twice: all together (field: src/geometry/wheeltracks.py) and one at a time from
seeds (single: automark.py and tramlines.py, the way before it). Every tramline found is matched to the nearest
true pair of tracks:
  right, wrong      right if no eighth of either track lies more than OFF_PX (its median) off the true track
  visible, found    true tramlines seen for more than LONG of the photo's height outside the formation, and how
                    many of them were found
  stray             of the wrong ones, those not on a true tramline at all: a stretch over a quarter of a gauge off it
  gauge_err_pct     the distance between a found one's two tracks against the true one there (the worst; stray ones left out)
  track_px          rms distance of the right ones' points from the true tracks (median over the tramlines)
  scale_err_pct     the camera fitted to the tracks found: its error in size over the formation, and z, the same
                    in its own stated sd (camera_bench.py)
"-close" after a condition: the same photo cut close round the ring and enlarged, as many real ones are, so that a
tramline through the formation is only two short stubs outside it.
Synthetic designs only. The finder's constants were set on seeds 1 to 12; the default seeds are others. Needs the
tracing environment.

    python src/benchmark/track_bench.py all --jobs 6 --out <dir>
    python src/benchmark/track_bench.py report <dir> [--csv <file>] [--md <file>]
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
from benchmark import camera_bench, designs, render, ring_bench, run, score  # noqa: E402
from geometry import camera, rectify  # noqa: E402
from geometry import tramlines as tl  # noqa: E402

CASES = ("ring_6_discs", "star")
CLOSE = "-close"
CONDITIONS = ("typical", "hard", "typical" + CLOSE, "hard" + CLOSE)
CLOSE_PAD, CLOSE_PX = 0.09, 1200      # crop left on each side of the ring, share of its width; the cut photo's longer side
FINDERS = ("single", "field")
OFF_PX = 1.5
LONG = 0.3
FIELDS = ("case", "condition", "seed", "finder", "visible", "found", "right", "wrong", "stray", "gauge_err_pct", "track_px", "worst_off_px",
          "scale_err_pct", "shape_rms_m", "sd_pct", "z", "refused", "find_seconds")


def true_tracks(sc, cam, size):
    """The scene's wheel tracks as photographed: [(points, points)] per tramline, in photo px."""
    w, h = size
    s = np.linspace(-250, 250, 4001)
    out = []
    for p, u in sc["tramlines"]:
        n = np.array([-u[1], u[0]])
        pair = []
        for side in (-0.5, 0.5):
            q = np.array(p) + s[:, None] * np.array(u) + side * render.GAUGE_M * n
            q = q[(np.abs(q) < sc["half"]).all(1)]
            x, y = render.ground_to_photo(cam, q[:, 0], q[:, 1])
            k = (x > 0) & (x < w - 1) & (y > 0) & (y < h - 1)
            pair.append(np.column_stack([x[k], y[k]]))
        if min(len(a) for a in pair) > 8:
            out.append(tuple(pair))
    return out


def cut_close(image, ring):
    """(the photo cut close round the ring and enlarged, what takes its old points to its new ones)."""
    h, w = image.shape[:2]
    lo, hi = ring.min(0), ring.max(0)
    a = np.maximum(np.floor(lo - CLOSE_PAD * (hi - lo)), 0).astype(int)
    b = np.minimum(np.ceil(hi + CLOSE_PAD * (hi - lo)), [w, h]).astype(int)
    cut = image[a[1]:b[1], a[0]:b[0]]
    q = CLOSE_PX / max(cut.shape[:2])
    out = cv2.resize(cut, None, fx=q, fy=q, interpolation=cv2.INTER_CUBIC)
    k = np.array(out.shape[1::-1]) / np.array(cut.shape[1::-1])
    return out, lambda pts: (np.asarray(pts, float) - a + 0.5) * k - 0.5


def in_view(tracks, w, h):
    """The stretches of true tracks inside a photo, tramlines with next to none of one track left out."""
    out = [tuple(t[((t > 0) & (t < [w - 1, h - 1])).all(1)] for t in pair) for pair in tracks]
    return [p for p in out if min(len(t) for t in p) > 8]


def true_gauge(points, pair):
    """The distance between a true pair's two tracks (px) where points of one of them were found."""
    P = np.asarray(points, float)
    A, B = sorted(pair, key=lambda t: float(np.median(np.abs(off(P, t)))))
    return float(np.median(np.abs(off(A[np.linalg.norm(P[:, None] - A[None], axis=2).argmin(1)], B))))


def off(points, track):
    """Signed distances (px) of points from a true track."""
    P, T = np.asarray(points, float), track[::2]
    j = np.linalg.norm(P[:, None] - T[None], axis=2).argmin(1)
    v = T[np.minimum(j + 1, len(T) - 1)] - T[np.maximum(j - 1, 0)]
    v = v / np.linalg.norm(v, axis=1)[:, None]
    return (P - T[j])[:, 1] * v[:, 0] - (P - T[j])[:, 0] * v[:, 1]


def match(tracks_px, truth):
    """The true tramline nearest a found one: (its number, the worst stretch's median distance, rms), px."""
    best = None
    for i, (a, b) in enumerate(truth):
        for pair in ((a, b), (b, a)):
            e = [off(p, t) for p, t in zip(tracks_px, pair)]
            parts = [abs(float(np.median(c))) for q in e for c in np.array_split(q, 8) if len(c)]
            if best is None or np.mean(parts) < best[0]:
                best = np.mean(parts), i, max(parts), float(np.sqrt((np.concatenate(e) ** 2).mean()))
    return best[1:]


def visible(pair, area, height):
    """Whether both tracks are in view outside the formation for more than LONG of the photo's height."""
    poly = tl.formation_area(area)

    def length(t):
        t = t[::4]
        out = [not tl._inside(poly, *q) for q in t]
        return sum(float(np.linalg.norm(b - a)) for a, b, k in zip(t, t[1:], out) if k)
    return min(length(t) for t in pair) > LONG * height


def compare(entries, truth, area, height):
    """Found entries (tramlines.snap's form) against the true tracks."""
    seen = {i for i, t in enumerate(truth) if visible(t, area, height)}
    hit, rms, wrong, stray, gauges = set(), [], [], 0, []
    for e in entries:
        i, worst, r = match(e["tracks_px"], truth)
        g = 2 * e["half_width_px"]
        true = true_gauge(e["tracks_px"][0], truth[i])
        if worst > true / 4:
            stray += 1
        else:
            gauges.append(100 * (g / true - 1))
        if worst <= OFF_PX and i not in hit:
            hit.add(i)
            rms.append(r)
        else:
            wrong.append(worst)
    return {"visible": len(seen), "found": len(hit & seen), "right": len(hit), "wrong": len(wrong),
            "stray": stray, "gauge_err_pct": round(max(gauges, key=abs), 2) if gauges else None,
            "track_px": round(statistics.median(rms), 3) if rms else None,
            "worst_off_px": round(max(wrong), 1) if wrong else None}


def run_one(name, cond, seed, finder, out_dir):
    t0 = time.time()
    res = {"case": name, "condition": cond, "seed": seed, "finder": finder}
    try:
        case = designs.by_name()[name]
        close = cond.endswith(CLOSE)
        sc = render.scene(case, cond.removesuffix(CLOSE), seed)
        ph = render.photo(sc)
        cam, (w, h) = ph["camera"], ph["size"]
        ring, tracks = ring_bench.true_outline(case, cam), true_tracks(sc, cam, (w, h))
        image, there = ph["image"], lambda pts: pts
        if close:
            image, there = cut_close(image, ring)
            h, w = image.shape[:2]
            ring, tracks = there(ring), in_view([tuple(map(there, t)) for t in tracks], w, h)
        area = [ring[::10].tolist()]
        run.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(run.BENCH_ROOT)) as tmp:
            path = Path(tmp) / "photo.jpg"
            cv2.imwrite(str(path), image, [cv2.IMWRITE_JPEG_QUALITY, 92])
            t1 = time.time()
            if finder == "field":
                got = rectify.snap_tramlines(path, w, h, area, [], [], field=True)[0]
            else:
                seeds, _ = rectify.auto_tramlines(path, area)
                got = rectify.snap_tramlines(path, w, h, area, seeds["tramlines"], seeds["even"], field=False)[0] \
                    if seeds else []
            res["find_seconds"] = round(time.time() - t1, 1)
        got = [e for e in got if e.get("ok") and e.get("tracks_px")]
        res.update(compare(got, tracks, area, h))
        if got:
            sol = camera.solve([e["tracks_px"] for e in got], area[0], w, h, even=len(got) >= 3)
            truth = camera_bench._truth_points()
            P = there(np.column_stack(render.ground_to_photo(cam, truth[:, 0], truth[:, 1])))
            f = sol["ring_assumed"]
            res.update(camera_bench.compare(truth, camera.to_ground(f["p"], np.array(f["centre"]), f["R"], P)
                                            * camera.metres_per_unit(f)))
            sd = camera.describe(sol)["ring_assumed"]["scale_sd_pct"]
            res.update(sd_pct=sd, z=round(res["scale_err_pct"] / max(sd, 1e-9), 2),
                       refused="; ".join(camera.doubts(sol)) or None)
        res["ok"] = True
    except (Exception, SystemExit) as e:
        res.update({"ok": False, "error": f"{type(e).__name__}: {e}"[:300], "traceback": traceback.format_exc()[-1500:]})
    res["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.{cond}.{seed}.{finder}.json").write_text(json.dumps(score.plain(res)) + "\n")
    return res


def rows(out_dir):
    return [json.loads(p.read_text()) for p in sorted(Path(out_dir).glob("*.json"))]


def summary_md(rs):
    done = [r for r in rs if r.get("ok")]
    out = [f"{len(rs)} runs, {len(rs) - len(done)} failed.", "",
           "| Condition | Finder | Photos | Tramlines found | Right in all | Wrong ones kept (stray) | Gauge error % (median, worst) | Track error px | Size error % "
           "(median, worst) | Within 2 sd | Refused |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for cond in CONDITIONS:
        for finder in FINDERS:
            g = [r for r in done if r["condition"] == cond and r["finder"] == finder]
            if not g:
                continue
            px = [r["track_px"] for r in g if r["track_px"] is not None]
            ge = [abs(r["gauge_err_pct"]) for r in g if r.get("gauge_err_pct") is not None]
            e = [abs(r["scale_err_pct"]) for r in g if r.get("scale_err_pct") is not None]
            out.append(f"| {cond} | {finder} | {len(g)} | {sum(r['found'] for r in g)} of {sum(r['visible'] for r in g)} "
                       f"| {sum(r['right'] for r in g)} | {sum(r['wrong'] for r in g)} ({sum(r['stray'] for r in g)}) "
                       f"| {f'{statistics.median(ge):.1f}, {max(ge):.1f}' if ge else '-'} | {f'{statistics.median(px):.2f}' if px else '-'} | "
                       + (f"{statistics.median(e):.2f}, {max(e):.2f}" if e else "-")
                       + f" | {sum(abs(r['z']) <= 2 for r in g if r.get('z') is not None)} of {len(e)}"
                       f" | {sum(bool(r.get('refused')) for r in g)} |")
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
            print(r["case"], r["condition"], r["seed"], r["finder"], r.get("error"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("all")
    a.add_argument("--jobs", type=int, default=6)
    a.add_argument("--seeds", default="13-18")
    a.add_argument("--out", type=Path, required=True)
    o = sub.add_parser("one")
    o.add_argument("case")
    o.add_argument("condition")
    o.add_argument("seed", type=int)
    o.add_argument("finder", choices=FINDERS)
    o.add_argument("--out", type=Path, required=True)
    r = sub.add_parser("report")
    r.add_argument("dir", type=Path)
    r.add_argument("--csv")
    r.add_argument("--md")
    args = ap.parse_args()
    if args.cmd == "one":
        cv2.setNumThreads(1)
        res = run_one(args.case, args.condition, args.seed, args.finder, args.out)
        print({k: v for k, v in res.items() if k != "traceback"})
    elif args.cmd == "report":
        report(args.dir, args.csv, args.md)
    else:
        lo, _, hi = args.seeds.partition("-")
        todo = [(c, k, str(s), f) for s in range(int(lo), int(hi or lo) + 1) for c in CASES for k in CONDITIONS
                for f in FINDERS if not (args.out / f"{c}.{k}.{s}.{f}.json").exists()]
        with ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(lambda t: subprocess.run([sys.executable, __file__, "one", *t, "--out", str(args.out)],
                                                   stdout=subprocess.DEVNULL), todo))
        report(args.out)


if __name__ == "__main__":
    main()
