"""Round the Dome of the Rock: the platform with its stairs and arcades, the small domes and the Dome of the Chain, Al-Aqsa
Mosque, the esplanade walls and the Western Wall, minarets, church domes, small domes on Old City roofs and the graves on the
slopes. Places and outlines are from the map; heights and looks are by eye from photos unless said."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
import pf_city as city
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *
from site_dr import *
from landmark import Bag, mosaic, lin, frame_of, arch_pts, bluework, bricks, writing, stars

HERE = os.path.dirname(os.path.abspath(__file__))
rnd = random.Random(5)
PAL = {"stone": "#d6c9a8", "stone2": "#c6b692", "stone3": "#b3a281", "stone4": "#e0d6bc", "pave": "#d9cfb8", "pave2": "#cec3aa", "pave3": "#e1d9c6", "joint": "#b0a48a",
       "white": "#e0ddd2", "marble": "#dcd6c8", "column": "#c7bca6", "colgreen": "#7b8776", "colred": "#a2857a", "dark": "#33302c", "lead": "#8b9297", "lead2": "#747b81",
       "leadg": "#6f7d74", "cobalt": "#24386a", "turq": "#33798a", "navy": "#1c2950", "yellow": "#937b47", "green": "#316857", "tilew": "#b4b6ad",
       "straw": "#a89a6c", "straw2": "#8c8a5c", "earth2": "#a08d6c", "olive": "#79846a", "olive2": "#67755a", "trunk": "#6b5a48", "tx_panel": "#55687c", "iron": "#3c4a3f",
       "gold": "#d9a52e", "lblue": "#5a7290", "earth": "#8f8260", "grave": "#d8d2c0", "grave2": "#c4bca8", "wood": "#5a3c2a", "tower": "#dcd2b6", "water": "#6f8f93", "big": "#cdbd97"}
_M = {}


def material(n):
    if n not in _M:
        c = lin(PAL[n])
        if n == "gold":
            _M[n] = mat("nb_gold", c, 0.35, 0.7, (1.0, 0.7, 0.3), 0.4)
        elif n in ("stone", "stone2", "big", "marble", "tower", "white"):
            _M[n] = mat("nb_" + n, c, 0.85, 0.0, tuple(0.4 + 0.6 * v for v in c), 0.09)
        else:
            _M[n] = mat("nb_" + n, c, 0.85 if n not in ("cobalt", "turq", "navy", "yellow", "green", "tilew") else 0.45)
    return _M[n]


def gz(x, y):
    return pf.gz(x, y) if pf.TERRAIN else 0.0


def done(bag, name):
    o = bag.done(name, material)
    pf.log("part %s: %d triangles" % (name, sum(len(p.vertices) - 2 for p in o.data.polygons)))
    return o


def quad(bag, a, b, z0, z1, m):
    bag.face([V((a[0], a[1], z0)), V((b[0], b[1], z0)), V((b[0], b[1], z1)), V((a[0], a[1], z1))], m)


def prism_(bag, x, y, z0, z1, r0, r1=None, n=8, m="stone", turn=0.0, cap=True, smooth=False):
    prism(bag.bm, (x, y, z0), (x, y, z1), r0, r1, n, bag.m(m), smooth, cap, turn)


def dome_(bag, x, y, z, r, h=None, m="stone", n=16, k=6):
    dome(bag.bm, x, y, z, r, h, n, k, bag.m(m))


def box_(bag, x, y, z0, z1, lx, ly, m, bearing=0.0):
    n, t = frame_of(bearing)
    P = [V((x, y, 0)) + t * (sx * lx / 2) + n * (sy * ly / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    loft(bag.bm, [[p + V((0, 0, z)) for p in P] for z in (z0, z1)], bag.m(m))


def finial(bag, x, y, z, s=1.0, m="lead2"):
    lathe(bag.bm, [(0.06 * s, z - 0.2), (0.3 * s, z + 0.25 * s), (0.08 * s, z + 0.55 * s), (0.2 * s, z + 0.8 * s), (0.05 * s, z + 1.1 * s), (0.04, z + 1.7 * s)], x, y, n=8, mat=bag.m(m))


def arcade(bag, a, b, z, bays, colh=3.7, thick=1.1, m="stone", end=1.5, top_holes=True, colm="column"):
    """A free-standing arcade from a to b (x, y): stone piers at the ends, columns between, pointed arches and a wall above."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    L = (b - a).length
    t = (b - a).normalized()
    n = V((t.y, -t.x, 0))
    P = lambda u, h, d: a + t * u + n * d + V((0, 0, z + h))
    inner = L - 2 * end
    bay = inner / bays
    spring = colh
    apex = spring + bay * 0.62
    top = apex + 0.9
    for u0, u1 in ((0, end), (L - end, L)):                                 # the end piers
        for h0, h1, grow, mm in ((0.0, colh + 0.1, 0.12, "stone"), (colh + 0.1, colh + 0.35, 0.22, "stone4"), (colh + 0.35, top, 0.06, "stone")):
            loft(bag.bm, [[P(u0 - grow, h, -thick / 2 - grow), P(u1 + grow, h, -thick / 2 - grow), P(u1 + grow, h, thick / 2 + grow), P(u0 - grow, h, thick / 2 + grow)] for h in (h0, h1)], bag.m(mm))
    for i in range(bays):
        cx = end + bay * (i + 0.5)
        w = bay - 0.5
        line = arch_pts(cx, w, spring, spring, 8, 0.45)[1:-1]
        xs = [(end + bay * i, spring)] + line + [(end + bay * (i + 1), spring)]
        for (u0, h0), (u1, h1) in zip(xs, xs[1:]):
            for d, flip in ((thick / 2, False), (-thick / 2, True)):
                q = [P(u0, h0, d), P(u1, h1, d), P(u1, top, d), P(u0, top, d)]
                bag.face(q[::-1] if flip else q, "stone" if (int(u0 * 2) % 3) else "stone2")
            bag.face([P(u0, h0, thick / 2), P(u0, h0, -thick / 2), P(u1, h1, -thick / 2), P(u1, h1, thick / 2)], "stone3")
        for (u0, h0), (u1, h1) in zip(line, line[1:]):                       # the raised moulding round the arch
            for d in (thick / 2 + 0.05, -thick / 2 - 0.05):
                bag.face([P(u0, h0, d), P(u1, h1, d), P(u1 + (u1 - cx) * 0.14, h1 + 0.22, d), P(u0 + (u0 - cx) * 0.14, h0 + 0.22, d)], "stone4")
    for i in range(1, bays):
        u = end + bay * i
        p = P(u, 0, 0)
        prism_(bag, p.x, p.y, z, z + 0.4, 0.42, 0.42, 8, "stone2")
        prism_(bag, p.x, p.y, z + 0.4, z + colh - 0.6, 0.27, 0.23, 10, colm, smooth=True)
        prism_(bag, p.x, p.y, z + colh - 0.6, z + colh - 0.1, 0.25, 0.46, 8, "stone4")
        prism_(bag, p.x, p.y, z + colh - 0.1, z + colh + 0.02, 0.6, 0.6, 4, "stone4", math.atan2(t.y, t.x) + math.pi / 4)
    for h0, h1, d, mm in ((top, top + 0.22, thick / 2 + 0.12, "stone4"), (top + 0.22, top + 0.62, thick / 2 - 0.1, "stone3"), (top + 0.62, top + 0.85, thick / 2 + 0.08, "stone4")):
        loft(bag.bm, [[P(0, h, -d), P(L, h, -d), P(L, h, d), P(0, h, d)] for h in (h0, h1)], bag.m(mm))
    if top_holes:                                                           # the row of small square holes under the coping
        k = int(L / 0.75)
        for i in range(k):
            u = (i + 0.5) * L / k
            for d in (thick / 2 - 0.08, -thick / 2 + 0.08):
                q = [P(u - 0.16, top + 0.27, d), P(u + 0.16, top + 0.27, d), P(u + 0.16, top + 0.57, d), P(u - 0.16, top + 0.57, d)]
                bag.face(q if d > 0 else q[::-1], "dark")


