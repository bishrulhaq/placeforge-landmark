"""Great Mosque of Djenne, Mali, after refs/cc_24, cc_11 and cc_12 (the east wall to the market), cc_04 and cc_20 (the south side),
cc_01 (the north side) and cc_17 (the roof). Central tower 16 m above a 75 x 75 m platform that is 3 m high. +x east, +y north.

Everything is hand-shaped mud: every wall is a ring loft with rounded corners, a slight lean and a smooth random wobble, never a
sharp box. The module also adapts the engine's ordinary town to Djenne (earth lanes, mud parapets, no roof machines)."""
import bmesh, bpy, math, os, random, sys
from mathutils import Vector as V, noise
import pf_core as pf
import pf_city as city
import pf_life as life
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

CX, CY = -19.0, -20.0          # middle of the mosque on the map (the mapped outline)
EAST, WEST_HALL, WEST = 7.0, -19.0, -47.0
SOUTH, NORTH = -44.6, 4.6
P = 3.0                        # platform height
PLAT = (-56.5, -57.5, 18.5, 17.5)      # 75 x 75 m
KEEP_OUT = []
TOWN_R = 260.0

MUD, MUD2, PLATM, WOOD, DARK, EGG, POT, RED, ROOF, TOWN, WHITE, BLUE, THATCH, C1, C2, C3, C4, C5, SHADE, TOWN2, TOWN3 = range(21)
rnd = random.Random(1907)
TOWN_WALL = (0.38, 0.23, 0.115)


# ------------------------------------------------------------- the town: what the engine builds, made into Djenne
def _parapet(B, pts, h, wall, hgt=1.0, t=0.3, cap=36):
    t = 0.45
    q = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - q[-1][0], p[1] - q[-1][1]) >= 1.6:
            q.append(p)
    if len(q) < 3 or len(q) > cap:
        return 0
    B.rider = "parapet"
    cop = tuple(min(1.0, c * 1.06) for c in wall)
    for i in range(len(q)):
        (x0, y0), (x1, y1) = q[i], q[(i + 1) % len(q)]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.8:
            continue
        nx, ny, ux, uy = -(y1 - y0) / L, (x1 - x0) / L, (x1 - x0) / L, (y1 - y0) / L
        e = t * 0.25 + 0.01
        if not all(city.inside(pts, a, b) or city.edge_gap(pts, a, b) < 0.5 for a, b in (
                (x0 - ux * e + nx * t, y0 - uy * e + ny * t), (x1 + ux * e + nx * t, y1 + uy * e + ny * t), (x0 - ux * e, y0 - uy * e), (x1 + ux * e, y1 + uy * e))):
            continue
        B.box((x0 + x1) / 2 + nx * t / 2, (y0 + y1) / 2 + ny * t / 2, L + t * 0.5, t, min(hgt, 0.7), math.atan2(y1 - y0, x1 - x0), wall, cop, 0.0, 0.01, z0=h)
    B.rider = False
    return len(q)


# people: the engine's walkers wear shorts and short dresses; in Djenne they get dark skin, long robes and head cloths
_load = life.load_model
_ROBES = ((0.030, 0.045, 0.16), (0.55, 0.53, 0.47), (0.22, 0.045, 0.03), (0.02, 0.12, 0.13), (0.40, 0.23, 0.04), (0.06, 0.03, 0.09))
_count = [0]


def _person(path, name, coll, *a, **k):
    o = _load(path, name, coll, *a, **k)
    if not o or not name.startswith("life_p_"):
        return o
    me = o.data
    model = name.rsplit("_", 1)[0]
    n = _SEEN.setdefault(model, len(_SEEN))
    for i, m in enumerate(me.materials):
        p = m and m.use_nodes and next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
        if not p:
            continue
        r, g, b = p.inputs["Base Color"].default_value[:3]
        low = m.name.lower()
        c = None
        if "hair" in low:
            c = (0.012, 0.009, 0.008)
        elif "skin" in low or (r > 0.08 and 1.15 < r / max(g, 1e-3) < 1.85 and 1.45 < g / max(b, 1e-3) < 2.6):
            c = (0.085, 0.040, 0.020)
        if c:
            nm = pf.simple_mat("dj_p_%s_%d" % (name, i), c, 0.8)
            me.materials[i] = nm
    robe, wrap = pf.simple_mat("dj_robe_%d" % (n % 6), _ROBES[n % 6], 0.85), pf.simple_mat("dj_wrap_%d" % (n % 6), _ROBES[(n + 2) % 6], 0.85)
    me.materials.append(robe)
    me.materials.append(wrap)
    top = max(v.co.z for v in me.vertices)
    head = [v.co for v in me.vertices if v.co.z > top - 0.16]
    hx, hy = sum(v.x for v in head) / len(head), sum(v.y for v in head) / len(head)
    bm = bmesh.new()
    bm.from_mesh(me)
    ri, wi = len(me.materials) - 2, len(me.materials) - 1
    for prof, ox, oy, m, sx, sy in (([(0.25, 0.16), (0.215, 0.55 * top), (0.165, 0.68 * top), (0.23, 0.80 * top), (0.09, 0.85 * top)], 0.0, 0.0, ri, 0.85, 1.0),
                                    ([(0.125, top - 0.09), (0.12, top - 0.01), (0.04, top + 0.06)], hx, hy, wi, 1.0, 1.0)):
        rings = [[bm.verts.new((ox + r * sx * math.cos(math.pi * j / 4), oy + r * sy * math.sin(math.pi * j / 4), z)) for j in range(8)] for r, z in prof]
        for A, B in zip(rings, rings[1:]):
            for j in range(8):
                bm.faces.new((A[j], A[(j + 1) % 8], B[(j + 1) % 8], B[j])).material_index = m
        bm.faces.new(rings[-1]).material_index = m
    bm.to_mesh(me)
    bm.free()
    return o


_SEEN = {}
life.load_model = _person
city.parapet = _parapet
_osm = city.osm_buildings


def _far_only(mp, B, rng):
    every = mp.buildings
    mp.near_houses = [x for x in every if _near(x)]
    mp.buildings = [x for x in every if not _near(x)]
    try:
        return _osm(mp, B, rng) + len(mp.near_houses)
    finally:
        mp.buildings = every


