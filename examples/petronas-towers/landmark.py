"""The Petronas Twin Towers, Kuala Lumpur: two towers with the double-deck skybridge and its two-hinged arch legs,
the round 44-storey bustle beside each tower, the pinnacles, the Suria KLCC podium round their feet and the entrance
rotunda between them on the Jalan Ampang side.

Frame: metres, +x east, +y north, +z up, the pin halfway between the two towers. Facts and their sources: RESEARCH.md;
what was read off which photo: MEASURE.md.

Plan: every tier is the same outline, scaled. An eight-point star from two squares (the Rub el Hizb), with a circular
arc in each of the eight inner corners. The ratios come from the OpenStreetMap outline of the shaft (star points at
29.15 m, arcs of radius 0.176 Rp centred on the star's inner corners, which sit at 0.7654 Rp), and the photos agree
with them (MEASURE.md). Tower 1 (west) has its star points at 34 degrees from east, Tower 2 at 3 degrees: the pair is a
mirror image about the line from Jalan Ampang through the entrance, as the map traces them.

Every floor carries a stainless steel band with a sunshade ledge, built as geometry 2 cm off the glass so it reaches
the web page. Where the skybridge, its leg bearings and the bustle links meet a tower, the bands leave a gap.
"""
import bmesh, json, math, os
from mathutils import Vector
import pf_core as pf

# ---- where (OpenStreetMap building:part outlines, metres from the pin) -------------------------------------------
C1, ROT1 = (-40.666, -34.706), 34.0          # Tower 1 (west), star point angle in degrees from east
C2, ROT2 = (40.6725, 34.695), 3.0            # Tower 2 (east)
B1, B2, RB = (-65.25, 0.55), (8.40, 63.15), 11.3   # the bustles: circle centres and radius (OSM outlines)
KEEP_OUT = [(C1[0], C1[1], 47.0), (C2[0], C2[1], 47.0), (0.0, 0.0, 12.0)]   # map stand-ins: towers, bustles, links, bridge

# ---- heights (m above the plaza) -----------------------------------------------------------------------------------
H = 451.9                                    # "standing at 451.9 m (1,483 ft)" [Wikipedia]
ROOF = 378.6                                 # "Dach (der obersten Etage): 378,6 m" [de.Wikipedia]; pinnacle 73.5 m on top
BR0, BRH, BRW = 170.0, 9.45, 5.29            # skybridge: "170 metres above street level", height 9.45, width 5.29 [Pelli/Crosbie via METU]
LEG = 51.0                                   # "arch legs, each 51 m (167 ft) long" [Wikipedia]
BUSTLE_H, LINK_H = 185.0, 175.0              # bustle and its link to the tower [OSM]; 44 storeys
RP0 = 29.15                                  # shaft star point radius [OSM outline]
# tiers: (z bottom, z top, star point radius). Setback heights and widths read off cc_20, widths checked against OSM.
TIERS = [(0.0, 255.0, RP0), (255.0, 306.0, 26.4), (306.0, 347.5, 22.8), (347.5, 358.0, 18.2),
         (358.0, 366.0, 15.5), (366.0, ROOF, 13.0)]
RI, RA = 0.7654, 0.176                       # inner corner radius and corner arc radius, shares of Rp [OSM]

STEEL, GLASS, ROOFM, PIN, MALL, MALLG, PLAZA, BGLASS, STEELW, STEELC = range(10)
CROWN_Z = 306.0                              # from the third tier up the night photos show the steel lit brighter (cc_43, cc_33)
WARM_BANDS = [(163.0, 188.0), (266.0, 283.0)]     # floors lit warm gold at night (cc_43 2016, cc_33 2022): at the bridge and under the first setback


