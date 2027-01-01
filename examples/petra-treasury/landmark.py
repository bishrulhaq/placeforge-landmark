"""Al-Khazneh, the Treasury, Petra, after refs: a facade 25.3 m wide and 39.1 m high cut back into a sandstone
cliff, the cliffs of the court and the end of the Siq round it. Facade frame: u to the viewer's right, o out toward
the viewer, z up. The cliffs are one field turned into triangles (rock.py); the facade is built part by part."""
import bmesh, math, os, random, sys
import numpy as np
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *
import canyon as C
import rock

H = 39.1
KEEP_OUT = [(0.0, 0.0, 70.0)]
MEASURES = {}
rnd = random.Random(11)
STONE, SHADE, DARK, RELIEF, LIGHT = range(5)


def P(u, o, z):
    return V((u, -o, z))


def blk(bm, u0, u1, o0, o1, z0, z1, m=STONE):
    box(bm, u0, -o1, u1, -o0, z0, z1, m)


def poly(bm, pts, o0, o1, m=STONE):
    """A flat shape in (u, z) given a depth from o0 to o1."""
    loft(bm, [[P(u, o, z) for u, z in pts] for o in (o0, o1)], m)


def lump(bm, u, o, z, ru, ro, rz, seed, m=RELIEF, n=10, k=7, rough=0.5):
    """A worn lump: a deformed ball, what is left of a carved figure."""
    r = random.Random(seed)
    ring = []
    for i in range(k + 1):
        t = math.pi * (i / k) - math.pi / 2
        c = max(0.08, math.cos(t))
        ring.append([P(u + ru * c * math.cos(2 * math.pi * j / n) * (1 + r.uniform(-rough, rough)),
                       max(o - (0.2 if m == RELIEF else 9.0), o + -ro * c * math.sin(2 * math.pi * j / n) * (1 + r.uniform(-rough, rough))),
                       z + rz * math.sin(t) * (1 + r.uniform(-rough * 0.4, rough * 0.4))) for j in range(n)])
    loft(bm, ring, m, m == STONE)


def column(bm, u, o, z0, z1, r, seed=0):
    """Base, a slightly swelling shaft and a Corinthian capital whose top is z1."""
    ch = r * 2.15                                   # capital
    zc = z1 - ch
    y = -o
    box(bm, u - r * 1.35, y - r * 1.35, u + r * 1.35, y + r * 1.35, z0, z0 + r * 0.3, STONE)
    lathe(bm, [(r * 1.28, z0 + r * 0.3), (r * 1.34, z0 + r * 0.45), (r * 1.2, z0 + r * 0.6), (r * 1.1, z0 + r * 0.68), (r * 1.2, z0 + r * 0.8), (r * 1.04, z0 + r * 0.95)], u, y, 20, STONE)
    L = zc - z0 - r * 0.95
    lathe(bm, [(r * (1.0 - 0.17 * t ** 1.7), z0 + r * 0.95 + L * t) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0)], u, y, 20, STONE)
    lathe(bm, [(r * 0.95, zc - 0.02), (r * 0.98, zc + ch * 0.07), (r * 0.82, zc + ch * 0.1), (r * 0.86, zc + ch * 0.5), (r * 1.0, zc + ch * 0.72), (r * 1.32, zc + ch * 0.87)], u, y, 20, STONE)
    rr = random.Random(seed)
    for row, (zz, hh, rad, out, n) in enumerate(((0.1, 0.33, 0.84, 0.28, 8), (0.36, 0.34, 0.86, 0.36, 8), (0.66, 0.24, 0.98, 0.45, 8))):
        for i in range(n):                          # two rows of acanthus leaves and the curls under the abacus
            a = 2 * math.pi * (i + 0.5 * (row % 2)) / n
            d, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
            o_ = V((u, y, zc + ch * zz))
            w = r * 0.36 * rr.uniform(0.8, 1.1)
            A = o_ + d * r * rad
            B = o_ + d * r * (rad + out * 0.4) + V((0, 0, ch * hh * 0.7))
            T = o_ + d * r * (rad + out) + V((0, 0, ch * hh * rr.uniform(0.85, 1.05)))
            q = [bm.verts.new(p) for p in (A - t * w, A + t * w, B + t * w * 0.8, B - t * w * 0.8)]
            bm.faces.new(q).material_index = STONE
            tip = bm.verts.new(T)
            bm.faces.new((q[3], q[2], tip)).material_index = STONE
    s = r * 1.42                                    # the abacus: a square with hollow sides
    top = []
    for i in range(4):
        a = math.pi / 2 * i
        for uu, vv in ((-1.0, -1.0), (-0.5, -0.86), (0.0, -0.8), (0.5, -0.86)):
            top.append((u + s * (uu * math.cos(a) - vv * math.sin(a)), y + s * (uu * math.sin(a) + vv * math.cos(a))))
    loft(bm, [[V((px, py, z)) for px, py in top] for z in (zc + ch * 0.87, z1)], STONE)
    for dx, dy in ((0, -1), (1, 0), (-1, 0)):
        lathe(bm, [(0.03, z1 - ch * 0.15), (r * 0.17, z1 - ch * 0.09), (0.03, z1 - ch * 0.02)], u + dx * s * 0.82, y + dy * s * 0.82, 8, STONE)


