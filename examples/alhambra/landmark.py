"""The Alhambra, Granada. Plans from OpenStreetMap (plan.json), ground from Spain's 5 m laser survey (dem.py),
heights of the Torre de Comares, Torre de la Vela, Torre del Homenaje and the Palace of Charles V from published figures,
everything else by eye from refs/ (the Mirador de San Nicolas views above all).
x east, y north, z up; z = 0 is the ground at the pin, about 778 m above the sea."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V
from mathutils.geometry import tessellate_polygon
import pf_core as pf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import *

PLAN = json.load(open(os.path.join(HERE, "plan.json")))
rnd = random.Random(11)
UP = V((0, 0, 1))
KEEP_OUT = []
FLOOR = -5.0                                   # the floor of the Nasrid courts (the survey gives 772 to 773 m)
MEASURES = {}

EARTH, EARTH2, EARTH3, BRICK, TILE, TILE2, RIB, STONE, STONE2, CHURCH, MARBLE, WIN, WOOD, SLATE, PLASTER, WHITE, GOLD, POOL, HEDGE, GRAVEL, GLASS, ZELL, ZELL2 = range(23)


def materials():
    warm = (1.0, 0.50, 0.16)
    def e(name, rgb, k, rough=0.92):
        return mat(name, rgb, rough, 0.0, warm, k * 0.14)
    return [e("al_earth", (0.62, 0.315, 0.105), 0.20), e("al_earth_pale", (0.66, 0.44, 0.19), 0.18), e("al_earth_red", (0.50, 0.21, 0.07), 0.18),
            e("al_brick", (0.50, 0.225, 0.085), 0.16), mat("al_tile", (0.23, 0.115, 0.066), 0.9), mat("al_tile_b", (0.29, 0.165, 0.092), 0.9), mat("al_tile_rib", (0.37, 0.22, 0.125), 0.85),
            e("al_stone", (0.62, 0.45, 0.22), 0.20), e("al_stone_rough", (0.52, 0.35, 0.16), 0.18), e("al_church", (0.62, 0.47, 0.30), 0.20),
            mat("al_marble", (0.62, 0.59, 0.53), 0.5), mat("al_window", (0.022, 0.016, 0.012), 0.6, 0.0, (1.0, 0.60, 0.24), 0.9), mat("al_wood", (0.085, 0.040, 0.018), 0.8),
            mat("al_slate", (0.055, 0.062, 0.075), 0.6), e("al_plaster", (0.66, 0.52, 0.35), 0.22), e("al_white", (0.76, 0.72, 0.62), 0.14),
            mat("al_gold", (0.75, 0.48, 0.12), 0.35, 0.6), mat("al_pool", (0.02, 0.085, 0.075), 0.08), mat("al_hedge", (0.030, 0.085, 0.020), 0.95), mat("al_gravel", (0.40, 0.30, 0.19), 0.95),
            mat("al_glass", (0.006, 0.008, 0.012), 0.22), mat("al_zellige", (0.016, 0.095, 0.105), 0.35), mat("al_zellige_b", (0.42, 0.22, 0.05), 0.4)]


def P2(p):
    return V((p[0], p[1], 0.0))


def ring(name):
    p = [P2(q) for q in PLAN[name]]
    if (p[0] - p[-1]).length < 0.05:
        p = p[:-1]
    if sum(a.x * b.y - b.x * a.y for a, b in zip(p, p[1:] + p[:1])) < 0:
        p = p[::-1]                                                       # anticlockwise: outward normal is (dy, -dx)
    return p


def centre(p):
    return sum(p, V((0, 0, 0))) / len(p)


def face(bm, pts, m, sm=False):
    f = bm.faces.new([bm.verts.new(q) for q in pts])
    f.material_index, f.smooth = m, sm
    return f


def flat(bm, p, z, m):
    for t in tessellate_polygon([p]):
        q = [V((p[i].x, p[i].y, z)) for i in t]
        if (q[1] - q[0]).cross(q[2] - q[0]).z < 0:
            q = q[::-1]
        face(bm, q, m)


def prismp(bm, p, z0, z1, m, top=None, bottom=False):
    for a, b in zip(p, p[1:] + p[:1]):
        face(bm, [V((a.x, a.y, z0)), V((b.x, b.y, z0)), V((b.x, b.y, z1)), V((a.x, a.y, z1))], m)
    flat(bm, p, z1, m if top is None else top)
    if bottom:
        flat(bm, p, z0, m)


def low(p, step=3.0):
    v = []
    for a, b in zip(p, p[1:] + p[:1]):
        n = max(1, int((b - a).length / step))
        v += [pf.gz(*(a.lerp(b, i / n))[:2]) for i in range(n)]
    c = centre(p)
    return min(v + [pf.gz(c.x, c.y)])


def obb(p):
    """The smallest box round a footprint: centre, long axis, half length, half width."""
    best = None
    for a, b in zip(p, p[1:] + p[:1]):
        if (b - a).length < 1.5:
            continue
        u = (b - a).normalized()
        v = V((-u.y, u.x, 0))
        s, t = [q.dot(u) for q in p], [q.dot(v) for q in p]
        area = (max(s) - min(s)) * (max(t) - min(t))
        if best is None or area < best[0]:
            best = (area, u, v, min(s), max(s), min(t), max(t))
    _, u, v, s0, s1, t0, t1 = best
    c = u * ((s0 + s1) / 2) + v * ((t0 + t1) / 2)
    L, W = (s1 - s0) / 2, (t1 - t0) / 2
    if W > L:
        u, L, W = v, W, L
    return c, u, L, W


def roof(bm, c, u, L, W, z, rise=None, over=0.55, m=None, pyramid=False):
    """A clay tile hip roof: four slopes, the rounded ribs of the tile courses running down them, ridge and hip tiles."""
    v = V((-u.y, u.x, 0))
    m = rnd.choice((TILE, TILE, TILE2)) if m is None else m
    L, W = L + over, W + over
    rise = W * 0.42 if rise is None else rise
    r = 0.0 if pyramid else max(0.0, L - W)
    z0 = z - 0.12
    K = [c + u * a + v * b + UP * z0 for a, b in ((-L, -W), (L, -W), (L, W), (-L, W))]
    R0, R1 = c - u * r + UP * (z0 + rise), c + u * r + UP * (z0 + rise)
    face(bm, [K[0], K[1], R1] + ([R0] if r > 0.01 else []), m)
    face(bm, [K[2], K[3], R0] + ([R1] if r > 0.01 else []), m)
    face(bm, [K[1], K[2], R1], m)
    face(bm, [K[3], K[0], R0], m)
    face(bm, K[::-1], WOOD)
    # ribs: one every 0.9 m along each eave, straight up the slope to the ridge or the hip
    for e0, e1, inward, depth, half in ((K[0], K[1], v, W, L), (K[2], K[3], -v, W, L), (K[1], K[2], -u, L - r, W), (K[3], K[0], u, L - r, W)):
        length = (e1 - e0).length
        along = (e1 - e0) / length
        n = int(length / 0.95)
        for i in range(1, n + 1):
            s = i * length / (n + 1)
            k = min(1.0, min(s, length - s) / max(W, 0.01)) if r > 0.01 or W <= L else 1.0
            if pyramid or r < 0.01:
                k = max(0.0, 1.0 - abs(s - length / 2) / (length / 2))
            if k < 0.12:
                continue
            a = e0 + along * s + UP * 0.02
            b = a + inward * (depth * k) + UP * (rise * k)
            lift = UP * 0.16
            face(bm, [a - along * 0.17, a + lift, b + lift, b - along * 0.17], RIB, True)
            face(bm, [a + lift, a + along * 0.17, b + along * 0.17, b + lift], RIB, True)
    if r > 0.01:
        pf.beam(bm, R0 + UP * 0.08, R1 + UP * 0.08, 0.45, 0.32, mat=RIB)
    for k, h in ((0, R0), (1, R1), (2, R1), (3, R0)):
        pf.beam(bm, K[k] + UP * 0.08, h + UP * 0.08, 0.34, 0.24, mat=RIB)


def arch_pts(w, h, n=8, shoe=False):
    """Outline of a round-headed opening, base at 0, counter-clockwise from the left foot."""
    r = w / 2
    s = h - r
    if shoe:                                                               # the horseshoe arch: a little more than half round
        a0 = -0.42
        return [(-r * math.cos(a0), 0.0)] + [(r * math.cos(a0 + (math.pi - 2 * a0) * i / n), s + r * math.sin(a0 + (math.pi - 2 * a0) * i / n)) for i in range(n + 1)][::1] + [(r * math.cos(a0), 0.0)]
    return [(w / 2, 0.0)] + [(r * math.cos(math.pi * i / n), s + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(-w / 2, 0.0)]


def window(bm, o, n, w, h, frame=EARTH2, deep=0.24, round_=True, shoe=False, pane=WIN):
    """A window with depth: a dark opening a hair off the wall and a frame standing proud round it, with a sill."""
    t = V((-n.y, n.x, 0))
    P = lambda a, c, d: o + t * a + UP * c + n * d
    if round_:
        pts = arch_pts(w, h, 8, shoe)
    else:
        pts = [(w / 2, 0), (w / 2, h), (-w / 2, h), (-w / 2, 0)]
    face(bm, [P(a, c, 0.05) for a, c in pts], pane)
    b = 0.24
    out = [(a * (1 + 2 * b / w), c + (b if c > 0.01 else 0.0)) for a, c in pts]
    for i in range(len(pts) - 1):
        a0, a1, b0, b1 = pts[i], pts[i + 1], out[i], out[i + 1]
        face(bm, [P(*a0, deep), P(*b0, deep), P(*b1, deep), P(*a1, deep)], frame)
        face(bm, [P(*a0, 0.04), P(*a0, deep), P(*a1, deep), P(*a1, 0.04)], WOOD if not round_ else EARTH3)
        face(bm, [P(*b0, deep), P(*b0, 0.0), P(*b1, 0.0), P(*b1, deep)], frame)
    pf.beam(bm, P(-w / 2 - 0.3, -0.1, 0.16), P(w / 2 + 0.3, -0.1, 0.16), 0.32, 0.2, mat=frame)


def windows_along(bm, p, z, w, h, gap, frame=EARTH2, every=None, round_=True, margin=1.2, edges=None):
    for k, (a, b) in enumerate(zip(p, p[1:] + p[:1])):
        if edges is not None and k not in edges:
            continue
        L = (b - a).length
        n = int((L - 2 * margin) / gap)
        if n < 1:
            continue
        d = (b - a) / L
        nn = V((d.y, -d.x, 0))
        for i in range(n):
            if every and rnd.random() > every:
                continue
            window(bm, a + d * (L / 2 + (i - (n - 1) / 2) * gap) + UP * z, nn, w, h, frame, round_=round_)


def merlons(bm, p, z, m, step=1.55, w=0.8, h=1.0, cap=0.5, inset=0.35):
    """The battlements: blocks with little pyramid caps along each edge."""
    for a, b in zip(p, p[1:] + p[:1]):
        L = (b - a).length
        if L < 1.0:
            continue
        d = (b - a) / L
        nn = V((d.y, -d.x, 0))
        n = max(1, int(round(L / step)))
        for i in range(n):
            o = a + d * ((i + 0.5) * L / n) - nn * inset + UP * z
            q = [o + d * (sx * w / 2) + nn * (sy * 0.32) for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
            top = [v + UP * h for v in q]
            for j in range(4):
                face(bm, [q[j], q[(j + 1) % 4], top[(j + 1) % 4], top[j]][::-1], m)
            if cap:
                tip = o + UP * (h + cap)
                for j in range(4):
                    face(bm, [top[(j + 1) % 4], top[j], tip], m)
            else:
                face(bm, top, m)


def shrink(p, d):
    out = []
    n = len(p)
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        n1 = V(((b - a).y, -(b - a).x, 0)).normalized()
        n2 = V(((c - b).y, -(c - b).x, 0)).normalized()
        k = n1 + n2
        k = k / max(0.35, 1 + n1.dot(n2))
        out.append(b - k * d)
    return out


def courses(bm, p, z0, z1, m):
    """Stains and repairs on rammed earth: flat patches of a paler or redder earth, a few centimetres proud."""
    for a, b in zip(p, p[1:] + p[:1]):
        L = (b - a).length
        if L < 3:
            continue
        d = (b - a) / L
        nn = V((d.y, -d.x, 0))
        for _ in range(int(L * (z1 - z0) / 95) + 1):
            w, h = rnd.uniform(1.0, min(6.0, L * 0.6)), rnd.uniform(0.35, 2.2)
            s = rnd.uniform(0.2, max(0.3, L - w - 0.2))
            z = rnd.uniform(z0, max(z0 + 0.1, z1 - h))
            o = a + d * s + nn * 0.035
            mm = rnd.choice([EARTH, EARTH2, EARTH2, EARTH3, BRICK])
            if mm != m:
                face(bm, [o + UP * z, o + d * w + UP * z, o + d * (w * rnd.uniform(0.6, 1.0)) + UP * (z + h), o + d * (w * rnd.uniform(0.0, 0.25)) + UP * (z + h * rnd.uniform(0.7, 1.0))], mm)


def tower(bm, p, top, m=EARTH, base=None, crown="merlons", wins=()):
    """A square tower: walls to the terrace, a parapet round it with battlements, windows per (height below top, width, height, count)."""
    base = low(p) - 1.5 if base is None else base
    deck = top - 2.2
    prismp(bm, p, base, deck, m, top=BRICK)
    prismp(bm, shrink(p, -0.14), base, base + 3.2, EARTH3 if m != EARTH3 else EARTH2)
    courses(bm, p, low(p) + 1, deck - 1, m)
    pin = shrink(p, 0.75)
    for a, b, c, d in zip(p, p[1:] + p[:1], pin[1:] + pin[:1], pin):
        for q0, q1, z0, z1 in ((a, b, deck, top - 1.2), (c, d, deck, top - 1.2)):
            face(bm, [V((q0.x, q0.y, z0)), V((q1.x, q1.y, z0)), V((q1.x, q1.y, z1)), V((q0.x, q0.y, z1))], m)
        face(bm, [V((a.x, a.y, top - 1.2)), V((b.x, b.y, top - 1.2)), V((c.x, c.y, top - 1.2)), V((d.x, d.y, top - 1.2))], m)
    for a, b in zip(p, p[1:] + p[:1]):                                    # the string course under the parapet
        nn = V(((b - a).y, -(b - a).x, 0)).normalized()
        pf.beam(bm, a + nn * 0.1 + UP * (deck - 0.2), b + nn * 0.1 + UP * (deck - 0.2), 0.3, 0.35, mat=EARTH2)
    if crown == "merlons":
        merlons(bm, p, top - 1.2, m, 1.6, 0.85, 0.75, 0.45)
    elif crown == "roof":
        c, u, L, W = obb(p)
        roof(bm, c, u, L - 0.3, W - 0.3, top - 0.9, min(L, W) * 0.55, 0.9, pyramid=True)
    for below, w, h, n, gap in wins:
        for a, b in zip(p, p[1:] + p[:1]):
            L = (b - a).length
            if L < 5:
                continue
            d = (b - a) / L
            nn = V((d.y, -d.x, 0))
            for i in range(n):
                window(bm, a + d * (L / 2 + (i - (n - 1) / 2) * gap) + UP * (top - below), nn, w, h)


def room(bm, p, h, m=EARTH, wins=True, rise=None, z=FLOOR, rows=1, frame=PLASTER, over=0.55, roof_=True):
    """A palace hall from its mapped footprint: walls, windows with frames high in them, a tile roof over its box."""
    base = min(low(p) - 1.0, z - 1.0)
    prismp(bm, p, base, z + h, m)
    courses(bm, p, z, z + h - 0.5, m)
    if wins:
        windows_along(bm, p, z + h - 2.5, 0.75, 1.35, 2.6, frame, 0.75)
        if rows > 1:
            windows_along(bm, p, z + h - 5.6, 0.95, 1.7, 4.2, frame, 0.5, False)
    for a, b in zip(p, p[1:] + p[:1]):
        nn = V(((b - a).y, -(b - a).x, 0))
        if nn.length > 0.6:
            nn.normalize()
            pf.beam(bm, a + nn * 0.14 + UP * (z + h - 0.25), b + nn * 0.14 + UP * (z + h - 0.25), 0.34, 0.3, mat=WOOD)
    if roof_:
        c, u, L, W = obb(p)
        roof(bm, c, u, L, W, z + h, rise, over)


def arcade(bm, a, b, z, col_h, top, n, thick=0.6, m=PLASTER, col_r=0.14, pairs=False, big=None):
    """A row of arches on slim marble columns from a to b. big: index of a wider, taller middle arch."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    L = (b - a).length
    d = (b - a) / L
    nn = V((d.y, -d.x, 0))
    share = [1.0] * n
    if big is not None:
        share[big] = 1.7
    unit = L / sum(share)
    s = 0.0
    P = lambda s, zz, k: a + d * s + nn * k + UP * zz
    for i in range(n):
        w = unit * share[i]
        pier = min(0.28, w * 0.12)
        r = w / 2 - pier
        spring = z + col_h + (0.7 if big == i else 0.0)
        cx = s + w / 2
        N = 10
        A = [(cx - r * math.cos(math.pi * k / N), spring + r * 1.12 * math.sin(math.pi * k / N)) for k in range(N + 1)]
        for k, flip in ((thick / 2, 1), (-thick / 2, -1)):
            for (s0, z0), (s1, z1) in zip(A, A[1:]):
                q = [P(s0, z0, k), P(s1, z1, k), P(s1, top, k), P(s0, top, k)]
                face(bm, q if flip > 0 else q[::-1], m)
            for s0, s1 in ((s, cx - r), (cx + r, s + w)):
                q = [P(s0, spring, k), P(s1, spring, k), P(s1, top, k), P(s0, top, k)]
                face(bm, q if flip > 0 else q[::-1], m)
        for (s0, z0), (s1, z1) in zip(A, A[1:]):
            face(bm, [P(s0, z0, -thick / 2), P(s1, z1, -thick / 2), P(s1, z1, thick / 2), P(s0, z0, thick / 2)], EARTH2)
        for s0, s1 in ((s, cx - r), (cx + r, s + w)):
            face(bm, [P(s0, spring, -thick / 2), P(s1, spring, -thick / 2), P(s1, spring, thick / 2), P(s0, spring, thick / 2)][::-1], EARTH2)
        s += w
    face(bm, [P(0, top, thick / 2), P(L, top, thick / 2), P(L, top, -thick / 2), P(0, top, -thick / 2)], m)
    s = 0.0
    for i in range(n + 1):
        at = [s] if not pairs or i % 2 else [s - 0.22, s + 0.22]
        spring = z + col_h
        for q in at:
            o = P(min(max(q, 0.0), L), 0, 0)
            prism(bm, o + UP * (z - 0.1), o + UP * (z + 0.25), col_r * 1.9, n=8, mat=MARBLE, cap=True)
            prism(bm, o + UP * (z + 0.2), o + UP * (spring - 0.4), col_r, n=8, mat=MARBLE)
            hip(bm, o.x, o.y, col_r * 2.4, col_r * 2.4, spring - 0.45, spring + 0.02, col_r * 3.8, col_r * 3.8, MARBLE)
        if i < n:
            s += unit * share[i]