def mats():
    steel = pf.simple_mat("pt_steel", (0.56, 0.57, 0.585), 0.26, 0.85)
    glass = pf.simple_mat("pt_glass", (0.032, 0.062, 0.060), 0.07, 0.35)   # green-teal tint (cc_61, cc_52)
    pf.viewer_facade(glass, floor=4.3, panel=1.5, sill=0.0, fin=0.035, spandrel=(0.032, 0.062, 0.060),
                     fin_color=(0.42, 0.43, 0.44), vary=0.10, lit=0.32, lit_color=(1.0, 0.86, 0.66))
    roof = pf.simple_mat("pt_deck", (0.30, 0.31, 0.32), 0.6, 0.3)
    pin = pf.simple_mat("pt_pinnacle", (0.66, 0.67, 0.68), 0.2, 0.9)
    mall = pf.simple_mat("suria_stone", (0.50, 0.42, 0.30), 0.8)
    mallg = pf.simple_mat("suria_glass", (0.05, 0.07, 0.08), 0.08, 0.3)
    plaza = pf.simple_mat("klcc_paver", (0.42, 0.40, 0.37), 0.85)
    bglass = pf.simple_mat("pt_bridge_glass", (0.06, 0.09, 0.10), 0.06, 0.3)
    steelw = pf.simple_mat("pt_steel_warm", (0.56, 0.57, 0.585), 0.26, 0.85)   # the same steel; only its night light differs
    steelc = pf.simple_mat("pt_steel_crown", (0.56, 0.57, 0.585), 0.26, 0.85)
    # night: the steel is floodlit silver-white, the pinnacle brightest, a warm share of rooms lit (cc_33, cc_43, cc_05)
    # the night photos show grey-silver shafts, not white: low strengths, the crown and the warm bands the brightest
    for m, col, s in ((steel, (0.95, 0.93, 0.88), 0.08), (pin, (1.0, 0.96, 0.90), 0.45), (glass, (1.0, 0.86, 0.66), 0.06),
                      (bglass, (1.0, 0.90, 0.75), 0.5), (mallg, (1.0, 0.85, 0.62), 0.35), (steelw, (1.0, 0.72, 0.32), 0.7), (steelc, (1.0, 0.95, 0.85), 0.32)):
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Emission Color"].default_value = (*col, 1.0)
        b.inputs["Emission Strength"].default_value = s
        pf.viewer_emission(m, col, s)
    return [steel, glass, roof, pin, mall, mallg, plaza, bglass, steelw, steelc]


# ---- plan ----------------------------------------------------------------------------------------------------------
def star_outline(c, rp, rot, arc_seg=10, max_edge=1.4):
    """The tier outline (counter-clockwise): 8 star points at rp, the edges subdivided to max_edge, an arc of radius
    RA * rp round each inner corner (at RI * rp), bulging outward."""
    cx, cy = c
    out = []
    for k in range(8):
        ap = math.radians(rot + 45 * k)
        aq = math.radians(rot + 45 * (k + 1))
        ai = math.radians(rot + 45 * k + 22.5)
        P = Vector((cx + rp * math.cos(ap), cy + rp * math.sin(ap)))
        Q = Vector((cx + rp * math.cos(aq), cy + rp * math.sin(aq)))
        Cc = Vector((cx + RI * rp * math.cos(ai), cy + RI * rp * math.sin(ai)))
        ra = RA * rp
        A1 = Cc + (P - Cc).normalized() * ra
        A2 = Cc + (Q - Cc).normalized() * ra
        out.append((P.x, P.y))
        n = max(1, int(math.ceil((A1 - P).length / max_edge)))
        for i in range(1, n):
            q = P.lerp(A1, i / n)
            out.append((q.x, q.y))
        t1 = math.atan2(A1.y - Cc.y, A1.x - Cc.x)
        t2 = math.atan2(A2.y - Cc.y, A2.x - Cc.x)
        # sweep the way that passes the outward direction ai
        d = (t2 - t1) % (2 * math.pi)                     # counter-clockwise sweep
        mid = t1 + d / 2
        if math.cos(mid - ai) < 0:
            d = d - 2 * math.pi                           # clockwise
        for i in range(arc_seg + 1):
            t = t1 + d * i / arc_seg
            out.append((Cc.x + ra * math.cos(t), Cc.y + ra * math.sin(t)))
        n = max(1, int(math.ceil((Q - A2).length / max_edge)))
        for i in range(1, n):
            q = A2.lerp(Q, i / n)
            out.append((q.x, q.y))
    if pf.signed_area(out) < 0:
        out = out[::-1]
    return out


