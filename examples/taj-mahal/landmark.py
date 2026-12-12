"""The Taj Mahal, Agra: the mausoleum, its plinth and minarets, the mosque and the Jawab, the river terrace, the
charbagh garden with its channels and cypress rows, the great gate (Darwaza-i-Rauza) and the garden walls.

Frame: metres, +x east, +y north, +z up, origin at the pin. The complex is symmetric about one north-south axis,
AX metres east of the pin (the mausoleum's mapped centre). Facts and their sources: RESEARCH.md; proportions read
off the licensed photos: MEASURE.md.

The map's garden layer (beds, channels, trees, fountains) is drawn about 10 m east of the mausoleum's mapped parts
(the two were traced from different imagery). place.json landmark.clear_rects drops the map's own garden, walls and
stand-in buildings, and this file rebuilds them on the mausoleum's axis: the beds, channels and tree rows are the
map's own outlines and points, shifted by GDX.
"""
import bmesh, json, math, os
from mathutils import Vector
import pf_core as pf

AX, AY = -1.0, 0.5            # the complex's axis: mapped mausoleum, minarets, mosque and Jawab centre on it
GDX = AX - 9.3                # the map's garden layer sits on x = 9.3: shift it onto the axis
KEEP_OUT = []                 # landmark.clear_rects (place.json) holds the whole walled plot

# ---- heights (m above the garden), see RESEARCH.md / MEASURE.md -------------------------------------------------
# The sourced parts add up to the stated 73 m from the plinth's foot: plinth 6 + body 22.4 + drum 12 + dome 23 +
# finial 9.6 (RESEARCH.md, MEASURE.md "Check"). The body's 22.4 m is the remainder, and the photo gives 22.8 m.
TZ = 1.0                      # red sandstone terrace (chameli farsh) over the garden walks: photo estimate
PZ = TZ + 6.0                 # top of the marble plinth: "a 6-metre (20 ft) high square plinth"     [M]
S, C = 57.3, 7.6              # mausoleum: "approximately 57.3 metres ... on each of the four long sides" [M]; chamfer leg [OSM]
BZ = PZ + 22.4                # body parapet top: 28.4 m over the plinth foot                        [M] sum, photo 28.8
PT = TZ + 32.0                # pishtaq top: "33-metre (108 ft) high pishtaq" [M]; photo 31 m          [D]
DZ0, DZ1 = BZ, BZ + 12.0      # drum: "a 12-metre (39 ft) high cylindrical drum"                     [M]; photo 13 m
DR = 13.3                     # drum outer radius: dome / drum width 1.10 on cc_01                     [D]
RB = 14.6                     # dome bulge radius: 28.7 m wide on cc_01 [D]; OSM outline 29.8 m        [OSM]
DOME = 23.0                   # "the 23-metre (75 ft) high marble dome"                               [M]
FINIAL = 9.6                  # "a 9.6-metre (31 ft) high gilded finial"                              [M]
H = TZ + 73.0                 # "Height 73 m (240 ft)"                                                [M]
PL = 95.5 / 2                 # plinth: "with sides measuring 95.5 metres (313 ft)"                   [M]
MC = 43.6                     # minaret centres: 0.913 of the plinth width apart on cc_01             [D]
MH = 41.6                     # minaret, plinth top to finial: "each more than 40 metres"             [M], 41.6 [D]

# ---- materials (linear RGB) ---------------------------------------------------------------------------------------
MARBLE, SHADE, INLAY, RED, REDSH, GOLD, PATH, GRASS, WATER, CYPRESS, KERB, PAVE, RECESS, LAMP = range(14)


def mats():
    m = [pf.simple_mat("taj_marble", (0.80, 0.76, 0.69), 0.35, bump=0.05),
         pf.simple_mat("taj_marble_shade", (0.52, 0.49, 0.45), 0.5),
         pf.simple_mat("taj_inlay", (0.07, 0.065, 0.06), 0.4),
         pf.simple_mat("taj_redstone", (0.25, 0.075, 0.05), 0.85, bump=0.1),
         pf.simple_mat("taj_redstone_shade", (0.12, 0.04, 0.03), 0.9),
         pf.simple_mat("taj_gilt", (0.78, 0.56, 0.24), 0.3, 1.0),
         pf.simple_mat("taj_walk", (0.43, 0.26, 0.19), 0.9),
         pf.simple_mat("grass_taj", (0.075, 0.15, 0.045), 0.95),
         pf.simple_mat("taj_water", (0.03, 0.06, 0.065), 0.05),
         pf.simple_mat("taj_cypress", (0.025, 0.07, 0.03), 0.9),
         pf.simple_mat("taj_kerb", (0.70, 0.66, 0.60), 0.5),
         pf.simple_mat("taj_paving", (0.36, 0.21, 0.14), 0.85),
         pf.simple_mat("taj_recess", (0.30, 0.28, 0.26), 0.6),
         pf.simple_mat("taj_lamp", (0.9, 0.8, 0.6), 0.5)]
    # the ground lamps glow after dark (the page turns an emissive material on with the night)
    b = next(n for n in m[-1].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Color"].default_value = (1.0, 0.72, 0.40, 1.0)
    b.inputs["Emission Strength"].default_value = 3.0
    return m


# ---- small geometry kit -------------------------------------------------------------------------------------------
Z = Vector((0, 0, 1))


def newell(pts):
    n = Vector((0, 0, 0))
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


def poly(bm, pts, mat, want=None):
    """One face from fresh vertices; flipped to agree with `want` (a direction) when given."""
    pts = [Vector(p) for p in pts]
    if want is not None and newell(pts).dot(Vector(want)) < 0:
        pts = pts[::-1]
    try:
        bm.faces.new([bm.verts.new(p) for p in pts]).material_index = mat
    except ValueError:
        pass


def fan(bm, pts, mat, want):
    """A convex outline as a fan round its centroid."""
    c = sum((Vector(p) for p in pts), Vector()) / len(pts)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if (Vector(a) - Vector(b)).length > 1e-4:
            poly(bm, [c, a, b], mat, want)


def box(bm, x0, y0, z0, x1, y1, z1, mat):
    pf.cube(bm, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), mat=mat)


def ngon(cx, cy, r, n, rot=None):
    rot = math.pi / n if rot is None else rot
    return [(cx + r * math.cos(rot + 2 * math.pi * i / n), cy + r * math.sin(rot + 2 * math.pi * i / n)) for i in range(n)]


def lathe_at(bm, cx, cy, prof, seg, mat, top=True):
    rings = pf.lathe(bm, prof, seg=seg, mat=mat, cap_top=top, cap_bottom=False)
    for ring in rings:
        for v in ring:
            v.co.x += cx
            v.co.y += cy
    return rings


class Face:
    """A vertical wall plane: origin O (a point on the plane at the bay's centre line, z = 0), outward normal N.
    p(u, z, w): u metres along the wall (to the right seen from outside), absolute height z, w metres into the wall."""

    def __init__(self, O, N):
        self.O, self.N = Vector((O[0], O[1], 0.0)), Vector((N[0], N[1], 0.0)).normalized()
        self.U = Z.cross(self.N)

    def p(self, u, z, w=0.0):
        return self.O + self.U * u + Z * z - self.N * w


