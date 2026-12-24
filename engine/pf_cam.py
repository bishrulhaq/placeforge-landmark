"""placeforge engine, cameras: the camera matched to the reference photo, named look-dev views, and film shots.

Views (view=<name>):
    photo    the reference photo's camera (place.json "camera", written by tools/camera_match.py)
    hero, wide, close, top, street    made from the landmark's height and the map when nothing else is given
    anything in place.json "views": {"name": {"from": [x, y, z], "to": [x, y, z], "lens": 35}}

Film (anim=1): <project>/film/shots.json, a list of shots, each {"name", "seconds", "tod", "move", ...}:
    {"move": "orbit",   "target": [x, y, z], "radius": [r0, r1], "height": [h0, h1], "bearing": [b0, b1], "lens": 35}
    {"move": "dolly",   "from": [..], "to": [..], "look_from": [..], "look_to": [..], "lens": [l0, l1]}
    {"move": "topdown", "height": [h0, h1], "turn": [deg0, deg1], "lens": 24}
    {"move": "photo",   "push": 0.15}      (starts on the photo camera's viewpoint, pushes in)
"""
import bpy, json, math, os
from mathutils import Vector, Matrix
import pf_core as pf
from pf_core import cfg, arg


def photo_pose(name=None):
    """(location, bearing, lens mm, shift_y, aspect) of the reference photo's camera, or None. With a name: the
    camera of another reference photo, place.json "cameras": {name: {...}} (pf camera --photo), view=photo:<name>."""
    c = ((cfg("cameras") or {}).get(name) or {}) if name else (cfg("camera") or {})
    if not c.get("distance_m"):
        return None
    b = math.radians(c.get("bearing_deg", 0.0))
    f, r = Vector((math.sin(b), math.cos(b), 0.0)), Vector((math.cos(b), -math.sin(b), 0.0))
    loc = -f * c["distance_m"] - r * c.get("offset_right_m", 0.0) + Vector((0, 0, c.get("height_m", 1.7)))
    W, H = float(c.get("ref_w", 1920)), float(c.get("ref_h", 1080))
    F = float(c.get("focal_px", W * 0.78))
    return loc, c.get("bearing_deg", 0.0), 36.0 * F / W, (float(c.get("horizon_row", H / 2)) - H / 2) / W, W / H


FIXED = {}               # name -> view: see pf_checks.views


def view_fault(d, mp, trees, H):
    """What is wrong with a camera, or None: under the ground, inside a tree or a wall, a tree right before the lens, or
    nothing but sky in the frame. Rays through the frame against the built scene; trees from the list the page draws."""
    a, b = Vector(d["from"]), Vector(d["to"])
    if a.z < pf.gz(a.x, a.y, "z") + 1.0:      # over water the "dry" field is carried across from the shores: a boat's view would count as buried
        return "the camera is under the ground"
    f = (b - a).normalized()
    for t in trees:
        if abs(t[0] - a.x) > 45 or abs(t[1] - a.y) > 45:
            continue
        s, kind = t[3], t[4]
        r, c = {3: (3.0, 12.0), 4: (2.2, 7.0), 5: (1.4, 6.5), 6: (5.0, 11.5)}.get(int(kind), (4.0, 7.0))
        q = Vector((t[0], t[1], pf.gz(t[0], t[1]) + c * s)) - a
        flat = math.hypot(q.x, q.y)
        if flat < r * s * 1.1 and -6.5 * s < q.z < 5.0 * s:
            return "the camera is inside a tree"
        along = q.dot(f)
        if 0 < along < 22 and (q - f * along).length < 0.55 * r * s:
            return "a tree stands right in front of the lens"
    side = f.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
    up = side.cross(f)
    w = 18.0 / float(d.get("lens") or 35)
    dg, n, near, sky = bpy.context.evaluated_depsgraph_get(), 0, 0, 0
    for i in range(9):
        for j in range(6):
            q = (f + side * w * (i / 4.0 - 1.0) * 0.96 + up * w * 0.625 * (j / 2.5 - 1.0) * 0.96).normalized()
            hit, loc, _, _, o, _ = bpy.context.scene.ray_cast(dg, a, q, distance=60000.0)
            n += 1
            sky += not hit
            near += bool(hit) and (loc - a).length < 3.0 and not o.name.startswith(("tree", "haze", "clouds"))      # (trees: measured above)
    if near > 0.4 * n:
        return "a wall or the ground fills the frame"
    if sky > 0.93 * n:
        return "the frame shows nothing but sky"
    return None


