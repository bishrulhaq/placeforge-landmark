"""Borobudur, Magelang, Central Java. After refs/cc_03, cc_07, cc_08, cc_10, cc_14 and cc_19.
Terrace plans, ring sizes and stupa rings follow the OpenStreetMap parts of the monument; heights are scaled to 35.4 m.
x = east, y = north, measured from the monument's centre."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *
from kit22 import loft as kit_loft

CX, CY = 2.0, -4.4
KEEP_OUT = [(CX, CY, 132.0)]       # the monument and the open lawns round it
S1, S2, S3, BASE, DARK, PAVE, FIG, GRAVEL, GRASS, STUPA, TERR = range(11)
rnd = random.Random(11)
counts = {"niches": 0, "stupas32": 0, "stupas24": 0, "stupas16": 0}


def outline(spec):
    """A redented square from the OSM parts: half widths of the five steps of one side."""
    return [V((x, y, 0)) for x, y in spec]


# plan of each square level, anticlockwise, from map/osm.json (metres from the centre)
L = [
    [(41.6, 28.7), (45, 28.7), (45, 11.8), (48.9, 11.8), (48.9, -15), (45, -15), (45, -31.1), (41.8, -31.1), (41.8, -45), (29.7, -45), (29.7, -48.2), (12.8, -48.2), (12.8, -51.3), (-13.6, -51.3), (-13.6, -48.2), (-30.4, -48.2), (-30.4, -45.1), (-42.4, -45.1), (-42.4, -31.1), (-45.5, -31.1), (-45.5, -14.8), (-49.4, -14.8), (-49.4, 11.9), (-45.5, 11.9), (-45.5, 28.7), (-42.5, 28.7), (-42.5, 41.5), (-30.1, 41.5), (-30.1, 43.8), (-13.6, 43.8), (-13.6, 46), (12.8, 46), (12.8, 43.8), (29.9, 43.8), (29.9, 41.6), (41.6, 41.6)],
    [(41, 7.8), (44.3, 7.8), (44.3, -11.3), (41, -11.3), (41, -26.6), (38.5, -26.6), (38.5, -40.7), (26.1, -40.7), (26.1, -44.1), (8.3, -44.1), (8.3, -48.1), (-9.9, -48.1), (-9.9, -44.3), (-27.8, -44.3), (-27.8, -41.1), (-39, -41.1), (-39, -26.6), (-42, -26.6), (-42, -11.2), (-45.3, -11.2), (-45.3, 8), (-42, 8), (-42, 24.6), (-39.3, 24.6), (-39.3, 37.5), (-27.9, 37.5), (-27.9, 39.4), (-9.1, 39.4), (-9.1, 42.2), (8.3, 42.2), (8.3, 39.8), (25.1, 39.8), (25.1, 37.8), (38.3, 37.8), (38.3, 24.6), (41, 24.6)],
    [(37, 3.6), (40.1, 3.6), (40.1, -7.2), (37, -7.2), (37, -23), (34.2, -23), (34.2, -37), (22.8, -37), (22.8, -40.5), (5.1, -40.5), (5.1, -44), (-6.2, -44), (-6.2, -40.5), (-24.2, -40.5), (-24.2, -37), (-35.5, -37), (-35.5, -23), (-38.3, -23), (-38.3, -6.7), (-41.1, -6.7), (-41.1, 4), (-38.3, 4), (-38.3, 21.2), (-35.6, 21.2), (-35.6, 33.7), (-24.3, 33.7), (-24.3, 36.4), (-5.7, 36.4), (-5.7, 39.4), (5.5, 39.4), (5.5, 36.4), (22.8, 36.4), (22.8, 33.7), (34.1, 33.7), (34.1, 21.2), (37, 21.2)],
    [(30.4, 17.6), (33.2, 17.6), (33.2, .9), (36.7, .9), (36.7, -3.7), (33.3, -3.7), (33.3, -19.1), (30.4, -19.1), (30.4, -33.2), (17.3, -33.2), (17.3, -36.5), (2.1, -36.5), (2.1, -40), (-2.9, -40), (-2.9, -36.6), (-17.9, -36.6), (-17.9, -33.2), (-31.5, -33.2), (-31.5, -19.4), (-34.6, -19.4), (-34.6, -3.7), (-37.8, -3.7), (-37.8, .9), (-34.8, .9), (-34.8, 17.4), (-31.5, 17.4), (-31.5, 30.2), (-18.4, 30.2), (-18.4, 33.1), (-2.6, 33.1), (-2.6, 36.6), (2.4, 36.6), (2.4, 33.3), (16.8, 33.3), (16.8, 30.2), (30.4, 30.2)],
    [(14.1, 26.1), (26.5, 26.1), (26.5, 13.8), (29.4, 13.8), (29.4, -15.3), (26.7, -15.3), (26.7, -28.4), (14.2, -28.4), (14.2, -32.2), (-15, -32.2), (-15, -28.6), (-27.5, -28.6), (-27.5, -15.3), (-30.4, -15.3), (-30.4, 13.8), (-27.7, 13.8), (-27.7, 25.9), (-15.2, 25.9), (-15.2, 29.8), (14.1, 29.8)],
]
L = [[V((x, y, 0)) for x, y in p[::-1]] for p in L]     # the map runs clockwise; the code wants anticlockwise
ZF = [5.0, 7.6, 10.6, 13.6, 16.6, 19.4]         # top of the base wall, then the top of each level (balustrades stand here)
NICHES = [26, 26, 22, 18, 16]                   # a side: 104, 104, 88, 72, 64 = 432, the published count of Buddha niches
DIRS = [(0, -1), (1, 0), (0, 1), (-1, 0)]       # south, east, north, west


def normals(P):
    return [V(((b - a).y, -(b - a).x, 0)).normalized() for a, b in zip(P, P[1:] + P[:1])]


def offset(P, d):
    """An axis-aligned anticlockwise outline moved outwards by d."""
    N = normals(P)
    return [V((p.x + d * (N[i - 1].x + N[i].x), p.y + d * (N[i - 1].y + N[i].y), 0)) for i, p in enumerate(P)]


def loft(bm, rings, m=0, smooth=False):
    """The kit's loft, turned right side out whatever way round its rings run (the wall frames here are left-handed)."""
    R = [[V(p) for p in r] for r in rings]
    c = R[0][0]
    fan = lambda r: [(r[0], r[i], r[i + 1]) for i in range(1, len(r) - 1)]
    tris = fan(R[-1]) + fan(R[0][::-1])
    for A, B in zip(R, R[1:]):
        for i in range(len(A)):
            j = (i + 1) % len(A)
            tris += fan([A[i], A[j], B[j], B[i]])
    if sum((p - c).dot((q - c).cross(r - c)) for p, q, r in tris) < 0:
        R = [r[::-1] for r in R]
    kit_loft(bm, R, m, smooth)


