"""Oriental Pearl Radio & TV Tower (东方明珠), Lujiazui, Shanghai: 468 m to the antenna tip (completed 1994).

Massing from the map, checked against published facts. OpenStreetMap carries the tower as building:part outlines with
heights: three vertical columns (9 m across, ring radius 9.1 m, compass bearings 82, 322, 202), three inclined legs
between them (bearings 22, 142, 262; feet 54 m out, meeting the lower sphere about 92 m up: 63 deg, "inclined at 60 deg"
in the sources), lower sphere 72-121 m (dia 49), six links between the columns (7.9 m tall, tops 126.5 ... 238.7 m),
upper sphere 252.9-297.1 m (dia 44), the shaft 275-347.7 m, the space module 340.4-355 m (dia 14.6), the mast to
406.2 m and the antenna to 468 m. Wikipedia / structurae / thepaper.cn: columns 9 m, lower sphere 50 m, five small
spheres 12 m (here sized to sit between the columns), space capsule 339-351 m floors.

Photos (capture year) behind the detail: cc_23 (2015-05, whole tower, level: the banding of both spheres, the six red
links, the mast sections, the spike rings), cc_20 (2015-05, from below: legs, leg spheres, glass lift shaft, the red
porthole ring on the lower sphere), cc_07 (2020-01, from the north roundabout: the struts from leg spheres, the base),
web_22 (undated, recent: the upper sphere's triangular lattice, the latticed shaft and the module; reference only).
"""
import bmesh, json, math, os, random
from mathutils import Vector, Matrix
import pf_core as pf
import pf_look as look
from pf_core import nd, put, M, mix, sep, comb, maprange, new_mat, principled, simple_mat, add_emission, mesh_obj, lathe, beam, cube

NIGHT = pf.tod() == "night"
SUNSET = pf.tod() == "sunset"
TOP = 468.0

COL_R, COL_W = 9.1, 4.5                      # column ring radius, column radius
COL_A = [math.radians(a) for a in (8.3, 128.3, 248.3)]      # math angles (from +x, anticlockwise), from the mapped parts
LEG_A = [a + math.radians(60.0) for a in COL_A]
LEG_FOOT, LEG_TOP, LEG_R = (54.0, 0.0), (7.0, 92.0), 3.5     # (radius, z) of the leg axis at the ground and at the top
LOW_C, LOW_R = 96.5, 24.5
UP_C, UP_R = 275.0, 22.1
MOD_C, MOD_R = 347.7, 7.3
LINK_TOPS = (126.5, 148.9, 171.3, 193.8, 216.2, 238.7)
LINK_H = 7.9

KEEP_OUT = [(0.0, 0.0, 66.0)]                # the tower's plot: legs reach 58 m with their feet


def facing_k(nt, k=0.7, p=1.5):
    lw = nd(nt, "ShaderNodeLayerWeight", {"Blend": 0.5})
    return M(nt, "SUBTRACT", 1.0, M(nt, "MULTIPLY", M(nt, "POWER", lw.outputs["Facing"], p), k))


# ---------------------------------------------------------------- night show
# On an ordinary night the spheres glow pink-magenta and slowly drift through purple and red; the columns are washed
# in a matching colour from below (cc_14 2018-11, cc_06 2021-08, cc_15 2015-06).
SHOW = [(1.0, 0.06, 0.40), (0.75, 0.08, 1.0), (0.35, 0.12, 1.0), (1.0, 0.05, 0.20), (1.0, 0.10, 0.65), (0.55, 0.10, 1.0)]


def show_colour(t, step=4.0, fade=1.5):
    k = int(t / step)
    u = min(max((t - k * step - (step - fade)) / fade, 0.0), 1.0)
    a, b = SHOW[k % len(SHOW)], SHOW[(k + 1) % len(SHOW)]
    return (*(a[i] + (b[i] - a[i]) * u for i in range(3)), 1.0)


