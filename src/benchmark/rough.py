#!/usr/bin/env python3
"""How rough the crop of a photo is, in numbers that can be told of a real photo and of a synthetic one alike, and synthetic photos made to those numbers
(docs/notes/rough-photos-2026-12.md).

The benchmark's own photos have crops that differ strongly in brightness and hardly any texture, so their edges can be placed far more surely than a real photo's.
Here each crop has the colour and the texture, band by band, measured in one saved real photo. The table holds numbers only, no photo.

    rough.py real FID --out DIR             measure a saved formation's photo
    rough.py kept FILE.npz --out DIR        measure a prepared synthetic photo (fit_bench.prepare_one)
    rough.py table DIR                      put DIR's real photos into data/benchmark/rough-crop.json
"""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingest"))

TABLE = Path(__file__).resolve().parents[2] / "data" / "benchmark" / "rough-crop.json"
BANDS = (0.0, 0.7, 1.4, 2.8, 5.6, 11.2, 22.4)      # px: the texture between one smoothing (Gaussian sd) and the next
KEEP_OFF_PX = 3.0                                   # crop this near an edge, a wheel track or the unknown is left out
RIM_X = tuple(k / 2 for k in range(-14, 15))        # px across an edge
RIM_WAYS, RIM_LEAST = 8, 40                         # ways an edge can face, and points needed for one
RAGGED_M = 2.0                                      # an edge's scatter is about its own course over this length


def _blur(a, s):
    import cv2
    return cv2.GaussianBlur(a, (0, 0), s) if s > 0 else a


def bands(img, mask):
    """[3 x 3 covariance of the BGR texture in each band, or None where too little crop is wide enough] over mask."""
    M = mask.astype(np.float32)
    smooth = []
    for s in BANDS:
        w = _blur(M, s)
        smooth.append((_blur(img * M[..., None], s) / np.maximum(w, 1e-3)[..., None], w))
    out = []
    for (a, _), (b, w) in zip(smooth, smooth[1:]):
        on = mask & (w > 0.8)
        out.append(None if on.sum() < 500 else np.cov((a - b)[on].T).tolist())
    return out


# ---------------------------------------------------------------- photos made to those numbers

NOT_USED = {"CC-2022-GB-0007": "its correction puts part of the crop at 1.4 photo px a metre: its edges say little"}
RAGGED_PX = 1.8                                     # how far an edge strays by itself, sd, besides what the texture does to its reading
RAGGED_ALONG_PX = 3.0                               # ... and over what length (Gaussian sd)
EDGE_MORE, EDGE_PX = 0.5, 5.0                       # the texture is this much stronger at an edge, falling off over this length (Gaussian sd): crop is untidiest there
RIM_FALSE = 4.0                                     # brightness: shade as faint as this is not laid: plain edges in rough crop measure about as much, from how they are placed
_LEAK = {}


def crop(seed):
    """The measured crop used for a seed: each real photo of the table in turn."""
    t = {k: v for k, v in json.loads(TABLE.read_text()).items() if k not in NOT_USED}
    k = sorted(t)[seed % len(t)]
    return dict(t[k], id=k)


def _band(rng, shape, k):
    """Unit noise between two smoothings, in three independent layers."""
    pad = int(4 * BANDS[k + 1]) + 1
    a = rng.normal(0, 1, (shape[0] + 2 * pad, shape[1] + 2 * pad, 3)).astype(np.float32)
    d = (_blur(a, BANDS[k]) - _blur(a, BANDS[k + 1]))[pad:-pad, pad:-pad]
    return d / d.std()


def _leak():
    """How much of one made band is found in each measured one: neighbouring bands overlap."""
    if not _LEAK:
        rng, n = np.random.default_rng(0), len(BANDS) - 1
        L = np.zeros((n, n))
        for j in range(n):
            got = bands(_band(rng, (600, 600), j), np.ones((600, 600), bool))
            L[:, j] = [np.trace(np.array(c)) / 3 for c in got]
        _LEAK["L"] = L
    return _LEAK["L"]


