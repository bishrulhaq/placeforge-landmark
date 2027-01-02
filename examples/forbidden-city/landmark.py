"""The Forbidden City (Palace Museum), Beijing, with Jingshan hill to its north.

The plan is the mapped one: every building footprint inside the walls gets a Chinese roof from the generator below.
The halls on the central axis, the terrace, the gates, the walls, the corner towers and the hill are modelled by hand
after licensed reference photos (see CREDITS.md). Local axes: metres, +X east, +Y north; the palace axis leans AXIS degrees off north."""
import math, os, random, sys
import bpy
from mathutils import Vector as V
import pf_core as pf
import pf_city
import pf_life

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import mat as kit_mat

AXIS = 2.2                                   # degrees the axis turns anticlockwise from north (map)
ax = lambda y: 8.0 - 0.0385 * y              # x of the central axis at y (map)
TERR = 8.13                                  # top of the great marble terrace
WALL_H = 7.9
# the wall's corners, SW, SE, NE, NW (map wall footprints)
CORNERS = [(-349.0, -440.0), (399.0, -417.0), (365.0, 537.0), (-381.0, 506.0)]
HILL_C = (-18.0, 792.0)
HILL_RX, HILL_RY = 235.0, 135.0
rnd = random.Random(1420)

NAMES = ("tile tile2 ridge gold red redwall blue green teal dark lattice marble marbled stone pave paveb pavec path citywall "
         "citycap greytile greytileb greyridge greywall board grass bronze hill hkdoor white purple jade arch").split()
I = {n: i for i, n in enumerate(NAMES)}
M = []


def materials():
    warm = (1.0, 0.66, 0.32)
    # name: colour (linear), roughness, metal, night colour, night strength
    t = {"tile": ((0.430, 0.170, 0.020), 0.55, 0.0, warm, 0.07), "tile2": ((0.260, 0.092, 0.012), 0.6, 0.0, warm, 0.05),
         "ridge": ((0.450, 0.215, 0.035), 0.45, 0.05, warm, 0.25), "gold": ((0.82, 0.52, 0.07), 0.34, 0.45, warm, 0.25),
         "red": ((0.300, 0.028, 0.018), 0.55, 0, (1.0, 0.3, 0.15), 0.10), "redwall": ((0.340, 0.050, 0.030), 0.9, 0, (1.0, 0.35, 0.2), 0.06),
         "blue": ((0.018, 0.075, 0.23), 0.6, 0, (0.3, 0.55, 1.0), 0.18), "green": ((0.020, 0.140, 0.095), 0.6, 0, (0.4, 1.0, 0.7), 0.15),
         "teal": ((0.035, 0.150, 0.170), 0.6, 0, (0.4, 0.9, 0.9), 0.14), "dark": ((0.018, 0.011, 0.010), 0.8, 0, warm, 0.0),
         "lattice": ((0.135, 0.026, 0.012), 0.55, 0.1, warm, 0.10), "marble": ((0.72, 0.65, 0.49), 0.6, 0, (1.0, 0.86, 0.62), 0.14),
         "marbled": ((0.50, 0.43, 0.31), 0.75, 0, (1.0, 0.82, 0.58), 0.09), "stone": ((0.30, 0.28, 0.24), 0.85, 0, warm, 0.03),
         "pave": ((0.150, 0.147, 0.140), 0.95, 0, warm, 0.0), "paveb": ((0.170, 0.165, 0.155), 0.95, 0, warm, 0.0),
         "pavec": ((0.132, 0.131, 0.127), 0.95, 0, warm, 0.0), "path": ((0.38, 0.36, 0.31), 0.9, 0, warm, 0.0),
         "citywall": ((0.135, 0.118, 0.100), 0.92, 0, warm, 0.07), "citycap": ((0.28, 0.25, 0.21), 0.9, 0, warm, 0.16),
         "greytile": ((0.100, 0.108, 0.115), 0.6, 0, warm, 0.0), "greytileb": ((0.068, 0.074, 0.080), 0.65, 0, warm, 0.0),
         "greyridge": ((0.150, 0.155, 0.160), 0.7, 0, warm, 0.0), "greywall": ((0.225, 0.215, 0.195), 0.9, 0, warm, 0.02),
         "board": ((0.004, 0.018, 0.25), 0.35, 0, (0.2, 0.35, 1.0), 0.6), "grass": ((0.060, 0.115, 0.030), 0.95, 0, warm, 0.0),
         "bronze": ((0.085, 0.095, 0.062), 0.5, 0.6, warm, 0.0), "hill": ((0.035, 0.080, 0.025), 0.95, 0, warm, 0.0),
         "hkdoor": ((0.16, 0.030, 0.020), 0.7, 0, warm, 0.0), "white": ((0.70, 0.68, 0.62), 0.8, 0, warm, 0.1),
         "purple": ((0.035, 0.045, 0.140), 0.35, 0.1, warm, 0.05), "jade": ((0.030, 0.185, 0.105), 0.35, 0.1, warm, 0.06),
         "arch": ((0.006, 0.004, 0.004), 0.9, 0, warm, 0.0)}
    return [kit_mat("fc_" + n, t[n][0], t[n][1], t[n][2], t[n][3] if t[n][4] else None, t[n][4]) for n in NAMES]


class Mesh:
    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def face(self, pts, m):
        n = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(n, n + len(pts))))
        self.m.append(I[m])

    def obj(self, name, q=32.0):
        if not self.f:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata([(round(p[0] * q) / q, round(p[1] * q) / q, round(p[2] * q) / q) for p in self.v], [], self.f)      # snapped: the page packs far smaller
        for x in M:
            me.materials.append(x)
        me.polygons.foreach_set("material_index", self.m)
        me.update()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


class Frame:
    """A building's own axes: u along the ridge, v across it, turned `ang` degrees anticlockwise."""

    def __init__(self, x, y, ang=AXIS, z=0.0):
        self.x, self.y, self.z = x, y, z
        a = math.radians(ang)
        self.c, self.s, self.ang = math.cos(a), math.sin(a), ang

    def p(self, u, v, z=0.0):
        return (self.x + u * self.c - v * self.s, self.y + u * self.s + v * self.c, self.z + z)

    def turned(self, deg, z=0.0):
        return Frame(self.x, self.y, self.ang + deg, self.z + z)

    def at(self, u, v, z=0.0, deg=0.0):
        x, y, _ = self.p(u, v)
        return Frame(x, y, self.ang + deg, self.z + z)


class Wide(Frame):
    """A frame stretched on plan by k: a broader building at the same height."""

    def __init__(self, x, y, ang, z, k):
        super().__init__(x, y, ang, z)
        self.k = k

    def p(self, u, v, z=0.0):
        return super().p(u * self.k, v * self.k, z)

    def turned(self, deg, z=0.0):
        return Wide(self.x, self.y, self.ang + deg, self.z + z, self.k)

    def at(self, u, v, z=0.0, deg=0.0):
        x, y, _ = self.p(u, v)
        return Wide(x, y, self.ang + deg, self.z + z, self.k)


def box(M_, F, u0, v0, u1, v1, z0, z1, m, top=None, bottom=False):
    P = F.p
    a = [P(u0, v0, z0), P(u1, v0, z0), P(u1, v1, z0), P(u0, v1, z0)]
    b = [P(u0, v0, z1), P(u1, v0, z1), P(u1, v1, z1), P(u0, v1, z1)]
    for i in range(4):
        j = (i + 1) % 4
        M_.face([a[i], a[j], b[j], b[i]], m)
    M_.face(b, top or m)
    if bottom:
        M_.face(a[::-1], m)


def bar(M_, p, q, w, h, m):
    """A ridge or rail from p to q, w wide and h high, standing on the line."""
    p, q = V(p), V(q)
    d = q - p
    if d.length < 0.05:
        return
    s = V((-d.y, d.x, 0))
    s = s.normalized() * (w / 2) if s.length > 1e-6 else V((w / 2, 0, 0))
    up = V((0, 0, h))
    A, B = [p - s, p + s, p + s + up, p - s + up], [q - s, q + s, q + s + up, q - s + up]
    for i in range(4):
        j = (i + 1) % 4
        if i:
            M_.face([A[i], B[i], B[j], A[j]], m)


