"""Stonehenge as it stands today, stone by stone.

Positions, outlines and stone numbers: Anthony Johnson's 2008 stone plan (stones_plan.py). Heel, Slaughter and Station
Stone outlines, paths and barrows: OpenStreetMap (ODbL). Heights are published figures where one exists and estimates
from photos where not (RESEARCH.md says which).
"""
import bmesh, json, math, os, random, sys
from mathutils import Vector, noise
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stones_plan import STONES

V = Vector
CEN = (1.5, -1.9)                       # the circle's centre, metres east and north of the map pin
KEEP_OUT = [(1.5, -1.9, 70.0), (61.0, 47.6, 8.0)]
LINTEL_UNDER, LINTEL_T = 3.95, 0.8       # the outer circle: uprights 4.1 m, lintels 0.8 m thick, top 4.9 m

# outer circle standing stones with no lintel: height in metres (estimates from photos)
PLAIN = {"3": 4.0, "10": 4.05, "11": 2.6, "16": 3.9, "23": 4.0, "27": 3.9, "28": 4.15}
LINTELLED = ["29", "30", "1", "2", "4", "5", "6", "7", "21", "22"]
# trilithons: (uprights, lintel, underside of the lintel, lintel thickness)
TRILITHONS = [(("51", "52"), "152", 5.1, 0.9), (("53", "54"), "154", 5.5, 1.0), (("57", "58"), "158", 5.45, 1.0)]
TALL = {"56": 6.7, "60": 5.2}
# fallen sarsens: thickness showing above the grass (estimates)
FALLEN = {"8": 0.75, "9a": 0.7, "9b": 0.65, "12": 0.9, "14": 0.85, "15": 0.8, "19": 0.75, "25": 0.95, "26": 0.8, "120": 0.6,
          "127": 0.75, "55a": 1.25, "55b": 1.35, "59a": 1.15, "59b": 0.75, "59c": 0.8, "156": 1.0, "160a": 0.6, "160b": 0.7,
          "160c": 0.65, "80": 0.22}
BLUE = {"31": 1.7, "33": 1.9, "34": 1.75, "37": 0.75, "46": 1.8, "47": 2.0, "49": 1.65, "32c": 0.7, "32d": 0.4, "32e": 0.9,
        "33e": 0.55, "33f": 0.65, "40c": 0.4, "40g": 0.8, "41d": 0.5, "42c": 0.55, "61": 1.9, "61a": 0.25, "62": 2.3,
        "63": 2.15, "64": 0.8, "65": 0.9, "67": 0.35, "68": 2.4, "69": 2.0, "70": 2.1, "70a": 0.35, "70b": 0.5}
BLUE_DOWN = {"32": 0.5, "35a": 0.25, "35b": 0.3, "36": 0.45, "38": 0.35, "39": 0.4, "40": 0.45, "41": 0.4, "42": 0.45,
             "43": 0.4, "44": 0.35, "45": 0.45, "48": 0.5, "72": 0.4, "150": 0.3}
OSM = {  # outlines from OpenStreetMap, metres from the circle's centre
    "96": [(60.1, 50.8), (59.3, 50.3), (59.0, 49.4), (59.5, 48.3), (60.7, 47.8), (62.0, 48.6), (61.9, 50.0)],
    "95": [(35.7, 29.7), (33.8, 28.2), (32.3, 26.4), (32.6, 25.3), (33.3, 24.9), (35.9, 26.9), (37.3, 28.9), (37.2, 29.3)],
    "91": [(41.3, -21.2), (41.3, -20.7), (40.3, -19.7), (39.2, -19.4), (38.7, -19.7), (39.0, -21.0), (40.7, -21.6)],
    "93": [(-38.2, 19.7), (-39.0, 19.2), (-39.2, 18.8), (-39.0, 18.3), (-38.4, 18.0), (-37.8, 18.8), (-37.9, 19.5)]}


def g(x, y):
    return pf.gz(x, y)


def world(poly):
    return [(x + CEN[0], y + CEN[1]) for x, y in poly]


def outline(poly, step, soft=2):
    """The plan outline, resampled evenly and its corners worn round."""
    p = [V((x, y, 0)) for x, y in poly]
    if sum(a.x * b.y - b.x * a.y for a, b in zip(p, p[1:] + p[:1])) < 0:
        p.reverse()
    L = [(b - a).length for a, b in zip(p, p[1:] + p[:1])]
    n = max(14, min(140, int(sum(L) / step)))
    out, i, s = [], 0, 0.0
    for k in range(n):
        d = sum(L) * k / n
        while s + L[i] < d:
            s += L[i]
            i += 1
        out.append(p[i].lerp(p[(i + 1) % len(p)], (d - s) / max(L[i], 1e-6)))
    for _ in range(soft):
        out = [out[k - 1] * 0.25 + out[k] * 0.5 + out[(k + 1) % n] * 0.25 for k in range(n)]
    return out


def slab_ring(poly, step, power=6.5, keep=0.34):
    """A sawn-looking section: a rounded rectangle laid along the plan outline's own axis, keeping a little of the outline."""
    ring = outline(poly, step, soft=5)
    n = len(ring)
    c = sum(ring, V()) / n
    sxx = sum((p.x - c.x) ** 2 for p in ring)
    syy = sum((p.y - c.y) ** 2 for p in ring)
    sxy = sum((p.x - c.x) * (p.y - c.y) for p in ring)
    a = 0.5 * math.atan2(2 * sxy, sxx - syy)
    u, w = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    lu = [(p - c).dot(u) for p in ring]
    lw = [(p - c).dot(w) for p in ring]
    hu, hw = (max(lu) - min(lu)) / 2, (max(lw) - min(lw)) / 2
    mid = c + u * ((max(lu) + min(lu)) / 2) + w * ((max(lw) + min(lw)) / 2)
    out = []
    for p in ring:
        d = p - mid
        x, y = d.dot(u) / hu, d.dot(w) / hw
        k = (abs(x) ** power + abs(y) ** power) ** (1 / power) or 1.0
        out.append(p.lerp(mid + d / k * 0.98, 1 - keep))
    return out


