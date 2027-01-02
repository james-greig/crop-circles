"""Correct the perspective of each picked photo (vectorisation step 2).

    python3 src/geometry/rectify.py mark             # local page at http://127.0.0.1:8766
    python3 src/geometry/rectify.py mark --holdout   # holdout formations too
    python3 src/geometry/rectify.py solve <formation id>   # solve again from saved marks
    python3 src/geometry/rectify.py status
    python3 src/geometry/rectify.py compare [formation id ...]   # sips against OpenCV, on a Mac; changes nothing

On the page, for the photo picked for a formation (src/geometry/pick.py):
  - click points around the edge of a circle or ring (5 or more, spread all
    the way round; more circles, and both edges of a ring, are better);
  - click two points along one or more tramlines that are parallel on the
    ground (a set); if they are tramlines of the field, laid at the
    sprayer's width, mark the set evenly spaced (key e): most designs' rings
    are nearly concentric, which leaves a tilt across the tramlines that
    only their spacing pins down. Rough clicks are enough: all the field's
    tramlines are found together from the photo (src/geometry/wheeltracks.py),
    each mark is matched to the one it was put on, and the set is checked for
    agreement, with any line that disagrees dropped (see solve_checked).
    Without numpy each mark is snapped by itself instead
    (src/geometry/tramlines.py); result.tramline_finder says which;
  - solve: src/geometry/homography.py finds the correction that makes the
    circles round and the tramlines parallel, and the page shows the
    corrected image, how round the circles came out, and the likely error
    of distances across the design;
  - accept, or reject with a note (sloping ground, design out of view, ...).

Where it can run (numpy and SciPy, the tracing environment), the corrected
image comes from the camera fitted to the snapped wheel tracks themselves
(src/geometry/camera.py, phase 2 of docs/vectoriser-review-2026-12.md): a
lens term plus a homography, the outer ring assumed round for the image (as
the homography solve also assumes), with its numbers, what it could not
measure, its notes and assumptions saved under result.camera, and the scale
the trace uses (result.camera.px_per_m). The homography solve still runs: its
checks are kept, and it is the correction wherever the camera cannot run
(result.camera.why says why). A photo marked with circles but no tramline
gets the field's tramlines found the same way, saved under
result.auto_tramlines and labelled "automark", never written into the marks.

The outer ring's marks need only be rough: its edge is looked for in the
photo (src/geometry/ringedge.py), and where it is found the correction uses
the points where it was seen (the first of result.circles) instead of the
marks, which stay as they were. result.ring says how much of the ring was
seen, how far the marks were off and how firmly the edge was placed, and has
the closed outline used only to say where the formation lies. Where it is not
found, the marks are used and result.ring.why says why.

Saved per formation in data/geometry/rectify/<formation id>.json: the
marks (photo pixels), the lens (result.lens, or none), the correction H
(lens-free photo pixels -> pixels of the corrected image; to_corrected and
to_photo go between the photo and the corrected image) and its quality
figures, and the decision. Only
numbers: the corrected image is derived from the photograph, so it stays in
the private cache (<cache>/rectified/<formation id>.jpg). The scale in
metres is the next step.

That record is a summary, replaced each time. What it leaves out (the wheel
tracks' points, both camera fits whole, what was not measured, how it was all
made) goes into the formation's evidence record, which is never replaced:
src/geometry/evidence.py, once its writing is switched on there.

Photos are read, and the corrected image saved, with macOS sips where there is
one, else with OpenCV (image_tool), which works anywhere. The correction itself
is the same arithmetic either way (warp), and H never depends on the tool: the
ring's edge and the wheel tracks are always read with OpenCV. The two tools have
not been compared on real photos yet (compare, on a Mac), so a Mac's default
stays sips; CC_IMAGE_TOOL=opencv asks for the other.

Exploration formations only unless --holdout is given (docs/analysis.md).
"""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import urllib.parse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "src" / "ingest"))
from geometry import homography as hg  # noqa: E402
from geometry import pick  # noqa: E402
import photo_fetch  # noqa: E402

OUT_DIR = REPO / "data" / "geometry" / "rectify"
IMAGES = photo_fetch.CACHE_ROOT / "rectified"
READ_MAX = 2400        # photos larger than this (longer side) are read downscaled for warping
OUT_MAX = 2000         # longer side of the corrected image, at most
MAX_POINTS = 600
STATUSES = ("solved", "accepted", "rejected")
ID = re.compile(r"^CC-\d{4}-[A-Z]{2}-\d{4}$")


# ---------------------------------------------------------------- images

IMAGE_TOOLS = ("sips", "opencv")
_IMAGE_TOOL = None     # one of them, to insist on it; None: CC_IMAGE_TOOL, else sips where there is one, else OpenCV
JPEG_QUALITY = 90      # the corrected image, as saved


def image_tool():
    """What reads photos and saves the corrected image here (IMAGE_TOOLS)."""
    asked = _IMAGE_TOOL or os.environ.get("CC_IMAGE_TOOL")
    if asked:
        if asked not in IMAGE_TOOLS:
            raise ValueError(f"the image tool is one of {', '.join(IMAGE_TOOLS)}, not {asked!r}")
        return asked
    if shutil.which("sips"):
        return "sips"
    try:
        import cv2  # noqa: F401
    except ImportError:
        raise RuntimeError("no way to read photos here: needs macOS sips, or OpenCV (the tracing environment, "
                           "README.md)") from None
    return "opencv"


def read_image(path, max_side=None, tool=None):
    """(width, height, bytes per pixel, rows of BGR(A) bytes, top row first), as stored: a turn noted in the
    photo's EXIF is not applied. max_side: made this many pixels on its longer side. tool: image_tool()'s."""
    return {"sips": _read_sips, "opencv": _read_opencv}[tool or image_tool()](path, max_side)


