"""Construction lines and circles: the fewest long lines and circles that the flattened-crop map's edges
lie along.

Formations are laid out with cords and pegs, from long straight lines and circles: one triangle's side
carries on as another's across the design, and a ring's edge is one circle. The vectoriser (vectorise.py)
traces each region of the map, then puts every edge on the line or circle found here that it lies
along, so neighbouring shapes share lines and corners sit exactly where lines cross; the lines and
circles, with how far the photo's edge lies from each, are kept for the construction analyses.

Nothing about the design is assumed: no symmetry, no angles, no spacing. Two edges share a line only
when the photo puts both within FIT_TOL_M of it.

1. Edge points: midway between neighbouring flattened and standing pixels, each with the direction
   across the edge (from the smoothed map).
2. Candidates: lines from a vote over the points' directions and offsets; circles from those the
   vectoriser kept and from sampled triples of nearby points with similar directions (arcs).
3. Selection: greedily, the candidate covering the most edge length not yet covered (0.1 m bins), none
   below SUPPORT_M. A circle has three numbers to a line's two, so it must cover CIRCLE_GAIN times as
   much, and only stretches curved enough that no line could follow them count. Then every point goes
   to its nearest chosen line or circle and each is refitted.

Needs numpy, OpenCV and SciPy (the tracing environment, README.md).
"""

import heapq
import math

import cv2
import numpy as np
from scipy.ndimage import maximum_filter
from scipy.spatial import cKDTree

SUPPORT_M = 2.0            # a line or circle must cover at least this much edge
FIT_TOL_M = 0.25           # edge points this close to a line or circle are on it
NORMAL_DEG = 25.0          # ... if the edge runs within this angle of it
CIRCLE_GAIN = 2.0          # a circle must cover this many times what a line would
BIN_M = 0.1                # coverage is counted in bins this long


# ---------------------------------------------------------------- geometry helpers

def fit_line(p):
    m = p.mean(0)
    _, _, vt = np.linalg.svd(p - m, full_matrices=False)
    return m, vt[0]


def fit_circle(p):
    x, y = p[:, 0], p[:, 1]
    A = np.stack([x, y, np.ones_like(x)], 1)
    sol, *_ = np.linalg.lstsq(A, x * x + y * y, rcond=None)
    cx, cy = sol[0] / 2, sol[1] / 2
    return cx, cy, math.sqrt(max(sol[2] + cx * cx + cy * cy, 1e-9))


def dist(e, P):
    """Distance of points P from element e (px)."""
    if e["kind"] == "line":
        m, d = e["m"], e["d"]
        return np.abs((P[:, 0] - m[0]) * d[1] - (P[:, 1] - m[1]) * d[0])
    cx, cy, r = e["c"]
    return np.abs(np.hypot(P[:, 0] - cx, P[:, 1] - cy) - r)


def normal_of(e, P):
    """The element's unit normal at (the foot of) each point."""
    if e["kind"] == "line":
        n = np.array([-e["d"][1], e["d"][0]])
        return np.broadcast_to(n, P.shape)
    cx, cy, _ = e["c"]
    v = P - np.array([cx, cy])
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)


def position(e, P):
    """Where along the element each point lies (px of length)."""
    if e["kind"] == "line":
        return (P - e["m"]) @ e["d"]
    cx, cy, r = e["c"]
    return np.arctan2(P[:, 1] - cy, P[:, 0] - cx) * r


def inliers(e, P, N, tol):
    cos = math.cos(math.radians(NORMAL_DEG))
    return np.nonzero((dist(e, P) < tol) & (np.abs((N * normal_of(e, P)).sum(1)) > cos))[0]


def refit(e, P):
    if e["kind"] == "line":
        m, d = fit_line(P)
        return dict(e, m=m, d=d)
    return dict(e, c=fit_circle(P))


def meet(a, b, near):
    """Where two elements cross, nearest to near; None if they do not."""
    if a["kind"] == "line" and b["kind"] == "line":
        A = np.array([a["d"], -b["d"]]).T
        if abs(np.linalg.det(A)) < math.sin(math.radians(3)):
            return None
        return a["m"] + np.linalg.solve(A, b["m"] - a["m"])[0] * a["d"]
    if a["kind"] == "circle" and b["kind"] == "line":
        a, b = b, a
    if a["kind"] == "line":
        cx, cy, r = b["c"]
        f = a["m"] - np.array([cx, cy])
        B, Cq = 2 * f @ a["d"], f @ f - r * r
        disc = B * B - 4 * Cq
        if disc < 0:
            return None
        pts = [a["m"] + t * a["d"] for t in ((-B - math.sqrt(disc)) / 2, (-B + math.sqrt(disc)) / 2)]
    else:
        (x0, y0, r0), (x1, y1, r1) = a["c"], b["c"]
        dd = math.hypot(x1 - x0, y1 - y0)
        if dd < 1e-6 or dd > r0 + r1 or dd < abs(r0 - r1):
            return None
        al = (r0 * r0 - r1 * r1 + dd * dd) / (2 * dd)
        hh = math.sqrt(max(r0 * r0 - al * al, 0))
        px, py = x0 + al * (x1 - x0) / dd, y0 + al * (y1 - y0) / dd
        pts = [np.array([px + hh * (y1 - y0) / dd, py - hh * (x1 - x0) / dd]),
               np.array([px - hh * (y1 - y0) / dd, py + hh * (x1 - x0) / dd])]
    return min(pts, key=lambda q: math.hypot(*(q - near)))


