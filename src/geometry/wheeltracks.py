"""Find all of a field's wheel tracks in a photo at once.

tramlines.py looks for each tramline by itself, near a mark or a rough seed. One real track and some texture
beside it can pass for a pair there, so a line can follow its own tracks at one end of the photo and drift half
a gauge off them at the other. Here the whole field is read together, using only what holds for any field:

- tramlines are straight and parallel on the ground, so in a photo they all point to one vanishing point: two
  numbers (a direction, and how fast it turns across the photo) give the direction of every line at once;
- one machine made them, so their two wheel tracks are one distance apart, which in a photo changes smoothly
  across it.

1. LINES: how far each place stands out, as a thin line, from the crop on both sides of it, in every colour
   channel, against how much it does so at random nearby. The formation is not read (nor a margin round it).
2. PENCIL: the direction and its turn for which the lines of the field, added up along themselves, stand out
   most. Drilled rows, where they show, help: they run the same way.
3. PAIRS: with those directions, the places across the field where two tracks one gauge apart both stand out.
   The gauge is the one that explains the most pairs, and each track belongs to one pair only. Nothing is
   assumed about how far apart the tramlines are.
4. FOLLOW: each pair is then followed through the photo as one, along a gentle curve (a lens bows straight
   tracks). The tracks followed sharpen 2, and 3 and 4 are done again. A pair not seen along enough of its line
   is refused, and says so.
   Where the formation fills the photo, a tramline through it has only two stubs outside. It is then recognised
   along its whole length, must show in the stubs too, and is measured in them (_crossing).
5. MEASURE: the pair's two tracks are placed by fitting both to the photo at once, so that neither pushes the
   other outwards where they are close together (_measure): the gauge is the ruler for everything after. They
   are placed by brightness alone in a photo whose file keeps colour at half the detail (_place).

The strongest lines are not always tramlines (a headland, a road), so other directions are followed too, and the
one with the most track to show for it is taken; or, where tramlines were marked by hand, the one they run in.
A mark with no tramline found at it is then looked along by itself (_at_mark). Marks say no more than where to look:
where the tracks lie comes from the photo alone.
src/benchmark/track_bench.py scores all this against known tracks (docs/benchmark.md).

Needs the tracing environment (numpy, OpenCV, SciPy).
"""
import math

import cv2
import numpy as np
from scipy.special import ndtr as _ndtr

VERSION = 4             # raised whenever the same photo could give different tracks (evidence.py keeps it)
WORK_PX = 1200          # the photo is read at this size (longer side) where it is not already near it ...
AS_IS = (1000, 1400)    # ... which is in here: every distance below is in px of the photo as read
LINE_PX = (3, 5)        # widths of track looked for, px
SIDE_PX = 5             # ... against the mean of this many px of crop on each side
BORDER_PX = 14          # not read, round the photo's edge (frames, logos)
OUTSIDE = 1.08          # nor the formation, enlarged by this
COARSE_PX = 420         # the photo's longer side while the direction is searched for
CLIP = 6.0              # past this many times the random change, more counts for no more in the search (one dark
                        # patch is not a line) ...
CLIP_TRACK = 12.0       # ... and in placing a track, where the shape of its strongest part says where its middle is
GAUGE_PX = (10, 46)     # distances between a tramline's two tracks tried, px
MIN_ALONG = 0.14        # a line is scored where at least this share of the photo's longer side is read
STAND = 5.0             # a track stands out when its line's mean is this many times its random spread
OPEN_ALONG = 0.04       # a line too short to be scored outside the formation is still looked at there from this share ...
OPEN_STAND = 3.0        # ... and must stand out this much there by itself: less than STAND, as where to look is known
MARK_DEG = 3.0          # a mark not found in the look at the whole field is looked along within this of its own direction ...
MARK_STAND = 6.5        # ... standing out this much (marks put on bare crop on purpose gave pairs up to 6.1) ...
CLEAREST = 1.25         # ... for two tracks that each stand out this many times as much as any other line near it ...
UNSURE = 0.85           # a second pair at the mark standing out this share as much as the first, and not as wide, leaves it open
OWN_PX = 14.0           # ... but for what lies this near either (a track's pale or dark sides)
ONE_GAUGE = 0.25        # a tramline found that way is as wide as the others, within this share
MARK_OFF = 0.025        # a marked tramline is looked for within this share of the photo's longer side of its mark
FOLLOW_PX = 4.0         # a pair is followed this far off the pencil's line at the middle, twice this at the ends
NEAR_PX = 2.0           # ... and each of its tracks measured this near the pair's curve
BLOCK = 6               # its place is measured once every this many px along
SHOW = 0.6              # a track shows in a block where it stands out by this many times the random change
HINT_DEG = 8.0          # marked tramlines are the pencil's where they run within this of it
FAINT = 0.4             # a pair fainter than this share of the field's middling one ...
PATCHY = 0.8            # ... and seen along less of its line than this is not a tramline of it
MIN_SEEN = 0.35         # share of the line along which each track must be seen
RMS_PX = 0.8            # scatter of a track about its curve at which it counts for half
ALIKE = 0.6             # with a tramline found through the formation, every pair's tracks must look this alike (_alike)
UNLIKE = 0.25           # ... and on any photo a pair whose tracks look less alike than this is refused: nearly all true pairs
                        # score 0.6 or more, a pale track with a dark partner 0.4, most false pairs 0.15 at most (docs/notes/sure-sizes-2026-12.md)
BESIDE_PX = 10.0        # crop beside a track compared with what lies beside its partner
EDGE_PX = 6.0           # crop read beyond the two tracks when they are placed
BY_BRIGHT = 0.5         # where the photo's colour is coarse, tracks are placed by brightness if it shows at least this
                        # share of what all the channels show
WILD_GAUGE = 8           # no more crop is read across than this many times the widest gauge looked for
MAX_TRAMS = 14
FAMILY_DEG = 20.0       # directions nearer than this are one family of lines
FINAL = 3               # pencils of the best family tried on the full photo
RIVALS = 2              # other families followed to the end, in case the strongest lines are not tramlines
SETTLE = 3              # rounds of sharpening the directions on the tracks found


def _channels(img):
    """Brightness and two colour differences, as tramlines.channels."""
    f = img.astype(np.float32)
    return np.dstack([f.mean(2), f[..., 1] - f[..., 2], 2 * f[..., 1] - f[..., 0] - f[..., 2]])


