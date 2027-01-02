"""The temples of Bagan, Myanmar. The pin is the Ananda Temple.

Modelled by hand from the photos in refs/: Ananda (cc_26 to cc_30, cc_48), Thatbyinnyu (cc_31, cc_32), Shwesandaw (cc_34),
Dhammayangyi (cc_03, cc_09, cc_20), Htilominlo, Sulamani, Gawdawpalin (cc_39, cc_40) and a few smaller ones. The
hundreds of small temples stand on their real mapped footprints (map/temples.json, made by map_split.py) and take one of
six shapes. Their look is invented within what the photos show; their place, size and direction are mapped."""
import json, math, os, random, sys
import bmesh
from mathutils import Vector as V
import pf_core as pf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import mat, loft, box, lathe, prism

rnd = random.Random(1105)
DATA = json.load(open(os.path.join(HERE, "map", "temples.json")))
ANANDA = (-10.9, 4.2)
KEEP_OUT = [(ANANDA[0], ANANDA[1], 98.0), (-500, -228, 52.0), (-179, -782, 42.0), (1401, -649, 55.0), (525, -966, 62.0),
            (1194, 860, 40.0), (-1163, -93, 42.0), (-759, 261, 20.0), (-1030, 605, 18.0), (-1046, -1054, 50.0), (-557, 1, 24.0)]

MEASURES = {"an_span": 88.0, "an_core": 2 * 26.6}      # the model's own plan sizes, checked against the published ones

# material slots, shared by every object
(WHITE, TRIM, SLATE, GOLD, RED, DARK, BRICK, BRICK2, BRICK3, STUCCO, STAIN, PALE, RUST, EARTH, COURT, CROP, STRAW, SOIL, TIN) = range(19)


def materials(pre):
    glow = (1.0, 0.68, 0.36)
    g = lambda k: (glow, k)
    spec = [("white", (0.82, 0.64, 0.40), 0.92, 0.0, g(0.20)), ("trim", (0.62, 0.43, 0.23), 0.92, 0.0, g(0.18)), ("slate", (0.165, 0.14, 0.115), 0.95, 0.0, g(0.16)),
            ("gold", (1.0, 0.60, 0.07), 0.42, 0.28, g(0.75)), ("red", (0.33, 0.045, 0.028), 0.8, 0.0, g(0.2)), ("dark", (0.022, 0.017, 0.014), 0.9, 0.0, None),
            ("brick", (0.35, 0.140, 0.052), 0.95, 0.0, g(0.16)), ("brickold", (0.20, 0.090, 0.043), 0.95, 0.0, g(0.13)), ("brickpale", (0.50, 0.255, 0.105), 0.95, 0.0, g(0.17)),
            ("stucco", (0.52, 0.43, 0.31), 0.93, 0.0, g(0.17)), ("stain", (0.075, 0.062, 0.050), 0.95, 0.0, g(0.12)), ("pale", (0.58, 0.51, 0.39), 0.9, 0.0, g(0.17)),
            ("rust", (0.34, 0.115, 0.032), 0.55, 0.35, g(0.4)), ("earth", (0.56, 0.36, 0.19), 1.0, 0.0, None), ("court", (0.42, 0.24, 0.11), 1.0, 0.0, None),
            ("cropland", (0.155, 0.205, 0.045), 1.0, 0.0, None), ("straw", (0.55, 0.42, 0.15), 1.0, 0.0, None), ("soil", (0.30, 0.125, 0.056), 1.0, 0.0, None),
            ("tin", (0.34, 0.07, 0.04), 0.6, 0.2, None)]
    # after dark only the Ananda is lit (and gilding catches a little light): brick temples stay dark, as out on the plain
    def lit(n):
        if n == "gold":
            return 0.55
        if pre == "an_" and n in ("white", "trim", "red"):
            return 0.22
        return 0.0
    return [mat(pre + n, c, r, m, c if lit(n) else None, lit(n)) for n, c, r, m, gl in spec]


class Pile:
    """Many parts collected in one mesh. Each part is built in its own axes (+X the front) and set down turned by `a` radians at (x, y)."""

    def __init__(self):
        self.v, self.f, self.m, self.s = [], [], [], []

    def put(self, bm, x=0.0, y=0.0, a=0.0, z=0.0):
        co, si = math.cos(a), math.sin(a)
        n = len(self.v)
        bm.verts.index_update()
        for v in bm.verts:
            p = v.co
            self.v.append((x + p.x * co - p.y * si, y + p.x * si + p.y * co, z + p.z))
        for f in bm.faces:
            self.f.append([n + v.index for v in f.verts])
            self.m.append(f.material_index)
            self.s.append(f.smooth)
        bm.free()

    def make(self, name, mats):
        bm = bmesh.new()
        vs = [bm.verts.new(p) for p in self.v]
        for f, m, s in zip(self.f, self.m, self.s):
            try:
                face = bm.faces.new([vs[i] for i in f])
            except ValueError:
                continue
            face.material_index, face.smooth = m, s
        print("bagan: %s %d tris" % (name, sum(len(f) - 2 for f in self.f)))
        return pf.mesh_obj(name, bm, mats, smooth=False)


# ---------------------------------------------------------------- shapes
def sq(hx, hy, z, cx=0.0, cy=0.0):
    return [V((cx - hx, cy - hy, z)), V((cx + hx, cy - hy, z)), V((cx + hx, cy + hy, z)), V((cx - hx, cy + hy, z))]


def red12(h, z, cx=0.0, cy=0.0, s=0.22):
    """A square with stepped corners (twenty points): the plan of a Bagan tower."""
    a, b = h, h * (1 - s)
    c = h * (1 - 2 * s)
    q = [(a, -c), (a, c), (b, c), (b, b), (c, b), (c, a), (-c, a), (-c, b), (-b, b), (-b, c), (-a, c), (-a, -c), (-b, -c), (-b, -b), (-c, -b), (-c, -a), (c, -a), (c, -b), (b, -b), (b, -c)]
    return [V((cx + x, cy + y, z)) for x, y in q]


def block(b, h, z0, z1, m, cx=0.0, cy=0.0, hy=None):
    hy = h if hy is None else hy
    box(b, cx - h, cy - hy, cx + h, cy + hy, z0, z1, m)


def band(b, h, z, t, m, out=0.3, cx=0.0, cy=0.0, hy=None):
    hy = h if hy is None else hy
    box(b, cx - h - out, cy - hy - out, cx + h + out, cy + hy + out, z, z + t, m)


def merlons(b, h, z, m, step=2.0, w=0.75, t=1.0, cx=0.0, cy=0.0, hy=None):
    """The crenels round a terrace: small pointed teeth."""
    hy = h if hy is None else hy
    for hx_, hy_, along in ((h, hy, 0), (h, hy, 1)):
        length = hx_ if along == 0 else hy_
        n = max(2, int(2 * length / step))
        for i in range(n + 1):
            u = -length + 0.3 + (2 * length - 0.6) * i / n
            for s in (-1, 1):
                x, y = (u, s * (hy_ - 0.2)) if along == 0 else (s * (hx_ - 0.2), u)
                dx, dy = (w / 2, 0.18) if along == 0 else (0.18, w / 2)
                base = sq(dx, dy, z - 0.05, cx + x, cy + y)
                top = V((cx + x, cy + y, z + t))
                vs = [b.verts.new(p) for p in base]
                tv = b.verts.new(top)
                for k in range(4):
                    b.faces.new((vs[k], vs[(k + 1) % 4], tv)).material_index = m
                b.faces.new(vs[::-1]).material_index = m


def terrace(b, h, z0, z1, body, cap, teeth=None, cx=0.0, cy=0.0, step=2.0, tooth=1.0, hy=None):
    block(b, h, z0, z1, body, cx, cy, hy)
    band(b, h, z0, (z1 - z0) * 0.16, cap, 0.25, cx, cy, hy)
    band(b, h, z1 - (z1 - z0) * 0.22, (z1 - z0) * 0.22 + 0.06, cap, 0.4, cx, cy, hy)
    if teeth is not None:
        merlons(b, h + 0.35, z1, teeth, step, step * 0.42, tooth, cx, cy, None if hy is None else hy + 0.35)


def weather(b, h, z0, z1, n, seed=1, cx=0.0, cy=0.0, faces=((1, 0), (0, 1), (-1, 0), (0, -1))):
    """Rain streaks and what is left of the lime plaster: ragged patches flat on the brick walls of a square block of half width h."""
    r = random.Random(seed)
    for dx, dy in faces:
        for i in range(n):
            u = r.uniform(-h * 0.9, h * 0.9)
            w = min(r.uniform(0.25, 1.0) * max(0.5, h * 0.09), h - abs(u))
            hh = r.uniform(0.18, 0.62) * (z1 - z0)
            pale = r.random() < 0.38
            top = z1 - r.uniform(0.0, (z1 - z0) * (0.45 if pale else 0.12))
            low = max(z0, top - hh * (0.6 if pale else 1.0))
            mid = low + (top - low) * r.uniform(0.3, 0.7)
            pts = [(-w * r.uniform(0.3, 1), low), (w * r.uniform(0.3, 1), low + (mid - low) * 0.4), (w, mid), (w * r.uniform(0.4, 1), top), (-w * r.uniform(0.4, 1), top - (top - mid) * 0.3), (-w, mid)]
            out = 0.17 + r.random() * 0.04      # proud of the courses
            leaf(b, (cx + dx * h, cy + dy * h, 0.0), (dx, dy), pts, -0.02, out, PALE if pale else (STAIN if r.random() < 0.3 else BRICK2))


def arch(w, h, n=5, pointed=0.5):
    """Outline (u, z) of a pointed arch opening w wide, h high."""
    sp = h - w * (0.5 + 0.28 * pointed)
    pts = [(-w / 2, 0.0), (w / 2, 0.0), (w / 2, sp)]
    for i in range(1, n):
        t = i / n
        pts.append((w / 2 * (1 - t), sp + (h - sp) * math.sin(t * math.pi / 2) ** (1.0 - 0.3 * pointed)))
    pts.append((0.0, h))
    for i in range(n - 1, 0, -1):
        t = i / n
        pts.append((-w / 2 * (1 - t), sp + (h - sp) * math.sin(t * math.pi / 2) ** (1.0 - 0.3 * pointed)))
    pts.append((-w / 2, sp))
    return pts


