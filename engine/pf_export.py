"""placeforge engine, Blender -> Three.js. Writes <project>/web/data/scene.json + scene.bin.gz for viewer/build.py.

What travels is the generator's output, not heavy meshes:
    boxes   17 float32 per generated building (the viewer rebuilds walls, hipped roofs, windows in its shader)
    polys   mapped footprints as triangles: position 3, colour 3, roof, glass, rnd per vertex
    trees   x, y, scale, kind, rotation per tree (the viewer instances its own tree shapes)
    lamps   x, y, rotation
    meshes  everything else (roads, water, areas, bridges, the landmark) as triangles with normals, grouped by
            material; each material's Principled constants (colour, roughness, metallic, emission) go in the JSON.
A landmark's procedural shader detail does not travel: give its materials honest constant colours, or accept flat ones.
"""
import base64, bpy, bmesh, gzip, json, math, os, re, struct
from array import array
from mathutils import Matrix, Vector
import pf_core as pf
import pf_city as city
import pf_cam as cam
import pf_relief
from pf_core import cfg

SKIP = ("city", "trees", "street_lamps", "haze", "clouds_high", "clouds_low", "ground", "sun", "cam")


def season_menu():
    """The seasons the page offers. web.seasons names them; without it a tropical place that lists no seasons of its own keeps summer only
    (snow on the Petronas Towers is never true), and every other place offers all five."""
    s = cfg("web.seasons")
    if s:
        return ["summer"] + [x for x in ("autumn", "winter", "bare", "blossom") if x in s]
    return ["summer"] if abs(float(cfg("lat", 45.0))) < 23.5 and not cfg("region.seasons") else None


def relief_credit():
    """The credit line the far relief's data asks for, unless the project's own credit already carries it."""
    if not pf_relief.ready() or "WorldCover" in str(cfg("web.credit") or ""):
        return None
    return "Far relief: AWS Terrain Tiles (Mapzen / Tilezen). Land cover: ESA WorldCover 2021 (CC BY 4.0, contains modified Copernicus Sentinel data)"


def bare_image(raw):
    """A PNG or JPEG file without its notes (camera, place, author, software): a page should carry the picture only."""
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        out, i = [raw[:8]], 8
        while i + 12 <= len(raw):
            n, kind = struct.unpack(">I", raw[i:i + 4])[0], raw[i + 4:i + 8]
            if kind not in (b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"):
                out.append(raw[i:i + 12 + n])
            i += 12 + n
        return b"".join(out)
    if raw[:2] == b"\xff\xd8":
        out, i = [raw[:2]], 2
        while i + 4 <= len(raw) and raw[i] == 0xFF and raw[i + 1] != 0xDA:
            n = 2 + struct.unpack(">H", raw[i + 2:i + 4])[0]
            if raw[i + 1] not in (0xE1, 0xED, 0xFE):          # EXIF and XMP, IPTC, comment
                out.append(raw[i:i + n])
            i += n
        return b"".join(out) + raw[i:]
    return raw


WET = {"water", "waters", "sea", "pool", "pools", "lake", "lakes"}      # whole words of a name: a seawall and a stadium seat are not the sea


def mat_info(m, obj_name):
    d = {"name": m.name if m else "none", "color": [0.5, 0.5, 0.5], "rough": 0.8, "metal": 0.0, "emit": [0, 0, 0], "alpha": 1.0}
    if not m:
        return d
    d["color"] = [round(c, 4) for c in m.diffuse_color[:3]]
    if "pf_facade" in m:                # floors and mullions the viewer draws itself (pf.viewer_facade)
        d["facade"] = {k: (list(v) if hasattr(v, "__len__") else float(v)) for k, v in m["pf_facade"].to_dict().items()}
    if "pf_panels" in m:                # glazed panels drawn from UVs (pf.viewer_panels)
        d["panels"] = {k: (list(v) if hasattr(v, "__len__") else float(v)) for k, v in m["pf_panels"].to_dict().items()}
    if "pf_wire" in m:                  # thin tubes kept at least a pixel wide (pf.viewer_wire)
        d["wire"] = round(float(m["pf_wire"]), 4)
    if "pf_rock" in m:                  # rock the page draws from the same numbers (pf.rock_mat)
        d["rock"] = {k: ([round(float(c), 4) for c in v] if hasattr(v, "__len__") else round(float(v), 4)) for k, v in m["pf_rock"].to_dict().items()}
    if "pf_show" in m:                  # a cycling light show at night (pf.viewer_show)
        s = m["pf_show"].to_dict()
        d["show"] = {"colors": [list(c) for c in s["colors"]], "step": float(s["step"]), "fade": float(s["fade"]), "strength": float(s["strength"])}
    nt = m.node_tree
    p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None) if nt else None
    if p:
        bc = p.inputs["Base Color"]
        if not bc.links:
            d["color"] = [round(c, 4) for c in bc.default_value[:3]]
        for key, nm, fb in (("rough", "Roughness", m.roughness), ("metal", "Metallic", m.metallic), ("alpha", "Alpha", 1.0)):
            if nm in p.inputs:
                d[key] = round(float(fb if p.inputs[nm].links else p.inputs[nm].default_value), 3)
        if "Emission Strength" in p.inputs and not p.inputs["Emission Strength"].links and not p.inputs["Emission Color"].links:
            s = float(p.inputs["Emission Strength"].default_value)
            d["emit"] = [round(c * s, 3) for c in p.inputs["Emission Color"].default_value[:3]]
    e = next((n for n in nt.nodes if n.type == "EMISSION"), None) if nt else None
    if e and not e.inputs["Color"].links and not e.inputs["Strength"].links:
        s = float(e.inputs["Strength"].default_value)
        d["emit"] = [round(c * min(s, 8.0), 3) for c in e.inputs["Color"].default_value[:3]]
        if not p:
            d["color"] = [0.02, 0.02, 0.02]
    if "pf_emit" in m:
        d["emit"] = [round(float(c), 3) for c in m["pf_emit"]]
    nm = (m.name + " " + obj_name).lower()
    d["kind"] = "water" if WET.intersection(re.split(r"[^a-z]+", nm)) and "shore" not in nm else \
        "grass" if any(k in nm for k in ("grass", "woodland", "farmland", "island")) else "glass" if "glass" in nm else "solid"
    return d