def dentils(bm, u0, u1, o, z, s=0.22, step=0.46):
    n = int((u1 - u0) / step)
    for i in range(n):
        u = u0 + (i + 0.5) * (u1 - u0) / n
        blk(bm, u - s / 2, u + s / 2, o - 0.05, o + s, z, z + s * 1.15)


def carving(bm, u0, u1, o, z, h, seed, step=0.62):
    """The worn band of leaves, jars and beasts on a frieze."""
    r = random.Random(seed)
    u = u0 + 0.1
    i = 0
    while u < u1 - 0.1:
        w = r.uniform(0.1, 0.34)
        for j in range(r.randint(1, 3)):                   # leaves and scrolls, broken into small unlike bits
            lump(bm, u + r.uniform(-0.1, 0.1), o - 0.03, z + r.uniform(-0.3, 0.3) * h, w * r.uniform(0.4, 1.0), 0.09, h * r.uniform(0.08, 0.28), seed * 97 + i * 7 + j, STONE, 6, 3, 0.6)
        u += w * r.uniform(1.0, 1.7)
        i += 1


def entablature(bm, u0, u1, o, za, zf, zc, zt, back, seed, relief=True):
    """Architrave (za to zf), carved frieze (to zc) and a stepped cornice with dentils (to zt); o is the frieze's face."""
    m = (za + zf) / 2
    blk(bm, u0 + 0.12, u1 - 0.12, back, o - 0.04, za, m)
    blk(bm, u0 + 0.08, u1 - 0.08, back, o + 0.07, m, zf - 0.08)
    blk(bm, u0 + 0.02, u1 - 0.02, back, o + 0.16, zf - 0.08, zf)
    blk(bm, u0 + 0.15, u1 - 0.15, back, o, zf, zc)
    if relief:
        carving(bm, u0 + 0.3, u1 - 0.3, o + 0.02, (zf + zc) / 2, zc - zf, seed)
    h = zt - zc
    blk(bm, u0 + 0.05, u1 - 0.05, back, o + 0.15, zc, zc + h * 0.16)
    dentils(bm, u0 + 0.05, u1 - 0.05, o + 0.15, zc + h * 0.16, h * 0.17, h * 0.34)
    blk(bm, u0 - 0.12, u1 + 0.12, back, o + 0.5, zc + h * 0.36, zc + h * 0.72)
    blk(bm, u0 - 0.24, u1 + 0.24, back, o + 0.68, zc + h * 0.72, zt - h * 0.1)
    blk(bm, u0 - 0.3, u1 + 0.3, back, o + 0.76, zt - h * 0.1, zt)


def raking(bm, a, b, o0, o1, t, m=STONE, teeth=True):
    """A sloping cornice from a to b (u, z), t thick below that line."""
    (ua, za), (ub, zb) = a, b
    poly(bm, [(ua, za - t * 0.45), (ub, zb - t * 0.45), (ub, zb), (ua, za)], o0, o1, m)
    poly(bm, [(ua, za - t), (ub, zb - t), (ub, zb - t * 0.45), (ua, za - t * 0.45)], o0, o1 - 0.22, m)
    if teeth:
        L = math.hypot(ub - ua, zb - za)
        for i in range(int(L / 0.42)):
            k = (i + 0.5) * 0.42 / L
            u, z = ua + (ub - ua) * k, za + (zb - za) * k - t
            blk(bm, u - 0.09, u + 0.09, o0, o1 - 0.25, z - 0.17, z + 0.03, m)