def arch_curve(a, hs, k=1.22, n=10):
    """A pointed (two-centred) Mughal arch: half span a, springing height hs. Points from (-a, hs) over the apex to
    (a, hs). k = radius / half span (1 = round)."""
    R = k * a
    th = math.acos((R - a) / R)
    left = [(R - a - R * math.cos(t), hs + R * math.sin(t)) for t in (th * i / n for i in range(n + 1))]
    right = [(-u, z) for u, z in reversed(left[:-1])]
    return left + right, hs + R * math.sin(th)


def arch_at(s, a, hs, k):
    """Point on the arch curve by parameter s in [0, 1] (left springing -> apex -> right springing)."""
    R = k * a
    th = math.acos((R - a) / R)
    if s <= 0.5:
        t = th * s / 0.5
        return (R - a - R * math.cos(t), hs + R * math.sin(t))
    t = th * (1 - (s - 0.5) / 0.5)
    return (-(R - a - R * math.cos(t)), hs + R * math.sin(t))


def bay(bm, F, x0, x1, z0, z1, a, hs, depth, wall, back, sill=0.0, k=1.22, frame=None, inner=None):
    """One wall bay from u = x0..x1, z = z0..z1 with a pointed arch opening (half span a, springing hs, centred on
    u = 0) recessed `depth` into the wall. `frame`: (material, width, margin) of a flat inlay band round the opening
    (the calligraphy frame of a pishtaq; white marble edging on red sandstone). `inner`: (scale, material) a second,
    smaller arch drawn on the back wall (the doors and grilles at the back of an iwan)."""
    zb = z0 + sill
    if sill > 0:
        poly(bm, [F.p(x0, z0), F.p(x1, z0), F.p(x1, zb), F.p(x0, zb)], wall, F.N)
    poly(bm, [F.p(x0, zb), F.p(-a, zb), F.p(-a, hs), F.p(x0, hs)], wall, F.N)          # piers
    poly(bm, [F.p(a, zb), F.p(x1, zb), F.p(x1, hs), F.p(a, hs)], wall, F.N)
    # spandrel: the outer boundary walked with its corners; each outer point joined to the arch point on its ray
    outer = []
    for i in range(4):
        outer.append((x0, hs + (z1 - hs) * i / 4))
    for i in range(8):
        outer.append((x0 + (x1 - x0) * i / 8, z1))
    for i in range(5):
        outer.append((x1, z1 - (z1 - hs) * i / 4))
    inner_pts = []
    for (ou, oz) in outer:
        ang = math.atan2(oz - hs, ou)
        lo, hi = 0.0, 1.0                                 # polar angle falls from pi to 0 along the arch
        for _ in range(30):
            mid = (lo + hi) / 2
            pu, pz = arch_at(mid, a, hs, k)
            if math.atan2(pz - hs, pu) > ang:
                lo = mid
            else:
                hi = mid
        inner_pts.append(arch_at((lo + hi) / 2, a, hs, k))
    for i in range(len(outer) - 1):
        q = [F.p(*outer[i]), F.p(*outer[i + 1]), F.p(*inner_pts[i + 1]), F.p(*inner_pts[i])]
        if (q[0] - q[1]).length + (q[2] - q[3]).length > 1e-3:
            poly(bm, q, wall, F.N)
    # the recess: jambs, the vault, the floor and the back wall
    curve, apex = arch_curve(a, hs, k)
    ring = [(-a, zb)] + curve + [(a, zb)]
    axis = lambda u, z: F.p(0.0, (zb + apex) / 2, depth / 2)
    for (u0, z0_), (u1, z1_) in zip(ring, ring[1:]):
        q = [F.p(u0, z0_), F.p(u1, z1_), F.p(u1, z1_, depth), F.p(u0, z0_, depth)]
        mid = sum(q, Vector()) / 4
        poly(bm, q, back, axis(0, 0) - mid)
    poly(bm, [F.p(-a, zb), F.p(a, zb), F.p(a, zb, depth), F.p(-a, zb, depth)], back, Z)
    fan(bm, [F.p(u, z, depth) for u, z in ring], back, F.N)
    if inner:
        sc, im = inner
        ia, ihs = a * sc, zb + (hs - zb) * sc
        c2, ap2 = arch_curve(ia, ihs, k)
        fan(bm, [F.p(u, z, depth - 0.03) for u, z in [(-ia, zb)] + c2 + [(ia, zb)]], im, F.N)
    if frame:
        fm, fw, mg = frame
        L, R_, B_, T_ = -a - mg, a + mg, zb, apex + mg
        for u0, z0_, u1, z1_ in ((L - fw, B_, L, T_ + fw), (R_, B_, R_ + fw, T_ + fw), (L, T_, R_, T_ + fw)):
            if u0 >= x0 - 1e-6 and u1 <= x1 + 1e-6 and z1_ <= z1 + 1e-6:
                poly(bm, [F.p(u0, z0_, -0.03), F.p(u1, z0_, -0.03), F.p(u1, z1_, -0.03), F.p(u0, z1_, -0.03)], fm, F.N)
    return apex


def plain(bm, F, x0, x1, z0, z1, mat):
    poly(bm, [F.p(x0, z0), F.p(x1, z0), F.p(x1, z1), F.p(x0, z1)], mat, F.N)


def two_storey(bm, F, x0, x1, z0, z1, wall, back, frame=None, depth=1.2):
    """A side bay of two stacked arched niches (the mausoleum's flanks and chamfers, the gate's wings)."""
    w = x1 - x0
    zm = z0 + (z1 - z0) * 0.5
    cu = (x0 + x1) / 2
    G = Face(F.p(cu, 0), F.N)
    a = w * 0.30
    for lo, hi in ((z0, zm), (zm, z1)):
        h = hi - lo
        bay(bm, G, x0 - cu, x1 - cu, lo, hi, a, lo + h * 0.50, depth, wall, back, sill=h * 0.04, frame=frame,
            inner=(0.55, INLAY))


def chhatri(bm, sm, cx, cy, z, r, cols_h, dome=MARBLE, base=MARBLE, n=8, drum=0.0):
    """An open domed pavilion: platform, n columns, a lintel band, a wide eave (chhajja), the dome and a gilt finial.
    bm: flat-shaded parts, sm: smooth (the dome)."""
    pf.extrude(bm, ngon(cx, cy, r * 1.08, n), z, z + 0.3 + drum, mat=base)
    zc0 = z + 0.3 + drum
    zc1 = zc0 + cols_h
    for i in range(n):
        ang = 2 * math.pi * (i + 0.5) / n + math.pi / n
        px, py = cx + r * 0.86 * math.cos(ang), cy + r * 0.86 * math.sin(ang)
        pf.extrude(bm, ngon(px, py, r * 0.085, 6), zc0, zc1, mat=base)
    # lintel band: an n-gon ring
    outer, inner = ngon(cx, cy, r, n), ngon(cx, cy, r * 0.72, n)
    zl = zc1 + cols_h * 0.22
    for i in range(n):
        j = (i + 1) % n
        (ax, ay), (bx, by) = outer[i], outer[j]
        (ix, iy), (jx, jy) = inner[i], inner[j]
        poly(bm, [(ax, ay, zc1), (bx, by, zc1), (bx, by, zl), (ax, ay, zl)], base, (ax + bx - 2 * cx, ay + by - 2 * cy, 0))
        poly(bm, [(ix, iy, zc1), (jx, jy, zc1), (jx, jy, zl), (ix, iy, zl)], SHADE, (2 * cx - ix - jx, 2 * cy - iy - jy, 0))
        poly(bm, [(ax, ay, zc1), (bx, by, zc1), (jx, jy, zc1), (ix, iy, zc1)], SHADE, (0, 0, -1))
    eave = ngon(cx, cy, r * 1.28, n)
    pf.extrude(bm, eave, zl, zl + r * 0.07, mat=base)
    zd = zl + r * 0.07
    pf.extrude(bm, ngon(cx, cy, r * 0.82, 16, 0), zd, zd + r * 0.22, mat=base)     # dome drum
    zd += r * 0.22
    onion(sm, cx, cy, zd, r * 0.84, r * 1.16, dome, seg=16)
    finial(sm, cx, cy, zd + r * 1.16, r * 0.5)


