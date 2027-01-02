"""The open height tiles carry buildings as bumps here (-5 to +6 m over a level embankment), so the ground is set level
by hand: every land cell at 0 m, every cell inside a mapped water outline at -5 m (the Thames below its wall)."""
import json, os, sys
import numpy as np

if len(sys.argv) > 1:
    os.chdir(sys.argv[1])

d = json.load(open("map/osm.json"))
t = json.load(open("map/terrain.json"))
polys = [np.array(w["p"] if isinstance(w, dict) else w, float) for w in d["water"]]


def inside(X, Y, p):
    c = np.zeros(X.shape, bool)
    x0, y0 = p[:, 0].min(), p[:, 1].min()
    m = (X >= x0) & (X <= p[:, 0].max()) & (Y >= y0) & (Y <= p[:, 1].max())
    if not m.any():
        return c
    x, y, r = X[m], Y[m], np.zeros(m.sum(), bool)
    for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, 0)):
        if ay != by:
            r ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    c[m] = r
    return c


for k in ("fine", "coarse"):
    g = t[k]
    X, Y = np.meshgrid(g["x0"] + np.arange(g["nx"]) * g["step"], g["y0"] + np.arange(g["ny"]) * g["step"])
    wet = np.zeros(X.shape, bool)
    for p in polys:
        if len(p) > 2 and abs(np.dot(p[:, 0], np.roll(p[:, 1], 1)) - np.dot(p[:, 1], np.roll(p[:, 0], 1))) / 2 > 2000:   # the river, not ponds
            wet |= inside(X, Y, p)
    g["z"] = np.where(wet, -5.0, 0.0).ravel().tolist()
    print(k, int(wet.sum()), "wet cells")
t["pin_m"] = 5.0
t["source"] = "level ground set by hand (river 5 m below)"
t["attribution"] = ""
json.dump(t, open("map/terrain.json", "w"))
