"""Oia, Santorini, after refs/cc_02 (the three blue domes, 2025), cc_18 (Ammoudi, 2016), cc_27 (windmills, 2016), cc_43 (cave houses),
cc_44 (the castle) and cc_21 (the church with three bells). Houses stand on the mapped footprints; the ones stepping down the cliff
between them are filled in from the photos. The map's axes: +x east, +y north, z from the ground at the pin."""
import bmesh, bpy, json, math, os, random, sys
from mathutils import Vector as V, noise as mnoise
import pf_core as pf
import pf_look as look

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import *

PIN = json.load(open(os.path.join(HERE, "map", "terrain.json")))["pin_m"]
SEA = -PIN
R_IN = 780.0
KEEP_OUT = [(0.0, 0.0, R_IN)]            # every house inside the radius is built here, Cycladic, not by the generator
CAM = (132.0, -18.0)                     # the spot the three-domes photograph is taken from
rnd = random.Random(11)


def gz(x, y):
    return pf.gz(x, y, "z")


def above(x, y):
    return gz(x, y) - SEA


def grad(x, y, d=5.0):
    return ((gz(x + d, y) - gz(x - d, y)) / (2 * d), (gz(x, y + d) - gz(x, y - d)) / (2 * d))


def nz(x, y, z, s):
    return mnoise.noise(V((x / s, y / s, z / s)))


# ---------------------------------------------------------------- materials
def materials():
    M = {}
    def add(k, rgb, rough=0.8, glow=None, g=1.0):
        M[k] = mat("oi_" + k, rgb, rough, 0.0, glow, g)
        return M[k]
    add("white", (1.12, 1.18, 1.32))
    add("white2", (0.94, 0.99, 1.12))
    add("lime", (1.20, 1.25, 1.38))
    add("cream", (1.02, 0.80, 0.42))
    add("ochre", (0.86, 0.50, 0.13))
    add("pink", (0.95, 0.47, 0.37))
    add("terra", (0.62, 0.22, 0.12))
    add("dome", (0.004, 0.075, 0.50), 0.28)
    add("dometan", (0.40, 0.25, 0.11), 0.75)
    add("blue", (0.012, 0.07, 0.34), 0.5)
    add("teal", (0.03, 0.17, 0.17), 0.5)
    add("wood", (0.19, 0.035, 0.02), 0.55)
    add("glass", (0.018, 0.025, 0.035), 0.15)
    add("lit", (0.04, 0.035, 0.03), 0.3, (1.0, 0.66, 0.32), 3.0)
    add("lamp", (0.5, 0.42, 0.3), 0.5, (1.0, 0.68, 0.34), 3.0)
    add("pool", (0.02, 0.30, 0.34), 0.08, (0.05, 0.5, 0.55), 0.5)
    add("cloth", (1.05, 0.96, 0.76), 0.9)
    add("deck", (0.66, 0.55, 0.40), 0.9)
    add("paving", (0.80, 0.74, 0.64), 0.95)
    add("stone", (0.19, 0.12, 0.085), 0.95)
    add("stonet", (0.40, 0.30, 0.19), 0.95)
    add("thatch", (0.12, 0.085, 0.048), 1.0)
    add("sail", (0.17, 0.075, 0.03), 0.8)
    add("bell", (0.05, 0.085, 0.065), 0.45)
    add("green", (0.045, 0.085, 0.022), 0.95)
    add("scrub", (0.115, 0.115, 0.045), 0.95)
    add("dry", (0.23, 0.17, 0.06), 0.95)
    add("marble", (0.70, 0.66, 0.60), 0.55)
    add("pot", (0.42, 0.13, 0.06), 0.9)
    add("sailc", (1.20, 1.17, 1.05), 0.9)
    add("flower", (0.55, 0.012, 0.16), 0.8)
    add("hull", (0.95, 0.96, 0.96), 0.35)
    add("hullb", (0.015, 0.06, 0.22), 0.35)
    add("hullr", (0.35, 0.025, 0.02), 0.35)
    for k, lt, dk in (("r_black", (0.050, 0.043, 0.041), (0.026, 0.023, 0.023)), ("r_grey", (0.135, 0.108, 0.090), (0.082, 0.065, 0.056)),
                      ("r_red", (0.170, 0.072, 0.046), (0.105, 0.046, 0.032)), ("r_rust", (0.160, 0.098, 0.062), (0.100, 0.062, 0.043)),
                      ("r_dark", (0.085, 0.063, 0.050), (0.050, 0.038, 0.032)), ("r_tan", (0.275, 0.212, 0.142), (0.170, 0.128, 0.088)),
                      ("r_pale", (0.400, 0.345, 0.265), (0.270, 0.230, 0.172))):
        M[k] = pf.rock_mat("oi_" + k, lt, dk, strata=0.8, stains=0.25, scale=0.7)
    return M


class Mesh:
    """One bmesh with materials added by key."""
    def __init__(self, M):
        self.M, self.bm, self.keys = M, bmesh.new(), []

    def m(self, k):
        if k not in self.keys:
            self.keys.append(k)
        return self.keys.index(k)

    def face(self, pts, k, smooth=False):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.material_index, f.smooth = self.m(k), smooth
        return f

    def done(self, name):
        return pf.mesh_obj(name, self.bm, [self.M[k] for k in self.keys])


# ---------------------------------------------------------------- openings
def leaf(S, o, t, n, w, z0, h, d, k, arch=True):
    """A flat door or window, round headed or square, d metres proud of the wall at o (on the wall), t along it, n out of it."""
    r = w / 2
    if arch and h > r:
        pts = [(-r, z0), (r, z0)] + [(r * math.cos(math.pi * i / 8), z0 + h - r + r * math.sin(math.pi * i / 8)) for i in range(9)]
    else:
        pts = [(-r, z0), (r, z0), (r, z0 + h), (-r, z0 + h)]
    S.face([o + t * a + V((0, 0, c)) + n * d for a, c in pts], k)


def door(S, o, t, n, w, h, col, arch=True):
    leaf(S, o, t, n, w + 0.42, 0.0, h + 0.2, 0.05, "lime", arch)
    leaf(S, o, t, n, w, 0.0, h, 0.09, col, arch)


def window(S, o, t, n, w, z0, h, col, arch=False, lit=False):
    leaf(S, o, t, n, w + 0.34, z0 - 0.16, h + 0.32, 0.05, "lime", arch)
    leaf(S, o, t, n, w, z0, h, 0.09, col, arch)
    leaf(S, o, t, n, w - 0.26, z0 + 0.13, h - 0.24, 0.12, "lit" if lit else "glass", arch)


def chamf(cx, cy, u, v, hx, hy, z, c=0.4):
    c = min(c, hx * 0.6, hy * 0.6)
    q = [(-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c)]
    return [V((cx, cy, z)) + u * a + v * b for a, b in q]


def parasol(S, x, y, z, r=1.2):
    if math.hypot(x - 127, y + 56) < 16 or math.hypot(x - 112, y + 17.5) < 7:
        return
    prism(S.bm, (x, y, z), (x, y, z + 2.25), 0.045, n=5, mat=S.m("stone"))
    prism(S.bm, (x, y, z + 2.0), (x, y, z + 2.45), r, 0.05, n=8, mat=S.m("cloth"), smooth=False)


def blob(S, x, y, z, r, k, n=7, flat=0.7):
    lathe(S.bm, [(0.05, z - r * flat * 0.5), (r * 0.85, z - r * flat * 0.15), (r, z + r * flat * 0.35), (r * 0.7, z + r * flat * 0.8), (0.05, z + r * flat)], x, y, n, S.m(k), False)


