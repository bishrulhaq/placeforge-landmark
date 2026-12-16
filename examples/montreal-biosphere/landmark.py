"""The Montreal Biosphere (the United States pavilion of Expo 67), as it stands today, with Eric
Gauthier's museum inside. The clear panes are added: the real dome is bare steel since the 1976 fire. Frame: metres, +x east, +y north, the pin on the dome's axis. Sources: RESEARCH.md.

Dome: a 16-frequency Class I icosahedral grid with a vertex at the top. Chris Kitrick's reading of the 1966 Fuller & Sadao
drawings gives the equator in 80 equal parts (5 x 16), the outer diameter 250 ft, and one inner node per outer triangle at a
radius of 121.5 ft, on three legs, joined into a hexagonal inner frame. Below the equator 80-part level rings step down.
"""
import bmesh, bpy, json, math, os
from mathutils import Vector
import pf_core as pf

FT = 0.3048
RO, RI = 125 * FT, 121.5 * FT            # outer and inner layer radii
H = 62.0                                 # height over the plaza
N, LOW = 16, 11                          # frequency; level rings under the equator (counted on cc_01)
TUBE_O, TUBE_I = 0.0889 / 2, 0.073 / 2   # 3.5 in and 2.875 in tubes (about 3 in in print; the ratio read off cc_05)
CZ = H - RO - TUBE_O                     # height of the sphere's centre
KEEP_OUT = [(0.0, 0.0, 44.0), (-33.0, -80.0, 13.0), (-18.0, -72.0, 10.0), (-14.0, -92.0, 11.0), (-15.0, -108.0, 11.0), (-16.0, -124.0, 11.0), (-17.0, -138.0, 9.0), (-30.0, -42.0, 16.0), (-11.0, -55.0, 9.0), (-12.0, -75.0, 9.0), (5.0, -42.0, 12.0)]
AX = math.radians(-6.0)                  # the museum's long axis: 6 degrees east of north (mapped corridor)


# ---- the grid ------------------------------------------------------------------------------------------------------
def grid():
    """Outer nodes by ring, top down, and the outer triangles."""
    lat = math.atan(0.5)
    T = Vector((0, 0, 1))
    up = [Vector((math.cos(lat) * math.cos(a), math.cos(lat) * math.sin(a), math.sin(lat))) for a in (math.radians(72 * i) for i in range(5))]
    dn = [Vector((math.cos(lat) * math.cos(a), math.cos(lat) * math.sin(a), -math.sin(lat))) for a in (math.radians(72 * i + 36) for i in range(5))]
    rows = [[T.copy()]]
    for k in range(1, N + 1):                                   # the cap: ring k has 5k nodes
        rows.append([(T * (N - k) + up[s] * (k - j) + up[(s + 1) % 5] * j).normalized() for s in range(5) for j in range(k)])
    for k in range(1, N // 2 + 1):                              # the band down to the equator: 80 nodes a ring
        ring = []
        for s in range(5):
            ring += [(up[s] * (N - k - j) + dn[s] * k + up[(s + 1) % 5] * j).normalized() for j in range(N - k)]
            ring += [(up[(s + 1) % 5] * (N - k) + dn[s] * (k - j) + dn[(s + 1) % 5] * j).normalized() for j in range(k)]
        rows.append(ring)
    tris = []
    for k in range(N):
        for s in range(5):
            for j in range(k + 1):
                a, b, c = (k + 1, s * (k + 1) + j), (k + 1, (s * (k + 1) + j + 1) % (5 * (k + 1))), (k, (s * k + j) % max(5 * k, 1))
                tris.append((a, b, c))
                if j < k:
                    tris.append((c, (k + 1, s * (k + 1) + j + 1), (k, (s * k + j + 1) % (5 * k))))
    # the equator in 80 equal parts, then the level rings below it, each turned half a step
    eq = rows[-1]
    a0 = math.atan2(eq[0].y, eq[0].x)
    step = 2 * math.pi / 80
    off = sum(((math.atan2(p.y, p.x) - a0 - i * step + math.pi) % (2 * math.pi)) - math.pi for i, p in enumerate(eq)) / 80
    a0 += off
    rows[-1] = [Vector((math.cos(a0 + i * step), math.sin(a0 + i * step), 0)) for i in range(80)]
    low = math.asin(CZ / RO)
    for k in range(1, LOW + 1):
        e = -low * k / LOW
        rows.append([Vector((math.cos(e) * math.cos(a0 + (i + k / 2) * step), math.cos(e) * math.sin(a0 + (i + k / 2) * step), math.sin(e)))
                     for i in range(80)])
    # between two rings of 80: node i below sits between i and i + 1 above, in the band by construction
    for k in range(N, len(rows) - 1):
        A, B = rows[k], rows[k + 1]
        d0 = min((0, -1), key=lambda o: (B[0] - A[o % 80]).length + (B[0] - A[(o + 1) % 80]).length)
        for i in range(80):
            a, b = (k, (i + d0) % 80), (k, (i + d0 + 1) % 80)
            tris += [(a, (k + 1, i), b), (b, (k + 1, i), (k + 1, (i + 1) % 80))]
    nb = {}
    for t in tris:
        for p in t:
            nb.setdefault(p, set()).update(q for q in t if q != p)
    eqk = N + N // 2
    for _ in range(40):                                        # even out the member lengths; pole, equator and rings below stay
        new = {}
        for (k, i), qs in nb.items():
            if 0 < k < eqk:
                m = sum((rows[a][b] for a, b in qs), Vector()) / len(qs)
                new[(k, i)] = (rows[k][i] * 0.5 + m.normalized() * 0.5).normalized()
        for (k, i), v in new.items():
            rows[k][i] = v
    return rows, tris


def tubes(name, segs, r, sides, mat):
    """Many tubes as one smooth mesh: open prisms that meet inside the nodes."""
    V, F = [], []
    cs = [(math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)) for i in range(sides)]
    for a, b in segs:
        d = (b - a).normalized()
        u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))).normalized() * r
        w = d.cross(u).normalized() * r
        n = len(V)
        for p in (a, b):
            V += [p + u * c + w * s for c, s in cs]
        F += [(n + i, n + (i + 1) % sides, n + sides + (i + 1) % sides, n + sides + i) for i in range(sides)]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    me.update()
    o = bpy.data.objects.new(name, me)
    pf.link_obj(o)
    return o