# The main dome's outline on cc_01 (MEASURE.md): widest at 0.23 of its height, 0.77 of the width at 0.66, 0.43 at
# 0.87, overhanging the drum by 1.10. (height share, radius share of the bulge)
ONION = ((0.0, 0.91), (0.05, 0.95), (0.12, 0.99), (0.23, 1.0), (0.35, 0.985), (0.5, 0.92), (0.66, 0.77), (0.78, 0.6),
         (0.87, 0.40), (0.94, 0.22), (1.0, 0.08))


def onion(bm, cx, cy, z0, r0, h, mat, seg=48, bulge=1.12):
    """A Mughal onion dome: neck radius r0 at z0, swelling to bulge*r0, closing at z0 + h (ONION outline)."""
    R = r0 * bulge
    prof = [(max(R * (q if t > 0 else r0 / R), 0.02 * r0), z0 + h * t) for t, q in ONION]
    lathe_at(bm, cx, cy, prof, seg, mat)


def finial(bm, cx, cy, z, L):
    """Gilt finial: a lotus cap, stacked bulbs and a crescent-topped spike, L metres long."""
    s, t = L / 8.6, 1.45                     # t: thicker than drawn, so it reads at diorama distance
    prof = [(0.75 * s, 0), (1.0 * s, 0.25 * s), (0.42 * s, 0.6 * s), (0.42 * s, 1.0 * s), (0.85 * s, 1.5 * s),
            (0.85 * s, 1.9 * s), (0.35 * s, 2.4 * s), (0.30 * s, 3.0 * s), (0.70 * s, 3.6 * s), (0.66 * s, 4.1 * s),
            (0.26 * s, 4.5 * s), (0.22 * s, 5.2 * s), (0.50 * s, 5.7 * s), (0.42 * s, 6.1 * s), (0.12 * s, 6.4 * s),
            (0.10 * s, 7.6 * s), (0.30 * s, 7.9 * s), (0.04 * s, 8.6 * s)]
    lathe_at(bm, cx, cy, [(r * t, z + h) for r, h in prof], 12, GOLD)
    # the crescent at the tip: a flat ring, open at the top, facing the axis (north-south)
    rc, w = 0.62 * s * t, 0.16 * s * t
    zc = z + 8.6 * s - 2 * rc                  # the ring's top is the finial's tip: the published 9.6 m includes the crescent
    n = 14
    for i in range(n):
        a0, a1 = math.radians(40 + 280 * i / n), math.radians(40 + 280 * (i + 1) / n)
        pa = [(cx + rc * math.sin(a), zc + rc - rc * math.cos(a)) for a in (a0, a1)]
        pb = [(cx + (rc - w) * math.sin(a), zc + rc - (rc - w) * math.cos(a)) for a in (a0, a1)]
        for yy, want in ((cy - 0.06, (0, -1, 0)), (cy + 0.06, (0, 1, 0))):
            poly(bm, [(pa[0][0], yy, pa[0][1]), (pa[1][0], yy, pa[1][1]), (pb[1][0], yy, pb[1][1]), (pb[0][0], yy, pb[0][1])], GOLD, want)


def guldasta(bm, sm, cx, cy, z0, z1, r, mat=MARBLE):
    """A slim corner pinnacle: octagonal shaft, a small cap and a bud."""
    pf.extrude(bm, ngon(cx, cy, r, 8), z0, z1, mat=mat)
    pf.extrude(bm, ngon(cx, cy, r * 1.35, 8), z1, z1 + r * 0.5, mat=mat)
    onion(sm, cx, cy, z1 + r * 0.5, r * 0.95, r * 2.4, mat, seg=12, bulge=1.1)
    lathe_at(sm, cx, cy, [(r * 0.25, z1 + r * 2.9), (r * 0.08, z1 + r * 4.0)], 6, GOLD)