# ---------------------------------------------------------------- materials
def mat_concrete():
    """The columns and legs: warm grey-taupe concrete in tall tiles (vertical joints every 1.6 m, horizontal every 1.2 m)."""
    m, nt, out = new_mat("opt_concrete")
    tc = nd(nt, "ShaderNodeTexCoord")
    x, y, z = sep(nt, tc.outputs["Object"])
    j = M(nt, "MAXIMUM", M(nt, "LESS_THAN", M(nt, "FRACT", M(nt, "DIVIDE", z, 1.2)), 0.03),
          M(nt, "LESS_THAN", M(nt, "FRACT", M(nt, "DIVIDE", M(nt, "ADD", x, y), 1.6)), 0.03))
    tone = maprange(nt, pf.noise_t(nt, tc.outputs["Object"], 0.15, 4, 0.5), 0.3, 0.7, 0.9, 1.06)
    base = (0.36, 0.32, 0.27)
    c = mix(nt, 1.0, (*base, 1), tone, "MULTIPLY")
    c = mix(nt, M(nt, "MULTIPLY", j, 0.6), c, (0.16, 0.14, 0.12, 1))
    b = nd(nt, "ShaderNodeBump", {"Strength": 0.3, "Distance": 0.03})
    nt.links.new(M(nt, "SUBTRACT", 1.0, j), b.inputs["Height"])
    p = principled(nt, c, 0.62, 0.0, normal=b.outputs[0])
    nt.links.new(p.outputs[0], out.inputs[0])
    if NIGHT:       # washed from the base in the show colour, fading with height
        rgb = nt.nodes.new("ShaderNodeRGB")
        pf.TIMED.append((rgb.outputs[0], lambda t: show_colour(t + 1.0)))
        fl = M(nt, "ADD", 0.25, M(nt, "MULTIPLY", M(nt, "EXPONENT", M(nt, "DIVIDE", z, -90.0)), 1.2))
        add_emission(m, rgb.outputs[0], M(nt, "MULTIPLY", M(nt, "MULTIPLY", fl, float(pf.arg("colk", 1.1))), facing_k(nt, 0.7)))
    pf.viewer_color(m, base, 0.62, 0.0)
    if NIGHT:
        pf.viewer_show(m, SHOW, step=4.0, fade=1.5, strength=0.12)
    return m


def mat_silver(name="opt_silver"):
    """The spheres' stainless cladding: square panels with dark joints, satin metal."""
    m, nt, out = new_mat(name)
    tc = nd(nt, "ShaderNodeTexCoord")
    x, y, z = sep(nt, tc.outputs["Object"])
    ang = M(nt, "ARCTAN2", y, x)
    j = M(nt, "MAXIMUM", M(nt, "LESS_THAN", M(nt, "FRACT", M(nt, "MULTIPLY", ang, 96 / (2 * math.pi))), 0.05),
          M(nt, "LESS_THAN", M(nt, "FRACT", M(nt, "DIVIDE", z, 1.5)), 0.05))
    c = mix(nt, M(nt, "MULTIPLY", j, 0.7), (0.62, 0.62, 0.62, 1), (0.22, 0.22, 0.22, 1))
    b = nd(nt, "ShaderNodeBump", {"Strength": 0.25, "Distance": 0.03})
    nt.links.new(M(nt, "SUBTRACT", 1.0, j), b.inputs["Height"])
    p = principled(nt, c, 0.28, 0.75, normal=b.outputs[0])
    nt.links.new(p.outputs[0], out.inputs[0])
    if NIGHT:                       # the silver panels pick up the spheres' LED colour, dimly
        rgb = nt.nodes.new("ShaderNodeRGB")
        pf.TIMED.append((rgb.outputs[0], show_colour))
        add_emission(m, rgb.outputs[0], M(nt, "MULTIPLY", float(pf.arg("silk", 0.05)), facing_k(nt, 0.6)))
    pf.viewer_color(m, (0.62, 0.62, 0.62), 0.28, 0.75)
    if NIGHT:
        pf.viewer_show(m, SHOW, step=4.0, fade=1.5, strength=0.03)
    return m


def mat_pink(name="opt_pink"):
    """The spheres' glazing: rose-red mirror glass, each pane a slightly different shade."""
    m, nt, out = new_mat(name)
    tc = nd(nt, "ShaderNodeTexCoord")
    wn = nd(nt, "ShaderNodeTexVoronoi", {"Scale": 0.35})
    nt.links.new(tc.outputs["Object"], wn.inputs["Vector"])
    c = mix(nt, wn.outputs["Distance"], (0.42, 0.030, 0.075, 1), (0.70, 0.07, 0.16, 1))
    p = principled(nt, c, 0.06, 0.55, coat=0.6)
    nt.links.new(p.outputs[0], out.inputs[0])
    if NIGHT:
        rgb = nt.nodes.new("ShaderNodeRGB")
        pf.TIMED.append((rgb.outputs[0], show_colour))
        e = M(nt, "ADD", 0.35, M(nt, "MULTIPLY", wn.outputs["Distance"], 0.6))
        add_emission(m, rgb.outputs[0], M(nt, "MULTIPLY", M(nt, "MULTIPLY", e, float(pf.arg("pinkk", 1.4))), facing_k(nt, 0.5)))
    pf.viewer_color(m, (0.55, 0.05, 0.12), 0.06, 0.55)
    if NIGHT:
        pf.viewer_show(m, SHOW, step=4.0, fade=1.5, strength=0.45)
    return m


def mat_lattice():
    m = simple_mat("opt_lattice", (0.80, 0.80, 0.80), 0.3, 0.7)
    if NIGHT:
        add_emission(m, (1.0, 0.80, 0.90), float(pf.arg("latk", 0.5)))
        pf.viewer_emission(m, (1.0, 0.80, 0.90), 0.2)
    return m


