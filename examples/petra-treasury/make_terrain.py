"""Shape the ground round the canyon. The open elevation tiles are about 30 m apart in effect, far too coarse for a
gorge a few metres wide, so the floor is laid here (canyon.py) and blended into the tiles farther out.
Run from the project folder after `pf terrain`: python3 make_terrain.py. Also takes the mapped paths out of the
drawn map near the canyon (they are sand like the rest of the floor)."""
import json, math, os, shutil
import numpy as np
import canyon as C

here = os.path.dirname(os.path.abspath(__file__))
raw = os.path.join(here, "map", "terrain.raw.json")
out = os.path.join(here, "map", "terrain.json")
if not os.path.exists(raw):
    shutil.copy(out, raw)
d = json.load(open(raw))
base = None
for key in ("fine", "coarse"):
    G = d[key]
    z = np.array(G["z"], float).reshape(G["ny"], G["nx"])
    X, Y = np.meshgrid(G["x0"] + np.arange(G["nx"]) * G["step"], G["y0"] + np.arange(G["ny"]) * G["step"])
    if base is None:
        # the tiles' own height along the canyon stands for the floor: a wide low average of it is taken as zero
        dist = C.dist(X, Y)
        base = float(np.percentile(z[(dist < 10) & (np.hypot(X, Y) < 150)], 30))
        print("floor in the tiles: %.1f m over the pin" % base)
    dist = C.dist(X, Y)
    floor = C.floor_z(X, Y)
    land = np.maximum(z - base, floor)
    # under the modelled cliffs the ground stays low; past them it rises to the tiles' own hills
    w = C.smooth(30.0, 95.0, dist)
    cap = np.where(dist < 55.0, 0.55 * C.rock_top(X, Y), 1e9)
    new = floor + np.minimum(land - floor, cap) * w
    new = np.where(dist < 14.0, floor, new)
    G["z"] = [round(float(v), 2) for v in new.ravel()]
d["note"] = "canyon floor laid by make_terrain.py and blended into the tiles"
json.dump(d, open(out, "w"))

osm = os.path.join(here, "map", "osm.json")
m = json.load(open(osm))
print("map keys", list(m.keys()), {k: len(v) for k, v in m.items() if isinstance(v, list)})

def near(pts, r):
    a = np.array(pts, float)
    return bool((C.dist(a[:, 0], a[:, 1]) < r).any())


def dense(pts):
    out = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / 5))
        out += [[a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n] for i in range(n)]
    return out + [pts[-1]]


m["roads"] = [r for r in m["roads"] if not near(dense(r["p"]), 70.0)]
m["buildings"] = [b for b in m["buildings"] if math.hypot(*b["p"][0]) > 250.0]      # the court's tea stall and toilets are left out
m["waterways"] = []                                                                    # the wadi is dry
m["areas"] = []
m["points"] = []
json.dump(m, open(osm, "w"))
