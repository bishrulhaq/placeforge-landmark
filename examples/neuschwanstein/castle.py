"""Neuschwanstein, wing by wing. Plan and roof heights: Bavarian LoD2 survey (data/lod2.json); window rows, friezes and
tower stages: read off two photos whose cameras were solved against that survey (RESEARCH.md). z = 0 is the upper court."""
import json, math, os, random
import numpy as np
import bmesh
import pf_core as pf
from kit import *

FW = frame((-69.6, -34.2), 33.1)          # west block of the Palas: s along the ridge from the west gable, t to the south
FE = frame((-49.6, -20.8), 22.3)          # east block of the Palas
KF = frame((8.45, -14.1), 22.1)           # Kemenate: s = 0 at its east gable
RF = frame((-15.3, 1.2), 21.9)            # Knights' House: s along the court wall
VT = (20.35, 20.25)                       # square tower
NTW = (-58.6, -12.3)                      # north (stair) tower
STW = (-44.2, -29.4)                      # south stair tower
RTW = (-3.8, 16.8)
rnd = random.Random(1886)


def materials():
    warm = (1.0, 0.80, 0.54)
    material("lime", (226, 222, 212), 0.82, glow=(warm, 0.17), name="nsw_limestone")
    material("lime_l", (238, 233, 222), 0.8, glow=(warm, 0.20))
    material("lime_d", (198, 194, 184), 0.85, glow=(warm, 0.12))
    material("found", (186, 180, 168), 0.9, glow=(warm, 0.07), name="nsw_rough_masonry")
    material("cream", (229, 204, 160), 0.8, glow=(warm, 0.19), name="nsw_sandstone")
    material("cream_d", (188, 160, 118), 0.85, glow=(warm, 0.10))
    material("brick", (196, 88, 62), 0.85, glow=((1.0, 0.55, 0.35), 0.13))
    material("gate", (208, 194, 162), 0.85, glow=(warm, 0.15), name="nsw_gatestone")
    material("gate_d", (170, 154, 122), 0.88, glow=(warm, 0.10))
    material("yellow", (230, 206, 152), 0.85, glow=(warm, 0.14), name="nsw_yellow_limestone")
    material("slate", (68, 75, 87), 0.5, 0.25)
    material("slate_d", (52, 58, 69), 0.5, 0.25)
    material("copper", (74, 100, 93), 0.55, 0.2)
    material("copper_d", (57, 79, 74), 0.55, 0.2)
    material("copper_l", (96, 126, 118), 0.55, 0.2)
    material("copper_l_d", (76, 104, 98), 0.55, 0.2)
    material("pipe", (128, 125, 118), 0.6, 0.3)
    material("bronze", (66, 88, 80), 0.5, 0.4)
    material("ochre", (216, 146, 62), 0.7)
    material("door", (150, 82, 40), 0.7)
    material("frame", (128, 100, 72), 0.7)
    material("dial", (236, 236, 228), 0.6, glow=(warm, 0.12))
    material("dial_blue", (44, 80, 140), 0.6)
    material("iron", (38, 38, 42), 0.6, 0.4)
    material("glass", (40, 44, 54), 0.25, name="nsw_window")
    material("glasslit", (52, 50, 54), 0.25, glow=((1.0, 0.70, 0.34), 1.15), name="nsw_window_lit")
    material("pave", (196, 188, 174), 0.9)
    material("lawn", (92, 140, 58), 0.95, name="grass_nsw")
    for i, c in enumerate(json.load(open(os.path.join(pf.PROJECT, "data", "murals.json")))["pal"]):
        k = 1.12
        m = sum(c) / 3.0
        material("mural%d" % i, tuple(max(0, min(255, (m + (v - m) * 1.5) * k)) for v in c), 0.85)


def pane():
    return "glasslit" if rnd.random() < 0.5 else "glass"


def ground(pts):
    return min(pf.SITE_Z(x, y) for x, y in pts)


# ------------------------------------------------------------------ small furniture
def chimney(b, x, y, z0, z1, rot, pots=3, w=1.7, d=1.2, mat="cream"):
    """Cream stack with a little slate hood and banded limestone pots."""
    b.box((x, y, z0), (w, d, z1 - z0), rot, mat)
    b.box((x, y, z1 - 0.55), (w + 0.3, d + 0.3, 0.25), rot, mat)
    ca, sa = math.cos(rot), math.sin(rot)
    q = lambda u, v, z: (x + u * ca - v * sa, y + u * sa + v * ca, z)
    W, D = w / 2 + 0.25, d / 2 + 0.25
    t = z1 + 1.3
    for P in ([(-W, -D), (W, -D), (.55, -.2), (-.55, -.2)], [(W, -D), (W, D), (.55, .2), (.55, -.2)],
              [(W, D), (-W, D), (-.55, .2), (.55, .2)], [(-W, D), (-W, -D), (-.55, -.2), (-.55, .2)]):
        b.f([q(*P[0], z1), q(*P[1], z1), q(*P[2], t), q(*P[3], t)], "slate")
    b.f([q(-W, -D, z1), q(-W, D, z1), q(W, D, z1), q(W, -D, z1)], "slate")
    for k in range(pots):
        px, py, _ = q((k - (pots - 1) / 2) * 0.42, 0, 0)
        prof = [(0.17, t - 0.4), (0.17, t + 0.5), (0.25, t + 0.5), (0.25, t + 0.7), (0.17, t + 0.7), (0.17, t + 1.4), (0.26, t + 1.4),
                (0.26, t + 1.62), (0.17, t + 1.62), (0.17, t + 2.2), (0.24, t + 2.2), (0.24, t + 2.4)]
        b.lathe((px, py), prof, "lime_l", 8, cap_top=True)


def dormer(b, F, s, t, z, side, slope_k, big=True):
    """Ochre-fronted gabled dormer on a roof slope. side +1 = south; slope_k = rise per metre toward the ridge."""
    w, h = (0.62, 1.55) if big else (0.5, 1.0)
    back = (h + 0.9) / slope_k
    f0, f1 = F(s - w * side, t), F(s + w * side, t)
    W = Wall(b, f0, f1)
    W.prism([(0, z - 0.3), (2 * w, z - 0.3), (2 * w, z + h), (w, z + h + 0.75), (0, z + h)], -back, 0.0, "ochre")
    W.prism(arch_poly(w, z + 0.15, w * 1.05, h * 0.92), 0.0, 0.05, pane())
    for e in (0, 1):
        o = 0.22
        u0, u1 = ((-o, w) if e == 0 else (2 * w + o, w))
        z0, z1 = z + h - 0.22, z + h + 0.83
        b.f([W.p(u0, z0, 0.3), W.p(u1, z1, 0.3), W.p(u1, z1, -back), W.p(u0, z0, -back)], "slate")
        b.f([W.p(u0, z0 - .1, 0.3), W.p(u1, z1 - .1, 0.3), W.p(u1, z1 - .1, -back), W.p(u0, z0 - .1, -back)][::-1], "slate")
        b.f([W.p(u0, z0 - .1, 0.3), W.p(u0, z0, 0.3), W.p(u1, z1, 0.3), W.p(u1, z1 - .1, 0.3)], "slate")


def corner_turret(b, c, rot, zc, z0, z1, ztip, r=1.35, mat="cream", roof="copper", lights=True):
    """Square corner turret on a stepped corbel: zc corbel foot, z0..z1 the lantern, ztip the roof's point."""
    n = 5
    for k in range(n):
        q = 0.35 + (r - 0.35) * math.sin((k + 1) / n * PI / 2)
        h = (z0 - zc) / n
        b.box((c[0], c[1], zc + k * h), (2 * q, 2 * q, h + 0.02), rot, mat)
    b.box((c[0], c[1], z0), (2 * r, 2 * r, z1 - z0), rot, mat)
    b.box((c[0], c[1], z0 + 0.1), (2 * r + .3, 2 * r + .3, 0.25), rot, mat)
    b.box((c[0], c[1], z1 - 0.35), (2 * r + .4, 2 * r + .4, 0.35), rot, mat)
    if lights:
        for k in range(4):
            a = rot + k * PI / 2
            t, nn = (math.cos(a), math.sin(a)), (math.sin(a), -math.cos(a))
            o = (c[0] + nn[0] * r - t[0] * r, c[1] + nn[1] * r - t[1] * r)
            W = Wall(b, o, (o[0] + t[0] * 2 * r, o[1] + t[1] * 2 * r))
            W.prism(arch_poly(r, z0 + 0.9, 0.7, min(2.0, z1 - z0 - 1.5)), 0.0, 0.05, "glass")
            W.archivolt(r, z0 + 0.9 + min(2.0, z1 - z0 - 1.5) - 0.35, 0.36, 0.52, 0.1, "lime_l", 6)
            W.prism([(r - .6, z1), (r + .6, z1), (r, z1 + 1.15)], -.5, .3, mat)
            W.prism([(r - .17, z1 + .15), (r + .17, z1 + .15), (r, z1 + .6)], .3, .33, "lime_d")
    R = (r + 0.25) * math.sqrt(2)
    b.lathe(c, [(R, z1), (R * 0.12, ztip)], roof, 4, ph=rot + PI / 4, cap_bot=True, cap_top=True)
    b.finial(c, ztip - 0.1, 1.3, r=0.13)


def oct_turret(b, c, zc, z0, z1, ztip, r=1.6, mat="cream"):
    """The octagonal turrets flanking the east gable: corbel, two window storeys, battlements, a pointed copper roof."""
    ph = math.radians(22.3 + 22.5)
    b.lathe(c, [(0.25, zc), (0.5, zc + 0.5), (0.6, zc + 1.2), (1.05, zc + 2.0), (1.15, zc + 2.6), (r + 0.1, z0 - 0.35), (r + 0.1, z0), (r, z0),
                (r, z0 + 5.2), (r + 0.16, z0 + 5.25), (r + 0.16, z0 + 5.55), (r, z0 + 5.6), (r, z1 - 1.4), (r + 0.42, z1 - 0.7), (r + 0.42, z1), (r + 0.1, z1)],
            mat, 8, ph=ph, cap_bot=True, cap_top=True)
    for k in range(8):
        a = ph + PI / 8 + k * PI / 4
        for z in (z0 + 1.2, z0 + 6.6):
            b.ring_window(c, r * math.cos(PI / 8) + 0.01, a, z, 0.55, 2.0, frame="lime_l", pane="glass", wide=0.14)
        for q in (-0.30, 0.30):
            b.arc_block(c, a + q * 0.8, 0.13, r + 0.05, r + 0.42, z1, z1 + 0.75, mat)
    for k in range(8):
        a0, a1 = ph + k * PI / 4, ph + (k + 1) * PI / 4
        W = Wall(b, (c[0] + r * math.cos(a0), c[1] + r * math.sin(a0)), (c[0] + r * math.cos(a1), c[1] + r * math.sin(a1)))
        W.frieze(z1 - .75, .55, .1, "lime_l", .4)
    b.lathe(c, [(r + 0.12, z1 + 0.05), (r * 0.62, z1 + 2.2), (0.09, ztip)], "copper", 8, ph=ph)
    for k in range(8):
        a = ph + k * PI / 4
        pf.beam(b.bm, (c[0] + r * 0.62 * math.cos(a), c[1] + r * 0.62 * math.sin(a), z1 + 2.2), (c[0] + 0.1 * math.cos(a), c[1] + 0.1 * math.sin(a), ztip), 0.08, mat=MATS["copper_d"])
    b.finial(c, ztip - 0.1, 2.0, r=0.17)


def arcade(b, c, r0, r1, zt, n, mat, frac, ph=0.0, keep=None):
    """Round arches between the corbels of a ring (same n, frac, ph as its corbel_ring): the spandrels up to zt."""
    g = PI / n * (1 - frac)
    for k in range(n):
        a = ph + 2 * PI * k / n
        if keep and not keep(a, r1):
            continue
        w = r1 * g
        P = []
        for i in range(7):
            q = -math.cos(PI * i / 6)
            P.append((a + q * g, zt - .08 - w + w * math.sin(PI * i / 6)))
        at = lambda r, an, z: (c[0] + r * math.cos(an), c[1] + r * math.sin(an), z)
        for (a0, z0), (a1, z1) in zip(P, P[1:]):
            b.f([at(r1 - .03, a0, z0), at(r1 - .03, a1, z1), at(r1 - .03, a1, zt), at(r1 - .03, a0, zt)], mat)
            b.f([at(r0, a0, z0), at(r0, a1, z1), at(r1 - .03, a1, z1), at(r1 - .03, a0, z0)], mat)


def rods(b, F, ss, z):
    """Lightning rods on a ridge."""
    for s in ss:
        x, y = F(s, 0)
        pf.beam(b.bm, (x, y, z), (x, y, z + 2.3), .06, mat=MATS["iron"])


def rake(W, u0, z0, u1, z1, w, d0, d1, mat):
    """Sloping cornice along a gable: from the eave (u0, z0) to the apex (u1, z1)."""
    W.prism([(u0, z0), (u1, z1), (u1, z1 + w), (u0, z0 + w)], d0, d1, mat)


