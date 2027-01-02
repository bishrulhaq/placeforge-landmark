"""The Potala Palace, Lhasa: the Red and White Palaces on Marpo Ri, the stair ramps, the bastions and the walled Zhol village
at the foot. Local axes are the map's: +X east, +Y north. z = 0 is the ground at the map pin on the hill; the plain is at -69.5.
Massing by eye from refs/, plan extent from the OpenStreetMap outline (about 370 m east to west)."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

HERE = os.path.dirname(os.path.abspath(__file__))
PLAIN = -69.5
TOP = 47.5
DROP = 4.5                                    # the gilded roofs are set so the highest finial is 117 m above the plain
MEASURES = {}
KEEP_OUT = [(0.0, 10.0, 60.0)]
WHITE, RED, YEL, PENBEY, BLACK, GLASS, CLOTH, WOOD, GOLD, ROOF, STONE, ROCK, PATH, YCLOTH, TRIM, BUSH, DRY = range(17)
rnd = random.Random(11)
MATS = []


def materials():
    warm = (1.0, 0.72, 0.42)
    return [mat("pp_white", (0.87, 0.85, 0.79), 0.92, 0.0, warm, 0.14), mat("pp_red", (0.058, 0.012, 0.009), 0.9, 0.0, (1.0, 0.16, 0.05), 0.32),
            mat("pp_yellow", (0.68, 0.36, 0.055), 0.9, 0.0, (1.0, 0.55, 0.08), 0.2), mat("pp_penbey", (0.034, 0.009, 0.007), 0.98, 0.0, warm, 0.10),
            mat("pp_black", (0.010, 0.009, 0.009), 0.8), mat("pp_glass", (0.022, 0.024, 0.030), 0.35, 0.0, (1.0, 0.70, 0.34), 0.12),
            mat("pp_cloth", (0.84, 0.83, 0.78), 0.85, 0.0, warm, 0.08), mat("pp_wood", (0.16, 0.036, 0.018), 0.7),
            mat("pp_gold", (0.95, 0.62, 0.12), 0.28, 0.75, (1.0, 0.74, 0.28), 0.9), mat("pp_roof", (0.27, 0.205, 0.15), 0.95),
            mat("pp_stone", (0.38, 0.32, 0.24), 0.95, 0.0, warm, 0.08), mat("pp_rock", (0.095, 0.075, 0.052), 1.0),
            mat("pp_path", (0.42, 0.37, 0.30), 0.95), mat("pp_ycloth", (0.75, 0.43, 0.03), 0.85, 0.0, warm, 0.18),
            mat("pp_trim", (0.72, 0.70, 0.64), 0.9, 0.0, warm, 0.06),
            mat("pp_bush", (0.030, 0.043, 0.016), 1.0), mat("pp_drybush", (0.17, 0.115, 0.032), 1.0)]


def quad(bm, pts, m):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index = m
    return f


class Face:
    """A battered wall face: u runs along it (to the right, seen from outside), d stands out from the wall."""

    def __init__(self, o, t, z0, batter):
        self.o, self.t = V((o[0], o[1], 0)), V((t[0], t[1], 0)).normalized()
        self.n = V((self.t.y, -self.t.x, 0))
        self.z0, self.b = z0, batter

    def p(self, u, z, d=0.0):
        return self.o + self.t * u + self.n * (d - self.b * (z - self.z0)) + V((0, 0, z))

    def panel(self, bm, u0, u1, z0, z1, d, m, flare=0.0):
        quad(bm, [self.p(u0 - flare, z0, d), self.p(u1 + flare, z0, d), self.p(u1, z1, d), self.p(u0, z1, d)], m)

    def slab(self, bm, u0, u1, z0, z1, d0, d1, m, flare=0.0):
        """A box standing d1 out from the wall (d0 behind its face)."""
        a = [self.p(u0 - flare, z0, d1), self.p(u1 + flare, z0, d1), self.p(u1, z1, d1), self.p(u0, z1, d1)]
        c = [self.p(u0 - flare, z0, d0), self.p(u1 + flare, z0, d0), self.p(u1, z1, d0), self.p(u0, z1, d0)]
        quad(bm, a, m)
        quad(bm, [c[0], c[1], a[1], a[0]], m)
        quad(bm, [a[3], a[2], c[2], c[3]], m)
        quad(bm, [c[0], a[0], a[3], c[3]], m)
        quad(bm, [a[1], c[1], c[2], a[2]], m)


def window(bm, f, u, z, w, h, kind="win"):
    """The Tibetan window: a black frame that widens downwards, a short timber eave with a pleated cloth under it."""
    if kind == "slit":
        f.panel(bm, u - w / 2 - 0.16, u + w / 2 + 0.16, z - 0.15, z + h + 0.15, 0.06, BLACK, 0.14)
        f.panel(bm, u - w / 2 + 0.1, u + w / 2 - 0.1, z + 0.1, z + h - 0.1, 0.09, GLASS)
        f.slab(bm, u - w / 2 - 0.25, u + w / 2 + 0.25, z + h + 0.15, z + h + 0.34, -0.05, 0.28, WOOD)
        return
    f.slab(bm, u - w / 2 - 0.22, u + w / 2 + 0.22, z - 0.3, z + h + 0.1, -0.05, 0.14, BLACK, 0.30)
    f.panel(bm, u - w / 2 + 0.08, u + w / 2 - 0.08, z + 0.08, z + h - 0.1, 0.17, GLASS)
    f.panel(bm, u - 0.07, u + 0.07, z + 0.08, z + h - 0.1, 0.20, WOOD)
    f.panel(bm, u - w / 2 + 0.08, u + w / 2 - 0.08, z + h * 0.52, z + h * 0.52 + 0.12, 0.21, WOOD)
    f.slab(bm, u - w / 2 - 0.45, u + w / 2 + 0.45, z + h + 0.10, z + h + 0.34, -0.05, 0.62, WOOD)
    f.slab(bm, u - w / 2 - 0.35, u + w / 2 + 0.35, z + h + 0.34, z + h + 0.46, -0.05, 0.42, BLACK)
    cl = YCLOTH if kind == "gold" else CLOTH
    f.panel(bm, u - w / 2 - 0.40, u + w / 2 + 0.40, z + h - 0.30, z + h + 0.10, 0.64, cl, 0.05)
    f.panel(bm, u - w / 2 - 0.40, u + w / 2 + 0.40, z + h - 0.38, z + h - 0.30, 0.65, RED if kind != "gold" else WOOD)
    if kind in ("balcony", "gold"):
        f.slab(bm, u - w / 2 - 0.45, u + w / 2 + 0.45, z - 0.55, z - 0.30, -0.05, 0.55, WOOD)
        f.panel(bm, u - w / 2 - 0.35, u + w / 2 + 0.35, z - 0.30, z + 0.45, 0.52, WOOD)


def row(bm, f, L, z, w, h, pitch, kind="win", u0=None, u1=None, skip=0.0):
    ins = f.b * (z + h - f.z0)
    a = ins + 1.4 if u0 is None else max(u0, ins + 1.0)
    c = L - ins - 1.4 if u1 is None else min(u1, L - ins - 1.0)
    if c - a < w + 0.4:
        return
    n = max(1, int((c - a - w) / pitch) + 1)
    s = (a + c) / 2 - pitch * (n - 1) / 2
    for i in range(n):
        if skip and rnd.random() < skip:
            continue
        window(bm, f, s + i * pitch, z, w, h, kind)


def corners(x0, y0, x1, y1, ins, z):
    return [V((x0 + ins, y0 + ins, z)), V((x1 - ins, y0 + ins, z)), V((x1 - ins, y1 - ins, z)), V((x0 + ins, y1 - ins, z))]


def banner(bm, x, y, z, s=1.0):
    """A gilded victory banner (a small cylinder with a crest) on a parapet."""
    lathe(bm, [(0.16 * s, z - 0.4), (0.62 * s, z), (0.55 * s, z + 1.5 * s), (0.72 * s, z + 1.65 * s), (0.2 * s, z + 2.0 * s), (0.28 * s, z + 2.35 * s), (0.04, z + 2.9 * s)], x, y, n=8, mat=GOLD)


def roof_detail(bm, x0, y0, x1, y1, z):
    """What stands on the flat roofs: an inner parapet, raised skylight rooms with their own red trim, drain courses."""
    if x1 - x0 < 7 or y1 - y0 < 6:
        return
    for a, b, c, d in ((x0, y0, x1, y0 + 0.5), (x0, y1 - 0.5, x1, y1), (x0, y0, x0 + 0.5, y1), (x1 - 0.5, y0, x1, y1)):
        box(bm, a, b, c, d, z, z + 0.7, PENBEY)
        box(bm, a - 0.08, b - 0.08, c + 0.08, d + 0.08, z + 0.7, z + 0.85, TRIM)
    y = y0 + 2.4
    while y < y1 - 2.0:                                                              # courses of rammed roofing
        box(bm, x0 + 0.5, y, x1 - 0.5, y + 0.22, z, z + 0.09, STONE)
        y += 2.8
    r = random.Random(int(x0 * 7 + y0 * 13 + z * 3))
    nx, ny = max(1, int((x1 - x0) / 12)), max(1, int((y1 - y0) / 11))
    for i in range(nx):
        for j in range(ny):
            if r.random() < 0.3:
                continue
            w, d, h = r.uniform(3.0, 5.5), r.uniform(2.4, 4.5), r.uniform(1.2, 2.4)
            cx = x0 + (x1 - x0) * (i + 0.5) / nx + r.uniform(-1.0, 1.0)
            cy = y0 + (y1 - y0) * (j + 0.5) / ny + r.uniform(-1.0, 1.0)
            w, d = min(w, x1 - x0 - 3), min(d, y1 - y0 - 3)
            box(bm, cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2, z, z + h, WHITE)
            box(bm, cx - w / 2 - 0.25, cy - d / 2 - 0.25, cx + w / 2 + 0.25, cy + d / 2 + 0.25, z + h, z + h + 0.35, PENBEY)
            box(bm, cx - w * 0.28, cy - d / 2 - 0.06, cx + w * 0.28, cy - d / 2 + 0.02, z + 0.35, z + h - 0.25, BLACK)


def block(bm, x0, y0, x1, y1, z0, z1, wall=WHITE, batter=0.065, band=0.0, rows=(), faces="SEW", roof=ROOF, turrets=False, gold=False):
    """A flat-roofed block with leaning walls. band: height of the dark red twig frieze under the parapet.
    rows: (z, w, h, pitch, kind) window rows, z of the sill."""
    H = z1 - z0
    zb = z1 - band
    rings = [corners(x0, y0, x1, y1, 0.0, z0), corners(x0, y0, x1, y1, batter * (zb - z0), zb)]
    loft(bm, rings, wall, cap=False)
    i1 = batter * (zb - z0)
    if band:
        loft(bm, [corners(x0, y0, x1, y1, i1 - 0.22, zb), corners(x0, y0, x1, y1, batter * H - 0.22, z1 - 0.5)], PENBEY, cap=True)
        loft(bm, [corners(x0, y0, x1, y1, i1 - 0.55, zb - 0.35), corners(x0, y0, x1, y1, i1 - 0.55, zb + 0.05)], TRIM)
        loft(bm, [corners(x0, y0, x1, y1, batter * H - 0.65, z1 - 0.65), corners(x0, y0, x1, y1, batter * H - 0.65, z1 - 0.35)], TRIM)
        loft(bm, [corners(x0, y0, x1, y1, batter * H - 0.40, z1 - 0.35), corners(x0, y0, x1, y1, batter * H - 0.40, z1)], PENBEY)
    else:
        loft(bm, [corners(x0, y0, x1, y1, i1 - 0.35, z1 - 0.45), corners(x0, y0, x1, y1, i1 - 0.35, z1)], TRIM if wall == WHITE else PENBEY)
    it = batter * H
    loft(bm, [corners(x0, y0, x1, y1, it + 0.6, z1), corners(x0, y0, x1, y1, it + 0.6, z1 + 0.05)], roof)
    if roof == ROOF and band:
        roof_detail(bm, x0 + it + 0.6, y0 + it + 0.6, x1 - it - 0.6, y1 - it - 0.6, z1 + 0.05)
    F = {"S": ((x0, y0), (1, 0), x1 - x0), "E": ((x1, y0), (0, 1), y1 - y0), "N": ((x1, y1), (-1, 0), x1 - x0), "W": ((x0, y1), (0, -1), y1 - y0)}
    for k in faces:
        o, t, L = F[k]
        f = Face(o, t, z0, batter)
        for r in rows:
            z, w, h, pitch, kind = r[:5]
            row(bm, f, L, z, w, h, pitch, kind, *(r[5:] if k == "S" else ()))
        if band >= 2.0:                                                              # gilded roundels on the frieze
            ins = batter * H
            n = int((L - 2 * ins) / 7.5)
            for i in range(n):
                u = ins + (L - 2 * ins) * (i + 0.5) / n
                zz = zb + (band - 0.6) / 2 - 0.05
                rr = min(0.75, band * 0.24)
                quad(bm, [f.p(u + rr * math.cos(a * math.pi / 5), zz + rr * math.sin(a * math.pi / 5), 0.36) for a in range(10)], GOLD)
    if turrets:
        for x, y in ((x0 + it + 0.7, y0 + it + 0.7), (x1 - it - 0.7, y0 + it + 0.7), (x0 + it + 0.7, y1 - it - 0.7), (x1 - it - 0.7, y1 - it - 0.7)):
            banner(bm, x, y, z1, 1.0)
    if gold:
        n = max(2, int((x1 - x0) / 9))
        for i in range(1, n):
            banner(bm, x0 + (x1 - x0) * i / n, y0 + it + 0.7, z1, 0.7)


def bastion(bm, cx, cy, r, z0, z1, wall=WHITE, batter=0.07, band=2.4, rows=()):
    """A round tower with leaning sides; windows on the side facing out (south)."""
    n = 28
    zb = z1 - band
    rb, rt = r, r - batter * (zb - z0)
    lathe(bm, [(rb, z0), (rt, zb)], cx, cy, n, wall, False)
    lathe(bm, [(rt + 0.5, zb - 0.3), (rt + 0.5, zb), (rt + 0.2, zb), (rt + 0.1, z1 - 0.4), (rt + 0.5, z1 - 0.4), (rt + 0.5, z1 - 0.1), (rt + 0.2, z1), (rt - 0.5, z1), (rt - 0.5, z1 - 1.0), (0.1, z1 - 1.0)],
          cx, cy, n, PENBEY, False)
    lathe(bm, [(rt + 0.56, zb - 0.28), (rt + 0.56, zb - 0.02)], cx, cy, n, TRIM, False)
    for k, (z, w, h, count) in enumerate(rows):
        for i in range(count):
            a = math.radians(-90 + (i - (count - 1) / 2) * min(34.0, 150.0 / max(count, 1)))
            rr = r - batter * (z - z0)
            o = (cx + rr * math.cos(a) + math.sin(a) * 3, cy + rr * math.sin(a) - math.cos(a) * 3)
            f = Face(o, (-math.sin(a), math.cos(a)), z, batter)
            window(bm, f, 3.0, z, w, h, "win")


def gold_roof(bm, cx, cy, z, lx, ly, h, drum=True):
    """A gilded hip-and-gable roof in the Chinese manner, with lifted corners and pinnacles."""
    z -= DROP
    if drum:
        box(bm, cx - lx * 0.36, cy - ly * 0.34, cx + lx * 0.36, cy + ly * 0.34, z - 3.0, z + 0.3, RED)
        for i in range(-2, 3):
            f = Face((cx - lx * 0.36, cy - ly * 0.34), (1, 0), z - 3.0, 0.0)
            f.panel(bm, lx * 0.36 + i * lx * 0.13 - 0.5, lx * 0.36 + i * lx * 0.13 + 0.5, z - 2.2, z - 0.5, 0.08, YEL)
        box(bm, cx - lx * 0.40, cy - ly * 0.40, cx + lx * 0.40, cy + ly * 0.40, z - 0.3, z + 0.15, GOLD)

    def ring(sx, sy, zz, lift):
        pts = [(-sx, -sy, lift), (-sx * 0.55, -sy, 0), (0, -sy, -lift * 0.1), (sx * 0.55, -sy, 0), (sx, -sy, lift), (sx, -sy * 0.4, 0), (sx, sy * 0.4, 0), (sx, sy, lift),
               (sx * 0.55, sy, 0), (0, sy, -lift * 0.1), (-sx * 0.55, sy, 0), (-sx, sy, lift), (-sx, sy * 0.4, 0), (-sx, -sy * 0.4, 0)]
        return [V((cx + a, cy + b, zz + c)) for a, b, c in pts]
    a, b = lx / 2, ly / 2
    loft(bm, [ring(a, b, z, h * 0.28), ring(a * 0.78, b * 0.66, z + h * 0.28, h * 0.05), ring(a * 0.62, b * 0.36, z + h * 0.52, 0.0), ring(a * 0.55, 0.22, z + h, h * 0.06)], GOLD, cap=True)
    for i in range(-6, 7):                                                            # tile ribs
        x = cx + i * a * 0.115
        pf.beam(bm, V((x, cy - b * 0.98, z + 0.12)), V((cx + i * a * 0.09, cy - b * 0.36, z + h * 0.55)), 0.18, mat=GOLD)
    pf.beam(bm, V((cx - a * 0.56, cy, z + h)), V((cx + a * 0.56, cy, z + h)), 0.5, 0.45, mat=GOLD)
    for s in (-1, 0, 1):
        x = cx + s * a * 0.52
        k = 1.0 if s == 0 else 0.72
        lathe(bm, [(0.2, z + h), (0.75 * k, z + h + 0.5 * k), (0.3 * k, z + h + 1.0 * k), (0.55 * k, z + h + 1.4 * k), (0.16 * k, z + h + 1.9 * k), (0.04, z + h + 2.8 * k)], x, cy, n=8, mat=GOLD)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = V((cx + sx * a * 0.94, cy + sy * b * 0.9, z + h * 0.22))
            pf.beam(bm, p, p + V((sx * 0.9, sy * 0.7, 0.9)), 0.3, mat=GOLD)


# The south front as measured on refs/cc_02 (2015): about 0.2 m a pixel, x east, z from the pin.
def T(bm, x0, x1, ys, yn, base, top, wall=WHITE, nrows=3, band=2.6, batter=0.06, kind="win", first=None, w=1.4, h=2.3, step=4.1, pitch=4.0, slits=0, faces="SEWN", turrets=True, gold=False, foot=14.0):
    """One battered block: x0..x1 and the south face ys as seen at height `base`; the wall runs `foot` m further down into the rock."""
    z0 = max(PLAIN, base - max(foot, 32.0))
    e = batter * (base - z0)
    e2 = e + batter * (top - base) * 0.5
    t = top - (band if band else 0.5)
    first = (t - h - 1.2) if first is None else first
    rows = [(first - i * step, w, h, pitch, kind if i < 2 or kind != "gold" else "win") for i in range(nrows) if first - i * step > base]
    zz = first - len(rows) * step
    rows += [(zz - i * 5.2, 0.5, 1.0, 5.6, "slit") for i in range(slits) if zz - i * 5.2 > base]
    block(bm, x0 - e2, ys - e, x1 + e2, yn + e, z0, top, wall, batter, band, rows, faces, turrets=turrets, gold=gold)


def face_y(ys, base, z, batter=0.06):
    return ys + batter * (z - base)


def red_palace(bm):
    # central mass: x 2..70, parapet at 40.5
    T(bm, 2, 70, -18, 30, 4, 40.5, RED, 6, 4.2, 0.05, "win", w=1.7, h=2.5, step=4.6, pitch=4.5, gold=True, foot=30)
    # west wing of the red building, a step lower
    T(bm, -21, 8, -15, 30, -2, 34.5, RED, 7, 3.6, 0.055, w=1.3, h=2.1, step=4.4, pitch=4.2, foot=30)
    T(bm, -17, 2, -6, 22, 30, 37.5, RED, 1, 2.2, 0.04, "gold", foot=3)
    T(bm, 68, 80, -6, 28, 0, 34.0, RED, 6, 3.4, 0.05, w=1.2, h=2.0, step=4.4, pitch=4.0, foot=26)
    # the tall dark column of curtained timber galleries down the middle of the front
    f = Face((32, -18), (1, 0), 4, 0.05)
    f.slab(bm, 0.0, 12.0, 4.5, 38.5, -0.05, 0.55, BLACK)
    for i in range(11):
        z = 5.0 + i * 3.05
        f.slab(bm, -0.4, 12.4, z + 2.1, z + 2.5, 0.4, 1.15, WOOD)
        f.panel(bm, -0.3, 12.3, z + 1.25, z + 2.1, 1.18, PENBEY)
        f.panel(bm, -0.3, 12.3, z + 1.15, z + 1.28, 1.20, YCLOTH)
        for k in range(6):
            f.panel(bm, 0.5 + k * 2.0, 1.5 + k * 2.0, z + 0.15, z + 1.1, 0.62, GLASS)
    # gold wheels on the frieze
    for u in (12.0, 20.0, 50.0, 58.0):
        o = Face((2, -18), (1, 0), 4, 0.05)
        ring = lambda r, d: [o.p(u + r * math.cos(a * math.pi / 6), 38.2 + r * math.sin(a * math.pi / 6), d) for a in range(12)]
        quad(bm, ring(1.6, 0.55), GOLD)
        quad(bm, ring(0.75, 0.62), PENBEY)
        quad(bm, ring(0.35, 0.68), GOLD)
    for x in (4, 13, 24, 30, 45, 52, 60, 68):
        banner(bm, x, -15.5, 40.5, 1.15)
    # gilded roofs over the tomb chapels, behind the parapet
    for cx, cy, z, lx, ly, h in ((-9, 4, 40.8, 14, 10, 5.0), (12, 14, 44.0, 12, 9, 4.6), (30, 6, 44.2, 16, 11, 5.2), (50, 14, 43.8, 13, 10, 4.6), (64, 2, 42.6, 10, 8, 3.8), (38, 22, 42.8, 9, 7, 3.4)):
        gold_roof(bm, cx, cy, z, lx, ly, h)
    # the dharma wheel and two deer
    pf.beam(bm, V((37, -15.6, 40.4)), V((37, -15.6, 41.5)), 0.5, mat=GOLD)
    ring = [V((37 + 1.25 * math.cos(a * math.pi / 8), -15.6, 42.6 + 1.25 * math.sin(a * math.pi / 8))) for a in range(17)]
    for a, b in zip(ring, ring[1:]):
        pf.beam(bm, a, b, 0.28, mat=GOLD)
    for a in range(8):
        pf.beam(bm, V((37, -15.6, 42.6)), ring[a * 2], 0.14, mat=GOLD)
    for sx in (-1, 1):
        box(bm, 37 + sx * 2.2 - 0.7, -16.0, 37 + sx * 2.2 + 0.7, -15.3, 40.4, 41.3, GOLD)


def banner_wall(bm):
    """The high white wall under the Red Palace, from which the great silk banners are hung, and the tall windowed block east of it."""
    T(bm, -15, 63, -30, -12, -38, 5.5, WHITE, 2, 1.6, 0.085, w=1.4, h=2.2, step=4.6, pitch=4.3, first=-3.0, slits=4, faces="SEW", turrets=False, foot=22)
    T(bm, 61, 100, -29, -2, -38, 16.5, WHITE, 5, 2.6, 0.075, w=1.5, h=2.4, step=4.2, pitch=3.8, slits=4, foot=22, gold=True)
    # its column of galleries, ending in the black door curtains with white emblems
    f = Face((61, -29), (1, 0), -38, 0.075)
    u = 24.0
    f.slab(bm, u - 4.6, u + 4.6, -13.0, 13.0, -0.05, 0.4, WOOD)
    for i in range(6):
        z = -6.0 + i * 3.2
        f.panel(bm, u - 4.2, u + 4.2, z + 0.5, z + 1.9, 0.46, GLASS)
        for k in range(5):
            f.panel(bm, u - 4.2 + k * 2.08, u - 4.05 + k * 2.08, z + 0.5, z + 1.9, 0.5, TRIM)
        f.slab(bm, u - 5.0, u + 5.0, z + 2.5, z + 2.9, 0.3, 1.0, WOOD)
        f.panel(bm, u - 5.0, u + 5.0, z + 1.8, z + 2.5, 1.03, BLACK)
        f.panel(bm, u - 5.0, u + 5.0, z + 1.7, z + 1.82, 1.05, CLOTH)
        for k in range(5):
            c = u - 4.0 + k * 2.0
            quad(bm, [f.p(c - 0.32, z + 2.15, 1.07), f.p(c, z + 1.85, 1.07), f.p(c + 0.32, z + 2.15, 1.07), f.p(c, z + 2.45, 1.07)], CLOTH)
    f.slab(bm, u - 4.6, u + 4.6, -13.0, -6.4, 0.3, 0.75, BLACK)
    for k in (-3.0, 0.0, 3.0):
        quad(bm, [f.p(u + k - 1.0, -9.7, 0.8), f.p(u + k, -10.9, 0.8), f.p(u + k + 1.0, -9.7, 0.8), f.p(u + k, -8.5, 0.8)], CLOTH)
        f.panel(bm, u + k - 1.5, u + k - 1.38, -13.0, -6.4, 0.8, CLOTH)
    # the ochre houses set back against the red walls
    T(bm, 72, 97, 0, 22, 14, 27.0, YEL, 2, 2.4, 0.04, w=1.3, h=1.9, step=3.8, pitch=3.6, foot=4)
    T(bm, -34, -20, -8, 20, 4, 24.0, YEL, 3, 2.2, 0.05, w=1.2, h=1.8, step=4.0, pitch=3.5, foot=24)


def white_palace(bm):
    T(bm, 98, 143, -16, 26, -2, 30.5, WHITE, 6, 3.4, 0.065, w=1.6, h=2.5, step=4.5, pitch=4.4, kind="balcony", gold=True, foot=30)
    T(bm, 96, 112, -8, 20, 10, 27.5, WHITE, 2, 2.4, 0.05, foot=6)
    # the East Sunshine Hall: a yellow curtained storey and gilded eaves on the roof
    T(bm, 106, 138, -12, 16, 30.0, 35.0, WHITE, 1, 2.0, 0.03, "gold", w=2.2, h=2.0, pitch=3.5, first=30.7, foot=1)
    f = Face((104, -12), (1, 0), 30, 0.02)
    f.slab(bm, 2.0, 34.0, 33.0, 34.0, 0.0, 1.2, YCLOTH)
    gold_roof(bm, 120, -2, 37.6, 13, 9, 3.2, drum=False)
    box(bm, 115, -5, 125, 1, 34.6, 35.6, RED)
    for x in (108, 114, 130, 136):
        banner(bm, x, -10, 35.0, 1.0)


def wings(bm):
    # east: the long block, the end block and the great round bastion
    T(bm, 140, 195, -4, 30, -18, 15.0, WHITE, 5, 2.8, 0.065, w=1.4, h=2.2, step=4.3, pitch=4.0, foot=24, slits=1)
    T(bm, 193, 220, -8, 26, -34, 11.5, WHITE, 4, 2.8, 0.08, w=1.5, h=2.3, step=4.2, pitch=3.8, slits=5, foot=22)
    T(bm, 218, 236, 14, 40, -30, -2.0, WHITE, 3, 2.2, 0.07, slits=2, foot=20)
    bastion(bm, 186, -8, 12.0, -52.0, 1.0, WHITE, 0.075, 3.0, [(-9.0, 1.2, 1.8, 3), (-18.0, 0.7, 1.2, 3)])
    # west: long white block, forward bastion block, the round tower at the top
    T(bm, -135, -85, -32, 4, -14, 9.5, WHITE, 3, 2.6, 0.075, w=1.4, h=2.6, step=4.6, pitch=4.2, slits=2, foot=24)
    T(bm, -87, -52, -34, 0, -22, 13.5, WHITE, 4, 2.6, 0.085, w=1.3, h=2.3, step=4.4, pitch=4.0, slits=3, foot=24)
    T(bm, -54, -13, -24, 4, -14, 7.5, WHITE, 3, 2.2, 0.075, w=1.2, h=2.0, step=4.2, pitch=3.8, slits=2, foot=26)
    T(bm, -50, -22, -12, 16, 4, 17.0, WHITE, 2, 2.2, 0.05, foot=10)
    T(bm, -68, -37, -8, 26, 6, 27.5, WHITE, 3, 2.6, 0.055, w=1.2, h=2.0, step=4.2, pitch=3.8, foot=30)
    bastion(bm, -79, -6, 8.0, -20.0, 29.0, WHITE, 0.045, 2.6, [(13.0, 0.8, 1.2, 3)])
    # the back (north) range, which closes the silhouette from the pond
    T(bm, -40, 30, 24, 44, -6, 31.0, WHITE, 4, 3.0, 0.07, faces="NEW", foot=34)
    T(bm, 26, 100, 22, 42, -8, 24.0, WHITE, 4, 2.6, 0.07, faces="NE", foot=34)
    T(bm, -90, -40, 2, 32, -14, 11.0, WHITE, 3, 2.4, 0.07, faces="NW", foot=30)


def ramparts(bm):
    """The high white walls and small terraces that carry the palaces down the south face of the hill."""
    T(bm, 100, 196, -30, -6, -38, -15.0, WHITE, 0, 1.2, 0.10, slits=3, first=-22.0, faces="SEW", turrets=False, foot=16)
    T(bm, -90, -56, -46, -28, -30, -11.5, WHITE, 1, 2.0, 0.07, w=1.5, h=2.2, pitch=3.4, faces="SEW", turrets=False, foot=16)
    T(bm, -54, -22, -40, -22, -31, -14.0, WHITE, 1, 2.0, 0.07, w=1.5, h=2.2, pitch=3.4, faces="SEW", turrets=False, foot=16)
    # the houses and the yellow hall low on the slope
    T(bm, -108, -42, -84, -70, -57, -44.0, WHITE, 2, 2.0, 0.05, w=1.8, h=2.2, step=4.5, pitch=4.5, faces="SEW", turrets=False, foot=12)
    T(bm, 84, 116, -76, -62, -55, -45.5, YEL, 1, 1.8, 0.03, "balcony", w=2.0, h=2.4, pitch=3.2, faces="SEW", turrets=False, foot=12)


# the great stair ramps on the south face: (x, y, z) turning points, z the walking surface
EAST_STAIR = [(214, -82, -60.0), (134, -58, -38.0), (170, -52, -33.0), (116, -40, -19.0), (132, -34, -15.0), (102, -31, -9.0)]
WEST_STAIR = [(-122, -98, PLAIN), (-108, -74, -52.0), (-96, -58, -34.0), (-89, -44, -20.0), (-78, -36, -14.0)]
MID_STAIR = [(74, -96, -64.0), (44, -72, -50.0), (12, -52, -34.0), (-14, -42, -20.0), (-20, -30, -12.0)]
LOW_EAST = [(240, -96, PLAIN), (178, -80, -54.0), (126, -66, -45.0), (74, -96, -64.0)]


def on_rock(pts, rise=5.0):
    """The ramps ride a few metres over the hill: never higher, so the walls under them stay low and the rock shows."""
    out = []
    for i, ((x0, y0, z0), (x1, y1, z1)) in enumerate(zip(pts, pts[1:])):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 12))
        for k in range(0 if i == 0 else 1, n + 1):
            x, y, z = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, z0 + (z1 - z0) * k / n
            g = pf.gz(x, y)
            out.append((x, y, max(PLAIN, min(max(z, g + 1.5), g + rise))))
    return out


def stair(bm, pts, w=6.0, people=0):
    turns = {(p[0], p[1]) for p in pts[1:-1]}
    pts = on_rock(pts)
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = V(a), V(b)
        d = V((b.x - a.x, b.y - a.y, 0))
        L = d.length
        d.normalize()
        n = V((-d.y, d.x, 0))
        if n.y > 0:
            n = -n                                                                       # n points down the slope (south)
        steps = max(4, int(L / 1.1))
        for i in range(steps):
            t0, t1 = i / steps, (i + 1) / steps
            p0, p1 = a.lerp(b, t0), a.lerp(b, t1)
            z = max(p0.z, p1.z)
            q = [p0 + n * w / 2, p1 + n * w / 2, p1 - n * w / 2, p0 - n * w / 2]
            top = [V((v.x, v.y, z)) for v in q]
            quad(bm, top if (top[1] - top[0]).cross(top[3] - top[0]).z > 0 else top[::-1], PATH)
            lo = min(p0.z, p1.z) - 0.3
            quad(bm, [V((p0.x + n.x * w / 2, p0.y + n.y * w / 2, lo)), V((p1.x + n.x * w / 2, p1.y + n.y * w / 2, lo)), top[1], top[0]], TRIM)
        # the white walls on both edges, their tops stepping up the slope under dark copings
        for side, hgt in ((1, 1.9), (-1, 1.2)):
            off = n * (side * (w / 2 + 0.45))
            m = max(2, int(L / 3.6))
            for i in range(m):
                p0, p1 = a.lerp(b, i / m), a.lerp(b, (i + 1) / m)
                c0, c1 = p0 + off, p1 + off
                zt = max(p0.z, p1.z) + hgt
                lo = [max(PLAIN, min(pf.gz(c.x, c.y) - 0.1, p.z - 2)) for c, p in ((c0, p0), (c1, p1))]
                lean = n * (side * 0.08)
                ring = lambda c, g, d: [V((c.x, c.y, g)) + lean * (zt - g) * d, V((c.x, c.y, zt))]
                o0, o1 = ring(c0, lo[0], 1), ring(c1, lo[1], 1)
                i0, i1 = [v - n * (side * 0.9) for v in o0], [v - n * (side * 0.9) for v in o1]
                quad(bm, [o0[0], o1[0], o1[1], o0[1]], WHITE)
                quad(bm, [i1[0], i0[0], i0[1], i1[1]], WHITE)
                quad(bm, [o0[0], o0[1], i0[1], i0[0]], WHITE)
                quad(bm, [o1[0], o1[1], i1[1], i1[0]], WHITE)
                up = V((0, 0, 1.35))
                quad(bm, [o0[1], o1[1], o1[1] + up, o0[1] + up], PENBEY)
                quad(bm, [i1[1], i0[1], i0[1] + up, i1[1] + up], PENBEY)
                quad(bm, [o0[1] + up, o1[1] + up, i1[1] + up, i0[1] + up], PENBEY)
                quad(bm, [o0[1], o0[1] + up, i0[1] + up, i0[1]], PENBEY)
                quad(bm, [o1[1], o1[1] + up, i1[1] + up, i1[1]], PENBEY)
        # a landing at the turn
        if (b.x, b.y) in turns:
            box(bm, b.x - w * 0.6, b.y - w * 0.6, b.x + w * 0.6, b.y + w * 0.6, min(pf.gz(b.x, b.y), b.z - 2), b.z + 0.02, TRIM)
    if people:
        pf.walk([tuple(p) for p in pts], people=people, width=w * 0.6)


def poly_house(bm, poly, z0, h, wall=WHITE, rows=True):
    """A flat-roofed Tibetan house on a mapped outline: leaning walls, a dark red frieze, black-framed windows."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
    if area < 0:
        poly = poly[::-1]
    pts = [V((p[0], p[1], 0)) for p in poly]
    n = len(pts)

    def inset(d):
        out = []
        for i in range(n):
            e0, e1 = (pts[i] - pts[i - 1]).normalized(), (pts[(i + 1) % n] - pts[i]).normalized()
            n0, n1 = V((-e0.y, e0.x, 0)), V((-e1.y, e1.x, 0))
            m = n0 + n1
            m = m / max(0.4, 1 + n0.dot(n1))
            out.append(pts[i] + m * d)
        return out
    at = lambda d, z: [p + V((0, 0, z)) for p in inset(d)]
    batter = 0.06
    loft(bm, [at(0, z0 - 1.0), at(batter * (h - 0.4), z0 + h - 1.4)], wall, cap=False)
    loft(bm, [at(batter * h - 0.3, z0 + h - 1.4), at(batter * h - 0.3, z0 + h)], PENBEY)
    loft(bm, [at(batter * h - 0.5, z0 + h - 1.55), at(batter * h - 0.5, z0 + h - 1.35)], TRIM)
    loft(bm, [at(batter * h + 0.4, z0 + h), at(batter * h + 0.4, z0 + h + 0.05)], ROOF)
    xs, ys = [p.x for p in pts], [p.y for p in pts]
    r = random.Random(int(xs[0] * 11 + ys[0] * 5))
    ring = inset(batter * h + 0.9)
    for i in range(n):                                                               # the low parapet round the roof
        a, b = ring[i], ring[(i + 1) % n]
        pf.beam(bm, V((a.x, a.y, z0 + h + 0.35)), V((b.x, b.y, z0 + h + 0.35)), 0.45, 0.6, mat=TRIM)

    def inside(x, y):
        c = False
        for a, b in zip(pts, pts[1:] + pts[:1]):
            if (a.y > y) != (b.y > y) and x < (b.x - a.x) * (y - a.y) / (b.y - a.y) + a.x:
                c = not c
        return c
    x = min(xs) + 4.0
    while x < max(xs) - 3.0:
        y = min(ys) + 4.0
        while y < max(ys) - 3.0:
            w, d, hh = r.uniform(2.4, 4.6), r.uniform(2.0, 3.6), r.uniform(0.9, 2.0)
            if r.random() < 0.55 and all(inside(x + sx * (w / 2 + 1), y + sy * (d / 2 + 1)) for sx in (-1, 1) for sy in (-1, 1)):
                box(bm, x - w / 2, y - d / 2, x + w / 2, y + d / 2, z0 + h, z0 + h + hh, WHITE)
                box(bm, x - w / 2 - 0.2, y - d / 2 - 0.2, x + w / 2 + 0.2, y + d / 2 + 0.2, z0 + h + hh, z0 + h + hh + 0.3, PENBEY)
            y += 8.0
        x += 9.0
    if not rows:
        return
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        L = (b - a).length
        if L < 5:
            continue
        f = Face((a.x, a.y), ((b - a).x, (b - a).y), z0 - 1.0, batter)
        if f.n.y > 0.5:
            continue
        z = z0 + 1.4
        while z + 2.0 < z0 + h - 1.5:
            row(bm, f, L, z, 1.1, 1.5, 3.8, "win")
            z += 3.2


