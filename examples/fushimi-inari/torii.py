"""One torii, built once per variant and then instanced: leaning round posts on black bases, tie beam and wedges,
centre strut, the two lintels with upturned ends and a black cap, and a column of writing on the uphill face."""
import math, random
import bmesh
from mathutils import Vector as V
import kanji

VER, BLK, STONE, HI = 0, 1, 2, 3


def _face(bm, pts, m, smooth=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = m, smooth


def _tube(bm, rings, n, m, cap=False, smooth=True, hi=()):
    """rings: (cy, z, r), bottom to top."""
    R = [[bm.verts.new((r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for cy, z, r in rings]
    for A, B in zip(R, R[1:]):
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((A[i], A[j], B[j], B[i]))
            f.material_index, f.smooth = (HI if i in hi else m), smooth
    if cap:
        f = bm.faces.new(R[-1])
        f.material_index = m


def _beam(bm, half, z0, z1, depth, lift, m, slant=0.0, n=6):
    """A beam across the gate (along y), its ends turned up by `lift`, cut on a slant (the top longer than the bottom)."""
    sec = []
    for i in range(n + 1):
        u = -1 + 2 * i / n
        up = lift * abs(u) ** 3
        yt, yb = u * half, u * (half - slant)
        sec.append([V((-depth / 2, yb, z0 + up)), V((depth / 2, yb, z0 + up)), V((depth / 2, yt, z1 + up)), V((-depth / 2, yt, z1 + up))])
    R = [[bm.verts.new(p) for p in s] for s in sec]
    for A, B in zip(R, R[1:]):
        for i in range(4):
            j = (i + 1) % 4
            f = bm.faces.new((A[i], B[i], B[j], A[j]))
            f.material_index = m
    for ring in (R[0], R[-1][::-1]):
        f = bm.faces.new(ring)
        f.material_index = m


def box(bm, x0, y0, z0, x1, y1, z1, m):
    p = [V((x, y, z)) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        _face(bm, [p[i] for i in q], m)


def _writing(bm, rng, cy, r, H, inward, words, size):
    """One straight column of characters round the +x side of a post, turned `inward` towards the path.
    words: the characters top to bottom."""
    R = r + 0.006
    t0 = inward * math.radians(38)
    pitch = size * 1.12
    z = 0.72 * H
    for ch in words:
        z -= pitch
        if z < 0.22 * H:
            break
        for stroke in kanji.GLYPHS[ch]:
            pts = [stroke[0]]
            for (x0, y0), (x1, y1) in zip(stroke, stroke[1:]):           # short pieces, so a stroke follows the round post
                k = max(1, int(math.ceil(abs(x1 - x0) / 3.5)))
                pts += [(x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k) for i in range(1, k + 1)]
            n = len(pts) - 1
            side = []
            for i, (x, y) in enumerate(pts):
                ax, ay = pts[max(i - 1, 0)]
                bx, by = pts[min(i + 1, n)]
                d = math.hypot(bx - ax, by - ay) or 1.0
                w = 0.40 * (1.2 - 0.5 * i / n)                         # a brush presses hardest where it starts
                ox, oy = -(by - ay) / d * w, (bx - ax) / d * w
                side.append(((x + ox, y + oy), (x - ox, y - oy)))
            def put(q):
                t = t0 + (q[0] - 5) / 10 * size / R
                return V((R * math.cos(t), cy + R * math.sin(t), z + q[1] / 10 * size))
            for (a0, a1), (b0, b1) in zip(side, side[1:]):
                _face(bm, [put(a1), put(b1), put(b0), put(a0)], BLK)


def column(rng, left):
    """What one post says: "dedicated" on one, the date it was put up on the other."""
    if left:
        return ["奉", "納"]
    year = rng.choice(["平成" + rng.choice(["八", "十"]), "平成二" + rng.choice(["一", "三", "五", "六"]), "令和" + rng.choice(["元", "二", "三", "四", "五", "六", "八"])])
    return list(year + "年" + rng.choice(kanji.MONTHS) + "月吉日建之")


def torii(bm, c, H, r, sides=8, seed=1, marks=True, footing=False, plaque=False, detail=True):
    """c: post centres apart; H: ground to the top of the black cap; r: post radius. Posts at y = +-c/2."""
    rng = random.Random(seed)
    top = H - r * 2.15
    lean = 0.022 * H
    for s in (-1, 1):
        y0, y1 = s * c / 2, s * (c / 2 - lean)
        at = lambda z: y0 + (y1 - y0) * z / top
        # the facets that face along the path and catch the light
        lit = {i for i in range(sides) if abs(math.cos(2 * math.pi * (i + 0.5) / sides)) < 0.45 and -s * math.sin(2 * math.pi * (i + 0.5) / sides) > 0} if marks else ()
        _tube(bm, [(at(-0.35), -0.35, r), (y1, top, r * 0.92)], sides, VER, hi=lit)
        bh = 0.17 * H
        _tube(bm, [(at(-0.35), -0.35, r * 1.2), (at(bh), bh, r * 1.17), (at(bh), bh + r * 0.18, r * 1.0)], sides, BLK, smooth=True)
        if footing:
            _tube(bm, [(y0, -0.3, r * 1.75), (y0, 0.07, r * 1.65), (y0, 0.10, r * 1.2)], sides, STONE, smooth=False)
        if detail:                                                  # wedges where the tie beam passes through
            zn = 0.755 * H
            box(bm, -r * 0.42, at(zn) + s * r * 0.75, zn + r * 0.62, r * 0.42, at(zn) + s * r * 1.75, zn + r * 1.25, VER)
        if marks:
            words = column(rng, s < 0)
            size = min(r * 1.7, 0.47 * H / len(words)) * (1.25 if s < 0 else 1.0)
            _writing(bm, rng, at(0.48 * H), r * 0.97, H, -s, words, size)
    zn = 0.755 * H
    _beam(bm, c / 2 + r * 2.4, zn - r * 0.65, zn + r * 0.65, r * 1.05, 0.0, VER, n=1)              # nuki
    box(bm, -r * 0.4, -r * 0.62, zn + r * 0.65, r * 0.4, r * 0.62, top + 0.02, VER)                 # gakuzuka
    half = c / 2 + r * 2.2 + 0.085 * c
    lift = 0.060 * c + 0.4 * r
    _beam(bm, half, top, top + r * 1.25, r * 1.85, lift, VER, slant=r * 0.7)                        # shimagi
    _beam(bm, half + r * 0.9, top + r * 1.25, top + r * 2.15, r * 2.5, lift * 1.12, BLK, slant=r * 0.8)  # kasagi, black
    if plaque:
        box(bm, -r * 0.65, -r * 1.25, zn + r * 0.35, r * 0.65, r * 1.25, top + r * 0.4, BLK)
        box(bm, -r * 0.72, -r * 0.95, zn + r * 0.65, r * 0.72, r * 0.95, top + r * 0.15, STONE)
