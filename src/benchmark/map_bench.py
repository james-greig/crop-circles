"""Score the flattened-crop probability map (geometry/cropmap.py) against synthetic truth.

Each run maps one synthetic photo both ways (light "field" and "local") and compares every pixel the map
reads with the truth there:
  stage A  the exact overhead image (render.overhead): truth is exact;
  stage B  a camera photo through the whole pipeline (correction with the camera, trace): truth is carried
           from each corrected pixel to the photo by the correction's own map (cropmap.photo_px) and from the
           photo to the ground by the TRUE camera, so the correction's errors are not charged to the map.

Measures, on the pixels the map reads (inside the map, not unknown):
  err_pct          wrong at 50%;   threshold_err_pct  the vectoriser's threshold, wrong on the same pixels
  confident_wrong_pct   wrong with p below 0.1 or above 0.9
  ece              calibration: |said - found| over ten bins of p, weighted by their pixels
  brier            mean (p - truth)^2
  area_ratio       flattened area at 50% over the true flattened area (1: edges not pushed)
  track_cover_pct  share of true wheel-track pixels in the map marked unknown (wheel track)
  unknown_pct      share of the map unknown, by reason

  core_err_pct     err_pct within ROI_R ring radii only, so that maps of different extent compare
  design_cover_pct share of the design's flattened crop (damage left out) that the photo shows and the map covers
  low_wrong_pct    of the pixels marked low contrast, the share the reading would have got wrong
Under a shadow (conditions shadow_60, _40 and _15: the typical field with part of the design at 60, 40 or 15%
of its brightness), clear of the shadow's edge by SHADOW_CLEAR_M:
  shade_read_pct, shade_err_pct   share of the shaded map read (not unknown), and wrong of that
  lit_low_pct, lit_err_pct        share of the lit map marked low contrast, and wrong of what is read there

Four more conditions (stage A only), for the faults real photos showed. Each is the typical field, changed:
  faint         the two crops FAINT["contrast"] as far apart, with coarser grain and no tramlines, in light that
                changes gently: open field past a ring must not be read as flattened (light "local")
  pale_tracks   tramlines nobody marked, each wheel track pale and PALE_TRACK_M wide
  pale_strips   the same, each tramline one pale strip PALE_STRIP_M wide (its two tracks run together)
  watermark     a photographer's white lettering over the photo, across the ring's lower edge
And, for all conditions:
  open_err_pct  of the standing crop read that is over OPEN_M from any flattened crop, the share read as flattened
  astray_pct    share of the map past ROI_R ring radii and over GROW_M + 1 m from any flattened crop: field it was
                led into by something else
  text_flat_pct share of a watermark's pixels in the map that are read as flattened

    python src/benchmark/map_bench.py one star hard A --seed 2
    python src/benchmark/map_bench.py all --jobs 6 --seeds 1-4 --out <dir>
    python src/benchmark/map_bench.py report <dir> --csv x.csv --md x.md
    python src/benchmark/map_bench.py text --md x.md      # can lettering be told from crop? (text_rules)
Needs the tracing environment (README.md).
"""

import argparse
import csv
import json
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

from benchmark import designs, render  # noqa: E402
from benchmark import run as bench  # noqa: E402
from geometry import cropmap, rectify, trace  # noqa: E402
import photo_fetch  # noqa: E402

LIGHTS = ("field", "local")
SHADOWS = {"shadow_60": 0.6, "shadow_40": 0.4, "shadow_15": 0.15}     # brightness left under the shadow
SHADOW_EDGE_M = 1.0     # the shadow's edge is this soft (Gaussian sd)
SHADOW_CLEAR_M = 2.0    # shade and light are scored this far clear of it
FAINT = {"contrast": 0.5, "grain": 0.08, "grain_m": 0.12, "gradient": 0.05}     # grain: sd; gradient: over 30 m
PALE_TRACK_M, PALE_STRIP_M = 0.9, 2.6
PALE = 0.9              # a pale track's colour, this far from standing to flattened crop's
UNMARKED = ("pale_tracks", "pale_strips")
FIELDS = ("faint",) + UNMARKED + ("watermark",)
WATERMARK, TEXT_PX, TEXT_OPAQUE = "PHOTO A N OTHER 2020", 30, 0.7       # its words, height and strength
OPEN_M = 3.0
STAGES = {"A": ("clean", "typical", "hard") + tuple(SHADOWS) + FIELDS, "B": ("clean", "typical", "hard", "shadow_40")}
SEEDS = {("B", "shadow_40"): (1, 2)}           # seeds a stage and condition is limited to