STAIRS = [("south", (-1.4, -66.0), (12.5, -63.7), 3, 11.0), ("south_east", (42.2, -58.7), (54.9, -56.6), 3, 10.0), ("south_west", (-53.9, -60.4), (-52.0, -70.0), 2, 10.0),
          ("west", (-45.0, -7.5), (-41.9, -21.9), 4, 13.0), ("north_west", (-67.5, 90.7), (-65.5, 74.2), 4, 12.0), ("north", (-11.6, 98.9), (-24.2, 97.2), 3, 9.0),
          ("north_east", (29.8, 104.0), (20.0, 102.7), 2, 8.0), ("east", (73.0, 17.7), (73.3, -0.4), 5, 13.0)]


def outward(a, b):
    t = V((b[0] - a[0], b[1] - a[1], 0)).normalized()
    n = V((-t.y, t.x, 0))
    mid = V(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0))
    return n if n.dot(mid - V((C[0] + 0, C[1] + 14, 0))) > 0 else -n


def platform():
    bag = Bag()
    bm = bag.bm
    top = bm.faces.new([bm.verts.new((x, y, PLAT)) for x, y in (PLATFORM if pf.signed_area(PLATFORM) > 0 else PLATFORM[::-1])])
    top.material_index = bag.m("pave")
    for axis, lo, hi in ((0, -84, 78), (1, -72, 110)):                      # old limestone flags: rows of uneven slabs
        p = lo + 2.4
        while p < hi:
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(p, 0, 0) if axis == 0 else (0, p, 0), plane_no=(1, 0, 0) if axis == 0 else (0, 1, 0))
            p += rnd.uniform(1.6, 2.9)
    ids = [bag.m("pave"), bag.m("pave2"), bag.m("pave3")]
    for f in bm.faces:
        f.material_index = rnd.choices(ids, (6, 2, 2))[0]
    pts = PLATFORM if pf.signed_area(PLATFORM) > 0 else PLATFORM[::-1]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
        L = (b - a).length
        if L < 0.3:
            continue
        t = (b - a) / L
        n = V((t.y, -t.x, 0))
        quad(bag, a, b, -0.6, PLAT, "stone")
        for h0, h1, d, m in ((PLAT - 0.28, PLAT + 0.02, 0.16, "stone4"), (0.0, 0.35, 0.12, "stone3")):
            loft(bm, [[a + V((0, 0, h)), a + n * d + V((0, 0, h)), b + n * d + V((0, 0, h)), b + V((0, 0, h))] for h in (h0, h1)], bag.m(m))
        u = 0.8                                                             # stone courses on the wall
        h = 0.75
        while h < PLAT - 0.4:
            quad(bag, a + n * 0.02, b + n * 0.02, h, h + 0.05, "stone3")
            h += 0.52
        u = 3.0                                                             # rooms under the platform: arched doors
        while u < L - 3.0 and L > 12:
            mid = a + t * u + n * 0.06
            stair = any(math.hypot(mid.x - (p[1][0] + p[2][0]) / 2, mid.y - (p[1][1] + p[2][1]) / 2) < 11 for p in STAIRS)
            if not stair:
                line = arch_pts(0.0, 1.5, 0.0, 1.7, 5, 0.3)
                bag.face([mid + t * x + V((0, 0, h)) for x, h in line], "dark")
                for (x0, h0), (x1, h1) in zip(line, line[1:]):
                    bag.face([mid + t * x0 + V((0, 0, h0)) + n * 0.03, mid + t * x1 + V((0, 0, h1)) + n * 0.03, mid + t * x1 * 1.22 + V((0, 0, h1 * 1.1)) + n * 0.03,
                              mid + t * x0 * 1.22 + V((0, 0, h0 * 1.1)) + n * 0.03], "stone4")
            u += 7.5
    done(bag, "pv_platform")


def stairs():
    bag, arc = Bag(), Bag()
    for name, a, b, bays, run in STAIRS:
        a3, b3 = V((a[0], a[1], 0)), V((b[0], b[1], 0))
        t = (b3 - a3).normalized()
        n = outward(a, b)
        L = (b3 - a3).length
        steps = 22
        w0, w1 = 0.9, L - 0.9
        for i in range(steps):
            z1 = PLAT - (i + 1) * PLAT / (steps + 1)
            d0, d1 = 0.4 + i * run / steps, 0.4 + (i + 1) * run / steps
            P = [a3 + t * w0 + n * d0, a3 + t * w1 + n * d0, a3 + t * w1 + n * d1, a3 + t * w0 + n * d1]
            loft(bag.bm, [[p + V((0, 0, h)) for p in P] for h in (-0.3, z1)], bag.m("pave2" if i % 2 else "stone4"))
        for s in (w0 - 0.35, w1 + 0.35):                                    # the sloping stone balustrades
            P = lambda d, h, o: a3 + t * (s + o) + n * d + V((0, 0, h))
            prof = [(0.4, -0.3), (0.4 + run, -0.3), (0.4 + run, 0.9), (0.4, PLAT + 0.9)]
            loft(bag.bm, [[P(d, h, o) for d, h in prof] for o in (-0.35, 0.35)], bag.m("stone"))
        d = n * 0.0
        arcade(arc, (a[0] + d.x, a[1] + d.y), (b[0] + d.x, b[1] + d.y), PLAT, bays, 3.6 if L > 11 else 3.2, 1.0, end=1.3)
    done(bag, "pv_stairs")
    done(arc, "qn_arcades")


