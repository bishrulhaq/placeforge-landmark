"""Tikal, Guatemala: the Great Plaza with Temple I and Temple II, the North and Central Acropolis, the stelae,
the tops of Temples III, IV and V, and the rainforest round them. Places and plan sizes: OpenStreetMap
(map/osm.json). Heights: published figures, see RESEARCH.md. Flat ground: the open elevation tiles measure the
tree tops here, not the ground."""
import bmesh, json, math, os, random
from mathutils import Vector as V, Matrix, noise
import pf_core as pf

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP_OUT = []
rnd = random.Random(11)
OSM = json.load(open(os.path.join(HERE, "map", "osm.json")))

# ------------------------------------------------------------------ materials
# weathered limestone: black and green stains over grey and pale stone
TONES = [(0.020, 0.021, 0.017), (0.048, 0.049, 0.039), (0.092, 0.090, 0.071), (0.175, 0.163, 0.125), (0.310, 0.282, 0.212),
         (0.470, 0.430, 0.325), (0.062, 0.082, 0.028)]
BLACK, DARK, MID, GREY, LIGHT, PALE, MOSS = range(7)
EXTRA = {"door": (0.006, 0.006, 0.005), "wood": (0.075, 0.030, 0.018), "thatch": (0.36, 0.26, 0.11), "thatch2": (0.24, 0.17, 0.075),
         "pad": (0.36, 0.33, 0.24), "sand": (0.30, 0.29, 0.15), "path": (0.38, 0.31, 0.20), "grass": (0.088, 0.185, 0.027),
         "grass2": (0.104, 0.202, 0.032), "floor": (0.138, 0.208, 0.050)}
NAMES = ["tk_st_black", "tk_st_dark", "tk_st_mid", "tk_st_grey", "tk_st_light", "tk_st_pale", "tk_st_moss",
         "tk_door", "tk_wood", "tk_thatch", "tk_thatch_dk", "tk_pad", "gd_sand", "gd_path", "gd_lawn", "gd_lawn_pale", "gd_lawn_dry"]
IX = {k: 7 + i for i, k in enumerate(EXTRA)}
MATS = []


def materials():
    cols = TONES + list(EXTRA.values())
    MATS[:] = [pf.simple_mat(n, c, 0.95) for n, c in zip(NAMES, cols)]


def tone(p, bias=0.0, up=False):
    """Stain by place: broad patches, rain streaks that run down, single odd stones."""
    big = noise.noise(V((p.x * 0.11, p.y * 0.11, p.z * 0.13)))
    streak = noise.noise(V((p.x * 0.75, p.y * 0.75, p.z * 0.09)))
    fine = noise.noise(V((p.x * 1.9, p.y * 1.9, p.z * 2.3)))
    v = 1.75 + bias + 2.6 * big + 1.9 * streak + 0.45 * fine + rnd.uniform(-0.2, 0.2)
    if up:
        v += 0.4
        if noise.noise(V((p.x * 0.23, p.y * 0.23, 5.0))) > 0.18:
            return MOSS
    elif noise.noise(V((p.x * 0.17 + 9, p.y * 0.17, p.z * 0.3))) > 0.42 and fine > 0:
        return MOSS
    return max(0, min(5, int(round(v))))


# ------------------------------------------------------------------ stone work
class Obj:
    """One mesh being built, in a local frame: +x right, -y the front."""

    def __init__(self, cx=0.0, cy=0.0, front=270.0, z=0.0):
        self.bm = bmesh.new()
        a = math.radians(front + 90.0)            # front = maths angle of the front normal
        self.M = Matrix.Translation((cx, cy, z)) @ Matrix.Rotation(a, 4, "Z")

    def w(self, p):
        return self.M @ V(p)

    def face(self, pts, m):
        f = self.bm.faces.new([self.bm.verts.new(self.w(p)) for p in pts])
        f.material_index = m
        return f

    def wall(self, a, b, c, d, course=0.5, stone=1.0, rough=0.05, bias=0.0, up=False):
        """A face a-b (foot) c-d (head) laid as stones: shared corners pushed in and out, so edges are worn."""
        a, b, c, d = V(a), V(b), V(c), V(d)
        L = max((b - a).length, (c - d).length)
        H = max((d - a).length, (c - b).length)
        if L < 0.02 or H < 0.02:
            return
        nu, nv = max(1, int(round(L / stone))), max(1, int(round(H / course)))
        n = (b - a).cross(d - a)
        if n.length < 1e-6:
            n = (b - a).cross(c - a)
        n.normalize()
        grid = []
        for j in range(nv + 1):
            t = j / nv
            l, r = a.lerp(d, t), b.lerp(c, t)
            row = []
            for i in range(nu + 1):
                s = i / nu
                if 0 < i < nu:
                    s += rnd.uniform(-0.22, 0.22) / nu
                p = l.lerp(r, s)
                if 0 < i < nu and 0 < j < nv:
                    p += n * rnd.uniform(-rough, rough) * 0.18
                row.append(self.bm.verts.new(self.w(p)))
            grid.append(row)
        for j in range(nv):
            for i in range(nu):
                q = (grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])
                f = self.bm.faces.new(q)
                f.material_index = tone((q[0].co + q[2].co) / 2, bias, up)

    def prism(self, lo, hi, z0, z1, top=True, bottom=False, **kw):
        """Plan polygons (same count, counter-clockwise) at the foot and the head."""
        n = len(lo)
        for i in range(n):
            j = (i + 1) % n
            self.wall((*lo[i], z0), (*lo[j], z0), (*hi[j], z1), (*hi[i], z1), **kw)
        if top:
            self.cap(hi, z1, kw.get("bias", 0.0))
        if bottom:
            self.face([(*p, z0) for p in lo[::-1]], DARK)

    def cap(self, poly, z, bias=0.0):
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        f = self.face([(*p, z) for p in poly], tone(self.w((sum(xs) / len(xs), sum(ys) / len(ys), z)), bias, True))
        return f

    def box(self, x0, x1, y0, y1, z0, z1, m=None, bias=0.0, **kw):
        P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if m is None:
            self.prism(P, P, z0, z1, bias=bias, **kw)
            return
        for i in range(4):
            j = (i + 1) % 4
            self.face([(*P[i], z0), (*P[j], z0), (*P[j], z1), (*P[i], z1)], m)
        self.face([(*p, z1) for p in P], m)
        self.face([(*p, z0) for p in P[::-1]], m)

    def rubble(self, x0, x1, y0, y1, z, n, s=0.5, bias=0.0):
        """Broken blocks on a ragged top."""
        for _ in range(n):
            w, d, h = rnd.uniform(0.4, 1.3) * s * 2, rnd.uniform(0.4, 1.3) * s * 2, rnd.uniform(0.3, 1.2) * s * 2
            x, y = rnd.uniform(x0, max(x0, x1 - w)), rnd.uniform(y0, max(y0, y1 - d))
            P = [(x, y), (x + w, y), (x + w, y + d), (x, y + d)]
            Q = [(px + rnd.uniform(-0.15, 0.15) * w, py + rnd.uniform(-0.15, 0.15) * d) for px, py in P]
            self.prism(P, Q, z - 0.15, z + h, course=2.0, stone=2.0, bias=bias)

    def done(self, name):
        return pf.mesh_obj(name, self.bm, MATS)


def notched(hx, hy, n=1.2, y_off=0.0):
    """A rectangle with its four corners set in (counter-clockwise)."""
    P = [(hx - n, -hy), (hx - n, -hy + n), (hx, -hy + n), (hx, hy - n), (hx - n, hy - n), (hx - n, hy),
         (-hx + n, hy), (-hx + n, hy - n), (-hx, hy - n), (-hx, -hy + n), (-hx + n, -hy + n), (-hx + n, -hy)]
    return [(x, y + y_off) for x, y in P]


