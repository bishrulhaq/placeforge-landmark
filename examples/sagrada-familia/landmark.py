"""Sagrada Família, Barcelona, as it stood in November 2026 (refs/cc_19, cc_13, cc_04, cc_22, cc_07).
Fourteen towers stand: Jesus Christ with its cross (172.5 m), Mary with her star (138 m), four Evangelists (135 m) and
eight Apostles on the Nativity and Passion fronts (98 to 112 m). The four Glory towers are not built.
Local +y points to the apse (north-west, bearing 314), local +x to the Nativity front (north-east).
Tower places come from the OpenStreetMap building parts."""
import bmesh, math, os, random, sys
from mathutils import Euler, Vector as V, noise
import pf_core as pf
import pf_city
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

BEAR, AT = 314.0, (-1.0, -4.5)
H = 172.5
Z = V((0, 0, 1))
rnd = random.Random(11)


def world(x, y):
    b = math.radians(BEAR)
    return (AT[0] + x * math.cos(b) + y * math.sin(b), AT[1] - x * math.sin(b) + y * math.cos(b))


KEEP_OUT = [(*world(0, 0), 45.0), (*world(0, -40), 31.0), (*world(0, 32), 29.0), (*world(30, 34), 12.0), (*world(-30, 34), 12.0)]

OLD, OLD2, PASS, NEW, NEW2, WHITE, VOID, GLASS, AMBER, RED, YEL, GRN, BLUE, ROOF, PAVE, IRON, CRANE, CRANER, NET, CROSS, STAR, HOLE, NAT, NATL, REC, DEEP, DOOR = range(27)       # NAT..DOOR: the sunnier stone of the Nativity side
OLDB = NATL


# The map draws many of the blocks round the church as 3D "parts", which the city builder leaves without cornices or
# roof details. The city is built before build() runs, so the builder is wrapped here: plain parts within 180 m are
# treated as whole buildings and match the rest.
_osm_buildings = pf_city.osm_buildings


def _whole_neighbours(mp, B, rng):
    for b in mp.buildings:
        x = sum(p[0] for p in b["p"]) / len(b["p"])
        y = sum(p[1] for p in b["p"]) / len(b["p"])
        if b.get("part") and b["k"] in ("yes", "apartments") and not b.get("h") and not b.get("minh") and 45 < math.hypot(x, y) < 180:
            b.pop("part")
    return _osm_buildings(mp, B, rng)


pf_city.osm_buildings = _whole_neighbours


# ---------------------------------------------------------------- small helpers
def face(bm, pts, m, smooth=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = m, smooth
    return f


def wall_pts(o, n, pts, d):
    """2d points (along, up) on the wall through o with outward normal n, d metres proud; seen from outside, counter-clockwise."""
    n = V(n).normalized()
    t = Z.cross(n)
    return [V(o) + t * a + Z * c + n * d for a, c in pts]


def panel(bm, o, n, pts, m, d=0.08):
    face(bm, wall_pts(o, n, pts, d), m)


def slab(bm, o, n, pts, m, d0, d1):
    """The same outline with thickness: front at d1, sides back to d0."""
    A, B = wall_pts(o, n, pts, d0), wall_pts(o, n, pts, d1)
    face(bm, B, m)
    face(bm, A[::-1], m)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        face(bm, [A[i], A[j], B[j], B[i]], m)


def circle(r, a=0.0, c=0.0, k=10, turn=0.0):
    return [(a + r * math.cos(turn + 2 * math.pi * i / k), c + r * math.sin(turn + 2 * math.pi * i / k)) for i in range(k)]


def lancet(w, h, a=0.0, c=0.0, k=4):
    """A pointed-arch outline, foot at c."""
    s = h - w * 0.9
    s = max(s, h * 0.3)
    pts = [(a - w / 2, c), (a + w / 2, c)]
    for i in range(k + 1):
        t = i / k
        pts.append((a + w / 2 * (1 - t ** 1.7), c + s + (h - s) * math.sin(t * math.pi / 2)))
    for i in range(k - 1, -1, -1):
        t = i / k
        pts.append((a - w / 2 * (1 - t ** 1.7), c + s + (h - s) * math.sin(t * math.pi / 2)))
    return pts


def tri(w, h, a=0.0, c=0.0, up=True):
    return [(a - w / 2, c), (a + w / 2, c), (a, c + h)] if up else [(a, c), (a + w / 2, c + h), (a - w / 2, c + h)]


def gable(bm, o, n, w, h, m, depth=1.4, hole=True, edge=None):
    """A steep triangular gable standing on a wall top, with an opening and a pale coping."""
    slab(bm, o, n, tri(w, h), m, -depth / 2, depth / 2)
    if hole:
        panel(bm, o, n, lancet(w * 0.2, h * 0.42, 0, h * 0.1), VOID, depth / 2 + 0.06)
    e = NEW2 if edge is None else edge
    N = V(n).normalized()
    t = Z.cross(N)
    for s in (-1, 1):
        prism(bm, V(o) + t * s * w / 2 + N * depth / 2, V(o) + Z * h + N * depth / 2, 0.22, 0.22, 4, e, False)


def lump(bm, p, r, m, sq=1.0):
    """A worn lump of carved stone: a jittered octahedron."""
    p = V(p)
    e = Euler((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8), rnd.uniform(0, 3.14))).to_matrix()
    d = [e @ V(q) for q in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1.0 / max(sq, 0.2)), (0, 0, -1.0 / max(sq, 0.2)))]
    P = [bm.verts.new(p + x * r * rnd.uniform(0.6, 1.25) * sq) for x in d]
    for i in range(4):
        j = (i + 1) % 4
        for f in ((P[i], P[j], P[4]), (P[j], P[i], P[5])):
            bm.faces.new(f).material_index = m


def fruit(bm, p, r, m):
    """A cluster of coloured fruit on a gable tip."""
    p = V(p)
    prism(bm, p, p + Z * r * 1.2, r * 0.35, r * 0.25, 6, NEW2)
    for k, (z, rr, num) in enumerate(((1.5, 0.75, 6), (2.25, 0.62, 5), (2.95, 0.4, 3))):
        for i in range(num):
            a = 2 * math.pi * (i + 0.5 * k) / num
            lump(bm, p + V((math.cos(a) * r * rr, math.sin(a) * r * rr, z * r)), r * 0.52, m)
    lump(bm, p + Z * r * 3.6, r * 0.4, YEL)


def pinnacle(bm, x, y, z0, h, r, m, tip=None):
    prism(bm, (x, y, z0), (x, y, z0 + h * 0.5), r, r * 0.8, 6, m, False, True)
    prism(bm, (x, y, z0 + h * 0.5), (x, y, z0 + h), r * 1.05, 0.06, 6, m, False)
    lump(bm, (x, y, z0 + h), r * 0.5, NEW2 if tip is None else tip)


# ---------------------------------------------------------------- the towers
APOSTLE = [(0.0, 1.0), (0.42, 0.97), (0.56, 0.86), (0.68, 0.70), (0.78, 0.50), (0.85, 0.30)]


