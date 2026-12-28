"""Synthetic photos whose crop is as rough as in real photos (docs/notes/rough-photos-2026-12.md): the condition "rough" of render.py.

The benchmark's other photos have crops that differ strongly in brightness and hardly any texture, so their edges can be placed far more surely than a
real photo's. Here each crop has the colours, the texture (band by band) and the light and shade along edges measured in one saved real photo.

data/benchmark/rough-crop.json holds those measurements: numbers only, no photo. They were made on the local branch geometry/false-lines, by the other
half of this file there (rough.py real, rough.py table). That half needs that branch's geometry/boundaries.py and geometry/fit.py, which are not on
main, so the table can be read here but not made again.
"""

import json
import math
from pathlib import Path

import numpy as np

TABLE = Path(__file__).resolve().parents[2] / "data" / "benchmark" / "rough-crop.json"
BANDS = (0.0, 0.7, 1.4, 2.8, 5.6, 11.2, 22.4)      # px: the texture between one smoothing (Gaussian sd) and the next
RIM_X = tuple(k / 2 for k in range(-14, 15))        # px across an edge, from standing to flattened crop
RIM_WAYS = 8                                        # ways an edge can face in the photo. Way 0: flattened crop to the right, then turning with y down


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
    more = math.sqrt(max((row["blur_px"] or 1.0) ** 2 - 0.5 ** 2 - 0.5 ** 2, 0.0))             # the measured blur has the 0.5 px smoothing of the reading in it
    lying = look(flat, 0.0) > 0.5
    lit = shade(lying, row["rim"])
    img, share = _blur(look(ground, tuple(row["stand"]["bgr"])), more), _blur(look(flat, 0.0), more)[..., None]
    img = img + _blur(lit, 0.5)[..., None]
    img = img + (texture(rng, u.shape, row["stand"]["bands"]) * (1 - share) + texture(rng, u.shape, row["flat"]["bands"]) * share) * untidy(lying)[..., None]
    ok, buf = cv2.imencode(".jpg", np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, cond["jpeg"]])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)
