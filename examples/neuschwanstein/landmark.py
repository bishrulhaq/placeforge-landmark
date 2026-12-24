"""Neuschwanstein Castle, Bavaria. The castle is in castle.py, the rock, courts and bastion in ridge.py; neighbours.py adds the
houses, Marienbruecke, Hohenschwangau Castle and the mountains. This file wires them into the engine and plants the forest.

Axes: metres, +X east, +Y north, +Z up; the pin is the middle of the upper court, whose paving is z = 0 (968.9 m above sea level)."""
import json, math, os, random, sys, collections
import numpy as np
import bpy
import pf_core as pf
import pf_city as city
sys.path.insert(0, pf.PROJECT)
import ridge
import castle
import lodtown

KEEP_OUT = []                                    # landmark.clear_rects covers the ridge
FOREST = []                                      # mapped woodland, taken out of the engine's hands (it plants 5,000 trees a wood at most)

ridge.install()                                  # the survey ground, before the city is built


def _cut(line, r, m=0.5):
    """The pieces of a polyline outside a rectangle."""
    ins = lambda p: r[0] + m < p[0] < r[2] - m and r[1] + m < p[1] < r[3] - m
    out, run = [], []
    for a, b in zip(line, line[1:]):
        n = max(1, int(math.dist(a, b) / 2.0))
        pts = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
        if not any(ins(p) for p in pts):
            run = run or [a]
            run.append(b)
            continue
        for p in pts:
            if ins(p):
                if len(run) > 1:
                    out.append(run)
                run = []
            else:
                run.append(p)
    if len(run) > 1:
        out.append(run)
    return out


_init = city.Map.__init__


def _map_init(self, path):
    """The map without what this project draws itself: roads and paths across the ridge patch, and the woods."""
    d = json.load(open(path))
    roads = []
    for r in d["roads"]:
        if r.get("bridge") and all(math.dist(q[:2], (-22, -287)) < 25 for q in r["p"]):
            continue                                 # Marienbruecke is modelled in marienbruecke.py
        for p in _cut([tuple(q) for q in r["p"]], ridge.RECT):
            roads.append(dict(r, p=[list(q) for q in p]))
    d["roads"] = roads
    d["buildings"] = lodtown.drop_mapped(d["buildings"])
    FOREST[:] = [a for a in d["areas"] if a["k"] in ("forest", "scrub")]
    d["areas"] = [a for a in d["areas"] if a["k"] not in ("forest", "scrub")]
    if d.get("far"):
        d["far"]["buildings"] = lodtown.drop_far(d["far"].get("buildings") or [])
        FOREST.extend(a for a in d["far"].get("areas", []) if a["k"] == "forest")
        d["far"]["areas"] = [a for a in d["far"].get("areas", []) if a["k"] != "forest"]
    tmp = os.path.join(pf.PROJECT, "map", "osm_site.json")
    json.dump(d, open(tmp, "w"), separators=(",", ":"))
    _init(self, tmp)


city.Map.__init__ = _map_init

import gorge                                     # the Poellat gorge from the 1 m survey, over the engine's ground
gorge.install()