def views(mp, H):
    """Named cameras as {"from", "to", "lens"}; place.json "views" override or add to the automatic ones."""
    H = max(H, 12.0)
    v = {"hero": {"from": [-(1.6 * H + 70) * 0.5, -(1.6 * H + 70) * 0.87, 0.42 * H + 12], "to": [0, 0, 0.5 * H], "lens": 32},
         "wide": {"from": [-(3.0 * H + 250) * 0.6, -(3.0 * H + 250) * 0.8, 0.8 * H + 60], "to": [0, 0, 0.4 * H], "lens": 26},
         "close": {"from": [-(1.6 * H + 70) * 0.5, -(1.6 * H + 70) * 0.87, 0.42 * H + 12], "to": [0, 0, 0.82 * H], "lens": 135},
         "top": {"from": [0, -1, max(2.2 * H, 320.0)], "to": [0, 0, 0], "lens": 28}}
    best = None                                   # street: standing by the nearest proper street, looking at the landmark
    for r in mp.drive:
        for x, y in r["p"]:
            d = math.hypot(x, y)
            if 0.5 * H + 30 < d < 1.5 * H + 220 and (best is None or d < best[0]) and not mp.in_water(x, y):
                best = (d, x, y, r["w"])
    if best:
        _, x, y, w = best
        k = (w / 2 + 1.2) / max(math.hypot(x, y), 1.0)
        v["street"] = {"from": [x * (1 + k), y * (1 + k), 1.7], "to": [0, 0, 0.45 * H], "lens": 22, "ground": True}
    v.update(FIXED)                               # automatic cameras that pf_checks.views had to move
    for name, d in (cfg("views") or {}).items():
        v[name] = d
    if pf.TERRAIN:          # "ground": true = the from point's z is above the ground there (an eye on a hill)
        for name, d in list(v.items()):
            if d.get("ground"):
                f = list(d["from"])
                f[2] += pf.gz(f[0], f[1])
                v[name] = dict(d, **{"from": f, "ground": False})
    return v


def aim(o, loc, look):
    d = Vector(look) - Vector(loc)
    o.location = loc
    if d.length < 1e-6:
        return
    if abs(d.normalized().z) < 0.98:
        o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    else:                                         # straight down: picture-up = north
        o.rotation_euler = (0.0, 0.0, 0.0)


def camera(sc, mp, H):
    c = bpy.data.cameras.new("cam")
    c.sensor_fit = "HORIZONTAL"
    c.sensor_width = 36.0
    c.clip_start, c.clip_end = 0.5, 200000
    o = pf.link_obj(bpy.data.objects.new("cam", c))
    sc.camera = o
    name = arg("view")
    pose = photo_pose()
    vs = views(mp, H)
    if name is None:
        name = "photo" if pose else "hero"
    if name.startswith("photo:"):                 # a second (third ...) solved reference photo
        pose = photo_pose(name.split(":", 1)[1])
        if not pose:
            raise SystemExit("pf: no solved camera '%s'. Solved: %s (run: pf camera <project> --photo refs/<file> ...)" % (
                name, ", ".join(cfg("cameras") or {}) or "none"))
    if name == "photo" or name.startswith("photo:"):
        if not pose:
            raise SystemExit("pf: view=photo needs place.json \"camera\" (run: pf camera ...). Views here: %s" % ", ".join(vs))
        loc, b, lens, shift, aspect = pose
        o.location, c.lens, c.shift_y = loc, lens, shift
        o.rotation_euler = (math.radians(90), 0, -math.radians(b))
        if not arg("h"):
            sc.render.resolution_y = int(round(sc.render.resolution_x / aspect / 2) * 2)
    elif name in vs:
        v = vs[name]
        c.lens = float(v.get("lens", 35))
        aim(o, v["from"], v["to"])
        if v.get("level"):
            # a level camera with the lens shifted up, as an architecture photographer shoots: verticals stay
            # vertical. Tilting a wide lens up at a tower makes every building lean, the mark of a quick snapshot.
            dx, dy, dz = (v["to"][i] - v["from"][i] for i in range(3))
            o.rotation_euler = (math.radians(90), 0, -math.atan2(dx, dy))
            c.shift_y = max(-0.6, min(0.6, c.lens * dz / max(math.hypot(dx, dy), 1e-6) / c.sensor_width))
    else:
        raise SystemExit("pf: no view '%s'. Views here: %s" % (name, ", ".join(["photo"] * bool(pose) + list(vs))))
    pf.log("view:", name, "lens %.0f mm" % c.lens, "at", tuple(round(x, 1) for x in o.location))
    return o


# ---------------------------------------------------------------- film
def load_shots():
    p = os.path.join(pf.PROJECT, "film", "shots.json")
    if not os.path.exists(p):
        raise SystemExit("pf: no film plan. Run: pf film plan %s --seconds 30" % pf.PROJECT)
    fps = int(cfg("film.fps", 24))
    shots, f = [], 1
    for s in json.load(open(p))["shots"]:
        n = max(2, int(round(float(s["seconds"]) * fps)))
        shots.append(dict(s, a=f, b=f + n - 1))
        f += n
    return shots, fps


def ease(t):
    """Half linear, half smoothstep: slow in, slow out, never a dead stop."""
    t = min(max(t, 0.0), 1.0)
    return 0.5 * t + 0.5 * t * t * (3 - 2 * t)