def apostle(bm, x, y, top, R, out, m, disc, z0=0.0):
    """One of the eight bell towers: round shaft with tall slots, above it stone louvres between ribs in a slow
    spiral, then the mosaic pinnacle with its ring of white balls facing `out` (+1 Nativity, -1 Passion)."""
    n = 12
    rad = lambda z: R * lerp(APOSTLE, z / top)
    sh = top * 0.845                    # top of the stone shaft
    zm = top * 0.47                     # the "Sanctus" band
    P = lambda a, r, z: V((x + r * math.cos(a), y + r * math.sin(a), z))
    zs = [z0, top * 0.2, top * 0.42, zm, top * 0.56, top * 0.63, top * 0.70, top * 0.77, sh]
    lower = [z for z in zs if z <= zm]
    loft(bm, [[P(2 * math.pi * i / n, rad(z), z) for i in range(n)] for z in lower], m, False, False)
    upper = [z for z in zs if z >= zm]
    loft(bm, [[P(2 * math.pi * i / n, rad(z) * 0.82, z) for i in range(n)] for z in upper], HOLE, False, False)
    face(bm, [P(2 * math.pi * i / n, rad(sh) * 0.9, sh) for i in range(n)], m)
    for i in range(n):                  # ribs
        a, w = 2 * math.pi * i / n, 0.065
        for z1, z2 in zip(upper, upper[1:]):
            q = [P(a - w, rad(z1) * 1.04, z1), P(a + w, rad(z1) * 1.04, z1), P(a + w, rad(z2) * 1.04, z2), P(a - w, rad(z2) * 1.04, z2)]
            face(bm, q, m)
            face(bm, [P(a + w, rad(z1) * 1.04, z1), P(a + w * 1.3, rad(z1) * 0.8, z1), P(a + w * 1.3, rad(z2) * 0.8, z2), P(a + w, rad(z2) * 1.04, z2)], m)
            face(bm, [P(a - w * 1.3, rad(z1) * 0.8, z1), P(a - w, rad(z1) * 1.04, z1), P(a - w, rad(z2) * 1.04, z2), P(a - w * 1.3, rad(z2) * 0.8, z2)], m)
    step, rise = 2.4, 0.6               # each column's slats start `rise` higher: slanted stone louvres climbing in a spiral
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n + 0.07, 2 * math.pi * (i + 1) / n - 0.07
        z = zm + 1.4 + (i * rise) % step
        while z < sh - 1.7:
            ro, ri = rad(z) * 1.10, rad(z + 0.7) * 0.80
            lo = [P(a0, ro, z), P(a1, ro, z), P(a1, ri, z + 0.7), P(a0, ri, z + 0.7)]
            hi = [q + Z * 0.4 for q in lo]
            face(bm, hi, NEW2 if out < 0 else OLDB)
            face(bm, lo[::-1], HOLE)
            for k in range(4):
                j = (k + 1) % 4
                face(bm, [lo[k], lo[j], hi[j], hi[k]], m)
            z += step
    for i in range(n):                  # tall slots in the lower shaft, two tiers
        a = 2 * math.pi * (i + 0.5) / n
        nn = V((math.cos(a), math.sin(a), 0))
        for za, hh in ((top * 0.27, top * 0.075), (top * 0.36, top * 0.085)):
            r = rad(za) * math.cos(math.pi / n)
            panel(bm, (x + nn.x * r, y + nn.y * r, za), nn, lancet(R * 0.24, hh), VOID, 0.12)
    for za, mm, d in ((zm, RED if top < 100 else YEL, 1.12), (top * 0.255, m, 1.08), (top * 0.445, m, 1.08), (top * 0.348, m, 1.07)):
        lathe(bm, [(rad(za) * 1.0, za - 0.4), (rad(za) * d, za - 0.15), (rad(za) * d, za + 0.35), (rad(za), za + 0.6)], x, y, n, m, False)
        if za == zm:
            for i in range(24):
                if i % 4 != 3:
                    a = 2 * math.pi * i / 24
                    lump(bm, P(a, rad(za) * 1.13, za + 0.9 + 0.35 * (i % 2)), 0.38, mm)
    # the mosaic pinnacle
    r = rad(sh)
    cols = (WHITE, RED, WHITE, YEL, RED)
    prof = [(r * 0.9, sh), (r * 0.66, top * 0.875), (r * 0.46, top * 0.898), (r * 0.80, top * 0.915), (r * 0.72, top * 0.93), (r * 0.30, top * 0.945), (r * 0.26, top * 0.958)]
    for k, ((ra, za), (rb, zb)) in enumerate(zip(prof, prof[1:])):
        for i in range(8):
            a, b = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8
            mm = cols[(k + i) % 5] if k != 3 else YEL
            zc = (za + zb) / 2
            rc = (ra + rb) / 2 * 1.08
            mid = P((a + b) / 2, rc, zc)
            face(bm, [P(a, ra, za), P(b, ra, za), mid], mm)
            face(bm, [P(b, ra, za), P(b, rb, zb), mid], cols[(k + i + 2) % 5])
            face(bm, [P(b, rb, zb), P(a, rb, zb), mid], mm)
            face(bm, [P(a, rb, zb), P(a, ra, za), mid], cols[(k + i + 3) % 5])
    for k in range(10):                 # white crockets down the pinnacle's neck
        z = sh + (top * 0.93 - sh) * k / 10
        for i in range(4):
            a = 2 * math.pi * (i + 0.5 * (k % 2)) / 4
            lump(bm, P(a, r * (1.0 - 0.06 * k), z), 0.3, WHITE)
    # the ring: a pierced disc with balls round it, and a small cross on the top
    cz = top - 2.1
    c = V((x, y, cz))
    nn = V((out, 0, 0))
    slab(bm, c, nn, circle(1.15, k=12), disc, -0.35, 0.35)
    for s in (1, -1):
        panel(bm, c, (out * s, 0, 0), circle(0.5, k=8), YEL, 0.42)
    for i in range(12):
        a = 2 * math.pi * i / 12
        lump(bm, c + V((0, math.cos(a), math.sin(a))) * 1.35, 0.52, WHITE)
    prism(bm, (x, y, top * 0.955), (x, y, cz), 0.35, 0.3, 6, disc)
    prism(bm, (x, y, cz), (x, y, top - 0.3), 0.14, 0.14, 4, disc)
    lump(bm, (x, y, top - 0.35), 0.35, WHITE)


def central(bm, x, y, prof, n, m, rows_from, rows_to, step, turn=None, blue=False):
    """A pale new tower: a many-sided tapering shaft with ribs and rows of triangular openings."""
    turn = math.pi / n if turn is None else turn
    rad = lambda z: lerp(prof, z)
    P = lambda a, r, z: V((x + r * math.cos(a), y + r * math.sin(a), z))
    zs = [z for z, _ in prof]
    loft(bm, [[P(turn + 2 * math.pi * i / n, rad(z), z) for i in range(n)] for z in zs], m)
    for i in range(n):                  # ribs on the corners
        a = turn + 2 * math.pi * i / n
        for z1, z2 in zip(zs, zs[1:]):
            prism(bm, P(a, rad(z1) + 0.06, z1), P(a, rad(z2) + 0.06, z2), 0.34, 0.3, 4, BLUE if blue and i % 2 else NEW2, False)
        z = rows_from + 2.0
        while z < rows_to + 6:
            lump(bm, P(a, rad(z) + 0.2, z), 0.4, NEW2)
            z += step * 1.5
    z, k = rows_from, 0
    while z < rows_to:
        for i in range(n):
            am = turn + 2 * math.pi * (i + 0.5) / n
            nn = V((math.cos(am), math.sin(am), 0))
            ap = rad(z + step * 0.35) * math.cos(math.pi / n)
            side = 2 * rad(z + step * 0.35) * math.sin(math.pi / n)
            w = side * 0.34
            if w < 0.35:
                continue
            up = (k + i) % 2 == 0
            mm = BLUE if blue and k % 3 == 0 else HOLE
            t = Z.cross(nn)

            def leaf(pts):              # laid on the sloping face, each corner at its own height's radius
                face(bm, [V((x, y, z + c)) + t * q + nn * (rad(z + c) * math.cos(math.pi / n) + 0.09) for q, c in pts], mm)
            if side > 3.4:
                for s_ in (-1, 1):
                    leaf(tri(w * 0.8, step * 0.72, s_ * side * 0.22, 0, up ^ (s_ > 0)))
            else:
                leaf(tri(w * 1.5, step * 0.72, 0, 0, up))
        z += step
        k += 1


