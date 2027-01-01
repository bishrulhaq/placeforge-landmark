"""Fits the map and the ground heights to a church that is cut into the rock. Run after `pf map` and `pf terrain`:

    python3 prep.py            (safe to run again; it keeps the untouched downloads as map/*_orig.json)

The shapes here (pit, trench, rim height) are also what landmark.py builds from. Church frame: u to the east, v to the
north, turned BEAR degrees from true north. The church faces are square to this frame."""
import json, math, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
BEAR = 9.5                      # compass bearing of the church's local north, from the outline in OpenStreetMap
FLOOR = -12.0                   # pit floor; the top of the roof is z = 0
HALF = 55.0                     # the square of ground (metres each way from the pin) that landmark.py builds itself
# the pit's lip in church coordinates, from the cliff line in OpenStreetMap, rounded a little at the corners
PIT = [(-13.3, -9.0), (-11.8, -10.2), (-2.0, -10.6), (8.3, -11.1), (9.6, -10.0), (10.8, -1.0), (12.1, 8.4), (11.0, 10.2), (-3.0, 12.4), (-11.9, 13.7), (-13.2, 12.6), (-13.2, 0.1)]
# the sunken way in, from OpenStreetMap's paths: steps down from the south, then north to the tunnel on the west
TRENCH = [(4.5, -31.0), (-2.0, -27.0), (-7.7, -23.0), (-12.5, -20.8), (-17.0, -20.0), (-19.4, -15.5), (-20.6, -8.0), (-19.8, -2.6), (-17.0, 0.0)]


def to_local(x, y):
    c, s = math.cos(math.radians(BEAR)), math.sin(math.radians(BEAR))
    return x * c - y * s, x * s + y * c


def to_world(u, v):
    c, s = math.cos(math.radians(BEAR)), math.sin(math.radians(BEAR))
    return u * c + v * s, -u * s + v * c


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def inside(poly, x, y):
    c = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            c = not c
    return c


def sampler(g):
    def f(x, y):
        fx = min(max((x - g["x0"]) / g["step"], 0), g["nx"] - 1.001)
        fy = min(max((y - g["y0"]) / g["step"], 0), g["ny"] - 1.001)
        i, j, n = int(fx), int(fy), g["nx"]
        a, b, z = fx - i, fy - j, g["z"]
        if a >= b:                                                      # the engine's own diagonal
            return z[j * n + i] * (1 - a) + z[j * n + i + 1] * (a - b) + z[(j + 1) * n + i + 1] * b
        return z[j * n + i] * (1 - b) + z[(j + 1) * n + i] * (b - a) + z[(j + 1) * n + i + 1] * a
    return f


def rim(x, y, real):
    """Ground height near the church: a gentle rock slope at roof level, handed over to the surveyed ground farther out."""
    u, v = to_local(x, y)
    near = min(1.0, max(-1.5, 0.065 * u + 0.02 * v)) - 0.05
    return near + (real - near) * smooth(24.0, 52.0, math.hypot(x, y))


def main():
    for name in ("osm", "terrain"):
        p, o = os.path.join(HERE, "map", name + ".json"), os.path.join(HERE, "map", name + "_orig.json")
        if not os.path.exists(o):
            shutil.copy(p, o)
    T = json.load(open(os.path.join(HERE, "map", "terrain_orig.json")))
    g = T["fine"]
    real = sampler(dict(g, z=list(g["z"])))
    n = 0
    for j in range(g["ny"]):
        y = g["y0"] + j * g["step"]
        for i in range(g["nx"]):
            x = g["x0"] + i * g["step"]
            if max(abs(x), abs(y)) > HALF:
                continue
            z = rim(x, y, real(x, y))
            if inside(PIT, *to_local(x, y)):
                z = FLOOR                                               # so the page lets a camera and people stand in the pit
            g["z"][j * g["nx"] + i] = round(z, 2)
            n += 1
    json.dump(T, open(os.path.join(HERE, "map", "terrain.json"), "w"))
    M = json.load(open(os.path.join(HERE, "map", "osm_orig.json")))
    near = lambda p, r: any(math.hypot(q[0], q[1]) < r for q in p)

    def crosses(p, r):
        for a, b in zip(p, p[1:]):
            for k in range(11):
                if math.hypot(a[0] + (b[0] - a[0]) * k / 10, a[1] + (b[1] - a[1]) * k / 10) < r:
                    return True
        return near(p, r)
    rounds, keep = [], []
    for b in M["buildings"]:
        p = b["p"]
        cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        r = sum(math.hypot(q[0] - cx, q[1] - cy) for q in p) / len(p)
        if math.hypot(cx, cy) < 22:
            continue                                                    # the church itself
        if len(p) >= 7 and r < 5.5 and math.hypot(cx, cy) < 420 and max(math.hypot(q[0] - cx, q[1] - cy) for q in p) < r * 1.2:
            rounds.append([round(cx, 1), round(cy, 1), round(r, 2)])    # a round house: landmark.py builds these with thatch
            continue
        keep.append(b)
    M["buildings"] = keep
    for k in ("roads", "waterways"):
        M[k] = [o for o in M[k] if not crosses(o["p"], 36.0)]
    M["areas"] = [a for a in M["areas"] if not (a["k"] in ("rock", "religious"))]
    M["trees"] = [t for t in M["trees"] if math.hypot(t[0], t[1]) > 30]
    json.dump(M, open(os.path.join(HERE, "map", "osm.json"), "w"), ensure_ascii=False)
    json.dump(rounds, open(os.path.join(HERE, "map", "rounds.json"), "w"))
    print("ground points set:", n, "round houses:", len(rounds))


if __name__ == "__main__":
    main()