def circle(c, r, n=72):
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def miter_normals(pts):
    """Outward offset vector per vertex of a counter-clockwise polygon, scaled so an offset keeps parallel edges."""
    n = len(pts)
    res = []
    for i in range(n):
        a, b, c = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        e1, e2 = (b - a), (c - b)
        n1 = Vector((e1.y, -e1.x)).normalized() if e1.length > 1e-9 else None
        n2 = Vector((e2.y, -e2.x)).normalized() if e2.length > 1e-9 else None
        n1 = n1 or n2
        n2 = n2 or n1
        m = (n1 + n2)
        if m.length < 1e-6:
            m = n1.copy()
        m.normalize()
        k = max(0.5, m.dot(n1))
        res.append(m / k)
    return res


def ray_radius(pts, c, d):
    """Distance from c along unit direction d to the outline."""
    best = None
    cx, cy = c
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
        ex, ey = x1 - x0, y1 - y0
        den = d[0] * ey - d[1] * ex
        if abs(den) < 1e-12:
            continue
        t = ((x0 - cx) * ey - (y0 - cy) * ex) / den
        s = ((x0 - cx) * d[1] - (y0 - cy) * d[0]) / den
        if t > 0 and -1e-9 <= s <= 1 + 1e-9:
            best = t if best is None else min(best, t)
    return best


# ---- solids ---------------------------------------------------------------------------------------------------------
def prism(bm, pts, z0, z1, side, top=None, bottom=None):
    """A closed prism: walls `side`, caps `top` and `bottom` (materials)."""
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = side
    for ring, m, rev in ((hi, top if top is not None else side, False), (lo, bottom if bottom is not None else side, True)):
        f = bm.faces.new(ring[::-1] if rev else ring)
        f.material_index = m


def sweep(bm, pts, nrm, z0, sect, mat, closed=True):
    """A ring (closed) or a run (open, capped) whose cross-section `sect` [(offset out, dz), ...] follows pts."""
    rings = [[bm.verts.new((p[0] + nv.x * o, p[1] + nv.y * o, z0 + dz)) for o, dz in sect] for p, nv in zip(pts, nrm)]
    k = len(sect)
    N = len(rings)
    last = N if closed else N - 1
    for i in range(last):
        a, b = rings[i], rings[(i + 1) % N]
        for j in range(k):
            jj = (j + 1) % k
            bm.faces.new((a[j], b[j], b[jj], a[jj])).material_index = mat
    if not closed:
        bm.faces.new(rings[0][::-1]).material_index = mat
        bm.faces.new(rings[-1]).material_index = mat


def runs(keep):
    """Index runs of True in a cyclic list: [(start, end_inclusive), ...]; None = all of it."""
    n = len(keep)
    if all(keep):
        return None
    out = []
    i0 = next(i for i in range(n) if not keep[i])
    i = (i0 + 1) % n
    cur = []
    for s in range(n):
        idx = (i0 + 1 + s) % n
        if keep[idx]:
            cur.append(idx)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [r for r in out if len(r) >= 2]


SECT_BAND = [(0.02, 0.0), (0.30, 0.0), (0.30, 1.45), (0.95, 1.45), (0.95, 1.75), (0.02, 1.75)]   # spandrel + sunshade: about 45 % of a floor (cc_61 close-up)
SECT_CROWN = [(0.02, 0.0), (1.10, 0.0), (1.70, 1.2), (1.70, 4.4), (0.02, 4.4)]                  # bustle crown lip
SECT_RAIL = [(0.02, 0.0), (0.55, 0.0), (0.55, 2.2), (0.02, 2.2)]                                  # setback parapet


