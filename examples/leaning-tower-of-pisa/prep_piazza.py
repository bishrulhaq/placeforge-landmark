"""Prepares data/piazza.json for neighbours.py (run with the system python, it needs shapely):
   python3 prep_piazza.py
Inputs: map/osm.json (grass, footways, Camposanto outline) and data/osm_walls_raw.json (barrier=city_wall ways fetched
from Overpass for this pin, (c) OpenStreetMap contributors, ODbL).
Output: the Piazza dei Miracoli lawn as one big green cut into mowing stripes, with the stone paths and the marble aprons
of the monuments cut out of it; the Camposanto's outer and inner outlines; the city wall polylines."""
import json, math, os
from shapely.geometry import Polygon, LineString, box, Point, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
osm = json.load(open(os.path.join(HERE, "map/osm.json")))
raw = json.load(open(os.path.join(HERE, "data/osm_walls_raw.json")))
lat0, lon0 = osm["meta"]["lat"], osm["meta"]["lon"]


def xy(g):
    return ((g["lon"] - lon0) * 111320.0 * math.cos(math.radians(lat0)), (g["lat"] - lat0) * 110574.0)


def rings(g):
    if g.is_empty:
        return []
    gs = list(g.geoms) if hasattr(g, "geoms") else [g]
    out = []
    for p in gs:
        if p.geom_type != "Polygon" or p.area < 2.0:
            continue
        out.append({"ext": [[round(x, 2), round(y, 2)] for x, y in list(p.exterior.coords)[:-1]],
                    "holes": [[[round(x, 2), round(y, 2)] for x, y in list(h.coords)[:-1]] for h in p.interiors]})
    return out


# --- lawn: the mapped grass of the piazza, merged
grass = []
for a in osm["areas"]:
    if a["k"] != "grass":
        continue
    xs = [p[0] for p in a["p"]]
    ys = [p[1] for p in a["p"]]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    if -312 < cx < 72 and -58 < cy < 92 and Polygon(a["p"]).area > 40:
        grass.append(Polygon(a["p"]).buffer(0))
G = unary_union(grass).buffer(5.0).buffer(-5.0)
# the northern part of the big west lawn runs along the Camposanto: keep the whole thing, clip at the wall side later
camp = [b for b in osm["buildings"] if "camposanto" in (b.get("name") or "").lower()][0]
CAMP = Polygon(camp["p"]).buffer(0).simplify(0.4)
cap = [b for b in osm["buildings"] if "cappella dal pozzo" in (b.get("name") or "").lower()][0]
CAPPELLA = Polygon(cap["p"]).buffer(0)
# --- paths: mapped pedestrian ways and footways across the lawn
paths = []
for r in osm["roads"]:
    if r["k"] not in ("pedestrian", "footway"):
        continue
    xs = [p[0] for p in r["p"]]
    ys = [p[1] for p in r["p"]]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    if -312 < cx < 90 and -60 < cy < 95 and len(r["p"]) >= 2:
        w = 2.2 if r["k"] == "pedestrian" else 1.4
        paths.append(LineString(r["p"]).buffer(w, cap_style=2))
P = unary_union(paths)
# --- aprons: Duomo platform, Baptistery steps, tower ring (the tower's catino is in landmark.py)
DUOMO = unary_union([box(-122.6, 11.3, -33.5, 48.4), box(-69.9, -2.4, -44.4, 62.4),
                     Point(-29.0, 29.7).buffer(11.5), Point(-57.7, 62.2).buffer(7.5), Point(-57.7, -0.5).buffer(7.5)])
APRON = DUOMO.buffer(3.6)
BAPT = Point(-196.0, 27.9).buffer(21.0)
TOWER = Point(0.0, 0.0).buffer(14.6)
blds = []
for b in osm["buildings"]:
    if b.get("part"):
        continue
    try:
        pg = Polygon(b["p"]).buffer(0)
    except Exception:
        continue
    if abs(pg.centroid.x + 100) < 260 and abs(pg.centroid.y - 20) < 160:
        blds.append(pg)
# --- city walls
want = {262190756, 302682353, 1007139356}
walls = []
for e in raw["elements"]:
    if e["type"] == "way" and e["id"] in want:
        pts = [xy(g) for g in e["geometry"]]
        pts = [p for p in pts if math.hypot(p[0], p[1]) < 760]
        walls.append([[round(a, 2), round(b, 2)] for a, b in pts])
WALLS = unary_union([LineString(w) for w in walls if len(w) > 1]).buffer(2.1)       # the lawn stops 2.1 m from the wall's axis (it is 2.2 m thick)
L = G.difference(P).difference(APRON).difference(BAPT).difference(TOWER).difference(unary_union(blds).buffer(0.6))
L = L.difference(CAMP.buffer(0.5)).difference(WALLS)
L = L.buffer(-0.4).buffer(0.4)
L = L.intersection(box(-310, -60, 90, 160))
# mowing stripes: bands of constant x, 6 m wide, alternating
sa, sb = [], []
x = -312.0
i = 0
while x < 92:
    band = L.intersection(box(x, -70, x + 6.0, 170))
    (sa if i % 2 == 0 else sb).extend(rings(band))
    x += 6.0
    i += 1
# --- Camposanto
inner = CAMP.buffer(-10.5)
cmp_ = {"outer": [[round(x, 2), round(y, 2)] for x, y in list(CAMP.exterior.coords)[:-1]], "inner": rings(inner),
        "cappella": [[round(x, 2), round(y, 2)] for x, y in list(CAPPELLA.exterior.coords)[:-1]]}
# --- Duomo/Baptistery aprons for the marble platform meshes
out = {"lawn_a": sa, "lawn_b": sb, "camposanto": cmp_, "walls": walls,
       "duomo_apron": rings(APRON.difference(unary_union([box(-122.6, 11.3, -33.5, 48.4)]).buffer(0.0)).buffer(0)) if False else rings(APRON)}
json.dump(out, open(os.path.join(HERE, "data/piazza.json"), "w"))
print("lawn polygons", len(sa), len(sb), "area m2", round(L.area), "walls", [len(w) for w in walls], "camposanto inner", len(cmp_["inner"]))
