"""Uluru, Northern Territory, Australia, with Kata Tjuta on the western horizon.

Frame: metres, +x east, +y north, +z up, origin at the pin (-25.3448, 131.0370); z = 0 is the plain (863 - 348 = 515 m above
the sea). The shape is the Copernicus GLO-30 radar survey inside the outline OpenStreetMap draws (map/dem.npz, prep.py):
the cliffs are steepened (30 m cells round them off), then gullies, ribs, bedding grooves, hollows and fallen slabs are cut
in from what the licensed photos show. Those small forms are a likeness, not a survey.

Respect: Anangu ask that some places are not photographed, above all the north-east face from Kantju Gorge to Kuniya Piti.
That sector carries only the broad shape from the elevation data (no caves, no hollows, no fine detail) and no camera
looks at it closely. The climb closed on 26 October 2019: no climbing path, chain or person is on the rock."""
import math, os, random
import bmesh, bpy
import numpy as np
from mathutils import Vector
from mathutils import kdtree
import pf_core as pf

HERE = os.path.dirname(os.path.abspath(__file__))
D = np.load(os.path.join(HERE, "map", "dem.npz"))
X0, Y0, C = float(D["x0"]), float(D["y0"]), float(D["step"])
IN = D["inside"]
RING = [(float(a), float(b)) for a, b in D["ring"]]
NY, NX = IN.shape

STREET = (820.0, -645.0)          # the two low cameras on the southern base walk (place.json views)
CLOSE_AT = (420.0, -640.0)
SUNSET = (-3300.0, 1060.0)        # the car sunset viewing area, OSM (-3268, 1045)
HERO = (-3205.0, 1032.0)          # the hero camera (place.json)


# ---- noise -----------------------------------------------------------------------------------------------------------
def _hash(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 1274126177) & 0x7fffffff
    n = ((n ^ (n >> 13)) * 1103515245) & 0x7fffffff
    return (n ^ (n >> 16)) / float(0x7fffffff)


def noise(x, y, z=None, seed=0):
    """Value noise 0..1 on arrays."""
    z = np.zeros_like(x) if z is None else z
    i, j, k = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fy, fz = x - i, y - j, z - k
    fx, fy, fz = [t * t * (3 - 2 * t) for t in (fx, fy, fz)]
    out = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (fx if a else 1 - fx) * (fy if b else 1 - fy) * (fz if c else 1 - fz)
                out = out + w * _hash(i + a, j + b, k + c + seed * 131)
    return out


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- the height field (made by prep.py) -------------------------------------------------------------------------------
def heights():
    return D["h"].astype(float)


def grid_at(a, x, y):
    i = np.clip(((x - X0) / C).astype(int), 0, NX - 1)
    j = np.clip(((y - Y0) / C).astype(int), 0, NY - 1)
    return a[j, i]


def closed_solid(h):
    """The height field over the footprint, closed with walls and a floor: what the voxel remesh needs."""
    use = IN[:-1, :-1] & IN[1:, :-1] & IN[:-1, 1:] & IN[1:, 1:]
    verts, vid, faces = [], {}, []

    def v(i, j, top):
        k = (i, j, top)
        if k not in vid:
            vid[k] = len(verts)
            verts.append((X0 + i * C, Y0 + j * C, float(h[j, i]) if top else -7.0))
        return vid[k]

    for j, i in zip(*np.nonzero(use)):
        q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        faces.append([v(a, b, True) for a, b in q])
        faces.append([v(a, b, False) for a, b in q[::-1]])
        for (a, b), (c, e), (dj, di) in ((q[0], q[1], (-1, 0)), (q[1], q[2], (0, 1)), (q[2], q[3], (1, 0)), (q[3], q[0], (0, -1))):
            jj, ii = j + dj, i + di
            if not (0 <= jj < use.shape[0] and 0 <= ii < use.shape[1] and use[jj, ii]):
                faces.append([v(a, b, False), v(c, e, False), v(c, e, True), v(a, b, True)])
    return verts, faces


def arrays(me):
    n = len(me.vertices)
    co, no = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    me.vertex_normals.foreach_get("vector", no)
    return co.reshape(n, 3).astype(float), no.reshape(n, 3).astype(float)


def sensitive(x, y, no):
    """1 on the north-east face (Kantju Gorge round to Kuniya Piti): faces looking north to east on the north-east side."""
    face = sstep(0.1, 0.5, no[:, 0] * 0.5 + no[:, 1] * 0.866)
    side = sstep(-60, 120, (x + 300) * 0.5 + (y - 100) * 0.866)
    return face * side * sstep(-900, -650, x)


# ---- the sunset face ------------------------------------------------------------------------------------------------
FACE_W = (-0.956, 0.293)          # from the rock towards the sunset viewing area
FACE_R = (-0.293, -0.956)         # left to right across that face, as seen from there
_SM = []


def smooth_normals(x, y):
    """The way the rock faces at (x, y), from the height field blurred over 130 m: steady enough to cut parallel gullies."""
    if not _SM:
        a = heights()
        for ax in (0, 1, 0, 1, 0, 1):
            k = 13
            pad = [(k + 1, k) if i == ax else (0, 0) for i in range(2)]
            c = np.cumsum(np.pad(a, pad, mode="edge"), axis=ax)
            a = (np.take(c, np.arange(2 * k + 1, c.shape[ax]), axis=ax) - np.take(c, np.arange(0, c.shape[ax] - 2 * k - 1), axis=ax)) / (2 * k + 1)
        gy, gx = np.gradient(a, C)
        _SM.extend((gx, gy))
    gx, gy = grid_at(_SM[0], x, y), grid_at(_SM[1], x, y)
    L = np.hypot(gx, gy)
    return -gx / np.maximum(L, 1e-6), -gy / np.maximum(L, 1e-6), L


def west(x, y):
    nx, ny, slope = smooth_normals(x, y)
    return sstep(0.25, 0.65, nx * FACE_W[0] + ny * FACE_W[1]) * sstep(0.03, 0.12, slope) * sstep(-500, -850, x)