# ------------------------------------------------------------------ the Palas
def palas():
    b = B("Neuschwanstein Palas")
    HW, HE = 11.6, 7.75
    EW, RW, EE, RE = 26.2, 40.1, 26.5, 39.0
    S0, S1, N1 = 0.0, 21.8, 26.2
    sw = Wall(b, FW(S0, HW), FW(S1 + 1.0, HW))
    # --- south wall of the west block (rows read off cc_01)
    for u, n, w in ((5.0, 3, .62), (9.9, 3, .62), (15.7, 2, .62), (19.4, 3, .62)):
        sw.lights(u, 20.95, n, w, 2.35, relief=False, pane=pane())
    for u, n in ((5.0, 3), (9.9, 3), (15.7, 2), (19.4, 3)):
        sw.lights(u, 15.65, n, .6, 2.2, pane=pane(), rz=17.2)
    sw.lights(5.0, 10.5, 3, .72, 2.35, pane=pane(), rz=12.2)
    sw.blind(11.6, 10.5, 2.2, 2.7)
    sw.lights(15.7, 10.5, 2, .72, 2.35, pane=pane(), rz=12.2)
    sw.lights(19.4, 10.5, 3, .62, 2.35, pane=pane(), rz=12.2)
    sw.lights(5.0, 5.75, 3, .72, 2.0, relief=False, pane=pane())
    sw.blind(11.7, 5.75, 1.9, 2.3)
    sw.lights(15.7, 5.75, 2, .6, 2.0, relief=False, pane=pane())
    sw.lights(19.4, 5.75, 3, .6, 1.9, pane=pane(), rz=7.0)
    sw.slot(11.8, 1.0, .8, 2.1, trim="cream")
    sw.lights(16.0, 1.0, 2, .7, 1.9, relief=False, trim="cream", pane=pane())
    zg = ground([FW(s, HW) for s in range(0, 23, 3)]) - 2.0
    sw.cut(zg, EW, "lime")
    for u in (8.6, 14.0):                                # sloping buttresses
        if u < 10:
            P = [sw.p(u, zg, SEAT), sw.p(u + 1.6, zg, SEAT), sw.p(u + 1.3, 10.25, SEAT), sw.p(u + .1, 10.25, SEAT), sw.p(u, zg, 1.7), sw.p(u + 1.6, zg, 1.7), sw.p(u + 1.3, 9.95, .35), sw.p(u + .1, 9.95, .35)]
            for q in ((4, 5, 6, 7), (5, 1, 2, 6), (0, 4, 7, 3), (7, 6, 2, 3)):
                b.f([P[i] for i in q], "lime_l")
    sw.rect(13.65, 13.8, zg, 25, 0, .14, "pipe")
    sw.rect(18.0, 18.15, zg, 25, 0, .14, "pipe")
    for u in (3.3, 9.6):                                 # wrought wall anchors
        sw.rect(u - .06, u + .06, 13.3, 15.0, 0, .08, "iron")
        sw.archivolt(u - .3, 14.4, .18, .28, .08, "iron", 6)
        sw.archivolt(u + .3, 14.4, .18, .28, .08, "iron", 6)
    # --- west wall: loggia, twin windows, gable
    we = Wall(b, FW(0, -HW), FW(0, HW))
    for u in (5.2, 11.6, 18.0):
        we.lights(u, 20.95, 3, .72, 2.35, relief=False, pane=pane())
    for u in (2.75, 20.45):
        we.lights(u, 15.65, 2, .72, 2.2, pane=pane(), rz=17.2)
        we.lights(u, 10.5, 2, .72, 2.2, pane=pane(), rz=12.0)
        we.slot(u, 6.0, .7, 1.8)
    for u in (7.4, 9.6, 11.6, 13.7, 15.8):
        we.slot(u, 5.6, .75, 1.7)
    we.lights(7.6, 0.2, 2, .75, 2.2, relief=False, trim="cream", pane=pane())
    we.hole(arch_poly(14.6, -2.6, 1.9, 4.2), .6, "door", "cream")
    we.archivolt(14.6, .65, .98, 1.5, .22, "cream", 10)
    we.lights(11.6, 27.0, 3, .62, 1.8, relief=True, pane="glass")
    zg = ground([FW(-1, t) for t in range(-11, 12, 3)]) - 2.0
    we.cut(zg, EW, "lime", outline=[(0, zg), (2 * HW, zg), (2 * HW, EW), (HW, RW), (0, EW)])
    # the gable's outer skin stands 16 cm proud of the field behind its stepped blind arcade (measured on cc_11)
    def lr(c, z, r, n=7):
        return [(c - r * math.cos(PI * i / n), z + r * math.sin(PI * i / n)) for i in range(n + 1)]
    half = [(-5.73, 26.3)] + lr(-4.89, 29.1, .84) + [(-4.05, 28.75), (-3.84, 28.45), (-3.63, 28.75)] + lr(-2.81, 31.5, .82) + [(-1.99, 31.1), (-1.8, 30.8), (-1.60, 31.1)] + lr(-.86, 34.2, .74) + [(-.12, 33.85)]
    field = [(HW + x, z) for x, z in half] + [(HW, 33.6)] + [(HW - x, z) for x, z in half[::-1]]
    gw = Wall(b, we.p(0, 0, .16)[:2], we.p(2 * HW, 0, .16)[:2])
    gw.hole(field, .16, None, "lime_l")
    for sg in (-1, 1):
        gw.hole(arch_poly(HW + sg * 7.0, 26.3, 1.6, 1.15), .16, None, "lime_l")
    gw.cut(26.2, RW, "lime_l", outline=[(0, 26.2), (2 * HW, 26.2), (HW, RW)])
    we.archivolt(HW, 34.5, 1.86, 2.06, .27, "lime_d", 12)  # the stepped moulding over it
    for sg in (-1, 1):
        for x0, x1, z0, z1 in ((1.86, 2.06, 32.75, 34.5), (1.86, 4.06, 32.75, 32.94), (3.87, 4.06, 30.3, 32.75), (3.87, 6.15, 30.3, 30.49), (5.96, 6.15, 27.9, 30.3), (5.96, 8.3, 27.9, 28.09), (8.11, 8.3, 26.2, 27.9)):
            u0, u1 = sorted((HW + sg * x0, HW + sg * x1))
            we.rect(u0, u1, z0, z1, .1, .27, "lime_d")
    we.rect(17.8, 19.4, zg, 1.7, 0, .9, "lime_l")         # the buttress right of the door
    we.rect(17.7, 19.5, 1.7, 1.92, 0, 1.0, "lime_d")
    we.band(14.95, 15.0, .05, "cream")
    for W, u0, u1, d_ in ((sw, -.02, 2.3, 2.5), (we, 21.6, 2 * HW + .02, 1.5)):      # the south-west corner spreads towards its foot
        P = [W.p(u0, zg, -.1), W.p(u1, zg, -.1), W.p(u1, 14.9, -.1), W.p(u0, 14.9, -.1), W.p(u0, zg, d_), W.p(u1, zg, d_), W.p(u1, 14.9, .04), W.p(u0, 14.9, .04)]
        for q in ((4, 5, 6, 7), (5, 1, 2, 6), (0, 4, 7, 3), (7, 6, 2, 3)):
            b.f([P[i] for i in q], "lime_l")
    c = we.p(-.12, 0, .12)[:2]                            # the figure on the north-west corner, on its console and under a canopy
    b.lathe(c, [(.1, 14.2), (.34, 14.7), (.55, 15.15), (.55, 15.3)], "cream", 10, cap_top=True)
    b.lathe(c, [(.34, 15.3), (.38, 15.5), (.26, 16.5), (.33, 16.95), (.12, 17.1), (.19, 17.3), (.17, 17.5), (.03, 17.62)], "lime_l", 10)
    b.lathe(c, [(.2, 17.9), (.4, 18.0), (.42, 18.25), (.05, 18.9)], "cream", 8, cap_bot=True)
    lg0, lg1 = 5.1, 18.1                                 # the two-storey loggia
    D = 3.0
    lw = Wall(b, we.p(lg0, 0, D)[:2], we.p(lg1, 0, D)[:2])
    for k in range(5):
        for z in (10.9, 16.3):
            lw.hole(arch_poly(1.55 + k * 2.48, z, 2.12, 2.62), 1.9, "cream_d", "cream")
            lw.archivolt(1.55 + k * 2.48, z + 1.56, 1.08, 1.22, .10, "cream", 10)
    for k in range(6):                                   # white columns: single above, in pairs below, and a mask at the foot of each corbel
        u = .31 + k * 2.48
        lw.col(u, 16.3, 18.0, .02, .15, "lime_l", 9)
        for e in ((-.19, .19) if 0 < k < 5 else (0.0,)):
            lw.col(u + e, 10.9, 12.55, .02, .10, "lime_l", 8)
        m = we.p(lg0 + .5 + k * 2.4, 0, .42)[:2]
        b.lathe(m, [(.1, 5.0), (.3, 5.2), (.4, 5.55), (.36, 5.85), (.26, 6.08)], "lime_l", 9, cap_top=True)
    lw.cut(9.6, 20.2, "cream")
    for z in (9.55, 14.5, 15.2, 19.95):
        lw.band(z, z + .3, .2, "cream")
    lw.frieze(19.95, .45, .12, "cream", .5)
    lw.frieze(14.5, .4, .12, "cream", .5)
    for u, w in ((0, 1), (lw.L, -1)):
        side = Wall(b, we.p(lg0, 0, 0)[:2] if w > 0 else lw.p(lw.L, 0)[:2], lw.p(0, 0)[:2] if w > 0 else we.p(lg1, 0, 0)[:2])
        for z in (10.9, 16.3):
            side.hole(arch_poly(1.5, z, 1.7, 2.55), 1.0, "cream_d", "cream")
        side.cut(9.6, 20.2, "cream")
        for z in (9.55, 14.5, 15.2, 19.95):
            side.band(z, z + .3, .2, "cream", 0, D)
    q = [we.p(lg0, 0, 0)[:2], we.p(lg1, 0, 0)[:2], lw.p(lw.L, 0)[:2], lw.p(0, 0)[:2]]
    b.poly_prism(q, 9.3, 9.6, "cream", bottom=True)
    a0, a1, a2, a3 = we.p(lg0 - .3, 21.6, 0), we.p(lg1 + .3, 21.6, 0), lw.p(lw.L + .3, 20.25, .4), lw.p(-.3, 20.25, .4)
    slope(b, a3, a2, a1, a0, "slate")
    b.f([a3, a0, (*we.p(lg0 - .3, 0)[:2], 20.2)], "cream")
    b.f([a2, (*we.p(lg1 + .3, 0)[:2], 20.2), a1], "cream")
    for k in range(6):                                   # its great corbels, arched between
        u = lg0 + .5 + k * 2.4
        for i in range(5):
            d = D * math.sin((i + 1) / 5 * PI / 2)
            we.rect(u - .36, u + .36, 6.0 + i * .5, 6.0 + (i + 1) * .5, -.05, d, "cream")
        we.rect(u - .5, u + .5, 8.3, 8.55, -.05, D * .97, "cream")
        if k < 5:
            r_ = .70
            P_ = [(u + 2.4, 9.29), (u, 9.29), (u, 8.5)] + [(u + 1.2 + r_ * math.cos(PI - PI * i / 8), 8.5 + r_ * math.sin(PI - PI * i / 8)) for i in range(9)] + [(u + 2.4, 8.5)]
            we.prism(P_, SEAT, D * .93, "cream")
    # --- north wall of the west block, and the step between the two blocks
    a_ = 4.7 * math.cos(PI / 8)                            # the north tower's octagon, its faces square to this block
    ts, tt = 21.2, -12.3
    s0, s1 = ts - a_ - .02, ts + a_ + .02                # the wall ends on the tower's two side faces
    stub = Wall(b, FW(N1, -HW), FW(s1, -HW))
    nw = Wall(b, FW(s0, -HW), FW(0, -HW))
    cut_u = N1 - s0
    for u in (18.3 - cut_u, 22.6 - cut_u):
        nw.lights(u, 20.95, 3, .62, 2.3, relief=False, pane=pane())
        nw.lights(u, 15.65, 2, .62, 2.2, pane=pane(), rz=17.2)
        nw.lights(u, 10.5, 2, .62, 2.2, pane=pane(), rz=12.0)
        nw.slot(u, 5.7, .7, 1.9)
        nw.slot(u, 0.5, .7, 1.9)
    zg = ground([FW(s, -HW) for s in range(0, 27, 3)]) - 2.0
    nw.cut(zg, EW, "lime")
    stub.cut(zg, EW, "lime")
    st = Wall(b, FW(S1, HW), FW(N1, -HW))                # the part of the west block's end wall seen above the lower roof
    st.cut(20, EW, "slate_d", outline=[(0, 20), (st.L, 20), (st.L, EW), (st.L / 2, RW - .12), (0, EW)])
    # --- roof of the west block
    k = (RW - EW) / HW
    o = .55
    J = FE(0, 0)
    e = lambda t: S1 + (HW - t) / (2 * HW) * (N1 - S1) + .02
    slope(b, (*FW(.25, HW + o), EW - o * k), (*FW(e(HW + o), HW + o), EW - o * k), (*FW(e(0), 0), RW), (*FW(.25, 0), RW), rib=.85)
    zr_ = lambda s, t: (*FW(s, t), RW - k * abs(t))       # the north slope, notched round the tower
    w_ = math.sqrt(2) - 1
    notch = [(s0, -HW - o), (s0, tt + a_ * w_), (ts - a_ * w_, tt + a_ + .02), (ts + a_ * w_, tt + a_ + .02), (s1, tt + a_ * w_), (s1, -HW - o)]
    pts = [(.25, -HW - o)] + notch + [(e(-HW - o), -HW - o), (e(0), 0), (.25, 0)]

    def edge(s):
        if not s0 < s < s1:
            return -HW - o
        for (sa, ta), (sb, tb) in zip(notch[1:], notch[2:-1]):
            if sa <= s <= sb:
                return ta + (tb - ta) * (s - sa) / (sb - sa)
        return -HW - o
    m_ = int((e(-HW - o) - .25) / .85)
    ribs = []
    for i in range(1, m_):
        q = i / m_
        sa, sb = .25 + (e(-HW - o) - .25) * q, .25 + (e(0) - .25) * q
        t_ = edge(sa)
        ribs.append((zr_(sa + (sb - sa) * (t_ + HW + o) / (HW + o), t_), zr_(sb, 0)))
    slope_poly(b, [zr_(s, t) for s, t in pts], ribs=ribs)
    pf.beam(b.bm, (*FW(.2, 0), RW + .05), (*FW(e(0), 0), RW + .05), .3, mat=MATS["slate_d"])
    for W, L in ((sw, sw.L), (nw, nw.L)):
        W.band(25.0, 25.75, .32, "cream", 0, L)
        W.frieze(25.0, .75, .2, "cream", .85)
        W.band(15.05, 15.35, .16, "cream", 0, L)
        W.band(4.7, 5.0, .2, "lime_l", 0, L)
    we.band(25.0, 26.2, .32, "cream")
    we.frieze(25.0, .75, .2, "cream", .85)
    we.band(15.05, 15.35, .16, "cream")
    for z0, a, c in ((0, 0, HW), (0, 2 * HW, HW)):
        rake(we, a + (-.35 if a == 0 else .35), EW - .3, c, RW + .1, .62, -.6, .3, "cream")
    # corner turrets of the west gable, and the knight on its point
    for t in (HW, -HW):
        corner_turret(b, FW(.35, t + .1 * (1 if t > 0 else -1)), math.radians(33.1), 22.6, 25.7, 30.2, 35.8, r=1.08)
    x, y = FW(.1, 0)
    b.box((x, y, RW), (1.3, 1.3, 1.7), math.radians(33.1), "cream")
    z = RW + 1.7
    b.lathe((x, y), [(.55, z), (.62, z + .3), (.42, z + 1.3), (.5, z + 2.0), (.42, z + 2.35), (.16, z + 2.45), (.22, z + 2.65), (.2, z + 2.9), (.05, z + 3.05)], "bronze", 10)
    pf.beam(b.bm, (x - .2, y + .62, z), (x - .2, y + .62, z + 3.9), .09, mat=MATS["bronze"])
    pf.beam(b.bm, (x, y + .3, z + 2.0), (x - .2, y + .62, z + 2.3), .2, mat=MATS["bronze"])
    b.box((x + .1, y - .55, z + .3), (.9, .16, 1.3), math.radians(-57), "bronze")
    rods(b, FW, (4.5, 11.0, 17.5), RW)
    rods(b, FE, (9.0, 16.0, 23.0), RE)
    for s, t in ((3.0, 4.2), (7.2, 4.2), (16.0, 4.2)):
        dormer(b, FW, s, t, RW - k * t - .2, 1, k, big=False)
        dormer(b, FW, s + 1.5, -t, RW - k * t - .2, -1, k, big=False)
    for s in (5.6, 10.2, 14.8):
        dormer(b, FW, s, 7.3, RW - k * 7.3 - .2, 1, k)
        dormer(b, FW, s + 6, -7.3, RW - k * 7.3 - .2, -1, k)
    a = math.radians(33.1)
    chimney(b, *FW(7.8, HW - .15), 24.0, 29.6, a)
    chimney(b, *FW(19.5, -HW + .15), 24.0, 29.6, a)
    chimney(b, *FW(18.3, HW - 1.6), 26.0, 29.0, a, 2)

    # ================= east block
    es = Wall(b, FE(-1.0, HE), FE(32.1, HE))
    U = lambda s: s + 1.0
    for s in (9.7, 14.6, 20.0, 25.3, 29.6):
        es.lights(U(s), 20.95, 3 if s < 28 else 2, .62, 2.35, relief=False, pane=pane())
    for s in (8.2, 11.7):
        es.lights(U(s), 15.65, 2, .66, 2.2, pane=pane(), rz=17.2)
        es.slot(U(s) + .1, 6.0, .7, 1.9)
    es.lights(U(14.7), 15.65, 2, .66, 2.2, pane=pane(), rz=17.2)
    es.lights(U(11.7), 10.5, 2, .72, 2.35, pane=pane(), rz=12.2)
    es.lights(U(14.7), 10.5, 2, .72, 2.35, pane=pane(), rz=12.2)
    es.slot(U(14.9), 6.0, .7, 1.9)
    es.slot(U(8.2), 1.0, 1.0, 2.2, trim="cream")
    es.hole(arch_poly(U(11.6), .1, 1.4, 3.2), .5, "door", "cream")
    es.archivolt(U(11.6), 2.6, .74, 1.05, .16, "cream")
    es.slot(U(15.0), 1.0, 1.0, 2.2, trim="cream")
    zg = ground([FE(s, HE + 1) for s in range(0, 33, 3)]) - 2.0
    es.cut(zg, EE, "lime")
    es.rect(U(15.9), U(16.05), 0, 25, 0, .14, "pipe")
    # the bay with the swan-corner oriel
    P = [FE(16.4, HE + .01), FE(16.4, 11.65), FE(27.3, 11.65), FE(27.3, HE + .01)]
    zb = ground(P + [FE(22, 13)]) - 2
    bw, bs, be = (Wall(b, P[i], P[i + 1]) for i in range(3))
    bs.lights(2.3, 15.65, 2, .8, 2.6, pane=pane(), rz=17.4)
    bs.lights(9.4, 15.65, 2, .8, 2.6, pane=pane(), rz=17.4)
    bs.lights(4.7, 10.4, 5, .55, 2.4, relief=False, pane=pane())
    bs.lights(9.4, 10.4, 2, .72, 2.4, pane=pane(), rz=12.1)
    for u in (2.3, 5.8, 9.4):
        bs.lights(u, 5.75, 2, .7, 2.0, pane=pane(), rz=7.0)
        bs.slot(u, 1.0, 1.0, 2.1, trim="cream")
    be.lights(1.95, 15.65, 2, .66, 2.2, pane=pane(), rz=17.2)
    be.slot(1.95, 10.5, .8, 2.2)
    bw.slot(1.95, 15.65, .8, 2.2)
    for W in (bw, bs, be):
        W.cut(zb, 20.3, "lime", low=(-.4, "found"))
        W.band(20.0, 20.4, .3, "cream")
        W.frieze(20.0, .5, .15, "cream", .7)
        ends = (0 if W is bw else None, W.L if W is be else None)
        W.band(15.05, 15.35, .16, "cream", *ends)
        W.band(4.7, 5.0, .2, "lime_l", *ends)
    top = [FE(16.0, HE), FE(16.0, 12.1), FE(27.7, 12.1), FE(27.7, HE)]
    r0, r1 = (*FE(18.5, HE), 21.9), (*FE(25.2, HE), 21.9)
    slope(b, (*top[1], 20.35), (*top[2], 20.35), r1, r0, "slate")
    slope(b, (*top[0], 20.35), (*top[1], 20.35), r0, r0, "slate")
    slope(b, (*top[2], 20.35), (*top[3], 20.35), r1, r1, "slate")
    oc = FE(22.2, 12.1)
    on = (bs.p(0, 0)[:2], bs.n)
    b.lathe(oc, [(.2, 12.9), (.9, 13.6), (1.35, 14.3), (1.6, 14.7), (1.6, 15.1), (1.42, 15.1), (1.42, 19.9), (1.65, 20.0), (1.65, 20.3)], ["lime_l"] * 8, 8, ph=math.radians(22.3 + 22.5), front=on)
    for k in range(-1, 4):
        b.ring_window(oc, 1.42 * math.cos(PI / 8) + .01, math.radians(22.3 - 90) + (k - 1) * PI / 4, 15.7, .72, 3.0, wide=.12, pane=pane())
    b.lathe(oc, [(1.85, 20.3), (.1, 22.6)], "slate", 8, ph=math.radians(44.8), front=on)
    b.finial(oc, 22.5, 1.4, r=.12)
    bs.rect(.9, 3.7, 14.7, 15.0, 0, 1.0, "cream")        # its little balcony
    bs.rect(.9, 3.7, 15.0, 15.8, .85, 1.0, "cream")
    for u in (1.1, 2.3, 3.5):
        bs.rect(u - .12, u + .12, 14.1, 14.7, 0, .8, "cream")
    # terrace along the foot of the south wall, on its corbels
    T = [FE(6.0, HE + .02), FE(6.0, 10.4), FE(15.2, 10.4), FE(15.2, 13.6), FE(28.4, 13.6), FE(28.4, HE + .02),
         FE(27.32, HE + .02), FE(27.32, 11.67), FE(16.38, 11.67), FE(16.38, HE + .02)]
    b.poly_prism(T, -.45, 0, "lime_l", top="pave", bottom=True)
    for i in range(1, 4):
        W = Wall(b, T[i], T[i + 1])
        W.rect(0, W.L, .85, 1.0, -.22, .04, "lime_l")
        for j in range(int(W.L / .55)):
            W.rect(.1 + j * .55, .28 + j * .55, 0, .86, -.16, -.02, "lime_l")
        for j in range(int(W.L / 1.9) + 1):
            W.rect(j * 1.9, j * 1.9 + .4, -1.0, -.45, -1.1, -.1, "lime_l")
            W.rect(j * 1.9, j * 1.9 + .4, -1.5, -1.0, -1.3, -.6, "lime_l")
    F = [FE(6.2, 9.4), FE(15.9, 9.4), FE(15.9, 12.6), FE(27.9, 12.6)]
    for i in range(3):
        W = Wall(b, F[i], F[i + 1])
        W.cut(ground([F[i], F[i + 1], FE(22, 14)]) - 2, -.45, "found")
    # --- east gable: rows, balcony, murals (centre u = 7.75)
    eg = Wall(b, FE(32.1, HE), FE(32.1, -HE + .4))
    c = 7.65
    for u, n in ((c - 3.8, 3), (c, 2), (c + 3.85, 3)):
        eg.lights(u, 16.35, n, .66, 2.25, pane=pane(), rz=17.9)
        eg.lights(u, 11.0, n, .66, 2.35, pane=pane(), rz=12.6)
    for u in (c - 4.9, c - 3.1, c + 2.9):
        eg.slot(u, 6.3, .75, 1.9)
    eg.lights(c - .2, 6.3, 2, .7, 1.95, relief=False, pane=pane())
    eg.lights(c + .3, 1.4, 2, .7, 1.8, relief=False, pane=pane())
    eg.lights(c, 21.9, 3, .72, 2.3, pane="glasslit", rz=23.6)
    for u in (c - 1.45, c + 1.45):
        eg.lights(u, 26.85, 2, .68, 1.75, pane="glasslit", rz=28.0)
    eg.hole([(c + .42 * math.cos(i * PI / 6), 30.9 + .42 * math.sin(i * PI / 6)) for i in range(12)], .35, "glass", "lime_l")
    eg.hole(arch_poly(13.35, 5.5, 1.5, 3.2), .8, "door", "cream")
    zg = min(ground([FE(32.6, t) for t in range(-7, 9, 2)]), 0) - 1.5
    hw = eg.L
    eg.cut(zg, EE, "lime", outline=[(0, zg), (hw, zg), (hw, EE - .6), (HE, RE), (0, EE)])
    for sg in (-1, 1):                                   # stepped blind arcade
        for du, z in ((.55, 34.4), (1.5, 31.8), (2.5, 31.8), (3.6, 28.9), (4.4, 28.9)):
            eg.archivolt(c + sg * du, z, .3, .45, .09, "lime_l", 6)
        for du, z0, z1 in ((1.0, 31.9, 34.5), (3.0, 29.0, 31.9), (4.85, 21.8, 29.0)):
            eg.rect(c + sg * du - .06, c + sg * du + .06, z0, z1, -.05, .09, "lime_l")
        for du, z in ((0.0, 36.6), (2.0, 33.4), (3.9, 30.6))[0 if sg > 0 else 1:]:
            eg.prism([(c + sg * du + .26 * math.cos(i * PI / 5), z + .26 * math.sin(i * PI / 5)) for i in range(10)], -.05, .05, "lime_d")
    eg.prism([(c + .75 * math.cos(i * PI / 7), 30.9 + .75 * math.sin(i * PI / 7)) for i in range(15)] + [(c + .45 * math.cos(i * PI / 7), 30.9 + .45 * math.sin(i * PI / 7)) for i in range(14, -1, -1)], -.05, .1, "lime_l")
    for z, h, m in ((21.2, .3, "cream"), (15.95, .25, "lime_l"), (10.3, .22, "lime_l"), (4.9, .25, "lime_l"), (26.5, .16, "lime_l")):
        if z == 26.5:
            eg.rect(c - 2.8, c + 2.8, z, z + h, -.05, .14, m)
        else:
            eg.band(z, z + h, .14, m, 0, hw)
    eg.rect(c - 2.4, c + 2.4, 20.3, 20.6, 0, 1.25, "lime_l")       # balcony
    eg.rect(c - 2.4, c + 2.4, 20.6, 21.55, 1.08, 1.25, "lime_l")
    for u in (c - 2.4, c + 2.25):
        eg.rect(u, u + .15, 20.6, 21.55, 0, 1.25, "lime_l")
    for u in (c - 2.1, c - .75, c + .75, c + 2.1):
        eg.rect(u - .16, u + .16, 19.5, 20.3, 0, .9, "lime_l")
    for k in range(6):
        eg.prism(arch_poly(c - 1.9 + k * .76, 20.72, .46, .68, n=4), 1.25, 1.28, "lime_d")
    for u0, z0, u1, z1 in ((0, EE - .6, HE, RE), (hw, EE - 1.1, HE, RE)):
        rake(eg, u0 + (-.2 if u0 == 0 else .2), z0, u1, z1 + .05, .55, -.6, .28, "cream")
    M = json.load(open(os.path.join(pf.PROJECT, "data", "murals.json")))
    for key, ul in (("left", c - 4.62), ("right", c + 1.75)):       # St George, and the Virgin with the Child
        G = M[key]
        for j, row in enumerate(G):
            i = 0
            while i < len(row):                          # runs of one colour as one tile
                if row[i] < 0:
                    i += 1
                    continue
                e_ = i
                while e_ + 1 < len(row) and row[e_ + 1] == row[i]:
                    e_ += 1
                z = 28.25 - j * .1
                b.f([eg.p(ul + i * .1, z - .1, .05), eg.p(ul + (e_ + 1) * .1, z - .1, .05), eg.p(ul + (e_ + 1) * .1, z, .05), eg.p(ul + i * .1, z, .05)], "mural%d" % row[i])
                i = e_ + 1
    # the main portal's surround
    eg.rect(12.0, 12.5, 5.3, 9.6, 0, .5, "cream")
    eg.rect(14.2, 14.7, 5.3, 9.6, 0, .5, "cream")
    eg.archivolt(13.35, 7.95, .78, 1.1, .35, "cream", 10)
    eg.rect(11.8, 14.9, 9.6, 10.1, 0, .7, "cream")
    oct_turret(b, FE(32.0, HE + .1), 11.0, 15.3, 27.0, 34.0)
    oct_turret(b, FE(32.0, -HE + .3), 11.0, 15.3, 27.0, 34.0)
    x, y = FE(32.0, 0)
    a = math.radians(22.3)
    b.box((x, y, RE), (1.2, 1.2, 1.4), a, "cream")       # the lion
    z = RE + 1.4
    b.box((x, y, z), (1.3, .7, .25), a, "bronze")
    pf.beam(b.bm, (*FE(31.6, 0), z + .25), (*FE(32.1, 0), z + 1.4), .6, mat=MATS["bronze"])
    b.lathe(FE(32.2, 0), [(.1, z + 1.0), (.42, z + 1.2), (.46, z + 1.6), (.3, z + 1.95), (.05, z + 2.05)], "bronze", 9)
    for t in (-.22, .22):
        pf.beam(b.bm, (*FE(32.35, t), z + .2), (*FE(32.3, t), z + 1.2), .2, mat=MATS["bronze"])
    # --- north wall
    en = Wall(b, FE(32.1, -HE + .4), FE(-1, -HE + .4))
    for s in (24.5, 28.0, 12.0, 6.0):
        en.lights(32.1 - s, 20.95, 3, .62, 2.3, relief=False, pane=pane())
    for s in (12.0, 6.5):
        for z in (15.65, 10.5):
            en.lights(32.1 - s, z, 2, .62, 2.2, pane=pane(), rz=z + 1.6)
        en.slot(32.1 - s, 5.8, .7, 1.9)
        en.slot(32.1 - s, .8, .7, 1.9)
    for s in (24.5, 28.5):
        en.lights(32.1 - s, 13.5, 2, .62, 2.2, pane=pane(), rz=15.1)
    zg = ground([FE(s, -HE - 1) for s in range(0, 33, 3)]) - 2.0
    en.cut(zg, EE, "lime")
    for W, gap in ((es, (U(16.38), U(27.32))), (en, (32.1 - 22.02, 32.1 - 15.78))):    # the bay and the cross wing
        W.band(25.0, 25.8, .32, "cream", 0, W.L)
        W.frieze(25.0, .75, .2, "cream", .85)
        for u0, u1 in ((0, gap[0]), (gap[1], W.L)):
            W.band(15.05, 15.35, .16, "cream", u0, u1)
            W.band(4.7, 5.0, .2, "lime_l", u0, u1)
    k = (RE - EE) / HE
    slope(b, (*FE(-.3, HE + o), EE - o * k), (*FE(31.9, HE + o), EE - o * k), (*FE(31.9, 0), RE), (*FE(-.3, 0), RE), rib=.85)
    slope(b, (*FE(31.9, -HE - o + .4), EE - o * k), (*FE(-.3, -HE - o + .4), EE - o * k), (*FE(-.3, 0), RE), (*FE(31.9, 0), RE), rib=.85)
    pf.beam(b.bm, (*FE(0, 0), RE + .05), (*FE(31.6, 0), RE + .05), .3, mat=MATS["slate_d"])
    for s in (9.8, 14.8, 20.6):
        dormer(b, FE, s, 4.6, RE - k * 4.6 - .2, 1, k)
        dormer(b, FE, s, -4.4, RE - k * 4.4 - .2, -1, k)
    a = math.radians(22.3)
    chimney(b, *FE(11.9, HE - .15), 24.0, 29.6, a, 2)
    chimney(b, *FE(17.2, HE - .15), 24.0, 29.6, a, 2)
    chimney(b, *FE(28.2, HE - .3), 24.0, 30.4, a, 3, 1.9)
    chimney(b, *FE(28.4, -HE + .6), 24.0, 30.0, a, 2)
    chimney(b, *FE(8.0, -HE + .6), 24.0, 30.0, a, 2)
    # tall stack leaning on the back of the south stair tower (hidden behind it in cc_01, right of it in cc_02)
    x, y = -44.4, -26.7
    for z, w, h in ((26.0, 1.25, 12.2), (38.2, 1.65, .35), (38.55, 1.25, 4.0), (42.5, 1.6, .35), (42.85, .85, 3.0), (45.8, 1.15, .3), (46.1, .7, .5)):
        b.box((x, y, z), (w, w, h), a, "cream_d")
    # --- cross wing on the north, and the winter garden between it and the Knights' House
    X = [FE(15.8, -HE + .39), FE(22.0, -HE + .39), FE(22.0, -13.0), FE(15.8, -13.4)]
    zb = ground(X) - 2
    for i in (1, 2, 3):
        W = Wall(b, X[i], X[(i + 1) % 4])
        for z in (20.0, 15.6, 10.5, 5.6, .5):
            W.lights(W.L / 2, z, 2, .7, 2.1, pane=pane(), rz=z + 1.6)
        ol = [(0, zb), (W.L, zb), (W.L, 25), (W.L / 2, 32.6), (0, 25)] if i == 2 else None
        W.cut(zb, 25, "lime", outline=ol)
        ends = (0 if i == 1 else None, W.L if i == 3 else None)      # flush where they meet the Palas
        W.band(24.5, 25.0, .25, "cream", *ends)
        W.frieze(24.5, .5, .15, "cream", .7)
        W.band(15.05, 15.35, .16, "cream", *ends)
        if i == 2:
            rake(W, -.3, 24.7, W.L / 2, 32.7, .5, -.5, .25, "cream")
            rake(W, W.L + .3, 24.7, W.L / 2, 32.7, .5, -.5, .25, "cream")
    m0, m1 = FE(18.9, -3.4), FE(18.9, -13.2)
    slope(b, (*FE(15.4, -13.3), 24.7), (*FE(15.4, -6), 24.7), (*m0, 32.6), (*m1, 32.6))
    slope(b, (*FE(22.4, -6), 24.7), (*FE(22.4, -13.0), 24.7), (*m1, 32.6), (*m0, 32.6))
    for t0, t1 in ((22.0, 30.2),):
        X = [FE(t0, -7), FE(t1, -7), FE(t1, -11.4), FE(t0, -12.6)]
        W = Wall(b, X[2], X[3])
        zb = ground(X) - 2
        for u in (2.2, 5.9):
            W.lights(u, 14.8, 3, .8, 3.0, pane="glasslit", rz=17.0)
            W.lights(u, 9.8, 2, .7, 2.2, pane=pane(), rz=11.4)
            W.slot(u, 4.8, .7, 1.9)
            W.slot(u, -.4, .7, 1.9)
        W.cut(zb, 19.4, "lime")
        W.band(19.0, 19.5, .25, "cream")
        E_ = Wall(b, X[1], X[2])
        E_.cut(zb, 19.4, "lime")
        slope(b, (*FE(t1 + .3, -11.8), 19.3), (*FE(t0, -13.0), 19.3), (*FE(t0, -7), 21.2), (*FE(t1 + .3, -7), 21.2))
        b.f([(*X[1], 19.3), (*X[2], 19.3), (*FE(t1, -7), 21.1)], "lime")
    return b.done()


