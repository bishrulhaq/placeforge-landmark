"""Château Frontenac, wing by wing. Ridges, eaves, walls and dormer places: Natural Resources Canada lidar (data/planes.json,
RESEARCH.md); window columns, sills, bands and stonework: read off photos flattened onto those walls (tools/rectify.py).
Heights are metres above sea level (the Dufferin Terrace deck is 56.0)."""
import json, math, os, random
import pf_core as pf
from kit import *


def materials():
    def lit(c, k):
        """Night glow of a wall under warm lamps: its own colour in that light, so that brick stays brick (cc_30)."""
        t = [(v / 255.0) ** 1.7 * w for v, w in zip(c, (1.0, 0.76, 0.48))]
        return tuple(v / max(t) for v in t), k * 0.8

    material("brick", (190, 112, 68), 0.86, glow=lit((190, 112, 68), 0.13))          # the orange Scottish brick of the wings
    material("brick_b", (178, 104, 68), 0.86, glow=lit((178, 104, 68), 0.12))
    material("brick_y", (201, 131, 84), 0.86, glow=lit((201, 131, 84), 0.14))        # smoother belts between the storeys
    material("brick_g", (224, 160, 103), 0.86, glow=lit((224, 160, 103), 0.14))        # the golden brick of the 1890s river front (cc_24, cc_31)
    material("brick_p", (203, 130, 89), 0.86, glow=lit((203, 130, 89), 0.13))         # its pinker belts
    material("brick_r", (177, 99, 67), 0.86, glow=lit((177, 99, 67), 0.11))         # upper storeys, redder
    material("tower", (168, 108, 81), 0.86, glow=lit((168, 108, 81), 0.14))
    material("tower_b", (158, 99, 75), 0.86, glow=lit((158, 99, 75), 0.13))
    material("stone", (193, 184, 163), 0.85, glow=lit((193, 184, 163), 0.19), name="cf_dressed_limestone")
    material("stone_d", (168, 159, 141), 0.88, glow=lit((168, 159, 141), 0.14))
    material("ashlar", (186, 179, 163), 0.88, glow=lit((186, 179, 163), 0.15), name="cf_ashlar_stone")
    material("vault", (186, 179, 163), 0.88, glow=lit((186, 179, 163), 0.035), name="cf_ashlar_vault_stone")   # carriage ways: no floodlight reaches in
    material("rubble", (150, 145, 132), 0.92, glow=lit((150, 145, 132), 0.07), name="cf_rubble_masonry")
    material("cop", (99, 119, 104), 0.62, 0.15)                         # weathered green copper
    material("cop_d", (63, 81, 71), 0.62, 0.15)
    material("dark", (86, 78, 80), 0.50, 0.30)                          # the tower's new copper, gone brown-black
    material("dark_d", (56, 49, 51), 0.50, 0.30)
    material("shed", (70, 66, 68), 0.6, 0.25)                           # gallery and link roofs
    material("shed_d", (48, 45, 47), 0.6, 0.25)
    material("gutter", (44, 50, 48), 0.6, 0.3)
    material("sash", (46, 54, 51), 0.5)
    material("pane", (52, 62, 72), 0.22, name="cf_window")
    material("lit", (58, 62, 68), 0.22, glow=((1.0, 0.72, 0.38), 1.10), name="cf_window_lit")
    material("blind", (196, 198, 194), 0.8, glow=((1.0, 0.78, 0.48), 0.42))
    material("blind_b", (164, 172, 176), 0.8, glow=((1.0, 0.78, 0.48), 0.25))
    material("louvre", (92, 66, 52), 0.7)
    material("joinery", (34, 74, 62), 0.55, glow=((0.9, 0.9, 0.6), 0.05))      # the terrace gallery's green timber
    material("joinery_l", (58, 104, 90), 0.55)
    material("flat", (136, 132, 126), 0.95)                             # flat felt and gravel decks
    material("setts", (130, 119, 102), 0.92, name="cf_granite_setts")
    material("deck", (112, 108, 104), 0.95)
    material("iron", (30, 34, 33), 0.55, 0.4)
    material("steel", (190, 192, 194), 0.3, 0.9)
    material("skylight", (120, 142, 160), 0.12, 0.35, name="cf_skylight_glass")
    material("gold", (196, 160, 84), 0.4, 0.6, glow=((1.0, 0.8, 0.45), 0.5))
    material("canvas", (22, 98, 74), 0.85, glow=((0.6, 0.9, 0.7), 0.05))       # the valance of the court canopy
    material("globe", (236, 236, 230), 0.4, glow=((1.0, 0.86, 0.62), 1.5))


