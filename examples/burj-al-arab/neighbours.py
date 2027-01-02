"""Round the tower: the island (rock armour of hollow blocks, deck, ring road, palms), the 2016 terrace, the causeway and its gate,
the Jumeirah Beach Hotel wave, Wild Wadi, the wind towers of Madinat Jumeirah, the beach and the boats.
Read from the map by map_prep.py into site.json. Heights are metres above the sea (the ground of the scene)."""
import bmesh, json, math, os, random, sys
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "site.json")))
Z0, ZT = 5.5, 3.2          # island deck, terrace deck (by eye from refs/cc_02 and cc_24)
rnd = random.Random(11)
(WHITE, PAVE, ARMOUR, ROCK, ROAD, LAWN, TRUNK, FROND, POOL, SAND, WOOD, DARK, GLASS, PALE, TAN, RED, BLUE, YELLOW, SHINGLE, SHORE_SAND) = range(20)


def mats():
    c = [("is_white", (0.78, 0.78, 0.76), 0.5), ("is_pave", (0.55, 0.46, 0.34), 0.9), ("is_armour", (0.44, 0.41, 0.36), 0.9), ("is_boulder", (0.27, 0.20, 0.13), 0.95),
         ("is_asphalt", (0.055, 0.055, 0.058), 0.9), ("is_lawn", (0.09, 0.19, 0.035), 0.95), ("is_trunk", (0.16, 0.11, 0.06), 0.95), ("is_frond", (0.035, 0.095, 0.022), 0.8),
         ("is_azure", (0.015, 0.50, 0.55), 0.12), ("sand_terrace", (0.62, 0.50, 0.33), 0.95), ("is_wood", (0.30, 0.18, 0.09), 0.7), ("is_dark", (0.028, 0.04, 0.055), 0.2),
         ("is_glass", (0.06, 0.16, 0.24), 0.1), ("is_pale", (0.55, 0.57, 0.58), 0.6), ("is_tan", (0.55, 0.37, 0.19), 0.9), ("is_red", (0.55, 0.04, 0.02), 0.4),
         ("is_blue", (0.02, 0.16, 0.50), 0.4), ("is_yellow", (0.75, 0.45, 0.02), 0.4)]
    out = [mat(n, col, r, 0.4 if n in ("is_glass", "is_dark") else 0.0) for n, col, r in c]
    out += [mat("is_shingle", (0.62, 0.52, 0.36), 0.95), mat("sand_beach", (0.74, 0.60, 0.39), 0.97), mat("is_light", (0.8, 0.75, 0.6), 0.5, 0.0, (1.0, 0.72, 0.38), 1.5)]
    return out


def flat(bm, loops, z, m):
    V3 = [[Vector((p[0], p[1], z)) for p in l] for l in loops]
    vs = [bm.verts.new(p) for l in V3 for p in l]
    for t in tessellate_polygon(V3):
        try:
            f = bm.faces.new([vs[i] for i in t])
        except ValueError:
            continue
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
        f.material_index = m


def skirt(bm, loop, z0, z1, m):
    n = len(loop)
    for i in range(n):
        a, b = loop[i], loop[(i + 1) % n]
        f = bm.faces.new([bm.verts.new((p[0], p[1], z)) for p, z in ((a, z0), (b, z0), (b, z1), (a, z1))])
        f.material_index = m


def area(loop):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1])) / 2


def inset(loop, d):
    """Every point moved d metres inwards (a gentle outline, so the mitre stays small)."""
    s = 1 if area(loop) > 0 else -1
    out = []
    n = len(loop)
    for i in range(n):
        a, b, c = Vector(loop[i - 1]), Vector(loop[i]), Vector(loop[(i + 1) % n])
        e1, e2 = (b - a).normalized(), (c - b).normalized()
        n1, n2 = Vector((-e1.y, e1.x)) * s, Vector((-e2.y, e2.x)) * s
        k = n1 + n2
        k *= d / max(1.0 + n1.dot(n2), 0.5)
        out.append((b.x + k.x, b.y + k.y))
    return out


def along(pts, step, closed=False):
    """(x, y, ux, uy) every step metres along a line."""
    P = list(pts) + ([pts[0]] if closed else [])
    left = step / 2
    for a, b in zip(P, P[1:]):
        L = math.dist(a, b)
        if L < 1e-3:
            continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        while left < L:
            yield a[0] + ux * left, a[1] + uy * left, ux, uy
            left += step
        left -= L


def palm(bm, x, y, z, h, full=True):
    lean = Vector((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), 0))
    top = Vector((x, y, z + h)) + lean
    prism(bm, (x, y, z - 0.1), top, 0.34 if full else 0.22, 0.24 if full else 0.15, 6, TRUNK)
    prism(bm, top - Vector((0, 0, 0.5)), top + Vector((0, 0, 0.7)), 0.5, 0.2, 6, TRUNK, cap=True)
    n = 11 if full else 8
    R = 3.9 if full else 2.2
    for i in range(n):
        a = 2 * math.pi * (i + rnd.random() * 0.5) / n
        d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        up = rnd.uniform(0.6, 1.7) if i % 2 else rnd.uniform(-0.1, 0.7)
        p = [top + Vector((0, 0, 0.4)), top + d * R * 0.5 + Vector((0, 0, 0.4 + up)), top + d * R + Vector((0, 0, up - (1.6 if full else 0.8)))]
        w = [0.25, 0.75 if full else 0.65, 0.05]
        for k in (0, 1):
            for side in (-1, 1):
                q = [p[k], p[k + 1], p[k + 1] + s * side * w[k + 1] - Vector((0, 0, 0.3)), p[k] + s * side * w[k] - Vector((0, 0, 0.2))]
                f = bm.faces.new([bm.verts.new(v) for v in (q if side > 0 else q[::-1])])
                f.material_index = FROND


