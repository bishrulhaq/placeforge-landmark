"""The bay round the Mont: the footbridge of 2014 on its thin piles, the concrete ford at its foot, shallow water left by
the tide and the channel of the Couesnon. Not part of the landmark (names start with bay_)."""
import bmesh, json, math, os, random
from mathutils import Vector as V, noise
import pf_core as pf
import pf_city as city

OSM = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "map", "osm.json")))
BRIDGE = [(389, -851), (385, -806), (374, -755), (360, -705), (345, -666), (314, -601), (275, -540), (222, -462), (180, -408), (149, -369), (100, -310), (72, -277), (21, -215)]
DECK = 3.6


def deck_line():
    """The footbridge's centre line with the deck height at each point; it runs down to the sand at the island end."""
    pts = [(x, y, DECK) for x, y in BRIDGE]
    pts[0] = (389, -851, 0.4)
    pts.insert(1, (388, -830, DECK))
    pts += [(8, -196, 2.0), (-4, -172, 0.25)]
    return pts


def build(mp):
    wood = pf.simple_mat("bay_wood", (0.20, 0.155, 0.11), 0.8)
    road = pf.simple_mat("bay_road", (0.12, 0.12, 0.115), 0.9)
    steel = pf.simple_mat("bay_steel", (0.30, 0.32, 0.33), 0.45, 0.6)
    pale = pf.simple_mat("bay_concrete", (0.36, 0.33, 0.28), 0.9)
    b = bmesh.new()
    pts = [V(p) for p in deck_line()]
    up = V((0, 0, 1))
    normals = []
    for i, p in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        normals.append(V((-d.y, d.x, 0)).normalized())

    def strip(o0, o1, z, m, thick=0.25):
        for i in range(len(pts) - 1):
            p, q, n, k = pts[i], pts[i + 1], normals[i], normals[i + 1]
            top = [p + n * o0 + up * z, q + k * o0 + up * z, q + k * o1 + up * z, p + n * o1 + up * z]
            low = [v - up * thick for v in top]
            vs = [b.verts.new(v) for v in top] + [b.verts.new(v) for v in low]
            for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (2, 6, 7, 3)):
                b.faces.new([vs[j] for j in f]).material_index = m
    strip(-4.0, 2.4, 0.0, 1)                # the shuttle lane
    strip(2.4, 8.2, 0.06, 0, 0.35)          # the wide timber walk, west side
    strip(-5.8, -4.0, 0.06, 0, 0.35)
    for off in (-5.7, 8.1):                  # slim railings: posts, a timber rail and two wires
        for i in range(len(pts) - 1):
            p, q = pts[i] + normals[i] * off, pts[i + 1] + normals[i + 1] * off
            n = max(1, int((q - p).length / 1.7))
            for j in range(n):
                c = p.lerp(q, j / n)
                pf.beam(b, c, c + up * 1.15, 0.09, mat=2)
            pf.beam(b, p + up * 1.17, q + up * 1.17, 0.14, 0.09, mat=0)
            for h in (0.45, 0.8):
                pf.beam(b, p + up * h, q + up * h, 0.035, mat=2)
    for i in range(len(pts) - 1):            # pairs of thin steel piles every 12 m
        p, q = pts[i], pts[i + 1]
        n = max(1, int((q - p).length / 12))
        for j in range(n):
            c = p.lerp(q, (j + 0.5) / n)
            if c.z < 1.2:
                continue
            for off in (-2.5, 5.0):
                s = c + normals[i] * off
                pf.beam(b, V((s.x, s.y, -0.3)), V((s.x, s.y, c.z - 0.3)), 0.28, mat=2)
            pf.beam(b, c + normals[i] * -5.6 - up * 0.45, c + normals[i] * 8.0 - up * 0.45, 0.35, mat=2)
    # the ford: a concrete apron from the foot of the bridge to the gate
    ford = [(-4, -172), (-10, -150), (-6, -132), (3, -122), (8, -116)]
    for (x0, y0), (x1, y1) in zip(ford, ford[1:]):
        pf.beam(b, V((x0, y0, 0.05)), V((x1, y1, 0.05)), 7.0, 0.3, mat=3)
    pf.mesh_obj("bay_bridge", b, [wood, road, steel, pale])
    trees(mp)
    smooth_channels(mp)
    water(mp)
    sand(mp)
    meadows(mp)
    pf.walk([(x - 4.5 * 0.8, y - 4.5 * 0.55, z + 0.08) for x, y, z in deck_line()[1:]], 230, 3.4)


def trees(mp):
    """The bay floods, so no tree stands on the sand: the map's single trees stay only on the island, and the rest are
    planted in the mapped woods and gardens of the mainland shore, about 2 km south."""
    ring = [tuple(p) for p in max((c["p"] for c in OSM["coast"]), key=len)]
    mp.trees = [t for t in mp.trees if city.inside(ring, t[0], t[1])]
    rnd = random.Random(11)
    extra = []
    for a in mp.areas:
        x0, y0, x1, y1 = a["bb"]
        if a["k"] != "forest" or y1 > -2000:
            continue
        for _ in range(int((x1 - x0) * (y1 - y0) / 160)):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            if city.inside(a["p"], x, y) and not mp.in_water(x, y):
                t = city.tree_at(rnd, x, y, 1.2)
                extra.append(t)
    for fb in mp.far_buildings:
        if fb[1] < -2000 and rnd.random() < 0.6:
            x, y = fb[0] + rnd.choice((-1, 1)) * (fb[2] / 2 + 4), fb[1] + rnd.uniform(-6, 6)
            if not mp.in_water(x, y):
                extra.append(city.tree_at(rnd, x, y, 1.1))
    mp.extra_trees = list(getattr(mp, "extra_trees", None) or []) + extra


