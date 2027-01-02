"""Flat-face drawing kit for the Hawa Mahal and the bazaar round it: a facade is an origin, a direction along the wall
and a direction out of it; everything is drawn in (along, up, out) metres."""
import bmesh, math, random
from mathutils import Vector as V
import pf_core as pf


class Mesh:
    def __init__(self):
        self.bm = bmesh.new()

    def poly(self, pts, m, out=None, smooth=False):
        pts = [V(p) for p in pts]
        if out is not None:
            n = V((0, 0, 0))
            for i, a in enumerate(pts):
                b = pts[(i + 1) % len(pts)]
                n += V(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
            if n.dot(V(out)) < 0:
                pts.reverse()
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.material_index, f.smooth = m, smooth

    def box(self, x0, y0, x1, y1, z0, z1, m, bottom=False):
        a = [V((x0, y0, 0)), V((x1, y0, 0)), V((x1, y1, 0)), V((x0, y1, 0))]
        self.prism(a, z0, z1, m, bottom=bottom)

    def prism(self, ring, z0, z1, m, cap=True, bottom=False):
        n = len(ring)
        c = sum((V((p[0], p[1], 0)) for p in ring), V((0, 0, 0))) / n
        lo, hi = [V((p[0], p[1], z0)) for p in ring], [V((p[0], p[1], z1)) for p in ring]
        for i in range(n):
            j = (i + 1) % n
            self.poly([lo[i], lo[j], hi[j], hi[i]], m, (lo[i] + lo[j]) / 2 - V((c.x, c.y, z0)))
        if cap:
            self.poly(hi, m, (0, 0, 1))
        if bottom:
            self.poly(lo, m, (0, 0, -1))

    def rings(self, rings, m, centre, smooth=False, closed=True):
        """Rings of points bottom to top, faces looking away from the axis through centre."""
        for A, B in zip(rings, rings[1:]):
            n = len(A)
            for i in range(n if closed else n - 1):
                j = (i + 1) % n
                mid = (A[i] + A[j] + B[i] + B[j]) / 4
                out = V((mid.x - centre[0], mid.y - centre[1], 0.12))
                q = [A[i], A[j], B[j], B[i]]
                if (B[i] - B[j]).length < 1e-4:
                    q = q[:3]
                self.poly(q, m, out, smooth)

    def lathe(self, cx, cy, prof, m, n=10, smooth=True, sx=1.0, sy=1.0, ax=(1, 0)):
        t, s = V((ax[0], ax[1], 0)), V((-ax[1], ax[0], 0))
        R = [[V((cx, cy, z)) + t * (r * sx * math.cos(2 * math.pi * i / n)) + s * (r * sy * math.sin(2 * math.pi * i / n)) for i in range(n)] for r, z in prof]
        self.rings(R, m, (cx, cy), smooth)

    def finial(self, x, y, z, h, m, n=6):
        self.lathe(x, y, [(0.17 * h, z), (0.07 * h, z + 0.12 * h), (0.2 * h, z + 0.3 * h), (0.06 * h, z + 0.46 * h), (0.13 * h, z + 0.6 * h), (0.035 * h, z + 0.72 * h), (0.001, z + h)], m, n)

    def dome(self, cx, cy, z, r, h, m, n=12, ax=(1, 0), sy=1.0, ribs=None):
        prof = [(1.0, 0.0), (1.06, 0.16), (1.0, 0.38), (0.82, 0.60), (0.55, 0.78), (0.26, 0.90), (0.07, 1.0)]
        self.lathe(cx, cy, [(r * a, z + h * b) for a, b in prof], m, n, True, 1.0, sy, ax)
        if ribs is not None:                                   # the row of white lotus petals at the foot
            t, s = V((ax[0], ax[1], 0)), V((-ax[1], ax[0], 0))
            for i in range(n):
                a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                am = (a0 + a1) / 2
                P = lambda a, rr, zz: V((cx, cy, zz)) + t * (rr * math.cos(a)) + s * (rr * sy * math.sin(a))
                out = t * math.cos(am) + s * math.sin(am)
                self.poly([P(a0, r * 1.09, z + h * 0.10), P(am, r * 1.06, z + h * 0.30), P(a1, r * 1.09, z + h * 0.10)], ribs, out)
                self.poly([P(a0, r * 1.09, z + h * 0.02), P(a1, r * 1.09, z + h * 0.02), P(a1, r * 1.09, z + h * 0.08), P(a0, r * 1.09, z + h * 0.08)], ribs, out)

    def done(self, name, mats, M):
        bmesh.ops.transform(self.bm, matrix=M, verts=self.bm.verts)
        return pf.mesh_obj(name, self.bm, mats)


class Face:
    """A wall plane: o its bottom-centre (x, y), t along it (to the right, seen from outside), n out of it."""

    def __init__(self, g, ox, oy, tx, ty):
        self.g = g
        self.o, self.t = V((ox, oy, 0)), V((tx, ty, 0)).normalized()
        self.n = V((self.t.y, -self.t.x, 0))

    def at(self, u, z, d=0.0):
        return self.o + self.t * u + self.n * d + V((0, 0, z))

    def poly(self, pts, m, d=0.0):
        self.g.poly([self.at(u, z, d) for u, z in pts], m, self.n)

    def rect(self, u0, u1, z0, z1, m, d=0.0):
        self.poly([(u0, z0), (u1, z0), (u1, z1), (u0, z1)], m, d)

    def line(self, a, b, w, m, d=0.02):
        (u0, z0), (u1, z1) = a, b
        du, dz = u1 - u0, z1 - z0
        L = math.hypot(du, dz)
        if L < 1e-4:
            return
        pu, pz = -dz / L * w / 2, du / L * w / 2
        self.poly([(u0 - pu, z0 - pz), (u1 - pu, z1 - pz), (u1 + pu, z1 + pz), (u0 + pu, z0 + pz)], m, d)

    def path(self, pts, w, m, d=0.02, close=False):
        for a, b in zip(pts, pts[1:] + (pts[:1] if close else [])):
            self.line(a, b, w, m, d)

    def frame(self, u0, u1, z0, z1, w, m, d=0.02):
        self.path([(u0, z0), (u1, z0), (u1, z1), (u0, z1)], w, m, d, True)

    def box(self, u0, u1, z0, z1, d0, d1, m):
        """A block standing out of the wall (no back face)."""
        g = self.g
        a = [self.at(u0, z0, d1), self.at(u1, z0, d1), self.at(u1, z1, d1), self.at(u0, z1, d1)]
        b = [self.at(u0, z0, d0), self.at(u1, z0, d0), self.at(u1, z1, d0), self.at(u0, z1, d0)]
        g.poly(a, m, self.n)
        g.poly([a[3], a[2], b[2], b[3]], m, (0, 0, 1))
        g.poly([a[0], a[1], b[1], b[0]], m, (0, 0, -1))
        g.poly([a[1], a[2], b[2], b[1]], m, self.t)
        g.poly([a[0], a[3], b[3], b[0]], m, -self.t)


def arch(w, z0, zs, zt, cusps=5, k=16):
    """A cusped, pointed arch opening: points from the right foot over the crown to the left foot."""
    pts = [(w / 2, z0), (w / 2, zs)]
    for i in range(1, k):
        s = i / k
        u = w / 2 * math.cos(math.pi * s)
        z = zs + (zt - zs) * (1 - abs(u / (w / 2)) ** 1.7) ** 0.62 if abs(u) < w / 2 else zs
        if cusps:
            z -= (zt - zs) * 0.085 * (1 - abs(math.sin(math.pi * cusps * s))) * math.sin(math.pi * s)
        pts.append((u, z))
    return pts + [(-w / 2, zs), (-w / 2, z0)]


def top_of(pts, u):
    for (a, p), (b, q) in zip(pts[1:-1], pts[2:-1]):
        if b <= u <= a:
            return p + (q - p) * (a - u) / max(a - b, 1e-6)
    return pts[1][1]


def holed_wall(f, u0, u1, z0, z1, opening, m, reveal=None, depth=0.14, d=0.0):
    """The wall u0..u1 x z0..z1 with the arched opening cut out of it, and the sides of the cut going in."""
    w = opening[0][0]
    ob, zs = opening[0][1], opening[1][1]
    if ob - z0 > 0.01:
        f.rect(u0, u1, z0, ob, m, d)
    uc = (opening[0][0] + opening[-1][0]) / 2
    for a, b in ((u0, uc - w), (uc + w, u1)):
        if b - a > 0.01:
            f.rect(a, b, ob, z1, m, d)
    top = opening[1:-1]
    for (a, p), (b, q) in zip(top, top[1:]):
        f.poly([(a, p), (a, z1), (b, z1), (b, q)], m, d)
    if reveal is not None:
        for (a, p), (b, q) in zip(opening, opening[1:]):
            mid = f.at((a + b) / 2, (p + q) / 2, d - depth / 2)
            inward = f.at(uc, (ob + zs) / 2, d - depth / 2) - mid
            f.g.poly([f.at(a, p, d), f.at(b, q, d), f.at(b, q, d - depth), f.at(a, p, d - depth)], reveal, inward)


def lattice(f, opening, m, pitch=0.15, w=0.04, d=-0.08, skip=None):
    """A honeycomb screen filling an arched opening: real bars with nothing between them."""
    half, z0 = opening[0][0], opening[0][1]
    zmax = max(z for _, z in opening)
    r = pitch / math.sqrt(3)
    inside = lambda u, z: abs(u) <= half + 0.002 and z0 - 0.002 <= z <= top_of(opening, u) + 0.002 and not (skip and skip[0] < u < skip[1] and z < skip[2])
    row, z = 0, z0
    while z < zmax + r:
        u = -half - pitch + (pitch / 2 if row % 2 else 0.0)
        while u < half + pitch:
            hexa = [(u + r * math.sin(math.pi / 3 * i), z + r * math.cos(math.pi / 3 * i)) for i in range(6)]
            for i in (0, 1, 2):                          # three edges a cell: the neighbours give the other three
                a, b = hexa[i], hexa[i + 1]
                if inside(*a) and inside(*b):
                    f.line(a, b, w, m, d)
                elif inside(*a) or inside(*b):
                    p, q = (a, b) if inside(*a) else (b, a)
                    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                    if inside(*mid):
                        f.line(p, mid, w, m, d)
            u += pitch
        z += 1.5 * r
        row += 1
