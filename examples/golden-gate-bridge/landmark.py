"""The Golden Gate Bridge, San Francisco: the two towers with their portal struts and stepped legs, the main cables,
the suspenders, the stiffening trusses and deck, the shore pylons, the steel arch over Fort Point, the anchorage
housings, the approach viaducts, the lamp posts, the 2024 net under the walkways, and the night lights.

Frame: the model is drawn in a bridge frame, u metres along the axis toward Marin, v metres across it (positive to
the east), z metres above mean sea level, and turned at the end to the true axis (bearing 354.69 deg, measured from
the two towers' mapped parts). The pin is the centre of the main span. Facts and their sources: RESEARCH.md;
what was read off the photos: MEASURE.md.

The pin stands over water, so map/clean_terrain.py moved the terrain to sea level (see that file).
The bridge deck carries the traffic of the page and the film: the engine's "dry" ground field (what streets, cars
and walkers stand on) is raised to the roadway inside the bridge's corridor, and the engine's own street ribbons,
areas and generic lamps inside that corridor are removed, since the deck built here replaces them.
"""
import bmesh, math
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
import pf_core as pf
import pf_city as city

# ---- the axis --------------------------------------------------------------------------------------------------
BEARING = 354.69                     # towers' mapped centres (OSM building:part ways), SF (59.1, -635.1) to Marin (-59.0, 635.2)
ROT = math.radians(360.0 - BEARING)  # the local +u (drawn along +y) is turned this far anticlockwise
SU, CU = math.sin(-ROT), math.cos(ROT)


def to_world(u, v):
    """Bridge frame (u along, v across) to the map's metres east, north of the pin."""
    return (v * math.cos(ROT) - u * math.sin(ROT), v * math.sin(ROT) + u * math.cos(ROT))


def to_bridge(x, y):
    c, s = math.cos(ROT), math.sin(ROT)
    return (-x * s + y * c, x * c + y * s)


# ---- dimensions (m), see RESEARCH.md --------------------------------------------------------------------------------
T = 640.0           # tower centre: "main span ... (distance between towers) is 4,200 ft (1,280 m)"               [GG]
SIDE = 343.0        # "Length of one side span is 1,125 ft (343 m)"                                               [GG]
CAB_V = 13.716      # cables and stiffening trusses 90 ft centre to centre                                    [Strauss]
H_TOWER = 227.4     # "746 ft above the water to the intersection of the main and the side span cable tangents" [Strauss]
ROAD_MID = 81.29    # "the elevation of the roadway and cable at mid-span ... 266.70 and 276" (ft, MLLW)      [Strauss]
CAB_MID = 84.12     # 276 ft
ROAD_T = 75.0       # tower height above roadway 500 ft: 746 - 500 = 246 ft = 75.0 m                             [GG]; OSM deck 73-75 m
LOW_STEEL = 9.36    # "low steel fixed at elevation 236" vs roadway 266.70 ft: 30.7 ft under the road at mid span [Strauss]
TRUSS_D = 7.62      # "Panel lengths are 25 feet"; deck depth 7.6 m                                     [Strauss, Structurae]
PANEL = 7.62        # 25 ft panels; suspenders "at every second panel point" = 50 ft                         [Strauss, GG]
CABLE_R = 0.462     # "Diameter of one main cable including the exterior wrapping is 36 3/8 in (0.92 m)"          [GG]
ROAD_HW = 9.45      # "Width of roadway between curbs is 62 ft (19 m)"                                            [GG]
WALK = 3.05         # "Width of sidewalk is 10 ft (3 m)"                                                          [GG]
PIER_TOP = 13.0     # concrete pier top: OSM pylon part height 13; "690 ft 4 in high from the piers to the base of the saddle castings" [Strauss]
S1, S2, N1, N2 = -981.0, -1094.0, 981.0, 1084.0    # shore pylons and anchorage pylons (OSM, scaled to the 1,280 m span)
ARCH_SPAN, ARCH_RISE = 97.41, 34.44                 # "319 ft. 7 in. center to center of bearings", "arch rise is 113 feet" [Strauss]
ARCH_IN, ARCH_OUT = 6.477, 15.621                   # inner ribs 42 ft 6 in apart, outer ribs 102 ft 6 in apart        [Strauss]

# leg segments: (z0, z1, half length along the bridge, inner v, outer v): OSM building:part ways of both towers (heights in the tags)
LEG = [(PIER_TOP, 21.0, 7.80, 9.00, 18.55), (21.0, 74.0, 6.90, 9.90, 17.55), (74.0, 123.0, 5.85, 9.92, 17.60),
       (123.0, 162.0, 4.90, 9.92, 17.60), (162.0, 195.0, 4.90, 11.00, 16.50), (195.0, 225.0, 3.75, 12.00, 15.40)]
# portal struts above the deck (z0, z1): OSM 111-121, 151-161, 185-193, 215-223, widened to the fascia read off cc_35 (MEASURE.md)
STRUTS = [(110.0, 123.0), (150.0, 161.0), (182.0, 193.0), (213.0, 224.6)]


def road(u):
    """Roadway surface: 81.29 m at mid span, 75.0 m at the towers, the same parabola on into the side spans."""
    return ROAD_MID - (ROAD_MID - ROAD_T) * (u / T) ** 2


def cable_z(u):
    """Centre of the main cable."""
    a = abs(u)
    if a <= T:
        return CAB_MID - 0.0 + (H_TOWER - 0.4 - CAB_MID) * (u / T) ** 2
    # side span: a parabola under the chord from the saddle to the tie-down at the shore pylon. The sag (10.3 m) follows
    # from the main span's: w/H = 8 f / L^2 = 7.0e-4, side sag = (w/H) Ls^2 / 8 (RESEARCH.md)
    t = (a - T) / (abs(S1) - T)
    z0, z1 = H_TOWER - 0.4, road(S1) + 3.2
    return z0 + (z1 - z0) * t - 10.3 * 4 * t * (1 - t)


# ---- materials -----------------------------------------------------------------------------------------------------
ORANGE, ORANGE_DK, CONCRETE, ASPHALT, WALKWAY, PAINT, NET, LAMPGLOW, REDLIGHT, WHITELIGHT, GREENLIGHT, BARRIER = range(12)


def glow(m, colour, strength):
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Color"].default_value = (*colour, 1.0)
    b.inputs["Emission Strength"].default_value = strength
    return m


