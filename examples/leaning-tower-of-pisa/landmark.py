"""Leaning Tower of Pisa (Torre di Pisa). Dimensions and notes in RESEARCH.md."""
import math, os, sys
import bmesh
from mathutils import Vector
import pf_core as pf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town                      # the old town, drawn as Pisa (see town.py); installs before the city is built
town.install()

KEEP_OUT = [(0, 0, 14.5)]

TOP_H = 56.67          # exact published height on the north (high) side
BASE_R = 7.742         # 15.484 m outer diameter at base
BELFRY_R = 5.85        # narrower 8th-floor bell chamber (~11.7 m diameter)

# Piecewise tilt along the tower axis (in degrees toward -Y / south):
# Lower stories lean ~4.15 deg; upper galleries slightly less (~3.80 deg) from medieval
# attempts to correct the tilt; the 8th-floor belfry (1360-1372) leans noticeably less (~2.2 deg).
SEGS = [
    (0.0, 23.0, math.radians(4.15)),
    (23.0, 47.2, math.radians(3.80)),
    (47.2, 60.0, math.radians(2.20)),
]


def _axis_frame(s):
    """Return (center_y, center_z, tilt_rad) at distance s along the tower axis."""
    cy, cz = 0.0, 0.0
    if s < 0.0:
        th = SEGS[0][2]
        return -s * math.sin(th), s * math.cos(th), th
    for s0, s1, th in SEGS:
        if s <= s1:
            ds = s - s0
            cy -= ds * math.sin(th)
            cz += ds * math.cos(th)
            return cy, cz, th
        ds = s1 - s0
        cy -= ds * math.sin(th)
        cz += ds * math.cos(th)
    th = SEGS[-1][2]
    ds = s - SEGS[-1][1]
    return cy - ds * math.sin(th), cz + ds * math.cos(th), th


def _pt(x, y, s):
    """Map local tower coordinates (x east, y north, s along axis) to world (X, Y, Z).
    Tilts the local frame around the X axis toward -Y by tilt_rad(s)."""
    cy, cz, th = _axis_frame(s)
    ct, st = math.cos(th), math.sin(th)
    # Local +y (north) tilts upward by +sin(th) when the axis leans toward -y (south)
    wy = cy + y * ct
    wz = cz + y * st
    return (x, wy, wz)