def vault(S, cx, cy, u, v, hx, hy, z, rise, k, n=None):
    """A barrel vault whose axis runs along v, over a plan of 2hx by 2hy."""
    n = n or (20 if math.hypot(cx - CAM[0], cy - CAM[1]) < 130 else 9)
    arc = [(-hx * math.cos(math.pi * i / n), rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    pts = [[V((cx, cy, z - 0.05)) + u * a + v * b + V((0, 0, c)) for a, c in arc] for b in (-hy, hy)]
    ends = [[S.bm.verts.new(p) for p in row] for row in pts]
    for i in range(n):
        f = S.bm.faces.new([ends[0][i], ends[0][i + 1], ends[1][i + 1], ends[1][i]])
        f.material_index, f.smooth = S.m(k), True
    S.face(pts[0][::-1], k)
    S.face(pts[1], k)


# ---------------------------------------------------------------- a house
def unit(S, cx, cy, ang, lx, ly, floor, h, col, roof=None, trim=None, openings=True, base=None):
    """A Cycladic house: soft corners, a parapet, a barrel vault or a small dome; its front (local -y) looks downhill."""
    u, v = V((math.cos(ang), math.sin(ang), 0)), V((-math.sin(ang), math.cos(ang), 0))
    hx, hy = lx / 2, ly / 2
    if base is None:
        base = min(gz(cx + u.x * a + v.x * b, cy + u.y * a + v.y * b) for a in (-hx, hx) for b in (-hy, hy)) - 0.8
        base = min(base, floor - 0.5)
    top = floor + h
    low_front = floor - gz(cx + math.sin(ang) * hy, cy - math.cos(ang) * hy)
    roof = roof or rnd.choices(("parapet", "vault", "dome", "flat"), (42, 36, 7, 15))[0]
    trim = trim or rnd.choices(("blue", "teal", "wood"), (74, 14, 12))[0]
    rings = [chamf(cx, cy, u, v, hx, hy, base), chamf(cx, cy, u, v, hx, hy, top), chamf(cx, cy, u, v, hx - 0.12, hy - 0.12, top + 0.13)]
    if roof == "parapet":
        ph = rnd.uniform(0.35, 0.75)
        rings += [chamf(cx, cy, u, v, hx - 0.06, hy - 0.06, top + ph), chamf(cx, cy, u, v, hx - 0.2, hy - 0.2, top + ph + 0.12),
                  chamf(cx, cy, u, v, hx - 0.38, hy - 0.38, top + ph), chamf(cx, cy, u, v, hx - 0.42, hy - 0.42, top + 0.06)]
    loft(S.bm, rings, S.m(col), cap=False)
    S.face(rings[-1], rnd.choice(("white2", "lime", "white2", "deck")) if roof in ("parapet", "flat") else col)
    if roof == "vault":
        vault(S, cx, cy, u, v, hx - 0.25, hy - 0.06, top + 0.1, min(1.7, hx * 0.55), col)
    elif roof == "dome":
        r = min(hx, hy) * 0.72
        lathe(S.bm, [(r, top), (r, top + 0.6)], cx, cy, 14, S.m(col), True)
        dome(S.bm, cx, cy, top + 0.6, r, r * 0.62, 14, 5, S.m(col))
    if rnd.random() < 0.4:                                                          # a chimney with a cap
        q = V((cx, cy, 0)) + u * rnd.uniform(-hx * 0.6, hx * 0.6) + v * (hy * 0.6)
        prism(S.bm, (q.x, q.y, top - 0.2), (q.x, q.y, top + 1.4), 0.22, n=6, mat=S.m(col), cap=True)
        prism(S.bm, (q.x, q.y, top + 1.4), (q.x, q.y, top + 1.62), 0.34, 0.1, n=6, mat=S.m("lime"))
    if not openings:
        return
    lit = lambda: rnd.random() < 0.45
    front = V((cx, cy, floor)) - v * hy
    if low_front > 3.0:                                                            # a tall base on the slope has its own rooms
        o = V((cx, cy, floor - 2.6)) - v * hy
        door(S, o - u * (hx * 0.4), u, -v, 0.9, 2.0, trim)
        window(S, o + u * (hx * 0.4), u, -v, 0.8, 0.8, 1.0, trim, True, lit())
    storeys = 2 if h > 4.6 else 1
    for s in range(storeys):
        z = s * 2.75
        spots = [-0.62, 0.0, 0.62] if lx > 6.5 else [-0.45, 0.45] if lx > 4 else [0.0]
        dspot = rnd.choice(spots)
        for f in spots:
            o = front + u * (f * (hx - 0.35))
            if f == dspot:
                if s == 0 and rnd.random() < 0.16 and lx > 4.5:                     # a cave front: one wide arch
                    leaf(S, o, u, -v, 2.5, 0.0, 2.45, 0.05, "lime")
                    leaf(S, o, u, -v, 2.05, 0.0, 2.2, 0.09, "glass")
                    door(S, o - v * 0.05, u, -v, 0.8, 1.95, trim)
                else:
                    door(S, o + V((0, 0, z)), u, -v, 0.95, 2.15, trim, rnd.random() < 0.6)
            elif rnd.random() < 0.85:
                window(S, o + V((0, 0, z)), u, -v, 0.85, 0.95, 1.15, trim, rnd.random() < 0.3, lit())
    if rnd.random() < 0.3:                                                          # a lamp by the door
        o = front + u * (hx * rnd.uniform(-0.8, 0.8)) + V((0, 0, 2.45))
        leaf(S, o, u, -v, 0.26, 0.0, 0.3, 0.14, "lamp")
        if math.hypot(o.x, o.y) < 690:
            pf.glow((o - v * 1.6).x, (o - v * 1.6).y, o.z + 0.3, 2.6, 0.9)
    for side in (-1, 1):
        if rnd.random() < 0.6 and ly > 3.6:
            o = V((cx, cy, floor + (storeys - 1) * 2.75)) + u * (side * hx) + v * rnd.uniform(-hy * 0.4, hy * 0.2)
            if gz((o + u * side).x, (o + u * side).y) < o.z + 0.7:
                window(S, o, v * side, u * side, 0.65, 1.0, 0.95, trim, rnd.random() < 0.4, lit())


def terrace(S, cx, cy, ang, lx, ly, floor, col, h_house):
    """A walled terrace in front of a house, with a parasol, sometimes a small pool."""
    u, v = V((math.cos(ang), math.sin(ang), 0)), V((-math.sin(ang), math.cos(ang), 0))
    d = rnd.uniform(2.2, 3.4)
    c = V((cx, cy, 0)) - v * (ly / 2 + d / 2)
    hx, hy = lx / 2 - 0.1, d / 2
    base = min(gz((c + u * a + v * b).x, (c + u * a + v * b).y) for a in (-hx, hx) for b in (-hy, hy)) - 0.8
    base = min(base, floor - 0.6)
    loft(S.bm, [chamf(c.x, c.y, u, v, hx, hy, base), chamf(c.x, c.y, u, v, hx, hy, floor - 0.04)], S.m(col), cap=False)
    S.face(chamf(c.x, c.y, u, v, hx, hy, floor - 0.04), rnd.choice(("deck", "white2", "paving", "lime")))
    for a, b in (((-hx, -hy), (hx, -hy)), ((-hx, -hy), (-hx, hy)), ((hx, -hy), (hx, hy))):
        p = c + u * a[0] + v * a[1]
        q = c + u * b[0] + v * b[1]
        pf.beam(S.bm, V((p.x, p.y, floor + 0.4)), V((q.x, q.y, floor + 0.4)), 0.22, 0.85, mat=S.m(col))
    k = rnd.random()
    if k < 0.13 and hx > 1.6:
        pc = c + u * rnd.uniform(-0.4, 0.4)
        loft(S.bm, [chamf(pc.x, pc.y, u, v, hx * 0.55, hy - 0.45, floor - 0.02), chamf(pc.x, pc.y, u, v, hx * 0.55, hy - 0.45, floor + 0.05)], S.m("pool"), cap=False)
        S.face(chamf(pc.x, pc.y, u, v, hx * 0.55, hy - 0.45, floor + 0.05), "pool")
    elif k < 0.48:
        q = c + u * rnd.uniform(-hx * 0.5, hx * 0.5)
        parasol(S, q.x, q.y, floor, rnd.uniform(0.9, 1.35))
    elif k < 0.6:
        q = c + u * rnd.uniform(-hx * 0.7, hx * 0.7) - v * (hy - 0.4)
        pot(S, q.x, q.y, floor, rnd.uniform(0.26, 0.34))


def flight(S, x, y, ang, z0, z1, width=1.3, col="white"):
    """White steps with a solid side, climbing along ang."""
    t = V((math.cos(ang), math.sin(ang), 0))
    s = V((-t.y, t.x, 0))
    n = max(2, int(abs(z1 - z0) / 0.24))
    for i in range(n):
        a, b = V((x, y, 0)) + t * (i * 0.34), V((x, y, 0)) + t * ((i + 1) * 0.34)
        z = z0 + (z1 - z0) * (i + 1) / n
        low = min(gz(a.x, a.y), gz(b.x, b.y), z0) - 0.6
        loft(S.bm, [[V((p.x, p.y, zz)) for p in (a - s * width / 2, b - s * width / 2, b + s * width / 2, a + s * width / 2)] for zz in (low, z)], S.m(col))


# ---------------------------------------------------------------- the map
def segdist(x, y, a, b):
    ax, ay, dx, dy = a[0], a[1], b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-9)))
    return math.hypot(x - ax - t * dx, y - ay - t * dy)


