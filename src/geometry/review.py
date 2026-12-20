"""Review editor: check and correct a traced formation against its corrected photo.

    ~/research/crop-circles-env/bin/python src/geometry/review.py serve    # http://127.0.0.1:8767
    ~/research/crop-circles-env/bin/python src/geometry/review.py status

Every draft from trace.py is checked here before it counts. The page shows the
corrected photo with the draft on top; shapes can be kept, deleted, moved,
added (paths, circles, rings, arcs, polygons, tramlines), snapped to the edges in
the photo, or outlined from a few clicks with SAM 2 (a segmentation model; Meta's
weights through Hugging Face transformers, fetched once into ~/.cache/huggingface).
The page times the review (active time only: gaps over a minute between actions
are not counted) and counts the edits, so the reviewed traces double as the
reference set the tracer is scored against (docs/vectorisation.md).

Saving keeps the draft; accepting writes the reviewed design to
data/geometry/<id>.json as trace.py accept does. Only exploration formations are
offered unless --holdout is given.

Needs the tracing environment (numpy, OpenCV; torch and transformers for SAM 2),
not just the standard library: see README.md.
"""

import argparse
import json
import math
import re
import statistics
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from geometry import pick, rectify, trace  # noqa: E402
from geometry import shapes as shp  # noqa: E402

try:
    import numpy as np
    import cv2
except ImportError:          # the page needs them; the frame arithmetic and status do not
    np = cv2 = None

ID = re.compile(r"^CC-\d{4}-[A-Z]{2}-\d{4}$")
PAGE = Path(__file__).resolve().parent / "review_page.html"
SAM_MODEL = "facebook/sam2.1-hiera-small"
IDLE_S = 60                  # gaps longer than this between actions are not review time (counted in the page)


# ---------------------------------------------------------------- frames

frame, to_px, to_m, px_per_m = trace.frame, trace.to_px, trace.to_m, trace.px_per_m


# ---------------------------------------------------------------- image

_images = {}
_lock = threading.RLock()


def image(fid, cmap=None):
    """(colour BGR uint8, contrast image, polarity) of the corrected photo, cached. The contrast image is the
    colour mix the tracer learnt for this photo (flattened crop bright: polarity +1), smoothed and scaled to
    unit spread; without one it is brightness, and which way flattened crop goes is unknown (None)."""
    w = tuple((cmap or {}).get("weights_rgb") or ())
    with _lock:
        if (fid, w) not in _images:
            bgr = cv2.imread(str(rectify.IMAGES / f"{fid}.jpg"), cv2.IMREAD_COLOR)
            if bgr is None:
                raise ValueError(f"{fid}: no corrected image")
            f32 = bgr.astype(np.float32)
            if len(w) == 3:
                c, pol = w[0] * f32[..., 2] + w[1] * f32[..., 1] + w[2] * f32[..., 0], 1
            else:
                c, pol = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32), None
            c = cv2.GaussianBlur(c, (0, 0), 1.0)
            c = (c - np.median(c)) / (float(np.std(c)) + 1e-6)
            _images.clear()          # one formation at a time is plenty
            _images[(fid, w)] = (bgr, c.astype(np.float32), pol)
        return _images[(fid, w)]


def sample(img, xs, ys):
    """Bilinear samples of a float image at arrays of x and y."""
    return cv2.remap(img, np.asarray(xs, np.float32), np.asarray(ys, np.float32), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REPLICATE)


# ---------------------------------------------------------------- fitting

def fit_circle(pts):
    """Least-squares circle (cx, cy, r) through points, with points over 2.5 robust sd away dropped twice."""
    p = np.asarray(pts, float)
    for _ in range(3):
        if len(p) < 3:
            return None
        A = np.c_[2 * p[:, 0], 2 * p[:, 1], np.ones(len(p))]
        b = (p ** 2).sum(1)
        try:
            (cx, cy, c), *_ = np.linalg.lstsq(A, b, rcond=None)
        except np.linalg.LinAlgError:
            return None
        r = math.sqrt(max(c + cx * cx + cy * cy, 1e-9))
        res = np.hypot(p[:, 0] - cx, p[:, 1] - cy) - r
        mad = np.median(np.abs(res)) * 1.4826 + 1e-6
        keep = np.abs(res) <= max(2.5 * mad, 0.5)
        if keep.all():
            break
        p = p[keep]
    return float(cx), float(cy), float(r)