def zhol(bm, mp):
    """The walled village at the foot: mapped outlines where the map has them, plus the wall, its gate and corner towers."""
    d = json.load(open(os.path.join(HERE, "map", "osm.json")))
    for b in d["buildings"]:
        if b.get("k") == "palace":
            continue
        xs, ys = [p[0] for p in b["p"]], [p[1] for p in b["p"]]
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        if not (-150 < cx < 265 and -240 < cy < -42):
            continue
        if any(min(xs) - 2 < a[0] + (b2[0] - a[0]) * t / 20 < max(xs) + 2 and min(ys) - 2 < a[1] + (b2[1] - a[1]) * t / 20 < max(ys) + 2
               for st in (EAST_STAIR, MID_STAIR, LOW_EAST) for a, b2 in zip(st, st[1:]) for t in range(21)) and (max(xs) - min(xs)) < 45:
            continue
        z0 = max(PLAIN, min(pf.gz(x, y) for x, y in zip(xs, ys)))
        h = 7.5 + rnd.random() * 3.5
        if (max(xs) - min(xs)) * (max(ys) - min(ys)) < 220:
            h = 5.0
        poly_house(bm, [tuple(p) for p in b["p"]], z0, h, WHITE if rnd.random() > 0.08 else YEL)
    # small houses between them, so the village is not bare
    for x, y, lx, ly, h in ((-110, -122, 22, 12, 6.5), (-116, -92, 14, 20, 6.0), (-36, -196, 26, 10, 6.0), (5, -200, 22, 10, 7.0), (140, -206, 30, 10, 6.0), (184, -178, 22, 12, 7.5), (165, -160, 16, 10, 5.5),
                            (-22, -130, 14, 12, 6.5), (28, -172, 20, 9, 5.0), (188, -206, 26, 9, 5.5), (-104, -200, 24, 10, 5.5), (118, -130, 16, 10, 6.0)):
        poly_house(bm, [(x - lx / 2, y - ly / 2), (x + lx / 2, y - ly / 2), (x + lx / 2, y + ly / 2), (x - lx / 2, y + ly / 2)], PLAIN, h)
    # the enclosing wall
    for x0, y0, x1, y1 in ((-138, -230, 90, -224), (106, -230, 256, -224), (-138, -224, -132, -46), (250, -224, 256, -20)):
        block(bm, x0, y0, x1, y1, PLAIN, PLAIN + 8.0, WHITE, 0.09, 1.6, (), "", roof=TRIM)
    for x, y in ((-135, -227), (253, -227)):
        block(bm, x - 9, y - 9, x + 9, y + 9, PLAIN, PLAIN + 14.0, WHITE, 0.09, 2.4, [(PLAIN + 8.0, 1.2, 1.6, 4.0, "win")], "SEW", turrets=True)
    # the south gate
    for x0, x1 in ((84, 93), (103, 112)):
        block(bm, x0, -233, x1, -219, PLAIN, PLAIN + 13.0, WHITE, 0.07, 2.2, [(PLAIN + 7.0, 1.1, 1.5, 3.5, "win")], "SEW", turrets=True)
    block(bm, 90, -231, 106, -221, PLAIN + 6.5, PLAIN + 12.0, RED, 0.02, 1.8, [(PLAIN + 7.8, 1.6, 1.6, 3.6, "gold")], "SN")
    gold_roof(bm, 98, -226, PLAIN + 13.0, 11, 8, 2.8, drum=False)
    box(bm, 94, -228, 102, -224, PLAIN + 11.8, PLAIN + 13.1, RED)


