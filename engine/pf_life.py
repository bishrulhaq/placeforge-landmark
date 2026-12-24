"""placeforge engine, life: traffic on the real streets, parked cars, people walking, trains on the running lines,
a helicopter circling the landmark.

Recognisable things are never hand-built boxes: they are downloaded models (assets/assets.json, fetched by
`pf assets`). No model file, no object: the scene stays empty of that kind rather than showing a placeholder.

Every mover's place is a pure function of film time, so frames can render in any order on any machine, and the
Three.js viewer replays exactly the same motion (export() hands it the same lanes, speeds and offsets):
    vehicles keep to their side of the road (region.drive), one speed per lane, looping along the street;
    walkers slide along footways and pavements while their mesh steps through poses baked from the walk action;
    the helicopter flies a banked circle nose first (pf_core.heli_orbit), main and tail rotor each turning about its own hub.
"""
import bpy, bmesh, colorsys, json, math, os, random
from array import array
from mathutils import Vector, Matrix
import pf_core as pf
import pf_city as city
from pf_core import cfg

POSES = 6
# where each boat model's painted waterline lies above its keel, as a share of its length (read off the models: the top of the
# blue boot stripe over the red bottom). "tourboat" is built by the engine with the waterline at 0.8 of 32 m.
WATERLINE = {"ferry.glb": 0.0554, "cargo-ship.glb": 0.060, "tugboat.glb": 0.160, "tourboat": 0.8 / 32.0}
# paint jobs for cars: (hue shift, saturation x, value x). Neutral parts (bumpers, glass, lamps) barely move.
PAINTS = [(0.0, 1.0, 1.0), (0.0, 0.06, 1.45), (0.0, 0.08, 0.32), (0.0, 0.05, 0.85), (0.42, 0.9, 0.75), (0.58, 1.0, 0.9), (0.80, 0.7, 0.6)]
_NOT_BODY = ("glass", "window", "light", "lamp", "tire", "tyre", "wheel", "rim", "hub", "trim", "black", "grey", "gray", "display")


def load_model(path, name, coll, yaw=90.0, length=None, height=None, action=None, frame=None, only=None, skip=None):
    """Import a GLB as one mesh object in the engine's convention: +X forward, +Z up, metres, origin on the ground
    under the whole model's middle. action / frame pose a rigged model before it is flattened. only / skip pick
    parts by name (a rotor apart from its body); the whole model still sets scale and origin, so parts line up."""
    before = set(bpy.data.objects)
    acts_before = set(bpy.data.actions)
    try:
        bpy.ops.import_scene.gltf(filepath=path)
    except Exception as e:
        pf.log("model import failed:", os.path.basename(path), e)
        return None
    new = [o for o in bpy.data.objects if o not in before]
    if action:
        for o in new:
            if o.type == "ARMATURE":
                act = next((a for a in bpy.data.actions if a not in acts_before and action.lower() in a.name.lower()), None)       # this model's own clip
                if act:
                    if not o.animation_data:
                        o.animation_data_create()
                    o.animation_data.action = act
                    if (frame or 1) <= 1:
                        pf.log("pose clip:", os.path.basename(path), act.name.split("|")[-1])
                    try:
                        o.animation_data.action_slot = act.slots[0]
                    except Exception:
                        pass
        bpy.context.scene.frame_set(int(frame or 1))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    parts, mats = [], []
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in new:
        nm = o.name.lower()
        if o.type != "MESH" or nm.startswith("icosphere"):      # the importer's bone-shape helper
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(o.matrix_world)
        for v in me.vertices:
            lo, hi = Vector(map(min, lo, v.co)), Vector(map(max, hi, v.co))
        if (only and not any(k in nm for k in only)) or (skip and any(k in nm for k in skip)):
            bpy.data.meshes.remove(me)
            continue
        idx = []
        for m in me.materials:
            if m not in mats:
                mats.append(m)
            idx.append(mats.index(m))
        parts.append((me, [idx[p.material_index] if idx else 0 for p in me.polygons]))
    if not parts:
        for o in new:
            bpy.data.objects.remove(o, do_unlink=True)
        return None
    bm = bmesh.new()
    for me, _ in parts:
        bm.from_mesh(me)
    out = bpy.data.meshes.new(name)
    bm.to_mesh(out)
    bm.free()
    k = 0
    for me, mi in parts:
        for i in mi:
            out.polygons[k].material_index = i
            k += 1
    size = hi - lo
    sc = height / max(size.z, 1e-6) if height else (length / max(size.x, size.y, 1e-6) if length else 1.0)
    ctr = (lo + hi) / 2
    out.transform(Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(sc, 4) @ Matrix.Translation((-ctr.x, -ctr.y, -lo.z)))
    for m in mats:
        out.materials.append(m)
    for me, _ in parts:
        bpy.data.meshes.remove(me)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    ob = bpy.data.objects.new(name, out)
    coll.objects.link(ob)
    return ob


# ---------------------------------------------------------------- colour: paint jobs, and colours for the viewer
def _principled(m):
    return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.node_tree else None


def _hsv(c, hsv):
    h, s, v = colorsys.rgb_to_hsv(*[max(0.0, min(1.0, x)) for x in c[:3]])
    return colorsys.hsv_to_rgb((h + hsv[0]) % 1.0, min(1.0, s * hsv[1]), min(1.0, v * hsv[2]))