def fit_line(pts):
    """Robust total-least-squares line: (point, unit direction)."""
    p = np.asarray(pts, float)
    for _ in range(3):
        if len(p) < 2:
            return None
        c = p.mean(0)
        _, _, vt = np.linalg.svd(p - c)
        d = vt[0]
        n = np.array([-d[1], d[0]])
        res = (p - c) @ n
        mad = np.median(np.abs(res)) * 1.4826 + 1e-6
        keep = np.abs(res) <= max(2.5 * mad, 0.5)
        if keep.all():
            break
        p = p[keep]
    return c, d


def meet(c1, d1, c2, d2):
    """Where two lines meet, or None if they are within 10 degrees of parallel."""
    den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < math.sin(math.radians(10)):
        return None
    t = ((c2[0] - c1[0]) * d2[1] - (c2[1] - c1[1]) * d2[0]) / den
    return c1 + t * d1


# ---------------------------------------------------------------- snapping

def edge_on_rays(img, origin_xy, dirs, lo, hi, expect):
    """Along each ray from origin points in unit directions, the offset in [lo, hi] where the contrast image
    changes fastest the expected way (+1 rising, -1 falling; None: whichever way is stronger over all the
    rays). Rays whose best is under 40% of the typical ray's are dropped (nothing there to snap to)."""
    offs = np.arange(lo, hi + 0.25, 0.25)
    ox, oy = origin_xy
    xs = ox[:, None] + dirs[:, 0:1] * offs[None, :]
    ys = oy[:, None] + dirs[:, 1:2] * offs[None, :]
    d = np.gradient(sample(img, xs, ys), 0.25, axis=1)
    if expect is None:
        expect = 1 if np.median(d.max(1)) >= np.median((-d).max(1)) else -1
    d = expect * d
    best = d.max(1)
    keep = best >= max(0.4 * float(np.median(best)), 1e-3)
    o = offs[d.argmax(1)]
    return np.c_[ox + dirs[:, 0] * o, oy + dirs[:, 1] * o][keep]


def snap_radius(img, cx, cy, r, angles, reach, expect):
    dirs = np.c_[np.cos(angles), np.sin(angles)]
    origin = (np.full(len(angles), cx), np.full(len(angles), cy))
    return edge_on_rays(img, origin, dirs, max(r - reach, 1.0), r + reach, expect)


def ridge_centre(img, pts, normal, half_w, reach, pol):
    """For profiles across a path at pts, the offset where a band of the path's width differs most from its
    sides: brighter in the contrast image (pol +1), or whichever way the path is overall (pol None)."""
    offs = np.arange(-reach, reach + 0.25, 0.25)
    span = np.arange(-(half_w + 3), half_w + 3.25, 0.5)
    best = []
    for sign in ((pol,) if pol else (1, -1)):
        rows = []
        for p in pts:
            xs = p[0] + normal[0] * (offs[:, None] + span[None, :])
            ys = p[1] + normal[1] * (offs[:, None] + span[None, :])
            v = sample(img, xs, ys)
            inside = np.abs(span) <= half_w
            resp = sign * (v[:, inside].mean(1) - v[:, ~inside].mean(1))
            rows.append((offs[resp.argmax()], resp.max()))
        best.append(rows)
    rows = max(best, key=lambda rr: sum(x[1] for x in rr))
    return [(p + normal * o) for p, (o, val) in zip(pts, rows) if val > 0]


