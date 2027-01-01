"""The Sydney Harbour Bridge, modelled by hand (about 1 km north-west of the Opera House, in most views of it).

Facts (RESEARCH.md, Wikipedia "Sydney Harbour Bridge"): "a steel through arch bridge"; "The arch is composed of two
28-panel arch trusses; their heights vary from 18 m (59 ft) at the centre of the arch, to 57 m (187 ft) at the ends next
to the pylons."; "The arch has a span of 504 m (1,654 ft), and its summit is 134 m (440 ft) above mean sea level";
"48.8 m (160 ft) wide"; "At each end of the arch stands a pair of 89-metre-high (292 ft) concrete pylons, faced with
granite." Read off cc_14 (MEASURE.md): deck top 55.6 m above sea, its girders down to 46.4 m (the quoted 49 m clearance
lies between), the top chord meets the pylon at 62.6 m.

Placement: the mapped pylon outlines (OpenStreetMap parts "Sydney Harbour Bridge - South East Pylon" etc.) give the
two pylon pairs' centres; the bridge axis runs between them. The engine's own low deck over the water (it lays a
bridge straight from bank to bank) is removed in that corridor and replaced by the real deck here.
Heights here are metres above sea minus 3 (the project's ground, map/clean_terrain.py).
"""
import bmesh, math
from mathutils import Vector
import pf_core as pf

SEA = -3.0                                    # z of mean sea level in this project
S_END = Vector((-543.0, 294.0))               # south pylon pair, centre of the mapped base part
N_END = Vector((-280.0, 793.0))               # north pylon pair
AX = (N_END - S_END).normalized()
EN = Vector((AX.y, -AX.x))                    # across, pointing east of the axis
MID = (S_END + N_END) / 2
HALF = 252.0                                  # "a span of 504 m"
Z_TOP_C, Z_BOT_C = 134.0, 116.0               # summit, and 18 m lower: "18 m (59 ft) at the centre of the arch"
Z_TOP_E = 62.6                                # top chord at the pylon (cc_14)
Z_BOT_E = Z_TOP_E - 57.0                      # "57 m (187 ft) at the ends next to the pylons"
DECK = 55.6                                   # deck top (cc_14)
DECK_D = 6.0                                  # deck girders and crossbeams under it
TRUSS_N = 15.0                                # the two arch trusses 30 m apart (photo estimate, cc_14 and the landmarks aerial)
DECK_W = 48.8
PANELS = 28
PYL_T = 282.0                                 # pylon pair centre from mid-span (mapped bases)


def P(t, n, z):
    p = MID + AX * t + EN * n
    return Vector((p.x, p.y, z + SEA))


def z_top(t):
    k = min(1.0, abs(t) / HALF)
    return Z_TOP_E + (Z_TOP_C - Z_TOP_E) * (1 - k * k) ** 0.92


def z_bot(t):
    k = min(1.0, abs(t) / HALF)
    return Z_BOT_E + (Z_BOT_C - Z_BOT_E) * (1 - k * k)


def box_tnz(bm, t0, t1, n0, n1, z0, z1, mat):
    """An axis-aligned block in the bridge frame."""
    vs = [bm.verts.new(P(t, n, z)) for z in (z0, z1) for (t, n) in ((t0, n0), (t1, n0), (t1, n1), (t0, n1))]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([vs[i] for i in f]).material_index = mat


def member(bm, a, b, w, mat, h=None):
    pf.beam(bm, a, b, w, h, mat)


