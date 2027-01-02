"""The London Eye, South Bank, London. Figures and photo notes in RESEARCH.md.

Local frame of the wheel: A = unit vector along the axle towards the river, S = unit vector in the wheel's plane towards
the south (the viewer's right from the river), Z up. The wheel's plane and centre come from the mapped footprint
(OpenStreetMap way 204068874) and the mapped A-frame parts. The rim, spokes and hub turn once in 30 minutes
(pf.spin). The 32 capsules ride the same circle as pf.ride movers with a fixed heading, so they stay level."""
import math, os, sys
import bmesh, bpy
from mathutils import Vector as V
import pf_core as pf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import prism, loft, box, lathe, mat
import hall
import bb

U = V((17.1, 133.9, 0)).normalized()              # along the wheel's plane, towards the north
A = V((-U.y, U.x, 0))                             # the axle, towards the river (west)
S = -U
Z = V((0, 0, 1))
C = V((-9.3, 2.0, 69.5))                          # hub centre
R, RI, HALF = 60.0, 55.6, 1.7                     # outer chords (120 m across), inner chord, half spacing of the outer pair
RC, CR, CL = 63.3, 2.2, 8.0                       # capsule centre radius, capsule radius, capsule length
N = 32
PERIOD = 1800.0

KEEP_OUT = [(-9.3 + U.x * k, 2.0 + U.y * k, 14.0) for k in (-60, -40, -20, 0, 20, 40, 60)] + [(27.0, -3.0, 10.0), (66.0, -8.0, 7.0)]


def P(a, r, th):
    """a metres along the axle, r from the axle, th from the south horizontal, upwards."""
    return C + A * a + S * (r * math.cos(th)) + Z * (r * math.sin(th))


def W(a, s, z):
    return V((C.x, C.y, 0)) + A * a + S * s + Z * z


def mats():
    PINK = (1.0, 0.05, 0.30)
    m = {
        "white": mat("le_white", (0.90, 0.91, 0.93), 0.4, 0.05, glow=(0.9, 0.35, 0.5), k=0.22),
        "rim": mat("le_rim", (0.92, 0.93, 0.95), 0.35, 0.05, glow=PINK, k=1.5),
        "lat": mat("le_lattice", (0.88, 0.89, 0.91), 0.45, 0.05, glow=PINK, k=0.75),
        "cable": mat("le_cable", (0.56, 0.59, 0.63), 0.75, 0.05, glow=(0.5, 0.1, 0.25), k=0.18),
        "stay": mat("le_stay", (0.62, 0.63, 0.65), 0.4, 0.4, glow=(0.6, 0.2, 0.3), k=0.15),
        "dark": mat("le_dark", (0.05, 0.055, 0.06), 0.5, 0.4),
        "glass": mat("le_glass", (0.26, 0.38, 0.44), 0.06, 0.6, glow=(0.95, 0.85, 0.75), k=0.42),
        "shell": mat("le_shell", (0.30, 0.32, 0.34), 0.45, 0.35, glow=(0.8, 0.4, 0.5), k=0.12),
        "frame": mat("le_frame", (0.80, 0.81, 0.82), 0.4, 0.15, glow=(0.9, 0.5, 0.65), k=0.2),
        "stripe": mat("le_stripe", (0.55, 0.01, 0.15), 0.5, 0.0, glow=PINK, k=0.6),
        "deck": mat("le_deck", (0.17, 0.18, 0.19), 0.8),
        "steel": mat("le_steel", (0.45, 0.47, 0.50), 0.4, 0.6, glow=(1.0, 0.85, 0.65), k=0.1),
        "roof": mat("le_canopy", (0.46, 0.58, 0.63), 0.1, 0.55),
        "drive": mat("le_drive", (0.80, 0.22, 0.01), 0.55, 0.0, glow=(1.0, 0.4, 0.1), k=0.15),
        "wood": mat("le_wood", (0.22, 0.09, 0.035), 0.7),
        "sail": mat("le_sail", (0.82, 0.82, 0.80), 0.6, glow=(1.0, 0.9, 0.75), k=0.12),
        "boat": mat("le_boatwhite", (0.80, 0.81, 0.82), 0.4),
        "blue": mat("le_boatblue", (0.01, 0.07, 0.28), 0.4),
    }
    for k, r in (("lat", 0.17), ("cable", 0.035), ("rim", 0.4), ("stay", 0.08)):
        pf.viewer_wire(m[k], r)
    return m