def cyl(M_, c, r0, r1, z0, z1, m, n=8, cap=True):
    x, y, z = c
    A = [(x + r0 * math.cos(6.2832 * i / n), y + r0 * math.sin(6.2832 * i / n), z + z0) for i in range(n)]
    B = [(x + r1 * math.cos(6.2832 * i / n), y + r1 * math.sin(6.2832 * i / n), z + z1) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        M_.face([A[i], A[j], B[j], B[i]], m)
    if cap:
        M_.face(B, m)


def finial(M_, F, z, s=1.0, m="gold"):
    c = F.p(0, 0, z)
    for r0, r1, a, b in ((1.1, 0.8, -0.2, 0.4), (0.5, 0.5, 0.4, 0.9), (0.5, 0.95, 0.9, 1.5), (0.95, 0.9, 1.5, 2.1), (0.9, 0.35, 2.1, 2.6), (0.18, 0.02, 2.6, 3.2)):
        cyl(M_, c, r0 * s, r1 * s, a * s, b * s, m, 10, False)


# ---------------------------------------------------------------- roofs
def roof(M_, F, L, D, ze, rise, kind="hip", sp=0.62, lift=0.9, vcap=1.0, beasts=0, orn=1.0, cols=("tile", "tile2", "ridge"), nv=4, ridges=True, lite=False, pw=1.42, far=False):
    """A Chinese roof over L (along u) x D: concave slopes, upturned corners, ribbed tiles.
    kind: hip (also the four-sided pointed roof when L == D), xie (hip and gable), gable. vcap < 1: only the lower skirt."""
    T, T2, RG = cols
    hl, hd = L / 2.0, D / 2.0
    v0 = 0.5
    xg = hl - hd * v0
    if kind == "xie" and xg < 0.3:
        kind = "hip"
    if kind == "hip" and hl < hd:
        hl = hd
    lift = min(lift, D * 0.09)

    def X(v):
        return hl if kind == "gable" else hl - hd * (min(v, v0) if kind == "xie" else v)

    def zc(v, s):
        return ze + rise * v ** pw + lift * max(0.0, 1 - v * 2.2) ** 2 * min(1.0, abs(s)) ** 6

    def column_set(lo, hi, extra=()):
        pts = sorted(set([lo, hi, 0.0] + [e for e in extra if lo < e < hi]))
        out = []
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(round((b - a) / (sp * 1.0))))
            out += [a + (b - a) * i / n for i in range(n)]
        return out + [pts[-1]]

    def slope(edges, vmax, point, flip):
        h = min(0.16, sp * 0.22)
        for i, (a, b) in enumerate(zip(edges, edges[1:])):
            mid = (a + b) / 2
            va, vb = vmax(a, mid), vmax(b, mid)
            if va < 0.015 and vb < 0.015:
                continue
            n = nv if max(va, vb) > 0.3 else min(2, nv)
            # each column is a tile ridge (raised, bright) or the channel beside it (low, dark)
            up = h if i % 2 == 0 else 0.0
            wa = a + (b - a) * (0.0 if i % 2 else 0.04)
            wb = b - (b - a) * (0.0 if i % 2 else 0.04)
            A = [point(wa, va * j / n, up) for j in range(n + 1)]
            B = [point(wb, vb * j / n, up) for j in range(n + 1)]
            for j in range(n):
                q = [A[j], B[j], B[j + 1], A[j + 1]]
                M_.face(q if not flip else q[::-1], T if i % 2 == 0 else T2)
            if i % 2 == 0 and not lite:          # the round tile end at the eave
                M_.face([A[0], point(wa, 0, -0.06), point(wb, 0, -0.06), B[0]] if not flip else [B[0], point(wb, 0, -0.06), point(wa, 0, -0.06), A[0]], RG)

    # the two long slopes
    for sy in (-1, 1):
        def vm(x, mid, _=None):
            if kind == "gable":
                return vcap
            if kind == "xie" and abs(mid) <= xg:
                return min(1.0, vcap)
            v = max(0.0, (hl - abs(x)) / hd)
            return min(v, vcap, v0 if kind == "xie" else 1.0)

        def pt(x, v, up, sy=sy):
            return F.p(x, sy * hd * (1 - v), zc(v, x / max(0.2, X(v))) + up)
        slope(column_set(-hl, hl, (-xg, xg) if kind == "xie" else ()), vm, pt, sy > 0)
    # the two end slopes
    vt = min(vcap, v0 if kind == "xie" else 1.0)
    if kind != "gable":
        for sx in (-1, 1):
            def vm(y, mid):
                return max(0.0, min(vt, 1 - abs(y) / hd))

            def pt(y, v, up, sx=sx):
                return F.p(sx * (hl - hd * v), y, zc(v, y / max(0.2, hd * (1 - v))) + up)
            slope(column_set(-hd, hd), vm, pt, sx < 0)
    # eaves: the board under the tiles, then the painted soffit running back to the wall
    if lite:                                   # the small ranges: only enough points for the upturned corners
        t = (-1.0, -0.72, 0.72) if far else (-1.0, -0.8, 0.0, 0.8)
        ring = [(hl * a, -hd, a) for a in t] + [(hl, hd * a, a) for a in t] + [(-hl * a, hd, -a) for a in t] + [(-hl, -hd * a, -a) for a in t]
    else:
        n = max(4, int(L / 3))
        m = max(4, int(D / 3))
        ring = [(-hl + L * i / n, -hd, (2 * i / n - 1)) for i in range(n)] + [(hl, -hd + D * i / m, (2 * i / m - 1)) for i in range(m)] + \
               [(hl - L * i / n, hd, (1 - 2 * i / n)) for i in range(n)] + [(-hl, hd - D * i / m, (1 - 2 * i / m)) for i in range(m)]
    inx, iny = max(0.3, hl - min(2.0, D * 0.16)), max(0.3, hd - min(2.0, D * 0.16))
    for (u, v, s), (u2, v2, s2) in zip(ring, ring[1:] + ring[:1]):
        z1, z2 = zc(0, s), zc(0, s2)
        M_.face([F.p(u, v, z1 - 0.28), F.p(u2, v2, z2 - 0.28), F.p(u2, v2, z2), F.p(u, v, z1)], "green")
        k = lambda a, b, z: F.p(max(-inx, min(inx, a)), max(-iny, min(iny, b)), ze - 0.22 + 0.6 * (z - ze))
        if not lite or abs(s) < 0.1:
            M_.face([k(u, v, z1), k(u2, v2, z2), F.p(u2, v2, z2 - 0.28), F.p(u, v, z1 - 0.28)], "green")
    # ridges
    rw = 0.32 * orn
    top = vcap >= 0.999
    rx = max(0.0, X(1.0))
    if top and ridges and rx > 0.3:
        bar(M_, F.p(-rx, 0, ze + rise - 0.1), F.p(rx, 0, ze + rise - 0.1), rw * 1.6, 0.55 * orn + 0.15, RG)
        if orn >= 0.6:
            for sx in (-1, 1):                      # the dragon heads at the ends of the ridge
                x = sx * rx
                bar(M_, F.p(x - sx * 0.5 * orn, 0, ze + rise + 0.4 * orn), F.p(x + sx * 0.35 * orn, 0, ze + rise + 0.4 * orn), 0.55 * orn, 1.1 * orn, RG)
                bar(M_, F.p(x - sx * 0.65 * orn, 0, ze + rise + 1.4 * orn), F.p(x + sx * 0.1 * orn, 0, ze + rise + 1.5 * orn), 0.4 * orn, 0.75 * orn, RG)
    if not ridges:
        return
    if kind != "gable":
        for sx in (-1, 1):
            for sy in (-1, 1):
                k = 1 if far else 2 if lite else 5
                path = [F.p(sx * (hl - hd * v), sy * hd * (1 - v), zc(v, 1.0) + 0.06) for v in (vt * j / k for j in range(k + 1))]
                for a, b in zip(path, path[1:]):
                    bar(M_, a, b, rw, 0.36 * orn, RG)
                for j in range(beasts):              # the row of little beasts on each corner
                    t = 0.25 + 0.34 * j
                    a = V(path[0]).lerp(V(path[1]), t % 1.0) if t < 1 else V(path[int(t)]).lerp(V(path[min(k, int(t) + 1)]), t % 1.0)
                    s_, h_ = 0.16 * orn, 0.52 * orn
                    base = a + V((0, 0, 0.36 * orn))
                    q = [base + V((-s_, -s_, 0)), base + V((s_, -s_, 0)), base + V((s_, s_, 0)), base + V((-s_, s_, 0))]
                    for i in range(4):
                        M_.face([q[i], q[(i + 1) % 4], base + V((0, 0, h_))], RG)
    if kind in ("xie", "gable") and top:
        x0 = xg if kind == "xie" else hl
        lo = v0 if kind == "xie" else 0.0
        for sx in (-1, 1):
            prof = [lo + (1 - lo) * j / (1 if far else 2 if lite else 4) for j in range(2 if far else 3 if lite else 5)]
            for sy in (-1, 1):
                path = [F.p(sx * x0, sy * hd * (1 - v), zc(v, 1.0 if kind == "gable" else 0) + 0.05) for v in prof]
                for a, b in zip(path, path[1:]):
                    bar(M_, a, b, rw, 0.4 * orn, RG)
            pts = [F.p(sx * (x0 - 0.06), -hd * (1 - v), zc(v, 0)) for v in prof] + [F.p(sx * (x0 - 0.06), hd * (1 - v), zc(v, 0)) for v in prof[::-1][1:]]
            M_.face(pts if sx > 0 else pts[::-1], "red")
            if orn >= 0.6:                           # the gilt pattern in the gable
                zb, zt = zc(lo, 0), zc(1.0, 0)
                w = hd * (1 - lo) * 0.55
                g = [F.p(sx * (x0 + 0.04), -w, zb + (zt - zb) * 0.12), F.p(sx * (x0 + 0.04), w, zb + (zt - zb) * 0.12), F.p(sx * (x0 + 0.04), 0, zb + (zt - zb) * 0.66)]
                M_.face(g if sx > 0 else g[::-1], "gold")


# ---------------------------------------------------------------- walls of a hall
def front(M_, F, L, D, z0, h, bay, lod, sides=(-1, 1), open_every=0, recess=0.0):
    """The red front of a hall: columns, framed lattice doors, the blue-green painted beam."""
    n = max(1, int(round(L / bay)))
    step = L / n
    band = min(1.25, h * 0.24)
    for sy in sides:
        y = sy * D / 2
        o = sy * 0.06

        def flat(a, b, za, zb, m, off):
            q = [F.p(a, y + sy * off, za), F.p(b, y + sy * off, za), F.p(b, y + sy * off, zb), F.p(a, y + sy * off, zb)]
            M_.face(q if sy < 0 else q[::-1], m)
        for i in range(n):
            a = -L / 2 + step * i
            door_h = z0 + (h - band) * 0.93
            if recess:                               # the dark porch: doors stand back behind the row of columns
                deep = 0.03 - recess
                flat(a, a + step, z0, z0 + h - band, "redwall", deep - 0.02)
                flat(a + step * 0.08, a + step * 0.92, z0 + 0.35, door_h, "arch" if open_every and abs(i - (n - 1) / 2) < open_every else "lattice", deep)
                for k in range(1, 4):
                    u = a + step * (0.08 + 0.21 * k)
                    flat(u - 0.06, u + 0.06, z0 + 0.35, door_h, "dark", deep + 0.03)
                flat(a + step * 0.08, a + step * 0.92, door_h - 0.12, door_h, "gold", deep + 0.05)
                q = [F.p(a, y - sy * recess, z0 + h - band), F.p(a + step, y - sy * recess, z0 + h - band), F.p(a + step, y + sy * 0.22, z0 + h - band), F.p(a, y + sy * 0.22, z0 + h - band)]
                M_.face(q if sy > 0 else q[::-1], "green")
            else:
              flat(a + step * 0.10, a + step * 0.90, z0 + 0.35, door_h, "arch" if open_every and abs(i - (n - 1) / 2) < open_every else "lattice", 0.03)
            if lod >= 2 and not recess:
                for k in range(1, 4):
                    u = a + step * (0.10 + 0.20 * k)
                    flat(u - 0.06, u + 0.06, z0 + 0.35, door_h, "dark", 0.06)
                flat(a + step * 0.10, a + step * 0.90, z0 + (h - band) * 0.34, z0 + (h - band) * 0.38, "red", 0.075)
                flat(a + step * 0.10, a + step * 0.90, door_h - 0.09, door_h, "gold", 0.075)
            # the painted beam: a blue or green field in a gilt line
            za, zb = z0 + h - band, z0 + h
            flat(a + 0.05, a + step - 0.05, za, zb, "teal", 0.22)
            if lod >= 1:
                flat(a + step * 0.24, a + step * 0.76, za + band * 0.18, zb - band * 0.18, "blue" if i % 2 == 0 else "green", 0.25)
            if lod >= 1:
                flat(a + 0.05, a + step - 0.05, za, za + 0.09, "gold", 0.27)
                flat(a + step * 0.36, a + step * 0.64, za + band * 0.40, za + band * 0.58, "gold", 0.28)
        if lod >= 1:
            for i in range(n + 1):
                u = max(-L / 2 + 0.25, min(L / 2 - 0.25, -L / 2 + step * i))
                if lod >= 2:
                    c = F.p(u, y + sy * 0.28)
                    cyl(M_, c, 0.36, 0.33, z0, z0 + h - band, "red", 8, False)
                    cyl(M_, c, 0.52, 0.45, z0, z0 + 0.28, "marbled", 8)
                else:
                    box(M_, F, u - 0.22, min(y, y + sy * 0.34), u + 0.22, max(y, y + sy * 0.34), z0, z0 + h - band, "red")
        else:                                        # the small ranges: flat columns and one gilt line
            for i in range(n + 1):
                u = max(-L / 2 + 0.22, min(L / 2 - 0.22, -L / 2 + step * i))
                flat(u - 0.22, u + 0.22, z0, z0 + h - band, "red", 0.14)
            flat(-L / 2, L / 2, z0 + h - band, z0 + h - band + 0.12, "gold", 0.27)


def painted(M_, F, L, D, z0, z1, bay=5.0):
    """The beams between two roofs: blue and green fields in gilt lines, all four sides."""
    for G, a_, d_ in ((F, L, D), (F.turned(90), D, L)):
        n = max(1, int(round(a_ / bay)))
        step = a_ / n
        for sy in (-1, 1):
            def flat(a, b, za, zb, m, off):
                y = sy * (d_ / 2 + off)
                q = [G.p(a, y, za), G.p(b, y, za), G.p(b, y, zb), G.p(a, y, zb)]
                M_.face(q if sy < 0 else q[::-1], m)
            h = z1 - z0
            flat(-a_ / 2, a_ / 2, z0, z1, "teal", 0.06)
            flat(-a_ / 2, a_ / 2, z0 + h * 0.12, z0 + h * 0.18, "gold", 0.1)
            for i in range(n):
                a = -a_ / 2 + step * i
                flat(a + step * 0.2, a + step * 0.8, z0 + h * 0.3, z1 - h * 0.15, "blue" if i % 2 == 0 else "green", 0.1)
                flat(a + step * 0.36, a + step * 0.64, z0 + h * 0.47, z0 + h * 0.6, "gold", 0.13)
                flat(a - 0.18, a + 0.18, z0, z1, "red", 0.14)


