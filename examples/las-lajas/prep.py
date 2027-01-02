"""python3 prep.py: writes map/terrain.json (canyon cut into the survey) and map/osm.json (river, woods and near footpaths
are built by landmark.py, so they are taken out of the map or added to it here). Starts from the *_orig / *_srtm copies."""
import json, math, os
import numpy as np
import terr

t = json.load(open("map/terrain_srtm.json"))
for k in ("fine", "coarse"):
    g = t[k]
    X, Y = np.meshgrid(g["x0"] + np.arange(g["nx"]) * g["step"], g["y0"] + np.arange(g["ny"]) * g["step"])
    z = terr.h(X, Y)
    g["z"] = [round(float(a), 2) for a in z.ravel()]
    print(k, round(float(z.min()), 1), round(float(z.max()), 1))
t["pin_m"] = None
json.dump(t, open("map/terrain.json", "w"))

d = json.load(open("map/osm_orig.json"))
d["waterways"] = [w for w in d["waterways"] if w["k"] != "river"]
if d.get("far"):
    d["far"]["waterways"] = [w for w in d["far"].get("waterways", []) if w["k"] != "river"]
    d["far"]["water"] = []
d["water"] = []
d["areas"] = []
near = lambda p, r: any(math.hypot(x - terr.O[0], y - terr.O[1]) < r for x, y in p)


def dense(p):
    out = []
    for a, b in zip(p, p[1:]):
        n = max(1, int(math.dist(a, b) / 3))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    return out + [tuple(p[-1])]


# no mapped way within 105 m of the church: the paths there are modelled on the canyon's walls. Farther out, no way over the gorge.
roads = []
for r in d["roads"]:
    run = []
    for q in dense(r["p"]):
        if math.hypot(q[0] - terr.O[0], q[1] - terr.O[1]) < 105 or float(terr.river(*q)[0]) < 20:
            if len(run) > 1:
                roads.append({**r, "p": run, "bridge": False})
            run = []
        else:
            run.append(list(q))
    if len(run) > 1:
        roads.append({**r, "p": run, "bridge": False})
# the road winding up the hill has no pavements: drawn as a plain narrow road
for r in roads:
    if r["k"] not in ("footway", "path", "steps", "pedestrian", "cycleway", "track"):
        r["k"], r["lanes"] = "service", None
d["roads"] = roads
d["buildings"] = [b for b in d["buildings"] if not near(b["p"], 75) and float(terr.river(*b["p"][0])[0]) > 22]
json.dump(d, open("map/osm.json", "w"))
print("roads", len(roads), "buildings", len(d["buildings"]))
