"""Round the Hawa Mahal: the pink bazaar fronts along the four streets, Jantar Mantar's great sundial, the City Palace's
seven-storey Chandra Mahal, the railing and the crowd in front, parked motorbikes and e-rickshaws."""
import bmesh, json, math, os, random, re, sys
import bpy
from mathutils import Vector as V, Matrix
import pf_core as pf
import pf_life
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shape import Mesh, Face, arch, holed_wall

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "place.json")))["landmark"]
AT, B = CFG["centre"], math.radians(float(CFG["bearing"]))


def W(x, y):
    """A point in the palace's frame (x right of the front, y back into it) to map metres."""
    return (AT[0] + x * math.cos(B) + y * math.sin(B), AT[1] - x * math.sin(B) + y * math.cos(B))


PINK, PINK2, PINK3, WHITE, DARK, STONE, RED, AWN, GREEN, BLUE, CREAM, ROOF, BLACK, YELLOW, OCHRE, METAL = range(16)


def materials():
    def m(name, rgb, rough=0.88, metal=0.0, k=0.0, col=(1.0, 0.65, 0.32)):
        mm = pf.simple_mat(name, rgb, rough, metal)
        if k:
            if pf.tod() == "night":
                pf.add_emission(mm, col, k)
            pf.viewer_emission(mm, col, k)
        return mm
    return [m("bz_pink", (0.52, 0.18, 0.095), k=0.04), m("bz_pink_b", (0.46, 0.145, 0.08), k=0.04), m("bz_pink_c", (0.60, 0.23, 0.12), k=0.04),
            m("bz_white", (0.76, 0.68, 0.56), 0.8, k=0.05), m("bz_dark", (0.045, 0.028, 0.020), 0.7, k=0.5), m("bz_stone", (0.40, 0.30, 0.22)),
            m("bz_red", (0.40, 0.03, 0.02), 0.7), m("bz_awning", (0.74, 0.68, 0.55), 0.8), m("bz_green", (0.02, 0.14, 0.09), 0.6), m("bz_blue", (0.03, 0.08, 0.22), 0.6),
            m("bz_cream", (0.72, 0.55, 0.30), k=0.05), m("bz_roof", (0.38, 0.23, 0.16)), m("bz_black", (0.012, 0.012, 0.013), 0.5), m("bz_yellow", (0.75, 0.46, 0.02), 0.45),
            m("bz_ochre", (0.62, 0.36, 0.12), k=0.05), m("bz_metal", (0.07, 0.075, 0.08), 0.45, 0.6)]


