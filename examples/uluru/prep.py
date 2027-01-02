"""Run after `pf map`: writes map/terrain.json, map/dem.npz and map/katatjuta.npz from the Copernicus GLO-30 tiles and drops what
the page must not show (the closed climbing route). The two tiles (about 40 MB each) are fetched into _scratch/ if missing.
Needs numpy, scipy and Pillow. map/outline.json is OpenStreetMap relation 21227993 (the rock's outline).
usage: python3 prep.py"""
import json, math, os, urllib.request
import numpy as np
from PIL import Image
from scipy import ndimage

H = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(H, "place.json")))
LAT0, LON0 = P["lat"], P["lon"]
MY, MX = 110574.0, 111320.0 * math.cos(math.radians(LAT0))
for e in (130, 131):
    f = os.path.join(H, "_scratch", "cop_E%d.tif" % e)
    if not os.path.exists(f):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        n = "Copernicus_DSM_COG_10_S26_00_E%d_00_DEM" % e
        urllib.request.urlretrieve("https://copernicus-dem-30m.s3.amazonaws.com/%s/%s.tif" % (n, n), f)
T = {e: np.array(Image.open(os.path.join(H, "_scratch", "cop_E%d.tif" % e)), dtype=np.float64) for e in (130, 131)}


def sample(x, y):
    lon, lat = LON0 + x / MX, LAT0 + y / MY
    out = np.zeros(np.shape(x))
    for e, a in T.items():
        c = np.clip((lon - e) * 3600, 0, 3598.999)
        r = np.clip((-25.0 - lat) * 3600, 0, 3598.999)
        i, j = r.astype(int), c.astype(int)
        fr, fc = r - i, c - j
        v = a[i, j] * (1 - fr) * (1 - fc) + a[i, j + 1] * (1 - fr) * fc + a[i + 1, j] * fr * (1 - fc) + a[i + 1, j + 1] * fr * fc
        out = np.where(np.floor(lon) == e, v, out)
    return out


# the rock's outline as mapped
o = json.load(open(os.path.join(H, "map", "outline.json")))
rel = [e for e in o["elements"] if e["type"] == "relation"][0]
ring = max((m["geometry"] for m in rel["members"] if "geometry" in m), key=len)
ring = [((q["lon"] - LON0) * MX, (q["lat"] - LAT0) * MY) for q in ring]


def inside(X, Y, poly):
    c = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if ay != by:
            c ^= ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / (by - ay) + ax)
    return c


# the rock's own grid, 5 m
C = 5.0
xs = np.arange(math.floor(min(p[0] for p in ring) / C - 20) * C, max(p[0] for p in ring) + 100, C)
ys = np.arange(math.floor(min(p[1] for p in ring) / C - 20) * C, max(p[1] for p in ring) + 100, C)
X, Y = np.meshgrid(xs, ys)
Z = sample(X, Y)
IN = inside(X, Y, ring)
rim = ndimage.binary_dilation(IN, iterations=30) & ~ndimage.binary_dilation(IN, iterations=12)
plain = 863.0 - 348.0        # the published plain level: 863 m above the sea, 348 m above the plain
summit = float(Z[IN].max())
Z = plain + (Z - plain) * np.where(Z > plain, 348.0 / (summit - plain), 1.0)      # 30 m radar cells round the summit off by about 8 m
print("plain %.1f m, summit %.1f m, above the plain %.1f m (published 863 and 348)" % (plain, summit, summit - plain))
# the height field: the radar survey, its gullies sharpened and its sides steepened (30 m cells round the cliffs off)
z = np.maximum(Z - plain, 0.0)
d = ndimage.distance_transform_edt(IN) * C
sstep = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
z = z + 0.9 * (z - ndimage.gaussian_filter(z, 7)) * sstep(20, 80, d)
z = ndimage.gaussian_filter(z, 1.0)
core = d >= 75
near = ndimage.distance_transform_edt(~core, return_distances=False, return_indices=True)
tall = np.minimum(z[near[0], near[1]], ndimage.maximum_filter(z, 25))      # the height 75 m in: the wall rises to it, no higher, or a rim stands up
wall = ndimage.gaussian_filter(tall * np.clip(d / 75.0, 0, 1) ** 0.42, 1.5)
h = np.where(core, z, np.maximum(z, z + 0.9 * (wall - z)))
h = np.where(IN, np.clip(h, 3.0, 348.0), 0.0)
outd = ndimage.distance_transform_edt(~IN) * C
np.savez_compressed(os.path.join(H, "map", "dem.npz"), x0=xs[0], y0=ys[0], step=C, h=h.astype(np.float32), outd=outd.astype(np.float32), inside=IN,
                    ring=np.array(ring, dtype=np.float32), plain=plain, summit=summit)

