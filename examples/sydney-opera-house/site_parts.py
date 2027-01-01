"""The stone round the shells: panel joints, window bands, canopies, railings and outside stairs of the podium; the
broadwalk with its sea wall; the Monumental Steps' rails; lamps, bollards, umbrellas and people. Positions along the
west side were read off cc_38 (0.1367 m per pixel), the north ends off cc_17, the steps off cc_20. L is landmark.py's
namespace, set by its build()."""
import json, math, os
from mathutils import Vector
import pf_core as pf

L = None
GROUND = 0.10                      # the top of the paving
# Bennelong Point's shore (u, v) off the mapped harbour polygon, from the Circular Quay side round the tip to Farm Cove
SHORE = [(-140, -96), (-127, -91), (-118, -89), (-107, -87), (-98, -86), (-88, -86), (-44, -86), (-41, -85), (-39, -82), (-40, -79),
         (-44, -76), (-44, -73), (19, -73), (82, -73), (97, -73), (100, -70), (100, -60), (101, -53), (106, -46), (112, -35), (118, -22),
         (122, -8), (122, 1), (120, 20), (116, 31), (107, 42), (102, 46), (84, 55), (84, 59), (52, 59), (33, 50), (19, 50),
         (-62, 51), (-62, 54), (-79, 61), (-92, 66), (-106, 74), (-118, 83), (-137, 106)]
LAND = SHORE + [(-172, 66), (-172, -70), (-162, -104)]


def _q(bm, pts, mat, up=None):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index = mat
    if up is not None:
        f.normal_update()
        if f.normal.dot(up) < 0:
            f.normal_flip()


def _w(u, v, z):
    return L.to_world(u, v, z)


def _flat(bm, u0, v0, u1, v1, w, z, mat):
    """A painted band on the ground from (u0, v0) to (u1, v1)."""
    d = Vector((u1 - u0, v1 - v0))
    if d.length < 0.05:
        return
    n = Vector((-d.y, d.x)).normalized() * (w / 2)
    _q(bm, [_w(u0 - n.x, v0 - n.y, z), _w(u1 - n.x, v1 - n.y, z), _w(u1 + n.x, v1 + n.y, z), _w(u0 + n.x, v0 + n.y, z)], mat, Vector((0, 0, 1)))


def _edges(poly):
    """(a, b, outward normal, length) of every edge of a (u, v) polygon."""
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    sg = 1.0 if area > 0 else -1.0
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        d = b - a
        if d.length > 0.4:
            yield a, b, Vector((d.y, -d.x)).normalized() * sg, d.length


def _strip(bm, a, b, n, z0, z1, mat, proud=0.07):
    """A rectangle on the wall from a to b between z0 and z1, `proud` metres out of it."""
    a, b = a + n * proud, b + n * proud
    nw = _w(n.x, n.y, 0) - _w(0, 0, 0)
    _q(bm, [_w(a.x, a.y, z0), _w(b.x, b.y, z0), _w(b.x, b.y, z1), _w(a.x, a.y, z1)], mat, nw)


def _hood(bm, a, b, n, z, out, drop, mat):
    """A sloped canopy along a wall, from height z down to z - drop, `out` metres out."""
    p, q = a + n * out, b + n * out
    _q(bm, [_w(a.x, a.y, z), _w(b.x, b.y, z), _w(q.x, q.y, z - drop), _w(p.x, p.y, z - drop)], mat, Vector((0, 0, 1)))
    nw = _w(n.x, n.y, 0) - _w(0, 0, 0)
    _q(bm, [_w(p.x, p.y, z - drop), _w(q.x, q.y, z - drop), _w(q.x, q.y, z - drop - 0.22), _w(p.x, p.y, z - drop - 0.22)], mat, nw)


def _rail(bm, pts, z, h=1.05, step=2.4):
    """Posts and two rails along a run of (u, v) points at height z."""
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b)
        d = (b - a).length
        if d < 0.3:
            continue
        for k in range(int(d / step) + 1):
            p = a.lerp(b, k * step / d if d else 0)
            pf.beam(bm, _w(p.x, p.y, z), _w(p.x, p.y, z + h), 0.08, 0.08, L.POST)
        for dz, t in ((h, 0.09), (h * 0.55, 0.05)):
            pf.beam(bm, _w(a.x, a.y, z + dz), _w(b.x, b.y, z + dz), t, t, L.POST)


