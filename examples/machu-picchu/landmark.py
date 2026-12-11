"""Machu Picchu, Peru: the citadel on its saddle under Huayna Picchu, for the Three.js page.

Frame: metres, +x east, +y north, +z up, origin at the pin (east edge of the Main Plaza, -13.1631, -72.5450; the pin's
ground is 2,439.76 m in the terrain tiles). Facts and their sources: RESEARCH.md; what was read off the photos:
refs/MEASURE.md. Marks: [M] published, [OSM] the map, [D] derived from map + terrain, [P] measured on a photo,
[E] an estimate where nothing was published or measurable (listed in the report).

What is built here:
- the terraces: the citadel's ground (map/site_surface.json, the terrain smoothed by map/clean_terrain.py) cut into
  level treads and vertical stone risers of RISER metres, everywhere inside the site outline (map/site.json). The
  engine's own ground is lowered 2 m under the site, so the terraces always lie on top of it;
- every ruin the map outlines inside the site, as granite walls with a trapezoid doorway, trapezoid windows and,
  on the narrow ends of oblong houses, gables at the measured pitch; roofless, except the reconstructed thatched
  huts (the Guardhouse, the five storehouses on the agricultural terraces, the two huts by the Sacred Rock);
- the named places from the map's points: the Torreon (Temple of the Sun), the Temple of the Three Windows, the
  Principal Temple and the Sacred Plaza, the Intihuatana and its terraced hill, the Sacred Rock, the Funerary Rock,
  the quarry (granite chaos) as boulders, the stairs the map draws, and llamas on the lawns (CC0 model, Quaternius);
- the cloud forest round it: trees planted (mp.extra_trees) wherever the map leaves land unmapped, so the slopes of
  Huayna Picchu and the gorge are wooded, as every photo shows.
"""
import bmesh, json, math, os, random
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import pf_core as pf

KEEP_OUT = []                  # landmark.clear_rects (place.json) covers the site

# ---- numbers (RESEARCH.md / refs/MEASURE.md) ---------------------------------------------------------------------
RISER = 1.5        # terrace step [D]: the map's terrace treads (OSM grass ways 15-29, 7-14) are 2.9-3.4 m apart and
                   # the terrain falls 1.0-1.5 m from one to the next; cc_10 shows plaza terraces of the same order [P]
CELL = 2.0         # terrace mesh cell
WALL_T = 0.8       # wall thickness [E]
EAVE_BIG, EAVE_SMALL = 3.8, 3.2   # wall height over the floor [P] cc_10: 4.2 m by a standing visitor (1.7 m assumed)
PITCH = math.radians(55.0)        # gable pitch [P] cc_10: 52-55 degrees; ES: thatch "inclinaciones de hasta 63" [M]
DOOR = (1.0, 0.8, 1.9)            # trapezoid doorway: bottom width, top width, height [E]; trapezoid shape [M] ES
WIN = (0.55, 0.42, 1.15, 1.85)    # window: bottom w, top w, sill, head [E]
SACRED_PLAZA = (-35.0, -63.0, 8.0)  # "a 16 m (52 ft) x 16 m (52 ft) terrace" [M] W; centre [OSM] node 5852235125
# The urban sector (both towns, the plaza, the temples): platforms and lawns, not field terraces. Drawn round the map's
# ruins and the plaza lawn (OSM grass way 43); everything else in the site is the agricultural terracing (W: "an
# agricultural sector to the southeast composed of terraces", ES: lower narrow terraces "alrededor de toda la ciudad").
URBAN, URBAN_FLAT, URBAN_FADE = [], 0.4, 25.0   # from map/site.json (clean_terrain.py): the town's outline; inside it the
                                                 # relief is pressed to 30 % for broad platforms (ES: the plaza 'construida sobre terrazas en diferentes niveles')
THATCHED = [(38.0, -239.0), (130.0, -200.0), (185.0, -200.0), (-90.0, 165.0)]   # near these: rebuilt huts (see below)

# ---- materials (linear RGB) -----------------------------------------------------------------------------------------
STONE, STONE_D, GRASS, GRASS_D, PATH, FLOOR, THATCH, ROCK, WOOD, TURF, TURF_D = range(11)


def mats():
    return [pf.simple_mat("mp_granite", (0.36, 0.28, 0.17), 0.85, bump=0.15),       # sunlit granite ashlar (cc_10, cc_11)
            pf.simple_mat("mp_granite_dark", (0.15, 0.12, 0.075), 0.9, bump=0.15),   # terrace risers, older field stone
            pf.simple_mat("grass_mp", (0.17, 0.58, 0.015), 0.95),                   # terrace lawns (cc_06, cc_10)
            pf.simple_mat("grass_mp_dry", (0.13, 0.44, 0.02), 0.95),
            pf.simple_mat("mp_path", (0.40, 0.29, 0.15), 0.9),                      # trodden paths, sand-coloured (cc_37)
            pf.simple_mat("mp_floor", (0.38, 0.33, 0.25), 0.9),                     # floors inside the houses
            pf.simple_mat("mp_thatch", (0.30, 0.21, 0.10), 1.0, bump=0.3),          # ichu thatch (cc_19)
            pf.simple_mat("mp_rock", (0.34, 0.27, 0.18), 0.8, bump=0.3),            # granite boulders, the sacred rocks
            pf.simple_mat("mp_wood", (0.20, 0.13, 0.07), 0.8),
            # field-terrace turf without the page's lawn shader: tried in v14, the flat bands read as map contours; unused
            pf.simple_mat("mp_turf", (0.11, 0.25, 0.035), 0.95),
            pf.simple_mat("mp_turf_dark", (0.065, 0.16, 0.025), 0.95)]


