"""Las Lajas Sanctuary, Ipiales, Colombia: the church and bridge (church.py), the canyon round them (terr.py), the river,
the walls' green, the stairs with their stalls and houses, thin waterfalls and pilgrims."""
import bmesh, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pf_core as pf
import terr, church
from kit22 import box, loft, prism, lathe, rect, done, V

KEEP_OUT = [(-13.0, -19.0, 75.0)]
RX0, RX1, RY0, RY1 = -215.0, 215.0, -215.0, 185.0

_dry = pf.terrain_dry


def terrain_dry(in_water):
    """Inside the patch drawn here, the engine's own ground is pushed well under it."""
    _dry(in_water)
    g = pf.TERRAIN["fine"]
    X, Y = np.meshgrid(g["x0"] + np.arange(g["nx"]) * g["step"], g["y0"] + np.arange(g["ny"]) * g["step"])
    inner = (X > RX0 + 6) & (X < RX1 - 6) & (Y > RY0 + 6) & (Y < RY1 - 6)
    low = g["z"].copy()
    for _ in range(2):
        low = np.minimum.reduce([low] + [np.roll(np.roll(low, a, 0), b, 1) for a in (-1, 0, 1) for b in (-1, 0, 1)])
    g["z"] = np.where(inner, low - 12.0, g["z"])
    g["bed"] = g["z"].copy()


pf.terrain_dry = terrain_dry


def H(x, y):
    return float(terr.h(x, y)[0])


def W(u, v, z):
    x, y = terr.w(u, v)
    return (x, y, z)


