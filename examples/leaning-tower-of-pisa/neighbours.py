"""The named buildings and the ground of the Piazza dei Miracoli, modelled by hand at their mapped places:

  * Pisa Cathedral (Duomo): Latin cross, banded marble, blind arcades, four-tier west facade, lead roofs, elliptical dome
  * Baptistery: 34 m round, 54.86 m high, arcaded, Gothic gables, dome tile on the west side and lead on the east
  * Camposanto Monumentale: long marble cloister with 43 blind arches outside, slate roof ring, court with a lawn
  * Cappella dal Pozzo (the small domed chapel at the Camposanto's east end)
  * the crenellated Mura di Pisa (11 m) on the west and north of the piazza
  * the lawn as one big green with mowing stripes, the stone paths cut out of it, the Duomo's marble apron
The old town round it is drawn by town.py (installed from landmark.py). data/piazza.json comes from prep_piazza.py."""
import json, math, os, sys
import bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import pf_core as pf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import monuments as mo


def _tess(bm, ring, holes, zf, mat, lift):
    loops = [[Vector((p[0], p[1], 0.0)) for p in ring]] + [[Vector((p[0], p[1], 0.0)) for p in h] for h in holes]
    tris = tessellate_polygon(loops)
    allp = list(ring) + [p for h in holes for p in h]
    bm1 = bmesh.new()
    vs = [bm1.verts.new((p[0], p[1], 0.0)) for p in allp]
    for t in tris:
        a, b, c = allp[t[0]], allp[t[1]], allp[t[2]]
        if (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]) < 0:
            t = (t[0], t[2], t[1])
        try:
            bm1.faces.new((vs[t[0]], vs[t[1]], vs[t[2]]))
        except ValueError:
            pass
    for _ in range(4):
        long_ = [e for e in bm1.edges if e.calc_length() > 12.0]
        if not long_:
            break
        bmesh.ops.subdivide_edges(bm1, edges=long_, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm1, faces=bm1.faces[:])
    vm = {}
    for v in bm1.verts:
        vm[v] = bm.verts.new((v.co.x, v.co.y, zf(v.co.x, v.co.y) + lift))
    for f in bm1.faces:
        try:
            bm.faces.new([vm[v] for v in f.verts]).material_index = mat
        except ValueError:
            pass
    bm1.free()


def build(mp):
    data = json.load(open(os.path.join(pf.PROJECT, "data", "piazza.json")))
    M = mo.mats()
    gz = lambda x, y: pf.gz(x, y)
    zg_d = gz(-80.0, 30.0)
    zg_b = gz(-196.0, 28.0)
    zg_c = gz(-135.0, 108.0)

    # ---- lawn: one big green, mowing stripes, the paths and aprons cut out
    g_a = pf.simple_mat("pisa_grass_a", mo.lin(46, 112, 30), 0.93)
    g_b = pf.simple_mat("pisa_grass_b", mo.lin(74, 150, 46), 0.93)
    curb = pf.simple_mat("pisa_lawn_curb", mo.lin(214, 206, 190), 0.8)
    bm = bmesh.new()
    nl = 0
    for mat, key in ((0, "lawn_a"), (1, "lawn_b")):
        for rg in data[key]:
            _tess(bm, rg["ext"], rg["holes"], gz, mat, 0.2)
            nl += 1
            for ringp in [rg["ext"]] + rg["holes"]:
                for i in range(len(ringp)):
                    a, b = ringp[i], ringp[(i + 1) % len(ringp)]
                    if abs(a[0] - b[0]) < 0.02 and abs(round(a[0] / 6.0) * 6.0 - a[0]) < 0.02:
                        continue                                    # a seam between two stripes, not an edge of the lawn
                    # the outline is counter-clockwise for the exterior; holes run the other way: the outward side follows
                    try:
                        f = bm.faces.new([bm.verts.new((a[0], a[1], gz(*a) + 0.02)), bm.verts.new((b[0], b[1], gz(*b) + 0.02)),
                                          bm.verts.new((b[0], b[1], gz(*b) + 0.2)), bm.verts.new((a[0], a[1], gz(*a) + 0.2))])
                        f.material_index = 2
                    except ValueError:
                        pass
    pf.mesh_obj("Piazza dei Miracoli lawn", bm, [g_a, g_b, curb])
    pf.log("pisa: lawn %d stripe polygons" % nl)

    # ---- the Duomo's marble apron
    bm = bmesh.new()
    for rg in data["duomo_apron"]:
        _tess(bm, rg["ext"], rg["holes"], lambda x, y: zg_d, 0, 0.42)
        ex = rg["ext"]
        for i in range(len(ex)):
            a, b = ex[i], ex[(i + 1) % len(ex)]
            try:
                f = bm.faces.new([bm.verts.new((a[0], a[1], zg_d - 0.2)), bm.verts.new((b[0], b[1], zg_d - 0.2)),
                                  bm.verts.new((b[0], b[1], zg_d + 0.42)), bm.verts.new((a[0], a[1], zg_d + 0.42))])
                f.material_index = 1
                f.normal_update()
                c = f.calc_center_median()
                if f.normal.x * (c.x + 80) + f.normal.y * (c.y - 30) < 0 and False:
                    f.normal_flip()
            except ValueError:
                pass
    pf.mesh_obj("Duomo marble apron", bm, [M[mo.MI["paving"]], M[mo.MI["steps"]]])

    # ---- Pisa Cathedral
    bm = bmesh.new()
    info = mo.build_duomo(bm, zg_d + 0.42)
    xs = [v.co.x for v in bm.verts]
    pf.MEASURES["duomo_length"] = max(xs) - min(xs)
    pf.mesh_obj("Pisa Cathedral (Duomo)", bm, M)

    # ---- Baptistery
    bm = bmesh.new()
    mo.build_baptistery(bm, -196.0, 27.9, zg_b)
    xs = [v.co.x for v in bm.verts if v.co.z > zg_b + 2.0]
    pf.MEASURES["baptistery_diameter"] = max(xs) - min(xs)
    pf.MEASURES["baptistery_height"] = max(v.co.z for v in bm.verts) - zg_b
    pf.mesh_obj("Pisa Baptistery", bm, M)

    # ---- Camposanto and its chapel
    bm = bmesh.new()
    cs = data["camposanto"]
    res = mo.build_camposanto(bm, [tuple(p) for p in cs["outer"]], zg_c)
    mo.build_cappella(bm, cs["cappella"], gz(-66.5, 102.0))
    pf.mesh_obj("Camposanto Monumentale", bm, M)
    # court lawn
    bm = bmesh.new()
    inner = res["inner"]
    if inner:
        ring = [(p[0], p[1]) for p in inner]
        _tess(bm, ring, [], gz, 0, 0.5)
        pf.mesh_obj("Camposanto court lawn", bm, [g_a])

    # ---- city wall
    bm = bmesh.new()
    n = mo.build_wall(bm, data["walls"], height=11.0)
    pf.mesh_obj("Mura di Pisa city wall", bm, M)
    pf.log("pisa: city wall %d lines, %d merlons" % (len(data["walls"]), n))
