"""Hawa Mahal, Jaipur (1799), after the photos in refs/: the five-storey front to the bazaar, the two towers, the side
ranges, and the plain cream rear with its courtyards and ramp. Sizes were measured off a square-on photo of 2022.
Local frame: +x to the right of someone facing the front (north-north-east), +y back into the palace, z up."""
import json, math, os, random, sys
from mathutils import Vector as V, Matrix
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shape import Mesh, Face, arch, holed_wall, lattice

CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "place.json")))["landmark"]
BEAR, AT = float(CFG["bearing"]), CFG["centre"]
MATRIX = Matrix.Translation((AT[0], AT[1], 0.0)) @ Matrix.Rotation(-math.radians(BEAR), 4, "Z")
H = 18.7
PX = 0.015622                       # metres a pixel of the reference photo
X = lambda px: (px - 955) * PX


def world(x, y, z=0.0):
    p = MATRIX @ V((x, y, z))
    return (p.x, p.y, p.z)


KEEP_OUT = [world(x, y)[:2] + (r,) for x, y, r in ((0, -7, 13), (-22, -6, 12), (22, -6, 12), (0, 12, 18), (0, 30, 19), (0, 47, 21), (-29, 5, 9), (29, 5, 9), (-14, -33, 13), (9, -33, 12))]
MEASURES = {"front_width": 23.98, "storeys": 5}

PINK, DEEP, WHITE, LATT, DARK, SHUT, GOLD, CREAM, STONE, REAR, RED, AWN, GLASS, PAVE = range(14)


def materials():
    glow = (1.0, 0.62, 0.28)                 # the front is floodlit warm after dark

    def m(name, rgb, rough=0.88, metal=0.0, col=None, k=0.0):
        mm = pf.simple_mat(name, rgb, rough, metal)
        if k:
            if pf.tod() == "night":
                pf.add_emission(mm, col or glow, k)
            pf.viewer_emission(mm, col or glow, k)
        return mm
    return [m("hm_pink", (0.47, 0.115, 0.050), col=(1.0, 0.40, 0.12), k=0.17), m("hm_deep", (0.32, 0.070, 0.032), col=(1.0, 0.35, 0.10), k=0.06), m("hm_white", (0.80, 0.72, 0.60), 0.8, col=(1.0, 0.72, 0.34), k=0.30),
            m("hm_lattice", (0.70, 0.48, 0.34), col=(1.0, 0.60, 0.22), k=0.12), m("hm_dark", (0.030, 0.018, 0.014), 0.7, col=(1.0, 0.62, 0.22), k=0.9), m("hm_shutter", (0.012, 0.17, 0.10), 0.6),
            m("hm_gold", (0.78, 0.47, 0.10), 0.32, 0.7, k=0.25), m("hm_cream", (0.72, 0.47, 0.20), k=0.05), m("hm_stone", (0.62, 0.45, 0.31), k=0.05),
            m("hm_rear", (0.48, 0.14, 0.07), k=0.04), m("hm_red", (0.42, 0.025, 0.018), 0.7), m("hm_awning", (0.80, 0.74, 0.62), 0.8),
            m("hm_glass", (0.05, 0.07, 0.16), 0.25, col=(1.0, 0.6, 0.25), k=0.3), m("hm_paving", (0.40, 0.30, 0.22))]


def scallop(f, u0, u1, z, h, m, d, step=0.16):
    n = max(1, round((u1 - u0) / step))
    s = (u1 - u0) / n
    for i in range(n):
        a = u0 + i * s
        f.poly([(a, z), (a + s / 2, z - h), (a + s, z)], m, d)


def motif(f, u, z, s, d=0.03):
    """The white four-leaf ornament of the dado panels."""
    for du, dz, a, b in ((0, 0, 0.35, 0.35), (-1.05, 0, 0.6, 0.28), (1.05, 0, 0.6, 0.28), (0, 0.72, 0.22, 0.32), (0, -0.72, 0.22, 0.32)):
        cu, cz = u + du * s, z + dz * s
        f.poly([(cu - a * s, cz), (cu, cz - b * s), (cu + a * s, cz), (cu, cz + b * s)], WHITE, d)


def bay_face(f, half, z0, ze, centre, detail=True):
    """One side of a projecting bay: panelled base, cusped window with its screen, a small green shutter."""
    dado = min(0.42, (ze - z0) * 0.25)
    f.rect(-half, half, z0, z0 + dado, PINK)
    f.frame(-half + 0.06, half - 0.06, z0 + 0.06, z0 + dado - 0.05, 0.05, WHITE)
    if half > 0.26:
        motif(f, 0.0, z0 + dado / 2, min(0.085, half * 0.17))
    ow = half * 2 - max(0.16, half * 0.34)
    zb, zt = z0 + dado + 0.06, ze - 0.07
    zs = zb + (zt - zb) * 0.70
    op = arch(ow, zb, zs, zt, 5)
    holed_wall(f, -half, half, z0 + dado, ze, op, PINK, DEEP)
    f.path(op, 0.065, WHITE, 0.025)
    f.rect(-ow / 2, ow / 2, zb, zt, DARK, -0.30)
    sw = min(0.44, ow * 0.46) if centre else min(0.22, ow * 0.5)
    sh = sw * 1.35
    lattice(f, op, LATT, 0.14 if ow > 0.7 else 0.115, 0.036, -0.07, (-sw / 2 - 0.05, sw / 2 + 0.05, zb + sh + 0.1))
    sp = arch(sw, zb + 0.04, zb + sh * 0.72, zb + sh, 0, 8)
    f.poly(sp, SHUT, -0.05)
    f.path(sp, 0.055, WHITE, -0.035)
    f.line((0, zb + 0.05), (0, zb + sh * 0.95), 0.025, DARK, -0.04)
    if detail:
        for s in (-1, 1):
            f.line((s * (half - 0.035), z0 + dado), (s * (half - 0.035), ze), 0.05, WHITE)
        f.line((-half, z0 + dado), (half, z0 + dado), 0.05, WHITE)