def rounded(hx, hy, r, k=3):
    out = []
    for q, (sx, sy) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        for i in range(k + 1):
            a = math.radians(-90 + 90 * q + 90 * i / k)
            out.append((sx * (hx - r) + r * math.cos(a), sy * (hy - r) + r * math.sin(a)))
    return out


def terrace(o, b0, t0, z0, z1, plan=notched, moulding=True, bias=0.0, rough=0.07, **kw):
    """One step of a pyramid: a sloped wall, a recessed groove and the apron slab above it. b0, t0: (hx, hy) foot and head."""
    h = z1 - z0
    at = lambda f: (b0[0] + (t0[0] - b0[0]) * f, b0[1] + (t0[1] - b0[1]) * f)
    if not moulding:
        o.prism(plan(*b0, **kw), plan(*t0, **kw), z0, z1, course=0.5, stone=1.05, rough=rough, bias=bias)
        return
    a, g = at(0.62), at(0.74)
    o.prism(plan(*b0, **kw), plan(*a, **kw), z0, z0 + h * 0.62, top=False, course=0.5, stone=1.05, rough=rough, bias=bias)
    gv = (a[0] - 0.35, a[1] - 0.35)
    o.prism(plan(*a, **kw), plan(*gv, **kw), z0 + h * 0.62, z0 + h * 0.62 + 0.02, top=False, course=1, stone=2.0, rough=0, bias=bias - 1.6)
    o.prism(plan(*gv, **kw), plan(*gv, **kw), z0 + h * 0.62 + 0.02, z0 + h * 0.73, top=False, course=1, stone=1.6, rough=0.02, bias=bias - 1.6)
    ap = (g[0] + 0.12, g[1] + 0.12)
    o.prism(plan(*gv, **kw), plan(*ap, **kw), z0 + h * 0.73, z0 + h * 0.735, top=False, course=1, stone=2.0, rough=0, bias=bias)
    o.prism(plan(*ap, **kw), plan(ap[0] - 0.02, ap[1] - 0.02, **kw), z1 - 0.18, z1 + 0.02, top=False, course=0.2, stone=1.3, rough=0.0, bias=bias + 1.3)
    o.prism(plan(*ap, **kw), plan(*t0, **kw), z0 + h * 0.735, z1, course=0.45, stone=1.05, rough=rough * 0.8, bias=bias + 0.35)


def flight(o, x0, x1, y0, z0, y1, z1, rise=0.38, bias=0.0, nx=1.4, nose=False):
    """Steps climbing from the front (y0, z0) to the back (y1, z1), solid down to z0 under each side."""
    n = max(2, int(round((z1 - z0) / rise)))
    dy, dz = (y1 - y0) / n, (z1 - z0) / n
    for i in range(n):
        ya, yb, za, zb = y0 + dy * i, y0 + dy * (i + 1), z0 + dz * i, z0 + dz * (i + 1)
        w = max(1, int(round((x1 - x0) / nx)))
        for k in range(w):
            u0, u1 = x0 + (x1 - x0) * k / w, x0 + (x1 - x0) * (k + 1) / w
            j = rnd.uniform(-0.03, 0.03)
            m = tone(o.w(((u0 + u1) / 2, ya, zb)), bias)
            o.face([(u0, ya + j, za), (u1, ya + j, za), (u1, ya + j, zb), (u0, ya + j, zb)], max(1, m - 1))
            o.face([(u0, ya + j, zb), (u1, ya + j, zb), (u1, yb + j, zb), (u0, yb + j, zb)], min(5, m + 2))
            if nose:      # the worn pale edge of each step
                o.face([(u0, ya + j - 0.04, zb - 0.09), (u1, ya + j - 0.04, zb - 0.09), (u1, ya + j - 0.04, zb + 0.01), (u0, ya + j - 0.04, zb + 0.01)], min(5, m + 2))
    for x, flip in ((x0, True), (x1, False)):
        side = [(x, y0, z0), (x, y1, z0), (x, y1, z1)]
        o.face(side[::-1] if flip else side, DARK)
        for i in range(n):      # the little saw teeth above the straight side
            tri = [(x, y0 + dy * i, z0 + dz * i), (x, y0 + dy * (i + 1), z0 + dz * (i + 1)), (x, y0 + dy * i, z0 + dz * (i + 1))]
            o.face(tri if flip else tri[::-1], MID)


def bank(o, x0, x1, y0, z0, y1, z1, thick, bias=0.0):
    """A rough sloped mass beside a stair: its face climbs with the stair, its sides drop to z0."""
    t = thick
    o.wall((x0, y0, z0 + t), (x1, y0, z0 + t), (x1, y1, z1 + t), (x0, y1, z1 + t), course=0.65, stone=0.75, rough=0.28, bias=bias)
    o.wall((x0, y0, z0 - 0.2), (x1, y0, z0 - 0.2), (x1, y0, z0 + t), (x0, y0, z0 + t), course=0.6, stone=0.8, rough=0.1, bias=bias)
    for x, flip in ((x0, True), (x1, False)):
        n = max(1, int((z1 - z0) / 3))
        for i in range(n):
            f0, f1 = i / n, (i + 1) / n
            a, b = y0 + (y1 - y0) * f0, y0 + (y1 - y0) * f1
            za, zb = z0 + (z1 - z0) * f0, z0 + (z1 - z0) * f1
            q = [(x, a, z0 - 0.2 if i == 0 else za - 3), (x, b, za - 3 if i else z0 - 0.2), (x, b, zb + t), (x, a, za + t)]
            if flip:
                o.wall(q[1], q[0], q[3], q[2], course=0.6, stone=0.9, rough=0.1, bias=bias + 0.4)
            else:
                o.wall(*q, course=0.6, stone=0.9, rough=0.1, bias=bias + 0.4)


def doorway(o, x, y, z, w=1.6, h=2.6, jamb=True):
    o.face([(x - w / 2, y - 0.04, z), (x + w / 2, y - 0.04, z), (x + w / 2, y - 0.04, z + h), (x - w / 2, y - 0.04, z + h)], IX["door"])
    if jamb:
        o.box(x - w / 2 - 0.35, x - w / 2, y - 0.3, y + 0.1, z, z + h, course=0.5, stone=0.5, rough=0.02, bias=1.0)
        o.box(x + w / 2, x + w / 2 + 0.35, y - 0.3, y + 0.1, z, z + h, course=0.5, stone=0.5, rough=0.02, bias=1.0)
        o.box(x - w / 2 - 0.4, x + w / 2 + 0.4, y - 0.38, y + 0.1, z + h, z + h + 0.34, m=IX["wood"])


def carved(o, x0, x1, y, z0, z1, n, s=0.5, bias=0.0, side=1):
    """Eroded relief: knobs and blocks standing out of a front."""
    for _ in range(n):
        w, h, d = rnd.uniform(0.25, 1.0) * s, rnd.uniform(0.25, 1.1) * s, rnd.uniform(0.15, 0.55) * s
        x, z = rnd.uniform(x0, x1 - w), rnd.uniform(z0, z1 - h)
        o.box(x, x + w, y - d, y + 0.12, z, z + h, course=2, stone=2, rough=0.03, bias=bias + rnd.uniform(-1.2, 1.0))


def comb_tier(o, hx0, hx1, y0, y1, z0, z1, bias=-0.2, slots=3):
    o.prism([(-hx0, y0), (hx0, y0), (hx0, y1), (-hx0, y1)], [(-hx1, y0 + 0.2), (hx1, y0 + 0.2), (hx1, y1 - 0.2), (-hx1, y1 - 0.2)],
            z0, z1, course=0.5, stone=0.7, rough=0.16, bias=bias)
    for s in (-1, 1):      # the slots through the hollow comb, seen from the sides
        for k in range(slots):
            y = y0 + (y1 - y0) * (k + 0.5) / slots
            x = s * (hx0 + 0.04)
            q = [(x, y - 0.28, z0 + 0.5), (x, y + 0.28, z0 + 0.5), (s * (hx1 + 0.06), y + 0.28, z1 - 0.9), (s * (hx1 + 0.06), y - 0.28, z1 - 0.9)]
            o.face(q if s > 0 else q[::-1], IX["door"])


