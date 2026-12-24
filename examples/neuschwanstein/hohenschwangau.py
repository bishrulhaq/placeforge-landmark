"""Hohenschwangau Castle, 1,040 m west-south-west of Neuschwanstein: the yellow castle over the village, rebuilt 1833 to 1837.

Plan and heights: the Bavarian building survey (data/lod2.json, solids SOLIDS below): the keep's outline, its four corner towers,
roof ridges, the lower castle's ranges and its two round towers are the surveyed ones, in metres over Neuschwanstein's upper
court. Everything the survey has no eye for is read off photos of 2021 and 2026: battlements with red tile caps, corbel rings,
string courses, hooded windows with blue and white awnings, the balcony on its columns, the swan on its lantern, stepped gables,
corner turrets, chimneys, dormers, and the crenellated wall round the garden."""
import json, math, os
import pf_core as pf
import pf_city as city
from kit import B, Wall, material, arch_poly

SOLIDS = ("DEBYvAAAAAAmXn8J", "Schloss Hohenschwangau", "DEBYvAAAAAAmXn72", "DEBYvAAAAAAmXn7g")      # lodtown.py leaves these out
PI = math.pi

KEEP = [(-1036.5, -218.4), (-1035.4, -222.9), (-1032.6, -224.8), (-1033.1, -225.4), (-1032.9, -227.1), (-1030.9, -228.7), (-1029.0, -228.2),
        (-1027.2, -229.8), (-1024.3, -229.8), (-1011.3, -221.3), (-1010.8, -217.5), (-1012.9, -214.0), (-1019.0, -210.7), (-1023.7, -209.3),
        (-1025.2, -209.6), (-1033.1, -209.7), (-1033.6, -211.5), (-1033.0, -213.5)]
CURTAIN = [(-1072.0, -234.0), (-1068.5, -242.5), (-1062.5, -248.5), (-1051.5, -248.5), (-1040.5, -234.0), (-1029.5, -236.0), (-1010.5, -240.0),
           (-1003.5, -240.5), (-997.5, -233.5), (-989.5, -227.5)]
T_S, T_N = (-987.4, -224.2), (-970.7, -204.9)            # the lower castle's round towers


def mats():
    warm = (1.0, 0.76, 0.42)                              # floodlit after dusk
    material("hsw", (243, 206, 130), 0.86, glow=(warm, 0.055), name="nsw_hsw_ochre")
    material("hsw_b", (233, 193, 118), 0.88, glow=(warm, 0.045), name="nsw_hsw_ochre_low")
    material("hsw_tile", (188, 92, 62), 0.82, name="nsw_hsw_tile_red")
    material("hsw_brown", (132, 68, 52), 0.85, name="nsw_hsw_tile_brown")
    material("hsw_brown_d", (112, 58, 46), 0.85, name="nsw_hsw_tile_brown_d")
    material("hsw_metal", (84, 89, 98), 0.55, name="nsw_hsw_slate")
    material("hsw_metal_d", (62, 66, 74), 0.6, name="nsw_hsw_slate_d")
    material("hsw_shingle", (128, 126, 122), 0.85, name="nsw_hsw_shingle")
    material("hsw_frame", (112, 90, 68), 0.85, name="nsw_hsw_frame")
    material("hsw_grey", (158, 150, 134), 0.85, name="nsw_hsw_balcony")
    material("hsw_pane", (44, 50, 60), 0.3, name="nsw_hsw_pane")
    material("hsw_lit", (56, 52, 48), 0.3, glow=((1.0, 0.72, 0.38), 1.2), name="nsw_hsw_pane_lit")
    material("hsw_bar", (226, 222, 210), 0.7, name="nsw_hsw_bars")
    material("hsw_blue", (92, 132, 192), 0.8, name="nsw_hsw_awning_blue")
    material("hsw_white", (238, 238, 232), 0.75, name="nsw_hsw_white")


def ccw(p):
    return p if pf.signed_area(p) > 0 else p[::-1]


def ccw_offset(p, d):
    """A convex outline grown by d."""
    out, n = [], len(p)
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = p[i - 1], p[i], p[(i + 1) % n]
        a, b = math.atan2(y1 - y0, x1 - x0) - PI / 2, math.atan2(y2 - y1, x2 - x1) - PI / 2
        m = (math.cos(a) + math.cos(b), math.sin(a) + math.sin(b))
        k = d * 2 / max(0.5, m[0] ** 2 + m[1] ** 2)
        out.append((x1 + m[0] * k, y1 + m[1] * k))
    return out


# ---------------------------------------------------------------- pieces
def cap(W, u0, u1, z, d0, d1, h=0.20, mat="hsw_tile", o=0.11):
    """A little tiled lid falling outwards, over a merlon or a crenel."""
    p, b = W.p, W.b
    A, C, D, E = p(u0 - o, z, d1 + o), p(u1 + o, z, d1 + o), p(u1 + o, z + h, d0 - o), p(u0 - o, z + h, d0 - o)
    a, c, d, e = p(u0 - o, z - .07, d1 + o), p(u1 + o, z - .07, d1 + o), p(u1 + o, z - .07, d0 - o), p(u0 - o, z - .07, d0 - o)
    for q in ((A, C, D, E), (a, c, C, A), (c, d, D, C), (d, e, E, D), (e, a, A, E), (e, d, c, a)):
        b.f(q, mat)