def _read_opencv(path, max_side=None):
    import cv2
    img = cv2.imread(str(path), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    if img is None:
        raise ValueError(f"cannot read {path}")
    h, w = img.shape[:2]
    if max_side and max(w, h) != max_side:
        k = max_side / max(w, h)
        w, h = max(1, round(w * k)), max(1, round(h * k))
        img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    data, step = img.tobytes(), 3 * w
    return w, h, 3, [data[y * step:(y + 1) * step] for y in range(h)]


def _read_sips(path, max_side=None):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "x.bmp"
        cmd = ["sips", "-s", "format", "bmp"] + (["-Z", str(max_side)] if max_side else []) + \
              [str(path), "--out", str(out)]
        subprocess.run(cmd, capture_output=True, check=True)
        data = out.read_bytes()
    offset = int.from_bytes(data[10:14], "little")
    w = int.from_bytes(data[18:22], "little", signed=True)
    h = int.from_bytes(data[22:26], "little", signed=True)
    bpp = int.from_bytes(data[28:30], "little") // 8
    if bpp not in (3, 4):
        raise ValueError(f"{bpp * 8}-bit BMP")
    row_len = ((bpp * 8 * w + 31) // 32) * 4
    rows = [data[offset + y * row_len: offset + y * row_len + w * bpp] for y in range(abs(h))]
    if h > 0:
        rows.reverse()
    return w, abs(h), bpp, rows


def write_bmp(path, width, height, rows):
    """24-bit BMP from rows of BGR bytes, top row first."""
    row_len = ((24 * width + 31) // 32) * 4
    pad = b"\x00" * (row_len - 3 * width)
    body = b"".join(bytes(r) + pad for r in reversed(rows))
    header = b"BM" + (54 + len(body)).to_bytes(4, "little") + b"\x00" * 4 + (54).to_bytes(4, "little")
    info = b"".join(v.to_bytes(4, "little", signed=True) for v in (40, width, height)) + \
        (1).to_bytes(2, "little") + (24).to_bytes(2, "little") + b"\x00" * 24
    Path(path).write_bytes(header + info + body)


def write_image(path, width, height, rows, tool=None):
    """Save rows of BGR bytes as the kind of file path's name says: a JPEG (JPEG_QUALITY) or a PNG."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    jpeg = path.suffix.lower() in (".jpg", ".jpeg")
    if not jpeg and path.suffix.lower() != ".png":
        raise ValueError(f"{path.name}: saved as .jpg or .png")
    if (tool or image_tool()) == "opencv":
        import cv2
        import numpy as np
        img = np.frombuffer(b"".join(bytes(r) for r in rows), np.uint8).reshape(height, width, 3)
        # colour kept at full detail (4:4:4): at half detail the crop map reads thin rings wide (docs/benchmark.md)
        how = [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY, cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
               cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444] if jpeg else []
        if not cv2.imwrite(str(path), img, how):
            raise ValueError(f"cannot write {path}")
        return
    how = ["-s", "format", "jpeg", "-s", "formatOptions", str(JPEG_QUALITY)] if jpeg else ["-s", "format", "png"]
    with tempfile.TemporaryDirectory() as tmp:
        bmp = Path(tmp) / "out.bmp"
        write_bmp(bmp, width, height, rows)
        subprocess.run(["sips", *how, str(bmp), "--out", str(path)], capture_output=True, check=True)


def pixels_sha256(width, height, bpp, rows):
    """The hash of an image's decoded pixels: of "<width>x<height>:BGR8:" and then every pixel's blue, green and
    red, row by row from the top (an alpha channel left out). Two readers that decode a photo alike give the same."""
    hsh = hashlib.sha256(f"{width}x{height}:BGR8:".encode())
    for r in rows:
        if bpp == 3:
            hsh.update(bytes(r))
        else:
            line = bytearray(3 * width)
            for ch in range(3):
                line[ch::3] = r[ch::bpp]
            hsh.update(line)
    return hsh.hexdigest()


def photo_size(path, tool=None):
    """(width, height) of a photo, px, as stored."""
    if (tool or image_tool()) == "opencv":
        return _read_opencv(path)[:2]
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)],
                         capture_output=True, text=True).stdout
    width, height = (int(v) for v in re.findall(r"pixel(?:Width|Height): (\d+)", out))
    return width, height


def warp(src, inv, out_w, out_h, scale=1.0, lens=None):
    """Corrected image rows (BGR bytes): each output pixel looks up its photo point through inv, bilinear.

    src is read_image()'s result; scale converts photo pixels to src pixels
    (below 1 when the photo was read downscaled). With a lens (homography.undistort), inv gives
    lens-free points, which are carried back through the lens to the photo's own.
    """
    dist = hg.distort if lens and lens.get("k") else None
    sw, sh, bpp, rows = src
    (a, b, c), (d, e, f), (g, h, i) = inv
    out = []
    for y in range(out_h):
        line = bytearray(3 * out_w)
        yc = y + 0.5
        nx, ny, nw = b * yc + c, e * yc + f, h * yc + i
        for x in range(out_w):
            xc = x + 0.5
            w = g * xc + nw
            if w <= 0:
                continue
            px, py = (a * xc + nx) / w, (d * xc + ny) / w
            if dist:
                q = dist(lens, (px, py))
                if q is None:
                    continue
                px, py = q
            px, py = px * scale - 0.5, py * scale - 0.5
            if px < 0 or py < 0 or px >= sw - 1 or py >= sh - 1:
                continue
            x0, y0 = int(px), int(py)
            fx, fy = px - x0, py - y0
            r0, r1 = rows[y0], rows[y0 + 1]
            k0, k1 = x0 * bpp, x0 * bpp + bpp
            for ch in range(3):
                top = r0[k0 + ch] + (r0[k1 + ch] - r0[k0 + ch]) * fx
                bot = r1[k0 + ch] + (r1[k1 + ch] - r1[k0 + ch]) * fx
                line[3 * x + ch] = int(top + (bot - top) * fy + 0.5)
        out.append(line)
    return out


MARGIN = 0.75          # the corrected image shows the circles' area plus this share of its size each side


def output_frame(h, width, height, circles, lens=None):
    """(T, out_w, out_h): T maps corrected units to pixels of the corrected image.

    Framed on the marked circles, with MARGIN each side (but no further than
    the photo reaches), at a scale that keeps the largest circle as many
    pixels across as it spans in the photo: the correction neither throws
    away the design's detail nor invents it. At most OUT_MAX pixels a side.
    With a lens, h maps lens-free points (homography.undistort); circles stay in photo px.
    """
    circles = [[hg.undistort(lens, p) for p in c] for c in circles]
    pts = [p for c in circles for p in c]
    mu, mv = zip(*[hg.apply(h, p) for p in pts])
    box = [min(mu), min(mv), max(mu), max(mv)]
    bw, bh = box[2] - box[0], box[3] - box[1]
    box = [box[0] - MARGIN * bw, box[1] - MARGIN * bh, box[2] + MARGIN * bw, box[3] + MARGIN * bh]
    cs = [apply_w(h, hg.undistort(lens, p)) for p in [(0, 0), (width, 0), (width, height), (0, height)]]
    if all(w > 0.1 for _, w in cs):          # the photo's own edges, where they are not beyond the horizon
        cu, cv = [p[0] for p, _ in cs], [p[1] for p, _ in cs]
        box = [max(box[0], min(cu)), max(box[1], min(cv)), min(box[2], max(cu)), min(box[3], max(cv))]

    def span(points):
        return max(math.dist(p, q) for p in points for q in points)
    biggest = max(circles, key=lambda c: span([hg.apply(h, p) for p in c]))
    k = span(biggest) / span([hg.apply(h, p) for p in biggest])
    bw, bh = box[2] - box[0], box[3] - box[1]
    k = min(k, OUT_MAX / max(bw, bh))
    t = [[k, 0, -k * box[0]], [0, k, -k * box[1]], [0, 0, 1]]
    return t, max(1, round(bw * k)), max(1, round(bh * k))


def to_corrected(rec, p, h=None):
    """A photo point (px) in the record's corrected image (or through h, which maps the same lens-free
    points): through the lens, where the correction has one, then the homography."""
    res = rec["result"]
    return hg.apply(h or res["H"], hg.undistort(res.get("lens"), p))


def to_photo(rec, q, h=None):
    """A corrected-image point back in the photo (px); None past the lens's reach."""
    res = rec["result"]
    return hg.distort(res.get("lens"), hg.apply(hg.mat_inv(h or res["H"]), q))


def apply_w(h, p):
    x, y = p
    w = h[2][0] * x + h[2][1] * y + h[2][2]
    return hg.apply(h, p), w


def render(photo, h_out, out_w, out_h, width, height, dest, lens=None, tool=None, details=None):
    """Write the corrected image to dest (JPEG). details: a dict to fill with what was read and drawn, and their
    hashes, for the evidence record."""
    tool = tool or image_tool()
    big = max(width, height)
    src = read_image(photo, READ_MAX if big > READ_MAX else None, tool)
    scale = src[0] / width
    rows = warp(src, hg.mat_inv(h_out), out_w, out_h, scale, lens)
    write_image(dest, out_w, out_h, rows, tool)
    if details is not None:
        details["read"] = {"tool": tool, "size_px": [src[0], src[1]], "pixels_sha256": pixels_sha256(*src)}
        details["image"] = {"tool": tool, "size_px": [out_w, out_h], "photo_px_per_px_read": 1 / scale,
                            "pixels_sha256": pixels_sha256(out_w, out_h, 3, rows),
                            "file_sha256": hashlib.sha256(Path(dest).read_bytes()).hexdigest()}


# ---------------------------------------------------------------- records

def record_path(fid):
    return OUT_DIR / f"{fid}.json"


def load(fid):
    p = record_path(fid)
    return json.loads(p.read_text()) if p.exists() else None


def _compact(text):
    """Put innermost number lists on one line: points and matrix rows stay readable."""
    return re.sub(r"\[\s+([-0-9.eE,\s]+?)\s+\]",
                  lambda m: "[" + ", ".join(x.strip() for x in m.group(1).split(",")) + "]", text)


def save(rec):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    record_path(rec["formation_id"]).write_text(_compact(json.dumps(rec, indent=1)) + "\n")


def picked_photo(fid):
    """(photo URL, manifest record) of the photo picked for a formation, or (None, None)."""
    p = pick.read_picks().get(fid)
    if not p or p["verdict"] != "picked":
        return None, None
    return p["photo_url"], photo_fetch.read_manifest().get(p["photo_url"])


LUMA_TABLE_SUM = 3688   # of the JPEG standard's own table of steps for brightness (quality 50)
HIDDEN_QUALITY = 90     # at this JPEG quality or under, and colour kept at half detail, the colour mix is learnt another way (trace.colour_map)


def jpeg_quality(path):
    """About what quality (1-100) a JPEG was saved at, from the steps its brightness is rounded to, by the scale most software uses; None if
    the file is no JPEG. Only its last save can be told."""
    with open(path, "rb") as f:
        if f.read(2) != b"\xff\xd8":
            return None
        while True:
            b = f.read(1)
            while b and b != b"\xff":
                b = f.read(1)
            while b == b"\xff":
                b = f.read(1)
            if not b or b in (b"\xd9", b"\xda"):
                return None
            if b[0] == 1 or 0xD0 <= b[0] <= 0xD8:
                continue
            body = f.read(int.from_bytes(f.read(2), "big") - 2)
            while b[0] == 0xDB and body:
                wide, which = body[0] >> 4, body[0] & 15
                n = 128 if wide else 64
                if which == 0:
                    table = body[1:1 + n]
                    total = sum(table) if not wide else sum(int.from_bytes(table[i:i + 2], "big") for i in range(0, n, 2))
                    k = 100 * total / LUMA_TABLE_SUM
                    return max(1, min(100, round((200 - k) / 2 if k <= 100 else 5000 / k)))
                body = body[1 + n:]


def photo_saved(path, width, height):
    """How the photo's file keeps it: {"colour": "half" where colour has less detail than brightness (wheeltracks.coarse_colour) as the
    corrected image is drawn from it, else "full"; "jpeg_quality"}. A photo read made half as large or less (READ_MAX) has all of colour's
    detail left. None where it cannot be told here."""
    try:
        from geometry import wheeltracks
    except ImportError:                 # needs the tracing environment
        return None
    half = max(width, height) < 2 * READ_MAX and wheeltracks.coarse_colour(path)
    return {"colour": "half" if half else "full", "jpeg_quality": jpeg_quality(path)}


def texture_hidden(rec):
    """Whether the photo a record was made from was saved so that colour looks surer than it is: at half detail, and at HIDDEN_QUALITY or
    under. A record made before this was noted down is asked of its photo, where the very file is in the cache; where it is not, no."""
    said = (rec.get("result") or {}).get("photo_saved")
    if said is None:
        _, m = picked_photo(rec["formation_id"])
        path = photo_fetch.DIR / m["path"] if m and m.get("path") and m.get("sha256") == rec.get("photo_sha256") else None
        said = photo_saved(path, *rec["photo_size"]) if path and path.exists() else None
    return bool(said) and said["colour"] == "half" and (said["jpeg_quality"] or 100) <= HIDDEN_QUALITY


UNKNOWN_MAKER = "unknown"


def clean_made(made, circles, sets):
    """Who or what made each mark, and when, checked against the marks it is about (as given, empty ones too):
    {"circles": per circle, runs of its points in order {"points": how many, "by", "at": [first, last]};
    "tramlines": per set, per line {"by", "at"}}, without the empty ones. at: ISO times, or None where unknown."""
    def who(m, n_times):
        by, at = m.get("by"), m.get("at")
        if not isinstance(by, str) or not by.strip() or len(by) > 200:
            raise ValueError("a mark does not say who or what made it")
        times = [None] if at is None else at if isinstance(at, list) else [at]
        for t in times:
            if t is not None:
                datetime.fromisoformat(str(t).replace("Z", "+00:00"))
        if at is not None and len(times) != n_times:
            raise ValueError("a mark's times are not as expected")
        return {"by": " ".join(by.split()), "at": at}
    out = {"circles": [], "tramlines": []}
    if len(made.get("circles", [])) != len(circles) or len(made.get("tramlines", [])) != len(sets):
        raise ValueError("who made the marks does not match the marks")
    for c, runs in zip(circles, made["circles"]):
        if sum(int(r["points"]) for r in runs) != len(c) or any(int(r["points"]) < 1 for r in runs):
            raise ValueError("who made the marks does not match the marks")
        if c:
            out["circles"].append([dict({"points": int(r["points"])}, **who(r, 2)) for r in runs])
    for g, lines in zip(sets, made["tramlines"]):
        if len(lines) != len(g):
            raise ValueError("who made the marks does not match the marks")
        if g:
            out["tramlines"].append([who(m, 1) for m in lines])
    return out


def made_by(marks):
    """marks["made"], or "unknown" for every mark where they do not say (marks saved before the page kept it)."""
    return marks.get("made") or {
        "circles": [[{"points": len(c), "by": UNKNOWN_MAKER, "at": None}] for c in marks["circles"]],
        "tramlines": [[{"by": UNKNOWN_MAKER, "at": None} for _ in g] for g in marks["tramlines"]]}


def clean_marks(marks, width, height):
    """Validated circles and tramline sets, as lists of [x, y] rounded to 0.1 px. A tramline drawn past the
    photo's edge is cut at the edge (the same line); any other point outside the photo is an error. Who made
    them (clean_made) is kept where they say."""
    def cut(a, b):
        a, b = [float(v) for v in a], [float(v) for v in b]
        if all(-1 <= x <= width + 1 and -1 <= y <= height + 1 for x, y in (a, b)):
            return a, b
        t0, t1 = 0.0, 1.0
        for p, d, top in ((a[0], b[0] - a[0], width), (a[1], b[1] - a[1], height)):
            for q, r in ((-d, p), (d, top - p)):
                if q == 0 and r < 0:
                    return a, b
                if q < 0:
                    t0 = max(t0, r / q)
                elif q > 0:
                    t1 = min(t1, r / q)
        if not t0 < t1:
            return a, b
        return tuple([a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])] for t in (t0, t1))

    def pt(p):
        x, y = float(p[0]), float(p[1])
        if not (math.isfinite(x) and math.isfinite(y)) or not (-1 <= x <= width + 1 and -1 <= y <= height + 1):
            raise ValueError("point outside the photo")
        return [round(x, 1), round(y, 1)]
    circles = [[pt(p) for p in c] for c in marks.get("circles", []) if c]
    sets = marks.get("tramlines", [])
    flags = list(marks.get("even") or []) + [False] * len(sets)
    kept = [(g, bool(e)) for g, e in zip(sets, flags) if g]
    tramlines = [[[pt(p) for p in cut(a, b)] for a, b in g] for g, _ in kept]
    if sum(map(len, circles)) + 2 * sum(map(len, tramlines)) > MAX_POINTS:
        raise ValueError("too many points")
    out = {"circles": circles, "tramlines": tramlines, "even": [e for _, e in kept]}
    if marks.get("made"):
        out["made"] = clean_made(marks["made"], marks.get("circles", []), sets)
    if marks.get("extent"):
        # an outline round the whole design where parts of it lie outside its ring: where the tracer looks
        # (vectorise.vectorise). The correction does not use it
        out["extent"] = [pt(p) for p in marks["extent"]]
        if len(out["extent"]) < 3:
            raise ValueError("an extent needs three points or more")
    return out


