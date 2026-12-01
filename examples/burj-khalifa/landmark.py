"""Burj Khalifa, Dubai: 828 m to the architectural top, 829.8 m to the tip.

Massing comes from the map, not from a guess. OpenStreetMap carries the tower as 35 `building:part` outlines with
heights, and they agree with the published tier order (Fleury, "The Tier Methodology of the Burj Dubai"; CTBUH
"Engineering the World's Tallest"): a Y plan on a hexagonal core, wings pointing 66 (Dubai Mall), 186 (south, the
lake) and 306 (Sheikh Zayed Road); each wing steps back four times, clockwise, the north-west wing first
(70 / 105 / 130 m, 160 / 200 / 235, 270 / 315 / 360, 405 / 460 / 520); then the three core tips (545 / 560 / 580),
three short tiers (605 / 625 / 645), three more (660 / 680 / 700), the core at 710 m and the pinnacle pipe
(2.1 m across tapering to 1.2 m at 828 m, Baker et al.).

Facts used: mechanical floors at levels 17-18, 40-42, 73-75, 109-111, 136-138, 155 (dark louvre bands right round
the tower); the level 124 deck at 452 m sits on the 460 m terrace; cladding is silver reflective glass with
aluminium and textured stainless spandrels and vertical polished stainless fins on every mullion (Burj Khalifa fact
sheet; AS+GG). Flat panels, no horizontal ledges.
"""
import bmesh, json, math, os
from mathutils import Vector
import pf_core as pf
import pf_look as look
from pf_core import nd, put, M, VM, mix, sep, comb, maprange, new_mat, principled, simple_mat, add_emission, mesh_obj, lathe

NIGHT = pf.tod() == "night"
SUNSET = pf.tod() == "sunset"
TOP = 829.8
WINGS = (66.0, 186.0, 306.0)             # compass bearings of the three wings, measured on the mapped outlines
FLOOR = 3.65                             # mean floor to floor: 452 m at level 124
PANEL = 1.5                              # curtain wall module: one fin per mullion
MECH = ((62.0, 70.0), (146.0, 157.0), (266.0, 277.0), (398.0, 409.0), (496.0, 507.0), (566.0, 571.0))
# The tower's plot: mapped stand-in parts, trees and generated lots are cleared (streets stay).
KEEP_OUT = [(0.0, 0.0, 62.0)] + [(math.sin(math.radians(b)) * 74.0, math.cos(math.radians(b)) * 74.0, 24.0) for b in WINGS]


def mapped_parts():
    """The tower's own outlines from the map: [(height, [(x, y), ...])], lowest first."""
    d = json.load(open(os.path.join(pf.PROJECT, "map", "osm.json")))
    out = []
    for b in d["buildings"]:
        p = b["p"]
        cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        if b.get("part") and b.get("h") and math.hypot(cx, cy) < 60.0:
            out.append((float(b["h"]), [(float(x), float(y)) for x, y in p]))
    return sorted(out, key=lambda a: a[0])


def ccw(pts):
    return pts if pf.signed_area(pts) > 0 else pts[::-1]


def rounded(pts, keep_deg=50.0):
    """One corner-cutting pass on the gentle bends only: the noses get twice the facets, the sharp inner corners
    where a wing meets the core stay sharp."""
    n, out = len(pts), []
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        v1, v2 = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        if l1 < 1e-6 or l2 < 1e-6:
            continue
        turn = math.degrees(math.acos(max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)))))
        if 4.0 < turn < keep_deg and min(l1, l2) > 1.2:
            out.append((b[0] - v1[0] * 0.25, b[1] - v1[1] * 0.25))
            out.append((b[0] + v2[0] * 0.25, b[1] + v2[1] * 0.25))
        else:
            out.append(b)
    return out


def prism(bm, pts, z0, z1, side=0, cap=1, cap_z=None, bands=(), band_mat=None):
    """Walls z0..z1 and a roof at cap_z (below z1: the wall stands on as the terrace's wind screen). `bands`:
    (za, zb) stretches of wall that take band_mat (the mechanical floors)."""
    from mathutils.geometry import tessellate_polygon
    pts = ccw(pts)
    n = len(pts)
    cuts = sorted({z0, z1} | {z for b in bands for z in b if z0 < z < z1}) if band_mat is not None else [z0, z1]
    rings = [[bm.verts.new((x, y, z)) for x, y in pts] for z in cuts]
    for (za, zb), lo, hi in zip(zip(cuts, cuts[1:]), rings, rings[1:]):
        zm = (za + zb) / 2
        mat = band_mat if (band_mat is not None and any(a <= zm <= b for a, b in bands)) else side
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = mat
    hi = rings[-1]
    cz = z1 if cap_z is None else cap_z
    top = hi if cap_z is None else [bm.verts.new((x, y, cz)) for x, y in pts]
    for t in tessellate_polygon([[Vector((x, y, 0.0)) for x, y in pts]]):
        (x0, y0), (x1, y1), (x2, y2) = (pts[k] for k in t)
        if (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) < 0:
            t = t[::-1]
        try:
            bm.faces.new([top[k] for k in t]).material_index = cap
        except ValueError:
            pass


