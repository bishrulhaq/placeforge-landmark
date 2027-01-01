"""The Palace of Westminster's body, Portcullis House and Westminster Abbey, as simple closed solids.

Every wing is one closed solid (walls and a pitched roof in one shell). Wings never overlap: palace_plan.json (made by
make_palace_plan.py from the mapped building:parts) holds non-overlapping rectangles with a 10 cm joint between them.
Exposed wall gets shallow raised piers, recessed pointed windows and a parapet of small pinnacles; wall that touches a
neighbouring wing or the hand-built river front gets nothing, so nothing is drawn inside anything else.
"""
import json
import math
import os
import bmesh
import pf_core as pf

JOINT = 0.05                  # each wing is inset by this, so two wings have a 10 cm joint


def _recalc(bm, faces):
    bmesh.ops.recalc_face_normals(bm, faces=list(faces))


def solid(bm, base, z0, ze, roof, rise, wall, rmat, ridge_along_first=True):
    """A closed solid: `base` = 4 corners (counter-clockwise), walls from z0 to ze, then 'gable', 'pyramid' or 'flat'.
    A gable's ridge runs parallel to base[0]->base[1]."""
    P = [bm.verts.new((x, y, z0)) for x, y in base]
    E = [bm.verts.new((x, y, ze)) for x, y in base]
    F = []

    def mk(vs, mat):
        f = bm.faces.new(vs)
        f.material_index = mat
        F.append(f)
    mk(P[::-1], rmat)
    if roof == "gable":
        mid = lambda a, b, z: bm.verts.new(((base[a][0] + base[b][0]) / 2, (base[a][1] + base[b][1]) / 2, z))
        R0, R1 = mid(0, 3, ze + rise), mid(1, 2, ze + rise)
        mk([P[0], P[1], E[1], E[0]], wall)
        mk([P[2], P[3], E[3], E[2]], wall)
        mk([P[1], P[2], E[2], R1, E[1]], wall)
        mk([P[3], P[0], E[0], R0, E[3]], wall)
        mk([E[0], E[1], R1, R0], rmat)
        mk([E[2], E[3], R0, R1], rmat)
    elif roof == "pyramid":
        cx = sum(b[0] for b in base) / 4
        cy = sum(b[1] for b in base) / 4
        T = bm.verts.new((cx, cy, ze + rise))
        for i in range(4):
            j = (i + 1) % 4
            mk([P[i], P[j], E[j], E[i]], wall)
            mk([E[i], E[j], T], rmat)
    else:
        for i in range(4):
            j = (i + 1) % 4
            mk([P[i], P[j], E[j], E[i]], wall)
        mk(E, rmat)
    _recalc(bm, F)


def _obox(bm, c, t, n, s0, s1, d0, d1, z0, z1, mat):
    cs, cd = (s0 + s1) / 2, (d0 + d1) / 2
    x, y = c[0] + t[0] * cs + n[0] * cd, c[1] + t[1] * cs + n[1] * cd
    pf.cube(bm, (x, y, (z0 + z1) / 2), (s1 - s0, d1 - d0, z1 - z0), rotz=math.atan2(t[1], t[0]), mat=mat)


def _otri(bm, c, t, n, s, w, d0, d1, z, hgt, mat):
    pts = []
    for (ss, zz) in ((s - w / 2, z), (s + w / 2, z), (s, z + hgt)):
        for d in (d0, d1):
            pts.append(bm.verts.new((c[0] + t[0] * ss + n[0] * d, c[1] + t[1] * ss + n[1] * d, zz)))
    a0, a1, b0, b1, c0, c1 = pts
    Fa = bm.faces.new
    for fc in ((a0, b0, c0), (b1, a1, c1)):
        Fa(fc).material_index = mat
    for fc in ((a0, a1, b1, b0), (b0, b1, c1, c0), (c0, c1, a1, a0)):
        Fa(fc).material_index = mat


