"""The open height tiles see the top of the monument as ground (a 280 m bump at the pin). The real hill top is about 265 m.
Take 265-268 m as the base level: hold a flat court 85 m round the monument, blend out over 60 m, keep the tiles beyond."""
import json, os
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "map")
raw = os.path.join(here, "terrain.raw.json")
if not os.path.exists(raw):
    os.replace(os.path.join(here, "terrain.json"), raw)
d = json.load(open(raw))
CX, CY, LIFT = 2.0, -4.4, 12.0
for key, blur in (("fine", 3), ("coarse", 0)):
    G = d[key]; nx, ny, z = G["nx"], G["ny"], [v + LIFT for v in G["z"]]
    for _ in range(2 if blur else 0):
        t = z[:]
        for j in range(ny):
            for i in range(nx):
                a, b = max(0, i - blur), min(nx, i + blur + 1)
                z[j * nx + i] = sum(t[j * nx + a:j * nx + b]) / (b - a)
        t = z[:]
        for j in range(ny):
            a, b = max(0, j - blur), min(ny, j + blur + 1)
            for i in range(nx):
                z[j * nx + i] = sum(t[k * nx + i] for k in range(a, b)) / (b - a)
    for j in range(ny):
        for i in range(nx):
            x, y = G["x0"] + i * G["step"] - CX, G["y0"] + j * G["step"] - CY
            r = max(abs(x), abs(y))
            if r < 150:
                w = min(1.0, max(0.0, (r - 85.0) / 65.0))
                w = w * w * (3 - 2 * w)
                z[j * nx + i] = min(z[j * nx + i], 0.0) * w
    G["z"] = [round(v, 2) for v in z]
d["pin_m"] = round(d["pin_m"] - LIFT, 2)
d["note"] = "cleaned by clean_terrain.py"
json.dump(d, open(os.path.join(here, "terrain.json"), "w"))
