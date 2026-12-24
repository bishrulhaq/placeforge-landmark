"""The country beyond the detailed ground (tools/relief.py made its data: pf relief P): hills and mountains out to about 28 km."""
import os
import bpy
import numpy as np
import pf_core as pf

FILES = ("relief.npz", "relief_colour.jpg", "relief_normal.jpg")


def ready():
    return bool(pf.TERRAIN) and pf.cfg("relief") is not False and all(os.path.exists(os.path.join(pf.PROJECT, "map", f)) for f in FILES)


def page(radius):
    """What the page needs to drape the textures (web meta; viewer/build.py puts the files in)."""
    if not ready():
        return None
    d = np.load(os.path.join(pf.PROJECT, "map", FILES[0]))
    return {"colour": "map/" + FILES[1], "normal": "map/" + FILES[2], "half": float(d["half"]), "warp": float(d["warp"]),
            "from": float(pf.cfg("relief.from_m", radius * 1.35)), "to": float(pf.cfg("relief.to_m", radius * 1.7))}


def _material(half, warp):
    """The same drape for Blender: the colour texture through the warp, its slopes as they are in the net."""
    m = bpy.data.materials.new("ground_relief")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Roughness"].default_value = 0.95
    m.diffuse_color = (0.07, 0.11, 0.045, 1)
    geo, sep, com, tex = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeCombineXYZ"), N.new("ShaderNodeTexImage")
    L.new(geo.outputs["Position"], sep.inputs[0])

    def math_(op, a, b):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            elif v is not None:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    for k in ("X", "Y"):
        a = math_("DIVIDE", sep.outputs[k], half)
        den = math_("ADD", math_("MULTIPLY", math_("ABSOLUTE", a, None), warp), 1.0)
        L.new(math_("ADD", math_("DIVIDE", math_("MULTIPLY", a, 0.5 * (1 + warp)), den), 0.5), com.inputs[k])
    tex.image = bpy.data.images.load(os.path.join(pf.PROJECT, "map", FILES[1]), check_existing=True)
    tex.extension = "EXTEND"
    L.new(com.outputs[0], tex.inputs["Vector"])
    L.new(tex.outputs["Color"], bs.inputs["Base Color"])
    return m


def build():
    if not ready():
        return None
    d = np.load(os.path.join(pf.PROJECT, "map", FILES[0]))
    V, F, floor, rout = d["v"], d["f"], float(d["floor"]), float(d["rout"])
    pf.RELIEF_FLOOR = floor - 3.0
    g = bpy.data.objects.get("ground")
    if g:                                            # the engine's flat sheet past its grid lies at the border's middle height: it goes under
        T = pf.TERRAIN["coarse"]
        ex = max(-T["x0"], -T["y0"]) + 1
        me = g.data
        far = {v.index for v in me.vertices if max(abs(v.co.x), abs(v.co.y)) > ex}
        for i in {i for p in me.polygons if any(j in far for j in p.vertices) for i in p.vertices}:
            me.vertices[i].co.z = floor - 6.0
        me.update()
    # skirts: the edge towards the engine's ground hangs down 22 m, so no slit shows
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    _, idx, cnt = np.unique(e[:, 0].astype(np.int64) * len(V) + e[:, 1], return_index=True, return_counts=True)
    idx = idx[cnt == 1]
    idx = idx[np.hypot(V[e[idx, 0], 0], V[e[idx, 0], 1]) < rout - 200]
    low = V.copy()
    low[:, 2] -= 22.0
    V2 = np.vstack([V, low])
    faces = F.tolist() + [[int(a), int(b), int(b) + len(V), int(a) + len(V)] for a, b in e[idx]]
    used = np.unique(np.concatenate([np.asarray(q) for q in faces]))
    at = np.full(len(V2), -1)
    at[used] = np.arange(len(used))
    me = bpy.data.meshes.new("far_relief")
    me.from_pydata(V2[used].tolist(), [], [[int(at[i]) for i in q] for q in faces])
    me.materials.append(_material(float(d["half"]), float(d["warp"])))
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    me.update()
    o = bpy.data.objects.new("far_relief", me)
    o["pf_ground"] = True                            # country, not a building: left out of the house checks
    pf.link_obj(o)
    pf.log("relief: %d faces out to %.0f km, %.0f to %.0f m over the pin" % (len(faces), rout / 1000, V[:, 2].min(), V[:, 2].max()))
    return o