def brackets(M_, F, L, D, z, h, step=1.2):
    """The stepped wooden brackets under an eave, blue and green in turn."""
    for sy in (-1, 1):
        n = int(L / step)
        for i in range(n + 1):
            u = -L / 2 + L * i / max(1, n)
            for k in range(3):
                w, o = 0.28 + 0.16 * k, 0.28 * (k + 1)
                y = sy * D / 2
                box(M_, F, u - w / 2, min(y, y + sy * o), u + w / 2, max(y, y + sy * o), z + h * k / 3, z + h * (k + 0.7) / 3, "blue" if (i + k) % 2 else "green")
    for sx in (-1, 1):
        n = int(D / step)
        for i in range(n + 1):
            v = -D / 2 + D * i / max(1, n)
            for k in range(3):
                w, o = 0.28 + 0.16 * k, 0.28 * (k + 1)
                x = sx * L / 2
                box(M_, F, min(x, x + sx * o), v - w / 2, max(x, x + sx * o), v + w / 2, z + h * k / 3, z + h * (k + 0.7) / 3, "green" if (i + k) % 2 else "blue")


def glyph(M_, F, ch, u, v, z, size, m="gold"):
    """One Chinese character as a flat mesh facing the south side of a board."""
    cu = bpy.data.curves.new("g", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = ch, size, "CENTER", "CENTER"
    cu.offset, cu.resolution_u = size * 0.012, 2
    o = bpy.data.objects.new("g", cu)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for p in me.polygons:
        M_.face([F.p(u + me.vertices[i].co.x, v, z + me.vertices[i].co.y) for i in p.vertices], m)
    bpy.data.objects.remove(o)


def hall(M_, F, L, D, z0, top, kind="hip", double=False, over=3.0, bay=5.0, beasts=5, orn=1.0, sp=0.75, lod=2, open_mid=0, board=False):
    """A great hall. L x D: the lower eave. z0: its floor. top: height of the main ridge above the floor."""
    F = F.at(0, 0, z0)
    bl, bd = L - 2 * over, D - 2 * over
    if double:
        ze = top * 0.32
        h = ze - 0.9
        porch = min(2.6, bd * 0.12)
        box(M_, F, -bl / 2, -bd / 2 + porch, bl / 2, bd / 2 - porch, 0, h, "redwall")
        box(M_, F, -bl / 2, -bd / 2, bl / 2, bd / 2, h - min(1.25, h * 0.24), h, "teal")
        front(M_, F, bl, bd, 0, h, bay, lod, open_every=open_mid, recess=porch)
        front(M_, F.turned(90), bd, bl, 0, h, bay, lod)
        brackets(M_, F, bl, bd, h, 0.9)
        vc = (over + 2.4) * 2 / D
        srise = top * 0.13 / max(0.05, vc ** 1.42)
        roof(M_, F, L, D, ze, srise, "hip", sp=sp, lift=1.1, vcap=vc, beasts=beasts, orn=orn)
        zs = ze + top * 0.13
        ul, ud = L - 2 * (over + 2.4), D - 2 * (over + 2.4)
        ze2 = top * 0.545
        box(M_, F, -ul / 2, -ud / 2, ul / 2, ud / 2, zs - 0.6, ze2, "redwall")
        bar(M_, F.p(-ul / 2 - 0.2, -ud / 2 - 0.2, zs - 0.1), F.p(ul / 2 + 0.2, -ud / 2 - 0.2, zs - 0.1), 0.5, 0.5, "ridge")
        bar(M_, F.p(-ul / 2 - 0.2, ud / 2 + 0.2, zs - 0.1), F.p(ul / 2 + 0.2, ud / 2 + 0.2, zs - 0.1), 0.5, 0.5, "ridge")
        painted(M_, F, ul, ud, zs + 0.15, ze2 - 0.85, bay)
        brackets(M_, F, ul, ud, ze2 - 0.9, 0.9)
        uL, uD = ul + 2 * 2.7, ud + 2 * 2.7
        roof(M_, F, uL, uD, ze2 + 0.2, top - ze2 - 0.2, kind, sp=sp, lift=1.2, beasts=beasts, orn=orn, nv=7, pw=1.6)
        if board:                                   # the name board between the two roofs, on the south side
            y = -ud / 2
            box(M_, F, -1.25, y - 1.0, 1.25, y - 0.75, zs + 0.1, ze2 + 0.9, "gold")
            box(M_, F, -0.9, y - 1.06, 0.9, y - 1.0, zs + 0.4, ze2 + 0.6, "board")
            n = len(board)
            hh = (ze2 - zs + 0.2) / n
            for i, ch in enumerate(board):
                glyph(M_, F, ch, 0.0, y - 1.09, ze2 + 0.5 - hh * (i + 0.5), min(1.3, hh * 0.9))
        return uL, uD
    ze = top * (0.42 if top > 12 else 0.5)
    h = ze - 0.9
    box(M_, F, -bl / 2, -bd / 2, bl / 2, bd / 2, 0, h, "redwall")
    front(M_, F, bl, bd, 0, h, bay, lod, open_every=open_mid)
    front(M_, F.turned(90), bd, bl, 0, h, bay, lod)
    brackets(M_, F, bl, bd, h, 0.9)
    roof(M_, F, L, D, ze, top - ze, kind, sp=sp, lift=1.1, beasts=beasts, orn=orn, nv=7, pw=1.6)
    return L, D


# ---------------------------------------------------------------- marble terraces and balustrades
def post(M_, x, y, z):
    s = 0.15
    q = [(x - s, y - s), (x + s, y - s), (x + s, y + s), (x - s, y + s)]
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        M_.face([(a[0], a[1], z), (b[0], b[1], z), (b[0], b[1], z + 1.05), (a[0], a[1], z + 1.05)], "marble")
    cyl(M_, (x, y, z), 0.23, 0.04, 1.05, 1.56, "marble", 5)


def rail(M_, pts, sp=1.9, spouts=True, out=1):
    """A carved marble balustrade along 3D points: posts, pierced panels, and the dragon-head spouts below."""
    for a, b in zip(pts, pts[1:]):
        a, b = V(a), V(b)
        L = (b - a).length
        if L < 0.8:
            continue
        n = max(1, int(round(L / sp)))
        d = (b - a) / n
        side = V((d.y, -d.x, 0)).normalized() * out
        for i in range(n + 1):
            p = a + d * i
            post(M_, p.x, p.y, p.z)
            if spouts:
                bar(M_, p + V((0, 0, -0.32)), p + side * 0.85 + V((0, 0, -0.40)), 0.24, 0.26, "marbled")
        for i in range(n):
            p, q = a + d * i, a + d * (i + 1)
            bar(M_, p, q, 0.16, 0.46, "marble")
            bar(M_, p + V((0, 0, 0.72)), q + V((0, 0, 0.72)), 0.22, 0.18, "marble")
            bar(M_, p.lerp(q, 0.42), p.lerp(q, 0.58), 0.14, 0.74, "marble")


def stairs(M_, F, w, z0, z1, carved=False, rails=True):
    """A flight starting at F (top edge, middle), falling towards -v from z1 to z0."""
    n = max(2, int(round((z1 - z0) / 0.18)))
    run = 0.36
    L = n * run
    ramp = w * 0.30 if carved else 0.0
    parts = [(-w / 2, -ramp / 2), (ramp / 2, w / 2)] if carved else [(-w / 2, w / 2)]
    for a, b in parts:
        for i in range(n):
            za = z1 - (z1 - z0) * i / n
            zb = z1 - (z1 - z0) * (i + 1) / n
            v1, v2 = -run * i, -run * (i + 1)
            M_.face([F.p(a, v2, zb), F.p(b, v2, zb), F.p(b, v1, zb), F.p(a, v1, zb)], "marbled")
            M_.face([F.p(a, v1, zb), F.p(b, v1, zb), F.p(b, v1, za), F.p(a, v1, za)], "marble")
    if carved:
        M_.face([F.p(-ramp / 2, -L, z0 + 0.15), F.p(ramp / 2, -L, z0 + 0.15), F.p(ramp / 2, 0, z1 + 0.05), F.p(-ramp / 2, 0, z1 + 0.05)], "marbled")
        for i in range(int(L / 0.9)):
            t = (i + 0.5) / int(L / 0.9)
            u = ramp * 0.25 * math.sin(i * 2.1)
            c = F.p(u, -L * (1 - t), z0 + 0.15 + (z1 - z0) * t)
            cyl(M_, c, 0.7, 0.2, -0.05, 0.14, "marble", 7)
    for q in (-w / 2, w / 2):
        M_.face([F.p(q, -L, z0), F.p(q, 0, z0), F.p(q, 0, z1), F.p(q, -L, z0 + 0.12)], "marble")
        if rails:
            rail(M_, [F.p(q, -L, z0 + 0.05), F.p(q, 0, z1)], 1.6, False)
    return L


def slab_poly(M_, pts, z0, z1, m, top):
    """A prism over a polygon given anticlockwise as (x, y)."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        M_.face([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], m)
    M_.face([(x, y, z1) for x, y in pts], top)


def terrace(M_):
    """The three-tiered white marble terrace in the shape of the character 工 that carries the three great halls."""
    F0 = Frame(ax(0), 0.0)
    for k, (zb, zt, ins) in enumerate(((0.0, 2.7, 0.0), (2.7, 5.4, 4.2), (5.4, TERR, 8.4))):
        s_w, n_w, waist = 67.0 - ins, 65.0 - ins, 40.0 - ins
        v0, v1, v2, v3 = -92.0 + ins, -6.0 - ins, 44.0 + ins, 106.0 - ins
        poly = [(-s_w, v0), (s_w, v0), (s_w, v1), (waist, v1), (waist, v2), (n_w, v2), (n_w, v3), (-n_w, v3), (-n_w, v2), (-waist, v2), (-waist, v1), (-s_w, v1)]
        P = [F0.p(u, v)[:2] for u, v in poly]
        slab_poly(M_, P, zb, zt, "marble", "pavec")
        for z, e in ((zb + 0.05, 0.35), (zb + 0.75, 0.15), (zt - 0.55, 0.30)):     # the mouldings of the stone base
            for (u0, w0), (u1, w1) in zip(poly, poly[1:] + poly[:1]):
                d = V((u1 - u0, w1 - w0, 0)).normalized()
                n = V((d.y, -d.x, 0)) * e * 0.5
                bar(M_, F0.p(u0 + n.x, w0 + n.y, z), F0.p(u1 + n.x, w1 + n.y, z), e, 0.22, "marbled")
        gap = {0: [(-30, -22), (-7, 7), (22, 30)], 6: [(-30, -22), (-7, 7), (22, 30)]}
        for i, ((u0, w0), (u1, w1)) in enumerate(zip(poly, poly[1:] + poly[:1])):
            holes = sorted(gap.get(i, []), reverse=u1 < u0)
            if i in (2, 10, 4, 8):
                holes = []
            cur = u0
            segs = []
            for a, b in holes:
                first, second = (a, b) if u1 > u0 else (b, a)
                segs.append(((cur, w0), (first, w1)))
                cur = second
            segs.append(((cur, w0), (u1, w1)))
            for (a0, b0), (a1, b1) in segs:
                rail(M_, [F0.p(a0, b0, zt), F0.p(a1, b1, zt)])
        # stairs on the south and north faces
        for uc, w, carved in ((0.0, 13.0, True), (-26.0, 7.0, False), (26.0, 7.0, False)):
            stairs(M_, F0.at(uc, v0), w, zb, zt, carved)
            stairs(M_, F0.at(uc, v3, deg=180), w, zb, zt, carved)
        # side stairs
        for u, v, deg in ((-(s_w), -48.0, -90), (s_w, -48.0, 90), (-n_w, 74.0, -90), (n_w, 74.0, 90)):
            stairs(M_, F0.at(u, v, deg=deg), 7.0, zb, zt)
    # the bronze incense burners, cranes and tortoises in front of the hall
    for u, v in [(s * u, -78.0) for s in (-1, 1) for u in (9, 16, 34, 41)]:
        c = F0.p(u, v, TERR)
        cyl(M_, c, 0.35, 0.25, 0, 0.8, "bronze")
        cyl(M_, c, 0.6, 0.95, 0.8, 1.5, "bronze")
        cyl(M_, c, 0.9, 0.2, 1.5, 2.3, "bronze")


# ---------------------------------------------------------------- the three great halls and the axis
def three_halls(M_):
    # Hall of Supreme Harmony: 11 bays by 5, the double-eaved hip roof, 35.05 m from the court to the top
    hall(M_, Frame(ax(-45), -45.0), 66.0, 39.0, TERR, 35.05 - TERR - 2.48, "hip", True, over=3.0, bay=5.6, beasts=10, orn=1.1, sp=0.72, open_mid=1, board="太和殿")
    for s in (-1, 1):                          # the red walls that close the court either side of the hall
        court_wall(M_, [(ax(-40) + s * 33.5, -40.0), (ax(-40) + s * 100.0, -40.0 + s * 2.6)], h=12.5)
    # Hall of Central Harmony: square, one four-sided roof with a gilded ball
    F = Frame(ax(19), 19.0, z=TERR)
    hall(M_, F.at(0, 0, -TERR), 26.0, 26.0, TERR, 15.6, "hip", False, over=3.2, bay=3.9, beasts=7, orn=0.9, sp=0.66, open_mid=1)
    finial(M_, F, 15.3, 1.15)
    # Hall of Preserving Harmony: 9 bays by 5, hip and gable with a double eave
    hall(M_, Frame(ax(76), 76.0), 53.0, 28.0, TERR, 19.9, "xie", True, over=3.0, bay=5.2, beasts=9, orn=1.0, sp=0.72, open_mid=1, board="保和殿")


def gate_hall(M_, y, L, D, base, top, kind="xie", bay=6.0, open_mid=2, board="太和门"):
    """A gate that is a hall on a marble base with balustrades and stairs front and back."""
    F = Frame(ax(y), y)
    w, d = L / 2 + 4.0, D / 2 + 4.0
    P = [F.p(u, v)[:2] for u, v in ((-w, -d), (w, -d), (w, d), (-w, d))]
    slab_poly(M_, P, 0.0, base, "marble", "pavec")
    for (u0, u1, v) in ((-w, -L * 0.34, -d), (-L * 0.20, -6, -d), (6, L * 0.20, -d), (L * 0.34, w, -d)):
        rail(M_, [F.p(u0, v, base), F.p(u1, v, base)])
        rail(M_, [F.p(u1, -v, base), F.p(u0, -v, base)])
    rail(M_, [F.p(-w, d, base), F.p(-w, -d, base)])
    rail(M_, [F.p(w, -d, base), F.p(w, d, base)])
    for uc, ww, c in ((0.0, 11.0, True), (-L * 0.27, L * 0.13, False), (L * 0.27, L * 0.13, False)):
        stairs(M_, F.at(uc, -d), ww, 0.0, base, c)
        stairs(M_, F.at(uc, d, deg=180), ww, 0.0, base, c)
    hall(M_, F, L, D, base, top, kind, True, over=2.6, bay=bay, beasts=7, orn=0.95, sp=0.75, open_mid=open_mid, board=board)


def lion(M_, F, z=0.0):
    """A gilded bronze lion on its plinth, kept plain."""
    box(M_, F, -0.9, -1.1, 0.9, 1.1, z, z + 1.5, "marble")
    box(M_, F, -0.6, -0.3, 0.6, 0.8, z + 1.5, z + 2.4, "gold")
    box(M_, F, -0.45, -0.75, 0.45, 0.1, z + 1.5, z + 2.9, "gold")
    cyl(M_, F.p(0, -0.6, z), 0.5, 0.35, 2.7, 3.5, "gold", 8)


def arch(M_, F, u, v, w, h, facing):
    """A dark passage on a wall face at depth v: facing -1 looks towards -v."""
    r = w / 2
    pts = [F.p(u - r, v + facing * 0.08, 0.02), F.p(u + r, v + facing * 0.08, 0.02)]
    pts += [F.p(u + r * math.cos(math.pi * i / 10), v + facing * 0.08, h - r + r * math.sin(math.pi * i / 10)) for i in range(11)]
    M_.face(pts if facing < 0 else pts[::-1], "arch")
    for i in range(10):
        a, b = math.pi * i / 10, math.pi * (i + 1) / 10
        R = r + 0.25
        bar(M_, F.p(u + R * math.cos(a), v + facing * 0.15, h - r + R * math.sin(a)), F.p(u + R * math.cos(b), v + facing * 0.15, h - r + R * math.sin(b)), 0.35, 0.45, "citycap")


def base_block(M_, F, w, d, h, arches, batter=0.8, m="redwall"):
    """A gate's great plinth: sloping red walls, a stone foot, a parapet."""
    A = [F.p(u, v, 0) for u, v in ((-w / 2 - batter, -d / 2 - batter), (w / 2 + batter, -d / 2 - batter), (w / 2 + batter, d / 2 + batter), (-w / 2 - batter, d / 2 + batter))]
    B = [F.p(u, v, h) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    for i in range(4):
        j = (i + 1) % 4
        M_.face([A[i], A[j], B[j], B[i]], m)
    M_.face(B, "stone")
    box(M_, F, -w / 2 - batter - 0.1, -d / 2 - batter - 0.1, w / 2 + batter + 0.1, d / 2 + batter + 0.1, 0, 0.9, "marbled")
    for i in range(4):
        bar(M_, B[i], B[(i + 1) % 4], 0.9, 1.2, m)
        bar(M_, V(B[i]) + V((0, 0, 1.2)), V(B[(i + 1) % 4]) + V((0, 0, 1.2)), 1.2, 0.35, "tile")
    for u, aw, ah in arches:
        for s in (-1, 1):
            arch(M_, F, u, s * (d / 2 + batter * 0.5), aw, ah, s)


def meridian_gate(M_):
    """The Meridian Gate: a U of high red walls open to the south, the nine-bay hall in the middle and four pavilions,
    joined by long galleries. 37.95 m to the top."""
    H = 12.0
    y = -422.0
    x = ax(y)
    F = Frame(x, y, 1.2)
    base_block(M_, F, 126.0, 30.0, H, ((-13.0, 5.0, 7.0), (0.0, 6.4, 8.0), (13.0, 5.0, 7.0)))
    for s in (-1, 1):                                    # the two arms of the U
        A = Frame(*F.p(s * 51.0, -54.0)[:2], 1.2)
        base_block(M_, A, 22.0, 78.0, H, ())
        arch(M_, Frame(*F.p(s * 39.5, -30.0)[:2], 1.2 + 90), 0, 0, 5.0, 7.0, s)
        G = Frame(*F.p(s * 51.0, -47.0)[:2], 1.2 + 90, H)          # the gallery along the arm: 13 bays
        box(M_, G, -27, -4.6, 27, 4.6, 0, 5.2, "redwall")
        front(M_, G, 54, 9.2, 0, 5.2, 4.2, 2)
        roof(M_, G, 59, 14.0, 5.6, 4.8, "xie", sp=0.75, beasts=3, orn=0.8)
        for yy in (-8.0, -82.0):                          # the four square pavilions, two roofs and a gilded ball
            P = Frame(*F.p(s * 51.0, yy)[:2], 1.2, H)
            box(M_, P, -7.2, -7.2, 7.2, 7.2, 0, 6.4, "redwall")
            front(M_, P, 14.4, 14.4, 0, 6.4, 3.6, 2)
            front(M_, P.turned(90), 14.4, 14.4, 0, 6.4, 3.6, 2)
            brackets(M_, P, 14.4, 14.4, 6.4, 0.8)
            roof(M_, P, 19.6, 19.6, 7.4, 7.5, "hip", sp=0.7, vcap=0.34, beasts=5, orn=0.8)
            box(M_, P, -5.6, -5.6, 5.6, 5.6, 8.0, 11.6, "redwall")
            front(M_, P.at(0, 0, 9.4), 11.2, 11.2, 0, 2.2, 3.6, 1)
            front(M_, P.at(0, 0, 9.4, 90), 11.2, 11.2, 0, 2.2, 3.6, 1)
            roof(M_, P, 15.6, 15.6, 11.8, 6.8, "hip", sp=0.65, beasts=5, orn=0.8, nv=6)
            finial(M_, P, 18.3, 1.0)
    hall(M_, F, 66.0, 31.0, H + 0.6, 37.95 - H - 0.6 - 2.92, "hip", True, over=3.0, bay=6.0, beasts=9, orn=1.3, sp=0.75, board="午门")
    box(M_, F, -31, -14, 31, 14, H, H + 0.6, "marble")


def north_gate(M_):
    """The Gate of Divine Might (Shenwu): three arches in the wall, a double-eaved hall on top. 31 m."""
    F = Frame(ax(511), 511.5, 2.4)
    base_block(M_, F, 51.0, 27.0, 10.0, ((-12.0, 4.4, 6.0), (0.0, 5.2, 6.6), (12.0, 4.4, 6.0)))
    rail(M_, [F.p(-22, -11, 10), F.p(22, -11, 10), F.p(22, 11, 10), F.p(-22, 11, 10), F.p(-22, -11, 10)], spouts=False)
    hall(M_, F, 43.0, 21.0, 10.0, 31.0 - 10.0 - 1.3, "hip", True, over=2.6, bay=5.5, beasts=7, orn=0.95, sp=0.72, board="神武门")
    for z, w, m in ((6.9, 4.4, "white"),):               # the white name board over the middle arch
        box(M_, F, -w, 14.2, w, 14.45, z, z + 2.2, m)
        A = F.turned(180)
        for i, ch in enumerate("故宫博物院"):
            glyph(M_, A, ch, -3.2 + i * 1.6, -14.49, z + 1.1, 1.35, "dark")


def side_gate(M_, x, y, ang):
    F = Frame(x, y, ang)
    base_block(M_, F, 45.0, 24.0, 10.0, ((-10.0, 4.2, 5.8), (0.0, 4.8, 6.4), (10.0, 4.2, 5.8)))
    hall(M_, F, 39.0, 20.0, 10.0, 19.0, "hip", True, over=2.4, bay=5.2, beasts=5, orn=0.9, sp=0.8, lod=1)


def inner_court(M_):
    gate_hall(M_, 171.0, 31.0, 17.0, 1.8, 13.0, "xie", bay=5.2, open_mid=1, board="乾清门")       # Gate of Heavenly Purity
    for s in (-1, 1):
        lion(M_, Frame(ax(150) + s * 11, 150.0))
        for k in range(4):                                                        # the slanting screen walls beside it
            bar(M_, (ax(168) + s * (20 + k * 2.6), 168.0 - k * 2.4, 0), (ax(168) + s * (22.6 + k * 2.6), 165.6 - k * 2.4, 0), 0.7, 4.2, "redwall")
    # the raised platform of the three back halls and the walk up to it
    F = Frame(ax(305), 305.0)
    for u0, v0, u1, v1 in ((-29, -55, 29, -17), (-18, -17, 18, 22), (-29, 22, 29, 49)):
        P = [F.p(u, v)[:2] for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        slab_poly(M_, P, 0.0, 2.6, "marble", "pavec")
    for pts in (((-29, -17), (-29, -55), (-6, -55)), ((6, -55), (29, -55), (29, -17)), ((29, 22), (29, 49), (6, 49)), ((-6, 49), (-29, 49), (-29, 22)),
                ((18, -17), (18, 22)), ((-18, 22), (-18, -17))):
        rail(M_, [F.p(u, v, 2.6) for u, v in pts])
    stairs(M_, F.at(0, -55), 10.0, 0.0, 2.6, True)
    stairs(M_, F.at(0, 49, deg=180), 10.0, 0.0, 2.6)
    P = [F.p(u, v)[:2] for u, v in ((-4.5, -125), (4.5, -125), (4.5, -55), (-4.5, -55))]
    slab_poly(M_, P, 0.0, 1.8, "marbled", "path")
    rail(M_, [F.p(-4.5, -125, 1.8), F.p(-4.5, -58, 1.8)], spouts=False)
    rail(M_, [F.p(4.5, -58, 1.8), F.p(4.5, -125, 1.8)], spouts=False)
    hall(M_, Frame(ax(271), 271.0), 49.0, 28.0, 2.6, 19.0, "hip", True, over=2.8, bay=4.8, beasts=9, orn=1.0, sp=0.75, open_mid=1, board="乾清宫")    # Palace of Heavenly Purity
    F = Frame(ax(308), 308.0, z=2.6)
    hall(M_, F.at(0, 0, -2.6), 21.0, 21.0, 2.6, 11.6, "hip", False, over=2.5, bay=3.6, beasts=5, orn=0.8, sp=0.66, open_mid=1)                     # Hall of Union
    finial(M_, F, 11.4, 0.85)
    hall(M_, Frame(ax(340), 340.0), 49.0, 22.0, 2.6, 16.0, "xie", True, over=2.6, bay=4.8, beasts=7, orn=0.9, sp=0.75)                              # Palace of Earthly Tranquillity


# ---------------------------------------------------------------- city wall, moat, corner towers
def wall_run(M_, a, b, gaps):
    """The city wall from a to b: 8.62 m at the foot, 6.66 m on top, 7.9 m high, with its parapets."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    L = (b - a).length
    u = (b - a) / L
    n = V((u.y, -u.x, 0))                                 # outward for corners given anticlockwise
    cuts = [0.0]
    for g in sorted(((V((x, y, 0)) - a).dot(u), w) for x, y, w in gaps):
        cuts += [g[0] - g[1] / 2, g[0] + g[1] / 2]
    cuts.append(L)
    for s0, s1 in zip(cuts[::2], cuts[1::2]):
        if s1 - s0 < 1:
            continue
        p, q = a + u * s0, a + u * s1
        sec = [(4.31, 0), (3.33, WALL_H), (-3.33, WALL_H), (-4.31, 0)]
        A = [p + n * e + V((0, 0, z)) for e, z in sec]
        B = [q + n * e + V((0, 0, z)) for e, z in sec]
        M_.face([A[0], B[0], B[1], A[1]], "citywall")
        M_.face([A[1], B[1], B[2], A[2]], "stone")
        M_.face([A[2], B[2], B[3], A[3]], "citywall")
        M_.face(A[::-1], "citywall")
        M_.face(B, "citywall")
        top = V((0, 0, WALL_H))
        bar(M_, p + n * 3.05 + top, q + n * 3.05 + top, 0.55, 1.0, "citywall")
        bar(M_, p - n * 3.05 + top, q - n * 3.05 + top, 0.55, 1.15, "redwall")
        bar(M_, p - n * 3.05 + top + V((0, 0, 1.15)), q - n * 3.05 + top + V((0, 0, 1.15)), 0.95, 0.28, "tile")
        k = int((s1 - s0) / 3.6)
        for i in range(k):                                # the merlons of the outer parapet
            c = p + u * ((i + 0.5) * (s1 - s0) / max(1, k)) + n * 3.05 + V((0, 0, WALL_H + 1.0))
            bar(M_, c - u * 0.75, c + u * 0.75, 0.55, 0.75, "citycap")
        bar(M_, p + n * 3.62 + V((0, 0, WALL_H - 0.35)), q + n * 3.62 + V((0, 0, WALL_H - 0.35)), 0.35, 0.3, "citycap")


def corner_tower(M_, x, y, su, sv):
    """A corner tower: a square core with porches, three eaves, crossed hip-and-gable roofs and a gilded ball. 27.5 m.
    su, sv: the directions along the walls (the long porches)."""
    k_ = 1.18
    F = Frame(x, y, AXIS, 0.0)
    P = [F.p(u, v)[:2] for u, v in ((-9, -9), (9, -9), (9, 9), (-9, 9))]
    slab_poly(M_, P, 0.0, WALL_H + 0.3, "citywall", "stone")
    F = Wide(F.x, F.y, F.ang, WALL_H + 0.3, k_)
    rail(M_, [F.p(u, v, 0) for u, v in ((-8.8, -8.8), (8.8, -8.8), (8.8, 8.8), (-8.8, 8.8), (-8.8, -8.8))], spouts=False)
    box(M_, F, -4.4, -4.4, 4.4, 4.4, 0, 8.4, "redwall")
    for k, (du, dv, ln) in enumerate(((su, 0, 4.4), (-su, 0, 1.9), (0, sv, 4.4), (0, -sv, 1.9))):
        ang = 0 if du else 90
        d = du or dv
        A = F.at(du * (4.4 + ln / 2), dv * (4.4 + ln / 2), 0, ang)       # a porch with its own small gabled roof
        box(M_, A, -ln / 2, -3.2, ln / 2, 3.2, 0, 4.6, "redwall")
        front(M_, A, ln, 6.4, 0, 4.6, 2.2, 1)
        front(M_, A.turned(90), 6.4, ln, 0, 4.6, 2.2, 1, sides=(-d if du else -d,))
        roof(M_, A, ln + 2.6, 9.4, 5.1, 3.0, "xie", sp=0.55, lift=0.7, beasts=3, orn=0.55)
    front(M_, F, 8.8, 8.8, 0, 5.0, 2.9, 1)
    front(M_, F.turned(90), 8.8, 8.8, 0, 5.0, 2.9, 1)
    brackets(M_, F, 8.8, 8.8, 7.8, 0.7, 0.9)
    roof(M_, F, 13.4, 13.4, 8.8, 5.6, "hip", sp=0.55, vcap=0.36, beasts=3, orn=0.6)
    box(M_, F, -3.6, -3.6, 3.6, 3.6, 9.0, 12.4, "redwall")
    front(M_, F.at(0, 0, 10.2), 7.2, 7.2, 0, 2.2, 1.8, 1)
    front(M_, F.at(0, 0, 10.2, 90), 7.2, 7.2, 0, 2.2, 1.8, 1)
    brackets(M_, F, 7.2, 7.2, 11.8, 0.7, 0.9)
    for deg, z in ((0, 0.0), (90, 0.04)):                                  # two roofs crossed: a gable on all four sides
        roof(M_, F.turned(deg), 11.8, 10.2, 12.8 + z, 5.0, "xie", sp=0.55, lift=0.9, beasts=3, orn=0.65, nv=5)
    finial(M_, F, 16.8, 0.8)


def city_walls(M_):
    sw, se, ne, nw = CORNERS
    wall_run(M_, sw, se, [(ax(-422), -430.0, 128.0)])
    wall_run(M_, se, ne, [(397.0, -328.0, 44.0)])
    wall_run(M_, ne, nw, [(ax(511), 522.0, 52.0)])
    wall_run(M_, nw, sw, [(-352.5, -318.0, 44.0)])
    side_gate(M_, 396.5, -328.0, 92.2)
    side_gate(M_, -352.3, -318.0, 92.4)
    for (x, y), su, sv in zip(CORNERS, (1, -1, -1, 1), (1, 1, -1, -1)):
        corner_tower(M_, x, y, su, sv)


def moat_edges(M_, mp):
    """Dressed stone banks along the moat, and marble balustrades along the Golden Water River."""
    for w in mp.water:
        xs, ys = [p[0] for p in w], [p[1] for p in w]
        if max(xs) - min(xs) > 600 and max(ys) - min(ys) > 800 and abs(sum(xs) / len(xs)) < 200:
            for (x0, y0), (x1, y1) in zip(w, w[1:] + w[:1]):
                n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 2.0))
                for i in range(n):                                  # broken where the bridge lands
                    a = (x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)
                    b = (x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (i + 1) / n)
                    if not (NB[0] - 1 < (a[0] + b[0]) / 2 < NB[2] + 1 and NB[1] - 6 < (a[1] + b[1]) / 2 < NB[3] + 6):
                        bar(M_, (a[0], a[1], -0.1), (b[0], b[1], -0.1), 0.9, 0.95, "stone")
        elif -150 < sum(xs) / len(xs) < 150 and -370 < sum(ys) / len(ys) < -300:
            for (x0, y0), (x1, y1) in zip(w, w[1:] + w[:1]):
                mx = (x0 + x1) / 2
                bar(M_, (x0, y0, 0.0), (x1, y1, 0.0), 0.8, 0.35, "marbled")
                if abs(mx - ax(-355) + 0) > 27:
                    rail(M_, [(x0, y0, 0.35), (x1, y1, 0.35)], 1.7, False)


def river_bridges(M_):
    """The five marble bridges over the Golden Water River: arched decks with balustrades, the middle one widest."""
    for k, (du, w) in enumerate(((-21.0, 4.6), (-10.8, 5.0), (0.0, 7.2), (10.8, 5.0), (21.0, 4.6))):
        yc = -354.4 + (abs(du) / 21.0) ** 2 * 2.6
        F = Frame(ax(yc) + du, yc, AXIS)
        half = 12.0 if k == 2 else 10.5
        z = lambda v: 0.45 + 1.45 * max(0.0, 1 - (v / half) ** 2)
        n = 12
        vs = [-half + 2 * half * i / n for i in range(n + 1)]
        for a, b in zip(vs, vs[1:]):
            M_.face([F.p(-w / 2, a, z(a)), F.p(w / 2, a, z(a)), F.p(w / 2, b, z(b)), F.p(-w / 2, b, z(b))], "path")
            for s in (-1, 1):
                q = [F.p(s * w / 2, a, -0.2), F.p(s * w / 2, b, -0.2), F.p(s * w / 2, b, z(b)), F.p(s * w / 2, a, z(a))]
                M_.face(q if s > 0 else q[::-1], "marble")
        for s in (-1, 1):
            rail(M_, [F.p(s * (w / 2 - 0.15), v, z(v)) for v in vs[::2]], 1.6, False)
            # the round arch seen from the side
            side = F.at(s * w / 2, 0.0, 0.0, 90)
            arch(M_, side, 0, 0, 4.6, 1.35, -s)


NB = (-36.0, 543.0, 12.5, 599.0)          # the stone bridge over the moat before the north gate (the map's outline, squared up)
NB_Z = 0.55


def north_bridge(M_, G):
    """The straight stone bridge to the Gate of Divine Might, with its balustrades, and the paved plaza before the gate."""
    x0, y0, x1, y1 = NB
    F = Frame((x0 + x1) / 2, (y0 + y1) / 2, 0.0)
    w, l = (x1 - x0) / 2, (y1 - y0) / 2
    box(M_, F, -w, -l, w, l, -0.9, NB_Z, "stone", top="pavec")
    for s in (-1, 1):
        rail(M_, [F.p(s * (w - 0.35), -l, NB_Z), F.p(s * (w - 0.35), l, NB_Z)], spouts=False, out=s)
        box(M_, F, min(s * w, s * (w + 0.25)), -l, max(s * w, s * (w + 0.25)), l, NB_Z - 0.35, NB_Z, "marble")
        side = F.at(s * (w + 0.27), 0.0, -0.55, 90)
        for u in (-15.0, 0.0, 15.0):
            arch(M_, side, u, 0.0, 2.2, 1.15, -s)
    for a, b in ((-w + 1.2, -6.0), (-3.6, 3.6), (6.0, w - 1.2)):
        G.face([F.p(a, -l, NB_Z + 0.03), F.p(b, -l, NB_Z + 0.03), F.p(b, l, NB_Z + 0.03), F.p(a, l, NB_Z + 0.03)], "path" if a < 0 < b else "paveb")
    G.face([(-64.0, 522.0, 0.16), (42.0, 524.0, 0.16), (42.0, 545.0, 0.16), (-64.0, 543.0, 0.16)], "pavec")


def on_my_deck(x, y):
    """On a bridge this file builds (so people there are not in the water)."""
    if NB[0] + 0.6 < x < NB[2] - 0.6 and NB[1] < y < NB[3]:
        return True
    for du, w in ((-21.0, 4.6), (-10.8, 5.0), (0.0, 7.2), (10.8, 5.0), (21.0, 4.6)):
        yc = -354.4 + (abs(du) / 21.0) ** 2 * 2.6
        if abs(x - (ax(yc) + du)) < w / 2 and abs(y - yc) < 12.0:
            return True
    return False


# ---------------------------------------------------------------- the footprint generator
def main_angle(p):
    e = max(zip(p, p[1:] + p[:1]), key=lambda s: math.dist(*s))
    a = math.degrees(math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0]))
    return (a + 45.0) % 90.0 - 45.0


def decompose(p):
    """A footprint as rectangles: (angle, [(cu, cv, w, d)] in the turned frame, centre)."""
    cx = sum(q[0] for q in p) / len(p)
    cy = sum(q[1] for q in p) / len(p)
    a = main_angle(p)
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    r = [((x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c) for x, y in p]
    us, vs = [q[0] for q in r], [q[1] for q in r]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    W, D = u1 - u0, v1 - v0
    area = abs(pf_city.area(p))
    if area / max(1.0, W * D) > 0.80 or W * D < 60:
        return a, [((u0 + u1) / 2, (v0 + v1) / 2, W, D)], (cx, cy)
    cell = max(1.2, max(W, D) / 90.0)
    nu, nv = max(1, int(round(W / cell))), max(1, int(round(D / cell)))
    du, dv = W / nu, D / nv
    g = [[pf_city.inside(r, u0 + (i + 0.5) * du, v0 + (j + 0.5) * dv) for i in range(nu)] for j in range(nv)]
    out, total = [], sum(map(sum, g))
    left = total
    while left > 0.12 * total and len(out) < 7:
        best, H = None, [0] * nu
        for j in range(nv):
            H = [H[i] + 1 if g[j][i] else 0 for i in range(nu)]
            st = []
            for i, h in enumerate(H + [0]):
                start = i
                while st and st[-1][1] > h:
                    start, hh = st.pop()
                    wm, hm = (i - start) * du, hh * dv
                    score = wm * hm if min(wm, hm) >= 3.0 else 0
                    if score and (best is None or score > best[0]):
                        best = (score, start, i, j - hh + 1, j + 1)
                st.append((start, h))
        if not best or best[0] < 14:
            break
        _, i0, i1, j0, j1 = best
        for j in range(j0, j1):
            for i in range(i0, i1):
                left -= bool(g[j][i])
                g[j][i] = False
        out.append((u0 + (i0 + i1) / 2 * du, v0 + (j0 + j1) / 2 * dv, (i1 - i0) * du, (j1 - j0) * dv))
    return a, out, (cx, cy)


def walls4(M_, F, L, D, z0, z1, m):
    c = [(-L / 2, -D / 2), (L / 2, -D / 2), (L / 2, D / 2), (-L / 2, D / 2)]
    for (a, b), (x, y) in zip(c, c[1:] + c[:1]):
        M_.face([F.p(a, b, z0), F.p(x, y, z0), F.p(x, y, z1), F.p(a, b, z1)], m)


def near_cameras(x, y):
    """Where a fixed camera looks from close by: the north end seen from Jingshan, and round the great court."""
    return (280 < y < 600 and abs(x - ax(y)) < 190) or (-300 < y < 20 and 40 < abs(x - ax(y)) < 150)


def far_house(M_, F, bl, bd, L_, D_, wh, rise, kind):
    walls4(M_, F, bl, bd, 0.0, wh, "redwall")
    for s in (-1, 1):
        for a, b, m, off in ((0.35, wh - min(1.1, wh * 0.24), "lattice", 0.05), (wh - min(1.1, wh * 0.24), wh, "teal", 0.08)):
            q = [F.p(-bl * 0.46, s * (bd / 2 + off), a), F.p(bl * 0.46, s * (bd / 2 + off), a), F.p(bl * 0.46, s * (bd / 2 + off), b), F.p(-bl * 0.46, s * (bd / 2 + off), b)]
            M_.face(q if s < 0 else q[::-1], m)
    roof(M_, F, L_, D_, wh + 0.25, rise, kind, sp=3.4, lift=0.7, orn=0.6, nv=1 if D_ < 11 else 2, lite=True, far=True)


def range_house(M_, F, L, D, total, style, name="", big=False):
    """One mapped wing as a Chinese building: base, red (or grey) walls, painted beam, tiled roof."""
    grey = style == "grey"
    if D > L:
        F, L, D = F.turned(90), D, L
    if D < 2.8:
        court_wall(M_, [F.p(-L / 2, 0)[:2], F.p(L / 2, 0)[:2]], grey)
        return
    if total:
        wh = min(9.0, max(2.6, total * 0.5))
        rise = max(1.0, total - wh - 0.5)
    else:
        wh = 2.8 + min(D, 16.0) * 0.13 + rnd.uniform(-0.2, 0.3) - (0.5 if grey else 0.0)
        rise = min(5.2, max(1.2, D * 0.27))
    over = 0.55 if grey else min(1.8, max(0.7, D * 0.11))
    L_, D_ = L + (0.3 if grey else over), D + (0.3 if grey else over)
    bl, bd = L_ - 2 * over, D_ - 2 * over
    if bl < 1 or bd < 1:
        return
    pavilion = ("亭" in name) or (L < 9.5 and L / D < 1.2 and not grey)
    if grey:
        walls4(M_, F, bl, bd, 0.0, wh, "greywall")
        for i in (-1, 1):
            u = i * bl / 5
            q = [F.p(u - 0.6, -bd / 2 - 0.04, 0.0), F.p(u + 0.6, -bd / 2 - 0.04, 0.0), F.p(u + 0.6, -bd / 2 - 0.04, 2.1), F.p(u - 0.6, -bd / 2 - 0.04, 2.1)]
            M_.face(q, "hkdoor" if i > 0 else "dark")
        zr = wh + rise * 0.9
        hl, hd = L_ / 2, D_ / 2
        n = max(2, min(10, int(L_ / 2.2)))
        for i in range(n):                                   # two pitches, banded like rows of tiles
            u0, u1 = -hl + L_ * i / n, -hl + L_ * (i + 1) / n
            m = "greytile" if i % 2 == 0 else "greytileb"
            M_.face([F.p(u0, -hd, wh), F.p(u1, -hd, wh), F.p(u1, 0, zr), F.p(u0, 0, zr)], m)
            M_.face([F.p(u0, 0, zr), F.p(u1, 0, zr), F.p(u1, hd, wh), F.p(u0, hd, wh)], m)
        for sx in (-1, 1):
            g = [F.p(sx * bl / 2, -hd, wh), F.p(sx * bl / 2, hd, wh), F.p(sx * bl / 2, 0, zr)]
            M_.face(g if sx > 0 else g[::-1], "greywall")
        bar(M_, F.p(-hl, 0, zr - 0.05), F.p(hl, 0, zr - 0.05), 0.35, 0.3, "greyridge")
        return
    cx_, cy_, _ = F.p(0, 0, 0)
    near = near_cameras(cx_, cy_)
    if not near and not pavilion:
        kind = "gable" if D < 6.5 or L_ / D_ > 3.6 else "xie" if L * D > 420 or rnd.random() < 0.6 else "gable"
        far_house(M_, F, bl, bd, L_, D_, wh, rise + (1.5 if big else 0.0), kind)
        return
    if big or pavilion:
        box(M_, F, -L / 2, -D / 2, L / 2, D / 2, 0, 0.35, "marbled")
    if pavilion:
        for su in (-1, 1):
            for sv in (-1, 1):
                for u, v in ((su * bl / 2, sv * bd / 2), (su * bl / 6, sv * bd / 2), (su * bl / 2, sv * bd / 6)):
                    cyl(M_, F.p(u, v), 0.2, 0.18, 0.35, wh, "red", 6, False)
        box(M_, F, -bl / 2 + 0.7, -bd / 2 + 0.7, bl / 2 - 0.7, bd / 2 - 0.7, 0.35, wh, "lattice")
        box(M_, F, -bl / 2, -bd / 2, bl / 2, bd / 2, wh - 0.6, wh + 0.1, "teal", bottom=True)
        side = max(L_, D_) + 0.8
        roof(M_, F, side, side, wh + 0.4, rise + 0.8, "hip", sp=0.6, lift=0.8, beasts=2, orn=0.5)
        finial(M_, F, wh + rise + 1.0, 0.45)
        return
    walls4(M_, F, bl, bd, 0.0, wh, "redwall")
    lod = 2 if big else 0
    front(M_, F, bl, bd, 0.35, wh - 0.35, 5.0 if lod == 0 else 4.0, lod)
    for sx in (-1, 1):                                     # the beam carries round the ends
        A = F.turned(90)
        q = [A.p(-bd / 2, -sx * (bl / 2 + 0.05), wh - min(1.1, wh * 0.22)), A.p(bd / 2, -sx * (bl / 2 + 0.05), wh - min(1.1, wh * 0.22)), A.p(bd / 2, -sx * (bl / 2 + 0.05), wh), A.p(-bd / 2, -sx * (bl / 2 + 0.05), wh)]
        M_.face(q if sx > 0 else q[::-1], "teal")
    ratio = L_ / D_
    if D < 6.5 or ratio > 3.6:
        kind = "gable"
    elif L * D > 420:
        kind = "hip" if rnd.random() < 0.15 else "xie"
    else:
        kind = "xie" if rnd.random() < 0.6 else "gable"
    if big and L * D > 650 and D > 16:                      # the larger halls carry two eaves
        hall(M_, F, L_ + 1.5, D_ + 1.5, 0.35, wh + rise + 3.0, "xie", True, over=2.2, bay=4.8, beasts=2, orn=0.8, sp=1.6, lod=1)
        return
    roof(M_, F, L_, D_, wh + 0.25, rise, kind, sp=2.1 if L < 45 else 2.6, lift=0.7, beasts=2 if kind != "gable" and L * D > 260 else 0, orn=0.7, nv=2 if D > 8 else 1, lite=True)


def court_wall(M_, pts, grey=False, h=4.2):
    """A courtyard wall with its own little tiled roof."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.5:
            continue
        a, b = (x0, y0, 0), (x1, y1, 0)
        bar(M_, a, b, 0.75, 2.7 if grey else h, "greywall" if grey else "redwall")
        z = 2.7 if grey else h
        bar(M_, (x0, y0, z), (x1, y1, z), 1.35, 0.25, "greytile" if grey else "tile")
        bar(M_, (x0, y0, z + 0.25), (x1, y1, z + 0.25), 0.75, 0.25, "greytileb" if grey else "tile2")
        bar(M_, (x0, y0, z + 0.5), (x1, y1, z + 0.5), 0.3, 0.2, "greyridge" if grey else "ridge")


# ---------------------------------------------------------------- which mapped buildings are whose
def in_palace(x, y):
    return pf_city.inside(CORNERS, x, y)


def on_hill(x, y, k=1.0):
    return ((x - HILL_C[0]) / (HILL_RX * k)) ** 2 + ((y - HILL_C[1]) / (HILL_RY * k)) ** 2 < 1.0


def hand_zone(x, y):
    """Ground that the hand-built parts take over."""
    u = x - ax(y)
    if abs(u) < 74 and -118 < y < 114 and abs(u) < 70:
        return True                                                     # the great terrace
    if abs(u) < 34 and -284 < y < -232:
        return True                                                     # Gate of Supreme Harmony
    if -72 < u < 72 and -522 < y < -402:
        return True                                                     # Meridian Gate
    if abs(u) < 32 and 148 < y < 358:
        return True                                                     # the inner court's axis
    if abs(u) < 30 and 492 < y < 532:
        return True
    if math.hypot(x - 396, y + 328) < 27 or math.hypot(x + 352, y + 318) < 27:
        return True
    if any(math.hypot(x - a, y - b) < 14 for a, b in CORNERS):
        return True
    for a, b in zip(CORNERS, CORNERS[1:] + CORNERS[:1]):                 # the wall's own footprints
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
        if math.hypot(x - a[0] - t * dx, y - a[1] - t * dy) < 7.5:
            return True
    return False


TAKEN = []          # (building dict) the generator of this file builds
_init = pf_city.Map.__init__


def _claim(self, path):
    _init(self, path)
    keep, seen = [], []
    del TAKEN[:]
    for b in self.buildings:
        p = b["p"]
        x = sum(q[0] for q in p) / len(p)
        y = sum(q[1] for q in p) / len(p)
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        wall_like = (max(xs) - min(xs) > 250 or max(ys) - min(ys) > 250) and min(abs(x + 360), abs(x - 380), abs(y - 522), abs(y + 432)) < 40
        a = abs(pf_city.area(p))
        h = float(b.get("h") or 0)
        pal = in_palace(x, y)
        yellow = pal or on_hill(x, y, 1.1) or (-260 < x < 230 and 620 < y < 940) or (-320 < x < 360 and -1010 < y < -440)
        if hand_zone(x, y) or wall_like or (not yellow and any(math.hypot(x - u, y - v) < 90 for u, v in CORNERS)):
            continue
        if math.hypot(x, y) < 1040 and (yellow or (h <= 13 and a < 1500)):
            TAKEN.append((b, x, y, a, "yellow" if yellow else "grey"))
        else:
            keep.append(b)
    self.buildings = keep
    # no traffic, parking or benches inside the palace or on the hill; no paths buried in the hill
    gone = lambda x, y: in_palace(x, y) or on_hill(x, y, 1.0)
    mid = lambda p: p[len(p) // 2]
    for r in self.roads:                       # ids index this list (the engine's road grid), so nothing is removed
        if gone(*mid(r["p"])):
            r["foot"] = True
    self.drive = [r for r in self.drive if not gone(*mid(r["p"]))]
    self.areas = [a for a in self.areas if not (a["k"] in ("parking", "construction") and gone(*a["p"][0]))]
    bridge = lambda x, y: -45 < x < 22 and 535 < y < 605
    self.areas = [a for a in self.areas if not (a["k"] == "pier" and bridge(*a["p"][0]))]
    self.drive = [r for r in self.drive if not bridge(*mid(r["p"]))]
    self.points = [p for p in self.points if not gone(p["x"], p["y"])]
    self.trees = [t for t in self.trees if not (on_hill(t[0], t[1]) or (abs(t[0] - ax(t[1])) < 70 and -700 < t[1] < -420) or math.hypot(t[0] + 420, t[1] - 550) < 75 or (abs(t[0] - ax(t[1])) < 70 and -430 < t[1] < 360) or (abs(t[0] - ax(t[1])) < 85 and 500 < t[1] < 632))]


pf_city.Map.__init__ = _claim


def palace_buildings(mp, M_, G):
    groups = []
    for b, x, y, a, style in sorted(TAKEN, key=lambda t: -t[3]):          # OSM's stacked parts: keep the widest, the tallest height
        h = float(b.get("h") or 0)
        for g in groups:
            bx = g["bb"]
            if bx[0] - 0.5 <= x <= bx[2] + 0.5 and bx[1] - 0.5 <= y <= bx[3] + 0.5 and math.hypot(x - g["x"], y - g["y"]) < 4.0:
                g["h"] = max(g["h"], h)
                break
        else:
            xs, ys = [q[0] for q in b["p"]], [q[1] for q in b["p"]]
            groups.append({"b": b, "x": x, "y": y, "a": a, "h": h, "style": style, "bb": (min(xs), min(ys), max(xs), max(ys))})
    count = {"yellow": 0, "grey": 0}
    for g in groups:
        b, p, h, style = g["b"], g["b"]["p"], g["h"], g["style"]
        out = M_ if style == "yellow" else G
        if g["a"] < 9:
            continue
        name = str(b.get("name") or "")
        if b.get("k") == "wall" and not name.endswith("门"):
            court_wall(out, p + p[:1], style == "grey")
            continue
        ang, rects, (cx, cy) = decompose(p)
        F = Frame(cx, cy, ang)
        big = style == "yellow" and g["a"] > 550 and len(rects) == 1
        for cu, cv, w, d in rects:
            if 0 < h <= 3.2 and w * d > 150:                 # mapped platforms
                box(out, F.at(cu, cv), -w / 2, -d / 2, w / 2, d / 2, 0, h * 0.7, "marbled", top="pavec")
                continue
            range_house(out, F.at(cu, cv), w, d, h if h > 3.2 else 0, style, name, big)
        count[style] += 1
    pf.log("forbidden city: %d yellow-roofed and %d grey-roofed mapped buildings rebuilt" % (count["yellow"], count["grey"]))


# ---------------------------------------------------------------- paving, Jingshan
def paving(M_, mp):
    green = [a["p"] for a in mp.areas if a["k"] in ("forest", "grass", "wood") and not a["far"]]
    water = [w for w in mp.water]
    ways = [w["p"] for w in mp.waterways]

    def wet(x, y):
        return any(pf_city.inside(w, x, y) for w in water if min(q[0] for q in w) - 1 < x < max(q[0] for q in w) + 1)

    def near_way(x, y, r):
        for w in ways:
            for (x0, y0), (x1, y1) in zip(w, w[1:]):
                dx, dy = x1 - x0, y1 - y0
                t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy + 1e-9)))
                if math.hypot(x - x0 - t * dx, y - y0 - t * dy) < r:
                    return True
        return False

    def cell(x, y, s, depth):
        pts = [(x, y), (x + s, y), (x + s, y + s), (x, y + s)]
        cx, cy = x + s / 2, y + s / 2
        flags = [wet(*q) for q in pts + [(cx, cy)]]
        way = near_way(cx, cy, s * 0.75 + 1.2)
        if (any(flags) and not all(flags)) or way:
            if depth < 2:
                for i in (0, 1):
                    for j in (0, 1):
                        cell(x + i * s / 2, y + j * s / 2, s / 2, depth + 1)
                return
            if flags[4] or way:
                return
        elif flags[4]:
            return
        if not in_palace(cx, cy):
            return
        m = "grass" if any(pf_city.inside(g, cx, cy) for g in green) else rnd.choice(("pave", "pave", "paveb", "pavec"))
        M_.face([(a, b, 0.10) for a, b in pts], m)
    s = 7.5
    y = -445.0
    while y < 545:
        x = -385.0
        while x < 405:
            cell(x, y, s, 0)
            x += s
        y += s
    # the imperial way of pale stone down the axis
    for y0, y1 in ((-398.0, -368.0), (-340.0, -288.0), (-228.0, -124.0), (112.0, 122.0), (360.0, 372.0)):
        n = int((y1 - y0) / 4) or 1
        for i in range(n):
            a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n - 0.08
            M_.face([(ax(a) - 3.6, a, 0.14), (ax(a) + 3.6, a, 0.14), (ax(b) + 3.6, b, 0.14), (ax(b) - 3.6, b, 0.14)], "path")
            for s_ in (-1, 1):
                M_.face([(ax(a) + s_ * 8.4 - 0.4, a, 0.13), (ax(a) + s_ * 8.4 + 0.4, a, 0.13), (ax(b) + s_ * 8.4 + 0.4, b, 0.13), (ax(b) + s_ * 8.4 - 0.4, b, 0.13)], "path")


# the five summits: x, y, height (m), the spread of each
PEAKS = [(-18.0, 794.0, 45.7, 78.0), (-97.0, 778.0, 33.0, 62.0), (61.0, 783.0, 33.0, 62.0), (-166.0, 760.0, 22.0, 52.0), (133.0, 771.0, 22.0, 52.0)]


def hill_z(x, y):
    e = ((x - HILL_C[0]) / HILL_RX) ** 2 + ((y - HILL_C[1]) / HILL_RY) ** 2
    if e >= 1:
        return 0.0
    z = 0.0
    for px, py, h, r in PEAKS:
        d = math.hypot(x - px, (y - py) * 1.05)
        t = max(0.0, 1 - (max(0.0, d - 9.0) / r) ** 2.1) if d - 9.0 < r else 0.0
        z = max(z, h * t)
    base = 9.0 * (1 - e)
    return max(z, base) * min(1.0, (1 - e) * 5)


def jingshan(mp, M_, P_):
    """The hill north of the palace, its pines, and the five pavilions on its summits."""
    s = 7.0
    nx, ny = int(HILL_RX * 2 / s) + 2, int(HILL_RY * 2 / s) + 2
    x0, y0 = HILL_C[0] - HILL_RX - s, HILL_C[1] - HILL_RY - s
    z = [[hill_z(x0 + i * s, y0 + j * s) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            if max(z[j][i], z[j][i + 1], z[j + 1][i], z[j + 1][i + 1]) <= 0:
                continue
            M_.face([(x0 + i * s, y0 + j * s, z[j][i]), (x0 + (i + 1) * s, y0 + j * s, z[j][i + 1]),
                     (x0 + (i + 1) * s, y0 + (j + 1) * s, z[j + 1][i + 1]), (x0 + i * s, y0 + (j + 1) * s, z[j + 1][i])], "hill")
    trees = []
    y = y0
    row = 0
    while y < HILL_C[1] + HILL_RY:
        x = x0 + (row % 2) * 3.2
        while x < HILL_C[0] + HILL_RX:
            wx, wy = x + rnd.uniform(-2.0, 2.0), y + rnd.uniform(-2.0, 2.0)
            x += 6.4
            if not on_hill(wx, wy, 0.97) or any(math.hypot(wx - px, wy - py) < 14 for px, py, h, r in PEAKS):
                continue
            hz = hill_z(wx, wy)
            k = rnd.uniform(0.65, 0.95)
            kind = rnd.choice(("conifer", "cypress", "round", "cypress", "conifer"))
            if -150 < wx < 120 and 660 < wy < 778:          # the view from the top looks south over these: crowns kept low
                d = 774.0 - wy
                room = 57.5 - d * 0.29 - hz
                if room < 4.0 or abs(wx + 13.0 - d * 0.02) < 4.0 + d * 0.06:
                    continue
                k = min(1.05, room / 21.0) * rnd.uniform(0.85, 1.05)
                for _ in range(2):                           # a close canopy, as the photos from the top show
                    ex, ey = wx + rnd.uniform(-3.2, 3.2), wy + rnd.uniform(-2.8, 2.8)
                    trees.append((ex, ey, max(0.0, hill_z(ex, ey) - 0.5), k * rnd.uniform(0.75, 1.0), pf_city.KINDS.index(rnd.choice(("conifer", "cypress"))), rnd.uniform(0, 6.28)))
                kind = rnd.choice(("conifer", "cypress", "cypress"))
            trees.append((wx, wy, max(0.0, hz - 0.5), k, pf_city.KINDS.index(kind), rnd.uniform(0, 6.28)))
        y += 5.6
        row += 1
    y = 626.0                                        # the park's pines on the flat between the hill and the palace
    while y < 690.0:
        x = -190.0
        while x < 170.0:
            wx, wy = x + rnd.uniform(-2.0, 2.0), y + rnd.uniform(-2.0, 2.0)
            x += 7.0
            if abs(wx + 13.0) < 22.0 or on_hill(wx, wy, 0.97) or mp.in_building(wx, wy):
                continue
            trees.append((wx, wy, 0.0, rnd.uniform(0.55, 0.85), pf_city.KINDS.index(rnd.choice(("conifer", "cypress"))), rnd.uniform(0, 6.28)))
        y += 6.5
    mp.extra_trees = list(getattr(mp, "extra_trees", None) or []) + trees
    # pavilions
    px, py, h, _ = PEAKS[0]
    F = Frame(px, py, AXIS, h - 0.4)
    box(P_, F, -10, -10, 10, 10, -1.5, 1.3, "marble", top="pavec")
    rail(P_, [F.p(u, v, 1.3) for u, v in ((-9.8, -9.8), (9.8, -9.8), (9.8, 9.8), (-9.8, 9.8), (-9.8, -9.8))], spouts=False)
    F = F.at(0, 0, 1.3)
    for L, z0, ze, rise, vc in ((16.4, 0.0, 5.0, 4.6, 0.34), (12.4, 5.4, 8.4, 3.6, 0.36), (10.2, 8.8, 11.2, 5.0, 1.0)):
        bl = L - 4.4
        box(P_, F, -bl / 2 + 0.6, -bl / 2 + 0.6, bl / 2 - 0.6, bl / 2 - 0.6, z0, ze, "lattice")
        for i in range(5):
            u = -bl / 2 + bl * i / 4
            for a, b in ((u, -bl / 2), (u, bl / 2), (-bl / 2, u), (bl / 2, u)):
                cyl(P_, F.p(a, b), 0.22, 0.2, z0, ze, "red", 6, False)
        box(P_, F, -bl / 2, -bl / 2, bl / 2, bl / 2, ze - 0.9, ze, "teal", bottom=True)
        brackets(P_, F, bl, bl, ze - 0.2, 0.5, 0.9)
        roof(P_, F, L, L, ze + 0.5, rise, "hip", sp=0.55, lift=0.8, vcap=vc, beasts=3, orn=0.6, cols=("tile", "tile2", "jade"), nv=5)
    finial(P_, F, 16.0, 0.7)
    for i, (px, py, h, _) in enumerate(PEAKS[1:]):
        F = Frame(px, py, AXIS, h - 0.4)
        n = 8 if i < 2 else 24
        R = 6.6 if i < 2 else 5.6
        cols = ("jade", "green", "tile") if i < 2 else ("purple", "blue", "tile")
        c = F.p(0, 0, 0)
        cyl(P_, c, R, R, -1.5, 0.9, "marble", 16)
        for k in range(8):
            a = 2 * math.pi * k / 8 + math.pi / 8
            cyl(P_, (c[0] + R * 0.66 * math.cos(a), c[1] + R * 0.66 * math.sin(a), c[2]), 0.22, 0.2, 0.9, 5.2, "red", 6, False)
        cyl(P_, c, R * 0.42, R * 0.42, 0.9, 7.4, "red", 8, False)
        for r0, r1, z0, z1 in ((R * 1.15, R * 0.55, 5.2, 7.2), (R * 0.80, 0.05, 8.0, 11.4)):
            prof = [(r0 + (r1 - r0) * t, z0 + (z1 - z0) * t ** 1.4) for t in (j / 4 for j in range(5))]
            m = n * 6 if n == 8 else 48
            for (ra, za), (rb, zb) in zip(prof, prof[1:]):
                for k in range(m):
                    # corners of an eight-sided roof; the other pavilions are round
                    def pt(k, r, z):
                        a = 2 * math.pi * k / m
                        if n == 8:
                            step = math.pi / 4
                            r *= math.cos(step / 2) / math.cos((a % step) - step / 2)
                        return (c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] + z + (0.12 if k % 2 == 0 else 0.0))
                    P_.face([pt(k, ra, za), pt(k + 1, ra, za), pt(k + 1, rb, zb), pt(k, rb, zb)], cols[k % 2])
            cyl(P_, c, r0 * 0.9, r0 * 0.96, z0 - 0.45, z0, "teal", 16, False)
        finial(P_, F, 11.2, 0.4)


# ---------------------------------------------------------------- people
LENSES = [(17.0, -186.0), (16.0, -168.0)]          # the close and street views: nobody within 9 m of them
MAP = []


def crowds():
    def walk(pts, n, w, z=0.12):
        pf.walk([(ax(y) + u, y, z) for u, y in pts], n, w)
    # outside the Meridian Gate and through the first court
    walk([(-3, -600), (-2, -445)], 60, 16)
    walk([(-22, -470), (18, -455)], 40, 14)
    walk([(-12, -398), (-14, -374)], 25, 10)
    walk([(12, -374), (14, -398)], 25, 10)
    walk([(-60, -388), (60, -386)], 30, 8)
    walk([(-55, -320), (55, -322)], 35, 12)
    walk([(0, -340), (0, -292)], 30, 14)
    # the great court of the Hall of Supreme Harmony
    for u0, y0, u1, y1, n, w in ((-12, -150, -14, -126, 30, 8), (12, -126, 14, -150, 30, 8), (-14, -215, -26, -128, 22, 10), (14, -215, 26, -128, 22, 10),
                                 (-60, -140, -8, -128, 30, 9), (8, -128, 60, -142, 30, 9), (-75, -200, -30, -170, 14, 14), (30, -175, 75, -205, 14, 14),
                                 (-30, -140, 30, -138, 35, 10), (-70, -222, 70, -224, 18, 8)):
        walk([(u0, y0), (u1, y1)], n, w)
    # up on the terrace
    walk([(-34, -76), (34, -76)], 45, 8, TERR + 0.02)
    walk([(-52, -70), (-52, -20)], 12, 5, TERR + 0.02)
    walk([(52, -20), (52, -70)], 12, 5, TERR + 0.02)
    walk([(-26, 46), (26, 48)], 12, 5, TERR + 0.02)
    # inner court, the garden side, the plaza and the north bridge
    walk([(-20, 126), (20, 128)], 25, 12)
    walk([(-22, 210), (-24, 240)], 15, 8)
    walk([(22, 240), (24, 210)], 15, 8)
    walk([(-2, 390), (-2, 440)], 25, 6)
    walk([(-45, 488), (45, 490)], 25, 7)
    walk([(-35, 533), (30, 535)], 45, 9, 0.17)
    walk([(2, 538), (2, 606)], 55, 20, NB_Z + 0.05)
    walk([(-55, 609), (55, 611)], 35, 7)


_life = pf_life.build


def _dry_life(mp, rng, H=60.0):
    """The engine's life, then a check of every walker's whole way: none over water, none at the lens.
    (The engine only tests where a walker starts, and its movers check skips walks a project adds itself.)"""
    L = _life(mp, rng, H)
    if L is None:
        return L
    ponds = [(w, min(q[0] for q in w), max(q[0] for q in w), min(q[1] for q in w), max(q[1] for q in w)) for w in mp.water]
    spans = [(r["w"] / 2 + 2.5, r["p"]) for r in mp.roads if r.get("bridge")]

    def seg(x, y, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy + 1e-9)))
        return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)

    def wet(x, y):
        return mp.in_water(x, y) or any(x0 <= x <= x1 and y0 <= y <= y1 and pf_city.inside(w, x, y) for w, x0, x1, y0, y1 in ponds)

    def bridged(x, y):
        return any(seg(x, y, a, b) < hw for hw, p in spans for a, b in zip(p, p[1:]))
    seen, keep, drop = {}, [], {"water": 0, "lens": 0}
    for w in L.walkers:
        pi, off = w[2], w[5]
        key = (pi, round(off, 1))
        if key not in seen:
            path, Lp = L.paths[pi]
            deck = pi in L.path_z
            why = None
            n = max(2, int(Lp / 1.0))
            for i in range(n + 1):
                x, y, a = pf_city.walk(path, min(Lp - 0.01, Lp * i / n))
                x, y = x - math.sin(a) * off, y + math.cos(a) * off
                if wet(x, y) and not bridged(x, y) and not (deck and on_my_deck(x, y)):
                    why = "water"
                    break
                if y < 0 and any(math.hypot(x - u, y - v) < 9.0 for u, v in LENSES):
                    why = "lens"
                    break
            seen[key] = why
        if seen[key]:
            drop[seen[key]] += 1
            w[0].hide_render = w[0].hide_viewport = True
            for c in list(w[0].users_collection):
                c.objects.unlink(w[0])
        else:
            keep.append(w)
    L.walkers = keep
    left = 0
    for t in (0.0, 7.3, 19.1, 43.7, 91.0, 180.5):
        L.update(0, t)
        left += sum(1 for w in L.walkers if wet(w[0].location.x, w[0].location.y) and not bridged(w[0].location.x, w[0].location.y)
                    and not (w[2] in L.path_z and on_my_deck(w[0].location.x, w[0].location.y)))
    L.update(0, 0.0)
    pf.log("forbidden city: walkers removed (over water %d, at the lens %d); %d kept; positions in water over 6 moments: %d" % (
        drop["water"], drop["lens"], len(keep), left))
    return L