# ------------------------------------------------------------------ the central tower (1920-24)
TA = -63.5
T = fr((-4.5, 9.8), TA)                       # s toward the south-south-east, t toward the river (east-north-east)
TW, TL = 10.0, 20.3                           # half width, half length of the brick shaft
UP = 0.42                                     # the storeys above the corbels stand this much further out


def tower():
    b = B("Frontenac central tower")
    cx = {"NE": ([-17.3, -13.8, -10.2, -5.8, -2.9, -0.1, 2.75, 5.65, 10.15, 13.7, 17.2]),
          "SE": ([-4.7, 0.0, 4.7])}
    low = 57.0
    rows = [(66.9, 2.0), (70.3, 2.0), (73.7, 2.0), (77.0, 2.0), (80.3, 2.0), (83.75, 2.0), (87.1, 2.0), (90.45, 2.0), (93.75, 2.0), (97.0, 1.95)]
    ups = [(101.25, 2.0, False), (104.6, 2.0, False), (107.85, 1.9, True)]
    faces = [("NE", (TL, TW), (-TL, TW), 1), ("SE", (TL, -TW), (TL, TW), 0), ("SW", (-TL, -TW), (TL, -TW), 1), ("NW", (-TL, TW), (-TL, -TW), 0)]
    for name, p, q, long_ in faces:
        cols = cx["NE"] if long_ else cx["SE"]
        half = TL if long_ else TW
        sg = -1 if name in ("NE", "NW") else 1
        us = [(half + sg * c, 1.15) for c in cols]
        W = Wall(b, T(*p), T(*q))
        for z, h in rows:
            W.windows(z, h, us, lintel=True, sill=False)
        if name == "SW":                                    # the two stone storeys on the court (cc_33)
            for c in cx["NE"]:
                mid = abs(c + 0.1) < 6.5
                if mid:
                    W.sash(half + c, 62.65, 1.2, 1.7, jamb="ashlar", blinds=0.4)
                    w = 1.15 if abs(c) < 1 else 1.95
                    W.sash(half + c, 59.6, w, 2.2, arch=0.45, transom=0.74, frame="louvre", bar="louvre", jamb="ashlar", blinds=0, door=True, depth=0.4)
                    W.archivolt(half + c, 61.35, w / 2, w / 2 + 0.2, 0.06, "stone", 8, k=0.9 / w)
                else:
                    W.sash(half + c, 62.2, 1.2, 2.15, jamb="ashlar", transom=0.68, bar="joinery", frame="joinery", blinds=0.5)
                    W.sash(half + c, 60.0, 1.45, 1.95, arch=0.6, jamb="ashlar", transom=0.62, bar="joinery", frame="joinery", blinds=0.2)
        e = 1.25                                            # the brick stops at the stone shafts in the corners
        W.cut(low, 100.0, "tower", outline=[(e, low), (W.L - e, low), (W.L - e, 100.0), (e, 100.0)],
              zones=[(57.5, "ashlar"), (66.4, "tower"), (69.9, "tower_b"), (76.6, "tower"), (83.4, "tower_b"), (86.8, "tower"), (93.4, "tower_b"), (96.7, "tower")])
        W.rect(e, W.L - e, 65.9, 66.4, -0.02, 0.16, "stone")
        for u in (e, W.L - e):
            W.quoins(u, 66.4, 98.6, 1 if u == e else -1, course=0.5, short=0.16, long=0.40)
        for z, _ in rows:                                   # the string courses that carry the sills
            W.rect(e, W.L - e, z - 0.24, z - 0.02, -0.02, 0.09, "stone")
        # corbel table and the storeys that ride on it, stopping short of the corner turrets
        c = 2.05 if long_ else 2.4
        g = c - 0.5                                         # the wall itself runs on and is trimmed at the turret's face
        with b.trimmed(*[tube(T(s, t), 1.862, 100.0, 110.9) for s in (19.2, -19.2) for t in (8.75, -8.75)], *[tube(T(s, t), 1.922, 110.9, 114.0) for s in (19.2, -19.2) for t in (8.75, -8.75)]):
            W.corbels(98.98, 99.99, 0.02, UP, 0.62, "stone", 1.6, W.L - 1.6, 0.46)
            V = Wall(b, T(*p), T(*q), d=UP)
            b.f([V.p(g, 99.996, 0), V.p(g, 99.996, -UP), V.p(V.L - g, 99.996, -UP), V.p(V.L - g, 99.996, 0)], "stone_d")
            for z, h, arch in ups:
                V.windows(z, h, us, lintel=not arch, sill=False, arch=arch)
            V.cut(100.0, 110.3, "tower", outline=[(g, 100.0), (V.L - g, 100.0), (V.L - g, 110.3), (g, 110.3)],
                  zones=[(100.0, "stone"), (101.0, "tower"), (104.3, "tower_b"), (107.6, "tower")])
            for u in (c, V.L - c):
                V.quoins(u, 101.0, 110.0, 1 if u == c else -1, course=0.42, short=0.14, long=0.36)
            for z0, z1, d in ((100.004, 100.25, 0.10), (100.78, 101.0, 0.10), (104.26, 104.5, 0.08), (107.5, 107.74, 0.08), (110.0, 110.25, 0.10)):
                V.rect(g, V.L - g, z0, z1, -0.02, d, "stone")
            V.corbels(110.22, 110.72, 0.0, 0.34, 0.42, "stone", c, V.L - c, 0.5)
            V.rect(g, V.L - g, 110.70, 112.30, -0.50, 0.36, "stone")
            V.rect(g, V.L - g, 112.24, 112.46, -0.56, 0.44, "stone_d")
        if long_:                                           # fleurs-de-lis on the parapet, under the three great dormers
            for u in (half + sg * 9.6, half, half - sg * 9.6):
                for du, h, w in ((0, 0.62, 0.15), (-0.2, 0.36, 0.14), (0.2, 0.36, 0.14)):
                    V.rect(u + du - w / 2, u + du + w / 2, 111.2, 111.2 + h, 0.3, 0.42, "stone_d")
                V.rect(u - 0.3, u + 0.3, 111.36, 111.46, 0.3, 0.43, "stone_d")
        # railing of the roof walk
        n = int(V.L / 0.95)
        for k in range(n + 1):
            u = c + 0.1 + (V.L - 2 * c - 0.2) * k / n
            b.beam(V.p(u, 112.4, 0.2), V.p(u, 113.35, 0.2), 0.035, "iron")
        for z in (112.75, 113.35):
            b.beam(V.p(c, z, 0.2), V.p(V.L - c, z, 0.2), 0.04, "iron")
        if long_:
            balcony(b, V, half, sg)
        with b.trimmed(*[tube(T(s, t), 1.922, 110.9, 114.0) for s in (19.2, -19.2) for t in (8.75, -8.75)]):
            attic(b, name, long_, half, sg)
    q = []                                                  # the roof deck, notched round the four corner turrets
    for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        lo = (s * TL, t * (8.75 - math.sqrt(1.96 ** 2 - (TL - 19.2) ** 2)))
        hi = (s * (19.2 - math.sqrt(1.96 ** 2 - (TW - 8.75) ** 2)), t * TW)
        c = (s * 19.2, t * 8.75)
        a0, a1 = math.atan2(lo[1] - c[1], lo[0] - c[0]), math.atan2(hi[1] - c[1], hi[0] - c[0])
        if s * t < 0:
            a0, a1 = a1, a0
        a1 -= 2 * PI * math.ceil((a1 - a0) / (2 * PI))       # the inner way round, clockwise
        q += [T(c[0] + 1.96 * math.cos(a0 + (a1 - a0) * k / 20), c[1] + 1.96 * math.sin(a0 + (a1 - a0) * k / 20)) for k in range(21)]
    b.poly_prism(q, 111.6, 112.0, "deck")
    for s, t in ((19.2, 8.75), (-19.2, 8.75), (19.2, -8.75), (-19.2, -8.75)):
        turret(b, s, t)
    roof(b)
    return b.done()


