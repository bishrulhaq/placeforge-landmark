"""Bete Giyorgis, the Church of Saint George at Lalibela: one block in the shape of a cross, cut down into red volcanic
tuff. The roof is at ground level (z = 0) and the floor of the pit is 12 m lower. Modelled from Wikimedia Commons and
Openverse photos (see CREDITS.md); the plan of the cross, the pit and the way in follow OpenStreetMap.

Church frame: u to the east, v to the north, turned 9.5 degrees (prep.py). West is the side of the main door."""
import bmesh, bpy, json, math, os, random, sys
from mathutils import Vector as V, noise, geometry
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *
from prep import BEAR, FLOOR, HALF, PIT, TRENCH, to_local, to_world, rim, inside, sampler, smooth

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP_OUT = [(0.0, 0.0, 34.0), (to_world(-12, -20)[0], to_world(-12, -20)[1], 13.0), (to_world(2, -29)[0], to_world(2, -29)[1], 8.0)]
A, W = 6.1, 2.67                 # half the span of the cross and half the width of an arm (OpenStreetMap outline)
PL = -10.25                      # top of the platform: three steps over a one metre rock base
rnd = random.Random(11)
MEASURES = {}


def nz(p, f, o=0.0):
    return noise.noise(V((p[0] * f + o, p[1] * f + o * 1.7, p[2] * f - o)))


def wob(p, k):
    """A small push, the same for the same point: hand-cut stone is never straight."""
    return V((nz(p, 0.9, 3.1), nz(p, 0.9, 11.7), nz(p, 0.9, 23.3) * 0.4)) * k + V((nz(p, 3.3, 5.0), nz(p, 3.3, 9.0), 0)) * k * 0.45


class Mesh:
    """A bmesh with one vertex per place, so neighbouring pieces share their edges and nothing cracks."""

    def __init__(self):
        self.bm, self.vs = bmesh.new(), {}

    def v(self, p):
        k = (round(p[0] * 2000), round(p[1] * 2000), round(p[2] * 2000))
        if k not in self.vs:
            self.vs[k] = self.bm.verts.new(p)
        return self.vs[k]

    def f(self, pts, m, sm=False):
        vs = []
        for p in pts:
            q = self.v(p)
            if q not in vs:
                vs.append(q)
        if len(vs) < 3:
            return
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return
        f.material_index, f.smooth = m, sm


# ---------------------------------------------------------------- materials
def materials():
    r = lambda n, l, d, **k: pf.rock_mat(n, l, d, **k)
    # the church's own stone is drawn on the page by the "plaster" pattern (place.json web.patterns): broad soft patches and rain
    # streaks, which suit a smooth hand-cut face better than the broken blocks of the rock material
    skins = (("cg_wall_low", (0.31, 0.105, 0.064)), ("cg_wall_mid", (0.32, 0.112, 0.065)), ("cg_wall_top", (0.27, 0.112, 0.068)),
             ("cg_ledge", (0.31, 0.170, 0.080)), ("cg_step", (0.30, 0.112, 0.068)), ("cg_step_riser", (0.235, 0.088, 0.055)),
             ("cg_recess", (0.16, 0.068, 0.046)))
    tuff = [mat(n, c, 0.95) for n, c in skins] + [
            r("cg_roofstone", (0.27, 0.205, 0.16), (0.14, 0.105, 0.085), strata=0.0, stains=0.25, scale=0.12, moss=(0.30, 0.19, 0.060), moss_at=(0.8, 1.1))]
    rock = [r("cg_wall", (0.255, 0.112, 0.068), (0.165, 0.074, 0.048), strata=0.22, stains=0.35, scale=0.55, moss=(0.25, 0.125, 0.052), moss_at=(0.55, 0.95)),
            r("cg_wall_dark", (0.19, 0.088, 0.056), (0.085, 0.043, 0.031), strata=0.25, stains=0.55, scale=0.3, moss=(0.24, 0.12, 0.025), moss_at=(0.5, 0.85)),
            r("cg_wall_lichen", (0.34, 0.155, 0.052), (0.17, 0.076, 0.034), strata=0.2, stains=0.4, scale=0.16, moss=(0.42, 0.18, 0.02)),
            r("cg_floor", (0.36, 0.145, 0.085), (0.28, 0.108, 0.064), strata=0.0, stains=0.0, scale=0.8),
            r("cg_apron", (0.33, 0.150, 0.090), (0.13, 0.062, 0.042), strata=0.15, stains=0.2, scale=0.30, moss=(0.29, 0.140, 0.085), moss_at=(0.7, 0.95))]
    dark = mat("cg_dark", (0.012, 0.008, 0.006), 0.95)
    rock += [dark, r("cg_apron_dark", (0.25, 0.120, 0.078), (0.12, 0.062, 0.046), strata=0.1, stains=0.2, scale=0.3, moss=(0.22, 0.110, 0.072), moss_at=(0.7, 0.95)),
             r("cg_apron_pale", (0.40, 0.205, 0.130), (0.22, 0.108, 0.070), strata=0.1, stains=0.2, scale=0.6, moss=(0.35, 0.180, 0.110), moss_at=(0.7, 0.95))]
    glow = mat("cg_doorlight", (0.012, 0.008, 0.006), 0.95, glow=(1.0, 0.55, 0.2), k=0.9)
    winlight = mat("cg_windowlight", (0.012, 0.008, 0.006), 0.95, glow=(1.0, 0.6, 0.25), k=0.5)
    shade = r("cg_roofshade", (0.115, 0.080, 0.062), (0.055, 0.040, 0.032), strata=0.0, stains=0.3, scale=0.15, moss=(0.10, 0.085, 0.040), moss_at=(0.7, 0.95))
    grey = mat("cg_lichen_grey", (0.235, 0.135, 0.090), 0.95)
    tread = mat("cg_step_tread", (0.36, 0.185, 0.105), 0.95)
    return tuff + [dark, glow, winlight, shade, grey, tread], rock


RED, PALE, BROWN, LEDGE, STEP, RISER, STREAK, ROOF, DARK, DOORLIT, WINLIT, SHADE, GREY, TREAD = range(14)
WALL, WDARK, WLICH, PFLOOR, APRON, RDARK, ADARK, APALE = range(8)


def skin(p, n=None):
    """The stone of the church at a height. The joins between the three lie behind the two upper mouldings."""
    t = p[2] - PL
    return RED if t < 4.55 else PALE if t < 8.76 else BROWN


# ---------------------------------------------------------------- the church
def faces12():
    """The twelve wall faces: (start, end) in (u, v), going round so that the outside is on the right."""
    P = [(W, -A), (W, -W), (A, -W), (A, W), (W, W), (W, A), (-W, A), (-W, W), (-A, W), (-A, -W), (-W, -W), (-W, -A)]
    return [(V((*P[i], 0)), V((*P[(i + 1) % 12], 0))) for i in range(12)]


