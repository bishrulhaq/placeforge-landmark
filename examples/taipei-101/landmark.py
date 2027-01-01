"""Taipei 101. 508 m; a tapering foot to about 117 m, eight flared modules of eight floors to 386 m, roof 448 m, spire. Centre and stage heights: OpenStreetMap parts;
shape: refs/cc_01, cc_11 (stage heights), cc_15, cc_18, cc_19."""
import bmesh, json, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

H, AT = 508.0, (31.0, 3.0)
KEEP_OUT = [(31.0, 3.0, 44.0)]
GLASS, METAL, CROWN, COIN, BASE, PAVE = range(6)


def notched(w, z, n):
    """A square of half width w whose corners step in twice."""
    q = [(w, -w + 2 * n), (w, w - 2 * n), (w - n, w - 2 * n), (w - n, w - n), (w - 2 * n, w - n), (w - 2 * n, w)]
    out = []
    for k in range(4):
        c, s = (1, 0, -1, 0)[k], (0, 1, 0, -1)[k]
        out += [V((x * c - y * s, x * s + y * c, z)) for x, y in q]
    return out


def build(mp):
    g = mat("t1_glass", (0.016, 0.095, 0.088), 0.12, 0.35, (1.0, 0.80, 0.50), 0.55)
    pf.viewer_facade(g, floor=4.2, panel=1.7, sill=0.30, fin=0.06, spandrel=(0.034, 0.118, 0.108), fin_color=(0.13, 0.22, 0.20), vary=0.45, lit=0.19, lit_color=(1.0, 0.80, 0.50), glow=0.03)
    M = [g, mat("t1_metal", (0.40, 0.42, 0.395), 0.35, 0.5, (0.75, 1.0, 0.92), 0.25), mat("t1_crown", (0.21, 0.29, 0.27), 0.3, 0.4, (1.0, 0.55, 0.80), 0.7),
         mat("t1_coin", (0.62, 0.62, 0.58), 0.35, 0.5, (1.0, 0.92, 0.75), 0.9), mat("t1_base", (0.14, 0.17, 0.155), 0.35, 0.2, (1.0, 0.85, 0.6), 0.15), mat("t1_pave", (0.44, 0.42, 0.40), 0.85)]
    b = bmesh.new()
    faces = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (0, 90, 180, 270)]
    # foot
    loft(b, [notched(28.5, -0.5, 2.6), notched(27.8, 6, 2.6), notched(21.4, 112, 2.4)], GLASS)
    for i in range(1, 27):
        z = 4.2 * i
        w = 28.2 - (28.2 - 21.4) * z / 112
        loft(b, [notched(w + 0.10, z, 2.6), notched(w + 0.10, z + 0.28, 2.6)], BASE)
        for c, s in faces:                                         # bright bars down the middle of each side only
            d, t = V((c, s, 0)), V((-s, c, 0))
            for q in ((-6.5, 6.5),) if 5 < i else ((-9.0, -3.5), (3.5, 9.0)):
                pf.beam(b, d * (w + 0.3) + t * q[0] + V((0, 0, z + 0.4)), d * (w + 0.3) + t * q[1] + V((0, 0, z + 0.4)), 0.9, 0.7, mat=METAL)
    loft(b, [notched(22.6, 112, 2.4), notched(22.6, 114.2, 2.4)], METAL)
    loft(b, [notched(20.6, 114.2, 2.4), notched(20.6, 117.2, 2.4)], BASE)
    for c, s in faces:                                             # the four coins
        p = V((c * 21.2, s * 21.2, 113.5))
        d = V((c, s, 0))
        prism(b, p, p + d * 2.0, 7.2, n=40, mat=COIN, cap=True)
        prism(b, p + d * 2.0, p + d * 2.4, 6.1, n=40, mat=CROWN, cap=True)
        for t in (-1, 1):
            pf.beam(b, p + V((-s, c, 0)) * 1.4 * t + d * 2.7 - V((0, 0, 1.6)), p + V((-s, c, 0)) * 1.4 * t + d * 2.7 + V((0, 0, 1.6)), 0.5, mat=COIN)
        for t in (-1, 1):
            pf.beam(b, p + V((-s, c, 0)) * 1.4 - d * 0 + d * 2.7 + V((0, 0, 1.6 * t)), p - V((-s, c, 0)) * 1.4 + d * 2.7 + V((0, 0, 1.6 * t)), 0.5, mat=COIN)
    # eight modules
    z, h = 117.2, 33.6
    for i in range(8):
        w0, w1 = 20.4, 24.2
        loft(b, [notched(w0, z, 2.3), notched(w1, z + h - 1.4, 2.3)], GLASS)
        loft(b, [notched(w1 + 0.7, z + h - 1.4, 2.3), notched(w1 + 0.9, z + h - 0.2, 2.3)], METAL)
        for k in range(1, 8):
            zz = z + 4.2 * k
            w = w0 + (w1 - w0) * (zz - z) / (h - 1.4)
            loft(b, [notched(w + 0.14, zz - 0.12, 2.3), notched(w + 0.14, zz + 0.22, 2.3)], BASE)
        for c, s in faces:                                         # a grey rib down both edges of each side
            d, t = V((c, s, 0)), V((-s, c, 0))
            for q in (-1, 1):
                pf.beam(b, d * (w0 + 0.1) + t * q * (w0 - 4.7) + V((0, 0, z)), d * (w1 + 0.1) + t * q * (w1 - 4.7) + V((0, 0, z + h - 1.4)), 0.5, 0.5, mat=METAL)
        for c, s in faces:                                         # ruyi clasp on each face, two little ones at the corners
            d, t = V((c, s, 0)), V((-s, c, 0))
            p = d * (w1 + 0.4) + V((0, 0, z + h - 3.6))
            prism(b, p, p + d * 1.3, 1.7, n=20, mat=COIN, cap=True)
            for q in (-1, 1):
                pf.beam(b, p + d * 0.7 + t * q * 1.2 + V((0, 0, 0.6)), p + d * 0.7 + t * q * 5.2 + V((0, 0, 1.7)), 1.0, 1.0, mat=COIN)
                pc = d * (w1 - 1.4) + t * q * (w1 - 1.4) + V((0, 0, z + h + 0.2))
                pf.cube(b, pc, (2.2, 2.2, 1.8), mat=COIN)
        z += h
    # the head
    loft(b, [notched(19.0, 386, 2.0), notched(19.0, 390.6, 2.0)], METAL)
    loft(b, [notched(13.6, 390.6, 1.8), notched(13.6, 395, 1.8)], CROWN)
    loft(b, [notched(11.4, 395, 1.6), notched(14.6, 423, 1.6)], GLASS)
    loft(b, [notched(15.4, 423, 1.6), notched(15.6, 425, 1.6)], METAL)
    loft(b, [notched(9.6, 425, 1.3), notched(10.6, 437.5, 1.3)], CROWN)
    loft(b, [notched(11.4, 437.5, 1.3), notched(11.4, 439.0, 1.3)], METAL)
    for r0, z0, r1, z1, m in ((7.2, 439, 6.6, 444, CROWN), (7.6, 444, 7.6, 445, METAL), (5.4, 445, 4.8, 451, CROWN), (5.8, 451, 5.8, 452, METAL), (4.0, 452, 3.4, 458.5, CROWN),
                              (4.4, 458.5, 4.4, 459.3, METAL), (2.6, 459.3, 2.0, 468, CROWN), (2.6, 468, 2.6, 468.7, METAL)):
        lathe(b, [(0.1, z0), (r0, z0), (r1, z1), (0.1, z1)], n=24, mat=m, smooth=False)
    prism(b, (0, 0, 468.7), (0, 0, 492), 1.5, 1.1, 12, METAL)
    lathe(b, [(1.1, 491), (2.0, 493), (2.0, 496), (1.0, 498)], n=16, mat=CROWN)
    prism(b, (0, 0, 495), (0, 0, H), 1.05, 0.2, 10, METAL)
    done("t1_tower", b, M, 0.0, AT)
    p = bmesh.new()
    loft(p, [rect(0, 0, 74, 74, -0.5), rect(0, 0, 74, 74, 0.2)], 0)
    done("t1_plaza", p, [M[5]], 0.0, AT)
    return {"height": H}