def symbol(bm, x, y, z, k, glow_m):
    """The sign on an Evangelist tower (angel, lion, bull, eagle): a white winged shape on a gilded collar."""
    prism(bm, (x, y, z), (x, y, z + 1.6), 1.5, 1.9, 8, YEL, False, True)
    prism(bm, (x, y, z + 1.6), (x, y, z + 4.2), 1.25, 0.8, 8, WHITE, False, True)
    head = (1.1, 1.3, 1.25, 0.85)[k]
    d = V((1 if x > 0 else -1, 1 if y > 0 else -1, 0)).normalized()
    lump(bm, V((x, y, z + 5.0)) + d * (0.2 if k == 0 else 0.8), head, WHITE)
    t = Z.cross(d)
    for s in (-1, 1):                   # wings
        o = V((x, y, z + 2.6))
        pts = [o + t * s * 0.6, o + t * s * 3.3 + Z * 1.9, o + t * s * 3.6 + Z * 4.4, o + t * s * 2.2 + Z * 3.9, o + t * s * 0.8 + Z * 3.4]
        face(bm, pts, WHITE)
        face(bm, pts[::-1], WHITE)


def jesus_cross(bm):
    """The cross of the Jesus tower: 17 m high and 13.5 m across. Five like arms (four flat, one up) leave a slim
    waist and flare outward to pointed ends; white glazed ceramic with dark glass wedges."""
    zc = H - 6.75
    q = math.pi / 4
    k = math.sqrt(2)                    # half width of a square arm to its corner radius
    waist, end, T, tip = 0.85, 1.65, 5.6, 6.75
    c = V((0, 0, zc))

    def wedge(d, s, t0, t1, frac):      # a dark glass sliver on the arm face looking along s, pointing at the crossing
        u = d.cross(s)
        hw = lambda t: waist + (end - waist) * t / T
        pts = [c + d * t0 + s * (hw(t0) + 0.05), c + d * t1 + s * (hw(t1) + 0.05) + u * hw(t1) * frac,
               c + d * t1 + s * (hw(t1) + 0.05) - u * hw(t1) * frac]
        if (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(s) < 0:
            pts = pts[::-1]
        face(bm, pts, GLASS)
    axes = [V((1, 0, 0)), V((-1, 0, 0)), V((0, 1, 0)), V((0, -1, 0)), V((0, 0, 1))]
    for d in axes:
        prism(bm, c, c + d * T, waist * k, end * k, 4, CROSS, False, True, q)
        prism(bm, c + d * T, c + d * tip, end * k, 0.05, 4, CROSS, False, False, q)
        for s in axes[:5] + [V((0, 0, -1))]:
            if abs(s.dot(d)) < 0.5:
                wedge(d, s, 2.4, 5.35, 0.52)
    # the lower stem: slender, then spreading onto the tip of the tower
    prism(bm, (0, 0, zc), (0, 0, 158.6), waist * k, 0.7 * k, 4, CROSS, False, True, q)
    prism(bm, (0, 0, 158.6), (0, 0, 155.3), 0.7 * k, 1.75 * k, 4, CROSS, False, True, q)
    prism(bm, (0, 0, 155.3), (0, 0, 153.6), 1.75 * k, 1.5 * k, 4, CROSS, False, True, q)
    for d in axes[:4]:
        u = d.cross(Z)
        pts = [d * 0.76 + Z * 158.5, d * 1.74 + Z * 155.5 - u * 0.85, d * 1.74 + Z * 155.5 + u * 0.85]
        pts = [p_ + d * 0.05 for p_ in pts]
        if (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(d) < 0:
            pts = pts[::-1]
        face(bm, pts, GLASS)


# ---------------------------------------------------------------- nave, apse, fronts
def nave_bay(bm, o, n, w, m, low=True, sides=(-1, 1)):
    """One bay of a side wall: a tall window with rose, a row of slots, an oval, and a steep gable with fruit."""
    n = V(n).normalized()
    o = V(o)
    ww = w * 0.72
    if low:
        slab(bm, o + Z * 1.5, n, lancet(ww + 1.0, 18.6), NEW2, 0.0, 0.45)
        panel(bm, o + Z * 2.0, n, lancet(ww, 17.4), NEW, 0.52)
        for s in (-1, 0, 1):
            panel(bm, o + Z * 3.0, n, lancet(ww * 0.22, 8.2 + (1.2 if s == 0 else 0), s * ww * 0.3), GLASS, 0.6)
        panel(bm, o + Z * 15.0, n, circle(ww * 0.34, k=14), GLASS, 0.6)
        for i in range(8):
            a = 2 * math.pi * i / 8
            q = wall_pts(o + Z * 15.0, n, [(0, 0), (math.cos(a) * ww * 0.34, math.sin(a) * ww * 0.34)], 0.68)
            prism(bm, q[0], q[1], 0.12, 0.12, 3, NEW2, False)
        panel(bm, o + Z * 15.0, n, circle(0.55, k=8), NEW2, 0.72)
        for s in (-1, 1):
            panel(bm, o, n, circle(ww * 0.13, s * ww * 0.22, 12.4, 8), GLASS, 0.6)
    for i in range(4):
        panel(bm, o + Z * 22.0, n, lancet(w * 0.085, 4.6, (i - 1.5) * w * 0.19), GLASS, 0.12)
    slab(bm, o + Z * 21.0, n, [(-w / 2, 0), (w / 2, 0), (w / 2, 0.6), (-w / 2, 0.6)], NEW2, 0, 0.6)
    gable(bm, o + Z * 28.0 + n * 0.5, n, w * 0.98, 15.0, m, 1.0, False)
    panel(bm, o + Z * 28.0, n, circle(w * 0.15, 0, 4.4, 12), NEW2, 1.08)
    panel(bm, o + Z * 28.0, n, [(a * 0.7, 4.4 + (c - 4.4) * 1.0) for a, c in circle(w * 0.15, 0, 4.4, 12)], GLASS, 1.14)
    slab(bm, o + Z * 30.0, n, [(-w / 2, 0), (w / 2, 0), (w / 2, 0.5), (-w / 2, 0.5)], NEW2, 0, 1.2)
    t = Z.cross(n)
    top = o + n * 0.5
    fruit(bm, top + Z * 42.6, 0.62, rnd.choice((RED, YEL, GRN, NEW2)))
    for s in sides:                     # buttress shafts with pointed heads between the bays
        p = o + t * s * w / 2 + n * 0.5
        prism(bm, p, p + Z * 30.0, 0.65, 0.5, 6, NEW, False)
        pinnacle(bm, p.x, p.y, 30.0, 9.0, 0.62, NEW)
        lump(bm, p + Z * 19.0 + n * 0.5, 0.9, NEW2, 0.7)


def clerestory(bm, x, y, n, w):
    """The high nave gables over the roof: tall pale triangles with a fruit cluster on each."""
    n = V(n).normalized()
    o = V((x, y, 38.0))
    for s in (-1, 1):
        panel(bm, o + Z * 0.0, n, lancet(w * 0.14, 7.0, s * w * 0.2), GLASS, 0.1)
    gable(bm, o + Z * 8.0, n, w * 0.92, 15.5, NEW2, 1.2, True, WHITE)
    fruit(bm, o + Z * 23.0, 0.8, rnd.choice((RED, YEL, GRN, YEL)))


def nave(bm):
    # the body: aisles to 31 m, the high nave inside
    box(bm, -22.0, -55.0, 22.0, -16.0, 0.0, 30.0, NEW)
    for s in (-1, 1):                   # aisle roofs
        pts = [V((s * 22.2, -55.2, 30.0)), V((s * 22.2, -16, 30.0)), V((s * 11.0, -16, 40.0)), V((s * 11.0, -55.2, 40.0))]
        face(bm, pts[::1 if s > 0 else -1], ROOF)
        face(bm, [V((s * 22.2, -55.2, 30.0)), V((s * 11.0, -55.2, 40.0)), V((s * 11.0, -55.2, 30.0))][::1 if s > 0 else -1], NEW)
    box(bm, -11.0, -55.0, 11.0, -16.0, 30.0, 46.0, NEW)
    loft(bm, [[V((-11.0, y, 46.0)), V((11.0, y, 46.0)), V((0, y, 55.0))] for y in (-16.0, -55.2)], ROOF)
    for i in range(5):
        y = -51.6 + 7.4 * i
        for s in (-1, 1):
            nave_bay(bm, (s * 22.0, y, 0), (s, 0, 0), 7.4, NEW, True, (-1, 1) if i == 0 else (s,))
            clerestory(bm, s * 11.2, y, (s, 0, 0), 7.4)
    for y in (-55.0, -47.6, -40.2, -32.8, -25.4, -18.0):   # ridge posts of the works on the roof
        prism(bm, (0, y, 54.5), (0, y, 57.5), 0.3, 0.3, 4, IRON, False)
    for x0 in (-7.0, 7.0):
        prism(bm, (x0, -55.0, 51.0), (x0, -18.0, 51.0), 0.12, 0.12, 3, IRON, False)


def glory(bm):
    """The main front is not built yet: a plain pale end wall, stubs of the porch and scaffold in front of it."""
    o, n = V((0, -55.0, 0)), V((0, -1, 0))
    gable(bm, o + Z * 38.0, n, 22.0, 20.0, NEW, 1.6, True)
    for a in (-16.5, -8.0, 0, 8.0, 16.5):
        hh = 15.0 if a == 0 else 11.0
        slab(bm, o, n, lancet(5.6, hh + 1.2, a), NEW2, 0, 0.5)
        panel(bm, o, n, lancet(4.2, hh, a), VOID, 0.6)
        panel(bm, o + Z * 19.0, n, lancet(2.6, 9.0, a), GLASS, 0.07)
        if abs(a) < 10:
            panel(bm, o, n, circle(1.7, a, 34.0, 10), GLASS, 0.15)
    for i, x in enumerate((-20.0, -11.5, -4.2, 4.2, 11.5, 20.0)):
        h = (23.0, 27.0, 19.0, 21.0, 25.0, 18.0)[i]
        prism(bm, (x, -57.5, 0), (x, -57.5, h), 1.4, 1.0, 8, NEW, False, True)
        for k in range(5):
            lump(bm, (x + rnd.uniform(-0.6, 0.6), -57.9, h + rnd.uniform(-0.6, 0.8)), 0.8, NEW2)
    for x in range(-21, 22, 3):         # scaffold
        prism(bm, (x, -59.6, 0), (x, -59.6, 17.0), 0.1, 0.1, 3, IRON, False)
    for z in (4.0, 8.0, 12.0, 16.0):
        box(bm, -21.0, -59.9, 21.0, -59.3, z, z + 0.18, IRON)


def apse(bm):
    """The apse end: seven chapels with pointed gables and spiky stone pinnacles, the oldest part above ground."""
    cy, R = 22.0, 22.0
    ang = [180 * i / 7 for i in range(8)]
    pts = [V((R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a)), 0)) for a in ang]
    low = [V((pts[0].x, 16.0, 0))] + pts + [V((pts[-1].x, 16.0, 0))]
    loft(bm, [[p + Z * z for p in low] for z in (0.0, 30.0)], OLD2)
    for a, b in zip(pts, pts[1:]):
        mid = (a + b) / 2
        n = V((mid.x, mid.y - cy, 0)).normalized()
        w = (b - a).length
        panel(bm, mid, n, lancet(w * 0.55, 12.0, 0, 3.0), OLD, 0.1)
        for s in (-1, 1):
            panel(bm, mid, n, lancet(w * 0.18, 10.0, s * w * 0.14, 3.6), GLASS, 0.16)
            panel(bm, mid, n, lancet(w * 0.15, 8.0, s * w * 0.14, 18.0), GLASS, 0.07)
        panel(bm, mid, n, circle(w * 0.13, 0, 14.0, 8), GLASS, 0.18)
        slab(bm, mid + Z * 28.6, n, [(-w / 2, 0), (w / 2, 0), (w / 2, 0.7), (-w / 2, 0.7)], OLD, 0, 0.9)
        gable(bm, mid + Z * 29.0 + n * 0.2, n, w * 0.94, 12.5, OLD2, 1.0, True, OLD)
        lump(bm, mid + Z * 41.6 + n * 0.2, 0.95, OLD)
    for p in pts:
        pinnacle(bm, p.x, p.y, 27.0, 23.0, 1.25, OLD2, OLD)
        for k in range(6):
            lump(bm, p + Z * (33 + k * 2.4), 1.0 - 0.1 * k, OLD, 0.7)
    rings = []
    for r, z in ((19.0, 30.0), (14.0, 44.0), (10.0, 58.0)):
        rings.append([V((r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)), z)) for a in ang] + [V((-r, 16.0, z)), V((r, 16.0, z))])
    loft(bm, rings, NEW)
    for i in range(7):
        a = math.radians(180 * (i + 0.5) / 7)
        n = V((math.cos(a), math.sin(a), 0))
        gable(bm, V((15.6 * n.x, cy + 15.6 * n.y, 39.0)), n, 5.5, 13.0, NEW2, 1.0, True, WHITE)
        fruit(bm, V((15.6 * n.x, cy + 15.6 * n.y, 51.5)), 0.55, NEW2)