def notches(bm, u, o, z0, z1, seed):
    """The two lines of small square holes up each side of the recess."""
    r = random.Random(seed)
    z = z0
    while z < z1:
        for du in (-0.3, 0.3):
            if r.random() > 0.06:
                blk(bm, u + du - 0.15, u + du + 0.15, o - 0.1, o + 0.015, z, z + 0.3, SHADE)
        z += 0.74


def facade(mats):
    bm = bmesh.new()
    bm2 = bmesh.new()                                                   # the rock left standing above
    BACK = -1.35                                                        # the back of the recess
    # the platform and the steps up to the door
    for u0, u1 in ((-13.0, -3.6), (3.6, 13.0)):
        blk(bm, u0, u1, BACK, 2.6, 0.0, 0.75)
        blk(bm, u0 + 0.2, u1 - 0.2, BACK, 2.4, 0.75, 1.15)
    for i in range(7):
        blk(bm, -3.6, 3.6, -3.7, 2.7 - 0.3 * i, 0.15 * i, 0.15 * (i + 1))
    # the lower order: six columns, the middle four carry the porch
    CU = (-11.05, -6.75, -2.9, 2.9, 6.75, 11.05)
    for i, u in enumerate(CU):
        column(bm, u, 1.15 if 0 < i < 5 else 0.75, 1.1, 15.5, 0.8, i)
    for s in (-1, 1):
        # the side bays: a wall with the worn horsemen (Castor and Pollux) between columns
        u0, u1 = sorted((s * 5.9, s * 11.9))
        blk(bm, u0, u1, BACK, -0.15, 1.1, 15.5)
        c = s * 8.9
        blk(bm, c - 1.45, c + 1.45, -0.15, 0.4, 3.9, 4.2)
        blk(bm, c - 1.25, c + 1.25, -0.15, 0.22, 3.1, 3.9)
        lump(bm, c - s * 0.35, 0.05, 6.6, 0.95, 0.55, 1.15, 5 + s, n=12, k=8)                  # horse
        lump(bm, c + s * 0.15, 0.15, 7.9, 0.45, 0.4, 0.75, 15 + s)                            # neck and head
        lump(bm, c + s * 0.6, 0.0, 6.9, 0.5, 0.4, 1.6, 25 + s)                                # the man beside it
        lump(bm, c + s * 0.62, 0.05, 8.7, 0.25, 0.25, 0.35, 35 + s, rough=0.2)
        for k, (du, dz, a_, b_) in enumerate(((-0.9, 6.9, 0.3, 0.35), (0.35, 7.5, 0.22, 0.6), (-0.15, 8.4, 0.18, 0.3), (0.95, 7.6, 0.2, 0.55), (-0.55, 5.8, 0.16, 0.6), (1.0, 5.6, 0.18, 0.9))):
            lump(bm, c + s * du, 0.1, dz, a_, 0.28, b_, 200 + k * 3 + s, n=7, k=5, rough=0.7)
        for du in (-0.75, -0.1, 0.55):
            lump(bm, c + du, 0.0, 4.9, 0.14, 0.18, 0.85, 45 + int(du * 10) + s)
        # the portico's side walls, each with a framed door into a side room
        u0, u1 = sorted((s * 5.4, s * 5.9))
        blk(bm, u0, u1, -3.9, BACK, 0.0, 15.5)
        a = s * 5.4
        blk(bm, *sorted((a, a - s * 0.05)), -3.3, -1.6, 1.1, 6.4, DARK)
        for o0, o1, z0, z1 in ((-3.6, -3.3, 1.1, 6.4), (-1.6, -1.35, 1.1, 6.4), (-3.75, -1.2, 6.4, 7.0)):
            blk(bm, *sorted((a, a - s * 0.25)), o0, o1, z0, z1)
        lump(bm, a - s * 0.1, -2.45, 7.9, 0.2, 1.1, 0.75, 55 + s)
        column(bm, s * 4.8, -3.08, 1.1, 14.2, 0.42, 60 + s)                                   # pilaster behind
    # the portico's back wall and the great door
    blk(bm, -5.4, -1.95, -4.2, -3.7, 0.0, 15.5, SHADE)
    blk(bm, 1.95, 5.4, -4.2, -3.7, 0.0, 15.5, SHADE)
    blk(bm, -1.95, 1.95, -4.2, -3.7, 10.5, 15.5, SHADE)
    blk(bm, -5.4, 5.4, -3.9, BACK, 15.2, 15.46, SHADE)                                           # ceiling
    for s in (-1, 1):
        blk(bm, *sorted((s * 1.7, s * 2.55)), -3.75, -3.4, 1.05, 10.3)
        blk(bm, *sorted((s * 1.7, s * 2.05)), -3.45, -3.28, 1.05, 10.3)
        blk(bm, *sorted((s * 1.7, s * 1.95)), -6.6, -3.7, 0.9, 10.5, SHADE)
    for o, w, z0, z1 in ((-3.4, 2.65, 10.3, 10.75), (-3.45, 2.5, 10.75, 11.35), (-3.25, 2.75, 11.35, 11.6), (-3.1, 2.95, 11.6, 11.85)):
        blk(bm, -w, w, -3.75, o, z0, z1)
    dentils(bm, -2.6, 2.6, -3.35, 11.12, 0.14, 0.3)
    blk(bm, -1.7, 1.7, -6.8, -6.6, 0.9, 10.5, DARK)
    for s_ in (-1, 1):
        blk(bm, *sorted((s_ * 1.66, s_ * 1.7)), -6.6, -3.75, 0.9, 10.3, DARK)
    blk(bm, -1.7, 1.7, -6.6, -4.2, 0.9, 1.05, DARK)
    blk(bm, -1.7, 1.7, -6.6, -4.2, 10.3, 10.5, DARK)
    blk(bm, -0.5, 0.5, -3.72, -3.68, 12.6, 13.4, DARK)
    # the lower entablature: ends over the outer columns, then the porch standing forward
    entablature(bm, -12.35, -7.7, 1.35, 15.5, 16.25, 17.55, 18.6, BACK, 3)
    entablature(bm, 7.7, 12.35, 1.35, 15.5, 16.25, 17.55, 18.6, BACK, 4)
    entablature(bm, -7.6, 7.6, 1.8, 15.5, 16.25, 17.55, 18.6, BACK, 5)
    # the pediment over the middle four
    poly(bm, [(-8.2, 18.6), (8.2, 18.6), (0.0, 21.15)], BACK, 1.75)
    raking(bm, (-8.45, 19.0), (0.0, 21.65), BACK, 2.55, 0.6)
    raking(bm, (0.0, 21.65), (8.45, 19.0), BACK, 2.55, 0.6)
    lump(bm, 0.0, 1.8, 19.75, 0.55, 0.25, 0.95, 71)
    for i in range(1, 11):
        k = i / 11.0
        for s in (-1, 1):
            lump(bm, s * (0.5 + 5.6 * k), 1.75, 19.1 + (1 - k) * 0.55 * rnd.uniform(0.4, 1.0), 0.36, 0.14, 0.18 + 0.3 * (1 - k), 300 + i * s, STONE)
    for s in (-1, 1):                                                                            # the ornaments and beasts on its ends
        for i in range(5):
            lump(bm, s * (8.3 + 0.22 * i), 2.0, 19.35 + 0.1 * math.sin(i * 0.8), 0.2, 0.18, 0.42 - 0.05 * i, 80 + i, STONE)
        lump(bm, s * 11.5, 1.2, 19.15, 0.85, 0.55, 0.55, 90 + s)
        lump(bm, s * 11.0, 1.35, 19.7, 0.4, 0.4, 0.45, 92 + s)
    # the attic
    blk(bm, -12.15, 12.15, BACK, 0.55, 18.6, 21.25)
    blk(bm, -12.35, 12.35, BACK, 0.85, 21.25, 21.55)
    blk(bm, -12.45, 12.45, BACK, 0.98, 21.55, 21.85)
    for i in range(40):
        u = -11.7 + i * 0.6
        lump(bm, u, 0.58, 20.85, 0.16, 0.07, 0.16, 400 + i, STONE, 8, 4, 0.2)
    blk(bm, -1.0, 1.0, 0.4, 2.0, 21.4, 22.0)
    for i in range(7):
        lump(bm, -0.9 + 0.3 * i, 2.0, 22.25, 0.2, 0.2, 0.3 + 0.18 * (3 - abs(i - 3)) / 3, 95 + i, STONE)
    # the upper order: two pavilions under the halves of a broken pediment
    Z0, ZA = 21.85, 31.4
    for s in (-1, 1):
        u0, u1 = sorted((s * 5.75, s * 11.45))
        blk(bm, u0, u1, BACK, -0.35, Z0, ZA)
        for j, u in enumerate((6.5, 10.7)):
            column(bm, s * u, 0.35, Z0, ZA, 0.52, 100 + j + s)
        c = s * 8.6
        blk(bm, c - 1.15, c + 1.15, -0.35, 0.3, Z0, 23.5)
        blk(bm, c - 1.3, c + 1.3, -0.35, 0.45, 23.5, 23.85)
        lump(bm, c, -0.2, 26.3, 0.5, 0.45, 1.15, 110 + s, rough=0.2)                            # a dancing Amazon
        lump(bm, c, -0.15, 27.7, 0.3, 0.3, 0.38, 112 + s)
        for du, dz, a, b in ((-1.08, 26.5, 0.42, 0.2), (1.08, 26.4, 0.42, 0.2), (-0.35, 24.9, 0.22, 0.75), (0.4, 24.8, 0.22, 0.7)):
            lump(bm, c + du, -0.25, dz, a, 0.25, b, 120 + int(du * 10) + s, rough=0.15 if a > b else 0.5)
        blk(bm, c - 0.8, c + 0.8, -0.35, -0.05, 28.35, 28.65, RELIEF)
        entablature(bm, *sorted((s * 5.75, s * 11.5)), 0.75, ZA, 32.15, 33.05, 34.35, BACK, 7 + s)
        # half a pediment: low at the outer corner, high toward the middle
        poly(bm, [(s * 11.6, 34.35), (s * 5.7, 34.35), (s * 5.7, 36.75)], BACK, 0.7)
        raking(bm, (s * 12.05, 34.85), (s * 5.4, 37.55), BACK, 1.5, 0.65)
        blk(bm, *sorted((s * 5.3, s * 5.75)), BACK, 1.2, 34.35, 36.9)
        # what is left of the eagles and vases on the corners
        blk(bm, *sorted((s * 5.4, s * 6.9)), -0.5, 1.2, 37.0, 37.7)
        lump(bm, s * 6.1, 0.5, 38.25, 0.75, 0.6, 0.65, 130 + s)
        lump(bm, s * 6.0, 0.9, 38.75, 0.32, 0.3, 0.3, 132 + s, rough=0.2)
        blk(bm, *sorted((s * 11.0, s * 12.2)), -0.5, 1.1, 34.7, 35.2)
        lump(bm, s * 11.6, 0.5, 35.7, 0.7, 0.55, 0.6, 134 + s)
        # the living rock left standing above each pavilion
        blk(bm2, *sorted((s * 6.6, s * 11.0)), BACK - 0.1, -0.45, 34.4, 43.4)
        notches(bm2, s * 13.0, BACK, 9.0, 31.5, 17 + s)
    # the wall behind the tholos, with its slim half columns and winged figures
    blk(bm, -5.75, 5.75, BACK - 0.8, -0.9, Z0, ZA)
    for s in (-1, 1):
        for j, (u, o) in enumerate(((5.55, -0.4), (4.95, -0.42))):
            column(bm, s * u, o, Z0, 30.4, 0.34, 140 + j + s)
        lump(bm, s * 4.05, -0.85, 24.6, 0.45, 0.2, 1.25, 150 + s)
        lump(bm, s * 4.05, -0.85, 26.1, 0.22, 0.2, 0.28, 152 + s)
        for d in (-1, 1):
            lump(bm, s * 4.05 + d * 0.74, -0.85, 25.6, 0.22, 0.2, 0.75, 154 + s + d)
    entablature(bm, -5.75, 5.75, -0.75, 30.4, 30.9, 31.5, 32.4, BACK, 9)
    # the tholos: a round drum on six columns, a tent roof, the urn
    OC, Y = -1.1, 1.1
    lathe(bm, [(2.05, Z0), (2.05, ZA)], 0, Y, 24, STONE, a0=180.0, a1=360.0)
    for a in (-33, 33, -80, 80, -128, 128):
        column(bm, 3.0 * math.sin(math.radians(a)), OC + 3.0 * math.cos(math.radians(a)), Z0, ZA, 0.5, 160 + a)
    blk(bm, -0.95, 0.95, 0.55, 1.45, Z0, 23.5)
    blk(bm, -1.1, 1.1, 0.55, 1.6, 23.5, 23.85)
    lump(bm, 0.0, 1.05, 25.6, 0.52, 0.35, 1.45, 170)                                            # the goddess on the front
    lump(bm, 0.0, 1.1, 27.4, 0.28, 0.28, 0.35, 171, rough=0.2)
    lump(bm, -0.55, 1.05, 26.0, 0.2, 0.2, 0.75, 172)
    lathe(bm, [(2.2, ZA), (3.45, ZA), (3.48, 31.75), (3.58, 31.8), (3.58, 32.15), (3.4, 32.2), (3.4, 33.05), (3.55, 33.1), (3.55, 33.35),
               (3.9, 33.6), (3.92, 33.9), (4.08, 34.0), (4.08, 34.3), (3.6, 34.35)], 0, Y, 64, STONE, False)
    for i in range(52):
        a = 2 * math.pi * i / 52
        cx, cy = math.cos(a), math.sin(a)
        prism(bm, (cx * 3.5, Y + cy * 3.5, 33.47), (cx * 3.82, Y + cy * 3.82, 33.47), 0.11, n=4, mat=STONE, smooth=False, cap=True)
        if i % 2 == 0:
            lump(bm, cx * 3.45, -Y - cy * 3.45, 32.62, 0.16, 0.16, 0.24, 500 + i, STONE, 6, 4, 0.4)
            lathe(bm, [(0.16, 34.3), (0.2, 34.5), (0.02, 34.85)], cx * 3.9, Y + cy * 3.9, 6, STONE)
    lathe(bm, [(3.6, 34.35), (2.7, 34.6), (1.9, 34.95), (1.3, 35.35), (1.0, 35.75)], 0, Y, 64, STONE)
    lathe(bm, [(1.0, 35.75), (0.72, 35.9), (0.66, 36.35), (0.95, 36.75), (1.35, 37.15), (1.38, 37.35), (0.5, 37.4)], 0, Y, 24, STONE)
    for i in range(10):
        a = 2 * math.pi * i / 10
        lump(bm, 0.95 * math.cos(a), -Y - 0.95 * math.sin(a), 36.8, 0.22, 0.22, 0.4, 600 + i, STONE, 6, 4, 0.3)
    lathe(bm, [(0.35, 37.35), (0.6, 37.55), (0.86, 37.95), (0.84, 38.2), (0.5, 38.5), (0.32, 38.62), (0.42, 38.75), (0.3, 38.95), (0.03, H)], 0, Y, 20, RELIEF)
    # the low wall in front, over the excavated lower floor, and its rope posts
    for i in range(28):
        u = -13.5 + i * 1.0
        if abs(u + 0.5) > 3.4:
            blk(bm, u + 0.02, u + 0.98, 4.6, 5.15, 0.0, 0.5 + 0.06 * rnd.random())
    for i in range(15):
        u = -14 + i * 2.0
        prism(bm, P(u, 6.4, 0.0), P(u, 6.4, 0.95), 0.04, n=5, mat=DARK, cap=True)
        if i < 14:
            pf.beam(bm, P(u, 6.4, 0.9), P(u + 2.0, 6.4, 0.9), 0.035, mat=DARK)
    for s_ in (-1, 1):                       # the recess's side walls, dressed flat and sharp as the masons left them
        loft(bm2, [[P(s_ * (13.22 + 0.22 * o_), o_, z) for o_, z in ((BACK, z0), (2.4, z0))] + [P(s_ * (13.8 + 0.22 * o_), o_, z) for o_, z in ((2.4, z0), (BACK, z0))]
                   for z0 in (0.0, 15.0, 30.0, 43.3)], 5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = done("petra_rock_left", bm2, mats, bearing=C.BEAR + 180.0)
    o["pf_fx"] = 1
    us = [v.co.x for v in bm.verts if 15.5 < v.co.z < 18.5]            # the lower entablature spans the facade (local x = u)
    MEASURES["facade_width"] = max(us) - min(us)
    return done("treasury", bm, mats, bearing=C.BEAR + 180.0)


def mesh_np(name, v, q, mats, mi, smooth):
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], q.tolist())
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", mi.astype(np.int32))
    me.polygons.foreach_set("use_smooth", smooth.astype(bool))
    me.update()
    o = bpy.data.objects.new(name, me)
    pf.link_obj(o)
    o["pf_fx"] = 1                       # the cliff is not part of the facade's measures
    return o


