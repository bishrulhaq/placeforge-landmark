"""CN Tower, Toronto. 553.3 m; main pod about 335 to 360 m; upper pod 447 m. A hexagonal core with three legs that thin out to the pod. Rogers Centre beside it."""
import bmesh, json, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

H = 553.3
P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "place.json")))["landmark"]
LEG0 = float(P.get("leg", 90.0))
ROG = P.get("rogers")                                              # [x, y, radius, bearing] from the map
AT = tuple(P.get("centre", (0.0, 0.0)))
KEEP_OUT = [(AT[0], AT[1], 44.0)] + ([(ROG[0], ROG[1], ROG[2])] if ROG else [])
CONC, DARK, WHITE, GLASS, RED, ROOF, MAST = range(7)
ARM = [(0, 33.3), (25, 28.4), (50, 24.6), (100, 19.0), (150, 15.3), (200, 12.8), (250, 11.0), (300, 9.8), (338, 9.2)]


def build(mp):
    M = [mat("cn_concrete", (0.53, 0.465, 0.355), 0.8, 0.0, (0.80, 0.82, 1.0), 0.17), mat("cn_dark", (0.075, 0.075, 0.07), 0.4, 0.3), mat("cn_white", (0.80, 0.775, 0.72), 0.45, 0.0, (1.0, 0.95, 0.9), 0.35),
         mat("cn_glass", (0.05, 0.08, 0.10), 0.1, 0.3, (1.0, 0.78, 0.46), 1.5), mat("cn_red", (0.40, 0.35, 0.28), 0.5, 0.0, (1.0, 0.05, 0.08), 5.0), mat("cn_roof", (0.78, 0.77, 0.74), 0.5, 0.1, (0.6, 0.75, 1.0), 0.10),
         mat("cn_mast", (0.70, 0.70, 0.70), 0.45, 0.2, (1.0, 0.25, 0.25), 0.7)]
    b = bmesh.new()
    zs = [-0.6] + [4.0 + 6.0 * i for i in range(56)] + [338.0]
    for k in range(3):
        a = LEG0 + 120 * k
        n, t = pol(1, a), pol(1, a + 90)
        R = []
        for z in zs:
            r = lerp(ARM, max(z, 0))
            w0, w1 = lerp([(0, 4.6), (338, 3.3)], z), lerp([(0, 2.9), (338, 1.7)], z)
            c = V((0, 0, z))
            R.append([c + t * w0, c - t * w0, c + n * r - t * w1, c + n * r + t * w1])
        loft(b, R, CONC)
        # window strip in the groove between two legs, with the lift glazing and the night lights
        a += 60
        n, t = pol(1, a), pol(1, a + 90)
        R = [[V((0, 0, z)) + n * lerp([(0, 7.4), (338, 5.6)], z) + t * s * 1.7 for s in (1, -1)] + [V((0, 0, z)) - t * 1.7, V((0, 0, z)) + t * 1.7] for z in zs]
        loft(b, R, CONC)
        R = [[V((0, 0, z)) + n * (lerp([(0, 7.4), (338, 5.6)], z) + d) + t * s * 1.25 for d, s in ((0.15, 1), (0.15, -1), (-0.5, -1), (-0.5, 1))] for z in zs[1:]]
        loft(b, R, DARK)
        for s in (-1, 1):
            q = lambda z: V((0, 0, z)) + n * (lerp([(0, 7.4), (338, 5.6)], z) + 0.1) + t * s * 1.6
            for z0, z1 in zip(range(12, 324, 12), range(24, 336, 12)):
                pf.beam(b, q(z0), q(z1), 0.4, mat=RED)
    # main pod
    lathe(b, [(8.0, 329), (11.5, 333.5), (15.5, 336.0)], mat=DARK)
    lathe(b, [(15.5, 336.0), (19.6, 336.6), (22.0, 338.8), (22.4, 341.2), (21.4, 343.8), (19.8, 344.8)], mat=WHITE)
    lathe(b, [(22.35, 340.6), (22.62, 341.2), (22.35, 341.8)], n=96, mat=RED)
    for r0, z0, r1, z1, m in ((20.6, 344.8, 21.0, 348.4, GLASS), (21.5, 348.4, 21.5, 349.4, WHITE), (20.4, 349.4, 20.4, 353.0, GLASS), (20.8, 353.0, 20.8, 353.7, DARK),
                              (17.0, 354.0, 17.0, 357.2, GLASS), (17.5, 357.2, 17.0, 358.4, WHITE), (12.5, 358.4, 12.0, 362.6, WHITE), (9.0, 362.6, 7.0, 366.5, WHITE)):
        lathe(b, [(0.2, z0), (r0, z0), (r1, z1), (0.2, z1)], n=72, mat=m, smooth=False)
    for i in range(36):
        for r, z0, z1 in ((20.75, 344.8, 348.4), (20.45, 349.4, 353.0)):
            pf.beam(b, pol(r, 10 * i, z0), pol(r + 0.2, 10 * i, z1), 0.3, mat=WHITE)
    # upper shaft, upper pod, antenna
    hexa = lambda r, z: [pol(r, LEG0 + 30 + 60 * i, z) for i in range(6)]
    loft(b, [hexa(6.2, 362), hexa(4.2, 442)], CONC)
    lathe(b, [(4.0, 439), (7.2, 443.4), (7.7, 445.0)], n=48, mat=WHITE)
    lathe(b, [(7.7, 445.0), (7.6, 448.6)], n=48, mat=GLASS)
    lathe(b, [(7.9, 448.6), (7.9, 449.4), (6.0, 451.6), (3.6, 454)], n=48, mat=WHITE, smooth=False)
    for r0, z0, r1, z1 in ((3.0, 453, 2.8, 476), (2.4, 476, 2.2, 500), (1.7, 500, 1.5, 522), (1.0, 522, 0.8, 540), (0.45, 540, 0.12, H)):
        lathe(b, [(r0, z0), (r1, z1)], n=12, mat=MAST)
        lathe(b, [(0.1, z0), (r0 + 0.7, z0), (r0 + 0.7, z0 + 0.8), (0.1, z0 + 0.8)], n=16, mat=WHITE, smooth=False)
    lathe(b, [(0.1, 0), (24, 0), (24, 9), (22, 10.4), (0.1, 10.4)], n=6, mat=WHITE, smooth=False)
    done("cn_tower", b, M, 0.0, AT)
    if ROG:                                                        # Rogers Centre: drum, and a roof of four nested shells
        x, y, r, bear = ROG
        d = bmesh.new()
        lathe(d, [(r, -0.5), (r, 24), (r * 0.985, 26.5)], n=72, mat=CONC, smooth=False)
        for z in (7, 13, 19):
            lathe(d, [(r + 0.05, z), (r + 0.35, z), (r + 0.35, z + 2.6), (r + 0.05, z + 2.6)], n=72, mat=GLASS, smooth=False)
        n = 40
        span = [(-1.0, -0.42, 1.0, 0.0), (-0.44, 0.06, 1.0, 1.6), (0.04, 0.46, 0.985, 0.4), (0.44, 1.0, 0.965, -1.0)]
        top = 86.0 - 26.5
        for v0, v1, k, up in span:
            rows = []
            for j in range(9):
                v = v0 + (v1 - v0) * j / 8
                hw = math.sqrt(max(0.0, 1 - v * v)) * r * k * 0.985
                row = []
                for i in range(n + 1):
                    u = -1 + 2 * i / n
                    rr = min(1.0, math.hypot(u * hw, v * r * k) / (r * k * 0.985))
                    row.append(d.verts.new((u * hw, v * r * k * 0.985, 26.0 + (top + up) * (1 - rr ** 2) ** 0.62 * k)))
                rows.append(row)
            for j in (0, 2, 4, 6, 8):                              # seams of the sliding roof panels
                up1 = V((0, 0, 0.35))
                for i in range(2, n - 2, 2):
                    pf.beam(d, rows[j][i].co + up1, rows[j][i + 2].co + up1, 1.3 if j in (0, 8) else 0.6, 0.9, mat=CONC)
            for A, B in zip(rows, rows[1:]):
                for i in range(n):
                    try:
                        f = d.faces.new((A[i], A[i + 1], B[i + 1], B[i]))
                        f.material_index, f.smooth = ROOF, True
                    except ValueError:
                        pass
        done("cn_stadium", d, M, bear, (x, y))
    return {"height": H}