# Each upright's own outline, read by eye from the reference photos for the best known ones. L and R: half-width on the
# left and right edge (seen from the circle's centre) at 0, 1/4, 1/2, 3/4 and full height, as shares of the plan's half-width.
# lean: metres the top moves to the right and outward. top: height of the top from left to right (metres, never above zero).
SHAPES = {
    # the four uprights under three lintels in the north-east (left to right from inside)
    "29": dict(L=(1.08, 1.06, 1.04, 1.0, 0.96), R=(1.05, 1.0, 0.97, 0.93, 0.9), lean=(0.03, 0.0)),
    "30": dict(L=(1.16, 1.1, 0.98, 0.78, 0.6), R=(1.0, 0.98, 1.0, 0.98, 0.94), lean=(0.07, -0.02)),
    "1": dict(L=(0.94, 0.92, 0.95, 0.98, 1.0), R=(0.96, 1.0, 1.08, 1.06, 0.92), lean=(-0.03, 0.03)),
    "2": dict(L=(1.0, 0.96, 0.92, 0.9, 0.9), R=(1.04, 1.0, 0.95, 0.9, 0.86), lean=(0.02, 0.0)),
    # the trilithons
    "51": dict(L=(1.02, 1.12, 1.06, 0.86, 0.68), R=(1.05, 1.0, 0.98, 0.94, 0.88), lean=(0.09, 0.02)),
    "52": dict(L=(0.98, 0.94, 0.92, 0.9, 0.86), R=(1.08, 1.1, 0.96, 0.86, 0.74), lean=(-0.05, 0.0)),
    "53": dict(L=(1.04, 1.14, 1.1, 0.88, 0.7), R=(0.96, 0.95, 0.96, 0.97, 0.95), lean=(0.08, -0.03)),
    "54": dict(L=(0.9, 0.93, 0.98, 0.9, 0.82), R=(1.12, 1.06, 0.98, 0.9, 0.78), lean=(-0.06, 0.02)),
    "57": dict(L=(1.08, 1.06, 0.92, 0.9, 0.88), R=(1.0, 1.12, 1.08, 0.82, 0.66), lean=(-0.08, 0.0)),
    "58": dict(L=(0.92, 0.9, 0.96, 1.02, 0.9), R=(1.06, 0.98, 0.9, 0.88, 0.8), lean=(0.04, 0.03)),
    # stone 56: tall, narrowing, a step high on one side
    "56": dict(L=(1.12, 1.08, 0.98, 0.9, 0.74), R=(1.06, 1.04, 1.0, 0.96, 0.9), lean=(0.0, 0.0),
               top=(-0.22, -0.16, 0.0, 0.0, 0.0)),
}


def shape_of(k, seed, lintelled):
    r = random.Random(seed * 7919 + 3)
    sh = SHAPES.get(k)
    if sh is None:
        sh = {}
        for side in "LR":
            a, b, end = r.uniform(0.96, 1.14), r.uniform(0.86, 1.14), r.uniform(0.66 if not lintelled else 0.8, 0.98)
            sh[side] = (a, (a + b) / 2 + r.uniform(-0.04, 0.04), b, (b + end) / 2 + r.uniform(-0.05, 0.05), end)
        sh["lean"] = (r.uniform(-0.09, 0.09), r.uniform(-0.05, 0.05))
    sh = dict(sh)
    mid = r.uniform(0.86, 1.08)
    sh["T"] = (1.06, r.uniform(0.96, 1.08), mid, mid * r.uniform(0.9, 1.04), r.uniform(0.74, 0.95))
    if "top" not in sh:
        sh["top"] = (0.0,) * 5 if lintelled else tuple(-r.uniform(0.0, 0.5) for _ in range(5))
    chips = []
    for _ in range(r.randint(2, 4)):              # large bites out of the edges
        chips.append((r.choice((-1, 1)), r.choice((-1, 1)), r.uniform(0.12, 0.96), r.uniform(0.35, 0.75), r.uniform(0.12, 0.26)))
    sh["chips"] = chips
    return sh


def along(tab, x):
    x = max(0.0, min(1.0, x)) * (len(tab) - 1)
    i = min(int(x), len(tab) - 2)
    return tab[i] + (tab[i + 1] - tab[i]) * (x - i)


def edge_chips(seed, thick):
    r = random.Random(seed)
    return [(r.choice((-1, 1)), r.choice((-1, 1)), r.choice((0.0, 1.0, 1.0)), r.uniform(0.2, 0.45), r.uniform(0.04, 0.10)) for _ in range(6)]


