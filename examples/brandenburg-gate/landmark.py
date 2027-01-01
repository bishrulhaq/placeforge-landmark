"""Brandenburg Gate, Berlin, after refs/cc_01, cc_04, cc_08 (quadriga, front), cc_12 and cc_16 (quadriga, side).
Gate frame: local +x faces Pariser Platz (east), local +y runs along the gate to the north. The two gatehouses are
drawn straight in world metres from their mapped column points and footprints (OpenStreetMap)."""
import bmesh, math, os, random, sys
from mathutils import Vector as V, Matrix, noise
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

AT, BEAR = (0.2, -1.1), -6.4
KEEP_OUT = [(0.2, -1.1, 17.0)]
rnd = random.Random(1791)


def _trim_map():
    """Two mapped things that neighbours.py draws itself: the memorial's stelae (here all one height on the map) and the
    parts of the Reichstag's dome (solid drums on the map). They are taken off the map before the city is built."""
    import pf_city
    if getattr(pf_city.Map, "_bg_trim", False):
        return
    first = pf_city.Map.__init__

    def trimmed(self, *a, **k):
        first(self, *a, **k)
        dome = lambda b: float(b.get("minh") or 0) >= 30.0 and math.hypot(sum(p[0] for p in b["p"]) / len(b["p"]) + 108, sum(p[1] for p in b["p"]) / len(b["p"]) - 256) < 24
        self.buildings = [b for b in self.buildings if b.get("mm") != "stele" and not dome(b)]
        for b in self.buildings:                      # the Reichstag's stone parts are bare stone; its mapped glass parts are the windows
            if b.get("part") and math.hypot(sum(p[0] for p in b["p"]) / len(b["p"]) + 101, sum(p[1] for p in b["p"]) / len(b["p"]) - 256) < 75:
                if b.get("mat") in ("sandstone", "stone"):
                    b["col"] = "#a8987a"
    pf_city.Map.__init__, pf_city.Map._bg_trim = trimmed, True


_trim_map()

STONE, SHAFT, WALL, DARKSTONE, RELIEF, COPPERROOF, BRONZE, BRONZE_D, PAVE, WINDOW, BRONZE_L, BRONZE_M, RELIEF_SH, RELIEF_HI, SHAFT_D, SHAFT_L = range(16)

COL_Y = (-14.75, -9.25, -3.6, 3.6, 9.25, 14.75)
PL = 20.3                      # top of the middle attic block, where the quadriga stands


def materials():
    warm = (1.0, 0.62, 0.28)
    return [mat("bg_stone", (0.56, 0.385, 0.195), 0.9, 0.0, warm, 0.035), mat("bg_shaft", (0.55, 0.375, 0.19), 0.9, 0.0, warm, 0.055),
            mat("bg_wall", (0.68, 0.49, 0.25), 0.9, 0.0, warm, 0.08), mat("bg_darkstone", (0.31, 0.205, 0.11), 0.9, 0.0, warm, 0.02),
            mat("bg_relief", (0.46, 0.34, 0.19), 0.85, 0.0, warm, 0.04), mat("bg_roof", (0.20, 0.38, 0.31), 0.6, 0.2),
            mat("bg_bronze", (0.088, 0.245, 0.188), 0.55, 0.25, (0.55, 0.9, 0.7), 0.035), mat("bg_bronzedark", (0.024, 0.062, 0.050), 0.5, 0.35, (0.55, 0.9, 0.7), 0.012),
            mat("bg_paving", (0.25, 0.23, 0.21), 0.95), mat("bg_window", (0.03, 0.035, 0.04), 0.35, 0.0, (1.0, 0.72, 0.36), 0.9),
            mat("bg_bronzepale", (0.165, 0.375, 0.282), 0.55, 0.2, (0.55, 0.9, 0.7), 0.045),
            mat("bg_bronzemid", (0.050, 0.142, 0.112), 0.55, 0.3, (0.55, 0.9, 0.7), 0.02),
            mat("bg_reliefshade", (0.25, 0.175, 0.095), 0.9, 0.0, warm, 0.015), mat("bg_reliefpale", (0.58, 0.45, 0.28), 0.85, 0.0, warm, 0.05),
            mat("bg_shaft_dark", (0.47, 0.318, 0.162), 0.9, 0.0, warm, 0.045), mat("bg_shaft_pale", (0.61, 0.43, 0.225), 0.9, 0.0, warm, 0.06)]