def mats():
    # International Orange: the District's formula is CMYK 0/69/100/6; OSM building:colour #bf4e3b. First set to #bf4e3b;
    # on the page the sunlit legs came out dull brick red (about sRGB 175, 70, 60) against cc_35's 227, 103, 76, so the
    # albedo was raised to linear 0.66, 0.115, 0.06 (sRGB #d45f45) - MEASURE.md
    return [pf.simple_mat("ggb_orange", (0.66, 0.115, 0.06), 0.55, bump=0.03),
            pf.simple_mat("ggb_orange_dk", (0.46, 0.080, 0.042), 0.6),
            pf.simple_mat("ggb_concrete", (0.42, 0.39, 0.34), 0.85, bump=0.08),
            pf.simple_mat("ggb_asphalt", (0.055, 0.055, 0.06), 0.9),
            pf.simple_mat("ggb_walkway", (0.40, 0.39, 0.37), 0.85),
            pf.simple_mat("ggb_paint", (0.75, 0.75, 0.72), 0.7),
            pf.simple_mat("ggb_net", (0.22, 0.23, 0.24), 0.45, 0.8),
            glow(pf.simple_mat("ggb_lampglow", (0.9, 0.8, 0.6), 0.5), (1.0, 0.72, 0.42), 4.0),
            glow(pf.simple_mat("ggb_redlight", (0.6, 0.05, 0.03), 0.5), (1.0, 0.04, 0.02), 6.0),
            glow(pf.simple_mat("ggb_whitelight", (0.9, 0.9, 0.9), 0.5), (1.0, 0.95, 0.85), 5.0),
            glow(pf.simple_mat("ggb_greenlight", (0.1, 0.6, 0.2), 0.5), (0.1, 1.0, 0.3), 5.0),
            pf.simple_mat("ggb_barrier", (0.62, 0.60, 0.52), 0.8)]


# ---- geometry kit (all in the bridge frame: x = v, y = u) -------------------------------------------------------------
def box(bm, u0, u1, v0, v1, z0, z1, mat):
    if u1 < u0: u0, u1 = u1, u0
    if v1 < v0: v0, v1 = v1, v0
    if z1 < z0: z0, z1 = z1, z0
    pf.cube(bm, ((v0 + v1) / 2, (u0 + u1) / 2, (z0 + z1) / 2), (v1 - v0, u1 - u0, z1 - z0), mat=mat)


def bar(bm, a, b, w, h=None, mat=ORANGE):
    """a, b: (u, v, z)."""
    pf.beam(bm, (a[1], a[0], a[2]), (b[1], b[0], b[2]), w, h, mat=mat)


def prism(bm, loops, axis, c0, c1, mat):
    """A flat shape extruded through a thickness. loops: [outer, hole, hole ...], each [(p, q), ...] in the plane
    named by axis: 'uz' (shape in u, z, thickness along v from c0 to c1) or 'vz' (shape in v, z, along u)."""
    def P(p, q, c):
        return Vector((c, p, q)) if axis == "uz" else Vector((p, c, q))
    loops = [l if i else l for i, l in enumerate(loops)]
    tris = tessellate_polygon([[Vector((p, q, 0.0)) for p, q in l] for l in loops])
    flat = [pt for l in loops for pt in l]
    A = [bm.verts.new(P(p, q, c0)) for p, q in flat]
    B = [bm.verts.new(P(p, q, c1)) for p, q in flat]
    for t in tris:
        for side, V in ((0, A), (1, B)):
            try:
                f = bm.faces.new([V[k] for k in (t if side else t[::-1])])
                f.material_index = mat
            except ValueError:
                pass
    k = 0
    for l in loops:
        n = len(l)
        for i in range(n):
            a, b = k + i, k + (i + 1) % n
            try:
                bm.faces.new((A[a], A[b], B[b], B[a])).material_index = mat
            except ValueError:
                pass
        k += n


def tube(bm, pts, r, mat, n=8):
    """A round tube along a polyline of (u, v, z), capped."""
    rings = []
    for i, p in enumerate(pts):
        a = Vector(pts[max(0, i - 1)]); b = Vector(pts[min(len(pts) - 1, i + 1)])
        t = (b - a).normalized()
        side = t.cross(Vector((0, 0, 1)))
        if side.length < 1e-6:
            side = Vector((1, 0, 0))
        side.normalize()
        up = side.cross(t).normalized()
        ring = []
        for k in range(n):
            ang = 2 * math.pi * (k + 0.5) / n
            q = Vector(p) + side * (r * math.cos(ang)) + up * (r * math.sin(ang))
            ring.append(bm.verts.new((q.y, q.x, q.z)))
        rings.append(ring)
    for ra, rb in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((ra[k], ra[j], rb[j], rb[k])).material_index = mat
    bm.faces.new(rings[0][::-1]).material_index = mat
    bm.faces.new(rings[-1]).material_index = mat


def strip(bm, u0, u1, v0, v1, top, bot, mat, step=7.62, mat_top=None):
    """A slab following the curved roadway: top(u) and bot(u) heights, v0..v1 across, u0..u1 along (a closed box)."""
    n = max(1, int(math.ceil((u1 - u0) / step)))
    us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]
    ring = lambda u: [bm.verts.new((v, u, z)) for v, z in ((v0, bot(u)), (v1, bot(u)), (v1, top(u)), (v0, top(u)))]
    rs = [ring(u) for u in us]
    for a, b in zip(rs, rs[1:]):
        for k in range(4):
            j = (k + 1) % 4
            f = bm.faces.new((a[k], b[k], b[j], a[j]))
            f.material_index = (mat_top if (mat_top is not None and k == 2) else mat)
    bm.faces.new(rs[0]).material_index = mat
    bm.faces.new(rs[-1][::-1]).material_index = mat


def finish(name, bm, M, cantilever=False, smooth=False):
    bmesh.ops.rotate(bm, verts=bm.verts[:], cent=(0, 0, 0), matrix=Matrix.Rotation(ROT, 3, "Z"))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = pf.mesh_obj(name, bm, M, smooth=smooth)
    if cantilever:
        o["pf_cantilever"] = 1
    return o


def ground(u, v=0.0):
    x, y = to_world(u, v)
    return pf.gz(x, y, "z")