def banded(bm, pts, c, z0, sect, mat, holes):
    """One band round an outline, cut open where a hole (direction from c, half width, z0, z1) crosses it."""
    nrm = miter_normals(pts)
    hz = max(dz for _, dz in sect)
    keep = []
    for (x, y) in pts:
        ok = True
        for (ux, uy), hw, hz0, hz1 in holes:
            if z0 + hz < hz0 or z0 > hz1:
                continue
            rx, ry = x - c[0], y - c[1]
            if rx * ux + ry * uy > 0 and abs(rx * uy - ry * ux) < hw:
                ok = False
        keep.append(ok)
    rr = runs(keep)
    if rr is None:
        sweep(bm, pts, nrm, z0, sect, mat, closed=True)
        return
    for r in rr:
        sweep(bm, [pts[i] for i in r], [nrm[i] for i in r], z0, sect, mat, closed=False)


def floor_z():
    """Floor levels: 41 floors in 170 m up to the skybridge, 48 more up to the top floor's roof at 378.6 m."""
    zs = [i * (BR0 / 40.0) for i in range(41)]
    zs += [BR0 + i * ((ROOF - BR0) / 48.0) for i in range(1, 48)]
    return zs


def tower(bm, c, rot, holes):
    zs = floor_z()
    for k, (z0, z1, rp) in enumerate(TIERS):
        pts = star_outline(c, rp, rot)
        prism(bm, pts, z0, z1, GLASS, top=ROOFM, bottom=ROOFM)
        # a band at every floor inside this tier (none in the lobby, none within 2.4 m under a setback)
        for z in zs:
            zb = z - 0.35
            if zb < max(z0, 7.0) or zb + 1.75 > z1 - 2.4:
                continue
            warm = any(a <= zb <= b for a, b in WARM_BANDS)
            banded(bm, pts, c, zb, SECT_BAND, STEELW if warm else (STEELC if zb >= CROWN_Z else STEEL), holes)
        if k < len(TIERS) - 1:
            banded(bm, pts, c, z1 - 1.0, SECT_RAIL, STEEL, holes)     # parapet round the setback terrace
    # the top floor's crown band on the last tier
    banded(bm, star_outline(c, TIERS[-1][2], rot), c, ROOF - 1.6, SECT_RAIL, STEEL, holes)


