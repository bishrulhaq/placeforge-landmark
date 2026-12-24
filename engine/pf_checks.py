"""Build checks: the silent failures earlier places hit, caught before anything renders.

Each one cost a render before it was seen: a coast that closed into a sea over the city (no people placed, no
error), a named mall the fetcher dropped, a neighbours entry that matched nothing, a landmark at the wrong height.
pf_scene runs these after the build; a failed hard check stops the run with exit code 3 before any render, export
or bake. place.json "checks": {"strict": false} turns the stop into a warning; "checks": {"skip": ["named"]}
skips single checks (names: named, water, landmark, life, movers, decks, moving, far).
"""
import bpy, json, math, os, re
from mathutils import Vector

import pf_core as pf
from pf_core import cfg


def _xy(lat0, lon0):
    ky, kx = 110574.0, 111320.0 * math.cos(math.radians(lat0))
    return lambda n: ((n["lon"] - lon0) * kx, (n["lat"] - lat0) * ky)


def named(mp):
    """Every named building in the raw map download that stands inside the radius must be in the scene: a footprint
    of it, or of one of its parts, must cover its centre. Catches what the converter or the fetcher dropped."""
    raw = os.path.join(pf.PROJECT, "map", "osm_raw.json")
    if not os.path.exists(raw):
        return
    d = json.load(open(raw))
    el = d.get("elements", [])
    nodes = {e["id"]: e for e in el if e["type"] == "node"}
    ways = {e["id"]: e for e in el if e["type"] == "way"}
    xy = _xy(float(cfg("lat")), float(cfg("lon")))
    import pf_city as city
    boxes = []
    for b in mp.buildings:
        xs, ys = [q[0] for q in b["p"]], [q[1] for q in b["p"]]
        boxes.append((min(xs) - 6, min(ys) - 6, max(xs) + 6, max(ys) + 6, b["p"]))

    cents = [(sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)) for *_, p in boxes]

    def near_any(x, y):
        for x0, y0, x1, y1, p in boxes:
            if x0 <= x <= x1 and y0 <= y <= y1 and (city.inside(p, x, y) or min(math.hypot(x - a, y - b_) for a, b_ in p) < 6.0):
                return True
        return False

    def covered(pts):
        """Half the outline's corners touch a scene footprint. Not the centre: a courtyard block or a palace of two
        wings has its centre in the open."""
        step = max(1, len(pts) // 24)
        sample = pts[::step]
        if sum(near_any(x, y) for x, y in sample) >= 0.5 * len(sample):
            return True
        # the fetcher drops an outline for the 3D parts drawn inside it (osm_fetch.py), and parts need not tile it:
        # a scene footprint whose centre sits inside the outline is the building, modelled by its parts
        return any(city.inside(pts, qx, qy) for qx, qy in cents)

    skip_kinds = {"boat", "no", "ruins", "construction", "roof", "carport"}
    missing = []
    for e in el:
        t = e.get("tags", {})
        kind = t.get("building") or t.get("building:part")
        if e["type"] not in ("way", "relation") or not kind or kind in skip_kinds or not (t.get("name") or t.get("name:en")):
            continue
        if t.get("location") == "underground" or str(t.get("layer", "0")).lstrip("-").isdigit() and int(t.get("layer", "0")) < 0:
            continue
        if e["type"] == "way":
            pts = [xy(nodes[i]) for i in e.get("nodes", []) if i in nodes]
        else:
            pts = [xy(nodes[i]) for m in e.get("members", []) if m["type"] == "way" and m.get("role") != "inner"
                   for i in ways.get(m["ref"], {}).get("nodes", []) if i in nodes]
        if len(pts) < 3 or abs(city.area(pts)) < 4.0:      # the map loader skips footprints under 4 m2 (a ticket kiosk)
            continue
        if t.get("memorial") in ("statue", "bust", "stele", "obelisk") and abs(city.area(pts)) < 60.0:
            continue                                         # a statue a land registry drew as a building: not a building box
        cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        if cx * cx + cy * cy > (mp.R * 0.97) ** 2 or mp.kept_out(cx, cy):
            continue
        if not covered(pts):
            missing.append("%s (%s %d, %.0f, %.0f)" % (t.get("name:en") or t.get("name"), e["type"], e["id"], cx, cy))
    pf.log("check named: %d named building(s) of the raw map missing from the scene" % len(missing))
    pf.check(not missing, "named buildings in the raw map but not in the scene: " + "; ".join(missing[:8]) +
             (" and %d more" % (len(missing) - 8) if len(missing) > 8 else "") + " (fix tools/osm_fetch.py or add them by hand)")


def water(mp):
    """Share of the full-detail disc that is water. A coast or riverbank that closed the wrong way floods the city."""
    n = w = 0
    step = mp.R / 30.0
    k = -30
    while k <= 30:
        j = -30
        while j <= 30:
            x, y = k * step, j * step
            if x * x + y * y <= mp.R * mp.R:
                n += 1
                w += mp.in_water(x, y)
            j += 1
        k += 1
    share = w / max(n, 1)
    nb = len(mp.buildings)
    pf.log("check water: %.0f%% of the radius is water, %d mapped buildings" % (share * 100, nb))
    pf.check(not (share > 0.6 and nb > 150), "%.0f%% of the radius is water although %d buildings are mapped: a coast or "
             "riverbank polygon has closed over the land" % (share * 100, nb))
    pf.check(not mp.in_water(0.0, 0.0) or cfg("landmark.on_water", False), "the pin (0, 0) is in water: move the pin, or set landmark.on_water")


def landmark(H):
    """The modelled landmark: present, at the stated height, standing on the pin."""
    objs = [o for o in pf.LANDMARK if o.type == "MESH"]
    script = os.path.join(pf.PROJECT, cfg("landmark.script", "landmark.py"))
    if not objs:
        pf.check(not os.path.exists(script) or "return None" not in open(script).read().split("def build", 1)[-1][:400],
                 "landmark.py builds nothing yet: the map's footprint stands in", hard=False)
        return
    zs, xs, ys = [], [], []
    for o in objs:
        for c in o.bound_box:
            v = o.matrix_world @ __import__("mathutils").Vector(c)
            xs.append(v.x)
            ys.append(v.y)
            zs.append(v.z)
    top, bot = max(zs), min(zs)
    want = float(cfg("landmark.height_m", 0) or 0)
    pf.log("check landmark: %d object(s), %.1f to %.1f m high (stated %.1f m), centre (%.1f, %.1f)" % (
        len(objs), bot, top, want, (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2))
    if want > 0:
        pf.check(abs(top - want) <= max(0.04 * want, 2.0), "the landmark tops out at %.1f m but landmark.height_m says %.1f m" % (top, want))
    foot = cfg("landmark.foot_m", None)       # a landmark that steps down a slope (a river terrace) states its lowest foot
    if foot is not None:
        pf.check(abs(bot - float(foot)) <= 1.0, "the landmark's lowest point is at %.1f m but landmark.foot_m says %.1f m" % (bot, float(foot)))
    else:
        pf.check(bot > -1.0 and bot < 3.0, "the landmark's lowest point is at %.1f m: it floats or is sunk" % bot)
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    pf.check(math.hypot(cx, cy) < max(20.0, 0.15 * (max(xs) - min(xs))), "the landmark's centre is %.0f m from the pin" % math.hypot(cx, cy), hard=False)


def _hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts
    def half(seq):
        h = []
        for q in seq:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(q)
        return h[:-1]
    return half(pts) + half(reversed(pts))


def _sides(pts):
    """Long and short side of the smallest rectangle round the points (their plan size, whatever way they face)."""
    h = _hull([(round(x, 3), round(y, 3)) for x, y in pts])
    if len(h) < 3:
        return 0.0, 0.0
    best = None
    for i in range(len(h)):
        (x0, y0), (x1, y1) = h[i], h[(i + 1) % len(h)]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1e-6:
            continue
        c, s = (x1 - x0) / L, (y1 - y0) / L
        us, vs = [x * c + y * s for x, y in h], [-x * s + y * c for x, y in h]
        w, d = max(us) - min(us), max(vs) - min(vs)
        if best is None or w * d < best[0]:
            best = (w * d, max(w, d), min(w, d))
    return best[1], best[2]


def measure(objs):
    """What the built landmark measures: heights, plan size, and the plan size of any slice."""
    V = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    if not V:
        return {}, V
    zs = [v.z for v in V]
    long_, short = _sides([(v.x, v.y) for v in V])
    return {"height": max(zs), "foot": min(zs), "height_above_foot": max(zs) - min(zs), "long_side": long_, "short_side": short,
            "width_x": max(v.x for v in V) - min(v.x for v in V), "depth_y": max(v.y for v in V) - min(v.y for v in V)}, V


def facts(H):
    """place.json "facts": the published figures the model must meet, measured on what was built. One row each:
        {"what": "Height to the tip", "value": 351.5, "measure": "height", "tol": 0.02, "source": "https://..."}
    measure is one of height, foot, height_above_foot, long_side, short_side, width_x, depth_y; "width_at" or
    "short_at" with "z" (the plan size of the slice at that height); "top_of" or "count" with "match" (objects whose
    name contains it); or a name landmark.py states itself (build() returns {"measures": {"stage_drop": 13.0}}).
    tol is a share of the value (default 0.02, never tighter than 0.3 m; "tol_m" sets metres). A miss fails the build
    ("hard": false makes it a warning). The stated landmark.height_m is always the first row. Written to
    renders/ACCURACY.md and renders/accuracy.json (pf verify shows it)."""
    objs = [o for o in pf.LANDMARK if o.type == "MESH"]
    rows = list(cfg("facts", []) or [])
    want_h = float(cfg("landmark.height_m", 0) or 0)
    if want_h > 0 and not any(f.get("measure") == "height" for f in rows):
        rows.insert(0, {"what": "Height (landmark.height_m)", "value": want_h, "measure": "height", "tol": 0.04, "tol_m": 2.0, "hard": False, "auto": True})
    if not rows:
        return
    M, V = measure(objs) if objs else ({}, [])
    names = [(o.name.lower(), o) for o in objs + [o for o in getattr(pf, "NEIGHBOURS", []) if o.type == "MESH"]]
    out = []
    for f in rows:
        k, want = str(f.get("measure", "")), float(f.get("value", 0) or 0)
        got = None
        if k in M:
            got = M[k]
        elif k in ("width_at", "short_at") and V and "z" in f:
            z0 = float(f["z"])
            band = float(f.get("band", max(0.5, 0.01 * (M["height"] - M["foot"]))))
            sl = [(v.x, v.y) for v in V if abs(v.z - z0) <= band]
            if len(sl) >= 3:
                got = _sides(sl)[0 if k == "width_at" else 1]
        elif k in ("top_of", "count") and f.get("match"):
            hit = [o for n, o in names if str(f["match"]).lower() in n]
            if k == "count":
                got = float(len(hit))
            elif hit:
                got = max((o.matrix_world @ v.co).z for o in hit for v in o.data.vertices)
        elif k in pf.MEASURES:
            got = float(pf.MEASURES[k])
        tol = max(float(f.get("tol", 0.02)) * abs(want), float(f.get("tol_m", 0.0 if k == "count" else 0.3)))
        row = {"what": f.get("what") or k, "measure": k, "published": want, "model": None if got is None else round(got, 2),
               "tolerance": round(tol, 2), "source": f.get("source"), "unit": f.get("unit", "" if k == "count" else "m")}
        if got is None:
            row["status"] = "not measured"
            pf.check(False, "facts: %r cannot be measured (measure=%r): see pf_checks.facts for the kinds" % (row["what"], k), hard=False)
        else:
            row["error"] = round(got - want, 2)
            row["error_pct"] = round(100.0 * (got - want) / abs(want), 1) if want else None
            row["status"] = "ok" if abs(got - want) <= tol else "off"
            if row["status"] == "off" and not f.get("auto"):
                pf.check(False, "facts: %s is %.2f in the model but %.2f is published (off by %.2f, allowed %.2f)" % (
                    row["what"], got, want, got - want, tol), hard=f.get("hard", True) not in (False, 0, "0", "false"))
        out.append(row)
    d = os.path.join(pf.PROJECT, "renders")
    os.makedirs(d, exist_ok=True)
    json.dump({"name": cfg("name"), "rows": out}, open(os.path.join(d, "accuracy.json"), "w"), indent=1)
    fmt = lambda v, u: "-" if v is None else ("%d" % v if u == "" else "%.1f %s" % (v, u))
    with open(os.path.join(d, "ACCURACY.md"), "w") as fh:
        fh.write("# %s: the model against the published figures\n\nFrom `pf verify` (measured on the built scene, not typed in).\n\n" % cfg("name"))
        fh.write("| What | Published | Model | Off by | Allowed | Result |\n|---|---|---|---|---|---|\n")
        for r in out:
            off = "-" if r.get("error") is None else ("%+.1f %s" % (r["error"], r["unit"]) + (" (%+.1f%%)" % r["error_pct"] if r.get("error_pct") is not None else "")).replace(" )", ")")
            what = "[%s](%s)" % (r["what"], r["source"]) if str(r.get("source") or "").startswith("http") else r["what"]      # a source in words is no link
            fh.write("| %s | %s | %s | %s | %s | %s |\n" % (what, fmt(r["published"], r["unit"]), fmt(r["model"], r["unit"]), off,
                                                          fmt(r["tolerance"], r["unit"]), r["status"]))
    pf.log("check facts: %d row(s), %d off, %d not measured -> renders/ACCURACY.md" % (
        len(out), sum(r["status"] == "off" for r in out), sum(r["status"] == "not measured" for r in out)))


def life(mp, L):
    """Vehicles and people placed when their models are there and the map has streets for them."""
    adir = os.path.join(pf.PROJECT, "assets")
    if L is None or not os.path.isdir(adir):
        return
    files = set(os.listdir(adir))
    try:
        man = json.load(open(os.path.join(adir, "assets.json"))).get("models", {})
    except Exception:
        return
    roles = {m.get("role") for m in man.values() if m.get("file") in files}
    if "car" in roles and len(mp.drive) > 5:
        pf.check(len(L.cars) > 0, "car models are there and %d streets are drivable, but no vehicle was placed" % len(mp.drive))
    if "person" in roles:
        pf.check(len(L.walkers) > 0, "people models are there but nobody was placed: is the ground covered by water or the keep-out?")


def movers(mp, L):
    """Everything that moves stays where such a thing can be, at several moments of its run: boats on water and at
    its surface, vehicles and people on the ground and out of the water (a bridge carries them over it), trains on
    their track, the helicopter above the ground. A boat on a quay or a car in a river is a fail."""
    if L is None:
        return
    import pf_city as city
    gz = pf.gz if pf.TERRAIN else (lambda x, y, field="dry": 0.0)
    lines = [r["p"] for r in mp.roads if r.get("bridge")] + [(t.get("p") if isinstance(t, dict) else t) or [] for t in getattr(mp, "rails", []) or []]
    span = [(a, b) for p in lines for a, b in zip(p, p[1:])]

    def bridged(x, y, m=60.0):                       # near the line itself: a straight bridge has map points at its ends only
        for (ax, ay), (bx, by) in span:
            if min(ax, bx) - m < x < max(ax, bx) + m and min(ay, by) - m < y < max(ay, by) + m:
                dx, dy = bx - ax, by - ay
                f = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
                if math.hypot(ax + f * dx - x, ay + f * dy - y) < m:
                    return True
        return False
    boat = {i for i, r in enumerate(getattr(L, "roles", [])) if r == "boat"}
    n = {"boat": 0, "car": 0, "person": 0}
    bad = {"boat ashore": [], "boat off the water's surface": [], "vehicle in the water": [], "vehicle off the ground": [], "person in the water": []}
    for t in (0.0, 7.3, 19.1, 43.7):
        L.update(0, t)
        for c in L.cars:
            x, y, _ = L.car_xy(c, t)
            z = c[0].location.z
            if c[1] in boat:
                n["boat"] += 1
                if not mp.in_water(x, y):
                    bad["boat ashore"].append((x, y))
                elif abs(z - c[6] - gz(x, y, "z")) > 0.05 or gz(x, y, "z") < gz(x, y, "bed") - 0.01:
                    bad["boat off the water's surface"].append((x, y))
            else:
                n["car"] += 1
                if c[2] in L.lane_z:                        # it rides a modelled deck (place.json decks)
                    continue
                if mp.in_water(x, y) and not bridged(x, y):
                    bad["vehicle in the water"].append((x, y))
                elif abs(z - c[6] - gz(x, y)) > 0.05:
                    bad["vehicle off the ground"].append((x, y))
        for o, mi, pi, s0, v, off, ph in L.walkers:
            n["person"] += 1
            x, y = o.location.x, o.location.y
            if mp.in_water(x, y) and not bridged(x, y) and pi not in L.path_z:      # path_z: a deck or a stage of the project's own
                bad["person in the water"].append((x, y))
    L.update(0, 0.0)
    pf.log("check movers: %d boat, %d vehicle and %d person positions over 4 moments; %s" % (
        n["boat"], n["car"], n["person"], ", ".join("%d %s" % (len(v), k) for k, v in bad.items() if v) or "all where they belong"))
    for k, v in bad.items():
        tot = n["boat"] if k.startswith("boat") else n["person"] if k.startswith("person") else n["car"]
        if v:
            pf.check(len(v) <= 0.01 * tot, "movers: %d of %d positions: %s, e.g. at (%.0f, %.0f). Move the lane (life.boat_lanes) or fix the map's water" % (
                len(v), tot, k, v[0][0], v[0][1]), hard=len(v) > 0.01 * tot)


def on_open_water(mp, life):
    """Mapped bridge ways, vehicles and lamps over water with no deck under them: a bridge the project models high up
    while the map's road, its cars and its lamps lie on the water below it. Such a bridge belongs in place.json decks."""
    from mathutils.bvhtree import BVHTree
    import pf_city as city
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [bpy.data.objects.get(n) for n in ("bridges", "deck_ways")] + list(pf.LANDMARK) + list(pf.NEIGHBOURS)
    trees = []
    for o in objs:
        if o is not None and o.type == "MESH" and len(o.data.polygons):
            V = [o.matrix_world @ v.co for v in o.data.vertices]
            trees.append(BVHTree.FromPolygons(V, [tuple(p.vertices) for p in o.data.polygons]))
    gz = pf.gz if pf.TERRAIN else (lambda x, y, field="dry": 0.0)

    def decked(x, y, z):                     # a surface within 1.5 m under the thing's foot
        o, down = Vector((x, y, z + 1.0)), Vector((0, 0, -1))
        return any(t.ray_cast(o, down, 2.5)[0] is not None for t in trees)
    bad = {}

    def look(kind, x, y, z):
        if mp.in_water(x, y) and z - gz(x, y, "z") > -1.0 and not decked(x, y, z):
            bad.setdefault(kind, []).append((x, y))
    for r in mp.roads:
        if r.get("bridge"):
            for x, y, *_ in city.dense(r["p"], 10.0):
                u = mp.deck_at(x, y)
                look("mapped bridge way", x, y, u[1] if u else gz(x, y))
    if life is not None:
        boat = {i for i, r in enumerate(life.roles) if r == "boat"}
        life.update(0, 0.0)
        for c in life.cars:
            if c[1] not in boat:
                look("vehicle", c[0].location.x, c[0].location.y, c[0].location.z - c[6])
    for i, q in enumerate(getattr(mp, "lamps", []) or []):
        look("lamp", q[0], q[1], mp.deck_lamp_z.get(i, gz(q[0], q[1])))
    for kind, v in bad.items():
        pf.check(False, "bridges: %d %s position(s) over water with no deck under them, e.g. at (%.0f, %.0f). Give the modelled bridge in place.json \"decks\"" % (len(v), kind, v[0][0], v[0][1]), hard=False)
    pf.log("check decks: %s" % (", ".join("%d %s over open water" % (len(v), k) for k, v in bad.items()) or "no bridge way, vehicle or lamp over water without a deck"))


def water_top(x, y, z, gz):
    """The height of the water as drawn at (x, y): the scene's water mesh, or the survey where there is none."""
    for name in ("water", "sea"):
        o = bpy.context.scene.objects.get(name)
        if o is not None and o.type == "MESH":
            inv = o.matrix_world.inverted()
            a, b = inv @ Vector((x, y, z + 100.0)), inv @ Vector((x, y, z - 100.0))
            ok, loc, _, _ = o.ray_cast(a, (b - a).normalized(), distance=(b - a).length)
            if ok:
                return (o.matrix_world @ loc).z
    return gz(x, y, "z")


def ride(mp, r, gz):
    """One ride (pf.ride): a path it can follow without jumps; a boat stays on the water, a shuttle ends at its stations."""
    name, P = r["o"].name, r["path"]
    if not pf.check(len(P) >= 2, "moving: ride %r needs a path of two points or more" % name):
        return
    if r["mode"] == "loop" and r["speed"]:
        pf.check(math.dist(P[0], P[-1]) <= 1.0, "moving: ride %r loops, but its path ends %.0f m from where it starts: close it" % (name, math.dist(P[0], P[-1])))
    if r["mode"] == "shuttle" and r["speed"]:
        pf.check(0 < r["ramp"] <= r["len"] / r["speed"] + 1e-6, "moving: ride %r: ramp %.0f s must be above 0 and no longer than the run takes at full speed" % (name, r["ramp"]))
    for k, want in enumerate(r.get("stations") or ()):
        off = math.dist(P[-k], want)                          # k 0: the first point, 1: the last
        pf.check(off <= 1.0, "moving: ride %r ends %.1f m from its station" % (name, off))
    period = max(r["len"] / r["speed"] * 2 + 2 * r["dwell"] + 2 * r["ramp"], 1.0) if r["speed"] else 10.0
    dry = high = low = 0
    for i in range(200):
        q = pf.ride_state(r, period * i / 200)
        if q is None:
            continue
        x, y, z = q[:3]
        if r["water"]:
            dry += not mp.in_water(x, y)
            high = max(high, abs(z - water_top(x, y, z, gz)))
        else:
            low = max(low, gz(x, y, "z") - z)
    pf.check(not dry, "moving: ride %r floats, but its path leaves the water (%d of 200 moments)" % (name, dry))
    pf.check(high <= 0.6, "moving: ride %r floats %.1f m off the water surface" % (name, high), hard=False)
    pf.check(low <= 1.0, "moving: ride %r runs %.1f m below the ground" % (name, low), hard=False)


def moving(mp):
    """The registered movers (pf.clock, pf.spin, pf.flag, pf.fall) are what they say: every part is there, a clock's
    hands were modelled at 12, its normal points out of the dial, a flag hangs above the ground, a fall runs downhill to
    the ground or to water. And an object named like one of these with nothing registered is a thing left frozen."""
    gz = pf.gz if pf.TERRAIN else (lambda x, y, field="dry": 0.0)
    alive = {o.name for o in bpy.context.scene.objects}
    parts = pf.moving_objects()
    gone = 0
    for o in parts:
        try:
            gone += o.name not in alive or not o.data or not len(o.data.vertices)
        except ReferenceError:
            gone += 1
    pf.check(not gone, "moving: %d registered part(s) are missing or empty (removed or joined after registering)" % gone)
    if gone:
        return
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for i, c in enumerate(pf.CLOCKS):
        C, n, up = c["c"], c["n"], c["up"]
        up = (up - n * up.dot(n)).normalized()
        right = up.cross(n)                                   # 3 o'clock, seen from outside
        kinds = {k for k, _, _ in c["hands"]}
        pf.check({"h", "m"} <= kinds, "moving: clock %d has no %s hand" % (i, "hour" if "h" not in kinds else "minute"))
        for k in sorted(kinds):
            V = [o.matrix_world @ v.co - C for kk, o, _ in c["hands"] if kk == k for v in o.data.vertices]
            far_ = max(math.hypot(p.dot(right), p.dot(up)) for p in V)
            ends = [p for p in V if math.hypot(p.dot(right), p.dot(up)) > 0.97 * far_]      # the tip reaches farther than any tail; a blunt one has corners
            tip = sum(ends, V[0] * 0.0) / len(ends)
            a = math.degrees(math.atan2(tip.dot(right), tip.dot(up)))
            pf.check(abs(a) <= 4.0, "moving: clock %d %s hand points %.0f degrees from 12 as modelled: model it at 12 (pointing along face_up)" % (i, {"h": "hour", "m": "minute", "s": "second"}[k], a))
        # nothing may stand right in front of the dial, and seen from its back there is the building
        own = {o.name for _, o, _ in c["hands"]}
        start, hit_name, dist = C + n * 0.6, None, None
        for _ in range(8):
            ok, loc, _, _, obj, _ = bpy.context.scene.ray_cast(dg, start, n, distance=6.0)
            if not ok:
                break
            if obj.name in own:
                start = loc + n * 0.01
                continue
            hit_name, dist = obj.name, (loc - C).length
            break
        pf.check(hit_name is None, "moving: clock %d: %s stands %.1f m in front of the dial: the normal must point out of it (or the hands are buried)" % (i, hit_name, dist or 0.0))
    for i, f in enumerate(pf.FLAGS):
        for end, p in (("foot", f["B"]), ("top", f["T"])):
            h = p[2] - gz(p[0], p[1])
            pf.check(h > 1.0, "moving: flag %d: the %s of its hoist is %.1f m above the ground" % (i, end, h))
    for f in pf.FALLS:
        P = f["points"]
        pf.check(len(P) >= 2 and all(b[2] <= a[2] + 0.05 for a, b in zip(P, P[1:])) and P[-1][2] < P[0][2],
                 "moving: fall %r must run downhill from its first point to its last" % f["name"])
        x, y, z = P[-1]
        h = z - gz(x, y, "z")
        pf.check(mp.in_water(x, y) or -1.5 <= h <= 1.5, "moving: fall %r ends %.1f m above the ground: it must reach the ground or water" % (f["name"], h), hard=False)
    for r in pf.rides():
        ride(mp, r, gz)
    words = {"clock": pf.CLOCKS, "clocks": pf.CLOCKS, "dial": pf.CLOCKS, "dials": pf.CLOCKS, "zifferblatt": pf.CLOCKS,
             "flag": pf.FLAGS, "flags": pf.FLAGS, "waterfall": pf.FALLS, "waterfalls": pf.FALLS}
    frozen = sorted(o.name for o in bpy.context.scene.objects if o.type == "MESH" and any(w in words and not words[w] for w in re.split(r"[^a-z]+", o.name.lower())))
    pf.check(not frozen, "moving: %s: named like a clock, flag or waterfall but nothing is registered to move (pf.clock, pf.flag, pf.fall)" % ", ".join(frozen[:6]), hard=False)
    pf.log("check moving: %d dial(s), %d spinning, %d flag(s), %d fall(s), %d ride(s)" % (len(pf.CLOCKS), len(pf.SPINS), len(pf.FLAGS), len(pf.FALLS), len(pf.rides())))


def far(mp):
    if mp.has_far and mp.far_buildings == [] and mp.FR > mp.R * 1.5:
        pf.check(False, "the far ring has no mapped buildings: run pf map --reuse when Overpass answers", hard=False)


def views(mp, H):
    """Every view button must show something. The automatic cameras are placed as if the site were flat and open: on a
    hill or in a wood they land in the ground, in a crown or face the sky. Those are moved; the project's own are reported."""
    import pf_cam
    own, trees, bad = cfg("views") or {}, getattr(pf, "TREES_AT", None) or [], 0
    for name, d in pf_cam.views(mp, H).items():
        if d.get("hidden"):
            continue
        why = pf_cam.view_fault(d, mp, trees, H)
        if not why:
            continue
        bad += 1
        fix = None
        if name not in own and name != "top":
            (x, y, z), to = d["from"], d["to"]
            up = z - pf.gz(x, y) if name == "street" else None
            for lift in ((0.0,) if up is not None else (0.0, 0.25 * H, 0.6 * H, 1.2 * H)):
                for k in range(1, 24):
                    a = (k // 2 + 1) * (1 if k % 2 else -1) * math.radians(15) if k > 1 or lift == 0 else 0.0
                    px, py = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
                    if mp.in_water(px, py) and up is not None or mp.in_building(px, py):
                        continue
                    t = dict(d, **{"from": [px, py, (pf.gz(px, py) + up) if up is not None else max(z, pf.gz(px, py) + 8.0) + lift], "to": to})
                    if not pf_cam.view_fault(t, mp, trees, H):
                        fix = t
                        break
                if fix:
                    break
        if fix:
            pf_cam.FIXED[name] = fix
            pf.log("check views: '%s': %s; moved to %s" % (name, why, [round(v, 1) for v in fix["from"]]))
        else:
            pf.check(False, "view '%s': %s (give it its own camera in place.json \"views\")" % (name, why), hard=False)
    if not bad:
        pf.log("check views: every view button shows the place")


def run(mp, L, H):
    skip = set(cfg("checks.skip", []) or [])
    for name, fn in (("named", lambda: named(mp)), ("water", lambda: water(mp)), ("landmark", lambda: landmark(H)), ("facts", lambda: facts(H)),
                     ("life", lambda: life(mp, L)), ("movers", lambda: movers(mp, L)), ("decks", lambda: on_open_water(mp, L)), ("moving", lambda: moving(mp)), ("far", lambda: far(mp)), ("views", lambda: views(mp, H))):
        if name in skip:
            continue
        try:
            fn()
        except Exception as e:                       # a broken check must not hide the others
            pf.check(False, "check %s crashed: %r" % (name, e), hard=False)
    hard = [m for h, m in pf.CHECKS if h]
    soft = [m for h, m in pf.CHECKS if not h]
    for m in soft:
        pf.log("CHECK WARN:", m)
    for m in hard:
        pf.log("CHECK FAIL:", m)
    pf.log("checks: %d failed, %d warning(s)" % (len(hard), len(soft)))
    if hard and cfg("checks.strict", True) not in (False, 0, "0", "false"):
        pf.log("STOPPED: fix the failed checks first (or checks.strict=0 for this run)")
        raise SystemExit(3)