def block(bm, c, u, v, n, r=1.25):
    """One hollow armour unit lying on the slope: a ring of eight sides with a hole through it."""
    ang = [2 * math.pi * (i + 0.5) / 8 for i in range(8)]
    ring = lambda rr, h: [c + u * math.cos(a) * rr + v * math.sin(a) * rr + n * h for a in ang]
    R = [[bm.verts.new(p) for p in ring(rr, h)] for rr, h in ((r, -0.5), (r, 0.55), (r * 0.52, 0.55), (r * 0.48, -0.1))]
    for A, B, m in ((R[0], R[1], ARMOUR), (R[1], R[2], PALE), (R[2], R[3], ARMOUR)):
        for i in range(8):
            j = (i + 1) % 8
            bm.faces.new((A[i], A[j], B[j], B[i])).material_index = m
    bm.faces.new(R[3]).material_index = DARK


def boulder(bm, x, y, z, r, m=ROCK):
    pts = [Vector((x + rnd.uniform(0.6, 1.2) * r * sx, y + rnd.uniform(0.6, 1.2) * r * sy, z + rnd.uniform(0.5, 1.1) * r * 0.8 * sz)) for sx, sy, sz in
           ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    v = [bm.verts.new(p) for p in pts]
    for a, b, c in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)):
        bm.faces.new((v[a], v[b], v[c])).material_index = m


def poly_in(p, x, y):
    ins = False
    for a, b in zip(p, p[1:] + p[:1]):
        if (a[1] > y) != (b[1] > y) and x < a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]):
            ins = not ins
    return ins


def split_island():
    """The map's one outline, cut at its neck into the hotel's island and the terrace to the north west."""
    ring = [tuple(p) for p in S["island"]]
    neck_a, neck_b = (-49.0, 71.0), (-83.0, 31.0)
    ia = min(range(len(ring)), key=lambda i: math.dist(ring[i], neck_a))
    ib = min(range(len(ring)), key=lambda i: math.dist(ring[i], neck_b))
    def run(i, j):
        out = [ring[i]]
        while i != j:
            i = (i + 1) % len(ring)
            out.append(ring[i])
        return out
    A, B = run(ia, ib), run(ib, ia)
    return (A, B) if min(p[0] for p in A) > min(p[0] for p in B) else (B, A)


def island(b):
    isle, terr = split_island()
    top = inset(isle, 9.0)
    flat(b, [top], Z0, PAVE)
    # the slope under the armour
    n = len(isle)
    for i in range(n):
        j = (i + 1) % n
        q = [(*isle[i], -0.6), (*isle[j], -0.6), (*top[j], Z0), (*top[i], Z0)]
        f = b.faces.new([b.verts.new(p) for p in q])
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
        f.material_index = ARMOUR
    # five courses of hollow blocks up the slope, brown boulders along the top
    for row, t in enumerate((0.08, 0.27, 0.46, 0.65, 0.84)):
        line = inset(isle, 9.0 * t)
        z = -0.6 + (Z0 + 0.6) * t
        for k, (x, y, ux, uy) in enumerate(along(line, 2.4, True)):
            inward = Vector((-uy, ux, 0)) * (1 if area(line) > 0 else -1)
            u = Vector((ux, uy, 0))
            v = (inward * 9.0 + Vector((0, 0, Z0 + 0.6))).normalized()
            nrm = u.cross(v)
            if nrm.z < 0:
                u, nrm = -u, -nrm
            block(b, Vector((x, y, z + 0.25)) + u * (1.2 if row % 2 else 0.0), u, v, nrm, 1.22)
    for x, y, ux, uy in along(inset(isle, 9.6), 2.1, True):
        boulder(b, x + rnd.uniform(-0.5, 0.5), y + rnd.uniform(-0.5, 0.5), Z0 + 0.15, rnd.uniform(0.8, 1.4))
    rail = inset(isle, 11.6)
    for x, y, ux, uy in along(rail, 3.0, True):
        box(b, x - 0.25, y - 0.25, x + 0.25, y + 0.25, Z0, Z0 + 1.0, WHITE)
    # lawns, ring road, the turning circle with its fountain basin, lamps
    g = bmesh.new()
    for k, l in enumerate(S["lawns"]):
        flat(g, [l], Z0 + 0.10 + 0.004 * k, 0)
    pf.mesh_obj("grass_lawns", g, [M_[LAWN]])
    for r in S["ring_road"]:
        pf.ribbon(b, [(x, y) for x, y in r], 3.2, Z0 + 0.14, ROAD)
    for x, y, ux, uy in along(max(S["ring_road"], key=len), 14.0):
        prism(b, (x - uy * 4.2, y + ux * 4.2, Z0), (x - uy * 4.2, y + ux * 4.2, Z0 + 4.4), 0.12, 0.09, 6, PALE)
        box(b, x - uy * 4.2 - 0.3, y + ux * 4.2 - 0.3, x - uy * 4.2 + 0.3, y + ux * 4.2 + 0.3, Z0 + 4.4, Z0 + 4.75, 19)
        pf.glow(x - uy * 4.2, y + ux * 4.2, Z0 + 4.5, 4.5, 0.6)
    # palms: date palms in the gardens, thin fan palms along the edge (cc_24)
    for l in S["lawns"]:
        xs, ys = [p[0] for p in l], [p[1] for p in l]
        got = []
        for _ in range(500):
            x, y = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
            if poly_in(l, x, y) and all(math.hypot(x - a, y - c) > 5.5 for a, c in got):
                got.append((x, y))
        for x, y in got:
            palm(b, x, y, Z0, rnd.uniform(6.0, 9.5))
    for k, (x, y, ux, uy) in enumerate(along(inset(isle, 14.0), 10.5, True)):
        if x > -20 and y < 15 and k % 5 != 4:
            palm(b, x, y, Z0, rnd.uniform(9.0, 14.0), False)
    return isle, terr