def battlement(b, line, z, closed=False, w=0.95, gap=0.62, h=1.0, thick=0.42, mat="hsw"):
    """Merlons and crenels with tile caps along a line that has the building on its left."""
    n = len(line)
    for i in range(n if closed else n - 1):
        a, c = line[i], line[(i + 1) % n]
        if math.dist(a, c) < 0.7:
            continue
        W = Wall(b, a, c)
        k = max(1, int(round((W.L + gap) / (w + gap))))
        s = (W.L + gap) / k
        for j in range(k):
            u0, u1 = j * s, j * s + s - gap
            W.rect(u0, u1, z - .05, z + h, -thick, 0.0, mat)
            b.f([W.p(u1, z - .05, -thick), W.p(u0, z - .05, -thick), W.p(u0, z + h, -thick), W.p(u1, z + h, -thick)], mat)
            cap(W, u0, u1, z + h, -thick, 0.0)
            if j < k - 1:
                cap(W, u1 + .1, u1 + gap - .1, z, -thick, 0.0, 0.13)


def window(W, u, z, w=1.12, h=2.05, hood=1, awning=False, lit=False, bars=True, arch=False):
    """A framed window standing proud of the wall by a few centimetres. hood: 0 none, 1 square label, 2 small arched one."""
    fr = "hsw_frame"
    W.rect(u - w / 2 - .10, u + w / 2 + .10, z - .06, z + h + .10, -.05, .05, fr)
    W.prism(arch_poly(u, z, w, h, arch), -.05, .08, "hsw_lit" if lit else "hsw_pane")
    if bars:
        W.rect(u - .035, u + .035, z, z + h, 0, .11, "hsw_bar")
        W.rect(u - w / 2, u + w / 2, z + h * .62, z + h * .62 + .07, 0, .11, "hsw_bar")
    W.rect(u - w / 2 - .18, u + w / 2 + .18, z - .20, z - .05, -.05, .16, fr)
    if hood:
        e = .30 if hood == 1 else .24
        W.rect(u - w / 2 - e, u + w / 2 + e, z + h + .24, z + h + .38, -.05, .22, fr)
        for s in (-1, 1):
            c = u + s * (w / 2 + e - .07)
            W.rect(c - .08, c + .08, z + h - (.12 if hood == 1 else -.02), z + h + .24, -.05, .18, fr)
    if awning:
        n, t, dz = 7, w / 7, min(1.0, h * .48)
        for i in range(n):
            u0 = u - w / 2 + i * t
            W.b.f([W.p(u0, z + h - dz, .36), W.p(u0 + t, z + h - dz, .36), W.p(u0 + t, z + h + .02, .12), W.p(u0, z + h + .02, .12)], "hsw_blue" if i % 2 == 0 else "hsw_white")