def dome_of_the_chain():
    bag = Bag()
    x0, y0 = 33.8, 4.4
    z = PLAT

    def ring(r, n, turn):
        return [(x0 + r * math.sin(turn + 2 * math.pi * i / n), y0 + r * math.cos(turn + 2 * math.pi * i / n)) for i in range(n)]
    turn = math.radians(NORTH + 180 / 11)
    prism_(bag, x0, y0, z, z + 0.25, 7.5, 7.5, 22, "marble")
    for pts, m in ((ring(6.9, 11, turn), "column"), (ring(3.9, 6, math.radians(NORTH + 30)), "colgreen")):
        for x, y in pts:
            prism_(bag, x, y, z + 0.25, z + 0.6, 0.34, 0.34, 8, "marble")
            prism_(bag, x, y, z + 0.6, z + 3.25, 0.2, 0.17, 10, m, smooth=True)
            prism_(bag, x, y, z + 3.25, z + 3.7, 0.19, 0.36, 8, "stone4")
    for r, pts, y1 in ((0, ring(6.9, 11, turn), 5.85), (1, ring(3.9, 6, math.radians(NORTH + 30)), 6.0)):
        for a, b in zip(pts, pts[1:] + pts[:1]):
            a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
            L = (b - a).length
            t = (b - a) / L
            n = V((-t.y, t.x, 0))
            if n.dot((a + b) / 2 - V((x0, y0, 0))) < 0:
                n = -n
            P = lambda u, h: a + t * u + n * 0.22 + V((0, 0, z + h))
            line = arch_pts(L / 2, L - 0.7, 3.7, 3.95, 7, 0.2)[1:-1]
            xs = [(0, 3.7)] + line + [(L, 3.7)]
            for (u0, h0), (u1, h1) in zip(xs, xs[1:]):
                bag.face([P(u0, h0), P(u1, h1), P(u1, y1), P(u0, y1)] if (t.cross(V((0, 0, 1)))).dot(n) > 0 else [P(u1, h1), P(u0, h0), P(u0, y1), P(u1, y1)],
                         "green" if int(u0 / 0.4) % 2 else "tilew")
            for i, ((u0, h0), (u1, h1)) in enumerate(zip(line, line[1:])):
                bag.face([P(u0, h0) + n * 0.04, P(u1, h1) + n * 0.04, P(u1, h1 + 0.3) + n * 0.04, P(u0, h0 + 0.3) + n * 0.04], "dark" if i % 2 else "tilew")
            u = 0.0
            while u < L - 0.05:
                u1 = min(L, u + 0.3)
                bag.face([P(u, y1 - 0.3) + n * 0.06, P(u1, y1 - 0.3) + n * 0.06, P(u1, y1) + n * 0.06, P(u, y1) + n * 0.06], "cobalt" if int(u / 0.3) % 2 else "turq")
                u += 0.3
    prism_(bag, x0, y0, z + 5.85, z + 6.55, 8.0, 5.0, 11, "lead", math.pi / 2 - turn, False)
    prism_(bag, x0, y0, z + 5.72, z + 5.86, 7.9, 8.0, 11, "wood", math.pi / 2 - turn, True)
    for i in range(6):                                                      # the tiled hexagon under the dome
        a, b = [math.radians(NORTH + 30 + 60 * k) for k in (i, i + 1)]
        p, q = V((x0 + 4.35 * math.sin(a), y0 + 4.35 * math.cos(a), 0)), V((x0 + 4.35 * math.sin(b), y0 + 4.35 * math.cos(b), 0))
        L = (q - p).length
        bag.face([q.lerp(p, u / L) + V((0, 0, z + h)) for u, h in ((0, 6.4), (L, 6.4), (L, 8.5), (0, 8.5))], "tx_panel")
    prism_(bag, x0, y0, z + 8.5, z + 8.75, 4.9, 4.7, 24, "lead2")
    prof = [(4.15, 8.7), (4.25, 9.4), (4.0, 10.2), (3.3, 11.1), (2.2, 11.75), (1.0, 12.1), (0.15, 12.25)]
    N = 32
    for i in range(N):
        a0, a1 = 360 * i / N, 360 * (i + 1) / N
        lathe(bag.bm, [(r, z + h) for r, h in prof], x0, y0, 1, bag.m("lead" if i % 2 else "lead2"), True, a0, a1)
        lathe(bag.bm, [(r + 0.06, z + h) for r, h in prof], x0, y0, 1, bag.m("lead2"), True, a0, a0 + 1.4)
    finial(bag, x0, y0, z + 12.2, 0.9)
    done(bag, "dc_chain")