# ---------------------------------------------------------------- tramlines

AGREE = 4.0             # a set agrees if its leftover spread and unevenness are within this many times what
                        # the lines' own placing error would give
SPREAD_FLOOR_DEG = 0.1  # ... and never asked to be closer than these
SPACING_FLOOR_PCT = 1.0
MAX_DROPS = 2           # lines that may be dropped from the sets to make them agree
CIRCLE_AGREE = 2.0      # the circles may be left this many times as far out of round as on their own
CIRCLE_FLOOR_PX = 0.5
TRAM_FLOOR_PX = 0.3


GAUGE_TOL = 0.25        # a line whose wheel tracks are this share closer or wider than its set's is not one of them


def _through(r, q):
    """Whether r's line runs through q's tramline: their middles within twice r's half width, across r."""
    (a1, b1), (a2, b2) = r["line"]
    d = (a2 - a1, b2 - b1)
    n = (-d[1] / math.hypot(*d), d[0] / math.hypot(*d))
    (c1, e1), (c2, e2) = q["line"]
    off = ((a1 + a2) / 2 - (c1 + c2) / 2) * n[0] + ((b1 + b2) / 2 - (e1 + e2) / 2) * n[1]
    return abs(off) < 2 * r["half_width_px"]


def _quality(r):
    return r["significance"] / max(r["rms_px"])


