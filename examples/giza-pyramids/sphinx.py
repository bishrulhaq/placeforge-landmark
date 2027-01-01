"""The Great Sphinx: 72.6 m long, 20.2 m high, 19 m wide across the haunches, facing due east, in its quarried hollow.
The figure is one smooth mesh sculpted from the reference photos by sphinx_sculpt.py (a signed distance field turned into
quads) and read here from sphinx_mesh.npz: after a change to the shape, run `python3 sphinx_sculpt.py` again. Here it is
thinned to the page's budget and given its stones: the bedded living rock of the body, the harder brown stone of the
head with the red-brown bands of the headcloth, and the restored limestone courses of the paws, haunches and tail.
Between the paws stand the granite Dream Stele (Thutmose IV) and its low walls."""
import math
import os
import bmesh
import bpy
import numpy as np
from mathutils import Vector
import pf_core as pf
import gizalib as gl

TRIS = 64000                                                       # before the cuts for the changes of stone
SOFT = ((6.9, 7.5), (9.3, 9.7), (11.2, 11.5))                      # softer, darker beds; they show only in places
COURSE = 0.55
RESTORED = (8 * COURSE, 9 * COURSE, 11 * COURSE)                                          # tops of the restored courses, which end raggedly


def load(x0, y0, z0):
    d = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sphinx_mesh.npz"))
    v = d["v"].astype(np.float32) / 500.0
    q = d["q"]
    me = bpy.data.meshes.new("sphinx_raw")
    me.from_pydata(v.tolist(), [], q.tolist())
    me.update()
    ob = bpy.data.objects.new("Sphinx", me)
    bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new("thin", "DECIMATE")
    md.ratio, md.use_collapse_triangulate = min(1.0, TRIS / (2.0 * len(q))), True
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    old, ob.data = ob.data, new
    bpy.data.meshes.remove(old)
    return ob


def cut(bm, co, no, want):
    """Cut the faces `want` picks along a plane, so a change of stone follows a clean line and not the triangles."""
    faces = [f for f in bm.faces if want(f.calc_center_median())]
    geom = faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, dist=0.001)


def restored(c):
    """The small-block casing of recent repairs: paws, lower chest and flanks, haunches and tail, with a stepped top edge."""
    top = RESTORED[min(2, int(gl.vn(c.x * 0.28, c.y * 0.28, 0.5) * 3.6))]
    if c.x > 13.0:                                             # higher up the chest
        top = max(top, RESTORED[2])
    return c.z < top or c.x > 23.6 or (c.x < -15.0 and c.z < 8.9)


def is_head(c):
    return c.z > 14.3 and c.x > 12.0 and abs(c.y) < 5.2


def is_face(c):
    return c.x > 18.6 and abs(c.y) < 2.35 and c.z < 18.82


