"""placeforge engine, core: arguments, the place's config, shader-node and mesh helpers.

World convention (every module and every landmark.py uses it):
    metres, +X east, +Y north, +Z up, the map pin (place.json lat / lon) at the origin, ground at z = 0.
    A compass bearing b (0 = north, 90 = east) is the direction (sin b, cos b).
"""
import bpy, bmesh, datetime, json, math, os, sys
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
WALKS = []          # walks with their own height (steps, stages, bridge decks): (points, people, half width)
STANDS = []         # people who stand still: (x, y, z or None, heading in radians)
JETS = []           # fountain jets (object or None, x, y, z, height m, phase, burst): one show for the film and the viewer


def walk(points, people=12, width=1.6):
    """People on a way the map does not have: a stair, a stage, a bridge deck, a queue. `points` are (x, y, z) in scene
    metres, z the floor they walk on ((x, y) alone = the ground). They walk there and back, keeping right, spread over
    `width` metres. Call it from landmark.py or neighbours.py; place.json life.walks does the same with plain numbers."""
    WALKS.append(([tuple(map(float, p)) for p in points], int(people), float(width) / 2))


def stand(x, y, z=None, facing=0.0):
    """One person who stands and looks towards `facing` (compass bearing, degrees): a viewpoint, a queue, a guard."""
    STANDS.append((float(x), float(y), None if z is None else float(z), math.radians(90.0 - facing)))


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


# ---------------------------------------------------------------- moving parts: clocks, spinning parts, flags, falls
# The scene registers them, pf_export.py hands the page the same numbers, and both move them as pure functions of time,
# so the film and the page show the same motion (the pattern of jet_k / jets_update). A registered mesh object is
# never merged, thinned or baked. viewer/template.html holds the page's copy of every formula below.
CLOCKS, SPINS, FLAGS, FALLS = [], [], [], []
GLOWS = []               # lamps a project models itself: the light they throw round them after dark, see glow()
SPARKLES, BEACONS = [], []      # a tower's timed night lights, drawn by the viewer (the scene models its own for the film)


def sparkle(points, colour=(0.85, 0.92, 1.0), size=1.2, minutes=5.0, last_hour=23):
    """Flash bulbs at `points` (x, y, z) that sparkle for `minutes` on every hour after dark by the place's local time
    (place.json timezone); the last show starts at last_hour. size: metres across on the page."""
    SPARKLES.append({"points": [round(float(v), 1) for p in points for v in p], "colour": list(colour), "size": float(size),
                     "minutes": float(minutes), "last_hour": int(last_hour)})


def beacon(pivot, length=2400.0, radius=(0.4, 25.0), period=9.0, dip=2.0, colour=(0.9, 0.95, 1.0), strength=0.3, off=23.75):
    """Two opposed light beams from `pivot` that turn once in `period` s after dark, dipping `dip` degrees; `radius` is
    the beam's at the lamp and at its end; off: local hour (decimal) at which they are switched off."""
    BEACONS.append({"c": [float(v) for v in pivot], "length": float(length), "r": [float(v) for v in radius],
                    "period": float(period), "dip": float(dip), "colour": list(colour), "strength": float(strength), "off": float(off)})
WIND_TO = (1.0 / math.hypot(1.0, 0.35), 0.35 / math.hypot(1.0, 0.35))      # where the wind blows to (east, north): the page's windDir
CLOCK_DATE = "2026-06-21"          # the film's date unless place.json time.date: a render must not depend on the day it runs
_TZ = {}


def wind_strength():
    """The page's wind at rest: 1, more in rain (viewer WEATHER table). place.json look.wind scales it."""
    return float(cfg("look.wind", 1.0)) * (1.7 if str(cfg("look.weather", "fair")).lower() == "rain" else 1.0)


def clock(hour, minute, centre, normal, second=None, face_up=(0, 0, 1), step=0.0):
    """Register one dial. hour, minute, second: a mesh object or a list of them, modelled in world coordinates with the
    hand pointing to 12; they are turned about `centre` round `normal` (out of the dial) to the place's local time.
    step: seconds between the minute hand's jumps (0 = it creeps); a second hand ticks once a second."""
    n = Vector(normal).normalized()
    hands = []
    for kind, objs in (("h", hour), ("m", minute), ("s", second)):
        for o in ([] if objs is None else objs if isinstance(objs, (list, tuple)) else [objs]):
            hands.append((kind, o, o.matrix_basis.copy()))
    CLOCKS.append({"c": Vector(centre), "n": n, "up": Vector(face_up).normalized(), "hands": hands, "step": float(step)})


def spin(obj, centre, axis, rpm=None, wind=False):
    """Register a steady rotation of obj (world-space mesh as built) about the line through centre along axis, right-handed
    about the axis, rpm turns a minute. wind=True without rpm: a weather vane, modelled with its pointer toward +Y
    (north), that turns into the wind and swings a little. wind=True with rpm: turns at rpm times the wind's strength."""
    SPINS.append({"o": obj, "c": Vector(centre), "axis": Vector(axis).normalized(), "rpm": float(rpm or 0.0), "wind": bool(wind),
                  "m0": obj.matrix_basis.copy()})


def spin_angle(s, t, w):
    """Radians about the axis at t seconds in wind w. The viewer runs the same formula."""
    if s["wind"] and not s["rpm"]:
        into = math.atan2(WIND_TO[0], -WIND_TO[1])              # turn from north to where the wind comes from
        return into + (0.22 * math.sin(0.7 * t) + 0.10 * math.sin(1.9 * t + 1.0)) * min(w, 1.5)
    return 2.0 * math.pi * s["rpm"] / 60.0 * t * (w if s["wind"] else 1.0)


def flag_point(B, T, length, sag, u, v, t, w):
    """A point of the cloth: u 0..1 from the hoist to the fly, v 0..1 bottom to top. The viewer runs the same formula."""
    dx, dy = WIND_TO
    h = math.dist(B, T)
    s = u * length
    droop = min(1.45, 0.10 + 1.30 * (1.0 - min(w, 1.0)) + 0.8 * sag)
    amp = 0.11 * h * u * (0.35 + 0.65 * min(w, 2.0))
    own = 0.9 * B[0] + 1.7 * B[1]                            # each flag its own beat: a row of them must not wave as one
    ph = 2.0 * math.pi * s / (1.15 * h) - t * (3.0 + 3.0 * w) * (1.0 + 0.07 * math.sin(own)) + 1.3 * v + own
    off = amp * (math.sin(ph) + 0.35 * math.sin(2.1 * ph + 1.7))
    cs = s * math.cos(droop)
    return (B[0] + (T[0] - B[0]) * v + dx * cs - dy * off, B[1] + (T[1] - B[1]) * v + dy * cs + dx * off,
            B[2] + (T[2] - B[2]) * v - s * math.sin(droop) + 0.22 * amp * math.sin(1.3 * ph + 2.0 * v))


