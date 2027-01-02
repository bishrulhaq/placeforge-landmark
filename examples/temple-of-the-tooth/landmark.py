"""Sri Dalada Maligawa, the Temple of the Sacred Tooth Relic, Kandy.
World frame: +x east, +y north, metres. Plan from OpenStreetMap; heights read from photos (none are published).
Landmark meshes start with tt_. The palace, museums, walls, moat and lake pieces round it start with nb_."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import *

LV = json.load(open(os.path.join(HERE, "levels.json")))
L, Z = LV["lake"], LV["terrace"]                                    # lake surface and temple terrace, metres from the pin
MAP = json.load(open(os.path.join(HERE, "map", "osm.json")))
rnd = random.Random(5)

KEEP_OUT = [(-2, -3, 40.0), (12, 40, 24.0), (-30, 125, 38.0), (-24, -78, 22.0), (-91, -168, 22.0), (60, 50, 32.0), (70, -30, 28.0)]
CLOUD_M = 633.82
SHORE = [(-381.8, -84.2), (-379.8, -75.9), (-235.4, -82.0), (-163.0, -76.0), (-132.6, -71.5), (-106, -67.5), (-70, -62.2), (-40.0, -66.4),
         (-40.0, -69.5)]                                                # up to the Queen's Bath
EAST = [(-8.0, -86.5), (-8.6, -76.2), (25.4, -90.2), (42.6, -102.2), (58.7, -117.2), (63.8, -126), (63.8, -168), (65, -172), (69, -199),
        (77, -213.4), (94, -226), (141, -233), (155, -237), (164, -244), (181, -276), (196, -295), (262, -341), (301, -372)]
MEASURES = {"canopy_area": 20.0 * 13.5, "cloud_wall": round(sum(math.dist(p, q) for p, q in zip(SHORE, SHORE[1:])) + min(CLOUD_M - sum(math.dist(p, q) for p, q in zip(SHORE, SHORE[1:])), sum(math.dist(p, q) for p, q in zip(EAST, EAST[1:]))), 1)}

(WHITE, CREAM, TILE, TILE2, RIDGE, GOLD, GOLD2, DARK, WOOD, STONE, PAVE, GREY, SHADE, RAIL, WIN, GREEN, SAND, SLATE, EAVE) = range(19)


def materials():
    warm = (1.0, 0.76, 0.46)
    got = [mat("tt_white", (0.93, 0.74, 0.40), 0.85, 0.0, warm, 0.22), mat("tt_cream", (0.74, 0.66, 0.50), 0.85, 0.0, warm, 0.24),
            mat("tt_tile", (0.235, 0.062, 0.032), 0.75), mat("tt_tileb", (0.165, 0.044, 0.028), 0.75), mat("tt_ridge", (0.12, 0.045, 0.030), 0.8),
            mat("tt_gold", (0.88, 0.56, 0.11), 0.30, 0.75, (1.0, 0.70, 0.24), 0.75), mat("tt_goldb", (0.62, 0.36, 0.055), 0.36, 0.75, (1.0, 0.66, 0.22), 0.55),
            mat("tt_dark", (0.020, 0.016, 0.014), 0.9), mat("tt_wood", (0.13, 0.055, 0.025), 0.7), mat("tt_stone", (0.30, 0.28, 0.24), 0.9, 0.0, warm, 0.10),
            mat("tt_paving", (0.40, 0.36, 0.29), 0.95), mat("tt_greyroof", (0.105, 0.115, 0.13), 0.75), mat("tt_shade", (0.40, 0.33, 0.20), 0.9, 0.0, warm, 0.28),
            mat("tt_rail", (0.72, 0.70, 0.64), 0.8, 0.0, warm, 0.12), mat("tt_window", (0.030, 0.022, 0.018), 0.4, 0.0, (1.0, 0.68, 0.32), 1.4),
            mat("tt_hedge", (0.035, 0.11, 0.022), 0.9), mat("tt_sand", (0.55, 0.46, 0.32), 0.95),
            mat("tt_slate", (0.062, 0.068, 0.078), 0.75), mat("tt_eave", (0.020, 0.009, 0.005), 0.9)]
    got[CREAM] = got[RAIL] = got[WHITE]                                 # the walls are one warm cream; relief makes the shadows
    return got


def materials_again():
    """The same materials by name, for neighbours.py."""
    import bpy
    got = [bpy.data.materials.get(n) for n in ("tt_white", "tt_white", "tt_tile", "tt_tileb", "tt_ridge", "tt_gold", "tt_goldb", "tt_dark", "tt_wood", "tt_stone",
                                               "tt_paving", "tt_greyroof", "tt_shade", "tt_white", "tt_window", "tt_hedge", "tt_sand", "tt_slate", "tt_eave")]
    return got if all(got) else materials()


def face(bm, pts, m=0, smooth=False):
    f = bm.faces.new([bm.verts.new(V(p)) for p in pts])
    f.material_index, f.smooth = m, smooth
    return f


def ngon(bm, cx, cy, r, z, n=8, a0=22.5):
    return [V((cx, cy, z)) + pol(r, a0 + 360.0 * i / n) for i in range(n)]


def slab(bm, pts, z0, z1, m):
    loft(bm, [[V((x, y, z)) for x, y in pts] for z in (z0, z1)], m)


def arch(bm, o, n, w, h, m=WIN, frame=CREAM, d=0.14, k=7):
    """A round-headed opening on a wall: o its foot (on the wall face), n the outward normal, a white frame round it."""
    n = V((n[0], n[1], 0)).normalized()
    t = V((-n.y, n.x, 0))

    def leaf(w, h, z0, d1, m):
        p = [(-w / 2, z0), (w / 2, z0)] + [(w / 2 * math.cos(math.pi * i / k), h - w / 2 + w / 2 * math.sin(math.pi * i / k)) for i in range(k + 1)]
        face(bm, [V(o) + t * a + V((0, 0, c)) + n * d1 for a, c in p], m)
    if frame is not None:
        leaf(w + 0.36, h + 0.2, -0.04, d * 0.45, frame)
    leaf(w, h, 0.02, d, m)


def win(bm, o, n, w, h, frame=WOOD, m=WIN):
    """A square Kandyan window: timber frame, a mullion and a sill."""
    n = V((n[0], n[1], 0)).normalized()
    t = V((-n.y, n.x, 0))
    o = V(o)

    def q(a0, c0, a1, c1, d, m):
        face(bm, [o + t * a + V((0, 0, c)) + n * d for a, c in ((a0, c0), (a1, c0), (a1, c1), (a0, c1))], m)
    q(-w / 2 - 0.12, -0.12, w / 2 + 0.12, h + 0.12, 0.05, frame)
    q(-w / 2, 0, w / 2, h, 0.08, m)
    q(-0.05, 0, 0.05, h, 0.11, frame)
    q(-w / 2 - 0.2, -0.2, w / 2 + 0.2, -0.1, 0.16, CREAM)


def run(a, b, step):
    """Points at even steps along a wall from a to b (both (x, y)), ends left clear."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    n = max(1, int((b - a).length / step))
    return [a.lerp(b, (i + 0.5) / n) for i in range(n)]


