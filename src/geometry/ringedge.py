"""Find the outer ring's edge in a photo, starting from rough marks.

The correction and the scale both lean on the outer ring's marks (rectify.py, camera.py). Marks found by the
first automatic pass can be scattered over the ring, the design inside it and the crop outside it. This looks
for the edge itself, in the photo as taken:

1. An ellipse through the rough marks gives a strip to search, LO to HI of its radius.
2. In each of SECTORS directions, every place in the strip is scored by how much the colour changes across it,
   against how much it changes at random there. No colour or brightness is assumed for flattened crop, and it
   may differ round the ring, as the light does.
3. Smooth closed curves (an ellipse's freedom: size, place, stretch) are tried through the strongest places.
   Of those that show an edge along at least SUPPORT of the way round, the outermost is the ring's outer edge.
4. The edge is then measured near that curve, direction by direction.

What is returned is where the edge was seen, not points of the fitted curve, so a ring that is not round stays
not round; where no edge shows, no point is given. The curve only says where to look (within NEAR_PX of it).

Needs the tracing environment (numpy, OpenCV).
"""
import math

import cv2
import numpy as np

VERSION = 1             # raised whenever the same photo and marks could give a different edge (evidence.py keeps it)
LO, HI = 0.75, 1.30     # the strip searched, as shares of the rough ellipse's radius
SECTORS = 72            # directions scored
TRIES = 30000           # curves tried
SEEN = 2.0              # an edge shows in a direction where its colour change is this many times the random one
CLEAR = 12.0            # past this many times, more change counts for no more
SUPPORT = 0.6           # a curve is a ring's edge when an edge shows along at least this share of it
RIVAL = 0.6             # ... and its colour change adds up to at least this share of the strongest curve's
FOLLOW = 16             # curves followed in full before one is chosen
OUT_PX = 14.0           # a ring's outer edge is looked for this far outside an edge already found (thin rings)
NEAR_PX = 3.0           # the edge is measured within this distance of the curve
OUTLINE = 72            # points of the smooth closed curve returned beside them
POINTS = 60             # points returned, at most, evenly spread
STEP = 0.5              # px between samples across the ring
HALVES = (2.5, 5.0)     # the colour change compares the means of this many px on each side: the first for rings
                        # a few px wide, the second for ragged edges; both are tried


def ellipse(pts):
    """(centre, A): the ellipse centre + A @ (cos, sin) through the points, trimmed of its worst fifth."""
    p = np.asarray(pts, np.float32)
    for _ in range(2):
        (cx, cy), (d1, d2), ang = cv2.fitEllipseDirect(p) if len(p) >= 6 else cv2.fitEllipse(p)
        a = math.radians(ang)
        Q = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        A = Q @ np.diag([d1 / 2, d2 / 2]) @ Q.T
        if len(p) < 15:
            break
        off = np.abs(np.linalg.norm(np.linalg.solve(A, (p - [cx, cy]).T), axis=0) - 1)
        p = p[off <= np.quantile(off, 0.8)]
    return np.array([cx, cy]), A


def _basis(th):
    """The five ways an ellipse can differ a little from another: size, place (2), stretch (2)."""
    return np.stack([np.ones_like(th), np.cos(th), np.sin(th), np.cos(2 * th), np.sin(2 * th)], -1)


def _sample(img, P):
    out = cv2.remap(img, P[..., 0].astype(np.float32), P[..., 1].astype(np.float32), cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_CONSTANT, borderValue=(np.nan,) * 3)
    return out


def _change(strip, half):
    """Mean colour just inside minus just outside, along the last-but-one axis (n, m, 3). Entry i compares the
    samples before i with those from i on, so its edge is half a STEP before sample i."""
    k = max(1, int(round(half / STEP)))
    c = np.cumsum(np.concatenate([np.zeros_like(strip[:, :1]), strip], 1), 1, dtype=np.float64)
    out = np.full(strip.shape, np.nan)
    i = np.arange(k, strip.shape[1] - k)
    out[:, i] = (c[:, i] - c[:, i - k] - (c[:, i + k] - c[:, i])) / k
    return out


def _white(d):
    """The change (three numbers) in units of its own random size: the colour channels decorrelated, their spread from the
    middle half of the values (so that real edges do not set it)."""
    v = d[np.isfinite(d).all(-1)]
    size = np.linalg.norm(v / np.maximum(np.median(np.abs(v), 0), 1e-6), axis=1)
    v = v[size <= np.quantile(size, 0.6)]
    C = v.T @ v / len(v) * 2.2 + 1e-3 * np.eye(3)       # 2.2: the quiet part's variance to the whole's
    L = np.linalg.cholesky(np.linalg.inv(C))
    return d @ L / math.sqrt(3)