def body_slots(me):
    """Which material slots are the paintwork: a textured '*body*' material, else the largest coloured one."""
    area = {}
    for p in me.polygons:
        area[p.material_index] = area.get(p.material_index, 0.0) + p.area
    best = None
    for i, m in enumerate(me.materials):
        pr = _principled(m)
        if not pr:
            continue
        nm = m.name.lower()
        bc = pr.inputs["Base Color"]
        if bc.links and "body" in nm:
            return [i]
        if bc.links or any(k in nm for k in _NOT_BODY):
            continue
        h, s, v = colorsys.rgb_to_hsv(*bc.default_value[:3])
        if s > 0.18 and v > 0.08 and (best is None or area.get(i, 0) > best[0]):
            best = (area.get(i, 0), i)
    return [best[1]] if best else []


_PAINTED = {}


def painted(m, hsv):
    """A copy of a material with its colour shifted (hue), drained (saturation) or darkened (value)."""
    key = (m.name, hsv)
    if key in _PAINTED:
        return _PAINTED[key]
    c = m.copy()
    pr = _principled(c)
    bc = pr.inputs["Base Color"]
    if bc.links:
        src = bc.links[0].from_socket
        n = c.node_tree.nodes.new("ShaderNodeHueSaturation")
        n.inputs["Hue"].default_value = (0.5 + hsv[0]) % 1.0
        n.inputs["Saturation"].default_value = hsv[1]
        n.inputs["Value"].default_value = hsv[2]
        c.node_tree.links.new(src, n.inputs["Color"])
        c.node_tree.links.new(n.outputs[0], bc)
        c["pf_hsv"] = list(hsv)
    else:
        bc.default_value = (*_hsv(bc.default_value, hsv), 1.0)
    _PAINTED[key] = c
    return c


def paint_variants(me, rng, n):
    """The same car in several colours (mesh copies sharing everything but the paint material)."""
    slots = body_slots(me)
    out = [me]
    if not slots:
        return out
    for hsv in rng.sample(PAINTS[1:], min(n - 1, len(PAINTS) - 1)):
        c = me.copy()
        for i in slots:
            c.materials[i] = painted(me.materials[i], hsv)
        out.append(c)
    return out


_IMG = {}


def _texel(img, u, v):
    import numpy as np
    if img.name not in _IMG:
        w, h = img.size
        a = np.empty(w * h * 4, dtype=np.float32)
        try:
            img.pixels.foreach_get(a)
            _IMG[img.name] = (a.reshape(h, w, 4), w, h)
        except Exception:
            _IMG[img.name] = (None, 0, 0)
    a, w, h = _IMG[img.name]
    if a is None or not w:
        return (0.5, 0.5, 0.5)
    px = a[int((v % 1.0) * (h - 1)), int((u % 1.0) * (w - 1))]
    return (float(px[0]), float(px[1]), float(px[2]))


def soup(me, target):
    """A mesh as triangles for the web viewer: position 3, normal 3, colour 3 per vertex. Decimated to about
    `target` triangles (hundreds of full-detail cars would sink the frame rate); texture colours are baked per face."""
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    ob = bpy.data.objects.new("pf_tmp", me)
    bpy.context.scene.collection.objects.link(ob)
    if tris > target * 1.15:
        md = ob.modifiers.new("d", "DECIMATE")
        md.ratio = max(0.02, target / float(tris))
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    em = ev.to_mesh()
    em.calc_loop_triangles()
    uv = em.uv_layers.active.data if em.uv_layers.active else None
    info = []
    for m in em.materials:
        pr = _principled(m)
        tex, col = None, (0.5, 0.5, 0.5)
        if pr:
            bc = pr.inputs["Base Color"]
            node = bc.links[0].from_node if bc.links else None
            if node and node.type == "HUE_SAT" and node.inputs["Color"].links:
                node = node.inputs["Color"].links[0].from_node
            if node and node.type == "TEX_IMAGE" and node.image:
                tex = node.image
            elif not bc.links:
                col = tuple(bc.default_value[:3])
        info.append((tex, col, tuple(m["pf_hsv"]) if m and "pf_hsv" in m else None))
    out = array("f")
    vs = em.vertices
    for t in em.loop_triangles:
        tex, col, hsv = info[t.material_index] if t.material_index < len(info) else (None, (0.5, 0.5, 0.5), None)
        if tex and uv:
            u = sum(uv[l].uv[0] for l in t.loops) / 3.0
            v = sum(uv[l].uv[1] for l in t.loops) / 3.0
            col = _texel(tex, u, v)
            if hsv:
                col = _hsv(col, hsv)
        for k in range(3):
            co = vs[t.vertices[k]].co
            n = t.split_normals[k] if t.use_smooth else t.normal
            out.extend((co[0], co[1], co[2], n[0], n[1], n[2], col[0], col[1], col[2]))
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob, do_unlink=True)
    return out


def hub_of(me):
    """Where a rotor turns: the middle of its hub material's faces (blades make the bounding box lopsided)."""
    pts = [me.vertices[i].co for p in me.polygons if p.material_index < len(me.materials) and me.materials[p.material_index]
           and "hub" in me.materials[p.material_index].name.lower() for i in p.vertices]
    if not pts:
        pts = [v.co for v in me.vertices]
    lo = Vector((min(p[i] for p in pts) for i in range(3)))
    hi = Vector((max(p[i] for p in pts) for i in range(3)))
    return (lo + hi) / 2