# ---- the towers -----------------------------------------------------------------------------------------------------
def leg_at(z):
    for s in LEG:
        if s[0] <= z < s[1]:
            return s
    return LEG[-1]


def tower(bm, uc, marin):
    gz = -3.0
    # concrete pier: OSM pylon part 20.2 x 42 m to 13 m; the sea fender round the San Francisco pier: OSM breakwater
    # walls u 44 m by v 90 m, 5 m wide, 4 m high (Strauss: fender top at elevation 15 ft)
    box(bm, uc - 10.1, uc + 10.1, -21.0, 21.0, gz, PIER_TOP, CONCRETE)
    if not marin:
        au, av, w, n = 22.0, 45.0, 5.0, 48
        outer = [(uc + au * math.cos(2 * math.pi * i / n), av * math.sin(2 * math.pi * i / n)) for i in range(n)]
        inner = [(uc + (au - w) * math.cos(2 * math.pi * i / n), (av - w) * math.sin(2 * math.pi * i / n)) for i in range(n)]
        A = [bm.verts.new((v, u, z)) for z in (gz, 4.6) for u, v in outer]
        B = [bm.verts.new((v, u, z)) for z in (gz, 4.6) for u, v in inner]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], A[j], A[n + j], A[n + i])).material_index = CONCRETE
            bm.faces.new((B[j], B[i], B[n + i], B[n + j])).material_index = CONCRETE
            bm.faces.new((A[n + i], A[n + j], B[n + j], B[n + i])).material_index = CONCRETE
            bm.faces.new((A[j], A[i], B[i], B[j])).material_index = CONCRETE
        # "a modernistic concrete shaft, 35 feet high, on which is mounted an aid to navigation light" (Strauss), on the fender
        box(bm, uc - 1.6, uc + 1.6, -av + 0.8, -av + 4.2, 4.62, 4.62 + 10.67, CONCRETE)
        box(bm, uc - 0.5, uc + 0.5, -av + 2.0, -av + 3.0, 4.62 + 10.69, 4.62 + 11.6, REDLIGHT)
    for sgn in (-1, 1):
        for (z0, z1, hu, vi, vo) in LEG:
            box(bm, uc - hu, uc + hu, sgn * vi, sgn * vo, z0, z1, ORANGE)
            # the cells "stopping off at varying heights": pilasters on the long faces, 30 cm proud (2 cm clear)
            if z1 - z0 > 20:
                w = vo - vi
                for f in (0.22, 0.5, 0.78):
                    vc = sgn * (vi + w * f)
                    for su in (-1, 1):
                        uu = uc + su * (hu + 0.02)
                        box(bm, uu, uu + su * 0.30, vc - 0.45, vc + 0.45, z0 + 1.5, z1 - 1.5, ORANGE)
                vv = sgn * (vo + 0.02)
                box(bm, uc - hu * 0.45, uc + hu * 0.45, vv, vv + sgn * 0.30, z0 + 1.5, z1 - 1.5, ORANGE)
        # saddle housing on the leg top (the cable passes over it)
        box(bm, uc - 2.6, uc + 2.6, sgn * (CAB_V - 1.3), sgn * (CAB_V + 1.3), 225.02, H_TOWER - 0.4 - CABLE_R - 0.03, ORANGE_DK)
    # portal struts above the deck: a deep fascia, a proud middle band and thin cornices top and bottom; stepped corner
    # brackets in the top corners of each opening ("the rectangular tower portals themselves decrease on ascent")
    for k, (z0, z1) in enumerate(STRUTS):
        vi = max(leg_at(z0 + 0.1)[3], leg_at(z1 - 0.1)[3])
        hu = 2.6
        box(bm, uc - hu, uc + hu, -vi + 0.02, vi - 0.02, z0, z1, ORANGE)
        h = z1 - z0
        # "Wide, vertical ribbing was added on the horizontal tower bracing" (GG-COLOR); cc_17 shows it on the fascia:
        # vertical ribs 0.5 m wide, 0.25 m proud, about 1.6 m apart, between the cornices
        nr = max(4, int(round((2 * vi - 2.0) / 1.6)))
        for i in range(nr + 1):
            vc = -vi + 1.0 + (2 * vi - 2.0) * i / nr
            for su in (-1, 1):
                box(bm, uc + su * (hu + 0.02), uc + su * (hu + 0.27), vc - 0.25, vc + 0.25, z0 + 1.0, z1 - 1.0, ORANGE)
        for zz in (z0 + 0.6, z1 - 0.6):
            for su in (-1, 1):
                box(bm, uc + su * (hu + 0.02), uc + su * (hu + 0.32), -vi + 0.02, vi - 0.02, zz - 0.35, zz + 0.35, ORANGE)
        for sgn in (-1, 1):                                              # the stepped brackets under each strut
            v0 = sgn * (vi - 0.02)
            box(bm, uc - hu + 0.3, uc + hu - 0.3, v0, v0 - sgn * 1.6, z0 - 1.6, z0 - 0.02, ORANGE)
            box(bm, uc - hu + 0.6, uc + hu - 0.6, v0, v0 - sgn * 0.8, z0 - 3.0, z0 - 1.62, ORANGE)
            if k < len(STRUTS) - 1:
                # the same two steps in the bottom corners of the opening above (cc_10, cc_35: every portal opening
                # has stepped corners at top and bottom)
                # split at the leg's set-backs so each piece sits on the inner face of its own leg segment
                for (za, zb, dv, du) in ((z1 + 0.02, z1 + 1.6, 1.6, 0.3), (z1 + 1.62, z1 + 3.0, 0.8, 0.6)):
                    cuts = sorted({za, zb} | {s[0] for s in LEG if za < s[0] < zb})
                    for a, b in zip(cuts, cuts[1:]):
                        v1 = sgn * (leg_at((a + b) / 2)[3] - 0.02)
                        box(bm, uc - hu + du, uc + hu - du, v1, v1 - sgn * dv, a + (0.0 if a == za else 0.01), b, ORANGE)
    # bracing under the deck: struts at 24-26 and 50-52 (OSM) and one under the deck, two panels of diagonals between
    # ("Below the bridge floor level, transverse bracing between the two shafts is provided in the form of two panels of diagonals", Strauss)
    zd = ROAD_T - LOW_STEEL - 0.4
    vi = LEG[1][3]
    for (z0, z1) in ((24.0, 26.5), (50.0, 52.5), (zd - 2.6, zd)):
        box(bm, uc - 1.9, uc + 1.9, -vi + 0.02, vi - 0.02, z0, z1, ORANGE)
    for (za, zb) in ((26.52, 49.98), (52.52, zd - 2.62)):
        v1, d = vi - 0.02, 2.2
        # an X as one outline: centre diamond corners shared
        cz = (za + zb) / 2
        X = [(-v1, za), (-v1, za + d), (-d * 0.55, cz), (-v1, zb - d), (-v1, zb), (-v1 + d, zb), (0.0, cz + d * 0.55), (v1 - d, zb),
             (v1, zb), (v1, zb - d), (d * 0.55, cz), (v1, za + d), (v1, za), (v1 - d, za), (0.0, cz - d * 0.55), (-v1 + d, za)]
        prism(bm, [X], "vz", uc - 1.5, uc + 1.5, ORANGE)
    # aircraft beacon: "each tower now has a 360 degree flashing red aircraft beacon at the very top of the tower. Each
    # beacon has two 750 watt lamps" (GG); the night photos (cc_45, cc_49) show one red light on each leg top
    # cc_14 (night, from the south-east) shows one red light per tower, on the west leg, and a dark spire on the east leg
    box(bm, uc + 2.9, uc + 3.6, -(CAB_V + 0.35), -(CAB_V - 0.35), 225.02, 225.9, REDLIGHT)
    box(bm, uc + 2.95, uc + 3.55, CAB_V - 0.3, CAB_V + 0.3, 225.02, 227.6, ORANGE_DK)


