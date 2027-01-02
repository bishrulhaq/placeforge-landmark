"""Round the tower and on the horizon: the forecourt, the Auckland Harbour Bridge and Rangitoto (from elevation tiles)."""
import bmesh, json, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

HERE = os.path.dirname(os.path.abspath(__file__))
LAT, LON = -36.84846, 174.76222
BRIDGE = json.load(open(os.path.join(HERE, "map", "bridge.json")))      # the motorway's centre line on the map


def build(mp):
    sea = pf.sea_level()
    # Auckland Harbour Bridge: 1,020 m, main span 243.8 m, 43 m over high water. Steel truss on concrete piers.
    steel = mat("br_steel", (0.27, 0.30, 0.31), 0.6, 0.35)
    pier = mat("br_pier", (0.40, 0.38, 0.34), 0.85)
    deck = mat("br_deck", (0.07, 0.07, 0.075), 0.9)
    b = bmesh.new()
    L = [V((x, y, 0)) for x, y in BRIDGE["line"]]
    S = [0.0]
    for p, q in zip(L, L[1:]):
        S.append(S[-1] + (q - p).length)

    def at(s):
        for i in range(len(L) - 1):
            if s <= S[i + 1] or i == len(L) - 2:
                u = (s - S[i]) / (S[i + 1] - S[i])
                p = L[i].lerp(L[i + 1], u)
                d = (L[i + 1] - L[i]).normalized()
                return p, V((-d.y, d.x, 0))

    N = BRIDGE["spans"]                          # pier stations along the line, metres
    mid = (N[4] + N[5]) / 2

    def top(s):                                  # deck height over the sea: rises to the navigation span
        return lerp([(0, 9.0), (N[1], 20.0), (N[3], 37.0), (mid, 48.0), (N[6], 40.0), (N[-1], 22.0), (S[-1], 12.0)], s)

    def chord(s):                                # depth of truss below deck; the main span's top chord arches over it
        return lerp([(0, 3.0)] + [(x, 14.0 if 2 <= i <= 6 else 9.0) for i, x in enumerate(N)] + [(S[-1], 3.0)], s)

    def P(s, side, dz):
        p, n = at(s)
        return p + n * side + V((0, 0, sea + top(s) + dz))

    step = 14.0
    ss = [i * step for i in range(int(S[-1] / step) + 1)] + [S[-1]]
    loft(b, [[P(s, -21, -1.2), P(s, 21, -1.2), P(s, 21, 0.0), P(s, -21, 0.0)] for s in ss], 2)
    for side in (-21, 21):
        for s, t in zip(ss, ss[1:]):
            pf.beam(b, P(s, side, 0.9), P(t, side, 0.9), 0.5, mat=0)
    for s, t in zip(ss, ss[1:]):
        if N[0] - 1 <= s <= N[-1]:
            for side in (-12, 12):
                pf.beam(b, P(s, side, -chord(s)), P(t, side, -chord(t)), 1.4, mat=0)
                pf.beam(b, P(s, side, -1.2), P(s, side, -chord(s)), 0.8, mat=0)
                pf.beam(b, P(s, side, -1.2), P(t, side, -chord(t)), 0.7, mat=0) if int(s / step) % 2 else pf.beam(b, P(t, side, -1.2), P(s, side, -chord(s)), 0.7, mat=0)
    a0, a1 = N[3], N[6]                           # the high truss over the main span and its two side spans

    def rise(s):
        return lerp([(a0, 0.5), (N[4], 16.0), (mid, 12.0), (N[5], 16.0), (a1, 0.5)], s)

    sa = [a0 + (a1 - a0) * i / 40 for i in range(41)]
    for side in (-12, 12):
        for s, t in zip(sa, sa[1:]):
            pf.beam(b, P(s, side, rise(s)), P(t, side, rise(t)), 1.4, mat=0)
            pf.beam(b, P(s, side, 0), P(s, side, rise(s)), 0.7, mat=0)
            pf.beam(b, P(s, side, 0), P(t, side, rise(t)), 0.6, mat=0)
    for x in N:
        p, n = at(x)
        z1 = sea + top(x) - chord(x)
        for side in (-9, 9):
            c = p + n * side
            prism(b, (c.x, c.y, sea - 2), (c.x, c.y, z1), 3.4, 2.4, n=8, mat=1, cap=True)
        pf.beam(b, P(x, -13, -chord(x) - 0.8), P(x, 13, -chord(x) - 0.8), 2.6, 2.2, mat=1)
    done("br_harbour_bridge", b, [steel, pier, deck])
    # the forecourt under the legs
    pave = mat("fc_pave", (0.30, 0.27, 0.24), 0.85)
    g = bmesh.new()
    lathe(g, [(6.05, 0.18), (16.0, 0.18), (16.3, -0.8)], n=48)
    done("fc_forecourt", g, [pave], 0.0, (-3.1, -1.0))
    rangitoto()
    boats(mp)
    skybridge()