# Kata Tjuta, about 30 km to the west
KS = 60.0
kx, ky = np.arange(-36000, -26500, KS), np.arange(0, 10500, KS)
KX, KY = np.meshgrid(kx, ky)
K = sample(KX, KY)
kplain = float(np.percentile(K, 8))
print("Kata Tjuta: plain %.0f, top %.0f m above the sea, at x %.0f y %.0f" % (kplain, K.max(), KX.flat[K.argmax()], KY.flat[K.argmax()]))
kz = ((K - kplain) * 546.0 / (K.max() - kplain))
kz = np.where(kz > 25, kz, 0.0)
kz = np.where(kz > 0, 0.55 * kz + 0.45 * ndimage.gaussian_filter(ndimage.maximum_filter(kz, 3), 1.0), 0.0)      # domes: fat, steep-sided
kz = np.minimum(kz, 546.0)
lab, n = ndimage.label(kz > 0)
size = ndimage.sum(np.ones_like(kz), lab, range(1, n + 1))
kz[~np.isin(lab, 1 + np.nonzero(size > 30)[0])] = 0.0
np.savez_compressed(os.path.join(H, "map", "katatjuta.npz"), x0=kx[0], y0=ky[0], step=KS, z=kz.astype(np.float32), top=float(K.max()), plain=kplain)


def grid(E, st):
    n = int(round(2 * E / st)) + 1
    g = np.arange(n) * st - E
    X, Y = np.meshgrid(g, g)
    z = ndimage.gaussian_filter(sample(X, Y), 1.0) - plain
    rock = ndimage.binary_dilation(inside(X, Y, ring), iterations=max(1, int(60 / st)))
    deep = ndimage.binary_erosion(inside(X, Y, ring), iterations=max(1, int(25 / st)))
    z = np.zeros_like(z)          # the plain, laid flat: its few metres of rise cut into thin dark wedges once thinned for the page;
    z[deep] = -4.0                # Uluru, the domes and the dunes are meshes of their own
    return {"x0": -E, "y0": -E, "step": st, "nx": n, "ny": n, "z": [round(float(v), 2) for v in z.ravel()]}


out = {"source": "copernicus-glo30", "lat": LAT0, "lon": LON0, "pin_m": round(plain, 2),
       "attribution": "Elevation: Copernicus DEM GLO-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA",
       "fine": grid(5200.0, 32.5), "coarse": grid(16000.0, 160.0)}
json.dump(out, open(os.path.join(H, "map", "terrain.json"), "w"), separators=(",", ":"))

# no climbing route: closed since 26 October 2019
f = os.path.join(H, "map", "osm.json")
m = json.load(open(f))
n = len(m["roads"])
m["buildings"] = [b for b in m["buildings"] if not (-1900 < b["p"][0][0] < -1700 and 100 < b["p"][0][1] < 300)]      # three shelter roofs drew as a white block in the hero
for r in m["roads"]:
    if r["k"] in ("primary", "secondary", "tertiary", "trunk"):
        r["k"] = "unclassified"           # the engine plants rows of trees along the bigger kinds; the desert has none
m["trees"] = []                                          # the few mapped resort trees would be drawn as palms
m["roads"] = [r for r in m["roads"] if "climb" not in (r.get("name") or "").lower()]
print("climb ways removed:", n - len(m["roads"]))
json.dump(m, open(f, "w"), separators=(",", ":"))
