"""The Temple of Heaven, Beijing: the Hall of Prayer for Good Harvests on its three marble terraces, its court, the
Danbi Bridge, the Imperial Vault of Heaven and the Circular Mound. Shapes after refs/cc_01, cc_02, cc_37 and others.
Hall: local +y is north along the temple's axis (compass 357), so the name board is on local -y."""
import bmesh, bpy, collections, json, math, os, random, sys
from mathutils import Vector as V, Matrix
import pf_core as pf
import pf_city
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *
kit_mat = mat

BEAR = -3.0                       # the temple's axis leans a few degrees off true north (map)
AT = (0.8, 4.4)                   # centre of the terraces (the round paths of the map)
TERR = 6.2                        # top of the terraces
KEEP_OUT = [(AT[0], AT[1], 56.0)]
rnd = random.Random(11)
TILE, TILE2, RED, REDW, GOLD, BLUE, TEAL, GREEN, DARK, WHITE, STONE, STONE2, WIN, LATT, WALLRED, BRICK, PAVE, PAVE2, PAVE3, PATH, BOARD, BRONZE, CARVE, BKB, BKG, TEND = range(26)
M = []


def world(x, y):
    """Local (temple axis) to map metres."""
    c, s = math.cos(math.radians(BEAR)), math.sin(math.radians(BEAR))
    return (AT[0] + x * c + y * s, AT[1] - x * s + y * c)


def local(wx, wy):
    c, s = math.cos(math.radians(BEAR)), math.sin(math.radians(BEAR))
    dx, dy = wx - AT[0], wy - AT[1]
    return (dx * c - dy * s, dx * s + dy * c)


def materials():
    warm = (1.0, 0.68, 0.36)
    mat = lambda n, c, r, me=0.0, glow=None, k=1.0: kit_mat(n, c, r, me, glow, k * (0.12 if n == "th_doorway" else 0.3))      # floodlamps do the rest
    return [mat("th_tile", (0.0075, 0.0095, 0.019), 0.42, 0.08, (0.35, 0.45, 1.0), 0.10), mat("th_tileb", (0.048, 0.060, 0.098), 0.32, 0.15, (0.35, 0.45, 1.0), 0.14),
            mat("th_red", (0.33, 0.030, 0.018), 0.55, 0.0, (1.0, 0.35, 0.2), 0.45), mat("th_redwall", (0.40, 0.065, 0.038), 0.9, 0.0, (1.0, 0.40, 0.22), 0.20),
            mat("th_gold", (0.92, 0.55, 0.045), 0.34, 0.4, warm, 0.9), mat("th_paintblue", (0.008, 0.052, 0.27), 0.6, 0.0, (0.3, 0.55, 1.0), 0.45),
            mat("th_paintteal", (0.010, 0.145, 0.19), 0.6, 0.0, (0.4, 0.9, 0.9), 0.40), mat("th_paintgreen", (0.014, 0.125, 0.085), 0.6, 0.0, (0.5, 1.0, 0.7), 0.40),
            mat("th_shadow", (0.010, 0.022, 0.045), 0.8, 0.0, (0.3, 0.4, 0.8), 0.05), mat("th_marble", (0.74, 0.65, 0.48), 0.6, 0.0, (1.0, 0.86, 0.62), 0.13),
            mat("th_stone", (0.48, 0.42, 0.31), 0.8, 0.0, (1.0, 0.82, 0.58), 0.09), mat("th_stonedark", (0.40, 0.36, 0.28), 0.85),
            mat("th_doorway", (0.012, 0.007, 0.006), 0.6, 0.0, warm, 1.0), mat("th_lattice", (0.62, 0.36, 0.09), 0.5, 0.3, warm, 0.5),
            mat("th_courtwall", (0.38, 0.060, 0.032), 0.9, 0.0, (1.0, 0.45, 0.25), 0.07), mat("th_greybrick", (0.24, 0.225, 0.19), 0.92, 0.0, warm, 0.05),
            mat("th_paving", (0.160, 0.153, 0.142), 0.95), mat("th_pavingb", (0.172, 0.164, 0.152), 0.95), mat("th_pavingc", (0.146, 0.142, 0.136), 0.95),
            mat("th_path", (0.43, 0.40, 0.33), 0.9), mat("th_board", (0.002, 0.012, 0.27), 0.35, 0.0, (0.2, 0.35, 1.0), 0.7),
            mat("th_bronze", (0.085, 0.095, 0.062), 0.5, 0.6), mat("th_carved", (0.52, 0.47, 0.36), 0.75, 0.0, (1.0, 0.82, 0.58), 0.08),
            mat("th_bracketblue", (0.006, 0.030, 0.15), 0.65, 0.0, (0.3, 0.55, 1.0), 0.40), mat("th_bracketgreen", (0.008, 0.078, 0.062), 0.65, 0.0, (0.5, 1.0, 0.7), 0.35), mat("th_tileend", (0.11, 0.14, 0.20), 0.35, 0.15, (0.5, 0.65, 1.0), 0.25)]


def face(bm, pts, m, smooth=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = m, smooth
    return f


def obox(bm, c, u, n, w, d, h, m):
    """A box standing on c: w along u, d along n (outward), h up."""
    c, u, n = V(c), V(u), V(n)
    loft(bm, [[c + u * a + n * b + V((0, 0, z)) for a, b in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))] for z in (0, h)], m)


def strip(bm, pts, sides, w, h, m):
    """A tile rib: a three-sided ridge along pts, `sides[i]` the sideways unit vector at each point."""
    rows = [[bm.verts.new(p - s * w), bm.verts.new(p + V((0, 0, h))), bm.verts.new(p + s * w)] for p, s in zip(pts, sides)]
    for A, B in zip(rows, rows[1:]):
        for i in (0, 1):
            f = bm.faces.new((A[i], A[i + 1], B[i + 1], B[i]))
            f.material_index, f.smooth = m, False
    f = bm.faces.new(rows[0][::-1])
    f.material_index = GREEN if m != TILE2 else TILE2


# ---------------------------------------------------------------- round roofs
def profile(re, ze, rt, zt, p=1.55, k=10):
    """Eave to top, concave: shallow at the eave, steep near the top."""
    return [(re + (rt - re) * t, ze + (zt - ze) * t ** p) for t in (i / k for i in range(k + 1))]


def cone_roof(bm, cx, cy, prof, nribs, rib=0.085, soffit_r=None, n=112):
    ze, re = prof[0][1], prof[0][0]
    lathe(bm, prof, cx, cy, n, TILE, True)
    for i in range(nribs):
        a = 360.0 * i / nribs
        d, s = pol(1, a), pol(1, a + 90)
        pts = [V((cx + d.x * r, cy + d.y * r, z + 0.02)) for r, z in prof]
        w = [s * min(rib * 1.55, math.pi * r / nribs * 0.62) for r, z in prof]
        strip(bm, pts, [v * 0.8 for v in w], 1.0, min(rib * 1.7, 0.22), TILE2)
        # the round tile end at the eave, and the drip tile between two ribs
        q = V((cx + d.x * re, cy + d.y * re, ze + 0.02))
        prism(bm, q - d * 0.04, q + d * 0.14, rib * 1.35, n=7, mat=TEND, smooth=False, cap=True)
        d2 = pol(1, a + 180.0 / nribs)
        q2, s2 = V((cx + d2.x * (re + 0.05), cy + d2.y * (re + 0.05), ze + 0.02)), pol(1, a + 90 + 180.0 / nribs) * (rib * 1.1)
        face(bm, [q2 - s2, q2 - V((0, 0, 0.24)), q2 + s2], TILE)
    # the eave board (red line), rafter ends in two rows, and the dark underside
    lathe(bm, [(re - 0.10, ze - 0.30), (re + 0.02, ze - 0.14), (re + 0.04, ze + 0.02)], cx, cy, n, REDW, False)
    lathe(bm, [(re - 0.55, ze - 0.36), (re - 0.10, ze - 0.30)], cx, cy, n, DARK, False)
    sr = soffit_r if soffit_r is not None else re - 2.6
    lathe(bm, [(sr, ze - 0.05), (re - 0.55, ze - 0.36)], cx, cy, n, DARK, False)
    m = int(2 * math.pi * re / 0.42)
    for i in range(m):
        a = 360.0 * i / m
        d, s = pol(1, a), pol(1, a + 90)
        for r, z, mm, sz, tip in ((re - 0.14, ze - 0.45, TEAL, 0.15, WHITE), (re - 0.62, ze - 0.62, GREEN, 0.17, GOLD)):
            if re < 6 and i % 2:
                continue
            obox(bm, V((cx, cy, z)) + d * (r - 0.35), s, d, sz, 0.7, sz, mm)
            q = V((cx, cy, z)) + d * (r + 0.005)
            face(bm, [q - s * 0.05 + V((0, 0, 0.03)), q + s * 0.05 + V((0, 0, 0.03)), q + s * 0.05 + V((0, 0, 0.12)), q - s * 0.05 + V((0, 0, 0.12))], tip)


