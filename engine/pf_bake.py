"""placeforge engine, bake: Cycles lighting baked once for the web page.

    pf bake <project> [--remote] [res=0.5] [r=1000] [samples=128] [ground=1] [city=1] [meshes=landmark|all|none] [cell=4]

The page cannot path-trace, so it borrows the answer. This module runs the Cycles scene once at the project's day sun and
stores what the light did, as numbers that a shader multiplies by the real albedo:

  ground   an orthographic top-down render of the district (a camera that sees only what is below 2.5 m, light still
           comes from everything): sun, shadows, sky light, contact darkness and colour bounce on streets, lawns, plazas
           -> web/bake/ground.jpg  (sqrt-encoded irradiance relative to open ground, 8 bit)
  city     every box and footprint inside `r` is rebuilt as a grid of small faces (about `cell` metres) and each vertex gets
           Cycles' diffuse direct + indirect light (a "bake to colour attribute")
  meshes   the landmark (meshes=all: the neighbours and every other hand-built mesh too) inside `r`: long triangles are split
           to about 5 m and baked the same way. Meshes left out still take the maps on roofs, terraces and ground-level faces
  -> web/bake/bake.json + bake.bin.gz; engine/pf_export.py puts them in the page (no lighting when the folder is empty).

Light is stored RELATIVE to an unshadowed horizontal surface in full sun (a probe high above everything), so the page
can multiply it by its own open-ground light and keep its own exposure; only the shadows, the sky's share, the bounce and
the contact shadows come from Cycles. Bounce colour comes from one grey albedo for every surface (bake.albedo).

What is not baked: moving things, glass reflections and highlights (the page keeps its own), anything outside `r`.
"""
import bpy, bmesh, gzip, json, math, os, time
import numpy as np
import pf_core as pf
from pf_core import arg, cfg

ALB = (0.34, 0.30, 0.25)            # the one albedo every surface has while baking (warm: sand, stone, dusty roofs)
GROUND_CLIP = 2.5                   # the ground camera sees what is lower than this
# meshes that lie on the ground: the ground map lights them, no vertex bake (it would cut a lake into 5 m cells for nothing)
GROUND_ONLY = ("water", "sea", "shore", "roads", "rails", "areas", "islands", "grass_hedges", "bridges")
SKIP = ("city", "trees", "street_lamps", "haze", "clouds_high", "clouds_low", "ground", "sun", "cam")


def log(*a):
    pf.log("bake:", *a)


def out_dir():
    return os.path.join(pf.PROJECT, "web", "bake")


# ---------------------------------------------------------------- what the city mesh is made of
def install():
    """Blocks.box / Blocks.poly note which faces of the one big city mesh belong to which building (Blocks.rec)."""
    import pf_city
    Bl = pf_city.Blocks
    if getattr(Bl, "_pf_bake", False):
        return
    ob, op = Bl.box, Bl.poly

    def box(self, *a, **k):
        f0 = len(self.f)
        ob(self, *a, **k)
        self.__dict__.setdefault("rec", []).append(("b", len(self.params) - 1, f0, len(self.f)))

    def poly(self, *a, **k):
        f0 = len(self.f)
        op(self, *a, **k)
        self.__dict__.setdefault("rec", []).append(("p", len(self.polys) - 1, f0, len(self.f)))

    Bl.box, Bl.poly, Bl._pf_bake = box, poly, True


def box_sig(p):
    """What identifies a box row of Blocks.params in the bake file (and again when the page is exported)."""
    return [round(p[0], 1), round(p[1], 1), round(p[2], 2), round(p[3], 1), round(p[4], 1), round(p[5], 1)]


def poly_sig(p):
    return [round(p[10][0], 1), round(p[10][1], 1), round(p[1], 2), round(p[0], 2), len(p[10]) // 2]


# ---------------------------------------------------------------- scene preparation
def flatten_materials():
    """Every material becomes one grey diffuse (alpha kept: leaves still let light through) and loses its volume and
    emission: the bake measures light, not paint, and the bounce has one honest colour."""
    alb = tuple(float(x) for x in (cfg("bake.albedo", None) or ALB))
    n = 0
    for m in bpy.data.materials:
        nt = m.node_tree
        if not nt:
            continue
        out = next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL" and getattr(x, "is_active_output", True)), None) or \
            next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL"), None)
        if out is None:
            continue
        for name in ("Volume", "Displacement"):
            if name in out.inputs:
                for l in list(out.inputs[name].links):
                    nt.links.remove(l)
        pr = next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)
        if pr is None:
            for x in list(nt.nodes):
                if x != out:
                    nt.nodes.remove(x)
            d = nt.nodes.new("ShaderNodeBsdfDiffuse")
            d.inputs["Color"].default_value = (*alb, 1.0)
            nt.links.new(d.outputs[0], out.inputs["Surface"])
        else:
            for l in list(out.inputs["Surface"].links):
                nt.links.remove(l)
            nt.links.new(pr.outputs["BSDF"], out.inputs["Surface"])
            for name, val in (("Base Color", (*alb, 1.0)), ("Roughness", 1.0), ("Metallic", 0.0), ("Transmission Weight", 0.0),
                              ("Coat Weight", 0.0), ("Sheen Weight", 0.0), ("Subsurface Weight", 0.0), ("Specular IOR Level", 0.0),
                              ("Emission Strength", 0.0), ("Emission Color", (0, 0, 0, 1))):
                s = pr.inputs.get(name)
                if s is None:
                    continue
                for l in list(s.links):
                    nt.links.remove(l)
                try:
                    s.default_value = val
                except Exception:
                    pass
            for l in list(pr.inputs["Normal"].links) if "Normal" in pr.inputs else []:
                nt.links.remove(l)
        n += 1
    log("%d materials flattened to one grey diffuse %s" % (n, alb))
    return alb