def lobed_lathe(bm, c, prof, seg=128, lobes=16, mat=PIN):
    """A closed solid of revolution; each profile ring (r, z, lobe) is fluted into `lobes` round columns with narrow
    grooves between them, lobe * r deep."""
    rings = []
    for r, z, lb in prof:
        ring = []
        for i in range(seg):
            t = 2 * math.pi * i / seg
            rr = r * (1.0 - lb * (0.5 + 0.5 * math.cos(lobes * t)) ** 6)
            ring.append(bm.verts.new((c[0] + rr * math.cos(t), c[1] + rr * math.sin(t), z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[j], b[i])).material_index = mat
    bm.faces.new(rings[0][::-1]).material_index = mat
    bm.faces.new(rings[-1]).material_index = mat


def pinnacle_profile():
    """The 73.5 m pinnacle over the top floor's roof (cc_36 for the stages, cc_20 for their heights, MEASURE.md)."""
    p = [(10.6, ROOF, 0), (10.6, 379.6, 0),
         (10.3, 379.6, .32), (10.3, 386.5, .32), (10.7, 386.5, 0), (10.7, 387.3, 0), (10.3, 387.3, .32), (10.3, 389.2, .32),
         (10.6, 389.2, 0), (10.6, 390.0, 0), (9.6, 390.8, .32), (8.4, 391.6, .32), (7.6, 392.0, .1),
         (7.9, 392.0, 0), (7.9, 392.7, 0), (7.6, 392.7, .34), (7.6, 396.6, .34), (7.8, 396.6, 0), (7.8, 397.3, 0),
         (6.9, 397.9, .32), (5.6, 398.4, .1),
         (5.7, 398.4, 0), (5.7, 399.0, 0), (5.45, 399.0, .34), (5.45, 402.6, .34), (5.6, 402.6, 0), (5.6, 403.2, 0),
         (4.6, 403.7, .32), (3.85, 403.9, .1),
         (3.8, 404.0, 0), (3.8, 404.5, 0), (3.5, 404.5, .34), (3.5, 408.4, .34), (3.6, 408.4, 0), (3.6, 408.9, 0),
         (2.4, 409.4, 0), (1.2, 409.4, 0)]
    zc, R = 415.75, 3.4                                   # the ringed ball, 6.8 m across (cc_36, cc_61)
    z_lo, z_hi = zc - math.sqrt(R * R - 1.2 ** 2), zc + math.sqrt(R * R - 1.0)
    p.append((1.2, z_lo, 0))
    n = 15
    for i in range(1, n):
        z = z_lo + (z_hi - z_lo) * i / n
        r = math.sqrt(max(R * R - (z - zc) ** 2, 0.0))
        p.append((r * (1.0 if i % 2 else 0.88), z, 0))      # the ball's horizontal fins
    p += [(1.0, z_hi, 0), (0.85, 430.0, 0), (0.6, 445.0, 0), (0.5, 449.5, 0), (0.62, 449.8, 0), (0.62, 450.4, 0),
          (0.4, 450.6, 0), (0.25, 451.5, 0), (0.06, H, 0)]
    return p


def bustle(bm, b, c, rp_dir_holes):
    pts = circle(b, RB, 72)
    prism(bm, pts, 0.0, BUSTLE_H, GLASS, top=ROOFM, bottom=ROOFM)
    for z in floor_z():
        zb = z - 0.35
        if zb < 7.0 or zb + 1.75 > BUSTLE_H - 4.6:
            continue
        banded(bm, pts, b, zb, SECT_BAND, STEEL, rp_dir_holes)
    # the crown rim: a deep steel lip proud of the glass round the bustle's top (cc_52, cc_29)
    banded(bm, pts, b, BUSTLE_H - 4.2, SECT_CROWN, STEEL, rp_dir_holes)


def link(bm, c, rot, b, hw=5.0):
    """The block between a bustle and its tower, 3 cm clear of both outlines (OSM: 175 m)."""
    u = (Vector(c) - Vector(b)).normalized()
    nx, ny = -u.y, u.x
    tw = star_outline(c, RP0, rot)
    # tower side: the outline points facing the bustle within the link's width, pushed 3 cm out
    nrm = miter_normals(tw)
    side_t = [(p[0] + nv.x * 0.03, p[1] + nv.y * 0.03) for p, nv in zip(tw, nrm)
              if (p[0] - c[0]) * -u.x + (p[1] - c[1]) * -u.y > 0 and abs((p[0] - c[0]) * nx + (p[1] - c[1]) * ny) < hw]
    side_t.sort(key=lambda p: (p[0] - c[0]) * nx + (p[1] - c[1]) * ny)
    # bustle side: circle points facing the tower within the same width, 3 cm out
    side_b = []
    for i in range(41):
        s = -hw + 2 * hw * i / 40
        d = math.sqrt(max((RB + 0.03) ** 2 - s * s, 0))
        side_b.append((b[0] + u.x * d + nx * s, b[1] + u.y * d + ny * s))
    pts = side_t[::-1] + side_b
    if pf.signed_area(pts) < 0:
        pts = pts[::-1]
    prism(bm, pts, 0.0, LINK_H, GLASS, top=ROOFM, bottom=ROOFM)
    return pts


def bridge(bm):
    u = (Vector(C2) - Vector(C1)).normalized()
    n = Vector((-u.y, u.x))
    o1 = star_outline(C1, RP0, ROT1)
    o2 = star_outline(C2, RP0, ROT2)
    # the bridge ends stop 3 cm short of the farthest outline point across the bridge's width, so no corner sinks into a
    # tower (the face there is curved: the gap at the other corner is a hand's breadth to 2.5 m, in the shade of the deck)
    hw = BRW / 2 + 0.25
    r1 = max(ray_radius(o1, (C1[0] + n.x * s, C1[1] + n.y * s), u) for s in (-hw, -hw / 2, 0, hw / 2, hw)) + 0.03
    r2 = max(ray_radius(o2, (C2[0] + n.x * s, C2[1] + n.y * s), -u) for s in (-hw, -hw / 2, 0, hw / 2, hw)) + 0.03
    A = Vector(C1) + u * r1
    Bp = Vector(C2) - u * r2
    mid = (A + Bp) / 2
    L = (Bp - A).length

    def box(p0, p1, w0, w1, z0, z1, mat):           # along the bridge from p0 to p1 (metres from A), across w0..w1, up z0..z1
        q = [A + u * p0 + n * w0, A + u * p1 + n * w0, A + u * p1 + n * w1, A + u * p0 + n * w1]
        prism(bm, [(v.x, v.y) for v in q], z0, z1, mat)

    py = 1.5                                         # half length of the central pylon
    zt = BR0 + BRH
    for a, b in ((0.0, L / 2 - py - 0.03), (L / 2 + py + 0.03, L)):     # 3 cm clear of the pylon's faces
        box(a, b, -BRW / 2, BRW / 2, BR0, BR0 + 0.6, STEEL)                 # bottom chord / floor
        box(a, b, -BRW / 2, BRW / 2, zt - 0.55, zt, STEEL)                  # top chord / roof
        box(a, b, -2.45, 2.45, BR0 + 0.6, zt - 0.55, BGLASS)                # two glazed decks
        for s in (-1, 1):                                                    # mid-floor band outside the glass
            box(a, b, s * 2.47, s * 2.72, BR0 + 4.45, BR0 + 5.05, STEEL)
        k = int((b - a) / 3.0)
        for i in range(k + 1):                                               # posts every 3 m outside the glass
            p = a + 0.15 + (b - a - 0.3) * i / max(k, 1)
            for s in (-1, 1):
                box(p - 0.12, p + 0.12, s * 2.47, s * 2.72, BR0 + 0.6, BR0 + 4.43, STEEL)
                box(p - 0.12, p + 0.12, s * 2.47, s * 2.72, BR0 + 5.07, zt - 0.55, STEEL)
    hz0, hz1 = BR0 - 3.0, zt + 2.0                   # the pylon where the arch legs meet, taller than the bridge (cc_52)
    box(L / 2 - py, L / 2 + py, -BRW / 2 - 0.4, BRW / 2 + 0.4, hz0, hz1, STEEL)
    # the two-hinged arch: a pair of tubes on each side, from the pylon's foot down to a bearing on each tower
    holes = {1: [], 2: []}
    for side, C, o, sgn in ((1, C1, o1, -1), (2, C2, o2, 1)):
        d = -u if sgn < 0 else u                     # from the middle toward this tower
        hb = 2.2                                     # bearing half width across
        rr = min(ray_radius(o, (C[0] + n.x * s, C[1] + n.y * s), -d) for s in (-hb, 0, hb)) - 0.03
        face = Vector(C) - d * rr                    # the bearing's tower side
        horiz = (face - mid).length - 1.0            # to the bearing's leg socket
        zf = hz0 - math.sqrt(LEG * LEG - horiz * horiz)
        f0 = face - d * 2.0                          # bearing block: 2 m deep, 4.4 m across, 3.2 m tall
        q = [f0 + n * -hb, face + n * -hb, face + n * hb, f0 + n * hb]
        prism(bm, [(v.x, v.y) for v in q], zf - 1.6, zf + 1.6, STEEL)
        top = mid + d * (py - 0.9)
        foot = face - d * 1.0
        for s in (-1.2, 1.2):
            # the tube's top cap stops just under the pylon (a tilted cap rises 0.28 m at one edge), so it hangs from it, not through it
            tube(bm, Vector((top.x + n.x * s, top.y + n.y * s, hz0 - 0.32)), Vector((foot.x + n.x * s, foot.y + n.y * s, zf)), 0.55, STEEL)
        holes[side].append(((-d.x, -d.y), hb + 0.5, zf - 2.0, zf + 2.0))     # from the tower toward the middle
    # band gaps where the bridge meets the towers
    # wide enough that no sunshade, offset along an oblique face, reaches under the bridge's chords
    holes[1].append(((u.x, u.y), BRW / 2 + 1.8, BR0 - 0.5, zt + 0.5))
    holes[2].append(((-u.x, -u.y), BRW / 2 + 1.8, BR0 - 0.5, zt + 0.5))
    return holes


def tube(bm, p1, p2, r, mat, seg=14):
    d = (p2 - p1)
    L = d.length
    z = d.normalized()
    x = z.orthogonal().normalized()
    y = z.cross(x)
    rings = []
    for p in (p1, p2):
        rings.append([bm.verts.new(p + (x * math.cos(2 * math.pi * i / seg) + y * math.sin(2 * math.pi * i / seg)) * r) for i in range(seg)])
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i])).material_index = mat
    bm.faces.new(rings[0][::-1]).material_index = mat
    bm.faces.new(rings[1]).material_index = mat