def one_per_tramline(snapped):
    """Two marks on one tramline (say, one on each of its wheel tracks) snap to the same line, and the set's
    spacing would count a gap of nothing: keep the better, mark the other not ok. Returns the kept ones."""
    kept = []
    for r in sorted((r for r in snapped if r.get("ok")), key=_quality, reverse=True):
        if any(_through(r, q) for q in kept):
            r["ok"], r["why"] = False, "the same tramline as another mark"
        else:
            kept.append(r)
    return kept


def same_gauge(entries):
    """The tramlines of a set are made by one machine, so their wheel tracks are the same distance apart
    (within 8% on the photos traced so far): with three or more lines, one whose tracks are more than
    GAUGE_TOL closer or wider than the median is something else, and is marked not ok."""
    ok = [e for e in entries if e.get("ok")]
    if len(ok) < 3:
        return
    m = statistics.median(e["half_width_px"] for e in ok)
    for e in ok:
        if abs(e["half_width_px"] / m - 1) > GAUGE_TOL:
            e["ok"], e["why"] = False, (f"its wheel tracks are {2 * e['half_width_px']:.0f} px apart, the set's "
                                        f"others {2 * m:.0f} px: not one of its tramlines")


FIELD_FINDER = True     # the field's tramlines found all together (wheeltracks.py), where numpy and OpenCV are
FIELD_NAME = "whole field"
MARK_OFF = 0.025        # a mark is the found tramline's within this share of the photo's longer side


def field_finder():
    """The whole-field tramline finder, or None where it cannot run or is turned off."""
    if not FIELD_FINDER:
        return None
    try:
        from geometry import wheeltracks
    except ImportError:
        return None
    return wheeltracks


def _off(line, mark):
    """How far, in px, a mark's middle lies off a line."""
    (a1, b1), (a2, b2) = line
    d = (a2 - a1, b2 - b1)
    m = [(p + q) / 2 for p, q in zip(*mark)]
    return abs((m[0] - a1) * d[1] - (m[1] - b1) * d[0]) / math.hypot(*d)


def field_tramlines(photo, width, height, circles, sets, find=True):
    """snap_tramlines by the whole-field finder: every tramline of the field measured from the photo alone, then
    each mark matched to the one it was put on. A mark on no found tramline is reported (ok false) and not used."""
    import cv2
    wt = field_finder()
    img = cv2.imread(str(photo), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)     # as read_image does
    if img is None:
        raise ValueError(f"cannot read {photo}")
    kx, ky = img.shape[1] / width, img.shape[0] / height
    if (kx, ky) != (1.0, 1.0):
        raise ValueError(f"{photo}: {img.shape[1]} x {img.shape[0]} px, recorded as {width} x {height}")
    out = []
    for marked in sets or [[]]:
        got = wt.find(img, circles, marked, coarse=wt.coarse_colour(photo))
        lines = [dict(e, source="found") for e in got["tramlines"]]
        entries = []
        for mark in marked:
            near = min((e for e in lines if e["ok"]), key=lambda e: _off(e["line"], mark), default=None)
            off = _off(near["line"], mark) if near else None
            if near is None or off > MARK_OFF * max(width, height):
                why = got["why"] or "no pair of wheel tracks found at this mark"
                entries.append({"line": [list(p) for p in mark], "source": "marked", "ok": False, "why": why})
            elif near["source"] == "marked":
                entries.append({"line": [list(p) for p in mark], "source": "marked", "ok": False,
                                "why": "the same tramline as another mark"})
            else:
                near.update(source="marked", mark=[list(p) for p in mark], mark_off_px=round(float(off), 1))
                entries.append(near)
        out.append(entries + [e for e in lines if e["source"] == "found" and (find or not e["ok"])])
    return out


def snap_tramlines(photo, width, height, circles, sets, even, find=True, field=None):
    """The wheel tracks of each marked tramline, and the field's other tramlines.

    field: with the whole-field finder (field_tramlines) or, without it, each mark snapped by itself and the
    others of an evenly spaced set looked for from the best of them; None: the finder where it can run.
    Returns per set a list of entries {line, source: marked | found, ...snap figures}; marks that could
    not be snapped come back with ok false and their reason, and are not used."""
    if field is None:
        field = field_finder() is not None
    if field:
        return field_tramlines(photo, width, height, circles, sets, find)
    from geometry import tramlines as tl
    read = READ_MAX if max(width, height) > READ_MAX else None
    w, h, bpp, rows = read_image(photo, read)
    k = w / width
    g = tl.channels(w, h, bpp, rows)
    exclude = tl.formation_area([[(x * k, y * k) for x, y in c] for c in circles])

    def back(r):                        # into photo px
        r = dict(r)
        r["line"] = [[round(x / k, 2), round(y / k, 2)] for x, y in r["line"]]
        if "half_width_px" in r:
            r["half_width_px"] = round(r["half_width_px"] / k, 2)
        if "tracks_px" in r:
            r["tracks_px"] = [[[round(x / k, 2), round(y / k, 2)] for x, y in tr] for tr in r["tracks_px"]]
        return r
    out = []
    for lines, ev in zip(sets, even):
        res = tl.snap_set(g, [[(x * k, y * k) for x, y in ln] for ln in lines], exclude)
        good = one_per_tramline(res)
        entries = [dict(back(r), source="marked") for r in res]
        if find and ev and good:
            for r in tl.find_parallel(g, max(good, key=_quality), exclude):
                if not any(_through(r, q) for q in good):
                    good.append(r)
                    entries.append(dict(back(r), source="found"))
        same_gauge(entries)
        out.append(entries)
    return out


def _badness(result, tols, flags):
    """Per tramline set, the larger of its leftover spread and unevenness over their tolerances."""
    after = result["after"]
    spacing = iter(after.get("tramline_spacing_pct") or [])
    out = []
    for sp, (tol_s, tol_g), flag in zip(after["tramline_spread_deg"], tols, flags):
        b = sp / tol_s
        if flag:
            b = max(b, next(spacing) / tol_g)
        out.append(b)
    return out


