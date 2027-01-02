"""The northern group of rock-hewn churches at Lalibela: Bete Medhane Alem in its deep courtyard, and beside it the
courtyard of Bete Maryam with Bete Meskel, Bete Danagel, and the block of Bete Golgotha and Bete Mikael. Every church
was cut down out of one body of red volcanic tuff. The two big shelter roofs of 2008 stand over them.

Modelled from Wikimedia Commons photos (see CREDITS.md); plans follow the OpenStreetMap outlines."""
import bmesh, bpy, json, math, os, random, sys
from mathutils import Vector as V, noise, geometry
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *
from prep import BOX, F1, F2, C, TURN, TRENCH, to_world, pits, rim, inside, real_ground, smooth

HERE = os.path.dirname(os.path.abspath(__file__))
rnd = random.Random(23)
MEASURES = {}
KEEP_OUT = [(0.0, 2.0, 40.0), (-52.0, -6.0, 36.0), (-82.0, -4.0, 16.0), (34.0, -2.0, 12.0), (-18.0, 36.0, 12.0), (-57.0, -41.0, 14.0), (10.0, -30.0, 16.0), (-20.0, -34.0, 14.0)]


def nz(p, f, o=0.0):
    return noise.noise(V((p[0] * f + o, p[1] * f + o * 1.7, p[2] * f - o)))


def wob(p, k):
    return V((nz(p, 0.8, 3.1), nz(p, 0.8, 11.7), nz(p, 0.8, 23.3) * 0.4)) * k + V((nz(p, 3.1, 5.0), nz(p, 3.1, 9.0), 0)) * k * 0.45


class Mesh:
    """A bmesh with one vertex per place, so neighbouring pieces share their edges and nothing cracks."""

    def __init__(self):
        self.bm, self.vs = bmesh.new(), {}

    def v(self, p):
        k = (round(p[0] * 500), round(p[1] * 500), round(p[2] * 500))
        if k not in self.vs:
            self.vs[k] = self.bm.verts.new(p)
        return self.vs[k]

    def f(self, pts, m=0, sm=False):
        vs = []
        for p in pts:
            q = self.v(p)
            if q not in vs:
                vs.append(q)
        if len(vs) < 3 or self.bm.faces.get(vs):
            return
        f = self.bm.faces.new(vs)
        f.material_index, f.smooth = m, sm


def box(M, P, u0, u1, v0, v1, z0, z1, m=0, k=0.018, bottom=False):
    """A block in the frame P(u, v, z), its corners pushed a little: hand-cut stone is never straight."""
    def q(u, v, z):
        p = P(u, v, z)
        return p + wob(p, k)
    b = [q(u0, v0, z0), q(u1, v0, z0), q(u1, v1, z0), q(u0, v1, z0)]
    t = [q(u0, v0, z1), q(u1, v0, z1), q(u1, v1, z1), q(u0, v1, z1)]
    for i in range(4):
        j = (i + 1) % 4
        M.f([b[i], b[j], t[j], t[i]], m)
    M.f(t, m)
    if bottom:
        M.f(b[::-1], m)


def frame(cx, cy, turn):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return lambda u, v, z: V((cx + u * c - v * s, cy + u * s + v * c, z))


# ---------------------------------------------------------------- materials
def materials():
    r = pf.rock_mat
    church = [mat("lb_stone", (0.305, 0.108, 0.064), 0.95),                                                          # 0 walls
              mat("lb_pillar", (0.335, 0.122, 0.073), 0.95),                                                          # 1 pillars
              r("lb_roof", (0.27, 0.115, 0.066), (0.135, 0.064, 0.040), strata=0.05, stains=0.25, scale=0.25, moss=(0.23, 0.125, 0.062), moss_at=(0.8, 1.0)),   # 2 roof
              mat("lb_trim", (0.38, 0.145, 0.088), 0.95),                                                             # 3 mouldings
              mat("lb_recess", (0.15, 0.052, 0.034), 0.95),                                                           # 4 inside the openings
              mat("lb_dark", (0.010, 0.006, 0.005), 0.95),                                                            # 5
              mat("lb_wood", (0.18, 0.085, 0.035), 0.75),                                                             # 6 doors
              mat("lb_iron", (0.035, 0.028, 0.025), 0.6, 0.4),                                                        # 7 rain spouts
              mat("lb_pale", (0.42, 0.205, 0.14), 0.95),                                                              # 8 newer repair stone
              mat("lb_arch_field", (0.29, 0.105, 0.068), 0.95)]                                                       # 9 the panel inside a blind arch
    rock = [r("pit_wall", (0.31, 0.125, 0.072), (0.150, 0.062, 0.042), strata=0.22, stains=0.55, scale=0.5, moss=(0.16, 0.135, 0.045), moss_at=(0.52, 0.92)),
            r("pit_lichen", (0.30, 0.165, 0.075), (0.140, 0.085, 0.048), strata=0.15, stains=0.35, scale=0.2, moss=(0.20, 0.17, 0.045), moss_at=(0.3, 0.75)),
            r("pit_floor", (0.44, 0.215, 0.130), (0.30, 0.140, 0.088), strata=0.0, stains=0.0, scale=0.7),
            r("pit_apron", (0.34, 0.170, 0.100), (0.16, 0.085, 0.055), strata=0.1, stains=0.2, scale=0.3, moss=(0.27, 0.165, 0.085), moss_at=(0.7, 0.95)),
            mat("pit_dark", (0.012, 0.008, 0.006), 0.95),
            r("pit_soil", (0.36, 0.22, 0.115), (0.22, 0.135, 0.070), strata=0.0, stains=0.2, scale=0.5, moss=(0.34, 0.25, 0.09), moss_at=(0.55, 0.9))]
    return church, rock


STONE, PILLAR, ROOFM, TRIM, RECESS, DARK, WOOD, IRON, PALE, FIELD = range(10)
PWALL, PLICH, PFLOOR, APRON, PDARK, SOIL = range(6)


# ---------------------------------------------------------------- walls with openings
class Face:
    """A wall face: s runs along it (metres from its middle), z is world height, t is out of the wall."""

    def __init__(self, a, b):
        self.mid = (a + b) / 2
        self.d = (b - a).normalized()
        self.n = V((self.d.y, -self.d.x, 0))
        self.half = (b - a).length / 2

    def P(self, s, z, t=0.0):
        p = self.mid + self.d * s + self.n * t
        return V((p.x, p.y, z))

    def box(self, M, s0, s1, z0, z1, t0, t1, m, k=0.012):
        def q(s, z, t):
            p = self.P(s, z, t)
            return p + wob(p, k)
        back = [q(s0, z0, t0), q(s1, z0, t0), q(s1, z1, t0), q(s0, z1, t0)]
        front = [q(s0, z0, t1), q(s1, z0, t1), q(s1, z1, t1), q(s0, z1, t1)]
        for i in range(4):
            j = (i + 1) % 4
            M.f([back[i], back[j], front[j], front[i]], m)
        M.f(front, m)

    def rib(self, M, pts, r, m, lift=0.0):
        """A carved moulding lying on the wall, along (s, z) points."""
        P = [self.P(s, z, lift) for s, z in pts]
        sect = []
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            u = t.cross(self.n).normalized()
            sect.append([p + u * r, p + u * r * 0.6 + self.n * r * 1.2, p - u * r * 0.6 + self.n * r * 1.2, p - u * r])
        for a, b in zip(sect, sect[1:]):
            for i in range(3):
                M.f([a[i], a[i + 1], b[i + 1], b[i]], m)


def grid_lines(lo, hi, must, step):
    m = sorted({round(x, 3) for x in [lo, hi] + [x for x in must if lo < x < hi]})
    out = [m[0]]
    for a, b in zip(m, m[1:]):
        n = max(1, int(math.ceil((b - a) / step)))
        out += [a + (b - a) * i / n for i in range(1, n + 1)]
    return out