def sacristy(bm, x, y):
    """A sacristy at the apse corner: a pointed dome pierced with triangles, crossed at the top."""
    n = 12
    lathe(bm, [(7.2, 0.0), (7.2, 17.0), (7.7, 17.4), (7.0, 18.2)], x, y, n, NEW, False)
    prof = [(18.0, 7.0), (24.0, 6.4), (29.0, 5.3), (33.0, 3.9), (36.5, 2.2), (38.5, 1.0)]
    central(bm, x, y, prof, n, NEW, 19.0, 34.0, 2.6, 0.0)
    for i in range(6):
        a = math.radians(60 * i + 30)
        nn = V((math.cos(a), math.sin(a), 0))
        panel(bm, (x + nn.x * 6.95, y + nn.y * 6.95, 4.0), nn, lancet(2.0, 9.0), GLASS, 0.2)
        gable(bm, V((x + nn.x * 7.0, y + nn.y * 7.0, 17.4)), nn, 5.0, 8.0, NEW, 0.7, True, WHITE)
    prism(bm, (x, y, 38.0), (x, y, 42.5), 0.45, 0.3, 6, YEL)
    prism(bm, (x - 1.4, y, 41.0), (x + 1.4, y, 41.0), 0.35, 0.35, 4, WHITE, False, True)
    lump(bm, (x, y, 42.8), 0.6, WHITE)


