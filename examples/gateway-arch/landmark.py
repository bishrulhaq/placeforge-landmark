"""Gateway Arch, St. Louis. The published curve (National Park Service): y = 693.8597 - 68.7672 cosh(0.0100333 x) ft for the centroid,
half span 299.2239 ft, section an equilateral triangle of 1262.6651 sq ft at the ground and 125.1406 sq ft at the top. 630 ft high and wide."""
import bmesh, json, math, os
from mathutils import Vector as V
import pf_core as pf
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

FT = 0.3048
H = 630 * FT
BEAR, AT = 17.5, (-15.8, -9.2)                               # axis and centre of the mapped legs
S = math.radians(BEAR)
KEEP_OUT = [(AT[0] + 91.2 * k * math.sin(S), AT[1] + 91.2 * k * math.cos(S), 17.0) for k in (-1, 1)]


def build(mp):
    seam = mat("ga_seam", (0.62, 0.63, 0.65), 0.4, 0.6, (1.0, 0.95, 0.86), 0.30)
    pave = mat("ga_pave", (0.50, 0.48, 0.44), 0.85)
    win = mat("ga_window", (0.05, 0.06, 0.07), 0.1, 0.2, (1.0, 0.8, 0.5), 1.5)
    b, sb = bmesh.new(), bmesh.new()
    X = 299.2239
    N = 142
    rings = []
    # even steps along the curve
    fine = [-X + 2 * X * i / 4000 for i in range(4001)]
    y = lambda x: 693.8597 - 68.7672 * math.cosh(0.0100333 * x)
    L = [0.0]
    for p, q in zip(fine, fine[1:]):
        L.append(L[-1] + math.hypot(q - p, y(q) - y(p)))
    at = 0
    for i in range(N + 1):
        want = L[-1] * i / N
        while L[at] < want - 1e-9 and at < 4000:
            at += 1
        x = fine[at]
        q = 125.1406 + (1262.6651 - 125.1406) * (625.0925 - y(x)) / 625.0925
        side = math.sqrt(4 * q / math.sqrt(3)) * FT
        dy = -68.7672 * 0.0100333 * math.sinh(0.0100333 * x)
        T = V((0, 1, dy)).normalized()
        out = V((0, -T.z, T.y))                     # away from the inside of the arch
        w = V((1, 0, 0))
        c = V((0, x * FT, y(x) * FT))
        h = side * math.sqrt(3) / 2                 # flat face outwards, an edge pointing in
        rings.append([c + out * h / 3 + w * side / 2, c + out * h / 3 - w * side / 2, c - out * 2 * h / 3])
    # run both feet into the ground
    for e, k in ((0, 1), (-1, -1)):
        low = min(p.z for p in rings[e])
        for p in rings[e]:
            p.z = min(p.z, 0.0) - 0.6 if p.z < 1.5 else p.z
    glow = (0.62, 0.50, 0.40, 0.31, 0.24, 0.20)                    # floodlit from the ground: bright feet, a dimmer top
    steels = [mat("ga_steel%d" % j, (0.74, 0.76, 0.78), 0.18, 0.72, (1.0, 0.95, 0.86), g) for j, g in enumerate(glow)]
    m = len(rings) - 1
    for i in range(m):
        k = min(i, m - 1 - i) / (m / 2)
        loft(b, rings[i:i + 2], min(5, int(k * 6)), cap=False)
    b.faces.new(b.verts.new(p) for p in rings[0][::-1])
    b.faces.new(b.verts.new(p) for p in rings[-1])
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.001)
    for i in range(4, N - 3, 4):
        r = rings[i]
        for p, q in zip(r, r[1:] + r[:1]):
            pf.beam(sb, p, q, 0.18, mat=0)
    top = N // 2
    for k in range(-8, 9):
        if k:
            c = (rings[top][0 if k > 0 else 0] + rings[top][2]) / 2
            for s in (-1, 1):
                pf.cube(sb, (s * 1.35, k * 1.0, H - 3.0 - 0.0022 * k * k), (0.5, 0.65, 0.28), mat=1)
    done("ga_arch", b, steels, BEAR, AT)
    done("ga_seams", sb, [seam, win], BEAR, AT)
    pf.viewer_wire(seam, 0.045)
    g = bmesh.new()
    for s in (-1, 1):
        lathe(g, [(0.1, 0.18), (15.0, 0.18), (15.3, -0.6)], 0, s * 91.2, 48)
    done("ga_plaza", g, [pave], BEAR, AT)
    # the Old Courthouse (cc_03, cc_05): a cross of pale stone with porticoes, a columned drum and the green dome. Place and outline: the map; dome top about 58 m
    c = bmesh.new()
    PALE, GREEN, ROOF, DARK, GOLDC = range(5)
    def dome_(z, r, h):
        lathe(c, [(r * math.cos(math.pi / 2 * i / 10) + 0.05, z + h * math.sin(math.pi / 2 * i / 10) ** 0.95) for i in range(11)], n=40, mat=GREEN)
        for i in range(16):
            P = [pol(r * math.cos(math.pi / 2 * k / 8) + 0.06, 22.5 * i, z + h * math.sin(math.pi / 2 * k / 8) ** 0.95) for k in range(8)]
            for p, q in zip(P, P[1:]):
                pf.beam(c, p, q, 0.28, mat=GREEN)
    for lx, ly in ((20, 74), (66, 22)):
        box(c, -lx / 2, -ly / 2, lx / 2, ly / 2, -0.5, 16.5, PALE)
        hip(c, 0, 0, lx + 1.4, ly + 1.4, 15.4, 16.6, lx + 1.4, ly + 1.4, PALE)
        hip(c, 0, 0, lx, ly, 16.6, 20.2, 0.5 if lx < ly else lx - 1, ly - 1 if lx < ly else 0.5, ROOF)
        for i in range(int((max(lx, ly) - 26) / 2 / 4.2)):
            for s in (-1, 1):
                for q in (-1, 1):
                    u = q * (15.0 + 4.2 * i)
                    for z in (2.0, 9.0):
                        if lx < ly:
                            pf.cube(c, (s * lx / 2, u, z + 2.0), (0.3, 1.5, 3.8), mat=DARK)
                        else:
                            pf.cube(c, (u, s * ly / 2, z + 2.0), (1.5, 0.3, 3.8), mat=DARK)
    for s in (-1, 1):                                              # porticoes to the river and to the west
        x0, x1 = sorted((s * 33, s * 38.5))
        box(c, x0, -8.5, x1, 8.5, -0.5, 3.2, PALE)
        for i in range(6):
            prism(c, (s * 37.4, -7 + 2.8 * i, 3.2), (s * 37.4, -7 + 2.8 * i, 13.6), 0.72, 0.6, 12, PALE)
        box(c, x0, -8.7, x1, 8.7, 13.6, 15.6, PALE)
        loft(c, [[V((x, -9.0, 15.6)), V((x, 9.0, 15.6)), V((x, 0, 19.4))] for x in (x0, x1)], PALE)
        for i in range(4):
            pf.cube(c, (s * 33.2, -5.6 + 3.7 * i, 8.4), (0.4, 1.5, 7.0), mat=DARK)
    lathe(c, [(12.6, 16), (12.6, 23.0), (13.2, 23.2), (13.2, 24.0), (9.4, 24.2), (9.4, 33.4), (11.6, 33.6), (11.6, 34.8), (9.6, 35.0), (9.6, 40.0), (10.2, 40.2), (10.2, 41.0), (9.3, 41.2)], n=40, mat=PALE, smooth=False)
    for i in range(20):
        prism(c, pol(11.0, 18 * i, 24.0), pol(11.0, 18 * i, 33.6), 0.5, 0.44, 8, PALE)
        q = pol(9.5, 18 * i + 9)
        for z, h in ((28.0, 5.0), (37.3, 3.0)):
            pf.cube(c, (q.x, q.y, z), (0.3, 1.3, h), rotz=math.radians(18 * i + 9), mat=DARK)
    dome_(41.0, 9.3, 10.4)
    lathe(c, [(2.0, 50.6), (2.0, 54.6), (2.4, 54.8), (1.6, 55.8), (0.1, 57.4)], n=12, mat=PALE, smooth=False)
    pf.beam(c, (0, 0, 57.0), (0, 0, 61.0), 0.2, mat=GOLDC)
    done("ga_courthouse", c, [mat("ga_limestone", (0.76, 0.70, 0.56), 0.9, 0.0, (1.0, 0.86, 0.62), 0.16), mat("ga_copper", (0.17, 0.43, 0.34), 0.7, 0.0, (0.5, 1.0, 0.8), 0.10), mat("ga_courtroof", (0.36, 0.38, 0.36), 0.8),
                              mat("ga_courtwin", (0.05, 0.055, 0.06), 0.3, 0.0, (1.0, 0.76, 0.42), 1.1), mat("ga_gilt", (0.8, 0.55, 0.15), 0.4, 0.5)], 17.5, (-391.0, 109.0))
    return {"height": H}