def brackets(bm, cx, cy, rw, z0, z1, reach, n):
    """The dougong under an eave: a ring of stepped painted blocks, each set a little further out than the one below."""
    lathe(bm, [(rw - 0.05, z0), (rw - 0.05, z1 + 0.1)], cx, cy, 112, DARK, False)
    h = (z1 - z0) / 4
    for i in range(n):
        a = 360.0 * i / n
        d, s = pol(1, a), pol(1, a + 90)
        big = i % (n // 12) == 0
        c0, c1 = (BKB, BKG) if i % 2 else (BKG, BKB)
        for k in range(4):
            out = reach * (k + 1) / 4
            o = V((cx, cy, z0 + k * h))
            wd = 2 * math.pi * rw / n
            obox(bm, o + d * (rw + out / 2), s, d, 0.17, out, h * 0.62, c1)                      # the arm reaching out
            obox(bm, o + d * (rw + out) + V((0, 0, h * 0.5)), s, d, wd * (0.42 + 0.13 * k), 0.17, h * 0.45, c0)      # the cross arm on it
            obox(bm, o + d * (rw + out + 0.09) + V((0, 0, h * 0.5)), s, d, wd * (0.42 + 0.13 * k), 0.02, h * 0.08, TEAL if k < 3 else GOLD)
        if big:                                                                                   # the beam head over each column
            obox(bm, V((cx, cy, z1 - h * 2.3)) + d * (rw + reach * 0.62), s, d, 0.55, reach * 0.95, h * 1.7, TEAL)
            obox(bm, V((cx, cy, z1 - h * 2.1)) + d * (rw + reach * 1.11), s, d, 0.36, 0.06, h * 1.2, GOLD)


def arc_panel(bm, cx, cy, r, a0, a1, z0, z1, m, n=1):
    pts = [(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    for p, q in zip(pts, pts[1:]):
        face(bm, [V((cx, cy, z0)) + pol(r, p), V((cx, cy, z0)) + pol(r, q), V((cx, cy, z1)) + pol(r, q), V((cx, cy, z1)) + pol(r, p)], m, False)


def dragon(bm, cx, cy, r, a, z, w, h):
    """A gilded dragon on a painted beam: a tapering S body, a maned head, claws and flying flecks. w in degrees, h in metres."""
    deg = math.degrees(1.0 / r)
    L = w / deg                                   # metres along the beam
    rr = random.Random(int(a * 37 + z * 101))

    def P(u, v):                                  # u metres along, v metres up, on the drum
        return V((cx, cy, z + v)) + pol(r, a + u * deg)

    def tri(p0, p1, p2):
        face(bm, [P(*p0), P(*p1), P(*p2)], GOLD)

    def blob(u, v, rad, n=5, turn=0.0):
        face(bm, [P(u + rad * math.cos(turn + 6.283 * i / n), v + rad * 0.85 * math.sin(turn + 6.283 * i / n)) for i in range(n)], GOLD)
    if L < h * 1.6:                               # a short panel: a coiled medallion
        R = min(L, h) * 0.46
        for i in range(10):
            t = 6.283 * i / 10
            blob(R * math.cos(t), R * math.sin(t), R * 0.2, 4, t)
        for i in range(7):
            t = i * 1.15
            blob(R * 0.09 * i * math.cos(t), R * 0.09 * i * math.sin(t), R * 0.17, 5, t)
        return
    side = rr.choice((-1, 1))
    ph = rr.uniform(0, 6.28)
    n = 18
    body = [(side * L * (i / n - 0.45), h * 0.24 * math.sin(i * 0.55 + ph)) for i in range(n + 1)]
    for i, (p, q) in enumerate(zip(body, body[1:])):
        w0, w1 = (h * 0.04 + h * 0.13 * math.sin(math.pi * min(1.0, k / n * 0.85 + 0.05)) for k in (i, i + 1))
        face(bm, [P(p[0], p[1] - w0), P(q[0], q[1] - w1), P(q[0], q[1] + w1), P(p[0], p[1] + w0)], GOLD)
        if i % 2 == 0:                            # back spines
            tri((p[0], p[1] + w0), (q[0], q[1] + w1), ((p[0] + q[0]) / 2 - side * 0.04, (p[1] + q[1]) / 2 + w0 + h * 0.13))
        if i in (4, 9, 14):                       # legs with three claws
            fx, fy = p[0] + side * h * 0.14, p[1] - h * 0.34
            tri((p[0] - 0.04, p[1]), (p[0] + 0.07, p[1]), (fx, fy))
            for k in (-1, 0, 1):
                tri((fx - 0.03, fy + 0.02), (fx + 0.03, fy + 0.02), (fx + side * h * 0.1 + k * h * 0.08, fy - h * 0.11))
    hx, hy = body[-1]
    blob(hx + side * h * 0.1, hy, h * 0.2, 6)
    tri((hx + side * h * 0.2, hy + h * 0.1), (hx + side * h * 0.42, hy + h * 0.04), (hx + side * h * 0.2, hy - h * 0.02))
    tri((hx + side * h * 0.18, hy - h * 0.06), (hx + side * h * 0.38, hy - h * 0.18), (hx + side * h * 0.1, hy - h * 0.15))
    for k in range(3):                            # horns and mane
        tri((hx, hy + h * 0.1), (hx + side * h * 0.08, hy + h * 0.14), (hx - side * h * (0.22 + 0.1 * k), hy + h * (0.4 - 0.13 * k)))
    for i in range(int(L * 5)):                   # cloud and flame flecks round it
        u, v = rr.uniform(-L * 0.5, L * 0.5), rr.choice((-1, 1)) * rr.uniform(h * 0.22, h * 0.48)
        blob(u, v, rr.uniform(h * 0.03, h * 0.065), 3, rr.uniform(0, 6.28))


def painted_band(bm, cx, cy, r, z0, z1, bays=12, off=15.0, rows=1):
    """The painted beams: per bay a frame of gold lines, a blue middle with dragons, teal and green ends."""
    lathe(bm, [(r, z0), (r, z1)], cx, cy, 120, TEAL, False)
    step = 360.0 / bays
    H = z1 - z0
    for i in range(bays):
        a = off + step * i
        for k in range(rows):
            za, zb = z0 + H * k / rows + 0.07, z0 + H * (k + 1) / rows - 0.07
            mid, hh = (za + zb) / 2, zb - za
            for f0, f1, m in ((0.06, 0.17, GREEN), (0.19, 0.30, BLUE), (0.32, 0.68, BLUE if k % 2 == 0 else GREEN), (0.70, 0.81, BLUE), (0.83, 0.94, GREEN)):
                arc_panel(bm, cx, cy, r + 0.04, a + step * f0, a + step * f1, za + 0.05, zb - 0.05, m, 2)
                for zz in (za + 0.08, zb - 0.13):
                    arc_panel(bm, cx, cy, r + 0.06, a + step * f0, a + step * f1, zz, zz + 0.05, GOLD, 2)
                for ff in (f0, f1 - 0.007):
                    arc_panel(bm, cx, cy, r + 0.065, a + step * ff, a + step * (ff + 0.007), za + 0.08, zb - 0.08, GOLD)
            dragon(bm, cx, cy, r + 0.085, a + step * 0.5, mid, step * 0.31, hh * 0.72)
            for f in (0.115, 0.245, 0.755, 0.885):
                dragon(bm, cx, cy, r + 0.085, a + step * f, mid, step * 0.07, hh * 0.65)
        arc_panel(bm, cx, cy, r + 0.09, a - step * 0.035, a + step * 0.035, z0, z1, BLUE, 2)      # the column head
        dragon(bm, cx, cy, r + 0.11, a, (z0 + z1) / 2, step * 0.05, H * 0.4)
    for zz, hh, m in ((z0, 0.08, GOLD), (z1 - 0.08, 0.08, GOLD)):
        lathe(bm, [(r + 0.07, zz), (r + 0.07, zz + hh)], cx, cy, 120, m, False)


def lattice_panel(bm, cx, cy, r, a0, a1, z0, z1, cells=7):
    """A gold-framed red panel with a lattice of fine gilt bars."""
    deg = math.degrees(1.0 / r)
    arc_panel(bm, cx, cy, r, a0, a1, z0, z1, RED, 3)
    for za, zb in ((z0 + 0.08, z0 + 0.17), (z1 - 0.17, z1 - 0.08)):
        arc_panel(bm, cx, cy, r + 0.05, a0 + 0.08 * deg, a1 - 0.08 * deg, za, zb, GOLD, 3)
    for aa in (a0 + 0.08 * deg, a1 - 0.17 * deg):
        arc_panel(bm, cx, cy, r + 0.05, aa, aa + 0.09 * deg, z0 + 0.08, z1 - 0.08, GOLD)
    b0, b1, c0, c1 = a0 + 0.3 * deg, a1 - 0.3 * deg, z0 + 0.3, z1 - 0.3
    arc_panel(bm, cx, cy, r + 0.012, b0, b1, c0, c1, DARK, 2)
    L = (b1 - b0) / deg
    for i in range(cells + 1):
        a = b0 + (b1 - b0) * i / cells
        arc_panel(bm, cx, cy, r + 0.035, a - 0.028 * deg, a + 0.028 * deg, c0, c1, REDW)
    k = max(2, int((c1 - c0) / (L / cells)))
    for i in range(k + 1):
        z = c0 + (c1 - c0) * i / k
        arc_panel(bm, cx, cy, r + 0.04, b0, b1, z - 0.028, z + 0.028, REDW, 2)
        for j in range(cells):
            q = V((cx, cy, z)) + pol(r + 0.055, b0 + (b1 - b0) * (j + 0.5) / cells)
            s = pol(0.05, b0 + 90 + (b1 - b0) * (j + 0.5) / cells)
            face(bm, [q - s, q - V((0, 0, 0.05)), q + s, q + V((0, 0, 0.05))], LATT)


def drum_wall(bm, cx, cy, r, z0, z_door, z_top, bays=12, off=15.0, open_bays=()):
    """Twelve red columns, lattice windows above, lattice doors (or an open doorway) below."""
    step = 360.0 / bays
    lathe(bm, [(r - 0.25, z0), (r - 0.25, z_top)], cx, cy, 96, RED, False)
    lathe(bm, [(r + 0.35, z0), (r + 0.35, z0 + 0.25), (r - 0.2, z0 + 0.25)], cx, cy, 96, STONE, False)
    for i in range(bays):
        a = off + step * i
        mid = a + step / 2
        q = pol(r, a)
        prism(bm, (cx + q.x, cy + q.y, z0), (cx + q.x, cy + q.y, z_top), 0.52, n=14, mat=RED)
        prism(bm, (cx + q.x, cy + q.y, z0), (cx + q.x, cy + q.y, z0 + 0.45), 0.72, n=14, mat=STONE, cap=True)
        inner = step * 0.86
        for j in range(3):                                                     # the row of lattice windows
            lattice_panel(bm, cx, cy, r - 0.18, mid - inner / 2 + inner * j / 3 + 0.15, mid - inner / 2 + inner * (j + 1) / 3 - 0.15, z_door + 0.25, z_top - 0.12, 7)
        arc_panel(bm, cx, cy, r - 0.17, a, a + step, z_door - 0.06, z_door + 0.16, REDW, 6)
        open_ = i in open_bays
        for j in range(4):
            if open_ and j in (1, 2):
                continue
            a0, a1 = mid - inner / 2 + inner * j / 4, mid - inner / 2 + inner * (j + 1) / 4
            lattice_panel(bm, cx, cy, r - 0.16, a0 + 0.12, a1 - 0.12, z0 + 1.05, z_door - 0.12, 5)
            arc_panel(bm, cx, cy, r - 0.16, a0 + 0.12, a1 - 0.12, z0 + 0.35, z0 + 0.95, RED, 2)
            arc_panel(bm, cx, cy, r - 0.13, a0 + 0.45, a1 - 0.45, z0 + 0.50, z0 + 0.80, GOLD, 2)
        if open_:
            arc_panel(bm, cx, cy, r - 0.14, mid - inner / 4, mid + inner / 4, z0 + 0.25, z_door - 0.08, WIN, 4)
            for aa in (mid - inner / 4, mid + inner / 4):
                q = pol(r + 0.15, aa)
                prism(bm, (cx + q.x, cy + q.y, z0), (cx + q.x, cy + q.y, z_door), 0.11, n=6, mat=REDW)


def glyphs(bm, chars, x, y, z, size, gap, m=GOLD):
    """Chinese characters as flat gilt meshes facing local -y."""
    for i, ch in enumerate(chars):
        cu = bpy.data.curves.new("g", "FONT")
        cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude, cu.offset = ch, size, "CENTER", "CENTER", 0.04, size * 0.012
        o = bpy.data.objects.new("g", cu)
        bpy.context.scene.collection.objects.link(o)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        T = Matrix.Translation((x, y, z - gap * i)) @ Matrix.Rotation(math.pi / 2, 4, "X")
        vs = [bm.verts.new(T @ v.co) for v in me.vertices]
        for p in me.polygons:
            try:
                f = bm.faces.new([vs[k] for k in p.vertices])
                f.material_index = m
            except ValueError:
                pass
        bpy.data.objects.remove(o)


def name_board(bm, y, z0, z1, w, chars):
    """The upright blue name board in its carved gilt frame."""
    box(bm, -w / 2, y, w / 2, y + 0.45, z0, z1, GOLD)
    box(bm, -w / 2 - 0.35, y + 0.05, w / 2 + 0.35, y + 0.4, z1 - 0.45, z1 + 0.15, GOLD)
    box(bm, -w / 2 - 0.2, y + 0.05, w / 2 + 0.2, y + 0.4, z0 - 0.12, z0 + 0.3, GOLD)
    m = w * 0.18
    box(bm, -w / 2 + m, y - 0.05, w / 2 - m, y + 0.1, z0 + m, z1 - m, BOARD)
    for i in range(46):                                                         # the carving on the frame
        t = i / 46
        for x, zz in ((-w / 2 + m / 2, z0 + (z1 - z0) * t), (w / 2 - m / 2, z0 + (z1 - z0) * t)):
            prism(bm, (x, y - 0.1, zz), (x, y + 0.05, zz), 0.13 + 0.06 * (i % 2), n=6, mat=GOLD, cap=True)
    for i in range(16):
        for zz in (z0 + m / 2, z1 - m / 2):
            x = -w / 2 + w * (i + 0.5) / 16
            prism(bm, (x, y - 0.1, zz), (x, y + 0.05, zz), 0.14 + 0.05 * (i % 2), n=6, mat=GOLD, cap=True)
    h = z1 - z0 - 2 * m
    size = min((w - 2 * m) * 0.62, h / len(chars) * 0.78)
    glyphs(bm, chars, 0.0, y - 0.09, (z0 + z1) / 2 + h / len(chars) * (len(chars) - 1) / 2, size, h / len(chars))


def gold_top(bm, x, y, z, s=1.0):
    """The gilded ball finial on its two collars."""
    lathe(bm, [(1.5 * s, z - 0.2), (1.6 * s, z + 0.15 * s), (1.35 * s, z + 0.35 * s), (1.35 * s, z + 0.9 * s), (1.65 * s, z + 1.15 * s), (1.5 * s, z + 1.4 * s), (0.9 * s, z + 1.45 * s)], x, y, 48, TILE2, False)
    lathe(bm, [(0.9 * s, z + 1.45 * s), (1.0 * s, z + 1.6 * s), (0.7 * s, z + 1.75 * s), (0.66 * s, z + 2.35 * s), (0.9 * s, z + 2.5 * s), (0.6 * s, z + 2.65 * s),
               (0.7 * s, z + 2.8 * s), (0.98 * s, z + 3.35 * s), (1.07 * s, z + 3.9 * s), (0.96 * s, z + 4.4 * s), (0.62 * s, z + 4.68 * s), (0.04, z + 4.75 * s)], x, y, 32, GOLD, True)


def hall(bm):
    T = TERR
    # storey 1: columns and doors, two painted beams, brackets, the widest roof
    drum_wall(bm, 0, 0, 13.0, T, T + 3.55, T + 4.95, open_bays=(7, 8, 9, 2, 5, 11))
    painted_band(bm, 0, 0, 13.05, T + 4.95, T + 6.55, rows=2)
    brackets(bm, 0, 0, 13.0, T + 6.55, T + 7.55, 1.9, 120)
    p1 = profile(16.2, T + 7.9, 11.3, T + 10.35)
    cone_roof(bm, 0, 0, p1, 170, 0.13, soffit_r=13.0)
    # storey 2
    lathe(bm, [(11.4, T + 10.25), (11.5, T + 10.6), (11.0, T + 10.95), (10.9, T + 11.1)], n=120, mat=TILE2, smooth=False)
    painted_band(bm, 0, 0, 10.85, T + 11.05, T + 12.6, rows=1)
    brackets(bm, 0, 0, 10.8, T + 12.6, T + 13.75, 2.05, 100)
    p2 = profile(13.9, T + 14.1, 7.9, T + 17.0)
    cone_roof(bm, 0, 0, p2, 144, 0.13, soffit_r=10.8)
    # storey 3
    lathe(bm, [(8.0, T + 16.9), (8.1, T + 17.25), (7.6, T + 17.6), (7.45, T + 17.75)], n=120, mat=TILE2, smooth=False)
    painted_band(bm, 0, 0, 7.4, T + 17.7, T + 19.25, rows=1)
    brackets(bm, 0, 0, 7.35, T + 19.25, T + 20.95, 2.25, 72)
    p3 = [(10.45, T + 21.3), (9.4, T + 21.75), (8.2, T + 22.4), (7.0, T + 23.1), (5.6, T + 23.95), (4.3, T + 24.75), (3.1, T + 25.6), (2.15, T + 26.35), (1.5, T + 27.1)]
    cone_roof(bm, 0, 0, p3, 110, 0.13, soffit_r=7.35)
    gold_top(bm, 0, 0, T + 27.05, 1.0)
    # thin wire rails round each eave edge, as in the close photos
    for p in (p1, p2, p3):
        r, z = p[0]
        lathe(bm, [(r + 0.22, z + 0.38), (r + 0.25, z + 0.41), (r + 0.22, z + 0.44)], n=112, mat=DARK)
        for i in range(48):
            q = pol(1, 7.5 * i)
            prism(bm, (q.x * (r + 0.05), q.y * (r + 0.05), z), (q.x * (r + 0.22), q.y * (r + 0.22), z + 0.42), 0.02, n=3, mat=DARK)
    name_board(bm, -10.75, T + 17.55, T + 22.35, 3.5, "祈年殿")
    for x in (-0.9, 0.9):                                                        # the two struts that hold the board
        pf.beam(bm, V((x, -10.4, T + 19.0)), V((x, -7.4, T + 19.0)), 0.25, mat=RED)
    # bronze incense pots beside the south door
    for x in (-4.6, 4.6):
        lathe(bm, [(0.28, T), (0.2, T + 0.35), (0.5, T + 0.6), (0.52, T + 0.9), (0.4, T + 1.0), (0.22, T + 1.1), (0.04, T + 1.28)], x, -16.0, 16, BRONZE)


# ---------------------------------------------------------------- marble terraces
def post(bm, p, n):
    """A baluster post with its carved cap, and the dragon-head spout below it."""
    u = V((-n.y, n.x, 0))
    obox(bm, p, u, n, 0.28, 0.28, 0.98, WHITE)
    x, y, z = p
    lathe(bm, [(0.13, z + 0.98), (0.19, z + 1.04), (0.13, z + 1.10), (0.17, z + 1.18), (0.18, z + 1.34), (0.12, z + 1.45), (0.02, z + 1.48)], x, y, 7, WHITE, False)


def rail(bm, pts, z, spouts=True):
    """A carved balustrade along a polyline of points (x, y): posts, pierced panels, a top rail. z may be a function of the point index."""
    zf = z if callable(z) else (lambda i: z)
    for i, (x, y) in enumerate(pts):
        j = min(i + 1, len(pts) - 1)
        k = max(0, j - 1)
        d = V((pts[j][0] - pts[k][0], pts[j][1] - pts[k][1], 0)).normalized()
        n = V((d.y, -d.x, 0))
        post(bm, V((x, y, zf(i))), n)
        if spouts:
            q = V((x, y, zf(i) - 0.30))
            prism(bm, q, q + n * 0.75 + V((0, 0, -0.05)), 0.17, 0.10, n=6, mat=CARVE, cap=True)
        if i + 1 < len(pts):
            a, b = V((x, y, zf(i))), V((pts[i + 1][0], pts[i + 1][1], zf(i + 1)))
            e = (b - a).normalized()
            t = V((-e.y, e.x, 0)).normalized() * 0.07

            def slab(z0, z1, s0=0.0, s1=1.0, th=1.0):
                p, q = a.lerp(b, s0), a.lerp(b, s1)
                loft(bm, [[p - t * th + V((0, 0, h)), q - t * th + V((0, 0, h)), q + t * th + V((0, 0, h)), p + t * th + V((0, 0, h))] for h in (z0, z1)], WHITE)
            slab(0.0, 0.42)                                    # the solid lower panel
            slab(0.74, 0.90, th=1.5)                           # the hand rail
            for s0, s1 in ((0.0, 0.14), (0.40, 0.60), (0.86, 1.0)):      # the pierced supports under it
                slab(0.42, 0.74, s0, s1)
            slab(0.10, 0.32, 0.18, 0.82, 1.35)


STAIRS = ((270, 11.5, True), (90, 11.5, True), (0, 7.0, False), (180, 7.0, False))      # bearing in the local frame (degrees from +x), width, carved centre


def arc_pts(r, a0, a1, sp=1.75):
    n = max(1, round(math.radians(a1 - a0) * r / sp))
    return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def flight_up(bm, ang, w, r_top, z0, z1, carved, run=0.34, rails=True, cx=0.0, cy=0.0):
    """A stair that runs outward from a tier face at radius r_top (z1) down to z0, real steps."""
    d, s = pol(1, ang), pol(1, ang + 90)
    o = V((cx, cy, 0))
    n = max(3, round((z1 - z0) / 0.17))
    rise = (z1 - z0) / n
    ramp = w * 0.22 if carved else 0.0
    parts = [(-w / 2, -ramp / 2), (ramp / 2, w / 2)] if carved else [(-w / 2, w / 2)]
    for a, b in parts:
        for i in range(n):
            za = z1 - rise * (i + 1)
            r0, r1 = r_top + run * i - 0.05, r_top + run * (i + 1)
            loft(bm, [[o + d * r + s * q + V((0, 0, h)) for r, q in ((r0, a), (r1, a), (r1, b), (r0, b))] for h in (z0 - 0.02 if r_top > 15 else max(z0 - 0.02, za - 0.5), za + 0.001 * i)], STONE)
    L = run * n
    if carved:                                           # the carved slab up the middle, with its dragons in relief
        top = [o + d * (r_top - 0.05) + s * q + V((0, 0, z1 + 0.05)) for q in (-ramp / 2, ramp / 2)]
        bot = [o + d * (r_top + L) + s * q + V((0, 0, z0 + 0.12)) for q in (ramp / 2, -ramp / 2)]
        face(bm, [top[0], bot[1], bot[0], top[1]], CARVE)
        face(bm, [top[0], o + d * (r_top + 0.4) + s * (-ramp / 2) + V((0, 0, z0)), bot[1]], CARVE)
        face(bm, [top[1], bot[0], o + d * (r_top + 0.4) + s * (ramp / 2) + V((0, 0, z0))], CARVE)
        for i in range(26):
            t = (i + 0.5) / 26
            p = o + d * (r_top + L * t) + s * (ramp * 0.28 * math.sin(i * 1.9)) + V((0, 0, z1 + (z0 + 0.08 - z1) * t + 0.03))
            lathe(bm, [(0.34, p.z - 0.04), (0.22, p.z + 0.035), (0.03, p.z + 0.05)], p.x, p.y, 7, CARVE, False)
    if rails:
        for q in (-w / 2 - 0.16, w / 2 + 0.16):
            m = max(2, round(L / 1.3))
            pts = [o + d * (r_top + L * i / m) + s * q for i in range(m + 1)]
            zz = lambda i, m=m: z1 + (z0 - z1) * i / m
            loft(bm, [[o + d * r + s * (q + e) + V((0, 0, h)) for r, e, h in ((r_top - 0.1, -0.2, z0), (r_top + L, -0.2, z0), (r_top + L, 0.2, z0), (r_top - 0.1, 0.2, z0))],
                      [o + d * r + s * (q + e) + V((0, 0, h)) for r, e, h in ((r_top - 0.1, -0.2, z1), (r_top + L, -0.2, z0 + 0.05), (r_top + L, 0.2, z0 + 0.05), (r_top - 0.1, 0.2, z1))]], WHITE)
            rail(bm, [(p.x, p.y) for p in pts], zz, spouts=False)
    return L


def tiers(bm, radii, heights, stairs, paving=True):
    """Round marble terraces: radii bottom to top, the height of each top, stairs (angle, width, carved)."""
    z = 0.0
    for k, (r, zt) in enumerate(zip(radii, heights)):
        h = zt - z
        lathe(bm, [(r + 0.35, z - 0.05), (r + 0.35, z + 0.28), (r + 0.05, z + 0.34), (r - 0.18, z + 0.55), (r - 0.18, zt - 0.55), (r + 0.05, zt - 0.36), (r + 0.22, zt - 0.26), (r + 0.22, zt)], n=144, mat=WHITE, smooth=False)
        for zz in (z + 0.62, zt - 0.62):                          # the two thin mouldings of each tier face
            lathe(bm, [(r - 0.18, zz - 0.05), (r - 0.10, zz), (r - 0.18, zz + 0.05)], n=144, mat=STONE, smooth=False)
        rin = radii[k + 1] - 0.6 if k + 1 < len(radii) else 0.05
        face_ring = [(r + 0.22, zt), (rin, zt + 0.004)]
        lathe(bm, face_ring, n=144, mat=STONE, smooth=False)
        if paving:
            for rr in [rin + 1.7 * j for j in range(1, int((r - rin) / 1.7) + 1)]:
                lathe(bm, [(rr, zt + 0.012), (rr - 0.05, zt + 0.013)], n=144, mat=STONE2, smooth=False)
        gaps = sorted((a % 360, math.degrees((w / 2 + 0.35) / r)) for a, w, c in stairs)
        for i, (a, g) in enumerate(gaps):
            b, g2 = gaps[(i + 1) % len(gaps)]
            if b <= a:
                b += 360
            rail(bm, arc_pts(r - 0.05, a + g, b - g2), zt)
        for a, w, c in stairs:
            flight_up(bm, a, w, r, z, zt, c)
        z = zt


# ---------------------------------------------------------------- rectangular Chinese roofs and halls
def rect_roof(bm, L, D, ze, zr, lift=0.6, gable=False, rib=0.56, orn=1.0):
    """A hip roof (or hip-and-gable) over L x D centred on the origin, ridge along x: concave slopes, upturned corners, tile ribs."""
    hd = D / 2
    v0 = 0.52 if gable else 1.0
    nv, nu = 8, 22
    hx = lambda v: L / 2 - hd * min(v, v0)
    hy = lambda v: hd * (1 - v)
    zc = lambda v, s: ze + (zr - ze) * v ** 1.45 + lift * max(0.0, 1 - v * 1.8) ** 2 * abs(s) ** 5
    for sy in (-1, 1):
        g = [[V((hx(v) * (2 * i / nu - 1), sy * hy(v), zc(v, 2 * i / nu - 1))) for i in range(nu + 1)] for v in (j / nv for j in range(nv + 1))]
        for A, B in zip(g, g[1:]):
            for i in range(nu):
                q = [A[i], A[i + 1], B[i + 1], B[i]]
                face(bm, q if sy < 0 else q[::-1], TILE, True)
        x = -L / 2 + rib / 2
        while x < L / 2:
            vm = min(1.0, (L / 2 - abs(x)) / hd)
            if gable and abs(x) <= hx(1.0):
                vm = 1.0
            pts = []
            for j in range(7):
                v = vm * j / 6
                pts.append(V((x, sy * hy(v), zc(v, x / max(0.1, hx(v))) + 0.015)))
            if vm > 0.04:
                strip(bm, pts, [V((0.12, 0, 0))] * 7, 1.0, 0.17, TILE2)
            x += rib
    vt = v0
    for sx in (-1, 1):
        g = [[V((sx * (L / 2 - hd * v), hy(v) * (2 * i / 12 - 1), zc(v, 2 * i / 12 - 1))) for i in range(13)] for v in (vt * j / 5 for j in range(6))]
        for A, B in zip(g, g[1:]):
            for i in range(12):
                q = [A[i], A[i + 1], B[i + 1], B[i]]
                face(bm, q if sx > 0 else q[::-1], TILE, True)
        y = -hd + rib / 2
        while y < hd:
            vm = min(vt, 1 - abs(y) / hd)
            if vm > 0.04:
                pts = [V((sx * (L / 2 - hd * v), y, zc(v, y / max(0.1, hy(v))) + 0.015)) for v in (vm * j / 5 for j in range(6))]
                strip(bm, pts, [V((0, 0.12, 0))] * 6, 1.0, 0.17, TILE2)
            y += rib
        if gable:                                                                      # the gable end: red board with gilt studs
            x = sx * hx(1.0)
            col = [V((x, sy * hy(v), zc(v, 1.0))) for sy in (1,) for v in (v0 + (1 - v0) * j / 4 for j in range(5))]
            pts = [V((x, -p.y, p.z)) for p in col] + col[::-1][1:]
            face(bm, pts if sx > 0 else pts[::-1], RED)
            for sy in (-1, 1):
                for a, b in zip(col, col[1:]):
                    pf.beam(bm, V((x + sx * 0.08, sy * a.y, a.z + 0.1)), V((x + sx * 0.08, sy * b.y, b.z + 0.1)), 0.34, mat=TILE2)
            prism(bm, (x, 0, ze + (zr - ze) * 0.7), (x + sx * 0.12, 0, ze + (zr - ze) * 0.7), 0.4, n=8, mat=GOLD, cap=True)
    # eave edge: red board, tile ends, underside
    for sy in (-1, 1):
        pts = [V((L / 2 * (2 * i / nu - 1), sy * hd, zc(0, 2 * i / nu - 1))) for i in range(nu + 1)]
        for a, b in zip(pts, pts[1:]):
            face(bm, [a, b, b - V((0, 0, 0.28)), a - V((0, 0, 0.28))][:: sy], REDW)
            face(bm, [a - V((0, 0, 0.28)), b - V((0, 0, 0.28)), V((b.x * 0.94, sy * (hd - 1.4), ze - 0.25)), V((a.x * 0.94, sy * (hd - 1.4), ze - 0.25))][:: sy], GREEN)
    for sx in (-1, 1):
        pts = [V((sx * L / 2, hd * (2 * i / 12 - 1), zc(0, 2 * i / 12 - 1))) for i in range(13)]
        for a, b in zip(pts, pts[1:]):
            face(bm, [a, b, b - V((0, 0, 0.28)), a - V((0, 0, 0.28))][:: -sx], REDW)
            face(bm, [a - V((0, 0, 0.28)), b - V((0, 0, 0.28)), V((sx * (L / 2 - 1.4), b.y * 0.9, ze - 0.25)), V((sx * (L / 2 - 1.4), a.y * 0.9, ze - 0.25))][:: -sx], GREEN)
    # ridges and their beasts
    rx = hx(1.0)
    loft(bm, [[V((x, y, z)) for x, y in ((-rx, -0.22 * orn), (rx, -0.22 * orn), (rx, 0.22 * orn), (-rx, 0.22 * orn))] for z in (zr - 0.15, zr + 0.6 * orn)], TILE2)
    for sx in (-1, 1):
        x = sx * rx
        for a, b, w in (((x, 0, zr), (x + sx * 0.25 * orn, 0, zr + 1.35 * orn), 0.5), ((x + sx * 0.2 * orn, 0, zr + 1.2 * orn), (x - sx * 0.45 * orn, 0, zr + 1.55 * orn), 0.3)):
            pf.beam(bm, V(a), V(b), w * orn, mat=TILE2)
        for sy in (-1, 1):
            path = [V((sx * (L / 2 - hd * v), sy * hy(v), zc(v, 1.0) + 0.14)) for v in (v0 * j / 7 for j in range(8))]
            for a, b in zip(path, path[1:]):
                pf.beam(bm, a, b, 0.30 * orn, mat=TILE2)
            for j in range(5):                                                       # the row of little beasts at each corner
                a = path[0].lerp(path[2], 0.08 + 0.19 * j)
                obox(bm, a + V((0, 0, 0.12)), V((1, 0, 0)), V((0, 1, 0)), 0.18 * orn, 0.18 * orn, (0.34 + 0.05 * j) * orn, TILE2)


def hall_rect(bm, L, D, z0, wall_h, roof_h, bays, over=2.2, gable=False, doors=None, back=False):
    """A columned hall: red walls and columns, painted beam, brackets, a blue tiled roof. Front on -y (and +y if back)."""
    x0, y0 = -L / 2, -D / 2
    zt = z0 + wall_h
    box(bm, x0 + 0.35, y0 + 0.9, -x0 - 0.35, -y0 - 0.35, z0, zt, WALLRED)
    box(bm, x0 + 0.2, y0 + 0.75, -x0 - 0.2, -y0 - 0.2, z0, z0 + 0.9, BRICK)
    step = L / bays
    for i in range(bays + 1):
        for y in (y0, -y0):
            x = max(x0 + 0.1, min(-x0 - 0.1, x0 + step * i))
            prism(bm, (x, y, z0), (x, y, zt), 0.3, n=10, mat=RED)
            prism(bm, (x, y, z0), (x, y, z0 + 0.22), 0.45, n=10, mat=STONE, cap=True)
    for i in range(bays):
        if doors is not None and i not in doors:
            continue
        xc = x0 + step * (i + 0.5)
        for sy in ([-1, 1] if back else [-1]):
            y = sy * (D / 2 - 0.9) if sy < 0 else sy * (D / 2 - 0.35)
            w, h = step * 0.82, wall_h * 0.78
            box(bm, xc - w / 2, y + sy * 0.0, xc + w / 2, y + sy * 0.10, z0 + 0.2, z0 + h, RED)
            for j in range(4):
                a = xc - w / 2 + w * j / 4 + 0.08
                b = a + w / 4 - 0.16
                face(bm, [V((a, y + sy * 0.12, z0 + h * 0.34)), V((b, y + sy * 0.12, z0 + h * 0.34)), V((b, y + sy * 0.12, z0 + h - 0.12)), V((a, y + sy * 0.12, z0 + h - 0.12))][:: -sy], DARK)
                for k in range(1, 4):
                    u = a + (b - a) * k / 4
                    face(bm, [V((u - 0.025, y + sy * 0.14, z0 + h * 0.34)), V((u + 0.025, y + sy * 0.14, z0 + h * 0.34)), V((u + 0.025, y + sy * 0.14, z0 + h - 0.12)), V((u - 0.025, y + sy * 0.14, z0 + h - 0.12))][:: -sy], LATT)
                for k in range(1, 8):
                    v = z0 + h * 0.34 + (h * 0.66 - 0.12) * k / 8
                    face(bm, [V((a, y + sy * 0.145, v - 0.022)), V((b, y + sy * 0.145, v - 0.022)), V((b, y + sy * 0.145, v + 0.022)), V((a, y + sy * 0.145, v + 0.022))][:: -sy], LATT)
    # the painted beam all round, with gilt lines and panels
    for z, h, m in ((zt, 1.0, TEAL), (zt + 0.06, 0.07, GOLD), (zt + 0.87, 0.07, GOLD)):
        e = 0.16 if m == TEAL else 0.19
        box(bm, x0 - e, y0 - e, -x0 + e, -y0 + e, z, z + h, m)
    for i in range(bays):
        xc = x0 + step * (i + 0.5)
        for sy in (-1, 1):
            y = sy * (D / 2 + 0.2)
            box(bm, xc - step * 0.22, y - 0.03, xc + step * 0.22, y + 0.03, zt + 0.22, zt + 0.78, BLUE)
            box(bm, xc - step * 0.16, y - 0.05, xc + step * 0.16, y + 0.05, zt + 0.43, zt + 0.57, GOLD)
    zb = zt + 1.0
    box(bm, x0, y0, -x0, -y0, zb, zb + 0.9, DARK)
    n = int(L / 1.1)
    for i in range(n + 1):
        for sy in (-1, 1):
            for k in range(3):
                x = x0 + L * i / n
                obox(bm, (x, sy * (D / 2 + 0.25 * k + 0.1), zb + 0.27 * k), (1, 0, 0), (0, sy, 0), 0.34 + 0.12 * k, 0.35, 0.2, BLUE if (i + k) % 2 else GREEN)
    m = int(D / 1.1)
    for i in range(m + 1):
        for sx in (-1, 1):
            for k in range(3):
                obox(bm, (sx * (L / 2 + 0.25 * k + 0.1), y0 + D * i / m, zb + 0.27 * k), (0, 1, 0), (sx, 0, 0), 0.34 + 0.12 * k, 0.35, 0.2, BLUE if (i + k) % 2 else GREEN)
    rect_roof(bm, L + 2 * over, D + 2 * over, zb + 1.15, zb + 1.15 + roof_h, 0.65, gable)
    return zb + 1.15 + roof_h


def platform(bm, x0, y0, x1, y1, h, stairs=(), rails=True):
    """A white marble platform with balustrade; stairs [(side 's'/'n', centre x, width)]."""
    box(bm, x0, y0, x1, y1, -0.05, h, WHITE)
    box(bm, x0 - 0.2, y0 - 0.2, x1 + 0.2, y1 + 0.2, h - 0.22, h - 0.02, WHITE)
    box(bm, x0 - 0.2, y0 - 0.2, x1 + 0.2, y1 + 0.2, -0.05, 0.3, STONE)
    for side, xc, w in stairs:
        sy = -1 if side == "s" else 1
        flight_up(bm, 270 if side == "s" else 90, w, abs(y0 if side == "s" else y1), 0.0, h, False, rails=False, cx=xc, cy=0.0)
    if not rails:
        return
    for y, side in ((y0 + 0.25, "s"), (y1 - 0.25, "n")):
        gaps = sorted((xc - w / 2 - 0.3, xc + w / 2 + 0.3) for s, xc, w in stairs if s == side)
        a = x0 + 0.25
        for g0, g1 in gaps + [(x1 - 0.25, x1)]:
            if g0 - a > 1:
                m = max(1, round((g0 - a) / 1.7))
                pts = [(a + (g0 - a) * i / m, y) for i in range(m + 1)]
                rail(bm, pts if side == "s" else pts[::-1], h)
            a = g1
    for x, d in ((x0 + 0.25, -1), (x1 - 0.25, 1)):
        m = max(1, round((y1 - y0 - 0.5) / 1.7))
        pts = [(x, y0 + 0.25 + (y1 - y0 - 0.5) * i / m) for i in range(m + 1)]
        rail(bm, pts if d > 0 else pts[::-1], h)


def gate_of_prayer(bm):
    """Five bays, three open doorways, a single hip roof, on a low marble platform."""
    platform(bm, -20, -9.5, 20, 9.5, 1.6, [("s", 0, 7), ("s", -11, 4), ("s", 11, 4), ("n", 0, 7), ("n", -11, 4), ("n", 11, 4)])
    hall_rect(bm, 30, 10, 1.6, 5.0, 4.4, 5, 2.8, False, doors=(0, 4), back=True)
    for x in (-6, 0, 6):                                                        # the open doorways, red leaves folded back
        for sy in (-1, 1):
            y = sy * 4.75
            box(bm, x - 2.1, min(y, y + sy * 0.12), x + 2.1, max(y, y + sy * 0.12), 1.6, 5.6, WIN)
            for d in (-2.3, 2.3):
                box(bm, x + d - 0.22, y - 0.6 if sy < 0 else y, x + d + 0.22, y if sy < 0 else y + 0.6, 1.6, 5.6, RED)
    name_board(bm, -5.6, 7.0, 9.2, 1.7, "祈年门")


def annex(bm, L=46.0, D=12.0):
    platform(bm, -L / 2 - 1.5, -D / 2 - 2.0, L / 2 + 1.5, D / 2 + 1.0, 1.4, [("s", 0, 6)])
    hall_rect(bm, L, D, 1.4, 4.8, 5.0, 9, 2.4, True, doors=(2, 3, 4, 5, 6))


def huangqian(bm):
    platform(bm, -20, -12, 20, 9.5, 2.0, [("s", 0, 7)])
    hall_rect(bm, 27, 11, 2.0, 5.4, 4.8, 5, 2.6, False, doors=(1, 2, 3))
    name_board(bm, -6.2, 7.6, 9.8, 1.7, "皇乾殿")


def arch_hole(bm, x, y, w, h, side):
    """A dark round-headed passage on a wall face at y (side = outward sign)."""
    r = w / 2
    pts = [V((x - r, y + side * 0.06, 0.05)), V((x + r, y + side * 0.06, 0.05))] + [V((x + r * math.cos(math.pi * i / 10), y + side * 0.06, h - r + r * math.sin(math.pi * i / 10))) for i in range(11)]
    face(bm, pts if side < 0 else pts[::-1], WIN)
    for i in range(10):
        a, b = math.pi * i / 10, math.pi * (i + 1) / 10
        pf.beam(bm, V((x + (r + 0.15) * math.cos(a), y + side * 0.1, h - r + (r + 0.15) * math.sin(a))), V((x + (r + 0.15) * math.cos(b), y + side * 0.1, h - r + (r + 0.15) * math.sin(b))), 0.3, mat=WHITE)


def triple_gate(bm, spread=9.0, wall=WALLRED, w=7.0, h=5.6, arched=True):
    """Three gate pavilions side by side, the middle one taller, each a thick wall with an arch and a tiled roof."""
    for x, k in ((-spread, 0.85), (0.0, 1.0), (spread, 0.85)):
        ww, hh = w * k, h * k
        box(bm, x - ww / 2, -2.4, x + ww / 2, 2.4, 0, hh, wall)
        box(bm, x - ww / 2 - 0.15, -2.55, x + ww / 2 + 0.15, 2.55, 0, 0.9, WHITE)
        for sy in (-1, 1):
            if arched:
                arch_hole(bm, x, sy * 2.4, ww * 0.46, hh * 0.74, sy)
        box(bm, x - ww / 2 - 0.2, -2.6, x + ww / 2 + 0.2, 2.6, hh, hh + 0.55, GREEN)
        box(bm, x - ww / 2 - 0.25, -2.65, x + ww / 2 + 0.25, 2.65, hh + 0.5, hh + 0.65, GOLD)
        box(bm, x - ww / 2 - 0.1, -2.5, x + ww / 2 + 0.1, 2.5, hh + 0.6, hh + 1.05, DARK)
        s = bmesh.new()
        rect_roof(s, ww + 0.8, 7.4, hh + 1.15, hh + 3.4 * k, 0.45, True, 0.55, 0.65)
        merge(bm, s, Matrix.Translation((x, 0, 0)))


def merge(bm, src, T):
    bmesh.ops.transform(src, matrix=T, verts=src.verts)
    vs = {}
    for v in src.verts:
        vs[v] = bm.verts.new(v.co)
    for f in src.faces:
        try:
            g = bm.faces.new([vs[v] for v in f.verts])
            g.material_index, g.smooth = f.material_index, f.smooth
        except ValueError:
            pass
    src.free()


def court_wall(bm, pts, h=3.6, m=WALLRED, closed=False):
    """A wall along map points: plinth, painted or brick face, a little tiled roof on top."""
    P = [V((x, y, 0)) for x, y in pts]
    if closed:
        P.append(P[0])
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        if L < 0.3:
            continue
        u = (b - a) / L
        n = V((-u.y, u.x, 0))

        def sec(x0, z0, x1, z1, mm):
            loft(bm, [[a + u * -0.3 + n * e + V((0, 0, z)) for e, z in ((-x0, z0), (x0, z0), (x1, z1), (-x1, z1))], [b + u * 0.3 + n * e + V((0, 0, z)) for e, z in ((-x0, z0), (x0, z0), (x1, z1), (-x1, z1))]], mm)
        sec(0.62, -0.05, 0.6, 0.7, STONE2)
        sec(0.5, 0.65, 0.45, h, m)
        sec(0.62, h - 0.02, 0.66, h + 0.16, GREEN)
        sec(0.95, h + 0.14, 0.14, h + 0.85, TILE)
        sec(0.17, h + 0.82, 0.14, h + 1.08, TILE2)
        k = int(L / 0.65)
        for i in range(k):
            p = a + u * ((i + 0.5) * L / k)
            for s in (-1, 1):
                strip(bm, [p + n * (s * 0.95) + V((0, 0, h + 0.16)), p + n * (s * 0.15) + V((0, 0, h + 0.86))], [u * 0.12] * 2, 1.0, 0.14, TILE2)


def lingxing(bm, spread=6.0, k=1.0):
    """The white marble gates of the Circular Mound: three frames of two posts and a lintel."""
    for x, s in ((-spread, 0.85), (0.0, 1.0), (spread, 0.85)):
        w, h = 2.9 * s * k, 4.6 * s * k
        for d in (-w / 2, w / 2):
            obox(bm, (x + d, 0, 0), (1, 0, 0), (0, 1, 0), 0.5, 0.5, h + 0.8, WHITE)
            lathe(bm, [(0.3, h + 0.8), (0.4, h + 1.1), (0.22, h + 1.4), (0.02, h + 1.6)], x + d, 0, 8, WHITE, False)
            obox(bm, (x + d * 1.28, 0, 0), (1, 0, 0), (0, 1, 0), 0.35, 1.5, 1.0, WHITE)
        box(bm, x - w / 2 - 0.2, -0.18, x + w / 2 + 0.2, 0.18, h - 0.35, h + 0.1, WHITE)
        box(bm, x - w / 2, -0.12, x + w / 2, 0.12, h + 0.35, h + 0.6, WHITE)
        prism(bm, (x, 0, h + 0.55), (x, 0, h + 1.15), 0.28, 0.05, n=8, mat=WHITE)


def kiosk(bm, x, y, z=0.0, s=1.0):
    """The red six-sided lamp houses that stand in the courts."""
    for i in range(6):
        q = pol(0.75 * s, 60 * i)
        prism(bm, (x + q.x, y + q.y, z), (x + q.x, y + q.y, z + 2.3 * s), 0.09 * s, n=6, mat=RED)
    lathe(bm, [(0.72 * s, z + 0.8 * s), (0.72 * s, z + 2.2 * s)], x, y, 6, RED, False)
    for i in range(6):
        arc_panel(bm, x, y, 0.735 * s * math.cos(math.radians(30)) / math.cos(math.radians(18)), 60 * i + 12, 60 * i + 48, z + 1.0 * s, z + 2.0 * s, LATT)
    lathe(bm, [(0.66 * s, z + 2.16 * s), (1.3 * s, z + 2.2 * s), (1.35 * s, z + 2.35 * s), (0.6 * s, z + 2.75 * s), (0.12 * s, z + 3.35 * s), (0.02, z + 3.5 * s)], x, y, 6, REDW, False)


def censer(bm, x, y, s=1.0):
    for i in range(3):
        q = pol(0.5 * s, 120 * i)
        prism(bm, (x + q.x, y + q.y, 0), (x + q.x * 0.7, y + q.y * 0.7, 0.7 * s), 0.13 * s, n=6, mat=BRONZE)
    lathe(bm, [(0.2, 0.55 * s), (0.75 * s, 0.8 * s), (0.8 * s, 1.35 * s), (0.68 * s, 1.45 * s), (0.78 * s, 1.6 * s), (0.05, 1.65 * s)], x, y, 14, BRONZE)


# ---------------------------------------------------------------- the Imperial Vault and the Circular Mound
def vault(bm):
    stair = ((270, 5.0, True),)
    tiers(bm, [10.6], [2.6], stair, paving=False)
    T = 2.6
    drum_wall(bm, 0, 0, 7.8, T, T + 3.6, T + 5.2, open_bays=(8,))
    painted_band(bm, 0, 0, 7.85, T + 5.2, T + 6.4, rows=1)
    brackets(bm, 0, 0, 7.8, T + 6.4, T + 7.6, 1.7, 72)
    p = [(10.2, T + 7.9), (8.9, T + 8.4), (7.4, T + 9.1), (5.8, T + 10.1), (4.1, T + 11.4), (2.5, T + 12.9), (1.4, T + 14.1), (0.9, T + 14.8)]
    cone_roof(bm, 0, 0, p, 104, 0.12, soffit_r=7.8)
    gold_top(bm, 0, 0, T + 14.75, 0.46)
    name_board(bm, -10.0, T + 5.6, T + 8.0, 1.8, "皇穹宇")


def paving(bm, poly, z, sx=3.2, sy=1.6, mats=(PAVE, PAVE, PAVE2, PAVE3)):
    """Grey brick slabs in courses, clipped to a polygon (map points)."""
    L = [local(*p) for p in poly]
    xs, ys = [p[0] for p in L], [p[1] for p in L]
    j, y = 0, min(ys)
    while y < max(ys):
        x = min(xs) - (j % 2) * sx / 2
        while x < max(xs):
            if pf_city.inside(L, x + sx / 2, y + sy / 2):
                face(bm, [V((*world(a, b), z)) for a, b in ((x, y), (x + sx, y), (x + sx, y + sy), (x, y + sy))], rnd.choice(mats))
            x += sx
        y += sy
        j += 1


def path(bm, x0, y0, x1, y1, z, m=PATH, sy=2.4):
    n = max(1, round(abs(y1 - y0) / sy))
    for i in range(n):
        a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n - 0.06
        face(bm, [V((*world(x, y), z)) for x, y in ((x0, a), (x1, a), (x1, b), (x0, b))], m)


def put(name, bm, x, y, rot=0.0, z=0.0):
    """A part built at the origin, placed at a map point on the temple's axis."""
    return done(name, bm, M, BEAR + rot, (x, y), z)


def build(mp):
    M[:] = materials()
    b = bmesh.new()
    tiers(b, [45.23, 39.78, 33.78], [2.05, 4.1, TERR], STAIRS)
    put("th_terraces", b, *AT)
    b = bmesh.new()
    hall(b)
    put("th_hall", b, *AT)

    # ---- the court: paving, central path, side halls, the south gate, the Imperial Hall of Heaven
    court = [(-77, -133), (88, -128), (81, 62), (-82, 58)]
    west = [(-108, -135), (-76, -134), (-77, -76), (-108, -77)]
    north = [(-18, 58), (20, 60), (19, 96), (-17, 95)]
    g = bmesh.new()
    for p in (court, west, north):
        paving(g, p, 0.06, 2.4, 1.2)
    path(g, -3.6, -128, 3.6, -49, 0.09)
    path(g, -3.6, 49, 3.6, 72, 0.09)
    for x in (-9.5, 8.5):
        path(g, x, -128, x + 1.0, -52, 0.085)
    done("th_paving", g, M)
    for name, (wx, wy), rot, fn in (("th_gate_prayer", (7.0, -99.6), 0, gate_of_prayer), ("th_annex_east", (57.8, -64.7), 270, annex),
                                    ("th_annex_west", (-44.9, -69.0), 90, annex), ("th_huangqian", (-2.0, 80.0), 0, huangqian)):
        b = bmesh.new()
        fn(b)
        put(name, b, wx, wy, rot)
    for name, (wx, wy), rot, args in (("th_gate_south", (7.9, -129.5), 0, dict(spread=10.5, w=8.0)), ("th_gate_north", (1.0, 60.0), 0, dict(spread=5.5, w=4.8, h=4.6)),
                                      ("th_gate_east", (85.8, -29.0), 90, dict(spread=5.8, w=5.2, h=4.8)), ("th_gate_west", (-77.8, -34.5), 90, dict(spread=5.8, w=5.2, h=4.8))):
        b = bmesh.new()
        triple_gate(b, **args)
        put(name, b, wx, wy, rot)
    w = bmesh.new()
    for pts in ([(-6, -130), (-2, -129.8)], [(-7, -129.8), (-75, -133), (-76, -104), (-78, -42)], [(-79, -27), (-82, 57), (-17, 60), (-9, 60)], [(12, 61), (19, 61), (81, 63), (84, -19)],
                [(85, -39), (88, -127), (23, -129)], [(-75, -133), (-105, -134), (-108, -77), (-80, -76)], [(-105, -134), (-105, -146), (-39, -143)],
                [(-53, -93), (-53, -101), (-14, -101)], [(28, -99), (68, -98), (67, -89)], [(-17, 61), (-18, 95), (20, 96), (19, 61)]):
        court_wall(w, pts)
    done("th_court_walls", w, M)
    k = bmesh.new()
    for x, y in ((-16, -44), (-26, -40), (-36, -31), (20, -44), (30, -40), (40, -31), (-14, -60), (17, -60)):
        kiosk(k, *world(x, y))
    for x, y in ((-7, -58), (10, -58), (-7, -75), (10, -75), (-19, -52), (22, -52)):
        censer(k, *world(x, y), 0.6)
    for x, y in ((-28, -52), (31, -52), (-12, 52), (13, 52)):
        for i in range(2):
            kiosk(k, *world(x + 4 * i, y), 0.0, 0.55)
    done("th_court_things", k, M)

    # ---- the Danbi Bridge: a broad raised walk from the south gate to the Vault, paler down the middle
    d = bmesh.new()
    y0, y1 = -491.0, -138.0
    loft(d, [[V((*world(x, y), z)) for x, y in ((-13.0, y0), (16.0, y0), (16.0, y1), (-13.0, y1))] for z in (-0.05, 0.9)], BRICK)
    for s, x in ((-1, -13.2), (1, 16.2)):
        loft(d, [[V((*world(x + a, y), z)) for a, y in ((-0.3, y0), (0.3, y0), (0.3, y1), (-0.3, y1))] for z in (0.72, 1.06)], STONE)
    paving(d, [world(-12.9, y0 + 0.1), world(15.9, y0 + 0.1), world(15.9, y1 - 0.1), world(-12.9, y1 - 0.1)], 0.92)
    path(d, -2.4, y0, 5.4, y1, 0.95, PATH, 1.9)
    for x in (-8.4, 10.4):
        path(d, x, y0, x + 0.9, y1, 0.945, STONE)
    for end, s in ((y1, 1), (y0, -1)):
        for i in range(5):
            loft(d, [[V((*world(x, y), z)) for x, y in ((-13.0, end), (16.0, end), (16.0, end + s * (3.2 - 0.6 * i)), (-13.0, end + s * (3.2 - 0.6 * i)))] for z in (-0.05, 0.18 * (i + 1) - 0.01 * i)], STONE)
    done("th_danbi_bridge", d, M)

    # ---- the Imperial Vault of Heaven inside the round Echo Wall
    b = bmesh.new()
    vault(b)
    put("th_vault", b, 26.8, -564.5)
    for sx, wx, wy in ((1, 46.2, -586.0), (-1, 8.6, -588.5)):
        b = bmesh.new()
        hall_rect(b, 16, 5.0, 0.0, 3.6, 2.6, 5, 1.4, True)
        put("th_vault_side_%d" % (sx > 0), b, wx, wy, 270 if sx > 0 else 90)
    echo = [(17, -618), (9, -614), (1, -608), (-5, -600), (-8, -590), (-7, -578), (-5, -570), (0, -563), (4, -558), (10, -555), (17, -552), (25, -551), (33, -552), (41, -554), (49, -560),
            (55, -568), (58, -578), (58, -590), (55, -600), (50, -607), (42, -614), (34, -618)]
    w = bmesh.new()
    court_wall(w, echo, 3.7, BRICK)
    court_wall(w, [(9, -616), (10, -655)], 3.4)
    court_wall(w, [(41, -616), (43, -655)], 3.4)
    done("th_echo_wall", w, M)
    b = bmesh.new()
    triple_gate(b, spread=7.0, wall=WALLRED, w=5.4, h=4.6)
    put("th_gate_echo", b, 26.0, -618.5)
    b = bmesh.new()
    triple_gate(b, spread=8.0, wall=BRICK, w=6.4, h=5.0)
    put("th_gate_chengzhen", b, 23.5, -497.0)
    g = bmesh.new()
    paving(g, echo, 0.07, 2.2, 1.1)
    paving(g, [(-12, -499), (60, -499), (75, -545), (55, -556), (25, -549), (0, -556), (-20, -540)], 0.05)
    paving(g, [(-55, -658), (115, -655), (118, -823), (-51, -826)], 0.05)
    paving(g, [(8, -617), (43, -617), (43, -655), (9, -655)], 0.06, 2.2, 1.1)
    path(g, -1.6, -550, 5.0, -512, 0.1)
    done("th_paving_south", g, M)

    # ---- the Circular Mound: three marble tiers, a round wall, then a square one, white gates on four sides
    C = (29.8, -739.5)
    b = bmesh.new()
    tiers(b, [27.23, 19.43, 11.6], [1.75, 3.45, 5.15], tuple((a, 4.6, False) for a in (0, 90, 180, 270)))
    lathe(b, [(0.7, 5.15), (0.65, 5.32), (0.05, 5.33)], n=24, mat=STONE2)
    for k_ in range(1, 7):
        lathe(b, [(1.6 * k_, 5.165), (1.6 * k_ - 0.06, 5.166)], n=96, mat=STONE2, smooth=False)
    put("th_mound", b, *C)
    w = bmesh.new()
    for a0 in (0, 90, 180, 270):
        g = math.degrees(11.0 / 52.0)
        pts = [world_rel(C, 52.0, a0 + g + (90 - 2 * g) * i / 14) for i in range(15)]
        court_wall(w, pts, 1.6)
    sq = lambda x, y: (C[0] + x * math.cos(math.radians(BEAR)) + y * math.sin(math.radians(BEAR)), C[1] - x * math.sin(math.radians(BEAR)) + y * math.cos(math.radians(BEAR)))
    for a, c in ((( -84, -84), (-11, -84)), ((11, -84), (84, -84)), ((84, -84), (84, -11)), ((84, 11), (84, 84)), ((84, 84), (11, 84)), ((-11, 84), (-84, 84)), ((-84, 84), (-84, 11)), ((-84, -11), (-84, -84))):
        court_wall(w, [sq(*a), sq(*c)], 2.6)
    done("th_mound_walls", w, M)
    for i, (x, y, rot) in enumerate(((0, 52, 0), (0, -52, 0), (52, 0, 90), (-52, 0, 90), (0, 84, 0), (0, -84, 0), (84, 0, 90), (-84, 0, 90))):
        b = bmesh.new()
        lingxing(b)
        put("th_lingxing_%d" % i, b, *sq(x, y), rot)

    # ---- visitors, and the old cypresses planted in rows in the park's woods
    for pts, n in (([(-30, -38), (32, -38)], 26), ([(0, -50), (1, -95)], 22), ([(-40, -20), (-55, 20)], 10), ([(45, -20), (58, 20)], 10), ([(-20, 52), (22, 52)], 6)):
        pf.walk([(*world(*p), 0.1) for p in pts], n, 4.0)
    pf.walk([(*world(-4, -140), 0.96), (*world(-4, -486), 0.96)], 50, 3.0)
    pf.walk([(*world(7, -486), 0.96), (*world(7, -140), 0.96)], 40, 3.0)
    for r, z, n in ((43.0, 2.06, 26), (37.2, 4.11, 18), (24.0, TERR + 0.01, 30)):
        for a0, a1 in ((192, 258), (282, 348), (12, 78), (102, 168)):
            pf.walk([(*world(*pol(r, a0 + (a1 - a0) * i / 10).xy), z) for i in range(11)], n // 4, 1.4)
    rows(mp)
    for x, y in ((-16, -44), (20, -44), (-36, -31), (40, -31), (-7, -75), (10, -75), (0, -115), (-50, 0), (52, 0), (0, 54), (-30, 35), (32, 35)):
        pf.glow(*world(x, y), 3.0, 3.0, 1.0)
    return {"height": 38.0, "measures": measured()}


def measured():
    """The published figures, measured off the built meshes."""
    o = bpy.data.objects

    def across(name, z, C, mats=None):
        """Across the widest full ring (a lathe ring has 96 or more points at one radius) at height z."""
        me = o[name].data
        keep = {v for p in me.polygons if mats is None or p.material_index in mats for v in p.vertices}
        rings = collections.Counter(round(math.hypot(me.vertices[i].co.x - C[0], me.vertices[i].co.y - C[1]), 2)
                                    for i in keep if z is None or abs(me.vertices[i].co.z - z) < 0.006)
        return 2 * max(r for r, n in rings.items() if n >= 40)
    return {"bottom_terrace": across("th_terraces", 2.05, AT), "middle_terrace": across("th_terraces", 4.1, AT), "top_terrace": across("th_terraces", TERR, AT),
            "eave": across("th_hall", None, AT, (TILE,)), "vault_height": max(v.co.z for v in o["th_vault"].data.vertices), "mound": across("th_mound", 1.75, (29.8, -739.5))}


def world_rel(C, r, a):
    p = pol(r, a)
    c, s = math.cos(math.radians(BEAR)), math.sin(math.radians(BEAR))
    return (C[0] + p.x * c + p.y * s, C[1] - p.x * s + p.y * c)


def rows(mp):
    """The park's woods are planted as cypresses in straight rows (photos): add them as mapped trees."""
    woods = [a["p"] for a in mp.areas if a["k"] == "forest" and not a["far"]]
    wall = [(-150, -160, 110, 115), (-30, -520, 55, -135), (-40, -665, 85, -495), (-70, -840, 130, -640)]
    added = []
    y = -mp.R
    while y < mp.R:
        x = -mp.R
        while x < mp.R:
            wx, wy = world(x + rnd.uniform(-0.5, 0.5), y + rnd.uniform(-0.8, 0.8))
            x += 7.6
            if wx * wx + wy * wy > mp.R ** 2 or any(r[0] <= wx <= r[2] and r[1] <= wy <= r[3] for r in wall):
                continue
            if not any(pf_city.inside(p, wx, wy) for p in woods):
                continue
            g = mp.road_near(wx, wy)
            if g and g[0] < 2.5:
                continue
            added.append((wx, wy))
        y += 7.6
    mp.trees = list(mp.trees) + added
    pf.log("temple: %d cypresses in rows" % len(added))