def cypress(mp_trees, x, y, z=None, s=1.0):
    mp_trees.append((x, y, pf.gz(x, y) if z is None else z, s, 5, rnd.uniform(0, 6.28)))


# ---------------------------------------------------------------- the long wall and its towers
def long_wall(bm):
    p = ring("wall")
    pts = []
    for a, b in zip(p, p[1:] + p[:1]):
        n = max(1, int((b - a).length / 5.0))
        pts += [a.lerp(b, i / n) for i in range(n)]
    n = len(pts)
    top = []
    for q in pts:
        here = [pf.gz(q.x + r * math.cos(k * 0.785), q.y + r * math.sin(k * 0.785)) for r in (3, 8) for k in range(8)] + [pf.gz(q.x, q.y)]
        top.append(max(max(here) + 1.8, pf.gz(q.x, q.y) + 6.0))
    for _ in range(3):
        top = [(top[i - 1] + 2 * top[i] + top[(i + 1) % n]) / 4 for i in range(n)]
    # the north side under the palaces: the wall stops at the palace floor, the halls stand above it
    for i, q in enumerate(pts):
        if -100 < q.x < 95 and q.y > 70:
            top[i] = min(top[i], FLOOR + 1.6)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        if (b - a).length < 0.3:
            continue
        d = (b - a).normalized()
        nn = V((d.y, -d.x, 0))
        za, zb = top[i], top[(i + 1) % n]
        ga, gb = pf.gz(a.x, a.y) - 1.8, pf.gz(b.x, b.y) - 1.8
        m = (EARTH, EARTH, EARTH2, EARTH3)[(i // 7) % 4]
        o0, o1, i0, i1 = a + nn * 1.15, b + nn * 1.15, a - nn * 1.0, b - nn * 1.0
        Z = lambda q, z: V((q.x, q.y, z))
        face(bm, [Z(o0, ga), Z(o1, gb), Z(o1, zb), Z(o0, za)], m)
        face(bm, [Z(i1, gb), Z(i0, ga), Z(i0, za), Z(i1, zb)], m)
        face(bm, [Z(o0, za), Z(o1, zb), Z(i1, zb), Z(i0, za)], BRICK)
        L = (b - a).length
        for k in range(int(L / 1.6)):
            s = (k + 0.5) / int(L / 1.6)
            o = a.lerp(b, s) + nn * 0.85
            z = za + (zb - za) * s - 0.05
            q = [o + d * (sx * 0.42) + nn * (sy * 0.28) + UP * z for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
            t = [v + UP * 0.85 for v in q]
            tip = o + UP * (z + 1.3)
            for j in range(4):
                face(bm, [q[(j + 1) % 4], q[j], t[j], t[(j + 1) % 4]], m)
                face(bm, [t[(j + 1) % 4], t[j], tip], m)
        if i % 3 == 0 and L > 2.5:                                        # a patch of old repair
            h = rnd.uniform(0.6, 2.4)
            z = rnd.uniform(max(ga, gb) + 2, max(max(ga, gb) + 2.1, min(za, zb) - h - 0.3))
            if z + h < min(za, zb):
                e = nn * 1.19
                w = rnd.uniform(0.45, 0.95)
                face(bm, [Z(a + e, z), Z(a.lerp(b, w) + e, z), Z(a.lerp(b, w * 0.8) + e, z + h), Z(a.lerp(b, 0.15) + e, z + h * 0.8)], rnd.choice([EARTH2, EARTH3, BRICK]))


def towers(bm):
    gz = lambda p: pf.gz(centre(p).x, centre(p).y)
    # the Torre de Comares: 45 m from its foot on the north slope to its battlements
    p = ring("t_comares")
    base = low(p)
    top = base + 45.0
    MEASURES["comares_height"] = 45.0
    c, u, L, W = obb(p)
    MEASURES["comares_side"] = L + W
    tower(bm, p, top, EARTH, base - 1.5)
    for a, b in zip(p, p[1:] + p[:1]):                                    # three rows of openings, as on the north face
        if (b - a).length < 8:
            continue
        d = (b - a).normalized()
        nn = V((d.y, -d.x, 0))
        mid = (a + b) / 2
        for i in range(5):
            window(bm, mid + d * ((i - 2) * 1.75) + UP * (top - 16.0), nn, 0.85, 2.0, EARTH2)
        for i in range(3):
            o = mid + d * ((i - 1) * 4.0) + UP * (top - 27.5)
            window(bm, o, nn, 2.1, 3.3, PLASTER, 0.34)
            pf.beam(bm, o + nn * 0.2, o + nn * 0.2 + UP * 2.3, 0.16, mat=MARBLE)
            for k in (-0.6, 0.6):
                window(bm, o + d * k + UP * 4.0, nn, 0.6, 1.1, PLASTER)
        window(bm, mid + UP * (top - 38), nn, 0.5, 1.0, EARTH2)
    # the Alcazaba's great towers
    p = ring("t_vela")
    top = gz(p) + 26.8
    MEASURES["vela_height"] = top - gz(p)
    c, u, L, W = obb(p)
    MEASURES["vela_side"] = L + W
    tower(bm, p, top, EARTH2, crown=None, wins=((8.0, 0.8, 1.2, 2, 5.0), (15.5, 0.6, 1.0, 1, 1.0)))
    for a, b in zip(p, p[1:] + p[:1]):                                    # the flat watch roof has a low wall, not battlements
        pf.beam(bm, a.lerp(b, 0.02) + UP * (top - 0.75), a.lerp(b, 0.98) + UP * (top - 0.75), 0.4, 0.9, mat=EARTH2)
    bell_gable(bm, p, top - 2.2)
    p = ring("t_homenaje")
    top = gz(p) + 26.0
    MEASURES["homenaje_height"] = 26.0
    tower(bm, p, top, EARTH2, wins=((5.5, 0.7, 1.0, 2, 3.5), (14.0, 0.55, 0.9, 1, 1.0)))
    for key, h, m, crown in (("quebrada", 21, EARTH, "merlons"), ("hueca", 14, EARTH, "merlons"), ("armas", 20, EARTH3, "merlons"), ("hidalgos", 15, EARTH, None),
                             ("polvora", 11, EARTH, None), ("sultana", 8, EARTH3, None), ("cubo", 15, EARTH2, None), ("machuca", 17, EARTH, "roof"), ("mohamed", 16, EARTH2, "merlons"),
                             ("picos", 19, EARTH, "merlons"), ("cadi", 13, EARTH2, None), ("cautiva", 15, EARTH, "merlons"), ("infantas", 14, EARTH, "roof"), ("cabo", 9, EARTH3, None),
                             ("agua", 11, EARTH, "merlons"), ("justicia", 22, EARTH, None), ("cabezas", 12, EARTH3, None), ("abencerrajes", 11, EARTH, None), ("carros", 9, EARTH3, None),
                             ("barba", 13, EARTH, None), ("capitan", 9, EARTH3, None), ("bruja", 9, EARTH, None), ("vino", 12, EARTH2, "roof"), ("rocas", 11, EARTH3, None)):
        p = ring("t_" + key)
        big = obb(p)[2] > 3.5
        tower(bm, p, gz(p) + h, m, crown=crown, wins=((5.0, 0.8, 1.3, 2 if big else 1, 2.4),))
    # the Torre de las Damas on the Partal, and the Peinador de la Reina with its open gallery
    p = ring("t_peinador")
    top = gz(p) + 20.5
    base = low(p) - 1.5
    prismp(bm, p, base, top - 4.4, EARTH, top=BRICK)
    courses(bm, p, low(p), top - 5, EARTH)
    for a, b in zip(p, p[1:] + p[:1]):
        arcade(bm, a[:2], b[:2], top - 4.4, 1.9, top - 1.0, 3, 0.35, PLASTER, 0.1)
    prismp(bm, shrink(p, -0.2), top - 1.0, top - 0.55, WOOD, bottom=True)
    c, u, L, W = obb(p)
    roof(bm, c, u, L, W, top - 0.5, 2.0, 0.8, pyramid=True)
    windows_along(bm, p, top - 8.0, 0.7, 1.3, 2.2, PLASTER)
    # the Puerta de la Justicia: its great horseshoe arch
    p = ring("t_justicia")
    c = centre(p)
    z = pf.gz(c.x, c.y)
    a, b = max(zip(p, p[1:] + p[:1]), key=lambda e: -((e[0] + e[1]) / 2).y)
    d = (b - a).normalized()
    nn = V((d.y, -d.x, 0))
    window(bm, (a + b) / 2 + UP * (low(p) + 0.2), nn, 5.4, 10.0, STONE, 0.6, True, True)


def bell_gable(bm, p, z):
    """The Vela's bell on its own little brick gable at the north-west corner, and the railing of the roof."""
    c = centre(p)
    k = min(p, key=lambda q: q.x - q.y)                                   # the north-west corner
    o = k.lerp(c, 0.16)
    d = V((1, 0.12, 0)).normalized()
    for s in (-1.5, 1.5):
        q = o + d * s
        box(bm, q.x - 0.5, q.y - 0.45, q.x + 0.5, q.y + 0.45, z, z + 5.4, BRICK)
    arcade(bm, (o - d * 1.5)[:2], (o + d * 1.5)[:2], z, 3.6, z + 5.9, 1, 0.8, BRICK, 0.05)
    hip(bm, o.x, o.y, 4.6, 1.5, z + 5.9, z + 7.3, 1.6, 0.3, TILE)
    lathe(bm, [(0.75, z + 2.9), (0.62, z + 3.05), (0.5, z + 3.6), (0.42, z + 4.2), (0.12, z + 4.5)], o.x, o.y, 14, mat=SLATE)
    pf.beam(bm, o + UP * (z + 4.4), o + UP * (z + 5.6), 0.14, mat=SLATE)
    pf.beam(bm, o + UP * (z + 7.2), o + UP * (z + 8.4), 0.1, mat=GOLD)


# ---------------------------------------------------------------- the Nasrid palaces
def nasrid(bm, paving):
    F = FLOOR
    R = lambda k: ring(k)
    for key, h, m, rise, rows in (("mexuar", 9.0, EARTH, None, 2), ("dorado", 9.5, EARTH2, None, 2), ("oratorio", 7.5, EARTH, None, 1), ("machuca_wing", 7.0, PLASTER, None, 1),
                                  ("myr_w", 8.5, PLASTER, 2.0, 1), ("myr_w2", 7.5, EARTH, None, 1), ("myr_e", 8.5, PLASTER, 2.0, 1), ("reja", 7.5, EARTH2, None, 2),
                                  ("banos", 5.5, EARTH2, 1.6, 1), ("r894", 7.0, EARTH, None, 1), ("r903", 7.0, EARTH2, None, 1), ("daraxa", 8.5, EARTH, None, 2),
                                  ("mocarabes", 8.0, EARTH, 1.8, 1), ("reyes", 9.0, EARTH2, 2.2, 1), ("partal_oratory", 5.5, EARTH2, None, 1)):
        room(bm, R(key), h, m, rise=rise, rows=rows, z=F if key != "partal_oratory" else pf.gz(106, 79))
    # the Sala de la Barca, behind the north portico of the Myrtles
    room(bm, R("barca"), 10.5, EARTH, rise=2.2, rows=2)
    # the hall of the Two Sisters and the hall of the Abencerrajes, each under a lantern
    for key, sq, h, lantern in (("dos", "dos_sq", 8.5, 4.6), ("abenc_hall", "abenc_sq", 8.0, 4.4)):
        room(bm, R(key), h, EARTH, rise=1.9, rows=2)
        c, u, L, W = obb(R(sq))
        r = min(L, W) * 0.95
        oct_ = [c + pol(r * 1.08, 22.5 + 45 * i) for i in range(8)]
        prismp(bm, oct_, F + h, F + h + lantern, EARTH2)
        windows_along(bm, oct_, F + h + lantern - 2.4, 0.7, 1.4, 1.6, PLASTER, margin=0.3)
        for i in range(8):
            a, b = oct_[i], oct_[(i + 1) % 8]
            k = c + UP * (F + h + lantern + 2.5)
            a2, b2 = c + (a - c) * 1.14 + UP * (F + h + lantern - 0.1), c + (b - c) * 1.14 + UP * (F + h + lantern - 0.1)
            face(bm, [a2, b2, k], TILE if i % 2 else TILE2)
            pf.beam(bm, a2, k, 0.3, 0.2, mat=RIB)
            for t in (0.25, 0.5, 0.75):
                pf.beam(bm, a2.lerp(b2, t), a2.lerp(b2, t).lerp(k, 1 - abs(t - 0.5) * 2 * 0.8), 0.2, 0.16, mat=RIB)
        finial(bm, c.x, c.y, F + h + lantern + 2.4)
    # ---- the Court of the Myrtles: a long marble court, the pool down its middle, a myrtle hedge each side
    flat(paving, [V((-27, 52, 0)), V((-6.6, 51.4, 0)), V((-6.2, 92, 0)), V((-27, 92.2, 0))], F + 0.12, MARBLE)
    pool = [V((-20.6, 55.0, 0)), V((-13.5, 54.9, 0)), V((-13.2, 88.9, 0)), V((-20.3, 89.0, 0))]
    flat(paving, pool, F + 0.20, POOL)
    for a, b in zip(pool, pool[1:] + pool[:1]):
        pf.beam(paving, a + UP * (F + 0.2), b + UP * (F + 0.2), 0.35, 0.24, mat=MARBLE)
    for x in (-22.2, -11.6):
        box(paving, x - 0.75, 55.5, x + 0.75, 88.5, F + 0.1, F + 1.0, HEDGE)
    for x, y in ((-16.9, 53.2), (-16.75, 90.7)):                          # the round fountain basins at each end
        lathe(paving, [(0.9, F + 0.1), (1.0, F + 0.35), (0.75, F + 0.35), (0.6, F + 0.2)], x, y, 16, mat=MARBLE)
    # the north portico: seven arches, the middle one higher, a roof of tiles, the Comares tower behind
    arcade(bm, (-26.6, 91.6), (-6.6, 91.4), F, 4.2, F + 7.4, 7, 0.55, PLASTER, 0.15, big=3)
    roof(bm, V((-16.6, 93.4, 0)), V((1, 0, 0)), 10.2, 2.4, F + 7.4, 1.1, 0.3)
    arcade(bm, (-27.0, 52.8), (-6.4, 52.4), F, 3.6, F + 5.6, 7, 0.5, PLASTER, 0.13, big=3)
    # the south pavilion: two storeys with a gallery, against the Palace of Charles V
    p = R("myr_s")
    room(bm, p, 11.0, EARTH2, rows=2, rise=2.0)
    arcade(bm, (-26.8, 52.2), (-6.6, 51.8), F + 6.2, 2.0, F + 9.4, 7, 0.3, PLASTER, 0.09)
    # ---- the Court of the Lions
    x0, x1, y0, y1 = 7.6, 36.0, 44.9, 60.5
    flat(paving, [V((x0 - 3.2, y0 - 3.2, 0)), V((x1 + 3.2, y0 - 3.2, 0)), V((x1 + 3.2, y1 + 3.2, 0)), V((x0 - 3.2, y1 + 3.2, 0))], F + 0.12, MARBLE)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for a, b, c_, d_ in ((x0 + 2.6, cy - 5.6, cx - 1.0, cy - 0.5), (cx + 1.0, cy - 5.6, x1 - 2.6, cy - 0.5), (x0 + 2.6, cy + 0.5, cx - 1.0, cy + 5.6), (cx + 1.0, cy + 0.5, x1 - 2.6, cy + 5.6)):
        box(paving, a, b, c_, d_, F + 0.1, F + 0.17, GRAVEL)
    for a, b in (((x0, cy), (x1, cy)), ((cx, y0), (cx, y1))):              # the four water channels
        pf.beam(paving, V((a[0], a[1], F + 0.17)), V((b[0], b[1], F + 0.17)), 0.45, 0.06, mat=POOL)
    # 124 slim columns carry the arches
    for a, b, n in (((x0, y0), (x1, y0), 17), ((x1, y1), (x0, y1), 17), ((x1, y0), (x1, y1), 11), ((x0, y1), (x0, y0), 11)):
        arcade(bm, a, b, F, 3.2, F + 5.4, n, 0.4, PLASTER, 0.085, pairs=True)
    # the roofs of the four galleries lean in towards the court, ribbed like all the roofs
    for c_, u, L, W in ((V((cx, y0 - 1.6, 0)), V((1, 0, 0)), (x1 - x0) / 2 + 3.0, 1.6), (V((cx, y1 + 1.6, 0)), V((1, 0, 0)), (x1 - x0) / 2 + 3.0, 1.6),
                        (V((x0 - 1.6, cy, 0)), V((0, 1, 0)), (y1 - y0) / 2 + 0.2, 1.6), (V((x1 + 1.6, cy, 0)), V((0, 1, 0)), (y1 - y0) / 2 + 0.2, 1.6)):
        roof(bm, c_, u, L, W, F + 5.5, 1.25, 0.35)
    for y in (y0 - 3.1, y1 + 3.1):
        box(bm, x0 - 3.2, y - 0.25, x1 + 3.2, y + 0.25, F - 1, F + 5.6, EARTH2)
    for x in (x0 - 3.1, x1 + 3.1):
        box(bm, x - 0.25, y0 - 3.2, x + 0.25, y1 + 3.2, F - 1, F + 5.6, EARTH2)
    for x, s in ((x0, 1), (x1, -1)):                                       # the two pavilions that step into the court
        q = [(x, cy - 2.6), (x + s * 3.6, cy - 2.6), (x + s * 3.6, cy + 2.6), (x, cy + 2.6)]
        for a, b in zip(q[:3], q[1:]):
            arcade(bm, a, b, F, 3.2, F + 5.9, 3, 0.3, PLASTER, 0.08)
        roof(bm, V((x + s * 1.8, cy, 0)), V((1, 0, 0)), 1.8, 2.6, F + 6.0, 1.7, 0.5, pyramid=True)
    # the fountain: a plain basin on twelve simple marble supports (the real ones are lions; kept as plain blocks)
    lathe(paving, [(2.5, F + 0.1), (2.6, F + 0.32), (2.2, F + 0.32), (2.15, F + 0.2)], cx, cy, 24, mat=MARBLE)
    flat(paving, [V((cx, cy, 0)) + pol(2.17, 15 * i) for i in range(24)], F + 0.22, POOL)
    for i in range(12):
        q = V((cx, cy, 0)) + pol(1.15, 30 * i)
        pf.beam(paving, q + UP * (F + 0.2), q + UP * (F + 0.95), 0.34, 0.34, mat=MARBLE)
    lathe(paving, [(0.9, F + 0.9), (1.5, F + 1.1), (1.62, F + 1.35), (1.45, F + 1.35), (1.3, F + 1.22), (0.2, F + 1.22)], cx, cy, 12, mat=MARBLE, smooth=False)
    prism(paving, (cx, cy, F + 1.2), (cx, cy, F + 1.95), 0.13, 0.08, 8, MARBLE, cap=True)
    # ---- the Lindaraja garden and the Machuca court
    p = ring("lindaraja")
    flat(paving, p, F + 0.14, GRAVEL)
    c = centre(p)
    for i in range(8):
        q = c + pol(4.2, 45 * i + 22)
        box(paving, q.x - 0.9, q.y - 0.9, q.x + 0.9, q.y + 0.9, F + 0.1, F + 0.7, HEDGE)
    lathe(paving, [(1.1, F + 0.2), (1.4, F + 0.9), (1.2, F + 0.9), (0.2, F + 0.75)], c.x, c.y, 16, mat=MARBLE)
    flat(paving, [V((-58, 69, 0)), V((-36, 69, 0)), V((-36, 91, 0)), V((-58, 91, 0))], F + 0.12, GRAVEL)
    flat(paving, [V((-53, 76, 0)), V((-41, 76, 0)), V((-41, 84, 0)), V((-53, 84, 0))], F + 0.18, POOL)
    for x in (-56, -38):
        box(paving, x - 0.7, 70, x + 0.7, 90, F + 0.1, F + 1.1, HEDGE)
    arcade(bm, (-58, 91.4), (-36, 91.4), F, 3.0, F + 5.0, 9, 0.4, PLASTER, 0.11)


def partal(bm, paving, trees):
    """The Torre de las Damas with its portico of five arches, and the pool in front of it."""
    c, u, L, W = obb(ring("t_damas"))
    zp = pf.gz(86, 70) + 0.9
    box(bm, 74, 80.5, 98, 86.0, zp - 12, zp, EARTH2)
    arcade(bm, (76.5, 81.0), (95.5, 81.0), zp, 3.0, zp + 6.8, 5, 0.5, PLASTER, 0.13, big=2)
    for x in (76.6, 95.4):
        box(bm, x - 0.5, 80.8, x + 0.5, 85.8, zp, zp + 6.8, PLASTER)
    box(bm, 76.5, 85.0, 95.5, 85.8, zp, zp + 6.8, PLASTER)
    for i in range(86):                                                    # the tile skirting on the back wall
        x = 76.9 + i * 0.21
        for k in range(5):
            box(bm, x, 83.95 if 81.4 < x < 90.4 else 84.95, x + 0.21, 84.0 if 81.4 < x < 90.4 else 85.0, zp + 0.2 + k * 0.21, zp + 0.41 + k * 0.21, (ZELL, ZELL2, MARBLE, ZELL)[(i + k) % 4])
    window(bm, V((86, 83.93, zp + 0.05)), V((0, -1, 0)), 2.0, 3.9, STONE, 0.2, True, pane=WOOD)
    # the carved lozenge panels above the side arches: a net of thin raised ribs
    for xa, xb in ((76.7, 83.0), (89.0, 95.3)):
        za, zb = zp + 4.8, zp + 6.45
        h = zb - za
        u = xa - h
        while u < xb:
            for lo, hi in ((0.0, 1.0), (1.0, 0.0)):
                t0, t1 = max(0.0, (xa - u) / h), min(1.0, (xb - u) / h)
                if t1 > t0:
                    q = lambda t: V((u + h * t, 80.71, za + h * (t if lo == 0.0 else 1.0 - t)))
                    pf.beam(bm, q(t0), q(t1), 0.06, mat=STONE)
            u += 0.42
        for z in (za, zb):
            pf.beam(bm, V((xa, 80.71, z)), V((xb, 80.71, z)), 0.12, mat=EARTH2)
    pf.beam(bm, V((76.0, 80.6, zp + 6.68)), V((96.0, 80.6, zp + 6.68)), 0.3, 0.2, mat=WOOD)      # the timber eave on its brackets
    for i in range(40):
        pf.beam(bm, V((76.4 + i * 0.49, 80.75, zp + 6.62)), V((76.4 + i * 0.49, 80.2, zp + 6.86)), 0.12, 0.16, mat=WOOD)
    for x in (79.0, 81.8, 90.2, 93.0):
        window(bm, V((x, 83.93 if 81.4 < x < 90.4 else 84.95, zp + 1.4)), V((0, -1, 0)), 1.1, 2.4, STONE, 0.16, True, pane=GLASS)
    roof(bm, V((86, 83.3, 0)), V((1, 0, 0)), 9.6, 2.7, zp + 6.9, 1.6, 0.6)
    pf.log("partal zp %.2f" % zp)
    sq = [V((81.5, 84, 0)), V((90.5, 84, 0)), V((90.5, 93, 0)), V((81.5, 93, 0))]
    tower(bm, sq, zp + 12.5, EARTH2, crown="roof", wins=((4.3, 0.7, 1.4, 5, 1.5),))
    flat(paving, [V((71, 53, 0)), V((101, 53, 0)), V((101, 80.6, 0)), V((71, 80.6, 0))], zp - 0.55, GRAVEL)
    prismp(paving, [V((71, 53, 0)), V((101, 53, 0)), V((101, 80.5, 0)), V((71, 80.5, 0))], zp - 12, zp - 0.6, EARTH3)
    pool = [V((79, 58, 0)), V((93, 58, 0)), V((93, 78.5, 0)), V((79, 78.5, 0))]
    flat(paving, pool, zp - 0.42, POOL)
    for a, b in zip(pool, pool[1:] + pool[:1]):
        pf.beam(paving, a + UP * (zp - 0.4), b + UP * (zp - 0.4), 0.45, 0.35, mat=MARBLE)
    for x in (75.5, 96.5):
        box(paving, x - 0.8, 57, x + 0.8, 79, zp - 0.6, zp + 0.3, HEDGE)
        for y in (55.0, 66.0, 79.0):
            cypress(trees, x + (2.6 if x > 90 else -2.6), y, zp - 0.6, 0.75)


# ---------------------------------------------------------------- the Palace of Charles V
def carlos(bm, paving):
    p = ring("carlos")
    c = V((-38.7, 18.7, 0))
    z0 = -1.0
    H = 17.0
    top = z0 + H
    base = low(p) - 1.5
    MEASURES["carlos_height"] = H
    MEASURES["carlos_side"] = sum((b - a).length for a, b in zip(p, p[1:] + p[:1])) / 4
    for a, b in zip(p, p[1:] + p[:1]):
        L = (b - a).length
        d = (b - a) / L
        nn = V((d.y, -d.x, 0))
        Z = lambda q, z: V((q.x, q.y, z))
        face(bm, [Z(a, base), Z(b, base), Z(b, z0 + 8.2), Z(a, z0 + 8.2)], STONE2)
        face(bm, [Z(a, z0 + 8.2), Z(b, z0 + 8.2), Z(b, top), Z(a, top)], STONE)
        for z, h, out in ((z0 + 0.9, 0.5, 0.35), (z0 + 8.2, 0.75, 0.45), (z0 + 9.7, 0.25, 0.22), (top - 1.1, 0.35, 0.25), (top - 0.15, 0.6, 0.75)):
            pf.beam(bm, a - d * out + nn * out / 2 + UP * z, b + d * out + nn * out / 2 + UP * z, out, h, mat=STONE)
        n = 15
        for i in range(n + 1):                                             # pilasters between the fifteen bays
            o = a + d * (0.4 + (L - 0.8) * i / n)
            pf.beam(bm, o + nn * 0.14 + UP * (z0 + 9.8), o + nn * 0.14 + UP * (top - 1.2), 0.62, 0.3, mat=STONE)
            hip(bm, o.x + nn.x * 0.2, o.y + nn.y * 0.2, 0.8, 0.8, top - 1.75, top - 1.3, 0.95, 0.95, STONE)
            for k in range(13):                                            # the rough blocks below stand out, row by row
                z = z0 + 0.5 + k * 0.6
                if k % 2 == 0:
                    q = o + nn * 0.13
                    pf.beam(bm, q - d * 0.55 + UP * z, q + d * 0.55 + UP * z, 0.3, 0.42, mat=STONE2)
        for i in range(n):
            mid = a + d * (0.4 + (L - 0.8) * (i + 0.5) / n)
            middle = abs(i - (n - 1) / 2) < 1.5
            glazed(bm, mid + UP * (z0 + 2.0), nn, 1.05, 1.6, 1)
            bull(bm, mid + UP * (z0 + 6.2), nn, 0.55)
            glazed(bm, mid + UP * (z0 + 10.2), nn, 1.15, 2.7, 2)
            for s in (-1, 1):                                              # the pediment over each upper window
                pf.beam(bm, mid + d * (s * 1.15) + nn * 0.22 + UP * (z0 + 13.5), mid + nn * 0.22 + UP * (z0 + 14.15), 0.34, 0.24, mat=STONE)
            pf.beam(bm, mid - d * 1.2 + nn * 0.22 + UP * (z0 + 13.45), mid + d * 1.2 + nn * 0.22 + UP * (z0 + 13.45), 0.34, 0.22, mat=STONE)
            bull(bm, mid + UP * (z0 + 15.0), nn, 0.42)
            if middle and (nn.x < -0.9 or nn.y < -0.9):                    # the marble centrepieces of the west and south fronts
                for s in (-1, 1):
                    q = mid + d * (s * 1.5) + nn * 0.75
                    for za, zb in ((z0, z0 + 7.6), (z0 + 9.7, top - 1.4)):
                        box(bm, q.x - 0.55, q.y - 0.55, q.x + 0.55, q.y + 0.55, za, za + 1.1, STONE)
                        prism(bm, q + UP * (za + 1.1), q + UP * (zb - 0.4), 0.33, n=10, mat=CHURCH)
                        box(bm, q.x - 0.45, q.y - 0.45, q.x + 0.45, q.y + 0.45, zb - 0.4, zb, STONE)
                if abs(i - (n - 1) / 2) < 0.5:
                    window(bm, mid + nn * 0.12 + UP * (z0 + 0.1), nn, 2.9, 5.8, CHURCH, 0.4, False)
    # ---- the round court: two galleries of thirty two columns, open to the sky
    N = 64
    r_in, r_out = 15.3, 19.6
    K = lambda r, i, z: c + pol(r, 360 * i / N) + UP * z
    flat(paving, [c + pol(r_out, 360 * i / N) for i in range(N)], z0 + 0.15, MARBLE)
    flat(paving, [c + pol(9.5, 360 * i / N) for i in range(N)], z0 + 0.19, GRAVEL)
    for i in range(N):
        face(bm, [K(r_out, i + 1, z0), K(r_out, i, z0), K(r_out, i, top), K(r_out, i + 1, top)], STONE2, True)
        for za, zb in ((z0 + 7.0, z0 + 8.6), (z0 + 14.4, z0 + 16.4)):      # the ring beams, and the gallery floor and ceiling
            face(bm, [K(r_in, i, za), K(r_in, i + 1, za), K(r_in, i + 1, zb), K(r_in, i, zb)][::-1], STONE, True)
            face(bm, [K(r_in, i, zb), K(r_in, i + 1, zb), K(r_out, i + 1, zb), K(r_out, i, zb)][::-1], STONE)
            face(bm, [K(r_out, i, za), K(r_out, i + 1, za), K(r_in, i + 1, za), K(r_in, i, za)][::-1], WOOD)
    for za, zb in ((z0, z0 + 7.0), (z0 + 8.6, z0 + 14.4)):
        for i in range(32):
            q = c + pol(r_in + 0.35, 11.25 * i + 5.6)
            box(bm, q.x - 0.42, q.y - 0.42, q.x + 0.42, q.y + 0.42, za, za + 0.5, STONE2)
            prism(bm, q + UP * (za + 0.5), q + UP * (zb - 0.4), 0.33, 0.28, 10, STONE2)
            box(bm, q.x - 0.45, q.y - 0.45, q.x + 0.45, q.y + 0.45, zb - 0.4, zb + 0.05, STONE)
            w = pol(1, 11.25 * i)
            window(bm, c + w * (r_out - 0.06) + UP * (za + 0.3), -w, 1.3, 2.9 if za > 0 else 3.4, STONE, round_=False)
    for i in range(32):
        pf.beam(bm, c + pol(r_in, 11.25 * i) + UP * (z0 + 9.55), c + pol(r_in, 11.25 * (i + 1)) + UP * (z0 + 9.55), 0.16, mat=STONE)
    # ---- the roof: from the square eaves up to a ridge and down to the round eave over the court
    corners = [math.degrees(math.atan2(q.y - c.y, q.x - c.x)) % 360 for q in p]
    angles = sorted(set([round(360 * i / 96, 3) for i in range(96)] + [round(a, 3) for a in corners]))

    def edge(a):
        dv = pol(1, a)
        best = 1e9
        for u_, v_ in zip(p, p[1:] + p[:1]):
            e = v_ - u_
            den = dv.x * e.y - dv.y * e.x
            if abs(den) < 1e-6:
                continue
            w = u_ - c
            t = (w.x * e.y - w.y * e.x) / den
            s = (w.x * dv.y - w.y * dv.x) / den
            if t > 0 and -1e-3 <= s <= 1.001:
                best = min(best, t)
        return best
    rows = []
    for a in angles:
        R = edge(a)
        dv = pol(1, a)
        rows.append((c + dv * (R + 0.7) + UP * (top + 0.15), c + dv * (R - 9.0) + UP * (top + 1.6), c + dv * (r_in - 0.5) + UP * (top + 0.15)))
    for i in range(len(rows)):
        A, B = rows[i], rows[(i + 1) % len(rows)]
        face(bm, [A[0], B[0], B[1], A[1]], TILE2)
        face(bm, [A[1], B[1], B[2], A[2]], TILE)
        ua, ub = (A[2] - c) * (r_out / (r_in - 0.5)), (B[2] - c) * (r_out / (r_in - 0.5))
        face(bm, [B[0], A[0], c + V((ua.x, ua.y, top + 0.1)), c + V((ub.x, ub.y, top + 0.1))], WOOD)
        pf.beam(bm, A[1] + UP * 0.08, B[1] + UP * 0.08, 0.45, 0.3, mat=RIB)
    for a, b in zip(p, p[1:] + p[:1]):                                     # ribs straight up each outer slope
        L = (b - a).length
        d = (b - a) / L
        nn = V((d.y, -d.x, 0))
        for i in range(int(L / 0.95)):
            s = (i + 0.5) * L / int(L / 0.95)
            k = min(1.0, s / 9.4, (L - s) / 9.4)
            if k < 0.1:
                continue
            e = a + d * s + nn * 0.7 + UP * (top + 0.18)
            pf.beam(bm, e, e - nn * (9.7 * k) + UP * (1.45 * k), 0.26, 0.16, mat=RIB)
        pf.beam(bm, a + nn * 0.7 - d * 0.7 + UP * (top + 0.2), c + (a - c) * ((edge(math.degrees(math.atan2(a.y - c.y, a.x - c.x))) - 9) / (a - c).length) + UP * (top + 1.7), 0.4, 0.28, mat=RIB)
    for i in range(96):
        a = 3.75 * i
        pf.beam(bm, c + pol(r_in - 0.5, a) + UP * (top + 0.2), c + pol(edge(a) - 9.0, a) + UP * (top + 1.6), 0.22, 0.14, mat=RIB)


def glazed(bm, o, n, w, h, bars):
    """A window of the Charles V palace: dark glass deep in a pale stone frame, with wooden glazing bars."""
    window(bm, o, n, w, h, MARBLE, 0.42, False, pane=GLASS)
    t = V((-n.y, n.x, 0))
    at = lambda a, c: o + t * a + UP * c + n * 0.1
    pf.beam(bm, at(0, 0), at(0, h), 0.09, mat=WOOD)
    for i in range(1, bars + 1):
        pf.beam(bm, at(-w / 2, h * i / (bars + 1)), at(w / 2, h * i / (bars + 1)), 0.09, mat=WOOD)


def bull(bm, o, n, r):
    """A round window with a moulded stone ring."""
    t = V((-n.y, n.x, 0))
    P = lambda a, rr, d: o + t * (math.cos(a) * rr) + UP * (math.sin(a) * rr) + n * d
    A = [2 * math.pi * i / 12 for i in range(13)]
    face(bm, [P(a, r, 0.05) for a in A[:-1]], GLASS)
    for a in (0.0, math.pi / 2):                                           # the glazing bars
        pf.beam(bm, P(a, r, 0.1), P(a + math.pi, r, 0.1), 0.07, mat=WOOD)
    for a, b in zip(A, A[1:]):
        face(bm, [P(a, r, 0.3), P(a, r + 0.3, 0.3), P(b, r + 0.3, 0.3), P(b, r, 0.3)], STONE)
        face(bm, [P(a, r + 0.3, 0.3), P(a, r + 0.3, 0.0), P(b, r + 0.3, 0.0), P(b, r + 0.3, 0.3)], STONE)
        face(bm, [P(a, r, 0.04), P(a, r, 0.3), P(b, r, 0.3), P(b, r, 0.04)], STONE2)


# ---------------------------------------------------------------- the church of Santa Maria and its tower
def church(bm):
    p = ring("church")
    base = low(p) - 1.5
    z = 0.5
    prismp(bm, p, base, z + 14.0, CHURCH)
    windows_along(bm, p, z + 9.5, 1.2, 2.6, 7.0, STONE)
    for a, b in zip(p, p[1:] + p[:1]):
        pf.beam(bm, a + UP * (z + 13.8), b + UP * (z + 13.8), 0.45, 0.4, mat=STONE)
    c, u, L, W = obb(p)
    roof(bm, c, u, L - 1.0, W * 0.55, z + 14.0, W * 0.24, 0.5)
    v = V((-u.y, u.x, 0))
    roof(bm, c + u * (L * 0.15), v, W - 0.6, 6.2, z + 14.0, 2.8, 0.5)
    # crossing lantern with its own pyramid of tiles
    o = c + u * (L * 0.15)
    sq = [o + V((x, y, 0)) for x, y in ((-5, -5), (5, -5), (5, 5), (-5, 5))]
    prismp(bm, sq, z + 14.0, z + 20.0, CHURCH)
    windows_along(bm, sq, z + 17.0, 1.0, 1.9, 3.0, STONE)
    roof(bm, o, V((1, 0, 0)), 5.0, 5.0, z + 20.0, 3.4, 0.6, pyramid=True)
    # the bell tower at the west end: square shaft, belfry with two arches a side, an eight sided top, a slate spire and cross
    t = V((5.5, -14.5, 0))
    S = lambda r: [t + V((x * r, y * r, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    prismp(bm, S(3.7), base, 20.0, CHURCH)
    windows_along(bm, S(3.7), 13.0, 0.8, 1.6, 2.6, STONE, margin=1.5)
    for zz in (9.0, 18.0, 27.4):
        prismp(bm, S(4.1), zz, zz + 0.55, STONE, bottom=True)
    prismp(bm, S(3.6), 20.4, 27.4, CHURCH)
    for a, b in zip(S(3.6), S(3.6)[1:] + S(3.6)[:1]):
        d = (b - a).normalized()
        nn = V((d.y, -d.x, 0))
        for k in (-1.4, 1.4):
            window(bm, (a + b) / 2 + d * k + UP * 21.6, nn, 1.7, 4.4, STONE, 0.4)
        pf.beam(bm, (a + b) / 2 + nn * 0.2 + UP * 20.6, (a + b) / 2 + nn * 0.2 + UP * 27.4, 0.45, 0.35, mat=STONE)
    for q in S(3.5):
        prism(bm, q + UP * 27.9, q + UP * 29.0, 0.32, n=8, mat=STONE)
        prism(bm, q + UP * 29.0, q + UP * 30.4, 0.34, 0.02, 8, STONE)
    octa = [t + pol(2.75, 22.5 + 45 * i) for i in range(8)]
    prismp(bm, octa, 27.9, 31.4, CHURCH)
    for i in range(0, 8, 2):
        w = pol(1, 45 * i + 45)
        window(bm, t + w * 2.55 + UP * 28.6, w, 0.9, 1.9, STONE)
    prismp(bm, [t + pol(3.15, 22.5 + 45 * i) for i in range(8)], 31.4, 31.9, STONE, bottom=True)
    lathe(bm, [(3.0, 31.9), (0.12, 37.6)], t.x, t.y, 8, SLATE, False, 22.5, 382.5)
    for i in range(8):
        pf.beam(bm, t + pol(3.0, 22.5 + 45 * i, 31.95), t + V((0, 0, 37.6)), 0.14, mat=STONE)
    finial(bm, t.x, t.y, 37.4, 0.5)
    pf.beam(bm, t + V((0, 0, 39.2)), t + V((0, 0, 41.0)), 0.14, mat=SLATE)
    pf.beam(bm, t + V((-0.55, 0, 40.4)), t + V((0.55, 0, 40.4)), 0.14, mat=SLATE)


def finial(bm, x, y, z, s=0.45):
    lathe(bm, [(0.2 * s, z - 0.2), (0.9 * s, z + 0.5 * s), (0.2 * s, z + 1.2 * s), (0.6 * s, z + 1.8 * s), (0.1 * s, z + 2.4 * s), (0.4 * s, z + 2.9 * s), (0.02, z + 4.0 * s)], x, y, 10, mat=GOLD)


# ---------------------------------------------------------------- the Alcazaba's yard and walls
def alcazaba(bm, paving):
    p = ring("alcazaba")
    for a, b in zip(p, p[1:] + p[:1]):                                     # the inner curtain wall round the parade ground
        L = (b - a).length
        if L < 0.8:
            continue
        d = (b - a) / L
        nn = V((d.y, -d.x, 0))
        n = max(1, int(L / 5))
        for i in range(n):
            q0, q1 = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
            m = q0.lerp(q1, 0.5)
            inside, outside = pf.gz((m - nn * 5).x, (m - nn * 5).y), pf.gz((m + nn * 3).x, (m + nn * 3).y)
            zt = max(inside, outside) + 5.0
            zb = min(outside, pf.gz(m.x, m.y), inside) - 2.0
            o = [q0 + nn * 0.9, q1 + nn * 0.9, q1 - nn * 0.9, q0 - nn * 0.9]
            prismp(bm, o, zb, zt, EARTH if (i + int(L)) % 3 else EARTH3, top=BRICK)
            for k in range(3):
                s = (k + 0.5) / 3
                w = q0.lerp(q1, s) + nn * 0.62
                q = [w + d * (sx * 0.4) + nn * (sy * 0.26) for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
                prismp(bm, q[::-1], zt - 0.05, zt + 0.9, EARTH)
    # the ruined barracks of the Plaza de Armas: low walls in rows
    for row, y in enumerate((55.0, 63.0, 71.0)):
        for i in range(9):
            x = -216 + 6.0 * i + row * 1.5
            if y > 66 and not (-196 < x < -170):
                continue
            z = pf.gz(x, y)
            for x0_, y0_, x1_, y1_ in ((x, y, x + 5, y + 0.5), (x, y, x + 0.5, y + 5.5), (x, y + 5.0, x + 3.5, y + 5.5)):
                zz = min(pf.gz(x0_, y0_), pf.gz(x1_, y1_), z)
                box(paving, x0_, y0_, x1_, y1_, zz - 0.5, z + rnd.uniform(0.7, 1.2), BRICK)
    # two flags on the watch tower
    v = ring("t_vela")
    top = pf.gz(centre(v).x, centre(v).y) + 26.8 - 2.2
    for i, bands in enumerate(([(0.40, 0.01, 0.015), (0.75, 0.47, 0.0), (0.75, 0.47, 0.0), (0.40, 0.01, 0.015)], [(0.0, 0.20, 0.07), (0.75, 0.75, 0.72), (0.0, 0.20, 0.07)])):
        o = centre(v) + V((2.5 + i * 3.4, -5.0, 0))
        pf.beam(bm, o + UP * top, o + UP * (top + 7.0), 0.12, mat=MARBLE)
        pf.flag((o.x, o.y, top + 5.2), (o.x, o.y, top + 6.9), 2.6, bands)


# ---------------------------------------------------------------- the Generalife
def wing(bm, a, b, w, h, z, m=WHITE, rise=None, wins=True):
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    u = (b - a).normalized()
    v = V((-u.y, u.x, 0))
    p = [a - v * w / 2, b - v * w / 2, b + v * w / 2, a + v * w / 2]
    prismp(bm, p, min(low(p) - 1, z - 1), z + h, m)
    if wins:
        windows_along(bm, p, z + h - 2.3, 0.8, 1.4, 2.8, STONE, 0.8, margin=0.9)
    for q0, q1 in zip(p, p[1:] + p[:1]):
        pf.beam(bm, q0 + UP * (z + h - 0.2), q1 + UP * (z + h - 0.2), 0.3, 0.3, mat=WOOD)
    roof(bm, (a + b) / 2, u, (b - a).length / 2, w / 2, z + h, rise)
    return p


def generalife(bm, paving, trees):
    F = 19.6
    wing(bm, (320.5, 176.5), (354.5, 202.5), 7.2, 7.5, F + 0.5)
    arcade(bm, (330.5, 179.2), (343.5, 189.0), F, 3.2, F + 5.2, 5, 0.4, WHITE, 0.14, big=2)
    wing(bm, (321.0, 175.0), (349.5, 138.5), 6.0, 5.2, F - 1.0)
    wing(bm, (334.0, 178.5), (363.5, 140.0), 5.6, 6.0, F)
    wing(bm, (340.0, 188.0), (359.5, 162.5), 4.6, 4.6, F)
    wing(bm, (336.0, 124.0), (362.0, 143.5), 9.5, 7.0, F - 1.0)
    wing(bm, (344.0, 131.5), (352.0, 137.5), 7.0, 9.8, F - 1.0)
    arcade(bm, (352.5, 140.0), (362.5, 147.5), F, 3.0, F + 4.8, 5, 0.4, WHITE, 0.12, big=2)
    wing(bm, (368.0, 141.0), (384.5, 128.5), 5.8, 5.0, F)
    # the Patio de la Acequia: the long narrow channel, its beds and its rows of thin jets
    a, b = V((330.8, 176.0, 0)), V((358.5, 140.5, 0))
    u = (b - a).normalized()
    v = V((-u.y, u.x, 0))
    court = [a - v * 6.2, b - v * 6.2, b + v * 6.2, a + v * 6.2]
    prismp(paving, court, low(court) - 2, F + 0.1, EARTH2, top=GRAVEL)
    flat(paving, [a - v * 0.75, b - v * 0.75, b + v * 0.75, a + v * 0.75], F + 0.16, POOL)
    for k in (-1, 1):
        pf.beam(paving, a + v * (0.9 * k) + UP * (F + 0.16), b + v * (0.9 * k) + UP * (F + 0.16), 0.3, 0.2, mat=MARBLE)
        pf.beam(paving, a.lerp(b, 0.03) + v * (3.2 * k) + UP * (F + 0.4), a.lerp(b, 0.97) + v * (3.2 * k) + UP * (F + 0.4), 2.6, 0.7, mat=HEDGE)
        for i in range(12):
            q = a.lerp(b, (i + 0.5) / 12) + v * (0.95 * k)
            pf.jet(None, q.x, q.y, F + 0.2, 1.1, i * 0.5)
        for i in range(5):
            q = a.lerp(b, (i + 0.7) / 5.5) + v * (4.8 * k)
            cypress(trees, q.x, q.y, F + 0.1, 0.45)
    # the water stair gardens below: long hedges and cypresses
    for i in range(11):
        cypress(trees, 318 - i * 4.6, 176 + i * 3.4, None, 0.9)
        cypress(trees, 326 - i * 4.6, 188 + i * 3.4, None, 0.9)
    for i in range(16):
        cypress(trees, 372 + i * 1.2 + rnd.uniform(-1, 1), 190 - i * 6.5, None, 0.95)


def gardens(trees):
    """Cypresses where the photographs show them: along the wall walks, round the church, above the Partal."""
    for x0_, y0_, x1_, y1_, n, s in ((-132, 18, -118, 80, 10, 0.8), (-190, 27, -232, 31, 8, 0.75), (44, 30, 66, 62, 9, 1.0), (45, 86, 72, 84, 6, 0.9),
                                     (24, -6, 60, -16, 7, 1.0), (104, 40, 170, 30, 12, 0.95), (100, 58, 150, 52, 8, 0.85), (-96, 48, -110, 72, 5, 0.9)):
        for i in range(n):
            t = i / max(1, n - 1)
            cypress(trees, x0_ + (x1_ - x0_) * t + rnd.uniform(-1.5, 1.5), y0_ + (y1_ - y0_) * t + rnd.uniform(-1.5, 1.5), None, s * rnd.uniform(0.85, 1.2))
    # the thick wood on the slope below the north wall (elms and other broad trees), with a few cypresses through it
    wall = ring("wall")
    inside = lambda x, y: sum(1 for a, b in zip(wall, wall[1:] + wall[:1]) if (a.y > y) != (b.y > y) and x < a.x + (b.x - a.x) * (y - a.y) / (b.y - a.y)) % 2 == 1
    for i in range(26000):
        x, y = rnd.uniform(-330, 300), rnd.uniform(20, 240)
        near = min((V((x, y, 0)) - q).length for q in wall)
        if inside(x, y) or near < 4.0 or near > 95 or pf.gz(x, y) > -4 or pf.gz(x, y) < -58 or (-46 < x < 45 and 30 < y < 120) or (300 < x < 400 and y > 110):
            continue
        k = rnd.random()
        s = rnd.uniform(0.9, 1.4) * (0.7 if near < 12 else 1.0)
        trees.append((x, y, pf.gz(x, y) - (1.5 if near < 12 else 0.8), s * (1.25 if k > 0.86 else 1.0), 5 if k > 0.86 else 6 if k > 0.82 else 2 if k > 0.74 else 1 if k > 0.34 else 0, rnd.uniform(0, 6.28)))      # elms and other broad trees, with cypresses that stay green in winter


def build(mp):
    M = materials()
    bm, pv = bmesh.new(), bmesh.new()
    trees = []
    long_wall(bm)
    done("al_wall", bm, M)
    bm = bmesh.new()
    towers(bm)
    done("al_towers", bm, M)
    bm = bmesh.new()
    alcazaba(bm, pv)
    done("al_alcazaba", bm, M)
    bm = bmesh.new()
    nasrid(bm, pv)
    partal(bm, pv, trees)
    done("al_nasrid", bm, M)
    bm = bmesh.new()
    carlos(bm, pv)
    done("al_carlos", bm, M)
    bm = bmesh.new()
    church(bm)
    done("al_church", bm, M)
    bm = bmesh.new()
    generalife(bm, pv, trees)
    done("al_generalife", bm, M)
    done("gd_courts", pv, M)
    gardens(trees)
    mp.extra_trees = [(t[0], t[1], t[2] - pf.gz(t[0], t[1]), *t[3:]) for t in trees]      # the engine adds the ground height itself
    # people at the mirador across the valley, on the plaza by the palace and on the watch tower
    for i in range(14):
        pf.stand(-118 + rnd.uniform(-9, 9), 30 + rnd.uniform(-22, 22), facing=rnd.uniform(0, 360))
    pf.walk([(-125, -5, pf.gz(-125, -5)), (-118, 25, pf.gz(-118, 25)), (-122, 55, pf.gz(-122, 55))], people=26, width=5)
    pf.walk([(-84, 50, pf.gz(-84, 50)), (-82, 0, pf.gz(-82, 0)), (-72, -30, pf.gz(-72, -30))], people=14, width=3)
    return {"height": 45.0}