def snap(fid, f, s, cmap=None):
    """The shape moved onto the edges (or, for a path, the band) nearest it in the photo; design metres in
    and out. Angles and ends are kept; only positions, radii and corners move. An edge is only taken where
    the crop changes the way the shape says it does (flattened inside a flattened area, standing outside)."""
    _, img, pol = image(fid, cmap)
    out_way = None if pol is None else (-pol if s.get("fill", "flat") == "flat" else pol)   # crossing outwards
    k = px_per_m(f)
    reach = max(4.0, 0.5 * k)          # half a metre either way, at least 4 px
    t = s["type"]
    out = dict(s)
    if t in ("circle", "ring", "arc"):
        cx, cy = to_px(f, (s["cx"], s["cy"]))
        if t == "arc":
            sw = shp.sweep(s)
            a = np.radians(s["a0"] + np.linspace(0, sw, max(12, int(sw))))
        else:
            a = np.radians(np.arange(0, 360, 1.0))
        a_px = -a                       # y is down in the photo
        radii = [("r", s["r"])] if t == "circle" else [("r_in", s["r_in"]), ("r_out", s["r_out"])]
        if t != "circle" and s["r_in"] == 0:
            radii = radii[1:]
        fits = []
        for name, r in radii:
            rr = r * k
            lim = reach if len(radii) == 1 else min(reach, (s["r_out"] - s["r_in"]) * k / 2)
            way = out_way if name != "r_in" or out_way is None else -out_way
            pts = snap_radius(img, cx, cy, rr, a_px, lim, way)
            c = fit_circle(pts) if len(pts) >= 8 else None
            fits.append((name, c, len(pts), pts))
        good = [x for x in fits if x[1] is not None]
        if not good:
            return out
        if t == "arc" and sw < 300:
            # a partial arc pins its centre poorly: keep the centre, move the radii
            for name, c, n, pts in good:
                out[name] = round(float(np.median(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy))) / k, 3)
            return out
        ncx = sum(c[0] * n for _, c, n, _ in good) / sum(n for *_, n, _ in good)
        ncy = sum(c[1] * n for _, c, n, _ in good) / sum(n for *_, n, _ in good)
        out["cx"], out["cy"] = to_m(f, (ncx, ncy))
        for name, c, n, pts in good:
            out[name] = round(float(np.median(np.hypot(pts[:, 0] - ncx, pts[:, 1] - ncy))) / k, 3)
        if t != "circle" and out["r_in"] >= out["r_out"]:
            return dict(s)
        return out
    if t == "path":
        pts = [np.array(to_px(f, p)) for p in s["points"]]
        new = []
        for a, b in zip(pts, pts[1:]):
            L = float(np.linalg.norm(b - a))
            if L < 4:
                new.append((a, b, None))
                continue
            d = (b - a) / L
            n = np.array([-d[1], d[0]])
            ts = np.arange(0.05 * L, 0.95 * L, 2.0)
            centres = ridge_centre(img, [a + d * u for u in ts], n, max(1.0, s["width"] * k / 2), reach, pol)
            line = fit_line(centres) if len(centres) >= 4 else None
            new.append((a, b, line))
        ends = []
        for i, (a, b, line) in enumerate(new):
            if line is None:
                ends.append((a, b))
                continue
            c, d = line
            ends.append((c + d * ((a - c) @ d), c + d * ((b - c) @ d)))
        corners = [ends[0][0]]
        for (a0, b0), (a1, b1), (_, _, l0), (_, _, l1) in zip(ends, ends[1:], new, new[1:]):
            m = meet(l0[0], l0[1], l1[0], l1[1]) if l0 is not None and l1 is not None else None
            corners.append(m if m is not None else (b0 + a1) / 2)
        corners.append(ends[-1][1])
        out["points"] = [to_m(f, tuple(q)) for q in corners]
        return out
    if t == "polygon":
        pts = [np.array(to_px(f, p)) for p in s["points"]]
        mids = s.get("mids") or [None] * len(pts)
        ring_px = np.array([to_px(f, q) for q in shp.outline(s, 0.1)], np.float32).reshape(-1, 1, 2)
        lines = []
        for i, a in enumerate(pts):
            b = pts[(i + 1) % len(pts)]
            L = float(np.linalg.norm(b - a))
            if mids[i] is not None or L < 6:
                lines.append(None)
                continue
            d = (b - a) / L
            n = np.array([-d[1], d[0]])
            mid = a + d * L / 2
            if cv2.pointPolygonTest(ring_px, (float(mid[0] + 2 * n[0]), float(mid[1] + 2 * n[1])), False) > 0:
                n = -n                      # outwards
            ts = np.arange(0.2 * L, 0.8 * L, 1.0)
            origin = (np.array([a[0] + d[0] * u - n[0] * reach for u in ts]),
                      np.array([a[1] + d[1] * u - n[1] * reach for u in ts]))
            e = edge_on_rays(img, origin, np.tile(n, (len(ts), 1)), 0.0, 2 * reach, out_way)
            lines.append(fit_line(e) if len(e) >= 4 else None)
        new = []
        for i, p in enumerate(pts):
            prev, cur = lines[i - 1], lines[i]
            m = meet(prev[0], prev[1], cur[0], cur[1]) if prev is not None and cur is not None else None
            if m is None:
                q = p
                for ln in (prev, cur):
                    if ln is not None:
                        c, d = ln
                        q = c + d * ((q - c) @ d)
                m = q
            new.append(m)
        out["points"] = [to_m(f, tuple(q)) for q in new]
        if s.get("mids"):
            # a curved edge keeps its bulge relative to its (moved) ends
            out["mids"] = []
            for i, mid in enumerate(mids):
                if mid is None:
                    out["mids"].append(None)
                    continue
                o0, o1 = s["points"][i], s["points"][(i + 1) % len(pts)]
                n0, n1 = out["points"][i], out["points"][(i + 1) % len(pts)]
                out["mids"].append([round(mid[0] + ((n0[0] - o0[0]) + (n1[0] - o1[0])) / 2, 3),
                                    round(mid[1] + ((n0[1] - o0[1]) + (n1[1] - o1[1])) / 2, 3)])
        return out
    return out


