"""The named neighbours of the Oriental Pearl Tower, built by hand on their mapped outlines (OpenStreetMap).

Pudong, the three supertalls of Lujiazui and Two IFC; on the far bank the Bund.  Each stands where the map puts it; the
mapped stand-ins carry "drop": true in place.json "neighbours".  Capture dates matter (the Shanghai Tower was finished in
2015 and the area has been re-clad and re-lit since), so every part names the photo and year it is taken from:

    Shanghai Tower    cc_33 (2025-11-26, all three towers from the west, the best look), cc_45 (2025-11-26),
                      cc_30 (2022-10), cc_38 / cc_42 / cc_46 (2019-11); older cc_44 / cc_48 (2015) only for the podium
    SWFC              cc_33 (2025-11-26) for the aperture, the sliced corner and the sloped top edge
    Jin Mao Tower     cc_33 (2025-11-26) for the tiers, the vertical face ribs and the spire
    Two IFC           mapped 259.9 m outline; crown from published facts (no dated close photo)
    Bund              Fairmont Peace Hotel, Shanghai Customs House, HSBC (Pudong Development Bank): published
                      facts, the mapped outlines; photos fetched under refs/cc_* (see refs/_sources.json for dates)

Published facts used: Shanghai Tower 632 m, 128 floors, 120 degree twist over nine zones, a V strake up one side, open
crown (Gensler; wikipedia, ICE).  SWFC 492 m, 101 floors, KPF, a square plan sliced by two arcs, trapezoid aperture 51 m
wide at the top (Wikipedia, Architectural Record).  Jin Mao 420.5 m, 88 floors, SOM 1999, 13 pagoda tiers, each stepping
in by 1/8 of the base, a steel spire.  Fairmont Peace Hotel 1929, 77 m, green copper pyramid roof.  Customs House 1927,
clock tower.  HSBC 1923, central dome.

Measured from the map: the Shanghai Tower's nine stacked mapped parts give the centre (572, -700) and the equal-area
radius at each level (41 m at the base to 24 m below the crown) and the direction of the twist (clockwise going up,
75 degrees at z 225, about 0 at 576).  The SWFC parts give a 59 m square whose diagonals run along 49.3 degrees (NE-SW)
and NW-SE.  The two sliced corners are the NW and SE ones (the map's two "skillion 430 m, roof height 250" parts).

Everything that has to read at eye level is geometry (fins, struts, steps), and every curtain wall gives its floor and
mullion grid to the web page with pf.viewer_facade.  Material names avoid "water", "lake", "pool", "sea", "grass" and
"island": the viewer keys its water and grass shaders on those words.
"""
import bmesh, json, math, os
from mathutils import Vector, Matrix
import pf_core as pf
import pf_look as look
from pf_core import nd, M, VM, mix, sep, new_mat, principled, simple_mat, add_emission, mesh_obj, lathe

NIGHT = pf.tod() == "night"
OSM = None
MAP = None


def osm():
    global OSM
    if OSM is None:
        OSM = json.load(open(os.path.join(pf.PROJECT, "map", "osm.json")))
    return OSM


def blds():
    global MAP
    if MAP is None:
        MAP = osm()["buildings"]
    return MAP


def ccw(p):
    p = [(float(x), float(y)) for x, y in p]
    return p if pf.signed_area(p) > 0 else p[::-1]


def mapped(name, part=None):
    """The outline the map gives for a named building (counter-clockwise), and its height if it has one."""
    for b in blds():
        n = (b.get("name_en") or "") + "|" + (b.get("name") or "")
        if name.lower() in n.lower() and (part is None or bool(b.get("part")) == part):
            return ccw(b["p"]), float(b.get("h") or 0.0), b
    return None, 0.0, None


def part_near(x, y, h, tol=2.0):
    for b in blds():
        if b.get("part") and abs(float(b.get("h") or 0) - h) < tol:
            c = centre(b["p"])
            if math.hypot(c[0] - x, c[1] - y) < 15.0:
                return ccw(b["p"])
    return None


def centre(pts):
    return sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)


def scaled(pts, k, c=None):
    cx, cy = c or centre(pts)
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]


def lerp(tab, z):
    if z <= tab[0][0]:
        return tab[0][1]
    for (a, va), (b, vb) in zip(tab, tab[1:]):
        if z <= b:
            return va + (vb - va) * (z - a) / (b - a)
    return tab[-1][1]