def scene(case, cond, seed):
    """render.scene, or for a shadow condition the typical field with a straight-edged shadow over part of the
    design (its edge up to 12 m from the centre, any direction). sc["shade"]: how far into the shadow a point
    (x, y) metres lies, or None. sc["marked"]: whether the map is told of the tramlines."""
    if cond in FIELDS:
        return _changed_field(render.scene(case, "typical", seed), cond, seed)
    if cond not in SHADOWS:
        return dict(render.scene(case, cond, seed), shade=None, marked=True)
    sc = render.scene(case, "typical", seed)
    rng = np.random.default_rng([seed, 77])
    a, off = rng.uniform(0, 2 * np.pi), rng.uniform(0, 12)
    into = lambda x, y: x * np.cos(a) + y * np.sin(a) - off  # noqa: E731
    X, Y = render.ground_xy(sc["gppm"], sc["half"])
    dark = cv2.GaussianBlur((into(X, Y) > 0).astype(np.float32), (0, 0), SHADOW_EDGE_M * sc["gppm"])
    sc["ground"] = sc["ground"] * (1 - (1 - SHADOWS[cond]) * dark)[..., None]
    return dict(sc, shade=into, marked=True)


def _changed_field(sc, cond, seed):
    """The typical field sc as the conditions FIELDS have it."""
    img, g, half, flat = sc["ground"], sc["gppm"], sc["half"], sc["observed_mask"].astype(bool)
    tracks = render.track_mask(sc["tramlines"], g, half) & ~flat
    if cond == "watermark":
        return dict(sc, shade=None, marked=True, text=True)
    towards = lambda k: render.STANDING_BGR + k * (render.FLAT_BGR - render.STANDING_BGR)  # noqa: E731
    img[tracks] *= (render.STANDING_BGR / render.SOIL_BGR).astype(np.float32)               # the wheel tracks taken out
    X, Y = render.ground_xy(g, half)
    if cond == "faint":
        img[flat] *= (towards(FAINT["contrast"]) / render.FLAT_BGR).astype(np.float32)
        rng = np.random.default_rng([seed, 78])
        a = rng.uniform(0, 2 * np.pi)
        grain = cv2.GaussianBlur(rng.normal(0, 1, flat.shape).astype(np.float32), (0, 0), FAINT["grain_m"] * g)
        light = 1 + FAINT["gradient"] * (X * np.cos(a) + Y * np.sin(a)) / 30
        img *= ((1 + FAINT["grain"] * grain / grain.std()) * light)[..., None].astype(np.float32)
        return dict(sc, ground=img, tramlines=[], shade=None, marked=True)
    pale = np.zeros(flat.shape, bool)
    for p, u in sc["tramlines"]:
        d = np.abs((X - p[0]) * -u[1] + (Y - p[1]) * u[0])
        pale |= d < PALE_STRIP_M / 2 if cond == "pale_strips" else np.abs(d - render.GAUGE_M / 2) < PALE_TRACK_M / 2
    img[pale & ~flat] *= (towards(PALE) / render.STANDING_BGR).astype(np.float32)
    return dict(sc, ground=img, shade=None, marked=False)


