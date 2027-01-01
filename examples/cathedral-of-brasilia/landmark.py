"""Cathedral of Brasilia (Catedral Metropolitana Nossa Senhora Aparecida), Oscar Niemeyer, 1958 to 1970.
Column curve fitted to a front photo (cc_01) with the base 70 m across; the cross then comes out 12 m tall, as published.
Bell tower, baptistery and pool places from OpenStreetMap. Compass bearings: 0 = north, 90 = east."""
import bmesh, bpy, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

C = (1.4, -1.4)                      # centre of the 16 columns (mean of the mapped column outlines)
COL0, STEP = 6.3, 22.5               # compass bearing of the first column, from the mapped outlines
ENTRY = 17.55                        # the entrance ramp: the gap between two columns that faces the Esplanade
BELL, BAPT = (-22.5, 47.0), (59.6, 22.4)
TIP, CROSS_TOP = 35.1, 47.4
KEEP_OUT = [(C[0], C[1], 62.0), (BAPT[0], BAPT[1], 13.0), (BELL[0], BELL[1], 11.0)]

# outer face of a column: (height, radius), read off cc_01
PROF = [(0.0, 35.0), (1.0, 33.4), (3.0, 30.6), (5.0, 28.0), (8.0, 23.9), (10.0, 20.6), (12.5, 17.5), (15.0, 15.0), (17.0, 13.3), (19.0, 11.9),
        (22.0, 10.4), (25.0, 9.9), (28.0, 10.35), (31.0, 11.35), (33.0, 12.1), (TIP, 13.0)]
WIDE = [(0.0, 1.35), (3.0, 1.9), (10.0, 2.7), (15.0, 3.2), (19.0, 3.6), (23.0, 3.75), (27.0, 2.8), (29.0, 2.0), (31.0, 1.35), (33.0, 0.72), (TIP, 0.1)]   # along the ring
DEEP = [(0.0, 0.8), (5.0, 1.8), (15.0, 2.6), (23.0, 3.0), (28.0, 2.0), (31.0, 1.15), (33.0, 0.65), (TIP, 0.1)]                                               # toward the centre
ZS = [0, .5, 1, 1.75, 2.5, 3.5, 4.5, 5.5, 6.5, 8, 9, 10, 11.2, 12.5, 13.7, 15, 16, 17, 18, 19, 20.5, 22, 23.5, 25, 26.5, 28, 29.5, 31, 32, 33, 34, TIP]


def at(r, b, z=0.0):
    """A point r metres from the centre on compass bearing b."""
    return V((C[0] + r * math.sin(math.radians(b)), C[1] + r * math.cos(math.radians(b)), z))


def glass_r(z):
    return lerp(PROF, z) - 0.55 * lerp(DEEP, z)