def _z(d):
    return np.linalg.norm(_white(d), axis=-1)


def _curves(z, th, R, rng):
    """Closed curves through the strip's strongest places: [(share seen, score, p)], best score first. The
    offsets are in shares of the radius, p their five numbers (_basis)."""
    n, m = z.shape
    t = LO + np.arange(m) * STEP / R - 1
    zz = np.nan_to_num(z, nan=0.0)
    wide = cv2.dilate(zz.astype(np.float32), np.ones((1, 5), np.uint8))          # within 1 px
    peak = (zz >= wide) & (zz > 1.5)
    rows = [np.flatnonzero(r) for r in peak]
    ok = [i for i in range(n) if len(rows[i])]
    if len(ok) < n * SUPPORT:
        return []
    fifths = [[i for i in ok if i * 5 // n == f] for f in range(5)]
    if not all(fifths):
        return []
    I, T = np.empty((TRIES, 5), int), np.empty((TRIES, 5))
    for f in range(5):
        i = rng.choice(fifths[f], TRIES)
        for s in set(i.tolist()):
            w = np.minimum(zz[s, rows[s]], CLEAR)
            sel = i == s
            T[sel, f] = t[rng.choice(rows[s], int(sel.sum()), p=w / w.sum())]
        I[:, f] = i
    B = _basis(th)
    M = B[I]
    good = np.abs(np.linalg.det(M)) > 0.05
    P = np.linalg.solve(M[good], T[good][..., None])[..., 0]
    P = P[(np.hypot(P[:, 1], P[:, 2]) < 0.2) & (np.hypot(P[:, 3], P[:, 4]) < 0.12)]

    def score(P):
        j = np.round((P @ B.T - t[0]) / (t[1] - t[0])).astype(int)
        inside = (j >= 0) & (j < m)
        v = np.where(inside, wide[np.arange(n), np.clip(j, 0, m - 1)], 0.0)
        return v
    v = score(P)
    s = np.minimum(v, CLEAR).mean(1)
    out = []
    for k in np.argsort(-s):
        p = P[k]
        if any(np.abs(B @ (p - q)).mean() * R < 2.0 for _, _, q in out):
            continue
        for _ in range(4):                                  # settle on the places near it
            j = np.round((B @ p - t[0]) / (t[1] - t[0])).astype(int)
            w, y = np.zeros(n), np.zeros(n)
            for i in range(n):
                a, b = max(0, j[i] - 6), min(m, j[i] + 7)
                if b - a > 3:
                    q = a + int(np.argmax(zz[i, a:b]))
                    w[i], y[i] = min(zz[i, q], CLEAR) * (zz[i, q] > 1.5), t[q]
            if (w > 0).sum() < 10:
                break
            W = B * w[:, None]
            p = np.linalg.lstsq(W, y * w, rcond=None)[0]
        v = score(p[None])[0]
        if any(np.abs(B @ (p - q)).mean() * R < 2.0 for _, _, q in out):
            continue
        out.append((float((v > SEEN).mean()), float(np.minimum(v, CLEAR).mean()), p))
        if len(out) >= 40:
            break
    return out


def find(img, marks, seed=0):
    """The outer ring's edge from rough marks (photo px): looked for at each of HALVES, and the one that sees
    more of the ring kept. A dict:
      ok       whether it was found, and why not
      points   where the edge was seen, photo px, at most POINTS evenly spread
      seen     share of the way round where it was seen
      moved_px how far the marks are from it (median, largest)
      off_px   rms of the points off the smooth curve they were looked for along
      half_px  the width it was found with
      size_apart_pct  how much larger or smaller the ring comes out at the other width (None if not found
               there): an edge with a shadow beside it can be placed in more than one way
    The same every time from the same photo and marks."""
    img = img.astype(np.float32)
    if img.ndim == 2:
        img = np.repeat(img[..., None], 3, 2)
    got = [_find(img, marks, half, seed) for half in HALVES]
    ok = [g for g in got if g["ok"]]
    if not ok:
        return got[-1]
    best = max(ok, key=lambda g: g["seen"])                  # the narrower where they tie
    size = [g.pop("size") for g in ok]
    best["size_apart_pct"] = round(100 * abs(size[0] / size[1] - 1), 2) if len(ok) == 2 else None
    return best


def _find(img, marks, half, seed):
    c, A = ellipse(marks)
    R = math.sqrt(abs(np.linalg.det(A)))
    if R < 20:
        return {"ok": False, "why": "the marks span too few pixels"}
    sub = 9                                                  # directions averaged per sector
    th = np.arange(SECTORS * sub) / (SECTORS * sub) * 2 * math.pi
    u = np.stack([np.cos(th), np.sin(th)], -1) @ A.T
    ts = np.arange(LO, HI, STEP / R)
    strip = _sample(img, c + ts[None, :, None] * u[:, None, :])
    d = _change(strip, half).reshape(SECTORS, sub, len(ts), 3).mean(1)
    mid = th.reshape(SECTORS, sub).mean(1)
    z = _z(d)
    cand = _curves(z, mid, R, np.random.default_rng(seed))
    ring = [q for q in cand if q[0] >= SUPPORT]
    if not ring:
        best = max((q[0] for q in cand), default=0.0)
        return {"ok": False, "why": f"no edge shows round enough of the ring ({best:.0%} at best)"}
    tried = []
    for _, _, p in ring[:FOLLOW]:
        got = None
        for _ in range(2):
            got = _measure(img, c, A, R, p, th, half)
            if got is None:
                break
            p = got["p"]
        if got and got["seen"] >= SUPPORT:
            tried.append(got)
    if not tried:
        return {"ok": False, "why": "no edge could be followed round enough of the ring"}
    top = max(g["clear"] for g in tried)
    got = max((g for g in tried if g["clear"] >= RIVAL * top), key=lambda g: g["p"][0])
    for step in range(3):
        got = _measure(img, c, A, R, got["p"], th, half, outer=step == 0)
        if got is None:
            return {"ok": False, "why": "the edge could not be followed"}
    P = got["P"]
    share = got["seen"]
    if share < SUPPORT:
        return {"ok": False, "why": f"the edge could be followed only {share:.0%} of the way round"}
    m = np.asarray(marks, float)
    dist = np.sqrt(((m[:, None] - got["curve"][None]) ** 2).sum(-1)).min(1)
    ring = got["curve"][::max(1, len(got["curve"]) // OUTLINE)]
    return {"ok": True, "why": None, "outline": [[round(float(x), 1), round(float(y), 1)] for x, y in ring],
            "points": [[round(float(x), 2), round(float(y), 2)] for x, y in P],
            "seen": round(share, 3), "moved_px": [round(float(np.median(dist)), 2), round(float(dist.max()), 2)],
            "off_px": round(got["off"], 2), "half_px": half, "size": math.sqrt(abs(np.linalg.det(ellipse(P)[1])))}


def _outermost(w, o, B, seed=0):
    """Offsets (px, per direction) from a curve to the outermost edge running all the way round beside it. A
    thin ring's two edges are a few px apart and a curve can weave between them; they change colour opposite
    ways, so an edge counts only as far as its change keeps one direction from each part to the next."""
    n, parts = len(w), 24
    use = np.arange(0, n, 3)
    w, B = w[use], B[use]
    part = use * parts // n
    count = np.bincount(part, minlength=parts)[:, None]
    rng = np.random.default_rng(seed)

    def score(Q):
        out = np.empty(len(Q))
        for k in range(0, len(Q), 500):
            x = Q[k:k + 500] @ B.T
            j = np.clip(np.round((x - o[0]) / STEP).astype(int), 0, len(o) - 1)
            v = w[np.arange(len(use)), j]
            m = np.stack([np.add.reduceat(v[..., ch], np.searchsorted(part, np.arange(parts)), axis=1)
                          for ch in range(3)], -1) / count
            size = np.linalg.norm(m, axis=-1)
            unit = m / np.maximum(size[..., None], 1e-9)
            same = np.clip((unit * np.roll(unit, 1, 1)).sum(-1), 0, 1)
            out[k:k + 500] = (np.minimum(size, CLEAR) * same * np.roll(same, -1, 1)).mean(1)
        return out
    Q = rng.normal(0, 1, (5000, 5)) * [4.0, 3.0, 3.0, 1.5, 1.5]
    Q[0] = 0
    s = score(Q)
    found = []
    for k in np.argsort(-s):
        q, v = Q[k], s[k]
        if any(np.abs(B @ (q - f[1])).mean() < 1.5 for f in found):
            continue
        for sd in (1.0, 0.5, 0.25):
            T = q + rng.normal(0, sd, (80, 5))
            t = score(T)
            if t.max() > v:
                q, v = T[t.argmax()], t.max()
        found.append((v, q))
        if len(found) >= 24:
            break
    top = max(f[0] for f in found)
    q = max((f for f in found if f[0] >= RIVAL * top and -OUT_PX < f[1][0] < OUT_PX), key=lambda f: f[1][0])[1]
    full = _basis(np.arange(n) / n * 2 * math.pi) @ q
    return full


def _measure(img, c, A, R, p, th, half, outer=False):
    """The edge near the curve p, in each direction th: sub-pixel, and only where the colour changes the same
    way as in that part of the ring (a thin ring's two edges change opposite ways). outer: move first to the
    outermost edge running alongside, within OUT_PX. Returns the smooth curve refitted, and the points."""
    n = len(th)
    B = _basis(th)
    t = 1 + B @ p
    X = c + t[:, None] * (np.stack([np.cos(th), np.sin(th)], -1) @ A.T)
    tan = np.roll(X, -1, 0) - np.roll(X, 1, 0)
    N = np.stack([tan[:, 1], -tan[:, 0]], -1)
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    N *= np.sign(((X - c) * N).sum(1))[:, None]
    ext = OUT_PX + 2 * half + 4
    o = np.arange(-ext, ext + STEP / 2, STEP)
    d = _change(_sample(img, X[:, None] + o[None, :, None] * N[:, None]), half)

    def along(v, deg):                                       # averaged this far along the ring, closed up
        k = max(3, int(round(n * deg / 360)) | 1)
        q = np.nan_to_num(np.concatenate([v[-k:], v, v[:k]], 0))
        return np.stack([cv2.blur(q[..., ch], (1, k))[k:-k] for ch in range(v.shape[-1])], -1)
    s = along(d, 4)
    s[~np.isfinite(d).all(-1)] = np.nan
    w3 = np.nan_to_num(_white(s))
    at = int(np.argmin(np.abs(o)))
    shift = np.zeros(n)
    if outer:
        shift = _outermost(w3, o, B)
        rows = np.arange(n)[:, None]
        J = np.clip(np.round((o[None] + shift[:, None] - o[0]) / STEP).astype(int), 0, len(o) - 1)
        w3 = w3[rows, J]                                     # the strip again, straightened along that edge
    way = along(w3, 40)[np.arange(n), at]                    # which way the colour changes in this part
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    z = (w3 * way[:, None]).sum(-1)
    near = np.abs(o) <= NEAR_PX
    zn = np.where(near, z, 0.0)
    j = zn.argmax(1)
    peak = zn[np.arange(n), j]
    inner = (j > np.flatnonzero(near)[0]) & (j < np.flatnonzero(near)[-1])
    ok = (peak > SEEN) & inner
    if ok.sum() < 0.3 * n:
        return None
    a, b, e = zn[np.arange(n), j - 1], peak, zn[np.arange(n), np.minimum(j + 1, len(o) - 1)]
    den = a - 2 * b + e
    off = shift + o[j] - STEP / 2 + np.where(np.abs(den) > 1e-9, 0.5 * (a - e) / np.where(np.abs(den) > 1e-9, den, 1), 0) * STEP
    w = ok.astype(float)
    for _ in range(5):                                      # the smooth curve, stray places weighted down
        q = np.linalg.lstsq(B * w[:, None], off * w, rcond=None)[0]
        r = off - B @ q
        sd = max(0.3, 1.4826 * float(np.median(np.abs(r[ok]))))
        w = ok / np.sqrt(1 + (r / (2 * sd)) ** 2)
    use = ok & (np.abs(r) < max(2.0, 4 * sd))
    X2 = X + (B @ q)[:, None] * N
    pts, resid = [], []
    for bin_ in np.array_split(np.arange(n), POINTS):
        g = bin_[use[bin_]]
        if len(g) >= len(bin_) / 2:
            m_, v = int(bin_[len(bin_) // 2]), float(np.median(off[g] - (B @ q)[g]))
            pts.append(X2[m_] + v * N[m_])
            resid.append(v)
    if len(pts) < 5:
        return None
    # the refitted curve as p again: offsets along the normal to shares of the radius along the ray
    ray = np.linalg.solve(A, (X2 - c).T).T
    phi, rad = np.arctan2(ray[:, 1], ray[:, 0]), np.linalg.norm(ray, axis=1) - 1
    return {"p": np.linalg.lstsq(_basis(phi), rad, rcond=None)[0], "P": np.array(pts), "curve": X2,
            "seen": len(pts) / POINTS, "clear": float((np.minimum(peak, CLEAR) * use).mean()), "off": float(np.sqrt(np.mean(np.square(resid))))}