def smooth_channels(mp):
    """The map draws the tidal channels with few points. Round their bends off (Chaikin's corner cutting)."""
    for w in mp.waterways:
        p = [tuple(q) for q in w["p"]]
        for _ in range(3):
            if len(p) < 3:
                break
            cut = [p[0]]
            for (x0, y0), (x1, y1) in zip(p, p[1:]):
                cut += [(x0 * 0.75 + x1 * 0.25, y0 * 0.75 + y1 * 0.25), (x0 * 0.25 + x1 * 0.75, y0 * 0.25 + y1 * 0.75)]
            p = cut + [p[-1]]
        w["p"] = p


def sheet(bm, cx, cy, rx, ry, turn, z, seed, n=40):
    """A flat pool or patch of sand with a soft, wandering edge."""
    cs, sn = math.cos(turn), math.sin(turn)
    n = max(n, min(180, int(math.tau * max(rx, ry) / 3.5)), 64)
    ring = []
    for i in range(n):
        a = math.tau * i / n
        k = 1.0 + 0.34 * noise.noise(V((math.cos(a) * 1.3, math.sin(a) * 1.3, seed * 0.73 + 0.31)))
        # a second, gentle wiggle along the long side
        wob = 0.22 * ry * math.sin(2.3 * math.cos(a) * math.pi + seed)
        x, y = rx * k * math.cos(a), ry * k * math.sin(a) + wob
        ring.append(bm.verts.new((cx + x * cs - y * sn, cy + x * sn + y * cs, z)))
    bm.faces.new(ring)


def water(mp):
    deep = pf.simple_mat("bay_water", (0.075, 0.10, 0.075), 0.08)
    b = bmesh.new()
    # the broad pool the tide and the river leave under the walls, on both sides of the bridge
    sheet(b, 115, -185, 95, 46, 0.25, 0.10, 1.0, 64)
    sheet(b, 120, -250, 95, 78, 0.5, 0.09, 4.0, 72)
    sheet(b, -95, -190, 66, 30, -0.35, 0.11, 7.0, 48)
    for k, (x, y, rx, ry, t) in enumerate(((235, -120, 70, 16, 0.9), (-230, -110, 90, 13, -0.6), (-160, 170, 110, 17, 0.35), (130, 210, 130, 15, -0.2),
                                          (330, 40, 90, 12, 1.3), (-330, 30, 100, 14, 1.7), (60, -400, 60, 11, 2.2), (-120, -330, 75, 12, 1.0),
                                          (250, -280, 80, 9, -0.7), (-40, 330, 160, 22, 0.1), (420, -200, 110, 13, 0.4), (-420, -260, 120, 11, -1.1))):
        sheet(b, x, y, rx, ry, t, 0.07 + 0.003 * k, 3.0 + k)
    pf.mesh_obj("bay_water_pools", b, [deep])


def meadows(mp):
    """The salt meadows that stay above ordinary tides, south-west and south-east of the Mont."""
    grass = pf.simple_mat("bay_meadow", (0.085, 0.13, 0.035), 0.95)
    tuft = pf.simple_mat("bay_meadow_dry", (0.16, 0.165, 0.06), 0.95)
    b = bmesh.new()
    for i, (x, y, rx, ry, t) in enumerate(((-390, -470, 250, 170, 0.2), (-200, -720, 170, 190, 0.5), (-620, -330, 230, 140, -0.3), (620, -620, 250, 190, -0.5),
                                           (430, -760, 170, 150, 0.1), (-560, -760, 260, 180, 0.0), (860, -380, 180, 120, 0.6))):
        sheet(b, x, y, rx, ry, t, 0.012 + i * 0.0006, 50.0 + i, 72)
        for j in range(16):
            n = len(b.faces)
            sheet(b, x + (j % 4 - 1.5) * rx * 0.33, y + (j // 4 - 1.5) * ry * 0.33, rx * 0.11, ry * 0.07, t + j, 0.017 + i * 0.0006 + j * 0.00003, 90.0 + i * 20 + j, 20)
            b.faces.ensure_lookup_table()
            b.faces[n].material_index = 1
    pf.mesh_obj("bay_meadows", b, [grass, tuft])


def sand(mp):
    """Ripples of wetter and drier sand, thin sheets a hand above the flats."""
    wet = pf.simple_mat("bay_sand_wet", (0.155, 0.128, 0.09), 0.35)
    dry = pf.simple_mat("bay_sand_dry", (0.36, 0.31, 0.22), 0.95)
    rnd = random.Random(5)
    b = bmesh.new()
    for i in range(170):
        a, r = rnd.uniform(0, math.tau), rnd.uniform(160, 850)
        x, y = r * math.cos(a), r * math.sin(a)
        before = len(b.faces)
        sheet(b, x, y, rnd.uniform(14, 60), rnd.uniform(3, 11), rnd.uniform(-0.5, 0.9), 0.022 + i * 0.00008, 20.0 + i, 24)
        b.faces.ensure_lookup_table()
        b.faces[before].material_index = i % 2
    pf.mesh_obj("bay_flats", b, [wet, dry])