def scene_setup(sc):
    sc.view_settings.view_transform = "Standard"
    try:
        sc.view_settings.look = "None"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.render.use_compositing = False
    sc.render.use_sequencer = False
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.diffuse_bounces = max(sc.cycles.diffuse_bounces, 4)
    sc.cycles.max_bounces = max(sc.cycles.max_bounces, 6)
    sc.cycles.blur_glossy = 1.0
    if hasattr(sc.cycles, "use_light_tree"):
        sc.cycles.use_light_tree = True
    b = sc.render.bake
    b.use_pass_direct, b.use_pass_indirect, b.use_pass_color = True, True, False
    try:
        b.target = "VERTEX_COLORS"
    except Exception:
        pass
    b.use_clear = True


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- vertex bake
def np_mesh(name, V, F):
    """A flat-shaded triangle mesh from numpy arrays, with a POINT colour attribute 'bk' to bake into."""
    me = bpy.data.meshes.new(name)
    nv, nt = len(V), len(F)
    me.vertices.add(nv)
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(nt * 3)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(nt)
    me.polygons.foreach_set("loop_start", np.arange(0, nt * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.validate()
    a = me.color_attributes.new("bk", "FLOAT_COLOR", "POINT")
    me.color_attributes.active_color = a
    try:
        me.color_attributes.render_color_index = list(me.color_attributes).index(a)
    except Exception:
        pass
    return me


def bake_objects(objs, samples, label=""):
    """Cycles diffuse direct + indirect into each object's 'bk' colour attribute, in batches of about 600k vertices."""
    sc = bpy.context.scene
    vl = bpy.context.view_layer
    sc.cycles.samples = samples
    batch, count, t0, done = [], 0, time.time(), 0
    allo = list(objs)

    def go():
        nonlocal batch, count, done
        if not batch:
            return
        for o in bpy.context.scene.objects:
            o.select_set(False)
        for o in batch:
            o.select_set(True)
        vl.objects.active = batch[0]
        r = bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="VERTEX_COLORS", use_clear=True)
        done += len(batch)
        log("%s: %d of %d objects baked (%.0f s)" % (label, done, len(allo), time.time() - t0))
        batch, count = [], 0

    for o in allo:
        batch.append(o)
        count += len(o.data.vertices)
        if count >= 600000:
            go()
    go()


def read_light(o):
    a = np.empty(len(o.data.vertices) * 4, np.float32)
    o.data.color_attributes["bk"].data.foreach_get("color", a)
    return a.reshape(-1, 4)[:, :3]


def probe(H):
    """The light on an unshadowed horizontal surface in full sun and open sky: what 'relative light 1' means."""
    V = np.array([[-5, -5, H + 40], [5, -5, H + 40], [5, 5, H + 40], [-5, 5, H + 40]], np.float32)
    F = np.array([[0, 1, 2], [0, 2, 3]], np.int32)
    o = link(bpy.data.objects.new("pfbk_probe", np_mesh("pfbk_probe", V, F)))
    bake_objects([o], int(arg("psamples", 256)), "probe")
    ref = read_light(o).mean(axis=0)
    bpy.data.objects.remove(o)
    log("open-ground light (probe): %.4f %.4f %.4f" % tuple(ref))
    return ref


# ---------------------------------------------------------------- top-down maps
def z_material():
    """Emission whose colour is the world height: what an orthographic render of it holds is the height of the top surface."""
    m = bpy.data.materials.new("pfbk_z")
    nt = m.node_tree if m.node_tree else None
    if nt is None:
        m.use_nodes = True
        nt = m.node_tree
    for x in list(nt.nodes):
        nt.nodes.remove(x)
    g = nt.nodes.new("ShaderNodeNewGeometry")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    em = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(g.outputs["Position"], sp.inputs[0])
    nt.links.new(sp.outputs["Z"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def ortho_passes(sc, rg, res, H, passes):
    """Orthographic top-down renders of the district in tiles. passes: any of
         'ground'  sees only what is lower than GROUND_CLIP: the light on streets, lawns, plazas, also under roofs and bridges
         'top'     sees the top surface everywhere: the light on roofs, slabs, terraces and the ground between buildings
         'z'       the height of that top surface (m)
       Returns ({pass: array}, n, x0, y0, size): light arrays are N x N x 3 radiance (scene linear), z is N x N."""
    size = 2.0 * rg
    n = int(math.ceil(size / res / 2.0) * 2)
    res = size / n
    tile = 2048
    nt = int(math.ceil(n / tile))
    px = int(math.ceil(n / nt / 2.0) * 2)
    n = px * nt
    size = n * res
    x0 = y0 = -size / 2.0
    cd = bpy.data.cameras.new("bkcam")
    cd.type = "ORTHO"
    pad = 16 if nt > 1 else 0                                   # tiles overlap a little so the denoiser has no seam at their edges
    cd.ortho_scale = (px + 2 * pad) * res
    Z = max(H, 100.0) + 60.0
    cd.clip_end = Z + 100.0
    co = link(bpy.data.objects.new("bkcam", cd))
    co.rotation_euler = (0.0, 0.0, 0.0)
    sc.camera = co
    sc.render.resolution_x = sc.render.resolution_y = px + 2 * pad
    sc.render.resolution_percentage = 100
    sc.render.pixel_aspect_x = sc.render.pixel_aspect_y = 1.0
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "32"
    vl = bpy.context.view_layer
    zmat = z_material() if "z" in passes else None
    out = {k: np.zeros((n, n) if k == "z" else (n, n, 3), np.float32) for k in passes}
    t0 = time.time()
    tmp = os.path.join(out_dir(), "_tile.exr")
    for name in passes:
        cd.clip_start = (Z - GROUND_CLIP) if name == "ground" else 1.0
        if name == "z":
            vl.material_override = zmat
            sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.use_adaptive_sampling, sc.render.filter_size = 1, False, False, 0.01
        else:
            vl.material_override = None
            sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.use_adaptive_sampling = int(arg("gsamples", 64)), True, True
            sc.cycles.adaptive_threshold = 0.01
            sc.render.filter_size = 1.2
        for j in range(nt):
            for i in range(nt):
                co.location = (x0 + (i + 0.5) * px * res, y0 + (j + 0.5) * px * res, Z)
                sc.render.filepath = tmp
                bpy.ops.render.render(write_still=True)
                im = bpy.data.images.load(tmp)
                a = np.empty(im.size[0] * im.size[1] * im.channels, np.float32)
                im.pixels.foreach_get(a)
                a = a.reshape(im.size[1], im.size[0], im.channels)[pad:pad + px, pad:pad + px]
                bpy.data.images.remove(im)
                out[name][j * px:(j + 1) * px, i * px:(i + 1) * px] = a[:, :, 0] if name == "z" else a[:, :, :3]
        log("%s map: %d tile(s) (%.0f s)" % (name, nt * nt, time.time() - t0))
    vl.material_override = None
    try:
        os.remove(tmp)
    except OSError:
        pass
    bpy.data.objects.remove(co)
    return out, n, x0, y0, size


def save_image(rgb, path, fmt, quality=88):
    """rgb: N x N x 3 floats 0..1 written as an 8 bit file with no colour management."""
    n, m = rgb.shape[:2]
    rgba = np.ones((n, m, 4), np.float32)
    rgba[:, :, :3] = rgb
    im = bpy.data.images.new("pfbk_save", m, n, alpha=False, float_buffer=False)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(rgba.ravel())
    sc = bpy.context.scene
    sc.render.image_settings.file_format = fmt
    sc.render.image_settings.quality = quality
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    im.file_format = fmt
    im.filepath_raw = path
    im.save()
    bpy.data.images.remove(im)
    log("%s %dx%d: %.2f MB" % (os.path.basename(path), m, n, os.path.getsize(path) / 1e6))


def save_light(rel, path):
    """sqrt-encoded 8 bit JPEG: value = 2 * (byte / 255)^2, so shadows keep their steps."""
    save_image(np.sqrt(np.clip(rel / 2.0, 0.0, 1.0)), path, "JPEG", int(arg("jpeg", 80)))


def save_height(z, path):
    """Height in 1/64 m steps, high byte in red and low byte in green, a lossless PNG at half the map's resolution
    (sampled with nearest filtering on the page, so the packing survives)."""
    q = np.clip(np.round(z[1::2, 1::2] * 64.0), 0, 65535).astype(np.int32)
    rgb = np.zeros(q.shape + (3,), np.float32)
    rgb[:, :, 0] = (q >> 8) / 255.0
    rgb[:, :, 1] = (q & 255) / 255.0
    save_image(rgb, path, "PNG")


# ---------------------------------------------------------------- subdividing: a face, a triangle
def zlevels(z0, z1, cell):
    """Heights of the cuts of a wall: fine near the street (cell), coarser up the tower."""
    if z1 - z0 <= cell * 1.05:
        return np.array([z0, z1])
    zs, z = [z0], z0
    while z < z1 - 1e-6:
        step = cell if z < 30 else cell * 2 if z < 100 else cell * 3 if z < 250 else cell * 4
        z = min(z + step, z1)
        zs.append(z)
    if len(zs) > 2 and zs[-1] - zs[-2] < 0.35 * (zs[-2] - zs[-3]):
        zs.pop(-2)
    return np.array(zs)


def quad_grid(P, cell, roofcell, maxn):
    """P: 4 x 3 corners in order (bottom-left, bottom-right, top-right, top-left for a wall). -> (verts, tris)."""
    P = np.asarray(P, np.float64)
    e01, e32 = np.linalg.norm(P[1] - P[0]), np.linalg.norm(P[2] - P[3])
    e03, e12 = np.linalg.norm(P[3] - P[0]), np.linalg.norm(P[2] - P[1])
    wall = abs(P[3][2] - P[0][2]) > 1e-3 and abs(P[1][2] - P[0][2]) < 1e-3 and abs(P[2][2] - P[3][2]) < 1e-3
    c = cell if wall else roofcell
    nu = int(min(maxn, max(1, math.ceil(max(e01, e32) / c))))
    if wall:
        zl = zlevels(P[0][2], P[3][2], cell)
        v = (zl - P[0][2]) / (P[3][2] - P[0][2])
    else:
        nv = int(min(maxn, max(1, math.ceil(max(e03, e12) / c))))
        v = np.linspace(0.0, 1.0, nv + 1)
    u = np.linspace(0.0, 1.0, nu + 1)
    U, Vv = np.meshgrid(u, v)
    U, Vv = U.ravel()[:, None], Vv.ravel()[:, None]
    pts = (1 - Vv) * ((1 - U) * P[0] + U * P[1]) + Vv * ((1 - U) * P[3] + U * P[2])
    cols = nu + 1
    rows = len(v) - 1
    r, q = np.meshgrid(np.arange(rows), np.arange(nu), indexing="ij")
    a = (r * cols + q).ravel()
    b, cc, d = a + 1, a + 1 + cols, a + cols
    tris = np.concatenate([np.stack([a, b, cc], 1), np.stack([a, cc, d], 1)])
    return pts, tris


_BARY = {}


def tri_lattice(n):
    if n not in _BARY:
        ij = [(i, j) for j in range(n + 1) for i in range(n + 1 - j)]
        idx = {p: k for k, p in enumerate(ij)}
        T = []
        for j in range(n):
            for i in range(n - j):
                T.append((idx[(i, j)], idx[(i + 1, j)], idx[(i, j + 1)]))
                if i + j < n - 1:
                    T.append((idx[(i + 1, j)], idx[(i + 1, j + 1)], idx[(i, j + 1)]))
        B = np.array([[1 - (i + j) / n, i / n, j / n] for i, j in ij], np.float64)
        _BARY[n] = (B, np.array(T, np.int64))
    return _BARY[n]


def tri_grid(P, roofcell, maxn):
    P = np.asarray(P, np.float64)
    e = [np.linalg.norm(P[1] - P[0]), np.linalg.norm(P[2] - P[1]), np.linalg.norm(P[0] - P[2])]
    area = 0.5 * np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0]))
    n = int(min(maxn, max(1, math.ceil(max(math.sqrt(2.0 * area) / roofcell, max(e) / (4.0 * roofcell))))))
    B, T = tri_lattice(n)
    return B @ P, T


