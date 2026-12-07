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


def build(mp):
    steel = pf.simple_mat("nb_bridge_steel", (0.10, 0.12, 0.12), 0.55, 0.6)        # dark grey-green paint ("Bridge Grey")
    granite = pf.simple_mat("nb_bridge_granite", (0.42, 0.36, 0.28), 0.8, bump=0.08)  # Moruya granite, warm grey
    road = pf.simple_mat("nb_bridge_road", (0.07, 0.07, 0.075), 0.9)
    conc = pf.simple_mat("nb_bridge_concrete", (0.40, 0.39, 0.36), 0.85)
    lamp = pf.simple_mat("nb_bridge_lamp", (0.95, 0.85, 0.65), 0.5)
    b = next(n for n in lamp.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Color"].default_value = (1.0, 0.78, 0.45, 1.0)
    b.inputs["Emission Strength"].default_value = 3.0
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
    t0, t1 = -PYL_T - 170, PYL_T + 150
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
    for t in [-PYL_T - 40 - 30 * i for i in range(5)] + [PYL_T + 40 + 30 * i for i in range(4)]:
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
