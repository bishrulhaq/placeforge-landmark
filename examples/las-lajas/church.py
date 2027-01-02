"""The church and the bridge of Las Lajas, built in the axis frame: u to the right facing the front, v into the church,
z = 0 at the bridge deck. Heights are read from the photos (see RESEARCH.md). Every object here is named LL_."""
import bmesh, math, random
from mathutils import Vector, Matrix
import pf_core as pf
import terr
from kit22 import loft, box, prism, lathe, rect, done, V

STONE, TRIM, GLASS, WOOD, GOLD, BLUE, ROOF, DARK, VIOLET = range(9)
AT, BR = terr.O, terr.BEAR


def mats():
    s = pf.simple_mat
    mats = [s("LL_stone_church", (0.125, 0.118, 0.108), 0.82), s("LL_trim_white", (0.88, 0.87, 0.83), 0.7),
            s("LL_glass", (0.022, 0.030, 0.055), 0.25), s("LL_door", (0.040, 0.017, 0.008), 0.65),
            s("LL_mosaic_gold", (0.15, 0.105, 0.035), 0.6), s("LL_mosaic_blue", (0.022, 0.045, 0.085), 0.6),
            s("LL_stone_roof", (0.20, 0.20, 0.19), 0.9), s("LL_dark", (0.012, 0.012, 0.014), 0.9), s("LL_mosaic_violet", (0.085, 0.022, 0.028), 0.65)]
    # a plain warm floodlight at night, on stone, trim and glass only; colours of the real lighting not checked
    for m, k in zip(mats, (0.16, 0.20, 0.25)):
        pf.viewer_emission(m, (1.0, 0.72, 0.42) if k < 0.25 else (1.0, 0.62, 0.25), k * (0.35 if k < 0.25 else 1.0))
    return mats


class Wall:
    """A wall face: a along the wall (to the right seen from outside), z up, out away from the wall."""

    def __init__(self, bm, origin, along, normal):
        self.bm, self.o, self.a, self.n = bm, V((origin[0], origin[1], 0)), V((along[0], along[1], 0)), V((normal[0], normal[1], 0))

    def p(self, a, z, out=0.0):
        return self.o + self.a * a + self.n * out + V((0, 0, z))

    def face(self, pts, out, mat):
        vs = [self.bm.verts.new(self.p(a, z, out)) for a, z in pts]
        f = self.bm.faces.new(vs)
        f.normal_update()
        if f.normal.dot(self.n) < 0:
            f.normal_flip()
        f.material_index = mat
        return f

    def slab(self, pts, out, depth, mat):
        """A flat shape standing `out` from the wall, with sides going `depth` back."""
        self.face(pts, out, mat)
        n = len(pts)
        for i in range(n):
            (a0, z0), (a1, z1) = pts[i], pts[(i + 1) % n]
            q = [self.bm.verts.new(self.p(a, z, o)) for a, z, o in ((a0, z0, out), (a1, z1, out), (a1, z1, out - depth), (a0, z0, out - depth))]
            self.bm.faces.new(q).material_index = mat

    def bar(self, a0, z0, a1, z1, w, out, mat=TRIM, depth=None):
        dx, dz = a1 - a0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 1e-4:
            return
        nx, nz = -dz / L * w / 2, dx / L * w / 2
        self.slab([(a0 + nx, z0 + nz), (a1 + nx, z1 + nz), (a1 - nx, z1 - nz), (a0 - nx, z0 - nz)], out, depth or out + 0.02, mat)

    def line(self, pts, w, out, mat=TRIM, depth=None):
        for (a0, z0), (a1, z1) in zip(pts, pts[1:]):
            self.bar(a0, z0, a1, z1, w, out, mat, depth)

    def disc(self, a, z, r, out, mat, n=20, depth=0.05):
        self.slab([(a + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)], out, depth, mat)

    def ring(self, a, z, r, w, out, mat=TRIM, n=20):
        self.line([(a + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)], w, out, mat)


def arch_pts(a, w, zs, k=7):
    """The curve of a pointed arch, left spring to right spring: span w, springing at zs."""
    L = [(a + w / 2 - w * math.cos(math.radians(60 * i / k)), zs + w * math.sin(math.radians(60 * i / k))) for i in range(k + 1)]
    R = [(2 * a - x, z) for x, z in L[-2::-1]]
    return L + R


def window(F, a, w, z0, zs, out=0.0, lights=2, rose=True, frame=0.22):
    """A pointed window: dark glass set in, a frame that stands out, mullions and a small wheel in the head."""
    ap = arch_pts(a, w, zs)
    F.face([(a - w / 2, z0), (a + w / 2, z0)] + ap[::-1], out + 0.03, GLASS)
    F.line([(a - w / 2, z0)] + ap + [(a + w / 2, z0)], frame, out + 0.22)
    F.line([(a - w / 2, z0)] + ap + [(a + w / 2, z0)], frame * 0.45, out + 0.34, STONE)
    F.bar(a - w / 2 - 0.15, z0, a + w / 2 + 0.15, z0, 0.25, out + 0.3)
    for i in range(1, lights):
        x = a - w / 2 + w * i / lights
        F.bar(x, z0, x, zs + w * 0.28, 0.09, out + 0.14)
    for i in range(lights):
        x = a - w / 2 + w * (i + 0.5) / lights
        F.line(arch_pts(x, w / lights, zs - 0.15, 4), 0.08, out + 0.14)
    if rose and w > 1.2:
        F.ring(a, zs + w * 0.48, w * 0.17, 0.09, out + 0.14, n=10)


def gable(F, a, w, z0, h, out, fill=STONE, w_=0.2):
    F.slab([(a - w / 2, z0), (a + w / 2, z0), (a, z0 + h)], out, out + 0.02, fill)
    F.line([(a - w / 2, z0), (a, z0 + h), (a + w / 2, z0)], w_, out + 0.1)
    if w > 1.5:
        F.ring(a, z0 + h * 0.3, w * 0.13, 0.08, out + 0.08, n=10)
    for s in (-1, 1):                                       # crockets up the two slopes
        for i in range(1, 5):
            t = i / 5
            x, z = a + s * w / 2 * (1 - t), z0 + h * t
            F.disc(x + s * 0.14, z + 0.12, 0.1, out + 0.1, TRIM, 5)
    F.bar(a, z0 + h, a, z0 + h + 0.7, 0.1, out + 0.08)
    F.disc(a, z0 + h + 0.75, 0.17, out + 0.1, TRIM, 6)


