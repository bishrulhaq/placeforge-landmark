"""St Peter's Basilica and St Peter's Square, after refs/cc_01 (the front), cc_41 (the dome), cc_43 (the straight wings),
cc_23 (the roofs) and cc_11 (2025). The basilica is built in its own axes: +u along the nave towards the square (a little
north of east), +v north, origin under the dome. The colonnade columns, the fountains and the obelisk stand where the map
has them. The landmark's own meshes are all named sp_*; paving and street furniture are pv_*."""
import bmesh, bpy, json, math, os, random, sys
from mathutils import Vector as V, Matrix
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

HERE = os.path.dirname(os.path.abspath(__file__))
O = (-184.6, -7.1)                      # under the dome (the mapped dome part)
TH = math.radians(1.73)                 # the axis, dome to obelisk, north of due east
BEAR = -math.degrees(TH)
F = 3.5                                 # the basilica floor above the square
H = 136.57
MEASURES = {}      # filled in from the built faces
KEEP_OUT = [(O[0], O[1], 60.0), (-110, -7, 55.0), (137.6, 2.2, 55.0)]
rnd = random.Random(5)

TRAV, TRAV2, COL, LEAD, RIB, TILE, TERR, DARK, WIN, STAT, GOLD, OCHRE, WHITE, BRONZE, GRAN, BASE, BLUE, IRON, WATER, LANT, LEADB, SALMON, OCHRE2, BRICKS = range(24)


def mats():
    def m(n, h, rough=0.7, metal=0.0, glow=None, k=1.0):
        c = tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4))
        return mat(n, c, rough, metal, glow, k)
    return [m("sp_trav", "cfb791", 0.75), m("sp_travlight", "e2d4b6", 0.75), m("sp_column", "d9c49c", 0.7), m("sp_leadroof", "a7b0b8", 0.5, 0.25), m("sp_ribstone", "d2d0c8", 0.6),
            m("sp_rooftile", "ad7d58", 0.85), m("sp_terrace", "b9997a", 0.9), m("sp_dark", "3a342d", 0.9), m("sp_window", "3d4750", 0.25, 0.3, (1.0, 0.72, 0.4), 0.12),
            m("sp_statue", "c4bdab", 0.8), m("sp_gilt", "c9a24a", 0.35, 0.9, (1.0, 0.8, 0.4), 0.4), m("sp_ochre", "c9945a", 0.85), m("sp_dial", "ece8de", 0.5, 0.0, (1.0, 0.95, 0.8), 0.55),
            m("sp_bronze", "3f4a3e", 0.5, 0.7), m("sp_granite", "8d675a", 0.55), m("sp_plinth", "c4bbac", 0.8), m("sp_dialblue", "2c3f6e", 0.5), m("sp_iron", "33332f", 0.6, 0.6),
            m("sp_water", "6e98a0", 0.08), m("sp_lamp", "f2e6c4", 0.4, 0.0, (1.0, 0.82, 0.5), 2.2), m("sp_leadbrown", "8f8a83", 0.55, 0.2),
            m("nb_salmon", "c58258", 0.85), m("nb_ochre", "cf9660", 0.85), m("nb_brick", "a9714f", 0.9)]