def walls(bm, x0, y0, x1, y1, z0, z1, m=WHITE, rows=(), plinth=True):
    """A block with a plinth, an eaves band and rows of openings: (height over z0, width, height, kind, spacing)."""
    box(bm, x0, y0, x1, y1, z0, z1, m)
    if plinth:
        box(bm, x0 - 0.22, y0 - 0.22, x1 + 0.22, y1 + 0.22, z0 - 0.4, z0 + 0.55, STONE)
        box(bm, x0 - 0.14, y0 - 0.14, x1 + 0.14, y1 + 0.14, z1 - 0.32, z1, CREAM)
    sides = (((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)), ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0)))
    for h, w, hh, kind, step in rows:
        for a, b, n in sides:
            for p in run(a, b, step):
                o = (p.x, p.y, z0 + h)
                arch(bm, o, n, w, hh) if kind == "arch" else win(bm, o, n, w, hh)


def tiles(bm, q, step, m):
    """Ribs of half-round tiles up one roof slope: q = eave left, eave right, top right, top left."""
    a, b, c, d = [V(p) for p in q]
    e = b - a
    ln = e.length
    if ln < 0.1:
        return
    e /= ln
    n = e.cross(d - a)
    if n.length < 1e-6:
        n = e.cross(c - a)
    n.normalize()
    if n.z < 0:
        n = -n
    tl, tr = (d - a).dot(e), (c - a).dot(e)                          # where the top edge starts and ends along the eave
    k = max(1, int(ln / step))
    for i in range(k):
        s = (i + 0.5) * ln / k
        f = 1.0
        if s < tl:
            f = s / tl
        elif s > tr:
            f = (ln - s) / (ln - tr)
        if f < 0.04:
            continue
        up = (d - a) - e * tl                                       # the slope's own up direction
        p0 = a + e * s + n * 0.015
        p1 = p0 + up * f
        w = e * 0.085
        face(bm, [p0 - w, p0 + n * 0.09, p1 + n * 0.09, p1 - w], m)
        face(bm, [p0 + n * 0.09, p0 + w, p1 + w, p1 + n * 0.09], m)


def ring_roof(bm, lo, hi, m=TILE, rib=TILE2, step=0.5):
    """One slope band between two rings of the same count."""
    for i in range(len(lo)):
        j = (i + 1) % len(lo)
        q = [lo[i], lo[j], hi[j], hi[i]]
        face(bm, q, m)
        tiles(bm, q, step, rib)


def kroof(bm, cx, cy, lx, ly, z, rise, ov=1.1, m=TILE, rib=TILE2, ridge=RIDGE, step=0.5, caps=True, knob=GOLD2):
    """A Kandyan roof: two pitches, the lower one shallow with deep eaves, the upper one steep, hipped, with a ridge."""
    long_x = lx >= ly
    ex, ey = lx / 2 + ov, ly / 2 + ov
    short = min(ex, ey)

    def ring(inset, zz):
        return [V((cx - ex + inset, cy - ey + inset, zz)), V((cx + ex - inset, cy - ey + inset, zz)),
                V((cx + ex - inset, cy + ey - inset, zz)), V((cx - ex + inset, cy + ey - inset, zz))]
    e = ring(0, z)
    brk = ring(short * 0.42, z + rise * 0.30)
    step_up = ring(short * 0.46, z + rise * 0.36)
    top = ring(short * 0.985, z + rise)
    ring_roof(bm, e, brk, m, rib, step)
    ring_roof(bm, brk, step_up, ridge, ridge, 99)                    # the little break between the two pitches
    ring_roof(bm, step_up, top, m, rib, step)
    face(bm, top, ridge)
    face(bm, e[::-1], WOOD)                                           # the boards under the eaves
    for i in range(4):
        a, b = e[i], e[(i + 1) % 4]
        face(bm, [a - V((0, 0, 0.16)), b - V((0, 0, 0.16)), b, a], CREAM)        # the white eave board
        for hi_, lo_ in ((top[i], step_up[i]), (brk[i], e[i])):
            pf.beam(bm, lo_ + V((0, 0, 0.08)), hi_ + V((0, 0, 0.08)), 0.22, mat=ridge)
    if caps:
        d = (ex - short) if long_x else (ey - short)
        p0 = V((cx - (d if long_x else 0), cy - (0 if long_x else d), z + rise + 0.1))
        p1 = V((cx + (d if long_x else 0), cy + (0 if long_x else d), z + rise + 0.1))
        pf.beam(bm, p0, p1, 0.36, mat=ridge)
        for p in (p0, p1):
            lathe(bm, [(0.16, p.z), (0.30, p.z + 0.25), (0.12, p.z + 0.45), (0.2, p.z + 0.62), (0.03, p.z + 1.0)], p.x, p.y, n=8, mat=knob)