def leaf(b, o, n, pts, d0, d1, m):
    """A flat shape (u, z) on a wall at o whose outward normal is n, from d0 to d1 out of the wall."""
    n = V((n[0], n[1], 0)).normalized()
    t = V((-n.y, n.x, 0))
    loft(b, [[V(o) + t * u + V((0, 0, z)) + n * d for u, z in pts] for d in (d0, d1)], m)


def window(b, o, n, w, h, frame, crown=True, flames=True, d=0.35, sill=True, plain=False):
    """A Bagan window or door: a dark pointed opening, a proud frame round it, side pilasters and a flamed pediment."""
    n = V((n[0], n[1], 0)).normalized()
    t = V((-n.y, n.x, 0))
    o = V(o)
    if plain:                          # the small temples: frame, opening, one gable
        leaf(b, o, n, arch(w * 1.4, h * 1.12, 2), -0.1, d, frame)
        leaf(b, o, n, arch(w, h * 0.97, 3), d - 0.05, d + 0.05, DARK)
        if crown:
            leaf(b, o, n, [(-w * 0.9, h * 0.86), (w * 0.9, h * 0.86), (0, h * 1.75)], -0.05, d * 0.8, frame)
        return
    for s in (-1, 1):
        a = o + t * s * (w / 2 + w * 0.13) + n * (d * 0.5)
        prism(b, a, a + V((0, 0, h * 0.86)), w * 0.14, n=4, mat=frame, smooth=False, cap=True)
    leaf(b, o, n, arch(w * 1.22, h * 1.10), -0.1, d, frame)
    leaf(b, o, n, arch(w, h * 0.97), d - 0.05, d + 0.04, DARK)
    if sill:
        leaf(b, o + V((0, 0, -0.35)), n, [(-w * 0.9, 0), (w * 0.9, 0), (w * 0.9, 0.38), (-w * 0.9, 0.38)], -0.1, d + 0.3, frame)
    if crown:
        z = h * 0.86
        top = h * 1.72
        leaf(b, o, n, [(-w * 0.82, z), (-w * 0.52, z), (0, h * 1.38), (w * 0.52, z), (w * 0.82, z), (0, top)], -0.05, d * 0.85, frame)
        prism(b, o + V((0, 0, top - 0.2)) + n * d * 0.5, o + V((0, 0, top + h * 0.3)) + n * d * 0.5, w * 0.09, 0.02, n=4, mat=frame, smooth=False)
        if flames:
            for s in (-1, 1):
                for i in range(1, 5):
                    k = i / 5.0
                    u, zz = s * w * 0.82 * (1 - k), z + (top - z) * k
                    leaf(b, o, n, [(u - w * 0.07, zz - 0.05), (u + w * 0.07, zz - 0.05), (u + s * w * 0.13, zz + h * 0.20)], 0.02, d * 0.5, frame)


def pinnacle(b, x, y, z, r, h, body, tip, n=8):
    """A small corner stupa: square foot, bell, rings, point."""
    if r < 0.9:                       # too small to show its rings: a foot and a pointed cone
        loft(b, [sq(r, r, z - 0.2, x, y), sq(r * 0.8, r * 0.8, z + h * 0.24, x, y)], body)
        loft(b, [sq(r * 0.7, r * 0.7, z + h * 0.24, x, y), sq(0.03, 0.03, z + h, x, y)], tip, cap=False)
        return
    block(b, r, z - 0.2, z + h * 0.18, body, x, y)
    band(b, r, z + h * 0.18, h * 0.05, body, r * 0.15, x, y)
    lathe(b, [(r * 0.82, z + h * 0.23), (r * 0.92, z + h * 0.30), (r * 0.66, z + h * 0.40), (r * 0.52, z + h * 0.50), (r * 0.30, z + h * 0.54)], x, y, n, body, False)
    lathe(b, [(r * 0.36, z + h * 0.52), (r * 0.17, z + h * 0.80), (r * 0.24, z + h * 0.83), (r * 0.07, z + h * 0.87), (0.02, z + h)], x, y, n, tip, False)


def hti(b, x, y, z, s):
    """The metal umbrella on top: rings of open gold work and a rod."""
    lathe(b, [(0.15 * s, z - 0.1), (1.0 * s, z + 0.25 * s), (0.28 * s, z + 0.5 * s), (0.75 * s, z + 0.8 * s), (0.2 * s, z + 1.0 * s), (0.5 * s, z + 1.35 * s), (0.08 * s, z + 1.6 * s)], x, y, 10, GOLD, False)
    prism(b, (x, y, z + 1.4 * s), (x, y, z + 3.0 * s), 0.07 * s, 0.03 * s, n=4, mat=GOLD, cap=True)


def bell(b, x, y, z, r, h, body, tip, n=16, umbrella=True):
    """A bell stupa from its lip at z: mouldings, the bell, a ringed spire."""
    lathe(b, [(r * 1.18, z - 0.3), (r * 1.18, z + h * 0.04), (r * 1.02, z + h * 0.05), (r * 1.06, z + h * 0.08), (r * 0.92, z + h * 0.13),
              (r * 0.78, z + h * 0.24), (r * 0.70, z + h * 0.34), (r * 0.48, z + h * 0.41), (r * 0.36, z + h * 0.43)], x, y, n, body, False)
    block(b, r * 0.34, z + h * 0.42, z + h * 0.47, body, x, y)
    prof = [(r * 0.33, z + h * 0.465)]
    rings = 8 if r > 2.4 else 4
    for i in range(rings):
        k = i / float(rings)
        rr = r * (0.34 - 0.24 * k)
        zz = z + h * (0.48 + 0.40 * k)
        prof += [(rr, zz), (rr * 1.18, zz + h * 0.144 / rings), (rr * 0.82, zz + h * 0.304 / rings)]
    prof += [(r * 0.09, z + h * 0.89), (r * 0.13, z + h * 0.92), (0.03, z + h)]
    lathe(b, prof, x, y, n, tip, False)
    if umbrella:
        hti(b, x, y, z + h * 0.955, h * 0.035)


def tower(b, x, y, z, half, h, m, rib, bands=12, niches=True, plain=False):
    """The curved square tower (sikhara): courses that draw in along a swelling curve, a raised strip and niches on each face."""
    def w(k):
        return half * (1.0 - 0.62 * k ** 1.9)
    for i in range(bands):
        k0, k1 = i / bands, (i + 1) / bands
        z0, z1 = z + h * k0, z + h * k1
        dz = z1 - z0
        ring = (lambda h_, z_: sq(h_, h_, z_, x, y)) if plain else (lambda h_, z_: red12(h_, z_, x, y))
        loft(b, [ring(w(k0), z0), ring(w(k1) * 0.985, z1 - dz * 0.22)], m, cap=False)
        loft(b, [ring(w(k1) * 1.035, z1 - dz * 0.22), ring(w(k1) * 1.035, z1)], rib)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for i in range(2 if plain else 6):
            k0, k1 = (i / 2.0 * 0.96, (i + 1) / 2.0 * 0.96) if plain else (i / 6.0 * 0.96, (i + 1) / 6.0 * 0.96)
            p0 = V((x + dx * (w(k0) + 0.1), y + dy * (w(k0) + 0.1), z + h * k0))
            p1 = V((x + dx * (w(k1) + 0.1), y + dy * (w(k1) + 0.1), z + h * k1))
            prism(b, p0, p1, half * 0.13 * (1 - 0.45 * k0), half * 0.13 * (1 - 0.45 * k1), n=4, mat=rib, smooth=False, turn=math.pi / 4)
        if niches:
            for k, s in ((0.04, 1.0), (0.30, 0.72), (0.55, 0.50)):
                window(b, (x + dx * (w(k) + half * 0.10), y + dy * (w(k) + half * 0.10), z + h * k), (dx, dy), half * 0.22 * s, h * 0.13 * s, rib, True, False, half * 0.08, False)


def stair(b, x0, z0, x1, z1, w, m, trim, y=0.0, axis=(1, 0)):
    """A straight flight up a face: from (x0, z0) at the foot to (x1, z1), x measured out from the middle along `axis`."""
    ax, ay = axis
    n = max(4, int((z1 - z0) / 0.5))
    for i in range(n):
        a, c = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        z = z0 + (z1 - z0) * (i + 1) / n
        q = [(min(a, c), -w / 2), (max(a, c), -w / 2), (max(a, c), w / 2), (min(a, c), w / 2)]
        pts = [(u * ax - v * ay + 0, u * ay + v * ax + y) for u, v in q]
        loft(b, [[V((px, py, h)) for px, py in pts] for h in (z - (z1 - z0) / n - 0.35, z)], m)
    for s in (-1, 1):
        off = s * (w / 2 + 0.25)
        p0 = V((x0 * ax - off * ay, x0 * ay + off * ax + y, z0 + 0.3))
        p1 = V((x1 * ax - off * ay, x1 * ay + off * ax + y, z1 + 0.5))
        prism(b, p0, p1, 0.35, n=4, mat=trim, smooth=False, cap=True)


def turned(build, pile, x, y, a, z=0.0):
    b = bmesh.new()
    build(b)
    pile.put(b, x, y, a, z)


def compass(bearing):
    """The turn that points the front (+X) to a compass bearing."""
    return math.radians(90.0 - bearing)