def bay(g, cx, y, side, half, depth, zc, z0, ze, zt, large, corbel=True, finial=0.62):
    """A projecting jharokha: three sides of windows on a moulded bracket, curved roofs, domes and gilt pinnacles.
    side -1 faces the street, +1 the courtyard."""
    P = lambda u, d: (cx - side * u, y + side * d)
    plan = [(-half, 0.0), (-half * 0.56, depth), (half * 0.56, depth), (half, 0.0)]
    ring = lambda k, z: [V((*P(u * (1 + (k - 1) * 0.6), d * k), z)) for u, d in plan]
    centre = P(0.0, -0.1)
    if corbel:                                    # the swelling bracket under the bay, ringed with white lines
        h = z0 - zc
        prof = [(0.34, 0.0), (0.46, 0.07), (0.74, 0.14), (0.80, 0.27), (0.62, 0.37), (0.62, 0.50), (0.92, 0.62), (1.10, 0.74), (1.06, 0.88), (1.16, 0.94), (1.04, 1.0)]
        g.rings([ring(k, zc + h * t) for k, t in prof], PINK, centre, False, False)
        for k, t in ((0.82, 0.27), (1.12, 0.74), (1.18, 0.94)):
            g.rings([ring(k, zc + h * t - 0.022), ring(k + 0.012, zc + h * t + 0.022)], WHITE, centre, False, False)
    g.poly([ring(1.04, z0)[i] for i in range(4)], PINK, (0, 0, 1))
    faces = []
    for (u0, d0), (u1, d1) in zip(plan, plan[1:]):
        a, b = P(u0, d0), P(u1, d1)
        f = Face(g, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, b[0] - a[0], b[1] - a[1])
        faces.append((f, math.hypot(b[0] - a[0], b[1] - a[1]) / 2))
    for i, (f, hl) in enumerate(faces):
        bay_face(f, hl, z0, ze, i == 1)
    for a, b in zip(ring(1.0, z0)[1:3], ring(1.0, ze)[1:3]):                               # slim corner shafts
        pf_post = V((a.x - centre[0], a.y - centre[1], 0)).normalized() * 0.025
        g.lathe(a.x + pf_post.x, a.y + pf_post.y, [(0.045, z0), (0.045, ze)], WHITE, 4)
    # the eave: a thin sloping stone shade
    g.rings([ring(1.02, ze - 0.04), ring(1.17, ze + 0.0), ring(1.17, ze + 0.07), ring(1.02, ze + 0.2)], PINK, centre, False, False)
    g.rings([ring(1.175, ze + 0.005), ring(1.175, ze + 0.06)], WHITE, centre, False, False)
    # a bowed (bangaldar) roof over every side, drooping at its ends
    for i, (f, hl) in enumerate(faces):
        w, rise = hl * 1.12, (0.46 if large else 0.30) if i == 1 else (0.24 if large else 0.18)
        z = lambda u: ze + 0.06 + rise * max(0.0, 1 - (u / w) ** 2) ** 0.7
        us = [-w + 2 * w * k / 10 for k in range(11)]
        for a, b in zip(us, us[1:]):
            f.poly([(a, ze + 0.05), (b, ze + 0.05), (b, z(b)), (a, z(a))], PINK, 0.06)
            g.poly([f.at(a, z(a) + 0.07, 0.20), f.at(b, z(b) + 0.07, 0.20), f.at(b, z(b) + 0.16, -0.18), f.at(a, z(a) + 0.16, -0.18)], PINK, f.n + V((0, 0, 1.4)), True)
            f.poly([(a, z(a) - 0.035), (b, z(b) - 0.035), (b, z(b) + 0.03), (a, z(a) + 0.03)], WHITE, 0.205)
            f.poly([(a, z(a) + 0.03), (b, z(b) + 0.03), (b, z(b) + 0.09), (a, z(a) + 0.09)], PINK, 0.20)
    # domes
    t = (1, 0)
    base = ze + (0.42 if large else 0.28)
    hh = zt - base
    if large:
        g.dome(*P(0, depth * 0.45), base, min(half * 0.62, 0.74), hh, PINK, 14, t, 0.78, WHITE)
        for s in (-1, 1):
            g.dome(*P(s * half * 0.68, depth * 0.42), base - 0.12, half * 0.34, hh * 0.68, PINK, 10, t, 0.9, WHITE)
            g.finial(*P(s * half * 0.68, depth * 0.42), base - 0.12 + hh * 0.66, finial * 0.75, GOLD)
            g.finial(*P(s * half * 0.30, depth * 0.62), base + hh * 0.86, finial * 0.6, GOLD)
    else:
        g.dome(*P(0, depth * 0.44), base, half * 0.86, hh, PINK, 12, t, 0.78, WHITE)
    g.finial(*P(0, depth * 0.44), zt - 0.04, finial, GOLD)


# ---- the five storeys: (photo column, large?) of every bay -----------------------------------------------------------
S, L, C = 0, 1, 2
FLOORS = [
    (4.20, 4.90, 6.50, 7.55, [228, 345, 465, 570, 697, 828, 960, 1090, 1222, 1350, 1450, 1567, 1685]),
    (7.65, 8.45, 10.15, 11.25, [240, 355, 470, 575, 700, 830, 960, 1085, 1217, 1340, 1440, 1555, 1670]),
    (11.20, 11.95, 13.65, 14.80, [255, 368, 485, 580, 708, 835, 960, 1083, 1210, 1333, 1425, 1545, 1655]),
]
KINDS = [S, L, S, S, L, S, C, S, L, S, S, L, S]
HALF = {S: 0.66, L: 1.12, C: 1.24}
DEPTH = {S: 0.72, L: 0.95, C: 1.02}
TOP = [(578, S, 15.55, 16.5), (700, L, 16.2, 17.45), (830, S, 16.45, 17.65), (958, C, 16.65, 18.15), (1085, S, 16.45, 17.65), (1210, L, 16.2, 17.45), (1330, S, 15.55, 16.5)]
BODY = [(0.0, 7.55, -11.95, 12.03, 9.0), (7.55, 11.15, -11.7, 11.8, 7.0), (11.15, 14.88, -11.5, 11.45, 3.4)]