def pierced(F, a0, a1, z0, z1, out, step=1.0, rail=0.16):
    """A white openwork band: rails with a row of small wheels."""
    F.bar(a0, z0, a1, z0, rail, out + 0.08)
    F.bar(a0, z1, a1, z1, rail, out + 0.1)
    n = max(1, int(round((a1 - a0) / step)))
    d, r = (a1 - a0) / n, (z1 - z0) * 0.36
    for i in range(n):
        x, z = a0 + d * (i + 0.5), (z0 + z1) / 2
        F.ring(x, z, min(r, d * 0.42), 0.09, out + 0.06, n=8)
        F.bar(x - d / 2, z0, x - d / 2, z1, 0.08, out + 0.05)


def pinnacle(bm, u, v, z0, h, r, shaft=0.45):
    """A slim buttress top: a square shaft with a little gable on each side, a spire with crockets, a finial."""
    zs = z0 + h * shaft
    box(bm, u - r, v - r, u + r, v + r, z0, zs, STONE)
    for du, dv in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        c = V((u + du * (r + 0.03), v + dv * (r + 0.03), 0))
        t = V((-dv, du, 0)) * r * 0.62
        for a, b in (((-1, 0.12), (-1, 0.82)), ((1, 0.12), (1, 0.82)), ((-1, 0.82), (0, 1.0)), ((0, 1.0), (1, 0.82))):
            prism(bm, c + t * a[0] + V((0, 0, z0 + (zs - z0) * a[1])), c + t * b[0] + V((0, 0, z0 + (zs - z0) * b[1])), r * 0.14, n=4, mat=TRIM, smooth=False)
    box(bm, u - r * 1.2, v - r * 1.2, u + r * 1.2, v + r * 1.2, zs, zs + h * 0.04, TRIM)
    top = z0 + h * 0.95
    loft(bm, [rect(u, v, 1.7 * r, 1.7 * r, zs + h * 0.04), rect(u, v, 0.12 * r, 0.12 * r, top)], STONE, cap=False)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        prism(bm, (u + sx * r * 0.85, v + sy * r * 0.85, zs), (u, v, top), r * 0.13, r * 0.07, n=4, mat=TRIM, smooth=False)
        for i in range(1, 4):
            t = i / 4.3
            x, y, z = u + sx * r * 0.9 * (1 - t), v + sy * r * 0.9 * (1 - t), zs + h * 0.04 + (top - zs - h * 0.04) * t
            box(bm, x - r * 0.18, y - r * 0.18, x + r * 0.18, y + r * 0.18, z, z + r * 0.34, TRIM)
    lathe(bm, [(0.02, top - 0.05), (r * 0.42, top + h * 0.015), (r * 0.15, top + h * 0.03), (0.02, z0 + h)], u, v, 6, TRIM, False)


def angel(bm, u, v, z, h, face=(0, -1), mat=TRIM, wings=True):
    """A small white figure with wings, plain on purpose: robe, shoulders, head, two folded wings."""
    lathe(bm, [(0.02, z), (h * 0.14, z), (h * 0.11, z + h * 0.3), (h * 0.075, z + h * 0.55), (h * 0.11, z + h * 0.7),
               (h * 0.05, z + h * 0.79), (h * 0.075, z + h * 0.86), (h * 0.062, z + h * 0.93), (0.02, z + h * 0.96)], u, v, 8, mat)
    if not wings:
        return
    f = V((face[0], face[1], 0)).normalized()
    s = V((-f.y, f.x, 0))
    for k in (-1, 1):
        root = V((u, v, z + h * 0.70)) - f * h * 0.07
        pts = [root, root + s * k * h * 0.17 + V((0, 0, h * 0.24)), root + s * k * h * 0.24 + V((0, 0, h * 0.02)), root + s * k * h * 0.12 + V((0, 0, -h * 0.40))]
        a = [bm.verts.new(p - f * 0.02) for p in pts]
        b = [bm.verts.new(p - f * (0.02 + h * 0.035)) for p in pts]
        bm.faces.new(a).material_index = mat
        bm.faces.new(b[::-1]).material_index = mat
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((a[i], b[i], b[j], a[j])).material_index = mat


def balustrade(bm, pts, h=1.1, step=0.55, post=3.4, stone=STONE, cap=TRIM):
    """Posts, balusters and a handrail along points (u, v, z of the floor)."""
    for a, b in zip(pts, pts[1:]):
        a, b = V(a), V(b)
        L = (b - a).length
        up = V((0, 0, 1))
        prism(bm, a + up * h, b + up * h, 0.14, n=4, mat=cap, smooth=False, cap=True, turn=math.pi / 4)
        prism(bm, a + up * 0.08, b + up * 0.08, 0.13, n=4, mat=stone, smooth=False, cap=True, turn=math.pi / 4)
        n = max(1, int(L / step))
        for i in range(n):
            p = a.lerp(b, (i + 0.5) / n)
            prism(bm, p + up * 0.08, p + up * (h - 0.05), 0.085, 0.06, n=5, mat=cap, smooth=False)
        m = max(1, int(round(L / post)))
        for i in range(m + 1):
            p = a.lerp(b, i / m)
            prism(bm, p, p + up * (h + 0.22), 0.22, n=4, mat=stone, smooth=False, cap=True, turn=math.pi / 4)


# ------------------------------------------------------------------ the church
HW, DEPTH = 8.0, 27.5
Z1, Z2, Z3 = 10.4, 19.0, 28.0          # the two great cornices of the front and the top of the tower's walls
TOP = 45.0


