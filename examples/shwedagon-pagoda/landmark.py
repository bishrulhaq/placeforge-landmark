"""Shwedagon Pagoda, Yangon, after refs/cc_32, cc_20, cc_43, cc_41, cc_44, cc_23 and cc_06.
The gilded stupa rises 99 m above the marble platform on Singuttara Hill. Every shrine and hall on the platform
stands on its mapped footprint. Local frame: u to the east entrance side, v to the north, turned 16.7 degrees.
Mesh prefixes: sd_ the stupa and its own ring, pl_ platform, pv_ halls and shrines, st_ stairways."""
import bmesh, bpy, json, math, os, random, re, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "place.json")))["landmark"]
C, ROT, ZP = tuple(P["centre"]), math.radians(P["turn"]), float(P["platform_z"])
OUT = [tuple(q) for q in P["platform"]]                       # platform outline, local u, v
STAIRS = P["stairs"]                                          # [name, top x, y, foot x, y, width], world metres
H = 99.0
KEEP_OUT = []
rnd = random.Random(11)
CA, SA = math.cos(ROT), math.sin(ROT)


def W(u, v, z=0.0):
    return V((C[0] + u * CA - v * SA, C[1] + u * SA + v * CA, z))


def local(x, y):
    dx, dy = x - C[0], y - C[1]
    return dx * CA + dy * SA, -dx * SA + dy * CA


def in_poly(u, v, poly):
    c = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > v) != (by > v) and u < (bx - ax) * (v - ay) / (by - ay) + ax:
            c = not c
    return c


def flatten():
    """The open elevation tiles see the hill well but not the flat top: set the ground under the platform just below
    its paving and let it run out into the natural slope over 35 m."""
    if not pf.TERRAIN:
        return
    import numpy as np
    wp = [W(u, v) for u, v in OUT]
    for k in ("fine", "coarse"):
        g = pf.TERRAIN.get(k)
        if not g:
            continue
        X, Y = np.meshgrid(g["x0"] + np.arange(g["nx"]) * g["step"], g["y0"] + np.arange(g["ny"]) * g["step"])
        inside, dist = np.zeros(X.shape, bool), np.full(X.shape, 1e9)
        for a, b in zip(wp, wp[1:] + wp[:1]):
            if a.y != b.y:
                inside ^= ((a.y > Y) != (b.y > Y)) & (X < (b.x - a.x) * (Y - a.y) / (b.y - a.y) + a.x)
            dx, dy = b.x - a.x, b.y - a.y
            t = np.clip(((X - a.x) * dx + (Y - a.y) * dy) / (dx * dx + dy * dy), 0, 1)
            dist = np.minimum(dist, np.hypot(X - a.x - t * dx, Y - a.y - t * dy))
        low = (ZP - 1.2) / pf.TERRAIN["scale"]
        w = np.where(inside, 1.0, np.clip(1.0 - (dist - g["step"]) / 35.0, 0.0, 1.0))
        g["z"] = g["z"] * (1 - w) + low * w
        g["dry"] = g["z"].copy()


flatten()

# ------------------------------------------------------------------------------------------------ materials
GOLD, GOLD2, GOLD3, WHITE, RED, GREEN, DARK, MARBLE, INLAY, WOOD, JEWEL, LAMP, WALL, INLAY2, SHRINE, STREAKD, STREAKL = range(17)


def mats(tag, k=1.0):
    warm = (1.0, 0.50, 0.08)
    k *= 0.55                                                 # night glow: warm, with the shapes still readable
    def m(n, rgb, r, met=0.0, g=None, gk=1.0):
        return mat("%s_%s" % (tag, n), rgb, r, met, g, gk * k)
    return [m("gold", (1.0, 0.44, 0.02), 0.28, 0.60, (1.0, 0.27, 0.008), 0.34), m("goldb", (0.90, 0.31, 0.01), 0.36, 0.56, (1.0, 0.21, 0.005), 0.22),
            m("goldpale", (1.0, 0.56, 0.08), 0.24, 0.62, (1.0, 0.40, 0.03), 0.44), m("white", (0.80, 0.79, 0.74), 0.7, 0.0, (1.0, 0.86, 0.62), 0.28),
            m("red", (0.30, 0.035, 0.022), 0.6, 0.0, (1.0, 0.25, 0.08), 0.18), m("green", (0.035, 0.17, 0.095), 0.55, 0.0, (0.3, 0.9, 0.5), 0.05),
            m("dark", (0.05, 0.03, 0.02), 0.6, 0.0, warm, 0.25), m("marble", (0.70, 0.69, 0.65), 0.35, 0.0, (1.0, 0.72, 0.45), 0.07),
            m("inlay", (0.17, 0.22, 0.19), 0.35, 0.0, (1.0, 0.72, 0.45), 0.02), m("teak", (0.17, 0.055, 0.025), 0.6, 0.0, (1.0, 0.4, 0.1), 0.15),
            m("jewel", (0.9, 0.93, 1.0), 0.05, 0.9, (0.85, 0.92, 1.0), 2.2), m("lamp", (0.9, 0.86, 0.7), 0.3, 0.0, (1.0, 0.8, 0.5), 1.6),
            m("wall", (0.74, 0.70, 0.60), 0.8, 0.0, (1.0, 0.75, 0.45), 0.12), m("inlayred", (0.28, 0.10, 0.07), 0.4, 0.0, (1.0, 0.6, 0.35), 0.02), m("niche", (0.09, 0.33, 0.30), 0.6, 0.0, (0.55, 1.0, 0.92), 0.8),
            m("goldstreakd", (0.74, 0.25, 0.008), 0.34, 0.58, (1.0, 0.18, 0.004), 0.18), m("goldstreakl", (1.0, 0.56, 0.07), 0.22, 0.60, (1.0, 0.38, 0.02), 0.45)]


