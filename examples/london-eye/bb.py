"""Across the river: the Elizabeth Tower (Big Ben), the Palace of Westminster and Westminster Bridge, carried over in a
lighter form from the Big Ben project (bb_tower.py, bb_near.py, bb_palace.py are its files). They are built in that
project's own frame (metres from the tower) and then moved to their place here."""
import json, math, os, sys
import bmesh, bpy
from mathutils import Matrix, Vector
import pf_core as pf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bb_tower, bb_near, bb_palace

OX, OY = -348.7, -292.7                 # the tower's pin in this scene, from the two pins' coordinates
O = Vector((OX, OY, 0.0))
BR_Z = 3.4                              # deck of Westminster Bridge over the level bank (estimate)


def build(mp):
    real = {k: getattr(pf, k) for k in ("gz", "flag", "clock", "walk", "glow")}
    clocks, walks, glows = [], [], []
    pf.gz = lambda x, y, field="dry": real["gz"](x + OX, y + OY, field)
    pf.flag = lambda b, t, *a, **k: flags.append((b, t, a, k))
    pf.clock = lambda h, m, c, n, **k: clocks.append((h, m, c, n, k))
    pf.walk = lambda pts, **k: walks.append((pts, k))
    pf.glow = lambda x, y, z, **k: glows.append((x, y, z, k))
    flags = []
    before = set(bpy.data.objects)
    try:
        bb_tower.build(mp)
        ms = bb_near.mats()
        bm = bmesh.new()
        bb_near.river_front(bm, bm, bm)
        bb_near._obj("Palace of Westminster river front", bm, ms)
        bb_palace.palace(ms, bb_near.MI, mp, HERE)
        bb_near.victoria_tower(ms, (-55.0, -262.0))
        bb_near.central_tower(ms, (-9.5, -146.0))
        d = json.load(open(os.path.join(HERE, "bb_hall.json")))
        data = {"buildings": d["buildings"]}
        data["buildings"] = {i: b for i, b in enumerate(d["buildings"])}
        hall_data = {"buildings": [{"p": [[1e6, 1e6]]}] * 2027}
        hall_data["buildings"] = list(hall_data["buildings"]) + d["buildings"]
        hall_data["buildings"][2026] = {"p": d["hall"]}
        bb_near.westminster_hall(ms, hall_data)
        bb_near.terrace(ms)
        water = real["gz"](-175.0, -276.0, "z")
        bridge(ms, water)
        new = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
        bb_near.light_windows(new)
        bb_near.one_palace(new)
        bb_near.floodlight([o for o in set(bpy.data.objects) - before if o.type == "MESH"])
    finally:
        for k, f in real.items():
            setattr(pf, k, f)
    bpy.context.view_layer.update()
    for o in set(bpy.data.objects) - before:
        if o.type == "MESH":
            o.data.transform(Matrix.Translation(O) @ o.matrix_world)
            o.matrix_world = Matrix.Identity(4)
    for h, m, c, n, k in clocks:
        pf.clock(h, m, tuple(Vector(c) + O), n, **k)
    for b, t, a, k in flags:
        pf.flag(tuple(Vector(b) + O), tuple(Vector(t) + O), *a, **k)
    for pts, k in walks:
        pf.walk([(x + OX, y + OY, z) for x, y, z in pts], **k)
    for x, y, z, k in glows:
        pf.glow(x + OX, y + OY, z, **k)