# ---- deck, trusses, sidewalks, railings ------------------------------------------------------------------------------
def inset_tri(t, d):
    """A triangle shrunk by d metres from every edge (None when it vanishes)."""
    (x0, y0), (x1, y1), (x2, y2) = t
    ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    if abs(ar) < 1e-6:
        return None
    if ar < 0:
        t = [t[0], t[2], t[1]]
    lines = []
    for i in range(3):
        (ax, ay), (bx, by) = t[i], t[(i + 1) % 3]
        ex, ey = bx - ax, by - ay
        L = math.hypot(ex, ey)
        nx, ny = -ey / L, ex / L                              # inward normal (anticlockwise triangle)
        lines.append((ax + nx * d, ay + ny * d, ex, ey))
    out = []
    for i in range(3):
        (px, py, ux, uy), (qx, qy, vx, vy) = lines[i - 1], lines[i]
        den = ux * vy - uy * vx
        if abs(den) < 1e-9:
            return None
        k = ((qx - px) * vy - (qy - py) * vx) / den
        out.append((px + ux * k, py + uy * k))
    (x0, y0), (x1, y1), (x2, y2) = out
    ar2 = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    return out if ar2 > 0.6 else None


def truss(bm, u0, u1, vc, depth=TRUSS_D + 0.9, top_off=0.4):
    """One stiffening truss: chords, a vertical at every 25 ft panel point and alternating diagonals, as one welded
    plate with triangular openings (u0..u1 along, centred on v = vc, 0.9 m thick)."""
    n = max(1, int(round((u1 - u0) / PANEL)))
    us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]
    top = lambda u: road(u) - top_off
    bot = lambda u: road(u) - top_off - depth
    outer = [(u, bot(u)) for u in us] + [(u, top(u)) for u in reversed(us)]
    holes = []
    c, w = 0.75, 0.42                                     # chord depth, half member width
    for i in range(n):
        a, b = us[i], us[i + 1]
        BL, TL, TR, BR = (a, bot(a) + c), (a, top(a) - c), (b, top(b) - c), (b, bot(b) + c)
        tris = [(BL, TR, TL), (BL, BR, TR)] if i % 2 == 0 else [(BL, BR, TL), (BR, TR, TL)]
        for t in tris:
            h = inset_tri(list(t), w)
            if h:
                holes.append(h)
    prism(bm, [outer] + holes, "uz", vc - 0.45, vc + 0.45, ORANGE)


def deck_run(bm, wk, u0, u1, trusses=True, beam_hw=None, beam_split=None):
    """Roadway slab, sidewalks, the two trusses, floor beams and lateral bracing, railings, lane lines, the median."""
    strip(bm, u0, u1, -ROAD_HW, ROAD_HW, road, lambda u: road(u) - 0.30, ORANGE, mat_top=ASPHALT)
    WO = ROAD_HW + 0.02 + WALK + 0.68                       # outer edge of the sidewalk: 13.20
    for s in (-1, 1):
        a, b = sorted((s * (ROAD_HW + 0.02), s * WO))
        strip(wk, u0, u1, a, b, lambda u: road(u) + 0.2, lambda u: road(u) - 0.30, ORANGE, mat_top=WALKWAY)
        if trusses:
            truss(bm, u0, u1, s * CAB_V)
        # railing: top rail, bottom rail, posts every 1.0 m ("modest, uniform posts placed far enough apart", GG)
        rv = s * (WO + 0.02)
        n = int((u1 - u0) / 1.0)
        for i in range(n + 1):
            u = u0 + 0.1 + (u1 - u0 - 0.2) * i / max(n, 1)
            box(wk, u - 0.04, u + 0.04, rv - 0.03, rv + 0.03, road(u) + 0.22, road(u) + 1.24, ORANGE)
        stepn = max(1, int((u1 - u0) / 7.62))
        for zr in (0.34, 1.30):
            for i in range(stepn):
                ua, ub = u0 + (u1 - u0) * i / stepn, u0 + (u1 - u0) * (i + 1) / stepn
                bar(wk, (ua + 0.02, rv, road(ua) + zr), (ub - 0.02, rv, road(ub) + zr), 0.09, 0.06)
    # floor beams under every panel point and, under the trusses, the lower lateral X bracing added in 1953-54
    hw = beam_hw if beam_hw is not None else CAB_V - 0.47
    n = max(1, int(round((u1 - u0) / PANEL)))
    for i in range(n + 1):
        u = min(max(u0 + (u1 - u0) * i / n, u0 + 0.4), u1 - 0.4)
        if beam_split and beam_split(u):
            # the backstay passes through the floor here: a middle beam under the walks and a short one on each outer rib
            box(bm, u - 0.35, u + 0.35, -12.9, 12.9, road(u) - 2.2, road(u) - 0.32, ORANGE_DK)
            for s_ in (-1, 1):
                box(bm, u - 0.35, u + 0.35, s_ * 15.06, s_ * hw, road(u) - 2.2, road(u) - 0.32, ORANGE_DK)
        else:
            box(bm, u - 0.35, u + 0.35, -hw, hw, road(u) - 2.2, road(u) - 0.32, ORANGE_DK)
    if trusses:
        for i in range(0, n - 1, 2):
            ua, ub = u0 + (u1 - u0) * i / n + 0.5, u0 + (u1 - u0) * (i + 2) / n - 0.5
            za, zb = road(ua) - LOW_STEEL + 0.6, road(ub) - LOW_STEEL + 0.6
            bar(bm, (ua, -CAB_V + 0.7, za), (ub, CAB_V - 0.7, zb), 0.3, 0.3, ORANGE_DK)
            bar(bm, (ua, CAB_V - 0.7, za + 0.32), (ub, -CAB_V + 0.7, zb + 0.32), 0.3, 0.3, ORANGE_DK)
    # lane lines: six 10 ft lanes, dashed; the moveable median barrier between the two middle lanes
    for lv in (-6.3, -3.15, 3.15, 6.3):
        u = u0 + 2.0
        while u < u1 - 4.0:
            box(wk, u, u + 3.0, lv - 0.07, lv + 0.07, road(u + 1.5) + 0.004, road(u + 1.5) + 0.02, PAINT)
            u += 12.2
    strip(wk, u0 + 0.5, u1 - 0.5, -0.30, 0.30, lambda u: road(u) + 0.82, lambda u: road(u) + 0.004, BARRIER)


