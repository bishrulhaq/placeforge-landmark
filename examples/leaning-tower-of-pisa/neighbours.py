"""Piazza dei Miracoli (Field of Miracles) lawns from exact OpenStreetMap grass polygons.

OSM maps Piazza del Duomo as both an enclosing pedestrian plaza and individual manicured
grass lawns inside it. The generic terrain pass strips lawn faces under plazas, so we
restore the exact mapped lawns here, sitting cleanly above the marble walkways with a
subtle stone curb.
"""
import json, math, os
import bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import pf_core as pf


def build(mp):
    osm_path = os.path.join(pf.PROJECT, "map", "osm.json")
    data = json.load(open(osm_path))
    mat_grass = pf.simple_mat("pisa_piazza_grass", (0.095, 0.24, 0.048), 0.92)
    mat_curb = pf.simple_mat("pisa_lawn_curb", (0.76, 0.73, 0.67), 0.72)

    bm = bmesh.new()
    n_lawns = 0
    for a in data.get("areas", []):
        if a.get("k") != "grass":
            continue
        pts = a.get("p") or []
        if len(pts) < 3:
            continue
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        if math.hypot(cx, cy) > 230.0:
            continue
        # Lift slightly above the plaza paving (+0.28 m over terrain) so walkways stay crisp
        ring2d = [Vector((p[0], p[1], 0.0)) for p in pts]
        tris = tessellate_polygon([ring2d])
        if not tris:
            continue
        # Subdivide large lawn triangles so the grass follows the 5 m terrain grid cleanly
        # without the subdivided plaza paving underneath poking through the middle of a lawn.
        bm_one = bmesh.new()
        top_verts = [bm_one.verts.new((p[0], p[1], 0.0)) for p in pts]
        for t in tris:
            a0, a1, a2 = pts[t[0]], pts[t[1]], pts[t[2]]
            if (a1[0] - a0[0]) * (a2[1] - a0[1]) - (a2[0] - a0[0]) * (a1[1] - a0[1]) < 0:
                t = (t[0], t[2], t[1])
            try:
                bm_one.faces.new((top_verts[t[0]], top_verts[t[1]], top_verts[t[2]])).material_index = 0
            except ValueError:
                pass
        for _ in range(4):
            long_edges = [e for e in bm_one.edges if e.calc_length() > 6.0]
            if not long_edges:
                break
            bmesh.ops.subdivide_edges(bm_one, edges=long_edges, cuts=1, use_grid_fill=False)
            bmesh.ops.triangulate(bm_one, faces=bm_one.faces[:])
        vmap = {}
        for v in bm_one.verts:
            vmap[v] = bm.verts.new((v.co.x, v.co.y, pf.gz(v.co.x, v.co.y) + 0.32))
        for f in bm_one.faces:
            try:
                bm.faces.new([vmap[v] for v in f.verts]).material_index = 0
            except ValueError:
                pass
        bm_one.free()
        # Low white marble curb around each lawn edge
        curb_top = [bm.verts.new((p[0], p[1], pf.gz(p[0], p[1]) + 0.32)) for p in pts]
        curb_bot = [bm.verts.new((p[0], p[1], pf.gz(p[0], p[1]) + 0.14)) for p in pts]
        m = len(pts)
        for i in range(m):
            j = (i + 1) % m
            try:
                bm.faces.new((curb_bot[i], curb_bot[j], curb_top[j], curb_top[i])).material_index = 1
            except ValueError:
                pass
        n_lawns += 1

    if n_lawns:
        pf.mesh_obj("Piazza dei Miracoli lawns", bm, [mat_grass, mat_curb])
        pf.log("pisa: restored %d mapped Piazza dei Miracoli lawns" % n_lawns)
    else:
        bm.free()

    _build_duomo()