def ground():
    def lines(a, b, mid):                          # 1.1 m apart round the church, 2.4 m farther out
        out = [a]
        while out[-1] < b - 0.01:
            out.append(min(b, out[-1] + (1.1 if abs(out[-1] - mid) < 85 else 2.4)))
        return np.array(out)
    xs, ys = lines(RX0, RX1, -13.0), lines(RY0, RY1, -19.0)
    X, Y = np.meshgrid(xs, ys)
    Z = terr.h(X, Y)
    rng = np.random.default_rng(7)
    # crags: steep ground is broken sideways and up and down, not where a path or a wall meets it
    gy, gx = np.gradient(Z, ys, xs)
    sl = np.hypot(gx, gy)
    u, v = terr.loc(X, Y)
    free = np.ones(X.shape)
    for hw, pts in terr.PATHS.values():
        e, _ = terr.seg_near(pts, u, v)
        free *= np.clip((e - hw - 1.0) / 4.0, 0, 1)
    free *= np.clip((np.maximum(np.abs(u) - 12, np.maximum(-40 - v, v - 32))) / 5.0, 0, 1)
    free[0, :] = free[-1, :] = 0
    free[:, 0] = free[:, -1] = 0
    amp = np.clip((sl - 0.8) / 1.2, 0, 1) * free
    X2 = X + amp * (0.9 * terr._noise(X, Y, 5.0, 11) + 0.4 * terr._noise(X, Y, 2.3, 12))
    Y2 = Y + amp * (0.9 * terr._noise(X, Y, 5.0, 13) + 0.4 * terr._noise(X, Y, 2.3, 14))
    Z2 = Z + amp * 0.9 * terr._noise(X, Y, 4.0, 15)
    # horizontal ledges: steep ground steps out and back with height, every 5 m or so
    ledge = np.mod((Z + 1.3 * terr._noise(X, Y, 17.0, 16)) / 5.2, 1.0)
    gl = np.maximum(sl, 1e-6)
    push = (ledge - 0.5) * 1.3 * np.clip((sl - 0.9) / 0.8, 0, 1) * free
    X2, Y2 = X2 - gx / gl * push, Y2 - gy / gl * push
    cliff = pf.rock_mat("canyon_cliff", (0.44, 0.33, 0.19), (0.17, 0.135, 0.085), moss=(0.055, 0.095, 0.022), moss_at=(0.66, 0.86), strata=0.8, stains=0.65, scale=1.4)
    green = pf.rock_mat("canyon_green", (0.17, 0.145, 0.095), (0.06, 0.058, 0.042), moss=(0.050, 0.095, 0.020), moss_at=(0.24, 0.50), strata=0.4, stains=0.4)
    scrub = pf.rock_mat("canyon_scrub", (0.24, 0.19, 0.10), (0.10, 0.085, 0.048), moss=(0.058, 0.098, 0.022), moss_at=(0.10, 0.48), strata=0.5, stains=0.4)
    bm = bmesh.new()
    ny, nx = X.shape
    vs = [[bm.verts.new((float(X2[j, i]), float(Y2[j, i]), float(Z2[j, i]))) for i in range(nx)] for j in range(ny)]
    patch = terr._noise(X, Y, 31.0, 21) + 0.5 * terr._noise(X, Y, 12.0, 22)
    bare = (v > 27) & (v < 130) & (u > -90) & (u < 90)          # the tan cliff behind the church
    P = np.stack([X2, Y2, Z2], -1)
    for j in range(ny - 1):
        for i in range(nx - 1):
            corner = P[j:j + 2, i:i + 2]
            rise = float(corner[..., 2].max() - corner[..., 2].min())
            n = 1 if rise < 1.8 else min(3, int(rise / 1.2))         # a tall wall cell is cut small, so patches stay level
            if n == 1:
                g = [[vs[j][i], vs[j][i + 1]], [vs[j + 1][i], vs[j + 1][i + 1]]]
            else:                                                    # straight between the corners: no cracks beside a coarser cell
                g = [[bm.verts.new([float(c) for c in (corner[0, 0] * (1 - a) * (1 - b) + corner[0, 1] * a * (1 - b) + corner[1, 0] * (1 - a) * b + corner[1, 1] * a * b)])
                      for a in (k / n for k in range(n + 1))] for b in (k / n for k in range(n + 1))]
            ii, jj = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
            mid = [corner[0, 0][c] * (1 - ii) * (1 - jj) + corner[0, 1][c] * ii * (1 - jj) + corner[1, 0][c] * (1 - ii) * jj + corner[1, 1][c] * ii * jj for c in range(3)]
            band = terr._noise(0.62 * mid[0] + 0.47 * mid[1], 3.0 * mid[2], 9.0, 23)     # level bands of rock
            shelf = np.mod((mid[2] + 1.3 * terr._noise(mid[0], mid[1], 17.0, 16)) / 5.2, 1.0) < 0.22
            k = patch[j, i] + 0.75 * band - (-0.3 if bare[j, i] else 0.4) - 0.55 * shelf        # green on the shelves
            for q in range(n):
                for p in range(n):
                    c = (g[q][p], g[q][p + 1], g[q + 1][p + 1], g[q + 1][p])
                    m = 0 if k[q, p] > 0.12 else (2 if k[q, p] > -0.16 else 1)
                    for t in (((0, 1, 2), (0, 2, 3)) if (i + j + p + q) % 2 else ((0, 1, 3), (1, 2, 3))):
                        f = bm.faces.new([c[x] for x in t])
                        f.material_index, f.smooth = m, True
    pf.mesh_obj("canyon_ground", bm, [cliff, green, scrub])