def _solve_top_s():
    """Find axis coordinate s_top so the highest north rim point of the belfry equals TOP_H."""
    lo, hi = 54.0, 58.5
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        # Highest point is on north rim (+y = BELFRY_R + 0.22)
        z = _pt(0.0, BELFRY_R + 0.22, mid)[2]
        if z < TOP_H:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _add_ring_tube(bm, r0, r1, s0, s1, segs, mat, cap_bot=False, cap_top=False):
    """Add a tapered/cylindrical tube in tower local frame between s0 and s1."""
    v0 = [bm.verts.new(_pt(r0 * math.cos(2 * math.pi * i / segs),
                           r0 * math.sin(2 * math.pi * i / segs), s0)) for i in range(segs)]
    v1 = [bm.verts.new(_pt(r1 * math.cos(2 * math.pi * i / segs),
                           r1 * math.sin(2 * math.pi * i / segs), s1)) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((v0[i], v0[j], v1[j], v1[i])).material_index = mat
    if cap_bot:
        bm.faces.new(v0[::-1]).material_index = mat
    if cap_top:
        bm.faces.new(v1).material_index = mat


def _add_annulus(bm, r_in, r_out, s, segs, mat, up=True):
    """Add a flat horizontal ring (floor/cornice) at axis height s."""
    vi = [bm.verts.new(_pt(r_in * math.cos(2 * math.pi * i / segs),
                           r_in * math.sin(2 * math.pi * i / segs), s)) for i in range(segs)]
    vo = [bm.verts.new(_pt(r_out * math.cos(2 * math.pi * i / segs),
                           r_out * math.sin(2 * math.pi * i / segs), s)) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        f = (vi[i], vo[i], vo[j], vi[j]) if up else (vi[i], vi[j], vo[j], vo[i])
        bm.faces.new(f).material_index = mat


def _add_column(bm, ang, rc, s0, s1, col_r, mat_shaft, mat_cap, segs=8):
    """Add a circular marble column with base plinth and flared capital in tower local frame."""
    cx, cy = rc * math.cos(ang), rc * math.sin(ang)
    h = s1 - s0
    levels = [
        (s0, col_r * 1.38, mat_cap),
        (s0 + 0.18, col_r * 1.38, mat_cap),
        (s0 + 0.24, col_r * 1.05, mat_shaft),
        (s1 - 0.36, col_r * 0.94, mat_shaft),
        (s1 - 0.28, col_r * 1.18, mat_cap),
        (s1 - 0.08, col_r * 1.42, mat_cap),
        (s1, col_r * 1.42, mat_cap),
    ]
    rings = []
    for s, r, _ in levels:
        ring = [bm.verts.new(_pt(cx + r * math.cos(2 * math.pi * k / segs),
                                 cy + r * math.sin(2 * math.pi * k / segs), s)) for k in range(segs)]
        rings.append(ring)
    for idx in range(len(levels) - 1):
        m = levels[idx][2]
        r_a, r_b = rings[idx], rings[idx + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((r_a[k], r_a[kn], r_b[kn], r_b[k])).material_index = m


def _add_arcade_band(bm, n_arches, r_in, r_out, s_spring, s_top, arch_rise, mat_front, mat_soffit, steps=6):
    """Build a ring of semicircular arches (spandrel + curved soffit) around the cylinder."""
    da = 2.0 * math.pi / n_arches
    for i in range(n_arches):
        a0 = i * da
        # Arch spans from 12% to 88% of each bay; piers occupy the outer 12% on each side
        a_start = a0 + da * 0.10
        a_end = a0 + da * 0.90
        # Build spandrel segments from a_start to a_end
        out_bot, out_top, in_bot, in_top = [], [], [], []
        for k in range(steps + 1):
            u = k / steps
            a = a_start + (a_end - a_start) * u
            # Semicircular arch profile: sin(pi * u)
            s_arch = s_spring + arch_rise * math.sin(math.pi * u)
            ca, sa = math.cos(a), math.sin(a)
            out_bot.append(bm.verts.new(_pt(r_out * ca, r_out * sa, s_arch)))
            out_top.append(bm.verts.new(_pt(r_out * ca, r_out * sa, s_top)))
            in_bot.append(bm.verts.new(_pt(r_in * ca, r_in * sa, s_arch)))
            in_top.append(bm.verts.new(_pt(r_in * ca, r_in * sa, s_top)))
        for k in range(steps):
            # Outer spandrel face
            bm.faces.new((out_bot[k], out_bot[k + 1], out_top[k + 1], out_top[k])).material_index = mat_front
            # Inner spandrel face
            bm.faces.new((in_bot[k + 1], in_bot[k], in_top[k], in_top[k + 1])).material_index = mat_soffit
            # Arch underside (soffit)
            bm.faces.new((in_bot[k], in_bot[k + 1], out_bot[k + 1], out_bot[k])).material_index = mat_soffit
            # Top cap
            bm.faces.new((out_top[k], out_top[k + 1], in_top[k + 1], in_top[k])).material_index = mat_front
        # Pier filler between arches (from a_end of arch i to a_start of arch i+1)
        a_next = (i + 1) * da + da * 0.10
        ca0, sa0 = math.cos(a_end), math.sin(a_end)
        ca1, sa1 = math.cos(a_next), math.sin(a_next)
        ob0 = bm.verts.new(_pt(r_out * ca0, r_out * sa0, s_spring))
        ob1 = bm.verts.new(_pt(r_out * ca1, r_out * sa1, s_spring))
        ot0 = bm.verts.new(_pt(r_out * ca0, r_out * sa0, s_top))
        ot1 = bm.verts.new(_pt(r_out * ca1, r_out * sa1, s_top))
        ib0 = bm.verts.new(_pt(r_in * ca0, r_in * sa0, s_spring))
        ib1 = bm.verts.new(_pt(r_in * ca1, r_in * sa1, s_spring))
        it0 = bm.verts.new(_pt(r_in * ca0, r_in * sa0, s_top))
        it1 = bm.verts.new(_pt(r_in * ca1, r_in * sa1, s_top))
        bm.faces.new((ob0, ob1, ot1, ot0)).material_index = mat_front
        bm.faces.new((ib1, ib0, it0, it1)).material_index = mat_soffit
        bm.faces.new((ib0, ib1, ob1, ob0)).material_index = mat_soffit
        bm.faces.new((ot0, ot1, it1, it0)).material_index = mat_front


def _add_cornice(bm, r_in, r_out, s0, h, segs, mat_main, mat_trim):
    """Add a stepped Tuscan cornice / gallery floor slab."""
    _add_annulus(bm, r_in, r_out, s0, segs, mat_trim, up=False)
    _add_ring_tube(bm, r_out, r_out + 0.14, s0, s0 + h * 0.45, segs, mat_trim)
    _add_ring_tube(bm, r_out + 0.14, r_out + 0.18, s0 + h * 0.45, s0 + h, segs, mat_main)
    _add_annulus(bm, r_in, r_out + 0.18, s0 + h, segs, mat_main, up=True)


def _add_bell(bm, ang, r_bell, s_hang, scale, mat_bronze):
    """Add a recognizable bronze church bell suspended in a belfry arch."""
    cx, cy = r_bell * math.cos(ang), r_bell * math.sin(ang)
    profile = [
        (0.0, 0.16),
        (-0.22, 0.24),
        (-0.65, 0.34),
        (-0.98, 0.56),
        (-1.12, 0.64),
        (-1.12, 0.54),
        (-0.25, 0.18),
    ]
    segs = 10
    rings = []
    for ds, r in profile:
        rr = r * scale
        ss = s_hang + ds * scale
        rings.append([bm.verts.new(_pt(cx + rr * math.cos(2 * math.pi * k / segs),
                                       cy + rr * math.sin(2 * math.pi * k / segs), ss)) for k in range(segs)])
    for i in range(len(rings) - 1):
        ra, rb = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((ra[k], ra[kn], rb[kn], rb[k])).material_index = mat_bronze


def _add_bell_beam(bm, ang, r_b, s_hang, mat):
    """Oak headstock the bell hangs from: a beam across the bay, ends sunk into the arcade spandrels either side."""
    half = math.radians(11.0)
    w = 0.07
    pts = []
    for sign in (-1, 1):
        a = ang + sign * half
        for dr in (-w, w):
            for ds in (-0.03, 0.13):
                pts.append(bm.verts.new(_pt((r_b + dr) * math.cos(a), (r_b + dr) * math.sin(a), s_hang + ds)))
    # pts index: sign(0,1) * 4 + dr(0,1) * 2 + ds(0,1)
    P = lambda sg, d, t: pts[sg * 4 + d * 2 + t]
    quads = [
        (P(0, 0, 0), P(0, 1, 0), P(0, 1, 1), P(0, 0, 1)),
        (P(1, 0, 0), P(1, 0, 1), P(1, 1, 1), P(1, 1, 0)),
        (P(0, 0, 0), P(0, 0, 1), P(1, 0, 1), P(1, 0, 0)),
        (P(0, 1, 0), P(1, 1, 0), P(1, 1, 1), P(0, 1, 1)),
        (P(0, 0, 1), P(0, 1, 1), P(1, 1, 1), P(1, 0, 1)),
        (P(0, 0, 0), P(1, 0, 0), P(1, 1, 0), P(0, 1, 0)),
    ]
    for q in quads:
        bm.faces.new(q).material_index = mat


def build(mp):
    # Authentic San Giuliano white/warm cream marble, pale grey marble bands, shadowed limestone, dark bronze, basin stone
    mats = [
        pf.simple_mat("pisa_marble_white", (0.86, 0.82, 0.74), 0.52),      # 0: main warm white San Giuliano marble
        pf.simple_mat("pisa_marble_grey",  (0.60, 0.58, 0.54), 0.58),      # 1: subtle grey marble horizontal bands & lozenges
        pf.simple_mat("pisa_marble_warm",  (0.78, 0.72, 0.61), 0.60),      # 2: weathered limestone / cornices / capitals
        pf.simple_mat("pisa_shadow_core",  (0.42, 0.39, 0.35), 0.78),      # 3: recessed arcade shadow & inner core
        pf.simple_mat("pisa_bronze",       (0.14, 0.11, 0.07), 0.36, 0.75),# 4: historic bronze bells & portal door
        pf.simple_mat("pisa_basin_stone",  (0.56, 0.54, 0.50), 0.74),      # 5: catino sunken basin & paving
        pf.simple_mat("pisa_iron",         (0.12, 0.12, 0.13), 0.45, 0.65),# 6: top gallery safety rail
    ]
    # Warm amber architectural uplighting at night (stays below bloom threshold so every arch stays crisp)
    pf.viewer_emission(mats[0], (1.0, 0.80, 0.50), 0.16)
    pf.viewer_emission(mats[1], (1.0, 0.78, 0.48), 0.10)
    pf.viewer_emission(mats[2], (1.0, 0.78, 0.46), 0.13)
    pf.viewer_emission(mats[3], (1.0, 0.72, 0.40), 0.04)

    s_top = _solve_top_s()

    # ------------------------------------------------------------------ 1. Main Shaft (Stories 1-7)
    bm = bmesh.new()
    segs = 60

    # Ground-floor cylinder (Story 1: s = -0.25 to 10.6 m) with subtle horizontal grey marble stripes
    s1_bands = [
        (-0.25, 0.6, 2), (0.6, 2.2, 0), (2.2, 2.55, 1), (2.55, 4.4, 0),
        (4.4, 4.75, 1), (4.75, 6.8, 0), (6.8, 7.15, 1), (7.15, 9.6, 0), (9.6, 10.6, 2),
    ]
    for sa, sb, m in s1_bands:
        _add_ring_tube(bm, BASE_R, BASE_R, sa, sb, segs, m)

    # Story 1 blind arcade: 15 engaged half-columns + 15 blind arches + Pisan lozenge reliefs
    n1 = 15
    for i in range(n1):
        ang = (i + 0.5) * 2.0 * math.pi / n1
        _add_column(bm, ang, BASE_R + 0.17, -0.2, 7.8, 0.28, 0, 2, segs=8)
    _add_arcade_band(bm, n1, BASE_R - 0.04, BASE_R + 0.24, 7.75, 10.45, 1.35, 0, 3, steps=6)

    # Entrance portal on the west-southwest side (dark bronze door recessed into Story 1)
    ang_door = math.radians(205)
    cd, sd = math.cos(ang_door), math.sin(ang_door)
    tx, ty = -sd, cd
    dw, dh = 1.15, 3.6
    r_d = BASE_R + 0.14
    v_door = [
        bm.verts.new(_pt(r_d * cd - dw * tx, r_d * sd - dw * ty, 0.0)),
        bm.verts.new(_pt(r_d * cd + dw * tx, r_d * sd + dw * ty, 0.0)),
        bm.verts.new(_pt(r_d * cd + dw * tx, r_d * sd + dw * ty, dh)),
        bm.verts.new(_pt(r_d * cd - dw * tx, r_d * sd - dw * ty, dh)),
    ]
    bm.faces.new(v_door).material_index = 4

    # Heavy cornice at top of Story 1
    _add_cornice(bm, BASE_R + 0.02, BASE_R + 0.12, 10.48, 0.62, segs, 0, 2)

    # Stories 2-7: 6 open colonnade galleries (30 columns + 30 arches each!)
    s_cur = 11.10
    story_h = 6.02
    for st in range(6):
        s_next = s_cur + story_h
        r_core = 5.95 - st * 0.035
        r_col = BASE_R - 0.26 - st * 0.025
        r_outer = BASE_R - 0.06 - st * 0.025

        # Inner cylindrical core wall with subtle alternating white/grey bands
        mid1 = s_cur + story_h * 0.34
        mid2 = s_cur + story_h * 0.42
        mid3 = s_cur + story_h * 0.72
        mid4 = s_cur + story_h * 0.80
        _add_ring_tube(bm, r_core, r_core, s_cur, mid1, 48, 3)
        _add_ring_tube(bm, r_core, r_core, mid1, mid2, 48, 1)
        _add_ring_tube(bm, r_core, r_core, mid2, mid3, 48, 3)
        _add_ring_tube(bm, r_core, r_core, mid3, mid4, 48, 1)
        _add_ring_tube(bm, r_core, r_core, mid4, s_next, 48, 3)

        # 30 freestanding marble columns around the gallery
        n_col = 30
        col_top = s_cur + 4.05
        for i in range(n_col):
            ang = i * 2.0 * math.pi / n_col
            _add_column(bm, ang, r_col, s_cur, col_top, 0.165, 0, 2, segs=7)

        # 30 semicircular arches & spandrel wall above the columns
        _add_arcade_band(bm, n_col, r_col - 0.18, r_outer, col_top - 0.05, s_next - 0.48, 0.76, 0, 2, steps=5)

        # Gallery cornice & floor slab for the story above
        _add_cornice(bm, r_core + 0.03, r_outer + 0.04, s_next - 0.45, 0.45, segs, 0, 2)
        s_cur = s_next

    # Top of 7th-story terrace deck + subtle perimeter safety railing
    _add_annulus(bm, BELFRY_R + 0.05, BASE_R - 0.10, s_cur + 0.02, segs, 2, up=True)
    _add_ring_tube(bm, BASE_R - 0.22, BASE_R - 0.22, s_cur + 0.95, s_cur + 1.03, 48, 6)
    for i in range(30):
        ang = i * 2.0 * math.pi / 30
        _add_column(bm, ang, BASE_R - 0.22, s_cur, s_cur + 1.0, 0.035, 6, 6, segs=4)

    pf.mesh_obj("Pisa shaft", bm, mats)

    # ------------------------------------------------------------------ 2. Belfry / Bell Chamber (Story 8)
    bm = bmesh.new()
    s_b0 = s_cur + 0.05          # 3 cm above the terrace deck so the plinth touches nothing it would cross
    s_b_cornice = s_top - 1.05

    # Belfry plinth / base drum
    _add_ring_tube(bm, BELFRY_R + 0.12, BELFRY_R + 0.12, s_b0, s_b0 + 1.55, 48, 0)
    _add_ring_tube(bm, BELFRY_R - 0.65, BELFRY_R - 0.65, s_b0, s_b0 + 1.55, 48, 3)
    _add_annulus(bm, BELFRY_R - 0.65, BELFRY_R + 0.12, s_b0 + 1.55, 48, 2, up=True)

    # 12 massive arched belfry bays (alternating piers with engaged pilasters + wide arches)
    n_b = 12
    s_b_spring = s_b_cornice - 2.35
    for i in range(n_b):
        ang = i * 2.0 * math.pi / n_b
        # Engaged outer pilaster/column on each pier
        _add_column(bm, ang, BELFRY_R + 0.02, s_b0 + 1.58, s_b_spring, 0.24, 0, 2, segs=8)
        # Solid pier core between the arches
        da_p = math.radians(5.2)
        for sign in (-1, 1):
            a_l = ang - da_p
            a_r = ang + da_p
        cal, sal = math.cos(ang - da_p), math.sin(ang - da_p)
        car, sar = math.cos(ang + da_p), math.sin(ang + da_p)
        r_i, r_o = BELFRY_R - 0.72, BELFRY_R
        p0 = bm.verts.new(_pt(r_o * cal, r_o * sal, s_b0 + 1.58))
        p1 = bm.verts.new(_pt(r_o * car, r_o * sar, s_b0 + 1.58))
        p2 = bm.verts.new(_pt(r_o * car, r_o * sar, s_b_spring))
        p3 = bm.verts.new(_pt(r_o * cal, r_o * sal, s_b_spring))
        q0 = bm.verts.new(_pt(r_i * cal, r_i * sal, s_b0 + 1.58))
        q1 = bm.verts.new(_pt(r_i * car, r_i * sar, s_b0 + 1.58))
        q2 = bm.verts.new(_pt(r_i * car, r_i * sar, s_b_spring))
        q3 = bm.verts.new(_pt(r_i * cal, r_i * sar, s_b_spring))
        bm.faces.new((p0, p1, p2, p3)).material_index = 0
        bm.faces.new((q1, q0, q3, q2)).material_index = 3
        bm.faces.new((q0, p0, p3, q3)).material_index = 2
        bm.faces.new((p1, q1, q2, p2)).material_index = 2

    # 12 semicircular belfry arches
    _add_arcade_band(bm, n_b, BELFRY_R - 0.72, BELFRY_R + 0.05, s_b_spring, s_b_cornice, 1.35, 0, 2, steps=6)

    # Dark inner bell-chamber floor & recessed inner drum (open-air central well)
    _add_annulus(bm, 3.2, BELFRY_R - 0.65, s_b0 + 1.55, 48, 3, up=True)
    _add_ring_tube(bm, 3.2, 3.2, s_b0 + 0.02, s_b0 + 1.55, 48, 3, cap_bot=True)

    # 7 historic bronze bells suspended inside 7 of the 12 belfry bays
    bell_bays = [(0, 1.25), (2, 1.05), (4, 0.95), (5, 0.85), (7, 1.15), (9, 0.90), (11, 0.80)]
    for bay, sc in bell_bays:
        ang = (bay + 0.5) * 2.0 * math.pi / n_b
        _add_bell(bm, ang, BELFRY_R - 0.45, s_b_spring + 0.35, sc, 4)
        _add_bell_beam(bm, ang, BELFRY_R - 0.45, s_b_spring + 0.35, 4)

    # Belfry top cornice & stepped parapet reaching exact TOP_H (56.67 m on north rim)
    _add_cornice(bm, BELFRY_R - 0.75, BELFRY_R + 0.04, s_b_cornice + 0.03, 0.52, 48, 0, 2)
    _add_ring_tube(bm, BELFRY_R + 0.22, BELFRY_R + 0.22, s_b_cornice + 0.55, s_top, 48, 0)
    _add_ring_tube(bm, BELFRY_R - 0.45, BELFRY_R - 0.45, s_b_cornice + 0.55, s_top, 48, 2)
    _add_annulus(bm, BELFRY_R - 0.45, BELFRY_R + 0.22, s_top, 48, 0, up=True)

    pf.mesh_obj("Pisa belfry", bm, mats)

    # ------------------------------------------------------------------ 3. Catino (Sunken Stone Basin & Plaza Ring)
    bm = bmesh.new()
    segs_c = 64
    # Horizontal stone walkway ring & low marble curb around the sunken catino
    def _flat_annulus(r0, r1, z0, z1, m):
        v0 = [bm.verts.new((r0 * math.cos(2 * math.pi * i / segs_c), r0 * math.sin(2 * math.pi * i / segs_c), z0)) for i in range(segs_c)]
        v1 = [bm.verts.new((r1 * math.cos(2 * math.pi * i / segs_c), r1 * math.sin(2 * math.pi * i / segs_c), z1)) for i in range(segs_c)]
        for i in range(segs_c):
            j = (i + 1) % segs_c
            bm.faces.new((v0[i], v1[i], v1[j], v0[j])).material_index = m

    # The basin is a solid ring cut into 16 bays with 4 cm joints (pf inspect reads a closed hoop round the shaft
    # as a part that encloses it). Profile: floor, curb ramp, outer slope, then down and back under the floor.
    prof = [(BASE_R - 0.2, 0.04), (10.6, 0.04), (11.2, 0.42), (13.8, 0.10), (13.8, -0.78), (BASE_R - 0.2, -0.78)]
    mats_p = [5, 2, 5, 5, 5, 5]                       # material of the edge that starts at each profile point
    nb, steps = 16, 3
    for bay in range(nb):
        a0 = 2 * math.pi * bay / nb + 0.0015
        a1 = 2 * math.pi * (bay + 1) / nb - 0.0015
        ring = []
        for k in range(steps + 1):
            a = a0 + (a1 - a0) * k / steps
            ring.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in prof])
        for k in range(steps):
            for i in range(len(prof)):
                j = (i + 1) % len(prof)
                bm.faces.new((ring[k][i], ring[k + 1][i], ring[k + 1][j], ring[k][j])).material_index = mats_p[i]
        bm.faces.new(ring[0][::-1]).material_index = 5
        bm.faces.new(ring[-1]).material_index = 5
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    pf.mesh_obj("Pisa catino", bm, mats)

    return {"height": TOP_H}