def refine_tris(P, N, cell0, maxn=12):
    """Triangles (T,3,3) with corner normals (T,3,3): any with an edge longer than its cell is cut into a lattice. The cell
    grows with height (a tower's light changes slowly): cell0 near the ground, +10 cm per metre up, 40 m at most."""
    cell = np.clip(cell0 + 0.10 * P[:, :, 2].mean(axis=1), cell0, 40.0)
    e = np.maximum.reduce([np.linalg.norm(P[:, 1] - P[:, 0], axis=1), np.linalg.norm(P[:, 2] - P[:, 1], axis=1), np.linalg.norm(P[:, 0] - P[:, 2], axis=1)])
    area = 0.5 * np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    nn = np.minimum(maxn, np.maximum(1, np.ceil(np.maximum(np.sqrt(2.0 * area) / cell, e / (3.0 * cell))))).astype(int)
    outP, outN, src = [], [], []
    for n in np.unique(nn):
        sel = np.nonzero(nn == n)[0]
        if n == 1:
            outP.append(P[sel])
            outN.append(N[sel])
            src.append(sel)
            continue
        B, T = tri_lattice(int(n))
        pts = np.einsum("vk,tkc->tvc", B, P[sel])
        nrm = np.einsum("vk,tkc->tvc", B, N[sel])
        nrm /= np.maximum(np.linalg.norm(nrm, axis=2, keepdims=True), 1e-9)
        outP.append(pts[:, T])
        outN.append(nrm[:, T])
        src.append(np.repeat(sel, len(T)))
    P2 = np.concatenate([x.reshape(-1, 3, 3) for x in outP])
    N2 = np.concatenate([x.reshape(-1, 3, 3) for x in outN])
    return P2, N2, np.concatenate(src)