def balcony(b, V, half, sg):
    """The long stone balcony at the 14th floor, between tapering buttresses."""
    cols = [half + sg * c for c in (-5.8, -2.9, -0.1, 2.75, 5.65)]
    cols.sort()
    u0, u1 = cols[0] - 1.6, cols[-1] + 1.6
    V.rect(u0, u1, 100.55, 100.95, 0.0, 1.05, "stone")
    V.corbels(99.7, 100.56, -0.1, 0.85, 1.42, "stone", u0, u1, 0.36)
    xs = [u0 + 0.12] + [(p + q) / 2 for p, q in zip(cols, cols[1:])] + [u1 - 0.12]
    for u in xs:
        V.prism([(u - 0.26, 100.9), (u + 0.26, 100.9), (u + 0.17, 104.2), (u - 0.17, 104.2)], -0.02, 0.36, "stone")
        V.prism([(u - 0.17, 104.2), (u + 0.17, 104.2), (u, 104.75)], -0.02, 0.24, "stone")
    n = int((u1 - u0) / 0.28)
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        b.beam(V.p(u, 100.95, 0.95), V.p(u, 101.85, 0.95), 0.03, "iron")
    b.beam(V.p(u0, 101.85, 0.95), V.p(u1, 101.85, 0.95), 0.05, "iron")