def dome(steel, steel_in, glass):
    rows, tris = grid()
    C = Vector((0, 0, CZ))
    P = lambda q: C + rows[q[0]][q[1]] * RO
    edges, owner = {}, {}
    inner = []
    for n, t in enumerate(tris):
        c = sum((rows[a][b] for a, b in t), Vector()).normalized()
        inner.append(C + c * RI)
        for i in range(3):
            e = tuple(sorted((t[i], t[(i + 1) % 3])))
            edges[e] = 1
            owner.setdefault(e, []).append(n)
    L = [(P(a) - P(b)).length for a, b in edges]
    pf.log("dome: %d outer nodes, %d outer tubes %.2f to %.2f m, %d legs, %d inner tubes" % (
        sum(map(len, rows)), len(edges), min(L), max(L), 3 * len(tris), sum(len(v) == 2 for v in owner.values())))
    tubes("bio_dome_outer", [(P(a), P(b)) for a, b in edges], TUBE_O, 6, steel)
    tubes("bio_dome_legs", [(P(q), inner[n]) for n, t in enumerate(tris) for q in t], TUBE_I, 4, steel_in)
    tubes("bio_dome_inner", [(inner[v[0]], inner[v[1]]) for v in owner.values() if len(v) == 2], TUBE_I, 4, steel_in)
    # clear panes, one per outer triangle, a hand's breadth inside the tubes; open below 5 m (pond, doors, annexes).
    # An artistic choice: the real acrylic skin burned off in 1976
    V, F = [], []
    for t in tris:
        q = [C + (P(x) - C) * ((RO - 0.12) / RO) for x in t]
        if min(v.z for v in q) < 4.8:
            continue
        if (q[1] - q[0]).cross(q[2] - q[0]).dot(q[0] - C) < 0:
            q.reverse()
        F.append((len(V), len(V) + 1, len(V) + 2))
        V += [tuple(v) for v in q]
    me = bpy.data.meshes.new("bio_skin")
    me.from_pydata(V, [], F)
    me.materials.append(glass)
    me.update()
    pf.link_obj(bpy.data.objects.new("bio_skin", me))
    r = math.sqrt(RO ** 2 - CZ ** 2)
    return r