# ---- small helpers --------------------------------------------------------------------------------------------------
def inside(p, x, y):
    c = False
    for i in range(len(p)):
        (x1, y1), (x2, y2) = p[i - 1], p[i]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def area(p):
    return 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def centroid(p):
    return sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)


def seg_dist(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / L2))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


def face(bm, pts, mat, want=None):
    pts = [Vector(p) for p in pts]
    if want is not None:
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n.dot(Vector(want)) < 0:
            pts = pts[::-1]
    try:
        bm.faces.new([bm.verts.new(p) for p in pts]).material_index = mat
    except ValueError:
        pass


class Surface:
    """The smoothed site ground (map/site_surface.json) with flat zones pressed in, and its terrace level."""

    def __init__(self, flats):
        s = json.load(open(os.path.join(pf.PROJECT, "map", "site_surface.json")))
        self.s, self.z = s, s["z"]
        self.flats = []                                     # (x, y, r, level z) discs held at one tread level
        self.zc = self.raw(-20.0, 0.0)                      # the town's middle: the plaza
        self.pads = []                                      # (outline, bbox, level f) house platforms, set by build()
        for (x, y, r) in flats:
            self.flats.append((x, y, r, self.raw(x, y)))

    def raw(self, x, y):
        s = self.s
        fx, fy = (x - s["x0"]) / s["step"], (y - s["y0"]) / s["step"]
        i, j = max(0, min(s["nx"] - 2, int(fx))), max(0, min(s["ny"] - 2, int(fy)))
        a, b = min(1.0, max(0.0, fx - i)), min(1.0, max(0.0, fy - j))
        z, nx = self.z, s["nx"]
        return (z[j * nx + i] * (1 - a) * (1 - b) + z[j * nx + i + 1] * a * (1 - b) +
                z[(j + 1) * nx + i] * (1 - a) * b + z[(j + 1) * nx + i + 1] * a * b)

    def f(self, x, y):
        """Continuous level number: tread k covers k <= f < k + 1 and lies at (k + 1) * RISER."""
        z = self.raw(x, y)
        w = urban_w(x, y)
        if w > 0:
            z = z + w * URBAN_FLAT * (self.zc - z)
        for (cx, cy, r, zc) in self.flats:
            d = max(abs(x - cx), abs(y - cy))                 # square flats (plazas, platforms)
            if d < r:
                z = zc
            elif d < r + 4.0:
                w = (d - r) / 4.0
                z = zc * (1 - w) + z * w
        best = None
        for (p, bb, fk) in self.pads:                       # each house stands on its own flat platform (cc_10, cc_37)
            if bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3]:
                d = 0.0 if inside(p, x, y) else edge_dist(p, x, y)
                if d < PAD and (best is None or d < best[0]):
                    best = (d, fk)
        if best is not None:
            return best[1]
        f = z / RISER
        if w > 0.5:                                         # the town: platforms two treads (3 m) apart, so the city
            f = 2.0 * math.floor(f / 2.0) + 0.5             # climbs in tall retaining walls (user photos 2026-12-11)
        return f

    def level(self, x, y):
        return (math.floor(self.f(x, y)) + 1) * RISER


PAD = 1.6                                                   # [E] the platform reaches this far past a house's outer wall face


def dense(p, step=0.25):
    """Points along a polygon's edges every `step` metres."""
    out = []
    for i in range(len(p)):
        a, b = p[i - 1], p[i]
        n = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out


def resolve_overlaps(blds):
    """OSM outlines of neighbouring rooms often overlap by a few decimetres, so one room's wall would stand inside the
    next one's. Bigger rooms win: a smaller room that overlaps is moved inward until clear, or dropped if it cannot be."""
    out = []
    for p, b in sorted(blds, key=lambda pb: -abs(area(pb[0]))):
        if area(p) < 0:
            p = p[::-1]
        q = p
        for _ in range(3):
            pen = 0.0
            for r, _b in out:
                for x, y in dense(q):
                    if inside(r, x, y):
                        pen = max(pen, edge_dist(r, x, y))
                for x, y in dense(r):
                    if inside(q, x, y):
                        pen = max(pen, edge_dist(q, x, y))
            if pen < 0.02:
                break
            q = inset(q, pen + 0.1)
        else:
            q = None
        if q is not None and abs(area(q)) > 4.0:
            out.append((q, b))
    pf.log("houses: %d of %d outlines kept after overlap check" % (len(out), len(blds)))
    return out


def edge_dist(p, x, y):
    return min(seg_dist(x, y, p[i - 1], p[i]) for i in range(len(p)))


def urban_w(x, y):
    """1 inside the town, fading to 0 at its outline over URBAN_FADE metres."""
    if not inside(URBAN, x, y):
        return 0.0
    return min(1.0, edge_dist(URBAN, x, y) / URBAN_FADE)


# ---- the terraces ---------------------------------------------------------------------------------------------------
def clip(poly, fv, k, above):
    """Clip a polygon (points with level values) to f >= k (above) or f < k."""
    out = []
    n = len(poly)
    for i in range(n):
        (p, a), (q, b) = poly[i], poly[(i + 1) % n]
        pin = a >= k if above else a < k
        qin = b >= k if above else b < k
        if pin:
            out.append((p, a))
        if pin != qin:
            t = (k - a) / (b - a)
            out.append(((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), k))
    return out