def texture(rng, shape, measured):
    """BGR texture that measures as these bands do. A band that could not be measured is taken as strong as the last that could."""
    from scipy.optimize import nnls
    w = np.array((0.114, 0.587, 0.299))
    C = []
    for c in measured:
        C.append(np.array(c) if c is not None else C[-1])
    v = np.array([w @ c @ w for c in C])
    make, _ = nnls(_leak() / v[:, None], np.ones(len(v)))
    out = np.zeros((*shape, 3), np.float32)
    for k, (c, a) in enumerate(zip(C, make)):
        noise = _band(rng, shape, k)                                       # drawn whether used or not, so that one band's strength changes no other's
        val, vec = np.linalg.eigh(c / v[k])
        out += (noise @ (vec * np.sqrt(np.maximum(val, 0) * a)).T).astype(np.float32)
    return out


def shade(flat, rows):
    """The measured light and shade along edges (rim), laid along the edges of flat (bool, photo px). A way that could not be measured is taken between its neighbours."""
    import cv2
    ways = [k for k, r in enumerate(rows) if r is not None]
    if not ways or flat.all() or not flat.any():
        return np.zeros(flat.shape, np.float32)
    R = np.array([rows[k] for k in ways])
    R = np.sign(R) * np.maximum(np.abs(R) - RIM_FALSE, 0)
    all_ways = np.arange(RIM_WAYS + 1)
    R = np.stack([np.interp(all_ways, ways, c, period=RIM_WAYS) for c in R.T], 1)
    X = np.array(RIM_X)
    R = np.pad(R * np.clip((np.abs(X[0]) + 0.5 - np.abs(X)) / 2, 0, 1), ((0, 0), (1, 1)))        # to nothing at the ends
    far = lambda a: cv2.distanceTransform(a.astype(np.uint8), cv2.DIST_L2, 5)  # noqa: E731
    d = np.where(flat, far(flat) - 0.5, 0.5 - far(~flat)).astype(np.float32)
    s = _blur(d, 1.5)
    w = np.mod(np.arctan2(cv2.Sobel(s, cv2.CV_32F, 0, 1), cv2.Sobel(s, cv2.CV_32F, 1, 0)) / (2 * math.pi / RIM_WAYS), RIM_WAYS)
    x = np.clip((d - X[0]) / (X[1] - X[0]) + 1, 0, R.shape[1] - 1)
    return cv2.remap(R.astype(np.float32), x.astype(np.float32), w.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def untidy(flat):
    """How much stronger the texture is at each pixel, for lying near an edge of flat (bool)."""
    import cv2
    if not EDGE_MORE or flat.all() or not flat.any():
        return np.ones(flat.shape, np.float32)
    d = np.maximum(*(cv2.distanceTransform(a.astype(np.uint8), cv2.DIST_L2, 5) for a in (flat, ~flat)))
    return 1 + EDGE_MORE * np.exp(-(d / EDGE_PX) ** 2 / 2)


def shoot(ground, flat, to_ground, size, ppm_out, cond, rng, gppm, half):
    """render._shoot for rough crop: the plain ground, seen as blurred as the real photo, and each crop's own texture on it."""
    import cv2
    row = cond["crop"]
    u, v = np.meshgrid(np.arange(size[0], dtype=np.float64), np.arange(size[1], dtype=np.float64))
    stray = [_blur(rng.normal(0, 1, u.shape).astype(np.float32), RAGGED_ALONG_PX) for _ in range(2)]
    X, Y = to_ground(*(a + s / s.std() * RAGGED_PX for a, s in zip((u, v), stray)))
    mx, my = ((X + half) * gppm - 0.5).astype(np.float32), ((half - Y) * gppm - 0.5).astype(np.float32)
    fine = 0.5 * gppm / ppm_out                                             # against stair-steps; the rest of the blur comes in the photo
    look = lambda a, edge: cv2.remap(_blur(a.astype(np.float32), fine), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=edge)  # noqa: E731
    more = math.sqrt(max((row["blur_px"] or 1.0) ** 2 - 0.5 ** 2 - 0.5 ** 2, 0.0))             # boundaries.SMOOTH_PX is in the measured blur
    lying = look(flat, 0.0) > 0.5
    lit = shade(lying, row["rim"])
    img, share = _blur(look(ground, tuple(row["stand"]["bgr"])), more), _blur(look(flat, 0.0), more)[..., None]
    img = img + _blur(lit, 0.5)[..., None]
    img = img + (texture(rng, u.shape, row["stand"]["bands"]) * (1 - share) + texture(rng, u.shape, row["flat"]["bands"]) * share) * untidy(lying)[..., None]
    ok, buf = cv2.imencode(".jpg", np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, cond["jpeg"]])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


