"""Sculpts the Great Sphinx as a signed distance field and writes it as one smooth mesh, sphinx_mesh.npz, which sphinx.py loads.
Run with any Python that has numpy (no Blender):   python3 sphinx_sculpt.py  [--preview OUTDIR]  [--voxel 0.13]
Own frame: metres, +x forward (east), +y north, +z up from the floor of the Sphinx ditch.
Outline measured off the reference photos: profile of the head from refs/cc_77 and cc_80, front from cc_02 and cc_94, body,
haunches, tail and paws from cc_73, cc_75, cc_78 and cc_86. Overall 72.6 m long, 20.2 m high, 19 m wide; face 4.45 m wide,
chin to crown 5.9 m (Lehner's survey figures). Everything else is read off the photos and is an estimate."""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BIG = 9.0


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


H = float(arg("--voxel", 0.13))
LO = np.array([-37.4, -11.0, -1.2])
HI = np.array([38.6, 11.0, 21.0])
AX = [np.arange(LO[i], HI[i] + H, H, dtype=np.float32) for i in range(3)]
D = np.full([len(a) for a in AX], BIG, dtype=np.float32)


def smooth(a, b, x):
    k = np.clip((x - a) / (b - a), 0.0, 1.0)
    return k * k * (3 - 2 * k)


def interp(x, pts):
    xs, ys = zip(*pts)
    return np.interp(x, xs, ys).astype(np.float32)


def box_slices(lo, hi, pad=1.6):
    s = []
    for i in range(3):
        a = max(int((lo[i] - pad - LO[i]) / H), 0)
        b = min(int((hi[i] + pad - LO[i]) / H) + 2, len(AX[i]))
        s.append(slice(a, b))
    return tuple(s)


def add(fn, lo, hi, k=0.3, sub=False):
    """Smooth union (or smooth subtraction) of the primitive fn(X, Y, Z) evaluated in its box."""
    s = box_slices(lo, hi)
    X, Y, Z = np.ix_(AX[0][s[0]], AX[1][s[1]], AX[2][s[2]])
    d = np.asarray(fn(X, Y, Z), dtype=np.float32)
    a = D[s]
    if sub:
        b = -d
        h = np.maximum(k - np.abs(a - b), 0.0) / max(k, 1e-6)
        D[s] = np.maximum(a, b) + h * h * k * 0.25
    else:
        h = np.maximum(k - np.abs(a - d), 0.0) / max(k, 1e-6)
        D[s] = np.minimum(a, d) - h * h * k * 0.25


def rmax(k, *ds):
    """Intersection with rounded edges of radius about k."""
    out = ds[0]
    for d in ds[1:]:
        h = np.maximum(k - np.abs(out - d), 0.0) / max(k, 1e-6)
        out = np.maximum(out, d) + h * h * k * 0.25
    return out


