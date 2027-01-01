"""Tower Bridge, London. Towers 65 m, 82 m apart; walkways at 40 to 45 m; road at 9 m. Axis, tower and abutment places from the
OpenStreetMap building parts. Local +y runs along the bridge to the north bank."""
import bmesh, json, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

BEAR, AT = 22.9, (-0.4, 6.1)
YT, YA, H, ROAD = 41.0, 137.7, 65.0, 8.8
KEEP_OUT = [(AT[0] + y * math.sin(math.radians(BEAR)), AT[1] + y * math.cos(math.radians(BEAR)), 16.0) for y in range(-140, 141, 20)]
STONE, SLATE, DARK, BLUE, WHITE, GOLD, PIER, LIT, PALE, DARKST = range(10)


def win(bm, x, y, z, w, h, face, m=DARK):
    """A pointed window with a stone frame on a wall; face: +-1 looks along y, +-2 along x."""
    for k, (ww, hh, d, mm) in enumerate(((w + 0.5, h + 0.45, 0.10, WHITE), (w, h, 0.18, m))):
        pts = [(-ww / 2, -0.2 * (1 - k)), (ww / 2, -0.2 * (1 - k)), (ww / 2, hh * 0.78), (0, hh), (-ww / 2, hh * 0.78)]
        s = 1 if face > 0 else -1
        if abs(face) == 1:
            r = [[V((x + a, y + s * e, z + b)) for a, b in pts] for e in (0, d)]
        else:
            r = [[V((x + s * e, y + a, z + b)) for a, b in pts] for e in (0, d)]
        loft(bm, r, mm)