def fix(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def tube(bm, pts, n=8, m=BRONZE, smooth=True, cap=True):
    """A lofted limb: pts = [(point, radius across u, radius across w)], elliptical sections square to the path."""
    P = [V(p[0]) for p in pts]
    rings, prev = [], None
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = V((0, 1, 0)) - t * t.y
        if u.length < 0.2:
            u = V((1, 0, 0)) - t * t.x
        u.normalize()
        w = t.cross(u).normalized()
        a = pts[i][1]
        b = pts[i][2] if len(pts[i]) > 2 else a
        rings.append([p + u * (a * math.cos(2 * math.pi * k / n)) + w * (b * math.sin(2 * math.pi * k / n)) for k in range(n)])
    loft(bm, rings, m, smooth, cap)


def slab(bm, outline, d, m, axis=V((0, 1, 0)), smooth=False):
    """A flat shaped plate: outline points, thickness d along axis."""
    a = axis.normalized() * (d / 2)
    loft(bm, [[V(p) - a for p in outline], [V(p) + a for p in outline]], m, smooth)


def ball(bm, c, r, m, n=10, sx=1.0, sy=1.0, sz=1.0):
    c = V(c)
    k = 6
    rings = [[c + V((r * sx * math.sin(math.pi * j / k) * math.cos(2 * math.pi * i / n), r * sy * math.sin(math.pi * j / k) * math.sin(2 * math.pi * i / n),
                     -r * sz * math.cos(math.pi * j / k))) for i in range(n)] for j in range(1, k)]
    loft(bm, rings, m, True)


# ------------------------------------------------------------------------------------------------ the quadriga
def leg(bm, path):
    """A limb thickened below the top, its lower half in the darker tone, the hoof nearly black."""
    q = [(p[0], p[1] * 1.36, (p[2] if len(p) > 2 else p[1]) * 1.30) for p in path]
    q = q[:3] + [(p, a * 1.22, b * 1.18) for p, a, b in q[3:-1]] + q[-1:]          # the cannons read from the square
    tube(bm, q[:4], 10)
    tube(bm, q[3:-1], 10, BRONZE_M)
    tube(bm, q[-2:], 10, BRONZE_D)


def horse(bm, x, y, z, turn, lead):
    """One horse, facing +x. turn: how far neck and head swing sideways (radians, + to +y). lead: which foreleg is raised."""
    O = V((x, y, z))
    P = lambda f, s, h: O + V((f, s, h))
    # body: stations (forward, belly, back, half width)
    body = [(-1.22, 1.46, 1.74, .09), (-1.13, 1.28, 1.95, .27), (-0.88, 1.12, 2.05, .40), (-0.55, 1.10, 1.98, .41), (-0.15, 1.05, 1.85, .36), (0.25, 1.03, 1.86, .37),
            (0.62, 1.07, 2.00, .40), (0.90, 1.17, 2.04, .38), (1.08, 1.33, 1.93, .28), (1.17, 1.48, 1.76, .10)]
    rings = []
    for f, lo, hi, w in body:
        c, r = (lo + hi) / 2, (hi - lo) / 2
        rings.append([bm.verts.new(P(f, w * 1.14 * math.cos(a), c + r * 1.04 * math.sin(a))) for a in (2 * math.pi * k / 14 for k in range(14))])
    for A, B in zip(rings, rings[1:]):
        for k in range(14):
            f = bm.faces.new((A[k], A[(k + 1) % 14], B[(k + 1) % 14], B[k]))
            f.material_index, f.smooth = BRONZE_M if 7 <= k <= 12 else BRONZE, True        # the belly is the darker side of the weathered copper
    bm.faces.new(rings[0][::-1]).material_index = BRONZE
    bm.faces.new(rings[-1]).material_index = BRONZE
    for s in (-1, 1):                                                                      # shoulder and haunch
        ball(bm, P(0.78, s * 0.27, 1.46), 0.34, BRONZE, 12, 0.95, 0.66, 1.25)
        ball(bm, P(-0.78, s * 0.28, 1.55), 0.40, BRONZE, 12, 1.05, 0.66, 1.15)

    for s in (-1, 1):                                                                      # muscle over chest, ribs and quarters
        for f, q, h, r, m in ((1.00, 0.16, 1.48, .17, BRONZE), (0.45, 0.34, 1.52, .22, BRONZE_M), (0.05, 0.33, 1.38, .17, BRONZE), (-0.55, 0.36, 1.72, .22, BRONZE), (-1.02, 0.22, 1.45, .19, BRONZE_M)):
            ball(bm, P(f, s * q, h), r, m, 9, 1.25, 0.7, 0.95)

    def turned(f, s, h, k):                                     # swing about the base of the neck; k: how much of the turn
        a = turn * k
        df = f - 0.80
        return P(0.80 + df * math.cos(a) - s * math.sin(a), df * math.sin(a) + s * math.cos(a), h)
    neck = [(0.66, 1.55, .30, .50, 0.0), (0.93, 1.90, .25, .43, 0.15), (1.07, 2.24, .19, .33, 0.4), (1.10, 2.54, .15, .26, 0.7), (1.14, 2.76, .125, .21, 0.9), (1.24, 2.89, .11, .13, 1.0)]
    tube(bm, [(turned(f, 0, h, k), a * 1.12, b * 1.08) for f, h, a, b, k in neck], 14)
    head = [(1.13, 2.87, .10, .11), (1.23, 2.84, .165, .21), (1.33, 2.69, .155, .22), (1.40, 2.52, .11, .15), (1.46, 2.37, .095, .115), (1.51, 2.27, .11, .12), (1.54, 2.20, .055, .065)]
    tube(bm, [(turned(1.20 + (f - 1.20) * 1.16, 0, 2.87 + (h - 2.87) * 1.16, 1.0), a * 1.15, b * 1.14) for f, h, a, b in head], 12)
    for s in (-1, 1):                                                                  # ears, eyes, nostrils
        tube(bm, [(turned(1.20, s * 0.085, 2.94, 1.0), .055, .045), (turned(1.18, s * 0.11, 3.06, 1.0), .035, .03), (turned(1.19, s * 0.115, 3.15, 1.0), .006)], 6)
        ball(bm, turned(1.33, s * 0.175, 2.72, 1.0), 0.038, BRONZE_D, 6)
        ball(bm, turned(1.64, s * 0.085, 2.17, 1.0), 0.036, BRONZE_D, 6)
    # mane: a wavy crest down the back of the neck, and a forelock
    crest = [(1.16, 2.99, 1.0), (0.98, 2.90, 0.95), (0.86, 2.72, 0.85), (0.80, 2.52, 0.7), (0.73, 2.34, 0.55), (0.66, 2.16, 0.35), (0.56, 2.00, 0.2), (0.44, 1.90, 0.05)]
    for i, (f, h, k) in enumerate(crest):                                                  # locks of the mane, curling back off the crest
        side = 0.07 * (-1) ** i
        tube(bm, [(turned(f + 0.10, side * 0.3, h, k), .06, .11), (turned(f - 0.10, side, h + 0.02, k), .055, .095), (turned(f - 0.27, side * 1.5, h - 0.10, k), .035, .05),
                  (turned(f - 0.30, side * 1.6, h - 0.23, k), .006)], 7, BRONZE_L if i % 2 else BRONZE_M)
    tube(bm, [(turned(1.20, 0, 3.02, 1), .075), (turned(1.38, 0, 2.95, 1), .055), (turned(1.47, 0, 2.83, 1), .008)], 6, BRONZE_L)
    # hind legs: thigh, hock, cannon, hoof
    for s in (-1, 1):
        off = 0.14 if s == lead else 0.0
        leg(bm, [(P(-0.80, s * 0.19, 1.62), .17, .30), (P(-0.70 + off * 0.5, s * 0.25, 1.20), .13, .22), (P(-0.86 + off, s * 0.25, 0.86), .085, .11),
                  (P(-1.04 + off, s * 0.25, 0.68), .068, .10), (P(-0.98 + off, s * 0.25, 0.45), .055, .06), (P(-0.90 + off, s * 0.25, 0.20), .072, .08),
                  (P(-0.84 + off, s * 0.25, 0.13), .06, .065), (P(-0.82 + off, s * 0.25, 0.0), .10, .12)])
    # forelegs: one stands, one is lifted high with the knee bent
    for s in (-1, 1):
        y0 = s * 0.23
        if s == lead:
            path = [(P(0.86, y0, 1.52), .13, .22), (P(1.08, y0, 1.22), .11, .15), (P(1.34, y0, 1.12), .075, .095), (P(1.57, y0, 1.13), .075, .10),
                    (P(1.60, y0, 0.90), .052, .058), (P(1.52, y0, 0.63), .068, .075), (P(1.46, y0, 0.56), .058, .062), (P(1.36, y0, 0.44), .095, .115)]
        else:
            path = [(P(0.86, y0, 1.52), .13, .22), (P(0.86, y0, 1.10), .095, .13), (P(0.88, y0, 0.72), .072, .095), (P(0.86, y0, 0.62), .058, .066),
                    (P(0.87, y0, 0.28), .055, .06), (P(0.90, y0, 0.19), .072, .08), (P(0.93, y0, 0.12), .06, .065), (P(0.97, y0, 0.0), .10, .12)]
        leg(bm, path)
    # tail, arched then falling
    tube(bm, [(P(-1.14, 0, 1.84), .09), (P(-1.36, 0, 1.92), .10), (P(-1.52, 0, 1.70), .15, .13), (P(-1.54, 0, 1.30), .17, .12), (P(-1.50, 0, 0.90), .13, .09), (P(-1.44, 0, 0.52), .03)], 10, BRONZE_L)
    # breast strap and the fringed cloth over the back
    for f, lo, hi, w in ((0.92, 1.18, 2.045, .385),):
        c, r = (lo + hi) / 2, (hi - lo) / 2
        loft(bm, [[P(f + d, (w + .025) * math.cos(a), c - 0.18 + (r - 0.15) * math.sin(a)) for a in (2 * math.pi * k / 14 for k in range(14))] for d in (-0.06, 0.10)], BRONZE_L, True, False)
    for s in (-1, 1):
        slab(bm, [P(-0.35, s * 0.40, 1.88), P(0.28, s * 0.40, 1.86), P(0.34, s * 0.43, 1.30), P(0.15, s * 0.44, 1.40), P(0.0, s * 0.44, 1.24), P(-0.15, s * 0.44, 1.38), P(-0.38, s * 0.43, 1.28)], 0.05, BRONZE_L)
    slab(bm, [P(-0.35, -0.40, 1.88), P(0.28, -0.40, 1.86), P(0.28, 0.40, 1.86), P(-0.35, 0.40, 1.88)], 0.05, BRONZE_L, V((0, 0, 1)))
    return turned(1.52, 0, 2.18, 1.0)                                                     # the bit, for the reins


def wheel(bm, x, y, z, r):
    n = 32
    ring = lambda rr, d: [V((x + rr * math.cos(2 * math.pi * i / n), y + d, z + rr * math.sin(2 * math.pi * i / n))) for i in range(n)]
    o0, o1, i0, i1 = ring(r, -0.09), ring(r, 0.09), ring(r - 0.17, -0.09), ring(r - 0.17, 0.09)
    for A, B in ((o0, o1), (o1, i1), (i1, i0), (i0, o0)):
        loft(bm, [A, B], BRONZE_L, True, False)
    prism(bm, (x, y - 0.17, z), (x, y + 0.17, z), 0.22, n=14, mat=BRONZE, cap=True)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        d = V((math.cos(a), 0, math.sin(a)))
        tube(bm, [(V((x, y, z)) + d * s, rr, rr) for s, rr in ((0.18, .055), (0.36, .10), (0.55, .075), (0.80, .045), (r - 0.15, .065))], 7, BRONZE_L)


def wing(bm, x, y, z, s):
    """One of the goddess's wings: a long curved blade behind her shoulder, with rows of feathers."""
    o = V((x, y, z))
    yaw = V((-0.55, s * 0.83, 0.0)).normalized()                                            # half to the side, so it shows from the front and the side
    P = lambda a, h: o + yaw * a + V((0, 0, h))
    outline = [(0.0, 0.0), (0.14, 0.36), (0.38, 0.64), (0.60, 0.72), (0.76, 0.62), (0.86, 0.34), (0.90, -0.10), (0.86, -0.62), (0.76, -1.15), (0.64, -1.62), (0.54, -1.25), (0.42, -0.95), (0.18, -0.55)]
    nrm = yaw.cross(V((0, 0, 1)))
    slab(bm, [P(a, h) for a, h in outline], 0.10, BRONZE_M, nrm)
    for k, (a0, h0, a1, h1) in enumerate(((0.26, 0.28, 0.50, -1.05), (0.40, 0.46, 0.65, -1.48), (0.55, 0.58, 0.78, -0.98), (0.68, 0.62, 0.86, -0.40))):
        for d in (-1, 1):
            tube(bm, [(P(a0, h0) + nrm * d * 0.055, .035), (P((a0 + a1) / 2 + 0.05, (h0 + h1) / 2) + nrm * d * 0.065, .055, .02), (P(a1, h1) + nrm * d * 0.055, .008)], 6, BRONZE_L)


def eagle(bm, x, y, z):
    """The crowned eagle on the staff, wings raised, facing +x. Feet at z."""
    tube(bm, [((x - 0.12, y, z + 0.05), .07), ((x, y, z + 0.22), .17, .15), ((x + 0.05, y, z + 0.40), .14, .13), ((x + 0.07, y, z + 0.52), .07)], 10, BRONZE_D)
    tube(bm, [((x + 0.06, y, z + 0.46), .065), ((x + 0.08, y, z + 0.60), .06), ((x + 0.14, y, z + 0.63), .045), ((x + 0.23, y, z + 0.59), .008)], 8, BRONZE_D)
    for k in range(5):
        a = 2 * math.pi * k / 5
        prism(bm, (x + 0.08 + 0.05 * math.cos(a), y + 0.05 * math.sin(a), z + 0.65), (x + 0.08 + 0.07 * math.cos(a), y + 0.07 * math.sin(a), z + 0.75), 0.018, 0.006, 5, BRONZE_D)
    for s in (-1, 1):
        pts = [(0.08, 0.40), (0.30, 0.52), (0.52, 0.72), (0.70, 0.97), (0.72, 0.78), (0.66, 0.74), (0.68, 0.58), (0.58, 0.55), (0.58, 0.40), (0.46, 0.38), (0.44, 0.24), (0.28, 0.22), (0.12, 0.14)]
        slab(bm, [V((x, y + s * a, z + h)) for a, h in pts], 0.05, BRONZE_D, V((1, 0, 0)))
        tube(bm, [((x, y + s * 0.07, z + 0.12), .045), ((x + 0.03, y + s * 0.11, z), .03), ((x + 0.12, y + s * 0.12, z - 0.02), .012)], 6, BRONZE_D)
    slab(bm, [V((x - 0.08, y - 0.09, z + 0.12)), V((x - 0.08, y + 0.09, z + 0.12)), V((x - 0.24, y + 0.16, z - 0.14)), V((x - 0.24, y - 0.16, z - 0.14))], 0.05, BRONZE_D, V((1, 0, 0)))


def victory(bm, x, z):
    """The winged goddess in the chariot, facing +x. z: the floor of the car."""
    P = lambda f, s, h: V((x + f * 1.1, s * 1.12, z + h))
    tube(bm, [(P(0.02, 0, 0.0), .50, .50), (P(0.0, 0, 0.55), .38, .36), (P(-0.02, 0, 1.15), .34, .28), (P(-0.01, 0, 1.55), .25, .20), (P(0.02, 0, 1.90), .34, .24),
              (P(0.03, 0, 2.17), .38, .22), (P(0.03, 0, 2.34), .14, .13), (P(0.05, 0, 2.48), .095, .095)], 14)
    for k in range(9):                                                                      # folds of the long dress
        a = -1.9 + 3.8 * k / 8
        tube(bm, [(P(0.50 * math.cos(a), 0.50 * math.sin(a), 0.02), .045), (P(0.31 * math.cos(a), 0.34 * math.sin(a), 0.9), .04), (P(0.24 * math.cos(a), 0.20 * math.sin(a), 1.52), .012)], 5, BRONZE_L)
    tube(bm, [(P(0.0, -0.27, 1.50), .06), (P(0.22, 0.0, 1.62), .07), (P(0.0, 0.27, 1.76), .06)], 8, BRONZE_L)
    ball(bm, P(0.08, 0, 2.70), 0.215, BRONZE, 12, 0.95, 0.9, 1.1)
    ball(bm, P(-0.15, 0, 2.70), 0.13, BRONZE_D, 8)                                          # hair knot
    for k in range(14):                                                                     # laurel crown
        a = 2 * math.pi * k / 14
        ball(bm, P(0.06 + 0.21 * math.cos(a), 0.21 * math.sin(a), 2.86), 0.055, BRONZE_D, 6, 1, 1, 0.8)
    # right arm raised to the staff (viewer's left), left arm low with the reins
    tube(bm, [(P(0.02, -0.34, 2.16), .16), (P(0.22, -0.66, 2.10), .12), (P(0.46, -0.58, 2.28), .095), (P(0.70, -0.40, 2.46), .075)], 9)
    ball(bm, P(0.73, -0.36, 2.48), 0.09, BRONZE, 8)
    tube(bm, [(P(0.02, 0.34, 2.14), .16), (P(0.18, 0.56, 1.76), .12), (P(0.48, 0.46, 1.56), .095), (P(0.76, 0.28, 1.45), .075)], 9)
    ball(bm, P(0.79, 0.26, 1.45), 0.085, BRONZE, 8)
    for s in (-1, 1):
        wing(bm, x - 0.18, s * 0.24, z + 2.05, s)


def quadriga(bm):
    z = PL
    box(bm, -3.6, -4.1, 4.2, 4.1, z - 0.02, z + 0.06, BRONZE_D)                              # the bed plate
    z += 0.06
    bits = []
    big = 0.90                                                                              # ears about 3 m over the plinth, as the front photo measures
    for y, turn, lead, fwd, up in ((-2.72, -0.55, -1, 0.20, 0.0), (-1.12, -0.12, 1, -0.15, 0.05), (1.12, 0.34, -1, 0.12, 0.03), (2.72, 0.55, 1, -0.10, 0.0)):
        n0 = len(bm.verts)
        bit = horse(bm, 1.40 + fwd, y, z, turn, lead)
        base = V((1.40 + fwd, y, z))
        bm.verts.ensure_lookup_table()
        for v in list(bm.verts)[n0:]:
            v.co = base + V(((v.co.x - base.x) * big, (v.co.y - base.y) * 1.04, (v.co.z - base.z) * big))
        bits.append((V((base.x + (bit.x - base.x) * big, base.y + (bit.y - base.y) * 1.04, z + (bit.z - z) * big)), y))
    # the chariot: two wheels, axle, the curved front and sides of the car, its floor and the pole
    cx = -2.05
    for s in (-1, 1):
        wheel(bm, cx, s * 1.16, z + 1.27, 1.27)
    prism(bm, (cx, -1.3, z + 1.17), (cx, 1.3, z + 1.17), 0.10, n=8, mat=BRONZE_D, cap=True)
    floor = z + 1.05
    box(bm, cx - 0.75, -0.88, cx + 0.60, 0.88, floor - 0.12, floor, BRONZE_D)
    outline = [(-0.80, -0.92, 2.00), (-0.10, -0.94, 2.08), (0.45, -0.80, 2.26), (0.74, -0.45, 2.40), (0.83, 0.0, 2.45), (0.74, 0.45, 2.40), (0.45, 0.80, 2.26), (-0.10, 0.94, 2.08), (-0.80, 0.92, 2.00)]
    for (f, s, h), (f2, s2, h2) in zip(outline, outline[1:]):
        q = [V((cx + f, s, z + 0.70)), V((cx + f2, s2, z + 0.70)), V((cx + f2, s2, z + h2)), V((cx + f, s, z + h))]
        nrm = V((s2 - s, f - f2, 0)).normalized()
        slab(bm, q, 0.09, BRONZE, nrm)
        tube(bm, [((cx + f, s, z + h), .065), ((cx + f2, s2, z + h2), .065)], 7, BRONZE_L)
    for k in range(13):                                                                     # the garland on the front of the car
        a = -1.3 + 2.6 * k / 12
        ball(bm, (cx + 0.80 * math.cos(a) + 0.08, 0.90 * math.sin(a), z + 1.62 - 0.32 * math.cos(a * 1.2)), 0.11, BRONZE_L, 6)
    tube(bm, [((cx + 0.7, 0, z + 1.0), .10), ((0.6, 0, z + 0.9), .09), ((2.6, 0, z + 1.25), .08), ((3.15, 0, z + 1.65), .07)], 8, BRONZE_L)
    ball(bm, (3.18, 0, z + 1.70), 0.14, BRONZE_L, 8)
    prism(bm, (0.9, -2.9, z + 1.05), (0.9, 2.9, z + 1.05), 0.055, n=6, mat=BRONZE_D, cap=True)
    for s in (-1, 1):
        tube(bm, [((cx + 0.5, s * 0.9, z + 1.0), .05), ((1.5, s * 2.7, z + 1.35), .045)], 6, BRONZE_D)
    n0 = len(bm.verts)
    nf = len(bm.faces)
    victory(bm, cx - 0.02, floor)
    bm.faces.ensure_lookup_table()
    for f in list(bm.faces)[nf:]:                                                           # the goddess a shade paler, to read behind the horses
        if f.material_index == BRONZE:
            f.material_index = BRONZE_L
    base = V((cx - 0.02, 0.0, floor))
    for v in list(bm.verts)[n0:]:
        v.co = base + (v.co - base) * 1.10
    # the staff leans forward: wreath of oak leaves round an iron cross, the eagle on top
    base = V((cx + 0.55, -0.36, floor + 0.15))
    d = V((0.34, 0.0, 1.0))
    wz = 4.72 + PL
    c = base + d * (wz - base.z)
    tube(bm, [(base, .055), (base + d * (c.z - 0.46 - base.z), .055)], 8, BRONZE_D)
    ball(bm, base + d * (c.z - 0.75 - base.z), 0.11, BRONZE_L, 8)
    n = 30
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p, q = c + V((0, 0.40 * math.cos(a), 0.40 * math.sin(a))), c + V((0, 0.40 * math.cos(b), 0.40 * math.sin(b)))
        tube(bm, [(p, .085), (q, .085)], 6, BRONZE_D, False, False)
        ball(bm, c + V((0.06 * (-1) ** k, 0.47 * math.cos(a), 0.47 * math.sin(a))), 0.055, BRONZE, 5)
    for k in range(4):                                                                      # the cross, arms widening outward
        a = math.pi / 2 * k
        u, w = V((0, math.cos(a), math.sin(a))), V((0, -math.sin(a), math.cos(a)))
        slab(bm, [c + w * 0.045, c + u * 0.36 + w * 0.15, c + u * 0.36 - w * 0.15, c - w * 0.045], 0.07, BRONZE_D, V((1, 0, 0)))
    eagle(bm, c.x + 0.02, c.y, c.z + 0.45)
    for bit, y in bits:                                                                     # reins and traces
        hand = V((cx + 0.78, 0.22, floor + 1.45))
        prism(bm, hand, bit, 0.018, n=4, mat=BRONZE_L)
    bm.normal_update()
    for f in bm.faces:                                                                      # weathering: dark and pale patches
        if f.material_index == BRONZE:
            q = noise.noise(f.calc_center_median() * 1.9)
            f.material_index = BRONZE_M if q > 0.16 else BRONZE_L if q < -0.33 else BRONZE


# ------------------------------------------------------------------------------------------------ the gate
def flutes(bm, x, y, z0, z1, r0, r1, n=20, m=SHAFT, rings=6, sub=4):
    prof = (1.0, 0.945, 0.925, 0.945) if sub == 4 else (1.0, 0.93)
    R = []
    for j in range(rings + 1):
        t = j / rings
        r = r0 + (r1 - r0) * t + 0.028 * r0 * math.sin(math.pi * t)                          # a slight swelling
        R.append([V((x + r * prof[i % sub] * math.cos(2 * math.pi * i / (n * sub)), y + r * prof[i % sub] * math.sin(2 * math.pi * i / (n * sub)), z0 + (z1 - z0) * t)) for i in range(n * sub)])
    if m != SHAFT:
        loft(bm, R, m, False, False)
        return
    r = random.Random(int(x * 31 + y * 977))
    for j in range(rings):                                      # each course is two drums, each its own tone
        mid = [(p + q) * 0.5 for p, q in zip(R[j], R[j + 1])]
        for lo, hi in ((R[j], mid), (mid, R[j + 1])):
            loft(bm, [lo, hi], r.choice((SHAFT, SHAFT, SHAFT, SHAFT, SHAFT_D, SHAFT_L)), False, False)


def column(bm, x, y):
    lathe(bm, [(1.08, -0.05), (1.08, 0.22), (1.00, 0.27), (1.01, 0.38), (0.91, 0.46), (0.88, 0.52)], x, y, 32, STONE, False)
    flutes(bm, x, y, 0.50, 12.35, 0.865, 0.69)
    lathe(bm, [(0.70, 12.30), (0.73, 12.42), (0.70, 12.48), (0.76, 12.52), (0.96, 12.80), (0.98, 12.86)], x, y, 32, STONE, False)
    box(bm, x - 1.02, y - 1.02, x + 1.02, y + 1.02, 12.86, 13.22, STONE)


def medallion(bm, x, y, z, s):
    for r, d, m in ((0.92, 0.10, DARKSTONE), (0.76, 0.14, RELIEF_SH)):
        prism(bm, (x, y, z), (x, y + s * d, z), r, n=24, mat=m, cap=True, smooth=False)
    relief(bm, V((x - 0.72, y + s * 0.14, z - 0.72)), V((1, 0, 0)), V((0, s, 0)), 1.44, 1.44, 2, int(300 + y * 3 + s), 0.08, 0.06, None, True)


def relief(bm, o, u, n, length, height, count, seed, depth=0.10, cell=0.055, wheel=None, mask=False):
    """Shallow carving: a crowd of draped forms that overlap, as one surface on a wall. No separate heads or limbs: each
    form is a tapered ridge from hem to head, cut by slanting folds, the nearer ones standing prouder than the ones behind.
    o: bottom left corner on the wall, u: along, n: out of the wall."""
    r = random.Random(seed)
    strokes = []                                              # (a0, z0, r0, a1, z1, r1, depth, fold phase)
    step_ = length / count
    for layer, num, dk, hk in ((0, count + 1, 0.52, 0.90), (1, count, 1.0, 0.80)):
        for i in range(num):
            a = (i + (0.5 if layer else 0.0)) * step_ + r.uniform(-0.25, 0.25) * step_
            hh = height * hk * r.uniform(0.86, 1.10)
            w = min(step_ * 0.52, height * 0.17) * r.uniform(0.85, 1.2)
            lean = r.uniform(-0.17, 0.17) * height
            d = depth * dk * r.uniform(0.8, 1.0)
            ph = r.uniform(0, 6.283)
            pts = [(a, 0.02 * hh, w), (a + lean * 0.25, 0.42 * hh, w * 0.66), (a + lean * 0.6, 0.72 * hh, w * 0.90),
                   (a + lean * 0.85, 0.87 * hh, w * 0.40), (a + lean + r.uniform(-0.06, 0.06), 0.99 * hh, w * 0.52)]
            strokes += [(p[0], p[1], p[2], q[0], q[1], q[2], d, ph) for p, q in zip(pts, pts[1:])]
            side = r.choice((-1, 1))                          # a swinging fold of cloak, running into the next form
            strokes.append((a + lean * 0.6, 0.70 * hh, w * 0.42, a + side * step_ * r.uniform(0.55, 0.95), hh * r.uniform(0.15, 0.75), w * 0.22, d * 0.8, ph + 1.3))

    def depth_at(a, z):
        best = 0.0
        for a0, z0, r0, a1, z1, r1, d, ph in strokes:
            ex, ez = a1 - a0, z1 - z0
            t = max(0.0, min(1.0, ((a - a0) * ex + (z - z0) * ez) / (ex * ex + ez * ez + 1e-9)))
            dist = math.hypot(a - a0 - ex * t, z - z0 - ez * t)
            rad = r0 + (r1 - r0) * t
            if dist < rad:
                h = d * math.sqrt(1 - (dist / rad) ** 2)
                h *= 1.0 - 0.34 * (0.5 + 0.5 * math.sin((a * 1.0 + z * 0.35) * 34.0 + ph + 2.0 * math.sin(z * 5.0)))
                best = max(best, h)
        if wheel:
            q = math.hypot(a - wheel[0], z - wheel[1])
            if abs(q - wheel[2]) < 0.07:
                best = max(best, depth * 0.9 * math.sqrt(1 - ((q - wheel[2]) / 0.07) ** 2))
        best += 0.006 * math.sin(a * 23.0 + seed) * math.sin(z * 31.0 + a * 7.0)          # weathering
        edge = min(a, length - a, z, height - z) / 0.08
        return max(0.0, best) * max(0.0, min(1.0, edge))
    nu, nz = max(4, int(length / cell)), max(4, int(height / cell))
    up = V((0, 0, 1))
    H = [[depth_at(length * i / nu, height * j / nz) for i in range(nu + 1)] for j in range(nz + 1)]
    P = [[bm.verts.new(o + u * (length * i / nu) + up * (height * j / nz) + n * (0.012 + H[j][i])) for i in range(nu + 1)] for j in range(nz + 1)]
    flip = u.cross(up).dot(n) < 0
    for j in range(nz):
        for i in range(nu):
            if mask and math.hypot(length * (i + 0.5) / nu - length / 2, height * (j + 0.5) / nz - height / 2) > min(length, height) / 2:
                continue
            q = [P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]]
            f = bm.faces.new(q[::-1] if flip else q)
            h = (H[j][i] + H[j][i + 1] + H[j + 1][i] + H[j + 1][i + 1]) / 4 / depth
            f.material_index = RELIEF_SH if h < 0.16 else RELIEF if h < 0.62 else RELIEF_HI
            f.smooth = True