COPING = True         # a granite crown band along each terrace wall: with it the field terraces read as stepped walls (v13)


def terraces(bm, S, SITE, tread_mat):
    xs = [p[0] for p in SITE]
    ys = [p[1] for p in SITE]
    nx = int((max(xs) - min(xs)) / CELL) + 2
    ny = int((max(ys) - min(ys)) / CELL) + 2
    x0, y0 = min(xs), min(ys)
    P = {}
    for j in range(ny):
        for i in range(nx):
            x, y = x0 + i * CELL, y0 + j * CELL
            if inside(SITE, x, y):
                P[(i, j)] = ((x, y), S.f(x, y))
    edges = {}
    ntri = 0
    for (i, j) in list(P):
        if (i + 1, j) in P and (i, j + 1) in P and (i + 1, j + 1) in P:
            for tri in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))):
                ntri += 1
                for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
                    key = (min(a, b), max(a, b))
                    edges[key] = None if key in edges else (a, b)
                poly = [P[t] for t in tri]
                fs = [v[1] for v in poly]
                k0, k1 = math.floor(min(fs)), math.floor(max(fs))
                for k in range(k0, k1 + 1):
                    piece = poly
                    if k > k0:
                        piece = clip(piece, None, k, True)
                    if k < k1:
                        piece = clip(piece, None, k + 1, False)
                    if len(piece) >= 3:
                        z = (k + 1) * RISER
                        cx, cy = centroid([p for p, _ in piece])
                        face(bm, [(p[0], p[1], z) for p, _ in piece], tread_mat(cx, cy, k), (0, 0, 1))
                for k in range(k0 + 1, k1 + 1):            # risers where the level steps up across the triangle
                    seg = []
                    for a, b in ((poly[0], poly[1]), (poly[1], poly[2]), (poly[2], poly[0])):
                        if (a[1] < k) != (b[1] < k):
                            t = (k - a[1]) / (b[1] - a[1])
                            seg.append((a[0][0] + (b[0][0] - a[0][0]) * t, a[0][1] + (b[0][1] - a[0][1]) * t))
                    if len(seg) == 2 and math.hypot(seg[0][0] - seg[1][0], seg[0][1] - seg[1][1]) > 1e-3:
                        lo = min(poly, key=lambda v: v[1])[0]           # downhill: toward the lowest corner
                        (ax, ay), (bx, by) = seg
                        mx, my = (ax + bx) / 2, (ay + by) / 2
                        urb = inside(URBAN, mx, my)        # in the town the platform walls are dressed granite, not dark field stone
                        face(bm, [(ax, ay, k * RISER - 0.25), (bx, by, k * RISER - 0.25), (bx, by, (k + 1) * RISER + 0.12), (ax, ay, (k + 1) * RISER + 0.12)],
                             STONE if urb else STONE_D, (lo[0] - mx, lo[1] - my, 0))
                        # the wall's crown: a 0.45 m band of stone along the upper tread's edge, 12 cm proud of the lawn
                        dx, dy = lo[0] - mx, lo[1] - my
                        sx, sy = bx - ax, by - ay
                        L = math.hypot(sx, sy)
                        nx_, ny_ = -sy / L, sx / L
                        if nx_ * dx + ny_ * dy > 0:
                            nx_, ny_ = -nx_, -ny_                    # uphill
                        zc = (k + 1) * RISER + 0.12
                        if COPING:
                          face(bm, [(ax, ay, zc), (bx, by, zc), (bx + nx_ * 0.6, by + ny_ * 0.6, zc), (ax + nx_ * 0.6, ay + ny_ * 0.6, zc)], STONE, (0, 0, 1))
    # the rim: a retaining wall from the outermost treads down into the ground
    for key, e in edges.items():
        if e is None:
            continue
        (a, fa), (b, fb) = P[e[0]], P[e[1]]
        za, zb = (math.floor(fa) + 1) * RISER, (math.floor(fb) + 1) * RISER
        ga, gb = pf.gz(*a) - 0.6, pf.gz(*b) - 0.6
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        cx, cy = centroid(SITE)
        out = (mx - cx, my - cy, 0)
        if za > ga + 0.05 or zb > gb + 0.05:
            face(bm, [(a[0], a[1], min(ga, za)), (b[0], b[1], min(gb, zb)), (b[0], b[1], zb), (a[0], a[1], za)], STONE_D, out)
    pf.log("terraces: %d cells, riser %.1f m" % (ntri // 2, RISER))


# ---- walls with openings --------------------------------------------------------------------------------------------
def inset(pts, t):
    """The polygon moved t metres inward (counter-clockwise input): each edge shifted, corners re-intersected."""
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        d1, d2 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n1, n2 = Vector((-d1.y, d1.x)), Vector((-d2.y, d2.x))       # left normals: inward for CCW
        a, b = p0 + n1 * t, p2 + n2 * t
        den = d1.x * d2.y - d1.y * d2.x
        if abs(den) < 1e-6:
            out.append(tuple(p1 + n1 * t))
        else:
            s = ((b.x - a.x) * d2.y - (b.y - a.y) * d2.x) / den
            out.append(tuple(a + d1 * s))
    return out


def wall_piece(bm, o0, o1, n0, n1, outline, holes, mat):
    """One straight wall between outer corners o0 -> o1 and inner corners n0 -> n1, cut from a profile drawn in the
    wall's own plane: outline [(u, z), ...] (u metres along o0 -> o1) and holes [[(u, z), ...], ...] (windows, doors)."""
    o0, o1, n0, n1 = Vector((*o0, 0)), Vector((*o1, 0)), Vector((*n0, 0)), Vector((*n1, 0))
    L = (o1 - o0).length
    U = (o1 - o0) / L
    N = Vector((U.y, -U.x, 0))                                  # outward (polygon is counter-clockwise)
    t = (o0 - n0).dot(N)

    def front(u, z):
        return o0 + U * u + Vector((0, 0, z))

    def back(u, z):
        if u <= 1e-3:
            return n0 + Vector((0, 0, z))
        if u >= L - 1e-3:                                       # mathutils is float32: Li and L differ in the 7th digit
            return n1 + Vector((0, 0, z))
        return o0 + U * u - N * t + Vector((0, 0, z))

    loops = [outline] + holes
    tris = tessellate_polygon([[Vector((u, z, 0)) for u, z in lp] for lp in loops])
    flat = [p for lp in loops for p in lp]
    for a, b, c in tris:
        pa, pb, pc = flat[a], flat[b], flat[c]
        face(bm, [front(*pa), front(*pb), front(*pc)], mat, N)
        face(bm, [back(*pa), back(*pb), back(*pc)], mat, -N)
    for li, lp in enumerate(loops):
        cu = sum(p[0] for p in lp) / len(lp)
        cz = sum(p[1] for p in lp) / len(lp)
        for i in range(len(lp)):
            p, q = lp[i], lp[(i + 1) % len(lp)]
            mid = Vector(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2))
            d = mid - Vector((cu, cz))
            if li > 0:
                d = -d                                           # a hole's sides face into the hole
            want = U * d.x + Vector((0, 0, d.y))
            if p[0] <= 1e-3 and q[0] <= 1e-3:
                want = -U
            if p[0] >= L - 1e-3 and q[0] >= L - 1e-3:
                want = U
            face(bm, [front(*p), front(*q), back(*q), back(*p)], mat, want)


def trap(uc, wb, wt, z0, z1):
    return [(uc - wb / 2, z0), (uc + wb / 2, z0), (uc + wt / 2, z1), (uc - wt / 2, z1)]


def house(bm, pts, z0, zf, eave, rng, gables=True, open_edge=None, door=True, windows=True, thatch=False, mat=STONE):
    """A roofless Inca house on outline pts (counter-clockwise): walls from z0 (buried a little) to zf + eave, a
    trapezoid doorway in the longest wall, windows along the long walls, gables on the short ends of oblong rooms."""
    pts = [tuple(p) for p in pts]
    if area(pts) < 0:
        pts = pts[::-1]
    inn = inset(pts, WALL_T)
    n = len(pts)
    L = [math.dist(pts[i], pts[(i + 1) % n]) for i in range(n)]
    longest = max(range(n), key=lambda i: L[i])
    top = zf + eave
    rect = n == 4 and gables
    short = sorted(range(n), key=lambda i: L[i])[:2] if rect else []
    if rect and (max(L) / max(0.1, min(L)) < 1.3 or min(L) > 7.5):
        short = []                                      # gables only on oblong rooms of house width (cc_10, cc_37)
    ridge = None
    for i in range(n):
        if i == open_edge:
            continue
        o0, o1, n0, n1 = pts[i], pts[(i + 1) % n], inn[i], inn[(i + 1) % n]
        Li = L[i]
        if Li < 0.3:
            continue
        outline = [(0.0, z0 - zf), (Li, z0 - zf), (Li, eave), (0.0, eave)]
        if i in short:
            rise = (Li / 2) * math.tan(PITCH)
            outline = [(0.0, z0 - zf), (Li, z0 - zf), (Li, eave), (Li / 2, eave + rise), (0.0, eave)]
            ridge = eave + rise
        holes = []
        if door and i == longest and Li > 2.2:
            holes.append(trap(Li / 2, *DOOR[:2], 0.0, DOOR[2]))
        elif windows and Li > 4.2 and i not in short:
            k = int((Li - 1.6) / 2.6)
            for w in range(k):
                uc = Li * (w + 1) / (k + 1)
                holes.append(trap(uc, WIN[0], WIN[1], WIN[2], WIN[3]))
        outline = [(u, z + zf) for u, z in outline]
        holes = [[(u, z + zf) for u, z in h] for h in holes]
        wall_piece(bm, o0, o1, n0, n1, outline, holes, mat)
    if thatch and ridge is not None:
        roof(bm, pts, short, zf + eave, zf + ridge)
    return top if ridge is None else zf + ridge


def roof(bm, pts, short, ze, zr):
    """A thatched gable roof over a rectangle: two thick slopes from the eaves (0.6 m out) to the ridge."""
    s0, s1 = short
    a0, a1 = Vector(pts[s0]), Vector(pts[(s0 + 1) % 4])
    b0, b1 = Vector(pts[s1]), Vector(pts[(s1 + 1) % 4])
    m0, m1 = (a0 + a1) / 2, (b0 + b1) / 2                     # ridge ends, over the gables' apexes
    ax = (m1 - m0).normalized()
    m0e, m1e = m0 - ax * 0.4, m1 + ax * 0.4
    th = 0.35
    for c0, c1 in ((a0, b1), (a1, b0)):                       # each long side: from its two corners
        side = ((c0 + c1) / 2 - (m0 + m1) / 2)
        side.normalize()
        e0 = c0 - ax * 0.0
        # eave line: the long wall's outer top edge pushed 0.6 m out and down along the slope
        slope = math.tan(PITCH)
        out = 0.6
        p0 = Vector((*(m0e.xy), zr)) + Vector((0, 0, th))
        p1 = Vector((*(m1e.xy), zr)) + Vector((0, 0, th))
        half = abs((c0.xy - m0.xy).dot(side.xy)) + out
        q0 = Vector((*(m0e.xy + side.xy * half), zr - half * slope + th))
        q1 = Vector((*(m1e.xy + side.xy * half), zr - half * slope + th))
        lo = [q0, q1, p1, p0]
        lo2 = [v - Vector((0, 0, th)) for v in lo]
        face(bm, lo, THATCH, (side.x, side.y, 1.0))
        face(bm, lo2, THATCH, (-side.x, -side.y, -1.0))
        for u, v in zip(range(4), [1, 2, 3, 0]):
            a, b = lo[u], lo[v]
            mid = (a + b) / 2
            c = sum(lo, Vector()) / 4
            face(bm, [a, b, lo2[v], lo2[u]], THATCH, mid - c)


# ---- named places -----------------------------------------------------------------------------------------------------
def rock_blob(bm, x, y, z, sx, sy, sz, rng, mat=ROCK, rot=0.0):
    r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    c, s = math.cos(rot), math.sin(rot)
    for v in r["verts"]:
        k = 1.0 + rng.uniform(-0.18, 0.18)
        px, py, pz = v.co.x * sx * k, v.co.y * sy * k, v.co.z * sz * k
        v.co = Vector((x + px * c - py * s, y + px * s + py * c, z + max(pz, -sz * 0.35)))
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = mat
        f.smooth = False


def slab(bm, x, y, z, w, d, h, rot, mat, top_pts=None):
    """A thin standing stone: footprint w x d turned by rot, its top an irregular outline (u, z) across the width."""
    c, s = math.cos(rot), math.sin(rot)
    prof = top_pts or [(-w / 2, h), (w / 2, h)]
    outline = [(-w / 2, 0.0), (w / 2, 0.0)] + sorted(prof, key=lambda p: -p[0])
    o0 = (x - c * w / 2 + s * d / 2, y - s * w / 2 - c * d / 2)
    o1 = (x + c * w / 2 + s * d / 2, y + s * w / 2 - c * d / 2)
    n0 = (x - c * w / 2 - s * d / 2, y - s * w / 2 + c * d / 2)
    n1 = (x + c * w / 2 - s * d / 2, y + s * w / 2 + c * d / 2)
    wall_piece(bm, o0, o1, n0, n1, [(u + w / 2, zz + z) for u, zz in outline], [], mat)


def stairs(bm, osm, S, SITE, blds=()):
    """The map's steps inside the site: stone flights cut down through the terraces, 1.2 m wide. Each step's top
    follows the terrace levels averaged over 1.8 m either way and rounded to a 0.18 m rise [E], so a flight climbs a
    1.5 m terrace wall in steps instead of one block, its upper end set into the tread above."""
    n = 0
    RUN = 0.45
    for r in osm["roads"]:
        if r["k"] != "steps":
            continue
        p = r["p"]
        if not all(inside(SITE, *q) for q in p):
            continue
        sm = []                                                 # (x, y, ux, uy, run) step centres along the flight
        for (ax, ay), (bx, by) in zip(p, p[1:]):
            L = math.hypot(bx - ax, by - ay)
            if L < 0.5:
                continue
            ux, uy = (bx - ax) / L, (by - ay) / L
            k_ = max(1, int(L / RUN))
            for k in range(k_):
                t = (k + 0.5) / k_
                sm.append((ax + (bx - ax) * t, ay + (by - ay) * t, ux, uy, L / k_))
        lv = [S.level(x, y) for x, y, *_ in sm]
        W = 4
        for i, (cx, cy, ux, uy, run) in enumerate(sm):
            win = lv[max(0, i - W): i + W + 1]
            zt = round((sum(win) / len(win)) / 0.18) * 0.18 + 0.05
            zlo = min(win) - 0.3
            if any(inside(q, cx, cy) or edge_dist(q, cx, cy) < 1.2 for q, bb in blds
                   if bb[0] - 1.2 <= cx <= bb[2] + 1.2 and bb[1] - 1.2 <= cy <= bb[3] + 1.2):
                continue                                       # the house walls stand there: the flight stops at them
            pf.cube(bm, (cx, cy, (zlo + zt) / 2), (run, 1.2, zt - zlo), math.atan2(uy, ux), mat=STONE)
            n += 1
    pf.log("stairs: %d steps" % n)


def torreon(bm, cx, cy, zf):
    """The Torreon (Temple of the Sun): a curved wall round the sacred rock, one straight side, two trapezoid
    windows. Sized on the map's outline at the Templo del Sol point [OSM]; heights [E]."""
    R, H = 5.2, 4.6
    seg = 20
    outer, inner = [], []
    for i in range(seg + 1):
        a = math.radians(-100 + 200 * i / seg)
        outer.append((cx + R * math.cos(a), cy + R * math.sin(a)))
    pts = outer                                                   # the arc, closed by its chord (the west side)
    poly = pts[:]
    if area(poly) < 0:
        poly = poly[::-1]
    inn = inset(poly, WALL_T)
    n = len(poly)
    for i in range(n):
        o0, o1 = poly[i], poly[(i + 1) % n]
        Li = math.dist(o0, o1)
        holes = []
        if i in (5, 14) and Li > 1.2:
            holes.append(trap(Li / 2, 0.6, 0.5, zf + 1.3, zf + 2.1))
        if i == n - 1:                                           # the straight side: the door
            holes.append(trap(Li / 2, 1.0, 0.8, zf, zf + 1.9))
        wall_piece(bm, o0, o1, inn[i], inn[(i + 1) % n], [(0, zf - 1.0), (Li, zf - 1.0), (Li, zf + H), (0, zf + H)], holes, STONE)
    rock_blob(bm, cx + 0.5, cy, zf + 0.2, 2.2, 1.6, 1.0, random.Random(3))


def hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for q in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], q) <= 0:
            up.pop()
        up.append(q)
    return lo[:-1] + up[:-1]


