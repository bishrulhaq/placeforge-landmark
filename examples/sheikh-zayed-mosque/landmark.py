"""Sheikh Zayed Grand Mosque, Abu Dhabi, after refs/cc_35, cc_46, cc_47, cc_49 and cc_51 and the mapped dome parts.
Local frame: origin under the great dome, +x (u) along the axis to the courtyard and the east gate, +y (v) north. Metres."""
import bmesh, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

AT, BEAR = (19.8, 16.1), 347.4
H, MAIN_R = 107.0, 16.3
KEEP_OUT = [(82.0, 30.0, 70.0), (165.0, 49.0, 60.0), (20.0, 16.0, 55.0)]
MARBLE, WALL, CARVE, DARK, LATTICE, GOLD, SHADE, LAMP = range(8)
FL, CW, CG, CR, CO, CB = range(6)                   # floor, white, green, rose, ochre, blue
FZ = 0.45                                           # the marble floor stands this far above the gardens
rnd = random.Random(11)
DOMES = []                                          # one entry per dome: its top
MEASURES = {}

# ------------------------------------------------------------------ shapes
BULB = [(0.90, 0), (0.965, 0.07), (1.0, 0.20), (0.99, 0.33), (0.945, 0.47), (0.85, 0.61), (0.70, 0.74), (0.50, 0.85), (0.29, 0.93), (0.12, 0.98), (0.05, 1.0)]
ARCH = [(1.0, 0.0), (1.12, 0.09), (1.17, 0.23), (1.12, 0.40), (0.93, 0.58), (0.62, 0.74), (0.30, 0.86), (0.0, 1.0)]      # pointed horseshoe: half width, rise


def face(bm, pts, m, smooth=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = m, smooth
    return f


def finial(g, x, y, z, h):
    """The gold finial: a collar, balls of falling size on a stem and an open crescent."""
    s = h / 10.0
    lathe(g, [(2.3 * s, z - 0.35 * s), (2.2 * s, z + 0.15 * s), (0.9 * s, z + 0.7 * s), (0.35 * s, z + 1.0 * s), (1.15 * s, z + 2.0 * s), (0.35 * s, z + 3.0 * s),
              (0.85 * s, z + 3.9 * s), (0.25 * s, z + 4.7 * s), (0.58 * s, z + 5.4 * s), (0.18 * s, z + 6.0 * s), (0.36 * s, z + 6.6 * s), (0.12 * s, z + 7.1 * s), (0.1 * s, z + 8.0 * s)], x, y, n=12, mat=GOLD)
    cz, r, n = z + 8.9 * s, 1.0 * s, 12
    pts = [(math.cos(math.radians(-60 + 300 * i / n - 90 - 90)), math.sin(math.radians(-60 + 300 * i / n - 90 - 90))) for i in range(n + 1)]
    pts = [(math.cos(math.radians(115 + 310 * i / n)), math.sin(math.radians(115 + 310 * i / n))) for i in range(n + 1)]
    for i, ((a, b), (c, d)) in enumerate(zip(pts, pts[1:])):
        w = 0.05 + 0.2 * s * math.sin(math.pi * (i + 0.5) / n)
        prism(g, (x, y + a * r, cz + b * r), (x, y + c * r, cz + d * r), w, n=5, mat=GOLD)


def bulb(b, g, x, y, z, R, h, fin, n=40):
    """A white onion dome whose foot is at z, its finial `fin` metres tall above the crown."""
    lathe(b, [(R * r, z + h * t) for r, t in BULB], x, y, n, MARBLE)
    lathe(b, [(R * 0.90, z - 0.4), (R * 0.965, z - 0.25), (R * 0.965, z), (R * 0.90, z + 0.15)], x, y, n, CARVE, False)
    finial(g, x, y, z + h - 0.03 * h, fin + 0.03 * h)
    DOMES.append(z + h + fin)


def drum(b, x, y, z0, z1, R, nwin, n=40):
    """The windowed neck under a dome: cornices, arched windows with a colonnette between each pair."""
    lathe(b, [(R * 1.07, z0), (R * 1.07, z0 + 0.5), (R * 0.95, z0 + 0.7), (R * 0.95, z1 - 0.9), (R * 1.02, z1 - 0.6), (R * 1.02, z1 - 0.15), (R * 0.9, z1)], x, y, n, MARBLE, False)
    hw, hh = math.pi * R * 0.95 / nwin * 0.52, (z1 - z0) - 2.0
    for i in range(nwin):
        a = 360.0 * i / nwin
        o, t = pol(1, a), pol(1, a + 90)
        opening(b, V((x, y, z0 + 0.85)) + o * (R * 0.95), t, o, hw, hh, DARK, CARVE)
        if R > 4:
            q = pol(R * 0.98, a + 180.0 / nwin)
            prism(b, (x + q.x, y + q.y, z0 + 0.7), (x + q.x, y + q.y, z1 - 0.9), R * 0.022, n=6, mat=MARBLE)


def opening(b, o, t, n, hw, h, fill, frame=None, steps=True):
    """A pointed horseshoe window or door laid on a wall: o the middle of its sill, t along the wall, n out of it."""
    def outline(w, hh, d, z0=0.0):
        rise = min(hh * 0.62, w * 2.4)
        P = [(-w, z0), (w, z0)] + [(w * a, hh - rise + rise * c) for a, c in ARCH[:-1]] + [(0.0, hh)] + [(-w * a, hh - rise + rise * c) for a, c in ARCH[:-1]][::-1]
        return [o + t * a + V((0, 0, c)) + n * d for a, c in P]
    if frame is not None:
        face(b, outline(hw * 1.3, h * 1.09, 0.08, -0.05), frame)
    face(b, outline(hw, h, 0.14), fill)


def merlons(b, p0, p1, z, h=1.5, step=1.15):
    """The crest of leaf shaped stones along a parapet."""
    p0, p1 = V((p0[0], p0[1], z)), V((p1[0], p1[1], z))
    L = (p1 - p0).length
    n, t = max(1, int(L / step)), (p1 - p0).normalized()
    shape = [(-0.46, 0), (0.46, 0), (0.46, 0.18), (0.24, 0.34), (0.42, 0.58), (0.20, 0.74), (0.0, 1.0), (-0.20, 0.74), (-0.42, 0.58), (-0.24, 0.34), (-0.46, 0.18)]
    for i in range(n):
        o = p0 + t * (L * (i + 0.5) / n)
        face(b, [o + t * (a * L / n) + V((0, 0, c * h)) for a, c in shape], CARVE)


def cornice(b, x0, y0, x1, y1, z, crest=True, h=1.5):
    box(b, x0 - 0.4, y0 - 0.4, x1 + 0.4, y1 + 0.4, z - 0.7, z, MARBLE)
    if crest:
        for a, c in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            merlons(b, a, c, z, h)


def block(b, x0, y0, x1, y1, z1, crest=True, z0=0.0, win=None, h=1.5):
    """A marble block with a cornice, a crest and rows of arched windows: win = (sill, width, height, spacing)."""
    box(b, x0, y0, x1, y1, z0, z1 - 0.7, WALL)
    cornice(b, x0, y0, x1, y1, z1, crest, h)
    if win:
        sill, w, wh, sp = win
        for a, c, n in (((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)), ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0))):
            a, c, n = V((*a, sill)), V((*c, sill)), V((*n, 0))
            L, t = (c - a).length, (c - a).normalized()
            k = int(L / sp)
            for i in range(k):
                opening(b, a + t * (L * (i + 0.5) / k), t, n, w / 2, wh, DARK, CARVE)