def raise_to_published(bm):
    """The parts above were laid out from the front photo; set the published heights: columns 13.5 m, structure 20.3 m."""
    knots = ((-1.0, -1.0), (0.0, 0.0), (13.22, 13.5), (17.25, 17.45), (19.8, PL), (30.0, PL + 10.2))
    for v in bm.verts:
        for (a, p), (b, q) in zip(knots, knots[1:]):
            if a <= v.co.z <= b:
                v.co.z = p + (q - p) * (v.co.z - a) / (b - a)
                break


def gate(bm):
    for y in COL_Y:
        for x in (-4.25, 4.25):
            column(bm, x, y)
        # the wall that ties the two columns: recessed panels, a carved panel, a round relief
        box(bm, -3.62, y - 0.66, 3.62, y + 0.66, -0.05, 13.2, WALL)
        box(bm, -3.70, y - 0.74, 3.70, y + 0.74, -0.05, 0.55, STONE)
        for s in (-1, 1):
            f = y + s * 0.66
            if abs(y + s * 0.8) > 15.4:
                continue
            for x0, x1 in ((-2.9, -0.25), (0.25, 2.9)):
                for a, b, c, d in ((x0, x0 + 0.08, 1.0, 5.4), (x1 - 0.08, x1, 1.0, 5.4), (x0, x1, 5.4, 5.48), (x0, x1, 0.92, 1.0)):
                    box(bm, a, min(f, f + s * 0.07), b, max(f, f + s * 0.07), c, d, STONE)
            box(bm, -2.1, min(f, f + s * 0.09), 2.1, max(f, f + s * 0.09), 6.05, 8.25, DARKSTONE)
            box(bm, -1.95, min(f + s * 0.01, f + s * 0.11), 1.95, max(f + s * 0.01, f + s * 0.11), 6.18, 8.12, RELIEF)
            relief(bm, V((-1.92, f + s * 0.11, 6.22)), V((1, 0, 0)), V((0, s, 0)), 3.84, 1.86, 6, int(100 + y * 3 + s), 0.085)
            medallion(bm, 0.0, f, 10.35, s)
    # architrave, frieze, cornice
    box(bm, -4.98, -15.72, 4.98, 15.72, 13.20, 14.55, STONE)
    box(bm, -5.06, -15.80, 5.06, 15.80, 14.40, 14.55, STONE)
    box(bm, -4.88, -15.62, 4.88, 15.62, 14.55, 16.02, STONE)
    ys = []
    knots = [-15.17] + list(COL_Y[1:-1]) + [15.17]
    for a, b in zip(knots, knots[1:]):
        k = max(1, round((b - a) / 1.82))
        ys += [a + (b - a) * i / k for i in range(k)]
    ys.append(15.17)

    def triglyph(face, along, s, axis):
        for off in (-0.25, 0.0, 0.25):
            if axis == 0:
                box(bm, min(face, face + s * 0.13), along + off - 0.09, max(face, face + s * 0.13), along + off + 0.09, 14.57, 16.0, STONE)
            else:
                box(bm, along + off - 0.09, min(face, face + s * 0.13), along + off + 0.09, max(face, face + s * 0.13), 14.57, 16.0, STONE)
    for s in (-1, 1):
        for y in ys:
            triglyph(s * 4.88, y, s, 0)
        for i, (a, b) in enumerate(zip(ys, ys[1:])):                                        # metopes: a centaur fight in each
            relief(bm, V((s * 4.88, a + 0.28, 14.62)), V((0, 1, 0)), V((s, 0, 0)), b - a - 0.56, 1.34, 2, 500 + i * 2 + s, 0.095)
    xs = [-4.5, -2.7, -0.9, 0.9, 2.7, 4.5]
    for s in (-1, 1):
        for x in xs:
            triglyph(s * 15.62, x, s, 1)
    # mutules under the cornice, the corona, its copper edge
    for y in [ys[0] + i * (ys[-1] - ys[0]) / 40 for i in range(41)]:
        for s in (-1, 1):
            x0, x1 = sorted((s * 4.9, s * 5.38))
            box(bm, x0, y - 0.24, x1, y + 0.24, 16.16, 16.34, STONE)
    for x in [-4.6 + i * 9.2 / 11 for i in range(12)]:
        for s in (-1, 1):
            y0, y1 = sorted((s * 15.65, s * 16.2))
            box(bm, x - 0.24, y0, x + 0.24, y1, 16.16, 16.34, STONE)
    box(bm, -5.12, -15.88, 5.12, 15.88, 16.0, 16.18, STONE)
    box(bm, -5.52, -16.40, 5.52, 16.40, 16.34, 16.72, STONE)
    box(bm, -5.60, -16.48, 5.60, 16.48, 16.72, 16.86, STONE)
    box(bm, -5.54, -16.42, 5.54, 16.42, 16.86, 16.93, COPPERROOF)
    # attic: a plinth course, two lower wings with a stepped front, the tall middle block with its carved panel
    box(bm, -5.0, -15.8, 5.0, 15.8, 16.9, 17.25, STONE)
    for s in (-1, 1):
        y0, y1 = sorted((s * 4.6, s * 15.25))
        box(bm, -4.15, y0, 4.15, y1, 17.25, 18.55, STONE)
        y2, y3 = sorted((s * 4.6, s * 15.55))
        box(bm, -4.45, y2, 4.45, y3, 18.72, 18.95, STONE)
        box(bm, -4.47, y2 - 0.02, 4.47, y3 + 0.02, 18.95, 19.01, COPPERROOF)
        box(bm, -4.22, y0, 4.22, y1, 18.55, 18.72, DARKSTONE)
        for k in range(19):
            y = s * (5.0 + k * 0.56)
            for sx in (-1, 1):
                x0, x1 = sorted((sx * 4.15, sx * 4.40))
                box(bm, x0, y - 0.13, x1, y + 0.13, 18.55, 18.72, STONE)
        for k in range(6):                                                                  # the steps, highest by the middle block
            ya, yb = sorted((s * 4.6, s * (4.6 + (6 - k) * 1.62)))
            z0 = 17.25 + k * 0.215
            d = 5.02 - k * 0.10
            box(bm, -d, ya, d, yb, z0, z0 + 0.17, STONE)
            box(bm, -d - 0.02, ya, d + 0.02, yb + 0.02, z0 + 0.17, z0 + 0.215, COPPERROOF)
    box(bm, -4.72, -4.65, 4.72, 4.65, 17.25, 19.22, STONE)
    box(bm, -4.86, -4.80, 4.86, 4.80, 19.22, 19.40, STONE)
    box(bm, -5.06, -5.00, 5.06, 5.00, 19.52, 19.74, STONE)
    box(bm, -4.92, -4.86, 4.92, 4.86, 19.40, 19.52, DARKSTONE)
    box(bm, -5.09, -5.03, 5.09, 5.03, 19.74, 19.8, COPPERROOF)
    for k in range(15):
        y = -4.55 + k * 0.65
        for sx in (-1, 1):
            x0, x1 = sorted((sx * 4.9, sx * 5.02))
            box(bm, x0, y - 0.14, x1, y + 0.14, 19.40, 19.52, STONE)
    for s in (-1, 1):
        f = s * 4.72
        x0, x1 = sorted((f, f + s * 0.07))
        box(bm, x0, -3.75, x1, 3.75, 17.55, 19.08, RELIEF)
        for a, b, c, d in ((-3.9, 3.9, 17.43, 17.55), (-3.9, 3.9, 19.08, 19.18), (-3.9, -3.75, 17.55, 19.08), (3.75, 3.9, 17.55, 19.08)):
            x0, x1 = sorted((f, f + s * 0.13))
            box(bm, x0, a, x1, b, c, d, STONE)
        relief(bm, V((f + s * 0.07, -3.68, 17.57)), V((0, 1, 0)), V((s, 0, 0)), 7.36, 1.49, 15, 40 + s, 0.14, 0.048, (3.68, 0.40, 0.34))
    raise_to_published(bm)
    # passage floor and the low guard stones at the column feet
    for s in (-1, 1):
        for y in COL_Y:
            for d in (-0.75, 0.75):
                tube(bm, [((s * 5.15, y + d, 0), .14), ((s * 5.5, y + d, 0.42), .13), ((s * 5.4, y + d, 0.62), .10)], 7, BRONZE_D)
    box(bm, -5.6, -16.3, 5.6, 16.3, -0.1, 0.035, PAVE)