def gate_roof(bm, cx, cy, z, r, rise, n=8):
    """The octagon's roof: a deep dark eave that flares out, then a steep red-brown tiled cone to the finial."""
    e = ngon(bm, cx, cy, r, z)
    b = ngon(bm, cx, cy, r * 0.70, z + rise * 0.22)
    t = ngon(bm, cx, cy, 0.4, z + rise)
    ring_roof(bm, e, b, TILE2, TILE, 0.34)
    ring_roof(bm, b, t, TILE, TILE2, 0.34)
    face(bm, e[::-1], EAVE)
    for i in range(n):
        j = (i + 1) % n
        face(bm, [e[i] - V((0, 0, 0.24)), e[j] - V((0, 0, 0.24)), e[j], e[i]], EAVE)
        pf.beam(bm, e[i] + V((0, 0, 0.1)), b[i] + V((0, 0, 0.1)), 0.26, mat=RIDGE)
        pf.beam(bm, b[i] + V((0, 0, 0.1)), t[i] + V((0, 0, 0.1)), 0.24, mat=RIDGE)
        for k in range(1, 8):                                          # the rafters seen under the eave
            p = e[i].lerp(e[j], k / 8) - V((0, 0, 0.1))
            q = V((cx, cy, z - 0.1)).lerp(p, 0.62)
            pf.beam(bm, q, p, 0.12, mat=EAVE)
    h = z + rise
    lathe(bm, [(0.55, h - 0.15), (0.6, h + 0.1), (0.24, h + 0.3), (0.4, h + 0.55), (0.14, h + 0.75), (0.24, h + 0.95), (0.06, h + 1.15), (0.02, h + 1.7)], cx, cy, n=12, mat=GOLD2)
    return h + 1.7


def octagon(M):
    """The Paththirippuwa: a white eight-sided base standing in the moat, a pillared gallery above, a tiled pointed roof."""
    bm = bmesh.new()
    cx, cy = -37.2, -17.2
    c = math.cos(math.radians(22.5))

    def band(r, z0, z1, m=WHITE):
        loft(bm, [ngon(bm, cx, cy, r, z0), ngon(bm, cx, cy, r, z1)], m)
    band(7.15, L - 1.0, Z + 0.35)
    band(6.95, Z + 0.35, Z + 0.8)
    band(6.5, Z + 0.8, Z + 3.5)                                       # the lower storey with its ring of half columns
    band(6.9, Z + 3.5, Z + 3.72)
    band(6.7, Z + 3.72, Z + 3.9)
    # the stepped mouldings that make up the upper base
    # ten even, rounded, close-set mouldings (counted in cc_10 and cc_12), each a recess under a half round
    H, rings = 0.392, []
    for i in range(10):
        r = 6.55 - 0.045 * i - 0.28
        rings += [ngon(bm, cx, cy, r + d, Z + 3.9 + H * (i + f)) for f, d in
                  ((0.0, 0.0), (0.38, 0.0), (0.46, 0.17), (0.57, 0.27), (0.74, 0.30), (0.87, 0.23), (0.96, 0.0))]
    loft(bm, rings, WHITE)
    top = Z + 3.9 + 10 * H + 0.1                                        # gallery floor
    band(6.6, top - 0.1, top)
    for i in range(8):
        a = 45.0 * i + 45.0
        o, t = pol(1, a), pol(1, a + 90)
        f = 6.55 * c
        half = 6.55 * math.sin(math.radians(22.5))
        for k in range(7):
            u = -half + 0.22 + (2 * half - 0.44) * k / 6
            if k == 3:
                continue
            p = V((cx, cy, 0)) + o * (f + 0.05) + t * u
            lathe(bm, [(0.17, Z + 0.8), (0.17, Z + 1.0), (0.12, Z + 1.1), (0.12, Z + 2.9), (0.19, Z + 3.1), (0.19, Z + 3.5)], p.x, p.y, n=6, mat=WHITE, smooth=False)
        # the arched panel with its dragon-head crest in the middle of each side
        p = V((cx, cy, Z + 0.8)) + o * (f + 0.02)
        arch(bm, p, o, 0.95, 2.0, WHITE, WHITE, 0.1)
        arc = [p + o * 0.16 + t * (0.72 * math.cos(math.pi * k / 10)) + V((0, 0, 1.55 + 0.7 * math.sin(math.pi * k / 10))) for k in range(11)]
        for u, v in zip(arc, arc[1:]):
            pf.beam(bm, u, v, 0.16, mat=CREAM)
        prism(bm, p + o * 0.05 + V((0, 0, 2.32)), p + o * 0.3 + V((0, 0, 2.32)), 0.2, 0.13, 8, CREAM, cap=True)
        # slit vent, and on two faces the carved round-headed window
        q = V((cx, cy, Z + 3.9 + 5 * H + 0.01)) + o * ((6.55 - 0.045 * 5 - 0.28) * c + 0.02)
        face(bm, [q - t * 0.75, q + t * 0.75, q + t * 0.75 + V((0, 0, 0.16)), q - t * 0.75 + V((0, 0, 0.16))], DARK)
        if i in (3, 5):
            w = V((cx, cy, Z + 5.4)) + o * (6.6 * c)
            pf.beam(bm, V((cx, cy, Z + 6.25)) + o * 5.3, V((cx, cy, Z + 6.25)) + o * (6.6 * c), 1.2, 1.75, mat=WHITE)    # the window's bay
            arch(bm, w, o, 0.8, 1.6, DARK, CREAM, 0.14)
    # the gallery: carved wooden railing, eight tapered white columns with black leaf bands, the inner room
    R = 6.35
    pts = ngon(bm, cx, cy, R, top)
    for i in range(8):
        a, b = pts[i], pts[(i + 1) % 8]
        pf.beam(bm, a + V((0, 0, 0.98)), b + V((0, 0, 0.98)), 0.16, 0.14, mat=WOOD)
        pf.beam(bm, a + V((0, 0, 0.14)), b + V((0, 0, 0.14)), 0.16, 0.14, mat=WOOD)
        for k in range(1, 16):
            p = a.lerp(b, k / 16)
            pf.beam(bm, p + V((0, 0, 0.1)), p + V((0, 0, 0.95)), 0.09, mat=WOOD)
        x, y = a.x, a.y
        lathe(bm, [(0.46, top), (0.46, top + 0.4), (0.36, top + 0.5), (0.25, top + 2.45), (0.36, top + 2.6), (0.44, top + 2.8), (0.40, top + 3.0), (0.48, top + 3.15)],
              x, y, n=8, mat=WHITE, smooth=False)
        for zz, rr, n_ in ((top + 0.72, 0.345, 6), (top + 2.2, 0.27, 8)):
            for k in range(n_):
                q = pol(rr + 0.01, 360 * k / n_)
                s = V((-q.y, q.x, 0)).normalized() * 0.09
                p = V((x + q.x, y + q.y, zz))
                face(bm, [p + V((0, 0, -0.2)), p + s, p + V((0, 0, 0.14)), p - s], DARK)
    loft(bm, [ngon(bm, cx, cy, 4.7, top), ngon(bm, cx, cy, 4.7, top + 3.2)], SHADE)        # the inner room stands in deep shade
    for i in range(8):
        a = 45.0 * i + 45.0
        o = pol(1, a)
        p = V((cx, cy, top + 0.02)) + o * (4.7 * c + 0.01)
        arch(bm, p, o, 1.35, 2.5, EAVE, SHADE)
    loft(bm, [ngon(bm, cx, cy, 5.0, top + 2.75), ngon(bm, cx, cy, 5.0, top + 2.95)], SHADE)
    h = gate_roof(bm, cx, cy, top + 3.05, 8.1, 5.3)
    done("tt_paththirippuwa", bm, M)
    return h