def _box_pitched(bm, x0, x1, y0, y1, z0, z_eave, z_ridge, along_x, mat_wall, mat_band, mat_roof):
    """Add a striped Romanesque marble basilica hall with a pitched terracotta roof."""
    # Alternating horizontal white/grey marble courses
    h = z_eave - z0
    n_bands = max(2, int(h / 2.6))
    for i in range(n_bands):
        za = z0 + h * i / n_bands
        zb = z0 + h * (i + 1) / n_bands
        m = mat_band if i % 2 == 1 else mat_wall
        pf.cube(bm, ((x0 + x1) * 0.5, (y0 + y1) * 0.5, (za + zb) * 0.5),
                (x1 - x0, y1 - y0, zb - za), mat=m)
    # Pitched gable roof
    if along_x:
        ym = 0.5 * (y0 + y1)
        v = [bm.verts.new(p) for p in [
            (x0, y0, z_eave), (x1, y0, z_eave), (x1, y1, z_eave), (x0, y1, z_eave),
            (x0, ym, z_ridge), (x1, ym, z_ridge),
        ]]
        bm.faces.new((v[0], v[1], v[5], v[4])).material_index = mat_roof
        bm.faces.new((v[2], v[3], v[4], v[5])).material_index = mat_roof
        bm.faces.new((v[3], v[0], v[4])).material_index = mat_wall
        bm.faces.new((v[1], v[2], v[5])).material_index = mat_wall
    else:
        xm = 0.5 * (x0 + x1)
        v = [bm.verts.new(p) for p in [
            (x0, y0, z_eave), (x1, y0, z_eave), (x1, y1, z_eave), (x0, y1, z_eave),
            (xm, y0, z_ridge), (xm, y1, z_ridge),
        ]]
        bm.faces.new((v[0], v[4], v[5], v[3])).material_index = mat_roof
        bm.faces.new((v[1], v[2], v[5], v[4])).material_index = mat_roof
        bm.faces.new((v[0], v[1], v[4])).material_index = mat_wall
        bm.faces.new((v[2], v[3], v[5])).material_index = mat_wall