def front_wall(g):
    """The screen the bays hang on, with its bands, small windows and white panelling."""
    for z0, z1, x0, x1, d in BODY:
        g.box(x0, 0.0, x1, d, z0, z1, PINK)
        g.box(x0 + 0.05, 0.05, x1 - 0.05, d - 0.05, z1 - 0.02, z1 + 0.12, STONE)
    front = Face(g, 0.0, 0.0, 1, 0)
    for z0, z1, x0, x1, d in BODY:
        front.box(x0 - 0.05, x1 + 0.05, z1 - 0.14, z1 + 0.04, 0.0, 0.2, PINK)
        front.rect(x0, x1, z1 - 0.06, z1 - 0.01, WHITE, 0.215)
        scallop(front, x0, x1, z1 - 0.14, 0.09, WHITE, 0.205)
    rnd = random.Random(3)
    for k, (zc, z0, ze, zt, cols) in enumerate(FLOORS):
        xs = [X(c) for c in cols]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            l, r = a + HALF[KINDS[i]], b - HALF[KINDS[i + 1]]
            if r - l > 0.22:
                u = (l + r) / 2
                w = min(0.52, r - l - 0.08)
                front.frame(u - w / 2, u + w / 2, z0 + 0.05, z0 + 0.55, 0.035, WHITE)
                front.frame(u - w / 2, u + w / 2, z0 + 0.68, ze - 0.1, 0.035, WHITE)
                q = min(0.26, w * 0.7)
                front.rect(u - q / 2, u + q / 2, z0 + 0.95, z0 + 0.95 + q, DARK, 0.015)
                front.frame(u - q / 2, u + q / 2, z0 + 0.95, z0 + 0.95 + q, 0.04, WHITE, 0.03)
                front.line((u, z0 + 0.95), (u, z0 + 0.95 + q), 0.03, LATT, 0.035)
                front.line((u - q / 2, z0 + 0.95 + q / 2), (u + q / 2, z0 + 0.95 + q / 2), 0.03, LATT, 0.035)
            else:
                front.line(((l + r) / 2, zc + 0.3), ((l + r) / 2, ze), 0.03, WHITE)
        for end, s in ((xs[0] - HALF[S], -1), (xs[-1] + HALF[S], 1)):
            front.line((end + s * 0.07, z0), (end + s * 0.07, ze), 0.06, WHITE)


def ground_storey(g):
    """The lowest storey: shallow blind niches, little domed hoods, a carved plinth."""
    f = Face(g, 0.0, 0.0, 1, 0)
    cols = FLOORS[0][4]
    for i, c in enumerate(cols):
        u, k = X(c), KINDS[i]
        if k == S:
            P = [(u - 0.62, 0.0), (u - 0.36, -0.34), (u + 0.36, -0.34), (u + 0.62, 0.0)]
            for (ax, ay), (bx, by) in zip(P, P[1:]):
                ff = Face(g, (ax + bx) / 2, (ay + by) / 2, bx - ax, by - ay)
                hl = math.hypot(bx - ax, by - ay) / 2
                ff.rect(-hl, hl, 0.85, 2.85, PINK)
                ff.frame(-hl + 0.05, hl - 0.05, 0.92, 1.35, 0.04, WHITE)
                op = arch(hl * 1.45, 1.46, 2.25, 2.68, 3, 10)
                ff.poly(op, DEEP, 0.012)
                ff.path(op, 0.05, WHITE, 0.025)
                ff.line((-hl, 2.8), (hl, 2.8), 0.07, WHITE)
            g.prism([(p[0], p[1]) for p in P], 2.84, 2.98, PINK)
            g.prism([(u - 0.72, 0.0), (u - 0.42, -0.42), (u + 0.42, -0.42), (u + 0.72, 0.0)], 2.98, 3.06, WHITE)
            g.dome(u, -0.08, 3.06, 0.5, 0.55, PINK, 10, (1, 0), 0.7, WHITE)
            g.finial(u, -0.08, 3.58, 0.34, WHITE)
        else:
            w = HALF[k] * 1.9
            f.box(u - w / 2 - 0.1, u + w / 2 + 0.1, 0.85, 3.65, 0.0, 0.14, PINK)
            op = arch(w - 0.2, 0.95, 2.65, 3.5, 7, 22)
            f.poly(op, DEEP, 0.15)
            f.path(op, 0.08, WHITE, 0.17)
            f.path(arch(w + 0.08, 0.95, 2.70, 3.72, 0, 16)[1:-1], 0.06, WHITE, 0.17)
            inner = arch(w * 0.62, 0.95, 2.25, 2.85, 5, 14)
            f.poly(inner, PINK, 0.16)
            f.path(inner, 0.05, WHITE, 0.175)
            for du, z, q in ((0, 2.0, 0.36), (-0.32, 1.45, 0.24), (0.32, 1.45, 0.24)):
                f.rect(u * 0 + du - q / 2 + u, u + du + q / 2, z, z + q, DARK, 0.17)
                f.frame(u + du - q / 2, u + du + q / 2, z, z + q, 0.045, WHITE, 0.185)
            f.frame(u - w * 0.36, u + w * 0.36, 1.02, 1.33, 0.04, WHITE, 0.185)
    for a, b in zip(cols, cols[1:]):                       # pilaster lines between the niches
        u = X((a + b) / 2)
        f.line((u, 0.9), (u, 3.75), 0.05, WHITE)
    # the carved plinth
    f.box(-11.97, 12.05, 0.0, 0.85, 0.0, 0.34, DEEP)
    f.rect(-11.97, 12.05, 0.78, 0.85, WHITE, 0.35)
    f.rect(-11.97, 12.05, 0.10, 0.15, WHITE, 0.35)
    scallop(f, -11.97, 12.05, 0.78, 0.13, WHITE, 0.352, 0.22)
    u = -11.7
    while u < 11.8:
        for s in (-1, 1):
            f.poly([(u + s * 0.04, 0.24), (u + s * 0.2, 0.40), (u + s * 0.16, 0.56), (u + s * 0.05, 0.46)], WHITE, 0.353)
        f.poly([(u - 0.04, 0.22), (u + 0.04, 0.22), (u, 0.6)], WHITE, 0.353)
        u += 0.55
    for c in cols:
        f.box(X(c) - 0.3, X(c) + 0.3, 0.0, 0.72, 0.34, 0.46, PINK)
    # the broad eave over the ground storey
    f.box(-12.1, 12.2, 3.96, 4.08, 0.0, 0.55, PINK)
    f.rect(-12.1, 12.2, 3.98, 4.02, WHITE, 0.56)
    f.box(-12.0, 12.1, 3.8, 3.96, 0.0, 0.24, PINK)
    scallop(f, -12.0, 12.1, 3.82, 0.1, WHITE, 0.25)


