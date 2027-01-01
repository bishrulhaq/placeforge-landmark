"""The shape of the canyon in plan, shared by make_terrain.py and landmark.py. Metres east, north of the pin.
Court and Outer Siq as one outline, the Siq as its mapped path with a half width. From the OpenStreetMap
natural=cliff and natural=bare_rock lines (ways 629034791, 488853025, 397778886) and the As-Siq path (659361292)."""
import math
import numpy as np

CENTRE = (0.0, 0.0)                       # the pin: middle of the facade's front
BEAR = 69.0                               # the way the facade looks (compass), from the mapped footprint (way 488848937)
N = (math.sin(math.radians(BEAR)), math.cos(math.radians(BEAR)))       # out of the facade
R = (-N[1], N[0])                         # to the right of someone looking at it


def W(u, o):
    """Facade frame (u to the viewer's right, o out toward the viewer) to map x, y."""
    return (R[0] * u + N[0] * o, R[1] * u + N[1] * o)


def _shift(p):                            # OSM points were read against the first pin, 11 m east and 15 m north of this one
    return (p[0] + 11.0, p[1] + 15.0)


COURT = [_shift(p) for p in [(29, 5), (24, 23), (13, 31), (12, 57), (7, 67), (-3, 81), (-9, 121), (-9, 132), (-22, 127), (-23, 104),
         (-27, 70), (-39, 57), (-76, 65), (-113, 86), (-194, 140), (-215, 197), (-240, 198), (-200, 120), (-158, 92), (-115, 69),
         (-65, 44), (-40, 33), (-22, 24), (-16, 16), (-13, 7)]] + [W(16.5, 3.6), W(-16.5, 3.6)] + [_shift(p) for p in
        [(0, -36), (3, -47), (8, -60), (14, -72), (19, -95), (30, -128), (36, -150), (43, -141), (39, -126), (28, -91), (24, -72),
         (22, -64), (22, -44), (27, -30), (28, -10), (30, 0.5)]]
SIQ = [_shift(p) for p in [(25, 3.5), (55, 12), (66, 15), (76, 19), (84, 24), (95, 34), (103, 43), (117, 57), (129, 64), (142, 70),
       (162, 76), (192, 81), (213, 79), (232, 74), (247, 65), (260, 56), (271, 44), (289, 18), (299, 1), (310, -15), (319, -17),
       (328, -14), (358, -2), (374, 7), (383, 17), (388, 34), (391, 65), (396, 71)]]


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _seg(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy), 0.0, 1.0)
    return np.hypot(x - a[0] - t * dx, y - a[1] - t * dy), t


def _hash(i, j, k):
    h = (i * 374761393 + j * 668265263 + k * 2147483647) & 0x7FFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0x7FFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def noise(x, y, z=0.0, seed=0):
    """Value noise, 0 to 1, on whole arrays."""
    x, y, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float))
    i, j, k = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fy, fz = x - i, y - j, z - k
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    i = i + seed * 131
    out = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                out = out + _hash(i + a, j + b, k + c) * (fx if a else 1 - fx) * (fy if b else 1 - fy) * (fz if c else 1 - fz)
    return out


def dist(x, y):
    """Signed distance to the canyon floor in metres (negative on the floor)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = np.full(x.shape, 1e9)
    inside = np.zeros(x.shape, bool)
    for a, b in zip(COURT, COURT[1:] + COURT[:1]):
        d = np.minimum(d, _seg(x, y, a, b)[0])
        if b[1] != a[1]:
            inside ^= ((a[1] > y) != (b[1] > y)) & (x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
    d = np.where(inside, -d, d)
    for a, b in zip(SIQ, SIQ[1:]):
        s = _seg(x, y, a, b)[0]
        half = 2.2 + 3.4 * noise(x * 0.06, y * 0.06, 0.0, 5)       # the Siq: 3 to 12 m wide
        half = np.where((x > 34) & (x < 80), np.minimum(half, 2.7 + 2.0 * smooth(50.0, 80.0, x)), half)      # the last bend is a narrow slot
        d = np.minimum(d, s - half)
    return d


def floor_z(x, y):
    """The floor: level in the court, climbing gently up the Siq toward the town (east)."""
    return np.maximum(0.0, np.asarray(x, float) - 70.0) * 0.045 * smooth(20.0, 60.0, np.asarray(x, float) - 20.0)


def rock_top(x, y):
    """Height of the cliffs above the floor."""
    h = 58.0 + 34.0 * noise(x * 0.022, y * 0.022, 0.0, 1) + 14.0 * (noise(x * 0.07, y * 0.07, 0.0, 2) - 0.5)
    back = np.hypot(x - W(0, -22)[0], y - W(0, -22)[1])           # the block the Treasury is cut into stands high
    h = np.maximum(h, 74.0 * (1 - smooth(18.0, 45.0, back)))
    o = x * N[0] + y * N[1]
    u = x * R[0] + y * R[1]
    front = smooth(14.0, 34.0, o) * (1 - smooth(45.0, 75.0, np.abs(u)))     # the side across the court stands lower: morning sun reaches in
    return h * (1 - front) + (36.0 + 16.0 * noise(x * 0.04, y * 0.04, 0.0, 3)) * front