def portal(F, a, w, zs, steps, door_h, paint):
    """A deep doorway: arches in steps, the outermost far proud of the wall, each ring standing farther back and darker."""
    for i in range(steps):
        s = w - i * 0.34
        out = 1.55 - i * (1.35 / steps)
        pts = [(a - s / 2, 0.0)] + arch_pts(a, s, zs) + [(a + s / 2, 0.0)]
        F.line(pts, 0.19, out, TRIM if i == 0 else (STONE if i % 2 else ROOF), depth=out)
    s = w - steps * 0.34
    F.face([(a - s / 2, 0.0), (a + s / 2, 0.0)] + arch_pts(a, s, zs)[::-1], 0.04, DARK)
    ap = arch_pts(a, s - 0.1, zs)
    F.face([(a - s / 2 + 0.05, zs), (a + s / 2 - 0.05, zs)] + ap[::-1], 0.08, GOLD)          # the painted head of the door, kept as colour only
    def robe(x, h, wid, col, out):                          # the paintings as plain patches of their colours, no faces
        F.slab([(x - wid, zs + 0.1), (x + wid, zs + 0.1), (x + wid * 0.6, zs + h * 0.55), (x + wid * 0.25, zs + h * 0.75), (x - wid * 0.25, zs + h * 0.75), (x - wid * 0.6, zs + h * 0.55)], out, 0.04, col)
        F.disc(x, zs + h * 0.86, h * 0.10, out + 0.01, ROOF, 10)
    if paint == BLUE:                                       # the Virgin and Child in blue over the rock, a saint on each side
        robe(0.0 + a, s * 0.66, s * 0.15, BLUE, 0.13)
        robe(a - s * 0.24, s * 0.38, s * 0.11, DARK, 0.12)
        robe(a + s * 0.24, s * 0.38, s * 0.11, ROOF, 0.12)
    else:                                                   # a churchman in violet on gold
        robe(a, s * 0.62, s * 0.2, paint, 0.12)
    F.bar(a - s / 2, zs - 0.15, a + s / 2, zs - 0.15, 0.3, 0.2)
    if door_h:
        F.face([(a - s / 2 + 0.1, 0.0), (a + s / 2 - 0.1, 0.0), (a + s / 2 - 0.1, zs - 0.3), (a - s / 2 + 0.1, zs - 0.3)], 0.1, WOOD)
        F.bar(a, 0, a, zs - 0.3, 0.14, 0.16, DARK)


def rose(F, a, z, r, out=0.0):
    F.disc(a, z, r, out + 0.06, GLASS, 32)
    F.ring(a, z, r + 0.22, 0.42, out + 0.38, STONE, 32)
    F.ring(a, z, r, 0.2, out + 0.42, TRIM, 32)
    F.ring(a, z, r * 0.20, 0.14, out + 0.3, TRIM, 12)
    F.disc(a, z, r * 0.17, out + 0.16, TRIM, 12)
    for i in range(16):
        t = 2 * math.pi * i / 16
        F.bar(a + math.cos(t) * r * 0.22, z + math.sin(t) * r * 0.22, a + math.cos(t) * r * 0.66, z + math.sin(t) * r * 0.66, 0.11, out + 0.24)
        t2 = t + math.pi / 16
        F.ring(a + math.cos(t2) * r * 0.80, z + math.sin(t2) * r * 0.80, r * 0.145, 0.11, out + 0.28, TRIM, 8)
    for i in range(28):                                     # the little lights in the corners of the square round it
        t = 2 * math.pi * (i + 0.5) / 28
        c, s = math.cos(t), math.sin(t)
        far = min(r * 1.36 / max(abs(c), abs(s)), r * 1.75)
        if far > r * 1.30 + 0.5:
            F.bar(a + c * (r + 0.55), z + s * (r + 0.55), a + c * (far - 0.05), z + s * (far - 0.05), 0.16, out + 0.16)


