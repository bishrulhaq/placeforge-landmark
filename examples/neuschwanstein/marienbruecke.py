"""Marienbruecke over the Poellat gorge: 35 m of white-painted iron, a three-hinged spandrel-braced arch with a timber deck.

Where it stands: OpenStreetMap's line (-36.2, -283.2) to (-7.6, -290.6) and the 1 m survey ground of both landings, which lie
at 25.4 to 26.0 m (west path) and 25.4 to 26.0 m (east path) over the upper court. The deck is set level between them at
25.3 m. The pool under the fall is at about -58 m, so the deck stands some 83 m over the water; published figures are 90 m
over the gorge and 35 m of length (Bavarian state government, 2022).
Shape: read off two photos taken from the castle (2014, 2016): nine panels, the hinge at the fourth vertical from the east,
the western foot on a concrete block with a small inspection platform, lattice railings in three fields a panel."""
import math
import pf_core as pf
from kit import B, material

W_END, E_END, DECK, LENGTH = (-42.35, -281.95), (-8.47, -290.75), 25.3, 35.0
HALF = 1.25                                               # half the width between the railings (estimated from people on the deck)
DEPTH = [4.15, 3.20, 2.15, 1.37, 0.73, 0.44, 0.73, 1.30, 2.05, 3.20]      # deck underside to the bottom chord at each vertical, from the west
RAIL = 1.20


def _axes():
    dx, dy = E_END[0] - W_END[0], E_END[1] - W_END[1]
    L = math.hypot(dx, dy)
    return (dx / L, dy / L), (-dy / L, dx / L)            # along (to the east), across (to the north, towards the castle)


T, N = _axes()
MID = ((W_END[0] + E_END[0]) / 2, (W_END[1] + E_END[1]) / 2)


def at(s, d, z):
    """s metres along from the west foot, d metres across (+ towards the castle), z over the deck."""
    x0, y0 = MID[0] - T[0] * LENGTH / 2, MID[1] - T[1] * LENGTH / 2
    return (x0 + T[0] * s + N[0] * d, y0 + T[1] * s + N[1] * d, DECK + z)