def transept(bm):
    box(bm, -32.5, -16.5, 32.5, 17.5, 0.0, 30.0, NEW)
    box(bm, -30.0, -12.0, 30.0, 12.0, 30.0, 44.0, NEW)
    loft(bm, [[V((x, -12.0, 44.0)), V((x, 12.0, 44.0)), V((x, 0, 53.0))] for x in (-30.0, 30.0)], ROOF)
    # the crossing: the block the central towers stand on
    loft(bm, [[V((x, y, z)) for x, y in ((-19, -19), (19, -19), (19, 19), (-19, 19))] for z in (0.0, 52.0)], NEW)
    loft(bm, [[V((r * math.cos(math.radians(45 * i)), r * math.sin(math.radians(45 * i)), z)) for i in range(8)] for r, z in ((19.5, 52.0), (14.0, 66.0))], NEW)
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        n = V((math.cos(a), math.sin(a), 0))
        gable(bm, V((n.x * 17.4, n.y * 17.4, 52.0)), n, 9.0, 17.0, NEW2, 1.0, True, WHITE)
        fruit(bm, V((n.x * 17.4, n.y * 17.4, 68.5)), 0.7, (YEL, WHITE, GRN, RED)[i % 4])
    for sx in (-1, 1):                  # crossing faces and the transept's side walls, between towers and aisles
        for y, n in ((-16.5, -1), (17.5, 1)):
            nave_bay(bm, (sx * 25.6, y, 0), (0, n, 0), 7.2, NEW if sx < 0 or n < 0 else OLD2, n < 0)


def nz(x, y, z, f):
    return noise.noise(V((x * f, y * f, z * f)))


def relief(y, z, amp):
    """How far the carving stands out at (y, z): soft lumps of three sizes, drawn out downwards like dripping stone."""
    v = nz(y, z * 0.55, 3.1, 0.55) + 0.75 * nz(y, z * 0.65, 7.7, 1.15) + 0.35 * nz(y, z, 1.3, 2.3)
    return amp * v


def stone(y, z):
    v = nz(y, z * 0.5, 11.0, 0.3)
    return NATL if relief(y, z, 1.0) > 0.05 else NAT       # proud lumps pale, hollows between them darker


def skin(bm, rows, mats=None, smooth=True):
    """Quads between rows of points (all rows the same length), shared vertices so the shading runs smooth."""
    V_ = [[bm.verts.new(p) for p in r] for r in rows]
    for i in range(len(rows) - 1):
        for j in range(len(rows[0]) - 1):
            quad = (V_[i][j], V_[i][j + 1], V_[i + 1][j + 1], V_[i + 1][j])
            if len(set(tuple(v.co) for v in quad)) < 4:
                continue
            f = bm.faces.new(quad)
            cen = f.calc_center_median()
            f.material_index, f.smooth = (stone(cen.y, cen.z) if mats is None else mats), smooth


def drip(bm, p, length, r, m):
    """A hanging stone shape: a smooth, uneven icicle."""
    p = V(p)
    rows = []
    for k, (t, f) in enumerate(((0.0, 1.0), (0.25, 0.78), (0.5, 0.82), (0.72, 0.42), (0.9, 0.34), (1.0, 0.03))):
        c = p + V((rnd.uniform(-0.12, 0.12) * t, rnd.uniform(-0.15, 0.15) * t, -length * t))
        rows.append([c + V((math.cos(2 * math.pi * j / 6) * r * f, math.sin(2 * math.pi * j / 6) * r * f, 0)) for j in range(7)])
    skin(bm, rows[::-1], m)


def path(pts, num):
    """`num` points evenly along a polyline."""
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + math.dist(a, b))
    out = []
    for i in range(num):
        t = L[-1] * i / (num - 1)
        k = 0
        while k < len(pts) - 2 and L[k + 1] < t:
            k += 1
        f = (t - L[k]) / max(1e-6, L[k + 1] - L[k])
        out.append((pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f))
    return out


def canopy(bm, line, x, r, amp, m=None):
    """A thick, knobbly stone rim swept along `line` (points (y, z)) standing at depth x."""
    rows = []
    for i, (y, z) in enumerate(line):
        a = line[max(0, i - 1)]
        b = line[min(len(line) - 1, i + 1)]
        t = V((0, b[0] - a[0], b[1] - a[1])).normalized()
        u = t.cross(V((1, 0, 0)))
        row = []
        for j in range(11):
            g = 2 * math.pi * (j % 10) / 10
            rr = r * (1.0 + amp * nz(y + 2 * math.cos(g), z, x + 2 * math.sin(g), 0.9))
            row.append(V((x, y, z)) + (V((1, 0, 0)) * math.cos(g) + u * math.sin(g)) * rr)
        rows.append(row)
    skin(bm, rows, m)