def quad(bm, pts, m, smooth=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = m, smooth
    return f


def obj(name, bm, M, turn=False):
    return pf.mesh_obj(name, bm, M)


# ------------------------------------------------------------------------------------------------ outlines
def redented(a, s, k=3):
    """A square of half side a with k steps cut into each corner (counter-clockwise)."""
    c = [(a, a - k * s)]
    for i in range(k):
        c += [(a - (i + 1) * s, a - (k - i) * s), (a - (i + 1) * s, a - (k - i - 1) * s)]
    out = []
    for q in range(4):
        for x, y in c:
            for _ in range(q):
                x, y = -y, x
            out.append((x, y))
    return out


def octa(a, n=5):
    """An octagon of apothem a: straight faces to the four directions, sawtooth faces between them."""
    b = a * math.tan(math.radians(22.5)) * 1.12
    d = (a - b) / n
    c = [(a, -b), (a, b)]
    x, y = a, b
    for i in range(n):
        x -= d
        c.append((x, y))
        y += d
        if i < n - 1:
            c.append((x, y))
    out = []
    for q in range(4):
        for px, py in c:
            for _ in range(q):
                px, py = -py, px
            out.append((px, py))
    return out


def tier(bm, outline, z0, z1, m=GOLD, m2=GOLD2, plates=False):
    """One terrace: a foot moulding, a sunk face, a cornice and a top."""
    h = z1 - z0
    rings = [(1.012, 0.0, m), (1.012, 0.16, m2), (0.985, 0.24, m), (0.985, 0.62, m2), (1.0, 0.68, m), (1.0, 0.76, m2), (0.992, 0.80, m), (1.018, 0.90, m), (1.018, 1.0, m)]
    prev = None
    for k, f, mm in rings:
        ring = [W(u * k, v * k, z0 + h * f) for u, v in outline]
        if prev:
            for i in range(len(ring)):
                j = (i + 1) % len(ring)
                a0, a1, b1, b0 = prev[0][i], prev[0][j], ring[j], ring[i]
                n = max(1, int((a1 - a0).length / 1.15)) if plates and (b0.z - a0.z) > 0.5 else 1
                if n == 1:
                    quad(bm, [a0, a1, b1, b0], prev[1])
                    continue
                for q in range(n):                          # one plate after another, each a shade apart
                    u0, u1 = q / n, (q + 1) / n
                    quad(bm, [a0.lerp(a1, u0), a0.lerp(a1, u1), b0.lerp(b1, u1), b0.lerp(b1, u0)], rnd.choice((prev[1], prev[1], STREAKD, STREAKL, m)))
        prev = (ring, mm)
    quad(bm, prev[0], m)


def ring_lathe(bm, prof, n=72, m=GOLD, at=None, smooth=True):
    cx, cy = (C if at is None else at)
    lathe(bm, prof, cx, cy, n, m, smooth)


def petals(bm, z, r0, r1, h, n, up, m=GOLD3, at=C):
    """A ring of lotus petals: each a pointed leaf standing off the surface, tip up or down."""
    base, tip = (z, z + h) if up else (z + h, z)
    rb, rt = (r0, r1) if up else (r1, r0)
    for i in range(n):
        a = 360.0 * i / n
        w = 180.0 / n * 0.92
        o = V((at[0], at[1], 0))
        p0, p1 = o + pol(rb, a - w, base), o + pol(rb, a + w, base)
        mid = base + (tip - base) * 0.6
        rm = rb + (rt - rb) * 0.6 + 0.35
        q0, q1 = o + pol(rm, a - w * 0.8, mid), o + pol(rm, a + w * 0.8, mid)
        t = o + pol(rt + 0.15, a, tip)
        c = o + pol(rm + 0.22, a, mid)
        for f in ((p0, c, q0), (p0, p1, c), (p1, q1, c), (q0, c, t), (c, q1, t)):
            quad(bm, list(f) if up else list(f)[::-1], m)


def ball(bm, x, y, z, r, m, n=8):
    lathe(bm, [(r * 0.1, z - r), (r * 0.72, z - r * 0.7), (r, z), (r * 0.72, z + r * 0.7), (r * 0.1, z + r)], x, y, n, m, True)


# ------------------------------------------------------------------------------------------------ the great stupa
def main_stupa(M):
    b = bmesh.new()
    z = ZP
    tier(b, redented(50.0, 2.6), z - 0.2, z + 3.4, plates=True)
    tier(b, redented(48.4, 2.6), z + 3.4, z + 6.4, plates=True)
    for a, z0, z1 in ((40.5, 6.4, 10.6), (36.6, 10.6, 14.6), (32.8, 14.6, 18.4)):
        tier(b, redented(a, 2.2), z + z0, z + z1, plates=True)
    for a, z0, z1 in ((31.0, 18.4, 21.6), (28.2, 21.6, 24.6), (25.6, 24.6, 27.4)):
        tier(b, octa(a), z + z0, z + z1, plates=True)
    # the five round bands
    prof = []
    for i, (r, z0) in enumerate(((24.4, 27.4), (22.9, 29.4), (21.6, 31.4), (20.4, 33.3), (19.4, 35.2))):
        prof += [(r, z + z0), (r + 0.45, z + z0 + 0.3), (r + 0.3, z + z0 + 0.75), (r - 0.55, z + z0 + 0.95), (r - 0.85, z + z0 + 1.9)]
    ring_lathe(b, prof + [(18.2, z + 37.1)], 96, smooth=False)
    # the bell: flared lip, long side, round shoulder
    ring_lathe(b, [(18.2, z + 37.1), (19.3, z + 37.4), (19.0, z + 38.1), (17.3, z + 38.9), (16.0, z + 40.2), (15.0, z + 41.8), (14.4, z + 43.0)], 96)
    ring_lathe(b, [(14.4, z + 43.0), (14.75, z + 43.2), (14.35, z + 43.5), (13.6, z + 45.2), (13.05, z + 46.6)], 96)
    ring_lathe(b, [(13.05, z + 46.6), (13.35, z + 46.8), (12.95, z + 47.1), (12.4, z + 48.8), (11.9, z + 50.2), (11.2, z + 51.4), (10.2, z + 52.3)], 96)
    for i in range(16):                                        # the hanging ornaments on the shoulder
        a = 22.5 * i
        o = V((C[0], C[1], 0))
        top = [o + pol(12.55, a + d, z + 49.9) for d in (-6.5, -2.5, 2.5, 6.5)]
        mid = o + pol(12.85, a, z + 48.7)
        tip = o + pol(12.95, a, z + 46.9)
        quad(b, [top[0], top[1], mid], GOLD3)
        quad(b, [top[2], top[3], mid], GOLD3)
        quad(b, [top[1], tip, mid], GOLD3)
        quad(b, [tip, top[2], mid], GOLD3)
        q = o + pol(12.75, a, z + 49.7)
        ball(b, q.x, q.y, q.z, 0.42, GOLD3, 6)
        for d in range(1, 5):                                  # the swag to the next one
            u0, u1 = (d - 1) / 4, d / 4
            p0 = o + pol(12.5, a + 22.5 * u0, z + 50.0 - 0.7 * math.sin(math.pi * u0))
            p1 = o + pol(12.5, a + 22.5 * u1, z + 50.0 - 0.7 * math.sin(math.pi * u1))
            pf.beam(b, p0, p1, 0.22, mat=GOLD3)
    # the turban band and the rings above it
    prof, r, zz = [(10.2, z + 52.3)], 10.2, 52.3
    for i in range(7):
        step = 1.15
        prof += [(r + 0.35, z + zz + 0.22), (r + 0.3, z + zz + 0.6), (r - 0.28, z + zz + 0.75), (r - 0.52, z + zz + step)]
        r, zz = r - 0.52, zz + step
    ring_lathe(b, prof + [(5.9, z + 60.6)], 72, smooth=False)
    petals(b, z + 60.4, 6.7, 6.2, 0.8, 40, True)
    ring_lathe(b, [(5.9, z + 60.6), (5.7, z + 61.2), (5.6, z + 63.2)], 48)
    petals(b, z + 61.1, 5.75, 5.58, 2.3, 24, False)            # lotus petals turned down
    ring_lathe(b, [(5.6, z + 63.2), (5.95, z + 63.5), (5.25, z + 63.8), (5.2, z + 65.1), (5.55, z + 65.4), (5.05, z + 65.7), (4.75, z + 66.2)], 48)
    for i in range(26):                                        # the row of round bosses
        q = V((C[0], C[1], 0)) + pol(5.35, 360 * i / 26, z + 64.45)
        ball(b, q.x, q.y, q.z, 0.62, GOLD3, 8)
    petals(b, z + 65.6, 5.1, 5.0, 2.4, 24, True)               # lotus petals turned up
    ring_lathe(b, [(4.75, z + 66.2), (4.6, z + 68.0), (4.95, z + 68.3), (4.35, z + 68.7)], 48)
    petals(b, z + 67.9, 4.9, 4.55, 0.7, 40, True)
    # the banana bud
    ring_lathe(b, [(4.35, z + 68.7), (4.75, z + 70.4), (4.9, z + 72.0), (4.7, z + 73.6), (4.1, z + 75.6), (3.2, z + 77.8), (2.35, z + 80.0), (1.85, z + 81.6), (1.6, z + 82.6),
                   (1.95, z + 82.9), (1.45, z + 83.3), (1.2, z + 84.2)], 56, GOLD3)
    hti(b, z)
    stupa_obj = obj("sd_stupa", b, M)
    # the weather vane: a gilded flag that turns with the wind
    v = bmesh.new()
    zv = z + 96.6
    pf.beam(v, V((C[0], C[1] - 0.7, zv)), V((C[0], C[1] + 0.3, zv)), 0.12, mat=GOLD3)
    for t in ([(0.2, zv - 0.05), (2.5, zv + 0.1), (1.9, zv + 0.45), (2.3, zv + 0.75), (0.2, zv + 0.95)],):
        pts = [V((C[0], C[1] + y, zz)) for y, zz in t]
        quad(v, pts, GOLD3)
        quad(v, [p + V((0.04, 0, 0)) for p in pts][::-1], GOLD3)
    vane = obj("sd_vane", v, M)
    pf.spin(vane, (C[0], C[1], zv), (0, 0, 1), wind=True)
    return stupa_obj


def hti(b, z):
    """The umbrella crown: an open cage of gilt iron, seven diminishing tiers with hanging bells, the mast, the bud."""
    o = V((C[0], C[1], 0))
    ring_lathe(b, [(1.2, z + 84.2), (0.95, z + 86.0), (0.8, z + 88.4)], 12, GOLD2)
    for i in range(16):
        a = 22.5 * i
        pf.beam(b, o + pol(1.25, a, z + 83.6), o + pol(3.0, a, z + 86.6), 0.13, mat=GOLD2)
        pf.beam(b, o + pol(3.0, a, z + 86.6), o + pol(3.15, a, z + 88.2), 0.13, mat=GOLD2)
        pf.beam(b, o + pol(3.0, a, z + 86.6), o + pol(1.3, a + 22.5, z + 88.0), 0.09, mat=GOLD2)
    ring_lathe(b, [(3.0, z + 86.5), (3.15, z + 86.65), (2.95, z + 86.8)], 24, GOLD)
    zz = 88.1
    for i, (r, h) in enumerate(((3.35, 1.25), (2.75, 1.1), (2.2, 1.0), (1.75, 0.9), (1.35, 0.8), (1.0, 0.75), (0.72, 0.7))):
        ring_lathe(b, [(r * 0.9, z + zz - 0.12), (r, z + zz), (r, z + zz + 0.16), (r * 0.72, z + zz + h * 0.55), (r * 0.55, z + zz + h)], 24, GOLD3 if i % 2 else GOLD, smooth=False)
        n = max(8, int(r * 8))
        for k in range(n):
            a = 360 * k / n
            p = o + pol(r * 1.02, a, z + zz)
            pf.beam(b, p, p + V((0, 0, -0.42)), 0.09, mat=GOLD3)          # the little bells
            quad(b, [o + pol(r, a - 5, z + zz + 0.15), o + pol(r, a + 5, z + zz + 0.15), o + pol(r * 1.1, a, z + zz + 0.75)], GOLD3)
        zz += h
    ring_lathe(b, [(0.42, z + zz), (0.62, z + zz + 0.3), (0.2, z + zz + 0.7), (0.34, z + zz + 0.95), (0.09, z + zz + 1.25), (0.07, z + 97.9)], 10, GOLD3)
    ring_lathe(b, [(0.06, z + 97.9), (0.36, z + 98.3), (0.3, z + 98.6), (0.02, z + H)], 8, JEWEL, smooth=False)      # the diamond bud
    for i in range(4):                                                                   # the stays
        pf.beam(b, o + pol(3.35, 90 * i + 45, z + 88.2), V((C[0], C[1], z + 97.0)), 0.06, mat=GOLD2)


# ------------------------------------------------------------------------------------------------ small things
# Small stupas and hall spires repeat hundreds of times, so each is modelled once and the page draws it instanced
# (pf.ride with no speed).
MODELS, SPIRE_M = {}, None
HEIGHTS = (1.5, 3.6, 4.6, 5.3, 6.0, 7.5, 9.4, 12.0, 14.0, 17.0, 19.0)


def place(key, make, x, y, z, yaw):
    global SPIRE_M
    if SPIRE_M is None:
        SPIRE_M = mats("sp", 0.55)
    if key not in MODELS:
        bm = bmesh.new()
        make(bm)
        o = pf.mesh_obj("sp_%s" % "_".join(str(k).replace(".", "p") for k in key), bm, SPIRE_M)
        MODELS[key] = (o.data, o.users_collection[0], o.name)
    else:
        me, coll, name = MODELS[key]
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
    pf.ride(o, [(x, y, z), (x + 0.01, y, z), (x, y, z)], "loop", speed=0.0, yaw=yaw)


def petal_band(bm, z0, z1, r0, r1, n, up, m):
    for i in range(n):
        a = 360.0 * i / n
        base, tip = (z0, z1) if up else (z1, z0)
        rb, rt = (r0, r1) if up else (r1, r0)
        q = [pol(rb, a - 160 / n, base), pol(rb, a + 160 / n, base), pol(rt, a, tip)]
        quad(bm, q if up else q[::-1], m)


def stupa_mesh(bm, h, m):
    """A small stupa h high: stepped eight-sided foot, ring mouldings, a slim bell, a lotus band, rings, bud and the
    thin spike of its umbrella."""
    w, fine = h * 0.165, h >= 7.0
    n = 12 if h >= 12 else 10 if fine else 7
    def L(prof, sides, mm, smooth=False):
        lathe(bm, [(r * w, k * h) for r, k in prof], 0, 0, sides, mm, smooth)
    L([(1.32, -0.02), (1.32, 0.055), (1.12, 0.06), (1.12, 0.115), (0.94, 0.12), (0.94, 0.17), (0.80, 0.175)], 8, m)
    if fine:
        L([(0.80, 0.175), (0.88, 0.19), (0.74, 0.205), (0.82, 0.22), (0.69, 0.235), (0.76, 0.25), (0.63, 0.265)], n, GOLD3)
        L([(0.63, 0.265), (0.72, 0.275), (0.58, 0.29), (0.49, 0.34), (0.43, 0.39), (0.35, 0.42)], n, m, True)          # the bell
        L([(0.35, 0.42), (0.44, 0.432), (0.33, 0.445), (0.39, 0.458), (0.27, 0.47), (0.33, 0.482), (0.25, 0.50)], n, GOLD2)
        petal_band(bm, 0.497 * h, 0.545 * h, 0.27 * w, 0.40 * w, 10, False, GOLD3)                                      # lotus
        L([(0.25, 0.497), (0.23, 0.555)], n, GOLD3)
        petal_band(bm, 0.548 * h, 0.60 * h, 0.27 * w, 0.40 * w, 10, True, GOLD3)
        L([(0.23, 0.555), (0.27, 0.58), (0.20, 0.61), (0.27, 0.66), (0.22, 0.71), (0.07, 0.775)], n, m, True)          # the bud
        for r, k in ((0.34, 0.785), (0.26, 0.825), (0.18, 0.862)):                                                      # the umbrella
            L([(r, k), (r * 0.25, k + 0.028)], n, GOLD3)
        L([(0.05, 0.77), (0.04, 0.90), (0.11, 0.915), (0.03, 0.93), (0.01, 1.0)], 5, GOLD3)
    else:
        L([(0.80, 0.175), (0.88, 0.20), (0.68, 0.22), (0.74, 0.245), (0.56, 0.27), (0.45, 0.37), (0.33, 0.42), (0.42, 0.44), (0.25, 0.47)], n, m)
        petal_band(bm, 0.47 * h, 0.55 * h, 0.25 * w, 0.42 * w, 7, True, GOLD3)
        L([(0.25, 0.47), (0.18, 0.58), (0.27, 0.66), (0.07, 0.775), (0.30, 0.79), (0.06, 0.83), (0.20, 0.845), (0.04, 0.89), (0.09, 0.91), (0.01, 1.0)], n, m)


def small_stupa(bm, x, y, z, h, m=GOLD, n=10):
    hh = min(HEIGHTS, key=lambda q: abs(q - h))
    place(("stupa", hh, m), lambda b: stupa_mesh(b, hh, m), x, y, z, ROT)


# pyatthat spires: (tiers, width of the lowest roof, height of the lowest tier)
SPIRE_SIZES = {"s": (5, 3.7, 1.95), "m": (6, 5.4, 2.6), "l": (7, 7.2, 3.1)}
SPIRE_LOOKS = {"gold": (GOLD2, GOLD, GOLD), "teak": (WOOD, RED, GOLD2), "green": (GREEN, GOLD, GOLD)}   # roof, edge, storey


def spire_mesh(bm, size, look):
    """A Burmese pyatthat: a tall slim tower of shrinking tiers, each a short open storey under a roof whose corners
    turn up, flame points along the eaves, then the long gilded spike with its small umbrella."""
    n, w, th = SPIRE_SIZES[size]
    roofm, edge, body = SPIRE_LOOKS[look]

    def ring(a, z, lift=0.0):
        h = a / 2
        return [V((x * h, y * h, z + (lift if x and y else 0.0))) for x, y in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0))]

    def flame(p, side, up, out, m=GOLD3):
        tip = p + out + V((0, 0, up))
        quad(bm, [p - side, p + side, tip], m)
        quad(bm, [p + side, p - side, tip], m)
    z = 0.0
    for i in range(n):
        core = w * 0.52
        loft(bm, [[V((x * core / 2, y * core / 2, q)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q in (z - 0.15, z + th * 0.5)], body, cap=False)
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):                                                    # corner posts
            p = V((x * w * 0.33, y * w * 0.33, z))
            quad(bm, [p + V((-0.09, 0, 0)), p + V((0.09, 0, 0)), p + V((0.09, 0, th * 0.5)), p + V((-0.09, 0, th * 0.5))], GOLD3)
        ze = z + th * 0.47
        low, eave = ring(w, ze - th * 0.11, w * 0.05), ring(w, ze, w * 0.07)
        loft(bm, [low, eave], edge, cap=False)                                                              # the gilded fascia
        loft(bm, [eave, ring(core * 1.16, ze + th * 0.30)], roofm, cap=False)
        loft(bm, [ring(core * 1.16, ze + th * 0.30), ring(core * 0.9, z + th)], body, cap=False)
        for k, p in enumerate(eave):
            corner = k % 2 == 0
            d = V((p.x, p.y, 0)).normalized()
            side = V((-d.y, d.x, 0))
            if corner:
                flame(p - d * 0.1, side * w * 0.07, th * 0.62, d * w * 0.09)
            else:
                flame(p, side * w * 0.17, th * 0.55, d * 0.03)                                               # the little gable
        for k in range(8):
            a, b = eave[k], eave[(k + 1) % 8]
            p = a.lerp(b, 0.5)
            flame(p, (b - a).normalized() * w * 0.045, th * 0.24, V((0, 0, 0)))
        z += th
        w, th = w * 0.815, th * 0.90
    s = w * 0.62
    spike = SPIRE_SIZES[size][1] * 1.35                                                                     # the long spike
    lathe(bm, [(s, z - 0.15), (s * 0.5, z + spike * 0.09), (s * 0.68, z + spike * 0.12), (s * 0.3, z + spike * 0.22), (s * 0.46, z + spike * 0.25), (s * 0.18, z + spike * 0.38),
               (s * 0.3, z + spike * 0.41), (s * 0.1, z + spike * 0.62)], 0, 0, 8, GOLD, False)
    for r, k in ((0.52, 0.63), (0.40, 0.70), (0.28, 0.76)):
        lathe(bm, [(s * r, z + spike * k), (s * 0.08, z + spike * (k + 0.05))], 0, 0, 8, GOLD3, False)
    lathe(bm, [(s * 0.09, z + spike * 0.62), (s * 0.06, z + spike * 0.90), (s * 0.18, z + spike * 0.93), (s * 0.05, z + spike * 0.96), (0.02, z + spike)], 0, 0, 5, GOLD3, False)


def spire(x, y, z, size, look, yaw):
    place(("spire", size, look), lambda b: spire_mesh(b, size, look), x, y, z, yaw)


def buddha(bm, p, s, m=GOLD2):
    """A small seated image, plain: folded legs, body and head."""
    lathe(bm, [(0.62 * s, p.z), (0.55 * s, p.z + 0.28 * s), (0.22 * s, p.z + 0.34 * s), (0.28 * s, p.z + 0.75 * s), (0.34 * s, p.z + 0.95 * s), (0.10 * s, p.z + 1.05 * s),
               (0.17 * s, p.z + 1.2 * s), (0.16 * s, p.z + 1.4 * s), (0.02, p.z + 1.62 * s)], p.x, p.y, 8, m)


def frame_at(o, out):
    """Axes of a front face: o its foot, out the outward unit vector. p(a along, z up, d out)."""
    out = V((out[0], out[1], 0)).normalized()
    t = V((-out.y, out.x, 0))
    return lambda a, z, d=0.0: V(o) + t * a + out * d + V((0, 0, z))


def arch_front(bm, p, a, w, h, d, m=GOLD, back=DARK, flame=True):
    """An arched doorway with a pointed gilded pediment over it."""
    r, s = w / 2, h - w * 0.62
    inner = [(-r, 0.0), (-r, s)] + [(r * math.cos(math.pi * (1 - i / 6)), s + w * 0.62 * math.sin(math.pi * i / 6) ** 0.8) for i in range(1, 6)] + [(r, s), (r, 0.0)]
    quad(bm, [p(a + x, z, d + 0.02) for x, z in inner][::-1], back)
    ow = w * 0.72
    for s_ in (-1, 1):
        loft(bm, [[p(a + s_ * ow - 0.12, z, d - 0.1), p(a + s_ * ow + 0.12, z, d - 0.1), p(a + s_ * ow + 0.12, z, d + 0.2), p(a + s_ * ow - 0.12, z, d + 0.2)] for z in (0.0, s + 0.1)], m)
    top = h + w * 0.55
    left = [(-ow - 0.2, s), (-r * 0.75, h + 0.05), (-r * 0.3, h + w * 0.12), (0.0, top)]
    for (x0, z0), (x1, z1) in zip(left, left[1:]):
        for sg in (1, -1):
            q = [p(a + sg * x0, z0, d + 0.18), p(a + sg * x1, z1, d + 0.18), p(a + sg * x1 * 0.86, z1 - w * 0.22, d + 0.18), p(a + sg * x0 * 0.86, z0 - w * 0.06, d + 0.18)]
            quad(bm, q if sg > 0 else q[::-1], m)
            quad(bm, q[::-1] if sg > 0 else q, m)
            if flame:
                f = [p(a + sg * x0, z0, d + 0.17), p(a + sg * (x0 * 1.08 - 0.05), z0 + w * 0.34, d + 0.17), p(a + sg * x1, z1, d + 0.17)]
                quad(bm, f, GOLD3)
                quad(bm, f[::-1], GOLD3)


def niche(bm, x, y, z, out, s=1.0, body=GOLD):
    """One of the small shrines that line the foot of the stupa: a square cell, an arched front, an image, a spire."""
    o = V((x, y, z))
    p = frame_at(o, out)
    w, d, h = 3.1 * s, 2.4 * s, 3.4 * s
    loft(bm, [[p(a, zz, q) for a, q in ((-w / 2, -d), (w / 2, -d), (w / 2, 0), (-w / 2, 0))][::-1] for zz in (-0.15, h)], body)
    arch_front(bm, p, 0.0, 1.7 * s, 2.7 * s, 0.02, body, SHRINE)
    for e in (-1, 1):                                          # the carved frame: pilasters, capitals, flame crest
        x = e * 1.42 * s
        loft(bm, [[p(x + a * s, zz * s, q * s) for a, q in ((-0.17, 0.0), (0.17, 0.0), (0.17, 0.34), (-0.17, 0.34))] for zz in (0.0, 2.35)], GOLD2)
        for z0, half in ((0.0, 0.25), (2.3, 0.27)):
            loft(bm, [[p(x + a * s, zz * s, q * s) for a, q in ((-half, 0.0), (half, 0.0), (half, 0.42), (-half, 0.42))] for zz in (z0, z0 + 0.18)], GOLD3)
        for a0, z0, hh, ww in ((1.42, 2.48, 1.05, 0.22), (1.05, 2.85, 0.75, 0.2), (0.68, 3.25, 0.7, 0.18), (0.32, 3.65, 0.6, 0.16), (1.68, 2.0, 0.5, 0.12)):
            f = [p(e * (a0 - ww) * s, z0 * s, 0.36 * s), p(e * (a0 + ww) * s, z0 * s, 0.36 * s), p(e * (a0 + 0.12) * s, (z0 + hh) * s, 0.36 * s)]
            quad(bm, f, GOLD3)
            quad(bm, f[::-1], GOLD3)
    f = [p(-0.22 * s, 3.9 * s, 0.37 * s), p(0.22 * s, 3.9 * s, 0.37 * s), p(0.0, 5.0 * s, 0.37 * s)]
    quad(bm, f, GOLD3)
    quad(bm, f[::-1], GOLD3)
    buddha(bm, p(0, 0.35 * s, 0.38), 0.9 * s, GOLD3)
    loft(bm, [[p(a * k, zz, -d / 2 + q * k) for a, q in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))][::-1] for k, zz in ((1.18, h), (1.18, h + 0.2 * s), (0.62, h + 0.75 * s))], GOLD2)
    c = p(0, 0, -d / 2)
    small_stupa(bm, c.x, c.y, z + h + 0.65 * s, 3.6 * s, body if body != WHITE else GOLD, 8)