# ---------------------------------------------------------------- the Ananda
def ananda(b):
    """Core 53 m square, walls 12 m, four porches 17 m deep (88 m end to end), gilded tower to 51 m. Front (+X) is east."""
    H = 26.6
    PE = 44.0                                   # porch end from the middle
    PW = 12.2                                   # porch half width
    band(b, H, -0.4, 1.3, TRIM, 1.0)
    block(b, H, 0.0, 12.0, WHITE)
    band(b, H, 5.6, 0.45, TRIM, 0.35)
    band(b, H, 10.6, 0.5, TRIM, 0.45)
    band(b, H, 11.6, 0.55, STUCCO, 0.75)
    merlons(b, H + 0.7, 12.1, WHITE, 1.5, 0.75, 1.25)
    dirs = ((1, 0), (0, 1), (-1, 0), (0, -1))
    for dx, dy in dirs:
        tx, ty = -dy, dx
        # the core face either side of the porch: pilasters, two rows of windows
        for s in (-1, 1):
            for u in (PW + 1.4, PW + 6.0, PW + 10.6, H - 0.7):
                p = (dx * (H + 0.18) + tx * s * u, dy * (H + 0.18) + ty * s * u)
                box(b, p[0] - 0.42, p[1] - 0.42, p[0] + 0.42, p[1] + 0.42, 0.0, 11.4, TRIM)
            for u in (PW + 3.7, PW + 8.3, PW + 12.4):
                for z, w, h in ((1.4, 1.25, 2.5), (6.5, 1.15, 2.2)):
                    window(b, (dx * H + tx * s * u, dy * H + ty * s * u, z), (dx, dy), w, h, STUCCO if z < 5 else WHITE, True, True, 0.5)
        # the porch: walls 9 m, a two-tier roof, a tall flamed gable over the door
        cx, cy = dx * (H + PE) / 2, dy * (H + PE) / 2
        L = (PE - H) / 2
        hx, hy = (L, PW) if dx else (PW, L)
        box(b, cx - hx, cy - hy, cx + hx, cy + hy, -0.4, 9.0, WHITE)
        for z, t, out, m in ((-0.4, 1.3, 0.8, TRIM), (5.3, 0.35, 0.3, TRIM), (8.5, 0.57, 0.6, STUCCO)):
            box(b, cx - hx - out, cy - hy - out, cx + hx + out, cy + hy + out, z, z + t, m)
        merlons(b, hx + 0.55, 9.1, WHITE, 1.4, 0.7, 1.0, cx, cy, hy + 0.55)
        # stepped roof of the porch, then a ridge roof
        for k, (half, z0, z1) in enumerate(((8.4, 9.0, 11.2), (5.6, 11.2, 13.2))):
            hx2, hy2 = (L - 0.6 - k * 0.8, half) if dx else (half, L - 0.6 - k * 0.8)
            ox, oy = cx - dx * (0.6 + k * 0.4), cy - dy * (0.6 + k * 0.4)
            box(b, ox - hx2, oy - hy2, ox + hx2, oy + hy2, z0 - 0.1, z1, WHITE)
            box(b, ox - hx2 - 0.35, oy - hy2 - 0.35, ox + hx2 + 0.35, oy + hy2 + 0.35, z1 - 0.35, z1 + 0.07, SLATE)
            merlons(b, hx2 + 0.3, z1, TRIM, 1.3, 0.6, 0.8, ox, oy, hy2 + 0.3)
        for s in (-1, 1):                     # porch corner stupas
            q = (dx * (PE - 0.9) + tx * s * (PW - 0.9), dy * (PE - 0.9) + ty * s * (PW - 0.9))
            pinnacle(b, q[0], q[1], 9.0, 1.15, 5.6, WHITE, TRIM)
        face = (dx * PE, dy * PE, 0.0)
        window(b, face, (dx, dy), 4.6, 7.4, WHITE, True, True, 1.1, False)
        window(b, (face[0] + dx * 0.9, face[1] + dy * 0.9, 0.0), (dx, dy), 3.2, 5.6, TRIM, True, True, 0.5, False)
        # the great gable
        leaf(b, (dx * (PE + 0.1), dy * (PE + 0.1), 8.6), (dx, dy), [(-7.6, 0), (7.6, 0), (7.6, 0.8), (4.8, 2.0), (3.6, 1.8), (2.2, 4.4), (0, 7.8), (-2.2, 4.4), (-3.6, 1.8), (-4.8, 2.0), (-7.6, 0.8)], -0.5, 0.35, WHITE)
        for s in (-1, 1):
            for u, z in ((7.4, 9.3), (5.9, 10.2), (4.5, 10.45), (3.1, 11.8), (2.1, 13.3), (1.1, 14.9)):
                leaf(b, (dx * (PE + 0.3) + tx * s * u, dy * (PE + 0.3) + ty * s * u, z), (dx, dy), [(-0.45, 0), (0.45, 0), (s * 0.55, 1.9)], -0.2, 0.15, WHITE)
            for u in (8.6, 10.9):
                for z, w, h in ((1.6, 1.0, 2.4),):
                    window(b, (dx * PE + tx * s * u, dy * PE + ty * s * u, z), (dx, dy), w, h, STUCCO, True, False, 0.45)
            for u in (PW * s,):               # porch side windows
                for v in (31.0, 36.0, 40.5):
                    q = (dx * v + tx * u, dy * v + ty * u, 1.8)
                    window(b, q, (tx * s, ty * s), 1.2, 2.7, STUCCO, True, False, 0.45)
        prism(b, (dx * (PE + 0.1), dy * (PE + 0.1), 16.2), (dx * (PE + 0.1), dy * (PE + 0.1), 18.6), 0.25, 0.04, n=5, mat=GOLD)
        # the shrine on the roof where the porch meets the core: a red foot, a small gilded tower
        sx, sy = dx * 19.4, dy * 19.4
        block(b, 2.4, 12.0, 17.2, RED, sx, sy)
        for z in (12.6, 14.4, 16.6):
            band(b, 2.4, z, 0.45, RED, 0.35, sx, sy)
        window(b, (sx + dx * 2.4, sy + dy * 2.4, 13.0), (dx, dy), 1.2, 2.4, GOLD, True, False, 0.35)
        tower(b, sx, sy, 17.2, 1.9, 5.4, GOLD, GOLD, 6, False)
        bell(b, sx, sy, 22.6, 0.9, 5.0, GOLD, GOLD, 10)
    # the four receding roofs, dark with weather, their crenels, and the little stupas at every corner
    for i, (half, z0, z1) in enumerate(((22.4, 12.0, 14.6), (17.8, 14.6, 17.2), (13.8, 17.2, 19.6), (10.4, 19.6, 21.9))):
        terrace(b, half, z0, z1, STUCCO if i % 2 == 0 else SLATE, SLATE, WHITE if i < 2 else STUCCO, step=1.5, tooth=0.9)
        for sx in (-1, 1):
            for sy in (-1, 1):
                pinnacle(b, sx * (half - 0.9), sy * (half - 0.9), z1, 1.1 - 0.12 * i, 5.2 - 0.6 * i, WHITE if i < 2 else STUCCO, TRIM)
        for dx, dy in dirs:
            window(b, (dx * half, dy * half, z0 + 0.25), (dx, dy), 1.5, (z1 - z0) * 0.9, WHITE, True, True, 0.45, False)
            for s in (-1, 1):
                for u in (half * 0.38, half * 0.70):
                    window(b, (dx * half - dy * s * u, dy * half + dx * s * u, z0 + 0.35), (dx, dy), 0.8, (z1 - z0) * 0.55, STUCCO, True, False, 0.3, False)
                    pinnacle(b, dx * (half - 0.4) - dy * s * u, dy * (half - 0.4) + dx * s * u, z1, 0.45, 2.0, STUCCO, TRIM, 6)
    for sx in (-1, 1):                          # the larger stupas at the corners of the walls
        for sy in (-1, 1):
            pinnacle(b, sx * (H - 1.4), sy * (H - 1.4), 12.1, 1.9, 8.6, WHITE, TRIM, 10)
    block(b, 8.0, 21.8, 23.4, WHITE)
    band(b, 8.0, 23.0, 0.45, GOLD, 0.35)
    for sx in (-1, 1):
        for sy in (-1, 1):
            pinnacle(b, sx * 7.2, sy * 7.2, 23.4, 0.75, 3.6, GOLD, GOLD)
    tower(b, 0, 0, 23.4, 6.6, 14.4, GOLD, GOLD, 16)
    bell(b, 0, 0, 37.4, 2.15, 13.6, GOLD, GOLD, 16, False)
    hti(b, 0, 0, 49.0, 0.65)


def ananda_grounds(b):
    """The paved court, the low white wall with its four gates and the roofed walks up to the porches."""
    pf.fill(b, [(-97, -97), (97, -97), (97, 97), (-97, 97)], 0.05, COURT)
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        tx, ty = -dy, dx
        for s in (-1, 1):
            a = (dx * 92 + tx * s * 7, dy * 92 + ty * s * 7)
            c = (dx * 92 + tx * s * 92, dy * 92 + ty * s * 92)
            box(b, min(a[0], c[0]) - 0.35, min(a[1], c[1]) - 0.35, max(a[0], c[0]) + 0.35, max(a[1], c[1]) + 0.35, -0.2, 2.0, WHITE)
            for k in range(0, 23):
                u = 7 + k * 3.85
                q = (dx * 92 + tx * s * u, dy * 92 + ty * s * u)
                block(b, 0.5, 2.0, 2.35, TRIM, q[0], q[1])
            block(b, 1.5, -0.2, 4.6, WHITE, a[0], a[1])
            pinnacle(b, a[0], a[1], 4.6, 1.2, 4.2, WHITE, TRIM)
        # the walk: white posts, a red tin roof in two steps
        for k in range(0, 10):
            v = 47.0 + k * 4.9
            for s in (-1, 1):
                q = (dx * v + tx * s * 3.4, dy * v + ty * s * 3.4)
                block(b, 0.28, -0.2, 3.5, WHITE, q[0], q[1])
        for half, z in ((4.4, 3.4), (2.6, 4.12)):
            m0, m1 = 46.2, 92.6
            roof = []
            for v in (m0, m1):
                roof.append([V((dx * v + tx * u, dy * v + ty * u, zz)) for u, zz in ((-half, z), (0, z + half * 0.34), (half, z), (half, z - 0.18), (0, z + half * 0.34 - 0.2), (-half, z - 0.18))])
            loft(b, roof, TIN)
        box(b, *(lambda q, r: (min(q[0], r[0]), min(q[1], r[1]), max(q[0], r[0]), max(q[1], r[1])))((dx * 46 + tx * 2.4, dy * 46 + ty * 2.4), (dx * 97 + tx * -2.4, dy * 97 + ty * -2.4)), 0.0, 0.12, PALE)
    for sx in (-1, 1):                                                                     # small white shrines in the court corners
        for sy in (-1, 1):
            terrace(b, 3.6, 0.0, 1.6, WHITE, TRIM, WHITE, sx * 66, sy * 66, 1.2, 0.6)
            bell(b, sx * 66, sy * 66, 1.6, 2.3, 9.0, WHITE, GOLD, 12)