# ------------------------------------------------------------------ towers
def towers():
    b = B("Neuschwanstein north tower")
    c = NTW
    zg = ground([(c[0] + 5 * math.cos(a), c[1] + 5 * math.sin(a)) for a in range(6)]) - 2
    ph = math.radians(33.1 + 22.5)
    b.lathe(c, [(5.3, zg), (5.1, -4), (4.7, -3.8), (4.7, 15.05), (4.86, 15.1), (4.86, 15.35), (4.7, 15.4), (4.7, 25.0), (4.95, 25.1), (4.95, 25.8), (4.7, 25.85), (4.7, 38.0)], "lime", 8, ph=ph, cap_top=True)
    b.corbel_ring(c, 4.5, 5.35, 36.6, 38.6, 24, "cream", .42)
    arcade(b, c, 4.5, 5.35, 38.6, 24, "cream", .42)
    b.lathe(c, [(4.4, 37.6), (4.4, 38.6), (5.4, 38.6), (5.4, 39.4), (5.55, 39.5), (5.55, 39.8), (5.4, 39.85), (5.4, 41.2), (5.05, 41.2), (5.05, 40.0), (3.4, 40.0)], ["cream"] * 9 + ["pave"], 8, ph=ph)
    for k in range(8):
        a = ph + PI / 8 + k * PI / 4
        t, n = (-math.sin(a), math.cos(a)), (math.cos(a), math.sin(a))
        R = 5.4 * math.cos(PI / 8)
        W = Wall(b, (c[0] + n[0] * R - t[0] * 2.05, c[1] + n[1] * R - t[1] * 2.05), (c[0] + n[0] * R + t[0] * 2.05, c[1] + n[1] * R + t[1] * 2.05))
        for i in range(4):
            W.archivolt(.55 + i, 40.0, .30, .42, .06, "cream_d", 6)
        for z in ((3, 8.5, 13, 18, 22, 29, 33.5) if k % 2 == 0 else (5.5, 11, 16, 20.5, 31)):
            b.ring_window(c, 4.7 * math.cos(PI / 8) + .02, a, z, .6, 1.7, pane=pane())
    r = 3.55
    b.lathe(c, [(r, 39.9), (r, 47.2), (r + .1, 47.3), (r + .1, 47.6), (r, 47.65), (r, 49.8)], "lime", 40)
    ta = math.radians(-118)                              # the small stair turret on its corbel
    tq = (c[0] + 3.35 * math.cos(ta), c[1] + 3.35 * math.sin(ta))
    tr = lambda z: float(np.interp(z, (48.9, 49.75, 50.42, 50.5), (1.36, 1.67, 1.67, 1.55)))
    clear = lambda a, rr: math.hypot(c[0] + rr * math.cos(a) - tq[0], c[1] + rr * math.sin(a) - tq[1]) > 1.9
    for i in range(26):
        a = 2 * PI * (i + .5) / 26
        if clear(a, 4.3):
            b.arc_block(c, a, PI / 26 * .40, r - .05, 4.45, 47.4 + 2.4 * .55, 49.82, "cream", z0in=47.4)
    arcade(b, c, r, 4.45, 49.8, 26, "cream", .40, keep=clear)
    b.lathe(c, [(r, 49.0), (r + .3, 49.7), (4.5, 49.7), (4.5, 50.3), (4.68, 50.4), (4.68, 50.7), (4.5, 50.75), (4.5, 51.6), (4.15, 51.6), (4.15, 50.8), (2.9, 50.8)], ["cream"] * 9 + ["pave"], 40, cut=(tq, tr))
    for i in range(24):
        a = 2 * PI * (i + .5) / 24
        if clear(a, 4.32):
            b.arc_block(c, a, PI / 24 * .62, 4.15, 4.5, 51.6, 52.5, "cream")
    for k in range(5):
        a = math.radians(-120 + 72 * k)
        b.ring_window(c, r + .01, a, 41.3, .7, 1.5)
        if k % 2 == 0:
            t, n = (-math.sin(a + .45), math.cos(a + .45)), (math.cos(a + .45), math.sin(a + .45))
            W = Wall(b, (c[0] + n[0] * r - t[0], c[1] + n[1] * r - t[1]), (c[0] + n[0] * r + t[0], c[1] + n[1] * r + t[1]))
            W.prism([(1 + .72 * math.cos(i * PI / 8), 45.2 + .72 * math.sin(i * PI / 8)) for i in range(16)], -.3, .1, "lime_l")
            W.prism([(1 + .4 * math.cos(i * PI / 6), 45.2 + .4 * math.sin(i * PI / 6)) for i in range(12)], 0, .13, "glass")
    b.lathe(c, [(2.95, 50.8), (2.95, 54.3), (3.15, 54.4), (3.15, 54.7)], "lime", 36, cap_top=True)
    for k in range(8):
        b.ring_window(c, 2.96, k * PI / 4 + .3, 52.3, .55, 1.3, pane=pane())
    b.lathe(c, [(3.4, 54.6), (3.42, 54.75), (2.15, 59.0), (2.2, 59.05), (.12, 65.8)], "copper", 20, cap_bot=True)
    for k in range(20):
        a = k * PI / 10
        P = lambda r_, z: (c[0] + r_ * math.cos(a), c[1] + r_ * math.sin(a), z)
        pf.beam(b.bm, P(3.42, 54.8), P(2.17, 59.0), .07, mat=MATS["copper_d"])
        pf.beam(b.bm, P(2.2, 59.05), P(.13, 65.8), .07, mat=MATS["copper_d"])
    for k in range(4):                                   # lucarnes in the spire
        a = math.radians(20 + 90 * k)
        t, n = (-math.sin(a), math.cos(a)), (math.cos(a), math.sin(a))
        W = Wall(b, (c[0] + n[0] * 2.75 - t[0] * .45, c[1] + n[1] * 2.75 - t[1] * .45), (c[0] + n[0] * 2.75 + t[0] * .45, c[1] + n[1] * 2.75 + t[1] * .45))
        W.prism([(0, 57.0), (.9, 57.0), (.9, 58.2), (.45, 58.8), (0, 58.2)], -.9, 0, "door")
        W.prism([(.45 + .27 * math.cos(i * PI / 5), 57.8 + .27 * math.sin(i * PI / 5)) for i in range(10)], 0, .04, "glass")
    b.finial(c, 65.6, 5.85, r=.24)
    for a_ in (0.0, PI / 2):
        b.box((c[0], c[1], 69.6), (1.3, .07, .08), a_, "bronze")
    vb = B("Neuschwanstein weather vane")                 # the pennant on the spire, its point to +Y, turned by the wind
    W = Wall(vb, (c[0], c[1] - 1.0), (c[0], c[1] + 1.0))
    for poly in ([(.2, 70.78), (.75, 70.82), (.75, 70.98), (.2, 71.22), (.4, 70.98)], [(.7, 70.86), (1.55, 70.86), (1.55, 70.93), (.7, 70.93)],
                 [(1.5, 70.72), (1.95, 70.9), (1.5, 71.08)]):
        W.prism(poly, -.025, .025, "bronze")
        vb.f([W.p(u, z, -.025) for u, z in poly[::-1]], "bronze")
    vane = vb.done()
    if hasattr(pf, "spin"):
        pf.spin(vane, (c[0], c[1], 70.9), (0, 0, 1), wind=True)
    a, q = ta, tq
    b.lathe(q, [(.12, 46.0), (.4, 46.5), (.45, 47.0), (.8, 47.6), (.9, 48.2), (1.3, 48.9), (1.62, 49.8), (1.62, 50.4), (1.5, 50.45), (1.5, 56.6), (1.7, 56.7), (1.7, 57.0)], ["cream"] * 8 + ["lime"] * 3, 20, cap_bot=True, cap_top=True)
    for k in range(3):
        b.ring_window(q, 1.51, a + (k - 1) * 1.1, 53.3, .5, 1.3)
    b.cone_roof(q, 1.95, 56.95, 61.4, "copper", 14)
    b.finial(q, 61.2, .9, r=.13)
    b.box((c[0] + 2.2 * math.cos(2.4), c[1] + 2.2 * math.sin(2.4), 55), (.5, .5, 7.2), .4, "cream_d")
    b.done()

    b = B("Neuschwanstein south stair tower")
    c = STW
    zg = ground([(c[0] + 3 * math.cos(a), c[1] + 3 * math.sin(a)) for a in range(6)]) - 2
    b.lathe(c, [(3.35, zg), (3.1, -4), (3.1, 15.3), (2.72, 15.9), (2.72, 27.8), (2.9, 28.2), (3.35, 29.3), (3.45, 29.9), (3.6, 30.0), (3.6, 30.35), (2.5, 30.35)], ["lime"] * 4 + ["lime_l"] * 5 + ["pave"], 32)
    b.merlons(c, 3.38, 3.55, 30.35, 31.1, 32, "lime_l", .5)
    b.lathe(c, [(3.32, 31.1), (3.62, 31.1), (3.62, 31.32), (3.32, 31.32), (3.32, 31.1)], "lime_l", 32)
    b.lathe(c, [(2.6, 30.3), (2.6, 36.3), (2.75, 36.6), (3.0, 37.0), (3.0, 37.5), (3.14, 37.55), (3.14, 37.8), (3.0, 37.85), (3.0, 38.2), (2.7, 38.2), (2.7, 37.9), (2.0, 37.9)], ["lime"] * 2 + ["cream"] * 8 + ["pave"], 32)
    b.merlons(c, 2.7, 3.0, 38.2, 39.0, 18, "cream", .62)
    b.corbel_ring(c, 2.6, 2.98, 36.0, 37.0, 24, "cream", .45)
    for k in range(9):                                   # blind arcade round the lantern
        a = k * 2 * PI / 9 - .9
        b.ring_window(c, 2.55, a, 31.0, .95, 3.0, frame="lime_l", pane="lime_d" if k % 3 else "glass", wide=.18)
    for a0, zs in ((-1.75, (1.4, 6.2, 11.4, 17.0, 23.4)), (-.75, (3.8, 8.8, 14.0, 20.2, 26.0)), (-2.75, (3.8, 8.8, 14.0, 20.2))):
        for z in zs:
            b.ring_window(c, 3.11 if z < 14.5 else 2.73, a0, z, .62, 1.7, pane=pane())
    b.lathe(c, [(3.12, 4.7), (3.24, 4.75), (3.24, 5.0), (3.12, 5.05)], "lime_l", 32)
    b.cone_roof(c, 2.62, 38.0, 48.8, "copper", 18)
    for k in range(4):
        a = k * PI / 2 - 1.2
        t, n = (-math.sin(a), math.cos(a)), (math.cos(a), math.sin(a))
        W = Wall(b, (c[0] + n[0] * 2.15 - t[0] * .4, c[1] + n[1] * 2.15 - t[1] * .4), (c[0] + n[0] * 2.15 + t[0] * .4, c[1] + n[1] * 2.15 + t[1] * .4))
        W.prism([(0, 41.0), (.8, 41.0), (.8, 42.2), (.4, 42.9), (0, 42.2)], -.8, 0, "copper_d")
        W.prism(arch_poly(.4, 41.2, .46, 1.1), 0, .04, "glass")
    b.finial(c, 48.6, 3.6, r=.22)
    b.done()

    # ---- the square tower
    b = B("Neuschwanstein square tower")
    c = VT
    rot = math.radians(21.0)
    ca, sa = math.cos(rot), math.sin(rot)
    q = lambda u, v: (c[0] + u * ca - v * sa, c[1] + u * sa + v * ca)
    h, H = 4.4, 5.33
    zg = ground([q(x, y) for x in (-6, 0, 6) for y in (-6, 0, 6)]) - 2
    C = [q(-h, -h), q(h, -h), q(h, h), q(-h, h)]
    CO = [q(-H, -H), q(H, -H), q(H, H), q(-H, H)]
    for i in range(4):                                   # 0 south (court), 1 east, 2 north, 3 west
        W = Wall(b, C[i], C[(i + 1) % 4])
        if i in (0, 1):
            for u in (2.5, 6.3):
                W.lights(u, .9 if i == 0 else 1.0, 2, .95, 2.9, pane=pane(), rz=3.1)
        if i == 0:
            W.lights(4.4, 8.6, 2, .55, 2.0, pane=pane(), rz=10.0)
            W.lights(4.4, 13.4, 2, .5, 1.5, arch=False, relief=False, cols=False)
            W.lights(3.6, 18.4, 2, .5, 1.5, arch=False, relief=False, cols=False)
        else:
            for u, z in ((2.4, 7.2), (6.2, 7.2), (6.2, 12.6), (2.4, 12.6), (6.2, 17.6), (2.4, 18.6)):
                W.slot(u, z, .55, 1.6, arch=z < 9)
        if i == 2:
            for z in (-9, -4):
                W.lights(4.4, z, 2, .6, 1.8, pane=pane(), rz=z + 1.3)
        W.cut(zg, 28.2, "lime")
        W.band(5.6, 5.9, .12, "lime_l", 0, W.L)
        # the flared gallery on pointed arches
        V = Wall(b, CO[i], CO[(i + 1) % 4])
        L = V.L
        d = H - h
        pw = 1.15                                        # pier width; three arches between four piers
        aw = (L - 4 * pw) / 3
        P = [(L, 28.0), (0, 28.0), (0, 24.0), (pw, 24.0)]
        for j in range(3):
            a0 = pw + j * (aw + pw)
            mid = a0 + aw / 2
            zs = 24.6
            P += [(a0, zs)] + [(a0 + aw - aw * math.cos(t), zs + aw * math.sin(t)) for t in (.2, .4, .6, .8, .95)] + [(mid, zs + aw * .866)]
            P += [(a0 + aw * math.cos(t), zs + aw * math.sin(t)) for t in (.95, .8, .6, .4, .2)] + [(a0 + aw, zs), (a0 + aw, 24.0)]
            if j < 2:
                P.append((a0 + aw + pw, 24.0))
        P.append((L, 24.0))
        V.prism(P, -d, 0, "lime_l")
        for j in range(3):
            a0 = pw + j * (aw + pw)
            zs = 24.6
            H_ = [(a0 + aw - aw * math.cos(t), zs + aw * math.sin(t)) for t in (0, .35, .7, PI / 3)] + [(a0 + aw * math.cos(t), zs + aw * math.sin(t)) for t in (.7, .35, 0)]
            O_ = [(u_ + (u_ - a0 - aw / 2) * .14, z_ + (z_ - zs) * .14 + .03) for u_, z_ in H_]
            for i_ in range(len(H_) - 1):
                V.prism([H_[i_], H_[i_ + 1], O_[i_ + 1], O_[i_]], 0, .09, "lime")
        for j in range(4):                               # flared piers
            u0 = j * (aw + pw)
            u1 = u0 + pw
            f = lambda u: min(max(u, d), L - d)          # they start on the shaft below
            A_, B_ = V.p(f(u0), 22.0, -d), V.p(f(u1), 22.0, -d)
            A1, B1 = V.p(u0, 24.05, 0), V.p(u1, 24.05, 0)
            Ai, Bi = V.p(f(u0), 24.05, -d), V.p(f(u1), 24.05, -d)
            b.f([A_, B_, B1, A1], "lime_d")
            b.f([A_, A1, Ai], "lime_d")
            b.f([B_, Bi, B1], "lime_d")
        V.rect(-.22, V.L + .22, 28.0, 28.35, -.1, .22, "lime_l")
    b.poly_prism(CO, 27.9, 28.34, "lime_l", top="pave", bottom=True)
    r = 3.5
    b.lathe(c, [(r, 28.3), (r, 33.4)], "lime", 36)
    b.corbel_ring(c, r, 4.25, 33.0, 34.8, 20, "lime_l", .42)
    arcade(b, c, r, 4.25, 34.7, 20, "lime_l", .42)
    b.lathe(c, [(r, 33.4), (r, 34.4), (4.3, 34.7), (4.3, 35.3), (4.42, 35.35), (4.42, 35.6), (4.3, 35.65), (4.3, 36.6), (3.9, 36.6), (3.9, 35.9), (2.5, 35.9)], ["lime_l"] * 9 + ["pave"], 36)
    b.merlons(c, 3.9, 4.3, 36.6, 37.9, 18, "lime_l", .72)
    b.lathe(c, [(3.7, 35.9), (3.7, 37.9)], "iron", 24)
    for k in range(8):
        a = k * PI / 4 + rot
        t, n = (-math.sin(a), math.cos(a)), (math.cos(a), math.sin(a))
        W = Wall(b, (c[0] + n[0] * r - t[0] * .5, c[1] + n[1] * r - t[1] * .5), (c[0] + n[0] * r + t[0] * .5, c[1] + n[1] * r + t[1] * .5))
        W.rect(.12, .88, 30.0, 30.75, -.2, .06, "lime_l")
        W.rect(.24, .76, 30.1, 30.62, 0, .09, "glass")
    b.cone_roof(c, 4.55, 38.0, 42.2, "slate", 20)
    b.finial(c, 42.0, 1.5, r=.22)
    b.box((*q(-1.6, 1.0), 39), (.6, .6, 3.0), rot, "lime_d")
    b.done()


