"""Ground of the Guaitara canyon round the sanctuary, as one function h(x, y) in metres, z = 0 at the bridge deck.

The open elevation data (AWS Terrain Tiles, SRTM) has one height every 30 m or so. It cannot see a gorge this narrow: it
puts the river about level with the church door. So near the river the ground is cut to a canyon profile read from
photos (river 30 m under the deck), and it returns to the survey's heights farther out. Plain numpy, used by prep.py and landmark.py."""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
O = (-13.0, -19.0)                                   # the middle of the church front, on the bridge axis
BEAR = 38.0                                          # the axis: from the bridge into the church
U = (math.cos(math.radians(BEAR)), -math.sin(math.radians(BEAR)))      # to the right, facing the front
Vd = (math.sin(math.radians(BEAR)), math.cos(math.radians(BEAR)))
DECK_ABOVE_RIVER = 30.0


def w(u, v):
    return (O[0] + u * U[0] + v * Vd[0], O[1] + u * U[1] + v * Vd[1])


def loc(x, y):
    dx, dy = x - O[0], y - O[1]
    return dx * U[0] + dy * U[1], dx * Vd[0] + dy * Vd[1]


_T = json.load(open(os.path.join(HERE, "map", "terrain_srtm.json")))


def _grid(k):
    g = _T[k]
    return g, np.array(g["z"]).reshape(g["ny"], g["nx"])


_F, _C = _grid("fine"), _grid("coarse")


