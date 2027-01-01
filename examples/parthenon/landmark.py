"""The Parthenon on the Acropolis, Athens, as it stood in late 2026: the ruin, not the ancient temple.
The west front has no outside scaffolding (taken down for good in June 2026); a frame still stands inside the west porch.
Column and wall positions follow the OpenStreetMap stone-by-stone mapping; the look follows refs/ photos.
Metres, +X east, +Y north, +Z up, the pin at the origin; z = 0 is the ground beside the temple."""
import bmesh, math, os, random, sys
import bpy
from mathutils import Vector as V, noise
from mathutils.geometry import delaunay_2d_cdt
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

rnd = random.Random(5)

# cella walls and west doorway as mapped stone by stone in OpenStreetMap (c) OpenStreetMap contributors (ODbL): (bottom, top, outline)
CELLA = [
    (2.5, 3.6, [(-4.6, -13.9), (-7.6, -14.6), (-8.9, -14.9), (-10.1, -15.2), (-14.7, -16.2), (-15.9, -16.5), (-21.1, -17.7), (-21.5, -17.8), (-21.9, -17.9), (-22.5, -18.0), (-23.4, -18.2), (-23.7, -17.1), (-22.8, -16.9), (-22.1, -16.7), (-21.8, -16.7), (-21.4, -16.6), (-16.1, -15.4), (-15.0, -15.1), (-10.4, -14.0), (-9.1, -13.8), (-7.9, -13.5), (-4.9, -12.8)]),
    (2.5, 3.6, [(13.1, -8.7), (13.4, -9.8), (23.1, -7.5), (22.8, -6.1), (21.1, -6.4), (19.6, 0.1), (17.5, -0.3), (19.2, -7.3)]),
    (2.5, 3.6, [(16.4, 4.4), (18.5, 4.9), (17.0, 11.4), (18.6, 11.8), (18.2, 13.3), (-19.4, 4.6), (-19.9, 4.5), (-20.4, 4.4), (-21.0, 4.3), (-21.5, 4.2), (-22.4, 3.9), (-24.8, 3.4), (-25.4, 3.2), (-26.0, 3.1), (-28.3, 2.6), (-28.0, 1.5), (-25.7, 2.0), (-25.1, 2.1), (-24.5, 2.3), (-22.2, 2.8), (-21.2, 3.0), (-20.7, 3.1), (-20.1, 3.3), (-19.7, 3.4), (-19.1, 3.5), (14.8, 11.3)]),
    (2.5, 12.52, [(-31.9, 1.8), (-31.6, 0.2), (-30.4, 0.5), (-30.7, 2.0)]),
    (2.5, 12.52, [(-27.4, -17.6), (-27.1, -19.1), (-25.9, -18.8), (-26.2, -17.3)]),
    (2.5, 12.54, [(-28.3, 2.6), (-30.7, 2.0), (-30.4, 0.5), (-28.9, -6.0), (-26.4, -5.4), (-28.0, 1.5)]),
    (2.5, 12.54, [(-25.3, -10.2), (-23.7, -17.1), (-23.4, -18.2), (-25.9, -18.8), (-26.2, -17.3), (-27.8, -10.8)]),
    (3.6, 4.65, [(-28.0, 1.5), (-28.3, 2.6), (-26.0, 3.1), (-25.4, 3.2), (-24.8, 3.4), (-22.4, 3.9), (-21.5, 4.2), (-21.0, 4.3), (-20.4, 4.4), (-19.9, 4.5), (-19.4, 4.6), (-19.1, 3.5), (-19.7, 3.4), (-20.1, 3.3), (-20.7, 3.1), (-21.2, 3.0), (-22.2, 2.8), (-24.5, 2.3), (-25.1, 2.1), (-25.7, 2.0)]),
    (3.6, 4.65, [(-23.4, -18.2), (-23.7, -17.1), (-22.8, -16.9), (-22.1, -16.7), (-21.8, -16.7), (-21.4, -16.6), (-16.1, -15.4), (-15.0, -15.1), (-10.4, -14.0), (-9.1, -13.8), (-7.9, -13.5), (-7.6, -14.6), (-8.9, -14.9), (-10.1, -15.2), (-14.7, -16.2), (-15.9, -16.5), (-21.1, -17.7), (-21.5, -17.8), (-21.9, -17.9), (-22.5, -18.0)]),
    (4.65, 5.7, [(-28.0, 1.5), (-28.3, 2.6), (-25.4, 3.2), (-24.8, 3.4), (-22.4, 3.9), (-21.5, 4.2), (-21.0, 4.3), (-20.4, 4.4), (-19.9, 4.5), (-19.7, 3.4), (-20.1, 3.3), (-20.7, 3.1), (-21.2, 3.0), (-22.2, 2.8), (-24.5, 2.3), (-25.1, 2.1)]),
    (4.65, 5.7, [(-23.4, -18.2), (-23.7, -17.1), (-22.8, -16.9), (-22.1, -16.7), (-21.8, -16.7), (-21.4, -16.6), (-16.1, -15.4), (-15.0, -15.1), (-9.1, -13.8), (-8.9, -14.9), (-14.7, -16.2), (-15.9, -16.5), (-21.1, -17.7), (-21.5, -17.8), (-21.9, -17.9), (-22.5, -18.0)]),
    (5.7, 6.75, [(-28.0, 1.5), (-28.3, 2.6), (-25.4, 3.2), (-24.8, 3.4), (-22.4, 3.9), (-21.5, 4.2), (-21.0, 4.3), (-20.4, 4.4), (-20.1, 3.3), (-20.7, 3.1), (-21.2, 3.0), (-22.2, 2.8), (-24.5, 2.3), (-25.1, 2.1)]),
    (5.7, 6.75, [(-23.4, -18.2), (-23.7, -17.1), (-22.8, -16.9), (-22.1, -16.7), (-21.8, -16.7), (-21.4, -16.6), (-16.1, -15.4), (-15.0, -15.1), (-10.4, -14.0), (-10.1, -15.2), (-14.7, -16.2), (-15.9, -16.5), (-21.1, -17.7), (-21.5, -17.8), (-21.9, -17.9), (-22.5, -18.0)]),
    (6.75, 7.8, [(-28.0, 1.5), (-28.3, 2.6), (-25.4, 3.2), (-24.8, 3.4), (-22.4, 3.9), (-21.5, 4.2), (-21.0, 4.3), (-20.7, 3.1), (-21.2, 3.0), (-22.2, 2.8), (-24.5, 2.3), (-25.1, 2.1)]),
    (6.75, 7.8, [(-23.4, -18.2), (-23.7, -17.1), (-22.8, -16.9), (-22.1, -16.7), (-21.8, -16.7), (-21.4, -16.6), (-16.1, -15.4), (-15.0, -15.1), (-14.7, -16.2), (-15.9, -16.5), (-21.1, -17.7), (-21.5, -17.8), (-21.9, -17.9), (-22.5, -18.0)]),
    (7.8, 8.85, [(-28.0, 1.5), (-28.3, 2.6), (-25.4, 3.2), (-24.8, 3.4), (-22.4, 3.9), (-21.5, 4.2), (-21.2, 3.0), (-22.2, 2.8), (-24.5, 2.3), (-25.1, 2.1)]),
    (7.8, 8.85, [(-23.4, -18.2), (-23.7, -17.1), (-22.8, -16.9), (-22.1, -16.7), (-21.8, -16.7), (-21.4, -16.6), (-16.1, -15.4), (-15.9, -16.5), (-21.1, -17.7), (-21.5, -17.8), (-21.9, -17.9), (-22.5, -18.0)]),
    (8.85, 9.9, [(-28.0, 1.5), (-28.3, 2.6), (-25.4, 3.2), (-24.8, 3.4), (-22.4, 3.9), (-22.2, 2.8), (-24.5, 2.3), (-25.1, 2.1)]),
    (8.85, 9.9, [(-23.4, -18.2), (-23.7, -17.1), (-22.8, -16.9), (-22.1, -16.7), (-21.8, -16.7), (-21.4, -16.6), (-21.1, -17.7), (-21.5, -17.8), (-21.9, -17.9), (-22.5, -18.0)]),
    (9.9, 10.95, [(-28.0, 1.5), (-28.3, 2.6), (-25.4, 3.2), (-24.8, 3.4), (-24.5, 2.3), (-25.1, 2.1)]),
    (9.9, 10.95, [(-23.4, -18.2), (-23.7, -17.1), (-22.8, -16.9), (-22.1, -16.7), (-21.8, -16.7), (-21.5, -17.8), (-21.9, -17.9), (-22.5, -18.0)]),
    (9.9, 12.0, [(-28.0, 1.5), (-28.3, 2.6), (-25.4, 3.2), (-25.1, 2.1)]),
    (9.9, 12.0, [(-23.4, -18.2), (-23.7, -17.1), (-22.8, -16.9), (-22.1, -16.7), (-21.9, -17.9), (-22.5, -18.0)]),
    (12.0, 13.05, [(-28.0, 1.5), (-28.3, 2.6), (-26.0, 3.1), (-25.7, 2.0)]),
    (12.0, 13.05, [(-23.4, -18.2), (-23.7, -17.1), (-22.8, -16.9), (-22.5, -18.0)]),
    (12.54, 14.95, [(-30.4, 0.5), (-27.8, -10.8), (-26.2, -17.3), (-25.9, -18.8), (-23.4, -18.2), (-23.7, -17.1), (-25.3, -10.2), (-28.0, 1.5), (-28.3, 2.6), (-30.7, 2.0)]),
]

# ---------------------------------------------------------------- the rock: outline, ground heights
# top edge of the Acropolis (OpenStreetMap cliff lines), anticlockwise from the south-west corner of the entrance
OUT = [(-161, 3), (-162, -7), (-155, -7), (-143, -8), (-139, -10), (-90, -26), (-73, -32), (-59, -37), (-42, -42), (-33, -46), (-13, -48), (-2, -47),
       (11, -45), (34, -42), (63, -39), (84, -36), (103, -34), (122, -31), (134, -29), (146, -26), (132, 5), (119, 33), (123, 35), (121, 40), (108, 41),
       (87, 45), (71, 59), (47, 61), (33, 72), (22, 84), (1, 83), (-17, 79), (-27, 88), (-46, 85), (-65, 82), (-95, 81), (-96, 72), (-121, 62),
       (-135, 56), (-154, 50), (-156, 43), (-153, 29), (-148, 30), (-150, 18)]