def turret(b, g, x, y, z0, z1, w=5.0, R=2.7):
    """A square roof tower with an arched niche on each side and a small dome."""
    box(b, x - w / 2, y - w / 2, x + w / 2, y + w / 2, z0, z1, WALL)
    cornice(b, x - w / 2, y - w / 2, x + w / 2, y + w / 2, z1, False)
    for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        opening(b, V((x + nx * w / 2, y + ny * w / 2, z1 - (z1 - z0) * 0.72)), V((-ny, nx, 0)), V((nx, ny, 0)), w * 0.17, (z1 - z0) * 0.55, DARK, CARVE)
    drum(b, x, y, z1, z1 + 2.2, R * 1.02, 8, 16)
    bulb(b, g, x, y, z1 + 2.4, R, R * 1.65, R * 0.95, 20)


def smalldome(b, g, x, y, z, R=2.4):
    drum(b, x, y, z, z + 2.6, R, 8, 16)
    bulb(b, g, x, y, z + 2.8, R * 1.02, R * 1.65, R * 0.9, 20)


# ------------------------------------------------------------------ the arcades
def column(c, x, y, z, h):
    """A white column with a square plinth, an inlaid vine and the gold palm capital."""
    box(c, x - 0.44, y - 0.44, x + 0.44, y + 0.44, z, z + 0.3, MARBLE)
    top = z + h - 1.25
    lathe(c, [(0.40, z + 0.3), (0.31, z + 0.55), (0.29, top)], x, y, 8, MARBLE, False)
    lathe(c, [(0.30, top - 0.12), (0.42, top + 0.38), (0.48, top + 0.80), (0.42, top + 1.18), (0.20, top + 1.30)], x, y, 8, LATTICE, False, 22.5, 382.5)
    for k, (zc, r) in enumerate(((0.06, 0.37), (0.32, 0.45), (0.58, 0.50))):      # rows of pointed scales, widening upwards
        for i in range(8):
            a = 45.0 * i + 22.5 * (k % 2)
            mid = V((x, y, top + zc))
            face(c, [mid + V((0, 0, -0.18)) + pol(r - 0.05, a), mid + pol(r, a + 19), mid + V((0, 0, 0.18)) + pol(r + 0.07, a), mid + pol(r, a - 19)], GOLD)
    for i in range(16):                                                           # the drooping palm fronds, long and short in turn
        a, long = 22.5 * i, i % 2 == 0
        r1, tip = (0.68, 0.64) if long else (0.62, 0.86)
        hub, out, end = V((x, y, top + (1.34 if long else 1.22))), V((x, y, top + (1.16 if long else 1.10))), V((x, y, top + tip))
        face(c, [hub + pol(0.22, a - 16), out + pol(r1 * 0.92, a - 9), out + pol(r1, a), out + pol(r1 * 0.92, a + 9), hub + pol(0.22, a + 16)], GOLD)
        face(c, [out + pol(r1 * 0.92, a - 9), end + pol(r1 * 0.94, a), out + pol(r1 * 0.92, a + 9), out + pol(r1, a)], GOLD)


