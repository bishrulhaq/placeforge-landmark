"""Run after every `pf map`: takes the island and its causeway out of the map (landmark.py and neighbours.py build them by hand)
and writes site.json with the island's outline, the causeway line, the map's pools and lawns and the beach line."""
import json, math, os, shutil
from shapely.geometry import Polygon, LineString, Point

os.chdir(os.path.dirname(os.path.abspath(__file__)))
raw = json.load(open("map/osm.json"))
if any(math.dist(c["p"][0], c["p"][-1]) < 1 and Polygon(c["p"]).buffer(30).contains(Point(0, 0)) for c in raw["coast"]):      # a fresh map: keep it whole
    shutil.copy("map/osm.json", "map/osm_full.json")
d = json.load(open("map/osm_full.json"))
isl = [c for c in d["coast"] if math.dist(c["p"][0], c["p"][-1]) < 1 and Polygon(c["p"]).buffer(30).contains(Point(0, 0))][0]
ring = Polygon(isl["p"])
near = ring.buffer(12)
inside = lambda p: near.contains(Point(*p))

bridge = [r for r in d["roads"] if r["bridge"] and r["k"] == "service" and any(inside(q) for q in r["p"])][0]["p"]
site = {"island": isl["p"][:-1], "causeway": bridge,
        "pools": [a["p"] for a in d["areas"] if a["k"] == "pool" and all(inside(q) for q in a["p"])],
        "lawns": [a["p"] for a in d["areas"] if a["k"] == "grass" and all(inside(q) for q in a["p"])],
        "terrace_blds": [b["p"] for b in d["buildings"] if all(inside(q) for q in b["p"]) and sum(q[0] for q in b["p"]) / len(b["p"]) < -70],
        "ring_road": [r["p"] for r in d["roads"] if r["k"] == "service" and not r["bridge"] and all(inside(q) for q in r["p"])],
        "piers": [a["p"] for a in d["areas"] if a["k"] == "pier" and sum(q[1] for q in a["p"]) / len(a["p"]) > 250],
        "slides": [w["p"] for w in d["waterways"] if 250 < w["p"][0][0] < 650 and -450 < w["p"][0][1] < 100]}


def clean(m):
    m["coast"] = [c for c in m["coast"] if not all(inside(q) for q in c["p"])]
    for k in ("buildings", "areas", "water", "waterways"):
        if k in m and m[k] and isinstance(m[k][0], dict):
            m[k] = [e for e in m[k] if not all(inside(q) for q in e["p"])]
    # the causeway's pier shape and the ways on it: only the one road stays, so that cars drive on the modelled deck
    m["areas"] = [a for a in m.get("areas", []) if not (a["k"] == "pier" and any(inside(q) for q in a["p"]))]
    m["roads"] = [r for r in m["roads"] if not (all(inside(q) for q in r["p"]) or (r["bridge"] and any(inside(q) for q in r["p"]) and r["p"] != bridge))]


clean(d)
clean(d["far"])
# one mapped footbridge in Wild Wadi has no deck in this scene: leave it out
d["roads"] = [r for r in d["roads"] if not (r["bridge"] and any(math.dist(q, (414, -235)) < 30 for q in r["p"]))]
json.dump(d, open("map/osm.json", "w"), separators=(",", ":"))

# the mainland shore, north to south
coast = max((c["p"] for c in d["coast"]), key=len)
site["shore"] = [list(q) for q in LineString(coast).simplify(2.0).coords]
json.dump(site, open("site.json", "w"), separators=(",", ":"))
print({k: len(v) for k, v in site.items()})