city.osm_buildings = _far_only
_poly, _box = city.Blocks.poly, city.Blocks.box
# the page draws a wall whose rnd is under 0.05 as a corrugated shed: none in a mud town
city.Blocks.poly = lambda self, pts, h, wall, roofc, glass=0.0, rnd=0.5, z0=0.0: _poly(self, pts, h, wall, roofc, glass, max(rnd, 0.06), z0)
city.Blocks.box = lambda self, cx, cy, w, d, h, rot, wall, roofc, glass=0.0, rnd=0.5, z0=0.0, pitch=0.0, top=True: _box(self, cx, cy, w, d, h, rot, wall, roofc, glass, max(rnd, 0.06), z0, pitch, top)
city.roof_gear = lambda *a, **k: None          # no water tanks, plant rooms or air conditioners on a mud roof
city.roof_clutter = lambda *a, **k: None


# ------------------------------------------------------------- shapes
def wob(p, a=0.09):
    """A smooth hand-made unevenness, the same for any two parts that meet."""
    q = V(p) * 0.45
    return V(p) + V((noise.noise(q), noise.noise(q + V((13.1, 5.2, 7.7))), noise.noise(q + V((3.3, 17.9, 1.1))) * 0.5)) * a


def outline(x0, y0, x1, y1, r, step=0.8):
    """A rounded rectangle, anticlockwise, with points every `step` metres."""
    r = max(0.02, min(r, (x1 - x0) * 0.45, (y1 - y0) * 0.45))
    pts = []
    for cx, cy, a0, ex, ey in ((x1 - r, y0 + r, -90, x1, y1 - r), (x1 - r, y1 - r, 0, x0 + r, y1), (x0 + r, y1 - r, 90, x0, y0 + r), (x0 + r, y0 + r, 180, x1 - r, y0)):
        for i in range(4):
            a = math.radians(a0 + 30 * i)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        s = V((cx + r * math.cos(math.radians(a0 + 90)), cy + r * math.sin(math.radians(a0 + 90))))
        e = V((ex, ey))
        n = max(0, int((e - s).length / step))
        for i in range(1, n + 1):
            q = s.lerp(e, i / (n + 1))
            pts.append((q.x, q.y))
    return pts


def block(bm, x0, y0, x1, y1, z0, z1, lean=0.0, r=0.25, m=MUD, a=0.09, crown=0.14, dz=1.1):
    """A soft mud mass: walls that lean in by `lean`, corners of radius r, a rounded top edge."""
    base = outline(x0, y0, x1, y1, r)
    mx, my, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    n = max(2, int((z1 - z0) / dz))
    levels = [(z0 + (z1 - crown - z0) * i / n, lean * i / n) for i in range(n + 1)] + [(z1 - crown * 0.35, lean + crown * 0.4), (z1, lean + crown)]
    rings = []
    for z, d in levels:
        kx, ky = max(0.05, (hx - d) / hx), max(0.05, (hy - d) / hy)
        rings.append([bm.verts.new(wob((mx + (x - mx) * kx, my + (y - my) * ky, z), a)) for x, y in base])
    k = len(base)
    for A, B in zip(rings, rings[1:]):
        for i in range(k):
            j = (i + 1) % k
            f = bm.faces.new((A[i], A[j], B[j], B[i]))
            f.material_index, f.smooth = m, True
    top = bm.faces.new(rings[-1])
    top.material_index = m


def cone(bm, x, y, prof, n=10, sx=1.0, sy=1.0, m=MUD, a=0.04):
    """A rounded pinnacle or buttress: prof [(radius, z)], an oval section."""
    rings = [[bm.verts.new(wob((x + r * sx * math.cos(2 * math.pi * i / n), y + r * sy * math.sin(2 * math.pi * i / n), z), a)) for i in range(n)] for r, z in prof]
    for A, B in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((A[i], A[j], B[j], B[i]))
            f.material_index, f.smooth = m, True
    bm.faces.new(rings[-1]).material_index = m


def pinnacle(bm, x, y, z0, z1, r, n=10, sx=1.0, sy=1.0, m=MUD):
    """A shaft of radius r from z0 that closes in a tall rounded cone at z1."""
    h = min(1.9, (z1 - z0) * 0.6)
    zc = z1 - h
    cone(bm, x, y, [(r * 1.08, z0), (r, (z0 + zc) / 2), (r * 0.97, zc), (r * 0.84, zc + h * 0.42), (r * 0.65, zc + h * 0.72), (r * 0.42, zc + h * 0.91), (r * 0.12, z1)], n, sx, sy, m)


def egg(bm, x, y, z):
    """An ostrich egg on a spire (it stands on the tip at z)."""
    cone(bm, x, y, [(0.03, z - 0.25), (0.03, z + 0.06), (0.10, z + 0.11), (0.135, z + 0.22), (0.10, z + 0.33), (0.03, z + 0.4)], 8, m=EGG, a=0.0)


def toron(bm, p, nx, ny, out=0.6, w=0.36):
    out, w = out * 1.15, w * 1.1
    """A bundle of palm sticks standing out of the wall at p, along the outward normal (nx, ny)."""
    n, t = V((nx, ny, 0)), V((-ny, nx, 0))
    p = V(p)
    for i, dz in ((-1, 0.0), (0, 0.07), (1, 0.0)):
        o = p + t * (i * w / 3) + V((0, 0, dz + rnd.uniform(-0.02, 0.02)))
        e = o + n * (out * rnd.uniform(0.8, 1.08)) + t * rnd.uniform(-0.04, 0.04) + V((0, 0, rnd.uniform(-0.07, 0.01)))
        prism(bm, o - n * 0.3, e, 0.06, 0.048, n=4, mat=WOOD, smooth=False, cap=True)


def opening(bm, p, nx, ny, w, h, arch=0.5, m=DARK, d=0.09, pointed=False):
    """A dark opening proud of the wall face at p (bottom middle): square head (arch 0), round or pointed."""
    n, t, o = V((nx, ny, 0)), V((-ny, nx, 0)), V(p)
    top = [(w / 2, h)] if not arch else []
    if arch:
        k = 8
        for i in range(k + 1):
            c = math.cos(math.pi * i / k)
            s = math.sin(math.pi * i / k)
            top.append((w / 2 * c, h - w * arch + w * arch * (s if not pointed else 1 - abs(c))))
    pts = [(-w / 2, 0), (w / 2, 0)] + top + ([(-w / 2, h)] if not arch else [])
    loft(bm, [[o + t * a + V((0, 0, b)) + n * q for a, b in pts] for q in (-0.15, d)], m)


