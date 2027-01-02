"""Shapes shared by the ground fit and the model: the courtyards, trenches and rim heights of the northern group at Lalibela.
Run after `pf map` and `pf terrain`:   python3 prep.py     (safe to run again; keeps untouched downloads as map/*_orig.json)
World frame: metres, x east, y north, pin at Bete Medhane Alem. z = 0 near the ground at the pin."""
import json, math, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = (-110.0, -70.0, 55.0, 60.0)           # x0, y0, x1, y1: the ground landmark.py builds itself
F1, F2 = -10.5, -13.0                       # courtyard floor of Medhane Alem, and of the Maryam courtyard
C = (-2.5, 2.3)                             # centre of Bete Medhane Alem (OpenStreetMap outline)
TURN = 3.1                                  # its long axis, degrees anticlockwise from east


def to_world(u, v):
    c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))
    return C[0] + u * c - v * s, C[1] + u * s + v * c


# name: (outline in world metres, floor(x, y))
def _court1():
    return [to_world(u, v) for u, v in ((-22.0, -15.5), (-20.0, -17.4), (-6, -17.0), (10, -17.6), (20.2, -16.8), (22.0, -14.0), (21.5, -2), (22.3, 10),
                                        (21.0, 16.0), (17, 17.6), (2, 17.0), (-12, 17.8), (-20.5, 16.6), (-22.0, 13.0), (-21.6, 0))]


COURT2 = [(-70.0, 9.6), (-64.0, 11.4), (-52.0, 13.6), (-40.0, 13.0), (-29.0, 11.0), (-26.6, 7.0), (-26.2, -4.0), (-26.6, -18.0),
          (-31.0, -21.0), (-44.0, -25.6), (-55.0, -24.6), (-63.0, -23.6), (-71.0, -21.0), (-76.0, -17.0), (-85.8, -15.6), (-85.8, 9.2), (-73.0, 9.6)]


def line_poly(pts, w):
    L, R = [], []
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy)
        nx, ny = -dy / d * w / 2, dx / d * w / 2
        L.append((p[0] + nx, p[1] + ny))
        R.append((p[0] - nx, p[1] - ny))
    return L + R[::-1]


# trenches: (centre line from the courtyard end outwards, width)
TRENCH = {"south_west": ([(-46.0, -26.4), (-48.0, -33.0), (-52.0, -40.0), (-62.0, -43.5), (-72.0, -45.0)], 2.6),
          "east": ([(20.6, -8.0), (27.0, -8.5), (33.0, -6.0), (38.0, 0.0), (42.0, 7.0)], 2.8),
          "north": ([(-9.0, 20.8), (-12.0, 27.0), (-19.0, 33.0), (-24.0, 41.0), (-28.0, 49.0)], 2.4),
          }


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def table(tab, x):
    if x <= tab[0][0]:
        return tab[0][1]
    for (a, p), (b, q) in zip(tab, tab[1:]):
        if x <= b:
            return p + (q - p) * (x - a) / (b - a)
    return tab[-1][1]


def rim(x, y, real):
    """Ground level round the courtyards: it falls to the west and south-west as the hill does, handed over to the surveyed ground farther out."""
    near = table([(-110, -8.0), (-90, -5.0), (-75, -3.4), (-58, -2.4), (-38, -1.6), (-27, -0.5), (-3, 0.6), (20, 1.9), (40, 3.2), (55, 4.2)], x) + 0.025 * y
    d = math.hypot(max(abs(x + 30) - 55, 0), max(abs(y) - 30, 0))
    return near + (real - near) * smooth(0.0, 28.0, d)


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
        if a >= b:
            return z[j * n + i] * (1 - a) + z[j * n + i + 1] * (a - b) + z[(j + 1) * n + i + 1] * b
        return z[j * n + i] * (1 - b) + z[(j + 1) * n + i] * (b - a) + z[(j + 1) * n + i + 1] * a
    return f


def real_ground():
    return sampler(json.load(open(os.path.join(HERE, "map", "terrain_orig.json")))["fine"])


