"""What stands round the Duomo: the Galleria Vittorio Emanuele II with its arch and glass roof, the porticoes, the Arengario,
the square's striped paving, the monument to Victor Emmanuel II and the orange trams on the mapped track."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

HERE = os.path.dirname(os.path.abspath(__file__))
STONE, PALE, DARK, GLASSROOF, IRON, WIN = range(6)
PZ = 0.12                                   # the top of the square's paving


def arch_ring(bm, o, t, n, w, spring, h_top, depth, m=PALE, bg=DARK, thick=0.6):
    """A round arch of width w on a wall: a dark opening with a proud stone ring and two jambs."""
    o, t, n = V(o), V((t[0], t[1], 0)).normalized(), V((n[0], n[1], 0)).normalized()
    P = lambda a, z, q: o + t * a + V((0, 0, z)) + n * q
    r = w / 2
    pts = [(r * math.cos(math.pi * i / 10), spring + r * math.sin(math.pi * i / 10)) for i in range(11)]
    if bg is not None:
        f = bm.faces.new([bm.verts.new(P(a, z, 0.06)) for a, z in [(r, 0.0)] + pts + [(-r, 0.0)]])
        f.material_index = bg
    for (a, z), (b, y) in zip(pts, pts[1:]):
        pf.beam(bm, P(a, z, depth / 2), P(b, y, depth / 2), thick, depth, mat=m)
    for a in (-r, r):
        pf.beam(bm, P(a, 0, depth / 2), P(a, spring, depth / 2), thick, depth, mat=m)
        pf.beam(bm, P(a - 0.5, spring, depth / 2), P(a + 0.5, spring, depth / 2), 0.35, depth + 0.2, mat=m)


def portico(bm, x0, x1, y, ny, z_spring=5.6, w=3.7, upper=True):
    """A run of arcades along a front at y, facing ny; rows of windows with sills and pediments above."""
    n = int((x1 - x0) / 5.4)
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        arch_ring(bm, (x, y, 0), (1, 0), (0, ny), w, z_spring, 0, 0.7)
        if upper:
            for z, h in ((10.6, 3.0), (15.8, 3.0), (20.8, 2.4)):
                box(bm, x - 0.85, min(y, y + ny * 0.32), x + 0.85, max(y, y + ny * 0.32), z, z + h, WIN)
                box(bm, x - 1.15, min(y, y + ny * 0.6), x + 1.15, max(y, y + ny * 0.6), z + h + 0.15, z + h + 0.5, PALE)
                box(bm, x - 1.1, min(y, y + ny * 0.5), x + 1.1, max(y, y + ny * 0.5), z - 0.3, z, PALE)
    for z, d in ((8.6, 0.9), (19.6, 0.6), (25.2, 1.1)):
        box(bm, x0, min(y, y + ny * d), x1, max(y, y + ny * d), z, z + 0.5, PALE)


def galleria_arch(bm):
    """The triumphal arch on the north side of the square, the Galleria's main door."""
    y0, y1, cx = 66.6, 69.0, -145.0
    for s in (-1, 1):
        box(bm, cx + s * 6.2 - 0.0 if s > 0 else cx - 12.0, y0, cx + 12.0 if s > 0 else cx - 6.2, y1 + 9.0, -0.2, 27.0, STONE)
        for x in (cx + s * 7.0, cx + s * 11.0):                                            # giant pilasters
            box(bm, x - 0.55, y0 - 0.55, x + 0.55, y0, 0.0, 22.0, PALE)
            box(bm, x - 0.75, y0 - 0.75, x + 0.75, y0, 22.0, 22.9, PALE)
        arch_ring(bm, (cx + s * 9.0, y0, 0), (1, 0), (0, -1), 2.6, 5.4, 0, 0.5)
        arch_ring(bm, (cx + s * 9.0, y0, 11.0), (1, 0), (0, -1), 2.4, 3.6, 0, 0.5)
        box(bm, cx + s * 9.0 - 1.4, y0 - 0.3, cx + s * 9.0 + 1.4, y0, 18.0, 20.6, DARK)
    # over the opening: the spandrels round a round arch 12.4 m wide
    r, sp = 6.2, 16.0
    pts = [(cx + r * math.cos(math.pi * i / 16), sp + r * math.sin(math.pi * i / 16)) for i in range(17)]
    for y in (y0, y1):
        for (a, z), (b, w) in zip(pts, pts[1:]):
            q = [V((a, y, z)), V((a, y, 27.0)), V((b, y, 27.0)), V((b, y, w))]
            f = bm.faces.new([bm.verts.new(p) for p in (q if y == y1 else q[::-1])])
            f.material_index = STONE
    for (a, z), (b, w) in zip(pts, pts[1:]):
        f = bm.faces.new([bm.verts.new(p) for p in (V((a, y0, z)), V((b, y0, w)), V((b, y1, w)), V((a, y1, z)))])
        f.material_index = PALE
        pf.beam(bm, (a, y0 - 0.2, z), (b, y0 - 0.2, w), 0.9, 0.5, mat=PALE)
    for s in (-1, 1):
        box(bm, cx + s * 6.2 - 0.4, y0 - 0.5, cx + s * 6.2 + 0.4, y0, 0.0, sp, PALE)
    for z, d, h in ((23.0, 0.9, 1.0), (27.0, 1.2, 0.8), (32.6, 0.9, 0.7)):
        box(bm, cx - 12.4, y0 - d, cx + 12.4, y1 + 0.5, z, z + h, PALE)
    box(bm, cx - 11.6, y0, cx + 11.6, y1 + 3.0, 27.8, 32.6, STONE)
    box(bm, cx - 5.5, y0 - 0.25, cx + 5.5, y0, 28.8, 31.4, PALE)                           # the inscription panel
    for i in range(22):
        box(bm, cx - 4.9 + i * 0.45, y0 - 0.33, cx - 4.65 + i * 0.45, y0 - 0.24, 29.7, 30.5, DARK)
    for x in (-10.5, -6.6, 6.6, 10.5):
        box(bm, cx + x - 0.4, y0 - 0.35, cx + x + 0.4, y0, 28.0, 32.4, PALE)
    gablet_z = 33.3
    loft(bm, [[V((cx - 6.0, y0 + 0.2, gablet_z)), V((cx + 6.0, y0 + 0.2, gablet_z)), V((cx, y0 + 0.2, gablet_z + 2.6))],
              [V((cx - 6.0, y0 + 1.6, gablet_z)), V((cx + 6.0, y0 + 1.6, gablet_z)), V((cx, y0 + 1.6, gablet_z + 2.6))]], STONE)