def turret(b, s, t):
    """Round corner turret, tangent to the upper walls, on a slim stone shaft that runs down the corner."""
    c = T(s, t)
    out = math.degrees(math.atan2(c[1] - 9.8, c[0] + 4.5))
    k = lambda v, d: v + math.copysign(d, v)
    e = T(k(s, 0.12), k(t, 0.27))
    b.lathe(e, [(1.0, 57.0), (1.0, 97.4)], "stone", 14)
    for z in range(60, 97, 4):
        b.lathe(e, [(1.0, z), (1.07, z + 0.04), (1.07, z + 0.22), (1.0, z + 0.26)], "stone_d", 14)
    b.lathe(e, [(1.0, 97.2), (1.2, 97.5), (1.2, 97.85)], "stone", 20)
    b.lathe(c, [(1.2, 97.6), (1.52, 98.25), (1.52, 98.7), (1.84, 99.2), (2.02, 99.5), (2.02, 100.0), (1.86, 100.2)], "stone", 24)
    dirs = [TA + 90 * j for j in range(4)]
    df = lambda a: abs((a - out + 180) % 360 - 180)
    vis = [a for a in dirs if df(a) < 95] + [TA + 45 + 90 * j for j in range(4) if df(TA + 45 + 90 * j) < 20]
    norm = lambda a: (a + 180) % 360 - 180
    for z0, z1, zs, h, ar in ((100.2, 104.1, 101.4, 1.75, False), (104.1, 107.4, 104.75, 1.75, False), (107.4, 110.9, 107.9, 1.75, True)):
        ring(b, c, 1.86, z0, z1, "stone", [(norm(a), 0.74, zs, h, {"arch": ar}) for a in vis], step=18, depth=0.2)
        q = 1.862 / math.cos(PI / 20)                         # just clear of the round wall
        b.lathe(c, [(q, z1 - 0.12), (1.95, z1 - 0.08), (1.95, z1 + 0.08), (q, z1 + 0.12)], "stone_d", 20)
    ring(b, c, 1.92, 110.9, 113.9, "stone", [(norm(TA + 22.5 + 45 * j), 0.52, 112.55, 1.05) for j in range(8)], step=22, depth=0.18)
    b.lathe(c, [(1.945, 113.55), (2.1, 113.7), (2.1, 113.9)], "stone_d", 20)
    b.cone(c, 2.05, 113.95, 123.7, "dark", seg=20, bell=0.13, eave=0.30)
    b.lathe(c, [(0.10, 123.5), (0.10, 124.3), (0.26, 124.45), (0.26, 124.6), (0.08, 124.75), (0.015, 128.9)], "dark_d", 6)