def lin(hexs):
    v = [int(hexs[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)


# ---------------------------------------------------------------- geometry helpers
def loft(bm, rings, mats=0, cap_top=None, cap_bot=None):
    """Skin between rings of equal length ((x, y, z) lists, counter-clockwise from above). Vertices that coincide (a top
    clamped to a slope) are shared and the faces that collapse are dropped. cap_top / cap_bot: a material index for a
    fan cap (own vertices, so smooth shading does not bleed over the edge)."""
    cache = {}

    def V(p, ns=0):
        k = (ns, round(p[0] * 1e3), round(p[1] * 1e3), round(p[2] * 1e3))
        v = cache.get(k)
        if v is None:
            v = cache[k] = bm.verts.new(p)
        return v

    def face(vs, m):
        out = []
        for v in vs:
            if not out or out[-1] is not v:
                out.append(v)
        if len(out) > 1 and out[0] is out[-1]:
            out.pop()
        if len(set(map(id, out))) < 3:
            return
        try:
            bm.faces.new(out).material_index = m
        except ValueError:
            pass

    n = len(rings[0])
    R = [[V(p) for p in r] for r in rings]
    for k in range(len(R) - 1):
        m = mats[k] if isinstance(mats, (list, tuple)) else mats
        for i in range(n):
            j = (i + 1) % n
            face((R[k][i], R[k][j], R[k + 1][j], R[k + 1][i]), m)

    def cap(ring, m, top):
        c = (sum(p[0] for p in ring) / n, sum(p[1] for p in ring) / n, sum(p[2] for p in ring) / n)
        cv = V(c, 1)
        ps = [V(p, 1) for p in ring]
        for i in range(n):
            j = (i + 1) % n
            face((cv, ps[i], ps[j]) if top else (cv, ps[j], ps[i]), m)
    if cap_top is not None:
        cap(rings[-1], cap_top, True)
    if cap_bot is not None:
        cap(rings[0], cap_bot, False)


def bays(bm, rings, mats=0, chunk=1, gap=0.04, ok=None):
    """loft(), but cut into separate pieces of `chunk` edges with a small gap between them: a collar round a shaft in one
    piece has its centroid inside the shaft, and the inspector (rightly) cannot tell it from a part buried in it."""
    n = len(rings[0])
    for a in range(0, n, chunk):
        idx = [(a + t) % n for t in range(chunk + 1)]
        if ok is not None and not all(ok(r[i]) for r in rings for i in idx):
            continue
        pr = []
        for r in rings:
            pts = [Vector(r[i]) for i in idx]
            for e, o in ((0, 1), (-1, -2)):
                d = pts[o] - pts[e]
                if d.length > 4 * gap:
                    pts[e] = pts[e] + d * (gap / d.length)
            pr.append(pts)
        vs = [[bm.verts.new(p) for p in pts] for pts in pr]
        for k in range(len(vs) - 1):
            m = mats[k] if isinstance(mats, (list, tuple)) else mats
            for t in range(chunk):
                try:
                    bm.faces.new((vs[k][t], vs[k][t + 1], vs[k + 1][t + 1], vs[k + 1][t])).material_index = m
                except ValueError:
                    pass


def ringz(poly, z):
    return [(x, y, z) for x, y in poly]


def prism(bm, pts, z0, z1, mat=0, cap=None, bottom=True):
    loft(bm, [ringz(pts, z0), ringz(pts, z1)], mat, cap_top=mat if cap is None else cap, cap_bot=(mat if bottom else None))


def band(bm, poly_in, poly_out, z0, z1, mat=0):
    """A closed collar round a shaft: a ring of metal from poly_in out to poly_out, z0 to z1 (inner face left open)."""
    bays(bm, [ringz(poly_in, z0), ringz(poly_out, z0), ringz(poly_out, z1), ringz(poly_in, z1)], mat, chunk=1)


def box(bm, x, y, w, d, z0, z1, rot=0.0, mat=0):
    pf.cube(bm, (x, y, (z0 + z1) / 2), (w, d, z1 - z0), rotz=rot, mat=mat)


def obb(pts):
    """Centre, axis angle (the longest edge) and extents along / across it."""
    best = max(zip(pts, pts[1:] + pts[:1]), key=lambda e: math.hypot(e[1][0] - e[0][0], e[1][1] - e[0][1]))
    a = math.atan2(best[1][1] - best[0][1], best[1][0] - best[0][0])
    ux, uy = math.cos(a), math.sin(a)
    us = [x * ux + y * uy for x, y in pts]
    vs = [-x * uy + y * ux for x, y in pts]
    cu, cv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
    return (cu * ux - cv * uy, cu * uy + cv * ux), a, max(us) - min(us), max(vs) - min(vs)


# ---------------------------------------------------------------- materials
def mat_curtain(name, pane, frame=(0.52, 0.54, 0.56), floor=4.2, panel=1.5, sill=0.14, fin=0.035, rough=0.07, metal=0.4,
                frame_metal=0.0, frame_rough=0.35, vary=0.12, ang=None, lit=0.06, lit_color=(1.0, 0.75, 0.45), emit=None):
    """A curtain wall or punched wall: panes of one tint in a floor and mullion grid (floor m, panel m, sill and fin as shares).
    ang=(cx, cy, r): panels counted along the arc round a round tower (a tangent from the normal is meaningless there)."""
    m, nt, out = new_mat(name)
    g = pf.geo(nt)
    P, N = g.outputs["Position"], g.outputs["Normal"]
    px, py, pz = sep(nt, P)
    if ang:
        a = M(nt, "ARCTAN2", M(nt, "SUBTRACT", py, ang[1]), M(nt, "SUBTRACT", px, ang[0]))
        hc = M(nt, "MULTIPLY", a, ang[2])
    else:
        tang = VM(nt, "NORMALIZE", VM(nt, "CROSS_PRODUCT", N, (0.0, 0.0, 1.0)))
        hc = VM(nt, "DOT_PRODUCT", P, tang, out=1)
    u = M(nt, "DIVIDE", hc, panel)
    w = M(nt, "DIVIDE", pz, floor)
    fu, fw = M(nt, "FRACT", u), M(nt, "FRACT", w)
    fr = M(nt, "MAXIMUM", M(nt, "MAXIMUM", M(nt, "LESS_THAN", fu, fin), M(nt, "GREATER_THAN", fu, 1.0 - fin)), M(nt, "LESS_THAN", fw, sill))
    wn = nd(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="2D")
    nt.links.new(pf.comb(nt, M(nt, "FLOOR", u), M(nt, "FLOOR", w), 0.0), wn.inputs["Vector"])
    pc = mix(nt, wn.outputs["Value"], (*[c * (1.0 - vary) for c in pane], 1), (*[min(1.0, c * (1.0 + vary * 0.6)) for c in pane], 1))
    col = mix(nt, fr, pc, (*frame, 1))
    met = M(nt, "ADD", M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, fr), metal), M(nt, "MULTIPLY", fr, frame_metal))
    rgh = M(nt, "ADD", rough, M(nt, "MULTIPLY", fr, frame_rough - rough))
    p = principled(nt, col, rgh, met, spec=0.9)
    nt.links.new(p.outputs[0], out.inputs[0])
    if NIGHT:
        w2 = nd(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="2D")
        nt.links.new(pf.comb(nt, M(nt, "ADD", M(nt, "FLOOR", u), 41.0), M(nt, "FLOOR", w), 0.0), w2.inputs["Vector"])
        rooms = M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, fr), M(nt, "GREATER_THAN", w2.outputs["Value"], 1.0 - lit * 3.0))
        add_emission(m, (*lit_color, 1), M(nt, "MULTIPLY", rooms, pf.maprange(nt, w2.outputs["Value"], 0.0, 1.0, 0.04, 0.22)))
        if emit:
            add_emission(m, (*emit[0], 1), emit[1])
    m.diffuse_color = (*pane, 1.0)
    pf.viewer_color(m, pane, rough, metal)
    pf.viewer_facade(m, floor=floor, panel=panel, sill=sill, fin=fin, spandrel=tuple(c * 0.8 for c in frame), fin_color=frame,
                     vary=vary, lit=lit, lit_color=lit_color)
    if emit and NIGHT:
        pf.viewer_emission(m, emit[0], emit[1] * 0.4)
    return m