def boulder(bm, poly, z0, z1, seed, mat=0, step=0.14, taper=((0, 1.0), (1, 1.0)), lean=(0.0, 0.0), crown=0.0, round_top=0.12,
            round_foot=0.0, rough=0.07, pits=6, cracks=1.0, wobble=0.07, tilt=0.0, slab=False, soft=2, shape=None):
    """One stone: the plan outline lofted from z0 to z1. taper: (share of height, width factor). lean: how far the top is
    moved (east, north). crown: how uneven the top is. round_top: metres over which the edges turn in. pits, hollows and
    cracks are pushed into the surface, so every stone has its own shape."""
    rnd = random.Random(seed)
    off = V((rnd.uniform(-50, 50), rnd.uniform(-50, 50), rnd.uniform(-50, 50)))
    ring = slab_ring(poly, step) if slab else outline(poly, step, soft)
    n = len(ring)
    c = sum(ring, V()) / n
    H = z1 - z0
    rad = sum((p - c).length for p in ring) / n
    rt = min(round_top, H * 0.3)
    rf = min(round_foot, H * 0.3)
    nz = max(8, min(90, int(H / step)))
    levels = []                                   # (z as share of H, inward metres)
    for k in range(nz + 1):
        levels.append((k / nz * (1 - rt / H - rf / H) + rf / H, 0.0))
    for k in (1, 2, 3, 4):
        a = k / 4 * math.pi / 2
        levels.append((1 - rt / H + rt / H * math.sin(a), rt * (1 - math.cos(a)) * 0.9))
    if rf:
        levels = [(rf / H * (1 - math.sin(k / 4 * math.pi / 2)), rf * (1 - math.cos(k / 4 * math.pi / 2)) * 0.9) for k in (4, 3, 2, 1)] + levels

    au = 0.5 * math.atan2(2 * sum((p.x - c.x) * (p.y - c.y) for p in ring), sum((p.x - c.x) ** 2 - (p.y - c.y) ** 2 for p in ring))
    U = V((math.cos(au), math.sin(au), 0))
    out_dir = V((c.x - CEN[0], c.y - CEN[1], 0)).normalized()
    if U.dot(V((out_dir.y, -out_dir.x, 0))) < 0:  # U points to the right of someone standing at the centre
        U = -U
    W = V((-U.y, U.x, 0))
    hu = max(abs((p - c).dot(U)) for p in ring)
    hv = max(abs((p - c).dot(W)) for p in ring)

    def lerp(tab, x):
        for (a, p), (b, q) in zip(tab, tab[1:]):
            if x <= b:
                return p + (q - p) * max(0.0, (x - a) / max(b - a, 1e-6))
        return tab[-1][1]

    def top_h(p):                                 # the crown: shoulders and notches along the top
        return crown * (noise.noise(V((p.x * 1.1, p.y * 1.1, 0)) + off) * 1.4 + 0.5 * noise.noise(V((p.x * 3.0, p.y * 3.0, 3)) + off))

    def place(p, t, inward):
        d = p - c
        L = max(d.length, 1e-4)
        s = lerp(taper, t) * (1.0 + wobble * (3.0 if slab else 2.2) * noise.noise(V((d.x / L * 1.5, d.y / L * 1.5, t * H * (0.3 if slab else 0.7))) + off))
        q = c + d * max(0.08, s - inward / L)
        z = z0 + H * t + top_h(p) * max(0.0, t) ** 3 + tilt * d.x * t
        if shape:
            du, dv = (q - c).dot(U), (q - c).dot(W)
            x = du / hu
            du *= 1.0 + (along(shape["R" if du > 0 else "L"], t) - 1.0) * (1.25 if t > 0.5 else 1.0) if "L" in shape else shape.get("ends", 1.0)
            if "T" in shape:
                dv *= along(shape["T"], t)
            q = c + U * du + W * dv
            if "top" in shape:
                z += along(shape["top"], (x + 1) / 2) * max(0.0, t) ** 5
                lr, lo = shape["lean"]
                q += (V((out_dir.y, -out_dir.x, 0)) * lr + out_dir * lo) * max(t, 0) * H / 4
            if "sag" in shape:                    # a lintel dips a little between its uprights and its edges run unevenly
                z -= shape["sag"] * max(0.0, 1 - x * x) * (0.4 + 0.6 * t)
                z += shape["edge"] * noise.noise(V((x * 3.1, dv * 3.0, t * 5.0)) + off) * (0.4 if t < 0.5 else 1.0)
        return V((q.x + lean[0] * max(t, 0), q.y + lean[1] * max(t, 0), z))

    R = [[bm.verts.new(place(p, t, i)) for p in ring] for t, i in levels]
    faces = []
    for A, B in zip(R, R[1:]):
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((A[i], A[j], B[j], B[i])))
    # the top: rings drawn in to the middle, uneven
    prev = R[-1]
    mid = sum((v.co for v in prev), V()) / n
    inner = max(3, min(12, int(rad / step)))
    for k in range(1, inner):
        f = 1 - k / inner
        cur = []
        for v in R[-1]:
            p = mid + (v.co - mid) * f
            p.z = mid.z + (v.co.z - mid.z) * f ** 3            # the crown's notches fade out, no ridges to the middle
            p.z += crown * 0.9 * noise.noise(V((p.x * 1.4, p.y * 1.4, 7)) + off) * (1 - f)
            cur.append(bm.verts.new(p))
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((prev[i], prev[j], cur[j], cur[i])))
        prev = cur
    m = bm.verts.new(mid + V((0, 0, crown * 0.3 * noise.noise(mid + off))))
    for i in range(n):
        faces.append(bm.faces.new((prev[i], prev[(i + 1) % n], m)))
    faces.append(bm.faces.new(R[0][::-1]))
    for f in faces:
        f.material_index, f.smooth = mat, True
    verts = list({v for f in faces for v in f.verts})
    bm.normal_update()
    hollow = []
    side = [v for v in verts if z0 + 0.3 < v.co.z < z1 - 0.1]
    for _ in range(pits if side else 0):
        v = rnd.choice(side)
        big = rnd.random() < (0.1 if slab else 0.25)
        deep = rnd.uniform(0.07, 0.14) if big else rnd.uniform(0.05, 0.11)
        hollow.append((v.co.copy(), rnd.uniform(0.3, 0.6) if big else rnd.uniform(0.09, 0.22), deep * (0.85 if slab else 1.0)))
    if slab and side:
        for _ in range(int(len(side) / 240)):
            v = rnd.choice(side)
            hollow.append((v.co.copy(), rnd.uniform(0.11, 0.22), rnd.uniform(0.025, 0.06)))
    moves = []
    for v in verts:
        p = v.co
        q = p + off
        if slab:                                  # broad flat faces: grooves run up and down, no level rolls
            g1 = noise.noise(V((q.x * 1.25, q.y * 1.25, q.z * 0.16)))
            d = rough * 0.5 * noise.noise(V((q.x * 0.6, q.y * 0.6, q.z * 0.2))) + rough * 0.14 * noise.noise(q * 2.9)
            if abs(g1) < 0.09:                    # shallow channels cut by rain
                d -= 0.075 * (1 - abs(g1) / 0.09) * max(0.0, min(1.0, 0.6 + 1.6 * noise.noise(q * 0.9)))
            d -= 0.13 * max(0.0, noise.noise(q * 2.4) - 0.25) ** 1.4
            d += 0.018 * noise.noise(q * 1.7 + V((3, 8, 1)))
            w = abs(noise.noise(V((q.x * 0.75, q.y * 0.75, q.z * 1.25)) + V((5, 5, 5))))
            if w < 0.022 and rough > 0.0 and noise.noise(q * 0.5) > 0.3:      # a few cracks
                d -= 0.04 * (1 - w / 0.022)
        else:
            d = rough * 1.6 * noise.fractal(q * 0.85, 1.0, 2.0, 3) + rough * 0.45 * noise.noise(q * 3.7) + rough * 0.25 * noise.noise(q * 9.0)
        for centre, r, depth in hollow:
            k = (p - centre).length / r
            if k < 1:
                d -= depth * (1 - k * k) ** 2
        if cracks and not slab:                   # joints in the rock: thin grooves where a slow noise crosses zero
            w = abs(noise.noise(V((q.x * 0.7, q.y * 0.7, q.z * 1.3))))
            if w < 0.045:
                d -= 0.055 * cracks * (1 - w / 0.045)
        k = 0.25 if p.z < z0 + 0.25 else 1.0
        if slab and v.normal.z < -0.6:
            k = 0.0                               # a dressed, flat underside
        moves.append((v, v.normal.copy() * d * k))
    for v, dv in moves:
        v.co += dv
    for sx, sy, th, r, depth in (shape or {}).get("chips", ()):
        zc = z0 + H * th
        band = [v for v in verts if abs(v.co.z - zc) < 0.25] or verts
        seat = max(band, key=lambda v: sx * (v.co - c).dot(U) / hu + sy * (v.co - c).dot(W) / hv).co.copy()
        for v in verts:
            k = (v.co - seat).length / r * (1.0 + 0.45 * noise.noise(v.co * 4.0 + off))
            if k < 1 and v.co.z > z0 + 0.3:
                inward = V((c.x - v.co.x, c.y - v.co.y, 0))
                v.co += inward.normalized() * min(depth * min(1.0, (1 - k) * 2.2), inward.length * 0.5)
    return verts