# ------------------------------------------------------------------ Temple I and Temple II
T1 = (58.5, -8.7, 171.0)
T2 = (-57.7, 8.8, -9.0)


def temple_one():
    o = Obj(*T1)
    n, top = 9, 32.0
    h = top / n
    half = lambda f: (20.4 + (6.7 - 20.4) * f, 19.6 + (6.0 - 19.6) * f)
    for i in range(n):
        f0, f1 = i / n, (i + 0.9) / n
        terrace(o, half(f0), half(f1 - 0.35 / n), i * h, (i + 1) * h, n=1.5)
    # the two low bodies that make the foot wider at the back corners
    for s in (-1, 1):
        x0, x1 = sorted((s * 12.5, s * 21.6))
        o.box(x0, x1, -17.8, 19.0, 0.0, 3.3, course=0.45, stone=1.0, rough=0.06)
        x0, x1 = sorted((s * 12.5, s * 20.4))
        o.box(x0, x1, -16.6, 17.8, 3.3, 6.6, course=0.45, stone=1.0, rough=0.06)
    # stair: twelve broad steps at the foot, then the steep flight between two rough masses
    flight(o, -5.6, 5.6, -28.4, 0.0, -24.6, 3.4, rise=0.34, bias=0.3, nose=True)
    flight(o, -2.5, 2.5, -24.6, 3.4, -6.9, top, rise=0.5, bias=1.5, nx=1.25, nose=True)
    for s in (-1, 1):
        x0, x1 = sorted((s * 2.5, s * 5.4))
        bank(o, x0, x1, -24.9, 3.2, -7.6, top - 0.6, 0.75, bias=-1.0)
    # building platform and the shrine
    o.prism(notched(6.7, 6.4, 0.8), notched(6.5, 6.2, 0.8), top, top + 0.8, course=0.4, stone=0.9)
    flight(o, -2.2, 2.2, -7.6, top, -6.4, top + 0.8, rise=0.27)
    zf, y0 = top + 0.8, -3.5
    o.prism(notched(5.9, 4.6, 0.55, 1.1), notched(5.8, 4.5, 0.55, 1.1), zf, zf + 3.7, course=0.37, stone=0.8, rough=0.02, bias=2.3)
    doorway(o, 0.0, y0, zf, 1.75, 2.9)
    for x in (-0.44, 0.0, 0.44):
        o.box(x - 0.04, x + 0.04, y0 - 0.1, y0 - 0.06, zf, zf + 2.9, m=IX["wood"])
    o.box(-0.87, 0.87, y0 - 0.1, y0 - 0.06, zf + 1.5, zf + 1.58, m=IX["wood"])
    z = zf + 3.7
    o.prism(notched(6.2, 4.9, 0.55, 1.1), notched(6.2, 4.9, 0.55, 1.1), z, z + 0.45, course=0.45, stone=1.0, bias=0.8)
    o.prism(notched(5.85, 4.55, 0.55, 1.1), notched(5.45, 4.2, 0.55, 1.1), z + 0.45, z + 2.5, course=0.4, stone=0.65, rough=0.1, bias=-0.1)
    carved(o, -5.3, 5.3, y0 + 0.2, z + 0.5, z + 2.3, 40, 0.9)
    o.prism(notched(5.85, 4.5, 0.55, 1.1), notched(5.7, 4.4, 0.55, 1.1), z + 2.5, z + 3.0, course=0.5, stone=1.0, bias=0.5)
    z += 3.0      # 39.5
    # the roof comb: three stepped storeys on the back of the shrine, up to 47 m
    comb_tier(o, 5.25, 4.9, -1.7, 4.8, z, z + 3.1, slots=3)
    o.box(-5.45, 5.45, -1.9, 4.9, z + 3.1, z + 3.4, course=0.3, stone=0.8, rough=0.1)
    comb_tier(o, 4.5, 4.15, -1.3, 4.4, z + 3.4, z + 5.6, slots=2)
    o.box(-4.6, 4.6, -1.45, 4.5, z + 5.6, z + 5.85, course=0.25, stone=0.8, rough=0.1)
    comb_tier(o, 3.75, 3.4, -0.9, 3.9, z + 5.85, 47.0 - 0.75, slots=2)
    o.rubble(-3.4, 3.4, -0.7, 3.6, 47.0 - 0.75, 16, 0.31)
    for x in (-3.2, -1.1, 1.2, 2.6):
        o.box(x, x + 0.7, 0.2, 1.4, 46.0, 47.0, course=1, stone=1, rough=0.06)
    # the worn figure of the ruler on its front
    carved(o, -2.6, 2.6, -1.65, z + 0.2, z + 3.0, 45, 0.75, bias=0.3)
    carved(o, -1.3, 1.3, -1.25, z + 3.5, z + 5.5, 16, 0.8, bias=0.3)
    carved(o, -3.4, 3.4, -0.85, z + 5.9, 46.2, 10, 0.6)
    o.done("tk_temple_1")


def temple_two():
    o = Obj(*T2)
    levels = [(0.0, 6.25, (21.0, 20.0), (19.3, 18.3)), (6.25, 12.35, (17.4, 16.6), (15.8, 15.0)), (12.35, 17.9, (14.0, 13.3), (12.6, 11.9))]
    for z0, z1, b0, t0 in levels:
        terrace(o, b0, t0, z0, z1, n=2.0)
        o.box(-b0[0] - 0.2, b0[0] + 0.2, -b0[1] - 0.2, -b0[1] + 2.4, z0, z0 + 0.35, course=0.4, stone=1.2)
        for s in (-1, 1):      # the stepped piers on the front, either side of the stair
            x0, x1 = sorted((s * 8.0, s * 10.6))
            o.prism([(x0, -b0[1] - 1.1), (x1, -b0[1] - 1.1), (x1, -b0[1] + 1.6), (x0, -b0[1] + 1.6)],
                    [(x0, -t0[1] - 0.8), (x1, -t0[1] - 0.8), (x1, -t0[1] + 1.6), (x0, -t0[1] + 1.6)], z0, z1 - 0.5, course=0.45, stone=0.9)
    flight(o, -6.4, 6.4, -27.4, 0.0, -11.9, 17.9, rise=0.36, bias=0.2, nx=1.6, nose=True)
    # the two eroded masks beside the head of the stair
    for s in (-1, 1):
        x0, x1 = sorted((s * 5.8, s * 9.4))
        o.box(x0, x1, -11.4, -9.6, 17.9, 20.3, course=0.5, stone=0.7, rough=0.16)
        carved(o, x0, x1, -11.4, 18.0, 20.2, 18, 0.9, bias=0.3)
    # wooden rail round the top platform
    P = [(-12.2, -11.5), (12.2, -11.5), (12.2, 11.5), (-12.2, 11.5)]
    for i in range(4):
        a, b = V((*P[i], 0)), V((*P[(i + 1) % 4], 0))
        n = int((b - a).length / 1.6)
        for k in range(n):
            p = a.lerp(b, k / n)
            if abs(p.x) < 6.6 and p.y < 0:
                continue
            o.box(p.x - 0.07, p.x + 0.07, p.y - 0.07, p.y + 0.07, 17.9, 19.0, m=IX["wood"])
            q = a.lerp(b, (k + 1) / n)
            if not (abs(q.x) < 6.6 and q.y < 0):
                x0, x1 = sorted((p.x, q.x))
                y0, y1 = sorted((p.y, q.y))
                o.box(x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 18.9, 19.0, m=IX["wood"])
    # shrine
    zf = 17.9
    o.prism(notched(8.8, 7.0, 0.8, 1.4), notched(8.5, 6.8, 0.8, 1.4), zf, zf + 1.1, course=0.45, stone=0.9)
    flight(o, -2.6, 2.6, -7.0, zf, -5.6, zf + 1.1, rise=0.28)
    zf += 1.1
    o.prism(notched(7.7, 5.6, 0.6, 2.2), notched(7.6, 5.5, 0.6, 2.2), zf, zf + 4.6, course=0.42, stone=0.85, rough=0.025, bias=2.2)
    doorway(o, 0.0, -3.4, zf, 2.0, 3.3)
    z = zf + 4.6
    o.prism(notched(8.0, 5.9, 0.6, 2.2), notched(8.0, 5.9, 0.6, 2.2), z, z + 0.5, course=0.5, stone=1.0, bias=0.7)
    o.prism(notched(7.6, 5.5, 0.6, 2.2), notched(7.2, 5.1, 0.6, 2.2), z + 0.5, z + 2.7, course=0.45, stone=0.7, rough=0.1, bias=0.2)
    carved(o, -7.0, 7.0, -3.0, z + 0.6, z + 2.5, 42, 0.9)
    z += 2.7      # 26.3
    comb_tier(o, 5.9, 5.3, -0.8, 5.6, z, z + 5.0, bias=-0.3, slots=3)
    o.box(-5.5, 5.5, -0.9, 5.7, z + 5.0, z + 5.35, course=0.35, stone=0.8, rough=0.12)
    comb_tier(o, 5.1, 4.6, -0.4, 5.2, z + 5.35, 37.1, bias=-0.2, slots=2)
    carved(o, -4.6, 4.6, -0.7, z + 0.4, z + 4.8, 60, 1.0, bias=0.2)
    carved(o, -3.4, 3.4, -0.3, z + 5.5, 36.8, 22, 0.9)
    o.rubble(-4.6, -2.2, -0.2, 4.9, 37.1, 5, 0.36)
    o.rubble(2.2, 4.6, -0.2, 4.9, 37.1, 5, 0.36)
    o.box(2.6, 4.2, 0.0, 2.0, 37.0, 38.0, course=0.5, stone=0.6, rough=0.1)
    o.done("tk_temple_2")