def bridge(ms, water):
    """Westminster Bridge: seven green arches, 250 m by 26 m, trefoil parapet and three-globe lamps. The road on it is
    this mesh's; the mapped traffic rides it through place.json decks."""
    N = bb_near
    zwater = water
    zk, B = N.BR_KERB, N.BR_HALF
    br_y, X0, X1 = N.br_y, N.BR_X0, N.BR_X1
    deck_z = lambda x: BR_Z
    L = X1 - X0
    spans = [30.5, 33.5, 36.6, 38.6, 36.6, 33.5, 30.5]
    piers = [X0]
    for s in spans:
        piers.append(piers[-1] + s * L / sum(spans))
    bm = bmesh.new()
    GRN, PIER, GLOW, ASPH, PAV, KERB, PAINT = range(7)

    def strip(xa, xb, o0, o1, z, mat):
        v = [bm.verts.new((x, br_y(x) + o, deck_z(x) + z)) for x, o in ((xa, o0), (xb, o0), (xb, o1), (xa, o1))]
        bm.faces.new(v).material_index = mat
    n = 40
    for k in range(n):
        xa, xb = X0 + L * k / n, X0 + L * (k + 1) / n
        strip(xa, xb, -N.BR_ROAD, N.BR_ROAD, 0.05, ASPH)
        for sd in (-1, 1):
            strip(xa, xb, min(sd * N.BR_ROAD, sd * B), max(sd * N.BR_ROAD, sd * B), zk, PAV)
            for off in (5.6, 7.7):
                strip(xa, xb, sd * off - 0.07, sd * off + 0.07, 0.065, PAINT)
        strip(xb, xa, -B, B, -0.9, GRN)
    for side in (-1, 1):
        y_at = lambda x, d, side=side: br_y(x) + side * (B + d)
        for xa, xb in zip(piers, piers[1:]):
            m = 16

            def hz(x):
                u = max(0.0, min(1.0, (x - xa) / (xb - xa)))
                return zwater + 0.3 + (deck_z(x) - 1.0 - zwater - 0.3) * math.sin(math.pi * u) ** 0.55
            for i in range(m):
                x0, x1 = xa + (xb - xa) * i / m, xa + (xb - xa) * (i + 1) / m
                for d in (0.0, -0.5):
                    v = [bm.verts.new((x, y_at(x, d), z)) for x, z in ((x0, hz(x0)), (x1, hz(x1)), (x1, deck_z(x1) + zk), (x0, deck_z(x0) + zk))]
                    bm.faces.new(v if (side > 0) == (d == 0.0) else v[::-1]).material_index = GRN
                v = [bm.verts.new((x, y_at(x, d), hz(x))) for x, d in ((x0, -0.5), (x1, -0.5), (x1, 0.0), (x0, 0.0))]
                bm.faces.new(v if side > 0 else v[::-1]).material_index = GRN
                pf.beam(bm, (x0, y_at(x0, 0.12), hz(x0) + 0.25), (x1, y_at(x1, 0.12), hz(x1) + 0.25), 0.22, 0.45, mat=GRN)
        count = int(L / 1.66)
        step = L / count
        for i in range(count):
            x = X0 + i * step
            P = lambda s, d, z, x=x: (x + s, y_at(x + s, d), deck_z(x + s) + zk + z)
            N._trefoil_panel(bm, P, -0.28, -0.06, step, 0.12, 0.86, GRN)
        for z, d, w, h in ((0.06, -0.17, 0.36, 0.12), (1.04, -0.17, 0.34, 0.13), (-0.12, 0.14, 0.3, 0.24)):
            pf.beam(bm, (X0, y_at(X0, d), BR_Z + zk + z), (X1, y_at(X1, d), BR_Z + zk + z), w, h, mat=GRN)
        for x in sorted(piers + [(a + b) / 2 for a, b in zip(piers, piers[1:])]):
            x = min(max(x, X0 + 0.5), X1 - 0.5)
            y, z = y_at(x, -0.17), deck_z(x) + zk
            pf.cube(bm, (x, y, z + 0.62), (0.62, 0.5, 1.24), mat=GRN)
            pf.beam(bm, (x, y, z + 1.2), (x, y, z + 3.9), 0.16, 0.16, mat=GRN)
            pf.beam(bm, (x - 0.55, y, z + 3.25), (x + 0.55, y, z + 3.25), 0.09, 0.09, mat=GRN)
            pf.glow(x, y, z + 3.6, height=3.6, k=0.8)
            for gx, gz_ in ((-0.55, 3.52), (0.55, 3.52), (0.0, 4.15)):
                got = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.27, matrix=Matrix.Translation((x + gx, y, z + gz_)))
                for f in {f for v in got["verts"] for f in v.link_faces}:
                    f.material_index = GLOW
    for xp in piers[1:-1]:
        pf.cube(bm, (xp, br_y(xp), (zwater - 2 + BR_Z - 0.9) / 2), (4.0, 2 * B - 0.4, BR_Z - 0.9 - zwater + 2), mat=PIER)
    for end, out in ((X0, -1.0), (X1, 1.0)):                     # the abutments and the slopes down to the streets
        pf.cube(bm, (end + out * 2.0, br_y(end), (zwater - 2 + BR_Z - 0.1) / 2), (4.0, 2 * B + 2, BR_Z - 0.1 - zwater + 2), mat=PIER)
        a, b = end, end + out * 30.0
        v = [bm.verts.new((x, br_y(end) + o, z)) for x, o, z in ((a, -B, BR_Z + .05), (b, -B, 0.06), (b, B, 0.06), (a, B, BR_Z + .05))]
        f = bm.faces.new(v if out > 0 else v[::-1])
        f.material_index = ASPH
        for o in (-B, B):
            bm.faces.new([bm.verts.new(p) for p in ((a, br_y(end) + o, -1.0), (b, br_y(end) + o, -1.0), (b, br_y(end) + o, 0.06), (a, br_y(end) + o, BR_Z))]).material_index = PIER
    extra = [pf.simple_mat("br_asphalt", (0.05, 0.05, 0.055), 0.8), pf.simple_mat("br_paving", (0.30, 0.28, 0.25), 0.85),
             pf.simple_mat("br_kerb", (0.45, 0.45, 0.43), 0.8), pf.simple_mat("br_paint", (0.55, 0.55, 0.52), 0.7)]
    bb_near._obj("Westminster Bridge", bm, [ms[N.GREEN], ms[N.WALL_D], ms[N.CAPS]] + extra)
    for side in (-1, 1):
        pf.walk([(x, br_y(x) + side * 10.3, BR_Z + zk) for x in (X0 + 3, 193.5, X1 - 3)], people=90, width=3.0)