def quad(bm, pts, m, smooth=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = m, smooth


def obox(bm, o, t, n, a0, a1, d0, d1, z0, z1, m):
    """A box in a wall's own frame: along t from a0 to a1, out along n from d0 to d1."""
    loft(bm, [[o + t * a + n * d + V((0, 0, z)) for a, d in ((a0, d0), (a1, d0), (a1, d1), (a0, d1))] for z in (z0, z1)], m)


def stone():
    return rnd.choices((S1, S2, S3), (6, 3.2, 0.9))[0]


def prism_solid(bm, P, z0, z1, side, top=PAVE):
    n = len(P)
    lo = [bm.verts.new(p + V((0, 0, z0))) for p in P]
    hi = [bm.verts.new(p + V((0, 0, z1))) for p in P]
    for i in range(n):
        f = bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
        f.material_index = side
    f = bm.faces.new(hi)
    f.material_index = top
    bm.faces.new(lo[::-1]).material_index = side


def moulding(bm, P, z0, z1, d, m):
    """A band round an outline: one box a segment, a hand's breadth inside the wall and d proud of it."""
    N = normals(P)
    for (a, b), n in zip(zip(P, P[1:] + P[:1]), N):
        t = (b - a).normalized()
        ln = (b - a).length
        obox(bm, a, t, n, -d * 0.5, ln + d * 0.5, -0.15, d, z0, z1, m if m is not None else stone())


def wall_detail(bm, P, z0, z1, panels):
    """Foot and top mouldings, pilasters, and between them a shallow rhythm standing for the relief panels."""
    moulding(bm, P, z0, z0 + 0.35, 0.32, S1)
    moulding(bm, P, z0 + 0.35, z0 + 0.6, 0.16, S2)
    moulding(bm, P, z1 - 0.55, z1 - 0.3, 0.2, S1)
    moulding(bm, P, z1 - 0.3, z1, 0.55, S3 if rnd.random() < 0.3 else S2)
    N = normals(P)
    for (a, b), n in zip(zip(P, P[1:] + P[:1]), N):
        t = (b - a).normalized()
        ln = (b - a).length
        k = max(1, int(ln / 2.4))
        for i in range(k + 1):
            u = ln * i / k
            obox(bm, a, t, n, max(0, u - 0.2), min(ln, u + 0.2), -0.05, 0.2, z0 + 0.55, z1 - 0.5, stone())
        if panels:
            for i in range(k):
                w = ln / k
                obox(bm, a, t, n, w * i + 0.34, w * (i + 1) - 0.34, -0.05, 0.07, z0 + 0.72, z1 - 0.68, stone())
                for j in range(3):
                    u = w * i + 0.55 + (w - 1.1) * (j + 0.5) / 3
                    h = (z1 - z0 - 1.5) * rnd.uniform(0.6, 0.95)
                    obox(bm, a, t, n, u - 0.13, u + 0.13, 0.0, 0.16, z0 + 0.74, z0 + 0.74 + h, rnd.choice((S2, S3, S1)))


def figure(bm, o, t, n, z, s):
    """A small worn seated figure: crossed legs, body, head."""
    loft(bm, [[o + t * a * s + n * d * s + V((0, 0, z + c * s)) for a, d in ((-w, -dp), (w, -dp), (w * .8, dp), (-w * .8, dp))]
              for w, dp, c in ((0.5, 0.3, 0.0), (0.46, 0.27, 0.24), (0.22, 0.14, 0.3), (0.27, 0.16, 0.72), (0.09, 0.08, 0.84))], FIG)
    lathe(bm, [(0.08 * s, z + 0.82 * s), (0.16 * s, z + 0.98 * s), (0.13 * s, z + 1.1 * s), (0.02, z + 1.2 * s)], o.x, o.y, n=6, mat=FIG, smooth=False)


def ratna(bm, x, y, z, s, m=S1):
    """The small bell-shaped finial that spikes every skyline of the monument."""
    lathe(bm, [(0.42 * s, z), (0.44 * s, z + 0.16 * s), (0.28 * s, z + 0.24 * s), (0.34 * s, z + 0.34 * s), (0.31 * s, z + 0.62 * s), (0.17 * s, z + 0.8 * s),
               (0.15 * s, z + 0.9 * s), (0.08 * s, z + 0.94 * s), (0.04, z + 1.45 * s)], x, y, n=8, mat=m, smooth=False)


def niche(bm, o, t, n, z, w, up):
    """A niche shrine on a balustrade, facing out along n: jambs, a pointed arch, a dark back, a figure, a stepped crown."""
    counts["niches"] += 1
    first = len(bm.verts)
    h = w / 2
    m = stone()
    obox(bm, o, t, n, -h - 0.1, h + 0.1, -1.0, 0.5, z - 0.05, z + 1.2, m)                       # sill block
    for s in (-1, 1):
        a0, a1 = sorted((s * h, s * (h - 0.36)))
        obox(bm, o, t, n, a0, a1, -0.6, 0.38, z + 1.2, z + 2.4, m)
        obox(bm, o, t, n, a0 - 0.07, a1 + 0.07, -0.6, 0.46, z + 2.4, z + 2.57, S2)
    obox(bm, o, t, n, -h + 0.34, h - 0.34, -0.95, -0.55, z + 1.2, z + 2.8, DARK)
    ih = h - 0.36
    # the arch: a pointed gable over the opening, in two leaves so the opening stays open
    for s in (-1, 1):
        q = [(s * (h + 0.04), 2.55), (s * ih, 2.55), (0, 3.03), (0, 3.5)]
        pts = [[o + t * a + n * d + V((0, 0, z + c)) for a, c in q] for d in (-0.62, 0.42)]
        loft(bm, pts if s < 0 else pts[::-1], S1 if up % 2 else m)
    obox(bm, o, t, n, -h * 0.62, h * 0.62, -0.95, 0.0, z + 2.55, z + 3.2, stone())              # roof mass behind the gable
    obox(bm, o, t, n, -h * 0.42, h * 0.42, -0.9, 0.05, z + 3.2, z + 3.55, stone())
    c = o + n * -0.38
    ratna(bm, c.x, c.y, z + 3.55, 0.95)
    for s in (-1, 1):
        c = o + t * (s * (h - 0.14)) + n * -0.2
        ratna(bm, c.x, c.y, z + 2.57, 0.55)
    figure(bm, o + n * 0.06, t, n, z + 1.2, 1.0)
    bm.verts.ensure_lookup_table()
    for v in bm.verts[first:]:                                                                  # the shrine a little lower, so the terraces read
        v.co.z = z + (v.co.z - z) * 0.76


def balustrade(bm, P, z, count):
    """The parapet round one level with its niches: `count` a side."""
    N = normals(P)
    sides = {d: [] for d in DIRS}
    turn = lambda i: (P[i] - P[i - 1]).cross(P[(i + 1) % len(P)] - P[i]).z
    posts = [p + V((0, 0, z)) for i, p in enumerate(P) if turn(i) < 0]        # no pinnacle in an inner corner: the niche there fills it
    posts = [q - V((0, 0, z)) for q in posts]
    inner = list(posts)
    posts = []
    for (a, b), n in zip(zip(P, P[1:] + P[:1]), N):
        t, ln = (b - a).normalized(), (b - a).length
        mid = (a + b) / 2
        d = DIRS[(1 if mid.x > 0 else 3)] if abs(mid.x) > abs(mid.y) else DIRS[(2 if mid.y > 0 else 0)]
        spans = [(0.0, ln)]
        if abs(n.x - d[0]) + abs(n.y - d[1]) < 0.1:                                             # a face of this side: leave the stair open
            u0 = -a.dot(t)
            if 0 < u0 < ln:
                spans = [(0.0, u0 - 1.9), (u0 + 1.9, ln)]
        for u0, u1 in spans:
            if u1 - u0 < 0.25:
                continue
            obox(bm, a, t, n, u0, u1, -0.9, -0.05, z - 0.05, z + 1.0, stone())
            obox(bm, a, t, n, u0, u1, -1.0, 0.18, z + 1.0, z + 1.2, S3)
            obox(bm, a, t, n, u0, u1, -0.9, 0.2, z - 0.06, z + 0.22, S2)
            sides[d].append((a, t, n, u0, u1))
    for d, segs in sides.items():
        use = [s for s in segs if s[4] - s[3] >= 1.5]
        tot = sum(s[4] - s[3] for s in use)
        share = [count * (s[4] - s[3]) / tot for s in use]
        k = [int(v) for v in share]
        for i in sorted(range(len(use)), key=lambda i: k[i] - share[i])[:count - sum(k)]:
            k[i] += 1
        for (a, t, n, u0, u1), m in zip(use, k):
            step = (u1 - u0) / m if m else (u1 - u0)
            w = min(2.05, step * 0.8)
            for i in range(m):
                niche(bm, a + t * (u0 + step * (i + 0.5)), t, n, z, w, i)
            for i in range(1, m):                                                               # a finial between two niches
                c = a + t * min(u1 - 0.3, max(u0 + 0.3, u0 + step * i)) + n * -0.45
                ratna(bm, c.x, c.y, z + 1.18, 0.72, stone())
                obox(bm, c, t, n, -0.26, 0.26, 0.4, 0.62, z - 0.5, z + 0.12, stone())           # water spout and carving under the cornice
        for (a, t, n, u0, u1) in segs:                                                          # corner pinnacles
            for u in (u0 + 0.35, u1 - 0.35):
                c = a + t * u + n * -0.45
                if any((c - q).length < 1.35 for q in posts) or any((c.xy - q.xy).length < 2.2 for q in inner):              # one pinnacle where two faces meet
                    continue
                posts.append(c.copy())
                obox(bm, c, t, n, -0.36, 0.36, -0.36, 0.36, z + 1.1, z + 1.7, stone())
                ratna(bm, c.x, c.y, z + 1.7, 1.05)


def reach(P, d):
    """How far an outline goes on the line of the stair, in direction d."""
    d = V((d[0], d[1], 0))
    t = V((-d.y, d.x, 0))
    return max(a.dot(d) for a, b in zip(P, P[1:] + P[:1]) if (a.dot(t)) * (b.dot(t)) <= 0)


def gate(bm, d, r, z):
    """The arched gate where a stair passes a balustrade, crowned with a kala head and finials."""
    n = V((d[0], d[1], 0))
    t = V((-n.y, n.x, 0))
    o = n * r
    for s in (-1, 1):
        a0, a1 = sorted((s * 1.15, s * 2.15))
        obox(bm, o, t, n, a0, a1, -1.1, 0.5, z - 0.1, z + 2.7, stone())
        obox(bm, o, t, n, a0 - 0.12, a1 + 0.12, -1.18, 0.6, z + 2.7, z + 2.95, S2)
        c = o + t * (s * 1.75) + n * -0.25
        ratna(bm, c.x, c.y, z + 2.95, 1.25)
        q = [(s * 1.75, 2.9), (s * 1.15, 2.9), (0, 3.55), (0, 4.4)]
        pts = [[o + t * a + n * dd + V((0, 0, z + c)) for a, c in q] for dd in (-0.9, 0.35)]
        loft(bm, pts if s < 0 else pts[::-1], S1)
    obox(bm, o, t, n, -0.55, 0.55, -0.2, 0.62, z + 3.3, z + 3.95, S2)                           # the kala head
    obox(bm, o, t, n, -0.8, 0.8, -0.85, 0.25, z + 3.9, z + 4.3, stone())
    ratna(bm, o.x - n.x * 0.3, o.y - n.y * 0.3, z + 4.3, 1.25)


def stair(bm, d, r0, r1, z0, z1, w, cheeks=True):
    """A flight outside a wall: from radius r0 (foot) to r1 (the wall's edge), climbing z0 to z1."""
    n = V((d[0], d[1], 0))
    t = V((-n.y, n.x, 0))
    k = max(3, int(round((z1 - z0) / 0.27)))
    for i in range(k):
        r = r0 + (r1 - r0) * i / k
        obox(bm, V(), t, n, -w / 2, w / 2, r1 - 0.5, r, z0 - 0.05, z0 + (z1 - z0) * (i + 1) / k, S3 if i % 2 else S2)
    if cheeks:
        for s in (-1, 1):
            a0, a1 = sorted((s * w / 2, s * (w / 2 + 0.42)))
            q = [(r1 - 0.5, z0 - 0.05), (r0 + 0.2, z0 - 0.05), (r0 + 0.2, z0 + 0.55), (r1 - 0.5, z1 + 0.6)]
            pts = [[t * a + n * r + V((0, 0, z)) for r, z in q] for a in (a0, a1)]
            loft(bm, pts[::-1], S2)
            c = t * ((a0 + a1) / 2) + n * (r0 + 0.25)
            lathe(bm, [(0.34, z0 + 0.4), (0.42, z0 + 0.75), (0.26, z0 + 1.0), (0.05, z0 + 1.05)], c.x, c.y, n=8, mat=S3, smooth=False)      # makara head


def lion(bm, d, r, off):
    n = V((d[0], d[1], 0))
    t = V((-n.y, n.x, 0))
    o = n * r + t * off
    obox(bm, o, t, n, -0.6, 0.6, -0.8, 0.8, -0.05, 0.45, S1)
    obox(bm, o, t, n, -0.42, 0.42, -0.6, 0.15, 0.4, 1.0, S2)
    loft(bm, [[o + t * a + n * q + V((0, 0, z)) for a, q in ((-w, y0), (w, y0), (w * .8, y1), (-w * .8, y1))]
              for w, y0, y1, z in ((0.34, -0.1, 0.55, 0.4), (0.4, -0.25, 0.5, 1.25), (0.22, -0.05, 0.4, 1.55))], S2)
    loft(bm, [[o + t * a + n * q + V((0, 0, z)) for a, q in ((-w, -0.05), (w, -0.05), (w * .8, 0.6), (-w * .8, 0.6))] for w, z in ((0.25, 1.4), (0.36, 1.75), (0.18, 2.05))], S2)


# ---- the 72 openwork stupas ----
BELL = [(1.40, 1.12), (1.43, 1.40), (1.38, 1.85), (1.26, 2.30), (1.06, 2.66)]      # radius, height of the pierced part


def bell_r(z):
    return lerp([(h, r) for r, h in BELL], z)


def stupa(bm, x, y, z, ring, turn):
    s = 0.92
    P = lambda r, a, h: V((x + r * s * math.cos(a), y + r * s * math.sin(a), z + h * s))
    m = STUPA
    lathe(bm, [(2.06 * s, z - 0.03), (2.06 * s, z + 0.22 * s), (1.86 * s, z + 0.24 * s), (1.92 * s, z + 0.42 * s), (1.84 * s, z + 0.56 * s), (1.66 * s, z + 0.6 * s), (1.74 * s, z + 0.76 * s),
               (1.62 * s, z + 0.9 * s), (1.46 * s, z + 0.93 * s), (1.5 * s, z + 1.06 * s), (1.40 * s, z + 1.12 * s)], x, y, n=20, mat=m, smooth=False)
    lathe(bm, [(1.40 * s, z + 1.115 * s), (1.15 * s, z + 1.12 * s), (0.05, z + 1.12 * s)], x, y, n=20, mat=PAVE, smooth=False)
    cols, rows, t = 16, 4, 0.2
    za, zb = BELL[0][1], BELL[-1][1]
    for j in range(rows):
        z0, z1 = za + (zb - za) * j / rows, za + (zb - za) * (j + 1) / rows
        zm = (z0 + z1) / 2
        mj = STUPA
        for i in range(cols):
            a0 = turn + 2 * math.pi * (i + 0.5 * (j % 2)) / cols
            da = 2 * math.pi / cols
            uv = lambda u, v, dr=0.0: P(bell_r(z0 + (z1 - z0) * v) - dr, a0 + da * u, z0 + (z1 - z0) * v)
            C = [(0, 0), (1, 0), (1, 1), (0, 1)]
            if ring < 2:                                                            # diamond openings on the two lower rings
                H = [(0.5, 0.1), (0.84, 0.5), (0.5, 0.9), (0.16, 0.5)]
                F = [(C[0], C[1], H[0]), (C[1], H[1], H[0]), (C[1], C[2], H[1]), (C[2], H[2], H[1]), (C[2], C[3], H[2]), (C[3], H[3], H[2]), (C[3], C[0], H[3]), (C[0], H[0], H[3])]
            else:                                                                   # square openings on the top ring
                H = [(0.26, 0.2), (0.74, 0.2), (0.74, 0.8), (0.26, 0.8)]
                F = [(C[k], C[(k + 1) % 4], H[(k + 1) % 4], H[k]) for k in range(4)]
            for f in F:
                quad(bm, [uv(*p) for p in f], mj)
                quad(bm, [uv(*p, t) for p in f][::-1], DARK)
            for k in range(4):                                                      # the thickness of the stone round each hole
                p, q = H[k], H[(k + 1) % 4]
                quad(bm, [uv(*p), uv(*q), uv(*q, t), uv(*p, t)], STUPA)
    lathe(bm, [(1.06 * s, z + 2.655 * s), (1.10 * s, z + 2.72 * s), (0.86 * s, z + 2.92 * s), (0.5 * s, z + 3.0 * s), (0.05, z + 3.0 * s)], x, y, n=20, mat=m, smooth=False)
    lathe(bm, [(1.06 * s - t, z + 2.655 * s), (0.05, z + 2.75 * s)], x, y, n=20, mat=DARK, smooth=False)
    n = 4 if ring < 2 else 8
    a = 45.0 if n == 4 else 22.5
    lathe(bm, [(0.05, z + 2.98 * s), (0.78 * s, z + 2.98 * s), (0.78 * s, z + 3.34 * s), (0.05, z + 3.34 * s)], x, y, n=n, mat=m, smooth=False, a0=a + math.degrees(turn), a1=a + 360 + math.degrees(turn))
    lathe(bm, [(0.34 * s, z + 3.3 * s), (0.18 * s, z + 4.75 * s), (0.02, z + 4.77 * s)], x, y, n=8, mat=m, smooth=False)
    o = V((x, y, 0))
    u = V((x, y, 0)).normalized()
    figure(bm, o, V((-u.y, u.x, 0)), u, z + 1.12 * s, 1.15)


def central(bm, z):
    """The plain main stupa: stepped feet, lotus ring, a broad bell, the square harmika and the eight-sided tapering spire."""
    lathe(bm, [(9.1, z - 0.05), (9.1, z + 0.5), (8.5, z + 0.55), (8.5, z + 0.9), (7.6, z + 0.95), (7.6, z + 1.4), (6.6, z + 1.5), (6.9, z + 1.85), (6.4, z + 2.15), (5.9, z + 2.2), (6.1, z + 2.5), (5.25, z + 2.6)], n=40, mat=S2, smooth=False)
    for i, (z0, r0, z1, r1) in enumerate(((2.55, 5.05, 3.4, 5.15), (3.4, 5.15, 4.3, 5.05), (4.3, 5.05, 5.1, 4.7), (5.1, 4.7, 5.7, 4.05), (5.7, 4.05, 6.15, 3.05), (6.15, 3.05, 6.35, 2.0))):
        lathe(bm, [(r0, z + z0), (r1, z + z1)], n=40, mat=STUPA, smooth=False)
    lathe(bm, [(5.22, z + 4.05), (5.28, z + 4.2), (5.14, z + 4.35)], n=40, mat=STUPA, smooth=False)
    lathe(bm, [(2.0, z + 6.34), (0.05, z + 6.36)], n=40, mat=STUPA, smooth=False)
    hip(bm, 0, 0, 4.1, 4.1, z + 6.2, z + 6.55, 4.1, 4.1, STUPA)
    hip(bm, 0, 0, 3.7, 3.7, z + 6.55, z + 7.35, 3.5, 3.5, STUPA)
    lathe(bm, [(1.5, z + 7.3), (1.35, z + 7.6), (0.82, z + 10.4), (0.05, z + 10.4)], n=8, mat=STUPA, smooth=False, a0=22.5, a1=382.5)


def build(mp):
    glow = (1.0, 0.72, 0.42)
    M = [mat("bo_andesite", (0.105, 0.100, 0.091), 0.95, 0.0, glow, 0.035), mat("bo_andesite_mid", (0.170, 0.158, 0.138), 0.95, 0.0, glow, 0.035),
         mat("bo_andesite_pale", (0.30, 0.29, 0.25), 0.95, 0.0, glow, 0.035), mat("bo_base", (0.135, 0.108, 0.076), 0.95, 0.0, glow, 0.04),
         mat("bo_shadow", (0.012, 0.011, 0.010), 1.0), mat("bo_paving", (0.115, 0.105, 0.090), 0.95), mat("bo_figure", (0.105, 0.098, 0.088), 0.95),
         mat("bo_gravel", (0.30, 0.23, 0.155), 1.0), mat("bo_grass", (0.085, 0.165, 0.030), 1.0),
         mat("bo_stupa", (0.048, 0.045, 0.042), 0.95, 0.0, glow, 0.07), mat("bo_terrace", (0.255, 0.240, 0.205), 0.95)]
    b = bmesh.new()
    st = bmesh.new()                        # the 72 stupas and the main stupa, their own mesh: darker stone than the terraces they stand on
    # ---- the foot: a low outer wall, a walkway, then the tall base wall that buries the first relief storey
    foot = offset(L[0], 10.0)
    prism_solid(b, foot, -0.6, 2.0, S1)
    moulding(b, foot, 1.75, 2.02, 0.14, S1)
    base = offset(L[0], 6.0)
    prism_solid(b, base, 1.9, ZF[0], BASE)
    moulding(b, base, 1.95, 2.5, 0.3, S1)
    moulding(b, base, ZF[0] - 0.9, ZF[0] - 0.55, 0.2, S1)
    moulding(b, base, ZF[0] - 0.55, ZF[0], 0.55, None)
    for (p, q), n in zip(zip(base, base[1:] + base[:1]), normals(base)):           # the little carved antefixes on the base cornice
        t, ln = (q - p).normalized(), (q - p).length
        for i in range(int(ln / 3.0) + 1):
            u = min(ln - 0.4, 0.4 + 3.0 * i)
            c = p + t * u + n * 0.05
            obox(b, c, t, n, -0.34, 0.34, -0.3, 0.25, ZF[0] - 0.02, ZF[0] + 0.35, stone())
            ratna(b, c.x, c.y, ZF[0] + 0.35, 0.6)
    moulding(b, offset(L[0], 2.6), ZF[0] - 0.02, ZF[0] + 0.5, 0.0, S1)              # the sloping foot of the first gallery wall
    # ---- the five square levels
    z = ZF[0]
    for i, P in enumerate(L):
        top = ZF[i + 1]
        prism_solid(b, P, z - 0.05, top, S2 if i == 0 else S1)
        wall_detail(b, P, z, top, panels=True)
        balustrade(b, P, top, NICHES[i])
        for d in DIRS:
            gate(b, d, reach(P, d) - 0.15, top)
        z = top
    # ---- stairs in the middle of all four sides
    for d in DIRS:
        rf, rb = reach(foot, d), reach(base, d)
        stair(b, d, rf + 2.4, rf, 0.0, 2.0, 3.6)
        stair(b, d, rb + 2.8, rb, 2.0, ZF[0], 3.2)
        prev, z = rb, ZF[0]
        for i, P in enumerate(L):
            r, top = reach(P, d), ZF[i + 1]
            stair(b, d, r + min(prev - r - 0.35, (top - z) * 1.05), r, z, top, 2.2, cheeks=i == 0)
            prev, z = r, top
        for s in (-1, 1):
            lion(b, d, rf + 3.6, s * 3.4)
            lion(b, d, rb + 2.2, s * 3.0)
    # ---- the three round terraces and their stupas
    RT = [(26.2, ZF[5], 21.4), (20.4, 21.4, 23.3), (14.4, 23.3, 25.2)]
    for k, (r, z0, z1) in enumerate(RT):
        lathe(b, [(r, z0 - 0.05), (r, z0 + 0.25), (r - 0.18, z0 + 0.3), (r - 0.18, z1 - 0.4), (r + 0.06, z1 - 0.3), (r + 0.06, z1)], n=72, mat=(S2, S1, S2)[k], smooth=False)
        lathe(b, [(r + 0.06, z1), (0.05, z1 + 0.02)], n=72, mat=TERR, smooth=False)
        for d in DIRS:
            stair(b, d, r + (1.9 if k == 0 else 1.25), r, z0, z1, 1.7, cheeks=False)
    for k, (num, r, z1) in enumerate(((32, 23.6, 21.4), (24, 17.4, 23.3), (16, 11.7, 25.2))):
        for i in range(num):
            a = 2 * math.pi * (i + 0.5) / num                                       # half a step off the axes, so the stairs pass between
            stupa(st, r * math.cos(a), r * math.sin(a), z1, k, a)
            counts["stupas%d" % num] += 1
    central(st, 25.0)
    # ---- the court: sandy gravel round the monument and a strip of lawn at the wall
    for d0, d1, m, zz in ((12.3, 14.5, GRAVEL, 0.05), (10.05, 12.3, GRASS, 0.07)):                  # flat rings of ground, not slabs
        A, B = offset(L[0], d0), offset(L[0], d1)
        for i in range(len(A)):
            j = (i + 1) % len(A)
            quad(b, [A[i] + V((0, 0, zz)), B[i] + V((0, 0, zz)), B[j] + V((0, 0, zz)), A[j] + V((0, 0, zz))], m)
    done("bo_temple", b, M, 0.0, (CX, CY))
    done("bo_stupas", st, M, 0.0, (CX, CY))
    rod = bmesh.new()
    prism(rod, (CX, CY, 35.3), (CX, CY, 39.2), 0.06, n=5, mat=0)
    pf.mesh_obj("bo_rod", rod, [mat("bo_metal", (0.35, 0.35, 0.36), 0.4, 0.8)])["pf_fx"] = True
    # ---- people: on the walkways and the round terraces, and on the court
    for r, z, n in ((25.3, 21.42, 16), (19.4, 23.32, 8)):
        pf.walk([(CX + r * math.cos(2 * math.pi * i / 36), CY + r * math.sin(2 * math.pi * i / 36), z) for i in range(37)], people=n, width=0.6)
    court = [(p.x + CX, p.y + CY) for p in offset(L[0], 12.8)]
    pf.walk([(x, y, 0.1) for x, y in court + court[:1]], people=34, width=1.6)
    print("borobudur counts:", counts)
    return {"height": 35.4}