def rocks(bm):
    """Outcrops of the Red Hill between the walls and the stairs."""
    r = random.Random(5)
    placed = 0
    tries = 0
    segs = [(V(a), V(b)) for s in (EAST_STAIR, WEST_STAIR, MID_STAIR, LOW_EAST) for a, b in zip(s, s[1:])]

    def near_stair(p):
        for a, b in segs:
            ab = V((b.x - a.x, b.y - a.y, 0))
            t = max(0.0, min(1.0, (V((p[0] - a.x, p[1] - a.y, 0))).dot(ab) / ab.length_squared))
            if math.hypot(p[0] - a.x - ab.x * t, p[1] - a.y - ab.y * t) < 8.5:
                return True
        return False
    while placed < 380 and tries < 9000:
        tries += 1
        x, y = r.uniform(-215, 280), r.uniform(-85, 105)
        g = pf.gz(x, y)
        if g < PLAIN + 3 or g > -3 or near_stair((x, y)) or (-132 < x < 232 and -30 < y < 42):
            continue
        s = r.uniform(1.4, 5.0)
        k = 7
        rings = []
        for lv, (zz, rr) in enumerate(((-0.6, 1.25), (0.08, 0.9), (0.32, 0.35))):
            rings.append([V((x + math.cos(2 * math.pi * i / k) * s * rr * r.uniform(0.7, 1.3), y + math.sin(2 * math.pi * i / k) * s * rr * 0.75 * r.uniform(0.7, 1.3), g + zz * s * r.uniform(0.6, 1.1))) for i in range(k)])
        loft(bm, rings, ROCK)
        placed += 1