def inlay(c, x, y, z, h, nx, ny):
    """The stone vine on one side of a shaft: a thin stem and small flowers."""
    n, t = V((nx, ny, 0)), V((-ny, nx, 0))
    o = V((x, y, z)) + n * 0.31
    m = [CG, CG]
    for i in range(6):
        a, b = 0.45 + i * (h - 1.9) / 6, 0.45 + (i + 1) * (h - 1.9) / 6
        s = 0.07 if i % 2 else -0.07
        face(c, [o + t * (s - 0.018) + V((0, 0, a)), o + t * (s + 0.018) + V((0, 0, a)), o + t * (-s + 0.018) + V((0, 0, b)), o + t * (-s - 0.018) + V((0, 0, b))], SHADE)
        p = o + t * (-s * 1.6) + V((0, 0, b - 0.15)) + n * 0.005
        face(c, [p + V((0, 0, 0.11)), p + t * 0.09, p - V((0, 0, 0.11)), p - t * 0.09], (LAMP, DARK, GOLD)[i % 3])


def arch_bay(b, o, t, n, L, depth, spring, crown, top, hw):
    """One bay of arcade wall: o the bay's start on the outer face, t along, n outwards. The wall is `depth` thick."""
    mid = L / 2
    curve = [(mid - hw * a, spring + (crown - spring) * c) for a, c in ARCH]                     # left half, springing to point
    curve += [(2 * mid - a, c) for a, c in curve[-2::-1]]
    P = lambda a, c, d: o + t * a - n * d + V((0, 0, c))
    for d, flip in ((0.0, False), (depth, True)):
        for (a0, c0), (a1, c1) in zip(curve, curve[1:]):
            q = [P(a0, c0, d), P(a1, c1, d), P(a1, top, d), P(a0, top, d)]
            face(b, q[::-1] if flip else q, WALL)
        for a0, a1 in ((0.0, curve[0][0]), (curve[-1][0], L)):
            if a1 - a0 > 0.02:
                q = [P(a0, spring, d), P(a1, spring, d), P(a1, top, d), P(a0, top, d)]
                face(b, q[::-1] if flip else q, WALL)
    for (a0, c0), (a1, c1) in zip(curve, curve[1:]):                                              # the soffit
        face(b, [P(a0, c0, 0), P(a0, c0, depth), P(a1, c1, depth), P(a1, c1, 0)], MARBLE, True)
        face(b, [P(a0, c0, -0.09), P(a1, c1, -0.09), P(mid + (a1 - mid) * 1.13, spring + (c1 - spring) * 1.09, -0.09), P(mid + (a0 - mid) * 1.13, spring + (c0 - spring) * 1.09, -0.09)], CARVE)   # the raised band round the arch
    q = (top + crown) / 2 + 0.25                                                                 # a carved flower over each pier and a band under the crest
    for d in (-0.07,):
        face(b, [P(0.62 * math.cos(math.pi * i / 8) * (1.0 if i % 2 == 0 else 0.45), q - 0.9 + 0.62 * math.sin(math.pi * i / 8) * (1.0 if i % 2 == 0 else 0.45), d) for i in range(16)], CARVE)
        face(b, [P(0, top - 0.35, d), P(L, top - 0.35, d), P(L, top - 0.12, d), P(0, top - 0.12, d)], CARVE)
    for a0, a1 in ((0.0, mid - hw), (mid + hw, L)):                                               # underside of the pier heads
        face(b, [P(a0, spring, 0), P(a0, spring, depth), P(a1, spring, depth), P(a1, spring, 0)], MARBLE)


def arcade(b, c, g, a, e, width, sides=(1, 1), z=FZ, spring=4.9, crown=8.7, top=11.4, bay=4.25, people=None):
    """A gallery from a to e (its middle line), `width` deep: arches on both faces, three rows of paired columns, a flat roof with crests."""
    a, e = V((a[0], a[1], 0)), V((e[0], e[1], 0))
    L, t = (e - a).length, (e - a).normalized()
    n = V((-t.y, t.x, 0))
    k = max(1, round(L / bay))
    bl = L / k
    box_pts = lambda d0, d1, z0, z1, m: loft(b, [[a + n * d0 + V((0, 0, zz)), a + n * d1 + V((0, 0, zz)), e + n * d1 + V((0, 0, zz)), e + n * d0 + V((0, 0, zz))] for zz in (z0, z1)], m)
    w = width / 2
    box_pts(-w - 0.15, w + 0.15, top, top + 0.75, MARBLE)
    box_pts(-w, w, top - 0.5, top, CARVE)
    for s in (-1, 1):
        for i in range(k):
            arch_bay(b, a + t * (bl * i) + n * (s * w) + V((0, 0, 0)), t, n * s, bl, 0.9, spring, crown, top, bl / 2 - 0.62)
        merlons(b, a + n * (s * (w + 0.1)), e + n * (s * (w + 0.1)), top + 0.75, 1.55)
    for i in range(k + 1):
        p = a + t * (bl * i)
        for s in (-1.0, 0.0, 1.0):
            d = n * (s * (w - 0.45))
            for q in (-0.38, 0.38):
                x = p + d + t * q
                if (q < 0 and i == 0) or (q > 0 and i == k):
                    continue
                column(c, x.x, x.y, z, spring - z)
                if s:
                    inlay(c, x.x, x.y, z, spring - z, n.x * s, n.y * s)
        box_pts_c = p + V((0, 0, 0))
        if 0 < i < k:                                                                           # the ribs of the ceiling
            pf.beam(b, p + n * (w - 0.9) + V((0, 0, top - 0.8)), p - n * (w - 0.9) + V((0, 0, top - 0.8)), 0.3, 0.6, mat=MARBLE)


def roofdome(b, g, x, y, z=12.15, R=5.0):
    lathe(b, [(R * 1.25, z - 0.1), (R * 1.25, z + 1.3), (R * 1.1, z + 1.5)], x, y, 24, WALL, False)
    drum(b, x, y, z + 1.4, z + 4.4, R * 0.98, 16, 24)
    bulb(b, g, x, y, z + 4.7, R * 1.04, R * 1.66, R * 0.75, 32)


