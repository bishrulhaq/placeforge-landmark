"""Dufferin Terrace and what stands on it: the timber deck on its stone wall, the green iron railing, the six kiosks with
striped roofs, lamps and benches, the Champlain monument, the UNESCO monument and its flags, the funicular down to
Petit-Champlain (its two cabins run), the Governors' Promenade, the mapped cannons and the monuments round it.

Places: OpenStreetMap nodes and ways; heights: HRDEM lidar; looks: refs/cc_24, cc_25, cc_31 (Wikimedia Commons).
The winter toboggan slide at the south end is slide.py.
Scene metres, z = height above sea level - 56 (the deck)."""
import json, math, os, random
import bpy
import pf_core as pf
import pf_city as city
from town import M, material, materials, ngon, rect, flagpole, flag_colours, plate, window, inside, srgb
import slide
import street

PI = math.pi
DECK = 0.30
# the deck: east edge over the cliff (from the lidar), then the west edge back
EAST = [(-308, 94), (-290, 95), (-255, 94), (-225, 91), (-210, 89), (-195, 80), (-170, 76), (-130, 72), (-105, 69), (-92, 77), (-60, 76),
        (-30, 72), (0, 68), (30, 66), (60, 65), (95, 66), (108, 58), (122, 42)]
WEST = [(-308, 82), (-290, 82), (-250, 80), (-210, 72), (-170, 62), (-130, 55), (-90, 48), (-50, 40), (-30, 40), (-10, 45), (20, 40),
        (60, 36), (100, 30), (122, 30)]
KIOSKS = [(42, 112, 4.0), (48, -41, 4.6), (70, 12, 4.6), (77, -87, 4.6), (87, -201, 4.6), (87, -301, 4.6)]
FUNI = ((64.0, 81.8), (108.0, 81.2))
TRACKS = (80.1, 83.3)


def interp(tab, y):
    if y <= tab[0][0]:
        return tab[0][1]
    for (y0, x0), (y1, x1) in zip(tab, tab[1:]):
        if y <= y1:
            return x0 + (x1 - x0) * (y - y0) / (y1 - y0)
    return tab[-1][1]


POLY = [(x, y) for y, x in EAST] + [(x, y) for y, x in WEST[::-1]]


def mats():
    materials()
    for k, c, r, m, g in (("tw_board_a", (166, 160, 150), .85, 0, 0), ("tw_board_b", (152, 146, 137), .85, 0, 0), ("tw_board_c", (176, 170, 160), .85, 0, 0),
                          ("tw_green", (40, 74, 60), .5, .3, 0), ("tw_kwhite", (232, 234, 228), .6, .1, .08), ("tw_kgreen", (112, 138, 126), .6, .1, .03),
                          ("tw_globe", (244, 240, 226), .3, 0, 1.6), ("tw_bronze", (62, 68, 56), .45, .6, 0), ("tw_granite", (196, 192, 184), .8, 0, .15),
                          ("tw_skylight", (104, 124, 126), .12, .2, .15), ("tw_rail_bed", (78, 72, 66), .9, 0, 0), ("tw_steel", (140, 142, 146), .35, .8, 0)):
        material(k, c, r, m, glow=g)
    # the terrace's retaining wall: dark grey stone in courses (cc_01, cc_06), drawn stone by stone by the page
    material("tw_wall", (128, 120, 108), 0.92, glow=0.05)
    material("tw_wall_d", (112, 104, 94), 0.92, glow=0.04)


def funi_z():
    """Ground at the two ends of the funicular's ramp."""
    return pf.gz(63.0, 81.5), pf.gz(112.0, 81.2)


# ------------------------------------------------------------------ the ground under it
def shape_ground():
    """Level the ground under the deck (so walkers stand on the boards) and give the funicular one even slope."""
    T = pf.TERRAIN
    if not T or not T.get("fine"):
        return
    g = T["fine"]
    z = g["z"]
    s = T["scale"]
    zt, zb = funi_z()
    n = 0
    for j in range(g["ny"]):
        y = g["y0"] + j * g["step"]
        if not -310 <= y <= 125:
            continue
        for i in range(g["nx"]):
            x = g["x0"] + i * g["step"]
            if 20 <= x <= 115 and 74 <= y <= 88 and FUNI[0][0] < x < FUNI[1][0] + 2:
                t = min(max((x - FUNI[0][0]) / (FUNI[1][0] - FUNI[0][0]), 0.0), 1.0)
                z[j, i] = (zt + (zb - zt) * t) / s
                g["dry"][j, i] = z[j, i]
                n += 1
            elif interp(WEST, y) <= x <= interp(EAST, y) - 1.0:
                z[j, i] = 0.10 / s
                g["dry"][j, i] = z[j, i]
                n += 1
    lawn_smooth(g)
    # the funicular's bed: the page's ground (coarser than these points) pushed up through the sleepers, so it lies lower
    for j in range(g["ny"]):
        if not 74 <= g["y0"] + j * g["step"] <= 89:
            continue
        for i in range(g["nx"]):
            if FUNI[0][0] + 1 < g["x0"] + i * g["step"] < FUNI[1][0] - 1:
                z[j, i] -= 0.5 / s
                g["dry"][j, i] = z[j, i]
    pf.log("terrace: %d ground points levelled for the deck and the funicular" % n)