def shrine(M):
    """The inner shrine and the golden canopy over it (unveiled 1987; re-covered in gold and unveiled again in 2026)."""
    bm = bmesh.new()
    cx, cy = -0.5, -2.8
    walls(bm, cx - 8.8, cy - 5.6, cx + 8.8, cy + 5.6, Z, Z + 10.6, WHITE, ((7.9, 1.1, 1.3, "win", 2.9),))
    # the canopy: a two-pitched hip roof held above the shrine on a steel frame, every surface gold
    z = Z + 13.0
    for x in (-7.6, -2.5, 2.5, 7.6):
        for y in (-4.6, 4.6):
            pf.beam(bm, V((cx + x, cy + y, Z + 10.6)), V((cx + x, cy + y, z + 0.3)), 0.3, mat=GOLD2)
    for x in (-7.6, -2.5, 2.5):
        for y in (-4.6, 4.6):
            pf.beam(bm, V((cx + x, cy + y, Z + 10.7)), V((cx + x + 5.1, cy + y, z)), 0.1, mat=GOLD2)
    kroof(bm, cx, cy, 17.6, 11.3, z, 4.6, ov=1.2, m=GOLD, rib=GOLD2, ridge=GOLD2, step=0.55, knob=GOLD)
    for x in (-2.4, 2.4):                                             # the two gold pinnacles, on the ridge
        h = z + 4.6
        lathe(bm, [(0.45, h), (0.62, h + 0.4), (0.25, h + 0.75), (0.40, h + 1.15), (0.12, h + 1.5), (0.22, h + 1.85), (0.03, h + 2.8)], cx + x, cy, n=12, mat=GOLD)
    for sx in (-1, 1):                                                # lotus buds at the eave corners
        for sy in (-1, 1):
            lathe(bm, [(0.14, z - 0.05), (0.3, z + 0.3), (0.03, z + 1.0)], cx + sx * 10.0, cy + sy * 6.85, n=8, mat=GOLD)
    for y in (-6.75, 6.75):                                            # the gold fringe under the eaves
        pf.beam(bm, V((cx - 10.0, cy + y, z - 0.28)), V((cx + 10.0, cy + y, z - 0.28)), 0.08, 0.3, mat=GOLD)
    for x in (-10.0, 10.0):
        pf.beam(bm, V((cx + x, cy - 6.75, z - 0.28)), V((cx + x, cy + 6.75, z - 0.28)), 0.08, 0.3, mat=GOLD)
    done("tt_shrine", bm, M)


def ranges(M):
    """The white ranges round the shrine courtyard, each under a Kandyan tiled roof."""
    bm = bmesh.new()
    two = ((1.2, 1.15, 1.35, "win", 3.1), (4.3, 1.0, 1.45, "arch", 2.5))
    # front range on the moat, north and south of the gate
    for x0, y0, x1, y1, h, rise in ((-30.8, 14.4, -22.0, 20.0, 6.6, 3.6), (-30.8, -12.0, -22.0, 7.6, 6.6, 3.8),
                                    (-31.0, -23.2, -18.0, -13.0, 6.4, 3.4), (-18.0, -26.3, 11.0, -17.5, 6.8, 4.0),
                                    (11.0, -26.3, 28.0, -10.6, 7.6, 4.2), (-18.7, 10.6, 6.0, 18.4, 6.8, 3.8), (6.0, 11.0, 18.0, 19.7, 7.0, 3.8)):
        walls(bm, x0, y0, x1, y1, Z, Z + h, WHITE, two)
        xr = 9.1 if (x1, y1) == (11.0, -17.5) else x1                  # stop this roof short of the taller one beside it
        kroof(bm, (x0 + xr) / 2, (y0 + y1) / 2, xr - x0, y1 - y0, Z + h, rise, ov=0.95, m=GREY, rib=SLATE, ridge=SLATE)
    # the drummers' hall before the shrine: open, on timber pillars
    for x in (-18.0, -15.0, -12.0):
        for y in (-7.6, -2.8, 2.0):
            pf.beam(bm, V((x, y, Z)), V((x, y, Z + 5.2)), 0.42, mat=WOOD)
    box(bm, -19.0, -8.6, -11.0, 3.0, Z, Z + 0.5, STONE)
    kroof(bm, -15.0, -2.8, 7.4, 11.0, Z + 5.2, 3.2, ov=1.0, m=GREY, rib=SLATE, ridge=SLATE)
    # the small brown-roofed pavilion that stands up behind the gate (cc_13)
    for x in (-20.0, -15.0):
        for y in (9.8, 14.6):
            pf.beam(bm, V((x, y, Z + 9.0)), V((x, y, Z + 12.4)), 0.4, mat=WOOD)
    box(bm, -20.4, 9.4, -14.6, 15.0, Z + 8.8, Z + 10.6, DARK)
    kroof(bm, -17.5, 12.2, 5.6, 5.6, Z + 12.4, 3.4, ov=1.3, m=TILE2, rib=RIDGE)
    # the new shrine hall and museum at the back: four floors under a broad grey roof (cc_07, cc_13)
    walls(bm, 12.0, -13.0, 28.0, 17.0, Z, Z + 15.4, CREAM, ((1.2, 1.1, 1.5, "win", 2.8), (4.6, 1.1, 1.6, "arch", 2.8), (8.4, 1.0, 1.4, "win", 2.8), (12.0, 0.9, 2.0, "arch", 2.2)))
    box(bm, 11.6, -13.4, 28.4, 17.4, Z + 11.0, Z + 11.35, WHITE)
    box(bm, 11.75, -13.25, 28.25, 17.25, Z + 15.0, Z + 15.4, TILE)
    kroof(bm, 20.0, 2.0, 16.0, 30.0, Z + 15.4, 6.2, ov=1.6, m=GREY, rib=SLATE, ridge=SLATE, knob=GOLD2)
    done("tt_ranges", bm, M)