# ---------------------------------------------------------------- the other great temples
def thatbyinnyu(b):
    """About 66 m to the tip. A broad terraced lower storey, a tall upper cube, three roofs, a bulb and a rusty spire. White plaster, streaked black."""
    def face_strips(half, z0, z1, n=26):
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            for i in range(n):
                u = -half + 2 * half * (i + rnd.uniform(0.15, 0.85)) / n
                w = rnd.uniform(0.5, 2.0)
                top = z1 - rnd.uniform(0.0, 1.2)
                low = z0 + rnd.uniform(0.0, (z1 - z0) * 0.65)
                leaf(b, (dx * half - dy * u, dy * half + dx * u, low), (dx, dy), [(-w / 2, 0), (w / 2, 0), (w / 2, top - low), (-w / 2, top - low)], 0.0, 0.04 + rnd.random() * 0.03, STAIN if rnd.random() < 0.75 else SLATE)

    H, U = 30.0, 21.5
    band(b, H, -0.3, 1.4, SLATE, 1.6)
    block(b, H, 0.0, 9.4, STUCCO)
    face_strips(H, 0.2, 9.0, 30)
    band(b, H, 8.2, 1.2, SLATE, 0.7)
    merlons(b, H + 0.6, 9.4, STUCCO, 1.8, 0.8, 1.2)
    terrace(b, 26.0, 9.4, 11.6, STUCCO, SLATE, STUCCO)
    for sx in (-1, 1):
        for sy in (-1, 1):
            pinnacle(b, sx * 28.0, sy * 28.0, 9.4, 1.9, 8.8, STUCCO, RUST)
            pinnacle(b, sx * 24.2, sy * 24.2, 11.6, 1.1, 5.0, STUCCO, RUST)
    block(b, U, 9.4, 29.0, STUCCO)
    face_strips(U, 11.8, 28.4, 30)
    for z, t, out in ((20.0, 0.6, 0.35), (27.6, 0.5, 0.5), (28.4, 0.7, 0.9)):
        band(b, U, z, t, SLATE if z > 28 else STUCCO, out)
    merlons(b, U + 0.8, 29.1, STUCCO, 1.6, 0.7, 1.1)
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        for s in (-1, 1):
            for u in (U - 0.8, U * 0.62, U * 0.22):
                q = (dx * (U + 0.25) - dy * s * u, dy * (U + 0.25) + dx * s * u)
                box(b, q[0] - 0.5, q[1] - 0.5, q[0] + 0.5, q[1] + 0.5, 11.4, 27.6, PALE)
        for s in (-1, 1):
            window(b, (dx * U - dy * s * 13.4, dy * U + dx * s * 13.4, 13.0), (dx, dy), 2.0, 4.2, PALE, True, True, 0.7)
            window(b, (dx * U - dy * s * 13.4, dy * U + dx * s * 13.4, 22.0), (dx, dy), 1.4, 2.8, PALE, True, False, 0.6)
        window(b, (dx * U, dy * U, 11.6), (dx, dy), 4.8, 8.6, PALE, True, True, 1.3, False)
        for s in (-1, 1):
            window(b, (dx * H - dy * s * 10, dy * H + dx * s * 10, 1.0), (dx, dy), 2.2, 4.4, PALE, True, False, 0.7)
            window(b, (dx * H - dy * s * 20, dy * H + dx * s * 20, 1.0), (dx, dy), 2.2, 4.4, PALE, True, False, 0.7)
    # the east porch
    box(b, H - 0.5, -11.0, H + 13.0, 11.0, -0.3, 8.0, STUCCO)
    box(b, H - 0.5, -11.5, H + 13.5, 11.5, 7.4, 8.4, SLATE)
    merlons(b, 6.8, 8.4, STUCCO, 1.6, 0.7, 1.0, H + 6.5, 0.0, 11.2)
    box(b, H - 0.5, -7.0, H + 9.0, 7.0, 8.4, 13.0, STUCCO)
    band(b, 4.7, 12.4, 0.6, SLATE, 0.4, H + 4.2, 0.0, 7.0)
    window(b, (H + 13.0, 0.0, 0.0), (1, 0), 4.4, 7.0, PALE, True, True, 1.2, False)
    for s in (-1, 1):
        pinnacle(b, H + 12.0, s * 10.0, 8.4, 1.2, 5.4, STUCCO, RUST)
    for i, (half, z0, z1) in enumerate(((17.8, 29.0, 32.2), (14.4, 32.2, 35.4), (11.0, 35.4, 39.0))):
        terrace(b, half, z0, z1, STUCCO, SLATE, STUCCO, step=1.5)
        face_strips(half, z0 + 0.2, z1 - 0.3, 14)
        for sx in (-1, 1):
            for sy in (-1, 1):
                pinnacle(b, sx * (half - 0.6), sy * (half - 0.6), z1, 1.25 - 0.2 * i, 6.2 - 0.9 * i, STUCCO, RUST)
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            window(b, (dx * half, dy * half, z0 + 0.3), (dx, dy), 1.8, (z1 - z0) * 1.0, PALE, True, False, 0.5, False)
    terrace(b, 7.4, 39.0, 42.0, STUCCO, SLATE, STUCCO, step=1.4)
    loft(b, [red12(5.0, 42.0), red12(5.3, 44.6), red12(4.6, 47.4), red12(3.0, 49.6), red12(1.7, 50.6)], STUCCO)
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        window(b, (dx * 5.1, dy * 5.1, 43.0), (dx, dy), 1.6, 3.0, PALE, True, False, 0.4, False)
    bell(b, 0, 0, 50.0, 2.9, 15.2, STUCCO, RUST, 12)


def shwesandaw(b):
    """About 52 m: five square brick terraces with whitened crenels and a stair up each face, two eight-sided stages, a pale bell."""
    halves = (25.0, 21.5, 18.2, 15.0, 11.8)
    z = 0.0
    for i, h in enumerate(halves):
        top = z + 5.0 - i * 0.3
        body = BRICK if i < 3 else STUCCO
        terrace(b, h, z, top, body, BRICK2 if i < 3 else SLATE, BRICK if i < 2 else PALE, step=1.5, tooth=0.95)
        for sx in (-1, 1):
            for sy in (-1, 1):
                block(b, 1.0, top, top + 1.6, PALE if i > 1 else BRICK, sx * (h - 0.7), sy * (h - 0.7))
        z = top
    for axis in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        x0, zz = 31.0, 0.0
        for i, h in enumerate(halves):
            top = zz + 5.0 - i * 0.3
            stair(b, h + 3.2, zz, h - 0.1, top, 3.0, BRICK2, RED, axis=axis)
            zz = top
    lathe(b, [(11.0, z), (11.0, z + 1.6), (10.0, z + 1.8), (10.0, z + 3.4), (8.6, z + 3.6), (8.6, z + 5.0), (9.0, z + 5.4)], 0, 0, 8, STUCCO, False, 22.5, 382.5)
    bell(b, 0, 0, z + 5.2, 7.2, 51.0 - z - 5.2, PALE, STUCCO, 20)