def stair(bm, x, y, nx, ny, w=2.6, run=4.2, posts=4.6, gate=False):
    """Steps up the platform wall at (x, y), outward normal (nx, ny), between two tall rounded posts."""
    n, t, o = V((nx, ny, 0)), V((-ny, nx, 0)), V((x, y, 0))
    k = 14
    for i in range(k):
        a, b = o + n * (run * (k - i) / k), o - n * 0.4
        z = P * (i + 1) / k
        loft(bm, [[a + t * (-w / 2) + V((0, 0, h)), a + t * (w / 2) + V((0, 0, h)), b + t * (w / 2) + V((0, 0, h)), b + t * (-w / 2) + V((0, 0, h))] for h in (max(0.0, z - P / k - 0.05), z)], PLATM)
    for s in (-1, 1):
        for d, h, r in ((run * 0.72, posts, 0.62), (0.15, posts + 0.6, 0.55)):
            q = o + n * d + t * (s * (w / 2 + 0.45))
            pinnacle(bm, q.x, q.y, -0.3, h, r, m=PLATM)
        q = o + t * (s * (w / 2 + 0.3))                              # the low sloping cheek wall, one piece
        loft(bm, [[q + n * d + t * b + V((0, 0, z)) for d, b in ((0, -0.28), (run, -0.28), (run, 0.28), (0, 0.28))] for z in (-0.3,)]
             + [[q + n * d + t * b + V((0, 0, h)) for d, b, h in ((0, -0.28, P + 0.35), (run, -0.28, 0.75), (run, 0.28, 0.75), (0, 0.28, P + 0.35))]], PLATM)
    if gate:
        for s in (-1, 1):                                            # the wooden leaves, standing open
            q = o + n * (run * 0.72) + t * (s * w / 2 * 0.82)
            loft(bm, [[q + n * a + t * b + V((0, 0, z)) for a, b in ((-0.55, -0.05), (0.55, -0.05), (0.55, 0.05), (-0.55, 0.05))] for z in (0.8, 3.1)], WOOD)


# ------------------------------------------------------------- the mosque
def east_front(b):
    """The qibla wall: three towers, ribbed by buttresses that end in cones, with rows of toron."""
    wtop = P + 8.7
    ncorner = 24.0
    towers = ((-12.4, 4.9, 1.5, 11.0), (0.0, 6.2, 1.9, 11.9), (12.4, 4.9, 1.5, 11.0))
    for s, w, out, sh in towers:
        y = CY + s
        xf = EAST + out
        lean = 0.34
        block(b, EAST - 2.6, y - w / 2, xf, y + w / 2, P - 0.1, P + sh, lean=lean, r=0.3)
        face = lambda z: xf - lean * min(1.0, max(0.0, (z - P) / sh))
        half = lambda z: w / 2 - lean * min(1.0, max(0.0, (z - P) / sh))
        mid = s == 0
        if mid:                                                                       # the crown: four small horns, a block, the spire
            for sy in (-1, 1):
                for x in (xf - lean - 0.45, EAST - 2.0):
                    pinnacle(b, x, y + sy * (half(P + sh) - 0.38), P + sh - 0.4, P + 13.4, 0.33)
            block(b, xf - 3.2, y - 1.6, xf - 0.6, y + 1.6, P + sh - 0.15, P + 13.0, lean=0.2, r=0.4)
            sx, z0, z1, r0 = xf - 1.75, P + 12.8, P + 16.0 - 0.4, 0.68
        else:
            block(b, xf - 3.2, y - 1.5, xf - 0.5, y + 1.5, P + sh - 0.15, P + 12.4, lean=0.45, r=0.7, crown=0.35)
            sx, z0, z1, r0 = xf - 1.75, P + 12.15, P + 15.0 - 0.4, 0.62
        cone(b, sx, y, [(r0, z0), (r0 * 0.8, z0 + (z1 - z0) * 0.25), (r0 * 0.62, z0 + (z1 - z0) * 0.55), (r0 * 0.36, z0 + (z1 - z0) * 0.86), (r0 * 0.14, z1)], 10)
        egg(b, sx, y, z1)
        for z in (z0 + (z1 - z0) * 0.22, z0 + (z1 - z0) * 0.48):
            rr = r0 * (1 - 0.62 * (z - z0) / (z1 - z0))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                toron(b, (sx + dx * rr, y + dy * rr, z), dx, dy, 0.5, 0.24)
        # toron: rows across the face and round the sides
        rows = [2.1 + 1.02 * i for i in range(10)] if mid else [3.1 + 1.05 * i for i in range(8)]
        for i, h in enumerate(rows):
            z = P + h
            if z > P + sh - 0.5:
                continue
            k = 8 if mid else 6
            for j in range(k):
                yy = y - half(z) + 0.42 + (2 * half(z) - 0.84) * j / (k - 1)
                if mid and j in (3, 4) and h < 7.0:                                     # the niche
                    continue
                toron(b, (face(z) + 0.02, yy, z + rnd.uniform(-0.05, 0.05)), 1, 0)
            for sy in (-1, 1):
                toron(b, (face(z) - 0.55, y + sy * (half(z) + 0.02), z), 0, sy)
        for yy, zz, ww in (((-1.5, 8.6, 0.3), (-0.5, 8.6, 0.25), (0.5, 8.6, 0.25), (1.5, 8.6, 0.35), (0.0, 10.6, 0.35)) if mid else ((-0.8, 8.3, 0.3), (0.8, 8.3, 0.4), (0.0, 10.4, 0.3))):
            opening(b, (face(P + zz), y + yy, P + zz), 1, 0, ww, 0.55, arch=0)
        if mid:                                                                       # the raised pointed niche of the mihrab
            line = [(-0.72, 0.1), (-0.72, 5.9), (0.0, 7.1), (0.72, 5.9), (0.72, 0.1)]
            for (a0, h0), (a1, h1) in zip(line, line[1:]):
                prism(b, (face(P + h0) + 0.02, y + a0, P + h0), (face(P + h1) + 0.02, y + a1, P + h1), 0.15, n=8, mat=MUD, cap=True)
            cone(b, face(P + 9.6) + 0.18, y - 0.9, [(0.08, P + 9.4), (0.3, P + 9.55), (0.3, P + 9.75), (0.08, P + 9.9)], 10, sx=0.6, m=WHITE, a=0.0)   # loudspeaker
    # the wall runs between the towers, with its buttresses
    spans = [(-ncorner + 0.55, -12.4 - 2.45, 6), (-12.4 + 2.45, -3.1, 5), (3.1, 12.4 - 2.45, 5), (12.4 + 2.45, ncorner - 0.55, 6)]
    for a, c, n in spans:
        block(b, EAST - 1.0, CY + a - 0.3, EAST, CY + c + 0.3, P - 0.1, wtop, lean=0.08, r=0.15)
        d = (c - a) / n
        for i in range(n):
            y = CY + a + d * (i + 0.5)
            pinnacle(b, EAST + 0.04, y, P - 0.1, P + 9.9 + rnd.uniform(-0.12, 0.12), 0.5, sx=0.78, sy=1.0)
            if i:
                opening(b, (EAST - 0.02, y - d / 2, P + 7.75), 1, 0, 0.3, 0.46, arch=0)
        for i in range(n + 1):                                                       # toron in the bays between the buttresses
            y = CY + a + d * i
            for h in (3.3, 4.65, 6.0, 7.25):
                if 0 < i < n:
                    toron(b, (EAST + 0.02, y, P + h + rnd.uniform(-0.06, 0.06)), 1, 0, 0.55, 0.3)
    for s in (-1, 1):                                                                 # the corner piers
        y = CY + s * ncorner
        block(b, EAST - 1.1, y - 0.75, EAST + 0.55, y + 0.75, P - 0.1, P + 9.7, lean=0.18, r=0.4)
        cone(b, EAST - 0.25, y, [(0.55, P + 9.5), (0.46, P + 10.1), (0.33, P + 10.6), (0.12, P + 11.0)], 10)
        egg(b, EAST - 0.25, y, P + 11.0)
        for h in [2.6 + 1.05 * i for i in range(7)]:
            toron(b, (EAST + 0.55 - 0.18 * h / 9.7, y, P + h), 1, 0)
            toron(b, (EAST - 0.2, y + s * (0.75 - 0.18 * h / 9.7), P + h), 0, s)
        toron(b, (EAST - 0.25, y + s * 0.38, P + 10.3), 0, s, 0.5, 0.2)