def _srgb(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def flag(hoist_bottom, hoist_top, length, image_or_colours, sag=0.0, name="flag"):
    """A cloth flag on a pole the scene models itself. hoist_bottom, hoist_top: the two ends of the edge on the pole;
    length: the fly in metres. image_or_colours: an image file (project-relative) or a list of linear RGB bands, top to
    bottom. sag 0..1: how much it hangs even in wind. Returns the object."""
    B, T = tuple(map(float, hoist_bottom)), tuple(map(float, hoist_top))
    img, colours = None, None
    if isinstance(image_or_colours, str):
        path = image_or_colours if os.path.isabs(image_or_colours) else os.path.join(PROJECT, image_or_colours)
        img = bpy.data.images.load(path)
    else:
        path, colours = None, [[float(x) for x in c] for c in image_or_colours]
        img = bpy.data.images.new("pf_flag_bands", 4, 16 * len(colours), alpha=True)
        px = []
        for row in range(16 * len(colours)):                  # image rows run bottom to top
            c = colours[len(colours) - 1 - row // 16]
            px += [_srgb(c[0]), _srgb(c[1]), _srgb(c[2]), 1.0] * 4
        img.pixels = px
        img.pack()
    nx, ny = 24, 10
    me = bpy.data.meshes.new(name)
    w = wind_strength()
    V = [flag_point(B, T, length, sag, i / nx, j / ny, 0.0, w) for j in range(ny + 1) for i in range(nx + 1)]
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    me.from_pydata(V, [], F)
    uv = me.uv_layers.new(name="UVMap").data
    for poly in me.polygons:
        for li in poly.loop_indices:
            k = me.loops[li].vertex_index
            uv[li].uv = ((k % (nx + 1)) / nx, (k // (nx + 1)) / ny)
    m, nt, out = new_mat("pf_flag")
    tx = nd(nt, "ShaderNodeTexImage")
    tx.image, tx.extension = img, "EXTEND"
    bsdf = principled(nt, tx.outputs["Color"], rough=0.8, spec=0.2)
    put(nt, out.inputs["Surface"], bsdf.outputs[0])
    me.materials.append(m)
    o = link_obj(bpy.data.objects.new(name, me))
    o["pf_fx"] = 1                                            # cloth is not structure: no part of the landmark's measures
    FLAGS.append({"o": o, "B": B, "T": T, "len": float(length), "sag": float(sag), "path": path, "colours": colours, "n": (nx, ny)})
    return o


def fall_sheet(points, width):
    """The shape of a fall, built the same way by the viewer (fallSheet). The polyline is resampled; steep parts are
    falling water, flat parts run along a ledge. The speed grows with the height fallen, and `tau` (seconds the water
    took to get there) is what the streaks are drawn in, so they speed up and stretch on the way down. Falling water
    stands out from the wall (a bulge per step) in three veils; a stream under 0.45 m is a round cord instead.
    Returns rows, verts [(pos, normal, x, tau, a, veil, steep, white, foot)], triangles, mist sources, tube flag."""
    P = [tuple(map(float, p)) for p in points]
    W = [float(x) for x in width] if isinstance(width, (list, tuple)) else [float(width)] * len(P)
    gx, gy = P[-1][0] - P[0][0], P[-1][1] - P[0][1]
    if math.hypot(gx, gy) < 1e-3:
        gx, gy = 0.0, -1.0
    g = math.hypot(gx, gy)
    gx, gy = gx / g, gy / g
    total = sum(math.dist(a, b) for a, b in zip(P, P[1:]))
    step = max(0.45, total / 220.0)
    drop = max(P[0][2] - P[-1][2], 0.01)
    rows, lands = [], []
    v, tau, run, fell, splash = 1.5, 0.0, 0.0, 0.0, 0.0
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        L = math.dist(a, b)
        if L < 1e-6:
            continue
        dz = max(a[2] - b[2], 0.0)
        flat = math.hypot(b[0] - a[0], b[1] - a[1])
        fx, fy = ((b[0] - a[0]) / flat, (b[1] - a[1]) / flat) if flat > 0.05 else (gx, gy)
        steep = min(1.0, max(0.0, (dz / L - 0.2) / 0.5))
        bulge = min(0.16 * dz, 0.9) * steep
        nx, ny, nz = fx * dz / L, fy * dz / L, flat / L                # out of the face the water runs over
        n = max(1, int(math.ceil(L / step)))
        for k in range(n + (1 if i == len(P) - 2 else 0)):
            f = k / n
            ds = L / n if rows else 0.0
            d = dz / n if rows else 0.0
            if steep > 0.3:
                v = math.sqrt(v * v + 11.8 * d)
                fell += d
                splash *= math.exp(-ds / 1.5)
            else:
                if fell > 1.5:
                    splash = min(1.0, fell / 4.0)
                    if fell >= 6.0:
                        lands.append(((a[0], a[1], a[2]), fx, fy, (W[i]) / 2, fell))
                    fell = 0.0
                v += (1.5 - v) * min(1.0, ds / 3.0)
                splash *= math.exp(-ds / 2.5)
            v = min(13.0, v)
            tau += ds / v
            run += ds
            white = max(splash, min(1.0, max(0.0, (fell - 0.3) / 4.5)))
            rows.append((tuple(a[c] + (b[c] - a[c]) * f for c in range(3)), (fx, fy), (nx, ny, nz), (W[i] + (W[i + 1] - W[i]) * f) / 2,
                         steep, bulge * math.sin(math.pi * f), white, max(0.0, min(1.0, (P[0][2] - (a[2] - dz * f)) / drop)), tau, run))
    tube = max(W) <= 0.45
    veils = 1 if tube else 3
    across = 8
    V, F = [], []
    nr = len(rows)
    for k in range(veils):
        base = len(V)
        for r, (p, fwd, out, hw, steep, bulge, white, foot, tau, run) in enumerate(rows):
            # the side vector follows the course over a few metres, so a bend does not fold the sheet
            p0, p1 = rows[max(0, r - 4)][0], rows[min(nr - 1, r + 4)][0]
            tx, ty = p1[0] - p0[0], p1[1] - p0[1]
            tl = math.hypot(tx, ty)
            if tl < 0.3 or tx * gx + ty * gy < 0.2 * tl:
                tx, ty, tl = gx, gy, 1.0
            sx, sy = -ty / tl, tx / tl
            jag = 0.6 * math.sin(run * 2.3 + 2.1 * k) + 0.4 * math.sin(run * 5.3 + 4.7 * k)
            h = hw * (0.72, 1.0, 1.3)[k] * (1.0 + 0.28 * jag + 0.22 * foot * steep)
            shift = 0.0 if tube else hw * 0.16 * math.sin(run * 0.9 + 2.4 * k)
            for i in range(across + 1):
                if tube:
                    ang = 2.0 * math.pi * i / across
                    cs, sn = math.cos(ang), math.sin(ang)
                    nv = (sx * cs + out[0] * sn, sy * cs + out[1] * sn, out[2] * sn)
                    rad = hw * (1.0 + 0.22 * jag)
                    wob = hw * 0.5 * math.sin(run * 3.1) * foot
                    pos = (p[0] + nv[0] * rad + out[0] * bulge + sx * wob, p[1] + nv[1] * rad + out[1] * bulge + sy * wob, p[2] + nv[2] * rad + out[2] * bulge)
                    V.append((pos, nv, hw * ang, tau, 0.0, k, steep, white, foot))
                else:
                    a = 2.0 * i / across - 1.0
                    lift = bulge * (0.35, 1.0, 1.7)[k] + (0.05 * k + 0.22 * h * (1.0 - a * a)) * steep + 0.03 * k
                    pos = (p[0] + sx * (h * a + shift) + out[0] * lift, p[1] + sy * (h * a + shift) + out[1] * lift, p[2] + out[2] * lift)
                    nv = (out[0] * 0.8 + sx * a * 0.4, out[1] * 0.8 + sy * a * 0.4, out[2] * 0.8 + 1.2)
                    q = math.sqrt(sum(c * c for c in nv))
                    V.append((pos, tuple(c / q for c in nv), h * a + shift, tau, a, k, steep, white, foot))
        for r in range(nr - 1):
            for i in range(across):
                q = base + r * (across + 1) + i
                F.append((q, q + 1, q + across + 2))
                F.append((q, q + across + 2, q + across + 1))
    # mist at the foot and at every big landing on the way; none for a thin stream under 6 m
    wf = W[-1] / 2
    mist = []
    if drop >= 6.0 or (2 * wf >= 1.5 and drop >= 3.0):
        p, fwd = rows[-1][0], rows[-1][1]
        for q, fx, fy, hw, fell in lands + [(p, fwd[0], fwd[1], wf, drop)]:
            R = min(0.05 * fell + 0.5 * hw, 4.0)
            mist.append((q, (fx, fy), hw, R, min(0.1 * fell, 4.0), 10 if q != p else 20))
    return rows, V, F, mist, tube


def mist_puff(src, i, t):
    """Puff i of one mist source at t seconds: (x, y, z, radius, strength). The viewer runs the same formula."""
    p, f, hw, R, rise, n = src
    h1, h2, h3 = (i * 0.6180339887) % 1.0, (i * 0.7548776662) % 1.0, (i * 0.5698402909) % 1.0
    life = (t / (2.6 + 0.35 * R + 1.5 * h3) + h1) % 1.0
    side = (h2 - 0.5) * 2.0 * (hw + 0.5 * R * life)
    out = R * (0.4 * h3 + 0.8 * life - 0.3)          # round the foot, a little more downstream
    drift = life * life * R * 0.9
    return (p[0] - f[1] * side + f[0] * out + WIND_TO[0] * drift, p[1] + f[0] * side + f[1] * out + WIND_TO[1] * drift,
            p[2] + 0.15 * R + rise * life * (0.35 + 0.65 * h2), R * (0.28 + 0.55 * life),
            math.sin(math.pi * life) * (0.6 + 0.4 * h3))


def fall(points, width, name="waterfall"):
    """A waterfall or cascade: points is the polyline of its lip and steps from the top to the pool, width one number or
    one per point. The water breaks into strands toward the sides and the foot, speeds up as it drops, turns white where
    it breaks and throws up mist in proportion to the drop (none for a thin stream under 6 m). Returns the object."""
    rows, V, F, sources, tube = fall_sheet(points, width)
    me = bpy.data.meshes.new(name)
    me.from_pydata([v[0] for v in V], [], F)
    flow, veil = me.uv_layers.new(name="flow"), me.uv_layers.new(name="veil")
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = V[me.loops[li].vertex_index]
            flow.data[li].uv = (v[2], v[3])
            veil.data[li].uv = (v[4], v[5])
    state = me.attributes.new("pf_state", "FLOAT_VECTOR", "POINT")
    state.data.foreach_set("vector", [c for v in V for c in (v[6], v[7], v[8])])
    m, nt, out = new_mat("pf_fall")

    def uvmap(n):
        u = nd(nt, "ShaderNodeUVMap")
        u.uv_map = n
        return sep(nt, u.outputs[0])

    def clamp01(x):
        return M(nt, "MINIMUM", M(nt, "MAXIMUM", x, 0.0), 1.0)

    def noise(a, b, c, lo=0.32, hi=0.68):                 # Blender's noise bunches round 0.5: spread it to 0..1
        return maprange(nt, noise_t(nt, comb(nt, a, b, c), 1.0, detail=0.0), lo, hi, 0.0, 1.0)

    x, tau = uvmap("flow")[:2]
    a, k = uvmap("veil")[:2]
    st = nd(nt, "ShaderNodeAttribute")
    st.attribute_name = "pf_state"
    steep, white, foot = sep(nt, st.outputs["Vector"])[:3]
    d = M(nt, "SUBTRACT", tau, M(nt, "MULTIPLY", time_value(nt), M(nt, "ADD", 0.88, M(nt, "MULTIPLY", k, 0.12))))
    n1 = noise(M(nt, "ADD", M(nt, "MULTIPLY", x, 4.2), M(nt, "MULTIPLY", k, 5.3)), M(nt, "MULTIPLY", d, 1.7), M(nt, "MULTIPLY", k, 3.1))
    n2 = noise(M(nt, "MULTIPLY", x, 11.0), M(nt, "MULTIPLY", d, 5.0), k)
    n3 = noise(M(nt, "ADD", M(nt, "MULTIPLY", x, 0.9), M(nt, "MULTIPLY", k, 2.0)), M(nt, "MULTIPLY", d, 0.9), 5.0)
    body = M(nt, "ADD", M(nt, "MULTIPLY", n1, 0.55), M(nt, "ADD", M(nt, "MULTIPLY", n2, 0.2), M(nt, "MULTIPLY", n3, 0.25)))
    if tube:
        bead = noise(M(nt, "MULTIPLY", x, 2.0), M(nt, "MULTIPLY", d, 16.0), 2.0)
        body_bead = M(nt, "ADD", M(nt, "MULTIPLY", body, 0.3), M(nt, "MULTIPLY", bead, 0.7))
        alpha = M(nt, "ADD", 0.12, M(nt, "MULTIPLY", clamp01(M(nt, "DIVIDE", M(nt, "SUBTRACT", body_bead, 0.35), 0.3)), 0.66))
        gap = M(nt, "MULTIPLY", clamp01(M(nt, "DIVIDE", M(nt, "SUBTRACT", foot, 0.3), 0.55)), M(nt, "MULTIPLY", 0.97, M(nt, "LESS_THAN", bead, 0.475)))
        alpha = M(nt, "MULTIPLY", alpha, M(nt, "SUBTRACT", 1.0, gap))
        alpha = M(nt, "MULTIPLY", alpha, M(nt, "SUBTRACT", 1.0, clamp01(M(nt, "DIVIDE", M(nt, "SUBTRACT", foot, 0.9), 0.1))))      # no blunt end
    else:
        ragged = M(nt, "ADD", M(nt, "ADD", M(nt, "ABSOLUTE", a), M(nt, "MULTIPLY", M(nt, "SUBTRACT", n2, 0.5), 0.5)), M(nt, "MULTIPLY", M(nt, "SUBTRACT", noise(M(nt, "ADD", M(nt, "MULTIPLY", x, 1.1), k), M(nt, "MULTIPLY", d, 1.5), 9.0), 0.5), 0.9))
        edge = M(nt, "SUBTRACT", 1.0, clamp01(M(nt, "DIVIDE", M(nt, "SUBTRACT", ragged, 0.45), 0.5)))
        veil_thr = M(nt, "ADD", 0.27, M(nt, "ADD", M(nt, "MULTIPLY", M(nt, "MINIMUM", k, 1.0), 0.13), M(nt, "MULTIPLY", M(nt, "MAXIMUM", M(nt, "SUBTRACT", k, 1.0), 0.0), 0.16)))
        thr = M(nt, "ADD", veil_thr, M(nt, "ADD", M(nt, "MULTIPLY", M(nt, "MULTIPLY", a, a), 0.24), M(nt, "MULTIPLY", M(nt, "MULTIPLY", foot, steep), 0.13)))
        sheet = M(nt, "MULTIPLY", clamp01(M(nt, "DIVIDE", M(nt, "SUBTRACT", body, M(nt, "SUBTRACT", thr, 0.09)), 0.2)),
                  M(nt, "ADD", 0.62, M(nt, "MULTIPLY", white, 0.36)))
        ledge = M(nt, "ADD", 0.45, M(nt, "MULTIPLY", body, 0.35))
        alpha = M(nt, "MULTIPLY", edge, M(nt, "ADD", ledge, M(nt, "MULTIPLY", M(nt, "SUBTRACT", sheet, ledge), steep)))
    lip = M(nt, "ADD", tau, M(nt, "ADD", M(nt, "MULTIPLY", M(nt, "SUBTRACT", n3, 0.5), 0.9), M(nt, "MULTIPLY", M(nt, "SUBTRACT", n1, 0.5), 0.4)))
    alpha = M(nt, "MULTIPLY", alpha, clamp01(M(nt, "DIVIDE", lip, 0.6)))      # no cut line at the lip
    w = clamp01(M(nt, "ADD", M(nt, "MULTIPLY", white, 0.85), M(nt, "MULTIPLY", clamp01(M(nt, "DIVIDE", M(nt, "SUBTRACT", n2, 0.55), 0.4)), 0.6)))
    if tube:
        w = M(nt, "MULTIPLY", w, M(nt, "ADD", 0.3, M(nt, "MULTIPLY", clamp01(M(nt, "DIVIDE", M(nt, "SUBTRACT", foot, 0.2), 0.7)), 0.7)))
    bsdf = principled(nt, mix(nt, w, rgba((0.17, 0.25, 0.28)), rgba((0.94, 0.96, 0.98))), rough=0.45, spec=0.3)
    put(nt, bsdf.inputs["Alpha"], alpha)
    put(nt, out.inputs["Surface"], bsdf.outputs[0])
    me.materials.append(m)
    o = link_obj(bpy.data.objects.new(name, me))
    o["pf_fx"] = 1
    mist = []
    if sources:
        mm, mt, mo = new_mat("pf_mist")
        mb = principled(mt, rgba((0.97, 0.99, 1.0)), rough=1.0, spec=0.0)
        lw = nd(mt, "ShaderNodeLayerWeight")
        put(mt, mb.inputs["Alpha"], M(mt, "MULTIPLY", M(mt, "POWER", M(mt, "SUBTRACT", 1.0, lw.outputs["Facing"]), 2.5), 0.25))
        put(mt, mo.inputs["Surface"], mb.outputs[0])
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        ball = mesh_obj(name + " mist", bm, [mm], smooth=True)
        mist.append(ball)
        for _ in range(sum(s[5] for s in sources) - 1):
            mist.append(link_obj(bpy.data.objects.new(name + " mist", ball.data)))
        for q in mist:
            q["pf_fx"] = 1
    f = {"o": o, "mist": mist, "sources": sources, "points": [list(map(float, p)) for p in points],
         "width": list(width) if isinstance(width, (list, tuple)) else float(width), "name": name}
    FALLS.append(f)
    _place_mist(f, 0.0)
    return o


def _place_mist(f, t):
    balls = iter(f["mist"])
    for src in f["sources"]:
        for i in range(src[5]):
            x, y, z, r, a = mist_puff(src, i, t)
            q = next(balls)
            r = max(r * (0.35 + 0.65 * a), 0.01)          # a puff is born small and thins away
            q.location, q.scale = (x, y, z), (r, r, r * 0.75)


def moving_objects():
    """Every object a registered mover owns: kept out of the page's static meshes, the bake and the model checks."""
    out = [o for c in CLOCKS for _, o, _ in c["hands"]] + [s["o"] for s in SPINS] + [f["o"] for f in FLAGS]
    for f in FALLS:
        out += [f["o"]] + f["mist"]
    return out + [r["o"] for r in rides()]


def place_tz():
    """The place's time zone from place.json "timezone" (IANA name); without one, whole hours from the longitude."""
    name, lon = cfg("timezone"), float(cfg("lon", 0.0))
    key = (name, lon)
    if key not in _TZ:
        try:
            from zoneinfo import ZoneInfo
            _TZ[key] = ZoneInfo(name)
        except Exception:
            h = int(math.floor(lon / 15.0 + 0.5))
            log("clock: %s: taking UTC%+d from the longitude" % ("no timezone in place.json" if not name else "timezone %r unknown here" % name, h))
            _TZ[key] = datetime.timezone(datetime.timedelta(hours=h))
    return _TZ[key]


def _solar(day_of_year):
    """(declination rad, equation of time minutes), NOAA's short series: good to about a minute."""
    g = 2.0 * math.pi / 365.0 * (day_of_year - 1)
    eot = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
           - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    return dec, eot


def sun_time(date, lat, lon, elevation, bearing):
    """The UTC moment on `date` when the sun stands `elevation` degrees high: in the afternoon for a bearing of 180 to
    360 degrees, else in the morning. A height the sun never reaches that day gives noon (too high) or midnight."""
    dec, eot = _solar(date.timetuple().tm_yday)
    f = math.radians(lat)
    c = (math.sin(math.radians(elevation)) - math.sin(f) * math.sin(dec)) / max(math.cos(f) * math.cos(dec), 1e-9)
    H = math.degrees(math.acos(max(-1.0, min(1.0, c))))
    hours = 12.0 + (H if bearing % 360.0 >= 180.0 else -H) / 15.0 - lon / 15.0 - eot / 60.0
    return datetime.datetime(date.year, date.month, date.day, tzinfo=datetime.timezone.utc) + datetime.timedelta(hours=hours)


def local_seconds(utc):
    """Seconds since local midnight at the place for an aware datetime, summer time included."""
    d = utc.astimezone(place_tz())
    return d.hour * 3600 + d.minute * 60 + d.second + d.microsecond / 1e6


def film_clock():
    """Local seconds of day at film second 0: place.json time.<tod>.clock "HH:MM" (or the argument clock=HH:MM), else
    the time the shot's sun stands where it does. A night preset's "sun" is the moon, so night is 21:00."""
    text = arg("clock") or cfg("time.%s.clock" % tod()) or ("21:00" if tod() == "night" else None)
    if text:
        h, m = str(text).split(":")[:2]
        return int(h) * 3600.0 + int(m) * 60.0
    date = datetime.date.fromisoformat(str(cfg("time.date", CLOCK_DATE)))
    return local_seconds(sun_time(date, float(cfg("lat")), float(cfg("lon")), float(arg("sun_el", cfg("time.%s.sun_elevation" % tod(), 45))),
                                  float(arg("sun_bearing", cfg("time.%s.sun_bearing" % tod(), 150)))))


def hand_angles(secs, step=0.0):
    """Degrees clockwise from 12 of the hour, minute and second hands at `secs` past local midnight."""
    m = math.floor(secs / step) * step if step else secs
    return {"h": (secs % 43200.0) / 120.0, "m": (m % 3600.0) / 10.0, "s": math.floor(secs % 60.0) * 6.0}


def _turn(o, m0, c, axis, angle):
    loc, rot, sca = (Matrix.Translation(c) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-c) @ m0).decompose()
    o.rotation_mode = "QUATERNION"
    o.location, o.rotation_quaternion, o.scale = loc, rot, sca


def movers_update(t):
    """Everything registered, placed for film second t."""
    if CLOCKS:
        secs = film_clock() + t
        for c in CLOCKS:
            a = hand_angles(secs, c["step"])
            for kind, o, m0 in c["hands"]:
                _turn(o, m0, c["c"], c["n"], -math.radians(a[kind]))     # clockwise seen from outside
    w = wind_strength()
    for s in SPINS:
        _turn(s["o"], s["m0"], s["c"], s["axis"], spin_angle(s, t, w))
    for f in FLAGS:
        nx, ny = f["n"]
        me = f["o"].data
        me.vertices.foreach_set("co", [x for j in range(ny + 1) for i in range(nx + 1)
                                       for x in flag_point(f["B"], f["T"], f["len"], f["sag"], i / nx, j / ny, t, w)])
        me.update()
    for f in FALLS:
        _place_mist(f, t)
    for r in rides():
        _place_ride(r, t)


# ------------------------------------------------------------------ rides: things that follow a path (cable cabins, boats, gliders)
RIDES = []               # a project may hand over its own list (pf.RIDES = [...], same fields): see rides()
_OWN_RIDES = []          # the ones registered with pf.ride, kept even if a project replaces RIDES
_rides_hooked = True     # a project that carried rides itself checks this before it wraps movers_update: nothing to do


def ride(obj, path, mode="loop", speed=1.0, s0=0.0, ramp=1.0, dwell=0.0, yaw=None, roll=0.0, off=None, rock=(), bob=(0, 1, 0),
         water=False, summer=False, stations=None):
    """Move obj along path, a polyline of (x, y, z) in scene metres. obj is modelled in its own axes (+X forward) with its
    origin at the point that follows the path. mode: "loop" round and round (close the path), "shuttle" to and fro with
    `dwell` seconds at each end and `ramp` seconds to reach `speed`, "once" start to end, hidden for `dwell` seconds, again.
    speed m/s; s0 where it starts (metres; for a shuttle, seconds into its cycle). yaw: a fixed heading in radians
    instead of the path's. roll: banked, radians. off: (x, y, z) from the path point in the rider's axes. rock: turns
    (axis "X", "Y" or "Z", amplitude, period s, phase, middle), radians. bob: (metres, period s, phase) up and down.
    water: it floats, and check moving holds it to the water. summer: the page hides it in winter. stations: the two
    points a shuttle serves, checked against the ends of the path. Returns the ride."""
    if len(path) < 2:
        raise ValueError("pf.ride: the path of %s needs two points or more" % obj.name)
    cum = [0.0]
    for a, b in zip(path, path[1:]):
        cum.append(cum[-1] + math.dist(a, b))
    obj["pf_fx"] = 1
    r = dict(o=obj, path=[tuple(map(float, p)) for p in path], cum=cum, len=cum[-1], mode=mode, speed=float(speed), s0=float(s0), ramp=float(ramp),
             dwell=float(dwell), yaw=yaw, roll=roll, off=off, rock=list(rock), bob=tuple(bob), water=water, summer=summer)
    if stations:
        r["stations"] = [tuple(map(float, p)) for p in stations]
    RIDES.append(r)
    _OWN_RIDES.append(r)
    _place_ride(r, 0.0)
    return r


def rides():
    return list(RIDES) + [r for r in _OWN_RIDES if not any(r is q for q in RIDES)]


def ride_travelled(r, t):
    """Metres along the path at film second t, or None while the rider is out of sight."""
    L, v = r["len"], r["speed"]
    if r["mode"] == "loop":
        return (r["s0"] + v * t) % L if L else 0.0
    if r["mode"] == "once":
        s = (r["s0"] + v * t) % ((L + r["dwell"] * v) or 1.0)
        return s if s <= L else None
    if not v or not L:
        return 0.0
    a, d = r["ramp"], r["dwell"]
    T = L / v + a
    u = (r["s0"] + t) % (2 * (T + d))

    def run(u):
        if u < a:
            return v * u * u / (2 * a)
        if u < T - a:
            return v * (u - a / 2)
        return L - v * (T - u) ** 2 / (2 * a)
    if u < T:
        return run(u)
    if u < T + d:
        return L
    if u < 2 * T + d:
        return L - run(u - T - d)
    return 0.0


def ride_state(r, t):
    """(x, y, z, heading) of the point on the path at film second t, or None while hidden. The page runs the same."""
    s = ride_travelled(r, t)
    if s is None:
        return None
    P, C = r["path"], r["cum"]
    lo, hi = 1, len(P) - 1
    while lo < hi:
        m = (lo + hi) // 2
        if C[m] < s:
            lo = m + 1
        else:
            hi = m
    a, b = P[lo - 1], P[lo]
    f = min(max((s - C[lo - 1]) / ((C[lo] - C[lo - 1]) or 1), 0.0), 1.0)
    x, y, z = (a[i] + (b[i] - a[i]) * f for i in range(3))
    amp, per, ph = r["bob"]
    if amp:
        z += amp * math.sin(2 * math.pi * t / per + ph)
    return x, y, z, r["yaw"] if r["yaw"] is not None else math.atan2(b[1] - a[1], b[0] - a[0])


def ride_pose(r, t):
    """4x4 matrix of the rider at film second t (None: hidden)."""
    q = ride_state(r, t)
    if q is None:
        return None
    M4 = Matrix.Translation(q[:3]) @ Matrix.Rotation(q[3], 4, "Z")
    if r["roll"]:
        M4 = M4 @ Matrix.Rotation(r["roll"], 4, "X")
    if r["off"]:
        M4 = M4 @ Matrix.Translation(r["off"])
    for axis, amp, per, ph, mid in r["rock"]:
        M4 = M4 @ Matrix.Rotation(mid + amp * math.sin(2 * math.pi * t / per + ph), 4, axis)
    return M4


def _place_ride(r, t):
    M4 = ride_pose(r, t)
    r["o"].hide_render = M4 is None
    if M4 is not None:
        r["o"].matrix_basis = M4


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


LAKES = []                # the map's water polygons, set by pf_city before terrain_dry
SEAS, ISLES = [], []      # the sea's polygons and the islands in them
KEEP = set()              # (x, y) of ground points the page's thinning must leave alone, in decimetres
TIDAL = set()             # indices in LAKES of the water lake_levels found level with the sea
WET_AT = []               # pf_city's own water test, kept by terrain_dry for fill_ground
LEVELS, SPANS = {}, []    # {index in LAKES: its one height}, and which points of the water mesh belong to which polygon


def _lake_cells(g, poly):
    """The grid cells inside a polygon, as a mask."""
    import numpy as np
    m = np.zeros((g["ny"], g["nx"]), bool)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    i0, i1 = max(0, int((min(xs) - g["x0"]) / g["step"])), min(g["nx"], int((max(xs) - g["x0"]) / g["step"]) + 2)
    j0, j1 = max(0, int((min(ys) - g["y0"]) / g["step"])), min(g["ny"], int((max(ys) - g["y0"]) / g["step"]) + 2)
    if i0 >= i1 or j0 >= j1:
        return m
    X, Y = np.meshgrid(g["x0"] + np.arange(i0, i1) * g["step"], g["y0"] + np.arange(j0, j1) * g["step"])
    c = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if ay != by:
            c ^= ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / (by - ay) + ax)
    m[j0:j1, i0:i1] = c
    return m


def water_bodies():
    """LAKES in groups that are one sheet of water: [[index, ...], ...] and the length of the cuts inside each group. The map fetcher cuts a
    river or lake with islands into pieces along straight north-south and east-west lines. Pieces that meet along such a line belong together;
    polygons that only share a mapped edge (a weir, a lock gate) do not."""
    up, seams, cut = list(range(len(LAKES))), {}, [0.0] * len(LAKES)

    def root(n):
        while up[n] != n:
            n = up[n]
        return n
    for n, poly in enumerate(LAKES):
        for a, b in zip(poly, poly[1:] + poly[:1]):
            for ax in (0, 1):
                if abs(a[ax] - b[ax]) < 0.006 and abs(a[1 - ax] - b[1 - ax]) > 0.5:
                    seams.setdefault((ax, round(a[ax], 1)), []).append((min(a[1 - ax], b[1 - ax]), max(a[1 - ax], b[1 - ax]), n))
    for rows in seams.values():
        for i, (lo, hi, n) in enumerate(rows):
            for lo2, hi2, m in rows[i + 1:]:
                w = min(hi, hi2) - max(lo, lo2)
                if m != n and w > 0.5:
                    up[root(m)] = root(n)
                    cut[n] += w
                    cut[m] += w
    out = {}
    for n in range(len(LAKES)):
        out.setdefault(root(n), []).append(n)
    return [(g, sum(cut[n] for n in g)) for g in out.values()]


def lake_levels():
    """One water level for each still water polygon: {index: height}. The survey under a lake is rough (trees and roofs on
    its bank, a coarse grid), and a sheet draped on it tilts by metres. A long thin polygon that really falls is a river."""
    import numpy as np
    out, tidal = {}, []
    TIDAL.clear()
    if not cfg("terrain.level_lakes", True):
        return out
    sea = sea_level()
    for group, cut in water_bodies():
        rings = [LAKES[n] for n in group]
        per = sum(math.dist(p[:2], q[:2]) for r in rings for p, q in zip(r, r[1:] + r[:1])) - cut
        ar = sum(abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(r, r[1:] + r[:1]))) / 2 for r in rings)
        for k in ("fine", "coarse"):
            g = TERRAIN.get(k)
            if not g:
                continue
            v = g["z"][np.logical_or.reduce([_lake_cells(g, r) for r in rings])]
            if v.size < 3:
                continue
            lo, hi = np.percentile(v, 10), np.percentile(v, 90)
            if sea is not None and ar > 2e5 and np.percentile(v, 40) - sea < 3.0:
                tidal += [(n, v) for n in group]          # a harbour, an estuary, a tidal river: level however long it is
                break
            if hi - lo > 1.0 and (4 * math.pi * ar / max(per * per, 1.0) < 0.08 or per > 4000 and hi - lo > 6.0):
                break                                     # a river on its way down
            out.update({n: float(np.percentile(v, 30)) for n in group})
            break
    if tidal:                                             # its pieces share one height, or a step runs across the water where they meet
        lv = float(np.percentile(np.concatenate([v for _, v in tidal]), 30))
        out.update({n: lv for n, _ in tidal})
        TIDAL.update(n for n, _ in tidal)
        shore = {(round(p[0], 1), round(p[1], 1)) for n, _ in tidal for p in LAKES[n]}
        left = [n for n, h in out.items() if h != lv and abs(h - lv) < 3.0]      # docks and small pieces that touch it
        while True:
            more = [n for n in left if any((round(p[0], 1), round(p[1], 1)) in shore for p in LAKES[n])]
            if not more:
                break
            for n in more:
                out[n] = lv
                shore |= {(round(p[0], 1), round(p[1], 1)) for p in LAKES[n]}
            left = [n for n in left if n not in more]
        log("terrain: %d tidal water(s) share one height, %.1f m" % (sum(h == lv for h in out.values()), lv))
    return out