def front(bm, clocks):
    F = Wall(bm, (0, 0), (1, 0), (0, -1))                 # a = u
    # ground storey: three doorways, their gables, the white verticals and four buttresses
    portal(F, 0.0, 5.6, 4.4, 7, False, BLUE)
    for s_ in (-1, 1):                                    # the middle door stands open, a white angel on the post between
        F.bar(s_ * 1.3, 0.0, s_ * 1.3, 4.1, 0.3, 0.14, WOOD)
    F.bar(0.0, 0.0, 0.0, 4.2, 0.22, 0.2)
    angel(bm, 0.0, -0.42, 0.9, 2.2)
    box(bm, -0.25, -0.62, 0.25, -0.05, 0.0, 0.9, STONE)
    portal(F, -5.35, 3.5, 4.0, 5, True, VIOLET)
    portal(F, 5.35, 3.5, 4.0, 5, True, VIOLET)
    for a, w, z0, h in ((0.0, 6.4, 7.2, 5.2), (-5.35, 4.0, 5.9, 3.6), (5.35, 4.0, 5.9, 3.6)):
        gable(F, a, w, z0, h, 0.55)
        F.disc(a, z0 + h * 0.56, 0.5 if w > 5 else 0.34, 0.68, GOLD, 12)
    for i in range(44):
        a = -7.6 + 15.2 * i / 43
        lo = max([0.0] + [zs + (w_ / 2 - abs(a - c)) * 1.5 + 0.3 for c, w_, zs in ((0.0, 5.9, 4.6), (-5.35, 3.7, 4.2), (5.35, 3.7, 4.2)) if abs(a - c) < w_ / 2])
        if lo < 0.1 or lo > Z1 - 1.2:
            continue
        F.bar(a, lo, a, Z1 - 0.9, 0.09, 0.12)
    for i in range(15):
        F.ring(-7.4 + 14.8 * i / 14, Z1 - 0.62, 0.34, 0.09, 0.14, n=8)
    F.bar(-HW, Z1 - 0.15, HW, Z1 - 0.15, 0.55, 0.62, STONE)
    F.bar(-HW, Z1 + 0.16, HW, Z1 + 0.16, 0.14, 0.7)
    pierced(F, -HW + 0.4, HW - 0.4, Z1 + 0.35, Z1 + 1.8, 0.25, 1.25)
    for a in (-7.7, -3.15, 3.15, 7.7):
        box(bm, a - 0.5, -0.85, a + 0.5, 0.2, 0.0, Z1, STONE)
        box(bm, a - 0.58, -0.92, a + 0.58, 0.2, 0.0, 0.7, STONE)
        for s in (-0.42, 0.42):
            F.bar(a + s, 0.7, a + s, 4.2, 0.1, 0.9)
        angel(bm, a, -1.08, 5.0, 2.1)                      # the carved figures on the buttresses, under small canopies
        box(bm, a - 0.4, -1.35, a + 0.4, -0.75, 4.75, 5.0, TRIM)
        pinnacle(bm, a, -1.05, 7.4, 2.9, 0.3)
    # second stage: the rose between two buttresses, open screens to each side
    for a in (-3.35, 3.35):
        box(bm, a - 0.55, -0.6, a + 0.55, 0.2, Z1, Z2, STONE)
    box(bm, -3.4, -0.08, 3.4, 0.3, Z1 + 1.9, Z2, STONE)
    rose(F, 0.0, 15.0, 2.45, 0.08)
    pierced(F, -2.9, 2.9, Z1 + 1.95, Z1 + 2.35, 0.2, 0.7, 0.09)
    F.bar(-3.9, Z2 - 0.15, 3.9, Z2 - 0.15, 0.55, 0.8, STONE)
    F.bar(-3.9, Z2 + 0.17, 3.9, Z2 + 0.17, 0.14, 0.9)
    pierced(F, -2.9, 2.9, Z2 + 0.4, Z2 + 1.35, 0.35, 0.8)
    for s in (-1, 1):
        x0, x1 = sorted((s * 3.9, s * 7.4))
        F.face([(x0, Z1 + 1.9), (x1, Z1 + 1.9), (x1, 15.8), (x0, 15.8)], 0.01, DARK)
        for i in range(8):
            x = x0 + (x1 - x0) * (i + 0.5) / 8
            F.bar(x, Z1 + 1.9, x, 15.8, 0.13, 0.25)
        for z in (Z1 + 2.0, 14.1, 15.8):
            F.bar(x0, z, x1, z, 0.22, 0.3)
        for i in range(8):
            F.ring(x0 + (x1 - x0) * (i + 0.5) / 8, 14.1, 0.16, 0.08, 0.32, n=6)
        pierced(F, x0, x1, 15.95, 17.0, 0.2, 0.6, 0.1)
        # behind the screens a short eight-sided turret with its spire
        cu, cv = s * 5.5, 2.4
        lathe(bm, [(1.35, 12.0), (1.35, 17.4), (1.55, 17.6), (1.15, 17.8), (0.12, 23.6)], cu, cv, 8, STONE, False)
        for k in range(8):
            a = math.radians(45 * k)
            prism(bm, (cu + 1.18 * math.cos(a), cv + 1.18 * math.sin(a), 17.8), (cu, cv, 23.7), 0.09, 0.05, n=4, mat=TRIM, smooth=False)
            if k % 2 == 0:
                pinnacle(bm, cu + 1.35 * math.cos(a), cv + 1.35 * math.sin(a), 17.4, 1.5, 0.14)
        lathe(bm, [(0.02, 23.4), (0.3, 23.7), (0.1, 24.0), (0.02, 24.2)], cu, cv, 6, TRIM)
        box(bm, cu - 0.04, cv - 0.04, cu + 0.04, cv + 0.04, 24.0, 24.9, TRIM)
        box(bm, cu - 0.3, cv - 0.04, cu + 0.3, cv + 0.04, 24.5, 24.62, TRIM)
        # the corner pinnacles, each with a small angel and trumpet
        pinnacle(bm, s * 7.75, 0.0, Z1, 11.6, 0.55, 0.5)
        angel(bm, s * 7.75, 0.0, Z1 + 11.4, 1.5, (s * 0.4, -1))
        prism(bm, (s * 7.75, -0.2, Z1 + 12.55), (s * 8.15, -0.75, Z1 + 13.0), 0.035, 0.08, n=5, mat=TRIM)
        pinnacle(bm, s * 6.9, 1.4, Z1, 9.6, 0.32, 0.55)
        angel(bm, s * 6.9, 1.4, Z1 + 9.4, 1.1, (0, -1))
    # the tower
    box(bm, -3.4, -0.1, 3.4, 6.4, Z2, Z3 - 1.0, STONE)
    for du, dv in ((-1, 0), (1, 0), (-1, 1), (1, 1)):
        u, v = du * 3.3, 0.0 if dv == 0 else 6.3
        box(bm, u - 0.55, v - 0.55, u + 0.55, v + 0.55, Z2, Z3 - 0.6, STONE)
        box(bm, u - 0.65, v - 0.65, u + 0.65, v + 0.65, Z3 - 0.6, Z3 - 0.35, DARK)
        pinnacle(bm, u, v, Z3 - 0.4, 7.6, 0.32, 0.45)
        angel(bm, u, v, Z3 + 7.15, 0.9, (du, -1), wings=False)
    faces = [(Wall(bm, (0, -0.1), (1, 0), (0, -1)), 0.0), (Wall(bm, (3.4, 3.15), (0, 1), (1, 0)), 0.0), (Wall(bm, (-3.4, 3.15), (0, -1), (-1, 0)), 0.0),
             (Wall(bm, (0, 6.4), (-1, 0), (0, 1)), 0.0)]
    for i, (G, c) in enumerate(faces):
        window(G, 0.0, 2.7, Z2 + 1.4, 23.9, 0.06, lights=4, rose=False)
        for s in (-1, 1):
            for k in range(4):
                G.bar(s * (1.75 + 0.3 * k), Z2 + 1.6, s * (1.75 + 0.3 * k), 26.0, 0.09, 0.12)
            G.bar(s * 1.65, 26.0, s * 2.75, 26.0, 0.14, 0.16)
        gable(G, 0.0, 3.7, 25.0, 6.4, 0.32, STONE, 0.24)
        G.disc(0.0, 26.55, 0.95, 0.4, TRIM, 20)
        G.ring(0.0, 26.55, 1.05, 0.16, 0.48, TRIM, 20)
        if i < 3:
            for k in range(12):
                t = 2 * math.pi * k / 12
                G.bar(0.6 * math.sin(t), 26.55 + 0.6 * math.cos(t), 0.76 * math.sin(t), 26.55 + 0.76 * math.cos(t), 0.06, 0.42, DARK, 0.03)
            clocks.append((G.p(0.0, 26.55, 0.44), G.n))
        pierced(G, -2.7, 2.7, Z3 - 0.9, Z3 - 0.1, 0.2, 0.55, 0.1)
    # the lantern (eight sides, tall open arches), the crown of small pinnacles and the slender openwork spire
    cv = 3.15
    ring8 = lambda r, z, k: V((r * math.cos(math.radians(45 * k)), cv + r * math.sin(math.radians(45 * k)), z))
    lathe(bm, [(2.3, Z3 - 1.0), (2.3, Z3 - 0.4), (1.55, Z3 - 0.4), (1.55, 33.5), (1.85, 33.7), (1.85, 34.0), (1.2, 34.2), (1.15, 34.7)], 0, cv, 8, STONE, False)
    for k in range(8):
        pa, pb = ring8(1.55, 0, k), ring8(1.55, 0, k + 1)
        d = (pb - pa).normalized()
        G = Wall(bm, ((pa.x + pb.x) / 2, (pa.y + pb.y) / 2), (d.x, d.y), (d.y, -d.x))
        window(G, 0.0, 0.78, Z3 + 0.6, 32.0, 0.02, lights=1, rose=False, frame=0.16)
        p = ring8(1.75, 0, k)
        pinnacle(bm, p.x, p.y, 31.6, 4.6, 0.13)                            # the ring of small pinnacles round the spire's foot
        for z in (34.0, 34.75):
            prism(bm, ring8(1.8, z, k), ring8(1.8, z, k + 1), 0.08, n=4, mat=TRIM, smooth=False)
    # the spire: eight white ribs, rings, and narrow stone panels with an open slot down each face
    lv = [(34.7, 1.15), (36.6, 0.91), (38.5, 0.68), (40.4, 0.45), (42.6, 0.17)]
    for k in range(8):
        for i, ((z0, r0), (z1, r1)) in enumerate(zip(lv, lv[1:])):
            a0, b0, a1, b1 = ring8(r0, z0, k), ring8(r0, z0, k + 1), ring8(r1, z1, k), ring8(r1, z1, k + 1)
            for t0, t1 in ((0.0, 0.33), (0.67, 1.0)):
                q = [a0.lerp(b0, t0), a0.lerp(b0, t1), a1.lerp(b1, t1), a1.lerp(b1, t0)]
                bm.faces.new([bm.verts.new(x) for x in q]).material_index = STONE
            prism(bm, a0, a1, 0.085, n=4, mat=TRIM, smooth=False)
            prism(bm, a0, b0, 0.06, n=4, mat=TRIM, smooth=False)
            prism(bm, a0.lerp(a1, 0.5), b0.lerp(b1, 0.5), 0.04, n=4, mat=TRIM, smooth=False)
    lathe(bm, [(0.55, 34.7), (0.06, 42.4)], 0, cv, 8, DARK, False)          # the shade inside the open spire
    lathe(bm, [(0.17, 42.6), (0.34, 42.85), (0.12, 43.1), (0.09, 43.4), (0.27, 43.6), (0.05, 43.85)], 0, cv, 8, TRIM)
    box(bm, -0.07, cv - 0.07, 0.07, cv + 0.07, 43.75, TOP, TRIM)
    box(bm, -0.46, cv - 0.07, 0.46, cv + 0.07, 44.35, 44.5, TRIM)
    for s in (-1, 1):                                        # the flying bars from the tower's corner pinnacles
        F.bar(s * 3.2, Z3 + 1.6, s * 1.9, Z3 + 2.4, 0.22, 0.0, TRIM, 0.22)
        for i in range(4):
            F.disc(s * (2.05 + 0.33 * i), Z3 + 2.62 - 0.2 * i, 0.1, 0.0, TRIM, 5)