def _clad(bm, poly, z0, z1, skip=lambda a, b: False, step=1.7, coping=True):
    """The granite panels' joints and the coping along the top of a wall."""
    for a, b, n, d in _edges(poly):
        if skip(a, b):
            continue
        t = (b - a) / d
        k = max(1, int(round(d / step)))
        for i in range(k):
            p = a + t * (d * (i + 0.5) / k)
            _strip(bm, p - t * 0.045, p + t * 0.045, n, z0, z1, L.JOINT, 0.035)
        if coping:
            _strip(bm, a, b, n, z1 - 0.35, z1 + 0.02, L.CONC, 0.09)


def _side_v(poly, u, side):
    """The outermost v of the outline at u on one side (-1 west, +1 east)."""
    vs = []
    for i in range(len(poly)):
        (ua, va), (ub, vb) = poly[i], poly[(i + 1) % len(poly)]
        if (ua - u) * (ub - u) <= 0 and abs(ub - ua) > 1e-6:
            vs.append(va + (vb - va) * (u - ua) / (ub - ua))
    return None if not vs else (min(vs) if side < 0 else max(vs))


def _run(bm, poly, side, u0, u1, z0, z1, mat, proud=0.08, hood=0.0, hz=0.0, drop=0.6):
    """A band (and a canopy over it) along the west or east wall from u0 to u1, following the outline."""
    u = u0
    n = Vector((0.0, float(side)))
    while u < u1 - 0.1:
        w = min(u + 3.0, u1)
        va, vb = _side_v(poly, u + 0.01, side), _side_v(poly, w - 0.01, side)
        if va is not None and vb is not None and abs(va - vb) < 2.0:
            a, b = Vector((u, va)), Vector((w, vb))
            if z1 > z0:
                _strip(bm, a, b, n, z0, z1, mat, proud)
            if hood:
                _hood(bm, a, b, n, hz, hood, drop, L.AWNING)
        u = w


def podium(bm, cb, poly):
    south = lambda a, b: max(a.x, b.x) < -73.5                      # the steps cover the south face
    _clad(bm, poly, 0.1, L.Z_POD, south)
    for tier, top in L.BLOCKS:
        _clad(bm, tier, L.Z_POD, top)
    for side in (-1, 1):
        # the two long sides (cc_38): dark slits under the terrace, then the glazed ground floor with its columns and canopy
        for a, b in ((-44.0, -24.0), (-4.0, 25.5), (28.0, 38.0), (40.0, 50.0)):
            _run(bm, poly, side, a, b, 6.2, 7.0, L.DARK)
        _run(bm, poly, side, -30.0, 16.0, 0.15, 3.0, L.LIT, 0.08, hood=1.9, hz=4.1, drop=0.7)
        for i in range(16):
            u = -30.0 + i * 3.05
            v = _side_v(poly, u, side)
            if v is not None:
                pf.beam(bm, _w(u, v + side * 0.22, 0.1), _w(u, v + side * 0.22, 3.1), 0.32, 0.32, L.CONC)
        for a, b in ((26.5, 31.5), (67.5, 71.0), (-38.0, -34.0)):       # doors under small canopies
            _run(bm, poly, side, a, b, 0.15, 3.0, L.LIT, 0.09, hood=1.4, hz=3.7, drop=0.6)
        # the north end: window bands and canopies that carry round the front (cc_17)
        _run(bm, poly, side, 74.0, 95.0, 0.15, 2.5, L.LIT, 0.08, hood=1.8, hz=3.6, drop=0.8)
        _run(bm, poly, side, 74.0, 95.0, 7.0, 8.3, L.LIT, 0.08, hood=1.1, hz=9.4, drop=0.6)
        _run(bm, poly, side, -73.0, -45.0, 6.3, 7.1, L.DARK)
    # the north faces, all round the front
    for a, b, n, d in _edges(poly):
        if min(a.x, b.x) > 60 and n.x > 0.3:
            _strip(bm, a, b, n, 0.15, 2.5, L.LIT, 0.08)
            _strip(bm, a, b, n, 7.0, 8.3, L.LIT, 0.08)
            _hood(bm, a, b, n, 3.6, 1.8, 0.8, L.AWNING)
            _hood(bm, a, b, n, 9.4, 1.1, 0.6, L.AWNING)
    for tier, top in L.BLOCKS:
        for a, b, n, d in _edges(tier):
            if n.x > -0.3 and top > 14:
                z0 = L.Z_POD + (top - L.Z_POD) * (0.55 if top > 14 else 0.4)
                _strip(bm, a, b, n, z0, z0 + 1.1, L.LIT, 0.09)
        pts = [tuple(p) for p in tier] + [tuple(tier[0])]
        _rail(bm, pts, top)
    # the terrace rail on the podium's edge, and a lit strip under its coping
    for a, b, n, d in _edges(poly):
        if max(a.x, b.x) < -73.5:
            continue
        p, q = a - n * 0.25, b - n * 0.25
        _rail(bm, [tuple(p), tuple(q)], L.Z_POD)
    # the outside stair that climbs the long walls (cc_38: u 54 at the foot to u 79 at the top)
    for side in (-1, 1):
        n_st = 34
        pts = []
        for i in range(n_st + 1):
            u = 53.6 + 25.0 * i / n_st
            v = _side_v(poly, u, side)
            if v is None:
                continue
            z = 0.1 + (L.Z_POD - 0.1) * i / n_st
            c = _w(u, v + side * 0.9, (z + GROUND) / 2 + 0.05)
            pf.cube(bm, c, (1.7, 25.0 / n_st + 0.02, z - GROUND + 0.1), -L.A, L.GRANITE)
            pts.append((u, v + side * 1.75, z))
        for (u, v, z), (u2, v2, z2) in zip(pts, pts[1:]):
            pf.beam(bm, _w(u, v, z + 1.0), _w(u2, v2, z2 + 1.0), 0.12, 0.12, L.POST)
            pf.beam(bm, _w(u, v, z), _w(u, v, z + 1.0), 0.08, 0.08, L.POST)