def parasol(b, x, y, z, r=1.6, m=WHITE):
    prism(b, (x, y, z), (x, y, z + 2.62), 0.05, None, 5, PALE)
    lathe(b, [(r, z + 2.05), (0.05, z + 2.6)], x, y, n=8, mat=m, smooth=False)


def lounger(b, x, y, z, a, m=WHITE):
    c, s = math.cos(a), math.sin(a)
    q = lambda u, v: (x + u * c - v * s, y + u * s + v * c)
    loft(b, [[Vector((*q(u, v), zz)) for u, v in ((-1.0, -0.35), (0.7, -0.35), (0.7, 0.35), (-1.0, 0.35))] for zz in (z + 0.28, z + 0.42)], m)
    loft(b, [[Vector((*q(u, v), zz)) for u, v, zz in ((0.7, -0.35, z + 0.30), (1.15, -0.35, z + 0.72), (1.15, 0.35, z + 0.72), (0.7, 0.35, z + 0.30))]] +
             [[Vector((*q(u, v), zz + 0.10)) for u, v, zz in ((0.7, -0.35, z + 0.30), (1.15, -0.35, z + 0.72), (1.15, 0.35, z + 0.72), (0.7, 0.35, z + 0.30))]], m)
    for u in (-0.85, 0.55):
        box(b, *q(u, 0), *(q(u, 0)[0] + 0.1, q(u, 0)[1] + 0.1), z, z + 0.3, PALE)


def terrace(b, terr):
    flat(b, [terr], ZT, PALE)
    skirt(b, terr, -0.8, ZT, WHITE)
    # the two pools, the three pavilions
    for k, p in enumerate(S["pools"]):
        cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        z = ZT if cx < -80 else Z0 + 0.12
        flat(b, [[(cx + (x - cx) * 1.14, cy + (y - cy) * 1.06) for x, y in p]], z + 0.06 + k * 0.003, WHITE)
    pools = bmesh.new()
    for p in S["pools"]:
        cx = sum(q[0] for q in p) / len(p)
        flat(pools, [p], (ZT if cx < -80 else Z0 + 0.12) + 0.14, 0)
    for p in S["terrace_blds"]:
        p = [tuple(q) for q in p]
        z1 = ZT + 4.6
        skirt(b, p, ZT, z1 - 0.7, GLASS)
        skirt(b, inset(p, -0.9), z1 - 0.7, z1, WHITE)
        flat(b, [inset(p, -0.9)], z1, WHITE)
        for x, y, ux, uy in along(p, 3.5, True):
            box(b, x - 0.12, y - 0.12, x + 0.12, y + 0.12, ZT, z1 - 0.6, WHITE)
    for p in S["pools"]:
        cx = sum(q[0] for q in p) / len(p)
        if cx > -80:
            continue
        line = inset(p, -4.5)
        for x, y, ux, uy in along(line, 3.4, True):
            if poly_in(terr, x, y) and not any(poly_in(q, x, y) for q in S["pools"]):
                lounger(b, x, y, ZT, math.atan2(-ux, uy))
                if rnd.random() < 0.22:
                    parasol(b, x + ux * 1.4, y + uy * 1.4, ZT)
    sandy = [(x, y) for x, y in inset(terr, 6.5) if x < -130]
    if len(sandy) > 2:
        flat(b, [sandy + [(x + 14, y - 5) for x, y in sandy[::-1]]], ZT + 0.05, SAND)
        for x, y, ux, uy in along(sandy, 5.5):
            parasol(b, x + 5, y - 2, ZT + 0.05, 1.6, WHITE)
            lounger(b, x + 5, y - 3.4, ZT + 0.05, 2.7)
    rim = inset(terr, 2.5)
    for k, (x, y, ux, uy) in enumerate(along(rim, 7.5, True)):
        if x < -110:
            # a white cabana under a tent roof
            inx, iny = x - uy * (3 if area(rim) < 0 else -3), y + ux * (3 if area(rim) < 0 else -3)
            box(b, inx - 1.8, iny - 1.8, inx + 1.8, iny + 1.8, ZT, ZT + 0.25, WOOD)
            for sx in (-1.6, 1.6):
                for sy in (-1.6, 1.6):
                    box(b, inx + sx - 0.08, iny + sy - 0.08, inx + sx + 0.08, iny + sy + 0.08, ZT + 0.25, ZT + 2.5, WHITE)
            hip(b, inx, iny, 3.9, 3.9, ZT + 2.45, ZT + 3.4, mat=WHITE)
        elif k % 2 == 0:
            palm(b, x, y, ZT, rnd.uniform(5.0, 7.0), False)
    return pools