# ------------------------------------------------------------------ Kemenate (the Bower, south side of the court)
def kemenate():
    b = B("Neuschwanstein Kemenate")
    TOP = 13.2
    floors = (10.0, 5.5, 1.1)
    T = 4.96
    # east part
    s = Wall(b, KF(-8.2, T), KF(0, T))
    for u in (2.6, 5.7):
        s.lights(u, 10.0, 2, .62, 1.9, relief=False, pane=pane())
        s.slot(u, 5.5, .6, 1.8)
        s.slot(u, 1.1, .6, 1.8)
    zb = ground([KF(-8, T + 1), KF(-4, T + 2), KF(0, T + 1)]) - 2
    s.cut(zb, TOP, "lime", low=(-.3, "found"))
    e = Wall(b, KF(0, T), KF(0, -T))
    e.lights(T, 9.9, 2, .95, 2.4, pane="glasslit", rz=11.7)
    for u in (2.6, 7.3):
        e.lights(u, 5.5, 2, .62, 1.8, pane=pane(), rz=6.6)
    e.lights(3.0, 1.1, 2, .7, 1.9, pane=pane(), rz=2.3)
    e.hole(arch_poly(6.8, .05, 1.2, 2.5), .4, "door", "lime_l")
    zb = ground([KF(1, t) for t in (-4, 0, 5)]) - 2
    e.cut(zb, TOP, "lime", outline=[(0, zb), (2 * T, zb), (2 * T, TOP), (T, 17.0), (0, TOP)])
    rake(e, -.2, TOP - .1, T, 17.05, .42, -.5, .22, "lime_l")
    rake(e, 2 * T + .2, TOP - .1, T, 17.05, .42, -.5, .22, "lime_l")
    for u in (0.3, 2 * T - .3, T):                       # round-capped acroteria
        z = 17.1 if u == T else TOP - .2
        e.rect(u - .45, u + .45, z, z + .9, -.7, .25, "lime_l")
        e.prism([(u + .5 * math.cos(i * PI / 8), z + .9 + .5 * math.sin(i * PI / 8)) for i in range(9)], -.7, .3, "lime_l")
    n = Wall(b, KF(0, -T), KF(-22.3, -T))
    for i, u in enumerate((2.6, 6.4, 10.2, 14.0, 17.8)):
        n.lights(u, 10.0, 2, .62, 1.9, relief=False, pane=pane())
        n.lights(u, 5.5, 2, .62, 1.8, pane=pane(), rz=6.6)
        if i == 2:
            n.hole(arch_poly(u, .05, 1.3, 2.7), .4, "door", "lime_l")
        else:
            n.lights(u, 1.1, 2, .62, 1.9, pane=pane(), rz=2.3)
    n.cut(ground([KF(-22, -T - 1), KF(-10, -T - 1)]) - 2, TOP, "lime")
    # west part, set back, with the tall arched recess
    w = Wall(b, KF(-19.0, 2.6), KF(-13.6, 2.6))
    for u in (1.6, 3.6):
        for z in floors:
            w.slot(u, z, .55, 1.8)
    zb = ground([KF(-18, 3.6), KF(-14, 3.6)]) - 3
    w.hole(arch_poly(2.9, zb + .3, 2.0, -5.8 - zb - .3), 1.4, "found", "found")
    w.cut(zb, TOP, "lime", low=(-.3, "found"))
    ww = Wall(b, KF(-22.3, -T), KF(-22.3, 2.6))
    ww.cut(-4, TOP, "lime", outline=[(0, -4), (7.56, -4), (7.56, TOP), (T, 16.8), (0, TOP)])
    # polygonal bay
    c = KF(-11.06, 4.4)
    zb = ground([(c[0] + 3.4 * math.cos(a), c[1] + 3.4 * math.sin(a)) for a in (-.5, -1.2, -2, -2.6)]) - 2
    ph = math.radians(22.1) - PI / 2 - PI / 10
    R = 3.2
    pts = [(c[0] + R * math.cos(ph + (k - 2) * PI / 5), c[1] + R * math.sin(ph + (k - 2) * PI / 5)) for k in range(6)]
    for k in range(5):
        W = Wall(b, pts[k], pts[k + 1])
        u = W.L / 2
        if k in (1, 2, 3):
            W.lights(u, 10.0, 2, .55, 1.9, relief=False, pane=pane())
            for z in (5.5, 1.1):
                if k == 3:
                    W.blind(u, z, 1.15, 1.8)
                else:
                    W.lights(u, z, 2, .5, 1.75, pane=pane(), rz=z + 1.15, gap=.2)
        W.cut(zb, TOP, "lime", low=(-.3, "found"))
        for z in (9.0, 4.5):
            W.band(z, z + .28, .14, "lime_l", 0, W.L)
        W.band(TOP - .5, TOP, .24, "lime_l", 0, W.L)
        W.band(-.55, -.25, .2, "lime_l", 0, W.L)
    b.lathe(c, [(R + .45, TOP - .02), (R * .5, 15.6), (.1, 18.0)], "copper_l", 10, ph=ph, cap_bot=True)
    b.finial(c, 17.9, .8, r=.1)
    # roof
    rz = 17.0
    slope(b, (*KF(-8.6, T + .45), TOP - .25), (*KF(-.2, T + .45), TOP - .25), (*KF(-.2, 0), rz), (*KF(-8.6, 0), rz), "copper_l")
    slope(b, (*KF(-22.2, 3.0), TOP - .25), (*KF(-8.4, 3.0), TOP - .25), (*KF(-8.4, 0), rz), (*KF(-22.2, 0), rz), "copper_l")
    slope(b, (*KF(-.2, -T - .45), TOP - .25), (*KF(-22.2, -T - .45), TOP - .25), (*KF(-22.2, 0), rz), (*KF(-.2, 0), rz), "copper_l")
    for W in (s, n, w, e):
        for z in (9.0, 4.5):
            W.band(z, z + .28, .14, "lime_l", 0, W.L)
        if W is not e:
            W.band(TOP - .5, TOP, .24, "lime_l", 0, W.L)
        if W in (s, w):
            W.band(-.55, -.25, .2, "lime_l", 0, W.L)
    # square stair tower with its bell-cast copper roof
    P = [(-13.6, -27.2), (-8.3, -26.0), (-9.2, -20.8), (-14.4, -22.0)]
    zb = ground(P + [(-11, -28)]) - 2
    for i in range(4):
        W = Wall(b, P[i], P[(i + 1) % 4])
        for z in floors + ((-3.8,) if i == 0 else ()):
            W.slot(W.L / 2 + (.8 if i == 0 else 0), z, .55, 1.8)
        W.cut(zb, 16.2, "lime", low=(-.3, "found"))
        for z in (9.0, 4.5):
            W.band(z, z + .28, .14, "lime_l", 0, W.L)
        W.band(15.8, 16.25, .24, "lime_l", 0, W.L)
        W.band(-.55, -.25, .2, "lime_l", 0, W.L)
    c = (sum(p[0] for p in P) / 4, sum(p[1] for p in P) / 4)
    a = math.atan2(P[1][1] - P[0][1], P[1][0] - P[0][0])
    b.lathe(c, [(4.35, 16.2), (4.3, 16.35), (2.9, 17.2), (1.7, 18.3), (.8, 19.6), (.1, 20.8)], "copper_l", 4, ph=a + PI / 4, cap_bot=True)
    b.finial(c, 20.7, .9, r=.11)
    # low link to the Palas
    P = [(-18.8, -24.5), (-14.1, -22.8), (-14.0, -18.0), (-20.0, -20.4)]
    zb = ground(P + [(-17, -25)]) - 2
    for i in range(4):
        W = Wall(b, P[i], P[(i + 1) % 4])
        if i == 0:
            W.lights(W.L / 2, 6.0, 3, .5, 1.6, pane=pane(), rz=7.0)
            W.lights(W.L / 2, 1.5, 3, .4, 1.3, pane=pane(), rz=2.5)
        W.cut(zb, 9.4, "lime", low=(-.3, "found"))
        W.band(9.0, 9.4, .2, "lime_l", 0, W.L)
        W.band(4.5, 4.78, .14, "lime_l", 0, W.L)
    slope(b, (-19.0, -25.0, 9.35), (-13.9, -23.2, 9.35), (-13.9, -18.2, 11.2), (-19.4, -20.3, 11.2), "slate")
    b.poly_prism(P, 9.2, 9.42, "slate")
    return b.done()


