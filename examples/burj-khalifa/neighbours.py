"""The named neighbours of the Burj Khalifa, built by hand on their mapped outlines (OpenStreetMap).

What each should look like comes from published facts and from the photos in refs/. Capture dates matter here: the
district changed after 2014 (Dubai Opera 2016, Apple Dubai Mall terrace 2017, Fashion Avenue extension 2018, Address
Downtown re-clad 2018), so every part names the photo and year it is taken from:

    Souk Al Bahar, lake front    cc_175 (2014) for the measurements, unchanged in cc_193 (2020-02) and web_10 (2021 or later)
    Souk Al Bahar, bridge side   cc_173 (2023-08), cc_187 (2023-09), cc_177 (2018-04)
    Souk bridge                  cc_173 (2023-08), cc_177 (2018-04), cc_190 / cc_192 (stone lattice, undated)
    quay, railing, lamp posts    web_04 (recent, undated), cc_113 (2014), cc_194 (lamp, undated)
    abras                        cc_193 (2020-02), web_04 / web_27 (recent, undated)
    Fashion Avenue rotunda       cc_40 (2018-01)
    mall terraces, Apple terrace web_19 (aerial, recent, undated); Apple: Foster + Partners figures (56 m, 18 wings)
    Dubai Opera                  cc_184, cc_185 (undated, after the 2016 opening), cc_40 (2018-01)

Colours are estimates from those photos, not samples. Heights: Address Downtown 302 m to the spire tips, about
228 m to the top floor (Skyscraper Center); Dubai Opera 44 m (Werner Sobek); Souk Al Bahar lake front measured on
cc_175 against its mapped 87.6 m length (parapet 20.5 m, portal 22.9 m).

Their mapped stand-ins carry "drop": true in place.json "neighbours".

Everything that has to read at eye level is real geometry (reveals, arches, columns, rails), because a node shader
does not travel to the web viewer. Material names avoid "water", "lake", "pool", "sea", "grass" and "island": the
viewer keys its water and grass shaders on those words.
"""
import bmesh, json, math, os, random
from mathutils import Vector, Matrix
import pf_core as pf
import pf_look as look
from pf_core import nd, M, VM, mix, sep, new_mat, principled, simple_mat, add_emission, mesh_obj, lathe

NIGHT = pf.tod() == "night"


def lin(hexs):
    """'#D8C7A6' -> linear RGB."""
    v = [int(hexs[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)


STONE = (0.62, 0.50, 0.36)        # warm cream sandstone, low saturation: stays cream under the blue sky fill
TRIM = (0.70, 0.60, 0.46)         # the paler dressed stone of columns, cornices and sills
TIMBER = (0.040, 0.027, 0.018)    # dark stained wood: rails, screens, pergolas, window frames
MAP = None
OSM = None


def osm():
    global OSM
    if OSM is None:
        OSM = json.load(open(os.path.join(pf.PROJECT, "map", "osm.json")))
    return OSM


def mapped(name, part=None, raw=False):
    """The outline the map gives for a named building: [(x, y), ...] counter-clockwise (raw: as mapped)."""
    global MAP
    if MAP is None:
        MAP = osm()["buildings"]
    for b in MAP:
        n = (b.get("name_en") or "") + "|" + (b.get("name") or "")
        if name.lower() in n.lower() and (part is None or bool(b.get("part")) == part):
            p = [(float(x), float(y)) for x, y in b["p"]]
            return p if raw or pf.signed_area(p) > 0 else p[::-1]
    return None


def centre(pts):
    return sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)


def scaled(pts, k, c=None, shift=(0.0, 0.0)):
    cx, cy = c or centre(pts)
    return [(cx + (x - cx) * k + shift[0], cy + (y - cy) * k + shift[1]) for x, y in pts]


def prism(bm, pts, z0, z1, side=0, cap=None):
    from mathutils.geometry import tessellate_polygon
    n = len(pts)
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = side
    for t in tessellate_polygon([[Vector((x, y, 0.0)) for x, y in pts]]):
        (x0, y0), (x1, y1), (x2, y2) = (pts[k] for k in t)
        if (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) < 0:
            t = t[::-1]
        try:
            bm.faces.new([hi[k] for k in t]).material_index = side if cap is None else cap
        except ValueError:
            pass
        try:
            bm.faces.new([lo[k] for k in t[::-1]]).material_index = side         # the underside: every prism is a closed solid
        except ValueError:
            pass


def box(bm, x, y, w, d, z0, z1, rot=0.0, mat=0):
    pf.cube(bm, (x, y, (z0 + z1) / 2), (w, d, z1 - z0), rotz=rot, mat=mat)


def inset(pts, ds):
    """A counter-clockwise outline with edge i (pts[i] -> pts[i + 1]) moved inward by ds[i] metres."""
    n, lines = len(pts), []
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        lines.append((x0 - uy * ds[i], y0 + ux * ds[i], ux, uy))
    out = []
    for i in range(n):
        ax, ay, aux, auy = lines[i - 1]
        bx, by, bux, buy = lines[i]
        den = aux * buy - auy * bux
        if abs(den) < 1e-6:
            out.append((bx, by))
            continue
        t = ((bx - ax) * buy - (by - ay) * bux) / den
        out.append((ax + aux * t, ay + auy * t))
    return out


def seg_dist(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy or 1e-9
    t = max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / L2))
    return math.hypot(px - a[0] - dx * t, py - a[1] - dy * t)


def line_dist(px, py, pts, closed=False):
    return min(seg_dist(px, py, a, b) for a, b in zip(pts, pts[1:] + (pts[:1] if closed else [])))


# ---------------------------------------------------------------- materials
def wall_coords(nt):
    g = pf.geo(nt)
    P, N = g.outputs["Position"], g.outputs["Normal"]
    _, _, pz = sep(nt, P)
    tang = VM(nt, "NORMALIZE", VM(nt, "CROSS_PRODUCT", N, (0.0, 0.0, 1.0)))
    return VM(nt, "DOT_PRODUCT", P, tang, out=1), pz, sep(nt, N)[2]


def mat_stone(name, colour=STONE, course=0.45, block=0.95, rough=0.86, viewer=None):
    """Dressed sandstone: coursed blocks with fine dark joints, a small change of tone from block to block and a
    slower one across the wall, and a fine grain. The viewer gets the plain colour (the depth there is geometry)."""
    m, nt, out = new_mat(name)
    hc, pz, nz = wall_coords(nt)
    row = M(nt, "FLOOR", M(nt, "DIVIDE", pz, course))
    fz = M(nt, "FRACT", M(nt, "DIVIDE", pz, course))
    hu = M(nt, "ADD", M(nt, "DIVIDE", hc, block), M(nt, "MULTIPLY", M(nt, "FRACT", M(nt, "MULTIPLY", row, 0.5)), 1.0))   # every other course shifted half a block
    fu = M(nt, "FRACT", hu)
    upright = M(nt, "LESS_THAN", M(nt, "ABSOLUTE", nz), 0.5)
    joint = M(nt, "MULTIPLY", upright, M(nt, "MAXIMUM", M(nt, "LESS_THAN", fz, 0.028), M(nt, "LESS_THAN", fu, 0.014)))
    wn = nd(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="2D")
    nt.links.new(pf.comb(nt, M(nt, "FLOOR", hu), row, 0.0), wn.inputs["Vector"])
    P = pf.geo(nt).outputs["Position"]
    tone = M(nt, "MULTIPLY", pf.maprange(nt, wn.outputs["Value"], 0.0, 1.0, 0.93, 1.05),
             pf.maprange(nt, pf.noise_t(nt, P, 0.09, 3, 0.5), 0.3, 0.7, 0.93, 1.05))
    # weathering (cc_193 2020, cc_175 2014, cc_173 2023: patchy lime plaster over the ashlar, a dirty band at the foot, rain streaks)
    plaster = pf.maprange(nt, pf.noise_t(nt, P, 0.11, 3, 0.55), 0.56, 0.68, 0.0, 1.0)          # patches where the coursing is rendered over
    joint = M(nt, "MULTIPLY", joint, M(nt, "SUBTRACT", 1.0, M(nt, "MULTIPLY", plaster, 0.85)))
    c = mix(nt, 1.0, (*colour, 1), tone, "MULTIPLY")
    c = mix(nt, M(nt, "MULTIPLY", plaster, 0.6), c, (colour[0] * 1.05, colour[1] * 1.04, colour[2] * 1.02, 1))
    c = mix(nt, M(nt, "MULTIPLY", joint, 0.5), c, (*[v * 0.58 for v in colour], 1))
    weather = pf.maprange(nt, pf.noise_t(nt, P, 0.05, 2, 0.5), 0.3, 0.7, 0.86, 1.06)
    foot = pf.maprange(nt, pz, 0.0, 1.8, 0.58, 1.0)                                              # splash and damp at the foot of every wall
    streak = pf.maprange(nt, pf.noise_t(nt, P, 0.9, 3, 0.5), 0.35, 0.75, 0.86, 1.0)             # run-off marks
    c = mix(nt, 1.0, c, M(nt, "MULTIPLY", M(nt, "MULTIPLY", weather, foot), streak), "MULTIPLY")
    hgt = M(nt, "ADD", M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, joint), 0.7), M(nt, "MULTIPLY", pf.noise_t(nt, P, 9.0, 5, 0.6), 0.3))
    b = nd(nt, "ShaderNodeBump", {"Strength": 0.45, "Distance": 0.03})
    nt.links.new(hgt, b.inputs["Height"])
    p = principled(nt, c, rough, 0.0, spec=0.3, normal=b.outputs[0])
    nt.links.new(p.outputs[0], out.inputs[0])
    if NIGHT:                                      # washed amber from the ground lights, fading with height
        add_emission(m, (1.0, 0.60, 0.27, 1), pf.maprange(nt, pz, 0.0, 22.0, 0.16, 0.02))
    pf.viewer_color(m, viewer or (colour[0] * 1.06, colour[1], colour[2] * 0.88), rough, 0.0)      # a little warmer in the viewer, whose sky fill is bluer
    pf.viewer_emission(m, (1.0, 0.60, 0.27), 0.05)
    return m


def lit_mat(name, colour, rough, glow, night, viewer, metal=0.0, vary=0.0):
    """A constant surface that glows after dark (windows, shop fronts, lanterns): warm, well under 1 so that nothing
    clips to white under the night exposure. vary: how much the glow differs from room to room (a slow noise over the wall)."""
    m = simple_mat(name, colour, rough, metal)
    if NIGHT and night > 0:
        nt = m.node_tree
        st = night if not vary else pf.maprange(nt, pf.noise_t(nt, pf.geo(nt).outputs["Position"], 0.45, 2, 0.5), 0.32, 0.68, night * (1.0 - vary), night)
        add_emission(m, (*glow, 1), st)
    if viewer > 0:
        pf.viewer_emission(m, glow, viewer)
    return m


# the material slots every Arabesque mesh uses, in this order
S, R, G, GL, T, C, SH, PT, TL, LT = range(10)


def arabesque_mats(prefix, stone=STONE, trim=TRIM):
    return [mat_stone(prefix + "_stone", stone),
            simple_mat(prefix + "_roof", tuple(v * 0.80 for v in lin("#C8B79A")), 0.9),
            simple_mat(prefix + "_glazing", (0.10, 0.14, 0.18), 0.03, 0.6),                                  # dark window panes
            lit_mat(prefix + "_glazing_lit", (0.10, 0.14, 0.18), 0.03, (1.0, 0.70, 0.40), 0.42, 0.32, metal=0.6, vary=0.75),   # the rooms lit at night
            simple_mat(prefix + "_timber", TIMBER, 0.55, bump=0.25, bscale=18.0),
            simple_mat(prefix + "_trim", trim, 0.8, bump=0.12, bscale=10.0),
            lit_mat(prefix + "_shopfront", (0.045, 0.040, 0.034), 0.25, (1.0, 0.64, 0.32), 0.40, 0.32, vary=0.4),    # arcade shop fronts: a soft glow
            simple_mat(prefix + "_pattern", (0.045, 0.060, 0.085), 0.6),                                    # the dark blue patterned tile of the portal
            simple_mat(prefix + "_tile", (0.16, 0.085, 0.05), 0.75, bump=0.3, bscale=6.0),                  # clay roof tiles
            simple_mat(prefix + "_lattice", (stone[0] * 0.74, stone[1] * 0.70, stone[2] * 0.64), 0.9, bump=0.5, bscale=30.0)]   # pierced and carved stone panels


# ---------------------------------------------------------------- a wall seen from outside
class Fr:
    """A wall plane from p0 to p1, seen from outside: `a` metres from left to right, z up, `d` metres toward the viewer.
    For a counter-clockwise outline the edges p[i] -> p[i + 1] are such frames."""

    def __init__(self, p0, p1):
        self.o = (float(p0[0]), float(p0[1]))
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        self.L = math.hypot(dx, dy) or 1e-9
        self.u = (dx / self.L, dy / self.L)
        self.n = (self.u[1], -self.u[0])

    def at(self, a, d=0.0):
        return self.o[0] + self.u[0] * a + self.n[0] * d, self.o[1] + self.u[1] * a + self.n[1] * d

    def v(self, bm, a, z, d=0.0):
        x, y = self.at(a, d)
        return bm.verts.new((x, y, z))

    def sub(self, a0, a1, d=0.0):
        return Fr(self.at(a0, d), self.at(a1, d))

    def left(self, a, d0, d1):
        """The end wall at `a` that faces left (from depth d0 at its left to d1)."""
        return Fr(self.at(a, d0), self.at(a, d1))

    def right(self, a, d0, d1):
        return Fr(self.at(a, d1), self.at(a, d0))

    def a_of(self, p):
        return (p[0] - self.o[0]) * self.u[0] + (p[1] - self.o[1]) * self.u[1]

    def d_of(self, p):
        return (p[0] - self.o[0]) * self.n[0] + (p[1] - self.o[1]) * self.n[1]


def fq(bm, F, a0, a1, z0, z1, d=0.0, mat=S):
    if a1 - a0 < 1e-4 or z1 - z0 < 1e-4:
        return
    bm.faces.new((F.v(bm, a0, z0, d), F.v(bm, a1, z0, d), F.v(bm, a1, z1, d), F.v(bm, a0, z1, d))).material_index = mat


def fpoly(bm, F, pts, d=0.0, mat=S):
    """A flat polygon [(a, z), ...] (counter-clockwise) on the wall plane, `d` metres proud of it."""
    bm.faces.new([F.v(bm, a, z, d) for a, z in pts]).material_index = mat


def flat(bm, F, a0, a1, d0, d1, z, mat=R, up=True):
    """A level quad (a floor, a deck, a soffit)."""
    q = [F.v(bm, a0, z, d1), F.v(bm, a1, z, d1), F.v(bm, a1, z, d0), F.v(bm, a0, z, d0)]
    bm.faces.new(q if up else q[::-1]).material_index = mat


def fbox(bm, F, a0, a1, z0, z1, d0, d1, mat=S, back=False, front=True, bottom=True, top=True):
    """A block on the wall: from depth d0 (behind) to d1 (toward the viewer)."""
    if front:
        fq(bm, F, a0, a1, z0, z1, d1, mat)
    P = lambda a, z, d: F.v(bm, a, z, d)
    for q in ((P(a0, z0, d0), P(a0, z0, d1), P(a0, z1, d1), P(a0, z1, d0)), (P(a1, z0, d1), P(a1, z0, d0), P(a1, z1, d0), P(a1, z1, d1))):
        bm.faces.new(q).material_index = mat
    if top:
        bm.faces.new((P(a0, z1, d1), P(a1, z1, d1), P(a1, z1, d0), P(a0, z1, d0))).material_index = mat
    if bottom:
        bm.faces.new((P(a0, z0, d0), P(a1, z0, d0), P(a1, z0, d1), P(a0, z0, d1))).material_index = mat
    if back:
        bm.faces.new((P(a1, z0, d0), P(a0, z0, d0), P(a0, z1, d0), P(a1, z1, d0))).material_index = mat