def chinthe(bm, x, y, z, out, h):
    """A guardian lion h high, sitting, facing outward: pale body, gilt collar and crown."""
    p = frame_at((x, y, z), out)
    k = h / 5.5

    def ell(a, d, z0, ra, rd, rz, m=WHITE, lean=0.0, n=10):
        """A rounded mass: half sizes ra across, rd front to back, rz high; lean moves its top back."""
        rows = []
        for i in range(7):
            u = -math.pi / 2 + math.pi * i / 6
            c, q = max(0.08, math.cos(u)), math.sin(u)
            rows.append([p((a + ra * c * math.cos(math.tau * j / n)) * k, (z0 + rz * q) * k, (d + rd * c * math.sin(math.tau * j / n) - lean * q) * k) for j in range(n)])
        loft(bm, rows, m, smooth=True)
    for z0, z1, w, m in ((-0.4, 0.25, 1.75, WALL), (0.25, 0.55, 1.6, RED)):
        loft(bm, [[p(a * w * k, zz * k, d * k) for a, d in ((-1, -1.5), (-1, 1.15), (1, 1.15), (1, -1.5))] for zz in (z0, z1)], m)
    ell(0, -1.0, 1.35, 1.25, 1.3, 1.0)                                  # haunches
    ell(0, -0.15, 2.3, 0.9, 0.85, 1.55, lean=0.35)                      # chest, rising
    for s in (-1, 1):
        prism(bm, p(s * 0.62 * k, 0.55 * k, 0.75 * k), p(s * 0.55 * k, 2.6 * k, 0.35 * k), 0.24 * k, 0.34 * k, n=8, mat=WHITE)
        ell(s * 0.62, 0.95, 0.75, 0.33, 0.45, 0.25)                     # paws
        ell(s * 0.95, -0.55, 0.85, 0.4, 0.95, 0.35)                     # hind feet
        ell(s * 0.52, 0.0, 4.75, 0.17, 0.14, 0.32, GOLD3, n=6)          # ears
        ell(s * 0.3, 0.82, 4.4, 0.13, 0.1, 0.11, DARK, n=6)             # eyes
    ell(0, -0.05, 3.35, 0.98, 0.85, 0.34, GOLD)                         # collar
    ell(0, 0.18, 4.15, 0.72, 0.72, 0.68)                                # head
    ell(0, 0.78, 3.98, 0.42, 0.42, 0.24)                                # muzzle
    ell(0, 0.72, 3.65, 0.36, 0.36, 0.14, RED)                           # the open mouth
    ell(0, 0.65, 3.47, 0.34, 0.34, 0.12)
    ell(0, 0.1, 4.8, 0.62, 0.6, 0.2, GOLD)                              # crown
    for i, (r, zz) in enumerate(((0.4, 5.02), (0.25, 5.25))):
        ell(0, 0.05, zz, r, r, 0.14, GOLD3)
    finial(bm, p(0, 0, 0.05 * k).x, p(0, 0, 0.05 * k).y, z + 5.35 * k, 0.25 * k)