def crown(g):
    """The fifth storey: one room deep, stepping up to the middle, thick with domes and gilt pinnacles."""
    for x0, x1, top in ((-8.5, 8.55, 15.6), (-6.4, 6.45, 16.35), (-3.6, 3.65, 16.95)):
        g.box(x0, 0.0, x1, 3.0, 14.9, top, PINK)
    f = Face(g, 0.0, 0.0, 1, 0)
    for x0, x1, top in ((-8.5, 8.55, 15.6), (-6.4, 6.45, 16.35), (-3.6, 3.65, 16.95)):
        f.rect(x0, x1, top - 0.08, top - 0.02, WHITE, 0.015)
        scallop(f, x0, x1, top - 0.08, 0.08, WHITE, 0.014)
    for c, k, ze, zt in TOP:
        bay(g, X(c), 0.0, -1, HALF[k] * (0.98 if k != S else 0.9), DEPTH[k] * 0.85, 14.88, 15.08, ze, zt, k != S, False, 0.6)
    for c, top in ((625, 16.55), (780, 17.45), (878, 17.65), (1038, 17.65), (1135, 17.45), (1290, 16.55)):      # the slim turrets between
        u = X(c)
        g.lathe(u, -0.08, [(0.30, 14.9), (0.30, 15.1), (0.22, 15.18), (0.22, top - 0.9), (0.31, top - 0.82), (0.31, top - 0.68), (0.22, top - 0.64)], PINK, 8, False)
        for z in (15.14, top - 0.75):
            g.lathe(u, -0.08, [(0.325, z), (0.325, z + 0.05)], WHITE, 8, False)
        g.dome(u, -0.08, top - 0.64, 0.30, 0.52, PINK, 10, (1, 0), 1.0, WHITE)
        g.finial(u, -0.08, top - 0.15, 0.55, GOLD)
        for a in range(6):
            ang = math.radians(180 + 36 * a)
            g.lathe(u + 0.222 * math.cos(ang), -0.08 + 0.222 * math.sin(ang), [(0.018, 15.25), (0.018, top - 0.92)], WHITE, 4)
    for c, z in ((490, 14.9), (440, 14.9), (1420, 14.9), (1468, 14.9)):                                     # the low steps at each end
        u = X(c)
        big = c in (490, 1420)
        zt = 16.35 if big else 15.75
        g.lathe(u, -0.05, [(0.36 if big else 0.28, z), (0.34 if big else 0.26, zt - 0.6)], PINK, 8, False)
        g.dome(u, -0.05, zt - 0.6, 0.38 if big else 0.3, 0.55, PINK, 10, (1, 0), 1.0, WHITE)
        g.finial(u, -0.05, zt - 0.1, 0.45, GOLD)
    for s in (-1, 1):                                                                                       # pinnacles along the crown
        for x, z in ((1.55, 17.25), (2.75, 17.1), (4.4, 16.75), (5.4, 16.7), (7.2, 16.2), (8.2, 15.6)):
            g.lathe(s * x, 0.15, [(0.13, z - 0.9), (0.11, z)], PINK, 6, False)
            g.dome(s * x, 0.15, z, 0.17, 0.25, PINK, 8)
            g.finial(s * x, 0.15, z + 0.22, 0.45, GOLD)
    g.finial(0.0, -0.4, H - 0.72, 0.72, GOLD)
    for x in (-6.0, -3.0, 0.0, 3.0, 6.0):                                                                   # roof domes behind
        g.dome(x, 2.0, 15.6 if abs(x) > 3.6 else 16.9, 0.75, 0.75, PINK, 10)
        g.finial(x, 2.0, (15.6 if abs(x) > 3.6 else 16.9) + 0.72, 0.5, GOLD)


def jali_wall(f, u, z, w, h, frame=PINK):
    """A small screened window set in a wall: sunk panel, lattice, white surround."""
    op = arch(w, z, z + h * 0.74, z + h, 5, 12)
    f.poly(op, DARK, 0.012)
    lattice(f, [(p, q) for p, q in op], LATT, 0.16, 0.04, 0.025)
    f.path(op, 0.07, WHITE, 0.035)
    f.frame(u - w / 2, u + w / 2, z, z + h, 0.0, WHITE) if False else None