def lamps_on(lt, us):
    """Lamp posts: "There are 128 lamp posts that line the roadway" (GG), "set opposite one another" (Strauss), with
    "a lean, angled form" (GG): one each side every 100 ft (two suspender bays)."""
    for u in us:
        for s in (-1, 1):
            vb = s * (ROAD_HW + WALK + 0.30)
            z0 = road(u) + 0.22
            box(lt, u - 0.17, u + 0.17, vb - 0.17, vb + 0.17, z0, z0 + 0.6, ORANGE)
            bar(lt, (u, vb, z0 + 0.6), (u, vb - s * 1.0, z0 + 7.3), 0.20, 0.20, ORANGE)
            bar(lt, (u, vb - s * 1.0, z0 + 7.3), (u, vb - s * 2.4, z0 + 7.55), 0.16, 0.16, ORANGE)
            box(lt, u - 0.30, u + 0.30, vb - s * 2.1, vb - s * 2.9, z0 + 7.48, z0 + 7.72, ORANGE)
            box(lt, u - 0.26, u + 0.26, vb - s * 2.15, vb - s * 2.85, z0 + 7.30, z0 + 7.46, LAMPGLOW)


def net_run(nt, u0, u1, d0=None, d1=None):
    """The suicide deterrent net (finished January 2024): stainless wire net "located 20 feet (6.1 m) below the
    walkway" that extends "20 feet (6.1 m) out from the walkway" (Wikipedia), on orange outrigger arms."""
    for s in (-1, 1):
        va, vb = sorted((s * (CAB_V + 0.47), s * (ROAD_HW + WALK + 0.72 + 6.1)))
        zf = lambda u: road(u) + 0.2 - 6.1
        strip(nt, u0, u1, va, vb, zf, lambda u: road(u) + 0.2 - 6.14, NET)
        # outrigger arms at every second truss panel point (d0, d1: the deck run the truss was drawn on), so each arm
        # meets a truss vertical, not one of its triangular openings
        n = max(1, int(round((d1 - d0) / PANEL)))
        for i in range(0, n + 1, 2):
            u = d0 + (d1 - d0) * i / n
            if u0 <= u <= u1:
                bar(nt, (u, s * (CAB_V + 0.47), zf(u) - 0.20), (u, s * (ROAD_HW + WALK + 0.72 + 6.1), zf(u) - 0.20), 0.25, 0.30, ORANGE)


# ---- cables and suspenders ------------------------------------------------------------------------------------------
def cables(cb, sp):
    for s in (-1, 1):
        v = s * CAB_V
        n = 256
        main = [(u, v, cable_z(u)) for u in [-T + 2.6 + i * (2 * T - 5.2) / n for i in range(n + 1)]]
        tube(cb, main, CABLE_R, ORANGE, 10)
        a0, a1 = T + 2.6, abs(S1) - 4.84
        for sgn in (-1, 1):
            side = [(sgn * (a0 + i * (a1 - a0) / 64), v, cable_z(a0 + i * (a1 - a0) / 64)) for i in range(65)]
            tube(cb, side, CABLE_R, ORANGE, 10)
        # backstays. South: from the shore pylon over the Fort Point arch (the arch's outer ribs stand "6 ft. 3 in.
        # outside the cable backstays", Strauss) to the anchorage pylon. North: down into the anchorage housing.
        a, b = (S1 - 4.84, v, road(S1) + 3.2), (S2 + 4.86, v, 48.0)
        tube(cb, [tuple(a[k] + (b[k] - a[k]) * t / 12 for k in range(3)) for t in range(13)], CABLE_R, ORANGE, 10)
        a, b = (N1 + 4.84, v, road(N1) + 3.2), (N1 + 22.0, v, anchor_top(N1 + 22.0) + 0.55)
        tube(cb, [tuple(a[k] + (b[k] - a[k]) * t / 12 for k in range(3)) for t in range(13)], CABLE_R, ORANGE, 10)
        # suspenders: "250 pairs of vertical suspender ropes that are spaced 50 feet apart" (GG): 83 in the main span
        # and 21 in each side span per cable; each a "double suspender (four parts)" (Strauss), drawn as two ropes
        pos = [-T + 15.24 * k for k in range(1, 84)] + [sgn * (T + 15.24 * k) for sgn in (-1, 1) for k in range(1, 22)]
        for u in pos:
            zc = cable_z(u) - CABLE_R + 0.06
            zt = road(u) - 0.4 + 0.02
            if zc - zt < 0.5:
                continue
            for du in (-0.32, 0.32):     # each drawn 0.14 m: a pair of 2-11/16 in ropes, and thick enough not to break up on the page
                box(sp, u + du - 0.07, u + du + 0.07, v - 0.07, v + 0.07, zt, zc, ORANGE)