def finial(bm, x, y, z, s):
    lathe(bm, [(0.14 * s, z - 0.25 * s), (0.55 * s, z + 0.15 * s), (0.2 * s, z + 0.6 * s), (0.34 * s, z + 0.9 * s), (0.1 * s, z + 1.4 * s), (0.22 * s, z + 1.7 * s), (0.05, z + 2.9 * s)], x, y, 6, GOLD3, False)


def flames(bm, ring, h):
    """The carved flame boards that stand at every corner and along every eave of a Burmese roof."""
    for i in range(len(ring)):
        a, b = ring[i], ring[(i + 1) % len(ring)]
        L = (b - a).length
        t = (b - a) / max(L, 1e-6)
        out = V((t.y, -t.x, 0))
        n = max(1, int(L / 1.6))
        for j in range(n + 1):
            p = a + t * (L * j / n)
            big = 1.9 if j in (0, n) else 1.0 if n % 2 or j != n // 2 else 2.2
            tip = p + out * 0.18 * big + V((0, 0, h * big))
            s = t * min(0.45, L / (2 * n + 1)) * (1.2 if big > 1 else 1)
            quad(bm, [p - s, p + s, tip], GOLD3)
            quad(bm, [p + s, p - s, tip], GOLD3)


def pyatthat(bm, o, ang, lx, ly, z0, n, roofm, step=1.5, shrink=0.74, spire=True):
    """The tiered roof: n roofs one over another, each on a short gilded storey, then the spire and its umbrella."""
    ca, sa = math.cos(ang), math.sin(ang)

    def ring(a, b, z):
        return [V((o[0] + x * ca - y * sa, o[1] + x * sa + y * ca, z)) for x, y in ((-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2))]
    z = z0
    for i in range(n):
        eave = ring(lx, ly, z)
        top = ring(lx * shrink, ly * shrink, z + step * 0.55)
        loft(bm, [ring(lx, ly, z - 0.42), eave], GOLD, cap=False)
        loft(bm, [eave, top], roofm, cap=True)
        for a, b in zip(eave, top):
            pf.beam(bm, a, b, 0.16, mat=GOLD)
        flames(bm, eave, min(0.85, 0.28 + lx * 0.035))
        z += step * 0.55
        if i < n - 1:
            loft(bm, [ring(lx * shrink * 0.9, ly * shrink * 0.9, z - 0.05), ring(lx * shrink * 0.9, ly * shrink * 0.9, z + step * 0.45)], GOLD2 if i % 2 else GOLD, cap=False)
            z += step * 0.45
        lx, ly, step = lx * shrink, ly * shrink, step * 0.9
    if spire:
        s = max(0.5, min(lx, ly) * 0.55)
        lathe(bm, [(s, z - 0.1), (s * 0.55, z + s * 0.9), (s * 0.7, z + s * 1.1), (s * 0.3, z + s * 2.2), (s * 0.4, z + s * 2.45), (s * 0.12, z + s * 3.6)], o[0], o[1], 8, GOLD3, False)
        finial(bm, o[0], o[1], z + s * 3.5, s * 0.9)
    return z