def mast_up(body, rotor, r=0.11):
    """Some models leave air between the cabin roof and the rotor hub (no mast): the rotor then floats. Add a short
    dark metal shaft from the roof under the hub up into the hub. rotor: its hub at its origin (hub_of applied)."""
    me = rotor.data
    hub = [me.vertices[i].co for p in me.polygons if p.material_index < len(me.materials) and me.materials[p.material_index]
           and "hub" in me.materials[p.material_index].name.lower() for i in p.vertices] or [v.co for v in me.vertices]
    hx, hy, hz = rotor.location
    h_lo = hz + min(c.z for c in hub)
    near = [v.co.z for v in body.data.vertices if math.hypot(v.co.x - hx, v.co.y - hy) < 0.6]
    if not near:
        return
    top = max(near)
    if h_lo - top < 0.02:
        return
    bm = bmesh.new()
    bm.from_mesh(body.data)
    m = pf.simple_mat("heli_mast", (0.10, 0.10, 0.11), 0.35, 0.8)
    if m.name not in body.data.materials:
        body.data.materials.append(m)
    mi = list(body.data.materials).index(m)
    z0, z1 = top - 0.08, h_lo + 0.06
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r * 1.25, radius2=r, depth=z1 - z0,
                              matrix=Matrix.Translation((hx, hy, (z0 + z1) / 2)))
    for f in {f for v in g["verts"] for f in v.link_faces}:
        f.material_index = mi
        f.smooth = True
    bm.to_mesh(body.data)
    bm.free()
    pf.log("helicopter: mast added (%.2f m of air between roof and hub)" % (h_lo - top))


def rotor_disc(o, coll, nb=4, axis=2, rps=6.3, fps=24.0):
    """A turning rotor as a camera sees it. At 24 frames a second a blade moves a quarter turn between frames: sharp
    blades stand still or jump, which reads as a model on a string. The blades are taken off (the hub stays) and a
    disc is put in their place: each blade smeared over the arc it sweeps while the shutter is open, the rest of the
    disc almost clear. o: the rotor object, its hub at its origin. Returns the blade radius."""
    me = o.data
    ax = [i for i in range(3) if i != axis]
    R = max(math.hypot(v.co[ax[0]], v.co[ax[1]]) for v in me.vertices)
    bm = bmesh.new()
    bm.from_mesh(me)
    hub = {i for i, m_ in enumerate(me.materials) if m_ and "hub" in m_.name.lower()}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in hub], context="FACES")
    bm.to_mesh(me)
    bm.free()
    m, nt, out = pf.new_mat("rotor_blur_%d" % nb)
    P = pf.nd(nt, "ShaderNodeTexCoord").outputs["Object"]
    px, py, _ = pf.sep(nt, P)
    ang = pf.M(nt, "ARCTAN2", py, px)
    sweep = min(0.9, rps * nb * 0.5 / fps)                         # share of a blade pitch one blade covers in half a frame
    wedge = pf.M(nt, "LESS_THAN", pf.M(nt, "FRACT", pf.M(nt, "ADD", pf.M(nt, "MULTIPLY", ang, nb / (2 * math.pi)), 8.0)), sweep)
    r = pf.M(nt, "DIVIDE", pf.VM(nt, "LENGTH", P, out=1), R)
    edge = pf.M(nt, "MULTIPLY", pf.M(nt, "GREATER_THAN", r, 0.07), pf.maprange(nt, r, 0.96, 1.0, 1.0, 0.0))
    alpha = pf.M(nt, "MULTIPLY", edge, pf.M(nt, "ADD", 0.05, pf.M(nt, "MULTIPLY", wedge, 0.40)))
    p = pf.principled(nt, (0.025, 0.025, 0.03), 0.5)
    tp = pf.nd(nt, "ShaderNodeBsdfTransparent")
    ms = pf.nd(nt, "ShaderNodeMixShader")
    pf.put(nt, ms.inputs[0], alpha)
    nt.links.new(tp.outputs[0], ms.inputs[1])
    nt.links.new(p.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs[0])
    m.diffuse_color = (0.03, 0.03, 0.03, 0.25)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, cap_tris=True, segments=48, radius=R)
    d = bpy.data.objects.new(o.name + "_disc", bpy.data.meshes.new(o.name + "_disc"))
    bm.to_mesh(d.data)
    bm.free()
    d.data.materials.append(m)
    coll.objects.link(d)
    d.parent = o
    d.rotation_euler = {0: (0, math.pi / 2, 0), 1: (math.pi / 2, 0, 0), 2: (0, 0, 0)}[axis]
    d.visible_shadow = False
    return R


