"""placeforge engine, core: arguments, the place's config, shader-node and mesh helpers.

World convention (every module and every landmark.py uses it):
    metres, +X east, +Y north, +Z up, the map pin (place.json lat / lon) at the origin, ground at z = 0.
    A compass bearing b (0 = north, 90 = east) is the direction (sin b, cos b).
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix

ENGINE = os.path.dirname(os.path.abspath(__file__))

DEFAULTS = {
    "name": "Place", "radius_m": 800, "far_radius_m": "auto",
    "landmark": {"script": "landmark.py", "height_m": 0, "clear_radius_m": 0, "remove_names": []},
    "camera": {},                       # the matched photo camera (tools/camera_match.py writes it)
    "views": {},                        # extra look-dev cameras: {"name": {"from": [x, y, z], "to": [x, y, z], "lens": 35}}
    "time": {"tod": "day",
             "day": {"sun_elevation": 48, "sun_bearing": 150},
             "sunset": {"sun_elevation": 3.5, "sun_bearing": 262},
             "night": {"sun_elevation": 40, "sun_bearing": 120}},
    "look": {"exposure": {"day": 0.4, "sunset": -0.4, "night": 1.0}, "agx": "punchy", "saturation": 1.08, "contrast": 5.0,
             "sky": "physical", "sky_stops": [[0.0, [0.46, 0.60, 0.66]], [0.05, [0.16, 0.45, 0.70]], [0.25, [0.05, 0.30, 0.66]], [1.0, [0.02, 0.15, 0.48]]],
             "sky_camera": 0.85, "sky_light": 0.5, "sun_strength": {"day": 6.0, "sunset": 4.0, "night": 0.05},
             "haze": {"day": 0.00005, "sunset": 0.000045, "night": 0.0}, "haze_top_m": 800,
             "clouds": 0.35, "cloud_shadows": False, "aerosol": 0.5},
    "region": {"drive": "right", "floor_m": 3.2, "default_floors": [1, 4], "weathering": 0.6,
               # photographed wall surfaces (Poly Haven CC0, 2K, pf assets): [texture, metres per tile, weight]. Their
               # light and dark (stone joints, formwork, brick courses) and relief go over each building's own colour
               "facades": [["concrete_wall_008", 3.6, 4], ["sandstone_blocks_08", 2.2, 3], ["red_brick_03", 1.1, 2]],
               "facade_strength": 0.8, "grime": 0.5,
               "walls": [[[0.47, 0.45, 0.40], 30], [[0.50, 0.44, 0.35], 14], [[0.40, 0.39, 0.36], 16], [[0.53, 0.48, 0.40], 12],
                         [[0.60, 0.58, 0.54], 12], [[0.42, 0.33, 0.27], 8], [[0.36, 0.40, 0.42], 8]],
               "roofs_flat": [[[0.26, 0.25, 0.23], 34], [[0.34, 0.33, 0.30], 22], [[0.46, 0.46, 0.44], 6], [[0.18, 0.19, 0.20], 16]],
               "roofs_pitched": [[[0.30, 0.10, 0.05], 50], [[0.26, 0.09, 0.05], 25], [[0.36, 0.16, 0.09], 15], [[0.16, 0.16, 0.17], 10]],
               "pitched_share": 0.35, "glass_share": 0.5, "roof_tanks": 0.0,
               "trees": {"broad": 0.45, "round": 0.3, "tall": 0.15, "palm": 0.0, "conifer": 0.1}, "tree_density": 1.0,
               "water": [0.02, 0.07, 0.07], "sea": [0.01, 0.05, 0.075], "wind_bearing": 240},
    "infill": {"density": "auto", "lot_m": [9, 16], "floors": [1, 3]},
    "far": {"urban": 0.65, "trees": 0.5},
    "life": {"vehicles": 0.6, "people": 0.5, "street_lamps": True, "helicopter": 1, "heli_bearing": 140, "heli_radius": 0, "heli_height": 0},
    "render": {"w": 1920, "h": 1080, "samples": 256, "noise": 0.012, "preview_pct": 50, "preview_samples": 64},
    "film": {"fps": 24},
}


def _args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return dict(x.split("=", 1) for x in a if "=" in x)


ARGS = _args()
CFG = {}
PROJECT = ""
TIMED = []          # (socket, f(t seconds)): shader values the film sets every frame
HELI = None         # the helicopter's orbit once the life is built (heli_orbit); the film camera follows it
LANDMARK = []       # the landmark's mesh objects (pf_scene fills it): flight paths keep clear of them
NEIGHBOURS = []     # hand-modelled neighbours (neighbours.py): obstacles too
MEASURES = {}       # named sizes landmark.py states about what it built (build() -> {"measures": {...}} or MEASURES): pf verify
CHECKS = []         # (hard, message): problems the build found; pf_checks stops a hard one before anything renders
JETS = []           # fountain jets (object or None, x, y, z, height m, phase, burst): one show for the film and the viewer


def jet_k(t, ph, burst):
    """How high a fountain jet stands at t seconds, 0 to 1: a wave running along the nozzles; a burst nozzle (a big
    shooter) fires for four seconds in every twelve. The viewer runs the same formula."""
    if burst:
        c = (t + 2.0) % 12.0
        return math.sin(math.pi * c / 4.0) ** 0.6 if c < 4.0 else 0.0
    return 0.30 + 0.70 * abs(math.sin(0.9 * t - ph))


def jet(o, x, y, z, h, ph, burst=False):
    """Register one fountain jet. o: a unit-height object standing at (x, y, z) that the film stretches every frame,
    or None when there is nothing to render (the web export still draws the jet from these numbers)."""
    JETS.append((o, x, y, z, h, ph, bool(burst)))


def jets_update(t):
    for o, x, y, z, h, ph, burst in JETS:
        if o is not None:
            sz = max(h * jet_k(t, ph, burst), 0.01)
            o.scale = (1.0 + sz * 0.035, 1.0 + sz * 0.035, sz)


def heli_orbit(H, tops=()):
    """The helicopter's circle round the landmark, with the attitude a real one holds on it. It flies clockwise seen
    from above (the landmark off its right side), nose first. A steady turn at speed v on radius r is flown banked
    into the turn by atan(v^2 / (g r)); forward flight tilts the rotor disc, and the nose with it, a few degrees down.

    The circle is checked against what stands in its way, and moved if it would not clear it by life.heli_clear_m
    (default 60 m, a margin for the picture, not an aviation rule): outward, if the landmark itself reaches the
    flight level within that distance; upward, over every building whose footprint comes within it of the track.
    tops: [(x, y, reach, top z)] of the buildings (Map.tops)."""
    r = float(cfg("life.heli_radius", 0) or max(0.9 * H + 110.0, 200.0))
    z = float(cfg("life.heli_height", 0) or max(0.6 * H, 80.0))
    v = float(cfg("life.heli_speed", 30.0))
    clear = float(cfg("life.heli_clear_m", 60.0))
    r0, z0 = r, z
    # the landmark: its widest reach at and above the flight level (a tower narrows as it rises; a dome does not)
    reach = 0.0
    for o in LANDMARK:
        mw = o.matrix_world
        for vtx in o.data.vertices:
            p = mw @ vtx.co
            if p.z > z - clear:
                reach = max(reach, math.hypot(p.x, p.y))
    if reach and r < reach + clear:
        r = reach + clear
    # the buildings under and beside the track
    top = max([t for x, y, m, t in tops if abs(math.hypot(x, y) - r) < m + clear] + [0.0])
    for o in NEIGHBOURS:                           # hand-modelled neighbours are not in `tops`
        mw = o.matrix_world
        for vtx in o.data.vertices:
            p = mw @ vtx.co
            if p.z > top and abs(math.hypot(p.x, p.y) - r) < clear:
                top = p.z
    if z < top + clear:
        z = top + clear
    if (r, z) != (r0, z0):
        log("helicopter: orbit moved to keep %.0f m clear: radius %.0f -> %.0f m, height %.0f -> %.0f m (landmark reach %.0f m at flight level, tallest building by the track %.0f m)"
            % (clear, r0, r, z0, z, reach, top))
    return {"cx": 0.0, "cy": 0.0, "r": r, "z": z, "a0": math.radians(float(cfg("life.heli_bearing", 140))), "w": v / r, "v": v,
            "bank": math.degrees(math.atan(v * v / (9.81 * r))), "pitch": 2.0 + v * 0.07, "clear": clear}


def heli_at(h, t):
    """Where it is at t seconds: (x, y, z, bearing of its position from the centre, in radians). It heads along
    bearing + 90 degrees, so its yaw about +Z (model nose on +X) is -bearing."""
    a = h["a0"] + h["w"] * t
    return h["cx"] + h["r"] * math.sin(a), h["cy"] + h["r"] * math.cos(a), h["z"] + 1.2 * math.sin(t * 0.45), a


def arg(name, default=None):
    return ARGS.get(name, default)


def _merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return out


def _coerce(s):
    try:
        return json.loads(s)
    except (ValueError, TypeError):
        return s


def init(project):
    """Load <project>/place.json over the defaults; any dotted key=value argument overrides it for this run
    (look.exposure.day=0.6, region.pitched_share=0.1): the loop tunes with arguments, then writes winners to place.json."""
    global CFG, PROJECT
    PROJECT = os.path.abspath(project)
    CFG = _merge(DEFAULTS, json.load(open(os.path.join(PROJECT, "place.json"))))
    for k, v in ARGS.items():
        if "." in k:
            d = CFG
            parts = k.split(".")
            for p in parts[:-1]:
                d = d.setdefault(p, {})
                if not isinstance(d, dict):
                    break
            else:
                d[parts[-1]] = _coerce(v)
    terrain_load()
    return CFG


# ---------------------------------------------------------------- terrain (pf terrain -> map/terrain.json)
TERRAIN = None      # {"fine": grid, "coarse": grid}; each grid: x0, y0, step, nx, ny, z (numpy, metres relative to the pin)


def terrain_load():
    """Load map/terrain.json when it is there and terrain.on is not false. Builds two fields per grid: the real
    ground (water at its surface) and a dry one, where water cells take the level of the banks round them: streets,
    bridges and everything on them follow the dry field, so a bridge stays at its deck and not down at the river."""
    global TERRAIN
    TERRAIN = None
    path = os.path.join(PROJECT, "map", "terrain.json")
    if not os.path.exists(path) or cfg("terrain.on", True) in (False, 0, "0", "false"):
        return
    import numpy as np
    d = json.load(open(path))
    T = {}
    for k in ("fine", "coarse"):
        g = d.get(k)
        if g:
            z = np.array(g["z"], dtype=np.float64).reshape(g["ny"], g["nx"])
            T[k] = dict(x0=g["x0"], y0=g["y0"], step=g["step"], nx=g["nx"], ny=g["ny"], z=z, dry=z.copy())
    T["scale"] = float(cfg("terrain.scale", 1.0))
    T["source"], T["attribution"] = d.get("source"), d.get("attribution")
    T["pin_m"] = d.get("pin_m")                  # the pin's ground above mean sea level, when the source knows it
    TERRAIN = T
    log("terrain: %s, %s" % (d.get("source"), ", ".join("%s %dx%d at %.0f m" % (k, T[k]["nx"], T[k]["ny"], T[k]["step"]) for k in ("fine", "coarse") if k in T)))


def terrain_dry(in_water):
    """After the map is read: fill the water cells of the dry field from the banks (repeated averaging of dry
    neighbours), and push the real ground a little under the water surface so the two never fight."""
    if not TERRAIN:
        return
    import numpy as np
    for k in ("fine", "coarse"):
        g = TERRAIN.get(k)
        if not g:
            continue
        ny, nx, st = g["ny"], g["nx"], g["step"]
        wet = np.zeros((ny, nx), bool)
        for j in range(ny):
            y = g["y0"] + j * st
            for i in range(nx):
                wet[j, i] = in_water(g["x0"] + i * st, y)
        # A sea has one level. Terrain sources that carry the seabed (depths below zero) would drape the water down
        # it: steps and walls in the surface, a ship's hull under a "wave". Water below mean sea level is the sea.
        if TERRAIN.get("pin_m") is not None and cfg("terrain.sea_level", True):
            sea = -float(TERRAIN["pin_m"]) * (1.0 / (TERRAIN.get("scale") or 1.0))
            near = wet.copy()               # and the seabed cells along its edge, or the surface dips where the grids meet
            for _ in range(2):
                near = near | np.roll(near, 1, 0) | np.roll(near, -1, 0) | np.roll(near, 1, 1) | np.roll(near, -1, 1)
            low = near & (g["z"] < sea)
            if low.any():
                g["z"][low] = sea
                log("terrain: %s grid, %d water cells below sea level lifted to it (%.1f m)" % (k, int(low.sum()), sea))
        dry = g["z"].copy()
        known = ~wet
        if wet.any() and known.any():
            for _ in range(400):
                miss = ~known
                if not miss.any():
                    break
                acc = np.zeros_like(dry)
                cnt = np.zeros_like(dry)
                for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    sh = np.roll(np.roll(dry * known, dj, 0), di, 1)
                    sk = np.roll(np.roll(known, dj, 0), di, 1)
                    acc += sh
                    cnt += sk
                new = miss & (cnt > 0)
                dry[new] = acc[new] / cnt[new]
                known = known | new
        g["dry"] = dry
        g["wet"] = wet
        # the river bed: a little under the water's surface, so the water mesh lies on top of the ground
        z = g["z"].copy()
        z[wet] -= 1.5
        g["bed"] = z
    log("terrain: water cells filled from the banks for streets and bridges (fine grid %d wet cells)" % int(TERRAIN["fine"]["wet"].sum()) if "fine" in TERRAIN else "")


def _sample(g, field, x, y):
    fx, fy = (x - g["x0"]) / g["step"], (y - g["y0"]) / g["step"]
    if fx < 0 or fy < 0 or fx > g["nx"] - 1 or fy > g["ny"] - 1:
        return None
    i, j = min(int(fx), g["nx"] - 2), min(int(fy), g["ny"] - 2)
    a, b = fx - i, fy - j
    z = g[field]
    # the plane of the ground mesh's own triangle (each cell is split on its (i, j)-(i+1, j+1) diagonal), not a
    # bilinear patch: whatever is laid on the ground then meets it exactly at every grid line it is cut along
    if a >= b:
        return z[j, i] + a * (z[j, i + 1] - z[j, i]) + b * (z[j + 1, i + 1] - z[j, i + 1])
    return z[j, i] + b * (z[j + 1, i] - z[j, i]) + a * (z[j + 1, i + 1] - z[j + 1, i])


def gz(x, y, field="dry"):
    """Ground height at (x, y), metres relative to the pin's ground. field: dry (streets, buildings, trees, people),
    z (the real ground with water at its surface), bed (the ground mesh: under water a little below the surface)."""
    if not TERRAIN:
        return 0.0
    for k in ("fine", "coarse"):
        g = TERRAIN.get(k)
        if g:
            f = field if field in g else "z"
            v = _sample(g, f, x, y)
            if v is not None:
                return float(v) * TERRAIN["scale"]
    g = TERRAIN.get("coarse") or TERRAIN.get("fine")      # past the grids: the nearest edge value
    f = field if field in g else "z"
    i = max(0, min(g["nx"] - 1, int(round((x - g["x0"]) / g["step"]))))
    j = max(0, min(g["ny"] - 1, int(round((y - g["y0"]) / g["step"]))))
    return float(g[f][j, i]) * TERRAIN["scale"]


def gz_min(pts):
    """The lowest ground under a footprint (corners, edge midpoints and centre): where its walls start."""
    if not TERRAIN:
        return 0.0
    n = len(pts)
    cx, cy = sum(q[0] for q in pts) / n, sum(q[1] for q in pts) / n
    s = [gz(cx, cy)] + [gz(x, y) for x, y in pts[:: max(1, n // 12)]]
    s += [gz((pts[i][0] + pts[(i + 1) % n][0]) / 2, (pts[i][1] + pts[(i + 1) % n][1]) / 2) for i in range(0, n, max(1, n // 6))]
    return min(s)


def cut_to_grid(me, fine_len=8.0, coarse_len=40.0):
    """Split a flat mesh until no edge is longer than the terrain can bend under it (fine_len inside the fine grid,
    coarse_len outside), so that once draped it follows the ground. A road quad 50 m long draped by its four corners
    alone runs straight through the hump between them, and the ground shows through it in patches (the Eiffel Tower
    film's quays). Bulk midpoint splits in C, a few passes: exact grid cutting per face took over 20 minutes."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    n0 = len(bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    f = TERRAIN.get("fine")
    fx0, fy0 = (f["x0"], f["y0"]) if f else (0.0, 0.0)
    fx1, fy1 = (fx0 + (f["nx"] - 1) * f["step"], fy0 + (f["ny"] - 1) * f["step"]) if f else (0.0, 0.0)
    for _ in range(14):
        long_ = []
        for e in bm.edges:
            a, b = e.verts[0].co, e.verts[1].co
            L = math.hypot(a.x - b.x, a.y - b.y)
            mx, my = (a.x + b.x) / 2, (a.y + b.y) / 2
            lim = fine_len if (f and fx0 <= mx <= fx1 and fy0 <= my <= fy1) else coarse_len
            if L > lim:
                long_.append(e)
        if not long_:
            break
        bmesh.ops.subdivide_edges(bm, edges=long_, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=[x for x in bm.faces if len(x.verts) > 3])
    n1 = len(bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return n0, n1


def sink_ground(ground, covers, below=0.12):
    """After the flat surfaces are draped: lower every ground vertex that lies under one of them to `below` metres
    under its surface, so the ground can never show through a road, plaza or lawn between their vertices (the light
    patches on the Eiffel Tower film's quays: the DEM steps up to a metre inside a 5 m cell at the quay walls)."""
    if not TERRAIN or ground is None:
        return 0
    import numpy as np
    from mathutils.bvhtree import BVHTree
    vs, ps = [], []
    for o in covers:
        if o is None or o.type != "MESH":
            continue
        mw = o.matrix_world
        k = len(vs)
        vs += [mw @ v.co for v in o.data.vertices]
        ps += [[k + i for i in p.vertices] for p in o.data.polygons]
    if not ps:
        return 0
    tree = BVHTree.FromPolygons(vs, ps)
    me = ground.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    top = max(v.z for v in vs) + 50.0
    xs = [v.x for v in vs]
    ys = [v.y for v in vs]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    down = Vector((0.0, 0.0, -1.0))
    moved = 0
    for i in np.nonzero((co[:, 0] >= x0) & (co[:, 0] <= x1) & (co[:, 1] >= y0) & (co[:, 1] <= y1))[0]:
        x, y, z = co[i]
        # the point and four round it half a cell away: a ground point just outside a road's edge also tilts the
        # ground triangles that reach under it
        lo = None
        for dx, dy in ((0.0, 0.0), (2.5, 0.0), (-2.5, 0.0), (0.0, 2.5), (0.0, -2.5)):
            hit = tree.ray_cast(Vector((x + dx, y + dy, top)), down)
            if hit[0] is not None and (lo is None or hit[0].z < lo):
                lo = hit[0].z
        if lo is not None and z > lo - below:
            co[i, 2] = lo - below
            moved += 1
    me.vertices.foreach_set("co", co.ravel())
    me.update()
    return moved


def drape(obj, field="dry", keep_shape=False, cut=False):
    """Lay a flat mesh on the ground: every vertex rises by the ground under it (keep_shape: the whole object by the
    ground at its origin). cut: first cut it along the terrain grid (cut_to_grid), so it bends with the ground."""
    if not TERRAIN or obj is None:
        return
    if keep_shape or obj.type != "MESH":
        obj.location.z += gz(obj.location.x, obj.location.y, field)
        return
    import numpy as np
    me = obj.data
    if cut:
        import time as _t
        t0 = _t.time()
        n0, n1 = cut_to_grid(me)
        log("terrain: %s cut to the grid, %d -> %d faces in %.1f s" % (obj.name, n0, n1, _t.time() - t0))
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    mw = obj.matrix_world
    ox, oy = mw.translation.x, mw.translation.y
    co[:, 2] += np.array([gz(x + ox, y + oy, field) for x, y in co[:, :2]]) + (0.08 if cut else 0.0)
    me.vertices.foreach_set("co", co.ravel())
    me.update()


def cfg(path, default=None):
    d = CFG
    for p in path.split("."):
        if not isinstance(d, dict) or p not in d:
            return default
        d = d[p]
    return d


def tod():
    return arg("tod") or cfg("time.tod", "day")


def by_tod(path, default=None):
    """A config value that may be one number or {"day": .., "sunset": .., "night": ..}."""
    v = cfg(path, default)
    return v.get(tod(), default) if isinstance(v, dict) else v


def bearing_vec(b, length=1.0):
    r = math.radians(b)
    return Vector((math.sin(r) * length, math.cos(r) * length, 0.0))


def sun_dir():
    """Unit vector toward the sun (or the moon at night)."""
    e = math.radians(float(arg("sun_el", cfg("time.%s.sun_elevation" % tod(), 45))))
    b = math.radians(float(arg("sun_bearing", cfg("time.%s.sun_bearing" % tod(), 150))))
    return Vector((math.sin(b) * math.cos(e), math.cos(b) * math.cos(e), math.sin(e)))


# ---------------------------------------------------------------- shader nodes
def nd(nt, kind, inputs=None, **props):
    n = nt.nodes.new(kind)
    for k, v in props.items():
        setattr(n, k, v)
    for k, v in (inputs or {}).items():
        put(nt, n.inputs[k], v)
    return n


def put(nt, sock, x):
    if isinstance(x, (int, float, tuple, list)):
        sock.default_value = x
    else:
        nt.links.new(x, sock)


def M(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    put(nt, n.inputs[0], a)
    if b is not None:
        put(nt, n.inputs[1], b)
    return n.outputs[0]


def VM(nt, op, a, b=None, out=0):
    n = nt.nodes.new("ShaderNodeVectorMath")
    n.operation = op
    put(nt, n.inputs[0], a)
    if b is not None:
        put(nt, n.inputs[1], b)
    return n.outputs[out]


def mix(nt, fac, a, b, mode="MIX"):
    n = nt.nodes.new("ShaderNodeMixRGB")
    n.blend_type = mode
    put(nt, n.inputs[0], fac)
    put(nt, n.inputs[1], a)
    put(nt, n.inputs[2], b)
    return n.outputs[0]


def sep(nt, v):
    n = nt.nodes.new("ShaderNodeSeparateXYZ")
    put(nt, n.inputs[0], v)
    return n.outputs


def comb(nt, x, y, z):
    n = nt.nodes.new("ShaderNodeCombineXYZ")
    for i, c in enumerate((x, y, z)):
        put(nt, n.inputs[i], c)
    return n.outputs[0]


def noise_t(nt, vec, scale, detail=4.0, rough=0.5, dist=0.0, out="Fac"):
    n = nt.nodes.new("ShaderNodeTexNoise")
    put(nt, n.inputs["Vector"], vec)
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    n.inputs["Distortion"].default_value = dist
    return n.outputs[out]


def noise4(nt, vec, scale, detail, rough, speed, dist=0.0):
    """A noise that drifts in time during a film (W = speed x seconds)."""
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.noise_dimensions = "4D"
    put(nt, n.inputs["Vector"], vec)
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    n.inputs["Distortion"].default_value = dist
    TIMED.append((n.inputs["W"], lambda t, k=speed: k * t))
    return n.outputs["Fac"]


def time_value(nt, f=lambda t: t):
    """A Value node the film drives: f(seconds) every frame (blinking lights, colour cycles)."""
    v = nt.nodes.new("ShaderNodeValue")
    TIMED.append((v.outputs[0], f))
    return v.outputs[0]


def ramp(nt, fac, stops):
    n = nt.nodes.new("ShaderNodeValToRGB")
    e = n.color_ramp.elements
    e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1)
    e[1].position, e[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        k = e.new(p)
        k.color = (*c, 1)
    put(nt, n.inputs[0], fac)
    return n.outputs[0]


def maprange(nt, v, a, b, c=0.0, d=1.0, clamp=True):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.clamp = clamp
    put(nt, n.inputs["Value"], v)
    n.inputs["From Min"].default_value = a
    n.inputs["From Max"].default_value = b
    n.inputs["To Min"].default_value = c
    n.inputs["To Max"].default_value = d
    return n.outputs[0]


def geo(nt):
    return nd(nt, "ShaderNodeNewGeometry")


def attr(nt, name, out="Fac"):
    return nd(nt, "ShaderNodeAttribute", attribute_name=name, attribute_type="GEOMETRY").outputs[out]


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, nt, out


def rgba(c):
    return tuple(c) if len(c) == 4 else (*c, 1.0)


def principled(nt, color, rough=0.5, metal=0.0, coat=0.0, spec=0.5, normal=None):
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    put(nt, p.inputs["Base Color"], rgba(color) if isinstance(color, (tuple, list)) else color)
    put(nt, p.inputs["Roughness"], rough)
    put(nt, p.inputs["Metallic"], metal)
    for nm, v in (("Coat Weight", coat), ("Specular IOR Level", spec)):
        if nm in p.inputs:
            p.inputs[nm].default_value = v
    if normal is not None:
        nt.links.new(normal, p.inputs["Normal"])
    return p


def simple_mat(name, color, rough=0.5, metal=0.0, coat=0.0, bump=0.0, bscale=2.0):
    """One Principled surface. Constant inputs like these survive the glTF export to the web viewer."""
    m, nt, out = new_mat(name)
    nrm = None
    if bump:
        tc = nd(nt, "ShaderNodeTexCoord")
        b = nd(nt, "ShaderNodeBump", {"Strength": bump, "Distance": 0.05})
        nt.links.new(noise_t(nt, tc.outputs["Object"], bscale, 6), b.inputs["Height"])
        nrm = b.outputs[0]
    p = principled(nt, color, rough, metal, coat, normal=nrm)
    nt.links.new(p.outputs[0], out.inputs[0])
    m.diffuse_color = rgba(color)
    return m


def viewer_color(m, color, rough=None, metal=None):
    """What a material with a procedural (node-driven) colour should look like in the Three.js viewer, where node
    shaders do not travel: one honest average colour, and optionally roughness and metallic."""
    m.diffuse_color = rgba(color)
    if rough is not None:
        m.roughness = rough
    if metal is not None:
        m.metallic = metal
    return m


def viewer_facade(m, floor=3.6, panel=1.5, sill=0.27, fin=0.065, spandrel=(0.6, 0.6, 0.6), fin_color=(0.8, 0.8, 0.8),
                  vary=0.12, lit=0.05, lit_color=(1.0, 0.75, 0.45)):
    """The floors and mullions of a curtain wall, for the Three.js viewer. A node shader that draws them does not
    travel; these few numbers do, and the viewer draws the same grid from world position: a spandrel band over the
    lowest `sill` of every `floor` metres, a fin of half-width `fin` (share of a panel) every `panel` metres, panes
    that differ by `vary`, and at night a share `lit` of the panes lit in `lit_color`. The material's viewer colour
    (viewer_color, or its Base Color) is the glass. Give the same numbers as the Cycles shader uses."""
    m["pf_facade"] = {"floor": float(floor), "panel": float(panel), "sill": float(sill), "fin": float(fin),
                      "spandrel": [float(c) for c in spandrel[:3]], "fin_color": [float(c) for c in fin_color[:3]],
                      "vary": float(vary), "lit": float(lit), "lit_color": [float(c) for c in lit_color[:3]]}
    return m


def viewer_panels(m, cols=3, rows=9, mull=0.05, transom=0.06, frame=0.86, ridge=0.035, glass=((0.36, 0.035, 0.10), (0.60, 0.08, 0.20)),
                  low=(0.22, 0.02, 0.07), line=(0.88, 0.30, 0.45), led_line=3.0, led_glass=0.7, metal=0.55):
    """Glazed panels drawn from the mesh's UVs in the Three.js viewer (u across a panel 0..1, v along it 0..1): `cols`
    mullions per half of u, `rows` transoms along v, a light frame where |2u-1| > `frame`, a ridge where |2u-1| < `ridge`,
    each pane a shade between the two `glass` colours, darker toward v = 0 (`low`), panes `metal` metallic. At night the frames light at
    `led_line` and the glass at `led_glass`, in the material's viewer emission colour (or its show, viewer_show).
    Give the same numbers as the Cycles shader uses; the exporter then sends this material's UVs."""
    m["pf_panels"] = {"cols": float(cols), "rows": float(rows), "mull": float(mull), "transom": float(transom), "frame": float(frame),
                      "ridge": float(ridge), "glass_a": [float(c) for c in glass[0][:3]], "glass_b": [float(c) for c in glass[1][:3]],
                      "low": [float(c) for c in low[:3]], "line": [float(c) for c in line[:3]],
                      "led_line": float(led_line), "led_glass": float(led_glass), "metal": float(metal)}
    return m


def viewer_show(m, colors, step=1.1, fade=0.35, strength=0.35):
    """A light show in the Three.js viewer at night: the material's emission holds each colour `step` s and cross-fades
    over `fade` s, cycling (the same timing as a Cycles colour driven through pf.TIMED)."""
    m["pf_show"] = {"colors": [[float(c) for c in col[:3]] for col in colors], "step": float(step), "fade": float(fade),
                    "strength": float(strength)}
    return m


def viewer_wire(m, radius):
    """Thin tubes (a space frame, cables) as open prisms with smooth radial normals: the page widens them to about a pixel
    when they are smaller than that, and fades see-through ones to match, so a lattice stays lines and not dots."""
    m["pf_wire"] = float(radius)


def viewer_emission(m, color, strength=1.0):
    """The light a node-driven material gives off at night in the Three.js viewer (the viewer fades it in after dusk)."""
    m["pf_emit"] = [c * strength for c in color[:3]]
    return m


def add_emission(m, color, strength):
    """Add light to a material's surface (night lighting, signs, LEDs)."""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    src = out.inputs[0].links[0].from_socket
    e = nt.nodes.new("ShaderNodeEmission")
    put(nt, e.inputs["Color"], rgba(color) if isinstance(color, (tuple, list)) else color)
    put(nt, e.inputs["Strength"], strength)
    ad = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(src, ad.inputs[0])
    nt.links.new(e.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], out.inputs[0])


def emit_mat(name, color, strength):
    m, nt, out = new_mat(name)
    e = nd(nt, "ShaderNodeEmission", {"Color": rgba(color), "Strength": strength})
    nt.links.new(e.outputs[0], out.inputs[0])
    return m


def tex_path(tex, kind, res="1k"):
    """A photographed surface map (Poly Haven CC0, fetched by `pf assets`): <project>/assets/tex/<id>_<kind>_<res>.jpg."""
    p = os.path.join(PROJECT, "assets", "tex", "%s_%s_%s.jpg" % (tex, kind, res))
    return p if os.path.exists(p) else None


def tex_mat(name, tex, size, tint=(1.0, 1.0, 1.0), fallback=(0.3, 0.3, 0.3), bump=0.25, vary=0.25, rough=0.85):
    """Colour + roughness maps laid flat on the ground, one tile every `size` metres, with a slow change of tone over
    tens of metres so the tiling does not show from the air. Without the files: a procedural stand-in."""
    d = tex_path(tex, "diff")
    m, nt, out = new_mat(name)
    g = geo(nt)
    P = g.outputs["Position"]
    tone = maprange(nt, noise_t(nt, P, 0.03, 3), 0.3, 0.7, 1.0 - vary, 1.0 + vary * 0.4)
    if not d:
        grain = maprange(nt, noise_t(nt, P, 3.0 / max(size, 0.5), 5, 0.65), 0.3, 0.7, 0.8, 1.15)
        c = mix(nt, 1.0, rgba(fallback), M(nt, "MULTIPLY", tone, grain), "MULTIPLY")
        b = nd(nt, "ShaderNodeBump", {"Strength": bump, "Distance": 0.03})
        nt.links.new(noise_t(nt, P, 12.0 / max(size, 0.5), 4, 0.6), b.inputs["Height"])
        p = principled(nt, c, rough, normal=b.outputs[0])
        nt.links.new(p.outputs[0], out.inputs[0])
        m.diffuse_color = rgba(fallback)
        return m
    mp = nd(nt, "ShaderNodeMapping")
    nt.links.new(P, mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (1.0 / size,) * 3

    def img(path, data):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path, check_existing=True)
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs[0], n.inputs["Vector"])
        return n

    di = img(d, False)
    c = mix(nt, 1.0, mix(nt, 1.0, di.outputs["Color"], rgba(tint), "MULTIPLY"), tone, "MULTIPLY")
    b = nd(nt, "ShaderNodeBump", {"Strength": bump, "Distance": 0.03})
    nt.links.new(di.outputs["Color"], b.inputs["Height"])
    p = principled(nt, c, rough, normal=b.outputs[0])
    r = tex_path(tex, "rough")
    if r:
        nt.links.new(img(r, True).outputs["Color"], p.inputs["Roughness"])
    nt.links.new(p.outputs[0], out.inputs[0])
    m.diffuse_color = rgba(fallback)
    return m


# ---------------------------------------------------------------- meshes
def collection(name, hidden=False):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
        if hidden:
            bpy.context.view_layer.layer_collection.children[c.name].exclude = True
    return c


def link_obj(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def mesh_obj(name, bm, mats=(), smooth=False, loc=(0, 0, 0), coll=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    return link_obj(o, coll)


def lathe(bm, prof, seg=96, mat=0, cap_top=False, cap_bottom=False):
    """prof: [(radius, z), ...] bottom to top, spun about the Z axis. The workhorse for towers, domes, columns."""
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z))
                      for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[j], b[i])).material_index = mat
    if cap_top:
        bm.faces.new(rings[-1]).material_index = mat
    if cap_bottom:
        bm.faces.new(rings[0][::-1]).material_index = mat
    return rings