def clump(bm, r, x, y, z, s, m):
    """A low evergreen or dry bush: a lumpy ball, cheap and there in every season."""
    k = 6
    loft(bm, [[V((x + math.cos(2 * math.pi * i / k + lv) * s * rr * r.uniform(0.7, 1.25), y + math.sin(2 * math.pi * i / k + lv) * s * rr * r.uniform(0.7, 1.25), z + zz * s * r.uniform(0.8, 1.2))) for i in range(k)]
              for lv, (zz, rr) in enumerate(((-0.3, 0.6), (0.45, 1.0), (1.05, 0.4)))], m)


def spruce(bm, x, y, z, h):
    for i in range(3):
        a, t = z + h * (0.1 + 0.27 * i), z + h * (0.55 + 0.22 * i)
        lathe(bm, [(h * (0.24 - 0.055 * i), a), (0.05, t)], x, y, n=7, mat=BUSH, smooth=False)


def scrub(bm):
    """Bushes over the Red Hill between the walls, and the row of spruces before the front wall."""
    r = random.Random(21)
    lines = [(a, b) for st in (EAST_STAIR, WEST_STAIR, MID_STAIR, LOW_EAST) for a, b in zip(st, st[1:])]
    houses = ((-8, 112, -46, 6), (80, 120, -82, -54), (-114, -38, -92, -62), (-96, -20, -50, -20), (96, 200, -38, -4))
    n, tries = 0, 0
    while n < 2400 and tries < 40000:
        tries += 1
        x, y = r.uniform(-220, 285), r.uniform(-105, 115)
        g = pf.gz(x, y)
        if g < PLAIN + 3 or (-134 < x < 234 and -30 < y < 46) or any(x0 < x < x1 and y0 < y < y1 for x0, x1, y0, y1 in houses):
            continue
        if any(math.hypot(x - a[0] - (b[0] - a[0]) * t / 8, y - a[1] - (b[1] - a[1]) * t / 8) < 6.5 for a, b in lines for t in range(9)):
            continue
        s = r.uniform(1.2, 3.2)
        clump(bm, r, x, y, g, s, BUSH if math.sin(x * 0.06) + math.sin(y * 0.09 + x * 0.02) + r.uniform(-1, 1) > 0.8 else DRY)
        n += 1
    for x in range(-130, 250, 7):
        if not 74 < x < 122:
            spruce(bm, x + r.uniform(-1, 1), -236.5, pf.gz(x, -236.5), r.uniform(8.0, 11.0))