# ---- the mausoleum ------------------------------------------------------------------------------------------------
def mausoleum(bm, sm, cx, cy):
    h = S / 2
    corners = [(h - C, -h), (h, -h + C), (h, h - C), (h - C, h), (-h + C, h), (-h, h - C), (-h, -h + C), (-h + C, -h)]
    corners = [(cx + x, cy + y) for x, y in corners]
    PW = 23.5                                     # pishtaq frame: 0.41 of the body width on cc_01   [D]
    for side, (nx, ny) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        F = Face((cx + nx * h, cy + ny * h), (nx, ny))
        half = h - C
        # central pishtaq: the great arch with its calligraphy frame, rising above the parapet
        a, hs = 7.3, PZ + 10.95                    # opening 0.625 of the frame, 1.34 times as tall as wide [D]
        apex = bay(bm, F, -PW / 2, PW / 2, PZ, PT, a, hs, 3.4, MARBLE, RECESS, frame=(INLAY, 0.85, 0.75), inner=(0.6, INLAY))
        # its back above the roof, its edges and its top
        G = Face(F.p(0, 0, 1.6), (-nx, -ny))
        plain(bm, G, -PW / 2, PW / 2, BZ, PT, MARBLE)
        for u in (-PW / 2, PW / 2):
            q = [F.p(u, BZ), F.p(u, BZ, 1.6), F.p(u, PT, 1.6), F.p(u, PT)]
            poly(bm, q, MARBLE, F.U * (1 if u > 0 else -1))
        poly(bm, [F.p(-PW / 2, PT), F.p(PW / 2, PT), F.p(PW / 2, PT, 1.6), F.p(-PW / 2, PT, 1.6)], MARBLE, Z)
        # the flanks: two stacked niches each side
        two_storey(bm, F, -half, -PW / 2, PZ, BZ, MARBLE, SHADE, frame=(INLAY, 0.18, 0.35))
        two_storey(bm, F, PW / 2, half, PZ, BZ, MARBLE, SHADE, frame=(INLAY, 0.18, 0.35))
        # pinnacles at the pishtaq's sides
        for u in (-PW / 2 - 0.45, PW / 2 + 0.45):
            p = F.p(u, 0, 0.0) + F.N * 0.45
            guldasta(bm, sm, p.x, p.y, PZ, BZ + 6.0, 0.5)       # tips about 8 m over the roof [D]
    # chamfer faces
    for i in range(4):
        (ax, ay), (bx, by) = corners[2 * i], corners[2 * i + 1]
        mx, my = (ax + bx) / 2, (ay + by) / 2
        L = math.hypot(bx - ax, by - ay)
        n = Vector((by - ay, -(bx - ax), 0)).normalized()
        if n.dot(Vector((mx - cx, my - cy, 0))) < 0:
            n = -n
        F = Face((mx, my), (n.x, n.y))
        two_storey(bm, F, -L / 2, L / 2, PZ, BZ, MARBLE, SHADE, frame=(INLAY, 0.18, 0.35))
        for u in (-L / 2, L / 2):                 # pinnacles where the chamfer meets the faces
            p = F.p(u, 0)
            guldasta(bm, sm, p.x, p.y, BZ, BZ + 3.2, 0.42)
    # roof, parapet band and an inlay line along it
    pf.fill(bm, corners, BZ, mat=MARBLE)
    octo = corners
    for (ax, ay), (bx, by) in zip(octo, octo[1:] + octo[:1]):
        n = Vector((by - ay, -(bx - ax), 0)).normalized()
        if n.dot(Vector(((ax + bx) / 2 - cx, (ay + by) / 2 - cy, 0))) < 0:
            n = -n
        o = n * 0.03
        poly(bm, [(ax + o.x, ay + o.y, BZ - 1.4), (bx + o.x, by + o.y, BZ - 1.4), (bx + o.x, by + o.y, BZ - 1.15),
                  (ax + o.x, ay + o.y, BZ - 1.15)], INLAY, n)
    # drum: a 16-sided base with blind arches, then a round collar
    seg = 16
    dr = ngon(cx, cy, DR, seg, 0)
    pf.extrude(bm, dr, DZ0, DZ1, mat=MARBLE)
    for i in range(seg):
        (ax, ay), (bx, by) = dr[i], dr[(i + 1) % seg]
        mx, my = (ax + bx) / 2, (ay + by) / 2
        n = Vector((mx - cx, my - cy, 0)).normalized()
        F = Face((mx + n.x * 0.03, my + n.y * 0.03), (n.x, n.y))
        w = math.hypot(bx - ax, by - ay)
        curve, apex = arch_curve(w * 0.28, DZ1 - 3.0, 1.2)          # a frieze of small arches at the drum's top [D]
        fan(bm, [F.p(-w * 0.28, DZ1 - 4.6)] + [F.p(u, z) for u, z in curve] + [F.p(w * 0.28, DZ1 - 4.6)], SHADE, F.N)
    for zz in (DZ0 + 1.2, DZ0 + 2.6):                               # two plain mouldings under it
        lathe_at(sm, cx, cy, [(DR + 0.12, zz), (DR + 0.12, zz + 0.35)], 64, MARBLE, top=False)
    lathe_at(sm, cx, cy, [(DR + 0.35, DZ1), (DR + 0.35, DZ1 + 0.5), (DR - 0.1, DZ1 + 0.7)], 64, MARBLE, top=False)
    # the onion dome, the lotus crown and the finial
    dz = DZ1 + 0.7
    onion(sm, cx, cy, dz, DR - 0.1, H - FINIAL - dz - 0.6, MARBLE, seg=64, bulge=RB / (DR - 0.1))
    lathe_at(sm, cx, cy, [(1.6, H - FINIAL - 1.6), (3.3, H - FINIAL - 0.9), (3.0, H - FINIAL - 0.3), (1.2, H - FINIAL)], 32, MARBLE)
    finial(sm, cx, cy, H - FINIAL, FINIAL)                         # the lotus crown, then the finial
    # the four chhatris on the roof, at the chamfers
    d = 16.0                                      # chhatri centres +/-0.28 of the body width on cc_01 [D]
    for sx in (-1, 1):
        for sy in (-1, 1):
            chhatri(bm, sm, cx + sx * d, cy + sy * d, BZ, 3.6, 3.0, drum=0.9)   # about 11 m tall [D]


def minaret(bm, sm, cx, cy):
    z = PZ
    pf.extrude(bm, ngon(cx, cy, 3.9, 8), z, z + 2.2, mat=MARBLE)                 # pedestal
    pf.extrude(bm, ngon(cx, cy, 4.1, 8), z + 2.2, z + 2.5, mat=MARBLE)
    stops = [z + 2.5, z + 0.25 * MH + 1.4, z + 0.51 * MH + 1.4, z + 0.80 * MH + 1.4]   # balconies at 0.25, 0.51, 0.80 [D]
    radii = [3.0, 2.8, 2.58, 2.37]                                                # 6 m at the foot, 0.79 under the top [D]
    rbs = [3.8, 3.5, 3.05]                                                        # balcony rings 88, 81, 68 px [D], +0.4 m so they read
    for i in range(3):
        z0, z1 = stops[i], stops[i + 1] - 1.4
        lathe_at(sm, cx, cy, [(radii[i], z0), (radii[i + 1] + 0.05, z1)], 24, MARBLE, top=False)
        for k in range(1, 3):                    # thin inlay rings on the shaft
            zz = z0 + (z1 - z0) * k / 3
            lathe_at(sm, cx, cy, [(radii[i] - (radii[i] - radii[i + 1]) * k / 3 + 0.04, zz),
                                  (radii[i] - (radii[i] - radii[i + 1]) * k / 3 + 0.04, zz + 0.18)], 24, INLAY, top=False)
        # the balcony: corbels (a flared collar), the deck and its parapet
        rb = rbs[i]
        lathe_at(sm, cx, cy, [(radii[i + 1] + 0.05, z1), (rb - 0.2, z1 + 1.1), (rb, z1 + 1.2)], 24, MARBLE, top=False)
        pf.extrude(bm, ngon(cx, cy, rb, 16, 0), z1 + 1.2, z1 + 1.45, mat=MARBLE)
        lathe_at(sm, cx, cy, [(rb - 0.05, z1 + 1.45), (rb - 0.05, z1 + 2.3)], 24, MARBLE, top=False)
        lathe_at(sm, cx, cy, [(rb - 0.2, z1 + 2.3), (rb - 0.2, z1 + 1.45)], 24, SHADE, top=False)
        if i < 2:
            lathe_at(sm, cx, cy, [(radii[i + 1], z1 + 1.45), (radii[i + 1], stops[i + 1])], 24, MARBLE, top=False)
    zt = stops[3] - 1.4 + 1.45
    chhatri(bm, sm, cx, cy, zt, 2.1, 2.4)                          # brim 5.4 m, dome 3.9 m wide [D]