def build(x0, y0, z0, stones):
    """stones: (body, restored courses, head, headcloth bands, soft beds, stele)."""
    ob = load(x0, y0, z0)
    for m in stones[:5]:                                       # before the faces get their numbers (clear() would zero them)
        ob.data.materials.append(m)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    cut(bm, (0, 0, 3.5), (0, 0, 1), lambda c: 2.5 < c.z < 4.5)
    cut(bm, (0, 0, 8.9), (0, 0, 1), lambda c: 8.0 < c.z < 9.8 and c.x < -15)
    for h in RESTORED:
        cut(bm, (0, 0, h), (0, 0, 1), lambda c, h=h: abs(c.z - h) < 0.6 and -15.0 < c.x < 23.6)
    for a, b in SOFT:                                          # the soft beds that weather back are darker stone
        for h in (a, b):
            cut(bm, (0, 0, h), (0, 0, 1), lambda c, h=h: abs(c.z - h) < 0.5 and not is_head(c))
    for h in (14.80, 14.94, 16.34, 16.50):
        cut(bm, (0, 0, h), (0, 0, 1), lambda c, h=h: is_face(c) and c.x > 19.0 and abs(c.z - h) < 0.3)
    k = 1.0 / math.hypot(0.30, 1.0)
    cloth = lambda c: c.z > 15.3 and c.x > 12.0 and abs(c.y) < 5.2 and not is_face(c)
    for i in range(6, 16):
        for edge in (0.14, 0.58):
            h = (i + edge) * 1.15                                  # the same stripes as sphinx_sculpt.head(): z - 0.3 x
            cut(bm, (0, 0, h), (-0.30 * k, 0, k), lambda c, h=h: cloth(c) and abs(c.z - 0.30 * c.x - h) < 0.8)
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        c = f.calc_center_median()
        f.smooth = True
        if is_head(c):
            ph = ((c.z - 0.30 * c.x) / 1.15) % 1.0
            eye = 0.55 < abs(c.y) < 1.55 and 17.55 < c.z < 17.95 and c.x > 20.0
            mouth = abs(c.y) < 1.1 and abs(c.z - 15.45 - 0.07 * (c.y / 1.15) ** 2) < 0.09 and c.x > 20.5
            crack = not cloth(c) and abs(c.y) > 1.15 and (16.34 < c.z < 16.50 or 14.80 < c.z < 14.94)          # the open joints across the face
            weather = gl.vn(c.y * 0.9, c.z * 0.55, c.x * 0.9) > 0.74 and not cloth(c)     # darker skin that has not flaked off
            worn = gl.vn(c.x * 0.8 + 5.0, c.y * 0.8, c.z * 1.6) > 0.42                   # the stripes survive only in traces
            f.material_index = 3 if eye or mouth or crack or weather or (cloth(c) and worn and 0.14 < ph < 0.58) else 2
        elif restored(c):
            f.material_index = 1
        else:
            soft = any(a < c.z < b for a, b in SOFT) and gl.vn(c.x * 0.3, c.y * 0.3, c.z * 0.7) > 0.5 and c.x < 13.0
            f.material_index = 4 if soft else 0
    for v in bm.verts:
        v.co.x += x0
        v.co.y += y0
        v.co.z += z0
    bm.to_mesh(ob.data)
    bm.free()
    tones = stones
    # the Dream Stele between the forepaws: a small dark red-brown granite slab 2.2 m wide and 3.6 m high with a rounded top,
    # and the low walls of Thutmose IV's enclosure beside it
    sb = bmesh.new()
    hw, hs, th = 1.1, 2.5, 0.55                                   # half width, height of the straight sides, thickness
    prof = [(-hw, 0.0), (hw, 0.0)] + [(hw * math.cos(math.pi * k / 10), hs + hw * math.sin(math.pi * k / 10)) for k in range(0, 11)]
    prof = prof[:2] + [(hw * math.cos(math.pi * k / 10), hs + hw * math.sin(math.pi * k / 10)) for k in range(0, 11)]
    fr = [sb.verts.new((x0 + 24.6, y0 + yy, z0 - 0.4 + zz)) for yy, zz in prof]
    bk = [sb.verts.new((x0 + 24.6 + th, y0 + yy, z0 - 0.4 + zz)) for yy, zz in prof]
    n = len(prof)
    sb.faces.new(fr[::-1])
    sb.faces.new(bk)
    for k in range(n):
        sb.faces.new((fr[k], fr[(k + 1) % n], bk[(k + 1) % n], bk[k]))
    bmesh.ops.recalc_face_normals(sb, faces=sb.faces[:])
    gl.box(sb, x0 + 24.1, y0 - 1.9, z0 - 0.4, x0 + 24.5, y0 - 1.65, z0 + 1.0, 0)
    gl.box(sb, x0 + 24.1, y0 + 1.65, z0 - 0.4, x0 + 24.5, y0 + 1.9, z0 + 1.0, 0)
    so = pf.mesh_obj("Sphinx Dream Stele", sb, [tones[1], tones[5]])
    for p in so.data.polygons:
        p.material_index = 0 if abs(p.center.y - y0) > 1.5 else 1
    return ob