# ------------------------------------------------------------------ Temples III, IV, V and Mundo Perdido, out in the forest
FOREST_TOPS = []      # (x, y, z, scale) trees that grow on the unrestored slopes


def green_slopes(o, levels, every=5.0, out=0.6):
    for z0, z1, b0, t0 in levels:
        for side in range(4):
            hx, hy = (b0[0] + t0[0]) / 2, (b0[1] + t0[1]) / 2
            L = 2 * (hx if side % 2 == 0 else hy)
            for k in range(int(L / every)):
                u = -L / 2 + (k + rnd.random()) * every
                p = [(u, -hy - out), (hx + out, u), (u, hy + out), (-hx - out, u)][side]
                q = o.w((p[0], p[1], 0))
                sc = rnd.uniform(0.3, 0.6)
                FOREST_TOPS.append((q.x, q.y, z0 + (z1 - z0) * 0.5 - 6.0 * sc, sc))


def steps_of(n, z0, z1, b, t):
    out = []
    for i in range(n):
        f0, f1 = i / n, (i + 1) / n
        out.append((z0 + (z1 - z0) * f0, z0 + (z1 - z0) * f1,
                    (b[0] + (t[0] - b[0]) * f0, b[1] + (t[1] - b[1]) * f0), (b[0] + (t[0] - b[0]) * (f1 - 0.4 / n), b[1] + (t[1] - b[1]) * (f1 - 0.4 / n))))
    return out


def temple_three():
    o = Obj(-260.5, -16.0, -9.0)      # faces east
    lv = steps_of(9, 0.0, 37.0, (16.4, 14.2), (8.0, 6.6))
    for z0, z1, b0, t0 in lv:
        o.prism(notched(*b0, 1.0), notched(*t0, 1.0), z0, z1, course=0.9, stone=1.8, rough=0.18, bias=-0.6)
    green_slopes(o, lv[:6], 5.5)
    flight(o, -4.0, 4.0, -23.0, 0.0, -7.0, 37.0, rise=0.7, bias=-0.6, nx=2.0)
    o.prism(notched(6.6, 4.8, 0.6, 0.6), notched(6.5, 4.7, 0.6, 0.6), 37.0, 41.6, course=0.46, stone=0.9, bias=1.5)
    doorway(o, 0.0, -4.2, 37.6, 1.7, 2.6)
    o.prism(notched(6.9, 5.1, 0.6, 0.6), notched(6.2, 4.5, 0.6, 0.6), 41.6, 43.8, course=0.45, stone=0.8, rough=0.1)
    comb_tier(o, 5.4, 4.8, -2.0, 3.8, 43.8, 49.6, slots=3)
    comb_tier(o, 4.6, 3.8, -1.6, 3.4, 49.6, 54.3, slots=2)
    o.rubble(-3.8, 3.8, -1.4, 3.2, 54.3, 12, 0.3)
    o.box(-1.6, 0.2, -0.6, 1.6, 54.1, 55.0, course=0.5, stone=0.6, rough=0.08)
    o.done("nb_temple_3")


def temple_four():
    o = Obj(-666.0, 174.5, -9.0)      # faces east
    # the broad supporting platform
    o.prism(rounded(70, 50, 8), rounded(68, 48, 8), 0.0, 2.7, course=0.9, stone=2.4, bias=0.4)
    o.prism(rounded(60, 42, 7), rounded(58.5, 40.5, 7), 2.7, 5.4, course=0.9, stone=2.4, bias=0.4)
    flight(o, -22, 22, -59, 0.0, -49, 5.4, rise=0.45, nx=4)
    lv = steps_of(7, 5.4, 48.2, (44.0, 32.5), (19.25, 9.9))
    for i, (z0, z1, b0, t0) in enumerate(lv):
        o.prism(notched(*b0, 2.4), notched(*t0, 2.4), z0, z1, course=1.2 if i < 4 else 0.7, stone=2.4 if i < 4 else 1.4, rough=0.2, bias=-0.5 if i < 5 else 1.4)
    green_slopes(o, lv[:5], 4.5, 0.2)
    flight(o, -8.15, 8.15, -46.0, 5.4, -9.9, 48.2, rise=0.75, bias=0.2, nx=2.6)
    # the shrine: three doors' depth, upright walls 12 m thick, then the comb to 70 m
    yc = 2.6
    o.prism(notched(16.0, 6.1, 0.9, yc), notched(15.9, 6.0, 0.9, yc), 48.2, 53.8, course=0.5, stone=1.1, rough=0.03, bias=2.0)
    doorway(o, 0.0, yc - 6.1, 49.2, 2.3, 3.4)
    o.prism(notched(16.4, 6.4, 0.9, yc), notched(15.2, 5.6, 0.9, yc), 53.8, 57.14, course=0.55, stone=0.9, rough=0.14, bias=0.9)
    carved(o, -14, 14, yc - 6.0, 54.0, 56.6, 70, 1.2, bias=0.8)
    comb_tier(o, 11.5, 10.8, yc - 2.6, yc + 5.4, 57.14, 62.2, bias=0.7, slots=3)
    comb_tier(o, 9.8, 9.0, yc - 2.1, yc + 5.0, 62.2, 66.4, bias=0.6, slots=2)
    comb_tier(o, 7.8, 7.0, yc - 1.6, yc + 4.6, 66.4, 69.3, bias=0.5, slots=2)
    carved(o, -8.5, 8.5, yc - 2.5, 58.0, 61.8, 60, 1.4, bias=0.8)
    o.rubble(-7.0, 7.0, yc - 1.2, yc + 4.0, 69.3, 20, 0.33)
    o.done("nb_temple_4")