def plinth(bm, cx, cy):
    """The marble plinth: a square PL each side of the centre with arched niches along each face."""
    sq = [(cx - PL, cy - PL), (cx + PL, cy - PL), (cx + PL, cy + PL), (cx - PL, cy + PL)]
    pf.extrude(bm, sq, TZ, PZ, mat=MARBLE)
    n_arch = 19
    for nx, ny in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        F = Face((cx + nx * (PL + 0.03), cy + ny * (PL + 0.03)), (nx, ny))
        step = 2 * (PL - 5.0) / n_arch
        for i in range(n_arch):
            u = -(PL - 5.0) + step * (i + 0.5)
            curve, apex = arch_curve(step * 0.32, TZ + (PZ - TZ) * 0.62, 1.2)
            fan(bm, [F.p(u - step * 0.32, TZ + 0.7)] + [F.p(u + cu, cz) for cu, cz in curve] + [F.p(u + step * 0.32, TZ + 0.7)],
                SHADE, F.N)
        poly(bm, [F.p(-PL, PZ - 0.5), F.p(PL, PZ - 0.5), F.p(PL, PZ - 0.3), F.p(-PL, PZ - 0.3)], INLAY, F.N)
    # ground lamps round the plinth's foot (night photos), every 6 m, 1.2 m out on the terrace
    for nx, ny in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        for k in range(-7, 8):
            u = k * 6.0
            x, y = cx + nx * (PL + 1.2) + ny * u, cy + ny * (PL + 1.2) + nx * u
            box(bm, x - 0.2, y - 0.2, TZ, x + 0.2, y + 0.2, TZ + 0.5, LAMP)
    # a low marble parapet round the plinth's edge (cc_01), cut where the minaret pedestals stand at the corners
    pt, ph, e = 0.4, 0.75, MC - 4.4                  # e: the run stops short of the pedestals (radius 4.1 at MC)
    for sx in (-1, 1):
        box(bm, cx - e, cy + sx * PL - (pt if sx > 0 else 0), PZ, cx + e, cy + sx * PL + (0 if sx > 0 else pt), PZ + ph, MARBLE)
        box(bm, cx + sx * PL - (pt if sx > 0 else 0), cy - e, PZ, cx + sx * PL + (0 if sx > 0 else pt), cy + e, PZ + ph, MARBLE)


# ---- mosque and Jawab ---------------------------------------------------------------------------------------------
def mosque(bm, sm, cx, cy, face):
    """Red sandstone hall of prayer (west, face = +1: its front looks east to the mausoleum) or its mirror, the Jawab
    (east, face = -1). Front: a central pishtaq with two arched bays each side, white marble edging; three marble
    domes on drums; octagonal towers with chhatris at the four corners."""
    D, L, HZ = 23.0, 56.0, TZ + 15.2
    x_front = cx + face * D / 2
    x_back = cx - face * D / 2
    # body: the back and the two ends plain, the front made of bays
    for (ax, ay), (bx, by) in (((x_back, cy - L / 2), (x_back, cy + L / 2)), ((x_back, cy + L / 2), (x_front, cy + L / 2)),
                               ((x_front, cy - L / 2), (x_back, cy - L / 2))):
        n = Vector((by - ay, -(bx - ax), 0)).normalized()
        if n.dot(Vector(((ax + bx) / 2 - cx, (ay + by) / 2 - cy, 0))) < 0:
            n = -n
        poly(bm, [(ax, ay, TZ), (bx, by, TZ), (bx, by, HZ), (ax, ay, HZ)], RED, n)
        poly(bm, [(ax + n.x * 0.03, ay + n.y * 0.03, HZ - 1.1), (bx + n.x * 0.03, by + n.y * 0.03, HZ - 1.1),
                  (bx + n.x * 0.03, by + n.y * 0.03, HZ - 0.8), (ax + n.x * 0.03, ay + n.y * 0.03, HZ - 0.8)], KERB, n)
    F = Face((x_front, cy), (face, 0))
    PW = 17.0
    PTm = HZ + 5.0
    bay(bm, F, -PW / 2, PW / 2, TZ, PTm, 4.3, TZ + 9.6, 3.0, RED, REDSH, frame=(KERB, 0.4, 0.6), inner=(0.55, REDSH))
    G = Face(F.p(0, 0, 1.4), (-face, 0))
    plain(bm, G, -PW / 2, PW / 2, HZ, PTm, RED)
    for u in (-PW / 2, PW / 2):
        poly(bm, [F.p(u, HZ), F.p(u, HZ, 1.4), F.p(u, PTm, 1.4), F.p(u, PTm)], RED, F.U * (1 if u > 0 else -1))
    poly(bm, [F.p(-PW / 2, PTm), F.p(PW / 2, PTm), F.p(PW / 2, PTm, 1.4), F.p(-PW / 2, PTm, 1.4)], KERB, Z)
    # each wing: one tall ground arch and a small blind niche over it (3 ground arches in the front view) [D]
    for sgn in (-1, 1):
        u0, u1 = sgn * PW / 2, sgn * (L / 2 - 2.6)
        uc = (u0 + u1) / 2
        lo, hi = sorted((u0 - uc, u1 - uc))
        G = Face(F.p(uc, 0), (face, 0))
        zm = TZ + (HZ - TZ) * 0.68
        bay(bm, G, lo, hi, TZ, zm, (hi - lo) * 0.3, TZ + 5.8, 1.8, RED, REDSH, frame=(KERB, 0.25, 0.35), inner=(0.5, REDSH))
        bay(bm, G, lo, hi, zm, HZ, (hi - lo) * 0.12, zm + 1.6, 0.4, RED, REDSH, sill=0.6, frame=(KERB, 0.15, 0.2))
        e0, e1 = sorted((sgn * (L / 2 - 2.6), sgn * L / 2))
        plain(bm, F, e0, e1, TZ, HZ, RED)                                # the end strip in front of the corner tower
        p = F.p(sgn * (PW / 2 + 0.4), 0, 0) + F.N * 0.4                  # red pinnacles at the pishtaq's edges [D]
        guldasta(bm, sm, p.x, p.y, TZ, PTm + 2.2, 0.38, mat=RED)
    pf.fill(bm, [(x_back, cy - L / 2), (x_front, cy - L / 2), (x_front, cy + L / 2), (x_back, cy + L / 2)], HZ, mat=RED)
    # domes
    for dy, r, hd in ((0.0, 6.4, 12.0), (-17.0, 4.2, 8.0), (17.0, 4.2, 8.0)):
        lathe_at(sm, cx, cy + dy, [(r, HZ), (r, HZ + 2.6), (r + 0.3, HZ + 2.9), (r - 0.1, HZ + 3.1)], 32, MARBLE)
        onion(sm, cx, cy + dy, HZ + 3.1, r - 0.1, hd, MARBLE, seg=40, bulge=1.1)
        finial(sm, cx, cy + dy, HZ + 3.1 + hd, r * 0.55)
    # corner towers
    for sy in (-1, 1):
        for sx in (-1, 1):
            front = sx == face
            tx, ty = cx + sx * (D / 2 - 2.4), cy + sy * (L / 2 - 2.4)
            r = 2.4 if front else 1.6                    # a large pavilion at each front end, a smaller one behind [D]
            pf.extrude(bm, ngon(tx, ty, r * 1.05, 8), HZ - 0.02, HZ + 1.2, mat=RED)
            chhatri(bm, sm, tx, ty, HZ + 1.2, r, r * 1.05)


