"""The rock Neuschwanstein stands on: a 1 m surface from the Bavarian laser survey (DGM1) for the ridge, the cliffs and the
gorge, with the two courts, the gate terrace on its bastion, the ramp, the stairs and the walls laid on it by hand.

Numbers: levels and edges are read off the survey (upper court 0.0, lower court -7.2, gate terrace -8 to -11, bastion foot
-20 to -23); wall shapes, buttresses, lawn and stairs off refs/cc_02 (drone, August 2025). RESEARCH.md lists which is which.

How it sits in the engine's ground: the engine's 5 m ground mesh is pushed below this patch (only its drawn bed; the field that
trees and people stand on keeps the real level), and the patch's own rim meets the 5 m facets exactly."""
import collections, json, math, os, random
import numpy as np
import bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import pf_core as pf
import pf_city as city
from kit import *

X0, X1, Y0, Y1 = -115, 85, -90, 50              # the patch, on the engine grid's 5 m lines
RECT = (X0, Y0, X1, Y1)
W, H = X1 - X0 + 1, Y1 - Y0 + 1
XS, YS = np.arange(X0, X1 + 1.0), np.arange(Y0, Y1 + 1.0)
GX, GY = np.meshgrid(XS, YS)
LOW = -7.22                                     # lower court

# ---- outlines (x, y): survey edges
UPPER = [(-24, -12), (-21, -18.5), (-14, -19), (-6, -17), (4, -14.5), (9, -17), (10.2, -17.6), (14, -15.3), (20, -14.6), (24, -16.3), (29, -17.3),
         (31.6, -15.2), (30.2, -12.3), (28.0, -7.0), (25.8, -1.95), (27.8, -1.05), (28.3, 1.0), (28.5, 4.0), (28.9, 8.0), (27.4, 10.9), (23.9, 13.4), (22.4, 15.4),
         (18, 14.8), (2, 8.4), (-14, 2.0), (-21, -1.0)]
LOWER = [(33.2, -9.3), (38, -8.9), (41.0, -7.4), (43.2, -9.7), (46, -10.0), (49, -9.0), (52.3, -7.6), (55.1, -5.5), (56.5, -2.0), (57, 2), (50, 12), (42, 24), (27, 20.5), (22.5, 17.5),
         (22.8, 16.4), (24.4, 14.0), (28.0, 11.3), (29.5, 8.0), (29.1, 4), (29.0, 1), (29.4, -1.0), (31.0, -4.6), (32.8, -8.0)]
BASTION = [(54.6, 13.6), (57.6, 15.2), (59.6, 17.2), (61.2, 19.4), (62.6, 21.9), (63.3, 24.4), (63.5, 27.0), (63.0, 29.6), (62.1, 32.0), (61.0, 34.4), (59.7, 36.8), (58.0, 39.2),
           (55.9, 41.0), (53.5, 42.4), (50.8, 43.4), (48.0, 43.7), (45.1, 43.6), (42.1, 43.2), (39.0, 42.7), (36.0, 42.2), (30.0, 41.4), (24.0, 40.7), (16.0, 40.1), (8.5, 40.7)]
RAMP = [(51.6, 19.3), (55.0, 20.4), (57.4, 21.7), (59.2, 24.2), (59.9, 27.0), (59.5, 30.0), (58.2, 33.0), (56.5, 35.9), (54.2, 38.2), (51.2, 39.7), (48.0, 40.3), (44.8, 40.1), (41.0, 39.6),
        (36.0, 38.9), (30.0, 38.0), (24.0, 37.3), (16.0, 36.7), (8.0, 37.2), (3.0, 39.2), (0.2, 42.6), (-1.2, 47.0), (-1.8, 51.0)]
TRACK = [(10.0, 36.8), (3.0, 35.0), (-3.0, 31.8), (-10.0, 28.0), (-16.0, 24.4), (-29.0, 17.3), (-33.0, 14.3), (-45.0, 6.4), (-58.0, -2.0), (-74.0, -10.4), (-90.0, -18.4), (-99.0, -27.0), (-102.0, -31.0),
         (-104.0, -37.0), (-102.0, -47.0), (-101.0, -57.0), (-103.0, -72.0), (-105.6, -91.0)]
GORGE_PATH = [(27.0, -83.0), (57.0, -70.5), (70.0, -72.0), (86.0, -73.2)]
STAIRS = [((26.815, -1.535, 0.0), (29.0, -6.5, -1.75)), ((29.75, -8.2, -1.75), (31.3, -11.7, -3.4)), ((33.6, -12.6, -3.4), (37.0, -11.0, -5.3)), ((38.2, -10.4, -5.3), (42.2, -8.6, LOW))]
RF = frame((-15.3, 1.2), 21.9)                  # the Knights' House front: the great stair runs along it
STAIR_TOP = 5.3                                 # the Palas portal's sill
S_ = {}


def inside_mask(poly):
    """Which patch nodes lie inside a polygon."""
    m = np.zeros(GX.shape, bool)
    n = len(poly)
    for i in range(n):
        (xa, ya), (xb, yb) = poly[i - 1][:2], poly[i][:2]
        if ya == yb:
            continue
        c = (GY < ya) != (GY < yb)
        m ^= c & (GX < (xb - xa) * (GY - ya) / (yb - ya) + xa)
    return m


def line_dist(line, X=None, Y=None):
    """Distance from every node to a polyline, and the arc length of the nearest point."""
    X, Y = (GX, GY) if X is None else (X, Y)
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