pf_life.build = _dry_life


def build(mp):
    M[:] = materials()
    halls, gates, walls, minor, ground, hill, pav, hk = (Mesh() for _ in range(8))
    terrace(halls)
    three_halls(halls)
    gate_hall(halls, -258.0, 48.0, 22.0, 3.4, 20.4, "xie", bay=5.4)        # Gate of Supreme Harmony, 23.8 m
    for s in (-1, 1):
        lion(halls, Frame(ax(-285) + s * 15, -285.0))
    inner_court(halls)
    meridian_gate(gates)
    north_gate(gates)
    city_walls(walls)
    moat_edges(ground, mp)
    river_bridges(gates)
    north_bridge(gates, ground)
    palace_buildings(mp, minor, hk)
    paving(ground, mp)
    jingshan(mp, hill, pav)
    objs = {"fc_halls": halls, "fc_gates": gates, "fc_walls": walls, "fc_ranges": minor, "pv_paving": ground,
            "js_hill": hill, "js_pavilions": pav, "hk_houses": hk}
    for n, m_ in objs.items():
        m_.obj(n, 12.0 if n in ("fc_ranges", "hk_houses", "pv_paving") else 24.0)
        pf.log("mesh %s: %d faces" % (n, len(m_.f)))
    crowds()
    for x, y in [(ax(y) + s * u, y) for s in (-1, 1) for u, y in ((40, -110), (20, -100), (45, -250), (45, -400), (30, 160), (38, 500))]:
        pf.glow(x, y, 3.0, 3.0, 1.2)
    top = lambda o: max(v.co.z for v in bpy.data.objects[o].data.vertices)
    return {"height": 64.8, "measures": measured()}


def measured():
    o = bpy.data.objects

    def zmax(name, x, y, r):
        return max(v.co.z for v in o[name].data.vertices if math.hypot(v.co.x - x, v.co.y - y) < r)
    sw, se, ne, nw = CORNERS
    return {"hall_height": zmax("fc_halls", ax(-45), -45, 40), "meridian_height": zmax("fc_gates", ax(-422), -422, 40),
            "north_gate_height": zmax("fc_gates", ax(511), 511, 30), "corner_tower": zmax("fc_walls", sw[0], sw[1], 7),
            "north_south": (math.dist(sw, nw) + math.dist(se, ne)) / 2 + 8.62, "east_west": (math.dist(sw, se) + math.dist(nw, ne)) / 2 + 8.62,
            "terrace": TERR, "hill": zmax("js_hill", PEAKS[0][0], PEAKS[0][1], 20)}