def ellipsoid(c, r, k=0.4):
    def f(X, Y, Z):
        q = np.sqrt(((X - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + ((Z - c[2]) / r[2]) ** 2)
        return (q - 1.0) * min(r)
    add(f, [c[i] - r[i] for i in range(3)], [c[i] + r[i] for i in range(3)], k)


def rbox(x0, x1, y0, y1, z0, z1, r=0.4, k=0.3):
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    e = ((x1 - x0) / 2 - r, (y1 - y0) / 2 - r, (z1 - z0) / 2 - r)

    def f(X, Y, Z):
        qx, qy, qz = np.abs(X - c[0]) - e[0], np.abs(Y - c[1]) - e[1], np.abs(Z - c[2]) - e[2]
        out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
        return out + np.minimum(np.maximum(np.maximum(qx, qy), qz), 0) - r
    add(f, (x0, y0, z0), (x1, y1, z1), k)


def capsule(p, q, r0, r1, k=0.3):
    p, q = np.array(p, np.float32), np.array(q, np.float32)
    d = q - p

    def f(X, Y, Z):
        px, py, pz = X - p[0], Y - p[1], Z - p[2]
        t = np.clip((px * d[0] + py * d[1] + pz * d[2]) / float(d @ d), 0, 1)
        return np.sqrt((px - t * d[0]) ** 2 + (py - t * d[1]) ** 2 + (pz - t * d[2]) ** 2) - (r0 + (r1 - r0) * t)
    m = max(r0, r1)
    add(f, np.minimum(p, q) - m, np.maximum(p, q) + m, k)


# ------------------------------------------------------------------------------------------------------------ noise
def _hash(ix, iy, iz):
    n = (ix * 374761393 + iy * 668265263 + iz * 1274126177) & 0x7FFFFFFF
    n = ((n ^ (n >> 13)) * 1103515245) & 0x7FFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF).astype(np.float32) / 65535.0


def noise(x, y, z):
    ix, iy, iz = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fy, fz = (x - ix).astype(np.float32), (y - iy).astype(np.float32), (z - iz).astype(np.float32)
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                r = r + (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz) * _hash(ix + dx, iy + dy, iz + dz)
    return r


# ------------------------------------------------------------------------------------------------------------- body
def body():
    # the long back: rounded cross sections along x (half width, height of the back)
    W = [(-34.6, 3.5), (-33, 5.8), (-30, 7.5), (-26, 8.1), (-22, 7.8), (-18, 6.6), (-12, 5.6), (-5, 5.0), (2, 5.0), (8, 5.4),
         (13, 5.9), (17, 5.7), (19.5, 5.0), (21.0, 4.2), (22.0, 3.0)]
    T = [(-34.6, 4.5), (-33, 7.8), (-30, 10.8), (-26, 12.5), (-22, 12.3), (-18, 11.3), (-12, 10.6), (-5, 10.2), (2, 10.5), (8, 10.8),
         (13, 11.6), (17, 11.8), (19.5, 11.0), (21.0, 9.0), (22.0, 6.0)]

    def f(X, Y, Z):
        w, t = interp(X, W), interp(X, T)
        # the back rises and falls: the rock is not ruled level
        t = t + 0.55 * np.sin(X * 0.47) * np.sin(X * 0.19 + 1.0) + 0.35 * (noise(X * 0.35, Y * 0.35, X * 0 + 2.0) - 0.5)
        u = np.clip(Z / t, 0, 1)
        wz = w * (1.0 - 0.28 * u ** 2.4)
        d = rmax(2.6, np.abs(Y) - wz, Z - t)
        return rmax(1.4, d, -34.8 - X, X - 22.2, -1.0 - Z)
    add(f, (-35, -8.6, -1), (22.5, 8.6, 13), 0.5)
    # chest: the broad apron under the head, seen from the front
    CW = [(0, 6.6), (3, 6.3), (5.5, 6.0), (7.5, 5.6), (9.5, 4.9), (11, 4.3), (12.2, 3.2)]
    CF = [(0, 23.6), (3, 23.3), (5.5, 22.6), (7.5, 22.2), (9.5, 22.0), (11, 21.6), (12.2, 20.6)]

    def chest(X, Y, Z):
        w, xf = interp(Z, CW), interp(Z, CF)
        xf = xf - 2.2 * np.clip(np.abs(Y) / w, 0, 1) ** 2.6
        return rmax(1.0, np.abs(Y) - w, X - xf, 12.0 - X, Z - 12.2, -1.0 - Z)
    add(chest, (12, -6.8, -1), (23.8, 6.8, 12.3), 0.9)
    # haunches: the rounded drum of the rump and the two thighs
    ellipsoid((-27.0, 0.0, 5.5), (8.2, 8.3, 7.3), 0.7)
    for s in (-1, 1):
        ellipsoid((-24.0, s * 6.2, 4.8), (7.0, 3.3, 6.6), 0.8)
        ellipsoid((-22.6, s * 7.55, 4.0), (4.6, 1.75, 4.9), 0.12)
        # folded hind paw along the flank, toes forward
        rbox(-27.5, -13.8, min(s * 6.8, s * 9.2), max(s * 6.8, s * 9.2), -1.0, 2.7, 0.9, 0.35)
        for k in (-1, 0, 1):
            capsule((-14.6, s * 8.25 + k * 0.72, 0.6), (-13.0, s * 8.25 + k * 0.72, 0.4), 0.55, 0.45, 0.12)
        # restored facing low on the flanks, and the two shrine blocks built against the south and north sides
        rbox(-17.0, 16.0, min(s * 3.0, s * 5.6), max(s * 3.0, s * 5.6), -1.0, 4.4, 1.3, 0.5)
        for x0, x1, yy, zz in ((-15.5, -9.0, 6.1, 2.2), (-9.3, -3.2, 5.8, 3.1), (2.4, 8.0, 6.0, 1.7), (12.4, 17.5, 6.3, 2.4)):
            rbox(x0, x1, min(s * 4.5, s * yy), max(s * 4.5, s * yy), -1.0, zz, 0.3, 0.15)
        rbox(-4.0, 3.0, min(s * 5.0, s * 7.0), max(s * 5.0, s * 7.0), -1.0, 2.6, 0.25, 0.1)
        rbox(7.5, 13.0, min(s * 5.0, s * 6.9), max(s * 5.0, s * 6.9), -1.0, 3.6, 0.25, 0.1)
        # front leg: shoulder inside the chest, then the long paw on the floor with four toes
        capsule((11.0, s * 4.6, 5.0), (20.5, s * 5.1, 2.0), 2.4, 1.7, 1.0)

        def paw(X, Y, Z, s=s):
            yc = Y - s * 5.15
            top = interp(X, [(18, 4.0), (22, 3.5), (28, 3.1), (33, 2.9), (35, 2.75), (36.4, 2.3), (37.2, 1.5)])
            hw = interp(X, [(18, 1.75), (30, 1.7), (33, 1.85), (37.2, 1.85)])
            toe = np.abs(np.cos(np.clip(yc / 0.93, -2, 2) * np.pi))           # 1 on a toe's crest, 0 in the gaps
            front = 36.35 + 0.85 * np.sqrt(toe)
            d = rmax(0.75, np.abs(yc) - hw, Z - top, X - front, 18.0 - X, -1.0 - Z)
            # grooves between the toes, on the last 3.4 m
            gap = np.minimum(np.abs(np.abs(yc) - 0.93), np.abs(yc))
            g = np.exp(-(gap / 0.12) ** 2) * smooth(33.4, 34.6, X) * smooth(1.0, 2.0, Z)
            return d + 0.17 * g
        add(paw, (18, s * 5.15 - 2, -1), (37.5, s * 5.15 + 2, 4.2), 0.25)
        rbox(20.0, 24.2, min(s * 6.4, s * 7.7), max(s * 6.4, s * 7.7), -1.0, 2.1, 0.3, 0.15)
    # the tail: round the back of the rump and up over the south thigh
    path = [(-22.0, 9.0, 1.1), (-29.0, 8.6, 1.1), (-33.4, 6.0, 1.1), (-35.3, 0.0, 1.1), (-33.6, -6.0, 1.1), (-30.0, -8.8, 1.3),
            (-27.0, -9.0, 2.6), (-25.0, -8.7, 4.6), (-23.0, -8.4, 5.2)]
    for i, (a, b) in enumerate(zip(path, path[1:])):
        capsule(a, b, 1.15 if i < 5 else 0.95, 1.15 if i < 4 else 0.9, 0.2)


def beds():
    """The body's soft limestone: thin uneven beds that stick out or are eaten back, changing depth along their length and
    fading out, with upright cracks, collapsed patches and pitted skin (refs cc_02, cc_73, cc_94)."""
    s = box_slices((-35.5, -10, 2.0), (23.8, 10, 13.5), 0.5)
    X, Y, Z = np.ix_(AX[0][s[0]], AX[1][s[1]], AX[2][s[2]])
    near = np.nonzero(np.abs(D[s]) < 1.1)
    x, y, z = X.ravel()[near[0]], Y.ravel()[near[1]], Z.ravel()[near[2]]
    zz = z + 0.8 * (noise(x * 0.11, y * 0.11, z * 0.05) - 0.5) + 0.3 * (noise(x * 0.5, y * 0.5, z * 0.2) - 0.5)
    # beds 0.25 to 0.95 m thick, no two alike; + stands out, - is eaten back
    rng = np.random.default_rng(12)
    edges, off = [3.2], [0.0]
    while edges[-1] < 13.0:
        t = float(rng.uniform(0.25, 0.95))
        v = float(rng.uniform(0.08, 0.30)) * (1 if len(off) % 2 else -1) * float(rng.choice((0.4, 1.0, 1.3)))
        edges.append(edges[-1] + t)
        off.append(v)
    edges, off = np.array(edges, np.float32), np.array(off[1:] + [0.0], np.float32)
    n = np.clip(np.searchsorted(edges, zz) - 1, 0, len(off) - 1)
    lo, hi = edges[n], edges[np.minimum(n + 1, len(edges) - 1)]
    face = off[n] * np.clip((zz - lo) / 0.14, 0, 1) * np.clip((hi - zz) / 0.14, 0, 1)
    # each bed has its own depth along its length, and fades out altogether in places
    run = noise(x * 0.23 + n * 7.3, y * 0.23 + n * 3.1, n * 1.7 + 0.5)
    face = face * np.clip((run - 0.28) * 3.2, 0.0, 1.5)
    chest = smooth(11.0, 16.0, x) * (np.abs(y) < 7.0)
    # the haunches are cased in restored courses up to about 9 m: beds only above that there
    amp = 1.0 - (1.0 - smooth(-20.0, -15.0, x)) * (1.0 - smooth(8.6, 9.8, z)) * 0.92
    amp *= smooth(3.6, 5.0, z) * (1.0 - 0.6 * ((x > 22.8) | (np.abs(y) > 8.8)))
    amp *= 1.0 - 0.62 * chest
    amp *= 1.0 - 0.75 * chest * (1.0 - smooth(5.6, 7.0, z))          # the lower chest is faced with new blocks
    # upright cracks: thin wandering sheets, only in some places
    c1 = np.exp(-((noise(x * 0.42, y * 0.42, z * 0.07) - 0.5) / 0.022) ** 2)
    crack = c1 * smooth(0.45, 0.62, noise(x * 0.17 + 9, y * 0.17, z * 0.24))
    # collapsed patches: a piece of a few beds has fallen out
    fall = smooth(0.66, 0.76, noise(x * 0.42 + 4, y * 0.42 + 8, z * 0.62))
    rough = (noise(x * 0.8, y * 0.8, z * 1.3) - 0.5) * 0.30 + (noise(x * 2.1, y * 2.1, z * 3.0) - 0.5) * 0.12
    pits = np.maximum(noise(x * 1.5 + 3, y * 1.5, z * 2.4) - 0.68, 0.0) * 0.9
    low = np.clip(smooth(3.6, 5.0, z), 0.12, 1.0)
    d = D[s]
    d[near] -= amp * (face * 1.2 - 0.20 * crack - (0.38 - 0.16 * chest) * fall) - (rough + pits * (amp > 0.5)) * low


# ------------------------------------------------------------------------------------------------------------- head
FACE_W = [(14.3, 0.75), (14.6, 1.35), (15.0, 1.75), (15.6, 2.05), (16.5, 2.22), (17.6, 2.28), (18.6, 2.22), (19.3, 2.05)]
FACE_P = [(14.3, 21.7), (14.65, 22.4), (14.95, 22.3), (15.45, 22.3), (16.0, 22.15), (16.6, 21.95), (17.3, 21.75), (17.9, 21.7),
          (18.4, 21.65), (18.85, 21.5), (19.3, 21.05)]


def face_x(y, z):
    """How far forward the skin of the face stands at (y, z)."""
    ay = np.abs(y)
    f = interp(z, FACE_P) - 1.55 * np.clip(ay / 2.4, 0, 1.2) ** 2.4

    def g(d, s):
        return np.exp(-(d / s) ** 2)
    ex, ez = (ay - 1.05) / 0.72, z - 17.72
    f = f - 0.46 * np.exp(-(ex ** 2 + (ez / 0.42) ** 2) ** 2)                                        # eye socket
    f = f + 0.36 * np.exp(-(((ay - 1.05) / 0.50) ** 2 + (ez / 0.19) ** 2) ** 2)                       # eyeball
    f = f + 0.20 * g(z - (17.99 - 0.22 * ex ** 2), 0.085) * (np.abs(ex) < 1.05)                       # upper lid
    f = f + 0.11 * g(z - (17.47 + 0.10 * ex ** 2), 0.075) * (np.abs(ex) < 1.0)                        # lower lid
    f = f + 0.11 * g(z - 17.72, 0.09) * smooth(1.6, 1.75, ay) * (1 - smooth(2.05, 2.3, ay))          # painted-line ridge to the temple
    f = f + 0.30 * g(z - (18.36 - 0.16 * (ay - 1.0) ** 2), 0.17) * smooth(0.15, 0.45, ay) * (1 - smooth(1.9, 2.3, ay))   # brow
    nose_w = interp(z, [(16.0, 0.62), (17.0, 0.40), (17.9, 0.27), (18.5, 0.36)])
    bridge = smooth(17.0, 17.45, z) * (1 - smooth(18.15, 18.55, z))
    f = f + 0.44 * np.exp(-(y / nose_w) ** 4) * bridge                                                # what is left of the bridge
    broken = smooth(15.95, 16.15, z) * (1 - smooth(16.95, 17.2, z)) * (1 - smooth(0.52, 0.75, ay))
    f = f + broken * (-0.06 + 0.16 * (noise(y * 2.6, z * 2.6, z * 0 + 1.5) - 0.55))                    # the broken nose, a rough scar
    f = f - 0.22 * g(np.sqrt((ay - 0.38) ** 2 + (z - 16.05) ** 2), 0.16) * np.where(y > 0, 1.0, 0.55)  # nostrils, one half gone
    # the two chisel cuts that took the nose off: one driven down from the bridge, one up under the nostril
    f = f - 0.13 * g(y - 0.10 - 0.22 * (z - 16.6), 0.09) * smooth(16.25, 16.45, z) * (1 - smooth(17.15, 17.4, z))
    f = f - 0.14 * g(z - 16.12 - 0.20 * y, 0.09) * (1 - smooth(0.45, 0.75, ay))
    # cheeks eaten unevenly, the south one (the viewer's left) more
    cheek = smooth(0.7, 1.1, ay) * (1 - smooth(1.9, 2.3, ay)) * smooth(15.2, 15.7, z) * (1 - smooth(17.0, 17.4, z))
    eat = np.maximum(noise(y * 1.7 + 4, z * 1.7, z * 0 + 3.5) - 0.45, 0.0)
    f = f - cheek * eat * np.where(y < 0, 0.62, 0.28)
    f = f - 0.09 * g(z - (16.55 - 0.75 * (ay - 0.55)), 0.1) * smooth(0.55, 0.75, ay) * (1 - smooth(1.35, 1.6, ay))        # fold beside the nose
    lips = 1 - smooth(0.85, 1.25, ay)
    curve = 0.07 * (ay / 1.15) ** 2 + 0.07 * np.clip(y / 1.1, -1, 1) + 0.05 * (noise(y * 2.2, z * 0, z * 0 + 6.5) - 0.5)   # not level
    f = f + 0.27 * g(z - (15.72 - 0.4 * curve), 0.17) * lips                                          # upper lip
    f = f - 0.24 * g(z - (15.44 + curve), 0.075) * (1 - smooth(1.1, 1.35, ay))                        # the line of the mouth
    f = f + 0.23 * g(z - (15.18 + curve), 0.16) * (1 - smooth(0.7, 1.15, ay)) * np.where(y < -0.2, 0.65, 1.0)   # lower lip, worn one side
    f = f - 0.10 * g(z - 14.93, 0.1) * (1 - smooth(0.6, 1.0, ay))
    f = f + 0.14 * g(np.sqrt((ay / 1.4) ** 2 + ((z - 14.68) / 0.55) ** 2), 0.7)                       # chin
    f = f + 0.16 * np.exp(-(((ay - 1.45) / 0.55) ** 2 + ((z - 16.75) / 0.65) ** 2))                   # cheek bones
    f = f - 0.07 * g(z - 16.42, 0.06) - 0.05 * g(z - 14.86, 0.05)                                     # open joints in the rock
    f = f + 0.11 * smooth(18.82, 18.9, z) * (1 - smooth(19.22, 19.3, z))                              # the headband
    return f.astype(np.float32)


NEMES_W = [(14.7, 4.95), (15.3, 5.2), (16.0, 4.9), (17.0, 4.3), (18.0, 3.7), (18.9, 3.2), (19.5, 2.75), (19.9, 2.2), (20.15, 1.35), (20.3, 0.2)]
NEMES_B = [(14.7, 13.0), (15.3, 12.8), (16.0, 12.8), (16.6, 13.05), (17.3, 13.7), (18.4, 14.45), (19.1, 15.35), (19.75, 16.6), (20.2, 18.4), (20.3, 19.0)]


def head():
    # neck: thin under the chin, spreading into the shoulders
    NW = [(10.0, 3.7), (11.3, 3.0), (12.4, 2.0), (13.3, 1.75), (14.2, 1.95), (15.2, 2.0)]
    NF = [(10.0, 21.4), (11.3, 21.3), (12.4, 20.6), (13.3, 20.45), (14.2, 21.05), (15.2, 20.6)]

    def neck(X, Y, Z):
        w, xf = interp(Z, NW), interp(Z, NF)
        xf = xf - 1.3 * np.clip(np.abs(Y) / w, 0, 1) ** 2
        return rmax(0.8, np.abs(Y) - w, X - xf, 14.2 - X, Z - 15.3, 9.8 - Z)
    add(neck, (14, -3.8, 9.8), (21.6, 3.8, 15.3), 0.7)
    # what is left of the headcloth below the wings: a broad worn block round the back of the neck, with a sharp front edge
    BW = [(10.6, 4.3), (12.0, 3.55), (13.4, 3.45), (14.4, 3.85), (15.4, 4.15)]
    BB = [(10.6, 12.4), (12.0, 13.3), (13.4, 13.5), (14.4, 13.2), (15.4, 13.0)]

    def block(X, Y, Z):
        w, xb = interp(Z, BW), interp(Z, BB)
        return rmax(0.45, np.abs(Y) - w, xb - X, X - 17.7 - 0.25 * smooth(2.0, 3.5, np.abs(Y)), Z - 15.45, 10.6 - Z)
    add(block, (12.4, -4.4, 10.6), (18, 4.4, 15.5), 0.35)
    for s in (-1, 1):                               # stubs of the two lappets falling onto the chest
        def lappet(X, Y, Z, s=s):
            xf = interp(Z, [(9.6, 22.0), (11.0, 21.3), (12.4, 19.9), (13.6, 19.0)])
            return rmax(0.3, np.abs(Y - s * 2.9) - interp(Z, [(9.6, 1.0), (13.6, 0.75)]), X - xf, 16.5 - X, Z - 13.6, 9.6 - Z)
        add(lappet, (16.5, s * 2.9 - 1.1, 9.6), (22.1, s * 2.9 + 1.1, 13.6), 0.3)

    def nemes(X, Y, Z):
        ay = np.abs(Y)
        w = interp(Z, NEMES_W) * (1.0 - 0.36 * smooth(0.0, 1.0, (16.2 - X) / 3.4))
        xb = interp(Z, NEMES_B)
        wing = 18.75 - 0.42 * np.maximum(ay - 2.3, 0.0)                              # the wings face forward, swept back a little
        brow = interp(Z, [(18.5, 20.9), (18.9, 21.35), (19.4, 21.1), (19.9, 20.6), (20.2, 19.6), (20.3, 19.0)]) - 2.3 * np.clip(ay / 3.0, 0, 1.3) ** 3
        xf = np.where(Z > 18.75, np.maximum(brow, wing), wing)
        zb = 15.28 - 0.55 * smooth(2.6, 4.6, ay) * smooth(14.5, 17.0, X)
        d = rmax(0.28, ay - w, xb - X, X - xf, zb - Z, Z - 20.22)
        # pleats across the wings, and the broad raised stripes that run back and down over the crown and sides
        pleat = np.cos(Z * 2 * np.pi / 0.44) * smooth(0.6, 0.3, xf - X) * smooth(2.3, 2.7, ay) * (Z < 18.9)
        ph = ((Z - 0.30 * X) / 1.15) % 1.0
        stripe = smooth(0.04, 0.24, ph) * smooth(0.68, 0.48, ph) * smooth(0.6, 1.4, xf - X)
        lines = np.cos((Y * 2 * np.pi) / 0.34) * smooth(19.0, 19.5, Z) * smooth(1.6, 0.6, xf - X) * (ay < 2.4)
        return d + 0.055 * pleat - 0.11 * stripe + 0.03 * lines
    add(nemes, (12.6, -5.3, 14.6), (22, 5.3, 20.3), 0.12)
    # the skull behind the face
    ellipsoid((18.3, 0.0, 17.1), (2.5, 2.15, 2.8), 0.25)

    def face(X, Y, Z):
        w = interp(Z, FACE_W)
        return rmax(0.55, (X - fx) * 0.85, np.abs(Y) - w, 18.0 - X, 14.32 - Z, Z - 19.35)
    lo, hi = (18, -2.4, 14.3), (22.9, 2.4, 19.4)
    s = box_slices(lo, hi)
    Yg, Zg = np.meshgrid(AX[1][s[1]], AX[2][s[2]], indexing="ij")
    fx = face_x(Yg, Zg)[None, :, :]
    add(face, lo, hi, 0.18)
    # ears: broad, flat to the front, with a hollow and a lobe
    for sg in (-1, 1):
        ellipsoid((18.95, sg * 2.62, 17.75), (0.50, 0.66, 1.12), 0.15)
        ellipsoid((18.9, sg * 2.34, 16.75), (0.42, 0.40, 0.45), 0.2)

        def hollow(X, Y, Z, sg=sg):
            q = np.sqrt(((X - 19.55) / 0.42) ** 2 + ((Y - sg * 2.66) / 0.33) ** 2 + ((Z - 17.95) / 0.66) ** 2)
            return (q - 1.0) * 0.33
        add(hollow, (19.1, sg * 2.66 - 0.4, 17.2), (20.0, sg * 2.66 + 0.4, 18.7), 0.1, sub=True)
        capsule((19.45, sg * 2.45, 17.3), (19.3, sg * 2.62, 17.75), 0.14, 0.1, 0.1)
    # the stump of the cobra over the brow
    capsule((21.25, 0.0, 19.0), (21.0, 0.0, 19.75), 0.3, 0.2, 0.15)
    capsule((20.7, 0.0, 19.9), (19.2, 0.0, 20.15), 0.22, 0.15, 0.2)


def weather_head():
    s = box_slices((12.4, -5, 9.6), (23, 5, 20.4), 0.3)
    X, Y, Z = np.ix_(AX[0][s[0]], AX[1][s[1]], AX[2][s[2]])
    near = np.nonzero(np.abs(D[s]) < 0.6)
    x, y, z = X.ravel()[near[0]], Y.ravel()[near[1]], Z.ravel()[near[2]]
    d = D[s]
    low = 1.0 - smooth(14.4, 15.4, z)               # neck and shoulders are deeply eaten, the face only pocked
    amp = 0.07 + 0.24 * low
    r = (noise(x * 1.1, y * 1.1, z * 1.9) - 0.5) * amp + (noise(x * 3.1, y * 3.1, z * 3.1) - 0.5) * (0.04 + 0.1 * low)
    off = interp(z + 0.3 * (noise(x * 0.3, y * 0.3, z * 0.1) - 0.5),
                 [(9.8, 0.0), (10.4, 0.25), (11.0, -0.2), (11.7, 0.22), (12.4, -0.12), (13.1, 0.1), (13.7, -0.12), (14.2, 0.0)])
    d[near] += r - off * (x < 19.8)


# ----------------------------------------------------------------------------------------------------- surface nets
def surface_nets(F):
    """One vertex in every cell the surface passes through, at the mean of its edge crossings; one quad for every grid edge
    with a sign change. Smooth, closed, no lookup tables."""
    inside = F < 0
    nx, ny, nz = F.shape
    acc = None
    cells = (nx - 1, ny - 1, nz - 1)
    cnt = np.zeros(cells, np.uint8)
    acc = np.zeros(cells + (3,), np.float32)
    quads = []
    for ax in range(3):
        a = [slice(None)] * 3
        b = [slice(None)] * 3
        a[ax], b[ax] = slice(0, -1), slice(1, None)
        cross = np.nonzero(inside[tuple(a)] != inside[tuple(b)])
        i = np.stack(cross, 1)
        j = i.copy()
        j[:, ax] += 1
        v0, v1 = F[i[:, 0], i[:, 1], i[:, 2]], F[j[:, 0], j[:, 1], j[:, 2]]
        p = i.astype(np.float32)
        p[:, ax] += v0 / (v0 - v1)
        u, v = (ax + 1) % 3, (ax + 2) % 3
        keep = (i[:, u] > 0) & (i[:, v] > 0) & (i[:, u] < F.shape[u] - 1) & (i[:, v] < F.shape[v] - 1)
        i, p, v0 = i[keep], p[keep], v0[keep]
        ring = []
        for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0)):
            c = i.copy()
            c[:, u] -= du
            c[:, v] -= dv
            idx = (c[:, 0], c[:, 1], c[:, 2])
            np.add.at(cnt, idx, 1)
            np.add.at(acc, idx, p)
            ring.append(np.ravel_multi_index(idx, cells))
        q = np.stack(ring, 1)
        q[v0 >= 0] = q[v0 >= 0][:, ::-1]
        quads.append(q)
    q = np.concatenate(quads)
    used, q = np.unique(q, return_inverse=True)
    q = q.reshape(-1, 4)
    k = np.unravel_index(used, cells)
    verts = acc[k] / cnt[k][:, None]
    verts = LO + verts * H
    return verts.astype(np.float32), q.astype(np.int32)