def half_plane(P, o, n, gap=.04):
    """The part of an outline that lies at least `gap` in front of a wall (a point o on it, its outward normal n)."""
    d = lambda p: (p[0] - o[0]) * n[0] + (p[1] - o[1]) * n[1] - gap
    out = []
    for i in range(len(P)):
        a, c = P[i - 1], P[i]
        da, dc = d(a), d(c)
        if (da >= 0) != (dc >= 0):
            k = da / (da - dc)
            out.append((a[0] + (c[0] - a[0]) * k, a[1] + (c[1] - a[1]) * k))
        if dc >= 0:
            out.append(c)
    return out


# ------------------------------------------------------------------ Knights' House, connecting gallery, north ranges
def north_range():
    b = B("Neuschwanstein Knights House")
    ap, zr, ze = 10.0, 19.8, 13.4
    g = Wall(b, RF(0, 0), RF(18, 0))
    for u in (2.4, 6.0, 10.0, 14.0, 16.6):
        g.lights(u, 9.4, 2, .62, 2.0, pane=pane(), rz=10.8)
        g.lights(u, 5.1, 2, .62, 2.0, pane=pane(), rz=6.5)
        if u in (2.4, 10.0):
            g.slot(u, .9, .8, 2.1)
        else:
            g.lights(u, .9, 2, .7, 2.1, pane=pane(), rz=2.4)
    g.lights(ap, 14.2, 3, .62, 2.1, pane="glasslit", rz=15.7)
    g.cut(-2, ze, "lime", outline=[(0, -2), (18, -2), (18, ze), (ap, zr), (0, ze)])
    rake(g, -.2, ze - .2, ap, zr + .05, .45, -.5, .22, "lime_l")
    rake(g, 18.2, ze - .2, ap, zr + .05, .45, -.5, .22, "lime_l")
    for z in (4.4, 8.7, 12.9):
        g.band(z, z + .28, .14, "lime_l", 0, 18)
    g.frieze(12.9, .5, .1, "lime_l", .75)
    A = [RF(18, 0), RF(22.6, -3.4), RF(22.6, -8.9), RF(10, -8.9), RF(10, -14.1), RF(-.5, -13.4), RF(0, 0)]
    for i in range(6):
        W = Wall(b, A[i], A[i + 1])
        if i == 0:                                       # over the gallery's roof, which leans against it
            W.cut(9.0, ze, "lime")
            W.band(ze - .5, ze, .22, "lime_l", 0, W.L)
            W.frieze(ze - .5, .5, .1, "lime_l", .75)
            continue
        zb = ground([A[i], A[i + 1]]) - 2
        nn = max(1, int(W.L / 3.6))
        gable = i == 4
        for k in range(nn):
            u = W.L * (k + .5) / nn
            for z in (9.4, 5.1, .9, -4.0, -9.0):
                if z > zb + 3 and W.L > 2.5:
                    if z > 0:
                        W.lights(u, z, 2, .6, 1.9, pane=pane(), rz=z + 1.3)
                    else:
                        W.slot(u, z, .6, 1.7)
        ol = [(0, zb), (W.L, zb), (W.L, ze), (.3, zr - .2), (0, zr)] if gable else None
        W.cut(zb, ze, "lime", outline=ol)
        W.band(-.6, -.3, .18, "lime_l", 0, W.L)
        W.band(8.7, 8.98, .14, "lime_l", 0, W.L)
        W.band(ze - .5, ze, .22, "lime_l", 0, W.L)
        if W.L > 2.5:
            W.frieze(ze - .5, .5, .1, "lime_l", .75)
    slope(b, (*RF(-.5, -14.4), ze - .35), (*RF(-.4, .3), ze - .35), (*RF(ap, .3), zr), (*RF(ap, -14.4), zr))
    slope(b, (*RF(18.6, .3), ze - .45), (*RF(18.6, -9.3), ze - .45), (*RF(ap, -9.3), zr), (*RF(ap, .3), zr))
    b.f([(*RF(ap, -8.9), 13.4), (*RF(18.2, -8.9), 13.4), (*RF(ap, -8.9), zr - .2)], "lime")
    b.f([(*RF(ap, -14.1), 13.4), (*RF(ap, -8.9), 13.4), (*RF(ap, -8.9), zr - .2), (*RF(ap, -14.1), zr - .2)], "lime")
    slope(b, (*RF(23.0, -9.3), ze - .1), (*RF(23.0, -3.0), ze - .1), (*RF(17.5, -4.0), 15.8), (*RF(17.5, -9.0), 15.8))
    b.f([(*RF(18, 0), ze), (*RF(22.6, -3.4), ze), (*RF(17.5, -4.0), 15.7)], "slate")
    for s, t in ((4.5, -4.5), (4.5, -10.0)):
        dormer(b, RF, s, t, 15.4, -1, .66, big=False)
    a = math.radians(21.9)
    chimney(b, *RF(13.5, -5.0), 15.0, 18.6, a, 3)
    chimney(b, *RF(2.4, -9.0), 13.2, 17.4, a, 3)
    # its round tower
    c = RTW
    zg = ground([(c[0] + 3 * math.cos(x), c[1] + 3 * math.sin(x)) for x in range(6)]) - 2
    b.lathe(c, [(2.75, zg), (2.6, -6), (2.55, -.6), (2.7, -.55), (2.7, -.3), (2.55, -.25), (2.4, 0), (2.4, 20.6)], "lime", 28)
    b.corbel_ring(c, 2.4, 2.75, 20.0, 21.2, 18, "lime_l", .45)
    arcade(b, c, 2.4, 2.75, 21.2, 18, "lime_l", .45)
    b.lathe(c, [(2.4, 20.6), (2.75, 21.2), (2.75, 22.4), (2.45, 22.4), (2.45, 21.7), (1.5, 21.7)], ["lime_l"] * 4 + ["pave"], 28)
    b.merlons(c, 2.45, 2.75, 22.4, 23.3, 14, "lime_l", .68)
    b.lathe(c, [(2.3, 21.7), (2.3, 23.4)], "iron", 20)
    b.cone_roof(c, 2.95, 23.35, 26.6, "slate", 16)
    b.finial(c, 26.5, 1.2, r=.14)
    for k, z in ((0, 2), (1, 6), (2, 10), (0, 14), (1, 17.5), (2, 14), (1, -4), (0, -8)):
        b.ring_window(c, 2.41 if z > 0 else 2.6, 1.2 + k * .7, z, .55, 1.5, pane=pane())
    # ---- the gallery from the Knights' House to the square tower
    Gd = 5.4
    w = Wall(b, RF(18, 0), RF(36.0, 0))
    for k in range(7):
        u = 1.55 + k * 2.5
        w.lights(u, 5.3, 2, .6, 2.0, pane=pane(), rz=6.7)
        w.hole(arch_poly(u, .6, 1.5, 2.9), .7, "glass", "lime_l")
        w.archivolt(u, 2.75, .77, 1.0, .1, "lime_l", 8)
    w.cut(-2, 9.7, "lime")
    for k in range(8):                                   # wall strips with round-capped heads above the eaves
        u = .3 + k * 2.5
        w.rect(u - .22, u + .22, .02, 9.2, SEAT, .16, "lime_l")
        w.rect(u - .3, u + .3, 9.7, 10.3, -.4, .2, "lime_l")
        w.prism([(u + .34 * math.cos(i * PI / 6), 10.3 + .34 * math.sin(i * PI / 6)) for i in range(7)], -.4, .22, "lime_l")
    w.band(4.4, 4.68, .14, "lime_l", 0, w.L)
    w.band(9.2, 9.7, .22, "lime_l", 0, w.L)
    nn = Wall(b, RF(36.0, -Gd), RF(22.62, -Gd))
    zb = ground([RF(34, -Gd - 1), RF(30, -Gd - 1), RF(24, -Gd - 1), RF(19, -Gd - 1)]) - 2
    for u in (2, 5, 8, 11):
        for z in (5.3, .8, -4.5):
            nn.slot(u, z, .65, 1.8)
    nn.cut(zb, 9.4, "lime")
    nn.band(8.9, 9.4, .2, "lime_l", 0, nn.L)
    nn.band(-.6, -.3, .16, "lime_l", 0, nn.L)
    slope(b, (*RF(18.2, .4), 9.6), (*RF(36.2, .4), 9.6), (*RF(36.2, -2.7), 12.1), (*RF(22.45, -2.7), 12.1))
    slope(b, (*RF(36.2, -Gd - .4), 9.3), (*RF(22.62, -Gd - .4), 9.3), (*RF(22.62, -2.7), 12.1), (*RF(36.2, -2.7), 12.1))
    # ---- link to the Palas (behind the great stair)
    def stop(a, c_):                                     # where the line a-c_ meets the west wall (0, 0)-(-.5, -13.4), 3 cm short
        p0, p1 = RF(0, 0), RF(-.5, -13.4)
        d, e_ = (c_[0] - a[0], c_[1] - a[1]), (p1[0] - p0[0], p1[1] - p0[1])
        k_ = ((p0[0] - a[0]) * e_[1] - (p0[1] - a[1]) * e_[0]) / (d[0] * e_[1] - d[1] * e_[0])
        k_ -= .2 / math.hypot(*d)
        return (a[0] + d[0] * k_, a[1] + d[1] * k_)
    P = [(-25.2, -3.4), stop((-25.2, -3.4), (-15.2, 1.2)), stop((-27.2, 1.9), (-17.4, 6.4)), (-27.2, 1.9)]
    u_ = (P[3][0] - P[2][0], P[3][1] - P[2][1])
    RF_LINK = (P[2], (u_[1] / math.hypot(*u_), -u_[0] / math.hypot(*u_)))        # the link's north face, outward
    zb = ground(P) - 2
    for i in (0, 2):
        W = Wall(b, P[i], P[i + 1])
        for u in (3.2, 6.0, 8.8):
            W.lights(u, 6.3, 2, .6, 2.0, pane=pane(), rz=7.7)
            if i == 2:
                W.slot(u, 1.0, .6, 1.7)
        W.cut(zb, 11.0, "lime")
        W.band(10.6, 11.0, .2, "lime_l", 0, W.L)
    b.poly_prism(P, 10.8, 11.05, "slate", bottom=True)
    # low annexes on the north slope
    for P, zt in (([(-28.4, 5.6), (-26.9, 1.2), (-21.7, 3.0), (-23.6, 7.9)], .3), ([(8.4, 20.4), (10.0, 16.4), (15.2, 18.6), (13.6, 22.5)], 2.8)):
        P = half_plane(P, *((RF_LINK) if zt < 1 else (nn.p(0, 0)[:2], nn.n)))
        if pf.signed_area(P) < 0:
            P = P[::-1]
        zb = ground(P) - 2
        for i in range(len(P)):
            W = Wall(b, P[i], P[(i + 1) % len(P)])
            if W.L > 1.2:
                W.slot(W.L / 2, zt - 3.6, .6, 1.6)
            W.cut(zb, zt, "lime")
            W.band(zt - .35, zt, .18, "lime_l", 0, W.L)
        m = [sum(p[j] for p in P) / len(P) for j in (0, 1)]
        for i in range(len(P)):
            slope(b, (*P[i], zt), (*P[(i + 1) % len(P)], zt), (*m, zt + 1.8), (*m, zt + 1.8), rib=0)
    b.done()
    # ---- lower north range, from the square tower to the gatehouse
    b = B("Neuschwanstein lower range")
    F2 = frame((25.0, 21.6), 22.5)
    L = 15.6
    s = Wall(b, F2(0, 0), F2(L, 0))
    zb = -9.0
    for k in range(4):
        u = 2.2 + k * 3.6
        s.lights(u, -6.0, 2, .95, 2.7, pane=pane(), rz=-4.0)
        s.lights(u, -.6, 2, .6, 1.8, relief=False, pane=pane())
    s.cut(zb, 3.9, "lime")
    s.band(3.4, 3.9, .22, "lime_l", 0, L)
    s.band(-2.2, -1.95, .14, "lime_l", 0, L)
    n = Wall(b, F2(L + 1.5, -5.0), F2(-.5, -5.0))
    zb = ground([F2(x, -6) for x in (0, 5, 10, 16)]) - 2
    for k in range(6):
        n.slot(1.6 + k * 2.6, -8.6, .55, 1.7)
        if k % 2 == 0:
            n.rect(1.2 + k * 2.6, 2.0 + k * 2.6, -3.1, -2.95, 0, .1, "iron")
            n.rect(1.53 + k * 2.6, 1.67 + k * 2.6, -3.6, -2.4, 0, .1, "iron")
        n.rect(.2 + k * 2.6, .5 + k * 2.6, zb, 3.0, 0, .14, "lime_l")
    n.cut(zb, 3.5, "lime")
    n.band(3.0, 3.5, .22, "lime_l", 0, n.L)
    n.frieze(3.0, .45, .12, "lime_l", .65)
    slope(b, (*F2(0, .4), 3.8), (*F2(L + .8, .4), 3.8), (*F2(L + .8, -2.5), 5.2), (*F2(0, -2.5), 5.2))
    slope(b, (*F2(L + 1.2, -5.4), 3.4), (*F2(0, -5.4), 3.4), (*F2(0, -2.5), 5.2), (*F2(L + 1.2, -2.5), 5.2))
    b.done()