# ------------------------------------------------------------------ small shapes
def quad(bm, pts, m, smooth=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = m, smooth


def ubox(bm, u0, u1, v0, v1, z0, z1, m=TRAV):
    box(bm, u0, min(v0, v1), u1, max(v0, v1), z0, z1, m)


def statue(bm, p, h=5.65, face=0.0, prop=0, m=STAT):
    """A plain standing figure: robe, shoulders, head; now and then a raised arm, a staff or a cross."""
    x, y, z = p
    k = h / 5.65
    c, s = math.cos(face), math.sin(face)
    P = lambda a, b, dz: V((x + (a * c - b * s) * k, y + (a * s + b * c) * k, z + dz * k))      # a forward, b sideways
    sway = rnd.uniform(-0.15, 0.15)
    rings = []
    for dz, ra, rb, off in ((0.0, 0.62, 0.90, 0), (1.5, 0.52, 0.72, sway), (2.7, 0.50, 0.68, sway * 1.5), (3.9, 0.52, 0.86, sway), (4.45, 0.34, 0.55, 0), (4.65, 0.17, 0.2, 0)):
        rings.append([P(ra * math.cos(math.tau * i / 8), off + rb * math.sin(math.tau * i / 8), dz) for i in range(8)])
    loft(bm, rings, m, True)
    loft(bm, [[P(rr * math.cos(math.tau * i / 8), rr * math.sin(math.tau * i / 8), dz) for i in range(8)] for dz, rr in ((4.6, 0.2), (4.85, 0.42), (5.25, 0.46), (5.55, 0.34), (5.65, 0.08))], m, True)
    side = rnd.choice((-1, 1))
    prism(bm, P(0.15, 0.75 * side, 3.8), P(0.65, 0.95 * side, 2.9), 0.2 * k, n=5, mat=m)
    prism(bm, P(0.65, 0.95 * side, 2.9), P(1.05, 0.55 * side, 3.4 + rnd.random()), 0.16 * k, n=5, mat=m)
    prism(bm, P(0.1, -0.75 * side, 3.85), P(0.45, -1.05 * side, 2.5), 0.24 * k, 0.17 * k, n=5, mat=m)
    for a0, b0, a1, b1, r in ((0.35, 0.75 * side, 0.62, -0.55 * side, 0.2), (0.2, -0.8 * side, 0.5, -0.35 * side, 0.26)):      # folds of the cloak
        prism(bm, P(a0, b0, 3.9), P(a1, b1, 1.7), r * k, 0.08 * k, n=5, mat=m)
    prism(bm, P(-0.35, 0, 4.3), P(-0.75, 0.25 * side, 0.4), 0.45 * k, 0.75 * k, n=6, mat=m)
    if prop == 1:                                                                     # a staff
        prism(bm, P(0.5, -0.9 * side, 0.0), P(0.5, -0.9 * side, 6.1), 0.07 * k, n=5, mat=BRONZE)
    if prop == 2:                                                                     # the cross
        prism(bm, P(0.5, 0.95, 0.0), P(0.5, 0.95, 7.2), 0.14 * k, n=5, mat=BRONZE)
        prism(bm, P(0.5, 0.15, 5.9), P(0.5, 1.75, 5.9), 0.14 * k, n=5, mat=BRONZE)


def column(bm, x, y, z0, z1, r, n=12, m=COL, cap=None, corinth=False):
    """Plinth, torus, tapering shaft, capital."""
    ch = cap if cap else r * 0.9
    box(bm, x - r * 1.35, y - r * 1.35, x + r * 1.35, y + r * 1.35, z0, z0 + r * 0.45, m)
    lathe(bm, [(r * 1.22, z0 + r * 0.45), (r * 1.25, z0 + r * 0.7), (r * 1.03, z0 + r * 0.9), (r, z0 + (z1 - z0) * 0.35), (r * 0.86, z1 - ch)], x, y, n, m)
    if corinth:                                                                       # bell with two rows of leaves
        prof = [(0.86, 0), (1.06, 0.14), (0.94, 0.2), (1.12, 0.42), (0.98, 0.5), (1.2, 0.72), (1.08, 0.78), (1.5, 0.93)]
        lathe(bm, [(r * a, z1 - ch + ch * b) for a, b in prof], x, y, n, m, False)
        box(bm, x - r * 1.45, y - r * 1.45, x + r * 1.45, y + r * 1.45, z1 - ch * 0.07, z1, m)
    else:
        lathe(bm, [(r * 0.86, z1 - ch), (r * 0.98, z1 - ch * 0.62), (r * 0.9, z1 - ch * 0.55), (r * 1.18, z1 - ch * 0.3)], x, y, n, m, False)
        box(bm, x - r * 1.25, y - r * 1.25, x + r * 1.25, y + r * 1.25, z1 - ch * 0.3, z1, m)


def balustrade(bm, a, b, z, h=1.2, m=TRAV2, step=0.75, ped=9.0):
    """A run of stone balusters from a to b (plan points) with a rail and a pedestal every ped metres."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    L = (b - a).length
    if L < 0.3:
        return
    t = (b - a) / L
    Z = lambda p, dz: V((p.x, p.y, z + dz))
    pf.beam(bm, Z(a, 0.1), Z(b, 0.1), 0.5, 0.2, mat=m)
    pf.beam(bm, Z(a, h - 0.1), Z(b, h - 0.1), 0.45, 0.22, mat=m)
    for i in range(int(L / step)):
        p = a + t * (i + 0.5) * step
        prism(bm, Z(p, 0.15), Z(p, h * 0.42), 0.13, 0.2, 4, m, False)
        prism(bm, Z(p, h * 0.42), Z(p, h - 0.2), 0.2, 0.09, 4, m, False)
    for i in range(int(L / ped) + 1):
        p = a + t * min(L, i * L / max(1, int(L / ped)))
        box(bm, p.x - 0.35, p.y - 0.35, p.x + 0.35, p.y + 0.35, z, z + h + 0.05, m)


def words(bm, text, size, origin, right, up, m=DARK, width=None, out=None):
    """Lettering as real faces: centred on origin, reading along `right`."""
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y, cu.resolution_u = text, size, "CENTER", "CENTER", 2
    ob = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    r, u, o = V(right).normalized(), V(up).normalized(), V(origin)
    xs = [v.co.x for v in me.vertices] or [0]
    k = width / (max(xs) - min(xs)) if width else 1.0
    nv = [bm.verts.new(o + r * v.co.x * k + u * v.co.y) for v in me.vertices]
    for p in me.polygons:
        try:
            f = bm.faces.new([nv[i] for i in p.vertices])
            f.material_index = m
        except ValueError:
            pass
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    bpy.data.curves.remove(cu)


def pediment(bm, uf, vc, half, z, rise, d=0.7, m=TRAV2, curved=False):
    """A triangular or curved hood on a front that faces +u."""
    if curved:
        pts = [(vc + half * (i / 5 - 1), z + rise * math.sin(math.pi * i / 10)) for i in range(11)]
    else:
        pts = [(vc - half, z), (vc, z + rise), (vc + half, z)]
    for (v0, z0), (v1, z1) in zip(pts, pts[1:]):
        pf.beam(bm, V((uf + d / 2, v0, z0)), V((uf + d / 2, v1, z1)), d, 0.35, mat=m)
    loft(bm, [[V((u, v, zz)) for v, zz in pts] for u in (uf - 0.05, uf + d * 0.45)], TRAV)
    ubox(bm, uf - 0.05, uf + d, vc - half - 0.25, vc + half + 0.25, z - 0.3, z + 0.1, m)


# ------------------------------------------------------------------ the facade (Maderno): front face at u = UF
UF = 135.0
Z = lambda rel: F + rel


def wall_column(bm, v0, v1, z0, z1, holes, uf=UF, depth=1.6, back=True):
    """A strip of front wall with real openings: holes = [(z0, z1, width, arched)] centred in the strip."""
    vc = (v0 + v1) / 2
    z = z0
    for a, b, w, arched in sorted(holes):
        ubox(bm, uf - depth, uf, v0, v1, z, a)
        ubox(bm, uf - depth, uf, v0, vc - w / 2, a, b)
        ubox(bm, uf - depth, uf, vc + w / 2, v1, a, b)
        if arched:
            r, sp = w / 2, b - w / 2
            arc = [(vc + r * math.cos(math.pi * i / 12), sp + r * math.sin(math.pi * i / 12)) for i in range(13)]
            for (p, q), (s, t) in zip(arc, arc[1:]):                                   # spandrels and the soffit
                quad(bm, [(uf, p, q), (uf, p, b), (uf, s, b), (uf, s, t)], TRAV)
                quad(bm, [(uf, p, q), (uf, s, t), (uf - depth, s, t), (uf - depth, p, q)], TRAV2)
                pf.beam(bm, V((uf + 0.12, p, q)), V((uf + 0.12, s, t)), 0.35, 0.45, mat=TRAV2)
        z = b
    ubox(bm, uf - depth, uf, v0, v1, z, z1)


def window(bm, vc, z0, w, h, uf=UF, arched=False, hood=0, sill=False, balcony=0.0):
    """Glass with glazing bars set back in its opening, a moulded surround, a hood and a balcony."""
    u = uf - 0.9
    pts = [(vc - w / 2, z0), (vc + w / 2, z0)]
    pts += [(vc + w / 2 * math.cos(math.pi * i / 10), z0 + h - w / 2 + w / 2 * math.sin(math.pi * i / 10)) for i in range(11)] if arched else [(vc + w / 2, z0 + h), (vc - w / 2, z0 + h)]
    quad(bm, [(u, v, z) for v, z in pts], WIN)
    for k in range(1, 4):
        ubox(bm, u, u + 0.08, vc - w / 2 + w * k / 4 - 0.05, vc - w / 2 + w * k / 4 + 0.05, z0, z0 + h - (w / 3 if arched else 0), TRAV2)
    for k in range(1, int(h / 1.1)):
        ubox(bm, u, u + 0.08, vc - w / 2, vc + w / 2, z0 + k * 1.1, z0 + k * 1.1 + 0.08, TRAV2)
    for s in (-1, 1):
        ubox(bm, uf, uf + 0.3, vc + s * w / 2, vc + s * (w / 2 + 0.4), z0, z0 + h - (w / 2 if arched else 0), TRAV2)
    top = z0 + h + (0.5 if arched else 0.35)
    if not arched:
        ubox(bm, uf, uf + 0.3, vc - w / 2 - 0.4, vc + w / 2 + 0.4, z0 + h, top, TRAV2)
    if hood:
        pediment(bm, uf, vc, w / 2 + 0.8, top + 0.25, 1.1 if hood == 2 else 1.3, 0.8, curved=hood == 2)
    if sill:
        ubox(bm, uf, uf + 0.5, vc - w / 2 - 0.5, vc + w / 2 + 0.5, z0 - 0.4, z0, TRAV2)
    if balcony:
        b = w / 2 + balcony
        ubox(bm, uf, uf + 1.4, vc - b, vc + b, z0 - 2.0, z0 - 1.4, TRAV2)
        for s in (-1, 0, 1):
            ubox(bm, uf, uf + 0.9, vc + s * (b - 0.6) - 0.3, vc + s * (b - 0.6) + 0.3, z0 - 3.2, z0 - 2.0, TRAV2)
        balustrade(bm, (uf + 1.2, vc - b + 0.2), (uf + 1.2, vc + b - 0.2), z0 - 1.4, 1.4, step=0.55, ped=2 * b)


def niche(bm, vc, z0, w, h, uf=UF, hood=1):
    """A blind niche: a half-round recess drawn with a shaded back and its frame."""
    n = 8
    for i in range(n):
        a, b = math.pi * i / n, math.pi * (i + 1) / n
        p = lambda t: (uf + 0.06, vc + w / 2 * math.cos(t), z0 + h - w / 2 + w / 2 * math.sin(t))
        quad(bm, [(uf + 0.06, vc, z0 + h - w / 2), p(a), p(b)], TERR)
        pf.beam(bm, V(p(a)), V(p(b)), 0.3, 0.3, mat=TRAV2)
    quad(bm, [(uf + 0.06, vc - w / 2, z0), (uf + 0.06, vc + w / 2, z0), (uf + 0.06, vc + w / 2, z0 + h - w / 2), (uf + 0.06, vc - w / 2, z0 + h - w / 2)], TERR)
    for s in (-1, 1):
        ubox(bm, uf, uf + 0.5, vc + s * (w / 2 + 0.15), vc + s * (w / 2 + 0.55), z0 - 0.2, z0 + h + 0.3, COL)
    ubox(bm, uf, uf + 0.6, vc - w / 2 - 0.7, vc + w / 2 + 0.7, z0 - 0.6, z0 - 0.2, TRAV2)
    pediment(bm, uf, vc, w / 2 + 0.8, z0 + h + 0.7, 1.1, 0.8, curved=hood == 2)


def facade(bm, cols):
    ENT, CORN, ATT = Z(27.5), Z(34.3), Z(45.5)
    ubox(bm, 118, 131.4, -55, 55, 0, Z(44.5), DARK)                                   # the inner wall of the porch, in shadow
    # openings, strip by strip: (centre v, half width of the strip, holes)
    strips = []
    for s in (-1, 1):
        strips.append((s * 48.6, 5.0, [(Z(0), Z(14.6), 7.2, True), (Z(15.6), Z(25.0), 3.4, True), (Z(36.5), Z(42.4), 4.2, False)]))      # end arch, window, bell
        strips.append((s * 34.0, 3.6, [(Z(34.0 + 3.0), Z(40.4), 3.2, False)]))         # niches bay
        strips.append((s * 22.4, 3.6, [(Z(0), Z(10.0), 4.6, False), (Z(12.4), Z(14.8), 3.4, False), (Z(18.8), Z(26.0), 3.8, True), (Z(36.5), Z(40.4), 4.6, False)]))
        strips.append((s * 9.25, 2.4, [(Z(0), Z(8.6), 3.8, True), (Z(12.6), Z(14.8), 2.8, False), (Z(18.8), Z(24.6), 2.8, True), (Z(36.6), Z(40.2), 3.0, False)]))
    strips.append((0.0, 3.4, [(Z(0), Z(10.4), 5.0, False), (Z(19.0), Z(26.3), 4.0, True)]))
    strips.sort()
    edge = -57.9
    for vc, hw, holes in strips:
        if vc - hw > edge:
            ubox(bm, UF - 1.6, UF, edge, vc - hw, Z(0), ATT)
        wall_column(bm, vc - hw, vc + hw, Z(0), ATT, holes)
        edge = vc + hw
    ubox(bm, UF - 1.6, UF, edge, 57.9, Z(0), ATT)
    for s in (-1, 1):
        ubox(bm, 118, UF - 1.6, s * 55.0, s * 57.9, 0, ATT)                            # the ends of the front
        ubox(bm, 118, UF, s * 55.0, s * 57.9, Z(44.5), ATT)
    ubox(bm, 118, UF - 1.5, -55, 55, Z(44.5), Z(45.4), TERR)                           # its flat roof
    for s in (-1, 1):
        # the end arches are open passages: dark jambs, a deep vault
        for v in (s * 44.7, s * 52.5):
            column(bm, UF + 0.3, v, Z(0), Z(10.9), 0.55, 10, TRAV2)
        ubox(bm, 131.5, 131.8, s * 44.8, s * 52.4, Z(0), Z(15.0), DARK)
        window(bm, s * 48.6, Z(15.6), 3.4, 9.4, arched=True, hood=2, sill=True)
        for k in (-1, 1):
            column(bm, UF + 0.45, s * 48.6 + k * 2.9, Z(15.6), Z(23.6), 0.42, 8)
        # niches between the giant pilasters
        niche(bm, s * 34.0, Z(18.5), 2.9, 7.2, hood=2)
        niche(bm, s * 34.0, Z(4.2), 3.0, 7.0, hood=2)
        ubox(bm, UF, UF + 0.25, s * 31.6, s * 36.4, Z(13.4), Z(16.4), TRAV2)
        window(bm, s * 22.4, Z(12.4), 3.4, 2.4)
        window(bm, s * 22.4, Z(18.8), 3.8, 7.2, arched=True, hood=2, balcony=1.5)
        window(bm, s * 9.25, Z(12.6), 2.8, 2.2, sill=True)
        window(bm, s * 9.25, Z(18.8), 2.8, 5.8, arched=True, hood=1, sill=True)
        for k in (-1, 1):                                                              # the small columns beside the doors
            column(bm, UF + 0.35, s * 22.4 + k * 3.0, Z(0), Z(10.0), 0.6, 12, STAT)
        ubox(bm, UF, UF + 1.2, s * 18.8, s * 26.0, Z(10.0), Z(11.0), TRAV2)
        ubox(bm, UF - 0.9, UF - 0.8, s * 20.1, s * 24.7, Z(0), Z(5.4), IRON)          # the bronze gates
        ubox(bm, UF - 0.9, UF - 0.8, s * 7.35, s * 11.15, Z(0), Z(4.6), IRON)
        ubox(bm, UF - 0.2, UF + 0.5, s * 7.2, s * 11.3, Z(9.5), Z(11.2), TRAV2)              # carved panels over the arched doors
    for k in (-1, 1):
        column(bm, UF + 0.35, k * 3.3, Z(0), Z(10.4), 0.6, 12, STAT)
        column(bm, UF + 0.5, k * 2.9, Z(19.0), Z(24.6), 0.4, 8)
    ubox(bm, UF, UF + 1.2, -4.2, 4.2, Z(10.4), Z(11.4), TRAV2)
    ubox(bm, UF - 0.9, UF - 0.8, -2.5, 2.5, Z(0), Z(5.8), IRON)
    window(bm, 0.0, Z(19.0), 4.0, 7.3, arched=True, hood=2, balcony=1.8)                # the central loggia
    ubox(bm, UF, UF + 0.3, -3.6, 3.6, Z(13.2), Z(16.4), STAT)                           # the relief of the keys
    for k in (-1.8, 0.0, 1.9):
        statue(bm, (UF + 0.25, k, Z(13.3)), 2.6, 0.0)
    # giant order: eight half columns and the flat pilasters
    for v in (-27.9, -17.1, -13.1, -5.5, 5.5, 13.1, 17.1, 27.9):
        column(cols, UF + 0.55, v, Z(0), Z(27.48), 1.385, 24, COL, 3.0, True)
    for v, w in ((-56.2, 3.0), (-40.6, 3.8), (40.6, 3.8), (56.2, 3.0)):
        ubox(bm, UF, UF + 0.7, v - w / 2, v + w / 2, Z(0), Z(24.7), COL)
        ubox(bm, UF, UF + 1.0, v - w / 2 - 0.4, v + w / 2 + 0.4, Z(0), Z(1.6), TRAV2)
        for i, (a, b) in enumerate(((0.0, 0.7), (0.15, 1.5), (0.35, 2.3))):
            ubox(bm, UF, UF + 0.8 + i * 0.18, v - w / 2 - a, v + w / 2 + a, Z(24.7 + i * 0.93), Z(24.7 + (i + 1) * 0.93), TRAV2)
    # entablature: architrave, the frieze with the inscription, the deep cornice with its teeth; forward over the middle
    for v0, v1, d in ((-57.9, -44, 0.9), (-44, -31, 1.1), (-31, -15.9, 1.7), (-15.9, 15.9, 2.3), (15.9, 31, 1.7), (31, 44, 1.1), (44, 57.9, 0.9)):
        ubox(bm, UF - 0.2, UF + d, v0, v1, ENT, ENT + 1.5)
        ubox(bm, UF - 0.2, UF + d + 0.2, v0, v1, ENT + 1.5, ENT + 1.9, TRAV2)
        ubox(bm, UF - 0.2, UF + d - 0.1, v0, v1, ENT + 1.9, Z(32.4))
        ubox(bm, UF - 0.2, UF + d + 0.5, v0, v1, Z(32.4), Z(33.1), TRAV2)
        ubox(bm, UF - 0.2, UF + d + 1.3, v0, v1, Z(33.5), CORN, TRAV2)
        for i in range(int((v1 - v0) / 1.0)):
            ubox(bm, UF + d, UF + d + 0.95, v0 + i + 0.25, v0 + i + 0.75, Z(33.1), Z(33.5), TRAV2)
    right, up = (0, 1, 0), (0, 0, 1)
    for text, v0, v1, d in (("IN HONOREM", -41.5, -31.3, 1.1), ("PRINCIPIS APOST", -30.4, -16.8, 1.7), ("PAVLVS V BVRGHESIVS ROMANVS", -14.9, 14.9, 2.3),
                            ("PONT MAX AN MDCXII", 16.9, 30.4, 1.7), ("PONT VII", 31.8, 39.5, 1.1)):
        words(bm, text, 1.75, (UF + d - 0.06, (v0 + v1) / 2, Z(30.9)), right, up, DARK, v1 - v0)
    # pediment over the four middle columns, with the papal arms
    base, apex, half = CORN, Z(41.8), 15.8
    loft(bm, [[V((u, -half, base)), V((u, half, base)), V((u, 0, apex))] for u in (UF - 0.2, UF + 1.9)], TRAV)
    for s in (-1, 1):
        pf.beam(bm, V((UF + 2.5, s * (half + 0.4), base + 0.1)), V((UF + 2.5, 0, apex + 0.35)), 1.7, 0.75, mat=TRAV2)
    lathe(bm, [(1.4, Z(36.0)), (1.8, Z(37.0)), (1.2, Z(38.4)), (0.7, Z(39.2)), (0.25, Z(39.7))], UF + 1.7, 0.0, 10, STAT)
    for s in (-1, 1):
        prism(bm, (UF + 2.2, s * 2.6, Z(35.6)), (UF + 2.2, -s * 2.0, Z(39.4)), 0.25, n=6, mat=STAT)
        lathe(bm, [(0.1, Z(35.2)), (0.6, Z(35.7)), (0.1, Z(36.2))], UF + 2.2, s * 2.9, 8, STAT)
        prism(bm, (UF + 2.0, s * 0.9, Z(35.6)), (UF + 2.0, s * 3.9, Z(35.3)), 0.4, 0.12, n=6, mat=STAT)
    ring = [(2.0 * math.sin(math.tau * i / 16), Z(36.9) + 1.7 * math.cos(math.tau * i / 16)) for i in range(16)]
    loft(bm, [[V((u, a, z)) for a, z in ring] for u in (UF + 1.8, UF + 2.35)], STAT)
    # the attic: pilasters over the columns with carved heads, small windows with their frames
    for v in (-56.2, -44.0, -40.0, -28.0, -17.1, -13.1, -5.5, 5.5, 13.1, 17.1, 28.0, 40.0, 44.0, 56.2):
        ubox(bm, UF, UF + 0.5, v - 1.15, v + 1.15, CORN, Z(44.4), TRAV2)
        ubox(bm, UF + 0.5, UF + 1.0, v - 0.75, v + 0.75, Z(41.6), Z(43.8), STAT)
        ubox(bm, UF + 0.5, UF + 0.9, v - 0.25, v + 0.25, Z(40.4), Z(41.6), STAT)
    for v, w, z0, z1, hood in ((-48.6, 4.2, 36.5, 42.4, 0), (48.6, 4.2, 36.5, 42.4, 0), (-34, 3.2, 37, 40.4, 0), (34, 3.2, 37, 40.4, 0), (-22.4, 4.6, 36.5, 40.4, 2),
                               (22.4, 4.6, 36.5, 40.4, 2), (-9.25, 3.0, 36.6, 40.2, 0), (9.25, 3.0, 36.6, 40.2, 0)):
        for s in (-1, 1):
            ubox(bm, UF, UF + 0.35, v + s * w / 2, v + s * (w / 2 + 0.45), Z(z0 - 0.4), Z(z1 + 0.4), TRAV2)
        for a, b in ((z0 - 0.5, z0), (z1, z1 + 0.5)):
            ubox(bm, UF, UF + 0.35, v - w / 2 - 0.45, v + w / 2 + 0.45, Z(a), Z(b), TRAV2)
        if abs(v) < 45:
            ubox(bm, UF - 0.9, UF - 0.85, v - w / 2, v + w / 2, Z(z0), Z(z1), STAT if w > 3 else WIN)
        if hood:
            pediment(bm, UF, v, w / 2 + 1.0, Z(z1 + 1.3), 1.5, 0.7)
            lathe(bm, [(0.9, Z(z1 + 1.5)), (0.9, Z(z1 + 2.2))], UF + 0.2, v, 10, TRAV2)
    for s in (-1, 1):                                                                    # bells: one real one on the south (left), a frame on the north
        if s < 0:
            lathe(bm, [(1.35, Z(37.5)), (1.05, Z(38.0)), (0.75, Z(39.8)), (0.2, Z(40.5))], UF - 0.7, s * 48.6, 12, BRONZE)
        for k in (-1.2, 0.0, 1.2):
            ubox(bm, UF - 1.3, UF - 1.1, s * 48.6 + k - 0.1, s * 48.6 + k + 0.1, Z(36.5), Z(42.4), IRON)
        ubox(bm, UF - 1.3, UF - 1.1, s * 48.6 - 2.1, s * 48.6 + 2.1, Z(40.6), Z(40.9), IRON)
        ubox(bm, UF - 1.5, UF - 1.4, s * 46.5, s * 50.7, Z(36.5), Z(42.4), DARK)
    ubox(bm, UF - 0.2, UF + 0.9, -57.9, 57.9, Z(44.4), Z(45.0), TRAV2)
    ubox(bm, UF - 0.2, UF + 1.3, -57.9, 57.9, Z(45.0), ATT, TRAV2)
    balustrade(bm, (UF + 0.5, -43.6), (UF + 0.5, 43.6), ATT, 1.2, step=0.6, ped=11.0)
    for s in (-1, 1):
        balustrade(bm, (UF + 0.5, s * 53.6), (UF + 0.5, s * 57.6), ATT, 1.2, step=0.6, ped=4.0)
    # thirteen statues: Christ with the cross in the middle, John the Baptist and eleven apostles
    for i, v in enumerate((-56.7, -40.0, -28.0, -16.8, -12.8, -5.6, 0.0, 5.6, 12.5, 17.2, 27.5, 40.0, 56.5)):
        ubox(bm, UF - 0.3, UF + 1.1, v - 1.0, v + 1.0, ATT, ATT + 1.35, TRAV2)
        statue(bm, (UF + 0.4, v, ATT + 1.35), 6.0 if v == 0 else 5.65, 0.0, 2 if v == 0 else (1 if i % 3 == 1 else 0))


def clocks(bm, M):
    """Valadier's two clocks. South (left, seen from the square) keeps ordinary time with two hands; the north one has a
    single hand for Italian hours, counted from dusk."""
    zc = Z(48.6)
    u0 = UF + 0.4
    hands = []
    for side, v in (("south", -48.4), ("north", 48.4)):
        ubox(bm, u0 - 0.9, u0, v - 4.4, v + 4.4, Z(45.5), Z(46.5), TRAV2)
        ring = lambda r, u: [(u, v + r * math.sin(math.tau * i / 40), zc + r * math.cos(math.tau * i / 40)) for i in range(40)]
        for r, u, m, uo in ((2.75, u0 + 0.35, TRAV2, u0 - 0.7), (2.25, u0 + 0.42, WHITE, u0 + 0.3), (1.25, u0 + 0.46, BLUE, u0 + 0.4), (0.8, u0 + 0.5, GOLD, u0 + 0.45)):
            loft(bm, [[V(p) for p in ring(r, uo)], [V(p) for p in ring(r, u)]], m)
        for p, q in zip(ring(2.95, u0 + 0.2), ring(2.95, u0 + 0.2)[1:] + ring(2.95, u0 + 0.2)[:1]):
            pf.beam(bm, V(p), V(q), 0.35, 0.4, mat=TRAV2)
        for k, n in enumerate("XII I II III IV V VI VII VIII IX X XI".split()):
            a = math.tau * k / 12
            up = V((0, math.sin(a), math.cos(a)))
            right = V((0, math.cos(a), -math.sin(a)))
            words(bm, n, 0.68, V((u0 + 0.47, v, zc)) + up * 1.75, right, up, BLUE)
        # the tiara with crossed keys, and the two angels leaning on the dial
        lathe(bm, [(0.45, Z(51.5)), (0.95, Z(52.0)), (0.72, Z(52.15)), (0.9, Z(52.8)), (0.62, Z(52.95)), (0.76, Z(53.55)), (0.45, Z(53.75)), (0.2, Z(54.3)), (0.06, Z(54.5))], u0 - 0.2, v, 12, STAT)
        pf.beam(bm, V((u0 - 0.2, v, Z(54.4))), V((u0 - 0.2, v, Z(55.2))), 0.12, mat=GOLD)
        pf.beam(bm, V((u0 - 0.2, v - 0.25, Z(54.95))), V((u0 - 0.2, v + 0.25, Z(54.95))), 0.12, mat=GOLD)
        for s in (-1, 1):
            prism(bm, (u0, v + s * 2.4, Z(51.2)), (u0, v - s * 1.5, Z(53.2)), 0.22, n=6, mat=STAT)
            lathe(bm, [(0.1, Z(52.9)), (0.55, Z(53.3)), (0.1, Z(53.8))], u0, v - s * 1.7, 8, STAT)
            # angel: seated figure leaning to the dial, robe, head, reaching arm and a raised wing
            base = V((u0 - 0.1, v + s * 5.0, Z(46.5)))
            chest = V((u0, v + s * 3.7, Z(49.0)))
            loft(bm, [[base + V((0.6 * math.cos(math.tau * i / 8), 1.35 * math.sin(math.tau * i / 8), 0)) for i in range(8)],
                      [V((u0, v + s * 4.5, Z(47.7))) + V((0.65 * math.cos(math.tau * i / 8), 0.75 * math.sin(math.tau * i / 8), 0)) for i in range(8)],
                      [chest + V((0.4 * math.cos(math.tau * i / 8), 0.55 * math.sin(math.tau * i / 8), 0)) for i in range(8)],
                      [chest + V((0.18 * math.cos(math.tau * i / 8), 0.18 * math.sin(math.tau * i / 8), 0.55)) for i in range(8)]], STAT, True)
            lathe(bm, [(0.14, chest.z + 0.5), (0.4, chest.z + 0.8), (0.4, chest.z + 1.15), (0.08, chest.z + 1.4)], u0, chest.y - s * 0.2, 8, STAT)
            prism(bm, chest, V((u0 + 0.2, v + s * 2.7, Z(48.4))), 0.24, 0.14, n=6, mat=STAT, cap=True)
            prism(bm, V((u0 + 0.1, v + s * 4.6, Z(47.4))), V((u0 + 0.5, v + s * 2.9, Z(46.4))), 0.45, 0.25, n=6, mat=STAT, cap=True)
            wing_ = [(3.9, 49.3), (4.7, 51.4), (5.9, 52.2), (5.6, 51.2), (6.1, 50.6), (5.4, 50.2), (5.8, 49.4), (4.6, 48.6)]
            loft(bm, [[V((u, v + s * a, Z(z))) for a, z in wing_] for u in (u0 - 0.6, u0 - 0.35)], STAT)
        prism(bm, (u0 + 0.4, v, zc), (u0 + 0.62, v, zc), 0.16, n=8, mat=GOLD, cap=True)
        hands.append((side, v))
    # the hands, modelled pointing at 12
    a = TH
    world = lambda u, v, z: (O[0] + u * math.cos(a) - v * math.sin(a), O[1] + u * math.sin(a) + v * math.cos(a), z)
    normal = (math.cos(a), math.sin(a), 0.0)
    for side, v in hands:
        def hand(name, length, width, u, turn=0.0, tail=0.35):
            hb = bmesh.new()
            d = V((0, math.sin(turn), math.cos(turn)))
            c = V((u, v, zc))
            pf.beam(hb, c - d * tail, c + d * length, width, 0.07, mat=0)
            lathe(hb, [(0.02, 0), (0.001, 0.001)], 0, 0, 3, 0)
            bm_ = bmesh.new()
            pf.beam(bm_, c - d * tail, c + d * length, width, 0.07, mat=0)
            tip = c + d * length
            side_ = V((0, math.cos(turn), -math.sin(turn)))
            quad(bm_, [tip + side_ * width * 1.4, tip + d * 0.35, tip - side_ * width * 1.4], 0)
            hb.free()
            return done("sp_hand_%s_%s" % (side, name), bm_, [M[IRON]], BEAR, O)
        if side == "south":
            h = hand("hour", 1.25, 0.24, u0 + 0.62)
            mi = hand("minute", 1.95, 0.15, u0 + 0.72)
            pf.clock(h, mi, world(u0 + 0.6, v, zc), normal)
        else:
            # The north dial shows Italian hours, counted from dusk, with one hand. The page cannot follow that, and a hand
            # turning at a made up offset would be a guess: it stays where refs/cc_01 shows it.
            hand("italian", 1.95, 0.2, u0 + 0.66, math.pi, 1.5)


# ------------------------------------------------------------------ the body of the church
def outline(osm):
    """The mapped 46 m outline, in the church's own axes."""
    best = None
    for b in osm["buildings"]:
        if b.get("h") == 46.0 and len(b["p"]) > 60:
            best = b["p"]
    c, s = math.cos(TH), math.sin(TH)
    pts = [((x - O[0]) * c + (y - O[1]) * s, -(x - O[0]) * s + (y - O[1]) * c) for x, y in best]
    if pts[0] == pts[-1]:
        pts = pts[:-1]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    pts = pts if area > 0 else pts[::-1]
    return [(min(u, 119.0), v) for u, v in pts]


def body(bm, pts):
    TOP = Z(45.5)
    ring = lambda z, off=0.0: [V((u, v, z)) for u, v in pts]
    loft(bm, [ring(-0.5), ring(TOP - 1.2)], TRAV, False, False)
    quad(bm, ring(TOP - 1.2), TERR)
    n = len(pts)
    walk, acc = [], 4.0
    for i in range(n):
        a, b = V((*pts[i], 0)), V((*pts[(i + 1) % n], 0))
        L = (b - a).length
        if L < 0.05:
            continue
        t = (b - a) / L
        nor = V((t.y, -t.x, 0))
        front = (a.x + b.x) / 2 > 116
        if not front:
            for z0, z1, d, m in ((Z(27.5), Z(30.2), 0.7, TRAV2), (Z(30.2), Z(32.4), 0.4, TRAV), (Z(32.4), Z(34.3), 1.5, TRAV2), (TOP - 1.2, TOP, 0.9, TRAV2), (Z(0), Z(2.4), 0.8, TRAV2)):
                c = (a + b) / 2 + nor * (d / 2 - 0.15)
                pf.beam(bm, V((0, 0, (z0 + z1) / 2)) + c - t * (L / 2 + d * 0.4), V((0, 0, (z0 + z1) / 2)) + c + t * (L / 2 + d * 0.4), d, z1 - z0, mat=m)
        while acc < L:
            if not front:
                walk.append((a + t * acc, t, nor, min(acc, L - acc)))
            acc += 5.6
        acc -= L
    def face(p, t, nor, w, z0, h, d, m, arched=False):
        pts_ = [(-w / 2, 0), (w / 2, 0)]
        pts_ += [(w / 2 * math.cos(math.pi * i / 8), h - w / 2 + w / 2 * math.sin(math.pi * i / 8)) for i in range(9)] if arched else [(w / 2, h), (-w / 2, h)]
        quad(bm, [p + t * x + nor * d + V((0, 0, z0 + z)) for x, z in pts_], m)
    for i, (p, t, nor, room) in enumerate(walk):
        if i % 2 == 0:                                                                  # a giant pilaster with its capital
            def pil(w, d, z0, z1, m):
                pf.beam(bm, p + nor * (d / 2 - 0.1) + V((0, 0, z0)), p + nor * (d / 2 - 0.1) + V((0, 0, z1)), w if abs(nor.y) > abs(nor.x) else d, d if abs(nor.y) > abs(nor.x) else w, mat=m)
            pil(2.6, 0.8, Z(2.4), Z(24.8), COL)
            pil(3.0, 1.1, Z(24.8), Z(26.0), TRAV2)
            pil(3.4, 1.3, Z(26.0), Z(27.5), TRAV2)
            pil(2.4, 0.5, Z(34.3), Z(44.0), TRAV2)
        elif room > 1.6:
            for z0, h, w, arched in ((Z(5.0), 5.4, 2.4, False), (Z(14.5), 7.6, 2.5, True), (Z(36.6), 4.8, 2.6, False)):
                face(p, t, nor, w + 0.9, z0 - 0.45, h + 0.9, 0.08, TRAV2, arched)
                face(p, t, nor, w, z0, h, 0.14, WIN, arched)
                pf.beam(bm, p - t * (w / 2 + 0.8) + nor * 0.12 + V((0, 0, z0 + h + 0.9)), p + t * (w / 2 + 0.8) + nor * 0.12 + V((0, 0, z0 + h + 0.9)), 0.6, 0.4, mat=TRAV2)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if (a[0] + b[0]) / 2 < 116:
            balustrade(bm, a, b, TOP, 1.3, step=1.1, ped=14.0)


def gable_roof(bm, p0, p1, half, ze, zr, m=TILE):
    """A tiled gable from p0 to p1 (plan), with rows of tiles as low ridges."""
    p0, p1 = V((*p0, 0)), V((*p1, 0))
    t = (p1 - p0).normalized()
    s = V((-t.y, t.x, 0))
    sec = lambda p: [p + s * half + V((0, 0, ze)), p + V((0, 0, zr)), p - s * half + V((0, 0, ze))]
    A, B = sec(p0), sec(p1)
    for i in (0, 1):
        quad(bm, [A[i], B[i], B[i + 1], A[i + 1]], m)
    quad(bm, A, TRAV)
    quad(bm, B[::-1], TRAV)
    for c in (p0, p1):
        loft(bm, [[c + s * half * 0.98 + V((0, 0, TOP_ - 1.3)), c - s * half * 0.98 + V((0, 0, TOP_ - 1.3))], [c + s * half * 0.98 + V((0, 0, ze)), c - s * half * 0.98 + V((0, 0, ze))]], TRAV, cap=False, close=False)
    for sgn in (1, -1):
        quad(bm, [p0 + s * half * sgn * 0.98 + V((0, 0, TOP_ - 1.3)), p1 + s * half * sgn * 0.98 + V((0, 0, TOP_ - 1.3)),
                  p1 + s * half * sgn * 0.98 + V((0, 0, ze)), p0 + s * half * sgn * 0.98 + V((0, 0, ze))], TRAV)
    L = (p1 - p0).length
    for i in range(int(L / 1.6)):
        c = p0 + t * (i + 0.5) * 1.6
        for a, b in zip(sec(c), sec(c)[1:]):
            pf.beam(bm, a + V((0, 0, 0.08)), b + V((0, 0, 0.08)), 0.35, 0.16, mat=TERR)
    pf.beam(bm, p0 + V((0, 0, zr)), p1 + V((0, 0, zr)), 0.8, 0.4, mat=TERR)


TOP_ = F + 45.5


def cupola(bm, u, v, r, z0, drum, rise, lant, n=8, cols=True):
    """A side dome: eight-sided drum with windows, lead dome with ribs, a lantern and a cross."""
    z1 = z0 + drum
    lathe(bm, [(r, z0 - 1.5), (r, z1)], u, v, n, TRAV, False, 22.5, 382.5)
    lathe(bm, [(r, z1 - 1.0), (r + 0.8, z1 - 0.6), (r + 0.8, z1), (r - 0.3, z1 + 0.5)], u, v, n, TRAV2, False, 22.5, 382.5)
    for i in range(n):
        a = math.radians(360 / n * i)
        c = V((u + r * math.cos(math.pi / n) * math.cos(a) * 1.005, v + r * math.cos(math.pi / n) * math.sin(a) * 1.005, 0))
        t = V((-math.sin(a), math.cos(a), 0))
        w, h = r * 0.24, drum * 0.55
        zz = z0 + drum * 0.18
        quad(bm, [c + t * x + V((0, 0, zz + z)) for x, z in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (0, h + w / 2), (-w / 2, h))], WIN)
        if cols:
            for k in (-1, 1):
                b = math.radians(360 / n * (i + 0.5) + k * 7)
                column(bm, u + (r + 0.35) * math.cos(b), v + (r + 0.35) * math.sin(b), z0, z1 - 1.0, 0.38, 8)
    prof = [(r * 0.93 * math.cos(math.pi / 2 * i / 8 * 0.86), z1 + 0.5 + rise * math.sin(math.pi / 2 * i / 8 * 0.86) / math.sin(math.pi / 2 * 0.86)) for i in range(9)]
    lathe(bm, prof, u, v, 32, LEAD)
    for i in range(n):
        a = math.radians(360 / n * (i + 0.5))
        for (ra, za), (rb, zb) in zip(prof, prof[1:]):
            pf.beam(bm, V((u + ra * math.cos(a), v + ra * math.sin(a), za)), V((u + rb * math.cos(a), v + rb * math.sin(a), zb)), 0.45, mat=RIB)
    zl, rl = prof[-1][1], prof[-1][0]
    lathe(bm, [(rl - 0.1, zl - 0.4), (rl + 0.3, zl - 0.2), (rl + 0.3, zl + 0.3), (rl * 0.75, zl + 0.4)], u, v, 16, TRAV2, False)
    lathe(bm, [(rl * 0.55, zl + 0.3), (rl * 0.55, zl + lant * 0.5)], u, v, 8, DARK, False)
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        column(bm, u + rl * 0.7 * math.cos(a), v + rl * 0.7 * math.sin(a), zl + 0.3, zl + lant * 0.5, rl * 0.1, 6)
    lathe(bm, [(rl * 0.5, zl + lant * 0.5), (rl * 0.95, zl + lant * 0.5), (rl * 0.95, zl + lant * 0.56), (rl * 0.6, zl + lant * 0.62), (rl * 0.5, zl + lant * 0.75), (0.15, zl + lant)], u, v, 16, LEAD)
    lathe(bm, [(0.1, zl + lant - 0.1), (0.35, zl + lant + 0.3), (0.1, zl + lant + 0.7)], u, v, 8, GOLD)
    prism(bm, (u, v, zl + lant), (u, v, zl + lant + 2.0), 0.08, n=5, mat=GOLD)
    prism(bm, (u, v - 0.5, zl + lant + 1.5), (u, v + 0.5, zl + lant + 1.5), 0.08, n=5, mat=GOLD)