# ---------------------------------------------------------------- SAM 2

_sam = {}


def sam_available():
    try:
        import torch  # noqa: F401
        import transformers  # noqa: F401
        return True
    except ImportError:
        return False


def _sam_model():
    if "model" not in _sam:
        import torch
        from transformers import Sam2Model, Sam2Processor
        dev = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
        _sam["dev"] = dev
        _sam["model"] = Sam2Model.from_pretrained(SAM_MODEL).to(dev).eval()
        _sam["proc"] = Sam2Processor.from_pretrained(SAM_MODEL)
    return _sam["model"], _sam["proc"], _sam["dev"]


def _sam_predict(key, pil, clicks, offset=(0, 0)):
    """Masks and scores for clicks on one image (the whole photo or a crop of it), its embedding cached."""
    import torch
    model, proc, dev = _sam_model()
    if key not in _sam["emb"]:
        inp = proc(images=pil, return_tensors="pt").to(dev)
        with torch.no_grad():
            _sam["emb"][key] = (model.get_image_embeddings(inp["pixel_values"]), inp["original_sizes"])
    emb, sizes = _sam["emb"][key]
    pts = [[[float(c[0]) - offset[0], float(c[1]) - offset[1]] for c in clicks]]
    labels = [[int(c[2]) for c in clicks]]
    inp = proc(images=pil, input_points=[pts], input_labels=[labels], return_tensors="pt").to(dev)
    with torch.no_grad():
        out = model(input_points=inp["input_points"], input_labels=inp["input_labels"],
                    image_embeddings=emb, multimask_output=len(clicks) == 1)
    masks = proc.post_process_masks(out.pred_masks.cpu(), sizes)[0][0].numpy()
    scores = out.iou_scores.cpu().numpy().reshape(-1)
    # one click is ambiguous (a part, the whole, the whole and its surroundings): take the best-scored of
    # the smaller two, as a reviewer clicking inside an area means that area
    k = int(scores[:2].argmax()) if len(clicks) == 1 and len(scores) >= 2 else int(scores.argmax())
    return masks[k].astype(bool), float(scores[k])


def sam_mask(fid, clicks):
    """SAM 2's mask (bool array, photo size) for clicks [[x, y, 1 inside or 0 outside], ...] in photo pixels.

    Several inside clicks (two arms of a C cut by a tramline) are each outlined with all the outside clicks,
    and the outlines joined: given them together SAM tends to fill in what lies between them."""
    inside = [c for c in clicks if int(c[2]) == 1]
    outside = [c for c in clicks if int(c[2]) != 1]
    if len(inside) <= 1:
        return _sam_mask_one(fid, clicks)
    mask, score = None, 1.0
    for c in inside:
        m, s = _sam_mask_one(fid, [c] + outside)
        mask = m if mask is None else mask | m
        score = min(score, s)
    return mask, score