def _letters(shape, words, high, middle):
    """How much of each pixel (0 to 1) white lettering high px tall covers, its middle at (x, y)."""
    font, thick = cv2.FONT_HERSHEY_SIMPLEX, max(1, round(high / 10))
    k = cv2.getFontScaleFromHeight(font, int(high), thick)
    (w, h), _ = cv2.getTextSize(words, font, k, thick)
    m = np.zeros(shape, np.uint8)
    cv2.putText(m, words, (int(middle[0] - w / 2), int(middle[1] + h / 2)), font, k, 255, thick, cv2.LINE_AA)
    return m.astype(np.float32) / 255


def _printed(img, cover, opaque, quality):
    """img with white lettering over it (cover: _letters), saved as a JPEG again."""
    a = (cover * opaque)[..., None]
    out = np.clip(img * (1 - a) + 255 * a, 0, 255).astype(np.uint8)
    return cv2.imdecode(cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, quality])[1], cv2.IMREAD_COLOR)


def _ground_truth(sc, X, Y, ok):
    """The truth at ground points X, Y (metres): flattened crop, wheel tracks, whether the photo shows it, the
    design alone, and metres into the shadow (None without one)."""
    g, half = sc["gppm"], sc["half"]
    n = sc["observed_mask"].shape[0]
    gx = np.round((X + half) * g - 0.5)
    gy = np.round((half - Y) * g - 0.5)
    ok = ok & np.isfinite(gx) & np.isfinite(gy) & (gx >= 0) & (gy >= 0) & (gx < n) & (gy < n)
    gx = np.where(ok, gx, 0).astype(int)
    gy = np.where(ok, gy, 0).astype(int)
    tracks = render.track_mask(sc["tramlines"], g, half)
    return {"flat": sc["observed_mask"][gy, gx].astype(bool) & ok, "tracks": tracks[gy, gx] & ok, "shown": ok,
            "design": sc["design_mask"][gy, gx].astype(bool) & ok,
            "shade": sc["shade"](X, Y) if sc["shade"] else None}


def ring_of(case):
    """The largest ring or circle: (r_in, r_out) as vectorise.outer_ring gives them, and its centre (a
    pictogram's is not the design's)."""
    s = max((s for s in case["design"]["shapes"] if s["type"] in ("ring", "circle")),
            key=lambda s: s.get("r_out", s.get("r", 0)))
    return (s.get("r_in", 0.8 * s.get("r", 0)), s.get("r_out", s.get("r"))), (s["cx"], s["cy"])


def stage_a(sc):
    ov = render.overhead(sc)
    h, w = ov["image"].shape[:2]
    u, v = np.meshgrid(np.arange(w, dtype=np.float64), np.arange(h, dtype=np.float64))
    X, Y = render.frame_to_ground(ov["frame"], u, v)
    truth = _ground_truth(sc, X, Y, np.ones((h, w), bool))
    ring, centre = ring_of(sc["case"])
    if sc.get("text"):
        low = trace.to_px(ov["frame"], (centre[0], centre[1] - ring[1]))
        cover = _letters((h, w), WATERMARK, TEXT_PX, low)
        ov["image"] = _printed(ov["image"], cover, TEXT_OPAQUE, render.CONDITIONS["typical"]["jpeg"])
        truth["text"] = cover > 0.5
    trams = ov["tramlines"] if sc["marked"] else []
    maps = {light: cropmap.crop_map(ov["image"], ov["frame"], None, ring, trams, light=light,
                                    centre_m=centre) for light in LIGHTS}
    return maps, truth