def solve_checked(circles, sets, even, width, height, tram_px=None, uses=None):
    """Solve, then check the tramline sets agree with themselves and with the circles; drop what does not.

    sets     tramline sets (photo pixels), even  per set
    tram_px  per set, the typical error of its lines' ends (from the snapping), or None (clicked marks)
    uses     per set, per line, a label to report dropped lines by

    The solve is weighted by how precisely each kind of mark was placed (homography.term_weights).
    A set disagrees when its leftover spread or unevenness is more than AGREE times what that error
    would give; the sets disagree with the circles when, to fit them, the circles are left more than
    CIRCLE_AGREE times as far out of round as they are on their own. Then, at most MAX_DROPS times, the
    line whose removal helps most is dropped (from sets keeping 3 or more); while anything still
    disagrees, a set's even spacing, and then the set itself, is set aside, whichever helps most.
    Returns (result, check, sets, even, weights, tram_px of the sets used)."""
    circles = [c for c in circles if len(c) >= hg.MIN_POINTS]
    sets = [list(g) for g in sets]
    even = list(even) + [False] * (len(sets) - len(even))
    uses = [list(u) for u in uses] if uses else [[f"set {i + 1} line {j + 1}" for j in range(len(g))]
                                                  for i, g in enumerate(sets)]
    alone = hg.solve(circles, [], width, height)
    circle_px = max(CIRCLE_FLOOR_PX, hg.marking_noise_px(circles, alone))
    tram_px = [max(TRAM_FLOOR_PX, t if t is not None else circle_px) for t in (tram_px or [None] * len(sets))]
    steps = []

    def run(sets_, even_):
        idx = [i for i, g in enumerate(sets_) if len(g) >= 2]
        ss = [sets_[i] for i in idx]
        ee = [bool(even_[i]) and len(sets_[i]) >= 3 for i in idx]
        tp = [tram_px[i] for i in idx]
        w = hg.term_weights(circles, ss, circle_px, tp)
        res = hg.solve(circles, ss, width, height, ee, weights=w)
        tols = []
        for g, s_px in zip(ss, tp):
            length = sum(math.dist(p, q) for p, q in g) / len(g)
            o, _ = hg.offsets(g)
            gap = (max(o) - min(o)) / (len(g) - 1)
            tols.append((max(SPREAD_FLOOR_DEG, AGREE * math.degrees(2 * s_px / length)),
                         max(SPACING_FLOOR_PCT, AGREE * 100 * math.sqrt(2) * s_px / max(gap, 1.0))))
        full = [0.0] * len(sets_)
        for i, b in zip(idx, _badness(res, tols, ee)):
            full[i] = b
        circle_bad = hg.marking_noise_px(circles, res) / (CIRCLE_AGREE * circle_px)
        return {"res": res, "bad": full, "circle": circle_bad, "tols": tols, "w": w, "idx": idx,
                "worst": max(full + [circle_bad])}
    cur = run(sets, even)
    drops = 0
    while cur["worst"] > 1 and drops < MAX_DROPS:
        best = None
        for i, g in enumerate(sets):
            if len(g) < 3:
                continue
            for j in range(len(g)):
                trial = [list(x) for x in sets]
                del trial[i][j]
                r = run(trial, even)
                if best is None or r["worst"] < best[0]["worst"]:
                    best = (r, i, j)
        if best is None or best[0]["worst"] >= cur["worst"]:
            break
        cur, i, j = best
        steps.append(f"dropped {uses[i][j]}: the lines agree better without it")
        del sets[i][j]
        del uses[i][j]
        drops += 1
    while cur["worst"] > 1:
        options = []
        for i, g in enumerate(sets):
            if even[i] and len(g) >= 3:
                ev = list(even)
                ev[i] = False
                options.append((run(sets, ev), f"set {i + 1}: even spacing set aside, the lines disagree with it",
                                sets, ev))
            if len(g) >= 2:
                ss = [list(x) for x in sets]
                ss[i] = []
                options.append((run(ss, even), f"set {i + 1}: not used, its lines disagree with the circles",
                                ss, even))
        if not options:
            break
        r, why, ss, ev = min(options, key=lambda o: o[0]["worst"])
        if r["worst"] >= cur["worst"]:
            break
        cur, sets, even = r, ss, ev
        steps.append(why)
    if cur["worst"] > 1:
        status = "disagree"
    elif not steps:
        status = "agree"
    elif any(s.endswith("circles") for s in steps):
        status = "partly used"
    else:
        status = "fixed"
    check = {
        "status": status, "steps": steps,
        "circle_noise_px": round(circle_px, 3), "tramline_noise_px": [round(t, 3) for t in tram_px],
        "tolerance": [{"spread_deg": round(a, 3), "spacing_pct": round(b, 3)} for a, b in cur["tols"]],
        "circles_out_of_round_vs_alone": round(cur["circle"] * CIRCLE_AGREE, 2),
        "used": [list(us) for us, g in zip(uses, sets) if len(g) >= 2],
    }
    return cur["res"], check, sets, even, cur["w"], [tram_px[i] for i in cur["idx"]]


USE_CAMERA = True       # the correction from the camera fitted to the wheel tracks (camera.py), where it can run


def _plain(x):
    """numpy numbers and arrays to plain ones, for the record."""
    return json.loads(json.dumps(x, default=lambda v: v.tolist() if hasattr(v, "tolist") else float(v)))


def camera_correction(circles, snapped, even, width, height, details=None, draws=None):
    """The camera (src/geometry/camera.py) fitted to the snapped wheel tracks: (fit, None) or (None, why).

    fit: lens (homography.undistort's), H_m (lens-free photo px -> ground metres, the outer ring assumed
    round, as the homography solve also assumes), and the record of it: the set used, both fits' numbers,
    what was not measured, the gauges, notes and the assumptions. One set only: the camera takes its
    tracks as parallel, so where several sets were marked it uses the one with the most snapped tramlines
    and says so. details: a dict given the whole solution, used or refused; draws: how many times the points are
    redrawn for the uncertainty (camera.SAMPLES unless said)."""
    try:
        from geometry import camera
    except ImportError:
        return None, "needs numpy and SciPy (the tracing environment, README.md)"
    ok = [[e for e in g if e.get("ok") and e.get("tracks_px")] for g in snapped]
    if not any(ok):
        return None, "no tramline snapped"
    if not circles:
        return None, "no circle marked"
    i = max(range(len(ok)), key=lambda j: len(ok[j]))

    def solve(which):
        ev = bool(even[i]) and len(which) >= 3 if i < len(even) else False
        try:
            sol = camera.solve([ok[i][k]["tracks_px"] for k in which], outermost(circles), width, height, even=ev,
                               samples=draws or camera.SAMPLES)
        except camera.NoCamera as e:
            return ev, None, {}, [str(e)]
        sol["kept"] = [which[k] for k in sol["kept"]]
        return ev, sol, {"set": i + 1, "kept": [k + 1 for k in sol["kept"]]}, camera.doubts(sol)
    which = list(range(len(ok[i])))
    ev, sol, kept, why = solve(which)
    vouched = [k for k in which if ok[i][k].get("source") == "marked"]
    only_marked = None
    if why and 2 <= len(vouched) < len(which):                   # a person's word settles which are tramlines, not where they lie
        again = solve(vouched)
        if not again[3]:
            only_marked, which, (ev, sol, kept, why) = "; ".join(why), vouched, again
    if sol is None:
        return None, "refused: " + "; ".join(why)
    if details is not None:
        details.update(solution=sol, set=i + 1, even_asked=ev)
    if why:
        return {"refused": kept}, "refused: " + "; ".join(why)
    f = sol["ring_assumed"]
    d = camera.describe(sol)
    lens, Hm = camera.lens_and_homography(f)
    notes = list(d["notes"])
    if only_marked:
        notes.append(f"only the tramlines a person marked are used, as with the others found: {only_marked}")
    if len([g for g in ok if g]) > 1:
        notes.append(f"tramline set {i + 1} used; the camera takes one direction of tracks, so the other "
                     f"set(s) checked the homography solve only")
    rec = {"used": True, **kept, "even": sol["even"], "fit_for_image": "ring_assumed",
           "tracks_only": d["tracks_only"], "ring_assumed": d.get("ring_assumed"), "ring_pull": d.get("ring_pull"),
           "gauges_m": d["gauges_m"], "notes": notes,
           "assumptions": sol["assumptions"]}
    return {"lens": lens, "H_m": Hm.tolist(), "record": _plain(rec)}, None


def camera_tramlines(cam, lens, h_out, snapped, own, own_even, own_spacing):
    """(sets, even, spacing) of the tramlines a camera correction used: those the camera was fitted to, then
    what the homography solve kept of any other set (own, own_even, own_spacing: its sets).

    The homography solve's agreement check knows no lens, so on a photo with one it can drop tramlines that
    are there, or all of them. The tracing takes wheel tracks out of the crop by this list: a track left off
    it is drawn as part of the design."""
    i = cam["set"] - 1
    ok = [e for e in snapped[i] if e.get("ok") and e.get("tracks_px")]
    mine = [[tuple(p) for p in ok[k - 1]["line"]] for k in cam["kept"]]
    here = {tuple(map(tuple, e["line"])) for e in snapped[i]}
    sets, even, spacing = [mine], [bool(cam["even"]) and len(mine) >= 3], [None]
    if even[0]:
        flat = [tuple(hg.apply(h_out, hg.undistort(lens, p)) for p in ln) for ln in mine]
        order = hg.offsets(flat)[1]
        spacing = [[list(order), hg.multiples(flat, order)]]
    for g, ev, sp in zip(own, own_even, list(own_spacing or []) + [None] * len(own)):
        if not any(tuple(map(tuple, ln)) in here for ln in g):
            sets.append(g)
            even.append(ev)
            spacing.append(sp)
    return sets, even, spacing if any(spacing) else None