def columns(white):
    for k in range(16):
        b = COL0 + STEP * k
        out, side = at(1, b) - at(0, b), at(1, b + 90) - at(0, b)
        rings = []
        for z in ZS:
            r, w, d = lerp(PROF, z), lerp(WIDE, z), lerp(DEEP, z)
            sect = [(0.16 * w, 0.0), (0.0, -0.5 * w), (-d, -0.22 * w), (-d, 0.22 * w), (0.0, 0.5 * w)]      # (radial from the face, along the ring): a sharp ridge outside
            rings.append([at(r + a, b, z) + side * t for a, t in sect])
        bm = bmesh.new()
        loft(bm, rings, 0, True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        o = pf.mesh_obj("column_%02d" % k, bm, [white])
        for e in o.data.edges:                      # smooth along the curve, sharp along the five arrises
            a, b = e.vertices
            if a % 5 == b % 5 or min(a, b) >= 5 * (len(ZS) - 1) or max(a, b) < 5:
                e.use_edge_sharp = True


def wave(k, s, z):
    """Peretti's slow waves of colour: 0 clear, 1 blue, 2 green, 3 amber brown."""
    p = k + s
    f = math.sin(p * 1.55 + z * 0.42 + 1.4 * math.sin(z * 0.23 + p * 0.5)) + 0.55 * math.sin(p * 3.1 - z * 0.25 + 1.0)
    if f > 0.72:
        return 1
    if f > 0.28:
        return 2
    if f < -1.22:
        return 3
    return 0


def glass():
    night = (("cath_glass_clear", (0.12, 0.13, 0.14), (1.0, 0.76, 0.42), 0.36), ("cath_glass_blue", (0.022, 0.05, 0.13), (0.06, 0.22, 1.0), 0.6),
             ("cath_glass_green", (0.035, 0.085, 0.085), (0.04, 0.75, 0.45), 0.36), ("cath_glass_brown", (0.115, 0.115, 0.10), (1.0, 0.45, 0.10), 0.36))
    mats = [mat(n, c, 0.14, 0.35, glow, k) for n, c, glow, k in night]
    rib = mat("cath_rib", (0.33, 0.35, 0.36), 0.5)
    pf.viewer_wire(rib, 0.05)
    zz = []                                  # rows, closer where the face runs flat near the ground
    z = 0.25
    while z < 28.6:
        zz.append(z)
        dr = abs(lerp(PROF, z + 0.5) - lerp(PROF, z)) * 2
        z += 0.85 / math.hypot(1.0, dr)
    zz.append(28.6)
    NS = 14
    for k in range(16):
        b0, b1 = COL0 + STEP * k, COL0 + STEP * (k + 1)

        def P(s, z, off=0.0):
            # s runs 0 to 1 between the two column faces, not between their centres: the pane ends just inside each column
            e = (0.346 * lerp(WIDE, z) + 0.05) / (2 * glass_r(z) * math.sin(math.radians(STEP / 2)))
            p = at(glass_r(z), b0, z).lerp(at(glass_r(z), b1, z), e + s * (1 - 2 * e))
            if off:
                slope = (glass_r(z + 0.4) - glass_r(z - 0.2)) / 0.6
                n = at(1, (b0 + b1) / 2) - at(0, b0)
                n.z = -slope
                p = p + n.normalized() * off
            return p
        bm = bmesh.new()
        R = [[bm.verts.new(P(i / NS, z)) for i in range(NS + 1)] for z in zz]
        for j in range(len(zz) - 1):
            for i in range(NS):
                f = bm.faces.new((R[j][i], R[j][i + 1], R[j + 1][i + 1], R[j + 1][i]))
                f.material_index = wave(k, (i + 0.5) / NS, (zz[j] + zz[j + 1]) / 2)
        pf.mesh_obj("glass_%02d" % k, bm, mats)
        bm = bmesh.new()
        for i in range(1, 9):                                      # fine uprights
            for a, c in zip(zz[::2], zz[2::2]):
                prism(bm, P(i / 9, a, 0.17), P(i / 9, c, 0.17), 0.04, n=3)
        for j in range(2, len(zz) - 1, 2):                         # the scalloped cross ribs of the panes
            for i in range(9):
                a, c = (i + 0.012) / 9, (i + 0.988) / 9
                m = (a + c) / 2
                zm = zz[j] - 0.34 * (zz[j] - zz[j - 2])
                prism(bm, P(a, zz[j], 0.07), P(m, zm, 0.07), 0.04, n=3)
                prism(bm, P(m, zm, 0.07), P(c, zz[j], 0.07), 0.04, n=3)
        pf.mesh_obj("ribs_%02d" % k, bm, [rib])


def crown(white, metal, dark):
    bm = bmesh.new()
    lathe(bm, [(8.9, 28.3), (8.9, 29.6), (7.7, 29.6), (7.7, 28.3), (8.9, 28.3)], C[0], C[1], 64, 0, False)
    lathe(bm, [(7.75, 29.2), (3.0, 30.0), (0.02, 30.3)], C[0], C[1], 32, 0, True)
    for k in range(16):                                            # short arms tie the ring to each column
        b = COL0 + STEP * k
        prism(bm, at(8.7, b, 28.9), at(lerp(PROF, 28.9) - 1.5, b, 28.9), 0.35, n=6, cap=True)
    pf.mesh_obj("crown_ring", bm, [white])
    bm = bmesh.new()
    face = at(1, ENTRY + 90) - at(0, ENTRY)                        # the cross is broadside to the entrance
    o = at(0, 0, 44.3)
    prism(bm, at(0, 0, 30.0), at(0, 0, CROSS_TOP), 0.26, 0.18, n=8, cap=True)
    for q in (-1, 1):
        prism(bm, o + face * (0.21 * q), o + face * (4.4 * q), 0.11, n=6, cap=True)
    thick = at(1, ENTRY) - at(0, ENTRY)
    star = []                                                      # one flat star of twelve rays
    for i in range(32):
        a = math.tau * i / 32
        r = (1.7 if i % 8 else 0.4) if i % 2 == 0 else 0.4
        star.append(o + face * (r * math.cos(a)) + V((0, 0, r * math.sin(a))))
    loft(bm, [[q + thick * d for q in star] for d in (0.24, 0.30)], 0)
    for b in (ENTRY + 45, ENTRY + 135, ENTRY + 225, ENTRY + 315):
        prism(bm, at(0.31, b, 35.9), at(7.8, b, 29.4), 0.04, n=3)
    pf.viewer_wire(metal, 0.12)
    pf.mesh_obj("cross", bm, [metal])


def grounds(white):
    ledge = mat("cath_ledge", (0.20, 0.19, 0.17), 0.85)
    water = mat("cath_pool", (0.008, 0.028, 0.035), 0.04, 0.2)
    kerb = mat("cath_kerb", (0.55, 0.52, 0.46), 0.8)
    bm = bmesh.new()                                               # the ring pool, 12 m wide, round the column feet
    lathe(bm, [(44.0, 0.17), (31.5, 0.17)], C[0], C[1], 128, 0, False)
    pf.mesh_obj("cathedral_pool", bm, [water], smooth=False)
    bm = bmesh.new()
    lathe(bm, [(44.0, 0.0), (44.0, 0.38), (44.8, 0.38), (44.8, 0.0)], C[0], C[1], 128, 0, False)
    lathe(bm, [(31.7, 0.0), (31.7, 0.30), (32.9, 0.30)], C[0], C[1], 128, 0, False)
    for k in range(16):                                            # a footing under each column, and its floodlight
        b = COL0 + STEP * k
        loft(bm, [[at(r, b + a, z) for r, a in ((33.2, -1.1), (36.0, -0.9), (36.0, 0.9), (33.2, 1.1))] for z in (0.0, 0.34)], 0)
    pf.mesh_obj("pool_rim", bm, [kerb], smooth=False)
    lamp = mat("cath_flood", (0.16, 0.16, 0.15), 0.4, 0.5, (1.0, 0.92, 0.75), 2.5)
    bm = bmesh.new()
    for k in range(16):
        b = COL0 + STEP * k + 5.0
        loft(bm, [[at(r, b + a, z) for r, a in ((35.7, -0.28), (36.2, -0.28), (36.2, 0.28), (35.7, 0.28))] for z in (0.17, 0.42)], 0)
    pf.mesh_obj("flood_lamps", bm, [lamp])
    return ledge, kerb


def local(t, s, z=0.0):
    """Entrance frame: t metres out from the centre along the ramp, s to the visitor's left as they walk in."""
    return at(t, ENTRY, z) + (at(1, ENTRY + 90) - at(0, ENTRY)) * s


def slab(bm, pts, z0, z1, m=0):
    loft(bm, [[local(t, s, z) for t, s in pts] for z in (z0, z1)], m)


def square(kerb):
    """The paved square before the entrance, its strips of grass, and the dark ramp."""
    pave = mat("cath_paving", (0.40, 0.30, 0.215), 0.9)
    grass = mat("cath_grass_strip", (0.13, 0.14, 0.055), 0.95)
    bm = bmesh.new()
    slab(bm, [(44.8, -46), (104, -46), (104, 46), (44.8, 46)], 0.0, 0.16, 0)
    for s in range(-42, 44, 6):                                    # grass joints running toward the door
        if abs(s) > 5:
            slab(bm, [(45.5, s - 0.16), (103, s - 0.16), (103, s + 0.16), (45.5, s + 0.16)], 0.16, 0.18, 1)
    for t in (58, 72, 86, 100):
        for a, c in ((-46, -6), (6, 46)):
            slab(bm, [(t, a), (t + 0.3, a), (t + 0.3, c), (t, c)], 0.16, 0.185, 1)
    pf.mesh_obj("square", bm, [pave, grass])
    bm = bmesh.new()                                               # paving ring outside the pool
    lathe(bm, [(49.5, 0.0), (49.5, 0.14), (44.8, 0.14)], C[0], C[1], 128, 0, False)
    pf.mesh_obj("square_ring", bm, [pave], smooth=False)
    shades = [mat("cath_ramp%d" % i, (v, v * 0.98, v * 0.95), 0.7) for i, v in enumerate((0.10, 0.07, 0.045, 0.025, 0.010, 0.003))]
    bm = bmesh.new()                                               # the ramp: flat ground cannot be cut, so it darkens toward the door
    for i in range(6):
        t1, t0 = 66 - i * 3.6, 66 - (i + 1) * 3.6
        slab(bm, [(t0, -3.6), (t1, -3.6), (t1, 3.6), (t0, 3.6)], 0.0, 0.20 + 0.004 * i, i)
    pf.mesh_obj("ramp_floor", bm, shades)
    wall = mat("cath_granite", (0.018, 0.018, 0.02), 0.35)
    stone = mat("cath_bench", (0.27, 0.26, 0.235), 0.85)
    bm = bmesh.new()
    for s in (-1, 1):
        slab(bm, [(44.0, s * 3.6), (64.5, s * 3.6), (64.5, s * 4.1), (44.0, s * 4.1)], 0.0, 0.72, 0)
        slab(bm, [(43.6, s * 3.45), (65.5, s * 3.45), (65.5, s * 5.1), (43.6, s * 5.1)], 0.72, 1.02, 1)
    slab(bm, [(43.9, -3.5), (44.5, -3.5), (44.5, 3.5), (43.9, 3.5)], 0.0, 0.95, 0)
    slab(bm, [(43.0, -5.1), (45.0, -5.1), (45.0, 5.1), (43.0, 5.1)], 0.95, 1.2, 1)
    slab(bm, [(46.0, -8.2), (46.5, -8.2), (46.5, -6.6), (46.0, -6.6)], 0.16, 2.4, 1)      # the stone with the inscription
    pf.mesh_obj("ramp_walls", bm, [wall, stone])


def evangelists():
    """Four slim robed bronze figures, 3 m: three on the visitor's left, John alone on the right."""
    bronze = mat("cath_bronze", (0.085, 0.12, 0.095), 0.38, 0.65)
    for n, (t, q) in enumerate(((66, 10.5), (77, 10.5), (88, 10.5), (71, -10.5))):
        p = local(t, q)
        side = at(1, ENTRY + 90) - at(0, ENTRY)
        face = -side if q > 0 else side                      # toward the walk
        across = at(1, ENTRY) - at(0, ENTRY)
        bm = bmesh.new()
        box(bm, p.x - 0.55, p.y - 0.55, p.x + 0.55, p.y + 0.55, 0.15, 0.36)
        rings = []
        for z, a, b in ((0.36, 0.34, 0.42), (1.2, 0.24, 0.30), (2.0, 0.20, 0.27), (2.55, 0.23, 0.40), (2.74, 0.17, 0.34), (2.82, 0.10, 0.12)):
            rings.append([p + face * (a * math.cos(math.tau * i / 10)) + across * (b * math.sin(math.tau * i / 10)) + V((0, 0, z)) for i in range(10)])
        loft(bm, rings, 0, True)
        lathe(bm, [(0.09, 2.8), (0.10, 2.9), (0.19, 3.04), (0.18, 3.20), (0.03, 3.33)], p.x, p.y, 10, 0, True)
        prism(bm, p + across * 0.36 + V((0, 0, 2.55)), p + across * 0.42 + V((0, 0, 1.95)), 0.085, 0.07, n=6, cap=True)
        prism(bm, p + across * 0.42 + V((0, 0, 1.95)), p + face * 0.55 + across * 0.22 + V((0, 0, 2.15)), 0.07, 0.05, n=6, cap=True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        pf.mesh_obj("evangelist_%d" % n, bm, [bronze])


def bell_tower(white):
    """20 m: a three-finned concrete stem and a comb of five teeth with four bells."""
    bx, by = BELL
    fin = [(0.0, 7.6), (0.7, 6.0), (1.5, 4.6), (3.0, 3.0), (5.0, 1.75), (8.0, 0.95), (11.0, 0.62), (14.0, 0.56), (16.9, 0.70)]
    rings = []
    for z, R in fin:
        pts = []
        for k in range(3):
            a = math.radians(-42 + 120 * k)
            side = V((-math.sin(a), math.cos(a), 0))
            tip = V((bx + R * math.cos(a), by + R * math.sin(a), z))
            mid = a + math.pi / 3
            inner = max(0.48, 0.17 * R)
            pts += [tip - side * 0.16, tip + side * 0.16, V((bx + inner * math.cos(mid), by + inner * math.sin(mid), z))]
        rings.append(pts)
    bm = bmesh.new()
    loft(bm, rings, 0, False)
    pf.mesh_obj("belltower_stem", bm, [white])
    bear = ENTRY + 90
    bm = bmesh.new()
    box(bm, -1.8, -7.0, 1.8, 7.0, 16.7, 17.75)
    for y in (-6.7, -3.35, 0.0, 3.35, 6.7):                        # teeth: U-shaped in side view, as in cc_04
        pts = [(-1.8, 17.7), (1.8, 17.7), (1.8, 20.0), (1.25, 20.0)] + [(1.25 * math.cos(math.pi * i / 8), 20.0 - 1.5 * math.sin(math.pi * i / 8)) for i in range(1, 8)] + [(-1.25, 20.0), (-1.8, 20.0)]
        loft(bm, [[V((x, y + d, z)) for x, z in pts] for d in (-0.34, 0.34)], 0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    done("belltower_comb", bm, [white], bear, BELL)["pf_cantilever"] = True
    bronze = mat("cath_bell", (0.06, 0.042, 0.022), 0.38, 0.85)
    bm = bmesh.new()
    for y, k in zip((-5.02, -1.67, 1.67, 5.02), (0.85, 1.02, 1.2, 1.38)):
        lathe(bm, [(0.95 * k, 17.9), (0.80 * k, 18.05), (0.62 * k, 18.45), (0.52 * k, 19.1), (0.38 * k, 19.45), (0.05, 19.55)], 0.0, y, 20, 0, True)
        prism(bm, V((0, y, 19.5)), V((0, y, 19.85)), 0.12, n=6)
        prism(bm, V((0, y - 1.5, 19.8)), V((0, y + 1.5, 19.8)), 0.09, n=6, cap=True)
    done("belltower_bells", bm, [bronze], bear, BELL)


def baptistery(white):
    bm = bmesh.new()
    rings = []
    for i in range(13):
        a = math.pi / 2 * i / 12
        k, z = max(0.03, math.cos(a)), 5.6 * math.sin(a)
        rings.append([V((BAPT[0] + k * 10.6 * math.cos(t) * (1 + 0.07 * math.cos(t)), BAPT[1] + k * 9.6 * math.sin(t), z)) for t in [math.tau * j / 48 for j in range(48)]])
    loft(bm, rings, 0, True)
    pf.mesh_obj("baptistery", bm, [white])
    base = mat("cath_bapt_base", (0.13, 0.125, 0.115), 0.8)
    bm = bmesh.new()
    loft(bm, [[V((BAPT[0] + k * 10.6 * math.cos(t) * (1 + 0.07 * math.cos(t)), BAPT[1] + k * 9.6 * math.sin(t), z)) for t in [math.tau * j / 48 for j in range(48)]]
              for k, z in ((1.005, 0.0), (1.04, 0.0), (1.04, 0.45), (1.005, 0.45))], 0, False, False)
    pf.mesh_obj("baptistery_base", bm, [base])


def build(mp):
    white = mat("cath_white", (0.90, 0.89, 0.85), 0.55, 0.0, (1.0, 0.91, 0.76), 0.72)
    soft = mat("cath_white_soft", (0.76, 0.75, 0.71), 0.6, 0.0, (1.0, 0.87, 0.66), 0.42)
    metal = mat("cath_steel", (0.22, 0.23, 0.24), 0.35, 0.8)
    dark = mat("cath_dark", (0.02, 0.02, 0.025), 0.6)
    columns(white)
    glass()
    crown(white, metal, dark)
    ledge, kerb = grounds(white)
    square(kerb)
    evangelists()
    bell_tower(soft)
    baptistery(soft)
    # the mapped service cuttings under the square are sunken in real life: no cars or people on them
    mp.roads[:] = [r for r in mp.roads if not (r["k"] in ("service", "footway") and min(math.hypot(x - C[0], y - C[1]) for x, y in r["p"]) < 70)]
    pf.walk([tuple(local(52, -30, 0.17)), tuple(local(52, -8, 0.17)), tuple(local(70, -6, 0.17)), tuple(local(100, -6, 0.17))], people=14, width=3.0)
    pf.walk([tuple(local(98, 30, 0.17)), tuple(local(60, 22, 0.17)), tuple(local(55, 6, 0.17))], people=10, width=3.0)
    for o in bpy.data.objects:                                    # every closed part faces outward
        if o.type == "MESH" and o.name.startswith(("square", "ramp_", "flood_", "pool_rim", "cross")):
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            bm.to_mesh(o.data)
            bm.free()
    return {"height": CROSS_TOP, "measures": {"base_diameter": 2 * PROF[0][1], "cross_height": CROSS_TOP - TIP, "bell_height": 20.0, "pool_width": 44.0 - 32.0}}