# ------------------------------------------------------------------ the minarets
def railing(g, x, y, z, R, n=8, turn=22.5, h=1.3):
    P = [V((x, y, z)) + pol(R, turn + 360.0 * i / n) for i in range(n)]
    for p, q in zip(P, P[1:] + P[:1]):
        for zz in (h, h * 0.18):
            pf.beam(g, p + V((0, 0, zz)), q + V((0, 0, zz)), 0.16, mat=GOLD)
        for j in range(5):
            r = p.lerp(q, j / 5)
            pf.beam(g, r, r + V((0, 0, h)), 0.13 if j == 0 else 0.07, mat=GOLD)


def corbel(b, x, y, z0, z1, r0, r1, n):
    """A balcony's underside: a flaring ring with a pointed hood on every side."""
    turn = 180.0 / n
    lathe(b, [(r0, z0), (r0 * 1.04, z0 + (z1 - z0) * 0.25), (r0 + (r1 - r0) * 0.55, z0 + (z1 - z0) * 0.68), (r1, z1 - 0.9), (r1, z1), (r1 * 0.6, z1)], x, y, n, MARBLE, False, turn, 360 + turn)
    for i in range(n):
        o, t = pol(1, turn + 360.0 * (i + 0.5) / n), pol(1, turn + 360.0 * (i + 0.5) / n + 90)
        d = (r0 + (r1 - r0) * 0.5) * math.cos(math.pi / n) + 0.15
        opening(b, V((x, y, z0 + (z1 - z0) * 0.18)) + o * d, t, o, math.pi * d / n * 0.5, (z1 - z0) * 0.62, SHADE, CARVE)


def minaret(b, g, x, y):
    w = 9.4
    box(b, x - w / 2, y - w / 2, x + w / 2, y + w / 2, 0, 45.0, WALL)
    box(b, x - w / 2 - 0.35, y - w / 2 - 0.35, x + w / 2 + 0.35, y + w / 2 + 0.35, 44.3, 45.0, MARBLE)
    for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1)):                                           # two little balconies on each side
        n, t = V((nx, ny, 0)), V((-ny, nx, 0))
        for z in (24.5, 37.5):
            o = V((x, y, z)) + n * (w / 2)
            opening(b, o + V((0, 0, 0.1)), t, n, 0.6, 2.4, DARK, CARVE)
            face(b, [o + t * -1.5 + n * 1.2, o + t * 1.5 + n * 1.2, o + t * 1.5, o + t * -1.5], MARBLE)
            face(b, [o + t * -1.5 + n * 1.2, o + V((0, 0, -2.4)), o + t * 1.5 + n * 1.2], MARBLE)
            for s in (-1, 1):
                face(b, [o + t * (1.5 * s), o + t * (1.5 * s) + n * 1.2, o + V((0, 0, -2.4))], CARVE)
            P = [o + t * -1.45, o + t * -1.45 + n * 1.15, o + t * 1.45 + n * 1.15, o + t * 1.45]
            for p, q in zip(P, P[1:]):
                pf.beam(g, p + V((0, 0, 1.1)), q + V((0, 0, 1.1)), 0.16, mat=GOLD)
                for j in range(6):
                    r = p.lerp(q, j / 5)
                    pf.beam(g, r, r + V((0, 0, 1.1)), 0.08, mat=GOLD)
    oct_ = lambda prof, m=MARBLE: lathe(b, prof, x, y, 8, m, False, 22.5, 382.5)
    oct_([(5.0, 45.0), (4.6, 46.6), (4.9, 46.8), (4.3, 48.0), (4.5, 48.2), (3.95, 49.0), (3.95, 59.0), (4.3, 59.2), (4.3, 59.8), (3.95, 60.0)])
    for i in range(8):
        o, t = pol(1, 45.0 * i), pol(1, 45.0 * i + 90)
        opening(b, V((x, y, 50.6)) + o * (3.95 * math.cos(math.pi / 8)), t, o, 0.62, 6.6, CARVE, MARBLE)
    corbel(b, x, y, 59.8, 68.0, 3.95, 6.3, 8)
    railing(g, x, y, 68.0, 6.15)
    lathe(b, [(3.3, 68.0), (3.3, 69.0), (3.0, 69.2), (3.0, 79.0), (3.3, 79.3)], x, y, 24, MARBLE, False)
    for i in range(12):                                                                          # the crossing lattice on the round shaft
        for s in (-1, 1):
            p = [V((x, y, 69.3 + 9.6 * k / 5)) + pol(3.06, 30.0 * i + s * 96.0 * k / 5) for k in range(6)]
            for u, v in zip(p, p[1:]):
                pf.beam(b, u, v, 0.17, mat=CARVE)
    corbel(b, x, y, 79.0, 85.0, 3.05, 4.5, 12)
    railing(g, x, y, 85.0, 4.35, 12, 15.0)
    lathe(b, [(2.5, 85.0), (2.5, 86.6), (0.05, 86.6)], x, y, 16, MARBLE, False)
    lathe(b, [(1.25, 86.6), (1.25, 93.0)], x, y, 12, SHADE, False)
    for i in range(8):                                                                           # the open lantern of slim columns
        q = pol(2.15, 45.0 * i + 22.5)
        prism(b, (x + q.x, y + q.y, 86.6), (x + q.x, y + q.y, 92.6), 0.27, n=8, mat=MARBLE)
        o, t = pol(1, 45.0 * i + 45), pol(1, 45.0 * i + 135)
    lathe(b, [(2.5, 92.4), (2.5, 93.4), (2.2, 93.6), (3.2, 95.6), (3.2, 96.2), (1.2, 96.2)], x, y, 16, MARBLE, False)
    railing(g, x, y, 96.2, 3.05, 8, 22.5, 1.1)
    lathe(b, [(1.5, 96.2), (1.25, 99.0), (1.6, 99.6)], x, y, 16, MARBLE, False)
    lathe(g, [(1.6, 99.5), (2.05, 100.4), (1.85, 101.4), (0.9, 102.3), (0.3, 102.8)], x, y, n=16, mat=GOLD)
    finial(g, x, y, 102.6, H - 102.6)