def causeway(b):
    """The bridge, shore to island. z(s): from the gate's level up to the island deck."""
    line = [tuple(p) for p in S["causeway"]]          # shore first
    cum = [0.0]
    for a, c in zip(line, line[1:]):
        cum.append(cum[-1] + math.dist(a, c))
    zof = lambda s: 0.35 + (Z0 + 0.1 - 0.35) * min(1.0, s / 150.0)
    P = []
    for i, (a, c) in enumerate(zip(line, line[1:])):
        for k in range(4):
            s = cum[i] + (cum[i + 1] - cum[i]) * k / 4
            P.append((a[0] + (c[0] - a[0]) * k / 4, a[1] + (c[1] - a[1]) * k / 4, zof(s)))
    P.append((*line[-1], zof(cum[-1])))
    N = []
    for i, p in enumerate(P):
        a, c = Vector(P[max(i - 1, 0)][:2]), Vector(P[min(i + 1, len(P) - 1)][:2])
        d = (c - a).normalized()
        N.append(Vector((-d.y, d.x, 0)))
    sect = [(-8.6, -0.25), (-7.4, -1.9), (7.4, -1.9), (8.6, -0.25), (8.6, 0.0), (-8.6, 0.0)]
    loft(b, [[Vector(p) + n * v + Vector((0, 0, z - 0.06)) for v, z in sect] for p, n in zip(P, N)], WHITE)
    for v0, v1, m, dz in ((-5.2, 5.2, ROAD, 0.03), (-0.12, 0.12, WHITE, 0.05)):
        for i in range(len(P) - 1):
            q = [Vector(P[i]) + N[i] * v0, Vector(P[i + 1]) + N[i + 1] * v0, Vector(P[i + 1]) + N[i + 1] * v1, Vector(P[i]) + N[i] * v1]
            f = b.faces.new([b.verts.new(x + Vector((0, 0, dz))) for x in q])
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
            f.material_index = m
    for sgn in (-1, 1):
        for i in range(len(P) - 1):
            a, c = Vector(P[i]) + N[i] * 8.2 * sgn, Vector(P[i + 1]) + N[i + 1] * 8.2 * sgn
            prism(b, a + Vector((0, 0, 1.15)), c + Vector((0, 0, 1.15)), 0.14, None, 5, WHITE)
            for k in range(3):
                q = a.lerp(c, k / 3)
                prism(b, q - Vector((0, 0, 0.1)), q + Vector((0, 0, 1.15)), 0.09, None, 4, WHITE)
        for i in range(2, len(P) - 2, 5):
            q = Vector(P[i]) + N[i] * 7.4 * sgn
            prism(b, q, q + Vector((0, 0, 5.0)), 0.16, 0.1, 6, PALE)
            box(b, q.x - 0.45, q.y - 0.45, q.x + 0.45, q.y + 0.45, q.z + 5.0, q.z + 5.35, 19)
            pf.glow(q.x, q.y, q.z + 5.0, 5.0, 0.8)
    for i in range(6, len(P) - 2, 5):
        x, y, z = P[i]
        if z > 2.0:
            prism(b, (x, y, -1.0), (x, y, z - 1.8), 2.0, 2.6, 10, WHITE)
    # the gate house: a white sail-shaped hut beside the road at the shore end (cc_33)
    x, y = P[3][0] + N[3].x * 14.5, P[3][1] + N[3].y * 14.5
    loft(b, [[Vector((x + dx, y + dy, zz)) for dx, dy, zz in ((-4, -3, 0), (4, -3, 0), (4, 3, 0), (-4, 3, 0))],
             [Vector((x + dx, y + dy, zz)) for dx, dy, zz in ((-4, -3, 3.0), (4, -3, 3.0), (4, 3, 3.0), (-4, 3, 3.0))]], GLASS)
    loft(b, [[Vector((x - 4.6, y - 3.6, 3.0)), Vector((x + 4.6, y - 3.6, 3.0)), Vector((x + 4.6, y + 3.6, 3.0)), Vector((x - 4.6, y + 3.6, 3.0))],
             [Vector((x - 4.6, y - 3.4, 4.6)), Vector((x + 5.4, y - 3.4, 9.0)), Vector((x + 5.4, y + 3.4, 9.0)), Vector((x - 4.6, y + 3.4, 4.6))]], WHITE)
    for sgn in (-1, 1):
        pf.walk([(p[0] + n.x * 6.4 * sgn, p[1] + n.y * 6.4 * sgn, p[2]) for p, n in zip(P[2:-1:3], N[2:-1:3])], 14, 1.4)
    return P


