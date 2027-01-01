"""Marina Bay Sands, Singapore. Three hotel towers of 193 m under a 340 m SkyPark at about 200 m. Tower corners and the SkyPark outline are
OpenStreetMap footprints; the splayed legs, the hull and the lotus-shaped museum are read off refs/cc_01, cc_02, cc_09, cc_11."""
import bmesh, json, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

H = 207.0
KEEP_OUT = [(33, 95, 40), (0, 0, 42), (-57, -100, 48), (-165, 294, 34)]
PARK = [(31.4, 143.6), (35.3, 158.8), (38.3, 164.8), (42.4, 169.7), (45.6, 171.8), (48.5, 172.2), (51.5, 171.4), (55.0, 168.8), (57.5, 165.1), (59.2, 159.7), (60.4, 151.0), (62.0, 138.7),
        (59.0, 117.8), (55.3, 94.6), (49.6, 73.1), (43.0, 50.2), (33.4, 22.1), (19.4, -9.5), (4.1, -40.8), (-17.8, -76.4), (-32.8, -101.2), (-67.7, -145.0), (-82.5, -140.6), (-91.8, -132.3),
        (-97.5, -121.0), (-81.3, -100.8), (-57.7, -68.0), (-41.1, -42.5), (-22.6, -8.2), (-8.6, 22.7), (-1.7, 39.8), (5.1, 58.0), (16.2, 93.1), (23.9, 121.9)]
#  tower: west edge (south end, north end), east edge (south end, north end) on the ground, and where the SkyPark's middle runs over each end
TOWERS = [(((8, 77), (21, 121)), ((38, 68), (53, 121)), ((28.0, 73.0), (41.5, 120.0))),
          (((-37, -18), (-11, 37)), ((9, -39), (35, 16)), ((-10.5, -26.0), (14.5, 29.5))),
          (((-96, -112), (-62, -64)), ((-53, -141), (-19, -94)), ((-70.0, -122.0), (-37.5, -78.0)))]
GLASS, EAST, EDGE, HULL, DECK, TREE, POOL, WHITE, WIN = range(9)


def tower(bm, west, east, mid):
    n = 24
    for side, foot, sg in ((GLASS, west, -1), (EAST, east, 1)):
        rings = []
        for i in range(n + 1):
            t = i / n
            z = 194.0 * t - (0.6 if i == 0 else 0)
            row = []
            for e in (0, 1):
                m = V((*mid[e], 0))
                f = V((*foot[e], 0))
                u = (V((*east[e], 0)) - V((*west[e], 0))).normalized()
                full = (f - m).dot(u)
                k = (1 - min(1.0, t * 1.12)) ** 1.9
                out = sg * 11.2 + (full - sg * 11.2) * k           # the legs curve in and meet about two thirds up
                inn = out - sg * 11.0
                along = (f - m) - u * full
                row.append((m + along * k + u * out, m + along * k + u * inn))
            a, b = row
            q = [a[0], b[0], b[1], a[1]]
            rings.append([V((p.x, p.y, z)) for p in (q if sg > 0 else q[::-1])])
        R = [[bm.verts.new(p) for p in r] for r in rings]
        order = range(4)
        for A, B in zip(R, R[1:]):
            for j in order:
                k2 = (j + 1) % 4
                f = bm.faces.new((A[j], A[k2], B[k2], B[j]))
                p, q = A[j].co, A[k2].co
                end = (p - q).length < 14                          # the short ends are white blades
                f.material_index = EDGE if end else side
        bm.faces.new(R[-1]).material_index = EDGE
        for r0, r1 in zip(rings, rings[1:]):                       # a white frame along the outer corners
            for j in range(4):
                pf.beam(bm, r0[j], r1[j], 0.9, mat=EDGE)


def ellipsoid(bm, x, y, a, b, h, bear, mat_g, mat_r):
    c, s = math.cos(math.radians(-bear)), math.sin(math.radians(-bear))
    pt = lambda u, v: V((x + (a * math.cos(u) * math.cos(v)) * c - (b * math.sin(u) * math.cos(v)) * s, y + (a * math.cos(u) * math.cos(v)) * s + (b * math.sin(u) * math.cos(v)) * c, h * math.sin(v)))
    n, k = 40, 10
    R = [[bm.verts.new(pt(2 * math.pi * i / n, math.pi / 2 * j / k * 0.998)) for i in range(n)] for j in range(k + 1)]
    for A, B in zip(R, R[1:]):
        for i in range(n):
            f = bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
            f.material_index, f.smooth = mat_g, True
    for i in range(0, n, 2):
        P = [pt(2 * math.pi * i / n, math.pi / 2 * j / k) * 1.0 for j in range(k + 1)]
        for p, q in zip(P, P[1:]):
            pf.beam(bm, p, q, 0.9, mat=mat_r)