def post(bm, x, y, z0, z1, r, mat=0, seg=8, r1=None, cap=True):
    """An upright round bar (a column shaft, a lamp post, a trunk): seg sides, radius r at the foot, r1 at the top."""
    r1 = r if r1 is None else r1
    lo = [bm.verts.new((x + r * math.cos(2 * math.pi * i / seg), y + r * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
    hi = [bm.verts.new((x + r1 * math.cos(2 * math.pi * i / seg), y + r1 * math.sin(2 * math.pi * i / seg), z1)) for i in range(seg)]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = mat
    if cap:
        bm.faces.new(hi).material_index = mat
    return hi


def arch_pts(hw, zs, rise, n=5):
    """The head of an opening from its right springing over the apex to its left springing: [(a, z), ...].
    rise 0: a flat head. rise >= half-width: a pointed arch of two arcs struck from the springing line."""
    if rise <= 1e-6:
        return [(hw, zs), (-hw, zs)]
    c = (rise * rise - hw * hw) / (2.0 * hw)
    if c < 0:                                       # lower than a semicircle: a half ellipse
        return [(hw * math.cos(math.pi * i / (2 * n)), zs + rise * math.sin(math.pi * i / (2 * n))) for i in range(2 * n + 1)]
    Rr = hw + c
    th = math.acos(c / Rr)
    right = [(-c + Rr * math.cos(th * i / n), zs + Rr * math.sin(th * i / n)) for i in range(n + 1)]
    return right + [(-a, z) for a, z in right[-2::-1]]


def opening(bm, F, cell, ac, zb, w, h, rise=0.0, dep=0.5, wall=S, back=G, sill=True, n=5):
    """One recessed opening in the wall cell (a0, a1, z0, z1): the wall round it, the reveal `dep` deep and whatever
    closes it at the back (None: nothing, it is a passage). The opening is w wide and h tall from zb, its head an
    arch that rises `rise` (0: flat). Returns its outline."""
    a0, a1, z0, z1 = cell
    hw = w / 2.0
    zs = zb + h - rise
    fq(bm, F, a0, ac - hw, z0, z1, 0.0, wall)
    fq(bm, F, ac + hw, a1, z0, z1, 0.0, wall)
    fq(bm, F, ac - hw, ac + hw, z0, zb, 0.0, wall)
    arc = [(ac + a, z) for a, z in arch_pts(hw, zs, rise, n)]
    for p, q in zip(arc, arc[1:]):
        if z1 > min(p[1], q[1]) + 1e-4:
            fpoly(bm, F, [p, (p[0], z1), (q[0], z1), q], 0.0, wall)
    loop = [(ac - hw, zb), (ac + hw, zb)]
    if zs > zb + 1e-4:
        loop.append(arc[0])
    loop += arc[1:-1]
    if zs > zb + 1e-4:
        loop.append(arc[-1])
    if dep > 0:
        for i, (p, q) in enumerate(zip(loop, loop[1:] + loop[:1])):
            if i == 0 and not sill:
                continue
            bm.faces.new((F.v(bm, p[0], p[1]), F.v(bm, q[0], q[1]), F.v(bm, q[0], q[1], -dep), F.v(bm, p[0], p[1], -dep))).material_index = wall
    if back is not None:
        fpoly(bm, F, loop, -dep, back)
    return loop


def glaze(bm, F, ac, zb, w, h, rise, d, mat=T, nv=1, tr=(0.62,), bar=0.06):
    """The frame of a window at depth d: jambs, sill bar, nv mullions, transoms at shares `tr` of the upright part."""
    hw = w / 2.0
    zs = zb + h - rise
    fq(bm, F, ac - hw, ac - hw + bar, zb, zs, d, mat)
    fq(bm, F, ac + hw - bar, ac + hw, zb, zs, d, mat)
    fq(bm, F, ac - hw, ac + hw, zb, zb + bar, d, mat)
    for i in range(nv):
        a = ac - hw + w * (i + 1) / (nv + 1)
        fq(bm, F, a - bar / 2, a + bar / 2, zb, zs, d, mat)
    for t in tr:
        z = zb + (zs - zb) * t
        fq(bm, F, ac - hw, ac + hw, z - bar / 2, z + bar / 2, d, mat)
    fq(bm, F, ac - hw, ac + hw, zs - bar, zs, d, mat)
    if rise > 0:
        fq(bm, F, ac - bar / 2, ac + bar / 2, zs, zb + h - 0.04, d, mat)


def rail(bm, F, a0, a1, z, d, h=1.0, mat=T, step=0.17, posts=1.7):
    """A dark timber balustrade: top and bottom rail, slim balusters, a post every `posts` metres."""
    if a1 - a0 < 0.2:
        return
    fbox(bm, F, a0, a1, z + h - 0.07, z + h, d - 0.05, d + 0.05, mat, back=True)
    fbox(bm, F, a0, a1, z + 0.08, z + 0.13, d - 0.03, d + 0.03, mat, back=True)
    n = max(1, int((a1 - a0) / step))
    for i in range(1, n):
        a = a0 + (a1 - a0) * i / n
        fq(bm, F, a - 0.022, a + 0.022, z + 0.13, z + h - 0.07, d, mat)
    k = max(1, int(round((a1 - a0) / posts)))
    for i in range(k + 1):
        a = a0 + (a1 - a0) * i / k
        fbox(bm, F, a - 0.045, a + 0.045, z, z + h + 0.05, d - 0.055, d + 0.055, mat, back=True)


def string(bm, F, a0, a1, z, hgt=0.2, proud=0.12, mat=C):
    """A string course or coping with its top at z."""
    fbox(bm, F, a0, a1, z - hgt, z, 0.0, proud, mat)


def mashrabiya(bm, F, ac, zb, w, h, proj=0.6):
    """A projecting timber bay window: a dark box on a corbel under a cornice, its front a grid of small panes."""
    hw = w / 2.0
    fbox(bm, F, ac - hw, ac + hw, zb, zb + h, 0.0, proj, T)
    fbox(bm, F, ac - hw - 0.12, ac + hw + 0.12, zb + h, zb + h + 0.22, 0.0, proj + 0.12, T)
    fbox(bm, F, ac - hw + 0.18, ac + hw - 0.18, zb - 0.35, zb, 0.0, proj - 0.18, T)
    rows, cols = max(2, int(round(h / 1.45))), 3
    for r in range(rows):
        z0, z1 = zb + h * r / rows, zb + h * (r + 1) / rows
        fq(bm, F, ac - hw + 0.08, ac + hw - 0.08, z0 + 0.10, z0 + 0.42, proj + 0.03, PT)          # the carved panel under each tier
        for c in range(cols):
            a0, a1 = ac - hw + w * c / cols, ac - hw + w * (c + 1) / cols
            fq(bm, F, a0 + 0.08, a1 - 0.08, z0 + 0.50, z1 - 0.08, proj + 0.03, G)
        for Fs in (F.left(ac - hw, 0.0, proj), F.right(ac + hw, 0.0, proj)):
            fq(bm, Fs, 0.08, proj - 0.08, z0 + 0.50, z1 - 0.08, 0.03, G)


def hole(bm, F, cell, ac, row, rnd):
    """One opening of a given kind in its wall cell. row: (kind, sill height, width, height, rise of the arch)."""
    kind, zb, w, h, rise = row
    hw = w / 2.0
    if kind == "win":                               # a window in a deep reveal, on a stone sill
        opening(bm, F, cell, ac, zb, w, h, rise, 0.45, back=GL if rnd.random() < 0.27 else G)
        glaze(bm, F, ac, zb, w, h, rise, -0.40, T, nv=1 if w < 1.9 else 2)
        fbox(bm, F, ac - hw - 0.10, ac + hw + 0.10, zb - 0.12, zb, 0.0, 0.09, C)
    elif kind == "shop":                            # a ground-floor arch with a glazed shop front set back in it
        opening(bm, F, cell, ac, zb, w, h, rise, 0.9, back=SH, sill=False)
        glaze(bm, F, ac, zb, w, h, rise, -0.84, T, nv=2, tr=(0.74,))
    elif kind == "log":                             # a loggia: a deep arch, a door behind, a timber rail in front
        opening(bm, F, cell, ac, zb, w, h, rise, 1.4, back=G)
        glaze(bm, F, ac, zb, w * 0.62, h - rise, 0.0, -1.34, T, nv=1, tr=())
        rail(bm, F, ac - hw, ac + hw, zb, -0.14, 0.95)
    elif kind == "bal":                             # a door window onto a small balcony
        opening(bm, F, cell, ac, zb, w, h, rise, 0.45, back=GL if rnd.random() < 0.27 else G)
        glaze(bm, F, ac, zb, w, h, rise, -0.40, T, nv=1, tr=(0.7,))
        fbox(bm, F, ac - hw - 0.35, ac + hw + 0.35, zb - 0.20, zb, 0.0, 0.85, C)
        rail(bm, F, ac - hw - 0.30, ac + hw + 0.30, zb, 0.78, 0.95)
        for Fs in (F.left(ac - hw - 0.30, 0.0, 0.78), F.right(ac + hw + 0.30, 0.0, 0.78)):
            rail(bm, Fs, 0.0, 0.78, zb, 0.0, 0.95, posts=2.0)
    elif kind == "void":                            # a passage straight through the wall
        opening(bm, F, cell, ac, zb, w, h, rise, 0.5, back=None, sill=False)
    else:
        fq(bm, F, cell[0], cell[1], cell[2], cell[3])


def stretch(bm, F, a0, a1, z0, z1, rows, rnd, pitch=3.95):
    """A wall from a0 to a1 in equal bays about `pitch` wide, each with the openings in `rows` one above the other."""
    if not rows:
        fq(bm, F, a0, a1, z0, z1)
        return
    nb = max(1, int(round((a1 - a0) / pitch)))
    p = (a1 - a0) / nb
    zc = [z0] + [(r0[1] + r0[3] + r1[1]) / 2.0 for r0, r1 in zip(rows, rows[1:])] + [z1]
    for k in range(nb):
        for i, row in enumerate(rows):
            hole(bm, F, (a0 + k * p, a0 + (k + 1) * p, zc[i], zc[i + 1]), a0 + (k + 0.5) * p, row, rnd)


# ---------------------------------------------------------------- Arabesque building blocks
ZD, ZB, ZR, ZP, ZT = 6.0, 11.9, 19.6, 20.5, 22.1        # arcade deck, first-floor cornice, roof, parapet, raised bays (measured on cc_175)
SHOP = ("shop", 0.0, 2.7, 4.7, 1.55)
FIRST = ("win", 7.0, 1.5, 2.4, 0.0)
UP = [("win", 11.1, 1.45, 1.9, 0.0), ("win", 14.1, 1.45, 1.9, 0.0), ("win", 17.1, 1.45, 1.9, 0.0)]


def raised_bay(bm, F, a0, a1, z0, kind, rnd, zsplit=10.3, ztop=ZT, proj=0.4):
    """A bay that stands proud of the wall and breaks the parapet with two little ears, as on the lake front:
    'arch' a tall arched recess with balconies in it, 'mash' a two-storey timber mashrabiya, 'logs' two loggias."""
    w = a1 - a0
    Fp = F.sub(a0, a1, proj)
    ac = w / 2.0
    zl = max(z0, zsplit)
    if zl > z0 + 0.1:
        stretch(bm, Fp, 0.0, w, z0, zl, [r for r in (SHOP, FIRST) if z0 - 0.01 <= r[1] < zl], rnd, pitch=w)
    cell = (0.0, w, zl, ZP)
    if kind == "arch":
        zb, ww = zl + 0.45, min(2.6, w - 1.5)
        hh, rs = 19.3 - zb, ww * 0.62
        opening(bm, Fp, cell, ac, zb, ww, hh, rs, 1.1, back=G)
        glaze(bm, Fp, ac, zb, ww, hh, rs, -1.04, T, nv=1, tr=(0.33, 0.66))
        for zf in [zb] + [z for z in (13.3, 16.3) if zb + 1.6 < z < zb + hh - rs - 1.0]:
            if zf > zb:
                fbox(bm, Fp, ac - ww / 2, ac + ww / 2, zf - 0.18, zf, -1.1, -0.04, C)
            rail(bm, Fp, ac - ww / 2, ac + ww / 2, zf, -0.12, 0.95)
    elif kind == "mash":
        fq(bm, Fp, cell[0], cell[1], cell[2], cell[3])
        mashrabiya(bm, Fp, ac, 13.9, min(2.6, w - 1.6), 5.8)
    else:
        stretch(bm, Fp, 0.0, w, zl, ZP, [("log", zl + 0.7, 2.4, 3.0, 1.2), ("log", zl + 4.9, 2.4, 3.0, 1.2)], rnd, pitch=w)
    fq(bm, F.left(a0, 0.0, proj), 0.0, proj, z0, ZP)
    fq(bm, F.right(a1, 0.0, proj), 0.0, proj, z0, ZP)
    fbox(bm, F, a0, a1, ZP, ztop - 0.06, -0.9, proj, S, back=True, bottom=False)
    fbox(bm, F, a0 - 0.07, a1 + 0.07, ztop - 0.24, ztop, -0.97, proj + 0.07, C, back=True)
    for e0, e1 in ((a0, a0 + 0.75), (a1 - 0.75, a1)):
        fbox(bm, F, e0, e1, ztop, ztop + 0.45, -0.9, proj, S, back=True, bottom=False)


def generic_face(bm, F, a0, a1, z0, rnd, phase=0):
    """A side of the building in the lake front's manner: bays of windows (shop arches at the ground when the
    wall starts there), every fifth bay raised, string courses and a coping."""
    L = a1 - a0
    if L < 2.0:
        fq(bm, F, a0, a1, z0, ZP)
        return
    nb = max(1, int(round(L / 3.95)))
    p = L / nb
    rows = [r for r in (SHOP, FIRST) if r[1] >= z0 - 0.01] + UP
    kinds = ("arch", "mash", "logs")
    run = None
    for k in range(nb + 1):
        special = k < nb and nb >= 4 and (k + phase) % 5 == 2
        if (special or k == nb) and run is not None:
            stretch(bm, F, a0 + run * p, a0 + k * p, z0, ZP, rows, rnd, pitch=p)
            run = None
        if k == nb:
            break
        if special:
            raised_bay(bm, F, a0 + k * p, a0 + (k + 1) * p, z0, kinds[((k + phase) // 5) % 3], rnd)
        elif run is None:
            run = k
    if z0 < ZD:
        string(bm, F, a0, a1, ZD, 0.22, 0.16)
    string(bm, F, a0, a1, 10.3, 0.15, 0.10)
    string(bm, F, a0, a1, ZP, 0.16, 0.10)


def tower(bm, F, a0, a1, d0, d1, z0, ztop, rnd, hip=False, capped=True):
    """A square tower on the wall F between a0 and a1, from depth d0 (behind the wall) to d1 (its front): two tiers of
    paired arched loggias (cc_175, left of the lake front), flat-topped with a rail or under a tiled hipped roof (cc_187)."""
    w, dp = a1 - a0, d1 - d0
    up = [r for r in (("log", 12.5, 2.2, 3.1, 1.2), ("log", 16.5, 2.2, 3.1, 1.2)) if r[1] >= z0 - 0.01]
    low = [r for r in (SHOP, FIRST) if r[1] >= z0 - 0.01]
    Ff = F.sub(a0, a1, d1)

    def st(F_, a0_, a1_, rows_, pitch_):
        """The wall in two stretches either side of the roof plane (ZR): the roof sheet of the main block passes between them, not through a wall."""
        if z0 < ZR - 0.5 and ztop > ZR + 0.5:
            stretch(bm, F_, a0_, a1_, z0, ZR - 0.03, rows_, rnd, pitch=pitch_)
            stretch(bm, F_, a0_, a1_, ZR + 0.03, ztop, rows_, rnd, pitch=pitch_)
        else:
            stretch(bm, F_, a0_, a1_, z0, ztop, rows_, rnd, pitch=pitch_)

    st(Ff, 0.0, w, low + up, w / 2.0)
    for Fs in (F.left(a0, d0, d1), F.right(a1, d0, d1)):
        st(Fs, 0.0, dp, (low + up) if dp > 3.2 else [], dp)
        if z0 <= ZB:
            string(bm, Fs, 0.0, dp, ZB, 0.2, 0.12)
        if capped:
            string(bm, Fs, 0.0, dp, ztop, 0.25, 0.14)
    fq(bm, Fr(F.at(a1, d0), F.at(a0, d0)), 0.0, w, min(ZR, ztop - 1.0) if z0 < ZR else z0, ztop)
    if z0 <= ZB:
        string(bm, Ff, 0.0, w, ZB, 0.2, 0.12)
    if not capped:
        return
    string(bm, Ff, 0.0, w, ztop, 0.25, 0.14)
    if not hip:
        flat(bm, F, a0, a1, d0, d1, ztop - 0.02, R)
        rail(bm, Ff, 0.15, w - 0.15, ztop, -0.2, 0.95)
        return
    e = 0.95
    ce = [F.at(a0 - e, d1 + e), F.at(a1 + e, d1 + e), F.at(a1 + e, d0 - e), F.at(a0 - e, d0 - e)]
    bm.faces.new([bm.verts.new((x, y, ztop)) for x, y in ce[::-1]]).material_index = T          # the timber soffit of the eaves
    for (x0, y0), (x1, y1) in zip(ce, ce[1:] + ce[:1]):
        bm.faces.new([bm.verts.new(q) for q in ((x0, y0, ztop), (x1, y1, ztop), (x1, y1, ztop + 0.2), (x0, y0, ztop + 0.2))]).material_index = T
        ax, ay = F.at((a0 + a1) / 2, (d0 + d1) / 2)
        bm.faces.new([bm.verts.new(q) for q in ((x0, y0, ztop + 0.2), (x1, y1, ztop + 0.2), (ax, ay, ztop + 0.2 + 0.42 * (w / 2 + e)))]).material_index = TL


def podium(bm, F, a0, a1, depth, rnd, nb=None, walk=4.0, pergola=None, ends=(True, True)):
    """The lake front's arcade (cc_175, cc_193): slightly pointed arches on round columns with square caps and
    bases, a covered walk with shop fronts behind, and over it a terrace with a dark timber rail, part of it under
    a flat timber pergola roof. pergola: (from, to) along the arcade, or None."""
    L = a1 - a0
    nb = nb or max(1, int(round(L / 3.9)))
    p = L / nb
    zs = 3.2
    hw = p / 2.0 - 0.30
    rise = hw * 1.08
    Fa = F.sub(a0, a1)
    Fb = Fr(F.at(a1, -0.6), F.at(a0, -0.6))                                   # the same screen seen from the walk
    Fw = Fa.sub(0.04, L - 0.04, -walk)                                        # the shop fronts behind the walk (a few cm short of the end walls)
    for k in range(nb):
        cell = (k * p, (k + 1) * p, zs, ZD)
        opening(bm, Fa, cell, (k + 0.5) * p, zs, 2 * hw, rise, rise, 0.6, back=None, sill=False, n=6)
        opening(bm, Fb, cell, (k + 0.5) * p, zs, 2 * hw, rise, rise, 0.0, back=None, sill=False, n=6)
        hole(bm, Fw, (k * p, (k + 1) * p, 0.0, 5.40), (k + 0.5) * p, ("shop", 0.0, p - 1.1, 3.6, 0.0), rnd)
        fq(bm, Fa, (k + 0.5) * p - 0.55, (k + 0.5) * p + 0.55, 5.25, 5.65, 0.04, LT)                 # a carved roundel panel over each arch
    for k in range(nb + 1):
        a = k * p
        if k in (0, nb):                                                       # a square pier at each end
            e0, e1 = (0.0, 0.62) if k == 0 else (L - 0.62, L)
            fbox(bm, Fa, e0, e1, 0.0, zs, -0.6, 0.0, S, back=True, top=False, bottom=False)
            continue
        x, y = Fa.at(a, -0.3)
        fbox(bm, Fa, a - 0.36, a + 0.36, zs - 0.28, zs, -0.66, 0.06, C, back=True)          # the impost block
        post(bm, x, y, zs - 0.62, zs - 0.28, 0.20, C, seg=10, r1=0.33, cap=False)             # the capital
        post(bm, x, y, 0.5, zs - 0.62, 0.21, C, seg=10, r1=0.19, cap=False)                   # the shaft
        fbox(bm, Fa, a - 0.31, a + 0.31, 0.0, 0.5, -0.61, 0.01, C, back=True, bottom=False)   # the base
    string(bm, Fa, 0.0, L, ZD, 0.25, 0.22)
    string(bm, Fa, 0.0, L, 5.15, 0.10, 0.07)
    flat(bm, Fa, 0.0, L, -depth, 0.0, ZD, R)
    flat(bm, Fa, 0.0, L, -walk, -0.6, 5.45, C, up=False)
    rail(bm, Fa, 0.1, L - 0.1, ZD, -0.22, 1.0, posts=p / 2.0)
    if pergola:
        g0, g1 = pergola
        k = max(1, int(round((g1 - g0) / p)))
        for i in range(k + 1):
            a = min(max(g0 + (g1 - g0) * i / k, g0 + 0.15), g1 - 0.15)
            fbox(bm, Fa, a - 0.08, a + 0.08, ZD, 9.1, -0.30, -0.14, T, back=True)
        fbox(bm, Fa, g0 - 0.4, g1 + 0.4, 9.06, 9.3, -0.34, -0.10, T, back=True)              # the beam on the posts
        fbox(bm, Fa, g0 + 0.03, g1 - 0.03, 9.3, 9.5, -min(depth, 5.5) + 0.06, 0.55, T)                           # the flat timber roof
    mid, ww = (walk + 0.6) / 2.0, walk - 1.5
    if ends[0]:
        hole(bm, Fa.left(0.0, -depth, 0.0), (0.0, depth, 0.0, ZD), depth - mid, ("void", 0.0, ww, 4.6, 1.3), rnd)
    if ends[1]:
        hole(bm, Fa.right(L, -depth, 0.0), (0.0, depth, 0.0, ZD), mid, ("void", 0.0, ww, 4.6, 1.3), rnd)


def dome(name, x, y, z, r, mat):
    b2 = bmesh.new()
    lathe(b2, [(r, z), (r, z + 1.6), (r * 0.92, z + 1.6 + r * 0.38), (r * 0.70, z + 1.6 + r * 0.70), (r * 0.38, z + 1.6 + r * 0.92), (0.03, z + 1.6 + r)],
          seg=20, mat=0, cap_top=True)
    return mesh_obj(name, b2, [mat], smooth=True, loc=(x, y, 0.0))


# ---------------------------------------------------------------- Souk Al Bahar and its bridge
def dedupe_faces(bm):
    """Delete faces that repeat another face's place and direction (same centroid to 3 cm, same normal): they would z-fight."""
    bm.faces.ensure_lookup_table()
    seen, dead = set(), []
    for f in bm.faces:
        c, n = f.calc_center_median(), f.normal
        key = (round(c.x / 0.03), round(c.y / 0.03), round(c.z / 0.03), round(n.x / 0.05), round(n.y / 0.05), round(n.z / 0.05))
        if key in seen:
            dead.append(f)
        else:
            seen.add(key)
    if dead:
        bmesh.ops.delete(bm, geom=dead, context="FACES")
    return len(dead)


def souk():
    """Souk Al Bahar on its mapped outline. The lake front is laid out bay by bay from cc_175 (2014; cc_193 of
    2020-02 and web_10 show it unchanged): two arcaded wings with timber-roofed terraces either side of the tall
    pointed portal, the first floor standing forward under a carved band, three storeys of windows above, raised
    bays with an arched recess or a mashrabiya, a loggia tower at the left. The other sides repeat that vocabulary
    (an estimate: the photos cover them only in part; the round bay and the tiled tower are from cc_173 / cc_187, 2023)."""
    raw = mapped("Souk Al Bahar")
    if not raw:
        return None
    rnd = random.Random(11)
    near = lambda x, y: min(raw, key=lambda q: math.hypot(q[0] - x, q[1] - y))
    N, W, SW, S_, SE, E2, E = (near(*c) for c in ((252, -213), (175, -255), (204, -322), (220, -328), (310, -291), (303, -269), (314, -249)))
    O = [N, W, SW, S_, SE, E2, E]
    DL, DW = 7.5, 5.0                                   # how far the upper floors stand back from the arcades (estimate from the aerial web_21)
    Mn = inset(O, [DL, DW, 0, 0, 0, 0, 0])
    mats = arabesque_mats("nb_souk")
    bm = bmesh.new()
    FL, FW = Fr(N, W), Fr(W, SW)
    L = FL.L
    A = lambda v: v * L / 87.6                          # metres along the lake front as measured on cc_175
    # ---- the lake front: arcades, flank bays, portal
    podium(bm, FL, 0.0, A(34.0), DL, rnd, nb=9, pergola=(A(12.0) + 0.5, A(34.0)), ends=(True, True))   # the pergola starts beside the loggia tower, not through it
    podium(bm, FL, A(51.6), L, DL, rnd, nb=9, pergola=(0.0, L - A(51.6)), ends=(True, False))
    for f0, f1, left in ((A(34.0), A(36.9), True), (A(48.0), A(51.6), False)):
        Ff, w = FL.sub(f0, f1, -2.5), f1 - f0
        stretch(bm, Ff, 0.0, w, 0.0, ZB, [("shop", 0.0, 2.1, 5.0, 1.5), ("win", 7.2, 1.3, 2.2, 0.0)], rnd, pitch=w)
        string(bm, Ff, 0.0, w, ZB, 0.25, 0.14)
        flat(bm, FL, f0, f1, -DL, -2.5, ZB, R)
        fq(bm, FL.left(f0, -DL, -2.5) if left else FL.right(f1, -DL, -2.5), 0.0, DL - 2.5, ZD, ZB)
    p0, p1, ZPT = A(36.9), A(48.0), 22.9
    pw = p1 - p0
    Fp, ac = FL.sub(p0, p1, -1.0), pw / 2.0
    opening(bm, Fp, (0.0, pw, 0.0, ZPT), ac, 0.0, 6.6, 15.5, 4.6, 2.2, back=G, sill=False, n=8)
    glaze(bm, Fp, ac, 0.0, 6.6, 15.5, 4.6, -2.14, T, nv=5, tr=(0.3, 0.6, 0.85), bar=0.09)
    fq(bm, Fp, ac - 2.4, ac + 2.4, 0.0, 3.3, -2.08, SH)                       # the doors
    for s in (-1, 1):                                                         # the dark patterned border
        fq(bm, Fp, ac + s * 4.5 - 0.3, ac + s * 4.5 + 0.3, 0.0, 21.6, 0.05, PT)
    fq(bm, Fp, ac - 4.8, ac + 4.8, 21.0, 21.6, 0.05, PT)
    fq(bm, Fp, ac - 3.6, ac + 3.6, 17.3, 20.4, 0.05, PT)                      # the panel with four little windows
    for i in range(4):
        c = ac - 3.6 + 7.2 * (i + 0.5) / 4
        fpoly(bm, Fp, [(c - 0.6, 17.9), (c + 0.6, 17.9)] + [(c + a, z) for a, z in arch_pts(0.6, 18.9, 0.9, 4)], 0.09, C)
        fpoly(bm, Fp, [(c - 0.38, 18.1), (c + 0.38, 18.1)] + [(c + a, z) for a, z in arch_pts(0.38, 18.9, 0.6, 4)], 0.13, G)
    fpoly(bm, Fp, [(ac + 0.55 * math.cos(math.pi * i / 4), 16.5 + 0.55 * math.sin(math.pi * i / 4)) for i in range(8)], 0.07, C)
    fbox(bm, FL, p0, p1, 0.0, ZPT, -DL + 0.06, -1.0, S, back=True, front=False, bottom=False)
    for e0, e1 in ((p0, p0 + 1.5), (p1 - 1.5, p1)):
        fbox(bm, FL, e0, e1, ZPT, ZPT + 0.55, -3.0, -1.0, S, back=True, bottom=False)
    string(bm, Fp, 0.0, pw, ZPT, 0.3, 0.12)
    for i in range(3):
        fbox(bm, Fp, ac - 4.4, ac + 4.4, 0.0, 0.15 * (3 - i), 0.0, 0.45 * (i + 1), C)
    # ---- the lake front above the arcades
    FLm = FL.sub(0.0, L, -DL)
    aL, aR = FL.a_of(Mn[0]), FL.a_of(Mn[1])
    rowsA = [("win", 12.05, 1.5, 1.15, 0.0), ("win", 14.1, 1.45, 1.9, 0.0), ("win", 17.1, 1.45, 1.9, 0.0)]
    rowsF = [FIRST] + UP
    big = [FIRST, ("win", 10.9, 1.9, 2.1, 0.0), ("win", 14.1, 1.9, 2.1, 0.0), ("win", 17.3, 1.3, 1.5, 0.0)]
    stretch(bm, FLm, aL, 0.0, 0.0, ZP, [SHOP] + rowsF, rnd, pitch=5.0)
    stretch(bm, FLm, 0.0, A(4.2), ZD, ZP, rowsF, rnd, pitch=4.4)
    tower(bm, FL, A(4.2), A(12.0), -DL, -4.0, ZD, 21.3, rnd)
    stretch(bm, FLm, A(12.0), A(18.6), ZD, ZP, rowsF, rnd, pitch=3.3)
    raised_bay(bm, FLm, A(18.6), A(23.0), ZB, "mash", rnd, zsplit=ZB)
    stretch(bm, FLm, A(23.0), A(29.6), ZB, ZP, rowsA, rnd, pitch=3.3)
    raised_bay(bm, FLm, A(29.6), A(34.1), ZB, "arch", rnd, zsplit=ZB)
    stretch(bm, FLm, A(34.1), A(36.9), ZB, ZP, rowsA, rnd, pitch=2.8)
    stretch(bm, FLm, A(48.0), A(51.6), ZB, ZP, rowsA, rnd, pitch=3.6)
    raised_bay(bm, FLm, A(51.6), A(56.1), ZB, "arch", rnd, zsplit=ZB)
    stretch(bm, FLm, A(56.1), A(62.1), ZB, ZP, rowsA, rnd, pitch=3.0)
    raised_bay(bm, FLm, A(62.1), A(66.8), ZB, "mash", rnd, zsplit=ZB)
    stretch(bm, FLm, A(66.8), A(77.6), ZD, ZP, big, rnd, pitch=3.6)
    raised_bay(bm, FLm, A(77.6), aR, ZD, "logs", rnd, ztop=ZP + 0.5)
    string(bm, FLm, aL, A(36.9) - 0.02, ZP, 0.16, 0.10)                        # the parapet band stops at the portal's side wall: it ran through the portal block
    string(bm, FLm, A(48.0) + 0.02, aR, ZP, 0.16, 0.10)
    for b0, b1, left in ((A(18.1), A(34.0), True), (A(51.6), A(66.8), False)):     # the first floor standing forward, under its carved band
        Fb, bw = FL.sub(b0, b1, -5.5), b1 - b0
        stretch(bm, Fb, 0.0, bw, ZD, ZB, [("win", 6.9, 1.5, 2.3, 0.0)], rnd, pitch=3.9)
        nbp = max(1, int(round(bw / 3.9)))
        for i in range(nbp):
            c = (i + 0.5) * bw / nbp
            fbox(bm, Fb, c - 1.3, c + 1.3, 10.35, 11.35, 0.0, 0.07, LT)
        string(bm, Fb, 0.0, bw, ZB, 0.28, 0.16)
        flat(bm, FL, b0, b1, -DL, -5.5, ZB, R)
        fq(bm, FL.left(b0, -DL, -5.5) if left else FL.right(b1, -DL, -5.5), 0.0, 2.0, ZD, ZB)
    # ---- the west side (toward the Palace): the arcade goes on round the corner (cc_113, cc_193)
    podium(bm, FW, 0.0, FW.L, DW, rnd, walk=3.4, pergola=(FW.L * 0.30, FW.L * 0.62), ends=(False, True))
    FWm = FW.sub(0.0, FW.L, -DW)
    generic_face(bm, FWm, FW.a_of(Mn[1]), FW.a_of(Mn[2]), ZD, rnd, phase=1)
    # ---- the other sides
    Fc, Fs, Fe1, Fe2, Fn = Fr(SW, S_), Fr(S_, SE), Fr(SE, E2), Fr(E2, E), Fr(E, N)
    generic_face(bm, Fc, 0.0, Fc.L, 0.0, rnd, phase=4)
    generic_face(bm, Fs, 0.0, Fs.L, 0.0, rnd, phase=0)
    generic_face(bm, Fe1, 0.0, Fe1.L, 0.0, rnd, phase=4)
    generic_face(bm, Fe2, 0.0, 7.6, 0.0, rnd, phase=4)
    tower(bm, Fe2, 7.6, 15.4, -0.06, 0.8, 0.0, ZR - 0.03, rnd, capped=False)    # the tiled tower of cc_187 (position estimated): a shallow front below the roof, so it only touches the wall
    tower(bm, Fe2, 7.6, 15.4, -6.0, 0.8, ZR + 0.03, 24.3, rnd, hip=True)         # and its full depth above the roof, where nothing else stands
    generic_face(bm, Fe2, 15.4, Fe2.L, 0.0, rnd, phase=4)
    fq(bm, Fn, 0.0, 9.6, 0.0, ZP)                                              # plain wall behind the round bay: no raised bay or string course may run through it
    generic_face(bm, Fn, 9.6, Fn.a_of(Mn[0]), 0.0, rnd, phase=2)
    # the round two-storey bay by the bridge, a terrace on it (cc_173, cc_187; position estimated)
    rc, rr = 5.0, 4.2
    ring = [Fn.at(rc + rr * math.cos(math.pi * (1 - i / 6.0)), rr * math.sin(math.pi * (1 - i / 6.0))) for i in range(7)]
    for q0, q1 in zip(ring, ring[1:]):
        Fd = Fr(q0, q1)
        stretch(bm, Fd, 0.0, Fd.L, 0.0, 11.2, [("shop", 0.0, 1.25, 3.6, 0.75), ("log", 6.7, 1.3, 3.2, 0.8)], rnd, pitch=Fd.L)
        string(bm, Fd, 0.0, Fd.L, 11.2, 0.3, 0.14)
        rail(bm, Fd, 0.0, Fd.L, 11.2, -0.15, 0.95, posts=Fd.L)
    bm.faces.new([bm.verts.new((x, y, 11.18)) for x, y in ring[::-1]]).material_index = R
    # ---- roofs: the main block inside its parapet, the long hall behind the portal
    pf.fill(bm, Mn, ZR, R)
    M2 = inset(Mn, [0.4] * len(Mn))
    for i in range(len(Mn)):
        j = (i + 1) % len(Mn)
        bm.faces.new([bm.verts.new((x, y, ZP)) for x, y in (Mn[i], Mn[j], M2[j], M2[i])]).material_index = C
        bm.faces.new([bm.verts.new(q) for q in ((*M2[j], ZR), (*M2[i], ZR), (*M2[i], ZP), (*M2[j], ZP))]).material_index = S
    hc = (p0 + p1) / 2.0
    fbox(bm, FL, hc - 4.5, hc + 4.5, ZR, ZR + 2.4, -72.0, -DL - 2.0, S, back=True, bottom=False, top=False)
    vault = [(hc + 4.5 * math.cos(math.pi * i / 6), ZR + 2.4 + 1.7 * math.sin(math.pi * i / 6)) for i in range(7)]
    for (a_, z_), (b_, zb_) in zip(vault, vault[1:]):
        bm.faces.new((FL.v(bm, a_, z_, -DL - 2.0), FL.v(bm, a_, z_, -72.0), FL.v(bm, b_, zb_, -72.0), FL.v(bm, b_, zb_, -DL - 2.0))).material_index = C
    fpoly(bm, FL, vault, -DL - 2.0, S)
    fpoly(bm, FL, vault[::-1], -72.0, S)
    bm.normal_update()
    pf.log("neighbours: Souk %d duplicate faces removed" % dedupe_faces(bm))
    mesh_obj("nb_souk", bm, mats, smooth=False)
    dm = simple_mat("nb_souk_dome", lin("#E3D6BC"), 0.6)
    for i, (da, dd, r) in enumerate(((0.0, -40.0, 4.0), (-22.0, -38.0, 3.6), (22.0, -38.0, 3.6))):   # the domes over the halls (aerial web_21; positions estimated)
        x, y = FL.at(hc + da, dd)
        dome("nb_souk_dome_%d" % i, x, y, ZR + (4.15 if da == 0 else 0.0), r, dm)
    return {"O": O, "FL": FL, "FW": FW, "Fn": Fn, "portal": (p0, p1), "A": A, "mats": mats}


BRIDGE_C0, BRIDGE_T = (340.6, -182.55), (-0.633, -0.774)      # the mapped bridge (OSM man_made=bridge "Souk Al Bahar bridge"): a point on its axis by the mall, its direction


def souk_bridge(sk):
    """The footbridge from the mall to the Souk (cc_173, 2023-08; cc_177, 2018-04; lattice of the balustrade: cc_190,
    cc_192): a stone deck, a balustrade of pierced panels between piers with ball finials, four square gate
    pavilions with a pierced panel and a pointed arch on every face under a flared cornice, a timber pergola
    between them. The real deck rises about 4.5 m over the water on arches; here it lies at quay level, where the
    engine's walkers cross, and the pavilions keep their height above the water (12.3 m)."""
    if not sk:
        return None
    mats = sk["mats"]
    t, c0 = BRIDGE_T, BRIDGE_C0
    q = (-t[1], t[0])                                    # to the left of the walk (south-east)
    Fn = sk["Fn"]
    d0 = Fn.d_of(c0)
    s1 = -d0 / (Fn.n[0] * t[0] + Fn.n[1] * t[1]) - 0.3   # where the axis meets the Souk's wall
    s0 = -6.0
    P = lambda s, l: (c0[0] + t[0] * s + q[0] * l, c0[1] + t[1] * s + q[1] * l)
    bm = bmesh.new()
    Z = 0.22
    Fse, Fnw = Fr(P(s1, 4.5), P(s0, 4.5)), Fr(P(s0, -4.5), P(s1, -4.5))
    Lb = s1 - s0
    flat(bm, Fnw, 0.0, Lb, -9.0, 0.0, Z, R)
    for F in (Fse, Fnw):
        fq(bm, F, 0.0, Lb, 0.0, Z)
    wa, wb = 17.5 - s0, 44.0 - s0                        # the wide middle the pavilions stand on
    for F, a0, a1 in ((Fnw, wa, wb), (Fse, Lb - wb, Lb - wa)):
        fbox(bm, F, a0, a1, 0.0, Z, 0.0, 3.4, R)

    def stone_rail(F, a0, a1, d):
        k = max(1, int(round((a1 - a0) / 3.2)))
        for i in range(k + 1):
            a = a0 + (a1 - a0) * i / k
            fbox(bm, F, a - 0.22, a + 0.22, Z, Z + 1.35, d - 0.22, d + 0.22, C, back=True, bottom=False)
            x, y = F.at(a, d)
            post(bm, x, y, Z + 1.35, Z + 1.62, 0.17, C, seg=6, r1=0.06)
            if i < k:
                b0, b1 = a + 0.22, a0 + (a1 - a0) * (i + 1) / k - 0.22
                fbox(bm, F, b0, b1, Z, Z + 1.05, d - 0.08, d + 0.08, S, back=True, bottom=False)
                fbox(bm, F, b0, b1, Z + 1.05, Z + 1.15, d - 0.13, d + 0.13, C, back=True)
                fq(bm, F, b0 + 0.2, b1 - 0.2, Z + 0.2, Z + 0.92, d + 0.10, LT)
                fq(bm, F, b0 + 0.2, b1 - 0.2, Z + 0.2, Z + 0.92, d - 0.10, LT)

    for F, flip in ((Fnw, False), (Fse, True)):
        e0, e1 = (wa, wb) if not flip else (Lb - wb, Lb - wa)
        stone_rail(F, 0.3, e0, -0.25)
        stone_rail(F, e1, Lb - 0.3, -0.25)
        stone_rail(F, e0 + 5.6, e1 - 5.6, 3.15)
    hw, ZTW = 2.5, 12.3
    for s in (22.3, 39.2):                               # the mapped bump-outs of the pier, 17 m apart
        for l in (-5.4, 5.4):
            cx, cy = P(s, l)
            cs = sorted(((cx + t[0] * i * hw + q[0] * j * hw, cy + t[1] * i * hw + q[1] * j * hw) for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))),
                        key=lambda v: math.atan2(v[1] - cy, v[0] - cx))
            for c1, c2 in zip(cs, cs[1:] + cs[:1]):
                Ft, w = Fr(c1, c2), 2 * hw
                opening(bm, Ft, (0.0, w, 0.0, 6.2), w / 2, Z, 2.3, 4.2, 1.4, 0.45, back=G, sill=False)
                fq(bm, Ft, 0.0, w, 6.2, ZTW - 0.75)
                fq(bm, Ft, 0.55, w - 0.55, 6.9, 10.6, 0.05, LT)
                fpoly(bm, Ft, [(w / 2 - 1.15, 7.2), (w / 2 + 1.15, 7.2)] + [(w / 2 + a, z) for a, z in arch_pts(1.15, 8.6, 1.6, 5)], 0.09, C)
                fpoly(bm, Ft, [(w / 2 - 0.82, 7.2), (w / 2 + 0.82, 7.2)] + [(w / 2 + a, z) for a, z in arch_pts(0.82, 8.6, 1.2, 5)], 0.13, G)
                fbox(bm, Ft, -0.25, w + 0.25, ZTW - 0.75, ZTW - 0.35, -0.3, 0.25, C)
                fbox(bm, Ft, -0.55, w + 0.55, ZTW - 0.35, ZTW, -0.3, 0.55, C)
            e = hw + 0.55
            bm.faces.new([bm.verts.new((cx + (x - cx) * e / hw, cy + (y - cy) * e / hw, ZTW)) for x, y in cs]).material_index = R
    # the pergola between the pavilions
    Fpg = Fr(P(24.8, -5.4), P(36.7, -5.4))
    Lp = Fpg.L
    for a in (0.2, Lp / 2, Lp - 0.2):
        for d in (-0.3, -10.5):
            fbox(bm, Fpg, a - 0.11, a + 0.11, Z, 4.9, d - 0.11, d + 0.11, T, back=True)
    for d in (-0.3, -10.5):
        fbox(bm, Fpg, -0.3, Lp + 0.3, 4.93, 5.15, d - 0.1, d + 0.1, T, back=True)
    k = int(Lp / 0.8)
    for i in range(1, k):
        a = Lp * i / k
        fbox(bm, Fpg, a - 0.16, a + 0.16, 5.12, 5.35, -11.0, 0.2, T, back=True)
    mesh_obj("nb_souk_bridge", bm, mats, smooth=False)
    return (P(s0, 0.0), P(s1, 0.0))


# ---------------------------------------------------------------- the lake promenade
IR, QS, LN, HG, CV, WD = range(6)


def iron_rail(bm, F, a0, a1, z, d, h=1.08):
    """The black iron railing of the quay (web_04, cc_113): two rails, upright bars, a capped post every 2.4 m."""
    if a1 - a0 < 0.3:
        return
    fbox(bm, F, a0, a1, z + h - 0.05, z + h, d - 0.03, d + 0.03, IR, back=True)
    fbox(bm, F, a0, a1, z + 0.10, z + 0.14, d - 0.02, d + 0.02, IR, back=True)
    n = max(1, int((a1 - a0) / 0.14))
    for i in range(1, n):
        a = a0 + (a1 - a0) * i / n
        fq(bm, F, a - 0.013, a + 0.013, z + 0.14, z + h - 0.05, d, IR)
    k = max(1, int(round((a1 - a0) / 2.4)))
    for i in range(k + 1):
        a = a0 + (a1 - a0) * i / k
        fbox(bm, F, a - 0.045, a + 0.045, z, z + h + 0.07, d - 0.045, d + 0.045, IR, back=True, bottom=False)
        fbox(bm, F, a - 0.07, a + 0.07, z + h + 0.07, z + h + 0.13, d - 0.07, d + 0.07, IR, back=True)


def lamp(bm, x, y, ux=1.0, uy=0.0, banner=False):
    """A promenade lamp post (cc_194, web_04): a black fluted post with a glazed lantern under a pointed cap."""
    post(bm, x, y, 0.0, 0.9, 0.16, IR, seg=8, r1=0.09)
    post(bm, x, y, 0.9, 3.5, 0.06, IR, seg=6, r1=0.045, cap=False)
    post(bm, x, y, 3.5, 3.6, 0.21, IR, seg=6, r1=0.21)
    post(bm, x, y, 3.6, 4.2, 0.16, LN, seg=6, r1=0.22, cap=False)
    post(bm, x, y, 4.2, 4.5, 0.27, IR, seg=6, r1=0.06)
    post(bm, x, y, 4.5, 4.72, 0.03, IR, seg=4, r1=0.008)
    if banner:
        F = Fr((x + ux * 0.12, y + uy * 0.12), (x + ux * 0.72, y + uy * 0.72))
        fbox(bm, F, 0.0, 0.62, 3.30, 3.34, -0.015, 0.015, IR, back=True)
        fbox(bm, F, 0.06, 0.60, 1.9, 3.3, -0.008, 0.008, WD, back=True)


def bench(bm, F, a, d):
    """A timber bench on iron legs, its back to the wall, facing the way F faces."""
    fbox(bm, F, a - 0.9, a + 0.9, 0.40, 0.46, d - 0.25, d + 0.25, WD, back=True)
    fbox(bm, F, a - 0.9, a + 0.9, 0.52, 0.92, d - 0.29, d - 0.25, WD, back=True)
    for s in (-0.75, 0.75):
        fbox(bm, F, a + s - 0.03, a + s + 0.03, 0.0, 0.92, d - 0.29, d - 0.23, IR, back=True)
        fbox(bm, F, a + s - 0.03, a + s + 0.03, 0.0, 0.40, d + 0.17, d + 0.23, IR, back=True)


def topiary(bm, x, y, cone=False):
    """A clipped tree in a stone planter (cc_113; the cones flank the portal in cc_175)."""
    box(bm, x, y, 1.0, 1.0, 0.0, 0.62, 0.0, QS)
    if cone:
        post(bm, x, y, 0.62, 3.0, 0.48, HG, seg=8, r1=0.04)
        return
    post(bm, x, y, 0.62, 1.7, 0.07, WD, seg=5, cap=False)
    post(bm, x, y, 1.68, 2.2, 0.06, HG, seg=9, r1=0.85, cap=False)          # the foliage grows from the trunk's tip
    post(bm, x, y, 2.2, 3.05, 0.85, HG, seg=9, r1=0.80)


def umbrella(bm, x, y, yaw, rnd, shade=True, z=0.0, mats=(IR, CV, WD)):
    """A cafe table with four chairs, under a square cream parasol (cc_113, cc_193)."""
    IR, CV, WD = mats
    c, s = math.cos(yaw), math.sin(yaw)
    if shade:
        post(bm, x, y, z, z + 2.75, 0.03, IR, seg=5)
        h = 1.6
        cs = [(x + (i * c - j * s) * h, y + (i * s + j * c) * h) for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        for (x0, y0), (x1, y1) in zip(cs, cs[1:] + cs[:1]):
            bm.faces.new([bm.verts.new(v) for v in ((x0, y0, z + 2.35), (x1, y1, z + 2.35), (x, y, z + 2.95))]).material_index = CV
            bm.faces.new([bm.verts.new(v) for v in ((x0, y0, z + 2.17), (x1, y1, z + 2.17), (x1, y1, z + 2.35), (x0, y0, z + 2.35))]).material_index = CV
    tx, ty = x + c * 0.55, y + s * 0.55
    post(bm, tx, ty, z, z + 0.70, 0.04, IR, seg=5, cap=False)
    post(bm, tx, ty, z + 0.68, z + 0.71, 0.04, WD, seg=8, r1=0.42, cap=False)         # the table top grows from the stem
    post(bm, tx, ty, z + 0.71, z + 0.74, 0.42, WD, seg=8)
    for k in range(4):
        a = yaw + math.pi / 4 + k * math.pi / 2
        px, py = tx + math.cos(a) * 0.72, ty + math.sin(a) * 0.72
        pf.cube(bm, (px, py, z + 0.23), (0.42, 0.42, 0.46), rotz=a, mat=WD)
        pf.cube(bm, (px + math.cos(a) * 0.19, py + math.sin(a) * 0.19, z + 0.66), (0.05, 0.42, 0.42), rotz=a, mat=WD)


def bollard(bm, x, y):
    post(bm, x, y, 0.0, 0.72, 0.11, IR, seg=7, r1=0.09)
    post(bm, x, y, 0.72, 0.95, 0.13, IR, seg=7, r1=0.03)


def promenade(mp, sk, bridge, mall_line):
    """What stands on the quays round the Souk and along the mall front: the black railing on a stone kerb at the
    water's edge (the lake outline is the mapped one), lamp posts about every 17 m, benches (the mapped ones and
    one about every 34 m), hedges and clipped trees in planters, cafe tables and parasols by the arcades."""
    import bpy
    lake = [(float(x), float(y)) for x, y in max(osm()["water"], key=lambda w: len(w["p"]))["p"]]
    O = sk["O"] if sk else None

    def zone(x, y):
        if bridge and seg_dist(x, y, bridge[0], bridge[1]) < 9.5:
            return 0
        if O and line_dist(x, y, O, closed=True) < 16.0:
            return 1
        if mall_line and line_dist(x, y, mall_line) < 60.0 and x > 105.0:
            return 2
        return 0

    for name, reach in (("shore", None), ("bridges", 14.0)):   # the engine's own waterside wall and plain footbridge make way for the railing and the stone bridge
        o = bpy.data.objects.get(name)
        if not o:
            continue
        b = bmesh.new()
        b.from_mesh(o.data)
        kill = []
        for f in b.faces:
            c = f.calc_center_median()
            if (zone(c.x, c.y) if reach is None else bool(bridge) and seg_dist(c.x, c.y, bridge[0], bridge[1]) < reach):
                kill.append(f)
        if kill:
            bmesh.ops.delete(b, geom=kill, context="FACES")
            b.to_mesh(o.data)
            pf.log("neighbours: %d face(s) of the engine's '%s' replaced by the modelled quay" % (len(kill), name))
        b.free()

    rnd = random.Random(5)
    bm = bmesh.new()
    run, since, nlamp, nb_ = 0.0, {1: 9.0, 2: 9.0}, 0, 0
    edges = []
    n = len(lake)
    for i in range(n):
        p, q = lake[i], lake[(i + 1) % n]
        if math.hypot(q[0] - p[0], q[1] - p[1]) < 0.4:
            continue
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        z = zone(mx, my)
        if not z:
            continue
        F = Fr(p, q)
        if not mp.in_water(mx + F.n[0] * 1.5, my + F.n[1] * 1.5):
            F = Fr(q, p)
        edges.append((F, z))
        fbox(bm, F, 0.0, F.L, 0.0, 0.42, -0.5, 0.0, QS, back=True, bottom=False)       # the kerb of the quay
        iron_rail(bm, F, 0.0, F.L, 0.42, -0.25)
        a = since[z]
        while a < F.L:                                                                 # lamp posts, and a bench between every other pair
            x, y = F.at(a, -2.6)
            if not mp.in_water(x, y) and not mp.in_building(x, y):
                lamp(bm, x, y, F.u[0], F.u[1], banner=nlamp % 2 == 0)
                nlamp += 1
                if nlamp % 2 == 0 and a + 8.5 < F.L:
                    bench(bm, F, a + 8.5, -3.0)
                    nb_ += 1
            a += 17.0
        since[z] = a - F.L
    for pt in osm().get("points", []):                                                 # the benches the map has
        if pt.get("k") == "bench" and zone(pt["x"], pt["y"]) and edges:
            F, _ = min(edges, key=lambda e: seg_dist(pt["x"], pt["y"], e[0].at(0.0), e[0].at(e[0].L)))
            bench(bm, F, F.a_of((pt["x"], pt["y"])), F.d_of((pt["x"], pt["y"])))
            nb_ += 1
    numb = 0
    if sk:
        FL, FW, A = sk["FL"], sk["FW"], sk["A"]

        def wd(F, a):                                                                  # how far the water is from the wall
            d = 1.0
            while d < 25.0 and not mp.in_water(*F.at(a, d)):
                d += 0.2
            return d

        for h0, h1 in ((1.5, A(33.0)), (A(52.6), FL.L - 1.5)):                           # the clipped hedge behind the railing (cc_175)
            k = max(1, int((h1 - h0) / 8.0))
            for i in range(k):
                a0, a1 = h0 + (h1 - h0) * i / k, h0 + (h1 - h0) * (i + 1) / k - 0.9
                Fh = Fr(FL.at(a0, wd(FL, a0) - 1.9), FL.at(a1, wd(FL, a1) - 1.9))
                fbox(bm, Fh, 0.0, Fh.L, 0.0, 0.95, 0.0, 0.85, HG, back=True, bottom=False)
        p0, p1 = sk["portal"]
        for a in (p0 - 0.9, p0 + 0.9, p1 - 0.9, p1 + 0.9):                               # cone topiary either side of the portal steps
            topiary(bm, *FL.at(a, 1.0), cone=True)
        k = int((p1 - p0 + 6.0) / 1.9)
        for i in range(k + 1):                                                         # bollards across the portal's forecourt
            a = p0 - 3.0 + (p1 - p0 + 6.0) * i / k
            bollard(bm, *FL.at(a, wd(FL, a) - 2.3))
        for w0, w1 in ((0.0, A(34.0)), (A(51.6), FL.L)):                                 # cafe tables in the arcade's walk
            k = 9
            for i in range(k):
                if i % 3 != 1:
                    x, y = FL.at(w0 + (w1 - w0) * (i + 0.5) / k, -2.3)
                    umbrella(bm, x, y, math.atan2(FL.u[1], FL.u[0]), rnd, shade=False)
                    numb += 1
        a = 5.0
        yaw = math.atan2(FW.u[1], FW.u[0])
        while a < FW.L - 4.0:                                                          # the west quay: parasols by the arcade, clipped trees nearer the water (cc_113, cc_193)
            x, y = FW.at(a, 2.3)
            umbrella(bm, x, y, yaw, rnd)
            numb += 1
            if int(a / 5.5) % 2 == 0:
                topiary(bm, *FW.at(a + 2.7, min(wd(FW, a + 2.7) - 2.4, 5.6)))
            a += 5.5
    mats = [simple_mat("nb_iron", (0.012, 0.012, 0.014), 0.45, 0.6),
            simple_mat("nb_quay_stone", (0.50, 0.44, 0.35), 0.85, bump=0.2, bscale=6.0),
            lit_mat("nb_lantern", (0.70, 0.62, 0.42), 0.3, (1.0, 0.70, 0.36), 2.2, 1.2),
            simple_mat("nb_hedge", (0.030, 0.075, 0.022), 0.9, bump=0.8, bscale=14.0),
            simple_mat("nb_canvas", (0.72, 0.66, 0.52), 0.85),
            simple_mat("nb_bench_wood", (0.13, 0.075, 0.04), 0.6, bump=0.2, bscale=20.0)]
    mesh_obj("nb_promenade", bm, mats, smooth=False)
    pf.log("neighbours: promenade, %.0f m of railing, %d lamp posts, %d benches, %d cafe tables" % (sum(e[0].L for e in edges), nlamp, nb_, numb))


# ---------------------------------------------------------------- abras
def abras(mp, sk):
    """The lake's wooden abras (cc_193, 2020-02: a row of them tied up along the Souk's west quay, more by the lake
    front; web_04 / web_27: the shape). About 8 m long, a dark timber hull with a raised stem and stern, a cream
    canopy with a scalloped valance on eight posts (dimensions estimated from the photos: no published figure found)."""
    hull = simple_mat("nb_abra_hull", lin("#4A3020"), 0.55, bump=0.2, bscale=14.0)
    canopy = simple_mat("nb_abra_canopy", lin("#E8DFC8"), 0.8)
    seat = simple_mat("nb_abra_cushion", (0.30, 0.03, 0.03), 0.8)
    if NIGHT:
        add_emission(canopy, (1.0, 0.70, 0.40), 0.25)
    pf.viewer_emission(canopy, (1.0, 0.70, 0.40), 0.2)
    spots = []
    if sk:
        FL, FW, A = sk["FL"], sk["FW"], sk["A"]

        def moor(F, a):
            d = 1.0
            while d < 25.0 and not mp.in_water(*F.at(a, d)):
                d += 0.2
            x, y = F.at(a, d + 1.9)
            if mp.in_water(x, y):
                spots.append((x, y, math.atan2(F.u[1], F.u[0])))
        for a in (A(57.0), A(67.0)):
            moor(FL, a)
        for a in (9.0, 19.0, 29.0, 39.0, 49.0):
            moor(FW, a)
    spots += [(205.0, -168.0, math.radians(18.0)), (118.0, -205.0, math.radians(200.0))]      # two out on the lake
    keep = []
    for sp_ in spots:                                                                           # boats never touch: 11 m between centres
        if all(math.hypot(sp_[0] - k_[0], sp_[1] - k_[1]) > 11.0 for k_ in keep):
            keep.append(sp_)
    spots = keep
    bm = bmesh.new()
    n = 0
    St = 8
    for x, y, yaw in spots:
        if not mp.in_water(x, y):
            continue
        Rm = Matrix.Translation((x, y, 0.10)) @ Matrix.Rotation(yaw, 4, "Z")
        V = lambda px, py, pz: bm.verts.new(Rm @ Vector((px, py, pz)))
        rows = []
        for i in range(St + 1):
            u = -1.0 + 2.0 * i / St
            hb = 1.12 * (1.0 - abs(u) ** 2.4) ** 0.7 + 0.03
            zg = 0.62 + 0.55 * abs(u) ** 2.2 + (0.25 if abs(u) > 0.99 else 0.0)
            px = u * 4.0
            rows.append((px, hb, zg))
        def yd(b_, g_):                                                                      # where the planked side crosses the deck level (z 0.30)
            return b_ - (b_ - 0.72 * b_) * (g_ - 0.30) / (g_ + 0.05)
        for (x0, b0, g0), (x1, b1, g1) in zip(rows, rows[1:]):
            d0_, d1_ = yd(b0, g0), yd(b1, g1)
            for sgn in (1, -1):
                o = [V(x0, sgn * b0, g0), V(x1, sgn * b1, g1), V(x1, sgn * d1_, 0.30), V(x0, sgn * d0_, 0.30)]
                bm.faces.new(o if sgn < 0 else o[::-1]).material_index = 0                       # the planked side above the deck
                o = [V(x0, sgn * d0_, 0.30), V(x1, sgn * d1_, 0.30), V(x1, sgn * b1 * 0.72, -0.05), V(x0, sgn * b0 * 0.72, -0.05)]
                bm.faces.new(o if sgn < 0 else o[::-1]).material_index = 0                       # and below it
                o = [V(x0, sgn * b0 * 0.72, -0.05), V(x1, sgn * b1 * 0.72, -0.05), V(x1, 0.0, -0.22), V(x0, 0.0, -0.22)]
                bm.faces.new(o if sgn < 0 else o[::-1]).material_index = 0
            bm.faces.new([V(x0, -d0_, 0.30), V(x1, -d1_, 0.30), V(x1, d1_, 0.30), V(x0, d0_, 0.30)]).material_index = 0   # the deck closes the hull
        for sgn in (1, -1):                                                                  # stem and stern posts
            pf.beam(bm, Rm @ Vector((sgn * 3.97, 0.0, 1.15)), Rm @ Vector((sgn * 4.25, 0.0, 1.75)), 0.12, mat=0)
            for sy in (1, -1):                                                               # benches along the sides, cushioned
                pf.cube(bm, Rm @ Vector((sgn * 1.25, sy * 0.72, 0.52)), (2.2, 0.36, 0.10), rotz=yaw, mat=2)
        top = []
        for i in range(5):                                                                   # the canopy, cambered
            py = -1.12 + 2.24 * i / 4
            top.append((py, 2.42 + 0.16 * (1.0 - (py / 1.12) ** 2)))
        for (y0, z0), (y1, z1) in zip(top, top[1:]):
            bm.faces.new([V(-2.7, y0, z0), V(2.7, y0, z0), V(2.7, y1, z1), V(-2.7, y1, z1)]).material_index = 1
        for sy in (-1.12, 1.12):                                                             # the valance, scalloped
            for i in range(12):
                x0, x1 = -2.7 + 5.4 * i / 12, -2.7 + 5.4 * (i + 1) / 12
                bm.faces.new([V(x0, sy, 2.42), V(x1, sy, 2.42), V(x1 - 0.06, sy, 2.20), V((x0 + x1) / 2, sy, 2.14), V(x0 + 0.06, sy, 2.20)]).material_index = 1
        for sx in (-2.6, 2.6):
            bm.faces.new([V(sx, -1.12, 2.42), V(sx, 1.12, 2.42), V(sx, 1.12, 2.2), V(sx, -1.12, 2.2)]).material_index = 1
        for sx in (-2.55, -0.85, 0.85, 2.55):
            for sy in (-1.05, 1.05):
                pf.beam(bm, Rm @ Vector((sx, sy, 0.3)), Rm @ Vector((sx, sy, 2.44)), 0.06, mat=0)
        n += 1
    if n:
        mesh_obj("nb_abras", bm, [hull, canopy, seat], smooth=False)
        pf.log("neighbours: %d abras" % n)
    else:
        bm.free()


# ---------------------------------------------------------------- Address Downtown
def mat_banded(name, slab, glass, floor=3.6, pier=7.5, lit=(1.0, 0.72, 0.42)):
    """A residential tower front: a pale balcony slab edge at every floor, blue glass between, a pier every few metres."""
    m, nt, out = new_mat(name)
    hc, pz, nz = wall_coords(nt)
    fv = M(nt, "FRACT", M(nt, "DIVIDE", pz, floor))
    band = M(nt, "MAXIMUM", M(nt, "LESS_THAN", fv, 0.34), M(nt, "LESS_THAN", M(nt, "FRACT", M(nt, "DIVIDE", hc, pier)), 0.09))
    wn = nd(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="2D")
    nt.links.new(pf.comb(nt, M(nt, "FLOOR", M(nt, "DIVIDE", hc, pier / 2)), M(nt, "FLOOR", M(nt, "DIVIDE", pz, floor)), 0.0), wn.inputs["Vector"])
    g = mix(nt, wn.outputs["Value"], (*[v * 0.75 for v in glass], 1), (*glass, 1))
    c = mix(nt, band, g, (*slab, 1))
    b = nd(nt, "ShaderNodeBump", {"Strength": 0.6, "Distance": 0.3})
    nt.links.new(band, b.inputs["Height"])
    p = principled(nt, c, M(nt, "ADD", 0.07, M(nt, "MULTIPLY", band, 0.45)), M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, band), 0.55), spec=0.8, normal=b.outputs[0])
    nt.links.new(p.outputs[0], out.inputs[0])
    if NIGHT:       # a hotel after dark: about a quarter of the rooms lit, warm, each at its own brightness, none near white
        rooms = M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, band), M(nt, "GREATER_THAN", wn.outputs["Value"], 0.75))
        w2 = nd(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="2D")
        nt.links.new(pf.comb(nt, M(nt, "ADD", M(nt, "FLOOR", M(nt, "DIVIDE", hc, pier / 2)), 37.0), M(nt, "FLOOR", M(nt, "DIVIDE", pz, floor)), 0.0), w2.inputs["Vector"])
        add_emission(m, (*lit, 1), M(nt, "MULTIPLY", rooms, pf.maprange(nt, w2.outputs["Value"], 0.0, 1.0, 0.08, 0.42)))
    pf.viewer_color(m, glass, 0.12, 0.5)
    pf.viewer_emission(m, lit, 0.10)
    pf.viewer_facade(m, floor=floor, panel=pier, sill=0.34, fin=0.045, spandrel=slab, fin_color=slab, vary=0.25, lit=0.25, lit_color=lit)
    return m


def balconies(bm, ring, z0, z1, pitch=3.4, mat=5):
    """Deep pill-shaped balcony slabs stacked at every floor in three vertical runs round the plan (cc_215, cc_165): each slab 4 m
    long, 1.7 m deep, 0.4 m thick, with rounded ends and a glass rail on its outer edge."""
    per = sum(math.hypot(ring[(i + 1) % len(ring)][0] - ring[i][0], ring[(i + 1) % len(ring)][1] - ring[i][1]) for i in range(len(ring)))
    pills, s0 = [], 0.0
    for i in range(len(ring)):
        a, b = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1e-6:
            continue
        tx, ty = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = ty, -tx
        d = 2.3
        while d < L - 2.0:
            f = ((s0 + d) / per) % 1.0
            if f < 0.28 or 0.34 < f < 0.62 or 0.68 < f < 0.96:
                pills.append((a[0] + tx * d, a[1] + ty * d, tx, ty, nx, ny))
            d += 5.0
        s0 += L
    z = math.ceil(z0 / pitch) * pitch
    first = len(bm.faces)
    while z < z1 - 0.8:
        for (x, y, tx, ty, nx, ny) in pills:
            hl, dp = 2.3, 2.0
            pts = [(-hl, 0.0), (hl, 0.0), (hl + 0.1, dp * 0.45), (hl - 0.5, dp), (-hl + 0.5, dp), (-hl - 0.1, dp * 0.45)]
            P_ = [(x + tx * u + nx * v, y + ty * u + ny * v) for u, v in pts]
            lo = [bm.verts.new((px, py, z)) for px, py in P_]
            hi = [bm.verts.new((px, py, z + 0.55)) for px, py in P_]
            for k in range(6):
                bm.faces.new((lo[k], lo[(k + 1) % 6], hi[(k + 1) % 6], hi[k])).material_index = mat
            bm.faces.new(hi).material_index = mat
            bm.faces.new(lo[::-1]).material_index = mat
            for k in (2, 3, 4):                                  # the rail along the outer edge
                bm.faces.new((hi[k], hi[(k + 1) % 6], bm.verts.new((*P_[(k + 1) % 6], z + 1.3)), bm.verts.new((*P_[k], z + 1.3)))).material_index = 3
        z += pitch


def clip_lat(poly, nx, ny, d0, lim):
    """Keep the part of a polygon where (x - d0.x) * nx + (y - d0.y) * ny <= lim (Sutherland-Hodgman against one half-plane)."""
    f = lambda p: (p[0] - d0[0]) * nx + (p[1] - d0[1]) * ny - lim
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        fa, fb = f(a), f(b)
        if fa <= 0:
            out.append(a)
        if (fa < 0 < fb) or (fb < 0 < fa):
            t = fa / (fa - fb)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def address_downtown():
    """The Address Downtown, rebuilt from cc_215 (undated, crown unchanged by the 2018 re-clad), cc_165 and cc_209. Curved balcony
    tiers set back every 36 m, a louvred glazed drum with a cornice disc, and ONE blade: a quarter-ellipse sail that stands in front of
    the drum's right half (the left half and its cornice stay visible), with a straight spine on its left edge, ribs and three sign bars
    on its face and two masts on its upper back edge. Proportions are pixels on cc_215's sbs crop against the drum's 200 px width:
    cornice to spire tip 245, drum band 100, cornice to apex 135, blade width 170. Every joint is a contact, not an embedding
    (the inspector counts a part sunk more than 0.3 m into another as piercing): stacked parts leave a 5 cm seam, the blade shell lies
    on the surface of whatever it stands against, the masts stand on the blade's edge."""
    pts = mapped("The Address - Downtown Dubai", part=True)
    if not pts:
        return
    body = mat_banded("nb_address", lin("#DCDEDF"), lin("#6C7479"), floor=3.4, pier=2.6)       # pale silver wall, mid-grey punched glazing (cc_215, cc_165)
    white = simple_mat("nb_address_white", lin("#EDE8DC"), 0.5)
    balc_m = simple_mat("nb_address_balcony", lin("#F0F0EE"), 0.4)
    drum_m = simple_mat("nb_address_drum", lin("#6B7378"), 0.15, 0.5)
    if NIGHT:
        add_emission(white, (0.95, 0.93, 0.88), 0.16)           # the crown and spires are floodlit, softly
    pf.viewer_emission(white, (0.95, 0.93, 0.88), 0.25)
    c = centre(pts)
    to_lake = Vector((-c[0], -c[1] + 150.0, 0.0)).normalized()
    side = Vector((-to_lake.y, to_lake.x, 0.0))
    drum = scaled(pts, 0.70, c, (to_lake.x * 8.5, to_lake.y * 8.5))
    dc = centre(drum)

    def proj(poly):
        return ([(q[0] - dc[0]) * side.x + (q[1] - dc[1]) * side.y for q in poly], [(q[0] - dc[0]) * to_lake.x + (q[1] - dc[1]) * to_lake.y for q in poly])

    def surface(poly):
        la_, de_ = proj(poly)

        def surf(lat):
            best = None
            n_ = len(poly)
            for i in range(n_):
                la, da = la_[i], de_[i]
                lb, db = la_[(i + 1) % n_], de_[(i + 1) % n_]
                if (la - lat) * (lb - lat) <= 0 and abs(lb - la) > 1e-6:
                    d = da + (db - da) * (lat - la) / (lb - la)
                    best = d if best is None else max(best, d)
            return best
        return surf, (min(la_), max(la_))

    lats, deps = proj(drum)
    W = max(lats) - min(lats)
    sc = W / 200.0                                               # metres per pixel on cc_215's sbs crop, where the drum is 200 px wide
    ZTIP = 302.2
    ZRIM = ZTIP - 245.0 * sc
    ZD = ZRIM - 0.9                                              # the drum's top; the cornice disc lies on it
    ZF = ZD - 100.0 * sc
    ZAP = ZRIM + 135.0 * sc
    pf.log("neighbours: Address crown drum %.1f m wide, %.2f m/px: floors end %.0f, rim %.0f, apex %.0f, tip %.0f" % (W, sc, ZF, ZRIM, ZAP, ZTIP))
    bm = bmesh.new()
    tier = 150.0 * sc                                            # a balcony tier is 150 px
    steps, zz, kk = [(20.05, 150.05, 1.00, 0.0)], 150.1, 0.95
    while zz < ZF - 4.0:
        z1 = min(zz + tier, ZF)
        steps.append((zz, z1, kk if z1 < ZF else 0.72, 2.0 + (0.95 - kk) * 60.0 if z1 < ZF else 8.5))
        zz, kk = z1 + 0.05, kk - 0.045
    rings = []
    for z0, z1, k, sh in steps:
        ring = scaled(pts, k, c, (to_lake.x * sh, to_lake.y * sh))
        prism(bm, ring, z0, z1, 0, 1)
        balconies(bm, ring, z0, z1)
        rings.append((z0, z1, ring))
    prism(bm, drum, ZF + 0.06, ZD, 3, 1)                         # the glazed drum, standing on the last floor with a 6 cm seam
    zl = ZF + 2.0
    while zl < ZD - 2.0:                                         # the louvre band: metal slats proud of the glass
        wall_slats(bm, drum, zl, zl + 0.62, 0.14, 4, d0=-0.04)
        zl += 1.1
    wall_slats(bm, drum, ZF + 0.06, ZF + 1.6, 0.14, 2, d0=-0.04)  # the plinth band
    # ---- the blade's lateral frame
    lmin, lmax = min(lats), max(lats)
    lat0 = lmin + 0.40 * W                                       # the straight spine: the drum's left 40 % stays clear of it
    Wb = 0.85 * W                                                # blade max width 170 px of the drum's 200
    zlow = ZF - 36.0
    surf_d, _ = surface(drum)
    # the cornice disc: the part of it left of the blade (the blade is in front of the drum's right half)
    disc = clip_lat(scaled(drum, 1.16, centre(drum)), side.x, side.y, dc, lat0 - 0.4)
    if len(disc) >= 3:
        bd = bmesh.new()
        prism(bd, disc, ZD + 0.06, ZRIM, 2, 2)
        bd.normal_update()
        under = [f for f in bd.faces if f.normal.z < -0.9]
        bmesh.ops.poke(bd, faces=under, offset=0.0)              # a vertex on the underside, over the drum: the overhanging disc is held by it
        mesh_obj("nb_address_cornice", bd, [body, simple_mat("nb_address_roof", (0.35, 0.35, 0.34), 0.8), white], smooth=False)
    mesh_obj("nb_address_tower", bm, [body, simple_mat("nb_address_roof", (0.35, 0.35, 0.34), 0.8), white, drum_m,
                                      simple_mat("nb_address_louvre", (0.62, 0.64, 0.66), 0.25, 0.85), balc_m], smooth=False)
    # ---- the blade
    bm = bmesh.new()

    def ztop(lat):
        t = min(1.0, max(0.0, (lat - lat0) / Wb))
        return zlow + (ZAP - zlow) * math.sqrt(max(0.0, 1.0 - t * t))

    def P3(lat, z, d):
        return bm.verts.new((dc[0] + side.x * lat + to_lake.x * d, dc[1] + side.y * lat + to_lake.y * d, z))

    N = 28
    cols = [lat0 + Wb * (i / N) for i in range(N + 1)]
    TH_, TK = 0.28, 1.7                                          # a thin skin on the drum and tiers, a 1.7 m thick blade above the drum
    def shell(l0, l1, za0, za1, zb0, zb1, sf, back):
        """One column of the blade between two curves on the surface function sf: front at sf + TH_, back at sf - back."""
        l0, l1 = l0 + 0.02, l1 - 0.02                            # a 4 cm seam between columns: each is its own part, so no shell wraps round a solid
        d0f, d1f = sf(l0), sf(l1)
        if d0f is None or d1f is None:
            return
        f = [P3(l0, za0, d0f + TH_), P3(l1, za1, d1f + TH_), P3(l1, zb1, d1f + TH_), P3(l0, zb0, d0f + TH_)]
        k_ = [P3(l0, za0, d0f - back), P3(l1, za1, d1f - back), P3(l1, zb1, d1f - back), P3(l0, zb0, d0f - back)]
        bm.faces.new(f).material_index = 0
        bm.faces.new(k_[::-1]).material_index = 0
        bm.faces.new((f[3], f[2], k_[2], k_[3])).material_index = 0
        bm.faces.new((f[0], k_[0], k_[1], f[1])).material_index = 0
        bm.faces.new((f[0], f[3], k_[3], k_[0])).material_index = 0
        bm.faces.new((f[1], k_[1], k_[2], f[2])).material_index = 0

    ZB0 = ZD + 0.06
    for i in range(N):
        l0, l1 = cols[i], cols[i + 1]
        t0, t1 = ztop(l0), ztop(l1)
        if min(t0, t1) > ZB0 + 0.5:                              # the thick blade above the drum
            shell(l0, l1, ZB0, ZB0, t0, t1, surf_d, TK)
        sf, (a_, b_) = surface(drum)                                # the thin skin on the drum itself; the tiers below carry no skin (it would meet their balconies)
        if a_ + 0.3 < l0 and l1 < b_ - 0.3:
            tm = (t0 + t1) / 2
            lo, hi = ZF + 0.06, min(ZD, max(tm, ZF + 0.06))
            if hi - lo > 0.8:
                shell(l0, l1, lo, lo, min(hi, t0), min(hi, t1), sf, 0.0)
    mesh_obj("nb_address_sail", bm, [white], smooth=False)
    # ---- ribs on the thick blade's face, sign bars and the straight spine: small closed boxes, each sunk 5 cm into the blade
    bm = bmesh.new()

    def box8(l0, l1, z0, z1, d0, d1):
        v = [[[P3(l, z, d) for d in (d0, d1)] for z in (z0, z1)] for l in (l0, l1)]
        for q in (((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)), ((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)),
                  ((0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 0, 0)), ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)),
                  ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)), ((0, 0, 1), (0, 1, 1), (1, 1, 1), (1, 0, 1))):
            bm.faces.new([v[i][j][k] for i, j, k in q]).material_index = 0

    for i in range(1, N * 2):
        la = lat0 + Wb * i / (N * 2.0)
        z_t = ztop(la + 0.01) - 0.6
        d = surf_d(la)
        ci = min(N - 1, max(0, int((la - lat0) / (Wb / N))))
        col_ok = surf_d(cols[ci] + 0.02) is not None and surf_d(cols[ci + 1] - 0.02) is not None and min(ztop(cols[ci]), ztop(cols[ci + 1])) > ZB0 + 0.5
        if d is not None and col_ok and surf_d(la + 0.25) is not None and z_t > ZB0 + 4.0:      # only where the blade column is
            box8(la, la + 0.2, ZB0 + 0.5, z_t, d + TH_ - 0.05, d + TH_ + 0.06)
    for z in (ZRIM + 4.0, ZRIM + 5.4, ZRIM + 6.8):
        l0, l1 = lat0 + Wb * 0.10, lat0 + Wb * (0.40 - 0.04 * (z - ZRIM - 4.0))
        ls = [l0 + (l1 - l0) * j / 6.0 for j in range(7)]
        for p0, p1 in zip(ls, ls[1:]):
            q0 = surf_d(p0)
            if q0 is not None:
                box8(p0, p1, z, z + 0.55, q0 + TH_ - 0.05, q0 + TH_ + 0.14)
    mesh_obj("nb_address_blade_detail", bm, [white], smooth=False)
    for off, top, r0 in ((0.06, ZTIP, 0.85), (0.17, ZRIM + 0.8 * (ZTIP - ZRIM), 0.85)):     # 1.7 m thick; the second a fifth lower
        lat = lat0 + Wb * off
        d = surf_d(lat)
        if d is None:
            continue
        zf = max(ztop(lat - r0), ztop(lat + r0)) - 0.0           # standing on the blade's curved upper edge (it sinks at most 0.25 m)
        b2 = bmesh.new()
        lathe(b2, [(r0, zf), (r0, top - 8.0), (r0 * 0.6, top - 3.0), (0.2, top)], seg=12, mat=0, cap_top=True)
        mesh_obj("nb_address_spire", b2, [white], smooth=True, loc=(dc[0] + side.x * lat + to_lake.x * (d - TK / 2 + TH_ / 2), dc[1] + side.y * lat + to_lake.y * (d - TK / 2 + TH_ / 2), 0.0))


