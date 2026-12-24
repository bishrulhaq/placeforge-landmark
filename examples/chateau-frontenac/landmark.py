"""Château Frontenac, Québec City. The hotel is in hotel.py (central tower) and wings.py; town.py, terrace.py and river.py (when
present) draw the old town, the Dufferin Terrace and the river.

Axes: metres, +X east, +Y north, +Z up. The pin is the middle of the hotel; z = 0 is the deck of the Dufferin Terrace, 56.0 m above
sea level (Natural Resources Canada lidar). Sources and estimates: RESEARCH.md."""
import importlib, json, math, os, sys, traceback
import numpy as np
import bpy
import pf_core as pf
import pf_city as city
sys.path.insert(0, pf.PROJECT)
import hotel
import wings

KEEP_OUT = []
# the hotel's plot, a little inside its outer walls: mapped buildings, roads and paths in it are ours
PLOT = [(-99, -16), (-75, -65), (-60, -60), (-46, -53), (2, -30), (15, -24.5), (31, -16), (39, -5), (48.5, -4), (48.5, 29), (48, 41), (38.5, 50), (28.5, 58.5),
        (20, 65), (7, 62.5), (-16, 53), (-34, 43), (-72, 24), (-66, 4), (-84, -7)]
OTHERS = {}

for _n in ("town", "terrace", "river", "forecourt"):
    if os.path.exists(os.path.join(pf.PROJECT, _n + ".py")):
        try:
            OTHERS[_n] = importlib.import_module(_n)
            KEEP_OUT += getattr(OTHERS[_n], "KEEP_OUT", [])
            if hasattr(OTHERS[_n], "install"):
                OTHERS[_n].install()
        except Exception:
            OTHERS.pop(_n, None)
            pf.log("WARNING: %s.py left out:\n%s" % (_n, traceback.format_exc()))


def inside(x, y, P=PLOT):
    c = False
    for i in range(len(P)):
        (x0, y0), (x1, y1) = P[i - 1], P[i]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def _outside(line):
    """The pieces of a polyline that lie outside the hotel's plot."""
    out, run = [], []
    for a, b in zip(line, line[1:]):
        n = max(1, int(math.dist(a, b) / 1.0))
        pts = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
        if not any(inside(*p) for p in pts):
            run = run or [a]
            run.append(b)
            continue
        for p in pts:
            if inside(*p):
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
    """The map without the hotel and the lanes through its courts (cars would drive through the walls)."""
    d = json.load(open(path))
    cen = lambda p: (sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))
    n = len(d["buildings"])
    d["buildings"] = [b for b in d["buildings"] if not inside(*cen(b["p"]))]
    roads = []
    for r in d["roads"]:
        for p in _outside([tuple(q[:2]) for q in r["p"]]):
            if sum(math.dist(a, b) for a, b in zip(p, p[1:])) > 3.0:
                roads.append(dict(r, p=[list(q) for q in p]))
    pf.log("hotel plot: %d mapped buildings replaced by the model, %d roads became %d pieces" % (n - len(d["buildings"]), len(d["roads"]), len(roads)))
    d["roads"] = roads
    tmp = os.path.join(pf.PROJECT, "map", "osm_hotel.json")
    json.dump(d, open(tmp, "w"), separators=(",", ":"))
    _init(self, tmp)


city.Map.__init__ = _map_init


def measures():
    """Sizes read back from the finished meshes, for pf verify (scene z = metres above the terrace deck)."""
    P, top = [], {}
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith("Frontenac") and "paving" not in o.name:
            co = np.empty(len(o.data.vertices) * 3)
            o.data.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            top[o.name] = float(co[:, 2].max())
            P.append(co[:, :2])
    P = np.vstack(P)
    best = 0.0
    for a in np.radians(np.arange(0, 180, 1.0)):
        u = P @ np.array([math.cos(a), math.sin(a)])
        best = max(best, float(u.max() - u.min()))
    o = bpy.data.objects["Frontenac central tower"]
    m = [i for i, k in enumerate(o.data.materials) if k.name == "cf_dark"]
    ridge = max(o.data.vertices[v].co.z for f in o.data.polygons if f.material_index in m and len(f.vertices) == 4 and f.area > 5 for v in f.vertices)
    return {"tower_ridge": ridge, "tower_spike": top["Frontenac central tower"], "round_tower_vane": top["Frontenac round tower"],
            "pavilion_top": top["Frontenac St-Louis pavilion"], "carriage_tower_top": top["Frontenac carriage tower"], "hotel_length": best}


_finish = city.finish


def _town_first(mp, *a, **k):
    """The other modules build after the landmark, so that the engine's checks of the hotel measure the hotel only."""
    before = set(bpy.data.objects)
    for n, m in OTHERS.items():
        if hasattr(m, "build"):
            try:
                m.build(mp)
            except Exception:
                pf.log("WARNING: %s.build failed:\n%s" % (n, traceback.format_exc()))
    pf.NEIGHBOURS = list(pf.NEIGHBOURS) + [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    r = _finish(mp, *a, **k)
    _clear_hedges()
    return r


def _clear_hedges():
    """The engine lines every lawn with a hedge: none across the forecourt, whose lawns and walks are drawn from the photo."""
    o, m = bpy.data.objects.get("grass_hedges"), OTHERS.get("forecourt")
    if not o or not m:
        return
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    out = [f for f in bm.faces if inside(*f.calc_center_median()[:2], m.D["base"])]
    bmesh.ops.delete(bm, geom=out, context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    pf.log("forecourt: %d hedge faces cleared" % len(out))


city.finish = _town_first


def guests():
    """People through the courts and the carriage ways, on the surveyed setts (their number is a guess)."""
    if not hasattr(pf, "walk"):
        return
    on = lambda P: [(x, y, wings.court_z(x, y) - 56.0 + 0.20) for x, y in P]
    pf.walk(on([(-3.6, -32.6), (-6.4, -26.0), (-10.0, -17.9), (-16.6, -8.0), (-19.4, 1.6)]), people=9, width=2.6)       # rue Mont-Carmel to the door
    pf.walk(on([(-39.5, 43.8), (-34.4, 33.0), (-30.0, 22.8), (-25.0, 13.0), (-19.6, 3.6)]), people=8, width=2.6)        # rue Saint-Louis to the door
    for x, y, f in ((-20.6, 1.0, 60), (-21.4, 1.9, 150), (-23.4, 10.6, 80), (-15.2, -11.6, 30)):
        pf.stand(x, y, on([(x, y)])[0][2], f)


def build(mp):
    wings.build_all()
    guests()
    m = measures()
    pf.log("hotel: " + ", ".join("%s %.1f" % (k, v) for k, v in m.items()))
    return {"height": m["tower_spike"], "measures": m}
