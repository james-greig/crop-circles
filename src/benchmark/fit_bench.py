"""Score the joint fit (geometry/fit.py) on synthetic photos, beside today's tracer on the same photos.

    python src/benchmark/fit_bench.py prepare --plan tune --jobs 4      # photos, maps and today's traces: slow, kept
"""

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from benchmark import designs, render, twins  # noqa: E402
from benchmark import run as bench  # noqa: E402
from geometry import cropmap, rectify, trace  # noqa: E402
from geometry import vectorise as vz  # noqa: E402
import photo_fetch  # noqa: E402

KEPT = bench.BENCH_ROOT / "fit"
SEALED = range(101, 109)


def open_seed(seed):
    if seed in SEALED:
        raise SystemExit(f"seed {seed} is kept for the final score (docs/phase-3-plan.md, 2.7)")


# ---------------------------------------------------------------- photos, maps and today's traces, made once

def prepare_one(name, cond, seed, out=None):
    """One synthetic photo taken through the whole of today's pipeline, and kept: the photo, its correction and map, what
    the detectors are given, today's trace (measured layer) and what is needed of the truth."""
    open_seed(seed)
    cv2.setNumThreads(1)
    out = Path(out or KEPT)
    out.mkdir(parents=True, exist_ok=True)
    key = f"{name}.{cond}.{seed}"
    fid = bench.SUPPORTED_FID.format(seed % 10000)
    t0 = time.time()
    sc = render.scene(bench.case_named(name), cond, seed)
    shot, given, spent = {}, {}, {}
    take, real = render.photo, vz.revectorise

    def photo(*a, **k):
        shot.update(take(*a, **k))
        return dict(shot)

    def revectorise(draft, path, idealise=True):
        given.update(image=Path(path).read_bytes(), frame=trace.frame(draft), ring=vz.outer_ring(draft["design"]),
                     weights=(draft["work"].get("colour_map") or {}).get("weights_rgb"),
                     tramlines=draft["design"].get("tramlines", []))
        t = time.time()
        try:
            return real(draft, path, idealise=False)
        finally:
            spent["vectorise"] = time.time() - t
    bench.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(bench.BENCH_ROOT)) as tmp, mock.patch.object(render, "photo", photo), \
            mock.patch.object(vz, "revectorise", revectorise):
        info = bench.stage_b(sc, Path(tmp), fid)[1]
        m, _ = cropmap.for_formation(fid)
        jpg = (Path(tmp) / "photos" / f"{fid}.jpg").read_bytes()
    cam = shot["camera"]
    about = {"case": name, "condition": cond, "seed": seed, "H": info["traced"]["H"], "lens": info["traced"]["lens"],
             "frame": {k: float(given["frame"][k]) for k in ("cx", "cy", "s", "work")},
             "camera": {"H": np.asarray(cam["H"]).tolist(), "k": float(cam["k"]), "centre": np.asarray(cam["centre"]).tolist(),
                        "diag": float(cam["diag"]), "size": [int(v) for v in cam["size"]]},
             "gppm": sc["gppm"], "half": sc["half"], "tramlines": [[p.tolist(), u.tolist()] for p, u in sc["tramlines"]],
             "ring": given["ring"], "weights": given["weights"], "traced_tramlines": given["tramlines"],
             "today": {"shapes": info["traced"]["layers"]["measured"], "A": info["traced"]["A"], "frame": info["traced"]["frame"],
                       "seconds": round(spent["vectorise"], 1)},
             "seconds": round(time.time() - t0, 1)}
    from benchmark import score
    tmp = out / f"{key}.tmp.npz"
    np.savez_compressed(tmp, p_flat=m["p_flat"], unknown=m["unknown"], photo=np.frombuffer(jpg, np.uint8),
                        corrected=np.frombuffer(given["image"], np.uint8), damage=np.packbits(sc["damage_mask"].astype(bool)),
                        about=np.array(json.dumps(score.plain(about))))
    tmp.rename(out / f"{key}.npz")
    return key


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare-one")
    p.add_argument("key", nargs="+")
    a = ap.parse_args()
    for k in a.key:
        name, cond, seed = k.rsplit(".", 2)
        t = time.time()
        print(prepare_one(name, cond, int(seed)), round(time.time() - t, 1), flush=True)


if __name__ == "__main__":
    main()