# ------------------------------------------------------------------ the prayer hall, its portals and the east gate
def portal(b, o, n, hw, h, door=True):
    """A tall horseshoe portal with a gold lattice door."""
    t = V((-n[1], n[0], 0))
    n = V((n[0], n[1], 0))
    o = V((o[0], o[1], FZ))
    opening(b, o, t, n, hw * 1.16, h * 1.08, SHADE, CARVE)
    opening(b, o + n * 0.08, t, n, hw * 0.92, h * 0.93, LATTICE if door else DARK, MARBLE)
    if door:
        for i in range(-3, 4):
            pf.beam(b, o + t * (hw * 0.24 * i) + n * 0.28, o + t * (hw * 0.24 * i) + n * 0.28 + V((0, 0, h * 0.5)), 0.12, mat=GOLD)
        for z in (h * 0.17, h * 0.34, h * 0.51):
            pf.beam(b, o + t * -hw * 0.85 + n * 0.28 + V((0, 0, z)), o + t * hw * 0.85 + n * 0.28 + V((0, 0, z)), 0.12, mat=GOLD)


def carving(b, o, n, w, h, k):
    """The raised marble vines on a portal wall: curling stems and rosettes, very low relief."""
    t = V((-n[1], n[0], 0))
    n = V((n[0], n[1], 0))
    o = V((o[0], o[1], o[2])) + n * 0.1
    for i in range(k):
        a, z = rnd.uniform(-w, w), rnd.uniform(0, h)
        p = o + t * a + V((0, 0, z))
        r = rnd.uniform(0.35, 0.8)
        a0 = rnd.uniform(0, 6.28)
        pts = [p + t * (r * (1 - j / 14) * math.cos(a0 + j * 0.5)) + V((0, 0, r * (1 - j / 14) * math.sin(a0 + j * 0.5))) for j in range(11)]
        for u, v in zip(pts, pts[1:]):
            pf.beam(b, u, v, 0.11, mat=CARVE)