def forest(mp):
    """Spruce, fir and beech on every mapped wood within 1.6 km, and on the ridge's own slopes: tall trees, kept off walls,
    roads, houses and bare rock. Heights 16 to 32 m, smaller at the foot of the walls as the photos show."""
    rng = random.Random(1869)
    lod = json.load(open(os.path.join(pf.PROJECT, "data", "lod2.json")))
    R2 = float(pf.cfg("forest.reach_m", 1850.0))
    wood, solid = city.Mask(R2 + 40, 4.0), city.Mask(R2 + 40, 1.0 if R2 < 900 else 2.0)
    for a in FOREST:
        wood.poly([tuple(q) for q in a["p"]])
    ring = []                                       # the castle's own footprint edges, for distances
    for b in lod:
        castle_ = math.hypot(*b["c"]) < 90 and any("Neuschwanstein" in (n or "") for n in b["name"])
        for k, p in b["f"]:
            if k == "G":
                q = [(v[0], v[1]) for v in p]
                solid.poly(q)
                if castle_:
                    ring += [(q[i - 1], q[i]) for i in range(len(q))]
    S = ridge.S_
    d_castle = np.full(ridge.GX.shape, 1e9)
    for a, c in ring:
        d_castle = np.minimum(d_castle, ridge.line_dist([a, c])[0])
    d_wall = ridge.line_dist(ridge.BASTION[:20])[0]
    d_stair = np.minimum.reduce([ridge.line_dist([a[:2], b[:2]])[0] for a, b in ridge.STAIRS])
    X0, X1, Y0, Y1 = ridge.X0, ridge.X1, ridge.Y0, ridge.Y1
    lo_ = S["lo"].copy()                              # nothing grows between the lower court and its walls
    for _ in range(5):
        lo_ = lo_ | np.roll(lo_, 1, 0) | np.roll(lo_, -1, 0) | np.roll(lo_, 1, 1) | np.roll(lo_, -1, 1)
    lo_ &= ridge.GY > -16
    out, why = [], collections.Counter()

    def slope_at(x, y):
        return math.hypot(pf.gz(x + 4, y) - pf.gz(x - 4, y), pf.gz(x, y + 4) - pf.gz(x, y - 4)) / 8.0

    def plant(x, y, near):
        on = X0 < x < X1 and Y0 < y < Y1
        room = 99.0
        if on:
            j, i = int(round(y - Y0)), int(round(x - X0))
            j, i = min(max(j, 0), ridge.H - 1), min(max(i, 0), ridge.W - 1)
            dc = d_castle[j, i]
            if S["up"][j, i] or lo_[j, i] or S["ter"][j, i] or S["dr"][j, i] < 5.5 or S["dt"][j, i] < 3.2 or S["dg"][j, i] < 2.5 or d_stair[j, i] < 3.5:
                why["laid ground"] += 1
                return
            if dc < 3.0 or d_wall[j, i] < 4.5 or solid.get(x, y):
                why["walls"] += 1
                return
            off = pf.gz(x, y) - ridge.bil(S["z"], x, y)        # the page stands trees on the 5 m field: only where it agrees with the rock
            if not -2.4 < off < 0.3:
                why["steep"] += 1
                return
            sl = S["slope"][j, i]
            if sl > 2.3 and rng.random() < 0.7:
                why["cliff"] += 1
                return
            room = min(dc, d_wall[j, i])
        else:
            if mp.in_water(x, y) or solid.get(x, y) or any(solid.get(x + a, y + c) for a, c in ((4, 0), (-4, 0), (0, 4), (0, -4))):
                return
            rd = mp.road_near(x, y)
            if rd and rd[0] < 2.6:
                return
            if near and slope_at(x, y) > 1.7 and rng.random() < 0.8:
                return
        r = rng.random()
        kind = (4 if r < 0.40 else 2 if r < 0.74 else 1) if on else (4 if r < 0.52 else 2 if r < 0.80 else 0 if r < 0.88 else 1)
        s = rng.uniform(1.25, 2.05) if kind == 4 else rng.uniform(1.35, 1.95) if kind == 2 else rng.uniform(1.15, 1.7)
        crown = {4: 3.3, 2: 3.4, 0: 5.0, 1: 3.4}[kind]
        if room < 40:                               # near the walls: younger growth, and crowns that do not reach the stone
            s = min(s, max(0.45, (room - 0.8) / crown), 0.75 + room / 28.0)
        out.append((x, y, 0.0, s, kind, rng.uniform(0, 6.283)))
        return True

    c = 4.1                                         # the ridge: several tries a cell, so the steep woods close up as in the photos
    for j in range(int((Y1 - Y0) / c)):
        for i in range(int((X1 - X0) / c)):
            for _ in range(7):
                if plant(X0 + (i + rng.random()) * c, Y0 + (j + rng.random()) * c, True):
                    break
    for r0, r1, step in ((0.0, 420.0, 6.0), (420.0, 950.0, 7.6), (950.0, R2, 10.5)):
        n = int(2 * r1 / step)
        for j in range(n):
            for i in range(n):
                x, y = -r1 + (i + rng.random()) * step, -r1 + (j + rng.random()) * step
                d = math.hypot(x, y)
                if not r0 <= d < r1:
                    continue
                if X0 < x < X1 and Y0 < y < Y1 or not wood.get(x, y):
                    continue
                plant(x, y, r1 < 1000)
    # the lime tree in the upper court, and the young maples by its south wall (cc_02)
    for x, y, s, k in ((21.4, -8.0, 1.05, 0), (16.6, -13.2, .62, 2), (12.6, -11.4, .55, 2)):
        out.append((x, y, 0.0, s, k, 1.0))
    mp.extra_trees = out
    kinds = collections.Counter(t[4] for t in out)
    pf.log("forest: %d trees (%s); left out near the castle: %s" % (len(out), dict(kinds), dict(why)))


def cone_top():
    """Tip of the north tower's roof cone, below the ball and the vane."""
    o = bpy.data.objects["Neuschwanstein north tower"]
    m = [i for i, k in enumerate(o.data.materials) if k.name in ("nsw_copper", "nsw_copper_d")]
    return max(o.data.vertices[v].co.z for f in o.data.polygons if f.material_index in m for v in f.vertices)


def measures():
    """Sizes read back from the finished meshes, for pf verify."""
    top = {}
    P = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith("Neuschwanstein") and not any(k in o.name for k in ("rock", "courts", "terrace", "rail")):
            co = np.empty(len(o.data.vertices) * 3)
            o.data.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            top[o.name] = float(co[:, 2].max())
            P.append(co[:, :2])
    P = np.vstack(P)
    best = None
    for a in np.radians(np.arange(0, 180, 1.0)):
        u = P @ np.array([math.cos(a), math.sin(a)])
        best = max(best or 0, float(u.max() - u.min()))
    return {"north_tower_vane": top["Neuschwanstein north tower"], "north_tower_cone": cone_top(), "square_tower_top": top["Neuschwanstein square tower"], "castle_length": best}


def build(mp):
    castle.build_all()
    ridge.build_all()
    forest(mp)
    # visitors walk the drive, the courts and the track (drawn here, so the engine has no path of its own to put them on)
    k = len(mp.roads)
    for p in ([(52.0, 19.6), (56.8, 21.6), (59.3, 25.5), (59.2, 30.5), (56.6, 35.4), (52.0, 39.2), (45.0, 40.0), (36.0, 38.8), (24.0, 37.2), (8.0, 37.2)],
              [(37.0, 14.0), (44.0, 12.0), (46.0, 2.0), (40.0, -3.0), (34.0, 2.0), (35.0, 12.0)],
              [(22.0, 10.0), (12.0, 5.5), (0.0, 1.0), (-10.0, -4.0), (-4.0, -7.5), (8.0, -6.5), (20.0, -1.5)],
              [(6.0, 35.6), (-10.0, 28.0), (-29.0, 17.3), (-45.0, 6.4), (-58.0, -2.0), (-74.0, -10.4), (-90.0, -18.4)]):
        mp.roads.append({"p": p, "k": "footway", "w": 3.0, "foot": True, "oneway": False, "id": k, "bridge": False, "key": ("", "footway", False, 3.0)})
        k += 1
    return {"height": 71.8, "measures": measures()}