def gateway(M):
    """The main entrance: the moat bridge, the white gate with its arch and guardian stones, the steps and moonstone."""
    bm = bmesh.new()
    cy = 11.0
    # gate house
    walls(bm, -34.8, cy - 3.5, -29.8, cy + 3.5, Z, Z + 6.4, WHITE)
    kroof(bm, -32.3, cy, 5.0, 7.0, Z + 6.4, 3.4, ov=0.9, m=GREY, rib=SLATE, ridge=SLATE, knob=GOLD2)
    arch(bm, (-34.82, cy, Z + 0.55), (-1, 0), 2.7, 4.3, DARK, STONE, 0.2, 12)
    # the dragon-headed arch over the door, as a carved stone band
    pts = [V((-35.05, cy + 1.95 * math.cos(math.pi * i / 14), Z + 3.55 + 1.9 * math.sin(math.pi * i / 14))) for i in range(15)]
    for a, b in zip(pts, pts[1:]):
        pf.beam(bm, a, b, 0.34, mat=CREAM)
    for s in (-1, 1):
        box(bm, -35.4, cy + s * 2.15 - 0.3, -34.8, cy + s * 2.15 + 0.3, Z, Z + 3.6, STONE)
        lathe(bm, [(0.34, Z + 3.6), (0.42, Z + 3.9), (0.05, Z + 4.45)], -35.1, cy + s * 2.15, n=8, mat=CREAM)
        box(bm, -36.4, cy + s * 2.55 - 0.18, -36.1, cy + s * 2.55 + 0.18, Z, Z + 1.5, STONE)          # guard stones
        win(bm, (-34.8, cy + s * 2.85, Z + 3.2), (-1, 0), 0.7, 1.0)
    for i in range(3):
        box(bm, -36.4 + 0.55 * i, cy - 1.7, -34.8, cy + 1.7, Z + 0.17 * i, Z + 0.17 * (i + 1), STONE)
    lathe(bm, [(0.05, Z + 0.07), (1.25, Z + 0.07), (1.3, Z + 0.02)], -36.4, cy, 24, STONE, False, 90, 270)   # the moonstone
    # bridge over the moat with a low white parapet
    box(bm, -55.0, cy - 2.6, -36.0, cy + 2.6, L - 1.0, Z + 0.06, STONE)
    box(bm, -55.0, cy - 2.2, -36.0, cy + 2.2, Z + 0.06, Z + 0.1, PAVE)
    done("tt_gate", bm, M)
    w = bmesh.new()
    for s in (-1, 1):
        cloud_run(w, [(-54.6, cy + s * 2.4), (-36.6, cy + s * 2.4)], Z + 0.06, 0.8, Z - 0.2, niche=False)
        for x in (-55.0, -36.4):
            box(w, x - 0.35, cy + s * 2.4 - 0.35, x + 0.35, cy + s * 2.4 + 0.35, Z, Z + 1.9, WHITE)
            lathe(w, [(0.42, Z + 1.9), (0.5, Z + 2.15), (0.2, Z + 2.35), (0.3, Z + 2.6), (0.03, Z + 3.0)], x, cy + s * 2.4, n=8, mat=WHITE)
    done("tt_bridge_wall", w, M)


# ---------------------------------------------------------------- the cloud wall
CLOUD = [(-0.50, 0.0), (0.50, 0.0), (0.49, 0.22), (0.40, 0.46), (0.24, 0.62), (0.10, 0.70), (0.0, 0.76),
         (-0.10, 0.70), (-0.24, 0.62), (-0.40, 0.46), (-0.49, 0.22)]


def cloud_run(bm, path, z, h=1.25, foot=None, niche=True, thick=0.62, zf=None):
    """Walakulu Bamma along a path: a thick white wall with round and triangular lamp niches, and over its coping a row of
    rounded cloud humps, each pierced with three little triangles."""
    for a, b in zip(path, path[1:]):
        a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
        ln = (b - a).length
        if ln < 0.6:
            continue
        t = (b - a) / ln
        n = V((-t.y, t.x, 0))
        k = max(1, int(round(ln / 1.2)))
        s = ln / k
        for i in range(k):
            p = a + t * (i * s)
            q = a + t * ((i + 0.5) * s)
            zz = zf(q.x, q.y) if zf else z
            z0 = foot if foot is not None else zz - 0.9

            def pr(u, w, c):
                return p + t * u + n * w + V((0, 0, c))
            loft(bm, [[pr(0, -thick / 2, c), pr(s, -thick / 2, c), pr(s, thick / 2, c), pr(0, thick / 2, c)] for c in (z0, zz + h)], WHITE)
            loft(bm, [[pr(-0.01, -thick / 2 - 0.08, c), pr(s + 0.01, -thick / 2 - 0.08, c), pr(s + 0.01, thick / 2 + 0.08, c), pr(-0.01, thick / 2 + 0.08, c)] for c in (zz + h, zz + h + 0.12)], WHITE)
            outline = [(s / 2 + u * s * 0.98, c) for u, c in CLOUD]
            A = [pr(u, -thick * 0.42, zz + h + 0.12 + c) for u, c in outline]
            B = [pr(u, thick * 0.42, zz + h + 0.12 + c) for u, c in outline]
            face(bm, A, WHITE)
            face(bm, B[::-1], WHITE)
            for j in range(len(A)):
                m = (j + 1) % len(A)
                face(bm, [A[j], B[j], B[m], A[m]], WHITE)
            if not niche:
                continue
            for side in (-1, 1):
                w = side * (thick * 0.42 + 0.006)
                for u, c in ((0.5, 0.52), (0.31, 0.2), (0.69, 0.2)):
                    c0 = zz + h + 0.12 + c
                    face(bm, [pr(s * u - 0.1, w, c0), pr(s * u + 0.1, w, c0), pr(s * u, w, c0 + 0.24)], DARK)
                w = side * (thick / 2 + 0.006)
                c0 = zz + h - 0.5
                face(bm, [pr(s * 0.28 + 0.16 * math.cos(math.pi * j / 4), w, c0 + 0.18 * math.sin(math.pi * j / 4)) for j in range(8)], DARK)
                face(bm, [pr(s * 0.76 - 0.15, w, c0 - 0.17), pr(s * 0.76 + 0.15, w, c0 - 0.17), pr(s * 0.76, w, c0 + 0.2)], DARK)