def vault(bm, a, b, hw, spring=27.0, rise=6.5, n=12):
    """A glass barrel roof from a to b with its iron ribs."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    d = b - a
    t = V((-d.y, d.x, 0)).normalized()
    prof = [(hw * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for (x, z), (x2, z2) in zip(prof, prof[1:]):
        f = bm.faces.new([bm.verts.new(p) for p in (a + t * x + V((0, 0, z)), b + t * x + V((0, 0, z)), b + t * x2 + V((0, 0, z2)), a + t * x2 + V((0, 0, z2)))])
        f.material_index, f.smooth = GLASSROOF, True
    k = max(2, int(d.length / 3.2))
    for j in range(k + 1):
        c = a + d * (j / k)
        for (x, z), (x2, z2) in zip(prof, prof[1:]):
            pf.beam(bm, c + t * x + V((0, 0, z + 0.08)), c + t * x2 + V((0, 0, z2 + 0.08)), 0.22, mat=IRON)
    for i in (0, 3, 6, 9, 12):
        x, z = prof[i]
        pf.beam(bm, a + t * x + V((0, 0, z + 0.1)), b + t * x + V((0, 0, z + 0.1)), 0.18, mat=IRON)
    for x in (-hw, hw):
        pf.beam(bm, a + t * x + V((0, 0, spring)), b + t * x + V((0, 0, spring)), 0.8, 0.6, mat=PALE)


def galleria(bm):
    cx, cy = -145.5, 163.0
    vault(bm, (cx, 69.0), (cx, 146.0), 7.6)
    vault(bm, (cx, 180.0), (cx, 252.0), 7.6)
    vault(bm, (-198.0, cy), (-162.5, cy), 7.6)
    vault(bm, (-128.5, cy), (-93.0, cy), 7.6)
    # the dome over the octagon, its top 47 m
    R, z0, z1 = 19.5, 27.0, 44.0
    rings = [[V((cx + R * math.cos(a) * math.cos(e), cy + R * math.sin(a) * math.cos(e), z0 + (z1 - z0) * math.sin(e))) for a in [2 * math.pi * i / 24 for i in range(24)]]
             for e in [math.radians(k * 83 / 7) for k in range(8)]]
    for A, B in zip(rings, rings[1:]):
        for i in range(24):
            j = (i + 1) % 24
            f = bm.faces.new([bm.verts.new(p) for p in (A[i], A[j], B[j], B[i])])
            f.material_index, f.smooth = GLASSROOF, True
            pf.beam(bm, A[i] + V((0, 0, 0.08)), B[i] + V((0, 0, 0.08)), 0.25, mat=IRON)
    for r in rings[1::2]:
        for i in range(24):
            pf.beam(bm, r[i], r[(i + 1) % 24], 0.2, mat=IRON)
    lathe(bm, [(R + 0.6, 26.6), (R + 0.6, 27.5), (R - 0.2, 27.6)], cx, cy, 24, PALE, False)
    lathe(bm, [(2.6, 43.8), (2.4, 45.6), (1.4, 46.4), (0.15, 47.0)], cx, cy, 12, IRON, False)


def arengario(bm):
    """The two matching blocks of the Arengario: pale marble with two floors of tall round arches to the square."""
    for x0, x1 in ((-178.0, -154.5), (-137.0, -116.5)):
        y = -64.0
        box(bm, x0, y - 0.3, x1, y + 0.35, -0.2, 27.0, PALE)
        n = 4
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            arch_ring(bm, (x, y + 0.35, 0.0), (1, 0), (0, 1), 3.6, 6.4, 0, 0.55, STONE)
            for z in (10.8, 18.6):
                arch_ring(bm, (x, y + 0.35, z), (1, 0), (0, 1), 3.5, 4.4, 0, 0.5, STONE)
                box(bm, x - 1.75, y + 0.35, x + 1.75, y + 0.65, z + 1.1, z + 1.3, STONE)
        box(bm, x0 - 0.3, y - 0.3, x1 + 0.3, y + 0.9, 26.6, 27.4, STONE)


def paving(bm):
    """The square: pale granite slabs with white marble bands and pink inlaid panels in front of the cathedral."""
    x0, x1, y0, y1 = -197.0, -103.5, -38.0, 47.0
    box(bm, x0, y0, x1, y1, -0.2, PZ, 0)
    ys = [y0 + (y1 - y0) * j / 8 for j in range(9)]
    xs = [x0 + (x1 - x0) * i / 10 for i in range(11)]
    for y in ys:
        box(bm, x0, y - 0.45, x1, y + 0.45, PZ - 0.02, PZ + 0.012, 1)
    for x in xs:
        box(bm, x - 0.45, y0, x + 0.45, y1, PZ - 0.02, PZ + 0.016, 1)
    for i in range(10):
        for j in range(8):
            ax, bx, ay, by = xs[i] + 1.7, xs[i + 1] - 1.7, ys[j] + 1.9, ys[j + 1] - 1.9
            m = 2 if (i + j) % 2 else 3
            box(bm, ax, ay, bx, by, PZ - 0.02, PZ + 0.008, m)
            box(bm, ax + 0.9, ay + 0.9, bx - 0.9, by - 0.9, PZ - 0.02, PZ + 0.022, 0)


def monument(bm, bronze_m, stone_m):
    """Victor Emmanuel II on horseback on a tall stone plinth, plain and at true size."""
    x, y = -203.0, 5.6
    for i, (w, d, z0, z1) in enumerate(((11.0, 13.0, -0.2, 0.9), (9.4, 11.4, 0.9, 1.7), (6.0, 8.0, 1.7, 3.0), (3.6, 5.6, 3.0, 7.0), (4.4, 6.4, 7.0, 7.6), (2.8, 4.6, 7.6, 8.4))):
        box(bm, x - d / 2, y - w / 2, x + d / 2, y + w / 2, z0, z1, stone_m)
    z = 8.4
    for dx, dy, h in ((1.3, 0.4, 1.9), (1.2, -0.4, 1.9), (-1.2, 0.4, 1.9), (-1.35, -0.4, 1.9)):       # it faces the cathedral (east)
        prism(bm, (x + dx, y + dy, z), (x + dx * 0.85, y + dy * 0.8, z + h), 0.16, 0.28, 6, bronze_m)
    prism(bm, (x - 1.5, y, z + 2.3), (x + 1.3, y, z + 2.45), 0.75, 0.68, 10, bronze_m, True, True)
    prism(bm, (x + 1.1, y, z + 2.5), (x + 2.0, y, z + 3.8), 0.48, 0.28, 8, bronze_m, True, True)
    prism(bm, (x + 1.9, y, z + 3.85), (x + 2.6, y, z + 3.25), 0.3, 0.16, 8, bronze_m, True, True)
    prism(bm, (x - 1.5, y, z + 2.5), (x - 2.2, y, z + 1.3), 0.25, 0.06, 6, bronze_m, True, True)
    prism(bm, (x - 0.1, y, z + 2.9), (x - 0.15, y, z + 4.2), 0.42, 0.36, 8, bronze_m, True, True)
    prism(bm, (x - 0.15, y, z + 4.25), (x - 0.15, y, z + 4.75), 0.24, 0.18, 8, bronze_m, True, True)
    for s in (-1, 1):
        pf.beam(bm, (x - 0.15, y + s * 0.4, z + 4.0), (x + 0.6, y + s * 0.75, z + 3.3), 0.2, mat=bronze_m)
        pf.beam(bm, (x - 0.1, y + s * 0.6, z + 3.0), (x + 0.35, y + s * 0.8, z + 1.7), 0.24, mat=bronze_m)


def lamps(bm, x, y, iron, lamp):
    """The square's many-headed cast iron lamp posts."""
    prism(bm, (x, y, 0), (x, y, 1.0), 0.45, 0.28, 8, iron, False)
    prism(bm, (x, y, 1.0), (x, y, 8.6), 0.17, 0.11, 8, iron, False)
    for dx, dy, z in ((1.0, 0, 7.6), (-1.0, 0, 7.6), (0, 1.0, 7.6), (0, -1.0, 7.6), (0, 0, 9.0)):
        pf.beam(bm, (x, y, z - 0.6 if dx or dy else 8.4), (x + dx, y + dy, z), 0.1, mat=iron)
        lathe(bm, [(0.06, z - 0.25), (0.34, z + 0.05), (0.3, z + 0.35), (0.05, z + 0.55)], x + dx, y + dy, 8, lamp, True)
    pf.glow(x, y, 8.0, 8.0, 0.8)