def tower(b, c, r, foot, top, course=None, seg=8, ph=PI / 8, crown=1.13, merlons=8, away=None, rows=(), slots=()):
    """A battlemented tower: round foot, dark string course, many-sided shaft, corbel ring, crown, tiled merlons.
    away: the point the tower stands against (its windows look the other way)."""
    R = r / crown
    zs, zc = top - 1.05, top - 2.55                       # crenel sills; where the crown starts
    if course:
        b.lathe(c, [(R + .30, foot), (R + .16, course - .28), (R + .30, course - .10), (R + .30, course), (R + .02, course + .22)],
                ["hsw_b", "hsw_metal_d", "hsw_metal_d", "hsw_metal_d"], 20)
        foot = course
    P = [(c[0] + R * math.cos(ph + 2 * PI * k / seg), c[1] + R * math.sin(ph + 2 * PI * k / seg)) for k in range(seg)]
    b.poly_prism(P, foot, zc + .1, "hsw")
    b.corbel_ring(c, R * math.cos(PI / seg), r - .04, zc - .85, zc, 2 * seg if r > 2.1 else int(1.6 * seg), "hsw_b", 0.42, ph)
    Q = [(c[0] + r * math.cos(ph + 2 * PI * k / seg), c[1] + r * math.sin(ph + 2 * PI * k / seg)) for k in range(seg)]
    b.poly_prism(Q, zc - .02, zs - .03, "hsw", top="hsw_metal_d", bottom=True)      # ends under the tile ring; the merlons stand on it
    b.lathe(c, [(r + .10, zs - .04), (r + .10, zs + .04), (r - .42, zs + .16), (r - .42, zs - .04)], "hsw_tile", seg, ph=ph)
    for k in range(merlons):
        a = ph + 2 * PI * k / merlons
        n = 2 if seg == merlons else 1
        b.arc_block(c, a, PI / merlons * .62, (r - .40) * (1 if n == 2 else math.cos(PI / seg)), r, zs, top - .12, "hsw", steps=n)
        b.arc_block(c, a, PI / merlons * .72, r - .52, r + .12, top - .16, top, "hsw_tile", z0in=top - .10, steps=n)
    out = (c[0] - away[0], c[1] - away[1]) if away else (1.0, 0.0)
    m = math.hypot(*out)
    for k in range(seg):
        W = Wall(b, P[k], P[(k + 1) % seg])
        d = (W.n[0] * out[0] + W.n[1] * out[1]) / m
        if d < -0.25:
            continue
        for i, (z, w, h, hood) in enumerate(rows):
            if (k + i // 9) % 2 == 0 and w < W.L - .3:
                window(W, W.L / 2, z, min(w, W.L - .75), h, hood, hood == 1 and (k + i) % 3 != 0, (k * 3 + i * 5) % 7 < 2)
        for z in slots:
            if k % 2 == 0:
                window(W, W.L / 2, z, .42, 1.25, 0, bars=False)


def turret(b, c, r, z0, z1, z2, rows=()):
    """A corner turret on a corbel with a grey shingled spire."""
    b.lathe(c, [(.12, z0 - 1.5), (r * .72, z0 - .55), (r, z0), (r, z1 - .55), (r + .14, z1 - .35), (r + .14, z1)], ["hsw_b", "hsw_b", "hsw", "hsw_b", "hsw"], 12)
    b.lathe(c, [(r + .30, z1 - .05), (r + .22, z1 + .10), (r * .66, z1 + (z2 - z1) * .34), (.05, z2)], "hsw_shingle", 12, cap_bot=True)
    b.lathe(c, [(.05, z2 - .15), (.035, z2 + 1.2), (0, z2 + 1.25)], "hsw_metal_d", 5)
    for z in rows:
        for a in range(0, 6, 2):
            b.ring_window(c, r - .03, a * PI / 3 + .3, z, .26, .95, 12, False, "hsw_frame", "hsw_pane", .05)


def gable(W, z_eave, z_ridge, u_ridge, steps, u0=0.0, u1=None, up=.45, thick=.5, round_window=None):
    """A stepped gable standing a little over the roof behind it, each step with a tile lid."""
    u1 = W.L if u1 is None else u1
    L, R = [], []
    for k in range(steps):
        a, c = k / steps, (k + 1) / steps
        z = z_eave + (z_ridge - z_eave) * c + up * (1 - .3 * c)
        L.append((u0 + (u_ridge - .45 - u0) * a, u0 + (u_ridge - .45 - u0) * c, z))
        R.append((u1 - (u1 - u_ridge - .45) * c, u1 - (u1 - u_ridge - .45) * a, z))
    P = [(u0, z_eave - .4)] + [q for a, c, z in L for q in ((a, z), (c, z))]
    P += [(u_ridge - .45, z_ridge + up + .5), (u_ridge + .45, z_ridge + up + .5)]
    P += [q for a, c, z in R[::-1] for q in ((a, z), (c, z))] + [(u1, z_eave - .4)]
    Q = [P[0]]
    for p in P[1:]:
        if abs(p[0] - Q[-1][0]) + abs(p[1] - Q[-1][1]) > 1e-4:
            Q.append(p)
    W.prism(Q, -thick, .04, "hsw")
    back = [W.p(q[0], q[1], -thick) for q in Q]
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    for t in tessellate_polygon([[Vector((q[0], q[1], 0)) for q in Q]]):
        W.b.f([back[i] for i in t], "hsw")
    for a, c, z in L + R:
        cap(W, a + .05, c - .05, z, -thick, .04, .10, "hsw", .08)
    cap(W, u_ridge - .4, u_ridge + .4, z_ridge + up + .5, -thick, .04, .14, "hsw", .08)
    if round_window:
        z, r = round_window
        ring = lambda q: [(u_ridge + q * math.cos(2 * PI * i / 14), z + q * math.sin(2 * PI * i / 14)) for i in range(14)]
        W.prism(ring(r + .14), 0, .09, "hsw_frame")
        W.prism(ring(r), 0, .12, "hsw_pane")


def chimney(b, x, y, z0, z1, rot, w=1.0, d=1.35):
    b.box((x, y, z0), (d, w, z1 - z0 - .55), rot, "hsw")
    b.box((x, y, z1 - .55), (d * .78, w * .74, .3), rot, "hsw_pane")
    b.box((x, y, z1 - .27), (d + .22, w + .22, .14), rot, "hsw")
    ca, sa = math.cos(rot), math.sin(rot)
    P = [(x + i * (d / 2 + .16) * ca - j * (w / 2 + .16) * sa, y + i * (d / 2 + .16) * sa + j * (w / 2 + .16) * ca) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    e0, e1 = ((P[0][0] + P[3][0]) / 2, (P[0][1] + P[3][1]) / 2, z1 + .22), ((P[1][0] + P[2][0]) / 2, (P[1][1] + P[2][1]) / 2, z1 + .22)
    q = [(*p, z1 - .13) for p in P]
    for f in ((q[0], q[1], e1, e0), (q[2], q[3], e0, e1), (q[1], q[2], e1), (q[3], q[0], e0)):
        b.f(f, "hsw_tile")


def roof_face(b, p, mat, rib=None, pitch=0.62):
    """A roof plane from the survey, drawn 6 cm over it, with seams or tile courses down the slope."""
    from mathutils import Vector
    q = [Vector(v) for i, v in enumerate(p) if math.dist(v, p[i - 1]) > .05]
    if len(q) < 3:
        return
    n = Vector((0, 0, 0))
    for i in range(len(q)):
        n += q[i - 1].cross(q[i])
    if n.length < 1e-6:
        return
    n.normalize()
    if n.z < 0:
        n, q = -n, q[::-1]
    b.f([v + n * .06 for v in q], mat)
    if rib and n.z < .985:
        h = Vector((-n.y, n.x, 0)).normalized()           # level direction in the plane
        s = n.cross(h)                                     # down the slope or up it
        us = [v.dot(h) for v in q]
        u = min(us) + pitch * .6
        while u < max(us) - .1:
            hit = []
            for i in range(len(q)):
                a, c = q[i - 1], q[i]
                ua, uc = a.dot(h), c.dot(h)
                if (ua - u) * (uc - u) < 0:
                    hit.append(a + (c - a) * ((u - ua) / (uc - ua)))
            if len(hit) == 2 and (hit[0] - hit[1]).length > .6:
                a, c = hit[0] + n * .06, hit[1] + n * .06
                w, t = h * .035, n * .07
                b.f([a - w, c - w, c - w + t, a - w + t], rib)
                b.f([a - w + t, c - w + t, c + w + t, a + w + t], rib)
                b.f([c + w, a + w, a + w + t, c + w + t], rib)
            u += pitch


def dormer(b, x, y, z, rot, w=.95, h=.95, d=1.5, spire=False):
    """A small roof window: x, y, z is the middle of its sill, rot the way it looks."""
    ca, sa = math.cos(rot), math.sin(rot)
    P = lambda f, s, u: (x + f * ca - s * sa, y + f * sa + s * ca, z + u)
    k = w / 2
    b.f([P(0, -k, 0), P(0, k, 0), P(0, k, h), P(0, -k, h)], "hsw_metal_d")
    b.f([P(.03, -k + .14, .16), P(.03, k - .14, .16), P(.03, k - .14, h - .1), P(.03, -k + .14, h - .1)], "hsw_pane")
    for s in (-k, k):
        b.f([P(0, s, 0), P(-d, s, 0), P(-d, s, h), P(0, s, h)], "hsw_metal_d")
    if spire:
        t = P(-k, 0, h + 1.15)
        c = [P(.18, -k - .15, h), P(.18, k + .15, h), P(-w - .1, k + .15, h), P(-w - .1, -k - .15, h)]
        for i in range(4):
            b.f([c[i], c[(i + 1) % 4], t], "hsw_shingle")
    else:
        r0, r1 = P(.2, 0, h + .42), P(-d, 0, h + .42)
        b.f([P(.2, -k - .15, h - .02), P(-d, -k - .15, h - .02), r1, r0], "hsw_metal")
        b.f([P(.2, k + .15, h - .02), P(-d, k + .15, h - .02), r1, r0], "hsw_metal")
        b.f([P(0, -k, h), P(0, k, h), P(0, 0, h + .40)], "hsw_metal_d")


# ---------------------------------------------------------------- the keep
def keep(b, solid):
    P = ccw(KEEP)
    top = -88.95
    b.poly_prism(P, -118.5, top, "hsw", top="hsw_metal_d")
    battlement(b, P, top, True)
    mid = (-1023.0, -219.0)
    k = 0
    for i in range(len(P)):
        a, c = P[i], P[(i + 1) % len(P)]
        W = Wall(b, a, c)
        if W.L < 1.9:
            continue
        se = W.L > 15
        lit = lambda q: (q * 5 + i * 3) % 11 < 3
        if se:                                             # the garden front between the south and east towers
            for u in (1.55, 11.7, 14.15):
                window(W, u, -93.0, .78, 1.1, 2, bars=False)
                window(W, u, -97.7, 1.15, 2.05, 1, True, lit(u > 5))
                window(W, u, -102.4, 1.15, 2.1, 1, True, lit(int(u)))
            for q in (-1, 0, 1):
                window(W, 6.7 + q * 1.35, -92.75, .72, 1.1, 2, bars=False)
            W.prism(arch_poly(6.7, -98.1, 4.3, 3.0, True), -.05, .06, "hsw_frame")      # the great window of the banquet hall
            for q in (-1, 0, 1):
                window(W, 6.7 + q * 1.3, -97.9, 1.12, 2.1, 0, True, q != 0)
                window(W, 6.7 + q * 1.5, -102.3, 1.15, 2.2 if q else 2.5, 0, True, q == 0)
            W.rect(4.0, 9.4, -102.95, -102.7, -.05, 1.65, "hsw_grey")                    # balcony on three pillars
            W.rect(4.0, 9.4, -102.7, -101.75, 1.52, 1.64, "hsw_grey")
            for u in (4.06, 9.34):
                W.rect(u - .06, u + .06, -102.7, -101.75, 0, 1.6, "hsw_grey")
            for u in (4.4, 6.7, 9.0):
                W.rect(u - .24, u + .24, -110.5, -102.95, 1.0, 1.5, "hsw_grey")
                b.f([W.p(u + .24, -110.5, 1.0), W.p(u - .24, -110.5, 1.0), W.p(u - .24, -102.95, 1.0), W.p(u + .24, -102.95, 1.0)], "hsw_grey")
            for u in (5.55, 7.85):
                window(W, u, -108.9, 1.2, 3.2, 0, arch=True)
        else:
            n = max(1, int(W.L / 3.3))
            for q in range(n):
                u = W.L * (q + .5) / n
                w = min(1.12, W.L - 1.1)
                window(W, u, -93.0, .75, 1.1, 2, bars=False)
                window(W, u, -97.7, w, 2.05, 1, k % 3 != 1, lit(q))
                window(W, u, -102.4, w, 2.05, 1, k % 3 != 2, lit(q + 2))
                window(W, u, -107.0, .85, 1.25, 0, bars=False)
                k += 1
            if 6.5 < W.L < 7.5 and W.n[1] > .5:            # the stone balcony on the north-east front, towards Neuschwanstein
                W.rect(.6, 6.4, -98.6, -98.35, -.05, 1.25, "hsw_grey")
                W.rect(.6, 6.4, -98.35, -97.45, 1.13, 1.24, "hsw_grey")
                for u in (.66, 6.34):
                    W.rect(u - .06, u + .06, -98.35, -97.45, 0, 1.2, "hsw_grey")
                for u in (1.2, 3.5, 5.8):
                    W.prism([(u - .15, -99.3), (u + .15, -99.3), (u + .15, -98.6), (u - .15, -98.6)], -.05, .8, "hsw_grey")
    # roof: the surveyed hips, standing seams, the lantern with the swan, two chimney blocks, a dormer
    for kind, p in solid["f"]:
        zs = [v[2] for v in p]
        if kind == "R" and max(zs) - min(zs) > 2 and max(zs) < -84:
            roof_face(b, p, "hsw_metal", "hsw_metal_d", .75)
    rot = math.atan2(4.0, 6.0)
    lx, ly = -1024.7, -219.7
    b.box((lx, ly, -87.2), (2.5, 2.3, 4.1), rot, "hsw_metal_d")
    b.box((lx, ly, -83.15), (2.85, 2.65, .22), rot, "hsw_metal")
    swan(b, lx, ly, -82.95)
    chimney(b, -1027.4, -221.6, -87.5, -82.9, rot + PI / 2, 1.5, 2.2)
    chimney(b, -1021.2, -216.2, -87.5, -83.1, rot + PI / 2, 1.5, 2.2)
    dormer(b, -1016.6, -216.3, -87.6, math.atan2(1.0, .55), 1.5, 1.15, 2.0)
    # towers: west, south, east; the stair tower in the north
    rows = [(-93.2, .8, 1.15, 2), (-97.9, 1.15, 2.05, 1), (-102.0, 1.15, 1.9, 1)]
    for c, r in (((-1037.9, -221.2), 2.9), ((-1025.9, -231.5), 2.35), ((-1008.7, -220.0), 3.05)):
        ph = math.atan2(c[1] - mid[1], c[0] - mid[0]) + PI / 8
        tower(b, c, r, -119.5, -85.0, -103.3, ph=ph, away=mid, rows=rows if r > 2.5 else [(-92.4, .8, 1.15, 2), (-97.4, 1.1, 2.05, 1), (-101.8, 1.05, 1.9, 1)])
    a = math.atan2(-220.0 - mid[1], -1008.7 - mid[0])     # the painted arms on the east tower
    c, R = (-1008.7, -220.0), 3.05 / 1.13 * math.cos(PI / 8)
    o = (c[0] + math.cos(a) * R, c[1] + math.sin(a) * R)
    W = Wall(b, (o[0] + math.sin(a) * 1.0, o[1] - math.cos(a) * 1.0), (o[0] - math.sin(a) * 1.0, o[1] + math.cos(a) * 1.0))
    W.prism([(.25, -98.0), (1.0, -98.5), (1.75, -98.0), (1.9, -96.6), (1.0, -95.9), (.1, -96.6)], 0, .05, "hsw_tile")
    W.prism([(.6, -97.7), (1.0, -98.0), (1.4, -97.7), (1.4, -96.8), (.6, -96.8)], 0, .08, "hsw_blue")
    # flag: Bavaria's white and blue on the south tower
    fx, fy = -1025.9, -231.5
    b.lathe((fx, fy), [(.07, -86.2), (.05, -76.8), (0, -76.7)], "hsw_metal_d", 6)
    if hasattr(pf, "flag"):                                # it waves with the page's wind
        pf.flag((fx, fy, -79.0), (fx, fy, -77.0), 3.0, [(0.86, 0.86, 0.82), (0.05, 0.20, 0.52)])
    for i, m in enumerate(() if hasattr(pf, "flag") else ("hsw_white", "hsw_blue")):
        z1 = -77.0 - 1.0 * i
        pts = [(fx + .08 + .75 * j, fy + .16 * math.sin(j * 1.7)) for j in range(5)]
        for p, q in zip(pts, pts[1:]):
            b.f([(*p, z1 - 1.0), (*q, z1 - 1.12), (*q, z1 - .12), (*p, z1)], m)
    P = ccw([(-1030.6, -208.1), (-1028.2, -206.5), (-1025.4, -207.3), (-1025.2, -209.6), (-1028.4, -211.6)])
    b.poly_prism(P, -119.0, -87.4, "hsw")
    Q = ccw_offset(P, .32)
    b.poly_prism(Q, -87.5, -86.2, "hsw", top="hsw_metal_d", bottom=True)
    battlement(b, Q, -86.2, True, .85, .55, .95)
    for i in range(len(P)):
        W = Wall(b, P[i], P[(i + 1) % len(P)])
        W.frieze(-87.45, .8, .26, "hsw_b", .62)
        if W.n[1] > .2 and W.L > 2:
            for z, h in ((-92.8, 1.3), (-97.9, 2.3), (-103.2, 2.6)):
                window(W, W.L / 2, z, .8 if h < 2 else 1.2, h, 1, lit=h == 2.3)
            for w, d, m in ((2.5, .16, "hsw_grey"), (1.7, .2, "hsw_metal_d")):      # the gothic porch at its foot
                W.prism(arch_poly(W.L / 2, -110.6, w, 4.4 if w > 2 else 3.3, True, pointed=True), -.05, d, m)


def swan(b, x, y, z):
    """The white swan, wings half open, on the lantern."""
    b.lathe((x, y), [(.55, z), (.55, z + .22), (.4, z + .25)], "hsw_grey", 8, cap_top=True)
    b.lathe((x, y), [(0, z + .3), (.42, z + .55), (.62, z + .95), (.5, z + 1.35), (.15, z + 1.6), (0, z + 1.62)], "hsw_white", 8)
    p = [(-.25, z + 1.3), (-.62, z + 1.75), (-.5, z + 2.25), (-.72, z + 2.62), (-1.05, z + 2.55)]
    for q, r in zip(p, p[1:]):
        pf.beam(b.bm, (x + q[0], y, q[1]), (x + r[0], y, r[1]), .2, mat=_mi("hsw_white"))
    for s in (-1, 1):
        W = [(x + .1, y + s * .4, z + .8), (x + .9, y + s * 1.05, z + 1.4), (x + .75, y + s * 1.2, z + 2.35), (x + .1, y + s * .75, z + 1.75)]
        b.f(W, "hsw_white")


def _mi(k):
    import kit
    return kit.MATS[k]


# ---------------------------------------------------------------- north-west wing, terrace house
def wings(b, terrace):
    A = ccw([(-1037.3, -202.6), (-1034.7, -207.6), (-1033.1, -209.7), (-1030.6, -208.1), (-1031.7, -206.1), (-1026.7, -203.5), (-1029.4, -198.3)])
    L = ccw([(-1031.7, -206.1), (-1026.7, -203.5), (-1025.0, -206.8), (-1025.4, -207.3), (-1028.2, -206.5), (-1030.6, -208.1)])
    for P, z in ((A, -100.1), (L, -96.9)):
        b.poly_prism(P, -119.0, z, "hsw", top="hsw_metal_d")
        for i in range(len(P)):
            W = Wall(b, P[i], P[(i + 1) % len(P)])
            if W.n[1] < -.2 and W.n[0] < .5 or W.L < 2:
                continue
            W.rect(0, W.L, z, z + .16, -.2, .08, "hsw_grey")               # an openwork parapet
            W.rect(0, W.L, z + .82, z + .98, -.18, .04, "hsw_grey")
            for q in range(int(W.L / .5) + 1):
                u = min(W.L - .05, q * .5 + .05)
                W.rect(u - .05, u + .05, z + .16, z + .82, -.12, 0, "hsw_grey")
            for q in range(max(1, int(W.L / 3))):
                u = W.L * (q + .5) / max(1, int(W.L / 3))
                window(W, u, z - 3.1, 1.0, 1.7, 1, lit=q == 0)
                if z < -99:
                    window(W, u, z - 7.0, 1.0, 1.7, 0)
    for c in ((-1036.7, -202.3), (-1030.1, -198.8)):
        turret(b, c, .92, -103.6, -95.4, -92.2, (-99.2, -97.3))
    for kind, p in terrace["f"]:
        if kind == "W":
            b.f([(v[0], v[1], v[2] if v[2] > terrace["lo"] + .5 else v[2] - 2.5) for v in p[:-1]], "hsw_b")
        elif kind == "R":
            roof_face(b, p, "hsw_metal", "hsw_metal_d", .6)


# ---------------------------------------------------------------- the lower castle
def lower(b, solid):
    near = lambda v, c, r: math.hypot(v[0] - c[0], v[1] - c[1]) < r
    for kind, p in solid["f"]:
        q = [tuple(v) for i, v in enumerate(p) if math.dist(v, p[i - 1]) > .03]
        if len(q) < 3 or kind == "G" or all(near(v, T_S, 2.45) for v in q) or all(near(v, T_N, 2.3) for v in q):
            continue
        if kind == "W":
            b.f([(v[0], v[1], v[2] if v[2] > solid["lo"] + .5 else min(v[2], pf.gz(v[0], v[1])) - 2.5) for v in q], "hsw")
        else:
            zs = [v[2] for v in q]
            tile = max(zs) > -101.5 and max(zs) - min(zs) > 2.5
            roof_face(b, q, "hsw_brown" if tile else "hsw_metal", "hsw_brown_d" if tile else "hsw_metal_d", .55 if tile else .6)
    slots = (-97.6, -101.8, -106.6)
    tower(b, T_S, 2.15, -126.5, -93.7, seg=12, ph=0, merlons=6, away=(-990.0, -217.0), slots=slots)
    tower(b, T_N, 2.1, -120.5, -95.6, seg=12, ph=0, merlons=6, away=(-980.0, -208.0), slots=(-100.4, -104.8, -109.4, -113.9))
    for c, r in ((T_S, 2.0), (T_N, 1.95)):
        b.lathe(c, [(r + .02, -109.6), (r + .14, -109.5), (r + .14, -109.35), (r + .02, -109.2)], "hsw_metal_d", 16)
    # west range: battlements before the roof on the court side, three pointed dormers, hall windows
    a, c = (-986.0, -220.7), (-981.5, -210.3)
    battlement(b, [a, c], -102.5, w=.8, gap=.62, h=1.05)
    W = Wall(b, a, c)
    W.frieze(-102.55, .7, .14, "hsw_b", .62)
    W.rect(0, W.L, -109.55, -109.35, -.05, .12, "hsw_metal_d")
    for i in range(3):
        window(W, W.L * (i + .5) / 3, -107.6, 1.15, 2.1, 0, lit=i == 1)
        window(W, W.L * (i + .5) / 3, -113.0, .55, 1.3, 0, bars=False)
    n = W.n
    for i in range(3):
        u = 1.4 + i * 3.6
        x, y, _ = W.p(u, 0, -2.15)
        dormer(b, x, y, -101.05, math.atan2(n[1], n[0]), .8, .7, 1.2, spire=True)
    W = Wall(b, (-984.3, -198.7), (-993.5, -219.7))
    for i in range(6):
        for z in (-107.6, -112.8):
            window(W, W.L * (i + .5) / 6, z, 1.15, 2.0, 0, lit=(i + int(z)) % 5 == 0)
    battlement(b, [(-984.3, -198.7), (-993.5, -219.7)], -102.5, w=.8, gap=.62, h=.95)
    # cross wing: stepped gable to the east, tall gable to the north
    W = Wall(b, (-974.15, -212.1), (-971.75, -206.6))
    gable(W, -102.8, -98.1, W.L - 1.5, 5)
    W = Wall(b, (-976.6, -199.7), (-984.2, -198.4))
    gable(W, -102.7, -98.1, 4.35, 5)
    window(W, 3.95, -108.3, 1.35, 3.1, 1, arch=True)
    window(W, 3.95, -101.6, .5, 1.2, 0, bars=False)
    for u in (1.4, 6.3):
        window(W, u, -113.6, 1.0, 1.7, 0)
    W = Wall(b, (-974.1, -212.0), (-981.5, -210.2))
    chimney(b, -977.6, -206.9, -99.6, -96.7, math.atan2(-2.6, 11.4))
    # east wing: stepped gable towards Neuschwanstein, round window, oriel, corner turrets, chimneys, dormers
    G = Wall(b, (-949.1, -221.0), (-946.6, -209.2))
    gable(G, -109.3, -101.2, 6.0, 6, round_window=(-103.9, .62))
    x, y, _ = G.p(6.0, 0, -.25)
    b.box((x, y, -100.3), (.7, .7, 1.0), G.rot, "hsw")
    b.lathe((x, y), [(.55, -99.3), (.45, -99.2), (.05, -98.2), (0, -97.9)], "hsw_shingle", 6)
    for u in (5.55, 6.45):
        window(G, u, -107.2, .42, 1.6, 0, bars=False)
    for u in (3.3, 4.1, 7.9, 8.7):
        window(G, u, -110.7, .42, 1.45, 0, bars=False)
    G.rect(3.9, 8.1, min(pf.gz(*G.p(6, 0, 3)[:2]), -122.0) - 2.0, -114.0, -.05, 1.9, "hsw")
    P = [G.p(3.6, -114.0, 2.2), G.p(8.4, -114.0, 2.2), G.p(8.4, -114.0, -.05), G.p(3.6, -114.0, -.05)]
    r0, r1 = G.p(4.9, -112.6, -.05), G.p(7.1, -112.6, -.05)
    for f in ((P[0], P[1], r1, r0), (P[1], P[2], r1), (P[3], P[0], r0)):
        b.f(f, "hsw_metal")
    for z in (-117.2, -121.0):
        for u in (4.75, 6.0, 7.25):
            window(Wall(b, G.p(0, 0, 1.9)[:2], G.p(G.L, 0, 1.9)[:2]), u, z, .85, 2.0, 0, lit=u == 6.0)
        for u in (1.7, 10.4):
            window(G, u, z, .95, 1.9, 0)
    for c in ((-949.0, -220.8), (-946.7, -209.4)):
        turret(b, c, 1.12, -114.6, -109.0, -105.4, (-111.6,))
    N = Wall(b, (-947.0, -209.1), (-968.7, -204.6))
    N.frieze(-108.95, .85, .24, "hsw_b", .75, .8)
    N.rect(.8, N.L, -108.95, -108.7, -.2, .36, "hsw_metal")
    S = Wall(b, (-975.1, -215.1), (-949.7, -220.9))
    S.rect(0, S.L, -109.35, -109.1, -.2, .34, "hsw_metal")
    for W, m in ((N, 5), (S, 6)):
        for i in range(m):
            for z in (-113.9, -118.9):
                window(W, 2.2 + (W.L - 3.6) * (i + .5) / m, z, 1.0, 1.8, 0, lit=(i * 2 + int(-z)) % 5 == 0)
    e, w = (-947.8, -215.1), (-972.9, -209.4)
    rx, ry = (w[0] - e[0]), (w[1] - e[1])
    L = math.hypot(rx, ry)
    t, up = (rx / L, ry / L), (-ry / L, rx / L)           # along the ridge to the west; across it to the south
    at = lambda s, d: (e[0] + t[0] * s + up[0] * d, e[1] + t[1] * s + up[1] * d)
    rot = math.atan2(t[1], t[0])
    for s, d, z in ((6.5, -1.9, -99.9), (11.6, -1.2, -99.2), (13.8, -3.0, -100.4), (9.5, 2.0, -99.8)):
        x, y = at(s, d)
        chimney(b, x, y, -104.6, z, rot, .95, 1.3)
    nx, ny = -up[0], -up[1]
    for side, look_ in ((-1, math.atan2(ny, nx)), (1, math.atan2(up[1], up[0]))):
        for s, d in ((4.3, 4.1), (8.6, 4.1), (12.9, 4.1), (17.2, 4.1), (6.6, 2.4), (15.2, 2.4)):
            x, y = at(s, side * d)
            dormer(b, x, y, -101.2 - 1.36 * d + .1, look_, 1.25, 1.05, 1.6)


def curtain(b):
    """The crenellated wall round the garden: it holds the garden's ground and stands a parapet over it."""
    inner = lambda W, u: pf.gz(*W.p(u, 0, -3.0)[:2])
    outer = lambda W, u: min(pf.gz(*W.p(u, 0, d)[:2]) for d in (0.5, 2.0, 5.0))
    tops = []
    for p, q in zip(CURTAIN, CURTAIN[1:]):
        W = Wall(b, p, q)
        tops.append(max(inner(W, W.L * k / 4) for k in range(5)) + .55)
    tops = [min(max(z, -112.6), -110.2) for z in tops]
    for k in range(2):                                     # even steps, as built
        tops = [(tops[max(0, i - 1)] + 2 * z + tops[min(len(tops) - 1, i + 1)]) / 4 for i, z in enumerate(tops)]
    for (p, q), z in zip(zip(CURTAIN, CURTAIN[1:]), tops):
        W = Wall(b, p, q)
        n = max(1, int(W.L // 4))
        for k in range(n):
            u0, u1 = W.L * k / n, W.L * (k + 1) / n
            zb = min(outer(W, u0), outer(W, u1)) - 1.5
            W.rect(u0, u1, min(zb, z - 2), z, -.75, 0, "hsw_b")
            b.f([W.p(u1, z - 1.6, -.75), W.p(u0, z - 1.6, -.75), W.p(u0, z, -.75), W.p(u1, z, -.75)], "hsw_b")
        battlement(b, [p, q], z, w=1.05, gap=.7, h=.72, thick=.6, mat="hsw_b")
    for c, z in ((CURTAIN[1], tops[0]), (CURTAIN[2], tops[1]), (CURTAIN[7], tops[6])):      # round bastions at the corners
        b.lathe(c, [(1.7, z - 9), (1.45, z - .1)], "hsw_b", 14, cap_top=True)
        b.merlons(c, .95, 1.5, z - .1, z + .75, 6, "hsw_b")


def clear(mp):
    """The planted wood keeps out of the courts and does not hide the castle from Neuschwanstein: photos show the tree tops at
    the foot of the lower castle's gable."""
    if mp is None:
        return 0
    out, n = [], 0
    for t in getattr(mp, "extra_trees", None) or []:
        x, y, s = t[0], t[1], t[3]
        if -1170 < x < -820 and -330 < y < -90:
            dx, dy = max(-1041 - x, 0, x + 944), max(-236 - y, 0, y + 196)
            d = math.hypot(dx, dy)
            g = pf.gz(x, y)
            if d < 3.5 or city.inside(CURTAIN + [(-990.0, -200.0), (-1040.0, -200.0)], x, y):
                n += 1
                continue
            lim = None
            if x > -975 and d < 85:
                lim = -117.5                               # before the east gable
            elif d < 60:
                lim = -104.0
            if lim is not None and g + 15.6 * s > lim:
                n += 1
                if lim - g < 6:
                    continue
                t = (t[0], t[1], t[2], (lim - g) / 15.6, t[4], t[5])
        out.append(t)
    if n:
        mp.extra_trees = out
    return n


def build(mp=None):
    mats()
    S = {}
    for q in json.load(open(os.path.join(pf.PROJECT, "data", "lod2.json"))):
        for name in q["name"]:
            if name in SOLIDS:
                S[name] = q
    out = []
    for name, fn, arg in (("nb_hohenschwangau_keep", lambda b: (keep(b, S[SOLIDS[1]]), wings(b, S[SOLIDS[0]])), 0),
                          ("nb_hohenschwangau_lower", lambda b: lower(b, S[SOLIDS[3]]), 0),
                          ("nb_hohenschwangau_wall", curtain, 0)):
        b = B(name)
        fn(b)
        o = b.done()
        out.append(o)
    pf.log("hohenschwangau: %s faces; %d trees moved out of its way" % (" + ".join(str(len(o.data.polygons)) for o in out), clear(mp)))
    return out


def preview():
    """The castle on its hill, for preview.py."""
    import bpy
    T = pf.TERRAIN["fine"]
    x0, y0, st, z = T["x0"], T["y0"], T["step"], T["z"]
    i0, i1, j0, j1 = int((-1300 - x0) / st), int((-780 - x0) / st), int((-420 - y0) / st), int((-60 - y0) / st)
    w = i1 - i0 + 1
    me = bpy.data.meshes.new("hill")
    me.from_pydata([(x0 + i * st, y0 + j * st, float(z[j, i])) for j in range(j0, j1 + 1) for i in range(i0, i1 + 1)], [],
                   [(q * w + p, q * w + p + 1, (q + 1) * w + p + 1, (q + 1) * w + p) for q in range(j1 - j0) for p in range(i1 - i0)])
    me.materials.append(pf.simple_mat("hill_look", (0.09, 0.16, 0.05), 0.9))
    pf.link_obj(bpy.data.objects.new("hill", me))
    build()