def _sam_mask_one(fid, clicks):
    """SAM sees an image at 1024 px, so on the whole photo thin parts blur away. When the first mask is small,
    it is made again from a close-up: a square crop around it (and the clicks) twice its size."""
    from PIL import Image
    _sam_model()
    with _lock:
        if _sam.get("fid") != fid:
            bgr = image(fid)[0]
            _sam.update(fid=fid, rgb=cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), emb={})
            _sam["pil"] = Image.fromarray(_sam["rgb"])
        rgb = _sam["rgb"]
        h, w = rgb.shape[:2]
        mask, score = _sam_predict("whole", _sam["pil"], clicks)
        ys, xs = np.nonzero(mask)
        if not len(xs):
            return mask, score
        cx_ = [c[0] for c in clicks] + [xs.min(), xs.max()]
        cy_ = [c[1] for c in clicks] + [ys.min(), ys.max()]
        side = 2 * max(max(cx_) - min(cx_), max(cy_) - min(cy_), 64)
        if side >= 0.7 * max(w, h):
            return mask, score
        side = int(min(side, w, h))
        x0 = int(min(max((min(cx_) + max(cx_)) / 2 - side / 2, 0), w - side))
        y0 = int(min(max((min(cy_) + max(cy_)) / 2 - side / 2, 0), h - side))
        crop = Image.fromarray(np.ascontiguousarray(rgb[y0:y0 + side, x0:x0 + side]))
        sub, sub_score = _sam_predict((x0, y0, side), crop, clicks, (x0, y0))
        full = np.zeros_like(mask)
        full[y0:y0 + side, x0:x0 + side] = sub
        return full, sub_score


def mask_shapes(f, mask, fill, min_area_m2=1.0):
    """A mask as design shapes: its outline (a circle when one fits it within 1%, else a polygon) and its holes,
    each the other fill."""
    k = px_per_m(f)
    m = mask.astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    contours, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if not contours:
        return []
    out = []
    other = "standing" if fill == "flat" else "flat"
    for i, c in enumerate(contours):
        area = cv2.contourArea(c)
        if area < min_area_m2 * k * k:
            continue
        is_hole = hier[0][i][3] >= 0
        out.append(contour_shape(f, c[:, 0, :].astype(float), other if is_hole else fill))
    out.sort(key=lambda s: s["fill"] != fill)          # the outline first, then what is cut out of it
    return out


def contour_shape(f, pts, fill):
    k = px_per_m(f)
    c = fit_circle(pts)
    if c is not None:
        cx, cy, r = c
        rms = float(np.sqrt(np.mean((np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r) ** 2)))
        if rms <= max(0.8, 0.01 * r) and r >= 0.5 * k:
            x, y = to_m(f, (cx, cy))
            return {"type": "circle", "cx": x, "cy": y, "r": round(r / k, 3), "fill": fill}
    poly = cv2.approxPolyDP(pts.astype(np.float32).reshape(-1, 1, 2), max(1.0, 0.08 * k), True)[:, 0, :]
    return {"type": "polygon", "points": [to_m(f, tuple(q)) for q in poly], "fill": fill}


# ---------------------------------------------------------------- records

def queue(include_holdout=False):
    """Drafts not yet accepted or rejected, oldest first."""
    side = pick.splits()
    out = []
    for p in sorted(trace.DRAFTS.glob("*.json")) if trace.DRAFTS.exists() else []:
        d = json.loads(p.read_text())
        if d.get("status") == "draft" and side.get(d["formation_id"]) in pick.allowed_sides(include_holdout):
            out.append((d.get("traced_at", ""), d["formation_id"]))
    return [fid for _, fid in sorted(out)]