ATT = 8.4                                     # attic wall, half width
ATL = 18.7


def attic(b, name, long_, half, sg):
    """The set-back attic: brick with stone, and the great stone dormers that rise out of it."""
    h = (ATL, ATT) if long_ else (ATT, ATL)
    p, q = {"NE": ((ATL, ATT), (-ATL, ATT)), "SE": ((ATL, -ATT), (ATL, ATT)), "SW": ((-ATL, -ATT), (ATL, -ATT)), "NW": ((-ATL, ATT), (-ATL, -ATT))}[name]
    W = Wall(b, T(*p), T(*q))
    H = h[0]
    if name == "NE":
        big, link = [(9.6, 3.9), (0.0, 3.9), (-9.6, 3.9)], [(4.8, 5.8), (-4.8, 5.8)]
        side = [13.4, 16.4]
    elif name == "SW":                                       # cc_20: five narrower stone dormers standing close together
        big, link = [(-10.4, 2.9), (-5.2, 2.9), (0.0, 2.9), (5.2, 2.9), (10.4, 2.9)], []
        side = [13.6, 16.5]
    else:
        big, link, side = [(0.0, 3.7)], [], [4.4]
    cols = [(H + k * s, 1.05) for s in side for k in (1, -1)]
    if name == "SW":
        cols += [(H + s, 0.95) for s in (-7.8, -2.6, 2.6, 7.8)]
    W.windows(112.85, 1.95, cols, sill=False)
    W.cut(112.004, 115.5, "tower_b")
    W.rect(0, W.L, 115.05, 115.35, -0.05, 0.10, "stone")
    for s, w in big:
        u = H + s
        z1 = 119.0 if long_ else 119.0
        zp = 125.1 if name == "NE" else 124.2 if name == "SW" else 124.3
        g = 0.62
        rows = [(112.9, 1.65, [(u - g, 0.92), (u + g, 0.92)], {}), (116.15, 1.75, [(u - g, 0.92), (u + g, 0.92)], {})]
        back = 5.2
        if name == "NE":
            rows.append((119.75, 1.7, [(u, 0.85)], {"arch": True}))
            gablet(b, W, u, w, 112.004, z1, zp, None, back, rmat="dark", rows=rows, niche=False, d=0.55, fin=0.9, pin=2.3)
        else:                                                # a narrower arched storey under the pediment, on shoulders
            gablet(b, W, u, w, 112.004, 118.9, 119.0, None, 1.6, rmat="dark", rows=rows, niche=False, d=0.55, fin=0, side_pins=True, pin=1.3)
            gablet(b, W, u, w * 0.62, 118.9, 122.0, zp + 0.6, None, 4.2, rmat="dark", rows=[(119.5, 1.65, [(u, 0.85)], {"arch": True})], niche=False, d=0.22, fin=1.0, side_pins=False)
            V = Wall(b, W.xy(u - w / 2, 0.22), W.xy(u + w / 2, 0.22))
            for x0, x1 in ((0.0, w * 0.19), (w, w * 0.81)):
                V.prism([(x0, 118.95), (x1, 118.95), (x1, 120.9)], -0.4, 0.0, "stone")
        V = Wall(b, W.xy(u - w / 2, 0.55), W.xy(u + w / 2, 0.55))
        V.rect(0.35, w - 0.35, 114.75, 115.95, -0.02, 0.05, "stone_d")                    # carved panel between the two storeys
        for x in (0.10, w - 0.10):
            V.rect(x - 0.16, x + 0.16, 112.004, 118.9, -0.02, 0.13, "stone")
        V.rect(-0.2, w + 0.2, 118.7, 119.05, -0.3, 0.24, "stone")
    for s, w in link:                                        # brick bays with triple windows between the great dormers (river side)
        u = H + s
        V = Wall(b, W.xy(u - w / 2, 0.30), W.xy(u + w / 2, 0.30))
        three = [(w / 2 - 1.02, 0.78), (w / 2, 0.78), (w / 2 + 1.02, 0.78)]
        V.windows(112.9, 1.7, three, sill=False)
        V.windows(116.1, 1.65, three, sill=False)
        V.rect(w / 2 - 1.5, w / 2 + 1.5, 114.9, 116.0, -0.02, 0.05, "stone")
        V.cut(112.004, 118.2, "tower_b")
        V.rect(0, w, 117.95, 118.35, -0.1, 0.22, "stone")
        b.f([V.p(0, 118.3, 0.2), V.p(w, 118.3, 0.2), V.p(w, 118.3, -3.0), V.p(0, 118.3, -3.0)], "dark")
        for k in range(9):
            x = 0.3 + (w - 0.6) * k / 8
            b.beam(V.p(x, 118.3, 0.1), V.p(x, 118.95, 0.1), 0.03, "iron")
        b.beam(V.p(0.3, 118.95, 0.1), V.p(w - 0.3, 118.95, 0.1), 0.035, "iron")
        for x in (-1.2, 1.2):                                # the little spiked dormers on the ledge
            c = u + x
            lucarne(b, W.xy(c - 0.55, -0.9), W.xy(c + 0.55, -0.9), 118.9, 120.9, 1.6, 2.4, "dark")