def shopfront(g, lot, rnd):
    x, y, w = lot["x"], lot["y"], lot["w"]
    tx, ty = lot["t"]
    f = Face(g, x, y, tx, ty)
    n = f.n
    P = lambda u, d: (x + tx * u + n.x * d, y + ty * u + n.y * d)
    quad = lambda u0, u1, d0, d1: [P(u0, d0), P(u1, d0), P(u1, d1), P(u0, d1)]
    h = w / 2
    storeys = rnd.choice((2, 2, 2, 3))
    top = 4.0 + 3.2 * (storeys - 1)
    wall = rnd.choice((PINK, PINK, PINK2, PINK3))
    g.prism(quad(-h, h, -8.5, -1.5), 0.0, 4.0, wall, False)               # the shops, set back behind their arcade
    g.prism(quad(-h, h, -8.5, 0.0), 4.0, top, wall, True, True)
    g.prism(quad(-h + 0.15, h - 0.15, -8.35, -0.15), top, top + 0.03, ROOF)
    bays = 3
    s = w / bays
    back = Face(g, *P(0, -1.47), tx, ty)
    for i in range(bays):
        u = -h + s * (i + 0.5)
        back.rect(u - s * 0.38, u + s * 0.38, 0.15, 2.75, DARK, 0.0)
        for k in range(rnd.randint(2, 5)):                                 # cloth and goods hung in the shop
            a = u - s * 0.36 + rnd.random() * s * 0.55
            back.rect(a, a + 0.28, 0.5 + rnd.random() * 0.7, 2.0 + rnd.random() * 0.6, rnd.choice((RED, AWN, YELLOW, GREEN, BLUE, PINK3)), 0.03 + 0.005 * k)
        ff = Face(g, *P(u, 0.0), tx, ty)                                   # the arcade: a cusped arch on square piers
        op = arch(s - 0.42, 0.05, 2.65, 3.5, 7, 16)
        holed_wall(ff, -s / 2, s / 2, 0.0, 4.0, op, wall, wall, 0.3)
        ff.path(op, 0.09, WHITE, 0.02)
        ff.frame(-s / 2 + 0.1, s / 2 - 0.1, 3.58, 3.9, 0.05, WHITE)
    for z in range(storeys - 1):
        z0 = 4.0 + 3.2 * z
        for i in range(bays):
            u = -h + s * (i + 0.5)
            ff = Face(g, *P(u, 0.0), tx, ty)
            op = arch(min(1.15, s * 0.55), z0 + 0.65, z0 + 1.9, z0 + 2.4, 5, 12)
            ff.poly(op, DARK, 0.012)
            ff.path(op, 0.09, WHITE, 0.03)
            ff.line((0, z0 + 0.65), (0, z0 + 2.2), 0.06, rnd.choice((GREEN, WHITE, BLUE)), 0.03)
            ff.line((-0.5, z0 + 1.75), (0.5, z0 + 1.75), 0.05, WHITE, 0.035)
            ff.frame(-s / 2 + 0.16, s / 2 - 0.16, z0 + 0.35, z0 + 2.75, 0.05, WHITE, 0.02)
        f.box(-h, h, z0 - 0.05, z0 + 0.12, 0.0, 0.35, wall)
        f.rect(-h, h, z0 - 0.01, z0 + 0.06, WHITE, 0.36)
    f.box(-h, h, top - 0.08, top + 0.1, 0.0, 0.3, wall)
    f.rect(-h, h, top - 0.04, top + 0.04, WHITE, 0.31)
    for a, b in ((-h, h),):                                                # parapet with its little merlons
        g.prism(quad(a, b, -0.22, 0.0), top + 0.1, top + 0.8, wall)
        f.rect(a, b, top + 0.68, top + 0.73, WHITE, 0.012)
        u = a + 0.25
        while u < b - 0.2:
            f.poly([(u - 0.2, top + 0.8), (u + 0.2, top + 0.8), (u + 0.13, top + 1.02), (u, top + 1.12), (u - 0.13, top + 1.02)], wall, 0.0)
            f.line((u - 0.13, top + 0.86), (u + 0.13, top + 0.86), 0.04, WHITE, 0.012)
            u += 0.52
    for sgn in (-1, 1):                                                    # the side walls get a window too
        ff = Face(g, *P(sgn * (h + 0.004), -4.5), -n.x * sgn, -n.y * sgn)
        if ff.n.dot(V((tx * sgn, ty * sgn, 0))) < 0:
            ff = Face(g, *P(sgn * (h + 0.004), -4.5), n.x * sgn, n.y * sgn)
        for z in range(storeys - 1):
            op = arch(1.0, 4.7 + 3.2 * z, 5.9 + 3.2 * z, 6.4 + 3.2 * z, 5, 10)
            ff.poly(op, DARK, 0.005)
            ff.path(op, 0.08, WHITE, 0.015)
    if rnd.random() < 0.6:                                                 # the striped shade over the pavement
        c = rnd.choice((RED, RED, GREEN, BLUE, YELLOW))
        k, a = 0, -h + 0.2
        while a < h - 0.6:
            g.poly([f.at(a, 3.25, 0.02), f.at(a + 0.5, 3.25, 0.02), f.at(a + 0.5, 2.7, 1.25), f.at(a, 2.7, 1.25)], c if k % 2 else AWN, (n.x, n.y, 2))
            a, k = a + 0.5, k + 1
    if rnd.random() < 0.13:                                                # a roof kiosk
        cx, cy = P(rnd.uniform(-h + 1.4, h - 1.4), -1.5)
        for dx, dy in ((-0.8, -0.8), (0.8, -0.8), (0.8, 0.8), (-0.8, 0.8)):
            g.lathe(cx + dx, cy + dy, [(0.09, top), (0.09, top + 1.9)], wall, 6)
        g.box(cx - 1.15, cy - 1.15, cx + 1.15, cy + 1.15, top + 1.9, top + 2.05, wall, True)
        g.dome(cx, cy, top + 2.05, 0.95, 0.85, wall, 12, (1, 0), 1.0, WHITE)
        g.finial(cx, cy, top + 2.85, 0.45, OCHRE)
    else:
        for i in range(rnd.randint(0, 3)):                                 # water tanks, stair heads
            cx, cy = P(rnd.uniform(-h + 0.9, h - 0.9), -rnd.uniform(2.0, 7.0))
            if rnd.random() < 0.5:
                g.lathe(cx, cy, [(0.55, top), (0.55, top + 1.1), (0.25, top + 1.3), (0.01, top + 1.35)], rnd.choice((BLACK, AWN)), 8)
            else:
                g.box(cx - 0.9, cy - 0.9, cx + 0.9, cy + 0.9, top, top + 1.8, wall)