def compounds(bm, blds, S, osm):
    """Kancha walls: rooms the map draws within 4 m of each other are one compound ("cuatro construcciones
    rectangulares dispuestas en torno a un patio central", ES), closed by a 2.2 m perimeter wall round the group,
    built in 2 m pieces on the local platform, with gaps where a mapped path or stair passes and wherever it would
    touch a room of another group. Groups whose hull is more than 3.2 times their rooms' area (open plazas) are skipped."""
    n = len(blds)
    par = list(range(n))
    def fd(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    bb = [(min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)) for p, _ in blds]
    for i in range(n):
        for j in range(i + 1, n):
            a, b = bb[i], bb[j]
            if max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3]) < 4.0:
                par[fd(i)] = fd(j)
    groups = {}
    for i in range(n):
        groups.setdefault(fd(i), []).append(i)
    paths = [[tuple(q) for q in r["p"]] for r in osm["roads"] if r.get("k") in ("footway", "steps", "path")]
    def near_path(x, y, d):
        for pl in paths:
            for k in range(1, len(pl)):
                if seg_dist(x, y, pl[k - 1], pl[k]) < d:
                    return True
        return False
    nw = ng = 0
    for g in groups.values():
        if len(g) < 3:
            continue
        pts = [q for i in g for q in blds[i][0]]
        h = hull(pts)
        ha = abs(area(h))
        ra = sum(abs(area(blds[i][0])) for i in g)
        if ha > 3.2 * ra:
            continue
        cx, cy = centroid(h)
        h = [(x + (x - cx) / max(math.hypot(x - cx, y - cy), 1e-6) * 1.2, y + (y - cy) / max(math.hypot(x - cx, y - cy), 1e-6) * 1.2) for x, y in h]
        if not all(inside(URBAN, x, y) for x, y in h):
            continue
        ng += 1
        others = [i for i in range(n) if i not in g]
        for k in range(len(h)):
            (ax, ay), (bx, by) = h[k - 1], h[k]
            L = math.hypot(bx - ax, by - ay)
            m = max(1, int(L / 2.0))
            rot = math.atan2(by - ay, bx - ax)
            for t in range(m):
                u = (t + 0.5) / m
                x, y = ax + (bx - ax) * u, ay + (by - ay) * u
                if near_path(x, y, 1.3):
                    continue
                if any(bb[i][0] - 1.5 < x < bb[i][2] + 1.5 and bb[i][1] - 1.5 < y < bb[i][3] + 1.5 and
                       (inside(blds[i][0], x, y) or edge_dist(blds[i][0], x, y) < 1.5) for i in others):
                    continue
                if any(inside(blds[i][0], x, y) for i in g):
                    continue
                zl = S.level(x, y)
                pf.cube(bm, (x, y, zl + 2.2 - 1.9), (L / m + 0.05, WALL_T * 0.85, 3.8), rot, mat=STONE)
                nw += 1
    pf.log("kancha walls: %d groups, %d wall pieces" % (ng, nw))