def noise(cell, seed, shape=None):
    """Smooth value noise on the 1 m grid, -1 to 1, features about `cell` metres across."""
    h, w = shape or GX.shape
    r = np.random.default_rng(seed)
    q = r.uniform(-1, 1, (int(h / cell) + 3, int(w / cell) + 3))
    y, x = np.mgrid[0:h, 0:w] / float(cell)
    i, j = y.astype(int), x.astype(int)
    f, g = y - i, x - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    return (q[i, j] * (1 - g) + q[i, j + 1] * g) * (1 - f) + (q[i + 1, j] * (1 - g) + q[i + 1, j + 1] * g) * f


def bil(Z, x, y):
    fx, fy = min(max(x - X0, 0), W - 1.001), min(max(y - Y0, 0), H - 1.001)
    i, j = int(fx), int(fy)
    u, v = fx - i, fy - j
    return float((1 - v) * ((1 - u) * Z[j, i] + u * Z[j, i + 1]) + v * ((1 - u) * Z[j + 1, i] + u * Z[j + 1, i + 1]))


def dense(line, step=1.0):
    out = [line[0]]
    for a, b in zip(line, line[1:]):
        n = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out


def rounded(line, k=2):
    """Chaikin's corner cutting: a drawn curve from few points, ends kept."""
    for _ in range(k):
        q = [line[0]]
        for a, b in zip(line, line[1:]):
            q += [tuple(a[i] * .75 + b[i] * .25 for i in range(len(a))), tuple(a[i] * .25 + b[i] * .75 for i in range(len(a)))]
        line = q + [line[-1]]
    return line


def profile(line, Z, win=7):
    """The way's own height: the survey along its centre line, smoothed, one value per metre."""
    p = dense(rounded(line))
    z = np.array([bil(Z, x, y) for x, y in p])
    k = np.ones(win) / win
    z = np.convolve(np.pad(z, win // 2, mode="edge"), k, "valid")
    s = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(p, p[1:])])])
    return p, s, z


