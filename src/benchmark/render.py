"""Synthetic photos of a true design (designs.py), with what a real photo brings, for the benchmark.

A field is drawn on the ground in metres (+x east, +y north, the design's centre at 0, 0):
  - standing crop, textured at several scales;
  - flattened crop, its brightness depending on the direction it was laid relative to the sun
    (swirled round each circle's centre, along each path), as in real photos;
  - tramlines: pairs of bare wheel tracks GAUGE_M apart, evenly spaced, across the whole field;
  - optionally a brightness gradient, cloud shadows, and visitors' damage (trampled paths and patches
    that are flattened but not part of the design).
A camera then photographs it: a pinhole at a tilt from overhead, with optional barrel distortion
(one-parameter division model), resolution, sensor noise and JPEG compression.

Shapes are drawn at their true size (outlines, fill): a ground pixel counts as flattened by whether its own
centre lies in the shape, and the picture takes the share of each pixel that is flattened (cover). Until
2026-12-25 they were drawn with OpenCV's filled circles and polygons, which also take every pixel the outline
touches, so each edge lay up to half a ground pixel or so too far out (4 to 37 mm; docs/benchmark.md).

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
# "rough": the camera of a typical photo, over crop with the colours and the texture of one saved real photo (rough.py), another for each seed
ROUGH = dict(CONDITIONS["typical"], noise=0.0, jpeg=95, damage=1, rough=True)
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


SUB = 8                    # cover(): each ground pixel is sampled SUB x SUB times (2.5 mm apart at 20 px/m, 9 mm at 14)
CURVE_M = 1e-4             # a curve is followed by chords no further than this from it


def _round(cx, cy, r, a0=0.0, sweep=360.0):
    """Points (n, 2) along a circle's arc, close enough together to lie on it (CURVE_M)."""
    step = 2 * math.acos(1 - min(CURVE_M / max(r, 1e-9), 1.0))
    n = max(8, int(math.ceil(math.radians(abs(sweep)) / step)))
    a = np.radians(a0) + np.radians(sweep) * np.arange(n + (abs(sweep) < 360)) / n
    return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)


def outlines(shapes):
    """[(closed outline (n, 2) in metres, 1 flattened or 0 standing)] in painting order. A ring's hole is painted
    standing, and a path has round ends, as the vectoriser's own painter (vectorise.paint) and the SVG have them."""
    out = []
    for s in shapes:
        v = 1 if s.get("fill", "flat") == "flat" else 0
        if s["type"] in ("circle", "ring"):
            out.append((_round(s["cx"], s["cy"], s["r"] if s["type"] == "circle" else s["r_out"]), v))
            if s["type"] == "ring" and s["r_in"] > 0:
                out.append((_round(s["cx"], s["cy"], s["r_in"]), 0))
        elif s["type"] == "arc":
            sw = shp.sweep(s)
            out.append((np.vstack([_round(s["cx"], s["cy"], s["r_out"], s["a0"], min(sw, 359.999)),
                                   _round(s["cx"], s["cy"], s["r_in"], s["a0"], min(sw, 359.999))[::-1]]), v))
        elif s["type"] == "path":
            P, h = np.array(s["points"], float), s["width"] / 2
            for p, q in zip(P, P[1:]):
                n = np.array([p[1] - q[1], q[0] - p[0]])
                n = n * h / max(np.hypot(*n), 1e-12)
                out.append((np.array([p + n, q + n, q - n, p - n]), v))
            out += [(_round(x, y, h), v) for x, y in P]
        else:
            out.append((np.array(shp.outline(s, 0.02) if s.get("mids") else s["points"], float), v))
    return out


def fill(m, P, v):
    """Set m to v in every pixel whose centre lies inside the closed outline P (n, 2), given in pixels from m's
    top left corner (so pixel (i, j)'s centre is x = j + 0.5, y = i + 0.5). Even-odd, and exact: nothing is
    added along the edge."""
    x0, y0 = P[:, 0], P[:, 1]
    x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    lo = np.clip(np.ceil(np.minimum(y0, y1) - 0.5), 0, m.shape[0]).astype(int)
    n = np.clip(np.ceil(np.maximum(y0, y1) - 0.5), 0, m.shape[0]).astype(int) - lo      # the rows each edge crosses
    k = np.repeat(np.arange(len(P)), n)
    row = lo[k] + np.arange(len(k)) - np.repeat(np.cumsum(n) - n, n)
    x = x0[k] + (row + 0.5 - y0[k]) * (x1[k] - x0[k]) / (y1[k] - y0[k])
    order = np.lexsort((x, row))
    row, col = row[order], np.clip(np.ceil(x[order] - 0.5), 0, m.shape[1]).astype(int)
    for i, a, b in zip(row[::2].tolist(), col[::2].tolist(), col[1::2].tolist()):
        m[i, a:b] = v