def tower(bm, cy):
    X, Y = 9.0, 4.6
    for s in (-1, 1):                                              # the road goes through the foot
        box(bm, min(s * 4.8, s * X), cy - Y, max(s * 4.8, s * X), cy + Y, 5, 17.0, STONE)
    n = 10
    arch = [(4.8 * math.cos(math.pi * i / n), 13.0 + 4.0 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for a, c in zip(arch, arch[1:]):                               # spandrels of the arch
        loft(bm, [[V((c[0], y, c[1])), V((a[0], y, a[1])), V((a[0], y, 17.05)), V((c[0], y, 17.05))] for y in (cy - Y, cy + Y)], STONE)
    box(bm, -X, cy - Y, X, cy + Y, 17.0, 47.0, STONE)
    for z in (17.4, 25.0, 32.0, 39.0, 46.6):
        box(bm, -X - 0.35, cy - Y - 0.35, X + 0.35, cy + Y + 0.35, z, z + 0.6, WHITE)
    for z, h in ((19.4, 4.4), (26.8, 4.0), (33.6, 4.2), (40.6, 4.6)):
        for s in (-1, 1):
            for x in (-4.6, -1.55, 1.55, 4.6):
                win(bm, x, cy + s * Y, z, 1.35, h, s, LIT)
            win(bm, s * X, cy, z, 1.7, h, 2 * s, LIT)
    for sx in (-1, 1):                                             # corner turrets
        for sy in (-1, 1):
            x, y = sx * 9.65, cy + sy * 4.95
            lathe(bm, [(2.15, 5), (2.15, 49.5), (2.5, 50.0), (2.5, 51.2), (2.05, 51.2)], x, y, 8, STONE, False)
            for z in (17.4, 25.0, 32.0, 39.0, 46.6):
                lathe(bm, [(2.15, z), (2.4, z), (2.4, z + 0.6), (2.15, z + 0.6)], x, y, 8, WHITE, False)
            lathe(bm, [(2.15, 51.2), (1.0, 55.6), (0.35, 58.0)], x, y, 8, STONE, False)
            for zz in (52.8, 54.6, 56.4):                          # carved rings, then the stone cross
                rr = lerp([(51.2, 2.15), (55.6, 1.0), (58.0, 0.35)], zz)
                lathe(bm, [(rr, zz), (rr + 0.18, zz + 0.1), (rr, zz + 0.35)], x, y, 8, WHITE, False)
            pf.beam(bm, (x, y, 57.8), (x, y, 60.6), 0.36, mat=WHITE)
            pf.beam(bm, (x - 0.8, y, 59.6), (x + 0.8, y, 59.6), 0.34, mat=WHITE)
            pf.beam(bm, (x, y - 0.8, 59.6), (x, y + 0.8, 59.6), 0.34, mat=WHITE)
            for a in range(0, 360, 90):
                p = pol(2.17, a + 22.5 + 0)
                pf.cube(bm, (x + p.x * 0.93, y + p.y * 0.93, 47.6), (0.55, 0.55, 2.0), mat=DARK)
    hip(bm, 0, cy, 17.2, 8.6, 47.0, 60.6, 5.2, 0.9, SLATE)         # steep roof with its crest
    box(bm, -2.7, cy - 0.3, 2.7, cy + 0.3, 60.6, 61.3, GOLD)
    for x in (-2.6, 2.6):
        pf.beam(bm, (x, cy, 60.6), (x, cy, H), 0.24, mat=GOLD)
    for s in (-1, 1):                                              # stone gables between the turrets
        y = cy + s * Y
        g = [(-3.6, 47.0), (3.6, 47.0), (3.6, 50.6), (0, 57.0), (-3.6, 50.6)]
        loft(bm, [[V((a, y - s * 2.6, b)) for a, b in g], [V((a, y + s * 0.15, b)) for a, b in g]], STONE)
        win(bm, -1.2, y + s * 0.15, 48.4, 1.1, 3.8, s, LIT)
        win(bm, 1.2, y + s * 0.15, 48.4, 1.1, 3.8, s, LIT)
        x = s * X
        g = [(-2.2, 47.0), (2.2, 47.0), (2.2, 50.0), (0, 54.6), (-2.2, 50.0)]
        loft(bm, [[V((x - s * 2.4, cy + a, b)) for a, b in g], [V((x + s * 0.15, cy + a, b)) for a, b in g]], STONE)
        win(bm, x + s * 0.15, cy, 48.2, 1.2, 3.6, 2 * s, LIT)


def truss(bm, pts_top, pts_bot, x, w, m1, m2):
    for P in (pts_top, pts_bot):
        for a, b in zip(P, P[1:]):
            pf.beam(bm, (x, a[0], a[1]), (x, b[0], b[1]), w, w * 1.5, mat=m1)
    for i in range(len(pts_top) - 1):
        a, b, c, d = pts_top[i], pts_bot[i], pts_top[i + 1], pts_bot[i + 1]
        pf.beam(bm, (x, a[0], a[1]), (x, d[0], d[1]), w * 0.5, mat=m2)
        pf.beam(bm, (x, b[0], b[1]), (x, c[0], c[1]), w * 0.5, mat=m2)
        pf.beam(bm, (x, c[0], c[1]), (x, d[0], d[1]), w * 0.5, mat=m2)


def build(mp):
    M = [mat("tb_masonry", (0.47, 0.355, 0.215), 0.85, 0.0, (1.0, 0.78, 0.48), 0.16), mat("tb_slate", (0.125, 0.135, 0.115), 0.6, 0.0, (0.8, 0.85, 1.0), 0.03),
         mat("tb_dark", (0.05, 0.055, 0.07), 0.3), mat("tb_blue", (0.055, 0.36, 0.45), 0.45, 0.0, (0.35, 0.65, 1.0), 0.25),
         mat("tb_dressed", (0.70, 0.60, 0.43), 0.6, 0.0, (1.0, 0.92, 0.80), 0.35), mat("tb_gold", (0.75, 0.50, 0.14), 0.35, 0.5, (1.0, 0.7, 0.3), 0.4),
         mat("tb_pier", (0.50, 0.42, 0.29), 0.9, 0.0, (1.0, 0.80, 0.55), 0.08), mat("tb_lit", (0.05, 0.055, 0.07), 0.3, 0.0, (1.0, 0.70, 0.36), 1.25),
         mat("tb_pale", (0.60, 0.70, 0.69), 0.5, 0.0, (1.0, 0.95, 0.85), 0.35), mat("tb_cutwater", (0.21, 0.18, 0.12), 0.95)]
    b = bmesh.new()
    for cy in (-YT, YT):
        p = [(e * 17.0 + 10.8 * math.cos(math.radians(a)), cy + 10.8 * math.sin(math.radians(a))) for e, a0 in ((1, -90), (-1, 90)) for a in range(a0, a0 + 181, 15)]
        loft(b, [[V((x * 1.03, cy + (y - cy) * 1.05, -4)) for x, y in p], [V((x, y, 7.2)) for x, y in p]], PIER)
        for e in (-1, 1):                                          # the pointed cutwater, low against the round end
            q = [V((e * 24.5, cy - 7.6, 0)), V((e * 33.0, cy, 0)), V((e * 24.5, cy + 7.6, 0)), V((e * 20.0, cy, 0))][::e]
            loft(b, [[v + V((0, 0, -4)) for v in q], [v + V((0, 0, 1.2)) for v in q], [V((e * 25.0 + (v.x - e * 25.0) * 0.08, cy + (v.y - cy) * 0.08, 5.4)) for v in q]], DARKST)
        loft(b, [[V((x * 1.03, cy + (y - cy) * 1.04, z)) for x, y in p] for z in (7.2, 8.3)], WHITE)
        tower(b, cy)
        for s in (-1, 1):                                          # little control cabins on the pier ends
            box(b, s * 18 - 3, cy - 3, s * 18 + 3, cy + 3, 8.3, 11.4, STONE)
            hip(b, s * 18, cy, 6.8, 6.8, 11.4, 13.8, 1.0, 1.0, SLATE)
    # high walkways
    for s in (-1, 1):
        x = s * 7.7
        box(b, x - 1.7, -YT + 4, x + 1.7, YT - 4, 40.2, 40.9, BLUE)
        box(b, x - 1.9, -YT + 4, x + 1.9, YT - 4, 44.4, 44.9, PALE)
        box(b, x - 1.45, -YT + 4, x + 1.45, YT - 4, 40.9, 44.4, DARK)
        n = 18
        ys = [-36.6 + 73.2 * i / n for i in range(n + 1)]
        for q in (-1.7, 1.7):
            truss(b, [(y, 44.3) for y in ys], [(y, 40.9) for y in ys], x + q, 0.3, PALE, PALE)
        for y, w, h in ((0.0, 2.4, 46.4), (-18.3, 1.1, 45.2), (18.3, 1.1, 45.2)):      # the arms in the middle, small panels between
            box(b, x - 2.0, y - w, x + 2.0, y + w, 40.0, h, PALE)
        for q in (-1, 1):
            box(b, x + q * 2.02 - 0.06, -1.5, x + q * 2.02 + 0.06, 1.5, 41.2, 45.4, WHITE)
        pf.beam(b, (x, 0, 46.4), (x, 0, 48.6), 0.4, mat=GOLD)
        for y in (-9.5, 9.5):                                      # flag poles
            pf.beam(b, (x, y, 44.9), (x, y, 53.0), 0.18, mat=PALE)
    # deck: side girders and parapets, arched under the bascules
    for s in (-1, 1):
        x = s * 9.3
        for y0, y1 in ((-YA - 4, -YT - 5), (YT + 5, YA + 4)):
            box(b, x - 0.25, y0, x + 0.25, y1, ROAD - 2.2, ROAD - 0.1, BLUE)
        n = 20
        for i in range(n):
            y0, y1 = -31 + 62 * i / n, -31 + 62 * (i + 1) / n
            z = lambda y: ROAD - 1.3 - 3.4 * (abs(y) / 31) ** 2
            loft(b, [[V((x - 0.25, y0, z(y0))), V((x + 0.25, y0, z(y0))), V((x + 0.25, y0, ROAD - 0.1)), V((x - 0.25, y0, ROAD - 0.1))],
                     [V((x - 0.25, y1, z(y1))), V((x + 0.25, y1, z(y1))), V((x + 0.25, y1, ROAD - 0.1)), V((x - 0.25, y1, ROAD - 0.1))]], BLUE)
        L = 2 * (YA + 4)
        m = 110
        for z in (ROAD + 0.35, ROAD + 1.35):
            pf.beam(b, (x, -YA - 4, z), (x, YA + 4, z), 0.2, mat=PALE if z > ROAD + 1 else BLUE)
        for i in range(m + 1):
            y = -YA - 4 + L * i / m
            pf.beam(b, (x, y, ROAD - 0.1), (x, y, ROAD + 1.4), 0.16, mat=BLUE)
    box(b, -9.2, -YA - 4, 9.2, -YT - 10, ROAD - 1.4, ROAD - 0.35, PIER)
    box(b, -9.2, YT + 10, 9.2, YA + 4, ROAD - 1.4, ROAD - 0.35, PIER)
    box(b, -9.2, -31, 9.2, 31, ROAD - 1.2, ROAD - 0.35, PIER)
    # suspension chains: crescent trusses, low near the shore towers
    for e in (-1, 1):
        for s in (-1, 1):
            x = s * 9.3
            n = 16
            up, lo = [], []
            y0, z0, y1, z1 = YT + 5.5, 40.5, 112.0, 12.0
            for i in range(n + 1):
                t = i / n
                y = y0 + (y1 - y0) * t
                z = z1 + (z0 - z1) * (1 - t) ** 1.75
                d = 3.6 * math.sin(math.pi * t) ** 0.8 if 0 < t < 1 else 0.0
                up.append((e * y, z + d * 0.55))
                lo.append((e * y, z - d * 0.45))
            truss(b, up, lo, x, 0.42, BLUE, PALE)
            k = 6
            up2 = [(e * (112 + 22.5 * i / k), 12.0 + 9.0 * (i / k) ** 1.2 + 1.1 * math.sin(math.pi * i / k)) for i in range(k + 1)]
            lo2 = [(e * (112 + 22.5 * i / k), 12.0 + 9.0 * (i / k) ** 1.2 - 0.9 * math.sin(math.pi * i / k)) for i in range(k + 1)]
            truss(b, up2, lo2, x, 0.42, BLUE, PALE)
            for y, z in lo[1:] + lo2[1:-1]:
                pf.beam(b, (x, y, ROAD), (x, y, z), 0.16, mat=PALE)
    # shore towers
    for e in (-1, 1):
        cy = e * YA
        for s in (-1, 1):
            box(b, min(s * 5.2, s * 10.2), cy - 3.4, max(s * 5.2, s * 10.2), cy + 3.4, -1, 21.5, STONE)
            for q in (-3.4, 3.4):
                lathe(b, [(1.3, -1), (1.3, 23.0), (1.55, 23.2), (1.55, 24.0), (1.2, 24.0), (0.06, 27.6)], s * 10.2, cy + q, 8, STONE, False)
        box(b, -5.3, cy - 3.4, 5.3, cy + 3.4, 16.2, 21.5, STONE)
        box(b, -10.5, cy - 3.7, 10.5, cy + 3.7, 21.0, 21.7, WHITE)
        hip(b, 0, cy, 19.0, 6.4, 21.7, 29.0, 9.0, 0.5, SLATE)
        for x in (-7.7, 7.7):
            for q in (-1, 1):
                win(b, x, cy + q * 3.4, 12.0, 1.4, 4.4, q, LIT)
        for x in (-3, 0, 3):
            for q in (-1, 1):
                win(b, x, cy + q * 3.4, 17.2, 1.1, 2.8, q, LIT)
        # the approach on its brick arches, down to the street
        loft(b, [[V((-9.6, e * (YA + 2), -1)), V((9.6, e * (YA + 2), -1)), V((9.6, e * (YA + 2), ROAD - 0.35)), V((-9.6, e * (YA + 2), ROAD - 0.35))][::e],
                 [V((-9.6, e * (YA + 150), -1)), V((9.6, e * (YA + 150), -1)), V((9.6, e * (YA + 150), -0.3)), V((-9.6, e * (YA + 150), -0.3))][::e]], PIER)
    for e in (-1, 1):                                              # carriageway, centre line and parapets on the approach
        run = lambda x, d, dz: V((x, e * (YA + 2 + 148 * d), (ROAD - 0.35) * (1 - d) - 0.3 * d + dz))
        loft(b, [[run(-5.2, d, -0.3), run(5.2, d, -0.3), run(5.2, d, 0.12), run(-5.2, d, 0.12)][::e] for d in (0.0, 1.0)], SLATE)
        for i in range(22):
            pf.beam(b, run(0, (i + 0.2) / 22, 0.13), run(0, (i + 0.65) / 22, 0.13), 0.22, 0.06, mat=WHITE)
        for x in (-9.3, 9.3):
            loft(b, [[run(x - 0.35, d, -0.4), run(x + 0.35, d, -0.4), run(x + 0.35, d, 1.3), run(x - 0.35, d, 1.3)][::e] for d in (0.0, 0.93)], WHITE)
    done("tb_bridge", b, M, BEAR, AT)
    return {"height": H}