def raw(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    out = None
    for (g, Z) in (_C, _F):
        i = np.clip((x - g["x0"]) / g["step"], 0, g["nx"] - 1.001)
        j = np.clip((y - g["y0"]) / g["step"], 0, g["ny"] - 1.001)
        i0, j0 = i.astype(int), j.astype(int)
        a, b = i - i0, j - j0
        v = (Z[j0, i0] * (1 - a) * (1 - b) + Z[j0, i0 + 1] * a * (1 - b) + Z[j0 + 1, i0] * (1 - a) * b + Z[j0 + 1, i0 + 1] * a * b)
        inside = (x >= g["x0"]) & (x <= g["x0"] + (g["nx"] - 1) * g["step"]) & (y >= g["y0"]) & (y <= g["y0"] + (g["ny"] - 1) * g["step"])
        out = v if out is None else np.where(inside, v, out)
    return out


_OSM = json.load(open(os.path.join(HERE, "map", "osm_orig.json")))
RIVER = [r for r in _OSM["waterways"] if r["k"] == "river"][0]["p"]
RIVER = [p for p in RIVER if abs(p[0]) < 2600 and abs(p[1]) < 2600]


def river(x, y):
    """Distance to the river line and the length along it at the nearest point."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    d, s, run = np.full(x.shape, 1e9), np.zeros(x.shape), 0.0
    for (ax, ay), (bx, by) in zip(RIVER, RIVER[1:]):
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        if L < 1e-6:
            continue
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (L * L), 0, 1)
        e = np.hypot(x - ax - t * dx, y - ay - t * dy)
        k = e < d
        d = np.where(k, e, d)
        s = np.where(k, run + t * L, s)
        run += L
    return d, s


S0 = float(river(*w(0, -5))[1])


def river_z(s):
    return -DECK_ABOVE_RIVER - 0.012 * np.clip(np.asarray(s, float) - S0, -600, 600)


def _sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _noise(x, y, cell, seed):
    r = np.random.default_rng(seed).uniform(-1, 1, (256, 256))
    fx, fy = x / cell, y / cell
    i, j = np.floor(fx).astype(int), np.floor(fy).astype(int)
    a, b = fx - i, fy - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    i, j = i % 256, j % 256
    i1, j1 = (i + 1) % 256, (j + 1) % 256
    return r[j, i] * (1 - a) * (1 - b) + r[j, i1] * a * (1 - b) + r[j1, i] * (1 - a) * b + r[j1, i1] * a * b


# Paths, local (u, v, z), with half width. Ground is cut to them; landmark.py builds the paving and walls on the same points.
PATHS = {
    # the ledge road behind the church (Calle 2 on the map)
    "ledge": (2.4, [(66, 47, 23.0), (56, 55, 22.5), (38, 58, 21.0), (12, 49, 19.0), (-14, 45, 18.0), (-40, 47, 18.5), (-66, 54, 21.0), (-95, 66, 27.0)]),
    # the stairs from the bridge plaza up the north-east wall to the village
    "stairs": (2.2, [(10.5, 12, 0.0), (11.5, 22, 2.0), (17, 30, 6.5), (27, 36, 11.5), (38, 42, 16.0), (50, 46, 19.0), (66, 47, 23.0)]),
    # the walk on the south-west bank: from the end of the bridge to the steps down from the road
    "bank": (2.4, [(0, -32.6, -0.02), (0, -36, -0.02), (8, -39.5, 0.5), (18, -41, 2.0), (30, -44, 5.0), (44, -49, 9.0), (56, -58, 14.0), (60, -72, 20.0)]),
}


def seg_near(pts, U_, V_):
    d, z = np.full(U_.shape, 1e9), np.zeros(U_.shape)
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = np.clip(((U_ - a[0]) * dx + (V_ - a[1]) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
        e = np.hypot(U_ - a[0] - t * dx, V_ - a[1] - t * dy)
        k = e < d
        d, z = np.where(k, e, d), np.where(k, a[2] + (b[2] - a[2]) * t, z)
    return d, z


def h(x, y, paths=True):
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    d, s = river(x, y)
    rz = river_z(s)
    u, v = loc(x, y)
    # broken walls: the distance to the river wanders, so the cliffs have buttresses and clefts
    dn = d + (6.0 * _noise(x, y, 23.0, 1) + 2.5 * _noise(x, y, 9.0, 2)) * _sm(11, 24, d) * (0.25 + 0.75 * _sm(20, 45, np.hypot(u * 0.7, v - 0)))
    prof = np.interp(dn, [0, 8.5, 12, 24, 34, 45, 62, 90, 150, 260], [-1.5, -0.8, 6, 27, 34, 45, 57, 66, 96, 140])
    zc = rz + prof
    zr = raw(x, y)
    far = _sm(55, 170, d)
    z = zc * (1 - far) + np.maximum(zr, zc - 35) * far
    z += (1.8 * _noise(x, y, 14.0, 3) + 0.8 * _noise(x, y, 5.5, 4)) * _sm(12, 20, d) * (1 - _sm(150, 300, d))
    # the side the famous photos look from is a lower, open slope, so the whole bridge is seen
    low = _sm(14, 40, u) * (1 - _sm(-22, -2, v)) * (1 - _sm(110, 170, u))
    z = z - low * np.maximum(0.0, z - (rz + 0.42 * np.maximum(0.0, d - 9)))
    # the church block stands down to the river; the rock rises to the deck only at its far end
    under = (1 - _sm(10.5, 24, np.abs(u))) * _sm(-2, 3, v) * (1 - _sm(30, 40, v))
    cap = np.interp(v, [-5, 15, 20, 26, 29, 40], [-29.4, -29.0, -20, -7, -0.6, 12])
    z = z - under * np.maximum(0.0, z - cap)
    # the plot of the side chapel and the foot of the stairs
    k = (u > -17) & (u < -8) & (v > 8) & (v < 24)
    z = np.where(k, np.minimum(z, -1.0), z)
    # nothing may stand through the bridge
    deck = (np.abs(u) < 10.5) & (v > -30.5) & (v <= 3.8)
    z = np.where(deck, np.minimum(z, np.interp(v, [-31, -27, -20, -12, 4], [-6, -16, -26, -30, -30])), z)
    # abutment: ground comes up behind the south-west end of the bridge
    k = _sm(-40, -33.5, v) * 0 + (1 - _sm(-33.6, -31, v)) * _sm(-52, -40, v) * (1 - _sm(9, 20, np.abs(u)))
    z = z * (1 - k) + (-0.9) * k
    if paths:
        for hw, pts in PATHS.values():
            e, pz = seg_near(pts, u, v)
            t = _sm(hw + 0.5, hw + 5.0, e)
            cut = (pz - 0.35) * (1 - t) + z * t
            # never fill under the bridge or the church
            keep = ~(deck | ((np.abs(u) < 9.3) & (v > 0) & (v < 28.5)))
            z = np.where(keep, cut, np.minimum(z, cut))
    return z