def cut(path, length):
    """The first `length` metres of a path."""
    out, left = [path[0]], length
    for a, b in zip(path, path[1:]):
        d = math.dist(a, b)
        if d >= left:
            t = left / d
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            return out
        out.append(b)
        left -= d
    return out


def lake_wall(M):
    """The cloud wall on the lake's temple shore: 633.82 m, its published length, from the west corner eastwards."""
    bm = bmesh.new()
    a = sum(math.dist(p, q) for p, q in zip(SHORE, SHORE[1:]))
    cloud_run(bm, SHORE, 0, 1.15, L - 1.2, zf=lambda x, y: L + 0.95)
    cloud_run(bm, cut(EAST, CLOUD_M - a), 0, 1.15, L - 1.2, zf=lambda x, y: L + 0.95)
    for path in (SHORE, cut(EAST, CLOUD_M - a)):
        for p, q in zip(path, path[1:]):
            t = V((q[0] - p[0], q[1] - p[1], 0))
            if t.length < 0.6:
                continue
            t.normalize()
            n = V((t.y, -t.x, 0))                                       # the lake lies to the right of the path
            p0, q0 = V((p[0], p[1], 0)) - t * 0.4, V((q[0], q[1], 0)) + t * 0.4
            loft(bm, [[v + V((0, 0, z)) for v in (p0, p0 + n * w, q0 + n * w, q0)] for z, w in ((L - 1.0, 3.4), (L + 0.42, 3.0))], STONE)
    done("nb_cloud_wall", bm, M)
    # moat walls on both banks
    m = bmesh.new()
    for path in ([(-53.6, 130), (-49, 12)], [(-48.8, 7.6), (-48.8, -8.6), (-51.6, -12), (-51.6, -22), (-47.6, -27), (-46.6, -46.5)],
                 [(-42.0, 109), (-37.4, 34), (-37.4, 14.2)], [(-37.4, 7.6), (-36.8, -8.8)], [(-37.4, -25.5), (-37.4, -46.5), (-46.6, -46.5)]):
        cloud_run(m, path, Z, 0.95, L - 1.2)
    for path in ([(-53.8, 135.5), (-116, 140), (-204, 148.6)], [(-200.6, 155.6), (-119.6, 148.6), (-44.6, 143.6)]):
        cloud_run(m, path, 0, 0.9, None, zf=lambda x, y: pf.gz(x, y))
    done("nb_moat_wall", m, M)


def island(M):
    bm = bmesh.new()
    ring = [(-101.0, -153.2), (-85.3, -151.2), (-81.4, -182.8), (-95.9, -184.9)]
    slab(bm, ring[::-1], L - 2.0, L + 0.55, STONE)
    c = V((sum(p[0] for p in ring) / 4, sum(p[1] for p in ring) / 4, 0))
    inner = [tuple(V((x, y, 0)).lerp(c, 0.1))[:2] for x, y in ring]
    slab(bm, inner[::-1], L + 0.4, L + 0.62, GREEN)
    cloud_run(bm, ring + ring[:1], 0, 0.55, L - 1.0, niche=True, thick=0.3, zf=lambda x, y: L + 0.55)
    for i in range(70):                                                 # clipped bushes and low flowering shrubs
        u, v = rnd.random(), rnd.random()
        a = V((*inner[0], 0)).lerp(V((*inner[1], 0)), u)
        b = V((*inner[3], 0)).lerp(V((*inner[2], 0)), u)
        p = a.lerp(b, v)
        r = rnd.uniform(0.35, 1.0)
        dome(bm, p.x, p.y, L + 0.55, r, r * 0.9, 8, 3, GREEN)
    for x, y, h in ((-93.0, -158.0, 8.5), (-90.0, -170.0, 10.0), (-88.0, -179.0, 7.0)):
        prism(bm, (x, y, L + 0.5), (x + 0.4, y, L + h), 0.22, 0.14, 7, STONE)
        top = V((x + 0.4, y, L + h))
        for k in range(9):
            d = pol(1, 40 * k + 7 * h)
            side = V((-d.y, d.x, 0))
            pts = [top + d * r + V((0, 0, zz)) for r, zz in ((0.2, 0.1), (1.2, 0.7), (2.3, 0.45), (3.1, -0.5))]
            for (a, wa), (b, wb) in zip(zip(pts, (0.15, 0.5, 0.42, 0.02)), zip(pts[1:], (0.5, 0.42, 0.02))):
                face(bm, [a - side * wa, b - side * wb, b, a], GREEN)
                face(bm, [a, b, b + side * wb, a + side * wa], GREEN)
    done("nb_island", bm, M)