def sarsen_mats():
    """Plain warm greys, a little different from stone to stone. postweb.py draws lichen, speckle and streaks on the page."""
    cols = [("sh_sarsen_a", (0.285, 0.272, 0.228)), ("sh_sarsen_b", (0.305, 0.290, 0.242)),
            ("sh_sarsen_c", (0.262, 0.252, 0.214)), ("sh_sarsen_rust", (0.292, 0.268, 0.214))]
    return [pf.simple_mat(nm, c, 0.95) for nm, c in cols]


MEASURES = {}


def build(mp):
    rnd = random.Random(1958)
    S = sarsen_mats()
    blue = [pf.simple_mat("sh_blue_a", (0.115, 0.128, 0.128), 0.95), pf.simple_mat("sh_blue_b", (0.145, 0.150, 0.138), 0.95)]
    turf = pf.simple_mat("sh_foot_tuft", (0.11, 0.19, 0.035), 0.95)
    G0 = g(*CEN)                                  # the builders set the lintels level, whatever the ground does

    def poly_of(k):
        return world(STONES[k])

    def ground_of(P):
        return g(sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P))

    def toward_centre(P, m):
        x, y = sum(p[0] for p in P) / len(P) - CEN[0], sum(p[1] for p in P) / len(P) - CEN[1]
        L = math.hypot(x, y) or 1
        return (-x / L * m, -y / L * m)

    def stone(name, bm, mats):
        o = pf.mesh_obj(name, bm, mats, smooth=True)
        return o

    def any_sarsen(k):
        order = [0, 0, 0, 1, 1, 2, 2, 3]
        return [S[order[(sum(map(ord, k)) * 7 + len(k)) % 8]]]

    tufts = bmesh.new()

    def grass_foot(P, seed, n):                   # longer grass left where the mower cannot reach
        r = random.Random(seed)
        ring = outline(P, 0.2)
        c = sum(ring, V()) / len(ring)
        for _ in range(n):
            p = r.choice(ring)
            d = (p - c).normalized()
            for _ in range(3):
                q = p + d * r.uniform(0.0, 0.2) + V((r.uniform(-0.1, 0.1), r.uniform(-0.1, 0.1), 0))
                z = g(q.x, q.y) - 0.02
                h = r.uniform(0.07, 0.18)
                a = r.uniform(0, math.pi)
                u = V((math.cos(a), math.sin(a), 0)) * 0.025
                tufts.faces.new((tufts.verts.new((q.x - u.x, q.y - u.y, z)), tufts.verts.new((q.x + u.x, q.y + u.y, z)),
                                 tufts.verts.new((q.x + r.uniform(-0.08, 0.08), q.y + r.uniform(-0.08, 0.08), z + h))))

    def standing(k, top, seed, taper, **kw):
        P = poly_of(k)
        kw["shape"] = shape_of(k, seed, k in LINTELLED or any(k in t[0] for t in TRILITHONS))
        kw["step"] = 0.085
        kw["wobble"] = 0.012
        taper = ((0, 1.02), (0.15, 1.0), (1, 0.98))
        bm = bmesh.new()
        kw["slab"] = True
        kw["round_top"] = kw.get("round_top", 0.1) * 0.75
        boulder(bm, P, ground_of(P) - 0.4, top, seed, taper=taper, **kw)
        stone("sarsen_%s" % k, bm, any_sarsen(k))
        grass_foot(P, seed, 70)

    # outer circle
    for i, k in enumerate(LINTELLED):
        P = poly_of(k)
        t = rnd.uniform(0.84, 0.94)
        standing(k, G0 + LINTEL_UNDER + 0.04, 100 + i, ((0, 1.05), (0.1, 1.03), (0.55, 1.0), (1, t)), crown=0.02, round_top=0.1,
                 lean=(rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04)), pits=rnd.randint(4, 8), rough=0.05, wobble=0.025)
    for i, (k, h) in enumerate(PLAIN.items()):
        shape = ((0, 1.05), (0.2, 1.03), (0.62, 0.97), (0.85, 0.9), (1, 0.72))
        if k == "3":
            shape = ((0, 1.05), (0.45, 0.96), (0.66, 0.86), (0.82, 1.03), (1, 0.88))      # the knobbed shoulder
        standing(k, G0 + h, 200 + i, shape, crown=0.14, round_top=0.18, lean=(rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12)), pits=rnd.randint(5, 10), rough=0.06, wobble=0.03)

    # lintels of the circle: curved on plan, edges worn round, each set a little differently
    for i, k in enumerate(["101", "102", "105", "107", "122", "130"]):
        bm = bmesh.new()
        boulder(bm, poly_of(k), G0 + LINTEL_UNDER + 0.02 * (i % 2), G0 + LINTEL_UNDER + LINTEL_T + rnd.uniform(-0.04, 0.03), 300 + i,
                taper=((0, 0.99), (0.3, 1.0), (1, 0.97)), crown=0.04, round_top=0.06, round_foot=0.0, rough=0.05, pits=9, wobble=0.03,
                slab=False, soft=4, cracks=1.0, step=0.085,
                shape={"ends": 0.972, "sag": 0.07, "edge": 0.04, "chips": edge_chips(300 + i, LINTEL_T)})
        stone("sarsen_%s" % k, bm, [S[i % 2]])

    # the three complete trilithons
    for i, (ups, lin, under, th) in enumerate(TRILITHONS):
        for j, k in enumerate(ups):
            P = poly_of(k)
            standing(k, G0 + under + 0.06, 400 + i * 2 + j, ((0, 1.06), (0.14, 1.04), (0.5, 1.0), (0.82, 0.91 + 0.05 * j), (1, 0.84 + 0.06 * j)),
                     crown=0.02, round_top=0.13, lean=toward_centre(P, -0.03), pits=rnd.randint(6, 11), rough=0.06, wobble=0.025, step=0.14)
        bm = bmesh.new()
        boulder(bm, poly_of(lin), G0 + under, G0 + under + th, 450 + i, taper=((0, 0.98), (0.35, 1.01), (1, 0.96)), crown=0.035,
                round_top=0.07, round_foot=0.0, rough=0.055, pits=10, wobble=0.035, step=0.085, slab=True,
                shape={"ends": 0.99, "sag": 0.09, "edge": 0.05, "chips": edge_chips(450 + i, th)})
        stone("sarsen_%s" % lin, bm, [S[i % 3]])

    # stone 56, the tallest, with the peg (tenon) that once held its lintel; stone 60, the other lone upright
    P = poly_of("56")
    standing("56", G0 + TALL["56"], 500, ((0, 1.1), (0.2, 1.07), (0.55, 0.98), (1, 0.84)), crown=0.04, round_top=0.1, lean=(-0.08, -0.08),
             pits=6, rough=0.045, wobble=0.02)
    cx, cy = sum(p[0] for p in P) / len(P) - 0.08, sum(p[1] for p in P) / len(P) - 0.08
    bm = bmesh.new()
    boulder(bm, [(cx + 0.19 * math.cos(a * math.pi / 5), cy + 0.15 * math.sin(a * math.pi / 5)) for a in range(10)], G0 + TALL["56"] - 0.1,
            G0 + TALL["56"] + 0.27, 501, step=0.07, round_top=0.14, rough=0.02, pits=0, cracks=0)
    stone("sarsen_56_tenon", bm, [S[0]])
    standing("60", G0 + TALL["60"], 502, ((0, 1.04), (0.15, 1.02), (0.45, 1.04), (0.75, 0.98), (1, 0.76)), crown=0.2, round_top=0.24,
             lean=(0.1, -0.06), pits=10, rough=0.065, wobble=0.035)

    # fallen sarsens lie in the grass; the ones on top of others are lifted on to them
    for i, (k, h) in enumerate(FALLEN.items()):
        P = poly_of(k)
        z = ground_of(P)
        up = {"156": 0.28, "55b": 0.08, "120": 0.0}.get(k, 0.0)
        bm = bmesh.new()
        boulder(bm, P, z - 0.3 + up, z + h + up, 600 + i, taper=((0, 0.93), (0.35, 1.03), (1, 0.9)), crown=min(0.22, h * 0.25),
                round_top=h * 0.5, rough=0.06 if h > 0.3 else 0.02, pits=int(3 + h * 6), tilt=rnd.uniform(-0.08, 0.08), wobble=0.04)
        stone("sarsen_%s" % k, bm, [pf.bpy.data.materials["sh_sarsen_b"]] if k != "80" else [blue[1]])
        if h > 0.5:
            grass_foot(P, 600 + i, 26)

    # the Altar Stone is cut away where the fallen stones lie on it, so that neither passes through the other
    altar = pf.bpy.data.objects["sarsen_80"]
    for k in ("55b", "156"):
        mod = altar.modifiers.new("under_" + k, "BOOLEAN")
        mod.operation, mod.object, mod.solver = "DIFFERENCE", pf.bpy.data.objects["sarsen_" + k], "EXACT"
    cut = pf.bpy.data.meshes.new_from_object(altar.evaluated_get(pf.bpy.context.evaluated_depsgraph_get()))
    altar.modifiers.clear()
    altar.data = cut

    # bluestones
    for i, (k, h) in enumerate(BLUE.items()):
        P = poly_of(k)
        z = ground_of(P)
        bm = bmesh.new()
        boulder(bm, P, z - 0.25, z + h, 700 + i, step=0.09, taper=((0, 1.0), (0.5, rnd.uniform(0.86, 1.02)), (1, rnd.uniform(0.55, 0.85))),
                crown=min(0.14, h * 0.12), round_top=min(0.2, h * 0.3), rough=0.03, pits=3, cracks=0.5,
                lean=(rnd.uniform(-0.06, 0.06) * h, rnd.uniform(-0.06, 0.06) * h))
        stone("blue_%s" % k, bm, [blue[i % 2]])
        grass_foot(P, 700 + i, 7)
    for i, (k, h) in enumerate(BLUE_DOWN.items()):
        P = poly_of(k)
        z = ground_of(P)
        bm = bmesh.new()
        boulder(bm, P, z - 0.2, z + h, 800 + i, step=0.1, round_top=h * 0.6, crown=h * 0.2, rough=0.025, pits=2, cracks=0.5)
        stone("blue_%s" % k, bm, [blue[i % 2]])

    # the Heel Stone leans about 27 degrees towards the circle, top about 4.7 m up
    P = [(x + CEN[0], y + CEN[1]) for x, y in OSM["96"]]
    hx, hy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)
    P = [(hx + (x - hx) * 0.8, hy + (y - hy) * 0.8) for x, y in P]
    bm = bmesh.new()
    boulder(bm, P, g(hx, hy) - 0.5, g(hx, hy) + 4.7, 900, lean=toward_centre(P, 2.2), taper=((0, 1.04), (0.25, 1.08), (0.6, 0.86), (0.85, 0.66), (1, 0.4)),
            crown=0.12, round_top=0.35, rough=0.11, pits=20)
    o = stone("sarsen_heel", bm, [pf.simple_mat("sh_sarsen_heel", (0.30, 0.275, 0.22), 0.95)])
    MEASURES["heel_height"] = round(max(v.co.z for v in o.data.vertices) - g(hx, hy), 2)
    grass_foot(P, 900, 40)
    for k, h, m in (("95", 0.45, S[3]), ("91", 0.7, S[1]), ("93", 1.15, S[0])):      # Slaughter Stone (lying), two Station Stones
        P = [(x + CEN[0], y + CEN[1]) for x, y in OSM[k]]
        z = ground_of(P)
        bm = bmesh.new()
        boulder(bm, P, z - 0.3, z + h, 910 + int(k), taper=((0, 1.0), (1, 0.75)), crown=h * 0.25, round_top=h * 0.5, rough=0.05, pits=7)
        stone("sarsen_%s" % k, bm, [m])
        grass_foot(P, int(k), 20)

    pf.mesh_obj("stone_foot_tufts", tufts, [turf])["pf_fx"] = 1
    def top(name):
        return max(v.co.z for v in pf.bpy.data.objects[name].data.vertices)
    MEASURES["stone56_height"] = round(top("sarsen_56") - ground_of(poly_of("56")), 2)
    MEASURES["trilithon_height"] = round(top("sarsen_152") - ground_of(poly_of("152")), 2)
    MEASURES["circle_top"] = round(top("sarsen_101") - ground_of(poly_of("101")), 2)
    site(mp, G0)
    return {"height": 7.0, "measures": dict(MEASURES, count_standing=len(LINTELLED) + len(PLAIN), count_lintels=6)}