def sides(bm):
    """The two long walls: tall traceried windows below, flying struts and small windows above, the transept and its rose."""
    for s in (1, -1):
        # walls: a = distance from the front on the right side (u+), mirrored on the left
        origin = (s * HW, 0.0)
        F = Wall(bm, origin, (0, s), (s, 0))
        P = lambda v: s * v                                 # v -> a
        bay = [0.9, 4.9, 9.0, 13.1, 17.2, 19.2, 27.0]
        for v0, v1 in zip(bay[:4], bay[1:5]):
            c, w = (v0 + v1) / 2, v1 - v0
            window(F, P(c), 2.3, 1.5, 5.9, 0.0, lights=3)
            gable(F, P(c), 3.0, 7.75, 2.3, 0.16, STONE, 0.14)
            for i in range(7):
                x = v0 + 0.35 + (w - 0.7) * i / 6
                lo = 7.7 if abs(x - c) < 1.4 else 1.2
                F.bar(P(x), lo if abs(x - c) < 1.4 else 7.0, P(x), Z1 - 0.9, 0.08, 0.1)
        for v in bay[:5]:
            box(bm, s * HW - 0.55 if s > 0 else s * HW - 0.75, v - 0.42, s * HW + 0.75 if s > 0 else s * HW + 0.55, v + 0.42, 0.0, Z1, STONE)
            F.bar(P(v), 0.8, P(v), Z1 - 2.2, 0.12, 0.8)
            angel(bm, s * (HW + 0.95), v, 5.4, 1.5, (s, 0))
            box(bm, s * (HW + 0.95) - 0.32, v - 0.32, s * (HW + 0.95) + 0.32, v + 0.32, 5.15, 5.4, TRIM)
            pinnacle(bm, s * (HW + 0.7), v, 7.0, 2.6, 0.2)
            pinnacle(bm, s * (HW + 0.2), v, Z1, 4.6, 0.28, 0.55)
        a0, a1 = sorted((P(0.0), P(19.2)))
        F.bar(a0, Z1 - 0.15, a1, Z1 - 0.15, 0.55, 0.55, STONE)
        F.bar(a0, Z1 + 0.16, a1, Z1 + 0.16, 0.14, 0.62)
        pierced(F, a0, a1, Z1 + 0.3, Z1 + 1.35, 0.2, 1.1)
        # the clerestory stands back; struts fly from the piers to it
        G = Wall(bm, (s * 5.4, 0.0), (0, s), (s, 0))
        for v0, v1 in zip(bay[:4], bay[1:5]):
            c = (v0 + v1) / 2
            window(G, s * c, 1.7, 11.4, 13.9, 0.0, lights=2)
            gable(G, s * c, 2.3, 15.5, 2.2, 0.14, STONE, 0.13)
        for v in bay[1:5]:
            p0, p1 = V((s * (HW + 0.1), v, 11.9)), V((s * 5.5, v, 15.2))
            prism(bm, p0, p1, 0.24, n=4, mat=STONE, smooth=False, cap=True, turn=math.pi / 4)
            prism(bm, p0 + V((0, 0, 0.34)), p1 + V((0, 0, 0.34)), 0.11, n=4, mat=TRIM, smooth=False, cap=True)
            box(bm, s * 5.4 - 0.4, v - 0.35, s * 5.4 + 0.4, v + 0.35, 10.4, 16.8, STONE)
            pinnacle(bm, s * 5.6, v, 16.8, 3.4, 0.26)
        a0, a1 = sorted((s * 0.0, s * 19.2))
        G.bar(a0, 16.75, a1, 16.75, 0.45, 0.4, STONE)
        for i in range(30):                                  # the white crest along the roof
            v = 6.8 + 12.2 * i / 29
            G.bar(s * v, 16.95, s * v, 17.75, 0.1, 0.34)
            G.line([(s * v - 0.2, 17.25), (s * v, 17.65), (s * v + 0.2, 17.25)], 0.09, 0.34)
        G.bar(s * 6.8, 17.05, s * 19.0, 17.05, 0.14, 0.42)
        # the transept: a square front with the side rose, a door below
        T = Wall(bm, (s * 8.3, 0.0), (0, s), (s, 0))
        window(T, s * 23.1, 2.2, 0.0, 4.6, 0.0, lights=2, rose=False)
        T.face([(s * 23.1 - 0.95, 0.0), (s * 23.1 + 0.95, 0.0), (s * 23.1 + 0.95, 4.2), (s * 23.1 - 0.95, 4.2)], 0.1, WOOD)
        gable(T, s * 23.1, 3.6, 5.6, 3.9, 0.35)
        T.disc(s * 23.1, 7.8, 0.4, 0.5, GOLD, 12)
        for i in range(22):
            v = 19.7 + 6.9 * i / 21
            if abs(v - 23.1) > 1.9:
                T.bar(s * v, 1.2, s * v, Z1 - 0.9, 0.09, 0.1)
        a0, a1 = sorted((s * 19.2, s * 27.0))
        T.bar(a0, Z1 - 0.15, a1, Z1 - 0.15, 0.55, 0.55, STONE)
        pierced(T, a0, a1, Z1 + 0.3, Z1 + 1.35, 0.2, 1.1)
        rose(T, s * 23.1, 14.6, 2.35, 0.0)
        T.bar(a0, 17.9, a1, 17.9, 0.5, 0.5, STONE)
        pierced(T, a0, a1, 18.2, 19.1, 0.25, 0.75, 0.1)
        for v in (19.3, 26.9):
            box(bm, min(s * 7.3, s * 8.7), v - 0.5, max(s * 7.3, s * 8.7), v + 0.5, 0.0, 18.2, STONE)
            pinnacle(bm, s * 8.1, v, 18.2, 5.0, 0.36)
            T.bar(s * v, 0.8, s * v, Z1 - 1.5, 0.12, 0.45)