def queens_bath(M):
    """Ulpange: the white two-floor bathing house standing out into the lake."""
    bm = bmesh.new()
    x0, x1, y0, y1 = -38.8, -8.6, -86.3, -70.2
    z = L + 0.5
    box(bm, x0 - 0.4, y0 - 0.4, x1 + 0.4, y1 + 0.4, L - 1.5, z, STONE)
    walls(bm, x0 + 1.6, y0 + 1.6, x1 - 1.6, y1 - 1.6, z, z + 7.0, WHITE, ((0.9, 1.2, 2.0, "arch", 2.7), (4.3, 1.0, 1.5, "win", 2.7)), plinth=False)
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        pts = run(a, b, 2.4)
        for p in pts:
            pf.beam(bm, V((p.x, p.y, z)), V((p.x, p.y, z + 3.5)), 0.42, mat=WHITE)
        pf.beam(bm, V((a[0], a[1], z + 3.55)), V((b[0], b[1], z + 3.55)), 0.5, 0.35, mat=WHITE)
    box(bm, x0, y0, x1, y1, z + 3.6, z + 3.85, CREAM)
    kroof(bm, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 - 2.4, y1 - y0 - 2.4, z + 7.0, 4.3, ov=1.4)
    done("nb_queens_bath", bm, M)


def open_hall(M):
    """Magul Maduwa, the audience hall: carved timber pillars under a high hipped roof."""
    bm = bmesh.new()
    x0, x1, y0, y1 = 7.4, 18.3, 22.0, 59.2
    box(bm, x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3, Z - 0.5, Z + 0.95, WHITE)
    box(bm, x0 - 0.1, y0 - 0.1, x1 + 0.1, y1 + 0.1, Z + 0.95, Z + 1.05, PAVE)
    for x in (x0 + 0.4, x0 + 3.85, x1 - 3.85, x1 - 0.4):
        for i in range(13):
            y = y0 + 0.4 + (y1 - y0 - 0.8) * i / 12
            pf.beam(bm, V((x, y, Z + 1.0)), V((x, y, Z + 4.9)), 0.36, mat=WOOD)
            for d in (-1, 1):
                pf.beam(bm, V((x, y, Z + 4.35)), V((x, y + d * 0.65, Z + 4.9)), 0.16, mat=WOOD)
        pf.beam(bm, V((x, y0, Z + 5.0)), V((x, y1, Z + 5.0)), 0.3, mat=WOOD)
    kroof(bm, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, Z + 5.1, 5.2, ov=1.5)
    done("nb_magul_maduwa", bm, M)


def house(bm, x0, y0, x1, y1, h, rise, m=WHITE, rows=((1.1, 1.1, 1.3, "win", 3.0),), base=None, ov=0.9, roof=TILE):
    z = Z if base is None else base
    if base is None:
        z = min(pf.gz(x0, y0), pf.gz(x1, y1), pf.gz(x0, y1), pf.gz(x1, y0))
    walls(bm, x0, y0, x1, y1, z, z + h, m, rows)
    kroof(bm, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, z + h, rise, ov=ov, m=roof, rib=TILE2 if roof == TILE else SHADE, ridge=RIDGE, knob=RIDGE)
    return z


def palace(M):
    """The royal palace ranges to the north, and the museum buildings behind."""
    bm = bmesh.new()
    # Old Royal Palace: one long white range with a pillared veranda on its west side
    house(bm, -33.0, 89.5, -24.4, 159.6, 4.6, 3.6, rows=((1.0, 1.1, 1.6, "win", 3.2),), base=Z, ov=0.8)
    box(bm, -35.6, 89.5, -33.0, 159.6, Z - 0.5, Z + 0.5, STONE)
    for i in range(29):
        y = 90.2 + 2.45 * i
        pf.beam(bm, V((-35.2, y, Z + 0.5)), V((-35.2, y, Z + 3.7)), 0.38, mat=WHITE)
    loft(bm, [[V((-36.2, y, Z + 3.7)), V((-33.0, y, Z + 4.55)), V((-33.0, y, Z + 4.7)), V((-36.2, y, Z + 3.85))] for y in (160.0, 89.2)], TILE)
    # the middle palace and the national museum
    house(bm, 48.2, -12.6, 64.6, 9.0, 4.4, 3.8)
    house(bm, 64.4, -50.0, 96.6, -15.4, 4.6, 4.6, rows=((1.0, 1.2, 1.8, "arch", 3.1),))
    house(bm, 70.2, -8.0, 80.6, 10.0, 5.6, 3.2)
    house(bm, 91.2, -8.8, 105.0, 18.8, 4.4, 3.4)
    house(bm, 99.6, -43.0, 110.4, -19.6, 4.4, 3.2)
    house(bm, 91.2, 20.4, 104.6, 51.8, 5.0, 3.6)
    # the International Buddhist Museum: a long two-floor white building with wings
    rows = ((1.1, 1.2, 1.9, "arch", 2.9), (5.0, 1.1, 1.6, "arch", 2.9))
    for r in ((55.6, 13.6, 71.4, 62.0), (71.4, 63.8, 102.6, 72.8), (52.8, 64.0, 71.4, 74.2)):
        house(bm, *r, 8.2, 3.8, WHITE, rows)
    house(bm, 71.4, 38.0, 79.4, 48.0, 6.2, 2.6, WHITE, rows[:1])       # the low wing, its roof under the main eaves
    # the Dalada Maligawa media bureau and the information centre
    house(bm, 21.0, 83.5, 49.8, 111.0, 7.6, 4.8, CREAM, ((1.2, 1.2, 1.6, "arch", 3.2), (4.8, 1.1, 1.4, "win", 3.2)))
    house(bm, 51.6, 87.4, 78.6, 109.6, 4.6, 4.0)
    house(bm, 14.6, -51.8, 21.2, -30.6, 5.0, 2.8)
    house(bm, -28.6, 39.8, -23.6, 56.8, 3.6, 2.4)
    house(bm, -21.0, 70.6, -10.4, 79.6, 3.8, 2.8)
    done("nb_palace", bm, M)