def hall(bm, o, ang, lx, ly, z, roofm, post, detail=1.0, tall=None):
    """A devotional hall on its mapped footprint: floor, columns, an inner cell with arched fronts, roofs in tiers."""
    ca, sa = math.cos(ang), math.sin(ang)

    def at(x, y, zz):
        return V((o[0] + x * ca - y * sa, o[1] + x * sa + y * ca, zz))

    def block(a, b, z0, z1, m):
        loft(bm, [[at(x, y, zz) for x, y in ((-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2))] for zz in (z0, z1)], m)
    h = tall or max(2.7, min(4.6, 2.0 + min(lx, ly) * 0.15))
    block(lx * 1.02, ly * 1.02, z - 0.2, z + 0.45, WALL)
    block(lx * 0.66, ly * 0.66, z + 0.45, z + h, GOLD2 if rnd.random() < 0.6 else WALL)
    for side, (half, off, ax) in enumerate(((lx / 2, ly / 2, 0), (ly / 2, lx / 2, 1), (lx / 2, ly / 2, 2), (ly / 2, lx / 2, 3))):
        a = ang + side * math.pi / 2 - math.pi / 2
        out = (math.cos(a), math.sin(a))
        p = frame_at(at(0, 0, z + 0.45), out)
        n = max(1, int(2 * half / 3.2))
        gap = 2 * half / n
        for j in range(n + 1):
            q = p(-half + gap * j, 0, off - 0.25)
            prism(bm, q, q + V((0, 0, h - 0.4)), 0.19, n=6, mat=post)
        for j in range(n):                                  # a gilded fretwork arch between each pair of columns
            c = -half + gap * (j + 0.5)
            w2 = gap / 2 - 0.15
            pts = [(c - w2, h - 1.5), (c - w2 * 0.65, h - 1.0), (c - w2 * 0.3, h - 0.9), (c, h - 0.65), (c + w2 * 0.3, h - 0.9), (c + w2 * 0.65, h - 1.0), (c + w2, h - 1.5)]
            for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
                q = [p(x0, z0 - 0.45, off - 0.2), p(x1, z1 - 0.45, off - 0.2), p(x1, h - 0.4, off - 0.2), p(x0, h - 0.4, off - 0.2)]
                quad(bm, q, GOLD)
        if 2 * half * 0.66 > 2.5:
            m = max(1, int(2 * half * 0.66 / 3.4))
            for j in range(m):
                arch_front(bm, frame_at(at(0, 0, z + 0.45), out), -half * 0.66 + 1.32 * half / m * (j + 0.5), min(2.0, 1.32 * half / m * 0.6), min(3.0, h - 0.8), off * 0.66, GOLD, DARK, False)
    block(lx * 1.0, ly * 1.0, z + h, z + h + 0.4, GOLD)
    zr = z + h + 0.65
    long, short = max(lx, ly), min(lx, ly)
    turn = ang if lx >= ly else ang + math.pi / 2
    step = min(1.5, 0.6 + short * 0.055)
    top = pyatthat(bm, o, turn, long * 1.14, short * 1.16, zr, 2, roofm, step=step, shrink=0.74, spire=False)
    gables(bm, o, turn, long * 1.14, short * 1.16, zr, min(3.4, 0.9 + short * 0.17))
    k = rnd.random()
    size = "s" if short < 7.5 else "m" if short < 12.5 else "l"
    look = "gold" if roofm == GOLD2 else "teak" if roofm in (WOOD, RED) else "green"
    if k < 0.3:                                             # many gilded towers stand over roofs of another colour
        look = "gold"
    two = long > short * 1.6 and long > 11
    towers = [-long * 0.25, long * 0.25] if two else [0.0] if k < 0.93 or short > 9 else []
    if two and short >= 7.5:
        size = "m"
    for d in towers:
        spire(o[0] + d * math.cos(turn), o[1] + d * math.sin(turn), top - 0.35, size, look, turn)
    if not towers:                                          # a plain ridge with a finial at each end
        ridge = top + 0.3
        pf.beam(bm, V((o[0] - math.cos(turn) * long * 0.3, o[1] - math.sin(turn) * long * 0.3, ridge)), V((o[0] + math.cos(turn) * long * 0.3, o[1] + math.sin(turn) * long * 0.3, ridge)), 0.4, mat=GOLD)
        for e in (-0.3, 0.3):
            finial(bm, o[0] + math.cos(turn) * long * e, o[1] + math.sin(turn) * long * e, ridge, 0.8)