# ---- shore pylons, arch, anchorages, approaches -------------------------------------------------------------------------
def anchor_top(u):
    if u < 0:
        return road(u) - 24.0
    return road(u) - 0.32


def pylon(pc, uc, above):
    """A pair of concrete pylons, one each side of the deck, with stepped art deco tops ("The vertical set-back motive
    has been carried out as well in the design of the pylons", Strauss). OSM: each about 9.6 m by 4.5 m."""
    for s in (-1, 1):
        va, vb = sorted((s * 13.32, s * 19.6))
        g = min(ground(uc - 4.8, va), ground(uc + 4.8, vb), ground(uc, (va + vb) / 2)) - 1.0
        zr = road(uc)
        box(pc, uc - 4.8, uc + 4.8, va, vb, g, zr + above * 0.55, CONCRETE)
        box(pc, uc - 4.0, uc + 4.0, s * 13.62, s * 19.0, zr + above * 0.55, zr + above * 0.82, CONCRETE)
        box(pc, uc - 2.8, uc + 2.8, s * 14.1, s * 18.2, zr + above * 0.82, zr + above, CONCRETE)
        for vr in (15.4, 17.6):                                   # two vertical ribs on each face along the bridge
            for su in (-1, 1):
                uu = uc + su * 4.82
                box(pc, uu, uu + su * 0.25, s * (vr - 0.4), s * (vr + 0.4), zr + 1.5, zr + above * 0.55 - 0.6, CONCRETE)


def arch(ar, u_lo, u_hi):
    """The two-hinged steel arch over Fort Point: 319 ft 7 in between bearings, a rise of 113 ft, four ribs (Strauss);
    spandrel posts every 25 ft panel up to the floor beams."""
    uc, half = (u_lo + u_hi) / 2, ARCH_SPAN / 2
    zs = 12.0                                    # springing line: MEASURE.md (clears the mapped fort, 15 m high)
    ztop = lambda u: zs + ARCH_RISE * (1 - ((u - uc) / half) ** 2)
    depth = 3.4
    dbot = lambda u: road(u) - 2.22
    for v in (-ARCH_OUT, -ARCH_IN, ARCH_IN, ARCH_OUT):
        n = 32
        us = [uc - half + 2 * half * i / n for i in range(n + 1)]
        outer = [(u, ztop(u) - depth) for u in us] + [(u, dbot(u)) for u in reversed(us)]
        holes = []
        for i in range(n):
            a, b = us[i], us[i + 1]
            BL, TL, TR, BR = (a, ztop(a) - depth + 0.5), (a, ztop(a) - 0.5), (b, ztop(b) - 0.5), (b, ztop(b) - depth + 0.5)
            for t in ([(BL, TR, TL), (BL, BR, TR)] if i % 2 == 0 else [(BL, BR, TL), (BR, TR, TL)]):
                h = inset_tri(list(t), 0.3)
                if h:
                    holes.append(h)
            pa, pb = a + 0.45, b - 0.45                    # the spandrel opening between this panel's posts
            la, lb = ztop(pa) + 0.6, ztop(pb) + 0.6
            ha, hb = dbot(pa) - 0.8, dbot(pb) - 0.8
            if min(ha - la, hb - lb) > 1.5:
                holes.append([(pa, la), (pb, lb), (pb, hb), (pa, ha)])
        prism(ar, [outer] + holes, "uz", v - 0.6, v + 0.6, ORANGE)
        for ue in (uc - half, uc + half):                  # bearing pedestals (concrete) at the springings
            g = ground(ue, v) - 1.0
            box(ar, ue - 2.0, ue + 2.0, v - 1.4, v + 1.4, g, zs - depth - 0.02, CONCRETE)
    for i in range(2, 31, 2):                              # lateral struts between the ribs
        u = uc - half + 2 * half * i / 32
        z = ztop(u) - depth / 2
        for (va, vb) in ((-ARCH_OUT + 0.62, -ARCH_IN - 0.62), (-ARCH_IN + 0.62, ARCH_IN - 0.62), (ARCH_IN + 0.62, ARCH_OUT - 0.62)):
            box(ar, u - 0.3, u + 0.3, va, vb, z - 0.4, z + 0.4, ORANGE_DK)


def bents(bt, us, base=None):
    """Steel approach towers: two legs under the trusses, with cross struts."""
    for u in us:
        zt = road(u) - 0.4 - TRUSS_D - 0.9 - 0.02
        g = base(u) if base else min(ground(u, -CAB_V), ground(u, CAB_V)) - 0.5
        if zt - g < 2.0:
            continue
        for s in (-1, 1):
            box(bt, u - 1.0, u + 1.0, s * CAB_V - 0.9, s * CAB_V + 0.9, g, zt, ORANGE)
        z = zt - 2.0
        while z > g + 4.0:
            box(bt, u - 0.5, u + 0.5, -CAB_V + 0.92, CAB_V - 0.92, z - 0.6, z, ORANGE)
            z -= 12.0