# ------------------------------------------------------------------ the gatehouse
GO, GT, GN = (58.5, .3), (-.3768, .9263), (.9263, .3768)      # u runs from the south tower to the north tower; d outward (east)
G = lambda u, d: (GO[0] + GT[0] * u + GN[0] * d, GO[1] + GT[1] * u + GN[1] * d)


def loggia(b, K, m):
    """Three arches on columns over a corbelled balcony, under its own little roof (Commons photo of the lower court)."""
    w, D = 2.5, 1.15
    for u in (m - 2.0, m - .7, m + .7, m + 2.0):
        for i, (z0, z1) in enumerate(((3.1, 3.65), (3.65, 4.15), (4.15, 4.55))):
            K.rect(u - .18, u + .18, z0, z1, -.05, D * (.4 + .3 * i), "gate")
    K.rect(m - w - .15, m + w + .15, 4.55, 4.9, -.05, D + .12, "gate")
    F = Wall(b, K.p(m - w, 0, D)[:2], K.p(m + w, 0, D)[:2])
    for k in range(3):
        F.hole(arch_poly(w + (k - 1) * 1.55, 5.95, 1.3, 2.05), .28, None, "lime_l")
        F.archivolt(w + (k - 1) * 1.55, 7.35, .66, .84, .07, "gate", 8)
    for k in range(4):
        F.col(w + (k - 1.5) * 1.55, 5.95, 7.35, -.14, .1, "lime_l", 8)
    F.cut(4.9, 8.35, "gate")
    for e0, e1 in ((K.p(m - w, 0, 0)[:2], F.p(0, 0)[:2]), (F.p(F.L, 0)[:2], K.p(m + w, 0, 0)[:2])):
        S = Wall(b, e0, e1)
        S.cut(4.9, 8.35, "gate")
    slope(b, (*K.p(m - w - .35, 0, D + .35)[:2], 8.35), (*K.p(m + w + .35, 0, D + .35)[:2], 8.35), (*K.p(m + w + .1, 0, 0)[:2], 8.95), (*K.p(m - w - .1, 0, 0)[:2], 8.95), "slate", thick=.12, rib=.6)