def metal_mat(name, colour, rough=0.3, metal=0.9, glow=None, strength=1.0, viewer_glow=0.4):
    m = simple_mat(name, colour, rough, metal)
    if glow is not None:
        if NIGHT:
            add_emission(m, (*glow, 1), strength)
        pf.viewer_emission(m, glow, viewer_glow)
    return m


def beacons(pts, name="nb_avi_red"):
    """Steady red obstruction lamps (dark red lens by day, lit at dusk and night)."""
    k = {"day": 0.6, "sunset": 25.0, "night": 60.0}[pf.tod()]
    red = pf.emit_mat(name, (1.0, 0.03, 0.02), k)
    pf.viewer_emission(red, (1.0, 0.05, 0.03), 3.0)
    bm = bmesh.new()
    for x, y, z in pts:
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.55, matrix=Matrix.Translation((x, y, z)))
    for f in bm.faces:
        f.material_index = 0
    o = mesh_obj(name, bm, [red], smooth=True)
    o.visible_shadow = False


# ================================================================ Shanghai Tower
SH_C = (572.0, -700.0)
SH_H = 632.0
# equal-area radius of the nine mapped parts (m), extended to the base and the crown
SH_R = [(0, 41.5), (225, 37.4), (315, 32.9), (382, 31.4), (427, 30.1), (472, 28.3), (517, 27.1), (552, 25.6), (576, 24.1), (632, 21.0)]
SH_BANDS = [(86, 94, 0.04), (166, 174, 0.04), (246, 254, 0.04), (326, 334, 0.04), (396, 403, 0.04), (452, 459, 0.04),
            (504, 511, 0.04), (558, 573, 0.065)]       # the sky-lobby gaps between the nine zones; the last is the observation level
SH_Z0 = 20.05        # the shaft stands on the podium roof
SH_CROWN = 574.0


def sh_ztop(x, y):
    """The sloped top (the map's three skillion parts: 603 m east, 617 m south, 630 m west)."""
    return 630.0 - 0.62 * (x - 557.0) + 2.0


def sh_ring(z, ins=0.0, out=0.0, n=144, clamp=True):
    R = lerp(SH_R, z) * (1.0 - ins) + out
    th = math.radians(75.0 - 0.19 * (z - 225.0))            # clockwise going up
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        d = a - th
        r = R * (1.0 + 0.085 * math.cos(3.0 * d))
        dd = (d + math.pi) % (2 * math.pi) - math.pi
        r *= 1.0 - 0.15 * math.exp(-(dd / 0.14) ** 2)          # the vertical notch (strake) up one corner
        x, y = SH_C[0] + r * math.cos(a), SH_C[1] + r * math.sin(a)
        zz = min(z, sh_ztop(x, y)) if clamp else z
        pts.append((x, y, zz))
    return pts