def build(mp):
    g = mat("mb_glass", (0.040, 0.095, 0.105), 0.08, 0.45, (1.0, 0.80, 0.52), 0.5)
    pf.viewer_facade(g, floor=3.5, panel=3.0, sill=0.14, fin=0.05, spandrel=(0.13, 0.21, 0.21), fin_color=(0.22, 0.30, 0.30), vary=0.75, lit=0.17, lit_color=(1.0, 0.78, 0.48), glow=0.02)
    e = mat("mb_east", (0.10, 0.15, 0.14), 0.3, 0.1, (1.0, 0.80, 0.52), 0.5)
    pf.viewer_facade(e, floor=3.5, panel=4.0, sill=0.34, fin=0.08, spandrel=(0.30, 0.42, 0.24), fin_color=(0.66, 0.66, 0.62), vary=0.2, lit=0.17, lit_color=(1.0, 0.78, 0.48), glow=0.02)
    M = [g, e, mat("mb_edge", (0.60, 0.565, 0.50), 0.5, 0.0, (0.80, 0.90, 1.0), 0.13), mat("mb_hull", (0.40, 0.385, 0.36), 0.4, 0.3, (0.72, 0.86, 1.0), 0.38), mat("mb_deck", (0.55, 0.46, 0.34), 0.8, 0.0, (1.0, 0.8, 0.5), 0.20),
         mat("mb_tree", (0.10, 0.26, 0.06), 0.9), mat("mb_bluepool", (0.05, 0.36, 0.52), 0.1, 0.0, (0.2, 0.7, 1.0), 0.8), mat("mb_white", (0.82, 0.78, 0.71), 0.5, 0.0, (0.95, 0.75, 1.0), 0.14), mat("mb_win", (0.05, 0.08, 0.10), 0.15, 0.3, (1.0, 0.8, 0.5), 1.0)]
    b = bmesh.new()
    for t in TOWERS:
        tower(b, *t)
    # the SkyPark: a hull that swells up from its keel
    cl = []
    N = len(PARK)
    mid = [V(((PARK[i][0] + PARK[-1 - i][0]) / 2, (PARK[i][1] + PARK[-1 - i][1]) / 2, 0)) for i in range(N)]
    west = lambda p: min((V((*q, 0)) for q in PARK), key=lambda q: 0)
    # centre line from the two long sides
    A = [(-82.5, -140.6), (-57.0, -101.0), (-37.0, -72.0), (-13.0, -34.0), (5.4, 0.0), (20.6, 36.0), (32.7, 72.0), (39.6, 100.0), (43.0, 128.0), (46.5, 155.0), (48.5, 172.2)]
    def near(p):
        best = None
        for a, c in zip(A, A[1:]):
            a, c = V(a), V(c)
            t = max(0, min(1, (p - a).dot(c - a) / (c - a).length_squared))
            q = a + (c - a) * t
            if best is None or (p - q).length < (p - best).length:
                best = q
        return best
    rings = []
    for z, k in ((191.6, 0.42), (193.2, 0.70), (195.6, 0.91), (198.4, 1.0), (200.6, 1.015), (201.6, 1.0)):
        r = []
        for x, y in PARK:
            p = V((x, y)); c = near(p)
            q = c + (p - c) * k
            r.append(V((q.x, q.y, z)))
        rings.append(r[::-1])                                      # counter-clockwise from above
    if pf.signed_area([(p.x, p.y) for p in rings[0]]) < 0:
        rings = [r[::-1] for r in rings]
    loft(b, rings, HULL, smooth=True, cap=False)
    deck = [(near(V(p)) + (V(p) - near(V(p))) * 0.96) for p in PARK]
    pf.fill(b, [(p.x, p.y) for p in deck], 200.5, mat=DECK)
    # pool along the bay side, gardens, the lift houses, the round observation deck
    def side(t, off):
        L = [0.0]
        for a, c in zip(A, A[1:]):
            L.append(L[-1] + (V(c) - V(a)).length)
        d = t * L[-1]
        for i, (a, c) in enumerate(zip(A, A[1:])):
            if d <= L[i + 1] + 1e-6:
                a, c = V(a), V(c)
                u = (c - a).normalized()
                q = a + u * (d - L[i])
                return V((q.x - u.y * off, q.y + u.x * off, 0)), u
    P0 = [side(0.17 + 0.44 * i / 14, 15.6)[0] for i in range(15)]
    P1 = [side(0.17 + 0.44 * i / 14, 8.6)[0] for i in range(15)]
    for i in range(14):
        q = [P1[i], P1[i + 1], P0[i + 1], P0[i]]
        pf.extrude(b, [(p.x, p.y) for p in q], 200.45, 201.2, mat=DECK)        # the pool stands on the deck
        q = [V((p.x, p.y, 201.3)) for p in q]
        f = b.faces.new([b.verts.new(p) for p in q])
        f.material_index = POOL
        if f.calc_center_median() and (q[1] - q[0]).cross(q[2] - q[0]).z < 0:
            f.normal_flip()
    import random
    rnd = random.Random(7)
    for i in range(150):
        t, o = rnd.uniform(0.05, 0.80), rnd.uniform(-14, 6.5)
        p, u = side(t, o)
        r = rnd.uniform(1.3, 2.5)
        s = bmesh.ops.create_icosphere(b, subdivisions=1, radius=r)
        for v in s["verts"]:
            v.co = V((p.x, p.y, 200.45 + r * 0.8)) + v.co
        for f in {f for v in s["verts"] for f in v.link_faces}:
            f.material_index = TREE
    for t, o, lx, ly, h in ((0.14, -2, 13, 18, 6.2), (0.47, -4, 10, 14, 5.0), (0.74, 0, 13, 18, 6.4)):
        p, u = side(t, o)
        w = V((-u.y, u.x))
        c = [V((p.x, p.y)) + u * a * ly / 2 + w * d * lx / 2 for a, d in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        pf.extrude(b, [(q.x, q.y) for q in c], 200.4, 200.6 + h, mat=WHITE)
    p, u = side(0.905, 0)
    lathe(b, [(12.0, 200.7), (12.0, 201.2), (0.1, 201.25)], p.x, p.y, 40, WHITE, False)
    # ArtScience Museum: ten fingers round a bowl, the northern ones tallest
    ax, ay = -165.0, 294.0
    for i in range(10):
        a = 18 + 36 * i
        k = 0.5 + 0.5 * math.cos(math.radians(a - 70))             # 1 toward the north
        reach, top = 23 + 15 * k, 20 + 38 * k ** 1.3
        n, t = pol(1, a), pol(1, a + 90)
        prof = []
        for j in range(11):
            s = j / 10
            prof.append((5 + (reach - 5) * math.sin(s * math.pi / 2 * 0.98) ** 0.9, 6.5 + (top - 6.5) * (1 - math.cos(s * math.pi / 2)) ** 1.05, 2.2 + 6.0 * math.sin(math.pi * min(0.62, s * 0.62))))
        R = []
        for j, (r, z, w) in enumerate(prof):
            c = V((ax, ay, z)) + n * r
            th = 5.4 * (0.45 + 0.55 * j / 10)
            up = V((0, 0, 1)) * th * 0.75 - n * th * 0.65
            R.append([c - t * w, c + t * w, c + t * w * 0.82 + up, c - t * w * 0.82 + up])
        loft(b, R, WHITE)
        e0 = R[-1]
        m = sum(e0, V()) / 4
        loft(b, [[m + (q - m) * 0.8 + V((0, 0, 0.15)) for q in e0], [m + (q - m) * 0.8 + V((0, 0, 0.5)) for q in e0]], WIN)
    lathe(b, [(3, 0), (4, 5), (12, 8.5), (16, 14)], ax, ay, 30, WHITE)
    for i in range(10):
        pf.beam(b, V((ax, ay, 0)) + pol(13, 36 * i, -0.4), V((ax, ay, 0)) + pol(9, 36 * i + 18, 8.5), 0.8, mat=EDGE)
    done("mb_sands", b, M)
    d = bmesh.new()
    ellipsoid(d, 451, 97, 78, 44, 38, 113, 0, 1)
    ellipsoid(d, 597, 29, 50, 42, 54, 85, 0, 1)
    done("mb_domes", d, [mat("mb_dome_glass", (0.30, 0.44, 0.46), 0.12, 0.3, (0.6, 1.0, 0.8), 0.12), M[EDGE]])
    return {"height": H}