def court_clock(b, K, u, z):
    """The clock in the court gable: white dial, blue chapter ring (Commons photo, about 1.2 m across). The hands are
    their own objects pointing to 12 and run at the place's time; an engine without pf.clock gets them fixed."""
    ring = lambda r: [(u + r * math.cos(i * PI / 12), z + r * math.sin(i * PI / 12)) for i in range(24)]
    K.prism(ring(.8), .03, .12, "gate")
    K.prism(ring(.64), .12, .15, "dial")
    at = lambda r, a: (u + r * math.sin(a), z + r * math.cos(a))
    for k in range(24):
        K.prism([at(.46, k * PI / 12), at(.57, k * PI / 12), at(.57, (k + 1) * PI / 12), at(.46, (k + 1) * PI / 12)], .15, .16, "dial_blue")
    for k in range(12):
        a = k * PI / 6
        K.prism([at(.48, a - .03), at(.55, a - .03), at(.55, a + .03), at(.48, a + .03)], .16, .165, "dial")
    hand = lambda ln, hw: [(u - hw, z - .1), (u + hw, z - .1), (u + hw * .4, z + ln), (u - hw * .4, z + ln)]
    if hasattr(pf, "clock"):
        made = []
        for nm, ln, hw, d in (("hour", .36, .055, .18), ("minute", .54, .035, .2)):
            hb = B("Neuschwanstein clock " + nm)
            W = Wall(hb, K.a, K.p(K.L, 0)[:2])
            W.prism(hand(ln, hw), d, d + .012, "iron")
            made.append(hb.done())
        pf.clock(made[0], made[1], K.p(u, z, .19), (K.n[0], K.n[1], 0.0))
    else:
        K.rect(u - .04, u + .04, z - .08, z + .5, .17, .19, "iron")
        K.rect(u, u + .36, z - .045, z + .045, .19, .2, "iron")


def bartizan(b, c):
    b.lathe(c, [(.2, .5), (.35, .8), (.45, 1.3), (.95, 1.9), (1.05, 2.3), (1.3, 2.6), (1.3, 3.9), (1.02, 3.9), (1.02, 3.4), (0, 3.4)], "gate", 20, cap_bot=True)
    b.merlons(c, 1.02, 1.3, 3.9, 4.75, 8, "gate", .62)
    b.lathe(c, [(1.31, 2.55), (1.42, 2.6), (1.42, 2.8), (1.31, 2.85)], "gate", 20)