def kiosk(bag, x, y, z, r, n, colh, dome_m="white", walls=False, drum=0.8):
    """A small domed shrine: n columns (or walls with arched openings), a cornice, a drum and a dome."""
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n + math.radians(9)
        cx, cy = x + r * math.cos(a), y + r * math.sin(a)
        prism_(bag, cx, cy, z, z + colh, 0.17 + r * 0.02, None, 8, "column", smooth=True)
        prism_(bag, cx, cy, z + colh - 0.35, z + colh, 0.2, 0.34, 8, "stone4")
    pts = [V((x + r * math.cos(2 * math.pi * (i + 0.5) / n + math.radians(9)), y + r * math.sin(2 * math.pi * (i + 0.5) / n + math.radians(9)), 0)) for i in range(n)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        L = (b - a).length
        t = (b - a) / L
        P = lambda u, h: a + t * u + V((0, 0, z + h))
        sill, spr = colh, colh + 0.05
        line = arch_pts(L / 2, L - 0.4, sill, spr, 6, 0.35)[1:-1]
        top = colh + L * 0.55 + 0.5
        xs = [(0, sill)] + line + [(L, sill)]
        for (u0, h0), (u1, h1) in zip(xs, xs[1:]):
            bag.face([P(u0, h0), P(u1, h1), P(u1, top), P(u0, top)], "marble")
        if walls:
            bag.face([P(0, 0) * 1.0, P(L, 0), P(L, colh), P(0, colh)], "marble")
            d = (a + b) / 2 - V((x, y, 0))
            d = d.normalized() * 0.04
            bag.face([P(u, h) + d for u, h in arch_pts(L / 2, min(1.2, L * 0.5), 0.0, colh * 0.6, 6, 0.4)], "dark")
    top = z + colh + (pts[1] - pts[0]).length * 0.55 + 0.5
    prism_(bag, x, y, top, top + 0.3, r * 1.14, r * 1.14, n, "stone4", math.radians(9) - math.pi / n)
    prism_(bag, x, y, top + 0.3, top + 0.3 + drum, r * 0.86, r * 0.86, n, "marble", math.radians(9) - math.pi / n)
    dome_(bag, x, y, top + 0.3 + drum, r * 0.86, r * 0.82, dome_m, 20, 8)
    for i in range(20):
        a = 360 * i / 20
        lathe(bag.bm, [(max(0.02, r * 0.87 * math.cos(math.pi / 2 * k / 8)), top + 0.3 + drum + r * 0.83 * math.sin(math.pi / 2 * k / 8)) for k in range(9)], x, y, 1, bag.m("stone4" if dome_m == "white" else "lead2"), True, a, a + 2.5)
    finial(bag, x, y, top + 0.3 + drum + r * 0.82, 0.5 + r * 0.12)


def small_domes():
    bag = Bag()
    kiosk(bag, -48.0, 21.8, PLAT, 3.4, 8, 3.0, "white", True, 0.9)          # Dome of the Ascension
    kiosk(bag, -32.7, 18.2, PLAT, 1.45, 8, 2.4, "lead", False, 0.4)         # Dome of the Prophet
    kiosk(bag, -51.3, 79.8, PLAT, 1.8, 8, 2.6, "lead", False, 0.4)          # Dome of the Tablets
    kiosk(bag, -57.6, 39.8, PLAT, 4.2, 4, 3.4, "white", True, 0.6)          # Dome of al-Khalili
    kiosk(bag, -55.0, 190.0, 0.0, 3.6, 8, 3.4, "white", True, 0.7)          # Dome of Solomon
    kiosk(bag, -12.0, 194.0, 0.0, 2.4, 4, 2.8, "white", False, 0.4)
    kiosk(bag, -74.0, -87.0, 0.0, 3.8, 4, 4.0, "white", True, 0.8)          # Dome of Musa
    kiosk(bag, -29.0, -191.0, 0.0, 1.8, 4, 2.4, "white", False, 0.3)        # Dome of Yusuf
    kiosk(bag, -85.6, -29.0, 0.0, 2.2, 4, 4.2, "big", True, 1.2)            # the fountain house of Qaytbay
    # the summer pulpit at the south edge of the platform: marble steps and a small dome on columns
    for i in range(9):
        box_(bag, -14.0 + i * 0.42, -62.0, PLAT, PLAT + 0.25 * (i + 1), 0.42, 1.2, "marble", 0.0)
    kiosk(bag, -9.2, -62.0, PLAT + 2.2, 1.1, 4, 2.0, "white", False, 0.25)
    box_(bag, -9.2, -62.0, PLAT, PLAT + 2.2, 2.1, 2.1, "marble", 45)
    # the round washing fountain between the shrine and Al-Aqsa, in its iron railing
    x, y = 11.6, -121.6                                                     # al-Kas, at its mapped place
    prism_(bag, x, y, 0.0, 0.4, 7.0, 7.0, 32, "marble", cap=True)
    prism_(bag, x, y, 0.4, 1.3, 3.2, 3.2, 24, "stone")
    prism_(bag, x, y, 1.3, 1.34, 2.9, 2.9, 24, "water")
    prism_(bag, x, y, 1.4, 2.6, 0.35, 0.25, 10, "marble")
    dome_(bag, x, y, 2.6, 0.7, 0.5, "marble", 12, 4)
    for i in range(72):
        a = 2 * math.pi * i / 72
        prism_(bag, x + 5.6 * math.cos(a), y + 5.6 * math.sin(a), 0.4, 1.8, 0.04, None, 4, "iron")
    for i in range(72):
        a, b = 2 * math.pi * i / 72, 2 * math.pi * (i + 1) / 72
        pf.beam(bag.bm, V((x + 5.6 * math.cos(a), y + 5.6 * math.sin(a), 1.85)), V((x + 5.6 * math.cos(b), y + 5.6 * math.sin(b), 1.85)), 0.07, mat=bag.m("iron"))
    done(bag, "sd_small_domes")


def aqsa():
    """Al-Aqsa Mosque from the mapped outline: the long hall with its gabled lead roofs, the porch of seven arches on the north
    side and the lead dome near the south end."""
    bag = Bag()
    b = NORTH
    n, t = frame_of(b)                              # n to the north, t points west (right, as one faces the north front)
    o = V((15.9, -166.0, 0))                        # middle of the north front
    P = lambda u, d, h: o + t * u - n * d + V((0, 0, h))      # u west, d southwards, h up

    def block(u0, u1, d0, d1, h0, h1, m="stone"):
        loft(bag.bm, [[P(u0, d0, h), P(u0, d1, h), P(u1, d1, h), P(u1, d0, h)] for h in (h0, h1)], bag.m(m))

    def gable(u0, u1, d0, d1, h0, h1):
        um = (u0 + u1) / 2
        k = int((d1 - d0) / 1.6)
        for i in range(k):
            a, c = d0 + (d1 - d0) * i / k, d0 + (d1 - d0) * (i + 1) / k
            m = "lead" if i % 2 else "lead2"
            bag.face([P(u0, a, h0), P(um, a, h1), P(um, c, h1), P(u0, c, h0)], m)
            bag.face([P(um, a, h1), P(u1, a, h0), P(u1, c, h0), P(um, c, h1)], m)
        bag.face([P(u0, d0, h0), P(um, d0, h1), P(u1, d0, h0)][::-1], "stone")
        bag.face([P(u0, d1, h0), P(um, d1, h1), P(u1, d1, h0)], "stone")

    def windows(u, d0, d1, h, side, step=5.0):
        d = d0 + step / 2
        while d < d1 - 1:
            line = arch_pts(0.0, 1.5, h, h + 2.0, 5, 0.4)
            q = [P(u + side * 0.06, d + x, z) for x, z in line]
            bag.face(q, "dark")
            d += step
    block(-28, 28, 6, 78, -0.5, 10.0)                              # the aisles
    block(-7, 7, 6, 78, 10.0, 15.0)                                # the tall middle nave
    gable(-7.5, 7.5, 5.5, 74, 15.0, 18.6)
    for u0, u1 in ((-28, -17.5), (-17.5, -7), (7, 17.5), (17.5, 28)):
        gable(u0, u1, 6, 78, 10.0, 12.6)
    for s in (-1, 1):
        windows(s * 28, 6, 78, 3.0, s)
        windows(s * 7, 6, 74, 11.4, s)
    block(-42, -28, 66, 92, -0.5, 8.5, "stone2")                    # the halls to the east and west of the south end
    block(28, 40, 20, 78, -0.5, 7.0, "stone2")
    block(-55, -28, 55, 66, -0.5, 7.5, "stone")
    # the front porch: seven pointed arches
    widths = [6.2, 6.6, 7.2, 9.4, 7.2, 6.6, 6.2]
    u = -sum(widths) / 2
    for w in widths:
        spr, top = 4.4, 11.4
        line = arch_pts(u + w / 2, w - 1.5, spr, spr + 0.3, 8, 0.4)[1:-1]
        xs = [(u + 0.75, 0.0)] + line + [(u + w - 0.75, 0.0)]
        for (u0, h0), (u1, h1) in zip(line, line[1:]):
            bag.face([P(u0, 0, h0), P(u1, 0, h1), P(u1, 0, top), P(u0, 0, top)], "stone4")
            bag.face([P(u0, 0, h0), P(u0, 1.4, h0), P(u1, 1.4, h1), P(u1, 0, h1)], "stone3")
        for a0, a1 in ((u, u + 0.75), (u + w - 0.75, u + w)):
            bag.face([P(a0, 0, 0), P(a1, 0, 0), P(a1, 0, top), P(a0, 0, top)], "stone4")
            block(a0, a1, 0.02, 1.4, 0.0, spr + 0.3, "stone")
        line2 = arch_pts(u + w / 2, w - 2.4, 0.0, 4.0, 6, 0.4)
        bag.face([P(x, 5.9, z) for x, z in line2], "dark")
        u += w
    block(-25, 25, 1.4, 6, 10.4, 11.4, "stone")
    block(-25.3, 25.3, -0.2, 6.2, 11.4, 11.9, "stone4")
    for i in range(34):
        block(-25 + i * 1.5, -24.2 + i * 1.5, -0.15, 0.35, 11.9, 12.6, "stone4")
    # the dome near the south end: a drum with windows, a lead dome
    d0 = 66.0
    c = P(0, d0, 0)
    block(-9.5, 9.5, d0 - 9.5, d0 + 9.5, 10.0, 15.5)
    prism_(bag, c.x, c.y, 15.5, 20.0, 7.6, 7.6, 16, "stone2")
    for i in range(16):
        a = 2 * math.pi * (i + 0.5) / 16
        prism_(bag, c.x + 7.5 * math.cos(a), c.y + 7.5 * math.sin(a), 16.3, 18.8, 0.55, 0.55, 6, "dark")
    prof = [(7.3, 19.9), (7.45, 21.2), (7.0, 23.2), (5.8, 25.4), (3.9, 27.0), (1.8, 27.9), (0.2, 28.2)]
    for i in range(40):
        lathe(bag.bm, prof, c.x, c.y, 1, bag.m("lead" if i % 2 else "lead2"), True, i * 9, i * 9 + 9)
    finial(bag, c.x, c.y, 28.2, 1.6)
    done(bag, "aq_mosque")


def walls():
    """The walls that hold up the esplanade on the south and east, with the Golden Gate, and the part of the Western Wall
    that faces the plaza."""
    bag = Bag()
    runs = [((-72, -262), (206, -217)), ((206, -217), (155, 244)), ((-90, -172), (-72, -262))]
    for a, b in runs:
        a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
        L = (b - a).length
        t = (b - a) / L
        n = V((t.y, -t.x, 0))
        if n.dot((a + b) / 2) < 0:
            n = -n
        k = int(L / 5.0)
        for i in range(k):
            p, q = a + t * (L * i / k), a + t * (L * (i + 1) / k)
            foot = min(gz(*(p + n * 7.0).to_2d()), gz(*(q + n * 7.0).to_2d()), 0.0) - 1.5
            loft(bag.bm, [[p, q, q + n * 5.6, p + n * 5.6] and [v + V((0, 0, h)) for v in (p, p + n * 5.6, q + n * 5.6, q)] for h in (foot, 0.04)], bag.m("stone2"))
            o = n * 5.62
            h = foot
            row = 0
            while h < -0.2:                                                 # courses of stone, larger low down
                rh = 1.05 if h < foot + 7 else 0.62
                u = 0.0
                while u < L / k - 0.05:
                    w = rnd.uniform(1.4, 3.2) if rh > 1 else rnd.uniform(0.9, 1.6)
                    u1 = min(L / k, u + w)
                    e0, e1 = p + t * (u + 0.04) + o + n * 0.05, p + t * (u1 - 0.04) + o + n * 0.05
                    h1 = min(0.0, h + rh - 0.07)
                    bag.face([e0 + V((0, 0, h)), e1 + V((0, 0, h)), e1 + V((0, 0, h1)), e0 + V((0, 0, h1))] if t.cross(V((0, 0, 1))).dot(n) > 0 else
                             [e1 + V((0, 0, h)), e0 + V((0, 0, h)), e0 + V((0, 0, h1)), e1 + V((0, 0, h1))],
                             rnd.choices(("stone", "big", "stone3", "stone4"), (4, 4, 1, 1))[0])
                    u = u1
                h += rh
                row += 1
            c = a + t * (L * (i + 0.5) / k) + n * 5.2
            ang = math.degrees(math.atan2(n.x, n.y))
            box_(bag, c.x, c.y, 0.0, 1.3, L / k + 0.05, 0.9, "stone", ang)
            for j in range(3):
                m = c + t * ((j - 1) * 1.65)
                box_(bag, m.x, m.y, 1.3, 2.1, 0.9, 0.9, "stone4", ang)
    # the Golden Gate: a gatehouse on the east wall with two arched openings, both closed, and two low domes
    gx, gy = 181.0, 17.0
    box_(bag, gx, gy, gz(gx + 14, gy) - 1.0, 11.5, 24.0, 14.0, "big", 97.0)
    n, t = frame_of(97.0)
    for s in (-1, 1):
        base = V((gx, gy, 0)) + n * 7.06 + t * (s * 4.2)
        for w, z1, m, d in ((5.2, 4.8, "stone4", 0.02), (3.8, 4.2, "stone3", 0.06)):
            bag.face([base + t * x + n * d + V((0, 0, h)) for x, h in arch_pts(0, w, -6.0, z1, 8, 0.15)], m)
        dome_(bag, gx - 1.0 + t.x * s * 6, gy + t.y * s * 6, 11.5, 4.6, 2.4, "stone2", 18, 5)
    for h0, h1, grow in ((11.4, 11.9, 0.45), (6.6, 6.9, 0.18), (12.5, 12.9, -0.5)):
        box_(bag, gx, gy, h0, h1, 11.5 + grow * 2, 24.0 + grow * 2, "stone4", 97.0)
    for s in (-1.0, -0.62, 0.0, 0.62, 1.0):                                  # flat piers on the outer front
        q = V((gx, gy, 0)) + n * 7.15 + t * (s * 11.2 if s else 0.0)
        box_(bag, q.x, q.y, gz(gx + 14, gy) - 1.0, 11.4, 0.9, 0.5, "stone", 97.0)
    done(bag, "wl_walls")
    # the Western Wall: big dressed stones low down, smaller courses above
    ww = Bag()
    pts = [(-96.4, -121.4), (-90.7, -158.2), (-86.2, -179.7)]
    for a, b in zip(pts, pts[1:]):
        a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
        L = (b - a).length
        t = (b - a) / L
        n = V((t.y, -t.x, 0))
        if n.x > 0:
            n = -n
        loft(ww.bm, [[v + V((0, 0, h)) for v in (a, a - n * 11.0, b - n * 11.0, b)] for h in (PLAZA_Z - 1, 4.6)], ww.m("stone3"))
        h, row = PLAZA_Z, 0
        while h < 4.4:
            rh = 1.1 if row < 7 else 0.66 if row < 11 else 0.38
            u = -rnd.random()
            while u < L:
                w = rnd.uniform(1.5, 3.4) if row < 7 else rnd.uniform(0.8, 1.5) if row < 11 else rnd.uniform(0.4, 0.8)
                u0, u1 = max(0.0, u + 0.05), min(L, u + w - 0.05)
                if u1 > u0:
                    q = [a + t * u0 + n * 0.12 + V((0, 0, h + 0.04)), a + t * u1 + n * 0.12 + V((0, 0, h + 0.04)), a + t * u1 + n * 0.12 + V((0, 0, h + rh - 0.06)), a + t * u0 + n * 0.12 + V((0, 0, h + rh - 0.06))]
                    ww.face(q if t.cross(V((0, 0, 1))).dot(n) > 0 else q[::-1], rnd.choices(("big", "stone", "stone2", "stone4"), (4, 3, 2, 1))[0])
                u += w
            h += rh
            row += 1
    done(ww, "wl_western_wall")


def minarets():
    """The four minarets of the esplanade, placed by eye at their known corners and gates."""
    bag = Bag()
    for x, y, h, square in ((-103.0, -74.0, 35.0, True), (-78.0, -250.0, 24.0, True), (-145.0, 208.0, 38.0, True), (70.0, 243.0, 32.0, False)):
        z = min(gz(x, y), 0.0) - 0.5
        n = 4 if square else 14
        turn = math.pi / 4 if square else 0.0
        r = 2.6 if square else 2.0
        prism_(bag, x, y, z, h * 0.62, r, r * 0.96, n, "tower", turn)
        prism_(bag, x, y, h * 0.62, h * 0.65, r * 1.15, r * 1.5, n, "stone4", turn)
        prism_(bag, x, y, h * 0.65, h * 0.69, r * 1.5, r * 1.5, n, "stone", turn)
        for i in range(12):
            a = 2 * math.pi * i / 12
            prism_(bag, x + r * 1.25 * math.cos(a), y + r * 1.25 * math.sin(a), h * 0.69, h * 0.78, 0.12, None, 6, "column")
        prism_(bag, x, y, h * 0.69, h * 0.86, r * 0.72, r * 0.72, n if square else 10, "tower", turn)
        prism_(bag, x, y, h * 0.78, h * 0.81, r * 1.5, r * 1.4, n if square else 10, "stone4", turn)
        prism_(bag, x, y, h * 0.86, h * 0.89, r * 0.9, r * 0.9, 12, "stone4")
        dome_(bag, x, y, h * 0.89, r * 0.74, h * 0.07, "lead", 16, 6)
        finial(bag, x, y, h * 0.96, 1.0)
        for zz in (h * 0.3, h * 0.5, h * 0.75):
            for i in range(4):
                a = math.pi / 2 * i
                d = r * (0.69 if square else 0.97) if zz < h * 0.65 else r * 0.52
                box_(bag, x + d * math.cos(a), y + d * math.sin(a), zz, zz + 1.6, 0.6, 0.12, "dark", 90 - math.degrees(a))
    done(bag, "mn_minarets")


def churches():
    bag = Bag()
    # the Church of the Holy Sepulchre: two grey domes
    for x, y, r, h in ((-560.0, 40.0, 10.0, 22.0), (-530.0, 40.0, 5.5, 20.0)):
        z = gz(x, y)
        prism_(bag, x, y, z, z + h, r * 1.05, r * 1.05, 16, "stone")
        dome_(bag, x, y, z + h, r, r * 0.8, "lead", 24, 8)
        finial(bag, x, y, z + h + r * 0.8, 2.0, "gold")
    # the tower of the Lutheran Church of the Redeemer
    x, y = -462.0, -20.0
    z = gz(x, y)
    prism_(bag, x, y, z, z + 38.0, 5.2, 5.2, 4, "tower", math.pi / 4)
    for i in range(4):
        a = math.pi / 2 * i
        for k in (-1, 0, 1):
            box_(bag, x + 3.72 * math.cos(a) - k * 1.4 * math.sin(a), y + 3.72 * math.sin(a) + k * 1.4 * math.cos(a), z + 30, z + 35, 0.9, 0.15, "dark", 90 - math.degrees(a))
    prism_(bag, x, y, z + 38, z + 47, 4.6, 0.2, 8, "tower")
    # the white dome of the Hurva Synagogue
    x, y = -368.0, -318.0
    z = gz(x, y)
    box_(bag, x, y, z, z + 15.0, 15.0, 15.0, "stone")
    prism_(bag, x, y, z + 15, z + 18, 6.4, 6.4, 16, "marble")
    dome_(bag, x, y, z + 18, 6.2, 5.6, "white", 24, 8)
    # the Church of Mary Magdalene on the Mount of Olives: white walls and seven gilded onion domes
    x, y = 518.0, 93.0
    z = gz(x, y)
    box_(bag, x, y, z - 2, z + 11.0, 11.0, 17.0, "white", 90)
    for dx, dy, r, h in ((0, 0, 2.6, 22.0), (-4, -4, 1.2, 15.0), (4, -4, 1.2, 15.0), (-4, 4, 1.2, 15.0), (4, 4, 1.2, 15.0), (-9, 0, 1.5, 14.0), (9, 0, 1.1, 12.0)):
        prism_(bag, x + dx, y + dy, z + 10.5, z + h, r * 0.8, r * 0.8, 10, "white")
        lathe(bag.bm, [(r * 0.8, z + h), (r * 1.15, z + h + r * 0.6), (r * 1.02, z + h + r * 1.25), (r * 0.5, z + h + r * 1.85), (0.08, z + h + r * 2.4)], x + dx, y + dy, n=14, mat=bag.m("gold"))
        finial(bag, x + dx, y + dy, z + h + r * 2.4, 1.0, "gold")
    done(bag, "ch_churches")


def old_city(mp):
    """The Old City round the esplanade on its mapped outlines: walls of cream limestone, a few small arched windows and doors,
    flat roofs with low parapets and many small domes. Which house has what is made up; the outlines are the map's."""
    DROP = ("Dome of", "Al-Aqsa", "Fountain of Qayt", "Gate of the East", "Western Wall", "Holy Sepulchre", "Church of the Redeemer", "Hurva", "Arcade")
    walls_ = ("stone", "stone2", "stone4", "big", "tower")
    bags = [Bag(), Bag(), Bag(), Bag()]
    domes = Bag()
    nd, n = 0, 0
    for b in mp.old:
        p = [(q[0], q[1]) for q in b["p"]]
        if len(p) > 2 and p[0] == p[-1]:
            p = p[:-1]
        if len(p) < 3:
            continue
        x, y = city.centroid(p)
        a = abs(city.area(p))
        name = (b.get("name_en") or "") + " " + (b.get("name") or "")
        if b.get("part") and inside(ESPL, x, y):
            continue
        if any(w in name for w in DROP) or inside(PLATFORM, x, y) or (b.get("k") == "religious" and not b.get("h")) or (abs(x + 8) < 25 and abs(y + 2) < 25):
            continue
        if math.hypot(x - 33.8, y - 4.4) < 9 or (x > -97 and x < -75 and -185 < y < -105) or (-42 < x < 82 and -262 < y < -158):
            continue
        if city.area(p) < 0:
            p = p[::-1]
        r = random.Random(int(x * 7.31 + y * 13.7) & 0xffffff)
        h = city.height_of(b, r, a)
        h = min(h, 14.0) if not b.get("h") else h
        if inside(ESPL, x, y) or edge_dist(ESPL, x, y) < 14:
            h = min(h, 9.5)                                         # the halls and schools that line the esplanade are low
        z0 = (pf.gz_min(p) if pf.TERRAIN else 0.0)
        top = z0 + h
        bag = bags[(0 if x < -350 else 1) + (0 if y < 60 else 2)]
        m = r.choices(walls_, (5, 3, 2, 1, 1))[0]
        for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
            A, B = V((ax, ay, 0)), V((bx, by, 0))
            L = (B - A).length
            if L < 0.4:
                continue
            t = (B - A) / L
            nn = V((t.y, -t.x, 0))
            quad(bag, A, B, z0 - 0.8, top, m)
            quad(bag, A, B, top, top + 0.55, "stone4" if m != "stone4" else "stone2")          # the parapet
            if L < 3.0 or math.hypot(x, y) > 640:
                continue
            k = int(L / 3.6)
            z = z0 + 1.0
            floor = 0
            while z + 2.2 < top:
                for i in range(k):
                    if r.random() < (0.35 if floor else 0.5):
                        continue
                    u = (i + 0.5) * L / k + r.uniform(-0.4, 0.4)
                    w, hh = (1.2, 2.3) if floor == 0 and r.random() < 0.3 else (0.85, 1.5)
                    base = z0 if hh > 2 else z
                    o = A + t * u + nn * 0.06
                    for grow, mm, d in ((0.18, "stone4" if m != "stone4" else "stone3", 0.0), (0.0, "dark" if r.random() < 0.8 else "wood", 0.04)):
                        pts = arch_pts(0, w + grow * 2, -grow, hh - w * 0.45, 2, 0.25)
                        bag.face([o + t * px + nn * d + V((0, 0, base + pz)) for px, pz in pts], mm)
                z += 3.3
                floor += 1
        try:
            f = bag.bm.faces.new([bag.bm.verts.new((qx, qy, top)) for qx, qy in p])
            f.material_index = bag.m(r.choices(("pave2", "stone3", "pave", "white"), (4, 3, 2, 1))[0])
        except ValueError:
            pass
        n += 1
        if 35 < a < 700 and r.random() < 0.36 and city.inside(p, x, y):
            rr = min(3.2, max(1.2, 0.27 * math.sqrt(a)))
            rr = min(rr, max(0.6, min(math.hypot(qx - x, qy - y) for qx, qy in p)))
            dm = r.choices(("white", "lead", "stone2", "stone4"), (4, 2, 3, 2))[0]
            prism_(domes, x, y, top - 0.1, top + 0.45, rr * 1.06, rr * 1.06, 10, "stone", cap=False)
            dome_(domes, x, y, top + 0.45, rr, rr * r.uniform(0.62, 0.9), dm, 10, 4)
            nd += 1
        elif a > 40:                                                 # a stair hut or a water tank
            if city.inside(p, x, y):
                box_(domes, x, y, top, top + r.uniform(0.8, 2.2), r.uniform(1.4, 3.0), r.uniform(1.4, 3.0), r.choice(("stone", "white", "stone2")), r.uniform(0, 90))
    pf.log("old city: %d buildings, %d small roof domes" % (n, nd))
    for i, bag in enumerate(bags):
        done(bag, "oc_city%d" % i)
    done(domes, "oc_domes")


def graves():
    """The stone graves on the Mount of Olives and below the east wall, on the mapped burial grounds."""
    path = os.path.join(HERE, "map", "osm_raw.json")
    if not os.path.exists(path):
        return
    el = json.load(open(path))["elements"]
    N = {e["id"]: e for e in el if e["type"] == "node"}
    lat0, lon0 = float(pf.cfg("lat")), float(pf.cfg("lon"))
    xy = lambda e: ((e["lon"] - lon0) * 111320 * math.cos(math.radians(lat0)), (e["lat"] - lat0) * 110950)
    polys = []
    for e in el:
        t = e.get("tags", {})
        if e["type"] == "way" and (t.get("landuse") == "cemetery" or t.get("amenity") == "grave_yard"):
            p = [xy(N[i]) for i in e["nodes"] if i in N]
            cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
            if 150 < cx < 800 and -700 < cy < 420:
                polys.append(p)
    bag = Bag()
    done_, count = set(), 0
    a = math.radians(8)
    for i in range(-40, 330):
        for j in range(-300, 190):
            u, v = i * 2.5, j * 3.8
            x, y = u * math.cos(a) - v * math.sin(a) + rnd.uniform(-0.4, 0.4), u * math.sin(a) + v * math.cos(a) + rnd.uniform(-0.3, 0.3)
            if count >= 3600 or not (150 < x < 760 and -660 < y < 420) or rnd.random() < 0.4 or not any(inside(p, x, y) for p in polys) or inside(ESPL, x, y) or edge_dist(ESPL, x, y) < 9:
                continue
            z = gz(x, y)
            w, h = rnd.uniform(0.8, 1.0), rnd.uniform(0.35, 0.75)
            m = bag.m(rnd.choices(("grave", "grave2", "stone2"), (5, 3, 1))[0])
            q = [V((x + sx * 1.0 * math.cos(a) - sy * w / 2 * math.sin(a), y + sx * 1.0 * math.sin(a) + sy * w / 2 * math.cos(a), 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            lo = [bag.bm.verts.new(p + V((0, 0, z - 0.5))) for p in q]
            hi = [bag.bm.verts.new(p + V((0, 0, z + h))) for p in q]
            for k in range(4):
                bag.bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k])).material_index = m
            bag.bm.faces.new(hi).material_index = m
            count += 1
    pf.log("graves: %d stones" % count)
    done(bag, "gv_graves")


def people():
    """Visitors on the open platform and esplanade only."""
    z = PLAT
    for pts, n, w in (([(-36, -38), (-14, -48), (6, -40), (26, -44)], 14, 5.0), ([(-40, 0), (-44, 30), (-34, 52), (-8, 62)], 12, 5.0), ([(44, -30), (52, 10), (44, 40), (20, 52)], 12, 6.0),
                      ([(-20, 66), (10, 76), (44, 70)], 9, 6.0), ([(-4, -50), (-10, -36)], 7, 2.0), ([(46, -14), (60, 8), (70, 8)], 6, 3.0)):
        pf.walk([(x, y, z) for x, y in pts], n, w)
    for pts, n, w in (([(-16, -86), (-20, -112), (-14, -140), (-22, -158)], 14, 5.0), ([(-40, -90), (-10, -140), (30, -150)], 9, 7.0), ([(95, -40), (110, 20), (100, 70)], 6, 5.0)):
        pf.walk([(x, y, 0.0) for x, y in pts], n, w)
    r = random.Random(21)
    for gx_, gy_, n in ((-16, -40, 5), (-2, -42, 4), (-44, 12, 4), (26, -26, 5), (46, 18, 3), (-22, -56, 3)):
        for i in range(n):
            pf.stand(gx_ + r.uniform(-2.2, 2.2), gy_ + r.uniform(-1.8, 1.8), z, r.uniform(0, 360))


def esplanade_paving(mp):
    """Pale limestone flags over the lower esplanade, with bare earth under the trees."""
    bag = Bag()
    bm = bag.bm
    pts = ESPL if pf.signed_area(ESPL) > 0 else ESPL[::-1]
    f = bm.faces.new([bm.verts.new((x, y, 0.16)) for x, y in pts])
    for axis, lo, hi in ((0, -155, 206), (1, -268, 244)):
        p = lo + 4.0
        while p < hi:
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(p, 0, 0) if axis == 0 else (0, p, 0), plane_no=(1, 0, 0) if axis == 0 else (0, 1, 0))
            p += rnd.uniform(3.2, 5.0)
    ids = [bag.m("pave"), bag.m("pave2"), bag.m("pave3")]
    for f in bm.faces:
        f.material_index = rnd.choices(ids, (6, 3, 1))[0]
    done(bag, "pv_esplanade")