def weld(P, N, extra=()):
    """Triangle soup (T,3,3) -> unique vertices (same place and same normal), indices. extra: per-triangle arrays carried along."""
    T = len(P)
    flat = P.reshape(-1, 3)
    nf = N.reshape(-1, 3)
    key = np.concatenate([np.round(flat * 200.0), np.round(nf * 20.0)], axis=1).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    return flat[first], nf[first], inv.reshape(T, 3), first // 3


# ---------------------------------------------------------------- buildings near the pin
def near_buildings(B, rb):
    """[(rec, centre)] of the buildings whose centre is inside rb."""
    near = []
    for r in getattr(B, "rec", []):
        kind, i = r[0], r[1]
        if kind == "b":
            cx, cy = B.params[i][0], B.params[i][1]
        else:
            fl = B.polys[i][10]
            cx, cy = sum(fl[0::2]) / (len(fl) / 2), sum(fl[1::2]) / (len(fl) / 2)
        if cx * cx + cy * cy <= rb * rb:
            near.append(r)
    return near


def build_city(B, near, cell):
    """Grid faces of every near building: vertex positions, triangles, colour, roof/glass/rnd per vertex."""
    Vs, Ts, Cs, As = [], [], [], []
    base = 0
    roofcell = max(cell * 1.5, 5.0)
    for kind, i, f0, f1 in near:
        for k in range(f0, f1):
            idx = B.f[k]
            P = np.array([B.v[j] for j in idx], np.float64)
            if len(idx) == 4:
                pts, tris = quad_grid(P, cell, roofcell, 60)
            elif len(idx) == 3:
                pts, tris = tri_grid(P, roofcell, 24)
            else:                                                         # an n-gon: fan it
                pts_l, tris_l, off = [], [], 0
                for t in range(1, len(idx) - 1):
                    p2, t2 = tri_grid(P[[0, t, t + 1]], roofcell, 24)
                    pts_l.append(p2)
                    tris_l.append(t2 + off)
                    off += len(p2)
                pts, tris = np.concatenate(pts_l), np.concatenate(tris_l)
            Vs.append(pts)
            Ts.append(tris + base)
            n = len(pts)
            Cs.append(np.tile(np.array(B.col[k], np.float32), (n, 1)))
            As.append(np.tile(np.array([B.roof[k], B.glass[k], B.rnd[k]], np.float32), (n, 1)))
            base += n
    return np.concatenate(Vs), np.concatenate(Ts), np.concatenate(Cs), np.concatenate(As)