# ---------------------------------------------------------------- Dubai Opera
def opera():
    """Dubai Opera (2016): a glass dhow. The glass leans outward under one thick white roof that oversails it all
    round and lifts to the bow; dark raking mullions every 6 m. Shape read from refs/cc_185 (undated, cranes behind:
    about 2016-17) and refs/cc_184; outline from the map; heights estimated (stern 27 m, bow 40 m)."""
    pts = mapped("دار دبي للأوبرا")               # the Arabic name is unique to the opera house (the English one also matches the Address Residences towers)
    if not pts:
        return
    glass = look.mat_glass("nb_opera_glass", lin("#4E6268"), mullion=2.0)
    # the warm timber interior shows through the glass by day and makes the building a lantern at night
    add_emission(glass, lin("#B98A55"), 0.55 if NIGHT else 0.04)
    pf.viewer_color(glass, tuple(0.7 * a + 0.3 * b for a, b in zip(lin("#4E6268"), lin("#B98A55"))), 0.12, 0.4)
    pf.viewer_emission(glass, (1.0, 0.70, 0.38), 0.5)
    roof = simple_mat("nb_opera_roof", lin("#E6E6E3"), 0.45)
    frame = simple_mat("nb_opera_frame", (0.03, 0.03, 0.035), 0.4, 0.6)
    stern_x, bow_x = min(q[0] for q in pts), max(q[0] for q in pts)
    L = bow_x - stern_x
    c = centre(pts)
    zr = lambda x: 24.0 + 16.0 * (((x - stern_x) / L) ** 2.2) + 3.0 * (1 - (x - stern_x) / L) ** 3
    sc = lambda q, k: (c[0] + (q[0] - c[0]) * k, c[1] + (q[1] - c[1]) * k)
    per, ring = [], pts + [pts[0]]
    for (x0, y0), (x1, y1) in zip(ring, ring[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 3.0))
        per += [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(n)]
    bm = bmesh.new()
    prism(bm, scaled(pts, 1.06, c), 0.0, 1.2, 1, 1)             # plinth
    base = [bm.verts.new((*sc(q, 0.93), 1.2)) for q in per]      # the glass leans out: foot 7% inside the roof line
    top = [bm.verts.new((q[0], q[1], zr(q[0]))) for q in per]
    e0 = [bm.verts.new((*sc(q, 1.10), zr(q[0]) + 0.3)) for q in per]
    e1 = [bm.verts.new((*sc(q, 1.10), zr(q[0]) + 2.6)) for q in per]
    cz = bm.verts.new((c[0], c[1], zr(c[0]) + 3.4))
    n = len(per)
    for i in range(n):
        j = (i + 1) % n
        for quad, mi in (((base[i], base[j], top[j], top[i]), 0), ((top[i], top[j], e0[j], e0[i]), 1), ((e0[i], e0[j], e1[j], e1[i]), 1)):
            bm.faces.new(quad).material_index = mi
        bm.faces.new((e1[i], e1[j], cz)).material_index = 1
    cb = bm.verts.new((c[0], c[1], 1.2))
    for i in range(n):                                           # the hull's underside, so it is a closed solid sitting on the plinth
        bm.faces.new((base[(i + 1) % n], base[i], cb)).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for i in range(0, n, 2):                                     # raking mullions, 6 m apart
        q, b = per[i], sc(per[i], 0.93)
        pf.beam(bm, (b[0], b[1], 1.2), (q[0], q[1], zr(q[0])), 0.22, 0.5, mat=2)
    mesh_obj("nb_opera", bm, [glass, roof, frame], smooth=False)