def side_walls(b):
    """The south and north sides of the prayer hall, the two square stair towers and the north porch."""
    wtop = P + 8.7
    for ny, yw in ((-1, SOUTH), (1, NORTH)):
        block(b, WEST_HALL, min(yw, yw - ny * 0.9), EAST - 0.98, max(yw, yw - ny * 0.9), P - 0.1, wtop, lean=0.06, r=0.2)
        face = yw + ny * 0.02
        bays = [4.9, 3.0, 1.1, -1.4, -4.2, -7.0, -9.8, -12.4] if ny < 0 else [5.0, 2.6, -0.3, -2.4, -12.8]
        for i, x in enumerate(bays):
            full = (i < 3) if ny < 0 else True
            if full:
                pinnacle(b, x, yw + ny * 0.06, P - 0.1, P + 10.0 + rnd.uniform(-0.15, 0.15), 0.44)
            else:
                pinnacle(b, x, yw + ny * -0.05, P + 7.2, P + 10.0 + rnd.uniform(-0.15, 0.15), 0.4)
        for i in range(len(bays) - 1):
            x = (bays[i] + bays[i + 1]) / 2
            opening(b, (x, face, P + 7.75), 0, ny, 0.34, 0.46, arch=0)
        x = WEST_HALL + 2.9
        while x < EAST - 1.0:                                                          # two rows of toron high on the side walls
            for h in (6.35, 7.25):
                if ny < 0 or not -9.6 < x < -3.8:
                    toron(b, (x, face + ny * 0.1, P + h), 0, ny, 0.55)
            x += 1.45
        if ny < 0:
            for x, h, ww, hh in ((3.9, 3.9, 0.75, 1.7), (3.9, 0.9, 0.0, 0), (-0.2, 1.6, 0.6, 1.3), (-2.8, 3.9, 0.6, 1.4), (-5.6, 1.6, 0.6, 1.25), (-8.4, 1.7, 0.5, 1.15), (-11.1, 1.7, 0.5, 1.15)):
                if ww:
                    opening(b, (x, face + ny * 0.06, P + h), 0, ny, ww, hh)
            for x in (3.4, -5.9):                                                      # two doors with studded red shutters
                opening(b, (x, face + ny * 0.05, P), 0, ny, 1.45, 2.65, arch=0, m=RED, d=0.14)
                opening(b, (x, face + ny * 0.05, P + 2.65), 0, ny, 1.75, 0.55, arch=0, m=RED, d=0.22)
                for k in range(3):
                    for j in range(5):
                        opening(b, (x - 0.42 + 0.42 * k, face + ny * 0.15, P + 0.3 + 0.48 * j), 0, ny, 0.09, 0.09, arch=0, m=WHITE, d=0.06)
        else:                                                                          # the great porch on the north
            block(b, -10.4, yw - 0.4, -3.4, yw + 1.5, P - 0.1, P + 9.5, lean=0.12, r=0.25)
            for x in (-8.6, -5.2):
                opening(b, (x, yw + 1.47, P + 0.05), 0, 1, 1.5, 6.9, arch=0, m=SHADE, d=0.06)
            for x in (-10.1, -6.9, -3.7):
                cone(b, x, yw + 1.35, [(0.42, P - 0.1), (0.36, P + 5.0), (0.33, P + 8.9)], 10)
            for i in range(6):
                pinnacle(b, -10.0 + 1.24 * i, yw + 0.95, P + 9.1, P + 10.7, 0.38)
            for i in range(6):
                toron(b, (-9.9 + 1.2 * i, yw + 1.46, P + 8.0), 0, 1)
        # the square stair tower where the hall meets the court
        y0, y1 = sorted((yw + ny * 1.35, yw - ny * 3.6))
        x0, x1 = WEST_HALL - 2.6, WEST_HALL + 2.4
        block(b, x0, y0, x1, y1, P - 0.1, P + 10.9, lean=0.22, r=0.55, crown=0.3)
        out = yw + ny * 1.35
        for h in (4.6, 5.9, 7.2, 8.5, 9.6):
            f = out - ny * 0.22 * h / 10.9
            for j in range(5):
                toron(b, (x0 + 0.65 + 0.92 * j, f + ny * 0.02, P + h), 0, ny)
            for x, sx in ((x0, -1), (x1, 1)):
                toron(b, (x - sx * 0.22 * h / 10.9, out - ny * 1.2, P + h), sx, 0)
        for x, h in ((-1.2, 2.2), (0.2, 2.6), (1.2, 2.2)):
            opening(b, (WEST_HALL + x, out - ny * 0.05, P + h), 0, ny, 0.35, 0.8 if x else 0.5)