ENTRY = len(OUT) - 3          # edges from here round to point 0 are the western entrance: no wall there
PROFILE = [(-330, -34), (-205, -31), (-190, -28), (-172, -19), (-158, -12), (-146, -9.5), (-115, -8), (-80, -5.5), (-55, -3.5), (-43, -0.6), (45, -0.4), (100, -2.0), (150, -3.0), (330, -3.0)]


def zp(x, y):
    """Height of the plateau: highest by the temple, falling to the west gate and a little to the north."""
    z = lerp(PROFILE, x)
    if y > 34 and -115 < x < 70:
        z -= min(2.6, (y - 34) * 0.16) * min(1.0, (x + 115) / 25.0, (70 - x) / 25.0)
    return z


def seg_near(x, y, a, b):
    ax, ay, dx, dy = a[0], a[1], b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - ax - t * dx, y - ay - t * dy), ax + t * dx, ay + t * dy


def inpoly(x, y, P):
    c = False
    for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            c = not c
    return c


def sdist(x, y):
    """Signed distance to the rock's outline (positive inside) and the nearest edge point."""
    best = min(seg_near(x, y, OUT[i], OUT[(i + 1) % len(OUT)]) for i in range(len(OUT)))
    return (best[0] if inpoly(x, y, OUT) else -best[0]), best[1], best[2]


# the two theatres on the south slope: centre of the orchestra, the direction up the seats (degrees, 90 = north)
ODEON = dict(c=(-185.0, -90.0), up=81.0, r0=11.0, r1=38.0, rise=0.50, z=None)
DION = dict(c=(89.0, -128.0), up=97.0, r0=13.0, r1=46.0, rise=0.34, z=None)


def reshape():
    """The open elevation tiles round the Acropolis off into a smooth hill. Cut it to the real shape: a flat top with
    sheer sides, and two bowls for the theatres. Runs on the loaded terrain, before anything is set on it."""
    T = pf.TERRAIN
    if not T:
        return
    for th in (ODEON, DION):
        th["z"] = pf.gz(th["c"][0], th["c"][1], "z") - 1.0
    for key in ("fine", "coarse"):
        g = T.get(key)
        if not g:
            continue
        st = g["step"]
        for j in range(g["ny"]):
            y = g["y0"] + j * st
            if not -300 < y < 260:
                continue
            for i in range(g["nx"]):
                x = g["x0"] + i * st
                if not -380 < x < 330:
                    continue
                raw = float(g["z"][j, i])
                sd, ex, ey = sdist(x, y)
                if sd >= 1.5:
                    z = zp(x, y)
                    if key == "fine" and sd < 9:
                        pf.KEEP.add((round(x * 10), round(y * 10)))
                else:
                    drop = 27.0 if ex > -140 else 8.0
                    w = max(0.0, 1.0 - max(0.0, -sd) / 120.0) ** 1.5
                    z = raw * (1 - w) + min(raw, zp(ex, ey) - drop) * w
                    if sd > -9:
                        if ex <= -140:
                            z = min(raw * 0.3 + zp(x, y) * 0.7, zp(ex, ey))
                        if key == "fine":
                            pf.KEEP.add((round(x * 10), round(y * 10)))
                for th in (ODEON, DION):
                    ux, uy = math.cos(math.radians(th["up"])), math.sin(math.radians(th["up"]))
                    dx, dy = x - th["c"][0], y - th["c"][1]
                    up, side, r = dx * ux + dy * uy, abs(-dx * uy + dy * ux), math.hypot(dx, dy)
                    if up >= -2 and r < th["r1"] + 3:
                        z = th["z"] + max(0.0, r - th["r0"]) * th["rise"] - 1.6
                    elif -20 < up < -2 and side < th["r1"] + 4:
                        z = th["z"] - 0.4
                g["z"][j, i] = z


_dry = pf.terrain_dry


def _terrain_dry(in_water):
    reshape()
    _dry(in_water)


pf.terrain_dry = _terrain_dry

# nothing of the map's own is drawn on the rock or in the theatres: all of it is modelled here
KEEP_OUT = [(x, 12.0, 38.0) for x in range(-125, 121, 22)] + [(x, -20.0, 24.0) for x in range(-100, 121, 22)] + [(x, 50.0, 26.0) for x in range(-115, 91, 22)]
KEEP_OUT += [(-150.0, 14.0, 34.0), (-178.0, 14.0, 20.0), (130.0, 5.0, 16.0), (-185.0, -90.0, 46.0), (89.0, -122.0, 44.0), (-60.0, -106.0, 14.0), (-20.0, -111.0, 14.0), (-100.0, -104.0, 14.0)]
KEEP_OUT += [(a[0] + (b[0] - a[0]) * k / 3, a[1] + (b[1] - a[1]) * k / 3, 11.0) for a, b in zip(OUT, OUT[1:] + OUT[:1]) for k in range(3)]

# ---------------------------------------------------------------- materials
HONEY, CREAM, PALE, GREY, NEW, SHADE, WALL, WALL2, STEEL, TILE, ROCKM, DUST, STONE, PAVE, DARK, ODE, FLUTE, LOOSE, LOOSE2 = range(19)
M = []


def materials():
    warm = (1.0, 0.54, 0.17)
    for name, c, rough, k in (("pt_honey", (0.58, 0.365, 0.165), 0.85, 0.34), ("pt_cream", (0.62, 0.42, 0.20), 0.85, 0.34), ("pt_pale", (0.66, 0.48, 0.255), 0.85, 0.32),
                              ("pt_grey", (0.47, 0.33, 0.185), 0.9, 0.22), ("pt_new", (0.70, 0.59, 0.40), 0.7, 0.36), ("pt_shade", (0.33, 0.24, 0.15), 0.9, 0.05),
                              ("ac_wall", (0.47, 0.35, 0.21), 0.95, 0.16), ("ac_wallb", (0.35, 0.28, 0.19), 0.95, 0.12), ("ac_steel", (0.13, 0.12, 0.11), 0.6, 0.0),
                              ("ac_tile", (0.40, 0.17, 0.09), 0.85, 0.0)):
        M.append(mat(name, c, rough, 0.6 if name == "ac_steel" else 0.0, warm if k else None, k * (1.15 if name.startswith("pt_") else 1.25)))
    r = pf.rock_mat("ac_rock", (0.47, 0.41, 0.32), (0.17, 0.15, 0.12), moss=(0.07, 0.10, 0.03), moss_at=(0.55, 0.85), strata=0.25, stains=0.55, scale=0.7)
    if pf.tod() == "night":
        pf.add_emission(r, (1.0, 0.6, 0.25), 0.04)
    pf.viewer_emission(r, (1.0, 0.55, 0.2), 0.08)
    M.append(r)
    for name, c, k in (("ac_dust", (0.49, 0.39, 0.26), 0.03), ("ac_stone", (0.41, 0.33, 0.23), 0.03), ("ac_pave", (0.56, 0.47, 0.34), 0.04), ("pt_dark", (0.06, 0.045, 0.03), 0.0), ("ac_odeon", (0.44, 0.29, 0.16), 0.2), ("pt_flute", (0.40, 0.26, 0.13), 0.09), ("ac_block", (0.58, 0.43, 0.23), 0.03), ("ac_blockb", (0.45, 0.35, 0.22), 0.02)):
        M.append(mat(name, c, 0.92, 0.0, warm if k else None, k))


def marble(new=0.07, grey=0.09):
    r = rnd.random()
    return NEW if r < new * 0.45 else GREY if r < new * 0.45 + grey * 0.7 else rnd.choices((HONEY, CREAM, PALE), (7, 3, 1))[0]


# ---------------------------------------------------------------- the temple's frame
C = (-4.6, -2.94)
ANG = math.radians(12.9)
EU, EV = V((math.cos(ANG), math.sin(ANG), 0)), V((-math.sin(ANG), math.cos(ANG), 0))


def T(u, v, z=0.0):
    return V((C[0], C[1], z)) + EU * u + EV * v


