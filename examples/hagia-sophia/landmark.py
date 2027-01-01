"""Hagia Sophia, Istanbul, after refs/cc_01, cc_07 and cc_17 (the side to the square). Dome top 55.6 m, minarets about 60 m.
Local +y points to the apse (south-east), local +x to the square with the sultans' tombs."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "place.json")))["landmark"]
BEAR, AT = float(P.get("bearing", 123.7)), tuple(P.get("centre", (0.0, 0.0)))
H = 55.6
MIN = P.get("minarets") or [(-36, -41), (36, -41), (-36, 41), (36, 41)]
KEEP_OUT = [(AT[0], AT[1], 50.0)]
PINK, CREAM, ASHLAR, BRICKW, LEAD, LEAD2, LEAD3, DARK, WIN, LATT, STONE, BRICK, GOLD, RED, MARBLE, TILE, SPIRE = range(17)
SHEETS = (LEAD, LEAD, LEAD2, LEAD2, LEAD3)
rnd = random.Random(7)


def arch_win(bm, x, y, z, w, h, nx, ny, m=WIN, frame=None, bars=0):
    """A round-headed window on a wall with outward normal (nx, ny): an optional pale surround and a lattice of bars."""
    n, t, o = V((nx, ny, 0)).normalized(), V((-ny, nx, 0)).normalized(), V((x, y, z))

    def leaf(w, h, z0, d0, d1, m):
        pts = [(-w / 2, z0), (w / 2, z0)] + [(w / 2 * math.cos(math.pi * i / 8), h - w / 2 + w / 2 * math.sin(math.pi * i / 8)) for i in range(9)]
        loft(bm, [[o + t * a + V((0, 0, c)) + n * d for a, c in pts] for d in (d0, d1)], m)
    if frame is not None:
        leaf(w + 0.7, h + 0.4, -0.25, -0.05, 0.12, frame)
    leaf(w, h, 0.0, -0.05, 0.2, m)
    if bars:
        def bar(a0, c0, a1, c1):
            q = [(a0, c0), (a1, c0), (a1, c1), (a0, c1)]
            f = bm.faces.new([bm.verts.new(o + t * a + V((0, 0, c)) + n * 0.26) for a, c in q])
            f.material_index = LATT
        b = 0.11
        for i in range(1, bars + 1):
            a = -w / 2 + w * i / (bars + 1)
            bar(a - b / 2, 0, a + b / 2, h - w / 2 + math.sqrt(max(0, w * w / 4 - a * a)))
        k = max(2, int(h / 0.75))
        for i in range(1, k):
            c = h * i / k
            e = w / 2 if c < h - w / 2 else math.sqrt(max(0, w * w / 4 - (c - h + w / 2) ** 2))
            bar(-e, c - b / 2, e, c + b / 2)


def cap(bm, cx, cy, z, r, h, n=64, k=9, a0=0.0, a1=360.0, ribs=0, m=SHEETS, tip=0.05):
    """A lead dome that is a slice of a sphere (rim radius r, rise h), laid in sheets of slightly different grey, with standing seams."""
    R = (r * r + h * h) / (2 * h)
    t0 = math.asin(min(1.0, r / R)) if h < r else math.pi - math.asin(min(1.0, r / R))
    full = abs(a1 - a0 - 360) < 1e-6
    prof = [(max(tip, R * math.sin(t0 * (1 - i / k))), z + h - R + R * math.cos(t0 * (1 - i / k))) for i in range(k + 1)]
    c = n if full else n + 1
    ring = [[bm.verts.new(V((cx, cy, zz)) + pol(rr, a0 + (a1 - a0) * i / n)) for i in range(c)] for rr, zz in prof]
    for A, B in zip(ring, ring[1:]):
        for i in range(n):
            j = (i + 1) % c
            f = bm.faces.new((A[i], A[j], B[j], B[i]))
            f.material_index, f.smooth = rnd.choice(m), True
    for i in range(ribs if full else ribs + 1):
        d = pol(1, a0 + (a1 - a0) * i / ribs)
        pts = [V((cx + d.x * (rr + 0.02), cy + d.y * (rr + 0.02), zz + 0.04)) for rr, zz in prof[:-1]]
        for u, v in zip(pts, pts[1:]):
            pf.beam(bm, u, v, 0.16, mat=LEAD3)


def finial(bm, x, y, z, s=1.0):
    """The gilded alem: a ribbed bulb, then balls up a thin stem."""
    lathe(bm, [(0.12 * s, z - 0.3), (1.0 * s, z + 0.1), (1.15 * s, z + 0.6 * s), (0.75 * s, z + 1.2 * s), (0.2 * s, z + 1.7 * s), (0.42 * s, z + 2.0 * s), (0.16 * s, z + 2.4 * s),
               (0.32 * s, z + 2.8 * s), (0.12 * s, z + 3.1 * s), (0.24 * s, z + 3.5 * s), (0.04, z + 4.4 * s)], x, y, n=14, mat=GOLD)


def barrel(bm, x0, x1, y, z, r, rise, wall, roof=None, n=14):
    """A vault from x0 to x1 (x1 is the gable end), lead on top, a masonry gable under it."""
    s = 1 if x1 > x0 else -1
    C = [(r * math.cos(math.pi * i / n), rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for i in range(n):
        q = [V((x0, y + C[i][0], z + C[i][1])), V((x1 + s * 0.35, y + C[i][0], z + C[i][1])), V((x1 + s * 0.35, y + C[i + 1][0], z + C[i + 1][1])), V((x0, y + C[i + 1][0], z + C[i + 1][1]))]
        f = bm.faces.new([bm.verts.new(p) for p in (q if s > 0 else q[::-1])])
        f.material_index, f.smooth = roof if roof is not None else rnd.choice(SHEETS), True
    loft(bm, [[V((x, y + a * 0.985, z - 0.4 + c * 0.985)) for a, c in C] for x in (sorted((x0, x1)))], wall)


def niche_wall(bm, s, x0, x1, ya, yb, cy, r, spring, ztop, foot, back):
    """A thick wall front at x1 between ya and yb with a round arch cut in it (centre cy, radius r); the reveal and the wall behind are painted red."""
    n = 20
    A = [(cy + r * math.cos(math.pi * i / n), spring + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    face = lambda q, m, sm=False: _f(bm, q if s > 0 else q[::-1], m, sm)
    for (y, z), (y2, z2) in zip(A, A[1:]):
        face([V((x1, y, z)), V((x1, y, ztop)), V((x1, y2, ztop)), V((x1, y2, z2))], CREAM)
        face([V((x1, y, z)), V((x1, y2, z2)), V((x0, y2, z2)), V((x0, y, z))], RED, True)
    for a, b in ((ya, cy - r), (cy + r, yb)):
        if b - a > 0.02:
            face([V((x1, a, foot)), V((x1, b, foot)), V((x1, b, ztop)), V((x1, a, ztop))], CREAM)
    for y, d in ((cy - r, 1), (cy + r, -1)):
        q = [V((x0, y, foot)), V((x1, y, foot)), V((x1, y, spring)), V((x0, y, spring))]
        face(q[::-1] if d > 0 else q, RED)
    face([V((back, p[0], p[1])) for p in [(cy - r, foot), (cy + r, foot)] + A], RED)


def _f(bm, q, m, sm=False):
    f = bm.faces.new([bm.verts.new(p) for p in q])
    f.material_index, f.smooth = m, sm


def half_dome(b, f):
    """The big half dome towards the apse (f = 1) or the entrance (f = -1): a low lead cap, a windowed tier with short buttresses, two side domes."""
    a0, a1 = (0, 180) if f > 0 else (180, 360)
    cy = f * 18.8
    lathe(b, [(15.6, 18.0), (15.6, 28.2), (16.3, 28.3), (16.3, 28.8), (15.0, 29.4)], 0, cy, 40, PINK, False, a0, a1)
    lathe(b, [(16.5, 28.2), (16.5, 28.7), (14.8, 29.6)], 0, cy, 40, DARK, False, a0, a1)
    lathe(b, [(14.7, 28.6), (14.7, 32.4)], 0, cy, 40, PINK, False, a0, a1)
    lathe(b, [(14.6, 32.3), (15.7, 32.4), (15.7, 32.8), (14.8, 33.0)], 0, cy, 40, DARK, False, a0, a1)
    cap(b, 0, cy, 32.9, 15.2, 5.2, 48, 8, a0, a1, 24)
    for i in range(9):
        a = a0 + 180 * (i + 0.5) / 9
        q = pol(14.7, a)
        if i % 2 == 0:
            arch_win(b, q.x, cy + q.y, 29.3, 1.5, 2.7, q.x, q.y, WIN, CREAM, 2)
    for i in range(1, 9):
        q, q2 = pol(14.4, a0 + 20 * i), pol(16.0, a0 + 20 * i)
        pf.beam(b, V((q.x, cy + q.y, 30.4)), V((q2.x, cy + q2.y, 30.4)), 1.2, 3.8, mat=PINK)
        q3 = pol(16.1, a0 + 20 * i)
        pf.beam(b, V((q.x, cy + q.y, 32.5)), V((q3.x, cy + q3.y, 32.2)), 1.5, 0.35, mat=DARK)
    for s in (-1, 1):
        x, y = s * 13.8, f * 28.4
        lathe(b, [(8.2, 17.5), (8.2, 23.6)], x, y, 32, CREAM, False)
        lathe(b, [(8.1, 23.5), (8.9, 23.6), (8.9, 24.0), (8.4, 24.2)], x, y, 32, DARK, False)
        cap(b, x, y, 24.1, 8.6, 3.3, 36, 6, ribs=18)
        for a in range(0, 360, 30):
            q = pol(8.2, a)
            arch_win(b, x + q.x, y + q.y, 19.6, 1.35, 3.1, q.x, q.y, WIN, None, 2)


def minaret(b, x, y, r, kind, top=60.0):
    """kind 0: the two stout fluted stone ones; 1: brick on a stone foot; 2: the slim stone one."""
    shaft = BRICK if kind == 1 else STONE
    if kind == 0:
        lathe(b, [(r * 1.95, -0.5), (r * 1.9, 9.0), (r * 1.08, 22.0), (r * 1.14, 22.2), (r * 1.14, 23.0), (r, 23.3)], x, y, 8, STONE, False, 22.5, 382.5)
    else:
        loft(b, [rect(x, y, r * 3.1, r * 3.1, -0.5), rect(x, y, r * 3.1, r * 3.1, 13.5), rect(x, y, r * 2.0, r * 2.0, 18.5)], STONE)
        lathe(b, [(r * 1.04, 17.5), (r * 1.04, 23.0), (r * 1.12, 23.2), (r * 1.12, 23.7), (r, 23.9)], x, y, 16, STONE, False)
    n = 16
    lathe(b, [(r, 23.0), (r * 0.95, 40.4)], x, y, n, shaft, False)
    if kind != 1:                                                                          # flutes: a slim rib on every edge
        for i in range(n):
            q, q2 = pol(r * 1.0, 360 * i / n), pol(r * 0.955, 360 * i / n)
            pf.beam(b, V((x + q.x, y + q.y, 23.4)), V((x + q2.x, y + q2.y, 40.2)), 0.22, mat=STONE)
    lathe(b, [(r * 0.95, 39.6), (r * 1.15, 40.4), (r * 1.18, 41.0), (r * 1.48, 41.9), (r * 1.52, 42.2), (r * 1.52, 43.5), (r * 1.4, 43.5), (r * 1.4, 42.4), (r * 0.7, 42.4)], x, y, 24, STONE, False)
    lathe(b, [(r * 0.80, 42.3), (r * 0.78, 49.6)], x, y, n, shaft, False)
    lathe(b, [(r * 0.80, 48.6), (r * 0.80, 49.3)], x, y, n, shaft if kind == 1 else TILE, False)
    lathe(b, [(r * 0.78, 49.3), (r * 0.96, 49.7), (r * 0.96, 50.1)], x, y, n, STONE, False)
    lathe(b, [(r * 0.98, 50.1), (r * 0.52, 55.0), (0.10, top - 1.4)], x, y, n, SPIRE, False)
    finial(b, x, y, top - 1.6, 0.42)


def build(mp):
    glow = (1.0, 0.70, 0.40)
    M = [mat("hs_pinkplaster", (0.66, 0.385, 0.295), 0.9, 0.0, glow, 0.17), mat("hs_creamplaster", (0.70, 0.56, 0.42), 0.9, 0.0, glow, 0.17), mat("hs_ashlar", (0.66, 0.56, 0.42), 0.9, 0.0, glow, 0.13),
         mat("hs_brickwall", (0.60, 0.37, 0.26), 0.9, 0.0, glow, 0.13), mat("hs_lead", (0.47, 0.49, 0.495), 0.6, 0.1, (0.8, 0.86, 1.0), 0.06), mat("hs_leadb", (0.40, 0.42, 0.43), 0.6, 0.1, (0.8, 0.86, 1.0), 0.06),
         mat("hs_leadc", (0.32, 0.34, 0.355), 0.6, 0.1, (0.8, 0.86, 1.0), 0.06), mat("hs_darklead", (0.095, 0.108, 0.13), 0.6, 0.1, (0.8, 0.86, 1.0), 0.04), mat("hs_window", (0.035, 0.04, 0.05), 0.4, 0.0, (1.0, 0.72, 0.36), 1.3),
         mat("hs_lattice", (0.62, 0.61, 0.57), 0.8), mat("hs_minaret", (0.70, 0.64, 0.53), 0.9, 0.0, (1.0, 0.84, 0.60), 0.17), mat("hs_redbrick", (0.42, 0.165, 0.095), 0.9, 0.0, (1.0, 0.62, 0.38), 0.22),
         mat("hs_gold", (0.85, 0.55, 0.12), 0.3, 0.6, (1.0, 0.75, 0.3), 0.8), mat("hs_redplaster", (0.62, 0.115, 0.035), 0.9, 0.0, (1.0, 0.42, 0.20), 0.30), mat("hs_tombwall", (0.76, 0.72, 0.64), 0.9, 0.0, (1.0, 0.84, 0.60), 0.13),
         mat("hs_tile", (0.05, 0.22, 0.32), 0.4), mat("hs_spire", (0.15, 0.165, 0.185), 0.6, 0.1)]
    b = bmesh.new()
    # ---- the aisles: brick-pink towards the entrance, pale old stone towards the apse
    box(b, -34.5, -36, 34.5, -9, -0.5, 18.0, BRICKW)
    box(b, -34.5, -9, 34.5, 36, -0.5, 18.0, ASHLAR)
    hip(b, 0, 0, 70.4, 73.4, 18.0, 18.5, 70.4, 73.4, LEAD2)
    hip(b, 0, 0, 69.6, 72.6, 18.5, 21.4, 40, 44, LEAD)
    for s in (-1, 1):                                                                      # vaults across the aisles, a windowed gable at each end
        for y, r, rise, w in ((-28.0, 7.0, 6.2, BRICKW), (-5.6, 4.6, 4.0, CREAM), (5.6, 4.6, 4.0, CREAM), (28.0, 7.0, 6.2, PINK)):
            barrel(b, s * 16, s * (34.9 if abs(y) > 10 else 31.5), y, 18.3, r, rise, w)
            x = s * (34.9 if abs(y) > 10 else 31.5)
            if abs(y) > 10:
                for dy, ww, hh in ((-3.6, 1.9, 3.0), (0, 2.3, 4.9), (3.6, 1.9, 3.0)):
                    arch_win(b, x, y + dy, 18.5, ww, hh, s, 0, WIN, CREAM, 3)
            else:
                for dy, ww, hh in ((-2.3, 1.5, 2.0), (0, 1.8, 3.1), (2.3, 1.5, 2.0)):
                    arch_win(b, x, y + dy, 18.4, ww, hh, s, 0, WIN, CREAM, 2)
    # narthexes and porch
    box(b, -30, -46.5, 30, -36, -0.5, 13.0, BRICKW)
    hip(b, 0, -41.2, 61, 11.4, 13.0, 15.6, 58, 2.0, LEAD2)
    box(b, -30, -52.5, 30, -46.5, -0.5, 7.4, ASHLAR)
    hip(b, 0, -49.5, 61, 7.0, 7.4, 8.8, 59, 2.0, LEAD)
    # ---- the square core, its cornice and the lead deck under the dome
    box(b, -18.8, -19.6, 18.8, 19.6, 18, 39.4, PINK)
    hip(b, 0, 0, 39.4, 41.0, 36.6, 37.1, 39.4, 41.0, CREAM)
    for s in (-1, 1):
        X0, X1 = s * 18.75, s * 22.4
        niche_wall(b, s, X0, X1, -10.95, 10.95, 0, 10.7, 23.4, 39.4, 20.0, s * 18.9)       # the great side arch, deep and red
        for q in (-1, 1):
            ya, yb = sorted((q * 10.95, q * 14.2))
            niche_wall(b, s, s * 20.2, X1, ya, yb, q * 12.6, 1.3, 35.6, 39.4, 26.0, s * 20.25)   # tall niches beside it
            _f(b, [V((X1, ya, 20)), V((X1, yb, 20)), V((X1, yb, 26)), V((X1, ya, 26))][::s], CREAM)
            _f(b, [V((s * 20.2, ya, 26)), V((X1, ya, 26)), V((X1, yb, 26)), V((s * 20.2, yb, 26))][::s], DARK)
        for i in range(7):                                                                 # seven small windows, then five with a tall middle one
            arch_win(b, s * 18.9, -8.4 + 2.8 * i, 22.2, 1.35, 2.7, s, 0, WIN, CREAM, 2)
        for y, w, h in ((-6.4, 1.4, 2.7), (-3.3, 1.5, 3.5), (0, 2.0, 4.6), (3.3, 1.5, 3.5), (6.4, 1.4, 2.7)):
            arch_win(b, s * 18.9, y, 27.0, w, h, s, 0, WIN, CREAM, 2)
        x0, x1 = sorted((s * 18.5, s * 23.0))
        box(b, x0, -14.4, x1, 14.4, 39.4, 39.9, DARK)
        # ---- the four buttress towers: a tall block, a round-topped head with a stone disc, lead steps going down to the core
        for y in (-18.4, 18.4):
            xo = s * 32.0
            x0, x1 = sorted((s * 17.0, xo))
            box(b, x0, y - 4.2, x1, y + 4.2, 17, 36.6, PINK)
            box(b, x0, y - 4.45, x1 + (0.25 if s > 0 else 0), y + 4.45, 36.6, 37.0, DARK)
            x2, x3 = sorted((s * 20.0, s * 27.4))
            box(b, x2, y - 3.0, x3, y + 3.0, 37.0, 38.9, CREAM)
            box(b, x2, y - 3.3, x3, y + 3.3, 38.9, 39.3, DARK)
            x4, x5 = sorted((s * 27.4, xo - s * 0.02))
            box(b, x4, y - 2.5, x5, y + 2.5, 37.0, 40.4, PINK)
            barrel(b, s * 27.0, xo - s * 0.02, y, 40.4, 2.62, 2.62, PINK)
            for r, d, m in ((1.75, 0.16, CREAM), (1.45, 0.24, ASHLAR)):
                prism(b, (xo - s * 0.3, y, 40.7), (xo + s * d, y, 40.7), r, n=24, mat=m, cap=True)
            for i in range(6):
                q = pol(0.8, 60 * i)
                prism(b, (xo, y + q.x, 40.7 + q.y), (xo + s * 0.32, y + q.x, 40.7 + q.y), 0.33, n=8, mat=CREAM, cap=True)
            for z in (24.0, 29.5, 37.6):                                                   # slits
                pf.beam(b, V((xo, y, z)), V((xo, y, z + 1.6)), 0.4, 0.4, mat=WIN)
            for d in (-1, 1):                                                              # a string of lead, a red patch and a window on each flank
                pf.beam(b, V((s * 23, y + d * 4.3, 28.4)), V((s * 32, y + d * 4.3, 28.4)), 0.5, 0.35, mat=DARK)
                yy = y + d * 4.2
                _f(b, [V((s * 25.6, yy + d * 0.05, 20)), V((s * 28.4, yy + d * 0.05, 20)), V((s * 28.4, yy + d * 0.05, 28.2)), V((s * 25.6, yy + d * 0.05, 28.2))][::-s * d], RED)
                arch_win(b, s * 24.2, yy, 21.8, 1.3, 3.2, 0, d, WIN)
    half_dome(b, 1)
    half_dome(b, -1)
    # apse
    lathe(b, [(7.4, -0.5), (7.4, 23.0)], 0, 36.0, 7, ASHLAR, False, 0, 180)
    lathe(b, [(7.0, 22.9), (7.9, 23.0), (7.9, 23.5), (0.05, 28.4)], 0, 36.0, 14, LEAD2, False, 0, 180)
    for z in (6.0, 14.5):
        for a in (38.6, 90, 141.4):
            q = pol(6.7, a)
            arch_win(b, q.x, 36.0 + q.y, z, 1.9, 5.4, q.x, q.y, WIN, CREAM, 3)
    # ---- the drum: dark lead, forty windows between forty buttresses, a scalloped shoulder; then the pale dome inside it
    hip(b, 0, 0, 38.6, 40.2, 39.4, 40.7, 36.6, 38.0, LEAD2)
    lathe(b, [(19.3, 40.0), (19.3, 41.0), (17.0, 41.2), (17.0, 45.4)], n=80, mat=DARK, smooth=False)
    lathe(b, [(18.9, 45.0), (18.6, 45.5), (15.3, 47.3)], n=80, mat=DARK, smooth=False)
    for i in range(40):
        a = 9.0 * i
        q = pol(17.0, a)
        arch_win(b, q.x, q.y, 41.5, 1.35, 3.1, q.x, q.y, WIN, None, 2)
        d = pol(1, a + 4.5)
        pf.beam(b, V((d.x * 18.0, d.y * 18.0, 40.4)), V((d.x * 18.0, d.y * 18.0, 45.4)), 1.25, 1.9, mat=DARK)
        o, t = pol(1, a), pol(1, a + 90)                                                   # the little barrel roof over each window
        rr = [[V((o.x * R + t.x * w * math.cos(math.pi * k / 6), o.y * R + t.y * w * math.cos(math.pi * k / 6), z + w * 0.9 * math.sin(math.pi * k / 6))) for k in range(7)] for R, z, w in ((18.95, 45.05, 1.12), (15.5, 46.9, 0.9))]
        for k in range(6):
            _f(b, [rr[0][k], rr[0][k + 1], rr[1][k + 1], rr[1][k]], DARK if k in (0, 5) else SPIRE, True)
    lathe(b, [(15.7, 46.6), (15.7, 47.5), (15.2, 47.6)], n=80, mat=LEAD, smooth=False)
    cap(b, 0, 0, 47.3, 15.35, H - 47.3, 80, 11, ribs=40)
    finial(b, 0, 0, H - 0.1, 1.25)
    # string courses, aisle windows, the great sloping buttresses
    for z, h, d in ((-0.5, 1.7, 0.5), (9.4, 0.45, 0.25), (17.3, 0.7, 0.45)):
        hip(b, 0, 0, 69 + 2 * d, 72 + 2 * d, z, z + h, 69 + 2 * d, 72 + 2 * d, STONE)
    for s in (-1, 1):
        for i in range(13):
            y = -32.4 + 5.4 * i
            for z, h in ((2.6, 3.4), (11.2, 3.8)):
                if y < 6 or z > 5:
                    arch_win(b, s * 34.5, y, z, 1.6, h, s, 0, WIN, CREAM if y > -9 else STONE, 2)
        for i in range(5):
            for z, h in ((3.2, 4.6), (11.2, 4.4)):
                arch_win(b, s * (10.5 + 5.2 * i), 36.0, z, 1.7, h, 0, 1, WIN, CREAM, 2)
        for y, out, w in ((-24.3, 4.0, 1.4), (-10.0, 5.0, 1.6), (12.2, 9.0, 1.9), (20.5, 10.0, 1.9), (30.2, 10.0, 2.0)):
            top, xa = 16.6, s * 34.4
            A = [V((xa, y - w, -0.5)), V((xa + s * out, y - w, -0.5)), V((xa + s * out * 0.30, y - w, top)), V((xa, y - w, top))]
            loft(b, [A, [p + V((0, 2 * w, 0)) for p in A]][::-s], ASHLAR if y > -9 else BRICKW)
    for i in range(9):
        arch_win(b, -26 + 6.5 * i, -46.5, 8.6, 1.6, 3.2, 0, -1, WIN, CREAM, 2)
        arch_win(b, -26 + 6.5 * i, -52.5, 0.6, 2.2, 4.8, 0, -1)
    for i, (x, y) in enumerate(MIN):
        kind = 1 if i == int(P.get("brick", 3)) else 0 if y < 0 else 2
        minaret(b, x, y, (2.75, 2.15, 1.95)[kind], kind)
    done("hs_mosque", b, M, BEAR, AT)
    # ---- the domed tombs of the sultans beside it (mapped places; dome tops 23, 20 and 23 m): white marble, two rows of windows
    t = bmesh.new()
    for x, y, h in ((-9.6, -84.7, 23.0), (-23.5, -67.8, 20.0), (-45.9, -69.3, 23.0)):
        lathe(t, [(8.0, -0.5), (8.0, h - 8.2), (8.5, h - 8.0), (8.5, h - 7.3), (7.7, h - 7.1), (7.7, h - 6.2), (0.1, h - 6.0)], x, y, n=8, mat=MARBLE, smooth=False, a0=22.5, a1=382.5)
        cap(t, x, y, h - 6.3, 7.75, 6.3, 48, 9, ribs=24)
        finial(t, x, y, h - 0.1, 0.85)
        for i in range(8):
            q = pol(8.0 * math.cos(math.radians(22.5)), 45 * i)
            e = V((-q.y, q.x, 0)).normalized()
            for k in (-1.6, 1.6):
                arch_win(t, x + q.x + e.x * k, y + q.y + e.y * k, 2.0, 1.4, 3.4, q.x, q.y, WIN, None, 2)
                arch_win(t, x + q.x + e.x * k, y + q.y + e.y * k, 8.0, 1.4, 3.2, q.x, q.y, WIN, None, 2)
            q = pol(8.05, 45 * i + 22.5)
            pf.beam(t, V((x + q.x, y + q.y, 0)), V((x + q.x, y + q.y, h - 8.0)), 0.5, mat=STONE)
    for x, y, r, h in ((-45.9, -28.3, 9.0, 15.0), (-48.6, -54.7, 4.0, 9.0)):               # the old baptistery and the princes' tomb (heights by eye)
        lathe(t, [(r, -0.5), (r, h * 0.56), (r + 0.4, h * 0.58), (r + 0.4, h * 0.64), (0.1, h * 0.66)], x, y, n=8, mat=BRICKW if r > 5 else MARBLE, smooth=False, a0=22.5 + 33, a1=382.5 + 33)
        cap(t, x, y, h * 0.64, r * 0.93, h * 0.36, 40, 8, ribs=20)
        finial(t, x, y, h - 0.1, 0.5)
        for i in range(8):
            q = pol(r * math.cos(math.radians(22.5)), 45 * i + 33)
            arch_win(t, x + q.x, y + q.y, h * 0.16, r * 0.17, h * 0.3, q.x, q.y, WIN, None, 1)
    done("hs_tombs", t, M)
    return {"height": 60.0}