# ---------------------------------------------------------------- the moving scene
class Life:
    def __init__(self):
        self.protos, self.roles = [], []          # mesh datas and their roles, by index (cars, bus, loco, coach)
        self.people = []                           # per person model: POSES mesh datas
        self.lanes, self.paths, self.tracks = [], [], []     # polylines: vehicles, walkers, trains
        self.cars, self.parked, self.walkers, self.trains = [], [], [], []
        self.heli = None
        self.lamps_live = []                       # (point light, car index): head-lamp pools at night
        self.path_z = {}                           # path index -> heights of its points, for walks that leave the ground (pf.walk)
        self.lane_z, self.track_z = {}, {}         # the same for vehicle lanes and train tracks that go over a modelled deck
        self.still = []                            # per person model: the pose with the feet together, for people who stand

    def car_xy(self, c, t):
        _, pi, li, s0, v, off, z = c
        p, L = self.lanes[li]
        x, y, a = city.walk(p, (s0 + v * t) % L)
        return x - math.sin(a) * off, y + math.cos(a) * off, a

    def update(self, f, t):
        gz = pf.gz if pf.TERRAIN else (lambda x, y, field="dry": 0.0)
        boat = getattr(self, "_boat", None)
        if boat is None:
            boat = self._boat = {i for i, r in enumerate(self.roles) if r == "boat"}
        for c in self.cars:
            x, y, a = self.car_xy(c, t)
            zs = self.lane_z.get(c[2])
            z = gz(x, y, "z" if c[1] in boat else "dry") if zs is None else height_at(self.lanes[c[2]][0], zs, (c[3] + c[4] * t) % self.lanes[c[2]][1])
            c[0].location, c[0].rotation_euler = (x, y, c[6] + z), (0, 0, a)
        for lo, ci in self.lamps_live:
            x, y, a = self.car_xy(self.cars[ci], t)
            lo.location = (x + math.cos(a) * 3.2, y + math.sin(a) * 3.2, 0.7 + self.cars[ci][0].location.z)
        for o, mi, pi, s0, v, off, ph in self.walkers:
            p, L = self.paths[pi]
            s = (s0 + abs(v) * t) % L
            x, y, a = city.walk(p, s if v >= 0 else L - s)
            px_, py_ = x - math.sin(a) * off, y + math.cos(a) * off
            zs = self.path_z.get(pi)
            o.location = (px_, py_, 0.16 + gz(px_, py_) if zs is None else height_at(p, zs, s if v >= 0 else L - s) + 0.02)
            o.rotation_euler = (0, 0, a if v >= 0 else a + math.pi)
            o.data = self.people[mi][int((t * 1.9 + ph) * POSES) % POSES if v else self.still[mi]]
        for o, pi, ti, s0, v in self.trains:
            p, L = self.tracks[ti]
            x, y, a = city.walk(p, (s0 + v * t) % L)
            zs = self.track_z.get(ti)
            o.location, o.rotation_euler = (x, y, 0.30 + (gz(x, y) if zs is None else height_at(p, zs, (s0 + v * t) % L))), (0, 0, a)
        h = self.heli
        if h:
            x, y, z, ang = pf.heli_at(h, t)                # clockwise seen from above, nose first
            h["root"].location = (x, y, z)
            h["root"].rotation_euler = (math.radians(h["bank"]), math.radians(h["pitch"]), -ang)      # banked into the turn, nose down
            h["main"].rotation_euler = (0, 0, t * 2 * math.pi * h["rps"])
            h["tail"].rotation_euler = tuple(t * 2 * math.pi * h["tail_rps"] if i == h["tail_axis"] else 0.0 for i in range(3))

    def export(self):
        """Everything the Three.js viewer needs to replay the same life: light meshes and the motion's numbers."""
        d = {"poses": POSES, "protos": [], "people": [], "heli": None}
        tgt = {"car": 1100, "van": 1300, "bus": 2200, "loco": 2600, "coach": 2200, "boat": 3200}
        for me, role in zip(self.protos, self.roles):
            d["protos"].append({"role": role, "soup": soup(me, tgt.get(role, 1200))})
        for poses in self.people:
            d["people"].append([soup(me, 4000) for me in poses])       # people are not decimated: a low-poly figure falls apart
        r3 = lambda p: [round(v, 2) for q in p for v in q]
        d["lanes"], d["paths"], d["tracks"] = [r3(p) for p, _ in self.lanes], [r3(p) for p, _ in self.paths], [r3(p) for p, _ in self.tracks]
        d["path_z"] = {str(i): [round(z, 2) for z in zs] for i, zs in self.path_z.items()}
        d["still"] = self.still
        for k, m in (("lane_z", self.lane_z), ("track_z", self.track_z)):
            if m:
                d[k] = {str(i): [round(z, 2) for z in zs] for i, zs in m.items()}
        d["cars"] = [v for c in self.cars for v in (c[1], c[2], c[3], c[4], c[5], c[6])]
        d["parked"] = [v for c in self.parked for v in c]
        d["walkers"] = [v for w in self.walkers for v in (w[1], w[2], w[3], w[4], w[5], w[6])]
        d["trains"] = [v for tr in self.trains for v in (tr[1], tr[2], tr[3], tr[4])]
        h = self.heli
        if h:
            d["heli"] = {k: h[k] for k in ("cx", "cy", "r", "z", "a0", "w", "bank", "pitch", "rps", "tail_rps", "tail_axis", "main_r", "tail_r") if k in h}
            d["heli"].update(main_hub=list(h["main"].location), tail_hub=list(h["tail"].location),
                             soups=[soup(h["body"].data, 4200), soup(h["main"].data, 500), soup(h["tail"].data, 200)])
        return d


def over_decks(mp, path, lift=0.0):
    """A way for movers where the map has modelled decks: its pieces as (points, heights). Heights are None for a piece
    that never leaves the ground (its points are then the way's own). lift: walkers' height over the ground. Where the
    deck stands more than 2.5 m off the ground at its end, the way is cut there, so nothing climbs straight up a face.
    A deck with "traffic": false takes no movers."""
    if not mp.decks:
        return [(path, None)]
    cut = mp.on_deck(path)
    if all(d is None for d, _, _ in cut):
        return [(path, None)]
    gz = pf.gz if pf.TERRAIN else (lambda x, y: 0.0)
    out, pts, zs = [], [], []
    for d, q, z in cut + [(False, None, None)]:
        if q is not None and not (d and not d["traffic"]):
            z = z or [gz(*p) + lift for p in q]
            k = 1 if pts and math.dist(pts[-1], q[0]) < 0.01 else 0
            if not pts or (k and abs(zs[-1] - z[0]) <= 2.5):
                if k and d:
                    zs[-1] = z[0]
                pts, zs = pts + q[k:], zs + z[k:]
                continue
        if len(pts) > 1:
            out.append((pts, zs))
        pts, zs = ([], []) if q is None or (d and not d["traffic"]) else (list(q), list(z))
    return out