def _pair(v, t):
    if isinstance(v, (list, tuple)) and len(v) == 2 and not isinstance(v[0], (list, tuple)):
        return v[0] + (v[1] - v[0]) * t
    return float(v)


def shot_pose(s, f):
    """Frame -> (location, look-at point, lens mm) for one shot."""
    t = ease((f - s["a"]) / max(s["b"] - s["a"], 1))
    mv = s.get("move", "orbit")
    if mv == "dolly":
        loc = Vector(s["from"]).lerp(Vector(s["to"]), t)
        look = Vector(s["look_from"]).lerp(Vector(s.get("look_to", s["look_from"])), t)
        return loc, look, _pair(s.get("lens", 30), t)
    if mv == "topdown":
        th = math.radians(_pair(s.get("turn", [0, 30]), t))
        h = _pair(s.get("height", [500, 400]), t)
        tg = Vector(s.get("target", [0, 0, 0]))
        return tg + Vector((0.06 * h * math.sin(th), -0.06 * h * math.cos(th), h)), tg, _pair(s.get("lens", 24), t)
    if mv == "photo":
        pose = photo_pose()
        if pose:
            loc, b, lens, _, _ = pose
            fwd = pf.bearing_vec(b)
            look0 = loc + fwd * 1000.0
            tg = Vector(s.get("target", [0, 0, loc.z]))
            k = float(s.get("push", 0.15)) * t
            return loc.lerp(tg, k), look0.lerp(tg, 0.5 + 0.5 * t), lens * (1 + 0.1 * t)
    if mv == "heli" and pf.HELI:
        # An air-to-air camera flying with the helicopter: `out` metres off its outer side (away from the landmark,
        # so the landmark stands beyond it), `back` metres behind, `up` above. `lead`: metres the look point sits
        # from the helicopter toward the target.
        h = pf.HELI
        x, y, z, a = pf.heli_at(h, (f - 1) / float(cfg("film.fps", 24)))
        fwd, out = Vector((math.cos(a), -math.sin(a), 0.0)), Vector((math.sin(a), math.cos(a), 0.0))
        P = Vector((x, y, z))
        loc = P - fwd * _pair(s.get("back", [12, 4]), t) + out * _pair(s.get("out", [36, 27]), t) + Vector((0, 0, _pair(s.get("up", [3, 2]), t)))
        tg = Vector(s.get("target", [h["cx"], h["cy"], z]))
        d = tg - P
        return loc, P + d.normalized() * _pair(s.get("lead", 0.0), t) if d.length > 1e-3 else P, _pair(s.get("lens", 35), t)
    tg = Vector(s.get("target", [0, 0, 0]))                    # orbit
    b = math.radians(_pair(s.get("bearing", [200, 250]), t))
    r, h = _pair(s.get("radius", [300, 260]), t), _pair(s.get("height", [120, 140]), t)
    return Vector((tg.x + r * math.sin(b), tg.y + r * math.cos(b), h)), tg, _pair(s.get("lens", 35), t)


def animate(sc, o, shots, fps):
    c = o.data
    c.shift_y = 0.0
    o.rotation_mode = "QUATERNION"
    sc.render.fps = fps
    sc.frame_start, sc.frame_end = 1, shots[-1]["b"]
    prev = None
    poses = {}
    for s in shots:
        for f in range(s["a"], s["b"] + 1):
            loc, look, lens = shot_pose(s, f)
            d = look - loc
            dz = d.normalized().z
            if dz <= -0.98:                    # straight down (topdown): heading from the horizontal part, no roll flip
                q = Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z").to_quaternion()
            elif dz >= 0.9999:                 # straight up: face up, top of the frame to the north
                q = Matrix.Rotation(math.pi, 4, "X").to_quaternion()
            else:                              # anything else, steep looks up between a tower's legs included
                q = d.to_track_quat("-Z", "Y")
            if prev is not None and prev.dot(q) < 0:
                q.negate()
            prev = q.copy()
            poses[f] = (loc.copy(), q, lens)
    poses["shot"] = {f: i for i, s in enumerate(shots) for f in range(s["a"], s["b"] + 1)}
    return poses


def set_frame(o, poses, f, base=None):
    """The camera at frame f. A fractional f (motion blur samples the shutter between frames) blends the two frames
    round it, but never across a cut: a sample that falls in the next or the last shot holds the base frame's shot."""
    fi = int(math.floor(f))
    base = fi if base is None else base
    shot = poses.get("shot", {})
    a, b = fi, fi + 1
    k = f - fi
    if a not in poses or shot.get(a) != shot.get(base):
        a, k = base, 0.0
    if b not in poses or shot.get(b) != shot.get(base) or k <= 1e-6:
        loc, q, lens = poses[a]
    else:
        (l0, q0, n0), (l1, q1, n1) = poses[a], poses[b]
        loc, q, lens = l0.lerp(l1, k), q0.slerp(q1, k), n0 + (n1 - n0) * k
    o.location, o.rotation_quaternion, o.data.lens = loc, q, lens