def sh_fin_ok(p):
    """A crown fin only where the top is not sloping away and clear of the notch (its walls are steep and twist between rings)."""
    th = math.radians(75.0 - 0.19 * (p[2] - 225.0))
    dd = (math.atan2(p[1] - SH_C[1], p[0] - SH_C[0]) - th + math.pi) % (2 * math.pi) - math.pi
    return p[2] < sh_ztop(p[0], p[1]) - 1.5 and abs(dd) > 0.55


def shanghai_tower():
    zs = []
    z = SH_Z0
    while z < SH_CROWN:
        if not any(b0 - 1e-6 <= z <= b1 + 1e-6 for b0, b1, _ in SH_BANDS):
            zs.append((z, 0.0, 1.5))
        z += 4.2
    for b0, b1, ins in SH_BANDS:
        zs += [(b0, 0.0, 0.0), (b0, ins, 1.0), (b1, ins, 2.0), (b1, 0.0, 3.0)]
        zz = b0 + 4.2
        while zz < b1 - 1.0:
            zs.append((zz, ins, 1.5))
            zz += 4.2
    z = SH_CROWN
    while z < 600.0:
        zs.append((z, 0.0, 1.5))
        z += 2.1
    while z < 642.0:
        zs.append((z, 0.0, 1.5))
        z += 1.6
    zs.sort(key=lambda t: (t[0], t[2]))
    rings = [sh_ring(z, ins) for z, ins, _ in zs]
    mats = []
    for (za, ia, _), (zb, ib, _) in zip(zs, zs[1:]):
        mats.append(1 if (ia > 0 and ib > 0) else (2 if zb > SH_CROWN + 1.0 else 0))
    glass = mat_curtain("nb_sh_glass", (0.20, 0.27, 0.31), frame=(0.50, 0.53, 0.55), floor=4.2, panel=1.6, sill=0.12, fin=0.03,
                        metal=0.5, ang=(SH_C[0], SH_C[1], 33.0), lit=0.07, lit_color=(1.0, 0.82, 0.55))
    lobby = mat_curtain("nb_sh_lobby", (0.05, 0.08, 0.10), frame=(0.30, 0.33, 0.35), floor=4.2, panel=3.2, sill=0.1, fin=0.05,
                        metal=0.2, ang=(SH_C[0], SH_C[1], 33.0), lit=0.18, lit_color=(0.80, 0.90, 1.0),
                        emit=((0.55, 0.75, 1.0), 0.35))
    crown = mat_curtain("nb_sh_crown_glass", (0.10, 0.14, 0.17), frame=(0.55, 0.58, 0.60), floor=4.0, panel=1.4, sill=0.2, fin=0.07,
                        metal=0.45, ang=(SH_C[0], SH_C[1], 24.0), lit=0.1, lit_color=(0.85, 0.92, 1.0))
    roof = simple_mat("nb_sh_roof", (0.30, 0.31, 0.32), 0.6, 0.3)
    bm = bmesh.new()
    loft(bm, rings, mats, cap_top=3, cap_bot=3)
    mesh_obj("nb_sh_tower", bm, [glass, lobby, crown, roof], smooth=True)
    # ---- the open crown: a ring of horizontal fins up the louvred top, lit white at night
    led = metal_mat("nb_sh_led", (0.60, 0.63, 0.66), 0.3, 0.8, glow=(0.80, 0.88, 1.0), strength=2.2, viewer_glow=1.2)
    bm = bmesh.new()
    zf = 580.0
    while zf < 624.0:
        bays(bm, [sh_ring(zf, out=-0.1, clamp=False), sh_ring(zf, out=0.55, clamp=False), sh_ring(zf + 0.5, out=0.55, clamp=False),
                  sh_ring(zf + 0.5, out=-0.1, clamp=False)], 0, chunk=4, ok=sh_fin_ok)
        zf += 3.3
    mesh_obj("nb_sh_crown_fins", bm, [led], smooth=False)
    # ---- the sky-lobby trusses: diagonal struts across each gap, from the outer skin below to the outer skin above
    steel = metal_mat("nb_sh_strut", (0.50, 0.52, 0.54), 0.35, 0.9)
    bm = bmesh.new()
    for b0, b1, ins in SH_BANDS[:-1]:
        r0, r1 = sh_ring(b0), sh_ring(b1)
        for i in range(0, 144, 3):
            pf.beam(bm, r0[i], r1[(i + 4) % 144], 0.45, mat=0)
    mesh_obj("nb_sh_struts", bm, [steel], smooth=False)
    # ---- the podium: gold, perforated, on the mapped outline
    pod, _, _ = None, 0, None
    for b in blds():
        if b.get("part") and float(b.get("h") or 0) == 90.0 and math.hypot(centre(b["p"])[0] - 577, centre(b["p"])[1] + 703) < 10:
            pod = ccw(b["p"])
    if pod:
        gold = mat_curtain("nb_sh_podium", (0.30, 0.20, 0.07), frame=(0.62, 0.45, 0.16), floor=5.0, panel=1.5, sill=0.22, fin=0.07,
                           rough=0.3, metal=0.7, frame_metal=0.85, lit=0.2, lit_color=(1.0, 0.72, 0.38))
        top = simple_mat("nb_sh_podium_roof", (0.36, 0.30, 0.20), 0.55, 0.4)
        bm = bmesh.new()
        prism(bm, pod, 0.0, 20.0, 0, cap=1)
        mesh_obj("nb_sh_podium", bm, [gold, top], smooth=False)
    # ---- obstruction lamps on the crown's high side
    pts = []
    for a in (0.0, 2.094, 4.189):
        x, y = SH_C[0] + 17.0 * math.cos(a + 0.3), SH_C[1] + 17.0 * math.sin(a + 0.3)
        pts.append((x, y, sh_ztop(x, y) + 0.4))
    beacons(pts, "nb_sh_avi")
    pf.log("neighbours: Shanghai Tower (%d rings)" % len(rings))