def _inland(u, v):
    return L._inside(LAND, u, v)


def cliff_wall(bm):
    """The sandstone retaining wall at the south end of the forecourt, under the Botanic Garden (the Tarpeian cliff)."""
    u, h = -172.0, 9.5
    pf.extrude(bm, [tuple(_w(a, v, 0)[:2]) for a, v in ((u - 1.4, -102.0), (u, -102.0), (u, 66.0), (u - 1.4, 66.0))], 0.0, h, L.SEAWALL)
    for k in range(1, 8):
        _strip(bm, Vector((u, -102.0)), Vector((u, 66.0)), Vector((1, 0)), k * 1.2, k * 1.2 + 0.08, L.JOINT, 0.03)
    _strip(bm, Vector((u, -102.0)), Vector((u, 66.0)), Vector((1, 0)), h - 0.35, h, L.CONC, 0.06)
    for v in range(-102, 67, 6):
        _strip(bm, Vector((u, v - 0.25)), Vector((u, v + 0.25)), Vector((1, 0)), 0.1, h, L.CONC, 0.09)


def broadwalk(bm, mp, poly):
    """The paved point as one slab from under the water to the broadwalk level, so its edge is a vertical sea wall;
    joints and a coping on the wall, a rail, and the darker bands across the paving."""
    pf.extrude(bm, [tuple(_w(u, v, 0)[:2]) for u, v in LAND], -5.0, GROUND - 0.02, L.SEAWALL, cap=False)
    # the paved top, laid as one polygon
    _q(bm, [_w(u, v, GROUND) for u, v in LAND], L.PAVE, Vector((0, 0, 1)))
    for a, b in zip(SHORE, SHORE[1:]):
        a, b = Vector(a), Vector(b)
        d = (b - a).length
        if d < 0.3:
            continue
        t = (b - a) / d
        n = Vector((t.y, -t.x))
        if _inland(*((a + b) / 2 + n * 0.5)):
            n = -n
        _strip(bm, a, b, n, -0.4, GROUND, L.CONC, 0.18)
        _flat(bm, *(a + n * 0.09), *(b + n * 0.09), 0.22, GROUND + 0.004, L.CONC)
        _strip(bm, a, b, n, -3.05, -2.55, L.JOINT, 0.05)            # the dark tide line
        k = int(d / 2.4) + 1
        for i in range(k):
            p = a + t * (d * (i + 0.5) / k)
            _strip(bm, p - t * 0.06, p + t * 0.06, n, -3.0, -0.4, L.JOINT, 0.04)
        _rail(bm, [tuple(a - n * 0.35), tuple(b - n * 0.35)], GROUND)
    # paving bands every 7.5 m both ways, clear of the building and the steps
    free = lambda u, v: _inland(u, v) and _inland(u + 0.6, v) and _inland(u - 0.6, v) and _inland(u, v + 0.6) and _inland(u, v - 0.6) \
        and not L._inside(poly, u, v) and not (-92.0 < u < -73.0 and -49.0 < v < 39.0)

    def band(along_u, at, lo, hi, z):
        run, t = None, lo
        while t <= hi:
            u, v = (t, at) if along_u else (at, t)
            ok = t < hi and free(u, v)
            if ok and run is None:
                run = t
            if not ok and run is not None:
                if t - run > 2:
                    if along_u:
                        _flat(bm, run, at, t - 1.0, at, 0.38, z, L.BAND)
                    else:
                        _flat(bm, at, run, at, t - 1.0, 0.38, z, L.BAND)
                run = None
            t += 1.0
    for k in range(-14, 14):
        band(True, k * 7.5 + 2.0, -150.0, 125.0, GROUND + 0.012)
    for k in range(-20, 17):
        band(False, k * 7.5 - 4.0, -100.0, 110.0, GROUND + 0.018)