def court(b):
    """The courtyard west of the hall with its galleries and their pointed arches."""
    top = P + 6.4
    block(b, WEST, SOUTH + 0.2, WEST + 4.2, NORTH - 0.2, P - 0.1, top, lean=0.1, r=0.3)               # the west gallery
    for y0, y1 in ((SOUTH + 0.2, SOUTH + 4.2), (NORTH - 4.2, NORTH - 0.2)):
        block(b, WEST + 3.6, y0, WEST_HALL - 1.6, y1, P - 0.1, top, lean=0.08, r=0.25)
    y = SOUTH + 5.6
    while y < NORTH - 5.0:
        opening(b, (WEST + 4.12, y, P), 1, 0, 1.7, 3.8, arch=0.55, pointed=True, m=SHADE)                      # west arcade
        opening(b, (WEST_HALL + 0.02, y, P), -1, 0, 1.7, 4.4, arch=0.55, pointed=True, m=SHADE)                 # the hall's court face
        y += 2.9
    x = WEST + 5.6
    while x < WEST_HALL - 3.4:
        opening(b, (x, SOUTH + 4.12, P), 0, 1, 1.6, 3.6, arch=0.55, pointed=True, m=SHADE)
        opening(b, (x, NORTH - 4.12, P), 0, -1, 1.6, 3.6, arch=0.55, pointed=True, m=SHADE)
        x += 2.8
    # outer pilasters and cones of the west wing
    y = SOUTH + 0.6
    while y <= NORTH - 0.4:
        pinnacle(b, WEST - 0.02, y, P - 0.1, P + 8.0 + rnd.uniform(-0.15, 0.15), 0.4)
        y += 2.44
    for ny, yw in ((-1, SOUTH + 0.2), (1, NORTH - 0.2)):
        x = WEST + 0.7
        while x < WEST_HALL - 3.0:
            pinnacle(b, x, yw + ny * 0.02, P - 0.1, P + 8.0 + rnd.uniform(-0.15, 0.15), 0.4)
            opening(b, (x + 1.2, yw + ny * 0.02, P + 1.6), 0, ny, 0.45, 1.0)
            toron(b, (x + 1.2, yw + ny * 0.02, P + 5.2), 0, ny, 0.5)
            x += 2.5
    for y in (SOUTH + 0.6, NORTH - 0.6):                                                              # taller cones at the west corners
        pinnacle(b, WEST - 0.05, y, P - 0.1, P + 9.4, 0.62)


def roof(b):
    """The flat mud roof of the prayer hall: its parapet and the pot vents with ceramic lids."""
    z = P + 7.9
    block(b, WEST_HALL + 0.05, SOUTH + 0.92, EAST - 0.95, NORTH - 0.92, P + 5.0, z, r=0.2, m=ROOF, a=0.03, crown=0.05, dz=3.0)
    y = SOUTH + 1.6
    while y < NORTH - 1.5:                                                             # the low west parapet above the court, with its cones
        pinnacle(b, WEST_HALL + 0.35, y, z - 0.1, P + 9.4, 0.36)
        y += 2.5
    block(b, WEST_HALL, SOUTH + 0.5, WEST_HALL + 0.6, NORTH - 0.5, z - 0.1, P + 8.5, r=0.2)
    for i in range(9):
        for j in range(13):
            x, y = WEST_HALL + 2.2 + 2.35 * i + rnd.uniform(-0.25, 0.25), SOUTH + 2.9 + 3.6 * j + rnd.uniform(-0.25, 0.25)
            if x > EAST - 3.6 or y > NORTH - 2.6 or (x < WEST_HALL + 3.5 and (y < SOUTH + 4.5 or y > NORTH - 4.5)):
                continue
            cone(b, x, y, [(0.34, z - 0.1), (0.22, z + 0.2), (0.24, z + 0.44)], 8, a=0.0)
            cone(b, x, y, [(0.31, z + 0.43), (0.33, z + 0.5), (0.18, z + 0.6), (0.05, z + 0.68)], 8, m=POT, a=0.0)
    for s in (-12.4, 0.0, 12.4):                                                       # the doorways in the backs of the towers
        opening(b, (EAST - 2.62, CY + s, z), -1, 0, 1.1, 2.3, arch=0.6, pointed=True)


def platform(b):
    x0, y0, x1, y1 = PLAT
    block(b, x0, y0, x1, y1, -0.4, P, lean=0.3, r=1.2, m=PLATM, a=0.14, crown=0.25, dz=0.8)
    # a low rounded kerb wall round the top, broken at the stairs
    gaps = [(x1, CY, 2.4), (x1, CY + 27, 2.0), (CX + 6, y1, 2.4), (CX - 24, y1, 2.0), (CX + 2, y0, 2.4), (x0, CY - 10, 2.4)]
    for ax, fixed, lo, hi, sgn in ((1, x1 - 0.65, y0 + 1.2, y1 - 1.2, x1), (1, x0 + 0.65, y0 + 1.2, y1 - 1.2, x0), (0, y1 - 0.65, x0 + 1.2, x1 - 1.2, y1), (0, y0 + 0.65, x0 + 1.2, x1 - 1.2, y0)):
        cuts = sorted(((g[1] if ax else g[0]) - g[2], (g[1] if ax else g[0]) + g[2]) for g in gaps if abs((g[0] if ax else g[1]) - sgn) < 0.1)
        a = lo
        for c0, c1 in cuts + [(hi, hi)]:
            if c0 - a > 0.5:
                if ax:
                    block(b, fixed - 0.25, a, fixed + 0.25, c0, P - 0.1, P + 0.55, r=0.2, m=PLATM, crown=0.18)
                else:
                    block(b, a, fixed - 0.25, c0, fixed + 0.25, P - 0.1, P + 0.55, r=0.2, m=PLATM, crown=0.18)
            a = c1
    stair(b, x1 - 0.25, CY, 1, 0, 2.9, 4.6, 4.7, gate=True)
    stair(b, x1 - 0.25, CY + 27, 1, 0, 2.2)
    stair(b, CX + 6, y1 - 0.25, 0, 1, 2.9, 4.4, 4.5)
    stair(b, CX - 24, y1 - 0.25, 0, 1, 2.2)
    stair(b, CX + 2, y0 + 0.25, 0, -1, 2.6)
    stair(b, x0 + 0.25, CY - 10, -1, 0, 2.6)                 # clear of the houses mapped on the west side
    for ax, ay in ((x1, CY - 14), (x1, CY + 11), (CX - 12, y0)):                         # wooden rain spouts out of the platform wall
        nx, ny = (1, 0) if ax == x1 else (0, -1)
        prism(b, (ax - nx * 0.3, ay - ny * 0.3, P - 0.75), (ax + nx * 0.65, ay + ny * 0.65, P - 0.9), 0.16, 0.14, n=6, mat=WOOD, cap=True)
    # the walled tombs on the south-east corner of the platform
    ex0, ey0, ex1, ey1 = 8.5, -55.8, 16.8, -47.0
    mx, my = (ex0 + ex1) / 2, (ey0 + ey1) / 2                       # each wall in two lengths, between the posts
    walls = []
    for a0, a1 in ((ex0 + 0.72, mx - 0.4), (mx + 0.4, ex1 - 0.72)):
        walls += [(a0, ey0, a1, ey0 + 0.5), (a0, ey1 - 0.5, a1, ey1)]
    for a0, a1 in ((ey0 + 0.72, my - 0.4), (my + 0.4, ey1 - 0.72)):
        walls += [(ex0, a0, ex0 + 0.5, a1), (ex1 - 0.5, a0, ex1, a1)]
    for bx in walls:
        block(b, *bx, P - 0.1, P + 1.7, lean=0.06, r=0.22)
    for x in (ex0 + 0.25, (ex0 + ex1) / 2, ex1 - 0.25):
        for y in (ey0 + 0.25, (ey0 + ey1) / 2, ey1 - 0.25):
            if not (x == (ex0 + ex1) / 2 and y == (ey0 + ey1) / 2):
                pinnacle(b, x, y, P - 0.1, P + 3.3, 0.46)
    opening(b, (ex0 + 2.0, ey0, P), 0, -1, 1.0, 1.3, arch=0, m=WOOD, d=0.1)
    # the blue notice board by the main stair
    for y in (CY - 7.4, CY - 5.6):
        prism(b, (x1 + 1.6, y, -0.2), (x1 + 1.6, y, 1.5), 0.05, n=6, mat=WOOD)
    box(b, x1 + 1.55, CY - 7.7, x1 + 1.65, CY - 5.3, 0.8, 1.8, BLUE)