# ---------------------------------------------------------------------------------------------------------------- round it

def seg_dist(p, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - ax - dx * t, p[1] - ay - dy * t)


def ring_band(bm, prof, gaps, paths, mat_of, centre=CEN, n=360):
    """A low earthwork ring: prof is [(radius, height), ...]; it sinks to nothing in the gaps (compass degrees) and where
    a path crosses it."""
    R = []
    for i in range(n):
        az = i * 360.0 / n
        a = math.radians(az)
        k = 1.0
        for lo, hi in gaps:
            d = max(lo - az, az - hi, 0.0)
            k = min(k, min(1.0, d / 3.0))
        col = []
        for r, h in prof:
            x, y = centre[0] + r * math.sin(a), centre[1] + r * math.cos(a)
            dp = min((seg_dist((x, y), s, t) for s, t in paths), default=99.0)
            kk = k * max(0.0, min(1.0, (dp - 1.4) / 2.0))
            wob = 1.0 + 0.25 * noise.noise(V((x * 0.12, y * 0.12, 0)))
            col.append(bm.verts.new((x, y, g(x, y) + (h * wob * kk if h > 0.02 else h * (1 if kk > 0.3 else -1)))))
        R.append(col)
    for i in range(n):
        A, B = R[i], R[(i + 1) % n]
        for j in range(len(prof) - 1):
            f = bm.faces.new((A[j], A[j + 1], B[j + 1], B[j]))
            f.material_index, f.smooth = mat_of(j, i * 360.0 / n), True