def rotunda(bm):
    """The Suria KLCC entrance between the towers on the Jalan Ampang side (cc_29, cc_52): a glazed half drum under a
    steel canopy ring, on a row of tall columns, its flat back on the line through the two tower centres."""
    u = (Vector(C2) - Vector(C1)).normalized()
    w = Vector((-u.y, u.x))                            # toward Jalan Ampang (north-west)
    if w.dot(Vector((-0.65, 0.76))) < 0:
        w = -w
    a0 = math.atan2(u.y, u.x)
    if math.cos(a0 + math.pi / 2 - math.atan2(w.y, w.x)) < 0:
        a0 += math.pi
    o = w * 0.03                                       # 3 cm off the mall's cut face
    half = lambda r, n=48: [(o.x + r * math.cos(a0 + math.pi * i / n), o.y + r * math.sin(a0 + math.pi * i / n)) for i in range(n + 1)]
    g = half(15.0)
    prism(bm, g, 0.0, 19.0, MALLG, top=ROOFM, bottom=ROOFM)
    ring = half(17.0)[::-1] + half(15.02)
    prism(bm, ring + [], 19.0, 23.5, STEEL)
    prism(bm, half(14.0), 23.5, 25.0, STEEL)                                    # a low drum over the canopy
    for zb in (6.2, 12.6):                                                       # steel transoms round the glass (cc_52)
        prism(bm, half(15.4)[::-1] + half(15.02), zb, zb + 0.6, STEEL)
    for i in range(1, 12):
        t = a0 + math.pi * i / 12
        lathe_c(bm, (o.x + 16.1 * math.cos(t), o.y + 16.1 * math.sin(t)), [(0.45, 0.0), (0.45, 19.0)], STEEL)


