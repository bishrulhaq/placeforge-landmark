"""Space Needle, Seattle. 184.4 m (605 ft); observation deck 158.5 m (520 ft); saucer 42 m (138 ft) across. Leg curve read off refs/cc_01, cc_05, cc_11."""
import bmesh, math
from mathutils import Vector as V
import pf_core as pf
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

H = 184.4
KEEP_OUT = [(0.0, 0.0, 26.0)]
LEG = [(0, 18.8), (15, 16.0), (30, 13.6), (45, 11.4), (60, 9.5), (75, 7.9), (90, 6.6), (105, 5.7), (115, 5.3), (125, 5.4), (135, 6.3), (143, 7.8), (151, 10.6)]


def build(mp):
    white = mat("sn_white", (0.80, 0.745, 0.62), 0.5, 0.0, (1.0, 0.93, 0.82), 0.22)
    dark = mat("sn_core", (0.10, 0.11, 0.12), 0.5, 0.4)
    glass = mat("sn_glass", (0.05, 0.10, 0.13), 0.08, 0.3, (1.0, 0.72, 0.40), 0.75)
    halo = mat("sn_halo", (0.82, 0.77, 0.66), 0.4, 0.0, (1.0, 0.95, 0.88), 0.9)
    pave = mat("sn_pave", (0.46, 0.44, 0.40), 0.85)
    b = bmesh.new()
    zs = [3.0 * i for i in range(51)] + [151.0]
    for a in (-90, 30, 150):
        n, t = pol(1, a), pol(1, a + 90)
        for s in (-1, 1):
            off = lambda z: s * lerp([(0, 1.7), (60, 1.6), (118, 1.45), (151, 3.4)], z)
            rings = []
            for z in zs:
                r, w, d = lerp(LEG, z), 0.5, lerp([(0, 1.5), (118, 1.0), (151, 0.8)], z)
                c = n * r + t * off(z) + V((0, 0, z))
                rings.append([c + n * d + t * w, c - n * d + t * w, c - n * d - t * w, c + n * d - t * w])
            loft(b, rings, 0)
        for z in range(6, 146, 7):
            c = n * lerp(LEG, z) + V((0, 0, z))
            pf.beam(b, c - t * 2.0, c + t * 2.0, 0.55, 0.8, mat=0)
    # core with its lift tracks
    for i in range(6):
        p, q = pol(2.6, 60 * i), pol(2.6, 60 * i + 60)
        pf.beam(b, p, p + V((0, 0, 150)), 0.45, mat=1)
        for k in range(25):
            z = 6.0 * k
            pf.beam(b, p + V((0, 0, z)), q + V((0, 0, z + 6)), 0.2, mat=1)
            pf.beam(b, q + V((0, 0, z)), p + V((0, 0, z + 6)), 0.2, mat=1)
    prism(b, (0, 0, 0), (0, 0, 150), 1.7, n=12, mat=1)
    # the 30 m level: a hexagonal tray on ribs; a smaller tie at 60 m
    hexr = lambda r0, r1, z: [pol(r0 if i % 2 else r1, 30 + 60 * i, z) for i in range(6)]
    loft(b, [hexr(9, 9, 27.5), hexr(16, 15, 30.6), hexr(16, 15, 31.4)], 0)
    loft(b, [hexr(13.5, 12.8, 31.4), hexr(13.5, 12.8, 34.6)], 2)
    loft(b, [hexr(14.8, 14.0, 34.6), hexr(14.8, 14.0, 35.3)], 0)
    loft(b, [hexr(8.0, 8.6, 59.4), hexr(8.0, 8.6, 60.6)], 0)
    # base pavilion
    lathe(b, [(14.6, 0), (14.6, 6.2)], n=48, mat=2)
    lathe(b, [(1, 6.2), (15.4, 6.2), (15.4, 7.0), (1, 7.0)], n=48, mat=0, smooth=False)
    for i in range(24):
        p = pol(14.7, 15 * i)
        pf.beam(b, p, p + V((0, 0, 6.2)), 0.25, mat=0)
    # saucer
    lathe(b, [(4.5, 145.5), (8.5, 148.6), (13.2, 150.6)], mat=1)
    lathe(b, [(8.2, 148.0), (9.2, 148.2), (9.2, 149.0), (8.2, 148.8)], mat=0)
    lathe(b, [(13.2, 150.6), (14.4, 154.6)], mat=2)
    for i in range(48):
        a = 7.5 * i
        pf.beam(b, pol(13.2, a, 150.6), pol(14.45, a, 154.6), 0.16, mat=0)
        pf.beam(b, pol(11.0, a, 150.0), pol(20.8, a, 152.3), 0.18, 0.55, mat=0)
    lathe(b, [(20.6, 151.9), (21.1, 152.0), (21.1, 152.8), (20.6, 152.8), (20.6, 151.9)], n=96, mat=7, smooth=False)
    for r in (17.6, 18.35, 19.1, 19.85):                           # the halo is open: rings of slats you can see through
        z = 150.05 + (r - 11.0) / 9.8 * 2.3                        # lying on the ribs
        lathe(b, [(r, z), (r + 0.32, z + 0.05), (r + 0.32, z + 0.4), (r, z + 0.35), (r, z)], n=96, mat=3, smooth=False)
    lathe(b, [(14.4, 154.6), (17.6, 157.4), (18.3, 157.7), (18.3, 158.5), (5, 158.5)], n=96, mat=0, smooth=False)
    lathe(b, [(18.2, 158.5), (18.6, 161.0)], n=96, mat=2)
    lathe(b, [(12.6, 158.5), (12.6, 161.6)], mat=2)
    lathe(b, [(12.6, 161.4), (16.2, 161.8), (16.3, 162.4), (9.0, 165.0), (4.2, 167.4), (2.4, 170.6), (1.3, 171.0)], n=96, mat=0)
    lathe(b, [(16.1, 161.7), (16.55, 162.1), (16.1, 162.5)], n=96, mat=3)
    prism(b, (0, 0, 170.5), (0, 0, H), 1.1, 0.12, 8, 0)
    for i in range(3):
        pf.beam(b, pol(2.6, 120 * i + 30, 169.5), (0, 0, 178), 0.28, mat=0)
    prof = [(16.2, 162.45), (9.0, 165.05), (4.2, 167.45), (2.4, 170.6)]
    for i in range(24):                                            # seams of the roof
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            pf.beam(b, pol(r0, 15 * i, z0), pol(r1, 15 * i, z1), 0.22, mat=4)
    for a, z in ((0, 52.0), (120, 96.0), (240, 20.0)):             # the three gold lift cabs on the core
        c = pol(3.5, a + 30, z)
        pf.cube(b, c, (2.2, 2.6, 4.2), rotz=math.radians(a + 30), mat=5)
        pf.cube(b, pol(4.55, a + 30, z + 0.2), (0.2, 2.1, 2.2), rotz=math.radians(a + 30), mat=2)
    pf.cube(b, (0, 0, H - 0.6), (0.9, 0.9, 1.2), mat=6)            # aviation light
    done("sn_tower", b, [white, dark, glass, halo, mat("sn_seam", (0.52, 0.49, 0.42), 0.6, 0.0, (1.0, 0.93, 0.82), 0.12), mat("sn_cab", (0.80, 0.50, 0.10), 0.35, 0.4, (1.0, 0.72, 0.30), 0.7),
                         mat("sn_red", (0.55, 0.05, 0.04), 0.4, 0.0, (1.0, 0.08, 0.05), 5.0), mat("sn_rim", (0.20, 0.19, 0.17), 0.5)])
    g = bmesh.new()
    lathe(g, [(0.1, 0.2), (23.0, 0.2), (23.4, -0.8)], n=64)
    done("sn_plaza", g, [pave])
    return {"height": H}