def clear_engine_deck(mp):
    """Drop the engine's bank-to-bank deck runs in the bridge corridor (they lie 30 m too low) and their faces."""
    def in_corr(x, y, pad=0.0):
        d = Vector((x, y)) - MID
        return abs(d.dot(AX)) < HALF + 160 and abs(d.dot(EN)) < DECK_W / 2 + 12 + pad
    keep, gone = [], 0
    for b in getattr(mp, "bridges", []) or []:
        run = b[2]
        if sum(in_corr(x, y) for x, y in run) > len(run) / 2:
            gone += 1
        else:
            keep.append(b)
    mp.bridges = keep
    o = bpy_obj("bridges")
    if o is not None:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        dead = [f for f in bm.faces if in_corr(*f.calc_center_median()[:2], pad=2.0)]
        bmesh.ops.delete(bm, geom=dead, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
        pf.log("neighbours: harbour bridge corridor: %d engine deck runs and %d faces removed" % (gone, len(dead)))


def bpy_obj(name):
    import bpy
    return bpy.data.objects.get(name)


def crown_flags(steel):
    """The two flags at the summit, one on each arch: Australian on the eastern, Aboriginal on the western (since July
    2022 it has the NSW flag's pole). Poles about 20 m, flags about 9 x 4.5 m (NSW Premier's figures, July 2022:
    https://timeout.com/sydney/news/the-aboriginal-flag-will-permanently-replace-the-nsw-flag-on-the-harbour-bridge-071122).
    Which side is which: press reports, and cc_14 shows the two poles at mid-span. Images: tools/flags.py."""
    if not hasattr(pf, "flag"):
        return
    bm = bmesh.new()
    top = Z_TOP_C + 1.2 + 20.0
    for n, img in ((TRUSS_N, "assets/flag_au.png"), (-TRUSS_N, "assets/flag_aboriginal.png")):
        member(bm, P(0.0, n, Z_TOP_C + 1.0), P(0.0, n, top), 0.45, 0)
        pf.flag(P(0.0, n, top - 4.7), P(0.0, n, top - 0.2), 9.0, img, name="nb_bridge_flag")
    o = pf.mesh_obj("nb_bridge_poles", bm, [steel], smooth=False)
    o["pf_cantilever"] = True


# Fort Denison: the mapped outline of its walls and the round tower (map/osm.json, the two buildings at about (970, 260))
FORT = [(1003, 275), (1001, 277), (999, 278), (996, 278), (992, 276), (984, 285), (982, 283), (983, 281), (987, 276), (985, 275), (964, 259), (951, 249),
        (939, 239), (937, 242), (934, 246), (930, 243), (929, 242), (935, 236), (936, 237), (939, 235), (939, 232), (936, 231), (937, 228), (938, 226),
        (943, 227), (942, 234), (943, 235), (964, 251), (982, 265), (986, 268), (990, 269), (990, 267), (993, 264), (996, 263), (1000, 263), (1003, 266),
        (1005, 270), (1005, 272)]
TOWER = ((997.0, 270.5), 7.6)


def fort_denison(mp):
    """The sandstone fort on its rock: walls with a parapet and the round Martello tower with its gun ports. Outline and
    tower plan are the map's; the heights (wall 5.5 m, tower 12.5 m over the yard) are estimated."""
    stone = pf.simple_mat("nb_fort_brick_stone", (0.36, 0.27, 0.17), 0.95)
    cope = pf.simple_mat("nb_fort_coping", (0.48, 0.38, 0.25), 0.9)
    dark = pf.simple_mat("nb_fort_dark", (0.02, 0.018, 0.015), 0.9)
    bm = bmesh.new()
    g = max(pf.gz(*TOWER[0]), SEA + 1.2)
    poly = FORT if pf.signed_area(FORT) > 0 else FORT[::-1]
    pf.extrude(bm, poly, SEA - 1.0, g + 4.6, mat=0)
    for a, b in zip(poly, poly[1:] + poly[:1]):                      # the parapet: a low wall on the edge, cut by embrasures
        L = math.dist(a, b)
        if L < 0.5:
            continue
        t = Vector((b[0] - a[0], b[1] - a[1])) / L
        n = Vector((-t.y, t.x))                                      # inward
        m = max(1, int(L / 3.2))
        for i in range(m):
            p, q = Vector(a) + t * (L * i / m + 0.02), Vector(a) + t * (L * (i + 1) / m - (0.7 if L > 4 else 0.02))
            pf.extrude(bm, [tuple(p + n * 0.05), tuple(q + n * 0.05), tuple(q + n * 1.0), tuple(p + n * 1.0)], g + 4.6, g + 5.6, mat=1)
    (cx, cy), r = TOWER
    ring = lambda rr, k=32: [(cx + rr * math.cos(2 * math.pi * i / k), cy + rr * math.sin(2 * math.pi * i / k)) for i in range(k)]
    pf.extrude(bm, ring(r), g + 4.6, g + 11.0, mat=0)             # it stands on the walled platform
    pf.extrude(bm, ring(r + 0.35), g + 11.0, g + 11.5, mat=1)
    pf.extrude(bm, ring(r + 0.1), g + 11.5, g + 12.5, mat=0)
    pf.extrude(bm, ring(1.6, 12), g + 12.5, g + 14.2, mat=1)         # the stair head on the gun platform
    for z, k in ((g + 6.0, 8), (g + 8.8, 12)):
        for i in range(k):
            a = 2 * math.pi * (i + 0.5) / k
            c, s_ = math.cos(a), math.sin(a)
            pf.beam(bm, (cx + (r - 0.3) * c, cy + (r - 0.3) * s_, z), (cx + (r + 0.04) * c, cy + (r + 0.04) * s_, z), 0.8, 0.9, 2)
    pf.mesh_obj("nb_fort_denison", bm, [stone, cope, dark])


def yachts(mp):
    """Sailing boats beating about the harbour, each with its own short wake (pf.ride moves them; they stay on water)."""
    hull = pf.simple_mat("nb_yacht_hull", (0.80, 0.81, 0.82), 0.4)
    sail = pf.simple_mat("nb_yacht_sail", (0.86, 0.84, 0.76), 0.7)
    foam = pf.simple_mat("nb_yacht_wake", (0.62, 0.70, 0.74), 0.8)
    dark = pf.simple_mat("nb_yacht_mast", (0.12, 0.10, 0.08), 0.6)
    courses = [((-330, 60), (60, 30)), ((-230, 330), (70, 45)), ((140, 260), (90, 35)), ((330, -10), (55, 80)),
               ((-520, 120), (50, 55)), ((420, 330), (110, 50)), ((180, -170), (28, 45)), ((-560, 560), (60, 25))]
    for i, ((cx, cy), (rx, ry)) in enumerate(courses):
        path = [(cx + rx * math.cos(a * math.pi / 18), cy + ry * math.sin(a * math.pi / 18), SEA) for a in range(37)]
        if hasattr(mp, "in_water") and not all(mp.in_water(x, y) for x, y, _ in path):
            pf.log("neighbours: yacht %d's course touches land, left out" % i)
            continue
        bm = bmesh.new()

        def face(pts, m):
            bm.faces.new([bm.verts.new(p) for p in pts]).material_index = m
        deck = [(6, 0, 1.1), (2, 1.6, 1.0), (-5, 1.4, 1.0), (-5, -1.4, 1.0), (2, -1.6, 1.0)]
        keel = [(x * 0.86, y * 0.6, -0.2) for x, y, _ in deck]
        face(deck, 0)
        for k in range(5):
            face([deck[k], keel[k], keel[(k + 1) % 5], deck[(k + 1) % 5]], 0)
        pf.beam(bm, (0.6, 0, 1.0), (0.6, 0, 16.0), 0.18, 0.18, 3)
        face([(0.4, 0.05, 15.6), (0.4, 0.05, 2.2), (-4.8, 0.5, 2.4)], 1)
        face([(1.0, 0.0, 14.0), (5.8, 0.05, 1.5), (0.9, 0.6, 2.0)], 1)
        for sd in (-1, 1):
            face([(-4.5, sd * 0.7, 0.07), (-20, sd * 4.6, 0.05), (-19, sd * 3.5, 0.05), (-4.5, sd * 0.1, 0.07)], 2)
        o = pf.mesh_obj("nb_yacht_%d" % i, bm, [hull, sail, foam, dark], smooth=False)
        pf.ride(o, path, mode="loop", speed=2.2 + 0.25 * (i % 3), s0=37.0 * i, water=True)


def build(mp):
    fort_denison(mp)
    yachts(mp)
    steel = pf.simple_mat("nb_bridge_steel", (0.13, 0.17, 0.17), 0.55, 0.5)        # dark grey-green paint ("Bridge Grey")
    granite = pf.simple_mat("nb_bridge_granite", (0.52, 0.36, 0.17), 0.85)  # Moruya granite, warm grey
    road = pf.simple_mat("nb_bridge_road", (0.07, 0.07, 0.075), 0.9)
    conc = pf.simple_mat("nb_bridge_concrete", (0.40, 0.39, 0.36), 0.85)
    lamp = pf.simple_mat("nb_bridge_lamp", (0.95, 0.85, 0.65), 0.5)
    b = next(n for n in lamp.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Color"].default_value = (1.0, 0.78, 0.45, 1.0)
    b.inputs["Emission Strength"].default_value = 3.0
    pf.viewer_emission(granite, (1.0, 0.56, 0.14), 0.42)                          # the pylons are floodlit gold (cc_14)
    pf.viewer_emission(steel, (0.45, 0.62, 0.50), 0.07)                           # the arch is washed faintly
    M = [steel, granite, road, conc, lamp]
    STEEL, GRAN, ROAD, CONC, LAMP = range(5)
    clear_engine_deck(mp)
    bm = bmesh.new()

    # ---- the two arch trusses: top chord, bottom chord, verticals and diagonals per panel --------------------------
    ts = [-HALF + 2 * HALF * i / PANELS for i in range(PANELS + 1)]
    for n in (-TRUSS_N, TRUSS_N):
        for a, b in zip(ts, ts[1:]):
            member(bm, P(a, n, z_top(a)), P(b, n, z_top(b)), 2.2, STEEL, 3.0)
            member(bm, P(a, n, z_bot(a)), P(b, n, z_bot(b)), 2.6, STEEL, 4.0)
        for i, t in enumerate(ts):
            member(bm, P(t, n, z_bot(t)), P(t, n, z_top(t)), 1.4, STEEL)
            if i < PANELS:
                t2 = ts[i + 1]
                if t < 0:                                          # diagonals lean toward the crown (N truss)
                    member(bm, P(t, n, z_bot(t)), P(t2, n, z_top(t2)), 1.1, STEEL)
                else:
                    member(bm, P(t, n, z_top(t)), P(t2, n, z_bot(t2)), 1.1, STEEL)
        # the end posts down to the bearings in the abutments
        for t in (-HALF, HALF):
            member(bm, P(t, n, z_bot(t)), P(t, n, Z_BOT_E - 3.0), 3.0, STEEL)
    # cross bracing between the trusses at every second panel point, top and bottom
    for i, t in enumerate(ts):
        member(bm, P(t, -TRUSS_N, z_top(t)), P(t, TRUSS_N, z_top(t)), 1.0, STEEL)
        if z_bot(t) > DECK + 4:
            member(bm, P(t, -TRUSS_N, z_bot(t)), P(t, TRUSS_N, z_bot(t)), 1.0, STEEL)
            if i % 2 == 0 and i < PANELS:
                t2 = ts[i + 1]
                member(bm, P(t, -TRUSS_N, z_top(t)), P(t2, TRUSS_N, z_top(t2)), 0.7, STEEL)
    # hangers: from the bottom chord down to the deck, where the chord is above it
    for t in ts[1:-1]:
        if z_bot(t) > DECK + 6:
            for n in (-TRUSS_N, TRUSS_N):
                member(bm, P(t, n, z_bot(t) - 1.6), P(t, n, DECK + 0.02), 0.9, STEEL)     # from the chord's underside to the deck
    # ---- the deck: 48.8 m wide, from the south approach to the north approach ---------------------------------------
    t0, t1 = -PYL_T - 420, PYL_T + 150
    cuts = sorted(set([t0, t1] + [tc + d for tc in (-PYL_T, PYL_T) for d in (-14.0, 14.0)] + [t0 + (t1 - t0) * i / 60 for i in range(61)]))
    cuts = [c for c in cuts if not any(abs(c - (tc + d)) < 2.0 and abs(d) != 14.0 for tc in (-PYL_T, PYL_T) for d in (-14.0, 14.0)) or c in (t0, t1)]
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 0.5:
            continue
        at_pylon = any(abs((a + b) / 2 - tc) < 14.0 + (b - a) / 2 for tc in (-PYL_T, PYL_T))
        hw = 13.9 if at_pylon else DECK_W / 2            # between the towers the deck narrows: the paths pass through their arches
        tm = (a + b) / 2
        crossing = abs(tm) <= HALF + 2 and z_bot(max(-HALF, min(HALF, tm))) < DECK + 3 and z_top(max(-HALF, min(HALF, tm))) > DECK - DECK_D - 1
        # where the arch trusses pass the deck (near the pylons) the deck is open round them: the truss planes
        # (n = +-TRUSS_N) run through 3 m slots between the carriageways, as on the real bridge
        spans = [(-hw, -TRUSS_N - 1.6), (-TRUSS_N + 1.6, TRUSS_N - 1.6), (TRUSS_N + 1.6, hw)] if crossing else [(-hw, hw)]
        for n0, n1 in spans:
            if n1 - n0 < 0.5:
                continue
            box_tnz(bm, a, b, n0, n1, DECK - 0.4, DECK, ROAD)
            if not at_pylon:
                box_tnz(bm, a, b, max(n0, -hw + 1.0), min(n1, hw - 1.0), DECK - DECK_D, DECK - 0.4, STEEL)
            for n in (-hw, hw):                       # parapet rails
                box_tnz(bm, a, b, n - 0.15, n + 0.15, DECK, DECK + 1.2, STEEL)
    # lamp standards along the deck edges (lit at night)
    k = t0 + 10
    while k < t1 - 5:
        for n in (-DECK_W / 2 + 0.6, DECK_W / 2 - 0.6):
            member(bm, P(k, n, DECK), P(k, n, DECK + 7.0), 0.25, STEEL)
            box_tnz(bm, k - 0.4, k + 0.4, n - 0.4, n + 0.4, DECK + 7.0, DECK + 7.6, LAMP)
        k += 24.0
    # approach piers outside the pylons, down to the ground (steel trestles on granite-faced piers)
    for t in [-PYL_T - 40 - 30 * i for i in range(13)] + [PYL_T + 40 + 30 * i for i in range(4)]:
        for n in (-17.0, 17.0):
            p = P(t, n, 0)
            g = pf.gz(p.x, p.y)
            box_tnz(bm, t - 3, t + 3, n - 3, n + 3, max(g, SEA) - SEA - 1.0, DECK - DECK_D, CONC)
    # ---- the pylon pairs: a granite abutment under the deck and two towers above it (89 m above the water) -------------
    for tc in (-PYL_T, PYL_T):
        box_tnz(bm, tc - 14, tc + 14, -32, 32, -2.0, DECK - DECK_D, GRAN)               # abutment
        sg = 1 if tc > 0 else -1                                                        # the skewback under the arch bearings
        box_tnz(bm, min(tc - sg * 14, sg * (HALF - 8)), max(tc - sg * 14, sg * (HALF - 8)), -22, 22, -2.0, Z_BOT_E - 2.0, GRAN)
        for sd in (-1, 1):
            n0, n1 = (14.0, 31.0) if sd > 0 else (-31.0, -14.0)
            box_tnz(bm, tc - 13.5, tc + 13.5, n0, n1, DECK - DECK_D, 62.0, GRAN)           # tower to the top chord
            box_tnz(bm, tc - 12.5, tc + 12.5, n0 + 1.2, n1 - 1.2, 62.0, 80.0, GRAN)        # upper stage
            box_tnz(bm, tc - 13.0, tc + 13.0, n0 + 0.8, n1 - 0.8, 80.0, 82.0, GRAN)        # cornice band
            box_tnz(bm, tc - 11.5, tc + 11.5, n0 + 2.5, n1 - 2.5, 82.0, 87.0, GRAN)        # attic
            box_tnz(bm, tc - 9.0, tc + 9.0, n0 + 4.0, n1 - 4.0, 87.0, 89.0, GRAN)          # parapet cap: 89 m
    o = pf.mesh_obj("nb_bridge", bm, M, smooth=False)
    o["pf_cantilever"] = True
    crown_flags(steel)
