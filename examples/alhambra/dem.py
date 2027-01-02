"""Replace the open terrain tiles with Spain's 5 m laser survey (IGN-CNIG MDT05, CC BY 4.0).
The open tiles are about 30 m and round the Alhambra hill off by up to 25 m. Run after `pf terrain`:
    python3 dem.py        (in the project folder)"""
import json, math, os, urllib.request
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "place.json")))
LAT, LON = P["lat"], P["lon"]
URL = ("https://servicios.idee.es/wcs-inspire/mdt?service=WCS&version=2.0.1&request=GetCoverage&CoverageId=Elevacion4258_5"
       "&subset=Lat(37.1665,37.1865)&subset=Long(-3.6020,-3.5770)&format=application/asc")
raw = os.path.join(HERE, "map", "ign.asc")
if not os.path.exists(raw):
    r = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "map-client/1.0"}), timeout=120)
    open(raw, "wb").write(r.read())
b = open(raw, "rb").read()
if b"filename=out.asc" in b:
    b = b.split(b"filename=out.asc")[1].split(b"\r\n--wcs")[0]
L = b.strip().decode().split("\n")
h, i = {}, 0
while L[i].split()[0][0].isalpha():
    k, v = L[i].split()
    h[k.lower()] = float(v)
    i += 1
A = np.array(" ".join(L[i:]).split(), float).reshape(int(h["nrows"]), int(h["ncols"]))[::-1]
cs = h["cellsize"]
T = json.load(open(os.path.join(HERE, "map", "terrain.json")))


def sample(x, y):
    fx = (LON + x / (111320 * math.cos(math.radians(LAT))) - h["xllcorner"]) / cs - 0.5
    fy = (LAT + y / 110990 - h["yllcorner"]) / cs - 0.5
    fx, fy = np.clip(fx, 0, A.shape[1] - 1.001), np.clip(fy, 0, A.shape[0] - 1.001)
    i, j = fx.astype(int), fy.astype(int)
    u, v = fx - i, fy - j
    return (A[j, i] * (1 - u) + A[j, i + 1] * u) * (1 - v) + (A[j + 1, i] * (1 - u) + A[j + 1, i + 1] * u) * v


old = T["pin_m"]
pin = float(sample(np.array(0.0), np.array(0.0)))
for key in ("fine", "coarse"):
    g = T[key]
    n, m = g["nx"], g["ny"]
    X, Y = np.meshgrid(g["x0"] + np.arange(n) * g["step"], g["y0"] + np.arange(m) * g["step"])
    z = np.array(g["z"], float).reshape(m, n) + old - pin
    new = sample(X, Y) - pin
    # full survey inside the box that was fetched, the old tiles outside it, blended over 60 m
    edge = np.minimum(1050 - np.abs(X), 1050 - np.abs(Y))
    w = np.clip(edge / 60.0, 0, 1)
    z = z * (1 - w) + new * w
    g["z"] = np.round(z, 2).ravel().tolist()
T["pin_m"] = round(pin, 2)
T["source"] = "ign-es-mdt05"
T["attribution"] = "Elevation: IGN-CNIG MDT05, (c) Instituto Geografico Nacional de Espana, CC BY 4.0; far ground: AWS Terrain Tiles"
json.dump(T, open(os.path.join(HERE, "map", "terrain.json"), "w"))
print("pin", pin, "range", min(T["fine"]["z"]), max(T["fine"]["z"]))