def save(fid, design, review, status="draft", note=""):
    """Store the edited design in the draft; on accept or reject, decide as trace.py does."""
    d = trace.load_draft(fid)
    if not d:
        raise ValueError(f"{fid}: no draft")
    design = dict(design, formation_id=fid)
    shp.validate(design)
    for t in design.get("tramlines", []):
        if t.get("type") != "path" or len(t.get("points", [])) < 2:
            raise ValueError("a tramline is a path with two points")
    prev = d.get("review") or {}
    edits = dict(prev.get("edits") or {})
    for kind, n in (review.get("edits") or {}).items():
        edits[kind] = edits.get(kind, 0) + int(n)
    d["design"] = design
    d["review"] = {"seconds": round(float(prev.get("seconds", 0)) + float(review.get("seconds", 0)), 1),
                   "sessions": int(prev.get("sessions", 0)) + 1, "edits": edits,
                   "saved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    src = dict(design.get("source") or {})
    if sum(edits.values()):
        src["edited_in"] = "src/geometry/review.py"
    src["review_seconds"] = d["review"]["seconds"]
    d["design"]["source"] = src
    trace.save_draft(d)
    if status in ("accepted", "rejected"):
        trace.decide(fid, status, note)
    return trace.load_draft(fid)


# ---------------------------------------------------------------- page

def make_handler(include_holdout):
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
                    return self._send(200, "<p style='font:16px sans-serif'>Nothing to review: trace formations "
                                           "first (<code>python3 src/geometry/trace.py trace &lt;id&gt;</code>).</p>")
                d = trace.load_draft(fid) if self._allowed(fid) else None
                if not d or not (rectify.IMAGES / f"{fid}.jpg").exists():
                    return self._send(404, "no draft and corrected photo for that formation (or it is in the "
                                           "holdout)", "text/plain")
                bgr = image(fid)[0]
                state = {"fid": fid, "left": len(todo), "design": d["design"], "frame": frame(d),
                         "size": [bgr.shape[1], bgr.shape[0]], "status": d.get("status"),
                         "note": d.get("note", ""), "review": d.get("review") or {}, "idle_s": IDLE_S,
                         "sam": sam_available(), "holdout": include_holdout}
                page = PAGE.read_text().replace("/*STATE*/null", json.dumps(state))
                return self._send(200, page)
            m = re.match(r"^/image/(CC-\d{4}-[A-Z]{2}-\d{4})\.jpg$", u.path)
            if m and self._allowed(m.group(1)):
                p = rectify.IMAGES / f"{m.group(1)}.jpg"
                if p.exists():
                    return self._send(200, p.read_bytes(), "image/jpeg")
            return self._send(404, "not found", "text/plain")

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(n).decode() or "{}")
                fid = body.get("formation_id", "")
                if not self._allowed(fid):
                    raise ValueError("unknown formation, or in the holdout")
                d = trace.load_draft(fid)
                if not d:
                    raise ValueError(f"{fid}: no draft")
                f = frame(d)
                if self.path == "/snap":
                    shape = snap(fid, f, body["shape"], d["work"].get("colour_map"))
                    return self._send(200, json.dumps({"shape": shape}), "application/json")
                if self.path == "/segment":
                    if not sam_available():
                        raise ValueError("SAM 2 needs torch and transformers (the tracing environment)")
                    mask, score = sam_mask(fid, body["clicks"])
                    return self._send(200, json.dumps({"shapes": mask_shapes(f, mask, body.get("fill", "flat")),
                                                       "score": round(score, 3)}), "application/json")
                if self.path == "/save":
                    saved = save(fid, body["design"], body.get("review") or {}, body.get("status", "draft"),
                                 body.get("note", ""))
                    return self._send(200, json.dumps({"ok": True, "status": saved["status"],
                                                       "review": saved.get("review")}), "application/json")
                return self._send(404, "not found", "text/plain")
            except (ValueError, KeyError, TypeError, ZeroDivisionError) as e:
                return self._send(400, json.dumps({"error": str(e)}), "application/json")

    return Handler


def serve(include_holdout=False, port=8767):
    if np is None:
        print("the review editor needs numpy and OpenCV: run it with the tracing environment's python "
              "(README.md, 'Tracing environment')")
        return
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(include_holdout))
    print(f"review at http://127.0.0.1:{port}  ({len(queue(include_holdout))} drafts to review; "
          f"SAM 2 {'on' if sam_available() else 'off: torch or transformers missing'}; Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def status():
    drafts = [json.loads(p.read_text()) for p in sorted(trace.DRAFTS.glob("*.json"))] if trace.DRAFTS.exists() else []
    by = {}
    for d in drafts:
        by[d["status"]] = by.get(d["status"], 0) + 1
    secs = [d["review"]["seconds"] for d in drafts if d.get("status") == "accepted" and d.get("review")]
    print(f"traces: {len(drafts)} {by}")
    if secs:
        print(f"accepted after review: median {statistics.median(secs) / 60:.1f} min, total {sum(secs) / 3600:.1f} h")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["serve", "status"])
    ap.add_argument("--port", type=int, default=8767)
    ap.add_argument("--holdout", action="store_true", help="offer holdout formations too")
    a = ap.parse_args()
    if a.command == "serve":
        serve(a.holdout, a.port)
    else:
        status()


if __name__ == "__main__":
    main()