def wall(M, F, z0, z1, holes, m=STONE, step=1.1):
    """The face itself, with square cuts for the openings (s0, s1, z0, z1)."""
    S = grid_lines(-F.half, F.half, [h[0] for h in holes] + [h[1] for h in holes], step)
    Z = grid_lines(z0, z1, [h[2] for h in holes] + [h[3] for h in holes], step)
    for i in range(len(S) - 1):
        for j in range(len(Z) - 1):
            cs, cz = (S[i] + S[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2
            if not any(h[0] < cs < h[1] and h[2] < cz < h[3] for h in holes):
                M.f([F.P(S[i], Z[j]), F.P(S[i + 1], Z[j]), F.P(S[i + 1], Z[j + 1]), F.P(S[i], Z[j + 1])], m)


def reveal(M, F, pts, depth, m, back):
    A = [F.P(s, z) for s, z in pts]
    B = [F.P(s, z, -depth) for s, z in pts]
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        M.f([A[j], A[i], B[i], B[j]], m)
    M.f(B, back)


def keyhole(M, F, s, z, w=0.86, h=1.35):
    """The arched window of the upper row: a round head with two small ears, as in the old stone doors of Aksum.
    Returns its square cut."""
    hw, sp = w / 2, z + h - w / 2
    head = [(s + hw * math.cos(math.pi * i / 10), sp + hw * math.sin(math.pi * i / 10)) for i in range(11)]
    pts = [(s - hw * 0.62, z), (s + hw * 0.62, z), (s + hw * 0.62, sp - 0.34), (s + hw * 0.98, sp - 0.30)] + head + [(s - hw * 0.98, sp - 0.30), (s - hw * 0.62, sp - 0.34)]
    reveal(M, F, pts, 0.34, RECESS, DARK)
    # the wall between the square cut and the round outline
    top = z + h + 0.06
    cut = (s - hw - 0.06, s + hw + 0.06, z, top)
    for a, b in zip(head, head[1:]):
        M.f([F.P(a[0], a[1]), F.P(a[0], top), F.P(b[0], top), F.P(b[0], b[1])], STONE)
    for sg in (-1, 1):
        e = s + sg * (hw + 0.06)
        M.f([F.P(head[0 if sg > 0 else -1][0], top), F.P(e, top), F.P(e, sp), F.P(head[0 if sg > 0 else -1][0], sp)], STONE)
        M.f([F.P(e, sp), F.P(e, sp - 0.30), F.P(s + sg * hw * 0.98, sp - 0.30), F.P(s + sg * hw, sp)], STONE)
        M.f([F.P(e, sp - 0.30), F.P(e, z), F.P(s + sg * hw * 0.62, z), F.P(s + sg * hw * 0.62, sp - 0.34), F.P(s + sg * hw * 0.98, sp - 0.30)], STONE)
        F.box(M, min(s + sg * hw * 0.4, s + sg * hw * 1.05), max(s + sg * hw * 0.4, s + sg * hw * 1.05), sp - 0.30, sp - 0.14, -0.3, 0.03, TRIM)
    F.rib(M, head, 0.055, TRIM, 0.01)
    F.box(M, s - hw - 0.1, s + hw + 0.1, z - 0.12, z, 0.0, 0.1, TRIM)
    return cut


def lattice(M, F, s, z, kind, w=1.0, h=1.3):
    """The square window of the lower row: a stone screen with a cross, a fret or small arches. Returns its cut."""
    hw = w / 2
    cut = (s - hw, s + hw, z, z + h)
    reveal(M, F, [(s - hw, z), (s + hw, z), (s + hw, z + h), (s - hw, z + h)], 0.30, RECESS, DARK)
    bar = lambda a, b, c, d: F.box(M, s + a * hw, s + b * hw, z + c * h, z + d * h, -0.16, -0.04, TRIM, 0.004)
    if kind == 0:                                    # a cross in the screen
        bar(-0.13, 0.13, 0.0, 1.0); bar(-0.72, 0.72, 0.52, 0.70)
        for a in (-0.72, 0.52):
            bar(a, a + 0.20, 0.0, 0.34); bar(a, a + 0.20, 0.80, 1.0)
    elif kind == 1:                                  # a woven fret below two little arched lights
        bar(-1.0, 1.0, 0.0, 0.48); bar(-0.14, 0.14, 0.48, 1.0); bar(-1.0, -0.72, 0.48, 1.0); bar(0.72, 1.0, 0.48, 1.0); bar(-1.0, 1.0, 0.86, 1.0)
        for i in range(4):
            for j in range(3):
                if (i + j) % 2 == 0:
                    F.box(M, s - hw * 0.8 + i * hw * 0.42, s - hw * 0.8 + i * hw * 0.42 + hw * 0.34, z + 0.07 * h + j * 0.13 * h, z + 0.16 * h + j * 0.13 * h, -0.05, 0.01, STONE, 0.002)
    else:                                            # an equal-armed cross with capped ends
        bar(-0.11, 0.11, 0.08, 0.92); bar(-0.80, 0.80, 0.44, 0.56)
        bar(-0.40, 0.40, 0.84, 0.94); bar(-0.40, 0.40, 0.06, 0.16)
        for a in (-0.80, 0.66):
            bar(a, a + 0.14, 0.30, 0.70)
    F.box(M, s - hw - 0.16, s + hw + 0.16, z + h, z + h + 0.15, 0.0, 0.12, TRIM)
    F.box(M, s - hw - 0.16, s + hw + 0.16, z - 0.15, z, 0.0, 0.12, TRIM)
    for sg in (-1, 1):                               # square beam ends under and over the frame
        for zz in (z - 0.40, z + h + 0.17):
            F.box(M, s + sg * (hw + 0.02) - 0.13, s + sg * (hw + 0.02) + 0.13, zz, zz + 0.25, 0.0, 0.24, PILLAR)
    return cut


def door(M, F, s, z, w=1.3, h=3.1):
    hw = w / 2
    sp = z + h - hw
    cut = (s - hw - 0.04, s + hw + 0.04, z, z + h + 0.05)
    head = [(s + hw * math.cos(math.pi * i / 10), sp + hw * math.sin(math.pi * i / 10)) for i in range(11)]
    reveal(M, F, [(s - hw, z), (s + hw, z)] + head, 0.45, RECESS, DARK)
    for a, b in zip(head, head[1:]):
        M.f([F.P(a[0], a[1]), F.P(a[0], cut[3]), F.P(b[0], cut[3]), F.P(b[0], b[1])], STONE)
    for sg in (-1, 1):
        M.f([F.P(s + sg * hw, cut[3]), F.P(s + sg * (hw + 0.04), cut[3]), F.P(s + sg * (hw + 0.04), z), F.P(s + sg * hw, z)], STONE)
        F.box(M, s + sg * (hw + 0.2) - 0.1, s + sg * (hw + 0.2) + 0.1, z, sp, 0.0, 0.1, TRIM)
        F.box(M, s + sg * (hw - 0.1) - 0.17, s + sg * (hw - 0.1) + 0.17, sp - 0.22, sp, -0.3, 0.08, TRIM)
    F.rib(M, [(s + (hw + 0.2) * math.cos(math.pi * i / 12), sp + (hw + 0.2) * math.sin(math.pi * i / 12)) for i in range(13)], 0.09, TRIM, 0.01)
    M.f([F.P(s - hw * 0.86, z, -0.38), F.P(s + hw * 0.86, z, -0.38), F.P(s + hw * 0.86, sp - 0.25, -0.38), F.P(s - hw * 0.86, sp - 0.25, -0.38)], WOOD)
    F.box(M, s - 0.02, s + 0.02, z, sp - 0.25, -0.38, -0.34, DARK, 0.0)
    return cut


def blind_arches(M, F, z0, n, margin=0.35, rise=1.0):
    """The carved arcade on the band under the roof: sunk round-headed panels joined by a running moulding."""
    w = (2 * F.half - 2 * margin) / n
    r = min(w * 0.38, rise * 0.62)
    line = [(-F.half + margin * 0.3, z0)]
    for i in range(n):
        s = -F.half + margin + w * (i + 0.5)
        arc = [(s + r * math.cos(math.pi - math.pi * k / 8), z0 + (rise - r) + r * math.sin(math.pi * k / 8)) for k in range(9)]
        line += [(s - r, z0)] + arc + [(s + r, z0)]
        M.f([F.P(s - r, z0, 0.012), F.P(s + r, z0, 0.012)] + [F.P(a, b, 0.012) for a, b in arc[::-1]], FIELD)
        inner = [(s + (a - s) * 0.70, z0 + (b - z0) * 0.80) for a, b in arc]
        F.rib(M, [(inner[0][0], z0 + 0.05)] + inner + [(inner[-1][0], z0 + 0.05)], 0.035, TRIM, 0.015)
    line.append((F.half - margin * 0.3, z0))
    F.rib(M, line, 0.065, TRIM, 0.01)


# ---------------------------------------------------------------- Bete Medhane Alem
LX, LY = 16.75, 11.75                    # half of 33.5 m and of 23.5 m
PB = F1 + 0.9                            # foot of the pillars, on the plinth
EAVE, RIDGE = F1 + 9.9, F1 + 11.5
ZB = EAVE - 1.6                          # underside of the band at the eaves
PS = 0.98                                # side of a pillar


def gable(v):
    return (RIDGE - EAVE) * min(1.0, max(0.0, 1.0 - abs(v) / LY) * 1.15)


def medhane(tm):
    M = Mesh()
    P = frame(C[0], C[1], TURN)
    # the plinth: a ledge of living rock, higher than the floor of the court
    box(M, P, -LX - 0.75, LX + 0.75, -LY - 0.75, LY + 0.75, F1 - 0.1, PB, ROOFM, 0.09)
    # the body inside the colonnade: four faces with their windows and doors
    a, b = LX - 2.25, LY - 2.25
    us = [-LX + PS / 2 + i * (2 * LX - PS) / 10 for i in range(11)]
    vs = [-LY + PS / 2 + i * (2 * LY - PS) / 7 for i in range(8)]
    sides = [((-a, -b), (a, -b), us, False), ((a, -b), (a, b), vs, True), ((a, b), (-a, b), us, False), ((-a, b), (-a, -b), vs, True)]
    count = [0, 0, 0]
    for k, (p, q, xs, end) in enumerate(sides):
        F = Face(P(p[0], p[1], 0), P(q[0], q[1], 0))
        holes = []
        nb = len(xs) - 1
        for i in range(nb):
            s = (xs[i] + xs[i + 1]) / 2
            s = max(-F.half + 0.75, min(F.half - 0.75, s))
            mid = i == nb // 2
            isdoor = mid and k in (0, 2, 3)
            if isdoor:
                holes.append(door(M, F, s, PB, 1.35, 3.3))
                count[2] += 1
            else:
                holes.append(lattice(M, F, s, PB + 1.55, 2 if (i + k) % 7 == 3 else (i + k) % 2, 0.95, 1.3))
                count[1] += 1
            holes.append(keyhole(M, F, s, PB + 4.45))
            count[0] += 1
        wall(M, F, PB, EAVE - 0.7 if not end else EAVE - 0.5, holes, STONE, 1.2)
        for z in (PB + 3.75, PB + 6.15):                       # two string courses
            for i in range(nb):
                s0, s1 = xs[i] + 0.2, xs[i + 1] - 0.2
                F.box(M, max(-F.half, s0 - 0.5), min(F.half, s1 + 0.5), z, z + 0.14, 0.0, 0.11, TRIM)
                F.box(M, max(-F.half, s0 - 0.5), min(F.half, s1 + 0.5), z + 0.22, z + 0.30, 0.0, 0.07, TRIM)
        for i in range(34):                                    # the put-log holes that pock the upper wall
            s, z = rnd.uniform(-F.half + 0.4, F.half - 0.4), rnd.uniform(PB + 6.6, ZB - 0.15)
            F.box(M, s, s + 0.12, z, z + 0.12, -0.02, 0.012, DARK, 0.004)
    MEASURES.update(upper_windows=count[0], lower_windows=count[1], doors=count[2])
    # the pillars: 11 on each long side and 8 on each end, the corners shared: 34
    posts = [(u, s * (LY - PS / 2)) for u in us for s in (-1, 1)] + [(s * (LX - PS / 2), v) for v in vs[1:-1] for s in (-1, 1)]
    for u, v in posts:
        top = ZB + (gable(v) if abs(u) > LX - PS else 0.0) + 0.04
        prof = [(PB - 0.03, PS / 2 + 0.07), (PB + 0.55, PS / 2 + 0.02), (PB + 1.4, PS / 2)]
        for k, z in enumerate((1.5, 2.65, 4.1, 6.35)):        # the joints between the courses of repair blocks (cc_23, cc_47)
            zz = PB + z + 0.25 * nz((u, v, k), 1.7, 3.0)
            prof += [(zz, PS / 2 - 0.002), (zz + 0.004, PS / 2 - 0.014), (zz + 0.026, PS / 2 - 0.014), (zz + 0.03, PS / 2 - 0.002)]
        prof.append((top, PS / 2 - 0.02))
        rings = []
        for z, r in prof:
            ring = [P(u + sx * r, v + sy * r, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            rings.append([p + wob(V((p.x, p.y, round(p.z * 2) / 2)), 0.025) for p in ring])
        for n_, (A, B) in enumerate(zip(rings, rings[1:])):
            groove = abs(prof[n_][1] - (PS / 2 - 0.014)) < 1e-6 and abs(prof[n_ + 1][1] - (PS / 2 - 0.014)) < 1e-6
            for i in range(4):
                j = (i + 1) % 4
                M.f([A[i], A[j], B[j], B[i]], RECESS if groove else PILLAR)
    MEASURES.update(pillars=len(posts))
    # the ties that bind each corner pillar to its two neighbours, two thirds of the way up
    for sx in (-1, 1):
        for sy in (-1, 1):
            z = PB + 5.15
            u0, u1 = sorted((sx * (LX - PS / 2 - 0.40), sx * (LX - PS / 2 - (2 * LX - PS) / 10 + 0.40)))
            v0, v1 = sorted((sy * (LY - PS / 2 - 0.40), sy * (LY - PS / 2 - (2 * LY - PS) / 7 + 0.40)))
            box(M, P, u0, u1, sy * (LY - PS / 2) - 0.46, sy * (LY - PS / 2) + 0.46, z, z + 0.75, PILLAR, 0.01, True)
            box(M, P, sx * (LX - PS / 2) - 0.46, sx * (LX - PS / 2) + 0.46, v0, v1, z + 0.003, z + 0.753, PILLAR, 0.01, True)
    # the top: one solid piece, the band and the pitched roof over it
    nv = 24
    V_ = [-LY + 2 * LY * i / nv for i in range(nv + 1)]
    US = [-LX + 2 * LX * i / 36 for i in range(37)]
    zlo = lambda u, v: ZB + (gable(v) if abs(u) > LX - 1.2 else 0.0)

    def topz(u, v):
        p = V((u, v, 0))
        return EAVE + gable(v) + (0.10 * nz(p, 0.5, 7.0) + 0.05 * nz(p, 1.6, 2.0)) * min(1.0, (LY - abs(v)) * 0.8, (LX - abs(u)) * 0.8)
    # the ends follow the gable: sides of the solid
    for sx in (-1, 1):
        for va, vb in zip(V_, V_[1:]):
            q = [P(sx * LX, va, ZB + gable(va)), P(sx * LX, vb, ZB + gable(vb)), P(sx * LX, vb, EAVE + gable(vb)), P(sx * LX, va, EAVE + gable(va))]
            M.f(q if sx > 0 else q[::-1], PILLAR)
            q2 = [P(sx * (LX - PS), va, ZB + gable(va)), P(sx * LX, va, ZB + gable(va)), P(sx * LX, vb, ZB + gable(vb)), P(sx * (LX - PS), vb, ZB + gable(vb))]
            M.f(q2 if sx > 0 else q2[::-1], TRIM)
            q3 = [P(sx * (LX - PS), va, ZB), P(sx * (LX - PS), vb, ZB), P(sx * (LX - PS), vb, ZB + gable(vb)), P(sx * (LX - PS), va, ZB + gable(va))]
            M.f(q3, STONE)
    for sy in (-1, 1):
        for ua, ub in zip(US, US[1:]):
            q = [P(ua, sy * LY, ZB), P(ub, sy * LY, ZB), P(ub, sy * LY, EAVE), P(ua, sy * LY, EAVE)]
            M.f(q if sy < 0 else q[::-1], PILLAR)
    M.f([P(-LX + PS, -LY, ZB), P(-LX + PS, LY, ZB), P(LX - PS, LY, ZB), P(LX - PS, -LY, ZB)], STONE)
    for i in range(36):
        for j in range(nv):
            ua, ub, va, vb = US[i], US[i + 1], V_[j], V_[j + 1]
            M.f([P(ua, va, topz(ua, va)), P(ub, va, topz(ub, va)), P(ub, vb, topz(ub, vb)), P(ua, vb, topz(ua, vb))], ROOFM, True)
    # the raised lines carved on the roof: a ridge and two lines down each slope, with cross ribs
    for v in (0.0, -5.4, 5.4):
        for ua, ub in zip(US[1:-1], US[2:-1]):
            box(M, P, ua, ub, v - 0.17, v + 0.17, EAVE + gable(v) - 0.05, EAVE + gable(v) + 0.16, ROOFM, 0.015)
    for u in [(us[i] + us[i + 1]) / 2 for i in range(10)]:
        for va, vb in zip(V_[1:-1], V_[2:-1]):
            q = [P(u - 0.14, va, EAVE + gable(va) + 0.12), P(u + 0.14, va, EAVE + gable(va) + 0.12), P(u + 0.14, vb, EAVE + gable(vb) + 0.12), P(u - 0.14, vb, EAVE + gable(vb) + 0.12)]
            M.f(q, ROOFM)
    # cornice mouldings and the carved arcade on the band
    for sy in (-1, 1):
        F = Face(P(-sy * -LX, sy * LY, 0), P(LX * sy * -1 if False else sy * -LX * -1, sy * LY, 0)) if False else (Face(P(-LX, -LY, 0), P(LX, -LY, 0)) if sy < 0 else Face(P(LX, LY, 0), P(-LX, LY, 0)))
        F.box(M, -F.half - 0.16, F.half + 0.16, ZB, ZB + 0.26, -0.05, 0.16, TRIM)
        F.box(M, -F.half - 0.1, F.half + 0.1, EAVE - 0.16, EAVE - 0.02, -0.05, 0.11, TRIM)
        blind_arches(M, F, ZB + 0.34, 20, 0.4, 0.98)
        for s in (-12.5, -6.4, 0.4, 7.0, 12.8):                # iron rain spouts
            F.box(M, s, s + 0.2, EAVE - 0.36, EAVE - 0.17, 0.0, 0.75, IRON, 0.0)
    for sx in (-1, 1):
        F = Face(P(LX, -LY, 0), P(LX, LY, 0)) if sx > 0 else Face(P(-LX, LY, 0), P(-LX, -LY, 0))
        n = 24
        pts = [-F.half + 2 * F.half * i / n for i in range(n + 1)]
        v_of = lambda s: s if sx > 0 else -s
        for lift, th, t in ((0.0, 0.24, 0.16), (1.42, 0.13, 0.11)):
            F.rib(M, [(s, ZB + lift + gable(v_of(s)) + th / 2) for s in pts], th / 2, TRIM, t * 0.4)
        for i in range(14):                                    # the arches step up the gable
            s = -F.half + 0.35 + (2 * F.half - 0.7) * (i + 0.5) / 14
            z0 = ZB + 0.34 + gable(v_of(s))
            r = 0.52
            arc = [(s + r * math.cos(math.pi - math.pi * k / 8), z0 + 0.36 + r * math.sin(math.pi * k / 8)) for k in range(9)]
            F.rib(M, [(s - r - 0.2, z0), (s - r, z0)] + arc + [(s + r, z0), (s + r + 0.2, z0)], 0.06, TRIM, 0.01)
    # steps up the plinth to the three doors
    for F, s in ((Face(P(-LX - 0.75, LY, 0), P(-LX - 0.75, -LY, 0)), 0.0), (Face(P(-LX, -LY - 0.75, 0), P(LX, -LY - 0.75, 0)), 0.0), (Face(P(LX, LY + 0.75, 0), P(-LX, LY + 0.75, 0)), 0.0)):
        for i in range(4):
            F.box(M, s - 1.3, s + 1.3, F1 - 0.05, PB - 0.22 * i - 0.02, 0.0, 0.34 * (i + 1), ROOFM, 0.03)
    MEASURES.update(church_length=2 * LX, church_width=2 * LY, church_height=round(RIDGE - F1, 2))
    pf.mesh_obj("lb_medhane_alem", M.bm, tm)


# ---------------------------------------------------------------- the Maryam courtyard
def block_church(M, cx, cy, turn, hx, hy, z0, eave, ridge, rows, doors=(0, 2, 3), porch=(), cornice=True, arcade=0):
    """A church with plain faces: four walls with rows of windows, a carved band and a low pitched roof."""
    P = frame(cx, cy, turn)
    sides = [Face(P(-hx, -hy, 0), P(hx, -hy, 0)), Face(P(hx, -hy, 0), P(hx, hy, 0)), Face(P(hx, hy, 0), P(-hx, hy, 0)), Face(P(-hx, hy, 0), P(-hx, -hy, 0))]
    gh = ridge - eave
    for k, F in enumerate(sides):
        n = max(2, int(round(2 * F.half / 2.7)))
        holes = []
        for i in range(n):
            s = -F.half + 2 * F.half * (i + 0.5) / n
            for j, (kind, z, w, h) in enumerate(rows):
                if k in doors and i == n // 2 and z < z0 + 2.0:
                    continue
                if kind == "key":
                    holes.append(keyhole(M, F, s, z, w, h))
                else:
                    holes.append(lattice(M, F, s, z, 2 if (k == 1 and j == 0 and i == 0) else (i + k + j) % 2, w, h))
            if k in doors and i == n // 2:
                holes.append(door(M, F, s, z0 + 0.5, 1.15, 2.7))
        wall(M, F, z0 - 0.1, eave, holes, STONE, 1.0)
        for zz in (z0 + 3.35, z0 + 5.75):                      # the string courses between the rows of windows
            if zz < eave - 1.4:
                F.box(M, -F.half, F.half, zz, zz + 0.16, -0.03, 0.09, TRIM)
        if cornice:
            F.box(M, -F.half - 0.15, F.half + 0.15, z0 - 0.1, z0 + 0.5, -0.05, 0.22, ROOFM)
            F.box(M, -F.half - 0.12, F.half + 0.12, eave - 0.22, eave + 0.02, -0.05, 0.18, TRIM)
            if k in (0, 2):
                F.box(M, -F.half - 0.08, F.half + 0.08, eave - 1.15, eave - 0.98, -0.05, 0.1, TRIM)
        if arcade and k in (0, 2):
            blind_arches(M, F, eave - 0.9, arcade, 0.3, 0.65)
    for sx, F in ((1, sides[1]), (-1, sides[3])):              # the gable triangles
        apex = F.P(0, ridge)
        M.f([F.P(-F.half, eave), F.P(F.half, eave), apex], STONE)
        F.rib(M, [(-F.half - 0.1, eave), (0, ridge + 0.02), (F.half + 0.1, eave)], 0.13, TRIM, 0.02)
        F.rib(M, [(-0.7, eave + 0.18), (-0.7, eave + 0.18 + gh * 0.4), (0, eave + gh * 0.74), (0.7, eave + 0.18 + gh * 0.4), (0.7, eave + 0.18), (-0.7, eave + 0.18)], 0.06, TRIM, 0.01)
    o = 0.2
    for sy in (-1, 1):                                         # two slopes and their carved ribs
        n = 12
        for i in range(n):
            ua, ub = -hx - o + 2 * (hx + o) * i / n, -hx - o + 2 * (hx + o) * (i + 1) / n
            q = [P(ua, sy * (hy + o), eave), P(ub, sy * (hy + o), eave), P(ub, 0, ridge + 0.04), P(ua, 0, ridge + 0.04)]
            M.f(q if sy < 0 else q[::-1], ROOFM)
            if i % 2 == 0:
                um = (ua + ub) / 2
                q = [P(um - 0.12, sy * (hy + o), eave + 0.1), P(um + 0.12, sy * (hy + o), eave + 0.1), P(um + 0.12, 0, ridge + 0.14), P(um - 0.12, 0, ridge + 0.14)]
                M.f(q if sy < 0 else q[::-1], TRIM)
    box(M, P, -hx - o, hx + o, -0.2, 0.2, ridge - 0.08, ridge + 0.17, TRIM)
    for side, w, d, h in porch:                                # flat-topped entrance porches with their own arched doors
        F = sides[side]
        a = (-w / 2, w / 2)
        for s in a:
            F.box(M, s - 0.28, s + 0.28, z0, z0 + h, d - 0.55, d, PILLAR)
            F.box(M, s - 0.22, s + 0.22, z0, z0 + h, 0.0, 0.3, PILLAR)
        F.box(M, -w / 2 - 0.35, w / 2 + 0.35, z0 + h, z0 + h + 0.55, 0.0, d + 0.08, TRIM)
        F.box(M, -w / 2 - 0.3, w / 2 + 0.3, z0 - 0.1, z0 + 0.5, 0.0, d + 0.25, ROOFM)
        F.rib(M, [(-w / 2 + 0.3, z0 + h - w * 0.42)] + [(-(w / 2 - 0.3) * math.cos(math.pi * i / 10), z0 + h - w * 0.42 + (w / 2 - 0.3) * 0.9 * math.sin(math.pi * i / 10)) for i in range(11)] + [(w / 2 - 0.3, z0 + h - w * 0.42)], 0.1, TRIM, d - 0.12)


def maryam(tm):
    M = Mesh()
    z = F2
    block_church(M, -53.8, -3.8, 1.5, 7.4, 5.6, z, F2 + 8.8, F2 + 10.0,
                 [("lat", z + 1.5, 0.8, 1.05), ("lat", z + 3.9, 0.85, 1.1), ("key", z + 6.2, 0.8, 1.25)],
                 porch=((3, 3.2, 2.2, 3.9), (0, 2.8, 1.5, 3.7), (2, 2.8, 1.5, 3.7)), arcade=7)
    MEASURES.update(maryam_height=10.0)
    pf.mesh_obj("lb_maryam", M.bm, tm)


def golgotha(tm):
    """Bete Golgotha and Bete Mikael share one block on the west side of the court, freed by a narrow trench behind it."""
    M = Mesh()
    P = frame(0, 0, 0)
    x0, x1, y0, y1 = -85.2, -72.9, -14.5, 8.0
    zt = -3.6
    F = Face(P(x1, y0, 0), P(x1, y1, 0))                        # the face that looks onto the Maryam court
    holes = []
    for s in (-8.6, -5.6, 5.4, 8.6):
        holes.append(lattice(M, F, s, F2 + 2.0, 0 if abs(s) > 6 else 2, 0.95, 1.15))
        holes.append(keyhole(M, F, s, F2 + 5.4, 0.8, 1.3))
    for s in (-1.9, 2.2):
        holes.append(door(M, F, s, F2 + 0.9, 1.2, 2.8))
        holes.append(keyhole(M, F, s, F2 + 5.4, 0.8, 1.3))
    wall(M, F, F2 - 0.1, zt, holes, STONE, 0.9)
    F.box(M, -F.half, F.half, zt - 0.5, zt - 0.28, 0.0, 0.16, TRIM)
    F.box(M, -F.half, F.half, F2 + 4.75, F2 + 4.95, 0.0, 0.1, TRIM)
    for i in range(3):
        F.box(M, -3.6, 4.0, F2 - 0.05, F2 + 0.9 - 0.3 * i, 0.0, 0.5 * (i + 1), ROOFM, 0.04)
    for a, b in (((x0, y1), (x0, y0)), ((x0, y0), (x1, y0)), ((x1, y1), (x0, y1))):
        G = Face(P(*a, 0), P(*b, 0))
        h = [lattice(M, G, s, F2 + 4.9, 0, 0.6, 0.8) for s in (-G.half * 0.45, G.half * 0.45)]
        wall(M, G, F2 - 0.1, zt, h, STONE, 1.0)
    n, m = 10, 16
    for i in range(n):
        for j in range(m):
            q = []
            for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                x, y = x0 + (x1 - x0) * a / n, y0 + (y1 - y0) * b / m
                edge = 0 < a < n and 0 < b < m
                q.append(V((x, y, zt + (0.35 * smooth(0, 3, min(x - x0, x1 - x, y - y0, y1 - y)) + 0.12 * nz((x, y, 0), 0.5, 4.0) if edge else 0.0))))
            M.f(q, ROOFM, True)
    pf.mesh_obj("lb_golgotha_mikael", M.bm, tm)


def chapels(tm):
    """Bete Meskel, a chapel hollowed into the north wall of the court behind an arcade, and Bete Danagel in the south wall."""
    M = Mesh()
    P = frame(0, 0, 0)
    for name, a, b, h, kind in (("meskel", (-62.5, 10.9), (-50.5, 13.0), 4.6, 0), ("danagel", (-52.0, -24.4), (-59.5, -23.5), 3.9, 1)):
        F = Face(P(*a, 0), P(*b, 0))
        if kind == 0:
            F = Face(P(a[0], a[1], 0), P(b[0], b[1], 0))
        z0, z1 = F2, F2 + h
        holes = []
        if kind == 0:
            holes.append(door(M, F, -3.5, z0 + 0.5, 1.1, 2.5))
            holes.append(door(M, F, 0.6, z0 + 0.5, 1.1, 2.5))
            holes.append(keyhole(M, F, 3.9, z0 + 1.4, 0.75, 1.15))
        else:
            holes.append(door(M, F, -0.9, z0 + 0.4, 1.05, 2.3))
            holes.append(lattice(M, F, 1.9, z0 + 1.3, 0, 0.7, 0.9))
        wall(M, F, z0 - 0.1, z1, holes, STONE, 0.8)
        F.box(M, -F.half, F.half, z1, z1 + 0.3, -0.9, 0.22, TRIM, 0.05)
        F.box(M, -F.half, F.half, z0 - 0.05, z0 + 0.5, 0.0, 0.75, ROOFM, 0.05)
        for s in (-F.half, F.half):
            F.box(M, s - 0.35, s + 0.35, z0, z1, -0.9, 0.1, PILLAR, 0.08)
        if kind == 0:
            n = 5
            w = 2 * F.half / n
            for i in range(n):
                s = -F.half + w * (i + 0.5)
                F.rib(M, [(s - w * 0.4, z1 - 1.25)] + [(s - w * 0.4 * math.cos(math.pi * k / 8), z1 - 1.05 + 0.75 * math.sin(math.pi * k / 8)) for k in range(9)] + [(s + w * 0.4, z1 - 1.25)], 0.09, TRIM, 0.03)
                F.box(M, s + w / 2 - 0.16, s + w / 2 + 0.16, z0 + 0.5, z1 - 0.9, 0.0, 0.2, PILLAR, 0.03) if i < n - 1 else None
        MEASURES[name] = h
    pf.mesh_obj("lb_meskel_danagel", M.bm, tm)


# ---------------------------------------------------------------- the rock: courtyards, trenches, ground
def dense(poly, step):
    out = []
    for i in range(len(poly)):
        a, b = V((*poly[i], 0)), V((*poly[(i + 1) % len(poly)], 0))
        n = max(1, int(math.ceil((b - a).length / step)))
        out += [a.lerp(b, j / n) for j in range(n)]
    return out


def area(p):
    return sum(a.x * b.y - b.x * a.y for a, b in zip(p, p[1:] + p[:1])) / 2


def surface(x, y, real):
    z = rim(x, y, real(x, y))
    p = V((x, y, 0))
    x0, y0, x1, y1 = BOX
    edge = smooth(0.0, 8.0, min(x - x0, x1 - x, y - y0, y1 - y))
    gully = max(0.0, 1.0 - abs(nz((x, y * 0.6, 0), 0.10, 88.0) + 0.12 * nz(p, 0.6, 3.0)) / 0.07)
    return z + edge * (0.45 * nz(p, 0.13, 3.0) + 0.16 * nz(p, 0.5, 9.0) - 0.25 * gully)


def pit_walls(name, poly, floor, real, rm):
    """The cut face of one courtyard or trench. Returns its lip (world points) for the ground to meet."""
    M = Mesh()
    P = dense(poly, 0.65 if name.startswith("court") else 0.75)
    if area(P) < 0:
        P = P[::-1]                                              # anticlockwise: the outward side is to the right
    n = len(P)
    narrow = not name.startswith("court")
    cols = []
    for i in range(n):
        d = (P[(i + 2) % n] - P[i - 2]).normalized()
        o = V((d.y, -d.x, 0))
        zf = floor(P[i].x, P[i].y)
        top = surface(P[i].x + o.x * 0.5, P[i].y + o.y * 0.5, real)
        top = max(top, zf + 0.25)
        K = 16
        col = []
        for k in range(K + 1):
            t = k / K
            z = zf - 0.15 + (top - 0.35 - zf + 0.15) * t
            p = P[i] + V((0, 0, z))
            bed = 0.20 * noise.noise(V((i * 0.02, z * 1.1, 0))) + 0.36 * nz(p, 0.30, 4.0) + 0.16 * nz(p, 1.1, 8.0) + 0.08 * nz(p, 3.0, 21.0)
            lean = 0.06 * t * t * (top - zf)
            col.append(p + o * (lean * 0.5 + bed * (0.35 if narrow else 1.0) * min(1.0, k / 2.0 + 0.4)))
        q = col[-1]
        off = (q - V((P[i].x, P[i].y, q.z))).dot(o)
        for d2, dz in ((0.18, -0.12), (0.45, -0.02), (0.80, 0.0)):
            r = P[i] + o * max(d2, off + d2 * 0.7)
            z = surface(r.x, r.y, real) if d2 == 0.80 else max(zf + 0.2, top + dz)
            col.append(V((r.x, r.y, z)))
        cols.append(col)
    for i in range(n):
        j = (i + 1) % n
        for k in range(len(cols[i]) - 1):
            q = [cols[i][k], cols[j][k], cols[j][k + 1], cols[i][k + 1]]
            c = sum(q, V()) / 4
            m = PWALL if nz(c, 0.12, 31.0) < 0.18 else PLICH
            if k >= len(cols[i]) - 3:
                m = APRON
            for tri in ((q[:3], [q[0], q[2], q[3]]) if (i + k) % 2 else ([q[0], q[1], q[3]], q[1:])):
                M.f(tri, m)
    pf.mesh_obj("pit_wall_" + name, M.bm, rm)["pf_ground"] = True
    return [c[-1] for c in cols]


def floor_mesh(name, poly, floor, rm):
    pts = dense(poly, 0.9)
    V2 = [p.xy for p in pts]
    edges = [(i, (i + 1) % len(V2)) for i in range(len(V2))]
    xs, ys = [p.x for p in pts], [p.y for p in pts]
    step = 1.6 if name.startswith("court") else 0.8
    y = min(ys) + step * 0.5
    while y < max(ys):
        x = min(xs) + step * 0.5 + rnd.uniform(0, 0.3)
        while x < max(xs):
            if inside(poly, x, y) and min(math.hypot(x - p.x, y - p.y) for p in pts) > 0.4:
                V2.append(V((x, y)))
            x += step
        y += step * 0.87
    vo, _, fo, _, _, _ = geometry.delaunay_2d_cdt(V2, edges, [], 0, 1e-4)
    M = Mesh()
    cen = V((sum(xs) / len(xs), sum(ys) / len(ys)))
    for f in fo:
        c = sum((vo[i] for i in f), V((0, 0))) / len(f)
        if not inside(poly, c.x, c.y):
            continue
        q = []
        for i in f:
            p = vo[i]
            rimpt = any((p - a.xy).length < 0.02 for a in pts)
            w = p + (p - cen).normalized() * 0.35 if rimpt else p          # a skirt under the wall's foot
            q.append(V((w.x, w.y, floor(p.x, p.y) + (0.07 * nz((p.x, p.y, 0), 0.35, 2.0) + 0.025 * nz((p.x, p.y, 0), 1.7, 1.0)))))
        M.f(q, PFLOOR, True)
    pf.mesh_obj("pit_floor_" + name, M.bm, rm)["pf_ground"] = True


def trench_steps(name, real, rm):
    """Steps cut in the floor of a way in."""
    from prep import trench_floor
    pts, w = TRENCH[name]
    f, L = trench_floor(name, real)
    M = Mesh()
    s = 0.6
    while s < L[-1] - 0.6:
        i = max(k for k in range(len(L) - 1) if L[k] <= s)
        a, b = V((*pts[i], 0)), V((*pts[i + 1], 0))
        t = (b - a).normalized()
        p = a + t * (s - L[i])
        side = V((-t.y, t.x, 0))
        P = lambda u, v, z: p + t * u + side * v + V((0, 0, z))
        z = f(s + 0.4)
        if z - f(s - 0.15) > 0.07:
            box(M, P, 0.0, 0.5, -w / 2 + 0.05, w / 2 - 0.05, f(s - 0.2) - 0.1, z + 0.06, PFLOOR, 0.035)
        s += 0.5
    if len(M.bm.faces):
        pf.mesh_obj("pit_steps_" + name, M.bm, rm)["pf_ground"] = True


def cut_engine_ground():
    o = bpy.data.objects.get("ground")
    if o is None or not pf.TERRAIN:
        raise SystemExit("this project needs map/terrain.json (pf terrain, then python3 prep.py)")
    x0, y0, x1, y1 = BOX
    bm = bmesh.new()
    bm.from_mesh(o.data)
    ins = lambda p, m=0.0: x0 - m < p.x < x1 + m and y0 - m < p.y < y1 + m
    for _ in range(3):                                                   # coarse faces across the edge: split before cutting
        long = [e for e in bm.edges if e.calc_length() > 12 and (ins(e.verts[0].co, 15) or ins(e.verts[1].co, 15))]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
    dead = [f for f in bm.faces if ins(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    for v in bm.verts:
        if ins(v.co, 12):
            pf.KEEP.add((round(v.co.x * 10), round(v.co.y * 10)))
    bm.to_mesh(o.data)
    bm.free()
    pf.log("pit: %d ground faces cut out" % len(dead))
    return o.data.materials[0]


def apron(rm, real, lips, gmat, P_):
    """The ground inside the box, with a hole for every courtyard and trench: bare rock near the edges, then dry soil and grass."""
    x0, y0, x1, y1 = BOX
    step = 5.0
    square = [(x0 + k * step, y0) for k in range(int((x1 - x0) / step))] + [(x1, y0 + k * step) for k in range(int((y1 - y0) / step))] + \
             [(x1 - k * step, y1) for k in range(int((x1 - x0) / step))] + [(x0, y1 - k * step) for k in range(int((y1 - y0) / step))]
    pts, edges, z = [], [], []
    loops = [(square, [rim(x, y, real(x, y)) for x, y in square])] + [([(p.x, p.y) for p in l], [p.z for p in l]) for l in lips]
    for loop, zz in loops:
        o = len(pts)
        pts += [V((x, y)) for x, y in loop]
        z += zz
        edges += [(o + i, o + (i + 1) % len(loop)) for i in range(len(loop))]
    holes = [[(p.x, p.y) for p in l] for l in lips]
    polys = [v[0] for v in P_.values()]
    from mathutils.kdtree import KDTree
    tree = KDTree(len(pts))
    for i, p in enumerate(pts):
        tree.insert((p.x, p.y, 0), i)
    tree.balance()
    y = y0 + 0.9
    while y < y1 - 0.6:
        x = x0 + 0.9 + rnd.uniform(0.0, 0.6)
        while x < x1 - 0.6:
            d = tree.find((x, y, 0))[2]
            px, py = x + rnd.uniform(-0.3, 0.3), y + rnd.uniform(-0.3, 0.3)
            if not any(inside(h, px, py) for h in polys) and tree.find((px, py, 0))[2] > 0.6:
                pts.append(V((px, py)))
                z.append(surface(px, py, real))
            x += 1.25 if d < 8 else 2.4
        y += 1.1
    vo, _, fo, orig, _, _ = geometry.delaunay_2d_cdt(pts, edges, [], 0, 1e-5)
    zz = [z[src[0]] if src else surface(v.x, v.y, real) for v, src in zip(vo, orig)]
    M = Mesh()
    GRASS, ERTH = len(rm), len(rm) + 1
    for f in fo:
        cx = sum(vo[i].x for i in f) / len(f)
        cy = sum(vo[i].y for i in f) / len(f)
        if not (x0 <= cx <= x1 and y0 <= cy <= y1) or any(inside(h, cx, cy) for h in polys):
            continue
        d = tree.find((cx, cy, 0))[2] + 5.0 * nz((cx, cy, 0), 0.10, 5.0) + 2.0 * nz((cx, cy, 0), 0.4, 15.0)
        if abs(cx - x0) < 12 or abs(x1 - cx) < 12 or abs(cy - y0) < 12 or abs(y1 - cy) < 12:
            d += 5.0
        edge = min(cx - x0, x1 - cx, cy - y0, y1 - cy) + 4.0 * nz((cx, cy, 0), 0.2, 44.0)
        m = APRON if d < 4.5 else GRASS if edge < 8 else ERTH
        M.f([V((vo[i].x, vo[i].y, zz[i])) for i in f], m, True)
    for i in range(len(square)):                                         # a short skirt closes any slit along the join with the open ground
        a, b = square[i], square[(i + 1) % len(square)]
        za, zb = rim(*a, real(*a)), rim(*b, real(*b))
        M.f([V((a[0], a[1], za)), V((a[0], a[1], za - 1.2)), V((b[0], b[1], zb - 1.2)), V((b[0], b[1], zb))], GRASS)
    soil = rm[SOIL]
    pf.mesh_obj("rock_ground", M.bm, rm[:] + [gmat, soil])["pf_ground"] = True


def tuft(M, x, y, z, r, h, m, blades=12):
    for _ in range(blades):
        a, q = rnd.uniform(0, 360), rnd.uniform(0, r)
        b = V((x, y, z - 0.03)) + pol(q, a)
        t = b + pol(h * rnd.uniform(0.2, 0.55), a + rnd.uniform(-60, 60), h * rnd.uniform(0.6, 1.0))
        s = pol(0.018, a + 90)
        M.f([b - s, b + s, t], m)


def boulder(M, c, r, m):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3 if r > 0.8 else 2 if r > 0.35 else 1, radius=1.0)
    sx, sy, sz, a = r * rnd.uniform(0.8, 1.4), r * rnd.uniform(0.7, 1.1), r * rnd.uniform(0.45, 0.8), rnd.uniform(0, 3.1)
    P = {}
    for v in bm.verts:
        q = v.co * (1 + 0.35 * nz(v.co + c, 1.3, 4.0))
        q = V((q.x * sx, q.y * sy, q.z * sz))
        P[v.index] = c + V((q.x * math.cos(a) - q.y * math.sin(a), q.x * math.sin(a) + q.y * math.cos(a), q.z + r * 0.15))
    for f in bm.faces:
        M.f([P[v.index] for v in f.verts], m)
    bm.free()


def dressing(rm, real, lips, P_):
    """Dry grass and loose rock along the edges and on the slopes."""
    M = Mesh()
    mats = [rm[APRON], rm[PLICH], mat("pit_grass_dry", (0.56, 0.40, 0.15), 0.95), mat("pit_grass_olive", (0.24, 0.22, 0.065), 0.9), rm[PWALL]]
    polys = [v[0] for v in P_.values()]
    free = lambda x, y: not any(inside(q, x + dx, y + dy) for q in polys for dx, dy in ((0, 0), (0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5)))
    z = lambda x, y: surface(x, y, real)
    for l in lips:
        for i, p in enumerate(l):
            if rnd.random() < 0.55:
                q = l[(i + 1) % len(l)]
                out = V(((q - p).y, -(q - p).x, 0)).normalized()
                for s in (1, -1):
                    r = p + out * s * rnd.uniform(0.1, 1.2)
                    if free(r.x, r.y):
                        tuft(M, r.x, r.y, z(r.x, r.y), rnd.uniform(0.1, 0.35), rnd.uniform(0.1, 0.3), 2 if rnd.random() < 0.8 else 3, 14)
                        if rnd.random() < 0.12:
                            boulder(M, V((r.x, r.y, z(r.x, r.y) - 0.05)), rnd.uniform(0.2, 0.55), rnd.choice((0, 0, 4)))
                        break
    x0, y0, x1, y1 = BOX
    for _ in range(1600):
        x, y = rnd.uniform(x0 + 2, x1 - 2), rnd.uniform(y0 + 2, y1 - 2)
        if not free(x, y):
            continue
        if rnd.random() < 0.8:
            tuft(M, x, y, z(x, y), rnd.uniform(0.15, 0.45), rnd.uniform(0.08, 0.26), 2 if rnd.random() < 0.78 else 3, 10)
        else:
            boulder(M, V((x, y, z(x, y) - 0.1)), rnd.uniform(0.15, 0.6), rnd.choice((0, 0, 4)))
    for _ in range(1400):
        x, y = rnd.uniform(-85, 35), rnd.uniform(-48, 35)
        if not free(x, y):
            continue
        q = V((x, y, z(x, y) - 0.02))
        r, a0 = rnd.uniform(0.05, 0.16), rnd.uniform(0, 120)
        base = [q + pol(r * rnd.uniform(0.7, 1.4), a0 + 120 * k) for k in range(3)]
        for k in range(3):
            M.f([base[k], base[(k + 1) % 3], q + V((0, 0, r * 0.7))], rnd.choice((0, 0, 4)))
    # the weathered lumps of rock that stand on the lip south of Bete Medhane Alem (cc_45)
    for x, y, r in ((-14, -19.5, 2.0), (-10, -19.8, 1.5), (3, -19.6, 2.2), (7, -20.0, 1.3), (14, -19.0, 1.8), (-30, 16.0, 1.6), (26, 14, 2.2), (27, 6, 1.4), (-66, 16, 2.0)):
        if free(x, y):
            boulder(M, V((x, y, z(x, y))), r * 0.8, 4)
    for _ in range(260):                                                   # loose stones at the foot of the walls
        name = rnd.choice(("court1", "court2"))
        poly, floor = P_[name]
        i = rnd.randrange(len(poly))
        a, b, t = poly[i], poly[(i + 1) % len(poly)], rnd.random()
        c = V((sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly), 0))
        p = V((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0))
        p += (c - p).normalized() * rnd.uniform(0.25, 0.9)
        if p.x < -70.5 or (-56 < p.x < -45 and -10 < p.y < 5):
            continue
        boulder(M, V((p.x, p.y, floor(p.x, p.y) - 0.03)), rnd.uniform(0.06, 0.2), rnd.choice((0, 4)))
    pf.mesh_obj("pit_stones_grass", M.bm, mats)["pf_ground"] = True


def wall_holes(rm):
    """Doorways to the tunnels, and the small caves and niches cut in the courtyard walls."""
    M = Mesh()
    mats = [rm[PDARK], rm[APRON]]
    P = frame(0, 0, 0)
    spots = []
    # (point on the wall, inward direction, width, height, sill, floor)
    for u, v, w, h, sill in ((-21.9, -3.0, 1.3, 2.3, 0.0), (-6.0, 17.3, 0.9, 1.1, 2.4), (-1.5, 17.1, 0.7, 0.9, 2.6), (7.0, 17.3, 1.0, 1.7, 0.0), (14, 17.5, 0.6, 0.7, 3.2),
                             (21.7, 5.0, 1.1, 1.8, 0.0), (21.5, 11, 0.6, 0.6, 2.0), (-9.0, -17.1, 0.8, 1.0, 1.6), (3.0, -17.3, 0.6, 0.6, 2.9), (12.0, -17.4, 1.2, 1.9, 0.0)):
        x, y = to_world(u, v)
        ix, iy = to_world(u * 0.9 if abs(u) > 20 else u, v * 0.9 if abs(u) <= 20 else v)
        spots.append((V((x, y, 0)), V((ix - x, iy - y, 0)).normalized(), w, h, sill, F1))
    for x, y, dx, dy, w, h, sill in ((-26.3, -2.0, -1, 0, 1.3, 2.3, 0.0), (-26.4, -11.0, -1, 0, 0.7, 0.9, 2.5), (-30.5, -20.6, -0.6, 0.8, 1.0, 1.8, 0.0), (-68.0, -21.9, 0.25, 0.97, 0.9, 1.4, 0.8),
                                   (-38.0, 12.7, 0, -1, 0.8, 1.0, 2.0), (-33.0, 11.8, -0.15, -1, 0.7, 0.7, 3.4), (-67.5, 10.3, 0.5, -0.87, 1.0, 1.9, 0.0)):
        spots.append((V((x, y, 0)), V((dx, dy, 0)).normalized(), w, h, sill, F2))
    for p, d, w, h, sill, f in spots:
        t = V((-d.y, d.x, 0))
        a = p + t * (-w / 2)
        F = Face(a, p + t * (w / 2))
        if F.n.dot(d) < 0:
            F = Face(p + t * (w / 2), a)
        hw = F.half
        arch = [(-hw, f + sill), (hw, f + sill)] + [(hw * math.cos(math.pi * i / 8), f + sill + h - hw * 0.7 + hw * 0.7 * math.sin(math.pi * i / 8)) for i in range(9)]
        M.f([F.P(s, z, 0.52) for s, z in arch], 0)
        F.rib(M, arch[2:], 0.16, 1, 0.42)
        for s in (-hw - 0.08, hw + 0.08):
            F.box(M, s - 0.14, s + 0.14, f + sill, f + sill + h - hw * 0.7, 0.0, 0.58, 1, 0.07)
        F.box(M, -hw - 0.2, hw + 0.2, f + sill - 0.14, f + sill, 0.0, 0.66, 1, 0.07)
    pf.mesh_obj("pit_openings", M.bm, mats)["pf_ground"] = True


def pool(rm):
    """The stone pool in the Maryam courtyard, and the footbridge stones over the trenches."""
    M = Mesh()
    water = mat("court_pool_water", (0.035, 0.045, 0.022), 0.12)
    mats = [rm[APRON], water]
    P = frame(-42.0, -17.0, -8)
    for u0, u1, v0, v1 in ((-3.0, 3.0, -2.2, -1.7), (-3.0, 3.0, 1.7, 2.2), (-3.0, -2.5, -1.7, 1.7), (2.5, 3.0, -1.7, 1.7)):
        box(M, P, u0, u1, v0, v1, F2 - 0.1, F2 + 0.42, 0, 0.05)
    M.f([P(-2.5, -1.7, F2 + 0.18), P(2.5, -1.7, F2 + 0.18), P(2.5, 1.7, F2 + 0.18), P(-2.5, 1.7, F2 + 0.18)], 1)
    pf.mesh_obj("court_pool", M.bm, mats)["pf_ground"] = True


# ---------------------------------------------------------------- the shelters of 2008
def shelter(name, quad, zc, tilt, legs, sm):
    """A flat space-frame roof with a tan sheet under it, carried by clusters of four splayed steel tubes."""
    M = Mesh()
    A, B, Cq, D = [V((*q, 0)) for q in quad]          # north-west, north-east, south-east, south-west
    at = lambda s, t: A.lerp(B, s).lerp(D.lerp(Cq, s), t)
    nx, ny = int(round((B - A).length / 3.6)), int(round((D - A).length / 3.6))

    def z(s, t):
        return zc + tilt * (s - 0.5) + 0.9 * (1 - max(abs(s - 0.5), abs(t - 0.5)) * 2) ** 0.8 - 0.35

    def pt(s, t, up):
        p = at(s, t)
        return V((p.x, p.y, z(s, t) + up))

    def tube(a, b, r):
        prism(M.bm, a, b, r, r, 4, 2, False)
    for i in range(nx):
        for j in range(ny):
            s0, s1, t0, t1 = i / nx, (i + 1) / nx, j / ny, (j + 1) / ny
            q = [pt(s0, t0, 0), pt(s1, t0, 0), pt(s1, t1, 0), pt(s0, t1, 0)]
            # the sheet: tan underneath, pale on top, a hand apart
            M.f([p + V((0, 0, 1.15)) for p in q], 0, True)
            M.f([p + V((0, 0, 1.28)) for p in q][::-1], 1, True)
    for i in range(nx + 1):
        for j in range(ny + 1):
            s, t = i / nx, j / ny
            if i < nx:
                tube(pt(s, t, 0), pt((i + 1) / nx, t, 0), 0.032)
            if j < ny:
                tube(pt(s, t, 0), pt(s, (j + 1) / ny, 0), 0.032)
    for i in range(nx):
        for j in range(ny):
            top = pt((i + 0.5) / nx, (j + 0.5) / ny, 1.08)
            for a, b in (((i, j), (i + 1, j + 1)) if (i + j) % 2 else ((i + 1, j), (i, j + 1))):
                tube(pt(a / nx, b / ny, 0), top, 0.022)
    for s, t, up in ((0.0, None, 0), (1.0, None, 0), (None, 0.0, 0), (None, 1.0, 0)):          # the deep edge
        n = nx if s is None else ny
        for i in range(n):
            a, b = i / n, (i + 1) / n
            p, q = (pt(a, t, 0), pt(b, t, 0)) if s is None else (pt(s, a, 0), pt(s, b, 0))
            M.f([p + V((0, 0, 1.0)), q + V((0, 0, 1.0)), q + V((0, 0, 1.32)), p + V((0, 0, 1.32))], 1)
    seam = lambda s0, t0, s1, t1: M.f([pt(s0, t0, 1.30), pt(s1, t1, 1.30), pt(s1, t1, 1.30) + V((0.09, 0.09, 0)), pt(s0, t0, 1.30) + V((0.09, 0.09, 0))], 2)
    for i in range(1, nx):                                      # the joints between the sheets
        for j in range(ny):
            seam(i / nx, j / ny, i / nx, (j + 1) / ny)
    for j in range(ny // 2, ny, ny):
        for i in range(nx):
            seam(i / nx, j / ny, (i + 1) / nx, j / ny)
    o = pf.mesh_obj("sh_roof_" + name, M.bm, sm)
    M = Mesh()
    for k, (x, y, s, t, f) in enumerate(legs):
        base = V((x, y, f))
        box(M, lambda u, v, zz: V((x + u, y + v, zz)), -0.85, 0.85, -0.85, 0.85, f - 0.05, f + 0.35, 3, 0.0)
        head = pt(s, t, 0)
        dirs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ends = [V((head.x + dx * 2.0, head.y + dy * 2.0, head.z - 0.02)) for dx, dy in dirs]
        starts = [base + V((dx * 0.42, dy * 0.42, 0.3)) for dx, dy in dirs]
        for a, b in zip(starts, ends):
            prism(M.bm, a, b, 0.17, 0.14, 8, 2, True)
            for h in (0.22, 0.48, 0.74):
                c = a.lerp(b, h)
                d = (b - a).normalized()
                prism(M.bm, c, c + d * 0.14, 0.23, 0.23, 8, 2, False)
        for h in (0.38, 0.66, 0.92):
            q = [a.lerp(b, h) for a, b in zip(starts, ends)]
            for i in range(4):
                prism(M.bm, q[i], q[(i + 1) % 4], 0.07, 0.07, 5, 2, False)
    pf.mesh_obj("sh_legs_" + name, M.bm, sm)


def shelters():
    under = mat("sh_glass_sheet", (0.98, 0.68, 0.28), 0.12, 1.0)
    under.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.9
    pf.viewer_emission(under, (0.13, 0.08, 0.025), 1.0)
    top = mat("sh_glass_top", (1.0, 0.70, 0.36), 0.12, 0.75)
    top.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.93
    steel = mat("sh_steel", (0.30, 0.24, 0.15), 0.6, 0.2)
    base = mat("sh_base", (0.36, 0.13, 0.065), 0.85)
    pf.viewer_wire(steel, 0.028)
    sm = [under, top, steel, base]
    legs1 = [(*to_world(u, v), s, t, F1) for u, v, s, t in ((-13.0, 15.0, 0.20, 0.12), (17.5, 15.0, 0.84, 0.12), (18.5, -14.9, 0.86, 0.88), (-3.0, -15.1, 0.40, 0.88))]
    shelter("medhane", [(-27.0, 18.5), (19.5, 24.0), (24.5, -15.5), (-22.5, -20.5)], RIDGE + 4.6, 0.8, legs1, sm)
    legs2 = [(-65.5, 6.0, 0.14, 0.14, F2), (-43.0, 10.0, 0.86, 0.14, F2), (-36.5, -15.0, 0.84, 0.86, F2), (-60.0, -17.0, 0.16, 0.86, F2)]
    shelter("maryam", [(-70.0, 11.0), (-41.0, 21.0), (-30.0, -11.0), (-60.0, -21.0)], F2 + 14.6, 0.6, legs2, sm)


# ---------------------------------------------------------------- the town and the people
def houses():
    """The round houses of the town: two floors of rough red stone under a thatched cone."""
    path = os.path.join(HERE, "map", "rounds.json")
    stone = [pf.rock_mat("house_red", (0.31, 0.13, 0.08), (0.15, 0.065, 0.045), strata=0.5, stains=0.2, scale=0.2),
             pf.rock_mat("house_mud", (0.36, 0.23, 0.13), (0.21, 0.13, 0.08), strata=0.15, stains=0.35, scale=0.2)]
    mats = stone + [pf.rock_mat("house_thatch", (0.36, 0.26, 0.11), (0.15, 0.11, 0.055), strata=0.5, stains=0.5, scale=0.12), mat("house_dark", (0.015, 0.01, 0.008), 0.9), mat("house_wood", (0.10, 0.055, 0.03), 0.8),
                    mat("house_tin", (0.30, 0.31, 0.33), 0.45, 0.6)]
    M = Mesh()
    spots = json.load(open(path))
    real = real_ground()
    # the town is denser than the map: more houses on the open slopes, clear of streets, pits and mapped buildings
    taken = [(x, y) for x, y, r in spots]
    mapped = json.load(open(os.path.join(HERE, "map", "osm.json")))
    busy = []
    for b in mapped["buildings"]:
        busy.append((sum(p[0] for p in b["p"]) / len(b["p"]), sum(p[1] for p in b["p"]) / len(b["p"]), 11.0))
    for o in mapped["roads"]:
        for a, b in zip(o["p"], o["p"][1:]):
            n = max(1, int(math.dist(a, b) / 4))
            busy += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, 6.5) for i in range(n)]
    cells = {}
    for x, y, r in busy:
        cells.setdefault((int(x // 14), int(y // 14)), []).append((x, y, r))
    clumps = []
    for _ in range(90):
        a, d = rnd.uniform(0, 2 * math.pi), rnd.uniform(75, 460)
        clumps.append((d * math.cos(a), d * math.sin(a)))
    for cx, cy in clumps:
        for _ in range(9):
            x, y = cx + rnd.gauss(0, 13), cy + rnd.gauss(0, 13)
            if -115 < x < 55 and -75 < y < 65:
                continue
            i, j = int(x // 14), int(y // 14)
            if any(math.hypot(x - bx, y - by) < r for di in (-1, 0, 1) for dj in (-1, 0, 1) for bx, by, r in cells.get((i + di, j + dj), ())):
                continue
            if any(math.hypot(x - a, y - b) < 8 for a, b in taken):
                continue
            taken.append((x, y))
            spots.append([x, y, rnd.uniform(2.0, 3.4)])
    for x, y, r in spots:
        g = [pf.gz(x + pol(r, a).x, y + pol(r, a).y) for a in range(0, 360, 60)]
        z0, z1 = min(g) - 0.2, max(g)
        h = z1 + (4.3 if r > 2.4 else 2.6)
        n = 12
        m = rnd.randrange(2)
        tin = rnd.random() < 0.38
        R = lambda rr, z: [V((x, y, z)) + pol(rr * (1 + 0.03 * nz(V((x + i, y, z)), 1.0, 2.0)), 360 * i / n) for i in range(n)]
        walls = [R(r, z0), R(r * 0.97, h)]
        roof = [R(r + 0.55, h - 0.18), R(r + 0.40, h + 0.14), R(r * 0.55, h + r * 0.50), R(0.18, h + r * 0.92 + 0.15)]
        rm_ = 5 if tin else 2
        for rings, mi in ((walls, m), ([R(r * 0.9, h - 0.02), roof[0]], rm_), (roof, rm_)):
            for P, Q in zip(rings, rings[1:]):
                for i in range(n):
                    M.f([P[i], P[(i + 1) % n], Q[(i + 1) % n], Q[i]], mi)
        M.f(roof[-1], 4)
        a0 = rnd.uniform(0, 360)
        for da, w, b, t, mi in ((0, 0.5, 0.0, 1.9, 3), (80, 0.28, 2.6, 3.4, 3), (-110, 0.28, 2.6, 3.4, 3), (150, 0.25, 1.0, 1.7, 3)):
            if b + 0.4 > h - z1:
                continue
            d = pol(1, a0 + da)
            s = V((-d.y, d.x, 0))
            c = V((x, y, z1)) + d * (r * 1.02 + 0.02)
            M.f([c + s * q + V((0, 0, k)) for q, k in ((-w, b), (w, b), (w, t), (-w, t))], mi)
    pf.mesh_obj("town_round_houses", M.bm, mats)["pf_ground"] = True


def figure(M, p, facing, h=1.65, kind=0, seat=False):
    """A person in a white cotton shawl, simply shaped at true size. kind 1: a priest with a white head cloth and a staff,
    kind 2: with a ceremonial umbrella."""
    k = h / 1.65
    d = pol(1, facing)
    side = V((-d.y, d.x, 0))

    def ring(z, rx, ry, off=0.0):
        return [p + d * (off + ry * math.sin(2 * math.pi * i / 8) * k) + side * (rx * math.cos(2 * math.pi * i / 8) * k) + V((0, 0, z * k)) for i in range(8)]

    def loft_(rings, m):
        for A, B in zip(rings, rings[1:]):
            for i in range(8):
                M.f([A[i], A[(i + 1) % 8], B[(i + 1) % 8], B[i]], m, True)
    drop = 0.62 if seat else 0.0
    body = rnd.choice((0, 0, 0, 5)) if kind == 0 else (4 if kind == 2 else 0)
    if seat:
        loft_([ring(0.02, 0.34, 0.36, 0.08), ring(0.28, 0.30, 0.30, 0.06), ring(0.55, 0.22, 0.17)], 0)
    loft_([ring(0.55 - drop if seat else 0.02, 0.25, 0.20), ring(0.50 - drop if seat else 0.42, 0.20, 0.15), ring(0.95 - drop, 0.18, 0.13), ring(1.22 - drop, 0.235, 0.15), ring(1.42 - drop, 0.22, 0.125), ring(1.47 - drop, 0.07, 0.07)], body)
    loft_([ring(0.78 - drop if not seat else 0.4, 0.25, 0.17), ring(1.12 - drop, 0.29, 0.19), ring(1.36 - drop, 0.30, 0.17), ring(1.47 - drop, 0.13, 0.12)], 0)      # the shawl
    if kind == 0 and rnd.random() < 0.6:                                              # its folded edge and woven border
        loft_([ring(0.80 - drop if not seat else 0.42, 0.258, 0.178), ring(0.86 - drop if not seat else 0.48, 0.262, 0.182)], 5)
    loft_([ring(1.44 - drop, 0.05, 0.05), ring(1.52 - drop, 0.095, 0.10), ring(1.61 - drop, 0.085, 0.09), ring(1.64 - drop, 0.02, 0.02)], 1)
    loft_([ring(1.44 - drop, 0.135, 0.13, -0.035), ring(1.55 - drop, 0.112, 0.10, -0.05), ring(1.66 - drop, 0.09, 0.09, -0.03), ring(1.695 - drop, 0.015, 0.015)], 0 if kind != 2 else 2)
    if kind >= 1:
        s = p + side * 0.31 * k + d * 0.12
        prism(M.bm, s, s + V((0, 0, (1.95 if kind == 1 else 2.15) * k)), 0.017, 0.017, 5, 3, False)
        if kind == 1:
            prism(M.bm, s + V((0, 0, 1.95 * k)) - side * 0.09, s + V((0, 0, 1.95 * k)) + side * 0.09, 0.018, 0.018, 5, 3, False)
        else:
            top = s + V((0, 0, 2.15 * k))
            edge = [top + pol(0.62, 45 * i, -0.24) for i in range(8)]
            for i in range(8):
                M.f([edge[i], edge[(i + 1) % 8], top + V((0, 0, 0.06))], 6 if i % 2 else 2)


def people(P_):
    M = Mesh()
    mats = [mat("pp_cotton", (0.70, 0.58, 0.38), 0.95), mat("pp_skin", (0.085, 0.040, 0.022), 0.7), mat("pp_priest_red", (0.30, 0.015, 0.02), 0.8),
            mat("pp_staff", (0.20, 0.12, 0.035), 0.5, 0.4), mat("pp_robe_dark", (0.018, 0.016, 0.02), 0.85), mat("pp_cotton_cream", (0.58, 0.44, 0.24), 0.95), mat("pp_brocade", (0.55, 0.33, 0.04), 0.6)]
    placed = []

    def put(x, y, z, facing, **k):
        if any(math.hypot(x - a, y - b) < 0.62 for a, b, c in placed):
            return
        placed.append((x, y, z))
        figure(M, V((x, y, z)), facing, rnd.uniform(1.55, 1.75), **k)

    def group(u, v, n, spread, z, look_, frame_=True, seat=0.35):
        for i in range(n * 3):
            if n <= 0:
                break
            x, y = to_world(u + rnd.gauss(0, spread), v + rnd.gauss(0, spread)) if frame_ else (u + rnd.gauss(0, spread), v + rnd.gauss(0, spread))
            ok = any(inside(q, x, y) for q, f in (P_["court1"], P_["court2"])) if z < -5 else True
            dx, dy = x - C[0], y - C[1]
            cu, cv = dx * math.cos(math.radians(TURN)) + dy * math.sin(math.radians(TURN)), -dx * math.sin(math.radians(TURN)) + dy * math.cos(math.radians(TURN))
            if abs(cu) < LX + 1.1 and abs(cv) < LY + 1.1 or abs(cu) < LX + 2.5 and abs(cv) < 1.7 or abs(cu) < 1.7 and abs(cv) < LY + 2.5:
                ok = False                                          # not inside the plinth or the steps
            if -63.5 < x < -44 and -12.5 < y < 4 or x < -72.4 and y > -15:
                ok = False                                          # nor inside a church of the other court
            m = len(placed)
            if not ok:
                continue
            put(x, y, z, math.degrees(math.atan2(look_[1] - y, look_[0] - x)) + rnd.uniform(-35, 35), seat=rnd.random() < seat, kind=0)
            n -= len(placed) - m
    zf = F1 + 0.06
    group(-19.4, -0.5, 12, 1.2, zf, C)              # before the west door
    group(-14, -15.0, 9, 1.1, zf, C)
    group(1.0, -15.3, 8, 1.4, zf, C)
    group(19.4, 3.0, 6, 1.0, zf, C)
    group(-5, 15.2, 7, 1.3, zf, C)
    group(-70.0, -1.0, 9, 1.2, F2 + 0.06, (-80, -2), False)
    group(-42.0, -10.0, 10, 1.8, F2 + 0.06, (-54, -4), False)
    group(-55.0, -18.5, 9, 1.7, F2 + 0.06, (-54, -4), False)
    group(-55.0, 6.0, 8, 1.6, F2 + 0.06, (-56, 12), False)
    # priests, on the ground before the doors
    for u, v, k in ((-19.2, 1.4, 1), (-19.6, -2.2, 2), (1.6, -14.0, 1)):
        x, y = to_world(u, v)
        put(x, y, zf, 180 if u < -10 else 270, kind=k)
    put(-70.3, -3.0, F2 + 0.06, 0, kind=2)
    put(-45.0, -8.5, F2 + 0.06, 180, kind=1)
    # on the steps to the west door
    for s in (-0.8, 0.5):
        x, y = to_world(-LX - 1.0, s)
        put(x, y, PB - 0.22, TURN, kind=0)
    # on the rock above, and on the ways in
    real = real_ground()
    for x, y in ((-31, -24), (-29.5, -25), (-28, -23.5), (-2, -24), (0.5, -24.8), (9, -23), (28, 12), (29, 10.5), (-34, 19), (-35.4, 18), (-24, -29), (-66, -30), (-22, 26), (33, -15), (34.2, -13.6)):
        if any(inside(q, x, y) for q, f in P_.values()):
            continue
        put(x, y, surface(x, y, real), math.degrees(math.atan2(-y, -x - 10)), kind=0, seat=rnd.random() < 0.15)
    for name in ("east", "south_west", "north"):
        pts, w = TRENCH[name]
        poly, floor = P_[name]
        for t in (0.15, 0.4, 0.47, 0.75):
            i = min(int(t * (len(pts) - 1)), len(pts) - 2)
            a = t * (len(pts) - 1) - i
            x, y = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * a, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * a
            put(x, y, floor(x, y) + 0.12, math.degrees(math.atan2(pts[i][1] - y - 0.01, pts[i][0] - x)), kind=0)
    MEASURES.update(figures=len(placed))
    pf.mesh_obj("pp_pilgrims", M.bm, mats)["pf_ground"] = True


def lamps():
    """Warm light in the courtyards, as on the nights of the great feasts."""
    for u, v in ((-19.5, -9), (-19.5, 0), (-19.5, 9), (-9, -14.6), (3, -14.6), (14, -14.6), (-9, 14.6), (5, 14.6), (19.4, -6), (19.4, 7), (-20, -15), (20, 14)):
        x, y = to_world(u, v)
        pf.glow(x, y, F1 + 3.0, 3.0, 2.0)
    for x, y in ((-70, -2), (-66, -16), (-54, -16), (-40, -12), (-34, 3), (-44, 8), (-58, 8)):
        pf.glow(x, y, F2 + 3.0, 3.0, 2.0)


def trees():
    """Junipers and olives on the rim and the slopes round the courtyards (the engine's map trees stay clear of the site)."""
    real = real_ground()
    mats = [mat("tree_trunk", (0.10, 0.065, 0.04), 0.9), mat("tree_juniper", (0.028, 0.062, 0.028), 0.9), mat("tree_olive", (0.095, 0.125, 0.060), 0.9), mat("tree_olive_pale", (0.16, 0.18, 0.09), 0.9)]
    M = Mesh()
    x0, y0, x1, y1 = BOX
    P_ = pits(real)
    taken = []
    for _ in range(900):
        x, y = rnd.uniform(x0 + 3, x1 - 3), rnd.uniform(y0 + 3, y1 - 3)
        if len(taken) > 70:
            break
        if (-100 < x < 30 and -33 < y < 28) or (-40 < x < -20 and -40 < y < -18):
            continue                                                     # keeps the open rim and the camera's ground clear
        if any(inside(q, x + dx, y + dy) for q, f in P_.values() for dx, dy in ((0, 0), (4, 0), (-4, 0), (0, 4), (0, -4))):
            continue
        if any(math.hypot(x - a, y - b) < 4.5 for a, b in taken):
            continue
        taken.append((x, y))
        z = surface(x, y, real) - 0.2
        juniper = rnd.random() < 0.45
        h = rnd.uniform(5.5, 10.0) if juniper else rnd.uniform(3.5, 6.5)
        prism(M.bm, (x, y, z), (x, y, z + h * 0.55), h * 0.035, h * 0.018, 6, 0, False)
        n = 300 if juniper else 340
        for i in range(n):                                               # many small leaf sprays: a ragged crown, never a smooth blob
            t = rnd.random()
            a = rnd.uniform(0, 360)
            if juniper:
                zz = z + h * (0.22 + 0.78 * t)
                rr = h * 0.23 * (1 - t) ** 0.6 * rnd.uniform(0.35, 1.1) + 0.12
                c = V((x, y, zz)) + pol(rr, a)
                m = 1
            else:
                q = V((rnd.gauss(0, 0.42), rnd.gauss(0, 0.42), rnd.gauss(0, 0.28)))
                if q.length > 1:
                    q.normalize()
                c = V((x, y, z + h * 0.72)) + q * h * 0.46
                m = 2 if rnd.random() < 0.7 else 3
            s = rnd.uniform(0.2, 0.45)
            e1 = V((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.6))).normalized() * s
            e2 = e1.orthogonal().normalized() * s * 0.8
            M.f([c - e1, c + e2, c + e1, c - e2 * 0.4], m)
    pf.mesh_obj("rim_trees", M.bm, mats)["pf_ground"] = True


def build(mp):
    tm, rm = materials()
    real = real_ground()
    P_ = pits(real)
    gmat = cut_engine_ground()
    gmat2 = gmat.copy()
    gmat2.name = "ground_relief"
    medhane(tm)
    maryam(tm)
    golgotha(tm)
    chapels(tm)
    lips = []
    for name, (poly, floor) in P_.items():
        lips.append(pit_walls(name, poly, floor, real, rm))
        floor_mesh(name, poly, floor, rm)
    for name in ("south_west", "east", "north"):
        trench_steps(name, real, rm)
    apron(rm, real, lips, gmat2, P_)
    dressing(rm, real, lips, P_)
    wall_holes(rm)
    pool(rm)
    shelters()
    houses()
    trees()
    people(P_)
    lamps()
    return {"height": 11.5, "measures": MEASURES}