SNAP_RING = True        # the outer ring's marks moved onto the edge the photo shows (ringedge.py), where it is found
SAME_RING = 0.15        # a marked circle whose radius is within this share of the outer ring's is the same ring's


def outermost(circles):
    """The largest of the circles, by how far its points reach."""
    return max(circles, key=lambda c: max(math.dist(p, q) for p in c[::max(1, len(c) // 24)] for q in c))


def snap_ring(path, circles):
    """The outer ring's edge found in the photo, starting from its marks: (record, circles to use).

    The marks are not changed: the record says what was found and how far off they were, and the circles to use
    have the ring's marks (on either of its edges) replaced by the points where its outer edge was seen. Where
    it is not found the marks are used, and the record says why."""
    try:
        import cv2
        import numpy as np
        from geometry import ringedge
    except ImportError:
        return {"found": False, "why": "needs numpy and OpenCV (the tracing environment)"}, circles
    img = cv2.imread(str(path), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)       # as read_image does
    if img is None:
        return {"found": False, "why": "the photo could not be read"}, circles
    marks = outermost(circles)
    if len(marks) < 6:
        return {"found": False, "why": "fewer than 6 marks on the ring"}, circles
    got = ringedge.find(img, marks)
    points = got.pop("points", None)                         # kept as the first of the circles used
    rec = {"found": got.pop("ok"), **got}
    if not rec["found"]:
        return rec, circles
    ring = np.array(rec["outline"])
    c0 = ring.mean(0)
    r0 = float(np.linalg.norm(ring - c0, axis=1).mean())

    def same(c):
        c = np.array(c)
        return (np.linalg.norm(c.mean(0) - c0) < SAME_RING * r0
                and abs(float(np.linalg.norm(c - c.mean(0), axis=1).mean()) / r0 - 1) < SAME_RING)
    return rec, [points] + [c for c in circles if c is not marks and not same(c)]


def used_circles(rec):
    """The circles the correction used: with the outer ring's edge as found in the photo where the record has
    it, else as marked."""
    return (rec.get("result") or {}).get("circles") or rec["marks"]["circles"]


def with_outline(ring, circles):
    return [ring["outline"]] + circles[1:] if ring.get("found") else circles


def formation_circles(rec):
    """The circles as whole closed outlines, for saying where the formation lies (what the tramline finder must
    not read, the picture's frame): the found edge has gaps where nothing showed, and its smooth curve has not.
    Never for measuring: that is used_circles."""
    return with_outline((rec.get("result") or {}).get("ring") or {}, used_circles(rec))


def auto_tramlines(path, circles):
    """Tramline seeds found automatically (src/geometry/automark.py) for a photo marked without any: the
    same every time from the same photo and circles, so a correction made on them can be made again.
    (seeds, None) or (None, why)."""
    try:
        from geometry import automark
    except ImportError:
        return None, "needs numpy and OpenCV (the tracing environment)"
    mk = automark.marks(path, circles)
    if not mk["tramlines"]:
        return None, "none found"
    return mk, None


def camera_tracks(rec, path):
    """The wheel tracks a record's camera was fitted to (also when the fit was refused), as [(points, points)] per tramline in photo px, found
    again from the photo at path (records keep the snapped lines, not the points). None if it used no camera."""
    res = rec["result"]
    cam = res.get("camera") or {}
    if not cam.get("kept"):
        return None
    marks, auto = rec["marks"], res.get("auto_tramlines") or {}
    circles = [c for c in formation_circles(rec) if len(c) >= hg.MIN_POINTS]
    lines, even = marks["tramlines"], marks["even"]
    field = res.get("tramline_finder") == FIELD_NAME                # an older record's own way, to number them alike
    if auto.get("found") and not field:
        lines, even = auto["tramlines"], [True] * len(auto["tramlines"])       # as automark.marks says
    w, h = rec["photo_size"]
    snapped = snap_tramlines(path, w, h, circles, lines, even, field=field)
    ok = [e["tracks_px"] for e in snapped[cam["set"] - 1] if e.get("ok") and e.get("tracks_px")]
    return [tuple(ok[i - 1]) for i in cam["kept"] if i <= len(ok)]


def solve_formation(fid, marks=None, why=None):
    """Solve (from new marks, or the saved ones), render the corrected image, save. Returns the record. why: the
    reason for solving again, for the evidence record (else it says what changed)."""
    url, m = picked_photo(fid)
    if not url or not m or m.get("outcome") != "ok":
        raise ValueError(f"{fid}: no picked photo in the cache")
    width, height = m["width"], m["height"]
    if not width or not height:
        width, height = photo_size(photo_fetch.DIR / m["path"])
    from geometry import evidence
    if evidence.PAUSED:
        return solve_photo(fid, url, m["sha256"], photo_fetch.DIR / m["path"], width, height, marks)
    evidence.allow(fid)                                             # before anything is solved or replaced
    details = {}
    rec = solve_photo(fid, url, m["sha256"], photo_fetch.DIR / m["path"], width, height, marks, details)
    rec["evidence"] = evidence.record_correction(rec, details, why)
    save(rec)
    return rec


def solve_photo(fid, url, sha256, path, width, height, marks=None, details=None, draws=None, image=None):
    """Solve one photo (at path, width x height px) from new marks or the saved ones, render the
    corrected image, save the record. Returns the record. solve_formation finds the photo first;
    the benchmark (src/benchmark/) calls this directly with a synthetic photo.

    details: a dict to fill with what the record leaves out, for the evidence record (evidence.py), the camera's
    points then being redrawn evidence.DRAWS times (or draws); the caller then saves the record, once its evidence is
    written. image: where to put the corrected image; given, the saved record is not read either, so a correction can
    be made again without touching anything."""
    old = (load(fid) if image is None else None) or {}
    steps = []

    def did(step, what, **numbers):
        steps.append(dict({"step": step, "did": what}, **numbers))
    if details is not None and draws is None:
        from geometry import evidence
        draws = evidence.DRAWS
    if marks is None:
        marks = old.get("marks") or {}
    snap = marks.get("snap", True) if isinstance(marks, dict) else True
    marks = clean_marks(marks, width, height)
    did("marks", "rounded to 0.1 px; circles with fewer than "
        f"{hg.MIN_POINTS} points not used", circles=len(marks["circles"]), tramline_sets=len(marks["tramlines"]))
    circles = [c for c in marks["circles"] if len(c) >= hg.MIN_POINTS]
    ring = {"found": False, "why": "turned off"}
    if SNAP_RING and snap and circles:
        ring, circles = snap_ring(path, circles)
    did("outer ring", "its edge as seen in the photo used in place of its marks" if ring["found"]
        else f"its marks used as they are: {ring['why']}")
    area = with_outline(ring, circles)
    auto = None
    lines, even0 = marks["tramlines"], marks["even"]
    by_itself = USE_CAMERA and snap and not lines and circles       # no tramline marked: found, and said so
    field = bool(snap and circles and field_finder())
    if by_itself and field:
        snapped, even0 = snap_tramlines(path, width, height, area, [], [], field=True), [True]
        ok = [e["line"] for e in snapped[0] if e["ok"]]
        auto = {"found": bool(ok), "why": None if ok else "none found", **({"tramlines": [ok]} if ok else {})}
    else:
        if by_itself:
            seeds, why = auto_tramlines(path, area)
            auto = {"found": bool(seeds), "why": why}
            if seeds:
                lines, even0 = clean_marks(dict(marks, tramlines=seeds["tramlines"], even=seeds["even"]),
                                           width, height)["tramlines"], seeds["even"]
                auto["tramlines"] = lines
        if snap and lines and circles:
            snapped = snap_tramlines(path, width, height, area, lines, even0, field=field)
        else:
            snapped = [[{"line": ln, "source": "marked", "ok": True} for ln in g] for g in lines]
    if auto and auto.get("found"):
        snapped = [[dict(e, source="automark" if field or e["source"] == "marked" else e["source"]) for e in g]
                   for g in snapped]
    did("tramlines", ("the whole field's found together, the marks matched to them" if field else
                      "each mark snapped to its wheel tracks by itself" if snap else "the marks used as they are")
        + (" (none was marked)" if auto else ""), used=sum(bool(e.get("ok")) for g in snapped for e in g),
        refused=sum(not e.get("ok") for g in snapped for e in g))
    sets, uses, noise = [], [], []
    for i, entries in enumerate(snapped):
        used = [e for e in entries if e.get("ok")]
        sets.append([[tuple(p) for p in e["line"]] for e in used])
        uses.append([f"set {i + 1} {e['source']} line {j + 1}" for j, e in enumerate(used)])
        rms = sorted(max(e["rms_px"]) for e in used if e.get("rms_px"))
        noise.append(rms[len(rms) // 2] if rms else None)
    result, check, sets, even, weights, tram_px = solve_checked(
        circles, sets, even0, width, height, noise, uses)
    kept = [g for g in sets if len(g) >= 2]
    unc = hg.uncertainty(circles, kept, width, height, result, even=[e for g, e in zip(sets, even) if len(g) >= 2],
                         tram_px=tram_px, weights=weights)
    did("homography solve", "the outer ring assumed round, the tramlines parallel"
        + (" and evenly spaced" if result["after"].get("tramline_spacing_pct") else ""),
        check=check["status"], set_aside=check["steps"])
    fitted = {}
    cam, why = camera_correction(circles, snapped, even0, width, height, fitted, draws) if USE_CAMERA \
        else (None, "turned off (USE_CAMERA)")
    refused = {}
    if why:
        refused, cam = (cam or {}).get("refused") or {}, None
    did("camera", "fitted to the wheel tracks, with and without the outer ring assumed round" if cam or fitted
        else f"not fitted: {why}", **({"refused": why} if fitted and not cam else {}))
    did("correction chosen", "the camera's lens and perspective, the outer ring assumed round: its roundness is put "
        "in, not measured" if cam else "the homography solve's, no lens, the outer ring assumed round: its roundness "
        "is put in, not measured")
    lens = cam["lens"] if cam else None
    h_sol = cam["H_m"] if cam else result["H"]
    t, out_w, out_h = output_frame(h_sol, width, height, area, lens)
    h_out = hg.mat_mul(t, h_sol)
    did("frame", f"the formation and {MARGIN:g} of its size each side, no further than the photo; the largest circle "
        "as many pixels across as in the photo, drawn again at its fitted size", px_per_unit=t[0][0],
        size_px=[out_w, out_h])
    drawn = None if details is None else {}
    render(path, h_out, out_w, out_h, width, height, Path(image) if image else IMAGES / f"{fid}.jpg", lens,
           details=drawn)
    kept_even = [bool(e) and len(g) >= 3 for g, e in zip(sets, even) if len(g) >= 2]
    spacing = result["spacing"]
    if cam:
        camera_rec = dict(cam["record"], px_per_m=t[0][0])
        # the homography solve's own likely distance error, kept for comparison: the camera replaces it
        lens_free = {"projective": result["projective"], "distance_error_pct": unc["distance_error_pct"],
                     "tramlines_kept": sum(map(len, kept))}
        kept, kept_even, spacing = camera_tramlines(cam["record"], lens, h_out, snapped, kept, kept_even,
                                                    spacing)
        ra = camera_rec.get("ring_assumed") or {}
        distance_error_pct = ra.get("scale_sd_pct")
    else:
        camera_rec, lens_free, distance_error_pct = {"used": False, "why": why, **refused}, None, unc["distance_error_pct"]
    rec = {
        "formation_id": fid, "photo_url": url, "photo_sha256": sha256, "photo_size": [width, height],
        "marks": marks,
        "result": {
            "H": [[float(f"{v:.10g}") for v in row] for row in h_out], "out_size": [out_w, out_h],
            "photo_saved": photo_saved(path, width, height),
            "ring": ring, "circles": [[list(p) for p in c] for c in circles] if ring["found"] else None,
            "lens": lens, "camera": camera_rec, "lens_free_solve": lens_free, "auto_tramlines": auto,
            "tramline_finder": FIELD_NAME if field else "one at a time" if snap else None,
            "projective": result["projective"], "constraints": result["constraints"], "spacing": spacing,
            "tramlines": [[[[round(v, 2) for v in p] for p in ln] for ln in g] for g in kept],
            "tramline_even": kept_even,
            "tramline_check": check,
            "snapped": [[{k: v for k, v in e.items() if k != "tracks_px"} for e in g] for g in snapped],  # points: camera.py
            "before": result["before"], "after": result["after"],
            "noise_px": unc["noise_px"], "distance_error_pct": distance_error_pct,
            "solved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        },
        "status": "solved", "note": old.get("note", ""), "reviewed_at": None,
    }
    if details is not None:
        shrunk = drawn["read"]["size_px"] != [width, height]
        did("photo read", f"with {drawn['read']['tool']}" + (f", made {READ_MAX} px on its longer side" if shrunk else ""),
            size_px=drawn["read"]["size_px"])
        did("drawn", "each corrected pixel looked up in the photo through the perspective and the lens, between the four "
            "pixels round it (bilinear); black where there is no photo")
        did("saved", f"as a JPEG, quality {JPEG_QUALITY}, with {drawn['image']['tool']}")
        details.update(path=str(path), snap=bool(snap), snapped=snapped, circles=circles, area=area, H_solve=result["H"],
                       homography={"noise_px": unc["noise_px"], "distance_error_pct": unc["distance_error_pct"],
                                   "weights": weights, "tramline_noise_px": tram_px},
                       camera=dict(fitted, why=why), steps=steps, **drawn)
    if details is None and image is None:
        save(rec)
    return rec


def used_tramlines(rec):
    """(sets, even) of the tramlines the correction used: snapped and found ones where the record has
    them, else the marks as clicked (records solved before snapping)."""
    res = rec.get("result") or {}
    if "tramlines" in res:
        return res["tramlines"], res.get("tramline_even") or [False] * len(res["tramlines"])
    marks = rec["marks"]
    return marks["tramlines"], marks.get("even") or [False] * len(marks["tramlines"])


def outlines(rec, n=96):
    """Each circle used's best-fit circle, drawn back onto the photo: lists of [x, y] in photo pixels."""
    out = []
    for c in used_circles(rec):
        if len(c) < hg.MIN_POINTS:
            continue
        fit = hg.fit_circle([to_corrected(rec, p) for p in c])
        if not fit:
            continue
        cx, cy, r = fit
        pts = [to_photo(rec, (cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)))
               for k in range(n + 1)]
        out.append([[round(v, 1) for v in p] for p in pts if p is not None])
    return out


def decide(fid, status, note=""):
    rec = load(fid)
    if not rec or "result" not in rec:
        raise ValueError(f"{fid}: solve before deciding")
    if status not in ("accepted", "rejected"):
        raise ValueError(status)
    rec["status"], rec["note"] = status, note.replace("\n", " ").strip()
    rec["reviewed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if rec.get("evidence"):
        from geometry import evidence
        evidence.decide(rec["evidence"], "correction", status, rec["note"])
    save(rec)
    return rec


def queue(include_holdout=False):
    """Picked formations not yet accepted or rejected, in the order they were picked."""
    side = pick.splits()
    out = []
    for fid, p in pick.read_picks().items():
        if p["verdict"] != "picked" or side.get(fid) not in pick.allowed_sides(include_holdout):
            continue
        rec = load(fid)
        if rec and rec.get("status") in ("accepted", "rejected"):
            continue
        out.append(fid)
    return out


# ---------------------------------------------------------------- page

PAGE = (Path(__file__).resolve().parent / "rectify_page.html")


MARKER = "a person, on the marking page"


def make_handler(include_holdout, by=MARKER):
    skipped = set()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="text/html; charset=utf-8"):
            if isinstance(body, str):
                body = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _allowed(self, fid):
            return bool(ID.match(fid)) and pick.splits().get(fid) in pick.allowed_sides(include_holdout)

        def do_GET(self):
            u = urllib.parse.urlsplit(self.path)
            q = urllib.parse.parse_qs(u.query)
            if u.path == "/":
                skipped.update(q.get("skip", []))
                todo = [f for f in queue(include_holdout) if f not in skipped]
                fid = q.get("f", [""])[0] or (todo[0] if todo else "")
                if not fid:
                    return self._send(200, "<p style='font:16px sans-serif'>Nothing to correct: pick photos first "
                                           "(<code>python3 src/geometry/pick.py review</code>).</p>")
                if not self._allowed(fid) or picked_photo(fid)[0] is None:
                    return self._send(404, "no picked photo for that formation (or it is in the holdout)",
                                      "text/plain")
                url, m = picked_photo(fid)
                rec = load(fid) or {}
                state = {"fid": fid, "left": len(todo), "photo_url": url, "size": [m["width"], m["height"]],
                         "marks": rec.get("marks") or {"circles": [], "tramlines": [], "even": []},
                         "result": rec.get("result"), "status": rec.get("status"), "note": rec.get("note", ""),
                         "outlines": outlines(rec) if rec.get("result") else [],
                         "holdout": include_holdout, "by": by}
                page = PAGE.read_text().replace("/*STATE*/null", json.dumps(state))
                return self._send(200, page)
            m = re.match(r"^/(photo|rectified)/(CC-\d{4}-[A-Z]{2}-\d{4})(?:\.jpg)?$", u.path)
            if m and self._allowed(m.group(2)):
                kind, fid = m.groups()
                if kind == "photo":
                    _, rec = picked_photo(fid)
                    p = photo_fetch.DIR / rec["path"] if rec and rec.get("path") else None
                else:
                    p = IMAGES / f"{fid}.jpg"
                if p and p.exists():
                    ext = p.suffix.lstrip(".")
                    return self._send(200, p.read_bytes(), pick.TYPES.get(ext, "image/jpeg"))
            return self._send(404, "not found", "text/plain")

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(n).decode() or "{}")
                fid = body.get("formation_id", "")
                if not self._allowed(fid):
                    raise ValueError("unknown formation, or in the holdout")
                if self.path == "/solve":
                    rec = solve_formation(fid, body.get("marks") or {})
                    return self._send(200, json.dumps({"result": rec["result"], "outlines": outlines(rec)}),
                                      "application/json")
                if self.path == "/decide":
                    decide(fid, body.get("status", ""), body.get("note", ""))
                    return self._send(200, json.dumps({"ok": True}), "application/json")
                return self._send(404, "not found", "text/plain")
            except (ValueError, KeyError, TypeError, ZeroDivisionError, RuntimeError,
                    subprocess.CalledProcessError) as e:
                return self._send(400, json.dumps({"error": str(e)}), "application/json")

    return Handler


def serve(include_holdout=False, port=8766, by=MARKER):
    try:
        image_tool()
    except (RuntimeError, ValueError) as e:
        print(e)
        return
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(include_holdout, by))
    print(f"mark at http://127.0.0.1:{port}  ({len(queue(include_holdout))} picked formations to correct; "
          f"Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def status():
    recs = [json.loads(p.read_text()) for p in sorted(OUT_DIR.glob("*.json"))] if OUT_DIR.exists() else []
    by = {}
    for r in recs:
        by[r["status"]] = by.get(r["status"], 0) + 1
    picked = sum(p["verdict"] == "picked" for p in pick.read_picks().values())
    errs = sorted(r["result"]["distance_error_pct"] for r in recs
                  if r["status"] == "accepted" and r["result"].get("distance_error_pct") is not None)
    print(f"picked photos: {picked}; corrections: {len(recs)} {by}")
    if errs:
        print(f"accepted: likely distance error median {errs[len(errs) // 2]}%, worst {errs[-1]}%")


def compare_tools(rec, photo):
    """How far OpenCV's reading of a photo, and the corrected image it leads to, are from sips's: for the photo as
    read, the corrected image as drawn, and as saved, the share of pixels that differ and by how much (grey levels,
    0-255, the largest of the three colours), and how far one picture is shifted against the other (px). Nothing is
    saved. Needs both tools: a Mac, in the tracing environment."""
    import cv2
    import numpy as np
    width, height = rec["photo_size"]
    res = rec["result"]
    out_w, out_h = res["out_size"]
    got = {}

    def array(w, h, bpp, rows):
        return np.frombuffer(b"".join(bytes(r) for r in rows), np.uint8).reshape(h, w, bpp)[..., :3].copy()
    with tempfile.TemporaryDirectory() as tmp:
        for tool in IMAGE_TOOLS:
            src = read_image(photo, READ_MAX if max(width, height) > READ_MAX else None, tool)
            rows = warp(src, hg.mat_inv(res["H"]), out_w, out_h, src[0] / width, res.get("lens"))
            path = Path(tmp) / f"{tool}.jpg"
            write_image(path, out_w, out_h, rows, tool)
            got[tool] = {"photo as read": array(*src), "corrected, as drawn": array(out_w, out_h, 3, rows),
                         "corrected, as saved": cv2.imread(str(path))}
    out = {}
    for stage, a in got["sips"].items():
        b = got["opencv"][stage]
        if a.shape != b.shape:
            out[stage] = {"sizes": [list(a.shape[1::-1]), list(b.shape[1::-1])]}
            continue
        d = np.abs(a.astype(int) - b.astype(int)).max(2)
        shift, _ = cv2.phaseCorrelate(a.mean(2), b.mean(2), cv2.createHanningWindow(a.shape[1::-1], cv2.CV_64F))
        out[stage] = {"same": not d.any(), "differ_pct": round(100 * float((d > 0).mean()), 3),
                      "by_more_than_2_pct": round(100 * float((d > 2).mean()), 3), "mean": round(float(d.mean()), 3),
                      "largest": int(d.max()), "shift_px": [round(float(v), 3) for v in shift]}
    return out


def compare(fids):
    """compare_tools for saved corrections (exploration formations only), printed."""
    if not shutil.which("sips"):
        raise SystemExit("compare needs macOS sips, and OpenCV (the tracing environment): run it on a Mac")
    side = pick.splits()
    for fid in fids or sorted(p.stem for p in OUT_DIR.glob("CC-*.json")):
        rec = load(fid)
        m = photo_fetch.read_manifest().get(rec["photo_url"]) if rec else None
        if side.get(fid) != "explore" or not m or not m.get("path"):
            print(f"{fid}: no saved correction of an exploration formation, or its photo is not in the cache")
            continue
        print(fid)
        for stage, v in compare_tools(rec, photo_fetch.DIR / m["path"]).items():
            print(f"  {stage}: {json.dumps(v)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["mark", "solve", "status", "compare"])
    ap.add_argument("formation_id", nargs="*")
    ap.add_argument("--holdout", action="store_true", help="include holdout formations")
    ap.add_argument("--by", default=MARKER, help="who is marking, saved with each mark (default: %(default)s)")
    ap.add_argument("--why", help="why the photo is solved again, for its evidence record")
    ap.add_argument("--port", type=int, default=8766)
    a = ap.parse_args()
    if a.command == "mark":
        serve(a.holdout, a.port, a.by)
    elif a.command == "solve":
        if len(a.formation_id) != 1:
            ap.error("solve needs a formation id")
        r = solve_formation(a.formation_id[0], why=a.why)["result"]
        print(json.dumps({k: r[k] for k in ("projective", "before", "after", "noise_px", "distance_error_pct")},
                         indent=1))
    elif a.command == "compare":
        compare(a.formation_id)
    else:
        status()


if __name__ == "__main__":
    main()
