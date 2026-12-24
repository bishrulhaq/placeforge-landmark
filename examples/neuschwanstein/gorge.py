"""The Poellat gorge between the castle rock and Marienbruecke, from the Bavarian 1 m laser survey (DGM1, CC BY 4.0).

`python3 gorge.py` (plain Python with numpy, scipy, Pillow) reads data/dgm1/*.tif and writes data/gorge.npz: a triangle
mesh that keeps the survey within a few decimetres (small triangles where the rock is broken, large ones on even slopes),
the stream's course and water level, boulders and the trees' places. In Blender, `install()` makes the engine's 5 m ground
give way under it (the same way ridge.py does) and `build(mp)` draws it.

Real: every height, the stream's course (lowest line through the survey), the fall's steps and pool, the paths (OpenStreetMap).
The survey shows the water coming down from about -10 m to the pool at -57.8 m in steps at -17 and -22 m and one plunge,
83 m under the bridge's deck (published: about 90 m). Estimated: stream width, boulders, the colour of each face, the trees."""
import json, math, os, random

import numpy as np

H_ = os.path.dirname(os.path.abspath(__file__))
NPZ = os.path.join(H_, "data", "gorge.npz")

X0, X1, Y0, Y1 = -100, 150, -360, -90          # on the engine grid's 5 m lines; the north edge is ridge.py's south edge
RECT = (X0, Y0, X1, Y1)
NX, NY = X1 - X0 + 1, Y1 - Y0 + 1
POOL = [(-17.24, -281.65), (-18.52, -278.07), (-18.68, -274.84), (-17.06, -271.87), (-14.03, -269.29), (-8.08, -269.29),
        (-4.66, -272.64), (-4.88, -276.63), (-6.32, -280.03), (-10.22, -282.26)]      # OpenStreetMap's water polygon
POOL_Z = -57.45
IN_X, OUT_X = 8, 57                             # where OpenStreetMap's Poellat crosses the south and north edges
CLASSES = ["rock", "rock_d", "rock_o", "moss", "floor", "floor_l", "gorge_scree", "gorge_bed", "track"]


def inside(x, y, m=0.0):
    return X0 + m < x < X1 - m and Y0 + m < y < Y1 - m


# ------------------------------------------------------------------ offline: survey -> data/gorge.npz
def _noise(shape, cell, seed):
    h, w = shape
    r = np.random.default_rng(seed)
    q = r.uniform(-1, 1, (int(h / cell) + 3, int(w / cell) + 3))
    y, x = np.mgrid[0:h, 0:w] / float(cell)
    i, j = y.astype(int), x.astype(int)
    f, g = y - i, x - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    return (q[i, j] * (1 - g) + q[i, j + 1] * g) * (1 - f) + (q[i + 1, j] * (1 - g) + q[i + 1, j + 1] * g) * f


def _bil(Z, x, y):
    fx, fy = min(max(x - X0, 0), NX - 1.001), min(max(y - Y0, 0), NY - 1.001)
    i, j = int(fx), int(fy)
    u, v = fx - i, fy - j
    return float((1 - v) * ((1 - u) * Z[j, i] + u * Z[j, i + 1]) + v * ((1 - u) * Z[j + 1, i] + u * Z[j + 1, i + 1]))