def gullies(co, no):
    """Deep, nearly parallel water gullies from the top of the sunset face to its foot: (move, how deep in the gully 0..1).
    Their number, depth and spacing are read from the photos, not surveyed."""
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    w = west(x, y) * sstep(0.96, 0.75, no[:, 2]) * sstep(2.0, 24.0, z) * (1 - sensitive(x, y, no))
    t = x * FACE_R[0] + y * FACE_R[1] + 9 * (noise(x / 90, y / 90, z / 55, 61) - 0.5) + 3 * (noise(x / 25, y / 25, z / 18, 62) - 0.5)
    on = w > 0.5
    lo, hi = np.percentile(t[on], 0.5), np.percentile(t[on], 99.5)
    rs = np.random.default_rng(34)
    N = 31
    gap = (hi - lo) / N
    deep, cut = np.zeros(len(co)), np.zeros(len(co))

    def one(centre, depth, half):
        d = t - centre
        u = np.abs(d) / np.where(d < 0, half * 0.55, half * 1.5)          # one wall steep, to hold its shadow
        p = np.clip(1 - u, 0, 1) ** 0.8
        np.maximum(cut, p * depth, out=cut)
        np.maximum(deep, p * np.minimum(depth / 20.0, 1.0), out=deep)

    for i in range(N):
        c = lo + gap * (i + 0.5 + rs.uniform(-0.38, 0.38))
        depth = rs.uniform(9.0, 23.0) * (1.25 if rs.random() < 0.18 else 1.0)
        half = gap * rs.uniform(0.24, 0.46)
        lean = rs.uniform(-0.04, 0.22)
        line = c + lean * (z - 130.0)
        one(line, depth, half)
        if rs.random() < 0.45:                                            # a side gully that joins it part of the way down
            join = rs.uniform(60.0, 190.0)
            off = gap * rs.uniform(0.45, 0.8) * (1 if rs.random() < 0.5 else -1)
            one(line + off * np.clip((z - join) / (300.0 - join), 0, 1), depth * 0.65 * sstep(join - 25, join + 25, z) , half * 0.7)
    return -cut * w, deep * w


def relief(co, no):
    """How far each vertex moves along its normal, and the gully strength used for the stains."""
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    steep = 1.0 - sstep(0.35, 0.85, no[:, 2])
    S = sensitive(x, y, no)
    wx = x + 14 * (noise(x / 60, y / 60, z / 90, 1) - 0.5)
    wy = y + 14 * (noise(x / 60, y / 60, z / 90, 2) - 0.5)

    def gully(period, seed, power=3.0):
        n = noise(wx / period, wy / period, z / (period * 9), seed)
        return np.clip(1 - np.abs(2 * n - 1) * 3.0, 0, 1) ** power          # thin deep lines, broad round ribs between

    big, mid, small = gully(82, 3, 2.0), gully(34, 4, 2.0), gully(15, 5, 2.0)
    butt = noise(wx / 140, wy / 140, None, 6) - 0.5
    d = steep * (butt * 22.0 - big * 19.0 - mid * 9.0 - small * 2.2 * (1 - S))
    # the beds stand almost on end and strike west-north-west: long parallel ribs over the top and down the end faces
    u = 0.5 * x + 0.866 * y + 22 * (noise(x / 260, y / 260, None, 7) - 0.5) + 5 * (noise(x / 50, y / 50, z / 50, 8) - 0.5)
    bed1 = np.clip(1 - np.abs(2 * noise(u / 34, u * 0 + 0.5, None, 9) - 1) * 2.6, 0, 1) ** 1.5
    bed2 = np.clip(1 - np.abs(2 * noise(u / 12.5, (x - y) / 420, None, 10) - 1) * 2.4, 0, 1)
    d -= (bed1 * 5.0 + bed2 * 1.8) * (0.55 + 0.45 * np.abs(no[:, 0] * 0.866 - no[:, 1] * 0.5)) * (1 - 0.5 * S)
    # flaked plates and the rounded, dimpled skin
    d += (noise(x / 23, y / 23, z / 40, 11) - 0.5) * 1.3 * (1 - 0.5 * S)
    d += (noise(x / 9, y / 9, z / 7, 12) - 0.5) * 0.6 * (1 - S)
    d *= (sstep(-1.0, 6.0, z) * 0.9 + 0.1) * (1 - 0.6 * west(x, y))
    d = np.where(z < 14, np.minimum(d, 2.0), d)                              # the walks at the foot stay clear
    g = np.maximum(big, np.maximum(mid, small * 0.8)) * steep
    return d, g, np.maximum(bed1, bed2 * 0.7), S


def caves(co, no, rng):
    """Hollows on the permitted southern and western faces: wave-shaped caves at the foot, honeycomb clusters higher."""
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    move, dark = np.zeros(len(co)), np.zeros(len(co))
    S = sensitive(x, y, no)
    ok = np.nonzero((no[:, 2] < 0.45) & (S < 0.02) & ((no[:, 1] < -0.25) | (no[:, 0] < -0.5)) & (z > 3))[0]
    low = ok[(z[ok] > 5) & (z[ok] < 16)]
    mid = ok[(z[ok] > 30) & (z[ok] < 190)]
    near = ok[((x[ok] - 620) ** 2 + (y[ok] + 500) ** 2 < 500 ** 2) & (z[ok] < 150)]

    def pick(pool, n, gap, taken):
        out = []
        for i in rng.permutation(pool):
            p = co[i]
            if all(np.linalg.norm(p - q) > gap for q in taken):
                taken.append(p)
                out.append(p)
                if len(out) == n:
                    break
        return out

    taken = []

    def bite(c, rx, rz, depth):
        i = np.nonzero((np.abs(x - c[0]) < rx) & (np.abs(y - c[1]) < rx) & (np.abs(z - c[2]) < rz))[0]
        if not len(i):
            return
        d = co[i] - c
        w = np.clip(1 - (d[:, 0] ** 2 + d[:, 1] ** 2) / rx ** 2 - d[:, 2] ** 2 / rz ** 2, 0, 1)
        move[i] = np.minimum(move[i], -depth * np.sqrt(w))
        dark[i] = np.maximum(dark[i], sstep(0.25, 0.75, w))

    for p in pick(low, 34, 110, taken):                       # long low caves with an overhanging lip
        bite(p, rng.uniform(12, 30), rng.uniform(5, 10), rng.uniform(5, 10))
    for p in pick(mid, 26, 120, taken):                       # clusters of round hollows
        for _ in range(int(rng.integers(3, 9))):
            bite(p + rng.normal(0, 9, 3) * (1, 1, 0.8), rng.uniform(4, 10), rng.uniform(4, 11), rng.uniform(2.5, 6))
    west = ok[(x[ok] < -800) & (no[ok, 0] < -0.5) & (z[ok] > 60) & (z[ok] < 220)]
    for p in pick(west, 5, 260, []):                          # groups of round holes on the sunset face
        for _ in range(9):
            bite(p + rng.normal(0, 14, 3) * (0.6, 1, 0.8), rng.uniform(4.5, 8), rng.uniform(3.5, 6.5), rng.uniform(4, 7))
    for p in pick(near, 24, 45, []):                          # honeycomb weathering where the close views look
        for _ in range(int(rng.integers(5, 14))):
            bite(p + rng.normal(0, 5.5, 3), rng.uniform(1.8, 4.2), rng.uniform(1.8, 4.5), rng.uniform(1.2, 3.0))
    return move, dark