# ================================================================ Shanghai World Financial Center
SW_C = (740.5, -588.0)
SW_A = math.radians(49.3)
SW_D = 42.0           # half diagonal: a 59 m square standing on its corners


def sw_w(u, v, z):
    ca, sa = math.cos(SW_A), math.sin(SW_A)
    return (SW_C[0] + u * ca - v * sa, SW_C[1] + u * sa + v * ca, z)


def sw_cv(z):
    """How far the two sliced corners (NW and SE: the +-v corners) have been cut back at height z: the arc."""
    if z <= 60.0:
        return SW_D
    t = min(1.0, (z - 60.0) / 432.0)
    return 11.0 + 31.0 * (1.0 - t) ** 1.5


def sw_ztop(u):
    """The sloped top edge: 492 m over the SW tip, 470 m over the NE one (the map's gabled part)."""
    return 481.0 - 11.0 * (u / SW_D)


def sw_hex(z, ulo=None, uhi=None, clamp=True):
    cv = sw_cv(z)
    e = SW_D - cv + 0.02
    hexa = [(SW_D, 0.0), (e, cv), (-e, cv), (-SW_D, 0.0), (-e, -cv), (e, -cv)]
    if ulo is not None or uhi is not None:
        out = []
        n = len(hexa)
        for i in range(n):
            p, q = hexa[i], hexa[(i + 1) % n]
            for lim, sgn in ((ulo, 1.0), (uhi, -1.0)):
                pass
        pts = hexa
        for lim, sgn in ((ulo, 1.0), (uhi, -1.0)):
            if lim is None:
                continue
            new = []
            for i in range(len(pts)):
                p, q = pts[i], pts[(i + 1) % len(pts)]
                dp, dq = sgn * (p[0] - lim), sgn * (q[0] - lim)
                if dp >= 0:
                    new.append(p)
                if (dp >= 0) != (dq >= 0):
                    t = dp / (dp - dq)
                    new.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            pts = new
        hexa = pts
    ring = []
    for u, v in hexa:
        x, y, _ = sw_w(u, v, 0)
        ring.append((x, y, min(z, sw_ztop(u)) if clamp else z))
    return ring


def sw_hole_u(z):
    return 18.0 + 7.5 * min(1.0, max(0.0, (z - 455.0) / 16.0))


def swfc():
    glass = mat_curtain("nb_swfc_glass", (0.16, 0.21, 0.25), frame=(0.55, 0.57, 0.59), floor=4.2, panel=1.5, sill=0.12, fin=0.03,
                        metal=0.5, lit=0.06, lit_color=(1.0, 0.85, 0.6))
    cut = mat_curtain("nb_swfc_cut", (0.20, 0.26, 0.30), frame=(0.58, 0.60, 0.62), floor=4.2, panel=1.5, sill=0.12, fin=0.03,
                      metal=0.55, lit=0.05, lit_color=(1.0, 0.85, 0.6))
    roof = simple_mat("nb_swfc_roof", (0.33, 0.34, 0.35), 0.55, 0.4)
    ZB = 455.0
    bm = bmesh.new()
    zs = [0.0, 30.0, 60.0] + [60.0 + 5.0 * i for i in range(1, int((ZB - 60.0) / 5.0))] + [ZB]
    loft(bm, [sw_hex(z) for z in zs], 0, cap_top=2, cap_bot=2)                      # the shaft up to the aperture's floor
    mesh_obj("nb_swfc_base", bm, [glass, cut, roof], smooth=False)
    zr = [ZB + 4.0 * i for i in range(0, 10)]                                     # the two piers either side of the aperture
    zr = [z for z in zr if z < 492.0] + [492.0]
    for side, name in ((1, "r"), (-1, "l")):
        bm = bmesh.new()
        rings = []
        for z in zr:
            h = sw_hole_u(z)
            rings.append(sw_hex(z, ulo=h) if side == 1 else sw_hex(z, uhi=-h))
        n = min(len(r) for r in rings)
        loft(bm, rings, 0, cap_top=2, cap_bot=None)
        mesh_obj("nb_swfc_pier_" + name, bm, [glass, cut, roof], smooth=False)
    bm = bmesh.new()                                                              # the lintel over the aperture
    zl = [471.0, 475.0, 479.0, 483.0, 487.0, 492.0]
    loft(bm, [sw_hex(z, ulo=-25.5, uhi=25.5) for z in zl], 0, cap_top=2, cap_bot=2)
    mesh_obj("nb_swfc_lintel", bm, [glass, cut, roof], smooth=False)
    # ---- the aperture's steel frame, the sky-walk bridge across its floor, and the lit edges
    steel = metal_mat("nb_swfc_steel", (0.58, 0.60, 0.62), 0.3, 0.9)
    led = metal_mat("nb_swfc_led", (0.70, 0.74, 0.78), 0.3, 0.8, glow=(0.72, 0.85, 1.0), strength=2.0, viewer_glow=1.0)
    bm = bmesh.new()
    cvh = sw_cv(465.0)
    for sv in (-1, 1):
        for (z0, u0), (z1, u1) in (((ZB + 0.3, -18.0), (471.0, -25.5)), ((ZB + 0.3, 18.0), (471.0, 25.5))):
            p0, p1 = sw_w(u0, sv * (cvh + 0.2), z0), sw_w(u1, sv * (cvh + 0.2), z1)
            pf.beam(bm, p0, p1, 0.5, mat=0)
        pf.beam(bm, sw_w(-18.0, sv * (cvh + 0.2), ZB + 0.3), sw_w(18.0, sv * (cvh + 0.2), ZB + 0.3), 0.7, mat=0)
    for k in range(-3, 4):                                                        # the bridge: a glass sky-walk box on the aperture floor
        pass
    mesh_obj("nb_swfc_frame", bm, [steel], smooth=False)
    bm = bmesh.new()
    for sv in (-1, 1):                                                           # the lit diagonal edges of the sliced corners, both ends
        for su in (-1, 1):
            prev = None
            for z in [70.0 + 22.0 * i for i in range(0, 20)] + [470.0]:
                cv = sw_cv(z)
                u = su * (SW_D - cv)
                zc = min(z, sw_ztop(u))
                p = sw_w(u, sv * (cv + 0.15), zc)
                if prev is not None and zc > prev[2] + 1.0:
                    pf.beam(bm, prev, p, 0.55, mat=0)
                prev = p
    mesh_obj("nb_swfc_led", bm, [led], smooth=False)
    pts = [sw_w(u, 0.0, sw_ztop(u) + 0.1) for u in (-38.0, 38.0, 0.0)]
    beacons(pts, "nb_swfc_avi")
    pf.log("neighbours: SWFC")


