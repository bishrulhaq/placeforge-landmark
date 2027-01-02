"""Fushimi Inari Taisha, Kyoto: the Romon gate with the big torii (prefix fi_), the shrine halls (fh_), lanterns and
foxes (fs_), the torii paths (ft_) and the forest along them. Measures come from the map and from the photos in refs/;
only the Romon's plan and the path lines are surveyed (OpenStreetMap), heights are estimates (see RESEARCH.md).
"""
import math, os, random, sys
import bmesh, bpy
from mathutils import Vector as V, Matrix
import pf_core as pf
import pf_look as look

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import mat, prism, loft, rect, lathe, done
import routes as R
import torii as T
from torii import box                                     # box(bm, x0, y0, z0, x1, y1, z1, mat)

KEEP_OUT = []
MEASURES = {}
M = {}
ZS = {}
rnd = random.Random(1589)


def gz(x, y):
    return pf.gz(x, y) if pf.TERRAIN else 0.0


def materials():
    warm = (1.0, 0.62, 0.30)
    M.update(
        ver=mat("fi_vermilion", (0.74, 0.055, 0.002), 0.55, 0.0, (1.0, 0.15, 0.01), 0.09),
        red=mat("fi_vermdeep", (0.52, 0.045, 0.010), 0.6, 0.0, (1.0, 0.2, 0.04), 0.07),
        blk=mat("fi_black", (0.012, 0.012, 0.014), 0.4),
        white=mat("fi_white", (0.80, 0.77, 0.70), 0.9, 0.0, warm, 0.08),
        bark=mat("fi_bark", (0.060, 0.034, 0.022), 0.95),
        bark2=mat("fi_bark_b", (0.082, 0.047, 0.030), 0.95),
        green=mat("fi_greenslat", (0.015, 0.16, 0.085), 0.6),
        copper=mat("fh_copper", (0.12, 0.27, 0.21), 0.55, 0.15),
        copper2=mat("fh_copper_b", (0.085, 0.20, 0.16), 0.55, 0.15),
        gold=mat("fi_gold", (0.80, 0.50, 0.08), 0.35, 0.5, (1.0, 0.7, 0.2), 0.12),
        dark=mat("fi_shadow", (0.030, 0.020, 0.015), 0.9),
        lamp=mat("fs_lamp", (0.75, 0.62, 0.40), 0.6, 0.0, warm, 2.2),
        stone=mat("fs_stone", (0.30, 0.29, 0.26), 0.95),
        stone2=mat("fs_stone_pale", (0.46, 0.44, 0.40), 0.9),
        moss=mat("fs_stone_moss", (0.16, 0.19, 0.11), 0.95),
        bronze=mat("fs_bronze", (0.085, 0.14, 0.12), 0.45, 0.5),
        bib=mat("fs_bib", (0.62, 0.012, 0.008), 0.8),
        sunlit=mat("ft_sunstripe", (0.95, 0.80, 0.52), 0.9, 0.0, (1.0, 0.8, 0.45), 0.16),
        pave=mat("fs_pave", (0.37, 0.355, 0.33), 0.92),
        pave2=mat("fs_pave_b", (0.305, 0.295, 0.275), 0.92),
        gravel=mat("fs_gravel", (0.105, 0.10, 0.092), 1.0),
        tile=mat("fh_tile", (0.070, 0.075, 0.082), 0.6),
        curtain=mat("fi_curtain", (0.82, 0.80, 0.73), 0.9, 0.0, warm, 0.2),
        blue=mat("fi_plaque", (0.012, 0.030, 0.11), 0.5),
        wood=mat("fh_wood", (0.23, 0.12, 0.055), 0.8),
    )


# ------------------------------------------------------------------ roofs (a curved East Asian hall roof)
def roof(bm, w, d, z0, z1, ridge, mats, lift=0.6, gable=0.52, n=14, m=8, soffit=True, skirt=True):
    """w x d at the eaves, ridge length `ridge`; hipped below `gable`, vertical gables above (irimoya).
    mats: (bark a, bark b, gable, edge). Local axes, ridge along x."""
    ba, bb, gab, edge = mats
    W, D, G = w / 2, d / 2, ridge / 2

    def level(t):
        hx = W - (W - G) * min(t / gable, 1.0) if gable else G
        hy = D * (1 - t) + 0.16
        z = z0 + (z1 - z0) * (t ** 1.28)
        return hx, hy, z

    def ring(t, dz=0.0, grow=0.0):
        hx, hy, z = level(t)
        hx, hy = hx + grow, hy + grow
        c = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
        out = []
        for k, cnt in zip(range(4), (n, m, n, m)):
            (x0, y0), (x1, y1) = c[k], c[(k + 1) % 4]
            for i in range(cnt):
                u = i / cnt
                up = lift * abs(2 * u - 1) ** 3.2 * (1 - t) ** 2.2
                out.append(V((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z + up + dz)))
        return out

    ts = [0.0, 0.07, 0.15, 0.25, 0.37, gable or 0.5, 0.62, 0.74, 0.87, 1.0]
    ts = sorted(set(ts))
    R_ = [[bm.verts.new(p) for p in ring(t)] for t in ts]
    N = len(R_[0])
    for k, (A, B) in enumerate(zip(R_, R_[1:])):
        for i in range(N):
            j = (i + 1) % N
            f = bm.faces.new((A[i], A[j], B[j], B[i]))
            end = n <= i < n + m or 2 * n + m <= i
            f.material_index = gab if (end and gable and ts[k] >= gable - 1e-6) else (ba if k % 2 == 0 else bb)
            f.smooth = False
    bm.faces.new(R_[-1]).material_index = bb
    # the thick eave and its underside
    low = [bm.verts.new(p) for p in ring(0.0, -0.36)]
    for i in range(N):
        j = (i + 1) % N
        bm.faces.new((low[i], low[j], R_[0][j], R_[0][i])).material_index = edge
    if soffit:
        inner = [bm.verts.new(p) for p in ring(0.22, -0.55, -0.1)]
        for i in range(N):
            j = (i + 1) % N
            bm.faces.new((inner[i], inner[j], low[j], low[i])).material_index = gab
        bm.faces.new(inner[::-1]).material_index = gab


def rafters(bm, w, d, z, lift, mats, step=0.42, out=1.7, tip=True):
    """The rows of rafter ends under the eaves, each with a gilt cap."""
    ver, gold = mats
    for side, half_along, half_out in ((0, w / 2, d / 2), (1, w / 2, d / 2), (2, d / 2, w / 2), (3, d / 2, w / 2)):
        k = int((2 * half_along - 0.4) / step)
        for i in range(k + 1):
            u = -half_along + 0.2 + i * step
            up = lift * abs(u / half_along) ** 3.2 - 0.47
            e, s = half_out - 0.12, half_out - out
            for a, b, r, mm in ((s, e, 0.065, ver),) + (((e, e + 0.05, 0.075, gold),) if tip else ()):
                p0, p1 = (u, -a), (u, -b)
                if side == 1:
                    p0, p1 = (u, a), (u, b)
                elif side == 2:
                    p0, p1 = (a, u), (b, u)
                elif side == 3:
                    p0, p1 = (-a, u), (-b, u)
                prism(bm, (p0[0], p0[1], z + up + 0.05), (p1[0], p1[1], z + up), r, n=4, mat=mm, smooth=False, cap=True, turn=0.785)


def ridge_beam(bm, ridge, z, blk, gold):
    box(bm, -ridge / 2 - 0.25, -0.26, z - 0.1, ridge / 2 + 0.25, 0.26, z + 0.45, blk)
    for s in (-1, 1):
        box(bm, s * (ridge / 2 + 0.1) - 0.22, -0.36, z - 0.15, s * (ridge / 2 + 0.1) + 0.22, 0.36, z + 0.85, blk)
    k = max(2, int(ridge / 1.5))
    for i in range(k + 1):
        x = -ridge / 2 + i * ridge / k
        for s in (-1, 1):
            box(bm, x - 0.11, s * 0.262, z + 0.08, x + 0.11, s * 0.285, z + 0.3, gold)


def bracket(bm, x, y, z, ox, oy, ver, gold, s=1.0):
    """A stepped bracket set on a column top, reaching out in (ox, oy)."""
    for i, (w, h, reach) in enumerate(((0.62, 0.22, 0.0), (1.05, 0.2, 0.34), (1.45, 0.2, 0.68))):
        zz = z + i * 0.27 * s
        cx, cy = x + ox * reach * s, y + oy * reach * s
        lx, ly = (w * s, 0.28 * s) if abs(oy) > abs(ox) else (0.28 * s, w * s)
        box(bm, cx - lx / 2, cy - ly / 2, zz, cx + lx / 2, cy + ly / 2, zz + h * s, ver)
        if i:
            ax, ay = x + ox * (reach + 0.34) * s, y + oy * (reach + 0.34) * s
            prism(bm, (x, y, zz + 0.05), (ax, ay, zz + 0.05), 0.09 * s, n=4, mat=ver, cap=True, turn=0.785, smooth=False)
            prism(bm, (ax, ay, zz + 0.05), (ax + ox * 0.06, ay + oy * 0.06, zz + 0.05), 0.095 * s, n=4, mat=gold, cap=True, turn=0.785, smooth=False)


def balustrade(bm, w, d, z, ver, gold, h=0.85, step=0.9, gap=None):
    for sx, sy, L in ((1, 0, w), (0, 1, d)):
        for s in (-1, 1):
            k = max(1, int(L / step))
            for i in range(k + 1):
                u = -L / 2 + i * L / k
                x, y = (u, s * d / 2) if sx else (s * w / 2, u)
                if gap and sx and abs(u) < gap and s < 0:
                    continue
                box(bm, x - 0.055, y - 0.055, z, x + 0.055, y + 0.055, z + h, ver)
                if i in (0, k):
                    lathe(bm, [(0.07, z + h), (0.11, z + h + 0.08), (0.04, z + h + 0.2)], x, y, 8, gold)
            for zz, t in ((h * 0.95, 0.07), (h * 0.55, 0.045), (h * 0.18, 0.06)):
                a = (-L / 2 - 0.25, s * d / 2, z + zz) if sx else (s * w / 2, -L / 2 - 0.25, z + zz)
                b = (L / 2 + 0.25, s * d / 2, z + zz) if sx else (s * w / 2, L / 2 + 0.25, z + zz)
                if gap and sx and s < 0:
                    prism(bm, a, (-gap, a[1], a[2]), t, n=4, mat=ver, cap=True, turn=0.785, smooth=False)
                    prism(bm, (gap, a[1], a[2]), b, t, n=4, mat=ver, cap=True, turn=0.785, smooth=False)
                else:
                    prism(bm, a, b, t, n=4, mat=ver, cap=True, turn=0.785, smooth=False)


