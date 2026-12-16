"""Level the dome's plot. The 3DEP grid has a 4 m cross slope under the dome and smooths the built terrace away; the photos
(cc_01, cc_07) show the dome foot, the pond and the promenade on one level. Ground inside is set to 0 and blends out over
BLEND metres. Keeps the fetched grid in terrain_raw.json and always starts from it. Run after pf terrain."""
import json, math, os, shutil
D = os.path.dirname(os.path.abspath(__file__)); raw, dst = os.path.join(D, "terrain_raw.json"), os.path.join(D, "terrain.json")
if not os.path.exists(raw): shutil.copy(dst, raw)
t = json.load(open(raw)); f = t["fine"]; BLEND = 38.0
def gap(x, y):
    a = max(0.0, math.hypot(x, y) - 44.0)
    b = math.hypot(max(-48.0 - x, 0, x - 18.0), max(-100.0 - y, 0, y - 0.0))
    return min(a, b)
n = 0
for j in range(f["ny"]):
    y = f["y0"] + j * f["step"]
    if abs(y) > 190: continue
    for i in range(f["nx"]):
        x = f["x0"] + i * f["step"]; g = gap(x, y)
        if g < BLEND:
            k = g / BLEND; k = k * k * (3 - 2 * k); q = j * f["nx"] + i
            f["z"][q] = round(f["z"][q] * k, 2); n += 1
json.dump(t, open(dst, "w"), separators=(",", ":")); print("levelled", n, "cells")