def face_up(bm):
    """Ground shapes must face the sky, or the page lays no snow and no light on them."""
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()


def site(mp, G0):
    root = os.path.dirname(os.path.abspath(__file__))
    osm = json.load(open(os.path.join(root, "map", "osm.json")))
    land = json.load(open(os.path.join(root, "land.json")))
    paths = []
    for r in osm["roads"]:
        if r["k"] in ("path", "footway"):
            paths += [(a, b) for a, b in zip(r["p"], r["p"][1:]) if min(math.hypot(*a), math.hypot(*b)) < 140]

    # ---- the bank and ditch: bank about 100 m across, ditch outside it, a low outer lip. Open to the north-east and south
    bank = pf.simple_mat("sh_bank_grass", (0.115, 0.21, 0.04), 0.97)
    ditch = pf.simple_mat("sh_ditch_grass", (0.08, 0.135, 0.03), 0.97)
    dry = pf.simple_mat("sh_ditch_dry_grass", (0.16, 0.20, 0.06), 0.97)
    bm = bmesh.new()
    prof = [(42.5, 0.0), (44.0, 0.25), (46.0, 0.88), (47.2, 1.0), (48.6, 0.72), (50.4, 0.07), (51.4, 0.04), (52.8, 0.035),
            (54.0, 0.05), (55.4, 0.22), (57.0, 0.34), (58.8, 0.12), (60.0, 0.0)]
    ring_band(bm, prof, [(41.0, 60.0), (170.0, 180.0)], paths, lambda j, az: 1 if 5 <= j <= 7 else (2 if j == 8 else 0))
    face_up(bm)
    pf.mesh_obj("bank_and_ditch_grass", bm, [bank, ditch, dry])["pf_fx"] = 1
    bm = bmesh.new()
    ring_band(bm, [(3.4, 0.0), (4.2, 0.03), (5.4, 0.03), (6.0, 0.0)], [], paths, lambda j, az: 0, centre=(CEN[0] + 60.5, CEN[1] + 49.2), n=48)
    face_up(bm)
    pf.mesh_obj("heel_ditch_grass", bm, [ditch])["pf_fx"] = 1
    # the Avenue: two low parallel banks running north-east from the entrance on the sunrise line
    bm = bmesh.new()
    az = math.radians(49.5)
    u, w = V((math.sin(az), math.cos(az), 0)), V((math.cos(az), -math.sin(az), 0))
    for side in (-11.0, 11.0):
        R = []
        for i in range(90):
            d = 62.0 + i * 3.2
            col = []
            for off, h in ((-2.0, 0.0), (-0.6, 0.22), (0.6, 0.22), (2.0, 0.0)):
                p = V((CEN[0], CEN[1], 0)) + u * d + w * (side + off)
                dp = min((seg_dist(p, s, t) for s, t in paths), default=99.0)
                hh = h * max(0.0, min(1.0, (dp - 1.5) / 2.0)) * min(1.0, (90 - i) / 25.0)
                col.append(bm.verts.new((p.x, p.y, g(p.x, p.y) + (hh if hh > 0.01 else -0.02))))
            R.append(col)
        for A, B in zip(R, R[1:]):
            for j in range(3):
                bm.faces.new((A[j], B[j], B[j + 1], A[j + 1])).smooth = True
    face_up(bm)
    pf.mesh_obj("avenue_grass", bm, [bank])["pf_fx"] = 1

    # ---- the Aubrey Holes that were dug are marked with pale discs in the grass
    disc = pf.simple_mat("sh_aubrey_disc", (0.33, 0.33, 0.30), 0.95)
    bm = bmesh.new()
    for i in list(range(1, 33)) + [55, 56]:
        a = math.radians(52.0 + (i - 1) * 360.0 / 56)
        x, y = CEN[0] + 43.4 * math.sin(a), CEN[1] + 43.4 * math.cos(a)
        if min((seg_dist((x, y), s, t) for s, t in paths), default=99) < 1.3:
            continue
        bm.faces.new([bm.verts.new((x + 0.48 * math.cos(k * math.pi / 8), y + 0.48 * math.sin(k * math.pi / 8), g(x, y) + 0.045)) for k in range(16)])
    pf.mesh_obj("aubrey_discs", bm, [disc])["pf_fx"] = 1

    # ---- the visitor path: a low rope on posts where it comes near, people on the path only
    loop = [(-63, 97), (-45, 70), (-31, 62), (-16, 45), (-14, 37), (-23, 14), (-25, 7), (-32, -8), (-39, -19), (-49, -27), (-59, -35),
            (-62, -41), (-57, -54), (-39, -69), (-25, -76), (-7, -80), (10, -79), (25, -76), (40, -70), (52, -61), (67, -48), (78, -30),
            (83, -13), (86, 6), (87, 23), (86, 44), (73, 48), (56, 55)]
    post = pf.simple_mat("sh_post_timber", (0.07, 0.05, 0.03), 0.9)
    rope = pf.simple_mat("sh_rope", (0.035, 0.032, 0.03), 0.9)
    pf.viewer_wire(rope, 0.018)
    pbm, rbm = bmesh.new(), bmesh.new()

    def inset(p, m):
        dx, dy = CEN[0] - p[0], CEN[1] - p[1]
        L = math.hypot(dx, dy)
        return (p[0] + dx / L * m, p[1] + dy / L * m)

    line = []
    for a, b in zip(loop, loop[1:]):
        L = math.dist(a, b)
        for i in range(int(L / 2.6)):
            f = i / int(L / 2.6)
            line.append(inset((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), 1.5))
    prev = None
    for q in line:
        if math.dist(q, CEN) > 95 or (q[0] > 20 and q[1] > 10):
            prev = None
            continue
        z = g(*q)
        pf.beam(pbm, (q[0], q[1], z - 0.1), (q[0], q[1], z + 0.72), 0.09)
        if prev and math.dist(prev[:2], q) < 5.5:
            mid = ((prev[0] + q[0]) / 2, (prev[1] + q[1]) / 2, (prev[2] + z + 0.66) / 2 - 0.09)
            pf.beam(rbm, prev, mid, 0.035)
            pf.beam(rbm, mid, (q[0], q[1], z + 0.66), 0.035)
        prev = (q[0], q[1], z + 0.66)
    pf.mesh_obj("rope_posts", pbm, [post])["pf_fx"] = 1
    pf.mesh_obj("low_rope", rbm, [rope])["pf_fx"] = 1
    pts = [(x, y, g(x, y) + 0.03) for x, y in loop]
    pf.walk(pts[0:11], people=20, width=2.0)
    pf.walk(pts[9:20], people=15, width=2.0)
    pf.walk(pts[18:], people=13, width=2.0)
    r = random.Random(7)
    for i in (2, 4, 5, 6, 7, 9, 10, 13, 16):
        for _ in range(r.randint(1, 3)):
            x, y = loop[i][0] + r.uniform(-0.8, 0.8), loop[i][1] + r.uniform(-0.8, 0.8)
            x, y = inset((x, y), 0.5)
            pf.stand(x, y, g(x, y) + 0.03, math.degrees(math.atan2(CEN[0] - x, CEN[1] - y)) + r.uniform(-20, 20))

    # ---- jackdaws and rooks on the stones and the grass
    black = pf.simple_mat("sh_bird", (0.012, 0.012, 0.014), 0.55)
    grey = pf.simple_mat("sh_bird_nape", (0.07, 0.072, 0.08), 0.6)
    bm = bmesh.new()

    def bird(x, y, z, a):
        u = V((math.cos(a), math.sin(a), 0))
        c = V((x, y, z + 0.13))
        for centre, rx, rz, m in ((c, 0.14, 0.075, 0), (c + u * 0.11 + V((0, 0, 0.08)), 0.06, 0.055, 1)):
            rings = []
            for k in range(1, 5):
                t = math.pi * k / 5
                rings.append([bm.verts.new(centre + u * (rx * math.cos(t)) + V((-u.y, u.x, 0)) * (rz * math.sin(t) * math.cos(j * math.pi / 3)) + V((0, 0, rz * math.sin(t) * math.sin(j * math.pi / 3)))) for j in range(6)])
            for A, B in zip(rings, rings[1:]):
                for j in range(6):
                    bm.faces.new((A[j], A[(j + 1) % 6], B[(j + 1) % 6], B[j])).material_index = m
            bm.faces.new(rings[0]).material_index = m
            bm.faces.new(rings[-1][::-1]).material_index = m
        pf.beam(bm, c - u * 0.1, c - u * 0.28 + V((0, 0, -0.04)), 0.05)
        pf.beam(bm, (x, y, z - 0.02), c, 0.015)
    for k, top in (("101", LINTEL_UNDER + LINTEL_T), ("102", LINTEL_UNDER + LINTEL_T), ("152", 6.0), ("154", 6.5), ("105", 4.9)):
        P = world(STONES[k])
        cx, cy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)
        for _ in range(r.randint(1, 3)):
            bird(cx + r.uniform(-0.25, 0.25), cy + r.uniform(-0.25, 0.25), G0 + top + 0.02, r.uniform(0, 7))
    for _ in range(26):
        x, y = CEN[0] + r.uniform(-34, 34), CEN[1] + r.uniform(-34, 34)
        if math.dist((x, y), CEN) > 19:
            bird(x, y, g(x, y) + 0.02, r.uniform(0, 7))
    pf.mesh_obj("jackdaws", bm, [black, grey])["pf_fx"] = 1

    # ---- barrows: the round burial mounds on the ridges round about (positions and widths from the map)
    mound = pf.simple_mat("sh_barrow_grass", (0.13, 0.17, 0.045), 0.97)
    bm = bmesh.new()
    for x, y, w in land["barrows"]:
        if math.hypot(x, y) > 2400 or math.hypot(x - CEN[0], y - CEN[1]) < 70:
            continue
        rad = max(7.0, min(w / 2 or 9.0, 30.0))
        h = min(3.2, 0.11 * rad + 0.2)
        n = 18 if math.hypot(x, y) < 900 else 10
        R = []
        for f, hh in ((1.15, -0.1), (0.92, 0.22), (0.7, 0.58), (0.45, 0.86), (0.2, 0.98)):
            R.append([bm.verts.new((x + rad * f * math.cos(i * 2 * math.pi / n), y + rad * f * math.sin(i * 2 * math.pi / n),
                                    g(x + rad * f * math.cos(i * 2 * math.pi / n), y + rad * f * math.sin(i * 2 * math.pi / n)) + h * hh)) for i in range(n)])
        for A, B in zip(R, R[1:]):
            for i in range(n):
                bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i])).smooth = True
        top = bm.verts.new((x, y, g(x, y) + h))
        for i in range(n):
            bm.faces.new((R[-1][i], R[-1][(i + 1) % n], top)).smooth = True
    face_up(bm)
    pf.mesh_obj("barrows_grass", bm, [mound])["pf_fx"] = 1

    # ---- the patchwork of fields (outlines from the map; the crop colours are chosen, not surveyed)
    cols = [(0.36, 0.27, 0.095), (0.115, 0.185, 0.045), (0.20, 0.145, 0.085), (0.27, 0.235, 0.09), (0.085, 0.15, 0.04), (0.16, 0.20, 0.06)]
    mats = [pf.simple_mat("sh_farmland_%d" % i, c, 0.97) for i, c in enumerate(cols)]
    bm = bmesh.new()
    n = 0
    for i, f in enumerate(land["fields"]):
        P = f["p"][:-1] if f["p"][0] == f["p"][-1] else f["p"]
        near = min(math.hypot(*p) for p in P)
        cx, cy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)
        if len(P) < 3 or near < 260 or math.hypot(cx, cy) > 3300:
            continue
        sub = bmesh.new()
        pf.fill_ground(sub, [(p[0], p[1]) for p in P], 0.0)
        me = pf.bpy.data.meshes.new("t")
        sub.to_mesh(me)
        sub.free()
        k = (len(bm.faces), len(bm.verts))
        bm.from_mesh(me)
        pf.bpy.data.meshes.remove(me)
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        for v in bm.verts[k[1]:]:
            v.co.z = g(v.co.x, v.co.y) + 0.035 + 0.002 * (i % 9)
        mi = i % 6 if f["k"] == "farmland" else 4 + i % 2
        for face in bm.faces[k[0]:]:
            face.material_index = mi
            face.normal_update()
            if face.normal.z < 0:
                face.normal_flip()
        n += 1
    pf.mesh_obj("fields_farmland", bm, mats)["pf_fx"] = 1
    pf.log("fields: %d" % n)

    # ---- sheep in the pastures west and south-west, among the barrows
    wool = pf.simple_mat("sh_wool", (0.62, 0.57, 0.47), 1.0)
    face_m = pf.simple_mat("sh_sheep_face", (0.06, 0.05, 0.045), 0.9)
    bm = bmesh.new()

    def blob(c, u, rx, ry, rz, m, nn=8):
        w = V((-u.y, u.x, 0))
        rings = []
        for k in range(1, 5):
            t = math.pi * k / 5
            rings.append([bm.verts.new(c + u * (rx * math.cos(t)) + w * (ry * math.sin(t) * math.cos(j * 2 * math.pi / nn)) + V((0, 0, rz * math.sin(t) * math.sin(j * 2 * math.pi / nn)))) for j in range(nn)])
        for A, B in zip(rings, rings[1:]):
            for j in range(nn):
                f = bm.faces.new((A[j], A[(j + 1) % nn], B[(j + 1) % nn], B[j]))
                f.material_index, f.smooth = m, True
        bm.faces.new(rings[0]).material_index = m
        bm.faces.new(rings[-1][::-1]).material_index = m
    r = random.Random(11)
    for fx, fy, n in ((-300, 40, 22), (-380, -160, 18), (-210, -150, 12), (-470, 180, 16)):
        for _ in range(n):
            x, y, a = fx + r.gauss(0, 22), fy + r.gauss(0, 16), r.uniform(0, 7)
            u = V((math.cos(a), math.sin(a), 0))
            z = g(x, y)
            c = V((x, y, z + 0.62))
            blob(c, u, 0.62, 0.33, 0.34, 0)
            graze = r.random() < 0.65
            blob(c + u * 0.66 + V((0, 0, -0.28 if graze else 0.24)), u, 0.18, 0.12, 0.12, 1, 6)
            w = V((-u.y, u.x, 0))
            for s1 in (-0.3, 0.3):
                for s2 in (-0.17, 0.17):
                    p = c + u * s1 + w * s2
                    pf.beam(bm, (p.x, p.y, g(p.x, p.y) - 0.02), (p.x, p.y, z + 0.45), 0.07, mat=1)
    pf.mesh_obj("sheep", bm, [wool, face_m])["pf_fx"] = 1

    # ---- tree clumps where the map has woods, out to 3 km
    trees = []
    r = random.Random(3)
    from pf_city import inside
    for P in land["woods"]:
        xs, ys = [p[0] for p in P], [p[1] for p in P]
        if min(math.hypot(x, y) for x, y in zip(xs, ys)) > 3000 or min(math.hypot(x, y) for x, y in zip(xs, ys)) < 120:
            continue
        area = (max(xs) - min(xs)) * (max(ys) - min(ys))
        for _ in range(int(min(area / 130, 260))):
            x, y = r.uniform(min(xs), max(xs)), r.uniform(min(ys), max(ys))
            if inside(P, x, y) and math.hypot(x, y) > 780:
                trees.append((x, y, g(x, y), r.uniform(0.8, 1.35), 0 if r.random() < 0.6 else 1, r.uniform(0, 6.3)))
    mp.extra_trees = trees
    pf.log("trees in woods: %d" % len(trees))