# ================================================================ Jin Mao Tower
def jinmao():
    base = part_near(584, -514, 348.0)
    if not base:
        return
    c = centre(base)
    skin = mat_curtain("nb_jm_skin", (0.30, 0.30, 0.27), frame=(0.66, 0.65, 0.60), floor=4.0, panel=3.0, sill=0.22, fin=0.10,
                       rough=0.18, metal=0.55, frame_metal=0.85, frame_rough=0.28, vary=0.15, lit=0.1, lit_color=(1.0, 0.78, 0.45))
    roof = simple_mat("nb_jm_roof", (0.40, 0.40, 0.38), 0.6, 0.4)
    alu = metal_mat("nb_jm_alu", (0.72, 0.70, 0.64), 0.28, 0.9, glow=(1.0, 0.74, 0.38), strength=1.2, viewer_glow=0.6)
    bm = bmesh.new()
    z0, tiers = 0.0, []
    tiers.append((0.0, 62.0, 1.0))
    for i in range(1, 14):
        tiers.append((62.0 + (i - 1) * 22.0, 62.0 + i * 22.0, 1.0 - 0.037 * i))
    for i, (za, zb, k) in enumerate(tiers):
        prism(bm, scaled(base, k, c), za, zb, 0, cap=1, bottom=(i == 0))
    mesh_obj("nb_jm_tiers", bm, [skin, roof], smooth=False)
    bm = bmesh.new()                                                              # an aluminium cornice at the foot of every set-back tier, and the bright rib up each face
    for i, (za, zb, k) in enumerate(tiers):
        if i:
            band(bm, scaled(base, k * 0.998, c), scaled(base, k * 1.035, c), za, za + 0.7, 0)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            d = 30.8 * k + 0.45
            box(bm, c[0] + dx * d, c[1] + dy * d, 1.0 if dx == 0 else 1.5 * 0.67, 1.0 if dy == 0 else 1.5 * 0.67, za + (0.7 if i else 0.0), zb - 0.05, mat=0)
    mesh_obj("nb_jm_ribs", bm, [alu], smooth=False)
    # ---- the crown: a pyramid on a turned square, and the spire
    k13 = tiers[-1][2]
    h = 13.0
    zs = [348.0 + 34.0 * t for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
    bm = bmesh.new()
    rings = []
    for z in zs:
        s = h * (1.0 - 0.8 * (z - 348.0) / 34.0)
        rings.append([(c[0] + s, c[1], z), (c[0], c[1] + s, z), (c[0] - s, c[1], z), (c[0], c[1] - s, z)])
    loft(bm, rings, 0, cap_top=1, cap_bot=None)
    mesh_obj("nb_jm_crown", bm, [alu, roof], smooth=False)
    steel = metal_mat("nb_jm_spire", (0.66, 0.67, 0.68), 0.3, 0.9)
    bm = bmesh.new()
    lathe(bm, [(1.7, 382.0), (1.5, 388.0), (1.2, 396.0), (0.85, 404.0), (0.5, 412.0), (0.12, 420.5)], seg=10, mat=0, cap_top=True)
    for z in (390.0, 398.0, 406.0, 413.0):
        lathe(bm, [(0.9 * lerp([(382.0, 1.7), (396.0, 1.2), (404.0, 0.85), (412.0, 0.5), (420.5, 0.12)], z) / 1.7 + 0.35, z - 0.2),
                   (0.9 * lerp([(382.0, 1.7), (396.0, 1.2), (404.0, 0.85), (412.0, 0.5), (420.5, 0.12)], z) / 1.7 + 0.35, z + 0.3)], seg=10, mat=0)
    mesh_obj("nb_jm_spire", bm, [steel], smooth=True, loc=(c[0], c[1], 0.0))
    beacons([(c[0], c[1], 421.0), (c[0] + 7.0, c[1], 348.0 + 0.4), (c[0] - 7.0, c[1], 348.0 + 0.4)], "nb_jm_avi")
    pf.log("neighbours: Jin Mao (%d tiers)" % len(tiers))


# ================================================================ Two IFC
def ifc2():
    pts, h, _ = mapped("Two International Finance Center")
    if not pts:
        return
    c = centre(pts)
    glass = mat_curtain("nb_ifc2_glass", (0.20, 0.27, 0.32), frame=(0.58, 0.60, 0.62), floor=4.0, panel=1.5, sill=0.13, fin=0.03,
                        metal=0.5, lit=0.08, lit_color=(1.0, 0.8, 0.5))
    stone = simple_mat("nb_ifc2_crown", (0.60, 0.60, 0.58), 0.45, 0.5)
    bm = bmesh.new()
    prism(bm, pts, 0.0, 246.0, 0, cap=1)
    for k, z0, z1 in ((0.90, 246.05, 253.0), (0.72, 253.05, 259.9)):
        prism(bm, scaled(pts, k, c), z0, z1, 0, cap=1, bottom=False)
    mesh_obj("nb_ifc2_tower", bm, [glass, stone], smooth=False)
    bm = bmesh.new()
    lathe(bm, [(0.6, 259.9), (0.4, 266.0), (0.12, 272.0)], seg=8, mat=0, cap_top=True)
    mesh_obj("nb_ifc2_mast", bm, [metal_mat("nb_ifc2_mast", (0.6, 0.6, 0.6))], smooth=True, loc=(c[0], c[1], 0.0))
    beacons([(c[0], c[1], 272.6)], "nb_ifc2_avi")


# ================================================================ the Bund
def mat_stone(name, wall, glass=(0.07, 0.09, 0.11), floor=3.9, bay=3.3):
    """Punched windows in a granite wall: wide piers and spandrels, dark deep-set glass (floor and bay as the grid)."""
    return mat_curtain(name, glass, frame=wall, floor=floor, panel=bay, sill=0.42, fin=0.30, rough=0.1, metal=0.0, frame_rough=0.72,
                       vary=0.2, lit=0.18, lit_color=(1.0, 0.72, 0.40))


def roof_slab(bm, pts, z, mat):
    prism(bm, scaled(pts, 0.985), z, z + 0.9, mat, bottom=False)


def peace_hotel():
    pts, _, _ = mapped("Fairmont Peace Hotel")
    if not pts:
        return
    # 1929 (Sassoon House): granite, 12 floors under a copper pyramid, 77 m
    wall = mat_stone("nb_peace_wall", (0.50, 0.44, 0.34))
    green = simple_mat("nb_peace_copper", (0.10, 0.34, 0.24), 0.42, 0.45)
    trim = simple_mat("nb_peace_trim", (0.55, 0.50, 0.42), 0.7, 0.0)
    c = centre(pts)
    (oc, ang, w, d) = obb(pts)
    bm = bmesh.new()
    prism(bm, pts, 0.0, 44.0, 0, cap=1)
    prism(bm, scaled(pts, 0.80, c), 44.05, 58.0, 0, cap=1, bottom=False)
    ca, sa = math.cos(ang), math.sin(ang)
    hs = 6.0
    lant = [(oc[0] + ca * x - sa * y, oc[1] + sa * x + ca * y) for x, y in ((hs, hs), (-hs, hs), (-hs, -hs), (hs, -hs))]
    prism(bm, lant, 58.05, 66.0, 0, cap=1, bottom=False)
    rings = []
    for t in (0.0, 0.35, 0.7, 1.0):
        s = 1.12 * (1.0 - 0.93 * t)
        rings.append([(oc[0] + ca * x * s - sa * y * s, oc[1] + sa * x * s + ca * y * s, 66.05 + 10.2 * t) for x, y in ((hs * 1.12 / 1.12, hs), (-hs, hs), (-hs, -hs), (hs, -hs))])
    loft(bm, rings, 3, cap_top=3)
    mesh_obj("nb_peace_hotel", bm, [wall, trim, trim, green], smooth=False)
    bm = bmesh.new()
    pf.beam(bm, (oc[0], oc[1], 76.2), (oc[0], oc[1], 82.0), 0.35, mat=0)
    mesh_obj("nb_peace_finial", bm, [metal_mat("nb_peace_finial", (0.5, 0.45, 0.2), 0.4, 0.8)], smooth=False)


def customs_house():
    pts, _, _ = mapped("Shanghai Customs")
    if not pts:
        return
    # 1927: a granite block of 7 floors and a stepped clock tower, the clock faces on all four sides
    wall = mat_stone("nb_customs_wall", (0.42, 0.40, 0.36))
    trim = simple_mat("nb_customs_trim", (0.50, 0.48, 0.43), 0.7, 0.0)
    face = simple_mat("nb_customs_clock", (0.88, 0.86, 0.80), 0.35, 0.0)
    dark = simple_mat("nb_customs_hand", (0.02, 0.02, 0.02), 0.5, 0.0)
    (oc, ang, w, d) = obb(pts)
    ca, sa = math.cos(ang), math.sin(ang)

    def sq(hs, cx=oc[0], cy=oc[1]):
        return [(cx + ca * x - sa * y, cy + sa * x + ca * y) for x, y in ((hs, hs), (-hs, hs), (-hs, -hs), (hs, -hs))]
    bm = bmesh.new()
    prism(bm, pts, 0.0, 30.0, 0, cap=1)
    prism(bm, sq(7.5), 30.05, 58.0, 0, cap=1, bottom=False)
    prism(bm, sq(6.2), 58.05, 72.0, 0, cap=1, bottom=False)
    prism(bm, sq(4.4), 72.05, 80.0, 1, cap=1, bottom=False)
    prism(bm, sq(2.4), 80.05, 85.0, 1, cap=1, bottom=False)
    mesh_obj("nb_customs_house", bm, [wall, trim], smooth=False)
    bm = bmesh.new()
    for k in range(4):                                                              # the clock: a disc on each face of the 58 to 72 m stage
        a = ang + k * math.pi / 2
        nx, ny = math.cos(a), math.sin(a)
        mat = Matrix.Translation((oc[0] + nx * 6.3, oc[1] + ny * 6.3, 65.0)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
        bmesh.ops.create_cone(bm, cap_ends=True, radius1=2.9, radius2=2.9, depth=0.35, segments=24, matrix=mat)
    for f in bm.faces:
        f.material_index = 0
    mesh_obj("nb_customs_clocks", bm, [face], smooth=False)
    bm = bmesh.new()
    for k in range(4):
        a = ang + k * math.pi / 2
        nx, ny = math.cos(a), math.sin(a)
        tx, ty = -ny, nx
        bx, by = oc[0] + nx * 6.55, oc[1] + ny * 6.55
        pf.beam(bm, (bx, by, 65.0), (bx + tx * 0.0, by + ty * 0.0, 67.6), 0.16, 0.12, mat=0)
        pf.beam(bm, (bx, by, 65.0), (bx + tx * 1.9, by + ty * 1.9, 65.0), 0.16, 0.12, mat=0)
    mesh_obj("nb_customs_hands", bm, [dark], smooth=False)
    bm = bmesh.new()
    pf.beam(bm, (oc[0], oc[1], 85.0), (oc[0], oc[1], 92.0), 0.3, mat=0)
    mesh_obj("nb_customs_mast", bm, [metal_mat("nb_customs_mast", (0.5, 0.5, 0.5))], smooth=False)


def hsbc_bund():
    pts, _, _ = mapped("Pudong Development Bank")
    if not pts:
        return
    # 1923: neoclassical bank, 7 floors of pale granite round a central dome
    wall = mat_stone("nb_hsbc_wall", (0.58, 0.55, 0.48), floor=4.4, bay=3.6)
    patina = simple_mat("nb_hsbc_dome", (0.22, 0.38, 0.31), 0.45, 0.45)
    trim = simple_mat("nb_hsbc_trim", (0.62, 0.59, 0.52), 0.7, 0.0)
    c = centre(pts)
    bm = bmesh.new()
    prism(bm, pts, 0.0, 33.0, 0, cap=1)
    mesh_obj("nb_hsbc_body", bm, [wall, trim], smooth=False)
    bm = bmesh.new()
    n = 16
    ring = lambda r, z: [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    loft(bm, [ring(10.5, 33.05), ring(10.5, 39.0)], 0, cap_bot=None)
    loft(bm, [ring(10.3, 39.0), ring(11.0, 39.0), ring(11.0, 39.6), ring(10.3, 39.6)], 0)
    prof = [(10.5, 39.6), (10.2, 41.5), (9.2, 44.5), (7.4, 47.5), (5.0, 50.0), (2.8, 51.8), (1.6, 52.6)]
    loft(bm, [ring(r, z) for r, z in prof], 1, cap_top=1)
    mesh_obj("nb_hsbc_dome", bm, [trim, patina], smooth=True)
    bm = bmesh.new()
    pf.beam(bm, (c[0], c[1], 52.5), (c[0], c[1], 58.0), 0.3, mat=0)
    mesh_obj("nb_hsbc_lantern", bm, [metal_mat("nb_hsbc_lantern", (0.5, 0.45, 0.25))], smooth=False)


def build(mp):
    import bpy
    before = set(bpy.data.objects)
    shanghai_tower()
    swfc()
    jinmao()
    ifc2()
    peace_hotel()
    customs_house()
    hsbc_bund()
    tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o not in before and o.type == "MESH" for p in o.data.polygons)
    pf.log("neighbours: %d triangles in all" % tris)