def lathe_c(bm, c, prof, mat, seg=16):
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((c[0] + r * math.cos(2 * math.pi * i / seg), c[1] + r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[j], b[i])).material_index = mat
    bm.faces.new(rings[0][::-1]).material_index = mat
    bm.faces.new(rings[-1]).material_index = mat


def mall(mats_):
    """Suria KLCC: the mapped outline at the mapped 30 m, cut back 1 m round the towers, bustles and links, and open on
    the Jalan Ampang side of the line through the towers, where the towers come down to the plaza (cc_29, cc_52)."""
    import bpy
    osm = json.load(open(os.path.join(pf.PROJECT, "map", "osm.json")))
    poly = next((b["p"] for b in osm["buildings"] if b.get("name") == "Suria KLCC"), None)
    if not poly:
        return None
    if pf.signed_area(poly) < 0:
        poly = poly[::-1]
    bm = bmesh.new()
    prism(bm, [tuple(p) for p in poly], 0.0, 30.0, MALL, top=ROOFM, bottom=ROOFM)
    o = pf.mesh_obj("pt_suria_klcc", bm, mats_)
    cutters = []
    for c, rot in ((C1, ROT1), (C2, ROT2)):
        pts = star_outline(c, RP0, rot)
        nr = miter_normals(pts)
        cutters.append([(p[0] + v.x * 1.0, p[1] + v.y * 1.0) for p, v in zip(pts, nr)])
    for b in (B1, B2):
        cutters.append(circle(b, RB + 1.0, 48))
    u = (Vector(C2) - Vector(C1)).normalized()
    w = Vector((-u.y, u.x))
    if w.dot(Vector((-0.65, 0.76))) < 0:
        w = -w
    q = [u * -400, u * 400, u * 400 + w * 400, u * -400 + w * 400]
    q = [(v.x, v.y) for v in q]
    cutters.append(q if pf.signed_area(q) > 0 else q[::-1])
    bpy.context.view_layer.objects.active = o
    for k, pts in enumerate(cutters):                 # one cutter object per volume: the exact solver wants each closed and apart
        cb = bmesh.new()
        prism(cb, pts, -5.0, 40.0, MALL)
        co = pf.mesh_obj("pt_mall_cut%d" % k, cb, mats_)
        mod = o.modifiers.new("cut%d" % k, "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = "EXACT"
        mod.object = co
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.clear()
        old = o.data
        o.data = me
        bpy.data.meshes.remove(old)
        bpy.data.objects.remove(co, do_unlink=True)
        pf.log("landmark: Suria KLCC cut %d: %d faces" % (k, len(me.polygons)))
    return o


def build(mp):
    M = mats()
    bm = bmesh.new()
    holes = bridge(bm)
    pf.mesh_obj("pt_skybridge", bm, M).__setitem__("pf_cantilever", True)
    for side, c, rot, b in ((1, C1, ROT1, B1), (2, C2, ROT2, B2)):
        u = (Vector(b) - Vector(c)).normalized()
        hl = holes[side] + [((u.x, u.y), 5.4, -1.0, LINK_H + 0.5)]
        bm = bmesh.new()
        tower(bm, c, rot, hl)
        o = pf.mesh_obj("pt_tower%d" % side, bm, M)
        o["pf_cantilever"] = True                    # the sunshade ledges and setback parapets overhang on purpose
        bm = bmesh.new()
        lobed_lathe(bm, c, pinnacle_profile())
        pf.mesh_obj("pt_pinnacle%d" % side, bm, M, smooth=True)["pf_cantilever"] = True    # its shoulder overhangs the roof edge on purpose
        bm = bmesh.new()
        bustle(bm, b, c, [((-u.x, -u.y), 5.4, -1.0, LINK_H + 0.5)])
        pf.mesh_obj("pt_bustle%d" % side, bm, M)["pf_cantilever"] = True
        bm = bmesh.new()
        link(bm, c, rot, b)
        pf.mesh_obj("pt_link%d" % side, bm, M)
    bm = bmesh.new()
    rotunda(bm)
    pf.mesh_obj("pt_rotunda", bm, M)["pf_cantilever"] = True
    mall(M)
    for o in list(bpy_objects()):
        if o.name.startswith("pt_") and o.type == "MESH":
            b2 = bmesh.new()
            b2.from_mesh(o.data)
            bmesh.ops.recalc_face_normals(b2, faces=b2.faces)
            b2.to_mesh(o.data)
            b2.free()
    return {"height": H}


def bpy_objects():
    import bpy
    return bpy.data.objects