def clip_x(pts, lo, hi):
    """A polygon clipped to lo <= x <= hi (Sutherland-Hodgman, two planes)."""
    def clip(poly, keep, cross):
        out = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            ka, kb = keep(a), keep(b)
            if ka:
                out.append(a)
            if ka != kb:
                out.append(cross(a, b))
        return out
    def at(xc):
        return lambda a, b: (xc, a[1] + (b[1] - a[1]) * (xc - a[0]) / (b[0] - a[0]))
    p = clip(list(pts), lambda q: q[0] >= lo, at(lo))
    return clip(p, lambda q: q[0] <= hi, at(hi)) if len(p) >= 3 else []


# ---------------------------------------------------------------- the Dubai Mall's lake front
ROTUNDA = ((151.5, -26.0), 36.1)        # circles fitted to the mapped outline (residual under 0.3 m): the Fashion Avenue rotunda
ATRIUM = ((361.7, -130.5), 39.1)        # and the round atrium by the Souk bridge, where the map has the Apple Store (OSM node at 352, -152)
RG, WH, FG, CU, CF, AG, LF, UM, MT = range(10, 19)


def offset_line(pts, d):
    """An open polyline moved d metres to the right of its direction (mitred)."""
    out = []
    for i, (x, y) in enumerate(pts):
        ns = []
        for a, b in ((pts[i - 1], pts[i]), (pts[i], pts[min(i + 1, len(pts) - 1)])):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L > 1e-6 and (i > 0 or a is pts[i]):
                ns.append(((b[1] - a[1]) / L, -(b[0] - a[0]) / L))
        nx, ny = sum(q[0] for q in ns) / len(ns), sum(q[1] for q in ns) / len(ns)
        k = max(0.5, nx * ns[0][0] + ny * ns[0][1])
        out.append((x + nx / k * d, y + ny / k * d))
    return out


