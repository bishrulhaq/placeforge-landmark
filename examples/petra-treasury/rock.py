"""The cliffs as one skin: a field that is positive inside the rock, turned into triangles (surface nets)."""
import math
import numpy as np
import canyon as C


def field(xs, ys, zs):
    """+ inside the rock, - in the air. Shape (len(xs), len(ys), len(zs))."""
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    d = C.dist(X, Y)
    top = C.rock_top(X, Y)
    base = C.floor_z(X, Y)
    u = X * C.R[0] + Y * C.R[1]                    # facade frame
    o = X * C.N[0] + Y * C.N[1]
    near = 1 - C.smooth(20.0, 34.0, np.hypot(u, o - 3.0))       # keep the rock round the facade where it was cut
    siq = C.smooth(34.0, 55.0, X) * (1 - C.smooth(16.0, 26.0, d))
    out = np.empty(X.shape + (len(zs),), np.float32)
    # the top: rounded back from the lip, domed, falling to the open country far from the canyon
    rise = 0.62 + 0.38 * C.smooth(0.0, 20.0, d)
    dome = 11.0 * np.abs(C.noise(X * 0.06, Y * 0.06, 0.0, 7) - 0.5) + 3.0 * np.abs(C.noise(X * 0.17, Y * 0.17, 0.0, 8) - 0.5)
    H = top * rise + dome - 6.0
    H = H * (1 - 0.82 * C.smooth(30.0, 70.0, d))
    for k, z in enumerate(zs):
        h = z - base
        # rounded upright buttresses and the deep splits between them
        a = C.noise(X * 0.11, Y * 0.11, h * 0.007, 11)
        flute = (1.0 - np.abs(2 * a - 1)) * 3.4 - 1.6
        b = C.noise(X * 0.31, Y * 0.31, h * 0.018, 12)
        flute += (1.0 - np.abs(2 * b - 1)) * 0.65 - 0.35
        split = C.noise(X * 0.085, Y * 0.085, h * 0.006, 13)
        flute += 4.5 * np.clip(1 - np.abs(split - 0.5) / 0.035, 0, 1)
        # beds: hard layers stand out, soft ones are cut back
        bed = C.noise(X * 0.02, Y * 0.02, h * 0.23 + 2.0 * C.noise(X * 0.04, Y * 0.04, 0.0, 14), 15)
        ledge = (bed - 0.5) * 3.6 + 1.3 * (C.noise(X * 0.05, Y * 0.05, h * 0.75, 18) - 0.5)
        fine = (C.noise(X * 0.6, Y * 0.6, h * 0.9, 16) - 0.5) * 0.3 * (1 - 0.85 * near)
        lean = 0.085 * np.maximum(h, 0.0) * (1 - siq) - 2.4 * siq * C.smooth(12.0, 45.0, h)      # the Siq closes overhead
        w = flute * (1 - 0.9 * near) + ledge * (1 - 0.85 * near) * (1 + 0.5 * siq) + fine + lean * (1 - near)
        w = np.where((siq > 0.5) & (h < 40.0), 0.9 + 0.03 * h + 0.22 * (w - 0.9 - 0.03 * h), w)            # the slot stays open to look through
        w = np.where(h < 2.2, np.maximum(w, -0.4), w)                                       # nothing juts into the path at head height
        v = np.minimum(d - w, H + base - z + (C.noise(X * 0.13, Y * 0.13, z * 0.13, 17) - 0.5) * 4.0)
        v = np.where(h < 0.0, np.minimum(d - 0.3, 5.0), v)
        # the recess the Treasury stands in: a flat back, side walls that splay outward, a flat head
        half = 13.3 + np.clip(o, 0.0, 8.0) * 0.22
        cut = np.minimum(np.minimum(half - np.abs(u), o + 1.3), np.minimum(43.2 - z + 1.2 * C.smooth(0.0, 5.0, o), 9.0 - o))
        v = np.minimum(v, -cut)
        # the hood of rock left standing out over the recess
        hood = np.minimum(np.minimum(half + 0.9 - np.abs(u), o + 1.3), np.minimum(3.0 + 2.1 * np.clip(1 - (u / 15.5) ** 2, 0, 1) + 1.6 * (C.noise(X * 0.22, Y * 0.22, z * 0.3, 21) - 0.5) - o,
                          np.minimum(z - 43.2 - 0.25 * np.maximum(o, 0.0), 47.5 - z + 5.0 * (C.noise(X * 0.15, Y * 0.15, 0.0, 22) - 0.3) - 0.9 * np.maximum(o - 2.5, 0.0))))
        v = np.maximum(v, hood)
        # the rooms behind the portico and the chambers
        hall = np.minimum(np.minimum(8.6 - np.abs(u), np.minimum(o + 7.6, -0.6 - o)), 14.2 - z)
        v = np.minimum(v, -hall)
        out[:, :, k] = v
    return out