def gatehouse():
    b = B("Neuschwanstein gatehouse")
    # --- flanking wings: brick over a limestone plinth
    for u0, u1, D, wins in ((4.6, 12.6, 6.8, (7.0, 10.4)), (26.4, 34.6, 6.4, (28.8, 32.4))):
        W = Wall(b, G(u0, 0), G(u1, 0))
        zb = ground([G(u0, 1), G(u1, 1), G((u0 + u1) / 2, 1)]) - 2
        for x in wins:
            u = x - u0
            W.lights(u, -.55, 2, .62, 1.75, trim="gate", pane=pane(), rz=.85)
            W.slot(u, -5.2, .62, 1.6, trim="gate")
            if u0 < 10:
                W.slot(u, -9.4, .4, 1.3, trim="lime_l")
        W.cut(zb, 3.3, "brick", low=(-7.3, "lime"))
        W.band(-7.6, -7.2, .2, "lime_l", 0, W.L)
        W.band(3.1, 3.7, .26, "gate", 0, W.L)
        W.frieze(3.1, .75, .15, "gate", .82)
        W.merlons(3.7, 4.6, 1.0, .5, -.35, .15, "gate")
        for x in (.9, 2.65, 4.45, 6.2, 7.6):
            if x < W.L - .3:
                W.rect(x - .06, x + .06, -2.7, -1.5, 0, .1, "iron")
                W.rect(x - .26, x + .26, -2.2, -2.08, 0, .1, "iron")
        for x in wins:                                   # stone voussoir surrounds
            W.archivolt(x - u0, .85, .98, 1.42, .11, "gate", 10)
        # court side, roof, end
        C = Wall(b, G(u1, -D), G(u0, -D))
        for x in wins:
            C.lights(u1 - x, -.4, 2, .7, 1.8, trim="gate", pane=pane(), rz=1.1)
            C.lights(u1 - x, -6.0, 2, .8, 2.4, trim="gate", pane=pane(), rz=-4.2)
        C.cut(-9.0, 3.2, "yellow")
        C.band(2.8, 3.2, .2, "gate", 0, C.L)
        C.frieze(2.8, .5, .1, "gate", .62)
        for x in wins:                                   # the round stones over each pair
            C.prism([(u1 - x + .27 * math.cos(i * PI / 6), 2.0 + .27 * math.sin(i * PI / 6)) for i in range(12)], -.05, .06, "lime_l")
        C.band(-2.5, -2.25, .12, "gate", 0, C.L)
        for e0, e1 in ((G(u0, -D), G(u0, 0)), (G(u1, 0), G(u1, -D))):
            E_ = Wall(b, e0, e1)
            E_.cut(zb, 3.3, "yellow")
        if u0 < 10:
            b.poly_prism([G(u0 + .05, .05 - D), G(u1 - .05, .05 - D), G(u1 - .05, -.05), G(u0 + .05, -.05)], 3.0, 3.32, "gate", top="slate")
            slope(b, (*G(u1, -.4), 3.4), (*G(u0, -.4), 3.4), (*G(u0, -D / 2), 4.2), (*G(u1, -D / 2), 4.2), "copper_l", rib=1.0)
            slope(b, (*G(u0, -D + .1), 3.4), (*G(u1, -D + .1), 3.4), (*G(u1, -D / 2), 4.2), (*G(u0, -D / 2), 4.2), "copper_l", rib=1.0)
        else:
            slope(b, (*G(u1, -.35), 3.4), (*G(u0, -.35), 3.4), (*G(u0, -D + 1.8), 5.4), (*G(u1, -D + 1.8), 5.4))
            slope(b, (*G(u0, -D - .3), 3.2), (*G(u1, -D - .3), 3.2), (*G(u1, -D + 1.8), 5.4), (*G(u0, -D + 1.8), 5.4))
    # --- centre block
    U0, U1, D = 12.5, 26.5, 9.6
    f = .45
    W = Wall(b, G(U0, f), G(U1, f))
    X = lambda u: u - U0
    for u in (14.5, 24.6):
        for z in (4.85, -.35, -5.0):
            W.slot(X(u), z, .62, 1.35, arch=False, trim="gate")
    for u in (18.15, 20.9):
        W.hole(arch_poly(X(u), 4.75, 1.05, 1.95), .35, "glasslit", "gate")
        W.archivolt(X(u), 6.17, .55, .85, .12, "gate", 8)
    zb = ground([G(U0, 1), G(U1, 1), G(19, 1)]) - 2
    W.cut(zb, 8.0, "brick", low=(-7.3, "lime"))
    c = X(19.5)
    for z0, z1, hw in ((8.0, 9.45, 3.95), (9.45, 10.4, 3.2), (10.4, 11.35, 2.45), (11.35, 12.3, 1.7), (12.3, 13.25, 1.0)):       # brick field of the stepped gable
        W.rect(c - hw + .65, c + hw - .65, z0, z1, -.5, .02, "brick")
        for sg in (-1, 1):
            a_, b_ = sorted((c + sg * hw, c + sg * (hw - .7)))
            W.rect(a_, b_, z0, z1, -.55, .14, "gate")
            a_, b_ = sorted((c + sg * (hw + .1), c + sg * (hw - .78)))
            W.rect(a_, b_, z1, z1 + .22, -.6, .2, "gate")
    W.rect(c - .5, c + .5, 13.25, 14.5, -.55, .14, "gate")
    W.rect(c - .62, c + .62, 14.5, 14.75, -.6, .2, "gate")
    W.rect(c - .42, c + .42, 8.4, 9.7, .02, .16, "gate")
    W.rect(c - .24, c + .24, 8.6, 9.5, .1, .19, "glass")
    for sg in (-1, 1):
        for du, z in ((3.0, 8.8), (2.3, 9.7), (1.55, 10.6), (.8, 11.5)):
            W.archivolt(c + sg * du, z, .22, .36, .1, "gate", 6)
    pf.beam(b.bm, W.p(c, 7.9, .25), W.p(c + .7, 10.2, .7), .06, mat=MATS["iron"])       # the sundial's gnomon and lines
    for du, dz in ((-1.4, -.5), (-.7, -1.1), (.4, -1.2), (1.6, -.5)):
        pf.beam(b.bm, W.p(c, 8.1, .1), W.p(c + du, 8.1 + dz, .1), .06, mat=MATS["iron"])
    for a_, b_ in ((0, 1.3), (3.1, 3.5), (X(23.1), X(23.5)), (X(25.4), W.L)):      # quoin strips
        for k in range(int((8.0 + 7.2) / .62)):
            e_ = .18 if k % 2 else 0
            z = -7.2 + k * .62
            W.rect(a_ - (e_ if a_ > 0 else 0), b_ + (e_ if b_ < W.L else 0), z, z + .58, -.05, .12, "gate")
    for a_, b_ in ((0, 3.4), (X(23.5), W.L)):
        W.rect(a_ - .15, b_ + .15, 7.8, 8.35, -.4, .26, "gate")
        W.merlons(8.35, 9.4, .85, .5, -.35, .2, "gate", a_ - .1, b_ + .1)
    W.band(-7.6, -7.2, .22, "lime_l", 0, W.L)
    # sides, back gable, roof
    for e0, e1 in ((G(U0, -D), G(U0, f)), (G(U1, f), G(U1, -D))):
        E_ = Wall(b, e0, e1)
        for u in (2.6, 7.2):
            E_.lights(u, 4.8, 2, .6, 1.7, trim="gate", pane=pane(), relief=False)
        E_.cut(-9, 8.0, "brick", low=(3.4, "yellow"))
        E_.rect(-.15, E_.L + .15, 7.8, 8.35, -.35, .22, "gate")
        E_.merlons(8.35, 9.3, .85, .5, -.3, .18, "gate")
    K = Wall(b, G(U1, -D), G(U0, -D))
    for u in (3.0, 11.0):
        for z in (4.6, -.5):
            K.lights(u, z, 2, .7, 1.8, trim="gate", pane=pane(), rz=z + 1.2)
    K.lights(7.0, 5.0, 3, .7, 2.3, trim="gate", pane="glasslit", rz=6.9)
    K.lights(7.0, -.4, 3, .7, 1.9, trim="gate", pane="glasslit", rz=1.0)
    K.hole(arch_poly(7.0, -7.4, 4.0, 5.2), 1.2, "door", "gate")
    K.archivolt(7.0, -4.2, 2.05, 2.55, .2, "gate", 12)
    K.cut(-9.0, 8.0, "yellow")
    for z0, z1, hw in ((8.0, 9.45, 3.95), (9.45, 10.4, 3.2), (10.4, 11.35, 2.45), (11.35, 12.3, 1.7), (12.3, 13.25, 1.0), (13.25, 14.4, .5)):
        K.rect(7.0 - hw, 7.0 + hw, z0, z1, -.5, .05, "yellow")
        inner = hw - .9 if hw > .9 else 0.0               # copings on the steps only, a small blind arch under each
        for u0, u1 in (((7.0 - hw - .1, 7.0 - inner), (7.0 + inner, 7.0 + hw + .1)) if inner else ((7.0 - hw - .1, 7.0 + hw + .1),)):
            K.rect(u0, u1, z1 - .02, z1 + .2, -.55, .16, "gate")
        if hw > .9:
            for sg in (-1, 1):
                K.archivolt(7.0 + sg * (hw - .45), z1 - .5, .2, .34, .1, "gate", 6)
    loggia(b, K, 7.0)
    court_clock(b, K, 7.0, 10.05)
    K.frieze(7.8, .55, .12, "gate", .6, 0, 3.9)
    K.frieze(7.8, .55, .12, "gate", .6, 10.1, K.L)
    b.poly_prism([G(U0 + .05, .05 - D), G(U1 - .05, .05 - D), G(U1 - .05, f - .05), G(U0 + .05, f - .05)], 7.7, 8.0, "gate", top="slate")   # inside the walls: its edge fought the brick
    slope(b, (*G(15.6, -.1), 8.6), (*G(15.6, -D + .3), 8.6), (*G(19.5, -D + .3), 13.4), (*G(19.5, -.1), 13.4), "copper_l")
    slope(b, (*G(23.4, -D + .3), 8.6), (*G(23.4, -.1), 8.6), (*G(19.5, -.1), 13.4), (*G(19.5, -D + .3), 13.4), "copper_l")
    # --- portal front
    d = 1.75
    V = Wall(b, G(16.3, d), G(23.9, d))
    c = V.L / 2 + .15
    V.hole(arch_poly(c, -7.6, 4.0, 5.1, n=10), 1.1, "door", "gate_d")
    for u in (c - 2.9, c + 2.9):
        for z in (-2.9, -.4):
            V.slot(u, z, .35, .8, arch=False, trim="gate")
    zb = ground([G(16, 3), G(24, 3), G(20, 3)]) - 2
    V.cut(zb, 3.6, "gate")
    ring = lambda r_: [(c + r_ * math.cos(PI * i / 14), -4.5 + r_ * math.sin(PI * i / 14)) for i in range(15)]
    V.prism(ring(2.75) + ring(2.05)[::-1], SEAT, .16, "gate_d")
    V.rect(c - 1.3, c + 1.3, -1.6, 1.5, 0, .14, "gate_d")          # the arms of Bavaria
    V.rect(c - 1.1, c + 1.1, -1.4, .7, .14, .26, "gate")
    V.prism([(c - .5, .4), (c - .5, -.5), (c, -1.2), (c + .5, -.5), (c + .5, .4)], .2, .42, "gate_d")
    for sg in (-1, 1):
        V.prism([(c + sg * .6, -1.2), (c + sg * .98, -1.2), (c + sg * .9, -.1), (c + sg * 1.0, .35), (c + sg * .7, .35)], .2, .4, "gate_d")
    V.archivolt(c, .9, 1.0, 1.4, .24, "gate_d", 8)
    for i in range(7):                                   # portcullis
        u = c - 1.75 + i * .58
        V.rect(u - .05, u + .05, -4.6, -2.6 - abs(i - 3) * .28, -.9, -.8, "iron")
    for z in (-4.6, -4.0, -3.4):
        V.rect(c - 1.85, c + 1.85, z, z + .09, -.9, -.8, "iron")
    V.rect(-.1, V.L + .1, 3.4, 3.7, -.4, .22, "gate")
    V.merlons(3.7, 4.6, .8, .45, -.35, .15, "gate", 1.0, V.L - 1.0)
    for e0, e1 in ((G(16.3, f), G(16.3, d)), (G(23.9, d), G(23.9, f))):
        Wall(b, e0, e1).cut(zb, 3.6, "gate")
    b.poly_prism([G(16.3, f - .1), G(23.9, f - .1), G(23.9, d), G(16.3, d)], 3.3, 3.6, "gate", top="pave")
    bartizan(b, G(16.2, d + .1))
    bartizan(b, G(24.0, d + .1))
    for u in (15.5, 24.7):                               # raking buttresses beside the gate
        q = Wall(b, G(u - .55, f), G(u + .55, f))
        P = [q.p(0, zb, 0), q.p(1.1, zb, 0), q.p(1.1, -1.9, 0), q.p(0, -1.9, 0), q.p(0, zb, 3.2), q.p(1.1, zb, 3.2), q.p(1.1, -5.0, 2.9), q.p(0, -5.0, 2.9), q.p(0, -2.6, .9), q.p(1.1, -2.6, .9)]
        for F_ in ((4, 5, 6, 7), (7, 6, 9, 8), (8, 9, 2, 3), (5, 1, 2, 9, 6), (0, 4, 7, 8, 3)):
            b.f([P[i] for i in F_], "gate")
    b.done()
    # --- the two round towers
    for nm, c in (("south", (57.4, 2.7)), ("north", (44.5, 34.0))):
        b = B("Neuschwanstein gate tower " + nm)
        zg = ground([(c[0] + 3.4 * math.cos(x), c[1] + 3.4 * math.sin(x)) for x in range(6)]) - 2
        b.lathe(c, [(3.1, zg), (2.85, -8.3), (2.6, -8.0), (2.5, -7.8), (2.45, 8.3)], ["lime", "lime_l", "gate", "gate"], 32)
        b.corbel_ring(c, 2.45, 2.92, 8.0, 9.5, 14, "gate", .40)
        arcade(b, c, 2.45, 2.92, 9.4, 14, "gate", .40)
        b.lathe(c, [(2.45, 8.3), (2.45, 8.9), (2.95, 9.4), (2.95, 10.9), (2.6, 10.9), (2.6, 10.2), (1.4, 10.2)], ["gate"] * 5 + ["pave"], 32)
        b.merlons(c, 2.6, 2.95, 10.9, 11.95, 11, "gate", .62)
        b.lathe(c, [(1.9, 10.2), (1.9, 11.3)], "gate_d", 16)
        b.cone_roof(c, 2.15, 11.2, 14.0, "slate", 14)
        b.finial(c, 13.9, 1.3, r=.13)
        for z, a in ((6.0, .3), (1.4, .3), (-3.3, .3), (3.8, -.9), (-1.0, -.9), (-5.6, -.9), (6.0, 1.7), (1.4, 1.7), (-3.3, 1.7), (3.8, -2.3), (-1, -2.3)):
            b.ring_window(c, 2.47, a, z, .5, 1.25, arch=False, frame="gate", pane=pane(), wide=.14)
        b.done()


def build_all():
    materials()
    Wall.frames, Wall.seat = "frame", SEAT
    palas()
    towers()
    kemenate()
    north_range()
    gatehouse()
    Wall.frames, Wall.seat = None, -.05                  # the kit is shared: the neighbours stay as they were