# ---------------------------------------------------------------- 1-2. edge points and candidates

def edge_points(flat, keep):
    """(P, N): points midway between neighbouring flattened and standing pixels inside keep, and unit
    normals pointing from standing to flattened."""
    g = cv2.GaussianBlur(flat.astype(np.float32), (0, 0), 1.2)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    ys, xs = np.nonzero(flat[:, :-1] != flat[:, 1:])
    P1 = np.stack([xs + 0.5, ys.astype(float)], 1)
    ys, xs = np.nonzero(flat[:-1, :] != flat[1:, :])
    P2 = np.stack([xs.astype(float), ys + 0.5], 1)
    P = np.vstack([P1, P2])
    xi = np.clip(np.round(P[:, 0]).astype(int), 0, flat.shape[1] - 1)
    yi = np.clip(np.round(P[:, 1]).astype(int), 0, flat.shape[0] - 1)
    N = np.stack([gx[yi, xi], gy[yi, xi]], 1)
    L = np.linalg.norm(N, axis=1)
    ok = (L > 1e-6) & keep[yi, xi]
    return P[ok], N[ok] / L[ok, None]


def line_candidates(P, N, C, ppm, max_n=1500):
    """Lines from a vote over each point's direction (0.5 degree bins) and offset (0.1 m bins), each peak
    refitted to the points near it."""
    th = np.arctan2(N[:, 1], N[:, 0]) % np.pi
    n = np.stack([np.cos(th), np.sin(th)], 1)
    rho = ((P - C) * n).sum(1)
    rb = BIN_M * ppm
    rmax = float(np.abs(rho).max()) + rb
    nt, nr = 360, int(2 * rmax / rb) + 1
    H, _, _ = np.histogram2d(th, rho, bins=[nt, nr], range=[[0, np.pi], [-rmax, rmax]])
    H = 9 * cv2.blur(np.vstack([H[-2:, ::-1], H, H[:2, ::-1]]).astype(np.float32), (3, 3))[2:-2]
    peak = (H == maximum_filter(H, size=(7, 5))) & (H >= 0.5 * SUPPORT_M * ppm)
    ti, ri = np.nonzero(peak)
    order = np.argsort(-H[ti, ri])[:max_n]
    out = []
    tol = FIT_TOL_M * ppm
    for t, r in zip(ti[order], ri[order]):
        a = (t + 0.5) * np.pi / nt
        nn = np.array([math.cos(a), math.sin(a)])
        e = {"kind": "line", "m": np.asarray(C, float) + (-rmax + (r + 0.5) * rb) * nn, "d": np.array([-nn[1], nn[0]])}
        for _ in range(2):
            idx = inliers(e, P, N, tol * 1.5)
            if len(idx) < 0.5 * SUPPORT_M * ppm:
                break
            e = refit(e, P[idx])
        else:
            out.append(e)
    return out


def circle_candidates(P, N, ppm, rmax, seed=0, samples=6000, keep_n=300):
    """Circles through sampled triples of nearby edge points whose directions agree (one curved edge),
    clustered, the most common refitted to all points near them."""
    rng = np.random.default_rng(seed)
    tree = cKDTree(P)
    tol = FIT_TOL_M * ppm
    votes = {}
    for _ in range(samples):
        i = int(rng.integers(len(P)))
        nb = np.asarray(tree.query_ball_point(P[i], 4.0 * ppm), int)
        if len(nb) < 10:
            continue
        dd = np.hypot(*(P[nb] - P[i]).T)
        nb = nb[(dd > 1.0 * ppm) & ((N[nb] @ N[i]) > math.cos(math.radians(60)))]
        if len(nb) < 2:
            continue
        j, k = rng.choice(nb, 2, replace=False)
        if math.hypot(*(P[j] - P[k])) < 1.0 * ppm:
            continue
        tri = P[[i, j, k]]
        a = tri[1] - tri[0]
        b = tri[2] - tri[0]
        if abs(a[0] * b[1] - a[1] * b[0]) < 1e-6 * ppm * ppm:
            continue
        cx, cy, r = fit_circle(tri)
        if not (1.0 * ppm < r < rmax):
            continue
        key = (round(cx / (0.3 * ppm)), round(cy / (0.3 * ppm)), round(r / (0.3 * ppm)))
        v = votes.setdefault(key, [0, cx, cy, r])
        v[0] += 1
    out = []
    for _, cx, cy, r in sorted(votes.values(), key=lambda v: -v[0])[:keep_n]:
        e = {"kind": "circle", "c": (cx, cy, r)}
        for _ in range(2):
            idx = inliers(e, P, N, tol * 1.5)
            if len(idx) < 0.5 * SUPPORT_M * ppm:
                break
            e = refit(e, P[idx])
            if not (1.0 * ppm < e["c"][2] < rmax):
                break
        else:
            out.append(e)
    return out