def temple_five():
    o = Obj(-11.0, -266.0, 81.0)      # faces north
    o.prism(rounded(29, 22, 4), rounded(28, 21, 4), 0.0, 5.0, course=0.6, stone=1.6, bias=-0.2)
    for i in range(7):
        a, b = i / 7, (i + 0.75) / 7
        bh = lambda f: (25.5 + (9.5 - 25.5) * f, 18.0 + (7.4 - 18.0) * f)
        o.prism(rounded(*bh(a), 3.5 - i * 0.3), rounded(*bh(b), 3.5 - i * 0.3), 5.0 + 4.0 * i, 9.0 + 4.0 * i, course=0.65, stone=1.4, rough=0.12, bias=0.2)
    flight(o, -7.4, 7.4, -30.0, 0.0, -7.6, 33.0, rise=0.55, bias=0.6, nx=2.4)
    for s in (-1, 1):
        x0, x1 = sorted((s * 7.4, s * 10.0))
        bank(o, x0, x1, -30.0, 0.0, -7.6, 33.0, 0.6, bias=0.9)
    o.prism(notched(8.4, 6.2, 0.6, 0.4), notched(8.2, 6.0, 0.6, 0.4), 33.0, 40.6, course=0.55, stone=1.0, rough=0.05, bias=1.4)
    doorway(o, 0.0, -5.8, 33.6, 2.6, 3.8)
    o.prism(notched(8.8, 6.6, 0.6, 0.4), notched(8.0, 5.8, 0.6, 0.4), 40.6, 44.5, course=0.55, stone=0.9, rough=0.12, bias=0.5)
    comb_tier(o, 7.4, 6.8, -2.8, 4.8, 44.5, 50.5, bias=0.5, slots=3)
    comb_tier(o, 6.4, 5.6, -2.2, 4.4, 50.5, 56.3, bias=0.3, slots=2)
    o.rubble(-5.6, 5.6, -2.0, 4.2, 56.3, 14, 0.35)
    o.done("nb_temple_5")


def mundo_perdido():
    o = Obj(-388.0, -236.0, -94.0)
    for i in range(6):
        a, b = 33.0 - 3.6 * i, 31.0 - 3.6 * i
        o.prism(notched(a * 0.8, a, 2.0), notched(b * 0.8, b, 2.0), 5.0 * i, 5.0 * (i + 1), course=0.9, stone=2.0, rough=0.15, bias=-0.1)
    flight(o, -7, 7, -36.0, 0.0, -11.0, 30.0, rise=0.6, nx=2.4)
    o.done("nb_mundo_perdido")


# ------------------------------------------------------------------ the two acropoleis
def range_house(o, cx, cy, hx, hy, z, h=4.2, storeys=1, doors=None, ruin=0.6, bias=1.6):
    """A long stone house: walls, doorways toward the front, a projecting cornice, a broken top."""
    for s in range(storeys):
        k = s * 0.9
        x0, x1, y0, y1 = cx - hx + k, cx + hx - k, cy - hy + k, cy + hy - k
        o.box(x0, x1, y0, y1, z, z + h * 0.72, course=0.45, stone=0.9, rough=0.04, bias=bias)
        n = doors or max(1, int((x1 - x0) / 4.2))
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            doorway(o, x, y0, z + 0.02, min(1.5, (x1 - x0) / n * 0.55), h * 0.55, jamb=False)
            o.box(x - 0.95, x + 0.95, y0 - 0.25, y0 + 0.1, z + h * 0.55, z + h * 0.55 + 0.22, course=1, stone=2, bias=-0.5)
        o.box(x0 - 0.25, x1 + 0.25, y0 - 0.25, y1 + 0.25, z + h * 0.72, z + h * 0.82, course=0.4, stone=1.0, bias=0.4)
        o.box(x0 + 0.15, x1 - 0.15, y0 + 0.15, y1 - 0.15, z + h * 0.82, z + h, course=0.4, stone=0.8, rough=0.1, bias=bias - 1.2)
        z += h
    if ruin:
        o.rubble(cx - hx + 1.2, cx + hx - 1.2, cy - hy + 1.2, cy + hy - 1.2, z, int(hx * hy * 0.22 * ruin), 0.5)


def small_pyramid(o, cx, cy, hx, hy, z, h, bodies, shrine=4.5, stair=True):
    step = h / bodies
    for i in range(bodies):
        k = i * min(1.5, hx * 0.11)
        o.prism([(x + cx, y + cy) for x, y in notched(hx - k, hy - k, 0.8)], [(x + cx, y + cy) for x, y in notched(hx - k - 0.6, hy - k - 0.6, 0.8)],
                z + step * i, z + step * (i + 1), course=0.45, stone=0.95, rough=0.08)
    if stair:
        flight(o, cx - min(3.4, hx * 0.4), cx + min(3.4, hx * 0.4), cy - hy - h * 0.55, z, cy - hy + (bodies) * min(1.5, hx * 0.11), z + h, rise=0.36, bias=0.4)
    if shrine:
        k = bodies * min(1.5, hx * 0.11) + 0.6
        sx, sy = max(2.4, hx - k), max(1.8, hy - k - 0.4)
        o.box(cx - sx, cx + sx, cy - sy, cy + sy, z + h, z + h + shrine * 0.7, course=0.42, stone=0.85, rough=0.05, bias=1.9)
        doorway(o, cx, cy - sy, z + h, 1.6, shrine * 0.5, jamb=False)
        o.box(cx - sx - 0.25, cx + sx + 0.25, cy - sy - 0.25, cy + sy + 0.25, z + h + shrine * 0.7, z + h + shrine * 0.8, course=0.4, stone=1.0)
        o.box(cx - sx + 0.4, cx + sx - 0.4, cy - sy + 0.6, cy + sy - 0.3, z + h + shrine * 0.8, z + h + shrine, course=0.4, stone=0.7, rough=0.18, bias=0.3)
        o.rubble(cx - sx + 0.5, cx + sx - 0.5, cy - sy + 0.8, cy + sy - 0.5, z + h + shrine, int(sx * 2), 0.42)


def thatch(o, cx, cy, z, w, d, eave=3.0, ridge=4.5):
    """A palm thatch shelter: posts, a steep roof, a ragged fringe."""
    for i in range(max(2, int(w / 2.4) + 1)):
        x = cx - w / 2 + 0.25 + (w - 0.5) * i / max(1, int(w / 2.4))
        for y in (cy - d / 2 + 0.25, cy + d / 2 - 0.25):
            o.box(x - 0.08, x + 0.08, y - 0.08, y + 0.08, z, z + eave + (ridge - eave) * 0.6 / (d / 2 + 0.35), m=IX["wood"])
    ov = 0.35
    x0, x1, y0, y1 = cx - w / 2 - ov, cx + w / 2 + ov, cy - d / 2 - ov, cy + d / 2 + ov
    rx0, rx1 = cx - w / 2 + 0.5, cx + w / 2 - 0.5
    for x in (cx - w / 2 + 0.25, cx + w / 2 - 0.25):      # a rail from post to post at each end
        o.box(x - 0.04, x + 0.04, y0 + ov + 0.25, y1 - ov - 0.25, z + 1.0, z + 1.1, m=IX["wood"])
    n = int((x1 - x0) / 0.35)
    for i in range(n):
        a, b = i / n, (i + 1) / n
        m = IX["thatch"] if rnd.random() < 0.7 else IX["thatch2"]
        for ye, sgn in ((y0, 1), (y1, -1)):
            j = rnd.uniform(-0.28, 0.0)
            q = [(x0 + (x1 - x0) * a, ye, z + eave + j), (x0 + (x1 - x0) * b, ye, z + eave + j),
                 (rx0 + (rx1 - rx0) * b, cy, z + ridge), (rx0 + (rx1 - rx0) * a, cy, z + ridge)]
            o.face(q if sgn > 0 else q[::-1], m)
            low = [(q[0][0], ye, z + eave + j - 0.25), (q[1][0], ye, z + eave + j - 0.25), q[1], q[0]]
            o.face(low if sgn > 0 else low[::-1], IX["thatch2"])
    for x, xr, flip in ((x0, rx0, True), (x1, rx1, False)):
        t = [(x, y0, z + eave), (x, y1, z + eave), (xr, cy, z + ridge)]
        o.face(t[::-1] if flip else t, IX["thatch2"])


