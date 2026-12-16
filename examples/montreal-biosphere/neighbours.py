"""Pont Jacques-Cartier (1930), on the mapped centre line. Published: main span 334 m between piers 23 and 26's neighbours,
anchor arms 128 m, suspended span 115 m, clearance 49.4 m over the river, deck 23.1 m wide, 104 m overall, four finials of
4.6 m (Structurae, CSCE, montrealroads.com, Archiseek). The truss outline between those figures and the approach pier
spacing are read from general knowledge of the bridge, not measured."""
import bmesh, json, math, os
import pf_core as pf
from mathutils import Vector

KEEP_OUT = []
PROF = [(0, 6), (250, 11), (790, 38), (1085, 42), (1380, 40), (1900, 33), (2360, 30), (2836, 2)]
W, MID, HALF, ANCH = 23.1, 1085.0, 167.0, 128.0
RIVER = -8.4


def build(mp):
    L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "map", "jc_bridge.json")))
    acc = [0.0]
    for a, b in zip(L, L[1:]):
        acc.append(acc[-1] + math.dist(a, b))

    def at(s):
        s = max(0.0, min(acc[-1] - 1e-3, s))
        i = next(i for i in range(len(L) - 1) if acc[i + 1] >= s)
        d = (Vector(L[i + 1]) - Vector(L[i])).normalized()
        q = Vector(L[i]) + d * (s - acc[i])
        return q, Vector((-d.y, d.x))

    def deck(s):
        for (a, za), (b, zb) in zip(PROF, PROF[1:]):
            if s <= b:
                return za + (zb - za) * (s - a) / (b - a)
        return PROF[-1][1]

    green = pf.simple_mat("jc_steel", (0.155, 0.235, 0.205), 0.55, 0.3)
    stone = pf.simple_mat("jc_pier", (0.40, 0.38, 0.34), 0.85)
    asphalt = pf.simple_mat("jc_asphalt", (0.075, 0.077, 0.08), 0.85)
    conc = pf.simple_mat("jc_deck", (0.42, 0.42, 0.40), 0.8)
    line = pf.simple_mat("jc_line", (0.75, 0.75, 0.70), 0.7)
    lamp = pf.simple_mat("jc_lamp", (0.8, 0.75, 0.6), 0.5)
    pf.add_emission(lamp, (1.0, 0.82, 0.55), 6.0 if pf.tod() == "night" else 0.0)
    pf.viewer_emission(lamp, (1.0, 0.82, 0.55), 3.0)
    bm = bmesh.new()
    G, S, A, C, LN, LP = range(6)

    def p3(s, off, z):
        q, n = at(s)
        return (q.x + n.x * off, q.y + n.y * off, z)

    # the deck as one strip: a slab with kerbs, asphalt and dashes
    step, n = 12.0, int(acc[-1] // 12.0)
    ss = [i * acc[-1] / n for i in range(n + 1)]
    def strip(o0, o1, up0, up1, mat):
        for a, b in zip(ss, ss[1:]):
            c = [p3(a, o0, deck(a) + up0), p3(a, o1, deck(a) + up0), p3(b, o1, deck(b) + up0), p3(b, o0, deck(b) + up0)]
            d = [(x, y, z + up1 - up0) for x, y, z in c]
            v = [bm.verts.new(q) for q in c + d]
            for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6)):
                bm.faces.new([v[k] for k in f]).material_index = mat
    strip(-W / 2, W / 2, -0.9, 0.0, C)
    strip(-9.2, 9.2, -0.1, 0.12, A)
    for o in (-W / 2 + 0.15, -9.6, 9.6, W / 2 - 0.15):
        strip(o - 0.12, o + 0.12, -0.2, 1.1, C if abs(o) < 10 else G)
    for s in range(20, int(acc[-1]) - 20, 12):
        for o in (-5.4, -1.8, 1.8, 5.4):
            pf.beam(bm, p3(s, o, deck(s) + 0.14), p3(s + 4, o, deck(s + 4) + 0.14), 0.18, 0.06, mat=LN)
    for s in range(30, int(acc[-1]) - 20, 36):
        for o in (-W / 2 + 0.3, W / 2 - 0.3):
            z = deck(s)
            pf.beam(bm, p3(s, o, z), p3(s, o, z + 9.0), 0.22, mat=G)
            pf.beam(bm, p3(s, o, z + 8.9), p3(s, o * 0.86, z + 8.9), 0.16, mat=G)
            pf.cube(bm, p3(s, o * 0.88, z + 8.82), (1.0, 1.0, 0.25), mat=LP)

    def truss(s0, s1, panels, top, bot, w, k=1.0):
        """Two side planes with verticals and diagonals, cross-braced top and bottom."""
        xs = [s0 + (s1 - s0) * i / panels for i in range(panels + 1)]
        for o in (-w, w):
            for i, (a, b) in enumerate(zip(xs, xs[1:])):
                pf.beam(bm, p3(a, o, top(a)), p3(b, o, top(b)), 0.95 * k, mat=G)
                pf.beam(bm, p3(a, o, bot(a)), p3(b, o, bot(b)), 0.95 * k, mat=G)
                u, v = (top, bot) if i % 2 else (bot, top)
                pf.beam(bm, p3(a, o, u(a)), p3(b, o, v(b)), 0.6 * k, mat=G)
            for a in xs:
                pf.beam(bm, p3(a, o, bot(a)), p3(a, o, top(a)), 0.55 * k, mat=G)
        for i, a in enumerate(xs):
            for f in (top, bot):
                pf.beam(bm, p3(a, -w, f(a)), p3(a, w, f(a)), 0.5 * k, mat=G)
                if i < panels:
                    pf.beam(bm, p3(a, -w, f(a)), p3(xs[i + 1], w, f(xs[i + 1])), 0.35 * k, mat=G)

    # the cantilever: peaks over the two main piers, a level suspended span between, anchor arms down to the approaches
    def bump(s):
        d = abs(s - MID)
        if d <= 57.7:
            return 0.0
        x = (d - 57.7) / (HALF - 57.7) if d <= HALF else 1 - (d - HALF) / ANCH
        return max(0.0, x) ** 1.35
    tops = lambda s: deck(s) + 15.0 + 33.5 * bump(s)
    bots = lambda s: deck(s) - 2.2 - 13.0 * bump(s)
    truss(MID - HALF - ANCH, MID + HALF + ANCH, 46, tops, bots, W / 2 + 0.9, 1.15)
    for s in (MID - HALF, MID + HALF):
        for o in (-W / 2 - 0.9, W / 2 + 0.9):
            z = tops(s)
            b = p3(s, o, z)
            for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                pf.beam(bm, (b[0] + dx, b[1] + dy, z - 0.3), (b[0], b[1], z + 4.6), 0.28, mat=G)
    # approaches: deck trusses on tall piers
    def pier(s, wide, long, zt):
        q, nn = at(s)
        zb = min(pf.gz(q.x, q.y, "z"), RIVER + 0 if mp.in_water(q.x, q.y) else 1e9) - 3.0
        if zt - zb < 4.0:
            return
        a = math.atan2(nn.y, nn.x)
        bb = []
        for z, k in ((zb, 1.12), (zt, 1.0)):
            bb.append([bm.verts.new((q.x + (u * math.cos(a) - v * math.sin(a)) * k, q.y + (u * math.sin(a) + v * math.cos(a)) * k, z))
                       for u, v in ((-wide, -long), (wide, -long), (wide, long), (-wide, long))])
        for i in range(4):
            bm.faces.new((bb[0][i], bb[0][(i + 1) % 4], bb[1][(i + 1) % 4], bb[1][i])).material_index = S
        bm.faces.new(bb[1]).material_index = S
    for s in (MID - HALF, MID + HALF):
        pier(s, 15.5, 4.2, bots(s) - 0.4)
    ends = [MID - HALF - ANCH, MID + HALF + ANCH]
    runs = [(ends[0], 130.0, -1), (ends[1], acc[-1] - 130.0, 1)]
    for s0, s1, d in runs:
        k = max(1, round(abs(s1 - s0) / 74.0))
        st = [s0 + (s1 - s0) * i / k for i in range(k + 1)]
        for a, b in zip(st, st[1:]):
            g = min(deck(a), deck(b))
            q = at((a + b) / 2)[0]
            dep = max(1.8, min(8.5, (g - pf.gz(q.x, q.y, "z")) * 0.3))
            truss(a, b, 6, lambda s: deck(s) - 1.2, lambda s, dep=dep: deck(s) - 1.2 - dep, W / 2 - 3.0, 0.8)
            pier(a, 10.5, 2.4, deck(a) - 1.3 - dep * 0.98)
        pier(st[-1], 10.5, 2.4, deck(st[-1]) - 1.5)
    pf.mesh_obj("jc_bridge", bm, [green, stone, asphalt, conc, line, lamp])
    return {}