def clamp_r(pts, rmax):
    out = []
    for x, y in pts:
        r = math.hypot(x, y)
        out.append((x * rmax / r, y * rmax / r) if r > rmax else (x, y))
    return out


def shrink(pts, k):
    """A footprint scaled about its own centre (k < 1 inset, k > 1 oversailing)."""
    cx, cy = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]


def mat_mech():
    """The mechanical floors: dark bronze louvres between the same fins. Real geometry (wall strips), so the band is
    there in the web viewer too."""
    m, nt, out = new_mat("bk_mech")
    g = pf.geo(nt)
    P, N = g.outputs["Position"], g.outputs["Normal"]
    _, _, pz = sep(nt, P)
    tang = VM(nt, "NORMALIZE", VM(nt, "CROSS_PRODUCT", N, (0.0, 0.0, 1.0)))
    hc = VM(nt, "DOT_PRODUCT", P, tang, out=1)
    fin = M(nt, "LESS_THAN", M(nt, "ABSOLUTE", M(nt, "SUBTRACT", M(nt, "FRACT", M(nt, "DIVIDE", hc, PANEL)), 0.5)), 0.065)
    louvre = M(nt, "LESS_THAN", M(nt, "FRACT", M(nt, "DIVIDE", pz, 0.55)), 0.45)
    c = mix(nt, louvre, (0.045, 0.040, 0.035, 1), (0.22, 0.19, 0.15, 1))
    c = mix(nt, fin, c, (0.82, 0.83, 0.85, 1))
    b = nd(nt, "ShaderNodeBump", {"Strength": 0.6, "Distance": 0.12})
    nt.links.new(M(nt, "ADD", fin, M(nt, "MULTIPLY", louvre, 0.3)), b.inputs["Height"])
    p = principled(nt, c, M(nt, "SUBTRACT", 0.55, M(nt, "MULTIPLY", fin, 0.39)), M(nt, "MAXIMUM", 0.4, fin), normal=b.outputs[0])
    nt.links.new(p.outputs[0], out.inputs[0])
    pf.viewer_color(m, (0.045, 0.040, 0.035), 0.55, 0.4)
    pf.viewer_facade(m, floor=0.55, panel=PANEL, sill=0.45, fin=0.065, spandrel=(0.22, 0.19, 0.15), fin_color=(0.82, 0.83, 0.85), vary=0.0, lit=0.0)
    return m


def aviation(tips):
    """Obstruction lights: a steady red lamp on the nose of every setback, and the white strobe at the tip
    (40 flashes a minute). Lit by day too, as the real ones are; they only read at dusk and at night."""
    import bpy
    k = {"day": 0.6, "sunset": 25.0, "night": 60.0}[pf.tod()]      # by day a lamp is a dark red lens, not a glowing dot
    red = pf.emit_mat("bk_avi_red", (1.0, 0.03, 0.02), k)
    pf.viewer_emission(red, (1.0, 0.05, 0.03), 3.0)
    m, nt, out = new_mat("bk_avi_strobe")
    e = nd(nt, "ShaderNodeEmission", {"Color": (0.95, 0.97, 1.0, 1)})
    nt.links.new(pf.time_value(nt, lambda t: k * 6.0 if (t * 40.0 / 60.0) % 1.0 < 0.12 else k * 0.15), e.inputs["Strength"])
    nt.links.new(e.outputs[0], out.inputs[0])
    pf.viewer_emission(m, (0.95, 0.97, 1.0), 3.0)
    bm = bmesh.new()
    for x, y, z in tips:
        r = math.hypot(x, y)
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.55,
                                  matrix=__import__("mathutils").Matrix.Translation((x, y, z)))
        pf.beam(bm, (x, y, z - 1.6), (x, y, z - 0.3), 0.14, 0.14, mat=0)      # its own stem, foot on the wind screen's top
    for z, rp in ((772.6, 0.95), (796.5, 0.85), (813.4, 0.78)):      # on the pipe's collars: ring radius = pipe radius + 0.2
        for a in (0.0, 2.094, 4.189):
            bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.45,
                                      matrix=__import__("mathutils").Matrix.Translation((rp * math.cos(a), rp * math.sin(a), z + 0.3)))
    for f in bm.faces:
        f.material_index = 0
    n0 = len(bm.faces)
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=0.7, matrix=__import__("mathutils").Matrix.Translation((0, 0, TOP + 0.4)))
    for f in list(bm.faces)[n0:]:
        f.material_index = 1
    o = mesh_obj("bk_aviation", bm, [red, m], smooth=True)
    o.visible_shadow = False


