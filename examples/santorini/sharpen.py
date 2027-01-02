"""Sharpen the caldera cliff in the open elevation tiles. Reads map/terrain_raw.json, writes map/terrain.json.
The tiles (about 30 m) round the cliff into one smooth slope. Photos show steep rock bands, so heights between the sea
and about 100 m are remapped into two steep faces with a bench between, and shallow gullies are cut into them.
Run again after pf terrain (copy the new terrain.json to terrain_raw.json first)."""
import json, os
import numpy as np

D = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(D, "map", "terrain_raw.json")))
pin = d["pin_m"]
F = ([0, 4, 14, 24, 46, 60, 72, 84, 100, 400], [0, 2.5, 5, 22, 38, 68, 76, 88, 100, 400])


def noise(x, y, s, seed):
    r = np.random.default_rng(seed).random((256, 256))
    fx, fy = x / s, y / s
    i, j = np.floor(fx).astype(int) % 256, np.floor(fy).astype(int) % 256
    a, b = fx % 1, fy % 1
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    i1, j1 = (i + 1) % 256, (j + 1) % 256
    return (r[i, j] * (1 - a) + r[i1, j] * a) * (1 - b) + (r[i, j1] * (1 - a) + r[i1, j1] * a) * b


for k in ("fine", "coarse"):
    g = d[k]
    z = np.array(g["z"]).reshape(g["ny"], g["nx"]) + pin
    X, Y = np.meshgrid(g["x0"] + np.arange(g["nx"]) * g["step"], g["y0"] + np.arange(g["ny"]) * g["step"])
    gy, gx = np.gradient(z, g["step"])
    slope = np.hypot(gx, gy)
    # the caldera side and the tip (fine grid), any steep coast (coarse grid); the gentle outer slopes stay as they are
    w = np.clip((slope - 0.22) / 0.2, 0, 1)
    if k == "fine":
        w *= np.clip((110 - Y) / 60, 0, 1)
        w = np.maximum(w, np.clip((20 - Y) / 30, 0, 1) * np.clip((z - 3) / 6, 0, 1))
    for _ in range(3):
        w = (w + np.roll(w, 1, 0) + np.roll(w, -1, 0) + np.roll(w, 1, 1) + np.roll(w, -1, 1)) / 5
    new = np.interp(z, *F)
    out = np.where((z > 0.5) & (z < 100), z * (1 - w) + new * w, z)
    n = noise(X, Y, 31.0, 3) - 0.5 + 0.5 * (noise(X, Y, 11.0, 4) - 0.5)
    face = np.clip((out - 6) / 10, 0, 1) * np.clip((92 - out) / 10, 0, 1) * w
    out = out + 11.0 * n * face
    if k == "fine":                                   # Ammoudi's quay: a low flat shelf under its houses
        q = np.clip((62 - np.hypot((X + 385) / 1.5, Y + 92)) / 15, 0, 1) * (z > 0.5)
        out = out * (1 - q) + np.minimum(out, 2.2) * q
    if k == "coarse":                                 # Therasia's wall: the 40 m tiles lean it back; the top keeps its real height
        wall = np.clip((-X - 900) / 300, 0, 1) * np.clip((-Y - 200) / 400, 0, 1) * (z > 3)
        out = out * (1 - wall) + np.maximum(out, np.interp(z, [0, 8, 30, 80, 150, 220, 400], [0, 30, 110, 180, 225, 260, 400])) * wall
    g["z"] = [round(float(v), 2) for v in (out - pin).ravel()]
json.dump(d, open(os.path.join(D, "map", "terrain.json"), "w"), separators=(",", ":"))
print("sharpened")