def side_range(g, x0, x1):
    """The two-storey ranges either side: shops under striped shades, screened windows, a row of little roofs."""
    y = 0.35
    g.box(x0, y, x1, y + 6.0, 0.0, 6.9, PINK)
    g.box(x0, y + 0.1, x1, y + 5.9, 6.9, 7.0, STONE)
    n = int((x1 - x0) / 2.5)
    s = (x1 - x0) / n
    f0 = Face(g, 0.0, y, 1, 0)
    for i in range(n):
        u = x0 + s * (i + 0.5)
        ff = Face(g, u, y, 1, 0)
        ff.rect(-s / 2 + 0.22, s / 2 - 0.22, 0.25, 2.55, DARK, 0.012)
        for k in range(5):                                  # goods hung in the shop mouth
            ff.rect(-0.8 + k * 0.34, -0.55 + k * 0.34, 1.0 + 0.25 * (k % 2), 2.35, (RED, CREAM, SHUT, LATT, GLASS)[(i + k) % 5], 0.03)
        for k in range(10):                                 # the red and white shade
            a, b = -s / 2 + k * s / 10, -s / 2 + (k + 1) * s / 10
            m = RED if k % 2 else AWN
            g.poly([ff.at(a, 3.05, 0.05), ff.at(b, 3.05, 0.05), ff.at(b, 2.55, 1.35), ff.at(a, 2.55, 1.35)], m, (0, -1, 2))
            ff.poly([(a, 2.55), (b, 2.55), ((a + b) / 2, 2.36)], m, 1.35)
        for k in (-0.72, 0.0, 0.72):                        # stone brackets
            g.poly([ff.at(k - 0.06, 3.15, 0.0), ff.at(k - 0.06, 3.65, 0.0), ff.at(k - 0.06, 3.65, 0.42)], PINK, -ff.t)
            g.poly([ff.at(k + 0.06, 3.15, 0.0), ff.at(k + 0.06, 3.65, 0.0), ff.at(k + 0.06, 3.65, 0.42)], PINK, ff.t)
            g.poly([ff.at(k - 0.06, 3.15, 0.0), ff.at(k + 0.06, 3.15, 0.0), ff.at(k + 0.06, 3.65, 0.42), ff.at(k - 0.06, 3.65, 0.42)], PINK, (0, -1, -1))
        ff.frame(-s / 2 + 0.12, s / 2 - 0.12, 4.15, 6.3, 0.05, WHITE)
        op = arch(1.5, 4.3, 5.6, 6.18, 5, 14)
        ff.poly(op, DARK, 0.012)
        lattice(ff, op, LATT, 0.17, 0.045, 0.028, (-0.3, 0.3, 5.15))
        ff.path(op, 0.08, WHITE, 0.04)
        sp = arch(0.36, 4.5, 4.85, 5.02, 0, 8)
        ff.poly(sp, SHUT, 0.04)
        ff.path(sp, 0.06, WHITE, 0.055)
        ff.box(-s / 2 + 0.1, s / 2 - 0.1, 6.65, 6.8, 0.0, 0.3, PINK)
        g.box(u - 0.9, y - 0.05, u + 0.9, y + 0.45, 7.0, 7.55, PINK)
        for k, (ww, zz) in enumerate(((2.15, 7.55), (1.7, 7.68), (1.0, 7.8))):
            g.box(u - ww / 2, y - 0.2 + 0.08 * k, u + ww / 2, y + 0.6 - 0.08 * k, zz, zz + 0.13, PINK)
        ff.rect(-1.07, 1.07, 7.57, 7.62, WHITE, 0.22)
        for k in (-0.6, 0.6):
            g.finial(u + k, y + 0.2, 7.9, 0.4, GOLD)
        f0.line((x0 + s * i, 3.9), (x0 + s * i, 6.9), 0.08, WHITE)
    for z in (3.72, 4.0, 6.5):
        f0.box(x0, x1, z, z + 0.09, 0.0, 0.16, PINK)
        f0.rect(x0, x1, z + 0.02, z + 0.06, WHITE, 0.17)
    scallop(f0, x0, x1, 3.72, 0.1, WHITE, 0.16)


def balustrade(g, x0, y0, x1, y1, z, h=1.0, m=STONE):
    """A pierced stone rail: posts, two rails, little arches between."""
    L = math.hypot(x1 - x0, y1 - y0)
    f = Face(g, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0)
    for d in (0.0, -0.1):
        side = f if d == 0.0 else Face(g, (x0 + x1) / 2 - f.n.x * 0.1, (y0 + y1) / 2 - f.n.y * 0.1, x0 - x1, y0 - y1)
        side.rect(-L / 2, L / 2, z, z + 0.14, m)
        side.rect(-L / 2, L / 2, z + h - 0.12, z + h, m)
        n = max(1, int(L / 0.42))
        for i in range(n + 1):
            u = -L / 2 + L * i / n
            side.rect(u - 0.06, u + 0.06, z, z + h, m, 0.004)
        for i in range(n):
            u = -L / 2 + L * (i + 0.5) / n
            w = L / n
            side.poly([(u - w / 2, z + h - 0.12), (u + w / 2, z + h - 0.12), (u + w / 2, z + h - 0.4), (u, z + h - 0.17), (u - w / 2, z + h - 0.4)], m)
    g.box(min(x0, x1) - 0.08, min(y0, y1) - 0.08, max(x0, x1) + 0.08, max(y0, y1) + 0.08, z - 0.05, z + 0.03, m)   # kerb the rail stands on
    g.box(min(x0, x1) - 0.08, min(y0, y1) - 0.08, max(x0, x1) + 0.08, max(y0, y1) + 0.08, z + h, z + h + 0.07, m)
    n = max(1, int(L / 2.2))
    for i in range(n + 1):
        x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        g.lathe(x - f.n.x * 0.05, y - f.n.y * 0.05, [(0.1, z), (0.1, z + h + 0.18), (0.14, z + h + 0.24), (0.01, z + h + 0.42)], m, 6)


def chhatri(g, cx, cy, z, r, h, m=PINK, dome_m=PINK, posts=8):
    for i in range(posts):
        a = 2 * math.pi * (i + 0.5) / posts
        x, y = cx + r * 0.82 * math.cos(a), cy + r * 0.82 * math.sin(a)
        g.lathe(x, y, [(0.11, z), (0.07, z + 0.15), (0.07, z + h * 0.75), (0.13, z + h)], m, 6)
    for i in range(posts):                                  # arches between the posts
        a, b = (2 * math.pi * (i + 0.5) / posts, 2 * math.pi * (i + 1.5) / posts)
        p, q = (cx + r * 0.82 * math.cos(a), cy + r * 0.82 * math.sin(a)), (cx + r * 0.82 * math.cos(b), cy + r * 0.82 * math.sin(b))
        f = Face(g, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, q[0] - p[0], q[1] - p[1])
        hl = math.hypot(q[0] - p[0], q[1] - p[1]) / 2
        holed_wall(f, -hl, hl, z + h * 0.72, z + h + 0.18, arch(hl * 1.8, z + h * 0.72, z + h * 0.75, z + h + 0.04, 3, 10), m)
    g.lathe(cx, cy, [(r * 0.9, z + h + 0.15), (r * 1.3, z + h + 0.18), (r * 0.95, z + h + 0.4), (r * 0.9, z + h + 0.55)], m, posts * 2, False)
    g.lathe(cx, cy, [(r * 1.31, z + h + 0.17), (r * 1.31, z + h + 0.23)], WHITE, posts * 2, False)
    g.dome(cx, cy, z + h + 0.55, r * 0.9, r * 0.85, dome_m, 16, (1, 0), 1.0, WHITE)
    g.finial(cx, cy, z + h + 0.55 + r * 0.83, 0.6, GOLD)