# ---------------------------------------------------------------------------------------------------------- preview
def preview(outdir):
    """Ray-march the field from the sides of the reference photos, so the outline can be compared without Blender."""
    from PIL import Image
    os.makedirs(outdir, exist_ok=True)

    def sample(p):
        g = (p - LO) / H
        g = np.clip(g, 0, np.array(D.shape) - 1.001)
        i = g.astype(np.int32)
        f = (g - i).astype(np.float32)
        r = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    r = r + D[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz] * (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
        return r
    views = {"side_south": ((5, -120, 9), (2, 0, 9), 62, 1400, 560), "side_north": ((5, 120, 9), (2, 0, 9), 62, 1400, 560),
             "front": ((100, 0, 6), (20, 0, 10), 100, 800, 800), "three_q": ((75, -45, 8), (10, 0, 9), 60, 1200, 800),
             "head_side": ((19, -45, 14), (18, 0, 16), 150, 900, 800), "head_front": ((62, -3, 13), (20, 0, 15.5), 130, 800, 800),
             "head_3q": ((48, -22, 12), (19, 0, 16), 110, 900, 800), "rear": ((-70, -40, 28), (-20, 0, 5), 55, 900, 640)}
    sun = np.array((0.55, -0.55, 0.63))
    sun /= np.linalg.norm(sun)
    only = arg("--views")
    for name, (frm, to, lens, w, h) in views.items():
        if only and name not in only.split(","):
            continue
        frm, to = np.array(frm, float), np.array(to, float)
        fwd = (to - frm) / np.linalg.norm(to - frm)
        right = np.cross(fwd, (0, 0, 1))
        right /= np.linalg.norm(right)
        up = np.cross(right, fwd)
        f = lens / 36.0 * w
        u, v = np.meshgrid(np.arange(w) - w / 2 + 0.5, h / 2 - np.arange(h) - 0.5)
        rd = (fwd * f + right * u[..., None] + up * v[..., None]).reshape(-1, 3)
        rd /= np.linalg.norm(rd, axis=1)[:, None]
        t1 = (LO - frm) / rd
        t2 = (HI - frm) / rd
        near = np.minimum(t1, t2).max(1)
        far = np.maximum(t1, t2).min(1)
        t = np.maximum(near, 0)
        live = np.nonzero(far > t)[0]
        hit = np.zeros(len(rd), bool)
        for _ in range(500):
            if not len(live):
                break
            d = sample(frm + rd[live] * t[live, None])
            done = d < 0.02
            hit[live[done]] = True
            t[live] += np.clip(d * 0.55, 0.03, 2.0)
            live = live[~done & (t[live] < far[live])]
        img = np.tile(np.array((150, 180, 215), np.float32), (len(rd), 1))
        ids = np.nonzero(hit)[0]
        p = frm + rd[ids] * t[ids, None]
        e = 0.09
        n = np.stack([sample(p + d) - sample(p - d) for d in np.eye(3) * e], 1)
        n /= np.maximum(np.linalg.norm(n, axis=1)[:, None], 1e-9)
        lit = np.maximum(n @ sun, 0)
        sh = np.ones(len(ids))
        ts = np.full(len(ids), 0.35)
        lv = np.arange(len(ids))
        for _ in range(60):
            d = sample(p[lv] + sun * ts[lv, None])
            done = d < 0.0
            sh[lv[done]] = 0.0
            ts[lv] += np.clip(d, 0.15, 2.0)
            lv = lv[~done & (ts[lv] < 30)]
            if not len(lv):
                break
        col = np.array((226, 190, 135)) * (0.30 + 0.15 * (n[:, 2:3] + 1) * 0.5 + 0.72 * (lit * sh)[:, None])
        img[ids] = np.clip(col, 0, 255)
        Image.fromarray(img.reshape(h, w, 3).astype(np.uint8)).save(os.path.join(outdir, name + ".png"))


if __name__ == "__main__":
    body()
    beds()
    head()
    weather_head()
    if arg("--preview"):
        preview(arg("--preview"))
    if "--no-mesh" not in sys.argv:
        verts, quads = surface_nets(D)
        np.savez_compressed(os.path.join(HERE, "sphinx_mesh.npz"), v=np.round(verts * 500).astype(np.int16), q=quads)
        ext = verts.max(0) - verts.min(0)
        print("sphinx: %d verts, %d quads, %.1f x %.1f m, top %.2f m" % (len(verts), len(quads), ext[0], ext[1], verts[:, 2].max()))