def hotel(b, mp):
    """Jumeirah Beach Hotel: the mapped outline, cut into slices along its length and topped with the wave of cc_01 and cc_02."""
    full = json.load(open(os.path.join(HERE, "map", "osm_full.json")))
    p = [tuple(q) for q in [x for x in full["buildings"] if x.get("h") == 104.0][0]["p"]]
    cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
    sxx = sum((q[0] - cx) ** 2 for q in p)
    syy = sum((q[1] - cy) ** 2 for q in p)
    sxy = sum((q[0] - cx) * (q[1] - cy) for q in p)
    th = 0.5 * math.atan2(2 * sxy, sxx - syy)
    u = Vector((math.cos(th), math.sin(th)))
    if u.x > 0:
        u = -u                                           # s runs from the south-east end to the north-west one
    v = Vector((-u.y, u.x))
    loc = [((Vector(q) - Vector((cx, cy))).dot(u), (Vector(q) - Vector((cx, cy))).dot(v)) for q in p]
    s0, s1 = min(a for a, _ in loc), max(a for a, _ in loc)
    def cross(s):
        xs = sorted(a[1] + (c[1] - a[1]) * (s - a[0]) / (c[0] - a[0]) for a, c in zip(loc, loc[1:] + loc[:1]) if (a[0] > s) != (c[0] > s))
        return (xs[0], xs[-1]) if len(xs) > 1 else None
    top = lambda t: lerp([(0.0, 14), (0.08, 48), (0.2, 72), (0.4, 92), (0.6, 101), (0.73, 104), (1.0, 16)], t)
    W3 = lambda s, w, z: Vector((cx + u.x * s + v.x * w, cy + u.y * s + v.y * w, z))
    N = 44
    st = []
    for i in range(N + 1):
        s = s0 + 1.0 + (s1 - s0 - 2.0) * i / N
        st.append((s, cross(s), top(i / N)))
    st = [(s, c, h) for s, c, h in st if c]
    body = [[W3(s, c[0], 0), W3(s, c[1], 0), W3(s, c[1], h), W3(s, c[0], h)] for s, c, h in st]
    loft(b, body, GLASS)
    for z in [4.0 + 4.0 * k for k in range(25)]:
        run = []
        for s, c, h in st:
            if h >= z:
                run.append((s, c))
        for (a, ca), (c2, cb) in zip(run, run[1:]):
            if c2 - a > 14:
                continue
            for k, o in ((0, -0.35), (1, 0.35)):
                q = [W3(a, ca[k], z - 0.5), W3(c2, cb[k], z - 0.5), W3(c2, cb[k] + o, z - 0.5), W3(a, ca[k] + o, z - 0.5)]
                loft(b, [q, [x + Vector((0, 0, 1.0)) for x in q]], WHITE if z < 40 + 14 * math.sin((a - s0) / (s1 - s0) * 5.5) else PALE)
    for (s, c, h), (s2, c2, h2) in zip(st, st[1:]):
        for k in (0, 1):
            prism(b, W3(s, c[k], h + 0.2), W3(s2, c2[k], h2 + 0.2), 0.9, None, 4, WHITE)
    # the lift core that stands proud at the crest
    s, c, h = st[int(0.72 * (len(st) - 1))]
    for w in (c[0] - 2.5, c[1] + 2.5):
        loft(b, [[W3(s + a, w + d, z) for a, d in ((-4, -2.4), (4, -2.4), (4, 2.4), (-4, 2.4))] for z in (0, 108)], PALE)
        prism(b, W3(s, w, 108), W3(s, w, 118), 0.25, 0.1, 5, WHITE)
        pf.flag(tuple(W3(s, w, 115.0)), tuple(W3(s, w, 117.6)), 4.5, [(0.02, 0.25, 0.08), (0.8, 0.8, 0.8), (0.02, 0.02, 0.02)])