def mall_front(mp):
    """The mall keeps its mapped block (place.json gives it its stone colour). Where its wall faces the lake it gets
    what the photos show there:
      - the Fashion Avenue rotunda (cc_40, 2018-01): five stacked curved terraces with glass balustrades round a
        glazed drum, a copper-coloured drum on top, a colonnade at the promenade;
      - between the rotunda and the round atrium (aerial web_19, recent): restaurant terraces stepping back in two
        decks with sand-coloured fascias and glass rails over the promenade's shop fronts;
      - on the round atrium by the Souk bridge: the Apple Store's terrace (2017), a 56 m curved balcony behind 18
        carbon-fibre 'solar wings' 11.4 m high (Foster + Partners' figures). The map has the store there (OSM node)
        and the aerial shows the curved front; its height on the wall is an estimate. The wings stand closed by
        day and fold open after dark."""
    raw = mapped("The Dubai Mall", raw=True)
    if not raw:
        return None
    rnd = random.Random(3)
    n = len(raw)
    if pf.signed_area(raw) > 0:
        raw = raw[::-1]                                             # walk it clockwise: the lake on the left
    i0 = min(range(n), key=lambda i: math.hypot(raw[i][0] - 457.3, raw[i][1] + 201.4))
    i1 = min(range(n), key=lambda i: math.hypot(raw[i][0] - 120.2, raw[i][1] + 43.3))
    if i1 < i0:
        i0, i1 = i1, i0
    line = raw[i0:i1 + 1]
    (rcx, rcy), rr = ROTUNDA
    (acx, acy), ar = ATRIUM
    TH0, TH1 = math.radians(188.0), math.radians(262.0)

    def kind(mx, my):
        if abs(math.hypot(mx - rcx, my - rcy) - rr) < 2.5:
            return "rotunda"
        if abs(math.hypot(mx - acx, my - acy) - ar) < 2.5 and TH0 - 0.05 < math.atan2(my - acy, mx - acx) % (2 * math.pi) < TH1 + 0.05:
            return "apple"
        return "deck"

    mats = arabesque_mats("nb_mall", (0.64, 0.52, 0.36), (0.72, 0.62, 0.47))
    rail_glass = simple_mat("nb_mall_rail_glass", (0.20, 0.27, 0.30), 0.05, 0.0)
    white = simple_mat("nb_mall_slab", (0.66, 0.66, 0.64), 0.6)
    drum = look.mat_glass("nb_mall_drum_glass", (0.10, 0.15, 0.18), mullion=1.5)
    pf.viewer_facade(drum, floor=5.2, panel=1.5, sill=0.12, fin=0.03, spandrel=(0.55, 0.56, 0.57), fin_color=(0.55, 0.56, 0.57), vary=0.12, lit=0.3, lit_color=(1.0, 0.80, 0.55))
    if NIGHT:
        add_emission(drum, (1.0, 0.74, 0.46), 0.22)
    pf.viewer_emission(drum, (1.0, 0.80, 0.55), 0.25)
    copper = simple_mat("nb_mall_copper", (0.50, 0.26, 0.10), 0.45, 0.6)
    carbon = simple_mat("nb_apple_wings", (0.022, 0.022, 0.026), 0.4, 0.3)
    store = look.mat_glass("nb_apple_glass", (0.30, 0.34, 0.36), mullion=3.1)
    add_emission(store, (1.0, 0.90, 0.76), 0.16 if NIGHT else 0.05)          # the bright shop floor behind the glass
    pf.viewer_emission(store, (1.0, 0.90, 0.76), 0.7)
    leaf = simple_mat("nb_mall_foliage", (0.035, 0.085, 0.025), 0.9, bump=0.8, bscale=10.0)
    parasol = simple_mat("nb_mall_parasol", (0.75, 0.74, 0.70), 0.85)
    metal = simple_mat("nb_mall_metal", (0.25, 0.25, 0.26), 0.35, 0.8)
    bm = bmesh.new()
    made = 0.0
    # ---- the stepped terraces
    runs, cur = [], []
    for i in range(len(line) - 1):
        (x0, y0), (x1, y1) = line[i], line[i + 1]
        Ls = math.hypot(x1 - x0, y1 - y0)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        nx, ny = -(y1 - y0) / (Ls or 1e-9), (x1 - x0) / (Ls or 1e-9)
        ok = Ls > 0.5 and kind(mx, my) == "deck" and any(mp.in_water(mx + nx * d, my + ny * d) for d in (14.0, 28.0, 45.0, 60.0))
        if ok:
            cur = cur or [line[i]]
            cur.append(line[i + 1])
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    Z1, Z2, ZM = 6.0, 11.5, 20.0
    SKIN = 1.05                                                     # the stone front stands this far off the mapped block: room for its reveals
    for run in runs:
        pl = run[::-1]                                              # so that the lake is on the right: frames face it
        if sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pl, pl[1:])) < 12.0:
            continue
        wall, e1, e2, cr = offset_line(pl, SKIN), offset_line(pl, 8.6), offset_line(pl, 5.2), offset_line(pl, SKIN + 1.1)
        wg = offset_line(pl, SKIN + 0.06)                           # the decks stop 6 cm short of the stone skin: a joint, not an intersection
        for a_, b_ in ((pl[0], wall[0]), (wall[-1], pl[-1])):                                # the skin's two ends
            Fe = Fr(a_, b_)
            fq(bm, Fe, 0.0, Fe.L, 0.0, ZM)
        for j in range(len(pl) - 1):
            F = Fr(wall[j], wall[j + 1])
            made += F.L
            if F.L < 2.5:
                fq(bm, F, 0.0, F.L, 0.0, ZM)
            else:
                stretch(bm, F, 0.0, F.L, 0.0, ZM, [("shop", 0.0, 4.2, 4.5, 0.0), ("win", 6.9, 3.6, 3.3, 0.0), ("win", 12.4, 3.6, 3.4, 0.0)], rnd, pitch=6.0)
            if any(inpoly(q[0], q[1], raw) or line_dist(q[0], q[1], raw, closed=True) < 1.2
                   for q in (e1[j], e1[j + 1], ((e1[j][0] + e1[j + 1][0]) / 2, (e1[j][1] + e1[j + 1][1]) / 2))):
                continue                                            # a reentrant corner: the 8.6 m deck would run into the mall's own wall (or the rotunda)
            for z, edge, deck in ((Z1, e1, True), (Z2, e2, True), (ZM, cr, False)):
                Fe = Fr(edge[j], edge[j + 1])
                din0, din1 = Fe.d_of(wall[j]), Fe.d_of(wall[j + 1])
                top = [Fe.v(bm, 0.0, z), Fe.v(bm, Fe.L, z), bm.verts.new((*wg[j + 1], z)), bm.verts.new((*wg[j], z))]
                bm.faces.new(top).material_index = R
                und = [Fe.v(bm, 0.0, z - 0.5), Fe.v(bm, Fe.L, z - 0.5), bm.verts.new((*wg[j + 1], z - 0.5)), bm.verts.new((*wg[j], z - 0.5))]
                bm.faces.new(und[::-1]).material_index = C
                fq(bm, Fe, 0.0, Fe.L, z - 0.5, z, 0.0, C)                                   # the sand-coloured fascia
                if not deck:
                    continue
                fq(bm, Fe, 0.0, Fe.L, z, z + 1.12, -0.10, RG)                              # the glass balustrade and its handrail
                fbox(bm, Fe, 0.0, Fe.L, z + 1.12, z + 1.17, -0.14, -0.06, MT, back=True)
                k = max(1, int(round(Fe.L / 6.0)))
                for i in range(k):
                    a = Fe.L * (i + 0.5) / k
                    if z == Z1:                                                            # stone piers carry the lower deck
                        fbox(bm, Fe, a - 0.4, a + 0.4, 0.0, z - 0.53, -1.3, -0.5, S, back=True, bottom=False, top=False)
                        if i % 2 == 0:
                            x, y = Fe.at(a, -3.4)
                            umbrella(bm, x, y, math.atan2(Fe.u[1], Fe.u[0]), rnd, z=z + 0.03, mats=(MT, UM, T))
                    else:
                        x, y = Fe.at(a, -0.6)
                        post(bm, x, y, Z1 + 0.03, z - 0.53, 0.22, C, seg=8, cap=False)
    # ---- the Fashion Avenue rotunda
    P = lambda cx, cy, r, th: (cx + r * math.cos(th), cy + r * math.sin(th))
    RA0, RA1, st = math.radians(196.0), math.radians(324.0), math.radians(4.0)
    ks = int(round((RA1 - RA0) / st))
    ZRT = 31.6
    blk = next((q_ for q_ in ([(float(x), float(y)) for x, y in b_["p"]] for b_ in osm()["buildings"] if b_.get("h") == 50.0 and b_.get("lv") == 13.0 and not b_.get("name")) if 90 < min(v[0] for v in q_) < 100), None)   # the mapped 50 m glass wing beside the rotunda
    def wall_r(t0, t1):
        """How far out the mapped wall reaches (from the circle's centre) over this angle: it runs up to 0.6 m beyond the fitted circle, and the glass and the balconies must stand outside it."""
        best = rr
        for tt in (t0, (2 * t0 + t1) / 3, (t0 + t1) / 2, (t0 + 2 * t1) / 3, t1):
            r_ = rr - 3.0
            while r_ < rr + 3.0:
                if inpoly(*P(rcx, rcy, r_, tt), raw):
                    best = max(best, r_)
                r_ += 0.05
        return min(best, rr + 1.0)

    RG0 = max(wall_r(RA0 + q * st, RA0 + (q + 1) * st) for q in range(ks)) + 0.15      # one radius for the glass and the balconies on the lake side: no steps where the wall's reach changes
    for k in range(90):                                              # the glazed drum: the lake side from the ground, the rest above the mall's roof
        t0, t1 = RA0 + k * st, RA0 + (k + 1) * st
        mx_, my_ = P(rcx, rcy, rr, (t0 + t1) / 2)
        if blk and (inpoly(mx_, my_, blk) or line_dist(mx_, my_, blk, True) < 2.5):          # the drum stops where that wing stands
            continue
        rg = RG0 if k < ks else wall_r(t0, t1) + 0.15
        F = Fr(P(rcx, rcy, rg, t0), P(rcx, rcy, rg, t1))
        fq(bm, F, 0.0, F.L, 0.0 if k < ks else ZM - 0.2, ZRT, 0.0, FG)
        Fc = Fr(P(rcx, rcy, rr - 6.0, t0), P(rcx, rcy, rr - 6.0, t1))                       # the copper drum on the roof
        fq(bm, Fc, 0.0, Fc.L, ZRT, ZRT + 6.2, 0.0, CU)
        if k % 3 == 0:
            fq(bm, Fc, Fc.L * 0.3, Fc.L * 0.7, ZRT + 1.0, ZRT + 5.2, 0.05, G)
        bm.faces.new([bm.verts.new((*P(rcx, rcy, rg, t0), ZRT)), bm.verts.new((*P(rcx, rcy, rg, t1), ZRT)), bm.verts.new((*P(rcx, rcy, rr - 6.0, t1), ZRT)), bm.verts.new((*P(rcx, rcy, rr - 6.0, t0), ZRT))]).material_index = R   # the roof of the glass drum is a ring: the copper drum stands on its inner edge
        bm.faces.new([bm.verts.new((rcx, rcy, ZRT + 6.2)), bm.verts.new((*P(rcx, rcy, rr - 6.0, t0), ZRT + 6.2)), bm.verts.new((*P(rcx, rcy, rr - 6.0, t1), ZRT + 6.2))]).material_index = R
    for k in range(ks):
        t0, t1 = RA0 + k * st, RA0 + (k + 1) * st
        mx_, my_ = P(rcx, rcy, rr + 4.0, (t0 + t1) / 2)
        if blk and (inpoly(mx_, my_, blk) or line_dist(mx_, my_, blk, True) < 3.0):
            continue
        if any(inpoly(*P(rcx, rcy, rr + rad_, tt_), raw) or line_dist(*P(rcx, rcy, rr + rad_, tt_), raw, True) < 0.6 for rad_ in (1.0, 2.0, 3.0, 3.7) for tt_ in (t0, t0 + (t1 - t0) * 0.25, (t0 + t1) / 2, t0 + (t1 - t0) * 0.75, t1)):          # where the mapped outline lies beyond the circle the balconies would stand inside the block
            continue
        for lv, z in enumerate((5.6, 10.8, 16.0, 21.2, 26.4, ZRT)):
            out = 3.4 if z < ZRT else 4.6
            Fo = Fr(P(rcx, rcy, rr + out, t0), P(rcx, rcy, rr + out, t1))
            fbox(bm, Fo, 0.0, Fo.L, z - 0.5, z, -out + (RG0 + 0.03 - rr), 0.0, WH)
            if z < ZRT:
                fq(bm, Fo, 0.0, Fo.L, z, z + 1.12, -0.10, RG)
                fbox(bm, Fo, 0.0, Fo.L, z + 1.12, z + 1.17, -0.14, -0.06, MT, back=True)
        if k % 3 == 1:                                                                     # the colonnade at the promenade
            x, y = P(rcx, rcy, rr + 2.8, (t0 + t1) / 2)
            post(bm, x, y, 0.0, 5.1, 0.38, WH, seg=10, cap=False)
    made += rr * (RA1 - RA0)
    # ---- the Apple terrace on the round atrium
    ZA0, ZA1, NW = 8.6, 20.03, 18
    ws = (TH1 - TH0) / NW
    phi = math.radians(72.0) if NIGHT else 0.0                       # how far the wings are folded open
    for k in range(NW):
        t0, t1 = TH0 + k * ws, TH0 + (k + 1) * ws
        Fb = Fr(P(acx, acy, ar + SKIN, t0), P(acx, acy, ar + SKIN, t1))
        stretch(bm, Fb, 0.0, Fb.L, 0.0, ZA0, [("shop", 0.0, Fb.L - 0.9, 4.6, 0.0)], rnd, pitch=Fb.L)   # the promenade's shop fronts under the terrace
        Fg = Fr(P(acx, acy, ar + 0.3, t0), P(acx, acy, ar + 0.3, t1))
        fq(bm, Fg, 0.0, Fg.L, ZA0 + 0.03, ZA1 - 0.1, 0.0, AG)                                     # the two-storey glass front of the store
        Fo = Fr(P(acx, acy, ar + 4.6, t0), P(acx, acy, ar + 4.6, t1))
        fbox(bm, Fo, 0.0, Fo.L, ZA0 - 0.6, ZA0, -4.2, 0.0, C)                              # the terrace
        fq(bm, Fo, 0.0, Fo.L, ZA0, ZA0 + 1.15, -0.10, RG)
        fbox(bm, Fo, -0.1, Fo.L + 0.1, ZA1, ZA1 + 0.7, -5.2, 0.6, C)                       # the stone eyebrow over the wings
        if k % 2 == 0:                                                                     # nine trees in round planters
            x, y = P(acx, acy, ar + 2.3, (t0 + t1) / 2)
            post(bm, x, y, ZA0, ZA0 + 0.8, 0.85, WH, seg=10)
            post(bm, x, y, ZA0 + 0.8, ZA0 + 2.6, 0.07, T, seg=5, cap=False)
            post(bm, x, y, ZA0 + 2.6, ZA0 + 3.6, 0.7, LF, seg=8, r1=1.25, cap=False)
            post(bm, x, y, ZA0 + 3.6, ZA0 + 4.9, 1.25, LF, seg=8, r1=0.5)
        # one wing: a frame of carbon-fibre tubes and a dense net of rods; hinged at the top and at mid-height, it folds outward
        Fw = Fr(P(acx, acy, ar + 4.25, t0), P(acx, acy, ar + 4.25, t1))
        w, zt, Lh = Fw.L, ZA1, (ZA1 - ZA0) / 2.0

        def wv(a, z):
            r_ = zt - z
            if r_ <= Lh:
                return Fw.v(bm, a, zt - r_ * math.cos(phi), r_ * math.sin(phi))
            r2 = r_ - Lh
            return Fw.v(bm, a, zt - Lh * math.cos(phi) - r2 * math.cos(phi), Lh * math.sin(phi) - r2 * math.sin(phi))

        def wq(pts):
            bm.faces.new([wv(a, z) for a, z in pts]).material_index = CF

        g = 0.06
        for a_ in (g, w - g - 0.08):
            for zb_, zt_ in ((ZA0, ZA0 + Lh), (ZA0 + Lh, zt)):
                wq([(a_, zb_), (a_ + 0.08, zb_), (a_ + 0.08, zt_), (a_, zt_)])
        for z_ in (ZA0, ZA0 + Lh - 0.05, ZA0 + Lh, zt - 0.10):
            wq([(g, z_), (w - g, z_), (w - g, z_ + 0.10), (g, z_ + 0.10)])
        sl, dz, th_ = 1.7, 0.62, 0.045
        for half0, half1 in ((ZA0 + 0.1, ZA0 + Lh - 0.05), (ZA0 + Lh + 0.1, zt - 0.1)):
            for sgn in (1, -1):
                zc = half0 - sl * (w - 2 * g) + (0.3 if sgn > 0 else 0.0)
                while zc < half1:
                    aa, bb = g + 0.08, w - g - 0.08                 # the rod runs z = zc + sl * (a - aa), or mirrored
                    lo = max(aa, aa + (half0 - zc) / sl)
                    hi = min(bb, aa + (half1 - zc) / sl)
                    if hi - lo > 0.15:
                        za, zb_ = zc + sl * (lo - aa), zc + sl * (hi - aa)
                        if sgn < 0:
                            lo, hi = aa + bb - lo, aa + bb - hi
                        wq([(lo, za), (lo, za + th_ * 2), (hi, zb_ + th_ * 2), (hi, zb_)])
                    zc += dz
    made += (ar + 4.6) * (TH1 - TH0)
    mesh_obj("nb_mall_front", bm, mats + [rail_glass, white, drum, copper, carbon, store, leaf, parasol, metal], smooth=False)
    pf.log("neighbours: Dubai Mall lake front, %.0f m of terraces, rotunda and Apple terrace" % made)
    return line



