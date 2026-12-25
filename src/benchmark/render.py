"""Synthetic photos of a true design (designs.py), with what a real photo brings, for the benchmark.

A field is drawn on the ground in metres (+x east, +y north, the design's centre at 0, 0). Shapes are drawn
exactly as laid out (owner, below): a ground pixel an edge crosses is mixed by the share of it that is
flattened. Until 2026-12-25 they were drawn with vectorise.paint, which fills every pixel an outline touches,
so that circles were 5 to 34 mm too large in radius (docs/notes/new-scores-2026-12.md).
  - standing crop, textured at several scales;
  - flattened crop, its brightness depending on the direction it was laid relative to the sun
    (swirled round each circle's centre, along each path), as in real photos;
  - tramlines: pairs of bare wheel tracks GAUGE_M apart, evenly spaced, across the whole field;
  - optionally a brightness gradient, cloud shadows, and visitors' damage (trampled paths and patches
    that are flattened but not part of the design).
A camera then photographs it: a pinhole at a tilt from overhead, with optional barrel distortion
(one-parameter division model), resolution, sensor noise and JPEG compression.

Two kinds of picture:
  photo(...)      a camera photo, with the marks a person would click (outer ring, tramlines), for
                  the whole pipeline (perspective correction, scale, tracing, vectorising);
  overhead(...)   the exact corrected image the vectoriser expects, with its frame, for testing the
                  vectoriser alone.
Needs numpy and OpenCV (the tracing environment).
"""

import math

import cv2
import numpy as np

from geometry import shapes as shp
from geometry import trace

GAUGE_M = 1.9              # wheel-track centres
TRACK_M = 0.45             # a wheel track's width
TRAM_SPACING_M = 24.0      # tramlines' spacing (sprayer width)
GROUND_PPM = 20.0          # the ground is drawn at this many pixels a metre (at most) ...
HALF_M = 70.0              # ... over this far either side of the centre (at least)

STANDING_BGR = np.array([62.0, 128.0, 118.0])
FLAT_BGR = np.array([118.0, 196.0, 205.0])
SOIL_BGR = np.array([70.0, 98.0, 128.0])

CONDITIONS = {
    # tilt from overhead (deg), px a metre at the centre, lens k (division model, at the half diagonal),
    # light: gradient / lay-direction sheen / cloud shadows, damage, sensor noise sd, JPEG quality
    "clean": {"tilt": 0.0, "ppm": 11.0, "lens": 0.0, "gradient": 0.0, "sheen": 0.0, "clouds": 0,
              "damage": 0, "noise": 6.0, "jpeg": 92},
    "typical": {"tilt": 15.0, "ppm": 11.0, "lens": -0.04, "gradient": 0.12, "sheen": 0.12, "clouds": 0,
                "damage": 0, "noise": 8.0, "jpeg": 85},
    "hard": {"tilt": 30.0, "ppm": 7.0, "lens": -0.08, "gradient": 0.15, "sheen": 0.18, "clouds": 3,
             "damage": 3, "noise": 10.0, "jpeg": 75},
}
PHOTO_SIZE = (1200, 900)
FOCAL_PX = 1400.0


# ---------------------------------------------------------------- the ground

def ground_frame(ppm=GROUND_PPM, half=HALF_M):
    """A trace frame (trace.to_px) from design metres to ground-raster pixels, and the raster's size."""
    n = int(round(2 * half * ppm))
    return {"cx": half * ppm - 0.5, "cy": half * ppm - 0.5, "s": 1.0, "work": ppm, "A": None, "Ainv": None}, n


def ground_xy(ppm=GROUND_PPM, half=HALF_M):
    """(X, Y) metres at every ground-raster pixel centre."""
    _, n = ground_frame(ppm, half)
    j = (np.arange(n) + 0.5) / ppm - half
    return np.meshgrid(j, -j)


SUB = 8                     # an edge pixel's share of flattened crop is counted at SUB x SUB points