# ---------------------------------------------------------------- measuring

def rim(bgr, m, H, lens, edges, blur):
    """The light and shade along edges, by the way the edge faces in the photo: [RIM_WAYS rows of RIM_X: the mean brightness there less that of a plain step between
    the two crops as they are further off, or None where too few points of such an edge have broad crop on both sides]. Way 0: flattened crop to the right of
    standing crop, then turning with y down. x runs from standing to flattened crop, from where the photo puts the edge."""
    from scipy.special import ndtr

    from geometry import boundaries
    Y, X = boundaries.brightness(bgr), np.array(RIM_X)
    lo = m["p_flat"].astype(np.float64)
    got = [[] for _ in range(RIM_WAYS)]
    for e in edges:
        M = np.array(e["map_px"], float)
        if len(M) < 5:
            continue
        T = np.roll(M, -1, 0) - np.roll(M, 1, 0) if e["closed"] else np.gradient(M, axis=0)
        T = T / np.maximum(np.hypot(*T.T), 1e-9)[:, None]
        N = (1 if e["flattened_on"] == "left" else -1) * np.stack([T[:, 1], -T[:, 0]], 1)
        i = np.array([k for k, q in enumerate(e["photo_px"]) if q is not None], int)
        if not len(i):
            continue
        at = np.array([e["photo_px"][k] for k in i], float)[:, None] + X[None, :, None] * N[i][:, None]
        lab = boundaries._at(lo, boundaries.to_corrected(H, lens, at))
        broad = (np.nan_to_num(lab[:, X <= -2], nan=1) < 0.5).all(1) & (np.nan_to_num(lab[:, X >= 2], nan=0) > 0.5).all(1)
        way = np.rint(np.arctan2(N[i][:, 1], N[i][:, 0]) / (2 * math.pi / RIM_WAYS)).astype(int) % RIM_WAYS
        for w, row in zip(way[broad], boundaries._at(Y, at)[broad]):
            got[w].append(row)
    out = []
    for rows in got:
        if len(rows) < RIM_LEAST:
            out.append(None)
            continue
        y = np.nanmean(rows, 0)
        S, F = y[X <= -5].mean(), y[X >= 5].mean()
        out.append((y - S - (F - S) * ndtr(X / blur)).tolist())
    return out


