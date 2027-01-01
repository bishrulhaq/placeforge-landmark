"""After `pf map`: drop the never-built A303 tunnel from the map and save the barrows, fields and woods (OSM, ODbL) to land.json.
Run:  python3 prep.py [overpass_result.json]"""
import json, math, sys
d = json.load(open("map/osm.json"))
n = len(d["roads"])
d["roads"] = [r for r in d["roads"] if r.get("k") not in ("proposed", "construction")]
d["far"]["roads"] = [r for r in d["far"]["roads"] if r.get("k") not in ("proposed", "construction")]
json.dump(d, open("map/osm.json", "w"))
print("dropped proposed roads:", n - len(d["roads"]))
for r in d["roads"] + d["far"]["roads"]:
    if r.get("k") == "trunk":
        r["k"] = "motorway"      # the A303 has no rows of street trees; the engine plants them along "trunk" roads
json.dump(d, open("map/osm.json", "w"))
if len(sys.argv) > 1:
    LAT, LON = 51.17888, -1.82622
    kx, ky = 111320 * math.cos(math.radians(LAT)), 111200
    out = {"barrows": [], "fields": [], "woods": []}
    for e in json.load(open(sys.argv[1]))["elements"]:
        t = e.get("tags", {})
        g = e.get("geometry") or ([e] if "lat" in e else [])
        P = [[round((q["lon"] - LON) * kx, 1), round((q["lat"] - LAT) * ky, 1)] for q in g]
        if not P:
            continue
        if t.get("archaeological_site") == "tumulus" or t.get("historic") == "tomb":
            x, y = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)
            out["barrows"].append([round(x), round(y), round(max(p[0] for p in P) - min(p[0] for p in P))])
        elif t.get("landuse") in ("farmland", "meadow"):
            out["fields"].append({"k": t["landuse"], "p": P})
        elif t.get("natural") == "wood" or t.get("landuse") == "forest":
            out["woods"].append(P)
    json.dump(out, open("land.json", "w"), separators=(",", ":"))
    print({k: len(v) for k, v in out.items()})