def body(bm):
    box(bm, -HW, 0.0, HW, DEPTH, -0.4, Z1, STONE)            # aisles and nave
    box(bm, -5.4, 0.25, 5.4, DEPTH - 0.3, Z1, 16.9, STONE)
    box(bm, -8.3, 19.2, 8.3, 27.0, 0.0, 18.0, STONE)
    loft(bm, [rect(0, 13.4, 10.2, 26.0, 16.9), rect(0, 13.4, 1.0, 24.6, 18.2)], ROOF)
    for s in (-1, 1):
        loft(bm, [[V((s * 5.4, 6.5, 11.5)), V((s * 7.9, 6.5, 10.35)), V((s * 7.9, 19.0, 10.35)), V((s * 5.4, 19.0, 11.5))],
                  [V((s * 5.4, 6.5, 11.65)), V((s * 7.9, 6.5, 10.5)), V((s * 7.9, 19.0, 10.5)), V((s * 5.4, 19.0, 11.65))]], ROOF)
    # the small chapel wing on the left, against the rock
    box(bm, -14.6, 10.0, -7.9, 21.0, -0.5, 7.4, STONE)
    F = Wall(bm, (-11.25, 10.0), (1, 0), (0, -1))
    for a in (-2.1, 0.0, 2.1):
        window(F, a, 1.15, 0.8, 2.3, 0.0, lights=2, rose=False, frame=0.14)
        window(F, a, 1.15, 4.0, 5.4, 0.0, lights=2, rose=False, frame=0.14)
    F.bar(-3.35, 3.6, 3.35, 3.6, 0.25, 0.25, TRIM)
    F.bar(-3.35, 7.35, 3.35, 7.35, 0.35, 0.35, STONE)
    for i in range(11):
        F.bar(-3.2 + 0.64 * i, 7.5, -3.2 + 0.64 * i, 8.2, 0.1, 0.2)
        F.disc(-3.2 + 0.64 * i, 8.25, 0.11, 0.22, TRIM, 6)
    F.bar(-3.35, 7.75, 3.35, 7.75, 0.1, 0.18)


def hands(name, at, n, mat, length, wid, lift):
    """A clock hand pointing to 12, lying on the dial."""
    bm = bmesh.new()
    up = V((0, 0, 1))
    side = up.cross(n).normalized()
    c = at + n * lift
    pts = [c - up * length * 0.18 - side * wid, c - up * length * 0.18 + side * wid, c + up * length + side * wid * 0.25, c + up * length - side * wid * 0.25]
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.normal_update()
    if f.normal.dot(n) < 0:
        f.normal_flip()
    f.material_index = 0
    return done(name, bm, [mat], BR, AT)