# ---- the gate, walls, towers and pavilions --------------------------------------------------------------------------
def gate(bm, sm, cx, cy):
    """Darwaza-i-Rauza: red sandstone with white marble edging, a great pishtaq on its north and south faces, two
    storeys of niches either side, octagonal corner towers with chhatris and a row of small chhatris along the top."""
    W, Dp, HZ = 41.0, 31.0, 21.0
    h, dd = W / 2, Dp / 2
    PW, PTg = 17.5, HZ + 4.0
    for ny in (-1, 1):
        F = Face((cx, cy + ny * dd), (0, ny))
        bay(bm, F, -PW / 2, PW / 2, 0, PTg, 4.6, 10.8, 3.2, RED, REDSH, frame=(KERB, 0.5, 0.8), inner=(0.62, REDSH))
        G = Face(F.p(0, 0, 1.4), (0, -ny))
        plain(bm, G, -PW / 2, PW / 2, HZ, PTg, RED)
        for u in (-PW / 2, PW / 2):
            poly(bm, [F.p(u, HZ), F.p(u, HZ, 1.4), F.p(u, PTg, 1.4), F.p(u, PTg)], RED, F.U * (1 if u > 0 else -1))
        poly(bm, [F.p(-PW / 2, PTg), F.p(PW / 2, PTg), F.p(PW / 2, PTg, 1.4), F.p(-PW / 2, PTg, 1.4)], KERB, Z)
        two_storey(bm, F, -h + 3.0, -PW / 2, 0, HZ, RED, REDSH, frame=(KERB, 0.2, 0.3))
        two_storey(bm, F, PW / 2, h - 3.0, 0, HZ, RED, REDSH, frame=(KERB, 0.2, 0.3))
        plain(bm, F, -h, -h + 3.0, 0, HZ, RED)
        plain(bm, F, h - 3.0, h, 0, HZ, RED)
        for i in range(11):                         # eleven chhatris along the top of each face
            u = -PW / 2 + 0.8 + (PW - 1.6) * i / 10
            p = F.p(u, 0, 0.7)
            chhatri(bm, sm, p.x, p.y, PTg, 0.62, 0.9, n=6)
    for nx in (-1, 1):
        F = Face((cx + nx * h, cy), (nx, 0))
        two_storey(bm, F, -dd, dd, 0, HZ, RED, REDSH, frame=(KERB, 0.2, 0.3))
    pf.fill(bm, [(cx - h, cy - dd), (cx + h, cy - dd), (cx + h, cy + dd), (cx - h, cy + dd)], HZ, mat=RED)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tx, ty = cx + sx * h, cy + sy * dd
            pf.extrude(bm, ngon(tx, ty, 2.3, 8), 0, HZ + 4.6, mat=RED)
            for zz in (6.0, 12.5, HZ - 0.5):                # marble bands: open sleeves round the shaft
                pf.extrude(bm, ngon(tx, ty, 2.36, 8), zz, zz + 0.35, mat=KERB, cap=False)
            chhatri(bm, sm, tx, ty, HZ + 4.6, 2.2, 2.4)


def wall_run(bm, pts, z0, z1, t, mat=RED, merlon=2.4, trim=(0.0, 0.0)):
    """A crenellated sandstone wall along a straight run: a solid band t thick with merlons on top. trim: metres cut
    off the start and the end, so the wall stops at the face of the tower it meets instead of running into it."""
    (ax, ay), (bx, by) = pts
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    ax, ay, bx, by = ax + ux * trim[0], ay + uy * trim[0], bx - ux * trim[1], by - uy * trim[1]
    for (ax, ay), (bx, by) in (((ax, ay), (bx, by)),):
        L = math.hypot(bx - ax, by - ay)
        nx, ny = -uy * t / 2, ux * t / 2
        pf.extrude(bm, [(ax - nx, ay - ny), (bx - nx, by - ny), (bx + nx, by + ny), (ax + nx, ay + ny)], z0, z1, mat=mat)
        n = int(L / merlon)
        for i in range(n):
            f = (i + 0.5) / n
            mx, my = ax + (bx - ax) * f, ay + (by - ay) * f
            pf.cube(bm, (mx, my, z1 + 0.45), (merlon * 0.5, t * 0.9, 0.9), rotz=math.atan2(uy, ux), mat=mat)


def tower(bm, sm, cx, cy, z0, h, r):
    """An octagonal corner tower of the enclosure with a chhatri on top."""
    pf.extrude(bm, ngon(cx, cy, r, 8), z0, z0 + h, mat=RED)
    for zz in (z0 + h * 0.45, z0 + h - 0.6):
        pf.extrude(bm, ngon(cx, cy, r + 0.06, 8), zz, zz + 0.4, mat=KERB, cap=False)
    chhatri(bm, sm, cx, cy, z0 + h, r * 0.62, r * 0.6)


def pavilion(bm, sm, cx, cy, face):
    """The side pavilions half way along the garden walls (mapped as Jal Mahal / Naubat Khana)."""
    D, L, HZ = 13.0, 22.0, 9.5
    G0 = 0.30                                      # stands on the garden walk
    xf = cx + face * D / 2
    xb = cx - face * D / 2
    for (ax, ay), (bx, by) in (((xb, cy - L / 2), (xb, cy + L / 2)), ((xb, cy + L / 2), (xf, cy + L / 2)),
                               ((xf, cy - L / 2), (xb, cy - L / 2))):            # back and ends: plain walls, the front is bays
        n = Vector((by - ay, -(bx - ax), 0)).normalized()
        if n.dot(Vector(((ax + bx) / 2 - cx, (ay + by) / 2 - cy, 0))) < 0:
            n = -n
        poly(bm, [(ax, ay, G0), (bx, by, G0), (bx, by, HZ), (ax, ay, HZ)], RED, n)
    pf.fill(bm, [(cx - D / 2, cy - L / 2), (cx + D / 2, cy - L / 2), (cx + D / 2, cy + L / 2), (cx - D / 2, cy + L / 2)], HZ, mat=RED)
    F = Face((xf, cy), (face, 0))
    for k in range(3):
        uc = -L / 2 + L * (k + 0.5) / 3
        G = Face(F.p(uc, 0), (face, 0))
        bay(bm, G, -L / 6, L / 6, G0, HZ, L / 6 * 0.55, 5.0, 0.8, RED, REDSH, frame=(KERB, 0.18, 0.25))
    for sy in (-1, 1):
        chhatri(bm, sm, cx, cy + sy * (L / 2 - 3.2), HZ, 2.2, 2.2)