# ---- materials -------------------------------------------------------------------------------------------------------
ROCK_NAMES = ["ul_red", "ul_orange", "ul_deep", "ul_wash", "ul_stain", "ul_black", "ul_grey", "ul_cave"]
TONES = {"ul_red": ((0.58, 0.122, 0.012), (0.50, 0.100, 0.011)), "ul_orange": ((0.68, 0.175, 0.016), (0.60, 0.142, 0.014)),
         "ul_deep": ((0.46, 0.085, 0.010), (0.38, 0.070, 0.009)), "ul_wash": ((0.35, 0.062, 0.012), (0.27, 0.050, 0.011)),
         "ul_stain": ((0.17, 0.036, 0.014), (0.125, 0.030, 0.014)), "ul_black": ((0.085, 0.028, 0.017), (0.060, 0.023, 0.016)),
         "ul_grey": ((0.40, 0.098, 0.028), (0.33, 0.082, 0.025)), "ul_cave": ((0.14, 0.032, 0.013), (0.09, 0.023, 0.010))}


def materials():
    out = []
    for n in ROCK_NAMES:
        lt, dk = TONES[n]
        out.append(pf.rock_mat(n, lt, dk, strata=0.0, stains=0.30, scale=0.24))
    return out


def paint(co, no, faces_c, gv, bedv, Sv, darkv):
    """A material for each face: dark water stains running down the gullies, grey lichen patches, deep red at the foot."""
    x, y, z = faces_c[:, 0], faces_c[:, 1], faces_c[:, 2]
    n = no
    steep = 1.0 - sstep(0.4, 0.85, n[:, 2])
    g, bed, S, dark = gv, bedv, Sv, darkv
    wx = x + 7 * (noise(x / 35, y / 35, z / 30, 21) - 0.5)
    wy = y + 7 * (noise(x / 35, y / 35, z / 30, 22) - 0.5)
    # streaks: narrow in plan, long in height
    s1 = noise(wx / 10, wy / 10, z / 260, 23)
    s2 = noise(wx / 24, wy / 24, z / 320, 24)
    fall = noise(x / 45, y / 45, z / 60, 25)
    wet = steep * (0.75 * s1 + 0.55 * s2 + 0.55 * g + 0.35 * (fall - 0.5))
    m = np.zeros(len(x), np.int32)
    tone = noise(x / 130, y / 130, z / 70, 26) + 0.25 * (noise(x / 22, y / 22, z / 22, 27) - 0.5)
    m[tone > 0.57] = 1
    m[tone < 0.40] = 2
    top = 1 - steep
    m[(top > 0.5) & (bed > 0.45)] = 2
    m[(top > 0.5) & (bed > 0.8) & (noise(x / 40, y / 40, None, 28) > 0.45)] = 3
    m[wet > 0.92] = 3
    m[wet > 1.04] = 4
    m[wet > 1.22] = 5
    grey = noise(x / 55, y / 55, z / 38, 29) + 0.35 * (noise(x / 12, y / 12, z / 9, 30) - 0.5)
    m[(grey > 0.80) & (m < 3)] = 6
    m[(z < 9 + 12 * noise(x / 30, y / 30, None, 31)) & (m < 3)] = 2
    m[(S > 0.5) & (m > 3)] = 3
    # the long black water marks that run from the gully heads to the ground
    rs = np.random.default_rng(12)
    heads = np.nonzero((g > 0.55) & (steep > 0.8) & (z > 70) & (S < 0.3))[0]
    taken = []
    for i in rs.permutation(heads):
        c = faces_c[i]
        if any((c[0] - p[0]) ** 2 + (c[1] - p[1]) ** 2 < 70 ** 2 for p in taken):
            continue
        taken.append(c)
        w = rs.uniform(4.0, 11.0)
        near_ = np.nonzero((np.abs(wx - c[0]) < 2 * w) & (np.abs(wy - c[1]) < 2 * w) & (z < c[2]) & (steep > 0.4))[0]
        dist = np.hypot(wx[near_] - c[0], wy[near_] - c[1])
        taper = 0.45 + 0.55 * np.clip((c[2] - z[near_]) / 60.0, 0, 1)
        m[near_[dist < 1.7 * w * taper]] = 4
        m[near_[dist < 0.8 * w * taper]] = 5
        if len(taken) >= 120:
            break
    m[dark > 0.62] = 7
    return m


def paint_object(o, fields):
    me = o.data
    co, no = arrays(me)
    nf = len(me.polygons)
    fc, fn = np.empty(nf * 3, np.float32), np.empty(nf * 3, np.float32)
    me.polygons.foreach_get("center", fc)
    me.polygons.foreach_get("normal", fn)
    fc, fn = fc.reshape(nf, 3).astype(float), fn.reshape(nf, 3).astype(float)
    vn = np.empty(nf * 3, np.int32)
    me.polygons.foreach_get("vertices", vn)
    vn = vn.reshape(nf, 3)
    g, bed, S, dark, gd = [a[vn].mean(axis=1) for a in fields(co, no)]
    mi = paint(co, fn, fc, g, bed, S, dark)
    mi[(gd > 0.38) & (mi < 3)] = 2
    mi[(gd > 0.62) & (mi < 4)] = 3
    me.polygons.foreach_set("material_index", mi)
    me.polygons.foreach_set("use_smooth", np.ones(nf, bool))
    me.update()


# ---- the rock --------------------------------------------------------------------------------------------------------
def modify(o, kind, **k):
    mod = o.modifiers.new("m", kind)
    for a, b in k.items():
        setattr(mod, a, b)
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    o.modifiers.clear()
    old = o.data
    o.data = new
    bpy.data.meshes.remove(old)


def set_co(me, co):
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()


