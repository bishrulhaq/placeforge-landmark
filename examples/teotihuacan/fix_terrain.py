"""The open elevation tiles saw the two pyramids as hills, so the ground under them stood about 60 m high.
This fills the ground inside both footprints from the land round them, then smooths the walked site.
Run once after `pf terrain`: python3 fix_terrain.py (the untouched grid is kept as map/terrain_raw.json)."""
import json, math, os, shutil
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PATH, RAW = os.path.join(HERE, "map", "terrain.json"), os.path.join(HERE, "map", "terrain_raw.json")
if not os.path.exists(RAW):
    shutil.copy(PATH, RAW)
d = json.load(open(RAW))
B = math.radians(15.5)
# (t east of the avenue's line through the pin, s north along it), metres: the two pyramids with their skirts
HOLES = [(-175, 185, -170, 180), (-375, -125, 625, 895)]


def fill(g, x0, y0, step, site_blur):
    nx, ny, z = g["nx"], g["ny"], np.array(g["z"], float).reshape(g["ny"], g["nx"])
    X, Y = np.meshgrid(x0 + step * np.arange(nx), y0 + step * np.arange(ny))
    T, S = X * math.cos(B) - Y * math.sin(B), X * math.sin(B) + Y * math.cos(B)
    mask = np.zeros(z.shape, bool)
    for t0, t1, s0, s1 in HOLES:
        mask |= (T > t0) & (T < t1) & (S > s0) & (S < s1)
    out = z.copy()
    out[mask] = np.median(z[~mask & (np.hypot(X, Y) < 600)])
    for _ in range(3000):
        a = (np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 4
        out[mask] = a[mask]
    site = (T > -560) & (T < 320) & (S > -1420) & (S < 980)
    sm = out.copy()
    for _ in range(site_blur):
        a = (np.roll(sm, 1, 0) + np.roll(sm, -1, 0) + np.roll(sm, 1, 1) + np.roll(sm, -1, 1)) / 4
        sm = np.where(site, a, sm)
    return sm


fine = fill(d["fine"], d["fine"]["x0"], d["fine"]["y0"], d["fine"]["step"], 300)
coarse = fill(d["coarse"], d["coarse"]["x0"], d["coarse"]["y0"], d["coarse"]["step"], 6)
f = d["fine"]
zero = float(fine[int(round(-f["y0"] / f["step"])), int(round(-f["x0"] / f["step"]))])
for key, g in (("fine", fine), ("coarse", coarse)):
    d[key]["z"] = [round(float(v) - zero, 2) for v in g.ravel()]
d["pin_m"] = round(d["pin_m"] + zero, 2)
json.dump(d, open(PATH, "w"), separators=(",", ":"))
print("pin now", d["pin_m"], "m; fine grid", round(float(fine.min() - zero), 1), "to", round(float(fine.max() - zero), 1))
for s in (-1200, -800, -400, 0, 400, 700):
    t = -247
    x, y = t * math.cos(B) + s * math.sin(B), -t * math.sin(B) + s * math.cos(B)
    i, j = int(round((x - f["x0"]) / 5)), int(round((y - f["y0"]) / 5))
    print("avenue s", s, "z", round(float(fine[j, i] - zero), 1))