LAYERS = ("ground", "roads", "areas", "rails", "grass_hedges")      # what lies on the terrain


def refine(me, height, up, down, limit, passes=9, first=None):
    """Split the faces of a thinned layer where they leave the ground: merging flat neighbours and collapsing edges keep every remaining
    point at its height, but a face 200 m long runs straight through the hollows and humps between its points (the lawns of the
    National Mall lay up to 4 m above its paths). height(x, y) is the layer's true height; `up` and `down` the metres a face may lie
    above and below it. Only inside the fine terrain grid; at most `limit` new triangles, the worst places first: `first(x, y)`
    weighs the places (the ground under a path before the ground in a wood)."""
    import numpy as np
    g = pf.TERRAIN.get("fine") if pf.TERRAIN else None
    if not g or limit <= 0:
        return 0
    bx = (g["x0"], g["x0"] + (g["nx"] - 1) * g["step"], g["y0"], g["y0"] + (g["ny"] - 1) * g["step"])
    bm = bmesh.new()
    bm.from_mesh(me)
    if any(len(f.verts) > 3 for f in bm.faces):
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    n0 = len(bm.faces)

    def miss(x, y, z):                      # by how much a point lies outside its band
        ok = (x >= bx[0]) & (x <= bx[1]) & (y >= bx[2]) & (y <= bx[3])
        d = np.zeros(len(x))
        if ok.any():
            h = height(x[ok], y[ok])
            u, w = (up(x[ok], y[ok]) if callable(up) else up), (down(x[ok], y[ok]) if callable(down) else down)
            d[ok] = np.maximum(z[ok] - h - u, h - w - z[ok]) * (first(x[ok], y[ok]) if first else 1.0)
        return d

    for _ in range(passes):
        left = limit - (len(bm.faces) - n0)
        if left < 2:
            break
        bm.verts.index_update()
        bm.edges.index_update()
        bm.edges.ensure_lookup_table()
        co = np.array([v.co for v in bm.verts], float).reshape(-1, 3)
        ev = np.array([(e.verts[0].index, e.verts[1].index) for e in bm.edges], int).reshape(-1, 2)
        A, B = co[ev[:, 0]], co[ev[:, 1]]
        L = np.hypot(A[:, 0] - B[:, 0], A[:, 1] - B[:, 1])
        worst, at = np.zeros(len(ev)), np.full(len(ev), 0.5)
        k = np.where(L < 3.0, 0, np.clip(np.ceil(L / 4.0), 1, 32)).astype(int)
        for s in range(int(k.max()) if len(k) else 0):
            m = np.nonzero(k > s)[0]
            t = ((s + 1.0) / (k[m] + 1.0))[:, None]
            q = A[m] + t * (B[m] - A[m])
            d = miss(q[:, 0], q[:, 1], q[:, 2])
            b = d > worst[m]
            worst[m[b]], at[m[b]] = d[b], t[b, 0]
        fv = np.array([[v.index for v in f.verts] for f in bm.faces if len(f.verts) == 3], int).reshape(-1, 3)      # a hump inside a big face
        fe = np.array([[e.index for e in f.edges] for f in bm.faces if len(f.verts) == 3], int).reshape(-1, 3)
        long_ = fe[np.arange(len(fe)), L[fe].argmax(1)] if len(fe) else np.zeros(0, int)
        big = np.nonzero(L[long_] > 12.0)[0]
        for w in ((1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6)):
            q = sum(w[c] * co[fv[big, c]] for c in range(3)) if len(big) else np.zeros((0, 3))
            d = miss(q[:, 0], q[:, 1], q[:, 2])
            np.maximum.at(worst, long_[big], d)
        if pf.KEEP:                             # ground that was moved behind a quay wall is no longer on the grid: split, it would come out through the wall
            held = np.array([(round(x * 10), round(y * 10)) in pf.KEEP for x, y in co[:, :2].tolist()], bool)
            worst[held[ev].any(1)] = 0.0
        bad = np.nonzero(worst > 1e-4)[0]
        if not len(bad):
            break
        if len(bad) > left // 2:
            bad = bad[np.argsort(-worst[bad])[:left // 2]]
        edges = [bm.edges[i] for i in bad]
        r = bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=False, edge_percents={e: float(min(max(at[i], 0.15), 0.85)) for e, i in zip(edges, bad)})
        new = [v for v in r["geom_inner"] if isinstance(v, bmesh.types.BMVert)]
        z = height(np.array([v.co.x for v in new]), np.array([v.co.y for v in new]))
        for v, h in zip(new, z):
            v.co.z = float(h)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    gone = pf.drop_slivers(bm, 0.003)
    n = len(bm.faces) - n0
    if n or gone:
        bm.to_mesh(me)
        me.update()
    bm.free()
    return max(n, 0)


def simplify(me, o, uv=False):
    """Make a big mesh lighter for the page. Returns (mesh, temporary?). The landmark's own objects are never touched.
    1. planar dissolve: flat neighbours merge into larger faces, nothing visibly changes (web.simplify_deg, default 0.5, 0 = off;
       from web.simplify_min faces, default 60000). Streets, ground and grass are cut into tiny flat pieces by the terrain grid.
    2. collapse decimation down to web.mesh_tris_max triangles per object (default 100000, 0 = off); skipped for UV-mapped panels.
    3. on terrain, the ground and the layers lying on it are split again where they left it (refine; web.refine, default 0.12 m,
       0 = off; at most web.refine_max new triangles per object, default 60 % of mesh_tris_max).
    """
    if o in pf.LANDMARK:
        return me, False
    import numpy as np
    deg, nmin, tmax = float(cfg("web.simplify_deg", 0.5)), int(cfg("web.simplify_min", 60000)), int(cfg("web.mesh_tris_max", 100000))
    if len(me.polygons) < min(nmin, tmax or nmin):
        return me, False
    cur, tmp = me, False
    if deg > 0 and len(me.polygons) >= nmin:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(deg), verts=bm.verts, edges=bm.edges,
                                 delimit={"MATERIAL", "UV"} if uv else {"MATERIAL"})
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="FIXED", ngon_method="EAR_CLIP")
        pf.drop_slivers(bm, 0.003)
        cur = bpy.data.meshes.new("pf_tmp_web")
        bm.to_mesh(cur)
        bm.free()
        for m in me.materials:
            cur.materials.append(m)
        tmp = True
    n0 = len(cur.polygons)
    tol = float(cfg("web.refine", 0.12)) if pf.TERRAIN and o.name in LAYERS else 0.0
    if not uv and ((tmax > 0 and n0 > tmax) or (tol > 0 and tmp)):
        # each material alone, so a path on grass or a kerb on asphalt keeps its border; the ground drops a little (web.ground_drop,
        # 0.2 m) because collapsing loses the dips it has under streets and the coarser ground would poke through them
        ratio, out = min(1.0, tmax / n0) if tmax > 0 else 1.0, bmesh.new()
        spare = int(cfg("web.refine_max", 0.6 * (tmax or n0)))
        for mi in range(max(1, len(me.materials))):
            bm = bmesh.new()
            bm.from_mesh(cur)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != mi], context="FACES")
            part = bpy.data.meshes.new("pf_tmp_web")
            bm.to_mesh(part)
            bm.free()
            nm = me.materials[mi].name if mi < len(me.materials) and me.materials[mi] else ""
            lay = o.name in LAYERS and o.name != "ground" and bool(pf.TERRAIN) and not any(k in nm for k in ("kerb", "shrub"))      # kerbs and hedges stand up: laid flat they would vanish
            if lay and len(part.vertices):          # a layer lying on the ground (paver, grass, asphalt...): its usual height over the terrain
                hs = sorted(v.co.z - pf.gz(v.co.x, v.co.y) for v in part.vertices)
                med = hs[len(hs) // 2]
                soft = bool(me.materials[mi]) and any(k in me.materials[mi].name for k in ("grass", "woodland", "sand"))
                if soft:                                            # lawns, medians: never above the paving (a median lay 0.18 m up, over a plaza at 0.175)
                    med = min(med, float(cfg("web.lawn_max", 0.075)))
                if o.name == "areas" and not soft:                 # the page tests lawns as if they lay 0.4 m lower, so paving needs no lift; lifted 0.1 m it covered the
                    med += float(cfg("web.paved_lift", 0.0))       # lawns, aprons and steps that landmark.py lays a hand's breadth over the ground (Pisa's whole green)
            strips = o.name == "rails" or (o.name == "roads" and any(k in nm for k in ("paver", "kerb", "road_paint")))      # narrow strips, whose
            # edges a collapse pulls into diamonds and slivers: left whole while they are few
            strips = strips and len(part.polygons) <= int(cfg("web.strip_tris_max", 50000))
            if len(part.polygons) > 4000 and ratio < 1.0 and not strips:      # (the terrain cuts them into many more on hills: the triangle budget first)
                ob = bpy.data.objects.new("pf_tmp_web", part)
                bpy.context.scene.collection.objects.link(ob)
                md = ob.modifiers.new("d", "DECIMATE")
                md.decimate_type, md.ratio, md.use_collapse_triangulate = "COLLAPSE", ratio, True
                if o.name == "ground" and pf.KEEP:       # the steps behind quay walls stay as they are, or a merged one cuts through the wall
                    vg = ob.vertex_groups.new(name="free")
                    vg.add([v.index for v in part.vertices if (round(v.co.x * 10), round(v.co.y * 10)) not in pf.KEEP], 1.0, "REPLACE")
                    md.vertex_group = vg.name
                dec = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                bpy.context.scene.collection.objects.unlink(ob)
                bpy.data.objects.remove(ob)
                bpy.data.meshes.remove(part)
                part = dec
            if lay and len(part.vertices):       # collapse bends layers by centimetres to decimetres, so paths show through grass: lay every
                # vertex that sat on the ground back on its height over the terrain, the same for all layers
                co = np.empty(len(part.vertices) * 3)
                part.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3)
                x, y = co[:, 0], co[:, 1]
                g0 = pf.gz_arr(x, y)
                near = np.abs(co[:, 2] - g0 - med) < 0.3
                if o.name == "areas" or (o.name == "grass_hedges" and soft):      # lawns always lie on the terrain
                    near[:] = True
                z = g0 + med
                if o.name == "areas":             # on a slope two layers' triangles differ by decimetres: widen the gap
                    z += (-0.2 if soft else 0.35) * np.minimum(1.5, np.maximum(np.abs(pf.gz_arr(x + 2.5, y) - pf.gz_arr(x - 2.5, y)), np.abs(pf.gz_arr(x, y + 2.5) - pf.gz_arr(x, y - 2.5))) / 5.0)
                co[near, 2] = z[near]
                part.vertices.foreach_set("co", co.ravel())
                part.update()
                pf.log("web: %s %s: height over terrain %.3f m, %d of %d vertices laid back" % (o.name, nm or mi, med, int(near.sum()), len(part.vertices)))
            if tol > 0 and len(part.polygons):
                k = 0
                if o.name == "ground":              # may sag a little under what covers it, never rise; a river bed only has to stay under water
                    bed, low = (lambda x, y: pf.gz_arr(x, y, "bed")), (lambda x, y: pf.gz_arr(x, y, "low" if "low" in (pf.TERRAIN.get("fine") or {}) else "bed"))      # low: as deep as it was laid under streets and lawns
                    k = refine(part, low, lambda x, y: np.maximum(tol, pf.gz_arr(x, y, "z") - bed(x, y) - 0.4), lambda x, y: np.where(pf.gz_arr(x, y, "z") - bed(x, y) > 0.5, 1e9, 3 * tol), spare,
                               first=lambda x, y: np.where(bed(x, y) - low(x, y) > 0.02, 4.0, 1.0))
                elif lay and o.name != "rails":
                    def top(x, y):
                        h = pf.gz_arr(x, y)
                        if o.name == "areas":
                            sx, sy = pf.gz_arr(x + 2.5, y) - pf.gz_arr(x - 2.5, y), pf.gz_arr(x, y + 2.5) - pf.gz_arr(x, y - 2.5)
                            h = h + (-0.2 if soft else 0.35) * np.minimum(1.5, np.maximum(abs(sx), abs(sy)) / 5.0)
                        return h + med
                    k = refine(part, top, tol if soft else 0.4 * tol, tol, spare)      # paving stays under what the landmark lays on it
                spare -= k
                if k:
                    pf.log("web: %s %s: %d triangles added where the thinned faces had left the ground" % (o.name, nm, k))
            out.from_mesh(part)
            bpy.data.meshes.remove(part)
        if o.name == "ground":
            for v in out.verts:
                v.co.z -= float(cfg("web.ground_drop", 0.2))
        new = bpy.data.meshes.new("pf_tmp_web")
        out.to_mesh(new)
        out.free()
        for m in me.materials:
            new.materials.append(m)
        if tmp:
            bpy.data.meshes.remove(cur)
        cur, tmp = new, True
    cur.calc_loop_triangles()
    pf.log("web: %s: %d faces -> %d triangles" % (o.name, len(me.polygons), len(cur.loop_triangles)))
    return cur, tmp


