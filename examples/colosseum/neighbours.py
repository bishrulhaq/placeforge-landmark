"""The Arch of Constantine (Arco di Costantino), 150 m west-south-west of the Colosseum.

Placed on its OpenStreetMap outline (way of "Arco di Costantino": centre and long-side bearing), sized from the
published dimensions: "Le dimensioni generali del prospetto sono di 21 m di altezza, 25,9 metri di larghezza e 7,4 m
di profondita" (Italian Wikipedia "Arco di Costantino"). The parts are read off cc_42 (qwesy qwesy, CC BY-SA, 2013,
the north face): see MEASURE.md. Three passages, four free-standing Corinthian columns on pedestals on each long
face with statues of Dacians over them on the attic, two roundels over each side passage, the frieze band, the
inscription panel. place.json drops the mapped stand-in.
"""
import bmesh, math
from mathutils import Vector
import pf_core as pf

OSM = [(-153.91, -48.53), (-129.16, -54.2), (-130.73, -60.93), (-155.46, -55.26)]
C = (sum(p[0] for p in OSM) / 4, sum(p[1] for p in OSM) / 4)
_ax = (OSM[1][0] - OSM[0][0] + OSM[2][0] - OSM[3][0], OSM[1][1] - OSM[0][1] + OSM[2][1] - OSM[3][1])
_L = math.hypot(*_ax)
TX, TY = _ax[0] / _L, _ax[1] / _L        # along the long side (east-south-east)
NX, NY = -TY, TX                         # normal: the north face, toward the Colosseum
W, D, H = 25.9, 7.4, 21.0                # [ITW]
ATTIC = 14.8                             # attic from 14.8 m (cc_42)                                    [D]
CW, CH, CS = 6.6, 11.3, 3.3              # central passage: width, crown, half span (cc_42)          [D]
SWD, SH = 3.6, 7.6                       # side passages: width, crown (cc_42)                         [D]
SX = 7.9                                 # side passage centres from the middle (cc_42)                 [D]
COLS = (-11.0, -4.6, 4.6, 11.0)          # column axes from the middle (cc_42)                          [D]
PED, COLTOP, RC = 3.4, 12.2, 0.45        # pedestal top, capital top, column radius (cc_42)             [D]


def W3(s, n, z):
    return Vector((C[0] + s * TX + n * NX, C[1] + s * TY + n * NY, z))


def quad(bm, a, b, c, d, mat):
    try:
        bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)]).material_index = mat
    except ValueError:
        pass


def box(bm, s0, s1, n0, n1, z0, z1, mat):
    c = W3((s0 + s1) / 2, (n0 + n1) / 2, (z0 + z1) / 2)
    pf.cube(bm, c, (abs(s1 - s0), abs(n1 - n0), abs(z1 - z0)), rotz=math.atan2(TY, TX), mat=mat)


def arch_ring(cs, a, sp, n=12):
    return [(cs - a * math.cos(math.pi * i / n), sp + a * math.sin(math.pi * i / n)) for i in range(n + 1)]


def face_with_arches(bm, n, flip, mat):
    """One long face (n = +D/2 north, -D/2 south) with the three passages, from the ground to the attic."""
    holes = [(0.0, CS, CH - CS), (-SX, SWD / 2, SH - SWD / 2), (SX, SWD / 2, SH - SWD / 2)]
    # vertical strips between and beside the openings, then the spandrels above each opening up to ATTIC
    edges = [-W / 2]
    for cs, a, sp in sorted(holes):
        edges += [cs - a, cs + a]
    edges.append(W / 2)
    q = (lambda a, b, c, d: quad(bm, d, c, b, a, mat)) if flip else (lambda a, b, c, d: quad(bm, a, b, c, d, mat))
    for i in range(0, len(edges), 2):
        s0, s1 = edges[i], edges[i + 1]
        q(W3(s0, n, 0), W3(s1, n, 0), W3(s1, n, ATTIC), W3(s0, n, ATTIC))
    for cs, a, sp in holes:
        ring = arch_ring(cs, a, sp)
        for (u0, z0), (u1, z1) in zip(ring, ring[1:]):
            q(W3(u0, n, z0), W3(u1, n, z1), W3(u1, n, ATTIC), W3(u0, n, ATTIC))


def passages(bm, mat):
    for cs, a, sp in [(0.0, CS, CH - CS), (-SX, SWD / 2, SH - SWD / 2), (SX, SWD / 2, SH - SWD / 2)]:
        ring = [(cs - a, 0.0)] + arch_ring(cs, a, sp) + [(cs + a, 0.0)]
        for (u0, z0), (u1, z1) in zip(ring, ring[1:]):
            quad(bm, W3(u0, D / 2, z0), W3(u0, -D / 2, z0), W3(u1, -D / 2, z1), W3(u1, D / 2, z1), mat)
    # the cross passage through the piers is not modelled (it is small and hidden)