# ---------------------------------------------------------------- the Dubai Fountain
# In the lake south-east of the tower: 275 m long, five circles and two arcs (The Dubai Fountain, Wikipedia). The map
# has only its pin (113, -197). The layout below is read off the photos taken straight down from the tower (two large
# rings, three small ones, joined by one long arc bowed toward the tower): an approximation, not a survey.
F_C, F_BEAR = (102.0, -230.0), 66.0
JETS = []            # (object, phase, height, burst): the film moves them; the web viewer gets none (they would stand frozen)


def fountain(mp):
    import bpy
    u = (math.sin(math.radians(F_BEAR)), math.cos(math.radians(F_BEAR)))
    n = (-u[1], u[0])
    at = lambda s, t: (F_C[0] + u[0] * s + n[0] * t, F_C[1] + u[1] * s + n[1] * t)
    rings = [(-95.0, 0.0, 20.0), (-126.0, -13.0, 10.0), (86.0, 0.0, 20.0), (118.0, -10.0, 10.0), (54.0, 17.0, 9.0)]
    arc = [at(s, 22.0 * (1.0 - (s / 137.0) ** 2)) for s in [-137.0 + 274.0 * i / 60 for i in range(61)]]
    wet = lambda q: mp.in_water(q[0], q[1])
    pipe = simple_mat("bk_fountain_pipe", (0.02, 0.10, 0.12), 0.35, 0.3)        # seen through a hand of water
    bm = bmesh.new()
    spots = []
    run = [q for q in arc if wet(q)]
    if len(run) > 1:
        pf.ribbon(bm, run, 0.45, 0.12, 0)
        spots += [(q, False) for q in run[::1]]
    for s, t, r in rings:
        c = at(s, t)
        if not wet(c):
            continue
        circ = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in [2 * math.pi * i / 48 for i in range(49)]]
        pf.ribbon(bm, circ, 0.45, 0.12, 0)
        spots += [(q, False) for q in circ[:-1:4] if wet(q)] + [(c, True)]
    if not len(bm.faces):
        bm.free()
        return
    mesh_obj("bk_fountain", bm, [pipe])
    jet_h = lambda i, burst: 62.0 if burst else 14.0 + 8.0 * math.sin(i * 0.9)
    if pf.arg("jets", "1") == "0":
        return
    if pf.arg("export") == "web":               # the page draws the jets itself from these numbers (same show)
        for i, (q, burst) in enumerate(spots):
            pf.jet(None, q[0], q[1], 0.15, jet_h(i, burst), i * 0.37, burst)
        return
    # the jets: one column of spray per nozzle (a volume, not a surface: water in the air is mist), unit height,
    # stretched every frame
    m, nt, out = new_mat("bk_fountain_water")
    # One constant density: Cycles solves a uniform volume in one step. A density that varies inside the column
    # (noise, a fade with height) made every frame of the film four times slower, even with the jets out of shot.
    v = nd(nt, "ShaderNodeVolumePrincipled", {"Color": (0.93, 0.96, 1.0, 1), "Anisotropy": 0.5, "Density": float(pf.arg("jetd", 0.5 if NIGHT else 1.1))})
    if not NIGHT:           # white water: the shaded side of a spray column is still white foam, not sky-blue smoke
        v.inputs["Emission Color"].default_value = (1.0, 1.0, 1.0, 1)
        v.inputs["Emission Strength"].default_value = float(pf.arg("jetk", 0.7))
    if NIGHT:                                   # lit from the nozzles: warm white
        v.inputs["Emission Color"].default_value = (1.0, 0.84, 0.60, 1)
        v.inputs["Emission Strength"].default_value = float(pf.arg("jetk", 0.05))
    nt.links.new(v.outputs[0], out.inputs["Volume"])
    bm = bmesh.new()
    lathe(bm, [(0.10, 0.0), (0.14, 0.45), (0.24, 0.80), (0.22, 0.94), (0.04, 1.0)], seg=10, cap_top=True, cap_bottom=True)
    me = bpy.data.meshes.new("bk_jet")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    for i, (q, burst) in enumerate(spots):
        o = pf.link_obj(bpy.data.objects.new("bk_jet", me))
        o.location = (q[0], q[1], 0.15)
        o.visible_shadow = False
        pf.jet(o, q[0], q[1], 0.15, jet_h(i, burst), i * 0.37, burst)
    pf.jets_update(0.0)


def update(frame, t):
    """The fountain's show: a wave running along the nozzles, and the big shooters at the ring centres firing for
    four seconds in every twelve."""
    pass        # the jets move with pf.jets_update (engine), the same show in the film and on the page


def facing_k(nt, k=0.7, p=1.5):
    lw = nd(nt, "ShaderNodeLayerWeight", {"Blend": 0.5})
    return M(nt, "SUBTRACT", 1.0, M(nt, "MULTIPLY", M(nt, "POWER", lw.outputs["Facing"], p), k))


