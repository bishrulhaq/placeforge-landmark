"""County Hall beside the wheel, on its mapped outline (OpenStreetMap), and the Golden Jubilee footbridge masts.
Storey heights, window spacing and roof shape are read off the photos (refs/cc_01, cc_14): estimates."""
import json, math, os, random
import bmesh
from mathutils import Vector as V
from mathutils.geometry import tessellate_polygon
import pf_core as pf
from kit22 import prism, loft, mat

HERE = os.path.dirname(os.path.abspath(__file__))


def _in(poly, x, y):
    c = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a.y > y) != (b.y > y) and x < (b.x - a.x) * (y - a.y) / (b.y - a.y) + a.x:
            c = not c
    return c


def build(mp):
    d = json.load(open(os.path.join(HERE, "map", "osm.json")))
    p = [V((x, y, 0)) for x, y in next(b for b in d["buildings"] if b.get("name") == "County Hall")["p"]]
    q = [p[0]]
    for v in p[1:]:
        if (v - q[-1]).length > 1.6:
            q.append(v)
    p = q
    area = sum(a.x * b.y - b.x * a.y for a, b in zip(p, p[1:] + p[:1]))
    if area < 0:
        p.reverse()
    M = [mat("ch_stone", (0.68, 0.59, 0.43), 0.85, glow=(1.0, 0.68, 0.34), k=0.20),
         mat("ch_stone_d", (0.40, 0.34, 0.24), 0.9, glow=(1.0, 0.68, 0.34), k=0.10),
         mat("ch_roof", (0.125, 0.046, 0.026), 0.75),
         mat("ch_window", (0.045, 0.055, 0.065), 0.2, 0.4),
         mat("ch_window_lit", (0.05, 0.055, 0.06), 0.2, 0.3, glow=(1.0, 0.6, 0.2), k=0.7),
         mat("ch_copper", (0.20, 0.47, 0.35), 0.6),
         mat("ch_white", (0.76, 0.70, 0.56), 0.7)]
    M.append(mat("ch_lead", (0.14, 0.145, 0.15), 0.6, 0.2))
    STONE, DARK, ROOF, WIN, LIT, COPPER, WHITE, LEAD = range(8)
    bm = bmesh.new()
    zg = min(pf.gz(v.x, v.y) for v in p) - 0.5
    EAVE, RIDGE = 24.0, 35.0
    n = len(p)

    def quad(a, b, c, e, m):
        bm.faces.new([bm.verts.new(x) for x in (a, b, c, e)]).material_index = m

    def edge_normal(i):
        t = (p[(i + 1) % n] - p[i]).normalized()
        return V((t.y, -t.x, 0))
    inset = []
    for i in range(n):
        a, b = edge_normal(i - 1), edge_normal(i)
        s = (a + b).normalized()
        inset.append(p[i] - s * min(9.0, 7.0 / max(0.5, s.dot(b))))
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]
        up = lambda v, z: V((v.x, v.y, z))
        quad(up(a, zg), up(b, zg), up(b, EAVE), up(a, EAVE), STONE)
        quad(up(a, EAVE), up(b, EAVE), up(inset[(i + 1) % n], RIDGE), up(inset[i], RIDGE), ROOF)
    holes = courts(p)
    rims = [[V((v.x + dx * 5.0, v.y + dy * 5.0, RIDGE)) for v, (dx, dy) in zip(h, ((-1, -1), (1, -1), (1, 1), (-1, 1)))] for h in holes]
    flat = [V((v.x, v.y, RIDGE)) for v in inset]
    loops = [flat] + [r[::-1] for r in rims]
    verts = [v for lp in loops for v in lp]
    for tri in tessellate_polygon(loops):
        f = [bm.verts.new(verts[i]) for i in tri]
        if (f[1].co - f[0].co).cross(f[2].co - f[0].co).z < 0:
            f.reverse()
        bm.faces.new(f).material_index = LEAD
    for h, r in zip(holes, rims):                                       # the inner courtyards: roof slope, walls, windows, paving
        for i in range(4):
            j = (i + 1) % 4
            a0, a1 = V((h[i].x, h[i].y, EAVE)), V((h[j].x, h[j].y, EAVE))
            quad(a0, r[i], r[j], a1, ROOF)
            quad(V((a0.x, a0.y, zg)), a0, a1, V((a1.x, a1.y, zg)), STONE)
            t = (h[j] - h[i]).normalized()
            inw = V((-t.y, t.x, 0))                                     # into the court (the hole runs anticlockwise)
            for k in range(int((h[j] - h[i]).length // 4.2)):
                c = h[i] + t * (2.6 + 4.2 * k) + inw * 0.08
                for z0 in (6.2, 10.7, 14.8, 19.2):
                    w0, w1 = c - t * 0.75, c + t * 0.75
                    quad(V((w0.x, w0.y, z0)), V((w1.x, w1.y, z0)), V((w1.x, w1.y, z0 + 2.6)), V((w0.x, w0.y, z0 + 2.6)),
                         LIT if (k * 5 + int(z0)) % 13 < 2 else WIN)
        quad(*[V((v.x, v.y, zg + 0.8)) for v in h], DARK)
    rnd = random.Random(5)                                              # a few roof lanterns and stacks (estimated)
    for h in holes:
        for c, dx, dy in ((h[0], -1, -1), (h[2], 1, 1)):
            x, y = c.x + dx * 6.5, c.y + dy * 6.5
            loft(bm, [[V((x - .8, y - 2, z)), V((x + .8, y - 2, z)), V((x + .8, y + 2, z)), V((x - .8, y + 2, z))] for z in (RIDGE - .1, RIDGE + 3.2)], STONE)

    def block(c, t, nv, w, d0, d1, z0, z1, m):
        a, b = c - t * (w / 2), c + t * (w / 2)
        loft(bm, [[V((v.x, v.y, z)) for v in (a + nv * d0, b + nv * d0, b + nv * d1, a + nv * d1)] for z in (z0, z1)], m)
    # the outer walls, walked by length so that short mapped edges get bays too
    run, k = 0.0, 0
    nxt = 1.8
    chim = 0.0
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]
        L = (b - a).length
        t, nv = (b - a).normalized(), edge_normal(i)
        for z, dd, h, m in ((zg, 0.5, 5.3 - zg, DARK), (9.4, 0.45, 0.5, STONE), (19.6, 0.7, 0.8, STONE), (EAVE - .3, 0.9, 0.7, STONE)):
            block((a + b) / 2, t, nv, L, 0.0, dd, z, z + h, m)
        river = (a.x + b.x) / 2 < 26                                    # the front on the Thames
        crescent = river and -172 < (a.y + b.y) / 2 < -112
        while nxt < run + L:
            c = a + t * (nxt - run)
            k += 1
            for z0, z1, w in ((1.2, 3.8, 1.5), (6.2, 8.6, 1.4), (10.7, 13.6, 1.4), (14.8, 17.6, 1.4), (21.0, 23.0, 1.2)):
                lit = LIT if (k * 7 + int(z0) * 3) % 11 < 3 else WIN
                off = 0.55 if z0 < 5 else 0.0
                block(c, t, nv, w + .45, off, off + .1, z0 - .25, z1 + .25, WHITE)
                block(c, t, nv, w, off + .1, off + .16, z0, z1, lit)
                block(c, t, nv, .09, off + .16, off + .2, z0, z1, WHITE)
            if crescent:                                                # the colonnade of the curved centre
                col = c + t * 1.8 + nv * 2.4
                block(c + t * 1.8, t, nv, 3.9, 0.02, 0.06, 9.9, 19.4, DARK)          # the shade behind the columns
                prism(bm, (col.x, col.y, 9.9), (col.x, col.y, 19.4), 0.80, 0.66, n=10, mat=WHITE)
                block(c + t * 1.8, t, nv, 1.9, 1.4, 3.4, 9.0, 9.9, STONE)
                block(c + t * 1.8, t, nv, 3.9, 0.0, 3.5, 19.4, 20.9, WHITE)          # the entablature over them
                block(c + t * 1.8, t, nv, 0.35, 3.0, 3.3, 20.9, 22.0, WHITE)         # balustrade
                block(c + t * 1.8, t, nv, 3.9, 2.95, 3.35, 22.0, 22.25, WHITE)
            elif river:
                block(c + t * 1.8, t, nv, .55, 0.0, .35, 9.9, 19.6, STONE)
            if k % 2 == 0:                                              # the small upper dormers
                base = c - nv * 5.0
                block(base, t, nv, 1.1, -0.6, 0.6, 30.0, 31.6, COPPER)
                block(base, t, nv, 0.6, 0.6, 0.66, 30.2, 31.3, WIN)
            if k % 2:                                                   # dormers with green copper caps
                base = c - nv * 2.0
                block(base, t, nv, 1.9, -0.8, 1.0, 26.0, 28.4, WHITE)
                block(base, t, nv, 1.3, 1.0, 1.08, 26.4, 28.0, WIN)
                block(base, t, nv, 2.3, -1.2, 1.25, 28.4, 28.9, COPPER)
            nxt += 3.6
        run += L
        if run - chim > 34.0:                                           # tall stone chimneys on the ridge
            chim = run
            c = a - nv * 5.0
            block(c, t, nv, 3.4, -1.0, 1.0, 29.0, 43.0, STONE)
            block(c, t, nv, 4.0, -1.3, 1.3, 43.0, 43.7, STONE)
    # the pavilions that close the curved centre, each with an arched window and its own hipped roof
    for y in (-108.0, -177.0):
        x = river_x(p, y)
        t, nv, c = V((0, -1, 0)), V((-1, 0, 0)), V((x, y, 0))
        block(c, t, nv, 12.0, -6.0, 2.6, zg, EAVE + 1.5, STONE)
        block(c, t, nv, 13.0, -6.5, 3.1, EAVE + 1.5, EAVE + 2.4, WHITE)
        for z0, z1 in ((1.4, 4.0), (6.4, 8.8), (10.9, 17.6)):
            for e in (-3.2, 0.0, 3.2):
                block(c + t * e, t, nv, 1.5, 2.6, 2.68, z0, z1, WIN)
        for e in (-4.9, -1.6, 1.6, 4.9):
            prism(bm, (x - 3.2, y + e, 10.0), (x - 3.2, y + e, 19.4), 0.5, 0.42, n=8, mat=WHITE)
        for k in range(9):                                              # the arch
            a0, a1 = math.pi * k / 9, math.pi * (k + 1) / 9
            prism(bm, (x - 2.75, y + 3.6 * math.cos(a0), 19.8 + 3.4 * math.sin(a0)), (x - 2.75, y + 3.6 * math.cos(a1), 19.8 + 3.4 * math.sin(a1)), 0.35, n=4, mat=WHITE)
        loft(bm, [[V((x - 2.6, y - 6, EAVE + 2.4)), V((x + 6.5, y - 6, EAVE + 2.4)), V((x + 6.5, y + 6, EAVE + 2.4)), V((x - 2.6, y + 6, EAVE + 2.4))],
                  [V((x + 1.4, y - 1, RIDGE + 2)), V((x + 2.4, y - 1, RIDGE + 2)), V((x + 2.4, y + 1, RIDGE + 2)), V((x + 1.4, y + 1, RIDGE + 2))]], ROOF)
    lantern(bm, river_x(p, -142.0) + 9.0, -142.0, RIDGE, COPPER, DARK, WHITE)
    pf.mesh_obj("county_hall", bm, M)
    towers(mp, d)
    masts(mp)


def river_x(p, y):
    """The river front's x at y: the westmost crossing of the mapped outline."""
    return min(a.x + (b.x - a.x) * (y - a.y) / (b.y - a.y) for a, b in zip(p, p[1:] + p[:1]) if (a.y > y) != (b.y > y))


def courts(p):
    """The inner courtyards, placed by eye from the photos taken from the wheel (refs/cc_21): four-cornered holes in the
    roof, anticlockwise from the south-west corner, each kept 18 m or more inside the mapped outline."""
    def east(y):
        return max(a.x + (b.x - a.x) * (y - a.y) / (b.y - a.y) for a, b in zip(p, p[1:] + p[:1]) if (a.y > y) != (b.y > y))
    out = []
    for y0, y1, fa, fb in ((-243, -216, 0, 1), (-200, -171, 0, 1), (-155, -118, 0, 1), (-96, -56, 0, 0.44), (-96, -56, 0.56, 1)):
        ys = (y0, (y0 + y1) / 2, y1)
        x0 = max(river_x(p, y) for y in ys) + (25.0 if y0 == -155 else 20.0)
        x1 = min(east(y) for y in ys) - 20.0
        if x1 - x0 < 12:
            continue
        a, b = x0 + (x1 - x0) * fa, x0 + (x1 - x0) * fb
        out.append([V((a, y0, 0)), V((b, y0, 0)), V((b, y1, 0)), V((a, y1, 0))])
    return out


def lantern(bm, x, y, z, copper, dark, white):
    """The green copper lantern tower on the ridge behind the curved centre; 58 m to the foot of the cross (photos: estimate)."""
    def box(w, z0, z1, m, w1=None):
        w1 = w if w1 is None else w1
        loft(bm, [[V((x - s / 2, y - s / 2, h)), V((x + s / 2, y - s / 2, h)), V((x + s / 2, y + s / 2, h)), V((x - s / 2, y + s / 2, h))]
                  for s, h in ((w, z0), (w1, z1))], m)
    box(9.5, z - 4, z + 7.5, copper, 8.6)
    box(10.4, z + 7.5, z + 8.6, copper)
    for w, z0, z1 in ((7.2, z + 8.6, z + 16.5), (4.4, z + 17.6, z + 21.5)):       # two open stages: corner piers and dark openings
        box(w - 1.6, z0, z1, dark)
        for sx in (-1, 0, 1):
            for sy in (-1, 0, 1):
                if sx or sy:
                    r = w / 2 - 0.45
                    prism(bm, (x + sx * r, y + sy * r, z0), (x + sx * r, y + sy * r, z1), 0.55 if sx and sy else 0.28, n=6, mat=copper)
        box(w + 1.0, z1, z1 + 1.1, copper)
        for sx in (-1, 1):
            for sy in (-1, 1):
                prism(bm, (x + sx * w / 2, y + sy * w / 2, z1 + 1.1), (x + sx * w / 2, y + sy * w / 2, z1 + 2.8), 0.3, 0.05, n=6, mat=copper)
    box(3.8, z + 22.6, z + 24.2, copper, 2.6)
    box(2.6, z + 24.2, z + 25.4, copper, 0.5)
    prism(bm, (x, y, z + 25.4), (x, y, z + 28.6), 0.16, n=5, mat=white)
    prism(bm, (x, y - 0.9, z + 27.6), (x, y + 0.9, z + 27.6), 0.14, n=5, mat=white)


TOWERS = (  # mapped name, height m, bay m, floor m, window share of the bay, wall, setbacks (share of height, metres inwards)
    ("Shell Centre", 107.0, 2.7, 3.6, 0.36, "pale", ((0.86, 2.6), (0.94, 3.0))),
    ("Two Southbank Place", 75.0, 4.2, 3.8, 0.68, "bronze", ((0.9, 3.0),)),
    ("One Casson Square", 105.0, 3.4, 3.4, 0.62, "grey", ((0.93, 2.0),)),
    ("Thirty Casson Square", 105.0, 3.4, 3.4, 0.62, "pale", ((0.93, 2.0),)),
    ("Four Casson Square", 105.0, 3.4, 3.4, 0.70, "grey", ((0.93, 2.0),)),
    ("SEVEN", 50.0, 4.0, 3.4, 0.6, "grey", ()),
)


def towers(mp, d):
    """The Shell Centre tower (pale stone, narrow upright windows, stepped top) and the newer blocks beside it, on their
    mapped outlines and heights. Window sizes, colours and setbacks are read off the photos: estimates."""
    M = [mat("tw_pale", (0.66, 0.61, 0.49), 0.8, glow=(1.0, 0.7, 0.4), k=0.06),
         mat("tw_grey", (0.46, 0.45, 0.41), 0.7),
         mat("tw_bronze", (0.24, 0.19, 0.12), 0.5, 0.3),
         mat("tw_glass", (0.055, 0.075, 0.09), 0.15, 0.5),
         mat("tw_lit", (0.07, 0.07, 0.065), 0.2, 0.3, glow=(1.0, 0.72, 0.36), k=0.8),
         mat("tw_roof", (0.18, 0.18, 0.18), 0.8)]
    GLASS, LIT, ROOF = 3, 4, 5
    rnd = random.Random(11)
    bm = bmesh.new()
    for name, top, bay, floor, share, wall, steps in TOWERS:
        b = next((b for b in d["buildings"] if b.get("name") == name), None)
        if b is None:
            continue
        p = [V((x, y, 0)) for x, y in b["p"]]
        if len(p) > 2 and (p[0] - p[-1]).length < 0.1:
            p.pop()
        if sum(a.x * b.y - b.x * a.y for a, b in zip(p, p[1:] + p[:1])) < 0:
            p.reverse()
        W_ = ("pale", "grey", "bronze").index(wall)
        cx, cy = sum(v.x for v in p) / len(p), sum(v.y for v in p) / len(p)
        z = min(pf.gz(v.x, v.y) for v in p) - 0.5
        bands, z0, inset = [], z, 0.0
        for f, back in steps:
            bands.append((z0, top * f, inset))
            z0, inset = top * f, inset + back
        bands.append((z0, top, inset))
        for z0, z1, inset in bands:
            q = [v + (V((cx, cy, 0)) - v).normalized() * inset * 1.35 for v in p]
            for a, c in zip(q, q[1:] + q[:1]):
                L = (c - a).length
                if L < 0.3:
                    continue
                t = (c - a) / L
                nv = V((t.y, -t.x, 0))
                def quad(u0, u1, h0, h1, out, m):
                    v0, v1 = a + t * u0 + nv * out, a + t * u1 + nv * out
                    bm.faces.new([bm.verts.new((v.x, v.y, h)) for v, h in ((v0, h0), (v1, h0), (v1, h1), (v0, h1))]).material_index = m
                quad(0, L, z0, z1, 0.0, W_)
                n = int(L / bay)
                if n:
                    step = L / n
                    h0 = z0 + 1.0
                    while h0 + floor - 1.0 < z1 - 0.8:
                        for k in range(n):
                            u = step * (k + 0.5)
                            quad(u - step * share / 2, u + step * share / 2, h0, h0 + floor - 0.9, 0.12, LIT if rnd.random() < 0.16 else GLASS)
                        h0 += floor
                    for k in range(n + 1):                              # upright stone ribs between the windows
                        u = min(L - 0.25, max(0.25, step * k))
                        quad(u - 0.22, u + 0.22, z0, z1, 0.35, W_)
                quad(-0.3, L + 0.3, z1 - 0.9, z1 + 0.4, 0.5, W_)
            flat = [V((v.x, v.y, z1)) for v in q]
            for tri in tessellate_polygon([flat]):
                f = [bm.verts.new(flat[i]) for i in tri]
                if (f[1].co - f[0].co).cross(f[2].co - f[0].co).z < 0:
                    f.reverse()
                bm.faces.new(f).material_index = ROOF
    pf.mesh_obj("south_bank_towers", bm, M)


def masts(mp):
    """The white leaning masts and stay cables of the two Golden Jubilee footbridges (positions along the mapped decks)."""
    m = [mat("gj_white", (0.80, 0.81, 0.83), 0.45, 0.2, glow=(0.8, 0.85, 1.0), k=0.35)]
    pf.viewer_wire(m[0], 0.06)
    bm = bmesh.new()
    for a, b, side in (((101.0, 269.0), (-161.0, 399.0), 1), ((79.0, 225.0), (-210.0, 368.0), -1)):
        a, b = V((*a, 0)), V((*b, 0))
        t = (b - a).normalized()
        nv = V((-t.y, t.x, 0)) * (1 if V((-t.y, t.x, 0)).y * side > 0 else -1)
        L = (b - a).length
        for i in range(1, 6):
            c = a + t * (L * i / 6)
            if not mp.in_water(c.x, c.y):
                continue
            z = pf.gz(c.x, c.y, "z")
            foot = V((c.x + nv.x * 3, c.y + nv.y * 3, z - 1))
            head = foot + nv * 7 + V((0, 0, 31))
            prism(bm, foot, head, 0.55, 0.22, n=8, mat=0)
            for s in (-22, -15, -8, 8, 15, 22):
                d = c + t * s
                prism(bm, head, (d.x + nv.x * 2, d.y + nv.y * 2, z + 9.5), 0.06, n=3, mat=0)
    pf.mesh_obj("jubilee_masts", bm, m)
    stone = [mat("wb_stone", (0.50, 0.47, 0.40), 0.85)]
    bm = bmesh.new()
    a, b = V((283.0, 396.0, 0)), V((76.0, 764.0, 0))                    # the piers under Waterloo Bridge (spacing by eye)
    t = (b - a).normalized()
    nv = V((-t.y, t.x, 0))
    for i in range(1, 5):
        c = a.lerp(b, i / 5)
        if mp.in_water(c.x, c.y):
            z = pf.gz(c.x, c.y, "z")
            loft(bm, [[V(((c + t * e * 3 + nv * f * 11).x, (c + t * e * 3 + nv * f * 11).y, h)) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                      for h in (z - 1.0, 2.9)], 0)
    pf.mesh_obj("waterloo_piers", bm, stone)