def beds(mp):
    """The planted plots below the platform: mottled earth and dry grass, grass tufts, olive trees and a low stone edge."""
    r = random.Random(31)
    seen = set()
    for a in mp.areas:
        p = a["p"]
        if not (a["k"] == "forest" and len(p) >= 3 and inside(ESPL, *city.centroid(p))):
            continue
        key = tuple(round(v) for v in city.centroid(p))          # the map lists some plots more than once
        if key in seen:
            continue
        seen.add(key)
        p = p if city.area(p) > 0 else p[::-1]
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        bag = Bag()
        bm = bag.bm
        try:
            bm.faces.new([bm.verts.new((q[0], q[1], 0.19)) for q in p])
        except ValueError:
            continue
        for axis, lo, hi in ((0, min(xs), max(xs)), (1, min(ys), max(ys))):
            c = lo + 1.5
            while c < hi:
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(c, 0, 0) if axis == 0 else (0, c, 0), plane_no=(1, 0, 0) if axis == 0 else (0, 1, 0))
                c += r.uniform(3.5, 5.5)
        ids = [bag.m(m) for m in ("earth", "earth2", "straw", "straw2")]
        for f in bm.faces:
            q = f.calc_center_median()
            v = math.sin(q.x * 0.21 + 2 * math.sin(q.y * 0.13)) + math.sin(q.y * 0.17) + r.uniform(-0.8, 0.8)
            f.material_index = ids[0 if v < -0.6 else 1 if v < 0.2 else 2 if v < 1.1 else 3]
        spot = lambda: (r.uniform(min(xs), max(xs)), r.uniform(min(ys), max(ys)))
        clear = lambda x, y, m: city.inside(p, x, y) and not inside(PLATFORM, x, y) and edge_dist(PLATFORM, x, y) > m
        area = abs(city.area(p))
        for _ in range(min(160, int(area / 14))):                  # tufts: three thin blades leaning apart
            x, y = spot()
            if not clear(x, y, 1.5):
                continue
            m = r.choice(("straw", "straw", "straw2"))
            for i in range(3):
                an, hh, w = r.uniform(0, 6.28), r.uniform(0.18, 0.42), r.uniform(0.1, 0.22)
                c, s = math.cos(an), math.sin(an)
                bag.face([V((x - c * w, y - s * w, 0.19)), V((x + c * w, y + s * w, 0.19)), V((x - s * 0.18, y + c * 0.18, 0.19 + hh))], m)
        olives = []
        for _ in range(int(area / 30)):
            x, y = spot()
            if len(olives) < area / 150 and clear(x, y, 5.0) and all(math.hypot(x - a_, y - b_) > 7 for a_, b_ in olives):
                olives.append((x, y))
                h = r.uniform(1.1, 1.6)
                prism_(bag, x, y, 0.1, h, 0.32, 0.2, 6, "trunk")
                for i in range(5):
                    an = i * 1.26 + r.uniform(-0.3, 0.3)
                    d = 0.0 if i == 0 else r.uniform(0.9, 1.5)
                    cx_, cy_, rr = x + d * math.cos(an), y + d * math.sin(an), r.uniform(0.9, 1.35)
                    zc = h + r.uniform(0.35, 0.9) + (0.6 if i == 0 else 0)
                    lathe(bag.bm, [(0.05, zc - rr * 0.62), (rr * 0.85, zc - rr * 0.3), (rr, zc + rr * 0.1), (rr * 0.6, zc + rr * 0.55), (0.05, zc + rr * 0.72)], cx_, cy_, n=7, mat=bag.m("olive" if i % 2 else "olive2"))
        for a_, b_ in zip(p, p[1:] + p[:1]):                      # the low edge, with gaps to walk in
            L = math.hypot(b_[0] - a_[0], b_[1] - a_[1])
            u = 0.0
            while u < L - 1.0:
                l = min(r.uniform(4.0, 7.0), L - u)
                x, y = a_[0] + (b_[0] - a_[0]) * (u + l / 2) / L, a_[1] + (b_[1] - a_[1]) * (u + l / 2) / L
                if not inside(PLATFORM, x, y) and edge_dist(PLATFORM, x, y) > 2 and r.random() > 0.18:
                    box_(bag, x, y, 0.1, r.uniform(0.5, 0.65), 0.42, l - 0.15, "stone2", math.degrees(math.atan2(b_[0] - a_[0], b_[1] - a_[1])))
                u += l
        done(bag, "pv_bed%d" % mp.areas.index(a))