def river():
    """The Guaitara: brown-green water with white breaks, following the mapped line at its level."""
    water = pf.simple_mat("guaitara_river", (0.085, 0.080, 0.045), 0.12)
    foam = pf.simple_mat("rapids_foam", (0.34, 0.34, 0.29), 0.8)
    stone = pf.simple_mat("river_boulder", (0.19, 0.17, 0.13), 0.9)
    pts = []
    for a, b in zip(terr.RIVER, terr.RIVER[1:]):
        n = max(1, int(math.dist(a, b) / 4.0))
        pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    pts = [p for p in pts if math.hypot(*p) < 900]
    for _ in range(4):
        pts = [pts[0]] + [((a[0] + 2 * b[0] + c[0]) / 4, (a[1] + 2 * b[1] + c[1]) / 4) for a, b, c in zip(pts, pts[1:], pts[2:])] + [pts[-1]]
    Z = terr.river_z(terr.river(np.array([p[0] for p in pts]), np.array([p[1] for p in pts]))[1]) + 0.45
    rng = random.Random(5)
    bm, rows = bmesh.new(), []
    for k, p in enumerate(pts):
        a, b = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        n = (-dy / L, dx / L)
        hw = 10.0 + 1.5 * math.sin(k * 0.23)
        rows.append([bm.verts.new((p[0] + n[0] * hw * s, p[1] + n[1] * hw * s, float(Z[k]))) for s in (-1, -0.33, 0.33, 1)])
    for A, B in zip(rows, rows[1:]):
        for i in range(3):
            bm.faces.new((A[i], B[i], B[i + 1], A[i + 1]))
    pf.mesh_obj("guaitara_water", bm, [water])
    fm, rk = bmesh.new(), bmesh.new()
    for k, p in enumerate(pts):
        if math.hypot(*p) > 420:
            continue
        a, b = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
        d = V((b[0] - a[0], b[1] - a[1], 0)).normalized()
        n = V((-d.y, d.x, 0))
        rough = math.sin(k * 0.31) + math.sin(k * 0.13 + 2)
        for _ in range(5 if rough > 0.3 else 1):
            c = V((p[0], p[1], float(Z[k]) + 0.06)) + n * rng.uniform(-6.5, 6.5) + d * rng.uniform(-2, 2)
            L, w = rng.uniform(1.5, 5.0), rng.uniform(0.12, 0.3)
            q = [c - d * L / 2, c + n * w / 2, c + d * L / 2, c - n * w / 2]
            f = fm.faces.new([fm.verts.new(x) for x in q])
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
        for side in (-1, 1):
            for _ in range(2):
                c = V((p[0], p[1], float(Z[k]) - 0.3)) + n * side * rng.uniform(6.5, 10.5) + d * rng.uniform(-2, 2)
                r = rng.uniform(0.4, 1.8)
                loft(rk, [[c + V((r * math.cos(t * 1.257) * rng.uniform(0.6, 1.2), r * math.sin(t * 1.257) * rng.uniform(0.6, 1.2), dz * r + rng.uniform(-0.1, 0.1))) for t in range(5)] for dz in (-0.4, 0.45)], 0)
    pf.mesh_obj("rapids", fm, [foam])
    pf.mesh_obj("river_rocks", rk, [stone])


def structure_mask(u, v, m):
    return (np.abs(u) < 11 + m) & (v > -38 - m) & (v < 30 + m) | ((u > -18 - m) & (u < 0) & (v > 6 - m) & (v < 24 + m))