# ------------------------------------------------------------------ the great dome (cross top 136.57 m)
PROF = [(80.0, 26.2), (84.0, 26.0), (88.0, 25.5), (92.5, 24.4), (96.5, 22.6), (100.6, 20.0), (103.6, 17.3), (106.0, 14.8), (108.4, 11.8), (110.4, 9.0)]


def dr(z):
    return lerp(PROF, z)


def great_dome(bm):
    TOP = TOP_
    lathe(bm, [(31.5, TOP - 1.5), (31.5, 54.0), (32.2, 54.4), (32.2, 55.0), (30.0, 55.2)], 0, 0, 16, TRAV, False)
    lathe(bm, [(30.4, 55.0), (30.4, 57.6), (31.0, 57.8), (31.0, 58.4), (25.4, 58.6)], 0, 0, 64, TRAV2, False)
    lathe(bm, [(25.4, 58.4), (25.4, 74.6)], 0, 0, 64, TRAV, False)
    lathe(bm, [(25.4, 71.6), (26.0, 71.8), (26.0, 73.0), (27.2, 73.8), (27.2, 74.6), (25.4, 74.8)], 0, 0, 64, TRAV2, False)
    for i in range(16):
        a = math.radians(22.5 * i)                                                     # a window with its pediment
        o, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        P = lambda r, s, z: o * r + t * s + V((0, 0, z))
        quad(bm, [P(25.5, s, z) for s, z in ((-1.9, 60.8), (1.9, 60.8), (1.9, 68.2), (-1.9, 68.2))], WIN)
        for s in (-1, 1):
            pf.beam(bm, P(25.6, s * 2.2, 60.4), P(25.6, s * 2.2, 68.6), 0.55, mat=TRAV2)
        pf.beam(bm, P(25.7, -2.6, 60.4), P(25.7, 2.6, 60.4), 0.8, 0.5, mat=TRAV2)
        pf.beam(bm, P(25.7, -2.9, 68.8), P(25.7, 2.9, 68.8), 0.9, 0.5, mat=TRAV2)
        if i % 2:
            pts = [(-2.9, 69.0), (0, 70.9), (2.9, 69.0)]
        else:
            pts = [(2.9 * math.cos(math.pi * (1 - k / 6)), 69.0 + 1.7 * math.sin(math.pi * k / 6)) for k in range(7)]
        for (s0, z0), (s1, z1) in zip(pts, pts[1:]):
            pf.beam(bm, P(25.8, s0, z0), P(25.8, s1, z1), 0.8, 0.4, mat=TRAV2)
        for s, z in ((-0.95, 61.0), (0.0, 61.0), (0.95, 61.0)):
            pf.beam(bm, P(25.56, s, z), P(25.56, s, 68.0), 0.12, mat=TRAV2)
        b = a + math.radians(11.25)                                                    # the buttress with its two columns
        o, t = V((math.cos(b), math.sin(b), 0)), V((-math.sin(b), math.cos(b), 0))
        loft(bm, [[P(25.0, -1.25, z), P(28.9, -1.25, z), P(28.9, 1.25, z), P(25.0, 1.25, z)] for z in (58.4, 71.6)], TRAV)
        for s in (-1.35, 1.35):
            q = o * 29.6 + t * s
            column(bm, q.x, q.y, 58.4, 71.6, 0.75, 12, COL, 1.5, True)
        loft(bm, [[P(25.4, -w, z), P(r, -w, z), P(r, w, z), P(25.4, w, z)] for z, r, w in ((71.6, 30.5, 2.35), (73.2, 30.5, 2.35))], TRAV)
        loft(bm, [[P(25.4, -w, z), P(r, -w, z), P(r, w, z), P(25.4, w, z)] for z, r, w in ((73.2, 31.2, 2.8), (74.6, 31.4, 2.9))], TRAV2)
        loft(bm, [[P(25.6, -1.0, z), P(r, -1.0, z), P(r, 1.0, z), P(25.6, 1.0, z)] for z, r in ((74.6, 29.2), (76.0, 27.8), (79.4, 27.2))], TRAV2)      # attic strip
        # attic panel with a swag, over the window
        o, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        quad(bm, [P(26.56, s, z) for s, z in ((-2.6, 75.6), (2.6, 75.6), (2.6, 78.8), (-2.6, 78.8))], TRAV)
        for k in range(6):
            s0, s1 = -2.4 + 0.8 * k, -2.4 + 0.8 * (k + 1)
            sw = lambda s: 78.0 - 1.4 * (1 - (s / 2.4) ** 2)
            pf.beam(bm, P(26.65, s0, sw(s0)), P(26.65, s1, sw(s1)), 0.45, mat=STAT)
    lathe(bm, [(26.5, 74.6), (26.5, 79.0), (27.4, 79.4), (27.4, 80.0), (25.9, 80.4)], 0, 0, 64, TRAV2, False)
    # the shell: lead sheets between sixteen broad stone ribs
    prof = [(r, z) for z, r in PROF]
    lathe(bm, prof, 0, 0, 128, LEAD)
    for z in [82 + 2.4 * k for k in range(12)]:
        lathe(bm, [(dr(z) + 0.06, z), (dr(z + 0.14) + 0.06, z + 0.14)], 0, 0, 128, LEADB)
    for i in range(16):
        a = math.radians(22.5 * i)
        for off, w, h, m in ((11.25, 1.9, 0.75, RIB), (8.4, 0.35, 0.3, RIB), (14.1, 0.35, 0.3, RIB), (4.4, 0.18, 0.15, LEADB), (18.1, 0.18, 0.15, LEADB)):
            b = a + math.radians(off)
            t = V((-math.sin(b), math.cos(b), 0))
            rows = []
            for z, r in PROF:
                ww = w * (0.35 + 0.65 * r / 26.2) / 2
                o = V((math.cos(b), math.sin(b), 0))
                rows.append([o * (r - 0.1) - t * ww + V((0, 0, z)), o * (r - 0.1) + t * ww + V((0, 0, z)), o * (r + h) + t * ww + V((0, 0, z + h * 0.35)), o * (r + h) - t * ww + V((0, 0, z + h * 0.35))])
            loft(bm, rows, m)
        # three rings of dormers: tall gabled, carved oval, small round
        o, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        for z, w, h, kind in ((84.6, 2.2, 2.8, 0), (95.0, 2.2, 2.5, 1), (104.2, 1.4, 1.4, 2)):
            r = dr(z) + 0.5
            P = lambda s, dz, out=0.0: o * (r + out) + t * s + V((0, 0, z + dz))
            if kind == 0:
                loft(bm, [[P(-w / 2, 0, -1.4), P(w / 2, 0, -1.4), P(w / 2, h, -1.4), P(0, h + 0.8, -1.4), P(-w / 2, h, -1.4)],
                          [P(-w / 2, 0, 0.15), P(w / 2, 0, 0.15), P(w / 2, h, 0.15), P(0, h + 0.8, 0.15), P(-w / 2, h, 0.15)]], RIB)
                quad(bm, [P(s, dz, 0.18) for s, dz in ((-w * 0.28, 0.35), (w * 0.28, 0.35), (w * 0.28, h - 0.2), (-w * 0.28, h - 0.2))], DARK)
            else:
                ring = lambda k, out: [P(k * w / 2 * math.cos(math.tau * j / 14), h / 2 + k * h / 2 * math.sin(math.tau * j / 14), out) for j in range(14)]
                loft(bm, [ring(1.0, -1.4), ring(1.0, 0.25)], RIB)
                quad(bm, ring(0.62, 0.28), DARK)
                if kind == 1:
                    pf.beam(bm, P(-w * 0.75, h + 0.1, 0.1), P(w * 0.75, h + 0.1, 0.1), 0.5, 0.35, mat=STAT)
                    lathe(bm, [(0.1, z + h), (0.45, z + h + 0.4), (0.1, z + h + 0.9)], o.x * r, o.y * r, 8, STAT)
    # the lantern
    lathe(bm, [(9.0, 110.0), (9.6, 110.4), (9.6, 111.1), (5.0, 111.2)], 0, 0, 64, TRAV2, False)
    for i in range(64):
        a, b = pol(9.35, 360 * i / 64, 111.1), pol(9.35, 360 * (i + 1) / 64, 111.1)
        prism(bm, a, a + V((0, 0, 1.25)), 0.07, n=4, mat=IRON)
        pf.beam(bm, a + V((0, 0, 1.25)), b + V((0, 0, 1.25)), 0.14, mat=IRON)
    lathe(bm, [(5.3, 111.1), (5.3, 118.4)], 0, 0, 32, TRAV, False)
    for i in range(16):
        a = 22.5 * i
        o, t = pol(1, a), pol(1, a + 90)
        quad(bm, [o * 5.36 + t * s + V((0, 0, z)) for s, z in ((-0.55, 112.4), (0.55, 112.4), (0.55, 116.0), (0.0, 116.6), (-0.55, 116.0))], WIN)
        for k in (-4.2, 4.2):
            q = pol(7.0, a + 11.25 + k)
            column(bm, q.x, q.y, 111.2, 118.2, 0.34, 8)
        o, t = pol(1, a + 11.25), pol(1, a + 101.25)
        loft(bm, [[o * r + t * s + V((0, 0, z)) for r, s in ((5.2, -0.95), (7.55, -0.95), (7.55, 0.95), (5.2, 0.95))] for z in (118.2, 119.1)], TRAV2)
        loft(bm, [[o * r + t * s + V((0, 0, z)) for r, s in ((5.2, -0.3), (r1, -0.3), (r1, 0.3), (5.2, 0.3))] for z, r1 in ((119.1, 7.3), (120.9, 6.2))], STAT)
        q = pol(6.35, a + 11.25)
        lathe(bm, [(0.28, 121.0), (0.16, 121.5), (0.4, 121.9), (0.14, 122.3), (0.24, 122.7), (0.14, 123.1), (0.34, 123.5), (0.02, 123.8)], q.x, q.y, 8, STAT)
    lathe(bm, [(6.6, 118.4), (6.9, 118.6), (6.9, 119.1), (5.6, 119.3), (5.6, 120.8), (6.4, 121.1), (6.4, 121.4), (4.6, 121.8)], 0, 0, 64, TRAV2, False)
    spire = [(4.6, 121.7), (3.1, 123.0), (2.2, 124.8), (1.45, 127.0), (0.95, 128.8), (1.15, 129.2), (0.55, 129.5)]
    lathe(bm, spire, 0, 0, 32, LEADB)
    for i in range(16):
        for (ra, za), (rb, zb) in zip(spire, spire[1:5]):
            pf.beam(bm, pol(ra + 0.04, 22.5 * i + 11.25, za), pol(rb + 0.04, 22.5 * i + 11.25, zb), 0.22, mat=RIB)
    lathe(bm, [(1.45 * math.cos(math.radians(a)), 130.95 + 1.45 * math.sin(math.radians(a))) for a in range(-80, 91, 10)] , 0, 0, 24, GOLD)
    pf.beam(bm, V((0, 0, 132.3)), V((0, 0, H)), 0.28, mat=GOLD)
    pf.beam(bm, V((0, -1.35, 135.1)), V((0, 1.35, 135.1)), 0.28, mat=GOLD)