def western_plaza():
    """The Western Wall Plaza: smooth pale paving, and stone faces where the ground stands higher round it."""
    bag = Bag()
    bm = bag.bm
    face_ = [(-87.7, -172.5), (-90.6, -158.2), (-96.3, -121.4)]            # the foot of the Western Wall, where the paving ends
    pts = [q for p in PLAZA for q in (face_ if p == (-92, -172) else [] if p == (-97, -121) else [p])]
    pts = pts if pf.signed_area(pts) > 0 else pts[::-1]
    bm.faces.new([bm.verts.new((x, y, PLAZA_Z + 0.17)) for x, y in pts])
    for axis, lo, hi in ((0, -179, -92), (1, -253, -121)):
        c = lo + 2.0
        while c < hi:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(c, 0, 0) if axis == 0 else (0, c, 0), plane_no=(1, 0, 0) if axis == 0 else (0, 1, 0))
            c += rnd.uniform(2.4, 3.6)
    ids = [bag.m("pave"), bag.m("pave2"), bag.m("pave3")]
    for f in bm.faces:
        f.material_index = rnd.choices(ids, (6, 3, 1))[0]
    done(bag, "pv_plaza")
    edge = Bag()
    for a_, b_ in zip(pts, pts[1:] + pts[:1]):
        a_, b_ = V((a_[0], a_[1], 0)), V((b_[0], b_[1], 0))
        L = (b_ - a_).length
        if min(a_.x, b_.x) > -100 and min(a_.y, b_.y) > -180 and max(a_.y, b_.y) < -118:      # the Western Wall itself
            continue
        t = (b_ - a_) / L
        n = V((t.y, -t.x, 0))                                     # outwards
        k = max(1, int(L / 4))
        for i in range(k):
            p0, p1 = a_ + t * (L * i / k), a_ + t * (L * (i + 1) / k)
            top = max(gz(q.x, q.y) for m in (2.0, 7.0, 13.0) for q in ((p0 + p1) / 2 + n * m,))
            if top > PLAZA_Z + 1.5:
                mid = (p0 + p1) / 2 + n * 1.2
                box_(edge, mid.x, mid.y, PLAZA_Z - 0.5, min(top, 4.4) + 0.6, L / k + 0.1, 2.4, "stone", math.degrees(math.atan2(n.x, n.y)))
    box_(edge, -97.2, -121.2, PLAZA_Z - 0.5, 4.6, 3.6, 3.6, "stone", 10.0)      # the corner where the Western Wall meets the north side
    done(edge, "wl_plaza_edge")


def build(mp):
    esplanade_paving(mp)
    beds(mp)
    western_plaza()
    platform()
    stairs()
    dome_of_the_chain()
    small_domes()
    aqsa()
    walls()
    minarets()
    churches()
    old_city(mp)
    graves()
    people()