def bar(b, p, q, w, h, mat, ends=True):
    """A straight bar of w (across) by h (in its own upright plane) from p to q, both (s, d, z)."""
    ds, dd, dz = (q[i] - p[i] for i in range(3))
    L = math.sqrt(ds * ds + dd * dd + dz * dz)
    t = (ds / L, dd / L, dz / L)
    if abs(t[1]) > 0.9:                                    # a cross member
        a, u = (1, 0, 0), (0, 0, 1)
    else:
        a = (0, 1, 0)
        u = (-t[2], 0, t[0])
        m = math.hypot(u[0], u[2])
        u = (u[0] / m, 0, u[2] / m)
    c = [[tuple(o[i] + a[i] * w / 2 * e + u[i] * h / 2 * f for i in range(3)) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for o in (p, q)]
    P = [[at(*k) for k in r] for r in c]
    for i in range(4):
        j = (i + 1) % 4
        b.f([P[0][i], P[0][j], P[1][j], P[1][i]], mat)
    if ends:
        b.f(P[0][::-1], mat)
        b.f(P[1], mat)


def build(mp=None):
    material("bridge_iron", (228, 231, 229), 0.55, 0.0, name="nsw_bridge_iron_white")
    material("bridge_iron_d", (176, 181, 180), 0.6, 0.0, name="nsw_bridge_iron_grey")
    material("bridge_planks", (150, 128, 100), 0.85, name="nsw_bridge_timber")
    material("bridge_block", (138, 137, 131), 0.9, name="nsw_bridge_concrete")
    b = B("nb_marienbruecke")
    n = len(DEPTH) - 1
    step = LENGTH / n
    S = [i * step for i in range(n + 1)]
    under = -0.42                                          # underside of the edge beam
    hinge = min(range(n + 1), key=lambda i: DEPTH[i])
    for d in (-HALF + 0.08, HALF - 0.08):                  # the two trusses
        bar(b, (-0.3, d, -0.31), (LENGTH + 0.3, d, -0.31), 0.16, 0.22, "bridge_iron")
        for i, s in enumerate(S):
            zb = under - DEPTH[i]
            bar(b, (s, d, -0.2), (s, d, zb), 0.16, 0.17, "bridge_iron")
            b.f([at(s + a, d + e, zb + c) for a, e, c in ((-.3, .1, -.16), (.3, .1, -.16), (.3, .1, .2), (-.3, .1, .2))], "bridge_iron")      # gusset plates
            b.f([at(s + a, d - e, zb + c) for a, e, c in ((-.3, .1, .2), (.3, .1, .2), (.3, .1, -.16), (-.3, .1, -.16))], "bridge_iron")
        for i in range(n):
            z0, z1 = under - DEPTH[i], under - DEPTH[i + 1]
            for off, m in ((0.0, "bridge_iron"), (-0.20, "bridge_iron_d")):      # the arch rib: two flanges with a gap
                bar(b, (S[i], d, z0 + off), (S[i + 1], d, z1 + off), 0.24, 0.11, m)
            if i < hinge:                                  # diagonals fall from the outer top corner to the inner foot
                bar(b, (S[i] + .1, d, -0.40), (S[i + 1], d, z1 + .1), 0.10, 0.13, "bridge_iron", False)
            else:
                bar(b, (S[i + 1] - .1, d, -0.40), (S[i], d, z0 + .1), 0.10, 0.13, "bridge_iron", False)
    for i, s in enumerate(S):                              # between the trusses: cross beams, struts, wind bracing
        zb = under - DEPTH[i]
        bar(b, (s, -HALF + .1, zb), (s, HALF - .1, zb), 0.10, 0.12, "bridge_iron_d", False)
        if DEPTH[i] > 1.2:
            bar(b, (s, -HALF + .1, -0.45), (s + .02, HALF - .1, zb + .1), 0.05, 0.06, "bridge_iron_d", False)
            bar(b, (s + .06, HALF - .1, -0.45), (s + .08, -HALF + .1, zb + .1), 0.05, 0.06, "bridge_iron_d", False)
        if i < n:
            z1 = under - DEPTH[i + 1]
            P = [at(*q) for q in ((s, -HALF + .1, zb - .02), (s + step, HALF - .1, z1 - .02), (s + step - .1, HALF - .1, z1 - .02), (s, -HALF + .2, zb - .02))]
            b.f(P, "bridge_iron_d")
            P = [at(*q) for q in ((s, HALF - .1, zb - .02), (s + step, -HALF + .1, z1 - .02), (s + step - .1, -HALF + .1, z1 - .02), (s, HALF - .2, zb - .02))]
            b.f(P, "bridge_iron_d")
    k = int(LENGTH / 0.97)
    for i in range(k + 1):                                 # joists showing under the deck's edge
        s = LENGTH * i / k
        bar(b, (s, -HALF - .10, -0.17), (s, HALF + .10, -0.17), 0.10, 0.14, "bridge_iron_d")
    a0, a1 = -3.2, LENGTH + 3.6                            # the deck runs on to both paths
    for i in range(int((a1 - a0) / 0.24)):                 # planks
        s = a0 + (i + .5) * 0.24
        P = [(s - .108, -HALF - .06), (s + .108, -HALF - .06), (s + .108, HALF + .06), (s - .108, HALF + .06)]
        z = 0.004 * ((i * 7) % 5)
        b.f([at(*q, z) for q in P], "bridge_planks")
    for d0, d1 in ((-HALF - .07, -HALF - .03), (HALF + .03, HALF + .07)):          # the planks' edge board, light timber in the photos
        P = [(a0, d0), (a1, d0), (a1, d1), (a0, d1)]
        b.f([at(*q, 0.10) for q in P], "bridge_planks")
        b.f([at(*q, -0.10) for q in P[::-1]], "bridge_planks")
        for (p, q) in zip(P, P[1:] + P[:1]):
            b.f([at(*p, -0.10), at(*q, -0.10), at(*q, 0.10), at(*p, 0.10)], "bridge_planks")
    b.f([at(*q, -0.09) for q in ((a0, HALF), (a1, HALF), (a1, -HALF), (a0, -HALF))], "bridge_planks")
    # railings: posts at every third of a panel, two rails, a diamond lattice
    m = 3 * n
    f = LENGTH / m
    for d in (-HALF, HALF):
        bar(b, (a0, d, RAIL), (a1, d, RAIL), 0.09, 0.07, "bridge_iron")
        bar(b, (a0, d, RAIL - .13), (a1, d, RAIL - .13), 0.04, 0.035, "bridge_iron")
        bar(b, (a0, d, 0.13), (a1, d, 0.13), 0.05, 0.05, "bridge_iron")
        for i in range(-2, m + 3):
            s = i * f
            main = i % 3 == 0 and 0 <= i <= m
            bar(b, (s, d, -0.30 if 0 <= i <= m else -0.05), (s, d, RAIL + (.06 if main else 0)), 0.09 if main else 0.05, 0.12 if main else 0.05, "bridge_iron")
            if i == m + 2:
                break
            z0, z1 = 0.15, RAIL - .14
            H, c = z1 - z0, 4                              # four bars each way in a field
            for q in range(-c, c):
                u0, u1 = q / c * f, q / c * f + H          # 45 degrees, clipped to the field
                lo, hi = max(u0, 0.0), min(u1, f)
                if hi - lo < 0.06:
                    continue
                za, zb = z0 + (lo - u0), z0 + (hi - u0)
                e = 0.017                                  # the page rounds to 1/64 m: nothing thinner than two steps
                bar(b, (s + lo, d - e, za), (s + hi, d - e, zb), 0.033, 0.034, "bridge_iron", False)
                bar(b, (s + f - lo, d + e, za), (s + f - hi, d + e, zb), 0.033, 0.034, "bridge_iron", False)
    # feet: a concrete block with an inspection platform in the west, rock-cut bearings in the east, abutments under both ends
    def block(s0, s1, d0, d1, z0, z1, mat="bridge_block"):
        P = [(s0, d0), (s1, d0), (s1, d1), (s0, d1)]
        b.f([at(*q, z1) for q in P], mat)
        b.f([at(*q, z0) for q in P[::-1]], mat)
        for (p, q) in zip(P, P[1:] + P[:1]):
            b.f([at(*p, z0), at(*q, z0), at(*q, z1), at(*p, z1)], mat)
    foot_w, foot_e = under - DEPTH[0], under - DEPTH[-1]
    block(-1.6, 0.45, -HALF - .45, HALF + .45, foot_w - 2.3, foot_w - .12)
    block(LENGTH - .45, LENGTH + 1.8, -HALF - .35, HALF + .35, foot_e - 1.4, foot_e - .12)
    for s0, s1, z in ((-3.2, -0.75, -5.5), (LENGTH + .75, LENGTH + 3.6, -5.5)):   # abutments under the deck, down into the rock
        block(s0, s1, -HALF - .15, HALF + .15, z, -0.11)
    zp = foot_w - 1.9                                      # the platform: a grating on brackets with a rail
    block(0.45, 2.5, -HALF - .3, HALF + .3, zp - .1, zp, "bridge_iron_d")
    for d in (-HALF - .3, HALF + .3):
        for z in (0.55, 1.1):
            bar(b, (0.45, d, zp + z), (2.5, d, zp + z), 0.05, 0.05, "bridge_iron")
        for s in (0.5, 1.5, 2.47):
            bar(b, (s, d, zp), (s, d, zp + 1.1), 0.05, 0.05, "bridge_iron")
    for z in (0.55, 1.1):
        bar(b, (2.47, -HALF - .3, zp + z), (2.47, HALF + .3, zp + z), 0.05, 0.05, "bridge_iron")
    visitors(b)
    o = b.done()
    o["pf_cantilever"] = True                              # a span over an 80 m gorge: nothing under it is right
    k = clear(mp) if mp is not None else 0
    pf.log("marienbruecke: %d faces, deck at %.1f m, %.0f m over the gorge floor; %d trees moved out of its way" % (len(o.data.polygons), DECK, DECK - min(pf.gz(*at(s, 0, 0)[:2]) for s in range(4, 31, 2)), k))
    return [o]


def visitors(b):
    """People at the railings: every photo of the bridge in summer shows a row of them, most looking at the castle."""
    import random
    rng = random.Random(1866)
    coats = [(178, 52, 48), (52, 84, 140), (214, 172, 62), (226, 224, 218), (44, 48, 56), (74, 122, 88), (204, 120, 70), (120, 150, 188)]
    for i, c in enumerate(coats):
        material("visitor_%d" % i, c, 0.85, name="nsw_visitor_coat_%d" % i)
    material("visitor_skin", (214, 168, 138), 0.7, name="nsw_visitor_skin")
    material("visitor_hair", (70, 50, 38), 0.8, name="nsw_visitor_hair")
    material("visitor_legs", (54, 60, 78), 0.85, name="nsw_visitor_legs")
    for side, count in ((1, 17), (-1, 6)):
        s = 1.6
        for i in range(count):
            s += rng.uniform(.75, 3.0) if side > 0 else rng.uniform(3.0, 7.0)
            if s > LENGTH - 1.2:
                break
            if side > 0 and 11.2 < s < 14.6:              # the page's own view stands here
                s = 14.7
            k = rng.uniform(.9, 1.06)
            x, y, z = at(s, side * (HALF - .42), 0.01)
            f = (N[0] * side, N[1] * side)                # looking out over the railing
            r = (f[1], -f[0])
            m = "visitor_%d" % rng.randrange(len(coats))
            P = lambda a, c, u: (x + f[0] * a + r[0] * c, y + f[1] * a + r[1] * c, z + u * k)
            for e in (-.1, .1):
                q = P(0, e, 0)
                b.lathe(q[:2], [(.07, z), (.075, z + .45 * k), (.09, z + .86 * k)], "visitor_legs", 6)
            b.lathe((x, y), [(.12, z + .82 * k), (.17, z + .9 * k), (.19, z + 1.2 * k), (.2, z + 1.36 * k), (.08, z + 1.46 * k), (.05, z + 1.5 * k)], m, 8, cap_bot=True)
            q = P(.03, 0, 0)
            b.lathe(q[:2], [(.05, z + 1.46 * k), (.1, z + 1.55 * k), (.105, z + 1.64 * k)], "visitor_skin", 8)
            b.lathe(q[:2], [(.108, z + 1.63 * k), (.1, z + 1.71 * k), (0, z + 1.76 * k)], "visitor_hair", 8)
            up = rng.random() < .35                       # some hold a phone up, the others lean on the rail
            for e in (-.2, .2):
                a1, a2, a3 = P(0, e, 1.32), P(.16, e * 1.1, 1.12), P(.36, e * (.35 if up else .9), 1.5 if up else 1.19)
                pf.beam(b.bm, a1, a2, .075, mat=_mi(m))
                pf.beam(b.bm, a2, a3, .065, mat=_mi(m))


def _mi(k):
    import kit
    return kit.MATS[k]


def clear(mp):
    """The planted wood keeps off the bridge and out of its view of the castle: photos from the deck look over the tree tops."""
    out, n = [], 0
    for t in getattr(mp, "extra_trees", None) or []:
        x, y, s = t[0], t[1], t[3]
        rx, ry = x - MID[0], y - MID[1]
        u, v = rx * T[0] + ry * T[1], rx * N[0] + ry * N[1]                       # along and across the bridge
        if abs(u) < 60 and -30 < v < 150:
            top = pf.gz(x, y) + 15.6 * s
            room = 99.0
            if abs(u) < LENGTH / 2 + 4 and abs(v) < 7.5:
                room = DECK - 5.5 - pf.gz(x, y)                                   # under the span: well below the arch
                if room < 5 or (abs(u) > LENGTH / 2 - 4 and abs(v) < 4):
                    n += 1
                    continue
            elif 0 < v and abs(u + v * 0.06) < 16 + v * 0.36:                     # the fan from the deck to the castle's ends
                room = DECK + 0.6 - v * 0.085 - pf.gz(x, y)
            if top - pf.gz(x, y) > room:
                n += 1
                if room < 6.5:
                    continue
                t = (t[0], t[1], t[2], room / 15.6, t[4], t[5])
        out.append(t)
    if n:
        mp.extra_trees = out
    return n