def roof(b):
    ph = 68.5
    R = Roof(b, T, -10.3, 10.3, 135.3, 115.35, ph, hip0=67.5, hip1=67.5, mat="dark", over=0.42, flat=0.6, rib=0.62)
    R.eave(1, [(0.0, 23.4)])
    R.eave(-1, [(s, 3.1) for s in (-10.4, -5.2, 0.0, 5.2, 10.4)])
    ends = [solid([T(sg * 17.9, -1.86), T(sg * 21.0, -1.86), T(sg * 21.0, 1.86), T(sg * 17.9, 1.86)], 111.0, 118.9) for sg in (1, -1)]
    with b.trimmed(*ends):                                   # the great stone dormers interrupt the eaves
        for e in (0, 1):
            R.hip_eave(e)
    for s in (-10.5, 10.5):                                  # flared pedestals and the tall spikes
        c = T(s, 0)
        b.lathe(c, [(1.45, 133.0), (0.95, 134.6), (0.55, 136.2), (0.34, 137.3)], "dark", 4, ph=T.rad + PI / 4)
        b.lathe(c, [(0.34, 137.3), (0.62, 137.42), (0.62, 137.6), (0.26, 137.75), (0.20, 138.6), (0.13, 141.0), (0.02, 144.6)], "dark_d", 8, cap_bot=True)
    c = T(-0.6, -0.3)
    b.lathe(c, [(0.62, 134.9), (0.62, 136.3), (0.78, 136.4), (0.78, 136.75), (0.5, 136.8)], "dark", 8, ph=T.rad, cap_top=True)
    for s in range(-9, 10, 3):
        p = T(s + 0.4, 0.2)
        b.beam((*p, 135.3), (*p, 135.75), 0.10, "dark_d")
    # river side, bottom to top (cc_24): outer spiked dormers, the long shed behind the stone gables, the louvred block, five hooded vents
    tz = lambda z: R.flat + (R.zr - z) / R.T
    for s, z in ((14.6, 115.75), (-14.8, 115.75), (12.9, 119.35), (-13.2, 119.35), (11.3, 122.7), (-11.7, 122.7),
                 (9.3, 127.6), (5.8, 127.6), (-6.1, 127.6), (-9.7, 127.6)):
        R.lucarne(1, s, tz(z), w=1.15, h=1.95 if z < 126 else 1.8, hat=3.3)
    shed(b, R, 1, -8.7, 8.7, 121.2, 123.9, 126.0, [-7.0, -4.7, -2.3, 2.4, 4.8, 7.1])
    shed(b, R, 1, -2.2, 1.8, 127.3, 129.4, 131.3, [-1.27, -0.43, 0.4, 1.23], louvre=True)
    for s in (-2.7, 2.3):
        R.lucarne(1, s, tz(127.35), w=0.85, h=1.9, hat=2.3, win=False, louvre=True)
    for s in (-7.9, -4.2, -0.2, 3.7, 7.5):
        R.lucarne(1, s, tz(131.0), w=1.0, h=0.75, hat=1.35, louvre=True)
    # court side (cc_20): two rows of spiked dormers above five stone ones, a louvred block, the tall flue
    for s in (-14.6, 14.6):
        R.lucarne(-1, s, tz(115.75), w=1.15, h=1.95, hat=3.3)
    for s in (-13.0, -7.8, -2.6, 2.6, 7.8, 13.0):
        R.lucarne(-1, s, tz(121.6), w=1.1, h=1.85, hat=3.2)
    for s in (-9.6, -6.0, 6.0, 9.6):
        R.lucarne(-1, s, tz(126.6), w=1.05, h=1.8, hat=3.0)
    with b.trimmed(under(R)):
        shed(b, R, -1, -2.9, 2.9, 126.4, 128.5, 130.4, [-2.1, -1.27, -0.43, 0.4, 1.23, 2.0], louvre=True)
    for s in (-7.6, -3.8, 0.0, 3.8, 7.6):
        R.lucarne(-1, s, tz(131.0), w=1.0, h=0.75, hat=1.35, louvre=True)
    c = T(-4.2, -2.4)
    b.box((*c, 127.0), (1.35, 1.35, 9.6), T.rad, "louvre")
    b.box((*c, 136.6), (1.65, 1.65, 0.5), T.rad, "dark_d", bottom=True)
    # the hipped ends: a pair of spiked dormers beside the stone one, a pair above, one near the top
    for sg in (1, -1):
        k = (R.zr - R.ze) / R.k0
        E = Wall(b, *((T(19.0, -8), T(19.0, 8)) if sg > 0 else (T(-19.0, 8), T(-19.0, -8))))
        for t, z in ((-4.6, 115.75), (4.6, 115.75), (-3.5, 119.35), (3.5, 119.35), (0.0, 124.4)):
            d = (10.3 + (R.zr - z) / k) - 19.0
            a, c = E.xy(8 + t - 0.57, d), E.xy(8 + t + 0.57, d)
            lucarne(b, a, c, z, z + 1.95, 1.95 / k + 0.15, 2.5, "dark")