def sea_level():
    """Mean sea level in the terrain grids' own units, or None where the pin's height is unknown."""
    if not TERRAIN or TERRAIN.get("pin_m") is None or not cfg("terrain.sea_level", True):
        return None
    return -float(TERRAIN["pin_m"]) / (TERRAIN.get("scale") or 1.0)


def _river_field(g, c):
    """A running river's surface over the cells c: the survey's low values in blocks of about 100 m, smoothed and carried
    between the blocks. Level from bank to bank, falling gently along the course; bridges and trees in the survey are gone."""
    import numpy as np
    n = max(4, int(round(100.0 / g["step"])))
    ty, tx = -(-g["ny"] // n), -(-g["nx"] // n)
    J, I = np.nonzero(c)
    z, t = g["z"][J, I], (J // n) * tx + I // n
    val, w = np.zeros(ty * tx), np.zeros(ty * tx)
    order = np.argsort(t, kind="stable")
    cuts = np.flatnonzero(np.diff(t[order])) + 1
    for part in np.split(order, cuts):
        val[t[part[0]]], w[t[part[0]]] = np.percentile(z[part], 25), len(part)
    V, W = (val * w).reshape(ty, tx), w.reshape(ty, tx)

    def spread(a):
        p = np.pad(a, 1)
        return 0.5 * a + 0.125 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) + 0.02 * (p[:-2, :-2] + p[2:, 2:] + p[:-2, 2:] + p[2:, :-2])
    for _ in range(2):
        V, W = spread(V), spread(W)
    fy, fx = np.clip((J + 0.5) / n - 0.5, 0, ty - 1), np.clip((I + 0.5) / n - 0.5, 0, tx - 1)
    j, i = np.minimum(fy.astype(int), max(ty - 2, 0)), np.minimum(fx.astype(int), max(tx - 2, 0))
    a, b = fy - j, fx - i
    j1, i1 = np.minimum(j + 1, ty - 1), np.minimum(i + 1, tx - 1)
    num = den = 0.0
    for jj, ii, k in ((j, i, (1 - a) * (1 - b)), (j1, i, a * (1 - b)), (j, i1, (1 - a) * b), (j1, i1, a * b)):
        num, den = num + V[jj, ii] * k, den + W[jj, ii] * k
    out = g["z"].copy()
    out[J, I] = np.where(den > 1e-9, num / np.maximum(den, 1e-9), z)
    return out


def terrain_dry(in_water):
    """After the map is read: fill the water cells of the dry field from the banks (repeated averaging of dry
    neighbours), and push the real ground a little under the water surface so the two never fight."""
    if not TERRAIN:
        return
    import numpy as np
    WET_AT.clear()
    WET_AT.append(in_water)
    levels, most = lake_levels(), 0.0
    LEVELS.clear()
    LEVELS.update(levels)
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
        still = []
        sea = sea_level()
        if sea is not None:
            near = wet.copy()               # and the seabed cells along its edge, or the surface dips where the grids meet
            for _ in range(2):
                near = near | np.roll(near, 1, 0) | np.roll(near, -1, 0) | np.roll(near, 1, 1) | np.roll(near, -1, 1)
            low = near & (g["z"] < sea)
            if low.any():
                g["z"][low] = sea
                log("terrain: %s grid, %d water cells below sea level lifted to it (%.1f m)" % (k, int(low.sum()), sea))
            salt = np.zeros((ny, nx), bool)
            for q in SEAS:
                salt |= _lake_cells(g, q)
            for q in ISLES:
                salt &= ~_lake_cells(g, q)
            salt &= wet
            if salt.any():                      # spray, piers and cliffs in the survey stand up to 30 m over the sea's surface
                g["z"][salt] = sea
                still.append((salt, sea))
        if cfg("terrain.level_lakes", True):
            run = np.zeros((ny, nx), bool)
            for n, q in enumerate(LAKES):
                if n not in levels:
                    run |= _lake_cells(g, q) & wet
            for c, _ in still:
                run &= ~c
            if run.any():
                g["z"] = _river_field(g, run)
                still.append((run, None))
        for n, lv in levels.items():
            c = _lake_cells(g, LAKES[n]) & wet
            if c.any():
                most = max(most, float(np.abs(g["z"][c] - lv).max()))
                g["z"][c] = lv
                still.append((c, lv))
        if still:                         # a cell the coarse water mask calls wet and no polygon covers: the height of the water beside it
            got = np.zeros((ny, nx), bool)
            for c, _ in still:
                got |= c
            for _ in range(2):
                p0, z0 = np.pad(got, 1), np.pad(np.where(got, g["z"], 0.0), 1)
                cnt = sum(p0[a:a + ny, b:b + nx].astype(float) for a in (0, 1, 2) for b in (0, 1, 2))
                num = sum(z0[a:a + ny, b:b + nx] for a in (0, 1, 2) for b in (0, 1, 2))
                add = wet & ~got & (cnt > 0)
                g["z"][add] = num[add] / cnt[add]
                got |= add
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
        deep = np.pad(wet, 1, mode="edge")  # and deeper away from the shore: the page's simplified ground has slivers hundreds of metres long
        for step in (1.5, 1.5, 2.0):        # that may rise a metre above the real one, and would show as a strip across the lake
            deep[1:-1, 1:-1] = deep[1:-1, 1:-1] & deep[:-2, 1:-1] & deep[2:, 1:-1] & deep[1:-1, :-2] & deep[1:-1, 2:]
            deep = np.pad(deep[1:-1, 1:-1], 1, mode="edge")
            z[deep[1:-1, 1:-1]] -= step
        if k == "fine" and wet.any():       # the outermost line of the fine grid lies on the coarse grid's cells: under water it stays below them too
            for e, inner in (((slice(None), 0), (slice(None), 1)), ((slice(None), -1), (slice(None), -2)), ((0, slice(None)), (1, slice(None))), ((-1, slice(None)), (-2, slice(None)))):
                m = wet[inner] & ~wet[e]
                z[e] = np.where(m, z[inner], z[e])
        g["bed"] = z
        for c, lv in still:               # the water's own height one cell past its shore, or its edge climbs the bank
            pad, n_ = np.pad(c, 1), c.copy()          # (padded: a lake on one edge of the grid must not touch the other)
            for dj in (0, 1, 2):
                for di in (0, 1, 2):
                    n_ |= pad[dj:dj + ny, di:di + nx]
            ring = n_ & ~wet
            if lv is not None:
                g["z"][ring] = lv
                continue
            z0, m0 = np.pad(np.where(c, g["z"], 0.0), 1), pad.astype(float)      # a river: the mean of the water beside it
            num = sum(z0[dj:dj + ny, di:di + nx] for dj in (0, 1, 2) for di in (0, 1, 2))
            cnt = sum(m0[dj:dj + ny, di:di + nx] for dj in (0, 1, 2) for di in (0, 1, 2))
            g["z"][ring] = num[ring] / cnt[ring]
    if levels:
        log("terrain: %d still water(s) laid level (moved by up to %.1f m)" % (len(levels), most))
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


def gz_arr(x, y, field="dry"):
    """pf.gz for whole arrays of points at once."""
    import numpy as np
    x, y = np.asarray(x, float), np.asarray(y, float)
    out, todo = np.zeros(len(x)), np.ones(len(x), bool)
    if not TERRAIN:
        return out
    for k in ("fine", "coarse"):
        g = TERRAIN.get(k)
        if not g or not todo.any():
            continue
        z = np.asarray(g[field if field in g else "z"], float)
        fx, fy = (x - g["x0"]) / g["step"], (y - g["y0"]) / g["step"]
        m = todo & (fx >= 0) & (fy >= 0) & (fx <= g["nx"] - 1) & (fy <= g["ny"] - 1)
        i, j = np.minimum(fx[m].astype(int), g["nx"] - 2), np.minimum(fy[m].astype(int), g["ny"] - 2)
        a, b = fx[m] - i, fy[m] - j
        z00, z10, z01, z11 = z[j, i], z[j, i + 1], z[j + 1, i], z[j + 1, i + 1]
        out[m] = np.where(a >= b, z00 + a * (z10 - z00) + b * (z11 - z10), z00 + b * (z01 - z00) + a * (z11 - z01))
        todo &= ~m
    if todo.any():
        g = TERRAIN.get("coarse") or TERRAIN.get("fine")
        z = np.asarray(g[field if field in g else "z"], float)
        i = np.clip(np.rint((x[todo] - g["x0"]) / g["step"]).astype(int), 0, g["nx"] - 1)
        j = np.clip(np.rint((y[todo] - g["y0"]) / g["step"]).astype(int), 0, g["ny"] - 1)
        out[todo] = z[j, i]
    return out * TERRAIN["scale"]


def gz_min(pts):
    """The lowest ground under a footprint (corners, edge midpoints and centre): where its walls start."""
    if not TERRAIN:
        return 0.0
    n = len(pts)
    cx, cy = sum(q[0] for q in pts) / n, sum(q[1] for q in pts) / n
    s = [gz(cx, cy)] + [gz(x, y) for x, y in pts[:: max(1, n // 12)]]
    s += [gz((pts[i][0] + pts[(i + 1) % n][0]) / 2, (pts[i][1] + pts[(i + 1) % n][1]) / 2) for i in range(0, n, max(1, n // 6))]
    return min(s)


def drop_slivers(bm, width=0.01):
    """Delete the triangles thinner than `width` metres. Outlines with points in a line give a few of them, hundreds of metres long and
    nothing wide: cut to the terrain they became 180,000 of the 193,000 lawn triangles of the National Mall. Returns how many went."""
    import bmesh
    thin = [f for f in bm.faces if 2.0 * f.calc_area() < width * max(e.calc_length() for e in f.edges)]
    bmesh.ops.delete(bm, geom=thin, context="FACES")
    return len(thin)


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
    drop_slivers(bm)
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
    g = TERRAIN.get("fine")
    if g is not None and moved:              # remembered on the grid, so the page's exporter can put its own ground points as low
        g["low"] = low = g["bed"].copy()
        i, j = np.rint((co[:, 0] - g["x0"]) / g["step"]).astype(int), np.rint((co[:, 1] - g["y0"]) / g["step"]).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < g["nx"]) & (j < g["ny"])
        ok &= (np.abs(co[:, 0] - g["x0"] - i * g["step"]) < 0.3) & (np.abs(co[:, 1] - g["y0"] - j * g["step"]) < 0.3)
        np.minimum.at(low, (j[ok], i[ok]), co[ok, 2] / TERRAIN["scale"])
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
        c = TERRAIN.get("coarse")
        n0, n1 = cut_to_grid(me, coarse_len=max(40.0, 1.5 * c["step"]) if c and obj.name == "areas" else 40.0)      # lawns have the coarse grid's points already (fill_ground)
        log("terrain: %s cut to the grid, %d -> %d faces in %.1f s" % (obj.name, n0, n1, _t.time() - t0))
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    mw = obj.matrix_world
    ox, oy = mw.translation.x, mw.translation.y
    co[:, 2] += gz_arr(co[:, 0] + ox, co[:, 1] + oy, field) + (0.08 if cut else 0.0)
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


def rock_mat(name, light, dark, moss=None, moss_at=(0.62, 0.86), strata=0.35, stains=0.5, scale=1.0, rough=0.95):
    """Living rock for a cliff, a gorge, a crag: one material for the whole surface, the same in Cycles and on the page.
    Tones drift between `light` and `dark` (linear RGB), level beds `strata` strong (0 to 1), dark water stains down the
    steep faces, cracks and small relief. `moss`: the green that settles where the ground is flatter than moss_at (the
    upward part of the normal, 1 = level: from, to), with a ragged edge. Shade the mesh smooth: the relief is the
    material's. One material instead of a colour per triangle, or the triangles show. scale 2 = features twice as big."""
    m, nt, out = new_mat(name)
    k = 1.0 / max(scale, 1e-3)
    lt, dk = rgba(light), rgba(dark)
    geo = nd(nt, "ShaderNodeNewGeometry")
    P = geo.outputs["Position"]

    def stretched(x, y, z):
        v = nd(nt, "ShaderNodeVectorMath", operation="MULTIPLY")
        nt.links.new(P, v.inputs[0])
        v.inputs[1].default_value = (x * k, y * k, z * k)
        return v.outputs[0]
    n1, n2 = noise_t(nt, stretched(1, 1, 1.8), 0.05, 6), noise_t(nt, stretched(1, 1, 2.2), 0.4, 6)
    col = mix(nt, ramp(nt, n1, [(0.35, (0, 0, 0)), (0.65, (1, 1, 1))]), dk, lt)
    beds = noise_t(nt, stretched(0.04, 0.04, 1.0), 0.6, 3)
    col = mix(nt, strata, col, ramp(nt, beds, [(0.3, (0.45, 0.45, 0.45)), (0.7, (1, 1, 1))]), "MULTIPLY")
    wet = noise_t(nt, stretched(1.0, 1.0, 0.08), 0.55, 3)
    col = mix(nt, stains, col, ramp(nt, wet, [(0.52, (1, 1, 1)), (0.72, (0.42, 0.42, 0.42))]), "MULTIPLY")
    col = mix(nt, 0.6, col, ramp(nt, n2, [(0.3, (0.6, 0.6, 0.6)), (0.6, (1.1, 1.1, 1.1))]), "MULTIPLY")
    if moss:
        sep = nd(nt, "ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Normal"], sep.inputs[0])
        up = M(nt, "ADD", sep.outputs[2], M(nt, "MULTIPLY", M(nt, "SUBTRACT", n2, 0.5), 0.6))
        col = mix(nt, ramp(nt, up, [(moss_at[0], (0, 0, 0)), (moss_at[1], (1, 1, 1))]), col, mix(nt, n2, rgba([c * 0.6 for c in moss[:3]]), rgba([c * 1.3 for c in moss[:3]])))
    b = nd(nt, "ShaderNodeBump", {"Strength": 0.8, "Distance": 0.5 * scale})
    nt.links.new(M(nt, "ADD", n2, M(nt, "MULTIPLY", n1, 1.5)), b.inputs["Height"])
    p = principled(nt, col, rough, 0.0, 0.0, normal=b.outputs[0])
    nt.links.new(p.outputs[0], out.inputs[0])
    m.diffuse_color = rgba([(a + c) / 2 * 0.85 for a, c in zip(light, dark)])
    m["pf_rock"] = {"light": [float(c) for c in light[:3]], "dark": [float(c) for c in dark[:3]], "moss": [float(c) for c in (moss or (0, 0, 0))[:3]],
                    "at": [float(moss_at[0]), float(moss_at[1])] if moss else [9.0, 10.0], "strata": float(strata), "stains": float(stains), "k": float(k)}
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
                  vary=0.12, lit=0.05, lit_color=(1.0, 0.75, 0.45), glow=1.0):
    """The floors and mullions of a curtain wall, for the Three.js viewer. A node shader that draws them does not
    travel; these few numbers do, and the viewer draws the same grid from world position: a spandrel band over the
    lowest `sill` of every `floor` metres, a fin of half-width `fin` (share of a panel) every `panel` metres, panes
    that differ by `vary`, and at night a share `lit` of the panes lit in `lit_color`. The material's viewer colour
    (viewer_color, or its Base Color) is the glass. Give the same numbers as the Cycles shader uses. glow: how much of the
    night emission the wall itself shows: 1 for a lit tower's fins, about 0.1 for stone or brick with lit rooms behind it."""
    m["pf_facade"] = {"floor": float(floor), "panel": float(panel), "sill": float(sill), "fin": float(fin),
                      "spandrel": [float(c) for c in spandrel[:3]], "fin_color": [float(c) for c in fin_color[:3]],
                      "vary": float(vary), "lit": float(lit), "lit_color": [float(c) for c in lit_color[:3]], "glow": float(glow)}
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


def glow(x, y, z, height=4.0, k=1.0):
    """The light of a lamp the scene models itself: head at (x, y, z), `height` metres over the ground or deck it lights.
    After dark the page warms paving, snow, walls, people and trees round it (the engine's own street lamps do this by
    themselves); night stills get a point light. k: strength, 1 = a street lamp."""
    GLOWS.append([round(float(v), 2) for v in (x, y, z - height, height, k)])
    if tod() == "night":
        ld = bpy.data.lights.new("lamp_glow", "POINT")
        ld.energy, ld.color, ld.shadow_soft_size = 900.0 * k * (height / 8.0) ** 2, (1.0, 0.76, 0.48), 0.2
        link_obj(bpy.data.objects.new("lamp_glow", ld)).location = (x, y, z)


def only_in(o, *seasons):
    """An object that stands only part of the year: pf.only_in(slide, "winter"). Seasons as on the page: summer, autumn,
    winter (snow), bare (winter without snow), blossom. The page shows and hides it with its season switch; stills and films take look.season (summer)."""
    bad = set(seasons) - {"summer", "autumn", "winter", "bare", "blossom"}
    if bad or not seasons:
        raise ValueError("only_in: seasons are summer, autumn, winter, bare, blossom, not %s" % sorted(bad))
    o["pf_season"] = ",".join(seasons)
    return o


PATTERNS = {}          # material name -> pattern of the page, set from code (pf.flight); place.json web.patterns wins


def flight(name, a, b, z0, z1, run, rise=0.165, mat=None, base=None):
    """A wide flight of steps. a, b: the ends (x, y) of its lowest edge; seen from a to b it climbs to the left, from height z0 to z1 over
    `run` metres. Stills and films get the real steps. On the page a step seen from far off is thinner than a pixel and shimmers, so the
    page gets one slope through the edges and draws the steps on it (web.patterns "steps"). base: bottom of the solid under it (z0 - 0.3).
    Give the flight a material of its own: the pattern goes by the material's name. Returns the two objects (still, page)."""
    import bmesh
    n = max(2, int(round((z1 - z0) / rise)))
    r, t = (z1 - z0) / n, run / n
    base = z0 - 0.3 if base is None else base
    ax, ay, bx, by = float(a[0]), float(a[1]), float(b[0]), float(b[1])
    L = math.hypot(bx - ax, by - ay)
    ix, iy = -(by - ay) / L, (bx - ax) / L                       # the way it climbs
    steps = [(0.0, base)]
    for k in range(n):
        steps += [(k * t, z0 + (k + 1) * r), ((k + 1) * t, z0 + (k + 1) * r)]
    steps.append((run, base))
    slope = [(0.0, base), (0.0, z0 + r), ((n - 1) * t, z1), (run, z1), (run, base)]
    m = mat or simple_mat(name, (0.5, 0.48, 0.45), 0.85)
    out = []
    for tag, prof in (("", steps), ("_page", slope)):
        bm = bmesh.new()
        A = [bm.verts.new((ax + ix * d, ay + iy * d, z)) for d, z in prof]
        B = [bm.verts.new((bx + ix * d, by + iy * d, z)) for d, z in prof]
        k = len(prof)
        for i in range(k):
            j = (i + 1) % k
            bm.faces.new((A[i], B[i], B[j], A[j]))
        bm.faces.new(A)
        bm.faces.new(B[::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        out.append(mesh_obj(name + tag, bm, [m]))
    out[0].hide_set(True)                                        # not on the page (pf_export takes what the viewport shows)
    out[1].hide_render = True                                    # not in Cycles
    PATTERNS[m.name] = {"kind": "steps", "rise": round(r, 4), "foot": round(z0, 3)}
    return out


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


def _within(q, polys):
    """Which of the points q (n x 2) lie inside any of the polygons."""
    import numpy as np
    out = np.zeros(len(q), bool)
    for poly in polys:
        P = np.array(poly, float)
        m = np.nonzero((q >= P.min(0)).all(1) & (q <= P.max(0)).all(1) & ~out)[0]
        if not len(m):
            continue
        x, y, c = q[m, 0], q[m, 1], np.zeros(len(m), bool)
        for (ax, ay), (bx, by) in zip(P, np.roll(P, -1, 0)):
            if ay != by:
                c ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
        out[m[c]] = True
    return out


def fill_ground(bm, pts, z, mat=0, dry=False):
    """dry: cut off at the waterline. A lawn, marsh or beach mapped a little over a river would otherwise take the bank's
    height out there (the dry field is filled in from the banks) and climb the river wall as a green ramp.

    Otherwise fill() for a surface that will lie on the terrain: its points are the outline and the terrain grid's own points inside it, joined into
    well-shaped triangles. An outline alone gives needles hundreds of metres long; cut to the terrain they made 1.8 million faces of the
    National Mall's lawns, against 0.6 million this way, and no face leaves the ground between two points."""
    import numpy as np
    from mathutils.geometry import delaunay_2d_cdt
    P = np.array([q[:2] for q in pts], float)
    if len(P) > 3 and (P[0] == P[-1]).all():
        P = P[:-1]
    lo, hi = P.min(0), P.max(0)
    if not TERRAIN or len(P) < 3:
        return fill(bm, pts, z, mat)
    wet = [w for w in LAKES + SEAS if (np.max(w, 0) >= lo).all() and (np.min(w, 0) <= hi).all()] if dry else []
    if (hi - lo).max() < 6.0 and not wet:
        return fill(bm, pts, z, mat)
    area = 0.5 * abs(float(np.dot(P[:, 0], np.roll(P[:, 1], -1)) - np.dot(P[:, 1], np.roll(P[:, 0], -1))))
    grid, f = [], TERRAIN.get("fine")
    for key in ("fine", "coarse"):
        g = TERRAIN.get(key)
        if not g:
            continue
        i0, i1 = max(0, math.ceil((lo[0] - g["x0"]) / g["step"])), min(g["nx"] - 1, math.floor((hi[0] - g["x0"]) / g["step"]))
        j0, j1 = max(0, math.ceil((lo[1] - g["y0"]) / g["step"])), min(g["ny"] - 1, math.floor((hi[1] - g["y0"]) / g["step"]))
        if i1 < i0 or j1 < j0:
            continue
        X, Y = np.meshgrid(g["x0"] + g["step"] * np.arange(i0, i1 + 1), g["y0"] + g["step"] * np.arange(j0, j1 + 1))
        X, Y = X.ravel(), Y.ravel()
        if key == "coarse" and f:
            m = (X < f["x0"]) | (Y < f["y0"]) | (X > f["x0"] + (f["nx"] - 1) * f["step"]) | (Y > f["y0"] + (f["ny"] - 1) * f["step"])
            X, Y = X[m], Y[m]
        grid.append(np.stack([X, Y], 1))
    G = np.concatenate(grid) if grid else np.zeros((0, 2))
    G = G[np.lexsort((G[:, 0], G[:, 1]))]
    keep = np.zeros(len(G), bool)
    for (ax, ay), (bx, by) in zip(P, np.roll(P, -1, 0)):          # even-odd rule, one edge at a time, only the rows it crosses
        if ay != by:
            r0, r1 = np.searchsorted(G[:, 1], (min(ay, by), max(ay, by)))
            keep[r0:r1] ^= G[r0:r1, 0] < (bx - ax) * (G[r0:r1, 1] - ay) / (by - ay) + ax
    G = G[keep]
    shore, edges = [], []                  # the water's edges that cross this area: triangles break along them
    for w in wet:
        for a, b in zip(w, w[1:] + w[:1]):
            if max(a[0], b[0]) >= lo[0] and min(a[0], b[0]) <= hi[0] and max(a[1], b[1]) >= lo[1] and min(a[1], b[1]) <= hi[1]:
                k = len(P) + len(G) + len(shore)
                shore += [a, b]
                edges.append((k, k + 1))
    try:
        V, _, F, _, _, _ = delaunay_2d_cdt([Vector(q) for q in np.concatenate([P, G, np.array(shore, float).reshape(-1, 2)])], edges, [list(range(len(P)))], 1, 1e-4)
    except Exception:
        return fill(bm, pts, z, mat)
    v = np.array([q[:2] for q in V], float).reshape(-1, 2)
    t = np.array([q for q in F if len(q) == 3], int).reshape(-1, 3)
    w = v[t]
    sg = 0.5 * ((w[:, 1, 0] - w[:, 0, 0]) * (w[:, 2, 1] - w[:, 0, 1]) - (w[:, 2, 0] - w[:, 0, 0]) * (w[:, 1, 1] - w[:, 0, 1]))
    if len(t) != len(F) or abs(np.abs(sg).sum() - area) > 0.02 * area + 1.0:          # an outline that crosses itself: as before
        return fill(bm, pts, z, mat)
    drown = np.zeros(len(t), bool)
    if wet and len(t):
        mid = v[t].mean(1)
        drown = _within(mid, [w for w in LAKES if w in wet]) | (_within(mid, [w for w in SEAS if w in wet]) & ~_within(mid, ISLES))
    if dry and WET_AT and len(t):
        # the drawn water is wider than its polygons (river lines have a width): where the water test says wet and
        # the banks' height stands well over the water, the face would hang there, so it is left out as well
        mid = v[t].mean(1)
        high = np.nonzero(~drown & (gz_arr(mid[:, 0], mid[:, 1], "dry") - gz_arr(mid[:, 0], mid[:, 1], "z") > 1.0))[0]
        for i in high:
            drown[i] = WET_AT[0](float(mid[i, 0]), float(mid[i, 1]))
    used = set(t[~drown & (sg != 0.0)].ravel().tolist())
    vs = [bm.verts.new((x, y, z)) if i in used else None for i, (x, y) in enumerate(v)]
    for k, s, gone in zip(t.tolist(), sg, drown):
        if s != 0.0 and not gone:
            bm.faces.new([vs[i] for i in (k if s > 0 else k[::-1])]).material_index = mat


def log(*a):
    print("pf:", *a, flush=True)


def check(ok, msg, hard=True):
    """Record a build check. A failed hard check stops the build before any render (pf_checks.report)."""
    if not ok:
        CHECKS.append((hard, msg))
    return ok
