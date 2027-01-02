"""Lowers the survey under the Viaduct and Lighter Basins to harbour level.

The elevation survey reads quays, boats and buildings as ground inside the basins, so the engine lays their
water about 4.8 m above the harbour. Run once after `pf terrain`; running it again changes nothing.
Usage: python3 fix_terrain.py <project folder>
"""
import json, os, sys

P = os.path.join(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)), "map")
T = json.load(open(os.path.join(P, "terrain.json")))
water = json.load(open(os.path.join(P, "osm.json")))["water"]
rings = [w["p"] for w in water if w["k"] == "lock" or w.get("name") in ("Lighter Basin", "Viaduct Basin")
         or (w["k"] == "water" and -450 < w["p"][0][0] < -330 and 400 < w["p"][0][1] < 520)]
low = -float(T["pin_m"])                              # harbour level


def inside(q, x, y):
    c = False
    for (ax, ay), (bx, by) in zip(q, q[1:] + q[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            c = not c
    return c


for key in ("fine", "coarse"):
    g = T[key]
    n = 0
    for ring in rings:
        s, nx = g["step"], g["nx"]
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        for j in range(max(0, int((min(ys) - g["y0"]) / s) - 1), min(g["ny"], int((max(ys) - g["y0"]) / s) + 3)):
            for i in range(max(0, int((min(xs) - g["x0"]) / s) - 1), min(nx, int((max(xs) - g["x0"]) / s) + 3)):
                x, y = g["x0"] + i * s, g["y0"] + j * s
                if g["z"][j * nx + i] > low and any(inside(ring, x + dx, y + dy) for dx in (-s, 0, s) for dy in (-s, 0, s)):
                    g["z"][j * nx + i] = low
                    n += 1
    print("fix_terrain: %s grid, %d cells lowered to %.1f m" % (key, n, low))
json.dump(T, open(os.path.join(P, "terrain.json"), "w"))