def cliffs(mats):
    NEAR = (-46.0, 56.0, -46.0, 58.0)
    SLOT = (56.0, 84.0, 4.0, 56.0)          # the last bend of the Siq, seen from close: its own finer mesh
    for name, box_, step, zstep, drop in (
            ("cliff_near", NEAR, 0.62, 0.66, None),
            ("cliff_slot", SLOT, 0.66, 0.7, None),
            ("cliff_far", (-250.0, 425.0, -175.0, 225.0), 1.9, 1.7,
             lambda x, y: ((x > NEAR[0] + 1.2) & (x < NEAR[1] - 1.2) & (y > NEAR[2] + 1.2) & (y < NEAR[3] - 1.2))
             | ((x > SLOT[0] - 0.7) & (x < SLOT[1] - 1.2) & (y > SLOT[2] + 1.2) & (y < SLOT[3] - 1.2)))):
        xs = np.arange(box_[0], box_[1] + step, step)
        ys = np.arange(box_[2], box_[3] + step, step)
        zs = np.arange(-1.6, 118.0, zstep)
        if name == "cliff_far":                    # in slabs, to keep memory low on a shared machine
            f = np.concatenate([rock.field(xs[i:i + 80], ys, zs) for i in range(0, len(xs), 80)])
        else:
            f = rock.field(xs, ys, zs)
        v, q = rock.nets(xs, ys, zs, f, drop)
        # a clean cut round the recess: pull the stepped edge of the grid onto the masons' line
        u = v[:, 0] * C.R[0] + v[:, 1] * C.R[1]
        o = v[:, 0] * C.N[0] + v[:, 1] * C.N[1]
        half = 13.3 + np.clip(o, 0.0, 8.0) * 0.22
        wob = 0.14 * (C.noise(v[:, 2] * 0.35, np.sign(u) * 3.0, 0.0, 31) - 0.5)
        side = (o > -1.4) & (o < 7.0) & (v[:, 2] < 43.4) & (np.abs(np.abs(u) - half) < 0.7)
        du = np.where(side, np.sign(u) * (half + wob) - u, 0.0)
        v[:, 0] += du * C.R[0]
        v[:, 1] += du * C.R[1]
        head = (o > -1.4) & (o < 7.0) & (np.abs(u) < half + 0.1) & (np.abs(v[:, 2] - 43.2) < 0.75)
        v[head, 2] = 43.2 + 0.25 * np.maximum(o[head], 0.0)
        c = v[q].mean(1)
        u = c[:, 0] * C.R[0] + c[:, 1] * C.R[1]
        o = c[:, 0] * C.N[0] + c[:, 1] * C.N[1]
        cut = (np.abs(u) < 13.5 + np.clip(o, 0, 8) * 0.22) & (o > -1.9) & (o < 7.0) & (c[:, 2] < 43.7 + 0.25 * np.maximum(o, 0.0))
        mesh_np("petra_" + name, v, q, mats, cut.astype(int), ~cut)
        pf.log("petra: %s %d faces" % (name, len(q)))