def grounds(M):
    """Paving round the temple, the lawns' low hedges, small white stupas, the golden fence, lamps and flags."""
    bm = bmesh.new()

    def pave(x0, y0, x1, y1, m=PAVE, z=0.09):
        face(bm, [(x0, y0, Z + z), (x1, y0, Z + z), (x1, y1, Z + z), (x0, y1, Z + z)], m)
    pave(-36.2, -30.0, 30.0, 22.0)
    pave(-66.0, -42.0, -55.0, 40.0, SAND, 0.11)                          # the sanded walk along the moat's west bank
    pave(-140.0, 7.5, -55.0, 14.5, PAVE, 0.13)                           # the way in from the great lawn
    pave(-33.0, -46.0, 48.0, -31.0, PAVE, 0.08)
    for x, y, r in ((-69.0, 42.0, 3.3), (-126.5, 54.0, 2.6)):            # small white stupas
        z = pf.gz(x, y)
        lathe(bm, [(r * 1.45, z - 0.3), (r * 1.45, z + 0.7), (r * 1.15, z + 0.75), (r * 1.15, z + 1.3), (r, z + 1.35), (r * 0.98, z + 2.4), (r * 0.72, z + 3.4),
                   (r * 0.28, z + 3.9), (r * 0.28, z + 4.6), (r * 0.16, z + 4.7), (0.03, z + 6.4)], x, y, 28, WHITE, False)
    # the white iron railing on the moat's west bank
    for y0, y1 in ((-46.0, 6.5), (15.5, 60.0)):
        k = int((y1 - y0) / 0.5)
        for i in range(k + 1):
            y = y0 + (y1 - y0) * i / k
            post = i % 6 == 0
            pf.beam(bm, V((-55.2, y, Z)), V((-55.2, y, Z + (1.5 if post else 1.2))), 0.12 if post else 0.05, mat=RAIL)
        for c in (0.35, 1.05):
            pf.beam(bm, V((-55.2, y0, Z + c)), V((-55.2, y1, Z + c)), 0.06, mat=RAIL)
    pave(-140.0, -22.5, -55.0, -15.5, PAVE, 0.14)
    for k in range(20):
        x = -58.0 - 4.0 * k
        for y in (-23.2, -14.8):
            box(bm, x - 0.2, y - 0.2, x + 0.2, y + 0.2, Z, Z + 0.75, STONE)
            lathe(bm, [(0.24, Z + 0.75), (0.03, Z + 1.05)], x, y, n=6, mat=STONE)
    done("nb_grounds", bm, M)
    # flag poles with the Buddhist flag, along the front
    p = bmesh.new()
    spots = [(-64.0 - 11.0 * k, y) for k in range(6) for y in (-24.6, -13.4)] + [(-57.5, y) for y in (-34, -22, -10, 2, 20, 32)] + [(x, -44.0) for x in (-26, -12, 2)]
    for x, y in spots:
        z = pf.gz(x, y)
        prism(p, (x, y, z), (x, y, z + 7.2), 0.09, 0.06, 6, WHITE)
        lathe(p, [(0.14, z + 7.2), (0.03, z + 7.5)], x, y, n=8, mat=GOLD)
    done("nb_poles", p, M)
    for x, y in spots:
        z = pf.gz(x, y)
        pf.flag((x, y, z + 5.9), (x, y, z + 7.1), 1.8, "assets/flag_buddhist.png")
    for x, y in ((-50.0, -30.0), (-50.0, -8.0), (-50.0, 30.0), (-30.0, -36.0), (10.0, -36.0), (-45.0, 11.0), (-70.0, -55.0), (-130.0, -62.0)):
        pf.glow(x, y, pf.gz(x, y) + 4.0, 4.0, 0.8)


def forest(mp):
    def inside(p, x, y):
        c = False
        for a, b in zip(p, p[1:] + p[:1]):
            if (a[1] > y) != (b[1] > y) and x < a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]):
                c = not c
        return c
    woods = [a["p"] for a in MAP["areas"] if a["k"] == "forest"]
    r = random.Random(11)
    out, step, y = [], 8.5, -1150.0
    while y < 1150.0:
        x = -1150.0
        while x < 1150.0:
            px, py = x + r.uniform(-3, 3), y + r.uniform(-3, 3)
            x += step
            if px * px + py * py > 1150.0 ** 2 or not any(inside(p, px, py) for p in woods) or mp.in_water(px, py):
                continue
            out.append((px, py, 0.0, r.uniform(0.8, 1.45), r.choice((0, 0, 0, 1, 1, 2)), r.uniform(0, 6.28)))
        y += step
    y = 150.0
    while y < 620.0:
        x = -430.0
        while x < 160.0:
            px, py = x + r.uniform(-4, 4), y + r.uniform(-4, 4)
            x += 12.0
            if r.random() < 0.55 and mp.free(px, py, 2.0) and not any(inside(p, px, py) for p in woods):
                out.append((px, py, 0.0, r.uniform(0.7, 1.2), r.choice((0, 0, 1, 2, 3)), r.uniform(0, 6.28)))
        y += 12.0
    mp.extra_trees = list(getattr(mp, "extra_trees", []) or []) + out
    pf.log("forest: %d trees in the mapped woods" % len(out))


def visitors():
    """People in white on the way in, at the gate and along the lake walk."""
    pf.walk([(-130, 11, Z + 0.14), (-56, 11, Z + 0.14)], 22, 5.0)
    pf.walk([(-130, -19, Z + 0.14), (-63, -19, Z + 0.14)], 12, 5.0)
    pf.walk([(-54, 11, Z + 0.1), (-37.2, 11, Z + 0.1)], 14, 3.4)
    pf.walk([(-61, -40, Z + 0.12), (-61, 38, Z + 0.12)], 18, 9.0)
    pf.walk([(-31, -38, Z + 0.1), (44, -38, Z + 0.1)], 24, 6.0)
    pf.walk([(-200, -67.5), (-70, -55.5), (-45, -60), (0, -70), (45, -95)], 40, 2.4)
    for _ in range(30):
        pf.stand(rnd.uniform(-65, -56.5), rnd.uniform(-30, 30), Z + 0.12, 90 + rnd.uniform(-40, 40))


def build(mp):
    M = materials()
    top = octagon(M)
    shrine(M)
    ranges(M)
    gateway(M)
    visitors()
    return {"height": round(max(top, Z + 18.8), 1), "measures": MEASURES}
