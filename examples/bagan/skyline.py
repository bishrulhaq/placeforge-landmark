"""The skyline of the real hills round the place, for the page: python3 skyline.py -> map/skyline.json
Heights: AWS Terrain Tiles (Terrarium, zoom 9), through the engine's tile cache. For every half degree of compass bearing it
keeps the highest angle above the level of the pin between 12 and 80 km, allowing for the curve of the Earth."""
import io, json, math, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "placeforge-landmark", "tools"))
import terrain_fetch as tf

P = json.load(open(os.path.join(HERE, "place.json")))
Z, R = 9, 6371000.0
n = 2 ** Z
az = np.radians(np.arange(0, 360, 0.5))                        # from east, anticlockwise (x east, y north)
d = np.arange(12000.0, 80001.0, 250.0)
x, y = np.outer(np.cos(az), d), np.outer(np.sin(az), d)
lat = P["lat"] + y / 110574.0
lon = P["lon"] + x / (111320.0 * math.cos(math.radians(P["lat"])))
lat, lon = np.append(lat.ravel(), P["lat"]), np.append(lon.ravel(), P["lon"])
fx = (lon + 180) / 360 * n * 256 - 0.5
fy = (1 - np.log(np.tan(np.radians(lat)) + 1 / np.cos(np.radians(lat))) / math.pi) / 2 * n * 256 - 0.5
tx0, tx1, ty0, ty1 = int(fx.min() // 256), int((fx.max() + 1) // 256), int(fy.min() // 256), int((fy.max() + 1) // 256)
at = [(a, b) for a in range(tx0, tx1 + 1) for b in range(ty0, ty1 + 1)]
jobs = [(tf.TT % (Z, a, b), "terrarium/%d/%d/%d.png" % (Z, a, b)) for a, b in at]
tf.prefetch(jobs, 8)
M = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), np.float32)
for (u, rel), (a, b) in zip(jobs, at):
    p = np.asarray(Image.open(io.BytesIO(tf.cached(u, rel))).convert("RGB"), np.float32)
    M[(b - ty0) * 256:(b - ty0 + 1) * 256, (a - tx0) * 256:(a - tx0 + 1) * 256] = p[:, :, 0] * 256 + p[:, :, 1] + p[:, :, 2] / 256 - 32768
i, j = (fx - tx0 * 256).astype(int), (fy - ty0 * 256).astype(int)
h = M[j, i]
pin, h = float(h[-1]), h[:-1].reshape(len(az), len(d))
ang = np.degrees(np.arctan((h - pin - d * d * 0.87 / (2 * R)) / d))
k = ang.argmax(1)
out = {"step_deg": 0.5, "angle_deg": [round(max(0.0, float(v)), 2) for v in ang.max(1)]}
json.dump(out, open(os.path.join(HERE, "map", "skyline.json"), "w"), separators=(",", ":"))
west = [i for i in range(len(az)) if 90 < i * 0.5 < 270]
print("pin %.0f m; west: highest %.2f deg, middle %.2f deg; at %.0f km" % (pin, max(out["angle_deg"][i] for i in west), float(np.median([out["angle_deg"][i] for i in west])), float(np.median(d[k[west]])) / 1000))