def ob(bm, o, eu, ev, a0, b0, a1, b1, z0, z1, m, jit=0.0, turn=0.0):
    """A block in a turned frame: origin o, axes eu and ev."""
    j = lambda: rnd.uniform(-jit, jit)
    ring = lambda z: [o + eu * (a + j()) + ev * (b + j()) + V((0, 0, z + j() * 0.5)) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
    loft(bm, [ring(z0), ring(z1)], m)


def tb(bm, u0, v0, u1, v1, z0, z1, m, jit=0.0):
    ob(bm, V((C[0], C[1], 0)), EU, EV, u0, v0, u1, v1, z0, z1, m, jit)


def column(bm, base, zb, zt, r0, r1, cap=True, top=None, drums=11, new=0.07, ionic=False, turn=0.0, n=20):
    """A fluted Doric column built drum by drum: tapered with a slight swelling, each drum its own shade of marble,
    a thin shadow at every joint. cap: echinus and square abacus. top: where a broken column ends."""
    H = zt - zb
    caph = 0.86 * r0 / 0.95 if cap else 0.0
    sh = H - caph
    K = 3 if not ionic else 2

    def rad(h):
        t = h / sh
        return r0 + (r1 - r0) * t + 0.018 * r0 * math.sin(math.pi * min(1, t))

    def ring(h, s=1.0):
        out = []
        for i in range(n * K):
            a = turn + 2 * math.pi * i / (n * K)
            q = rad(h) * s * (1.0 if i % K == 0 else 0.915)
            out.append(base + V((q * math.cos(a), q * math.sin(a), zb + h)))
        return out
    dh = sh / drums
    own = marble(new, 0.1)                                   # most drums of one column weathered alike
    end = sh if top is None else min(sh, top - zb)
    h, k = 0.0, 0
    while h < end - 0.05:
        h1 = min(end, h + dh * rnd.uniform(0.9, 1.1))
        if sh - h1 < dh * 0.5 and top is None:
            h1 = sh
        m = own if rnd.random() < 0.7 else marble(new, 0.1)
        A, B_ = ring(h + 0.035), ring(h1)
        for i in range(n * K):
            j = (i + 1) % (n * K)
            f = bm.faces.new([bm.verts.new(w) for w in (A[i], A[j], B_[j], B_[i])])
            f.material_index = FLUTE if i % K == 0 and m != NEW else m          # one side of each groove a shade darker, so the fluting reads in any light
        loft(bm, [ring(h, 0.975), ring(h + 0.035, 0.975)], FLUTE, cap=False)
        if m != NEW and rnd.random() < new * 1.6:                                           # a white splice let into an old drum
            a = rnd.randrange(n)
            for i in range(a * K, a * K + rnd.randint(2, 5) * K):
                p, q = i % (n * K), (i + 1) % (n * K)
                lo, hi = ring(h + 0.04, 1.001), ring(h + (h1 - h) * 0.7, 1.001)
                bm.faces.new([bm.verts.new(w) for w in (lo[p], lo[q], hi[q], hi[p])]).material_index = NEW
        h = h1
        k += 1
    if top is not None and top < zb + sh:
        R = ring(end)
        f = bm.faces.new([bm.verts.new(p + V((0, 0, rnd.uniform(-0.12, 0.05)))) for p in R[::K]])
        f.material_index = GREY
        return
    if not cap:
        return
    m = marble(new, 0.05)
    lathe(bm, [(r1 * 0.97, zb + sh), (r1 * 1.02, zb + sh + caph * 0.08), (r1 * 1.32, zb + sh + caph * 0.55), (r1 * 1.36, zb + sh + caph * 0.62)], base.x, base.y, n=24, mat=m)
    a = r1 * 1.38
    ob(bm, V((base.x, base.y, 0)), EU, EV, -a, -a, a, a, zb + sh + caph * 0.6, zt, m)


# ---------------------------------------------------------------- the temple
HU, HV = 34.75, 15.44                       # half the stylobate: 69.50 x 30.88 m
ZS, ZC = 1.80, 12.23                        # stylobate top, top of the capitals (columns 10.43 m)
ZA, ZF, ZK = 13.58, 14.93, 15.52            # tops of architrave, frieze, cornice: 13.72 m above the stylobate
APEX = 3.45                                 # the gable's rise
US = [-33.75, -30.07] + [-30.07 + 4.2957 * k for k in range(1, 15)] + [33.75]
VS = [-14.50, -10.82, -6.49, -2.16, 2.16, 6.49, 10.82, 14.50]
STUMPS = {8: 8.7, 9: 3.7, 10: 2.7, 11: 7.7}        # south side, counted from the west: what the 1687 explosion left


def steps(bm):
    for k, (z0, z1, d) in enumerate(((-2.4, 0.32, 2.15), (0.28, 0.80, 1.40), (0.80, 1.30, 0.70), (1.30, ZS, 0.0))):
        # the core, set in a little, and a skin of separate blocks so the joints and patches show
        tb(bm, -HU - d + 0.25, -HV - d + 0.25, HU + d - 0.25, HV + d - 0.25, z0, z1 - 0.02, GREY if k == 0 else CREAM)
        for axis, half, other in ((0, HU + d, HV + d), (1, HV + d, HU + d)):
            for s in (-1, 1):
                a = -half
                while a < half - 0.2:
                    b = min(half, a + rnd.uniform(1.5, 2.6))
                    if half - b < 0.8:
                        b = half
                    m = marble(0.12, 0.2) if k else rnd.choice((GREY, WALL2, HONEY))
                    lo, hi = sorted((s * (other - 0.72), s * other))
                    zz = z1 - (rnd.uniform(0.05, 0.22) if rnd.random() < 0.08 else 0.0)
                    if axis == 0:
                        tb(bm, a + 0.015, lo, b - 0.015, hi, z0, zz, m, 0.012)
                    else:
                        tb(bm, lo, a + 0.015, hi, b - 0.015, z0, zz - 0.004, m, 0.012)
                    a = b
    # the floor inside: paving slabs, then the raised floor of the cella
    u = -HU + 0.75
    while u < HU - 0.9:
        v = -HV + 0.75
        while v < HV - 0.9:
            w = rnd.uniform(1.6, 2.4)
            tb(bm, u, v, min(u + 2.2, HU - 0.72), min(v + w, HV - 0.72), 1.4, ZS - 0.015 - rnd.uniform(0, 0.03), marble(0.1, 0.25))
            v += w + 0.03
        u += 2.23
    tb(bm, -31.6, -11.5, 31.6, 11.5, 1.6, 2.12, CREAM)
    tb(bm, -31.1, -11.0, 31.1, 11.0, 2.0, 2.5, HONEY)


def triglyph(bm, o, t, n, z0, z1, w, m):
    """Three upright bars on a backing, under a flat head. o: centre on the face, t along it, n outward."""
    ob(bm, o, t, n, -w / 2, -0.25, w / 2, 0.015, z0, z1, SHADE)
    for k in (-1, 0, 1):
        ob(bm, o, t, n, k * w * 0.34 - w * 0.12, -0.05, k * w * 0.34 + w * 0.12, 0.10, z0, z1 - 0.2, m)
    ob(bm, o, t, n, -w / 2, -0.05, w / 2, 0.11, z1 - 0.2, z1, m)


def entablature(bm, side, i, a0, a1, frieze, cornice, dep=1.72):
    """One bay of one side. side: (origin on the outer face line, along, outward)."""
    o, t, n = side
    m = marble(0.04, 0.06)
    for k, (d0, d1) in enumerate(((-0.04, -0.6), (-0.61, -1.18), (-1.19, -dep))):               # three slabs deep
        ob(bm, o, t, n, a0 + 0.012, d1, a1 - 0.012, d0, ZC, ZA - 0.12, m if k == 0 else marble(), 0.01)
    ob(bm, o, t, n, a0 + 0.01, -0.6, a1 - 0.01, 0.07, ZA - 0.12, ZA, m)                        # the band along its top
    w = 0.84
    tri = [a0, (a0 + a1) / 2]
    if frieze:
        ob(bm, o, t, n, a0, -1.5, a1, -0.52, ZA, ZF - (0.0 if frieze == "F" else 0.95), marble(0.05, 0.15))
        for k, a in enumerate(tri):
            b = a + (a1 - a0) / 2
            if frieze == "F" or rnd.random() < 0.3:
                mm = FLUTE if rnd.random() < 0.55 else GREY if rnd.random() < 0.6 else HONEY
                ob(bm, o, t, n, a + w / 2 + 0.01, -0.55, b - w / 2 - 0.01, -0.07 - rnd.uniform(0, 0.08), ZA, ZF - rnd.choice((0, 0, 0.06, 0.2)), mm, 0.02)
                ob(bm, o, t, n, a + w / 2, -0.1, b - w / 2, 0.0, ZF - 0.16, ZF - 0.02, mm)
            if frieze == "T":
                ob(bm, o, t, n, a - w / 2, -0.9, a + w / 2, -0.06, ZA, ZF - rnd.choice((0, 0, 0.15, 0.4)), marble())
    for a in tri + [a1]:
        ob(bm, o, t, n, a - w / 2, 0.0, a + w / 2, 0.085, ZA - 0.22, ZA - 0.12, m)            # the little strip under each triglyph
    if frieze:
        for a in (tri[0] + (0.0), tri[1]):
            triglyph(bm, o + t * a, t, n, ZA, ZF - (rnd.choice((0, 0.1, 0.3)) if frieze == "T" else 0.0), w, marble(0.07, 0.08))
    if cornice:
        x = a0
        while x < a1 - 0.1:
            e = min(a1, x + (a1 - a0) / 2)
            mm = marble(0.15, 0.06)
            ob(bm, o, t, n, x + 0.02, -1.5, e - 0.02, 0.12, ZF, ZF + 0.22, mm, 0.015)
            ob(bm, o, t, n, x + 0.02, -1.5, e - 0.02, 0.72, ZF + 0.22, ZK - rnd.choice((0, 0, 0.05, 0.14)), mm, 0.02)
            ob(bm, o, t, n, (x + e) / 2 - 0.36, 0.1, (x + e) / 2 + 0.36, 0.66, ZF + 0.08, ZF + 0.22, SHADE)
            x = e
    elif frieze and rnd.random() < 0.5:                                                          # loose and broken blocks on top
        x = a0 + rnd.uniform(0.2, 1.5)
        ob(bm, o, t, n, x, -1.3, x + rnd.uniform(0.5, 1.6), -0.15, ZF - 0.05, ZF + rnd.uniform(0.12, 0.45), marble(0.1, 0.25), 0.07)


def side_of(s):
    return {"S": (T(0, -(HV - 0.06)), EU, -EV), "N": (T(0, HV - 0.06), EU, EV),
            "W": (T(-(HU - 0.06), 0), EV, -EU), "E": (T(HU - 0.06, 0), EV, EU)}[s]


def gable(bm, s, spans, raking):
    """What is left of a pediment. spans: (from, to, share of the full triangle's height) across the front, 0 to 1
    from south to north. raking: (from, to) pieces of sloping cornice still in place."""
    o, t, n = side_of(s)
    W = 2 * (HV + 0.55)
    full = lambda f: APEX * (1 - abs(2 * f - 1))
    for f0, f1, k in spans:
        f = f0
        while f < f1 - 0.005:
            g = min(f1, f + rnd.uniform(1.0, 1.7) / W)
            h = full((f + g) / 2) * k + 0.25
            m = NEW if s == "W" and 0.42 < f < 0.6 else marble(0.1, 0.08)
            a, b = (f - 0.5) * W, (g - 0.5) * W
            q = [(a, full(f) * k + 0.25), (b, full(g) * k + 0.25)]
            front = [o + t * a + V((0, 0, ZK)), o + t * b + V((0, 0, ZK)), o + t * b + V((0, 0, ZK + q[1][1])), o + t * a + V((0, 0, ZK + q[0][1]))]
            loft(bm, [[p - n * 0.25 for p in front], [p - n * rnd.uniform(0.85, 1.0) for p in front]], m)
            f = g
    for f0, f1 in raking:
        k = max(1, int((f1 - f0) * W / 1.5))
        for i in range(k):
            f, g = f0 + (f1 - f0) * i / k, f0 + (f1 - f0) * (i + 1) / k - 0.002
            a, b = (f - 0.5) * W, (g - 0.5) * W
            za, zb_ = ZK + full(f) + 0.22, ZK + full(g) + 0.22
            m = marble(0.18, 0.05)
            low = [o + t * a - n * 1.0 + V((0, 0, za)), o + t * b - n * 1.0 + V((0, 0, zb_)), o + t * b + n * 0.62 + V((0, 0, zb_)), o + t * a + n * 0.62 + V((0, 0, za))]
            loft(bm, [low, [p + V((0, 0, 0.42)) for p in low]], m)
            seat = [o + t * a + V((0, 0, ZK)), o + t * b + V((0, 0, ZK)), o + t * b + V((0, 0, zb_ + 0.02)), o + t * a + V((0, 0, za + 0.02))]
            loft(bm, [[p - n * 0.3 for p in seat], [p - n * 0.8 for p in seat]], m)      # the tympanum stones that carry it


def temple():
    b = bmesh.new()
    steps(b)
    done("pt_steps", b, M)
    b = bmesh.new()
    r0, r1 = 0.953, 0.742
    for i, u in enumerate(US):
        for v in (VS[0], VS[-1]):
            south = v < 0
            stump = STUMPS.get(i) if south else None
            corner = i in (0, len(US) - 1)
            new = 0.26 if (corner and u < 0) or (not south and 5 <= i <= 12) else 0.06
            column(b, T(u, v), ZS, ZC, r0 * (1.025 if corner else 1), r1 * (1.025 if corner else 1), top=ZS + stump if stump else None, new=new, turn=rnd.random() * 0.3)
    for v in VS[1:-1]:
        column(b, T(US[0], v), ZS, ZC, r0, r1, new=0.08, turn=rnd.random() * 0.3)
        column(b, T(US[-1], v), ZS, ZC, r0, r1, new=0.04, turn=rnd.random() * 0.3)
    done("pt_columns", b, M)
    # ---- the two porches inside: six smaller columns each; three of the eastern ones stand only part of the way up
    b = bmesh.new()
    PV = [-9.9 + 3.96 * k for k in range(6)]
    for v in PV:
        column(b, T(-28.8, v), 2.5, 12.52, 0.83, 0.65, drums=10, new=0.18)
    for v, top in zip(PV, (None, None, None, 10.0, 8.0, 6.0)):
        column(b, T(28.8, v), 2.5, 12.52, 0.83, 0.65, top=top, drums=10, new=0.3)
    done("pt_porches", b, M)
    b = bmesh.new()
    # architrave and frieze over the western porch, still in place; over the three standing eastern columns
    for u, v0, v1 in ((-28.8, -11.0, 11.0), (28.8, -11.0, -0.9)):
        v = v0
        while v < v1 - 0.3:
            e = min(v1, v + 3.96)
            tb(b, u - 0.72, v + 0.02, u + 0.72, e - 0.02, 12.52, 13.65, marble(0.12, 0.08), 0.012)
            if u < 0:
                tb(b, u - 0.55, v + 0.02, u + 0.55, e - 0.02, 13.65, 14.65 - rnd.choice((0, 0, 0.2)), marble(0.1, 0.25), 0.02)
            v = e
    done("pt_porcharch", b, M)
    b = bmesh.new()
    for z0, z1, poly in CELLA:
        if z1 - z0 < 0.1 or len(poly) < 3:
            continue
        P = [V((x, y, 0)) for x, y in poly]
        course = 0.55 if z1 - z0 < 1.6 else z1 - z0
        if z1 - z0 > 3:                                       # a tall pier: course by course
            course = 0.62
        z = z0
        while z < z1 - 0.05:
            e = min(z1, z + course)
            loft(b, [[p + V((0, 0, z + 0.012)) for p in P], [p + V((0, 0, e)) for p in P]], marble(0.14, 0.14))
            z = e
    done("pt_cella", b, M)
    # ---- architrave, frieze, cornice
    b = bmesh.new()
    edge = lambda L, half: [-half] + L[1:-1] + [half]
    UE, VE = edge(US, HU - 0.06), edge(VS, HV - 0.06)
    for i in range(16):
        entablature(b, side_of("N"), i, UE[i], UE[i + 1], "F" if i < 5 or i > 10 else "T", i in (0, 1, 14, 15))
        if i <= 6 or i >= 12:                                   # the gap on the south side: columns 9 to 12 are stumps
            entablature(b, side_of("S"), i, UE[i], UE[i + 1], "F" if i in (0, 1, 15) else "T", i in (0, 15))
    for i in range(7):
        entablature(b, side_of("W"), i, VE[i], VE[i + 1], "F", True, 1.70)
        entablature(b, side_of("E"), i, VE[i], VE[i + 1], "F", i != 4, 1.70)
    done("pt_entablature", b, M)
    b = bmesh.new()
    # west: most of the gable wall stands, its top ragged (photos of October 2026); east: only the two corners
    gable(b, "W", [(0.02, 0.13, 0.75), (0.13, 0.20, 0.35), (0.20, 0.25, 0.85), (0.25, 0.36, 0.72), (0.36, 0.40, 0.96), (0.40, 0.62, 1.0), (0.62, 0.72, 0.86), (0.72, 0.77, 0.62), (0.77, 0.86, 0.4), (0.86, 0.98, 0.75)],
          [(0.015, 0.125), (0.20, 0.25), (0.745, 0.80), (0.87, 0.985)])
    gable(b, "E", [(0.02, 0.16, 0.7), (0.16, 0.22, 0.95), (0.80, 0.86, 0.9), (0.86, 0.98, 0.7)], [(0.012, 0.175), (0.835, 0.988)])
    for s, side in (("W", -1), ("E", 1)):                       # the corner stones on top (lions' heads and their blocks)
        for v in (-HV, HV):
            tb(b, side * HU - 0.7, v - 0.5, side * HU + 0.7, v + 0.5, ZK + 0.2, ZK + 0.85, marble(0.2, 0.1), 0.06)
    done("pt_gables", b, M)
    # ---- the builders' things inside: a frame behind the western columns, a low one and a small hoist in the cella
    b = bmesh.new()

    def frame(u0, u1, v0, v1, z0, z1, du=1.3, dv=2.2):
        nu, nv = max(1, round((u1 - u0) / du)), max(1, round((v1 - v0) / dv))
        for i in range(nu + 1):
            for j in range(nv + 1):
                u, v = u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv
                pf.beam(b, T(u, v, z0), T(u, v, z1), 0.09, mat=STEEL)
        z = z0 + 2.0
        while z <= z1 + 0.01:
            for i in range(nu + 1):
                u = u0 + (u1 - u0) * i / nu
                pf.beam(b, T(u, v0, z), T(u, v1, z), 0.07, mat=STEEL)
                for j in range(nv):
                    if j % 2 == 0:
                        pf.beam(b, T(u, v0 + (v1 - v0) * j / nv, z - 2), T(u, v0 + (v1 - v0) * (j + 1) / nv, z), 0.05, mat=STEEL)
            for j in range(nv + 1):
                v = v0 + (v1 - v0) * j / nv
                pf.beam(b, T(u0, v, z), T(u1, v, z), 0.07, mat=STEEL)
            tb(b, u0, v0, u1, v1, z - 0.04, z, DUST if z >= z1 - 2 else STEEL) if z >= z1 - 0.01 else None
            z += 2.0
    frame(-32.4, -30.6, -11.0, 11.0, ZS, ZS + 10.0)
    frame(8.0, 13.0, -2.0, 4.0, 2.5, 6.5, 2.5, 3.0)
    pf.beam(b, T(2, -3, 2.5), T(2, -3, 10.5), 0.35, mat=STEEL)
    pf.beam(b, T(2, -3, 10.3), T(13, 1, 11.4), 0.25, mat=STEEL)
    pf.beam(b, T(2, -3, 10.5), T(-1.5, -4.2, 9.8), 0.25, mat=STEEL)
    pf.beam(b, T(12.4, 0.8, 11.3), T(12.4, 0.8, 8.4), 0.05, mat=STEEL)
    done("pt_works", b, M)
    b = bmesh.new()
    for k in range(240):                                          # marble pieces laid out inside, waiting
        u, v = rnd.uniform(-22, 22), rnd.uniform(-8.5, 8.5)
        l, w, h = rnd.uniform(0.5, 2.0), rnd.uniform(0.4, 0.9), rnd.uniform(0.25, 0.7)
        if not (6.5 < u < 14 and -3 < v < 5):
            ob(b, T(u, v), EU, EV, -l / 2, -w / 2, l / 2, w / 2, 2.4, 2.5 + h, rnd.choice((LOOSE, LOOSE2, NEW)), 0.08)
    done("pt_pieces", b, M)


# ---------------------------------------------------------------- the rock, its walls and its top
def resample(step=2.5):
    """Points along the outline with their outward direction and which edge they are on."""
    pts = []
    n = len(OUT)
    for i in range(n):
        a, b = V((*OUT[i], 0)), V((*OUT[(i + 1) % n], 0))
        k = max(1, int(math.ceil((b - a).length / step)))
        for j in range(k):
            pts.append((a.lerp(b, j / k), i))
    out = []
    m = len(pts)
    for i, (p, e) in enumerate(pts):
        t = pts[(i + 2) % m][0] - pts[(i - 2) % m][0]
        out.append((p, V((t.y, -t.x, 0)).normalized(), e))
    return out


def rock(mp):
    R = resample(2.2)
    m = len(R)
    b = bmesh.new()

    def wall_depth(p, e):
        if e >= ENTRY:
            return 1.5
        if p.y < -8:
            return 14.0
        if p.x > 105:
            return 13.0
        if p.x < -100:
            return 10.0
        return 8.5
    D = [wall_depth(p, e) for p, n, e in R]
    D = [sum(D[(i + k) % m] for k in range(-4, 5)) / 9 for i in range(m)]
    Z = [zp(p.x, p.y) for p, n, e in R]
    # the fortification wall, slightly battered, in courses
    for c in range(12):
        f0, f1 = c / 12, (c + 1) / 12
        A, B = [], []
        for i, (p, n, e) in enumerate(R):
            top = Z[i] + (0.9 if e < ENTRY else 0.0) + (0.0 if c < 11 else noise.noise(V((p.x * 0.35, p.y * 0.35, 3))) * 0.35)
            bot = Z[i] - D[i]
            for L, f in ((A, f0), (B, f1)):
                L.append(V((p.x, p.y, bot + (top - bot) * f)) + n * (3.3 - 1.4 * f))
        for i in range(m):
            j = (i + 1) % m
            if R[i][2] >= ENTRY:
                continue
            patch = noise.noise(V((R[i][0].x * 0.07, R[i][0].y * 0.07, c * 0.35)))
            f = b.faces.new([b.verts.new(q) for q in (A[i], A[j], B[j], B[i])])
            f.material_index = WALL2 if patch > 0.18 else WALL if patch > -0.35 else HONEY
    for i, (p, n, e) in enumerate(R):                                # the capping stones
        if e < ENTRY and i % 1 == 0:
            j = (i + 1) % m
            q = R[j][0] + R[j][1] * 1.85
            p0 = p + n * 1.85
            z = Z[i] + 0.8 + rnd.uniform(0, 0.4)
            pf.beam(b, V((p0.x, p0.y, z)), V((q.x, q.y, z)), 0.9, rnd.uniform(0.3, 0.7), mat=WALL)
    done("ac_walls", b, M)
    # buttresses on the south and east walls, as seen from the museum
    b = bmesh.new()
    acc = 0.0
    for i, (p, n, e) in enumerate(R):
        acc += 2.2
        if e >= ENTRY or not (p.y < -8 or p.x > 100) or p.x < -60 or acc < 9.5:
            continue
        acc = 0.0
        t = V((-n.y, n.x, 0))
        bot, top = Z[i] - D[i], Z[i] - rnd.uniform(1.0, 3.0)
        lo = [p + t * s * 1.0 + n * d + V((0, 0, bot - 1)) for s, d in ((-1, 1.5), (1, 1.5), (1, 5.4), (-1, 5.4))]
        hi = [p + t * s * 0.9 + n * d + V((0, 0, top)) for s, d in ((-1, 1.2), (1, 1.2), (1, 2.7), (-1, 2.7))]
        loft(b, [lo, hi], WALL)
    done("ac_buttress", b, M)
    # the limestone under the wall: rounded, cracked, spreading out to the foot
    b = bmesh.new()
    L = [(1.4, 2.4), (0.0, 4.6), (-2.5, 5.6), (-5.5, 6.4), (-9.0, 8.0), (-13.0, 9.0), (-17.0, 11.0), (-21.0, 13.5), (-26.0, 16.0), (-33.0, 19.0), (-40.0, 22.0)]
    rings = []
    for k, (dz, out) in enumerate(L):
        ring = []
        for i, (p, n, e) in enumerate(R):
            q = V((p.x, p.y, Z[i] - D[i] + dz))
            big = noise.noise(q * 0.045) * 5.0 + noise.noise(q * 0.13) * 2.2 + noise.noise(q * 0.4) * 0.8
            o = out + (big if k else 0.0) * min(1.0, k / 2.0)
            zz = q.z + (noise.noise(q * 0.2 + V((7, 1, 2))) * 1.4 if k else 0.0)
            if e >= ENTRY:
                o, zz = min(o * 0.4, 3.0), Z[i] - 1.0 - k * 2.2
            ring.append(V((p.x, p.y, -46.0 if k == len(L) - 1 else max(-45.0, zz))) + n * max(1.9, o))
        rings.append(ring)
    V_ = [[b.verts.new(q) for q in r] for r in rings]
    for A, B in zip(V_, V_[1:]):
        for i in range(m):
            j = (i + 1) % m
            f = b.faces.new((A[j], A[i], B[i], B[j]))
            f.material_index, f.smooth = ROCKM, False
    done("ac_cliff", b, M)
    # loose crags and boulders round the foot and in the north and west faces
    b = bmesh.new()
    for i, (p, n, e) in enumerate(R):
        if rnd.random() < 0.55:
            dz, out = rnd.choice(((-3, 5.5), (-8, 7.5), (-12, 9), (-18, 11.5), (-23, 14)))
            c = p + n * (out + rnd.uniform(-1, 1.5)) + V((0, 0, Z[i] - D[i] + dz))
            c.z = max(c.z, -40.0)
            boulder(b, c, rnd.uniform(1.6, 4.2), ROCKM)
    done("ac_crags", b, M)
    rock_top(mp)


def boulder(bm, c, r, m, squash=0.8):
    P = []
    for lat, k, s in ((-0.9, 5, 0.65), (-0.2, 7, 1.0), (0.45, 6, 0.85), (0.95, 3, 0.4)):
        P.append([c + V((math.cos(6.283 * i / k) * r * s * rnd.uniform(0.7, 1.15), math.sin(6.283 * i / k) * r * s * rnd.uniform(0.7, 1.15), lat * r * squash * rnd.uniform(0.75, 1.1))) for i in range(k)])
    vs = [[bm.verts.new(q) for q in ring] for ring in P]
    for A, B in zip(vs, vs[1:]):
        i = j = 0
        na, nb = len(A), len(B)
        while i < na or j < nb:
            if j >= nb or (i < na and (i + 0.5) / na < (j + 0.5) / nb):
                bm.faces.new((A[i % na], A[(i + 1) % na], B[j % nb])).material_index = m
                i += 1
            else:
                bm.faces.new((A[i % na], B[(j + 1) % nb], B[j % nb])).material_index = m
                j += 1
    bm.faces.new(vs[-1]).material_index = m
    bm.faces.new(vs[0][::-1]).material_index = m


def busy(x, y, pad=0.0):
    """Ground taken by a building."""
    d = V((x, y, 0)) - V((C[0], C[1], 0))
    if abs(d.dot(EU)) < 39 + pad and abs(d.dot(EV)) < 20.5 + pad:
        return True
    return (-36 - pad < x < 2 + pad and 44 - pad < y < 78 + pad) or (-168 - pad < x < -116 + pad and -10 - pad < y < 48 + pad)


def rock_top(mp):
    """The bare rock of the top: pale, worn smooth, patched with gravel; and marble blocks lying about."""
    P = [V((p.x, p.y)) for p, n, e in resample(6.0)]
    N = len(P)
    x = -160.0
    while x < 145:
        y = -46.0
        while y < 86:
            q = (x + rnd.uniform(-1, 1), y + rnd.uniform(-1, 1))
            if sdist(*q)[0] > 2.5:
                P.append(V(q))
            y += 4.2
        x += 4.2
    co, _, faces, orig, _, _ = delaunay_2d_cdt(P, [], [list(range(N))], 1, 1e-4)
    b = bmesh.new()
    vs = [b.verts.new((p.x, p.y, zp(p.x, p.y) + 0.05 + max(0.0, noise.noise(V((p.x * 0.09, p.y * 0.09, 0)))) * (0.0 if busy(p.x, p.y) else 0.3))) for p in co]
    for f in faces:
        c = sum((co[i] for i in f), V((0, 0))) / len(f)
        k = noise.noise(V((c.x * 0.045, c.y * 0.045, 5))) + 0.35 * noise.noise(V((c.x * 0.2, c.y * 0.2, 9)))
        paved = any(seg_near(c.x, c.y, a, bb)[0] < 2.2 for a, bb in PATHS)
        face = b.faces.new([vs[i] for i in f])
        face.material_index = PAVE if paved else STONE if k > 0.22 else DUST
    done("ac_top", b, M)
    b = bmesh.new()
    n = 0
    while n < 900:
        x, y = rnd.uniform(-118, 140), rnd.uniform(-44, 82)
        if noise.noise(V((x * 0.06, y * 0.06, 2))) < 0.05 and rnd.random() < 0.85:
            continue
        if busy(x, y, -0.5) or sdist(x, y)[0] < 2.5 or any(seg_near(x, y, a, bb)[0] < 3.0 for a, bb in PATHS):
            continue
        a = rnd.choice((0.0, 0.0, 1.57)) + ANG + rnd.uniform(-0.15, 0.15)
        t, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        l, w, h = rnd.uniform(0.35, 1.7), rnd.uniform(0.25, 0.75), rnd.uniform(0.15, 0.55)
        z = zp(x, y)
        ob(b, V((x, y, 0)), t, s, -l / 2, -w / 2, l / 2, w / 2, z - 0.1, z + h, rnd.choice((LOOSE, LOOSE, LOOSE2, LOOSE2, STONE)), 0.09)
        if rnd.random() < 0.12:
            ob(b, V((x, y, 0)), t, s, -l / 3, -w / 2, l / 4, w / 2.5, z + h - 0.02, z + h * 1.7, LOOSE, 0.08)
        n += 1
    # the long rows of sorted stones and column drums west and south of the temple
    for u0, v, k in ((-56, 8, 11), (-52, 12, 9), (-60, -4, 8), (-24, -24, 20), (6, -25, 16), (44, -6, 7), (-55, -14, 6)):
        for i in range(k):
            p = T(u0 + i * 2.1, v + rnd.uniform(-0.3, 0.3))
            if sdist(p.x, p.y)[0] < 2:
                continue
            z = zp(p.x, p.y)
            if rnd.random() < 0.18:
                lathe(b, [(0.85, z - 0.1), (0.85, z + rnd.uniform(0.6, 1.0)), (0.1, z + 1.02)], p.x, p.y, n=14, mat=LOOSE, smooth=False)
            else:
                ob(b, V((p.x, p.y, 0)), EU, EV, -0.9, -0.55, 0.9, 0.55, z - 0.1, z + rnd.uniform(0.35, 0.9), rnd.choice((LOOSE, LOOSE, LOOSE2)), 0.08)
    for k in range(520):                                        # knobs of bare bedrock showing through the gravel
        x, y = rnd.uniform(-118, 140), rnd.uniform(-44, 82)
        if busy(x, y, -1.0) or sdist(x, y)[0] < 4 or any(seg_near(x, y, a, bb)[0] < 4.5 for a, bb in PATHS):
            continue
        r = rnd.uniform(0.6, 2.2)
        boulder(b, V((x, y, zp(x, y) - r * 0.04)), r, rnd.choice((STONE, DUST, PAVE)), 0.16)
    done("ac_blocks", b, M)
    # the stepped bedrock the west front stands above
    b = bmesh.new()
    for k, (u, zt) in enumerate(((-39.5, -0.35), (-41.4, -1.1), (-43.6, -1.9), (-45.8, -2.6))):
        v = -17.0 + k * 0.7
        while v < 17 - k * 0.7:
            e = v + rnd.uniform(1.4, 3.6)
            p = T(u, v)
            tb(b, u - 2.4 + rnd.uniform(-0.3, 0.3), v, u + 0.2, e - 0.05, -5.0, zt + rnd.uniform(-0.15, 0.1), STONE if rnd.random() < 0.7 else DUST, 0.08)
            v = e
    done("ac_rocksteps", b, M)


PATHS = []


# ---------------------------------------------------------------- the other buildings on the rock
def ionic(bm, x, y, z0, z1, r, m=CREAM):
    column(bm, V((x, y, 0)), z0, z1 - 0.35, r, r * 0.84, cap=False, drums=5, new=0.1, ionic=True, n=12)
    lathe(bm, [(r * 1.35, z0), (r * 1.35, z0 + 0.12), (r * 1.05, z0 + 0.28)], x, y, n=14, mat=m)
    ob(bm, V((x, y, 0)), EU, EV, -r * 1.55, -r, r * 1.55, r, z1 - 0.36, z1 - 0.14, m)
    for s in (-1, 1):                                              # the two scrolls
        c = V((x, y, z1 - 0.34)) + EU * s * r * 1.35
        prism(bm, c - EV * r * 1.02, c + EV * r * 1.02, r * 0.42, n=10, mat=m, cap=True)
    ob(bm, V((x, y, 0)), EU, EV, -r * 1.6, -r * 1.15, r * 1.6, r * 1.15, z1 - 0.15, z1, m)


def pediment(bm, o, t, n, half, z, rise, m, depth=0.5):
    pts = [o + t * -half + V((0, 0, z)), o + t * half + V((0, 0, z)), o + V((0, 0, z + rise))]
    loft(bm, [pts, [p - n * depth for p in pts]], m)


def erechtheion():
    b = bmesh.new()
    o, a, s = V((-16.0, 62.0, 0)), V((math.cos(math.radians(6)), math.sin(math.radians(6)), 0)), V((-math.sin(math.radians(6)), math.cos(math.radians(6)), 0))
    P = lambda u, v, z=0.0: o + a * u + s * v + V((0, 0, z))
    B = lambda u0, v0, u1, v1, z0, z1, m, j=0.0: ob(b, o, a, s, u0, v0, u1, v1, z0, z1, m, j)
    ze = -1.4                                                   # the higher floor (east and south); the north and west are 3 m lower
    zl = -4.4
    B(-11.3, -6.0, 11.6, 6.0, zl - 1, ze, CREAM)

    def wall(u0, v0, u1, v1, z0, z1):
        z = z0
        while z < z1 - 0.1:
            e = min(z1, z + 0.6)
            B(u0, v0, u1, v1, z + 0.012, e, marble(0.08, 0.06))
            z = e
    wall(-10.9, -5.6, 7.4, -4.8, ze, ze + 7.2)                   # south wall, plain and tall
    wall(-10.9, 4.8, 7.4, 5.6, ze, ze + 7.2)
    wall(7.0, -5.6, 7.8, -1.4, ze, ze + 7.0)
    wall(7.0, 1.4, 7.8, 5.6, ze, ze + 7.0)
    wall(-10.9, -5.6, -10.1, 5.6, zl, ze + 2.6)                  # west wall: a blank lower part, windows between half columns above
    for v in (-5.2, -2.6, 0.0, 2.6, 5.2):
        wall(-10.9, v - 0.45, -10.1, v + 0.45, ze + 2.6, ze + 6.2)
        ionic(b, *P(-11.0, v)[:2], ze + 2.6, ze + 6.2, 0.26)
    wall(-10.9, -5.6, -10.1, 5.6, ze + 6.2, ze + 7.2)
    for v in (-5.0, -3.0, -1.0, 1.0, 3.0, 5.0):                   # east porch, six Ionic columns
        ionic(b, *P(10.4, v)[:2], ze, ze + 6.6, 0.35)
    B(7.8, -5.6, 11.0, 5.6, ze + 6.6, ze + 7.3, CREAM)
    for z, d, h, m in ((ze + 7.2, 0.0, 0.55, PALE), (ze + 7.75, 0.35, 0.22, CREAM)):
        B(-11.1 - d, -5.8 - d, 11.0 + d, -4.7, z, z + h, m)
        B(-11.1 - d, 4.7, 11.0 + d, 5.8 + d, z, z + h, m)
        B(10.0, -4.7, 11.0 + d, 4.7, z, z + h, m)
        B(-11.1 - d, -4.7, -10.0, 4.7, z, z + h, m)
    pediment(b, P(10.9, 0), s, a, 5.8, ze + 7.95, 0.9, CREAM)
    pediment(b, P(-11.0, 0), s, -a, 5.8, ze + 7.95, 0.9, CREAM)
    # ---- the north porch: four columns across, six in all, tall, on the lower ground
    B(-14.2, 5.4, -4.2, 13.2, zl - 1.2, zl + 0.3, CREAM)
    B(-13.8, 5.4, -4.6, 12.8, zl + 0.3, zl + 0.6, PALE)
    for u, v in ((-13.0, 12.1), (-10.4, 12.1), (-7.8, 12.1), (-5.2, 12.1), (-13.0, 9.0), (-5.2, 9.0)):
        ionic(b, *P(u, v)[:2], zl + 0.6, zl + 8.2, 0.42)
    B(-13.6, 5.6, -4.6, 12.7, zl + 8.16, zl + 9.02, PALE)
    B(-14.0, 5.6, -4.2, 13.1, zl + 9.0, zl + 9.35, CREAM)
    pediment(b, P(-9.1, 12.9), a, s, 4.9, zl + 9.32, 1.0, CREAM)
    # ---- the porch of the maidens on the south: a high parapet and six figures carrying a flat roof
    B(-11.0, -9.4, -5.0, -5.4, zl, ze + 1.7, CREAM)
    B(-11.15, -9.55, -4.85, -5.4, ze + 1.7, ze + 1.95, PALE)
    for u, v in ((-10.4, -8.8), (-8.8, -8.8), (-7.2, -8.8), (-5.6, -8.8), (-10.4, -7.0), (-5.6, -7.0)):
        c = P(u, v)
        lathe(b, [(0.36, ze + 1.95), (0.30, ze + 2.4), (0.25, ze + 2.9), (0.31, ze + 3.35), (0.33, ze + 3.65), (0.13, ze + 3.86), (0.13, ze + 3.95), (0.20, ze + 4.08), (0.17, ze + 4.27), (0.30, ze + 4.36), (0.30, ze + 4.5)], c.x, c.y, n=9, mat=PALE, smooth=False)
    B(-11.0, -9.4, -5.0, -5.4, ze + 4.5, ze + 4.95, CREAM)
    B(-11.25, -9.65, -4.75, -5.4, ze + 4.95, ze + 5.25, PALE)
    done("ac_erechtheion", b, M)
    b = bmesh.new()                                              # the olive tree beside it
    p = P(-13.5, -2.0)
    z = zp(p.x, p.y)
    prism(b, (p.x, p.y, z - 0.2), (p.x + 0.3, p.y, z + 2.0), 0.3, 0.2, n=7, mat=1)
    for dx, dy, dz, r in ((0, 0, 3.4, 1.7), (1.2, 0.4, 3.0, 1.2), (-1.0, -0.5, 2.9, 1.2), (0.2, 0.9, 4.1, 1.0)):
        boulder(b, V((p.x + dx, p.y + dy, z + dz)), r, 0, 0.75)
    done("ac_olive", b, [mat("ac_olive_leaf", (0.115, 0.15, 0.07), 0.95), mat("ac_olive_wood", (0.12, 0.09, 0.06), 0.95)])


def doric_row(bm, pts, z0, z1, r, ent=0.0, t=None, n=None):
    for p in pts:
        column(bm, V((p.x, p.y, 0)), z0, z1, r, r * 0.78, drums=8, new=0.06, n=16)


def propylaea():
    b = bmesh.new()
    o = V((-137.0, 13.0, 0))
    P = lambda u, v, z=0.0: o + EU * u + EV * v + V((0, 0, z))
    B = lambda u0, v0, u1, v1, z0, z1, m, j=0.0: ob(b, o, EU, EV, u0, v0, u1, v1, z0, z1, m, j)
    zf = -7.4

    def wall(u0, v0, u1, v1, z0, z1, m=None, course=0.62):
        z = z0
        while z < z1 - 0.1:
            e = min(z1, z + course)
            B(u0, v0, u1, v1, z + 0.015, e, marble(0.06, 0.1) if m is None else rnd.choice(m))
            z = e
    B(-9.0, -9.8, 11.5, 9.8, -14.0, zf - 0.6, CREAM)
    for k, d in enumerate((1.0, 0.5, 0.0)):
        B(-9.0 - d, -9.8 - d, 11.5 + d, 9.8 + d, zf - 0.9 + k * 0.3, zf - 0.6 + k * 0.3, PALE)
    cols = (-8.6, -5.5, -2.5, 2.5, 5.5, 8.6)
    for u in (-7.8, 10.2):                                        # the two Doric fronts
        doric_row(b, [P(u, v) for v in cols], zf, zf + 8.8, 0.78)
        west = u < 0
        for i, (v0, v1) in enumerate(zip(cols, cols[1:])):
            if west and i == 2:                                   # the wide middle bay of the west front is open to the sky
                continue
            B(u - 0.7, v0 + 0.02, u + 0.7, v1 - 0.02, zf + 8.8, zf + 9.8, marble(0.2, 0.05))
            B(u - 0.6, v0 + 0.02, u + 0.6, v1 - 0.02, zf + 9.8, zf + 10.8 - (rnd.choice((0, 0.2, 0.5)) if west else 0), marble(0.15, 0.2), 0.05 if west else 0.0)
        if not west:
            B(u - 0.9, -9.4, u + 0.9, -2.0, zf + 10.8, zf + 11.2, PALE, 0.04)
            B(u - 0.9, 2.0, u + 0.9, 9.4, zf + 10.8, zf + 11.2, PALE, 0.04)
            pediment(b, P(u + 0.6, -6.0), EV, EU, 3.2, zf + 11.2, 1.1, CREAM)
    wall(-7.6, -9.8, 10.0, -8.8, zf, zf + 8.6)                    # side walls of the hall
    wall(-7.6, 8.8, 10.0, 9.8, zf, zf + 8.6)
    for v0, v1 in ((-8.8, -7.2), (-5.4, -4.0), (-2.0, -1.4), (1.4, 2.0), (4.0, 5.4), (7.2, 8.8)):   # the wall with five doors
        wall(2.6, v0, 3.6, v1, zf, zf + 5.4)
    wall(2.6, -8.8, 3.6, 8.8, zf + 5.4, zf + 7.4)
    for u in (-5.0, -2.0, 1.0):                                   # the Ionic columns of the passage
        for v in (-2.7, 2.7):
            ionic(b, *P(u, v)[:2], zf, zf + 8.2, 0.44)
    # ---- the north wing, the tall block that shows from the west, and the small south wing
    wall(-13.0, 12.4, -2.0, 13.4, zf - 7, zf + 7.6, (HONEY, HONEY, CREAM, WALL))
    wall(-13.0, 13.4, -12.0, 24.0, zf - 7, zf + 7.6, (HONEY, HONEY, CREAM, WALL))
    wall(-12.0, 23.0, -2.0, 24.0, zf - 7, zf + 7.6, (HONEY, CREAM, WALL))
    wall(-3.0, 13.4, -2.0, 23.0, zf - 3, zf + 7.0, (HONEY, CREAM, WALL))
    B(-13.4, 12.0, -1.6, 13.8, zf + 7.6, zf + 8.1, CREAM, 0.05)
    B(-13.4, 13.8, -11.6, 24.4, zf + 7.6, zf + 8.1, CREAM, 0.05)
    B(-13.2, 12.2, -1.8, 23.8, zf - 9, zf - 6.9, WALL)
    for u in (-10.5, -7.4, -4.3):
        column(b, P(u, 10.9), zf, zf + 5.9, 0.52, 0.42, drums=6, n=16)
    B(-12.4, 10.2, -3.4, 12.4, zf + 5.9, zf + 7.0, CREAM)
    B(-9.5, -17.0, -2.0, -16.0, zf - 1, zf + 6.0, HONEY)
    for u in (-9.0, -6.0, -3.0):
        column(b, P(u, -10.9), zf, zf + 5.9, 0.52, 0.42, drums=6, n=16)
    B(-10.0, -16.0, -2.4, -10.3, zf - 5, zf, WALL)
    B(-10.0, -12.0, -2.4, -10.3, zf + 5.9, zf + 6.9, CREAM)
    done("ac_propylaea", b, M)
    # ---- the way up: broad steps, the tall grey pedestal on the left, walls holding the terraces, the low gate
    b = bmesh.new()
    n = 44
    for i in range(n):
        u0 = -10.0 - (i + 1) * 0.82
        x = P(u0, 0).x
        z = zf - 0.9 - (i + 1) * (zf - 0.9 - (zp(x, 14) - 0.1)) / n
        half = 11.0 - 3.0 * min(1.0, i / 12)
        zig = 2.4 * math.sin(i / 7.0) if i > 14 else 0.0
        B(u0, -half + zig, u0 + 0.84, half + zig, z - 2.2, z, PAVE if i % 5 else STONE, 0.03)
    wall(-22.0, 13.0, -18.6, 16.4, zp(-158, 28) - 1.5, zf + 5.6, (GREY, GREY, WALL2), 0.55)       # the pedestal of Agrippa
    B(-22.6, 12.4, -18.0, 17.0, zf + 5.6, zf + 6.0, GREY, 0.04)
    wall(-26.0, 11.2, -12.0, 12.6, -20.0, zf - 1.0, (WALL, HONEY, WALL))
    wall(-26.0, -13.0, -14.0, -11.6, -20.0, zf - 2.0, (WALL, HONEY, WALL))
    for v0, v1, h in ((-16.0, -2.4, 8.0), (2.4, 16.0, 8.0), (-2.4, 2.4, 2.4)):                    # the lower gate
        x, y = P(-46.0, (v0 + v1) / 2)[:2]
        z = zp(x, y)
        wall(-47.6, v0, -45.8, v1, z - 4 if h > 3 else z + 3.6, z + h if h > 3 else z + 6.0, (HONEY, WALL, CREAM))
    for v in (-19.0, 16.0):
        x, y = P(-48.0, v + 1.5)[:2]
        wall(-49.6, v, -44.6, v + 3.4, zp(x, y) - 5, zp(x, y) + 7.5, (WALL, HONEY, WALL2))
    done("ac_ascent", b, M)
    b = bmesh.new()                                              # bare rock round the foot of the western walls
    for k in range(150):
        x, y = rnd.uniform(-196, -150), rnd.choice((rnd.uniform(27, 58), rnd.uniform(-30, -6)))
        if sdist(x, y)[0] > -3 or (-166 < x < -147 and -8 < y < 7):
            continue
        r = rnd.uniform(1.4, 4.5)
        boulder(b, V((x, y, max(-40.0, pf.gz(x, y)) + r * 0.1)), r, ROCKM, 0.65)
    done("ac_westrocks", b, M)
    # ---- the little temple of Athena Nike on its bastion at the south-west corner
    b = bmesh.new()
    o2 = V((-156.4, -0.4, 0))
    t, s = V((math.cos(math.radians(18)), math.sin(math.radians(18)), 0)), V((-math.sin(math.radians(18)), math.cos(math.radians(18)), 0))
    zn = -6.6
    z = -21.0
    while z < zn - 0.1:
        e = min(zn, z + 0.62)
        g = (zn - e) * 0.07
        ob(b, o2, t, s, -5.4 - g, -4.6 - g, 5.4 + g, 4.6 + g, z, e - 0.015, rnd.choice((HONEY, CREAM, WALL, HONEY)))
        z = e
    for k, d in enumerate((0.7, 0.35, 0.0)):
        ob(b, o2, t, s, -4.2 - d, -2.8 - d, 4.2 + d, 2.8 + d, zn + k * 0.25, zn + (k + 1) * 0.25, PALE)
    z0 = zn + 0.75
    for u in (-3.6, 3.6):
        for v in (-2.2, -0.75, 0.75, 2.2):
            p = o2 + t * u + s * v
            ionic(b, p.x, p.y, z0, z0 + 4.1, 0.26, NEW if rnd.random() < 0.3 else CREAM)
    for u0, v0, u1, v1 in ((-2.4, -2.3, 2.2, -1.9), (-2.4, 1.9, 2.2, 2.3), (-2.4, -1.9, -2.0, 1.9)):
        ob(b, o2, t, s, u0, v0, u1, v1, z0, z0 + 4.1, CREAM)
    ob(b, o2, t, s, -4.1, -2.7, 4.1, 2.7, z0 + 4.1, z0 + 4.9, PALE)
    ob(b, o2, t, s, -4.4, -3.0, 4.4, 3.0, z0 + 4.9, z0 + 5.15, CREAM)
    for u, nn in ((4.3, t), (-4.3, -t)):
        pediment(b, o2 + t * u, s, nn, 2.9, z0 + 5.15, 0.6, CREAM)
    done("ac_nike", b, M)


# ---------------------------------------------------------------- the south slope
def theatre(th, name, seat, rows_full, mats_seed):
    b = bmesh.new()
    c = V((th["c"][0], th["c"][1], 0))
    z0 = th["z"] if th["z"] is not None else pf.gz(*th["c"])
    step = 0.9
    r = th["r0"]
    k = 0
    while r < th["r1"]:
        z = z0 + (r + step - th["r0"]) * th["rise"]
        full = k < rows_full
        ns = 52
        for i in range(ns):
            a0, a1 = th["up"] - 92 + 184 * i / ns, th["up"] - 92 + 184 * (i + 1) / ns
            if i % 9 == 4:                                                 # the stairways
                zz, m = z - 0.22, PAVE
            else:
                zz, m = z, seat
            if not full and random.Random(mats_seed + k * 97 + i // 3).random() < 0.62:
                continue
            wid = 0.35 if k == int((th["r1"] - th["r0"]) / step * 0.55) else 0.0    # the walkway half way up
            top_ = zz - wid
            ring = lambda zz_, rr: [c + pol(rr, a) + V((0, 0, zz_)) for a in (a0, a1)]
            A, Bq = ring(top_, r), ring(top_, r + step)
            loft(b, [[c + pol(r, a0) + V((0, 0, z0 - 1.5)), c + pol(r + step + 0.02, a0) + V((0, 0, z0 - 1.5)), c + pol(r + step + 0.02, a1) + V((0, 0, z0 - 1.5)), c + pol(r, a1) + V((0, 0, z0 - 1.5))],
                     [A[0], Bq[0], Bq[1], A[1]]], m)
        r += step
        k += 1
    lathe(b, [(0.1, z0 + 0.12), (th["r0"] - 0.1, z0 + 0.1), (th["r0"], z0 - 1.5)], c.x, c.y, n=48, mat=PAVE, smooth=False)
    for i in range(-7, 8):                                                  # the chequered orchestra
        for j in range(-7, 8):
            if (i + j) % 2 == 0 and math.hypot(i, j) * 1.4 < th["r0"] - 1.2:
                box(b, c.x + i * 1.4 - 0.7, c.y + j * 1.4 - 0.7, c.x + i * 1.4 + 0.7, c.y + j * 1.4 + 0.7, z0, z0 + 0.145, STONE)
    done(name, b, M)
    return z0


def arched_wall(bm, o, t, n, length, z0, heights, bay, thick, m, floors):
    """A wall with rows of round-headed openings. heights(s) gives the ruin's height at s metres along it.
    floors: (sill, spring, width) above z0 for each row."""
    nb = max(1, int(length / bay))
    bay = length / nb

    def piece(s0, s1, a, b_):
        if b_ - a > 0.05 and s1 - s0 > 0.02:
            ob(bm, o, t, n, s0, -thick / 2, s1, thick / 2, a, b_, m if rnd.random() < 0.8 else HONEY)
    for i in range(nb):
        s0, mid = i * bay, (i + 0.5) * bay
        H = z0 + heights(mid)
        z = z0
        for sill, spring, w in floors:
            zs, zsp, r = z0 + sill, z0 + spring, w / 2
            if zsp + r + 0.5 > H:
                break
            piece(s0, s0 + bay, z, zs)
            piece(s0, mid - r, zs, zsp + r)
            piece(mid + r, s0 + bay, zs, zsp + r)
            for k in range(5):                                           # the arch head, stepped
                a0, a1 = math.pi * k / 5, math.pi * (k + 1) / 5
                xa, xb = mid - r * math.cos(a0), mid - r * math.cos(a1)
                y = zsp + r * min(math.sin(a0), math.sin(a1)) + r * 0.12
                piece(xa, xb, min(y, zsp + r), zsp + r)
            ob(bm, o, t, n, mid - r, -thick / 2 + 0.25, mid + r, -thick / 2 + 0.35, zs, zs + 0.1, DARK)
            z = zsp + r
        piece(s0, s0 + bay, z, H)
        if rnd.random() < 0.6:
            piece(s0 + rnd.uniform(0, bay * 0.4), s0 + bay * rnd.uniform(0.6, 1.0), H - 0.01, H + rnd.uniform(0.3, 1.1))


def slope():
    zo = theatre(ODEON, "ac_odeon_seats", PAVE, 99, 11)
    zd = theatre(DION, "ac_dionysus_seats", PALE, 24, 23)
    b = bmesh.new()
    c = V((ODEON["c"][0], ODEON["c"][1], 0))
    up = pol(1, ODEON["up"])
    t = V((up.y, -up.x, 0))                                  # along the stage wall, west to east
    o = c - up * 12.0 - t * 40.0
    tall = lambda s: lerp([(0, 23), (9, 24), (12, 17), (22, 13.5), (40, 14.5), (60, 13), (66, 18), (72, 22), (80, 15)], s)
    arched_wall(b, o, t, up, 80.0, zo - 1.0, tall, 4.4, 2.6, ODE, ((1.6, 4.2, 2.3), (7.6, 9.8, 2.5), (13.6, 15.6, 2.4), (18.6, 20.2, 2.0)))
    for s, h in ((2.0, 20), (78.0, 17)):                      # the side walls running back to the seats
        p = o + t * s
        arched_wall(b, p, up, t, 11.0, zo - 1.0, lambda q: h - q * 0.4, 3.6, 2.2, ODE, ((1.0, 3.6, 1.8), (7.0, 9.4, 1.8)))
    ob(b, o, t, up, 10, 1.4, 70, 6.5, zo - 1.5, zo + 1.2, STONE)
    done("ac_odeon_wall", b, M)
    b = bmesh.new()                                           # the low remains of the stage of Dionysus
    c = V((DION["c"][0], DION["c"][1], 0))
    up = pol(1, DION["up"])
    t = V((up.y, -up.x, 0))
    for d, a0, a1, h in ((-6, -24, 24, 1.6), (-12, -30, 10, 1.0), (-17, -16, 28, 1.3), (-9.5, -28, -20, 2.2)):
        x = a0
        while x < a1:
            e = min(a1, x + rnd.uniform(1.5, 4))
            ob(b, c + up * d, t, up, x, -0.6, e - 0.15, 0.6, zd - 1.5, zd + h * rnd.uniform(0.4, 1.0), rnd.choice((STONE, CREAM, HONEY)), 0.08)
            x = e
    done("ac_dionysus_stage", b, M)
    # ---- the long row of arches of the stoa of Eumenes between the two theatres
    b = bmesh.new()
    a, e = V((-134.0, -97.0, 0)), V((14.0, -114.0, 0))
    t = (e - a).normalized()
    n = V((-t.y, t.x, 0))
    L = (e - a).length
    k = int(L / 7.4)
    for i in range(k):
        p = a + t * (i * L / k)
        z = min(pf.gz(p.x, p.y), pf.gz(p.x + t.x * 7, p.y + t.y * 7))
        arched_wall(b, p, t, n, L / k, z - 1.0, lambda s: 7.2 - (i % 5 == 3) * 2.5, L / k, 2.0, ODE, ((1.0, 3.6, 4.6),))
    done("ac_stoa", b, M)


# ---------------------------------------------------------------- flag, floodlights, fences
def greek_flag():
    """The flag on the east bastion. The picture is drawn here: nine stripes and the cross."""
    w, h = 270, 180
    blue, white = (0.051, 0.369, 0.686, 1.0), (1.0, 1.0, 1.0, 1.0)
    img = bpy.data.images.new("gr_flag", w, h, alpha=True)
    px = []
    for row in range(h):
        y = h - 1 - row
        for x in range(w):
            stripe = y * 9 // h
            if x < 100 and y < 100:
                c = white if 40 <= x < 60 or 40 <= y < 60 else blue
            else:
                c = blue if stripe % 2 == 0 else white
            px += c
    img.pixels = px
    path = os.path.join(pf.PROJECT, "assets", "flag_gr.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()
    return "assets/flag_gr.png"


def extras():
    b = bmesh.new()
    x, y = 131.0, 12.0
    z = zp(x, y)
    for k, r in enumerate((4.2, 3.4)):
        lathe(b, [(r, z - 0.3 + k * 0.5), (r, z + 0.3 + k * 0.5), (0.1, z + 0.32 + k * 0.5)], x, y, n=20, mat=PAVE, smooth=False)
    prism(b, (x, y, z), (x, y, z + 11.0), 0.14, 0.09, n=8, mat=STEEL, cap=True)
    done("ac_flagpole", b, M)
    pf.flag((x, y, z + 8.2), (x, y, z + 10.9), 4.2, greek_flag(), sag=0.1, name="greek_flag")
    b = bmesh.new()
    for u in range(-36, 37, 9):                                    # floodlights along the temple, and rope posts
        for v in (-21.5, 21.5):
            p = T(u, v)
            z = zp(p.x, p.y)
            pf.beam(b, V((p.x, p.y, z)), V((p.x, p.y, z + 0.7)), 0.12, mat=STEEL)
            tb(b, u - 0.3, v - 0.2, u + 0.3, v + 0.2, z + 0.65, z + 1.0, NEW)
    ring = [T(u, -20.0) for u in range(-40, 41, 4)] + [T(40, v) for v in range(-16, 21, 4)] + [T(u, 20.0) for u in range(36, -41, -4)] + [T(-40, v) for v in range(16, -17, -4)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        z, z2 = zp(p.x, p.y), zp(q.x, q.y)
        pf.beam(b, V((p.x, p.y, z - 0.1)), V((p.x, p.y, z + 1.0)), 0.08, mat=PALE)
        pf.beam(b, V((p.x, p.y, z + 0.9)), V((q.x, q.y, z2 + 0.9)), 0.04, mat=PALE)
    done("ac_fittings", b, M)


def outward():
    """Closed blocks built in a mirrored frame come out inside out. Turn their faces back; open skins are left alone."""
    for obj in pf.bpy.data.objects:
        if obj.type != "MESH" or not obj.name.startswith(("ac_", "pt_")):
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        seen = set()
        for first in bm.faces:
            if first in seen:
                continue
            part, todo, closed = [], [first], True
            seen.add(first)
            while todo:
                f = todo.pop()
                part.append(f)
                for e in f.edges:
                    closed = closed and len(e.link_faces) == 2
                    for g in e.link_faces:
                        if g not in seen:
                            seen.add(g)
                            todo.append(g)
            if closed:
                bmesh.ops.recalc_face_normals(bm, faces=part)
        bm.to_mesh(obj.data)
        bm.free()


def build(mp):
    materials()
    PATHS.clear()
    for r in mp.roads:
        if r["k"] in ("footway", "path", "pedestrian", "steps"):
            for a, bb in zip(r["p"], r["p"][1:]):
                if -170 < a[0] < 150 and -55 < a[1] < 95 and math.dist(a, bb) > 0.05:
                    PATHS.append((tuple(a), tuple(bb)))
    temple()
    rock(mp)
    erechtheion()
    propylaea()
    slope()
    extras()
    outward()
    return {"height": 19.0, "measures": {"columns_outer": 46.0, "column_height_m": ZC - ZS, "stylobate_length_m": 2 * HU, "stylobate_width_m": 2 * HV,
                                         "height_to_cornice_m": ZK - ZS, "columns_front": len(VS), "columns_side": len(US)}}