def tram(cream, orange, glass, dark):
    """Milan's 1928 tram (the Ventotto): orange over cream, 13.5 m, two bogies and a pole. +X is forward, z 0 the rail."""
    bm = bmesh.new()
    L, W = 13.5, 2.35
    def body(z0, z1, w, l, m):
        pts = [(l / 2, -w * 0.28), (l / 2, w * 0.28), (l / 2 - 1.0, w / 2), (-l / 2 + 1.0, w / 2), (-l / 2, w * 0.28), (-l / 2, -w * 0.28), (-l / 2 + 1.0, -w / 2), (l / 2 - 1.0, -w / 2)]
        loft(bm, [[V((a, b, z)) for a, b in pts] for z in (z0, z1)], m)
    body(0.65, 1.75, W, L, orange)
    body(1.75, 2.8, W - 0.06, L - 0.05, glass)
    body(2.8, 3.15, W, L, cream)
    body(3.15, 3.4, W * 0.72, L - 1.4, dark)
    for i in range(12):
        x = -L / 2 + 1.0 + i * (L - 2.0) / 11
        for s in (-1, 1):
            box(bm, x - 0.07, s * (W / 2 - 0.05) - 0.04, x + 0.07, s * (W / 2 - 0.05) + 0.04, 1.75, 2.8, cream)
    for x in (-4.0, 4.0):
        box(bm, x - 1.3, -0.95, x + 1.3, 0.95, 0.3, 0.68, dark)
        for dx in (-0.8, 0.8):
            for s in (-1, 1):
                prism(bm, (x + dx, s * 0.62, 0.36), (x + dx, s * 0.82, 0.36), 0.34, n=10, mat=dark, cap=True)
    pf.beam(bm, (1.0, 0, 3.4), (-3.4, 0, 5.3), 0.09, mat=dark)
    return done("tr_tram", bm, [mat("tr_cream", (0.74, 0.62, 0.38), 0.5), mat("tr_orange", (0.80, 0.27, 0.025), 0.45), mat("tr_glass", (0.05, 0.06, 0.07), 0.2, 0.1, (1.0, 0.8, 0.5), 0.8), mat("tr_dark", (0.06, 0.055, 0.05), 0.7)])