class Mesh:
    """One mesh with named material slots."""

    def __init__(self, M):
        self.bm, self.names, self.M = bmesh.new(), [], M

    def i(self, k):
        if k not in self.names:
            self.names.append(k)
        return self.names.index(k)

    def bar(self, a, b, r, k, n=4, r1=None, cap=False):
        prism(self.bm, a, b, r, r1, n=n, mat=self.i(k), cap=cap)

    def obj(self, name, smooth=False):
        return pf.mesh_obj(name, self.bm, [self.M[k] for k in self.names], smooth=smooth)


def wheel(M):
    """Everything that turns: the triangular lattice rim, the capsule brackets, 64 spoke cables, 16 rotation cables, the hub drum."""
    m = Mesh(M)
    n = 64
    step = 2 * math.pi / n
    th0 = -math.pi / 2
    for k in range(n * 2):                                                            # the three chords
        a, b = th0 + k * step / 2, th0 + (k + 1) * step / 2
        for s in (-HALF, HALF):
            m.bar(P(s, R, a), P(s, R, b), 0.40, "rim", 6)
        m.bar(P(0, RI, a), P(0, RI, b), 0.44, "rim", 6)
    for k in range(n):
        t, tm, tn = th0 + k * step, th0 + (k + 0.5) * step, th0 + (k + 1) * step
        m.bar(P(-HALF, R, t), P(HALF, R, t), 0.17, "lat")                              # cross tie of the outer pair
        for s in (-HALF, HALF):
            m.bar(P(s, R, t), P(0, RI, tm), 0.17, "lat")                               # the zigzag down to the inner chord
            m.bar(P(0, RI, tm), P(s, R, tn), 0.17, "lat")
        m.bar(P(-HALF if k % 2 else HALF, R, t), P(HALF if k % 2 else -HALF, R, tn), 0.11, "lat")
        lump(m, P(0, RI - 0.35, tm), 0.42, "frame")                                   # the spoke's socket
    for i in range(N):                                                                # two arms out to each capsule's rings
        t = th0 + 2 * math.pi * i / N
        for s in (-1, 1):
            m.bar(P(s * HALF, R, t), P(s * 1.35, RC - CR - 0.05, t), 0.24, "white", 6)
            m.bar(P(s * HALF, R, t - step / 2), P(s * 1.35, RC - CR - 0.4, t), 0.12, "lat")
            m.bar(P(s * HALF, R, t + step / 2), P(s * 1.35, RC - CR - 0.4, t), 0.12, "lat")
    for k in range(64):                                                               # spokes: crossing pairs from two hub flanges
        t = th0 + (k + 0.5) * step
        side = 1 if k % 2 else -1
        turn = math.radians(22 if (k // 2) % 2 else -22)
        m.bar(P(3.6 * side, 2.5, t + turn), P(0, RI - 0.3, t), 0.035, "cable", 3)
    for k in range(16):                                                               # rotation cables, nearly tangent to the hub
        t = th0 + (k + 0.25) * 2 * math.pi / 16
        m.bar(P(0.8 if k % 2 else -0.8, 2.6, t + math.radians(78 if k % 2 else -78)), P(0, RI - 0.3, t), 0.035, "cable", 3)
    axis = [(-4.2, 1.7), (-3.9, 2.95), (-3.2, 2.95), (-3.0, 2.25), (3.0, 2.25), (3.2, 2.95), (3.9, 2.95), (4.2, 1.7)]
    turned(m, axis, "white", 32)
    for s in (-3.55, 3.55):
        for k in range(32):                                                           # the toothed cable anchors round each flange
            t = 2 * math.pi * k / 32
            m.bar(P(s, 2.6, t), P(s, 3.15, t), 0.14, "shell")
    return m.obj("le_wheel")


def lump(m, p, r, k):
    lathe(m.bm, [(0.01, p.z - r), (r, p.z - r * 0.4), (r, p.z + r * 0.4), (0.01, p.z + r)], p.x, p.y, 6, m.i(k), False)


def turned(m, prof, k, n):
    """A lathe round the wheel's axle: profile [(a, radius)]."""
    i = m.i(k)
    rings = [[m.bm.verts.new(P(a, r, 2 * math.pi * j / n)) for j in range(n)] for a, r in prof]
    for X, Y in zip(rings, rings[1:]):
        for j in range(n):
            f = m.bm.faces.new((X[j], X[(j + 1) % n], Y[(j + 1) % n], Y[j]))
            f.material_index, f.smooth = i, True
    m.bm.faces.new(rings[-1]).material_index = i
    m.bm.faces.new(rings[0][::-1]).material_index = i


def capsule(M):
    """One capsule in its own axes: X along the axle, centre at the origin. An egg-like glass pod, 8 m long, round in
    section, so the level capsule always meets its two arms."""
    m = Mesh(M)
    n = 24
    xs = [-4.0, -3.85, -3.5, -3.0, -2.3, -1.55, -1.2, 1.2, 1.55, 2.3, 3.0, 3.5, 3.85, 4.0]
    rad = lambda x: max(0.06, CR * max(0.0, 1 - abs(x / 4.02) ** 2.4) ** 0.55)
    angs = [2 * math.pi * j / n for j in range(n)]
    rings = [[m.bm.verts.new((x, rad(x) * math.cos(t), rad(x) * math.sin(t))) for t in angs] for x in xs]
    for i, (X, Y) in enumerate(zip(rings, rings[1:])):
        xm = (xs[i] + xs[i + 1]) / 2
        for j in range(n):
            h = math.sin(angs[j] + math.pi / n)
            k = "shell" if h < -0.6 or (h > 0.8 and abs(xm) < 1.2) else "stripe" if h < -0.45 else "glass"
            f = m.bm.faces.new((X[j], X[(j + 1) % n], Y[(j + 1) % n], Y[j]))
            f.material_index, f.smooth = m.i(k), True
    m.bm.faces.new(rings[-1]).material_index = m.i("glass")
    m.bm.faces.new(rings[0][::-1]).material_index = m.i("glass")
    for x in (-1.35, 1.35):                                                           # the two white mounting rings
        lo, hi = rad(x) + 0.02, rad(x) + 0.13
        for j in range(n):
            a, b = angs[j], angs[(j + 1) % n]
            q = lambda xx, r, t: m.bm.verts.new((xx, r * math.cos(t), r * math.sin(t)))
            for quad in (((x - .17, hi, a), (x - .17, hi, b), (x + .17, hi, b), (x + .17, hi, a)),
                         ((x - .17, lo, a), (x - .17, lo, b), (x - .17, hi, b), (x - .17, hi, a)),
                         ((x + .17, hi, a), (x + .17, hi, b), (x + .17, lo, b), (x + .17, lo, a))):
                m.bm.faces.new([q(*p) for p in quad]).material_index = m.i("frame")
    for x in (-3.0, -2.2, 0.0, 2.2, 3.0):                                             # window bars round the glass
        for j in range(n):
            a, b = angs[j], angs[(j + 1) % n]
            if x == 0.0 and not -0.6 < math.sin((a + b) / 2) < 0.8:
                continue
            m.bar((x, (rad(x) + .02) * math.cos(a), (rad(x) + .02) * math.sin(a)), (x, (rad(x) + .02) * math.cos(b), (rad(x) + .02) * math.sin(b)), 0.03, "dark", 3)
    for t in (math.radians(12), math.radians(52)):                                    # bars along it, both sides
        for s in (t, math.pi - t):
            for a, b in zip(xs, xs[1:]):
                m.bar((a, (rad(a) + .02) * math.cos(s), (rad(a) + .02) * math.sin(s)), (b, (rad(b) + .02) * math.cos(s), (rad(b) + .02) * math.sin(s)), 0.045, "frame", 3)
    for i, x in enumerate((-3.1, -2.6, -1.9, -0.7, 0.1, 0.8, 2.0, 2.5, 3.2)):           # riders standing at the glass, both sides
        for side in (-1, 1):
            if (i * 5 + side) % 4 == 0:
                continue
            h = -0.22 + 0.07 * ((i * 3 + side) % 3)
            y = lambda z, x=x: side * (math.sqrt(max(0.1, rad(x) ** 2 - z * z)) + 0.035)
            m.bar((x, y(-0.75), -0.75), (x, y(h), h), 0.17, "dark" if (i + side) % 3 else "stripe", 5, cap=True)
            lathe(m.bm, [(0.01, h + .02), (.13, h + .15), (.01, h + .3)], x, y(h + .15), 6, m.i("dark"), False)
    return m.obj("le_capsule")


def capsules(M):
    first = capsule(M)
    n = 360
    path = [tuple(P(0, RC, 2 * math.pi * i / n)) for i in range(n + 1)]
    length = sum(math.dist(a, b) for a, b in zip(path, path[1:]))
    for i in range(N):
        o = first if i == 0 else pf.link_obj(bpy.data.objects.new("le_capsule.%02d" % i, first.data))
        s0 = ((0.75 + i / N) % 1.0) * length                                          # the first one at the bottom
        pf.ride(o, path, "loop", speed=length / PERIOD, s0=s0, yaw=math.atan2(A.y, A.x))


def frame(M):
    """What stands still: the spindle, the A-frame legs on the land side, their feet, and the backstay cables."""
    m = Mesh(M)
    # the spindle, 23 m (press pack): from the hub back to the top of the A-frame, which holds its outer, land end
    turned(m, [(-17.6, 0.7), (-17.2, 1.95), (-15.9, 1.95), (-15.5, 1.65), (-11.4, 1.65), (-11.0, 1.9), (-10.4, 1.9),
               (-10.0, 1.6), (4.6, 1.5), (5.2, 0.8)], "white", 32)
    turned(m, [(5.2, 0.6), (5.25, 1.7), (5.8, 1.7), (5.85, 0.3)], "shell", 24)
    ck = P(-11.0, 0, 0)
    box(m.bm, ck.x - 4.5, ck.y - 2.0, ck.x + 4.5, ck.y + 2.0, C.z - 2.5, C.z - 2.2, m.i("deck"))        # service gallery
    for sx in (-4.5, -2.2, 0, 2.2, 4.5):
        for sy in (-2.0, 2.0):
            m.bar((ck.x + sx, ck.y + sy, C.z - 2.2), (ck.x + sx, ck.y + sy, C.z - 1.1), 0.08, "white")
    for sy in (-2.0, 2.0):
        m.bar((ck.x - 4.5, ck.y + sy, C.z - 1.1), (ck.x + 4.5, ck.y + sy, C.z - 1.1), 0.08, "white")
    top = P(-13.8, 0, 0) - Z * 0.9
    for fx, fy, side in ((28.5, 10.0, 1), (25.5, -16.0, -1)):
        foot = V((fx, fy, pf.gz(fx, fy) + 1.2))
        head = top + U * (1.35 * side)
        pts = [(0.0, 0.9), (0.08, 1.4), (0.45, 2.0), (0.8, 1.75), (0.97, 1.35), (1.0, 1.2)]
        for (t0, r0), (t1, r1) in zip(pts, pts[1:]):
            m.bar(foot.lerp(head, t0), foot.lerp(head, t1), r0, "white", 14, r1=r1, cap=True)
        p = foot.lerp(head, 0.2)
        box(m.bm, p.x - 1.9, p.y - 1.9, p.x + 1.9, p.y + 1.9, p.z, p.z + 0.25, m.i("deck"))           # ladder landing
        box(m.bm, p.x - 1.9, p.y - 1.9, p.x - 1.75, p.y + 1.9, p.z + .25, p.z + 1.3, m.i("dark"))
        box(m.bm, p.x + 1.75, p.y - 1.9, p.x + 1.9, p.y + 1.9, p.z + .25, p.z + 1.3, m.i("dark"))
        lathe(m.bm, [(2.4, pf.gz(fx, fy) - 1.0), (2.4, pf.gz(fx, fy) + 0.9), (1.3, pf.gz(fx, fy) + 1.4)], fx, fy, 16, m.i("steel"), False)
    end = P(-17.0, 0, 0)
    for k, (ax, ay) in enumerate(((66.0, -11.0), (66.0, -6.0))):
        z = pf.gz(ax, ay)
        box(m.bm, ax - 2.2, ay - 1.8, ax + 2.2, ay + 1.8, z - 0.5, z + 1.3, m.i("steel"))
        for j in (-1, 0, 1):
            m.bar(end + U * (j * 0.55 + (0.3 if k else -0.3)) + Z * (0.5 - 0.5 * k), (ax, ay + j * 1.0, z + 1.2), 0.08, "stay", 5)
    return m.obj("le_aframe")


def floor_z(s):
    """The boarding floor follows the capsules' arc: 1.2 m under a capsule's centre."""
    return C.z - math.sqrt(RC * RC - s * s) - 1.2


def platform(M):
    """The curved boarding deck on the land side, the narrow one on the river side, their piles, rails, glass canopy,
    ticket hut, the ramps to the bank and the drive units that turn the rim."""
    m = Mesh(M)
    xs = [-24 + 3 * i for i in range(17)]
    for a0, a1 in ((-11.5, -4.4), (4.4, 6.4)):
        for s0, s1 in zip(xs, xs[1:]):
            z0, z1 = floor_z(s0), floor_z(s1)
            loft(m.bm, [[W(a0, s0, z0 - .45), W(a1, s0, z0 - .45), W(a1, s0, z0), W(a0, s0, z0)],
                        [W(a0, s1, z1 - .45), W(a1, s1, z1 - .45), W(a1, s1, z1), W(a0, s1, z1)]], m.i("deck"), cap=False)
            for a in (a0 + .1, a1 - .1):
                m.bar(W(a, s0, z0 + 1.1), W(a, s1, z1 + 1.1), 0.08, "frame")
                for t in (0.0, 0.5):
                    s = s0 + 3 * t
                    z = z0 + (z1 - z0) * t
                    m.bar(W(a, s, z), W(a, s, z + 1.1), 0.05, "steel")
        for s in (-24, -18, -9, 0, 9, 18, 24):                                        # piles down into the bank or river
            for a in (a0 + .5, a1 - .3):
                p = W(a, s, 0)
                m.bar((p.x, p.y, pf.gz(p.x, p.y) - 0.6), (p.x, p.y, floor_z(s) - .4), 0.35, "white", 8)
            m.bar(W(a0 + .5, s, floor_z(s) - 1.0), W(a1 - .3, s, floor_z(s) - 1.0), 0.16, "white")
    cs = [-16 + 4 * i for i in range(9)]
    for s0, s1 in zip(cs, cs[1:]):                                                    # glass canopy
        q = lambda a, s, h: W(a, s, floor_z(s) + h)
        f = m.bm.faces.new([m.bm.verts.new(p) for p in (q(-12.6, s0, 3.9), q(-12.6, s1, 3.9), q(-6.2, s1, 4.9), q(-6.2, s0, 4.9))])
        f.material_index = m.i("roof")
        for s in (s0, s1):
            m.bar(q(-11.2, s, 0), q(-11.2, s, 4.1), 0.12, "steel", 6)
            m.bar(q(-12.6, s, 3.9), q(-6.2, s, 4.9), 0.09, "frame")
        m.bar(q(-6.2, s0, 4.9), q(-6.2, s1, 4.9), 0.09, "frame")
    for s0, s1 in ((-22.0, -17.0), (16.0, 21.0)):                                     # wooden huts at the two ends
        z = floor_z((s0 + s1) / 2)
        loft(m.bm, [[W(-11.4, s0, h), W(-8.6, s0, h), W(-8.6, s1, h), W(-11.4, s1, h)] for h in (z, z + 2.8)], m.i("wood"))
        loft(m.bm, [[W(-11.8, s0 - .4, h), W(-8.2, s0 - .4, h), W(-8.2, s1 + .4, h), W(-11.8, s1 + .4, h)] for h in (z + 2.8, z + 3.1)], m.i("frame"))
    ramps = []
    for side in (-1, 1):                                                              # ramps from the bank up to the deck ends
        top = W(-9.5, side * 24, floor_z(24))
        foot = V((14.0, C.y + S.y * side * 42, 0))
        foot.z = pf.gz(foot.x, foot.y) + 0.05
        d = (top - foot)
        n = V((-d.y, d.x, 0)).normalized() * 1.7
        loft(m.bm, [[p - n - Z * .35, p + n - Z * .35, p + n, p - n] for p in (foot, top)], m.i("deck"))
        for e in (n, -n):
            m.bar(foot + e + Z * 1.1, top + e + Z * 1.1, 0.09, "frame")
            for i in range(11):
                p = foot.lerp(top, i / 10) + e
                m.bar(p, p + Z * 1.1, 0.05, "steel")
                m.bar(p - Z * 0.3, p - Z * 1.6, 0.07, "white")                        # the truss under the rail
        for i in (0.4, 0.75):
            p = foot.lerp(top, i)
            m.bar((p.x, p.y, pf.gz(p.x, p.y) - .6), (p.x, p.y, p.z - .3), 0.3, "white", 8)
        ramps.append((foot, top))
    for s in (-17.5, 17.5):                                                           # the orange drive units gripping the rim
        t = math.asin(s / 58.0)
        zr = C.z - 58.0 * math.cos(t)
        for a in (-2.6, 2.6):
            for e in (-1.5, 0.0, 1.5):                                                # motor blocks and their tyres
                z = zr + e * s / 55.0
                loft(m.bm, [[W(a - .45, s + e - .55, h), W(a + .45, s + e - .55, h), W(a + .45, s + e + .55, h), W(a - .45, s + e + .55, h)]
                            for h in (z - .6, z + .6)], m.i("drive"))
                m.bar(W(a * .8, s + e, z + .2), W(a * .62, s + e, z + .2), 0.55, "dark", 10, cap=True)
            m.bar(W(a, s - 2.4, zr - .8 - 2.4 * s / 55.0), W(a, s + 2.4, zr - .8 + 2.4 * s / 55.0), 0.22, "drive", 6)
            for e in (-1.8, 1.8):
                m.bar(W(a * 1.9, s + e, floor_z(s) - 0.6), W(a, s + e * .7, zr - .8), 0.22, "white", 8)
    o = m.obj("le_platform")
    for a, ppl in ((-7.2, 90), (-9.6, 40), (5.4, 10)):
        pf.walk([tuple(W(a, s, floor_z(s))) for s in (-22, -11, 0, 11, 22)], people=ppl, width=1.6)
    for foot, top in ramps:
        pf.walk([tuple(foot), tuple(foot.lerp(top, 0.5)), tuple(top)], people=35, width=2.6)
    for s in range(-20, 21, 10):
        p = W(-8.0, s, floor_z(s) + 3.2)
        pf.glow(p.x, p.y, p.z, height=3.2, k=0.7)
    return o


def pier(M):
    """The pontoon's white tent roof and the river cruise boat tied up beside it (the pontoon itself is the mapped pier)."""
    m = Mesh(M)
    zw = pf.gz(-60.0, 0.0, "z")
    ss = [-30 + 5 * i for i in range(13)]
    for s0, s1 in zip(ss, ss[1:]):                                                    # wavy tensile roof
        h = lambda s: zw + 5.2 + 1.1 * abs(math.sin((s + 30) * math.pi / 10))
        for a0, a1, d0, d1 in ((14.0, 17.0, 0.0, 0.5), (17.0, 20.0, 0.5, 0.0)):
            f = m.bm.faces.new([m.bm.verts.new(W(a, s, h(s) + d)) for a, s, d in ((a0, s0, d0), (a0, s1, d0), (a1, s1, d1), (a1, s0, d1))])
            f.material_index = m.i("sail")
    for s in ss[::2]:
        m.bar(W(17.0, s, zw), W(17.0, s, zw + 6.0), 0.18, "frame", 6)
    for s in (-32.0, 34.0):
        m.bar(W(16.0, s, zw), W(19.0, s * 1.08, zw + 14.0), 0.22, "frame", 6)
    for s in (-26.0, 26.0):                                                           # gangways down from the deck
        a, b = W(5.5, s * .85, floor_z(s * .85)), W(14.5, s, zw + 1.4)
        for e in (-1.2, 1.2):
            m.bar(a + S * e, b + S * e, 0.16, "frame")
            m.bar(a + S * e + Z * 1.2, b + S * e + Z * 1.2, 0.1, "frame")
            for i in range(9):
                p = a.lerp(b, i / 8) + S * e
                m.bar(p, p + Z * 1.2, 0.06, "frame")
        loft(m.bm, [[p - S * 1.2 - Z * .15, p + S * 1.2 - Z * .15, p + S * 1.2, p - S * 1.2] for p in (a, b)], m.i("deck"))
    o = m.obj("le_pier_roof")
    b = Mesh(M)
    sec = lambda s, w, z: [W(25.0 - w, s, z), W(25.0 + w, s, z)]
    hull = [(-19, 0.4), (-16, 2.9), (10, 3.2), (17, 2.2), (21, 0.15)]
    for z0, z1, k, shr in ((zw - .3, zw + .7, "blue", 0.9), (zw + .7, zw + 1.7, "boat", 1.0)):
        loft(b.bm, [[W(25 - w * shr, s, z0), W(25 + w * shr, s, z0), W(25 + w * shr, s, z1), W(25 - w * shr, s, z1)] for s, w in hull], b.i(k))
    loft(b.bm, [[W(22.7, s, zw + 1.7), W(27.3, s, zw + 1.7), W(27.0, s, zw + 3.9), W(23.0, s, zw + 3.9)] for s in (-14.0, 9.0)], b.i("boat"))
    for i in range(11):
        for a in (22.72, 27.28):
            loft(b.bm, [[W(a, s, zw + 2.2), W(a + (.05 if a > 25 else -.05), s, zw + 2.2), W(a + (.05 if a > 25 else -.05), s, zw + 3.4), W(a, s, zw + 3.4)]
                        for s in (-13.3 + i * 2.0, -12.0 + i * 2.0)], b.i("dark"))
    for a in (22.9, 27.1):
        b.bar(W(a, -14, zw + 5.0), W(a, 6, zw + 5.0), 0.06, "frame")
        for s in range(-14, 7, 4):
            b.bar(W(a, s, zw + 3.9), W(a, s, zw + 5.0), 0.05, "frame")
    return o, b.obj("le_cruise_boat")


def build(mp):
    M = mats()
    pf.log("london eye: river surface at %.1f m" % pf.gz(-60.0, 0.0, "z"))
    w = wheel(M)
    pf.spin(w, tuple(C), tuple(A), rpm=1.0 / 30.0)
    capsules(M)
    frame(M)
    platform(M)
    pier(M)
    hall.build(mp)
    bb.build(mp)
    return {"height": 135.0, "measures": {"wheel_diameter": 2 * R, "top_of_capsules": C.z + RC + CR, "capsules": N}}
