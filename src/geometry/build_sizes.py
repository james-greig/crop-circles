"""Flattened area and edge length of the timed builds that count toward T-A1.

    ~/research/crop-circles-env/bin/python src/geometry/build_sizes.py

For each build in data/reference/timed_builds.csv that counts and has a size,
this draws what its plan or aerial photo shows, on the ground's scale, and
writes data/reference/build_sizes.csv:

- area: crop left flattened (m2).
- edge: the whole line between flattened and standing crop (m), so a path has
  two edges. Tramlines are left out of both.

Each has a best value and a low-high range. The range is the widest given by
the reported sizes and by the outlines the source allows, taken
together (every outline at the smallest and largest scale); it is a judged range, not a confidence interval. These are sizes for a work
model, not traces: some shapes are taken as round or square to correct the
view, and the CSV says where. Nothing here may be used to test geometry.

The plans and photos are not in the repository. They are read from the
private cache (crop-circles-cache/timed_builds), under the file names in each
row's geometry_urls. Coordinates below are in the pixels of the view named.
"""
import csv
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from skimage.measure import perimeter_crofton

ROOT = Path(__file__).resolve().parents[2]
CACHE = Path.home() / "research/crop-circles-cache/timed_builds"
OUT = ROOT / "data/reference/build_sizes.csv"
FT = 0.3048
K = 4  # drawing pixels per source pixel


class Sheet:
    """A mask of flattened crop, drawn K times finer than the source."""

    def __init__(self, w, h):
        self.m = np.zeros((h * K, w * K), np.uint8)

    def disc(self, x, y, r, v=1):
        cv2.circle(self.m, (round(x * K), round(y * K)), round(r * K), v, -1)

    def ring(self, x, y, outer, inner, v=1):
        """A band between two radii, without touching what is inside it."""
        t = np.zeros_like(self.m)
        cv2.circle(t, (round(x * K), round(y * K)), round(outer * K), 1, -1)
        cv2.circle(t, (round(x * K), round(y * K)), round(inner * K), 0, -1)
        self.m[t == 1] = v

    def poly(self, pts, v=1):
        cv2.fillPoly(self.m, [np.round(np.array(pts, float) * K).astype(np.int32)], v)

    def line(self, pts, width, v=1):
        cv2.polylines(self.m, [np.round(np.array(pts, float) * K).astype(np.int32)],
                      False, v, max(1, round(width * K)))


def size(mask, metres_per_px, k=K):
    """(area m2, edge m) of a mask with k drawing pixels per source pixel."""
    mask = np.pad(mask, 2)
    s = metres_per_px / k
    return float(mask.sum()) * s * s, float(perimeter_crofton(mask, 4)) * s


def image(name):
    from PIL import Image
    return np.array(Image.open(CACHE / name).convert("RGB")).astype(int)