def disc(bm, x, y, z, r, m, n=16):
    """A flat round crest facing -y."""
    f = bm.faces.new([bm.verts.new((x + r * math.cos(-2 * math.pi * i / n), y, z + r * math.sin(2 * math.pi * i / n))) for i in range(n)][::-1])
    f.material_index = m


# ------------------------------------------------------------------ the Romon (1589): three bays, two storeys, cypress bark
ROMON_AT, ROMON_BEARING = (-1.7, -1.0), 86.0      # centre of the mapped footprint (way 105449733); the front faces west


def to_world(at, bearing, x, y):
    a = -math.radians(bearing)
    return at[0] + x * math.cos(a) - y * math.sin(a), at[1] + x * math.sin(a) + y * math.cos(a)


def romon(z):
    mats = [M["ver"], M["white"], M["blk"], M["gold"], M["green"], M["dark"], M["bark"], M["bark2"], M["curtain"], M["blue"], M["stone2"], M["red"]]
    VER, WHT, BLK, GOLD, GRN, DRK, BARK, BARK2, CUR, BLUE, STONE, RED = range(12)
    b = bmesh.new()
    box(b, -7.4, -4.4, -2.2, 7.4, 4.4, 0.02, STONE)                              # stone platform
    box(b, -7.55, -4.55, -0.16, 7.55, 4.55, 0.0, STONE)
    X, Y = (-5.25, -2.05, 2.05, 5.25), (-2.7, 0.0, 2.7)
    for x in X:
        for y in Y:
            prism(b, (x, y, 0), (x, y, 4.9), 0.30, 0.28, 14, VER)
            prism(b, (x, y, 0), (x, y, 0.55), 0.355, 0.35, 14, BLK, cap=True)
    for zz, h in ((2.25, 0.24), (3.75, 0.26), (4.55, 0.34)):                      # tie beams round the lower storey
        for y in Y:
            for x0, x1 in zip(X, X[1:]):
                if not (zz < 3 and abs(x0 + x1) < 1):
                    box(b, x0, y - 0.11, zz, x1, y + 0.11, zz + h, VER)
        for x in (X[0], X[-1]):
            box(b, x - 0.11, Y[0], zz, x + 0.11, Y[-1], zz + h, VER)
    for y in (Y[0], Y[-1]):                                                       # white boards above the beams
        box(b, X[0], y - 0.05, 3.99, X[-1], y + 0.05, 4.55, WHT)
        for i in range(13):
            x = X[0] + i * (X[-1] - X[0]) / 12
            box(b, x - 0.09, y - 0.075, 3.99, x + 0.09, y + 0.075, 4.55, VER)
    for x in (X[0], X[-1]):
        box(b, x - 0.05, Y[0], 2.49, x + 0.05, Y[-1], 4.55, WHT)
        box(b, x - 0.04, Y[0], 0.4, x + 0.04, Y[-1], 2.25, GRN)
    for s in (-1, 1):                                                             # side bays: green lattice, a dark alcove, reed blind
        x0, x1 = (X[0] + 0.3, X[1] - 0.3) if s < 0 else (X[2] + 0.3, X[3] - 0.3)
        box(b, x0, 0.0, 0.0, x1, 0.1, 3.75, DRK)
        box(b, x0, Y[0] - 0.08, 0.0, x1, Y[0] + 0.08, 0.28, VER)
        box(b, x0, Y[0] - 0.08, 1.38, x1, Y[0] + 0.08, 1.6, VER)
        for i in range(13):
            x = x0 + 0.08 + i * (x1 - x0 - 0.16) / 12
            box(b, x - 0.05, Y[0] - 0.04, 0.28, x + 0.05, Y[0] + 0.04, 1.38, GRN)
        box(b, x0, Y[0] - 0.02, 2.95, x1, Y[0] + 0.02, 3.75, STONE)
        for i in range(8):
            x = x0 + 0.1 + i * (x1 - x0 - 0.2) / 7
            box(b, x - 0.02, Y[0] - 0.035, 2.95, x + 0.02, Y[0] + 0.035, 3.75, BLK)
    box(b, -1.75, -2.78, 2.62, 1.75, -2.74, 3.76, CUR)                            # white curtain with three round crests
    for x in (-1.15, 0.0, 1.15):
        disc(b, x, -2.80, 3.2, 0.34, GOLD)
        disc(b, x, -2.815, 3.2, 0.12, BLK)
    for x in (-1.9, 1.9):                                                         # the open door leaves
        box(b, x - 0.07, -0.1, 0.05, x + 0.07, 1.65, 3.55, RED)
    for x in (X[1], X[2]):                                                        # hanging lanterns on the middle posts
        box(b, x - 0.24, -3.22, 2.75, x + 0.24, -2.98, 3.75, BLK)
        box(b, x - 0.18, -3.26, 2.86, x + 0.18, -3.22, 3.62, WHT)
        box(b, x - 0.32, -3.30, 3.75, x + 0.32, -2.9, 3.88, BLK)
    # lower brackets carry the balcony
    for x in X:
        for y, oy in ((Y[0], -1), (Y[-1], 1)):
            bracket(b, x, y, 4.85, 0, oy, VER, GOLD, 0.95)
    for x, ox in ((X[0], -1), (X[-1], 1)):
        for y in Y:
            bracket(b, x, y, 4.85, ox, 0, VER, GOLD, 0.95)
    for x0, x1 in zip(X, X[1:]):
        for y, oy in ((Y[0], -1), (Y[-1], 1)):
            for i in (1, 2):
                bracket(b, x0 + (x1 - x0) * i / 3, y, 4.95, 0, oy, VER, GOLD, 0.7)
    box(b, -6.35, -3.8, 5.55, 6.35, 3.8, 5.82, VER)
    box(b, -6.4, -3.85, 5.72, 6.4, 3.85, 5.80, GOLD)
    balustrade(b, 12.5, 7.4, 5.82, VER, GOLD, 0.92, 0.95)
    # upper storey
    UX, UY = (-4.9, -1.9, 1.9, 4.9), (-2.35, 2.35)
    box(b, -4.88, -2.33, 5.8, 4.88, 2.33, 8.55, WHT)
    for x in UX:
        for y in UY:
            prism(b, (x, y, 5.8), (x, y, 8.55), 0.25, 0.24, 12, VER)
    for zz, h in ((6.55, 0.2), (7.75, 0.2), (8.4, 0.3)):
        for y in (-2.38, 2.38):
            box(b, -4.9, y - 0.08, zz, 4.9, y + 0.08, zz + h, VER)
        for x in (-4.92, 4.92):
            box(b, x - 0.08, -2.35, zz, x + 0.08, 2.35, zz + h, VER)
    for x in (-3.9, -2.9, 2.9, 3.9, -0.95, 0.95):
        for y in (-2.36, 2.36):
            box(b, x - 0.06, y - 0.06, 5.82, x + 0.06, y + 0.06, 8.4, VER)
    for y in (-2.40, 2.40):
        box(b, -0.9, y - 0.05, 5.82, 0.9, y + 0.05, 7.6, RED)
    for x in UX:
        for y, oy in ((-2.35, -1), (2.35, 1)):
            bracket(b, x, y, 8.6, 0, oy, VER, GOLD, 1.15)
    for x, ox in ((-4.9, -1), (4.9, 1)):
        for y in (-2.35, 0.0, 2.35):
            bracket(b, x, y, 8.6, ox, 0, VER, GOLD, 1.15)
    for x0, x1 in zip(UX, UX[1:]):
        for y, oy in ((-2.35, -1), (2.35, 1)):
            for i in (1, 2):
                bracket(b, x0 + (x1 - x0) * i / 3, y, 8.65, 0, oy, VER, GOLD, 0.95)
    # the name board: blue with a gilt frame, marks only
    box(b, -0.72, -4.28, 6.95, 0.72, -4.10, 9.05, GOLD)
    box(b, -0.55, -4.31, 7.12, 0.55, -4.28, 8.88, BLUE)
    for i in range(5):
        for s in range(3):
            w = rnd.uniform(0.2, 0.5)
            box(b, -w / 2, -4.325, 8.62 - i * 0.33 - s * 0.07, w / 2, -4.31, 8.655 - i * 0.33 - s * 0.07, GOLD)
    b2 = done("fi_romon", b, mats, ROMON_BEARING, ROMON_AT, z)
    # roof
    r = bmesh.new()
    rm = [M["bark"], M["bark2"], M["ver"], M["bark"], M["gold"], M["copper"], M["blk"]]
    roof(r, 17.4, 11.8, 9.85, 13.9, 11.2, (0, 1, 2, 3), lift=0.95, gable=0.50)
    rafters(r, 16.9, 11.3, 9.85, 0.95, (2, 4), 0.40, 2.3)
    rafters(r, 16.0, 10.4, 9.55, 0.6, (2, 4), 0.40, 2.0)
    ridge_beam(r, 11.2, 13.85, 6, 4)
    for sx in (-1, 1):                                                  # slanting main rafters that carry the end eaves
        for u in (-1.8, -1.2, -0.6, 0.0, 0.6, 1.2, 1.8):
            prism(r, (sx * 4.9, u, 9.90), (sx * 7.9, u, 9.10), 0.075, n=4, mat=2, smooth=False, cap=True, turn=0.785)
    # the green copper gutter that follows the eaves, and the gable boards
    for sy in (-1, 1):
        pts = [V((-8.85 + i * 17.7 / 16, sy * 6.08, 9.62 + 0.95 * abs(-1 + i / 8) ** 3.2)) for i in range(17)]
        for a_, b_ in zip(pts, pts[1:]):
            prism(r, a_, b_, 0.075, n=6, mat=5)
    for sx in (-1, 1):
        x = sx * 5.66
        top, z_g = V((x, 0, 13.75)), 11.75
        for sy in (-1, 1):
            foot = V((x, sy * 2.95, z_g))
            prism(r, foot, top, 0.17, n=4, mat=6, cap=True, turn=0.785, smooth=False)
            prism(r, foot + V((sx * 0.02, 0, -0.28)), top + V((sx * 0.02, 0, -0.32)), 0.09, n=4, mat=4, cap=True, turn=0.785, smooth=False)
        box(r, x - 0.1, -0.3, 12.65, x + 0.14, 0.3, 13.25, 4)
    done("fi_roof", r, rm, ROMON_BEARING, ROMON_AT, z)