def gables(bm, o, ang, lx, ly, z, h):
    """The carved gilded gable that stands over the middle of each face of a hall."""
    for side in range(4):
        a = ang + side * math.pi / 2
        half = (lx if side % 2 == 0 else ly) / 2
        width = min(5.5, (ly if side % 2 == 0 else lx) * 0.36)
        p = frame_at((o[0] + math.cos(a) * half, o[1] + math.sin(a) * half, z - 0.2), (math.cos(a), math.sin(a)))
        pts = [(-width / 2, 0), (-width * 0.22, h * 0.35), (-width * 0.12, h * 0.75), (0, h * 1.25), (width * 0.12, h * 0.75), (width * 0.22, h * 0.35), (width / 2, 0)]
        face = [p(x, zz, 0.06) for x, zz in pts]
        quad(bm, face, GOLD3)
        quad(bm, face[::-1], GOLD3)


def obox(pts):
    """The smallest rectangle round a footprint: centre, angle, length, width."""
    best = None
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        if math.hypot(bx - ax, by - ay) < 0.5:
            continue
        a = math.atan2(by - ay, bx - ax) % (math.pi / 2)
        c, s = math.cos(a), math.sin(a)
        xs, ys = [x * c + y * s for x, y in pts], [-x * s + y * c for x, y in pts]
        ar = (max(xs) - min(xs)) * (max(ys) - min(ys))
        if best is None or ar < best[0]:
            mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
            best = (ar, (mx * c - my * s, mx * s + my * c), a, max(xs) - min(xs), max(ys) - min(ys))
    return best[1:]


# ------------------------------------------------------------------------------------------------ the ring at the foot
def foot_ring(M):
    """On the plinth 60 small stupas, four medium ones at the corners (64) and four larger to the four directions; shrine cells
    all round the foot; a low red and gold wall in front."""
    b = bmesh.new()
    sides = (((0, -1), (1, 0)), ((1, 0), (0, 1)), ((0, 1), (-1, 0)), ((-1, 0), (0, -1)))
    for (nx, ny), (tx, ty) in sides:
        outw = (nx * CA - ny * SA, nx * SA + ny * CA)
        spots = [k * (6.0 + 4.9 * j) for k in (-1, 1) for j in range(7)] + [0.0]     # 15 a side: 60 small stupas
        for i, a in enumerate(spots):
            d = 47.4 if a == 0.0 else 45.0
            p = W(nx * d + tx * a, ny * d + ty * a)
            small_stupa(b, p.x, p.y, ZP + 6.3, 9.2 + (0.5 if i % 2 else 0.0), GOLD if i % 4 else GOLD2)
        p = W(nx * 44.0, ny * 44.0)                                   # the larger stupa of this direction
        small_stupa(b, p.x, p.y, ZP + 6.3, 19.0, GOLD, 16)
        p = W((nx + tx) * 44.0, (ny + ty) * 44.0)                     # corner stupa
        small_stupa(b, p.x, p.y, ZP + 6.3, 14.0, GOLD, 12)
        for i in range(16):                                           # shrine cells at platform level
            a = -46.5 + i * 6.2
            if abs(a) < 12:
                continue
            p = W(nx * 52.3 + tx * a, ny * 52.3 + ty * a)
            if i % 5 == 2:
                niche(b, p.x, p.y, ZP, outw, 1.25, WHITE if i == 2 else GOLD)
            else:
                niche(b, p.x, p.y, ZP, outw, 1.0, GOLD)
        for i in range(34):                                           # spire posts between the cells
            a = -49.6 + i * 3.0
            if abs(a) < 12:
                continue
            p = W(nx * 50.7 + tx * a, ny * 50.7 + ty * a)
            small_stupa(b, p.x, p.y, ZP + 3.3, 4.6 + (i % 3) * 0.7, GOLD, 6)
        for a0, a1 in ((-55.5, -12.5), (12.5, 55.5)):                  # the low wall
            for z0, z1, d0, m in ((0.0, 0.25, 55.6, WALL), (0.25, 0.95, 55.5, RED), (0.95, 1.15, 55.65, GOLD)):
                loft(b, [[W(nx * d + tx * a, ny * d + ty * a, ZP + z) for a, d in ((a0, d0 - 0.4), (a0, d0), (a1, d0), (a1, d0 - 0.4))] for z in (z0, z1)], m)
            a = a0 + 1.6
            while a < a1:
                p = W(nx * 55.65 + tx * a, ny * 55.65 + ty * a, ZP + 0.35)
                f = frame_at(p, outw)
                quad(b, [f(-0.35, 0.22), f(0, 0), f(0.35, 0.22), f(0, 0.44)], GOLD3)
                a += 1.6
        for s in (-1, 1):                                             # a white shrine stupa at each corner
            p = W(nx * 52.5 + tx * s * 52.5, ny * 52.5 + ty * s * 52.5)
            small_stupa(b, p.x, p.y, ZP, 7.5, WHITE, 10)
    obj("sd_ring", b, M)


# ------------------------------------------------------------------------------------------------ platform
def edge_points(step=3.0):
    for a, b in zip(OUT, OUT[1:] + OUT[:1]):
        pa, pb = W(*a), W(*b)
        n = max(1, int((pb - pa).length / step))
        for i in range(n):
            yield pa + (pb - pa) * (i / n), pa + (pb - pa) * ((i + 1) / n)