def mat_facade():
    """The curtain wall: silver reflective vision glass, a stainless spandrel at every floor, a polished fin on every
    mullion, dark louvre bands at the mechanical floors. World position drives it, so every tier lines up."""
    m, nt, out = new_mat("bk_facade")
    g = pf.geo(nt)
    P, N = g.outputs["Position"], g.outputs["Normal"]
    _, _, pz = sep(nt, P)
    tang = VM(nt, "NORMALIZE", VM(nt, "CROSS_PRODUCT", N, (0.0, 0.0, 1.0)))
    hc = VM(nt, "DOT_PRODUCT", P, tang, out=1)
    fu = M(nt, "FRACT", M(nt, "DIVIDE", hc, PANEL))
    fv = M(nt, "FRACT", M(nt, "DIVIDE", pz, FLOOR))
    fin = M(nt, "LESS_THAN", M(nt, "ABSOLUTE", M(nt, "SUBTRACT", fu, 0.5)), 0.065)
    span = M(nt, "LESS_THAN", fv, 0.27)
    mech = 0.0
    for z0, z1 in MECH:
        band = M(nt, "MULTIPLY", M(nt, "GREATER_THAN", pz, z0), M(nt, "LESS_THAN", pz, z1))
        mech = band if mech == 0.0 else M(nt, "MAXIMUM", mech, band)
    louvre = M(nt, "LESS_THAN", M(nt, "FRACT", M(nt, "DIVIDE", pz, 0.55)), 0.45)
    wn = nd(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    nt.links.new(comb(nt, M(nt, "FLOOR", M(nt, "DIVIDE", hc, PANEL)), M(nt, "FLOOR", M(nt, "DIVIDE", pz, FLOOR)),
                      M(nt, "ROUND", M(nt, "MULTIPLY", M(nt, "ARCTAN2", sep(nt, N)[1], sep(nt, N)[0]), 20.0))), wn.inputs["Vector"])
    rnd = wn.outputs["Value"]
    # colours (linear): the glass is a silver mirror with a blue cast; it shows the sky, so it carries little of its own
    # a step darker than the stainless ribs: silver-blue, a little lighter than a clear sky and darker than haze
    # (refs/cc_101, 2024-01; cc_01, 2015)
    glass = mix(nt, rnd, (0.38, 0.46, 0.55, 1), (0.47, 0.55, 0.63, 1))
    c = mix(nt, span, glass, (0.62, 0.64, 0.66, 1))
    c = mix(nt, mech, c, mix(nt, louvre, (0.045, 0.040, 0.035, 1), (0.22, 0.19, 0.15, 1)))
    c = mix(nt, fin, c, (0.82, 0.83, 0.85, 1))
    rough = M(nt, "ADD", 0.05, M(nt, "MULTIPLY", rnd, 0.07))
    rough = M(nt, "ADD", rough, M(nt, "MULTIPLY", span, 0.26))
    rough = M(nt, "MAXIMUM", rough, M(nt, "MULTIPLY", mech, 0.55))
    rough = M(nt, "ADD", M(nt, "MULTIPLY", rough, M(nt, "SUBTRACT", 1.0, fin)), M(nt, "MULTIPLY", fin, 0.16))
    metal = M(nt, "MAXIMUM", M(nt, "SUBTRACT", 0.82, M(nt, "MULTIPLY", mech, 0.45)), fin)
    b = nd(nt, "ShaderNodeBump", {"Strength": 0.5, "Distance": 0.12})
    nt.links.new(M(nt, "ADD", M(nt, "MULTIPLY", fin, 1.0), M(nt, "MULTIPLY", M(nt, "MAXIMUM", span, M(nt, "MULTIPLY", mech, louvre)), 0.25)),
                 b.inputs["Height"])
    p = principled(nt, c, rough, metal, spec=0.8, normal=b.outputs[0])
    nt.links.new(p.outputs[0], out.inputs[0])
    if NIGHT or SUNSET:
        # At night the glass stays dark and mirrors the city; cool white light runs up the fins (the tower's edges), a
        # little stronger high up; warm lit rooms are scattered all the way up (hotel and flats). Not a white glow.
        k = float(pf.arg("facadek", 1.2)) * (1.0 if NIGHT else 0.12)
        up = maprange(nt, pz, 100.0, 600.0, 0.8, 1.4)
        wash = M(nt, "MULTIPLY", up, M(nt, "ADD", 0.012, M(nt, "ADD", M(nt, "MULTIPLY", fin, 1.1), M(nt, "MULTIPLY", span, 0.04))))
        wash = M(nt, "MULTIPLY", wash, M(nt, "SUBTRACT", 1.0, M(nt, "MULTIPLY", mech, 0.85)))
        room = M(nt, "MULTIPLY", M(nt, "GREATER_THAN", rnd, 0.90), M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, span), M(nt, "LESS_THAN", pz, 585.0)))
        room = M(nt, "MULTIPLY", room, M(nt, "SUBTRACT", 1.0, mech))
        ecol = mix(nt, M(nt, "MINIMUM", M(nt, "MULTIPLY", room, 1.0), 1.0), (0.80, 0.90, 1.0, 1), (1.0, 0.72, 0.42, 1))
        e = M(nt, "ADD", M(nt, "MULTIPLY", wash, facing_k(nt, 0.85, 1.0)), M(nt, "MULTIPLY", room, 0.7))
        add_emission(m, ecol, M(nt, "MULTIPLY", e, k))
    pf.viewer_color(m, (0.42, 0.50, 0.59), 0.14, 0.8)
    pf.viewer_emission(m, (0.80, 0.90, 1.0), 0.32)
    pf.viewer_facade(m, floor=FLOOR, panel=PANEL, sill=0.27, fin=0.065, spandrel=(0.62, 0.64, 0.66), fin_color=(0.82, 0.83, 0.85),
                     vary=0.10, lit=0.05, lit_color=(1.0, 0.72, 0.42))
    return m