def stela(o, x, y, z, h, w, altar=True, pad=True, shade=None):
    """A plain upright slab with a rounded head, a low round altar before it, on its pale bed."""
    t = w * 0.34
    prof = [(-w / 2, 0.0), (w / 2, 0.0), (w * 0.52, h * 0.8), (w * 0.34, h * 0.95), (0.0, h), (-w * 0.34, h * 0.95), (-w * 0.52, h * 0.8)]
    base = rnd.choice((BLACK, DARK, DARK, MID, MID, GREY)) if shade is None else shade
    f = [(x + px, y - t / 2, z + pz) for px, pz in prof]
    b = [(x + px, y + t / 2, z + pz) for px, pz in prof]
    o.face(f, base)
    o.face(b[::-1], base)
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        o.face([f[j], f[i], b[i], b[j]], min(5, base + 1) if prof[i][1] > h * 0.5 else base)
    for _ in range(5):      # lichen patches
        pw, ph = rnd.uniform(0.12, 0.4) * w, rnd.uniform(0.08, 0.25) * h
        px, pz = rnd.uniform(-w * 0.42, w * 0.42 - pw), rnd.uniform(0.1, h * 0.8 - ph)
        o.face([(x + px, y - t / 2 - 0.006, z + pz), (x + px + pw, y - t / 2 - 0.006, z + pz + 0.05), (x + px + pw * 0.8, y - t / 2 - 0.006, z + pz + ph)],
               rnd.choice((GREY, LIGHT, MID, MOSS)))
    if pad:
        o.box(x - w * 1.1, x + w * 1.1, y - 2.5 if altar else y - 0.9, y + 0.8, z - 0.05, z + 0.07, m=IX["pad"])
    if altar:
        r, hh = rnd.uniform(0.62, 0.85), rnd.uniform(0.45, 0.65)
        ring = [(x + r * math.cos(2 * math.pi * i / 12), y - 1.6 + r * math.sin(2 * math.pi * i / 12)) for i in range(12)]
        o.prism(ring, [((px - x) * 0.96 + x, (py - y + 1.6) * 0.96 + y - 1.6) for px, py in ring], z, z + hh, course=0.3, stone=0.4, rough=0.02, bias=0.2)


def north_acropolis():
    o = Obj(12.0, 74.0, 261.0)      # front faces south, turned like the plaza
    # the broad basal platform in two steps, its stair from the plaza
    o.prism(notched(44, 46, 2.5), notched(43.2, 45.2, 2.5), 0.0, 2.6, course=0.45, stone=1.0)
    o.prism(notched(41.5, 43, 2.5), notched(40.6, 42, 2.5), 2.6, 5.2, course=0.45, stone=1.0)
    flight(o, -13, 13, -49.5, 0.0, -43.0, 5.2, rise=0.3, bias=0.8, nx=2.0)
    z = 5.2
    # the front row of temples, then the taller rows behind (pale broken shrines)
    for cx, cy, hx, hy, h, n, sh in ((-27, -31, 11, 9, 4.5, 2, 4.0), (1, -30, 9, 8, 6.0, 3, 4.5), (27, -31, 11, 9, 4.0, 2, 3.6),
                                     (-29, -6, 9, 10, 9.0, 3, 5.0), (29, -7, 9, 10, 8.0, 3, 4.5), (0, -2, 8, 7, 7.0, 3, 3.5)):
        small_pyramid(o, cx, cy, hx, hy, z, h, n, sh)
    o.box(-36, 36, 13, 38, z, z + 4.0, course=0.45, stone=1.0, rough=0.07)
    flight(o, -8, 8, 8, z, 13.2, z + 4.0, rise=0.33, bias=0.6)
    for cx, cy, hx, hy, h, n, sh in ((-22, 25, 10, 9, 10.0, 4, 6.0), (2, 28, 11, 9.5, 13.0, 5, 7.0), (25, 24, 9.5, 9, 9.0, 4, 5.5)):
        small_pyramid(o, cx, cy, hx, hy, z + 4.0, h, n, sh)
    range_house(o, -36, -18, 4.5, 2.6, z, 3.6)
    range_house(o, 36, 6, 4.5, 3.0, z, 3.8)
    range_house(o, -15, -17, 4.0, 2.4, z, 3.2, ruin=0.3)
    range_house(o, 15, -17, 4.0, 2.4, z, 3.2, ruin=0.3)
    # thatch over the great stucco masks on the front (pale faces under them)
    for x, y, zz in ((-22.0, -45.4, 0.0), (20.0, -43.0, 2.6), (28.0, -46.6, 0.0)):
        for s in (-1, 1):
            o.box(x + s * 1.7 - 1.0, x + s * 1.7 + 1.0, y - 0.5, y + 0.3, zz + 0.5, zz + 2.0, course=0.4, stone=0.5, rough=0.1, bias=2.2)
        carved(o, x - 2.7, x + 2.7, y - 0.45, zz + 0.5, zz + 2.1, 24, 0.8, bias=2.0)
        thatch(o, x, y - 0.6, zz, 7.6, 2.8, 2.7, 4.0)
    o.done("tk_north_acropolis")
    g = Obj(12.0, 74.0, 261.0)
    for _ in range(170):
        x, y = rnd.uniform(-38, 38), rnd.uniform(-39, 11)
        disc(g, x, y, rnd.uniform(0.7, 2.4), 5.22 + rnd.uniform(0, 0.012), rnd.choice((IX["grass"], IX["grass"], IX["grass2"], IX["pad"])), 9, 0.4)
    g.done("gd_north_court")


def central_acropolis():
    o = Obj(70.0, -109.0, 81.0)      # front faces north; local +x runs west
    # a long terrace, then the palace ranges round their courts
    o.prism(notched(94, 46, 3), notched(93.2, 45.2, 3), 0.0, 3.4, course=0.5, stone=1.2)
    flight(o, -10, 4, -50.5, 0.0, -45.3, 3.4, rise=0.3, bias=0.6, nx=2.0)
    o.prism(notched(74, 30, 3, 10), notched(73, 29, 3, 10), 3.4, 6.4, course=0.5, stone=1.2)
    flight(o, 24, 36, -25.5, 3.4, -19.2, 6.4, rise=0.3, bias=0.6, nx=2.0)
    # front ranges (what the plaza sees)
    for cx, w, st, h in ((-76, 13, 1, 4.6), (-46, 15, 2, 3.8), (-14, 12, 1, 4.4), (17, 16, 2, 4.0), (52, 13, 1, 4.6), (78, 11, 2, 3.6)):
        range_house(o, cx, -37, w, 4.6, 3.4, h, st)
    # back ranges, higher
    for cx, cy, w, d, st, h in ((-56, -5, 14, 5, 2, 4.2), (-22, 4, 12, 5, 1, 5.0), (14, -2, 17, 5.5, 3, 3.7), (50, 8, 13, 5, 2, 4.0),
                                (-40, 27, 20, 5, 1, 4.6), (20, 29, 24, 5, 2, 3.8)):
        range_house(o, cx, cy, w, d, 6.4, h, st)
    for x in (-66, -3, 66):
        range_house(o, x, 8, 3.5, 13, 6.4, 3.8, 1, doors=1)
    o.done("tk_central_acropolis")
    g = Obj(70.0, -109.0, 81.0)
    lay = lambda x0, x1, y0, y1, z, m: g.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], m)
    lay(-90, -75, -42, 42, 3.43, IX["grass2"])
    lay(75.5, 90, -42, 42, 3.43, IX["grass"])
    lay(-73, 73, 40.5, 44, 3.43, IX["grass"])
    for x0, x1, y0, y1 in ((-72, -40, -30, -14), (-34, 8, -30, -12), (14, 68, -30, -10), (-60, -8, 13, 20), (36, 64, 16, 38), (-70, -62, 22, 36)):
        lay(x0, x1, y0, y1, 6.43, IX["grass"])
        for _ in range(14):
            disc(g, rnd.uniform(x0 + 2, x1 - 2), rnd.uniform(y0 + 2, y1 - 2), rnd.uniform(0.8, 2.0), 6.45 + rnd.uniform(0, 0.01), rnd.choice((IX["grass2"], IX["sand"])), 9, 0.4)
    g.done("gd_courts")