# ------------------------------------------------------------- the market square and the town's mud details
def market(b, mp):
    cloths = (C1, C2, C3, C4, C5, WHITE, BLUE)

    def heap(x, y, rx, ry, h, m, z=0.0):
        cone(b, x, y, [(1.0, z - 0.05), (0.92, z + h * 0.5), (0.6, z + h * 0.85), (0.15, z + h)], 9, sx=rx, sy=ry, m=m, a=0.03)

    spots = []
    y = -57.0
    while y < 20.0:
        x = 25.5
        while x < 55.0:
            px, py = x + rnd.uniform(-1.4, 1.4), y + rnd.uniform(-1.4, 1.4)
            x += 5.6
            if (abs(py - CY) < 4.5 and px < 48) or (abs(py - CY) < 3.0):              # the way to the main stair
                continue
            if any(mp.in_building(px + dx, py + dy) for dx in (-2, 0, 2) for dy in (-2, 0, 2)) or mp.in_water(px, py):
                continue
            if rnd.random() < 0.2:
                continue
            spots.append((px, py))
        y += 5.2
    for i, (x, y) in enumerate(spots):
        kind = rnd.random()
        if kind < 0.5:                                                               # a shade: four forked poles, a mat or a cloth
            w, d, h = rnd.uniform(1.1, 1.7), rnd.uniform(0.9, 1.4), rnd.uniform(2.0, 2.5)
            m = THATCH if rnd.random() < 0.65 else rnd.choice(cloths)
            zs = [h + rnd.uniform(-0.18, 0.18) for _ in range(4)]
            cs = [(x - w, y - d), (x + w, y - d), (x + w, y + d), (x - w, y + d)]
            for (cx, cy), z in zip(cs, zs):
                prism(b, (cx, cy, -0.1), (cx, cy, z + 0.08), 0.06, n=5, mat=WOOD)
            loft(b, [[V((cx, cy, z + k)) for (cx, cy), z in zip(cs, zs)] for k in (0.0, 0.09)], m)
        for _ in range(rnd.randint(3, 6)):                                           # goods on the ground: bowls, sacks, bundles
            gx, gy = x + rnd.uniform(-1.5, 1.5), y + rnd.uniform(-1.3, 1.3)
            if rnd.random() < 0.5:
                heap(gx, gy, rnd.uniform(0.3, 0.55), rnd.uniform(0.3, 0.55), rnd.uniform(0.2, 0.6), rnd.choice(cloths + (THATCH, THATCH, WHITE)))
            else:
                cone(b, gx, gy, [(0.2, -0.02), (0.36, 0.22), (0.4, 0.26)], 9, m=rnd.choice((WOOD, POT, WHITE, BLUE)), a=0.0)
                heap(gx, gy, 0.33, 0.33, 0.16, rnd.choice((C2, C4, THATCH, RED)), 0.24)
        a = rnd.uniform(0, 360)
        for k in range(rnd.randint(1, 3)):
            q = pol(rnd.uniform(1.7, 2.4), a + 70 * k)
            if not mp.in_building(x + q.x, y + q.y):
                pf.stand(x + q.x, y + q.y, None, rnd.uniform(0, 360))
    # stacks of cloth along the foot of the platform wall, as in the 2020 photos
    for k in range(70):
        y = rnd.uniform(-52, -30) if k % 2 else rnd.uniform(-12, 12)
        x = PLAT[2] + rnd.uniform(0.8, 2.0)
        if mp.in_building(x, y) or abs(y - (CY + 27)) < 3.2 or -29.5 < y < -24.5:
            continue
        z = 0.0
        for j in range(rnd.randint(2, 6)):
            dx, dy = rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05)
            box(b, x - 0.4 + dx, y - 0.35 + dy, x + 0.4 + dx, y + 0.35 + dy, z - 0.02, z + 0.13, rnd.choice(cloths))
            z += 0.13
    for y0, y1, x in ((-52, -28, 23.0), (-12, 13, 23.5), (-45, 5, 33.0), (-40, 0, 45.0)):
        pf.walk([(x, y0), (x + 1.5, (y0 + y1) / 2), (x, y1)], people=int((y1 - y0) / 2.2), width=3.0)
    pf.walk([(48, CY), (25, CY), (23.3, CY, 0.0), (19.0, CY, P), (14.0, CY, P)], people=10, width=1.6)
    pf.walk([(12, -40, P), (14, CY - 6, P), (13, 10, P)], people=7, width=2.0)
    return len(spots)


NEAR_R = 175.0                  # houses this close to the mosque are modelled here, by hand; the rest are the engine's


def _near(bd):
    p = bd["p"]
    cx, cy = city.centroid(p)
    return math.hypot(cx - CX, cy - CY) < NEAR_R and abs(city.area(p)) >= 6 and not bd.get("minh")


def _height(bd):
    p = bd["p"]
    cx, cy = city.centroid(p)
    r = random.Random(int(cx * 7.31 + cy * 13.7) & 0xffffff)
    ar = abs(city.area(p))
    return 2.4 if ar < 30 else city.height_of(bd, r, ar)      # the smallest mapped footprints are sheds and kiosks