def _pinnacle(bm, x, y, z0, w, hbody, hspire, mat, rot=0.0):
    pf.cube(bm, (x, y, z0 + hbody / 2), (w, w, hbody), rotz=rot, mat=mat)
    top = z0 + hbody
    c, s = math.cos(rot), math.sin(rot)
    base = [bm.verts.new((x + (a * c - b * s) * w * .5, y + (a * s + b * c) * w * .5, top)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    tip = bm.verts.new((x, y, top + hspire))
    for i in range(4):
        bm.faces.new((base[i], base[(i + 1) % 4], tip)).material_index = mat


def gothic_wall(bm, c, t, n, a, b, zg, zmin, he, M, rot, big=True):
    """Detail on one exposed stretch of wall from s=a to s=b (c = wall line origin, t along, n outward):
    shallow raised piers every ~3.6 m, tiers of recessed pointed windows (dark, lit warm at night), a string course
    under the eaves and a pinnacle on each pier head."""
    L = b - a
    nb = max(1, int(round((L - 0.6) / 3.6)))
    step = L / nb
    zlow = max(zg, zg + zmin - 0.2) if zmin > 0 else zg
    zlow = min(zlow, he - 4.0)
    if he - zlow < 3.0:
        return 0
    cnt = 0
    if zmin >= he - 2.5:
        return 0                                     # the wing next door is as tall as this wall: nothing of it shows
    ps = []
    for k in range(nb + 1):
        s = a + k * step
        if k == 0 or k == nb:
            s = min(max(s, a + 0.25), b - 0.25)
        ps.append(s)
        _obox(bm, c, t, n, s - .25, s + .25, 0, .3, zlow, he, M["WALL"])
        cnt += 1
        if big and he > 12.0 and zmin < he - 6.0 and 0 < k < nb:
            _pinnacle(bm, c[0] + t[0] * s + n[0] * .15, c[1] + t[1] * s + n[1] * .15, he, .6, .5, 2.0, M["WALL"], rot=rot)
    tiers = []
    z = max(zg + 1.2, zlow + 0.9)
    pitch = 5.0 if he - zg > 14 else 4.2
    while z + 3.2 < he - 1.4 and len(tiers) < 5:
        tiers.append(z)
        z += pitch
    for k in range(nb):
        s0, s1 = ps[k], ps[k + 1]
        sm = (s0 + s1) / 2
        half = (s1 - s0) / 2 - 0.62
        if half >= 0.35:
            for z0w in tiers:
                hw = 2.3 if z0w + 3.3 < he - 1.6 else 1.6
                _obox(bm, c, t, n, sm - half, sm + half, 0, .08, z0w, z0w + hw, M["WIN"])
                _otri(bm, c, t, n, sm, 2 * half, 0, .08, z0w + hw, min(1.2, half * 1.3), M["WIN"])
                _obox(bm, c, t, n, sm - .06, sm + .06, .08, .13, z0w, z0w + hw + .8, M["WALL"])
                _obox(bm, c, t, n, sm - half - .12, sm + half + .12, 0, .18, z0w - .18, z0w, M["WALL"])
        # string course under the eaves, per bay between the piers (never through them)
        if s1 - s0 > 1.2:
            _obox(bm, c, t, n, s0 + .3, s1 - .3, 0, .36, he - 1.15, he - .7, M["WALL"])
    return cnt


def palace(ms, M, mp, root):
    plan = json.load(open(os.path.join(root, "palace_plan.json")))
    th = math.radians(plan["theta_deg"])
    c_, s_ = math.cos(th), math.sin(th)

    def xy(u, v):
        return u * c_ + v * s_, -u * s_ + v * c_
    eu = (c_, -s_)
    ev = (s_, c_)
    bm = bmesh.new()
    nr = nd = 0
    for r in plan["rects"]:
        u0, u1, v0, v1 = r["u0"] + JOINT, r["u1"] - JOINT, r["v0"] + JOINT, r["v1"] - JOINT
        cx, cy = xy((u0 + u1) / 2, (v0 + v1) / 2)
        corners = [xy(u0, v0), xy(u1, v0), xy(u1, v1), xy(u0, v1)]
        zg = min(pf.gz(x, y) for x, y in corners + [(cx, cy)])
        short, long_ = min(u1 - u0, v1 - v0), max(u1 - u0, v1 - v0)
        htot = max(r["h"], 6.0)
        roof = r["roof"]
        if roof == "pyramidal" and short <= 16.0 and htot >= 20.0:
            kind = "pyramid"
            rise = min(float(r["roofh"] or 0.0) or 0.8 * short, 10.0)
        elif short >= 4.5:
            kind = "gable"
            rise = min(0.24 * short, 4.6)
        else:
            kind = "flat"
            rise = 0.0
        he = zg + max(htot - rise, 4.0)
        # gable ridge along the longer side: base[0]->base[1] must be the longer pair
        if (u1 - u0) >= (v1 - v0):
            base = corners
        else:
            base = [corners[1], corners[2], corners[3], corners[0]]
        solid(bm, base, zg - 0.6, he, kind, rise, M["WALL"], M["ROOF"])
        nr += 1
        # wall detail on the exposed stretches
        for side, segs in enumerate(r["edges"]):
            for (a, b, zmin) in segs:
                if side == 0:
                    O = xy(0, v0)
                    t, n = eu, (-ev[0], -ev[1])
                    ca = xy(a, v0)
                elif side == 1:
                    O = xy(0, v1)
                    t, n = eu, ev
                    ca = xy(a, v1)
                elif side == 2:
                    O = xy(u0, 0)
                    t, n = ev, (-eu[0], -eu[1])
                    ca = xy(u0, a)
                else:
                    O = xy(u1, 0)
                    t, n = ev, eu
                    ca = xy(u1, a)
                # clip to this rectangle's own span (the edge list is in raster cells, the rectangle is inset)
                lo = u0 if side in (0, 1) else v0
                hi = u1 if side in (0, 1) else v1
                a2, b2 = max(a, lo + 0.1), min(b, hi - 0.1)
                if b2 - a2 < 2.2:
                    continue
                if side in (0, 1):
                    c0 = xy(0, v0 if side == 0 else v1)
                    base_c = (c0[0], c0[1])
                    # `c` is the point of the wall line at s=0 along u
                else:
                    c0 = xy(u0 if side == 2 else u1, 0)
                    base_c = (c0[0], c0[1])
                nd += gothic_wall(bm, base_c, t, n, a2, b2, zg, zmin, he, M, th)
    pf.log("palace: %d wings as closed solids, %d wall piers with windows" % (nr, nd))
    pf.mesh_obj("Palace of Westminster wings", bm, ms)
    return nr


# ------------------------------------------------------------------ generic prisms
def prism(bm, poly, z0, ze, wall, rmat, roof="flat", rise=0.0, joint=0.0):
    """Closed prism on a convex-ish counter-clockwise polygon: flat lid, or a cone / pyramid to the centroid."""
    n = len(poly)
    cx = sum(p[0] for p in poly) / n
    cy = sum(p[1] for p in poly) / n
    pts = []
    for (x, y) in poly:
        dx, dy = cx - x, cy - y
        L = max(math.hypot(dx, dy), 1e-6)
        pts.append((x + dx / L * joint, y + dy / L * joint))
    P = [bm.verts.new((x, y, z0)) for x, y in pts]
    E = [bm.verts.new((x, y, ze)) for x, y in pts]
    F = []

    def mk(vs, mat):
        f = bm.faces.new(vs)
        f.material_index = mat
        F.append(f)
    mk(P[::-1], rmat)
    for i in range(n):
        j = (i + 1) % n
        mk([P[i], P[j], E[j], E[i]], wall)
    if roof == "flat":
        mk(E, rmat)
    else:
        T = bm.verts.new((cx, cy, ze + rise))
        for i in range(n):
            mk([E[i], E[(i + 1) % n], T], rmat)
    _recalc(bm, F)
    return pts


def lathe_at(bm, x, y, prof, seg, mat, cap_top=True, cap_bottom=False):
    rings = pf.lathe(bm, prof, seg=seg, mat=mat, cap_top=cap_top, cap_bottom=cap_bottom)
    for ring in rings:
        for v in ring:
            v.co.x += x
            v.co.y += y


def axis_wing(bm, M, x0, x1, y0, y1, top, kind, rise, details=None, ridge="x", wall=None, rmat=None, joint=JOINT, pin=True):
    """An axis-aligned wing: walls to `top - rise`, then a gable ('ridge' along x or y), a pyramid or a flat lid."""
    wall = M["WALL"] if wall is None else wall
    rmat = M["ROOF"] if rmat is None else rmat
    x0, x1, y0, y1 = x0 + joint, x1 - joint, y0 + joint, y1 - joint
    zg = min(pf.gz(x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), ((x0 + x1) / 2, (y0 + y1) / 2)))
    he = zg + top - rise
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    base = corners if ridge == "x" else [corners[1], corners[2], corners[3], corners[0]]
    solid(bm, base, zg - 0.6, he, kind, rise, wall, rmat)
    if details:
        for side, segs in details.items():
            for (a, b, zmin) in segs:
                if side == "S":
                    c, t, n = (0.0, y0), (1.0, 0.0), (0.0, -1.0)
                elif side == "N":
                    c, t, n = (0.0, y1), (1.0, 0.0), (0.0, 1.0)
                elif side == "W":
                    c, t, n = (x0, 0.0), (0.0, 1.0), (-1.0, 0.0)
                else:
                    c, t, n = (x1, 0.0), (0.0, 1.0), (1.0, 0.0)
                lo, hi = (x0, x1) if side in "SN" else (y0, y1)
                gothic_wall(bm, c, t, n, max(a, lo + 0.1), min(b, hi - 0.1), zg, zmin, he, M, 0.0, pin)
    return zg, he


# ------------------------------------------------------------------ Portcullis House
PC_OUTER = {"W": [(-53.8, 49.8), (-58.0, 47.2), (-55.7, 95.5), (-51.8, 93.0)],
            "S": [(11.4, 46.8), (13.7, 42.1), (-56.3, 45.3), (-53.8, 49.8)],
            "E": [(17.9, 92.1), (13.5, 89.9), (11.4, 46.8), (15.7, 43.7)],
            "N": [(13.5, 89.9), (-51.8, 93.0), (-53.8, 97.4), (16.4, 94.1)]}
PC_INNER = {"S": [(-45.5, 54.0), (4.1, 51.6), (0.0, 55.9), (-41.2, 57.8)],
            "W": [(-47.1, 85.0), (-43.2, 80.7), (-44.1, 61.0), (-48.4, 57.1)],
            "N": [(1.0, 81.7), (5.6, 85.6), (-43.9, 87.9), (-40.0, 83.6)],
            "E": [(3.9, 78.4), (3.0, 58.7), (7.2, 54.5), (8.5, 82.4)]}
PC_CORNERS = [[(-53.8, 49.8), (-58.0, 47.2), (-56.3, 45.3)], [(11.4, 46.8), (15.7, 43.7), (13.7, 42.1)],
              [(16.4, 94.1), (13.5, 89.9), (17.9, 92.1)], [(-55.7, 95.5), (-53.8, 97.4), (-51.8, 93.0)],
              [(-48.4, 57.1), (-45.5, 54.0), (-41.2, 57.8), (-44.1, 61.0)], [(4.1, 51.6), (7.2, 54.5), (3.0, 58.7), (0.0, 55.9)],
              [(8.5, 82.4), (3.9, 78.4), (1.0, 81.7), (5.6, 85.6)], [(-43.9, 87.9), (-40.0, 83.6), (-43.2, 80.7), (-47.1, 85.0)]]
PC_CHIMNEYS = [(-6.7, 49.9), (-21.0, 50.5), (-35.3, 51.2), (-51.2, 51.9), (-50.6, 64.2), (-50.0, 78.4), (-49.4, 90.6), (-33.6, 89.9),
               (-19.2, 89.2), (-4.8, 88.5), (11.0, 87.8), (10.4, 75.6), (9.7, 61.3), (9.1, 49.1)]


def _ccw(poly):
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    return poly if a > 0 else poly[::-1]


def portcullis(ms, M):
    """Portcullis House: two rings of bronze-framed windows between stone piers, grey zinc lids, an atrium roof in the
    middle and the 14 black ventilation chimneys with their flared hats, on the mapped footprints."""
    bm = bmesh.new()
    H = 30.0
    stripes = 0
    allp = list(PC_OUTER.values()) + list(PC_INNER.values())
    for poly in allp + PC_CORNERS:
        poly = _ccw(poly)
        zg = min(pf.gz(x, y) for x, y in poly)
        he = zg + H
        pts = prism(bm, poly, zg - 0.6, he, M["PCSTONE"], M["ZINC"], "flat", 0.0, joint=0.05)
    # facades: stone piers and bronze window bays on every long edge that is not a mitre joint
    for poly in allp:
        poly = _ccw(poly)
        n = len(poly)
        zg = min(pf.gz(x, y) for x, y in poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 10.0:
                continue
            t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            nn = (t[1], -t[0])
            nb = max(2, int(L / 3.1))
            step = (L - 1.0) / nb
            s0 = 0.5
            for k in range(nb + 1):
                s = s0 + k * step
                _obox(bm, a, t, nn, s - .35, s + .35, 0, .32, zg, zg + H, M["PCSTONE"])
            floors = 7
            fh = (H - 2.0) / floors
            for k in range(nb):
                sm = s0 + (k + .5) * step
                half = step / 2 - .45
                for fl in range(floors):
                    zb = zg + 1.2 + fl * fh
                    _obox(bm, a, t, nn, sm - half, sm + half, 0, .1, zb + .25, zb + fh - .35, M["WIN"])
                    _obox(bm, a, t, nn, sm - half - .1, sm + half + .1, 0, .14, zb + fh - .35, zb + fh - .15, M["BRONZE"])
                _obox(bm, a, t, nn, s0 + k * step + .3, s0 + (k + 1) * step - .3, 0, .22, zg + H - .5, zg + H, M["BRONZE"])
                stripes += 1
    # the atrium roof between the rings: a low glazed ridge in grey zinc
    ar = [(-39.3, 79.9), (-40.1, 61.6), (-0.5, 59.7), (0.4, 77.9)]
    zg = min(pf.gz(x, y) for x, y in ar)
    prism(bm, _ccw(ar), zg - 0.6, zg + 13.0, M["PCSTONE"], M["ZINC"], "flat", 0.0, joint=0.05)
    # chimneys: the mapped positions sit on the ring edge; stand them on the roof of the nearest outer or inner ring
    cent = []
    for poly in allp:
        poly = _ccw(poly)
        cx = sum(p[0] for p in poly) / 4
        cy = sum(p[1] for p in poly) / 4
        cent.append((cx, cy, poly))
    for (x, y) in PC_CHIMNEYS:
        cx, cy, poly = min(cent[:4], key=lambda c: min(math.hypot(x - p[0], y - p[1]) for p in c[2]))
        # pull the chimney to the middle of that ring's roof strip at the nearest point of its centre line
        best = None
        for (ox, oy, _) in [(cx, cy, None)]:
            pass
        a = poly[0]
        mids = [((poly[i][0] + poly[(i + 1) % 4][0]) / 2, (poly[i][1] + poly[(i + 1) % 4][1]) / 2) for i in range(4)]
        # the centre line joins the midpoints of the two short edges
        lens = [math.hypot(poly[(i + 1) % 4][0] - poly[i][0], poly[(i + 1) % 4][1] - poly[i][1]) for i in range(4)]
        sh = sorted(range(4), key=lambda i: lens[i])[:2]
        m0, m1 = mids[sh[0]], mids[sh[1]]
        dx, dy = m1[0] - m0[0], m1[1] - m0[1]
        L2 = dx * dx + dy * dy
        u = max(0.05, min(0.95, ((x - m0[0]) * dx + (y - m0[1]) * dy) / L2))
        px, py = m0[0] + dx * u, m0[1] + dy * u
        zg = min(pf.gz(p[0], p[1]) for p in poly)
        z = zg + H
        lathe_at(bm, px, py, [(2.0, z), (2.0, z + 3.4), (1.3, z + 3.9), (0.75, z + 4.4), (0.75, z + 7.0)], 12, M["BLACK"], cap_top=True)
    pf.log("palace: Portcullis House, %d facade bays, 14 chimneys" % stripes)
    pf.mesh_obj("Portcullis House", bm, ms)


# ------------------------------------------------------------------ Westminster Abbey
def abbey(ms, M):
    """The Abbey in pale stone: nave with aisles and a pitched roof, two west towers with corner pinnacles, the transept,
    the choir, the Henry VII chapel with its turrets and the chapter house."""
    bm = bmesh.new()
    A = {"WALL": M["ABBEY"], "WIN": M["WIN"], "ROOF": M["ROOF"]}
    AM = dict(M)
    AM["WALL"] = M["ABBEY"]
    nave_x0, nave_x1 = -262.0, -200.0
    # nave (clerestory above the aisle roofs), pitched slate roof along the nave
    axis_wing(bm, AM, nave_x0, nave_x1, -149.0, -131.0, 37.0, "gable", 6.5, ridge="x",
              details={"S": [(nave_x0 + 1, nave_x1 - 1, 18.5)], "N": [(nave_x0 + 1, nave_x1 - 1, 18.5)]}, wall=M["ABBEY"])
    for (ya, yb, side) in ((-131.0, -123.0, "N"), (-157.0, -149.0, "S")):
        axis_wing(bm, AM, nave_x0, nave_x1, ya, yb, 20.0, "gable", 2.2, ridge="x",
                  details={side: [(nave_x0 + 1, nave_x1 - 1, 0.0)]}, wall=M["ABBEY"])
    # west front block between the towers
    axis_wing(bm, AM, -272.0, nave_x0, -147.0, -133.0, 33.0, "gable", 7.5, ridge="x",
              details={"W": [(-146.0, -134.0, 0.0)]}, wall=M["ABBEY"])
    # the two west towers (68.5 m with their pinnacles), pale stone
    for (ya, yb) in ((-133.0, -123.0), (-157.0, -147.0)):
        det = {"W": [(ya, yb, 0.0)], "N" if ya > -140 else "S": [(-272.0, nave_x0, 0.0)]}
        if ya > -140:
            det["S"] = []
        zg, he = axis_wing(bm, AM, -272.0, nave_x0, ya, yb, 62.0, "flat", 0.0, details=det, wall=M["ABBEY"], pin=False)
        for sx, sy in ((-271.4, ya + 0.6), (-262.6, ya + 0.6), (-271.4, yb - 0.6), (-262.6, yb - 0.6)):
            _pinnacle(bm, sx, sy, he, 1.5, 2.4, 3.6, M["ABBEY"])
    # transept
    axis_wing(bm, AM, nave_x1, -172.0, -177.0, -111.0, 33.0, "gable", 7.0, ridge="y",
              details={"S": [(-199.0, -173.0, 0.0)], "N": [(-199.0, -173.0, 0.0)]}, wall=M["ABBEY"])
    # choir / sanctuary and its aisles
    axis_wing(bm, AM, -172.0, -150.0, -149.0, -131.0, 36.0, "gable", 6.5, ridge="x", wall=M["ABBEY"])
    for (ya, yb, side) in ((-131.0, -125.0, "N"), (-155.0, -149.0, "S")):
        axis_wing(bm, AM, -172.0, -150.0, ya, yb, 18.0, "gable", 1.8, ridge="x", details={side: [(-171.0, -151.0, 0.0)]}, wall=M["ABBEY"])
    # Henry VII chapel: a seven-sided apse with eight little turrets
    poly = [(-150.0, -151.0), (-136.0, -151.0), (-128.5, -146.0), (-126.0, -140.0), (-128.5, -134.0), (-136.0, -129.0), (-150.0, -129.0)]
    poly = _ccw(poly)
    zg = min(pf.gz(x, y) for x, y in poly)
    pts = prism(bm, poly, zg - 0.6, zg + 14.0, M["ABBEY"], M["ZINC"], "flat", 0.0, joint=0.05)
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 4.0 or (i == n - 1):
            continue
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        nn = (t[1], -t[0])
        gothic_wall(bm, (a[0], a[1]), t, nn, 0.3, L - 0.3, zg, 0.0, zg + 14.0, AM, 0.0, False)
    for (x, y) in poly[:-1]:
        lathe_at(bm, x * 0.97 + (-138.0) * 0.03, y * 0.97 + (-140.0) * 0.03, [(1.2, zg + 14.0), (1.2, zg + 16.0), (0.9, zg + 16.4), (0.08, zg + 19.0)], 8, M["ABBEY"], cap_top=True)
    # chapter house
    oc = [(-182.0 + 12.5 * math.cos(math.pi / 8 + k * math.pi / 4), -189.5 + 12.5 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    zg = min(pf.gz(x, y) for x, y in oc)
    prism(bm, oc, zg - 0.6, zg + 16.0, M["ABBEY"], M["ROOF"], "cone", 6.0, joint=0.05)
    pf.log("abbey: nave, aisles, west towers, transept, choir, Henry VII chapel, chapter house")
    pf.mesh_obj("Westminster Abbey", bm, ms)