# ---- forecourt (jilaukhana) ------------------------------------------------------------------------------------------
def forecourt(bm, sm, osm, rect):
    """The forecourt south of the gate from the map's own outlines (not shifted: they sit on the axis): the red
    sandstone ranges round it as arcades, its East, West and South gates, the octagonal corner buildings, its lawns
    and trees. "with E, W, S gates" [M]."""
    x0, y0, x1, y1 = rect
    inr = lambda x, y: x0 < x < x1 and y0 < y < y1
    mid = lambda p: (sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))
    pf.fill(bm, [(AX - 150, y0 + 8), (AX + 150, y0 + 8), (AX + 150, y1), (AX - 150, y1)], 0.25, mat=PATH)
    for a in osm["areas"]:
        if a["k"] in ("park", "grass") and len(a["p"]) >= 3 and inr(*mid(a["p"])):
            pf.fill(bm, inset(a["p"], 0.5), 0.32, mat=GRASS)
    trees = [(x, y, 0.32, 1.0, 0, (x * 0.37) % 6.283) for x, y in osm["trees"] if inr(x, y)]
    nb = 0
    for b in osm["buildings"]:
        p = [tuple(q) for q in b["p"]]
        if len(p) < 3 or not inr(*mid(p)):
            continue
        if p[0] == p[-1]:
            p = p[:-1]
        if pf.signed_area(p) < 0:
            p = p[::-1]
        cx, cy = mid(p)
        nm = b.get("name") or ""
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        if len(p) == 8 and abs((max(xs) - min(xs)) - (max(ys) - min(ys))) < 3:           # octagonal corner buildings
            r = (max(xs) - min(xs)) / 2
            pf.extrude(bm, ngon(cx, cy, r, 8), 0, 9.0, mat=RED)
            pf.extrude(bm, ngon(cx, cy, r + 0.06, 8), 8.0, 8.4, mat=KERB, cap=False)
            lathe_at(sm, cx, cy, [(r * 0.55, 9.0), (r * 0.55, 10.2)], 24, RED)
            onion(sm, cx, cy, 10.2, r * 0.55, r * 0.75, MARBLE, seg=24, bulge=1.08)
            finial(sm, cx, cy, 10.2 + r * 0.75, r * 0.3)
        else:
            hz = 13.0 if "Gate" in nm else 7.5
            pf.extrude(bm, p, 0, hz, mat=RED)
            for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):      # arcades: an arched niche every 4 m along each side
                L = math.hypot(bx - ax, by - ay)
                if L < 4.5:
                    continue
                n = Vector((by - ay, -(bx - ax), 0)).normalized()     # outward for a counter-clockwise outline
                poly(bm, [(ax + n.x * 0.03, ay + n.y * 0.03, hz - 1.0), (bx + n.x * 0.03, by + n.y * 0.03, hz - 1.0),
                          (bx + n.x * 0.03, by + n.y * 0.03, hz - 0.7), (ax + n.x * 0.03, ay + n.y * 0.03, hz - 0.7)], KERB, n)
                k = int(L / 4.0)
                F = Face(((ax + bx) / 2 + n.x * 0.03, (ay + by) / 2 + n.y * 0.03), (n.x, n.y))
                for i in range(k):
                    u = -L / 2 + L * (i + 0.5) / k
                    w = L / k * 0.3
                    curve, apex = arch_curve(w, (hz - 1.8) * 0.62, 1.2)
                    fan(bm, [F.p(u - w, 0.4)] + [F.p(u + cu, cz) for cu, cz in curve] + [F.p(u + w, 0.4)], REDSH, F.N)
            if "Gate" in nm:
                for q in (p[0], p[len(p) // 2]):
                    chhatri(bm, sm, q[0] + (cx - q[0]) * 0.25, q[1] + (cy - q[1]) * 0.25, hz, 1.6, 1.7)
        nb += 1
    pf.log("taj forecourt: %d buildings, %d trees" % (nb, len(trees)))
    return trees


# ---- garden --------------------------------------------------------------------------------------------------------
def garden(bm, sm, osm, x0, x1, y0, y1):
    """The charbagh from the map's own beds, channels and trees (shifted onto the axis): red sandstone walks,
    sunken lawns, channels with marble kerbs, the raised central tank, cypress rows along the channels."""
    pf.fill(bm, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.30, mat=PATH)
    inr = lambda x, y: x0 < x < x1 and y0 < y < y1
    mid = lambda p: (sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))
    sh = lambda p: [(x + GDX, y) for x, y in p]
    nl = nw = 0
    beds = []
    for a in osm["areas"]:
        p = sh(a["p"])
        if a["k"] in ("park", "grass") and inr(*mid(p)) and len(p) >= 3:
            pf.fill(bm, inset(p, 0.6), 0.36, mat=GRASS)
            nl += 1
            beds.append(p)
    tank = None
    for w in osm["water"]:
        p = sh(w["p"])
        if len(p) >= 3 and inr(*mid(p)):
            xs, ys = [q[0] for q in p], [q[1] for q in p]
            if w["k"] == "water" and max(xs) - min(xs) > 20:
                tank = (min(xs), min(ys), max(xs), max(ys))
                continue
            if w["k"] == "pond" and max(xs) - min(xs) < 15 and max(ys) - min(ys) < 15:
                continue                                  # the small basin inside the tank: drawn with the tank
            b = (min(xs), min(ys), max(xs), max(ys))
            box(bm, b[0] - 0.7, b[1] - 0.7, 0.30, b[2] + 0.7, b[3] + 0.7, 0.52, KERB)
            pf.fill(bm, [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])], 0.56, mat=WATER)
            nw += 1
    if tank:
        tx0, ty0, tx1, ty1 = tank
        cx, cy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
        r = (tx1 - tx0 + ty1 - ty0) / 4
        box(bm, cx - r - 2.2, cy - r - 2.2, 0.30, cx + r + 2.2, cy + r + 2.2, 1.45, KERB)
        pf.fill(bm, [(cx - r, cy - r), (cx + r, cy - r), (cx + r, cy + r), (cx - r, cy + r)], 1.5, mat=WATER)
        box(bm, cx - 3.2, cy - 3.2, 1.3, cx + 3.2, cy + 3.2, 1.75, KERB)            # the central fountain basin
    pf.log("taj garden: %d beds, %d channels, tank %s" % (nl, nw, "yes" if tank else "no"))
    nj = 0
    for q in osm.get("points", []):
        if q.get("k") != "fountain":
            continue
        x, y = q["x"] + GDX, q["y"]
        if inr(x, y):
            z = 1.75 if tank and abs(x - (tank[0] + tank[2]) / 2) < 4 and abs(y - (tank[1] + tank[3]) / 2) < 4 else 0.56
            pf.jet(None, x, y, z, 2.6 if z < 1 else 4.0, nj * 0.37)
            nj += 1
    pf.log("taj garden: %d fountain jets" % nj)
    # ground lamps along the central walk, both sides of the channel, every 12 m
    for y in range(int(y0 + 20), int(y1 - 4), 12):
        if abs(y + 204.0) > 14:
            for sx in (-1, 1):
                box(bm, AX + sx * 7.6 - 0.18, y - 0.18, 0.30, AX + sx * 7.6 + 0.18, y + 0.18, 0.75, LAMP)
    # trees: the map's own, shifted. Near the two channels they are the cypress rows; elsewhere broad trees
    extra, nc = [], 0
    for x, y in osm["trees"]:
        x += GDX
        if not inr(x, y):
            continue
        if abs(x - AX) < 12 or abs(y + 204.0) < 12:
            cypress(sm, x, y, 0.36, 9.5 + 1.5 * math.sin(x * 7.1 + y * 3.3))
            nc += 1
        else:
            extra.append((x, y, 0.36, 0.9 + 0.2 * math.sin(x + y), 0 if int(x * 13 + y) % 3 else 1, (x * 0.37) % 6.283))
    # the outer beds, against the east and west walls, are full of broad trees; the beds by the axis are open lawn
    # (cc_73, Architguptaaviatorflight, CC BY-SA 4.0, 2019 aerial). Not mapped one by one: a jittered 8 m grid.
    nb = 0
    for p in beds:
        bx, by = mid(p)
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        if abs(bx - AX) < 75 or max(xs) - min(xs) < 30 or max(ys) - min(ys) < 30:
            continue
        step = 8.0
        gx = int((max(xs) - min(xs) - 6) / step)
        gy = int((max(ys) - min(ys) - 6) / step)
        for i in range(gx + 1):
            for j in range(gy + 1):
                h = math.sin(i * 12.9898 + j * 78.233 + bx * 0.37 + by * 0.11) * 43758.5453
                f = h - math.floor(h)
                x = min(xs) + 3 + i * step + (f - 0.5) * 4.0
                y = min(ys) + 3 + j * step + ((f * 7.3) % 1 - 0.5) * 4.0
                if f < 0.12 or not pf_inside(p, x, y):
                    continue
                extra.append((x, y, 0.36, 0.85 + 0.45 * ((f * 3.7) % 1), 0 if f < 0.6 else 1, f * 6.283))
                nb += 1
    pf.log("taj garden: %d cypresses, %d other trees (%d in the outer beds)" % (nc, len(extra), nb))
    return extra


