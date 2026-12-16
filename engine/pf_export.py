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
import bpy, bmesh, gzip, json, math, os, struct
from array import array
from mathutils import Vector
import pf_core as pf
import pf_cam as cam
from pf_core import cfg

SKIP = ("city", "trees", "street_lamps", "haze", "clouds_high", "clouds_low", "ground", "sun", "cam")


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
    d["kind"] = "water" if any(k in nm for k in ("water", "sea", "pool", "lake")) and "shore" not in nm else \
        "grass" if any(k in nm for k in ("grass", "woodland", "farmland", "island")) else "glass" if "glass" in nm else "solid"
    return d


def simplify(me, o, uv=False):
    """Make a big mesh lighter for the page. Returns (mesh, temporary?). The landmark's own objects are never touched.
    1. planar dissolve: flat neighbours merge into larger faces, nothing visibly changes (web.simplify_deg, default 0.5, 0 = off;
       from web.simplify_min faces, default 60000). Streets, ground and grass are cut into tiny flat pieces by the terrain grid.
    2. collapse decimation down to web.mesh_tris_max triangles per object (default 100000, 0 = off); skipped for UV-mapped panels.
    """
    if o in pf.LANDMARK:
        return me, False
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
        cur = bpy.data.meshes.new("pf_tmp_web")
        bm.to_mesh(cur)
        bm.free()
        for m in me.materials:
            cur.materials.append(m)
        tmp = True
    n0 = len(cur.polygons)
    if tmax > 0 and n0 > tmax and not uv:
        # each material alone, so a path on grass or a kerb on asphalt keeps its border; the ground drops a little (web.ground_drop,
        # 0.2 m) because collapsing loses the dips it has under streets and the coarser ground would poke through them
        ratio, out = tmax / n0, bmesh.new()
        for mi in range(max(1, len(me.materials))):
            bm = bmesh.new()
            bm.from_mesh(cur)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != mi], context="FACES")
            part = bpy.data.meshes.new("pf_tmp_web")
            bm.to_mesh(part)
            bm.free()
            lay = o.name in ("roads", "areas", "rails", "grass_hedges") and bool(pf.TERRAIN)
            if lay and len(part.vertices):          # a layer lying on the ground (paver, grass, asphalt...): its usual height over the terrain
                hs = sorted(v.co.z - pf.gz(v.co.x, v.co.y) for v in part.vertices)
                med = hs[len(hs) // 2]
                soft = bool(me.materials[mi]) and any(k in me.materials[mi].name for k in ("grass", "woodland", "sand"))
                if soft and "shrub" not in me.materials[mi].name:   # lawns, medians: never above the paving (a median lay 0.18 m up, over a plaza at 0.175)
                    med = min(med, float(cfg("web.lawn_max", 0.075)))
                if o.name == "areas":                              # paths and plazas sit at the grass's height in the map: paved up, grass down, so grass never shows through paving
                    med += 0.0 if soft else float(cfg("web.paved_lift", 0.10))
            if len(part.polygons) > 4000:
                ob = bpy.data.objects.new("pf_tmp_web", part)
                bpy.context.scene.collection.objects.link(ob)
                md = ob.modifiers.new("d", "DECIMATE")
                md.decimate_type, md.ratio, md.use_collapse_triangulate = "COLLAPSE", ratio, True
                dec = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                bpy.context.scene.collection.objects.unlink(ob)
                bpy.data.objects.remove(ob)
                bpy.data.meshes.remove(part)
                part = dec
                if lay:                              # collapse bends layers by centimetres to decimetres, so paths show through grass: lay every
                    nfix = 0                         # vertex that sat on the ground back on its height over the terrain, the same for all layers
                    for v in part.vertices:
                        g0 = pf.gz(v.co.x, v.co.y)
                        if abs(v.co.z - g0 - med) < 0.3 or (o.name == "areas" or (o.name == "grass_hedges" and soft)) and "shrub" not in me.materials[mi].name:      # lawns always lie on the terrain
                            sl = 0.0
                            if o.name == "areas":     # on a slope two layers' triangles differ by decimetres: widen the gap
                                sl = min(1.5, max(abs(pf.gz(v.co.x + 2.5, v.co.y) - pf.gz(v.co.x - 2.5, v.co.y)), abs(pf.gz(v.co.x, v.co.y + 2.5) - pf.gz(v.co.x, v.co.y - 2.5))) / 5.0)
                            v.co.z = g0 + med + (-0.2 * sl if soft else 0.35 * sl)
                            nfix += 1
                    pf.log("web: %s %s: height over terrain %.3f m, %d of %d vertices laid back" % (o.name, me.materials[mi].name if mi < len(me.materials) and me.materials[mi] else mi, med, nfix, len(part.vertices)))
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
    put("polys", pv, 9)
    put("trees", [v for t in trees for v in (t[0], t[1], t[3], t[4], t[5])], 5)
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
    for o in list(bpy.context.scene.objects):
        if o.type != "MESH" or (o.name in SKIP and not (o.name == "ground" and pf.TERRAIN)) or o.name.startswith(("ll", "life_", "pf_tmp")) or not o.visible_get():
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
        wlift = float(cfg("web.water_lift", 0.3)) if wgrid and o.name not in ("water", "shore", "ground", "sea", "bridges") and o not in pf.LANDMARK else 0.0
        wext = wgrid[1] if wgrid else 0.0
        lift = {"asphalt": float(cfg("web.deck_lift", 0.04)), "road_paint": 0.06, "paver": 2 * float(cfg("web.deck_lift", 0.04))} if o.name == "bridges" else None     # deck surfaces over the concrete: no flicker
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
    pose = cam.photo_pose()
    meta = {"name": cfg("name"), "radius": mp.R, "far": mp.FR, "height": H, "floor": cfg("region.floor_m", 3.2),
            "attribution": "Map data (c) OpenStreetMap contributors", "credit": " · ".join(c for c in (cfg("web.credit"), getattr(mp, "heights_credit", None)) if c) or None, "links": cfg("web.links") or None, "water": cfg("web.water") or None, "views": cam.views(mp, H),
            "weather": str(cfg("look.weather", "fair")).lower(), "photo": {"from": list(pose[0]), "bearing": pose[1], "lens": pose[2]} if pose else None,
            "sun": {"elevation": cfg("time.day.sun_elevation"), "bearing": cfg("time.day.sun_bearing"),
                    "sunset_bearing": cfg("time.sunset.sun_bearing")},
            "sea": cfg("region.sea"), "ground": cfg("region.ground", None), "chunks": chunks, "meshes": meshes,
            "tree_kinds": ["broad", "round", "tall", "palm", "conifer"], "life": lf, "terrain": terr,
            "dio_trees": cfg("web.diorama_trees") or None,
            "flood": cfg("web.floodlights") or None,
            "rock": cfg("web.rock") or None,
            "far_mosaic": cfg("web.far_mosaic", True),
            "tree_full_r": cfg("web.tree_full_r", None),
            "masonry": cfg("web.masonry") or None,
            "forest_ground": cfg("web.forest_ground", False),
            "jets": [[round(float(v), 2) for v in (x, y, z, h, ph, 1.0 if burst else 0.0)] for _, x, y, z, h, ph, burst in pf.JETS]}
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
