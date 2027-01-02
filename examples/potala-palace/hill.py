"""Rebuild the ground of Marpo Ri (the Red Hill) in map/terrain.json. The open elevation tiles are coarse here and carry the
palace's own mass, so the hill under the landmark is shaped by hand from photos: a narrow east-west ridge, flat under the
buildings, falling to the plain about 70 m below the pin. Run after pf terrain (it keeps map/terrain_raw.json)."""
import json, os, shutil
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RAW, OUT = os.path.join(HERE, "map", "terrain_raw.json"), os.path.join(HERE, "map", "terrain.json")
PLAIN = -69.5
# x, crest height (m from the pin), crest's south edge y, north edge y
RIDGE = [(-300, -69.5, 0, 10), (-225, -58, -8, 14), (-185, -44, -10, 20), (-140, -30, -12, 30), (-95, -18, -10, 38), (-55, -8, -4, 45),
         (-10, -2, 8, 52), (45, -4, 12, 58), (90, -10, 10, 55), (140, -18, 8, 46), (190, -26, 18, 52), (235, -34, 26, 50), (270, -52, 28, 44), (310, -69.5, 30, 35)]


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def hill(X, Y):
    xs = [r[0] for r in RIDGE]
    top, s, n = (np.interp(X, xs, [r[k] for r in RIDGE]) for k in (1, 2, 3))
    rise = top - PLAIN
    ds, dn = np.maximum(s - Y, 0), np.maximum(Y - n, 0)
    run = np.where(Y < s, 22 + rise * 0.95, 20 + rise * 0.85)      # steeper at the back, long skirt in front
    f = 1 - np.clip((ds + dn) / run, 0, 1)
    f = f ** np.where(Y < s, 0.72, 1.15)                          # the front stands high under the walls
    rough = (np.sin(X * 0.11 + Y * 0.07) * np.sin(X * 0.043 - Y * 0.13) + 0.5 * np.sin(X * 0.23 + Y * 0.19)) * 2.2 * np.clip(f * (1 - f) * 4, 0, 1)
    return PLAIN + rise * f + rough


if __name__ == "__main__":
    if not os.path.exists(RAW):
        shutil.copy(OUT, RAW)
    d = json.load(open(RAW))
    for k in ("fine", "coarse"):
        g = d[k]
        z = np.array(g["z"], float).reshape(g["ny"], g["nx"])
        X, Y = np.meshgrid(g["x0"] + np.arange(g["nx"]) * g["step"], g["y0"] + np.arange(g["ny"]) * g["step"])
        # the town round the hill: flat plain; the tiles' noise and roofs go away
        flat = smooth((np.hypot((X - 0) / 1.4, Y) - 650) / 250)
        base = PLAIN * (1 - flat) + z * flat
        h = hill(X, Y)
        # Chagpo Ri, the next hill to the south west, keeps the survey's shape
        keep = smooth((np.hypot(X + 340, Y + 300) - 110) / 90)
        base = np.maximum(base, np.where(keep < 1, z * (1 - keep) + PLAIN * keep, PLAIN))
        z = np.maximum(base, h)
        g["z"] = [round(float(v), 2) for v in z.ravel()]
    json.dump(d, open(OUT, "w"))
    print("hill shaped")