def _lines(img, area, angle, widths=LINE_PX, side=SIDE_PX, border=BORDER_PX, clip=CLIP):
    """How strongly a thin line running at about `angle` (rad) shows at each pixel: per colour channel, signed,
    in units of its random change; 0 where not read, with the mask of what was."""
    h, w = img.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    mask[border:h - border, border:w - border] = 1
    if area is not None:
        cv2.fillPoly(mask, [np.round(area).astype(np.int32)], 0)
    f = _channels(img)
    n = np.array([-math.sin(angle), math.cos(angle)])
    best = None
    for wid in widths:
        k = int(math.ceil(wid / 2 + side + 3))
        size = 2 * k + 1
        yy, xx = np.mgrid[-k:k + 1, -k:k + 1].astype(np.float32)
        across, along = xx * n[0] + yy * n[1], -xx * n[1] + yy * n[0]
        near = np.clip(3.5 - np.abs(along), 0, 1)                 # a short stretch along the line
        def box(lo, hi):
            q = np.clip(np.minimum(across - lo, hi - across) + 0.5, 0, 1) * near
            return (q / q.sum()).astype(np.float32)
        mid = cv2.filter2D(f, -1, box(-wid / 2, wid / 2))
        a = cv2.filter2D(f, -1, box(-wid / 2 - 1 - side, -wid / 2 - 1))
        b = cv2.filter2D(f, -1, box(wid / 2 + 1, wid / 2 + 1 + side))
        d1, d2 = mid - a, mid - b
        d = np.where(d1 * d2 > 0, np.sign(d1) * np.minimum(np.abs(d1), np.abs(d2)), 0)   # stands out from both sides
        ok = mask > 0
        sd = np.sqrt((np.clip(d1, -40, 40)[ok] ** 2).mean(0) / 1.0) + 1e-3
        mad = np.array([1.4826 * np.median(np.abs(d1[..., c][ok])) for c in range(3)]) + 1e-3
        z = np.clip(d / np.minimum(sd, mad), -clip, clip)
        best = z if best is None else np.where(np.abs(z) > np.abs(best), z, best)
    return best * mask[..., None], mask


class Pencil:
    """The field's lines in the photo. On the photo without its lens, the line crossing the centre's normal at
    offset o runs through one vanishing point with all the others: at t along, it is o (1 + turn t) off the
    centre line. The lens then bends them all together (bow: camera.py's k, about the centre)."""

    def __init__(self, shape, angle, turn, bow=0.0):
        h, w = shape[:2]
        self.c, self.angle, self.turn, self.bow = np.array([(w - 1) / 2, (h - 1) / 2]), angle, turn, bow
        self.u = np.array([math.cos(angle), math.sin(angle)])
        self.n = np.array([-self.u[1], self.u[0]])
        self.reach = math.hypot(w, h) / 2

    def at(self, o, t):
        """Photo points on line o, t along."""
        o, t = np.broadcast_arrays(np.asarray(o, float), np.asarray(t, float))
        x = o * (1 + self.turn * t)
        k = 1 + self.bow * (t * t + x * x) / self.reach ** 2
        return self.c + (t * k)[..., None] * self.u + (x * k)[..., None] * self.n

    def maps(self, o, t):
        """at() for every offset with every place along, as two float32 maps (at speed: the search needs many)."""
        o, t = o.astype(np.float32), t.astype(np.float32)
        x = np.outer(o, 1 + np.float32(self.turn) * t)
        k = x * x
        k += t * t
        k *= np.float32(self.bow / self.reach ** 2)
        k += 1
        x *= k
        k *= t
        c, u, n = (v.astype(np.float32) for v in (self.c, self.u, self.n))
        return c[0] + u[0] * k + n[0] * x, c[1] + u[1] * k + n[1] * x


def _profile(lines, mask, pencil, step=1.0, along=1.0):
    """The lines map read along each line of the pencil: offsets, places along, values (offset, along, channel)
    and what was read."""
    R = pencil.reach
    o, t = np.arange(-R, R + step / 2, step), np.arange(-R, R + along / 2, along)
    mx, my = pencil.maps(o, t)
    m = cv2.remap(mask, mx, my, cv2.INTER_NEAREST, borderValue=0).astype(np.float32)
    v = cv2.remap(lines, mx, my, cv2.INTER_LINEAR, borderValue=0) * m[..., None]
    return o, t, v, m


def _stand(v, m, min_n, step):
    """Per offset, how far the line's mean stands from its neighbours', in units of random change (3 channels);
    nan where too little is read."""
    N = m.sum(1)
    z = v.sum(1) / np.sqrt(np.maximum(N, 1))[:, None]            # spread the same whatever the length read
    k = max(3, int(round(41 / step)) | 1)
    ok = (N >= min_n).astype(np.float32)
    mean = cv2.blur(z.astype(np.float32) * ok[:, None], (1, k)) / np.maximum(cv2.blur(ok[:, None], (1, k)), 1e-6)
    z = np.where(ok[:, None] > 0, z - mean, np.nan)
    if ok.sum() > 20:
        z = z / (1.4826 * np.nanmedian(np.abs(z), 0) + 1e-3)
    return z