def wild_wadi(b):
    """Wild Wadi: the brown rock hill with its tower, and the mapped flumes as coloured tubes coming off it."""
    ends = [tuple(s[0]) for s in S["slides"]]
    if not ends:
        return
    hx, hy = sorted(e[0] for e in ends)[len(ends) // 2], sorted(e[1] for e in ends)[len(ends) // 2]
    for k in range(70):
        r, a = 34 * math.sqrt(rnd.random()), rnd.uniform(0, 6.283)
        x, y = hx + r * math.cos(a), hy + r * math.sin(a)
        size = rnd.uniform(4.0, 8.0)
        boulder(b, x, y, 1.0 + (34 - r) * 0.28, size, TAN)
        prism(b, (x, y, -0.3), (x, y, 1.0 + (34 - r) * 0.28), size * 0.5, size * 0.4, 6, TAN)
    lathe(b, [(5.0, 5), (3.6, 24), (5.6, 26), (5.6, 27), (0.1, 31)], hx, hy, 10, TAN, False)
    for i, s in enumerate(S["slides"][:14]):
        col = (BLUE, RED, YELLOW, BLUE, WHITE)[i % 5]
        L = sum(math.dist(a, c) for a, c in zip(s, s[1:]))
        done_ = 0.0
        prev = None
        for x, y, ux, uy in along(s, 3.0):
            z = 1.5 + 18.0 * max(0.0, 1 - done_ / max(L, 1))
            done_ += 3.0
            q = Vector((x, y, z))
            if prev is None:
                prism(b, (x, y, 0), (x, y, z - 0.6), 0.25, None, 5, PALE)
            else:
                prism(b, prev, q, 1.5, None, 7, col)
                prism(b, (x, y, 0), (x, y, z - 0.6), 0.2, None, 5, PALE) if int(done_) % 9 == 0 else None
            prev = q


def wind_towers(b, mp):
    """The barjeel of Madinat Jumeirah, on the roofs of its mapped buildings."""
    got = []
    for bd in mp.buildings:
        p = bd["p"]
        cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        if not (-350 < cx < 260 and -950 < cy < -470) or any(math.hypot(cx - a, cy - c) < 45 for a, c in got):
            continue
        if not poly_in([tuple(q) for q in p], cx, cy):
            continue
        got.append((cx, cy))
        h = (bd.get("h") or 14.0)
        box(b, cx - 3, cy - 3, cx + 3, cy + 3, 0, h + 9, TAN)
        for dx in (-1.4, 1.4):
            for dy in (-3.05, 3.05):
                box(b, cx + dx - 0.7, cy + dy - 0.06, cx + dx + 0.7, cy + dy + 0.06, h + 4.5, h + 8, DARK)
                box(b, cx + dy - 0.06, cy + dx - 0.7, cx + dy + 0.06, cy + dx + 0.7, h + 4.5, h + 8, DARK)
        for dx in (-2.4, 0, 2.4):
            for dy in (-3.0, 3.0):
                prism(b, (cx + dx, cy + dy, h + 9.0), (cx + dx, cy + dy, h + 11.0), 0.16, None, 4, WOOD)
        box(b, cx - 3.4, cy - 3.4, cx + 3.4, cy + 3.4, h + 8.6, h + 9.2, TAN)


def near_eye(x, y, r=14.0):
    return math.hypot(x - EYE[0], y - EYE[1]) < r


def beach(b, mp):
    """The sand, parasols in rows with sunbeds, a few bright ones on the public beach, and people on the tide line."""
    shore = [tuple(p) for p in S["shore"]]
    wet = mp.in_water
    n_par = 0

    def inland(x, y, ux, uy):
        nx, ny = -uy, ux
        return (-nx, -ny) if wet(x + nx * 9, y + ny * 9) else (nx, ny)
    st = [(x, y, *inland(x, y, ux, uy), ux, uy) for x, y, ux, uy in along(shore, 6.4) if -1150 < y < 900 and -600 < x < 1000]
    for (x, y, nx, ny, *_), (x2, y2, mx, my, *__) in zip(st, st[1:]):
        if math.dist((x, y), (x2, y2)) > 12:
            continue
        q = [(x + nx * 0.5, y + ny * 0.5), (x2 + mx * 0.5, y2 + my * 0.5), (x2 + mx * 46, y2 + my * 46), (x + nx * 46, y + ny * 46)]
        if not any(wet(*p) for p in q):
            flat(b, [q], 0.03, SHORE_SAND)
    for i, (x, y, nx, ny, ux, uy) in enumerate(st):
        private = y < -520 or x > 120
        if not (-1000 < y < 420) or (private and i % 11 >= 9):
            continue
        for row, d in enumerate((14.0, 20.5, 27.0, 33.5, 40.0)):
            px, py = x + nx * d, y + ny * d
            if wet(px, py) or not mp.free(px, py, 2.0) or near_eye(px, py, 75):
                continue
            if private:
                lathe(b, [(2.2, 2.15), (0.06, 2.9)], px, py, n=4, mat=WHITE, smooth=False)
                prism(b, (px, py, 0), (px, py, 2.9), 0.06, None, 4, PALE)
                lounger(b, px + ux * 1.2, py + uy * 1.2, 0.05, math.atan2(ny, nx), WHITE)
            elif rnd.random() < 0.05:
                parasol(b, px, py, 0.05, 1.5, (RED, BLUE, YELLOW, WHITE)[rnd.randrange(4)])
                lounger(b, px + ux * 1.3, py + uy * 1.3, 0.05, math.atan2(ny, nx), WOOD)
            else:
                continue
            n_par += 1
        if rnd.random() < 0.3:
            d = rnd.uniform(3, 30)
            px, py = x + nx * d, y + ny * d
            if not wet(px, py) and not near_eye(px, py, 22):
                pf.stand(px, py, 0.05, rnd.uniform(0, 360))
    foreground(b, mp)
    pf.log("beach: %d parasols" % n_par)


def foreground(b, mp):
    """What stands in front of the beach view: parasols, sunbeds and date palms. Bearings are degrees from north, as seen from the eye."""
    def at(bearing, d):
        a = math.radians(bearing)
        return EYE[0] + d * math.sin(a), EYE[1] + d * math.cos(a)
    coast = [tuple(p) for p in S["shore"]]

    def dry(x, y, m=5.0):
        edge = [a[0] + (c[0] - a[0]) * (y - a[1]) / (c[1] - a[1]) for a, c in zip(coast, coast[1:]) if (a[1] > y) != (c[1] > y) and abs(a[0]) < 700]
        return bool(edge) and x > max(edge) + m and not mp.in_water(x, y)
    for bearing, d, m in ((22, 23, WHITE), (30, 32, BLUE), (24, 45, WHITE), (17, 36, RED), (36, 52, YELLOW), (19, 64, WHITE), (28, 66, WHITE)):
        x, y = at(bearing, d)
        if not dry(x, y):
            continue
        parasol(b, x, y, 0.05, 1.8, m)
        for k in (-1.4, 1.4):
            q = (x + k * math.cos(math.radians(bearing)), y - k * math.sin(math.radians(bearing)))
            lounger(b, q[0], q[1], 0.05, math.radians(90 - bearing + 180), WOOD)
    for bearing, d, h in ((32, 32, 7.5), (37, 46, 9.5), (30, 74, 8.0), (-15, 40, 10.0), (-13, 60, 8.5), (35, 90, 9.0)):
        x, y = at(bearing, d)
        if dry(x, y):
            palm(b, x, y, 0.0, h)
    for bearing, d in ((15, 27), (26, 38), (19, 54), (27, 82)):
        x, y = at(bearing, d)
        if dry(x, y):
            pf.stand(x, y, 0.05, rnd.uniform(0, 360))


def resort(b, mp):
    """The ground between the beach and Jumeirah Road: gardens, palms (the engine's own trees) and pools with parasols round them."""
    shore = [tuple(p) for p in S["shore"]]
    seg = [(a, c) for a, c in zip(shore, shore[1:]) if -1500 < a[1] < 1200 and -800 < a[0] < 1400]

    def sea_d(x, y):
        best = 1e9
        for (ax, ay), (bx, by) in seg:
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1.0)))
            best = min(best, math.hypot(x - ax - dx * t, y - ay - dy * t))
        return best
    pools = [[tuple(q) for q in a["p"]] for a in mp.areas if a["k"] == "pool" and not a["far"]]
    mids = [(sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p), max(math.dist(p[0], q) for q in p)) for p in pools]
    clear = lambda x, y, r: all(math.hypot(x - a, y - c) > s * 0.7 + r for a, c, s in mids)
    tri = lambda x, y: not near_eye(x, y, 110) and not (-40 < x < 40 and -440 < y < -340)
    gardens = []
    for _ in range(9000):
        if len(gardens) >= 420:
            break
        x, y, r = rnd.uniform(-500, 950), rnd.uniform(-1150, 750), rnd.uniform(5.0, 13.0)
        if mp.free(x, y, r + 0.5) and clear(x, y, r + 3) and 55 < sea_d(x, y) < 420 and tri(x, y) and all(math.hypot(x - a, y - c) > r + s for a, c, s in gardens):
            gardens.append((x, y, r))
    g = bmesh.new()
    for k, (x, y, r) in enumerate(gardens):
        flat(g, [[(x + r * math.cos(i / 10 * 6.283) * (1 + 0.25 * math.sin(i * 2.1 + k)), y + r * math.sin(i / 10 * 6.283) * (1 + 0.25 * math.sin(i * 2.1 + k))) for i in range(10)]], 0.07 + 0.00005 * k, 0)
    pf.mesh_obj("grass_gardens", g, [M_[LAWN]])
    trees = []
    for x, y, r in gardens:
        for i in range(5):
            a, d = rnd.uniform(0, 6.283), r * math.sqrt(rnd.random())
            kind = 3 if i < 4 else 1
            trees.append((x + d * math.cos(a), y + d * math.sin(a), 0.0, rnd.uniform(0.75, 1.25), kind, rnd.uniform(0, 6.283)))
    for _ in range(14000):
        if len(trees) >= 4600:
            break
        x, y = rnd.uniform(-550, 1000), rnd.uniform(-1200, 800)
        if mp.free(x, y, 2.0) and clear(x, y, 2) and 50 < sea_d(x, y) < 560 and tri(x, y):
            trees.append((x, y, 0.0, rnd.uniform(0.7, 1.2), 3 if rnd.random() < 0.75 else 1, rnd.uniform(0, 6.283)))
    mp.extra_trees = list(getattr(mp, "extra_trees", None) or []) + trees
    for p, (cx, cy, s) in zip(pools, mids):
        if not (-700 < cx < 1000 and -1150 < cy < 750) or cx < -40:
            continue
        for k, (x, y, ux, uy) in enumerate(along(p, 7.0, True)):
            nx, ny = -uy, ux
            if poly_in(p, x + nx * 2, y + ny * 2):
                nx, ny = -nx, -ny
            px, py = x + nx * 4.0, y + ny * 4.0
            if mp.free(px, py, 1.5):
                parasol(b, px, py, 0.05, 1.7, WHITE if k % 5 else (YELLOW, BLUE)[k % 2])
                lounger(b, px + ux * 1.6, py + uy * 1.6, 0.05, math.atan2(ny, nx), WHITE)
    pf.log("resort: %d gardens, %d trees" % (len(gardens), len(trees)))


