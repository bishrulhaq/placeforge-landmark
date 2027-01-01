"""Run after every `pf map`. OpenStreetMap draws this stretch of the Thames in several touching pieces, and the joins show as
lines on the water. This joins them into one piece in map/osm.json. Needs shapely."""
import json, os
from shapely.geometry import Polygon
from shapely.ops import unary_union

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "map", "osm.json")
d = json.load(open(P, encoding="utf-8"))
river = [w for w in d["water"] if w["k"] == "river"]
rest = [w for w in d["water"] if w["k"] != "river"]
if not river:
    raise SystemExit("no river in map/osm.json")
u = unary_union([Polygon(w["p"]).buffer(0.6, join_style=2) for w in river]).buffer(-0.6, join_style=2)
pieces = [u] if u.geom_type == "Polygon" else sorted(u.geoms, key=lambda g: -g.area)
for g in pieces:
    rest.append(dict(river[0], p=[[round(x, 2), round(y, 2)] for x, y in list(g.exterior.coords)[:-1]]))
d["water"] = rest
json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False)
print("river pieces: %d -> %d" % (len(river), len(pieces)))
