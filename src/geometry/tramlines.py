"""Tramlines for perspective correction: snap a roughly marked tramline to the middle of its wheel tracks.

A tramline is a pair of wheel tracks, about 2 m apart, left by the sprayer.
Marked by hand it is placed to a few pixels and a degree or so; the
correction needs it to a fraction of a pixel, because even spacing across a
set of tramlines is what pins down the tilt that rings and parallel lines
leave open. So each marked line is snapped to the photo:

1. a coarse search over angle (within ANGLE_DEG), shift (within SHIFT_PX)
   and half-width of the pair (HALF_WIDTH_PX), for the line along which two
   parallel tracks show most strongly, either lighter or darker than the
   crop on each side (the score is the weaker track's mean contrast, so one
   strong edge alone does not pass). Tracks may differ from the crop in
   brightness or only in colour (tan soil in green wheat is about as bright
   as the wheat), so the search runs on brightness and on two colour
   contrasts, and keeps the one where the pair stands furthest above that
   channel's own texture (drill rows, shadows);
2. each track then fitted on its own as a straight line, from where it
   peaks in each cross-section, with outliers dropped (the two tracks may
   converge a little in an oblique photo, so they are not forced parallel);
3. the tramline is the line midway between the two.

Only the field is read: points inside the formation (the marked circles,
enlarged a little) are skipped, so a design path cannot pass for a track.
A line is snapped only where both tracks are found along enough of it;
otherwise the result says so and the mark is left as clicked.

Standard library only.
"""

import math

VERSION = 1            # raised whenever the same photo and marks could give different lines (evidence.py keeps it)
ANGLE_DEG = 3.0        # coarse search: angle either side of the marked line
ANGLE_STEP = 0.25
SHIFT_PX = 30          # how far the middle of the pair may be from the marked line
HALF_WIDTH_PX = (3, 25)
STEP_PX = 3            # spacing of cross-sections along the line
BOX = 5                # a sample's contrast is against the mean of this many pixels each side of it
CLIP = (-10.0, 25.0)   # contrast clipped, so a few strong features (a post, a shadow) cannot carry a line
TRACK_WINDOW = 4.0     # refine: a track is looked for this far either side of where the coarse search put it
MIN_SUPPORT = 0.3      # share of cross-sections in which each track must be found
MIN_POINTS = 20
MIN_SIGNIFICANCE = 4.0 # the pair must stand this far above the channel's own texture
MAX_RMS_PX = 2.5       # nor may a track scatter more than this about its line (a few px of bow, from the
                       # lens or the lie of the land, is allowed for)
OUTSIDE = 1.08         # the formation, as the marked circles enlarged by this, is not read


def gray(width, height, bpp, rows):
    """Brightness rows (0-255 floats) from BGR(A) rows as rectify.read_image gives them."""
    return [[(r[i] + r[i + 1] + r[i + 2]) / 3 for i in range(0, width * bpp, bpp)] for r in rows]


def channels(width, height, bpp, rows):
    """The channels tracks are looked for in: brightness, green less red, and excess green (2G - R - B)."""
    out = {"brightness": [], "green-red": [], "excess green": []}
    for r in rows:
        a, b, c = [], [], []
        for i in range(0, width * bpp, bpp):
            bl, gr, rd = r[i], r[i + 1], r[i + 2]
            a.append((bl + gr + rd) / 3)
            b.append(float(gr - rd))
            c.append(float(2 * gr - rd - bl))
        out["brightness"].append(a)
        out["green-red"].append(b)
        out["excess green"].append(c)
    return out


def _bilinear(g, w, h, x, y):
    if not (0 <= x < w - 1 and 0 <= y < h - 1):
        return None
    x0, y0 = int(x), int(y)
    fx, fy = x - x0, y - y0
    r0, r1 = g[y0], g[y0 + 1]
    return (r0[x0] * (1 - fx) + r0[x0 + 1] * fx) * (1 - fy) + (r1[x0] * (1 - fx) + r1[x0 + 1] * fx) * fy