def _line_dist(line, X, Y):
    D, S = np.full(X.shape, 1e9), np.zeros(X.shape)
    s = 0.0
    for a, b in zip(line, line[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        t = np.clip(((X - a[0]) * dx + (Y - a[1]) * dy) / max(L * L, 1e-9), 0, 1)
        d = np.hypot(X - a[0] - t * dx, Y - a[1] - t * dy)
        k = d < D
        D[k], S[k] = d[k], (s + t * L)[k]
        s += L
    return D, S


def _in_poly(poly, X, Y):
    m = np.zeros(X.shape, bool)
    for i in range(len(poly)):
        (xa, ya), (xb, yb) = poly[i - 1], poly[i]
        if ya == yb:
            continue
        m ^= ((Y < ya) != (Y < yb)) & (X < (xb - xa) * (Y - ya) / (yb - ya) + xa)
    return m


def _dense(line, step=1.0):
    out = [tuple(line[0])]
    for a, b in zip(line, line[1:]):
        n = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out


def _smooth(a, win):
    return np.convolve(np.pad(a, win // 2, mode="edge"), np.ones(win) / win, "valid")


def _thalweg(z):
    """The lowest way through the survey from the south edge to the north edge: flood outwards from the outlet, lowest first."""
    import heapq
    out, inn = (OUT_X - X0, NY - 1), (IN_X - X0, 0)
    par, pq, n = {}, [(z[out[1], out[0]], 0, out, None)], 0
    while pq:
        _, _, c, p = heapq.heappop(pq)
        if c in par:
            continue
        par[c] = p
        if c == inn:
            break
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                i, j = c[0] + a, c[1] + b
                if 0 <= i < NX and 0 <= j < NY and (i, j) not in par:
                    n += 1
                    heapq.heappush(pq, (z[j, i], n, (i, j), c))
    path = [inn]
    while par[path[-1]] is not None:
        path.append(par[path[-1]])
    return [(i + X0, j + Y0) for i, j in path]                  # upstream first


def _paths(raw):
    """OpenStreetMap's footpaths inside the patch, each with the survey's height smoothed along it."""
    m = json.load(open(os.path.join(H_, "map", "osm.json")))
    out = []
    for r in m["roads"]:
        if r.get("bridge") or r.get("tunnel"):
            continue
        run = []
        for p in _dense([tuple(q) for q in r["p"]]) + [(1e9, 1e9)]:
            if inside(*p, 0.5):
                run.append(p)
                continue
            if len(run) > 4:
                z = _smooth(np.array([_bil(raw, *q) for q in run]), 9)
                out.append((run, z, 0.8 if r["k"] in ("path", "footway", "steps") else 1.6))
            run = []
    return out


def _tin(Z, tol, seed=4):
    """A Delaunay mesh over the 1 m heights: start coarse, add the worst point of every 3 m block until within tol."""
    from scipy.spatial import Delaunay
    take = np.zeros(Z.shape, bool)
    take[0, :] = take[-1, :] = take[:, 0] = take[:, -1] = True       # the rim: every metre, so it meets the engine's facets
    r0 = np.random.default_rng(5)                                     # seeds off the grid, so even slopes show no pattern
    for j in range(1, NY - 2, seed):
        for i in range(1, NX - 2, seed):
            take[min(NY - 2, j + r0.integers(0, seed)), min(NX - 2, i + r0.integers(0, seed))] = True
    gy, gx = np.mgrid[0:NY, 0:NX]
    for it in range(14):
        P = np.argwhere(take)[:, ::-1].astype(float)                   # (i, j)
        P += np.random.default_rng(1).uniform(-1e-4, 1e-4, P.shape)     # no four points on one circle
        T = Delaunay(P)
        Q = np.stack([gx.ravel(), gy.ravel()], 1).astype(float)
        s = T.find_simplex(Q, tol=1e-3)
        V = Z[np.rint(P[:, 1]).astype(int), np.rint(P[:, 0]).astype(int)]
        b = np.einsum("nij,nj->ni", T.transform[s, :2], Q - T.transform[s, 2])
        w = np.c_[b, 1 - b.sum(1)]
        zi = (V[T.simplices[s]] * w).sum(1)
        err = np.where(s >= 0, np.abs(zi - Z.ravel()), 0).reshape(Z.shape)
        bad = err > tol
        if not bad.any():
            break
        worst = {}
        for j, i in np.argwhere(bad):
            k = (j // 3, i // 3)
            if k not in worst or err[j, i] > err[worst[k]]:
                worst[k] = (j, i)
        for p in worst.values():
            take[p] = True
    ij = np.argwhere(take)[:, ::-1]
    P = ij.astype(float) + np.random.default_rng(1).uniform(-1e-4, 1e-4, ij.shape)
    tri = Delaunay(P).simplices
    a, b, c = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    tri = tri[np.abs(area) > 0.01]
    area = area[np.abs(area) > 0.01]
    tri[area < 0] = tri[area < 0][:, ::-1]                             # anticlockwise seen from above
    return ij, tri, float(err.max()), float(np.percentile(err, 99))


def _split(V, tri, long=4.2, rough=0.14):
    """A wall 40 m high covers a few metres of map: split its long edges and push the new points in and out."""
    V, tri = list(map(np.array, V)), [list(map(int, t)) for t in tri]
    r = np.random.default_rng(17)
    for _ in range(4):
        edges = {}
        for n, t in enumerate(tri):
            for k in range(3):
                edges.setdefault((min(t[k], t[k - 2]), max(t[k], t[k - 2])), []).append(n)
        order = sorted(((float(np.linalg.norm(V[a] - V[b])), a, b) for a, b in edges), reverse=True)
        done = set()
        for L, a, b in order:
            if L < long:
                break
            fs = edges[(a, b)]
            if len(fs) != 2 or done.intersection(fs):
                continue
            done.update(fs)
            m = (V[a] + V[b]) / 2
            nz = sum(np.cross(V[tri[f][1]] - V[tri[f][0]], V[tri[f][2]] - V[tri[f][0]]) for f in fs)
            nz = nz / max(np.linalg.norm(nz), 1e-9)
            m = m + np.array([nz[0], nz[1], 0.0]) * r.uniform(-rough, rough) * min(L, 9.0)
            V.append(m)
            v = len(V) - 1
            for f in fs:
                t = tri[f]
                k = next(k for k in range(3) if {t[k], t[(k + 1) % 3]} == {a, b})
                p0, p1, p2 = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
                tri[f] = [p0, v, p2]
                tri.append([v, p1, p2])
    return np.array(V), np.array(tri)


def prepare_data():
    import prep_survey as ps
    from scipy.interpolate import RegularGridInterpolator
    from scipy.ndimage import uniform_filter, minimum_filter
    big = ps.dem()
    T = json.load(open(os.path.join(H_, "map", "terrain.json")))
    I = RegularGridInterpolator((5267000.5 + np.arange(4000), 630000.5 + np.arange(4000)), big[::-1])
    X, Y = np.meshgrid(np.arange(X0, X1 + 1.0), np.arange(Y0, Y1 + 1.0))
    e, n = ps.fwd(X, Y)
    raw = I(np.stack([n.ravel(), e.ravel()], 1)).reshape(X.shape) - T["pin_m"]
    assert np.isfinite(raw).all()

    # the engine's own 5 m facets (untouched by ridge.py on this patch), for the rim
    g = T["fine"]
    G = np.array(g["z"], float).reshape(g["ny"], g["nx"])

    def e5(x, y):
        fx, fy = (x - g["x0"]) / g["step"], (y - g["y0"]) / g["step"]
        i, j = min(int(fx), g["nx"] - 2), min(int(fy), g["ny"] - 2)
        a, b = fx - i, fy - j
        if a >= b:
            return G[j, i] + a * (G[j, i + 1] - G[j, i]) + b * (G[j + 1, i + 1] - G[j, i + 1])
        return G[j, i] + b * (G[j + 1, i] - G[j, i]) + a * (G[j + 1, i + 1] - G[j + 1, i])
    E5 = np.array([[e5(x, y) for x in X[0]] for y in Y[:, 0]])

    Z = raw.copy()
    # ---- paths benched into the slope
    paths = _paths(raw)
    dpath = np.full(X.shape, 1e9)
    for p, z, hw in paths:
        d, s = _line_dist(p, X, Y)
        arc = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(p, p[1:])])])
        zz = np.interp(s, arc, z)
        w = np.clip(1 - (d - hw - 0.4) / 1.2, 0, 1)
        Z = Z * (1 - w) + (zz - 0.12) * w
        dpath = np.minimum(dpath, d - hw)
    # ---- the stream: along the lowest line, its water never running uphill
    th = _thalweg(raw)
    sx, sy = _smooth(np.array([p[0] for p in th], float), 5), _smooth(np.array([p[1] for p in th], float), 5)
    sz = np.array([_bil(raw, *p) for p in th])
    level = np.minimum.accumulate(sz + 0.3)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(sx), np.diff(sy)))])
    line = list(zip(sx, sy))
    ds, ss = _line_dist(line, X, Y)
    lv = np.interp(ss, s, level)
    k = ds < 2.6
    Z[k] = np.minimum(Z, lv - 0.35 + np.clip(ds - 1.2, 0, None) * 0.6)[k]
    pool = _in_poly(POOL, X, Y)
    Z[pool] = np.minimum(Z, POOL_Z - 1.2)[pool]
    # ---- the rim meets the engine's facets (6 m)
    rim = np.minimum.reduce([X - X0, X1 - X, Y - Y0, Y1 - Y])
    w = np.clip(rim / 6.0, 0, 1)
    w = w * w * (3 - 2 * w)
    Z = E5 * (1 - w) + Z * w
    gy, gx = np.gradient(Z)
    slope = np.hypot(gx, gy)
    # ---- crags: the survey rounds off what the rock really does
    amp = np.clip((slope - 1.0) / 1.2, 0, 1) * w * (dpath > 1.0) * (ds > 2.0)
    Zc = Z + amp * (0.8 * _noise(X.shape, 6, 31) + 0.5 * _noise(X.shape, 2.6, 32))

    tol_near = np.hypot(X + 18, Y + 275) < 75
    ij, tri, emax, e99 = _tin(np.where(tol_near, Zc, Zc), 0.55)
    V = np.stack([ij[:, 0] + X0, ij[:, 1] + Y0, Zc[ij[:, 1], ij[:, 0]]], 1).astype(float)
    on_rim = (ij[:, 0] == 0) | (ij[:, 0] == NX - 1) | (ij[:, 1] == 0) | (ij[:, 1] == NY - 1)
    # steep vertices slide a little, so the facets lose the grid's look
    r = np.random.default_rng(7)
    k = np.clip((slope[ij[:, 1], ij[:, 0]] - 0.9) / 0.8, 0, 1) * ~on_rim * (dpath[ij[:, 1], ij[:, 0]] > 1.0)
    V[:, 0] += r.uniform(-.35, .35, len(V)) * k
    V[:, 1] += r.uniform(-.35, .35, len(V)) * k

    # ---- beds and ledges: a height field makes a cliff into smooth ribs; limestone steps in and out as it rises
    fy, fx = np.gradient(uniform_filter(Z, 7))
    i_, j_ = ij[:, 0], ij[:, 1]
    g_ = np.maximum(np.hypot(fx[j_, i_], fy[j_, i_]), 1e-6)
    lat = _noise((400, 400), 1, 61)
    along = (V[:, 0] * 0.8 + V[:, 1] * 0.6) / 11.0
    up = (V[:, 2] + 0.35 * V[:, 0] + 120.0) / 3.2                   # the beds dip
    a0, b0 = np.floor(up).astype(int) % 399, np.floor(along).astype(int) % 399
    u, v_ = up % 1.0, along % 1.0
    u = np.clip((u - 0.35) / 0.3, 0, 1)                             # sharp steps between beds
    q = (lat[a0, b0] * (1 - v_) + lat[a0, b0 + 1] * v_) * (1 - u) + (lat[a0 + 1, b0] * (1 - v_) + lat[a0 + 1, b0 + 1] * v_) * u
    k = np.clip((slope[j_, i_] - 1.1) / 1.0, 0, 1) * ~on_rim * (dpath[j_, i_] > 1.5) * (ds[j_, i_] > 2.5) * w[j_, i_]
    V[:, 0] -= fx[j_, i_] / g_ * q * 1.3 * k
    V[:, 1] -= fy[j_, i_] / g_ * q * 1.3 * k

    V, tri = _split(V, tri)

    # ---- what each face is
    n1, n2 = _noise(X.shape, 9, 41), _noise(X.shape, 3.5, 42)
    sm = uniform_filter(slope, 5) + 0.30 * n1 + 0.14 * n2
    high = minimum_filter(-uniform_filter(slope, 3), 9) * -1          # a cliff within 4 m
    C = V[tri].mean(1)
    a, b, c = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
    nz = np.cross(b - a, c - a)
    nz = nz[:, 2] / np.maximum(np.linalg.norm(nz, axis=1), 1e-9)
    mats = np.zeros(len(tri), np.int8)
    for t in range(len(tri)):
        i, j = int(round(C[t, 0] - X0)), int(round(C[t, 1] - Y0))
        i, j = min(max(i, 0), NX - 1), min(max(j, 0), NY - 1)
        face = math.tan(math.acos(min(1.0, max(nz[t], 1e-3))))
        steep = 0.5 * sm[j, i] + 0.5 * min(face, 3.0)
        flat_bed = C[t, 2] < lv[j, i] + 1.0
        tuft = n2[j, i] > 0.42 and nz[t] > 0.25 and math.hypot(C[t, 0] + 16, C[t, 1] + 280) > 14
        if dpath[j, i] < 0.15:
            m = "track"
        elif ds[j, i] < 3.2 and flat_bed and steep < 1.1 or pool[j, i]:
            m = "gorge_bed"
        elif steep > 1.35 and not tuft:
            m = "rock_o" if n1[j, i] > 0.55 else "rock_d" if n2[j, i] < -0.2 or C[t, 2] < lv[j, i] + 3 else "rock"
        elif ds[j, i] < 9 and C[t, 2] < lv[j, i] + 2.5 and steep < 0.8:
            m = "gorge_scree"
        elif steep > 1.0:
            m = "moss" if n2[j, i] > -0.3 else "floor"
        elif high[j, i] > 1.7 and steep > 0.65 and n2[j, i] > 0.15:
            m = "gorge_scree"
        else:
            m = "floor_l" if n1[j, i] > 0.25 else "floor"
        mats[t] = CLASSES.index(m)

    # ---- boulders: in and beside the stream, and fallen at the cliffs' feet
    rng = random.Random(1887)
    rocks = []
    fall_a = next(i for i, p in enumerate(line) if p[1] > -313.5 and i > 20)          # the lip
    fall_b = next(i for i, p in enumerate(line) if i > fall_a and level[i] < POOL_Z + 0.4)
    for i in range(2, len(line) - 1):
        if fall_a - 2 <= i <= fall_b or math.hypot(line[i][0] + 12, line[i][1] + 275) < 10:
            continue
        for _ in range(rng.choice((0, 1, 1, 2, 3))):
            side = rng.choice((-1, 1)) * rng.uniform(0.6, 4.2)
            ax, ay = line[min(i + 1, len(line) - 1)][0] - line[i - 1][0], line[min(i + 1, len(line) - 1)][1] - line[i - 1][1]
            q = math.hypot(ax, ay) or 1.0
            x, y = line[i][0] - ay / q * side + rng.uniform(-.6, .6), line[i][1] + ax / q * side + rng.uniform(-.6, .6)
            r_ = rng.uniform(.25, .8) if rng.random() < .9 else rng.uniform(1.0, 1.9)
            if inside(x, y, 2) and _bil(Z, x, y) < level[i] + 1.2:
                rocks.append((x, y, _bil(Z, x, y) + r_ * .15, r_))
    for x, y in POOL:
        rocks.append((x + rng.uniform(-.6, .6), y + rng.uniform(-.6, .6), POOL_Z - .1, rng.uniform(.5, 1.3)))
    scree = [t for t in range(len(tri)) if CLASSES[mats[t]] == "gorge_scree"]
    for t in rng.sample(scree, min(420, len(scree))):
        r_ = rng.uniform(.2, .9)
        rocks.append((C[t, 0], C[t, 1], C[t, 2] + r_ * .1, r_))

    # ---- trees: every wooded ledge and slope, off the stream, the paths, the fall and the bridge
    trees = []
    bx0, by0, bx1, by1 = -42.35, -281.95, -8.47, -290.75
    bl = math.hypot(bx1 - bx0, by1 - by0)
    tx, ty = (bx1 - bx0) / bl, (by1 - by0) / bl
    mx, my = (bx0 + bx1) / 2, (by0 + by1) / 2
    mapped = json.load(open(os.path.join(H_, "map", "osm.json")))
    step = 4.6
    for j in range(int((Y1 - Y0) / step)):
        for i in range(int((X1 - X0) / step)):
            for _ in range(5):
                x, y = X0 + (i + rng.random()) * step, Y0 + (j + rng.random()) * step
                if not inside(x, y, 0.5):
                    continue
                a, b = int(round(x - X0)), int(round(y - Y0))
                sl = slope[b, a]
                if ds[b, a] < 6.0 or dpath[b, a] < 1.8 or sl > 2.0 or (sl > 1.4 and rng.random() < .65) or pool[b, a]:
                    continue
                if math.hypot(x + 14, y + 272) < 27:                          # spray and bare rock round the pool
                    continue
                if _bil(Z, x, y) < lv[b, a] + 1.6 and ds[b, a] < 9:           # the stream's gravel
                    continue
                kind = 4 if rng.random() < .62 else 2 if rng.random() < .75 else 1
                sc = rng.uniform(.8, 1.45) if sl < 1.0 else rng.uniform(.35, .8)
                if kind == 1:                                                 # the beeches are wide: keep them small
                    sc *= .7
                if ds[b, a] < 16:                                             # small growth on the gorge floor
                    sc *= .6
                z = _bil(Z, x, y) - 0.3 - sl * 0.35
                u, v = (x - mx) * tx + (y - my) * ty, -(x - mx) * ty + (y - my) * tx      # along and across the bridge
                room = 99.0
                if abs(u) < 21 and abs(v) < 8:
                    room = 25.3 - 5.5 - z
                elif 0 < v < 150 and abs(u + v * 0.06) < 16 + v * 0.36:       # the view from the deck to the castle
                    room = 25.3 + 0.6 - v * 0.085 - z
                elif -30 < v <= 0 and abs(u) < 18:                             # and back up the gorge
                    room = 25.3 - 3 - z
                if sc * 15.6 > room:
                    if room < 6.5:
                        continue
                    sc = room / 15.6
                trees.append((x, y, z, sc, kind, rng.uniform(0, 6.283)))
                break
    # ---- arrays for Blender
    P = np.array([(x, y, lv_) for (x, y), lv_ in zip(line, level)])
    off = np.cumsum([0] + [len(p) for p, _, _ in paths])
    np.savez_compressed(NPZ, v=V.astype(np.float32), t=tri.astype(np.int32), m=mats, z=Z.astype(np.float32),
                        stream=P.astype(np.float32), fall=np.array([fall_a, fall_b]), rocks=np.array(rocks, np.float32),
                        trees=np.array(trees, np.float32),
                        path=np.array([(x, y, z) for p, zz, _ in paths for (x, y), z in zip(p, zz)], np.float32), path_off=off,
                        path_hw=np.array([hw for _, _, hw in paths], np.float32))
    print("gorge: %d vertices, %d triangles (99%% of survey points within %.2f m, worst %.2f m), %d boulders, %d trees, %d paths"
          % (len(V), len(tri), e99, emax, len(rocks), len(trees), len(paths)))
    print("stream %.0f m, fall from %.1f m at (%.0f, %.0f) to the pool at %.1f m" % (
        s[-1], level[fall_a], line[fall_a][0], line[fall_a][1], POOL_Z))