def rock(mats):
    rng = np.random.default_rng(1871)
    h = heights()
    verts, faces = closed_solid(h)
    me = bpy.data.meshes.new("ul_rock")
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new("ul_rock", me)
    bpy.context.scene.collection.objects.link(o)
    modify(o, "REMESH", mode="VOXEL", voxel_size=4.0)
    co, no = arrays(o.data)
    # smooth the voxel steps first, then cut
    move, g, bed, S = relief(co, no)
    set_co(o.data, co + no * move[:, None])
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(v.co.z for v in f.verts) < -2.5], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    n = len(o.data.polygons)
    modify(o, "DECIMATE", ratio=min(1.0, 135000.0 / n))
    # finer where the low cameras look, then the hollows
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for limit, rad in ((6.0, 440.0), (3.6, 270.0)):
        edges = [e for e in bm.edges if e.calc_length() > limit and (
            math.hypot((e.verts[0].co.x + e.verts[1].co.x) / 2 - 620, (e.verts[0].co.y + e.verts[1].co.y) / 2 + 470) < rad)
            and (e.verts[0].co.z + e.verts[1].co.z) / 2 < 170]
        bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for limit in (11.0, 7.5):
        xy = np.array([((e.verts[0].co.x + e.verts[1].co.x) / 2, (e.verts[0].co.y + e.verts[1].co.y) / 2) for e in bm.edges])
        long_ = np.array([e.calc_length() > limit for e in bm.edges])
        face = west(xy[:, 0], xy[:, 1]) > 0.15
        edges = [e for e, a, b in zip(bm.edges, long_, face) if a and b]
        bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    co, no = arrays(o.data)
    gm, gd = gullies(co, no)
    nx_, ny_, _s = smooth_normals(co[:, 0], co[:, 1])
    push = np.stack([nx_ * 0.88, ny_ * 0.88, np.full(len(co), 0.47)], axis=1)
    set_co(o.data, co + push * gm[:, None])
    co, no = arrays(o.data)
    move, dark = caves(co, no, rng)
    near = sstep(520, 330, np.hypot(co[:, 0] - 620, co[:, 1] + 470))
    fine = (noise(co[:, 0] / 4.5, co[:, 1] / 4.5, co[:, 2] / 3.5, 13) - 0.5) * 0.9 * near * (co[:, 2] > 4)
    # horizontal part only below the top, so a cave does not sink the summit
    set_co(o.data, co + no * (move + fine)[:, None])
    o.data.materials.clear()
    for m in mats:
        o.data.materials.append(m)

    def fields(c, n_):
        _, g, bed, S = relief(c, n_)
        return g, bed, S, dark, gd

    co_after = arrays(o.data)[0]
    paint_object(o, fields)
    pf.log("ul_rock: %d triangles, top %.1f m" % (len(o.data.polygons), co_after[:, 2].max()))
    return o, h


# ---- slabs fallen at the foot ----------------------------------------------------------------------------------------
def near_ways(mp):
    pts = []
    for r in mp.roads:
        p = r["p"] if isinstance(r, dict) else r[0]
        for a, b in zip(p, p[1:]):
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 3))
            pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    t = kdtree.KDTree(len(pts))
    for i, (x, y) in enumerate(pts):
        t.insert((x, y, 0.0), i)
    t.balance()
    return lambda x, y: t.find((x, y, 0.0))[2]


# placed by rule, not surveyed
def slabs(mats, ways, rng):
    bm = bmesh.new()
    ico = bmesh.new()
    bmesh.ops.create_icosphere(ico, subdivisions=1, radius=1.0)
    ico.verts.ensure_lookup_table()
    base = [v.co.copy() for v in ico.verts]
    tris = [[v.index for v in f.verts] for f in ico.faces]
    ico.free()
    n = len(RING)
    per = sum(math.dist(RING[i], RING[(i + 1) % n]) for i in range(n))
    want, count = 750, 0
    for i in range(n):
        a, b = RING[i], RING[(i + 1) % n]
        L = math.dist(a, b)
        tx, ty = (b[0] - a[0]) / (L or 1), (b[1] - a[1]) / (L or 1)
        nx, ny = ty, -tx
        if grid_at(IN.astype(float), np.array([a[0] + nx * 12]), np.array([a[1] + ny * 12]))[0] > 0.5:
            nx, ny = -nx, -ny
        for _ in range(int(want * L / per + rng.random())):
            t = rng.random()
            out = abs(rng.normal(0, 7)) - 1.0
            x, y = a[0] + tx * L * t + nx * out, a[1] + ty * L * t + ny * out
            if sensitive(np.array([x]), np.array([y]), np.array([[nx, ny, 0.0]]))[0] > 0.3:
                continue
            s = min(1.2 + rng.gamma(1.6, 1.3), 5.0) * (0.7 if out > 8 else 1.0)
            if ways(x, y) < s + 3.5:
                continue
            sx, sy, sz = s * rng.uniform(0.7, 1.5), s * rng.uniform(0.6, 1.1), s * rng.uniform(0.35, 0.8)
            ang = rng.uniform(0, 6.28)
            ca, sa = math.cos(ang), math.sin(ang)
            mat = int(rng.choice([0, 2, 2, 3, 6], p=[0.3, 0.3, 0.15, 0.15, 0.1]))
            tilt = rng.uniform(-0.35, 0.35)
            vs = []
            for c in base:
                k = 1 + rng.uniform(-0.28, 0.28)
                px = max(-0.75, min(0.75, c.x)) * sx * k
                py = max(-0.75, min(0.75, c.y)) * sy * k
                pz = max(-0.65, min(0.65, c.z)) * sz * k + px * tilt * 0.4
                vs.append(bm.verts.new((x + px * ca - py * sa, y + px * sa + py * ca, pz + sz * 0.35)))
            for t3 in tris:
                bm.faces.new([vs[k] for k in t3]).material_index = mat
            count += 1
    pf.mesh_obj("ul_slabs", bm, mats, smooth=False)
    pf.log("ul_slabs: %d blocks" % count)


# ---- Kata Tjuta ------------------------------------------------------------------------------------------------------
def kata_tjuta():
    K = np.load(os.path.join(HERE, "map", "katatjuta.npz"))
    z = K["z"].astype(float)
    x0, y0, st = float(K["x0"]), float(K["y0"]), float(K["step"])
    use = z > 0
    use = use | np.roll(use, 1, 0) | np.roll(use, -1, 0) | np.roll(use, 1, 1) | np.roll(use, -1, 1)
    m = [pf.rock_mat("kt_rock", (0.34, 0.090, 0.040), (0.25, 0.065, 0.032), strata=0.0, stains=0.35, scale=5.0),
         pf.rock_mat("kt_shade", (0.22, 0.058, 0.030), (0.16, 0.045, 0.026), strata=0.0, stains=0.3, scale=5.0)]
    bm = bmesh.new()
    vid = {}

    def v(i, j):
        if (i, j) not in vid:
            x, y = x0 + i * st, y0 + j * st
            vid[(i, j)] = bm.verts.new((x, y, z[j, i] if z[j, i] > 0 else -6.0))
        return vid[(i, j)]

    ny, nx = z.shape
    for j in range(ny - 1):
        for i in range(nx - 1):
            if use[j:j + 2, i:i + 2].any() and (z[j:j + 2, i:i + 2] > 0).any():
                f = bm.faces.new((v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)))
                f.material_index = int(noise(np.array([(x0 + i * st) / 160.0]), np.array([(y0 + j * st) / 160.0]), None, 41)[0] > 0.62)
    pf.mesh_obj("kt_domes", bm, m, smooth=True)
    pf.log("kt_domes: top %.0f m above the plain" % z.max())