def vegetation(mp):
    """Shrubs and small trees over the canyon's walls, eucalyptus higher up. Their feet are on the drawn ground."""
    rng = np.random.default_rng(3)
    out = []

    def add(n, R, small):
        x = rng.uniform(-R, R, n) - 13
        y = rng.uniform(-R, R, n) - 19
        z = terr.h(x, y)
        zx, zy = terr.h(x + 1.5, y) - z, terr.h(x, y + 1.5) - z
        slope = np.hypot(zx, zy) / 1.5
        d, s = terr.river(x, y)
        u, v = terr.loc(x, y)
        patch = terr._noise(x, y, 31.0, 21) + 0.5 * terr._noise(x, y, 12.0, 22)
        bare = (v > 27) & (v < 130) & (u > -90) & (u < 90) & (patch > -0.45)
        keep = (d > 11.5) & ~structure_mask(u, v, 2.5) & (slope < 2.6)
        for hw, pts in terr.PATHS.values():
            e, _ = terr.seg_near(pts, u, v)
            keep &= e > hw + 1.6
        keep &= ~(bare & (rng.random(n) < 0.68))
        # keep the cameras clear
        for cam in ((104.0, -60.0), (1.5, -29.0), (-13.0, -69.0)):
            keep &= np.hypot(u - cam[0], v - cam[1]) > 16
        lim = (np.hypot(x + 13, y + 19) < R)
        keep &= lim
        for i in np.flatnonzero(keep):
            r = rng.random()
            if d[i] < 45 or r < 0.55:
                kind, sc = (1 if r < 0.6 else 0), rng.uniform(0.18, 0.46)        # low shrubs on the walls
                if r > 0.93:
                    sc = rng.uniform(0.5, 0.75)
            else:
                kind, sc = (2 if r > 0.8 else 0), rng.uniform(0.4, 0.95)
            if abs(u[i]) < 40 and -60 < v[i] < 20:
                sc = min(sc, 0.38)                                               # nothing tall before the bridge
            foot = float(z[i]) - 0.35 - min(1.5, float(slope[i]) * 0.5)
            out.append((float(x[i]), float(y[i]), foot - pf.gz(float(x[i]), float(y[i])), float(sc), int(kind), float(rng.uniform(0, 6.283))))
    add(21000, 190.0, True)
    # a thick cover of mixed shrubs on the slopes beside the bridge, and bushes hanging on the walls
    n = 16000
    u, v = rng.uniform(-75, 100, n), rng.uniform(-95, 75, n)
    x, y = terr.w(u, v)
    z = terr.h(x, y)
    slope = np.hypot(terr.h(x + 1.5, y) - z, terr.h(x, y + 1.5) - z) / 1.5
    d, _ = terr.river(x, y)
    bare = (v > 27) & (u > -90) & (u < 90) & (terr._noise(x, y, 31.0, 21) + 0.5 * terr._noise(x, y, 12.0, 22) > 0.35)
    keep = (d > 11.5) & ~structure_mask(u, v, 1.2) & (slope < 4.5) & ~(bare & (rng.random(n) < 0.8))
    for hw, pts in terr.PATHS.values():
        e, _ = terr.seg_near(pts, u, v)
        keep &= e > hw + 1.3
    for cam in ((104.0, -60.0), (1.5, -29.0), (-13.0, -69.0)):
        keep &= np.hypot(u - cam[0], v - cam[1]) > 16
    for i in np.flatnonzero(keep):
        sc = float(rng.uniform(0.13, 0.33))
        foot = float(z[i]) - 0.3 - min(1.3, float(slope[i]) * 0.4)
        out.append((float(x[i]), float(y[i]), foot - pf.gz(float(x[i]), float(y[i])), sc, int(rng.random() < 0.65), float(rng.uniform(0, 6.283))))
    add(5500, 420.0, False)
    add(9000, 760.0, False)
    # woods on the far slopes, out of the patch
    mp.extra_trees = list(getattr(mp, "extra_trees", None) or []) + out