def jantar_mantar(g):
    """The Samrat Yantra, the great sundial: a 27 m triangle whose slope points to the pole, with a quadrant each side."""
    cx, cy = -196.0, 61.0
    H, run, t = 27.0, 27.0 / math.tan(math.radians(26.92)), 1.6
    y0, y1 = cy - run / 2, cy + run / 2                  # the foot of the slope is to the south, the high end to the north
    for x in (cx - t, cx + t):
        g.poly([V((x, y0, 0)), V((x, y1, 0)), V((x, y1, H))], CREAM, (x - cx, 0, 0))
    g.poly([V((cx - t, y0, 0)), V((cx + t, y0, 0)), V((cx + t, y1, H)), V((cx - t, y1, H))], OCHRE, (0, -1, 1))
    g.poly([V((cx - t, y1, 0)), V((cx + t, y1, 0)), V((cx + t, y1, H)), V((cx - t, y1, H))], CREAM, (0, 1, 0))
    for x in (cx - t - 0.02, cx + t + 0.02):
        for k in range(1, 7):                            # openings down the side of the gnomon
            yy, zz = y0 + run * k / 7.5, H * k / 7.5 * 0.45
            if zz > 1.6:
                g.poly([V((x, yy, 0.3)), V((x, yy + 2.0, 0.3)), V((x, yy + 2.0, zz)), V((x, yy + 1.0, zz + 0.8)), V((x, yy, zz))], DARK, (x - cx, 0, 0))
    for x in (cx - t, cx + t - 0.3):
        g.poly([V((x - 0.002, y0, 0.9)), V((x + 0.302, y0, 0.9)), V((x + 0.302, y1, H + 0.9)), V((x - 0.002, y1, H + 0.9))], WHITE, (0, -1, 1))
        g.poly([V((x, y0, 0)), V((x, y1, H)), V((x, y1, H + 0.9)), V((x, y0, 0.9))], CREAM, (-1, 0, 0))
        g.poly([V((x + 0.3, y0, 0)), V((x + 0.3, y1, H)), V((x + 0.3, y1, H + 0.9)), V((x + 0.3, y0, 0.9))], CREAM, (1, 0, 0))
    g.box(cx - 1.4, y1 - 2.4, cx + 1.4, y1, H + 0.5, H + 0.7, CREAM, True)
    for dx, dy in ((-1.1, -2.1), (1.1, -2.1), (1.1, -0.3), (-1.1, -0.3)):
        g.lathe(cx + dx, y1 + dy, [(0.12, H - 1.0), (0.12, H + 2.4)], CREAM, 6)
    g.box(cx - 1.5, y1 - 2.5, cx + 1.5, y1 + 0.1, H + 2.4, H + 2.6, CREAM, True)
    g.dome(cx, y1 - 1.2, H + 2.6, 1.1, 1.0, CREAM, 12, (1, 0), 1.0, WHITE)
    R, n = 14.5, 16
    for side in (-1, 1):                                 # the two great curved scales
        prev = None
        for i in range(n + 1):
            a = math.radians(-90 + 90 * i / n)
            x, z = cx + side * (t + R * math.cos(a)), 15.5 + R * math.sin(a)
            cur = (x, z)
            if prev:
                (xa, za), (xb, zb) = prev, cur
                g.poly([V((xa, cy - 2.4, za + 0.02)), V((xb, cy - 2.4, zb + 0.02)), V((xb, cy + 2.4, zb + 0.02)), V((xa, cy + 2.4, za + 0.02))], WHITE, (-side, 0, 1))
                for yy, o in ((cy - 2.4, -1), (cy + 2.4, 1)):
                    g.poly([V((xa, yy, max(0, za - 1.4))), V((xb, yy, max(0, zb - 1.4))), V((xb, yy, zb)), V((xa, yy, za))], CREAM, (0, o, 0))
                if i % 4 == 0:
                    g.box(xa - 0.35, cy - 2.0, xa + 0.35, cy + 2.0, 0.0, max(0.2, za - 1.2), CREAM)
            prev = cur
        g.box(cx + side * (t + R) - 0.6, cy - 2.5, cx + side * (t + R) + 0.6, cy + 2.5, 0.0, 15.6, CREAM)