def _sharp(lines, mask, pencil, min_len, step, along):
    """How much the pencil's lines stand out: tracks add up only where the directions are right."""
    _, _, v, m = _profile(lines, mask, pencil, step, along)
    N = m.sum(1)
    ok = N * along >= min_len
    if ok.sum() < 20:
        return 0.0
    z = v[ok].sum(1) / np.sqrt(N[ok])[:, None]
    z = z - cv2.blur(z.astype(np.float32), (1, max(3, int(round(31 / step)) | 1)))
    e = np.sort((z ** 2).sum(1))[::-1]
    return float(e[:max(8, len(e) // 25)].sum())


def _resize(img, area, q):
    small = cv2.resize(img, None, fx=q, fy=q, interpolation=cv2.INTER_AREA) if q < 1 else img
    return small, None if area is None else (area + 0.5) * q - 0.5


def _direction(img, area, seed=0, hint=None):
    """The field's likeliest pencils, best first: searched over every direction on a small copy, then sharpened.
    hint: a direction (rad) to stay within HINT_DEG of."""
    q = min(1.0, COARSE_PX / max(img.shape[:2]))
    small, ar = _resize(img, area, q)
    L = max(small.shape[:2])
    found = []
    for i in range(12):                                          # the line filter fits lines within 7.5 degrees
        a0 = math.radians(15 * i)
        if hint is not None and abs(math.remainder(a0 - hint, math.pi)) > math.radians(HINT_DEG + 7.5):
            continue
        lines, mask = _lines(small, ar, a0, (1.5,), 2.5, 5)
        for da in np.radians(np.arange(-7.5, 7.5, 0.5)):
            if hint is not None and abs(math.remainder(a0 + da - hint, math.pi)) > math.radians(HINT_DEG):
                continue
            for tu in np.linspace(-1.0, 1.0, 11):
                found.append((_sharp(lines, mask, Pencil(small.shape, a0 + da, tu / L), MIN_ALONG * L, 1.0, 4.0),
                              a0 + da, tu))
    found.sort(key=lambda f: -f[0])
    starts = []
    for f in found:                                              # a few of the best direction, and its rivals
        kin = [g for g in starts if _apart(f[1], g[1]) < FAMILY_DEG]
        if not starts or (kin and kin[0] is starts[0] and len(kin) < 5 and all(
                _apart(f[1], g[1]) > 1.2 or abs(f[2] - g[2]) > 0.35 for g in kin)):
            starts.append(f)
        elif not kin and sum(_apart(g[1], starts[0][1]) >= FAMILY_DEG for g in starts) < RIVALS:
            starts.append(f)
    rng = np.random.default_rng(seed)
    tries = [np.array([a, tu, 0.0]) for _, a, tu in starts]      # turn over the photo's longer side
    for q2, sd, n, keep in ((q, (0.010, 0.12, 0.02), 60, 4), (0.6, (0.005, 0.05, 0.015), 70, FINAL)):
        im, ar2 = _resize(img, area, max(q, q2))
        L2, sd = max(im.shape[:2]), np.array(sd)
        wid = ((1.5,), 2.5, 5) if q2 < 0.5 else ((3,), 3, 8)
        done = []
        for x in tries:
            lines, mask = _lines(im, ar2, x[0], *wid)

            def score(y):
                return _sharp(lines, mask, Pencil(im.shape, y[0], y[1] / L2, y[2]), MIN_ALONG * L2, 1.0, 3.0)
            sx = score(x)
            for k in range(n):
                y = x + rng.normal(0, 1, 3) * sd * (0.25 if k % 3 == 0 else 1.0) * (1 - 0.6 * k / n)
                if abs(y[1]) > 1.6 or abs(y[2]) > 0.15:
                    continue
                v = score(y)
                if v > sx:
                    x, sx = y, v
            done.append((sx, x, lines, mask))
        done.sort(key=lambda d: -d[0])
        kept = []
        for d in done:                                           # `keep` of the first direction, one of each rival
            kin = sum(_apart(d[1][0], e[1][0]) < FAMILY_DEG for e in kept)
            if kin < (keep if _apart(d[1][0], starts[0][1]) < FAMILY_DEG else 1):
                kept.append(d)
        done = kept
        tries = [d[1] for d in done]
    L = max(img.shape[:2])
    return [Pencil(img.shape, x[0], x[1] / L, x[2]) for _, x, _, _ in done]


def _apart(a, b):
    """Degrees between two undirected directions (rad)."""
    return abs(math.degrees(math.remainder(a - b, math.pi)))


def _peaks(z, o):
    """Offsets where a line stands out, to a fraction of a step: [(offset, strength, look)]."""
    live = np.nanmax(np.abs(z), 0) > 1e-3 if np.isfinite(z).any() else np.ones(3, bool)     # a grey photo has one channel
    r = np.linalg.norm(z, axis=1) / math.sqrt(max(1, live.sum()))
    q = np.where(np.isfinite(r), r, 0)
    out = []
    for i in range(2, len(q) - 2):
        if q[i] >= STAND and q[i] == q[max(0, i - 4):i + 5].max():
            den = q[i - 1] - 2 * q[i] + q[i + 1]
            d = 0.5 * (q[i - 1] - q[i + 1]) / den if den < 0 else 0.0
            out.append((o[i] + d * (o[1] - o[0]), q[i], z[i] / max(np.linalg.norm(z[i]), 1e-9)))
    return out


def _pairs(peaks, reach):
    """The gauge that explains the most tracks as pairs, and those pairs: (gauge at the middle, its change,
    [(i, j)])."""
    p = np.array([k[0] for k in peaks])
    s = np.minimum(np.array([k[1] for k in peaks]), 4 * STAND)
    look = np.array([k[2] for k in peaks])
    I, J = np.triu_indices(len(p), 1)
    a, b = np.minimum(p[I], p[J]), np.maximum(p[I], p[J])
    ok = (b - a >= GAUGE_PX[0] * 0.6) & (b - a <= GAUGE_PX[1] * 1.6) & ((look[I] * look[J]).sum(1) > 0.5)
    I, J, gap, mid = I[ok], J[ok], (b - a)[ok], ((a + b) / 2)[ok]
    if not len(I):
        return None
    val = np.minimum(s[I], s[J])
    best = None
    for g0 in np.arange(GAUGE_PX[0], GAUGE_PX[1] + 0.1, 0.5):
        for ch in np.linspace(-0.5, 0.5, 21):                    # perspective: the gauge at o is g0 (1 + ch o / reach)^2
            want = g0 * (1 + ch * mid / reach) ** 2
            off = np.abs(gap - want) / (1.0 + 0.03 * want)
            near = np.flatnonzero(off < 1)
            if best is not None and val[near].sum() <= best[0]:
                continue
            used, tot, got = set(), 0.0, []
            for k in near[np.argsort(-(val[near] * (1 - 0.5 * off[near] ** 2)))]:
                if I[k] in used or J[k] in used:
                    continue
                m, w = mid[k], want[k]                           # two tramlines do not overlap
                if any(abs(m - mm) < 1.6 * w for mm, *_ in got):
                    continue
                used |= {I[k], J[k]}
                got.append((m, I[k], J[k]))
                tot += val[k] * (1 - 0.5 * off[k] ** 2)
            tot -= 0.15 * abs(ch) * tot
            if got and (best is None or tot > best[0]):
                best = (tot, g0, ch, [(i, j) if p[i] < p[j] else (j, i) for _, i, j in got])
    return best


def _across(lines, mask, pencil, o0, look):
    """The lines map beside the pencil's line o0: blocks along it, distances across it (px), how much a track
    shows at each, what was read, and the photo points and normals of the line itself."""
    t = np.arange(-pencil.reach, pencil.reach, float(BLOCK))
    fine = np.arange(BLOCK) - (BLOCK - 1) / 2
    x = np.arange(-2 * FOLLOW_PX - 2, 2 * FOLLOW_PX + 2.01, 0.5)
    T = t[:, None] + fine[None]
    P0, P1 = pencil.at(np.full(T.shape, o0), T), pencil.at(np.full(T.shape, o0 + 1.0), T)
    N = P1 - P0
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    Q = P0[:, None] + x[None, :, None, None] * N[:, None]
    mx, my = (Q[..., k].astype(np.float32).reshape(len(t), -1) for k in (0, 1))
    v = cv2.remap(lines, mx, my, cv2.INTER_LINEAR, borderValue=0) @ look.astype(np.float32)
    m = cv2.remap(mask, mx, my, cv2.INTER_NEAREST, borderValue=0)
    v = v.reshape(Q.shape[:3]).mean(-1)
    near = np.abs(x) <= FOLLOW_PX + 1
    read = m.reshape(Q.shape[:3])[:, near].min((1, 2)) > 0
    return t, x, v, read, pencil.at(np.full(len(t), o0), t), N[:, len(fine) // 2]


def _pair_tracks(lines, mask, pencil, offsets, look):
    """A pair's two tracks followed as one: the same gentle curve moves both, so a track cannot leave its partner
    for some other line. Then each is measured within NEAR_PX of that curve. [track, track], or None."""
    R = pencil.reach
    side = [_across(lines, mask, pencil, o, look) for o in offsets]
    t, x = side[0][:2]
    read = side[0][3] & side[1][3]
    if read.sum() < 8:
        return None
    s = t[read] / R
    both = 0
    for q in side:                                               # each against how strongly it shows at its best
        v = q[2][read]
        both = both + np.clip(v / max(np.percentile(v.max(1), 75), 1e-6), -0.5, 1.5)
    grid = np.array(np.meshgrid(np.arange(-FOLLOW_PX, FOLLOW_PX + .1, 0.5), np.arange(-8, 8.1, 1.0),
                                np.arange(-8, 8.1, 1.0), indexing="ij")).reshape(3, -1).T
    y = grid[:, :1] + grid[:, 1:2] * s[None] + grid[:, 2:] * s[None] ** 2
    fits = (np.abs(y) <= 2 * FOLLOW_PX).all(1)
    grid, y = grid[fits], y[fits]
    at = np.round((y - x[0]) / 0.5).astype(int)
    total = both[np.arange(len(s))[None], at].sum(1) - 0.03 * len(s) * np.abs(grid[:, 1:]).sum(1) / 8
    c = grid[int(total.argmax())]
    out = []
    for t, x, v, rd, ctr, nn in side:
        base = c[0] + c[1] * t / R + c[2] * (t / R) ** 2
        w = np.where(np.abs(x[None] - base[:, None]) <= NEAR_PX, v, -np.inf)
        j = np.clip(w.argmax(1), 1, len(x) - 2)
        k = np.arange(len(t))
        lo, mid, hi = v[k, j - 1], v[k, j], v[k, j + 1]
        den = lo - 2 * mid + hi
        peak = (mid >= lo) & (mid >= hi) & (den < 0)
        y = x[j] + np.where(peak, 0.25 * (lo - hi) / np.where(den < 0, den, -1), 0)
        ok = rd & peak & (mid > SHOW)
        use = ok.copy()
        for _ in range(4):
            if use.sum() < 8:
                return None
            deg = 3 if np.ptp(t[use]) > 0.5 * np.ptp(t[rd]) else 2
            A = np.stack([(t / R) ** d for d in range(deg)], 1)
            r = y - A @ np.linalg.lstsq(A[use], y[use], rcond=None)[0]
            use = ok & (np.abs(r) <= max(0.8, 3 * 1.4826 * np.median(np.abs(r[ok]))))
        for piece in np.split(np.flatnonzero(rd), np.flatnonzero(np.diff(np.flatnonzero(rd)) > 4) + 1):
            if use[piece].mean() < MIN_SEEN:                     # each side of the formation answers for itself
                use[piece] = False
        if use.sum() < 6:
            return None
        out.append({"t": t, "use": use, "read": rd, "xy": ctr + y[:, None] * nn, "curve": ctr + (y - r)[:, None] * nn,
                    "rms": float(np.sqrt((r[use] ** 2).mean())), "strength": np.where(rd, mid, np.nan)})
    return out


def _measure(raw, noise, mask, pair, look):
    """A followed pair's tracks placed again, on the photo itself: both dips (or ridges) fitted at once.

    The line filter that finds a track compares it with the crop beside it. Where the two tracks are close (a high
    or steep photo) that crop holds the other track, and each is placed too far from its partner, so the gauge
    comes out wide and the formation small. Fitting level, slope and both tracks together leaves nothing to push.
    A track's width is a share of the gauge, and it and the blur are read from the pair's own fit."""
    c1, c2 = pair[0]["curve"], pair[1]["curve"]
    d = c2 - c1
    g = np.linalg.norm(d, axis=1)
    n = d / g[:, None]
    u = np.stack([n[:, 1], -n[:, 0]], 1)
    skip = max(0, math.ceil(g.max() - GAUGE_PX[1] * WILD_GAUGE))   # the curves can run wild where neither track was seen
    x = -g.max() / 2 - EDGE_PX + 0.5 * np.arange(skip, int(math.ceil(2 * (g.max() + 2 * EDGE_PX + 0.01))) - skip)
    fine = np.arange(BLOCK) - (BLOCK - 1) / 2
    Q = ((c1 + c2) / 2)[:, None, None] + x[None, :, None, None] * n[:, None, None] + fine[None, None, :, None] * u[:, None, None]
    mx, my = (Q[..., k].astype(np.float32).reshape(len(g), -1) for k in (0, 1))
    v = (cv2.remap(raw, mx, my, cv2.INTER_LINEAR, borderValue=0) @ (look / noise).astype(np.float32)).reshape(Q.shape[:3]).mean(-1)
    m = cv2.remap(mask, mx, my, cv2.INTER_NEAREST, borderValue=0).reshape(Q.shape[:3]).min(-1)
    W = (np.abs(x)[None] <= g[:, None] / 2 + EDGE_PX).astype(float)
    read = ((m > 0) | (W == 0)).all(1)
    seen = read & (pair[0]["use"] | pair[1]["use"])
    if seen.sum() < 8:
        return None

    def fit(share, blur, shift):
        def dip(z):                                              # a track's profile, 1 deep: a box, blurred
            half = share * g[:, None] / 2
            return (_ndtr((z + half) / blur) - _ndtr((z - half) / blur)) / (2 * _ndtr(half / blur) - 1)
        z = [x[None] + g[:, None] / 2 - shift[0][:, None], x[None] - g[:, None] / 2 - shift[1][:, None]]
        G = [dip(q) for q in z]
        D = [(dip(q - 0.25) - dip(q + 0.25)) / 0.5 for q in z]   # how it changes as the track moves by 1 px
        A = np.stack([np.ones_like(G[0]), np.broadcast_to(x[None] / 10, G[0].shape), *G, *D], -1)
        N = np.einsum("bxi,bx,bxj->bij", A, W, A) + 1e-6 * np.eye(6)
        co = np.linalg.solve(N, np.einsum("bxi,bx,bx->bi", A, W, v)[..., None])[..., 0]
        left = ((v - np.einsum("bxi,bi->bx", A, co)) ** 2 * W).sum(1)
        return co, float(np.median(left[seen]))
    zero = [np.zeros(len(g))] * 2
    share, blur = min(((a, b) for a in (0.12, 0.18, 0.24, 0.32) for b in (0.7, 1.0, 1.4)), key=lambda q: fit(*q, zero)[1])
    shift = zero
    t = pair[0]["t"] / max(1.0, np.abs(pair[0]["t"]).max())
    out = None
    for _ in range(3):
        co = fit(share, blur, shift)[0]
        out, nxt = [], []
        for k in (0, 1):
            deep = co[:, 2 + k]
            mid = np.array([np.median(deep[max(0, i - 6):i + 7][seen[max(0, i - 6):i + 7]]) if seen[i] else 0.0
                            for i in range(len(g))])              # one block's depth is too noisy to divide by
            ok = seen & pair[k]["use"] & (mid > 0.3 * np.median(mid[seen])) & (deep > 0)
            y = shift[k] + co[:, 4 + k] / np.where(ok, mid, 1)
            ok &= np.abs(y) <= NEAR_PX
            use = ok.copy()
            for _ in range(4):
                if use.sum() < 8:
                    return None
                deg = 3 if np.ptp(t[use]) > 0.5 * np.ptp(t[read]) else 2
                A = np.stack([t ** j for j in range(deg)], 1)
                r = y - A @ np.linalg.lstsq(A[use], y[use], rcond=None)[0]
                use = ok & (np.abs(r) <= max(0.8, 3 * 1.4826 * np.median(np.abs(r[ok]))))
            nxt.append(np.clip(y - r, -NEAR_PX, NEAR_PX))
            out.append(dict(pair[k], use=use, xy=pair[k]["curve"] + y[:, None] * n, rms=float(np.sqrt((r[use] ** 2).mean()))))
        shift = nxt
    return out


def coarse_colour(path):
    """Whether a photo's file keeps colour at less detail than brightness, as many JPEGs do: from its own header."""
    with open(path, "rb") as f:
        if f.read(2) != b"\xff\xd8":
            return False                                         # not a JPEG
        while True:
            b = f.read(1)
            while b and b != b"\xff":
                b = f.read(1)
            while b == b"\xff":
                b = f.read(1)
            if not b or b in (b"\xd9", b"\xda"):                 # the picture itself, and no frame header before it
                return False
            if b[0] == 1 or 0xD0 <= b[0] <= 0xD8:
                continue
            body = f.read(int.from_bytes(f.read(2), "big") - 2)
            if 0xC0 <= b[0] <= 0xCF and b[0] not in (0xC4, 0xC8, 0xCC):
                share = [body[7 + 3 * i] for i in range(body[5])]        # each channel's detail, across and down
                return len(share) > 1 and any(q != share[0] for q in share[1:])


def _brightness(img):
    """A JPEG's own brightness (luma): the one part of it kept at full detail."""
    return img.astype(np.float32) @ np.array([0.114, 0.587, 0.299], np.float32)


def _noise(f, mask):
    """How much a channel changes from pixel to pixel in what is read."""
    rough = (f - cv2.blur(f, (9, 9)))[mask > 0]
    return np.maximum(rough.std(0), 1e-3) if len(rough) else np.ones(f.shape[2:])


def _place(raw, luma, mask, pair, look, coarse):
    """(a followed pair placed, by what): by all the channels or, where the photo's colour is coarse, by brightness.

    Colour often shows a track best, but many JPEGs keep it at half the detail (4:2:0). Two tracks then come out
    up to 2% too far apart or too close, by how their distance sits on colour's coarse pixels, and the formation
    small or large with them (docs/benchmark.md). Brightness has all its detail."""
    def least(q):
        return min(int(k["use"].sum()) for k in q) if q else 0
    every = _measure(raw, _noise(raw, mask), mask, pair, look)
    if not coarse:
        return every, "colour"
    three = np.dstack([luma] * 3)
    bright = max((_measure(three, _noise(three, mask), mask, pair, np.array([sign, 0.0, 0.0])) for sign in (1, -1)),
                 key=least)                                      # tracks lighter than the crop, or darker
    if least(bright) >= max(BY_BRIGHT * least(every), 1):
        return bright, "brightness"
    return every, "colour"


def _alike(raw, noise, tr):
    """How alike a pair's two tracks look, with the crop close beside them: the correlation of their mean profiles
    across, read the same way. One machine pressed both under one sun, so a pale line with a shadow along one side
    has a partner with the same shadow on the same side. A dark strip and the shadow beside a pale track are both
    dark lines, but not a pair, and the distance between them is not the gauge."""
    both = tr[0]["use"] & tr[1]["use"]
    if both.sum() < 6:
        return 0.0
    n = tr[1]["xy"][both] - tr[0]["xy"][both]
    g = float(np.median(np.linalg.norm(n, axis=1)))
    n /= np.linalg.norm(n, axis=1)[:, None]
    u = np.stack([n[:, 1], -n[:, 0]], 1)
    w = min(BESIDE_PX, g / 2)
    x, fine = np.linspace(-w, w, 2 * int(math.ceil(w)) + 1), np.arange(BLOCK) - (BLOCK - 1) / 2
    prof = []
    for q in tr:
        Q = q["xy"][both][:, None, None] + x[None, :, None, None] * n[:, None, None] + fine[None, None, :, None] * u[:, None, None]
        mx, my = (Q[..., k].astype(np.float32).reshape(len(n), -1) for k in (0, 1))
        v = cv2.remap(raw, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(*Q.shape[:3], -1)
        v = v.mean((0, 2)) / noise
        prof.append((v - v.mean(0)).ravel())
    a, b = prof
    return float(a @ b / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-9))


def _settle(pencil, tracks):
    """The pencil refitted to tracks already followed: each should keep one offset all along."""
    from scipy.optimize import least_squares
    pts = [q["xy"][q["use"]] - pencil.c for q in tracks]
    R, a0 = pencil.reach, pencil.angle

    def off(y):
        a, turn, bow = a0 + y[0], y[1] / R, y[2]
        u, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        out = []
        for p in pts:
            r2 = (p ** 2).sum(1) / R ** 2
            d = p / (1 + bow * r2 * (1 - 2 * bow * r2))[:, None]      # the bow undone, to second order
            o = (d @ n) / (1 + turn * (d @ u))
            out.append((o - np.median(o)) * math.sqrt(1 / len(p)))
        return np.concatenate(out + [[y[2] / 0.05 * 0.3, y[1] * 0.05]])
    r = least_squares(off, [0, pencil.turn * R, pencil.bow], loss="soft_l1", f_scale=0.3, x_scale=[0.01, 0.1, 0.02])
    out = Pencil((0, 0), a0 + r.x[0], r.x[1] / R, r.x[2])
    out.c, out.reach = pencil.c, R
    return out


def _good(tracks):
    return [q for tr in tracks for q in tr or () if q["use"].sum() >= MIN_SEEN * max(q["read"].sum(), 1)]


def _seen(tracks):
    """Blocks of track seen, all told; ones that scatter about their curve count for less."""
    return float(sum(q["use"].sum() / (1 + (q["rms"] / RMS_PX) ** 2) for q in _good(tracks)))


def _offset(pencil, line):
    """Which of the pencil's lines runs through the middle of a marked one (photo px)."""
    d = (np.asarray(line[0], float) + line[1]) / 2 - pencil.c
    return float(d @ pencil.n) / (1 + pencil.turn * float(d @ pencil.u))


def _crossing(lines, mask, whole, pencil, L, peaks, got, marked=()):
    """Tramlines that cross the formation with too little of them outside it to be found there: (peaks, pairs) with
    these added, and which are the added ones: {pair: whether it is to be read inside the formation}.

    Where the formation fills the photo, a line through it is only two short stubs outside. The whole line, the
    formation read too (whole: _lines without the formation left out), then says where a track may run. That alone
    proves nothing, as the design has straight lines of its own: both tracks must also stand out in the crop outside,
    where there is no design, a gauge apart. Only where to look comes from inside; the tracks are followed and
    measured outside like any others.

    Where a person marked a tramline and next to nothing of it lies outside, the mark is the word that it is one, not
    a piece of the design: only then are its tracks followed and measured inside too. Where they lie is the photo's."""
    if whole is None:
        return peaks, got, {}
    o, _, v, m = _profile(np.clip(whole[0], -CLIP, CLIP), whole[1], pencil, 0.5, 2.0)
    long = _peaks(_stand(v, m, MIN_ALONG * L / 2.0, 0.5), o)
    o, _, v, m = _profile(np.clip(lines, -CLIP, CLIP), mask, pencil, 0.5, 2.0)
    out = np.nan_to_num(_stand(v, m, OPEN_ALONG * L / 2.0, 0.5), nan=0.0)
    shown = {k[0] for k in long if (out[np.abs(o - k[0]) <= NEAR_PX] @ k[2]).max() >= OPEN_STAND}
    marks = [_offset(pencil, ln) for ln in marked or ()]
    long = [k for k in long if k[0] in shown or any(abs(k[0] - c) <= MARK_OFF * L + GAUGE_PX[1] / 2 for c in marks)]
    more = _pairs(long, pencil.reach) if len(long) >= 2 else None
    if more is None:
        return peaks, got, {}
    old = [(peaks[i][0], peaks[j][0]) for i, j in got[3]] if got else []
    new = []
    for i, j in more[3]:
        a, b = long[i][0], long[j][0]
        if any(abs((a + b) - (c + d)) / 2 < 0.8 * ((b - a) + (d - c)) for c, d in old):
            continue                                             # already found outside
        if old and abs((b - a) / np.median([d - c for c, d in old]) - 1) > ONE_GAUGE:
            continue
        if not {a, b} <= shown and not any(abs((a + b) / 2 - c) <= MARK_OFF * L for c in marks):
            continue
        new.append((i, j))
    if not new:
        return peaks, got, {}
    n = len(peaks)
    pairs = (list(got[3]) if got else []) + [(n + i, n + j) for i, j in new]
    added = {(n + i, n + j): not {long[i][0], long[j][0]} <= shown for i, j in new}
    return peaks + long, (*(got or more)[:3], pairs), added


def _at_mark(img, area, mark, L):
    """The pair of tracks at one marked tramline that the look at the whole field did not find: candidates, the clearest
    first, each (strength, pencil, offsets, look). Nothing but where to look comes from the mark.

    The whole field is read in one direction, and only where enough of a line lies outside the formation. A photo taken
    low has tramlines running tens of degrees apart, and one through the formation has short ends only: a person sees
    them, and they were never looked at. Here the photo is read in the mark's own direction, and short ends will do. A
    track must stand out more than elsewhere (MARK_STAND), and the two must be the clearest lines there (CLEAREST): drilled
    rows are many lines alike, and any two of them would do for a pair."""
    p, q = np.asarray(mark[0], float), np.asarray(mark[1], float)
    a0 = math.atan2(*(q - p)[::-1])
    lines, mask = _lines(img, area, a0, clip=CLIP)
    reach, near = MARK_OFF * L, MARK_OFF * L + GAUGE_PX[1]
    o = np.arange(-near - 40, near + 40.1, 0.5)
    found = []
    for da in np.radians(np.arange(-MARK_DEG, MARK_DEG + 0.01, 0.5)):
        for turn in np.linspace(-1.2, 1.2, 9):                   # how fast the two draw together along the line
            pen = Pencil(img.shape, a0 + da, turn / L)
            pen.c = (p + q) / 2
            mx, my = pen.maps(o, np.arange(-pen.reach, pen.reach, 2.0))
            m = cv2.remap(mask, mx, my, cv2.INTER_NEAREST, borderValue=0).astype(np.float32)
            v = cv2.remap(lines, mx, my, cv2.INTER_LINEAR, borderValue=0) * m[..., None]
            z = np.nan_to_num(_stand(v, m, OPEN_ALONG * L / 2.0, 0.5), nan=0.0)
            r = np.linalg.norm(z, axis=1) / math.sqrt(max(1, (np.abs(z).max(0) > 1e-3).sum()))
            top = [i for i in range(2, len(o) - 2) if r[i] >= MARK_STAND and abs(o[i]) <= near and r[i] == r[max(0, i - 4):i + 5].max()]
            for n, i in enumerate(top):
                for j in top[n + 1:]:
                    gap = o[j] - o[i]
                    if not GAUGE_PX[0] * 0.6 <= gap <= GAUGE_PX[1] * 1.6 or abs(o[i] + o[j]) / 2 > reach:
                        continue
                    if z[i] @ z[j] < 0.5 * np.linalg.norm(z[i]) * np.linalg.norm(z[j]):
                        continue
                    beside = (np.abs(o - o[i]) <= OWN_PX) | (np.abs(o - o[j]) <= OWN_PX)     # a track's own two sides
                    rest = np.sort([r[k] for k in top if not beside[k]])[::-1]
                    low = min(r[i], r[j])
                    if len(rest) and low < CLEAREST * rest[0]:
                        continue
                    look = z[i] / np.linalg.norm(z[i]) + z[j] / np.linalg.norm(z[j])
                    found.append((float(low), pen, (float(o[i]), float(o[j])), look / np.linalg.norm(look)))
    found.sort(key=lambda f: -f[0])
    out = []
    for f in found:
        if all(abs(f[2][0] - g[2][0]) + abs(f[2][1] - g[2][1]) > 6 for g in out):
            out.append(f)
    return [(s, pen, off, look, lines, mask) for s, pen, off, look in out[:4]]


def _read(lines, mask, pencil, L, whole=None, marked=()):
    """One look at the whole field: (peaks, pairs, both tracks of each pair). whole and marked: _crossing. A track
    says whether it was found through the formation (crossing) and followed inside it too (inside)."""
    o, t, v, m = _profile(np.clip(lines, -CLIP, CLIP), mask, pencil, 0.5, 2.0)
    peaks = _peaks(_stand(v, m, MIN_ALONG * L / 2.0, 0.5), o)
    got = _pairs(peaks, pencil.reach) if len(peaks) >= 2 else None
    peaks, got, added = _crossing(lines, mask, whole, pencil, L, peaks, got, marked)
    tracks = []
    for i, j in got[3] if got else []:
        look = peaks[i][2] + peaks[j][2]
        look /= np.linalg.norm(look)
        how = {"crossing": (i, j) in added, "inside": added.get((i, j), False)}
        tr = _pair_tracks(*(whole if how["inside"] else (lines, mask)), pencil, (peaks[i][0], peaks[j][0]), look)
        tracks.append(tr and [dict(q, **how) for q in tr])
    return peaks, got, tracks


def _agrees(pencil, lines):
    """Whether marked lines (photo px) run the pencil's way: the middling one within HINT_DEG where it stands."""
    off = []
    for p, q in lines:
        d = (np.asarray(p, float) + q) / 2 - pencil.c
        t = float(d @ pencil.u)
        o = float(d @ pencil.n) / (1 + pencil.turn * t)
        a, b = pencil.at([o, o], [t - 1, t + 1])
        off.append(_apart(math.atan2(*(b - a)[::-1]), math.atan2(q[1] - p[1], q[0] - p[0])))
    return float(np.median(off)) <= HINT_DEG


def _off_mark(line, mark):
    """How far a mark's middle lies off a line, px."""
    (a, b), m = np.asarray(line, float), (np.asarray(mark[0], float) + mark[1]) / 2
    d = b - a
    return abs(float((m - a) @ [d[1], -d[0]])) / max(float(np.hypot(*d)), 1e-9)


def _clear_of(e, other):
    """Whether two tramlines keep apart all across the photo: they are parallel on the ground, so neither crosses nor
    overlaps the other in any photo that does not show the horizon between them."""
    (a, b), q = np.asarray(other["line"], float), np.asarray(e["line"], float)
    n = np.array([b[1] - a[1], a[0] - b[0]]) / max(float(np.hypot(*(b - a))), 1e-9)
    d = (q - a) @ n
    return bool(d[0] * d[1] > 0 and np.abs(d).min() > e["half_width_px"] + other["half_width_px"])


def _between(e, others):
    """Whether a tramline is as wide as those found at marks on each side of it allow (one found without a mark may be no
    tramline): across a photo the gauge only grows or only shrinks, so between two tramlines it lies between theirs
    (within ONE_GAUGE, as each is measured where it is seen)."""
    (a, b) = np.asarray(e["line"], float)
    n = np.array([b[1] - a[1], a[0] - b[0]]) / max(float(np.hypot(*(b - a))), 1e-9)
    at = sorted((float((np.mean(q["line"], axis=0) - a) @ n), q["half_width_px"]) for q in others)
    lo, hi = [q for q in at if q[0] < 0][-1:], [q for q in at if q[0] >= 0][:1]
    if not lo or not hi:
        return True
    g = sorted((lo[0][1], hi[0][1]))
    return g[0] / (1 + ONE_GAUGE) <= e["half_width_px"] <= g[1] * (1 + ONE_GAUGE)


def _entry(img, raw, luma, mask, field, pencil, mid, tr, look, strength, coarse, alike):
    """A followed pair measured and checked, as find() gives it; None if its line is not in the photo."""
    from geometry import tramlines as tl
    t = np.arange(-pencil.reach, pencil.reach + 1, 2.0)
    e = {"significance": round(float(strength), 2)}
    q = pencil.at(np.full(len(t), mid), t)
    q = q[((q >= 0) & (q <= [img.shape[1] - 1, img.shape[0] - 1])).all(1)]
    if len(q) < 2:
        return None
    e["line"] = [[round(float(c), 2) for c in p] for p in q[[0, -1]]]
    if tr is None:
        return dict(e, ok=False, why="a wheel track could not be followed")
    followed, (tr, by) = tr, _place(raw, luma, mask, tr, look, coarse)
    if tr is None:
        return dict(e, ok=False, why="its two tracks could not be told apart")
    e["alike"] = round(_alike(raw, _noise(raw, field), tr), 2)
    seen = [float(q["use"].sum() / max(q["read"].sum(), 1)) for q in followed]
    both = tr[0]["use"] & tr[1]["use"]
    if followed[0]["crossing"]:
        e["crossing"] = "read inside too, on a person's mark" if followed[0]["inside"] else "measured outside"
    e.update(placed_by=by, support=[round(q, 2) for q in seen], rms_px=[round(q["rms"], 3) for q in tr],
             contrast=round(float(np.median([np.median(q["strength"][q["use"]]) for q in tr])), 2))
    if min(seen) < MIN_SEEN or both.sum() < 6:
        return dict(e, ok=False, why="the tracks were not seen along enough of the line")
    if e["alike"] < alike:
        return dict(e, ok=False, why="its two tracks do not look alike: not one machine's pair")
    gap = np.linalg.norm(tr[0]["xy"][both] - tr[1]["xy"][both], axis=1)
    M = (tr[0]["xy"][both] + tr[1]["xy"][both]) / 2
    c = M.mean(0)
    d = np.linalg.svd(M - c, full_matrices=False)[2][0]
    k = tl._span(tuple(c), tuple(d), img.shape[1], img.shape[0], 1)
    e["line"] = [[round(float(q), 2) for q in c + d * kk] for kk in k]
    e.update(ok=True, half_width_px=round(float(np.median(gap)) / 2, 2), channel="lines", sign=1,
             tracks_px=[[[round(float(a), 2), round(float(b), 2)] for a, b in q["xy"][q["use"]]] for q in tr])
    return e


def find(img, area_circles=None, marked=None, seed=0, coarse=False):
    """All the field's tramlines: {"tramlines": [...], "why": None or why there are none, "gauge_px", "angle_deg"}.

    img: the photo (BGR). area_circles: closed outlines of the formation, photo px. marked: tramlines marked by
    hand, [(p, q)], if there are: they say which of the field's directions is meant (a headland or a road may
    show more strongly), and where to look again, along the mark itself, for one not found (looked_for in its entry).
    Where its tracks lie is still the photo's word. coarse: the photo's
    file keeps colour at half the detail (coarse_colour). Each tramline is as
    tramlines.snap gives it, in photo px: ok, line (its middle, across the photo), half_width_px, tracks_px (the
    points where each track was seen), support, rms_px, contrast, significance; ok is False, with why, for a pair
    that could not be followed. Strongest first."""
    longer = max(img.shape[:2])
    k = 1.0 if AS_IS[0] <= longer <= AS_IS[1] else WORK_PX / longer
    if k == 1:
        return _find(img, area_circles, marked, seed, coarse)
    im = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    kx, ky = im.shape[1] / img.shape[1], im.shape[0] / img.shape[0]

    def there(pts):
        return [((x + 0.5) * kx - 0.5, (y + 0.5) * ky - 0.5) for x, y in pts]

    def back(pts):
        return [[round((x + 0.5) / kx - 0.5, 2), round((y + 0.5) / ky - 0.5, 2)] for x, y in pts]
    out = _find(im, [there(c) for c in area_circles or []], [there(ln) for ln in marked or []], seed,
                coarse and k > 0.5)                                # made half as large, colour has all the detail left
    for e in out["tramlines"]:
        e["line"] = back(e["line"])
        if "tracks_px" in e:
            e["tracks_px"] = [back(t) for t in e["tracks_px"]]
        if "half_width_px" in e:
            e["half_width_px"] = round(e["half_width_px"] / k, 2)
        if "rms_px" in e:
            e["rms_px"] = [round(r / k, 3) for r in e["rms_px"]]
    if out["gauge_px"]:
        out["gauge_px"] = round(out["gauge_px"] / k, 2)
    return out


def _find(img, area_circles, marked, seed, coarse=False):
    """find() on a photo of a size the distances above are meant for."""
    from geometry import tramlines as tl
    if img.ndim == 2:
        img = np.repeat(img[..., None], 3, 2)
    area = tl.formation_area(area_circles, OUTSIDE) if area_circles else None
    area = None if area is None else np.array(area)
    L = max(img.shape[:2])
    best = None
    pencils = _direction(img, area, seed)
    if marked:
        meant = [p for p in pencils if _agrees(p, marked)]
        if not meant:                                            # not among the strongest: look that way only
            v = sum(np.exp(2j * math.atan2(q[1] - p[1], q[0] - p[0])) for p, q in marked)
            meant = [p for p in _direction(img, area, seed, float(np.angle(v) / 2)) if _agrees(p, marked)]
        pencils = meant                                          # none: each mark is still looked at by itself
    for pencil in pencils:
        lines, mask = _lines(img, area, pencil.angle, clip=CLIP_TRACK)
        whole = _lines(img, None, pencil.angle, clip=CLIP_TRACK) if area is not None else None
        peaks, got, tracks = _read(lines, mask, pencil, L, whole, marked)
        for _ in range(SETTLE):                                  # the tracks found sharpen the directions for the rest
            good = _good(tracks)
            if len(good) < 2:
                break
            p2 = _settle(pencil, good)
            r2 = _read(lines, mask, p2, L, whole, marked)
            if _seen(r2[2]) < _seen(tracks):
                break
            pencil, (peaks, got, tracks) = p2, r2
        if best is None or _seen(tracks) > best[0]:              # the direction with the most track to show for it
            best = _seen(tracks), pencil, peaks, got, tracks
    _, pencil, peaks, got, tracks = best or (0, None, [], None, [])
    raw = _channels(img)
    luma = _brightness(img)
    if pencil is None:
        out = {"tramlines": [], "why": None, "angle_deg": None, "gauge_px": None}
        nothing = "no wheel tracks run the way the tramlines are marked"
    else:
        mask, every = _lines(img, area, pencil.angle)[1], _lines(img, None, pencil.angle)[1]
        out = {"tramlines": [], "why": None, "angle_deg": math.degrees(pencil.angle) % 180, "gauge_px": None,
               "peaks": len(peaks), "pencil": [pencil.angle, pencil.turn, pencil.bow]}
        nothing = "no two lines alike a wheel gauge apart" if got is None else "no pair of tracks could be followed"
    pairs = got[3] if got else []
    crossed = any(tr and tr[0]["crossing"] for tr in tracks)     # else everything is as the crop outside alone gives it
    if got:
        out["gauge_px"] = float(got[1])
    for (i, j), tr in list(zip(pairs, tracks))[:MAX_TRAMS]:
        look = peaks[i][2] + peaks[j][2]
        e = _entry(img, raw, luma, every if tr and tr[0]["inside"] else mask, mask, pencil, (peaks[i][0] + peaks[j][0]) / 2, tr,
                   look / np.linalg.norm(look), min(peaks[i][1], peaks[j][1]), coarse, ALIKE if crossed else UNLIKE)
        if e:
            out["tramlines"].append(e)
    for mark in marked or ():                                    # a mark with no tramline found at it: looked at by itself
        if any(e["ok"] and _off_mark(e["line"], mark) <= MARK_OFF * L for e in out["tramlines"]):
            continue
        good = []
        for strength, pen, offs, look, ln, mk in _at_mark(img, area, mark, L):
            tr = _pair_tracks(ln, mk, pen, offs, look)
            e = _entry(img, raw, luma, mk, mk, pen, sum(offs) / 2, tr and [dict(q, crossing=False, inside=False) for q in tr],
                       look, strength, coarse, ALIKE)
            others = [q for q in out["tramlines"] if q["ok"]]
            vouched = [q for q in others if any(_off_mark(q["line"], m) <= MARK_OFF * L for m in marked)]
            if e and e["ok"] and all(_clear_of(e, q) for q in others) and _between(e, vouched):
                good.append(dict(e, looked_for="at a person's mark"))
        if not good:
            continue
        wide = [g["half_width_px"] for g in good if g["significance"] >= UNSURE * good[0]["significance"]]
        if max(wide) > (1 + ONE_GAUGE) * min(wide):              # a broad track's two sides can pass for two tracks
            good[0].update(ok=False, why="two pairs of lines at the mark, of different widths, show as well as each other")
        out["tramlines"].append(good[0])
    ok = [e for e in out["tramlines"] if e["ok"]]
    if len(ok) >= 3:
        mid = float(np.median([e["contrast"] for e in ok]))
        for e in ok:
            if e["contrast"] < FAINT * mid and min(e["support"]) < PATCHY:
                e["ok"], e["why"] = False, "patchy, and much fainter than the field's other tramlines"
    if not any(e["ok"] for e in out["tramlines"]):
        out["why"] = nothing
    return out