def _in_image(sc, cam, res, out_wh):
    """The share (%) of the design that lies inside the corrected image: what no map of it can cover."""
    gy, gx = np.nonzero(sc["design_mask"])
    g, half = sc["gppm"], sc["half"]
    u, v = render.ground_to_photo(cam, (gx + 0.5) / g - half, half - (gy + 0.5) / g)
    lens, H = res.get("lens"), np.asarray(res["H"], float)
    if lens and lens.get("k"):                      # homography.undistort, on arrays
        (cx, cy), R, k = lens["centre"], lens["R"], lens["k"]
        s = 1 + k * ((u - cx) ** 2 + (v - cy) ** 2) / R ** 2
        u, v = cx + (u - cx) / s, cy + (v - cy) / s
    q = H @ np.vstack([u, v, np.ones_like(u)])
    x, y = q[0] / q[2], q[1] / q[2]
    return 100 * float(((q[2] > 0) & (x >= 0) & (y >= 0) & (x < out_wh[0]) & (y < out_wh[1])).mean())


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
    trace.trace_formation(fid, method="mask")
    maps = {}
    for light in LIGHTS:
        maps[light], bgr = cropmap.for_formation(fid, light)
    res = rec["result"]
    px, py, ok = cropmap.photo_px(res["H"], res.get("lens"), (bgr.shape[1], bgr.shape[0]))
    ok &= (px >= 0) & (py >= 0) & (px < w - 1) & (py < h - 1)
    X, Y = render.photo_to_ground(ph["camera"], np.where(ok, px, w / 2), np.where(ok, py, h / 2))
    truth = _ground_truth(sc, X, Y, ok)
    info = {"lens": bool(res.get("lens")), "camera_used": (res.get("camera") or {}).get("used"),
            "design_in_image_pct": round(_in_image(sc, ph["camera"], res, (bgr.shape[1], bgr.shape[0])), 1)}
    return maps, truth, info


def score(m, truth):
    flat, tracks, shown = truth["flat"], truth["tracks"], truth["shown"]
    p = m["p_flat"]
    read = np.isfinite(p) & shown
    out = {k: v for k, v in m["info"].items() if k in ("two_crops_gain", "separation", "uncertain_pct", "flat_pct",
                                                    "beyond_ring_pct")}
    out["unknown_pct"] = m["info"]["unknown_pct"]
    on_tracks = m["roi"] & tracks
    out["track_cover_pct"] = (round(100 * float((m["unknown"][on_tracks] == cropmap.TRACK).mean()), 1)
                              if on_tracks.any() else None)
    design = truth["design"]
    out["design_cover_pct"] = round(100 * float(m["roi"][design].mean()), 1) if design.any() else None
    low = (m["unknown"] == cropmap.LOW_CONTRAST) & shown
    if "reading" in m and low.any():
        out["low_wrong_pct"] = round(100 * float(((m["reading"][low] > 0.5) != flat[low]).mean()), 1)
    off = cv2.distanceTransform((~flat).astype(np.uint8), cv2.DIST_L2, 5) / m["info"]["px_per_m"]      # metres from any
    if "core" in m:
        out["astray_pct"] = round(100 * float((m["roi"] & ~m["core"] & shown & (off > cropmap.GROW_M + 1)).sum())
                                  / max(1, int(m["roi"].sum())), 2)
    open_field = read & ~tracks & (off > OPEN_M)
    if open_field.any():
        out["open_err_pct"] = round(100 * float((p[open_field] > 0.5).mean()), 3)
    if truth.get("text") is not None:
        on = truth["text"] & read
        there = int((truth["text"] & m["roi"]).sum())
        out["text_flat_pct"] = round(100 * float((p[on] > 0.5).sum()) / max(1, there), 1)
    if truth["shade"] is not None:
        there = m["roi"] & shown & ~tracks
        for name, part in (("shade", truth["shade"] > SHADOW_CLEAR_M), ("lit", truth["shade"] < -SHADOW_CLEAR_M)):
            part = part & there
            if part.any():
                out[f"{name}_low_pct"] = round(100 * float(low[part].mean()), 2)
                out[f"{name}_read_pct"] = round(100 * float(read[part].mean()), 2)
            part = part & read
            if part.any():
                out[f"{name}_err_pct"] = round(100 * float(((p[part] > 0.5) != flat[part]).mean()), 3)
    if not read.any():
        out["read_px"] = 0
        return out
    q, t = p[read].astype(np.float64), flat[read]
    wrong = (q > 0.5) != t
    core = m.get("core", m["roi"])[read]
    bins = np.minimum((q * 10).astype(int), 9)
    out.update({
        "read_px": int(read.sum()),
        "err_pct": round(100 * float(wrong.mean()), 3),
        "core_err_pct": round(100 * float(wrong[core].mean()), 3) if core.any() else None,
        "threshold_err_pct": round(100 * float((m["threshold"][read].astype(bool) != t).mean()), 3),
        "confident_wrong_pct": round(100 * float((wrong & ((q < 0.1) | (q > 0.9))).mean()), 3),
        "ece": round(float(sum((bins == b).mean() * abs(q[bins == b].mean() - t[bins == b].mean())
                               for b in range(10) if (bins == b).any())), 4),
        "brier": round(float(((q - t) ** 2).mean()), 4),
        "area_ratio": round(float((q > 0.5).sum() / max(1, t.sum())), 4),
    })
    return out