def lawn_smooth(g, y0=-125.0, y1=0.0, reach=55.0):
    """The lawn between the terrace and the hotel: the lidar steps there fold into sharp creases that read, under snow, as
    a heaped mound. The slope and its height stay (they are surveyed); only the folds are eased, feathered at the edges."""
    z = g["z"]
    cells = []
    for j in range(g["ny"]):
        y = g["y0"] + j * g["step"]
        if not y0 < y < y1:
            continue
        for i in range(g["nx"]):
            d = interp(WEST, y) - (g["x0"] + i * g["step"])          # metres inland of the terrace's edge
            if 1.0 < d < reach:
                cells.append((j, i, min((y - y0) / 20.0, (y1 - y) / 15.0, (reach - d) / 15.0, 1.0)))
    for _ in range(5):
        new = [(j, i, z[j, i] + (z[j - 1:j + 2, i - 1:i + 2].mean() - z[j, i]) * w) for j, i, w in cells]
        for j, i, v in new:
            z[j, i] = v
            g["dry"][j, i] = v


def on_slide(x, y):
    """The ground the toboggan slide, its tower and its stairs stand on."""
    return -303 < y < -198 and 60.5 < x < (74.0 if y < -283 else 81.0)


def install():
    if getattr(city.Map, "_tw_terrace", False):
        return
    city.Map._tw_terrace = True
    shape_ground()
    orig = city.Map.__init__

    def init(self, path):
        orig(self, path)
        drop = lambda x, y: (interp(WEST, y) - 2 < x < interp(EAST, y) + 2 and -310 < y < 122) or (62 < x < 112 and 74 < y < 89) or on_slide(x, y)
        self.trees = [t for t in self.trees if not drop(t[0], t[1])]
        self.points = [p for p in self.points if not (p.get("k") in ("bench", "lamp") and drop(p["x"], p["y"]))]
        for x in range(68, 108, 6):                              # no trees in the funicular's cut
            self.keep_out.append((float(x), 81.5, 5.5))

    city.Map.__init__ = init

    finish = city.finish

    def clear_view(mp, B, trees, rng):
        """No tree on the deck, and none below it tall enough to hide the river from the railing."""
        def fit(t):
            """The tree, a smaller one if it would hide the river from the railing, or None on the deck."""
            x, y = t[0], t[1]
            if on_slide(x, y):
                return None
            if not (-310 < y < 125 and interp(WEST, y) - 1 < x < interp(EAST, y) + 32):
                return t
            if x < interp(EAST, y) + 1:
                return None
            k = (-1.0 - pf.gz(x, y)) / 13.0                      # a tree of scale 1 is about 13 m
            if t[3] <= k:
                return t
            return (t[0], t[1], t[2], k, t[4], t[5]) if k >= 0.3 else None
        old = list(getattr(mp, "extra_trees", None) or [])
        kept = [u for u in map(fit, trees) if u]
        mp.extra_trees = [u for u in map(fit, old) if u]
        pf.log("terrace: %d trees cleared from the deck and the view" % (len(trees) - len(kept) + len(old) - len(mp.extra_trees)))
        out = finish(mp, B, kept, rng)
        snow_banks()                                             # the map's layers lie on the ground only from here on
        return out

    city.finish = clear_view