def pf_inside(p, x, y):
    c = False
    for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def inset(p, d):
    cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
    out = []
    for x, y in p:
        L = math.hypot(x - cx, y - cy) or 1.0
        out.append((x - (x - cx) / L * d, y - (y - cy) / L * d))
    return out


def cypress(sm, x, y, z, h):
    """A clipped Italian cypress: a slim faceted column with a rounded tip (cc_01: tall, narrow, dense)."""
    r = h * 0.072
    prof = [(r * 0.45, z), (r * 0.85, z + h * 0.06), (r, z + h * 0.2), (r * 0.96, z + h * 0.5), (r * 0.8, z + h * 0.74),
            (r * 0.48, z + h * 0.9), (r * 0.12, z + h * 0.99), (0.02, z + h)]
    lathe_at(sm, x, y, prof, 7, CYPRESS)


# ---- the whole complex ---------------------------------------------------------------------------------------------
RZ = -8.5                      # foot of the river wall: the bank at -7.7 m (map/clean_terrain.py), 0.8 m buried


def build(mp):
    osm = json.load(open(os.path.join(pf.PROJECT, "map", "osm.json")))
    bm, sm = bmesh.new(), bmesh.new()
    cx, cy = AX, AY
    # the river terrace (chameli farsh): from the garden's north edge to the river wall
    ty0, ty1 = cy - 53.5, cy + 52.0
    tx0, tx1 = cx - 151.6, cx + 151.6              # out to the outer face of the side walls (1.6 m thick on x = 150.8)
    a0, a1 = 6.2, 7.0                              # notched round the corner towers (radius 6.0 and 6.8)
    xa, xb = cx - 150.8, cx + 150.8
    pf.extrude(bm, [(xa + a0, ty0), (xb - a0, ty0), (xb - a0, ty0 + a0), (tx1, ty0 + a0), (tx1, ty1 - a1), (xb - a1, ty1 - a1),
                    (xb - a1, ty1), (xa + a1, ty1), (xa + a1, ty1 - a1), (tx0, ty1 - a1), (tx0, ty0 + a0), (xa + a0, ty0 + a0)],
               RZ, TZ - 0.02, mat=RED)
    pf.fill(bm, [(xa + a0, ty0), (xb - a0, ty0), (xb - a0, ty0 + a0), (tx1, ty0 + a0), (tx1, ty1 - a1), (xb - a1, ty1 - a1),
                 (xb - a1, ty1), (xa + a1, ty1), (xa + a1, ty1 - a1), (tx0, ty1 - a1), (tx0, ty0 + a0), (xa + a0, ty0 + a0)],
            TZ, mat=PAVE)
    # the river face: a row of blind arches in the sandstone (cc_07, the view from the river)
    F = Face((cx, ty1 + 0.03), (0, 1))
    n_r = 29
    step = 2 * (150.8 - a1 - 3.0) / n_r
    for i in range(n_r):
        u = -(150.8 - a1 - 3.0) + step * (i + 0.5)
        curve, apex = arch_curve(step * 0.30, RZ + 6.0, 1.2)
        fan(bm, [F.p(u - step * 0.30, RZ + 1.5)] + [F.p(u + cu, cz) for cu, cz in curve] + [F.p(u + step * 0.30, RZ + 1.5)], REDSH, F.N)
    plinth(bm, cx, cy)
    mausoleum(bm, sm, cx, cy)
    for sx in (-1, 1):
        for sy in (-1, 1):
            minaret(bm, sm, cx + sx * MC, cy + sy * MC)
    for sx in (-1, 1):                              # the square tanks on the terrace in front of the mosque and the Jawab [OSM], [D] cc_07
        tx = cx + sx * 78.5
        box(bm, tx - 5.6, cy - 6.3, TZ, tx + 5.6, cy + 6.3, TZ + 0.45, KERB)
        pf.fill(bm, [(tx - 4.5, cy - 5.2), (tx + 4.5, cy - 5.2), (tx + 4.5, cy + 5.2), (tx - 4.5, cy + 5.2)], TZ + 0.5, mat=WATER)
    mosque(bm, sm, cx - 138.6, cy, +1)
    mosque(bm, sm, cx + 138.6, cy, -1)
    # garden, gate, walls
    gy1, gy0 = ty0, cy - 352.5                     # the charbagh: 300 m from the terrace to the gate
    extra = garden(bm, sm, osm, cx - 150.0, cx + 150.0, gy0, gy1)
    gate(bm, sm, cx, cy - 368.0)
    extra += forecourt(bm, sm, osm, (-170.0, -520.0, 170.0, -386.0))
    WT, WH = 1.6, 7.2
    RS, RR = 6.0, 6.8                               # tower radii: garden corners, river corners
    for sx in (-1, 1):
        x = cx + sx * 150.8
        wall_run(bm, [(x, gy0 - 0.8), (x, ty0)], 0, WH, WT, trim=(RS - 0.15, RS - 0.15))         # along the garden
        wall_run(bm, [(x, ty0), (x, ty1)], TZ, WH, WT, trim=(RS - 0.15, RR - 0.15))              # along the terrace
        wall_run(bm, [(x, gy0 - 0.8), (cx + sx * 20.5, gy0 - 0.8)], 0, WH, WT, trim=(RS - 0.15, 2.3 + 0.8))  # to the gate
    wall_run(bm, [(tx0, ty1 - 0.6), (tx1, ty1 - 0.6)], TZ, TZ + 1.1, 1.2, merlon=3.0, trim=(RR + 0.8, RR + 0.8))  # river parapet
    for sx in (-1, 1):
        tower(bm, sm, cx + sx * 150.8, ty1, RZ, 17.0 - RZ, 6.8)      # river corners, from the river bank
        tower(bm, sm, cx + sx * 150.8, ty0, 0, 13.0, 6.0)            # terrace / garden corners
        tower(bm, sm, cx + sx * 150.8, gy0 - 0.8, 0, 13.0, 6.0)      # garden / forecourt corners
        pavilion(bm, sm, cx + sx * (150.8 - WT / 2 - 6.5), cy - 204.5, -sx)   # its back against the wall
    M = mats()
    pf.mesh_obj("taj_mahal", bm, M, smooth=False)
    domes = pf.mesh_obj("taj_domes", sm, M, smooth=True)
    mp.extra_trees = extra
    # "Height 73 m" is from the foot of the plinth, which stands at z = TZ on the terrace
    top = max((domes.matrix_world @ v.co).z for v in domes.data.vertices)
    return {"height": H, "measures": {"height_above_plinth": top - TZ}}