# ---------------------------------------------------------------- the stepped massing as one height field
# The tiers and the podium used to be separate prisms, each from the ground to its own height, so every wing wall ran
# on through the walls of its neighbours and the podium (hidden inside, but crossing them: `pf inspect` piercing).
# The real tower is one solid whose height steps from tier to tier. So: every outline is a layer with a top; the
# surface height at a point is the tallest layer over it; a wall stands exactly where that height changes (from the
# lower side to the higher side, and up to the parapet), and a roof lies exactly where it is flat. Nothing is
# buried, nothing crosses, every crown and lamp is placed on a wall top that really is exposed.

def _pip(x, y, poly, bb):
    if x < bb[0] or x > bb[2] or y < bb[1] or y > bb[3]:
        return False
    c, j = False, len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


class Field:
    def __init__(self, layers):
        """layers: [(outline ccw, top z, kind)]. Taller wins; on a tie the first."""
        self.L = layers
        self.bb = [(min(p[0] for p in l[0]), min(p[1] for p in l[0]), max(p[0] for p in l[0]), max(p[1] for p in l[0])) for l in layers]

    def at(self, x, y):
        best, kind = 0.0, None
        for (pts, top, k), bb in zip(self.L, self.bb):
            if top > best and _pip(x, y, pts, bb):
                best, kind = top, k
        return best, kind

    def edges(self):
        out = []
        for li, (pts, top, k) in enumerate(self.L):
            for i in range(len(pts)):
                out.append((pts[i], pts[(i + 1) % len(pts)], li))
        return out

    def cut_edges(self):
        """Every outline edge split where any other outline edge crosses or touches it: [(edge index, [t, ...])]."""
        E = self.edges()
        cuts = [[0.0, 1.0] for _ in E]
        eps = 1e-9
        for i, (a, b, _) in enumerate(E):
            ax0, ax1 = min(a[0], b[0]), max(a[0], b[0])
            ay0, ay1 = min(a[1], b[1]), max(a[1], b[1])
            rx, ry = b[0] - a[0], b[1] - a[1]
            for j in range(i + 1, len(E)):
                c, d, _ = E[j]
                if max(c[0], d[0]) < ax0 - 1e-6 or min(c[0], d[0]) > ax1 + 1e-6 or max(c[1], d[1]) < ay0 - 1e-6 or min(c[1], d[1]) > ay1 + 1e-6:
                    continue
                sx, sy = d[0] - c[0], d[1] - c[1]
                den = rx * sy - ry * sx
                if abs(den) < 1e-12:
                    continue
                t = ((c[0] - a[0]) * sy - (c[1] - a[1]) * sx) / den
                u = ((c[0] - a[0]) * ry - (c[1] - a[1]) * rx) / den
                if -eps <= t <= 1 + eps and -eps <= u <= 1 + eps:
                    cuts[i].append(min(1.0, max(0.0, t)))
                    cuts[j].append(min(1.0, max(0.0, u)))
        return E, cuts

    def walls(self, probe=0.03):
        """Wall pieces where the surface height changes: [(p, q, lo, hi, kind of the higher side)], the higher side on the left of p->q."""
        E, cuts = self.cut_edges()
        out, seen = [], set()
        for (a, b, _), ts in zip(E, cuts):
            ts = sorted(set(round(t, 9) for t in ts))
            for t0, t1 in zip(ts, ts[1:]):
                p = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
                q = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
                L = math.hypot(q[0] - p[0], q[1] - p[1])
                if L < 0.02:
                    continue
                mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                nx, ny = -(q[1] - p[1]) / L * probe, (q[0] - p[0]) / L * probe
                hl, kl = self.at(mx + nx, my + ny)
                hr, kr = self.at(mx - nx, my - ny)
                if abs(hl - hr) < 1e-6:
                    continue
                key = (tuple(sorted(((round(p[0], 3), round(p[1], 3)), (round(q[0], 3), round(q[1], 3))))), round(min(hl, hr), 3), round(max(hl, hr), 3))
                if key in seen:
                    continue
                seen.add(key)
                if hl > hr:
                    out.append((p, q, hr, hl, kl))
                else:
                    out.append((q, p, hl, hr, kr))
        return out

    def roofs(self):
        """Flat roofs as trapezoid slabs: [(x0, x1, (ya0, ya1), (yb0, yb1), height, kind)] (ya < yb at both x)."""
        E, cuts = self.cut_edges()
        xs = set()
        for (a, b, _), ts in zip(E, cuts):
            for t in ts:
                xs.add(round(a[0] + (b[0] - a[0]) * t, 6))
        xs = sorted(xs)
        self.xs = xs
        info = [(min(a[0], b[0]), max(a[0], b[0]), a, b, li) for a, b, li in E]
        out = []
        for x0, x1 in zip(xs, xs[1:]):
            if x1 - x0 < 1e-5:
                continue
            xm = (x0 + x1) / 2
            per = {}
            for k, (lo, hi, a, b, li) in enumerate(info):
                if lo < xm < hi:
                    y = a[1] + (xm - a[0]) / (b[0] - a[0]) * (b[1] - a[1])
                    per.setdefault(li, []).append((y, k))
            iv = []
            for li, cr in per.items():
                cr.sort()
                for (ya, ka), (yb, kb) in zip(cr[0::2], cr[1::2]):
                    iv.append((ya, ka, yb, kb, self.L[li][1], self.L[li][2]))
            if not iv:
                continue
            ys = sorted({r[0] for r in iv} | {r[2] for r in iv})
            edge_at = {}
            for r in iv:
                edge_at.setdefault(round(r[0], 7), r[1])
                edge_at.setdefault(round(r[2], 7), r[3])
            segs = []
            for ya, yb in zip(ys, ys[1:]):
                if yb - ya < 1e-7:
                    continue
                ym = (ya + yb) / 2
                top, kind = 0.0, None
                for r in iv:
                    if r[0] <= ym <= r[2] and r[4] > top:
                        top, kind = r[4], r[5]
                if kind is None:
                    continue
                if segs and segs[-1][4] == top and segs[-1][5] == kind and abs(segs[-1][3] - ya) < 1e-7:
                    segs[-1][3], segs[-1][1] = yb, edge_at[round(yb, 7)]
                else:
                    segs.append([edge_at[round(ya, 7)], edge_at[round(yb, 7)], ya, yb, top, kind])
            for ea, eb, ya, yb, top, kind in segs:
                def yat(k, x):
                    lo, hi, a, b, li = info[k]
                    return a[1] + (x - a[0]) / (b[0] - a[0]) * (b[1] - a[1])
                out.append((x0, x1, (yat(ea, x0), yat(ea, x1)), (yat(eb, x0), yat(eb, x1)), top, kind))
        # slabs that continue straight into the next one (same two edge lines, same height) become one longer quad:
        # far fewer faces, and no sliver quads side by side
        merged, open_ = [], {}
        for x0, x1, (a0, a1), (b0, b1), top, kind in out:
            k = (top, kind, round(a0, 4), round(b0, 4), round(x0, 4))
            m = open_.pop(k, None)
            if m is not None and abs((a1 - a0) / (x1 - x0) - (m[2][1] - m[2][0]) / (m[1] - m[0])) < 1e-6 \
                    and abs((b1 - b0) / (x1 - x0) - (m[3][1] - m[3][0]) / (m[1] - m[0])) < 1e-6:
                m[1], m[2], m[3] = x1, (m[2][0], a1), (m[3][0], b1)
            else:
                m = [x0, x1, (a0, a1), (b0, b1), top, kind]
                merged.append(m)
            open_[(top, kind, round(a1, 4), round(b1, 4), round(x1, 4))] = m
        return [tuple(m) for m in merged]