def steps(bm, u0, u1, va, vb):
    """Rails up the Monumental Steps, the stringer walls at both ends and the covered way under them (cc_20)."""
    rise = L.Z_POD - 0.08
    for v in (va + 0.4, -31.0, -14.0, 4.0, 21.0, vb - 0.4):
        pf.beam(bm, _w(u0, v, 1.1), _w(u1, v, L.Z_POD + 1.05), 0.14, 0.14, L.CONC if v in (va + 0.4, vb - 0.4) else L.POST)
        for i in range(8):
            t = i / 7
            u, z = u0 + (u1 - u0) * t, 0.08 + rise * t
            pf.beam(bm, _w(u, v, z), _w(u, v, z + 1.06), 0.09, 0.09, L.POST)
    for v, s in ((va, -1.0), (vb, 1.0)):
        a, b = _w(u0, v + s * 0.25, GROUND), _w(u1, v + s * 0.25, GROUND)
        _q(bm, [a, b, b + Vector((0, 0, L.Z_POD + 0.5)), a + Vector((0, 0, 0.6))], L.GRANITE, _w(0, s, 0) - _w(0, 0, 0))
        # the mouth of the vehicle concourse under the flight, with its flat canopy
        ua, ub, h = -80.5, -75.2, 4.2
        _q(bm, [_w(ua, v + s * 0.32, 0.1), _w(ub, v + s * 0.32, 0.1), _w(ub, v + s * 0.32, h), _w(ua, v + s * 0.32, h)], L.DARK, _w(0, s, 0) - _w(0, 0, 0))
        pf.cube(bm, _w((ua + ub) / 2, v + s * 1.8, h + 0.25), (3.2, ub - ua + 1.0, 0.35), -L.A, L.GRANITE)
        for u in (ua - 0.3, ub + 0.3):
            pf.beam(bm, _w(u, v + s * 3.1, 0.1), _w(u, v + s * 3.1, h + 0.1), 0.28, 0.28, L.POST)
    _rail(bm, [(u1 + 0.3, va), (u1 + 0.3, -40.0)], L.Z_POD)
    # every fourth riser's shadow as a fine line, so the flight reads as steps from the forecourt
    n = int(round((L.Z_POD - 0.08) / 0.152))
    rr, tt = (L.Z_POD - 0.08) / n, (u1 - u0) / n
    for k in range(2, n - 1, 3):
        u, z = u0 + k * tt, 0.08 + (k + 1) * rr
        _q(bm, [_w(u - 0.16, va, z - 0.085), _w(u - 0.16, vb, z - 0.085), _w(u - 0.02, vb, z + 0.04), _w(u - 0.02, va, z + 0.04)], L.JOINT, Vector((0, 0, 1)))


def _umbrella(bm, u, v, r=2.0, z=GROUND):
    pf.beam(bm, _w(u, v, z), _w(u, v, z + 3.08), 0.1, 0.1, L.POST)
    pf.beam(bm, _w(u - r, v, z + 2.35), _w(u + r, v, z + 2.35), 0.06, 0.06, L.POST)
    tip = _w(u, v, z + 3.1)
    ring = [_w(u + r * math.cos(k * math.pi / 3), v + r * math.sin(k * math.pi / 3), z + 2.35) for k in range(6)]
    for i in range(6):
        _q(bm, [ring[i], ring[(i + 1) % 6], tip], L.CANVAS, Vector((0, 0, 1)))
    # a table and two stools under it
    pf.cube(bm, _w(u + 0.7, v, z + 0.72), (0.9, 0.9, 0.08), -L.A, L.CONC)
    pf.beam(bm, _w(u + 0.7, v, z), _w(u + 0.7, v, z + 0.72), 0.12, 0.12, L.POST)
    for du in (-0.1, 1.5):
        pf.beam(bm, _w(u + du, v, z), _w(u + du, v, z + 0.48), 0.38, 0.38, L.POST)


