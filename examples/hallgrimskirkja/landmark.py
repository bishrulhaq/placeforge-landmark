"""Hallgrimskirkja, Reykjavik. Tower 74.5 m (Wikipedia, Skyscraper Center). Local +y points out of the front door; the nave runs back.
Proportions of the stepped wings, the belfry and the nave read off refs/."""
import bmesh, json, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

H = 74.5
P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "place.json")))["landmark"]
BEAR, AT = float(P.get("bearing", 315)), tuple(P.get("front", (0.0, 0.0)))      # AT: the middle of the tower
KEEP_OUT = [(AT[0], AT[1], 24.0)]


def pointed(bm, x, y, z0, w, h, d, mat, axis="y"):
    """A tall pointed window, a thin slab proud of the wall."""
    pts = [(-w / 2, 0), (w / 2, 0), (w / 2, h * 0.86), (0, h), (-w / 2, h * 0.86)]
    if axis == "y":
        loft(bm, [[V((x + a, y, z0 + b)) for a, b in pts], [V((x + a, y + d, z0 + b)) for a, b in pts]], mat)
    else:
        loft(bm, [[V((x, y + a, z0 + b)) for a, b in pts], [V((x + d, y + a, z0 + b)) for a, b in pts]], mat)


def build(mp):
    conc = mat("hk_concrete", (0.64, 0.615, 0.55), 0.8, 0.0, (1.0, 0.88, 0.70), 0.11)
    glass = mat("hk_glass", (0.05, 0.07, 0.09), 0.15, 0.2, (1.0, 0.74, 0.42), 1.0)
    roof = mat("hk_roof", (0.045, 0.05, 0.055), 0.85, 0.0)
    pave = mat("hk_pave", (0.215, 0.215, 0.215), 0.9)
    dark = mat("hk_dark", (0.06, 0.06, 0.07), 0.6)
    b = bmesh.new()
    # tower shaft with corner ribs (cc_01): clocks high up, a ring of open arches, then the tall ribbed spire
    box(b, -5.0, -5.0, 5.0, 5.0, -0.5, 48.0, 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            hip(b, sx * 4.8, sy * 4.8, 2.5, 2.5, -0.5, 47.5, 1.9, 1.9, 0)
            hip(b, sx * 4.8, sy * 4.8, 1.9, 1.9, 47.5, 51.0, 0.1, 0.1, 0)
    for k in range(5):                                             # ribs up each face
        u = -3.2 + 1.6 * k
        top = 41.0 if k in (1, 2, 3) else 47.0
        for s in (-1, 1):
            hip(b, u, s * 5.2, 0.6, 0.9, 0, top, 0.5, 0.6, 0)
            hip(b, s * 5.2, u, 0.9, 0.6, 0, top, 0.6, 0.5, 0)
    for s in (-1, 1):                                              # clock faces
        prism(b, (0, s * 5.0, 44.2), (0, s * 5.55, 44.2), 1.75, n=32, mat=0, cap=True)
        prism(b, (s * 5.0, 0, 44.2), (s * 5.55, 0, 44.2), 1.75, n=32, mat=0, cap=True)
        prism(b, (0, s * 5.5, 44.2), (0, s * 5.65, 44.2), 1.45, n=32, mat=5, cap=True)
        prism(b, (s * 5.5, 0, 44.2), (s * 5.65, 0, 44.2), 1.45, n=32, mat=5, cap=True)
        for k in range(12):                                        # bars for the hours, longer at 12, 3, 6 and 9 (cc_01)
            u = V((math.sin(math.radians(30 * k)), 0, math.cos(math.radians(30 * k))))
            r0, wd = (0.85, 0.16) if k % 3 == 0 else (1.05, 0.12)
            for turn, c in ((lambda v: v, V((0, s * 5.68, 44.2))), (lambda v: V((0, v.x, v.z)), V((s * 5.68, 0, 44.2)))):
                pf.beam(b, c + turn(u) * r0, c + turn(u) * 1.40, wd, 0.06, mat=4)
    octa = lambda r0, z: [pol(r0, 22.5 + 45 * i, z) for i in range(8)]
    loft(b, [octa(5.1, 48.0), octa(4.9, 54.5)], 0)
    for i in range(16):
        a = 22.5 * i
        n, t = pol(1, a), pol(1, a + 90)
        c = n * (4.72 if i % 2 == 0 else 4.95)
        if i % 2 == 0:
            pts = [(-0.75, 48.6), (0.75, 48.6), (0.75, 52.6), (0, 54.0), (-0.75, 52.6)]
            loft(b, [[c + n * d + t * u + V((0, 0, z)) for u, z in pts] for d in (-0.1, 0.16)], 1)
    # the spire (cc_01): ring on ring of pointed concrete columns, each ring a step further in, alternate columns a step higher
    prof = [(47.5, 5.5), (54.5, 4.95), (60.0, 3.75), (66.0, 2.35), (71.0, 0.95), (72.6, 0.5)]
    core = [(54.4, 4.3), (60.0, 3.2), (66.0, 1.9), (71.6, 0.5)]
    loft(b, [octa(r, z) for z, r in core], 0)
    z, k = 53.6, 0
    while z < 71.0:
        rr = lerp(prof, z)
        m = 16 if z < 63 else 12 if z < 68 else 8
        step = 2.05 - 0.05 * k
        for i in range(m):
            a = 360 / m * (i + 0.5 * (k % 2))
            w = 2 * math.pi * rr / m * 0.50
            up = 0.75 if i % 2 else 0.0
            c = pol(rr * 0.93, a)
            prism(b, c + V((0, 0, z - 1.2)), c + V((0, 0, z + step + up)), w, w * 0.96, 6, 0, False)
            prism(b, c + V((0, 0, z + step + up)), c * 0.97 + V((0, 0, z + step + up + 0.38)), w * 0.96, 0.10, 6, 0, False)
        z += step
        k += 1
    for i in range(20):                                            # tall columns round the belfry, standing on the shaft
        a = 18 * i + 9
        c = pol(5.35, a)
        if abs(c.x) < 5.5 and abs(c.y) < 5.5:
            prism(b, c + V((0, 0, 46.5)), c + V((0, 0, 53.4 + (i % 2) * 1.0)), 0.36, 0.34, 6, 0, False)
            prism(b, c + V((0, 0, 53.4 + (i % 2) * 1.0)), c + V((0, 0, 54.5 + (i % 2) * 1.0)), 0.34, 0.03, 6, 0, False)
    pf.beam(b, (0, 0, 71.0), (0, 0, H), 0.26, mat=0)
    pf.beam(b, (-0.8, 0, 73.4), (0.8, 0, 73.4), 0.24, mat=0)
    # front: tall window over the door
    pointed(b, 0, 5.7, 9.5, 3.2, 17.0, 0.3, 1)
    for u in (-0.55, 0.55):
        box(b, u - 0.1, 5.9, u + 0.1, 6.15, 9.5, 24.0, 0)
    pointed(b, 0, 5.9, 0.0, 4.2, 7.2, 0.35, 4)
    # the basalt-column wings: each column shorter and further out, sweeping forward a little
    n = 16
    for s in (-1, 1):
        for i in range(n):
            t = (i + 0.5) / n
            x = s * (5.9 + 16.4 * t)
            h = 4.4 + 41.0 * (1 - t) ** 2.5
            w = 1.12
            y = 3.4 + 8.5 * t * t
            # the wall sweeps down in one curve; a round column stands on its front at every step
            hh = lambda q: 4.4 + 41.0 * (1 - q) ** 2.5
            xi, xo, hi, ho = x - s * 0.52, x + s * 0.52, hh(i / n) - 0.6, hh((i + 1) / n) - 0.6
            foot = [(xi, y - 2.3), (xo, y - 2.3), (xo, y), (xi, y)]
            loft(b, [[V((p, q, -0.5)) for p, q in foot][::s], [V((xi, y - 2.3, hi)), V((xo, y - 2.3, ho)), V((xo, y, ho)), V((xi, y, hi))][::s]], 0)
            yb = -6.5                                              # the wing is a deep block under a dark roof that sweeps down with the columns
            body = [(xi, yb), (xo, yb), (xo, y - 2.0), (xi, y - 2.0)]
            zi, zo = min(hi - 1.4, 24.0), min(ho - 1.4, 24.0)
            loft(b, [[V((p, q, -0.5)) for p, q in body][::s], [V((xi, yb, zi)), V((xo, yb, zo)), V((xo, y - 2.0, zo)), V((xi, y - 2.0, zi))][::s]], 0)
            f = b.faces.new([b.verts.new(v) for v in [V((xi, yb - 0.2, zi + 0.12)), V((xo, yb - 0.2, zo + 0.12)), V((xo, y - 1.9, zo + 0.12)), V((xi, y - 1.9, zi + 0.12))][::s]])
            f.material_index, f.smooth = 2, True
            loft(b, [[V((x + w * 0.56 * math.cos(math.pi / 4 * k), y + w * 0.56 * math.sin(math.pi / 4 * k), z)) for k in range(8)] for z in (-0.5, h + 0.2)], 0)
    # nave: high gabled hall with pointed windows between buttress fins; round choir at the far end
    L0, L1, W, E, R = -5.0, -47.0, 9.2, 19.5, 28.5
    box(b, -W, L1, W, L0, -0.5, E, 0)
    for s in (-1, 1):
        b2 = [V((s * W * 1.03, L0, E - 0.3)), V((0, L0, R)), V((0, L1, R)), V((s * W * 1.03, L1, E - 0.3))]
        f = b.faces.new([b.verts.new(p) for p in (b2 if s > 0 else b2[::-1])])
        f.material_index = 2
    loft(b, [[V((-W, L1, E)), V((W, L1, E)), V((0, L1, R))], [V((-W, L1 + 0.3, E)), V((W, L1 + 0.3, E)), V((0, L1 + 0.3, R))]], 0)
    m = 11
    for i in range(m + 1):
        y = L0 - 1.0 + (L1 - L0 + 1.0) * i / m
        for s in (-1, 1):
            hip(b, s * (W + 0.5), y, 2.0, 0.8, -0.5, E + 1.2, 1.0, 0.7, 0)
            hip(b, s * (W + 0.3), y, 1.0, 0.7, E + 1.2, E + 3.4, 0.1, 0.1, 0)
            if i < m:
                pointed(b, s * W - (0.12 if s < 0 else 0), y + (L1 - L0) / m / 2, 4.0, 1.5, 13.0, 0.12, 1, "x")
    for s in (-1, 1):                                              # low side aisles by the tower
        box(b, s * 9 - 5.5, -16, s * 9 + 5.5, 0, -0.5, 7.0, 0)
        for y in (-13.5, -10, -6.5, -3):
            pointed(b, s * 14.5 - (0.12 if s < 0 else 0), y, 1.2, 1.2, 4.6, 0.12, 1, "x")
    lathe(b, [(W, -0.5), (W, 17.5)], 0, L1, 24, 0, False, 180, 360)
    lathe(b, [(W + 0.3, 17.4), (W * 0.93, 20.4), (W * 0.72, 23.2), (W * 0.4, 25.4), (0.05, 26.2)], 0, L1, 24, 2, True, 180, 360)
    for a in range(195, 360, 30):
        q = pol(W, a)
        hip(b, q.x, L1 + q.y, 1.2, 1.2, -0.5, 18.8, 0.7, 0.7, 0)
    # the square in front: grey setts with a pale lattice of crossed bands (cc_01)
    loft(b, [[V((x * k, y + dy, zz)) for x, y in ((-13, 6.5), (13, 6.5), (27, 44), (-27, 44))] for zz, k, dy in ((-0.4, 1.01, 0), (0.14, 1.0, 0))], 3)
    half = lambda y: 13 + 14 * (y - 6.5) / 37.5
    for i in range(7):
        y = 9.0 + 5.4 * i
        pf.beam(b, V((-half(y) + 0.5, y, 0.17)), V((half(y) - 0.5, y, 0.17)), 0.55, 0.08, mat=6)
        for j in range(-5, 6):
            x = 5.4 * j
            if abs(x) < half(y) - 1.6:
                if i < 6:
                    pf.beam(b, V((x, y, 0.17)), V((x, y + 5.4, 0.17)), 0.55, 0.08, mat=6)
                for d in (-1, 1):
                    pf.beam(b, V((x - 1.3, y - 1.3 * d, 0.18)), V((x + 1.3, y + 1.3 * d, 0.18)), 0.4, 0.08, mat=6)
    # the explorer's statue on its ship's-prow plinth, small, in front
    hip(b, 0, 46, 3.4, 5.0, 0, 3.4, 1.6, 2.4, 0)
    hip(b, 0, 46, 1.0, 1.0, 3.4, 6.4, 0.5, 0.5, 4)
    done("hk_church", b, [conc, glass, roof, pave, dark, mat("hk_clock", (0.82, 0.82, 0.80), 0.5, 0.0, (1.0, 0.95, 0.85), 1.0), mat("hk_band", (0.56, 0.55, 0.51), 0.9)], BEAR, AT)
    # the hands of the four dials, modelled at 12; pf.clock turns them to Reykjavik time
    a = -math.radians(BEAR)
    world = lambda v: (AT[0] + v[0] * math.cos(a) - v[1] * math.sin(a), AT[1] + v[0] * math.sin(a) + v[1] * math.cos(a), v[2])
    for i, n in enumerate((V((0, 1, 0)), V((0, -1, 0)), V((1, 0, 0)), V((-1, 0, 0)))):
        hands = []
        for name, length, width, off in (("hour", 0.82, 0.20, 5.76), ("minute", 1.22, 0.13, 5.84)):
            hb = bmesh.new()
            c = n * off + V((0, 0, 44.2))
            pf.beam(hb, c - V((0, 0, 0.25)), c + V((0, 0, length)), width, 0.06, mat=0)
            hands.append(done("hk_%s%d" % (name, i), hb, [dark], BEAR, AT))
        q = world((n.x, n.y, 0))
        pf.clock(hands[0], hands[1], world(n * 5.8 + V((0, 0, 44.2))), (q[0] - AT[0], q[1] - AT[1], 0.0))
    return {"height": H}