def prayer_hall(b, g):
    # the wings beside the hall
    for s, edge in ((1, 82.0), (-1, -90.0)):
        y0, y1 = sorted((s * 36.0, edge - s * 0.5))
        block(b, -27.5, y0, 14.0, y1, 12.6, win=(2.2, 2.2, 5.2, 5.6))
        block(b, -20.0, min(s * 36, s * 66), 8.0, max(s * 36, s * 66), 19.0, z0=12.0, win=(13.2, 1.5, 3.4, 4.0))
        cy = 80.0 if s > 0 else -80.0
        # the side entrance under its own dome
        box(b, -8.0, cy - 9.0, 12.0, min(cy + 10.0, 89.6) if s > 0 else cy + 9.0, 0, 16.5, WALL)
        ey = 89.6 if s > 0 else -92.0
        box(b, -10.0, min(ey, ey - s * 7), 14.0, max(ey, ey - s * 7), 0, 17.0, WALL)
        cornice(b, -10.0, min(ey, ey - s * 7), 14.0, max(ey, ey - s * 7), 17.0, False)
        portal(b, (2.0, ey), (0, s), 3.2, 12.0)
        for dx in (-7.5, 7.5):
            portal(b, (2.0 + dx, ey), (0, s), 1.4, 7.0)
        carving(b, (2.0, ey, 13.2), (0, s), 8.0, 3.2, 46)
        drum(b, 2.0, cy, 17.0, 22.4, 7.0, 16)
        bulb(b, g, 2.0, cy, 22.8, 7.4, 12.2, 5.5)
        roofdome(b, g, -18.0, 76.0 if s > 0 else -82.0, 12.6, 5.0)
        for x, y in ((-23.4, 42), (-23.4, 50), (-23.4, 58), (11.2, 65.5)):
            smalldome(b, g, x, s * y, 12.6, 2.5)
        turret(b, g, -17.0, s * 63.0, 12.0, 24.0, 4.6, 2.4)
    # the great hall: a low skirt, the tall middle and the square under the main dome
    block(b, -30.0, -37.0, 40.0, 35.0, 19.0, win=(2.0, 2.4, 6.0, 5.4))
    block(b, -24.0, -30.0, 27.0, 30.0, 28.0, z0=18.0, win=(19.6, 2.0, 5.2, 4.6))
    block(b, -18.0, -19.0, 18.0, 19.0, 35.0, z0=27.0, win=(28.6, 1.6, 4.0, 4.0), h=1.8)
    lathe(b, [(19.0, 34.6), (19.0, 37.6), (17.6, 38.0)], 0, 0, 16, WALL, False)
    for i in range(16):
        o, t = pol(1, 22.5 * i + 11.25), pol(1, 22.5 * i + 101.25)
        opening(b, V((0, 0, 35.2)) + o * (19.0 * math.cos(math.pi / 16)), t, o, 0.9, 2.2, DARK, CARVE)
    drum(b, 0, 0, 37.6, 49.4, 15.6, 24, 64)
    bulb(b, g, 0, 0, 49.9, MAIN_R, 26.6, 85.0 - 76.5, 72)
    for x in (-20.5, 20.5):                                                                      # the four corner towers with small domes
        for y in (-19.0, 19.0):
            turret(b, g, x, y, 27.0, 40.0, 5.6, 3.0)
    for x, y in ((-27.0, -33), (-27.0, 33), (-27.0, -18), (-27.0, 18), (33, -33), (33, 33)):
        turret(b, g, x, y, 18.0, 24.0, 5.0, 2.7)
    for x, y in ((0, -25), (0, 25), (22, -11), (22, 11), (-10, -25), (10, -25), (-10, 25), (10, 25)):
        smalldome(b, g, x, y, 28.0, 2.3)
    # the two side domes
    for s in (-1, 1):
        cy = s * 46.0
        block(b, -11.0, cy - 13.0, 18.0, cy + 13.0, 27.0, z0=12.0, win=(20.0, 1.8, 4.4, 4.4))
        lathe(b, [(13.0, 26.6), (13.0, 29.6), (12.0, 30.0)], 3.5, cy, 16, WALL, False)
        drum(b, 3.5, cy, 29.6, 40.4, 10.6, 20, 48)
        bulb(b, g, 3.5, cy, 40.9, 11.2, 18.4, 65.0 - 59.3, 56)
        for dx, dy in ((-11.5, -10.5), (-11.5, 10.5), (12.5, -10.5), (12.5, 10.5)):
            smalldome(b, g, 3.5 + dx, cy + dy, 27.0, 2.2)
    # the west end: the mihrab wall
    block(b, -42.0, -14.0, -28.0, 9.5, 22.0, win=(8.0, 1.6, 5.0, 4.6))
    block(b, -44.5, -4.6, -40.0, 2.0, 17.0, False)
    drum(b, -31.0, -1.5, 22.0, 27.0, 6.7, 14)
    bulb(b, g, -31.0, -1.5, 27.4, 7.0, 11.6, 6.0)
    # the front to the courtyard: a screen wall with three portals between two piers, its dome behind
    block(b, 38.0, -20.0, 51.0, 20.0, 21.5, False)
    for s in (-1, 1):
        block(b, 40.0, min(s * 18, s * 25.5), 53.0, max(s * 18, s * 25.5), 24.0, False)
        turret(b, g, 45.0, s * 22.0, 23.0, 30.0, 4.6, 2.5)
        carving(b, (53.0, s * 21.8, 2.5), (1, 0), 2.2, 19.0, 55)
        portal(b, (51.0, s * 11.5), (1, 0), 2.1, 10.0, False)
    portal(b, (51.0, 0.0), (1, 0), 4.3, 14.6)
    carving(b, (51.0, 0.0, 15.8), (1, 0), 13.0, 4.6, 110)
    for s in (-1, 1):
        carving(b, (51.0, s * 7.0, 9.0), (1, 0), 1.6, 8.0, 22)
    drum(b, 44.5, 0, 21.5, 27.2, 8.0, 18)
    bulb(b, g, 44.5, 0, 27.6, 8.4, 13.8, 6.4)
    for s in (-1, 1):
        smalldome(b, g, 44.5, s * 12.5, 21.5, 2.6)


def east_gate(b, g):
    block(b, 180.0, -21.5, 197.5, 17.8, 16.5)
    for s in (-1, 1):
        block(b, 182.0, s * 13 - 5.0 - 2, 199.0, s * 13 + 5.0 - 2, 20.0, False)
        turret(b, g, 190.5, s * 13 - 2, 19.4, 25.0, 4.4, 2.4)
    for nx, x in ((1, 197.5), (-1, 180.0)):
        xx = 199.0 if nx > 0 else x
        portal(b, (x, -2.0), (nx, 0), 3.6, 12.0, False)
        carving(b, (x, -2.0, 12.8), (nx, 0), 6.0, 2.6, 34)
    drum(b, 188.0, -2.0, 16.5, 21.0, 6.4, 16)
    bulb(b, g, 188.0, -2.0, 21.4, 6.7, 11.0, 5.0)


# ------------------------------------------------------------------ floor, mosaic, pool edges
def flower(f, x, y, r, m, z, a0):
    """A big stone flower: eight petals and a heart."""
    for i in range(8):
        a = a0 + 45 * i
        face(f, [V((x, y, z)), V((x, y, z)) + pol(r * 0.62, a - 24), V((x, y, z)) + pol(r, a), V((x, y, z)) + pol(r * 0.62, a + 24)], m)
    face(f, [V((x, y, z + 0.01)) + pol(r * 0.28, a0 + 30 * i) for i in range(12)], CO if m != CO else CR)


def leaf(f, p, a, L, z):
    d, s = pol(1, a), pol(1, a + 90)
    o = V((p[0], p[1], z))
    face(f, [o, o + d * L * 0.4 + s * L * 0.22, o + d * L * 0.75 + s * L * 0.14, o + d * L, o + d * L * 0.7 - s * L * 0.16, o + d * L * 0.35 - s * L * 0.2], CG)