def nativity(bm):
    """The north-east front: three deep dark portals under steep dripping canopies, lumpy organic stone between them,
    the green cypress above. The porches stand proud of the four towers, as the real ones do."""
    box(bm, 30.0, -19.0, 35.0, 19.0, 0.0, 30.0, NAT)
    box(bm, 30.0, -8.0, 34.0, 8.0, 30.0, 47.0, NAT)
    portals = ((-11.8, 9.8, 33.0), (0.0, 13.0, 46.0), (11.8, 9.8, 33.0))
    N = 96
    for y0, w, h in portals:
        X = 42.6 if h > 40 else 41.6
        spring = h * 0.36
        outer = path([(y0 - w / 2, 0), (y0 - w / 2, spring), (y0, h), (y0 + w / 2, spring), (y0 + w / 2, 0)], N)
        iw, ih = w * 0.68, h * 0.60
        arch = lancet(iw, ih, y0, 0, 8)
        arch = arch[1:] + arch[:1]      # from the right foot over the apex to the left foot
        inner = path(arch[::-1], N)
        inner = inner if inner[0][0] < y0 else inner[::-1]
        # the front: a lumpy face between the dark arch and the canopy
        rows = []
        for k in range(17):
            f = k / 16
            row = []
            for (ya, za), (yb, zb) in zip(inner, outer):
                y, z = ya + (yb - ya) * f, za + (zb - za) * f
                edge = min(1.0, f * 5, (1 - f) * 5)
                row.append((X - 1.4 * f + relief(y, z, 1.25) * edge + 0.5 * math.sin(f * math.pi), y, z))
            rows.append(row)
        skin(bm, rows)
        # the hollow: its sides run back into the dark
        bx = 35.4 if h > 40 else 39.6      # the side hollows stop short of the tower shafts behind them
        deep = [(bx, y0 + (y - y0) * 0.86, z * 0.94) for y, z in inner]
        mid = [(38.6 if h > 40 else 40.4, y0 + (y - y0) * 0.93, z * 0.97) for y, z in inner]
        skin(bm, [deep, mid], DEEP)
        skin(bm, [mid, [(X, y, z) for y, z in inner]], REC)
        face(bm, [V(p) for p in deep][::-1], DEEP)
        # the back of the hollow: a stone door surround and a wooden double door
        dw, dh = iw * 0.62, ih * 0.52
        panel(bm, (bx, y0, 0), (1, 0, 0), lancet(dw * 1.3, dh * 1.18, 0, 0, 7), NAT, 0.1)
        panel(bm, (bx, y0, 0), (1, 0, 0), lancet(dw, dh, 0, 0, 7), DOOR, 0.2)
        panel(bm, (bx, y0, 0), (1, 0, 0), [(-0.08, 0), (0.08, 0), (0.08, dh * 0.93), (-0.08, dh * 0.93)], DEEP, 0.28)
        # the porch's outer flanks, back to the wall
        skin(bm, [[(X - 1.4, y, z) for y, z in outer], [(34.6, y, z) for y, z in outer]], NAT)
        # canopies: the steep gable edge and the lip of the hollow, both hung with drips
        gab = [p for p in outer if p[1] >= spring * 0.55]
        canopy(bm, gab, X - 0.9, 0.95, 0.75, NATL)
        lip = [p for p in inner if p[1] >= ih * 0.22]
        canopy(bm, lip, X + 0.25, 0.6, 0.8, NATL)
        for i, (y, z) in enumerate(gab):
            if i % 3 == 0:
                drip(bm, (X - 0.7 + rnd.uniform(-0.5, 0.5), y, z - 0.4), rnd.uniform(1.4, 4.2), rnd.uniform(0.35, 0.62), stone(y, z))
        for i, (y, z) in enumerate(lip):
            if i % 3 == 1:
                drip(bm, (X + 0.3, y, z - 0.25), rnd.uniform(0.6, 1.7) * (1.0 if z > ih * 0.6 else 0.6), rnd.uniform(0.25, 0.42), stone(y, z))
        # a carved knot in the gable over the hollow, and a slim dividing post
        for i in range(22):
            y, z = y0 + rnd.gauss(0, w * 0.09), ih + (h - ih) * rnd.uniform(0.1, 0.55)
            drip(bm, (X - 0.35 + relief(y, z, 1.25), y, z + 0.6), rnd.uniform(1.0, 2.6), rnd.uniform(0.35, 0.65), stone(y, z))  # rooted in the carved face
        if h > 40:
            prism(bm, (37.0, y0, 0), (37.0, y0, ih * 0.5), 0.45, 0.35, 8, NAT, False, True)
        pinnacle(bm, X - 0.9, y0, h - 0.6, 5.0, 0.6, NATL, NAT)
    # the wall between and above the porches, carved all over
    rows = []
    for k in range(89):
        z = 44.0 * k / 88
        hollow = lambda y: any(abs(y - y0) < w * 0.34 * min(1.0, (h * 0.60 - z) / (h * 0.25)) + 0.6 for y0, w, h in portals if z < h * 0.60)
        rows.append([(35.0 if hollow(y) else 35.6 + relief(y, z, 1.0) * min(1.0, (19.0 - abs(y)) / 1.5) * min(1.0, max(0.0, 44 - z) / 4) - max(0.0, z - 30) * 0.08 - max(0.0, abs(y) - 8) * max(0.0, z - 30) * 0.15, y, z)
                     for y in (19.0 * (j / 40 - 1) for j in range(81))])
    skin(bm, [r[::1] for r in rows])
    # the piers between portals: twisted, knotted columns
    for y0 in (-17.6, -6.2, 6.2, 17.6):
        rows = []
        for k in range(46):
            z = 31.0 * k / 45
            r = (1.55 - 0.65 * z / 31)
            cx = 41.4 - 1.0 * z / 31
            row = []
            for j in range(17):
                g = 2 * math.pi * (j % 16) / 16
                rr = r * (1 + 0.2 * math.sin(3 * g + z * 0.9)) + relief(y0 + 2 * math.cos(g), z + 2 * math.sin(g), 0.45)
                row.append((cx + rr * math.cos(g), y0 + rr * math.sin(g), z))
            rows.append(row)
        skin(bm, rows)
        pinnacle(bm, 40.4, y0, 30.6, 9.0, 0.8, NATL, NAT)
        for k in range(9):
            g = rnd.uniform(-1.3, 1.3)
            drip(bm, (40.6 + 1.0 * math.cos(g), y0 + 1.0 * math.sin(g), rnd.uniform(22, 31)), rnd.uniform(1.0, 2.8), 0.4, NATL)
    # the tower feet are crusted with carving too: a lumpy sleeve on each shaft's outer side
    for ty in (14.4, 6.6, -8.6, -15.7):
        rows = []
        for k in range(49):
            z = 2.0 + 40.0 * k / 48
            r = 4.15 * lerp(APOSTLE, z / 100.0)
            row = []
            for j in range(21):
                g = -1.35 + 2.7 * j / 20
                fade = min(1.0, (1 - abs(g) / 1.35) * 3, (42 - z) / 8)
                rr = r - 0.15 + max(0.0, relief(ty + g * 4, z, 1.0) + 0.35) * max(0.0, fade)
                row.append((34.3 + rr * math.cos(g), ty + rr * math.sin(g), z))
            rows.append(row)
        skin(bm, rows)
    # the Tree of Life: a small dense cypress crowded with white doves, a red cross on top
    z0, zh, R0 = 45.4, 9.6, 2.1
    rad = lambda t: R0 * (1 - t) ** 0.65 * (0.45 + 0.55 * min(1.0, t * 4))
    rows = []
    for k in range(13):
        t = k / 12
        rows.append([(41.4 + rad(t) * 0.8 * math.cos(2 * math.pi * j / 12), rad(t) * 0.8 * math.sin(2 * math.pi * j / 12), z0 + zh * t) for j in range(13)])
    skin(bm, rows[:-1], GRN, False)
    for k in range(750):
        t = rnd.random() * 0.97
        g = rnd.uniform(0, 6.283)
        r = rad(t) * rnd.uniform(0.82, 1.08)
        lump(bm, (41.4 + r * math.cos(g), r * math.sin(g), z0 + zh * t), rnd.uniform(0.26, 0.4), GRN, 1.2)
    for k in range(44):
        t = (k / 44) * 0.85
        g = (k * 2.4) % 3.4 - 1.7
        r = rad(t) + 0.32
        p = V((41.4 + r * math.cos(g), r * math.sin(g), z0 + zh * t))
        side = V((-math.sin(g), math.cos(g), 0))
        lift = V((0, 0, 0.18))
        face(bm, [p, p + side * 0.42 + lift, p + side * 0.1 - lift * 0.6], WHITE)
        face(bm, [p, p - side * 0.42 + lift, p - side * 0.1 - lift * 0.6][::-1], WHITE)
        lump(bm, p, 0.13, WHITE)
    prism(bm, (41.4, 0, z0 + zh - 0.5), (41.4, 0, z0 + zh + 2.3), 0.17, 0.17, 4, RED, False)
    prism(bm, (41.4, -0.75, z0 + zh + 1.4), (41.4, 0.75, z0 + zh + 1.4), 0.17, 0.17, 4, RED, False, True)


def bone(bm, a, b, r, m):
    a, b = V(a), V(b)
    p, q = a.lerp(b, 0.22), a.lerp(b, 0.72)
    prism(bm, a, p, r * 1.5, r * 0.8, 6, m, False)
    prism(bm, p, q, r * 0.8, r * 0.7, 6, m, False)
    prism(bm, q, b, r * 0.7, r * 1.35, 6, m, False)


def passion(bm):
    """The south-west front: six great leaning columns under a sloping roof, eighteen bone-thin ones above,
    the wall left plain (no figures)."""
    n = V((-1, 0, 0))
    box(bm, -35.5, -19.0, -30.0, 19.0, 0.0, 34.0, PASS)
    o = V((-36.0, 0, 0))
    for y, w, h in ((-11.5, 7.0, 13.0), (0, 8.0, 17.0), (11.5, 7.0, 13.0)):
        panel(bm, (-36.0, y, 0), n, lancet(w, h), OLD2, 0.1)
        panel(bm, (-36.0, y, 0), n, lancet(w * 0.55, h * 0.55), VOID, 0.2)
    # the sloping porch roof (apex over the middle door), carried by the six leaning columns
    roof_z = lambda y: 34.0 - 13.0 * abs(y) / 20.0
    for s in (-1, 1):
        top = [V((-45.0, 0, roof_z(0))), V((-45.0, s * 20.0, roof_z(20))), V((-36.0, s * 20.0, roof_z(20))), V((-36.0, 0, roof_z(0)))]
        if s < 0:
            top = top[::-1]
        low = [p - Z * 1.6 for p in top]
        face(bm, top, PASS)
        face(bm, low[::-1], PASS)
        for i in range(4):
            j = (i + 1) % 4
            face(bm, [top[j], top[i], low[i], low[j]], PASS)
        for fy, ty in ((19.0, 16.0), (13.0, 8.0), (7.0, 2.2)):
            prism(bm, (-47.5, s * fy, 0), (-43.8, s * ty, roof_z(ty) - 1.2), 1.15, 0.6, 4, PASS, False, False, math.pi / 4)
    # the upper colonnade: eighteen bones and a stepped white cornice with its lettering blocks
    upz = lambda y: 47.5 - 20.0 * abs(y) / 20.0
    for i in range(18):
        y = -18.7 + 2.2 * i
        bone(bm, (-43.4, y * 0.98, roof_z(y) - 0.2), (-42.2, y, upz(y) - 0.6), 0.42, WHITE)
    for s in (-1, 1):
        prism(bm, (-42.2, 0, upz(0)), (-42.2, s * 20.0, upz(20)), 0.42, 0.42, 4, WHITE, False, True, math.pi / 4)
        for i in range(11):             # small slim finials along the cornice
            y = s * (1.2 + 1.75 * i)
            prism(bm, (-42.2, y, upz(y) + 0.15), (-42.2, y, upz(y) + 1.25), 0.24, 0.05, 4, WHITE, False)
    prism(bm, (-42.4, 0, 47.5), (-42.4, 0, 57.0), 0.3, 0.24, 4, WHITE, False, True)
    prism(bm, (-42.4, -2.2, 54.8), (-42.4, 2.2, 54.8), 0.26, 0.26, 4, WHITE, False, True)
    # ledges and square recesses on the wall behind, and the bare stone cross over the middle door
    for z in (14.0, 24.0):
        box(bm, -36.5, -17.0, -35.4, 17.0, z, z + 0.5, PASS)
    for y in (-14.0, -10.0, 10.0, 14.0):
        panel(bm, (-35.5, y, 0), n, [(-1.1, 16.0), (1.1, 16.0), (1.1, 22.0), (-1.1, 22.0)], HOLE, 0.08)
    prism(bm, (-36.4, 0, 22.5), (-36.4, 0, 30.5), 0.3, 0.3, 4, OLD2, False, True)
    prism(bm, (-36.4, -2.4, 28.6), (-36.4, 2.4, 28.6), 0.26, 0.26, 4, OLD2, False, True)


