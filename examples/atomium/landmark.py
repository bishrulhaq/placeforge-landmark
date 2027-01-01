"""The Atomium, Brussels. Metres, +x east, +y north, pin on the axis.
A cube of nine 18 m spheres standing on one corner: 12 edge tubes (29 m) and 8 half diagonals (about 23 m).
102 m tall (atomium.be). Turn of the cube and the three stair bipods: OpenStreetMap building parts (60, 180, 300 degrees)."""
import bmesh, bpy, math
from mathutils import Vector
import pf_core as pf

R = 9.0
A = 29.0 + 2 * R                                 # cube edge, centre to centre
H = 102.0
D = A * math.sqrt(3)                             # body diagonal, upright
TOP = H - R
RING = A * math.sqrt(2.0 / 3.0)
KEEP_OUT = [(0.0, 0.0, 36.0)] + [(46.0 * math.cos(math.radians(a)), 46.0 * math.sin(math.radians(a)), 13.0) for a in (60, 180, 300)]


def pol(r, a, z):
    return Vector((r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z))


BOT = Vector((0, 0, TOP - D))
TOPC = Vector((0, 0, TOP))
MID = Vector((0, 0, TOP - D / 2))
LOW = [pol(RING, a, TOP - 2 * D / 3) for a in (60, 180, 300)]
UP = [pol(RING, a, TOP - D / 3) for a in (0, 120, 240)]


def prism(bm, a, b, r, sides, mat=0):
    d = (b - a).normalized()
    u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))).normalized()
    w = d.cross(u)
    rings = [[bm.verts.new(p + (u * math.cos(2 * math.pi * i / sides) + w * math.sin(2 * math.pi * i / sides)) * r) for i in range(sides)] for p in (a, b)]
    for i in range(sides):
        f = bm.faces.new((rings[0][i], rings[0][(i + 1) % sides], rings[1][(i + 1) % sides], rings[1][i]))
        f.material_index, f.smooth = mat, True