def rangitoto():
    """The shield volcano, 260 m, 11 km to the north east: its true shape from elevation data (map/rangitoto.json)."""
    D = json.load(open(os.path.join(HERE, "map", "rangitoto.json")))
    x0, y0, step, Z = D["x0"], D["y0"], D["step"], D["z"]
    sea = pf.sea_level()
    rock = mat("rg_bush", (0.022, 0.050, 0.026), 0.95)
    scoria = mat("rg_scoria", (0.050, 0.045, 0.038), 0.95)
    b = bmesh.new()
    ny, nx = len(Z), len(Z[0])
    v = [[b.verts.new((x0 + step * i, y0 + step * j, sea + Z[j][i] if Z[j][i] > 0.5 else sea - 3)) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            h = max(Z[j][i], Z[j][i + 1], Z[j + 1][i], Z[j + 1][i + 1])
            if h > 0.5:
                f = b.faces.new((v[j][i], v[j][i + 1], v[j + 1][i + 1], v[j + 1][i]))
                f.material_index = 1 if h > 215 else 0
                f.smooth = True
    for x in [q for q in b.verts if not q.link_faces]:
        b.verts.remove(x)
    done("rg_rangitoto", b, [rock, scoria])


def hull(bm, x, y, z, a, L, B, D, mh, ms):
    """A hull with a pointed bow: +a forward."""
    c, s = math.cos(a), math.sin(a)
    P = lambda u, v, w: V((x + u * c - v * s, y + u * s + v * c, z + w))
    out = [(-0.5, -0.42), (0.12, -0.5), (0.5, 0.0), (0.12, 0.5), (-0.5, 0.42)]
    loft(bm, [[P(u * L * 0.92, v * B * 0.75, -0.3) for u, v in out], [P(u * L, v * B, D) for u, v in out]], mh)
    return P


def sailboat(bm, x, y, z, a, k, rnd, sails=False):
    L, B = 10.5 * k, 3.1 * k
    P = hull(bm, x, y, z, a, L, B, 1.0 * k, 0 if rnd < 0.8 else 1, 0)
    loft(bm, [[P(u * k, v * k, w * k) for u, v in ((-2.2, -0.9), (1.2, -0.7), (1.2, 0.7), (-2.2, 0.9))] for w in (1.0, 1.55)], 0)
    top = 13.0 * k + rnd * 2.5
    prism(bm, P(0.6 * k, 0, 1.0 * k), P(0.6 * k, 0, top), 0.09, 0.05, n=4, mat=2)
    pf.beam(bm, P(0.6 * k, 0, 2.3 * k), P(-3.6 * k, 0, 2.2 * k), 0.14, mat=2)
    if sails:
        for q in ((P(0.5 * k, 0, 2.5 * k), P(-3.6 * k, 0.5, 2.4 * k), P(0.55 * k, 0, top - 0.4)), (P(0.75 * k, 0, 1.6 * k), P(4.6 * k, 0, 1.3 * k), P(0.65 * k, 0, top - 1.5))):
            bm.faces.new([bm.verts.new(p) for p in q]).material_index = 0
    else:
        pf.beam(bm, P(0.4 * k, 0, 2.5 * k), P(-3.4 * k, 0, 2.4 * k), 0.34, mat=1 if rnd < 0.6 else 0)     # the furled sail


def boats(mp):
    sea = pf.sea_level()
    white = mat("yt_white", (0.75, 0.75, 0.72), 0.4)
    blue = mat("yt_blue", (0.02, 0.06, 0.18), 0.5)
    alu = mat("yt_alu", (0.55, 0.56, 0.57), 0.35, 0.5)
    wood = mat("yt_pontoon", (0.22, 0.19, 0.15), 0.85)
    glass = mat("yt_glass", (0.02, 0.03, 0.04), 0.1, 0.4, (1.0, 0.75, 0.45), 1.0)
    rnd = __import__("random").Random(7)
    wet = lambda x, y, r: all(mp.in_water(x + dx, y + dy) for dx in (-r, 0, r) for dy in (-r, 0, r))
    taken = []

    def free(x, y, r):
        if any((x - a) ** 2 + (y - b) ** 2 < r * r for a, b in taken):
            return False
        taken.append((x, y))
        return True

    b = bmesh.new()
    # Viaduct and the inner harbour: moored beside the mapped pontoons
    for a in mp.areas:
        if a["k"] != "pier":
            continue
        pts = a["p"]
        for p, q in zip(pts, pts[1:] + pts[:1]):
            d = math.dist(p, q)
            if d < 9:
                continue
            tx, ty = (q[0] - p[0]) / d, (q[1] - p[1]) / d
            s = 3.0
            while s < d - 2:
                for side in (-1, 1):
                    nx, ny = -ty * side, tx * side
                    x, y = p[0] + tx * s + nx * 6.8, p[1] + ty * s + ny * 6.8
                    k = rnd.uniform(0.75, 1.15)
                    if rnd.random() < 0.75 and wet(x, y, 2.5) and wet(x + nx * 4, y + ny * 4, 1.0) and free(x, y, 4.6):
                        sailboat(b, x, y, max(sea, pf.gz(x, y, "z")), math.atan2(-ny, -nx), k, rnd.random())
                s += 9.0
    near = len(taken)
    pf.log("boats: viaduct water level %.2f, sea %.2f" % (pf.gz(-330, 480, "z"), sea))
    # Westhaven marina: rows of finger berths behind its breakwater, beside the southern end of the bridge
    ang = math.radians(35)
    ux, uy, vx, vy = math.cos(ang), math.sin(ang), -math.sin(ang), math.cos(ang)
    for j in range(-6, 7):
        for i in range(-36, 37):
            x = -1250 + ux * i * 9.5 + vx * j * 56
            y = 1180 + uy * i * 9.5 + vy * j * 56
            if abs(x + 1250) > 430 or abs(y - 1180) > 360 or not wet(x, y, 12):
                continue
            pf.beam(b, (x - ux * 4.75, y - uy * 4.75, max(sea, pf.gz(x, y, "z")) + 0.35), (x + ux * 4.75, y + uy * 4.75, max(sea, pf.gz(x, y, "z")) + 0.35), 2.0, 0.5, mat=3)
            for side in (-1, 1):
                if rnd.random() < 0.8:
                    sailboat(b, x + vx * side * 7.2 + ux * 1.4, y + vy * side * 7.2 + uy * 1.4, max(sea, pf.gz(x, y, "z")), ang + side * math.pi / 2, rnd.uniform(0.75, 1.1), rnd.random())
                    taken.append((x, y))
    done("yt_moored", b, [white, blue, alu, wood])
    pf.log("boats: %d by the pontoons, %d at Westhaven" % (near, len(taken) - near))

    def course(name, make, pts, speed, s0):
        m = bmesh.new()
        make(m)
        o = done(name, m, [white, blue, alu, glass])
        pts = [(float(x), float(y), sea) for x, y in pts]
        bad = [(round(x0 + (x1 - x0) * t / 20), round(y0 + (y1 - y0) * t / 20)) for (x0, y0, _), (x1, y1, _) in zip(pts, pts[1:]) for t in range(21)
               if not mp.in_water(x0 + (x1 - x0) * t / 20, y0 + (y1 - y0) * t / 20)]
        if bad:
            pf.log("boat course %s leaves the water at %s" % (name, bad[:4]))
        pf.ride(o, pts, "loop", speed=speed, s0=s0, water=True)

    def ferry(m):
        for side in (-3.4, 3.4):                                   # a harbour catamaran
            hull(m, 0, side, 0.0, 0.0, 30.0, 2.8, 2.0, 1, 1)
        box(m, -14, -5, 10, 5, 2.0, 2.5, 0)
        box(m, -13, -4.6, 8, 4.6, 2.5, 4.6, 0)
        box(m, -12.6, -4.66, 7.6, 4.66, 3.1, 4.1, 3)
        box(m, -6, -3.4, 4, 3.4, 4.6, 6.4, 0)
        box(m, -5.8, -3.46, 4.06, 3.46, 5.1, 5.9, 3)
        prism(m, (-8, 0, 4.6), (-8, 0, 9.0), 0.2, 0.1, n=6, mat=2)

    for i, (path, speed, s0) in enumerate(BRIDGE_COURSES["ferry"]):
        course("fy_ferry%d" % i, ferry, path, speed, s0)
    for i, (path, speed, s0) in enumerate(BRIDGE_COURSES["sail"]):
        course("yt_sail%d" % i, lambda m, i=i: sailboat(m, 0, 0, 0, 0.0, 1.0 + 0.04 * (i % 3), (i % 7) / 7, True), path, speed, s0)


# closed courses out in the harbour (x east, y north): the Devonport and Half Moon Bay runs, and yachts off Westhaven
def _oval(cx, cy, a, b, tilt, n=24):
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    pts = [(cx + a * math.cos(2 * math.pi * i / n) * c - b * math.sin(2 * math.pi * i / n) * s, cy + a * math.cos(2 * math.pi * i / n) * s + b * math.sin(2 * math.pi * i / n) * c) for i in range(n)]
    return pts + pts[:1]


BRIDGE_COURSES = {"ferry": [(_oval(680, 1500, 520, 70, 72), 8.0, 0), (_oval(1250, 1300, 750, 90, -12), 9.0, 500)],
                  "sail": [(_oval(-150, 1500, 260, 130, 20), 3.0, 0), (_oval(150, 1850, 320, 150, -25), 3.5, 700), (_oval(-500, 1900, 200, 110, 40), 2.5, 300),
                           (_oval(150, 2300, 260, 110, 10), 3.2, 900), (_oval(-700, 2250, 240, 120, -15), 2.8, 100), (_oval(500, 2500, 300, 160, 55), 3.0, 450)]}


def skybridge():
    """The enclosed footbridge between the SkyCity buildings beside the tower foot. It is modelled here because the
    map's outline is a part in the air, which the engine gives a roof edge with nothing under it."""
    pts = [(-90.6, -20.2), (-63.0, -30.0), (-58.4, -31.0), (-57.0, -27.2), (-61.0, -26.0), (-87.0, -17.0), (-91.0, -16.0)]
    g = min(pf.gz(x, y) for x, y in pts)
    frame = mat("br_sky_frame", (0.40, 0.39, 0.36), 0.7)
    glass = mat("br_sky_glass", (0.035, 0.065, 0.09), 0.15)
    b = bmesh.new()

    def slab(z0, z1, m):
        lo = [b.verts.new((x, y, g + z0)) for x, y in pts]
        hi = [b.verts.new((x, y, g + z1)) for x, y in pts]
        n = len(pts)
        for f in [lo[::-1], hi] + [[lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]] for i in range(n)]:
            b.faces.new(f).material_index = m
    slab(9.6, 10.4, 0)
    slab(10.4, 12.6, 1)
    slab(12.6, 13.2, 0)
    for x, y in pts:
        pf.beam(b, (x, y, g + 10.4), (x, y, g + 12.6), 0.25, mat=0)
    done("fc_skybridge", b, [frame, glass])