# ---- the ground: dunes, spinifex cover, green belts (all placed by rule) ----------------------------------------------
def ground_mats():
    M = lambda n, c: pf.simple_mat(n, c, 0.97)
    return [M("gr_sand_red", (0.45, 0.103, 0.028)), M("gr_sand_crest", (0.49, 0.118, 0.030)), M("gr_spin", (0.36, 0.155, 0.045)),
            M("gr_olive", (0.25, 0.130, 0.040)), M("gr_belt", (0.075, 0.095, 0.032)), M("gr_creek", (0.060, 0.085, 0.030))]


DUNE_U = (-0.966, 0.259)          # the ridges run west-north-west
LOW_CAMS = (HERO, STREET, CLOSE_AT)


def make_dunes(ways):
    """Long low sand ridges, about 330 m apart. Returns height(x, y) for whatever stands on them."""
    rs = np.random.default_rng(91)
    ux, uy = DUNE_U
    vx, vy = -uy, ux
    mats = ground_mats()
    bm = bmesh.new()
    samples = []
    section = ((-1.0, 0.0, 0), (-0.45, 0.62, 0), (0.0, 1.0, 1), (0.22, 0.6, 1), (0.6, 0.0, 0))
    for k in range(-13, 14):
        base, w, top = k * 330 + rs.uniform(-80, 80), rs.uniform(34, 62), rs.uniform(2.6, 5.5)
        prev = None
        for i, t in enumerate(np.arange(-4700, 4701, 45.0)):
            off = base + 70 * float(noise(np.array([t / 520.0]), np.array([k * 3.7]), None, 71)[0] - 0.5) * 2
            x, y = ux * t + vx * off, uy * t + vy * off
            amp = top * float(sstep(0.36, 0.62, noise(np.array([t / 380.0]), np.array([k * 5.1]), None, 72))[0])
            i_, j_ = int((x - X0) / C), int((y - Y0) / C)
            if 0 <= i_ < NX and 0 <= j_ < NY:
                amp *= float(sstep(150, 420, D["outd"][j_, i_]))
            amp *= float(sstep(4700, 4300, math.hypot(x, y))) * min(1.0, max(0.0, (ways(x, y) - w - 8) / 40.0))
            amp *= min(1.0, max(0.0, (min(math.hypot(x - a, y - b) for a, b in LOW_CAMS) - 450) / 300.0))
            row = None
            if amp > 0.15:
                wt = w * min(1.0, max(0.08, amp / 2.5))
                row = [bm.verts.new((x + vx * o * wt, y + vy * o * wt, 0.02 + h * amp)) for o, h, _ in section]
                samples.append((x, y, amp, w))
            if prev and row:
                for q in range(4):
                    f = bm.faces.new((prev[q], row[q], row[q + 1], prev[q + 1]))
                    f.material_index = 1 if q in (1, 2) else 0
                    if f.normal.z < 0:
                        pass
            prev = row
    bm.normal_update()
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.z < 0])
    pf.mesh_obj("gr_dunes", bm, mats, smooth=True)
    t = kdtree.KDTree(len(samples))
    for n, q in enumerate(samples):
        t.insert((q[0], q[1], 0.0), n)
    t.balance()

    def height(x, y):
        co, n, d = t.find((x, y, 0.0))
        if n is None:
            return 0.0
        sx, sy, amp, w = samples[n]
        if d > w * 1.3:
            return 0.0
        o = ((x - sx) * vx + (y - sy) * vy) / w
        return amp * float(np.interp(o, [s[0] for s in section], [s[1] for s in section]))
    return height


def outside(x, y):
    """Metres outside the rock's outline, negative inside."""
    i, j = (x - X0) / C, (y - Y0) / C
    if 0 <= i < NX - 1 and 0 <= j < NY - 1:
        return -1.0 if IN[int(j), int(i)] else float(D["outd"][int(j), int(i)])
    return 999.0


def ground_cover(mp, ways, dune):
    """Ragged flat patches a hand above the sand: spinifex country, the green belt the run-off feeds, the dry creeks."""
    rs = np.random.default_rng(17)
    mats = ground_mats()
    bm = bmesh.new()
    ux, uy = DUNE_U

    def blob(x, y, along, across, mat, lift, sides=13):
        if ways(x, y) < across + 3.0 or outside(x, y) < across * 0.5 + 4:
            return
        vs = []
        a0 = rs.uniform(0, 6.283)
        z = lift + rs.uniform(0, 0.04)
        for i in range(sides):
            a = a0 + i * 6.283 / sides
            k = rs.uniform(0.74, 1.22)
            p, q = math.cos(a) * along * k, math.sin(a) * across * k
            px, py = x + p * ux - q * uy, y + p * uy + q * ux
            vs.append(bm.verts.new((px, py, dune(px, py) + z)))
        bm.faces.new(vs).material_index = mat

    # spinifex country between the ridges
    n = 0
    while n < 6000:
        x, y = rs.uniform(-4600, 4600), rs.uniform(-4600, 4600)
        if math.hypot(x, y) > 4600:
            continue
        n += 1
        m = int(rs.choice([2, 3, 0], p=[0.58, 0.30, 0.12]))
        L = rs.uniform(14, 60)
        blob(x, y, L, L * rs.uniform(0.18, 0.40), m, {2: 0.07, 3: 0.12, 0: 0.17}[m])
    # the green belt round the foot, fed by the water off the rock
    jj, ii = np.nonzero((D["outd"] > 12) & (D["outd"] < 170) & ~IN)
    for k in rs.choice(len(jj), 2600, replace=False):
        x, y = X0 + ii[k] * C, Y0 + jj[k] * C
        if min(math.hypot(x - a, y - b) for a, b in (STREET, CLOSE_AT)) < 150:
            continue
        far_ = float(D["outd"][jj[k], ii[k]])
        if far_ > 60 and noise(np.array([x / 130.0]), np.array([y / 130.0]), None, 73)[0] < 0.42:
            continue
        r = rs.uniform(7, 21) * (1.0 if far_ < 90 else 0.7)
        blob(float(x), float(y), r, r * rs.uniform(0.4, 0.75), 4 if rs.random() < 0.6 else 3, 0.22, 8)
    # the mapped creeks
    for w in mp.waterways:
        p = w["p"] if isinstance(w, dict) else w[0]
        for a, b in zip(p, p[1:]):
            for i in range(int(math.dist(a, b) / 9) + 1):
                t = i / (int(math.dist(a, b) / 9) + 1)
                x, y = a[0] + (b[0] - a[0]) * t + rs.normal(0, 7), a[1] + (b[1] - a[1]) * t + rs.normal(0, 7)
                blob(x, y, rs.uniform(11, 24), rs.uniform(8, 17), 5, 0.27, 8)
    pf.log("gr_cover: %d patches" % len(bm.faces))
    pf.mesh_obj("gr_cover", bm, mats, smooth=False)


