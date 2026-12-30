"""Shadow, light tractor tracks and small standing tufts for the benchmark's fields (the trial set, trial.py).

A case may have, besides its design:
  "shadow": True           a low sun. Standing crop throws a dark strip on the flattened crop beside it, on the side away from the sun; the flattened
                           crop has patches of shade in it; and the whole field darkens towards one side
  "tracks": "light"        wheel tracks paler than the standing crop, with a dark edge on one side
            "changing"     wheel tracks that go from paler than the crop through not to be seen at all to darker, and back
  "tufts": [(x, y, r)]     small round tufts left standing in flattened crop (from tufts()). They stand in the true design (scene's design_mask), but are
                           no shapes of it: they are counted apart (tuft_marks)
Each is drawn from its own random numbers, so that a design with and without it has the same camera, tramlines and noise for a seed.

The sizes and strengths below were read off the real photos of the trial of 30 December 2026 (docs/notes/trial-faults-2026-12.md): brightness as a share of
the crop round it, lengths by the size worked out for each photo.
"""

import math

import cv2
import numpy as np

# Measured on one photo with a low sun: a strip 0.45 to 0.9 m wide, at 0.12 to 0.5 of the standing crop's brightness
SHADOW_M = (0.6, 1.0)           # how far the shadow of the crop's top reaches
SHADOW_DARK = (0.15, 0.45)      # its brightness, as a share of standing crop's
RAGGED = 0.15                   # the reach varies by this share along an edge (sd): ears stick out
# ... patches in its flattened ring, smoothed over 0.25 m: 0.83 to 1.15 of the middle brightness at the 2nd and 98th percentiles in most places
SHADE_SD, SHADE_M = 0.08, 0.35
# ... and the standing crop on one side of the photo at 0.6 of the brightness on the other
DUSK = (0.6, 0.8)
DUSK_M = 30.0                   # the darkening is spread over this far either side of the middle
# Measured on two photos: a light track goes 0.6 and 1.3 of the way from standing crop's brightness to flattened crop's, the dark edge is at 0.8 of
# standing crop's, 0.2 to 0.4 m wide, and across flattened crop the track is 1.1 times as bright
LIGHT, LIGHT_EDGE, LIGHT_EDGE_M, LIGHT_OVER = (0.6, 1.3), 0.78, 0.25, 1.1
# Changing: 1 is a light track (at most this far towards flattened crop), -1 a dark one (at this share of standing crop's brightness)
CHANGE_LIGHT, CHANGE_DARK, CHANGE_M = 0.6, 0.5, 9.0


# ---------------------------------------------------------------- shadow

def shade(img, flat, standing, seed, ppm, half):
    """Lay the light and shade of a low sun on the ground image, in place. flat: the share of each pixel that is flattened; standing: that crop's BGR."""
    shaded, dark, bright = shadow(flat >= 0.5, seed, ppm, half)
    img[shaded] = dark * np.asarray(standing, np.float32) * (img[shaded].mean(1) / img[shaded].mean())[:, None]     # its own texture, in the dark
    img *= bright[..., None]
    return img


def shadow(low, seed, ppm, half):
    """(where standing crop shades flattened crop (n, n) bool, how dark, the rest of the light and shade (n, n) as factors). low (n, n) bool: no
    standing crop here."""
    rng = np.random.default_rng([seed, 3013])
    sun, reach = rng.uniform(0, 2 * math.pi), rng.uniform(*SHADOW_M) * ppm
    dark, dusk, side = rng.uniform(*SHADOW_DARK), rng.uniform(*DUSK), rng.uniform(0, 2 * math.pi)
    n = low.shape[0]
    noise = lambda metres: _unit(rng, n, metres * ppm)  # noqa: E731
    far = np.clip(reach * (1 + RAGGED * noise(0.1)), 0, 1.5 * reach)            # how far away a standing plant still shades this place
    stands, shaded = (~low).astype(np.uint8), np.zeros((n, n), bool)
    for k in range(1, int(1.5 * reach) + 2):                                      # the crop k pixels towards the sun
        M = np.float32([[1, 0, -k * math.cos(sun)], [0, 1, k * math.sin(sun)]])
        shaded |= (cv2.warpAffine(stands, M, (n, n), flags=cv2.INTER_NEAREST, borderValue=1) > 0) & (far >= k)
    shaded &= low
    patches = np.clip(1 + SHADE_SD * noise(SHADE_M), 0.7, 1.3)
    j = (np.arange(n) + 0.5) / ppm - half
    across = (j[None] * math.cos(side) - j[:, None] * math.sin(side)) / DUSK_M
    broad = 1 - (1 - dusk) * (0.5 + 0.5 * np.sin(np.clip(across, -1, 1) * math.pi / 2))
    return shaded, dark, (np.where(low, patches, 1.0) * broad).astype(np.float32)


def _unit(rng, n, sigma):
    """Smooth noise of sd 1. Drawn coarsely where it is smooth, to save time."""
    step = max(1, int(sigma / 3))
    m = n // step + 2
    a = cv2.GaussianBlur(rng.normal(0, 1, (m, m)).astype(np.float32), (0, 0), sigma / step)
    return cv2.resize(a / a.std(), (n, n), interpolation=cv2.INTER_LINEAR)


# ---------------------------------------------------------------- tracks