def camels():
    """A few camels waiting in the court (models: Poly by Google, CC-BY 3.0), each with a woven saddle cloth."""
    import bpy, pf_life
    red = mat("petra_saddle_red", (0.35, 0.02, 0.015), 0.9)
    blue = mat("petra_saddle_blue", (0.04, 0.07, 0.2), 0.9)
    coats = [mat("petra_camel_tan", (0.42, 0.24, 0.11), 0.95), mat("petra_camel_brown", (0.24, 0.12, 0.055), 0.95)]
    coll = bpy.context.scene.collection
    here = os.path.dirname(os.path.abspath(__file__))
    for i, (kind, u, o, face) in enumerate((("a", 9.5, 15.0, 160.0), ("b", 12.5, 17.5, 200.0), ("a", -11.0, 20.0, 20.0))):
        ob = pf_life.load_model(os.path.join(here, "assets", "models", "camel_%s.glb" % kind), "camel%d" % i, coll, 90.0, length=2.9)
        if ob is None:
            continue
        x, y = C.W(u, o)
        a = math.radians(90.0 - face)
        ob.data.materials.clear()
        ob.data.materials.append(coats[i % 2])
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
        co = [v.co.copy() for v in ob.data.vertices]
        ob.location, ob.rotation_euler = (x, y, 0.0), (0, 0, a)
        ob["pf_fx"] = 1
        bm = bmesh.new()
        rows = []
        for dx in (-0.42, -0.21, 0.0, 0.21):
            near = [v for v in co if abs(v.x - dx) < 0.22]
            top = max(v.z for v in near)
            half = min(0.4, max([abs(v.y) for v in near if v.z > top - 0.5] or [0.25]))
            rows.append([bm.verts.new((dx, py, pz)) for py, pz in ((-half - 0.04, top - 0.48), (-half * 0.8, top - 0.16), (0.0, top + 0.05), (half * 0.8, top - 0.16), (half + 0.04, top - 0.48))])
        for A, B in zip(rows, rows[1:]):
            for j in range(4):
                bm.faces.new((A[j], B[j], B[j + 1], A[j + 1])).material_index = 0 if j in (1, 2) else 1
        c = pf.mesh_obj("camel_cloth%d" % i, bm, [red, blue])
        c.location, c.rotation_euler = (x, y, 0.0), (0, 0, a)
        c["pf_fx"] = 1