def prepare():
    """The patch heights (S_['z']), the hard levels on it, and the engine's own field brought into line."""
    if S_:
        return S_
    d = np.load(os.path.join(pf.PROJECT, "data", "dem1.npz"))
    j0, i0 = int(Y0 - d["y0"]), int(X0 - d["x0"])
    raw = d["z"][j0:j0 + H, i0:i0 + W].astype(float)
    Z = raw.copy()
    up, lo = inside_mask(UPPER), inside_mask(LOWER)
    ter = inside_mask(BASTION + [(8.5, 33), (22, 27.5), (44, 36), (50, 24), (50, 17)])
    rp, rs, rz = profile(RAMP, raw)
    rz[:4] = rz[4]
    tp, ts, tz = profile(TRACK, raw)
    gp, gs, gz = profile(GORGE_PATH, raw)
    dr, sr = line_dist(rp)
    dt, st = line_dist(tp)
    dg, sg = line_dist(gp)
    zr, zt, zg = np.interp(sr, rs, rz), np.interp(st, ts, tz), np.interp(sg, gs, gz)
    # the drawn surface: 0.3 m under everything laid by hand
    Z[up] = -0.3
    Z[lo] = LOW - 0.3
    Z[ter] = np.minimum(raw, zr + 0.05)[ter]
    m = (dr < 3.4) & (GY < 50.5)
    Z[m] = zr[m] - 0.25
    for D_, z_, hw in ((dt, zt, 1.9), (dg, zg, 1.0)):
        w = np.clip(1 - (D_ - hw) / 2.0, 0, 1) * ~(m | up | lo | ter)
        Z = Z * (1 - w) + (z_ - 0.12) * w
    # nodes just inside a wall drop to the ground outside it, so no slope of earth shows through the wall's face
    db, _ = line_dist(BASTION[:20])
    foot = Z.copy()
    for _ in range(3):
        foot = np.minimum.reduce([foot] + [np.roll(np.roll(foot, a, 0), c, 1) for a in (-1, 0, 1) for c in (-1, 0, 1)])
    k = (db < 2.6) & (GX > 38) & (ter | (raw < zr - 1.2))
    Z[k] = np.minimum(Z, foot)[k]
    dw, _ = line_dist(UPPER[13:22])
    k = (dw < 2.6) & (GY > -2.5)                     # with the nodes between the two outlines, or the bank they hold shows through the wall
    Z[k] = LOW - 0.7
    ds, _ = line_dist(LOWER[2:9])
    k = lo & (ds < 1.3)
    Z[k] = np.minimum(Z, foot)[k]
    du, _ = line_dist(UPPER[6:12])
    k = up & (du < 1.3)
    Z[k] = np.minimum(Z, foot)[k]
    for a, b in STAIRS:                              # the ground under the stairs
        D_, s_ = line_dist([a[:2], b[:2]])
        L = math.dist(a[:2], b[:2])
        zz = a[2] + (b[2] - a[2]) * s_ / L - 1.0
        k = D_ < 2.4
        Z[k] = np.minimum(Z, zz)[k]
    # the rim meets the engine's 5 m facets
    g = pf.TERRAIN["fine"]
    E5 = np.array([[pf._sample(g, "z", float(x), float(y)) for x in XS] for y in YS])
    rim = np.minimum.reduce([GX - X0, X1 - GX, GY - Y0, Y1 - GY])
    w = np.clip(rim / 8.0, 0, 1)
    w = w * w * (3 - 2 * w)
    Z = E5 * (1 - w) + Z * w
    # crags: steep ground is broken up, more where it is steeper; level and hand-made ground stays as it is
    gy, gx = np.gradient(Z)
    sl = np.hypot(gx, gy)
    hard = up | lo | ter | (dr < 5) | (dt < 3.5) | (dg < 2)
    amp = np.clip((sl - 0.9) / 1.2, 0, 1) * w * ~hard
    Z = Z + amp * (0.9 * noise(5, 3) + 0.55 * noise(2.2, 4))
    S_.update(z=Z, raw=raw, up=up, lo=lo, ter=ter, slope=sl, hard=hard, ramp=(rp, rs, rz), track=(tp, ts, tz), path=(gp, gs, gz), dr=dr, dt=dt, dg=dg, zr=zr)
    pf.SITE_Z = lambda x, y: bil(Z, x, y)
    # ---- the engine's field: what trees and people stand on (5 m nodes, read bilinearly by the page)
    field = Z.copy()
    field[up] = 0.0
    field[lo] = LOW
    r = (dr < 3.4)
    field[r] = zr[r]
    near = lambda M, n: np.logical_or.reduce([np.roll(np.roll(M, a, 0), c, 1) for a in range(-n, n + 1) for c in range(-n, n + 1)])
    walk_ = [(up, np.zeros_like(Z)), (lo, np.full_like(Z, LOW)), (dr < 3.2, zr)]
    claimed = up | lo | (dr < 3.2)
    for M, v in walk_:                               # nodes just past a walked level carry that level, so walkers keep their feet on it
        k = near(M, 5) & ~claimed
        field[k] = v[k]
        claimed = claimed | k
    S_["field"] = field
    n0x, n0y = int(round((X0 - g["x0"]) / g["step"])), int(round((Y0 - g["y0"]) / g["step"]))
    st_ = int(g["step"])
    low = Z.copy()
    for _ in range(5):
        low = np.minimum.reduce([low] + [np.roll(np.roll(low, a, 0), c, 1) for a in (-1, 0, 1) for c in (-1, 0, 1)])
    bed = {}
    for j in range(0, H, st_):
        for i in range(0, W, st_):
            if 0 < i < W - 1 and 0 < j < H - 1:
                g["z"][n0y + j // st_, n0x + i // st_] = field[j, i]
                bed[(n0y + j // st_, n0x + i // st_)] = low[j, i] - 2.5
    S_["bed"] = bed
    return S_


def install():
    """Before the city is built: levels, and the engine's drawn ground pushed under the patch."""
    prepare()
    dry = pf.terrain_dry

    def terrain_dry(in_water):
        dry(in_water)
        g = pf.TERRAIN["fine"]
        for (j, i), v in S_["bed"].items():
            g["bed"][j, i] = v
    pf.terrain_dry = terrain_dry


# ------------------------------------------------------------------ the drawn surface
def materials():
    material("rock", (168, 164, 154), 0.95, glow=((1.0, 0.8, 0.54), 0.05), name="nsw_rock")
    material("rock_d", (138, 134, 124), 0.95, glow=((1.0, 0.8, 0.54), 0.03), name="nsw_rock_dark")
    material("rock_o", (180, 168, 146), 0.95, name="nsw_rock_ochre")
    material("moss", (86, 104, 58), 0.95, name="nsw_moss")
    material("floor", (74, 86, 46), 0.95, name="nsw_forest_floor")
    material("floor_l", (98, 116, 56), 0.95, name="nsw_slope_green")
    material("ramp", (186, 178, 168), 0.92, name="nsw_ramp")
    material("track", (176, 162, 138), 0.95, name="nsw_track")
    material("step", (222, 200, 158), 0.85, name="nsw_step", glow=((1.0, 0.8, 0.54), 0.12))
    material("wood", (128, 92, 58), 0.85, name="nsw_wood")
    material("lamp", (250, 226, 180), 0.5, name="nsw_lantern", glow=((1.0, 0.78, 0.45), 4.0))
    if "gorge_cliff" not in MATS:        # the crag and the gorge are one rock: gorge.py takes this material, so they meet unseen
        MATS["gorge_cliff"] = len(ORDER)
        ORDER.append(pf.rock_mat("nsw_gorge_cliff", (0.47, 0.45, 0.395), (0.17, 0.172, 0.158), moss=(0.075, 0.105, 0.030), moss_at=(0.44, 0.68)))


def patch():
    Z = S_["z"]
    b = B("Neuschwanstein rock")
    bm = b.bm
    n1, n2 = noise(9, 11), noise(3, 12)
    jx, jy = noise(2.4, 21) * 0.32, noise(2.4, 22) * 0.32
    k = np.clip((S_["slope"] - 0.8) / 0.8, 0, 1) * ~S_["hard"]
    k[0, :] = k[-1, :] = k[:, 0] = k[:, -1] = 0
    jx, jy = jx * k, jy * k
    V = [[bm.verts.new((X0 + i + jx[j, i], Y0 + j + jy[j, i], Z[j, i])) for i in range(W)] for j in range(H)]
    foot = inside_any()
    sm = S_["slope"].copy()                          # bare rock only where the survey is really steep, in patches a few metres wide
    for _ in range(2):
        sm = sum(np.roll(np.roll(sm, u, 0), v, 1) for u in (-1, 0, 1) for v in (-1, 0, 1)) / 9.0
    sm = sm + 0.34 * n1 + 0.16 * n2
    ids = {m: MATS[m] for m in ("lawn", "track")}
    ids["cliff"] = MATS["gorge_cliff"]               # rock, moss and forest floor are all the one material
    for j in range(H - 1):
        for i in range(W - 1):
            q = (V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i])
            x, y = X0 + i + .5, Y0 + j + .5
            zz = [v.co.z for v in q]
            tris = ((0, 1, 2), (0, 2, 3)) if abs(zz[0] - zz[2]) < abs(zz[1] - zz[3]) else ((0, 1, 3), (1, 2, 3))
            for t in tris:
                f = bm.faces.new([q[u] for u in t])
                if S_["dt"][j, i] < 0.9 or S_["dg"][j, i] < 0.4:
                    m = "track"
                elif sm[j, i] <= 0.9 and (S_["ter"][j, i] or foot[j, i]):
                    m = "lawn"
                else:
                    m = "cliff"
                f.material_index = ids[m]
                f.smooth = True
    rim = [V[0][i] for i in range(W)] + [V[j][W - 1] for j in range(1, H)] + [V[H - 1][i] for i in range(W - 2, -1, -1)] + [V[j][0] for j in range(H - 2, 0, -1)]
    dn = [bm.verts.new((v.co.x, v.co.y, v.co.z - 3.0)) for v in rim]
    for i in range(len(rim)):
        o = (i + 1) % len(rim)
        bm.faces.new((dn[i], dn[o], rim[o], rim[i])).material_index = ids["cliff"]
    o = b.done()
    o["pf_ground"] = 1
    return o


def inside_any():
    """Open grass between the walls and the woods: the strip round the castle the photos show mown or bare."""
    m = np.zeros(GX.shape, bool)
    m |= (S_["dr"] < 9) & (GY > 24) & (S_["slope"] < 0.6)
    return m


# ------------------------------------------------------------------ hand-laid ground
def slab(b, pts, z, mat, h=0.35):
    b.poly_prism([p[:2] for p in pts], z - h, z, mat)


def kept_in(q, wall, gap):
    """A point near a wall line moved to at least `gap` on its inner (left) side."""
    best = None
    for a, c in zip(wall, wall[1:]):
        dx, dy = c[0] - a[0], c[1] - a[1]
        L = math.hypot(dx, dy)
        t = min(1.0, max(0.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / (L * L)))
        d = math.hypot(q[0] - a[0] - t * dx, q[1] - a[1] - t * dy)
        if best is None or d < best[0]:
            best = (d, a[0] + t * dx, a[1] + t * dy, -dy / L, dx / L)
    d, x, y, nx, ny = best
    side = (q[0] - x) * nx + (q[1] - y) * ny
    if d < 3.0 and side < gap:
        return (x + nx * gap, y + ny * gap) + tuple(q[2:])
    return q


def ribbon(b, p, s, z, hw, mat, lift=0.0, crown=0.0, wall=None):
    """A way as a strip of quads across its centre line, level across."""
    L, R = [], []
    n = len(p)
    for i in range(n):
        a, c = p[max(0, i - 1)], p[min(n - 1, i + 1)]
        dx, dy = c[0] - a[0], c[1] - a[1]
        q = math.hypot(dx, dy)
        nx, ny = -dy / q, dx / q
        L.append((p[i][0] + nx * hw, p[i][1] + ny * hw, z[i] + lift))
        R.append((p[i][0] - nx * hw, p[i][1] - ny * hw, z[i] + lift))
    if wall:
        L, R = [kept_in(q, wall, .7) for q in L], [kept_in(q, wall, .7) for q in R]
    for i in range(n - 1):
        q = [R[i], R[i + 1], L[i + 1], L[i]]
        q = [v for k, v in enumerate(q) if math.dist(v[:2], q[k - 1][:2]) > .03]   # pulled in at a wall, two can meet
        if len(q) > 2 and abs(pf.signed_area([v[:2] for v in q])) > .002:
            b.f(q, mat)
        for E in (L, R):
            deep = .2 if wall else .4
            if math.dist(E[i][:2], E[i + 1][:2]) > .03:
                b.f([E[i], E[i + 1], (*E[i + 1][:2], E[i + 1][2] - deep), (*E[i][:2], E[i][2] - deep)], mat)
    return L, R


def wall_strip(b, line, top, bot, th, mat, cope="lime_l", batter=0.0, side=1, cope_h=0.16, back=True):
    """A free wall along a line (its outer face on the line's left when side is 1). top, bot: numbers or functions of (x, y, k)."""
    n = len(line)
    T = [top(x, y, k) if callable(top) else top for k, (x, y) in enumerate(q[:2] for q in line)]
    Bt = [bot(x, y, k) if callable(bot) else bot for k, (x, y) in enumerate(q[:2] for q in line)]
    N = []
    for i in range(n):
        a, c = line[max(0, i - 1)], line[min(n - 1, i + 1)]
        dx, dy = c[0] - a[0], c[1] - a[1]
        q = math.hypot(dx, dy)
        N.append((-dy / q * side, dx / q * side))
    P = lambda i, d, z: (line[i][0] + N[i][0] * d, line[i][1] + N[i][1] * d, z)
    for i in range(n - 1):
        j = i + 1
        ha, hb = T[i] - Bt[i], T[j] - Bt[j]
        b.f([P(i, batter * ha, Bt[i]), P(j, batter * hb, Bt[j]), P(j, 0, T[j]), P(i, 0, T[i])], mat)
        if back:                                         # a retaining wall has no seen back: the fill is against it
            b.f([P(i, -th, Bt[i]), P(j, -th, Bt[j]), P(j, -th, T[j]), P(i, -th, T[i])], mat)
        o, e = .09, cope_h - SEAT
        for d0, z0, d1, z1 in ((o, 0, o, e), (o, e, -th - o, e), (-th - o, e, -th - o, 0), (-th - o, 0, o, 0)):
            b.f([P(i, d0, T[i] + SEAT + z0), P(j, d0, T[j] + SEAT + z0), P(j, d1, T[j] + SEAT + z1), P(i, d1, T[i] + SEAT + z1)], cope)
    for i in (0, n - 1):
        b.f([P(i, batter * (T[i] - Bt[i]), Bt[i]), P(i, 0, T[i]), P(i, -th, T[i]), P(i, -th, Bt[i])], mat)
        b.f([P(i, .09, T[i]), P(i, .09, T[i] + cope_h), P(i, -th - .09, T[i] + cope_h), P(i, -th - .09, T[i])], cope)
    return N


def balustrade(b, a, c, za, zc, mat="lime_l", h=0.95, pitch=0.42):
    L = math.dist(a, c)
    rot = math.atan2(c[1] - a[1], c[0] - a[0])
    n = max(1, int(L / pitch))
    for k in range(n):
        t = (k + .5) / n
        b.box((a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, za + (zc - za) * t - .02), (.17, .17, h - .14), rot, mat)
    pf.beam(b.bm, (*a, za + h - .08), (*c, zc + h - .08), .24, mat=MATS[mat])


def pier(b, x, y, z0, z1, rot=0.0, w=.62, mat="lime_l"):
    b.box((x, y, z0), (w, w, z1 - z0), rot, mat)
    b.box((x, y, z1), (w + .2, w + .2, .16), rot, mat)
    b.lathe((x, y), [((w + .1) * .7, z1 + .16), (.02, z1 + .5)], mat, 4, ph=rot + PI / 4)


def flight(b, a, c, w, mat="step", side=None):
    """Real steps from a to c (either way), each one a tread and a riser on a solid base."""
    if a[2] < c[2]:
        a, c = c, a
    L, dz = math.dist(a[:2], c[:2]), a[2] - c[2]
    n = max(2, int(round(dz / 0.168)))
    ux, uy = (c[0] - a[0]) / L, (c[1] - a[1]) / L
    P = lambda s, t, z: (a[0] + ux * s - uy * t, a[1] + uy * s + ux * t, z)
    for k in range(n):
        s0, s1, z = L * k / n, L * (k + 1) / n, a[2] - dz * (k + 1) / n
        zt = z + dz / n * 0
        b.f([P(s0, w / 2, zt), P(s0, -w / 2, zt), P(s1, -w / 2, zt), P(s1, w / 2, zt)], mat)
        b.f([P(s0, -w / 2, zt), P(s0, w / 2, zt), P(s0, w / 2, zt + dz / n), P(s0, -w / 2, zt + dz / n)], mat)
        for t in (w / 2, -w / 2):
            b.f([P(s0, t, c[2] - .45), P(s1, t, c[2] - .45), P(s1, t, zt), P(s0, t, zt)], side or mat)
    return P, L


def lantern(b, x, y, z, h=3.6):
    b.lathe((x, y), [(.2, z - .1), (.2, z + .25), (.09, z + .4), (.07, z + h - .7), (.16, z + h - .6)], "iron", 8)
    b.lathe((x, y), [(.15, z + h - .6), (.24, z + h - .15)], "lamp", 6)
    pf.glow(x, y, z + h - .4, height=h - .4, k=.7)
    b.lathe((x, y), [(.32, z + h - .15), (.04, z + h + .2)], "iron", 6, cap_bot=True)


def built_on():
    """Outlines of the buildings that stand on the upper court (castle.py's frames), 2 cm clear of their wall faces."""
    KF, FE = frame((8.45, -14.1), 22.1), frame((-49.6, -20.8), 22.3)
    T = 4.96
    F = [[RF(18, 0), RF(22.6, -3.4), RF(22.6, -8.9), RF(10, -8.9), RF(10, -14.1), RF(-.5, -13.4), RF(0, 0)],
         [RF(18, 0), RF(36.0, 0), RF(36.0, -5.4), RF(18, -5.4)],
         [KF(-8.2, T), KF(0, T), KF(0, -T), KF(-22.3, -T), KF(-22.3, 2.6), KF(-8.2, 2.6)],
         [(-13.6, -27.2), (-8.3, -26.0), (-9.2, -20.8), (-14.4, -22.0)],
         [(-18.8, -24.5), (-14.1, -22.8), (-14.0, -18.0), (-20.0, -20.4)],
         [FE(10, 7.75), FE(32.1, 7.75), FE(32.1, -7.35), FE(10, -7.35)]]
    # and the retaining wall toward the lower court, its full thickness
    ln = [(22.6, 16.3), (24.3, 13.9), (27.9, 11.2), (29.4, 8.0), (29.0, 4.0), (28.9, 1.0), (29.3, -1.0), (30.9, -4.6), (32.7, -8.0), (33.5, -10.9)]
    for a, c in zip(ln, ln[1:]):
        L = math.dist(a, c)
        t = ((c[0] - a[0]) / L, (c[1] - a[1]) / L)
        P = lambda s, w: (a[0] + t[0] * s - t[1] * w, a[1] + t[1] * s + t[0] * w)
        F.append([P(-.3, -1.1), P(L + .3, -1.1), P(L + .3, 1.1), P(-.3, 1.1)])
    out = []
    for p in F:
        if pf.signed_area(p) < 0:
            p = p[::-1]
        q = []
        for i in range(len(p)):
            a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
            n = [((y[1] - x[1]) / math.dist(x, y), -(y[0] - x[0]) / math.dist(x, y)) for x, y in ((a, b), (b, c))]
            k = .02 / max(.35, 1 + n[0][0] * n[1][0] + n[0][1] * n[1][1])
            q.append((b[0] + (n[0][0] + n[1][0]) * k, b[1] + (n[0][1] + n[1][1]) * k))
        out.append(q)
    return out


def paving(b, outline, z, h, mat, holes):
    """A slab of the outline that ends at the walls standing on it: nothing of it runs under or through them."""
    pts, edges = [], []
    for poly in [outline] + holes:
        k = len(pts)
        pts += [Vector(p[:2]) for p in poly]
        edges += [(k + i, k + (i + 1) % len(poly)) for i in range(len(poly))]
    V, _, T, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-4)

    def inside(p, poly):
        c = False
        for i in range(len(poly)):
            (xa, ya), (xb, yb) = poly[i - 1][:2], poly[i][:2]
            if (ya > p[1]) != (yb > p[1]) and p[0] < xa + (xb - xa) * (p[1] - ya) / (yb - ya):
                c = not c
        return c

    use = collections.Counter()
    for t in T:
        m = (sum(V[i].x for i in t) / 3, sum(V[i].y for i in t) / 3)
        if not inside(m, outline) or any(inside(m, q) for q in holes):
            continue
        (xa, ya), (xb, yb), (xc, yc) = (V[i] for i in t)
        if (xb - xa) * (yc - ya) - (xc - xa) * (yb - ya) < 0:
            t = t[::-1]
        b.f([(V[i].x, V[i].y, z) for i in t], mat)
        b.f([(V[i].x, V[i].y, z - h) for i in t[::-1]], mat)
        for i in range(3):
            use[(t[i], t[(i + 1) % 3])] += 1
    for i, j in use:
        if (j, i) not in use:
            b.f([(V[i].x, V[i].y, z - h), (V[j].x, V[j].y, z - h), (V[j].x, V[j].y, z), (V[i].x, V[i].y, z)], mat)


def courts():
    b = B("Neuschwanstein courts")
    SZ = pf.SITE_Z
    paving(b, UPPER, 0.0, .2, "pave", built_on())
    slab(b, LOWER, LOW, "pave")
    # the ground plan of the keep and chapel that were never built, marked in pale stone in the upper court
    ca, sa = math.cos(math.radians(21.9)), math.sin(math.radians(21.9))
    q = lambda u, v: (10.5 + u * ca - v * sa, -1.8 + u * sa + v * ca)
    plan = [(-7.5, -4.6), (5.5, -4.6), (5.5, -2.6), (7.2, -2.6)] + [(7.2 + 2.6 * math.sin(k * PI / 8), -2.6 * math.cos(k * PI / 8)) for k in range(1, 8)] + [(7.2, 2.6), (5.5, 2.6), (5.5, 4.6), (-7.5, 4.6)]
    for a, c in zip(plan, plan[1:] + plan[:1]):
        L = math.dist(a, c)
        m = q((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
        b.box((*m, 0.0), (L + .45, .45, .035), math.atan2(c[1] - a[1], c[0] - a[0]) + math.radians(21.9), "lime_l")
    # great stair to the Palas portal, along the Knights' House, sandstone treads between cheek walls
    top, bot = (*RF(-4.6, 2.55), STAIR_TOP), (*RF(5.4, 2.55), 0.0)
    flight(b, top, bot, 3.5)
    slab(b, [RF(-8.2, .1), RF(-4.6, .1), RF(-4.6, 5.1), RF(-8.2, 5.1)], STAIR_TOP, "step", h=STAIR_TOP + .4)
    for t0, t1 in ((4.3, 4.85), (.05, .8)):
        for s0, s1, z0, z1 in ((-4.7, 5.6, STAIR_TOP + .95, .95),):
            A, C = RF(s0, t0), RF(s1, t0)
            D_, E_ = RF(s1, t1), RF(s0, t1)
            lo, hi = -.3, (z0, z1)
            for P_, Q_ in ((A, C), (E_, D_)):
                b.f([(*P_, lo), (*Q_, lo), (*Q_, z1), (*P_, z0)], "lime")
            b.f([(*A, z0), (*C, z1), (*D_, z1), (*E_, z0)], "lime")
            b.f([(*C, lo), (*D_, lo), (*D_, z1), (*C, z1)], "lime")
            pf.beam(b.bm, (*RF(s0, (t0 + t1) / 2), z0 + .05), (*RF(s1, (t0 + t1) / 2), z1 + .05), abs(t1 - t0) + .12, h=.2, mat=MATS["lime_l"])
        pier(b, *RF(5.95, (t0 + t1) / 2), -.2, 1.35, math.radians(21.9), .8)
    for s in (-8.0, -6.5):
        pier(b, *RF(s, 4.85), STAIR_TOP - .3, STAIR_TOP + 1.0, math.radians(21.9), .5)
    balustrade(b, RF(-8.0, 4.85), RF(-4.6, 4.85), STAIR_TOP, STAIR_TOP)
    # retaining wall between the courts, a pier and a balustrade on its edge
    line = [(22.6, 16.3), (24.3, 13.9), (27.9, 11.2), (29.4, 8.0), (29.0, 4.0), (28.9, 1.0), (29.3, -1.0), (30.9, -4.6), (32.7, -8.0), (33.5, -10.9)]
    tops = [0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, -0.4, -1.1, -2.3]
    wall_strip(b, line, lambda x, y, k: tops[k], LOW - 1.2, 1.0, "found", batter=.03, side=1)
    for i in range(6):
        a, c = line[i], line[i + 1]
        balustrade(b, a, c, .2, .2)
    for i in range(1, 7):
        pier(b, *line[i], -.4, 1.35, 0.3)
    edge = [(25.75, -1.95), (27.95, -7.0), (28.7, -8.8), (30.2, -12.3), (30.5, -13.4)]
    wall_strip(b, edge, .02, -5.2, .45, "found", side=1, cope_h=.14)
    for a, c in zip(edge, edge[1:]):
        for h_ in (.5, .95):
            pf.beam(b.bm, (*a, .15 + h_), (*c, .15 + h_), .05, mat=MATS["iron"])
        k_ = max(1, int(math.dist(a, c) / 1.6))
        for i_ in range(k_):
            x_, y_ = a[0] + (c[0] - a[0]) * i_ / k_, a[1] + (c[1] - a[1]) * i_ / k_
            pf.beam(b.bm, (x_, y_, .1), (x_, y_, 1.12), .07, mat=MATS["iron"])
    # the south stairs from court to court
    for a, c in STAIRS:
        flight(b, a, c, 2.2, "lime_d", "found")
    slab(b, [(28.0, -7.0), (30.1, -6.0), (30.9, -7.8), (28.7, -8.75)], -1.75, "pave", .5)
    slab(b, [(30.3, -11.3), (32.3, -12.2), (33.2, -11.5), (34.2, -13.4), (32.6, -14.6), (30.6, -13.4)], -3.4, "pave", .6)
    slab(b, [(36.69, -9.93), (37.61, -9.47), (38.51, -11.47), (37.59, -11.93)], -5.3, "pave", .6)
    wall_strip(b, [(34.3, -11.0), (36.6, -9.9), (37.8, -9.3), (41.3, -7.7)], lambda x, y, k: (-2.5, -4.1, -4.4, -6.2)[k], LOW - .6, .35, "found", side=1)
    ln = [(33.0, -14.9), (37.7, -12.3), (39.0, -11.7), (42.9, -9.9)]
    wall_strip(b, ln, lambda x, y, k: (-2.4, -4.2, -4.5, -6.15)[k], lambda x, y, k: min(SZ(x + .6, y - 1.0), -5.0 - k * .8) - 1.5, .4, "found", side=-1, batter=.03)
    # outer edge walls of the two courts
    ln = [(10.0, -17.7), (14.0, -15.6), (17.0, -15.1), (20.0, -14.9), (24.0, -16.6), (29.0, -17.7), (32.0, -15.8), (33.0, -14.9)]
    wall_strip(b, ln, lambda x, y, k: 1.0 if k < 6 else (.2, -2.4)[k - 6], lambda x, y, k: min(SZ(x, y - 1.5), -1.0) - 1.5, .5, "found", side=-1, batter=.03)
    ln = [(42.9, -9.9), (46.0, -10.3), (49.0, -9.3), (52.4, -7.9), (55.3, -5.7), (56.8, -2.2), (57.2, 0.4)]
    wall_strip(b, ln, LOW + 1.05, lambda x, y, k: min(SZ(x + .4, y - 1.6), LOW - 1.5) - 1.5, .5, "found", side=-1, batter=.04)
    # ticket hut at the foot of the south gate tower
    b.box((52.9, -3.6, LOW), (3.2, 2.4, 2.4), .35, "yellow")
    for sg in (1, -1):
        c, s = math.cos(.35), math.sin(.35)
        q = lambda u, v: (52.9 + u * c - v * s, -3.6 + u * s + v * c)
        slope(b, (*q(-1.9 * sg, -1.6 * sg), LOW + 2.3), (*q(1.9 * sg, -1.6 * sg), LOW + 2.3), (*q(1.9 * sg, 0), LOW + 3.3), (*q(-1.9 * sg, 0), LOW + 3.3), "slate", rib=0)
    for x, y, z in ((-9.0, -9.5, 0), (4.0, 4.0, 0), (17.0, 9.0, 0), (25.0, 3.5, 0), (32.5, 6.0, LOW), (43.0, 6.5, LOW), (38.0, -5.5, LOW)):
        lantern(b, x, y, z)
    for x, y, r in ((13.0, -13.6, .1), (17.5, -13.2, 0), (-4.0, -8.8, .4), (35.0, 15.0, .39), (47.0, -7.0, .3)):      # benches
        z = 0.0 if x < 28 else LOW
        c, s = math.cos(r), math.sin(r)
        b.box((x, y, z + .42), (1.8, .45, .07), r, "wood")
        for u in (-.7, .7):
            b.box((x + u * c, y + u * s, z), (.1, .4, .42), r, "iron")
    b.done()


def terrace():
    """The gate terrace: ramp, crescent lawn, parapet, and the tall bastion under it with its sloped buttresses."""
    b = B("Neuschwanstein gate terrace")
    SZ = pf.SITE_Z
    rp, rs, rz = S_["ramp"]
    zat = lambda x, y: float(np.interp(line_dist(rp, np.array([[x]]), np.array([[y]]))[1][0, 0], rs, rz))
    n = next(i for i, q in enumerate(rp) if q[1] > 49.6)
    ribbon(b, rp[:n + 1], rs, rz, 3.05, "ramp", lift=.02, wall=rounded(BASTION, 1))
    tp, ts, tz = S_["track"]
    ribbon(b, tp, ts, tz, 1.7, "track", lift=.02)
    gp, gs, gz = S_["path"]
    e = next((i for i, q in enumerate(gp) if q[0] > X1 - 1), len(gp))
    ribbon(b, gp[:e], gs, gz, .9, "track", lift=.02)
    # paved apron before the portal
    ap = [(51.4, 15.2), (54.6, 13.9), (57.5, 15.5), (59.5, 17.5), (61.0, 19.7), (58.5, 22.6), (55.0, 24.2), (50.2, 23.0)]
    b.poly_prism(ap, rz[3] - .5, rz[3] + .018, "ramp")
    # crescent lawn, a low kerb round it
    c0 = next(i for i, q in enumerate(rp) if q[0] > 57.8)
    c1 = next(i for i, q in enumerate(rp) if q[0] < 40.0 and i > 20)
    inner = []
    for i in range(c0, c1, 2):
        a, c = rp[i - 1], rp[i + 1]
        q = math.dist(a, c)
        inner.append((rp[i][0] - (c[1] - a[1]) / q * 3.25, rp[i][1] + (c[0] - a[0]) / q * 3.25, rz[i] + .06))
    zc = rz[c0] + .08
    back = [(55.0, 24.3), (51.6, 23.9), (49.6, 25.2), (47.8, 29.0), (45.6, 32.2), (42.0, 32.4), (38.2, 31.4)]
    m = len(inner)
    bp = dense(back, .25)
    grid = []
    for i, p in enumerate(inner):
        q = bp[min(len(bp) - 1, int(i / (m - 1) * (len(bp) - 1)))]
        grid.append([(p[0] + (q[0] - p[0]) * k / 6, p[1] + (q[1] - p[1]) * k / 6, p[2] + (max(p[2], p[2] + .35 * (zc - p[2])) - p[2]) * k / 6 + .10 * math.sin(k / 6 * PI)) for k in range(7)])
    vs = [[b.bm.verts.new(v) for v in row] for row in grid]
    for i in range(m - 1):
        for k in range(6):
            f = b.bm.faces.new((vs[i][k], vs[i + 1][k], vs[i + 1][k + 1], vs[i][k + 1]))
            f.material_index, f.smooth = MATS["lawn"], True
    poly = inner
    for a, c in zip(poly, poly[1:]):
        pf.beam(b.bm, (a[0], a[1], a[2] - .05), (c[0], c[1], c[2] - .05), .22, h=.24, mat=MATS["lime_d"])
    # spur wall beside the gate
    wall_strip(b, [(52.9, 23.4), (54.9, 24.2), (56.6, 25.6)], rz[3] + 1.0, rz[3] - .6, .55, "lime", side=1)
    # parapet and bastion
    ln = rounded(BASTION, 1)
    tops = [zat(x, y) for x, y in ln]
    for i in range(2, len(tops) - 2):
        tops[i] = sum(tops[i - 2:i + 3]) / 5
    foot = [min(SZ(x + dx, y + dy) for dx, dy in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5), (2.5, 2.5), (2.5, -2.5))) for x, y in ln]
    wall_strip(b, ln, lambda x, y, k: tops[k] + .95, lambda x, y, k: tops[k] - .27, .55, "lime", side=-1)
    wall_strip(b, ln, lambda x, y, k: tops[k] - .5, lambda x, y, k: min(foot[k], tops[k] - 1.5) - 2.0, 1.2, "found", side=-1, batter=.055, cope_h=.22, back=False)
    s, last = 0.0, -2.0
    for i in range(1, len(ln) - 1):
        s += math.dist(ln[i - 1], ln[i])
        if s - last < 4.4 or tops[i] - foot[i] < 5.0:
            continue
        last = s
        a, c = ln[i - 1], ln[i + 1]
        q = math.dist(a, c)
        tx, ty = (c[0] - a[0]) / q, (c[1] - a[1]) / q
        nx, ny = ty, -tx                                 # outward: the line runs anticlockwise round the terrace
        x, y = ln[i]
        zt, zb = tops[i] - 1.3, foot[i] - 2.5
        P = lambda u, d, z: (x + tx * u + nx * d, y + ty * u + ny * d, z)
        w = .62
        d0, d1 = 1.0 + .16 * (zt - zb), .95
        A = [P(-w, 0, zb), P(w, 0, zb), P(w, d0, zb), P(-w, d0, zb)]
        T = [P(-w, 0, zt - .9), P(w, 0, zt - .9), P(w, d1, zt - .9), P(-w, d1, zt - .9)]
        for k in range(4):
            b.f([A[k], A[(k + 1) % 4], T[(k + 1) % 4], T[k]], "lime")
        b.f([P(-w - .08, d1 + .1, zt - .9), P(w + .08, d1 + .1, zt - .9), P(w + .08, 0, zt + .2), P(-w - .08, 0, zt + .2)], "lime_l")
        for sg in (-1, 1):
            b.f([P(sg * (w + .08), d1 + .1, zt - .9), P(sg * (w + .08), 0, zt + .2), P(sg * (w + .08), 0, zt - .9)], "lime_l")
    # lanterns along the parapet, a wooden rail on the open side of the drive
    for x, y in ((60.2, 21.4), (61.0, 31.6), (54.2, 40.6), (41.0, 41.9), (26.0, 40.1), (12.0, 39.3)):
        lantern(b, x, y, zat(x, y), 3.3)
    b.done()


def rails():
    """Wooden post-and-rail fence on the valley side of the track under the north walls."""
    b = B("Neuschwanstein track rail")
    tp, ts, tz = S_["track"]
    prev = None
    for i in range(14, len(tp) - 12, 3):
        a, c = tp[i - 1], tp[i + 1]
        q = math.dist(a, c)
        x, y = tp[i][0] - (-(c[1] - a[1]) / q) * -2.1, tp[i][1] - ((c[0] - a[0]) / q) * 2.1
        z = tz[i]
        x, y = tp[i][0] + (c[1] - a[1]) / q * 2.1, tp[i][1] - (c[0] - a[0]) / q * 2.1
        if not (X0 + 3 < x < X1 - 3 and Y0 + 3 < y < Y1 - 3):
            prev = None
            continue
        b.box((x, y, z - .7), (.13, .13, 1.75), 0, "wood")
        if prev:
            for h in (.5, .95):
                pf.beam(b.bm, (prev[0], prev[1], prev[2] + h), (x, y, z + h), .09, mat=MATS["wood"])
        prev = (x, y, z)
    b.done()


def build_all():
    materials()
    patch()
    courts()
    terrace()
    rails()


def preview():
    """For preview.py: the castle on its rock."""
    import castle
    prepare()
    castle.build_all()
    build_all()