def run_one(name, cond, stage, seed, out_dir):
    case = designs.by_name()[name]
    key = f"{name}.{cond}.{stage}.{seed}"
    t0 = time.time()
    result = {"case": name, "condition": cond, "stage": stage, "seed": seed}
    try:
        sc = scene(case, cond, seed)
        if stage == "A":
            maps, truth = stage_a(sc)
            info = {}
        else:
            bench.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=str(bench.BENCH_ROOT)) as tmp:
                maps, truth, info = stage_b(sc, Path(tmp), bench.SUPPORTED_FID.format(seed % 10000))
        result["info"] = info
        result["lights"] = {light: score(m, truth) for light, m in maps.items()}
        result["ok"] = True
    except (Exception, SystemExit) as e:   # a run that fails is a result too
        result["ok"] = False
        result["error"] = f"{type(e).__name__}: {e}"[:300]
        result["traceback"] = traceback.format_exc()[-1500:]
    result["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{key}.json").write_text(json.dumps(result, indent=1) + "\n")
    return result


def _even(img):
    """Where the photo is pale and has no grain, as opaque lettering has none."""
    g = img.astype(np.float32).mean(axis=2)
    sd = np.sqrt(np.maximum(cv2.blur(g * g, (3, 3)) - cv2.blur(g, (3, 3)) ** 2, 0))
    return cv2.dilate(((sd < 1.5) & (img.min(axis=2) > 200)).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0


def _whiteness(img):
    """How near white a pixel is: its least channel over its greatest, where it is not dark."""
    f = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 0.7)
    return f.min(axis=2) / np.maximum(f.max(axis=2), 1) * (f.max(axis=2) > 110)


def _row_of_letters(flat):
    """Pieces of flat shaped and set like lettering: small, thin, of one height, six or more in a straight row."""
    _, lab, st, ce = cv2.connectedComponentsWithStats(flat.astype(np.uint8), connectivity=8)
    small = [(i, *ce[i], st[i][3]) for i in range(1, len(st))
             if 8 <= st[i][3] <= 60 and st[i][2] <= 2 * st[i][3] and 0.08 < st[i][4] / (st[i][2] * st[i][3]) < 0.75]
    keep = set()
    for _, _, y, h in small:
        run = []
        for x, j in sorted((x, j) for j, x, Y, H in small if abs(Y - y) < 0.3 * h and 0.7 < H / h < 1.4) + [(np.inf, 0)]:
            if run and x - run[-1][0] > 3 * h:
                keep |= {q for _, q in run} if len(run) >= 6 else set()
                run = []
            run.append((x, j))
    return np.isin(lab, sorted(keep)) if keep else np.zeros(lab.shape, bool)