def skyline(b):
    """The towers of central Dubai, far off to the north east: Burj Khalifa at its true place and height (25.1972 N, 55.2744 E), and plain
    blocks for the towers near it and along Sheikh Zayed Road (their places and heights are not real ones)."""
    bx, by = 8985.0, 6230.0
    for r, z0, z1 in ((46, 0, 150), (38, 150, 300), (30, 300, 430), (23, 430, 540), (17, 540, 630), (11, 630, 710), (6, 710, 760), (2.5, 760, 828)):
        for i in range(3):
            a = i * 2.094 + z0 * 0.004
            prism(b, (bx + math.cos(a) * r * 0.5, by + math.sin(a) * r * 0.5, z0), (bx + math.cos(a) * r * 0.5, by + math.sin(a) * r * 0.5, z1 - 14 * i), r * 0.7, r * 0.6, 6, 0, False, True)
    r2 = random.Random(5)
    for i in range(130):
        if i < 85:
            t = r2.uniform(0, 1)
            x, y = 6900 + 3200 * t + r2.gauss(0, 140), 5500 + 3100 * t + r2.gauss(0, 140)
        else:
            x, y = bx + r2.gauss(0, 520), by + r2.gauss(0, 420)
        if math.hypot(x - bx, y - by) < 150:
            continue
        w, h = r2.uniform(22, 44), r2.choice((r2.uniform(60, 150), r2.uniform(120, 260), r2.uniform(200, 340)))
        box(b, x - w / 2, y - w / 2, x + w / 2, y + w / 2, 0, h, r2.randrange(2))


def marina(mp):
    """Pontoons in the hotel marina's basin with yachts on both sides (cc_09)."""
    u, v = Vector((0.79, -0.61, 0)), Vector((0.61, 0.79, 0))
    o = Vector((300, 555, 0))
    P = bmesh.new()
    n = 0
    wet = lambda p, r=2.0: all(mp.in_water(p.x + dx, p.y + dy) for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)))
    for off in (28.0, 82.0, 136.0):
        ds = [d for d in range(0, 380, 6) if wet(o + v * off + u * d, 5)]
        for a, c in zip(ds, ds[1:]):
            if c - a == 6:
                p, q = o + v * off + u * a, o + v * off + u * c
                loft(P, [[Vector((*(p - v * 1.5).xy, z)), Vector((*(q - v * 1.5).xy, z)), Vector((*(q + v * 1.5).xy, z)), Vector((*(p + v * 1.5).xy, z))] for z in (-0.2, 0.6)], WOOD)
        for d in ds[::2]:
            for s in (-1, 1):
                if rnd.random() < 0.12:
                    continue
                size = rnd.uniform(10, 21)
                c = o + v * (off + s * (size / 2 + 2.6)) + u * d
                if not (wet(c) and wet(c + v * s * size / 2) and wet(c - v * s * size / 2)):
                    continue
                t = bmesh.new()
                hull(t, size)
                done("yb_%03d" % n, t, M_, -math.degrees(math.atan2(v.y * s, v.x * s)) + 90, (c.x, c.y), 0.1)
                n += 1
    pf.mesh_obj("pn_marina", P, M_)
    pf.log("marina: %d yachts" % n)