# ================================================================ roofs and crowns (the view from above)
# Sources for what follows (rule 10): Dubai Mall roof layout from cc_234 (Rob Young, aerial from the Burj Khalifa, about
# 2013; the core roof has not been rebuilt since, only the Fashion Avenue extension of 2018) and cc_267 / cc_254 (roof
# lights, 2019 for cc_254); positions of the round atria and concourses from the map's indoor corridors (OSM). Address Sky
# View: cc_241 (2021, bridge truss wing) with Skyscraper Center / Emaar figures (bridge 85 x 30 x 22 m at level 51,
# a 70 m roof pool, Tower 1 264 m, Tower 2 236 m, 2017-2018). Kempinski The Boulevard: Skyscraper Center (top floor 275 m,
# two spires to 370 m). Il Primo: Skyscraper Center / WSP (356 m, steel crown added after the 2021 topping out).
# Fountain Views: Dewan Architects (stepped roofs, penthouse terraces on the top six levels).
RM, RF, RP, RG, RX, RD, RO, RK, RS, RT = range(10)      # roof, parapet/curb, glass, plant, dome, gold, dark glazing, rib, steel, trim


def roof_mats(tag="mall"):
    wall = simple_mat("nb_%s_wall" % tag, (0.549, 0.457, 0.305), 0.85, bump=0.2, bscale=6.0)
    return [simple_mat("nb_%s_membrane" % tag, (0.60, 0.60, 0.57), 0.88),
            simple_mat("nb_%s_curb" % tag, (0.74, 0.73, 0.70), 0.7),
            simple_mat("nb_%s_skylight" % tag, (0.09, 0.15, 0.19), 0.05, 0.1),
            simple_mat("nb_%s_plant" % tag, (0.62, 0.63, 0.63), 0.6, 0.2),
            simple_mat("nb_%s_dome" % tag, (0.78, 0.78, 0.75), 0.6),
            simple_mat("nb_%s_gilt" % tag, (0.62, 0.42, 0.08), 0.3, 0.8),
            simple_mat("nb_%s_shopglass" % tag, (0.035, 0.05, 0.06), 0.1),
            simple_mat("nb_%s_rib" % tag, (0.70, 0.70, 0.68), 0.4, 0.5),
            simple_mat("nb_%s_steel" % tag, (0.80, 0.81, 0.82), 0.3, 0.7),
            wall]