# ------------------------------------------------------------------ Blender
S_ = {}


def data():
    if not S_:
        d = np.load(NPZ)
        S_.update({k: d[k] for k in d.files})
    return S_


def install():
    """Call in landmark.py after ridge.install() and after its `city.Map.__init__ = _map_init` line."""
    import pf_core as pf
    import pf_city as city
    D = data()
    Z = D["z"].astype(float)
    g = pf.TERRAIN["fine"]
    n0x, n0y = int(round((X0 - g["x0"]) / g["step"])), int(round((Y0 - g["y0"]) / g["step"]))
    st = int(g["step"])
    from itertools import product
    low = Z.copy()
    for _ in range(st):
        low = np.minimum.reduce([low] + [np.pad(low, 1, mode="edge")[1 + a:NY + 1 + a, 1 + b:NX + 1 + b] for a, b in product((-1, 0, 1), repeat=2)])
    nodes = {}
    for j in range(st, NY - 1, st):
        for i in range(st, NX - 1, st):
            k = (n0y + j // st, n0x + i // st)
            g["z"][k] = Z[j, i]
            nodes[k] = (Z[j, i], low[j, i] - 2.0)
    before_z = pf.SITE_Z
    pf.SITE_Z = lambda x, y: _bil(Z, x, y) if inside(x, y) else (before_z(x, y) if before_z else pf.gz(x, y))
    dry = pf.terrain_dry

    def terrain_dry(in_water):
        dry(in_water)
        g_ = pf.TERRAIN["fine"]
        for k, (top, bed) in nodes.items():
            g_["dry"][k], g_["bed"][k] = top, bed
    pf.terrain_dry = terrain_dry

    before = city.Map.__init__

    def map_init(self, path):
        """The map without the paths, stream and pool that are drawn here."""
        d = json.load(open(path))

        def cut(items, keep):
            out = []
            for r in items:
                run = []
                for p in _dense([tuple(q) for q in r["p"]], 2.0):
                    if inside(*p, 0.5):
                        if len(run) > 1:
                            out.append(dict(r, p=[list(q) for q in run]))
                        run = []
                    else:
                        run.append(p)
                if len(run) > 1:
                    out.append(dict(r, p=[list(q) for q in run]))
            return out
        hit = lambda r: any(inside(*p) for p in _dense([tuple(q) for q in r["p"]], 2.0))
        for part in (d, d.get("far") or {}):             # the far ring repeats the stream and the pool
            for key in ("roads", "waterways"):
                part[key] = [q for r in part.get(key) or [] for q in (cut([r], True) if hit(r) else [r])]
            part["water"] = [w for w in part.get("water") or [] if not all(inside(*p) for p in w["p"])]
        tmp = os.path.join(pf.PROJECT, "data", "gorge_map.json")
        json.dump(d, open(tmp, "w"), separators=(",", ":"))
        before(self, tmp)
    city.Map.__init__ = map_init


def _materials():
    import pf_core as pf
    import kit
    import ridge
    ridge.materials()
    kit.material("gorge_rock", (138, 137, 128), 0.93, name="nsw_gorge_rock")
    kit.material("gorge_rock_d", (100, 101, 94), 0.85, name="nsw_gorge_rock_damp")
    kit.material("gorge_rock_o", (156, 142, 116), 0.93, name="nsw_gorge_rock_ochre")
    for key, m in (("gorge_cliff", lambda: pf.rock_mat("nsw_gorge_cliff", (0.47, 0.45, 0.395), (0.17, 0.172, 0.158), moss=(0.075, 0.105, 0.030), moss_at=(0.44, 0.68))),
                   ("gorge_scree", lambda: pf.rock_mat("nsw_gorge_scree", (0.34, 0.31, 0.25), (0.16, 0.15, 0.125), strata=0.0, stains=0.1, scale=0.4))):
        if key not in kit.MATS:                          # rock whose moss, stains and beds come from the surface itself, not from a colour per triangle
            kit.MATS[key] = len(kit.ORDER)
            kit.ORDER.append(m())
    kit.material("gorge_bed", (152, 146, 130), 0.9, name="nsw_gorge_gravel")
    kit.material("gorge_boulder", (156, 153, 143), 0.92, name="nsw_gorge_boulder")
    kit.material("gorge_wet", (92, 94, 86), 0.6, name="nsw_gorge_boulder_wet")
    # no "water" or "pool" in these names: the page's lake shader is for one level surface, these run downhill
    kit.material("gorge_run", (68, 106, 98), 0.12, name="nsw_gorge_stream")
    kit.material("gorge_deep", (40, 86, 74), 0.08, name="nsw_gorge_plunge")
    kit.material("gorge_foam", (226, 234, 232), 0.55, name="nsw_gorge_foam")


def _mesh(D):
    import kit
    b = kit.B("Poellat gorge")
    bm = b.bm
    V = [bm.verts.new((float(x), float(y), float(z))) for x, y, z in D["v"]]
    cliff = ("rock", "rock_d", "rock_o", "moss", "floor", "floor_l")
    ids = [kit.MATS["gorge_cliff" if c in cliff else c] for c in CLASSES]
    for (i, j, k), m in zip(D["t"].tolist(), D["m"].tolist()):
        f = bm.faces.new((V[i], V[j], V[k]))
        f.normal_update()
        f.material_index = ids[m] if f.normal.z > 0.6 else kit.MATS["gorge_cliff"]      # no path or gravel on a steep face
        f.smooth = True
    # a skirt under the rim
    x, y = D["v"][:, 0], D["v"][:, 1]
    edge = [i for i in range(len(V)) if x[i] < X0 + .01 or x[i] > X1 - .01 or y[i] < Y0 + .01 or y[i] > Y1 - .01]

    def along(i):
        if y[i] < Y0 + .01:
            return x[i] - X0
        if x[i] > X1 - .01:
            return 1000 + y[i] - Y0
        if y[i] > Y1 - .01:
            return 2000 + X1 - x[i]
        return 3000 + Y1 - y[i]
    edge.sort(key=along)
    low = [bm.verts.new((V[i].co.x, V[i].co.y, V[i].co.z - 3.0)) for i in edge]
    for k in range(len(edge)):
        o = (k + 1) % len(edge)
        bm.faces.new((low[k], low[o], V[edge[o]], V[edge[k]])).material_index = kit.MATS["floor"]
    o = b.done()
    o["pf_ground"] = 1
    return o


def _boulders(D):
    import kit
    import bmesh
    b = kit.B("Poellat gorge boulders")
    proto = bmesh.new()
    bmesh.ops.create_icosphere(proto, subdivisions=1, radius=1.0)
    pv = [v.co.copy() for v in proto.verts]
    pf_ = [[v.index for v in f.verts] for f in proto.faces]
    proto.free()
    rng = random.Random(7)
    P = D["stream"]
    for x, y, z, r in D["rocks"].tolist():
        d = np.hypot(P[:, 0] - x, P[:, 1] - y)
        i = int(d.argmin())
        m = kit.MATS["gorge_wet" if d[i] < 2.0 and z < P[i, 2] + .3 else "gorge_boulder"]
        a, sq = rng.uniform(0, 6.28), rng.uniform(.5, .8)
        c, s = math.cos(a), math.sin(a)
        vs = []
        for v in pv:
            k = r * rng.uniform(.75, 1.25)
            vs.append(b.bm.verts.new((x + (v.x * c - v.y * s) * k * 1.2, y + (v.x * s + v.y * c) * k * .9, z + v.z * k * sq)))
        for f in pf_:
            b.bm.faces.new([vs[i] for i in f]).material_index = m
    o = b.done()
    o["pf_ground"] = 1
    return o


def _stream(D):
    """Water along the stream's course: green where it runs, white where it tumbles; the plunge pool; white water on the
    fall's ledges when the engine has no moving fall."""
    import pf_core as pf
    import kit
    P = D["stream"].astype(float)
    a, z_ = int(D["fall"][0]), int(D["fall"][1])
    Z = D["z"].astype(float)
    b = kit.B("Poellat stream")
    rng = random.Random(3)
    n = len(P)
    L, R = [], []
    for i in range(n):
        q0, q1 = P[max(0, i - 2)], P[min(n - 1, i + 2)]
        dx, dy = q1[0] - q0[0], q1[1] - q0[1]
        q = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / q, dx / q
        hw = 1.3 + 0.5 * math.sin(i * 0.23) + 0.3 * math.sin(i * 0.71)
        L.append((P[i][0] + nx * hw, P[i][1] + ny * hw, P[i][2]))
        R.append((P[i][0] - nx * hw, P[i][1] - ny * hw, P[i][2]))
    for i in range(n - 1):
        if a <= i < z_:
            continue
        drop = P[i][2] - P[i + 1][2]
        m = "gorge_foam" if drop > 0.45 else "gorge_run"
        mid0 = tuple((L[i][k] + R[i][k]) / 2 + (0.12 if k == 2 else 0) for k in range(3))
        mid1 = tuple((L[i + 1][k] + R[i + 1][k]) / 2 + (0.12 if k == 2 else 0) for k in range(3))
        b.f([R[i], R[i + 1], mid1, mid0], m)
        b.f([mid0, mid1, L[i + 1], L[i]], "gorge_run")
        for e0, e1 in ((R[i + 1], R[i]), (L[i], L[i + 1])):    # banks of the ribbon, so no edge hangs in the air
            b.f([e0, e1, (e1[0], e1[1], e1[2] - .9), (e0[0], e0[1], e0[2] - .9)], "gorge_run")
        if drop > 0.12:                                   # a ragged streak of white down the middle of each rapid
            u, w_ = rng.uniform(-.6, .6), rng.uniform(.2, .7)
            q = [tuple(L[k][j] * (.5 + s_ / 2) + R[k][j] * (.5 - s_ / 2) + (.15 if j == 2 else 0) for j in range(3)) for k, s_ in ((i, u - w_ / 2), (i + 1, u - w_ / 3), (i + 1, u + w_ / 3), (i, u + w_ / 2))]
            b.f(q, "gorge_foam")
    # the plunge pool, rings of its mapped outline, foam where the fall strikes
    cx, cy = sum(p[0] for p in POOL) / len(POOL), sum(p[1] for p in POOL) / len(POOL)
    hit = P[z_]
    def edge(p, k):                                  # the outline, drawn in where the rock below would leave a lip in the air
        while k > 0.4 and _bil(Z, cx + (p[0] - cx) * k, cy + (p[1] - cy) * k) < POOL_Z - 1.6:
            k -= 0.08
        return (cx + (p[0] - cx) * k, cy + (p[1] - cy) * k, POOL_Z + rng.uniform(-.03, .03))
    rim_ = [edge(p, 1.1) for p in _dense(POOL + POOL[:1], 1.6)[:-1]]
    ring = [rim_] + [[(cx + (p[0] - cx) * k, cy + (p[1] - cy) * k, p[2]) for p in rim_] for k in (0.72, 0.45, 0.2)]
    m_ = len(ring[0])
    mat = lambda q: "gorge_foam" if math.hypot(q[0] - hit[0], q[1] - hit[1]) < 3.4 + rng.uniform(-1.2, 1.2) else "gorge_deep"
    for i in range(m_):                              # the outline carried down to the pool's bed
        p, q = rim_[i], rim_[(i + 1) % m_]
        b.f([q, p, (p[0], p[1], POOL_Z - 1.5), (q[0], q[1], POOL_Z - 1.5)], "gorge_deep")
    for r0, r1 in zip(ring, ring[1:]):
        for i in range(m_):
            j = (i + 1) % m_
            b.f([r0[i], r0[j], r1[j], r1[i]], mat(r1[i]))
    for i in range(m_):
        b.f([ring[-1][i], ring[-1][(i + 1) % m_], (cx, cy, POOL_Z)], mat(ring[-1][i]))
    # the fall: from the lip over the survey's ledges into the pool
    pts, w = [], []
    last = None
    for i in range(a, z_ + 1):
        x, y, z = P[i]
        p = (float(x), float(y), float(z) + 0.35)
        if last is None or math.dist(last, p) > 2.2 or i == z_:
            pts.append(p)
            w.append(2.0 + 3.6 * ((i - a) / max(1, z_ - a)) ** 1.5)
            last = p
    pts[-1] = (pts[-1][0], pts[-1][1], POOL_Z + 0.1)
    o = b.done()
    o["pf_fx"] = o["pf_ground"] = 1                  # water lies in its bed
    if hasattr(pf, "fall"):
        pf.fall(pts, w, name="Poellat fall")
    else:
        f = kit.B("Poellat fall")
        S = []
        for i, p in enumerate(pts):
            q0, q1 = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
            dx, dy = q1[0] - q0[0], q1[1] - q0[1]
            q = math.hypot(dx, dy) or 1.0
            S.append((-dy / q, dx / q))
        for k, (lift, wk) in enumerate(((0.0, 1.0), (0.25, 0.45))):
            for i in range(len(pts) - 1):
                q = []
                for j, sg in ((i, -1), (i + 1, -1), (i + 1, 1), (i, 1)):
                    h = w[j] / 2 * wk * sg * rng.uniform(.85, 1.15)
                    q.append((pts[j][0] + S[j][0] * h, pts[j][1] + S[j][1] * h, pts[j][2] + lift))
                f.f(q, "gorge_foam")
        f.done()["pf_fx"] = 1
    return pts


def _way(b, q, hw):
    import ridge
    if len(q) > 3:
        ridge.ribbon(b, [(x, y) for x, y, _ in q], None, [z for _, _, z in q], hw, "track", lift=.02)


def _ways(D):
    import kit
    if not len(D["path_hw"]):
        return
    b = kit.B("Poellat gorge paths")
    off = D["path_off"]
    for k, hw in enumerate(D["path_hw"].tolist()):
        q = D["path"][off[k]:off[k + 1]].astype(float)
        run = []
        for i in range(len(q)):                          # the mapped line crosses the cliff in places: a path stops where it would be a wall
            if i and abs(q[i][2] - q[i - 1][2]) > 0.8 * max(.1, math.hypot(*(q[i][:2] - q[i - 1][:2]))):
                _way(b, run, hw)
                run = []
            run.append(q[i].tolist())
        _way(b, run, hw)
    b.done()["pf_ground"] = 1


def build(mp=None):
    """Call in neighbours.py after marienbruecke.build(mp)."""
    import pf_core as pf
    D = data()
    _materials()
    o = _mesh(D)
    _boulders(D)
    pts = _stream(D)
    _ways(D)
    if mp is not None:
        old = list(getattr(mp, "extra_trees", None) or [])
        keep = [t for t in old if not inside(t[0], t[1])]
        # pf_city.finish adds the engine's ground to a planted tree's z: give it what is left over from mine
        new = [(x, y, z - pf.gz(x, y), s, int(k), r) for x, y, z, s, k, r in D["trees"].tolist()]
        mp.extra_trees = keep + new
        pf.log("gorge: %d faces; %d trees on its ledges (%d from the forest pass replaced); fall of %.0f m into the pool, %.0f m under the deck"
               % (len(o.data.polygons), len(new), len(old) - len(keep), pts[0][2] - pts[-1][2], 25.3 - POOL_Z))
    return [o]


def preview():
    """For preview.py: the gorge with Marienbruecke over it and the castle on its rock."""
    import castle
    import ridge
    import marienbruecke
    ridge.prepare()
    castle.build_all()
    ridge.build_all()
    marienbruecke.build()
    build()


if __name__ == "__main__":
    prepare_data()