# ---- desert plants ---------------------------------------------------------------------------------------------------
# A few plant models, each built once and drawn many times: the page instances anything handed to pf.RIDES, and these
# ride at speed 0.
class Veg:
    def __init__(self):
        M = lambda n, c: pf.simple_mat(n, c, 0.95)
        self.mats = [M("veg_spinifex_straw", (0.66, 0.40, 0.08)), M("veg_spinifex_green", (0.26, 0.29, 0.11)),
                     M("veg_spinifex_pale", (0.70, 0.55, 0.23)), M("veg_mulga", (0.085, 0.120, 0.042)),
                     M("veg_bush_grey", (0.31, 0.37, 0.27)), M("veg_oak", (0.040, 0.075, 0.030)),
                     M("veg_wood", (0.065, 0.036, 0.022)), M("veg_bush_green", (0.13, 0.21, 0.045)),
                     M("veg_core_straw", (0.46, 0.30, 0.085)), M("veg_core_green", (0.20, 0.235, 0.11))]
        self.rng = random.Random(77)
        self.meshes, self.riders, self.tris = {}, [], {}

    def tri(self, bm, a, b, c, m):
        bm.faces.new((bm.verts.new(a), bm.verts.new(b), bm.verts.new(c))).material_index = m

    def dome(self, bm, c, r, h, sides, m):
        """A ragged low dome: the solid heart of a hummock or a bush."""
        g = self.rng
        a0 = g.uniform(0, 6.283)
        ring = [[(c[0] + math.cos(a0 + (i + k * 0.5) * 6.283 / sides) * r * f * g.uniform(0.8, 1.15),
                  c[1] + math.sin(a0 + (i + k * 0.5) * 6.283 / sides) * r * f * g.uniform(0.8, 1.15), c[2] + h * z * g.uniform(0.85, 1.15))
                 for i in range(sides)] for k, (f, z) in enumerate(((1.0, 0.0), (0.74, 0.68)))]
        top = (c[0], c[1], c[2] + h)
        for i in range(sides):
            j = (i + 1) % sides
            self.tri(bm, ring[0][i], ring[0][j], ring[1][i], m)
            self.tri(bm, ring[0][j], ring[1][j], ring[1][i], m)
            self.tri(bm, ring[1][i], ring[1][j], top, m)

    def hummock(self, bm, c, s, m, blades, sides=7):
        """Spinifex: a rounded mound bristling with thin blades."""
        g = self.rng
        self.dome(bm, c, s * 0.33, s * 0.27, sides, 9 if m == 1 else 8)
        for _ in range(blades):
            a, e = g.uniform(0, 6.283), math.asin(g.uniform(0.08, 0.99))
            ca, sa, ce = math.cos(a), math.sin(a), math.cos(e)
            p = (c[0] + ca * ce * s * 0.30, c[1] + sa * ce * s * 0.30, c[2] + math.sin(e) * s * 0.26)
            L = s * g.uniform(0.40, 0.80)
            tip = (p[0] + ca * ce * L, p[1] + sa * ce * L, p[2] + math.sin(e) * L)
            w = 0.012 + 0.012 * s if blades > 30 else 0.09 * s
            self.tri(bm, (p[0] - sa * w, p[1] + ca * w, p[2]), (p[0] + sa * w, p[1] - ca * w, p[2]), tip, m)

    def tussock(self, bm, c, h, m, blades):
        g = self.rng
        for _ in range(blades):
            a, lean = g.uniform(0, 6.283), g.uniform(0.05, 0.75)
            ca, sa = math.cos(a), math.sin(a)
            bx, by = c[0] + ca * h * 0.18 * g.random(), c[1] + sa * h * 0.18 * g.random()
            L = h * g.uniform(0.6, 1.15)
            mid = (bx + ca * math.sin(lean) * L * 0.6, by + sa * math.sin(lean) * L * 0.6, c[2] + math.cos(lean) * L * 0.65)
            tip = (bx + ca * math.sin(lean * 1.9) * L, by + sa * math.sin(lean * 1.9) * L, c[2] + math.cos(lean * 1.4) * L)
            w = 0.012 + 0.008 * h
            self.tri(bm, (bx - sa * w, by + ca * w, c[2]), (bx + sa * w, by - ca * w, c[2]), mid, m)
            self.tri(bm, (mid[0] - sa * w * 0.6, mid[1] + ca * w * 0.6, mid[2]), (mid[0] + sa * w * 0.6, mid[1] - ca * w * 0.6, mid[2]), tip, m)

    def leaves(self, bm, c, rx, rz, n, leaf, m):
        g = self.rng
        for _ in range(n):
            while True:
                p = Vector((g.uniform(-1, 1), g.uniform(-1, 1), g.uniform(-1, 1)))
                if 0.25 <= p.length <= 1:
                    break
            q = Vector((c[0] + p.x * rx, c[1] + p.y * rx, c[2] + p.z * rz))
            d = [Vector((g.uniform(-1, 1), g.uniform(-1, 1), g.uniform(-1, 1))).normalized() * leaf for _ in range(3)]
            self.tri(bm, q + d[0], q + d[1], q + d[2], m)

    def bush(self, bm, c, r, m, n):
        self.dome(bm, c, r * 0.48, r * 0.42, 7, 9 if m == 4 else 3)
        self.leaves(bm, (c[0], c[1], c[2] + r * 0.62), r, r * 0.62, n, r * 0.095 if n > 40 else r * 0.26, m)

    def stem(self, bm, p, q, w):
        p, q = Vector(p), Vector(q)
        u = (q - p).orthogonal().normalized()
        v = (q - p).cross(u).normalized()
        ring = lambda c, k: [bm.verts.new(c + (u * math.cos(a) + v * math.sin(a)) * k) for a in (0, 2.09, 4.19)]
        a, b = ring(p, w), ring(q, w * 0.55)
        for i in range(3):
            bm.faces.new((a[i], a[(i + 1) % 3], b[(i + 1) % 3], b[i])).material_index = 6

    def proto(self, name, draw):
        bm = bmesh.new()
        draw(bm)
        me = bpy.data.meshes.new("veg_" + name)
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(m)
        self.meshes[name] = me

    def protos(self):
        g = self.rng

        def plant(bm, c, near):
            k = g.random()
            if k < 0.22:
                self.hummock(bm, c, g.uniform(0.7, 1.15), 1, 120 if near else 14, 7 if near else 5)
            elif k < 0.62:
                self.hummock(bm, c, g.uniform(0.6, 1.0), 0 if g.random() < 0.6 else 2, 120 if near else 14, 7 if near else 5)
            elif k < 0.86:
                if near:
                    self.tussock(bm, c, g.uniform(0.65, 1.05), 2 if g.random() < 0.5 else 0, 70)
                else:
                    self.hummock(bm, c, g.uniform(0.6, 0.9), 2, 14, 5)
            else:
                self.bush(bm, c, g.uniform(0.55, 0.95), 4 if g.random() < 0.65 else 7, 190 if near else 16)

        for v in range(7):                       # three plants close together, every blade
            def draw(bm, v=v):
                a = g.uniform(0, 6.283)
                for i in range(3):
                    plant(bm, (math.cos(a + i * 2.1) * 0.95, math.sin(a + i * 2.1) * 0.95, -0.03), True)
            self.proto("near%d" % v, draw)
        for v in range(5):                       # a ten-metre patch for the middle distance
            def draw(bm, v=v):
                for i in range(3):
                    for j in range(3):
                        plant(bm, (i * 3.2 - 3.2 + g.uniform(-1.2, 1.2), j * 3.2 - 3.2 + g.uniform(-1.2, 1.2), -0.03), False)
            self.proto("patch%d" % v, draw)
        for v in range(4):
            def draw(bm, v=v):
                s = (2.6, 3.4, 4.4, 5.4)[v]
                for i in range(3):
                    a = i * 2.1 + g.uniform(-0.4, 0.4)
                    top = (math.cos(a) * s * 0.3, math.sin(a) * s * 0.3, s * g.uniform(0.62, 0.85))
                    self.stem(bm, (0, 0, -0.1), top, 0.045 * s)
                    self.leaves(bm, top, s * 0.36, s * 0.22, 38, 0.085 * s, 3 if v % 2 else 4 if v == 2 else 7)
            self.proto("mulga%d" % v, draw)
        for v in range(3):                       # desert oak: a dark trunk and heavy drooping needles
            def draw(bm, v=v):
                s = (7.0, 8.5, 10.5)[v]
                self.stem(bm, (0, 0, -0.2), (0, 0, s * 0.75), 0.035 * s)
                for i in range(8):
                    a, h = g.uniform(0, 6.283), 0.48 + 0.065 * i
                    c = (math.cos(a) * s * 0.17, math.sin(a) * s * 0.17, s * h)
                    self.stem(bm, (0, 0, s * h * 0.8), c, 0.012 * s)
                    for _ in range(55):
                        q = Vector((c[0] + g.gauss(0, 0.07) * s, c[1] + g.gauss(0, 0.07) * s, c[2] + g.gauss(0, 0.05) * s))
                        e = Vector((g.uniform(-1, 1), g.uniform(-1, 1), 0)).normalized() * 0.016 * s
                        self.tri(bm, q - e, q + e, q + Vector((0, 0, -0.12 * s)), 5)
            self.proto("oak%d" % v, draw)

    def put(self, name, x, y, z):
        a = self.rng.uniform(-3.14, 3.14)
        o = bpy.data.objects.new("veg_%s_i%d" % (name, len(self.riders)), self.meshes[name])
        bpy.context.scene.collection.objects.link(o)
        o.location, o.rotation_euler = (x, y, z), (0, 0, a)
        o["pf_fx"] = 1
        x, y, z = round(x, 1), round(y, 1), round(z, 2)
        self.riders.append(dict(o=o, path=[(x, y, z), (x + 0.1, y, z)], cum=[0.0, 0.1], len=0.1, mode="loop", speed=0.0, s0=0.0, ramp=1.0,
                                dwell=0.0, yaw=round(a, 2), roll=0.0, off=None, rock=[], bob=(0, 1, 0), water=False, summer=False))


