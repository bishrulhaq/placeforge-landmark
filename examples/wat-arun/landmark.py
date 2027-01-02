"""Wat Arun, Bangkok: the central prang, its four corner prangs, four mondops and the walled court.
Modelled after refs/cc_02, cc_04, cc_16, cc_42, cc_45, cc_62. Central prang 66.8 m to the tip of the finial.
Local +x points to the river front (compass bearing 72, read from the map outline)."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V, Matrix
import pf_core as pf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import *

BEAR = 72.0
TURN = Matrix.Rotation(math.radians(90.0 - BEAR), 4, "Z")
H, HC = 66.8, 31.5
KEEP_OUT = [(0.0, 0.0, 48.0), (62, 24, 40), (95, -10, 38), (40, 68, 34), (120, -38, 25), (70, -40, 25)]      # the court and the open river lawn
rnd = random.Random(11)
MATS = None
(WHITE, SHADE, DARK, GREEN, BLUE, YEL, PINK, TERRA, OCHRE, GOLD, FIG, FIGG, RED, RAIL, TEAL, STEP, BACK) = range(17)


def materials():
    warm = (1.0, 0.72, 0.38)
    def m(n, c, rough=0.55, metal=0.0, k=0.0):
        return mat(n, c, rough, metal, warm if k else None, k)
    return [m("wa_white", (0.47, 0.455, 0.41), 0.55, k=0.62), m("wa_shade", (0.22, 0.215, 0.185), 0.65, k=0.4), m("wa_dark", (0.045, 0.043, 0.037), 0.8),
            m("wa_green", (0.10, 0.17, 0.12), 0.3, k=0.03), m("wa_blue", (0.10, 0.14, 0.21), 0.3, k=0.03), m("wa_yellow", (0.46, 0.35, 0.15), 0.35, k=0.1),
            m("wa_pink", (0.36, 0.21, 0.20), 0.35, k=0.07), m("wa_terra", (0.15, 0.055, 0.04), 0.6), m("wa_ochre", (0.30, 0.19, 0.09), 0.45, k=0.08),
            m("wa_gold", (0.80, 0.52, 0.11), 0.28, 0.85, 0.5), m("wa_figure", (0.42, 0.40, 0.34), 0.5, k=0.2), m("wa_figureg", (0.22, 0.26, 0.21), 0.45, k=0.06),
            m("wa_red", (0.14, 0.016, 0.012), 0.7), m("wa_rail", (0.27, 0.055, 0.04), 0.4), m("wa_tealwin", (0.02, 0.11, 0.095), 0.2), m("wa_step", (0.18, 0.165, 0.14), 0.8),
            m("wa_back", (0.085, 0.09, 0.07), 0.75, k=0.1)]


def ring(a, z, cx=0.0, cy=0.0, s=None):
    """A square of half side a with three redents at each corner, anticlockwise."""
    s = a * 0.085 if s is None else s
    q = [(a, -(a - 3 * s)), (a, a - 3 * s), (a - s, a - 3 * s), (a - s, a - 2 * s), (a - 2 * s, a - 2 * s), (a - 2 * s, a - s), (a - 3 * s, a - s)]
    out = []
    for k in range(4):
        c, sn = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
        out += [V((cx + x * c - y * sn, cy + x * sn + y * c, z)) for x, y in q]
    return out


def shell(bm, prof, cx=0.0, cy=0.0, cap=True):
    """One closed stepped body from [(z, half, material of the face that ends here), ...]."""
    R = [[bm.verts.new(p) for p in ring(a, z, cx, cy)] for z, a, _ in prof]
    n = len(R[0])
    for k in range(1, len(R)):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((R[k - 1][i], R[k - 1][j], R[k][j], R[k][i])).material_index = prof[k][2]
    if cap:
        bm.faces.new(R[-1]).material_index = WHITE
        bm.faces.new(R[0][::-1]).material_index = WHITE


def quad(bm, pts, m):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index = m


def tiles(bm, a, z, size, cols, cx=0.0, cy=0.0, gap=1.5, out=0.035, flower=True, shift=0):
    """A band of porcelain flowers (a diamond with a centre) round a redented square of half a."""
    pts = ring(a, z, cx, cy)
    k = shift
    size *= 0.72
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        d = q - p
        L = d.length
        if L < size * 0.9:
            continue
        t = d / L
        n = V((t.y, -t.x, 0))
        m = max(1, int(L / (size * gap * 1.35)))
        for j in range(m):
            if rnd.random() < 0.12:                           # pieces lost or plain
                k += 1
                continue
            c = p + t * (L * (j + 0.5 + rnd.uniform(-0.2, 0.2)) / m) + n * out + V((0, 0, rnd.uniform(-0.18, 0.18) * size))
            r = size / 2 * rnd.uniform(0.7, 1.25)
            u, w = t * r, V((0, 0, r))
            col = rnd.choice(cols) if rnd.random() < 0.55 else (WHITE, SHADE, FIG, DARK)[rnd.randrange(4)]
            if flower:                                        # eight petals, a centre, and a pair of leaves beside it
                quad(bm, [c + (t * math.cos(i_ * math.pi / 4) + V((0, 0, math.sin(i_ * math.pi / 4)))) * r * (0.92 if i_ % 2 == 0 else 0.62) for i_ in range(8)], col)
                e = n * 0.02
                quad(bm, [c + e - w * 0.36, c + e + u * 0.36, c + e + w * 0.36, c + e - u * 0.36], (YEL, PINK, WHITE, OCHRE)[k % 4])
                if L / m > size * 1.25:
                    b_ = c + t * (L / m * 0.5) + n * 0.012
                    quad(bm, [b_ - u * 0.5 + w * 0.75, b_ + w * 0.2, b_ + u * 0.1 + w * 0.05], GREEN)
                    quad(bm, [b_ + u * 0.5 - w * 0.75, b_ - w * 0.2, b_ - u * 0.1 - w * 0.05], GREEN)
                    quad(bm, [b_ - w * 0.62, b_ + u * 0.18 - w * 0.44, b_ - w * 0.26, b_ - u * 0.18 - w * 0.44], (BLUE, PINK, OCHRE)[k % 3])
            else:
                quad(bm, [c - w, c + u, c + w, c - u], col)
            k += 1


def slots(bm, a, z, w, h, cx=0.0, cy=0.0, gap=2.1, out=0.1):
    """A row of small dark hollows: the fine shadowed relief that reads on the real tower from across the river."""
    pts = ring(a, z, cx, cy)
    for i, p in enumerate(pts):
        d = pts[(i + 1) % len(pts)] - p
        L = d.length
        if L < w * 1.6:
            continue
        t = d / L
        nn = V((t.y, -t.x, 0))
        m = max(1, int(L / (w * gap)))
        for j in range(m):
            c = p + t * (L * (j + 0.5) / m) + nn * out
            u, v = t * (w / 2), V((0, 0, h * rnd.uniform(0.35, 0.5)))
            quad(bm, [c - u - v, c + u - v, c + v], DARK)


def tiers(bm, z0, z1, a0, a1, n, prof, cx=0.0, cy=0.0, tile=0.62, scale=1.0, flower=True):
    """n moulded tiers from half a0 at z0 to a1 at z1: base lip, frieze of flowers, shadow gap, cornice."""
    t = (z1 - z0) / n
    for i in range(n):
        z, a = z0 + t * i, a0 + (a1 - a0) * i / max(n, 1)
        b = a0 + (a1 - a0) * (i + 1) / n
        lip = 0.32 * scale
        prof += [(z, a + lip, WHITE), (z + 0.15 * t, a + lip, SHADE if i % 3 else FIGG), (z + 0.19 * t, a - 0.05, WHITE), (z + 0.62 * t, (a + b) / 2 - 0.1, WHITE if i % 3 != 2 else SHADE),
                 (z + 0.69 * t, (a + b) / 2 - 0.35 * scale, DARK), (z + 0.75 * t, (a + b) / 2 - 0.35 * scale, SHADE), (z + 0.80 * t, b + lip * 1.3, SHADE),
                 (z + 0.93 * t, b + lip * 1.3, WHITE), (z + t, b + lip * 0.6, SHADE)]
        slots(bm, (a + b) / 2 - 0.05, z + 0.5 * t, 0.26, 0.42 * t, cx, cy, 2.0, 0.09)
        cols = ((GREEN, YEL, BLUE, PINK), (BLUE, GREEN, PINK, GREEN), (GREEN, OCHRE, GREEN, BLUE))[i % 3]
        tiles(bm, (a + b) / 2 - 0.03, z + 0.40 * t, min(tile, 0.40 * t), cols, cx, cy, 1.35, 0.07, flower and z < 13.0, i)
        tiles(bm, (a + b) / 2 + 0.05, z + 0.24 * t, 0.07 * t + 0.07, (GREEN, OCHRE, GREEN, BLUE), cx, cy, 1.2, 0.05, False)
        tiles(bm, (a + b) / 2 - 0.1, z + 0.58 * t, 0.07 * t + 0.07, (BLUE, GREEN, PINK, GREEN), cx, cy, 1.2, 0.04, False)
        tiles(bm, b + lip * 1.3, z + 0.865 * t, min(tile * 0.5, 0.12 * t + 0.06), (GREEN, YEL, GREEN, PINK), cx, cy, 1.25, flower=False, shift=i)
        tiles(bm, a + lip, z + 0.075 * t, min(tile * 0.45, 0.13 * t + 0.04), (BLUE, YEL), cx, cy, 1.7, flower=False)


def figure(bm, p, n, h, m):
    """A small kneeling bearer with raised arms, facing n. h: its height."""
    t = V((-n.y, n.x, 0))
    def at(a, b, c):
        return p + t * (a * h) + n * (b * h) + V((0, 0, c * h))
    for s in (-1, 1):
        pf.beam(bm, at(s * 0.08, 0.0, 0.34), at(s * 0.22, 0.1, 0.06), h * 0.11, mat=m)
        pf.beam(bm, at(s * 0.22, 0.1, 0.08), at(s * 0.2, 0.06, 0.0), h * 0.1, mat=m)
        pf.beam(bm, at(s * 0.14, 0.02, 0.62), at(s * 0.33, 0.05, 0.72), h * 0.075, mat=m)
        pf.beam(bm, at(s * 0.33, 0.05, 0.72), at(s * 0.27, 0.0, 0.99), h * 0.065, mat=m)
    loft(bm, [[at(x * w, y * w * 0.7, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w in ((0.30, 0.13), (0.45, 0.10), (0.66, 0.16))], m)
    prism(bm, at(0, 0.01, 0.66), at(0, 0.02, 0.80), h * 0.085, h * 0.08, 6, mat=FIG, smooth=False, cap=True)
    prism(bm, at(0, 0.02, 0.80), at(0, 0.02, 1.0), h * 0.085, h * 0.008, 6, mat=GOLD if m == FIGG else FIGG, smooth=False, cap=True)


def figure_row(bm, a, z, h, cx=0.0, cy=0.0, gap=0.72, out=0.26):
    pts = ring(a, z, cx, cy)
    k = 0
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        d = q - p
        L = d.length
        if L < h * 0.55:
            continue
        t = d / L
        n = V((t.y, -t.x, 0))
        m = max(1, int(L / (h * gap)))
        for j in range(m):
            figure(bm, p + t * (L * (j + 0.5) / m) + n * out, n, h, (FIGG, FIGG, FIG)[k % 3])
            k += 1


def figband(bm, z0, z1, a, prof, cx=0.0, cy=0.0, h=None):
    """A ledge carrying a row of bearers under the next cornice."""
    h = h or (z1 - z0) * 0.86
    prof += [(z0, a + 0.95, WHITE), (z0 + 0.06, a + 0.95, WHITE), (z0 + 0.061, a, WHITE), (z1 - (z1 - z0) * 0.12, a, BACK), (z1 - (z1 - z0) * 0.1, a + 0.85, SHADE), (z1, a + 0.85, SHADE)]
    figure_row(bm, a, z0 + 0.06, h, cx, cy, out=0.34)
    tiles(bm, a + 0.95, z0 + 0.03, 0.06, (YEL,), cx, cy, 6.0, flower=False)
    tiles(bm, a + 0.85, z1 - (z1 - z0) * 0.05, (z1 - z0) * 0.09, (YEL, PINK, GREEN), cx, cy, 2.4, flower=False)


def finial_post(bm, x, y, z, s=1.0):
    """The red-brown lotus-bud finial on a balustrade post."""
    lathe(bm, [(0.16 * s, z), (0.44 * s, z + 0.08 * s), (0.46 * s, z + 0.34 * s), (0.25 * s, z + 0.46 * s), (0.33 * s, z + 0.6 * s), (0.14 * s, z + 0.76 * s), (0.18 * s, z + 0.88 * s), (0.03, z + 1.15 * s)], x, y, n=8, mat=TERRA, smooth=False)


def balustrade(bm, a, z, cx=0.0, cy=0.0, h=1.15, every=2.4, skip=()):
    """Posts with finials, a top rail, and a pierced porcelain screen between them. skip: half widths of the stair gaps."""
    pts = ring(a, z, cx, cy)
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        d = q - p
        L = d.length
        t = d / L
        n = V((t.y, -t.x, 0))
        m = max(1, int(round(L / every)))
        axis_face = i % 7 == 0
        for j in range(m):
            u, w = p + t * (L * j / m), p + t * (L * (j + 1) / m)
            mid = (u + w) / 2 - V((cx, cy, z))
            if skip and axis_face and min(abs(mid.x), abs(mid.y)) < skip[0] + L / m / 2:
                continue
            ui, wi = u - n * 0.22, w - n * 0.22
            pf.beam(bm, ui + V((0, 0, h * 0.94)), wi + V((0, 0, h * 0.94)), 0.22, 0.14, mat=WHITE)
            pf.beam(bm, ui + V((0, 0, h * 0.09)), wi + V((0, 0, h * 0.09)), 0.24, 0.2, mat=WHITE)
            k = max(2, int((L / m) / 0.42))
            for s in range(k):
                b0, b1 = ui.lerp(wi, s / k), ui.lerp(wi, (s + 1) / k)
                pf.beam(bm, b0 + V((0, 0, h * 0.16)), b1 + V((0, 0, h * 0.88)), 0.07, mat=SHADE)
                pf.beam(bm, b0 + n * 0.02 + V((0, 0, h * 0.88)), b1 + n * 0.02 + V((0, 0, h * 0.16)), 0.06, mat=SHADE)
            box(bm, ui.x - 0.2, ui.y - 0.2, ui.x + 0.2, ui.y + 0.2, z, z + h * 1.06, WHITE)
            finial_post(bm, ui.x, ui.y, z + h * 1.06, 0.78)
            for c, col in ((0.35, GREEN), (0.62, YEL), (0.85, BLUE)):
                e = ui + n * 0.23 + V((0, 0, h * c))
                quad(bm, [e - V((0, 0, 0.12)), e + t * 0.11, e + V((0, 0, 0.12)), e - t * 0.11], col)


def stair(bm, ang, r0, r1, z0, z1, w, cx=0.0, cy=0.0, rise=0.3, side=0.0):
    """A solid steep flight on the side at `ang` degrees: foot at radius r0, top at r1, with porcelain stringers."""
    d = V((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0))
    t = V((-d.y, d.x, 0))
    o = V((cx, cy, 0)) + t * side
    n = max(2, int((z1 - z0) / rise))
    prof = [(r0, z0)]
    for i in range(n):
        a, b = r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n
        prof += [(a, z0 + (z1 - z0) * (i + 1) / n), (b, z0 + (z1 - z0) * (i + 1) / n)]
    prof += [(r1 - 0.5, z1), (r1 - 0.5, z0)]
    A = [bm.verts.new(o + d * r + t * (-w / 2) + V((0, 0, z))) for r, z in prof]
    B = [bm.verts.new(o + d * r + t * (w / 2) + V((0, 0, z))) for r, z in prof]
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        tread = i < len(prof) - 3 and abs(prof[i][1] - prof[j][1]) < 1e-6
        bm.faces.new((A[i], B[i], B[j], A[j])).material_index = STEP if tread else WHITE
    bm.faces.new(A).material_index = WHITE
    bm.faces.new(B[::-1]).material_index = WHITE
    for s in (-1, 1):
        e = t * (s * (w / 2 + 0.22))
        sec = [(r0 + 0.25, z0), (r0 + 0.25, z0 + 0.7), (r1, z1 + 0.85), (r1 - 0.5, z1 + 0.85), (r1 - 0.5, z0)]
        R = [[o + d * r + e + t * k + V((0, 0, z)) for r, z in sec] for k in (-0.22, 0.22)]
        loft(bm, R, WHITE)
        for i in range(int((z1 - z0) / 0.9)):
            u = (i + 0.5) / int((z1 - z0) / 0.9)
            c = o + d * (r0 + (r1 - r0) * u + 0.35) + t * (s * (w / 2 + 0.22)) + V((0, 0, z0 + (z1 - z0) * u + 0.4))
            quad(bm, [c + t * 0.24, c + V((0, 0, 0.28)), c - t * 0.24, c - V((0, 0, 0.28))], (GREEN, BLUE, YEL, PINK)[i % 4])
        zz = z0 + 0.6                                                   # tile courses on the side of the stair's body
        e2 = t * (s * (w / 2 + 0.46))
        while zz < z1 - 0.5:
            ra, rb = r0 + (r1 - r0) * (zz - z0) / (z1 - z0) + 0.05, r1 - 0.45
            m_ = max(1, int((ra - rb) / 0.55))
            quad(bm, [o + d * ra + e2 + V((0, 0, zz - 0.32)), o + d * rb + e2 + V((0, 0, zz - 0.32)), o + d * rb + e2 + V((0, 0, zz - 0.2)), o + d * ra + e2 + V((0, 0, zz - 0.2))][::s], (GREEN, OCHRE)[int(zz) % 2])
            for i in range(m_):
                c = o + d * (rb + (ra - rb) * (i + 0.5) / m_) + e2 + V((0, 0, zz + 0.12))
                quad(bm, [c + d * 0.19, c + V((0, 0, 0.22)), c - d * 0.19, c - V((0, 0, 0.22))][::s], (GREEN, YEL, BLUE, PINK)[(i + int(zz * 2)) % 4])
            zz += 0.95
        finial_post(bm, (o + d * (r0 + 0.25) + e).x, (o + d * (r0 + 0.25) + e).y, z0 + 0.68, 0.8)


def gable(bm, c, n, w, h, m0=GREEN, m1=GOLD, depth=0.35):
    """A pointed Thai pediment with its flame edge: c at the middle of its foot, n outward."""
    t = V((-n.y, n.x, 0))
    def pt(a, b, d):
        return c + t * a + V((0, 0, b)) + n * d
    tri = [(-w / 2, 0), (w / 2, 0), (0, h)]
    loft(bm, [[pt(a, b, d) for a, b in tri] for d in (-0.2, depth)], WHITE)
    quad(bm, [pt(a * 0.62, b * 0.62 + h * 0.08, depth + 0.02) for a, b in tri[:2]] + [pt(0, h * 0.70, depth + 0.02)], m0)
    quad(bm, [pt(-w * 0.09, h * 0.22, depth + 0.04), pt(w * 0.09, h * 0.22, depth + 0.04), pt(0, h * 0.48, depth + 0.04)], m1)
    for s in (-1, 1):
        pf.beam(bm, pt(s * w / 2 * 1.04, -0.05, depth), pt(0, h * 1.03, depth), w * 0.055, mat=m0)
        pf.beam(bm, pt(s * w / 2 * 1.04, -0.05, depth), pt(s * w / 2 * 1.2, h * 0.2, depth), w * 0.045, mat=m1)
        for k in (0.25, 0.5, 0.75):
            q = (s * w / 2 * (1 - k), h * k)
            pf.beam(bm, pt(q[0], q[1], depth), pt(q[0] + s * w * 0.07, q[1] + h * 0.09, depth), w * 0.028, mat=m1)
    pf.beam(bm, pt(0, h, depth), pt(0, h * 1.25, depth), w * 0.035, mat=m1)


def niche(bm, cx, cy, ang, a, z0, w, h, mount):
    """A porch on a prang: pilasters, a dark red opening with a small white rider, and a double gable."""
    n = V((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0))
    t = V((-n.y, n.x, 0))
    o = V((cx, cy, z0)) + n * a
    def pt(x, z, d):
        return o + t * x + V((0, 0, z)) + n * d
    def blk(x0, x1, za, zb, d0, d1, m):
        loft(bm, [[pt(x0, z, d0), pt(x1, z, d0), pt(x1, z, d1), pt(x0, z, d1)][::-1] for z in (za, zb)], m)
    blk(-w / 2 - w * 0.22, w / 2 + w * 0.22, -0.45, 0.0, -0.4, 0.95, WHITE)
    quad(bm, [pt(-w * 0.3, 0.02, 0.06), pt(w * 0.3, 0.02, 0.06), pt(w * 0.3, h * 0.78, 0.06), pt(-w * 0.3, h * 0.78, 0.06)], RED)
    for s in (-1, 1):
        x = s * w * 0.41
        blk(x - w * 0.09, x + w * 0.09, 0.0, h * 0.8, -0.3, 0.55, WHITE)
        for i in range(6):
            c = pt(x, h * (0.08 + 0.13 * i), 0.57)
            quad(bm, [c - V((0, 0, h * 0.035)), c + t * w * 0.055, c + V((0, 0, h * 0.035)), c - t * w * 0.055], (GREEN, YEL, BLUE, PINK)[i % 4])
    blk(-w * 0.56, w * 0.56, h * 0.8, h * 0.9, -0.3, 0.75, WHITE)
    blk(-w * 0.58, w * 0.58, h * 0.83, h * 0.87, -0.32, 0.8, GREEN)
    gable(bm, pt(0, h * 0.9, 0.4), n, w * 1.15, h * 0.42)
    gable(bm, pt(0, h * 1.14, 0.12), n, w * 0.75, h * 0.3)
    # the rider: a white mount with a small seated figure
    s = h * 0.62 / 3.0
    c = pt(0, 0.0, 0.42)
    for x in (-0.35, 0.35):
        for d in (-0.15, 0.25):
            prism(bm, c + t * x * s + n * d * s, c + t * x * s + n * d * s + V((0, 0, 0.95 * s)), 0.15 * s, n=6, mat=FIG, cap=True)
    prism(bm, c + V((0, 0, 1.2 * s)) - n * 0.25 * s, c + V((0, 0, 1.3 * s)) + n * 0.35 * s, 0.52 * s, 0.45 * s, 8, mat=FIG, cap=True)
    heads = (-0.32, 0.0, 0.32) if mount == "elephant" else (0.0,)
    for x in heads:
        head = c + t * x * s + n * 0.55 * s + V((0, 0, 1.65 * s))
        prism(bm, head, head + n * 0.2 * s + V((0, 0, 0.15 * s)), 0.24 * s, n=7, mat=FIG, cap=True)
        prism(bm, head + n * 0.15 * s, head + n * 0.3 * s - V((0, 0, (0.75 if mount == "elephant" else 0.2) * s)), 0.1 * s, 0.05 * s, 6, mat=FIG, cap=True)
    figure(bm, c + V((0, 0, 1.6 * s)), n, 1.35 * s, FIG)


def cob(bm, cx, cy, z0, z1, r0, n_tiers, ribs=24):
    """The ribbed maize-cob top: tiers of leaf-shaped niches round a slightly swelling shaft, closed by a dome."""
    n = ribs * 4
    mod = (1.0, 1.085, 1.085, 1.0)
    def rr(u):                                                  # radius up the cob: nearly straight, rounding in at the top
        return r0 * (1.0 - 0.06 * u - 0.30 * u ** 5)
    t = (z1 - z0) / n_tiers
    prof = []
    for i in range(n_tiers):
        z, u = z0 + t * i, i / n_tiers
        a, b = rr(u), rr((i + 1) / n_tiers)
        prof += [(z, a * 1.07, SHADE), (z + t * 0.12, a * 1.07, (OCHRE, PINK)[i % 2]), (z + t * 0.16, a, DARK), (z + t * 0.9, b * 0.965, WHITE), (z + t, b * 0.94, DARK)]
    top = rr(1.0)
    dh = top * 0.95
    prof += [(z1 + dh * math.sin(math.pi / 2 * k / 5), top * math.cos(math.pi / 2 * k / 5) + 0.06, WHITE) for k in range(1, 6)]
    R = [[bm.verts.new((cx + r * mod[i % 4] * math.cos(2 * math.pi * i / n), cy + r * mod[i % 4] * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for z, r, _ in prof]
    for k in range(1, len(R)):
        for i in range(n):
            j = (i + 1) % n
            m = prof[k][2]
            if m == WHITE and i % 4 == 3:
                m = SHADE
            bm.faces.new((R[k - 1][i], R[k - 1][j], R[k][j], R[k][i])).material_index = m
    bm.faces.new(R[-1]).material_index = WHITE
    bm.faces.new(R[0][::-1]).material_index = WHITE
    for i in range(n_tiers):                                    # a pointed antefix on every rib of every tier
        z = z0 + t * i + t * 0.14
        a = rr(i / n_tiers) * 1.085
        for k in range(ribs):
            ang = 2 * math.pi * (4 * k + 1.5) / n
            d = V((math.cos(ang), math.sin(ang), 0))
            tv = V((-d.y, d.x, 0))
            wid = a * math.pi / ribs * 0.62
            c = V((cx, cy, z)) + d * (a + 0.07)
            quad(bm, [c - tv * wid, c + tv * wid, c + tv * wid * 0.8 + V((0, 0, t * 0.45)), c + V((0, 0, t * 0.78)) - d * 0.02, c - tv * wid * 0.8 + V((0, 0, t * 0.45))], WHITE)
            c2 = c + d * 0.02 + V((0, 0, t * 0.12))
            quad(bm, [c2 - tv * wid * 0.45, c2 + tv * wid * 0.45, c2 + V((0, 0, t * 0.36))], (GREEN, YEL, BLUE, PINK, GREEN, OCHRE)[(k + i) % 6])
    return z1 + dh


def trident(bm, cx, cy, z, top):
    """The gilded finial: a staff with three crowns of upturned prongs and a small tip."""
    h = top - z
    prism(bm, (cx, cy, z - 0.25), (cx, cy, top - 0.12), h * 0.035, h * 0.018, 8, mat=GOLD, cap=True)
    for i, (f, reach) in enumerate(((0.12, 0.27), (0.36, 0.21), (0.58, 0.15))):
        for k in range(4):
            d = pol(1.0, 90 * k + (45 if i == 1 else 0) + 72 - 90)
            p = V((cx, cy, z + h * f))
            a = p + d * h * reach * 0.75 + V((0, 0, h * 0.06))
            b = p + d * h * reach + V((0, 0, h * 0.22))
            pf.beam(bm, p, a, h * 0.045, mat=GOLD)
            pf.beam(bm, a, b, h * 0.03, mat=GOLD)
    lathe(bm, [(0.02, top - h * 0.2), (h * 0.06, top - h * 0.14), (h * 0.02, top - h * 0.08), (h * 0.035, top - h * 0.05), (0.015, top)], cx, cy, n=8, mat=GOLD)


def central(bm):
    prof = [(0.0, 19.4, WHITE), (0.5, 19.4, WHITE), (0.5, 18.7, SHADE), (2.4, 18.7, WHITE), (2.4, 19.2, SHADE), (3.0, 19.2, WHITE), (3.0, 17.6, WHITE)]
    tiers(bm, 3.0, 8.6, 17.4, 15.7, 5, prof, tile=0.8, scale=0.85)
    figband(bm, 8.6, 11.0, 14.9, prof, h=2.0)
    tiers(bm, 11.0, 12.6, 15.2, 14.8, 2, prof, tile=0.6, scale=0.6)
    prof += [(12.6, 16.0, SHADE), (13.0, 16.0, SHADE), (13.0, 14.0, WHITE)]
    tiers(bm, 13.0, 16.8, 13.9, 12.7, 4, prof, tile=0.7, scale=0.7)
    figband(bm, 16.8, 19.0, 11.8, prof, h=1.85)
    tiers(bm, 19.0, 22.6, 12.1, 10.6, 4, prof, tile=0.65, scale=0.65)
    prof += [(22.6, 12.4, SHADE), (23.0, 12.4, SHADE), (23.0, 10.2, WHITE)]
    tiers(bm, 23.0, 25.4, 10.0, 8.9, 3, prof, tile=0.65, scale=0.6)
    figband(bm, 25.4, 27.2, 7.9, prof, h=1.55)
    prof += [(27.2, 9.0, SHADE), (27.6, 9.0, SHADE), (27.6, 7.4, WHITE)]
    figband(bm, 27.6, 29.6, 6.4, prof, h=1.6)
    tiers(bm, 29.6, 33.6, 6.7, 5.7, 5, prof, tile=0.6, scale=0.55)
    # the tall storey of the four porches
    prof += [(33.6, 5.9, SHADE), (34.2, 5.9, TERRA), (34.2, 5.45, WHITE), (41.8, 5.05, WHITE), (42.0, 5.6, SHADE), (42.5, 5.6, WHITE), (42.5, 4.9, DARK),
             (43.2, 4.9, SHADE), (43.4, 5.3, TERRA), (44.0, 5.3, WHITE), (44.0, 4.3, WHITE)]
    figband(bm, 44.0, 45.8, 3.4, prof, h=1.45)
    prof += [(45.8, 4.0, WHITE), (46.2, 4.0, TERRA), (46.2, 3.5, SHADE), (46.8, 3.4, WHITE), (46.8, 2.9, DARK)]
    shell(bm, prof)
    for i in range(14):
        z = 34.8 + 0.49 * i
        tiles(bm, 5.45 - 0.4 * (z - 34.2) / 7.6, z, 0.36, (GREEN, BLUE, PINK, YEL), out=0.04, gap=1.3)
    for i, p in enumerate(ring(5.43, 34.2)):                                   # slim pilaster strips at the redents
        pf.beam(bm, p, V((p.x * 0.927, p.y * 0.927, 41.8)), 0.26, mat=WHITE)
    for k in range(4):
        niche(bm, 0, 0, 90 * k, 5.05, 34.8, 3.0, 5.0, "elephant")
        d = pol(5.4, 45 + 90 * k)                                  # four little prangs at the shoulders
        lathe(bm, [(0.7, 44.0), (0.7, 44.4), (0.5, 44.6), (0.6, 44.9), (0.5, 45.1), (0.54, 47.4), (0.42, 48.3), (0.18, 48.8)], d.x, d.y, n=12, mat=WHITE, smooth=False)
        for z in (45.6, 46.4, 47.2):
            lathe(bm, [(0.54, z), (0.6, z + 0.12), (0.54, z + 0.24)], d.x, d.y, n=12, mat=SHADE, smooth=False)
        trident(bm, d.x, d.y, 48.75, 50.1)
    top = cob(bm, 0, 0, 46.8, 61.0, 2.6, 13, 22)
    trident(bm, 0, 0, top, H)
    # terraces: screens, red finials, the steep stairs on all four sides
    balustrade(bm, 18.9, 3.0, h=1.25, every=2.7, skip=(2.0,))
    balustrade(bm, 15.85, 13.0, h=1.05, every=2.3, skip=(1.7,))
    balustrade(bm, 12.2, 23.0, h=1.0, every=2.0, skip=(1.4,))
    balustrade(bm, 8.85, 27.6, h=0.9, every=1.7, skip=(1.1,))
    for k in range(4):
        stair(bm, 90 * k, 19.9, 16.0, 3.0, 13.0, 2.5)
        stair(bm, 90 * k, 16.4, 12.3, 13.0, 23.0, 2.3)
        stair(bm, 90 * k, 12.4, 8.9, 23.0, 27.6, 1.8)
        niche(bm, 0, 0, 90 * k, 6.45, 30.0, 1.8, 2.8, "horse")      # the little porch above the top flight


def corner(bm, cx, cy, face):
    prof = [(0.0, 3.9, WHITE), (0.45, 3.9, WHITE), (0.45, 3.65, SHADE), (1.0, 3.65, SHADE), (1.0, 3.4, WHITE), (2.4, 3.4, WHITE), (2.4, 3.65, SHADE), (2.8, 3.65, WHITE), (2.8, 3.3, WHITE)]
    figband(bm, 2.8, 4.2, 2.7, prof, cx, cy, h=1.15)
    tiers(bm, 4.2, 8.4, 3.1, 2.6, 5, prof, cx, cy, tile=0.45, scale=0.55)
    figband(bm, 8.4, 9.6, 2.15, prof, cx, cy, h=1.0)
    tiers(bm, 9.6, 11.8, 2.5, 2.25, 3, prof, cx, cy, tile=0.42, scale=0.45)
    prof += [(11.8, 2.5, SHADE), (12.2, 2.5, SHADE), (12.2, 2.1, WHITE), (17.6, 1.95, WHITE), (17.8, 2.3, SHADE), (18.2, 2.3, WHITE), (18.2, 1.7, DARK),
             (18.9, 1.7, TERRA), (19.1, 2.05, TERRA), (19.5, 2.05, WHITE), (19.5, 1.75, SHADE), (20.0, 1.7, WHITE)]
    shell(bm, prof, cx, cy)
    for i in range(10):
        z = 12.7 + 0.48 * i
        tiles(bm, 2.12 - 0.15 * (z - 12.2) / 5.4, z, 0.3, (GREEN, PINK, BLUE, YEL), cx, cy, 1.3, 0.03)
    for k in range(4):
        niche(bm, cx, cy, 90 * k, 1.9, 12.8, 1.35, 3.3, "horse")
        d = pol(1, 90 * k)                                        # blind arches with a figure round the foot
        c = V((cx, cy, 1.05)) + d * 3.42
        t = V((-d.y, d.x, 0))
        for s in (-1.8, 0.0, 1.8):
            o = c + t * s
            pts = [o + t * a + V((0, 0, b)) for a, b in ((-0.45, 0), (0.45, 0), (0.45, 0.8), (0.26, 1.08), (0, 1.25), (-0.26, 1.08), (-0.45, 0.8))]
            quad(bm, pts, SHADE)
            for u, v in zip(pts[1:], pts[2:] + pts[:1]):
                pf.beam(bm, u + d * 0.03, v + d * 0.03, 0.08, mat=DARK)
            figure(bm, o + d * 0.17, d, 0.8, FIG)
    top = cob(bm, cx, cy, 20.0, 27.6, 1.56, 10, 18)
    trident(bm, cx, cy, top, HC)


def mondop(bm, ang):
    """The small cross-shaped pavilion in the middle of a side, on a tall base, with gables and a slim spire."""
    d = pol(1, ang)
    t = V((-d.y, d.x, 0))
    cx, cy = d.x * 23.4, d.y * 23.4
    prof = [(0.0, 3.9, WHITE), (0.5, 3.9, WHITE), (0.5, 3.55, SHADE), (3.4, 3.4, WHITE), (3.4, 3.8, GREEN), (3.8, 3.8, WHITE), (3.8, 3.2, WHITE)]
    figband(bm, 3.8, 5.2, 2.7, prof, cx, cy, h=1.15)
    prof += [(5.2, 3.55, WHITE), (5.6, 3.55, OCHRE), (5.6, 3.1, SHADE), (6.6, 3.1, WHITE), (6.6, 3.45, GREEN), (7.0, 3.45, WHITE), (7.0, 2.7, WHITE),
             (12.6, 2.6, WHITE), (12.8, 3.0, GREEN), (13.4, 3.0, WHITE), (13.4, 2.5, OCHRE)]
    a, z = 2.5, 14.6
    for i in range(6):                                          # the stepped roof under the spire
        prof += [(z, a, SHADE), (z + 0.2, a + 0.22, (GOLD, GREEN)[i % 2]), (z + 0.38, a + 0.18, WHITE), (z + 0.38, a * 0.82, GOLD)]
        a, z = a * 0.80, z + 0.75
    shell(bm, prof, cx, cy)
    for zz in (1.4, 2.4, 6.1):
        tiles(bm, 3.47 - 0.05 * zz if zz < 4 else 3.1, zz, 0.42, (GREEN, YEL, BLUE, PINK), cx, cy, 1.4, 0.05)
    for z2 in [7.5 + 0.7 * i for i in range(7)]:
        tiles(bm, 2.69, z2, 0.3, (BLUE, GREEN, PINK, YEL), cx, cy, 1.9, 0.04)
    for k in range(4):
        n = pol(1, ang + 90 * k)
        tv = V((-n.y, n.x, 0))
        o = V((cx, cy, 7.6)) + n * 2.78
        quad(bm, [o - tv * 0.75, o + tv * 0.75, o + tv * 0.75 + V((0, 0, 4.1)), o - tv * 0.75 + V((0, 0, 4.1))], TEAL)
        for s in (-0.78, -0.26, 0.26, 0.78):
            pf.beam(bm, o + tv * s + n * 0.05, o + tv * s + n * 0.05 + V((0, 0, 4.1)), 0.1, mat=GOLD if abs(s) > 0.5 else GREEN)
        for s in (0.0, 1.4, 2.8, 4.1):
            pf.beam(bm, o - tv * 0.8 + n * 0.06 + V((0, 0, s)), o + tv * 0.8 + n * 0.06 + V((0, 0, s)), 0.1, mat=GOLD)
        for s in (-1.15, 1.15):
            pf.beam(bm, o + tv * s - V((0, 0, 0.6)), o + tv * s + V((0, 0, 5.2)), 0.34, mat=WHITE)
        gable(bm, V((cx, cy, 13.4)) + n * 2.75, n, 4.4, 2.6)
        gable(bm, V((cx, cy, 14.9)) + n * 1.95, n, 2.9, 1.8)
    lathe(bm, [(0.75, z - 0.05), (0.42, z + 0.5), (0.5, z + 0.7), (0.28, z + 1.4), (0.34, z + 1.6), (0.14, z + 2.8), (0.2, z + 3.0), (0.07, z + 4.6), (0.12, z + 4.8), (0.015, z + 6.0)], cx, cy, n=10, mat=FIGG)
    lathe(bm, [(0.2, z + 3.9), (0.13, z + 4.7), (0.18, z + 4.9), (0.02, z + 6.1)], cx, cy, n=8, mat=GOLD)
    for s in (-5.45, 5.45):                                        # steps on both sides of it, up to the first terrace
        stair(bm, ang, 25.4, 19.95, 0.0, 3.0, 2.0, side=s, rise=0.22)


def build(mp):
    global MATS
    MATS = materials()
    def finish(name, bm):
        bmesh.ops.transform(bm, matrix=TURN, verts=bm.verts)
        return pf.mesh_obj(name, bm, MATS)
    bm = bmesh.new()
    central(bm)
    finish("wa_central", bm)
    i = 0
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        bm = bmesh.new()
        corner(bm, 22.5 * sx, 22.5 * sy, i)
        finish("wa_corner%d" % i, bm)
        i += 1
    for k in range(4):
        bm = bmesh.new()
        mondop(bm, 90 * k)
        finish("wa_mondop%d" % k, bm)
    # visitors on the lowest terrace only (the upper stairs are closed)
    def w(x, y, z):
        p = TURN @ V((x, y, z))
        return (p.x, p.y, p.z)
    for sx, sy in ((1, 0), (0, 1), (0, -1), (-1, 0)):
        u, t = V((sx, sy, 0)), V((-sy, sx, 0))
        for s in (-1, 1):
            a, b = u * 17.9 + t * s * 3.0, u * 17.9 + t * s * 11.5
            pf.walk([w(a.x, a.y, 3.0), w(b.x, b.y, 3.0)], 4 if sx == 1 else 2, 0.8)
    return {"height": H, "measures": {"corner_height": HC, "base_side": 38.8, "corner_spacing": 45.0}}