def cross(d, z, seg=0.45, k=0.012):
    """A ring of points round the cross, d metres outside the walls (negative: inside)."""
    a, w = A + d, W + d
    P = [(w, -a), (w, -w), (a, -w), (a, w), (w, w), (w, a), (-w, a), (-w, w), (-a, w), (-a, -w), (-w, -w), (-w, -a)]
    out = []
    for i in range(12):
        p, q = V((*P[i], z)), V((*P[(i + 1) % 12], z))
        n = 30 if i % 3 == 2 else 20
        for j in range(n):
            r = p.lerp(q, j / n)
            out.append(r + wob(r, k))
    return out


def ring(M, rings, mats, cap=False, sm=False):
    """Join cross rings (same count). mats: one index or a function(point) for each strip."""
    for R, S, m in zip(rings, rings[1:], mats):
        for i in range(len(R)):
            j = (i + 1) % len(R)
            q = [R[i], R[j], S[j], S[i]]
            M.f(q, m(sum(q, V()) / 4) if callable(m) else m, sm)
    if cap:
        M.f(rings[-1], mats[-1](rings[-1][0]) if callable(mats[-1]) else mats[-1])


def grid(lo, hi, must, step):
    """Cut lines from lo to hi, about `step` apart, with every number of `must` among them."""
    m = sorted({round(x, 3) for x in [lo, hi] + [x for x in must if lo < x < hi]})
    out = [m[0]]
    for a, b in zip(m, m[1:]):
        n = max(1, int(round((b - a) / step)))
        out += [a + (b - a) * i / n for i in range(1, n + 1)]
    return out