def _paint_px(shapes, ppm, half, build):
    """outlines(), as built, in ground-raster pixels from the raster's corner."""
    B = np.eye(2) if build is None else np.array(build, float)
    return [((P @ B.T) * [ppm, -ppm] + half * ppm, v) for P, v in outlines(shapes)]


def paint_design(shapes, ppm=GROUND_PPM, half=HALF_M, build=None):
    """1 where the design is flattened (at the pixel's centre), on the ground raster; build (2x2) is applied about
    the centre."""
    _, n = ground_frame(ppm, half)
    m = np.zeros((n, n), np.uint8)
    for P, v in _paint_px(shapes, ppm, half, build):
        fill(m, P, v)
    return m


def cover(shapes, ppm=GROUND_PPM, half=HALF_M, build=None, holes=False):
    """The share of each ground pixel that is flattened, 0 to 1, by SUB x SUB samples. holes: the share covered by any shape, standing ones too."""
    _, n = ground_frame(ppm, half)
    out = np.zeros((n, n), np.float32)
    todo = _paint_px(shapes, ppm, half, build)
    if not todo:
        return out
    pts = np.vstack([P for P, _ in todo])
    j0, i0 = np.clip(np.floor(pts.min(0)).astype(int), 0, n)
    j1, i1 = np.clip(np.ceil(pts.max(0)).astype(int), 0, n)
    if i1 <= i0 or j1 <= j0:
        return out
    m = np.zeros(((i1 - i0) * SUB, (j1 - j0) * SUB), np.uint8)
    for P, v in todo:
        fill(m, (P - [j0, i0]) * SUB, 1 if holes else v)
    rows = m.reshape(i1 - i0, SUB, -1).sum(1, dtype=np.uint8)
    out[i0:i1, j0:j1] = rows.reshape(i1 - i0, j1 - j0, SUB).sum(2, dtype=np.uint16) / np.float32(SUB * SUB)
    return out


def lay_angle(shapes, ppm=GROUND_PPM, half=HALF_M, build=None):
    """The direction (radians, as laid out) the crop of each shape lies at every ground pixel any part of which it
    covers; nan where nothing was flattened. Under a standing shape it says nothing, there being no such crop."""
    _, n = ground_frame(ppm, half)
    ang = np.full((n, n), np.nan, np.float32)
    Bi = np.eye(2) if build is None else np.linalg.inv(np.array(build, float))
    for k, s in enumerate(shapes):
        if s.get("fill", "flat") == "standing":
            continue
        own = paint_design([s], ppm, half, build)
        # with the pixels round its edge, which it covers in part, unless another shape has them already
        i, j = np.nonzero((own > 0) | ((cv2.dilate(own, np.ones((3, 3), np.uint8)) > 0) & np.isnan(ang)))
        x, y = (j + 0.5) / ppm - half, half - (i + 0.5) / ppm
        if s["type"] in ("circle", "ring", "arc"):
            X, Y = Bi[0, 0] * x + Bi[0, 1] * y, Bi[1, 0] * x + Bi[1, 1] * y
            ang[i, j] = np.arctan2(Y - s["cy"], X - s["cx"]) + math.pi / 2
        elif s["type"] == "path":
            (x0, y0), (x1, y1) = s["points"][0], s["points"][-1]
            ang[i, j] = math.atan2(y1 - y0, x1 - x0)
        else:
            ang[i, j] = 0.7 * k
    return ang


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


def settings(name, seed=0):
    """The settings of a condition for one seed. Only "rough" differs by seed: "crop" is the real photo its crop is taken from."""
    if name != "rough":
        return CONDITIONS[name]
    from benchmark import rough
    return dict(ROUGH, crop=rough.crop(seed))


