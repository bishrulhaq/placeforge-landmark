"""map/terrain.json from the Canadian lidar terrain (NRCan HRDEM, data/hrdem1200.npz 1 m and data/hrdem4200.npz 8 m).
z is stored from the Dufferin Terrace deck, 56.0 m above sea level. Run once: python3 prep_terrain.py"""
import json, os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
PIN = 56.0
a, c = np.load(H + "/data/hrdem1200.npz"), np.load(H + "/data/hrdem4200.npz")
old = json.load(open(H + "/map/terrain.json"))


def sample(d, X, Y):
    h, st = float(d["half"]), float(d["step"])

    g = d["dtm"].astype(np.float64)
    g = np.where(g < -100, np.nan, g)
    fx, fy = (X + h) / st, (Y + h) / st
    i, j = np.floor(fx).astype(int), np.floor(fy).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < g.shape[1] - 1) & (j < g.shape[0] - 1)
    i, j = np.clip(i, 0, g.shape[1] - 2), np.clip(j, 0, g.shape[0] - 2)
    u, v = fx - i, fy - j
    z = g[j, i] * (1 - u) * (1 - v) + g[j, i + 1] * u * (1 - v) + g[j + 1, i] * (1 - u) * v + g[j + 1, i + 1] * u * v
    return np.where(ok, z, np.nan)


out = {"source": "hrdem", "attribution": "Elevation: Natural Resources Canada HRDEM lidar (Open Government Licence Canada), AWS Terrain Tiles beyond", "pin_m": PIN}
for k in ("fine", "coarse"):
    g = old[k]
    X, Y = np.meshgrid(g["x0"] + np.arange(g["nx"]) * g["step"], g["y0"] + np.arange(g["ny"]) * g["step"])
    z = sample(a, X, Y)
    z = np.where(np.isnan(z), sample(c, X, Y), z)
    o = np.array(g["z"], float).reshape(X.shape) + old["pin_m"]
    m = np.isnan(z)
    print(k, g["nx"], "x", g["ny"], "survey share %.3f" % (1 - m.mean()), "old - new median %.2f, 95%% of |diff| %.1f m" % (np.nanmedian((o - z)[~m]), np.nanpercentile(np.abs((o - z)[~m]), 95)))
    z = np.where(m, o, z)
    out[k] = {**{q: g[q] for q in ("x0", "y0", "step", "nx", "ny")}, "z": [round(float(v) - PIN, 2) for v in z.ravel()]}
if old["source"] != "hrdem":
    json.dump(old, open(H + "/data/terrain_3dep.json", "w"), separators=(",", ":"))
json.dump(out, open(H + "/map/terrain.json", "w"), separators=(",", ":"))