def ball_court():
    o = Obj(0, 0, 261.0)
    for cx in (43.0, 54.5):
        p = Obj(cx, -38.5, 261.0)
        p.prism([(-3.5, -7), (3.5, -7), (3.5, 7), (-3.5, 7)], [(-1.8, -6.2), (1.8, -6.2), (1.8, 6.2), (-1.8, 6.2)], 0.0, 2.6, course=0.4, stone=0.9)
        p.done("tk_ball_court_%d" % int(cx))


def monuments():
    o = Obj()
    row = lambda x: 21.5 - 0.156 * x      # the line of the plaza's north side
    for i, x in enumerate((-30, -25.5, -21.5, -16.5, -12, -7.5, 8, 12.5, 17, 22, 26.5)):
        stela(o, x, row(x) + rnd.uniform(-0.3, 0.3), 0.0, rnd.uniform(1.6, 2.8), rnd.uniform(0.85, 1.25), altar=i % 4 != 2)
    for x in (-26, -18.5, -9, 5, 14.5, 24):
        stela(o, x, row(x) - 6.5 + rnd.uniform(-0.5, 0.5), 0.0, rnd.uniform(0.7, 1.7), rnd.uniform(0.6, 0.95), altar=x in (-9, 14.5))
    # on the first step of the North Acropolis
    for x in (-24, -19, -11, 16, 21, 33, 38):
        stela(o, x, 30.6 - 0.156 * x, 0.0, rnd.uniform(1.8, 3.2), rnd.uniform(0.9, 1.3), altar=False, pad=False)
    # a pair before each temple stair
    for x, y, h in ((26.5, -6.8, 2.6), (26.0, 1.6, 2.3), (-27.0, 3.9, 3.34)):
        stela(o, x, y, 0.0, h, 1.25, altar=True, shade=GREY)
    o.done("tk_stelae")
    s = Obj()
    for x, w in ((-23.5, 6.5), (-9.5, 4.2), (10.0, 4.2), (24.5, 6.5)):
        thatch(s, x, row(x) + 0.1, 0.0, w, 2.6, 3.1, 4.7)
    s.done("tk_shelters")


def other_ruins():
    """Mapped mounds and platforms elsewhere: low stone stumps in the forest."""
    o = Obj()
    done_n = 0
    for b in OSM["buildings"]:
        P = b["p"]
        cx, cy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)
        name = b.get("name") or ""
        if name.startswith(("Templo", "Píramide", "Museo", "Museum", "El Meson", "Ticket", "Ball")):
            continue
        if (-52 < cx < 180 and -160 < cy < 130) or math.hypot(cx, cy) > 850 or cx > 520:
            continue
        xs, ys = [p[0] for p in P], [p[1] for p in P]
        hx, hy = (max(xs) - min(xs)) * 0.45, (max(ys) - min(ys)) * 0.45
        if min(hx, hy) < 1.5:
            continue
        a = Obj(cx, cy, 261.0)
        h = min(7.0, max(2.0, min(hx, hy) * 0.4))
        a.prism(notched(hx, hy, min(1.0, hx * 0.2)), notched(hx * 0.86, hy * 0.86, min(1.0, hx * 0.2)), 0.0, h * 0.6, course=0.6, stone=1.6)
        a.prism(notched(hx * 0.72, hy * 0.72, min(1.0, hx * 0.15)), notched(hx * 0.62, hy * 0.62, min(1.0, hx * 0.15)), h * 0.6, h, course=0.6, stone=1.6)
        a.done("nb_ruin_%02d" % done_n)
        done_n += 1
    o.bm.free()
    pf.log("tikal: %d other mapped mounds" % done_n)


# ------------------------------------------------------------------ ground, paths, forest
def inside(P, x, y):
    c = False
    for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            c = not c
    return c


PLAZA = [(-44, 34), (44, 22), (44, -44), (-2, -50), (-44, -42)]
LAWNS = [PLAZA]


def paths_of():
    """The mapped footpaths, without the steps that climb the structures."""
    for r in OSM["roads"]:
        if r["k"] in ("path", "footway", "service", "track"):
            yield [tuple(p) for p in r["p"]], (3.6 if r["k"] == "service" else 2.4)


def disc(o, cx, cy, r, z, m, n=20, jag=0.2):
    o.face([(cx + r * math.cos(2 * math.pi * i / n) * rnd.uniform(1 - jag, 1 + jag), cy + r * math.sin(2 * math.pi * i / n) * rnd.uniform(1 - jag, 1 + jag), z)
            for i in range(n)], m)


def ground():
    o = Obj(0.0, 0.0, 270.0)
    for a in OSM["areas"]:
        if a["k"] in ("park", "grass"):
            LAWNS.append([tuple(p) for p in a["p"]])
    for i, P in enumerate(LAWNS):
        o.face([(x, y, 0.03 + 0.004 * i) for x, y in P], IX["grass"])
    # the plaza lawn in 2 m squares: fresh, pale and trodden grass, and the pale earth in front of Temple I
    for i in range(-22, 22):
        for j in range(-23, 17):
            x, y = i * 2.0, j * 2.0
            if not inside(PLAZA, x + 1, y + 1):
                continue
            v = noise.noise(V((x * 0.085, y * 0.085, 3.0))) + 0.6 * noise.noise(V((x * 0.31, y * 0.31, 8.0))) + rnd.uniform(-0.12, 0.12)
            wear = max(0.0, 1.0 - math.hypot((x - 17) / 17.0, (y + 12) / 11.0)) + 0.35 * noise.noise(V((x * 0.2, y * 0.2, 1.0)))
            m = IX["sand"] if wear > 0.52 else IX["floor"] if wear > 0.22 or v > 0.5 else IX["grass2"] if v > 0.05 else IX["grass"]
            def warp(px, py):      # shared corners pushed about, so the patches have no straight edges
                return (px + 1.5 * noise.noise(V((px * 0.37, py * 0.37, 11.0))), py + 1.5 * noise.noise(V((px * 0.37, py * 0.37, 23.0))), 0.08)
            a, b, c, d = warp(x, y), warp(x + 2, y), warp(x + 2, y + 2), warp(x, y + 2)
            o.face([a, b, c], m)
            o.face([a, c, d], m)
    disc(o, 6.0, -8.0, 2.6, 0.10, IX["sand"], 28, 0.02)
    disc(o, 6.0, -8.0, 1.8, 0.11, IX["path"], 24, 0.02)
    disc(o, 6.0, -8.0, 1.0, 0.12, IX["sand"], 24, 0.05)
    # low kerb of the first terrace along the north side of the plaza
    for x0 in range(-36, 36, 4):
        if -10 < x0 < 6:
            continue
        y = 13.0 - 0.156 * x0
        o.box(x0, x0 + 3.9, y, y + 0.6, 0.0, 0.32 + rnd.uniform(-0.05, 0.05), course=0.35, stone=1.0, bias=1.2)
    for k, (P, w) in enumerate(paths_of()):
        z = 0.14 + (k % 7) * 0.004
        for (ax, ay), (bx, by) in zip(P, P[1:]):
            L = math.hypot(bx - ax, by - ay)
            if L < 0.3:
                continue
            nx, ny = -(by - ay) / L * w / 2, (bx - ax) / L * w / 2
            ux, uy = (bx - ax) / L * w * 0.4, (by - ay) / L * w * 0.4
            mx, my = (ax + bx) / 2, (ay + by) / 2
            if (-40 < mx < 36 and -40 < my < 28) or math.hypot(mx, my) > 900:      # the plaza itself is open lawn
                continue
            o.face([(ax - ux - nx, ay - uy - ny, z), (bx + ux - nx, by + uy - ny, z), (bx + ux + nx, by + uy + ny, z), (ax - ux + nx, ay - uy + ny, z)], IX["path"])
            z += 0.0006
    o.done("gd_ground")