def bridges(bm):
    """The little galleries that join each front's tower pairs high up."""
    for s in (-1, 1):
        x = s * 34.4
        for z, y0 in ((58.0, -7.4), (68.0, -7.4)):
            box(bm, x - 1.1, y0, x + 1.1, -y0, z, z + 1.1, OLD2 if s > 0 else PASS)
            prism(bm, (x, y0 + 2.5, z - 2.5), (x, 0, z), 0.4, 0.4, 4, OLD2 if s > 0 else PASS, False)
            prism(bm, (x, -y0 - 2.5, z - 2.5), (x, 0, z), 0.4, 0.4, 4, OLD2 if s > 0 else PASS, False)
        for y in (-11.6, 11.6):
            box(bm, x - 0.8, y - 1.6, x + 0.8, y + 1.6, 52.0, 53.0, OLD2 if s > 0 else PASS)


# ---------------------------------------------------------------- cranes, ground
def lattice(bm, a, b, w, m, bay=None):
    a, b = V(a), V(b)
    d = (b - a).normalized()
    u = d.cross(Z if abs(d.z) < 0.95 else V((0, 1, 0))).normalized()
    v = d.cross(u)
    c = [(u + v) * w / 2, (u - v) * w / 2, (-u - v) * w / 2, (-u + v) * w / 2]
    for q in c:
        prism(bm, a + q, b + q, 0.16, 0.16, 3, m)
    k = max(1, int((b - a).length / (bay or w * 1.4)))
    for i in range(k):
        p, q = a.lerp(b, i / k), a.lerp(b, (i + 1) / k)
        for j in range(4):
            prism(bm, p + c[j], q + c[(j + 1) % 4] if i % 2 else q + c[(j - 1) % 4], 0.08, 0.08, 3, m)
            prism(bm, q + c[j], q + c[(j + 1) % 4], 0.08, 0.08, 3, m)


def crane(bm, x, y, z0, top, jib, elev, az, w=2.2):
    lattice(bm, (x, y, z0), (x, y, top), w, CRANE)
    d = V((math.cos(math.radians(az)), math.sin(math.radians(az)), 0))
    m = V((x, y, top))
    box(bm, x - 1.9, y - 1.9, x + 1.9, y + 1.9, top, top + 2.6, NEW2)
    tip = m + d * (jib * math.cos(math.radians(elev))) + Z * (jib * math.sin(math.radians(elev)) + 2.0)
    lattice(bm, m + Z * 2.4 + d * 1.5, tip, w * 0.6, CRANER)
    back = m - d * 7.0 + Z * 2.4
    lattice(bm, m + Z * 2.4, back, w * 0.7, CRANE)
    prism(bm, back - Z * 1.6, back + Z * 0.8, 1.6, 1.6, 4, IRON, False, True, math.pi / 4)
    peak = m - d * 2.5 + Z * 11.0
    prism(bm, m + Z * 2.6, peak, 0.18, 0.18, 3, CRANE)
    prism(bm, back, peak, 0.12, 0.12, 3, IRON)
    prism(bm, peak, tip, 0.06, 0.06, 3, IRON)
    prism(bm, tip, tip - Z * (jib * 0.22), 0.05, 0.05, 3, IRON)
    lump(bm, tip - Z * (jib * 0.22), 0.5, RED)


def ground(bm):
    """The paving of the church's own block, the steps at both fronts, the iron fence and the Nativity side's wall."""
    box(bm, -52.0, -63.0, 46.0, 50.0, -0.3, 0.12, PAVE)
    for s, x0 in ((1, 38.0), (-1, -48.5)):
        for k in range(3):
            d = 3.6 - 1.2 * k
            xa, xb = sorted((s * 30.0, x0 + s * d))
            box(bm, xa, -20.0, xb, 20.0, 0.12 + 0.17 * k, 0.29 + 0.17 * k, PAVE)
    for x in (-52.0, 46.0):
        box(bm, x - 0.25, -63.0, x + 0.25, -26.0, 0.1, 0.9, NEW)
        box(bm, x - 0.25, 26.0, x + 0.25, 50.0, 0.1, 0.9, NEW)
        for i in range(0, 114, 2):
            y = -63.0 + i
            if abs(y) > 26 and y < 50:
                prism(bm, (x, y, 0.9), (x, y, 2.6), 0.07, 0.07, 3, IRON)
        for a, b in ((-63.0, -26.0), (26.0, 50.0)):
            prism(bm, (x, a, 2.4), (x, b, 2.4), 0.07, 0.07, 3, IRON)
    # the works' hoarding at the Glory end
    box(bm, -30.0, -63.4, 30.0, -62.9, 0.1, 3.0, NEW2)