def _ring(p, cham=0.22, step=1.9):
    """The footprint with its corners cut and its long walls divided, and the inward offset direction of every point."""
    q = [V((x, y, 0)) for x, y in p]
    q = [v for i, v in enumerate(q) if (v - q[i - 1]).length > 0.25]
    if len(q) < 3:
        return None
    pts = []
    for i, v in enumerate(q):
        a, c = q[i - 1], q[(i + 1) % len(q)]
        k0, k1 = min(cham, (v - a).length * 0.3), min(cham, (c - v).length * 0.3)
        s0 = v + (a - v).normalized() * k0
        s1 = v + (c - v).normalized() * k1
        pts += [s0, s1]
        L = (c - v).length - k1 - min(cham, (c - v).length * 0.3)
        n = int(L / step)
        e = c + (v - c).normalized() * min(cham, (c - v).length * 0.3)
        pts += [s1.lerp(e, j / (n + 1)) for j in range(1, n + 1)]
    inw = []
    for i, v in enumerate(pts):
        d0 = (v - pts[i - 1]).normalized()
        d1 = (pts[(i + 1) % len(pts)] - v).normalized()
        n0, n1 = V((-d0.y, d0.x, 0)), V((-d1.y, d1.x, 0))
        m = n0 + n1
        m = m.normalized() if m.length > 1e-4 else n0
        inw.append(m / max(0.5, m.dot(n0)))
    return pts, inw


def house(b, p, h, mw):
    """A mud house: uneven walls leaning in a little, a thick rounded parapet, a solid mud roof just below it, closed underneath."""
    got = _ring(p)
    if not got:
        return False
    pts, inw = got
    t = 0.36 if abs(city.area(p)) > 30 else 0.22
    ph = 0.55 if h > 3 else 0.4
    # (inward offset, height, wobble): up the wall, over the rounded parapet, down to the roof
    prof = ((-0.07, -0.08, 0.02), (0.0, h * 0.5, 0.09), (0.05, h + 0.06, 0.07), (0.05, h + ph - 0.12, 0.07), (0.11, h + ph, 0.08), (t - 0.07, h + ph - 0.01, 0.08), (t, h + ph - 0.14, 0.04), (t, h, 0.02))
    rings = [[b.verts.new(wob(v + m * d + V((0, 0, z)), a)) for v, m in zip(pts, inw)] for d, z, a in prof]
    n = len(pts)
    for k, (A, B) in enumerate(zip(rings, rings[1:])):
        for i in range(n):
            j = (i + 1) % n
            f = b.faces.new((A[i], A[j], B[j], B[i]))
            f.material_index, f.smooth = mw, True
    b.faces.new(rings[-1]).material_index = ROOF
    b.faces.new([b.verts.new(v.co) for v in rings[0]][::-1]).material_index = mw
    return True


def town(b, mp):
    """The houses round the mosque, and rounded corner points on the ones further out."""
    FL = float(pf.cfg("region.floor_m", 3.1))
    skip = city.covered(mp.near_houses)
    n = lamps = 0
    for bd in mp.near_houses:
        p = bd["p"]
        if id(bd) in skip:
            continue
        cx, cy = city.centroid(p)
        if mp.kept_out(cx, cy):
            continue
        # a footprint mapped wholly inside a bigger one would stick out of its walls
        if any(o is not bd and abs(city.area(o["p"])) > abs(city.area(p)) and all(city.inside(o["p"], x, y) for x, y in p) for o in mp.near_houses):
            continue
        xs, ys = [x for x, _ in p], [y for _, y in p]        # a house mapped a little over the platform's edge is moved clear of it
        if min(xs) < PLAT[0] < max(xs) + 0.4 and min(ys) < PLAT[3] and max(ys) > PLAT[1]:
            dx = max(xs) - PLAT[0] + 0.45
            p = [(x - dx, y) for x, y in p]
            bd = dict(bd, p=p)
            cx -= dx
        h = _height(bd)
        mw = (TOWN, TOWN2, TOWN3)[rnd.randrange(3)]
        if not house(b, p, h, mw):
            continue
        n += 1
        ar = abs(city.area(p))
        edges = []
        for i in range(len(p)):
            a, c = V((*p[i], 0)), V((*p[(i + 1) % len(p)], 0))
            L = (c - a).length
            if L < 1.6:
                continue
            u = (c - a) / L
            nrm = V((u.y, -u.x, 0))
            mid = a + u * (L / 2) + nrm * 0.7
            edges.append((L, i, a, u, nrm, not mp.in_building(mid.x, mid.y)))
        open_ = sorted([e for e in edges if e[5]], key=lambda e: (-e[0], e[1]))
        if not open_:
            continue
        L, i, a, u, nrm, _ = open_[0]
        d = a + u * (L * (0.5 if L < 5 else rnd.uniform(0.3, 0.7)))
        dh = min(1.85, h - 0.35)
        opening(b, (d.x, d.y, -0.02), nrm.x, nrm.y, 0.9, dh, arch=0, m=WOOD if rnd.random() < 0.88 else RED, d=0.13)
        prism(b, d + u * -0.68 + nrm * 0.1 + V((0, 0, dh + 0.09)), d + u * 0.68 + nrm * 0.1 + V((0, 0, dh + 0.09)), 0.11, n=6, mat=mw, cap=True)      # a mud lintel
        if rnd.random() < 0.07:
            pf.glow(d.x + nrm.x * 0.5, d.y + nrm.y * 0.5, 2.3, 2.3, 0.6)
            lamps += 1
        for L, i, a, u, nrm, _ in open_[:3]:                           # a few small windows, high up
            k = max(1, int(L / 3.2))
            z = h - 1.25
            while z > 1.0:
                for j in range(k):
                    q = a + u * (L * (j + 0.5) / k)
                    if rnd.random() < 0.5 and (z > dh + 0.2 or (q - d).length > 1.1):
                        opening(b, (q.x, q.y, z), nrm.x, nrm.y, 0.42, 0.55, arch=0, m=DARK if rnd.random() < 0.65 else WOOD, d=0.12)
                z -= FL
        for L, i, a, u, nrm, _ in open_[:2]:                           # short drain spouts under the parapet
            for t_ in ((0.22, 0.78) if L > 6 else (0.7,)):
                q = a + u * (L * t_) + V((0, 0, h + 0.05))
                prism(b, q - nrm * 0.2, q + nrm * 0.5 + V((0, 0, -0.1)), 0.085, 0.07, n=5, mat=POT if rnd.random() < 0.5 else WOOD, cap=True)
        if rnd.random() < 0.45 and ar > 35:                            # rounded points on the corners
            ring = _ring(p, 0.22, 99.0)
            for i, (x, y) in enumerate(p):
                pa, pc = p[i - 1], p[(i + 1) % len(p)]
                if (x - pa[0]) * (pc[1] - y) - (y - pa[1]) * (pc[0] - x) > 1.0:
                    q = V((x, y)) + (V((cx, cy)) - V((x, y))).normalized() * 0.3
                    cone(b, q.x, q.y, [(0.3, h + 0.2), (0.25, h + 0.8), (0.17, h + 1.15), (0.05, h + 1.35)], 7, m=mw, a=0.02)
        if rnd.random() < 0.18 and ar > 60 and city.inside(p, cx, cy):      # the stair hatch on the roof
            block(b, cx - 0.8, cy - 0.8, cx + 0.8, cy + 0.8, h - 0.05, h + 1.2, lean=0.08, r=0.35, m=mw, a=0.04, crown=0.18)
    pf.log("djenne: %d near houses modelled, %d door lamps" % (n, lamps))
    for bd in mp.buildings:                                            # further out: corner points only
        p = bd["p"]
        cx, cy = city.centroid(p)
        if _near(bd) or math.hypot(cx, cy) > TOWN_R or mp.kept_out(cx, cy) or bd["k"] in city.SHED or len(p) > 14 or abs(city.area(p)) < 30:
            continue
        r = random.Random(int(cx * 7.31 + cy * 13.7) & 0xffffff)
        h = city.height_of(bd, r, abs(city.area(p)))
        for i, (x, y) in enumerate(p):
            a, c = p[i - 1], p[(i + 1) % len(p)]
            if rnd.random() < 0.3 and (x - a[0]) * (c[1] - y) - (y - a[1]) * (c[0] - x) > 0.5:
                q = V((x, y)) + (V((cx, cy)) - V((x, y))).normalized() * 0.28
                cone(b, q.x, q.y, [(0.28, h + 0.1), (0.23, h + 0.8), (0.14, h + 1.15), (0.04, h + 1.3)], 6, m=TOWN, a=0.02)
    return n