def candles():
    """Petra by Night: rows of candles in paper bags on the sand of the court. By day the bags are the colour of the sand."""
    bm = bmesh.new()
    glow = mat("petra_candle_bag", (0.34, 0.19, 0.11), 0.95, glow=(1.0, 0.33, 0.045), k=4.0)
    r = random.Random(3)
    for row, o in enumerate((7.6, 9.4, 11.2, 13.0, 23.0, 25.0, 27.0)):
        for i in range(30):
            u = -14.5 + i * 1.0 + r.uniform(-0.2, 0.2)
            x, y = C.W(u, o + r.uniform(-0.25, 0.25))
            lathe(bm, [(0.07, 0.0), (0.09, 0.2), (0.02, 0.21)], x, y, 6, 0, False)
    for u, o in ((-9, 10), (0, 10), (9, 10), (-7, 25), (7, 25)):
        pf.glow(*C.W(u, o), 1.2, height=1.2, k=0.8)
    c = pf.mesh_obj("candles", bm, [glow])
    c["pf_fx"] = 1


def people(mp):
    for u, o, f in ((-6, 12, 70), (-5, 12.6, 250), (3, 9, 250), (7, 17, 240), (8, 17.8, 60), (-12, 20, 120), (1, 25, 250), (2.2, 25.4, 250)):
        x, y = C.W(u, o)
        pf.stand(x, y, 0.0, f)
    x, y = C.W(0, 16)
    pf.walk([(*C.W(-14, 14), 0.0), (*C.W(-2, 20), 0.0), (*C.W(12, 15), 0.0)], people=8, width=4.0)
    pf.walk([(x_, y_, float(C.floor_z(x_, y_))) for x_, y_ in C.SIQ[:12]], people=12, width=1.6)


def build(mp):
    rockm = pf.rock_mat("petra_rock", (0.62, 0.215, 0.085), (0.36, 0.088, 0.052), strata=1.0, stains=0.5, scale=0.7)
    carved = mat("petra_carved", (0.77, 0.255, 0.13), 0.9)
    stone = mat("petra_facade", (0.86, 0.295, 0.15), 0.88)
    shade = mat("petra_shade", (0.48, 0.14, 0.062), 0.92)
    dark = mat("petra_dark", (0.025, 0.014, 0.01), 0.95)
    relief = mat("petra_relief", (0.75, 0.24, 0.125), 0.92)
    light = mat("petra_light", (0.7, 0.4, 0.26), 0.9)
    facade([stone, shade, dark, relief, light, carved])
    cliffs([rockm, carved])
    camels()
    candles()
    people(mp)
    return {"height": H, "measures": MEASURES}