def offset_poly(pts, d):
    """A convex-ish outline pushed out by d metres along its corner bisectors (a hairline of air round the tower)."""
    pts = ccw(pts)
    n, out = len(pts), []
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        e1 = (b[0] - a[0], b[1] - a[1])
        e2 = (c[0] - b[0], c[1] - b[1])
        l1, l2 = math.hypot(*e1) or 1.0, math.hypot(*e2) or 1.0
        n1, n2 = (e1[1] / l1, -e1[0] / l1), (e2[1] / l2, -e2[0] / l2)
        bx, by = n1[0] + n2[0], n1[1] + n2[1]
        bl = math.hypot(bx, by)
        if bl < 0.3:
            out.append((b[0] + n1[0] * d, b[1] + n1[1] * d))
        else:
            k = d / max(0.5, (bx * n1[0] + by * n1[1]) / bl) / bl
            out.append((b[0] + bx * k, b[1] + by * k))
    return out


def _quad_wall(bm, p, q, z0, z1, mat):
    if z1 - z0 < 1e-4:
        return
    bm.faces.new((bm.verts.new((p[0], p[1], z0)), bm.verts.new((q[0], q[1], z0)),
                  bm.verts.new((q[0], q[1], z1)), bm.verts.new((p[0], p[1], z1)))).material_index = mat