def corridor(name, at, bearing, length, z, depth=3.6):
    """The open red galleries beside the gate: columns, a low fence, green lattice behind, a bark roof."""
    b = bmesh.new()
    VER, WHT, GRN, BARK, BARK2, STONE, DRK = range(7)
    W = length / 2
    box(b, -W - 0.3, -depth / 2 - 0.3, -2.0, W + 0.3, depth / 2 + 0.3, 0.05, STONE)
    n = max(2, round(length / 2.0))
    for i in range(n + 1):
        x = -W + i * length / n
        for y in (-depth / 2, depth / 2):
            prism(b, (x, y, 0), (x, y, 3.2), 0.16, 0.15, 10, VER)
    for y in (-depth / 2, depth / 2):
        box(b, -W, y - 0.08, 2.55, W, y + 0.08, 2.75, VER)
        box(b, -W, y - 0.1, 3.05, W, y + 0.1, 3.3, VER)
        box(b, -W, y - 0.04, 2.75, W, y + 0.04, 3.05, WHT)
    box(b, -W, depth / 2 - 0.05, 0.9, W, depth / 2 + 0.01, 2.55, DRK)
    for i in range(int(length / 0.28)):
        x = -W + 0.14 + i * 0.28
        box(b, x - 0.045, depth / 2 - 0.08, 0.9, x + 0.045, depth / 2 - 0.02, 2.55, GRN)
    box(b, -W, depth / 2 - 0.08, 0.0, W, depth / 2 + 0.08, 0.9, WHT)
    roof(b, length + 1.4, depth + 2.2, 3.45, 5.15, length + 0.2, (BARK, BARK2, VER, BARK), lift=0.22, gable=0, n=10, m=4)
    done(name, b, [M["ver"], M["white"], M["green"], M["bark"], M["bark2"], M["stone2"], M["dark"]], bearing, at, z)


def hall(name, at, bearing, w, d, z, wall=3.6, floor=1.0, copper=False, open_=False, porch=0.0, fence=True, rh=3.4, eave=1.7, gable=0.5, stairs=True, tile=False):
    """A shrine hall: raised floor, red posts and beams, white walls or open bays, hanging blinds, a curved roof.
    The front is local -y. porch: depth of a karahafu (rounded gable) porch with steps."""
    b = bmesh.new()
    VER, WHT, GRN, RA, RB, STONE, DRK, BLK, GOLD, WOOD, LAMP, CUR = range(12)
    W, D = w / 2, d / 2
    box(b, -W - 0.9, -D - 0.9, -2.0, W + 0.9, D + 0.9, 0.12, STONE)
    box(b, -W - 0.65, -D - 0.65, floor - 0.22, W + 0.65, D + 0.65, floor, VER)
    nx, ny = max(2, round(w / 2.6)), max(2, round(d / 2.8))
    for i in range(nx + 1):
        x = -W + i * w / nx
        for y in (-D, D):
            prism(b, (x, y, 0.1), (x, y, floor + wall), 0.17, 0.16, 10, VER)
    for j in range(1, ny):
        y = -D + j * d / ny
        for x in (-W, W):
            prism(b, (x, y, 0.1), (x, y, floor + wall), 0.17, 0.16, 10, VER)
    top = floor + wall
    for zz, h in ((top - 0.95, 0.16), (top - 0.14, 0.28)):
        for y in (-D, D):
            box(b, -W, y - 0.09, zz, W, y + 0.09, zz + h, VER)
        for x in (-W, W):
            box(b, x - 0.09, -D, zz, x + 0.09, D, zz + h, VER)
    for y in (-D, D):
        box(b, -W, y - 0.03, top - 0.79, W, y + 0.03, top - 0.14, WHT)
    for x in (-W, W):
        box(b, x - 0.03, -D, top - 0.79, x + 0.03, D, top - 0.14, WHT)
        if not open_:
            box(b, x - 0.035, -D, floor, x + 0.035, D, floor + 0.75, WHT)
            box(b, x - 0.03, -D, floor + 0.75, x + 0.03, D, top - 0.95, GRN)
            for j in range(int(d / 0.3)):
                y = -D + 0.15 + j * 0.3
                box(b, x - 0.06, y - 0.03, floor + 0.75, x + 0.06, y + 0.03, top - 0.95, VER if j % 6 == 0 else GRN)
    if not open_:
        box(b, -W, D - 0.04, floor, W, D + 0.04, top - 0.95, WHT)
        box(b, -W + 0.25, -D + 1.6, floor, W - 0.25, -D + 1.7, top - 0.95, DRK)
    for i in range(nx):                                               # reed blinds and white paper streamers along the front
        x0, x1 = -W + i * w / nx + 0.24, -W + (i + 1) * w / nx - 0.24
        box(b, x0, -D - 0.02, top - 1.75, x1, -D + 0.02, top - 0.95, WOOD)
        for k in range(3):
            x = x0 + (k + 0.5) * (x1 - x0) / 3
            box(b, x - 0.05, -D - 0.10, top - 1.28 - 0.08 * (k % 2), x + 0.05, -D - 0.08, top - 0.98, CUR)
        if open_:
            x = (x0 + x1) / 2
            box(b, x - 0.22, -D - 0.55, top - 1.85, x + 0.22, -D - 0.2, top - 1.4, BLK)
            box(b, x - 0.15, -D - 0.57, top - 1.78, x + 0.15, -D - 0.55, top - 1.47, LAMP)
            prism(b, (x, -D - 0.38, top - 1.4), (x, -D - 0.38, top + 0.1), 0.02, n=4, mat=BLK)
    for x in (-W, W):
        for y, oy in ((-D, -1), (D, 1)):
            bracket(b, x, y, top, 0, oy, VER, GOLD, 0.75)
    for i in range(1, nx):
        for y, oy in ((-D, -1), (D, 1)):
            bracket(b, -W + i * w / nx, y, top, 0, oy, VER, GOLD, 0.65)
    if fence:
        balustrade(b, w + 1.2, d + 1.2, floor, VER, GOLD, 0.7, 0.8, gap=2.0 if stairs else None)
        fw, fd = w + 2.6, d + 2.6                                     # the low red paling round the foot
        for sx, sy, L in ((1, 0, fw), (0, 1, fd)):
            for s in (-1, 1):
                for i in range(int(L / 0.32) + 1):
                    u = -L / 2 + i * 0.32
                    if sx and s < 0 and stairs and abs(u) < 2.0:
                        continue
                    x, y = (u, s * fd / 2) if sx else (s * fw / 2, u)
                    box(b, x - 0.045, y - 0.045, 0.0, x + 0.045, y + 0.045, 0.85, VER)
                if not (sx and s < 0 and stairs):
                    a_ = (-L / 2, s * fd / 2, 0.68) if sx else (s * fw / 2, -L / 2, 0.68)
                    b_ = (L / 2, s * fd / 2, 0.68) if sx else (s * fw / 2, L / 2, 0.68)
                    prism(b, a_, b_, 0.06, n=4, mat=VER, turn=0.785, smooth=False)
    if stairs:
        k = max(2, int(floor / 0.18))
        for i in range(k):
            box(b, -1.9, -D - 0.65 - (k - i) * 0.32, -0.6, 1.9, -D - 0.65 - (k - i - 1) * 0.32, floor * (i + 1) / k - 0.01, WOOD)
    zr = top + 0.55
    roof(b, w + 2 * eave, d + 2 * eave, zr, zr + rh, w * 0.72, (RA, RB, VER, RA), lift=0.55, gable=gable)
    rafters(b, w + 2 * eave - 0.5, d + 2 * eave - 0.5, zr, 0.55, (VER, GOLD), 0.5, eave + 0.1)
    ridge_beam(b, w * 0.72, zr + rh - 0.06, BLK, GOLD)
    if porch:
        pw, y0, y1 = min(7.0, w * 0.55), -D - porch, -D + 0.4
        for x in (-pw / 2 + 0.5, pw / 2 - 0.5):
            prism(b, (x, y0 + 0.4, 0.1), (x, y0 + 0.4, top - 0.3), 0.18, 0.17, 12, VER)
        box(b, -pw / 2 + 0.4, y0 + 0.3, top - 0.6, pw / 2 - 0.4, y0 + 0.5, top - 0.3, VER)
        box(b, -pw / 2 + 0.5, y0 + 0.35, top - 0.3, pw / 2 - 0.5, y0 + 0.4, top + 0.35, WHT)
        box(b, -0.5, y0 + 0.24, top - 0.28, 0.5, y0 + 0.35, top + 0.3, GOLD)
        n = 24
        prof = []                                                    # the karahafu line: a raised round middle, flat wings turned up
        for i in range(n + 1):
            u = -1 + 2 * i / n
            z = 1.35 * math.exp(-(u / 0.46) ** 2) + 0.28 * abs(u) ** 4
            prof.append((u * (pw / 2 + 0.6), top - 0.25 + z))
        for (xa, za), (xb, zb) in zip(prof, prof[1:]):
            loft_q = lambda pts, m: bm_face(b, pts, m)
            loft_q([(xa, y0 - 0.5, za + 0.3), (xb, y0 - 0.5, zb + 0.3), (xb, y1, zb + 0.75), (xa, y1, za + 0.75)], RA)
            loft_q([(xa, y0 - 0.5, za), (xb, y0 - 0.5, zb), (xb, y0 - 0.5, zb + 0.3), (xa, y0 - 0.5, za + 0.3)], RB)
            loft_q([(xa, y0 - 0.5, za), (xa, y1, za + 0.45), (xb, y1, zb + 0.45), (xb, y0 - 0.5, zb)], VER)
            loft_q([(xa, y0 - 0.46, za - 0.16), (xb, y0 - 0.46, zb - 0.16), (xb, y0 - 0.46, zb), (xa, y0 - 0.46, za)], GOLD if abs(xa) < 0.6 else VER)
        box(b, -0.35, y0 - 0.55, top + 1.35, 0.35, y0 - 0.35, top + 1.95, GOLD)
        # the rope of white paper streamers
        for i in range(11):
            x = -pw / 2 + 0.9 + i * (pw - 1.8) / 10
            box(b, x - 0.07, y0 + 0.18, top - 1.15, x + 0.07, y0 + 0.2, top - 0.62, CUR)
        prism(b, (-pw / 2 + 0.6, y0 + 0.2, top - 0.6), (pw / 2 - 0.6, y0 + 0.2, top - 0.6), 0.1, n=8, mat=WOOD)
    ra, rb = (M["copper"], M["copper2"]) if copper else (M["tile"], M["tile"]) if tile else (M["bark"], M["bark2"])
    return done(name, b, [M["ver"], M["white"], M["green"], ra, rb, M["stone2"], M["dark"], M["blk"], M["gold"], M["wood"], M["lamp"], M["curtain"]], bearing, at, z)