# ------------------------------------------------------------------------------------------------ the gatehouses
WING_COLS = [(-2.3, -18.6), (-1.9, -22.2), (-1.5, -25.7), (-1.0, -29.2), (-0.6, -32.8), (2.4, -32.4), (5.5, -32.0), (8.5, -31.7), (2.0, -28.9), (5.1, -28.5), (8.1, -28.2),
             (11.7, -30.0), (15.2, -29.6), (18.8, -29.2), (22.3, -28.8), (25.8, -28.4), (25.5, -25.3), (25.1, -22.2), (24.8, -19.2), (21.3, -19.6), (17.7, -19.9), (14.2, -20.3),
             (10.6, -20.7), (7.7, -24.6), (7.3, -21.1), (6.9, -17.6), (4.2, -21.5), (1.2, -21.8),
             (-6.1, 16.5), (-6.5, 19.7), (-7.0, 23.3), (-7.4, 26.8), (-7.8, 30.3), (-4.7, 30.7), (-1.7, 31.1), (1.4, 31.4), (-4.3, 27.2), (-1.3, 27.5), (1.8, 27.9),
             (3.0, 17.5), (-3.5, 20.1), (-0.4, 20.5), (2.2, 24.3), (2.6, 20.8), (5.9, 20.5), (9.4, 20.9), (13.0, 21.3), (16.5, 21.7), (20.1, 22.1), (19.7, 25.2), (19.4, 28.2),
             (4.8, 29.7), (8.4, 30.1), (11.9, 30.5), (15.5, 30.9), (19.0, 31.3)]