# ----------------------------------------------------------------
def build(mp):
    warm = (1.0, 0.68, 0.36)
    M = [mat("sf_old", (0.155, 0.108, 0.066), 0.95, 0.0, warm, 0.22), mat("sf_oldb", (0.27, 0.20, 0.125), 0.95, 0.0, warm, 0.16),
         mat("sf_passion", (0.50, 0.385, 0.235), 0.9, 0.0, warm, 0.14), mat("sf_new", (0.54, 0.43, 0.27), 0.9, 0.0, warm, 0.10),
         mat("sf_newb", (0.65, 0.55, 0.39), 0.85, 0.0, warm, 0.10), mat("sf_white", (0.80, 0.78, 0.72), 0.5, 0.0, (1.0, 0.92, 0.80), 0.30),
         mat("sf_void", (0.022, 0.017, 0.013), 0.9, 0.0, (1.0, 0.55, 0.18), 0.30), mat("sf_glass", (0.05, 0.065, 0.085), 0.25, 0.2, (1.0, 0.70, 0.30), 0.80),
         mat("sf_amber", (0.35, 0.17, 0.04), 0.4, 0.0, warm, 0.8), mat("sf_red", (0.48, 0.045, 0.022), 0.4, 0.0, (1.0, 0.2, 0.1), 0.25),
         mat("sf_yellow", (0.82, 0.50, 0.035), 0.35, 0.2, (1.0, 0.72, 0.2), 0.30), mat("sf_green", (0.045, 0.125, 0.052), 0.8, 0.0, (0.3, 0.8, 0.4), 0.06),
         mat("sf_blue", (0.10, 0.19, 0.34), 0.25, 0.2, (0.4, 0.6, 1.0), 0.35), mat("sf_roof", (0.16, 0.105, 0.072), 0.85, 0.0, warm, 0.10),
         mat("sf_paving", (0.34, 0.30, 0.245), 0.95), mat("sf_iron", (0.06, 0.062, 0.065), 0.6, 0.4),
         mat("sf_crane", (0.80, 0.40, 0.012), 0.5), mat("sf_craner", (0.62, 0.115, 0.02), 0.5), mat("sf_net", (0.62, 0.63, 0.62), 0.9),
         mat("sf_cross", (0.83, 0.82, 0.78), 0.25, 0.1, (1.0, 0.96, 0.88), 0.85), mat("sf_star", (0.55, 0.70, 0.72), 0.15, 0.5, (0.85, 0.95, 1.0), 1.6),
         mat("sf_opening", (0.105, 0.078, 0.052), 0.9, 0.0, (1.0, 0.62, 0.25), 0.14),
         mat("sf_nat", (0.40, 0.255, 0.128), 0.95, 0.0, warm, 0.14), mat("sf_natb", (0.60, 0.42, 0.225), 0.95, 0.0, warm, 0.11),
         mat("sf_recess", (0.15, 0.085, 0.042), 0.9, 0.0, warm, 0.14), mat("sf_deep", (0.082, 0.046, 0.025), 0.9, 0.0, (1.0, 0.6, 0.22), 0.22),
         mat("sf_door", (0.23, 0.12, 0.045), 0.7, 0.0, (1.0, 0.65, 0.3), 0.25)]
    for m in (M[CRANE], M[CRANER], M[IRON]):
        pf.viewer_wire(m, 0.14)
    objs = []

    def obj(name, fn):
        bm = bmesh.new()
        fn(bm)
        objs.append(done(name, bm, M, BEAR, AT))

    # apostles: heights from Wikipedia, places from the map's building parts
    for name, x, y, top in (("matthias", 34.5, 14.4, 98.0), ("jude", 34.2, 6.6, 107.0), ("simon", 34.2, -8.6, 107.0), ("barnabas", 34.3, -15.7, 98.0)):
        obj("tower_" + name, lambda bm: apostle(bm, x, y, top, 4.15, 1, NAT, RED))
    for name, x, y, top in (("james_less", -36.1, 15.0, 107.0), ("bartholomew", -36.1, 8.0, 112.0), ("thomas", -35.9, -6.8, 112.0), ("philip", -35.9, -13.9, 107.0)):
        obj("tower_" + name, lambda bm: apostle(bm, x, y, top, 4.35, -1, PASS, RED))
    # Evangelists, 135 m
    ev = [(40.0, 5.6), (60.0, 5.6), (82.0, 5.0), (100.0, 3.9), (112.0, 2.8), (122.0, 1.7), (128.5, 1.15)]
    for k, (name, x, y) in enumerate((("matthew", 13.8, -13.6), ("john", 13.8, 13.6), ("mark", -13.8, -13.6), ("luke", -13.8, 13.6))):
        def fn(bm):
            central(bm, x, y, ev, 8, NEW, 58.0, 122.0, 3.5)
            symbol(bm, x, y, 128.0, k, WHITE)
            prism(bm, (x, y, 131.8), (x, y, 135.0), 0.35, 0.05, 4, WHITE, False)
        obj("tower_" + name, fn)

    def mary(bm):
        prof = [(38.0, 7.8), (62.0, 7.8), (85.0, 6.6), (102.0, 5.0), (114.0, 3.4), (121.0, 2.0), (126.0, 1.0)]
        central(bm, 0, 23.5, prof, 12, NEW2, 62.0, 112.0, 3.3, blue=True)
        for k in range(12):             # the crown of small stars round the top
            a = 2 * math.pi * k / 12
            prism(bm, (0, 23.5, 116.0), (3.6 * math.cos(a), 23.5 + 3.6 * math.sin(a), 118.5), 0.22, 0.14, 4, WHITE, False)
            lump(bm, (3.6 * math.cos(a), 23.5 + 3.6 * math.sin(a), 118.5), 0.65, WHITE)
        prism(bm, (0, 23.5, 125.0), (0, 23.5, 131.5), 0.9, 0.45, 8, BLUE)
        c = V((0, 23.5, 134.2))
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            prism(bm, c, c + V(d) * 3.8, 0.75, 0.03, 4, STAR, False)
        for d in ((1, 1, 0), (-1, 1, 0), (1, -1, 0), (-1, -1, 0), (1, 0, 1), (-1, 0, 1), (1, 0, -1), (-1, 0, -1), (0, 1, 1), (0, -1, 1), (0, 1, -1), (0, -1, -1)):
            prism(bm, c, c + V(d).normalized() * 2.9, 0.55, 0.03, 4, STAR, False)
        lump(bm, c, 1.3, STAR)
    obj("tower_mary", mary)

    def jesus(bm):
        prof = [(48.0, 10.4), (70.0, 10.0), (92.0, 8.6), (112.0, 6.9), (130.0, 5.0), (145.0, 3.3), (154.5, 2.25)]
        central(bm, 0, 0, prof, 12, NEW, 66.0, 150.0, 3.7)
        for k in range(12):             # the sharp gablets round the shaft's foot
            a = 2 * math.pi * k / 12
            n = V((math.cos(a), math.sin(a), 0))
            gable(bm, V((n.x * 9.75, n.y * 9.75, 66.0)), n, 4.2, 11.0, NEW2, 0.7, False, WHITE)
        jesus_cross(bm)
    obj("tower_jesus", jesus)

    obj("nave", nave)
    obj("transept", transept)
    obj("apse", apse)
    obj("sacristies", lambda bm: [sacristy(bm, s * 27.0, 33.0) for s in (-1, 1)])
    obj("glory", glory)
    obj("nativity", nativity)
    obj("passion", passion)
    obj("bridges", bridges)

    def works(bm):
        crane(bm, -5.0, -27.0, 52.0, 116.0, 56.0, 55.0, 205.0, 2.6)     # the central crane, lowered to 174 m in July 2026
        crane(bm, 13.0, 51.0, 0.0, 60.0, 46.0, 72.0, 80.0, 2.4)
        crane(bm, -27.0, -60.0, 0.0, 44.0, 36.0, 66.0, 240.0, 1.8)
        for x0, y0 in ((-11.0, -55.0), (11.0, -55.0)):                   # netted scaffold on the nave roof
            box(bm, x0 - 1.4, y0 - 0.4, x0 + 1.4, y0 + 3.0, 40.0, 50.0, NET)
        for y in (-3.4, -1.1, 1.2, 3.5):
            prism(bm, (19.4, y, 52.0), (19.4, y, 72.0), 0.09, 0.09, 3, IRON)
        for z in (56.0, 60.0, 64.0, 68.0, 72.0):
            box(bm, 18.2, -3.5, 19.5, 3.6, z, z + 0.15, IRON)
    obj("works", works)
    obj("plaza", ground)

    for a, b in (((43.0, -34.0), (43.0, 30.0)), ((-50.5, -30.0), (-50.5, 30.0))):
        pf.walk([(*world(*a), 0.14), (*world(*b), 0.14)], people=34, width=4.0)
    for x, y in ((42, -2), (43, 6), (-50, -8), (-50, 12)):
        for k in range(5):
            wx, wy = world(x + rnd.uniform(-2, 2), y + rnd.uniform(-4, 4))
            pf.stand(wx, wy, 0.14, rnd.uniform(0, 360))
    return {"height": H}