def cube(bm, center, size, rotz=0.0, mat=0):
    m = Matrix.Translation(center) @ Matrix.Rotation(rotz, 4, "Z") @ Matrix.Diagonal((*size, 1))
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = mat


def beam(bm, p1, p2, w, h=None, mat=0):
    """A square bar from p1 to p2 (struts, cables, railings, masts)."""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    if d.length < 1e-6:
        return
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    m = Matrix.Translation((p1 + p2) / 2) @ rot @ Matrix.Diagonal((w, h or w, d.length, 1))
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = mat


def extrude(bm, pts, z0, z1, mat=0, cap=True):
    """A footprint [(x, y), ...] pulled up from z0 to z1 (walls, slabs, plinths)."""
    from mathutils.geometry import tessellate_polygon
    if signed_area(pts) < 0:
        pts = pts[::-1]
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = mat
    if cap:
        for t in tessellate_polygon([[Vector((x, y, 0.0)) for x, y in pts]]):
            (x0, y0), (x1, y1), (x2, y2) = (pts[k] for k in t)
            if (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) < 0:
                t = t[::-1]
            try:
                bm.faces.new([hi[k] for k in t]).material_index = mat
            except ValueError:
                pass


def signed_area(p):
    return 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def ribbon(bm, pts, hw, z, mat=0, off=0.0, ext=True, uvl=None):
    """A flat strip of half-width hw along a polyline (roads, paths, lines), `off` metres to the left of it."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.05:
            continue
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = -uy, ux
        e = min(hw, 4.0) * 0.5 if ext else 0.0            # overlap at the joints
        a, b = (x0 - ux * e + nx * off, y0 - uy * e + ny * off), (x1 + ux * e + nx * off, y1 + uy * e + ny * off)
        f = bm.faces.new([bm.verts.new((a[0] - nx * hw, a[1] - ny * hw, z)), bm.verts.new((b[0] - nx * hw, b[1] - ny * hw, z)),
                          bm.verts.new((b[0] + nx * hw, b[1] + ny * hw, z)), bm.verts.new((a[0] + nx * hw, a[1] + ny * hw, z))])
        f.material_index = mat
        if uvl is not None:
            for lp, t in zip(f.loops, ((0, 0), (L, 0), (L, 1), (0, 1))):
                lp[uvl].uv = t


def wall(bm, pts, off, z0, z1, mat=0):
    """A vertical sheet along a polyline (parapets, fences, embankments), `off` metres to the left of it."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.05:
            continue
        nx, ny = -(y1 - y0) / L * off, (x1 - x0) / L * off
        bm.faces.new([bm.verts.new((x0 + nx, y0 + ny, z0)), bm.verts.new((x1 + nx, y1 + ny, z0)),
                      bm.verts.new((x1 + nx, y1 + ny, z1)), bm.verts.new((x0 + nx, y0 + ny, z1))]).material_index = mat


def fill(bm, pts, z, mat=0):
    """A flat polygon at height z (water, lawns, plazas)."""
    from mathutils.geometry import tessellate_polygon
    vs = [bm.verts.new((x, y, z)) for x, y in pts]
    for t in tessellate_polygon([[Vector((x, y, 0.0)) for x, y in pts]]):
        (x0, y0), (x1, y1), (x2, y2) = (pts[k] for k in t)
        if (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) < 0:
            t = t[::-1]
        try:
            bm.faces.new([vs[k] for k in t]).material_index = mat
        except ValueError:
            pass


def log(*a):
    print("pf:", *a, flush=True)


def check(ok, msg, hard=True):
    """Record a build check. A failed hard check stops the build before any render (pf_checks.report)."""
    if not ok:
        CHECKS.append((hard, msg))
    return ok