def build(mp):
    M = materials()
    b = bmesh.new()
    red_palace(b)
    done("pp_red_palace", b, M)
    b = bmesh.new()
    banner_wall(b)
    ramparts(b)
    white_palace(b)
    done("pp_white_palace", b, M)
    b = bmesh.new()
    wings(b)
    done("pp_wings", b, M)
    import bpy
    xs = [(o.matrix_world @ v.co).x for o in bpy.data.objects if o.name.startswith(("pp_red", "pp_white", "pp_wings")) for v in o.data.vertices]
    MEASURES["palace_length"] = max(xs) - min(xs)
    b = bmesh.new()
    stair(b, EAST_STAIR, 7.0, 40)
    stair(b, WEST_STAIR, 6.0, 20)
    stair(b, MID_STAIR, 5.0, 14)
    stair(b, LOW_EAST, 5.0, 10)
    done("pp_stairs", b, M)
    b = bmesh.new()
    zhol(b, mp)
    done("zh_village", b, M)
    b = bmesh.new()
    rocks(b)
    done("hill_rocks", b, M)
    b = bmesh.new()
    scrub(b)
    done("hill_scrub", b, M)
    # pilgrims and visitors: the pavement in front of the village wall, the village lanes, the square
    pf.walk([(-240, -246, None), (-60, -242, None), (98, -240, None), (260, -240, None)] if False else [(x, -242, pf.gz(x, -242)) for x in range(-220, 261, 40)], people=220, width=8)
    pf.walk([(x, -238, pf.gz(x, -238)) for x in range(-130, 251, 40)], people=70, width=3)
    for i in range(200):
        x, y = rnd.uniform(-62, 62), rnd.uniform(-470, -345)
        if abs(x) < 70:
            pf.stand(x, y, None, rnd.uniform(-40, 40) if rnd.random() < 0.6 else rnd.uniform(0, 360))
    for i in range(70):
        pf.stand(98 + rnd.uniform(-35, 35), rnd.uniform(-222, -204) if i % 2 else rnd.uniform(-246, -235), None, rnd.uniform(-30, 30))
    # the flag over the White Palace roof
    mast = bmesh.new()
    prism(mast, (37, -6, 40.0), (37, -6, 47.4), 0.18, 0.1, 8, TRIM, cap=True)
    done("pp_mast", mast, M)
    pf.flag((37, -6, 44.8), (37, -6, 47.4), 4.0, [(0.72, 0.02, 0.015), (0.72, 0.02, 0.015)])
    # willows and poplars round the foot of the hill
    extra = []
    r = random.Random(9)
    for i in range(1500):
        x, y = r.uniform(-230, 300), r.uniform(-215, 130)
        g = pf.gz(x, y)
        if y < -45:
            if -140 < x < 258 and r.random() > 0.16:
                continue
            if g > PLAIN + 8 and r.random() > 0.1:
                continue
        elif g > PLAIN + 16 or -130 < x < 240 and y < 75:
            continue
        if any(abs(x - px) < 22 and abs(y - py) < 12 for px, py, pz in EAST_STAIR + WEST_STAIR) or (75 < x < 120 and y < -185):
            continue
        extra.append((x, y, g, r.uniform(0.55, 0.95), r.choice((0, 1, 1, 2)), r.uniform(0, 6.28)))
    # dry scrub and small trees over the rock
    for i in range(1500):
        x, y = r.uniform(-230, 290), r.uniform(-105, 115)
        g = pf.gz(x, y)
        if g < PLAIN + 4 or (-134 < x < 234 and -34 < y < 46) or (-8 < x < 112 and -46 < y < 0) or (82 < x < 120 and -80 < y < -58) or (-110 < x < -40 and -88 < y < -66):
            continue
        if any(math.hypot(x - a[0] - (b[0] - a[0]) * t, y - a[1] - (b[1] - a[1]) * t) < 6 for st in (EAST_STAIR, WEST_STAIR, MID_STAIR, LOW_EAST) for a, b in zip(st, st[1:]) for t in (0, 0.2, 0.4, 0.6, 0.8, 1)):
            continue
        extra.append((x, y, g - 0.2, r.uniform(0.18, 0.46), r.choice((1, 1, 4)), r.uniform(0, 6.28)))
    mp.extra_trees = extra
    return {"height": TOP}