# ---------------------------------------------------------------- 3. selection

def curved_length(bins, r, tol, bin_px):
    """The length (m) of a circle's covered bins that lie in runs too curved for one line to follow:
    a run of length L bulges about L^2 / 8r from its chord, more than tol once L > sqrt(8 r tol).
    Straight edges that a large circle happens to graze count nothing."""
    if len(bins) == 0:
        return 0.0
    b = np.sort(bins)
    breaks = np.nonzero(np.diff(b) > 3)[0]
    need = math.sqrt(8 * r * tol) / bin_px              # bins: a bulge of more than tol
    total = 0
    for s0, e0 in zip(np.r_[0, breaks + 1], np.r_[breaks, len(b) - 1]):
        if b[e0] - b[s0] + 1 >= need:
            total += e0 - s0 + 1
    return total * BIN_M


def select(cands, P, N, ppm):
    """Greedy cover of the edge points; then points to their nearest chosen element and refits."""
    tol = FIT_TOL_M * ppm
    bin_px = BIN_M * ppm
    for e in cands:
        e["idx"] = inliers(e, P, N, tol)
        e["bins"] = np.floor(position(e, P[e["idx"]]) / bin_px).astype(np.int64)
    covered = np.zeros(len(P), bool)

    def gain(k):
        e = cands[k]
        b = np.unique(e["bins"][~covered[e["idx"]]])
        if e["kind"] == "circle":
            return curved_length(b, e["c"][2], tol, bin_px) / CIRCLE_GAIN
        return len(b) * BIN_M

    heap = [(-gain(k), k) for k in range(len(cands))]
    heapq.heapify(heap)
    chosen = []
    while heap:
        g, k = heapq.heappop(heap)
        g = -g
        ng = gain(k)
        if ng < g - 1e-9:
            heapq.heappush(heap, (-ng, k))
            continue
        if ng < SUPPORT_M:
            break
        chosen.append(cands[k])
        covered[cands[k]["idx"]] = True
    elems = [{k: v for k, v in e.items() if k not in ("idx", "bins")} for e in chosen]
    cos = math.cos(math.radians(NORMAL_DEG))
    for _ in range(3):
        if not elems:
            break
        D = np.full((len(elems), len(P)), np.inf)
        for k, e in enumerate(elems):
            dk = dist(e, P)
            dk[np.abs((N * normal_of(e, P)).sum(1)) <= cos] = np.inf
            D[k] = dk
        near = D.argmin(0)
        dmin = D.min(0)
        new = []
        for k, e in enumerate(elems):
            pts = P[(near == k) & (dmin < tol)]
            if len(pts) < SUPPORT_M * ppm * 0.5:
                continue
            f = refit(e, pts)
            pos = np.unique(np.floor(position(f, pts) / bin_px))
            if len(pos) * BIN_M >= SUPPORT_M:
                new.append(f)
        elems = new
    return elems


# ---------------------------------------------------------------- the whole

def find_elements(flat, C, R, ppm, circles=(), seed=0):
    """The lines and circles (px) that the flattened map's edges inside the outer ring (centre C, radius
    R px) lie along, fewest first; each with "rms_m", how far its edge points lie from it."""
    h, w = flat.shape
    yy, xx = np.mgrid[:h, :w]
    keep = np.hypot(xx - C[0], yy - C[1]) < R * 1.03
    P, N = edge_points(flat, keep)
    if len(P) < 20:
        return []
    cands = line_candidates(P, N, C, ppm)
    cands += [{"kind": "circle", "c": (cx, cy, r)} for cx, cy, r, *_ in circles]
    cands += circle_candidates(P, N, ppm, rmax=R * 1.2, seed=seed)
    elems = select(cands, P, N, ppm)
    for e in elems:
        idx = inliers(e, P, N, FIT_TOL_M * ppm)
        e["rms_m"] = float(np.sqrt(np.mean(dist(e, P[idx]) ** 2)) / ppm) if len(idx) else None
    return elems