# ------------------------------------------------------------------ deck, wall, railing
def deck(b):
    r = random.Random(3)
    y = -308.0
    k = 0
    while y < 122.0 - 1e-6:
        y1 = min(y + 0.75, 122.0)
        tone = ("tw_board_a", "tw_board_b", "tw_board_a", "tw_board_c")[(k * 7 + k // 3) % 4]
        w0, w1, e0, e1 = interp(WEST, y), interp(WEST, y1), interp(EAST, y), interp(EAST, y1)
        b.quad((w0, y, DECK), (e0, y, DECK), (e1, y1, DECK), (w1, y1, DECK), tone)
        y, k = y1, k + 1
    # the deck's edge board all round
    for i in range(len(POLY)):
        (ax, ay), (bx, by) = POLY[i], POLY[(i + 1) % len(POLY)]
        b.quad((ax, ay, -0.3), (bx, by, -0.3), (bx, by, DECK), (ax, ay, DECK), "tw_green")


def walls(b):
    """The stone wall that carries the terrace, with its buttresses."""
    edge = [(x, y) for y, x in EAST]
    for (ax, ay), (bx, by) in zip(edge, edge[1:]):
        L = math.hypot(bx - ax, by - ay)
        n = max(1, int(L // 5))
        for i in range(n):
            P = lambda f: (ax + (bx - ax) * f, ay + (by - ay) * f)
            p, q = P(i / n), P((i + 1) / n)
            foot = lambda v: max(min(pf.gz(v[0] + 4.0, v[1]), -4.0), -11.0) if not 74 < v[1] < 89 else -5.0
            b.quad((p[0] + .2, p[1], foot(p)), (q[0] + .2, q[1], foot(q)), (q[0] - .1, q[1], -0.3), (p[0] - .1, p[1], -0.3), "tw_wall")
            b.quad((p[0] - .1, p[1], -0.3), (q[0] - .1, q[1], -0.3), (q[0] + .35, q[1], -0.3), (p[0] + .35, p[1], -0.3), "tw_trim")
        m = max(1, int(L // 11))
        for i in range(m):
            f = (i + 0.5) / m
            x, y = ax + (bx - ax) * f, ay + (by - ay) * f
            if 72 < y < 91:
                continue
            z = max(min(pf.gz(x + 4.0, y), -4.0), -11.0) - 0.5
            th = math.atan2(by - ay, bx - ax)
            b.prism(rect((x + 0.55, y), 1.1, 0.75, th), z, -1.6, "tw_wall_d")


def railing(b):
    edge = [(x - 0.25, y) for y, x in EAST]
    lamps, benches = [], []
    s_total = 0.0
    for (ax, ay), (bx, by) in zip(edge, edge[1:]):
        L = math.hypot(bx - ax, by - ay)
        t = ((bx - ax) / L, (by - ay) / L)
        nx, ny = t[1], -t[0]                                       # east, over the river
        th = math.atan2(t[1], t[0])
        mid = ((ax + bx) / 2, (ay + by) / 2)
        if not (72 < mid[1] < 89 and L < 5):
            for z, h in ((DECK + 1.08, 0.09), (DECK + 0.84, 0.05), (DECK + 0.14, 0.05)):
                b.prism(rect(mid, L / 2, 0.045, th), z - h / 2, z + h / 2, "tw_green")
        n = max(1, int(L / 0.42))
        for i in range(n):
            u = (i + 0.5) * L / n
            x, y = ax + t[0] * u, ay + t[1] * u
            post = i % 6 == 0
            w, h = (0.07, 1.24) if post else (0.022, 1.02)
            for sg in (1, -1):
                q = [(x - t[0] * w * sg + nx * .03 * sg, y - t[1] * w * sg + ny * .03 * sg), (x + t[0] * w * sg + nx * .03 * sg, y + t[1] * w * sg + ny * .03 * sg)]
                b.quad((*q[0], DECK), (*q[1], DECK), (*q[1], DECK + h), (*q[0], DECK + h), "tw_green")
        u = -s_total % 8.0
        while u < L:
            x, y = ax + t[0] * u, ay + t[1] * u
            k = int(round((s_total + u) / 8.0))
            if not any(math.hypot(x - kx, y - ky) < kr + 2.5 for kx, ky, kr in KIOSKS) and not 72 < y < 91:
                if k % 3 == 0:
                    lamps.append((x - nx * 0.8, y - ny * 0.8))
                else:
                    benches.append((x - nx * 1.5, y - ny * 1.5, th))
            u += 8.0
        s_total += L
    return lamps, benches


def lamp(b, x, y, z=DECK):
    """The terrace's green posts with three white globes."""
    pf.glow(x, y, z + 3.4, height=3.4, k=0.8)
    b.prism(ngon((x, y), 0.17, 6), z, z + 0.6, "tw_green", top=False)
    b.prism(ngon((x, y), 0.07, 6), z + 0.6, z + 3.3, "tw_green", top=False)
    for dx, dz in ((0.0, 3.75), (0.42, 3.05), (-0.42, 3.05)):
        if dx:
            b.prism(rect((x + dx / 2, y), abs(dx) / 2, 0.035, 0.0), z + dz - 0.22, z + dz - 0.16, "tw_green")
        c = (x + dx, y)
        for r0, r1, z0, z1 in ((0.09, 0.17, -0.21, -0.13), (0.17, 0.21, -0.13, 0.0), (0.21, 0.17, 0.0, 0.13), (0.17, 0.07, 0.13, 0.22)):
            b.frustum(ngon(c, r0, 10), ngon(c, r1, 10), z + dz + z0, z + dz + z1, "tw_globe")


def bench(b, x, y, th, z=DECK):
    co, si = math.cos(th), math.sin(th)
    nx, ny = si, -co                                               # the sitter looks over the river
    b.prism(rect((x, y), 1.0, 0.25, th), z + 0.40, z + 0.48, "tw_green")
    b.prism(rect((x - nx * 0.28, y - ny * 0.28), 1.0, 0.04, th), z + 0.55, z + 0.95, "tw_green")
    for s in (-0.85, 0.85):
        b.prism(rect((x + co * s, y + si * s), 0.04, 0.28, th), z, z + 0.62, "tw_iron", top=None)


def kiosk(b, x, y, r, z=DECK):
    """An open round pavilion: eight thin green columns, a lace valance and a swept roof in white and green stripes."""
    ph = PI / 8
    b.prism(ngon((x, y), r + 0.2, 16), z - 0.1, z + 0.18, "tw_board_b")
    cols = ngon((x, y), r - 0.45, 8, ph)
    for i, (cx, cy) in enumerate(cols):
        b.prism(ngon((cx, cy), 0.09, 6), z + 0.18, z + 3.3, "tw_green", top=False)
        nx_, ny_ = cols[(i + 1) % 8]
        th = math.atan2(ny_ - cy, nx_ - cx)
        L = math.hypot(nx_ - cx, ny_ - cy)
        mid = ((cx + nx_) / 2, (cy + ny_) / 2)
        if i % 4:
            for zz in (1.05, 0.62, 0.3):
                b.prism(rect(mid, L / 2, 0.035, th), z + zz - 0.03, z + zz + 0.03, "tw_green")
        for s, e in ((0.16, 1), (0.84, -1)):                       # the brackets under the eaves
            px, py = cx + (nx_ - cx) * s, cy + (ny_ - cy) * s
            q = [(cx, cy, z + 2.7), (px, py, z + 3.25), (cx, cy, z + 3.3)]
            b.face(q, "tw_green")
            b.face(q[::-1], "tw_green")
    prof = [(r + 0.75, 3.30), (r * 0.82, 3.72), (r * 0.55, 4.15), (r * 0.30, 4.85), (r * 0.13, 5.6), (0.14, 6.15)]
    N = 24
    for k in range(N):
        m = "tw_kwhite" if k % 2 else "tw_kgreen"
        a0, a1 = 2 * PI * k / N, 2 * PI * (k + 1) / N
        P = lambda a, rr, h: (x + rr * math.cos(a), y + rr * math.sin(a), z + h)
        for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
            b.face([P(a0, r0, h0), P(a1, r0, h0), P(a1, r1, h1), P(a0, r1, h1)], m)
        for h0, h1 in ((3.12, 3.30),):
            q = [P(a0, r + 0.75, h1), P((a0 + a1) / 2, r + 0.75, h0), P(a1, r + 0.75, h1)]
            b.face(q, "tw_kwhite")
            b.face(q[::-1], "tw_kwhite")
        b.face([P(a1, r + 0.75, 3.30), P(a0, r + 0.75, 3.30), (x, y, z + 3.35)], "tw_green")
    b.prism(ngon((x, y), 0.3, 8), z + 6.05, z + 6.4, "tw_kwhite")
    b.cone((x, y), 0.2, z + 6.4, z + 7.3, "tw_iron")


def champlain(b):
    """Samuel de Champlain (Paul Chevre, 1898): stepped granite pedestal and the bronze figure sweeping off his hat.
    About 15 m over the boards (read off refs/cc_31)."""
    x, y = 43.0, 90.0
    th = math.radians(20)
    for a, z0, z1, m in ((5.2, DECK, 0.75, "tw_dstone"), (4.4, 0.75, 1.15, "tw_dstone"), (3.4, 1.15, 1.6, "tw_granite"),
                         (2.3, 1.6, 4.4, "tw_granite"), (2.6, 4.4, 4.9, "tw_granite"), (1.6, 4.9, 9.4, "tw_granite"), (2.0, 9.4, 10.0, "tw_granite"), (1.2, 10.0, 10.8, "tw_granite")):
        b.prism(rect((x, y), a, a, th), z0, z1, m)
    b.prism(rect((x + 2.0 * math.cos(th), y + 2.0 * math.sin(th)), 0.5, 1.1, th), 4.9, 7.4, "tw_bronze")      # the allegory on its front
    # the figure
    for s in (-0.25, 0.25):
        b.prism(ngon((x + s, y), 0.19, 6), 10.8, 12.2, "tw_bronze", top=False)
    b.frustum(ngon((x, y), 0.75, 8), ngon((x, y), 0.34, 8), 11.6, 13.7, "tw_bronze", cap="tw_bronze")
    b.prism(ngon((x, y), 0.24, 8), 13.8, 14.35, "tw_bronze")
    b.cone((x, y), 0.4, 14.3, 14.75, "tw_bronze")
    for q in ([(x + .3, y, 13.4), (x + 1.3, y - .2, 12.7), (x + 1.3, y - .2, 12.95), (x + .3, y, 13.75)],
              [(x - .3, y, 13.4), (x - .9, y + .1, 12.4), (x - .75, y + .1, 12.35), (x - .2, y, 13.0)]):
        b.face(q, "tw_bronze")
        b.face(q[::-1], "tw_bronze")


def monuments(b):
    g = pf.gz
    # UNESCO World Heritage monument: a bronze and granite prism
    b.prism(rect((10.0, 102.0), 1.4, 1.4, 0.3), g(10, 102), g(10, 102) + 0.7, "tw_granite")
    b.frustum(rect((10.0, 102.0), 0.8, 0.8, 0.3), rect((10.0, 102.0), 0.45, 0.45, 1.1), g(10, 102) + 0.7, g(10, 102) + 3.4, "tw_skylight", cap="tw_bronze")
    # Wolfe-Montcalm obelisk (1828) in the Governors' Garden, about 20 m
    z = g(-1, -81)
    th = math.radians(25)
    b.prism(rect((-1.0, -81.0), 2.6, 2.6, th), z - 0.3, z + 0.8, "tw_dstone")
    b.prism(rect((-1.0, -81.0), 1.6, 1.6, th), z + 0.8, z + 5.2, "tw_granite")
    b.frustum(rect((-1.0, -81.0), 1.15, 1.15, th), rect((-1.0, -81.0), 0.65, 0.65, th), z + 5.2, z + 18.5, "tw_granite")
    b.cone((-1.0, -81.0), 0.92, z + 18.5, z + 20.2, "tw_granite", 4, th + PI / 4)
    # Laval (before the old post office), Dugua de Mons, Hebert, Cartier: bronze on granite
    for (x, y), h in (((14.0, 189.0), 9.0), ((12.0, -249.0), 3.5), ((72.0, 260.0), 6.0), ((72.0, 190.0), 4.5), ((110.0, 71.0), 2.2)):
        z = g(x, y)
        b.prism(rect((x, y), h * 0.28, h * 0.28, 0.2), z - 0.3, z + h * 0.14, "tw_dstone")
        b.prism(rect((x, y), h * 0.16, h * 0.16, 0.2), z + h * 0.14, z + h * 0.66, "tw_granite")
        b.frustum(ngon((x, y), h * 0.09, 8), ngon((x, y), h * 0.04, 8), z + h * 0.66, z + h * 0.9, "tw_bronze", cap="tw_bronze")
        b.prism(ngon((x, y), h * 0.03, 6), z + h * 0.9, z + h * 0.98, "tw_bronze")


def flags(b):
    """The ring of poles by the UNESCO monument, the terrace's pole and the Citadelle's."""
    for x, y in ((0, 96), (2, 93), (4, 91), (6, 90), (13, 112), (15, 111), (17, 110), (19, 108), (20, 106), (12, 90), (21, 101), (-1, 98), (-3, 103), (8, 114)):
        flagpole(b, x, y, pf.gz(x, y), pf.gz(x, y) + 8.0, "qc", 1.8)
    flagpole(b, 38.0, -95.0, DECK, 12.0, "ca", 2.4)
    flagpole(b, -136.0, -333.0, pf.gz(-136, -333), pf.gz(-136, -333) + 18.0, "ca", 4.0)
    flagpole(b, 48.0, -41.0, DECK + 6.3, DECK + 11.5, "ca", 1.6)


CANNONS = ((-576, 41), (-583, 61), (-591, 81), (-637, 116), (-630, 117), (-622, 118), (-652, 214), (-647, 217), (-642, 219), (-661, 312), (-674, 313),
           (-176, -677), (-149, -657), (-151, -653), (-192, -650), (-183, -644), (-257, -635), (-190, -624), (-185, -620), (-182, -614), (-88, -607),
           (-286, -608), (-93, -604), (-96, -602), (-284, -601), (-364, -522), (-320, -521), (-359, -517), (-355, -512), (-304, -497), (-283, -496),
           (-288, -494), (-294, -492), (-324, -474), (-303, -431), (-305, -423), (-226, -402), (-230, -398), (-234, -393), (-236, -384), (-164, -382),
           (-167, -375), (-57, -375), (-168, -370), (-55, -368), (-171, -364), (22, -363), (-54, -363), (-178, -359), (24, -358), (-222, -354),
           (26, -353), (-44, -349), (28, -347), (30, -342), (32, -337), (34, -332), (38, -320), (51, -89), (51, -83), (50, -77), (50, -70), (48, -63),
           (48, -56), (236, 86), (242, 87), (245, 93), (248, 99), (250, 105), (249, 111), (247, 117), (245, 122), (-339, 515), (-340, 513), (-326, 513),
           (-326, 511), (-233, 500), (-235, 499), (-187, 495), (-187, 493), (-94, 492), (-85, 490), (65, 456), (73, 452), (78, 438), (82, 426),
           (86, 417), (88, 408), (95, 394), (96, 387), (96, 381), (95, 370), (96, 364), (97, 358), (97, 353), (100, 347), (94, 340), (94, 334),
           (93, 234), (90, 240), (88, 245), (87, 251), (85, 259), (83, 264), (82, 276), (85, 284), (86, 291), (229, 85), (239, 122))


def cannon(b, x, y, z, a):
    """A black iron gun on its carriage, muzzle towards angle a."""
    co, si = math.cos(a), math.sin(a)
    P = lambda u, v, h: (x + u * co - v * si, y + u * si + v * co, z + h)
    ring = lambda u, rr, h: [P(u, rr * math.cos(2 * PI * k / 6), h + rr * math.sin(2 * PI * k / 6)) for k in range(6)]
    r0, r1 = ring(-1.0, 0.27, 0.78), ring(1.5, 0.15, 0.95)
    for i in range(6):
        b.face([r0[i], r0[(i + 1) % 6], r1[(i + 1) % 6], r1[i]], "tw_iron")
    b.face(r0[::-1], "tw_iron")
    b.face(r1, "tw_iron")
    b.prism(rect((x - 0.35 * co, y - 0.35 * si), 0.75, 0.3, a), z + 0.25, z + 0.62, "tw_iron")
    for s in (-0.42, 0.42):
        for u, rr in ((0.25, 0.36), (-0.95, 0.24)):
            w = [P(u + rr * math.cos(2 * PI * k / 8), s, rr + rr * math.sin(2 * PI * k / 8)) for k in range(8)]
            b.face(w, "tw_iron")
            b.face(w[::-1], "tw_iron")


def cannons(b):
    for x, y in CANNONS:
        if y < -300:
            a = math.atan2(y + 460, x + 160)                       # out from the Citadelle
        elif x < -400:
            a = PI
        elif y > 480:
            a = PI / 2
        else:
            a = 0.0                                                # over the river
        onterrace = 40 < x < 60 and -95 < y < -50
        cannon(b, x, y, DECK if onterrace else pf.gz(x, y) + 0.05, a)


def skylights(b):
    """The glass lids over the excavated forts, set in the boards."""
    for x, y, th in ((55.0, 45.0, 1.45), (57.0, 62.0, 1.45), (56.0, -5.0, 1.7)):
        q = rect((x, y), 2.0, 1.0, th)
        top = [(*q[0], DECK + 0.45), (*q[1], DECK + 0.45), (*q[2], DECK + 1.25), (*q[3], DECK + 1.25)]
        for i in range(4):
            j = (i + 1) % 4
            b.quad((*q[i], DECK), (*q[j], DECK), top[j], top[i], "tw_skylight")
        b.face(top, "tw_skylight")


def funi_station(b):
    """The top station: a small white-and-green house under a striped hip roof."""
    c = (61.0, 83.0)
    r = rect(c, 3.3, 3.6, 0.0)
    b.prism(r, DECK, DECK + 3.3, "tw_kwhite")
    b.prism(rect(c, 3.9, 4.2, 0.0), DECK + 3.28, DECK + 3.34, "tw_green")     # the eaves board the roof stands on
    for i in range(4):
        a, d = r[i], r[(i + 1) % 4]
        L = math.dist(a, d)
        t = ((d[0] - a[0]) / L, (d[1] - a[1]) / L)
        n = (t[1], -t[0])
        for k in range(3):
            window(b, a, t, n, (k + 0.5) * L / 3, DECK + 0.9, 1.5, 1.7, False, frame=True, bars=True)
        plate(b, a, t, n, L / 2, DECK + 2.85, L, 0.45, 0.05, "tw_green")
    big = rect(c, 3.9, 4.2, 0.0)
    ridge = [(c[0] - 1.0, c[1]), (c[0] + 1.0, c[1])]
    for i in range(4):
        a, d = big[i], big[(i + 1) % 4]
        t0, t1 = [(ridge[0], ridge[1]), (ridge[1], ridge[1]), (ridge[1], ridge[0]), (ridge[0], ridge[0])][i]
        for k in range(8):
            f0, f1 = k / 8, (k + 1) / 8
            L_ = lambda p, q, f: (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)
            b.face([(*L_(a, d, f0), DECK + 3.3), (*L_(a, d, f1), DECK + 3.3), (*L_(t0, t1, f1), DECK + 5.0), (*L_(t0, t1, f0), DECK + 5.0)],
                   "tw_kwhite" if k % 2 else "tw_green")


def funi_track(b):
    zt, zb = funi_z()
    (x0, _), (x1, _) = FUNI
    Z = lambda x: zt + (zb - zt) * min(max((x - x0) / (x1 - x0), 0.0), 1.0)
    for y in TRACKS:
        b.quad((x0, y - 1.35, Z(x0) + 0.12), (x1, y - 1.35, Z(x1) + 0.12), (x1, y + 1.35, Z(x1) + 0.12), (x0, y + 1.35, Z(x0) + 0.12), "tw_rail_bed")
        for e in (y - 1.35, y + 1.35):
            b.quad((x0, e, Z(x0) - 0.6), (x1, e, Z(x1) - 0.6), (x1, e, Z(x1) + 0.12), (x0, e, Z(x0) + 0.12), "tw_rail_bed")
        for s in (-0.65, 0.65):
            b.quad((x0, y + s - .07, Z(x0) + 0.34), (x1, y + s - .07, Z(x1) + 0.34), (x1, y + s + .07, Z(x1) + 0.34), (x0, y + s + .07, Z(x0) + 0.34), "tw_steel")
            b.quad((x0, y + s - .07, Z(x0) + 0.12), (x1, y + s - .07, Z(x1) + 0.12), (x1, y + s - .07, Z(x1) + 0.34), (x0, y + s - .07, Z(x0) + 0.34), "tw_steel")
        x = x0 + 0.6
        while x < x1:
            b.quad((x, y - 1.0, Z(x) + 0.2), (x + 0.3, y - 1.0, Z(x + 0.3) + 0.2), (x + 0.3, y + 1.0, Z(x + 0.3) + 0.2), (x, y + 1.0, Z(x) + 0.2), "tw_iron")
            x += 1.4
    for y in (TRACKS[0] - 1.55, (TRACKS[0] + TRACKS[1]) / 2, TRACKS[1] + 1.55):
        x = x0
        while x < x1 - 0.1:
            xx = min(x + 4.0, x1)
            b.quad((x, y - .06, Z(x) + 0.95), (xx, y - .06, Z(xx) + 0.95), (xx, y + .06, Z(xx) + 0.95), (x, y + .06, Z(x) + 0.95), "tw_iron")
            b.prism(rect((x, y), 0.06, 0.06, 0.0), Z(x) - 0.6, Z(x) + 0.98, "tw_iron")
            x = xx
    # the upper doorway's hood and the lower station's porch
    b.prism(rect((65.5, 81.7), 1.8, 3.7, 0.0), DECK + 0.6, DECK + 1.1, "tw_slate")
    b.prism(rect((110.0, 81.4), 2.2, 3.7, 0.0), zb + 4.4, zb + 5.0, "tw_slate")
    for y in (77.9, 84.9):
        b.prism(rect((110.0, y), 2.0, 0.25, 0.0), zb - 0.5, zb + 4.4, "tw_grey")


def cabin_mesh(name):
    """One funicular car, floor at its origin, the same seen from either end."""
    b = M(name)
    L, W = 2.15, 1.15
    b.prism(rect((0, 0), L, W, 0.0), -0.55, 0.0, "tw_iron")
    b.prism(rect((0, 0), L, W, 0.0), 0.0, 1.0, "tw_green")
    b.prism(rect((0, 0), L - 0.04, W - 0.04, 0.0), 1.0, 2.35, "tw_skylight")
    for x in (-L + 0.06, -L / 3, L / 3, L - 0.06):
        for y in (-W + 0.04, W - 0.04):
            b.prism(rect((x, y), 0.07, 0.06, 0.0), 1.0, 2.35, "tw_kwhite")
    b.prism(rect((0, 0), L + 0.1, W + 0.1, 0.0), 2.35, 2.6, "tw_kwhite")
    b.frustum(rect((0, 0), L + 0.1, W + 0.1, 0.0), rect((0, 0), L - 0.6, W - 0.4, 0.0), 2.6, 3.0, "tw_slate", cap="tw_slate")
    o = b.done()
    me = o.data
    bpy.data.objects.remove(o)
    return me


def promenade(b):
    """Governors' Promenade: the boardwalk and stairs from the terrace's south end along the cliff (OSM ways)."""
    p = os.path.join(pf.PROJECT, "data", "town_lines.json")
    if not os.path.exists(p):
        return
    for line in json.load(open(p))["promenade"]:
        pts = []
        for (ax, ay, az), (bx, by, bz) in zip(line, line[1:]):
            n = max(1, int(math.hypot(bx - ax, by - ay) / 3.0))
            pts += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n, az + (bz - az) * i / n) for i in range(n)]
        pts.append(tuple(line[-1]))
        for p0, p1 in zip(pts, pts[1:]):
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if L < 0.2 or p0[1] > -264:
                continue
            nx, ny = -(p1[1] - p0[1]) / L, (p1[0] - p0[0]) / L
            Q = lambda p, s, dz: (p[0] + nx * s, p[1] + ny * s, p[2] + dz)
            b.quad(Q(p0, -1.3, 0), Q(p1, -1.3, 0), Q(p1, 1.3, 0), Q(p0, 1.3, 0), "tw_board_a")
            for s in (-1.3, 1.3):
                b.quad(Q(p0, s, -0.25), Q(p1, s, -0.25), Q(p1, s, 0), Q(p0, s, 0), "tw_green")
                for z0, z1 in ((1.0, 1.1), (0.55, 0.62)):
                    q = [Q(p0, s, z0), Q(p1, s, z0), Q(p1, s, z1), Q(p0, s, z1)]
                    b.face(q, "tw_green")
                    b.face(q[::-1], "tw_green")
                post = [(p0[0] + nx * s - .06, p0[1] + ny * s - .06), (p0[0] + nx * s + .06, p0[1] + ny * s - .06), (p0[0] + nx * s + .06, p0[1] + ny * s + .06), (p0[0] + nx * s - .06, p0[1] + ny * s + .06)]
                b.prism(post, p0[2] - 3.0, p0[2] + 1.1, "tw_green")


# ------------------------------------------------------------------ into the engine
def movers(mp):
    """Put the two cabins into the engine's moving life: each runs up and down its own track, a counterweight to the
    other, waiting at the stations. A lane runs top to bottom and back; the waits are tiny steps to and fro, which a
    car that looks the same from both ends hides."""
    import pf_life
    x0, x1 = FUNI[0][0] + 3.0, FUNI[1][0] - 3.0
    speed, wait = 1.6, 25.0

    def lane(y):
        pts = []
        n = int(speed * wait / 0.4)
        pts += [(x0 + (0.02 if i % 2 else 0.0), y) for i in range(n)]
        pts += [(x0, y), (x1, y)]
        pts += [(x1 - (0.02 if i % 2 else 0.0), y) for i in range(1, n)]
        pts += [(x1, y), (x0, y)]
        return pts
    me = cabin_mesh("tw_funicular_cabin")
    orig = pf_life.build

    def build(mp_, rng, H=60.0):
        L = orig(mp_, rng, H) or pf_life.Life()
        coll = pf.collection("life")
        pi = len(L.protos)
        L.protos.append(me)
        L.roles.append("cab")
        for k, y in enumerate(TRACKS):
            path = lane(y)
            total = city.length(path)
            li = len(L.lanes)
            L.lanes.append((path, total))
            o = bpy.data.objects.new("life_funicular", me)
            coll.objects.link(o)
            L.cars.append([o, pi, li, (k * total / 2 + 9.0) % total, speed, 0.0, 0.95])
        L.__dict__.pop("_boat", None)
        L.update(1, 0.0)
        pf.log("terrace: funicular cabins run %.0f m in %.0f s, waiting %.0f s" % (x1 - x0, (x1 - x0) / speed, wait))
        return L

    pf_life.build = build


def on_deck(x, y):
    return -300.0 < y < 115.0 and interp(WEST, y) - 1.0 < x < interp(EAST, y) + 1.0


def walks():
    """People on the boards. pf.walk carries the floor height, so their feet stand on the deck, not on the ground under it."""
    for off, n in ((4.0, 16), (8.0, 14), (13.0, 9)):
        line = [(interp(EAST, y) - off, float(y)) for y in range(-280, 111, 15)]
        if off > 4:
            line = [(x, y) for x, y in line if x > interp(WEST, y) + 3]
        line = [(x, y, DECK) for x, y in line if not any(math.hypot(x - a, y - c) < r + 2 for a, c, r in KIOSKS)]
        if len(line) > 1:
            pf.walk(line, n, 2.4)


def snow_banks(box=(33.0, 50.0, 112.0, 136.0)):
    """Steep wooded ground stays green under the page's snow, which only lies on flat faces. Where that shows as a green
    wedge at the north end of the terrace wall (x0, x1, y0, y1), a winter-only skin of snow is laid over it."""
    o = bpy.data.objects.get("areas")
    if not o or not hasattr(pf, "only_in"):
        return
    me = o.data
    woods = {i for i, m in enumerate(me.materials) if m and m.name.startswith("woodland")}
    b = M("tw_snow_bank")
    material("tw_snow", (222, 228, 238), 0.95)
    x0, x1, y0, y1 = box
    for p in me.polygons:
        c = p.center
        if p.material_index in woods and x0 < c.x < x1 and y0 < c.y < y1 and p.normal.z < 0.85:
            n = p.normal
            b.face([tuple(me.vertices[i].co + n * 0.15) for i in p.vertices], "tw_snow")
    pf.only_in(b.done(), "winter")


def map_paths(mp, b, reach=330.0):
    """The map's footways in the upper town, laid once more a little over the lawns. The engine's own layers break up on
    the slopes of the two parks (a path showed as loose grey pieces), so each way is one unbroken ribbon here."""
    drive = [(a, c, r["w"] / 2 + 0.4) for r in mp.drive for a, c in zip(r["p"], r["p"][1:])
             if math.hypot(*a[:2]) < reach + 60]

    def on_road(x, y):
        for (ax, ay, *_), (cx, cy, *_), h in drive:
            dx, dy = cx - ax, cy - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-9)))
            if (x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2 < h * h:
                return True
        return False

    for r in mp.roads:
        if r.get("k") not in ("footway", "path", "pedestrian", "steps") or r.get("bridge"):
            continue
        w = min(float(r["w"]), 3.0) / 2
        for p0, p1 in zip(r["p"], r["p"][1:]):
            (ax, ay), (cx, cy) = p0[:2], p1[:2]
            L = math.hypot(cx - ax, cy - ay)
            if L < 0.2 or math.hypot(ax, ay) > reach:
                continue
            nx, ny = -(cy - ay) / L * w, (cx - ax) / L * w
            ux, uy = (cx - ax) / L, (cy - ay) / L
            n = max(1, int(L / 1.5))
            for k in range(n):
                s0, s1 = L * k / n - (0.3 if k == 0 else 0.0), L * (k + 1) / n + (0.3 if k == n - 1 else 0.0)
                mx, my = ax + ux * (s0 + s1) / 2, ay + uy * (s0 + s1) / 2
                if on_deck(mx, my) or pf.gz(mx, my) < -8.0 or on_road(mx, my):
                    continue
                q = [(ax + ux * s0 - nx, ay + uy * s0 - ny), (ax + ux * s1 - nx, ay + uy * s1 - ny),
                     (ax + ux * s1 + nx, ay + uy * s1 + ny), (ax + ux * s0 + nx, ay + uy * s0 + ny)]
                b.quad(*[(x, y, pf.gz(x, y) + 0.17 + street.bank(x, y)) for x, y in q], "paver")


def clear_map_walks(mp):
    """The map's own footways on the terrace run under the boards: nobody is placed on them."""
    for r in mp.roads:
        if r["foot"] and sum(on_deck(*q[:2]) for q in r["p"]) * 2 > len(r["p"]):
            r["foot"] = False


def mute_hedges():
    """The engine's clipped hedges are a bright green whose sides stay green under snow. A darker, greyer green sits in
    every season, and in winter they are left out: the snow of the old town buries them."""
    for name, rgb in (("grass_shrub", (0.035, 0.068, 0.032)), ("grass_median", (0.060, 0.150, 0.040))):
        m = bpy.data.materials.get(name)
        if m:
            m.diffuse_color = (*rgb, 1.0)
    o = bpy.data.objects.get("grass_hedges")
    if o:
        pf.only_in(o, "summer", "autumn", "blossom", "bare")


def build(mp):
    mats()
    mute_hedges()
    b = M("tw_terrace")
    deck(b)
    walls(b)
    lamps, benches = railing(b)
    for x, y in lamps:
        lamp(b, x, y)
    for y in range(-190, 70, 24):                                   # the inner row of lamps
        x = interp(WEST, y) + 5.0
        if not any(math.hypot(x - a, y - c) < r + 2.5 for a, c, r in KIOSKS):
            lamp(b, x, float(y))
    for x, y, th in benches:
        bench(b, x, y, th)
    for x, y, r in KIOSKS:
        kiosk(b, x, y, r if y < 100 else r, DECK if y < 100 else pf.gz(x, y))
    champlain(b)
    skylights(b)
    funi_station(b)
    funi_track(b)
    b.done()
    b = M("tw_terrace_about")
    monuments(b)
    flags(b)
    cannons(b)
    promenade(b)
    b.done()
    b = M("tw_paths")
    map_paths(mp, b)
    pf.only_in(b.done(), "summer", "autumn", "blossom", "bare")     # in winter the lawns' paths lie under the snow
    clear_map_walks(mp)
    walks()
    movers(mp)
    slide.build(mp)
