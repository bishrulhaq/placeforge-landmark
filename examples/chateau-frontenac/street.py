"""Street level in Place Royale and the Petit-Champlain quarter: what a person sees from the square and the lane. Many-paned
casements in painted frames with cut-stone surrounds, doors, shop fronts with sign boards, wall lanterns, fieldstone walls
(drawn by the page's masonry shader, place.json web.masonry) and the cobbled square.

Streets: OpenStreetMap. Looks: Wikimedia Commons "Eglise Notre-Dame-des-Victoires, Quebec" (SaphirQC, CC BY-SA 3.0).
Frame colours, door and shop layouts are chosen, not surveyed."""
import math, random
import bpy
import pf_core as pf
from town import MATS, material, srgb, plate, onface, inside, ngon, rect, painted

# rue du Petit-Champlain, Sous-le-Fort, Notre-Dame, Cul-de-Sac and the lower end of Saint-Pierre (OSM, scene metres)
STREETS = [[(147, 242), (149, 235)],
           [(170, 94), (121, 87), (120, 86), (119, 85), (119, 84)],
           [(119, 84), (119, 82), (121, 12), (123, -48), (126, -97), (128, -125), (130, -143), (133, -148), (141, -157)],
           [(171, 76), (150, 73), (147, 72), (145, 70), (143, 68), (141, 66), (139, 61), (137, 57), (136, 53), (137, 50), (138, 47), (145, 38), (149, 34)],
           [(217, 98), (202, 97), (196, 96), (170, 94)],
           [(173, 129), (170, 94)],
           [(170, 94), (171, 76), (174, 49), (175, 42), (175, 37)],
           [(151, 226), (157, 199), (157, 197), (162, 174), (165, 166), (169, 150), (173, 137), (173, 134), (173, 132), (173, 130), (173, 129)],
           [(187, 240), (188, 236), (194, 207), (200, 181), (204, 163), (217, 98)],
           [(149, 231), (151, 226)],
           [(149, 235), (149, 231)]]
SQUARE = (178.0, 140.0)
PAVE = 0.235                    # over the map's paver (0.215) and kerbs (0.23): their sides stay bare under snow and drew dark lines


def front(x, y):
    """Is this point just outside a wall that a walker looks at?"""
    if math.hypot(x - SQUARE[0], y - SQUARE[1]) < 34.0:
        return True
    for line in STREETS:
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            dx, dy = bx - ax, by - ay
            f = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            if math.hypot(ax + f * dx - x, ay + f * dy - y) < 12.0:
                return True
    return False


def mats():
    if "tw_cut" in MATS:
        return
    material("tw_cut", (182, 176, 162), 0.85)
    for k, c, g in (("tw_field", (130, 120, 104), 0.008), ("tw_field_d", (106, 98, 88), 0.006), ("tw_field_lit", (134, 124, 108), 0.028)):
        material(k, c, 0.92, glow=g)
    material("tw_door_r", (128, 40, 34), 0.55)
    material("tw_door_g", (34, 74, 56), 0.55)
    material("tw_door_w", (104, 70, 44), 0.6)
    material("tw_door_b", (36, 58, 100), 0.55)
    material("tw_gold", (206, 166, 82), 0.4, 0.6, glow=0.25)
    material("tw_lantern", (250, 214, 150), 0.4, glow=1.6)