def ground_image(flat, lay, tracks, cond, rng, ppm=GROUND_PPM, tint=None):
    """BGR float image of the field. flat: the share of each pixel that is flattened (cover). tint: uneven standing crop, how far each pixel
    goes towards flattened crop's colour (trial.field)."""
    n = flat.shape[0]
    standing, laid_flat, soil = STANDING_BGR, FLAT_BGR, SOIL_BGR
    if cond.get("crop"):                                # the texture is added in the photo (rough.add)
        standing, laid_flat = (np.array(cond["crop"][k]["bgr"]) for k in ("stand", "flat"))
        soil = SOIL_BGR * standing.mean() / STANDING_BGR.mean()
    tex = (_noise_field(rng, (n, n), 0.3 * ppm, 0.03) + _noise_field(rng, (n, n), 2.0 * ppm, 0.02)
           + _noise_field(rng, (n, n), 8.0 * ppm, 0.02) + rng.normal(0, 0.04, (n, n)).astype(np.float32))
    if cond.get("crop"):
        tex = np.zeros_like(tex)
    sheen = np.where(np.isnan(lay), 0.0, np.cos(2 * (np.nan_to_num(lay) - 0.6))) * cond["sheen"]
    img = standing.astype(np.float32) * (1 + tex)[..., None]
    if tint is not None:
        img += tint[..., None] * (laid_flat - standing).astype(np.float32)
    img[tracks] = soil * (1 + tex[tracks, None])
    f = flat > 0
    laid = laid_flat.astype(np.float32) * (1 + tex + sheen.astype(np.float32))[f][:, None]
    under = tracks[f]                                   # tracks under flattened crop show faintly
    laid[under] = laid[under] * 0.85 + soil * 0.15
    share = flat[f][:, None]
    img[f] = img[f] * (1 - share) + laid * share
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


def _shoot(ground, to_ground, size, ppm_out, cond, rng, gppm, half, flat=None):
    """Sample the ground image at every output pixel (to_ground: px -> metres), then noise and JPEG. flat: for rough crop, the share of
    each ground pixel that is flattened."""
    if cond.get("crop"):
        from benchmark import rough
        return rough.shoot(ground, flat, to_ground, size, ppm_out, cond, rng, gppm, half)
    blurred = cv2.GaussianBlur(ground, (0, 0), max(0.5, 0.5 * gppm / ppm_out))
    u, v = np.meshgrid(np.arange(size[0], dtype=np.float64), np.arange(size[1], dtype=np.float64))
    X, Y = to_ground(u, v)
    mx = ((X + half) * gppm - 0.5).astype(np.float32)
    my = ((half - Y) * gppm - 0.5).astype(np.float32)
    out = cv2.remap(blurred, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                    borderValue=tuple(float(v) for v in STANDING_BGR))
    out = out + rng.normal(0, cond["noise"], out.shape).astype(np.float32)
    return as_saved(np.clip(out, 0, 255).astype(np.uint8), cond["jpeg"])


def as_saved(img, quality):
    """The picture as a JPEG of this quality, its colour kept at half the detail of its brightness, gives it back. quality None: as it was."""
    if quality is None:
        return img
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


# ---------------------------------------------------------------- whole scenes