def remove_city_faces(near):
    """Take the near buildings out of the 'city' object (their grid copies take over): no surface is there twice."""
    o = bpy.data.objects.get("city")
    if o is None:
        return False
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    gone = [bm.faces[k] for _, _, f0, f1 in near for k in range(f0, f1) if k < len(bm.faces)]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    return True


# ---------------------------------------------------------------- hand-built meshes
def mesh_triangles(o, dg):
    """World-space triangles (T,3,3), corner normals (T,3,3), material index (T) of an object's evaluated mesh."""
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    if not nt:
        ev.to_mesh_clear()
        return None
    vi = np.empty(nt * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", vi)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    mw = np.array(o.matrix_world, np.float64)
    co = co.reshape(-1, 3).astype(np.float64) @ mw[:3, :3].T + mw[:3, 3]
    P = co[vi].reshape(nt, 3, 3)
    sn = np.empty(nt * 9, np.float32)
    me.loop_triangles.foreach_get("split_normals", sn)
    N = sn.reshape(nt, 3, 3).astype(np.float64)
    nm = np.linalg.inv(mw[:3, :3]).T
    N = N @ nm.T
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    mi = np.empty(nt, np.int32)
    me.loop_triangles.foreach_get("material_index", mi)
    nmat = len(me.materials)
    ev.to_mesh_clear()
    return P, N, mi, nmat


def pack_u16(P, lo, hi):
    return np.round((P - lo) / np.maximum(hi - lo, 1e-6) * 65535.0).astype(np.uint16)


def smooth_light(T, L, iters=2):
    """Edge-preserving noise removal over the mesh: each vertex takes the mean of itself and its neighbours, a neighbour
    counting less the more its light differs (shadow edges stay). Lets a bake run with few samples."""
    n = len(L)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    i, j = e[:, 0], e[:, 1]
    L = L.astype(np.float64)
    for _ in range(iters):
        lm = L.mean(axis=1)
        d = np.abs(lm[i] - lm[j])
        w = np.exp(-(d / (0.04 + 0.12 * 0.5 * (lm[i] + lm[j]))) ** 2)
        wsum = np.ones(n) + np.bincount(i, w, n) + np.bincount(j, w, n)
        acc = L.copy()
        for c in range(3):
            acc[:, c] += np.bincount(i, w * L[j, c], n) + np.bincount(j, w * L[i, c], n)
        L = acc / wsum[:, None]
    return L.astype(np.float32)


class Bin:
    """The bake's binary file: arrays one after another, each on a 4 byte boundary."""

    def __init__(self):
        self.buf = bytearray()

    def put(self, a):
        while len(self.buf) % 4:
            self.buf.append(0)
        off = len(self.buf)
        self.buf.extend(np.ascontiguousarray(a).tobytes())
        return off


def group_record(bn, V, N, L, Tri, col=None, att=None):
    """One baked group: positions quantised to 16 bit inside its bounds, light 8 bit (sqrt of relative light / 2)."""
    lo, hi = V.min(axis=0), V.max(axis=0)
    g = {"nv": int(len(V)), "nt": int(len(Tri)), "lo": [float(x) for x in lo], "hi": [float(x) for x in hi]}
    q = pack_u16(V, lo, hi).astype(np.int32)                      # stored as steps from the previous vertex (wrapping): grids compress well
    g["pos"] = bn.put((np.diff(q, axis=0, prepend=np.zeros((1, 3), np.int32)) & 0xFFFF).astype(np.uint16))
    enc = np.round(np.sqrt(np.clip(L / 2.0, 0.0, 1.0)) * 255.0).astype(np.uint8)
    g["lit"] = bn.put(enc)
    g["idx"] = bn.put(np.diff(Tri.astype(np.int64).ravel(), prepend=0).astype(np.int32))      # steps from the previous index
    if N is not None:
        g["nrm"] = bn.put(np.round(np.clip(N, -1, 1) * 127.0).astype(np.int8))
    if col is not None:
        g["col"] = bn.put(np.round(np.clip(col, 0, 1) * 255.0).astype(np.uint8))
        a = np.zeros((len(att), 3), np.uint16)
        a[:, 0] = np.round(att[:, 0] * 255)           # roof
        a[:, 1] = np.round(np.clip(att[:, 1], 0, 1) * 255)    # glass
        a[:, 2] = np.round(np.clip(att[:, 2], 0, 1) * 65535)  # rnd
        g["att"] = bn.put(a)
    return g


# ---------------------------------------------------------------- the run
def run(sc, mp, B, trees, H):
    t0 = time.time()
    os.makedirs(out_dir(), exist_ok=True)
    rb = float(arg("r", mp.R))
    res = float(arg("res", cfg("bake.res", 0.5)))
    cell = float(arg("cell", cfg("bake.cell", 4.0)))
    vs = int(arg("samples", 128))
    do_ground, do_city = (arg(k, "1") == "1" for k in ("ground", "city"))
    # which hand-built meshes get light per vertex: the landmark (default), all of them, none, or the names in place.json bake.meshes.
    # Detail-rich neighbours (arcades, balconies, railings) look sooty at vertex resolution: they keep the real-time walls and take
    # the top-down maps on roofs, terraces and ground-level faces, which is what the maps are for.
    mm = arg("meshes", cfg("bake.meshes", "landmark"))
    do_meshes = mm not in ("0", "none", False)
    want = None if mm == "all" else set(mm) if isinstance(mm, list) else {o.name for o in pf.LANDMARK}
    log("radius %.0f m, ground %.2f m/px, wall cell %.1f m, %d samples" % (rb, res, cell, vs))
    alb = flatten_materials()
    scene_setup(sc)
    sun = bpy.data.objects.get("sun")
    bgn = next((n for n in (sc.world.node_tree.nodes if sc.world and sc.world.node_tree else []) if n.type == "BACKGROUND"), None)
    log("lights: sun %.2f W/m2 at %.1f deg, sky strength %s" % (sun.data.energy if sun else -1, math.degrees(math.asin(pf.sun_dir().z)),
        "%.3f" % bgn.inputs[1].default_value if bgn is not None else "-"))
    ref = probe(H)
    meta = {"version": 1, "el": float(pf.CFG["time"]["day"]["sun_elevation"]), "bearing": float(pf.CFG["time"]["day"]["sun_bearing"]),
            "weather": str(cfg("look.weather", "fair")), "ref": [float(x) for x in ref], "albedo": list(alb), "radius": rb,
            "clouds": float(cfg("look.clouds", 0.4))}
    if do_ground:
        maps, n, gx0, gy0, size = ortho_passes(sc, rb * 1.05, res, H, ["ground", "top", "z"])
        for k in ("ground", "top"):
            rel = maps[k] / np.array(alb, np.float32) / np.maximum(ref, 1e-6)
            c = rel.shape[0]
            lit = rel[c // 4:3 * c // 4, c // 4:3 * c // 4].reshape(-1, 3).mean(axis=1)
            log("%s light relative to open sun: p5 %.2f, p50 %.2f, p95 %.2f, max %.2f" % (k, np.percentile(lit, 5), np.percentile(lit, 50), np.percentile(lit, 95), lit.max()))
            save_light(rel, os.path.join(out_dir(), k + ".jpg"))
        save_height(maps["z"], os.path.join(out_dir(), "z.png"))
        meta["ground"] = {"file": "ground.jpg", "top": "top.jpg", "z": "z.png", "n": n, "x0": gx0, "y0": gy0, "size": size, "zscale": 64.0}
        del maps
    bn = Bin()
    dg = bpy.context.evaluated_depsgraph_get()
    bake_list = []
    # buildings: rebuilt as grids
    city = None
    if do_city and getattr(B, "rec", None):
        near = near_buildings(B, rb)
        log("city record: %d boxes, %d footprints in the scene, %d inside %.0f m" % (
            sum(1 for r in B.rec if r[0] == "b"), sum(1 for r in B.rec if r[0] == "p"), len(near), rb))
        o = bpy.data.objects.get("city")
        if o is not None and len(o.data.polygons) == len(B.f):
            V, Tri, Col, Att = build_city(B, near, cell)
            remove_city_faces(near)
            ob = link(bpy.data.objects.new("pfbk_city", np_mesh("pfbk_city", V, Tri)))
            bake_list.append(ob)
            city = (near, V, Tri, Col, Att, ob)
            log("city: %d buildings -> %d vertices, %d triangles" % (len(near), len(V), len(Tri)))
        else:
            log("city: the mesh does not match the building record, city skipped")
    # hand-built meshes
    objs = []
    jets = {j[0].name for j in pf.JETS if j[0] is not None}              # fountain jets: the page draws its own
    movers = pf.moving_objects()                                          # moving parts: the page draws its own, and their shadows are never baked in
    for o in movers:
        o.hide_render = True
    jets |= {o.name for o in movers}
    if do_meshes:
        for o in list(bpy.context.scene.objects):
            if o.type != "MESH" or o.name in SKIP or o.name.startswith(("ll", "life_", "pf_tmp", "pfbk_")) or not o.visible_get():
                continue
            if any(md.type == "NODES" for md in o.modifiers) or o.name in jets or o.name in GROUND_ONLY or (want is not None and o.name not in want):
                continue
            objs.append(o)
        for o in objs:
            info = mesh_triangles(o, dg)
            if info is None:
                continue
            P, N, mi, nmat = info
            if 0.5 * np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1).mean() < float(arg("minarea", 0.08)):
                continue                                                     # railings, jets, furniture: too fine for per-vertex light
            xy = P.reshape(-1, 3)[:, :2]
            if (xy.min(axis=0) > rb).any() or (xy.max(axis=0) < -rb).any():
                continue                                                     # a whole object outside the radius
            info = {"name": o.name, "ntri": int(len(P)), "ob": o}
            P2, N2, src = refine_tris(P, N, float(arg("mcell", 5.0)))
            mi2 = mi[src]
            groups = []
            for m in np.unique(mi2):
                s = mi2 == m
                Vv, Nn, Tr, first = weld(P2[s], N2[s])
                ob = link(bpy.data.objects.new("pfbk_" + o.name + "_%d" % m, np_mesh("pfbk_" + o.name, Vv, Tr)))
                bake_list.append(ob)
                groups.append({"mi": int(m), "ob": ob, "V": Vv, "N": Nn, "T": Tr})
            info["groups"] = groups
            info["nmat"] = nmat
            meta.setdefault("meshes", []).append(info)
        for info in meta.get("meshes", []):
            bpy.data.objects.remove(info["ob"], do_unlink=True)             # the bake copies replace the originals as occluders
        log("meshes: %d objects, %d bake groups" % (len(meta.get("meshes", [])), sum(len(i["groups"]) for i in meta.get("meshes", []))))
    # the bake
    if bake_list:
        bake_objects(bake_list, vs, "vertices")
    # collect
    if city:
        near, V, Tri, Col, Att, ob = city
        L = smooth_light(Tri, read_light(ob) / np.maximum(ref, 1e-6))
        g = group_record(bn, V, None, L, Tri, Col, Att)
        meta["city"] = {"group": g, "rb": rb, "boxes": [box_sig(B.params[i]) for k, i, a, b in near if k == "b"],
                        "polys": [poly_sig(B.polys[i]) for k, i, a, b in near if k == "p"]}
        log("city light relative: p5 %.2f p50 %.2f p95 %.2f" % tuple(np.percentile(L.mean(axis=1), (5, 50, 95))))
    ml = []
    for info in meta.get("meshes", []):
        gs = []
        for gr in info["groups"]:
            L = smooth_light(gr["T"], read_light(gr["ob"]) / np.maximum(ref, 1e-6))
            gs.append(dict(group_record(bn, gr["V"], gr["N"], L, gr["T"]), mi=gr["mi"]))
        ml.append({"name": info["name"], "ntri": info["ntri"], "nmat": info["nmat"], "groups": gs})
    meta["meshes"] = ml
    meta["bytes"] = len(bn.buf)
    with gzip.open(os.path.join(out_dir(), "bake.bin.gz"), "wb", 6) as f:
        f.write(bytes(bn.buf))
    json.dump(meta, open(os.path.join(out_dir(), "bake.json"), "w"), separators=(",", ":"))
    log("BAKED in %.0f s: %.1f MB raw, %.1f MB gz, ground %s" % (
        time.time() - t0, len(bn.buf) / 1e6, os.path.getsize(os.path.join(out_dir(), "bake.bin.gz")) / 1e6,
        "%.2f MB" % sum(os.path.getsize(os.path.join(out_dir(), f)) / 1e6 for f in ("ground.jpg", "top.jpg", "z.png")) if do_ground else "off"))


# ---------------------------------------------------------------- the page export reads the bake back
class Loaded:
    pass


def load(B):
    """The bake found in <project>/web/bake, matched against the scene that is being exported (None if there is none).
    Returns an object with skip_box / skip_poly (indices of the rows the baked city replaces), skip_mesh (object names),
    meta, bin (raw bytes), ground (jpeg bytes)."""
    p = os.path.join(out_dir(), "bake.json")
    if not os.path.exists(p) or arg("bake", "") == "0" or arg("nobake") == "1":
        return None
    meta = json.load(open(p))
    L = Loaded()
    L.meta = meta
    with gzip.open(os.path.join(out_dir(), "bake.bin.gz"), "rb") as f:
        L.bin = f.read()
    L.maps = {}
    for k, f in (("ground", "ground.jpg"), ("top", "top.jpg"), ("z", "z.png")):
        gp = os.path.join(out_dir(), f)
        if os.path.exists(gp) and "ground" in meta:
            L.maps[k] = open(gp, "rb").read()
    L.skip_box, L.skip_poly, L.skip_mesh = set(), set(), set()
    if meta.get("city"):
        bs = {tuple(s) for s in meta["city"]["boxes"]}
        ps = {tuple(s) for s in meta["city"]["polys"]}
        for i, q in enumerate(B.params):
            if tuple(box_sig(q)) in bs:
                L.skip_box.add(i)
        for i, q in enumerate(B.polys):
            if tuple(poly_sig(q)) in ps:
                L.skip_poly.add(i)
        pf.log("bake: city %d of %d baked boxes and %d of %d baked footprints found again in this scene" % (
            len(L.skip_box), len(bs), len(L.skip_poly), len(ps)))
        if len(L.skip_box) < len(bs) * 0.98 or len(L.skip_poly) < len(ps) * 0.98:
            # The render machine built a slightly different generic city (its shared random sequence drifted from this
            # machine's: x86 and ARM maths libraries differ in the last bit, and one changed branch shifts every later
            # draw). The baked city carries its own geometry, so show it as baked and leave out every local building
            # inside the bake's radius (the bake took them by distance alone), instead of dropping the baked light.
            rb = meta["city"].get("rb") or max([math.hypot(s[0], s[1]) for s in bs] + [math.hypot(s[0], s[1]) for s in ps]) + 0.05
            L.skip_box = {i for i, q in enumerate(B.params) if q[0] * q[0] + q[1] * q[1] <= rb * rb}
            L.skip_poly = set()
            for i, q in enumerate(B.polys):
                fl = q[10]
                cx, cy = sum(fl[0::2]) / (len(fl) / 2), sum(fl[1::2]) / (len(fl) / 2)
                if cx * cx + cy * cy <= rb * rb:
                    L.skip_poly.add(i)
            pf.log("bake: the city here differs from the baked one (%d boxes, %d footprints not found): the baked city is used "
                   "as built on the render machine; %d boxes and %d footprints inside %.0f m left out here" % (
                       len(bs) - len(set(map(tuple, (box_sig(B.params[i]) for i in L.skip_box))) & bs), len(ps) - len(set(map(tuple, (poly_sig(B.polys[i]) for i in L.skip_poly))) & ps),
                       len(L.skip_box), len(L.skip_poly), rb))
    keep = []
    for m in meta.get("meshes", []):
        o = bpy.data.objects.get(m["name"])
        if o is None:
            continue
        dg = bpy.context.evaluated_depsgraph_get()
        me = o.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        nt = len(me.loop_triangles)
        o.evaluated_get(dg).to_mesh_clear()
        if nt == m["ntri"]:
            keep.append(m)
            L.skip_mesh.add(m["name"])
        else:
            pf.log("bake: WARNING %s changed since the bake (%d triangles then, %d now): left real-time" % (m["name"], m["ntri"], nt))
    meta["meshes"] = keep
    return L


def attach(L, buf, meta_out, mat_info):
    """Append the baked data to the page's binary and describe it in the page's JSON."""
    base = len(buf)
    while base % 4:
        buf.append(0)
        base += 1
    buf.extend(L.bin)
    m = L.meta
    out = {"el": m["el"], "bearing": m["bearing"], "weather": m["weather"], "clouds": m.get("clouds", 0.4), "base": base}
    if L.maps:
        out["ground"] = dict(m["ground"])
        for k, data in L.maps.items():                              # the three top-down maps, one file each, right after the vertex data
            out["ground"][k + "_off"] = len(buf)
            out["ground"][k + "_len"] = len(data)
            buf.extend(data)
    if m.get("city"):
        out["city"] = m["city"]["group"]
    out["meshes"] = []
    for mm in m.get("meshes", []):
        o = bpy.data.objects.get(mm["name"])
        mats = o.data.materials if o else []
        gs = []
        for g in mm["groups"]:
            ma = mats[g["mi"]] if g["mi"] < len(mats) else None
            gs.append(dict(g, mat=mat_info(ma, mm["name"])))
        out["meshes"].append({"name": mm["name"], "groups": gs})
    meta_out["bake"] = out
    pf.log("bake: attached %.1f MB of baked light (top-down maps %.2f MB, %d city vertices, %d mesh groups)" % (
        len(L.bin) / 1e6, sum(len(x) for x in L.maps.values()) / 1e6, out.get("city", {}).get("nv", 0), sum(len(x["groups"]) for x in out["meshes"])))