def chain(rails, start):
    """One line of track: from the tram way that passes nearest `start`, followed end to end in both directions."""
    ways = [[(float(a), float(b)) for a, b in r["p"]] for r in rails if r["k"] == "tram"]
    i = min(range(len(ways)), key=lambda k: min(math.dist(p, start) for p in ways[k]))
    line = ways.pop(i)
    if line[0][0] > line[-1][0]:
        line = line[::-1]
    for end in (1, 0):
        while len(line) < 2000:
            tip, back = (line[-1], line[-2]) if end else (line[0], line[1])
            h = math.atan2(tip[1] - back[1], tip[0] - back[0])
            best = None
            for k, w in enumerate(ways):
                for q in (w, w[::-1]):
                    if math.dist(q[0], tip) < 1.0:
                        turn = abs((math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]) - h + math.pi) % (2 * math.pi) - math.pi)
                        if turn < 0.5 and (best is None or turn < best[0]):
                            best = (turn, k, q)
            if best is None:
                break
            ways.pop(best[1])
            line = line + best[2][1:] if end else best[2][1:][::-1] + line
            if math.hypot(*line[-1 if end else 0]) > 700:
                break
    return line


def build(mp):
    glow = (1.0, 0.78, 0.5)
    M = [mat("gv_stone", (0.56, 0.48, 0.36), 0.85, 0.0, glow, 0.14), mat("gv_pale", (0.68, 0.62, 0.50), 0.8, 0.0, glow, 0.14), mat("gv_dark", (0.06, 0.05, 0.045), 0.8, 0.0, glow, 0.5),
         mat("gv_glassroof", (0.23, 0.31, 0.34), 0.18, 0.35, glow, 0.35), mat("gv_iron", (0.10, 0.12, 0.13), 0.6, 0.4), mat("gv_window", (0.05, 0.06, 0.07), 0.3, 0.1, glow, 0.35)]
    bm = bmesh.new()
    galleria_arch(bm)
    galleria(bm)
    done("gv_galleria", bm, M)
    bm = bmesh.new()
    for x0, x1, y in ((-252.0, -158.0, 70.4), (-132.0, -82.0, 69.4)):
        portico(bm, x0, x1, y, -1)
    portico(bm, -254.0, -157.0, -55.0, 1)
    arengario(bm)
    done("gv_fronts", bm, M)
    bm = bmesh.new()
    paving(bm)
    done("pz_paving", bm, [mat("pz_granite", (0.36, 0.34, 0.33), 0.9), mat("pz_whiteband", (0.66, 0.63, 0.57), 0.85), mat("pz_pinkstone", (0.46, 0.30, 0.27), 0.85), mat("pz_greystone", (0.25, 0.25, 0.26), 0.85)])
    bm = bmesh.new()
    S = [mat("pz_bronze", (0.06, 0.10, 0.08), 0.45, 0.5), mat("pz_plinth", (0.55, 0.50, 0.44), 0.85, 0.0, glow, 0.2), mat("pz_iron", (0.05, 0.06, 0.06), 0.5, 0.4), mat("pz_lamp", (0.75, 0.7, 0.6), 0.3, 0.0, (1.0, 0.8, 0.5), 2.5)]
    monument(bm, 0, 1)
    for x, y in ((-112, -31), (-112, 41), (-150, -33), (-150, 43), (-190, -31), (-190, 40)):
        lamps(bm, x, y, 2, 3)
    done("pz_furniture", bm, S)
    # the trams, on the mapped track along the north side of the square
    m = json.load(open(os.path.join(HERE, "map", "osm.json")))
    line = chain(m["rails"], (-40.0, 58.0))
    pf.log("trams: a track of %d points, %.0f m" % (len(line), sum(math.dist(a, b) for a, b in zip(line, line[1:]))))
    pts = [(x, y, 0.09) for x, y in line]
    pf.ride(tram(0, 1, 2, 3), pts, "shuttle", speed=4.0, ramp=12.0, dwell=20.0, s0=55.0)
    pf.ride(tram(0, 1, 2, 3), pts, "shuttle", speed=4.0, ramp=12.0, dwell=20.0, s0=190.0)
    # a crowd on the square
    rnd = random.Random(3)
    # nobody walks or stands right in front of the street and hero cameras
    cams = []
    V_ = json.load(open(os.path.join(HERE, "place.json")))["views"]
    for name in ("street", "hero"):
        a, b = V_[name]["from"], V_[name]["to"]
        h = math.atan2(b[1] - a[1], b[0] - a[0])
        cams.append((a[0] + 5.0 * math.cos(h), a[1] + 5.0 * math.sin(h)))
    def clear(p, q, r=11.0):
        for c in cams:
            dx, dy = q[0] - p[0], q[1] - p[1]
            t = max(0.0, min(1.0, ((c[0] - p[0]) * dx + (c[1] - p[1]) * dy) / (dx * dx + dy * dy or 1.0)))
            if math.hypot(p[0] + t * dx - c[0], p[1] + t * dy - c[1]) < r:
                return False
        return True
    for i in range(34):
        x0, y0 = rnd.uniform(-194, -106), rnd.uniform(-33, 43)
        x1, y1 = min(-104, max(-196, x0 + rnd.uniform(-35, 35))), min(45, max(-36, y0 + rnd.uniform(-22, 22)))
        n = rnd.randint(4, 9)
        if clear((x0, y0), (x1, y1)):
            pf.walk([(x0, y0, PZ), (x1, y1, PZ)], n, 3.0)
    for i in range(70):
        gx, gy = rnd.uniform(-170, -106), rnd.uniform(-30, 40)
        for k in range(rnd.randint(2, 4)):
            px, py, face = gx + rnd.uniform(-1.4, 1.4), gy + rnd.uniform(-1.4, 1.4), rnd.uniform(0, 360)
            if clear((px, py), (px, py)):
                pf.stand(px, py, PZ, face)