def small_column(bm, x, y):
    lathe(bm, [(0.58, -0.05), (0.58, 0.14), (0.52, 0.20), (0.48, 0.28)], x, y, 16, STONE, False)
    flutes(bm, x, y, 0.26, 7.70, 0.47, 0.375, 16, SHAFT, 4, 2)
    lathe(bm, [(0.38, 7.66), (0.42, 7.78), (0.53, 7.98)], x, y, 16, STONE, False)
    box(bm, x - 0.56, y - 0.56, x + 0.56, y + 0.56, 7.98, 8.22, STONE)


def lerp2(a, b, t):
    return a + (b - a) * t


def quad_roof(bm, q, z0, z1, inset_ends):
    """A copper roof on four corners a b c d: a ridge from the middle of side da to the middle of side bc; inset_ends 0 leaves gables."""
    a, b, c, d = [V((p[0], p[1], z0)) for p in q]
    r0, r1 = (a + d) / 2, (b + c) / 2
    u = (r1 - r0)
    r0, r1 = r0 + u * inset_ends + V((0, 0, z1 - z0)), r1 - u * inset_ends + V((0, 0, z1 - z0))
    for f, m in (((a, b, r1, r0), COPPERROOF), ((c, d, r0, r1), COPPERROOF), ((d, a, r0), COPPERROOF if inset_ends else STONE), ((b, c, r1), COPPERROOF if inset_ends else STONE)):
        bm.faces.new([bm.verts.new(p) for p in f]).material_index = m
    for k in range(1, 16):                                                                   # standing seams of the copper sheets
        t = k / 16
        for e0, e1 in ((a, b), (d, c)):
            prism(bm, lerp2(e0, e1, t) + V((0, 0, 0.03)), lerp2(r0, r1, t) + V((0, 0, 0.03)), 0.045, n=4, mat=COPPERROOF)