class Near:
    """What is taken on the ground: house discs, path segments, pools."""
    def __init__(self, mp):
        self.cells, self.discs, self.pools = {}, {}, []
        for r in mp.roads:
            for a, b in zip(r["p"], r["p"][1:]):
                L = math.dist(a, b)
                for i in range(int(L / 8) + 2):
                    t = min(1.0, i * 8 / max(L, 1e-9))
                    k = (int((a[0] + (b[0] - a[0]) * t) // 20), int((a[1] + (b[1] - a[1]) * t) // 20))
                    s = self.cells.setdefault(k, [])
                    if (a, b, r) not in s:
                        s.append((a, b, r))
        for a in mp.areas:
            if a["k"] == "pool":
                xs, ys = [p[0] for p in a["p"]], [p[1] for p in a["p"]]
                self.pools.append((min(xs) - 1, min(ys) - 1, max(xs) + 1, max(ys) + 1))

    def road(self, x, y, m):
        i, j = int(x // 20), int(y // 20)
        return any(segdist(x, y, a, b) < m for di in (-1, 0, 1) for dj in (-1, 0, 1) for a, b, r in self.cells.get((i + di, j + dj), []))

    def pool(self, x, y, m=0.0):
        return any(a - m < x < c + m and b - m < y < d + m for a, b, c, d in self.pools)

    def put(self, x, y, r):
        self.discs.setdefault((int(x // 20), int(y // 20)), []).append((x, y, r))

    def house(self, x, y, r):
        i, j = int(x // 20), int(y // 20)
        return any((x - a) ** 2 + (y - b) ** 2 < (r + c) ** 2 for di in (-1, 0, 1) for dj in (-1, 0, 1) for a, b, c in self.discs.get((i + di, j + dj), []))


def box_of(p):
    """The smallest rectangle round a footprint: centre, angle, length, width."""
    best = None
    for a, b in zip(p, p[1:] + p[:1]):
        if math.dist(a, b) < 0.5:
            continue
        g = math.atan2(b[1] - a[1], b[0] - a[0])
        c, s = math.cos(g), math.sin(g)
        us, vs = [q[0] * c + q[1] * s for q in p], [-q[0] * s + q[1] * c for q in p]
        area = (max(us) - min(us)) * (max(vs) - min(vs))
        if best is None or area < best[0]:
            mu, mv = (max(us) + min(us)) / 2, (max(vs) + min(vs)) / 2
            best = (area, mu * c - mv * s, mu * s + mv * c, g, max(us) - min(us), max(vs) - min(vs))
    return best[1:] if best else None


def facing(x, y, ang, lx, ly):
    """Turn a rectangle by quarter turns so that its front (local -y) looks down the slope."""
    gx, gy = grad(x, y, 6)
    if math.hypot(gx, gy) < 0.05:
        gx, gy = 0.0, 1.0                                            # flat ground: fronts to the south, the caldera
    best = None
    for k in range(4):
        a = ang + k * math.pi / 2
        s = (-math.sin(a)) * gx + math.cos(a) * gy                   # local +y (the back) should point uphill
        if best is None or s > best[0]:
            best = (s, a, lx if k % 2 == 0 else ly, ly if k % 2 == 0 else lx)
    return best[1:]


def pick_col():
    return rnd.choices(("white", "white2", "lime", "cream", "ochre", "pink", "terra", "stonet"), (40, 12, 9, 17, 11, 9, 2, 1.5))[0]


def keep_clear(x, y):
    """The plots of the churches, the windmills, the castle and the camera of the photograph."""
    if math.hypot(x - CAM[0], y - CAM[1]) < 11:
        return True
    return any(math.hypot(x - a, y - b) < r for a, b, r in ((108.6, -37, 6), (99.6, -29, 9), (112, -18, 7), (79, -30, 8), (-242, 27, 8), (-273, 37, 7), (-207, 31, 7), (-262, -72, 22), (109, 81, 12), (91, 15, 7), (-240, 12, 8))) or hero_wedge(x, y)


def hero_wedge(x, y):
    """The slope between the camera and the water, south of the bell tower: kept low, as the photograph shows."""
    dx, dy = x - CAM[0], y - CAM[1]
    d = math.hypot(dx, dy)
    b = math.degrees(math.atan2(dx, dy)) % 360
    return d < 46 and 196 < b < 252 or d < 210 and 188 < b < 229 and above(x, y) < 119      # left of the bell tower: bare red cliff


def hangs(x, y, ang, w, d):
    """A plot on the cliff face, where a house would hang in the air or sink into the rock."""
    u, v = V((math.cos(ang), math.sin(ang), 0)), V((-math.sin(ang), math.cos(ang), 0))
    zz = [gz(x + u.x * a + v.x * b, y + u.y * a + v.y * b) for a in (-w / 2, w / 2) for b in (-d / 2, d / 2)]
    if max(zz) - min(zz) > 4.4:
        return True
    if x < -340:                                                     # Ammoudi, on its quay
        return False
    slope, a = math.hypot(*grad(x, y, 7)), above(x, y)
    return a < 80 and slope > 0.5 or x > 260 and a < 104 and slope > 0.3


def houses(mp, S, near):
    n = 0
    for b in mp.buildings:
        p = [tuple(q[:2]) for q in b["p"]]
        cx0, cy0 = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        if math.hypot(cx0, cy0) >= R_IN or b.get("mm") == "windmill" or keep_clear(cx0, cy0):
            continue
        bx = box_of(p)
        if not bx:
            continue
        cx, cy, ang, lx, ly = bx
        if lx < 2 or ly < 2:
            continue
        ang, lx, ly = facing(cx, cy, ang, lx, ly)
        u, v = V((math.cos(ang), math.sin(ang), 0)), V((-math.sin(ang), math.cos(ang), 0))
        nx, ny = max(1, round(lx / 8.5)), max(1, round(ly / 9.0))
        main = pick_col()
        for i in range(nx):
            for j in range(ny):
                w, d = lx / nx, ly / ny
                c = V((cx, cy, 0)) + u * (-lx / 2 + w * (i + 0.5)) + v * (-ly / 2 + d * (j + 0.5))
                floor = max(gz(c.x - v.x * d / 2, c.y - v.y * d / 2), gz(c.x, c.y) - 1.4)
                if above(c.x, c.y) < 0.8 or hangs(c.x, c.y, ang, w, d):
                    continue
                low = above(c.x, c.y) < 20 or math.hypot(c.x - CAM[0], c.y - CAM[1]) < 40
                h = rnd.uniform(2.8, 3.6) if low or rnd.random() < 0.62 else rnd.uniform(5.2, 5.9)
                col = main if rnd.random() < 0.7 else pick_col()
                unit(S, c.x, c.y, ang, w + 0.1, d + 0.1, floor, h, col)
                near.put(c.x, c.y, min(w, d) / 2)
                if j == 0 and rnd.random() < 0.28 and not near.road(c.x - v.x * (d / 2 + 2), c.y - v.y * (d / 2 + 2), 2.5):
                    terrace(S, c.x, c.y, ang, w, d, floor, col, h)
                n += 1
    return n


def infill(mp, S, near):
    """The cave houses that step down the cliff below the mapped ones, and fill the gaps of the top street."""
    n = 0
    y = -118.0
    while y < 66:
        x = -232.0
        while x < 330:
            px, py = x + rnd.uniform(-2.0, 2.0), y + rnd.uniform(-2.8, 2.8)
            x += rnd.uniform(5.6, 7.6)
            a = above(px, py)
            dense = -170 < px < 175
            low = 84 if dense else 100
            if a < low or (py > 5 and rnd.random() < 0.55) or (a < low + 12 and rnd.random() < 0.55) or rnd.random() < (0.08 if dense else 0.35):
                continue
            if keep_clear(px, py) or near.road(px, py, 3.4) or near.pool(px, py, 2.5) or near.house(px, py, 2.3):
                continue
            gx, gy = grad(px, py, 6)
            ang = math.atan2(gy, gx) - math.pi / 2 if math.hypot(gx, gy) > 0.08 else 0.0
            ang += rnd.uniform(-0.18, 0.18)
            w, d = rnd.uniform(4.4, 7.4), rnd.uniform(4.2, 6.2)
            fx, fy = math.sin(ang), -math.cos(ang)
            floor = max(gz(px + fx * d / 2, py + fy * d / 2), gz(px, py) - 1.6)
            h = rnd.uniform(2.8, 3.5) if rnd.random() < 0.8 else rnd.uniform(5.0, 5.6)
            if math.hypot(px - CAM[0], py - CAM[1]) < 45:
                h = 2.8
            if hangs(px, py, ang, w, d):
                continue
            col = pick_col()
            unit(S, px, py, ang, w, d, floor, h, col, rnd.choices(("parapet", "vault", "dome", "flat"), (34, 46, 7, 13))[0])
            near.put(px, py, min(w, d) / 2)
            if rnd.random() < 0.5 and not near.road(px + fx * (d / 2 + 2), py + fy * (d / 2 + 2), 2.5):
                terrace(S, px, py, ang, w, d, floor, col, h)
            if rnd.random() < 0.14:
                sx, sy = px + math.cos(ang) * (w / 2 + 0.9) + fx * d / 2, py + math.sin(ang) * (w / 2 + 0.9) + fy * d / 2
                if not near.road(sx, sy, 2.0):
                    flight(S, sx, sy, ang + math.pi / 2, floor, floor + 2.9, 1.2, col)
            n += 1
        y += 6.4
    return n


# ---------------------------------------------------------------- churches
def cross(S, x, y, z, s=1.0, k="lime"):
    pf.beam(S.bm, V((x, y, z)), V((x, y, z + 1.25 * s)), 0.17 * s, mat=S.m(k))
    pf.beam(S.bm, V((x - 0.4 * s, y, z + 0.82 * s)), V((x + 0.4 * s, y, z + 0.82 * s)), 0.16 * s, mat=S.m(k))


def drum_dome(S, x, y, z, r, drum, col="dome", walls="lime", rise=0.86):
    """An eight sided drum with arched windows, a white lip, the dome with its small lugs, and a cross."""
    ring = lambda rr, zz: [V((x, y, zz)) + pol(rr, 22.5 + 45 * i) for i in range(8)]
    loft(S.bm, [ring(r * 1.07, z), ring(r * 1.07, z + drum), ring(r * 1.14, z + drum + 0.08), ring(r * 1.14, z + drum + 0.3), ring(r, z + drum + 0.34)], S.m(walls))
    for i in range(8):
        a = 45 * i
        n = pol(1, a)
        o = V((x, y, z + 0.5)) + n * (r * 1.07 * math.cos(math.radians(22.5)))
        t = V((-n.y, n.x, 0))
        window(S, o, t, n, min(0.85, r * 0.24), 0.2, drum - 0.9, "lime" if i % 2 else "blue", True, i == 2)
    z1 = z + drum + 0.3
    dome(S.bm, x, y, z1, r * 0.99, r * rise, 40, 10, S.m(col))
    for i in range(8):
        q = V((x, y, z1 + r * rise * 0.52)) + pol(r * 0.85, 45 * i + 22)
        blob(S, q.x, q.y, q.z, 0.14, col, 5, 1.0)
    top = z1 + r * rise
    prism(S.bm, (x, y, top - 0.1), (x, y, top + 0.4), 0.22, 0.12, n=8, mat=S.m("lime"))
    cross(S, x, y, top + 0.35)
    return top + 1.6


def arched_wall(S, o, t, n, width, height, arches, thick, col, z0=0.0):
    """A wall with round headed openings cut through it: arches = [(centre along, sill, width, height)]."""
    b = S.bm
    idx = S.m(col)
    xs = sorted({-width / 2, width / 2, *[c + s * w / 2 for c, _, w, _ in arches for s in (-1, 1)]})
    def quad(a0, a1, c0, c1):
        if a1 - a0 < 1e-3 or c1 - c0 < 1e-3:
            return
        loft(b, [[o + t * a + n * d + V((0, 0, z0 + c)) for a, d in ((a0, -thick / 2), (a1, -thick / 2), (a1, thick / 2), (a0, thick / 2))] for c in (c0, c1)], idx)
    for a0, a1 in zip(xs, xs[1:]):
        hole = next(((c, s, w, h) for c, s, w, h in arches if c - w / 2 - 1e-6 <= a0 and a1 <= c + w / 2 + 1e-6), None)
        if not hole:
            quad(a0, a1, 0, height)
            continue
        c, s, w, h = hole
        quad(a0, a1, 0, s)
        r, k = w / 2, 10
        for i in range(k):
            p0, p1 = a0 + (a1 - a0) * i / k, a0 + (a1 - a0) * (i + 1) / k
            y0, y1 = (s + h - r + math.sqrt(max(0.0, r * r - (p - c) ** 2)) for p in (p0, p1))
            loft(b, [[o + t * a + n * d + V((0, 0, z0 + cc)) for a, cc, d in ((p0, y0, -thick / 2), (p1, y1, -thick / 2), (p1, y1, thick / 2), (p0, y0, thick / 2))],
                     [o + t * a + n * d + V((0, 0, z0 + height)) for a, d in ((p0, -thick / 2), (p1, -thick / 2), (p1, thick / 2), (p0, thick / 2))]], idx)


def bell(S, x, y, z, s=1.0):
    lathe(S.bm, [(0.46 * s, z), (0.36 * s, z + 0.12 * s), (0.28 * s, z + 0.45 * s), (0.2 * s, z + 0.66 * s), (0.03, z + 0.72 * s)], x, y, 12, S.m("bell"), True)
    prism(S.bm, (x - 0.9 * s, y, z + 0.8 * s), (x + 0.9 * s, y, z + 0.8 * s), 0.05, n=5, mat=S.m("stone"))


def gable_belfry(S, x, y, z, ang, col="lime"):
    """The white bell wall with two bells below and one above (refs cc_21)."""
    t, n, o = V((math.cos(ang), math.sin(ang), 0)), V((math.sin(ang), -math.cos(ang), 0)), V((x, y, z))
    arched_wall(S, o, t, n, 4.4, 2.9, [(-0.95, 0.35, 1.15, 2.1), (0.95, 0.35, 1.15, 2.1)], 0.6, col)
    arched_wall(S, o, t, n, 2.3, 2.4, [(0.0, 0.3, 1.05, 1.75)], 0.55, col, 2.9)
    loft(S.bm, [[o + t * a + n * d + V((0, 0, c)) for a, d in ((-2.35, -0.38), (2.35, -0.38), (2.35, 0.38), (-2.35, 0.38))] for c in (2.9, 3.08)], S.m(col))
    for a, c in ((-2.15, 3.08), (2.15, 3.08), (-1.0, 5.3), (1.0, 5.3)):
        q = o + t * a
        prism(S.bm, (q.x, q.y, z + c), (q.x, q.y, z + c + 0.75), 0.2, 0.02, n=6, mat=S.m(col))
    vault(S, x, y, t, n, 0.85, 0.3, z + 5.25, 0.55, col, 8)
    for a, c in ((-0.95, 1.25), (0.95, 1.25), (0.0, 3.85)):
        q = o + t * a
        bell(S, q.x, q.y, z + c, 0.8)
    cross(S, x, y, z + 5.8, 0.85)


def bell_tower(S, x, y, z):
    """The small tower of the famous view: round piers with arches round a bell, an eight sided open lantern, a ribbed blue cap."""
    h1 = 3.4
    for a in (45, 135, 225, 315):
        q = V((x, y, 0)) + pol(2.05, a)
        prism(S.bm, (q.x, q.y, z - 3.0), (q.x, q.y, z + h1), 0.52, 0.48, n=14, mat=S.m("lime"), cap=True)
        prism(S.bm, (q.x, q.y, z + h1 - 0.5), (q.x, q.y, z + h1 - 0.38), 0.56, n=14, mat=S.m("blue"))
    for a in (0, 90, 180, 270):
        n = pol(1, a)
        t = V((-n.y, n.x, 0))
        arched_wall(S, V((x, y, z)) + n * 1.45, t, n, 2.9, 1.9, [(0.0, 0.0, 2.15, 1.45)], 0.42, "lime", h1)
    ring = lambda r, zz: [V((x, y, zz)) + pol(r, 22.5 + 45 * i) for i in range(8)]
    loft(S.bm, [ring(2.05, z + h1 + 1.9), ring(2.12, z + h1 + 2.08)], S.m("lime"))
    z2 = z + h1 + 2.08
    for i in range(8):
        n = pol(1, 45 * i)
        t = V((-n.y, n.x, 0))
        arched_wall(S, V((x, y, z2)) + n * 1.62, t, n, 1.34, 2.5, [(0.0, 0.25, 0.72, 1.85)], 0.26, "lime")
        q = V((x, y, 0)) + pol(1.82, 45 * i + 22.5)
        prism(S.bm, (q.x, q.y, z2), (q.x, q.y, z2 + 2.5), 0.07, n=5, mat=S.m("stone"))
    loft(S.bm, [ring(1.9, z2 + 2.5), ring(2.0, z2 + 2.68)], S.m("lime"))
    loft(S.bm, [ring(2.06, z2 + 2.68), ring(2.02, z2 + 2.86)], S.m("blue"))
    z3 = z2 + 2.86
    for i in range(8):                                                # the cap: eight ribs, every other bay open
        a = 45 * i
        pts = [(1.72 * math.cos(math.radians(k * 15)), z3 + 2.0 * math.sin(math.radians(k * 15))) for k in range(7)]
        for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
            w = 22.5 if i % 2 == 0 else 7.0
            q = [V((x, y, zz)) + pol(max(r, 0.06), a + s * w) for r, zz, s in ((r0, z0, -1), (r0, z0, 1), (r1, z1, 1), (r1, z1, -1))]
            S.face(q, "dome", True)
    lathe(S.bm, [(0.65, z3 + 1.83), (0.34, z3 + 2.05), (0.06, z3 + 2.14)], x, y, 12, S.m("dome"), True)
    cross(S, x, y, z3 + 2.1, 1.05)
    bell(S, x, y, z + 2.15, 1.25)
    return z3 + 3.4


def church_body(S, x, y, floor, ang, w, d, h, col="lime", roof_dome=None, arch=1.5):
    """A hall with a barrel roof, an arched blue door in its front and round headed side windows."""
    unit(S, x, y, ang, w, d, floor, h, col, "flat", openings=False)
    u, v = V((math.cos(ang), math.sin(ang), 0)), V((-math.sin(ang), math.cos(ang), 0))
    vault(S, x, y, u, v, w / 2 - 0.2, d / 2 + 0.06, floor + h + 0.1, arch, col, 24)
    front = V((x, y, floor)) - v * (d / 2 + 0.07)
    door(S, front, u, -v, 1.3, 2.5, "blue")
    for s in (-1, 1):
        window(S, front + u * (s * (w / 2 - 1.3)), u, -v, 0.75, 1.1, 1.4, "blue", True)
        for b in (-0.25, 0.25):
            window(S, V((x, y, floor)) + u * (s * w / 2) + v * (b * d), v * s, u * s, 0.7, 1.2, 1.3, "lime", True, True)


def hero_group(S):
    """The two blue domes, the bell tower and their courts, as the 2025 photograph shows them."""
    # the bell tower, nearest to the camera
    f = gz(108.6, -37) + 0.4
    unit(S, 108.6, -37.0, math.radians(-53), 6.6, 6.0, f - 3.2, 3.2, "lime", "parapet", "blue")
    tip_b = bell_tower(S, 108.6, -37.0, f + 0.1)
    # the church with the big dome, just right of it
    g = gz(99.6, -29.5) + 0.3
    ang = math.radians(-53)
    church_body(S, 99.6, -29.5, g - 0.4, ang, 9.0, 9.6, 4.4, arch=1.8)
    unit(S, 99.6, -29.5, ang, 7.4, 7.4, g - 0.4, 6.0, "lime", "flat", openings=False)
    tip_a = drum_dome(S, 99.6, -29.5, g + 5.5, 3.8, 3.0)
    u, v = V((math.cos(ang), math.sin(ang), 0)), V((-math.sin(ang), math.cos(ang), 0))
    vault(S, 97.0, -38.5, u, v, 3.0, 2.8, g + 0.9, 1.9, "lime", 24)
    unit(S, 97.0, -38.5, ang, 6.2, 5.6, g - 1.8, 2.7, "lime", "flat", "blue")
    # the higher church behind, with its own dome
    k = gz(79, -30) + 1.0
    church_body(S, 79.0, -30.0, k, ang, 8.0, 8.6, 4.8, arch=1.7)
    unit(S, 79.0, -30.0, ang, 6.2, 6.2, k, 6.8, "lime", "flat", openings=False)
    drum_dome(S, 79.0, -30.0, k + 6.7, 3.3, 3.4)
    for x, y, z in ((104.0, -41.0, g + 0.5), (95.0, -34.0, g + 0.5), (111.0, -33.0, g + 0.5), (84.0, -34.0, k + 0.5), (112.0, -42.0, f + 0.5)):
        pf.glow(x, y, z + 3.0, 3.0, 1.4)
    # the white vaulted roofs and terraces in front of them, each lower than the one behind
    for x, y, w, d, drop, roof in ((117.0, -34.0, 6.5, 5.5, 9.5, "vault"), (116.0, -45.0, 7.0, 6.0, 12.0, "vault"), (105.0, -48.0, 6.0, 5.5, 13.0, "parapet"),
                                   (120.0, -26.0, 5.5, 5.0, 8.0, "parapet"), (95.0, -50.0, 5.5, 5.0, 13.0, "dome"), (108.0, -58.0, 6.5, 5.5, 17.0, "vault"),
                                   (86.0, -45.0, 6.0, 5.5, 11.0, "vault"), (124.0, -40.0, 5.0, 5.0, 12.0, "vault")):
        floor = min(gz(x, y), 9.0 - drop - 2.9)
        unit(S, x, y, ang, w, d, floor, max(2.8, gz(x, y) - floor + 1.6), "lime", roof)
        terrace(S, x, y, ang, w, d, floor + max(2.8, gz(x, y) - floor + 1.6) - 2.8, "lime", 2.8)
    return tip_a, tip_b


def small_church(S, x, y, ang, col="lime", domecol="dome", r=2.4):
    floor = max(gz(x, y), gz(x + math.sin(ang) * 3.5, y - math.cos(ang) * 3.5))
    church_body(S, x, y, floor, ang, 5.4, 7.0, 3.6, col, arch=1.2)
    u, v = V((math.cos(ang), math.sin(ang), 0)), V((-math.sin(ang), math.cos(ang), 0))
    unit(S, x + v.x, y + v.y, ang, 4.6, 4.6, floor, 4.8, col, "flat", openings=False)
    drum_dome(S, x + v.x, y + v.y, floor + 4.9, r, 2.0, domecol, col)
    q = V((x, y, 0)) - v * 3.4 + u * 1.7
    gable_belfry(S, q.x, q.y, floor + 3.6, ang, col)


# ---------------------------------------------------------------- windmills, castle
def windmill(S, x, y, r, h, sails):
    z = min(gz(x + a, y + b) for a in (-r, r) for b in (-r, r)) - 0.5
    f = gz(x, y)
    lathe(S.bm, [(r * 1.04, z), (r, f + 0.6), (r * 0.93, f + h)], x, y, 24, S.m("lime"), True)
    lathe(S.bm, [(r * 1.1, f + h - 0.15), (r * 1.1, f + h + 0.18), (r * 0.62, f + h + r * 0.62), (r * 0.12, f + h + r * 1.08), (0.05, f + h + r * 1.28)], x, y, 24, S.m("thatch"), False)
    n = V((-0.62, -0.78, 0)).normalized()                  # the sails face south-west, over the sea
    t = V((-n.y, n.x, 0))
    for zz, a in ((h * 0.55, -0.6), (h * 0.8, 0.5)):
        o = V((x, y, f + zz)) + n * (r * 0.97)
        leaf(S, o, t, n, 0.55, -0.35, 0.7, 0.05, "glass", False)
    door(S, V((x, y, f)) - n * r * 1.02, -t, -n, 0.9, 1.9, "wood")
    c = V((x, y, f + h - 0.9)) + n * (r + 1.5)
    prism(S.bm, V((x, y, f + h - 0.9)) + n * (r * 0.5), c + n * 0.5, 0.17, n=6, mat=S.m("sail"))
    tips = []
    for i in range(12):
        a = math.pi * 2 * i / 12
        d = t * math.cos(a) + V((0, 0, 1)) * math.sin(a)
        e = c + d * sails
        tips.append(e)
        prism(S.bm, c, e, 0.08, 0.05, n=5, mat=S.m("sail"))
        pf.beam(S.bm, c + n * 0.5, e, 0.025, mat=S.m("stone"))
    for a, b in zip(tips, tips[1:] + tips[:1]):
        pf.beam(S.bm, a, b, 0.03, mat=S.m("stone"))


def broken_wall(S, pts, base, top, thick, k, jag=1.4):
    for a, b in zip(pts, pts[1:]):
        a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
        t = (b - a).normalized()
        n = V((-t.y, t.x, 0))
        m = max(1, int((b - a).length / 1.6))
        for i in range(m):
            p, q = a.lerp(b, i / m), a.lerp(b, (i + 1) / m)
            h = top + nz(p.x, p.y, 3.0, 4.0) * jag * 2.2
            loft(S.bm, [[V((w.x, w.y, zz)) for w in (p - n * thick / 2, q - n * thick / 2, q + n * thick / 2, p + n * thick / 2)] for zz in (base, h)], S.m(k))


def castle(S, mp):
    """The ruin of the Venetian castle at the west end: a viewing platform, broken tower walls of dark red stone, old vaults below."""
    cx, cy = -262.0, -72.0
    ring = [(cx + 0.8 * r * math.cos(a), cy + 0.58 * r * math.sin(a)) for a, r in zip([math.radians(36 * i) for i in range(10)], [17, 19, 15, 18, 16, 20, 17, 14, 18, 16])]
    top = gz(cx, cy) + 4.0
    base = min(gz(x, y) for x, y in ring) - 1.0
    loft(S.bm, [[V((x + (x - cx) * 0.1, y + (y - cy) * 0.1, base)) for x, y in ring], [V((x, y, top)) for x, y in ring]], S.m("r_tan"), cap=False)
    S.face([V((x, y, top)) for x, y in ring], "deck")
    broken_wall(S, ring[3:10] + ring[:1], top - 0.2, top + 1.0, 0.8, "stonet", 0.15)
    broken_wall(S, [(cx - 13, cy - 2), (cx - 13, cy - 11), (cx - 3, cy - 11), (cx - 3, cy - 6)], top - 0.3, top + 5.5, 1.3, "stone", 1.5)
    broken_wall(S, [(cx - 3, cy - 11), (cx + 8, cy - 9)], top - 0.3, top + 3.0, 1.1, "stonet", 1.2)
    broken_wall(S, [(cx + 10, cy - 7), (cx + 13, cy - 1)], top - 0.3, top + 2.2, 0.9, "stone", 1.0)
    for x, y, w in ((cx - 10, cy - 11.75, 1.1), (cx - 6, cy - 11.75, 1.0)):
        leaf(S, V((x, y, top)), V((1, 0, 0)), V((0, -1, 0)), w, 1.2, 2.0, 0.02, "glass")
    for i in range(22):                                             # roofless houses and cave mouths on the slope below
        a = rnd.uniform(math.pi * 0.95, math.pi * 2.0)
        r = rnd.uniform(22, 44)
        x, y = cx + r * math.cos(a), cy + r * 0.8 * math.sin(a)
        if above(x, y) < 18 or mp.in_water(x, y):
            continue
        g = gz(x, y)
        w, d = rnd.uniform(4, 7), rnd.uniform(3, 5)
        k = rnd.choice(("stone", "stone", "stonet"))
        broken_wall(S, [(x - w / 2, y + d / 2), (x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2)], g - 2.0, g + rnd.uniform(0.8, 2.6), 0.6, k, 0.8)
        leaf(S, V((x, y - d / 2 - 0.32, g - 0.9)), V((1, 0, 0)), V((0, -1, 0)), 1.6, 0.0, 1.7, 0.02, "glass")
    for i in range(16):
        x, y = cx + rnd.uniform(-9, 11), cy + rnd.uniform(-5, 9)
        pf.stand(x, y, top + 0.02, rnd.uniform(220, 290))


# ---------------------------------------------------------------- Ammoudi, the stairs, boats, the islet
def ammoudi(S, mp, near):
    x = -468.0
    while x < -366:
        w = rnd.uniform(6.5, 10.0)
        y = -70.0
        while y > -125 and not mp.in_water(x, y - 7.5):             # find the quay edge
            y -= 1.0
        if y > -125:
            col = rnd.choice(("white", "white", "lime", "cream", "ochre", "pink", "white2", "terra"))
            floor = SEA + 1.5
            unit(S, x, y + 5.0, 0.0, w, 5.5, floor, rnd.choice((3.0, 3.2, 5.6)), col, rnd.choice(("parapet", "vault", "flat")), base=SEA - 2.0)
            near.put(x, y + 5.0, 3.0)
            loft(S.bm, [rect(x, y + 0.6, w + 0.8, 3.6, SEA - 2.0), rect(x, y + 0.6, w + 0.8, 3.6, floor - 0.05)], S.m("stonet"))
            for i in range(int(w / 2.6)):
                parasol(S, x - w / 2 + 1.5 + 2.6 * i, y + 0.6, floor - 0.05, 1.15)
                px = x - w / 2 + 2.3 + 2.6 * i
                if not any(mp.in_water(px + e, y - 0.4) or mp.in_water(px, y - 1.5) for e in (-1.0, 0.0, 1.0)):
                    pf.stand(px, y - 0.4, floor, 180)
            if rnd.random() < 0.6:
                unit(S, x + rnd.uniform(-2, 2), y + 12.0, 0.0, w * 0.7, 5.0, max(gz(x, y + 10), SEA + 4.5), 3.0, rnd.choice(("white", "cream", "lime")))
        x += w + 0.4


def stairs(S, mp):
    """The stone stairways that zigzag down the cliff: a pale bed with low walls, along the mapped steps."""
    for r in mp.roads:
        if r["k"] != "steps" and not (r["k"] in ("footway", "path") and any(above(*p[:2]) < 70 for p in r["p"])):
            continue
        pts = [V((p[0], p[1], 0)) for p in r["p"]]
        for a, b in zip(pts, pts[1:]):
            m = max(1, int((b - a).length / 4))
            for i in range(m):
                p, q = a.lerp(b, i / m), a.lerp(b, (i + 1) / m)
                if math.hypot(p.x, p.y) > R_IN or not (2 < above(p.x, p.y) < 100) or q == p:
                    continue
                p.z, q.z = gz(p.x, p.y), gz(q.x, q.y)
                t = (q - p).normalized()
                n = V((-t.y, t.x, 0)).normalized()
                pf.beam(S.bm, p + V((0, 0, 0.5)), q + V((0, 0, 0.5)), 2.4, 1.5, mat=S.m("stonet"))
                for s in (-1, 1):
                    pf.beam(S.bm, p + n * (s * 1.25) + V((0, 0, 1.5)), q + n * (s * 1.25) + V((0, 0, 1.5)), 0.4, 0.8, mat=S.m("stonet"))


def boat_mesh(S, kind, x=0.0, y=0.0, z=0.0, a=0.0):
    """+x forward. kind: caique, yacht, cat."""
    f, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    o = V((x, y, z))

    def hull(off, L, B, k, deck="hull"):
        plan = [(-L / 2, -B / 2), (L * 0.18, -B / 2), (L / 2, 0), (L * 0.18, B / 2), (-L / 2, B / 2)]
        keel = [o + f * (u * 0.82) + s * (off + v * 0.45) + V((0, 0, -0.5)) for u, v in plan]
        gun = [o + f * u + s * (off + v) + V((0, 0, 0.85)) for u, v in plan]
        loft(S.bm, [keel, gun], S.m(k), cap=False)
        S.face(gun, deck)
    if kind == "cat":
        hull(-2.6, 13.0, 1.8, "hull")
        hull(2.6, 13.0, 1.8, "hull")
        loft(S.bm, [[o + f * u + s * v + V((0, 0, c)) for u, v in ((-5, -2.9), (2, -2.9), (2, 2.9), (-5, 2.9))] for c in (0.8, 1.15)], S.m("hull"))
        loft(S.bm, [[o + f * u + s * v + V((0, 0, c)) for u, v in ((-3.5, -2.2), (0.8, -2.2), (0.8, 2.2), (-3.5, 2.2))] for c in (1.1, 2.4)], S.m("glass"))
        loft(S.bm, [[o + f * u + s * v + V((0, 0, c)) for u, v in ((-3.8, -2.4), (1.1, -2.4), (1.1, 2.4), (-3.8, 2.4))] for c in (2.4, 2.6)], S.m("hullr" if int(x) % 2 else "hull"))
    elif kind == "yacht":
        hull(0.0, 12.0, 3.6, "hull")
        loft(S.bm, [[o + f * u + s * v + V((0, 0, c)) for u, v in ((-3.5, -1.1), (1.5, -0.9), (1.5, 0.9), (-3.5, 1.1))] for c in (0.85, 1.7)], S.m("hull"))
    else:
        hull(0.0, 6.5, 2.4, "hullb" if int(x) % 3 else "hullr", "deck")
        loft(S.bm, [[o + f * u + s * v + V((0, 0, c)) for u, v in ((-2.0, -0.7), (-0.4, -0.7), (-0.4, 0.7), (-2.0, 0.7))] for c in (0.8, 1.9)], S.m("hull"))
    if kind != "caique":
        top = o + V((0, 0, 15.0))
        prism(S.bm, o + V((0, 0, 1)), top, 0.11, n=5, mat=S.m("lime"))
        pf.beam(S.bm, o + V((0, 0, 2.6)), o - f * 4.5 + V((0, 0, 2.6)), 0.14, mat=S.m("lime"))
        pf.beam(S.bm, top, o + f * 6.0 + V((0, 0, 0.9)), 0.03, mat=S.m("stone"))


def boats(mp, M):
    S = Mesh(M)
    n = 0
    for x, y, k, a in ((-455, -122, "caique", 0.2), (-437, -131, "caique", 2.9), (-418, -117, "caique", 1.1), (-402, -134, "caique", 0.4), (-385, -128, "caique", 2.2), (-470, -140, "caique", 3.5),
                       (-330, -455, "cat", 0.6), (-385, -395, "yacht", 1.9), (-205, -345, "cat", 2.4), (-150, -400, "yacht", 0.9), (-60, -320, "yacht", 2.0), (60, -300, "cat", 1.2), (-100, -520, "yacht", 0.3)):
        if mp.in_water(x, y) and mp.in_water(x + 7, y) and mp.in_water(x - 7, y):
            boat_mesh(S, k, x, y, SEA, a)
            n += 1
    S.done("bg_boats")
    for i, (cx, cy, rx, ry, v, k) in enumerate(((-430, -560, 200, 90, 5.0, "cat"), (180, -430, 230, 80, 7.0, "yacht"), (-900, -480, 170, 260, 6.0, "cat"))):
        T = Mesh(M)
        boat_mesh(T, k)
        ob = T.done("bg_sailer%d" % i)
        path = [(cx + rx * math.cos(2 * math.pi * j / 40), cy + ry * math.sin(2 * math.pi * j / 40), SEA) for j in range(41)]
        if all(mp.in_water(p[0], p[1]) for p in path):
            pf.ride(ob, path, "loop", speed=v, water=True, bob=(0.05, 3.0, i))
        else:
            ob.location = (cx, cy, SEA)
            pf.log("santorini: sailer %d path touches land" % i)
    return n


def islet(S):
    """The black rock of Agios Nikolaos off the tip, with its tiny chapel."""
    cx, cy = -248.0, -448.0
    rings = []
    for lv, (rr, zz) in enumerate(((1.08, -3.0), (1.0, 2.0), (0.78, 9.0), (0.56, 12.0), (0.36, 20.0), (0.14, 24.0))):
        ring = []
        for i in range(28):
            a = 2 * math.pi * i / 28
            r = 30.0 * rr * (1 + 0.35 * nz(math.cos(a) * 3, math.sin(a) * 3, lv * 0.7, 1.0))
            ring.append(V((cx + r * math.cos(a), cy + r * 1.25 * math.sin(a), SEA + zz * (1 + 0.3 * nz(a * 2, lv, 1.0, 1.0)))))
        rings.append(ring)
    loft(S.bm, rings, S.m("r_black"))
    unit(S, cx - 22, cy + 16, 0.0, 6.0, 5.0, SEA + 3.0, 3.0, "white", "vault", base=SEA)


# ---------------------------------------------------------------- the rock of the cliff
def skin(M, name, x0, x1, y0, y1, step, near=None, mp=None, far=False):
    """A rock surface laid just over the steep ground, cut level into bands of black, red, rust, grey and tan rock."""
    S = Mesh(M)
    bm = S.bm
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    Z, A = {}, {}
    for j in range(ny):
        for i in range(nx):
            x, y = x0 + i * step, y0 + j * step
            Z[i, j] = gz(x, y)
            A[i, j] = Z[i, j] - SEA
    verts = {}

    def vert(i, j):
        if (i, j) not in verts:
            x, y = x0 + i * step, y0 + j * step
            gx, gy = grad(x, y, step)
            s = math.hypot(gx, gy)
            nxv, nyv = (-gx / s, -gy / s) if s > 1e-3 else (0.0, 0.0)
            if A[i, j] < 0.5:
                verts[i, j] = bm.verts.new((x, y, SEA + (7.0 if far else -2.0)))
            else:
                k = (6.0 if far else 1.7) * max(0.0, nz(x, y, Z[i, j], 9.0 if not far else 90.0) + 0.5 * nz(x, y, Z[i, j] * 3, 4.0 if not far else 40.0) + 0.55)
                rib = 0.0 if far else 3.4 * abs(nz(x, y, 7.0, 19.0)) + 1.2 * abs(nz(x, y, 3.0, 7.0))
                lift = 24.0 if far else 1.0
                verts[i, j] = bm.verts.new((x + nxv * (k + rib), y + nyv * (k + rib), Z[i, j] + lift))
        return verts[i, j]
    for j in range(ny - 1):
        for i in range(nx - 1):
            c = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            hi = max(A[q] for q in c)
            rise = hi - min(A[q] for q in c)
            if hi < 0.8:
                continue
            x, y = x0 + (i + 0.5) * step, y0 + (j + 0.5) * step
            slope = rise / (step * 1.2)
            if far:
                if abs(x) < 905 and abs(y) < 905:
                    continue
            else:
                if math.hypot(x, y) > R_IN or not (slope > 0.5 or hi < 86 and slope > 0.2 or hi < 118 and slope > 0.25 and hero_wedge(x, y)):
                    continue
                if hi > 92 and paved(x, y):
                    continue
                if hi > 78 and (near.road(x, y, 3.0) or near.house(x, y, 3.5) or near.pool(x, y, 2.0)):
                    continue
            bm.faces.new([vert(*q) for q in c])
    bm.faces.ensure_lookup_table()
    levels = (3.0, 13.0, 19.0, 24.0, 31.0, 37.0, 44.0, 55.0, 66.0, 72.0, 75.0, 84.0, 90.0, 97.0, 101.0) if not far else (8.0, 30.0, 45.0, 70.0, 82.0, 115.0, 130.0, 165.0, 180.0, 230.0, 250.0)
    for lv in levels:
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, SEA + lv), plane_no=(0, 0, 1))
    near_beds = ((3, "r_black"), (13, "r_grey"), (19, "r_dark"), (24, "r_grey"), (31, "r_dark"), (37, "r_red"), (44, "r_dark"),
                 (55, "r_red"), (66, "r_rust"), (72, "r_red"), (75, "r_black"), (84, "r_dark"), (90, "r_rust"), (97, "r_grey"), (101, "r_tan"), (999, "r_rust"))
    far_beds = ((8, "r_black"), (30, "r_dark"), (45, "r_grey"), (70, "r_dark"), (82, "r_red"), (115, "r_dark"), (130, "r_grey"), (165, "r_dark"), (180, "r_rust"),
                (230, "r_dark"), (250, "r_grey"), (999, "r_tan"))
    for f in bm.faces:
        c = f.calc_center_median()
        a = c.z - SEA + (0.0 if far else 3.0 * nz(c.x, c.y, 2.0, 90.0))       # the beds dip and rise a little along the wall
        k = next(k for top, k in (far_beds if far else near_beds) if a < top)
        if not far and c.x < -215 and a > 55 and nz(c.x, c.y, 1.0, 60.0) > 0.05:
            k = "r_tan"
        f.material_index, f.smooth = S.m(k), True
    bm.normal_update()
    up = [f for f in bm.faces if f.normal.z < 0]
    bmesh.ops.reverse_faces(bm, faces=up)
    return S.done(name)


def plants(mp, S, near):
    n = 0
    for i in range(9000):
        x, y = rnd.uniform(-420, 420), rnd.uniform(-330, 40)
        a = above(x, y)
        if not (6 < a < 118) or math.hypot(x, y) > R_IN:
            continue
        gx, gy = grad(x, y)
        if math.hypot(gx, gy) < 0.3 or near.road(x, y, 2.5) or near.house(x, y, 1.5) or nz(x, y, 2.0, 45.0) < -0.12 or hero_wedge(x, y) and a > 112:
            continue
        r = rnd.uniform(0.5, 1.5)
        blob(S, x, y, gz(x, y) + 0.5, r, rnd.choice(("scrub", "scrub", "scrub", "dry", "green")), 6, 0.6)
        n += 1
        if n >= 340:
            break
    return n


CA, SA = math.cos(math.radians(-53)), math.sin(math.radians(-53))
STEP, CELL = 0.7, 3.3


def in_court(x, y):
    return 62 < x < 156 and -72 < y < 22 and (not hero_wedge(x, y) or above(x, y) > 96)


def paved(x, y):
    return in_court(x, y) or any(math.hypot(x - a, y - b) < 62 for a, b in (CAM, (127, -56), (112, -17.5)))


def paving(mp, M, near):
    """Level terraces between the houses, stepping down the slope, with low round parapets; the lanes are pale marble.
    Floors, parapets and furniture are separate meshes: the page thins any one mesh over 100,000 triangles, which tears floors."""
    S, W, T = Mesh(M), Mesh(M), Mesh(M)
    lanes = [(a, b) for r in mp.roads if r["foot"] for a, b in zip(r["p"], r["p"][1:])]
    grid = {}
    for a, b in lanes:
        for i in range(int(math.dist(a[:2], b[:2]) / 4) + 2):
            t = min(1.0, i * 4 / max(math.dist(a[:2], b[:2]), 1e-9))
            grid.setdefault((int((a[0] + (b[0] - a[0]) * t) // 12), int((a[1] + (b[1] - a[1]) * t) // 12)), set()).add((a[0], a[1], b[0], b[1]))

    def lane(x, y, m=2.0):
        i, j = int(x // 12), int(y // 12)
        return any(segdist(x, y, (p, q), (r, t)) < m for di in (-1, 0, 1) for dj in (-1, 0, 1) for p, q, r, t in grid.get((i + di, j + dj), ()))

    def at(i, j, di=0.0, dj=0.0):
        a, b = (i + di) * CELL, (j + dj) * CELL
        return CA * a - SA * b, SA * a + CA * b

    L = {}                                                          # cell -> level, or None for a sloping lane
    for i in range(-170, 171):
        for j in range(-170, 171):
            cx, cy = at(i, j, 0.5, 0.5)
            if not (-340 < cx < 380 and -140 < cy < 150) or above(cx, cy) <= 70 or mp.in_water(cx, cy):
                continue
            court, yard = in_court(cx, cy), paved(cx, cy) and above(cx, cy) > 90
            if not yard:
                if not (court or near.house(cx, cy, 5.0)) or near.pool(cx, cy, 1.8) or hero_wedge(cx, cy) and not court:
                    continue
                if near.road(cx, cy, 2.4) and not lane(cx, cy, 2.4):   # a road for cars
                    continue
            zz = [gz(*at(i, j, a, b)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1), (0.5, 0.5))]
            if lane(cx, cy):
                L[i, j] = None
            elif near.house(cx, cy, 0.3) and not court:
                L[i, j] = min(zz) + 0.05
            else:
                L[i, j] = math.ceil((max(zz) + 0.05) / STEP) * STEP + 0.04
    for (i, j), z in L.items():
        cx, cy = at(i, j, 0.5, 0.5)
        court = in_court(cx, cy)
        C = [at(i, j, a, b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
        if z is None:
            for a in range(3):                                      # small pieces, so that the slope does not come through
                for b in range(3):
                    q = [at(i, j, (a + m) / 3, (b + n) / 3) for m, n in ((0, 0), (1, 0), (1, 1), (0, 1))]
                    S.face([V((x, y, gz(x, y) + 0.22)) for x, y in q], "marble")
            continue
        k = "white2" if nz(cx, cy, 0.0, 9.0) < -0.1 else "paving" if nz(cx, cy, 0.0, 9.0) < 0.2 else "white"
        S.face([V((x, y, z)) for x, y in C], k)
        low_edge = None
        for e, (di, dj) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
            p, q = C[e], C[(e + 1) % 4]
            nb = L.get((i + di, j + dj), "open")
            if nb == "open" or nb is None:
                low = min(gz(*p), gz(*q)) - 0.4
            else:
                low = nb
            if low >= z - 0.05:
                continue
            S.face([V((p[0], p[1], low)), V((q[0], q[1], low)), V((q[0], q[1], z)), V((p[0], p[1], z))], "lime" if court else "white")
            if z - low > 0.55 and nb is not None and math.hypot(cx - CAM[0], cy - CAM[1]) > 5 and math.hypot(cx - 112, cy + 17.5) > 6 and rnd.random() < (0.72 if court else 0.6):
                h = 0.46 if court else 0.38
                pf.beam(W.bm, V((p[0], p[1], z + h / 2)), V((q[0], q[1], z + h / 2)), 0.3, h, mat=W.m("white"))
                if court:                                           # a round top on the low wall
                    prism(W.bm, (p[0], p[1], z + h), (q[0], q[1], z + h), 0.17, n=6, mat=W.m("lime"), cap=False, smooth=True)
                low_edge = (p, q, low, di, dj)
        if court:
            court_things(T, cx, cy, z, low_edge, mp)
    pf.log("santorini: %d terrace cells; floor by the camera %.2f, by the street view %.2f" % (len(L), level_at(132, -18), level_at(112, -17.5)))
    W.done("bg_parapets")
    T.done("bg_courts")
    return S.done("bg_paving")


def level_at(x, y):
    i, j = math.floor((CA * x + SA * y) / CELL), math.floor((-SA * x + CA * y) / CELL)
    zz = [gz(CA * a * CELL - SA * b * CELL, SA * a * CELL + CA * b * CELL) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1), (i + .5, j + .5))]
    return math.ceil((max(zz) + 0.05) / STEP) * STEP + 0.04


def bead(S, x, y, z, r, k):
    top, low = V((x, y, z + r)), V((x, y, z - r))
    ring = [V((x + r * math.cos(i * math.pi / 2 + x), y + r * math.sin(i * math.pi / 2 + x), z)) for i in range(4)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        S.face([a, b, top], k)
        S.face([b, a, low], k)


def bush(S, x, y, z, r, bloom=True):
    """A round bunch of small leaves with a few flowers among them."""
    for i in range(7):
        a, h = i * 2.4, (i % 3) / 3
        bead(S, x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), z + r * (0.25 + 0.6 * h), r * 0.55, "green")
    bead(S, x, y, z + r * 0.9, r * 0.55, "green")
    for i in range(5 if bloom else 0):
        a = i * 1.9 + x
        bead(S, x + r * 0.85 * math.cos(a), y + r * 0.85 * math.sin(a), z + r * (0.55 + 0.17 * i), r * 0.2, "flower")


def pot(S, x, y, z, r=0.32):
    r = min(r, 0.34)
    prism(S.bm, (x, y, z), (x, y, z + r * 1.6), r * 0.62, r * 0.85, n=10, mat=S.m("pot"), cap=True)
    bush(S, x, y, z + r * 1.6, r * 0.85, rnd.random() < 0.7)


def court_things(S, cx, cy, z, edge, mp):
    """What stands on the terraces by the churches: curved roofs, small doors, steps, pots, parasols, benches."""
    d = math.hypot(cx - CAM[0], cy - CAM[1])
    u, v = V((CA, SA, 0)), V((-SA, CA, 0))
    if edge:
        p, q, low, di, dj = edge
        n = u * di + v * dj
        t = V((q[0] - p[0], q[1] - p[1], 0)).normalized()
        o = V(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, low))
        if z - low >= 2.0:
            if rnd.random() < 0.5:
                door(S, o, t, n, 0.85, min(2.0, z - low - 0.3), "blue")
            else:
                window(S, o, t, n, 0.7, 0.6, 0.8, "blue", True, rnd.random() < 0.4)
        elif z - low >= 0.9 and rnd.random() < 0.3:
            m = int((z - low) / 0.23) + 1
            for s in range(m):
                a = o + n * (0.28 * (m - s))
                loft(S.bm, [[a + t * b + n * c + V((0, 0, h)) for b, c in ((-0.65, -0.28), (0.65, -0.28), (0.65, 0.0), (-0.65, 0.0))] for h in (-0.4, (z - low) * (s + 1) / m)], S.m("white"))
    if d < 7 or near_taken(cx, cy):
        return
    r = rnd.random()
    k = rnd.choice(("white", "white", "white", "lime", "lime", "lime", "cream", "pink"))
    if rnd.random() < 0.5:
        u, v = (v, -u) if rnd.random() < 0.5 else (-v, u)                   # turned, so the roofs do not all run one way
    if r < 0.30:                                                     # a low room with a curved roof, a door and a window
        h = rnd.uniform(0.75, 1.35)
        front = V((cx, cy, z)) - v * 1.31
        loft(S.bm, [chamf(cx, cy, u, v, 1.25, 1.3, z - 0.3), chamf(cx, cy, u, v, 1.25, 1.3, z + h)], S.m(k), cap=False)
        S.face(chamf(cx, cy, u, v, 1.25, 1.3, z + h), k)
        vault(S, cx, cy, u, v, 1.08, 1.25, z + h, rnd.uniform(0.45, 0.8), k)
        door(S, front - u * 0.45, u, -v, 0.6, h + 0.05, rnd.choice(("blue", "blue", "teal", "wood")))
        window(S, front + u * 0.55, u, -v, 0.45, 0.35, 0.45, "blue", True, rnd.random() < 0.5)
    elif r < 0.38:
        lathe(S.bm, [(0.95, z), (0.95, z + 0.35)], cx, cy, 18, S.m("white"), True)
        dome(S.bm, cx, cy, z + 0.35, 0.95, 0.6, 18, 6, S.m(rnd.choice(("white", "lime"))))
    elif r < 0.66:
        for _ in range(rnd.randint(1, 3)):
            pot(S, cx + rnd.uniform(-1, 1), cy + rnd.uniform(-1, 1), z, rnd.uniform(0.22, 0.38))
    elif r < 0.71 and d > 14:
        parasol(S, cx, cy, z, 1.15)
        prism(S.bm, (cx + 0.6, cy, z), (cx + 0.6, cy, z + 0.75), 0.4, n=12, mat=S.m("white"), cap=True)
    elif r < 0.80:
        pf.beam(S.bm, V((cx, cy, z + 0.25)) - u * 0.9, V((cx, cy, z + 0.25)) + u * 0.9, 0.55, 0.5, mat=S.m("white"))
        pf.beam(S.bm, V((cx, cy, z + 0.5)) - u * 0.8, V((cx, cy, z + 0.5)) + u * 0.8, 0.45, 0.12, mat=S.m("blue"))


def near_taken(x, y):
    return any(math.hypot(x - a, y - b) < r for a, b, r in ((108.6, -37, 5.5), (99.6, -29.5, 8), (79, -30, 7), (97, -38, 5), (112, -18, 7.5), (127, -15, 4.5), (127, -56, 15)))


def pale_ground(M):
    for name in ("ground", "areas", "roads"):
        o = bpy.data.objects.get(name)
        if not o:
            continue
        me = o.data
        me.materials.append(M["paving"])
        slot = len(me.materials) - 1
        n = 0
        for f in me.polygons:
            c = f.center
            if paved(c.x, c.y) and above(c.x, c.y) > 90:
                f.material_index = slot
                n += 1
        pf.log("santorini: %d faces of %s paved" % (n, name))


def dress(mp, M):
    """The engine's green island lawn, park lawns and sandy shore strip are wrong on a dry volcanic coast; and the sea must reach the horizon."""
    shore = bpy.data.objects.get("shore")
    if shore:
        bpy.data.objects.remove(shore)
    isl = bpy.data.objects.get("islands")
    if isl:
        isl.data.materials[0] = M["r_dark"]
    areas = bpy.data.objects.get("areas")
    if areas:
        for i in (0, 6, 7):
            if i < len(areas.data.materials):
                areas.data.materials[i] = M["dry"]
    ground = bpy.data.objects.get("ground")
    if ground:                  # under the rock skin: the page thins the ground mesh, and its long slivers stood out of the cliff
        vs = ground.data.vertices
        near_cliff = {v.index for v in vs if -600 < v.co.x < 610 and -440 < v.co.y < 140 and v.co.x ** 2 + v.co.y ** 2 < R_IN * R_IN and 0.5 < v.co.z - SEA < 74}
        sunk = {i for i in near_cliff if math.hypot(*grad(vs[i].co.x, vs[i].co.y)) > 0.27}
        nb = {i: [] for i in near_cliff}
        for e in ground.data.edges:
            p, q = e.vertices
            if p in nb:
                nb[p].append(q)
            if q in nb:
                nb[q].append(p)
        for _ in range(4):                                # a lone point left standing among sunk ones would show as a cone
            sunk |= {i for i in near_cliff - sunk if 2 * sum(j in sunk or vs[j].co.z - SEA <= 0.5 for j in nb[i]) >= len(nb[i])}
        for i in sunk:
            vs[i].co.z = SEA - 2.0                        # flat at the sea: no sliver of it can reach through the rock
    sea = look.mat_water("sea", tuple(pf.cfg("region.sea")), 0.12, 0.6)
    bm = bmesh.new()
    a, b = 5300.0, 90000.0
    z = SEA + 0.05
    for x0, y0, x1, y1 in ((-b, -b, b, -a), (-b, a, b, b), (-b, -a, -a, a), (a, -a, b, a)):
        bm.faces.new([bm.verts.new(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))])
    pf.mesh_obj("bg_sea_far", bm, [sea])["pf_fx"] = True


def dry_paths(mp):
    """A few mapped paths run on into the harbour water: cut them at the shore for the walkers."""
    out = []
    for road in mp.roads:
        if not road["foot"]:
            out.append(road)
            continue
        run = []
        for a, b in zip(road["p"], road["p"][1:]):
            n = int(math.dist(a[:2], b[:2]) / 1.5) + 1
            for i in range(n + 1):
                x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                if any(mp.in_water(x + e, y + g) for e in (-1.5, 0, 1.5) for g in (-1.5, 0, 1.5)):
                    if len(run) > 1:
                        out.append(dict(road, p=run))
                    run = []
                elif not run or math.dist(run[-1], (x, y)) > 0.3:
                    run.append((x, y))
        if len(run) > 1:
            out.append(dict(road, p=run))
    mp.roads = out


def lamps(mp, near):
    for r in mp.roads:
        if r["k"] not in ("footway", "pedestrian"):
            continue
        for a, b in zip(r["p"], r["p"][1:]):
            if math.dist(a, b) > 6 and -300 < a[0] < 350 and -80 < a[1] < 110 and rnd.random() < 0.45:
                pf.glow(a[0], a[1], gz(a[0], a[1]) + 3.0, 3.0, 0.8)


def build(mp):
    M = materials()
    near = Near(mp)
    S = Mesh(M)
    for x, y in ((108.6, -37), (99.6, -29.5), (79, -30), (97, -38)):
        near.put(x, y, 6.0)
    tip_a, tip_b = hero_group(S)
    # the other churches: the one with three bells by the main square, the tan dome by the windmills, and smaller ones from the map
    small_church(S, 109.0, 81.0, 0.0, "cream", "dome", 3.4)
    small_church(S, 91.0, 15.0, math.radians(-15), "white", "dome", 2.2)
    small_church(S, -222.0, 8.0, math.radians(-30), "stonet", "dometan", 4.0)
    small_church(S, -163.0, 16.0, math.radians(-10), "lime", "dome", 2.4)
    small_church(S, 300.0, 22.0, math.radians(12), "lime", "dome", 2.3)
    small_church(S, 47.0, -24.0, math.radians(-8), "white", "dome", 2.0)
    for x, y in ((109, 81), (91, 15), (-222, 8), (-163, 16), (300, 22), (47, -24)):
        near.put(x, y, 6.0)
    windmill(S, -242.0, 27.0, 3.5, 7.6, 7.0)
    windmill(S, -273.5, 37.0, 2.8, 5.4, 5.0)
    windmill(S, -207.0, 31.0, 3.0, 6.2, 5.6)
    near.put(-207, 31, 5)
    near.put(-242, 27, 5)
    near.put(-273, 37, 4)
    n = houses(mp, S, near)
    m = infill(mp, S, near)
    ammoudi(S, mp, near)
    S.done("oi_village")
    C = Mesh(M)
    castle(C, mp)
    near.put(-262, -72, 18)
    C.done("oi_castle")
    T = Mesh(M)
    stairs(T, mp)
    T.done("oi_stairs")
    I = Mesh(M)
    islet(I)
    I.done("oi_islet")
    skin(M, "oi_cliff", -590.0, 600.0, -430.0, 130.0, 5.0, near, mp)
    skin(M, "bg_rim", -5400.0, 5400.0, -5400.0, 2400.0, 70.0, far=True)
    P = Mesh(M)
    k = plants(mp, P, near)
    P.done("bg_plants")
    paving(mp, M, near)
    nb = boats(mp, M)
    for o in bpy.data.objects:
        if o.name.startswith("bg_"):
            o["pf_fx"] = True                  # scenery: not part of the landmark's height or outline
    lamps(mp, near)
    dress(mp, M)
    pale_ground(M)
    dry_paths(mp)
    # visitors: on the lanes (the map's own paths) and on two terraces by the viewpoint, never on a roof
    for x, y, f in ((127.5, -14.0, 235), (129.0, -19.5, 245), (125.5, -11.0, 225)):
        pf.stand(x, y, level_at(x, y) + 0.02, f)
    for r in mp.roads:
        pts = [(p[0], p[1]) for p in r["p"]]
        if r["k"] in ("footway", "pedestrian") and len(pts) > 1 and any(-60 < p[0] < 280 and -40 < p[1] < 90 for p in pts):
            pts = [p for p in pts if above(*p) > 60]
            L = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
            if L > 12:
                pf.walk(pts, min(22, int(L / 7)), 1.8)
    pf.log("santorini: %d house blocks on mapped footprints, %d filled in on the cliff, %d plants, %d boats at anchor" % (n, m, k, nb))
    return {"height": tip_a, "measures": {"ridge_above_sea": PIN, "dome_main_diameter": 8.0}}