# ---------------------------------------------------------------- geometry helpers
def sph_z(R, r):
    """Half height of a sphere of radius R at distance r from its axis."""
    return math.sqrt(max(R * R - r * r, 0.0))


def sphere_band(bm, zc, R, z0, z1, seg=96, mat=0, rings=None, off=0.0):
    """The surface of a sphere (centre zc on the axis, radius R) between heights z0 and z1."""
    a0 = math.asin(max(-1.0, min(1.0, (z0 - zc) / R)))
    a1 = math.asin(max(-1.0, min(1.0, (z1 - zc) / R)))
    n = rings or max(2, int(abs(a1 - a0) / math.radians(3.0)) + 1)
    prof = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        prof.append((max((R + off) * math.cos(a), 0.001), zc + (R + off) * math.sin(a)))
    lathe(bm, prof, seg=seg, mat=mat)


def ring(bm, r0, r1, z0, z1, seg=96, mat=0):
    """A closed rectangular ring (ledges, balconies) from r0 to r1, z0 to z1."""
    lathe(bm, [(r0, z0), (r1, z0), (r1, z1), (r0, z1), (r0, z0)], seg=seg, mat=mat)


def tube(bm, a, b, r, seg=32, mat=0, clip_a=None, clip_b=None):
    """A round bar from a to b, radius r. clip_*: ("sphere", centre, R) or ("plane", z): the end ring is slid along the
    bar's axis until each of its vertices lies on that surface, so the bar meets it cleanly (no flat cap inside a sphere)."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    u = d.orthogonal().normalized()
    v = d.cross(u)
    rings = []
    for end, clip, fwd in ((a, clip_a, True), (b, clip_b, False)):
        rr = []
        for i in range(seg):
            t = 2 * math.pi * i / seg
            p = end + (u * math.cos(t) + v * math.sin(t)) * r
            if clip and clip[0] == "plane":
                if abs(d.z) > 1e-6:
                    p = p + d * ((clip[1] - p.z) / d.z)
            elif clip and clip[0] == "sphere":
                c, R = Vector(clip[1]), clip[2]
                oc = p - c                       # solve |p + s d - c| = R, the root nearest s = 0
                bq = oc.dot(d)
                cq = oc.dot(oc) - R * R
                disc = bq * bq - cq
                if disc >= 0:
                    s1, s2 = -bq - math.sqrt(disc), -bq + math.sqrt(disc)
                    s = s2 if fwd else s1           # the end inside the sphere is pulled out toward the bar's other end
                    p = p + d * s
            rr.append(bm.verts.new(p))
        rings.append(rr)
    A, B = rings
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((A[i], A[j], B[j], B[i])).material_index = mat
    bm.faces.new(A[::-1]).material_index = mat      # always closed: an open tube breaks the inside test
    bm.faces.new(B).material_index = mat


def ball(bm, c, r, mat=0, u=32, v=16):
    res = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r, matrix=Matrix.Translation(c))
    for f in {f for vv in res["verts"] for f in vv.link_faces}:
        f.material_index = mat


def lattice(bm, zc, R, z0, z1, n=48, rows=None, w=0.22, off=0.18, mat=0, phase=0.0):
    """The triangular lattice over the glazing: rows of n nodes on the sphere, each row turned half a step, joined by
    ring members and diagonals (web_22, cc_23: about 48 triangles round the upper sphere's waist). Built as one welded
    wireframe (the members meet in shared nodes, none passes through another)."""
    a0 = math.asin((z0 - zc) / R)
    a1 = math.asin(min(1.0, (z1 - zc) / R))
    rows = rows or max(2, int(round((a1 - a0) * R / (2 * math.pi * R / n * 0.87))))
    tmp = bmesh.new()
    pts = []
    for i in range(rows + 1):
        a = a0 + (a1 - a0) * i / rows
        rr, z = (R + off) * math.cos(a), zc + (R + off) * math.sin(a)
        sh = phase + (0.5 if i % 2 else 0.0)
        pts.append([tmp.verts.new((rr * math.cos(2 * math.pi * (k + sh) / n), rr * math.sin(2 * math.pi * (k + sh) / n), z)) for k in range(n)])
    for i in range(rows):
        lo, hi = pts[i], pts[i + 1]
        for k in range(n):
            if i % 2 == 0:          # the row above is turned +half: lo[k] sits under hi[k-1] .. hi[k]
                tmp.faces.new((lo[k], lo[(k + 1) % n], hi[k]))
                tmp.faces.new((lo[k], hi[k], hi[k - 1]))
            else:
                tmp.faces.new((lo[k], lo[(k + 1) % n], hi[(k + 1) % n]))
                tmp.faces.new((lo[k], hi[(k + 1) % n], hi[k]))
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    bmesh.ops.wireframe(tmp, faces=list(tmp.faces), thickness=w, offset=0.0, use_replace=True, use_boundary=True, use_even_offset=True)
    me = __import__("bpy").data.meshes.new("_lat")
    tmp.to_mesh(me)
    tmp.free()
    for p in me.polygons:
        p.material_index = mat
    bm.from_mesh(me)
    __import__("bpy").data.meshes.remove(me)


def portholes(bm, zc, R, z, n, r=0.55, mat=0):
    """A ring of round red lenses on a sphere (cc_20, cc_23)."""
    a = math.asin((z - zc) / R)
    rr = R * math.cos(a)
    nrm_z = math.sin(a)
    for k in range(n):
        t = 2 * math.pi * k / n
        nvec = Vector((math.cos(a) * math.cos(t), math.cos(a) * math.sin(t), nrm_z))
        c = Vector((rr * math.cos(t), rr * math.sin(t), z)) + nvec * 0.02
        rot = nvec.to_track_quat("Z", "Y").to_matrix().to_4x4()
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=r, radius2=r * 0.9, depth=0.16,
                                    matrix=Matrix.Translation(c) @ rot)
        for f in {f for vv in res["verts"] for f in vv.link_faces}:
            f.material_index = mat


def spikes(bm, z, r0, n, length, up=0.35, w=0.09, mat=0):
    """A ring of broadcast whips sticking out radially (the 'spike rings' at the shaft's ends, cc_23)."""
    for k in range(n):
        t = 2 * math.pi * k / n
        d = Vector((math.cos(t), math.sin(t), up)).normalized()
        p0 = Vector((r0 * math.cos(t), r0 * math.sin(t), z))
        beam(bm, p0 - d * 0.1, p0 + d * length, w, mat=mat)


# ---------------------------------------------------------------- the tower
def col_xy(i, r=COL_R):
    return (r * math.cos(COL_A[i]), r * math.sin(COL_A[i]))


def link_outline(i, back, front, inset=0.05, n=8):
    """Plan of a link between column i and i+1: two straight sides `back` and `front` metres off the chord (outward
    positive), the ends following the columns' skins (inset a few cm into them), counter-clockwise."""
    (x0, y0), (x1, y1) = col_xy(i), col_xy((i + 1) % 3)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    nl = math.hypot(mx, my)
    nx, ny = mx / nl, my / nl
    tx, ty = (x1 - x0), (y1 - y0)
    L = math.hypot(tx, ty)
    tx, ty = tx / L, ty / L
    rc = COL_W - inset
    def end(sign, o):                   # along-chord position of the column skin at offset o (from the midpoint)
        return sign * (L / 2 - math.sqrt(max(rc * rc - o * o, 0.0)))
    pts = []
    for k in range(n + 1):              # the end at column i+1, from back to front
        o = back + (front - back) * k / n
        s_ = end(1, o)
        pts.append((mx + tx * s_ + nx * o, my + ty * s_ + ny * o))
    for k in range(n + 1):              # the end at column i, from front to back
        o = front + (back - front) * k / n
        s_ = end(-1, o)
        pts.append((mx + tx * s_ + nx * o, my + ty * s_ + ny * o))
    return pts if pf.signed_area(pts) > 0 else pts[::-1]


def leg_axis(i):
    a = LEG_A[i]
    (rf, zf), (rt, zt) = LEG_FOOT, LEG_TOP
    return (Vector((rf * math.cos(a), rf * math.sin(a), zf)), Vector((rt * math.cos(a), rt * math.sin(a), zt)))


def leg_point(i, z):
    f, t = leg_axis(i)
    return f + (t - f) * ((z - f.z) / (t.z - f.z))


def tower():
    conc = mat_concrete()
    silver = mat_silver()
    pink = mat_pink()
    latt = mat_lattice()
    dark = simple_mat("opt_dark_glass", (0.025, 0.028, 0.032), 0.08, 0.6, coat=0.5)
    steel = simple_mat("opt_steel", (0.40, 0.38, 0.36), 0.45, 0.8)
    rust = simple_mat("opt_mast", (0.24, 0.21, 0.19), 0.6, 0.6)
    red = simple_mat("opt_red_lens", (0.45, 0.02, 0.03), 0.2, 0.2, coat=0.6)
    lift = simple_mat("opt_lift_glass", (0.05, 0.12, 0.09), 0.05, 0.3, coat=0.8)
    white = simple_mat("opt_white", (0.72, 0.72, 0.70), 0.4, 0.2)
    if NIGHT:
        add_emission(dark, (1.0, 0.62, 0.42), 0.12)      # warm rooms behind dark glass: a glow, not a lamp
        pf.viewer_emission(dark, (1.0, 0.62, 0.42), 0.05)
        add_emission(red, (1.0, 0.1, 0.12), 4.0)
        pf.viewer_emission(red, (1.0, 0.1, 0.12), 1.5)
        add_emission(lift, (0.6, 1.0, 0.8), 0.8)
        pf.viewer_emission(lift, (0.6, 1.0, 0.8), 0.3)
        add_emission(white, (1.0, 0.85, 0.9), 0.15)

    # --- lower sphere: grey cap with a ring of lenses, a narrow rose band, a dark recessed strip with a ledge,
    #     the wide rose band, grey below with a ring of red lenses (cc_23, cc_20). Bands in z, measured on cc_23.
    bm = bmesh.new()
    C, R = LOW_C, LOW_R
    sphere_band(bm, C, R, C - R + 0.001, 90.0, mat=0)
    sphere_band(bm, C, R, 90.0, 104.5, mat=1)
    sphere_band(bm, C, R - 0.6, 104.5, 106.0, mat=2)
    sphere_band(bm, C, R, 106.0, 112.5, mat=1)
    sphere_band(bm, C, R, 112.5, C + R - 0.001, mat=0)
    lathe(bm, [(sph_z(R, 104.5 - C) if False else math.sqrt(R * R - (104.5 - C) ** 2), 104.5),
               (math.sqrt((R - 0.6) ** 2 - (104.5 - C) ** 2), 104.5)], seg=96, mat=0)
    lathe(bm, [(math.sqrt((R - 0.6) ** 2 - (106.0 - C) ** 2), 106.0), (math.sqrt(R * R - (106.0 - C) ** 2), 106.0)], seg=96, mat=0)
    rl = math.sqrt(R * R - (104.6 - C) ** 2)
    ring(bm, rl - 0.4, rl + 0.9, 104.55, 104.85, mat=3)          # the ledge under the dark strip
    mesh_obj("opt_lower_sphere", bm, [silver, pink, dark, white], smooth=True)
    bm = bmesh.new()
    lattice(bm, C, R, 90.0, 104.5, n=60, w=0.2, mat=0)
    lattice(bm, C, R, 106.0, 112.5, n=60, rows=2, w=0.2, mat=0)
    mesh_obj("opt_lower_lattice", bm, [latt])
    bm = bmesh.new()
    portholes(bm, C, R, 115.5, 40, 0.5)
    portholes(bm, C, R, 83.0, 44, 0.55)
    mesh_obj("opt_lower_lenses", bm, [red])

    # --- upper sphere: rose lattice cap from the top to just above the waist, a dark glazed strip, a white ledge,
    #     the observation band and the projecting deck ring (263.5-266 m, wider than the sphere), grey below (cc_23, web_22)
    bm = bmesh.new()
    C, R = UP_C, UP_R
    sphere_band(bm, C, R, C - R + 0.001, 263.5, mat=0)
    sphere_band(bm, C, R - 0.5, 266.0, 272.6, mat=2)
    sphere_band(bm, C, R - 0.5, 273.4, 277.0, mat=2)
    sphere_band(bm, C, R, 277.0, C + R - 0.001, mat=1)
    r_a = math.sqrt(R * R - (263.5 - C) ** 2)
    ring(bm, 0.0 + math.sqrt((R - 0.5) ** 2 - (263.5 - C) ** 2) - 0.6, r_a + 1.4, 263.5, 266.0, seg=128, mat=3)     # deck ring
    r_b = math.sqrt(R * R - (273.0 - C) ** 2)
    ring(bm, r_b - 1.0, r_b + 0.6, 272.6, 273.4, seg=128, mat=3)        # white ledge
    r_c = math.sqrt(R * R - (277.0 - C) ** 2)
    lathe(bm, [(math.sqrt((R - 0.5) ** 2 - (277.0 - C) ** 2), 277.0), (r_c, 277.0)], seg=96, mat=0)
    mesh_obj("opt_upper_sphere", bm, [silver, pink, dark, white], smooth=True)
    bm = bmesh.new()
    lattice(bm, C, R, 277.0, C + R * 0.985, n=48, w=0.24, mat=0)
    # deck railing and mullions of the observation band
    for k in range(96):
        t = 2 * math.pi * k / 96
        rr = math.sqrt((R - 0.5) ** 2 - (266.0 - C) ** 2) + 0.12
        beam(bm, (rr * math.cos(t), rr * math.sin(t), 266.03), (rr * math.cos(t), rr * math.sin(t), 272.57), 0.16, mat=0)
    mesh_obj("opt_upper_lattice", bm, [latt])

    # --- three vertical columns, ground to the upper sphere, clipped to both spheres' surfaces
    bm = bmesh.new()
    for i in range(3):
        x, y = col_xy(i)
        lo = Vector((0, 0, LOW_C))
        tube(bm, (x, y, -0.3), (x, y, LOW_C), COL_W, 48, clip_b=("sphere", lo, LOW_R - 0.05))
        tube(bm, (x, y, LOW_C), (x, y, UP_C), COL_W, 48, clip_a=("sphere", lo, LOW_R - 0.05), clip_b=("sphere", (0, 0, UP_C), UP_R - 0.05))
    mesh_obj("opt_columns", bm, [conc], smooth=True)

    # --- six links between the columns: a red-glazed band over a grey sill, spanning each gap, standing a little
    #     proud of the columns' outer faces; under five of them a small silver sphere (cc_23, cc_20)
    bm = bmesh.new()
    for zt in LINK_TOPS:
        z0 = max(zt - LINK_H, LOW_C + LOW_R + 0.02)
        hz = zt - z0
        for i in range(3):
            for (zb_, zt_, back, front, m_) in ((z0, z0 + hz * 0.36, -0.9, 4.1, 0), (z0 + hz * 0.36, zt - hz * 0.06, -0.75, 3.95, 1),
                                                (zt - hz * 0.06, zt, -1.1, 4.3, 0)):
                pf.extrude(bm, link_outline(i, back, front), zb_, zt_, mat=m_)
    mesh_obj("opt_links", bm, [silver, pink], smooth=False)
    bm = bmesh.new()
    rs = COL_R - COL_W + 0.12           # touches the three columns
    for zt in LINK_TOPS[1:]:
        ball(bm, (0, 0, zt - LINK_H - rs - 0.02), rs, u=40, v=20)       # hangs just under its link
    mesh_obj("opt_small_spheres", bm, [silver], smooth=True)

    # --- three inclined legs: from the ground 54 m out to the lower sphere, each with a silver sphere about a third
    #     of the way up and a horizontal strut from it to the lift core (cc_20, cc_07)
    bm = bmesh.new()
    bm2 = bmesh.new()
    lo = Vector((0, 0, LOW_C))
    for i in range(3):
        f, t = leg_axis(i)
        zs = 33.0
        p = leg_point(i, zs)
        rb = 5.2
        tube(bm, f - (t - f).normalized() * 1.0, p, LEG_R, 40, clip_a=("plane", -0.3), clip_b=("sphere", p, rb - 0.05))
        tube(bm, p, t, LEG_R, 40, clip_a=("sphere", p, rb - 0.05), clip_b=("sphere", lo, LOW_R - 0.05))
        ball(bm2, p, rb, u=36, v=18)
        a = LEG_A[i]
        q = Vector((3.6 * math.cos(a), 3.6 * math.sin(a), zs))
        tube(bm, q, p, 1.9, 28, clip_a=("sphere", (0, 0, zs), 3.62), clip_b=("sphere", p, rb - 0.05))
    mesh_obj("opt_legs", bm, [conc], smooth=True)
    mesh_obj("opt_leg_spheres", bm2, [silver], smooth=True)

    # --- the glass lift core between the columns, ground to the lower sphere (cc_20: green glass, steel frame)
    bm = bmesh.new()
    zt = LOW_C - math.sqrt(LOW_R ** 2 - 3.6 ** 2) + 0.05
    lathe(bm, [(0.0, 1.2), (3.6, 1.2), (3.6, zt), (0.0, zt + 1.0)], seg=24, mat=0)
    for k in range(1, int(zt / 3.2) + 1):
        z = min(k * 3.2, zt - 0.6)
        ring(bm, 3.62, 3.85, z, z + 0.35, seg=24, mat=1)
    mesh_obj("opt_lift_core", bm, [lift, steel], smooth=False)

    # --- the neck: a concrete cone out of the upper sphere's top
    bm = bmesh.new()
    zn = UP_C + math.sqrt(UP_R ** 2 - 6.6 ** 2)
    lathe(bm, [(6.6, zn - 0.6), (6.2, 300.0), (5.2, 306.0), (4.6, 311.0)], seg=64, cap_top=True)
    mesh_obj("opt_neck", bm, [conc], smooth=True)

    # --- the latticed shaft 311-340.5 m: a dark core in an open steel cage, a spike ring at each end (cc_23, web_22)
    bm = bmesh.new()
    zb = MOD_C - math.sqrt(MOD_R ** 2 - 3.8 ** 2)
    lathe(bm, [(0.0, 311.0), (3.8, 311.0), (3.8, zb + 0.4), (0.0, zb + 0.4)], seg=48, mat=0)
    ring(bm, 3.81, 5.0, 311.0, 311.6, seg=48, mat=1)
    ring(bm, 3.81, 5.0, zb - 1.3, zb - 0.7, seg=48, mat=1)
    for k in range(24):
        t = 2 * math.pi * k / 24
        beam(bm, (4.6 * math.cos(t), 4.6 * math.sin(t), 311.62), (4.6 * math.cos(t), 4.6 * math.sin(t), zb - 1.32), 0.22, mat=1)
    spikes(bm, 311.3, 4.75, 40, 2.6, mat=1)
    spikes(bm, zb - 1.0, 4.75, 40, 2.4, mat=1)
    mesh_obj("opt_shaft", bm, [rust, steel])

    # --- the space module: rose lattice above, a white waist ledge, silver below
    bm = bmesh.new()
    C, R = MOD_C, MOD_R
    prof = [(0.0, C - R)] + [(R * math.cos(math.radians(a)), C + R * math.sin(math.radians(a))) for a in range(-85, 90, 5)] + [(0.0, C + R)]
    prof = sorted(set(prof + [(math.sqrt(R * R - 0.16), C - 0.4), (math.sqrt(R * R - 0.16), C + 0.4)]), key=lambda q: q[1])
    n0 = len(bm.faces)
    lathe(bm, prof, seg=64, mat=0)
    for f in list(bm.faces)[n0:]:
        zc_ = f.calc_center_median().z
        f.material_index = 0 if zc_ < C - 0.4 else 2 if zc_ < C + 0.4 else 1
    ring(bm, R + 0.01, R + 0.5, C - 0.6, C - 0.4, seg=64, mat=3)
    mesh_obj("opt_module", bm, [silver, pink, dark, white], smooth=True)
    bm = bmesh.new()
    lattice(bm, C, R, C + 0.4, C + R * 0.9, n=24, rows=3, w=0.14, off=0.1, mat=0)
    mesh_obj("opt_module_lattice", bm, [latt])

    # --- the mast: a spike ring on the module, a latticed square section 355-386 m, a narrower one to 406 m with a
    #     platform, then the tapering antenna to 468 m with climbing rungs (cc_23)
    bm = bmesh.new()
    zm = C + math.sqrt(R ** 2 - 2.6 ** 2)
    zs_ = lambda r: C + math.sqrt(R * R - r * r) + 0.01
    lathe(bm, [(3.6, zs_(3.6)), (3.6, zm + 0.5), (2.6, zm + 0.5), (2.6, zs_(2.6)), (3.1, zs_(3.1)), (3.6, zs_(3.6))], seg=32, mat=1)
    spikes(bm, zm + 0.2, 3.5, 32, 2.2, up=0.5, mat=1)
    lathe(bm, [(0.0, zm + 0.5), (2.6 * 1.414, zm + 0.5), (2.5 * 1.414, 386.0), (0.0, 386.0)], seg=4, mat=0)     # lower section
    lathe(bm, [(0.0, 386.0), (1.95 * 1.414, 386.0), (1.85 * 1.414, 406.2), (0.0, 406.2)], seg=4, mat=0)          # upper section
    lathe(bm, [(2.5 * 1.414 + 0.01, 385.7), (2.8 * 1.414, 385.7), (2.8 * 1.414, 386.3), (2.5 * 1.414 + 0.01, 386.3)], seg=4, mat=1)   # step collar
    lathe(bm, [(1.86 * 1.414 + 0.01, 404.0), (2.9 * 1.414, 404.0), (2.9 * 1.414, 404.6), (1.86 * 1.414 + 0.01, 404.6)], seg=4, mat=1) # platform
    lathe(bm, [(0.0, 406.2), (0.85, 406.2), (0.7, 430.0), (0.45, 455.0), (0.18, TOP)], seg=16, mat=1, cap_top=True)
    ant = [(0.85, 406.2), (0.7, 430.0), (0.45, 455.0), (0.18, TOP)]
    for z in range(408, 462, 3):
        rr = next(r0 + (r1 - r0) * (z + 0.12 - z0) / (z1 - z0) for (r0, z0), (r1, z1) in zip(ant, ant[1:]) if z0 <= z + 0.12 <= z1)
        ring(bm, rr + 0.02, rr + 0.35, z, z + 0.12, seg=16, mat=1)       # same 16 sides as the antenna
    mo = mesh_obj("opt_mast", bm, [rust, steel])
    mo.rotation_euler.z = COL_A[0]


def base():
    """The tower's base (cc_07, cc_20): a round podium the legs and columns stand in, glazed entrance halls between the
    legs, under white tensile canopies; paving round it."""
    pave = pf.tex_mat("opt_pave", "concrete_pavers", 3.0, (1.0, 0.98, 0.95), (0.40, 0.38, 0.35))
    glass = look.mat_glass("opt_base_glass", (0.10, 0.14, 0.16), 1.6) if hasattr(look, "mat_glass") else None
    white = simple_mat("opt_canopy", (0.80, 0.80, 0.78), 0.6)
    granite = simple_mat("opt_granite", (0.28, 0.27, 0.26), 0.55, bump=0.1)
    if NIGHT:
        add_emission(white, (1.0, 0.95, 0.9), 0.5)
        pf.viewer_emission(white, (1.0, 0.95, 0.9), 0.2)
    bm = bmesh.new()
    lathe(bm, [(62.0, 0.0), (62.0, 0.6), (58.0, 0.6), (58.0, 1.2), (0.0, 1.2)], seg=120, mat=0)     # two shallow steps
    mesh_obj("opt_plinth", bm, [granite])
    # entrance halls: a glazed drum between the columns' feet (r 16-30), 7 m tall, with a flat roof
    bm = bmesh.new()
    lathe(bm, [(30.0, 1.2), (30.0, 8.2)], seg=96, mat=0)
    lathe(bm, [(30.0, 8.2), (30.8, 8.2), (30.8, 9.0), (14.0, 9.0)], seg=96, mat=1)
    lathe(bm, [(14.0, 9.0), (14.0, 1.2)], seg=96, mat=1)
    mesh_obj("opt_halls", bm, [glass or white, granite])
    # white tensile canopies: hyperbolic sails between masts, three groups out along the gaps between the legs
    bm = bmesh.new()
    bm2 = bmesh.new()
    for i in range(3):
        a = COL_A[i]
        for s, (rr, da) in enumerate(((40.0, -0.12), (40.0, 0.12), (48.0, 0.0))):
            cx, cy = rr * math.cos(a + da), rr * math.sin(a + da)
            hw = 6.0
            ang = a + da
            ux, uy = math.cos(ang), math.sin(ang)
            vx, vy = -uy, ux
            corners = [(cx + ux * hw + vx * hw, cy + uy * hw + vy * hw, 6.5), (cx - ux * hw + vx * hw, cy - uy * hw + vy * hw, 3.5),
                       (cx - ux * hw - vx * hw, cy - uy * hw - vy * hw, 6.5), (cx + ux * hw - vx * hw, cy + uy * hw - vy * hw, 3.5)]
            n = 6
            grid = []
            for ii in range(n + 1):
                row = []
                for jj in range(n + 1):
                    u_, v_ = ii / n, jj / n
                    p = [(1 - u_) * (1 - v_) * corners[0][k] + u_ * (1 - v_) * corners[1][k] + u_ * v_ * corners[2][k] + (1 - u_) * v_ * corners[3][k] for k in range(3)]
                    row.append(bm.verts.new(p))
                grid.append(row)
            for ii in range(n):
                for jj in range(n):
                    bm.faces.new((grid[ii][jj], grid[ii + 1][jj], grid[ii + 1][jj + 1], grid[ii][jj + 1])).material_index = 0
            for c in corners:
                beam(bm2, (c[0], c[1], 1.2), (c[0], c[1], c[2] - 0.03), 0.22)
    o = mesh_obj("opt_canopies", bm, [white])
    s = o.modifiers.new("thick", "SOLIDIFY")
    s.thickness = 0.06
    s.offset = 1.0
    mesh_obj("opt_canopy_masts", bm2, [simple_mat("opt_mast_steel", (0.55, 0.55, 0.55), 0.4, 0.8)])


def aviation():
    """Steady red obstruction lamps on the mast platform, the module, the upper sphere top, and a white strobe at the tip."""
    k = {"day": 0.6, "sunset": 25.0, "night": 60.0}[pf.tod()]
    red = pf.emit_mat("opt_avi_red", (1.0, 0.03, 0.02), k)
    pf.viewer_emission(red, (1.0, 0.05, 0.03), 3.0)
    m, nt, out = new_mat("opt_avi_strobe")
    e = nd(nt, "ShaderNodeEmission", {"Color": (0.95, 0.97, 1.0, 1)})
    nt.links.new(pf.time_value(nt, lambda t: k * 6.0 if (t * 40.0 / 60.0) % 1.0 < 0.12 else k * 0.15), e.inputs["Strength"])
    nt.links.new(e.outputs[0], out.inputs[0])
    pf.viewer_emission(m, (0.95, 0.97, 1.0), 3.0)
    bm = bmesh.new()
    for z, r in ((404.8, 2.9), (MOD_C + MOD_R * 0.9, 3.4), (311.8, 4.9)):
        for a in (0.3, 2.394, 4.489):
            ball(bm, (r * math.cos(a), r * math.sin(a), z), 0.45, u=8, v=6)
    n0 = len(bm.faces)
    ball(bm, (0, 0, TOP + 0.3), 0.5, u=10, v=8)
    for f in list(bm.faces)[n0:]:
        f.material_index = 1
    o = mesh_obj("opt_aviation", bm, [red, m], smooth=True)
    o.visible_shadow = False


def build(mp):
    import bpy
    before = set(bpy.data.objects)
    tower()
    for o in bpy.data.objects:      # spheres, links and legs hang in the air by design
        if o not in before and o.name.split("#")[0] in ("opt_lower_sphere", "opt_upper_sphere", "opt_links", "opt_legs", "opt_mast",
                                                        "opt_module", "opt_small_spheres", "opt_leg_spheres"):
            o["pf_cantilever"] = 1
    base()
    aviation()
    return {"height": TOP}
