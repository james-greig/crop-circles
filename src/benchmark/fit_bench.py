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

from benchmark import designs, render, score, twins  # noqa: E402
from benchmark import run as bench  # noqa: E402
from geometry import boundaries, cropmap, propose, trace  # noqa: E402
from geometry import vectorise as vz  # noqa: E402
import photo_fetch  # noqa: E402

KEPT = bench.BENCH_ROOT / "fit"
SEALED = range(101, 109)


def open_seed(seed):
    if seed in SEALED:
        raise SystemExit(f"seed {seed} is kept for the final score (docs/phase-3-plan.md, 2.7)")


# ---------------------------------------------------------------- photos, maps and today's traces, made once

def prepare_one(name, cond, seed, out=None):
    """One synthetic photo taken through the whole of today's pipeline, and kept: the photo, its correction, its measured
    edges (boundaries.py), its proposals (propose.py), today's trace (measured layer) and what is needed of the truth."""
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
    kept = {"photo": np.frombuffer(jpg, np.uint8), "corrected": np.frombuffer(given.pop("image"), np.uint8),
            "damage": np.packbits(sc["damage_mask"].astype(bool))}
    cam = shot["camera"]
    about = {"case": name, "condition": cond, "seed": seed, "H": info["traced"]["H"], "lens": info["traced"]["lens"],
             "frame": {k: float(given["frame"][k]) for k in ("cx", "cy", "s", "work")},
             "camera": {"H": np.asarray(cam["H"]).tolist(), "k": float(cam["k"]), "centre": np.asarray(cam["centre"]).tolist(),
                        "diag": float(cam["diag"]), "size": [int(v) for v in cam["size"]]},
             "gppm": sc["gppm"], "half": sc["half"], "tramlines": [[p.tolist(), u.tolist()] for p, u in sc["tramlines"]],
             "today": {"shapes": info["traced"]["layers"]["measured"], "A": info["traced"]["A"], "frame": info["traced"]["frame"]},
             "ring": given["ring"], "weights": given["weights"], "traced_tramlines": given["tramlines"],
             "map_inputs": {k: v for k, v in m["inputs"].items() if k != "frame"},
             "seconds": {**{k: round(v, 1) for k, v in spent.items()}, "all": round(time.time() - t0, 1)}}
    about = score.plain(about)
    _keep(out / f"{key}.npz", kept, about, m)
    return key


def _keep(path, kept, about, m):
    """Measure the edges and make the proposals from map m, and write the photo's file."""
    bgr, image = (cv2.imdecode(kept[k], cv2.IMREAD_COLOR) for k in ("photo", "corrected"))
    t = [time.time()]
    edges, found = boundaries.measure(bgr, m, about["H"], about["lens"])
    found.pop("look", None)
    t.append(time.time())
    doc = propose.propose(propose.look(image, about["frame"], about["weights"], about["ring"], about["traced_tramlines"]))
    t.append(time.time())
    about = dict(about, map_sha256=cropmap.digest(m), map_version=cropmap.VERSION, edges_found=found,
                 seconds=dict(about["seconds"], edges=round(t[1] - t[0], 2), propose=round(t[2] - t[1], 1)))
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, edges=np.array(json.dumps(score.plain(edges))), proposals=np.array(json.dumps(score.plain(doc))),
                        about=np.array(json.dumps(score.plain(about))), **kept)
    tmp.rename(path)


def remake(path, out=None):
    """A prepared photo's map, edges and proposals made again with the code as it is now. The photo, its correction and
    today's trace are kept: use this when cropmap.py, boundaries.py or propose.py has changed and nothing else has."""
    path = Path(path)
    cv2.setNumThreads(1)
    z = np.load(path, allow_pickle=False)
    kept, about = {k: z[k] for k in ("photo", "corrected", "damage")}, json.loads(str(z["about"]))
    image = cv2.imdecode(kept["corrected"], cv2.IMREAD_COLOR)
    sm = cropmap.seen(about["H"], about["lens"], about["camera"]["size"], (image.shape[1], image.shape[0]))
    m = cropmap.crop_map(image, seen_mask=sm, f=about["frame"], **about["map_inputs"])
    _keep(Path(out or path.parent) / path.name, kept, about, m)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare-one")
    p.add_argument("key", nargs="+")
    r = sub.add_parser("remake")
    r.add_argument("file", nargs="+")
    r.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "remake":
        for f in a.file:
            remake(f, a.out)
        return
    for k in a.key:
        name, cond, seed = k.rsplit(".", 2)
        t = time.time()
        print(prepare_one(name, cond, int(seed)), round(time.time() - t, 1), flush=True)


if __name__ == "__main__":
    main()