def shed(b, R, side, s0, s1, z0, z1, z2, wins, louvre=False):
    """A long dormer under one shed roof: front wall z0..z1, its roof meeting the slope at z2."""
    F, T_ = R.F, R.T
    t0 = R.flat + (R.zr - z0) / T_
    t2 = R.flat + (R.zr - z2) / T_
    m = R.mat
    p, q = (F(s1, t0), F(s0, t0)) if side > 0 else (F(s0, -t0), F(s1, -t0))
    W = Wall(b, p, q)
    cv = (lambda s: s1 - s) if side > 0 else (lambda s: s - s0)
    for s in wins:
        W.hole(arch_poly(cv(s), z0 + 0.35, 0.72, z1 - z0 - 0.75, False if louvre else 0.18), 0.16, "louvre" if louvre else pane(), m + "_d")
    W.cut(z0 - 0.1, z1, m)
    L = W.L
    dp = t0 - t2
    back = t0 - (R.flat + (R.zr - z1) / T_)
    for u in (0.0, L):
        q = [W.p(u, z0 - 0.1, 0), W.p(u, z1, 0), W.p(u, z2, -dp), W.p(u, z0 - 0.1, -0.1)]
        b.f(q if u else q[::-1], m + "_d")
    e = 0.45
    k = (z2 - z1) / dp
    slope(b, W.p(-0.25, z1 - e * k, e), W.p(L + 0.25, z1 - e * k, e), W.p(L + 0.25, z2 + 0.03, -dp), W.p(-0.25, z2 + 0.03, -dp), mat=m, thick=0.14, rib=0.62)


def build_tower():
    materials()
    tower()