def furniture(bm, mp, poly):
    """Globe lamps along the water, bollards across the forecourt, the Opera Bar's umbrellas on the lower concourse."""
    # lamps: every 11 m round the shore
    left = 4.0
    for a, b in zip(SHORE, SHORE[1:]):
        a, b = Vector(a), Vector(b)
        d = (b - a).length
        if d < 0.3:
            continue
        t = (b - a) / d
        n = Vector((-t.y, t.x))
        if not _inland(*((a + b) / 2 + n * 1.0)):
            n = -n
        while left < d:
            p = a + t * left + n * 2.0
            if not L._inside(poly, p.x, p.y):
                head = _w(p.x, p.y, GROUND + 4.1)
                pf.beam(bm, _w(p.x, p.y, GROUND), head, 0.17, 0.17, L.POST)
                L._ball(bm, head + Vector((0, 0, 0.34)), 0.38, L.GLOBE)
                pf.glow(head.x, head.y, head.z + 0.3, height=4.5, k=0.18)
            left += 11.0
        left -= d
    for row_u, va, vb in ((-101.0, -44.0, 34.0), (-133.0, -34.0, 30.0)):
        prev, v = None, va
        while v <= vb:
            if not -8.0 < v - (va + vb) / 2 < -2.0:
                top = _w(row_u, v, GROUND + 1.0)
                pf.beam(bm, _w(row_u, v, GROUND), top, 0.22, 0.22, L.POST)
                if prev is not None:
                    pf.beam(bm, prev, top, 0.05, 0.05, L.POST)
                prev = top
            else:
                prev = None
            v += 2.4
    for i in range(17):                                       # the Opera Bar, along the Circular Quay side
        u = -130.0 + i * 5.4
        if u < -45.0:
            _umbrella(bm, u, -80.0, 2.1)
            if i % 2:
                _umbrella(bm, u + 2.0, -73.5, 1.8)
    for u, v in ((-36, -63), (-20, -63), (80, -66), (88, -63), (-55, -64), (106, -30), (109, -20)):
        _umbrella(bm, u, v, 1.9)
    for u in range(-58, 66, 5):                               # low posts along the podium's foot
        v = _side_v(poly, u, -1)
        if v is not None and _inland(u, v - 4.0):
            pf.beam(bm, _w(u, v - 4.0, GROUND), _w(u, v - 4.0, GROUND + 0.95), 0.14, 0.14, L.POST)


def people(mp, u0, u1, va, vb):
    """The crowd: across the forecourt, up and down the steps, along the broadwalks and at the bar (cc_20, cc_41)."""
    w = lambda u, v, z=GROUND + 0.02: tuple(_w(u, v, z))
    for pts, n, width in (([(-97, -44), (-97, 36)], 38, 5.0), ([(-102, -30), (-120, -5), (-136, 24)], 26, 6.0),
                          ([(-96, 20), (-118, -34), (-112, -62)], 22, 4.0), ([(-140, -30), (-114, 8), (-95, 0)], 24, 5.0),
                          ([(-110, -64), (-60, -63), (-20, -66), (10, -66)], 40, 5.0), ([(12, -66), (60, -66), (92, -60)], 22, 4.0),
                          ([(-128, -77), (-48, -77)], 36, 3.0), ([(-100, 46), (-40, 49), (20, 49)], 14, 1.5),
                          ([(100, -45), (112, -12), (108, 30)], 14, 3.0)):
        pf.walk([w(u, v) for u, v in pts], people=n, width=width)
    for v, n in ((-40.0, 4), (-26.0, 8), (-8.0, 9), (10.0, 7), (29.0, 4)):
        pf.walk([w(u0 + 0.2, v, 0.5), w(u1 - 0.3, v + 3.0, L.Z_POD + 0.04)], people=n, width=2.5)
    pf.walk([w(-72.6, -40, L.Z_POD + 0.03), w(-72.6, 30, L.Z_POD + 0.03)], people=26, width=1.8)
    for u, v, face in ((-99, -12, 14), (-99.8, -10.8, 200), (-104, 6, 14), (-105, 7.5, 14), (-118, -18, 14), (-100, 27, 300),
                       (-93.5, -22, 180), (-93.5, -20.7, 170), (-116, 14, 40), (-133, -8, 14), (-96, -6, 14), (-95.5, -4.6, 200),
                       (-108, -30, 60), (-107, -29, 240), (-124, 12, 14), (-94, 14, 14)):
        pf.stand(*w(u, v), facing=face)