def build(mp):
    osm = json.load(open(os.path.join(pf.PROJECT, "map", "osm.json")))
    site = json.load(open(os.path.join(pf.PROJECT, "map", "site.json")))
    SITE = [tuple(p) for p in site["site"]]
    URBAN[:] = [tuple(p) for p in site["urban"]]
    rng = random.Random(11)
    S = Surface([SACRED_PLAZA, (-74.0, 3.0, 6.0), (-87.0, 150.0, 7.0), (31.0, -253.0, 5.0)])
    M = mats()

    blds = []
    for b in osm["buildings"]:
        p = [tuple(q) for q in b["p"]]
        if len(p) > 2 and p[0] == p[-1]:
            p = p[:-1]
        if len(p) < 3:
            continue
        cx, cy = centroid(p)
        if inside(SITE, cx, cy) and (b["k"] == "ruins" or b.get("name") == "Casa del Guardian"):
            blds.append((p, b))
    blds = resolve_overlaps(blds)
    for p, b in blds:                                   # house platforms: each room's floor is one flat tread
        fk = math.floor(S.f(*centroid(p))) + 0.5
        S.pads.append((p, (min(q[0] for q in p) - PAD, min(q[1] for q in p) - PAD, max(q[0] for q in p) + PAD, max(q[1] for q in p) + PAD), fk))
    bbs = [(min(q[0] for q in p) - 2.5, min(q[1] for q in p) - 2.5, max(q[0] for q in p) + 2.5, max(q[1] for q in p) + 2.5) for p, _ in blds]
    grass = [a["p"] for a in osm["areas"] if a["k"] == "grass" and len(a["p"]) > 2]
    gbb = [(min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)) for p in grass]
    paths = []
    for r in osm["roads"]:
        if r["k"] in ("footway", "path", "steps"):
            for a, b in zip(r["p"], r["p"][1:]):
                paths.append((a, b))
    pgrid = {}
    for a, b in paths:
        for gx in range(int(min(a[0], b[0]) // 10) - 1, int(max(a[0], b[0]) // 10) + 2):
            for gy in range(int(min(a[1], b[1]) // 10) - 1, int(max(a[1], b[1]) // 10) + 2):
                pgrid.setdefault((gx, gy), []).append((a, b))

    def tread_mat(x, y, k=0):
        for (p, b), bb in zip(blds, bbs):
            if bb[0] + 2.5 <= x <= bb[2] - 2.5 and bb[1] + 2.5 <= y <= bb[3] - 2.5 and inside(p, x, y):
                return FLOOR
        for a, b in pgrid.get((int(x // 10), int(y // 10)), ()):
            if seg_dist(x, y, a, b) < 0.55:
                return PATH
        for p, bb in zip(grass, gbb):
            if bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3] and inside(p, x, y):
                return GRASS if (k % 2 or inside(URBAN, x, y)) else GRASS_D
        if not inside(URBAN, x, y):
            return GRASS if k % 2 else GRASS_D                  # field terraces: alternate tones read as steps from afar
        return GRASS

    bm = bmesh.new()
    terraces(bm, S, SITE, tread_mat)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.005)
    t = pf.mesh_obj("mp_terraces", bm, M)
    t["pf_ground"] = 1                 # pf inspect: the ground the ruins stand on and are set into, not a building part

    # ---- the houses ----
    bm = bmesh.new()
    nth = 0
    tops = []
    named = {"torreon": (27.0, -108.0), "three_windows": (-28.0, -58.0), "principal": (-44.0, -51.0)}
    taken = {}
    for key, (nx_, ny_) in named.items():
        best = min(range(len(blds)), key=lambda i: math.dist(centroid(blds[i][0]), (nx_, ny_)))
        if math.dist(centroid(blds[best][0]), (nx_, ny_)) < 8.0:
            taken[best] = key
    for i, (p, b) in enumerate(blds):
        if area(p) < 0:
            p = p[::-1]
        cx, cy = centroid(p)
        zf = S.level(cx, cy)
        z0 = min(S.level(x, y) for x, y in p + [(cx, cy)]) - RISER - 2.5   # down into the lowered ground
        A = abs(area(p))
        eave = (EAVE_BIG if A > 30 else EAVE_SMALL) + rng.uniform(-0.3, 0.3)
        key = taken.get(i)
        th = any(math.dist((cx, cy), t) < 30 for t in THATCHED) and (b.get("name") == "Casa del Guardian" or A > 25)
        if key == "torreon":
            torreon(bm, cx, cy, zf)
            continue
        open_edge = None
        if key in ("three_windows", "principal") or b.get("name") == "Casa del Guardian":
            tgt = (SACRED_PLAZA[0], SACRED_PLAZA[1]) if key else (31.0, -253.0)   # the open side faces the plaza / the rock
            n = len(p)
            open_edge = max(range(n), key=lambda k: (Vector(((p[k][0] + p[(k + 1) % n][0]) / 2 - cx, (p[k][1] + p[(k + 1) % n][1]) / 2 - cy)).normalized()).dot(
                Vector((tgt[0] - cx, tgt[1] - cy)).normalized()))
        if th:
            nth += 1
        top = house(bm, p, z0, zf, eave, rng, gables=True, open_edge=open_edge, door=open_edge is None,
                    windows=key != "principal", thatch=th)
        tops.append(top)
    pf.log("houses: %d walls on the map's outlines, %d with thatch" % (len(blds), nth))
    compounds(bm, blds, S, osm)

    # Intihuatana: the carved stone on its hill top [OSM] node 874540036; sizes [E] from cc_53 proportions
    ix, iy = -74.0, 3.0
    zi = S.level(ix, iy)
    pf.cube(bm, (ix, iy, zi + 0.5), (2.6, 1.8, 1.2), math.radians(20), mat=ROCK)
    pf.cube(bm, (ix + 0.3, iy + 0.1, zi + 1.4), (0.45, 0.4, 0.7), math.radians(20), mat=ROCK)
    # the Sacred Rock: a flat-faced stone on a wide pedestal [M] ES; [OSM] node 9726879350; sizes [E]
    sx, sy = -87.0, 150.0
    zs = S.level(sx, sy)
    pf.cube(bm, (sx, sy, zs + 0.15), (9.0, 4.0, 0.9), math.radians(30), mat=STONE)
    slab(bm, sx, sy, zs + 0.5, 7.0, 0.9, 3.0, math.radians(30), ROCK,
         [(-3.5, 1.2), (-2.4, 2.1), (-1.0, 2.9), (0.2, 3.1), (1.3, 2.5), (2.6, 1.9), (3.5, 1.0)])
    # the Funerary Rock: a carved granite block by the Guardhouse [OSM] node 13198843223; sizes [E]
    fx_, fy_ = 31.0, -253.0
    zfr = S.level(fx_, fy_)
    pf.cube(bm, (fx_, fy_, zfr + 0.4), (3.6, 1.8, 1.0), math.radians(-30), mat=ROCK)
    pf.cube(bm, (fx_ + 0.6, fy_ + 0.3, zfr + 1.05), (1.6, 1.4, 0.4), math.radians(-30), mat=ROCK)
    # the quarry ("Caos Granitico" [OSM] node 12940704693): loose granite blocks; the whole site was a quarry [M] ES
    qr = random.Random(5)
    nb = 0
    placed = []
    for _ in range(70):
        a, d = qr.uniform(0, 2 * math.pi), 16.0 * math.sqrt(qr.random())
        x, y = -33.0 + d * math.cos(a) * 1.3, -119.0 + d * math.sin(a)
        s = qr.uniform(0.6, 1.8)
        sx_, rot = s * qr.uniform(1.0, 1.6), qr.uniform(0, 3.14)
        rr = sx_ * 1.2                                          # the blob's reach (its jitter included)
        if not inside(SITE, x, y) or any(math.dist((x, y), (px, py)) < rr + pr for px, py, pr in placed):
            continue                                            # loose blocks lie apart, not inside one another
        lv = {S.level(x + ox * rr, y + oy * rr) for ox, oy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))}
        if len(lv) > 1:
            continue                                            # each block rests on one tread, not across a terrace wall
        placed.append((x, y, rr))
        rock_blob(bm, x, y, S.level(x, y) - 0.1, sx_, s, s * 0.7, qr, rot=rot)
        nb += 1
    pf.log("quarry: %d boulders" % nb)
    pf.mesh_obj("mp_walls", bm, M)
    bm = bmesh.new()
    stairs(bm, osm, S, SITE, [(p, (min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p))) for p, _ in blds])
    st = pf.mesh_obj("mp_stairs", bm, M)
    st["pf_ground"] = 1                # pf inspect: flights cut down through the terrace ground, part of it

    # ---- llamas (CC0, Quaternius) on the lawns, as photographed grazing on the terraces (cc_10, cc_23, cc_27) ----
    path = os.path.join(pf.PROJECT, "assets", "models", "llama_quaternius.glb")
    if os.path.exists(path) and pf.arg("llamas", "1") == "1":
        try:
            import pf_life
            proto = pf_life.load_model(path, "llama", pf.collection("mp_protos", hidden=True), yaw=0.0, height=1.75)
            spots = [(-20, 40), (-12, 30), (-30, 10), (60, 20), (72, 5), (110, -135), (118, -128), (-40, 70)]
            for k, (x, y) in enumerate(spots):
                if proto is None:
                    break
                o = proto.copy()
                o.name = "llama_%d" % k
                o.location = (x, y, S.level(x, y))
                o.rotation_euler = (0, 0, random.Random(k).uniform(0, 6.28))
                pf.link_obj(o)
            pf.log("llamas: %d" % len(spots))
        except Exception as e:
            pf.log("llamas skipped:", repr(e))

    # ---- the cloud forest: trees wherever the map leaves the land unmapped ----
    tr = random.Random(21)
    extra = []
    R = mp.R
    R2 = 1.6 * R                                                # past the radius, sparser, so a high view's edge is wooded too
    step = 7.5
    n = int(2 * R2 / step)
    for j in range(n):
        for i in range(n):
            x = -R2 + (i + tr.random()) * step
            y = -R2 + (j + tr.random()) * step
            d2 = x * x + y * y
            if d2 > R2 * R2 or inside(SITE, x, y) or (d2 > R * R and tr.random() < (0.55 if d2 < (1.6 * R) ** 2 else 0.75)):
                continue
            if mp.in_water(x, y) or mp.in_building(x, y):
                continue
            k = mp.in_area(x, y)
            if k in ("grass", "parking", "railyard", "pitch", "pier", "park"):
                continue
            rd = mp.road_near(x, y)
            if rd and rd[0] < 2.5:
                continue
            g = pf.gz(x, y)
            sl = math.hypot(pf.gz(x + 4, y) - pf.gz(x - 4, y), pf.gz(x, y + 4) - pf.gz(x, y - 4)) / 8.0
            if sl > 1.9 and tr.random() < 0.7:                    # bare rock on the sheerest faces (web.rock paints them)
                continue
            if sl > 0.9:                                          # steep faces: thick low growth clinging to the rock, no big crowns
                extra.append((x, y, 0.0, tr.uniform(0.6, 0.85), tr.choice((0, 1)), tr.uniform(0, 6.283)))   # (user's photos 2026-12-11)
                if tr.random() < 0.35:                            # a mat over dark green ground, not single crowns; few enough for the page's speed
                    extra.append((x + tr.uniform(-3.5, 3.5), y + tr.uniform(-3.5, 3.5), 0.0, tr.uniform(0.5, 0.7), 1, tr.uniform(0, 6.283)))
                continue
            # cloud forest reads as a dense carpet from the ruins, not single crowns (user's photos 2026-12-11)
            extra.append((x, y, 0.0, tr.uniform(0.6, 0.9), tr.choice((0, 0, 1, 2)), tr.uniform(0, 6.283)))
            if tr.random() < 0.25:
                extra.append((x + tr.uniform(-3.5, 3.5), y + tr.uniform(-3.5, 3.5), 0.0, tr.uniform(0.5, 0.8), tr.choice((0, 1)), tr.uniform(0, 6.283)))
    mp.extra_trees = extra
    pf.log("cloud forest: %d trees on unmapped land" % len(extra))
    import collections
    pf.log("cloud forest by ring (100 m):", sorted(collections.Counter(int(math.hypot(t[0], t[1]) // 100) for t in extra).items()))
    return {"height": max(tops) if tops else 10.0}