def pathways():
    """Stairs, the ledge road, and the south-west walk, on the same points the ground is cut to."""
    s = pf.simple_mat
    mm = [s("path_stone", (0.31, 0.29, 0.24), 0.9), s("path_wall", (0.15, 0.14, 0.125), 0.9), s("path_rail", (0.52, 0.50, 0.45), 0.8),
          s("exvoto_plaque", (0.55, 0.55, 0.52), 0.7), s("exvoto_dark", (0.20, 0.20, 0.20), 0.7)]
    bm = bmesh.new()
    rng = random.Random(9)
    for name, (hw, pts) in terr.PATHS.items():
        dense = []
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(math.dist(a[:2], b[:2]) / 1.0))
            dense += [tuple(a[k] + (b[k] - a[k]) * i / n for k in range(3)) for i in range(n)]
        dense.append(pts[-1])
        rows = []
        for k, p in enumerate(dense):
            a, b = dense[max(0, k - 1)], dense[min(len(dense) - 1, k + 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1.0
            rows.append(((p[0] - dy / L * hw, p[1] + dx / L * hw), (p[0] + dy / L * hw, p[1] - dx / L * hw), p[2]))
        for (l0, r0, z0), (l1, r1, z1) in zip(rows, rows[1:]):
            climb = abs(z1 - z0) > 0.12
            if climb:                              # steps: flat treads, each a little higher
                zt = round(max(z0, z1) / 0.33) * 0.33
                q = [(l0, zt), (l1, zt), (r1, zt), (r0, zt)]
            else:
                q = [(l0, z0), (l1, z1), (r1, z1), (r0, z0)]
            top = [bm.verts.new(W(c[0], c[1], z)) for c, z in q]
            bot = [bm.verts.new(W(c[0], c[1], z - 2.4)) for c, z in q]
            f = bm.faces.new(top)
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
            f.material_index = 0
            for i in range(4):
                j = (i + 1) % 4
                bm.faces.new((top[i], bot[i], bot[j], top[j])).material_index = 1
        # which side of the way drops: the parapet goes there
        for side in (0, 1):
            line = [(*rows[i][side], rows[i][2]) for i in range(0, len(rows), 3)]
            mid = line[len(line) // 2]
            other = rows[len(line) // 2 * 3][1 - side]
            ou = (mid[0] + (mid[0] - other[0]), mid[1] + (mid[1] - other[1]))
            if H(*terr.w(*ou)) < mid[2] + 0.5 or name == "stairs":
                church.balustrade(bm, [W(*p) for p in line], 1.0, 0.75, 4.5, 1, 2)
            else:                                     # against the rock: the wall of thanksgiving plaques
                if name in ("stairs", "ledge"):
                    for (a, b) in zip(line, line[1:]):
                        for _ in range(7):
                            t = rng.random()
                            c = [a[i] + (b[i] - a[i]) * t for i in range(3)]
                            du, dv = mid[0] - other[0], mid[1] - other[1]
                            l = math.hypot(du, dv) or 1
                            x, y, _z = W(c[0] + du / l * 0.35, c[1] + dv / l * 0.35, 0)
                            wz, ww = c[2] + rng.uniform(0.1, 2.2), rng.uniform(0.25, 0.55)
                            box(bm, x - ww / 2, y - ww / 2, x + ww / 2, y + ww / 2, wz, wz + rng.uniform(0.25, 0.5), 3 if rng.random() < 0.6 else 4)
    # the columns that carry the south-west walk where it leaves the rock
    for u, v, z in ((8, -39.5, 0.5), (14, -40.3, 1.4), (20, -41.6, 2.6), (26, -43, 4.0)):
        x, y = terr.w(u, v + 1.4)
        box(bm, x - 0.45, y - 0.45, x + 0.45, y + 0.45, H(x, y) - 1.0, z - 1.0, 1)
    pf.mesh_obj("pilgrim_paths", bm, mm)


def houses():
    """The small shops and houses on the way down from the village: plastered walls, tile or tin roofs, awnings."""
    s = pf.simple_mat
    walls = [(0.72, 0.70, 0.64), (0.62, 0.23, 0.10), (0.70, 0.50, 0.18), (0.72, 0.72, 0.70), (0.55, 0.30, 0.22), (0.30, 0.42, 0.50)]
    mm = [s("house_wall%d" % i, c, 0.85) for i, c in enumerate(walls)]
    mm += [s("house_tile", (0.30, 0.09, 0.045), 0.85), s("house_tin", (0.26, 0.25, 0.24), 0.55, 0.3), s("house_window", (0.03, 0.04, 0.06), 0.3),
           s("house_wood", (0.15, 0.07, 0.03), 0.8), s("stall_red", (0.45, 0.04, 0.03), 0.8), s("stall_blue", (0.04, 0.12, 0.35), 0.8)]
    TILE, TIN, GL, WOOD, RED, BLU = range(6, 12)
    bm = bmesh.new()
    rng = random.Random(12)

    def house(u, v, z, face, wid, deep, floors, col, roof):
        """face: the compass-free direction (du, dv) the front looks."""
        f = V((face[0], face[1], 0)).normalized()
        a = V((-f.y, f.x, 0))
        c = V((u, v, 0))
        P = lambda s_, d_, z_: V(W(*(c + a * s_ + f * d_).xy, z_))
        hh = 2.9 * floors
        foot = min(H(*terr.w(*(c + a * sx * wid / 2 + f * sy * deep / 2).xy)) for sx in (-1, 1) for sy in (-1, 1)) - 0.5
        loft(bm, [[P(-wid / 2, -deep / 2, zz), P(wid / 2, -deep / 2, zz), P(wid / 2, deep / 2, zz), P(-wid / 2, deep / 2, zz)] for zz in (min(foot, z), z + hh)], col)
        o, rise = 0.5, deep * 0.22
        loft(bm, [[P(-wid / 2 - o, -deep / 2 - o, z + hh), P(wid / 2 + o, -deep / 2 - o, z + hh), P(wid / 2 + o, deep / 2 + o, z + hh), P(-wid / 2 - o, deep / 2 + o, z + hh)],
                  [P(-wid / 2, -0.05, z + hh + rise), P(wid / 2, -0.05, z + hh + rise), P(wid / 2, 0.05, z + hh + rise), P(-wid / 2, 0.05, z + hh + rise)]], roof)
        n = max(2, int(wid / 1.9))
        for fl in range(floors):
            for i in range(n):
                s_ = -wid / 2 + wid * (i + 0.5) / n
                lo, hi = (0.05, 2.3) if fl == 0 else (0.9, 2.2)
                q = [P(s_ - 0.5, deep / 2 + 0.06, z + 2.9 * fl + lo), P(s_ + 0.5, deep / 2 + 0.06, z + 2.9 * fl + lo),
                     P(s_ + 0.5, deep / 2 + 0.06, z + 2.9 * fl + hi), P(s_ - 0.5, deep / 2 + 0.06, z + 2.9 * fl + hi)]
                bm.faces.new([bm.verts.new(x) for x in q]).material_index = WOOD if fl == 0 else GL
            if fl:                                           # a wooden balcony
                zz = z + 2.9 * fl
                prism(bm, P(-wid / 2, deep / 2 + 0.7, zz + 0.9), P(wid / 2, deep / 2 + 0.7, zz + 0.9), 0.06, n=4, mat=WOOD)
                loft(bm, [[P(-wid / 2, deep / 2, t), P(wid / 2, deep / 2, t), P(wid / 2, deep / 2 + 0.75, t), P(-wid / 2, deep / 2 + 0.75, t)] for t in (zz - 0.15, zz)], WOOD)
                for i in range(int(wid / 0.4) + 1):
                    s_ = -wid / 2 + wid * i / int(wid / 0.4)
                    prism(bm, P(s_, deep / 2 + 0.7, zz), P(s_, deep / 2 + 0.7, zz + 0.9), 0.035, n=4, mat=WOOD)
        aw = RED if rng.random() < 0.5 else BLU
        q = [P(-wid / 2, deep / 2, z + 2.75), P(wid / 2, deep / 2, z + 2.75), P(wid / 2, deep / 2 + 1.1, z + 2.35), P(-wid / 2, deep / 2 + 1.1, z + 2.35)]
        bm.faces.new([bm.verts.new(x) for x in q]).material_index = aw
    # along the upper stairs (facing the way) and at the top of the village road
    st = terr.PATHS["stairs"][1]
    for k, (a, b) in enumerate(zip(st[3:], st[4:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        n = (-dy / L, dx / L)
        for t in (0.3, 0.78):
            u, v, z = (a[i] + (b[i] - a[i]) * t for i in range(3))
            house(u + n[0] * 6.0, v + n[1] * 6.0, z, (-n[0], -n[1]), rng.uniform(5, 7), rng.uniform(4.5, 5.5), rng.choice((1, 2, 2)), (k * 2 + int(t * 3)) % 6, TILE if rng.random() < 0.6 else TIN)
    for u, v, z, fl, col in ((60, -82, 20.0, 3, 3), (70, -66, 21.0, 2, 1), (24, 68, 24.0, 3, 0), (-24, 62, 24.0, 2, 2), (-105, 78, 29.0, 2, 0)):
        x, y = terr.w(u, v)
        house(u, v, H(x, y) + 0.2, (-u, -v), 9.0, 7.0, fl, col, TILE if u > 0 else TIN)
    pf.mesh_obj("village_shops", bm, mm)


def falls():
    """Thin falls down the wet walls, upstream of the church."""
    def fall_at(u, v0, sgn, width, name):
        # walk up the wall from the river, then lay the water a little proud of the rock
        pts = []
        for k in range(18, -1, -1):
            v = v0 + sgn * k * 2.4
            x, y = terr.w(u + math.sin(k * 1.3) * 0.8, v)
            d, s = terr.river(x, y)
            z = H(x, y)
            pts.append((x, y, z + 1.1))
        top = max(range(len(pts)), key=lambda i: pts[i][2])
        pts = pts[top:]
        clean = [pts[0]]
        for p in pts[1:]:
            if p[2] < clean[-1][2] - 0.6:
                clean.append(p)
        x, y = clean[-1][0], clean[-1][1]
        foot = float(terr.river_z(terr.river(x, y)[1])) + 0.5
        if clean[-1][2] > foot + 0.5:                     # the last strand drops into the river
            vs_ = np.arange(-60.0, 60.0, 0.5)
            vr = float(vs_[np.argmin(terr.river(*terr.w(u, vs_))[0])])
            x2, y2 = terr.w(u, vr + sgn * 7.0)
            foot = float(terr.river_z(terr.river(x2, y2)[1])) + 0.5
            clean.append((x2, y2, foot))
        if len(clean) > 2:
            pf.fall(clean, [width * (0.5 + 0.8 * i / len(clean)) for i in range(len(clean))], name)
    fall_at(-52.0, -6.0, -1, 1.7, "south wall fall")
    fall_at(-34.0, -4.0, 1, 1.0, "north wall fall")


def pilgrims():
    rng = random.Random(4)
    # the plaza and the bridge: small groups talking, facing each other, and people crossing both ways.
    # Nobody within 8 m of the street view's lens at (0, -29)
    spots = [(-5.6, -17.5), (-1.8, -14.6), (3.9, -18.2), (6.0, -13.0), (-6.2, -10.5), (1.2, -9.6), (5.2, -6.0), (-3.4, -4.6),
             (2.6, -2.9), (-6.0, -20.0), (0.4, -19.6), (-0.8, -6.8)]
    for cu, cv in spots:
        n = rng.randint(2, 5)
        for i in range(n):
            t = rng.uniform(-0.4, 0.4) + 2 * math.pi * i / n
            u, v = cu + 0.85 * math.cos(t), cv + 0.85 * math.sin(t)
            du, dv = cu - u, cv - v
            face = terr.BEAR + math.degrees(math.atan2(du, dv)) + rng.uniform(-25, 25)
            pf.stand(*W(u, v, 0.02)[:2], z=0.02, facing=face)
    for a, b, n in (((-7.0, -19.0), (6.5, -3.0), 5), ((6.5, -15.0), (-6.0, -2.5), 5), ((-7.0, -8.0), (7.0, -11.0), 4),
                    ((0.0, -40.0), (-1.5, -19.0), 6), ((2.0, -17.0), (1.0, -1.5), 4)):
        pf.walk([W(a[0], a[1], 0.02), W(b[0], b[1], 0.02)], n, 1.4)
    for name, n in (("stairs", 34), ("bank", 22), ("ledge", 16)):
        hw, pts = terr.PATHS[name]
        pf.walk([W(u, v, z + 0.05) for u, v, z in (pts[1:] if name == "stairs" else pts)], n, min(2.4, hw))


MEASURES = {"depth_church": church.DEPTH, "bridge_width": 2 * church.BW, "front_width": 2 * church.HW}


def build(mp):
    ground()
    river()
    church.church()
    church.bridge()
    pathways()
    houses()
    falls()
    vegetation(mp)
    pilgrims()
    return {"height": church.TOP}