def tower(parts):
    facade = mat_facade()
    terrace = simple_mat("bk_terrace", (0.33, 0.33, 0.32), 0.85)
    steel = simple_mat("bk_steel", (0.74, 0.75, 0.77), 0.22, 1.0)
    stone = simple_mat("bk_podium_stone", (0.60, 0.55, 0.46), 0.6, bump=0.08)
    pglass = look.mat_glass("bk_podium_glass", (0.10, 0.15, 0.18), mullion=2.2)
    garden = simple_mat("bk_garden", (0.06, 0.13, 0.035), 0.9, bump=0.3, bscale=3.0)
    if NIGHT:
        add_emission(steel, (0.85, 0.92, 1.0), float(pf.arg("spirek", 1.6)))
        add_emission(pglass, (1.0, 0.78, 0.50), float(pf.arg("podiumk", 1.4)))
    pf.viewer_emission(steel, (0.85, 0.92, 1.0), 0.5)
    pf.viewer_emission(pglass, (1.0, 0.78, 0.50), 0.35)

    mech = mat_mech()
    # every outline is a layer of one height field: the tiers (30 to 715 m), the three small pinnacle tiers (to 760 m)
    # and the podium (three terraces on each long wing, a glazed pavilion between them)
    layers = []
    for h, pts in parts:
        if 30.0 <= h <= 715.0:
            layers.append((ccw(pts), h, "tier"))      # raw outlines: neighbours share exact edges, so no sliver walls
        elif 715.0 < h < 800.0:
            layers.append((ccw(pts), h, "pin"))
        elif h < 30.0:
            if max(math.hypot(*q) for q in pts) > 60.0:
                for rmax, top in ((1e9, 5.0), (78.0, 10.0), (62.0, 15.0)):
                    layers.append((ccw(clamp_r(pts, rmax) if rmax < 1e8 else pts), top, "wing"))
            else:
                layers.append((ccw(pts), 12.0, "lobe"))
    # the pipe's 2.1 m shaft from the core roof to 772 m is a layer too: the mapped petal tiers wrap tight round it
    # (0.5 m from the axis), so a separate cylinder would run through their walls
    layers.append(([(1.05 * math.cos(2 * math.pi * k / 24), 1.05 * math.sin(2 * math.pi * k / 24)) for k in range(24)], 772.0, "pin"))
    F = Field(layers)

    # one welded, closed surface for the whole massing (tiers, podium, petal tiers): slots 0 facade, 1 terrace roof,
    # 2 mechanical louvres, 3 podium stone, 4 podium glass, 5 garden, 6 steel
    bm, crowns = bmesh.new(), bmesh.new()
    roofs = F.roofs()

    rv = {}
    for x0, x1, (ya0, ya1), (yb0, yb1), top, kind in roofs:
        rv.setdefault(round(top, 3), []).extend([(x0, ya0), (x1, ya1), (x1, yb1), (x0, yb0)])

    def splits(p, q, zs):
        """Roof corners lying on the wall's line at its bottom or top level, in order from p to q: the wall is cut there so
        wall and roofs share vertices and weld into one surface."""
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        ts = set()
        for z in zs:
            for x, y in rv.get(round(z, 3), ()):
                t = (x - p[0]) * ux + (y - p[1]) * uy
                if 2e-4 < t < L - 2e-4 and abs((x - p[0]) * uy - (y - p[1]) * ux) < 2e-4:
                    ts.add(round(t, 4))
        return [(p[0] + ux * t, p[1] + uy * t) for t in sorted(ts)]

    def quad_wall(bm, p, q, z0, z1, mat, spl=()):
        pts = [p] + list(spl) + [q]
        for u, v in zip(pts, pts[1:]):
            _quad_wall(bm, u, v, z0, z1, mat)

    PAR = 0.30                                   # wind screen thickness
    nose = {}                                    # tier height -> its exposed corner farthest from the axis
    for p, q, lo, hi, kind in F.walls():
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        nx, ny = -(q[1] - p[1]) / L, (q[0] - p[0]) / L          # left = the higher side
        spl = splits(p, q, (lo, hi))
        if kind == "tier":
            top = hi + 1.8                                      # the wall stands on above the roof as the terrace's wind screen
            cuts = sorted({lo, hi, top} | {z for b in MECH for z in b if lo < z < top})
            for za, zb in zip(cuts, cuts[1:]):
                zm = (za + zb) / 2
                quad_wall(bm, p, q, za, zb, 2 if any(a <= zm <= b for a, b in MECH) else 0, spl)
            # the screen is a real 0.3 m slab: inner face, flat top. Everything of the crown stands ON that top
            # (resting on it, not sunk into it), so nothing is buried and nothing floats.
            p2, q2 = (p[0] + nx * PAR, p[1] + ny * PAR), (q[0] + nx * PAR, q[1] + ny * PAR)
            quad_wall(bm, q2, p2, hi, top, 0)
            bm.faces.new((bm.verts.new((p[0], p[1], top)), bm.verts.new((q[0], q[1], top)),
                          bm.verts.new((q2[0], q2[1], top)), bm.verts.new((p2[0], p2[1], top)))).material_index = 6
            # rail on the slab's outer edge, fins and lamp on its inner part, so no fin ever pierces the rail sheet
            pf.wall(crowns, [(p[0] + nx * 0.04, p[1] + ny * 0.04), (q[0] + nx * 0.04, q[1] + ny * 0.04)], 0.0, top, top + 0.35, 0)
            mx, my = nx * 0.19, ny * 0.19
            n = max(1, int(L / PANEL))
            for k in range(n):
                f = (k + 0.5) / n
                x, y = p[0] + (q[0] - p[0]) * f + mx, p[1] + (q[1] - p[1]) * f + my
                if any(F.at(x + dx, y + dy)[0] > hi + 0.5 for dx in (-0.3, 0.0, 0.3) for dy in (-0.3, 0.0, 0.3)):
                    continue                                    # a taller wall right beside it (concave corner): no fin there
                pf.beam(crowns, (x, y, top), (x, y, top + 1.2), 0.11, 0.11, mat=0)           # fin tip
            for c in (p, q):
                if hi not in nose or math.hypot(*c) > math.hypot(*nose[hi][0]):
                    nose[hi] = (c, (c[0] + mx, c[1] + my))
        elif kind == "pin":
            quad_wall(bm, p, q, lo, hi, 6, spl)
        elif kind == "wing":
            quad_wall(bm, p, q, lo, hi, 3, spl)
            quad_wall(bm, p, q, hi, hi + 1.1, 4, spl)             # glass balustrade
        else:
            quad_wall(bm, p, q, lo, hi, 4, spl)
    RM = {"tier": 1, "pin": 6, "wing": 5, "lobe": 6}
    for x0, x1, (ya0, ya1), (yb0, yb1), top, kind in roofs:
        pts = [(x0, ya0), (x1, ya1), (x1, yb1), (x0, yb0)]
        try:
            bm.faces.new([bm.verts.new((x, y, top)) for x, y in pts]).material_index = RM[kind]
            bm.faces.new([bm.verts.new((x, y, 0.0)) for x, y in pts[::-1]]).material_index = 3     # floor: the surface is closed
        except ValueError:
            pass
    # the lamp (ball on a stem, built in aviation()) stands on the screen's top at the corner
    tips = []
    for hi, (c, cin) in sorted(nose.items()):
        tips.append((cin[0], cin[1], hi + 1.8 + 1.6))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    # welding can leave stacked duplicate faces and slivers: drop them
    bm.verts.index_update()
    bm.normal_update()
    seen_f, kill = set(), []
    for f in bm.faces:
        key = (frozenset(v.index for v in f.verts), round(f.normal.z, 1))
        if f.calc_area() < 1e-4 or len(set(v.index for v in f.verts)) < 3 or key in seen_f:
            kill.append(f)
        seen_f.add(key)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    mesh_obj("bk_tiers", bm, [facade, terrace, mech, stone, pglass, garden, steel], smooth=False)
    mesh_obj("bk_crowns", crowns, [steel], smooth=False)
    aviation(tips)

    # the pinnacle: the three small steel-clad petal tiers the map gives (720 / 740 / 760 m) stand on the core round the
    # shaft; above 772 m the pipe tapers on its own
    pipe = bmesh.new()
    lathe(pipe, [(1.05, 772.0), (0.75, 772.6), (0.75, 796.0), (0.675, 796.5), (0.675, 813.0), (0.60, 813.4),
                (0.60, 828.0), (0.10, 828.3), (0.05, TOP)], seg=24, mat=0, cap_top=True)
    mesh_obj("bk_pinnacle", pipe, [steel], smooth=True)


def build(mp):
    parts = mapped_parts()
    if len(parts) < 20:
        raise RuntimeError("the map has only %d tower parts: run pf map again (Overpass, not the API fallback)" % len(parts))
    tower(parts)
    fountain(mp)
    return {"height": TOP}