def nets(xs, ys, zs, f, drop=None):
    """Surface nets over the grid. Returns vertices (n, 3) and quads (m, 4), wound to face the air.
    drop(x, y): quads whose centre it marks are left out (a finer mesh covers them)."""
    nx, ny, nz = f.shape
    s = f > 0
    cell = np.zeros((nx - 1, ny - 1, nz - 1, 3))
    cnt = np.zeros((nx - 1, ny - 1, nz - 1), np.int16)
    axes = (np.asarray(xs, float), np.asarray(ys, float), np.asarray(zs, float))
    quads = []
    for ax in range(3):
        a = [slice(None)] * 3
        b = [slice(None)] * 3
        a[ax], b[ax] = slice(0, -1), slice(1, None)
        cross = s[tuple(a)] != s[tuple(b)]
        idx = np.argwhere(cross)
        if not len(idx):
            continue
        i2 = idx.copy()
        i2[:, ax] += 1
        f0 = f[tuple(idx.T)].astype(float)
        f1 = f[tuple(i2.T)].astype(float)
        t = f0 / (f0 - f1)
        p = np.stack([axes[k][idx[:, k]] for k in range(3)], 1)
        p[:, ax] += t * (axes[ax][i2[:, ax]] - axes[ax][idx[:, ax]])
        o1, o2 = (ax + 1) % 3, (ax + 2) % 3
        shape = cell.shape[:3]
        for d1 in (0, 1):
            for d2 in (0, 1):
                c = idx.copy()
                c[:, o1] -= d1
                c[:, o2] -= d2
                ok = np.all((c >= 0) & (c < shape), 1)
                np.add.at(cell, tuple(c[ok].T), p[ok])
                np.add.at(cnt, tuple(c[ok].T), 1)
        ok = (idx[:, o1] >= 1) & (idx[:, o1] < shape[o1]) & (idx[:, o2] >= 1) & (idx[:, o2] < shape[o2])
        idx, solid = idx[ok], s[tuple(idx[ok].T)]
        corner = []
        for d1, d2 in ((1, 1), (0, 1), (0, 0), (1, 0)):
            c = idx.copy()
            c[:, o1] -= d1
            c[:, o2] -= d2
            corner.append(c)
        q = np.stack([np.ravel_multi_index(tuple(c.T), shape) for c in corner], 1)
        q[~solid] = q[~solid, ::-1]
        quads.append(q)
    q = np.concatenate(quads)
    used, q = np.unique(q, return_inverse=True)
    q = q.reshape(-1, 4)
    ijk = np.unravel_index(used, cell.shape[:3])
    v = cell[ijk] / cnt[ijk][:, None]
    if drop is not None:
        c = v[q].mean(1)
        q = q[~drop(c[:, 0], c[:, 1])]
        used, q = np.unique(q, return_inverse=True)
        v, q = v[used], q.reshape(-1, 4)
    return v, q