def text_rules():
    """Can lettering printed over a photo be told from crop, from the photo alone? A table (Markdown) of what
    three rules would mark: whiter than any crop of the plain scenes (_whiteness); without grain (_even); small
    pieces in a row (_row_of_letters); and the first and last together. On lettering printed over the star, and on
    the same words laid in the crop, its flattened crop bleached part of the way to white, as straw is in strong
    sun."""
    case, seed = designs.by_name()["star"], 1
    lines = ["| Scene | White | No grain | In a row | White and in a row | Read as flattened |",
             "|---|---|---|---|---|---|"]
    ring, _ = ring_of(case)
    plain = {cond: render.scene(case, cond, seed) for cond in ("typical", "hard")}
    seen = {cond: render.overhead(dict(sc, rng=np.random.default_rng(5))) for cond, sc in plain.items()}
    white = max(float(_whiteness(ov["image"]).max()) for ov in seen.values())

    def row(name, img, ov, at):
        m = cropmap.crop_map(img, ov["frame"], None, ring, ov["tramlines"])
        flat = m["reading"] > 0.5
        w, r = _whiteness(img) > white, _row_of_letters(flat)
        lines.append(f"| {name} | " + " | ".join(f"{100 * float(v[at].mean()):.0f}%"
                                                  for v in (w, _even(img), r, w & r, flat)) + " |")
    for cond, ov in seen.items():
        for high in (15, 30):
            for opaque in (0.3, 0.5, 0.7, 1.0):
                cover = _letters(ov["image"].shape[:2], WATERMARK, high, (600, 840))
                row(f"printed, {high} px, {100 * opaque:.0f}% opaque ({cond})",
                    _printed(ov["image"], cover, opaque, render.CONDITIONS[cond]["jpeg"]), ov, cover > 0.5)
    sc = plain["typical"]
    g, half = sc["gppm"], sc["half"]
    laid = _letters(sc["observed_mask"].shape, "WE ARE HERE TO STAY", 2.7 * g, (half * g, (half + 35.5) * g)) > 0.5
    for bleach in (0.0, 0.3, 0.6, 0.9):
        img = sc["ground"].copy()
        img[laid] *= (render.FLAT_BGR / render.STANDING_BGR).astype(np.float32)
        flat = laid | sc["observed_mask"].astype(bool)
        light = img[flat] / render.FLAT_BGR.astype(np.float32)
        img[flat] = img[flat] * (1 - bleach) + 255 * bleach * light.mean(axis=1, keepdims=True)
        ov = render.overhead(dict(sc, ground=img, rng=np.random.default_rng(5)))
        h, w = ov["image"].shape[:2]
        X, Y = render.frame_to_ground(ov["frame"], *np.meshgrid(np.arange(w, dtype=float), np.arange(h, dtype=float)))
        at = _ground_truth(dict(sc, observed_mask=laid, shade=None), X, Y, np.ones((h, w), bool))["flat"]
        row(f"**laid in the crop**, bleached {100 * bleach:.0f}%", ov["image"], ov, at)
    return "\n".join(lines) + "\n"


def suite(seeds):
    return [(c["name"], cond, stage, s) for stage, conds in STAGES.items() for s in seeds
            for c in designs.library() for cond in conds if s in SEEDS.get((stage, cond), seeds)]


def run_all(out_dir, jobs, seeds):
    bench.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
    todo = [r for r in suite(seeds) if not (out_dir / "{}.{}.{}.{}.json".format(*r)).exists()]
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


COLUMNS = ["case", "condition", "stage", "seed", "light", "ok", "read_px", "err_pct", "core_err_pct",
           "threshold_err_pct", "confident_wrong_pct", "ece", "brier", "area_ratio", "track_cover_pct",
           "unknown_outside_pct", "unknown_track_pct", "unknown_low_contrast_pct", "uncertain_pct", "two_crops_gain",
           "design_cover_pct", "design_in_image_pct", "low_wrong_pct", "shade_read_pct", "shade_low_pct",
           "shade_err_pct", "lit_read_pct", "lit_low_pct", "lit_err_pct", "open_err_pct", "beyond_ring_pct", "astray_pct",
           "text_flat_pct", "error"]