def vine(f, start, heading, length, z, wd=0.75):
    """A curling stem with leaves, ending in a flower. Returns nothing; stays inside the courtyard."""
    x, y = start
    a, n = heading, int(length / 2.0)
    sw = rnd.choice((-1, 1))
    for i in range(n):
        a += sw * (6 + 5 * math.sin(i * 0.5))
        if i % 11 == 10:
            sw = -sw
        nx, ny = x + 2.0 * math.cos(math.radians(a)), y + 2.0 * math.sin(math.radians(a))
        if not (60.5 < nx < 176.0 and -71.5 < ny < 65.5):
            a += 110 * sw
            continue
        w = wd * (1 - 0.65 * i / n) / 2
        q = pol(w, a + 90)
        face(f, [V((x, y, z)) - q, V((nx, ny, z)) - q, V((nx, ny, z)) + q, V((x, y, z)) + q], CG)
        if i % 3 == 1:
            leaf(f, (nx, ny), a + rnd.choice((-1, 1)) * rnd.uniform(40, 75), rnd.uniform(3.4, 6.4), z + 0.004)
        if i % 9 == 5:
            q = pol(3.2, a + sw * -80)
            if 63 < nx + q.x < 173 and -69 < ny + q.y < 63:
                flower(f, nx + q.x, ny + q.y, rnd.uniform(2.2, 4.0), rnd.choice((CR, CO, CB, CW)), z + 0.012, rnd.uniform(0, 90))
        x, y = nx, ny
    flower(f, x, y, rnd.uniform(3.8, 6.4), rnd.choice((CR, CR, CO, CB)), z + 0.016, rnd.uniform(0, 90))


def floors(mp):
    f = bmesh.new()
    box(f, -29.5, -89.5, 58.0, 81.5, -0.3, FZ - 0.05, FL)                                        # under the hall and its wings
    box(f, 56.0, -90.4, 199.0, 82.0, -0.3, FZ - 0.08, FL)                                        # under the court and its galleries
    z = FZ + 0.01
    box(f, 58.0, -74.0, 178.0, 68.0, FZ - 0.3, FZ - 0.02, CW)                                    # the court: 120 m by 142 m
    for x in range(66, 178, 8):                                                                  # joints of the white slabs
        box(f, x - 0.04, -73.8, x + 0.04, 67.8, FZ - 0.02, FZ - 0.008, FL)
    for s, y in ((1, 68.0), (-1, -74.0)):
        for x in (66, 100, 142):
            vine(f, (x, y - s * 2.5), -s * 20, 70, z + (x % 3) * 0.004, 2.0)
            vine(f, (x + 12, y - s * 3.0), 180 + s * 35, 48, z + 0.02, 1.4)
    for i, (x, y, a) in enumerate(((62, 55, -40), (62, -62, 35), (174, 55, 220), (174, -62, 140), (62, 10, 25), (174, -10, 200))):
        vine(f, (x, y), a, 64, z + 0.022 + 0.002 * i, 1.6)
    for i in range(260):                                                                         # small sprigs near the edges
        x, y = rnd.uniform(62, 174), rnd.choice((rnd.uniform(-71, -48), rnd.uniform(42, 65)))
        leaf(f, (x, y), rnd.uniform(0, 360), rnd.uniform(1.5, 3.0), z + 0.026)
        if i % 3 == 0:
            flower(f, x, y, rnd.uniform(0.7, 1.4), rnd.choice((CR, CO, CB)), z + 0.03, rnd.uniform(0, 90))
    return done("court_floor", f, F_MATS, BEAR, AT)


def pool_rims(mp):
    """The blue and white tiled edge of each pool beside the galleries."""
    r = bmesh.new()
    c, s = math.cos(math.radians(12.6)), math.sin(math.radians(12.6))
    loc = lambda p: ((p[0] - AT[0]) * c + (p[1] - AT[1]) * s, -(p[0] - AT[0]) * s + (p[1] - AT[1]) * c)
    for w in mp.water:
        pts = [loc(p) for p in (w["p"] if isinstance(w, dict) else w)]
        if not all(-60 < x < 235 and -115 < y < 110 for x, y in pts):
            continue
        if pts[0] == pts[-1]:
            pts = pts[:-1]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            pf.beam(r, V((x0, y0, 0.03)), V((x1, y1, 0.03)), 0.9, 0.16, mat=0)
            pf.beam(r, V((x0, y0, 0.12)), V((x1, y1, 0.12)), 0.35, 0.04, mat=1)
    return done("court_poolrim", r, [F_MATS[CW], F_MATS[CB]], BEAR, AT)


def visitors():
    """Visitors in the long covering dress the mosque asks for: white kanduras and black abayas, small and plain, standing in small groups in the galleries and at the edge of the court."""
    m = [mat("court_kandura", (0.80, 0.79, 0.76), 0.8, 0.0, (0.34, 0.5, 1.0), 0.12), mat("court_abaya", (0.012, 0.012, 0.016), 0.8), mat("court_skin", (0.35, 0.17, 0.09), 0.7)]
    b, r = bmesh.new(), random.Random(23)

    def one(x, y, k):
        h = r.uniform(0.94, 1.05)
        lathe(b, [(0.24 * h, FZ), (0.17 * h, FZ + 0.9 * h), (0.23 * h, FZ + 1.38 * h), (0.09 * h, FZ + 1.5 * h)], x, y, 8, k, False)
        lathe(b, [(0.07, FZ + 1.48 * h), (0.115, FZ + 1.58 * h), (0.10, FZ + 1.66 * h), (0.02, FZ + 1.71 * h)], x, y, 8, 2, False)
        lathe(b, [(0.16, FZ + 1.46 * h), (0.14, FZ + 1.62 * h), (0.11, FZ + 1.72 * h), (0.02, FZ + 1.75 * h)], x - 0.05, y, 8, k, False)

    for x0, y0, x1, y1, n in ((62, 66, 174, 66.5, 30), (62, -72, 174, -72.5, 26), (60, -24, 60, 24, 18), (62, 72.2, 176, 72.2, 14), (177, -66, 177, 62, 16), (200, -12, 228, -10, 10)):
        for i in range(n):
            x, y, k = x0 + (x1 - x0) * (i + r.random() * 0.6) / n, y0 + (y1 - y0) * (i + r.random() * 0.6) / n + r.uniform(-0.8, 0.8), r.randrange(2)
            for j in range(r.choice((1, 2, 2, 3))):
                one(x + j * 0.62, y + r.uniform(-0.35, 0.35), k if j < 2 else 1 - k)
    done("court_people", b, m, BEAR, AT)


