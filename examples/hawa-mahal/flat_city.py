"""Run after `pf terrain`: the open height tiles are noisy over the old city (they carry roofs), so the town is laid flat
and the ground only rises again past 1.3 km, toward the Aravalli hills."""
import json, math, os
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "map", "terrain.json")
d = json.load(open(f))
for k in ("fine", "coarse"):
    g = d[k]
    for j in range(g["ny"]):
        for i in range(g["nx"]):
            r = math.hypot(g["x0"] + i * g["step"], g["y0"] + j * g["step"])
            t = min(1.0, max(0.0, (r - 1300.0) / 1500.0))
            g["z"][j * g["nx"] + i] = round(g["z"][j * g["nx"] + i] * t * t * (3 - 2 * t), 2)
json.dump(d, open(f, "w"))