def measure(bgr, m, H, lens, frame):
    """The crop's numbers for one photo and its map."""
    import cv2
    from geometry import boundaries, fit
    h, w = bgr.shape[:2]
    v, u = np.mgrid[:h, :w]
    q = boundaries.to_corrected(H, lens, np.stack([u.ravel(), v.ravel()], 1).astype(float))
    p = boundaries._at(m["p_flat"].astype(np.float64), q).reshape(h, w)
    known = np.isfinite(p)
    r = 2 * int(math.ceil(KEEP_OFF_PX)) + 1
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))
    inner = lambda a: cv2.erode((a & known).astype(np.uint8), disc).astype(bool)  # noqa: E731
    flat, stand = inner(np.nan_to_num(p, nan=0) > 0.5), inner(np.nan_to_num(p, nan=1) < 0.5)
    img = bgr.astype(np.float32)
    edges, info = boundaries.measure(bgr, m, H, lens)
    cam = {"H": H, "lens": lens, "frame": frame}
    P = fit.Points(edges, fit.Camera(cam))
    ppm = P.px_per_m(np.arange(len(P.sd)), P.N)
    W = P.step
    mid = lambda x, wt: float(np.sort(x)[np.searchsorted(np.cumsum(wt[np.argsort(x)]), wt.sum() / 2)]) if len(x) else None  # noqa: E731
    # how far the photo's edge strays from its own course: from an even curve (a parabola) through RAGGED_M of it
    stray, err = [], []
    for k in range(len(edges)):
        i = np.nonzero((P.edge == k) & P.photo)[0]
        s = np.cumsum(P.step[P.edge == k])[P.photo[P.edge == k]]
        for a in np.arange(0, s[-1] if len(s) else 0, RAGGED_M):
            j = i[(s >= a) & (s < a + RAGGED_M)]
            if len(j) >= 5:
                x = P.Q[j] - P.Q[j].mean(0)
                along, off = (x @ np.linalg.svd(x, full_matrices=False)[2].T).T
                off = off - np.polyval(np.polyfit(along, off, 2), along)
                stray.append(math.sqrt((off ** 2).sum() / (len(j) - 3)) * float(np.median(ppm[j])))
                err.append(float(np.median(P.sd[j])))
    Y = lambda c: float(np.dot(c, (0.114, 0.587, 0.299)))  # noqa: E731
    F, S = (img[a].mean(0).tolist() if a.sum() > 200 else None for a in (flat, stand))
    return {"flat": {"bgr": F, "px": int(flat.sum()), "bands": bands(img, flat)}, "stand": {"bgr": S, "px": int(stand.sum()), "bands": bands(img, stand)},
            "step": F and S and Y(F) - Y(S), "size": [w, h], "px_per_m": mid(ppm, W), "blur_px": info.get("blur_px"), "placed": float((W * P.photo).sum() / W.sum()),
            "photo_sd_px": mid(P.sd[P.photo], W[P.photo]), "map_sd_px": mid(P.sd[~P.photo], W[~P.photo]), "error_mm": mid(1000 * P.sd / ppm, W),
            "rim": rim(bgr, m, H, lens, edges, info.get("blur_px") or 1.0), "stray_px": float(np.median(stray)) if stray else None, "stray_error_px": float(np.median(err)) if err else None, "edge_m": float(W.sum())}


def real(fid):
    """(photo, map, H, lens, frame, open-field inputs) of a saved formation, on its saved correction."""
    import hashlib

    import cv2
    from geometry import cropmap, rectify
    from ingest import photo_fetch
    rec = rectify.load(fid)
    m, image = cropmap.for_formation(fid)
    with open(photo_fetch.MANIFEST) as f:
        found = [photo_fetch.DIR / q["path"] for q in map(json.loads, f) if q.get("sha256") == rec["photo_sha256"] and q.get("path")]
    found = [q for q in found if q.exists() and hashlib.sha256(q.read_bytes()).hexdigest() == rec["photo_sha256"]]
    if not found:
        raise SystemExit(f"{fid}: its photo is not in the cache")
    bgr = cv2.imread(str(found[0]), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    if [bgr.shape[1], bgr.shape[0]] != list(rec["photo_size"]):
        raise SystemExit(f"{fid}: the photo is {bgr.shape[1]} x {bgr.shape[0]}, its correction was made at {rec['photo_size']}")
    return bgr, m, image, rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("real", "kept", "table"))
    ap.add_argument("what")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "table":
        got = {p.stem: json.loads(p.read_text()) for p in sorted(Path(a.what).glob("CC-*.json"))}
        TABLE.write_text(json.dumps(got, indent=1) + "\n")
        return
    import cv2
    if a.cmd == "real":
        bgr, m, _, rec = real(a.what)
        out = measure(bgr, m, rec["result"]["H"], rec["result"].get("lens"), m["inputs"]["frame"])
        name = a.what
    else:
        from benchmark import fit_bench as fb
        from geometry import cropmap
        k = fb.load(Path(a.what))
        A, name = k["about"], Path(a.what).stem
        z = np.load(a.what, allow_pickle=False)
        bgr, image = (cv2.imdecode(z[x], cv2.IMREAD_COLOR) for x in ("photo", "corrected"))
        sm = cropmap.seen(A["H"], A["lens"], A["camera"]["size"], (image.shape[1], image.shape[0]))
        out = measure(bgr, cropmap.crop_map(image, seen_mask=sm, f=A["frame"], **A["map_inputs"]), A["H"], A["lens"], A["frame"])
    from benchmark import score
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / f"{name}.json").write_text(json.dumps(score.plain(out)))


if __name__ == "__main__":
    main()