def world(x, y, z=0.0):
    c, s = math.cos(math.radians(12.6)), math.sin(math.radians(12.6))
    return (AT[0] + x * c - y * s, AT[1] + x * s + y * c, z)


F_MATS = []


def clear_trees(mp):
    """The lawns beside the pools are open: mapped trees close to the pools would hide the galleries, so they are left out."""
    c, s = math.cos(math.radians(12.6)), math.sin(math.radians(12.6))
    def keep(t):
        u, v = (t[0] - AT[0]) * c + (t[1] - AT[1]) * s, -(t[0] - AT[0]) * s + (t[1] - AT[1]) * c
        return not (-50 < u < 265 and -145 < v < 135)
    mp.trees = [t for t in mp.trees if keep(t)]


def build(mp):
    clear_trees(mp)
    night = (0.34, 0.50, 1.0)
    M = [mat("zm_marble", (0.88, 0.865, 0.82), 0.55, 0.0, night, 0.55), mat("zm_wall", (0.86, 0.845, 0.80), 0.6, 0.0, night, 0.42), mat("zm_carve", (0.74, 0.72, 0.675), 0.6, 0.0, night, 0.50),
         mat("zm_window", (0.05, 0.055, 0.065), 0.25, 0.0, (1.0, 0.72, 0.38), 0.9), mat("zm_lattice", (0.16, 0.12, 0.055), 0.4, 0.5, (1.0, 0.70, 0.34), 0.7), mat("zm_gold", (0.80, 0.52, 0.11), 0.28, 0.75, (1.0, 0.72, 0.30), 0.85),
         mat("zm_shade", (0.36, 0.35, 0.33), 0.6, 0.0, (1.0, 0.80, 0.52), 0.65), mat("zm_inlay", (0.42, 0.07, 0.05), 0.5, 0.0, (1.0, 0.6, 0.4), 0.1)]
    F_MATS[:] = [mat("court_joint", (0.66, 0.65, 0.62), 0.3, 0.0, night, 0.18), mat("court_white", (0.80, 0.79, 0.755), 0.3, 0.0, night, 0.24), mat("court_green", (0.17, 0.25, 0.17), 0.25, 0.0, night, 0.03),
                 mat("court_rose", (0.40, 0.14, 0.14), 0.25, 0.0, night, 0.03), mat("court_ochre", (0.62, 0.40, 0.15), 0.25, 0.0, night, 0.03), mat("court_blue", (0.13, 0.19, 0.36), 0.25, 0.0, night, 0.03)]
    DOMES.clear()
    b, g = bmesh.new(), bmesh.new()
    prayer_hall(b, g)
    east_gate(b, g)
    done("zm_hall", b, M, BEAR, AT)
    done("zm_hallgold", g, M, BEAR, AT)

    b, c, g = bmesh.new(), bmesh.new(), bmesh.new()
    # north and south galleries (pools outside), the east gallery and the two short ones beside the front of the hall
    for y in (75.0, -81.0):
        arcade(b, c, g, (12.5, y), (47.4, y), 13.0)
        arcade(b, c, g, (56.9, y), (181.3, y), 13.0)
    for y0, y1 in ((-76.3, -23.5), (17.8, 70.3)):
        arcade(b, c, g, (185.7, y0), (185.7, y1), 13.0, top=11.43)
    for y0, y1 in ((-76.3, -25.5), (25.5, 70.3)):
        arcade(b, c, g, (52.0, y0), (52.0, y1), 11.0, top=11.37)
    done("zm_arcade", b, M, BEAR, AT)
    done("zm_columns", c, M, BEAR, AT)

    b, g = bmesh.new(), bmesh.new()
    for x in (19.3, 36.3, 70.1, 87.5, 105.2, 121.8, 139.4, 155.9, 169.8):
        roofdome(b, g, x, 75.5)
    for x in (20.4, 36.2, 70.3, 86.1, 103.3, 121.6, 138.0, 154.0, 168.7):
        roofdome(b, g, x, -81.5)
    for y in (60.2, 45.6, 30.7, -30.1, -46.5, -60.4):
        roofdome(b, g, 185.6, y)
    for y in (61.2, 46.7, 31.0, -31.4, -46.0, -61.6):
        roofdome(b, g, 52.0, y, 12.15, 4.6)
    done("zm_roofdomes", b, M, BEAR, AT)
    done("zm_roofgold", g, M, BEAR, AT)

    b, g = bmesh.new(), bmesh.new()
    for x in (52.0, 186.0):
        for y in (75.6, -81.6):
            minaret(b, g, x, y)
    done("zm_minarets", b, M, BEAR, AT)
    done("zm_minaretgold", g, M, BEAR, AT)

    floors(mp)
    pool_rims(mp)

    visitors()
    MEASURES.update({"domes": len(DOMES), "main_dome_diameter": 2 * MAIN_R, "main_dome_top": max(DOMES), "court_area": 120.0 * 142.0})
    return {"height": H}