def seg_dist(p, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    t = max(0.0, min(1.0, ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
    return math.hypot(p[0] - ax - t * (bx - ax), p[1] - ay - t * (by - ay))


def platform(M):
    b = bmesh.new()
    top = [W(u, v, ZP) for u, v in OUT]
    quad(b, top, MARBLE)
    stripes = lambda u, v: in_poly(u, v, OUT) and (abs(u) > 56 or abs(v) > 56)

    def band(u0, v0, u1, v1, w, m, z=0.04):
        L = math.hypot(u1 - u0, v1 - v0)
        n = max(1, int(L / 4))
        nx, ny = -(v1 - v0) / L * w / 2, (u1 - u0) / L * w / 2
        for i in range(n):
            a, c = i / n, (i + 1) / n
            p, q = (u0 + (u1 - u0) * a, v0 + (v1 - v0) * a), (u0 + (u1 - u0) * c, v0 + (v1 - v0) * c)
            if stripes(p[0] + nx, p[1] + ny) and stripes(q[0] - nx, q[1] - ny) and stripes(*p) and stripes(*q):
                quad(b, [W(p[0] - nx, p[1] - ny, ZP + z), W(q[0] - nx, q[1] - ny, ZP + z), W(q[0] + nx, q[1] + ny, ZP + z), W(p[0] + nx, p[1] + ny, ZP + z)], m)
    for k in range(-9, 13):                                  # the inlaid bands of the paving
        band(k * 13.0, -125, k * 13.0, 170, 0.75, INLAY, 0.035)
        band(-115, k * 13.0, 115, k * 13.0, 0.75, INLAY, 0.045)
    for d, w, m in ((59.0, 1.6, INLAY), (61.5, 0.5, INLAY2), (68.0, 2.2, INLAY)):       # the walk round the stupa
        for x0, y0, x1, y1 in ((-d, -d, d, -d), (d, -d, d, d), (d, d, -d, d), (-d, d, -d, -d)):
            L, n = 2 * d, int(d / 2)
            nx, ny = -(y1 - y0) / L * w / 2, (x1 - x0) / L * w / 2
            for i in range(n):
                p = (x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)
                q = (x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (i + 1) / n)
                quad(b, [W(p[0] - nx, p[1] - ny, ZP + 0.06), W(q[0] - nx, q[1] - ny, ZP + 0.06), W(q[0] + nx, q[1] + ny, ZP + 0.06), W(p[0] + nx, p[1] + ny, ZP + 0.06)], m)
    obj("pl_floor", b, M)
    # the walls that hold the platform up, and the parapet on them
    w = bmesh.new()
    for a, c in edge_points(3.0):
        mid = (a + c) / 2
        za, zc = pf.gz(a.x, a.y) - 1.5, pf.gz(c.x, c.y) - 1.5
        quad(w, [V((a.x, a.y, min(za, ZP - 3))), V((c.x, c.y, min(zc, ZP - 3))), V((c.x, c.y, ZP)), V((a.x, a.y, ZP))], WALL)
        if any(seg_dist(mid, (s[1], s[2]), (s[3], s[4])) < s[5] / 2 + 1 for s in STAIRS):
            continue
        t = (c - a).normalized()
        o = V((t.y, -t.x, 0))
        for z0, z1, d, m in ((-0.5, 0.15, 0.35, WALL), (0.15, 0.85, 0.15, WHITE), (0.85, 1.05, 0.3, RED)):
            loft(w, [[a + o * d + V((0, 0, z)), c + o * d + V((0, 0, z)), c - o * d + V((0, 0, z)), a - o * d + V((0, 0, z))] for z in (z0, z1)], m)
        small_stupa(w, a.x, a.y, ZP + 1.0, 1.5, WHITE, 6)
    obj("pl_walls", w, M)


# ------------------------------------------------------------------------------------------------ halls and shrines
def mapped(M):
    """Everything the map has on the platform, each on its own footprint."""
    d = json.load(open(os.path.join(HERE, "map", "osm.json")))
    b = {}
    naung = (32.0, 133.0)
    done_ = []
    for e in sorted(d["buildings"], key=lambda e: -len(e["p"])):
        pts = [tuple(q) for q in e["p"]]
        cx, cy = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
        u, v = local(cx, cy)
        if not in_poly(u, v, OUT) or math.hypot(cx - C[0], cy - C[1]) < 56.5 and (e.get("part") or max(abs(u), abs(v)) < 47):
            continue
        if math.hypot(cx - naung[0], cy - naung[1]) < 20:
            continue
        o, ang, lx, ly = obox(pts)
        if any(math.hypot(o[0] - q[0], o[1] - q[1]) < 1.5 for q in done_):
            continue
        done_.append(o)
        r = random.Random(int(cx * 13.1 + cy * 7.7) & 0xffffff)
        near = max(abs(u), abs(v))
        if near < 58:                                          # the four great halls at the foot, one to each direction
            lx, ly = min(lx, 14.0), min(ly, 14.0)
            du, dv = (math.copysign(1, u), 0) if abs(u) > abs(v) else (0, math.copysign(1, v))
            q = W(du * 59.0, dv * 59.0)
            m = b.setdefault("sd_tazaung", bmesh.new())
            hall(m, (q.x, q.y), ROT, 13.0, 13.0, ZP, GOLD2, GOLD, tall=5.2)
            continue
        area = lx * ly
        stupa_ = e.get("mm") == "stupa"
        key = "pv_small" if area < 60 or stupa_ else "pv_halls"
        m = b.setdefault(key, bmesh.new())
        if stupa_ or (area < 25 and r.random() < 0.55):
            white = r.random() < 0.18
            h = max(5.0, min(17.0, 1.55 * min(lx, ly)))
            small_stupa(m, o[0], o[1], ZP, h, WHITE if white else GOLD, 10)
            if min(lx, ly) > 5:
                for k in range(4):
                    a = ang + k * math.pi / 2
                    half = (lx if k % 2 == 0 else ly) / 2
                    niche(m, o[0] + math.cos(a) * half, o[1] + math.sin(a) * half, ZP, (math.cos(a), math.sin(a)), 0.62, WHITE if white else GOLD)
        elif area < 60:
            a = math.atan2(C[1] - o[1], C[0] - o[0])
            if r.random() < 0.5:
                niche(m, o[0], o[1], ZP, (math.cos(a), math.sin(a)), max(0.7, min(1.4, lx / 3.4)), WHITE if r.random() < 0.3 else GOLD)
            else:
                hall(m, o, ang, lx, ly, ZP, r.choice((RED, GOLD2, GREEN)), r.choice((GOLD, RED)))
        else:
            if area > 900:                                     # a very big footprint is several halls under several roofs
                long_is_x = lx >= ly
                L, S = max(lx, ly), min(lx, ly)
                n = max(2, int(round(L / S)))
                t = ang if long_is_x else ang + math.pi / 2
                for i in range(n):
                    k = (i + 0.5) / n - 0.5
                    hall(m, (o[0] + math.cos(t) * L * k, o[1] + math.sin(t) * L * k), t, L / n * 0.94, S * 0.92, ZP, r.choice((GREEN, RED, GOLD2, GOLD2, WOOD)), r.choice((GOLD, RED, WOOD)))
            else:
                hall(m, o, ang, lx * 0.95, ly * 0.95, ZP, r.choice((GREEN, RED, WOOD, GOLD2, GOLD2, WOOD)), r.choice((GOLD, RED, GOLD)))
    # Naungdawgyi, the elder pagoda, in the north-east corner: an eight-sided foot, its bell and a ring of little shrines
    m = b.setdefault("pv_naungdawgyi", bmesh.new())
    nx, ny = naung
    lathe(m, [(17.5, ZP - 0.2), (17.5, ZP + 2.4), (16.0, ZP + 2.6), (13.6, ZP + 2.6), (13.6, ZP + 5.0), (12.2, ZP + 5.2), (10.8, ZP + 5.2), (10.8, ZP + 7.4)], nx, ny, 8, GOLD, False)
    lathe(m, [(10.6, ZP + 7.4), (9.6, ZP + 8.2), (9.9, ZP + 8.6), (8.6, ZP + 9.4), (8.9, ZP + 9.8), (7.8, ZP + 10.6), (8.3, ZP + 11.0), (7.0, ZP + 12.4), (6.0, ZP + 15.0), (5.2, ZP + 17.2),
              (4.2, ZP + 18.2), (4.5, ZP + 18.6), (3.4, ZP + 20.2), (3.6, ZP + 20.6), (2.3, ZP + 23.0), (1.9, ZP + 23.4), (2.4, ZP + 25.4), (1.7, ZP + 27.5), (0.6, ZP + 30.0)], nx, ny, 40, GOLD)
    lathe(m, [(0.6, ZP + 30.0), (1.5, ZP + 30.2), (0.8, ZP + 30.9), (1.15, ZP + 31.1), (0.6, ZP + 31.7), (0.8, ZP + 31.9), (0.2, ZP + 32.7)], nx, ny, 16, GOLD3, False)
    finial(m, nx, ny, ZP + 32.6, 1.3)
    for i in range(24):
        q = V((nx, ny, 0)) + pol(16.2, 15 * i)
        small_stupa(m, q.x, q.y, ZP + 2.4, 5.0, GOLD if i % 3 else WHITE, 8)
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        niche(m, nx + math.cos(a) * 17.8, ny + math.sin(a) * 17.8, ZP, (math.cos(a), math.sin(a)), 1.05, WHITE)
    for name, bm in b.items():
        obj(name, bm, M)
    return len(done_)


def extras(M):
    """Lamp posts and the many small spires and umbrellas that crowd the platform edge."""
    b = bmesh.new()
    for i in range(-6, 7):
        for d, du in ((64.0, 1), (64.0, -1)):
            for u, v in ((i * 9.5, d * du), (d * du, i * 9.5)):
                if abs(i) != 3:
                    continue
                p = W(u, v, ZP)
                prism(b, p, p + V((0, 0, 7.5)), 0.13, 0.08, n=6, mat=GOLD2)
                for k in range(3):
                    q = p + pol(0.9, 120 * k) + V((0, 0, 7.9))
                    pf.beam(b, p + V((0, 0, 7.3)), q, 0.07, mat=GOLD2)
                    ball(b, q.x, q.y, q.z, 0.2, LAMP, 6)
                pf.glow(p.x, p.y, p.z + 7.5, 7.5, 0.5)
    obj("pl_lamps", b, M)


# ------------------------------------------------------------------------------------------------ the covered stairways
def stairway(M, name, x0, y0, x1, y1, width):
    b = bmesh.new()
    a, c = V((x0, y0, 0)), V((x1, y1, 0))
    t = (c - a).normalized()
    o = V((-t.y, t.x, 0))
    L = (c - a).length
    ang = math.atan2(t.y, t.x)
    n = max(3, int(L / 13))
    zfoot = pf.gz(x1, y1) + 0.3

    def floor(k):
        p = a + t * (L * k)
        g = max(pf.gz(q.x, q.y) for q in (p, p + o * width * 0.5, p - o * width * 0.5))
        lin_ = ZP + (zfoot - ZP) * min(1.0, k * 1.05)
        return max(g + 0.25, lin_) if k > 0.001 else ZP
    zs = [floor(i / n) for i in range(n + 1)]
    for i in range(1, n + 1):                               # it only goes down
        zs[i] = min(zs[i], zs[i - 1])
    for i in range(n):
        p, q = a + t * (L * i / n), a + t * (L * (i + 1) / n)
        za, zb = zs[i], zs[i + 1]
        ha, hb = o * width / 2, o * width / 2
        quad(b, [p - ha + V((0, 0, za)), q - hb + V((0, 0, zb)), q + hb + V((0, 0, zb)), p + ha + V((0, 0, za))], MARBLE)
        for s in (-1, 1):
            e0, e1 = p + ha * s, q + hb * s
            g0, g1 = pf.gz(e0.x, e0.y) - 1.5, pf.gz(e1.x, e1.y) - 1.5
            quad(b, [e0 + V((0, 0, min(g0, za - 1))), e1 + V((0, 0, min(g1, zb - 1))), e1 + V((0, 0, zb + 0.9)), e0 + V((0, 0, za + 0.9))][::s], WHITE)
            for k in (0.0, 0.33, 0.66):
                base = e0.lerp(e1, k) - o * s * 0.5 + V((0, 0, za + (zb - za) * k))
                prism(b, base, base + V((0, 0, 4.0)), 0.25, n=6, mat=RED)
        mid = (p + q) / 2
        zr = (za + zb) / 2 + 4.2 + abs(za - zb) / 2
        seg = (q - p).length
        pyatthat(b, (mid.x, mid.y), ang, seg * 1.04, width * 1.14, zr, 2, GREEN if i % 3 else WOOD, step=1.7, shrink=0.72, spire=False)
        if i % 3 == 1:
            spire(mid.x, mid.y, zr + 1.3, "s", "teak" if i % 2 else "gold", ang)
    # the entrance gate at the foot, and its two guardians
    g = c + t * 2.0
    for s in (-1, 1):
        base = g + o * s * (width / 2 - 1.2)
        loft(b, [[base + t * dx + o * dy + V((0, 0, z)) for dx, dy in ((-1.4, -1.4), (1.4, -1.4), (1.4, 1.4), (-1.4, 1.4))] for z in (pf.gz(base.x, base.y) - 1.0, zs[-1] + 6.4)], WHITE)
        arch_front(b, frame_at(base + V((0, 0, zs[-1])), (t.x, t.y)), 0, 1.4, 3.6, 1.4, GOLD, DARK)
        q = c + t * 8.5 + o * s * (width / 2 + 1.4)
        chinthe(b, q.x, q.y, pf.gz(q.x, q.y), (t.x, t.y), 7.5)
    loft(b, [[g + t * dx + o * dy + V((0, 0, z)) for dx, dy in ((-1.6, -width / 2), (1.6, -width / 2), (1.6, width / 2), (-1.6, width / 2))] for z in (zs[-1] + 5.8, zs[-1] + 7.0)], GOLD)
    pyatthat(b, (g.x, g.y), ang, 6.0, width * 1.1, zs[-1] + 8.2, 3, RED, step=2.2, shrink=0.72, spire=False)
    spire(g.x, g.y, zs[-1] + 11.0, "m", "gold", ang)
    for s in (-1, 1):
        q = g + o * s * width * 0.38
        spire(q.x, q.y, zs[-1] + 7.0, "s", "teak", ang)
    obj("st_%s" % name, b, M)
    pts = [(*(a + t * (L * i / n)).xy, zs[i]) for i in range(n + 1)]
    pf.walk(pts, 14, width * 0.6)
    for s in (-1, 1):                                       # trunks of the pf walkers stay clear of the columns
        pass


# Longyi: the long wrapped skirt men and women wear here. The people kit has none, so each person model is given one as
# the engine loads it, with bare feet. The kit's own stride is shortened, as a long skirt does.
LONGYI = {"red": (0.33, 0.025, 0.02), "green": (0.012, 0.13, 0.07), "blue": (0.018, 0.055, 0.22), "brown": (0.13, 0.055, 0.022)}
WEARS = {"man": "brown", "woman": "green", "woman2": "red", "man_blue": "blue", "woman_red": "red"}


def add_variants():
    """Two more of the kit's people in the project's own model list, so four colours are on the platform."""
    p = os.path.join(HERE, "assets", "assets.json")
    if not os.path.exists(p):
        return
    d = json.load(open(p))
    m = d.get("models", {})
    new = {k: dict(m[src]) for k, src in (("man_blue", "man"), ("woman_red", "woman")) if src in m and k not in m}
    if new:
        m.update(new)
        json.dump(d, open(p, "w"), indent=1)


def dress(o, colour, height):
    me = o.data
    waist, hem = 0.57 * height, 0.085 * height
    names = [(m.name.split(".")[0] if m else "") for m in me.materials]
    cloth = bpy.data.materials.new("longyi_%s" % colour)
    cloth.use_nodes = True
    bsdf = cloth.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*LONGYI[colour], 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    cloth.diffuse_color = (*LONGYI[colour], 1.0)
    skin = next((m for m, n in zip(me.materials, names) if n == "Skin"), cloth)
    for i, n in enumerate(names):
        if n in ("Socks", "Shoes"):
            me.materials[i] = skin
        elif n == "Pants":
            me.materials[i] = cloth
    me.materials.append(cloth)
    ci = len(me.materials) - 1
    bare = next((i for i, m in enumerate(me.materials) if m == skin), ci)
    for f in me.polygons:                                     # bare feet on the marble
        if f.center.z < 0.055 * height:
            f.material_index = bare
    hip = [v.co for v in me.vertices if abs(v.co.z - waist) < 0.05 * height]
    if not hip:
        return
    cx = (min(v.x for v in hip) + max(v.x for v in hip)) / 2
    cy = (min(v.y for v in hip) + max(v.y for v in hip)) / 2
    for v in me.vertices:
        if v.co.z < waist:                                    # a short step
            k = 1.0 - 0.55 * min(1.0, (waist - v.co.z) / (0.25 * height))
            v.co.x = cx + (v.co.x - cx) * k
    zs = [hem + (waist + 0.02 * height - hem) * i / 4 for i in range(5)]
    rings, wx, wy = [], 0.0, 0.0
    for z in reversed(zs):                                    # from the waist down, never narrowing much
        legs = [v.co for v in me.vertices if abs(v.co.z - z) < 0.07 * height and abs(v.co.y - cy) < 0.13 * height]
        ex = max([abs(v.x - cx) for v in legs], default=0.06 * height)
        ey = max([abs(v.y - cy) for v in legs], default=0.08 * height)
        wx = min(0.12 * height, max(ex * 1.15, wx * 0.9, 0.062 * height))
        wy = min(0.125 * height, max(ey * 1.08, wy * 0.9, 0.082 * height))
        if not rings:                                         # snug at the waist
            wx, wy = min(wx, 0.066 * height), min(wy, 0.09 * height)
        rings.append((z, wx, wy))
    bm = bmesh.new()
    bm.from_mesh(me)
    vs = [[bm.verts.new((cx + rx * math.cos(math.tau * j / 10), cy + ry * math.sin(math.tau * j / 10), z)) for j in range(10)] for z, rx, ry in reversed(rings)]
    for r0, r1 in zip(vs, vs[1:]):
        for j in range(10):
            f = bm.faces.new((r0[j], r0[(j + 1) % 10], r1[(j + 1) % 10], r1[j]))
            f.material_index = ci
    bm.to_mesh(me)
    bm.free()


def longyi():
    import pf_life
    if getattr(pf_life, "_longyi", False):
        return
    plain = pf_life.load_model

    def load(path, name, coll, *a, **k):
        o = plain(path, name, coll, *a, **k)
        m = re.match(r"life_p_(.+)_\d+$", name)
        if o and m and m.group(1) in WEARS:
            dress(o, WEARS[m.group(1)], k.get("height") or 1.7)
        return o
    pf_life.load_model = load
    pf_life._longyi = True


add_variants()
longyi()


def people():
    """Visitors walk the marble clockwise round the stupa and stand at the shrines. Nobody is on the stupa."""
    for d, n, w in ((63.0, 150, 5.0), (72.5, 80, 3.0), (57.3, 50, 1.4)):
        pts = [W(-d, -d, ZP), W(d, -d, ZP), W(d, d, ZP), W(-d, d, ZP), W(-d, -d, ZP)]
        if d < 60:                                           # the inner walk stops short of the four halls
            for x0, y0, x1, y1 in ((-50, -d, -11, -d), (11, -d, 50, -d), (d, -50, d, -11), (d, 11, d, 50), (50, d, 11, d), (-11, d, -50, d), (-d, 50, -d, 11), (-d, -11, -d, -50)):
                pf.walk([tuple(W(x0, y0, ZP)), tuple(W(x1, y1, ZP))], 7, w)
            continue
        pf.walk([tuple(p) for p in pts], n, w)
    r = random.Random(5)
    for i in range(190):
        k, a = r.randrange(4), r.uniform(-50, 50)
        d = r.uniform(57.0, 70.0)
        if abs(a) < 9 and d < 67:
            continue
        u, v = ((a, -d), (d, a), (a, d), (-d, a))[k]
        p = W(u, v, ZP)
        face = math.degrees(math.atan2(C[0] - p.x, C[1] - p.y))
        pf.stand(p.x, p.y, ZP, face + r.uniform(-25, 25))


def build(mp):
    main_m, ring_m = mats("sd"), mats("pv", 0.75)
    floor_m = mats("pl", 0.6)
    main_stupa(main_m)
    foot_ring(mats("sr"))
    platform(floor_m)
    count = mapped(ring_m)
    extras(floor_m)
    for s in STAIRS:
        stairway(ring_m, *s)
    people()
    pf.log("shwedagon: %d mapped footprints on the platform" % count)
    return {"height": ZP + H, "measures": {"stupa_height": H, "plinth_height": 6.4, "small_stupas": 64.0, "larger_stupas": 4.0, "stairways": float(len(STAIRS))}}