def _build_duomo():
    """Pisa Cathedral (Duomo di Santa Maria Assunta): Romanesque white/grey striped marble
    cruciform basilica with terracotta pitched roofs, east apse facing the tower, and
    elliptical crossing dome on its exact OSM footprint (-122.5..-23.0, -5.7..65.3)."""
    mats = [
        pf.simple_mat("duomo_marble_white", (0.86, 0.82, 0.74), 0.54),   # 0: San Giuliano white marble
        pf.simple_mat("duomo_marble_grey",  (0.62, 0.60, 0.56), 0.58),   # 1: Pisan grey marble bands
        pf.simple_mat("duomo_terracotta",   (0.50, 0.21, 0.11), 0.72),   # 2: Tuscan terracotta roof tiles
        pf.simple_mat("duomo_lead_dome",    (0.46, 0.48, 0.50), 0.42, 0.35),  # 3: lead-clad elliptical dome
        pf.simple_mat("duomo_shadow",       (0.24, 0.22, 0.20), 0.82),   # 4: recessed Romanesque windows/arches
    ]
    # Warm subtle night uplight matching the tower
    pf.viewer_emission(mats[0], (1.0, 0.82, 0.54), 0.10)
    pf.viewer_emission(mats[1], (1.0, 0.80, 0.52), 0.06)
    pf.viewer_emission(mats[3], (1.0, 0.84, 0.60), 0.05)

    bm = bmesh.new()
    z0 = pf.gz(-58.0, 30.0) - 0.4
    cy = 30.0

    # Lower side aisles (nave + choir)
    _box_pitched(bm, -122.0, -34.0, cy - 16.8, cy + 16.8, z0, z0 + 13.8, z0 + 17.2, True, 0, 1, 2)
    # Upper central clerestory nave
    _box_pitched(bm, -122.5, -33.0, cy - 8.6, cy + 8.6, z0 + 13.5, z0 + 26.5, z0 + 32.0, True, 0, 1, 2)
    # Lower transept side aisles
    _box_pitched(bm, -70.0, -46.0, -4.0, 64.0, z0, z0 + 13.2, z0 + 16.5, False, 0, 1, 2)
    # Upper transept hall
    _box_pitched(bm, -65.5, -50.5, -4.5, 64.5, z0 + 13.0, z0 + 25.5, z0 + 30.8, False, 0, 1, 2)

    # Semicircular East Apse facing the Leaning Tower (x ~ -33 to -23.5) and North/South transept apses
    def _apse(cx, ay, r, h_wall, h_cone, a0, a1, segs=18):
        for bi in range(6):
            za = z0 + h_wall * bi / 6
            zb = z0 + h_wall * (bi + 1) / 6
            m = 1 if bi % 2 == 1 else 0
            r0_v = [bm.verts.new((cx + r * math.cos(a0 + (a1 - a0) * i / segs),
                                  ay + r * math.sin(a0 + (a1 - a0) * i / segs), za)) for i in range(segs + 1)]
            r1_v = [bm.verts.new((cx + r * math.cos(a0 + (a1 - a0) * i / segs),
                                  ay + r * math.sin(a0 + (a1 - a0) * i / segs), zb)) for i in range(segs + 1)]
            for i in range(segs):
                bm.faces.new((r0_v[i], r0_v[i + 1], r1_v[i + 1], r1_v[i])).material_index = m
        # Conical terracotta half-dome
        rim = [bm.verts.new((cx + (r + 0.3) * math.cos(a0 + (a1 - a0) * i / segs),
                             ay + (r + 0.3) * math.sin(a0 + (a1 - a0) * i / segs), z0 + h_wall)) for i in range(segs + 1)]
        apex = bm.verts.new((cx, ay, z0 + h_wall + h_cone))
        for i in range(segs):
            bm.faces.new((rim[i], rim[i + 1], apex)).material_index = 2

    _apse(-33.5, cy, 9.6, 23.0, 5.5, -math.pi * 0.5, math.pi * 0.5)
    _apse(-58.0, 63.5, 7.2, 19.5, 4.2, 0.0, math.pi)
    _apse(-58.0, -3.5, 7.2, 19.5, 4.2, math.pi, 2.0 * math.pi)

    # Iconic elliptical crossing dome over (-58.0, 30.0)
    dx, dy = -58.0, cy
    rx, ry = 8.4, 10.6
    segs = 28
    # Drum (striped white marble)
    drum_levels = [(z0 + 25.5, 1.0, 0), (z0 + 29.0, 1.0, 1), (z0 + 31.5, 1.0, 0), (z0 + 34.0, 1.03, 0)]
    rings = []
    for zz, sc, _ in drum_levels:
        rings.append([bm.verts.new((dx + rx * sc * math.cos(2 * math.pi * i / segs),
                                    dy + ry * sc * math.sin(2 * math.pi * i / segs), zz)) for i in range(segs)])
    for idx in range(len(drum_levels) - 1):
        m = drum_levels[idx][2]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((rings[idx][i], rings[idx][j], rings[idx + 1][j], rings[idx + 1][i])).material_index = m
    # Elliptical lead-clad dome curve up to z0 + 46.5 m + lantern to 49.5 m
    dome_steps = 8
    d_rings = []
    for k in range(dome_steps + 1):
        phi = (k / dome_steps) * (math.pi * 0.48)
        sc = math.cos(phi)
        zz = z0 + 34.0 + 12.2 * math.sin(phi)
        d_rings.append([bm.verts.new((dx + rx * sc * math.cos(2 * math.pi * i / segs),
                                      dy + ry * sc * math.sin(2 * math.pi * i / segs), zz)) for i in range(segs)])
    for k in range(dome_steps):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((d_rings[k][i], d_rings[k][j], d_rings[k + 1][j], d_rings[k + 1][i])).material_index = 3
    # Small cupola lantern at apex
    pf.cube(bm, (dx, dy, z0 + 47.6), (2.2, 2.2, 3.0), mat=0)
    l_rim = [bm.verts.new((dx + 1.5 * math.cos(2 * math.pi * i / 8),
                           dy + 1.5 * math.sin(2 * math.pi * i / 8), z0 + 49.1)) for i in range(8)]
    l_tip = bm.verts.new((dx, dy, z0 + 50.8))
    for i in range(8):
        bm.faces.new((l_rim[i], l_rim[(i + 1) % 8], l_tip)).material_index = 3

    pf.mesh_obj("Pisa Cathedral (Duomo)", bm, mats)
    pf.log("pisa: built Romanesque Pisa Cathedral (Duomo)")