def tower(g, cx, cy, w, shaft, high=True):
    """A square stair tower with an open top room, a pierced rail and a domed kiosk."""
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - w / 2, cy + w / 2
    g.box(x0, y0, x1, y1, 0.0, shaft, PINK)
    sides = [Face(g, cx, y0, 1, 0), Face(g, x1, cy, 0, 1), Face(g, cx, y1, -1, 0), Face(g, x0, cy, 0, -1)]
    for f in sides:
        for z in range(3):
            for u in (-w * 0.22, w * 0.22):
                q, zz = 0.46, shaft - 2.4 - 2.2 * z
                f.rect(u - q / 2, u + q / 2, zz, zz + 0.6, LATT, 0.012)
                f.frame(u - q / 2, u + q / 2, zz, zz + 0.6, 0.07, WHITE)
                f.rect(u - 0.1, u + 0.1, zz + 0.18, zz + 0.42, DARK, 0.022)
        f.box(-w / 2 - 0.08, w / 2 + 0.08, shaft - 0.12, shaft + 0.06, 0.0, 0.18, PINK)
        f.rect(-w / 2, w / 2, shaft - 0.07, shaft - 0.01, WHITE, 0.19)
    top = shaft + 2.0
    inner = 0.28
    g.box(x0 + inner, y0 + inner, x1 - inner, y1 - inner, shaft, top, DARK)
    for f in sides:
        s = w / 3
        for i in (-1, 0, 1):
            ff = Face(g, f.o.x + f.t.x * i * s, f.o.y + f.t.y * i * s, f.t.x, f.t.y)
            holed_wall(ff, -s / 2, s / 2, shaft, top, arch(s - 0.22, shaft + 0.1, top - 0.6, top - 0.18, 0, 10), PINK, PINK, 0.25)
            ff.path(arch(s - 0.2, shaft + 0.1, top - 0.6, top - 0.17, 0, 10), 0.06, WHITE, 0.012)
            ff.rect(-s / 2 + 0.1, s / 2 - 0.1, shaft + 0.75, shaft + 0.83, STONE, -0.05)
        f.box(-w / 2 - 0.3, w / 2 + 0.3, top, top + 0.16, -0.1, 0.4, PINK)
    for a, b in (((x0 - 0.25, y0 - 0.25), (x1 + 0.25, y0 - 0.25)), ((x1 + 0.25, y0 - 0.25), (x1 + 0.25, y1 + 0.25)),
                 ((x1 + 0.25, y1 + 0.25), (x0 - 0.25, y1 + 0.25)), ((x0 - 0.25, y1 + 0.25), (x0 - 0.25, y0 - 0.25))):
        balustrade(g, a[0], a[1], b[0], b[1], top + 0.16, 0.85)
    chhatri(g, cx, cy, top + 0.16, w * 0.28, 1.05 if high else 0.85)


def rear(g):
    """The plain back: cream storeys with stained-glass arches and terraces, and the pink backs of the top rooms."""
    y3, y4 = 7.0, 3.4
    back3 = Face(g, 0.0, y3, -1, 0)
    back3.rect(-11.75, 11.75, 7.65, 11.05, CREAM, 0.02)
    back1 = Face(g, 0.0, 9.0, -1, 0)
    back1.rect(-11.98, 11.98, 0.0, 7.5, CREAM, 0.02)
    for face, z0, zt in ((back1, 4.1, 6.6), (back3, 7.75, 10.4), (back1, 0.15, 2.9)):
        for i in range(-2, 3):
            w = 2.1 if i == 0 else 1.75
            ff = Face(g, face.o.x + face.t.x * i * 2.35, face.o.y, face.t.x, face.t.y)
            op = arch(w, z0, zt - 0.75, zt, 7, 18)
            ff.poly(op, DARK, 0.03)
            if z0 > 1:
                for a in range(-2, 3):
                    for b in range(3):
                        q, zz = w / 5.6, zt - 0.95 + b * 0.24
                        if abs(a * q * 1.1) < w / 2 - q and zz < zt - 0.15 - abs(a) * 0.12:
                            ff.rect(a * q * 1.1 - q / 2, a * q * 1.1 + q / 2, zz, zz + 0.18, (GLASS, RED, SHUT)[(a + b + i) % 3], 0.045)
            ff.path(op, 0.09, WHITE, 0.06)
            ff.frame(-w / 2 - 0.12, w / 2 + 0.12, z0, zt + 0.12, 0.04, WHITE, 0.045)
        for s in (-1, 1):
            for u in (7.0, 8.7, 10.4):
                ff = Face(g, face.o.x + face.t.x * s * u, face.o.y, face.t.x, face.t.y)
                jali_wall(ff, 0.0, z0 + 0.5, 0.9, 1.35)
    for z, y in ((7.55, 10.1), (3.85, 10.1)):
        g.box(-11.98, 9.0, 11.98, y, z - 0.18, z, CREAM, True)
        balustrade(g, 11.98, y - 0.05, -11.98, y - 0.05, z)
    g.box(-11.98, 7.0, 11.98, 8.4, 7.55 - 0.18, 7.55, CREAM, True)
    balustrade(g, 11.9, 6.9, -11.9, 6.9, 11.27)
    # the pink backs of the fourth and fifth storeys: five bays each
    for c in (-4.9, -2.55, 0.0, 2.55, 4.9):
        big = c == 0.0
        bay(g, c, y4, 1, 1.15 if big else 0.95, 0.62, 11.2, 11.75, 13.6, 14.7, big, True, 0.45)
    for c in (-3.9, -1.95, 0.0, 1.95, 3.9):
        bay(g, c, 3.0, 1, 0.9 if c == 0 else 0.8, 0.55, 14.88, 15.08, 16.15, 16.95, c == 0, False, 0.45)
    back4 = Face(g, 0.0, y4, -1, 0)
    for s in (-1, 1):                                       # cream wings beside them, and the arched backs of the stepped ends
        back4.rect(min(s * 6.2, s * 11.4), max(s * 6.2, s * 11.4), 11.2, 14.8, CREAM, 0.02)
        for u in (7.0, 8.7, 10.4):
            ff = Face(g, -s * u, y4 + 0.03, -1, 0)
            jali_wall(ff, 0.0, 12.0, 0.9, 1.6)
        for u, zt in ((5.6, 16.0), (7.4, 15.75)):
            ff = Face(g, -s * u, 3.02, -1, 0)
            op = arch(1.0, 15.05, zt - 0.5, zt - 0.05, 5, 12)
            ff.poly(op, DARK, 0.02)
            ff.path(op, 0.08, WHITE, 0.035)
    for s in (-1, 1):                                       # the ends of the block
        f = Face(g, s * (12.04 if s > 0 else 11.96), 3.5, 0, s)
        for u in (-2.0, 0.0, 2.0):
            jali_wall(f, 0.0, 1.0, 0.9, 1.5) if u == 0 else None
            ff = Face(g, f.o.x, 3.5 + u, 0, s)
            jali_wall(ff, 0.0, 4.6, 0.9, 1.6)