def busy_grid():
    """Cells (3 m) that no tree may stand in: structures, lawns, paths."""
    busy = set()

    def mark(x, y, m):
        k = int(m // 3) + 1
        i, j = int(x // 3), int(y // 3)
        for a in range(-k, k + 1):
            for b in range(-k, k + 1):
                if ((a * 3) ** 2 + (b * 3) ** 2) <= (m + 1.5) ** 2:
                    busy.add((i + a, j + b))

    def fill(P, m=0.0):
        xs, ys = [p[0] for p in P], [p[1] for p in P]
        x = min(xs)
        while x <= max(xs):
            y = min(ys)
            while y <= max(ys):
                if inside(P, x, y):
                    mark(x, y, m)
                y += 3
            x += 3
    for P in LAWNS:
        fill(P, 1.0)
    for b in OSM["buildings"]:
        fill([tuple(p) for p in b["p"]], 6.0)
    for cx, cy, hx, hy in ((12, 74, 46, 50), (70, -109, 96, 50), (-666, 174, 60, 64), (-11, -266, 28, 32), (-260, -16, 19, 24), (-388, -236, 36, 30),
                           (-57, 9, 30, 25), (58, -9, 30, 25), (46, -38, 11, 10)):
        fill([(cx - hx, cy - hy), (cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy)], 3.0)
    for P, w in paths_of():
        for (ax, ay), (bx, by) in zip(P, P[1:]):
            n = int(math.hypot(bx - ax, by - ay) / 2.5) + 1
            for i in range(n + 1):
                mark(ax + (bx - ax) * i / n, ay + (by - ay) * i / n, w / 2 + 1.0)
    return busy


def bare_trees(busy):
    """Leafless emergents with pale limbs and dark clumps of epiphytes."""
    br = random.Random(9)
    o = Obj()
    def limb(a, b, r0, r1, m):
        a, b = V(a), V(b)
        d = (b - a).normalized()
        u = d.cross(V((0, 0, 1)) if abs(d.z) < 0.95 else V((1, 0, 0))).normalized()
        w = d.cross(u)
        ring = lambda p, r: [p + u * r, p + w * r, p - u * r, p - w * r]
        A, B = ring(a, r0), ring(b, r1)
        for i in range(4):
            j = (i + 1) % 4
            o.face([A[i], A[j], B[j], B[i]], m)
    n = 0
    spots = [(-88, -50), (-104, 34), (98, 52), (112, -6)]
    while n < 220:
        if spots:
            x, y = spots.pop()
        else:
            a, d = br.uniform(0, 6.283), 60 + 640 * br.random()
            x, y = d * math.cos(a), d * math.sin(a)
            if (int(x // 3), int(y // 3)) in busy:
                continue
        n += 1
        h = br.uniform(23, 33)
        m = br.choice((GREY, GREY, LIGHT, MID))
        limb((x, y, 0), (x, y, h * 0.62), 0.55, 0.32, m)
        for k in range(6):
            a = k * 1.05 + br.random()
            z = h * br.uniform(0.5, 0.61)
            mid = (x + math.cos(a) * br.uniform(2, 4), y + math.sin(a) * br.uniform(2, 4), z + br.uniform(2, 5))
            end = (mid[0] + math.cos(a + br.uniform(-0.8, 0.8)) * br.uniform(2, 4), mid[1] + math.sin(a + br.uniform(-0.8, 0.8)) * br.uniform(2, 4), mid[2] + br.uniform(1, 4))
            limb((x, y, z), mid, 0.24, 0.16, m)
            limb(mid, end, 0.16, 0.05, m)
            for p in (mid, end):
                if br.random() < 0.6:
                    c, r = V(p), br.uniform(0.3, 0.75)
                    t = [c + V((r, 0, 0)), c + V((0, r, 0)), c + V((-r, 0, 0)), c + V((0, -r, 0))]
                    mm = br.choice((MOSS, MOSS, DARK, IX["wood"]))
                    for i in range(4):
                        o.face([t[i], t[(i + 1) % 4], c + V((0, 0, r * 0.9))], mm)
                        o.face([t[(i + 1) % 4], t[i], c - V((0, 0, r * 0.5))], mm)
    o.done("nb_bare_trees")


def forest():
    busy = busy_grid()
    tr = random.Random(5)
    R, out = 850.0, []

    def kind():
        return tr.choices((0, 1, 2, 3, 6), (38, 26, 15, 6, 15))[0]
    for step, r0, r1, k0, k1 in ((8.6, 0.0, 430.0, 0.85, 1.9), (10.5, 430.0, 850.0, 1.25, 2.15), (17.0, 850.0, 1500.0, 2.0, 2.7)):
        n = int(2 * r1 / step)
        for j in range(n):
            for i in range(n):
                x, y = -r1 + (i + tr.uniform(0.05, 0.95)) * step, -r1 + (j + tr.uniform(0.05, 0.95)) * step
                d = math.hypot(x, y)
                if not r0 <= d < r1 or (int(x // 3), int(y // 3)) in busy:
                    continue
                s = tr.uniform(k0, k1)
                if tr.random() < 0.05 and d > 130:      # the great trees that stand above the rest
                    s *= 1.38
                # keep crowns off the stones: a wide crown needs more room
                if d < 320 and any((int((x + a) // 3), int((y + b) // 3)) in busy for a, b in ((4, 0), (-4, 0), (0, 4), (0, -4))):
                    s *= 0.62
                out.append((x, y, 0.0, s, kind(), tr.uniform(0, 6.283)))
    # the tall trees of the south and west sides of the plaza, as the photos show them
    for x, y, s, k in ((-33, -44, 1.5, 2), (-24, -50, 1.7, 2), (-40, -53, 1.6, 0), (-12, -55, 1.35, 1), (2, -57, 1.5, 0), (-52, -38, 1.5, 0), (-56, -27, 1.4, 1)):
        out.append((x, y, 0.0, s, k, tr.uniform(0, 6.283)))
    bare_trees(busy)
    for x, y, z, s in FOREST_TOPS:
        out.append((x, y, z, s, tr.choice((0, 1)), tr.uniform(0, 6.283)))
    pf.log("tikal forest: %d trees" % len(out))
    return out


# ------------------------------------------------------------------ people
def people():
    # on the lawn and the paths only: never on a stair or a terrace
    for x, y, f in ((9.0, -14.0, 95), (10.4, -14.6, 85), (11.2, -12.6, 100), (21.0, -3.5, 90), (22.3, -4.6, 70), (-14.0, -21.0, 80),
                    (-12.6, -20.2, 110), (-20.0, 12.0, 350), (-18.6, 11.5, 10), (15.0, 9.0, 20), (4.0, -26.0, 60), (5.3, -26.7, 75),
                    (17.0, -30.0, 40), (-30.0, -8.0, 95), (-29.0, -9.6, 100), (31.0, -14.0, 100), (-6.0, 5.0, 130), (27.0, 11.0, 300),
                    (-36.0, -24.0, 70), (-2.0, 18.0, 5)):
        pf.stand(x, y, 0.1, f)
    pf.walk([(-38, -30, 0.1), (-10, -30, 0.1), (16, -24, 0.1), (28, -14, 0.1)], people=10, width=2.4)
    pf.walk([(-36, 9, 0.1), (-8, 5, 0.1), (18, 2, 0.1), (30, -2, 0.1)], people=9, width=2.2)
    pf.walk([(-40, -38, 0.1), (-30, -20, 0.1), (-34, 10, 0.1)], people=6, width=1.8)


def build(mp):
    materials()
    ground()
    temple_one()
    temple_two()
    temple_three()
    temple_four()
    temple_five()
    mundo_perdido()
    north_acropolis()
    central_acropolis()
    ball_court()
    monuments()
    other_ruins()
    mp.extra_trees = forest()
    people()
    return {"height": 47.0, "measures": {"temple_1": 47.0}}