def inpoly(x, y, P):
    c = False
    n = len(P)
    for i in range(n):
        x0, y0 = P[i]
        x1, y1 = P[i - 1]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def fits_in(P, x, y, gap):
    return inpoly(x, y, P) and line_dist(x, y, P, closed=True) >= gap


def lathe_at(bm, x, y, z, prof, seg=48, mat=0, cap_top=False):
    before = set(bm.verts)
    lathe(bm, prof, seg=seg, mat=mat, cap_top=cap_top)
    for v in set(bm.verts) - before:
        v.co.x += x
        v.co.y += y
        v.co.z += z


def quad(bm, a, b, c, d, mat):
    try:
        bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)]).material_index = mat
    except ValueError:
        pass


def deck_bays(bm, P, ang, z, mat, gap=2.5, rows=5.0, aisle=6.3, pitch=2.5, margin=1.5, lw=0.13):
    """Parking bay lines on a deck: rows of bays 5 m deep and 2.5 m wide either side of 6.3 m aisles, clipped to the outline."""
    ux, uy = math.cos(ang), math.sin(ang)
    vx, vy = -uy, ux
    us = [p[0] * ux + p[1] * uy for p in P]
    vs = [p[0] * vx + p[1] * vy for p in P]
    n = 0
    v = min(vs) + gap
    mod = 2 * rows + aisle
    while v < max(vs) - gap:
        for r0, r1 in ((v, v + rows), (v + rows + aisle, v + 2 * rows + aisle)):
            u = min(us) + gap
            while u < max(us) - gap:
                pts = [(u * ux + vv * vx, u * uy + vv * vy) for vv in (r0, r1)]
                if all(fits_in(P, x, y, margin) for x, y in pts):
                    (x0, y0), (x1, y1) = pts
                    quad(bm, (x0 - ux * lw, y0 - uy * lw, z), (x0 + ux * lw, y0 + uy * lw, z), (x1 + ux * lw, y1 + uy * lw, z), (x1 - ux * lw, y1 - uy * lw, z), mat)
                    n += 1
                u += pitch
        v += mod + rows * 0 + 0.0
    return n


def strip_walls(bm, P, z0, z1, off, mat, minlen=0.3):
    """A thin facing on every wall of a counter-clockwise outline, `off` metres proud of it."""
    for i in range(len(P)):
        (x0, y0), (x1, y1) = P[i], P[(i + 1) % len(P)]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < minlen:
            continue
        nx, ny = (y1 - y0) / L, -(x1 - x0) / L
        quad(bm, (x0 + nx * off, y0 + ny * off, z0), (x1 + nx * off, y1 + ny * off, z0), (x1 + nx * off, y1 + ny * off, z1), (x0 + nx * off, y0 + ny * off, z1), mat)


def wall_slats(bm, P, z0, z1, d1, mat, d0=0.0):
    """A thin closed box on each wall of a counter-clockwise outline, from d0 to d1 metres off the wall (a louvre slat, a plinth band)."""
    for i in range(len(P)):
        (x0, y0), (x1, y1) = P[i], P[(i + 1) % len(P)]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.4:
            continue
        nx, ny = (y1 - y0) / L, -(x1 - x0) / L
        ux_, uy_ = (x1 - x0) / L * 0.06, (y1 - y0) / L * 0.06                   # slats stop 6 cm short of each corner: neighbours never weld into a ring
        x0, y0, x1, y1 = x0 + ux_, y0 + uy_, x1 - ux_, y1 - uy_
        a = [(x0 + nx * d0, y0 + ny * d0), (x1 + nx * d0, y1 + ny * d0), (x1 + nx * d1, y1 + ny * d1), (x0 + nx * d1, y0 + ny * d1)]
        lo = [bm.verts.new((px, py, z0)) for px, py in a]
        hi = [bm.verts.new((px, py, z1)) for px, py in a]
        fs = [bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k])) for k in range(4)] + [bm.faces.new(hi), bm.faces.new(lo[::-1])]
        for f_ in fs:
            f_.material_index = mat
        bmesh.ops.recalc_face_normals(bm, faces=fs)


def parapet_ring(bm, P, z, h, t, mat, minlen=0.5):
    """A coping wall on the inside of a counter-clockwise outline, between z and z + h."""
    for i in range(len(P)):
        (x0, y0), (x1, y1) = P[i], P[(i + 1) % len(P)]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < minlen:
            continue
        ix, iy = -(y1 - y0) / L, (x1 - x0) / L
        a0, a1 = (x0, y0), (x1, y1)
        b0, b1 = (x0 + ix * t, y0 + iy * t), (x1 + ix * t, y1 + iy * t)
        quad(bm, (*a1, z), (*a0, z), (*a0, z + h), (*a1, z + h), mat)          # outer face
        quad(bm, (*b0, z), (*b1, z), (*b1, z + h), (*b0, z + h), mat)          # inner face
        quad(bm, (*a0, z + h), (*b0, z + h), (*b1, z + h), (*a1, z + h), mat)  # top


def resample(pts, step):
    out = [pts[0]]
    carry = 0.0
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        d = step - carry
        while d <= L:
            t = d / L
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            d += step
        carry = L - (d - step)
    return out


def vault_run(bm, pts, hw, rise, z, mg=RG, mr=RK, mc=RF, step=3.0, nseg=6):
    """A glazed barrel-vault skylight along a polyline: curbs, glass arc, ribs every `step` metres."""
    pts = resample(pts, step)
    if len(pts) < 3:
        return 0.0
    tang = []
    for i in range(len(pts)):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
        tang.append(((b[0] - a[0]) / L, (b[1] - a[1]) / L))

    def P_(i, t, ds=0.0, lift=0.0):
        x, y = pts[i]
        tx, ty = tang[i]
        nx, ny = -ty, tx
        zz = z + 0.72 + rise * math.cos(t * math.pi / 2) + lift
        return (x + nx * hw * t + tx * ds, y + ny * hw * t + ty * ds, zz)

    for i in range(len(pts) - 1):
        for k in range(nseg):
            t0, t1 = -1 + 2.0 * k / nseg, -1 + 2.0 * (k + 1) / nseg
            quad(bm, P_(i, t0), P_(i + 1, t0), P_(i + 1, t1), P_(i, t1), mg)
        for t in (-1.0, 1.0):                                                       # the curbs, 0.7 m high, 0.5 m wide
            for s in (0.0, 0.5):
                tt = t * (1 + 0.06 * s)
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        for sgn in (-1, 1):
            nx0, ny0 = -tang[i][1] * sgn, tang[i][0] * sgn
            nx1, ny1 = -tang[i + 1][1] * sgn, tang[i + 1][0] * sgn
            o0 = hw + 0.55
            quad(bm, (x0 + nx0 * hw, y0 + ny0 * hw, z), (x1 + nx1 * hw, y1 + ny1 * hw, z), (x1 + nx1 * hw, y1 + ny1 * hw, z + 0.7), (x0 + nx0 * hw, y0 + ny0 * hw, z + 0.7), mc)
            quad(bm, (x0 + nx0 * hw, y0 + ny0 * hw, z + 0.7), (x1 + nx1 * hw, y1 + ny1 * hw, z + 0.7), (x1 + nx1 * o0, y1 + ny1 * o0, z + 0.7), (x0 + nx0 * o0, y0 + ny0 * o0, z + 0.7), mc)
            quad(bm, (x0 + nx0 * o0, y0 + ny0 * o0, z + 0.7), (x1 + nx1 * o0, y1 + ny1 * o0, z + 0.7), (x1 + nx1 * o0, y1 + ny1 * o0, z), (x0 + nx0 * o0, y0 + ny0 * o0, z), mc)
    for i in range(1, len(pts) - 1):                                               # ribs
        for k in range(nseg):
            t0, t1 = -1 + 2.0 * k / nseg, -1 + 2.0 * (k + 1) / nseg
            quad(bm, P_(i, t0, -0.15, 0.1), P_(i, t0, 0.15, 0.1), P_(i, t1, 0.15, 0.1), P_(i, t1, -0.15, 0.1), mr)
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def dome_roof(bm, x, y, z, r, mats_=None):
    """A round atrium roof as in cc_234: a white parapet ring, a low white dome, a glazed ring and an oculus."""
    seg = 40
    lathe_at(bm, x, y, z, [(r + 1.6, 0.0), (r + 1.6, 1.3), (r + 0.9, 1.3), (r + 0.9, 0.9)], seg, RF)            # drum curb
    prof = [(r + 0.9, 0.9), (r * 0.80, 1.55), (r * 0.62, 2.1), (r * 0.40, 2.5), (r * 0.22, 2.7)]
    lathe_at(bm, x, y, z, prof, seg, RX)
    lathe_at(bm, x, y, z, [(r * 0.70, 1.9), (r * 0.62, 2.1)], seg, RG)                                          # glazed ring
    lathe_at(bm, x, y, z, [(r * 0.22, 2.7), (r * 0.16, 2.78), (r * 0.0 + 0.01, 2.78)], seg, RG, cap_top=True)   # oculus


def pca(P):
    cx, cy = centre(P)
    sxx = sum((x - cx) ** 2 for x, y in P)
    syy = sum((y - cy) ** 2 for x, y in P)
    sxy = sum((x - cx) * (y - cy) for x, y in P)
    ang = 0.5 * math.atan2(2 * sxy, sxx - syy)
    ux, uy = math.cos(ang), math.sin(ang)
    us = [(x - cx) * ux + (y - cy) * uy for x, y in P]
    vs = [-(x - cx) * uy + (y - cy) * ux for x, y in P]
    return (cx, cy), ang, (min(us), max(us)), (min(vs), max(vs))


def named(name, part=None, h=None):
    """(outline, height) of the first mapped building whose name matches (counter-clockwise)."""
    for b in osm()["buildings"]:
        n = (b.get("name_en") or "") + "|" + (b.get("name") or "")
        if name.lower() in n.lower() and (part is None or bool(b.get("part")) == part) and (h is None or abs(float(b.get("h") or 0) - h) < 1.5):
            p = [(float(x), float(y)) for x, y in b["p"]]
            return (p if pf.signed_area(p) > 0 else p[::-1]), float(b.get("h") or 0)
    return None, 0.0


def part_at(x, y, h):
    best = None
    for b in osm()["buildings"]:
        if b.get("part") and abs(float(b.get("h") or 0) - h) < 0.6:
            p = [(float(a), float(c)) for a, c in b["p"]]
            cx, cy = centre(p)
            d = math.hypot(cx - x, cy - y)
            if d < 8 and (best is None or d < best[0]):
                best = (d, p if pf.signed_area(p) > 0 else p[::-1])
    return best[1] if best else None