# ------------------------------------------------------------------ the square
def fit_circle(pts):
    import numpy as np
    A = np.array([[2 * x, 2 * y, 1] for x, y in pts])
    b = np.array([x * x + y * y for x, y in pts])
    cx, cy, c = np.linalg.lstsq(A, b, rcond=None)[0]
    return float(cx), float(cy), math.sqrt(c + cx * cx + cy * cy)


def colonnade(M, osm):
    cols = []
    for b in osm["buildings"]:
        if b.get("k") == "column" and b.get("h") == 15.0:
            p = b["p"][:-1] if b["p"][0] == b["p"][-1] else b["p"]
            cols.append((sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)))
    cols = [c for c in cols if c[0] > 50]
    arcs = {}
    for name, sgn, want in (("n", 1, 48), ("s", -1, 48)):
        pts = [c for c in cols if c[1] * sgn > 20]
        cx, cy, R = fit_circle(pts)
        ang = [math.atan2(y - cy, x - cx) for x, y in pts]
        rr = sorted(math.hypot(x - cx, y - cy) for x, y in pts)
        r0, r1 = rr[len(rr) // 50] - 1.15, rr[-1 - len(rr) // 50] + 1.15
        a0, a1 = min(ang) - 0.012, max(ang) + 0.012
        arcs[name] = (cx, cy, r0, r1, a0, a1)
        bm, cb = bmesh.new(), bmesh.new()
        for x, y in pts:
            column(cb, x, y, 0.35, 13.4, 0.8, 14, COL, 1.0)
        done("sp_ccol_" + name, cb, M)
        P = lambda r, a, z: V((cx + r * math.cos(a), cy + r * math.sin(a), z))
        seg = 72
        A = [a0 + (a1 - a0) * i / seg for i in range(seg + 1)]
        def band(ra, rb, z0, z1, m):
            loft(bm, [[P(ra, a, z0), P(rb, a, z0), P(rb, a, z1), P(ra, a, z1)] for a in A], m, False, True, True) if False else None
            for a, b in zip(A, A[1:]):
                for q in ([(ra, z0), (ra, z1)], [(rb, z1), (rb, z0)], [(ra, z1), (rb, z1)], [(rb, z0), (ra, z0)]):
                    quad(bm, [P(q[0][0], a, q[0][1]), P(q[0][0], b, q[0][1]), P(q[1][0], b, q[1][1]), P(q[1][0], a, q[1][1])], m)
            for a in (A[0], A[-1]):
                quad(bm, [P(ra, a, z0), P(rb, a, z0), P(rb, a, z1), P(ra, a, z1)], m)
        band(r0 - 0.1, r1 + 0.1, 0.0, 0.18, BASE)
        band(r0 - 0.15, r1 + 0.15, 0.18, 0.35, BASE)
        band(r0 + 0.1, r1 - 0.1, 13.4, 14.5, TRAV)
        band(r0 + 0.25, r1 - 0.25, 14.5, 15.6, TRAV2)
        band(r0 - 0.35, r1 + 0.35, 15.6, 16.1, TRAV2)
        band(r0 - 0.75, r1 + 0.75, 16.1, 16.6, TRAV2)
        mid = (r0 + r1) / 2
        for a, b in zip(A, A[1:]):                                                     # the low tiled roof behind the balustrades
            for ra, za, rb, zb in ((r0 + 1.3, 16.65, mid, 18.6), (mid, 18.6, r1 - 1.3, 16.65)):
                quad(bm, [P(ra, a, za), P(ra, b, za), P(rb, b, zb), P(rb, a, zb)], TILE)
            pf.beam(bm, P(mid, a, 18.62), P(mid, b, 18.62), 0.45, 0.22, mat=TERR)
        for a in (A[0], A[-1]):
            quad(bm, [P(r0 + 1.3, a, 16.6), P(mid, a, 18.6), P(r1 - 1.3, a, 16.6)], TRAV)
        for r in (r0 + 0.3, r1 - 0.3):
            for i in range(0, seg, 2):
                p, q = P(r, A[i], 0), P(r, A[i + 2], 0)
                balustrade(bm, (p.x, p.y), (q.x, q.y), 16.6, 1.35, step=0.85, ped=(q - p).length)
        for i in range(want):                                                          # saints along the side that faces the square
            a = a0 + (a1 - a0) * (i + 0.5) / want
            p = P(r0 + 0.3, a, 17.95)
            box(bm, p.x - 0.55, p.y - 0.55, p.x + 0.55, p.y + 0.55, 16.6, 18.35, TRAV2)
            statue(bm, (p.x, p.y, 18.35), 3.1, a + math.pi, 1 if i % 5 == 2 else 0)
        for a, halfw in ((a0 + 7.5 / r0, 7.5), ((a0 + a1) / 2, 8.5), (a1 - 7.5 / r0, 7.5)):      # the three temple fronts
            o, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
            c = V((cx, cy, 0)) + o * (r0 - 0.9)
            Q = lambda s, z, d=0.0: c + t * s - o * d + V((0, 0, z))
            loft(bm, [[Q(-halfw, 16.6, d), Q(halfw, 16.6, d), Q(0, 20.0, d)] for d in (-1.4, 0.2)], TRAV)
            for s in (-1, 1):
                pf.beam(bm, Q(s * (halfw + 0.3), 16.75, 0.4), Q(0, 20.2, 0.4), 0.8, 0.4, mat=TRAV2)
            loft(bm, [[Q(s, z, d) for s, z in ((-halfw, 13.4), (halfw, 13.4), (halfw, 16.6), (-halfw, 16.6))] for d in (-1.2, 0.25)], TRAV2)
        done("sp_colonnade_" + name, bm, M)
    return arcs, len(cols)


def wing(M, name, a, b, depth, sgn, n_statues):
    """A straight corridor from the colonnade to the front: pale stone walls, paired travertine pilasters, barred windows."""
    bm = bmesh.new()
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    L = (b - a).length
    t = (b - a) / L
    n = V((-t.y, t.x, 0))
    if n.y * sgn < 0:
        n = -n                                                                          # n points into the square
    P = lambda s, d, z: a + t * s + n * d + V((0, 0, z))
    slab = lambda s0, s1, d0, d1, z0, z1, m: loft(bm, [[P(s0, d0, z), P(s1, d0, z), P(s1, d1, z), P(s0, d1, z)] for z in (z0, z1)], m)
    slab(0, L, -depth, 0, -0.3, 14.6, TRAV)
    slab(-0.3, L + 0.3, -depth - 0.3, 0.5, -0.3, 1.0, BASE)
    slab(-0.4, L + 0.4, -depth - 0.4, 0.5, 14.6, 15.8, TRAV2)
    slab(-0.9, L + 0.9, -depth - 0.9, 1.0, 15.8, 16.5, TRAV2)
    bays = max(3, int(L / 11.5))
    w = L / bays
    for i in range(bays + 1):
        s = min(L - 2.1, max(2.1, i * w))
        for k in (-1.15, 1.15):
            slab(s + k - 0.75, s + k + 0.75, 0, 0.45, 1.0, 13.7, TRAV2)
            slab(s + k - 0.95, s + k + 0.95, 0, 0.65, 13.7, 14.6, TRAV2)
    for i in range(bays):
        s = (i + 0.5) * w
        slab(s - 2.2, s + 2.2, 0, 0.18, 3.2, 13.0, TRAV2)
        slab(s - 1.75, s + 1.75, 0.18, 0.2, 10.0, 12.5, TRAV)
        slab(s - 1.35, s + 1.35, 0.18, 0.24, 4.0, 9.4, WIN)
        for k in (-0.67, 0.0, 0.67):
            slab(s + k - 0.05, s + k + 0.05, 0.24, 0.3, 4.0, 9.4, IRON)
    for d in (0.2, -depth - 0.2):
        p, q = P(0, d, 0), P(L, d, 0)
        balustrade(bm, (p.x, p.y), (q.x, q.y), 16.5, 1.35, step=0.85, ped=w)
    quad(bm, [P(0, -depth, 16.55), P(L, -depth, 16.55), P(L, 0, 16.55), P(0, 0, 16.55)], TERR)
    for s, z in ((0, 0), (L, 0)):
        pass
    for i in range(n_statues):
        s = L * (i + 0.5) / n_statues
        p = P(s, 0.2, 0)
        box(bm, p.x - 0.55, p.y - 0.55, p.x + 0.55, p.y + 0.55, 16.5, 18.25, TRAV2)
        statue(bm, (p.x, p.y, 18.25), 3.1, math.atan2(n.y, n.x), 1 if i % 4 == 1 else 0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    done(name, bm, M)


def obelisk(M, at):
    x, y = at
    bm = bmesh.new()
    for r, z0, z1, m in ((5.4, 0.0, 0.5, BASE), (4.4, 0.5, 1.0, BASE), (2.9, 1.0, 2.0, TRAV2), (2.35, 2.0, 5.6, TRAV), (2.7, 5.6, 6.3, TRAV2), (2.0, 6.3, 8.6, GRAN), (2.4, 8.6, 9.2, TRAV2)):
        loft(bm, [rect(x, y, 2 * r, 2 * r, z0), rect(x, y, 2 * r, 2 * r, z1)], m)
    for sx in (-1, 1):                                                                  # the four bronze lions that carry it
        for sy in (-1, 1):
            p = V((x + sx * 1.35, y + sy * 1.35, 9.2))
            prism(bm, p + V((sx * 0.5, sy * 0.5, 0.45)), p + V((-sx * 0.35, -sy * 0.35, 0.5)), 0.4, 0.5, 8, BRONZE, cap=True)
            lathe(bm, [(0.15, 9.2), (0.45, 9.55), (0.42, 10.05), (0.1, 10.3)], p.x + sx * 0.6, p.y + sy * 0.6, 8, BRONZE)
    loft(bm, [rect(x, y, 2.9, 2.9, 10.1), rect(x, y, 1.9, 1.9, 35.4)], GRAN)            # the shaft, 25.3 m
    loft(bm, [rect(x, y, 1.9, 1.9, 35.4), rect(x, y, 0.15, 0.15, 36.9)], GRAN)
    for z, r in ((36.7, 0.6), (37.4, 0.45)):
        lathe(bm, [(0.05, z - r), (r, z), (0.05, z + r)], x, y, 10, BRONZE)
    lathe(bm, [(0.1, 37.8), (0.55, 38.4), (0.15, 39.0)], x, y, 6, BRONZE)
    pf.beam(bm, V((x, y, 38.8)), V((x, y, 41.0)), 0.18, mat=BRONZE)
    pf.beam(bm, V((x, y - 0.7, 40.25)), V((x, y + 0.7, 40.25)), 0.18, mat=BRONZE)
    done("sp_obelisk", bm, M)


def fountain(M, name, x, y, phase):
    bm = bmesh.new()
    lathe(bm, [(7.0, 0.0), (7.0, 0.22), (6.2, 0.24), (6.2, 0.46), (5.3, 0.48)], x, y, 8, BASE, False, 22.5, 382.5)
    lathe(bm, [(4.9, 0.4), (5.15, 0.8), (5.25, 1.35), (5.45, 1.55), (5.0, 1.65), (4.75, 1.4)], x, y, 32, BASE, False)
    lathe(bm, [(4.78, 1.35), (0.05, 1.36)], x, y, 32, WATER, False)
    lathe(bm, [(1.7, 1.3), (1.2, 1.9), (0.75, 2.6), (1.05, 3.4), (0.8, 4.2), (1.0, 4.5)], x, y, 16, GRAN)
    lathe(bm, [(0.9, 4.4), (2.9, 4.9), (3.25, 5.3), (3.05, 5.45), (2.6, 5.3)], x, y, 32, GRAN, False)
    lathe(bm, [(2.65, 5.25), (0.05, 5.27)], x, y, 32, WATER, False)
    lathe(bm, [(0.7, 5.2), (0.45, 5.9), (0.7, 6.3), (1.45, 6.7), (1.2, 7.1), (0.4, 7.5), (0.2, 7.9), (0.05, 8.0)], x, y, 16, BASE)
    done(name, bm, M)
    pf.jet(None, x, y, 7.9, 1.6, phase, 0)
    for i in range(6):
        q = pol(1.2, 60 * i)
        pf.jet(None, x + q.x, y + q.y, 7.0, 0.9, phase + i, 0)
    pf.glow(x, y, 0.5, 5.0, 0.6)


def vatican_colours(mp):
    """The city around the church: cream and ochre plaster, tiled or pale flat roofs. Covers Vatican City and the houses along the square."""
    walls = ("#e8d9b4", "#e2c690", "#d9ab68", "#d29a5c", "#e6cc98")
    roofs = ("#b86a48", "#a95c40", "#c07a55", "#cabca2")
    for b in mp.buildings:
        p = b["p"]
        x, y = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        if not (-830 < x < 340 and -340 < y < 600):
            continue
        k = int(abs(x * 7.3 + y * 13.7))
        b["col"] = walls[k % len(walls)]
        if b.get("roof") not in ("dome", "onion"):
            b["roofcol"] = roofs[(k // 7) % len(roofs)]
        b.pop("mat", None)
        if b["k"] in ("industrial", "warehouse", "shed", "garage", "garages", "hangar", "service", "roof"):
            b["k"] = "yes"
        area = abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) / 2
        if b["k"] == "room":                                 # indoor parts of the audience hall: one low, plain, pale hall
            b.update(h=18.0, col="#dfd8bf", roofcol="#cabca2")
        elif area > 1500 and not b.get("h") and not b.get("lv"):
            b["h"] = 18.0                                    # no mapped height: a low palace, not a tower


def build(mp):
    vatican_colours(mp)
    mp.buildings[:] = [b for b in mp.buildings if b.get("name") != "Sacristia"]      # modelled by hand in palaces()
    M = mats()
    osm = json.load(open(os.path.join(HERE, "map", "osm.json")))
    # ---- the basilica
    bm, cols = bmesh.new(), bmesh.new()
    facade(bm, cols)
    MEASURES["fac_w"] = round(max(v.co.y for v in bm.verts if v.co.z < Z(27)) - min(v.co.y for v in bm.verts if v.co.z < Z(27)), 2)
    MEASURES["fac_h"] = round(max(v.co.z for v in bm.verts if abs(v.co.y) > 57.85 and v.co.z < Z(45.8)) - F, 2)
    done("sp_giantcolumns", cols, M, BEAR, O)
    done("sp_facade", bm, M, BEAR, O)
    bm = bmesh.new()
    clocks(bm, M)
    done("sp_clocks", bm, M, BEAR, O)
    bm = bmesh.new()
    body(bm, outline(osm))
    done("sp_body", bm, M, BEAR, O)
    bm = bmesh.new()
    gable_roof(bm, (24.0, 0), (119.0, 0), 15.0, TOP_ + 0.6, TOP_ + 7.5)                  # the nave
    gable_roof(bm, (-62.0, 0), (-28.0, 0), 13.5, TOP_ + 0.6, TOP_ + 6.5)                 # the choir
    gable_roof(bm, (0, 28.0), (0, 56.0), 13.5, TOP_ + 0.6, TOP_ + 6.5)                   # the transepts
    gable_roof(bm, (0, -56.0), (0, -28.0), 13.5, TOP_ + 0.6, TOP_ + 6.5)
    for u, v, a0 in ((-62.0, 0.0, 90), (0.0, 56.0, 0), (0.0, -56.0, 180)):               # half cones of lead over the three apses
        lathe(bm, [(13.5, TOP_ + 0.6), (0.2, TOP_ + 6.4)], u, v, 24, LEAD, False, a0, a0 + 180)
        lathe(bm, [(13.4, TOP_ - 1.3), (13.4, TOP_ + 0.6)], u, v, 24, TRAV, False, a0, a0 + 180)
    for s in (-1, 1):
        cupola(bm, 43.6, s * 36.4, 9.4, TOP_ + 0.5, 12.5, 8.5, 9.0)                      # Vignola's two side domes
        cupola(bm, -27.0, s * 37.0, 9.0, TOP_ - 1.2, 5.5, 4.0, 4.5, cols=False)          # low lids over the western chapels
        for u in (-17.0, 16.0):
            cupola(bm, u, s * 53.0, 3.6, TOP_ - 1.0, 3.0, 2.6, 3.5, cols=False)
        for u in (62.0, 82.0, 102.0):
            cupola(bm, u, s * 27.5, 4.4, TOP_ - 1.0, 3.4, 3.0, 4.0, cols=False)          # the small domes along the nave roof
    done("sp_roofs", bm, M, BEAR, O)
    bm = bmesh.new()
    great_dome(bm)
    done("sp_dome", bm, M, BEAR, O)
    # ---- the steps, the platform and the two great statues at their foot
    bm = bmesh.new()
    ubox(bm, 131.0, 141.0, -57.9, 57.9, 0.0, F, BASE)
    for i in range(14):
        u = 141.0 + i * 2.5
        half = 40.0 - i * 0.55
        ubox(bm, u, u + 2.5, -half, half, -0.2, F - (i + 1) * F / 14.6, BASE)
        ubox(bm, u + 2.2, u + 2.5, -half, half, F - (i + 1) * F / 14.6 - 0.05, F - (i + 1) * F / 14.6 + 0.03, TRAV2)
    for s, prop in ((-1, 0), (1, 1)):                                                    # St Peter (south) and St Paul (north)
        u, v = 166.0, s * 40.0
        ubox(bm, u - 2.4, u + 2.4, v - 2.4, v + 2.4, 0, 1.2, TRAV2)
        ubox(bm, u - 1.8, u + 1.8, v - 1.8, v + 1.8, 1.2, 5.4, TRAV)
        ubox(bm, u - 2.1, u + 2.1, v - 2.1, v + 2.1, 5.4, 6.0, TRAV2)
        statue(bm, (u, v, 6.0), 5.55, 0.0, prop)
    done("sp_steps", bm, M, BEAR, O)
    # ---- the square
    arcs, ncol = colonnade(M, osm)
    pf.log("colonnade: %d columns as mapped" % ncol)
    wing(M, "sp_wing_south", (-64.0, -63.8), (52.0, -49.2), 13.0, 1, 22)
    wing(M, "sp_wing_north", (-63.0, 52.4), (49.0, 50.0), 9.0, -1, 22)
    obelisk(M, (137.6, 2.4))
    fountain(M, "sp_fountain_north", 135.7, 61.5, 0.0)
    fountain(M, "sp_fountain_south", 139.0, -57.5, 2.0)
    palaces(M, osm)
    paving(M, arcs)
    furniture(M, arcs)
    return {"height": H}


def block(bm, ring, h, floors, wall, holes=(), roof=TILE, rise=3.5, inset=7.0, bay=4.2, win_w=1.6):
    """A Roman palace block: walls with rows of windows and their stone frames, string course, cornice, and a low tiled
    roof that slopes in from the eaves to a flat middle."""
    from mathutils.geometry import tessellate_polygon
    def wind(r, ccw):
        a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(r, r[1:] + r[:1]))
        return list(r) if (a > 0) == ccw else list(r)[::-1]
    loops = [wind(ring, True)] + [wind(h_, False) for h_ in holes]
    fh = (h - 2.0) / floors
    inner = []
    for loop in loops:
        n = len(loop)
        E = [(V((*loop[i], 0)), V((*loop[(i + 1) % n], 0))) for i in range(n)]
        N = [V(((b - a).y, -(b - a).x, 0)).normalized() for a, b in E]
        ins = []
        for i in range(n):
            m_ = (N[i - 1] + N[i]) / max(0.5, 1 + N[i - 1].dot(N[i]))
            ins.append(V((*loop[i], 0)) - m_ * inset)      # only for simple outlines: a jagged one would fold over
        inner.append(ins)
        for i, ((a, b), nor) in enumerate(zip(E, N)):
            L = (b - a).length
            if L < 0.2:
                continue
            t = (b - a) / L
            quad(bm, [a + V((0, 0, -0.3)), b + V((0, 0, -0.3)), b + V((0, 0, h)), a + V((0, 0, h))], wall)
            for z, zh, d, m in ((0.0, 1.6, 0.35, BASE), (fh, 0.35, 0.3, TRAV2), (h - 0.9, 0.9, 0.9, TRAV2)):
                pf.beam(bm, a + nor * (d / 2 - 0.05) + V((0, 0, z + zh / 2)), b + nor * (d / 2 - 0.05) + V((0, 0, z + zh / 2)), d, zh, mat=m)
            k = int((L - 2.0) / bay)
            for j in range(k):
                c = a + t * ((L - k * bay) / 2 + bay * (j + 0.5))
                for f in range(floors):
                    z0 = f * fh + fh * 0.28
                    hh = fh * (0.34 if f == floors - 1 else 0.52)
                    for w, lo, hi, off, m in ((win_w + 0.6, z0 - 0.3, z0 + hh + 0.3, 0.07, TRAV2), (win_w, z0, z0 + hh, 0.12, WIN)):
                        quad(bm, [c + t * x + nor * off + V((0, 0, z)) for x, z in ((-w / 2, lo), (w / 2, lo), (w / 2, hi), (-w / 2, hi))], m)
                    if f in (1, 2):
                        pf.beam(bm, c - t * (win_w / 2 + 0.55) + nor * 0.14 + V((0, 0, z0 + hh + 0.55)), c + t * (win_w / 2 + 0.55) + nor * 0.14 + V((0, 0, z0 + hh + 0.55)), 0.5, 0.3, mat=TRAV2)
        for i in range(n):
            j = (i + 1) % n
            a, b = V((*loop[i], 0)), V((*loop[j], 0))
            if inset:
                quad(bm, [a + V((0, 0, h)), b + V((0, 0, h)), ins[j] + V((0, 0, h + rise)), ins[i] + V((0, 0, h + rise))], roof)
            else:                                                                        # a jagged outline: a low tiled parapet
                pf.beam(bm, a + V((0, 0, h + 0.2)), b + V((0, 0, h + 0.2)), 1.4, 0.5, mat=roof)
    flat = [[V((p.x, p.y, h + (rise if inset else 0))) for p in r] for r in inner]
    pts = [p for r in flat for p in r]
    for tri in tessellate_polygon(flat):
        quad(bm, [pts[i] for i in tri], TERR)


def palaces(M, osm):
    """The Apostolic Palace (the mapped outline, with the court of San Damaso left open), the tall block of Sixtus V whose
    upper windows are the Pope's, and the Sistine Chapel."""
    big = None
    for b in osm["buildings"]:
        p = b["p"][:-1] if b["p"][0] == b["p"][-1] else b["p"]
        x, y = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        if b.get("name") == "Palatium Apostolicum":
            big = p
    bm = bmesh.new()
    court = [(-16, 88), (17, 87), (18, 137), (-15, 139)]
    block(bm, big, 31.0, 5, SALMON, [court], inset=0.0)
    ring = [(22, 80), (65, 78), (77, 124), (28, 130)]                                   # the block of Sixtus V (outline by eye, cc_01 and cc_43)
    block(bm, ring, 46.0, 5, OCHRE2, [[(39, 95), (56, 94), (59, 113), (41, 114)]], rise=3.0, inset=6.0, bay=5.0, win_w=1.9)
    done("nb_palace", bm, M)
    bm = bmesh.new()                                                                    # the Sistine Chapel: tall plain brick, a tiled gable
    c, ax = V((-99.1, 78.9, 0)), V((math.cos(TH), math.sin(TH), 0))
    sd = V((-ax.y, ax.x, 0))
    Q = lambda a, b, z: c + ax * a + sd * b + V((0, 0, z))
    loft(bm, [[Q(a, b, z) for a, b in ((-20.5, -7), (20.5, -7), (20.5, 7), (-20.5, 7))] for z in (-0.3, 40.0)], BRICKS)
    for s in (-1, 1):
        quad(bm, [Q(-21, s * 7.6, 39.8), Q(21, s * 7.6, 39.8), Q(21, 0, 45.0), Q(-21, 0, 45.0)], TILE)
        for i in range(6):
            a = -16.0 + 6.4 * i
            quad(bm, [Q(a + x, s * 7.08, z) for x, z in ((-1.1, 24.0), (1.1, 24.0), (1.1, 30.0), (0, 31.2), (-1.1, 30.0))], WIN)
            pf.beam(bm, Q(a + 3.2, s * 7.4, 0), Q(a + 3.2, s * 7.4, 33.0), 0.9, mat=BRICKS)
        pf.beam(bm, Q(-20.8, s * 7.3, 39.5), Q(20.8, s * 7.3, 39.5), 0.6, 1.0, mat=TRAV2)
    for a in (-21, 21):
        quad(bm, [Q(a, -7, 39.8), Q(a, 7, 39.8), Q(a, 0, 44.9)], BRICKS)
    done("nb_sistine", bm, M)
    bm = bmesh.new()                                                                    # the Sacristy: three tall floors, not a grid of small ones
    for b in osm["buildings"]:
        if b.get("name") == "Sacristia":
            p = b["p"][:-1] if b["p"][0] == b["p"][-1] else b["p"]
            block(bm, p, 24.0, 3, OCHRE, inset=0.0, bay=6.0, win_w=2.0)
    done("nb_sacristy", bm, M)


def paving(M, arcs):
    """The whole square is paved with small dark setts: inside both arms, the wide forecourt and the way in."""
    from mathutils.geometry import tessellate_polygon
    def arc(name, r, a, b, n=30):
        cx, cy, r0, r1, a0, a1 = arcs[name]
        return [(cx + r * math.cos(a + (b - a) * i / n), cy + r * math.sin(a + (b - a) * i / n)) for i in range(n + 1)]
    pts = [(-49.0, -63.0)]
    for name, rev in (("s", False), ("n", True)):
        cx, cy, r0, r1, a0, a1 = arcs[name]
        p = arc(name, r1 + 1.5, a0, a1)
        if p[0][0] > p[-1][0]:
            p = p[::-1]                                                                 # west end first
        if rev:
            pts += [(236.0, -38.0), (300.0, -30.0), (300.0, 38.0), (236.0, 44.0)] + p[::-1]
        else:
            pts += [(52.0, -50.0)] + p
    pts += [(52.0, 50.0), (-49.0, 53.0)]
    bm = bmesh.new()
    flat = [[V((x, y, 0.055)) for x, y in pts]]
    for tri in tessellate_polygon(flat):
        a, b, c = [flat[0][i] for i in tri]
        if (b - a).cross(c - a).z < 0:
            b, c = c, b
        quad(bm, [a, b, c], 24)
    M2 = M + [pf.simple_mat("pv_setts_all", (0.16, 0.148, 0.135), 0.9)]
    done("pv_paving", bm, M2)


def furniture(M, arcs):
    """Paving bands, bollards, lamps, the wooden barriers and the people."""
    bm = bmesh.new()
    c = (137.6, 2.4)
    def strip(p, q, w, z=0.16, m=TRAV2):
        pf.beam(bm, V((p[0], p[1], z)), V((q[0], q[1], z)), w, 0.06, mat=m)
    # the dark setts of the oval
    oval = [(c[0] + 88 * math.cos(math.tau * i / 72), c[1] + 72 * math.sin(math.tau * i / 72)) for i in range(72)]
    quad(bm, [(x, y, 0.09) for x, y in oval], SETT)
    for p, q in zip(oval, oval[1:] + oval[:1]):
        strip(p, q, 1.6)
    for i in range(8):                                                                   # eight white lines out from the obelisk
        a = math.radians(45 * i)
        strip((c[0] + 9 * math.cos(a), c[1] + 9 * math.sin(a)), (c[0] + 87 * math.cos(a), c[1] + 72 / 88 * 87 * math.sin(a)), 1.5, 0.17 + 0.001 * i)
    for r in (9.0, 24.0):
        for i in range(48):
            p, q = [(c[0] + r * math.cos(math.tau * k / 48), c[1] + r * math.sin(math.tau * k / 48)) for k in (i, i + 1)]
            strip(p, q, 1.0, 0.175)
    def bollard(x, y, z=0.1):
        lathe(bm, [(0.34, z), (0.3, z + 0.85), (0.22, z + 1.1), (0.04, z + 1.2)], x, y, 8, BASE)
    for i in range(36):                                                                  # stone posts round the obelisk
        a = math.tau * (i + 0.5) / 36
        bollard(c[0] + 16.5 * math.cos(a), c[1] + 16.5 * math.sin(a))
    for i in range(44):                                                                  # and the curve at the foot of the steps
        t = -1 + 2 * i / 43
        bollard(8.0 + 9 * (1 - t * t), c[1] - 4 + 44 * t)
    def lamp(x, y, z=0.0, h=8.0, n=4):
        lathe(bm, [(0.9, z), (0.7, z + 0.9), (0.3, z + 1.3), (0.22, z + h * 0.7), (0.1, z + h - 0.4)], x, y, 8, IRON)
        for i in range(n):
            q = pol(0.95, 360 * i / n)
            pf.beam(bm, V((x, y, z + h - 1.5)), V((x + q.x, y + q.y, z + h - 1.0)), 0.1, mat=IRON)
            lathe(bm, [(0.1, z + h - 1.0), (0.3, z + h - 0.75), (0.26, z + h - 0.35), (0.05, z + h - 0.15)], x + q.x, y + q.y, 8, LANT)
        lathe(bm, [(0.1, z + h - 0.4), (0.36, z + h - 0.1), (0.3, z + h + 0.35), (0.05, z + h + 0.6)], x, y, 8, LANT)
        pf.glow(x, y, z + h, h, 1.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lamp(c[0] + sx * 13, c[1] + sy * 13)
    for x, y in ((100, 50), (100, -45), (175, 50), (175, -45), (60, 36), (60, -34), (205, 34), (205, -30)):
        lamp(x, y, 0.0, 7.0)
    # the Via della Conciliazione: two rows of small obelisks that carry the lamps
    for i in range(14):
        x = 292.0 + i * 20.5
        axis = -7.1 + 0.0302 * (x - O[0])
        for s in (-1, 1):
            y = axis + s * 11.5
            box(bm, x - 0.8, y - 0.8, x + 0.8, y + 0.8, 0, 1.6, TRAV2)
            loft(bm, [rect(x, y, 0.95, 0.95, 1.6), rect(x, y, 0.55, 0.55, 7.4)], TRAV)
            loft(bm, [rect(x, y, 0.55, 0.55, 7.4), rect(x, y, 0.1, 0.1, 8.1)], TRAV)
            lathe(bm, [(0.12, 8.0), (0.36, 8.35), (0.3, 8.75), (0.06, 9.0)], x, y, 8, LANT)
            pf.glow(x, y, 8.5, 8.5, 0.8)
    # the wooden barriers that fence the seating and the way in
    def fence(p, q):
        p, q = V((*p, 0.1)), V((*q, 0.1))
        L = (q - p).length
        k = max(1, int(L / 2.4))
        for i in range(k):
            a, b = p.lerp(q, i / k), p.lerp(q, (i + 1) / k)
            up = V((0, 0, 1.15))
            for u, v in ((a, a + up), (a + up, b + up), (a, b + up), (a + up, b), (a + V((0, 0, 0.2)), b + V((0, 0, 0.2)))):
                pf.beam(bm, u, v, 0.09, mat=WOOD)
    for s in (-1, 1):
        y = c[1] - 7.5 + s * 4.5
        fence((20, y), (108, y))
        fence((20, c[1] - 7.5 + s * 36), (95, c[1] - 7.5 + s * 36))
        fence((95, c[1] - 7.5 + s * 36), (108, y))
    M2 = M + [pf.simple_mat("pv_setts", (0.115, 0.108, 0.100), 0.9), pf.simple_mat("pv_wood", (0.36, 0.28, 0.17), 0.8)]
    done("pv_square", bm, M2)
    # ---- people: strolling across the square, queuing by the colonnade, looking up
    for pts, n, w in (([(22, -4), (106, -4)], 44, 6.0), ([(24, 20), (110, 34)], 40, 9.0), ([(24, -26), (112, -40)], 40, 9.0), ([(70, 40), (125, 52)], 25, 6.0),
                      ([(150, -40), (215, -30)], 40, 10.0), ([(150, 42), (212, 36)], 40, 10.0), ([(160, 2), (262, 6)], 45, 12.0), ([(110, -52), (122, -20)], 20, 5.0),
                      ([(270, 2), (520, 11)], 70, 6.0), ([(112, 20), (166, 30)], 25, 8.0)):
        pf.walk([(x, y, 0.1) for x, y in pts], n, w)
    for cx, cy, n, r in ((130, 12, 14, 5), (146, -10, 14, 5), (128, -50, 12, 5), (145, 53, 12, 5), (30, 8, 20, 9), (40, -20, 20, 9), (88, 18, 16, 8), (182, 14, 18, 10), (195, -14, 18, 10)):
        for i in range(n):
            x, y = cx + rnd.uniform(-r, r), cy + rnd.uniform(-r, r)
            if math.hypot(x - 137.6, y - 2.4) > 6 and math.hypot(x - 135.7, y - 61.5) > 7.5 and math.hypot(x - 139, y + 57.5) > 7.5:
                pf.stand(x, y, 0.1, rnd.gauss(270, 35))


SETT, WOOD = 24, 25