def wall_mat(wall, i):
    """The material of a street wall. It glows far less than the upper town's, so that windows and lanterns make the light at
    night, and about one house in four is washed by a floodlight."""
    mats()
    lit = i % 4 == 1
    if wall in ("tw_grey", "tw_dstone"):
        return "tw_field_lit" if lit else "tw_field" if wall == "tw_grey" else "tw_field_d"
    key = wall + ("_s2" if lit else "_s")
    if key not in MATS:
        col = next(n for n in MATS[wall].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value[:3]
        m = bpy.data.materials.get(key) or pf.simple_mat(key, tuple(col), 0.86)
        pf.viewer_emission(m, (1.0, 0.76, 0.48), 0.06 if lit else 0.008)
        MATS[key] = m
    return key


def casement(b, c, t, n, u, z, w, h, frame, lit):
    """A wooden casement of twelve panes in a cut-stone surround."""
    plate(b, c, t, n, u, z - 0.16, w + 0.36, h + 0.34, 0.035, "tw_cut")
    plate(b, c, t, n, u, z + h + 0.16, w + 0.46, 0.14, 0.09, "tw_cut")                   # lintel
    plate(b, c, t, n, u, z - 0.20, w + 0.42, 0.11, 0.12, "tw_cut")                       # sill and its top
    a, d = u - (w + 0.42) / 2, u + (w + 0.42) / 2
    b.quad(onface(c, t, n, a, z - 0.09, 0.12), onface(c, t, n, d, z - 0.09, 0.12), onface(c, t, n, d, z - 0.09, 0.0), onface(c, t, n, a, z - 0.09, 0.0), "tw_cut")
    plate(b, c, t, n, u, z - 0.04, w + 0.10, h + 0.10, 0.055, frame)
    plate(b, c, t, n, u, z + 0.03, w - 0.07, h - 0.05, 0.065, "tw_lit" if lit else "tw_pane")
    plate(b, c, t, n, u, z, 0.08, h, 0.085, frame)
    for f in (0.34, 0.67):
        plate(b, c, t, n, u, z + h * f, w, 0.045, 0.078, frame)
    for s in (-w / 4, w / 4):
        plate(b, c, t, n, u + s, z, 0.035, h, 0.072, frame)


def door(b, c, t, n, u, z, colour, w=1.05, h=2.2):
    plate(b, c, t, n, u, z, w + 0.42, h + 0.68, 0.035, "tw_cut")
    plate(b, c, t, n, u, z + h + 0.68, w + 0.56, 0.14, 0.11, "tw_cut")
    plate(b, c, t, n, u, z, w, h, 0.06, colour)
    plate(b, c, t, n, u, z + h + 0.08, w, 0.46, 0.06, "tw_lit")                          # the light over the door
    for s in (-w / 6, w / 6):
        plate(b, c, t, n, u + s, z + h + 0.08, 0.04, 0.46, 0.07, colour)
    plate(b, c, t, n, u, z, 0.05, h, 0.072, "tw_iron")                                   # two leaves
    for s in (-w / 4, w / 4):
        for zz, hh in ((0.22, 0.66), (1.08, 0.9)):
            plate(b, c, t, n, u + s, z + zz, w / 2 - 0.18, hh, 0.07, "tw_trim" if colour == "tw_door_b" else "tw_door_w")
    a, d = u - w / 2 - 0.25, u + w / 2 + 0.25                                            # the step
    b.quad(onface(c, t, n, a, z + 0.14, 0.0), onface(c, t, n, d, z + 0.14, 0.0), onface(c, t, n, d, z + 0.14, 0.45), onface(c, t, n, a, z + 0.14, 0.45), "tw_cut")
    b.quad(onface(c, t, n, a, z - 0.3, 0.45), onface(c, t, n, d, z - 0.3, 0.45), onface(c, t, n, d, z + 0.14, 0.45), onface(c, t, n, a, z + 0.14, 0.45), "tw_cut")


def lantern(b, c, t, n, u, z):
    g = onface(c, t, n, u, 0.0, 0.5)
    pf.glow(g[0], g[1], z + 0.1, height=2.4, k=0.35)
    plate(b, c, t, n, u, z + 0.34, 0.06, 0.06, 0.30, "tw_iron")
    p = onface(c, t, n, u, 0.0, 0.34)
    b.prism(ngon((p[0], p[1]), 0.13, 6), z - 0.08, z + 0.26, "tw_lantern", top=False)
    b.cone((p[0], p[1]), 0.2, z + 0.26, z + 0.45, "tw_iron", n=6)


def shop(b, c, t, n, L, z, colour, r):
    """A painted timber shop front: windows with glazing bars, a glazed door, a sign board and a hanging sign."""
    plate(b, c, t, n, L / 2, z, L - 0.2, 3.15, 0.035, colour)
    k = max(1, int((L - 0.5) / 2.0))
    dk = r.randrange(k)
    bay = (L - 0.4) / k
    for j in range(k):
        u = 0.2 + (j + 0.5) * bay
        w = min(1.55, bay - 0.34)
        if j == dk:
            w = min(1.05, w)
            plate(b, c, t, n, u, z + 0.02, w + 0.14, 2.52, 0.05, "tw_trim")
            plate(b, c, t, n, u, z + 0.05, w, 2.42, 0.08, colour)
            plate(b, c, t, n, u, z + 0.95, w - 0.3, 1.34, 0.10, "tw_lit")
            plate(b, c, t, n, u, z + 0.95, 0.05, 1.34, 0.115, "tw_trim")
            continue
        plate(b, c, t, n, u, z + 0.55, w + 0.14, 1.99, 0.05, "tw_trim")
        plate(b, c, t, n, u, z + 0.62, w, 1.85, 0.08, "tw_lit" if r.random() < 0.8 else "tw_pane")
        for s in (-w / 6, w / 6):
            plate(b, c, t, n, u + s, z + 0.62, 0.045, 1.85, 0.095, "tw_trim")
        plate(b, c, t, n, u, z + 1.95, w, 0.05, 0.095, "tw_trim")
        plate(b, c, t, n, u, z + 0.1, w, 0.34, 0.06, "tw_trim")                          # panel below
        plate(b, c, t, n, u, z + 0.15, w - 0.12, 0.24, 0.08, colour)
    plate(b, c, t, n, L / 2, z + 2.68, L - 0.5, 0.38, 0.09, "tw_door_w")                  # sign board
    for j in range(int(min(L - 1.4, 3.0) / 0.22)):
        if r.random() < 0.85:
            plate(b, c, t, n, L / 2 - min(L - 1.4, 3.0) / 2 + j * 0.22, z + 2.77, 0.12, 0.19, 0.10, "tw_gold")
    a, d = onface(c, t, n, 0.1, z + 3.12, 0.04), onface(c, t, n, L - 0.1, z + 3.12, 0.04)
    a1, d1 = onface(c, t, n, 0.1, z + 3.12, 0.30), onface(c, t, n, L - 0.1, z + 3.12, 0.30)
    b.quad(a1, d1, d, a, "tw_trim")                                                      # cornice
    plate(b, c, t, n, L / 2, z + 3.02, L - 0.2, 0.12, 0.30, "tw_trim")
    u = L - 0.55 if r.random() < 0.5 else 0.55                                           # a sign hung out over the lane
    for flip in (1, -1):
        q = [onface(c, t, n, u, z + 3.3, 0.18), onface(c, t, n, u, z + 3.3, 0.85), onface(c, t, n, u, z + 3.85, 0.85), onface(c, t, n, u, z + 3.85, 0.18)]
        b.face(q[::flip], colour)
    lantern(b, c, t, n, u + (0.45 if u < 1 else -0.45), z + 2.35)


def wall(b, c, t, n, L, gz, eave, sh, r, i):
    """Everything on one street wall of house i from the ground at gz to the eave."""
    mats()
    rr = random.Random(i * 131 + int(c[0] * 7) + int(c[1]))
    frame = rr.choice(("tw_trim", "tw_trim", "tw_s_red", "tw_s_green", "tw_s_blue", "tw_s_yellow"))
    k = max(1, int((L - 0.4) / 2.25))
    ww = min(1.0, L / k - 0.66)
    if ww < 0.5:
        return
    z = gz + 0.95
    if L > 2.6 and eave - gz > 4.6 and sh and rr.random() < 0.8:
        shop(b, c, t, n, L, gz, sh, rr)
        z = gz + 4.15
    elif L > 2.2 and eave - gz > 3.0:
        dk = rr.randrange(k)
        colour = rr.choice(("tw_door_r", "tw_door_g", "tw_door_w", "tw_door_b"))
        for j in range(k):
            u = (j + 0.5) * L / k
            if j == dk:
                door(b, c, t, n, u, gz, colour)
                lantern(b, c, t, n, u + (0.95 if u + 0.95 < L - 0.2 else -0.95), gz + 2.2)
            elif eave - gz > 2.9:
                casement(b, c, t, n, u, gz + 0.95, ww, 1.55, frame, rr.random() < 0.4)
        z = gz + 4.0
    floors = 0
    while z + 1.55 < eave - 0.25 and floors < 8:
        for j in range(k):
            casement(b, c, t, n, (j + 0.5) * L / k, z, ww, 1.55, frame, rr.random() < 0.26)
        z += 3.05
        floors += 1


def bank(x, y):
    """How much higher than usual the map's paving is laid on a slope (the engine's own rule, a little more)."""
    s = max(abs(pf.gz(x + 2.5, y) - pf.gz(x - 2.5, y)), abs(pf.gz(x, y + 2.5) - pf.gz(x, y - 2.5))) / 5.0
    return 0.4 * min(0.6, s)


def paving(b, poly, covered):
    """Cobbles on the square and the narrow lanes, a little over the map's ground so that no join of its layers shows and the
    lanes are not drawn as roads with grass verges. covered(x, y): a house stands there."""
    material("paver", (132, 124, 112), 0.92)                  # the engine's own paver: the page draws slabs and joints on it
    cells = {}
    st = 1.5

    def lay(i, j):
        x, y = i * st, j * st
        if (i, j) not in cells and not covered(x + st / 2, y + st / 2):
            cells[(i, j)] = [(px, py, pf.gz(px, py) + PAVE + bank(px, py)) for px, py in ((x, y), (x + st, y), (x + st, y + st), (x, y + st))]

    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    for i in range(int(min(xs) // st), int(max(xs) // st) + 1):
        for j in range(int(min(ys) // st), int(max(ys) // st) + 1):
            if inside(poly, (i + 0.5) * st, (j + 0.5) * st):
                lay(i, j)
    for line in STREETS:
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            L = math.hypot(bx - ax, by - ay)
            nx, ny = -(by - ay) / L, (bx - ax) / L
            for k in range(int(L / st) + 1):
                for w in (-3.0, -1.5, 0.0, 1.5, 3.0):
                    lay(int((ax + (bx - ax) * k * st / L + nx * w) // st), int((ay + (by - ay) * k * st / L + ny * w) // st))
    for q in cells.values():
        b.quad(*q, "paver")


def strollers(mp):
    """People in the lane of the Petit-Champlain, which no car enters, and on the Place Royale (their number is a guess).
    The map's own walkers are taken off the square: they would wade 8 cm deep in the raised paving."""
    if not hasattr(pf, "walk"):
        return
    for r in mp.roads:
        if r["foot"] and sum(math.dist(q[:2], SQUARE) < 32.0 for q in r["p"]) * 2 > len(r["p"]):
            r["foot"] = False
    lane = next(line for line in STREETS if line[0] == (119, 84) and line[-1] == (141, -157))
    pf.walk([(x, y, pf.gz(x, y) + PAVE + bank(x, y)) for x, y in lane], people=22, width=2.4)
    cx, cy = SQUARE
    ring = [(cx - 6, cy - 4), (cx + 2, cy + 6), (cx - 2, cy + 18), (cx - 9, cy + 8), (cx - 6, cy - 4)]
    pf.walk([(x, y, pf.gz(x, y) + PAVE + bank(x, y)) for x, y in ring], people=9, width=3.0)