def hull(bm, L):
    """A motor yacht in its own axes, bow towards +X, waterline at z = 0."""
    W_ = L * 0.24
    st = [(-0.5, 0.86), (-0.15, 1.0), (0.2, 0.9), (0.4, 0.55), (0.52, 0.03)]
    loft(bm, [[Vector((L * t, -W_ / 2 * k * 0.8, -0.35)), Vector((L * t, W_ / 2 * k * 0.8, -0.35)), Vector((L * t, W_ / 2 * k, L * 0.085)), Vector((L * t, -W_ / 2 * k, L * 0.085))] for t, k in st], WHITE)
    z = L * 0.085
    for a, c, w, h in ((-0.32, 0.18, 0.72, 0.065), (-0.24, 0.05, 0.56, 0.055)):
        loft(bm, [[Vector((L * a, -W_ / 2 * w, z)), Vector((L * c, -W_ / 2 * w * 0.8, z)), Vector((L * c, W_ / 2 * w * 0.8, z)), Vector((L * a, W_ / 2 * w, z))],
              [Vector((L * a, -W_ / 2 * w, z + L * h * 0.55)), Vector((L * (c - 0.03), -W_ / 2 * w * 0.8, z + L * h * 0.55)), Vector((L * (c - 0.03), W_ / 2 * w * 0.8, z + L * h * 0.55)), Vector((L * a, W_ / 2 * w, z + L * h * 0.55))]], DARK)
        loft(bm, [[Vector((L * (a - 0.03), -W_ / 2 * w, zz)), Vector((L * (c - 0.04), -W_ / 2 * w * 0.82, zz)), Vector((L * (c - 0.04), W_ / 2 * w * 0.82, zz)), Vector((L * (a - 0.03), W_ / 2 * w, zz))] for zz in (z + L * h * 0.55, z + L * h)], WHITE)
        z += L * h
    prism(bm, (-L * 0.1, 0, z), (-L * 0.14, 0, z + L * 0.07), 0.16, 0.08, 5, WHITE, cap=True)


def boats(ml):
    # under way: closed courses out on open water, well clear of the island and the shore
    courses = [((-420, 120), 190, 110, 34, 3.2, 0.0), ((-520, -260), 150, 230, 20, 6.5, 300.0), ((-120, 520), 300, 120, 16, 7.5, 900.0),
               ((-300, 260), 120, 80, 12, 4.5, 100.0), ((-120, 1000), 330, 150, 45, 2.5, 500.0), ((-900, 250), 200, 260, 26, 4.0, 40.0)]
    for i, ((cx, cy), rx, ry, size, v, s0) in enumerate(courses):
        path = [(cx + rx * math.cos(2 * math.pi * k / 72), cy + ry * math.sin(2 * math.pi * k / 72), 0.1) for k in range(73)]
        bad = [p for p in path if not ml.in_water(p[0], p[1]) or poly_in([tuple(q) for q in S["island"]], p[0], p[1])]
        if bad:
            pf.log("boat course %d crosses land at %s" % (i, [round(q) for q in bad[0][:2]]))
            continue
        t = bmesh.new()
        hull(t, size)
        o = pf.mesh_obj("yc_%d" % i, t, M_)
        pf.ride(o, path, "loop", speed=v, s0=s0, water=True, bob=(0.06, 3.1, i))
    marina(ml)


M_ = []
EYE = tuple(json.load(open(os.path.join(HERE, "place.json")))["views"]["hero"]["from"])


def build(mp):
    M_.clear()
    M_.extend(mats())
    b = bmesh.new()
    isle, terr = island(b)
    pf.mesh_obj("is_rockbase", b, M_)
    b = bmesh.new()
    pools = terrace(b, terr)
    pf.mesh_obj("is_terrace", b, M_)
    pf.mesh_obj("is_pools", pools, [M_[POOL]])
    b = bmesh.new()
    causeway(b)
    pf.mesh_obj("is_causeway", b, M_)
    b = bmesh.new()
    hotel(b, mp)
    pf.mesh_obj("jb_hotel", b, M_)
    b = bmesh.new()
    wild_wadi(b)
    pf.mesh_obj("ww_park", b, M_)
    b = bmesh.new()
    wind_towers(b, mp)
    pf.mesh_obj("md_towers", b, M_)
    b = bmesh.new()
    beach(b, mp)
    pf.mesh_obj("is_beach", b, M_)
    b = bmesh.new()
    resort(b, mp)
    pf.mesh_obj("rs_pools", b, M_)
    b = bmesh.new()
    skyline(b)
    pf.mesh_obj("bk_skyline", b, [mat("bk_far", (0.30, 0.40, 0.52), 1.0), mat("bk_far_pale", (0.38, 0.47, 0.58), 1.0)])
    boats(mp)
    # people on the island, the terrace and along the water
    ring = max(S["ring_road"], key=len)
    pf.walk([(x, y, Z0 + 0.14) for x, y, *_ in list(along(ring, 12.0))], 30, 2.0)
    pf.walk([(x, y, ZT) for x, y in inset(terr, 7.0) if x < -90], 22, 2.0)
    for x, y in ((-140, 92), (-128, 70), (-105, 118), (-118, 62), (-92, 112), (-150, 78), (-134, 103), (-100, 60)):
        pf.stand(x, y, ZT, rnd.uniform(0, 360))
    shore = [(x, y, 0.05) for x, y, ux, uy in along([tuple(p) for p in S["shore"]], 14.0) if -520 < y < -80 and -300 < x < 200]
    line = []
    for x, y, z in shore:
        for dx, dy in ((9, -4), (13, -6), (6, -3), (18, -8)):
            if not mp.in_water(x + dx, y + dy) and not mp.in_water(x + dx - 5, y + dy + 2) and not near_eye(x + dx, y + dy, 24):
                line.append((x + dx, y + dy, z))
                break
    if len(line) > 3:
        pf.walk([p for p in line if not near_eye(p[0], p[1], 45)], 30, 7.0)