# ---- the ground the deck stands on (engine fields) ------------------------------------------------------------------------
def corridor(u0, u1, hw=17.0):
    """Axis-aligned rectangles (x0, y0, x1, y1) covering the bridge's corridor from u0 to u1, 20 m at a time."""
    out = []
    u = u0
    while u < u1:
        ub = min(u1, u + 20.0)
        pts = [to_world(a, b) for a in (u, ub) for b in (-hw, hw)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        out.append((min(xs), min(ys), max(xs), max(ys)))
        u = ub
    return out


def deck_ground(mp, u_s, u_n, hw=17.0):
    """Raise the engine's dry field (what streets, cars and walkers stand on, on the page too) to the roadway inside
    the bridge's corridor, so the traffic of the bridge roads rides on the deck; clear the corridor of the engine's
    street ribbons, areas, at-grade bridge slab and generic lamps (the deck built here replaces them)."""
    import bpy
    import numpy as np
    c, s_ = math.cos(ROT), math.sin(ROT)
    if pf.TERRAIN:
        for k in ("fine", "coarse"):
            g = pf.TERRAIN.get(k)
            if not g:
                continue
            xs = g["x0"] + np.arange(g["nx"]) * g["step"]
            ys = g["y0"] + np.arange(g["ny"]) * g["step"]
            X, Y = np.meshgrid(xs, ys)
            U, V = -X * s_ + Y * c, X * c + Y * s_
            R = ROAD_MID - (ROAD_MID - ROAD_T) * (U / T) ** 2 + np.where(np.abs(V) >= 11.5, 0.2, 0.0)
            m = (U >= u_s) & (U <= u_n) & (np.abs(V) <= hw + (g["step"] if k == "coarse" else 0.0)) & (R > g["z"])
            g["dry"][m] = R[m]
            pf.log("golden gate: %d %s ground cells under the deck raised to the roadway" % (int(m.sum()), k))
    for name in ("roads", "areas"):
        o = bpy.data.objects.get(name)
        if o is None:
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        dead = []
        for f in bm.faces:
            p = f.calc_center_median()
            u, v = to_bridge(p.x, p.y)
            if u_s - 2 <= u <= u_n + 2 and abs(v) <= hw + 2:
                dead.append(f)
        bmesh.ops.delete(bm, geom=dead, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
        pf.log("golden gate: %d %s faces in the bridge corridor removed (the deck carries them)" % (len(dead), name))
    b = bpy.data.objects.get("bridges")
    if b is not None:
        bpy.data.objects.remove(b, do_unlink=True)
        pf.log("golden gate: the engine's at-grade bridge slab removed (the modelled deck replaces it)")
    mp.bridges = []

    def in_corr(x, y, m=3.0):
        u, v = to_bridge(x, y)
        return u_s - 5 <= u <= u_n + 5 and abs(v) <= hw + m

    orig = city.street_lamps
    if not getattr(orig, "_ggb", False):              # generic lamps would stand on the raised field: none in the corridor
        def lamps(mp_, rng):
            mp_.points = [q for q in mp_.points if not (q["k"] == "lamp" and in_corr(q["x"], q["y"]))]
            saved = mp_.drive
            mp_.drive = [r for r in saved if "Golden Gate Bridge" not in str(r["key"][0])]
            try:
                return orig(mp_, rng)
            finally:
                mp_.drive = saved
        lamps._ggb = True
        city.street_lamps = lamps
    # the flat layers (streets, lawns, islands, hedges) are cut and laid on the "dry" field after build(); inside the
    # corridor that field is the roadway, so a polygon reaching under the bridge (the islet mapped round the south pier,
    # a path under the south approach) would be draped up to the deck as a wall. Put those points back on the ground.
    orig_drape = pf.drape
    if not getattr(orig_drape, "_ggb", False):
        def drape(obj, field="dry", keep_shape=False, cut=False):
            r = orig_drape(obj, field, keep_shape=keep_shape, cut=cut)
            if obj is not None and field == "dry" and obj.name in ("roads", "areas", "islands", "grass_hedges", "rails"):
                n = 0
                for vt in obj.data.vertices:
                    if in_corr(vt.co.x, vt.co.y, 4.0):
                        g = pf.gz(vt.co.x, vt.co.y, "z")
                        if vt.co.z > g + 1.0:
                            vt.co.z = g + 0.12 if g > -2.0 else -3.4      # under the sea: below the water surface
                            n += 1
                if n:
                    obj.data.update()
                    pf.log("golden gate: %d %s points under the bridge put back on the ground" % (n, obj.name))
            return r
        drape._ggb = True
        pf.drape = drape
    drop, keep = 0, []
    for r in mp.drive:                                # roads that only cross under the bridge on land: no traffic
        on = "Golden Gate Bridge" in str(r["key"][0])
        if not on and any(in_corr(x, y) for x, y in r["p"]):
            drop += 1
            continue
        keep.append(r)
    mp.drive = keep
    n0 = len(mp.roads)
    mp.roads = [r for r in mp.roads if not (r["foot"] and "Golden Gate Bridge" not in str(r["key"][0]) and any(in_corr(x, y) for x, y in r["p"]))]
    pf.log("golden gate: %d crossing road(s) and %d footpath(s) under the bridge kept out of the traffic" % (drop, n0 - len(mp.roads)))


# ---- KEEP_OUT: the towers, pylons and anchorages (the map draws them as building parts) --------------------------------
KEEP_OUT = [(*to_world(u, 0.0), r) for u, r in ((-T, 48.0), (T, 30.0), (S1, 24.0), (S2, 22.0), (-1145.0, 30.0), (N1, 24.0), (1032.0, 30.0), (N2, 24.0))]


def balcony(wk, uc):
    """Balconies round the outsides of the tower legs ("Balconies around the outsides of the towers serve there as
    continuations of the sidewalks", Strauss): a U-shaped slab with a parapet rail."""
    g = LEG[1][2] + 0.04
    for s in (-1, 1):
        lo, hi, out = ROAD_HW + 0.02, 20.6, max(LEG[1][4], LEG[2][4]) + 0.04
        L = [(uc - g - 2.0, lo), (uc - g - 2.0, hi), (uc + g + 2.0, hi), (uc + g + 2.0, lo), (uc + g, lo), (uc + g, out), (uc - g, out), (uc - g, lo)]
        P = [(s * v, u) for u, v in L]                       # plan (x = v, y = u)
        if s < 0:
            P = P[::-1]
        z0, z1 = ROAD_T - 0.30, ROAD_T + 0.20
        lo_v = [wk.verts.new((x, y, z0)) for x, y in P]
        hi_v = [wk.verts.new((x, y, z1)) for x, y in P]
        for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in P]]):
            try:
                wk.faces.new([hi_v[k] for k in t]).material_index = WALKWAY
                wk.faces.new([lo_v[k] for k in t[::-1]]).material_index = ORANGE
            except ValueError:
                pass
        for i in range(len(P)):
            j = (i + 1) % len(P)
            try:
                wk.faces.new((lo_v[i], lo_v[j], hi_v[j], hi_v[i])).material_index = ORANGE
            except ValueError:
                pass
        box(wk, uc - g - 2.0, uc + g + 2.0, s * (hi - 0.14), s * (hi - 0.02), z1 + 0.02, z1 + 1.10, ORANGE)