def rows(out_dir):
    out = []
    for p in sorted(Path(out_dir).glob("*.json")):
        r = json.loads(p.read_text())
        base = {k: r[k] for k in ("case", "condition", "stage", "seed", "ok")}
        if not r["ok"]:
            out.append(dict(base, error=r.get("error", "")))
            continue
        for light, s in r["lights"].items():
            u = s.get("unknown_pct", {})
            out.append(dict(base, light=light, unknown_outside_pct=u.get("outside the photo"),
                            design_in_image_pct=(r.get("info") or {}).get("design_in_image_pct"),
                            unknown_track_pct=u.get("wheel track"), unknown_low_contrast_pct=u.get("low contrast"),
                            **{k: s.get(k) for k in COLUMNS if k in s}))
    return out


def _med(vals):
    v = sorted(x for x in vals if x is not None)
    return None if not v else (v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2)


def _fmt(v, nd=1):
    return "–" if v is None else f"{v:.{nd}f}"


def summary_md(rs):
    lines = ["Medians over runs (designs x seeds); err and threshold err on the same pixels. "
             "Worst: the run with the largest err.", "",
             "| Stage | Condition | Light | Runs | Err % | Threshold err % | Confident wrong % | ECE | Area ratio | "
             "Tracks covered % | Worst err % (run) |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for stage in STAGES:
        for cond in STAGES[stage]:
            for light in LIGHTS:
                g = [r for r in rs if r["stage"] == stage and r["condition"] == cond and r.get("light") == light
                     and r.get("err_pct") is not None]
                if not g:
                    continue
                worst = max(g, key=lambda r: r["err_pct"])
                lines.append(f"| {stage} | {cond} | {light} | {len(g)} | {_med(r['err_pct'] for r in g):.2f} | "
                             f"{_med(r['threshold_err_pct'] for r in g):.2f} | "
                             f"{_med(r['confident_wrong_pct'] for r in g):.2f} | {_med(r['ece'] for r in g):.4f} | "
                             f"{_med(r['area_ratio'] for r in g):.4f} | {_fmt(_med(r['track_cover_pct'] for r in g))} | "
                             f"{worst['err_pct']:.2f} ({worst['case']}/{worst['seed']}) |")
    lines += ["", "What the map leaves out: median and worst share of the map called low contrast; how much of what "
              "was called low contrast would have been read wrongly; and the least of a design covered (flattened crop "
              "in the image, damage included).", "",
              "| Stage | Condition | Light | Low contrast %, median / worst | Of it wrong % | Least covered % (run) |",
              "|---|---|---|---|---|---|"]
    for stage in STAGES:
        for cond in STAGES[stage]:
            for light in LIGHTS:
                g = [r for r in rs if r["stage"] == stage and r["condition"] == cond and r.get("light") == light]
                if not g:
                    continue
                low = [r.get("unknown_low_contrast_pct") or 0 for r in g]
                seen = [r for r in g if r.get("design_cover_pct") is not None]
                least = min(seen, key=lambda r: r["design_cover_pct"]) if seen else None
                lines.append(f"| {stage} | {cond} | {light} | {_med(low):.1f} / {max(low):.1f} | "
                             f"{_fmt(_med(r.get('low_wrong_pct') for r in g))} | "
                             + (f"{least['design_cover_pct']:.1f} ({least['case']}/{least['seed']}) |" if least else "– |"))
    if any(r["condition"] in SHADOWS and r["ok"] for r in rs):
        lines += ["", f"Under a shadow, {SHADOW_CLEAR_M:g} m clear of its edge (medians; in brackets the runs with more "
                  "than 5% wrong, of those where at least 5% was read).", "",
                  "| Stage | Shadow | Light | Runs | Shade: read % | Shade: wrong % | In the light: read % | "
                  "In the light: wrong % |", "|---|---|---|---|---|---|---|---|"]
        for stage in STAGES:
            for cond in (c for c in STAGES[stage] if c in SHADOWS):
                for light in LIGHTS:
                    g = [r for r in rs if r["stage"] == stage and r["condition"] == cond and r.get("light") == light]
                    if not g:
                        continue
                    cells = []
                    for part in ("shade", "lit"):
                        had = [r for r in g if (r.get(f"{part}_read_pct") or 0) >= 5]
                        bad = sum((r.get(f"{part}_err_pct") or 0) > 5 for r in had)
                        cells += [_fmt(_med(r.get(f"{part}_read_pct") for r in g)),
                                  f"{_fmt(_med(r.get(f'{part}_err_pct') for r in had), 2)} ({bad} of {len(had)})"]
                    lines.append(f"| {stage} | {cond} | {light} | {len(g)} | " + " | ".join(cells) + " |")
    lines += ["", f"Field taken for the design (median / worst): standing crop over {OPEN_M:g} m from any flattened crop read as "
              "flattened; the share of the map that strayed into the field; uncertain pixels (p 0.1 to 0.9); and, "
              "under a watermark, the share of its lettering read as flattened.", "",
              "| Stage | Condition | Light | Open field wrong % | Map astray % | Uncertain % | Lettering read as flattened % |",
              "|---|---|---|---|---|---|---|"]
    for stage in STAGES:
        for cond in STAGES[stage]:
            for light in LIGHTS:
                g = [r for r in rs if r["stage"] == stage and r["condition"] == cond and r.get("light") == light]
                cells = []
                for key, nd in (("open_err_pct", 2), ("astray_pct", 1), ("uncertain_pct", 1), ("text_flat_pct", 0)):
                    v = [r[key] for r in g if r.get(key) is not None]
                    cells.append(f"{_fmt(_med(v), nd)} / {_fmt(max(v), nd)}" if v else "–")
                if g:
                    lines.append(f"| {stage} | {cond} | {light} | " + " | ".join(cells) + " |")
    failed = [r for r in rs if not r["ok"]]
    lines += ["", f"Failed runs: {len(failed)}" + "".join(f"\n- {r['case']}/{r['condition']}/{r['stage']}/{r['seed']}: "
                                                         f"{r.get('error', '')[:120]}" for r in failed)]
    # per design, local against field: where local light helps and where it hurts
    lines += ["", "Local light against field, per design (median err %, all stages and conditions):", "",
              "| Design | Field | Local |", "|---|---|---|"]
    for c in designs.library():
        f = _med(r.get("err_pct") for r in rs if r["case"] == c["name"] and r.get("light") == "field")
        lo = _med(r.get("err_pct") for r in rs if r["case"] == c["name"] and r.get("light") == "local")
        if f is not None:
            lines.append(f"| {c['name']} | {_fmt(f, 2)} | {_fmt(lo, 2)} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    one = sub.add_parser("one")
    one.add_argument("case")
    one.add_argument("condition", choices=list(render.CONDITIONS) + list(SHADOWS) + list(FIELDS))
    one.add_argument("stage", choices=list(STAGES))
    one.add_argument("--seed", type=int, default=1)
    one.add_argument("--out", default=str(bench.BENCH_ROOT / "maps"))
    al = sub.add_parser("all")
    al.add_argument("--jobs", type=int, default=6)
    al.add_argument("--seeds", type=bench.seeds_arg, default=[1])
    al.add_argument("--out", default=str(bench.BENCH_ROOT / "maps"))
    rp = sub.add_parser("report")
    rp.add_argument("dir")
    rp.add_argument("--csv")
    rp.add_argument("--md")
    tx = sub.add_parser("text")
    tx.add_argument("--md")
    a = ap.parse_args()
    if a.command == "one":
        r = run_one(a.case, a.condition, a.stage, a.seed, Path(a.out))
        print(json.dumps({k: v for k, v in r.items() if k != "traceback"}, indent=1)[:3000])
    elif a.command == "all":
        run_all(Path(a.out), a.jobs, a.seeds)
    elif a.command == "text":
        md = text_rules()
        if a.md:
            Path(a.md).write_text(md)
        print(md)
    else:
        rs = rows(a.dir)
        if a.csv:
            with open(a.csv, "w", newline="") as fh:
                wr = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="ignore")
                wr.writeheader()
                wr.writerows(rs)
        md = summary_md(rs)
        if a.md:
            Path(a.md).write_text(md)
        print(md)


if __name__ == "__main__":
    main()