def _inside(poly, x, y):
    c = False
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def formation_area(circles, factor=OUTSIDE):
    """The largest marked circle as a polygon, enlarged about its centre: the part of the photo not to read."""
    if not circles:
        return None
    big = max(circles, key=lambda c: abs(sum(c[i][0] * c[(i + 1) % len(c)][1] - c[(i + 1) % len(c)][0] * c[i][1]
                                             for i in range(len(c)))))
    cx = sum(p[0] for p in big) / len(big)
    cy = sum(p[1] for p in big) / len(big)
    pts = sorted(big, key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
    return [(cx + (p[0] - cx) * factor, cy + (p[1] - cy) * factor) for p in pts]


def _span(p, u, w, h, margin):
    """Range of t for which p + u t lies inside the photo, less a margin."""
    lo, hi = -1e9, 1e9
    for pc, uc, size in ((p[0], u[0], w), (p[1], u[1], h)):
        if abs(uc) < 1e-12:
            if not (margin <= pc <= size - 1 - margin):
                return None
            continue
        a, b = (margin - pc) / uc, (size - 1 - margin - pc) / uc
        lo, hi = max(lo, min(a, b)), min(hi, max(a, b))
    return (lo, hi) if hi > lo else None


def _profiles(g, w, h, p, u, reach, exclude, step):
    """Cross-sections of the photo along the line p + u t: (t, values at offsets -reach..reach), field only."""
    n = (-u[1], u[0])
    span = _span(p, u, w, h, 1)
    if not span:
        return []
    out = []
    t = span[0]
    while t <= span[1]:
        bx, by = p[0] + u[0] * t, p[1] + u[1] * t
        ends = ((bx - n[0] * reach, by - n[1] * reach), (bx + n[0] * reach, by + n[1] * reach))
        inside = all(0 <= x <= w - 1.5 and 0 <= y <= h - 1.5 for x, y in ends)
        if inside and (exclude is None or not _inside(exclude, bx, by)):
            row = []
            for k in range(-reach, reach + 1):
                x, y = bx + n[0] * k, by + n[1] * k
                row.append(g[int(y + 0.5)][int(x + 0.5)])
            out.append((t, row))
        t += step
    return out


def _contrast(row, box=BOX):
    """How far each value stands above (pos) and below (neg) the means of the box values on each side of
    it, own pixel and neighbours left out: the lesser of the two sides, so that the crop beside a dark
    track (one side dark, the other not) does not read as a light line of its own."""
    n = len(row)
    pos, neg = [0.0] * n, [0.0] * n
    for k in range(box + 1, n - box - 1):
        left = sum(row[k - box - 1:k - 1]) / box
        right = sum(row[k + 2:k + box + 2]) / box
        v = row[k]
        pos[k] = min(v - left, v - right)
        neg[k] = min(left - v, right - v)
    return pos, neg


def _mad(v):
    m = sorted(v)[len(v) // 2]
    return sorted(abs(x - m) for x in v)[len(v) // 2]


def _coarse(g, w, h, p0, u0, exclude, hw_range=HALF_WIDTH_PX, signs=(1, -1)):
    """Best (significance, score, angle, shift, half-width, sign) over the coarse grid.

    The score is the weaker track's mean clipped contrast; its significance is the score over the
    spread of the mean contrast across all offsets (the channel's own texture along the line)."""
    lo_hw, hi_hw = hw_range
    reach = SHIFT_PX + hi_hw + BOX + 3
    best = None
    a0 = math.atan2(u0[1], u0[0])
    steps = int(round(ANGLE_DEG / ANGLE_STEP))
    for i in range(-steps, steps + 1):
        a = a0 + math.radians(i * ANGLE_STEP)
        u = (math.cos(a), math.sin(a))
        rows = _profiles(g, w, h, p0, u, reach, exclude, STEP_PX)
        if len(rows) < MIN_POINTS:
            continue
        m = len(rows[0][1])
        pos, neg = [0.0] * m, [0.0] * m
        for _, row in rows:
            cp, cn = _contrast(row)
            for k in range(m):
                pos[k] += min(max(cp[k], CLIP[0]), CLIP[1])
                neg[k] += min(max(cn[k], CLIP[0]), CLIP[1])
        nr = len(rows)
        for sign, s in ((1, pos), (-1, neg)):
            if sign not in signs:
                continue
            s = [v / nr for v in s]
            noise = 1.4826 * _mad(s[BOX + 1:m - BOX - 1]) + 0.05
            for o in range(-SHIFT_PX, SHIFT_PX + 1):
                for hw in range(lo_hw, hi_hw + 1):
                    sc = min(s[reach + o - hw], s[reach + o + hw])
                    if best is None or sc / noise > best[0]:
                        best = (sc / noise, sc, a, o, hw, sign)
    return best


def _peak(g, w, h, bx, by, n, centre, sign):
    """Where a track peaks across the line near offset centre, to a fraction of a pixel, and its contrast."""
    vals = []
    k = centre - TRACK_WINDOW - BOX - 2
    while k <= centre + TRACK_WINDOW + BOX + 2 + 1e-9:
        v = _bilinear(g, w, h, bx + n[0] * k, by + n[1] * k)
        if v is None:
            return None
        vals.append(v)
        k += 0.5
    # contrast at half-pixel steps: against the mean of whole pixels 2..BOX+1 px either side
    c = []
    reach = 2 * BOX + 2
    for i in range(len(vals)):
        if i - reach < 0 or i + reach >= len(vals):
            c.append(None)
            continue
        left, right = vals[i - reach:i - 3:2], vals[i + 4:i + reach + 1:2]
        c.append(min(sign * (vals[i] - sum(left) / len(left)), sign * (vals[i] - sum(right) / len(right))))
    best, bi = None, None
    for i, v in enumerate(c):
        if v is not None and (best is None or v > best):
            best, bi = v, i
    if bi is None or best <= 0:
        return None
    off = centre - TRACK_WINDOW - BOX - 2 + 0.5 * bi
    if 0 < bi < len(c) - 1 and c[bi - 1] is not None and c[bi + 1] is not None:
        den = c[bi - 1] - 2 * c[bi] + c[bi + 1]
        if den < 0:
            off += 0.5 * 0.5 * (c[bi - 1] - c[bi + 1]) / den
    return off, best


def _fit(points, rounds=4, floor=0.5):
    """Robust straight line offset = a + b t through (t, offset) points: (a, b, rms, inliers)."""
    keep = points
    a = b = 0.0
    for _ in range(rounds):
        if len(keep) < 2:
            return None
        n = len(keep)
        mt = sum(t for t, _ in keep) / n
        mo = sum(o for _, o in keep) / n
        stt = sum((t - mt) ** 2 for t, _ in keep)
        b = sum((t - mt) * (o - mo) for t, o in keep) / stt if stt else 0.0
        a = mo - b * mt
        res = sorted(abs(o - a - b * t) for t, o in points)
        cut = max(floor, 3 * 1.4826 * res[len(res) // 2])
        keep = [(t, o) for t, o in points if abs(o - a - b * t) <= cut]
    rms = math.sqrt(sum((o - a - b * t) ** 2 for t, o in keep) / len(keep))
    return a, b, rms, keep


def _quad(points, rounds=3, floor=0.5):
    """Robust quadratic offset = c0 + c1 t + c2 t^2 through (t, offset) points: ((c0, c1, c2), inliers), or None.
    t is scaled to about 1 inside, so the normal equations stay well conditioned."""
    keep = points
    c = None
    for _ in range(rounds):
        if len(keep) < 3:
            return None
        sc = max(abs(t) for t, _ in keep) or 1.0
        m = [[0.0] * 3 for _ in range(3)]
        v = [0.0] * 3
        for t, o in keep:
            x = (1.0, t / sc, (t / sc) ** 2)
            for i in range(3):
                v[i] += x[i] * o
                for j in range(3):
                    m[i][j] += x[i] * x[j]
        try:
            a = _solve3(m, v)
        except ZeroDivisionError:
            return None
        c = (a[0], a[1] / sc, a[2] / sc ** 2)
        res = sorted(abs(o - c[0] - c[1] * t - c[2] * t * t) for t, o in points)
        cut = max(floor, 3 * 1.4826 * res[len(res) // 2])
        keep = [(t, o) for t, o in points if abs(o - c[0] - c[1] * t - c[2] * t * t) <= cut]
    return c, keep


def _solve3(m, v):
    """Gaussian elimination, 3 x 3."""
    a = [row[:] + [v[i]] for i, row in enumerate(m)]
    for i in range(3):
        piv = max(range(i, 3), key=lambda r: abs(a[r][i]))
        a[i], a[piv] = a[piv], a[i]
        if abs(a[i][i]) < 1e-15:
            raise ZeroDivisionError
        for r in range(i + 1, 3):
            f = a[r][i] / a[i][i]
            for c in range(i, 4):
                a[r][c] -= f * a[i][c]
    x = [0.0] * 3
    for i in (2, 1, 0):
        x[i] = (a[i][3] - sum(a[i][c] * x[c] for c in range(i + 1, 3))) / a[i][i]
    return x


FOLLOW_ROUNDS = 2      # a track is followed along a curve this many times, from its straight fit outwards


def _follow(g, w, h, pc, u, n, span, exclude, points, sign, score):
    """A track's points followed along a gentle curve instead of a straight line: the lens bows a straight
    track, and near the photo's edges by more than the search window. Starts from the points the straight
    fit kept; each round fits a quadratic to them and searches about it along the whole line."""
    pts = points
    for _ in range(FOLLOW_ROUNDS):
        q = _quad(pts)
        if q is None:
            return pts
        c = q[0]
        new = []
        t = span[0]
        while t <= span[1]:
            bx, by = pc[0] + u[0] * t, pc[1] + u[1] * t
            if exclude is None or not _inside(exclude, bx, by):
                pred = c[0] + c[1] * t + c[2] * t * t
                pk = _peak(g, w, h, bx, by, n, pred, sign)
                if pk and pk[1] >= 0.5 * score and abs(pk[0] - pred) <= TRACK_WINDOW:
                    new.append((t, pk[0]))
            t += 2.0
        q = _quad(new) if len(new) >= MIN_POINTS else None
        if q is None:
            return pts
        pts = q[1]
    return pts


def snap(g, line, exclude=None, hw_range=HALF_WIDTH_PX, signs=(1, -1)):
    """Snap a marked tramline to the middle of its pair of wheel tracks.

    g        brightness rows (see gray), or a dict of channels (see channels): the one where the
             pair stands out most is used
    line     ((x1, y1), (x2, y2)): the line as marked, in photo pixels
    exclude  polygon of the photo not to read (see formation_area), or None

    Returns a dict: ok, line (the snapped tramline across the photo's field, or the
    mark unchanged when not ok), tracks_px (when ok: each track's own points, photo px, outliers
    left out; the camera fit reads them, src/geometry/camera.py), moved_px (how far the middle of the mark moved),
    turned_deg, half_width_px, channel, sign (+1 tracks higher in that channel than the crop,
    -1 lower), contrast, significance, support (share of cross-sections where each track was found), rms_px
    (each track's scatter about its line), and why when not ok.
    """
    chans = g if isinstance(g, dict) else {"brightness": g}
    first = next(iter(chans.values()))
    h, w = len(first), len(first[0])
    (x1, y1), (x2, y2) = line
    length = math.hypot(x2 - x1, y2 - y1)
    if length < 1:
        return {"ok": False, "line": [list(line[0]), list(line[1])], "why": "the marked line has no length"}
    p0 = ((x1 + x2) / 2, (y1 + y2) / 2)
    u0 = ((x2 - x1) / length, (y2 - y1) / length)
    best, name = None, None
    for nm, ch in chans.items():
        b = _coarse(ch, w, h, p0, u0, exclude, hw_range, signs)
        if b and (best is None or b[0] > best[0]):
            best, name = b, nm
    if best is None or best[1] <= 0:
        return {"ok": False, "line": [list(line[0]), list(line[1])], "why": "no pair of tracks along the line"}
    sig, score, a, o, hw, sign = best
    g = chans[name]
    u = (math.cos(a), math.sin(a))
    n = (-u[1], u[0])
    pc = (p0[0] + n[0] * o, p0[1] + n[1] * o)
    span = _span(pc, u, w, h, 1)
    tracks = [[], []]
    total = 0
    if span:
        t = span[0]
        while t <= span[1]:
            bx, by = pc[0] + u[0] * t, pc[1] + u[1] * t
            if exclude is None or not _inside(exclude, bx, by):
                total += 1
                for j, side in enumerate((-1, 1)):
                    pk = _peak(g, w, h, bx, by, n, side * hw, sign)
                    if pk and pk[1] >= 0.5 * score:
                        tracks[j].append((t, pk[0]))
            t += 2.0
    fits = [_fit(tr) if len(tr) >= MIN_POINTS else None for tr in tracks]
    support = [len(f[3]) / total if f and total else 0.0 for f in fits]
    base = {"half_width_px": hw, "channel": name, "sign": sign, "contrast": round(score, 2),
            "significance": round(sig, 2), "support": [round(s, 2) for s in support]}
    if not all(fits) or min(support) < MIN_SUPPORT:
        return dict(base, ok=False, line=[list(line[0]), list(line[1])],
                    why="the tracks were not found along enough of the line")
    (a1, b1, r1, _), (a2, b2, r2, _) = fits
    if sig < MIN_SIGNIFICANCE or max(r1, r2) > MAX_RMS_PX:
        return dict(base, ok=False, line=[list(line[0]), list(line[1])], rms_px=[round(r1, 3), round(r2, 3)],
                    why="the tracks are too faint or too scattered to place the line")
    am, bm = (a1 + a2) / 2, (b1 + b2) / 2
    ends = []
    for t in span:
        off = am + bm * t
        ends.append([round(pc[0] + u[0] * t + n[0] * off, 2), round(pc[1] + u[1] * t + n[1] * off, 2)])
    mid = ((ends[0][0] + ends[1][0]) / 2, (ends[0][1] + ends[1][1]) / 2)
    d = (ends[1][0] - ends[0][0], ends[1][1] - ends[0][1])
    turned = math.degrees(math.remainder(math.atan2(d[1], d[0]) - math.atan2(u0[1], u0[0]), math.pi))
    moved = abs((p0[0] - mid[0]) * (-d[1]) + (p0[1] - mid[1]) * d[0]) / math.hypot(*d)
    keep = [_follow(g, w, h, pc, u, n, span, exclude, f[3], sign, score) for f in fits]
    tracks_px = [[[round(pc[0] + u[0] * t + n[0] * o, 2), round(pc[1] + u[1] * t + n[1] * o, 2)] for t, o in k]
                 for k in keep]
    return dict(base, ok=True, line=ends, moved_px=round(moved, 2), turned_deg=round(turned, 3),
                half_width_px=round(abs(a2 - a1) / 2, 2), rms_px=[round(r1, 3), round(r2, 3)],
                tracks_px=tracks_px)


GOOD_RMS_PX = 1.5      # a snapped track scattering more than this about its line is not trusted to guide the others


def _good(r):
    return r.get("ok") and max(r["rms_px"]) <= GOOD_RMS_PX


def snap_set(g, lines, exclude=None):
    """Snap a set of tramlines in one field, using what the set agrees on to retry the doubtful ones.

    The tramlines of one field are the same pair of tracks, so they share a width, a look (channel and
    sign) and, near enough, a direction. Lines are snapped one by one; then any whose fit is poor is
    snapped again with the width, channel and sign of the well-fitted ones, from its own direction and
    from theirs, and the better result kept (marked retried)."""
    chans = g if isinstance(g, dict) else {"brightness": g}
    out = [snap(chans, ln, exclude) for ln in lines]
    good = [r for r in out if _good(r)]
    if not good or len(good) == len(out):
        return out
    hws = sorted(r["half_width_px"] for r in good)
    hw = hws[len(hws) // 2]
    looks = {}
    for r in good:
        looks[(r["channel"], r["sign"])] = looks.get((r["channel"], r["sign"]), 0) + r["significance"]
    channel, sign = max(looks, key=looks.get)
    z = sum(complex(math.cos(2 * a), math.sin(2 * a)) for a in
            (math.atan2(r["line"][1][1] - r["line"][0][1], r["line"][1][0] - r["line"][0][0]) for r in good))
    angle = math.atan2(z.imag, z.real) / 2
    rng = (max(HALF_WIDTH_PX[0], int(hw * 0.8)), int(math.ceil(hw * 1.2)))
    for i, (ln, r) in enumerate(zip(lines, out)):
        if _good(r):
            continue
        (x1, y1), (x2, y2) = ln
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        half = math.hypot(x2 - x1, y2 - y1) / 2
        guided = ((mx - math.cos(angle) * half, my - math.sin(angle) * half),
                  (mx + math.cos(angle) * half, my + math.sin(angle) * half))
        tries = [snap({channel: chans[channel]}, cand, exclude, rng, (sign,)) for cand in (ln, guided)]
        tries = [t for t in tries if t.get("ok")]
        if tries:
            best = min(tries, key=lambda t: max(t["rms_px"]))
            if not r.get("ok") or max(best["rms_px"]) < max(r["rms_px"]):
                # moved and turned are measured against the mark as clicked
                best = dict(best, retried=True)
                (bx1, by1), (bx2, by2) = best["line"]
                bm = ((bx1 + bx2) / 2, (by1 + by2) / 2)
                d = (bx2 - bx1, by2 - by1)
                best["moved_px"] = round(abs((mx - bm[0]) * (-d[1]) + (my - bm[1]) * d[0]) / math.hypot(*d), 2)
                best["turned_deg"] = round(math.degrees(math.remainder(
                    math.atan2(d[1], d[0]) - math.atan2(y2 - y1, x2 - x1), math.pi)), 3)
                out[i] = best
    return out



FIND_ANGLE_DEG = 6     # the other tramlines are looked for within this angle of the first (they converge
                       # in an oblique photo)
FIND_STEP_PX = 6


def _scan(ch, w, h, m, u, sign, exclude, step):
    """Mean clipped contrast across the whole photo at each offset from m along the normal to u: (o_lo, s)."""
    n = (-u[1], u[0])
    corners = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    offs = [(cx - m[0]) * n[0] + (cy - m[1]) * n[1] for cx, cy in corners]
    along = [(cx - m[0]) * u[0] + (cy - m[1]) * u[1] for cx, cy in corners]
    o_lo, o_hi = int(min(offs)), int(max(offs))
    size = o_hi - o_lo + 1
    total = [0.0] * size
    count = [0] * size
    t = min(along)
    while t <= max(along):
        bx, by = m[0] + u[0] * t + n[0] * o_lo, m[1] + u[1] * t + n[1] * o_lo
        row = [None] * size
        x, y = bx, by
        for k in range(size):
            if 0 <= x < w - 0.5 and 0 <= y < h - 0.5:
                row[k] = ch[int(y + 0.5)][int(x + 0.5)]
            x += n[0]
            y += n[1]
        if exclude is not None:
            for k in range(size):
                if row[k] is not None and _inside(exclude, bx + n[0] * k, by + n[1] * k):
                    row[k] = None
        run = None
        for k in range(BOX + 1, size - BOX - 1):
            win = row[k - BOX - 1:k + BOX + 2]
            if None in win:
                continue
            left, right = sum(win[:BOX]) / BOX, sum(win[BOX + 3:]) / BOX
            v = min(sign * (row[k] - left), sign * (row[k] - right))
            total[k] += min(max(v, CLIP[0]), CLIP[1])
            count[k] += 1
        t += step
    return o_lo, [tot / c if c >= MIN_POINTS else None for tot, c in zip(total, count)]


def find_parallel(g, ref, exclude=None, step=FIND_STEP_PX):
    """Other tramlines of the same field, found from one snapped tramline.

    Lines within FIND_ANGLE_DEG of ref are scored across the whole photo for a pair of tracks of ref's
    width, channel and sign; each line where a pair stands out (MIN_SIGNIFICANCE, against the scan's
    own spread) is snapped on its own. Returns the snapped results that are ok and are not ref, in no
    particular order. Assumes nothing about their spacing: the correction's agreement check judges that."""
    chans = g if isinstance(g, dict) else {"brightness": g}
    ch = chans[ref["channel"]]
    h, w = len(ch), len(ch[0])
    (x1, y1), (x2, y2) = ref["line"]
    L = math.hypot(x2 - x1, y2 - y1)
    a0 = math.atan2(y2 - y1, x2 - x1)
    m = ((x1 + x2) / 2, (y1 + y2) / 2)
    hw = ref["half_width_px"]
    hwi = int(round(hw))
    sign = ref["sign"]
    centre = ((w - 1) / 2, (h - 1) / 2)
    u0 = (math.cos(a0), math.sin(a0))
    n0 = (-u0[1], u0[0])
    cands = []
    for da in range(-FIND_ANGLE_DEG, FIND_ANGLE_DEG + 1):
        a = a0 + math.radians(da)
        u = (math.cos(a), math.sin(a))
        n = (-u[1], u[0])
        o_lo, s = _scan(ch, w, h, m, u, sign, exclude, step)
        vals = [v for v in s if v is not None]
        if len(vals) < 10:
            continue
        noise = 1.4826 * _mad(vals) + 0.05
        pair = [None] * len(s)
        for k in range(hwi, len(s) - hwi):
            if s[k - hwi] is not None and s[k + hwi] is not None:
                pair[k] = min(s[k - hwi], s[k + hwi])
        for k, v in enumerate(pair):
            if v is None or v / noise < MIN_SIGNIFICANCE:
                continue
            lo, hi = max(0, k - 4 * hwi), min(len(pair), k + 4 * hwi + 1)
            if all(pair[j] is None or pair[j] <= v for j in range(lo, hi)):
                c = (m[0] + n[0] * (o_lo + k), m[1] + n[1] * (o_lo + k))
                # where the line crosses the normal to ref through the photo's centre: to tell lines apart
                den = u[0] * u0[0] + u[1] * u0[1]
                if abs(den) < 1e-6:
                    continue
                tt = ((centre[0] - c[0]) * u0[0] + (centre[1] - c[1]) * u0[1]) / den
                pos = (c[0] + u[0] * tt - centre[0]) * n0[0] + (c[1] + u[1] * tt - centre[1]) * n0[1]
                cands.append((v / noise, pos, c, u))
    ref_pos = (m[0] - centre[0]) * n0[0] + (m[1] - centre[1]) * n0[1]
    cands.sort(key=lambda c: -c[0])
    rng = (max(HALF_WIDTH_PX[0], int(hw * 0.8)), int(math.ceil(hw * 1.2)))
    found, tried = [], []
    for sig, pos, c, u in cands:
        if abs(pos - ref_pos) < 4 * hw or any(abs(pos - q["_pos"]) < 4 * hw for q in found):
            continue
        a = math.atan2(u[1], u[0])
        if any(abs(pos - p) < 2 * hw and abs(math.remainder(a - b, math.pi)) < math.radians(1.5) for p, b in tried):
            continue
        tried.append((pos, a))
        cand = ((c[0] - u[0] * L / 2, c[1] - u[1] * L / 2), (c[0] + u[0] * L / 2, c[1] + u[1] * L / 2))
        r = snap({ref["channel"]: ch}, cand, exclude, rng, (sign,))
        if r.get("ok"):
            (a1, b1), (a2, b2) = r["line"]
            mid = ((a1 + a2) / 2, (b1 + b2) / 2)
            p2 = (mid[0] - centre[0]) * n0[0] + (mid[1] - centre[1]) * n0[1]
            if abs(p2 - ref_pos) > 2 * hw and all(abs(p2 - q["_pos"]) > 2 * hw for q in found):
                found.append(dict(r, found=True, _pos=p2))
    for r in found:
        r.pop("_pos")
    return found