def tracks(img, flat, lines, kind, colours, seed, ppm, half):
    """Paint the wheel tracks of the tramlines on the ground image, in place. colours: (standing, flattened) BGR."""
    from benchmark import render
    rng = np.random.default_rng([seed, 3014])
    X, Y = render.ground_xy(ppm, half)
    towards = (np.asarray(colours[1]) / np.asarray(colours[0]) - 1).astype(np.float32)          # what flattened crop has more than standing crop
    share, side = rng.uniform(*LIGHT), rng.choice((-1, 1))
    t0 = np.arange(-2 * half, 2 * half, 0.5)
    for p, u in lines:
        across, along = (X - p[0]) * -u[1] + (Y - p[1]) * u[0], (X - p[0]) * u[0] + (Y - p[1]) * u[1]
        for wheel in (-1, 1):
            d = across - wheel * render.GAUGE_M / 2
            if kind == "light":
                g = np.full(len(t0), share)
            else:
                g = np.interp(t0, t0[::4], _smooth(rng, len(t0[::4]), CHANGE_M / 2))
            on, edge = np.abs(d) < render.TRACK_M / 2, (d * side >= render.TRACK_M / 2) & (d * side < render.TRACK_M / 2 + LIGHT_EDGE_M)
            for where, is_edge in ((on, False), (edge, True)):
                i, j = np.nonzero(where)
                v, f = np.interp(along[i, j], t0, g)[:, None], flat[i, j][:, None]
                if kind == "light":
                    new = np.full((len(i), 3), LIGHT_EDGE) if is_edge else 1 + v * towards
                    over = 1.0 if is_edge else LIGHT_OVER
                else:
                    up, down = np.clip(v, 0, 1), np.clip(-v, 0, 1)
                    new = 1 - (1 - LIGHT_EDGE) * up if is_edge else (1 + CHANGE_LIGHT * up * towards) * (1 - (1 - CHANGE_DARK) * down)
                    over = 1.0 if is_edge else 1 + (LIGHT_OVER - 1) * v
                img[i, j] *= (new * (1 - f) + over * f).astype(np.float32)
    return img


def _smooth(rng, n, sigma):
    pad = int(4 * sigma)
    a = np.convolve(rng.normal(0, 1, n + 2 * pad), np.exp(-(np.arange(-pad, pad + 1) / sigma) ** 2 / 2), "valid")
    return a / a.std()


# ---------------------------------------------------------------- tufts

# Measured on one photo: rows 0.6 m apart, every other one set over by half a step; a tuft 0.32 m across every 0.7 m along a row
TUFT_ALONG_M, TUFT_ROWS_M, TUFT_R_M, TUFT_JITTER_M, TUFT_CLEAR_M = 0.7, 0.6, 0.16, 0.06, 0.35


def tufts(cells, seed=1):
    """[(x, y, r)] of tufts in each of the convex cells (corners in metres), along their first side, clear of the edges. Part of the design: the same
    in every photo."""
    rng, out = np.random.default_rng(seed), []
    for P in cells:
        P = np.asarray(P, float)
        u = (P[1] - P[0]) / np.hypot(*(P[1] - P[0]))
        v = np.array([-u[1], u[0]])
        c, reach = P.mean(0), np.hypot(*(P - P.mean(0)).T).max()
        rows, cols = int(reach / TUFT_ROWS_M) + 1, int(reach / TUFT_ALONG_M) + 1
        for a in range(-rows, rows + 1):
            for b in range(-cols, cols + 1):
                q = c + (b + 0.5 * (a % 2)) * TUFT_ALONG_M * u + a * TUFT_ROWS_M * v + np.clip(rng.normal(0, TUFT_JITTER_M, 2), -0.15, 0.15)
                r = TUFT_R_M * rng.uniform(0.8, 1.2)
                if clear(P, q) > TUFT_CLEAR_M:
                    out.append((round(float(q[0]), 3), round(float(q[1]), 3), round(float(r), 3)))
    return out


def clear(P, q):
    """How far inside the convex polygon P the point q lies (negative: outside)."""
    P = np.asarray(P, float)
    Q = np.roll(P, -1, 0)
    side = np.sign(np.sum(P[:, 0] * Q[:, 1] - Q[:, 0] * P[:, 1]))
    e = Q - P
    return float((side * (e[:, 0] * (q[1] - P[:, 1]) - e[:, 1] * (q[0] - P[:, 0])) / np.hypot(*e.T)).min())


def tuft_shapes(case):
    return [{"type": "circle", "cx": x, "cy": y, "r": r, "fill": "standing"} for x, y, r in case.get("tufts", [])]


def tuft_marks(sc, traced):
    """{tufts, shown, m2, standing_m2, standing_share}: of the tufts in view, those with the trace standing at their middle; and the flattened crop
    round them (within 0.5 m) that the trace leaves standing: a cell lost or broken up, rather than its pattern kept. traced (n, n) bool."""
    case, ppm, half = sc["case"], sc["gppm"], sc["half"]
    T = np.array(case["tufts"])
    if case["build"] is not None:
        T[:, :2] = T[:, :2] @ np.array(case["build"], float).T
    i, j = np.floor((half - T[:, 1]) * ppm).astype(int), np.floor((T[:, 0] + half) * ppm).astype(int)
    near = np.zeros(traced.shape, np.uint8)
    for a, b in zip(i.tolist(), j.tolist()):
        cv2.circle(near, (b, a), int(0.5 * ppm), 1, -1)
    crop = (near > 0) & sc["design_mask"].astype(bool)
    up = float((crop & ~traced).sum()) / ppm ** 2
    return {"tufts": len(T), "shown": int((~traced[i, j]).sum()), "m2": round(float(crop.sum()) / ppm ** 2, 1), "standing_m2": round(up, 1),
            "standing_share": round(up * ppm ** 2 / crop.sum(), 3)}