def pirogues(b, mp):
    """Long wooden river canoes drawn up near the banks, resting on the water."""
    n, tries = 0, 0
    while n < 34 and tries < 40000:
        tries += 1
        x, y = rnd.uniform(-650, 650), rnd.uniform(-520, 560)
        if not mp.in_water(x, y) or all(mp.in_water(x + 14 * math.cos(k), y + 14 * math.sin(k)) for k in range(6)):
            continue
        for a in (rnd.uniform(0, 3.14) for _ in range(8)):
            d, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
            if all(mp.in_water(x + d.x * u + t.x * v, y + d.y * u + t.y * v) for u in (-6, -3, 0, 3, 6) for v in (-1.4, 1.4)):
                o, L = V((x, y, 0)), rnd.uniform(3.6, 5.4)
                rings = [[o + d * (u * L) + t * (w * s) + V((0, 0, z + 0.35 * abs(u) ** 3)) for s, z in ((-1, 0.34), (-0.6, -0.1), (0.6, -0.1), (1, 0.34))]
                         for u, w in ((-1, 0.05), (-0.65, 0.55), (0, 0.72), (0.65, 0.55), (1, 0.05))]
                loft(b, rings, WOOD)
                n += 1
                break
    return n


def lanes():
    """Djenne's streets are bare earth: the engine's asphalt becomes sand, its kerbs, pavements and road paint go."""
    o = bpy.data.objects.get("roads")
    if not o:
        return
    bm = bmesh.new()
    bm.from_mesh(o.data)
    gone = [f for f in bm.faces if f.material_index in (1, 2, 3)]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    o.data.materials[0] = pf.simple_mat("dj_lane", (0.30, 0.195, 0.108), 0.95)


def surroundings(mp, M):
    b = bmesh.new()
    stalls = market(b, mp)
    done("dj_market", b, M)
    b = bmesh.new()
    pf.log("djenne: %d pirogues" % pirogues(b, mp))
    done("dj_pirogues", b, M)
    b = bmesh.new()
    houses = town(b, mp)
    done("dj_townmud", b, M)
    pf.log("djenne: %d market spots, %d houses given mud details" % (stalls, houses))


def build(mp):
    night = (1.0, 0.62, 0.30)
    M = [mat("dj_mud", (0.40, 0.232, 0.108), 0.95), mat("dj_mud2", (0.34, 0.20, 0.095), 0.95), mat("dj_platform", (0.36, 0.213, 0.103), 0.95),
         mat("dj_wood", (0.10, 0.052, 0.022), 0.9), mat("dj_dark", (0.028, 0.019, 0.012), 0.9, 0.0, night, 0.25), mat("dj_egg", (0.80, 0.76, 0.66), 0.4),
         mat("dj_pot", (0.34, 0.09, 0.04), 0.7), mat("dj_red", (0.19, 0.045, 0.028), 0.75), mat("dj_roof", (0.44, 0.262, 0.125), 0.97), mat("dj_mud_town", TOWN_WALL, 0.95),
         mat("dj_white", (0.50, 0.46, 0.38), 0.7), mat("dj_blue", (0.06, 0.16, 0.33), 0.7), mat("dj_thatch", (0.30, 0.20, 0.08), 0.95),
         mat("dj_c1", (0.30, 0.05, 0.035), 0.85), mat("dj_c2", (0.45, 0.24, 0.03), 0.85), mat("dj_c3", (0.025, 0.11, 0.09), 0.85), mat("dj_c4", (0.17, 0.17, 0.035), 0.85), mat("dj_c5", (0.09, 0.035, 0.09), 0.85), mat("dj_shade", (0.085, 0.05, 0.026), 0.95), mat("dj_mud_town2", (0.355, 0.215, 0.11), 0.95), mat("dj_mud_town3", (0.425, 0.255, 0.125), 0.95)]
    lanes()
    top = []
    b = bmesh.new()
    east_front(b)
    top = max(v.co.z for v in b.verts)
    side_walls(b)
    court(b)
    roof(b)
    done("dj_mosque", b, M)
    b = bmesh.new()
    platform(b)
    done("dj_platform", b, M)
    pf.DJ_ROUND = lambda mp2: surroundings(mp2, M)
    return {"height": 19.2, "measures": {"tower_above_platform": round(top - P, 2), "platform_side": PLAT[2] - PLAT[0], "platform_height": P,
                                          "hall_depth": EAST - WEST_HALL, "hall_length": round(NORTH - SOUTH, 1), "court_width": WEST_HALL - (WEST + 4.2), "court_length": round(NORTH - SOUTH - 8.4, 1)}}