def court_range(g, x0, y0, x1, y1, side_n, h=6.4, depth=3.2):
    """A two-storey cream range of the courtyards: arcade below, small arches above, a pierced parapet.
    From (x0, y0) to (x1, y1) along the courtyard face; side_n = the direction into the court."""
    L = math.hypot(x1 - x0, y1 - y0)
    tx, ty = (x1 - x0) / L, (y1 - y0) / L
    f = Face(g, (x0 + x1) / 2, (y0 + y1) / 2, tx, ty)
    if f.n.dot(V((side_n[0], side_n[1], 0))) < 0:
        f = Face(g, (x0 + x1) / 2, (y0 + y1) / 2, -tx, -ty)
    bx, by = -f.n.x * depth, -f.n.y * depth
    g.prism([(x0, y0), (x1, y1), (x1 + bx, y1 + by), (x0 + bx, y0 + by)], 0.0, h, CREAM)
    back = Face(g, f.o.x + bx, f.o.y + by, -f.t.x, -f.t.y)
    n = max(1, int(L / 2.3))
    s = L / n
    for face, windows in ((f, True), (back, False)):
        for i in range(n):
            u = -L / 2 + s * (i + 0.5)
            ff = Face(g, face.o.x + face.t.x * u, face.o.y + face.t.y * u, face.t.x, face.t.y)
            if windows:
                op = arch(s * 0.74, 0.1, 2.0, 2.75, 5, 12)
                ff.poly(op, DARK, 0.015)
                ff.path(op, 0.08, WHITE, 0.03)
            if h > 4.5:                                       # the second storey of arches
                up = arch(s * 0.7, 3.4, 4.35, 5.05, 5, 12) if windows else arch(s * 0.42, 3.9, 4.6, 5.0, 3, 10)
                ff.poly(up, DARK, 0.015)
                ff.path(up, 0.08, WHITE, 0.03)
                ff.frame(-s * 0.43, s * 0.43, 3.36, min(5.5, h - 0.1), 0.04, WHITE)
        face.box(-L / 2, L / 2, 3.15, 3.3, 0.0, 0.5, CREAM)
        face.rect(-L / 2, L / 2, 3.18, 3.24, WHITE, 0.51)
    for face in (f, back):                                    # a pierced rail on both edges of the roof terrace
        balustrade(g, face.at(-L / 2, 0, -0.1).x, face.at(-L / 2, 0, -0.1).y, face.at(L / 2, 0, -0.1).x, face.at(L / 2, 0, -0.1).y, h, 0.95, CREAM)


def pavilion(g, cx, cy, z):
    """The gate pavilion across the court, its five domes carved with leaves (refs/cc_04)."""
    g.box(cx - 4.6, cy - 1.6, cx + 4.6, cy + 1.6, 0.0, z, CREAM)
    f = Face(g, cx, cy - 1.6, 1, 0)
    op = arch(2.6, 0.1, 3.4, 4.6, 7, 20)
    f.poly(op, DARK, 0.02)
    f.path(op, 0.16, WHITE, 0.04)
    g.box(cx - 3.8, cy - 1.2, cx + 3.8, cy + 1.2, z, z + 2.5, CREAM)
    for face in (Face(g, cx, cy - 1.2, 1, 0), Face(g, cx, cy + 1.2, -1, 0)):
        for i in range(-2, 3):
            ff = Face(g, cx + face.t.x * i * 1.45, face.o.y, face.t.x, 0)
            op = arch(1.05, z + 0.25, z + 1.5, z + 2.1, 5, 14)
            ff.poly(op, DARK, 0.02)
            ff.path(op, 0.08, WHITE, 0.035)
    for x, w, rise, zz in ((-2.75, 1.25, 0.55, z + 2.5), (0.0, 2.4, 1.05, z + 2.65), (2.75, 1.25, 0.55, z + 2.5)):
        pts = [(x - w + 2 * w * k / 14, zz + rise * math.sin(math.pi * k / 14) ** 0.7) for k in range(15)]
        for (a, p), (b, q) in zip(pts, pts[1:]):
            g.poly([V((cx + a, cy - 1.5, p)), V((cx + b, cy - 1.5, q)), V((cx + b, cy + 1.5, q)), V((cx + a, cy + 1.5, p))], CREAM, (0, 0, 1), True)
            for s in (-1.5, 1.5):
                g.poly([V((cx + a, cy + s, zz - 0.1)), V((cx + b, cy + s, zz - 0.1)), V((cx + b, cy + s, q)), V((cx + a, cy + s, p))], CREAM, (0, s, 0))
                g.poly([V((cx + a, cy + s * 1.01, p - 0.16)), V((cx + b, cy + s * 1.01, q - 0.16)), V((cx + b, cy + s * 1.01, q)), V((cx + a, cy + s * 1.01, p))], WHITE, (0, s, 0))
    for x, y, r, zz in ((-2.75, 0, 0.75, z + 3.0), (-1.15, 0, 0.7, z + 3.45), (0, 0, 0.9, z + 3.65), (1.15, 0, 0.7, z + 3.45), (2.75, 0, 0.75, z + 3.0)):
        g.dome(cx + x, cy + y, zz, r, r * 1.15, STONE, 12, (1, 0), 1.0, WHITE)
        g.finial(cx + x, cy + y, zz + r * 1.12, 0.7, GOLD)
    balustrade(g, cx - 4.6, cy - 1.55, cx + 4.6, cy - 1.55, z, 1.0)