def build(mp):
    marble = pf.simple_mat("arch_marble", (0.66, 0.57, 0.43), 0.7, bump=0.12)
    giallo = pf.simple_mat("arch_giallo_antico", (0.58, 0.46, 0.27), 0.5)
    porph = pf.simple_mat("arch_porphyry", (0.20, 0.06, 0.05), 0.5)
    shade = pf.simple_mat("arch_recess", (0.33, 0.31, 0.27), 0.9)
    M = [marble, giallo, porph, shade]
    bm = bmesh.new()
    face_with_arches(bm, D / 2, False, 0)
    face_with_arches(bm, -D / 2, True, 0)
    passages(bm, 3)
    # ends
    for s, flip in ((-W / 2, True), (W / 2, False)):
        a, b, c, d = W3(s, -D / 2, 0), W3(s, D / 2, 0), W3(s, D / 2, ATTIC), W3(s, -D / 2, ATTIC)
        quad(bm, a, b, c, d, 0) if not flip else quad(bm, d, c, b, a, 0)
    # the attic block, the main cornice and the top cornice
    box(bm, -W / 2, W / 2, -D / 2, D / 2, ATTIC, H - 0.6, 0)
    box(bm, -W / 2 - 0.45, W / 2 + 0.45, -D / 2 - 0.45, D / 2 + 0.45, ATTIC - 1.0, ATTIC, 0)
    box(bm, -W / 2 - 0.1, W / 2 + 0.1, -D / 2 - 0.1, D / 2 + 0.1, H - 0.62, H, 0)     # 2 cm into the attic: it rests on it
    cm = bmesh.new()
    for n in (D / 2, -D / 2):
        out = 1 if n > 0 else -1
        for s in COLS:
            # pedestal, column, capital, entablature break, attic pedestal and statue
            box(cm, s - 0.85, s + 0.85, n - out * 0.1, n + out * 1.75, 0.0, PED, 0)
            c = W3(s, n + out * 1.0, 0)
            prof = [(RC * 1.25, PED), (RC * 1.2, PED + 0.35), (RC, PED + 0.45), (RC * 0.88, COLTOP - 0.9), (RC * 1.25, COLTOP), (RC * 1.3, COLTOP + 0.05)]
            rings = pf.lathe(cm, prof, seg=12, mat=1, cap_top=True)
            for ring in rings:
                for v in ring:
                    v.co.x += c.x
                    v.co.y += c.y
            box(cm, s - 0.8, s + 0.8, n - out * 0.1, n + out * 1.7, COLTOP, ATTIC - 1.0, 0)
            box(cm, s - 0.75, s + 0.75, n - out * 0.1, n + out * 1.3, ATTIC, ATTIC + 1.6, 0)
            st = W3(s, n + out * 0.75, 0)
            fig = [(0.42, ATTIC + 1.6), (0.48, ATTIC + 2.3), (0.40, ATTIC + 3.6), (0.30, ATTIC + 3.9), (0.20, ATTIC + 4.0),
                   (0.20, ATTIC + 4.15), (0.17, ATTIC + 4.45), (0.0, ATTIC + 4.55)]
            rings = pf.lathe(cm, fig, seg=10, mat=3)
            for ring in rings:
                for v in ring:
                    v.co.x += st.x
                    v.co.y += st.y
        # inscription panel, roundels over the side passages, the Constantinian frieze band
        box(cm, -5.6, 5.6, n - out * 0.2, n + out * 0.55, ATTIC + 1.1, H - 1.4, 3)
        for cs in (-SX, SX):
            box(cm, cs - 2.75, cs + 2.75, n - out * 0.1, n + out * 0.25, 8.8, 11.6, 2)
            for dx in (-1.25, 1.25):
                ctr = W3(cs + dx, n + out * 0.25, 10.2)
                for i in range(12):
                    a0, a1 = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12
                    p0 = ctr + Vector((math.cos(a0) * TX, math.cos(a0) * TY, math.sin(a0))) * 1.15
                    p1 = ctr + Vector((math.cos(a1) * TX, math.cos(a1) * TY, math.sin(a1))) * 1.15
                    e = Vector((NX, NY, 0)) * (out * 0.12)
                    quad(cm, p0, p1, p1 + e, p0 + e, 3)
                    try:
                        f = cm.faces.new([cm.verts.new(ctr + e), cm.verts.new(p0 + e), cm.verts.new(p1 + e)])
                        f.material_index = 0
                    except ValueError:
                        pass
            box(cm, cs - 2.75, cs + 2.75, n - out * 0.1, n + out * 0.3, 7.9, 8.75, 0)
    pf.mesh_obj("nb_arch_of_constantine", bm, M, smooth=False)
    o = pf.mesh_obj("nb_arch_of_constantine_orders", cm, M, smooth=False)
    o["pf_cantilever"] = 1
    return {}