def height_at(p, zs, s):
    """Height at distance s along a polyline whose points carry heights."""
    for i in range(len(p) - 1):
        L = math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1])
        if s <= L or i == len(p) - 2:
            return zs[i] + (zs[i + 1] - zs[i]) * min(max(s / max(L, 1e-6), 0.0), 1.0)
        s -= L
    return zs[-1]


def outside(line, zones):
    """The pieces of a road outside the car-free circles (place.json life.no_cars: [x, y, radius])."""
    if not zones:
        return [line]
    out, run, last = [], [], None                  # last: the newest sample outside, so a run reaches the circle's edge
    for a, b in zip(line, line[1:]):
        n = max(1, int(math.dist(a[:2], b[:2]) / 5.0))
        for k in range(n + 1):
            q = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
            if any(math.hypot(q[0] - x, q[1] - y) < r for x, y, r in zones):
                if run and math.dist(run[-1], last) > 0.01:
                    run.append(last)
                if len(run) > 1:
                    out.append(run)
                run = []
                continue
            last = q
            if (k in (0, n) or not run) and (not run or math.dist(run[-1], q) > 0.01):
                run.append(q)
    if len(run) > 1:
        out.append(run)
    return out


def tour_boat():
    """A long, low, glazed tour boat as city rivers carry them (32 by 6.8 m): +X forward, keel at z 0."""
    bm = bmesh.new()
    mats = [pf.simple_mat(n, c, r, m) for n, c, r, m in (("tourboat_bottom", (0.20, 0.03, 0.02), 0.6, 0.0), ("tourboat_hull", (0.02, 0.04, 0.08), 0.35, 0.1),
                                                         ("tourboat_white", (0.68, 0.67, 0.63), 0.4, 0.0), ("tourboat_window", (0.03, 0.05, 0.07), 0.08, 0.5))]

    def prism(plan, z0, z1, mat, top=True, grow=1.0):
        lo = [bm.verts.new((x, y, z0)) for x, y in plan]
        hi = [bm.verts.new((x * grow, y * grow, z1)) for x, y in plan]
        for i in range(len(plan)):
            j = (i + 1) % len(plan)
            bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = mat
        if top:
            bm.faces.new(hi).material_index = mat
    hull = [(-16.0, -3.0), (-14.0, -3.4), (8.0, -3.4), (13.0, -2.4), (16.0, 0.0), (13.0, 2.4), (8.0, 3.4), (-14.0, 3.4), (-16.0, 3.0)]
    prism([(x * 0.95, y * 0.9) for x, y in hull], 0.0, 0.8, 0, False, 1.05)
    prism(hull, 0.8, 1.55, 1, False)
    prism(hull, 1.55, 1.85, 2)
    cabin = [(-12.5, -2.8), (8.0, -2.8), (11.0, -1.4), (11.0, 1.4), (8.0, 2.8), (-12.5, 2.8)]
    prism(cabin, 1.85, 3.75, 3, False)
    prism([(x * 1.03, y * 1.08) for x, y in cabin], 3.75, 4.0, 2)
    for k in range(10):                                  # window posts
        for y in (-2.84, 2.84):
            prism([(-12.5 + 2.27 * k - 0.07, y - 0.05), (-12.5 + 2.27 * k + 0.07, y - 0.05), (-12.5 + 2.27 * k + 0.07, y + 0.05), (-12.5 + 2.27 * k - 0.07, y + 0.05)], 1.85, 3.75, 2, False)
    for y in (-2.8, 2.8):                                # the rail of the open deck on the roof
        prism([(-12.0, y - 0.03), (6.0, y - 0.03), (6.0, y + 0.03), (-12.0, y + 0.03)], 4.92, 5.0, 2)
        for k in range(10):
            prism([(-12.0 + 2.0 * k - 0.03, y - 0.03), (-12.0 + 2.0 * k + 0.03, y - 0.03), (-12.0 + 2.0 * k + 0.03, y + 0.03), (-12.0 + 2.0 * k - 0.03, y + 0.03)], 4.0, 4.92, 2, False)
    prism([(7.0, -1.3), (9.4, -1.0), (9.4, 1.0), (7.0, 1.3)], 4.0, 5.0, 3, False)      # wheelhouse
    prism([(6.8, -1.5), (9.7, -1.15), (9.7, 1.15), (6.8, 1.5)], 5.0, 5.18, 2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("life_m_tourboat")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    return me


def water_at(mp, path):
    """What water a boat lane lies on: (open sea or harbour?, median width in metres)."""
    L = city.length(path)
    pts = [city.walk(path, L * (k + 0.5) / 15) for k in range(15)]
    sea = [p for p in mp.sea] + [p for p, (kd, _) in zip(mp.water, mp.water_tags) if kd in city.OPEN_SEA]
    salt = sum(any(city.inside(p, x, y) for p in sea) for x, y, _ in pts)
    widths = []
    for x, y, a in pts:
        if x * x + y * y > (mp.FR * 1.05) ** 2 or not mp.in_water(x, y):
            continue
        w = 0.0
        for side in (1.0, -1.0):
            d = 0.0
            while d < 400.0 and mp.in_water(x - side * math.sin(a) * (d + 8.0), y + side * math.cos(a) * (d + 8.0)):
                d += 8.0
            w += d
        widths.append(w)
    return salt > 7, sorted(widths)[len(widths) // 2] if widths else 0.0


def boats_for(mp, path, names):
    """The boat models that belong on a lane's water. names: {model name: proto index}. place.json life.boat_models
    overrides. Sea and harbour: ferries and ships. A river, canal or lake: tour boats, ferries only where the map has a
    ferry route, ships only where the water is at least 250 m wide."""
    want = cfg("life.boat_models", None)
    if want:
        return [names[n] for n in want if n in names]
    salt, wide = water_at(mp, path)
    out = []
    for n, i in names.items():
        ship = n.startswith(("cargo", "tug"))
        if n == "tourboat":
            ok = not salt
        elif ship:
            ok = wide >= (150.0 if salt else 250.0)
        else:
            ok = salt or bool(mp.ferries)
        if ok:
            out.append(i)
    return out


def build(mp, rng, H=60.0):
    p = os.path.join(pf.PROJECT, "assets", "assets.json")
    if not os.path.exists(p):
        pf.log("life: no assets/assets.json (pf assets): no vehicles, people or helicopter")
        return None
    spec = json.load(open(p)).get("models", {})
    mdir = os.path.join(pf.PROJECT, "assets", "models")
    skipm = set(cfg("life.skip_models", []) or [])        # models wrong for the place (a container ship on the Seine)
    have = {k: m for k, m in spec.items() if k not in skipm and os.path.exists(os.path.join(mdir, m["file"]))}
    if not have:
        pf.log("life: no model files yet (pf assets): no vehicles, people or helicopter")
        return None
    kv, kp = float(cfg("life.vehicles", 0.6)), float(cfg("life.people", 0.5))
    night = pf.tod() == "night"
    protos = pf.collection("life_protos", hidden=True)    # the source models sit at the origin: never rendered (an open landmark showed them)
    coll = pf.collection("life")
    L_ = Life()
    by_role, boat_names, keel = {}, {}, {}
    for k, m in sorted(have.items()):
        path = os.path.join(mdir, m["file"])
        role = m["role"]
        if role == "person":
            poses = []
            for i in range(POSES):
                o = load_model(path, "life_p_%s_%d" % (k, i), protos, m.get("yaw", 90), height=m.get("height", 1.7), action=m.get("action", "walk"), frame=1 + i * 4)
                if o:
                    poses.append(o.data)
            if len(poses) == POSES:
                L_.people.append(poses)
        elif role == "helicopter":
            by_role["helicopter"] = (path, m)
        else:
            o = load_model(path, "life_m_" + k, protos, m.get("yaw", 90), length=m.get("length"))
            if not o:
                continue
            for me in (paint_variants(o.data, rng, 4) if role in ("car", "van") else [o.data]):
                by_role.setdefault(role, []).append(len(L_.protos))
                if role == "boat":
                    boat_names[k] = len(L_.protos)
                    if m["file"] in WATERLINE:
                        keel[len(L_.protos)] = WATERLINE[m["file"]] * float(m.get("length", 40.0))
                L_.protos.append(me)
                L_.roles.append(role)
    if boat_names and "tourboat" not in skipm and (cfg("life.boat_lanes") or []):
        boat_names["tourboat"] = len(L_.protos)
        keel[len(L_.protos)] = 0.8
        by_role["boat"].append(len(L_.protos))
        L_.protos.append(tour_boat())
        L_.roles.append("boat")
    if night:                                           # head and tail lamps glow on every model that names them
        seen = set()
        for me in L_.protos:
            for m in me.materials:
                if m and m.name not in seen:
                    seen.add(m.name)
                    nm = m.name.lower()
                    if "headlight" in nm or "light_butter" in nm or "head_l" in nm:
                        pf.add_emission(m, (1.0, 0.9, 0.7), 6.0)
                    elif "taillight" in nm or "tail_l" in nm:
                        pf.add_emission(m, (1.0, 0.08, 0.04), 2.5)
        for me, role in zip(L_.protos, L_.roles):           # boats: cabins lit, decks outlined
            if role == "boat":
                for m in me.materials:
                    if m and "window" in m.name.lower() and m.name not in seen:
                        seen.add(m.name)
                        pf.add_emission(m, (1.0, 0.82, 0.55), 4.0)
    if not cfg("region.drive"):
        pf.CHECKS.append((False, "region.drive is not set in place.json: traffic keeps to the right; set \"left\" or \"right\" for the country"))
    side = -1.0 if cfg("region.drive", "right") == "right" else 1.0       # offset to the left of travel is positive
    cars = by_role.get("car", []) + by_role.get("van", [])
    if cars and kv > 0:
        zones = [tuple(map(float, z)) for z in (cfg("life.no_cars", []) or [])]
        for r, up in [(dict(r, p=q), zs) for r in mp.drive for q0 in outside(r["p"], zones) for q, zs in over_decks(mp, q0)]:
            Lr = city.length(r["p"])
            if Lr < 80 or r["w"] < 5:
                continue
            big = r["k"] in city.BIG
            lanes = [(r["p"], side * r["w"] / 4 if not r["oneway"] else 0.0, up)]
            if not r["oneway"]:
                lanes.append((r["p"][::-1], side * r["w"] / 4, up and up[::-1]))
            for path, off, zs in lanes:
                li = len(L_.lanes)
                L_.lanes.append((path, Lr))
                if zs:
                    L_.lane_z[li] = zs
                v = rng.uniform(9, 13) if big else rng.uniform(5, 8)
                s = rng.uniform(0, 40)
                while s < Lr - 10 and len(L_.cars) < 1800:
                    x, y, _ = city.walk(path, s)
                    if x * x + y * y < (mp.R * 1.05) ** 2 and rng.random() < kv:
                        pi = rng.choice(by_role["bus"]) if (big and by_role.get("bus") and rng.random() < float(cfg("life.bus_share", 0.07))) else rng.choice(cars)
                        o = bpy.data.objects.new("life_car", L_.protos[pi])
                        coll.objects.link(o)
                        L_.cars.append([o, pi, li, s, v, off, 0.07])
                    s += rng.uniform(14, 50) / max(kv, 0.1) * (0.6 if big else 1.0)
        free = [tuple(map(float, z)) for z in (cfg("life.no_cars", []) or [])]
        for a in city.car_parks(mp):                              # parked cars
            gap = 0
            for x, y, h, _ in city.parking_bays(mp, a):
                if len(L_.parked) >= 800:
                    break
                if gap or rng.random() < 0.10:                   # empty bays come in stretches, as they do
                    gap = (gap or rng.randint(2, 5)) - 1
                    continue
                if rng.random() > 0.78 or any(math.hypot(x - zx, y - zy) <= zr for zx, zy, zr in free):
                    continue
                e, f = rng.uniform(-0.3, 0.3), rng.uniform(-0.18, 0.18)          # nobody parks to the centimetre
                x, y = x + e * math.cos(h) - f * math.sin(h), y + e * math.sin(h) + f * math.cos(h)
                pi = rng.choice(cars)
                o = bpy.data.objects.new("life_parked", L_.protos[pi])
                ra = h + (math.pi if rng.random() < 0.3 else 0) + rng.uniform(-0.05, 0.05)
                o.location, o.rotation_euler = (x, y, 0.04 + pf.gz(x, y)), (0, 0, ra)
                coll.objects.link(o)
                L_.parked.append((pi, round(x, 2), round(y, 2), round(ra, 3)))
        if night:                                               # a pool of light ahead of the nearest moving cars
            ld = bpy.data.lights.new("car_light", "POINT")
            ld.energy, ld.color, ld.shadow_soft_size = 260.0, (1.0, 0.93, 0.8), 0.3
            lc = pf.collection("life_lights")
            order = sorted(range(len(L_.cars)), key=lambda i: sum(v * v for v in L_.car_xy(L_.cars[i], 0.0)[:2]))[:int(pf.arg("carlights", 220))]
            for ci in order:
                o = bpy.data.objects.new("ll_car", ld)
                lc.objects.link(o)
                L_.lamps_live.append((o, ci))
    boats, blanes = by_role.get("boat", []), cfg("life.boat_lanes", []) or []
    kb = float(cfg("life.boats", 0.5))
    if boats and blanes and kb > 0:              # river traffic: hand-drawn centre lines (place.json life.boat_lanes)
        nb0 = len(L_.cars)
        draft = float(cfg("life.boat_draft", 1.6))
        for path in blanes:
            path = city.fillet([tuple(map(float, q)) for q in path], float(cfg("life.boat_turn", 45)))
            Lb = city.length(path)
            offs = [float(o) for o in (cfg("life.boat_offsets", [70, 150]) or [70, 150])]   # metres off the centre line, each way
            fit = boats_for(mp, path, boat_names)
            if not fit:
                pf.log("life: no boat model suits the water of a lane (life.boat_models): it stays empty")
                continue
            loop = math.dist(path[0], path[-1]) < 1.0           # a closed lane (a ferry in and out of its quay): one way round, no offset
            for pth, off in [(path, 0.0)] if loop else [(q, side * o) for q in (path, path[::-1]) for o in offs]:
                li = len(L_.lanes)
                L_.lanes.append((pth, Lb))
                v = rng.uniform(2.5, 5.0)
                s = rng.uniform(0, 300)
                while s < Lb:
                    if rng.random() < kb:
                        pi = rng.choice(fit)
                        o = bpy.data.objects.new("life_boat", L_.protos[pi])
                        coll.objects.link(o)
                        L_.cars.append([o, pi, li, s, v, off + (0.0 if loop else rng.uniform(-1, 1) * float(cfg("life.boat_jitter", 15))), 0.10 - keel.get(pi, draft)])
                    s += rng.uniform(260, 620)
        pf.log("life: %d boats on %d river lane(s)" % (len(L_.cars) - nb0, len(blanes)))
    if L_.people and kp > 0:
        near = min(mp.R, 600.0)
        paths = [(r["p"], 0.0) for r in mp.roads if r["foot"] and city.length(r["p"]) > 25]
        paths += [(r["p"], sd * (r["w"] / 2 + 1.05)) for r in mp.drive if r["k"] not in ("motorway", "trunk") for sd in (1, -1)]
        for path, off, zs in [(q, off, zs) for p, off in paths for q, zs in over_decks(mp, p, 0.14)]:
            Lp, s = city.length(path), rng.uniform(0, 30)
            pi = None
            while s < Lp - 2 and len(L_.walkers) < 900:
                x, y, a = city.walk(path, s)
                px, py = x - math.sin(a) * off, y + math.cos(a) * off
                if px * px + py * py < near * near and rng.random() < kp and (mp.deck_at(x, y) or not mp.in_water(px, py) and not mp.in_building(px, py)):
                    if pi is None:
                        pi = len(L_.paths)
                        L_.paths.append((path, Lp))
                        if zs:
                            L_.path_z[pi] = zs
                    mi = rng.randrange(len(L_.people))
                    o = bpy.data.objects.new("life_walker", L_.people[mi][0])
                    coll.objects.link(o)
                    L_.walkers.append((o, mi, pi, s, rng.choice((1, -1)) * rng.uniform(1.1, 1.5), off + rng.uniform(-0.5, 0.5), rng.random()))
                s += rng.uniform(12, 45) / max(kp, 0.1)
    walks = pf.WALKS + [([tuple(map(float, q)) for q in w["p"]], int(w.get("people", 12)), float(w.get("width", 1.6)) / 2) for w in (cfg("life.walks", []) or [])]
    if L_.people and (walks or pf.STANDS):          # people where the map has no path: stages, stairs, decks, viewpoints
        gz = pf.gz if pf.TERRAIN else (lambda x, y: 0.0)
        for poses in L_.people:                     # the pose with the feet closest together stands
            top = max(v.co.z for v in poses[0].vertices)
            spread = [max(xs) - min(xs) for xs in ([v.co.x for v in me.vertices if v.co.z < 0.35 * top] for me in poses)]
            L_.still.append(spread.index(min(spread)))

        def person(pi, s, v, off):
            mi = rng.randrange(len(L_.people))
            o = bpy.data.objects.new("life_walker", L_.people[mi][0])
            coll.objects.link(o)
            L_.walkers.append((o, mi, pi, s, v, off, rng.random()))
        for pts, n, half in walks:
            if len(pts) < 2 or city.length([q[:2] for q in pts]) < 0.5:
                pf.log("life: a walk with fewer than two points is skipped:", pts)
                continue
            z = [q[2] if len(q) > 2 else None for q in pts]
            ring = pts + pts[-2::-1]                # there and back again, so nobody jumps from the end to the start
            p2, zs = [q[:2] for q in ring], [q[2] if len(q) > 2 else gz(*q[:2]) + 0.14 for q in ring]
            pi, Lw = len(L_.paths), city.length(p2)
            L_.paths.append((p2, Lw))
            L_.path_z[pi] = zs
            for k in range(n):
                person(pi, Lw * (k + rng.random()) / n, rng.uniform(0.7, 1.2), -rng.uniform(0.15, max(0.2, half)))
        for x, y, z, a in pf.STANDS:
            pi = len(L_.paths)
            L_.paths.append(([(x, y), (x + math.cos(a), y + math.sin(a))], 1.0))
            L_.path_z[pi] = [gz(x, y) + 0.14 if z is None else z] * 2
            person(pi, 0.0, 0.0, 0.0)
        pf.log("life: %d walk(s) of the project's own, %d people standing" % (len(walks), len(pf.STANDS)))
    if by_role.get("loco") and by_role.get("coach"):
        for tr in mp.tracks[:4:2]:
            path, zs = max(over_decks(mp, tr["p"]) or [([(0, 0), (0, 0)], None)], key=lambda c: city.length(c[0]))
            Lt = city.length(path)
            if Lt < 300:
                continue
            ti = len(L_.tracks)
            L_.tracks.append((path, Lt))
            if zs:
                L_.track_z[ti] = zs
            s0 = rng.uniform(0, Lt)
            for k in range(6):
                pi = by_role["loco"][0] if k == 0 else by_role["coach"][0]
                o = bpy.data.objects.new("life_train", L_.protos[pi])
                coll.objects.link(o)
                L_.trains.append((o, pi, ti, s0 - k * 20.4, 11.0))
    if by_role.get("helicopter") and int(cfg("life.helicopter", 1)) > 0:
        path, m = by_role["helicopter"]
        rot, tail = m.get("rotor", "main_rotor"), m.get("tail_rotor", "tail_rotor")
        a = dict(yaw=m.get("yaw", 90), length=m.get("length", 9.5))
        body = load_model(path, "life_heli_body", coll, skip=(rot, tail), **a)
        main = load_model(path, "life_heli_rotor", coll, only=(rot,), **a)
        tl = load_model(path, "life_heli_tail", coll, only=(tail,), **a)
        if body and main and tl:
            root = bpy.data.objects.new("life_heli", None)
            coll.objects.link(root)
            for o in (main, tl):                                # each rotor turns about its own hub
                hub = hub_of(o.data)
                o.data.transform(Matrix.Translation(-hub))
                o.location = hub
            mast_up(body, main)
            dims = [max(v.co[i] for v in tl.data.vertices) - min(v.co[i] for v in tl.data.vertices) for i in range(3)]
            for o in (body, main, tl):
                o.parent = root
            blur = {}
            if int(cfg("life.rotor_blur", 1)):                  # blades as a camera sees them: a smeared disc
                blur = dict(main_r=rotor_disc(main, coll, int(m.get("blades", 4)), 2, 6.3, float(cfg("film.fps", 24))),
                            tail_r=rotor_disc(tl, coll, 2, dims.index(min(dims)), 27.0, float(cfg("film.fps", 24))))
            L_.heli = dict(pf.heli_orbit(H, getattr(mp, "tops", ())), root=root, body=body, main=main, tail=tl, rps=6.3, tail_rps=27.0,
                           tail_axis=dims.index(min(dims)), **blur)
            pf.HELI = L_.heli
    L_.update(1, 0.0)
    pf.log("life: %d vehicles moving, %d parked, %d people, %d train cars, helicopter %s (models: %s)" % (
        len(L_.cars), len(L_.parked), len(L_.walkers), len(L_.trains), "yes" if L_.heli else "no", ", ".join(sorted(have))))
    return L_