def trench_floor(name, real):
    """Height of a trench floor along its line: from the courtyard floor up to the ground at its far end."""
    pts, w = TRENCH[name]
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + math.dist(a, b))
    start = {"south_west": F2, "east": F1, "north": F1}[name]
    end = pts[-1]
    top = rim(end[0], end[1], real(*end)) - 0.3

    def f(s):
        return start + (top - start) * smooth(0.04, 0.98, s / L[-1])
    return f, L


def pits(real):
    out = {"court1": (_court1(), lambda x, y: F1), "court2": (COURT2, lambda x, y: F2)}
    for name, (pts, w) in TRENCH.items():
        f, L = trench_floor(name, real)

        def floor(x, y, pts=pts, f=f, L=L):
            best = (1e9, 0.0)
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                dx, dy = b[0] - a[0], b[1] - a[1]
                t = min(1.0, max(0.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
                d = math.hypot(x - a[0] - dx * t, y - a[1] - dy * t)
                if d < best[0]:
                    best = (d, L[i] + (L[i + 1] - L[i]) * t)
            return f(best[1])
        out[name] = (line_poly(pts, w), floor)
    return out


def main():
    for name in ("osm", "terrain"):
        p, o = os.path.join(HERE, "map", name + ".json"), os.path.join(HERE, "map", name + "_orig.json")
        if not os.path.exists(o):
            shutil.copy(p, o)
    T = json.load(open(os.path.join(HERE, "map", "terrain_orig.json")))
    g = T["fine"]
    real = real_ground()
    P = pits(real)
    x0, y0, x1, y1 = BOX
    n = 0
    for j in range(g["ny"]):
        y = g["y0"] + j * g["step"]
        for i in range(g["nx"]):
            x = g["x0"] + i * g["step"]
            if not (x0 - 25 < x < x1 + 25 and y0 - 25 < y < y1 + 25):
                continue
            z = rim(x, y, real(x, y))
            for poly, floor in P.values():
                if inside(poly, x, y):
                    z = floor(x, y)
            g["z"][j * g["nx"] + i] = round(z, 2)
            n += 1
    json.dump(T, open(os.path.join(HERE, "map", "terrain.json"), "w"))
    M = json.load(open(os.path.join(HERE, "map", "osm_orig.json")))
    polys = [v[0] for v in P.values()]

    def dense(p):
        for a, b in zip(p, p[1:]):
            for k in range(13):
                yield a[0] + (b[0] - a[0]) * k / 12, a[1] + (b[1] - a[1]) * k / 12

    def in_site(x, y, m=0.0):
        return any(inside(q, x + dx, y + dy) for q in polys for dx, dy in ((0, 0), (m, 0), (-m, 0), (0, m), (0, -m)))
    rounds, keep = [], []
    for b in M["buildings"]:
        p = b["p"]
        cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        r = sum(math.hypot(q[0] - cx, q[1] - cy) for q in p) / len(p)
        if -100 < cx < 30 and -32 < cy < 25:
            continue                                                    # the churches and their shelters: landmark.py builds them
        if any(in_site(*q, 3.0) for q in dense(p + p[:1])):
            continue
        if len(p) >= 7 and r < 6 and math.hypot(cx, cy) < 430 and max(math.hypot(q[0] - cx, q[1] - cy) for q in p) < r * 1.25:
            rounds.append([round(cx, 1), round(cy, 1), round(r, 2)])    # a round house
            continue
        if not b.get("h"):
            b["h"] = 3.4 + 1.6 * ((int(abs(cx) * 7 + abs(cy) * 3) % 5) / 4)      # the town is low: one tall storey, now and then two
        keep.append(b)
    M["buildings"] = keep
    site = lambda q: -100 < q[0] < 32 and -36 < q[1] < 28
    for k in ("roads", "waterways"):
        M[k] = [o for o in M[k] if not any(in_site(*q, 2.0) or site(q) for q in dense(o["p"]))]
    M["areas"] = [a for a in M["areas"] if a["k"] not in ("rock", "religious")]
    M["trees"] = [t for t in M["trees"] if not (site(t) or in_site(t[0], t[1], 4))]
    json.dump(M, open(os.path.join(HERE, "map", "osm.json"), "w"), ensure_ascii=False)
    json.dump(rounds, open(os.path.join(HERE, "map", "rounds.json"), "w"))
    print("ground points set:", n, "round houses:", len(rounds))


if __name__ == "__main__":
    main()