def courts(g):
    for x0, y0, x1, y1, n in ((-15.0, 12.0, -15.0, 33.0, (1, 0)), (15.0, 33.0, 15.0, 12.0, (-1, 0)), (-15.0, 33.0, -5.0, 33.0, (0, -1)), (5.0, 33.0, 15.0, 33.0, (0, -1)),
                               (-19.0, 37.0, -19.0, 55.0, (1, 0)), (19.0, 55.0, 19.0, 37.0, (-1, 0)), (-19.0, 55.0, 19.0, 55.0, (0, -1))):
        court_range(g, x0, y0, x1, y1, n, 6.4 if y1 < 36 and y0 < 36 else 5.6)
    pavilion(g, 0.0, 34.5, 5.4)
    court_range(g, -11.8, 15.5, 11.8, 15.5, (0, 1), 3.5, 3.6)      # the low arcade with a terrace across the near end of the court
    for x in (-11.0, 11.0):
        chhatri(g, x, 13.7, 3.5, 0.9, 1.3, CREAM, CREAM)
    # domed kiosks on the corners of the roof terraces
    for x, y, z in ((-16.6, 13.6, 6.4), (16.6, 13.6, 6.4), (-16.6, 31.6, 6.4), (16.6, 31.6, 6.4),
                    (-20.6, 38.6, 5.6), (20.6, 38.6, 5.6), (-20.6, 56.4, 5.6), (20.6, 56.4, 5.6), (0.0, 56.6, 5.6)):
        chhatri(g, x, y, z, 1.25, 1.7, CREAM, CREAM)
    # the ramp that climbs to the upper floors (there are no stairs)
    for i in range(1):
        a, b = (14.9, 30.0), (14.9, 13.0)
        g.poly([V((12.9, 30.0, 0.05)), V((14.9, 30.0, 0.05)), V((14.9, 10.2, 7.5)), V((12.9, 10.2, 7.5))], STONE, (0, 0, 1))
        g.poly([V((12.9, 30.0, 0.0)), V((12.9, 10.2, 7.4)), V((12.9, 10.2, 0.0))], CREAM, (-1, 0, 0))
        for k in range(10):
            p, q = k / 10, (k + 1) / 10
            g.poly([V((12.9, 30 - 19.8 * p, 7.45 * p)), V((12.9, 30 - 19.8 * q, 7.45 * q)), V((12.9, 30 - 19.8 * q, 7.45 * q + 0.95)), V((12.9, 30 - 19.8 * p, 7.45 * p + 0.95))], CREAM, (-1, 0, 0))
            g.poly([V((13.0, 30 - 19.8 * q, 7.45 * q + 0.95)), V((13.0, 30 - 19.8 * p, 7.45 * p + 0.95)), V((13.0, 30 - 19.8 * p, 7.45 * p)), V((13.0, 30 - 19.8 * q, 7.45 * q))], CREAM, (1, 0, 0))
    g.box(9.0, 10.1, 15.0, 10.4, 0.0, 7.5, CREAM)
    # paved court, and in its middle a low stone platform with a rail and a small pavilion
    g.poly([V((-19, 9, 0.06)), V((19, 9, 0.06)), V((19, 55, 0.06)), V((-19, 55, 0.06))], PAVE, (0, 0, 1))
    x0, x1, y0, y1 = -4.5, 4.5, 20.0, 28.0
    g.box(x0, y0, x1, y1, 0.0, 1.1, CREAM)
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        balustrade(g, a[0], a[1], b[0], b[1], 1.1, 0.8, CREAM)
    chhatri(g, 0.0, 24.0, 1.1, 1.7, 2.2, CREAM, CREAM)
    for x in (-2.7, 2.7):
        chhatri(g, x, 24.0, 1.1, 0.95, 1.6, CREAM, CREAM, 6)


def build(mp):
    M = materials()
    body = Mesh()
    front_wall(body)
    body.done("hm_body", M, MATRIX)
    top = Mesh()
    crown(top)
    top.done("hm_crown", M, MATRIX)
    b = Mesh()
    for zc, z0, ze, zt, cols in FLOORS:
        for c, k in zip(cols, KINDS):
            bay(b, X(c), 0.0, -1, HALF[k], DEPTH[k], zc, z0, ze, zt, k != S)
    b.done("hm_jharokhas", M, MATRIX)
    g = Mesh()
    ground_storey(g)
    g.done("hm_ground", M, MATRIX)
    t = Mesh()
    tower(t, 13.9, 4.6, 3.7, 11.6)
    tower(t, -14.0, 7.2, 3.2, 10.2, False)
    t.done("hm_towers", M, MATRIX)
    s = Mesh()
    side_range(s, -34.0, -12.05)
    side_range(s, 12.1, 37.0)
    s.done("hm_wings", M, MATRIX)
    r = Mesh()
    rear(r)
    r.done("hm_rear", M, MATRIX)
    c = Mesh()
    courts(c)
    c.done("hm_courts", M, MATRIX)
    return {"height": H}