def church():
    bm, clocks = bmesh.new(), []
    body(bm)
    front(bm, clocks)
    sides(bm)
    mm = mats()
    o = done("LL_church", bm, mm, BR, AT)
    M = Matrix.Rotation(-math.radians(BR), 3, "Z")
    for i, (p, n) in enumerate(clocks):
        hh = hands("LL_clock_h%d" % i, p, n, mm[DARK], 0.48, 0.07, 0.04)
        mh = hands("LL_clock_m%d" % i, p, n, mm[DARK], 0.72, 0.045, 0.08)
        q, nn = M @ p, M @ n
        pf.clock(hh, mh, (AT[0] + q.x, AT[1] + q.y, q.z), tuple(nn))
    return o


# ------------------------------------------------------------------ the bridge and the block under the church
BW = 8.5
V0, VB = -33.5, 3.8
ARCHES = [(-23.3, 7.0), (-5.9, 7.0)]          # centre and radius of the two round arches
SPRING = -8.8
FOOT = -34.0


def soffit(v):
    for c, r in ARCHES:
        if abs(v - c) < r:
            return SPRING + math.sqrt(max(0.0, r * r - (v - c) ** 2))
    return None


def bridge():
    BST, BTR, BDARK, BRICK, PAVE = range(5)
    s_ = pf.simple_mat
    mm = [s_("LL_stone_bridge", (0.23, 0.228, 0.215), 0.85), s_("LL_trim_bridge", (0.50, 0.49, 0.45), 0.75), s_("LL_dark_b", (0.015, 0.015, 0.018), 0.9),
          s_("LL_brick_arch", (0.23, 0.11, 0.06), 0.9), s_("LL_paving_deck", (0.29, 0.27, 0.235), 0.92)]
    bm = bmesh.new()

    def quad(p, mat, n=None):
        f = bm.faces.new([bm.verts.new(q) for q in p])
        f.material_index = mat
        if n is not None:
            f.normal_update()
            if f.normal.dot(V(n)) < 0:
                f.normal_flip()
        return f
    # the two faces of the bridge, column by column, with the arches left open
    cuts = sorted(set([V0, VB] + [c + r * s for c, r in ARCHES for s in (-1, 1)] + [c - r * math.cos(math.pi * i / 28) for c, r in ARCHES for i in range(29)]))
    for a, b in zip(cuts, cuts[1:]):
        m = (a + b) / 2
        open_ = soffit(m) is not None
        za, zb = (soffit(min(max(a, m - 99), b)) if open_ else FOOT), (soffit(b) if open_ else FOOT)
        if open_:
            za = soffit(a) if soffit(a) is not None else SPRING
            zb = zb if zb is not None else SPRING
        for u in (-BW, BW):
            quad([(u, a, za), (u, b, zb), (u, b, 0.0), (u, a, 0.0)], BST, (1 if u > 0 else -1, 0, 0))
        if open_:
            quad([(-BW, a, za), (-BW, b, zb), (BW, b, zb), (BW, a, za)], BRICK, (0, 0, -1))
    for c, r in ARCHES:
        for s in (-1, 1):
            v = c + s * r
            quad([(-BW, v, FOOT), (BW, v, FOOT), (BW, v, SPRING), (-BW, v, SPRING)], BST, (0, -s, 0))
        for u, n in ((-BW, -1), (BW, 1)):                          # the ring of long stones round each arch
            F = Wall(bm, (u, 0), (0, n), (n, 0))
            pts = [(n * (c - (r + 0.5) * math.cos(math.pi * i / 24)), SPRING + (r + 0.5) * math.sin(math.pi * i / 24)) for i in range(25)]
            F.line(pts, 0.95, 0.16, BTR)
            for i in range(25):
                t = math.pi * i / 24
                F.bar(n * (c - r * math.cos(t)), SPRING + r * math.sin(t), n * (c - (r + 0.98) * math.cos(t)), SPRING + (r + 0.98) * math.sin(t), 0.08, 0.19, BST)
    quad([(-BW, V0, FOOT), (BW, V0, FOOT), (BW, V0, 0), (-BW, V0, 0)], BST, (0, -1, 0))
    # pier buttresses, cornices and the deck
    for u, n in ((-BW, -1), (BW, 1)):
        F = Wall(bm, (u, 0), (0, n), (n, 0))
        box(bm, u + n * 0.0 - 0.35, -16.1, u + 0.35, -13.1, FOOT, SPRING - 0.2, BST)
        box(bm, u - 0.5, -16.3, u + 0.5, -12.9, SPRING - 0.2, SPRING + 0.25, BTR)
        box(bm, u - 0.6, -16.4, u + 0.6, -12.8, FOOT, -27.0, BST)
        F.bar(n * V0, -0.35, n * VB, -0.35, 0.55, 0.42, BTR)
        # the niche with its white figure between the arches
        F.face([(n * -15.6, -6.0), (n * -13.6, -6.0)] + arch_pts(n * -14.6, 2.0, -3.2)[::-1], 0.05, BDARK)
        F.line([(n * -14.6 - 1.0, -6.0)] + arch_pts(n * -14.6, 2.0, -3.2) + [(n * -14.6 + 1.0, -6.0)], 0.28, 0.4, BTR)
        box(bm, u + n * 0.3 - 0.35, -15.5, u + n * 0.3 + 0.35, -13.7, -6.35, -5.95, BTR)
        angel(bm, u + n * 0.34, -14.6, -5.95, 3.1, (n, 0), mat=5 if False else BTR, wings=False)
        F.slab([(n * -15.4, -1.1), (n * -13.8, -1.1), (n * -13.8, -0.65), (n * -15.4, -0.65)], 0.15, 0.15, BTR)
    # deck: the bridge, and the terrace round the church front
    box(bm, -BW - 0.25, V0, BW + 0.25, VB, -0.5, 0.0, PAVE)
    box(bm, -BW - 0.8, -2.2, BW + 0.8, 0.1, -0.7, -0.02, PAVE)
    # the block under the church, down to the river path
    box(bm, -BW, VB, BW, 27.5, FOOT, -0.45, BST)
    box(bm, -9.3, 0.1, 9.3, 27.5, -0.9, -0.03, PAVE)
    for u, n in ((-BW, -1), (BW, 1)):
        F = Wall(bm, (u, 0), (0, n), (n, 0))
        P = lambda v: n * v
        lo, hi = sorted((P(VB), P(27.5)))
        for z, w_, out in ((-0.75, 0.5, 0.5), (-12.4, 0.5, 0.45), (-16.9, 0.4, 0.4)):
            F.bar(lo, z, hi, z, w_, out, BTR)
        for v in (4.4, 10.4, 20.8, 26.8):
            box(bm, u - 0.55, v - 0.6, u + 0.55, v + 0.6, FOOT, -0.9, BST)
            box(bm, u - 0.75, v - 0.75, u + 0.75, v + 0.75, FOOT, -27.5, BST)
        for v in (7.4, 15.6, 23.8):                                  # three tall windows of three lights each
            F.face([(P(v) - 1.85, -11.0), (P(v) + 1.85, -11.0), (P(v) + 1.85, -5.6), (P(v) - 1.85, -5.6)], 0.01, BST)
            for k in (-1, 0, 1):
                top = -5.6 if k == 0 else -6.4
                F.face([(P(v) + k * 1.15 - 0.42, -11.0), (P(v) + k * 1.15 + 0.42, -11.0)] + arch_pts(P(v) + k * 1.15, 0.84, top)[::-1], 0.05, BDARK)
                F.line([(P(v) + k * 1.15 - 0.42, -11.0)] + arch_pts(P(v) + k * 1.15, 0.84, top) + [(P(v) + k * 1.15 + 0.42, -11.0)], 0.2, 0.22, BTR)
            F.line([(P(v) + 2.05 * math.cos(math.pi * i / 14), -5.9 + 2.05 * math.sin(math.pi * i / 14)) for i in range(15)], 0.28, 0.2, BTR)
            F.bar(P(v) - 2.1, -11.25, P(v) + 2.1, -11.25, 0.3, 0.3, BTR)
        for v in (7.4, 15.6, 23.8):
            F.face([(P(v) - 0.55, -15.9), (P(v) + 0.55, -15.9)] + [(P(v) - 0.55 * math.cos(math.pi * i / 10) if n > 0 else P(v) + 0.55 * math.cos(math.pi * i / 10), -14.5 + 0.55 * math.sin(math.pi * i / 10)) for i in range(10, -1, -1)], 0.05, BDARK)
            F.line([(P(v) + 0.72 * math.cos(math.pi * i / 10), -14.5 + 0.72 * math.sin(math.pi * i / 10)) for i in range(11)], 0.24, 0.16, BTR)
        for v in (13.6, 17.8):                                       # the two deep arches at the foot
            ring = [(P(v) + 1.7 * math.cos(math.pi * i / 14), -20.6 + 1.7 * math.sin(math.pi * i / 14)) for i in range(15)]
            F.face([(P(v) - 1.7, -27.0), (P(v) + 1.7, -27.0)] + ring, 0.05, BDARK)
            F.line([(P(v) + 1.7, -27.0)] + ring + [(P(v) - 1.7, -27.0)], 0.5, 0.35, BTR)
        F.bar(P(11.4), -27.2, P(20.0), -27.2, 0.4, 0.5, BTR)
    F = Wall(bm, (0, VB), (1, 0), (0, -1))                           # the side of the block seen through the near arch
    for a in (-5.0, 0.0, 5.0):
        F.face([(a - 0.6, -13.0), (a + 0.6, -13.0)] + arch_pts(a, 1.2, -10.8)[::-1], 0.05, BDARK)
        F.line([(a - 0.6, -13.0)] + arch_pts(a, 1.2, -10.8) + [(a + 0.6, -13.0)], 0.22, 0.2, BTR)
    # balustrades and the angels on their pedestals
    for u in (-BW, BW):
        balustrade(bm, [(u, V0, 0), (u, -2.4, 0), (u * 1.09, -1.6, 0), (u * 1.09, 0.4, 0), (u * 1.06, 11.0 if u > 0 else 9.8, 0)], 1.05, 0.5, 3.5, BST, BTR)
        for v in (-29.0, -22.0, -15.0, -8.2):
            box(bm, u - 0.42, v - 0.42, u + 0.42, v + 0.42, 0.0, 1.45, BST)
            box(bm, u - 0.52, v - 0.52, u + 0.52, v + 0.52, 1.45, 1.62, BTR)
            angel(bm, u, v, 1.62, 1.95, (-u, -2), mat=BTR)
    balustrade(bm, [(BW * 1.06, 14.6, 0), (BW * 1.06, 27.5, 0)], 1.05, 0.5, 3.5, BST, BTR)
    # the little spired shrine where the bridge meets the south-west bank
    box(bm, -12.6, -36.4, -9.6, -33.4, -6.0, 3.6, BST)
    F = Wall(bm, (-11.1, -33.4), (-1, 0), (0, 1))
    F.face([(-0.7, 0.0), (0.7, 0.0)] + arch_pts(0, 1.4, 1.9)[::-1], 0.05, BDARK)
    F.line([(-0.7, 0.0)] + arch_pts(0, 1.4, 1.9) + [(0.7, 0.0)], 0.2, 0.25, BTR)
    box(bm, -12.8, -36.6, -9.4, -33.2, 3.6, 3.9, BTR)
    for du in (-1, 1):
        for dv in (-1, 1):
            loft(bm, [rect(-11.1 + du * 1.4, -34.9 + dv * 1.4, 0.4, 0.4, 3.9), rect(-11.1 + du * 1.4, -34.9 + dv * 1.4, 0.04, 0.04, 5.6)], BTR)
    loft(bm, [rect(-11.1, -34.9, 2.0, 2.0, 3.9), rect(-11.1, -34.9, 1.5, 1.5, 6.2), rect(-11.1, -34.9, 0.1, 0.1, 10.6)], BTR)
    box(bm, -11.16, -34.96, -11.04, -34.84, 10.4, 11.5, BTR)
    box(bm, -11.45, -34.96, -10.75, -34.84, 11.0, 11.12, BTR)
    return done("LL_bridge", bm, mm, BR, AT)