def water_grid(extent, cell=4.0):
    """Water surface heights on a grid (NaN where no water; pools left out): layers lying on the water surface flicker against it."""
    import numpy as np
    o = bpy.data.objects.get("water")
    if not o or o.type != "MESH":
        return None
    n = int(2 * extent / cell) + 2
    G = np.full((n, n), np.nan)
    me = o.data
    me.calc_loop_triangles()
    mw = o.matrix_world
    for t in me.loop_triangles:
        if me.materials and t.material_index < len(me.materials) and me.materials[t.material_index] and me.materials[t.material_index].name == "pool":
            continue
        p = [mw @ me.vertices[i].co for i in t.vertices]
        x0, x1 = max(min(q.x for q in p), -extent), min(max(q.x for q in p), extent - 1)
        y0, y1 = max(min(q.y for q in p), -extent), min(max(q.y for q in p), extent - 1)
        if x1 < x0 or y1 < y0:
            continue
        i0, i1, j0, j1 = int((x0 + extent) / cell), int((x1 + extent) / cell), int((y0 + extent) / cell), int((y1 + extent) / cell)
        xs = (np.arange(i0, i1 + 1) + 0.5) * cell - extent
        ys = (np.arange(j0, j1 + 1) + 0.5) * cell - extent
        X, Y = np.meshgrid(xs, ys)
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = [(q.x, q.y, q.z) for q in p]
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-9:
            continue
        l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / d
        l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / d
        l3 = 1 - l1 - l2
        inside = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        Z = l1 * az + l2 * bz + l3 * cz
        sub = G[j0:j1 + 1, i0:i1 + 1]
        sub[inside] = Z[inside]
    return G, extent, cell