def dhammayangyi(b):
    """The massive one: a 72 m square, six brick terraces with corner turrets, a blunt top (its tower was never finished), porches on four sides."""
    H = 30.0
    band(b, H, -0.3, 1.2, BRICK2, 1.2)
    block(b, H, 0.0, 12.5, BRICK)
    band(b, H, 11.4, 1.1, BRICK2, 0.8)
    merlons(b, H + 0.7, 12.5, BRICK3, 1.9, 0.9, 1.3)
    for z in (2.2, 4.4, 6.4, 8.6, 10.2):                          # brick courses standing a little proud
        band(b, H, z, 0.16, BRICK2 if z != 6.4 else BRICK3, 0.16 if z != 6.4 else 0.45)
    weather(b, H, 0.4, 11.2, 22, 5)
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        tx, ty = -dy, dx
        for s in (-1, 1):
            for u in (14.4, 19.5, 24.5, 29.4):                    # pilasters between the window bays
                p = (dx * (H + 0.2) + tx * s * u, dy * (H + 0.2) + ty * s * u)
                box(b, p[0] - 0.4, p[1] - 0.4, p[0] + 0.4, p[1] + 0.4, 0.0, 11.4, BRICK3)
            for u in (17.0, 22.0, 27.0):
                window(b, (dx * H + tx * s * u, dy * H + ty * s * u, 1.6), (dx, dy), 1.7, 3.6, BRICK3, True, True, 0.7)
                window(b, (dx * H + tx * s * u, dy * H + ty * s * u, 7.6), (dx, dy), 1.0, 2.0, BRICK3, True, False, 0.4)
        cx, cy = dx * (H + 6.0), dy * (H + 6.0)
        hx, hy = (6.5, 13.0) if dx else (13.0, 6.5)
        box(b, cx - hx, cy - hy, cx + hx, cy + hy, -0.3, 11.0, BRICK)
        box(b, cx - hx - 0.5, cy - hy - 0.5, cx + hx + 0.5, cy + hy + 0.5, 10.2, 11.2, BRICK2)
        merlons(b, hx + 0.4, 11.2, BRICK3, 1.8, 0.8, 1.1, cx, cy, hy + 0.4)
        hx2, hy2 = (5.0, 7.5) if dx else (7.5, 5.0)
        box(b, cx - dx - hx2, cy - dy - hy2, cx - dx + hx2, cy - dy + hy2, 11.0, 15.0, BRICK)
        window(b, (dx * (H + 12.5), dy * (H + 12.5), 0.0), (dx, dy), 5.0, 9.2, BRICK3, True, True, 1.5, False)
        for grow, depth, tone in ((1.55, 0.45, PALE), (1.34, 0.9, BRICK2), (1.16, 1.25, BRICK3)):      # the entrance: rings of arches stepping in
            face = (dx * (H + 12.5), dy * (H + 12.5), 0.0)
            leaf(b, face, (dx, dy), arch(5.0 * grow, 8.9 * (1 + (grow - 1) * 0.5)), 0.0, depth, tone)
        leaf(b, (dx * (H + 12.5), dy * (H + 12.5), 0.0), (dx, dy), arch(4.4, 8.0), 1.2, 1.56, DARK)
        for z in (2.6, 5.6, 8.4):
            for s in (-1, 1):
                q = (dx * (H + 12.62) + tx * s * 9.4, dy * (H + 12.62) + ty * s * 9.4)
                box(b, q[0] - (0.14 if dx else 3.5), q[1] - (3.5 if dx else 0.14), q[0] + (0.14 if dx else 3.5), q[1] + (3.5 if dx else 0.14), z, z + 0.18, BRICK2)
        weather(b, H + 12.5, 0.5, 9.8, 0, 1)
        for s in (-1, 1):                                          # stains and plaster on the porch, either side of the door
            for k, (u, z, w, h_, tone) in enumerate(((5.6, 5.2, 1.1, 4.4, STAIN), (10.4, 0.6, 1.4, 3.0, PALE), (11.8, 4.6, 0.7, 5.2, BRICK2), (7.0, 0.5, 0.9, 1.6, PALE))):
                q = (dx * (H + 12.5) + tx * s * u, dy * (H + 12.5) + ty * s * u, z + 0.4 * ((k + s) % 2))
                leaf(b, q, (dx, dy), [(-w / 2, 0), (w * 0.3, 0.4), (w / 2, h_ * 0.6), (w * 0.2, h_), (-w * 0.4, h_ * 0.75)], -0.02, 0.07, tone)
        leaf(b, (dx * (H + 11.6), dy * (H + 11.6), 10.6), (dx, dy), [(-8, 0), (8, 0), (5, 1.6), (3.4, 1.5), (0, 7.4), (-3.4, 1.5), (-5, 1.6)], -0.4, 0.5, BRICK)
        for s in (-1, 1):
            window(b, (dx * (H + 12.5) + tx * s * 8.6, dy * (H + 12.5) + ty * s * 8.6, 1.4), (dx, dy), 1.6, 3.4, BRICK3, True, False, 0.7)
            pinnacle(b, dx * (H + 11.4) + tx * s * 11.6, dy * (H + 11.4) + ty * s * 11.6, 11.2, 1.5, 5.4, BRICK, BRICK2)
    z = 12.5
    for i, h in enumerate((25.5, 21.6, 17.9, 14.4, 11.0, 8.0)):
        top = z + 5.0 - i * 0.22
        terrace(b, h, z, top, BRICK if i % 2 == 0 else BRICK3, BRICK2, BRICK, step=1.7, tooth=0.9)
        weather(b, h, z + 0.7, top - 1.1, 9, 20 + i)
        for sx in (-1, 1):
            for sy in (-1, 1):
                pinnacle(b, sx * (h - 0.8), sy * (h - 0.8), top, 1.35 - i * 0.08, 4.6 - i * 0.3, BRICK, BRICK2)
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            window(b, (dx * h, dy * h, z + 0.4), (dx, dy), 1.6, (top - z) * 0.9, BRICK3, True, False, 0.6, False)
        z = top
    loft(b, [red12(6.6, z), red12(6.2, z + 2.6), red12(5.2, z + 4.8), red12(3.8, z + 5.6)], BRICK)
    band(b, 5.4, z + 2.4, 0.5, BRICK2, 0.7)
    pf.fill(b, [(-70, -70), (70, -70), (70, 70), (-70, 70)], 0.05, EARTH)      # the sandy yard
    r = random.Random(87)
    for i in range(240):                                          # dry grass in ragged patches
        x, y = r.uniform(-66, 66), r.uniform(-66, 66)
        if abs(x) < 46 and abs(y) < 46:
            continue
        w = r.uniform(0.8, 4.5)
        pf.fill(b, [(x + w * math.cos(k) * r.uniform(0.4, 1.3), y + w * 0.7 * math.sin(k) * r.uniform(0.4, 1.3)) for k in (0.0, 0.9, 1.8, 2.7, 3.6, 4.5, 5.4)], 0.056 + 0.0004 * (i % 11), STRAW)
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        for s in (-1, 1):
            a = (dx * 70 - dy * s * 6, dy * 70 + dx * s * 6)
            c = (dx * 70 - dy * s * 70, dy * 70 + dx * s * 70)
            box(b, min(a[0], c[0]) - 0.8, min(a[1], c[1]) - 0.8, max(a[0], c[0]) + 0.8, max(a[1], c[1]) + 0.8, -0.2, 2.3, BRICK2)