def build(mp):
    M = mats()
    # where the deck meets the ground at each end (the abutments): the roadway parabola against the terrain
    u_s = -1100.0
    while u_s > -1500 and road(u_s) > ground(u_s) + 0.5:
        u_s -= 2.0
    u_n = 1100.0
    while u_n < 1500 and road(u_n) > ground(u_n) + 0.5:
        u_n += 2.0
    pf.log("golden gate: deck from u %.0f to %.0f (abutments)" % (u_s, u_n))
    deck_ground(mp, u_s, u_n)
    rects = corridor(u_s, -1092.0) + corridor(-983.0, -662.0) + corridor(662.0, u_n)
    mp.keep_rects = list(getattr(mp, "keep_rects", []) or []) + rects

    tw, dk, wk, cb, sp, pc, ar, bt, lt, nt = (bmesh.new() for _ in range(10))
    tower(tw, -T, False)
    tower(tw, T, True)
    gap = LEG[1][2] + 0.04                                   # the deck stops at the legs' faces
    P = 4.84                                                 # half a pylon along the bridge, plus 4 cm
    deck_run(dk, wk, -T + gap, T - gap)                      # main span
    deck_run(dk, wk, S1 + P, -T - gap)                       # side spans
    deck_run(dk, wk, T + gap, N1 - P)
    def back_cross(u):                                   # the south backstay's centre height at u (as drawn in cables())
        za, zb, ua, ub = road(S1) + 3.2, 48.0, S1 - 4.84, S2 + 4.86
        z = za + (zb - za) * (u - ua) / (ub - ua)
        return road(u) - 2.2 - CABLE_R - 0.5 < z < road(u) - 0.32 + CABLE_R + 0.5
    deck_run(dk, wk, S2 + P, S1 - P, trusses=False, beam_hw=ARCH_OUT + 0.58, beam_split=back_cross)    # over the Fort Point arch: floor beams out to the outer ribs
    deck_run(dk, wk, u_s + 1.0, S2 - P)                      # south approach on the anchorage housing and steel towers
    deck_run(dk, wk, N1 + P, N2 - P, trusses=False, beam_hw=ROAD_HW + WALK + 0.72)    # north: on the anchorage housing
    deck_run(dk, wk, N2 + P, u_n - 1.0)                      # north approach viaduct
    for d0, d1 in ((-T + gap, T - gap), (S1 + P, -T - gap), (T + gap, N1 - P)):
        net_run(nt, d0 + 1.0, d1 - 1.0, d0, d1)
    balcony(wk, -T)
    balcony(wk, T)
    lamps_on(lt, [-T + 30.48 * k for k in range(1, 42)] + [sgn * (T + 30.48 * k) for sgn in (-1, 1) for k in range(1, 11)])
    cables(cb, sp)
    pylon(pc, S1, 9.5)
    pylon(pc, N1, 9.5)
    pylon(pc, S2, 7.5)
    pylon(pc, N2, 7.5)
    arch(ar, S1 + P, S2 - P)
    # anchorage housings: south, a concrete block under the two steel towers south of the anchorage pylon ("two
    # 125-foot deck truss spans supported on two steel towers which rise from the anchorage housing", Strauss);
    # north, between the two Marin pylons, carrying the roadway
    hs0, hs1 = S2 - P - 100.0, S2 - P
    g = min(ground(hs0, -21), ground(hs1, 21), ground((hs0 + hs1) / 2, 0), ground(hs0, 21), ground(hs1, -21)) - 1.0
    box(pc, hs0, hs1, -21.0, 21.0, g, anchor_top(hs0), CONCRETE)
    hn0, hn1 = N1 + P, N2 - P
    g = min(ground(hn0, -21), ground(hn1, 21), ground((hn0 + hn1) / 2, 0), ground(hn0, 21), ground(hn1, -21)) - 1.0
    north_top = lambda u: road(u) - 2.22
    strip(pc, hn0, hn1, -21.0, 21.0, north_top, lambda u: g, CONCRETE)
    bents(bt, [S2 - 34.0, S2 - 72.0], base=lambda u: anchor_top(hs0) + 0.02)
    bents(bt, [hs0 - 40.0 - 50.0 * k for k in range(6) if hs0 - 40.0 - 50.0 * k > u_s + 30])
    bents(bt, [N2 + 50.0 + 50.0 * k for k in range(8) if N2 + 50.0 + 50.0 * k < u_n - 30])
    # mid span navigation lights: "eight lights that mark the center of the Bridge below the deck at midspan; four on
    # each side in a vertical column. The top three lights are white, the bottom light green" (GG)
    for s in (-1, 1):
        vv = s * (CAB_V + 0.47)
        for k in range(4):
            z = road(0) - 1.6 - k * 1.6
            box(lt, -0.3, 0.3, vv + s * 0.02, vv + s * 0.5, z - 0.3, z + 0.3, GREENLIGHT if k == 3 else WHITELIGHT)
    # red cable outline lights: "eight 116 watt lights on each of the two main cables" (GG)
    for s in (-1, 1):
        for u in (-480.0, -320.0, -160.0, -40.0, 40.0, 160.0, 320.0, 480.0):
            box(lt, u - 0.3, u + 0.3, s * CAB_V - 0.3, s * CAB_V + 0.3, cable_z(u) + CABLE_R + 0.02, cable_z(u) + CABLE_R + 0.6, REDLIGHT)

    tower_obj = finish("ggb_towers", tw, M)
    finish("ggb_deck", dk, M, cantilever=True)
    finish("ggb_walks", wk, M, cantilever=True)
    finish("ggb_cables", cb, M, cantilever=True, smooth=True)
    finish("ggb_suspenders", sp, M, cantilever=True)
    finish("ggb_pylons", pc, M)
    finish("ggb_arch", ar, M, cantilever=True)
    finish("ggb_bents", bt, M)
    finish("ggb_lights", lt, M, cantilever=True)
    finish("ggb_net", nt, M, cantilever=True)
    # the span between the tower centres, measured on the built towers (bounding-box middle of each, along the axis)
    ax = Matrix.Rotation(ROT, 3, "Z") @ Vector((0.0, 1.0, 0.0))
    ts = [float((tower_obj.matrix_world @ v.co).dot(ax)) for v in tower_obj.data.vertices]
    mid = (min(ts) + max(ts)) / 2
    lo, hi = [t for t in ts if t < mid], [t for t in ts if t >= mid]
    mid_lo, mid_hi = (min(lo) + max(lo)) / 2, (min(hi) + max(hi)) / 2
    return {"height": H_TOWER, "measures": {"main_span": mid_hi - mid_lo}}