# ---- the museum ----------------------------------------------------------------------------------------------------
def rot(p):
    c, s = math.cos(AX), math.sin(AX)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def rect(x0, y0, x1, y1):
    return [rot(p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


CONC, GLASS, DARK, WHITE, STEEL, DECK, RED, FRAME, CREAM, GREEN, OCHRE, PALE, PIC = range(13)


def mats():
    concrete = pf.simple_mat("bio_concrete", (0.46, 0.44, 0.40), 0.8)
    glass = pf.simple_mat("bio_glass", (0.07, 0.17, 0.165), 0.06, 0.3)
    pf.viewer_facade(glass, floor=3.6, panel=2.0, sill=0.0, fin=0.06, spandrel=(0.07, 0.17, 0.165), fin_color=(0.45, 0.46, 0.46), vary=0.08,
                     lit=0.6, lit_color=(1.0, 0.86, 0.66))
    out = [concrete, glass, pf.simple_mat("bio_dark_steel", (0.10, 0.105, 0.11), 0.5, 0.4), pf.simple_mat("bio_white", (0.74, 0.74, 0.72), 0.6),
           pf.simple_mat("bio_steel_grey", (0.40, 0.41, 0.42), 0.45, 0.5), pf.simple_mat("bio_deck", (0.36, 0.38, 0.37), 0.7),
           pf.simple_mat("bio_flag_red", (0.62, 0.02, 0.025), 0.7), pf.simple_mat("bio_frame", (0.20, 0.195, 0.18), 0.6),
           pf.simple_mat("bio_cream", (0.62, 0.57, 0.48), 0.8), pf.simple_mat("bio_globe_moss", (0.10, 0.17, 0.11), 0.9),
           pf.simple_mat("bio_globe_ochre", (0.36, 0.24, 0.06), 0.9), pf.simple_mat("bio_paver_pale", (0.66, 0.62, 0.55), 0.85),
           pf.simple_mat("bio_picture", (0.10, 0.22, 0.36), 0.5)]
    pf.add_emission(glass, (1.0, 0.86, 0.66), 0.5 if pf.tod() == "night" else 0.0)
    pf.viewer_emission(glass, (1.0, 0.86, 0.66), 0.5)
    return out


def rail(bm, pts, z, close=True):
    n = len(pts)
    for i in range(n if close else n - 1):
        a, b = pts[i], pts[(i + 1) % n]
        L = math.dist(a, b)
        k = max(1, round(L / 2.0))
        for h in (0.55, 1.08):
            pf.beam(bm, (a[0], a[1], z + h), (b[0], b[1], z + h), 0.05, mat=STEEL)
        for j in range(k + 1):
            q = (a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k)
            pf.beam(bm, (q[0], q[1], z - 0.05), (q[0], q[1], z + 1.1), 0.05, mat=STEEL)


def museum(M):
    bm = bmesh.new()
    box = lambda x0, y0, x1, y1, z0, z1, m: pf.extrude(bm, rect(x0, y0, x1, y1), z0, z1, mat=m)
    # two low floors: the ground floor, then a set back storey with a band of glass, terraces on both (cc_07, cc_13)
    box(-9, -27, 11, 25, -1.0, 5.0, CREAM)
    box(11, -19, 24, 16, -1.0, 5.0, CREAM)
    box(-9.3, -27.3, 11.3, 25.2, 5.0, 5.5, CONC)
    box(11.3, -19.3, 24.3, 16.3, 5.0, 5.5, CONC)
    box(-6, -15, 11, 22, 5.5, 8.6, GLASS)
    box(11, -13, 21, 12, 5.5, 8.6, CONC)
    box(-7.2, -16.2, 22.0, 23.0, 8.6, 9.2, CONC)
    rail(bm, rect(-9.1, -27.1, 11.1, 25.0), 5.5)
    rail(bm, rect(-7.0, -16.0, 21.8, 22.8), 9.2)
    # glazed front on the entrance axis
    box(-8.2, -27.12, -1.5, -26.9, 0.0, 4.4, GLASS)
    for x in (-8.2, -6.5, -4.85, -3.2, -1.5):
        box(x - 0.07, -27.25, x + 0.07, -27.05, 0.0, 4.5, STEEL)
    box(-8.6, -29.2, -1.1, -27.0, 4.4, 4.7, STEEL)
    # the two high decks of 1967 on their round columns: the belvedere and, half a storey up, the glass hall
    Z1, Z2 = 20.5, 24.2
    box(0, -27, 18, 6, Z1 - 0.5, Z1, DECK)
    box(0.0, -27.15, 18.0, -26.9, Z1 - 0.55, Z1 + 0.12, WHITE)
    for k in range(10):                                                        # deep girders under the deck
        y = -25.8 + k * 3.45
        box(0.6, y - 0.15, 17.4, y + 0.15, Z1 - 1.9, Z1 - 0.45, DARK)
    for x in (2.2, 8.8, 15.4):
        box(x - 0.2, -26.2, x + 0.2, 5.6, Z1 - 2.2, Z1 - 0.45, DARK)
    box(-9, 6, 12, 21, Z2 - 0.5, Z2, DECK)
    for k in range(5):
        y = 7.0 + k * 3.25
        box(-8.6, y - 0.15, 11.6, y + 0.15, Z2 - 1.9, Z2 - 0.45, DARK)
    for x in (-6.4, 1.5, 9.5):
        box(x - 0.2, 6.3, x + 0.2, 20.7, Z2 - 2.2, Z2 - 0.45, DARK)
    cols = [(2.2, -23.5, Z1), (15.4, -23.5, Z1), (2.2, -12, Z1), (15.4, -12, Z1), (2.2, 0, Z1), (15.4, 0, Z1), (8.8, -18, Z1),
            (-6.4, 9, Z2), (-6.4, 18.5, Z2), (9.5, 18.5, Z2), (1.5, 18.5, Z2)]
    for x, y, z in cols:
        px, py = rot((x, y))
        vs = [(px + 0.62 * math.cos(a), py + 0.62 * math.sin(a)) for a in (2 * math.pi * i / 20 for i in range(20))]
        pf.extrude(bm, vs, 5.0, z - 1.8, mat=STEEL)
    box(-7.5, 8.2, 10.5, 19.5, Z2, Z2 + 3.7, GLASS)                            # the hall and its oversailing roof
    box(-9.6, 6.2, 11.4, 21.2, Z2 + 3.7, Z2 + 4.0, DARK)
    for k in range(11):
        x = -9.2 + k * 2.04
        box(x - 0.06, 5.2, x + 0.06, 8.3, Z2 + 3.35, Z2 + 3.72, DARK)
    rail(bm, rect(0.1, -26.9, 17.9, 5.9), Z1)
    rail(bm, rect(-8.9, 6.1, 11.9, 20.9), Z2)
    for k in range(12):                                                        # the wide stair between the decks
        box(-0.2 + 0, 1.2 + k * 0.4, 0.0 + 4.2, 1.62 + k * 0.4, Z1 + k * 0.31 - 0.02, Z1 + (k + 1) * 0.31, DARK)
    # concrete core and the glass lift tower beside it
    box(7.5, 1.8, 12.5, 8.4, 5.0, 33.0, CREAM)
    box(4.2, 2.4, 7.6, 6.6, 5.0, 32.0, GLASS)
    for x, y in ((4.2, 2.4), (7.5, 2.4), (4.2, 6.6)):
        box(x - 0.12, y - 0.12, x + 0.12, y + 0.12, 5.0, 32.2, WHITE)
    for k in range(14):
        z = 7.2 + k * 1.9
        box(4.06, 2.28, 7.55, 2.46, z, z + 0.1, WHITE)
        box(4.06, 2.28, 4.24, 6.7, z, z + 0.1, WHITE)
    box(4.0, 2.2, 12.7, 8.6, 33.0, 33.4, STEEL)
    for x, y in ((4.3, 2.5), (12.4, 2.5), (4.3, 8.3), (12.4, 8.3)):
        box(x - 0.1, y - 0.1, x + 0.1, y + 0.1, 31.5, 35.3, STEEL)
    box(4.1, 2.3, 12.6, 8.5, 35.2, 35.4, STEEL)
    # flag pole and the flag (red, white, red)
    fx, fy = rot((8.4, 5.4))
    pf.beam(bm, (fx, fy, 33.3), (fx, fy, 42.0), 0.12, mat=WHITE)
    for a, b, m in ((0.0, 0.65, RED), (0.65, 1.95, WHITE), (1.95, 2.6, RED)):
        pf.cube(bm, (fx + 0.06 + (a + b) / 2, fy, 41.1), (b - a, 0.04, 1.3), mat=m)
    pf.cube(bm, (fx + 0.06 + 1.3, fy, 41.1), (0.55, 0.06, 0.6), mat=RED)
    # the open steel stair on the east side, scissor flights between landings
    for x in (18.6, 22.0):
        for y in (-10.5, -5.5):
            box(x - 0.1, y - 0.1, x + 0.1, y + 0.1, 5.0, 24.0, STEEL)
    box(17.8, -8.6, 18.8, -7.4, Z1 - 0.25, Z1, STEEL)
    zs = [5.0 + 3.1 * i for i in range(6)]
    for i, z in enumerate(zs):
        box(18.5, -10.6, 22.1, -9.2, z + 0.4, z + 0.52, STEEL)
        box(18.5, -6.8, 22.1, -5.4, z + 1.95, z + 2.07, STEEL)
        for x in (19.3, 21.3):
            for y0, y1, z0, z1 in ((-9.3, -6.7, z + 0.45, z + 2.0), (-6.7, -9.3, z + 2.0, z + 3.5)):
                if i == 5 and y0 > y1:
                    continue
                a, b = rot((x, y0)), rot((x, y1))
                pf.beam(bm, (*a, z0), (*b, z1), 0.9, 0.14, mat=DARK)
    # the old monorail gantry over the pond side (cc_01 left, cc_07 left): deck on round columns, an open frame on it
    GZ = 13.4
    for y in (-9.0, 1.0):
        box(-27, y - 0.25, -6.9, y + 0.25, GZ - 0.8, GZ, STEEL)
    for k in range(14):
        x = -26.6 + k * 1.5
        box(x - 0.1, -10.4, x + 0.1, 2.4, GZ, GZ + 0.35, WHITE)
    for x in (-24.0, -12.0):
        for y in (-9.0, 1.0):
            px, py = rot((x, y))
            pf.extrude(bm, [(px + 0.45 * math.cos(2 * math.pi * i / 14), py + 0.45 * math.sin(2 * math.pi * i / 14)) for i in range(14)],
                       -1.0, GZ - 0.7, mat=STEEL)
    for x in (-26.5, -19.5):
        for y in (-9.5, 1.5):
            box(x - 0.15, y - 0.15, x + 0.15, y + 0.15, GZ + 0.2, GZ + 5.2, DARK)
        box(x - 0.15, -9.65, x + 0.15, 1.65, GZ + 5.0, GZ + 5.3, DARK)
    for y in (-9.5, 1.5):
        box(-26.65, y - 0.15, -19.35, y + 0.15, GZ + 5.0, GZ + 5.3, DARK)
    pf.mesh_obj("bio_museum", bm, M)


def site(M, r0):
    """What stands round the foot: annexes (mapped outlines), the pond's coping, the planted globe, the promenade."""
    bm = bmesh.new()
    n = 80
    ring = lambda r, z: [bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)]
    inpond = lambda a: 220 < a % 360 < 246                          # the dome stands in the pond there: no kerb across the water
    A, B, A0, B0 = ring(r0 - 0.5, 0.12), ring(r0 + 0.5, 0.12), ring(r0 - 0.5, -1.2), ring(r0 + 0.5, -1.2)
    for i in range(n):
        j = (i + 1) % n
        for q in ((A[i], B[i], B[j], A[j]), (B[i], B0[i], B0[j], B[j]), (A0[i], A[i], A[j], A0[j])):
            bm.faces.new(q).material_index = CONC
    for p, h in (([(-6.0, -45.3), (14.8, -47.0), (16.0, -27.5), (-4.6, -27.5)], 4.6), ([(13.7, 33.0), (14.3, 40.1), (5.8, 41.4), (4.9, 33.5)], 3.4),
                 ([(-41.9, 22.1), (-41.3, 27.4), (-23.0, 26.3), (-27.0, 13.0), (-42.4, 14.2)][::-1], 4.2),
                 ([(-19.0, 27.0), (-19.6, 38.3), (-9.5, 37.5), (-9.0, 29.0)][::-1], 3.4)):
        pf.extrude(bm, p, -1.5, h, mat=CREAM)
        c = (sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))
        pf.extrude(bm, [(c[0] + (x - c[0]) * 0.965, c[1] + (y - c[1]) * 0.965) for x, y in p], h - 0.2, h + 0.04, mat=DARK)
    pond = [(-15.7, -11.2), (-17.5, -32.9), (-20.2, -66.3), (-45.8, -64.4), (-27.3, -10.3)]
    for a, b in zip(pond, pond[1:] + pond[:1]):
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        nx, ny = d.y, -d.x
        if (a[0] + b[0]) / 2 * 1 and pf.signed_area(pond) < 0:
            nx, ny = -nx, -ny
        w = 0.9
        pf.extrude(bm, [(a[0] - d.x * w, a[1] - d.y * w), (b[0] + d.x * w, b[1] + d.y * w), (b[0] + d.x * w + nx * w, b[1] + d.y * w + ny * w),
                        (a[0] - d.x * w + nx * w, a[1] - d.y * w + ny * w)], -0.8, 0.32, mat=PALE)
    wb = bmesh.new()                                             # the pond's surface, over the map's lawn and 15 cm under the coping
    pf.fill(wb, pond, 0.17)
    pf.mesh_obj("bio_pond", wb, [pf.simple_mat("pool", (0.015, 0.05, 0.05), 0.05)])
    # the planted globe in the pond (2.7 m, read off cc_01): plates of two colours
    gx, gy, gr = -25.0, -51.0, 1.35
    s = bmesh.ops.create_icosphere(bm, subdivisions=4, radius=gr)
    for v in s["verts"]:
        v.co = Vector((gx, gy, 0.1 + gr * 0.86)) + v.co * (1.0 + 0.035 * math.sin(v.co.x * 23) * math.sin(v.co.y * 27) * math.sin(v.co.z * 25))
    for f in {f for v in s["verts"] for f in v.link_faces}:
        q = (f.calc_center_median() - Vector((gx, gy, 0.1 + gr * 0.86))).normalized()
        land = math.sin(2.3 * q.x + 1.2 + q.z) * math.cos(2.9 * q.z - q.y) + 0.45 * math.sin(5 * q.y + 3 * q.z) > 0.42
        f.material_index = OCHRE if land else GREEN
    # the promenade: pale zigzag bands in grey paving, and the exhibition frames along its east side (aerial)
    w0 = lambda y: (-16.2 + (y + 36) * 0.06, -6.5 + (y + 36) * 0.02)
    ys = [-36.5 - 3.6 * i for i in range(17)]
    for i, (ya, yb) in enumerate(zip(ys, ys[1:])):
        (xa, xb), (xc, xd) = w0(ya), w0(yb)
        p = [(xa, ya), (xb, (ya + yb) / 2 + 0.5), (xb, (ya + yb) / 2 - 0.5), (xc, yb + 0.9)] if i % 2 else [(xb, ya), (xb, ya - 1.0), (xa, yb), (xa, yb + 1.5)]
        if pf.signed_area(p) < 0:
            p = p[::-1]
        pf.extrude(bm, p, 0.0, 0.20, mat=PALE)
    for i, y in enumerate((-40.5, -45.0, -49.5, -54.0, -59.0, -66.0, -75.0, -80.5, -88.0)):
        x = -9.6 + (y + 36) * 0.03
        for dx in (-1.5, 1.5):
            pf.cube(bm, (x + dx, y, 1.5), (0.32, 0.5, 3.4), mat=FRAME)
        pf.cube(bm, (x, y, 3.35), (3.3, 0.5, 0.35), mat=FRAME)
        pf.cube(bm, (x, y, 0.5), (3.0, 0.4, 0.5), mat=FRAME)
        pf.cube(bm, (x, y, 1.95), (2.75, 0.1, 2.5), mat=(PIC, OCHRE, GREEN)[i % 3])
    o = pf.mesh_obj("bio_site", bm, M)


def build(mp):
    steel = pf.simple_mat("bio_tube", (0.80, 0.81, 0.82), 0.4, 0.1)
    steel_in = pf.simple_mat("bio_tube_inner", (0.62, 0.63, 0.64), 0.45, 0.1)
    for m, k in ((steel, 0.9), (steel_in, 0.5)):                # lit blue to violet from inside after dark (cc_02 2018, cc_06 2019)
        pf.add_emission(m, (0.22, 0.16, 1.0), k if pf.tod() == "night" else 0.0)
        pf.viewer_emission(m, (0.22, 0.16, 1.0), k)
    pf.viewer_wire(steel, TUBE_O)
    pf.viewer_wire(steel_in, TUBE_I)
    next(n for n in steel_in.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.98   # see-through for the page: far inner tubes fade
    skin = pf.simple_mat("bio_skin_glass", (0.62, 0.80, 0.86), 0.05, 0.0)
    next(n for n in skin.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.055
    r0 = dome(steel, steel_in, skin)
    M = mats()
    museum(M)
    site(M, r0)
    return {"height": H}


MEASURES = {"equator_parts": 80.0}