def moving(buf, dg):
    """The registered movers (pf.clock, pf.spin, pf.flag, pf.fall) for the page: their parameters, and for hands and
    spinning parts the triangles as modelled (hands pointing to 12), untouched by simplifying, rounding or baking."""
    rides = pf.rides()
    if not (pf.CLOCKS or pf.SPINS or pf.FLAGS or pf.FALLS or rides):
        return None

    def soups(o, origin, local=False):
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        mw = Matrix() if local else o.matrix_world
        nm = mw.to_3x3().inverted_safe().transposed()
        by = {}
        for t in me.loop_triangles:
            a = by.setdefault(t.material_index, array("f"))
            for vi, li in zip(t.vertices, t.loops):
                p = mw @ me.vertices[vi].co - origin
                n = (nm @ (me.corner_normals[li].vector if t.use_smooth else t.normal)).normalized()
                a.extend((p.x, p.y, p.z, n.x, n.y, n.z))
        out = []
        for mi, a in sorted(by.items()):
            out.append({"mat": mat_info(me.materials[mi] if mi < len(me.materials) else None, o.name), "off": len(buf), "n": len(a) // 6})
            buf.extend(a.tobytes())
        ev.to_mesh_clear()
        return out

    r3 = lambda v: [round(float(x), 4) for x in v]
    d = {"tz": cfg("timezone"), "lat": float(cfg("lat")), "lon": float(cfg("lon")), "clocks": [], "spins": [], "flags": [], "falls": []}
    if pf.CLOCKS:
        pf.place_tz()                                    # warn now when the zone is missing or unknown
    for c in pf.CLOCKS:
        d["clocks"].append({"c": r3(c["c"]), "n": r3(c["n"]), "up": r3(c["up"]), "step": c["step"],
                            "hands": [{"k": k, "name": o.name, "groups": soups(o, Vector((0, 0, 0)))} for k, o, _ in c["hands"]]})
    for s in pf.SPINS:
        d["spins"].append({"c": r3(s["c"]), "axis": r3(s["axis"]), "rpm": s["rpm"], "wind": s["wind"], "name": s["o"].name,
                           "groups": soups(s["o"], s["c"])})
    sent = {}
    for f in pf.FLAGS:
        img = None
        if f["path"] in sent:                 # a ring of the same flag carries its picture once: the number of the flag that has it
            img = sent[f["path"]]
        elif f["path"]:
            sent[f["path"]] = len(d["flags"])
            ext = os.path.splitext(f["path"])[1].lower().lstrip(".")
            with open(f["path"], "rb") as fh:
                raw = bare_image(fh.read())
            if len(raw) > 300000:
                pf.log("web: flag image %s is %d KB: make it smaller (600 px wide is plenty)" % (os.path.basename(f["path"]), len(raw) // 1000))
            img = "data:image/%s;base64,%s" % ("jpeg" if ext in ("jpg", "jpeg") else ext, base64.b64encode(raw).decode())
        d["flags"].append({"B": r3(f["B"]), "T": r3(f["T"]), "len": f["len"], "sag": f["sag"], "img": img, "colours": f["colours"]})
    for f in pf.FALLS:
        d["falls"].append({"points": [r3(p) for p in f["points"]], "width": f["width"], "name": f["name"]})
    if rides:
        models, seen = [], {}
        d["rides"] = []
        for r in rides:
            key = r["o"].data.name
            if key not in seen:                                          # one mesh, however many ride it: instanced
                seen[key] = len(models)
                models.append(soups(r["o"], Vector((0, 0, 0)), True))
            d["rides"].append({"m": seen[key], "path": r3([v for p in r["path"] for v in p]), "mode": r["mode"], "v": r["speed"], "s0": r["s0"],
                               "ramp": r["ramp"], "dwell": r["dwell"], "yaw": r["yaw"], "roll": r["roll"], "off": r["off"],
                               "rock": [list(q) for q in r["rock"]], "bob": list(r["bob"]), "water": r["water"], "summer": r["summer"]})
            if r["o"].get("pf_season"):
                d["rides"][-1]["season"] = str(r["o"]["pf_season"]).split(",")
        d["ride_models"] = models
        pf.log("web: moving: %d rider(s), %d model(s)" % (len(rides), len(models)))
    pf.log("web: moving: %d dial(s), %d spinning, %d flag(s), %d fall(s)" % tuple(len(d[k]) for k in ("clocks", "spins", "flags", "falls")))
    return d


def export(mp, B, trees, H, life=None):
    out = os.path.join(pf.PROJECT, "web", "data")
    os.makedirs(out, exist_ok=True)
    buf = bytearray()
    chunks = {}

    def put(name, floats, stride):
        a = array("f", floats)
        chunks[name] = {"off": len(buf), "n": len(a) // stride, "stride": stride}
        buf.extend(a.tobytes())

    bk = None
    try:
        import pf_bake                                  # Cycles light baked by `pf bake` (web/bake/): the baked city replaces its boxes and footprints
        bk = pf_bake.load(B)
    except Exception as e:
        pf.log("bake not used:", repr(e))
    far0, far_h = float(cfg("web.far_from_r", 2.0)) * mp.R, float(cfg("web.far_low_m", 12.0))
    thin = lambda i, p: far0 > 0 and p[3] < far_h and math.hypot(p[0], p[1]) > far0 and i % 3     # far low houses: keep one in three
    put("boxes", [x for i, p in enumerate(B.params) if not (bk and i in bk.skip_box) and not thin(i, p) for x in p], 17)
    pv = []
    from mathutils.geometry import tessellate_polygon
    for pi, (h, z0, wr, wg, wb, rr, rg, rb, glass, rnd, flat) in enumerate(B.polys):
        if bk and pi in bk.skip_poly:
            continue
        pts = [(flat[i], flat[i + 1]) for i in range(0, len(flat), 2)]
        n = len(pts)
        for i in range(n):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
            for x, y, z in ((x0, y0, z0), (x1, y1, z0), (x1, y1, z0 + h), (x0, y0, z0), (x1, y1, z0 + h), (x0, y0, z0 + h)):
                pv += [x, y, z, wr, wg, wb, 0.0, glass, rnd]
        for t in tessellate_polygon([[Vector((x, y, 0.0)) for x, y in pts]]):
            (x0, y0), (x1, y1), (x2, y2) = (pts[k] for k in t)
            if (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) < 0:
                t = t[::-1]
            for k in t:
                pv += [pts[k][0], pts[k][1], z0 + h, rr, rg, rb, 1.0, 0.0, rnd]
    pv += getattr(B, "extra", [])                       # domes and hall roofs, triangles as they are
    put("polys", pv, 9)
    put("trees", [v for t in trees for v in (t[0], t[1], t[3], t[4], t[5])], 5)
    # the page stands a tree on its own ground; one planted more than 0.3 m off it (on a rock top) also sends its height
    up = [v for i, t in enumerate(trees) if abs(t[2] - pf.gz(t[0], t[1])) > 0.3 for v in (i, t[2])]
    if up:
        put("trees_up", up, 2)
    put("lamps", [v for t in getattr(mp, "lamps", []) for v in (t[0], t[1], t[5])], 3)
    terr = None
    if pf.TERRAIN:                      # the dry ground field for the page: trees, lamps, cars and people stand on it
        terr = {"scale": pf.TERRAIN["scale"]}
        for k in ("fine", "coarse"):
            g = pf.TERRAIN.get(k)
            if g:
                put("terrain_" + k, [float(v) for v in g["dry"].ravel()], 1)
                terr[k] = {"x0": g["x0"], "y0": g["y0"], "step": g["step"], "nx": g["nx"], "ny": g["ny"], "chunk": "terrain_" + k}
        gg = pf.TERRAIN.get("coarse") or pf.TERRAIN.get("fine")
        import numpy as np
        terr["edge"] = float(np.median(np.concatenate([gg["z"][0], gg["z"][-1], gg["z"][:, 0], gg["z"][:, -1]]))) * pf.TERRAIN["scale"]
    wgrid = water_grid(1.2 * mp.R) if float(cfg("web.water_lift", 0.3)) > 0 else None
    dg = bpy.context.evaluated_depsgraph_get()
    meshes = []
    movers = set(pf.moving_objects())
    for o in list(bpy.context.scene.objects):
        if o.type != "MESH" or (o.name in SKIP and not (o.name == "ground" and pf.TERRAIN)) or o.name.startswith(("ll", "life_", "pf_tmp")) or not o.visible_get() or o in movers:
            continue
        panelled = lambda m: bool(m) and "pf_panels" in m
        baked = bool(bk) and o.name in bk.skip_mesh     # baked: pf_bake.attach writes it with its light, except panelled
        if baked and not any(panelled(m) for m in o.data.materials):      # groups, which need their UVs and come here
            continue
        if any(md.type == "NODES" for md in o.modifiers):
            continue
        me = o.evaluated_get(dg).to_mesh()
        me, tmp = simplify(me, o, uv=bool(me.uv_layers.active and any(panelled(m) for m in me.materials)))
        me.calc_loop_triangles()
        if not me.loop_triangles:
            if tmp:
                bpy.data.meshes.remove(me)
            continue
        import numpy as np
        mw = o.matrix_world
        nm = mw.to_3x3().inverted_safe().transposed()
        q = 0 if o in pf.LANDMARK else int(cfg("web.quant", 64))
        wlift = float(cfg("web.water_lift", 0.3)) if wgrid and o.name not in ("water", "shore", "ground", "sea", "bridges", "deck_ways") and o not in pf.LANDMARK else 0.0
        wext = wgrid[1] if wgrid else 0.0
        if wlift and o.name not in LAYERS + ("islands",):      # only a flat layer can flicker on the water: lifting the low points of a
            zs = [(o.matrix_world @ v.co).z for v in me.vertices]      # boat, a jetty or a post stretched its hull and left its keel hanging
            if zs and max(zs) - min(zs) > 0.5:
                wlift = 0.0
        lift = {"asphalt": float(cfg("web.deck_lift", 0.04)), "road_paint": 0.06, "paver": 2 * float(cfg("web.deck_lift", 0.04))} if o.name in ("bridges", "deck_ways") else None     # deck surfaces over the concrete: no flicker
        uvd = me.uv_layers.active.data if me.uv_layers.active else None
        want = {i for i, m in enumerate(me.materials) if panelled(m)} if uvd else set()
        T, V, L_ = len(me.loop_triangles), len(me.vertices), len(me.loops)
        vco = np.empty(V * 3, np.float32); me.vertices.foreach_get("co", vco); vco = vco.reshape(V, 3)
        mw_m = np.array(mw.to_3x3(), dtype=np.float32); mw_t = np.array(mw.translation, dtype=np.float32)
        wco = vco @ mw_m.T + mw_t
        tv = np.empty(T * 3, np.int32); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(T, 3)
        tl = np.empty(T * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(T, 3)
        tmi = np.empty(T, np.int32); me.loop_triangles.foreach_get("material_index", tmi)
        tsm = np.empty(T, np.bool_); me.loop_triangles.foreach_get("use_smooth", tsm)
        tnrm = np.empty(T * 3, np.float32); me.loop_triangles.foreach_get("normal", tnrm); tnrm = tnrm.reshape(T, 3)
        cnrm = np.empty(L_ * 3, np.float32); me.corner_normals.foreach_get("vector", cnrm); cnrm = cnrm.reshape(L_, 3)
        p = wco[tv]
        nrm = np.where(tsm[:, None, None], cnrm[tl], tnrm[:, None, :])
        wnrm = nrm @ np.array(nm, dtype=np.float32).T
        lens = np.linalg.norm(wnrm, axis=-1, keepdims=True)
        wnrm = np.where(lens > 1e-12, wnrm / np.maximum(lens, 1e-12), 0.0)
        if pf.TERRAIN and o.name in LAYERS and o.name != "ground" and o not in pf.LANDMARK:      # what lies on the ground is lit by the ground's slope: a face
            flat = [i for i, m in enumerate(me.materials) if m and not any(k in m.name for k in ("kerb", "shrub"))]      # 15 m long and 10 cm wide has a slope of its own, and showed black on the lawn
            t = np.isin(tmi, flat)
            x, y, z = (p[t][..., k].ravel().astype(float) for k in range(3))
            if len(x):
                n = np.stack([pf.gz_arr(x - 2.5, y) - pf.gz_arr(x + 2.5, y), pf.gz_arr(x, y - 2.5) - pf.gz_arr(x, y + 2.5), np.full(len(x), 5.0)], 1)
                n /= np.linalg.norm(n, axis=1, keepdims=True)
                near = np.abs(z - pf.gz_arr(x, y)) < 1.0
                w = wnrm[t].reshape(-1, 3)
                w[near] = n[near]
                wnrm[t] = w.reshape(-1, 3, 3)
                q3 = p[t]                    # and none of them lies on its face: seen from behind it would be lit from below
                down = ((q3[:, 1, 0] - q3[:, 0, 0]) * (q3[:, 2, 1] - q3[:, 0, 1]) - (q3[:, 2, 0] - q3[:, 0, 0]) * (q3[:, 1, 1] - q3[:, 0, 1]) < 0) & near.reshape(-1, 3).all(1)
                at = np.nonzero(t)[0][down]
                p[at] = p[at][:, [0, 2, 1]]
                wnrm[at] = wnrm[at][:, [0, 2, 1]]
        if wlift:
            in_w = (p[..., 0] < wext) & (p[..., 0] > -wext) & (p[..., 1] < wext) & (p[..., 1] > -wext)
            if in_w.any():
                ix = ((p[..., 0][in_w] + wext) / wgrid[2]).astype(np.int32)
                iy = ((p[..., 1][in_w] + wext) / wgrid[2]).astype(np.int32)
                wz = wgrid[0][iy, ix]
                pz = p[..., 2][in_w]
                fix = (wz == wz) & (wz - 0.15 < pz) & (pz < wz + wlift)        # NaN-safe: lying on the water surface
                if fix.any():
                    pz[fix] = wz[fix] + wlift
                    p[..., 2][in_w] = pz
        uv_arr = None
        if want:
            uv_arr = np.empty(L_ * 2, np.float32); uvd.foreach_get("uv", uv_arr); uv_arr = uv_arr.reshape(L_, 2)
        groups = []
        for mi in sorted(np.unique(tmi).tolist()):
            if baked and mi not in want:
                continue
            m = me.materials[mi] if mi < len(me.materials) else None
            sel = tmi == mi
            ps = p[sel]
            ns = wnrm[sel]
            if lift:
                dz = lift.get(m.name if m else "", 0.0)
                if dz:
                    ps = ps.copy(); ps[..., 2] += dz
            if q:                       # fewer distinct bits: the same page compresses much better (1.5 cm, 1/128)
                ps = ps.copy()
                ps[..., 0] = np.rint(ps[..., 0] * q) / q
                ps[..., 1] = np.rint(ps[..., 1] * q) / q
                ps[..., 2] = np.rint(ps[..., 2] * 256.0) / 256.0
                ns = np.rint(ns * 128.0) / 128.0
            inter = np.empty((ps.shape[0], 3, 6), dtype=np.float32)
            inter[..., :3] = ps
            inter[..., 3:] = ns
            groups.append({"mat": mat_info(m, o.name), "off": len(buf), "n": inter.size // 6})
            if groups[-1]["mat"]["kind"] == "water":
                groups[-1]["zs"] = inter[..., 2].ravel()[::9].tolist()        # sampled heights, only to place the ground disc; dropped before the JSON
            buf.extend(inter.tobytes())
            if mi in want:
                groups[-1]["uv"] = len(buf)
                buf.extend(uv_arr[tl[sel]].astype(np.float32, copy=False).tobytes())
        meshes.append({"name": o.name, "groups": groups})
        if o.get("pf_season"):          # stands only in these seasons (a toboggan run, a rink, a beach bar): pf.only_in
            meshes[-1]["season"] = [s.strip() for s in str(o["pf_season"]).split(",")]
        if tmp:
            bpy.data.meshes.remove(me)
        o.evaluated_get(dg).to_mesh_clear()
    lf = None
    if life:
        lf = life.export()

        def blob(a):
            off = len(buf)
            buf.extend(a.tobytes())
            return {"off": off, "n": len(a) // 9}

        for p in lf["protos"]:
            p["soup"] = blob(p["soup"])
        lf["people"] = [[blob(a) for a in poses] for poses in lf["people"]]
        if lf["heli"]:
            lf["heli"]["soups"] = [blob(a) for a in lf["heli"]["soups"]]
        for k in ("cars", "parked", "walkers", "trains"):
            lf[k] = [round(float(v), 3) for v in lf[k]]
    if terr:        # the page's far ground disc lies at edge - 0.6 m under the terrain mesh: it must not hide a river or canal that lies lower
        wz = sorted(z for m in meshes for g in m["groups"] if g["mat"].get("kind") == "water" and g["mat"]["name"] != "pool" for z in g.get("zs", []))
        if wz:
            lo = wz[int(len(wz) * 0.02)]
            if terr["edge"] - 0.6 > lo - 0.3:
                pf.log("web: ground disc lowered from %.1f to %.1f m so the water at %.1f m shows" % (terr["edge"] - 0.6, lo - 0.3, lo))
                terr["edge"] = lo + 0.3
    if terr and getattr(pf, "RELIEF_FLOOR", None) is not None:      # under the lowest valley of the far relief
        terr["edge"] = min(terr["edge"], pf.RELIEF_FLOOR)
    pose = cam.photo_pose()
    meta = {"name": cfg("name"), "radius": mp.R, "far": mp.FR, "height": H, "floor": cfg("region.floor_m", 3.2),
            "attribution": "Map data (c) OpenStreetMap contributors", "credit": " · ".join(c for c in (cfg("web.credit"), getattr(mp, "heights_credit", None), relief_credit()) if c) or None, "links": cfg("web.links") or None, "water": cfg("web.water") or None, "windows": cfg("web.windows") or None, "views": cam.views(mp, H),
            "weather": str(cfg("look.weather", "fair")).lower(), "photo": {"from": list(pose[0]), "bearing": pose[1], "lens": pose[2]} if pose else None,
            "sun": {"elevation": cfg("time.day.sun_elevation"), "bearing": cfg("time.day.sun_bearing"),
                    "sunset_bearing": cfg("time.sunset.sun_bearing")},
            "sea": cfg("region.sea"), "foam": {"sea": city.foam_level("sea", "")}, "ground": cfg("region.ground", None), "chunks": chunks, "meshes": meshes,
            "tree_kinds": ["broad", "round", "tall", "palm", "conifer", "cypress", "pine"], "life": lf, "terrain": terr,
            "dio_trees": cfg("web.diorama_trees") or None,
            "flood": cfg("web.floodlights") or None, "moon": float(cfg("web.moon", 0) or 0),
            "rock": cfg("web.rock") or None,
            "relief": pf_relief.page(mp.R),               # two baked textures over the far ground (viewer/build.py puts the files in)
            "ice": cfg("region.ice") or None, "ice_drift": cfg("region.ice_drift") or None,
            "season_menu": season_menu(),
            "seasons": cfg("region.seasons") or None,     # months with snow, turning leaves, blossom: the page opens in today's season
            "timezone": cfg("timezone") or None,
            "smoke_from": [[round(float(v), 2) for v in q] for q in (cfg("life.smoke_from") or [])],      # tops of real chimneys
            "ambient": {"balloon": bool(cfg("life.balloon", False)), "birds": bool(cfg("life.birds", True)),
                        "smoke": bool(cfg("life.smoke", abs(float(cfg("lat", 0) or 0)) >= 35.0))},      # chimney smoke: not in hot countries
            "far_mosaic": cfg("web.far_mosaic", True),
            "facades": cfg("region.facade_styles") or None,      # shares of window layouts on ordinary buildings (viewer: buildCity)
            "balance": cfg("web.balance") or None,
            "tree_full_r": cfg("web.tree_full_r", None),
            "masonry": cfg("web.masonry") or None, "masonry_size": cfg("web.masonry_size") or None, "patterns": {**pf.PATTERNS, **(cfg("web.patterns") or {})} or None,
            "forest_ground": cfg("web.forest_ground", False),
            "glows": pf.GLOWS or None,
            "night_people": cfg("life.night_people", None),
            "fountain": {"hours": cfg("life.fountain_hours"), "tz": cfg("timezone"), "lat": float(cfg("lat")), "lon": float(cfg("lon"))} if cfg("life.fountain_hours") else None,
            "jets": [[round(float(v), 2) for v in (x, y, z, h, ph, 1.0 if burst else 0.0)] for _, x, y, z, h, ph, burst in pf.JETS]}
    if getattr(mp, "deck_lamp_z", None):      # lamps on a modelled deck: {index: deck height}
        meta["lamp_z"] = {str(i): round(z, 2) for i, z in mp.deck_lamp_z.items()}
    meta["moving"] = moving(buf, dg)
    if pf.SPARKLES or pf.BEACONS:
        pf.place_tz()                                    # warn now when the zone is missing or unknown
        meta["timed_lights"] = {"tz": cfg("timezone"), "lat": float(cfg("lat")), "lon": float(cfg("lon")),
                                "sparkles": pf.SPARKLES, "beacons": pf.BEACONS}
        pf.log("web: timed lights: %d bulbs, %d beacon(s)" % (sum(len(s["points"]) // 3 for s in pf.SPARKLES), len(pf.BEACONS)))
    if bk:
        pf_bake.attach(bk, buf, meta, mat_info)
    for m in meshes:
        for g in m["groups"]:
            g.pop("zs", None)
    json.dump(meta, open(os.path.join(out, "scene.json"), "w"), separators=(",", ":"))
    with gzip.open(os.path.join(out, "scene.bin.gz"), "wb", 6) as f:
        f.write(bytes(buf))
    pf.log("EXPORTED web data: %d boxes, %d footprint vertices, %d trees, %d meshes, %.1f MB raw, %.1f MB gz" % (
        len(B.params), len(pv) // 9, len(trees), len(meshes), len(buf) / 1e6, os.path.getsize(os.path.join(out, "scene.bin.gz")) / 1e6))