def naihaiden_front(name, at, bearing, w, d, z):
    """The face of the inner worship hall: a stone platform with wide steps, and the porch under a great round gable
    (karahafu) of green copper with a dark edge, gilt fittings, a straw rope with paper streamers, and two foxes."""
    b = bmesh.new()
    VER, WHT, GRN, CU, CU2, STONE, STONE2, BLK, GOLD, STRAW, LAMP, BRONZE, BIB = range(13)
    W, D, fl = w / 2, d / 2, 2.0
    q = lambda pts, m: bm_face(b, pts, m)
    box(b, -W - 0.7, -D - 3.4, -1.5, W + 0.7, D + 0.5, fl - 0.22, STONE2)                  # the platform
    box(b, -W - 0.8, -D - 3.5, fl - 0.22, W + 0.8, -D - 0.6, fl, STONE)
    for i in range(12):                                                                    # steps
        y1 = -D - 3.5 - (11 - i) * 0.36
        box(b, -5.8, y1 - 0.36, -1.0, 5.8, y1, fl * (i + 1) / 12 - 0.005, STONE if i % 2 else STONE2)
    for x in (-6.1, 5.8):
        loft(b, [[V((x, -D - 8.1, -1.0)), V((x + 0.3, -D - 8.1, -1.0)), V((x + 0.3, -D - 3.5, -1.0)), V((x, -D - 3.5, -1.0))],
                 [V((x, -D - 8.1, 0.25)), V((x + 0.3, -D - 8.1, 0.25)), V((x + 0.3, -D - 3.5, fl + 0.25)), V((x, -D - 3.5, fl + 0.25))]], STONE)
    for s_ in (-1, 1):                                                                     # red railings beside the steps
        for i in range(8):
            x = s_ * (6.2 + i * 0.3)
            box(b, x - 0.05, -D - 3.45, fl, x + 0.05, -D - 3.35, fl + 0.85, VER)
        box(b, min(s_ * 6.15, s_ * 8.4), -D - 3.46, fl + 0.68, max(s_ * 6.15, s_ * 8.4), -D - 3.34, fl + 0.8, VER)
    yf = -D - 3.0
    for x in (-4.9, -1.9, 1.9, 4.9):
        prism(b, (x, yf, fl), (x, yf, 5.15), 0.22, 0.21, 14, VER)
        box(b, x - 0.25, yf - 0.25, fl, x + 0.25, yf + 0.25, fl + 0.14, GOLD)
    for x in (-4.9, 4.9):
        box(b, x - 0.12, yf, 4.72, x + 0.12, -D, 5.05, VER)
    box(b, -5.3, yf - 0.14, 5.0, 5.3, yf + 0.14, 5.36, VER)
    for x in (-5.3, -1.9, 1.9, 5.3):
        box(b, x - 0.12, yf - 0.17, 5.02, x + 0.12, yf - 0.14, 5.34, GOLD)
    # the gable line
    n, half = 40, 6.5
    zc = lambda u: 5.35 + 2.15 * math.exp(-(u / 0.52) ** 2) + 0.42 * abs(u) ** 5
    y0 = yf - 0.75
    for i in range(n):
        u0, u1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
        xa, xb, za, zb = u0 * half, u1 * half, zc(u0), zc(u1)
        def strip(lo, hi, y, m):
            q([(xa, y, za + lo), (xb, y, zb + lo), (xb, y, zb + hi), (xa, y, za + hi)], m)
        strip(0.52, 0.74, y0 - 0.05, CU2)                                                  # copper lip
        strip(0.18, 0.52, y0, BLK)                                                         # the deep dark edge
        strip(0.0, 0.18, y0 + 0.04, WHT)
        strip(-0.34, 0.0, y0 + 0.08, VER)                                                  # curved red board
        strip(-0.41, -0.34, y0 + 0.06, GOLD)
        q([(xa, y0 - 0.05, za + 0.74), (xb, y0 - 0.05, zb + 0.74), (xb, -D + 0.6, zb + 0.95), (xa, -D + 0.6, za + 0.95)], CU if (i // 2) % 2 else CU2)
        q([(xa, y0 + 0.08, za - 0.34), (xa, -D, za - 0.1), (xb, -D, zb - 0.1), (xb, y0 + 0.08, zb - 0.34)], VER if i % 2 else WHT)       # ribs under it
        if abs(xa) < 4.9 and zb - 0.4 > 5.36:                                              # white field in the gable
            q([(xa, yf + 0.02, 5.36), (xb, yf + 0.02, 5.36), (xb, yf + 0.02, zb - 0.38), (xa, yf + 0.02, za - 0.38)], WHT)
    box(b, -0.14, yf - 0.06, 5.36, 0.14, yf + 0.02, zc(0) - 0.4, VER)
    for x in (-1.6, -1.15, -0.65, 0.65, 1.15, 1.6):                                        # carving: leaves and birds, simple
        h = 5.62 + 0.34 * (1 - abs(x) / 2.0)
        disc(b, x, yf - 0.08 - 0.004 * abs(x), h, 0.34, GRN, 7)
        disc(b, x * 0.86, yf - 0.10, h + 0.14, 0.13, GOLD, 6)
    for x, h, r in ((0.0, zc(0) - 0.12, 0.30), (-4.7, zc(-0.72) - 0.12, 0.24), (4.7, zc(0.72) - 0.12, 0.24)):      # gilt crests and plates
        disc(b, x, y0 - 0.09, h, r, GOLD, 16)
        disc(b, x, y0 - 0.095, h, r * 0.35, BLK, 10)
        box(b, x - r * 2.6, y0 - 0.075, h - 0.08, x + r * 2.6, y0 - 0.06, h + 0.10, GOLD)
    top = zc(0) + 0.74
    box(b, -1.2, y0 - 0.1, top - 0.05, 1.2, y0 + 0.5, top + 0.28, CU2)                     # the crest on the ridge of the gable
    box(b, -0.75, y0 - 0.08, top + 0.28, 0.75, y0 + 0.4, top + 0.62, CU)
    for x in (-0.5, 0.0, 0.5):
        disc(b, x, y0 - 0.12, top + 0.80 + (0.08 if x == 0 else 0), 0.17, GOLD, 12)
        box(b, x - 0.1, y0, top + 0.6, x + 0.1, y0 + 0.25, top + 0.82, CU2)
    # the straw rope and its zigzag paper streamers
    yr = yf - 0.27
    rope = [(-4.7 + 9.4 * i / 20, yr, 4.98 - 0.30 * (1 - (-1 + i / 10) ** 2)) for i in range(21)]
    for a_, b_ in zip(rope, rope[1:]):
        prism(b, a_, b_, 0.09, n=7, mat=STRAW)
    for i in range(1, 12):
        x = -4.7 + 9.4 * i / 12
        zr = 4.98 - 0.30 * (1 - ((x) / 4.7) ** 2) - 0.08
        for k in range(3):
            dx = 0.09 if k % 2 else 0.0
            q([(x - 0.09 + dx, yr - 0.02, zr - 0.22 * k), (x + 0.03 + dx, yr - 0.02, zr - 0.22 * k),
               (x + 0.09 + dx - 0.02, yr - 0.02, zr - 0.22 * k - 0.24), (x - 0.03 + dx - 0.02, yr - 0.02, zr - 0.22 * k - 0.24)], WHT)
        if i < 11:
            prism(b, (x + 0.39, yr, zr + 0.02), (x + 0.39, yr, zr - 0.36), 0.02, 0.07, 6, STRAW)
    for x in (-3.4, 3.4):                                                                  # hanging lanterns
        box(b, x - 0.24, yf - 0.62, 3.65, x + 0.24, yf - 0.16, 4.42, BLK)
        box(b, x - 0.18, yf - 0.65, 3.75, x + 0.18, yf - 0.62, 4.32, LAMP)
        box(b, x - 0.33, yf - 0.7, 4.42, x + 0.33, yf - 0.1, 4.55, GOLD)
        prism(b, (x, yf - 0.4, 4.5), (x, yf - 0.1, 5.2), 0.02, n=4, mat=BLK)
    for x in (-7.4, 7.4):                                                                  # the foxes on their stone plinths
        yy = -D - 6.4
        for hw, z0, z1, m in ((0.95, -0.8, 0.5, STONE2), (0.74, 0.5, 1.75, STONE), (0.84, 1.75, 1.95, STONE2), (0.6, 1.95, 2.4, BRONZE)):
            box(b, x - hw, yy - hw, z0, x + hw, yy + hw, z1, m)
        fox(b, x, yy, 2.4, -math.pi / 2, 1.15, BRONZE, BIB)
    mats = [M["ver"], M["white"], M["green"], M["copper"], M["copper2"], M["stone2"], M["stone"], M["blk"], M["gold"], M["wood"], M["lamp"], M["bronze"], M["bib"]]
    return done(name, b, mats, bearing, at, z)


def bm_face(bm, pts, m):
    bm.faces.new([bm.verts.new(p) for p in pts]).material_index = m


def nagare(name, at, bearing, w, d, z):
    """The main hall (1499): five bays, the front slope of the roof swept down far over the steps (nagare style)."""
    b = bmesh.new()
    VER, WHT, GRN, RA, RB, STONE, GOLD, BLK, WOOD = range(9)
    W, D = w / 2, d / 2
    box(b, -W - 1.0, -D - 1.0, -2.0, W + 1.0, D + 1.0, 0.15, STONE)
    box(b, -W - 0.5, -D - 0.5, 1.1, W + 0.5, D + 0.5, 1.32, VER)
    for i in range(6):
        x = -W + i * w / 5
        for y in (-D, 0.0, D):
            prism(b, (x, y, 0.1), (x, y, 4.6), 0.2, 0.19, 12, VER)
        prism(b, (x, -D - 2.6, 0.1), (x, -D - 2.6, 3.3), 0.16, 0.15, 10, VER)
    box(b, -W, -D + 0.06, 1.3, W, D - 0.06, 4.5, WHT)
    for zz in (2.0, 3.6, 4.45):
        box(b, -W - 0.05, -D, zz, W + 0.05, D, zz + 0.2, VER)
    for i in range(5):
        x = -W + (i + 0.5) * w / 5
        box(b, x - 0.75, -D - 0.06, 1.32, x + 0.75, -D, 3.55, GRN if i % 2 else WOOD)
        box(b, x - 0.04, -D - 0.09, 1.32, x + 0.04, -D - 0.06, 3.55, GOLD)
    box(b, -W, -D - 2.68, 3.15, W, -D - 2.52, 3.45, VER)
    # the roof: profile (y, z), front to back
    prof = [(-D - 3.9, 3.75), (-D - 2.8, 4.1), (-D - 1.4, 4.75), (-D - 0.2, 5.6), (-D * 0.35, 6.9), (0.6, 8.0), (D * 0.55, 6.8), (D + 0.5, 5.7), (D + 1.5, 5.15)]
    hx = W + 1.5
    for k, ((ya, za), (yb, zb)) in enumerate(zip(prof, prof[1:])):
        for i in range(10):
            u0, u1 = -1 + i / 5, -1 + (i + 1) / 5
            lf = lambda u: 0.25 * abs(u) ** 4
            bm_face(b, [(u0 * hx, ya, za + lf(u0)), (u1 * hx, ya, za + lf(u1)), (u1 * hx, yb, zb + lf(u1)), (u0 * hx, yb, zb + lf(u0))], RA if k % 2 else RB)
            bm_face(b, [(u0 * hx, ya, za + lf(u0) - 0.28), (u0 * hx, yb, zb + lf(u0) - 0.28), (u1 * hx, yb, zb + lf(u1) - 0.28), (u1 * hx, ya, za + lf(u1) - 0.28)], VER)
            if k in (0, len(prof) - 2):
                y_, z_ = (ya, za) if k == 0 else (yb, zb)
                bm_face(b, [(u0 * hx, y_, z_ + lf(u0) - 0.28), (u1 * hx, y_, z_ + lf(u1) - 0.28), (u1 * hx, y_, z_ + lf(u1)), (u0 * hx, y_, z_ + lf(u0))], RA)
        for s in (-1, 1):
            q = [(s * hx, ya, za - 0.03), (s * hx, yb, zb - 0.03), (s * hx, yb, zb - 0.6), (s * hx, ya, za - 0.6)]
            bm_face(b, q if s < 0 else q[::-1], BLK)
    for s in (-1, 1):                                                  # gable ends
        x = s * (W + 0.05)
        bm_face(b, [(x, -D, 4.6), (x, D, 4.6), (x, D * 0.55, 6.4), (x, 0.6, 7.6), (x, -D * 0.35, 6.5)][::s], WHT)
        box(b, x - 0.06, -0.08, 4.6, x + 0.06, 0.12, 7.6, VER)
    box(b, -hx - 0.2, 0.3, 7.95, hx + 0.2, 0.9, 8.4, BLK)
    for s in (-1, 1):
        box(b, s * hx - 0.25, 0.2, 7.9, s * hx + 0.25, 1.0, 8.8, GOLD)
    return done(name, b, [M["ver"], M["white"], M["green"], M["bark"], M["bark2"], M["stone2"], M["gold"], M["blk"], M["wood"]], bearing, at, z)


# ------------------------------------------------------------------ small things
def lantern(bm, x, y, z, s=1.0, st=0, lamp=1):
    """A stone lantern, about 2 m at s = 1."""
    lathe(bm, [(0.42, z - 0.3), (0.40, z + 0.22 * s), (0.22 * s, z + 0.3 * s), (0.14 * s, z + 0.4 * s), (0.13 * s, z + 1.15 * s),
               (0.33 * s, z + 1.27 * s), (0.34 * s, z + 1.36 * s)], x, y, 8, st, False)
    for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        box(bm, x + dx * 0.2 * s - 0.04, y + dy * 0.2 * s - 0.04, z + 1.36 * s, x + dx * 0.2 * s + 0.04, y + dy * 0.2 * s + 0.04, z + 1.66 * s, st)
    box(bm, x - 0.17 * s, y - 0.17 * s, z + 1.36 * s, x + 0.17 * s, y + 0.17 * s, z + 1.66 * s, lamp)
    lathe(bm, [(0.5 * s, z + 1.66 * s), (0.44 * s, z + 1.76 * s), (0.12 * s, z + 1.96 * s), (0.08 * s, z + 2.0 * s), (0.11 * s, z + 2.08 * s), (0.02, z + 2.2 * s)], x, y, 8, st, False)


def fox(bm, x, y, z, face, s=1.0, body=0, bib=1):
    """A seated fox, about 1.2 m at s = 1: haunches, chest, raised head with long ears, upright tail, red bib."""
    c, sn = math.cos(face), math.sin(face)
    P = lambda a, b, h: V((x + (c * a - sn * b) * s, y + (sn * a + c * b) * s, z + h * s))
    prism(bm, P(-0.16, 0, 0.0), P(-0.06, 0, 0.42), 0.24 * s, 0.17 * s, 10, body, cap=True)
    prism(bm, P(-0.08, 0, 0.18), P(0.14, 0, 0.72), 0.19 * s, 0.11 * s, 10, body, cap=True)
    for side in (-0.1, 0.1):
        prism(bm, P(0.2, side, 0.0), P(0.14, side, 0.52), 0.045 * s, 0.065 * s, 7, body, cap=True)
        prism(bm, P(0.14, side, 0.9), P(0.10, side * 1.35, 1.14), 0.055 * s, 0.004, 5, body)
    prism(bm, P(0.12, 0, 0.66), P(0.15, 0, 0.86), 0.095 * s, 0.12 * s, 10, body, cap=True)
    prism(bm, P(0.08, 0, 0.88), P(0.24, 0, 0.88), 0.12 * s, 0.09 * s, 10, body, cap=True)
    prism(bm, P(0.24, 0, 0.87), P(0.40, 0, 0.84), 0.075 * s, 0.022 * s, 8, body, cap=True)
    for a, b in (((-0.34, 0, 0.08), (-0.46, 0, 0.5)), ((-0.46, 0, 0.5), (-0.40, 0, 0.82)), ((-0.40, 0, 0.82), (-0.34, 0, 1.02))):
        r0, r1 = (0.07, 0.12) if a[2] < 0.2 else (0.12, 0.09) if a[2] < 0.6 else (0.09, 0.01)
        prism(bm, P(*a), P(*b), r0 * s, r1 * s, 9, body, cap=True)
    q = [P(0.28, -0.14, 0.74), P(0.30, 0.14, 0.74), P(0.31, 0.0, 0.36)]
    bm_face(bm, q, bib)
    bm_face(bm, q[::-1], bib)
    prism(bm, P(0.12, 0, 0.70), P(0.13, 0, 0.78), 0.135 * s, 0.125 * s, 10, bib)


def pole_lantern(bm, x, y, z, VER, GRN, LAMP, BLK):
    prism(bm, (x, y, z - 0.2), (x, y, z + 2.7), 0.16, 0.14, 10, VER)
    prism(bm, (x, y, z - 0.2), (x, y, z + 0.35), 0.21, 0.2, 10, BLK, cap=True)
    box(bm, x - 0.5, y - 0.5, z + 2.7, x + 0.5, y + 0.5, z + 2.85, VER)
    box(bm, x - 0.3, y - 0.3, z + 2.85, x + 0.3, y + 0.3, z + 3.45, LAMP)
    for dx in (-0.3, 0, 0.3):
        for dy in (-0.3, 0.3):
            box(bm, x + dx - 0.03, y + dy - 0.03, z + 2.85, x + dx + 0.03, y + dy + 0.03, z + 3.45, VER)
            box(bm, x + dy - 0.03, y + dx - 0.03, z + 2.85, x + dy + 0.03, y + dx + 0.03, z + 3.45, VER)
    loft(bm, [rect(x, y, 1.15, 1.15, z + 3.45), rect(x, y, 0.75, 0.75, z + 3.7), rect(x, y, 0.16, 0.16, z + 3.98)], GRN)


def paving(name, pts, w, lift=0.07, seg=1.8, m=("pave", "pave2")):
    """A stone walk that follows the ground: slabs in two tones."""
    b = bmesh.new()
    line = R.smooth(pts, 0.6)
    for i in range(len(line) - 1):
        (x0, y0), (x1, y1) = line[i], line[i + 1]
        d = math.hypot(x1 - x0, y1 - y0) or 1e-6
        nx, ny = -(y1 - y0) / d, (x1 - x0) / d
        k = max(1, int(w / seg))
        for j in range(k):
            a, c = -w / 2 + j * w / k, -w / 2 + (j + 1) * w / k
            q = [(x0 + nx * a, y0 + ny * a), (x1 + nx * a, y1 + ny * a), (x1 + nx * c, y1 + ny * c), (x0 + nx * c, y0 + ny * c)]
            bm_face(b, [(px, py, gz(px, py) + lift) for px, py in q], (i // 2 + j) % 2)
    pf.mesh_obj(name, b, [M[m[0]], M[m[1]]])


def yard(name, x0, y0, x1, y1, lift=0.04, cell=2.0):
    b = bmesh.new()
    nx, ny = int((x1 - x0) / cell), int((y1 - y0) / cell)
    for i in range(nx):
        for j in range(ny):
            q = [(x0 + (x1 - x0) * (i + a) / nx, y0 + (y1 - y0) * (j + c) / ny) for a, c in ((0, 0), (1, 0), (1, 1), (0, 1))]
            bm_face(b, [(x, y, gz(x, y) + lift) for x, y in q], 0 if (i * 7 + j * 3) % 5 else 1)
    pf.mesh_obj(name, b, [M["pave"], M["pave2"]])


# ------------------------------------------------------------------ the torii paths
def trail(name, line, width, gravel, seg=0.5, stripe=0):
    """The stone path inside a tunnel, laid in short level slabs (so a slope becomes steps), gravel on both sides."""
    b = bmesh.new()
    L = (len(line) - 1) * 0.25
    s, prev, k = 0.0, None, 0
    while s < L - 0.05:
        s1 = min(L, s + seg)
        xa, ya, ha = R.at(line, s)
        xb, yb, hb = R.at(line, s1)
        xm, ym, hm = R.at(line, (s + s1) / 2)
        z = max(gz(xm - math.sin(hm) * o, ym + math.cos(hm) * o) for o in (-width / 2, 0, width / 2)) + 0.10
        P = lambda x, y, h, o, zz: (x - math.sin(h) * o, y + math.cos(h) * o, zz)
        W = width / 2
        tone = (k % 2) if not stripe else (0 if (k % 3) else 1)
        bm_face(b, [P(xa, ya, ha, -W, z), P(xb, yb, hb, -W, z), P(xb, yb, hb, W, z), P(xa, ya, ha, W, z)], tone)
        bm_face(b, [P(xa, ya, ha, -W, z - 0.45), P(xa, ya, ha, W, z - 0.45), P(xa, ya, ha, W, z), P(xa, ya, ha, -W, z)], 1)      # riser
        for sd in (-1, 1):
            q = [P(xa, ya, ha, sd * W, z - 0.03), P(xb, yb, hb, sd * W, z - 0.03), P(xb, yb, hb, sd * gravel / 2, z - 0.06), P(xa, ya, ha, sd * gravel / 2, z - 0.06)]
            bm_face(b, q[::-1] if sd > 0 else q, 2)
            q = [P(xa, ya, ha, sd * gravel / 2, z - 0.06), P(xb, yb, hb, sd * gravel / 2, z - 0.06), P(xb, yb, hb, sd * gravel / 2, z - 0.6), P(xa, ya, ha, sd * gravel / 2, z - 0.6)]
            bm_face(b, q[::-1] if sd > 0 else q, 2)
        if not stripe:                  # the sun that falls between two gates, drawn as slanting bands right across
            for q in (rnd.uniform(0.0, 0.2), rnd.uniform(0.25, 0.45)):
                if rnd.random() < 0.55:
                    x0, y0, h0 = R.at(line, min(L, s + q))
                    x1, y1, h1 = R.at(line, min(L, s + q + 0.45))
                    t = rnd.uniform(0.05, 0.2)
                    bm_face(b, [P(x0, y0, h0, -W, z + 0.006), P(x0 + math.cos(h0) * t, y0 + math.sin(h0) * t, h0, -W, z + 0.006),
                                P(x1 + math.cos(h1) * t, y1 + math.sin(h1) * t, h1, W, z + 0.006), P(x1, y1, h1, W, z + 0.006)], 3)
        s, k = s1, k + 1
    pf.mesh_obj(name, b, [M["pave"], M["pave2"], M["gravel"], M["sunlit"]])


def path_z(line, s, width=1.2):
    x, y, h = R.at(line, s)
    return max(gz(x - math.sin(h) * o, y + math.cos(h) * o) for o in (-width / 2, 0, width / 2)) + 0.10


SHADES = {"bright": (0.86, 0.062, 0.0), "orange": (0.93, 0.098, 0.0), "mid": (0.74, 0.043, 0.0), "deep": (0.54, 0.026, 0.0), "faded": (0.68, 0.105, 0.008)}
# kind: post centres, height to the top of the cap, post radius, sides, footing stones, shades
KINDS = {"senbon": (1.92, 2.75, 0.052, 10, False, ("bright", "bright", "orange", "bright", "orange", "mid", "bright", "faded")),
         "path": (2.55, 3.45, 0.125, 10, True, ("bright", "orange", "mid", "deep", "faded")),
         "hill": (2.30, 3.05, 0.105, 8, True, ("orange", "mid", "deep", "bright")),
         "large": (3.25, 4.35, 0.195, 10, True, ("bright", "mid"))}


def gate_models():
    shades = {k: mat("ft_ver_" + k, c, 0.68 if k != "faded" else 0.85, 0.0, (1.0, 0.035, 0.0), 0.14) for k, c in SHADES.items()}
    shine = {k: mat("ft_shine_" + k, (min(1.0, c[0] * 1.2), c[1] * 2.0, c[2]), 0.5, 0.0, (1.0, 0.09, 0.0), 0.22) for k, c in SHADES.items()}
    stone = M["stone2"]
    out = {}
    for kind, (c, H, r, sides, footing, cols) in KINDS.items():
        out[kind] = []
        for i, shade in enumerate(cols):
            b = bmesh.new()
            k = (0.945, 1.0, 1.075, 0.975, 1.04, 0.92, 1.015, 0.96)[i % 8]
            w = (1.0, 1.04, 0.97, 1.02, 0.95, 1.0, 1.06, 0.98)[i % 8]
            T.torii(b, c * w, H * k, r * (1.0 + 0.10 * ((i % 3) - 1)), sides, seed=31 + i * 7 + len(kind), footing=footing, detail=True)
            me = bpy.data.meshes.new("ft_gate_%s_%d" % (kind, i))
            b.to_mesh(me)
            b.free()
            for m in (shades[shade], M["blk"], stone, shine[shade]):
                me.materials.append(m)
            out[kind].append(me)
    return out


def stand_gate(models, kind, x, y, z, heading, lean=0.012, i=None):
    me = models[kind][rnd.randrange(len(models[kind])) if i is None else i]
    o = bpy.data.objects.new("ft_gate", me)
    bpy.context.scene.collection.objects.link(o)
    pf.ride(o, [(x, y, z), (x + math.cos(heading) * 0.01, y + math.sin(heading) * 0.01, z)], speed=0.0,
            roll=rnd.uniform(-lean, lean), rock=[("Y", 0.0, 1.0, 0.0, rnd.uniform(-lean, lean) * 0.6)])
    return o


def clear_of(line, other, s, half):
    x, y, h = R.at(line, s)
    return all(R.near(other, x - math.sin(h) * o, y + math.cos(h) * o) > 1.10 for o in (-half, half))


def senbon(models, name, line, other, count, uphill=True):
    """`count` gates along one row, spaced over the part where the row stands clear of its twin."""
    L = (len(line) - 1) * 0.25
    ok = []
    s = 0.2
    while s < L - 0.2:
        if clear_of(line, other, s, 0.96):
            ok.append(s)
        s += 0.05
    # close-set groups of uneven length with an opening between them, where the wood shows through
    gaps, widths = [], []
    left = rnd.randint(4, 8)
    for i in range(count):
        g = rnd.uniform(0.8, 1.2)
        left -= 1
        if left == 0:
            g += rnd.uniform(3.2, 4.8)
            left = rnd.randint(5, 10)
            gaps.append(i)
        widths.append(g)
    step = len(ok) / sum(widths)
    seen, run = [], 0.0
    for i in range(count):
        run += widths[i]
        s = ok[min(len(ok) - 1, int((run - widths[i] / 2) * step))]
        x, y, h = R.at(line, s)
        # the writing face (+x of the model) looks uphill in both rows
        stand_gate(models, "senbon", x, y, path_z(line, s) - 0.05, h if uphill else h + math.pi)
        seen.append(s)
    pf.log("torii: %s row %d gates over %.1f m (%.2f m apart)" % (name, count, len(ok) * 0.05, len(ok) * 0.05 / count))
    return seen


def torii_paths():
    models = gate_models()
    out_, back = R.ROWS["out"], R.ROWS["back"]
    S1 = senbon(models, "outbound", out_, back, 392)
    senbon(models, "return", back, out_, 391)
    n = {"senbon": 783, "path": 0, "hill": 0, "large": 0}
    # the path from behind the main halls
    ap = R.ROWS["approach"]
    L = (len(ap) - 1) * 0.25
    s = 1.0
    while s < L - 1.5:
        x, y, h = R.at(ap, s)
        if math.hypot(x - 119, y - 2) > 3.5:
            stand_gate(models, "path", x, y, path_z(ap, s, 1.6) - 0.05, h)
            n["path"] += 1
        s += rnd.uniform(0.62, 0.8)
    for x, y, h in ((76, 34, 0.0), (97.4, 24.6, -1.45), (117.9, 8.8, -1.3)):       # the larger torii the map marks on the way up
        stand_gate(models, "large", x, y, gz(x, y) - 0.05, h, 0.004)
        n["large"] += 1
    x, y, h = R.at(R.ROWS["out"], 0.3)
    stand_gate(models, "large", 186.6, -15.6, gz(186.6, -15.6) - 0.05, math.atan2(-2.4, 3.4), 0.004, 0)       # at the fork, where the rows begin
    n["large"] += 1
    # up the hill: close-set in runs, with gaps between
    mo = R.ROWS["mountain"]
    L = (len(mo) - 1) * 0.25
    s, run, gap = 7.0, 20, 0.62
    while s < L - 1.0:
        x, y, h = R.at(mo, s)
        stand_gate(models, "hill", x, y, path_z(mo, s, 1.4) - 0.05, h, 0.02)
        n["hill"] += 1
        run -= 1
        if run <= 0:
            s += rnd.uniform(1.8, 5.0)
            run, gap = rnd.randint(8, 34), rnd.uniform(0.5, 1.15)
        else:
            s += gap * rnd.uniform(0.9, 1.15)
    total = sum(n.values())
    pf.log("torii: %d placed along the paths: %s" % (total, n))
    MEASURES.update(senbon_gates=783, torii_placed=total)
    pf.MEASURES.update(MEASURES)
    trail("ft_path_out", out_, 1.25, 2.15)
    trail("ft_path_back", back, 1.25, 2.15)
    trail("ft_path_approach", ap, 1.9, 2.9, 0.55)
    trail("ft_path_hill", mo, 1.7, 2.5, 0.55)
    # lanterns that hang from the beams
    b = bmesh.new()
    for line in (out_, back):
        L = (len(line) - 1) * 0.25
        s = 9.0
        while s < L - 6:
            x, y, h = R.at(line, s)
            z = path_z(line, s) + 1.88
            lx, ly = x - math.sin(h) * 0.30, y + math.cos(h) * 0.30
            prism(b, (lx, ly, z + 0.28), (lx, ly, z + 0.5), 0.008, n=4, mat=0)
            lathe(b, [(0.03, z - 0.04), (0.12, z), (0.10, z + 0.02)], lx, ly, 6, 0, False)
            lathe(b, [(0.085, z + 0.02), (0.085, z + 0.19)], lx, ly, 6, 1, False)
            lathe(b, [(0.19, z + 0.19), (0.12, z + 0.24), (0.02, z + 0.31)], lx, ly, 6, 0, False)
            pf.glow(lx, ly, z, height=1.9, k=0.45)
            s += 14.0
    pf.mesh_obj("fs_hanging_lanterns", b, [M["blk"], M["lamp"]])


def forest(mp):
    """Mount Inari is evergreen all year: cedar and cypress (kinds 4 and 5) and broad camphor crowns (6), close along
    the paths and over the whole hillside."""
    keep = []
    lines = [l[::6] for l in R.ROWS.values()]
    clear = lambda x, y, d: all(R.near(q, x, y) >= d for q in lines)
    # along the paths, crowns meeting over them
    for name, line in R.ROWS.items():
        L = (len(line) - 1) * 0.25
        s = 0.0
        while s < L:
            x, y, h = R.at(line, s)
            mp.keep_out.append((x, y, 4.6 if name != "mountain" else 3.4))
            for side in (-1, 1):
                for row in (0, 1):
                    kind = rnd.choices((4, 5, 6), (3, 5, 2))[0]
                    off = (rnd.uniform(5.0, 6.8) if kind == 4 else rnd.uniform(3.6, 5.2)) + row * rnd.uniform(3.0, 6.0)
                    px, py, ph = R.at(line, s + rnd.uniform(-1.2, 1.2))
                    tx, ty = px - math.sin(ph) * off * side, py + math.cos(ph) * off * side
                    if not clear(tx, ty, 4.4 if kind == 4 else 3.2) or mp.in_building(tx, ty) or mp.in_water(tx, ty):
                        continue
                    if tx < 132 and -45 < ty < 40:          # the shrine yards stay open
                        continue
                    sc = rnd.uniform(0.75, 1.15) * (0.7 if kind == 6 else 1.0)
                    if math.hypot(tx - 216, ty + 62) < 36:      # lower growth where the two rows are seen from above
                        kind, sc = 4, rnd.uniform(0.2, 0.34)
                    keep.append((tx, ty, 0, sc, kind, rnd.uniform(0, 6.28)))
                # low green growth right behind the posts, so green shows through the openings
                for _ in range(2):
                    px, py, ph = R.at(line, s + rnd.uniform(-1.4, 1.4))
                    off = rnd.uniform(1.9, 2.9)
                    tx, ty = px - math.sin(ph) * off * side, py + math.cos(ph) * off * side
                    if name != "mountain" and clear(tx, ty, 1.75) and not mp.in_building(tx, ty) and not (tx < 150 and -30 < ty < 25):
                        keep.append((tx, ty, 0, rnd.uniform(0.17, 0.34), 4, rnd.uniform(0, 6.28)))
            s += 2.7
    near_paths = len(keep)
    # the wooded mountain: a close canopy on the slopes, thinner and bigger far off
    roads = {}
    for r in mp.roads:
        for (x0, y0), (x1, y1) in zip(r["p"], r["p"][1:]):
            k = max(1, int(math.hypot(x1 - x0, y1 - y0) / 2.0))
            for i in range(k + 1):
                x, y = x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k
                roads.setdefault((int(x // 8), int(y // 8)), []).append((x, y))
    def on_road(x, y, d):
        i, j = int(x // 8), int(y // 8)
        return any((a - x) ** 2 + (b - y) ** 2 < d * d for u in (-1, 0, 1) for v in (-1, 0, 1) for a, b in roads.get((i + u, j + v), ()))
    def wood(x0, x1, y0, y1, step, low, inside, outside, scale):
        y = y0
        while y < y1:
            x = x0
            while x < x1:
                tx, ty = x + rnd.uniform(-0.4, 0.4) * step, y + rnd.uniform(-0.4, 0.4) * step
                x += step
                d = math.hypot(tx, ty)
                if not inside <= d < outside or gz(tx, ty) < low:
                    continue
                if tx < 300 and (not clear(tx, ty, 4.6) or (tx < 132 and -45 < ty < 40) or math.hypot(tx - 216, ty + 62) < 36):
                    continue
                if mp.in_water(tx, ty) or mp.in_building(tx, ty) or mp.in_building(tx + 3, ty) or mp.in_building(tx - 3, ty) or on_road(tx, ty, 3.2):
                    continue
                kind = rnd.choices((4, 5, 6), (4, 3, 4))[0]
                keep.append((tx, ty, 0, scale * rnd.uniform(0.7, 1.25) * (0.75 if kind == 6 else 1.0), kind, rnd.uniform(0, 6.28)))
            y += step
    wood(110, 760, -760, 760, 7.2, 11.0, 0, 750, 0.95)
    wood(250, 2100, -1500, 1500, 15.5, 22.0, 750, 2100, 1.5)
    pf.log("forest: %d trees along the paths, %d on the slopes" % (near_paths, len(keep) - near_paths))
    # the black pines and the big camphor in front of the gate
    for x, y, k, sc in ((-19, 14.5, 6, 0.55), (-24, 17, 6, 0.62), (-31, 12, 6, 0.5), (-17, -20, 6, 0.6), (-27, -19, 6, 0.55), (-52, 13, 6, 0.75),
                        (-62, -22, 0, 0.9), (3, 31, 6, 0.7), (-9, 25, 6, 0.6)):
        keep.append((x, y, 0, sc, k, rnd.uniform(0, 6.28)))
    mp.keep_out.append((214.0, -64.0, 13.0))
    mp.extra_trees = list(getattr(mp, "extra_trees", None) or []) + keep
    pf.log("forest: %d trees planted along the paths" % len(keep))


def gate_front():
    """The steps up to the Romon with the two foxes: part of the gate's own model."""
    z = ZS["romon"] = max(gz(-7, -1), gz(2, -1)) + 0.15
    romon(z)
    # the great steps up to the gate, their cheek walls and the two foxes on tall stone plinths
    b = bmesh.new()
    STONE, STONE2, BRONZE, BIB, MOSS = range(5)
    x_foot, x_top = -15.6, -8.5
    z_foot = min(gz(x_foot, y) for y in (-6, -1, 4)) + 0.05
    k = max(8, int((z - z_foot) / 0.16))
    for i in range(k):
        xa = x_foot + (x_top - x_foot) * i / k
        zz = z_foot + (z - z_foot) * (i + 1) / k
        box(b, xa, -5.6, z_foot - 1.5, x_top + 0.3, 3.6, zz - (0.0 if i < k - 1 else 0.01), STONE if i % 2 else STONE2)
    for y0, y1 in ((-6.3, -5.6), (3.6, 4.3)):
        loft(b, [[V((x_foot - 0.3, y0, z_foot - 1.5)), V((x_top, y0, z_foot - 1.5)), V((x_top, y1, z_foot - 1.5)), V((x_foot - 0.3, y1, z_foot - 1.5))],
                 [V((x_foot - 0.3, y0, z_foot + 0.35)), V((x_top, y0, z + 0.3)), V((x_top, y1, z + 0.3)), V((x_foot - 0.3, y1, z_foot + 0.35))]], STONE2)
    for y in (-8.4, 6.4):
        zb = gz(-9.5, y)
        for hw, z0, z1, m in ((1.25, zb - 0.6, z + 0.25, STONE), (1.05, z + 0.25, z + 1.15, STONE2), (0.9, z + 1.15, z + 1.9, STONE2), (1.0, z + 1.9, z + 2.1, STONE)):
            box(b, -9.5 - hw, y - hw, z0, -9.5 + hw, y + hw, z1, m)
        box(b, -10.2, y - 0.65, z + 2.1, -8.8, y + 0.65, z + 2.55, BRONZE)
        fox(b, -9.5, y, z + 2.55, math.pi + (0.25 if y < 0 else -0.25), 1.45, BRONZE, BIB)
    pf.mesh_obj("fi_steps_foxes", b, [M["stone"], M["stone2"], M["bronze"], M["bib"], M["moss"]])


def precinct(mp):
    """The shrine yards round the gate and halls."""
    pf.walks_dropped = 0
    # the walkers of the engine must not use the mapped footways inside the torii rows: they are drawn here instead
    n0 = len(mp.roads)
    mp.roads = [r for r in mp.roads if not (r["foot"] and any(R.near(line[::8], *p) < 3.0 for line in R.ROWS.values() for p in r["p"]))]
    pf.log("paths: %d mapped footway(s) under the torii rows redrawn as stone paths" % (n0 - len(mp.roads)))
    mp.roads = [r for r in mp.roads if not (r["foot"] and any(math.hypot(x + 56, y + 1) < 13 for x, y in r["p"]))]
    mp.keep_out += [(33.0, 2.0, 13.0), (27.0, 15.0, 8.0), (27.0, -11.0, 8.0), (-44.0, 13.0, 8.0), (-44.0, -15.0, 8.0), (-34.0, -20.0, 9.0), (-52.0, -18.0, 9.0), (200.0, -80.0, 17.0)]      # open ground before the halls and the gate
    paving("fs_omotesando", [(-158, -10), (-149, -11), (-73, -7), (-36, -4), (-15, -2)], 7.0, 0.09)
    ZS["romon"] = max(gz(-7, -1), gz(2, -1)) + 0.15
    yard("fs_yard_front", -40.0, -22.0, -14.0, 20.0, 0.075)
    yard("fs_yard_inner", 2.0, -30.0, 70.0, 30.0, 0.05, 2.5)

    # pole lanterns, stone lanterns
    b = bmesh.new()
    for y in (-9.6, 7.8):
        pole_lantern(b, -15.8, y, gz(-15.8, y), 0, 1, 2, 3)
        pf.glow(-15.8, y, gz(-15.8, y) + 3.1, height=3.1, k=0.9)
    pf.mesh_obj("fs_pole_lanterns", b, [M["ver"], M["copper"], M["lamp"], M["blk"]])
    b = bmesh.new()
    lamps = [(-45, 55), (-43, 58), (-70, 4), (-77, 4), (-78, 14), (-75, 14), (-145, -6), (-144, -15), (-54, 5), (-9, 13), (-18, 33), (-7, -14), (35, -19),
             (32, -10), (31, 12), (98, 6), (100, 32), (100, 36), (106, 42), (111, 49), (111, 54), (164, 54), (165, 54), (166, 53), (185, 32), (189, 34),
             (247, -23), (247, -28), (248, -34), (255, -63), (258, -63), (271, 83), (273, -74), (183.6, -12.5), (188.4, -20.0)]
    for i, (x, y) in enumerate(lamps):
        lantern(b, x, y, gz(x, y), rnd.uniform(0.95, 1.2), 0, 1)
        if i % 2 == 0:
            pf.glow(x, y, gz(x, y) + 1.5, height=1.6, k=0.5)
    pf.mesh_obj("fs_stone_lanterns", b, [M["stone"], M["lamp"]])
    # small stone foxes where the rows begin and at the Okusha
    b = bmesh.new()
    for x, y, f in ((183.2, -17.2, 2.55), (189.3, -12.5, 2.55), (254.5, -68.0, 2.8), (254.0, -60.0, 2.8)):
        z0 = gz(x, y)
        box(b, x - 0.42, y - 0.42, z0 - 0.4, x + 0.42, y + 0.42, z0 + 0.75, 0)
        box(b, x - 0.32, y - 0.32, z0 + 0.75, x + 0.32, y + 0.32, z0 + 1.0, 0)
        fox(b, x, y, z0 + 1.0, f, 0.62, 2, 1)
    pf.mesh_obj("fs_small_foxes", b, [M["stone"], M["bib"], M["stone2"]])
    halls(mp, ZS["romon"])


def halls(mp, z_romon):
    for nm, at, bear, ln in (("fh_corridor_n", (-1.9, 11.7), 86.0, 10.5), ("fh_corridor_s", (-0.8, -14.6), 86.0, 11.5)):
        corridor(nm, at, bear, ln, gz(*at) + 0.25)
    # front faces west on the main axis (bearing 86 turns local -y to the west)
    hall("fh_gehaiden", (17.8, 0.4), 86.0, 13.0, 9.8, gz(17.8, 0.4), 3.9, 1.05, open_=True, rh=3.5, eave=2.2)
    z_nai = gz(37, 2.2) + 0.05
    hall("fh_naihaiden", (49.0, 2.2), 86.0, 15.0, 9.0, z_nai, 3.5, 2.0, copper=True, fence=False, rh=3.6, eave=1.8, stairs=False)
    naihaiden_front("fh_naihaiden_porch", (49.0, 2.2), 86.0, 15.0, 9.0, z_nai)
    nagare("fh_honden", (62.5, 2.2), 86.0, 11.6, 8.0, gz(61, 2) + 0.6)
    hall("fh_gonden", (72.5, 21.0), 176.0, 7.4, 6.6, gz(72, 21), 3.0, 0.9, rh=2.4, eave=1.3)
    hall("fh_kagura", (52.5, -24.0), 356.0, 13.0, 9.6, gz(52, -24), 3.4, 1.0, open_=True, rh=3.2, eave=2.0)
    hall("fh_shinsen", (74.0, -31.0), 86.0, 13.0, 9.0, gz(74, -31), 3.0, 0.7, fence=False, rh=3.0, eave=1.6, stairs=False)
    hall("fh_juyosho", (39.0, 22.8), 356.0, 22.0, 5.4, gz(39, 23), 2.8, 0.5, copper=True, fence=False, rh=2.3, eave=1.5, stairs=False)
    for nm, at, bear, w, d in (("fh_office_a", (14.0, 72.0), 176.0, 44.0, 11.0), ("fh_office_b", (54.0, 82.0), 266.0, 30.0, 12.0), ("fh_office_c", (74.0, 57.0), 176.0, 20.0, 8.0)):
        hall(nm, at, bear, w, d, gz(*at), 3.2, 0.5, tile=True, rh=3.0, eave=1.2, fence=False, stairs=False)
    hall("fh_keigo", (-36.0, 22.0), 356.0, 14.0, 6.0, gz(-36, 21), 2.9, 0.5, copper=True, rh=2.3, eave=1.4, fence=False, stairs=False)
    hall("fh_temizu", (-14.5, 14.0), 356.0, 4.6, 3.6, gz(-14.5, 14), 2.6, 0.25, copper=True, open_=True, rh=1.5, eave=1.0, fence=False, stairs=False)
    hall("fh_haiden_kada", (15.0, -42.0), 356.0, 5.4, 4.4, gz(15, -42), 2.7, 0.8, rh=1.9, eave=1.1)
    hall("fh_okusha", (265.5, -67.8), 176.0, 11.0, 5.0, gz(262, -67), 2.8, 0.6, copper=False, open_=True, rh=2.4, eave=1.3)
    for x, y, bear in ((75.0, 43.0, 176), (83.0, 43.0, 176), (96.0, 42.0, 176), (104.0, 34.0, 266), (124.0, 27.0, 266), (292.0, 24.0, 266)):
        hall("fh_small", (x, y), float(bear), 2.2, 2.0, gz(x, y), 1.7, 0.7, copper=False, rh=1.1, eave=0.55, stairs=False)
    # racks of little votive torii beside the Okusha and the fork
    b = bmesh.new()
    for x0, y0, h in ((268.0, -61.5, 0.0), (180.5, -9.0, 2.5)):
        c, s = math.cos(h), math.sin(h)
        z0 = gz(x0, y0)
        prism(b, (x0 - 2.4 * c, y0 - 2.4 * s, z0 + 0.9), (x0 + 2.4 * c, y0 + 2.4 * s, z0 + 0.9), 0.05, n=6, mat=1)
        for e in (-2.4, 0, 2.4):
            prism(b, (x0 + e * c, y0 + e * s, z0 - 0.2), (x0 + e * c, y0 + e * s, z0 + 1.55), 0.05, n=6, mat=1)
        for i in range(15):
            u = -2.2 + i * 0.31
            for row in (0.95, 0.35):
                px, py = x0 + u * c, y0 + u * s
                q = lambda a, zz: (px + c * a, py + s * a, z0 + row + zz)
                for a in (-0.09, 0.09):
                    prism(b, q(a, 0), q(a * 0.94, 0.40), 0.018, n=5, mat=0)
                prism(b, q(-0.15, 0.40), q(0.15, 0.40), 0.03, n=4, mat=1, cap=True)
                prism(b, q(-0.12, 0.31), q(0.12, 0.31), 0.017, n=4, mat=0, cap=True)
    pf.mesh_obj("fs_votive_torii", b, [M["ver"], M["blk"]])


def great_torii(name, x, y):
    """The big torii in front of the Romon, and the first one by the road: same parts, a plain face."""
    if True:
        b = bmesh.new()
        T.torii(b, 7.0, 9.4, 0.40, sides=24, seed=5, marks=False, footing=False)
        # its black footings are tall drums
        for s in (-1, 1):
            prism(b, (0, s * 3.5, -0.4), (0, s * 3.47, 1.15), 0.62, 0.59, 24, T.BLK, cap=True)
        M_ = Matrix.Translation((x, y, gz(x, y))) @ Matrix.Rotation(math.radians(3.6), 4, "Z")
        bmesh.ops.transform(b, matrix=M_, verts=b.verts)
        pf.mesh_obj(name, b, [M["ver"], M["blk"], M["stone2"]])


def build(mp):
    """The landmark itself: the Romon, its steps and foxes, and the big torii. The rest is neighbours.py."""
    materials()
    bpy.app.driver_namespace["fushimi"] = globals()
    gate_front()
    great_torii("fi_torii", -28.0, -3.0)
    return {"height": 16.4}


def kimono_models():
    """A few people in kimono, and some in long winter coats: plain low figures with their own colours."""
    robes = [(0.35, 0.02, 0.03), (0.02, 0.05, 0.17), (0.50, 0.17, 0.22), (0.03, 0.14, 0.10), (0.62, 0.55, 0.44), (0.20, 0.04, 0.17), (0.04, 0.04, 0.05), (0.55, 0.25, 0.02)]
    sash = [(0.72, 0.50, 0.08), (0.70, 0.66, 0.58), (0.10, 0.02, 0.03), (0.60, 0.20, 0.03), (0.02, 0.05, 0.10), (0.75, 0.60, 0.20), (0.35, 0.03, 0.02), (0.05, 0.05, 0.05)]
    skin = mat("ft_skin", (0.55, 0.30, 0.19), 0.7)
    hair = mat("ft_hair", (0.010, 0.007, 0.005), 0.6)
    white = mat("ft_tabi", (0.75, 0.73, 0.68), 0.8)
    out = []
    for i, (rc, sc) in enumerate(zip(robes, sash)):
        b = bmesh.new()
        oval = lambda z, a, c: [V((c * math.cos(2 * math.pi * k / 10), a * math.sin(2 * math.pi * k / 10), z)) for k in range(10)]
        loft(b, [oval(0.09, 0.17, 0.13), oval(0.55, 0.16, 0.12), oval(0.90, 0.18, 0.13), oval(1.16, 0.17, 0.12), oval(1.38, 0.20, 0.11), oval(1.46, 0.07, 0.06)], 0)
        loft(b, [oval(0.94, 0.19, 0.14), oval(1.12, 0.188, 0.14)], 1)                      # the sash
        box(b, -0.19, -0.12, 0.95, -0.12, 0.12, 1.14, 1)                                   # its knot at the back
        for sd in (-1, 1):                                                                 # wide hanging sleeves, hands
            loft(b, [[V((-0.07, sd * 0.19, 0.86)), V((0.07, sd * 0.19, 0.86)), V((0.07, sd * 0.27, 0.86)), V((-0.07, sd * 0.27, 0.86))],
                     [V((-0.045, sd * 0.16, 1.38)), V((0.045, sd * 0.16, 1.38)), V((0.045, sd * 0.24, 1.38)), V((-0.045, sd * 0.24, 1.38))]], 0)
            box(b, -0.025, sd * 0.23 - 0.025, 0.74, 0.025, sd * 0.23 + 0.025, 0.87, 2)
            box(b, -0.05, sd * 0.08 - 0.045, 0.0, 0.10, sd * 0.08 + 0.045, 0.09, 4)        # white socks and sandals
        prism(b, (0, 0, 1.44), (0, 0, 1.53), 0.05, n=8, mat=2)
        lathe(b, [(0.02, 1.50), (0.085, 1.54), (0.105, 1.63), (0.08, 1.72), (0.02, 1.745)], 0.0, 0.0, 10, 2, True)
        lathe(b, [(0.10, 1.60), (0.118, 1.67), (0.095, 1.74), (0.02, 1.775)], -0.02, 0.0, 10, 3, True)
        if i % 2 == 0:
            lathe(b, [(0.02, 1.68), (0.06, 1.72), (0.05, 1.79), (0.01, 1.82)], -0.09, 0.0, 8, 3, True)      # hair put up
        me = bpy.data.meshes.new("ft_kimono_%d" % i)
        b.to_mesh(me)
        b.free()
        for m in (mat("ft_robe_%d" % i, rc, 0.85), mat("ft_sash_%d" % i, sc, 0.7), skin, hair, white):
            me.materials.append(m)
        out.append(me)
    return out


def kimonos():
    """Them walking to and fro on the approach and in the yards."""
    models = kimono_models()
    routes = [((-48, -14), (-34, -12), 5), ((-46, 8), (-34, 13), 4), ((-48, -1), (-31, -2), 3), ((-26, -13), (-22, 10), 4), ((-130, -12), (-84, -10), 10),
              ((-125, -7), (-90, -5), 8), ((4, -16), (14, -12), 3), ((30, -10), (36, -18), 5), ((6, 11), (22, 13), 4)]
    k = 0
    for (x0, y0), (x1, y1), n in routes:
        for i in range(n):
            u = rnd.uniform(-1.6, 1.6)
            dx, dy = x1 - x0, y1 - y0
            ln = math.hypot(dx, dy)
            ox, oy = -dy / ln * u, dx / ln * u
            path = [(x0 + dx * j / 8 + ox, y0 + dy * j / 8 + oy) for j in range(9)]
            path = [(x, y, gz(x, y) + 0.09) for x, y in path]
            o = bpy.data.objects.new("ft_kimono", models[k % len(models)])
            bpy.context.scene.collection.objects.link(o)
            pf.ride(o, path, mode="shuttle", speed=rnd.uniform(0.5, 0.8), s0=rnd.uniform(0, ln * 1.8), dwell=rnd.uniform(1, 5))
            k += 1
    pf.log("people: %d figures in kimono and long coats" % k)


def around(mp):
    """The shrine yards, halls, torii paths, forest and people."""
    precinct(mp)
    great_torii("fh_first_torii", -143.0, -10.6)
    torii_paths()
    forest(mp)
    kimonos()
    # people: on the front steps, the yard and far along the rows (none inside the hall interiors, none by the views' cameras)
    back = R.ROWS["back"]
    pf.walk([R.at(back, s)[:2] + (path_z(back, s),) for s in range(8, int((len(back) - 1) * 0.25) - 6, 3)], people=16, width=0.7)
    ap = R.ROWS["approach"]
    pf.walk([R.at(ap, s)[:2] + (path_z(ap, s),) for s in range(2, int((len(ap) - 1) * 0.25), 3)], people=14, width=0.9)
    mo = R.ROWS["mountain"]
    pf.walk([R.at(mo, s)[:2] + (path_z(mo, s),) for s in range(8, 200, 3)], people=14, width=0.8)
    for pts, n, w in (([(-150, -9), (-110, -8), (-75, -6)], 34, 5.0), ([(-42, -18), (-34, -8), (-33, 4), (-38, 17)], 24, 5.0), ([(-46, -4), (-40, -3), (-33, -3)], 8, 4.0),
                      ([(-7, -1), (3, -1), (9, 0)], 8, 3.0),
                      ([(6, -18), (10, -12), (28, -14), (40, -14)], 18, 3.0), ([(6, 13), (24, 13), (40, 14)], 14, 3.0), ([(44, 16), (64, 22), (68, 38), (96, 32)], 16, 1.6)):
        pf.walk([(x, y, gz(x, y) + 0.1) for x, y in pts], people=n, width=w)
    for i in range(16):
        x, y = rnd.uniform(-46, -30), rnd.uniform(-16, 14)
        if math.hypot(x + 28, y - 0.5) > 2 and abs(y + 1.5) > 3.0:
            pf.stand(x, y, gz(x, y) + 0.09, rnd.uniform(40, 140))