def poly(bm, pts, z0, z1, m):
    loft(bm, [[V((x, y, z)) for x, y in pts] for z in (z0, z1)], m)


def grow(pts, d):
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    out = []
    for x, y in pts:
        l = math.hypot(x - cx, y - cy)
        out.append((cx + (x - cx) * (l + d) / l, cy + (y - cy) * (l + d) / l))
    return out


def narrow(bm):
    """The mapped footprints of the gatehouses reach 66 m from end to end; the published width is 62.5 m."""
    for v in bm.verts:
        d = v.co.y - AT[1]
        if abs(d) > 16.0:
            v.co.y = AT[1] + math.copysign(16.0 + (abs(d) - 16.0) * 0.875, d)


def wings(bm):
    for x, y in WING_COLS:
        small_column(bm, x, y)
    for cella in ([(11.9, -29.4), (24.3, -19.9), (25.2, -27.9), (11.0, -21.3)], [(5.8, 21.1), (18.3, 30.6), (19.2, 22.5), (4.9, 29.1)]):
        c = [cella[i] for i in (0, 2, 1, 3)]
        inner = grow(c, -1.5)
        poly(bm, inner, -0.05, 8.25, WALL)
        poly(bm, grow(inner, 0.12), -0.08, 0.6, STONE)
        poly(bm, grow(inner, 0.08), 5.6, 5.85, STONE)
        for i in range(4):                                                                   # a door and windows on each side
            a, b = V((inner[i][0], inner[i][1], 0)), V((inner[(i + 1) % 4][0], inner[(i + 1) % 4][1], 0))
            u = (b - a).normalized()
            n = V((u.y, -u.x, 0))
            if n.dot((a + b) / 2 - V((sum(p[0] for p in inner) / 4, sum(p[1] for p in inner) / 4, 0))) < 0:
                n = -n
            L = (b - a).length
            k = max(1, int(L // 3.4))
            for j in range(k):
                m = a + (b - a) * ((j + 0.5) / k) + n * 0.02
                door = j == k // 2
                for z0, z1, w in (((0.0, 3.4, 1.5),) if door else ((2.0, 4.4, 0.95),)) + ((6.4, 7.5, 0.9),):
                    slab(bm, [m - u * w / 2 + V((0, 0, z0)), m + u * w / 2 + V((0, 0, z0)), m + u * w / 2 + V((0, 0, z1)), m - u * w / 2 + V((0, 0, z1))], 0.08, WINDOW, n)
                    slab(bm, [m - u * (w / 2 + .18) + V((0, 0, z1)), m + u * (w / 2 + .18) + V((0, 0, z1)), m + u * (w / 2 + .18) + V((0, 0, z1 + .18)), m - u * (w / 2 + .18) + V((0, 0, z1 + .18))], 0.22, STONE, n)
    # entablature over each range of columns, then the copper roofs. Corners run a b along the ridge, c d back.
    ranges = (([(9.6, -31.35), (26.9, -29.3), (25.5, -17.75), (8.0, -19.8)], 0.0), ([(-1.5, -33.75), (9.6, -32.45), (7.7, -17.0), (-3.35, -18.3)], None),
              ([(3.6, 19.45), (21.3, 21.3), (20.0, 32.55), (2.2, 30.6)], 0.0), ([(-6.9, 15.55), (4.0, 16.8), (2.2, 32.45), (-8.65, 31.3)], None))
    for k, (q, ins) in enumerate(ranges):
        dz = 0.004 * k
        poly(bm, q, 8.22 + dz, 9.15, STONE)
        poly(bm, grow(q, -0.12), 9.15, 9.95 + dz, STONE)
        for i in range(4):                                                                   # triglyphs
            a, b = V((q[i][0], q[i][1], 0)), V((q[(i + 1) % 4][0], q[(i + 1) % 4][1], 0))
            L = (b - a).length
            c = V((sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4, 0))
            n = (a + b) / 2 - c
            u = (b - a).normalized()
            n = (n - u * n.dot(u)).normalized()
            for j in range(int(L / 1.15) + 1):
                p = a + u * (0.35 + j * (L - 0.7) / max(1, int(L / 1.15))) - n * 0.07
                slab(bm, [p - u * .22 + V((0, 0, 9.17)), p + u * .22 + V((0, 0, 9.17)), p + u * .22 + V((0, 0, 9.93)), p - u * .22 + V((0, 0, 9.93))], 0.12, DARKSTONE, n)
        poly(bm, grow(q, 0.35), 9.95 + dz, 10.25 + dz, STONE)
        poly(bm, grow(q, 0.55), 10.25 + dz, 10.42 + dz, STONE)
        z = 10.40 + dz
        if ins is None:                                                                      # the ranges beside the gate run north-south
            quad_roof(bm, [q[1], q[2], q[3], q[0]], z, 11.9, 0.22)
        else:
            quad_roof(bm, grow(q, 0.5), z, 12.55, 0.0)
            a, b = V((q[1][0], q[1][1], 0)), V((q[2][0], q[2][1], 0))                        # the pediment towards the square
            u = (b - a).normalized()
            n = V((u.y, -u.x, 0))
            if n.x < 0:
                n = -n
            m = (a + b) / 2
            H = (b - a).length / 2 + 0.35
            for s in (-1, 1):
                prism(bm, m + u * s * H + V((0, 0, 10.5)) + n * 0.45, m + V((0, 0, 12.62)) + n * 0.45, 0.2, n=4, mat=STONE, cap=True)
            prism(bm, m + n * 0.15 + V((0, 0, 11.25)), m + n * 0.55 + V((0, 0, 11.25)), 0.55, n=20, mat=RELIEF, cap=True)


def build(mp):
    M = materials()
    g = bmesh.new()
    gate(g)
    fix(g)
    done("bg_gate", g, M, BEAR, AT)
    q = bmesh.new()
    quadriga(q)
    fix(q)
    done("bg_quadriga", q, M, BEAR, AT)
    w = bmesh.new()
    wings(w)
    narrow(w)
    fix(w)
    v = [p.co.y for p in w.verts]
    done("bg_gatehouses", w, M)
    # people walking through the five passages and about the two squares; no car goes through
    T = Matrix.Translation((AT[0], AT[1], 0)) @ Matrix.Rotation(math.radians(-BEAR), 4, "Z")
    for y in (-12.0, -6.4, 0.0, 6.4, 12.0):
        pts = [T @ V((x, y + rnd.uniform(-0.6, 0.6), 0)) for x in (-24.0, -8.0, 0.0, 8.0, 30.0)]
        pf.walk([(p.x, p.y, 0.04) for p in pts], people=5 if y == 0 else 3, width=2.4)
    for x in (9.0, 13.0, -10.0):
        pts = [T @ V((x, y, 0)) for y in (-14.0, 14.0)]
        pf.walk([(p.x, p.y, 0.02) for p in pts], people=5, width=5.0)
    for _ in range(34):
        x, y = rnd.uniform(8, 60), rnd.uniform(-24, 24)
        p = T @ V((x, y, 0))
        pf.stand(p.x, p.y, 0.02, rnd.uniform(0, 6.28))
    return {"height": 26.0, "measures": {"structure_height": PL, "nb_width": round(max(v) - min(v), 2), "gate_depth": 2 * 5.6, "column_height": 13.5,
                                         "column_diameter": 2 * 0.865, "columns": 2 * len(COL_Y)}}