# ---------------------------------------------------------------- The Dubai Mall roof
def mall_roof(mp):
    """The mall as a roofscape instead of one slab (cc_234): light membrane over several levels, glazed vault ribbons over the
    main concourses (the map's indoor corridors), white domes on the round atria, a glazed pyramid with a gilt cupola, a five-bay
    vault over the north end, raised plant blocks, hundreds of HVAC units, a parapet, and the multi-storey car park's top deck
    with bay lines. The mapped block is dropped in place.json; the walls are rebuilt here."""
    P = mapped("The Dubai Mall", raw=True)
    if not P:
        return
    if pf.signed_area(P) < 0:
        P = P[::-1]
    rnd = random.Random(11)
    ZR = 20.0
    mats = roof_mats("mall")
    bm = bmesh.new()
    prism(bm, P, 0.0, ZR, RT, RM)                                              # walls and base membrane
    strip_walls(bm, P, 0.4, 4.6, 0.08, RO)                                      # dark shop glazing at the base
    strip_walls(bm, P, ZR - 1.5, ZR - 0.2, 0.08, RF)                            # cornice band
    parapet_ring(bm, P, ZR, 0.9, 0.35, RF)
    # --- the dominant grid direction (edge lengths, mod 90 deg)
    hist = {}
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L > 5:
            k = int(round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 90 / 5))
            hist[k] = hist.get(k, 0) + L
    TH = math.radians(max(hist, key=hist.get) * 5)
    # --- the car park (Cinema Parking building, k=parking) takes the south-east lobe
    cp = None
    for b in osm()["buildings"]:
        if (b.get("name_en") or "").startswith("Cinema Parking"):
            q = [(float(x), float(y)) for x, y in b["p"]][:4]
            cp = q if pf.signed_area(q) > 0 else q[::-1]
    # --- round atria
    circles = [(259.0, 23.0, 27.0), (336.0, 47.0, 15.0), (352.0, -133.0, 18.0), (378.0, -91.0, 16.0), (520.0, 143.0, 19.0), (613.0, 88.0, 16.0), (511.0, -32.0, 21.0)]
    for cx, cy, r in circles:
        dome_roof(bm, cx, cy, ZR + 0.04, r)
    # --- vault ribbons over the main concourses
    chosen, total = [], 0.0
    vx, vy = 420.0, 205.0
    bay_ang = math.radians(-8.0)

    def in_bays(x, y, pad=4.0):
        u = (x - vx) * math.cos(bay_ang) + (y - vy) * math.sin(bay_ang)
        v = -(x - vx) * math.sin(bay_ang) + (y - vy) * math.cos(bay_ang)
        return abs(u) < 68.0 + pad and abs(v) < 20.0 + pad
    cors = []
    for r in osm()["roads"]:
        p = [(float(x), float(y)) for x, y in r["p"]]
        if r["k"] == "corridor" and len(p) > 3 and math.hypot(p[0][0] - p[-1][0], p[0][1] - p[-1][1]) > 20:
            L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(p, p[1:]))
            if L >= 90 and sum(inpoly(x, y, P) for x, y in p) >= len(p) * 0.9:
                cors.append((L, p))
    cors.sort(key=lambda t: -t[0])
    park_zone = lambda x, y: cp is not None and inpoly(x, y, cp)

    def near_dome(x, y, pad=3.0):
        return any(math.hypot(x - cx, y - cy) < r + 2.0 + pad for cx, cy, r in circles)

    for L, p in cors:
        s = resample(p, 6.0)
        if any(line_dist(x, y, q) < 11.0 for x, y in s for q in chosen):                  # ribbons never cross or touch
            continue
        run = []
        runs = []
        for x, y in s:                                                          # keep the stretch inside the mall, clear of domes and the car park
            if fits_in(P, x, y, 9.0) and not near_dome(x, y) and not park_zone(x, y) and not in_bays(x, y, 8.0):
                run.append((x, y))
            else:
                if len(run) > 4:
                    runs.append(run)
                run = []
        if len(run) > 4:
            runs.append(run)
        for rr in runs:
            chosen.append(rr)
            total += vault_run(bm, rr, 4.4, 2.0, ZR + 0.04)
        if len(chosen) >= 14:
            break
    # --- the glazed pyramid with a gilt cupola (cc_234: central core, square pit)
    pyr = (452.0, 28.0)
    bad = any(line_dist(pyr[0], pyr[1], q) < 16 for q in chosen) or near_dome(*pyr, pad=8)
    if not bad:
        lathe_at(bm, pyr[0], pyr[1], ZR + 0.04, [(17.0, 0.0), (17.0, 0.9), (15.0, 0.9)], 4, RF)
        lathe_at(bm, pyr[0], pyr[1], ZR + 0.04, [(15.0, 0.9), (1.2, 9.5)], 4, RG)
        lathe_at(bm, pyr[0], pyr[1], ZR + 0.04, [(2.6, 8.55), (2.9, 10.4), (2.2, 11.8), (0.8, 12.6), (0.05, 12.8)], 14, RD)
        for k in range(4):                                                      # ridge ribs
            a = math.radians(90 * k)                                                  # the lathe's four corners are the ridges
            pf.beam(bm, (pyr[0] + 15 * math.cos(a), pyr[1] + 15 * math.sin(a), ZR + 0.94), (pyr[0] + 1.2 * math.cos(a), pyr[1] + 1.2 * math.sin(a), ZR + 9.54), 0.3, mat=RK)
    # --- five-bay barrel vault over the north end (cc_234), long axis along the north wall
    ang = bay_ang
    ux, uy = math.cos(ang), math.sin(ang)
    for k in range(5):
        c0 = (vx + ux * (k - 2) * 27.0, vy + uy * (k - 2) * 27.0)
        a_ = (c0[0] - uy * 18.0, c0[1] + ux * 18.0)
        b_ = (c0[0] + uy * 18.0, c0[1] - ux * 18.0)
        if all(fits_in(P, x, y, 5.0) for x, y in (a_, b_, c0)):
            vault_run(bm, [a_, b_], 12.5, 7.5, ZR + 0.04, mg=RX, mr=RK, mc=RF, step=2.4, nseg=8)
    # --- raised plant blocks (second roof level)
    blocks = []
    for _ in range(400):
        if len(blocks) >= 9:
            break
        w, d, h = rnd.uniform(26, 58), rnd.uniform(18, 38), rnd.uniform(5.5, 9.0)
        x, y = rnd.uniform(60, 700), rnd.uniform(-250, 230)
        cs = [(x + math.cos(TH) * sx * w / 2 - math.sin(TH) * sy * d / 2, y + math.sin(TH) * sx * w / 2 + math.cos(TH) * sy * d / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if not all(fits_in(P, cx_, cy_, 16.0) for cx_, cy_ in cs) or park_zone(x, y) or near_dome(x, y, pad=max(w, d) / 2 + 4):
            continue
        if any(line_dist(x, y, q) < max(w, d) / 2 + 8 for q in chosen) or any(math.hypot(x - bx, y - by) < 60 for bx, by, _, _, _ in blocks):
            continue
        if math.hypot(x - pyr[0], y - pyr[1]) < max(w, d) / 2 + 22 or in_bays(x, y, max(w, d) / 2 + 8):
            continue
        blocks.append((x, y, w, d, h))
        prism(bm, cs, ZR + 0.05, ZR + h, RT, RM)
        parapet_ring(bm, cs, ZR + h, 0.8, 0.3, RF)
        for k in range(rnd.randint(3, 6)):
            uu, vv = rnd.uniform(-0.3, 0.3) * w, rnd.uniform(-0.3, 0.3) * d
            bx, by = x + math.cos(TH) * uu - math.sin(TH) * vv, y + math.sin(TH) * uu + math.cos(TH) * vv
            pf.cube(bm, (bx, by, ZR + h + 1.0), (rnd.uniform(2, 5), rnd.uniform(2, 4), 2.0), rotz=TH, mat=RP)
    blocks = [(b[0], b[1], b[2], b[3], b[4]) for b in blocks]
    # --- plant yards: screened compounds on the roof grid with rows of light-grey units and walkways, plus a few loose units
    cnt = 0
    yards = []

    def clear_of(x, y, rad):
        if not fits_in(P, x, y, rad * 0.5 + 4.0) or park_zone(x, y) or near_dome(x, y, pad=rad):
            return False
        if any(line_dist(x, y, q) < rad + 6.0 for q in chosen) or math.hypot(x - pyr[0], y - pyr[1]) < rad + 14:
            return False
        if in_bays(x, y, rad + 6.0):
            return False
        if any(math.hypot(x - bx, y - by) < max(w_, d_) / 2 + rad * 0.5 + 3 for bx, by, w_, d_, h_ in blocks):
            return False
        return not any(math.hypot(x - yx, y - yy) < rad + yr_ + 1.0 for yx, yy, yr_ in yards)      # each yard's own radius (this used the last yard's, so loose units could land in a yard)

    cu, su = math.cos(TH), math.sin(TH)
    for _ in range(3000):
        if len(yards) >= 17:
            break
        yw, yd = rnd.choice((24, 30, 36, 44)), rnd.choice((12, 16, 20))
        x, y = rnd.uniform(60, 820), rnd.uniform(-300, 260)
        rad = math.hypot(yw, yd) / 2
        corners = [(x + cu * sx * yw / 2 - su * sy * yd / 2, y + su * sx * yw / 2 + cu * sy * yd / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if not all(fits_in(P, qx, qy, 5.0) and not park_zone(qx, qy) and not near_dome(qx, qy, 6.0) for qx, qy in corners):
            continue
        yr = rad
        if not clear_of(x, y, rad):
            continue
        yards.append((x, y, rad))
        pf.cube(bm, (x, y, ZR + 0.16), (yw, yd, 0.24), rotz=TH, mat=RF)                 # the pale slab of the yard
        for (sx, sy, ln, th_) in ((0, -1, yw, 0.3), (0, 1, yw, 0.3), (-1, 0, 0.3, yd), (1, 0, 0.3, yd)):      # louvred screen walls, 2.6 m
            px, py = x + cu * sx * yw / 2 - su * sy * yd / 2, y + su * sx * yw / 2 + cu * sy * yd / 2
            if sx == 1 and sy == 0 and rnd.random() < 0.5:                                  # a gap for the gate
                continue
            pf.cube(bm, (px, py, ZR + 1.34), (ln, th_, 2.6), rotz=TH, mat=RF)
        nrow = 2 if yd < 18 else 3
        pitch = 5.6
        nu = int((yw - 4.0) // pitch)
        for r in range(nrow):
            v = -yd / 2 + 2.6 + r * (yd - 5.2) / max(1, nrow - 1) if nrow > 1 else 0.0
            for j in range(nu):
                u = -yw / 2 + 3.4 + j * pitch
                px, py = x + cu * u - su * v, y + su * u + cu * v
                kind = (r + j) % 3
                if kind == 0:                                                                # an air-handling unit
                    pf.cube(bm, (px, py, ZR + 1.5), (4.6, 2.3, 2.6), rotz=TH, mat=RP)
                    pf.cube(bm, (px, py, ZR + 2.9), (4.2, 1.9, 0.2), rotz=TH, mat=RF)
                elif kind == 1:                                                              # a chiller with two fans
                    pf.cube(bm, (px, py, ZR + 1.0), (4.8, 2.4, 1.8), rotz=TH, mat=RP)
                    for fu in (-1.2, 1.2):
                        post(bm, px + cu * fu, py + su * fu, ZR + 1.9, ZR + 2.05, 1.0, RT, seg=10)
                else:                                                                        # a duct riser and pump set
                    pf.cube(bm, (px, py, ZR + 0.7), (3.4, 1.8, 1.2), rotz=TH, mat=RP)
                    pf.cube(bm, (px, py, ZR + 1.8), (0.9, 0.9, 1.6), rotz=TH, mat=RK)
                cnt += 1
        pf.cube(bm, (x, y, ZR + 0.28), (yw - 3.0, 1.2, 0.08), rotz=TH, mat=RM)             # the walkway down the middle
    for _ in range(900):
        if cnt >= 340:
            break
        x, y = rnd.uniform(45, 845), rnd.uniform(-320, 275)
        if not clear_of(x, y, 4.0):
            continue
        yards.append((x, y, 2.6))                                                    # loose units keep apart from each other too
        pf.cube(bm, (x, y, ZR + 0.75), (rnd.choice((2.2, 3.0)), rnd.choice((1.6, 2.2)), 1.4), rotz=TH, mat=RP)     # lift-motor rooms and exhaust units, few
        cnt += 1
    # --- the car park deck (multi-storey, top deck open, bays marked)
    nb_ = 0
    if cp:
        dq = inset(cp, [3.0] * len(cp))
        ax, ay = cp[1][0] - cp[0][0], cp[1][1] - cp[0][1]
        fill_pts = [(x, y, ZR + 0.08) for x, y in dq]
        quad(bm, fill_pts[0], fill_pts[1], fill_pts[2], fill_pts[3], RP)
        parapet_ring(bm, cp, ZR + 0.0, 1.1, 0.3, RF)
        deckdir = math.atan2(cp[2][1] - cp[1][1], cp[2][0] - cp[1][0])
        nb_ = deck_bays(bm, dq, deckdir, ZR + 0.14, RF)
        for k in range(5):                                                      # stair and lift cores
            t = (k + 0.5) / 5
            x = dq[0][0] + (dq[1][0] - dq[0][0]) * t * 0.0 + (dq[3][0] - dq[0][0]) * 0.02
        for t in (0.15, 0.5, 0.85):
            x = dq[0][0] * (1 - t) + dq[1][0] * t + (dq[3][0] - dq[0][0]) * 0.0
            y = dq[0][1] * (1 - t) + dq[1][1] * t
            pf.cube(bm, (x + (centre(dq)[0] - x) * 0.04, y + (centre(dq)[1] - y) * 0.04, ZR + 1.6), (6, 6, 3.0), rotz=deckdir, mat=RP)
    mesh_obj("nb_mall_roof", bm, mats, smooth=False)
    pf.log("neighbours: Dubai Mall roof: %d vault ribbons (%.0f m), %d domes, %d raised blocks, %d plant groups, %d deck bays" % (len(chosen), total, len(circles), len(blocks), cnt, nb_))


def zaabeel_garage():
    """Dubai Mall Zaabeel Parking Garage: five open decks (slab edges and dark openings), roof deck with bays, cores."""
    P, _h = named("Zaabeel Parking")
    if not P:
        return
    mats = roof_mats("garage")
    bm = bmesh.new()
    H = 18.0
    prism(bm, P, 0.0, H, RO, RM)
    z = 3.6
    while z < H + 0.1:
        strip_walls(bm, P, z - 0.9, z, 0.08, RF)                                # slab edges and rails at each deck
        z += 3.6
    prism(bm, inset(P, [0.0] * len(P)), H + 0.05, H + 0.4, RP, RP)
    parapet_ring(bm, P, H + 0.4, 1.1, 0.3, RF)
    (cx, cy), ang, _, _ = pca(P)
    inner = inset(P, [2.2] * len(P))
    n = deck_bays(bm, inner, ang, H + 0.46, RF)
    for t in (-0.3, 0.0, 0.3):
        ux, uy = math.cos(ang), math.sin(ang)
        x, y = cx + ux * 90 * t * 2, cy + uy * 90 * t * 2
        if fits_in(P, x, y, 6.0):
            pf.cube(bm, (x, y, H + 2.0), (6, 6, 3.2), rotz=ang, mat=RP)
    mesh_obj("nb_zaabeel_garage", bm, mats, smooth=False)
    pf.log("neighbours: Zaabeel garage, %d bays" % n)


# ---------------------------------------------------------------- tower crowns
def roof_furniture(bm, P, z, rnd, mats, bmu=True, rail=True, plant=True):
    """Parapet, a central plant room with louvres and a cradle boom (building maintenance unit)."""
    if rail:
        parapet_ring(bm, P, z, 1.2, 0.25, RF)
    (cx, cy), ang, (u0, u1), (v0, v1) = pca(P)
    ux, uy = math.cos(ang), math.sin(ang)
    vx, vy = -uy, ux
    if plant:
        w, d = (u1 - u0) * 0.38, (v1 - v0) * 0.38
        pf.cube(bm, (cx, cy, z + 2.6), (w, d, 5.2), rotz=ang, mat=RT)
        pf.cube(bm, (cx, cy, z + 5.35), (w * 0.9, d * 0.9, 0.3), rotz=ang, mat=RF)
        for k in (-1, 1):
            pf.cube(bm, (cx + ux * k * w * 0.52, cy + uy * k * w * 0.52, z + 1.0), (w * 0.2, d * 0.7, 2.0), rotz=ang, mat=RP)
    if bmu:
        bx, by = cx - ux * (u1 - u0) * 0.28, cy - uy * (u1 - u0) * 0.28
        ex, ey = bx + vx * (v1 - v0) * 0.38, by + vy * (v1 - v0) * 0.38
        bmu = fits_in(P, bx, by, 2.0) and fits_in(P, ex, ey, 2.5)       # the boom and its cradle must stand on the roof
    if bmu:
        post(bm, bx, by, z, z + 3.0, 0.5, RS, seg=8)
        hx, hy = bx + vx * (v1 - v0) * 0.35, by + vy * (v1 - v0) * 0.35
        pf.beam(bm, (bx, by, z + 3.0), (hx, hy, z + 3.0), 0.35, mat=RS)
        pf.cube(bm, (hx, hy, z + 0.85), (2.6, 1.0, 1.7), rotz=ang, mat=RP)             # the cradle stands on the roof under the boom's end
        pf.beam(bm, (hx, hy, z + 1.7), (hx, hy, z + 3.0), 0.3, mat=RS)                  # its hanger


def pool_deck(bm, cx, cy, z, ang, L, W, mat_pool, mat_deck, margin=1.6):
    ux, uy = math.cos(ang), math.sin(ang)
    vx, vy = -uy, ux
    C = lambda a, b: (cx + ux * a + vx * b, cy + uy * a + vy * b)
    q = lambda a0, a1, b0, b1, zz, m: quad(bm, (*C(a0, b0), zz), (*C(a1, b0), zz), (*C(a1, b1), zz), (*C(a0, b1), zz), m)
    q(-L / 2 - margin, L / 2 + margin, -W / 2 - margin, W / 2 + margin, z + 0.10, mat_deck)
    q(-L / 2, L / 2, -W / 2, W / 2, z + 0.16, mat_pool)


def crowns():
    """Named tower tops. The mapped part is kept (it is the shaft and roof); crowns and roof furniture stand on it."""
    rnd = random.Random(5)
    mats = roof_mats("top")
    mpool = simple_mat("nb_top_blue_basin", (0.02, 0.36, 0.50), 0.05)
    deck = simple_mat("nb_top_sun_deck", (0.62, 0.55, 0.44), 0.8)
    rail = simple_mat("nb_top_rail_glass", (0.35, 0.50, 0.55), 0.05)
    allm = mats + [mpool, deck, rail]
    MP, MD, MR = 10, 11, 12
    bm = bmesh.new()
    # ---- Address Sky View (Emaar 2018): Tower 1 264 m (slanted top, the 8 stacked parts), Tower 2 236 m, bridge 85 x 30 m at level 51
    br = part_at(-355, 466, 220.0)
    if br:
        (cx, cy), ang, (u0, u1), (v0, v1) = pca(br)
        ux, uy = math.cos(ang), math.sin(ang)
        vx, vy = -uy, ux
        zb = 220.0
        blockers = []                                            # the neighbouring parts that rise above the deck: the towers the bridge is fixed to
        for bb in osm()["buildings"]:
            if bb.get("part") and float(bb.get("h") or 0) > 221.5 and (bb.get("minh") or 0) < 219.0:
                pp_ = [(float(x), float(y)) for x, y in bb["p"]]
                if math.hypot(centre(pp_)[0] - cx, centre(pp_)[1] - cy) < 80.0:
                    blockers.append(pp_)
        free = lambda x, y, m=2.0: fits_in(br, x, y, m) and not any(fits_in(q, x, y, -m) or inpoly(x, y, q) for q in blockers)
        parapet_ring(bm, br, zb, 1.2, 0.2, MR)
        # the 70 m roof pool on the Burj side of the deck (the longest stretch of deck not under a tower), a sun deck round it, loungers
        sgn = 1.0 if (vx * (-cx) + vy * (-cy)) > 0 else -1.0
        best, run = (0.0, 0.0), None
        a_ = u0
        while a_ <= u1:
            ok = free(cx + ux * a_ + vx * sgn * 3.0, cy + uy * a_ + vy * sgn * 3.0, 4.0)
            if ok and run is None:
                run = a_
            if (not ok or a_ + 1.0 > u1) and run is not None:
                if a_ - run > best[1] - best[0]:
                    best = (run, a_)
                run = None
            a_ += 1.0
        L_ = min(70.0, best[1] - best[0] - 4.0)
        if L_ > 8.0:
            am = (best[0] + best[1]) / 2
            pool_deck(bm, cx + ux * am + vx * sgn * 3.0, cy + uy * am + vy * sgn * 3.0, zb, ang, L_, 5.0, MP, MD)
            for k in range(int(L_ / 4.5)):
                a = am - L_ / 2 + 2.0 + k * 4.5
                for b_ in (-1.0, 1.0):
                    lx, ly = cx + ux * a + vx * (sgn * 3.0 + b_ * 5.0), cy + uy * a + vy * (sgn * 3.0 + b_ * 5.0)
                    if free(lx, ly, 2.0):
                        pf.cube(bm, (lx, ly, zb + 0.25), (0.8, 2.0, 0.4), rotz=ang, mat=RF)
        # the lattice 'wing': arched steel ribs over the northern end of the bridge (cc_241, 2021)
        prev = None
        for k in range(10):
            a = u0 * 0.9 + (u1 - u0) * 0.9 * k / 9.0 * 0.62
            pts = [(cx + ux * a + vx * (v1 - v0) * 0.5 * t_, cy + uy * a + vy * (v1 - v0) * 0.5 * t_, zb + 6.0 * (1 - t_ * t_)) for t_ in [-1 + 2 * j / 8.0 for j in range(9)]]
            if not all(free(p_[0], p_[1], 0.5) for p_ in pts):
                prev = None
                continue
            for p0, p1 in zip(pts, pts[1:]):
                pf.beam(bm, p0, p1, 0.35, mat=RS)
            if prev:
                for j in (0, 4, 8):
                    pf.beam(bm, prev[j], pts[j], 0.25, mat=RS)
            prev = pts
        px_, py_ = cx + ux * (u1 - u0) * 0.30, cy + uy * (u1 - u0) * 0.30
        if free(px_, py_, 6.0):
            pf.cube(bm, (px_, py_, zb + 2.0), (8, 6, 4.0), rotz=ang, mat=RT)
    t1 = part_at(-399, 437, 264.0)
    if t1:
        roof_furniture(bm, t1, 264.0, rnd, mats, plant=False, bmu=False)       # its roof steps down 5 m at a time: no room stands across the steps
        c1 = centre(t1)
        pf.beam(bm, (c1[0], c1[1], 264.0), (c1[0], c1[1], 281.0), 0.5, mat=RS)                          # the aviation mast on the high corner
    t2 = part_at(-315, 501, 236.0)
    if t2:
        roof_furniture(bm, t2, 236.0, rnd, mats)
    p324 = part_at(-284, 520, 220.0)
    if p324:
        parapet_ring(bm, p324, 220.0, 1.2, 0.2, MR)                                                      # Tower 2's terrace
        pc_ = centre(p324)
        if fits_in(p324, pc_[0], pc_[1], 6.0):
            pool_deck(bm, *pc_, 220.0, pca(p324)[1], 8.0, 4.0, MP, MD)
    kp0, _k = named("Kempinski", part=True)
    ip0, _i = named("Il Primo", part=True)
    for nm_, pp, zt, col in (("kempinski", kp0, 276.0, (0.20, 0.24, 0.27)), ("ilprimo", ip0, 336.0, (0.06, 0.11, 0.17))):
        if pp:                                                          # the shafts (the mapped parts are dropped: they ran to the tip height)
            b2 = bmesh.new()
            prism(b2, pp, 20.05 if nm_ == 'kempinski' else 0.0, zt, 0, 1)      # Kempinski's 20 m podium is a mapped building of its own
            gm = look.mat_glass("nb_%s_glass" % nm_, col, mullion=3.4)
            mesh_obj("nb_%s_shaft" % nm_, b2, [gm, simple_mat("nb_%s_roof" % nm_, (0.40, 0.40, 0.40), 0.8)], smooth=False)
    # ---- Kempinski The Boulevard (370 m): shaft to the top floor 275 m (place.json), steel crown, two spires
    kp, kh = named("Kempinski", part=True)
    if kp:
        z0 = 276.0
        roof_furniture(bm, kp, z0, rnd, mats, plant=False)
        (cx, cy), ang, (u0, u1), (v0, v1) = pca(kp)
        ux, uy = math.cos(ang), math.sin(ang)
        vx, vy = -uy, ux
        for lev, (z1, z2, k_) in enumerate(((z0 + 0.12, z0 + 28.0, 0.80), (z0 + 28.12, z0 + 52.0, 0.62), (z0 + 52.12, z0 + 66.0, 0.42))):
            ring = scaled(kp, k_, (cx, cy))
            prism(bm, ring, z1, z2, MR, RF)
            if lev < 2:
                strip_walls(bm, ring, z1 + 3.0, z2 - 3.0, 0.08, RG)
        for sx in (-1, 1):                                                                              # two matching spires along the long axis
            x, y = cx + ux * sx * (u1 - u0) * 0.20, cy + uy * sx * (u1 - u0) * 0.20
            lathe_at(bm, x, y, 0.0, [(1.6, z0 + 66.12), (1.1, z0 + 78.0), (0.6, z0 + 88.0), (0.18, 370.0)], 10, RS)
        lathe_at(bm, cx, cy, 0.0, [(2.2, z0 + 66.12), (1.2, z0 + 70.0), (0.5, z0 + 80.0)], 10, RS)
    # ---- Il Primo (356 m): the mapped shaft stops at the crown's base (place.json); steel crown frame to 356
    ip, ih = named("Il Primo", part=True)
    if ip:
        z0 = 336.0
        roof_furniture(bm, ip, z0, rnd, mats, plant=False)
        (cx, cy), ang, (u0, u1), (v0, v1) = pca(ip)
        ring = scaled(ip, 0.86, (cx, cy))
        prism(bm, ring, z0 + 0.05, z0 + 8.0, MR, RF)
        top = scaled(ip, 0.55, (cx, cy))
        for p0, p1 in zip(ring, top):
            pf.beam(bm, (*p0, z0 + 8.0), (*p1, z0 + 19.0), 0.3, mat=RS)
        prism(bm, top, z0 + 19.0, z0 + 19.5, RS, RS)
        lathe_at(bm, cx, cy, 0.0, [(0.7, z0 + 19.5), (0.25, 356.0)], 8, RS)
    # ---- Fountain Views 1 to 3: stepped roofs with penthouse terraces (Dewan Architects)
    for nm in ("Fountain Views 1", "Fountain Views 2", "Fountain Views 3"):
        fp, fh = named(nm, part=True)
        if not fp or len(fp) < 4:
            continue
        roof_furniture(bm, fp, fh, rnd, mats)
        (cx, cy), ang, (u0, u1), (v0, v1) = pca(fp)
        ux, uy = math.cos(ang), math.sin(ang)
        pool_deck(bm, cx + ux * (u1 - u0) * 0.30, cy + uy * (u1 - u0) * 0.30, fh, ang, (u1 - u0) * 0.22, (v1 - v0) * 0.20, MP, MD, margin=1.2)
    # ---- the other named tops: parapet, plant room, BMU
    for nm, part in (("Address Residences Dubai Opera Tower 1", None), ("Address Residences Dubai Opera Tower 2", None), ("Opera Grand", None),
                     ("Grande Signature", None), ("Burj Vista Tower 1", None)):
        p, h = named(nm, part=part)
        if p and h > 100:
            roof_furniture(bm, p, h, rnd, mats)
    ap, ah = named("The Address - Dubai Mall", part=False)
    if ap:
        # Address Dubai Mall hotel (2009), 192 m: roof plant and a BMU; no crown is modelled (none seen in cc_234, 2013)
        roof_furniture(bm, ap, ah, rnd, mats)
    mesh_obj("nb_tower_tops", bm, allm, smooth=False)
    pf.log("neighbours: tower crowns and roof furniture")




def build(mp):
    import bpy
    before = set(bpy.data.objects)
    sk = souk()
    bridge = souk_bridge(sk)
    address_downtown()
    opera()
    line = mall_front(mp)
    mall_roof(mp)
    zaabeel_garage()
    crowns()
    promenade(mp, sk, bridge, line)
    abras(mp, sk)
    tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o not in before and o.type == "MESH" for p in o.data.polygons)
    pf.log("neighbours: %d triangles in all" % tris)
