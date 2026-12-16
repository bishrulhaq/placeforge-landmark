"""Build checks: the silent failures earlier places hit, caught before anything renders.

Each one cost a render before it was seen: a coast that closed into a sea over the city (no people placed, no
error), a named mall the fetcher dropped, a neighbours entry that matched nothing, a landmark at the wrong height.
pf_scene runs these after the build; a failed hard check stops the run with exit code 3 before any render, export
or bake. place.json "checks": {"strict": false} turns the stop into a warning; "checks": {"skip": ["named"]}
skips single checks (names: named, water, landmark, life, far).
"""
import json, math, os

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
                if mp.in_water(x, y) and not bridged(x, y):
                    bad["vehicle in the water"].append((x, y))
                elif abs(z - c[6] - gz(x, y)) > 0.05:
                    bad["vehicle off the ground"].append((x, y))
        for o, mi, pi, s0, v, off, ph in L.walkers:
            n["person"] += 1
            x, y = o.location.x, o.location.y
            if mp.in_water(x, y) and not bridged(x, y):
                bad["person in the water"].append((x, y))
    L.update(0, 0.0)
    pf.log("check movers: %d boat, %d vehicle and %d person positions over 4 moments; %s" % (
        n["boat"], n["car"], n["person"], ", ".join("%d %s" % (len(v), k) for k, v in bad.items() if v) or "all where they belong"))
    for k, v in bad.items():
        tot = n["boat"] if k.startswith("boat") else n["person"] if k.startswith("person") else n["car"]
        if v:
            pf.check(len(v) <= 0.01 * tot, "movers: %d of %d positions: %s, e.g. at (%.0f, %.0f). Move the lane (life.boat_lanes) or fix the map's water" % (
                len(v), tot, k, v[0][0], v[0][1]), hard=len(v) > 0.01 * tot)


def far(mp):
    if mp.has_far and mp.far_buildings == [] and mp.FR > mp.R * 1.5:
        pf.check(False, "the far ring has no mapped buildings: run pf map --reuse when Overpass answers", hard=False)


def run(mp, L, H):
    skip = set(cfg("checks.skip", []) or [])
    for name, fn in (("named", lambda: named(mp)), ("water", lambda: water(mp)), ("landmark", lambda: landmark(H)), ("facts", lambda: facts(H)),
                     ("life", lambda: life(mp, L)), ("movers", lambda: movers(mp, L)), ("far", lambda: far(mp))):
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