def scene(case, cond_name, seed=0):
    """The ground truth of one case under one condition: masks, lay, tramlines, ground image."""
    cond = settings(cond_name, seed)
    rng = np.random.default_rng(seed)
    shapes = case["design"]["shapes"]
    gppm, half = ground_extent(cond)
    design = paint_design(shapes, gppm, half, build=case["build"])
    lay = lay_angle(shapes, gppm, half, build=case["build"])
    lines = tramlines(rng, half)
    dmg = damage_mask(rng, design, cond["damage"], gppm, half) if cond["damage"] else np.zeros_like(design)
    tint = None
    if case.get("field"):
        from benchmark import trial
        trod, tint = trial.field(case, lines, seed, gppm, half)
        dmg = dmg | trod
    dmg = dmg & (1 - design)
    tufts = None
    if case.get("tufts"):                               # left standing: in the true design's map, though no shapes of it (light.py)
        from benchmark import light
        tufts = cover(light.tuft_shapes(case), gppm, half, case["build"], holes=True)
        design = np.where(paint_design([dict(s, fill="flat") for s in light.tuft_shapes(case)], gppm, half, case["build"]) > 0, 0, design).astype(np.uint8)
        dmg = np.where(tufts > 0, 0, dmg).astype(np.uint8)
    observed = design | dmg
    lay = np.where(dmg.astype(bool), 0.3, lay)
    flat = np.maximum(cover(shapes, gppm, half, build=case["build"]), dmg)
    if tufts is not None:
        flat = flat * (1 - tufts)
    wheels = track_mask(lines, gppm, half)
    img = ground_image(flat, lay, np.zeros_like(wheels) if case.get("tracks") else wheels, cond, rng, gppm, **({} if tint is None else {"tint": tint}))
    if case.get("tracks") or case.get("shadow"):
        from benchmark import light
        colours = [np.array(cond["crop"][k]["bgr"]) for k in ("stand", "flat")] if cond.get("crop") else [STANDING_BGR, FLAT_BGR]
        if case.get("tracks"):
            light.tracks(img, flat, lines, case["tracks"], colours, seed, gppm, half)
        if case.get("shadow"):
            light.shade(img, flat, colours[0], seed, gppm, half)
    return {"case": case, "cond": cond_name, "seed": seed, "design_mask": design, "observed_mask": observed,
            "damage_mask": dmg, "tramlines": lines, "ground": img, "flat": flat if cond.get("crop") else None, "tufts": tufts, "rng": rng, "gppm": gppm, "half": half}


def outer_edge(case):
    """(cx, cy, r) of the design's largest circular outer edge, as laid out; with no formation in the field, the
    circle that is marked all the same (case["marked"])."""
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


EXTENT_CLEAR_M, EXTENT_BARE = 3.0, 1.4      # an extent runs this far outside the design; on a bare control, at this many times the ring's radius


def extent(case):
    """The outline (n, 2), in ground metres, a person might put round the whole design: the tightest one without hollows that lies EXTENT_CLEAR_M clear
    of every flattened shape. On a control with nothing outside the ring, a circle at EXTENT_BARE times its radius."""
    x, y, r = outer_edge(case)
    if "control" in case["tags"]:
        P = _round(x, y, EXTENT_BARE * r)
    else:
        P = np.concatenate([P for P, v in outlines(case["design"]["shapes"]) if v] or [_round(x, y, r)])
        P = (P[:, None] + _round(0, 0, EXTENT_CLEAR_M)[None]).reshape(-1, 2)
    if case["build"] is not None:
        P = P @ np.array(case["build"], float).T
    P = cv2.convexHull(P.astype(np.float32))[:, 0].astype(float)
    R = np.vstack([P, P[:1]])                                            # a point a metre along it, so that it stays true through a lens
    far = np.r_[0, np.cumsum(np.hypot(*np.diff(R, axis=0).T))]
    return np.stack([np.interp(np.arange(0, far[-1], 1.0), far, R[:, k]) for k in (0, 1)], 1)


def photo(sc, size=PHOTO_SIZE):
    """A camera photo of the scene, the camera, and the marks a person would click on it. With sc["extent"] True the marks also hold an "extent", the
    outline extent() in photo px, held to the photo's edge: nothing else in the photo or the marks changes by it."""
    cond = settings(sc["cond"], sc["seed"])
    rng = sc["rng"]
    cam = camera(cond, rng, size)
    img = _shoot(sc["ground"], lambda u, v: photo_to_ground(cam, u, v), size, cond["ppm"], cond, rng,
                 sc["gppm"], sc["half"], sc["flat"])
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
    if sc.get("extent"):
        u, v = ground_to_photo(cam, *extent(sc["case"]).T)
        marks["extent"] = np.stack([np.clip(u, 0, size[0] - 1), np.clip(v, 0, size[1] - 1)], 1).tolist()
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
    cond = settings(sc["cond"], sc["seed"])
    f = overhead_frame(cond["ppm"], size)
    img = _shoot(sc["ground"], lambda u, v: frame_to_ground(f, u, v), size, cond["ppm"], cond, sc["rng"],
                 sc["gppm"], sc["half"], sc["flat"])
    trams = []
    for k, (p, u) in enumerate(sc["tramlines"]):
        a, b = p - 70 * u, p + 70 * u
        trams.append({"type": "path", "points": [[float(a[0]), float(a[1])], [float(b[0]), float(b[1])]],
                      "width": 0.25, "id": f"tramline{k + 1}"})
    return {"image": img, "frame": f, "tramlines": trams, "size": size}
