"""The open elevation tiles (about 30 m) round off the ridge the wall stands on. This lifts the ground under the wall
back towards the crest the survey itself shows within 12 m of the line, and lets it fall away on both sides.
Run once after `pf terrain`:  python3 sharpen.py   (the survey's own grid is kept as map/terrain.raw.json)."""
import json, math, os, shutil
import numpy as np

P = os.path.dirname(os.path.abspath(__file__))
F, RAW = os.path.join(P, "map", "terrain.json"), os.path.join(P, "map", "terrain.raw.json")
if not os.path.exists(RAW):
    shutil.copy(F, RAW)
d = json.load(open(RAW))
W = json.load(open(os.path.join(P, "walldata.json")))["wall"]


def samples(line, step=4.0):
    out = []
    for a, b in zip(line, line[1:]):
        n = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    return out + [tuple(line[-1])]


g = d["fine"]
z = np.array(g["z"], float).reshape(g["ny"], g["nx"])


def at(x, y, grid, zz):
    i = int(round((x - grid["x0"]) / grid["step"]))
    j = int(round((y - grid["y0"]) / grid["step"]))
    if not (0 <= i < grid["nx"] and 0 <= j < grid["ny"]):
        return None
    return zz[j, i]


for key in ("fine", "coarse"):
    g = d[key]
    zz = np.array(g["z"], float).reshape(g["ny"], g["nx"])
    src = zz.copy()
    X = g["x0"] + np.arange(g["nx"]) * g["step"]
    Y = g["y0"] + np.arange(g["ny"]) * g["step"]
    new = src.copy()
    for name, line in W.items():
        S = samples(line)
        crest = []
        for x, y in S:
            v = [at(x + dx, y + dy, g, src) for dx in (-12, -6, 0, 6, 12) for dy in (-12, -6, 0, 6, 12)]
            v = [q for q in v if q is not None]
            crest.append(max(v) if v else None)
        for k, (x, y) in enumerate(S):
            win = [c for c in crest[max(0, k - 4):k + 5] if c is not None]
            if not win:
                continue
            c = sum(win) / len(win)
            i0, i1 = np.searchsorted(X, [x - 80, x + 80])
            j0, j1 = np.searchsorted(Y, [y - 80, y + 80])
            if i0 >= i1 or j0 >= j1:
                continue
            xx, yy = np.meshgrid(X[i0:i1], Y[j0:j1])
            dist = np.hypot(xx - x, yy - y)
            flat = 6.0 if key == "fine" else 24.0
            target = c - np.maximum(0.0, dist - flat) * 0.65 - (0.0 if key == "fine" else 2.0)
            new[j0:j1, i0:i1] = np.maximum(new[j0:j1, i0:i1], target)
    print(key, "cells raised", int((new > src + 0.5).sum()), "most %.1f m" % (new - src).max())
    g["z"] = [round(float(v), 2) for v in new.ravel()]
json.dump(d, open(F, "w"), separators=(",", ":"))

# The mapped footways are the walk on top of the wall itself and hiking trails under the trees: neither shows from
# above, and drawn on the ground they read as white roads. Taken out of the map (kept as map/osm.raw.json).
M, MRAW = os.path.join(P, "map", "osm.json"), os.path.join(P, "map", "osm.raw.json")
if not os.path.exists(MRAW):
    shutil.copy(M, MRAW)
m = json.load(open(MRAW))
n = len(m["roads"])
m["roads"] = [r for r in m["roads"] if r["k"] not in ("path", "footway", "steps", "track")]
# The map also holds the wall and its towers as building outlines; drawn as houses they would stand inside the model.
near = [p for line in W.values() for p in samples(line)]
b0 = len(m["buildings"])


def on_wall(b):
    p = b["p"]
    cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
    return any(math.hypot(x - cx, y - cy) < 14 for x, y in near) or any(
        math.hypot(x - q[0], y - q[1]) < 3 for q in p for x, y in near)


m["buildings"] = [b for b in m["buildings"] if not on_wall(b)]
print("wall outlines left out of the buildings:", b0 - len(m["buildings"]))
json.dump(m, open(M, "w"), separators=(",", ":"))
print("footways and trails left out:", n - len(m["roads"]))