def enlarge(mask):
    big = cv2.resize(mask.astype(np.float32), None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    return (big > 0.5).astype(np.uint8)


# Each build returns [(mask, metres per source pixel), ...], the best first.

def tb03():
    """Photo made upright by taking the central disc as round. Radii in pixels."""
    span = 955
    def draw(tiny, small):
        s = Sheet(2450, 600)
        s.disc(200, 200, 170)
        s.disc(200, 200, 66, 0)
        for a in (90, 210, 330):  # three standing arms, each with a slot
            c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
            at = lambda u, v: (200 + u * c - v * n, 200 + u * n + v * c)
            s.poly([at(55, -32), at(140, -32), at(140, 32), at(55, 32)], 0)
            s.poly([at(85, -10), at(128, -10), at(128, 10), at(85, 10)])
        for i in range(9):
            s.disc(480 + 200 * i, 100, 86)
        for i in range(27):
            s.disc(60 + 88 * i, 440, small)
        for i in range(63):
            s.disc(30 + 38 * i, 550, tiny)
        return s.m
    best = draw(16, 39)
    return [(best, 200 * FT / span), (best, 150 * FT / span),
            (draw(12, 36), 190 * FT / span), (draw(18, 41), 200 * FT / span)]


def tb04():
    """Drawn on the photo after laying it over the plan by nine shared points
    (within 14 of the plan's 673-pixel length). The car is 984 pixels long."""
    body = [(80, 270), (100, 245), (150, 215), (200, 190), (310, 165), (400, 122), (480, 85), (560, 68), (620, 64),
            (740, 73), (920, 84), (980, 88), (1005, 115), (1040, 180), (1030, 205), (1032, 250), (1048, 262),
            (1060, 300), (1062, 355), (1015, 368), (1000, 330), (960, 292), (920, 283), (880, 292), (850, 325),
            (838, 375), (355, 381), (340, 335), (310, 295), (265, 276), (220, 280), (185, 305), (172, 345),
            (158, 380), (90, 356), (90, 300), (80, 290)]
    front = [(345, 188), (385, 150), (470, 105), (560, 78), (655, 78), (640, 188)]
    middle = [(668, 78), (850, 92), (890, 183), (668, 187)]
    rear = [(860, 95), (930, 100), (965, 115), (985, 145), (982, 175), (965, 183), (893, 184)]
    def draw(spokes, sill):
        s = Sheet(1130, 480)
        s.poly(body)
        for w in (front, middle, rear):
            s.poly(w, 0)
        s.poly([(98, 262), (138, 258), (138, 290), (95, 290)], 0)
        s.poly([(812, 243), (880, 238), (1032, 236), (1032, 250), (900, 253)], 0)
        s.line([(328, 296), (870, 291)], sill, 0)
        for x, y in ((258, 358), (926, 360)):
            s.ring(x, y, 72, 53)
            for i in range(spokes):
                a = 2 * math.pi * i / spokes
                s.line([(x + 12 * math.cos(a), y + 12 * math.sin(a)), (x + 53 * math.cos(a), y + 53 * math.sin(a))], 12)
        return s.m
    px = 350 * FT / 984
    best = draw(7, 7)
    return [(best, px), (draw(0, 5), px), (draw(7, 9), px), (best, px * 1.03),
            # the stated height, 110 ft, against 375 pixels
            (best, math.sqrt(350 * 110 / (984 * 375)) * FT)]


def tb05():
    """The plan's own dimensions, in feet from the circle's centre."""
    px = 140 / 599
    ox, oy = 1197.5, 1132.5
    f = lambda pts: [((x - ox) * px + 75, (y - oy) * px + 75) for x, y in pts]
    outline = [(1012, 950), (1170, 950), (1133, 985), (1133, 1070), (1263, 1070), (1263, 985), (1225, 950),
               (1388, 950), (1354, 985), (1354, 1282), (1388, 1315), (1225, 1315), (1263, 1282), (1263, 1147),
               (1133, 1147), (1133, 1282), (1170, 1315), (1012, 1315), (1043, 1282), (1043, 985)]
    grooves = [[(1097, 985), (1097, 1282)], [(1300, 985), (1300, 1282)], [(1097, 1105), (1300, 1105)],
               [(1012, 950), (1097, 985), (1170, 950)], [(1225, 950), (1300, 985), (1388, 950)],
               [(1012, 1315), (1097, 1282), (1170, 1315)], [(1225, 1315), (1300, 1282), (1388, 1315)],
               [(1263, 1070), (1300, 1105), (1263, 1147)]]
    def draw(width):
        s = Sheet(150, 150)
        s.disc(75, 75, 70)
        s.poly(f(outline), 0)
        for g in grooves if width else []:
            s.line(f(g), width)
        return s.m
    return [(draw(w), FT * s) for s in (1, 0.98, 1.02) for w in (1.3, 0, 2)]


def tb06():
    """Standing shapes are the plan's grey fill; the ring outside them is flattened."""
    a = image("levellers_con_diag_02.gif")
    grey = (abs(a - [76, 76, 112]).sum(axis=2) < 60).astype(np.uint8)
    out = []
    for close in (3, 2, 4):
        m = cv2.morphologyEx(grey, cv2.MORPH_CLOSE, np.ones((close, close), np.uint8))
        m = (cv2.GaussianBlur(enlarge(m).astype(np.float32), (0, 0), 6) > 0.5).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(1 - m)
        for i in range(1, n):  # fill pinholes in the grey
            if st[i][4] < 60 * K * K:
                m[lab == i] = 1
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        for i in range(1, n):
            if st[i][4] < 100 * K * K:
                m[lab == i] = 0
        disc = np.zeros_like(m)
        cv2.circle(disc, (round(184.5 * K), round(160.5 * K)), round(144 * K), 1, -1)
        out.append(disc & (1 - m))
    px = 100 * FT / 144
    return [(m, px * s) for s in (1, 0.98, 1.02) for m in out]


def tb08():
    """Photo made upright by the square's corners; the circle then comes out
    round, as a check. The square is 700 pixels, the spiral's pitch 41."""
    def draw(share):
        s = Sheet(1000, 1000)
        s.disc(500, 500, 495)
        pitch, w = 41, 41 * share
        lo, hi = 150 + w / 2, 850 - w / 2
        x0, y0, x1, y1 = lo, lo, hi, hi
        pts = [(x0, y1)]
        while x1 - x0 > pitch and y1 - y0 > pitch:
            pts += [(x0, y0), (x1, y0), (x1, y1), (x0 + pitch, y1)]
            x0, y0, x1, y1 = x0 + pitch, y0 + pitch, x1 - pitch, y1 - pitch
            pts[-1] = (x0, y1 + pitch)
        s.line(pts, w, 0)
        return s.m
    px = 200 * FT / 990
    return [(draw(0.5), px), (draw(0.4), px), (draw(0.6), px), (draw(0.5), px * 0.95), (draw(0.5), px * 1.05)]


def tb09():
    """Photo made upright by taking the outer circle as round (radius 450)."""
    def draw(w, inner):
        s = Sheet(1100, 1100)
        s.disc(550, 550, 450)
        for x, y in ((328, 356), (563, 357), (805, 360), (440, 457), (679, 460)):
            s.ring(x, y, 111, inner, 0)
        top, bot, h = 592 + w / 2, 711 - w / 2, w / 2
        letters = [[(217 + h, top), (217 + h, bot), (296, bot)],
                   [(430 + h, bot), (430 + h, top), (532 - h, bot), (532 - h, top)],
                   [(790 + h, bot), (790 + h, top), (895 - h, bot), (895 - h, top)]]
        for l in letters:
            s.line(l, w, 0)
        for x in (358, 722):  # the two Os
            cv2.ellipse(s.m, (x * K, 651 * K), (round((54 - h) * K), round((60 - h) * K)), 0, 0, 360, 0, round(w * K))
        s.line([(556 + h, top), (556 + h, bot), (610, bot), (645 - h, 675), (645 - h, 628), (610, top), (556 + h, top)], w, 0)
        t, b = 752 + h, 868 - h
        for x in (345, 655):  # the two 2s
            s.line([(x + 5, t + 15), (x + 35, t), (x + 70, t + 10), (x + 70, t + 35), (x + 15, b), (x + 90, b)], w, 0)
        cv2.ellipse(s.m, (490 * K, 810 * K), (round((45 - h) * K), round((58 - h) * K)), 0, 0, 360, 0, round(w * K))
        s.line([(565, t + 15), (610, t), (610, 868)], w, 0)
        return s.m
    px = 205 * FT / 900
    return [(draw(28, 82), px), (draw(23, 86), px), (draw(33, 78), px),
            (draw(28, 82), px * 0.97), (draw(28, 82), px * 1.03)]


def tb19():
    """The plan is a picture of the finished design: white flattened, black standing."""
    a = image("randjdiagram.gif").mean(axis=2)
    black = enlarge(a < 90)
    y, x = np.nonzero(a[:, 3:-3] > 200)
    keep = np.hypot(x + 3 - 152, y - 150.5) < 130
    cx, cy, r = 152.0, 150.5, 125.5
    disc = np.zeros_like(black)
    cv2.circle(disc, (round(cx * K), round(cy * K)), round(r * K), 1, -1)
    assert keep.sum() > 0.6 * math.pi * r * r
    m = disc & (1 - black)
    grown = cv2.dilate(black, np.ones((3, 3), np.uint8))
    # rows a team could have run together, which halves much of the edge
    joined = cv2.morphologyEx(black, cv2.MORPH_CLOSE, np.ones((3 * K, 1), np.uint8))
    px = 250 * FT / (2 * r)
    return [(m, px), (disc & (1 - grown), px), (disc & (1 - joined), px), (m, px * 0.96), (m, px * 1.04)]


# Winton: circles (x, y, radius) on the photo made upright by its central disc.
WINTON = [(572, 422, 75), (597, 320, 37), (628, 283, 18), (910, 685, 83), (1022, 758, 42), (1062, 820, 21),
          (465, 857, 95), (325, 908, 48), (248, 897, 23), (665, 457, 22), (520, 503, 25), (457, 720, 24),
          (835, 582, 23), (822, 755, 24), (597, 850, 27)]
WINTON_SMALL = [
    (577, 282), (593, 276), (641, 263), (655, 271), (669, 277), (651, 285), (634, 306), (631, 340), (620, 355),
    (637, 367), (644, 382), (651, 400), (656, 422), (551, 347), (534, 342), (518, 359), (506, 370), (492, 472),
    (550, 493), (631, 472), (700, 474), (722, 480), (741, 491), (775, 526), (788, 537), (803, 553), (869, 586),
    (826, 616), (992, 655), (1002, 669), (1005, 692), (1025, 702), (994, 705), (817, 711), (856, 761), (782, 777),
    (762, 788), (748, 798), (925, 773), (941, 772), (960, 767), (976, 780), (1007, 806), (1023, 811), (1070, 765),
    (1070, 782), (1046, 849), (1079, 849), (1064, 862), (1044, 873), (1022, 869), (497, 535), (481, 554), (476, 573),
    (462, 632), (456, 654), (457, 676), (427, 751), (486, 745), (371, 801), (352, 822), (356, 849), (277, 863),
    (295, 850), (238, 820), (224, 840), (221, 865), (214, 888), (262, 924), (267, 944), (375, 925), (378, 949),
    (351, 959), (401, 953), (421, 962), (563, 815), (564, 887), (634, 833), (660, 834), (682, 828)]


def tb22():
    def draw(r, extra=0):
        s = Sheet(1300, 1300)
        s.disc(650, 655, 170)
        s.disc(668, 622, 83, 0)
        for x, y, q in ((609, 712, 17), (743, 684, 13), (604, 552, 8), (561, 758, 8)):
            s.disc(x, y, q, 0)
        for c in WINTON:
            s.disc(*c)
        for x, y in WINTON_SMALL:
            s.disc(x, y, r)
        for i in range(extra):  # circles the makers count but the photo does not show
            s.disc(20 + 25 * (i % 50), 20 + 25 * (i // 50), r)
        return s.m
    px = 300 * FT / 885  # between the longest span (868) and the circle through the tips (904)
    return [(draw(6.5), px), (draw(5), 300 * FT / 904), (draw(8, 150 - 16 - len(WINTON_SMALL)), 300 * FT / 868)]


def tb33():
    """The makers' drawing of the finished design: black standing, white flattened."""
    a = image("imptriangle.gif").mean(axis=2)
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > 128).astype(np.uint8))
    white = lab == 1 + int(np.argmax(st[1:, 4]))
    x, y, w, h = st[1 + int(np.argmax(st[1:, 4]))][:4]
    if w > 295:  # the page's white border, joined to nothing
        raise ValueError("picked the border")
    m = enlarge(white)
    disc = np.zeros_like(m)
    cv2.circle(disc, (round((x + w / 2) * K), round((y + h / 2) * K)), round(w / 2 * K), 1, -1)
    m &= disc
    px = 300.15 * FT / w
    kernel = np.ones((5, 5), np.uint8)
    return [(m, px), (cv2.erode(m, kernel) | (m & (1 - cv2.erode(disc, np.ones((9, 9), np.uint8)))), px),
            (cv2.dilate(m, kernel) & disc, px), (m, px * 0.98), (m, px * 1.02)]


def tb34():
    """The plan's black shapes, in its own pixels; 230 of them are the 114 m length."""
    def draw(path, ring):
        s = Sheet(400, 400)
        for x, y, r in ((200, 91.5, 7), (200, 132, 3.7), (200, 198, 12.2), (176, 231, 3.5), (200, 264.5, 10.2),
                        (200, 305, 6), (214.5, 112, 1.8), (214.5, 153, 2)):
            s.disc(x, y, r)
        for x, y, r in ((200, 91.5, 10.5), (200, 132, 12), (200, 198, 19.5), (176, 231, 7.2)):
            s.ring(x, y, r + ring / 2, r - ring / 2)
        for p in ([(200, 102.5), (200, 120)], [(200, 145), (200, 186)], [(200, 274.5), (200, 299)],
                  [(213, 216), (223, 230), (232.5, 224)], [(218, 223), (222, 219)],
                  [(197, 280), (197, 284)], [(203.5, 280), (203.5, 284)]):
            s.line(p, path)
        return s.m
    px = 114 / 230
    return [(draw(1.6, 1.3), px), (draw(1.0, 1.0), px * 0.95), (draw(2.2, 2.0), px * 1.05)]


BUILDS = {
    "TB03": (tb03, "aerial", "poor", "central disc taken as round; 100 circles counted, sized by group; the reported spans of 150 and 200 ft set the range"),
    "TB04": (tb04, "plan+aerial", "fair", "photo laid over the plan and drawn by hand; the stated length sets the scale, as the stated height (110 ft) does not fit the plan's shape and only sets the low end"),
    "TB05": (tb05, "plan", "fair", "the plan's marked dimensions, good for area; the edge is unsure: the narrow paths inside the letter are on the photo, their width judged"),
    "TB06": (tb06, "plan", "fair", "the plan's marked radii (100 ft) and its shaded standing shapes"),
    "TB08": (tb08, "aerial", "fair", "square taken as square, after which the outer circle comes out round; equal flattened and standing bands, as on the plan"),
    "TB09": (tb09, "aerial", "fair", "outer circle taken as round; rings and letters drawn by hand; the ground under the pasted newspaper logo taken as flattened"),
    "TB19": (tb19, "plan", "fair", "the plan as drawn; how finely its rows were cut in the field is not known, which matters to the edge"),
    "TB22": (tb22, "aerial", "fair", "central disc taken as round; 80 small circles seen, up to 134 if the makers' 150 in all is right"),
    "TB33": (tb33, "plan", "good", "the makers' drawing of the finished design, at the stated 300 ft"),
    "TB34": (tb34, "plan", "poor", "the plan at the stated 114 m; paths are under a metre wide and about 1.5 pixels on the plan"),
}
FIELDS = ["build_id", "area_m2", "area_low", "area_high", "edge_m", "edge_low", "edge_high",
          "measured_from", "quality", "method"]


def main():
    rows = []
    for bid, (draw, source, quality, method) in BUILDS.items():
        got = draw()
        if "--save" in sys.argv:
            cv2.imwrite(str(Path(sys.argv[-1]) / f"{bid}.png"), got[0][0] * 255)
        sizes = [size(m, px) for m, px in got]
        scales = [px for _, px in got]
        sizes += [size(m, px) for m, _ in got for px in (min(scales), max(scales))]
        area, edge = zip(*sizes)
        r = lambda v: int(float(f"{v:.3g}"))
        rows.append([bid, r(area[0]), r(min(area)), r(max(area)), r(edge[0]), r(min(edge)), r(max(edge)),
                     source, quality, method])
        print(*rows[-1][:9])
    with OUT.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(FIELDS)
        w.writerows(rows)


if __name__ == "__main__":
    main()