def face_wall(M, p, q, holes):
    """One wall face from the platform to the roof, in small cells that each take their own stone. holes: (s0, s1, z0, z1)
    measured along the face from its middle and up from the platform."""
    d = (q - p).normalized()
    n = V((d.y, -d.x, 0))
    mid, half = (p + q) / 2, (q - p).length / 2
    S = grid(-half, half, [h[0] for h in holes] + [h[1] for h in holes], 0.175)
    Z = grid(0.0, 9.95, [1.5, 3.3, 6.6, 8.05] + [h[2] for h in holes] + [h[3] for h in holes], 0.175)
    fixed_s = {round(x, 3) for h in holes for x in h[:2]} | {round(-half, 3), round(half, 3)}
    fixed_z = {round(x, 3) for h in holes for x in h[2:]} | {0.0, 9.95}

    def at(s, z):
        r = mid + d * s + V((0, 0, PL + z))
        js = 0.0 if round(s, 3) in fixed_s else nz(r, 6.1, 4.0) * 0.085
        jz = 0.0 if round(z, 3) in fixed_z else nz(r, 5.3, 19.0) * 0.085
        r = r + d * js + V((0, 0, jz))
        return r + wob(r, 0.022)
    for i in range(len(S) - 1):
        for j in range(len(Z) - 1):
            cs, cz = (S[i] + S[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2
            if any(h[0] < cs < h[1] and h[2] < cz < h[3] for h in holes):
                continue
            quad = [at(S[i], Z[j]), at(S[i + 1], Z[j]), at(S[i + 1], Z[j + 1]), at(S[i], Z[j + 1])]
            two = (quad[:3], [quad[0], quad[2], quad[3]]) if (i + j) % 2 else ([quad[0], quad[1], quad[3]], quad[1:])
            for tri in two:
                M.f(tri, skin(sum(tri, V()) / 3, n))
    edges = {}
    for h in holes:
        si = [s for s in S if h[0] - 1e-3 <= s <= h[1] + 1e-3]
        zi = [z for z in Z if h[2] - 1e-3 <= z <= h[3] + 1e-3]
        loop = [at(s, h[2]) for s in si] + [at(h[1], z) for z in zi[1:]] + [at(s, h[3]) for s in si[::-1][1:]] + [at(h[0], z) for z in zi[::-1][1:-1]]
        edges[h] = loop
    return mid, d, n, at, edges


def block(M, o, d, n, s0, s1, z0, z1, out0, out1, m=None):
    """A box on a wall: s along it, z over the platform, from out0 to out1 metres off the wall face. Edges a little rounded."""
    c = lambda s, z, t: o + d * s + V((0, 0, PL + z)) + n * t + wob(o + d * s + V((0, 0, PL + z)), 0.014)
    b = min(0.045, (s1 - s0) / 4, (z1 - z0) / 4)
    back = [c(s, z, out0) for s, z in ((s0, z0), (s1, z0), (s1, z1), (s0, z1))]
    mid = [c(s, z, out1 - b) for s, z in ((s0, z0), (s1, z0), (s1, z1), (s0, z1))]
    front = [c(s, z, out1) for s, z in ((s0 + b, z0 + b), (s1 - b, z0 + b), (s1 - b, z1 - b), (s0 + b, z1 - b))]
    for R, T in ((back, mid), (mid, front)):
        for i in range(4):
            j = (i + 1) % 4
            q = [R[i], R[j], T[j], T[i]]
            M.f(q, skin(sum(q, V()) / 4, n) if m is None else m)
    M.f(front, skin(sum(front, V()) / 4, n) if m is None else m)


def reveal(M, loop, n, depth, m):
    """The sides of an opening, from its edge on the wall back into the stone."""
    back = [p - n * depth for p in loop]
    for i in range(len(loop)):
        j = (i + 1) % len(loop)
        M.f([loop[j], loop[i], back[i], back[j]], m)
    return back


def ogee(hw, z0, spring, apex, k=9):
    """The outline of a pointed S-curved arch, from the sill's left end round to its right end."""
    rise = apex - spring
    left = []
    for i in range(k + 1):
        t = i / k
        # out at the spring in a round shoulder, then curving back up into a point
        x = -hw * (1 - t) ** 0.6 * (1 + 0.22 * math.sin(math.pi * t) * (1 - t)) if i else -hw
        x = -hw * math.cos(t * math.pi / 2) ** 0.8 if t < 0.65 else -hw * math.cos(0.65 * math.pi / 2) ** 0.8 * ((1 - t) / 0.35) ** 1.7
        z = spring + rise * (0.62 * math.sin(t * math.pi / 2 / 0.65) if t < 0.65 else 0.62 + 0.38 * ((t - 0.65) / 0.35))
        left.append((x, z))
    right = [(-x, z) for x, z in left[::-1][1:]]
    return [(-hw, z0)] + left + right + [(hw, z0)]


def tube(M, pts, r, m, o, d, n, lift=0.0):
    """A carved rib lying on the wall, along (s, z) points."""
    P = [o + d * s + V((0, 0, PL + z)) + n * lift for s, z in pts]
    sect = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = t.cross(n).normalized()
        p = p + wob(p, 0.012)
        sect.append([p + u * r, p + u * r * 0.55 + n * r * 1.1, p - u * r * 0.55 + n * r * 1.1, p - u * r])
    for a, b in zip(sect, sect[1:]):
        for i in range(3):
            q = [a[i], a[i + 1], b[i + 1], b[i]]
            M.f(q, m(sum(q, V()) / 4) if callable(m) else m, True)
    for s in (sect[0], sect[-1]):
        M.f(s, DARK if m == DARK else m(s[0]) if callable(m) else m)


def upper_window(M, o, d, n, loop, h):
    """An open window with an ogee head, its moulded frame and the curling leaves over it."""
    s0, s1, z0, z1 = h
    hw, spring, apex = 0.34, 7.38, 7.93
    arch = ogee(hw, 6.72, spring, apex)
    P = lambda s, z, t=0.0: o + d * s + V((0, 0, PL + z)) + n * t
    inner = [P(s, z) for s, z in arch]
    inner = [p + wob(p, 0.022) for p in inner]
    # the wall between the square cut and the arch: a fan from each point of the cut to the nearest points of the arch
    cen = V((0, 7.35))
    ang = lambda s, z: math.atan2(z - cen.y, s - cen.x)
    rel = lambda p: ((p - o).dot(d), p.z - PL)
    outer = sorted(loop, key=lambda p: ang(*rel(p)))
    inn = sorted(inner, key=lambda p: ang(*rel(p)))
    i = j = 0
    na, nb = len(outer), len(inn)
    while i < na or j < nb:
        a, b = outer[i % na], inn[j % nb]
        ta = ang(*rel(outer[(i + 1) % na])) + (2 * math.pi if i + 1 >= na else 0) if i < na else 99
        tb = ang(*rel(inn[(j + 1) % nb])) + (2 * math.pi if j + 1 >= nb else 0) if j < nb else 99
        if ta <= tb:
            q = [a, outer[(i + 1) % na], b]
            i += 1
        else:
            q = [a, inn[(j + 1) % nb], b]
            j += 1
        c = sum(q, V()) / 3
        M.f(q, skin(c, n))
    back = reveal(M, inner, n, 0.55, STREAK)
    M.f(back[::-1], WINLIT)
    frame = lambda c: skin(c + V((0, 0, 0.9)), n)
    out = lambda k, lift: [(s * (hw + k) / hw, z if z <= 6.72 else z + k * (0.4 + 0.6 * (z - 6.72) / (apex - 6.72))) for s, z in arch]
    tube(M, out(0.07, 0), 0.045, frame, o, d, n, 0.015)
    tube(M, out(0.2, 0), 0.04, frame, o, d, n, 0.01)
    for sg in (-1, 1):
        for z in (6.72, spring):                                        # the little arms that make a cross of the frame
            block(M, o, d, n, sg * 0.36 - 0.2 if sg < 0 else 0.36, -0.36 if sg < 0 else 0.56, z - 0.06, z + 0.06, 0.0, 0.08)
        curl = [(sg * 0.02, apex + 0.22), (sg * 0.16, apex + 0.36), (sg * 0.34, apex + 0.24), (sg * 0.52, apex + 0.08), (sg * 0.68, apex + 0.12),
                (sg * 0.72, apex + 0.24), (sg * 0.63, apex + 0.30), (sg * 0.55, apex + 0.22)]
        tube(M, curl, 0.04, frame, o, d, n, 0.015)
        tube(M, [(sg * 0.10, apex + 0.30), (sg * 0.20, apex + 0.47), (sg * 0.33, apex + 0.44), (sg * 0.30, apex + 0.36)], 0.032, frame, o, d, n, 0.015)
    tube(M, [(0.0, apex + 0.16), (0.0, apex + 0.52)], 0.035, frame, o, d, n, 0.015)


def blind_window(M, o, d, n, loop):
    """A lower window that never opened: a sunk panel, a sill and a head beam with the square beam ends of Aksum."""
    back = reveal(M, loop, n, 0.20, lambda c: 0) if False else [p - n * 0.2 for p in loop]
    for i in range(len(loop)):
        j = (i + 1) % len(loop)
        q = [loop[j], loop[i], back[i], back[j]]
        M.f(q, skin(q[0], n))
    M.f(back[::-1], RED)
    for s in (-0.52, -0.05, 0.42):
        block(M, o, d, n, s, s + 0.10, 1.66, 2.84, -0.23, -0.08)
    block(M, o, d, n, -0.52, 0.52, 2.86, 2.98, -0.23, -0.07)
    for z in (1.34, 3.24):
        block(M, o, d, n, -0.86, 0.86, z, z + 0.18, -0.02, 0.09)
        for s in (-0.78, 0.53):
            block(M, o, d, n, s, s + 0.25, z - 0.03, z + 0.24, 0.0, 0.25)


def doorway(M, o, d, n, loop):
    back = reveal(M, loop, n, 0.22, BROWN)
    P = lambda s, z, t: o + d * s + V((0, 0, PL + z)) + n * t
    M.f([P(-0.62, 0.0, -0.22), P(0.62, 0.0, -0.22), P(0.62, 3.0, -0.22), P(-0.62, 3.0, -0.22)], DOORLIT)
    for s0, s1 in ((-0.62, -0.40), (0.40, 0.62)):
        block(M, o, d, n, s0, s1, 0.0, 2.75, -0.22, -0.07, RED)
    block(M, o, d, n, -0.62, 0.62, 2.62, 3.0, -0.22, -0.05, BROWN)
    block(M, o, d, n, -0.82, 0.82, 3.0, 3.2, -0.02, 0.09)
    for s in (-0.80, 0.55):
        block(M, o, d, n, s, s + 0.25, 2.86, 3.12, 0.0, 0.26)
        block(M, o, d, n, s, s + 0.25, 0.0, 0.3, 0.0, 0.22)


def porch(M, o, d, n):
    """The main door on the west arm: a deep frame of stone standing out from the wall, in three steps."""
    for k, (hw, top, out) in enumerate(((1.75, 4.05, 0.55), (1.42, 3.62, 0.40), (1.14, 3.32, 0.26))):
        inner = (1.42, 1.14, 0.86)[k]
        for sg in (-1, 1):
            block(M, o, d, n, min(sg * inner, sg * hw), max(sg * inner, sg * hw), 0.0, top, -0.02, out)
        block(M, o, d, n, -inner, inner, (3.62, 3.32, 3.05)[k], top, -0.02, out)
    block(M, o, d, n, -1.86, 1.86, 4.05, 4.4, -0.02, 0.66, BROWN)
    M.f([o + d * s + V((0, 0, PL + z)) + n * 0.03 for s, z in ((-0.55, 0), (0.55, 0), (0.55, 2.55), (-0.55, 2.55))], DOORLIT)
    for s0, s1 in ((-0.86, -0.55), (0.55, 0.86)):
        block(M, o, d, n, s0, s1, 0.0, 2.75, -0.02, 0.15, PALE)
        block(M, o, d, n, s0 - 0.02, s1 + 0.02, 2.40, 2.75, 0.0, 0.3, BROWN)
        block(M, o, d, n, s0 - 0.02, s1 + 0.02, 0.0, 0.32, 0.0, 0.3, BROWN)
    block(M, o, d, n, -0.86, 0.86, 2.75, 3.05, -0.02, 0.18, RED)


def church(tm):
    M = Mesh()
    for k, (p, q) in enumerate(faces12()):
        d = (q - p).normalized()
        n = V((d.y, -d.x, 0))
        end = abs((q - p).length - 2 * W) < 0.1
        west_end = end and n.x < -0.9
        door = not end and n.x < -0.9                                   # the west sides of the north and south arms
        up = (-0.75, 0.75, 6.6, 8.05)
        low = (-0.62, 0.62, 0.0, 3.0) if door else (-0.65, 0.65, 1.5, 3.3)
        holes = [up] if west_end else [up, low]
        mid, d, n, at, loops = face_wall(M, p, q, holes)
        upper_window(M, mid, d, n, loops[up], up)
        if west_end:
            porch(M, mid, d, n)
        elif door:
            doorway(M, mid, d, n, loops[low])
        else:
            blind_window(M, mid, d, n, loops[low])
    # the ledges of the bands carry the brightest lichen; higher ones more than lower ones
    band = LEDGE
    for h, t, out in ((4.40, 0.30, 0.17), (6.22, 0.30, 0.17), (8.62, 0.28, 0.16)):
        z = PL + h
        ring(M, [cross(0.0, z - 0.04), cross(out * 0.6, z + 0.02), cross(out * 0.6, z + t * 0.3), cross(out, z + t * 0.36), cross(out, z + t * 0.82), cross(out * 0.45, z + t), cross(0.0, z + t)], [band] * 6)
    for h in (9.22, 9.36, 9.50):                                        # the three fine lines under the cornice
        ring(M, [cross(0.0, PL + h - 0.01), cross(0.05, PL + h + 0.015), cross(0.05, PL + h + 0.055), cross(0.0, PL + h + 0.075)], [band] * 3)
    # roof: a thick lip, then three crosses one inside the other, the top of the highest at ground level
    lip = lambda c: ROOF
    ring(M, [cross(0.0, PL + 9.95, k=0.02), cross(0.15, -0.30, k=0.03), cross(0.17, -0.06, k=0.035), cross(0.08, 0.0, k=0.03)], [band, band, lip])
    rings = [(0.08, 0.0), (-0.46, 0.0), (-0.49, -0.28), (-0.90, -0.28), (-0.93, -0.01), (-1.40, -0.01), (-1.43, -0.28), (-1.84, -0.28), (-1.87, -0.01)]
    top = lambda c: ROOF
    ring(M, [cross(d_, z, k=0.016) for d_, z in rings], [top, SHADE, SHADE, SHADE, top, SHADE, SHADE, SHADE])
    M.f(cross(-1.87, -0.01, k=0.016), ROOF)
    for a in (0, 90, 180, 270):                                         # stone spouts that throw the rain off the roof
        dv = pol(1, a)
        t = V((-dv.y, dv.x, 0))
        p0, p1 = dv * (A + 0.05) + t * 0.9 + V((0, 0, -0.62)), dv * (A + 0.55) + t * 0.9 + V((0, 0, -0.72))
        prism(M.bm, p0, p1, 0.11, 0.08, 8, BROWN, True, True)
    # platform: three steps round the cross over a rock base
    R = [cross(2.02, FLOOR - 0.1, k=0.05), cross(1.94, FLOOR + 0.94, k=0.035), cross(1.48, FLOOR + 0.96), cross(1.46, FLOOR + 1.22), cross(1.00, FLOOR + 1.22),
         cross(0.98, FLOOR + 1.48), cross(0.52, FLOOR + 1.48), cross(0.50, PL), cross(-0.1, PL)]
    ring(M, R, [STEP, STEP, RISER, STEP, RISER, STEP, RISER, STEP])
    for a, off in ((200, 1.6), (245, -1.4), (160, -1.2), (300, 1.0), (20, 0.8), (110, -0.9)):      # small hollows in the base
        dv = pol(1, a)
        face = V((1 if dv.x > 0 else -1, 0, 0)) if abs(dv.x) > abs(dv.y) else V((0, 1 if dv.y > 0 else -1, 0))
        t = V((-face.y, face.x, 0))
        c = face * (A + 1.99) + t * off * 1.1
        M.f([c + t * s + V((0, 0, FLOOR + z)) + face * 0.02 for s, z in ((-0.22, 0.2), (0.22, 0.2), (0.2, 0.68), (-0.2, 0.68))], DARK)
    MEASURES.update(church_height=round(max(v.co.z for v in M.bm.verts) - FLOOR, 2))
    MEASURES.update(cross_span=round(2 * A, 2), arm_width=round(2 * W, 2), upper_windows=12, doors=3, blind_windows=9, roof_crosses=3)
    for f in M.bm.faces:                                                # wall pieces take the stone of their own height
        if f.material_index in (RED, PALE, BROWN):
            f.material_index = skin(f.calc_center_median())
    done("church", M.bm, tm, BEAR)


def steps(tm):
    """The flight up to the west door, and small flights to the two other doors."""
    M = Mesh()

    def slab(u0, u1, v0, v1, z0, z1):
        P = lambda u, v, z: V((u, v, z)) + wob(V((u, v, z)), 0.02)
        b = [P(u0, v0, z0), P(u1, v0, z0), P(u1, v1, z0), P(u0, v1, z0)]
        t = [P(u0, v0, z1), P(u1, v0, z1), P(u1, v1, z1), P(u0, v1, z1)]
        for i in range(4):
            j = (i + 1) % 4
            M.f([b[i], b[j], t[j], t[i]], RISER)
        M.f(t, STEP)
    for i in range(7):                                                  # from the pit floor up to the platform, in front of the porch
        u1 = -(A + 1.55) - 0.36 * i
        slab(u1 - 0.40, u1, -1.7, 1.7, FLOOR - 0.05, PL - 0.25 * (i + 0.5))
    slab(-(A + 1.8), -(A - 0.1), -2.2, 2.2, FLOOR - 0.02, PL - 0.005)
    for v in (-(W + A) / 2, (W + A) / 2):                              # a half-round stone at each side door
        pts = [V((-W - 0.75 * math.sin(math.pi * i / 10), v - 0.95 * math.cos(math.pi * i / 10), 0)) for i in range(11)]
        for a, b in zip(pts, pts[1:]):
            M.f([V((a.x, a.y, PL - 0.05)), V((b.x, b.y, PL - 0.05)), V((b.x, b.y, PL + 0.14)), V((a.x, a.y, PL + 0.14))], STEP)
        M.f([V((p.x, p.y, PL + 0.14)) for p in pts], STEP)
    done("west_steps", M.bm, tm, BEAR)


# ---------------------------------------------------------------- the pit, the way in, and the rock round them
def dense(poly, step, closed=True):
    out = []
    for i in range(len(poly) if closed else len(poly) - 1):
        a, b = V((*poly[i], 0)), V((*poly[(i + 1) % len(poly)], 0))
        n = max(1, int(math.ceil((b - a).length / step)))
        out += [a.lerp(b, j / n) for j in range(n)]
    if not closed:
        out.append(V((*poly[-1], 0)))
    return out


def surface(x, y, real):
    """The rock and soil round the pit (world coordinates)."""
    z = rim(x, y, real(x, y))
    edge = smooth(0.0, 6.0, HALF - max(abs(x), abs(y)))
    p = V((x, y, 0))
    gully = max(0.0, 1.0 - abs(nz((x, y * 0.55, 0), 0.11, 88.0) + 0.12 * nz(p, 0.6, 3.0)) / 0.06)      # the cracks and runnels in the bare rock
    return z + edge * (0.24 * nz(p, 0.23, 3.0) + 0.09 * nz(p, 1.1, 9.0) - 0.22 * gully) * (1.0 - 0.45 * smooth(24, 40, math.hypot(x, y)))


def strip(M, cols, rows, mats, holes=(), out=None):
    """A wall made of columns of points (bottom to top). holes: (col0, col1, row0, row1, depth) recesses."""
    n = len(cols)
    for i in range(n if rows else n - 1):
        j = (i + 1) % n
        for k in range(len(cols[i]) - 1):
            if any(h[0] <= i < h[1] and h[2] <= k < h[3] for h in holes):
                continue
            q = [cols[i][k], cols[j][k], cols[j][k + 1], cols[i][k + 1]]
            for tri in ((q[:3], [q[0], q[2], q[3]]) if (i + k) % 2 else ([q[0], q[1], q[3]], q[1:])):
                M.f(tri, mats(sum(tri, V()) / 3), k >= len(cols[i]) - 2)
    for c0, c1, r0, r1, depth in holes:
        loop = [cols[i % n][r0] for i in range(c0, c1 + 1)] + [cols[c1 % n][k] for k in range(r0 + 1, r1 + 1)] + \
               [cols[i % n][r1] for i in range(c1 - 1, c0 - 1, -1)] + [cols[c0 % n][k] for k in range(r1 - 1, r0, -1)]
        d = out((c0 + c1) // 2 % n)
        back = [p + d * depth for p in loop]
        for a in range(len(loop)):
            b = (a + 1) % len(loop)
            M.f([loop[a], loop[b], back[b], back[a]], WALL)
        M.f(back, RDARK)


def rock_col(c):
    return WALL


def pit(rm, real):
    """The walls of the pit. Returns its lip (world points) for the ground to meet."""
    M = Mesh()
    P = dense(PIT, 0.3)
    n = len(P)

    def outward(i):
        a, b = P[i - 2], P[(i + 2) % n]
        d = (b - a).normalized()
        return V((d.y, -d.x, 0))
    cols, lip = [], []
    for i in range(n):
        o = outward(i)
        x, y = to_world(P[i].x, P[i].y)
        top = surface(x + o.x * 0.5, y + o.y * 0.5, real)
        col = []
        K = 38
        for k in range(K + 1):
            t = k / K
            z = FLOOR + (top - 0.55 - FLOOR) * t
            off = -0.28 * (1 - t) ** 1.5
            p = P[i] + o * off + V((0, 0, z))
            bed = 0.16 * noise.noise(V((i * 0.015, z * 1.25, 0))) + 0.34 * nz(p, 0.34, 4.0) + 0.13 * nz(p, 1.25, 8.0) + 0.065 * nz(p, 3.6, 21.0)
            col.append(p + o * (bed * min(1.0, k / 2.0 + 0.3)))
        base = col[-1]
        for off, z in ((0.10, top - 0.28), (0.28, top - 0.10), (0.52, top - 0.01)):      # the lip, rounded over by feet and rain
            p = P[i] + o * off
            col.append(V((p.x, p.y, z)) + V((o.x, o.y, 0)) * ((base - P[i]).xy.dot(o.xy) * max(0.0, 0.8 - off)))
        qx, qy = to_world(col[-1].x, col[-1].y)
        col[-1].z = surface(qx, qy, real)
        cols.append(col)
        lip.append(V((qx, qy, col[-1].z)))
    # caves and niches cut into the walls, as the photos show them: (u, v) of the place, width, height, sill, depth
    holes = []
    for uv, w, h, z, depth in (((12.0, 7.0), 1.0, 1.9, 0.0, 1.6), ((11.3, 2.0), 0.8, 1.1, 1.4, 1.1), ((4.0, 11.3), 1.3, 1.5, 3.2, 1.4), ((0.5, 11.9), 0.9, 0.9, 4.1, 0.9),
                               ((-6.0, 13.0), 1.6, 2.1, 0.0, 2.0), ((6.0, -10.9), 0.8, 1.4, 0.0, 1.2), ((-13.2, 0.1), 1.5, 2.3, 0.0, 2.6), ((-13.2, 7.5), 0.9, 1.0, 2.3, 1.0)):
        i = min(range(n), key=lambda q: (P[q].xy - V((uv[0], uv[1]))).length)
        c = max(2, int(round(w / 0.3)))
        k0 = max(0, int(round(z / 12.0 * 38)))
        k1 = k0 + max(2, int(round(h / 12.0 * 38)))
        holes.append((i - c // 2, i - c // 2 + c, k0, k1, depth))
    strip(M, cols, True, rock_col, holes, outward)
    done("pit_walls", M.bm, rm, BEAR)
    return lip


def trench(rm, real):
    """The sunken way in: a narrow cutting with leaning walls and steps. Returns its outline at the top (world points)."""
    M = Mesh()
    P = dense(TRENCH, 0.45, False)
    for _ in range(14):
        P = [P[0]] + [(P[i - 1] + P[i] * 2 + P[i + 1]) / 4 for i in range(1, len(P) - 1)] + [P[-1]]
    n = len(P)
    L = [0.0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)

    def side(i):
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        return V((d.y, -d.x, 0))
    top0 = surface(*to_world(P[0].x, P[0].y), real)
    floor = []
    for i in range(n):
        t = L[i] / L[-1]
        z = top0 - 0.15 + (FLOOR + 0.9 - top0) * min(1.0, t * 1.25)
        floor.append(round(z / 0.22) * 0.22)
    walls, outline = [[], []], [[], []]
    for i in range(n):
        s = side(i)
        x, y = to_world(P[i].x, P[i].y)
        here = surface(x, y, real)
        zf = min(floor[i], here - 0.12)
        floor[i] = zf
        for h, sg in enumerate((-1, 1)):
            col = []
            for k in range(13):
                t = k / 12
                off = 0.85 + 0.38 * t + (0.22 * nz(P[i] + V((0, 0, t * 9 + h * 7)), 0.8, 6.0) + 0.10 * nz(P[i] + V((h, 0, t * 9)), 2.6, 1.0)) * (0.4 if k == 0 else 1.0)
                q = P[i] + s * sg * off
                qx, qy = to_world(q.x, q.y)
                z = zf + (surface(qx, qy, real) - zf) * t
                col.append(V((q.x, q.y, z)))
            walls[h].append(col)
            outline[h].append(V((*to_world(col[-1].x, col[-1].y), col[-1].z)))
    for h in (0, 1):
        for i in range(n - 1):
            for k in range(12):
                a, b = walls[h][i], walls[h][i + 1]
                q = [a[k], b[k], b[k + 1], a[k + 1]]
                c = sum(q, V()) / 4
                M.f(q if h else q[::-1], WALL, True)
    for i in range(n - 1):
        a0, a1, b0, b1 = walls[0][i][0], walls[1][i][0], walls[0][i + 1][0], walls[1][i + 1][0]
        ma, mb = V((b0.x, b0.y, a0.z)), V((b1.x, b1.y, a1.z))
        M.f([a0, a1, mb, ma], PFLOOR)
        if abs(b0.z - a0.z) > 0.01:
            M.f([ma, mb, b1, b0], PFLOOR)
    for i in (0, n - 1):                                                # the ends of the cutting, with the tunnel mouth at the far one
        a, b = walls[0][i], walls[1][i]
        for k in range(12):
            M.f([a[k], b[k], b[k + 1], a[k + 1]], WALL)
    d = (P[-1] - P[-2]).normalized()
    s = side(n - 1)
    c = P[-1] - d * 0.03
    zf = floor[-1]
    M.f([c + s * q + V((0, 0, zf + h)) for q, h in ((-0.55, 0), (0.55, 0), (0.55, 1.75), (0.3, 1.95), (-0.3, 1.95), (-0.55, 1.75))], RDARK)
    done("trench", M.bm, rm, BEAR)
    return outline[0] + outline[1][::-1]


def apron(rm, real, lip, cut, gmat):
    """The ground inside the square, with the holes of the pit and the cutting in it: bare rock near the church, then soil."""
    step = 5.0
    square = []
    for k in range(int(2 * HALF / step)):
        square.append((-HALF + k * step, -HALF))
    square += [(HALF, -HALF + k * step) for k in range(int(2 * HALF / step))]
    square += [(HALF - k * step, HALF) for k in range(int(2 * HALF / step))]
    square += [(-HALF, HALF - k * step) for k in range(int(2 * HALF / step))]
    pts, edges, z = [], [], []
    for loop, zz in ((square, [real(x, y) for x, y in square]), ([(p.x, p.y) for p in lip], [p.z for p in lip]), ([(p.x, p.y) for p in cut], [p.z for p in cut])):
        o = len(pts)
        pts += [V((x, y)) for x, y in loop]
        z += zz
        edges += [(o + i, o + (i + 1) % len(loop)) for i in range(len(loop))]
    holes = [[(p.x, p.y) for p in lip], [(p.x, p.y) for p in cut]]
    bad = lambda x, y, gap: any(inside(h, x, y) for h in holes)
    edge_pts = pts[:]
    from mathutils.kdtree import KDTree
    tree = KDTree(len(edge_pts))
    for i, p in enumerate(edge_pts):
        tree.insert((p.x, p.y, 0), i)
    tree.balance()
    y = -HALF + 0.7
    while y < HALF - 0.5:
        x = -HALF + 0.7 + rnd.uniform(0.0, 0.5)
        while x < HALF - 0.5:
            r = math.hypot(x, y)
            s = 0.68 if r < 19 else 1.1 if r < 22 else 0.9 if r < 39 else 2.1
            px, py = x + rnd.uniform(-0.2, 0.2), y + rnd.uniform(-0.2, 0.2)
            if not bad(px, py, 0) and tree.find((px, py, 0))[2] > 0.4:
                pts.append(V((px, py)))
                z.append(surface(px, py, real) + (0.05 * nz((px, py, 0), 2.6, 61.0) if r < 21 else 0.0))
            x += s
        y += 0.56 if abs(y) < 19 else 0.82 if abs(y) < 38 else 1.7
    vo, eo, fo, orig, _, _ = geometry.delaunay_2d_cdt(pts, edges, [], 0, 1e-5)
    zz = []
    for v, src in zip(vo, orig):
        zz.append(z[src[0]] if src else surface(v.x, v.y, real))
    M = Mesh()
    GRASS, SOIL = len(rm), len(rm) + 1
    for f in fo:
        cx = sum(vo[i].x for i in f) / len(f)
        cy = sum(vo[i].y for i in f) / len(f)
        if abs(cx) > HALF or abs(cy) > HALF or any(inside(h, cx, cy) for h in holes):
            continue
        r = math.hypot(cx, cy) + 7.0 * nz((cx, cy, 0), 0.09, 5.0) + 2.0 * nz((cx, cy, 0), 0.45, 15.0)
        # the bare rock gives way to soil and then to the open ground in broken patches, not along one line
        turf = smooth(23.0, 38.0, r)
        q = 0.52 + 0.75 * nz((cx, cy, 0), 0.33, 33.0) + 0.45 * nz((cx, cy, 0), 1.3, 72.0) + rnd.uniform(-0.08, 0.08)
        m = GRASS if turf > min(0.97, max(0.03, q)) else SOIL if turf + 0.30 > q and r > 22 else APRON
        M.f([V((vo[i].x, vo[i].y, zz[i])) for i in f], m, m == GRASS or r > 20)
    soil = pf.rock_mat("cg_apron_soil", (0.30, 0.185, 0.10), (0.17, 0.115, 0.060), strata=0.0, stains=0.2, scale=0.5, moss=(0.20, 0.17, 0.06), moss_at=(0.55, 0.85))
    o = pf.mesh_obj("rock_ground", M.bm, rm[:] + [gmat, soil], smooth=None)
    return o


def cut_engine_ground():
    """Take the engine's own ground away inside the square: rock_ground fills it, with the holes."""
    o = bpy.data.objects.get("ground")
    if o is None or not pf.TERRAIN:
        raise SystemExit("this project needs map/terrain.json (pf terrain, then python3 prep.py)")
    bm = bmesh.new()
    bm.from_mesh(o.data)
    dead = [f for f in bm.faces if max(abs(c) for c in f.calc_center_median().xy) < HALF]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    for v in bm.verts:                                                  # the page must not move the edge when it thins the ground
        if max(abs(v.co.x), abs(v.co.y)) < HALF + 11:
            pf.KEEP.add((round(v.co.x * 10), round(v.co.y * 10)))
    bm.to_mesh(o.data)
    bm.free()
    pf.log("pit: %d ground faces cut out" % len(dead))
    return o.data.materials[0]


def pit_floor(rm):
    pts = dense(PIT, 1.0)
    edges = [(i, (i + 1) % len(pts)) for i in range(len(pts))]
    V2 = [p.xy for p in pts]
    u = -13.0
    while u < 12.0:
        v = -10.8
        while v < 13.5:
            if inside(PIT, u, v):
                V2.append(V((u + rnd.uniform(-0.2, 0.2), v + rnd.uniform(-0.2, 0.2))))
            v += 0.9
        u += 0.9
    vo, _, fo, _, _, _ = geometry.delaunay_2d_cdt(V2, edges, [], 0, 1e-4)
    M = Mesh()
    for f in fo:
        c = sum((vo[i] for i in f), V((0, 0))) / len(f)
        if not inside(PIT, c.x, c.y):
            continue
        q = []
        for i in f:
            p = V((vo[i].x, vo[i].y, 0))
            # a skirt past the wall's foot, so no slit shows
            if any((vo[i] - a.xy).length < 0.02 for a in pts):
                p *= 1.04
            q.append(V((p.x, p.y, FLOOR + 0.06 * nz(p, 0.5, 2.0) + 0.02 * nz(p, 2.0, 1.0))))
        M.f(q, PFLOOR)
    done("pit_floor", M.bm, rm, BEAR)


# ---------------------------------------------------------------- the small things
def tuft(M, x, y, z, r, h, m, blades=22):
    for _ in range(blades):
        a, q = rnd.uniform(0, 360), rnd.uniform(0, r)
        b = V((x, y, z - 0.03)) + pol(q, a)
        t = b + pol(h * rnd.uniform(0.2, 0.55), a + rnd.uniform(-60, 60), h * rnd.uniform(0.6, 1.0))
        s = pol(0.022, a + 90)
        M.f([b - s, b + s, t], m)


def boulder(M, x, y, z, r, m):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    c = V((x, y, z + r * 0.18))
    P = {}
    sx, sy, sz, a = r * rnd.uniform(0.8, 1.4), r * rnd.uniform(0.7, 1.1), r * rnd.uniform(0.4, 0.7), rnd.uniform(0, 3.1)
    for v in bm.verts:
        q = v.co * (1 + 0.35 * nz(v.co + c, 1.3, 4.0))
        q = V((q.x * sx, q.y * sy, q.z * sz))
        P[v.index] = c + V((q.x * math.cos(a) - q.y * math.sin(a), q.x * math.sin(a) + q.y * math.cos(a), q.z))
    for f in bm.faces:
        M.f([P[v.index] for v in f.verts], m)
    bm.free()


def dressing(rm, real):
    """Loose stones, dry grass, the grass in the wet corner of the pit, and the dry stone wall on the upper side."""
    M = Mesh()
    mats = [rm[APRON], rm[WDARK], mat("cg_grass_dry", (0.30, 0.22, 0.07), 0.95), mat("cg_grass_green", (0.085, 0.125, 0.032), 0.9), rm[WLICH], rm[ADARK], mat("cg_spot_orange", (0.45, 0.15, 0.015), 0.95), mat("cg_spot_pale", (0.42, 0.29, 0.23), 0.95)]
    z = lambda x, y: surface(x, y, real) + (0.05 * nz((x, y, 0), 2.6, 61.0) if math.hypot(x, y) < 21 else 0.0)
    lip = [to_world(u, v) for u, v in PIT]
    cut = [to_world(u, v) for u, v in TRENCH]
    clear = lambda x, y: not inside(lip, x, y) and min(math.hypot(x - a, y - b) for a, b in lip) > 1.6 and all(math.hypot(x - (a[0] + (b[0] - a[0]) * k / 8), y - (a[1] + (b[1] - a[1]) * k / 8)) > 2.2 for a, b in zip(cut, cut[1:]) for k in range(9))
    for _ in range(2100):
        x, y = rnd.uniform(-46, 46), rnd.uniform(-46, 46)
        if not clear(x, y):
            continue
        d = math.hypot(x, y)
        if d < 25 and rnd.random() < 0.06:
            tuft(M, x, y, z(x, y), rnd.uniform(0.08, 0.2), rnd.uniform(0.1, 0.25), 2, 12)
        elif d > 25 and rnd.random() < 0.55:
            tuft(M, x, y, z(x, y), rnd.uniform(0.15, 0.5), rnd.uniform(0.15, 0.45), 2 if rnd.random() < 0.7 else 3)
        elif rnd.random() < (0.35 if d > 27 else 0.08):
            boulder(M, x, y, z(x, y) - 0.08, rnd.uniform(0.1, 0.34 if d < 27 else 0.8), 0 if rnd.random() < 0.6 else 5)
    for u, v, k in ((8.6, 7.4, 110), (9.6, 6.2, 70), (7.9, 8.6, 50), (9.9, 8.4, 40)):      # the green reeds by the pool (cc_43)
        x, y = to_world(u, v)
        tuft(M, x, y, FLOOR, 0.75, 0.6, 3, k)
    for u, v in ((-3.9, 1.2), (1.3, 4.2), (3.6, -0.8), (-0.8, -4.8), (4.9, 1.6)):      # dry grass that has taken root on the roof
        x, y = to_world(u, v)
        tuft(M, x, y, -0.06, 0.16, 0.24, 2, 18)
    for _ in range(70):                                                 # loose stones at the foot of the pit walls
        i = rnd.randrange(len(lip))
        a, b = PIT[i], PIT[(i + 1) % len(PIT)]
        t = rnd.random()
        u, v = (a[0] + (b[0] - a[0]) * t) * 0.945, (a[1] + (b[1] - a[1]) * t) * 0.945
        if abs(v) < 2.5 and u < 0:
            continue
        x, y = to_world(u, v)
        boulder(M, x, y, FLOOR - 0.04, rnd.uniform(0.05, 0.2), 0 if rnd.random() < 0.5 else 1)
    taken = 0
    while taken < 90:                                                   # open cracks that wander over the bare rock
        x, y = rnd.uniform(-23, 23), rnd.uniform(-23, 23)
        a = rnd.choice((15, 100)) + rnd.uniform(-18, 18)                # the rock splits two ways
        line = [V((x, y, 0))]
        for _ in range(rnd.randrange(6, 22)):
            a += rnd.uniform(-24, 24)
            q = line[-1] + pol(0.55, a)
            if not clear(q.x, q.y) or math.hypot(q.x, q.y) > 30:
                break
            line.append(q)
        if len(line) < 5 or not clear(x, y):
            continue
        taken += 1
        wide = rnd.uniform(0.025, 0.09)
        side = []
        for i, p in enumerate(line):
            d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            w = wide * math.sin(math.pi * (i + 0.4) / (len(line) - 0.2))
            side.append([V((q.x, q.y, z(q.x, q.y) + 0.012)) for q in (p + V((-d.y, d.x, 0)) * w, p - V((-d.y, d.x, 0)) * w)])
        for p, q in zip(side, side[1:]):
            M.f([p[0], p[1], q[1], q[0]], 5)
    stones = 0
    while stones < 500:                                                 # grit and small stones on the rock round the rim
        x, y = rnd.uniform(-22, 22), rnd.uniform(-22, 22)
        if not clear(x, y):
            continue
        stones += 1
        rr, a0 = rnd.uniform(0.035, 0.11), rnd.uniform(0, 120)
        base = [V((x, y, 0)) + pol(rr * rnd.uniform(0.7, 1.4), a0 + 120 * k) for k in range(3)]
        base = [V((q.x, q.y, z(q.x, q.y) - 0.035)) for q in base]
        peak = V((x, y, z(x, y) + rr * rnd.uniform(0.5, 0.9)))
        for k in range(3):
            M.f([base[k], base[(k + 1) % 3], peak], rnd.choice((0, 0, 1, 5)))
    for _ in range(500):                                                # thin tufts and stones that carry the grass into the rock
        a, d = rnd.uniform(0, 360), rnd.gauss(31.0, 4.0)
        x, y = pol(d, a).x, pol(d, a).y
        if clear(x, y):
            tuft(M, x, y, z(x, y), rnd.uniform(0.15, 0.55), rnd.uniform(0.12, 0.3), 2 if rnd.random() < 0.55 else 3, 8)
    for _ in range(1100):
        a, d = rnd.uniform(0, 360), rnd.uniform(25.5, 34.0)
        x, y = pol(d, a).x, pol(d, a).y
        x, y = x - 7.0 * nz((x, y, 0), 0.09, 5.0) * math.cos(math.radians(a)), y - 7.0 * nz((x, y, 0), 0.09, 5.0) * math.sin(math.radians(a))
        if clear(x, y):
            tuft(M, x, y, z(x, y), rnd.uniform(0.2, 0.6), rnd.uniform(0.15, 0.4), 2 if rnd.random() < 0.6 else 3, 14)
    wall = [(-34, 15), (-26, 22), (-17, 27), (-5, 30), (9, 29), (22, 25), (31, 17), (35, 7)]
    for a, b in zip(wall, wall[1:]):
        L = math.dist(a, b)
        for k in range(int(L / 0.42)):
            t = (k + rnd.uniform(0.2, 0.8)) * 0.42 / L
            u, v = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            x, y = to_world(u, v)
            for row in range(3):
                boulder(M, x + rnd.uniform(-0.1, 0.1), y + rnd.uniform(-0.1, 0.1), z(x, y) + row * 0.26 - 0.05, 0.22, 1 if rnd.random() < 0.6 else 0)
    o = pf.mesh_obj("stones_and_grass", M.bm, mats, smooth=False)
    return o


def houses(real):
    """The round houses the map has near the church: two floors of rough stone under a thatched cone, as in Lalibela."""
    path = os.path.join(HERE, "map", "rounds.json")
    if not os.path.exists(path):
        return None
    stone = [pf.rock_mat("cg_house_red", (0.30, 0.13, 0.08), (0.14, 0.06, 0.04), strata=0.5, stains=0.2, scale=0.2),
             pf.rock_mat("cg_house_mud", (0.34, 0.22, 0.13), (0.19, 0.12, 0.075), strata=0.15, stains=0.35, scale=0.2)]
    mats = stone + [pf.rock_mat("cg_thatch", (0.33, 0.24, 0.10), (0.13, 0.095, 0.05), strata=0.5, stains=0.5, scale=0.12), mat("cg_dark2", (0.015, 0.01, 0.008), 0.9), mat("cg_wood", (0.09, 0.05, 0.03), 0.8)]
    M = Mesh()
    for x, y, r in json.load(open(path)):
        if math.hypot(x, y) > 420:
            continue
        g = [pf.gz(x + pol(r, a).x, y + pol(r, a).y) for a in range(0, 360, 45)]
        z0, z1 = min(g) - 0.2, max(g)
        h = z1 + (4.2 if r > 2.4 else 2.5)
        n = 18
        m = rnd.randrange(2)
        R = lambda rr, z: [V((x, y, z)) + pol(rr * (1 + 0.025 * nz(V((x + i, y, z)), 1.0, 2.0)), 360 * i / n) for i in range(n)]
        walls = [R(r, z0), R(r * 0.97, h)]
        roof = [R(r + 0.55, h - 0.18), R(r + 0.42, h + 0.12), R(r * 0.55, h + r * 0.52), R(0.16, h + r * 0.95 + 0.15)]
        for rings, mi in ((walls, m), ([R(r * 0.9, h - 0.02), roof[0]], 2), (roof, 2)):
            for P, Q in zip(rings, rings[1:]):
                for i in range(n):
                    M.f([P[i], P[(i + 1) % n], Q[(i + 1) % n], Q[i]], mi, mi == 2)
        M.f(roof[-1], 4)
        a0 = rnd.uniform(0, 360)
        for da, w, b, t, mi in ((0, 0.5, 0.0, 1.9, 3), (75, 0.28, 2.6, 3.4, 3), (-110, 0.28, 2.6, 3.4, 3), (140, 0.25, 1.0, 1.7, 3)):
            if b + 0.4 > h - z1:
                continue
            d = pol(1, a0 + da)
            s = V((-d.y, d.x, 0))
            c = V((x, y, z1)) + d * (r * 1.015 + 0.015)
            M.f([c + s * q + V((0, 0, k)) for q, k in ((-w, b), (w, b), (w, t), (-w, t))], mi)
            M.f([c + s * q + d * 0.04 + V((0, 0, k)) for q, k in ((-w - 0.1, t), (w + 0.1, t), (w + 0.1, t + 0.14), (-w - 0.1, t + 0.14))], 4)
    o = pf.mesh_obj("round_houses", M.bm, mats)
    o["pf_ground"] = True                               # the town, not the landmark
    return o


def people():
    """Pilgrims and visitors: in the pit, by the doors, on the rock round the rim and on the way down."""
    for u, v, z, f in ((-9.9, 2.6, FLOOR, 100), (-10.6, -2.4, FLOOR, 60), (-3.6, -4.4, PL + 0.14, 270), (-3.5, 4.6, PL, 250), (-6.6, -1.9, PL, 90),
                       (7.0, -9.0, FLOOR, 320), (-2.0, 10.3, FLOOR, 180)):
        x, y = to_world(u, v)
        pf.stand(x, y, z, f + BEAR)
    real = sampler(json.load(open(os.path.join(HERE, "map", "terrain_orig.json")))["fine"])
    for u, v, f in ((-17.0, 6.0, 100), (-16.2, 7.1, 120), (-15.8, 5.0, 95), (3.0, 17.5, 180), (4.2, 17.0, 200), (17.0, -2.0, 270), (18.0, -3.4, 285), (-6.0, -15.0, 20), (24, 13, 240), (-27, 9, 90)):
        x, y = to_world(u, v)
        pf.stand(x, y, surface(x, y, real), f + BEAR)


def lamps():
    """Warm light spilling out of the doors and on the pit floor, as on the nights of a church feast."""
    for u, v, z, h, k in ((-8.6, 0.0, PL + 1.9, 2.0, 1.6), (-4.4, -4.4, PL + 2.2, 2.2, 1.0), (-4.4, 4.4, PL + 2.2, 2.2, 1.0), (-10.5, -6.0, FLOOR + 2.5, 2.5, 1.0),
                          (-10.0, 7.0, FLOOR + 2.5, 2.5, 1.0), (7.5, 8.5, FLOOR + 2.5, 2.5, 0.8), (8.0, -8.0, FLOOR + 2.5, 2.5, 0.8)):
        x, y = to_world(u, v)
        pf.glow(x, y, z, h, k)


def build(mp):
    tm, rm = materials()
    real = sampler(json.load(open(os.path.join(HERE, "map", "terrain_orig.json")))["fine"])
    gmat = cut_engine_ground()
    gmat2 = gmat.copy()
    gmat2.name = "ground_relief"                     # the page then draws this part with the same ground as the rest
    church(tm)
    steps(tm)
    lip = pit(rm, real)
    cut = trench(rm, real)
    pit_floor(rm)
    a = apron(rm, real, lip, cut, gmat2)
    d = dressing(rm, real)
    for o in [a, d] + [bpy.data.objects[n] for n in ("pit_walls", "trench", "pit_floor")]:
        o["pf_ground"] = True
    houses(real)
    people()
    lamps()
    return {"height": 12.0, "measures": MEASURES}