def plants(mp, ways, dune):
    V = Veg()
    V.protos()
    rs = np.random.default_rng(5)
    g = V.rng

    def place(name, x, y, clear):
        if outside(x, y) < clear or ways(x, y) < clear + 0.6:
            return False
        V.put(name, float(x), float(y), pf.gz(x, y) + dune(x, y))
        return True

    taken = []

    def sector(cam, to, half, r0, r1, gap, names, clear):
        """A jittered grid of plants over the ground a camera sees, thinning nothing."""
        b = math.atan2(to[1] - cam[1], to[0] - cam[0])
        xs = np.arange(cam[0] - r1, cam[0] + r1, gap)
        ys = np.arange(cam[1] - r1, cam[1] + r1, gap)
        n = 0
        for x0 in xs:
            for y0 in ys:
                x, y = x0 + rs.uniform(-0.38, 0.38) * gap, y0 + rs.uniform(-0.38, 0.38) * gap
                d = math.hypot(x - cam[0], y - cam[1])
                if not r0 <= d < r1 or abs((math.atan2(y - cam[1], x - cam[0]) - b + math.pi) % (2 * math.pi) - math.pi) > half:
                    continue
                if any(math.hypot(x - c[0], y - c[1]) < rr for c, rr in taken):
                    continue
                n += place(names[int(rs.integers(len(names)))], x, y, clear)
        return n

    near, patch = ["near%d" % i for i in range(7)], ["patch%d" % i for i in range(5)]
    hero_to = (-423.0, -91.0)
    # the sunset foreground, the base walk and the ground before the close camera
    n1 = sector(HERO, hero_to, 0.52, 14, 95, 2.35, near, 2.0)
    n2 = sector(HERO, hero_to, 0.48, 95, 420, 9.0, patch, 5.5)
    n3 = sector(HERO, hero_to, 0.46, 420, 1000, 17.0, patch, 7.0)
    n4 = sector(STREET, (640.0, -470.0), 1.05, 3.4, 14, 3.0, near, 2.2) + sector(STREET, (640.0, -470.0), 1.05, 14, 45, 2.0, near, 1.9)
    n5 = sector(STREET, (640.0, -470.0), 1.0, 45, 130, 9.0, patch, 5.5)
    taken.append((STREET, 130.0))
    n6 = sector(CLOSE_AT, (380.0, -520.0), 0.9, 4, 30, 2.4, near, 1.9)
    n7 = sector((520.0, -960.0), (380.0, -520.0), 0.66, 12, 110, 1.95, near, 1.9)
    n8 = sector((520.0, -960.0), (380.0, -520.0), 0.70, 110, 330, 7.5, patch, 5.5)
    pf.log("veg: clumps hero %d, mid %d, far %d; walk %d + %d; close %d %d %d" % (n1, n2, n3, n4, n5, n6, n7, n8))
    # mulga: the belt the run-off feeds, outside the ring road and in groups on the plain
    for i in range(len(RING)):
        a, b = RING[i], RING[(i + 1) % len(RING)]
        L = math.dist(a, b)
        tx, ty = (b[0] - a[0]) / (L or 1), (b[1] - a[1]) / (L or 1)
        nx, ny = ty, -tx
        if outside(a[0] + nx * 12, a[1] + ny * 12) < 0:
            nx, ny = -nx, -ny
        for _ in range(int(L / 7.5 + g.random())):
            t, out = g.random(), g.uniform(14, 75)
            x, y = a[0] + tx * L * t + nx * out, a[1] + ty * L * t + ny * out
            if min(math.hypot(x - c[0], y - c[1]) for c in LOW_CAMS) > 18 and noise(np.array([x / 60.0]), np.array([y / 60.0]), None, 52)[0] > 0.34:
                place("mulga%d" % g.randrange(4), x, y, 5.0)
    for w in mp.waterways:
        p = w["p"] if isinstance(w, dict) else w[0]
        for a, b in zip(p, p[1:]):
            for i in range(int(math.dist(a, b) / 11) + 1):
                place("mulga%d" % g.randrange(1, 4), a[0] + (b[0] - a[0]) * g.random() + g.gauss(0, 8), a[1] + (b[1] - a[1]) * g.random() + g.gauss(0, 8), 4.0)
    for cam, to, n, r0, r1 in ((HERO, hero_to, 24, 180, 950), ((520.0, -960.0), (380.0, -520.0), 10, 70, 300)):
        b = math.atan2(to[1] - cam[1], to[0] - cam[0])
        for _ in range(n):
            a, d = b + g.uniform(-0.45, 0.45), g.uniform(r0, r1)
            cx, cy = cam[0] + math.cos(a) * d, cam[1] + math.sin(a) * d
            for _ in range(g.randrange(2, 7)):
                place("mulga%d" % g.randrange(4), cx + g.gauss(0, 9), cy + g.gauss(0, 9), 4.0)
    # desert oaks standing tall here and there
    for d, side, v in ((90, -30, 1), (140, 45, 2), (260, -95, 0), (330, 120, 1), (420, -20, 2), (520, -190, 1), (640, 200, 2),
                       (760, -60, 0), (870, -260, 2), (980, 150, 1), (1150, -120, 2), (1250, 330, 0)):
        ux, uy = 0.927, -0.375
        place("oak%d" % v, HERO[0] + ux * d - uy * side, HERO[1] + uy * d + ux * side, 6.0)
    for _ in range(240):
        x, y = g.uniform(-4200, 4200), g.uniform(-4200, 4200)
        for _ in range(g.randrange(1, 4)):
            place("oak%d" % g.randrange(3), x + g.gauss(0, 14), y + g.gauss(0, 14), 60.0)
    pf.RIDES = list(pf.RIDES) + V.riders
    # everywhere else: a speckle of small dark and straw clumps, three triangles each, merged into a few meshes
    bm = bmesh.new()
    want = 0
    for cx, cy, rad, n in ((0.0, 0.0, 4700.0, 34000), (3130.0, -2350.0, 1900.0, 9000), (0.0, 0.0, 2600.0, 7000)):
        for _ in range(n):
            a, q = g.uniform(0, 6.283), math.sqrt(g.random()) * rad
            x, y = cx + math.cos(a) * q, cy + math.sin(a) * q
            if outside(x, y) < 14 or ways(x, y) < 6 or min(math.hypot(x - c[0], y - c[1]) for c in LOW_CAMS) < 420:
                continue
            m = g.choice((0, 0, 2, 2, 2, 3, 1))
            w, h, z = g.uniform(1.8, 4.6), g.uniform(0.6, 1.5), dune(x, y) + 0.2
            b = g.uniform(0, 6.283)
            v = [bm.verts.new((x + math.cos(b + i * 2.094) * w, y + math.sin(b + i * 2.094) * w, z - 0.15)) for i in range(3)]
            top = bm.verts.new((x, y, z + h))
            for i in range(3):
                bm.faces.new((v[i], v[(i + 1) % 3], top)).material_index = m
            want += 1
    # the mulga belt where the water runs off the rock, read from far away
    jj, ii = np.nonzero((D["outd"] > 25) & (D["outd"] < 230) & ~IN)
    for _ in range(5000):
        k = g.randrange(len(jj))
        x, y = X0 + ii[k] * C + g.uniform(-4, 4), Y0 + jj[k] * C + g.uniform(-4, 4)
        if ways(x, y) < 7 or min(math.hypot(x - c[0], y - c[1]) for c in LOW_CAMS) < 260 or noise(np.array([x / 140.0]), np.array([y / 140.0]), None, 74)[0] < 0.4:
            continue
        w, b = g.uniform(2.4, 5.0), g.uniform(0, 6.283)
        v = [bm.verts.new((x + math.cos(b + i * 1.571) * w, y + math.sin(b + i * 1.571) * w, 1.1)) for i in range(4)]
        top, low = bm.verts.new((x, y, g.uniform(2.6, 4.0))), bm.verts.new((x, y, 0.0))
        m = g.choice((3, 3, 7, 5))
        for i in range(4):
            bm.faces.new((v[i], v[(i + 1) % 4], top)).material_index = m
            bm.faces.new((v[(i + 1) % 4], v[i], low)).material_index = m
    pf.mesh_obj("gr_clumps", bm, V.mats, smooth=False)
    pf.log("veg: %d far clumps" % want)
    pf.log("veg: %d instances of %d models" % (len(V.riders), len(V.meshes)))


def build(mp):
    mats = materials()
    o, h = rock(mats)
    ways = near_ways(mp)
    slabs(mats, ways, np.random.default_rng(9))
    kata_tjuta()
    dunes = make_dunes(ways)
    ground_cover(mp, ways, dunes)
    plants(mp, ways, dunes)
    # the few people at the sunset viewing area (the people who walk are on the mapped paths)
    rng = random.Random(3)
    for k in range(16):
        x, y = SUNSET[0] + 22 + rng.uniform(-6, 6), SUNSET[1] + 34 + k * 2.2
        pf.stand(x, y, facing=107 + rng.uniform(-14, 14))
    return {"height": 348.0}