def chandra_mahal(g):
    """The City Palace's tower of seven tiers, cream with white trim, as it shows over the trees."""
    cx, cy = -334.0, 333.0
    a = math.radians(-13.0)
    u, v = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    z = 0.0
    for w, dep, hh in ((44, 20, 5.0), (40, 18, 4.6), (34, 16, 4.4), (26, 14, 4.2), (18, 12, 4.0), (12, 9, 3.8), (7, 6, 3.4)):
        c = V((cx, cy, 0))
        ring = [c + u * sx * w / 2 + v * sy * dep / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        g.prism([(p.x, p.y) for p in ring], z, z + hh, CREAM)
        for i in range(4):
            p, q = ring[i], ring[(i + 1) % 4]
            L = (q - p).length
            f = Face(g, (p.x + q.x) / 2, (p.y + q.y) / 2, (q - p).x, (q - p).y)
            n = max(1, int(L / 2.6))
            for k in range(n):
                uu = -L / 2 + L * (k + 0.5) / n
                op = [(x + uu, zz) for x, zz in arch(1.4, z + 0.8, z + hh - 1.5, z + hh - 0.7, 3, 8)]
                f.poly(op, DARK, 0.03)
                f.path(op, 0.14, WHITE, 0.05)
            f.box(-L / 2 - 0.4, L / 2 + 0.4, z + hh - 0.25, z + hh + 0.05, 0.0, 0.7, WHITE)
        for p in ring:
            g.dome(p.x, p.y, z + hh + 0.05, 1.0, 1.2, CREAM, 10)
        z += hh
    for sx in (-1.6, 1.6):
        g.dome(cx + u.x * sx, cy + u.y * sx, z, 2.0, 2.0, CREAM, 14, (1, 0), 1.0, WHITE)
        g.finial(cx + u.x * sx, cy + u.y * sx, z + 1.9, 1.4, OCHRE)


def front_rail(g):
    """The black iron railing between the palace and the road, as in the photos."""
    x = -33.0
    while x <= 36.0:
        a = W(x, -5.4)
        g.lathe(a[0], a[1], [(0.022, 0.0), (0.022, 1.05), (0.001, 1.16)], METAL, 4, False)
        if abs(x % 2.2) < 0.22:
            g.lathe(a[0], a[1], [(0.05, 0.0), (0.05, 1.2), (0.08, 1.26), (0.001, 1.36)], METAL, 6)
        x += 0.22
    for z in (0.22, 0.98):
        a, b = W(-33.0, -5.4), W(36.0, -5.4)
        pf.beam(g.bm, V((a[0], a[1], z)), V((b[0], b[1], z)), 0.05, 0.05, mat=METAL)


def rickshaw(g, x, y, heading, body):
    """A parked battery rickshaw: three wheels, a painted tub, a canopy on thin posts."""
    c, s = math.cos(heading), math.sin(heading)
    P = lambda u, v, z: V((x + u * c - v * s, y + u * s + v * c, z))

    def loft(sections, m):                                # sections along u: (u, half width, z low, z high)
        rings = [[P(u, -hw, zl), P(u, hw, zl), P(u, hw * 0.9, zh), P(u, -hw * 0.9, zh)] for u, hw, zl, zh in sections]
        g.rings(rings, m, ((P(0, 0, 0)).x, (P(0, 0, 0)).y))
        g.poly(rings[0], m, P(-1, 0, 0) - P(0, 0, 0))
        g.poly(rings[-1], m, P(1, 0, 0) - P(0, 0, 0))
        g.poly([r[3] for r in rings] + [r[2] for r in reversed(rings)], m, (0, 0, 1))

    def wheel(u, v):
        n = 10
        for rr, ww, m in ((0.24, 0.06, BLACK), (0.11, 0.07, STONE)):
            A = [P(u + rr * math.cos(2 * math.pi * i / n), v - ww, 0.24 + rr * math.sin(2 * math.pi * i / n)) for i in range(n)]
            Bq = [P(u + rr * math.cos(2 * math.pi * i / n), v + ww, 0.24 + rr * math.sin(2 * math.pi * i / n)) for i in range(n)]
            g.poly(A, m, P(0, -1, 0) - P(0, 0, 0))
            g.poly(Bq, m, P(0, 1, 0) - P(0, 0, 0))
            if m == BLACK:
                for i in range(n):
                    j = (i + 1) % n
                    mid = (A[i] + Bq[j]) / 2
                    g.poly([A[i], A[j], Bq[j], Bq[i]], m, mid - P(u, v, 0.24))
    wheel(1.0, 0.0)
    wheel(-0.75, -0.55)
    wheel(-0.75, 0.55)
    loft([(-1.15, 0.52, 0.36, 0.86), (-0.9, 0.6, 0.3, 0.9), (-0.45, 0.6, 0.28, 0.56), (0.35, 0.55, 0.28, 0.45), (0.75, 0.38, 0.4, 0.95), (1.05, 0.22, 0.5, 0.9)], body)
    loft([(-1.0, 0.46, 0.62, 0.75), (-0.62, 0.46, 0.62, 0.75)], BLACK)       # the bench
    loft([(-1.05, 0.48, 0.75, 1.2), (-0.98, 0.48, 0.75, 1.2)], BLACK)
    loft([(0.15, 0.18, 0.72, 0.82), (0.4, 0.18, 0.72, 0.82)], BLACK)          # the driver's seat
    loft([(-1.22, 0.56, 1.72, 1.78), (-0.8, 0.64, 1.76, 1.88), (0.5, 0.62, 1.76, 1.86), (0.95, 0.45, 1.68, 1.74)], body)
    for u, v in ((-1.05, -0.52), (-1.05, 0.52), (-0.15, -0.55), (-0.15, 0.55), (0.72, -0.36), (0.72, 0.36)):
        pf.beam(g.bm, P(u, v, 0.5 if u < 0 else 0.9), P(u, v, 1.76), 0.035, mat=METAL)
    pf.beam(g.bm, P(1.0, 0.0, 0.3), P(0.78, 0.0, 1.05), 0.06, mat=METAL)
    pf.beam(g.bm, P(0.76, -0.3, 1.05), P(0.76, 0.3, 1.05), 0.04, mat=METAL)


def two_wheelers(rnd):
    kinds = []
    for fn, yaw, length in (("motorbike.glb", 90, 2.0), ("scooter.glb", 90, 1.75)):
        p = os.path.join(HERE, "assets", "models", fn)
        if os.path.exists(p):
            coll = pf.collection("bz_protos", hidden=True)
            o = pf_life.load_model(p, "bz_proto_" + fn[:-4], coll, yaw, length=length)
            if o:
                kinds.append(o.data)
    if not kinds:
        return
    coll = pf.collection("bz_bikes")
    for x0, x1, y, n in ((-34, -6, -6.6, 16), (13, 36, -6.6, 13)):
        for i in range(n):
            x = x0 + (x1 - x0) * i / n + rnd.uniform(-0.15, 0.15)
            o = bpy.data.objects.new("bz_bike", rnd.choice(kinds))
            p = W(x, y + rnd.uniform(-0.15, 0.15))
            o.location = (p[0], p[1], 0.04)
            o.rotation_euler = (0, 0, math.atan2(W(0, 1)[1] - W(0, 0)[1], W(0, 1)[0] - W(0, 0)[0]) + rnd.uniform(-0.2, 0.2))
            coll.objects.link(o)


def crowd(rnd):
    face = (float(CFG["bearing"])) % 360                      # looking at the palace
    for gx, gy, n in ((-9, -9, 7), (-2, -10.5, 9), (4, -8.5, 8), (11, -10, 5), (-17, -8, 5), (19, -8.5, 6), (1, -3.5, 5), (-8, -3, 4), (9, -3.2, 4)):
        for i in range(n):
            p = W(gx + rnd.uniform(-2.2, 2.2), gy + rnd.uniform(-1.1, 1.1))
            pf.stand(p[0], p[1], None, face + rnd.uniform(-60, 60) + (180 if rnd.random() < 0.25 else 0))
    for y, n, x0, x1 in ((-2.3, 26, -33, 36), (-8.0, 30, -36, 40), (-12.0, 22, -40, 44), (-36.5, 22, -40, 40)):
        pf.walk([W(x0, y), W(x1, y)], n, 1.8)
    for x0, y0, x1, y1, n in ((-9, 16, 9, 16, 8), (-12, 27, 10, 29, 7), (-12, 12, -12, 31, 4)):     # visitors in the first court
        pf.walk([W(x0, y0), W(x1, y1)], n, 1.6)


# Clothes: the people kit wears western dress. Each person model is re-dressed as the engine loads it: women in a sari
# colour with a long skirt to the ankle, men in a long kurta, most of them with a bright turban. Plain shapes, no drape.
CLOTH = {"red": (0.45, 0.018, 0.02), "pink": (0.55, 0.025, 0.16), "saffron": (0.72, 0.22, 0.008), "teal": (0.008, 0.18, 0.17),
         "yellow": (0.70, 0.43, 0.015), "white": (0.74, 0.72, 0.66), "cream": (0.62, 0.50, 0.30), "blue": (0.16, 0.24, 0.40)}
WEARS = {"woman": ("red", None), "woman2": ("saffron", None), "woman_pink": ("pink", None), "woman_teal": ("teal", None),
         "man": ("white", "red"), "man_cream": ("cream", "saffron"), "man_blue": ("blue", None)}
BASE = {"woman_pink": "woman2", "woman_teal": "woman", "man_cream": "man", "man_blue": "man"}


def add_variants():
    """More of the kit's people in the project's own model list, so more colours are on the street."""
    p = os.path.join(HERE, "assets", "assets.json")
    if not os.path.exists(p):
        return
    d = json.load(open(p))
    m = d.get("models", {})
    new = {k: dict(m[src]) for k, src in BASE.items() if src in m and k not in m}
    if new:
        m.update(new)
        json.dump(d, open(p, "w"), indent=1)


def cloth_material(colour):
    name = "nb_cloth_%s" % colour
    m = bpy.data.materials.get(name)
    if not m:
        m = pf.simple_mat(name, CLOTH[colour], 0.85)
        m.diffuse_color = (*CLOTH[colour], 1.0)
    return m


def band(bm, rings, cx, cy, index, n=10):
    """Rings (z, half width x, half width y) joined into a tube."""
    vs = [[bm.verts.new((cx + rx * math.cos(math.tau * j / n), cy + ry * math.sin(math.tau * j / n), z)) for j in range(n)] for z, rx, ry in rings]
    for r0, r1 in zip(vs, vs[1:]):
        for j in range(n):
            f = bm.faces.new((r0[j], r0[(j + 1) % n], r1[(j + 1) % n], r1[j]))
            f.material_index = index


def dress(o, colour, turban, height):
    me = o.data
    woman = turban is None and colour != "blue"
    names = [(m.name.split(".")[0] if m else "") for m in me.materials]
    cloth = cloth_material(colour)
    for i, n in enumerate(names):
        if n in ("Shirt", "Dress") or (woman and n == "Pants"):
            me.materials[i] = cloth
        elif n == "Pants":
            me.materials[i] = cloth_material("white")
    me.materials.append(cloth)
    ci = len(me.materials) - 1
    waist = 0.58 * height
    hip = [v.co for v in me.vertices if abs(v.co.z - waist) < 0.05 * height]
    if not hip:
        return
    cx = (min(v.x for v in hip) + max(v.x for v in hip)) / 2
    cy = (min(v.y for v in hip) + max(v.y for v in hip)) / 2
    hem = (0.075 if woman else 0.31) * height
    if woman:
        for v in me.vertices:
            if v.co.z < waist:                                    # a short step
                k = 1.0 - 0.55 * min(1.0, (waist - v.co.z) / (0.25 * height))
                v.co.x = cx + (v.co.x - cx) * k
    rings, wx, wy = [], 0.0, 0.0
    for i in range(5):                                            # from the waist down, never narrowing much
        z = waist + 0.02 * height - (waist + 0.02 * height - hem) * i / 4
        legs = [v.co for v in me.vertices if abs(v.co.z - z) < 0.07 * height and abs(v.co.y - cy) < 0.13 * height]
        ex = max([abs(v.x - cx) for v in legs], default=0.06 * height)
        ey = max([abs(v.y - cy) for v in legs], default=0.08 * height)
        wx = min(0.12 * height, max(ex * 1.15, wx * 0.9, 0.062 * height))
        wy = min(0.125 * height, max(ey * 1.08, wy * 0.9, 0.082 * height))
        rings.append((z, min(wx, 0.066 * height) if i == 0 else wx, min(wy, 0.09 * height) if i == 0 else wy))
    top = [v.co for v in me.vertices if v.co.z > 0.92 * height]
    bm = bmesh.new()
    bm.from_mesh(me)
    band(bm, rings, cx, cy, ci)
    if turban and top:
        hx = (min(v.x for v in top) + max(v.x for v in top)) / 2
        hy = (min(v.y for v in top) + max(v.y for v in top)) / 2
        zt = max(v.z for v in top)
        me.materials.append(cloth_material(turban))
        r = 0.068 * height
        band(bm, [(zt - 0.06 * height, r * 0.95, r * 0.95), (zt - 0.025 * height, r * 1.25, r * 1.2), (zt + 0.015 * height, r, r), (zt + 0.035 * height, r * 0.12, r * 0.12)],
             hx, hy, len(me.materials) - 1)
    bm.to_mesh(me)
    bm.free()


def redress():
    if getattr(pf_life, "_redressed", False):
        return
    plain = pf_life.load_model

    def load(path, name, coll, *a, **k):
        o = plain(path, name, coll, *a, **k)
        m = re.match(r"life_p_(.+)_\d+$", name)
        if o and m and m.group(1) in WEARS:
            dress(o, *WEARS[m.group(1)], k.get("height") or 1.7)
        return o
    pf_life.load_model = load
    pf_life._redressed = True


add_variants()
redress()


def build(mp):
    M = materials()
    rnd = random.Random(11)
    g = Mesh()
    for lot in CFG.get("lots", []):
        shopfront(g, lot, rnd)
    g.done("bz_rows", M, Matrix())
    j = Mesh()
    jantar_mantar(j)
    j.done("nb_samrat_yantra", M, Matrix())
    c = Mesh()
    chandra_mahal(c)
    c.done("nb_chandra_mahal", M, Matrix())
    s = Mesh()
    front_rail(s)
    for x, y, h, m in ((-13, -10.8, 0.0, GREEN), (-6.5, -11.2, 0.1, RED), (8.5, -10.9, 3.1, GREEN), (16, -11.3, 3.2, YELLOW), (22, -10.6, 3.1, GREEN), (-24, -11.0, 0.0, RED), (30, -36.5, 0.1, GREEN), (-16, -36.4, 3.2, RED)):
        p = W(x, y)
        a = math.atan2(W(1, 0)[1] - W(0, 0)[1], W(1, 0)[0] - W(0, 0)[0])
        rickshaw(s, p[0], p[1], a + h, m)
    s.done("nb_street", M, Matrix())
    two_wheelers(rnd)
    crowd(rnd)