def two_storey(b, H, U, z1, z2, roofs, tip, body, cap, trim, teeth, porch=11.0, spire=BRICK, gilt=False, finial=None):
    """The pattern of the great two-storey temples (Sulamani, Htilominlo, Gawdawpalin): a lower block with porches, roofs, an upper
    block, receding roofs with corner stupas, a curved tower and a finial."""
    band(b, H, -0.3, 1.3, cap, 1.0)
    block(b, H, 0.0, z1, body)
    band(b, H, z1 * 0.45, 0.4, trim, 0.35)
    if body in (BRICK, BRICK2, BRICK3):
        weather(b, H, 0.4, z1 - 1.0, 14, int(H * 7))
    band(b, H, z1 - 0.9, 0.9, cap, 0.7)
    merlons(b, H + 0.6, z1, teeth, 1.7, 0.75, 1.1)
    dirs = ((1, 0), (0, 1), (-1, 0), (0, -1))
    for dx, dy in dirs:
        tx, ty = -dy, dx
        P = porch * (1.35 if (dx, dy) == (1, 0) else 0.75)
        cx, cy = dx * (H + P / 2), dy * (H + P / 2)
        w = H * 0.36
        hx, hy = (P / 2 + 0.3, w) if dx else (w, P / 2 + 0.3)
        box(b, cx - hx, cy - hy, cx + hx, cy + hy, -0.3, z1 * 0.74, body)
        box(b, cx - hx - 0.4, cy - hy - 0.4, cx + hx + 0.4, cy + hy + 0.4, z1 * 0.68, z1 * 0.77, cap)
        merlons(b, hx + 0.3, z1 * 0.77, teeth, 1.6, 0.7, 0.9, cx, cy, hy + 0.3)
        window(b, (dx * (H + P + 0.3), dy * (H + P + 0.3), 0.0), (dx, dy), w * 0.62, z1 * 0.56, trim, True, True, 1.0, False)
        leaf(b, (dx * (H + P), dy * (H + P), z1 * 0.72), (dx, dy), [(-w, 0), (w, 0), (w * 0.5, z1 * 0.12), (0, z1 * 0.52), (-w * 0.5, z1 * 0.12)], -0.4, 0.4, body)
        for s in (-1, 1):
            pinnacle(b, dx * (H + P - 0.8) + tx * s * (w - 0.8), dy * (H + P - 0.8) + ty * s * (w - 0.8), z1 * 0.77, 1.0, 4.2, body, cap)
            for u in (w + (H - w) * 0.28, w + (H - w) * 0.72):
                window(b, (dx * H + tx * s * u, dy * H + ty * s * u, 0.9), (dx, dy), 1.5, z1 * 0.24, trim, True, True, 0.55)
                window(b, (dx * H + tx * s * u, dy * H + ty * s * u, z1 * 0.56), (dx, dy), 1.0, z1 * 0.17, trim, True, False, 0.35)
        for sx in (-1, 1):
            pinnacle(b, sx * (H - 1.1), dy * (H - 1.1) if dy else sx * (H - 1.1), z1, 1.7, 7.0, body, cap) if dy else None
    zm = z1 + 2.6
    terrace(b, H * 0.86, z1, zm, body, cap, teeth)
    terrace(b, U + 3.0, zm, zm + 2.4, body, cap, teeth)
    block(b, U, zm + 2.4, z2, body)
    band(b, U, z2 - 0.9, 0.9, cap, 0.6)
    merlons(b, U + 0.5, z2, teeth, 1.6, 0.7, 1.1)
    for dx, dy in dirs:
        for s in (-1, 1):
            u = U - 0.6
            q = (dx * U - dy * s * u, dy * U + dx * s * u)
            box(b, q[0] - 0.6, q[1] - 0.6, q[0] + 0.6, q[1] + 0.6, zm, z2 - 0.5, trim)
            window(b, (dx * U - dy * s * U * 0.58, dy * U + dx * s * U * 0.58, zm + 3.0), (dx, dy), 1.4, (z2 - zm) * 0.36, trim, True, False, 0.55)
        window(b, (dx * U, dy * U, zm + 2.4), (dx, dy), U * 0.28, (z2 - zm - 2.4) * 0.72, trim, True, True, 1.2, False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            pinnacle(b, sx * (U - 0.9), sy * (U - 0.9), z2, 1.4, 6.0, body, cap)
    z, h = z2, U * 0.80
    for i in range(roofs):
        top = z + 2.5
        terrace(b, h, z, top, body, cap, teeth, step=1.5, tooth=0.8)
        for sx in (-1, 1):
            for sy in (-1, 1):
                pinnacle(b, sx * (h - 0.6), sy * (h - 0.6), top, 0.95 - i * 0.1, 3.8 - i * 0.4, body, cap)
        z, h = top, h * 0.76
    th = (tip - z) * 0.52
    tower(b, 0, 0, z, h * 0.95, th, GOLD if gilt else body, GOLD if gilt else trim, 9, True)
    bell(b, 0, 0, z + th - 0.2, h * 0.40, tip - z - th + 0.2, finial if finial is not None else spire, finial if finial is not None else spire, 12)


def compound(b, half, m, h=2.6):
    pf.fill(b, [(-half, -half), (half, -half), (half, half), (-half, half)], 0.04, EARTH)
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        for s in (-1, 1):
            a = (dx * half - dy * s * 5, dy * half + dx * s * 5)
            c = (dx * half - dy * s * half, dy * half + dx * s * half)
            box(b, min(a[0], c[0]) - 0.6, min(a[1], c[1]) - 0.6, max(a[0], c[0]) + 0.6, max(a[1], c[1]) + 0.6, -0.2, h, m)
            pinnacle(b, a[0], a[1], h, 0.9, 3.0, m, BRICK2)


def htilominlo(b):
    two_storey(b, 21.0, 12.5, 13.0, 25.0, 2, 46.0, BRICK3, BRICK2, BRICK, BRICK, porch=8.0, spire=BRICK2)
    compound(b, 38.0, BRICK2)


def sulamani(b):
    two_storey(b, 27.0, 15.0, 13.5, 25.5, 3, 45.0, BRICK, BRICK2, BRICK3, BRICK3, porch=10.0, spire=BRICK, finial=RUST)
    compound(b, 52.0, BRICK2, 3.0)


def gawdawpalin(b):
    two_storey(b, 19.0, 12.0, 14.0, 29.0, 3, 55.0, STUCCO, SLATE, PALE, PALE, porch=9.0, finial=GOLD)
    compound(b, 36.0, STUCCO, 2.0)


def mahabodhi(b):
    """A tall straight pyramid tower covered in rows of niches, on a square block: after the temple at Bodh Gaya."""
    block(b, 9.0, -0.2, 8.0, STUCCO)
    band(b, 9.0, 7.2, 0.8, SLATE, 0.6)
    window(b, (9.0, 0, 0), (1, 0), 2.6, 4.8, PALE, True, True, 0.8, False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tower(b, sx * 7.2, sy * 7.2, 8.0, 1.6, 7.0, STUCCO, PALE, 6, False)
            bell(b, sx * 7.2, sy * 7.2, 14.8, 0.8, 4.0, STUCCO, GOLD, 8)
    for i in range(9):
        z0 = 8.0 + i * 3.1
        h = 5.4 - i * 0.33
        block(b, h, z0, z0 + 2.7, STUCCO)
        band(b, h, z0 + 2.6, 0.5, SLATE, 0.3)
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            for u in (-h * 0.62, 0.0, h * 0.62):
                window(b, (dx * h - dy * u, dy * h + dx * u, z0 + 0.3), (dx, dy), h * 0.24, 1.6, PALE, True, False, 0.25, False)
    bell(b, 0, 0, 35.9, 2.0, 9.0, STUCCO, GOLD, 12)


def bupaya(b):
    """The gourd-shaped gilded stupa on its brick stages above the river."""
    for i, r in enumerate((12.0, 10.0, 8.2)):
        lathe(b, [(r, -0.3 + i * 2.0), (r, 1.8 + i * 2.0), (r + 0.4, 2.0 + i * 2.0), (0.1, 2.05 + i * 2.0)], 0, 0, 8, PALE if i == 2 else STUCCO, False, 22.5, 382.5)
    z = 6.0
    lathe(b, [(5.6, z), (5.9, z + 1.0), (4.6, z + 1.6), (5.4, z + 3.4), (5.7, z + 5.0), (5.0, z + 7.0), (3.2, z + 8.6), (1.4, z + 9.6), (0.9, z + 10.4), (1.2, z + 10.8), (0.4, z + 13.0), (0.05, z + 14.5)], 0, 0, 24, GOLD, True)
    hti(b, 0, 0, z + 13.6, 0.7)


def mingalazedi(b):
    """Three square brick terraces with corner stupas and stairs, then the great bell."""
    z = 0.0
    for i, h in enumerate((35.0, 28.0, 21.0)):
        top = z + 5.6 - i * 0.4
        terrace(b, h, z, top, BRICK, BRICK2, BRICK3, step=2.0, tooth=1.0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                pinnacle(b, sx * (h - 1.8), sy * (h - 1.8), top, 2.0 - i * 0.3, 8.0 - i * 1.2, BRICK, BRICK2)
        for axis in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            stair(b, h + 3.6, z, h - 0.1, top, 3.2, BRICK2, BRICK3, axis=axis)
        z = top
    lathe(b, [(15.0, z), (15.0, z + 2.0), (13.2, z + 2.2), (13.2, z + 4.0), (11.8, z + 4.2)], 0, 0, 8, BRICK, False, 22.5, 382.5)
    bell(b, 0, 0, z + 4.0, 10.0, 44.0 - z - 4.0, BRICK, BRICK3, 20)


def shwegugyi(b):
    block(b, 15.0, -0.3, 4.0, BRICK2)
    band(b, 15.0, 3.4, 0.6, BRICK, 0.5)
    merlons(b, 15.4, 4.0, BRICK, 1.8, 0.8, 0.9)
    block(b, 10.0, 4.0, 13.0, STUCCO)
    band(b, 10.0, 12.2, 0.8, SLATE, 0.5)
    merlons(b, 10.4, 13.0, STUCCO, 1.6, 0.7, 1.0)
    box(b, 9.5, -5.0, 14.0, 5.0, 4.0, 10.0, STUCCO)
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        window(b, (dx * (14.0 if dx > 0 else 10.0), dy * 10.0, 4.0), (dx, dy), 2.8, 5.6, PALE, True, True, 0.8, False)
    for i, h in enumerate((7.6, 5.6)):
        terrace(b, h, 13.0 + i * 2.6, 15.6 + i * 2.6, STUCCO, SLATE, STUCCO, step=1.4, tooth=0.8)
    tower(b, 0, 0, 18.2, 3.6, 8.0, STUCCO, PALE, 7, True)
    bell(b, 0, 0, 26.0, 1.7, 9.0, STUCCO, RUST, 10)


def shwezigon(b):
    """The gilded stupa 4 km to the north-east, seen only on the skyline."""
    z = 0.0
    for i, h in enumerate((30.0, 24.0, 18.0)):
        terrace(b, h, z, z + 5.0, GOLD, PALE, None)
        z += 5.0
    bell(b, 0, 0, z, 13.0, 34.0, GOLD, GOLD, 16)


# name, x, y, bearing of the front (+X), builder
GREAT = [("bg_thatbyinnyu", -500.5, -228.0, 82.0, thatbyinnyu), ("bg_shwesandaw", -179.0, -781.7, 66.0, shwesandaw),
         ("bg_dhammayangyi", 525.0, -966.0, 87.0, dhammayangyi), ("bg_sulamani", 1399.0, -649.0, 95.0, sulamani),
         ("bg_htilominlo", 1194.0, 860.0, 67.0, htilominlo), ("bg_gawdawpalin", -1164.0, -93.0, 92.0, gawdawpalin),
         ("bg_mahabodhi", -759.5, 261.5, 93.0, mahabodhi), ("bg_bupaya", -1030.0, 605.0, 120.0, bupaya),
         ("bg_mingalazedi", -1046.0, -1054.0, 88.0, mingalazedi), ("bg_shwegugyi", -557.0, 1.0, 84.0, shwegugyi),
         ("bg_shwezigon", 2740.0, 2710.0, 90.0, shwezigon)]


# ---------------------------------------------------------------- the small temples
def zedi(b, s, tone, cap, r):
    """A bell stupa on square terraces."""
    h, z = s / 2, 0.0
    for i in range(r.choice((2, 3, 3))):
        top = z + s * 0.11
        terrace(b, h, z, top, tone, cap, None)
        if s > 9 and i == 0:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    pinnacle(b, sx * h * 0.86, sy * h * 0.86, top, h * 0.13, h * 0.55, tone, cap, 6)
        h, z = h * 0.80, top
    lathe(b, [(h * 0.98, z), (h * 0.98, z + s * 0.07), (h * 0.84, z + s * 0.09), (h * 0.84, z + s * 0.14)], 0, 0, 8, tone, False, 22.5, 382.5)
    white = r.random()
    body = PALE if white < 0.10 else GOLD if white < 0.115 else tone
    bell(b, 0, 0, z + s * 0.13, h * 0.74, s * r.uniform(0.80, 1.05), body, body, 8, body == GOLD)


def gu(b, s, tone, cap, r, top="tower"):
    """A square temple: a hall with a porch and door to the east, crenels, receding roofs, then a curved tower or a bell."""
    h = s / 2 * 0.86
    z1 = s * r.uniform(0.30, 0.42)
    band(b, h, -0.3, 0.8, cap, h * 0.07)
    block(b, h, 0.0, z1, tone)
    band(b, h, z1 - z1 * 0.13, z1 * 0.13, cap, h * 0.07)
    if s > 9:
        merlons(b, h * 1.05, z1, tone, max(2.2, h * 0.34), max(0.6, h * 0.13), max(0.5, h * 0.12))
    w = h * 0.46
    box(b, h - 0.2, -w, h + h * 0.40, w, -0.3, z1 * 0.76, tone)
    box(b, h - 0.2, -w * 1.08, h + h * 0.44, w * 1.08, z1 * 0.68, z1 * 0.78, cap)
    window(b, (h + h * 0.40, 0, 0), (1, 0), w * 0.9, z1 * 0.58, tone, True, False, h * 0.06, False, s < 16)
    for dx, dy in ((0, 1), (-1, 0), (0, -1)):
        window(b, (dx * h, dy * h, 0.2), (dx, dy), h * 0.30, z1 * 0.52, tone, True, False, h * 0.05, False, True)
    z, t = z1, h * 0.76
    for i in range(r.choice((2, 3, 3))):
        up = z + s * 0.085
        terrace(b, t, z, up, tone, cap, None)
        for sx in (-1, 1):
            for sy in (-1, 1):
                if i < 2:
                    pinnacle(b, sx * t * 0.92, sy * t * 0.92, up, min(t * 0.11, 0.85), t * 0.52, tone, cap, 6)
        z, t = up, t * 0.74
    white = r.random()
    tip = GOLD if white < 0.05 else RUST if white < 0.12 else tone
    if top == "tower":
        th = s * r.uniform(0.38, 0.55)
        tower(b, 0, 0, z, t * 0.98, th, tone, cap, 5, False, s < 18)
        bell(b, 0, 0, z + th - 0.1, t * 0.45, s * 0.34, tip, tip, 8, tip == GOLD)
    else:
        bell(b, 0, 0, z, t * 0.92, s * r.uniform(0.55, 0.75), tone, tip, 8, tip == GOLD)


def gourd(b, s, tone, cap, r):
    """A bulbous stupa on eight-sided stages."""
    h = s / 2
    z = 0.0
    for k in (1.0, 0.82):
        lathe(b, [(h * k, z - 0.2), (h * k, z + s * 0.10), (h * k * 1.05, z + s * 0.13), (0.05, z + s * 0.135)], 0, 0, 8, tone, False, 22.5, 382.5)
        z += s * 0.13
    m = PALE if r.random() < 0.3 else tone
    lathe(b, [(h * 0.48, z), (h * 0.40, z + s * 0.08), (h * 0.62, z + s * 0.24), (h * 0.66, z + s * 0.36), (h * 0.50, z + s * 0.52), (h * 0.22, z + s * 0.62), (h * 0.17, z + s * 0.70), (h * 0.22, z + s * 0.73), (0.03, z + s * 1.05)], 0, 0, 10, m, False)


def hall(b, w, d, tone, cap, r):
    """A long brick hall or monastery: plinth, walls with openings, a stepped vault roof and end gables."""
    hx, hy = w / 2, min(d / 2, 11.0)
    z = min(7.0, 2.6 + hy * 0.45)
    box(b, -hx - 0.5, -hy - 0.5, hx + 0.5, hy + 0.5, -0.3, 0.7, cap)
    box(b, -hx, -hy, hx, hy, 0.0, z, tone)
    box(b, -hx - 0.4, -hy - 0.4, hx + 0.4, hy + 0.4, z - 0.5, z, cap)
    merlons(b, hx + 0.35, z, tone, 2.2, 0.8, 0.8, 0.0, 0.0, hy + 0.35)
    ring = [V((-hx * 0.94, hy * 0.78 * math.cos(math.pi * i / 6), z + hy * 0.5 * math.sin(math.pi * i / 6))) for i in range(7)]
    loft(b, [ring, [p + V((hx * 1.88, 0, 0)) for p in ring]], BRICK2 if tone != BRICK2 else BRICK)
    for s in (-1, 1):
        window(b, (s * hx, 0, 0), (s, 0), min(2.4, hy * 0.5), z * 0.75, tone, True, False, 0.4, False)
        n = max(1, int(w / 5.5))
        for i in range(n):
            window(b, (-hx + w * (i + 0.5) / n, s * hy, 0.9), (0, s), 1.1, z * 0.45, tone, True, False, 0.3, False, True)


def ruin(b, w, d, tone, cap, r):
    """What is left of one: a plinth and broken walls."""
    hx, hy = w / 2, d / 2
    box(b, -hx, -hy, hx, hy, -0.3, 0.7, cap)
    for x0, y0, x1, y1 in ((-hx, -hy, hx, -hy), (hx, -hy, hx, hy), (hx, hy, -hx, hy), (-hx, hy, -hx, -hy)):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 2.4))
        for i in range(n):
            cx, cy = x0 + (x1 - x0) * (i + 0.5) / n, y0 + (y1 - y0) * (i + 0.5) / n
            block(b, 0.7, 0.4, 0.7 + r.uniform(0.2, 3.2), tone, cx * 0.93, cy * 0.93, 0.7)
    block(b, min(hx, hy) * 0.35, 0.4, r.uniform(1.5, 3.5), tone)


def far_temple(b, s, tone, r):
    """The same shapes for the distance: a few faces each."""
    h, z = s / 2 * 0.9, 0.0
    if r.random() < 0.5:
        for k in range(2):
            loft(b, [sq(h, h, z), sq(h * 0.94, h * 0.94, z + s * 0.14)], tone)
            h, z = h * 0.78, z + s * 0.14
        lathe(b, [(h * 0.85, z), (h * 0.55, z + s * 0.30), (h * 0.18, z + s * 0.44), (0.05, z + s * 0.95)], 0, 0, 6, tone, False)
    else:
        loft(b, [sq(h, h, -0.3), sq(h, h, s * 0.36)], tone)
        h, z = h * 0.74, s * 0.36
        loft(b, [sq(h, h, z), sq(h * 0.55, h * 0.55, z + s * 0.18)], BRICK2)
        loft(b, [sq(h * 0.46, h * 0.46, z + s * 0.18), sq(h * 0.22, h * 0.22, z + s * 0.55)], tone)
        lathe(b, [(h * 0.24, z + s * 0.55), (0.05, z + s * 0.9)], 0, 0, 5, tone, False)


def east_angle(t):
    """The footprint's direction, turned by quarter turns until its front faces east."""
    while t > math.pi / 4:
        t -= math.pi / 2
    while t <= -math.pi / 4:
        t += math.pi / 2
    return t


def small_temples(mp, mats):
    near, far = Pile(), Pile()
    counts = {}
    for i, (x, y, w, d, t, ru, holy) in enumerate(DATA["near"]):
        if mp.in_water(x, y):
            continue
        r = random.Random(i * 7919 + 3)
        tone = r.choice((BRICK, BRICK, BRICK, BRICK3, BRICK3, BRICK2))
        cap = BRICK2 if tone != BRICK2 else BRICK
        if r.random() < 0.06:
            tone, cap = STUCCO, SLATE
        b = bmesh.new()
        s = math.sqrt(w * d)
        a = east_angle(t)
        if ru:
            ruin(b, w, d, tone, cap, r)
            kind = "ruin"
        elif w > 1.7 * d and w > 12:
            hall(b, w, d, tone, cap, r)
            a, kind = t, "hall"
        else:
            s = min(max(s, 4.0), 34.0)
            p = r.random()
            if s < 7.5:
                kind = "zedi" if p < 0.65 else "gourd" if p < 0.78 else "gu"
            elif s < 12:
                kind = "zedi" if p < 0.40 else "gu" if p < 0.75 else "gubell"
            else:
                kind = "gu" if p < 0.55 else "gubell" if p < 0.82 else "zedi"
            if kind == "zedi":
                zedi(b, s, tone, cap, r)
            elif kind == "gourd":
                gourd(b, s, tone, cap, r)
            else:
                gu(b, max(s, 6.0), tone, cap, r, "tower" if kind == "gu" else "bell")
        counts[kind] = counts.get(kind, 0) + 1
        if kind in ("gu", "gubell") and math.hypot(x, y) < 1000 and tone in (BRICK, BRICK3):
            h_ = max(s, 6.0) / 2 * 0.86
            weather(b, h_, 0.3, max(s, 6.0) * 0.28, 3, i)
        near.put(b, x, y, a)
    for i, (x, y, w, d, t) in enumerate(DATA["far"]):
        if mp.in_water(x, y) or math.hypot(x, y) > 5200:
            continue
        r = random.Random(i * 104729 + 11)
        b = bmesh.new()
        far_temple(b, min(max(math.sqrt(w * d), 5.0), 30.0), r.choice((BRICK, BRICK, BRICK3, BRICK2)), r)
        far.put(b, x, y, east_angle(t))
    near.make("bg_small", mats)
    far.make("bg_far", mats)
    print("bagan: small temples", counts, "far", len(DATA["far"]))


# ---------------------------------------------------------------- the land: tracks, fields, trees
class Taken:
    def __init__(self, cell=8.0):
        self.c, self.s = cell, set()

    def disc(self, x, y, r):
        c = self.c
        for i in range(int((x - r) // c), int((x + r) // c) + 1):
            for j in range(int((y - r) // c), int((y + r) // c) + 1):
                if math.hypot((i + 0.5) * c - x, (j + 0.5) * c - y) <= r + c * 0.6:
                    self.s.add((i, j))

    def line(self, p, r):
        for (x0, y0), (x1, y1) in zip(p, p[1:]):
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / (self.c * 0.8)))
            for k in range(n + 1):
                self.disc(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, r)

    def at(self, x, y):
        return (int(x // self.c), int(y // self.c)) in self.s


def dhamma(u, v):
    """A point in the Dhammayangyi's own axes (+u east of it) in the world."""
    a = compass(87.0)
    return (525.0 + u * math.cos(a) - v * math.sin(a), -966.0 + u * math.sin(a) + v * math.cos(a))


DHAMMA_SCRUB = [(50, -40, 1, 0.50), (47, -27, 1, 0.40), (52, 20, 1, 0.55), (49, 30, 1, 0.48), (46, -14, 1, 0.30), (52, -33, 1, 0.24), (54, -22, 1, 0.16), (48, -29, 1, 0.20), (50, -12, 1, 0.12), (56, -14, 1, 0.22), (47, 22, 1, 0.34), (53, 14, 1, 0.14),
                (46, -44, 1, 0.34), (38, -52, 6, 0.70), (24, -55, 1, 0.70), (8, -60, 0, 0.80), (52, 36, 1, 0.55), (40, 48, 0, 0.75), (60, 46, 6, 0.75),
                (58, -20, 1, 0.08), (62, -27, 1, 0.07), (55, -27, 1, 0.10), (49, -18, 1, 0.07), (57, -34, 1, 0.08), (45, -36, 1, 0.14)]


def land(mp, mats):
    taken = Taken()
    for x, y, r in KEEP_OUT:
        taken.disc(x, y, r + 3)
    taken.disc(ANANDA[0], ANANDA[1], 128)
    for x, y, w, d, t, ru, holy in DATA["near"]:
        taken.disc(x, y, max(w, d) * 0.6 + 6)
    for x, y, w, d, t in DATA["far"]:
        taken.disc(x, y, max(w, d) * 0.6 + 5)
    for u, v, r_ in ((66, -38, 26), (48, -24, 24), (46, 4, 18)):      # the ground between the Dhammayangyi view and its door stays open
        taken.disc(*dhamma(u, v), r_)
    for k, p in DATA["tracks"]:
        taken.line(p, 2.5 if k in ("path", "footway", "steps") else 4.0)
    for r in mp.roads:
        taken.line(r["p"], r["w"] / 2 + 4.0)

    b = bmesh.new()
    for k, p in DATA["tracks"]:
        w = {"track": 4.0, "residential": 5.5, "unclassified": 6.0, "service": 3.6}.get(k, 2.0)
        if min(math.hypot(*q) for q in p) < 5200 and not any(mp.in_water(*q) for q in p):
            pf.ribbon(b, [tuple(q) for q in p], w / 2, 0.09 + 0.004 * (len(p) % 5), EARTH)
    # fields: pale gold dry grass and green crops in loose rectangles over the open plain
    r = random.Random(42)
    fields = 0
    for gx in range(-2400, 2400, 72):
        for gy in range(-2400, 2400, 72):
            if r.random() > 0.72:
                continue
            x, y = gx + r.uniform(-18, 18), gy + r.uniform(-18, 18)
            hw, hd = r.uniform(18, 36), r.uniform(14, 30)
            a = math.radians(r.choice((3, 8, 14, -6)) + r.uniform(-3, 3))
            co, si = math.cos(a), math.sin(a)
            q = [(x + u * co - v * si, y + u * si + v * co) for u, v in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
            test = [(x + u * co - v * si, y + u * si + v * co) for u in (-hw, -hw / 2, 0, hw / 2, hw) for v in (-hd, 0, hd)]
            if any(taken.at(*p) or mp.in_water(*p) for p in test):
                continue
            m = r.choice((STRAW, STRAW, STRAW, CROP, CROP))
            pf.fill(b, q, 0.03 + 0.002 * (fields % 7), m)
            if m == CROP and math.hypot(x, y) < 700:         # rows
                n = int(hd / 3.2)
                for i in range(-n, n + 1):
                    v = i * 3.2
                    pf.ribbon(b, [(x - hw * co - v * si, y - hw * si + v * co), (x + hw * co - v * si, y + hw * si + v * co)], 0.4, 0.06, STRAW)
            for p in test:
                taken.disc(p[0], p[1], 3)
            fields += 1
    pf.mesh_obj("bg_land", b, mats, smooth=False)

    # trees and scrub: belts where the crowns touch, open straw between them. Tamarinds and neems (round and broad),
    # thorny acacias (flat crowns), low bushes, and toddy palms in groups and along the tracks
    r = random.Random(7)
    trees = []
    lattice = {}

    def noise(x, y, cell, salt):
        i, j = math.floor(x / cell), math.floor(y / cell)
        u, v = x / cell - i, y / cell - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)

        def at(p, q):
            if (p, q, salt) not in lattice:
                lattice[(p, q, salt)] = random.Random(p * 73856093 ^ q * 19349663 ^ salt).random()
            return lattice[(p, q, salt)]
        return (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - v) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * v

    def free(x, y):
        return not (taken.at(x, y) or mp.in_water(x, y) or mp.in_building(x, y))

    def add(x, y, kind, s):
        if free(x, y):
            trees.append((x, y, 0.0, s, kind, r.uniform(0, 6.28)))

    def plant(x, y, big=1.0):
        k = r.random()
        if k < 0.46:
            add(x, y, 1, r.uniform(0.22, 0.42) * big)          # bush
        elif k < 0.70:
            add(x, y, 1, r.uniform(0.55, 0.90) * big)          # round tamarind
        elif k < 0.84:
            add(x, y, 0, r.uniform(0.50, 0.90) * big)          # broad neem
        elif k < 0.97:
            add(x, y, 6, r.uniform(0.55, 0.90) * big)          # flat acacia
        else:
            add(x, y, 3, r.uniform(0.95, 1.40) * big)          # toddy palm

    for r0, r1, step, level in ((100.0, 1500.0, 7.7, 0.48), (1500.0, 2900.0, 14.5, 0.53)):
        n = int(r1 / step)
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                x, y = i * step + r.uniform(-0.45, 0.45) * step, j * step + r.uniform(-0.45, 0.45) * step
                if not r0 <= math.hypot(x, y) < r1:
                    continue
                f = noise(x, y * 1.5, 130.0, 1) * 0.68 + noise(x, y, 42.0, 2) * 0.32
                if f > level:
                    plant(x, y, 1.0 if r1 < 2000 else 1.2)
                elif r.random() < 0.05:
                    add(x, y, 1, r.uniform(0.18, 0.34))        # a lone bush in the grass
    for k, p in DATA["tracks"]:                                # scrub and palms along the tracks
        for (x0, y0), (x1, y1) in zip(p, p[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            if L < 1 or math.hypot(x0, y0) > 1900:
                continue
            for q in range(int(L / 11.0)):
                for side in (-1, 1):
                    if r.random() < 0.34:
                        u, o = (q + r.random()) / int(L / 11.0), side * r.uniform(6.0, 10.0)
                        x, y = x0 + (x1 - x0) * u - (y1 - y0) / L * o, y0 + (y1 - y0) * u + (x1 - x0) / L * o
                        plant(x, y, 0.9) if r.random() < 0.88 else add(x, y, 3, r.uniform(0.95, 1.35))
    for _ in range(170):                                       # groves of toddy palms
        a, d = r.uniform(0, 6.283), math.sqrt(r.uniform(150 ** 2, 2200 ** 2))
        cx, cy = d * math.cos(a), d * math.sin(a)
        for _ in range(r.randint(3, 9)):
            add(cx + r.gauss(0, 12), cy + r.gauss(0, 12), 3, r.uniform(1.0, 1.5))
    for sx in (-1, 1):                                     # the old trees round the Ananda's court, outside the wall
        for i in range(30):
            u = -108 + i * 7.4 + r.uniform(-2, 2)
            for x, y in ((ANANDA[0] + sx * r.uniform(104, 122), ANANDA[1] + u), (ANANDA[0] + u, ANANDA[1] + sx * r.uniform(104, 122))):
                if abs(u) > 12 and not mp.in_water(x, y) and not mp.in_building(x, y):
                    trees.append((x, y, 0.0, r.uniform(0.6, 1.0), r.choice((0, 0, 6, 1, 3)), r.uniform(0, 6.28)))
    for u, v in ((-74, -40), (-66, 30), (-40, -76), (36, 74), (74, 44), (48, -72), (-34, 72), (72, -30), (-78, 66), (66, -66), (30, -50), (-52, 40)):      # shade trees in the court
        for i in range(3):
            x, y = ANANDA[0] + u * 0.97 - v * 0.242 + r.uniform(-7, 7), ANANDA[1] + u * 0.242 + v * 0.97 + r.uniform(-7, 7)
            trees.append((x, y, 0.0, r.uniform(0.55, 0.9), r.choice((0, 0, 1)), r.uniform(0, 6.28)))

    # the Dhammayangyi's yard: scrub in front of the east side, as in the photos, and a tree to each side of the view
    for u, v, k, sc in DHAMMA_SCRUB:
        x, y = dhamma(u, v)
        trees.append((x, y, 0.0, sc, k, r.uniform(0, 6.28)))

    def low_in_front(x, y, k):                             # the hero looks in from the north east over lower trees
        dx, dy = x - ANANDA[0], y - ANANDA[1]
        along, off = (dx + dy) * 0.7071, abs(dx - dy) * 0.7071
        return k * (0.6 if 90 < along < 400 and off < 40 + along * 0.22 else 1.0)
    trees = [(x, y, z, low_in_front(x, y, s), k, a) for x, y, z, s, k, a in trees]
    # rounded, so the page packs them small. Dry-country trees branch low: web_extras.py stands them a little in the ground
    mp.extra_trees = [(round(x * 2) / 2, round(y * 2) / 2, 0.0, round(s * 20) / 20, k, float(round(a))) for x, y, z, s, k, a in trees]
    print("bagan: fields %d, trees %d" % (fields, len(trees)))


def visitors():
    """A few people on the ground: in the Ananda's court and walks, and at the foot of the big temples. Nobody on the temples."""
    ax, ay = ANANDA
    co, si = math.cos(compass(76.0)), math.sin(compass(76.0))
    at = lambda u, v: (ax + u * co - v * si, ay + u * si + v * co, 0.16)
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        pf.walk([at(dx * 95, dy * 95), at(dx * 48, dy * 48)], 7, 2.6)
    pf.walk([at(56, 10), at(56, 56), at(10, 56)], 8, 3.0)
    pf.walk([at(-56, -10), at(-56, -56), at(-10, -56)], 5, 3.0)
    for u, v in ((60, -14), (63, -18), (58, -21), (-62, 16), (55, 22), (101, 6), (104, -5), (18, 60), (22, 63), (-20, -61)):
        p = at(u, v)
        pf.stand(p[0], p[1], 0.06, 270.0)
    for u, v in ((50, -24), (51.2, -25.4), (46, -31), (38, -34), (36.6, -33), (55, -8)):      # near the eye-level view
        p = at(u, v)
        pf.stand(p[0], p[1], 0.06, 250.0)


def build(mp):
    # the Ananda on its own, with its own materials, so it can be cut out as one model
    am, gm = materials("an_"), materials("bg_")
    a = compass(76.0)                          # the mapped plan is turned 14 degrees: the front looks a little north of east
    for name, fn, mats in (("an_temple", ananda, am), ("an_grounds", ananda_grounds, gm)):
        pile = Pile()
        turned(fn, pile, ANANDA[0], ANANDA[1], a)
        pile.make(name, mats)
    for name, x, y, bearing, fn in GREAT:
        if mp.in_water(x, y):
            continue
        pile = Pile()
        turned(fn, pile, x, y, compass(bearing))
        pile.make(name, gm)
    small_temples(mp, gm)
    land(mp, gm)
    visitors()
    return {"height": 66.0}