def build(mp):
    steel = pf.simple_mat("atm_steel", (0.86, 0.88, 0.91), 0.06, 1.0)
    seam = pf.simple_mat("atm_seam", (0.16, 0.17, 0.19), 0.5, 0.3)
    paint = pf.simple_mat("atm_tube", (0.66, 0.67, 0.66), 0.45, 0.1)
    dark = pf.simple_mat("atm_collar", (0.30, 0.31, 0.32), 0.5, 0.4)
    glass = pf.simple_mat("atm_glass", (0.035, 0.07, 0.085), 0.08, 0.3)
    led = pf.simple_mat("atm_led", (0.70, 0.72, 0.76), 0.25, 0.8)
    pave = pf.simple_mat("atm_paving", (0.52, 0.49, 0.44), 0.85)
    night = pf.tod() == "night"
    for m, c, k in ((led, (0.80, 0.90, 1.0), 9.0), (glass, (1.0, 0.70, 0.36), 1.6), (paint, (0.75, 0.80, 1.0), 0.07), (steel, (0.6, 0.7, 1.0), 0.03)):
        pf.add_emission(m, c, k if night else 0.0)
        pf.viewer_emission(m, c, k)

    # spheres, panel seams, light points
    ico = bmesh.new()
    bmesh.ops.create_icosphere(ico, subdivisions=3, radius=1.0)
    ico.verts.ensure_lookup_table()
    dirs = [v.co.normalized() for v in ico.verts]
    segs = [(e.verts[0].index, e.verts[1].index) for e in ico.edges]
    ico.free()
    sb, wb, lb, gb = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    banded = [TOPC] + LOW
    for c in [BOT, TOPC, MID] + LOW + UP:
        s = bmesh.ops.create_uvsphere(sb, u_segments=64, v_segments=40, radius=R)
        for v in s["verts"]:
            v.co += c
        band = c in banded
        for a, b in segs:
            p, q = dirs[a], dirs[b]
            if band and abs((p.z + q.z) / 2 - 0.0) < 0.12:
                continue
            m = (p + q).normalized()             # two pieces, so the seam follows the curve
            prism(wb, c + p * (R + 0.03), c + m * (R + 0.03), 0.045, 4)
            prism(wb, c + m * (R + 0.03), c + q * (R + 0.03), 0.045, 4)
        for d in dirs:
            if band and abs(d.z) < 0.14:
                continue
            bmesh.ops.create_icosphere(lb, subdivisions=1, radius=0.19, matrix=pf.Matrix.Translation(c + d * (R + 0.05)))
        if band:                                 # the ring of windows of the four spheres the public looks out from
            n = 72
            rows = [[gb.verts.new(c + Vector((math.cos(e) * math.cos(2 * math.pi * i / n), math.cos(e) * math.sin(2 * math.pi * i / n), math.sin(e))) * (R + 0.06))
                     for i in range(n)] for e in (-0.13, 0.0, 0.15)]
            for r0, r1 in zip(rows, rows[1:]):
                for i in range(n):
                    f = gb.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
                    f.smooth = True
            for i in range(0, n, 2):
                pts = [r[i].co.copy() for r in rows]
                for a, b in zip(pts, pts[1:]):
                    pf.beam(gb, a, b, 0.16, mat=1)
            for r in (rows[0], rows[2]):
                for i in range(n):
                    pf.beam(gb, r[i].co.copy(), r[(i + 1) % n].co.copy(), 0.14, mat=1)
    pf.mesh_obj("atm_spheres", sb, [steel], smooth=True)
    o = pf.mesh_obj("atm_seams", wb, [seam], smooth=True)
    pf.viewer_wire(seam, 0.045)
    pf.mesh_obj("atm_lights", lb, [led])
    pf.mesh_obj("atm_windows", gb, [glass, paint])

    # 20 tubes with a collar at each end
    tb = bmesh.new()
    pairs = [(BOT, p, 1.65) for p in LOW] + [(TOPC, p, 1.65) for p in UP]
    pairs += [(l, u, 1.65) for l in LOW for u in UP if abs((l - u).length - A) < 0.1]
    pairs += [(MID, p, 1.5) for p in [BOT, TOPC] + LOW + UP]
    assert len(pairs) == 20, len(pairs)
    for a, b, r in pairs:
        d = (b - a).normalized()
        prism(tb, a + d * (R - 0.4), b - d * (R - 0.4), r, 32, 0)
        for e, s in ((a, 1), (b, -1)):
            for z0, z1, k in ((R - 0.35, R + 0.45, 0.34), (R + 0.45, R + 0.9, 0.16)):
                p0, p1 = e + d * s * z0, e + d * s * z1
                prism(tb, p0, p1, r + k, 32, 1)
                prism(tb, p1, p1 + d * s * 0.02, r + k, 32, 1)
                # the lip: a flat ring from the collar to the tube
                prism(tb, p1, p1 + d * s * 0.12, r + k * 0.5, 32, 1)
    pf.mesh_obj("atm_tubes", tb, [paint, dark])

    # three bipods with their emergency stairs
    bb = bmesh.new()
    for az in (60, 180, 300):
        t = Vector((-math.sin(math.radians(az)), math.cos(math.radians(az)), 0))
        axis = lambda z: pol(51.6 - 0.40 * z, az, z)
        half = lambda z: 7.7 - 0.185 * z
        for s in (-1, 1):
            pf.beam(bb, axis(0.1) + t * s * half(0.1), axis(33.0) + t * s * half(33.0), 1.0, 2.6, mat=0)
        n = 9
        zs = [30.0 * i / n for i in range(n + 1)]
        for i, (z0, z1) in enumerate(zip(zs, zs[1:])):
            s = 1 if i % 2 else -1
            w0, w1 = half(z0) - 1.5, half(z1) - 1.5
            pf.beam(bb, axis(z0) - t * s * w0 + Vector((0, 0, 0.1)), axis(z1) + t * s * w1 + Vector((0, 0, 0.1)), 1.3, 0.22, mat=1)
            pf.beam(bb, axis(z1) - t * half(z1), axis(z1) + t * half(z1), 0.35, 0.35, mat=0)
    pf.mesh_obj("atm_bipods", bb, [paint, dark])

    # entrance pavilion: a glass drum under a wide flat disc
    pb = bmesh.new()
    pf.lathe(pb, [(10.8, -0.5), (10.8, 4.1)], seg=72, mat=1)
    pf.lathe(pb, [(0.5, 4.0), (13.0, 4.0), (13.0, 4.5), (6.4, 5.5), (0.5, 5.5)], seg=96, mat=0)
    pf.lathe(pb, [(6.3, 5.3), (6.6, 6.4)], seg=72, mat=1)
    for i in range(24):
        p = pol(10.9, i * 15, 0)
        pf.beam(pb, p + Vector((0, 0, -0.3)), p + Vector((0, 0, 4.1)), 0.22, mat=0)
    pf.mesh_obj("atm_pavilion", pb, [paint, glass])
    vb = bmesh.new()
    pf.lathe(vb, [(0.1, 0.24), (21.0, 0.24), (21.6, 0.05), (21.6, -0.8)], seg=96)
    pf.mesh_obj("atm_plaza", vb, [pave])

    # flag on top (above the 102 m, so out of the height check)
    fb = bmesh.new()
    pf.lathe(fb, [(1.0, H - 0.15), (1.0, H + 0.35), (0.1, H + 0.35)], seg=24)
    pf.beam(fb, (0, 0, H), (0, 0, H + 6.0), 0.16)
    pole = pf.mesh_obj("atm_pole", fb, [dark])
    pole["pf_fx"] = 1
    pf.flag((0, 0, H + 3.4), (0, 0, H + 5.8), 3.6, "assets/flag_be.png", name="atm_flag")
    return {"height": H}