def _inside(s, x, y):
    """(in, hole): whether each point (1-D arrays, metres) lies in shape s, and in a ring's hole. Exact: no
    raster. A path has round ends, and a polygon's curved edges are followed, as the tracer paints them."""
    t = s["type"]
    if t in ("circle", "ring", "arc"):
        d = np.hypot(x - s["cx"], y - s["cy"])
        if t == "circle":
            return d <= s["r"], None
        if t == "ring":
            return d <= s["r_out"], d < s["r_in"]
        a = (np.degrees(np.arctan2(y - s["cy"], x - s["cx"])) - s["a0"]) % 360
        return (d <= s["r_out"]) & (d >= s["r_in"]) & (a <= shp.sweep(s)), None
    if t == "path":
        near = np.full(x.shape, np.inf)
        for (x0, y0), (x1, y1) in zip(s["points"], s["points"][1:]):
            dx, dy = x1 - x0, y1 - y0
            k = np.clip(((x - x0) * dx + (y - y0) * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1)
            near = np.minimum(near, np.hypot(x - x0 - k * dx, y - y0 - k * dy))
        return near <= s["width"] / 2, None
    # a polygon, by the even-odd rule: each edge turns over the points left of it, found quickly in order of y
    P = np.array(shp.outline(s, 0.1) if s.get("mids") else s["points"], float)
    order = np.argsort(y, kind="stable")
    xs, ys = x[order], y[order]
    odd = np.zeros(x.shape, bool)
    for (x0, y0), (x1, y1) in zip(P, np.roll(P, -1, 0)):
        if y0 == y1:
            continue
        i, j = np.searchsorted(ys, (min(y0, y1), max(y0, y1)))
        odd[i:j] ^= xs[i:j] < x0 + (ys[i:j] - y0) * (x1 - x0) / (y1 - y0)
    out = np.empty(x.shape, bool)
    out[order] = odd
    return out, None


def _box(s):
    """(x0, y0, x1, y1) metres round a shape, a little to spare."""
    if s["type"] in ("circle", "ring", "arc"):
        r = shp.outer_radius(s)
        return s["cx"] - r, s["cy"] - r, s["cx"] + r, s["cy"] + r
    P = np.array(shp.outline(s, 0.1) if s.get("mids") else s["points"], float)
    w = s.get("width", 0.0) / 2 + 1e-6
    return P[:, 0].min() - w, P[:, 1].min() - w, P[:, 0].max() + w, P[:, 1].max() + w


def owner(shapes, x, y):
    """(which, flat) at points (arrays, metres): the shape on top (its place in shapes, -1 for none), and whether
    the crop is flattened there. Shapes lie one over another in order. A ring paints its hole too, as standing crop."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    fx, fy = x.ravel(), y.ravel()
    which, flat = np.full(fx.shape, -1, np.int16), np.zeros(fx.shape, bool)
    for i, s in enumerate(shapes):
        x0, y0, x1, y1 = _box(s)
        k = np.nonzero((fx >= x0) & (fx <= x1) & (fy >= y0) & (fy <= y1))[0]
        if not len(k):
            continue
        ins, hole = _inside(s, fx[k], fy[k])
        which[k[ins]] = i
        flat[k[ins]] = s.get("fill", "flat") == "flat"
        if hole is not None:
            flat[k[hole]] = False
    return which.reshape(x.shape), flat.reshape(x.shape)


def flat_at(shapes, x, y):
    """Whether the crop is flattened at each point (arrays, metres)."""
    return owner(shapes, x, y)[1]


def _laid_out(build, X, Y):
    """Points of the field as built -> where the design was laid out (build: designs.py)."""
    if build is None:
        return X, Y
    B = np.linalg.inv(np.array(build, float))
    return B[0, 0] * X + B[0, 1] * Y, B[1, 0] * X + B[1, 1] * Y


def _window(shapes, ppm, half, build):
    """The slice of the ground raster (both ways) that holds the design, with a pixel or more to spare."""
    k = 1.0 if build is None else float(np.linalg.norm(np.array(build, float), 2))
    reach = (shp.extent({"shapes": shapes}) if shapes else 0.0) * k + 3 / ppm
    n = ground_frame(ppm, half)[1]
    return slice(max(0, int((half - reach) * ppm)), min(n, int(math.ceil((half + reach) * ppm))))


def owners(shapes, ppm=GROUND_PPM, half=HALF_M, build=None):
    """owner() at every ground pixel's centre; build (2x2) is applied about the centre."""
    n = ground_frame(ppm, half)[1]
    which, flat = np.full((n, n), -1, np.int16), np.zeros((n, n), bool)
    w = _window(shapes, ppm, half, build)
    X, Y = ground_xy(ppm, half)
    which[w, w], flat[w, w] = owner(shapes, *_laid_out(build, X[w, w], Y[w, w]))
    return which, flat


def paint_design(shapes, ppm=GROUND_PPM, half=HALF_M, build=None):
    """1 where the design is flattened at a ground pixel's centre."""
    return owners(shapes, ppm, half, build)[1].astype(np.uint8)


def _lay(k, s, x, y):
    """The direction (radians) shape k's crop was laid at points: swirled round a circle's centre (or, for a
    polygon that stands for a circle, round s["swirl"]), along a path, one way over a polygon."""
    if s["type"] in ("circle", "ring", "arc") or s.get("swirl"):
        cx, cy = s["swirl"] if s.get("swirl") else (s["cx"], s["cy"])
        return np.arctan2(y - cy, x - cx) + math.pi / 2
    if s["type"] == "path":
        (x0, y0), (x1, y1) = s["points"][0], s["points"][-1]
        return np.full(np.shape(x), math.atan2(y1 - y0, x1 - x0))
    return np.full(np.shape(x), 0.7 * k)


def draw_design(shapes, ppm=GROUND_PPM, half=HALF_M, build=None):
    """(mask, share, lay) on the ground raster: 1 where flattened at the pixel's centre; the share of each pixel
    that is flattened; and the direction (radians) its crop lies, nan where none of it is flattened."""
    which, flat = owners(shapes, ppm, half, build)
    X, Y = ground_xy(ppm, half)
    share, top = flat.astype(np.float32), np.where(flat, which, -1)
    code = (2 * (which + 1) + flat).astype(np.float32)
    k3 = np.ones((3, 3), np.uint8)
    i, j = np.nonzero(cv2.dilate(code, k3) != cv2.erode(code, k3))          # the pixels an edge may cross
    if len(i):
        d = ((np.arange(SUB) + 0.5) / SUB - 0.5) / ppm
        dx, dy = (v.ravel() for v in np.meshgrid(d, d))
        w, f = owner(shapes, *_laid_out(build, X[i, j][:, None] + dx, Y[i, j][:, None] + dy))
        share[i, j] = f.mean(1)
        top[i, j] = np.where(f, w, -1).max(1)
    lay = np.full(X.shape, np.nan, np.float32)
    x, y = _laid_out(build, X, Y)
    for k, s in enumerate(shapes):
        m = top == k
        if m.any():
            lay[m] = _lay(k, s, x[m], y[m])
    return flat.astype(np.uint8), share, lay


def tramlines(rng, half=HALF_M):
    """[(point, unit direction)] of tramline centre lines across the ground, evenly spaced."""
    th = rng.uniform(0, math.pi)
    u = np.array([math.cos(th), math.sin(th)])
    nrm = np.array([-u[1], u[0]])
    off = rng.uniform(0, TRAM_SPACING_M)
    k0 = int(math.floor((-1.5 * half - off) / TRAM_SPACING_M))
    return [(nrm * (off + k * TRAM_SPACING_M), u) for k in range(k0, k0 + int(3 * half / TRAM_SPACING_M) + 2)]


def track_mask(lines, ppm=GROUND_PPM, half=HALF_M):
    X, Y = ground_xy(ppm, half)
    m = np.zeros(X.shape, bool)
    for p, u in lines:
        d = (X - p[0]) * -u[1] + (Y - p[1]) * u[0]          # signed distance across the line
        for side in (-1, 1):
            m |= np.abs(d - side * GAUGE_M / 2) < TRACK_M / 2
    return m


def damage_mask(rng, design_mask, count, ppm=GROUND_PPM, half=HALF_M):
    """Visitors' trampled paths (in from outside) and patches: flattened, not the design."""
    _, n = ground_frame(ppm, half)
    m = np.zeros((n, n), np.uint8)
    for _ in range(count):
        a = rng.uniform(0, 2 * math.pi)
        p = np.array([math.cos(a), math.sin(a)]) * min(half - 2, 45.0)
        pts = [p.copy()]
        for _ in range(60):
            to_c = -p / (np.linalg.norm(p) + 1e-9)
            step = to_c * 0.8 + rng.normal(0, 0.5, 2)
            p = p + step
            pts.append(p.copy())
            if np.linalg.norm(p) < 20:
                break
        px = np.array([[half * ppm + q[0] * ppm, half * ppm - q[1] * ppm] for q in pts])
        cv2.polylines(m, [np.round(px * 16).astype(np.int32)], False, 1, max(1, int(0.4 * ppm)), cv2.LINE_8, 4)
        c = np.array([rng.uniform(-22, 22), rng.uniform(-22, 22)])
        cv2.ellipse(m, (int(half * ppm + c[0] * ppm), int(half * ppm - c[1] * ppm)),
                    (int(rng.uniform(0.6, 1.4) * ppm), int(rng.uniform(0.4, 1.0) * ppm)),
                    rng.uniform(0, 180), 0, 360, 1, -1)
    return m


def _noise_field(rng, shape, sigma_px, sd):
    return cv2.GaussianBlur(rng.normal(0, 1, shape).astype(np.float32), (0, 0), sigma_px) * sd * sigma_px * 2


def ground_image(share, lay, tracks, cond, rng, ppm=GROUND_PPM):
    """BGR float image of the field. share: how much of each pixel is flattened, 0 to 1."""
    n = share.shape[0]
    img = np.empty((n, n, 3), np.float32)
    tex = (_noise_field(rng, (n, n), 0.3 * ppm, 0.03) + _noise_field(rng, (n, n), 2.0 * ppm, 0.02)
           + _noise_field(rng, (n, n), 8.0 * ppm, 0.02) + rng.normal(0, 0.04, (n, n)).astype(np.float32))
    sheen = np.where(np.isnan(lay), 0.0, np.cos(2 * (np.nan_to_num(lay) - 0.6))) * cond["sheen"]
    f, some = share >= 1, (share > 0) & (share < 1)
    lit = (1 + tex + sheen.astype(np.float32))[..., None]
    img[:] = STANDING_BGR * (1 + tex)[..., None]
    img[f] = FLAT_BGR * lit[f]
    t = tracks & ~f
    img[t] = SOIL_BGR * (1 + tex[t, None])
    tf = tracks & f                                     # tracks under flattened crop show faintly
    img[tf] = img[tf] * 0.85 + SOIL_BGR * 0.15
    laid = FLAT_BGR * lit[some]                         # an edge crosses these: part one, part the other
    laid[tracks[some]] = laid[tracks[some]] * 0.85 + SOIL_BGR * 0.15
    img[some] = img[some] * (1 - share[some, None]) + laid * share[some, None]
    if cond["gradient"]:
        X, Y = ground_xy(ppm, n / ppm / 2)   # noqa: N806
        a = rng.uniform(0, 2 * math.pi)
        img *= (1 + cond["gradient"] * (X * math.cos(a) + Y * math.sin(a)) / (n / ppm / 2))[..., None]
    for _ in range(cond["clouds"]):
        c = rng.uniform(0.2 * n, 0.8 * n, 2)
        cloud = np.zeros((n, n), np.float32)
        cv2.ellipse(cloud, (int(c[0]), int(c[1])), (int(rng.uniform(6, 14) * ppm), int(rng.uniform(4, 10) * ppm)),
                    rng.uniform(0, 180), 0, 360, 1.0, -1)
        cloud = cv2.GaussianBlur(cloud, (0, 0), 3 * ppm)
        img *= (1 - 0.3 * cloud)[..., None]
    return img


# ---------------------------------------------------------------- the camera

def camera(cond, rng, size=PHOTO_SIZE):
    """{H: ground metres -> undistorted photo px, k, centre, diag, size}."""
    t, az = math.radians(cond["tilt"]), rng.uniform(0, 2 * math.pi)
    d = np.array([math.cos(az), math.sin(az), 0.0])
    fwd = np.array([math.sin(t) * d[0], math.sin(t) * d[1], -math.cos(t)])
    L = FOCAL_PX / cond["ppm"]
    C = -fwd * L
    right = np.array([d[1], -d[0], 0.0])
    down = np.cross(fwd, right)
    R = np.vstack([right, down, fwd])
    K = np.array([[FOCAL_PX, 0, size[0] / 2], [0, FOCAL_PX, size[1] / 2], [0, 0, 1.0]])
    H = K @ np.column_stack([R[:, 0], R[:, 1], -R @ C])
    return {"H": H / H[2, 2], "k": cond["lens"], "centre": np.array([size[0] / 2, size[1] / 2]),
            "diag": math.hypot(*size) / 2, "size": size}


def undistort(cam, u, v):
    """Photo px as recorded -> px a pinhole would have given (division model)."""
    du, dv = u - cam["centre"][0], v - cam["centre"][1]
    s = 1 + cam["k"] * (du * du + dv * dv) / cam["diag"] ** 2
    return cam["centre"][0] + du / s, cam["centre"][1] + dv / s


def distort(cam, u, v, steps=20):
    """Pinhole px -> photo px as recorded (the division model inverted by iteration)."""
    pu, pv = u - cam["centre"][0], v - cam["centre"][1]
    du, dv = pu, pv
    for _ in range(steps):
        s = 1 + cam["k"] * (du * du + dv * dv) / cam["diag"] ** 2
        du, dv = pu * s, pv * s
    return cam["centre"][0] + du, cam["centre"][1] + dv


def ground_to_photo(cam, X, Y):
    H = cam["H"]
    w = H[2, 0] * X + H[2, 1] * Y + H[2, 2]
    return distort(cam, (H[0, 0] * X + H[0, 1] * Y + H[0, 2]) / w, (H[1, 0] * X + H[1, 1] * Y + H[1, 2]) / w)


def photo_to_ground(cam, u, v):
    u, v = undistort(cam, u, v)
    Hi = np.linalg.inv(cam["H"])
    w = Hi[2, 0] * u + Hi[2, 1] * v + Hi[2, 2]
    return (Hi[0, 0] * u + Hi[0, 1] * v + Hi[0, 2]) / w, (Hi[1, 0] * u + Hi[1, 1] * v + Hi[1, 2]) / w


def ground_extent(cond):
    """(px a metre, half width in metres) of the ground raster: wide enough for the camera's view."""
    if cond["ppm"] < 9:
        return 14.0, 120.0
    return GROUND_PPM, HALF_M


def _shoot(ground, to_ground, size, ppm_out, cond, rng, gppm, half):
    """Sample the ground image at every output pixel (to_ground: px -> metres), then noise and JPEG."""
    blurred = cv2.GaussianBlur(ground, (0, 0), max(0.5, 0.5 * gppm / ppm_out))
    u, v = np.meshgrid(np.arange(size[0], dtype=np.float64), np.arange(size[1], dtype=np.float64))
    X, Y = to_ground(u, v)
    mx = ((X + half) * gppm - 0.5).astype(np.float32)
    my = ((half - Y) * gppm - 0.5).astype(np.float32)
    out = cv2.remap(blurred, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                    borderValue=tuple(float(v) for v in STANDING_BGR))
    out = out + rng.normal(0, cond["noise"], out.shape).astype(np.float32)
    ok, buf = cv2.imencode(".jpg", np.clip(out, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, cond["jpeg"]])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


# ---------------------------------------------------------------- whole scenes

def scene(case, cond_name, seed=0):
    """The ground truth of one case under one condition: masks, lay, tramlines, ground image."""
    cond = CONDITIONS[cond_name]
    rng = np.random.default_rng(seed)
    shapes = case["design"]["shapes"]
    gppm, half = ground_extent(cond)
    design, share, lay = draw_design(shapes, gppm, half, case["build"])
    lines = tramlines(rng, half)
    dmg = damage_mask(rng, design, cond["damage"], gppm, half) if cond["damage"] else np.zeros_like(design)
    dmg = dmg & (1 - design)
    observed = design | dmg
    lay = np.where(dmg.astype(bool), 0.3, lay)
    img = ground_image(np.where(dmg.astype(bool), 1.0, share).astype(np.float32), lay, track_mask(lines, gppm, half), cond, rng, gppm)
    return {"case": case, "cond": cond_name, "seed": seed, "design_mask": design, "observed_mask": observed,
            "damage_mask": dmg, "tramlines": lines, "ground": img, "rng": rng, "gppm": gppm, "half": half}


def outer_edge(case):
    """(cx, cy, r) of the design's largest circular outer edge, as laid out; in an empty field (designs.py,
    "marked"), the circle someone marked where nothing is."""
    if case.get("marked"):
        return tuple(case["marked"])
    s = max((s for s in case["design"]["shapes"] if s["type"] in ("ring", "circle")),
            key=lambda s: s.get("r_out", s.get("r", 0)))
    return s["cx"], s["cy"], s.get("r_out", s.get("r"))


def _built(case, x, y):
    if case["build"] is None:
        return x, y
    B = np.array(case["build"], float)
    return B[0, 0] * x + B[0, 1] * y, B[1, 0] * x + B[1, 1] * y


def photo(sc, size=PHOTO_SIZE):
    """A camera photo of the scene, the camera, and the marks a person would click on it."""
    cond = CONDITIONS[sc["cond"]]
    rng = sc["rng"]
    cam = camera(cond, rng, size)
    img = _shoot(sc["ground"], lambda u, v: photo_to_ground(cam, u, v), size, cond["ppm"], cond, rng,
                 sc["gppm"], sc["half"])
    cx, cy, r = outer_edge(sc["case"])
    pts = []
    for k in range(12):
        a = 2 * math.pi * (k + rng.uniform(-0.2, 0.2)) / 12
        x, y = _built(sc["case"], cx + r * math.cos(a), cy + r * math.sin(a))
        u, v = ground_to_photo(cam, x, y)
        pts.append([float(u + rng.normal(0, 1.5)), float(v + rng.normal(0, 1.5))])
    lines = []
    for p, u in sc["tramlines"]:
        ts = np.linspace(-80, 80, 641)
        xy = [(p[0] + t * u[0], p[1] + t * u[1]) for t in ts]
        uv = [ground_to_photo(cam, x, y) for x, y in xy]
        inside = [q for q in uv if 40 < q[0] < size[0] - 40 and 40 < q[1] < size[1] - 40]
        if len(inside) < 100:
            continue
        a, b = inside[len(inside) // 5], inside[4 * len(inside) // 5]
        lines.append([[float(a[0] + rng.normal(0, 3)), float(a[1] + rng.normal(0, 3))],
                      [float(b[0] + rng.normal(0, 3)), float(b[1] + rng.normal(0, 3))]])
    lines = sorted(lines, key=lambda ln: -math.dist(*ln))[:3]
    marks = {"circles": [pts], "tramlines": [lines] if lines else [], "even": [bool(lines)]}
    return {"image": img, "camera": cam, "marks": marks, "size": size}


def overhead_frame(ppm, size=PHOTO_SIZE):
    """The frame (trace.to_px) of an exact overhead corrected image at ppm, centred on the design."""
    s = trace.WORK / ppm
    return {"cx": (size[0] / 2 + 0.5) * s - 0.5, "cy": (size[1] / 2 + 0.5) * s - 0.5, "s": s, "work": trace.WORK,
            "A": None, "Ainv": None}


def frame_to_ground(f, u, v):
    """Corrected px -> metres through a frame without round_affine (trace.to_m, unrounded, on arrays)."""
    return ((u + 0.5) * f["s"] - 0.5 - f["cx"]) / f["work"], -((v + 0.5) * f["s"] - 0.5 - f["cy"]) / f["work"]


def overhead(sc, size=PHOTO_SIZE):
    """The exact corrected image the vectoriser expects (no camera error), with its frame and tramlines."""
    cond = CONDITIONS[sc["cond"]]
    f = overhead_frame(cond["ppm"], size)
    img = _shoot(sc["ground"], lambda u, v: frame_to_ground(f, u, v), size, cond["ppm"], cond, sc["rng"],
                 sc["gppm"], sc["half"])
    trams = []
    for k, (p, u) in enumerate(sc["tramlines"]):
        a, b = p - 70 * u, p + 70 * u
        trams.append({"type": "path", "points": [[float(a[0]), float(a[1])], [float(b[0]), float(b[1])]],
                      "width": 0.25, "id": f"tramline{k + 1}"})
    return {"image": img, "frame": f, "tramlines": trams, "size": size}
