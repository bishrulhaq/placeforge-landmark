"""The wings of Château Frontenac round the central tower (hotel.py). Every ridge, eave and wall line comes from the lidar planes
(data/planes.json); storeys, windows and stonework from the solved photos. Metres above sea level; the terrace deck is 56.0."""
import math
import os
import numpy as np
import pf_core as pf
from kit import *
import hotel
from hotel import T


# ------------------------------------------------------------------ small helpers
SHAFT = solid([T(-hotel.TL, -hotel.TW), T(hotel.TL, -hotel.TW), T(hotel.TL, hotel.TW), T(-hotel.TL, hotel.TW)], 50.0, 99.9)      # the central tower below its corbels

CORNER = solid([(2.2, -29.1), (4.0, -28.42), (3.45, -27.2), (1.6, -27.95)], 69.75, 84.0)      # the Mont-Carmel corner, which the round turret replaces


def inset(P, d):
    """A plan polygon (counter-clockwise) drawn in by d."""
    out = []
    for i in range(len(P)):
        (x0, y0), (x1, y1), (x2, y2) = P[i - 1], P[i], P[(i + 1) % len(P)]
        a, c = math.hypot(x1 - x0, y1 - y0), math.hypot(x2 - x1, y2 - y1)
        n0, n1 = ((y0 - y1) / a, (x1 - x0) / a), ((y1 - y2) / c, (x2 - x1) / c)
        k = d / (1 + n0[0] * n1[0] + n0[1] * n1[1])
        out.append((x1 + (n0[0] + n1[0]) * k, y1 + (n0[1] + n1[1]) * k))
    return out


def side(b, F, sg, s0, s1, h, d=0.0):
    """The long wall of a wing on its left (sg 1) or right (sg -1) side; W.at(s) turns a place along the ridge into the wall's u."""
    W = Wall(b, F(s1, h), F(s0, h), d) if sg > 0 else Wall(b, F(s0, -h), F(s1, -h), d)
    W.at = (lambda s: s1 - s) if sg > 0 else (lambda s: s - s0)
    return W


def rows(W, *rr):
    """rr = (sill z, height, [u or (u, w)], width, options)."""
    for z, h, cols, w, *kw in rr:
        W.windows(z, h, [(c if isinstance(c, tuple) else (c, w)) for c in cols], **(kw[0] if kw else {}))


def bands(W, *zz):
    for z0, z1, d, *m in zz:
        W.rect(0, W.L, z0, z1, -0.02, d, m[0] if m else "stone")


def broken(W, z0, z1, d, gaps, mat="stone"):
    """A band under the eaves that stops at the gables: gaps = [(place, width), ...]."""
    u = 0.0
    for c, w in sorted(gaps) + [(W.L, 0.0)]:
        if c - w / 2 > u + 0.05:
            W.rect(u, c - w / 2, z0, z1, -0.02, d, mat)
        u = max(u, c + w / 2)


def pipe(W, u, z0, z1):
    W.b.beam(W.p(u, z0, 0.12), W.p(u, z1, 0.12), 0.13, "gutter")
    W.rect(u - 0.17, u + 0.17, z1 - 0.1, z1 + 0.22, 0.0, 0.3, "gutter")


def pairs(us, g=0.72):
    return [u + k for u in us for k in (-g, g)]


def even(L, n, m=1.6):
    return [m + (L - 2 * m) * k / max(1, n - 1) for k in range(n)]


def hats(R, sg, items, w=1.3, h=1.6, hat=1.75, **kw):
    for s, t in items:
        R.lucarne(sg, s, t, w, h, hat, **kw)


def gable(b, W, R, u, w, z0, z1, zp, rr, **kw):
    kw.setdefault("fin", 0.9)
    kw.setdefault("d", 0.06)
    k = R.T if R else 1.2
    ze = R.ze if R else z0
    if any(r[0] < ze - 0.3 for r in rr):                      # a gable that starts on the wall: its glass has to stand before the brick
        kw["d"] = max(kw["d"], 0.2)
        rr = [(z, h, cc, dict(o[0] if o else {}, depth=0.15)) for z, h, cc, *o in rr]
    gablet(b, W, u, w, z0, z1, zp, None, max(1.2, (zp - ze) / k), rows=rr, niche=False, **kw)


def pair(u, z, h, w=0.92, g=0.60, **kw):
    return (z, h, [(u - g, w), (u + g, w)], kw)


def slab(V, out, th, mat):
    """Sides and back of a free-standing gable whose front was cut with real openings."""
    V.prism(out, -th, 0.0, mat, front=False)
    c = [Vector((*p, 0)) for p in out]
    for t in tessellate_polygon([c]):
        A, C, D = (out[k] for k in t)
        if (C[0] - A[0]) * (D[1] - A[1]) - (D[0] - A[0]) * (C[1] - A[1]) > 0:
            C, D = D, C
        V.b.f([V.p(*q, -th) for q in (A, C, D)], mat)


def crow(b, W, R, u, w, z0, z1, w1, w2, z2, zp, low, top, mat="stone", rmat="cop", steps=3):
    """A crow-stepped stone dormer: a pair of windows below, one arched light above, steps up to a small gable."""
    V = Wall(b, W.xy(u - w / 2, 0.10), W.xy(u + w / 2, 0.10))
    m = w / 2
    rows(V, (low[0], low[1], [m - 0.68, m + 0.68], 1.0), (top[0], top[1], [m], 1.0, {"arch": True}))
    L = [(w, z0), (w, z1)]
    for k in range(steps):
        x = m + (w1 + (w2 - w1) * k / max(1, steps - 1)) / 2
        L += [(x, z1 + (z2 - z1) * k / steps), (x, z1 + (z2 - z1) * (k + 1) / steps)]
    out = [(0, z0)] + L + [(m, zp)] + [(w - x, z) for x, z in L[::-1][:-1]]
    out = [p for i, p in enumerate(out) if abs(p[0] - out[i - 1][0]) + abs(p[1] - out[i - 1][1]) > 1e-4]
    V.cut(z0, zp, mat, outline=out)
    slab(V, out, 0.5, mat)
    V.rect(-0.1, w + 0.1, z1 - 0.28, z1, -0.4, 0.14, mat)
    for x, z in ((0.16, z1), (w - 0.16, z1), (m - w1 / 2 + 0.16, z1 + (z2 - z1) / steps), (m + w1 / 2 - 0.16, z1 + (z2 - z1) / steps)):
        acorn(b, V.xy(x, -0.22), z, 0.85, 0.15, mat)
    acorn(b, V.xy(m, -0.22), zp - 0.05, 1.15, 0.17, mat)
    # the little copper roof that runs back into the slope
    zr, zq = z2 - 0.25, z1 - 0.1
    k = R.T
    bk = (zr - R.ze) / k
    r0, r1 = V.p(m, zr, -0.4), V.p(m, zr, -bk)
    for x, sg in ((0.15, 1), (w - 0.15, -1)):
        p0, p1 = V.p(x, zq, -0.4), V.p(x, zq, -bk)
        slope(b, *((p1, p0, r0, r1) if sg > 0 else (p0, p1, r1, r0)), mat=rmat, thick=0.08, rib=0.6, lip=False)
    for x in (0.0, w):
        q = [V.p(x, z0, -0.4), V.p(x, z1, -0.4), V.p(x, z1, -(z1 - R.ze) / k - 0.3), V.p(x, z0, -0.5)]
        b.f(q if not x else q[::-1], mat)


def drum(b, c, r, z0, z1, mat, zs, h, groups, w, a0=-180.0, a1=180.0, step=6.0, trim="stone", **kw):
    """A storey of a round tower: groups = lists of angles; lights in a group share one stone frame with mullions."""
    ring(b, c, r, z0, z1, mat, [(a, w, zs, h, dict(kw)) for g in groups for a in g], step=step, a0=a0, a1=a1, depth=0.28)
    ha = math.degrees(math.asin(min(0.99, w / 2 / r)))
    if not trim:
        return
    for g in groups:
        g = sorted(g)
        lo, hi = g[0] - ha, g[-1] + ha
        ring_quoins(b, c, r, lo, w, zs, zs + h, -1, trim)
        ring_quoins(b, c, r, hi, w, zs, zs + h, 1, trim)
        for p, q in zip(g, g[1:]):
            m, half = (p + q) / 2, (q - p) / 2 - ha
            if half > 0.05:
                b.arc_block(c, math.radians(m), math.radians(half), clear(r, math.radians(half)), r + 0.05, zs, zs + h, trim)
        n = max(1, int((hi - lo) / 11))
        ex = math.degrees(0.3 / r)
        for k in range(n):
            x0, x1 = lo - ex + (hi - lo + 2 * ex) * k / n, lo - ex + (hi - lo + 2 * ex) * (k + 1) / n
            for zz0, zz1, d in ((zs + h, zs + h + 0.26, 0.06), (zs - 0.18, zs, 0.11)):
                b.arc_block(c, math.radians((x0 + x1) / 2), math.radians((x1 - x0) / 2), clear(r, math.radians((x1 - x0) / 2)), r + d, zz0, zz1, trim)


def clear(r, half):
    """Radius of a chord of the given half angle that just clears a round wall of radius r."""
    return (r + 0.002) / math.cos(half)


def hoop(b, c, r, z0, z1, d, mat="stone", seg=36):
    q = clear(r, PI / seg)
    b.lathe(c, [(q, z0), (r + d, z0), (r + d, z1), (q, z1)], mat, seg)


def cone_hat(b, c, rz, ang, z, w=1.15, h=1.6, hat=1.9, mat="cop", win=True):
    """A spiked copper dormer on a round roof; rz(z) = the roof's radius at a height."""
    a = math.radians(ang)
    r = rz(z)
    n, t = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    P = lambda k: (c[0] + n[0] * r + t[0] * k * w / 2, c[1] + n[1] * r + t[1] * k * w / 2)
    lucarne(b, P(-1), P(1), z, z + h, r - rz(z + h) + 0.25, hat, mat, win)


def bell(b, c, prof, mat="cop", seg=48, spike=0.0):
    """A round roof on a surveyed profile [(radius, z)] from the eave up; returns its radius as a function of height."""
    r0, z0 = prof[0]
    b.lathe(c, [(r0, z0 - 0.14)] + prof, mat, seg, cap_bot=True)
    for k in range(seg):
        ca, sa = math.cos(2 * PI * k / seg), math.sin(2 * PI * k / seg)
        q = [(c[0] + (x + 0.03) * ca, c[1] + (x + 0.03) * sa, z) for x, z in prof]
        for i, (p0, p1) in enumerate(zip(q, q[1:])):
            if prof[i + 1][0] * 2 * PI / seg > 0.10 or k % 2 == 0:
                seam(b, p0, p1, (ca, sa, 0.4), mat + "_d")
    if spike:
        b.spike(c, prof[-1][1] - 0.1, spike, mat + "_d", r=0.09)

    def rz(z):
        for (ra, za), (rb, zb) in zip(prof, prof[1:]):
            if za <= z <= zb:
                return ra + (rb - ra) * (z - za) / (zb - za)
        return prof[-1][0] if z > z0 else r0
    return rz


def turret(b, c, r, z0, z1, ztip, levels, mat="stone", foot=2.2, a=(0.0,), w=0.62, rmat="cop", spike=2.0, seg=18, low=None, step=20):
    """A round corner turret on a corbelled foot: levels = [(sill, height)], windows at the angles a."""
    if low:
        b.lathe(c, [(r * 0.85, low), (r * 0.85, z0 - foot + 0.1)], mat, seg)
    if low:
        b.lathe(c, [(r * 0.85, z0 - foot), (r * 0.9, z0 - foot * 0.55), (r * 0.82, z0 - foot * 0.3), (r + 0.08, z0 - 0.12), (r + 0.08, z0 + 0.06), (r, z0 + 0.1)], "stone", seg)
    else:                                                     # a corbel in three rolls
        b.lathe(c, [(q, z0 - foot * k) for q, k in ((0.16, 1.0), (r * 0.42, 0.90), (r * 0.50, 0.74), (r * 0.58, 0.72), (r * 0.70, 0.56), (r * 0.74, 0.46), (r * 0.82, 0.44), (r * 0.93, 0.28), (r * 0.95, 0.2))]
                + [(r + 0.05, z0 - foot * 0.17), (r + 0.08, z0 - 0.08), (r + 0.08, z0 + 0.06), (r, z0 + 0.1)], "stone", seg)
    zz = [z0 + 0.1] + [(p[0] + p[1] + q[0]) / 2 for p, q in zip(levels, levels[1:])] + [z1]
    norm = lambda x: (x + 180) % 360 - 180
    for (zs, h), za, zb in zip(levels, zz, zz[1:]):
        ring(b, c, r, za, zb, mat, [(norm(x), w, zs, h, {"blinds": 0.4}) for x in a], step=step, depth=0.2)
        hoop(b, c, r, zs - 0.2, zs - 0.02, 0.06, "stone", seg)
    if not levels:
        b.lathe(c, [(r, z0 + 0.1), (r, z1)], mat, seg)
    hoop(b, c, r, z1 - 0.32, z1, 0.12, "stone", seg)
    b.cone(c, r, z1 + 0.05, ztip, rmat, seg=seg, bell=0.12, eave=0.24, spike=spike)


def flat(b, pts, z, mat="flat", par=0.0, w=0.4, pmat="stone"):
    """A flat roof; par = height of the parapet round it."""
    b.poly_prism(pts, z - 0.25, z, mat)
    if par:
        q = pts if pf.signed_area(pts) > 0 else pts[::-1]
        for i in range(len(q)):
            W = Wall(b, q[i], q[(i + 1) % len(q)])
            W.rect(0, W.L, z - 0.1, z + par, -w, 0.04, pmat)


def tunnel(b, F, s, w, t0, t1, z0, z1, h, rise, mat="vault", n=10):
    """The vault of a carriage way through a wing: from t0 (floor z0) to t1 (floor z1)."""
    A = arch_poly(0, 0, w, h, rise, n=n)[1:]
    A = A + [(-w / 2, 0)]
    for (x0, y0), (x1, y1) in zip(A, A[1:]):
        b.f([(*F(s + x0, t0), z0 + y0), (*F(s + x0, t1), z1 + y0), (*F(s + x1, t1), z1 + y1), (*F(s + x1, t0), z0 + y1)][::1 if t1 > t0 else -1], mat)
    for k in (0.3, 0.7):                                       # lamps under the crown
        t, z = t0 + (t1 - t0) * k, z0 + (z1 - z0) * k + h - 0.35
        b.lathe(F(s, t), [(0.05, z - 0.45), (0.2, z - 0.3), (0.2, z), (0.03, z + 0.3)], "lit", 8)


def chimney(b, c, size, rot, z0, z1, mat="brick", pots=0):
    """A brick stack with stone stripes and a dark metal cap (cc_31); pots where a photo shows them."""
    b.box((*c, z0), (size[0], size[1], z1 - z0 - 0.3), rot, mat)
    for z, h in ((z1 - 0.95, 0.24), (z1 - 1.5, 0.2), (z1 - 2.9, 0.22)):
        if z > z0:
            b.box((*c, z), (size[0] + 0.14, size[1] + 0.14, h), rot, "stone", bottom=True)
    b.box((*c, z1 - 0.32), (size[0] + 0.2, size[1] + 0.2, 0.32), rot, "gutter", bottom=True)
    ca, sa = math.cos(rot), math.sin(rot)
    for k in range(pots):
        x = (k - (pots - 1) / 2) * size[0] / pots
        b.lathe((c[0] + x * ca, c[1] + x * sa), [(0.17, z1 - 0.02), (0.14, z1 + 0.55)], "louvre", 8, cap_top=True)


def pyramid(b, c, half, rot, z0, z1, mat="cop", eave=0.35, spike=2.2, rib=0.6):
    """A steep four-sided roof on a square tower."""
    F = fr(c, math.degrees(rot))
    h = half + eave
    P = [F(-h, -h), F(h, -h), F(h, h), F(-h, h)]
    for i in range(4):
        slope(b, (*P[i], z0), (*P[(i + 1) % 4], z0), (*c, z1), (*c, z1), mat=mat, thick=0.12, rib=rib)
        b.beam((*P[i], z0), (*c, z1), 0.15, mat + "_d")
        b.beam((*P[i], z0 - 0.12), (*P[(i + 1) % 4], z0 - 0.12), 0.18, "gutter")
    b.spike(c, z1 - 0.15, spike, mat + "_d", r=0.10)


# ------------------------------------------------------------------ the 1893 river side
def riverview():
    """Riverview wing: the low east front over the terrace gallery."""
    b = B("Frontenac Riverview wing")
    F = fr((36.0, 1.7), 89.4)
    ct, rt, ht = (30.0, 28.7), math.radians(26.4), 3.15       # the stair tower on the court side stands through the wing
    G = fr(ct, 26.4)
    q0, q1 = ht - 0.62, ht + 0.07                              # its toothed corner stones stand a little proud of the walls
    toes = [solid([G(i * x, j * y) for x, y in ((q0, q0), (q1, q0), (q1, q1), (q0, q1))], 73.9, 84.8) for i in (-1, 1) for j in (-1, 1)]
    with b.trimmed(tube((42.5, 1.2), 1.302, 70.1, 74.85), tube((42.5, 1.2), 1.07, 60.0, 68.5), solid([G(-ht, -ht), G(ht, -ht), G(ht, ht), G(-ht, ht)], 60.05, 89.4), *toes):
        R = Roof(b, F, 6.5, 36.0, 83.12, 74.28, 49.3, hip0=49.3)
        W = Wall(b, (43.6, 0.6), (43.6, 30.4))
        top = [(3.6, 1.15), (7.2, 1.1), (8.75, 1.1), (16.25, 1.0), (17.65, 1.0), (19.05, 1.0), (20.45, 1.0), (23.5, 1.1), (25.3, 1.05), (26.7, 1.05), (28.55, 1.0)]
        mid = [3.6, 7.2, 8.75, 16.9, 18.45, 20.0, 24.5, 26.05, 27.65]
        rows(W, (72.05, 1.35, top, 1.1, {"sill": False}), (68.3, 1.95, mid, 1.1), (65.25, 1.85, mid, 1.1))
        W.cut(55.0, 73.74, "brick_g", zones=[(56, "ashlar"), (64.9, "brick_g"), (67.2, "brick_p"), (68.1, "brick_g"), (70.6, "brick_p"), (71.9, "brick_g")])
        bands(W, (64.6, 65.05, 0.12), (67.38, 67.55, 0.05), (68.0, 68.12, 0.06), (70.55, 70.95, 0.06), (71.84, 72.03, 0.10), (73.72, 74.05, 0.10), (74.05, 74.3, 0.22, "stone_d"))
        W.corbels(73.4, 73.716, 0.0, 0.12, 0.5, "stone", frac=0.5)
        W.quoins(0, 65.0, 73.6, 1)
        for u in (2.5, 14.8):
            pipe(W, u, 64.8, 73.8)
        # the round oriel in the middle of the front
        body = solid([(28.3, 0.6), (43.6, 0.6), (43.6, 30.4), (28.3, 30.4)], 50.0, 74.2)
        o = W.xy(12.45, -0.35)
        with b.trimmed(body):
            b.lathe(o, [(0.4, 62.9), (1.1, 63.6), (1.55, 64.1), (1.68, 64.3)], "stone", 20)
            for z0, z1, zs, h in ((64.3, 67.7, 65.35, 1.75), (67.7, 70.8, 68.4, 1.8)):
                drum(b, o, 1.6, z0, z1, "brick_g", zs, h, [[-48, 0, 48]], 0.82, -90, 90, step=14)
                hoop(b, o, 1.6, z1 - 0.2, z1, 0.08, seg=24)
            b.lathe(o, [(1.6, 70.8), (1.6, 71.55), (1.78, 71.6), (1.78, 71.8), (0.7, 72.35), (0.0, 72.6)], ["stone", "stone", "stone", "cop", "cop"], 24)
        for s in (11.3, 21.1):
            u = s + 1.1
            gable(b, W, R, u, 3.0, 74.2, 77.6, 80.2, [pair(u, 75.4, 1.5)])
        R.eave(-1, [(11.3, 3.1), (21.1, 3.1)], s1=28.3)
        hats(R, -1, [(s, 4.05) for s in (7.6, 14.4, 18.1, 23.9)] + [(s, 6.95) for s in (4.1, 16.1, 25.5)])
        # court side
        Wc = side(b, F, 1, -1.1, 27.0, 7.6)
        cc = [2.2, 5.4, 9.0, 12.4, 16.0, 19.4, 23.0]
        rows(Wc, *[(z, 1.75, [Wc.at(s) for s in cc], 1.1) for z in (71.9, 68.3, 64.7, 61.0)])
        Wc.cut(56.0, 73.74, "brick_b", zones=[(58, "ashlar"), (60.2, "brick_b")])
        bands(Wc, (73.38, 73.735, 0.12), (67.4, 67.65, 0.06))      # its top just under the eave
        gable(b, Wc, R, Wc.at(11.4), 3.0, 74.2, 77.6, 80.2, [pair(Wc.at(11.4), 75.4, 1.5)])
        R.eave(1, [(11.4, 3.1)], s1=26.0)
        hats(R, 1, [(s, 4.15) for s in (8.4, 14.4, 17.5)] + [(s, 7.05) for s in (3.3, 6.6, 15.7, 19.4)])
        S = Wall(b, (28.3, 0.6), (43.6, 0.6))
        rows(S, (72.05, 1.35, [12.6], 1.0), (68.3, 1.95, [12.6], 1.0), (65.25, 1.85, [12.6], 1.0))
        S.cut(55.0, 73.74, "brick_g", zones=[(56, "ashlar"), (64.9, "brick_g"), (67.2, "brick_p"), (68.1, "brick_g"), (70.6, "brick_p"), (71.9, "brick_g")])
        bands(S, (64.6, 65.05, 0.12), (68.0, 68.12, 0.06), (70.55, 70.95, 0.06), (73.72, 74.3, 0.14))
        R.hip_eave(0)
    with b.trimmed(body):
        turret(b, (42.5, 1.2), 1.3, 70.0, 74.8, 81.5, [(71.4, 1.5)], a=(-95, -45, 5), w=0.6, low=60.0, foot=1.6)
    # stair tower on the court side: brick panels between stone corners, small windows breaking the eaves (cc_31, lidar cone)
    for p, q in ((G(-ht, -ht), G(ht, -ht)), (G(ht, -ht), G(ht, ht)), (G(ht, ht), G(-ht, ht)), (G(-ht, ht), G(-ht, -ht))):
        E = Wall(b, p, q)
        rows(E, (85.25, 1.75, [2.75, 3.75], 0.34, {"trim": False, "blinds": 0}), (81.4, 1.6, [ht], 1.0), (77.0, 1.6, [ht], 1.0))
        E.cut(60.0, 89.4, "brick", zones=[(84.7, "brick")])
        bands(E, (84.7, 85.0, 0.07), (87.35, 87.6, 0.05), (87.6, 88.1, 0.12), (89.0, 89.45, 0.10))
        for u0, u1 in ((0.0, 0.62), (E.L - 0.62, E.L)):
            E.rect(u0, u1, 84.95, 87.4, -0.02, 0.07, "stone")
        for u, k in ((0, 1), (E.L, -1)):
            E.quoins(u, 88.1, 89.0, k, course=0.45)
            E.quoins(u, 74.0, 84.7, k, course=0.5)
        a, d = ht - 0.42, ht + 0.42
        E.rect(a - 0.16, d + 0.16, 88.7, 90.3, 0.0, 0.10, "stone")
        E.plate(a, d, 88.85, 90.2, 0.12, "pane")
        E.plate(a, d, 89.5, 89.58, 0.14, "sash")
        E.rect(a - 0.3, d + 0.3, 90.3, 90.45, -0.9, 0.2, "cop")
        lucarne(b, E.xy(a - 0.1, 0.02), E.xy(d + 0.1, 0.02), 89.6, 90.4, 0.9, 1.5, "cop", False)
    pyramid(b, ct, ht, rt, 89.45, 97.95, eave=0.42, spike=2.0)
    return b.done()


def round_tower():
    """The big round tower at the north-east corner, the hotel's prow over the Champlain monument."""
    b = B("Frontenac round tower")
    C, r = (40.4, 36.9), 7.5
    A0, A1 = -80.0, 122.0
    ra = math.radians
    drum(b, C, 7.8, 54.8, 60.0, "ashlar", 56.0, 2.55, [[11.4], [26.5], [41.5]], 1.45, A0, A1, arch=0.25, door=True)
    drum(b, C, 7.8, 60.0, 60.3, "stone", 60.1, 0.1, [], 1, A0, A1)
    b.lathe(C, [(clear(7.8, ra(101 / 48)), 60.0), (8.0, 60.05), (8.0, 60.25), (clear(r, ra(101 / 48)), 60.42)], "stone", 48, a0=ra(A0), a1=ra(A1))
    five, pr = [4.4, 15.1, 26.5, 37.5, 48.5], [[-42.5, -32.0], [84.0, 94.0]]
    drum(b, C, r, 60.3, 64.4, "brick_g", 60.65, 2.65, [five] + pr, 1.12, A0, A1, transom=0.68)
    drum(b, C, r, 64.4, 68.9, "brick_g", 65.3, 2.5, [five] + pr, 1.12, A0, A1, transom=0.68)
    drum(b, C, r, 68.9, 72.6, "brick_p", 69.9, 1.65, [[4.4, 15.1], [36.4, 47.8]] + pr, 1.12, A0, A1)
    drum(b, C, r, 72.6, 75.2, "brick_g", 73.6, 1.3, [[-1.0, 10.0], [21.0, 32.0], [43.0, 54.0]] + pr, 1.05, A0, A1, sill=None) if False else \
        drum(b, C, r, 72.6, 75.2, "brick_g", 73.6, 1.3, [[-1.0, 10.0], [21.0, 32.0], [43.0, 54.0]] + pr, 1.05, A0, A1)
    for z0, z1, d, m in ((63.75, 64.0, 0.08, "stone"), (64.35, 64.55, 0.06, "stone"), (68.55, 68.75, 0.06, "stone"), (69.35, 69.62, 0.10, "stone"), (72.3, 72.75, 0.08, "stone")):
        q = clear(r, ra((A1 - A0) / 96))
        b.lathe(C, [(q, z0), (r + d, z0), (r + d, z1), (q, z1)], m, 48, a0=ra(A0), a1=ra(A1))
    b.corbels(C, r, 8.2, 75.2, 76.35, 46, "stone", frac=0.55, a0=ra(A0), a1=ra(A1))
    b.lathe(C, [(clear(r, ra(101 / 48)), 75.2), (clear(r, ra(101 / 48)), 76.33), (8.2, 76.33)], "stone_d", 48, a0=ra(A0), a1=ra(A1))
    tri = [[x - 9, x, x + 9] for x in (-34.0, 26.5, 87.0)] + [[-3.7], [56.5], [117.0]]
    drum(b, C, 8.2, 76.35, 79.5, "stone", 77.2, 1.75, tri, 1.0, A0, A1 + 2, trim=None)
    b.lathe(C, [(clear(8.2, ra(101 / 48)), 76.75), (8.3, 76.8), (8.3, 77.0), (clear(8.2, ra(101 / 48)), 77.05)], "stone_d", 48, a0=ra(A0), a1=ra(A1))
    b.lathe(C, [(clear(8.2, ra(101 / 48)), 79.1), (8.42, 79.2), (8.42, 79.5)], "stone", 48, a0=ra(A0), a1=ra(A1))
    top = (40.76, 36.96)
    rz = bell(b, top, [(8.7, 79.5), (7.4, 80.7), (6.75, 81.9), (6.05, 83.4), (4.15, 86.6), (2.1, 90.4), (0.95, 92.8), (0.12, 95.6)], seg=48)
    b.lathe(top, [(0.34, 94.6), (0.24, 95.7), (0.24, 95.9), (0.36, 96.0), (0.36, 96.12), (0.16, 96.2), (0.22, 96.38), (0.25, 96.7), (0.15, 96.95), (0.2, 97.0), (0.07, 97.4), (0.13, 97.45),
                  (0.13, 97.55), (0.055, 97.62), (0.05, 99.46), (0.09, 99.48), (0.09, 99.56), (0.04, 99.58), (0.04, 100.06), (0.09, 100.08), (0.09, 100.18), (0.04, 100.22), (0.03, 100.55), (0.09, 100.62),
                  (0.03, 100.7), (0.012, 101.4)], "cop_d", 10)
    for k in (-1, 1):                                        # the urn's two handles (cc_20)
        h = [(0.2, 96.95), (0.34, 97.0), (0.41, 96.85), (0.36, 96.62), (0.17, 96.35)]
        for (x0, z0), (x1, z1) in zip(h, h[1:]):
            q = lambda x, z: (top[0] + 0.45 * k * x, top[1] - 0.89 * k * x, z)
            b.beam(q(x0, z0), q(x1, z1), 0.035, "iron")
    for a in (-33.5, 26.5, 86.5, 146.5):
        cone_hat(b, top, rz, a, 80.35, 1.6, 2.7, 2.1)
    for a in (-3.5, 56.5, 116.5):
        cone_hat(b, top, rz, a, 84.0, 1.25, 1.75, 1.9)
    # small lamps by the terrace doors
    for a in (3.5, 19.0, 34.0, 49.5):
        p = (C[0] + 8.0 * math.cos(ra(a)), C[1] + 8.0 * math.sin(ra(a)))
        b.lathe(p, [(0.05, 58.6), (0.16, 58.8), (0.16, 59.15), (0.05, 59.35)], "lit", 6)
    return b.done()


def north_east():
    """The wing between the round tower and the north corner: an arcade under the eaves."""
    b = B("Frontenac north-east wing")
    F = fr((13.1, 54.0), -39.5)
    R = Roof(b, F, 1.3, 28.9, 88.47, 79.6, 49.4, hip0=68.0, hip1=49.4)
    W = Wall(b, (37.6, 44.0), (19.9, 58.0))
    at = lambda s: 25.25 - s                                   # wall places measured in cc_38 and cc_40
    five = [2.6, 6.5, 7.86, 10.95, 12.4, 15.45, 16.87, 20.8]
    rows(W, (77.6, 1.5, [2.05, 7.9, 15.45, 21.55], 0.95, {"sill": False}),
         (73.9, 1.5, [1.8 + 1.64 * k for k in range(13)], 1.04, {"trim": False, "arch": True}),
         (61.85, 1.95, [20.8], 1.15, {"transom": 0.66}),
         (70.3, 1.7, five, 1.08), (65.7, 2.5, five, 1.08, {"transom": 0.66}))
    for z in (66.3, 70.5):                                    # two blind stone panels
        W.rect(18.35, 18.95, z, z + 1.35, -0.02, 0.05, "stone")
        W.rect(18.5, 18.8, z + 0.15, z + 1.2, 0.04, 0.055, "brick")
    W.cut(55.0, 79.6, "ashlar", zones=[(56, "ashlar"), (61.4, "brick"), (69.3, "brick_y"), (73.0, "stone"), (77.3, "brick_r")])
    bands(W, (61.05, 61.4, 0.12), (64.5, 64.8, 0.08), (68.95, 69.2, 0.06), (69.6, 69.85, 0.08), (72.35, 72.6, 0.07), (73.3, 73.6, 0.24), (76.55, 76.85, 0.14), (77.2, 77.45, 0.08))
    broken(W, 79.15, 79.6, 0.26, [(at(13.6), 3.7), (at(6.8), 2.1), (at(20.5), 2.1)])
    W.corbels(72.85, 73.32, 0.0, 0.2, 0.52, "stone", frac=0.5)
    for u0, u1 in ((0.0, 3.6), (5.9, 9.7), (13.6, 17.3), (19.6, W.L)):
        W.corbels(78.98, 79.2, 0.0, 0.2, 0.45, "stone", u0, u1, 0.5)
    for k in range(14):                                     # the arcade's little columns
        p = W.xy(1.8 + 1.64 * (k - 0.5), 0.02)
        b.lathe(p, [(0.17, 73.6), (0.13, 73.75), (0.13, 74.8), (0.2, 74.95), (0.2, 75.1)], "stone", 8)
    for u in (3.4, 17.75):
        pipe(W, u, 61.4, 79.2)
    u = at(13.6)
    gable(b, W, R, u, 3.7, 77.4, 82.9, 85.7, [pair(u, 77.9, 1.75, 0.98, 0.64), pair(u, 80.9, 1.6, 0.98, 0.64)], pin=1.5, d=0.12)
    V = Wall(b, W.xy(u - 1.85, 0.12), W.xy(u + 1.85, 0.12))
    V.rect(0.25, 3.45, 79.95, 80.65, 0.0, 0.05, "stone_d")
    for s in (6.8, 20.5):
        gable(b, W, R, at(s), 2.1, 77.4, 80.6, 82.4, [(78.0, 1.8, [(at(s), 1.0)], {})], d=0.10, pin=0.8)
    chimney(b, F(25.4, 5.7), (1.35, 1.6), F.rad, 80.5, 89.4, mat="brick_g")
    # the stone doorway between the gallery and the corner tower
    D = Wall(b, W.xy(19.3, 0.0), W.xy(22.3, 0.0), 0.35)
    D.sash(1.75, 56.4, 1.35, 3.3, transom=0.78, frame="joinery", bar="joinery", door=True, blinds=0, depth=0.5)
    D.sash(0.55, 57.2, 0.6, 2.4, transom=0.7, frame="joinery", bar="joinery", blinds=0, depth=0.4)
    D.cut(55.0, 60.7, "stone")
    D.prism([(0.35, 60.7), (3.15, 60.7), (1.75, 61.85)], -0.35, 0.22, "stone")
    D.rect(-0.1, 3.1, 60.45, 60.72, 0.0, 0.3, "stone")
    for x in (0.95, 2.55):
        D.rect(x - 0.17, x + 0.17, 56.4, 60.45, 0.0, 0.2, "stone")
    acorn(b, D.xy(1.75, -0.1), 61.85, 1.35, 0.24)
    R.eave(1, [(6.8, 2.2), (13.6, 3.8), (20.5, 2.2)], s0=4.5, s1=27.5)
    hats(R, 1, [(s, 4.05) for s in (6.4, 11.0, 16.2, 20.6)] + [(s, 6.95) for s in (3.8, 9.3, 17.5, 23.2)])
    Wc = side(b, F, -1, 0.0, 33.0, 7.6)
    cc = [3.0, 6.4, 10.0, 13.5, 17.0, 20.5]
    rows(Wc, (76.6, 1.7, cc, 1.05), (72.9, 1.7, cc, 1.05), (70.75, 1.05, cc, 1.05))
    Wc.cut(56.0, 79.65, "brick_b")
    bands(Wc, (79.15, 79.6, 0.16), (75.6, 75.9, 0.07), (72.0, 72.25, 0.07))
    for s in (10.6, 21.1):
        gable(b, Wc, R, Wc.at(s), 2.6, 79.5, 82.0, 84.2, [pair(Wc.at(s), 80.2, 1.4, 0.8, 0.52)])
    R.eave(-1, [(10.6, 2.7), (21.1, 2.7)], s0=2.0, s1=26.0)
    hats(R, -1, [(s, 3.95) for s in (10.7, 21.3)] + [(s, 6.95) for s in (8.2, 23.6)])
    hotel.shed(b, R, -1, 12.6, 18.6, 80.45, 82.3, 83.5, [13.5, 14.8, 16.2, 17.6])
    return b.done()


def octagon():
    """The six-sided corner tower at the north, with its own steep roof."""
    b = B("Frontenac north corner tower")
    C, r = (14.0, 59.3), 5.95
    P = [(C[0] + r * math.cos(math.radians(51.6 + 60 * k)), C[1] + r * math.sin(math.radians(51.6 + 60 * k))) for k in range(6)]
    for k in range(6):
        W = Wall(b, P[(k + 1) % 6], P[k]) if False else Wall(b, P[k - 1], P[k])
        m = W.L / 2
        face = math.degrees(math.atan2(W.n[1], W.n[0]))
        if -60 < (face + 180) % 360 - 180 < 200 and math.hypot(W.xy(m, 0.5)[0] - 12, W.xy(m, 0.5)[1] - 45) > 13:
            rows(W, (77.35, 1.55, pairs([m], 0.6), 0.85, {"transom": 0.5}), (74.15, 1.25, pairs([m], 0.6), 0.85), (70.7, 1.5, pairs([m], 0.66), 0.95),
                 (65.75, 2.95, [m], 1.45, {"transom": 0.68}), (61.2, 2.2, [m], 1.4, {"transom": 0.66}))
            W.sash(m, 56.7, 1.7, 2.75, arch=0.45, transom=0.7, frame="joinery", bar="joinery", jamb="ashlar", door=True, blinds=0, depth=0.45)
            W.archivolt(m, 59.0, 0.86, 1.2, 0.05, "stone", 8, k=0.56)
        else:
            rows(W, (77.35, 1.55, [m], 0.9), (74.15, 1.25, [m], 0.9))
        g = "brick_g" if -70 < (face + 180) % 360 - 180 < 45 else "brick"      # only the faces toward the river are golden (cc_40)
        W.cut(54.8, 79.5, "ashlar", zones=[(56, "ashlar"), (60.2, g), (69.4, "brick_p" if g == "brick_g" else "brick_y"), (73.3, "stone")])
        bands(W, (59.95, 60.3, 0.12), (64.6, 64.95, 0.07), (69.3, 69.6, 0.07), (73.0, 73.4, 0.12), (76.3, 76.55, 0.07), (79.0, 79.5, 0.2))
        for u, sg in ((0, 1), (W.L, -1)):
            W.quoins(u, 60.4, 72.9, sg, course=0.46)
        W.corbels(72.6, 73.05, 0.0, 0.12, 0.5, "stone", frac=0.5)
        E = [(C[0] + (p[0] - C[0]) * 1.075, C[1] + (p[1] - C[1]) * 1.075) for p in (P[k - 1], P[k])]
        J = [(C[0] + (p[0] - C[0]) * 0.20, C[1] + (p[1] - C[1]) * 0.20) for p in (P[k - 1], P[k])]
        slope(b, (*E[0], 79.45), (*E[1], 79.45), (*J[1], 88.0), (*J[0], 88.0), mat="cop", thick=0.12, rib=0.62)
        slope(b, (*J[0], 88.0), (*J[1], 88.0), (*C, 92.0), (*C, 92.0), mat="cop", thick=0.06, rib=0, lip=False)
        b.beam((*E[1], 79.5), (*J[1], 88.05), 0.17, "cop_d")
        b.beam((*J[1], 88.05), (*C, 92.0), 0.14, "cop_d")
        b.beam((*E[0], 79.4), (*E[1], 79.4), 0.18, "gutter")
        ap = r * math.cos(PI / 6) * 1.075
        q = lambda z: ap + (0.2 * r * math.cos(PI / 6) - ap) * (z - 79.45) / (88.0 - 79.45)
        cone_hat(b, C, q, face, 80.35, 1.1, 1.45, 1.8)
    for k in range(6):
        p = P[k]
        a = math.degrees(math.atan2(p[1] - C[1], p[0] - C[0]))
        if (a > -25 and a < 175) or a < -160:
            c = (C[0] + (p[0] - C[0]) * 1.03, C[1] + (p[1] - C[1]) * 1.03)
            turret(b, c, 0.85, 73.3, 79.7, 84.0, [(74.2, 1.3), (77.4, 1.5)], foot=1.3, a=(a,), w=0.42, spike=1.9, seg=14, step=26)
    b.spike(C, 91.7, 4.2, "cop_d", r=0.13)
    return b.done()


def north_west():
    """The wing on Place d'Armes between the corner tower and the St-Louis pavilion."""
    b = B("Frontenac north-west wing")
    F = fr((-11.2, 45.1), 20.3)
    PV = fr((-22.3, 45.9), -63.8)                             # the St-Louis pavilion's axis
    R = Roof(b, F, -3.0, 26.6, 85.25, 76.3, 49.7, hip1=55.0)
    W = side(b, F, 1, -0.5, 23.2, 7.6)
    p = [(1.95, 1.25)] + [(u, 1.12) for u in pairs([7.95, 14.05, 19.95], 0.76)]      # the first bay is single (cc_38)
    rows(W, (74.8, 1.4, p, 1.12, {"lintel": False}), (71.4, 1.65, p, 1.12), (66.3, 3.1, p, 1.12, {"transom": 0.64}), (62.2, 2.3, p, 1.12))
    W.sash(4.95, 72.0, 0.45, 1.2)
    for u in (7.95, 14.05, 19.95):
        grille_window(W, u, 57.9, 1.75, 1.95, 0.35, bars=None)
        for k in (-1.5, 1.5):
            lantern(b, W.xy(u + k, 0.3), 59.5)
    W.sash(4.6, 58.6, 0.75, 0.95, jamb="ashlar")
    W.sash(2.0, 56.9, 1.25, 2.7, transom=0.74, frame="joinery", bar="joinery", blinds=0, door=True, depth=0.5)
    for u in (1.05, 2.95):
        W.rect(u - 0.2, u + 0.2, 56.6, 59.9, -0.02, 0.24, "stone")
    W.rect(0.7, 3.3, 59.9, 60.4, -0.02, 0.34, "stone")
    W.prism([(0.6, 60.4), (3.4, 60.4), (2.0, 61.4)], -0.02, 0.36, "stone")
    W.cut(54.8, 76.4, "brick", zones=[(56, "ashlar"), (61.4, "brick"), (70.0, "brick_y"), (71.1, "brick")])
    bands(W, (61.15, 61.7, 0.12), (64.5, 64.9, 0.06), (66.02, 66.28, 0.08), (69.75, 69.95, 0.05), (71.0, 71.3, 0.08), (73.4, 73.9, 0.07), (74.55, 74.78, 0.09), (76.05, 76.4, 0.2))
    pipe(W, 10.95, 57.0, 76.0)
    pipe(W, 5.35, 57.0, 76.0)
    R.eave(1, s0=0.0, s1=23.0)
    hats(R, 1, [(s, 4.25) for s in (1.8, 4.1, 7.2, 10.2, 13.2, 16.3)] + [(s, 7.0) for s in (2.8, 5.2, 8.9, 11.3, 15.1, 17.5, 21.4)], h=1.55, hat=1.8)
    with b.trimmed(solid([PV(-2.44, -9.2), PV(17.45, -9.2), PV(17.45, 9.2), PV(-2.44, 9.2)], 50.0, 83.7)):
        Wc = side(b, F, -1, -1.0, 23.0, 7.6)
        cc = [Wc.at(s) for s in (2.0, 5.0, 8.0, 11.0, 14.0, 17.0, 20.0)]
        rows(Wc, (73.9, 1.6, cc, 1.05), (71.2, 1.6, cc, 1.05))
        Wc.cut(57.0, 76.4, "brick_b")
        bands(Wc, (76.0, 76.4, 0.14), (73.1, 73.35, 0.07))
    R.eave(-1, s0=1.0, s1=21.0)
    hats(R, -1, [(s, 3.4) for s in (9.2,)] + [(s, 6.95) for s in (3.2, 5.3, 7.7, 17.9)])
    hotel.shed(b, R, -1, 9.8, 14.9, 78.6, 80.6, 83.0, [10.7, 12.3, 13.9])
    chimney(b, F(19.6, 0.4), (1.5, 1.0), F.rad, 80.0, 87.0)
    return b.done()


def st_louis():
    """St-Louis wing and the tall pavilion at its corner, joined to the central tower."""
    b = B("Frontenac St-Louis wing")
    F = fr((-65.3, 16.0), 26.4)
    R = Roof(b, F, 4.9, 43.0, 84.57, 73.77, 50.2, hip0=54.4)
    gilt = [(56, "ashlar"), (65.42, "brick_r")]
    for s0, s1 in ((9.6, 28.2), (-4.6, 9.6)):                  # the front on rue Saint-Louis, measured in cc_35 and cc_36
        W = side(b, F, 1, s0, s1, 9.0)
        for s in (24.8, 20.4, 16.0, 11.6, 7.15, 2.75):         # the ballroom's six tall windows
            if s0 < s < s1:
                ballroom_window(W, W.at(s))
        if s0 > 0:
            rows(W, (61.75, 1.8, pairs([W.at(s) for s in (25.0, 20.55, 16.1, 11.65)], 0.52), 0.78, {"trim": False, "blinds": 0.5}))
            W.sash(W.at(24.95), 57.3, 1.9, 2.85, arch=0.5, transom=0.72, frame="joinery", bar="joinery", jamb="ashlar", blinds=0, door=True, depth=0.45)
            for s in (20.6, 16.15, 11.7):                     # basement windows behind gilt bars
                grille_window(W, W.at(s), 57.85, 1.98, 2.25, 0.45)
            for s in (27.3, 18.4, 13.9):
                pipe(W, W.at(s), 57.6, 73.4)
        else:
            lane_way(b, W, F, 2.9, 6.2, 56.9, 5.1, 2.1, 8.6)
            for s in (7.75, -1.95):                           # the footways beside the lane
                W.hole(arch_poly(W.at(s), 57.3, 1.55, 3.6, True, n=8), 2.6, "iron", "ashlar")
                W.archivolt(W.at(s), 60.1, 0.78, 1.06, 0.06, "stone", 8)
                lantern(b, W.xy(W.at(s) + (1.2 if s > 0 else -1.2), 0.32), 59.9)
            W.sash(W.at(-3.85), 72.0, 0.62, 1.3)
            crest(W, W.at(2.9), 63.2, 0.62, 1.25)
            for s in (5.6, 0.2):
                crest(W, W.at(s), 63.4, 0.32, 0.85)
        W.cut(54.0, 73.85, "ashlar", zones=gilt)
        bands(W, (65.18, 65.42, 0.07), (73.35, 73.8, 0.16))
    W = side(b, F, 1, -4.6, 38.5, 9.0)                         # its full length, for the gables above
    gs = (7.1, 16.0, 24.85)
    for s in gs:
        gable(b, W, R, W.at(s), 2.66, 73.4, 76.9, 79.2, [(74.35, 1.75, [(W.at(s), 1.25)], {})], pin=0.8)
    R.eave(1, [(s, 2.8) for s in gs], s0=0.2, s1=30.4)
    low = [(s, 8.55) for s in (2.7, 11.6, 20.5, 28.8)]
    up = [(s, 5.75) for s in (10.0, 18.8, 21.9, 30.3)]
    hats(R, 1, low + up)
    Wc = side(b, F, -1, -3.0, 42.0, 8.0)
    cc = [Wc.at(s) for s in (1.5, 4.6, 7.7, 10.8, 13.9, 17.0, 20.1, 23.2, 26.3, 29.2)]
    rows(Wc, (71.3, 1.6, cc, 1.05), (67.8, 1.6, cc, 1.05), (64.2, 1.7, cc, 1.05), (59.6, 2.3, cc[2:-1], 1.1, {"arch": 0.22}))
    Wc.hole(arch_poly(Wc.at(34.4), 57.0, 5.4, 5.15, 1.8, n=12), 0.4, "none", "ashlar")
    Wc.hole(arch_poly(Wc.at(2.9), 57.9, 6.2, 5.0, 2.1, n=12), 0.4, "none", "ashlar")
    Wc.cut(55.0, 74.9, "brick_b", zones=[(56, "ashlar"), (63.4, "brick_b")])
    bands(Wc, (74.3, 74.9, 0.14), (70.4, 70.65, 0.07), (66.8, 67.05, 0.07))
    for s in gs:
        gable(b, Wc, R, Wc.at(s), 3.6, 73.7, 76.7, 79.2, [pair(Wc.at(s), 74.6, 1.6, 0.98, 0.64)], d=1.0)
    R.eave(-1, [(s, 3.7) for s in gs] + [(34.8, 8.4)], s0=0.2, s1=40.0)
    hats(R, -1, low + up)
    # lower gabled end toward the west
    L = Roof(b, F, -4.2, 6.0, 82.3, 73.77, 50.2, crest=True)
    L.eave(1, s1=0.4)
    L.eave(-1, s1=0.4)
    E = Wall(b, F(-4.6, 9.0), F(-4.6, -9.0))
    E.cut(56.0, 82.7, "brick_r", outline=[(0, 56.0), (18, 56.0), (18, 73.9), (9.0, 82.8), (0, 73.9)], zones=[(57, "ashlar"), (60.5, "brick_r")])      # blind (cc_41)
    for u, k in ((0, 1), (18, -1)):
        E.quoins(u, 60.6, 73.6, k, course=0.55, short=0.35, long=0.75)
        acorn(b, E.xy(u + 0.2 * k, -0.1), 74.1, 1.3, 0.2)
    with b.trimmed(solid([F(-4.6, -9.0), F(20.0, -9.0), F(20.0, 9.0), F(-4.6, 9.0)], 50.0, 73.7), solid([(-64.4, 5.1), (-56.0, 9.5), (-48.6, -4.0), (-62.0, -11.0)], 50.0, 69.3)):
        for t in (9.0, -9.0):                                     # their place and tip are in the lidar, the rest in cc_41
            west_turret(b, F(-2.0, t), F.rad, 1 if t > 0 else -1)
    for s, u0 in ((1, -0.1), (-1, 18.1)):
        coping(E, u0, 73.8, 9.0, 82.7, 0.35, -0.4, 0.12, "stone")
    tunnel(b, F, 34.4, 5.4, 9.1, -8.6, 56.9, 57.0, 5.2, 1.8, n=12)
    # the cross roof next to the pavilion: ridge across the wing, hipped over both walls (lidar planes 124, 164, 211, 243)
    G = fr(F(34.8, 0.0), 116.4)
    X = Roof(b, G, -5.45, 5.2, 83.2, 75.6, 62.3, hip0=62.0, hip1=60.0)
    for e in (0, 1):
        X.hip_eave(e)
    for sg in (1, -1):
        X.eave(sg)
    with b.trimmed(under(X)):
        entrance_bay(b, F)
    V = Wall(b, G(-9.5, 4.0), G(-9.5, -4.0))                   # its court side
    rows(V, (72.4, 1.8, [1.3, 2.9, 5.1, 6.7], 1.02), (68.2, 1.9, [1.3, 2.9, 5.1, 6.7], 1.02), (64.0, 2.4, [1.3, 2.9, 5.1, 6.7], 1.02, {"transom": 0.62}))
    V.hole(arch_poly(4.4, 57.0, 5.4, 5.15, 1.8, n=12), 1.0, "none", "ashlar")
    V.cut(54.0, 75.65, "brick_b", zones=[(55, "ashlar"), (62.9, "brick")])
    bands(V, (62.9, 63.2, 0.12), (66.9, 67.2, 0.07), (71.2, 71.6, 0.1), (75.1, 75.6, 0.2))
    for u, k in ((0, 1), (V.L, -1)):
        V.quoins(u, 63.2, 75.0, k, course=0.5)
    for s in (-4.0, 4.0):
        p, q = G(-7.9, s), G(-9.55, s)
        b.f([(*p, 54), (*q, 54), (*q, 75.6), (*p, 75.6)][::1 if s < 0 else -1], "brick_b")
    lucarne(b, V.xy(2.4, -0.4), V.xy(5.6, -0.4), 76.2, 78.6, 1.5, 2.6, "cop")
    b.spike(F(5.6, 0.0), 84.5, 2.8, "cop_d", r=0.10)           # finials, no chimneys here (lidar, cc_36)
    b.spike(G(5.2, 0.0), 83.1, 3.4, "cop_d", r=0.11)
    b.spike(G(-5.45, 0.0), 83.1, 3.4, "cop_d", r=0.11)
    b.done()

    b = B("Frontenac St-Louis pavilion")
    F = fr((-22.3, 45.9), -63.8)
    R = Roof(b, F, 4.7, 10.4, 100.39, 83.74, 61.1, hip0=66.8, hip1=67.1)
    f0, f1 = -2.44, 17.45
    W = Wall(b, F(f0, 9.2), F(f0, -9.2))                      # the front on rue Saint-Louis; the photo's columns count from (-16.7, 51.1)
    o = 1.9
    five = [o + u for u in (2.85, 5.35, 7.85, 10.35, 12.9)]
    rows(W, (81.8, 1.4, five, 1.0, {"sill": False}), (78.4, 1.6, five, 1.05), (75.1, 1.45, five, 1.05), (71.9, 1.55, five, 1.05),
         (66.5, 2.95, five, 1.4, {"arch": True}), (62.8, 2.1, five, 1.15))
    m = five[2]
    for u in (m - 4.1, m + 4.1):                              # two wide low arches (cc_30); the right one is mirrored
        W.sash(u, 57.2, 2.9, 3.7, arch=0.9, transom=0.62, frame="joinery", bar="joinery", jamb="ashlar", blinds=0, door=True, depth=0.45)
        W.archivolt(u, 60.0, 1.46, 1.85, 0.05, "stone", 10, k=0.68)
    for u in (m - 6.75, m, m + 6.75):
        W.sash(u, 58.4, 0.95, 1.7, arch=0.2, jamb="ashlar", blinds=0.3)
        lantern(b, W.xy(u + 0.95, 0.32), 59.9)
    W.cut(54.5, 83.75, "stone", zones=[(56, "ashlar"), (61.6, "stone")])
    bands(W, (61.4, 61.8, 0.12), (65.3, 65.7, 0.14), (70.6, 71.0, 0.16), (74.35, 74.6, 0.07), (77.6, 77.85, 0.07), (81.1, 81.35, 0.08), (83.3, 83.75, 0.24))
    W.corbels(83.0, 83.32, 0.0, 0.2, 0.5, "stone", frac=0.5)
    for u0, u1 in ((1.7, o + 3.95), (o + 11.75, 16.8)):       # brick in the outer bays above the stone storey
        for z0, z1 in ((71.0, 74.35), (74.6, 77.6), (77.85, 81.1), (81.35, 83.0)):
            c0 = five[0] if u0 < 9 else five[4]
            for x0, x1 in ((u0, c0 - 0.98), (c0 + 0.98, u1)):
                if x1 > x0:
                    W.rect(x0, x1, z0 + 0.05, z1 - 0.05, -0.02, 0.035, "brick_r")
    u = o + 7.95
    gablet(b, W, u, 3.7, 83.7, 87.6, 87.7, None, 2.2, rows=[pair(u, 84.7, 1.9, 1.0, 0.65)], niche=False, d=0.12, fin=0, pin=1.3)
    gablet(b, W, u, 2.4, 87.6, 90.2, 92.6, None, 3.8, rows=[(88.1, 1.6, [(u, 0.9)], {"arch": True})], niche=False, d=0.08, fin=1.1, side_pins=True, pin=0.8)
    R.hip_eave(0)
    hip = lambda z: f0 + (z - 83.74) / R.t0                    # the hip slope's place at a height
    for z, us in ((85.2, (3.6, 12.1)), (87.6, (4.1, 11.6)), (90.3, (3.9 + 1.2, 10.4))):
        for x in us:
            d = f0 - hip(z)
            a, c = W.xy(o + x - 0.6, d), W.xy(o + x + 0.6, d)
            lucarne(b, a, c, z, z + 1.6, 1.6 / R.t0 + 0.2, 2.1, "cop")
    for x in (6.0, 9.6):
        d = f0 - hip(93.0)
        lucarne(b, W.xy(o + x - 0.5, d), W.xy(o + x + 0.5, d), 93.0, 94.4, 1.4 / R.t0 + 0.2, 1.9, "cop")
    tz = R.at
    for sg in (1, -1):
        V = side(b, F, sg, f0, f1, 9.2)
        cc = [V.at(s) for s in (0.6, 4.2, 7.8, 11.4, 15.0)]
        rows(V, (79.0, 1.7, cc, 1.05), (75.4, 1.6, cc, 1.05))
        V.cut(54.5, 83.75, "ashlar", zones=[(56, "ashlar"), (65.42, "brick_r")])
        bands(V, (83.25, 83.75, 0.2), (81.1, 81.35, 0.07), (77.6, 77.85, 0.07))
        R.eave(sg, [(2.2, 2.9), (12.7, 2.9)])
        hats(R, sg, [(5.0, 7.3), (10.2, 7.4), (5.95, 5.6), (9.25, 5.2)], h=1.55, hat=1.75)
        hats(R, sg, [(7.6, 3.2)], w=1.0, h=1.0, hat=1.3)
        hats(R, sg, [(7.2, 8.75)])
        for s in (2.2, 12.7):
            u = V.at(s)
            gable(b, V, R, u, 2.8, 83.6, 86.7, 89.0, [(84.3, 1.8, [(u, 1.1)], {})], d=0.08)
    body = solid([F(f0, -9.2), F(f1, -9.2), F(f1, 9.2), F(f0, 9.2)], 50.0, 83.7)
    with b.trimmed(body):
        for t, c in ((9.0, (-14.84, 51.36)), (-9.0, (-31.04, 43.42))):          # round corner towers: brick shafts from the pavement, a stone storey on top (cc_17)
            ang = math.degrees(math.atan2(-math.sin(F.rad), -math.cos(F.rad)))
            sg = 45 if t > 0 else -45
            norm = lambda x: (x + 180) % 360 - 180
            a = [ang, ang - sg, ang - 2 * sg]
            # the shaft ends in a stepped stone corbel over the ground storey (cc_34)
            b.lathe(c, [(0.5, 61.7), (0.78, 62.0), (0.86, 62.35), (1.12, 62.4), (1.36, 62.75), (1.42, 63.1), (1.62, 63.15), (1.82, 63.5), (1.86, 63.85), (2.08, 63.9), (2.14, 64.15), (2.0, 64.25), (2.0, 65.25), (2.08, 65.3), (2.08, 65.45), (1.9, 65.5)], "stone", 22)
            b.corbels(c, 1.86, 2.1, 63.5, 63.88, 22, "stone", frac=0.5)
            lv = [(65.75, 2.35), (70.4, 1.7), (74.2, 1.6), (77.9, 1.6)]
            zz = [65.45] + [(p[0] + p[1] + q[0]) / 2 for p, q in zip(lv, lv[1:])] + [80.45]
            for (zs, h), za, zb in zip(lv, zz, zz[1:]):
                drum(b, c, 1.9, za, zb, "brick", zs, h, [[norm(x)] for x in a], 0.8, step=17, blinds=0.5, **({"transom": 0.66} if h > 2 else {}))
            for z in (69.6, 73.2, 77.0):
                hoop(b, c, 1.9, z, z + 0.2, 0.05, "stone", 22)
            b.lathe(c, [(1.88, 80.2), (1.98, 80.45), (1.98, 80.6), (2.14, 80.9), (2.14, 81.1), (2.02, 81.15)], "stone", 22)
            two = [norm(x + k) for x in a for k in (-13.5, 13.5)]
            ring(b, c, 2.02, 81.1, 84.55, "stone", [(x, 0.62, 81.75, 1.75, {"blinds": 0.3}) for x in sorted(two)], step=16, depth=0.24)
            b.lathe(c, [(2.0, 84.2), (2.16, 84.35), (2.16, 84.6), (2.0, 84.65)], "stone", 22)
            b.cone(c, 2.05, 84.6, 92.6, "cop", seg=22, bell=0.14, eave=0.26, spike=2.6)
    # the narrow roof that ties the pavilion to the tower
    K = Roof(b, F, 11.5, 19.6, 96.5, 88.8, 61.4, flat=0.65, crest=False)
    with b.trimmed(body):
        for sg in (1, -1):
            V = side(b, F, sg, 11.5, 19.8, K.hl)
            us = [V.at(s) for s in (18.9,)]
            rows(V, *[(z, 1.6, us, 0.9) for z in (84.6, 80.8, 77.0, 73.2, 69.4, 65.6)])
            V.cut(56.0, 88.85, "brick_r")
            bands(V, (88.4, 88.8, 0.10), (83.2, 83.5, 0.06), (75.6, 75.9, 0.06))
            K.eave(sg, s0=16.0)
    E = Wall(b, F(f1, -9.2), F(f1, 9.2))                      # its end toward the tower
    cc = [2.2, E.L - 2.2]
    rows(E, *[(z, 1.6, cc, 1.0) for z in (79.0, 75.4, 71.8, 68.2, 64.6)])
    E.cut(56.0, 83.75, "brick_r")
    bands(E, (83.25, 83.75, 0.2), (81.1, 81.35, 0.07), (77.6, 77.85, 0.07))
    b.spike(F(4.7, 0), 100.3, 3.2, "cop_d", r=0.12)
    b.spike(F(10.4, 0), 100.3, 3.2, "cop_d", r=0.12)
    return b.done()


def lantern(b, c, z):
    """A small wall lantern: a glowing glass body between two iron caps."""
    b.lathe(c, [(0.03, z - 0.18), (0.13, z - 0.02)], "iron", 6)
    b.lathe(c, [(0.13, z - 0.02), (0.17, z + 0.36)], "lit", 6)
    b.lathe(c, [(0.2, z + 0.36), (0.05, z + 0.55), (0.03, z + 0.7)], "iron", 6)


def crest(W, u, z, w, h):
    """A carved shield set in the wall."""
    W.prism([(u - w / 2, z + h * 0.35), (u, z), (u + w / 2, z + h * 0.35), (u + w / 2, z + h * 0.8), (u, z + h), (u - w / 2, z + h * 0.8)], -0.02, 0.10, "stone_d")
    W.rect(u - w * 0.28, u + w * 0.28, z + h * 0.34, z + h * 0.72, 0.05, 0.15, "stone")


def grille_window(W, u, z, w, h, rise, bars="gold"):
    W.sash(u, z, w, h, arch=rise, transom=0.66, frame="joinery", bar="joinery", jamb="ashlar", blinds=0, depth=0.4)
    if bars:
        n = 11
        for k in range(n):
            x = u - w / 2 + w * (k + 0.5) / n
            W.plate(x - 0.018, x + 0.018, z + 0.05, z + h * 0.70, -0.12, bars)
        for y in (z + 0.12, z + h * 0.64):
            W.plate(u - w / 2, u + w / 2, y, y + 0.05, -0.11, bars)


def ballroom_window(W, u):
    """One of the ballroom's round-headed windows: leaded panes in a broad stone surround with a carved keystone."""
    z, w, h, r = 65.7, 1.92, 4.65, 0.96
    zs = z + h - r
    W.hole(arch_poly(u, z, w, h, True, n=12), 0.42, "lit" if int(u * 10) % 3 else "pane", "stone")      # most of them lit at night
    d = -0.36
    for k in range(1, 7):                                     # the leading: fine bars, a heavy one two fifths of the way up
        x = u - r + w * k / 7
        W.plate(x - 0.016, x + 0.016, z, zs, d, "sash")
    for k in range(1, 13):
        y = z + (zs - z) * k / 12
        t = 0.05 if k in (5, 12) else 0.015
        W.plate(u - r, u + r, y - t, y + t, d + 0.01, "sash")
    for x in (u - r + 0.04, u + r - 0.04, u - 0.32, u + 0.32):
        W.plate(x - 0.035, x + 0.035, z, zs, d + 0.02, "sash")
    P = W.p
    for k in range(1, 8):
        a = math.pi * k / 8
        c, s = math.cos(a), math.sin(a)
        q = [(u + c * r0 - s * e, zs + s * r0 + c * e) for r0, e in ((0.36, -0.016), (r, -0.016), (r, 0.016), (0.36, 0.016))]
        W.b.f([P(*v, d) for v in q], "sash")
    for r0 in (0.36, 0.68):
        W.archivolt(u, zs, r0 - 0.02, r0 + 0.02, d + 0.01, "sash", 8, d0=d)
    for sg in (-1, 1):
        W.quoins(u + sg * r, z, zs, sg, course=0.52, short=0.44, long=0.78, d=0.07)
    W.archivolt(u, zs, r + 0.005, r + 0.47, 0.07, "stone", 12)
    W.archivolt(u, zs, r + 0.005, r + 0.14, 0.12, "stone", 12)
    W.prism([(u - 0.16, z + h - 0.02), (u + 0.16, z + h - 0.02), (u + 0.27, z + h + 0.72), (u - 0.27, z + h + 0.72)], -0.02, 0.2, "stone")
    W.rect(u - 0.34, u + 0.34, z + h + 0.72, z + h + 0.84, -0.02, 0.26, "stone")
    W.rect(u - r - 0.3, u + r + 0.3, z - 0.2, z, -0.02, 0.17, "stone")


def lane_way(b, W, F, s, w, z0, h, rise, t0):
    """The wide carriage arch of the western lane, its moulded edge and the vault behind it."""
    u = W.at(s)
    W.hole(arch_poly(u, z0, w, h, rise, n=14), 0.5, "none", "ashlar")
    W.archivolt(u, z0 + h - rise, w / 2, w / 2 + 0.22, 0.10, "stone", 14, k=rise / (w / 2))
    tunnel(b, F, s, w, t0, -7.6, z0, 57.9, h - 0.05, rise, n=14)


def west_turret(b, c, rot, sg):
    """A round stone turret on the west end of the St-Louis wing: corbel, plain shaft, a carved collar and a copper cone."""
    b.lathe(c, [(0.3, 63.5), (0.62, 63.8), (0.70, 64.1), (0.98, 64.2), (1.06, 64.5), (1.32, 64.65), (1.44, 64.95), (1.44, 65.2), (1.34, 65.3), (1.34, 74.7), (1.42, 74.75), (1.42, 75.0), (1.36, 75.05),
                (1.36, 76.2), (1.5, 76.3), (1.5, 76.5)], "stone", 20)
    b.corbels(c, 1.34, 1.42, 74.4, 74.72, 24, "stone", frac=0.5)
    n = rot + sg * math.pi / 2
    for a in (n - 0.5, n, n + 0.5):                           # narrow panels under the eave
        b.arc_block(c, a, 0.16, 1.34, 1.43, 75.25, 76.05, "stone_d")
    b.arc_block(c, n + sg * 0.6, 0.17, 1.33, 1.37, 69.6, 70.9, "pane")
    b.cone(c, 1.5, 76.5, 80.1, "cop", seg=20, bell=0.16, eave=0.22, spike=2.1)


def entrance_bay(b, F):
    """The stone and brick bay over the carriage way from rue Saint-Louis (cc_34, cc_35): three arches, the balcony storey with its
    three tall windows, small round-headed lights, a stone gable, and the bracket with three flags."""
    V = Wall(b, F(41.1, 9.5), F(28.0, 9.5))
    c = V.L - 6.4                                             # s = 34.4 along the wing
    for u, w, h, rise in ((c, 5.4, 5.2, 1.8), (c - 5.25, 1.6, 4.1, True), (c + 5.25, 1.6, 4.1, True)):
        V.hole(arch_poly(u, 56.9, w, h, rise, n=14), 0.5 if w > 2 else 3.0, "none" if w > 2 else "iron", "ashlar")
        k = rise / (w / 2) if rise is not True else 1.0
        V.archivolt(u, 56.9 + h - (rise if rise is not True else w / 2), w / 2, w / 2 + 0.24, 0.12, "stone", 14, k=k)
    for sg in (-1, 1):                                        # the footways: carved frieze, cornice, a little window between scrolls
        u = c + sg * 5.2
        V.rect(u - 1.3, u + 1.3, 61.55, 62.0, -0.02, 0.10, "stone")
        V.rect(u - 1.5, u + 1.5, 62.0, 62.2, -0.02, 0.34, "stone")
        V.sash(u, 62.5, 0.66, 1.1, jamb="stone")
        for k in (-1, 1):
            V.rect(u + k * 0.43 - 0.1, u + k * 0.43 + 0.1, 62.2, 63.75, -0.02, 0.09, "stone")
            V.prism([(u + k * 0.53, 62.2), (u + k * 1.2, 62.2), (u + k * 0.95, 62.5), (u + k * 0.6, 63.1)], -0.02, 0.10, "stone")
        V.rect(u - 0.68, u + 0.68, 63.75, 63.93, -0.02, 0.18, "stone")
        lantern(b, V.xy(c + sg * 3.72, 0.34), 59.7)
        V.rect(c + sg * 3.72 - 0.32, c + sg * 3.72 + 0.32, 58.5, 58.98, 0.0, 0.04, "gold")
        for k in (1.75, 2.2):
            V.hole([(c + sg * k - 0.15, 62.7), (c + sg * k + 0.15, 62.7), (c + sg * k + 0.15, 63.35), (c + sg * k - 0.15, 63.35)], 0.25, "louvre", "ashlar")
        V.sash(c + sg * 4.35, 65.6, 0.92, 2.0)
        V.sash(c + sg * 4.35, 69.6, 0.85, 1.6)
        for z, h in ((65.6, 2.0), (69.6, 1.6)):
            for k in (-1, 1):
                V.quoins(c + sg * 4.35 + k * 0.45, z - 0.15, z + h + 0.15, k, short=0.16, long=0.36)
            V.rect(c + sg * 4.35 - 0.8, c + sg * 4.35 + 0.8, z + h + 0.02, z + h + 0.3, -0.02, 0.055, "stone")
        V.sash(c + sg * 2.75, 73.95, 0.72, 1.15)
    crest(V, c, 62.55, 0.7, 1.15)
    for k in (-3.05, -1.0, 1.0, 3.05):                        # consoles, balcony ledge and parapet
        V.prism([(c + k - 0.22, 64.2), (c + k + 0.22, 64.2), (c + k + 0.26, 64.85), (c + k - 0.26, 64.85)], -0.02, 0.5, "stone")
    V.rect(c - 3.7, c + 3.7, 64.85, 65.15, -0.02, 0.72, "stone")
    V.rect(c - 3.35, c + 3.35, 65.15, 65.8, -0.02, 0.34, "stone")
    three = (c - 1.87, c, c + 1.87)
    for u in three:
        V.sash(u, 65.9, 1.22, 2.65, transom=0.62, frame="joinery", bar="joinery", blinds=0.4)
        V.sash(u, 70.55, 0.92, 1.6, arch=True, blinds=0.3)
        for k in (-1, 1):
            V.quoins(u + k * 0.46, 70.45, 71.7, k, short=0.14, long=0.30)
        V.archivolt(u, 71.69, 0.465, 0.70, 0.05, "stone", 8)
    for u0, u1 in ((c - 3.35, three[0] - 0.62), (three[0] + 0.62, three[1] - 0.62), (three[1] + 0.62, three[2] - 0.62), (three[2] + 0.62, c + 3.35)):
        V.rect(u0, u1, 65.8, 68.55, -0.02, 0.05, "stone")
        m = (u0 + u1) / 2
        V.rect(m - 0.2, m + 0.2, 65.8, 68.75, 0.0, 0.2, "stone")
        V.rect(m - 0.3, m + 0.3, 68.75, 69.1, 0.0, 0.3, "stone")
    V.rect(c - 3.35, c + 3.35, 68.55, 69.95, -0.02, 0.10, "stone")
    V.rect(c - 3.5, c + 3.5, 69.1, 69.3, -0.02, 0.28, "stone")
    V.rect(c - 3.6, c + 3.6, 69.95, 70.2, -0.02, 0.46, "stone")
    V.cut(54.0, 75.6, "brick", outline=[(0, 54.0), (V.L, 54.0), (V.L, 73.6), (10.4, 73.6), (10.4, 75.6), (2.2, 75.6), (2.2, 73.6), (0, 73.6)], zones=[(56, "ashlar"), (65.42, "brick")])
    V.rect(0, V.L, 65.2, 65.42, -0.02, 0.06, "stone")
    V.corbels(72.75, 73.15, 0.0, 0.2, 0.42, "stone", 2.2, 10.4, 0.5)
    V.rect(2.2, 10.4, 73.15, 73.5, -0.02, 0.28, "stone")
    V.rect(2.2, 10.4, 75.2, 75.6, -0.02, 0.2, "stone")
    for u, k in ((2.2, 1), (10.4, -1)):
        V.quoins(u, 73.5, 75.2, k, course=0.45)
    for u, s in ((2.2, 38.9), (10.4, 30.7)):                   # the return walls of the attic storey
        b.f([(*F(s, 9.5), 73.0), (*F(s, 7.6), 73.0), (*F(s, 7.6), 75.6), (*F(s, 9.5), 75.6)][::1 if u < 5 else -1], "brick")
    for s, k in ((41.1, 1), (28.0, -1)):
        for z0, z1, mt in ((54.0, 65.42, "ashlar"), (65.42, 73.6, "brick")):
            b.f([(*F(s, 9.5), z0), (*F(s, 8.4), z0), (*F(s, 8.4), z1), (*F(s, 9.5), z1)][::k], mt)
    b.f([(*F(28.0, 9.5), 73.6), (*F(30.7, 9.5), 73.6), (*F(30.7, 8.4), 73.75), (*F(28.0, 8.4), 73.75)][::-1], "stone")
    gablet(b, V, c, 2.7, 73.5, 77.0, 79.4, None, 2.6, rows=[(74.3, 1.8, [(c, 1.25)], {})], d=0.12, fin=0.9, pin=0.8)
    # the bracket with three poles (root 65.3 m, middle tip 67.8 m, 3.4 m out: cc_35), Quebec, Canada, Quebec City
    root = V.p(c, 65.35, 0.36)
    b.beam(V.p(c, 65.3, 0.3), V.p(c, 65.25, 3.3), 0.07, "joinery")
    b.beam(V.p(c - 1.6, 65.45, 0.4), V.p(c + 1.6, 65.45, 0.4), 0.06, "joinery")
    b.beam(V.p(c, 65.25, 3.0), V.p(c, 63.9, 0.36), 0.05, "joinery")
    crest(V, c, 65.0, 0.6, 0.7)
    for k, img in ((-1.65, "quebec"), (0.0, "canada"), (1.65, "quebec_city")):
        FLAGS.append((root, V.p(c + k, 67.95, 3.35 if not k else 3.05), 1.15, 2.1, img))
    for r, tip, *_ in FLAGS[-3:]:
        b.beam(r, tip, 0.07, "joinery")
        b.lathe(tip[:2], [(0.02, tip[2] - 0.06), (0.09, tip[2] + 0.02), (0.02, tip[2] + 0.1)], "gold", 8)


FLAGS = []                                                    # (pole root, pole tip, hoist, fly, picture)


def flags():
    """Hang the cloths on the poles of the hotel (their pictures: tools/flags.py)."""
    if not hasattr(pf, "flag"):
        return
    for i, (r, tip, hoist, fly, img) in enumerate(FLAGS):
        r, tip = (np.array((p[0], p[1], p[2] - Z0)) for p in (r, tip))
        d = (r - tip) / np.linalg.norm(r - tip)
        pf.flag(tuple(tip + d * (0.12 + hoist)), tuple(tip + d * 0.12), fly, "assets/flags/%s.png" % img, sag=0.25, name="Frontenac flag %d %s" % (i + 1, img))


def weather_vane():
    """The banner vane on the round tower's mast (cc_20, cc_31): a separate object, pointer toward north, turned by the wind."""
    b = B("Frontenac weather vane")
    x, y, z = 40.76, 36.96, 99.62
    fly = [(-0.07, 0.0), (-0.60, 0.0), (-0.52, 0.10), (-0.47, 0.20), (-0.46, 0.30), (-0.50, 0.38), (-0.07, 0.38), (-0.12, 0.19)]
    for sg in (1, -1):
        f = [(x + sg * 0.012, y + u, z + v) for u, v in fly]
        b.f(f if sg < 0 else f[::-1], "cop_d")
    b.beam((x, y - 0.70, z), (x, y + 0.66, z), 0.035, "iron")
    b.beam((x, y - 0.58, z + 0.38), (x, y + 0.03, z + 0.38), 0.035, "iron")
    b.beam((x, y + 0.05, z + 0.38), (x, y + 0.45, z + 0.01), 0.028, "iron")
    for sg in (1, -1):
        f = [(x + sg * 0.012, y + 0.60, z - 0.075), (x + sg * 0.012, y + 0.78, z), (x + sg * 0.012, y + 0.60, z + 0.075)]
        b.f(f if sg > 0 else f[::-1], "iron")
    o = b.done()
    if hasattr(pf, "spin"):
        pf.spin(o, (x, y, z - Z0), (0, 0, 1), wind=True)
    return o


# ------------------------------------------------------------------ the south side: Citadelle wing and rue Mont-Carmel
def citadelle():
    """The stepped south front above the terrace lawn: corner tower, Citadelle wing, the Mont-Carmel wing's first pavilion."""
    b = B("Frontenac Citadelle wing")
    F = fr((11.6, -15.6), 25.8)
    R = Roof(b, F, -2.1, 14.5, 83.43, 75.62, 49.8, hip1=55.3, mat_l="dark")
    W = Wall(b, (15.1, -21.0), (28.5, -14.9))
    c4 = [0.75, 6.7, 8.4, 11.9, 13.8]
    rows(W, (71.3, 1.8, [0.75, 2.4, 4.1, 6.5, 8.1, 10.2, 11.7, 13.8], 0.95), (67.9, 1.9, c4, 1.08), (64.7, 1.9, c4, 1.08), (61.0, 2.0, c4, 1.08, {"transom": 0.62}),
         (58.5, 1.0, [0.75, 3.0, 6.6, 11.8], 1.0))
    for z in (68.1, 64.9, 61.2):
        W.sash(2.95, z, 0.55, 1.35)
    W.cut(54.5, 75.7, "brick", zones=[(56, "ashlar"), (60.4, "brick"), (70.2, "brick_y"), (71.1, "brick")])
    bands(W, (59.85, 60.35, 0.12), (63.8, 64.1, 0.06), (67.0, 67.25, 0.07), (70.3, 70.6, 0.07), (73.7, 73.95, 0.07), (75.0, 75.6, 0.18))
    W.corbels(74.7, 75.02, 0.0, 0.15, 0.5, "stone", frac=0.5)
    pipe(W, 7.4, 57.5, 75.0)
    off = 0.8
    for u in (3.45, 10.75):
        gable(b, W, R, u, 3.4, 75.5, 77.6, 79.8, [pair(u, 74.0 + 1.8, 1.5, 0.98, 0.64)], brick="brick_r")
    R.eave(-1, [(3.45 + off, 3.5), (10.75 + off, 3.5)], s0=0.6, s1=15.5)
    hats(R, -1, [(1.0, 4.35), (7.9, 4.2), (14.2, 4.2)])
    N = side(b, F, 1, -2.0, 19.5, 6.6)
    cc = [N.at(s) for s in (1.0, 4.2, 7.4, 10.6, 13.8)]
    rows(N, (72.6, 1.7, cc, 1.05), (69.0, 1.7, cc, 1.05))
    N.cut(57.0, 75.7, "brick_b")
    bands(N, (75.2, 75.65, 0.14), (71.6, 71.9, 0.07))
    R.eave(1, s0=-1.0, s1=16)
    hats(R, 1, [(10.4, 3.9), (4.6, 3.9)])
    E = Wall(b, F(19.9, -6.6), F(19.9, 6.6))
    E.cut(57.0, 75.7, "brick_b")
    R.hip_eave(1)
    b.done()

    b = B("Frontenac south-east corner")
    C, r = (30.8, -11.0), 4.25                               # the slim round tower with the green awning
    A0, A1 = -125.0, 75.0
    ra = math.radians
    drum(b, C, 4.4, 55.0, 60.3, "ashlar", 57.4, 1.95, [[-37.0], [4.5]], 1.1, A0, A1, step=14, arch=0.2)
    b.arc_block(C, ra(-15.5), ra(9.5), 4.35, 4.46, 56.4, 59.5, "joinery")
    b.lathe(C, [(clear(4.4, ra(100 / 30)), 60.0), (4.55, 60.05), (4.55, 60.25), (clear(r, ra(100 / 30)), 60.4)], "stone", 30, a0=ra(A0), a1=ra(A1))
    b.lathe(C, [(5.5, 59.35), (4.42, 60.35)], "joinery_l", 10, a0=ra(-42), a1=ra(12))
    tri = [-29.0, -10.0, 9.0]
    drum(b, C, r, 60.3, 63.9, "brick", 61.1, 2.0, [tri], 1.12, A0, A1, step=14, transom=0.62)
    drum(b, C, r, 63.9, 67.2, "brick", 64.8, 1.8, [tri], 1.12, A0, A1, step=14)
    drum(b, C, r, 67.2, 70.5, "brick_y", 68.0, 1.9, [tri], 1.12, A0, A1, step=14)
    drum(b, C, r, 70.5, 73.3, "brick", 71.4, 1.7, [[-38.5, -19.5, -0.5, 18.5]], 1.05, A0, A1, step=14)
    for z in (63.7, 67.0, 70.3):
        q = clear(r, ra((A1 - A0) / 60))
        b.lathe(C, [(q, z), (r + 0.08, z), (r + 0.08, z + 0.3), (q, z + 0.3)], "stone", 30, a0=ra(A0), a1=ra(A1))
    b.corbels(C, r, 4.6, 73.3, 74.3, 26, "stone", frac=0.55, a0=ra(A0), a1=ra(A1))
    b.lathe(C, [(clear(r, ra(100 / 30)), 73.31), (clear(r, ra(100 / 30)), 74.28), (4.6, 74.28)], "stone_d", 30, a0=ra(A0), a1=ra(A1))
    drum(b, C, 4.6, 74.3, 77.6, "brick", 75.0, 1.9, [[-57.0], [-22.0], [16.5]], 1.0, A0, A1, step=14)
    drum(b, C, 4.6, 77.6, 79.7, "brick", 78.0, 1.15, [[-78.0], [-34.0], [-9.0], [34.0]], 0.75, A0, A1, step=14)
    b.lathe(C, [(clear(4.6, ra(100 / 30)), 77.3), (4.72, 77.35), (4.72, 77.6), (clear(4.6, ra(100 / 30)), 77.65)], "stone", 30, a0=ra(A0), a1=ra(A1))
    b.lathe(C, [(clear(4.6, ra(100 / 30)), 79.4), (4.8, 79.5), (4.8, 79.75)], "stone", 30, a0=ra(A0), a1=ra(A1))
    bell(b, C, [(4.85, 79.75), (3.75, 80.2), (2.45, 82.2), (1.25, 84.4), (0.52, 85.8), (0.08, 87.6)], seg=32, spike=3.4)
    for a in (-55.0, 12.5):
        n, t = (math.cos(ra(a)), math.sin(ra(a))), (-math.sin(ra(a)), math.cos(ra(a)))
        P = lambda k: (C[0] + n[0] * 4.55 + t[0] * k, C[1] + n[1] * 4.55 + t[1] * k)
        V = Wall(b, P(-1.15), P(1.15))
        gablet(b, V, 1.15, 2.1, 77.65, 80.4, 82.0, None, 2.0, rows=[(78.3, 1.6, [(1.15, 0.95)], {"arch": True})], niche=False, d=0.12, fin=0.8)
    # the narrow pavilion between the round tower and the Riverview wing
    G = Wall(b, (33.9, -7.3), (38.0, -1.6))
    L = G.L
    G.sash(4.2, 57.0, 2.6, 2.8, arch=True, transom=0.55, frame="joinery", bar="joinery", door=True)
    rows(G, (61.2, 2.1, [3.0, 4.2, 5.4], 1.0), (71.5, 1.9, [3.0, 4.2, 5.4], 1.0))
    rows(G, (64.9, 1.8, [3.6, 4.8], 0.98), (68.2, 1.6, [3.6, 4.8], 0.98))
    G.cut(54.8, 75.35, "brick", zones=[(56, "ashlar"), (60.4, "brick")])
    G.rect(2.4, 6.0, 66.95, 68.0, 0.0, 0.08, "stone")
    for u0, u1 in ((2.35, 2.95), (5.45, 6.05)):
        G.rect(u0, u1, 64.4, 70.2, -0.02, 0.10, "stone")
    bands(G, (60.0, 60.4, 0.12), (63.7, 64.1, 0.08), (73.65, 74.0, 0.10), (74.9, 75.35, 0.25))
    G.corbels(74.0, 74.9, 0.0, 0.2, 0.55, "stone", frac=0.5)
    G.rect(1.6, 6.4, 70.2, 70.5, 0.0, 1.0, "stone")
    G.corbels(69.6, 70.2, 0.0, 0.8, 0.9, "stone", 1.7, 6.3, 0.35)
    for k in range(9):
        G.rect(1.65 + k * 0.58, 1.8 + k * 0.58, 70.5, 71.2, 0.82, 0.96, "stone")
    G.rect(1.6, 6.4, 71.2, 71.4, 0.78, 1.0, "stone")
    body = solid([G.xy(-1.5), G.xy(L + 1.5), G.xy(L + 1.5, -5.0), G.xy(-1.5, -5.0)], 50.0, 75.3)
    with b.trimmed(body):
      for u in (0.75, L - 0.2):
        turret(b, G.xy(u, 0.0), 1.05, 63.9, 75.7, 79.3, [(65.2, 1.4), (68.8, 1.4), (72.2, 1.4)], mat="brick", foot=1.8, a=(math.degrees(math.atan2(G.n[1], G.n[0])),), w=0.5, spike=1.8, seg=16, step=24)
    D = fr((33.75, -2.75), math.degrees(G.rot))
    Q = Roof(b, D, -1.5, 1.5, 83.0, 75.35, 69.4, hip0=72.0, hip1=72.0, crest=True, mat_l="dark")
    Q.eave(-1, [(0.0, 2.6)])
    b.beam((*D(-1.5, 0), 83.4), (*D(1.5, 0), 83.4), 0.10, "cop_d", 0.8)
    Q.eave(1)
    for e in (0, 1):
        Q.hip_eave(e)
    K = Roof(b, fr((35.7, -1.6), 90.0), 0.0, 5.5, 79.1, 75.4, 64.6)      # the little ridge that ties it to the Riverview hip
    for x in (-1.5, 1.5):
        b.spike(D(x, 0), 83.0, 2.0, "cop_d")
    lucarne(b, G.xy(L / 2 - 1.15, 0.0), G.xy(L / 2 + 1.15, 0.0), 75.4, 78.0, 1.6, 2.4, "cop")
    for p, q in ((D(-3.9, 2.9), D(-3.9, -3.4)), (D(3.9, -3.4), D(3.9, 2.9)), (D(3.9, 2.9), D(-3.9, 2.9))):
        Wall(b, p, q).cut(57.0, 75.4, "brick_b")
    b.done()

    b = B("Frontenac Mont-Carmel corner")
    F = fr((-2.8, -22.6), 25.8)
    wing = under(Roof(B("unused"), fr((-28.4, -34.2), 24.5), -2.0, 25.6, 95.02, 83.6, 59.9, hip1=70.0), drop=4.0)
    ROOFS.pop()
    front = solid([(-10.5, -31.9), (0.9, -26.9), (2.2, -27.75), (3.2, -29.9), (-9.0, -35.3)], 75.0, 86.0)      # nothing of it hangs before that wing's wall
    with b.trimmed(wing, front, CORNER, tube((3.25, -27.0), 1.652, 70.0, 83.55)):
        R = Roof(b, F, -6.0, 7.6, 91.61, 83.57, 50.2, hip1=50.1, ze_r=82.2, rib_top=87.6)
    with b.trimmed(CORNER, tube((3.25, -27.0), 1.652, 70.0, 83.55), tube((13.8, -22.8), 1.402, 70.0, 82.45),
                   tube((13.8, -22.8), 1.6, 82.1, 84.2)):      # the two turrets hold the corners
        W = Wall(b, (2.6, -28.7), (14.3, -23.2))
        st = 2.1                                                  # wall u = s - st
        trio = [3.65, 5.2, 7.25, 9.4, 10.9]
        rows(W, (76.9, 1.85, trio, 1.0, {"arch": True, "trim": False}), (74.0, 1.7, trio, 1.0, {"trim": False}),
             (70.6, 2.0, [4.6, 10.25], 1.1), (66.8, 1.9, [4.6, 10.25], 1.1), (62.9, 2.0, [(2.95, 0.9), (4.55, 1.1), (10.2, 1.1), (12.0, 0.9)], 1.1), (59.9, 1.9, [4.5, 7.5, 10.5], 1.1, {"trim": False}))
        for z in (70.8, 67.0, 63.1):
            W.sash(7.45, z, 0.6, 1.5)
        W.cut(56.0, 82.3, "brick", zones=[(57, "ashlar"), (62.3, "brick"), (73.3, "stone"), (79.4, "stone")])
        bands(W, (62.0, 62.4, 0.12), (65.6, 65.9, 0.07), (69.6, 69.9, 0.07), (73.5, 73.85, 0.22), (76.2, 76.45, 0.09), (79.3, 79.7, 0.14))
        broken(W, 81.7, 82.2, 0.22, [(4.3, 2.36), (7.25, 3.06), (10.0, 2.36)])
        W.corbels(72.9, 73.5, 0.0, 0.2, 0.5, "stone", 2.45, 11.2, 0.5)
        for u in (6.1, 8.55):
            pipe(W, u, 58.5, 81.5)
        for u, w, z1, zp in ((4.3, 2.3, 82.0, 83.7), (10.0, 2.3, 82.0, 83.7)):
            gable(b, W, R, u, w, 79.7, z1, zp, [(80.0, 1.5, [(u, 1.0)], {})])
        gable(b, W, R, 7.25, 3.0, 79.7, 83.3, 85.4, [pair(7.25, 80.6, 1.9, 0.95, 0.62)], pin=1.3)
        R.eave(-1, [(4.3 + st, 2.4), (7.25 + st, 3.1), (10.0 + st, 2.4)], s0=4.6, s1=15.4)
    hats(R, -1, [(2.4, 3.6), (5.4, 6.6), (12.2, 6.6)], w=1.15)
    E = Wall(b, F(15.45, -7.85), F(15.45, 6.75))
    ec = [3.0, 6.2, 9.6, 12.6]
    rows(E, (78.4, 1.8, ec, 1.0), (74.4, 1.7, ec, 1.0))
    E.cut(57.0, 82.3, "brick_r", zones=[(73.3, "stone")])
    bands(E, (81.7, 82.2, 0.2), (76.4, 76.7, 0.08))
    R.hip_eave(1)
    n1 = R.k1
    for t, z in ((-2.2, 82.9),):                               # one dormer there (lidar, cc_31)
        s = 7.6 + (91.61 - z) / R.t1
        lucarne(b, F(s, t - 0.6), F(s, t + 0.6), z, z + 1.65, 1.65 / R.t1 + 0.1, 2.0, "cop")
    N = side(b, F, 1, -2.0, 13.4, 6.7)
    cc = [N.at(s) for s in (6.5, 9.5, 12.5)]
    rows(N, (78.6, 1.7, cc, 1.05), (74.8, 1.7, cc, 1.05))
    N.cut(57.0, 83.6, "brick_b")
    bands(N, (83.1, 83.55, 0.16))
    R.eave(1, s0=-1.0, s1=13.0)
    hats(R, 1, [(2.3, 3.9), (5.8, 3.9), (4.9, 6.1)])
    body = solid([(3.5, -28.28), (14.3, -23.2), F(15.4, 6.7), F(2.0, 6.7), (2.18, -27.8)], 69.99, 82.2)
    foot = solid([(2.6, -28.7), (14.3, -23.2), F(15.4, 6.7), F(2.0, 6.7)], 50.0, 70.0)
    with b.trimmed(body, foot, under(R)):
        turret(b, (3.25, -27.0), 1.65, 70.0, 83.6, 89.5, [(71.6, 1.6), (75.0, 1.6), (78.6, 1.7)], foot=1.8, a=(-64, -115, -14), w=0.66, spike=2.2)
        turret(b, (13.8, -22.8), 1.4, 69.9, 82.5, 87.5, [(70.9, 1.5), (73.9, 1.5), (77.0, 1.5), (79.8, 1.5)], foot=1.7, a=(-64, -20, 25), w=0.6, spike=2.0)
    # the square stair tower behind, with the tall pyramid roof
    c = (5.2, -15.4)
    G = fr(c, 25.8)
    J = fr(c, 115.8)
    S = Roof(b, J, 0.05, 2.05, 101.25, 93.25, 71.5, hip0=71.8, hip1=71.8, crest=False, over=0.2)     # a short ridge with a finial at each end (lidar, cc_31)
    for sg in (1, -1):
        S.eave(sg)
        S.hip_eave((sg + 1) // 2)
        hats(S, sg, [(1.05, S.at(94.3))], w=0.95, h=1.25, hat=1.6)
        b.spike(J(1.05 + sg, 0), 101.1, 2.3, "cop_d", r=0.09)
    with b.trimmed(under(R)):
        hs, t0, t1 = 2.55, -2.35, 4.45
        for p, q in ((G(-hs, t0), G(hs, t0)), (G(hs, t0), G(hs, t1)), (G(hs, t1), G(-hs, t1)), (G(-hs, t1), G(-hs, t0))):
            V = Wall(b, p, q)
            m = V.L / 2 - (0.3 if V.L > 6 else 0.0)
            rows(V, (87.05, 1.5, [m - 0.72, m, m + 0.72], 0.56, {"sill": False}))
            V.cut(70.0, 93.2, "brick", zones=[(91.4, "brick_y")])
            bands(V, (88.1, 88.28, 0.04), (91.2, 91.42, 0.07), (91.5, 91.72, 0.10), (92.75, 93.2, 0.09))
            for u, k in ((0, 1), (V.L, -1)):
                V.quoins(u, 85.6, 91.2, k, course=0.5)
                V.quoins(u, 91.72, 92.75, k, course=0.5)
    # red-brown shed roof falling toward the river in front of it, and the wall that carries its foot
    slope(b, (*G(6.0, -2.6), 81.69), (*G(6.0, 6.7), 81.69), (*G(2.5, 6.7), 85.49), (*G(2.5, -2.6), 85.49), mat="dark", thick=0.14, rib=0.62)
    with b.trimmed(SHAFT):
        V = Wall(b, G(5.75, -2.6), G(5.75, 6.7))
        rows(V, (78.6, 1.7, [5.2, 7.6], 1.0), (74.8, 1.7, [5.2, 7.6], 1.0))
        V.cut(57.0, 81.6, "brick")
        bands(V, (81.1, 81.5, 0.10), (77.2, 77.45, 0.07))
    # the wing's main roof runs on past the lower hip and ends in a small brick room with paired lights; a second one stands by the tower
    slope(b, (*G(-3.0, -6.35), 87.72), (*G(3.6, -6.35), 87.72), (*G(2.3, -3.05), 91.68), (*G(-3.0, -3.05), 91.68), rib=0.62, thick=0.12)
    slope(b, (*G(3.7, -6.35), 88.0), (*G(3.7, -2.3), 88.65), (*G(2.3, -2.3), 91.5), (*G(2.3, -3.6), 91.0), rib=0.62, thick=0.12)
    b.beam((*G(-2.7, -3.0), 91.66), (*G(2.4, -3.0), 91.66), 0.24, "cop_d")
    V = Wall(b, G(3.35, -6.0), G(3.35, -2.3))
    rows(V, (86.6, 1.0, pairs([2.4], 0.42), 0.55, {"sill": False}))
    V.cut(82.0, 88.4, "brick")
    V.quoins(0, 84.0, 87.8, 1, course=0.45)
    bands(V, (88.1, 88.4, 0.08))
    V = Wall(b, G(-1.5, -6.0), G(3.35, -6.0))
    V.cut(80.0, 88.0, "brick")
    V.quoins(V.L, 84.0, 87.8, -1, course=0.45)
    b.f([(*G(3.35, -2.3), 82.0), (*G(2.5, -2.3), 82.0), (*G(2.5, -2.3), 90.8), (*G(3.35, -2.3), 88.7)], "brick")
    V = Wall(b, G(2.75, 4.45), G(2.75, 6.65))
    rows(V, (87.05, 1.0, pairs([1.05], 0.36), 0.5, {"sill": False}))
    V.cut(80.0, 88.7, "brick")
    bands(V, (88.4, 88.7, 0.08))
    slope(b, (*G(3.05, 4.3), 88.65), (*G(3.05, 6.65), 88.65), (*G(1.4, 6.65), 90.1), (*G(1.4, 4.3), 90.1), rib=0.55, thick=0.12)
    b.f([(*G(2.75, 6.65), 80.0), (*G(2.75, 6.65), 88.7), (*G(1.4, 6.65), 90.0), (*G(1.4, 6.65), 80.0)], "brick")
    return b.done()


def mont_carmel():
    """The long Mont-Carmel front with its arcade, crow-stepped stone dormers and brick chimneys."""
    b = B("Frontenac Mont-Carmel wing")
    F = fr((-28.4, -34.2), 24.5)
    R = Roof(b, F, -2.0, 25.6, 95.02, 83.6, 59.9, hip1=70.0)
    with b.trimmed(tube((3.25, -27.0), 1.652, 70.0, 83.55)):        # the corner turret stands before its last hand's breadth
        W = Wall(b, (-25.0, -39.7), (1.9, -27.8))
        st = 0.85
        cols = [(1.25, 1.1), (7.3, 1.05), (8.7, 1.05), (14.6, 1.05), (16.0, 1.05), (21.9, 1.05), (23.3, 1.05), (28.3, 1.1)]
        rows(W, (80.1, 1.75, cols, 1.05, {"trim": False}), (76.5, 1.9, cols, 1.05), (73.1, 1.9, cols, 1.05), (69.7, 1.9, cols, 1.05), (66.95, 1.5, cols, 1.05))
        for u in (4.2, 11.4, 18.7, 26.1):
            for z in (76.7, 73.3, 69.9):
                W.sash(u, z, 0.5, 1.5)
        arches = [(3.15, 2.5, 62.4, 2.7), (7.6, 2.9, 62.0, 3.1), (12.3, 2.8, 61.7, 3.3), (16.5, 2.0, 61.5, 3.2), (22.5, 5.4, 60.0, 5.1), (28.3, 1.7, 60.5, 3.6)]
        for u, w, z, h in arches:
            W.hole(arch_poly(u, z, w, h, 0.32 * w, n=10), 1.1, "none" if w > 5 else "dark_d" if w > 2.4 else pane(), "ashlar")
            W.archivolt(u, z + h - 0.32 * w, w / 2, w / 2 + 0.42, 0.10, "stone", 10, k=0.64)
            if 2.4 < w < 5:
                n = 5
                for k in range(1, n):
                    x = u - w / 2 + w * k / n
                    b.beam(W.p(x, z, -0.7), W.p(x, z + h - 0.4, -0.7), 0.06, "joinery")
        W.cut(57.5, 83.65, "brick", zones=[(58.5, "ashlar"), (65.95, "brick"), (72.4, "brick_y"), (72.95, "brick"), (75.6, "brick_y"), (76.3, "brick"), (79.6, "stone")])
        bands(W, (66.1, 66.55, 0.30), (72.0, 72.2, 0.06), (72.8, 73.0, 0.07), (75.2, 75.4, 0.06), (76.2, 76.42, 0.07), (79.15, 79.55, 0.34), (81.95, 82.2, 0.10), (82.75, 83.2, 0.24))
        W.corbels(65.55, 66.12, 0.0, 0.28, 0.6, "stone", frac=0.5)
        W.corbels(78.7, 79.18, 0.0, 0.32, 0.55, "stone", frac=0.5)
        for u in (5.6, 13.0, 20.4):
            pipe(W, u, 62.0, 83.0)
        for u in (7.3, 14.7, 21.9):
            crow(b, W, R, u, 4.4, 82.9, 86.3, 3.5, 1.9, 89.2, 91.3, (83.4, 1.9), (87.0, 1.5))
        R.eave(-1, [(u + st, 4.5) for u in (7.3, 14.7, 21.9)], s0=0.6, s1=27.6)
    tz = R.at
    hats(R, -1, [(u + st, tz(83.7)) for u in (1.6, 3.9, 11.0, 18.3, 25.9)], w=1.15, h=1.6, hat=1.7)
    for u in (3.0, 11.0, 18.3, 25.2):                         # low eyebrow vents higher up the slope
        R.lucarne(-1, u + st, tz(89.4), w=1.0, h=0.7, hat=0.9, louvre=True)
    N = side(b, F, 1, 7.0, 29.0, 6.6)
    cc = [N.at(s) for s in (7.9, 21.9, 24.0, 27.4)]
    rows(N, *[(z, 1.75, cc, 1.05) for z in (80.2, 76.6, 73.1, 69.6)])
    N.hole(arch_poly(N.at(23.35), 59.6, 5.2, 5.2, 1.7, n=10), 0.6, "none", "ashlar")
    N.archivolt(N.at(23.35), 63.1, 2.6, 3.1, 0.1, "stone", 10, k=1.7 / 2.6)
    tunnel(b, F, 23.35, 5.2, -5.6, 6.1, 60.0, 59.6, 5.15, 1.7)
    N.cut(57.0, 83.65, "brick_b", zones=[(58, "ashlar"), (66.4, "brick_b")])
    bands(N, (83.1, 83.6, 0.18), (79.2, 79.5, 0.08), (75.6, 75.9, 0.08), (72.1, 72.4, 0.08))
    R.eave(1, [(12.8, 13.4)], s0=4.5, s1=27.0)
    hats(R, 1, [(4.7, 5.15), (22.7, 6.4), (25.7, 6.4)])
    X = Roof(b, fr(F(12.8, 0.0), 114.5), 0.5, 8.26, 95.05, 83.6, 60.0)       # the cross roof on the court side (planes 69, 91)
    V = Wall(b, F(12.8 + 6.62, 8.3), F(12.8 - 6.62, 8.3))
    m = V.L / 2
    rows(V, *[(z, 1.75, pairs([m - 3.6, m, m + 3.6], 0.72), 1.02) for z in (80.2, 76.6, 73.1, 69.6, 66.0)], (84.6, 1.8, pairs([m], 0.72), 1.02), (88.4, 1.6, [m], 0.95, {"arch": True}))
    V.cut(57.0, 95.2, "brick_b", outline=[(0, 57.0), (V.L, 57.0), (V.L, 83.7), (m, 95.2), (0, 83.7)])
    bands(V, (79.2, 79.5, 0.08), (75.6, 75.9, 0.08), (72.1, 72.4, 0.08))
    for u0 in (-0.1, V.L + 0.1):
        coping(V, u0, 83.6, m, 95.15, 0.35, -0.4, 0.12, "stone")
    for s in (12.8 - 6.62, 12.8 + 6.62):
        q = [(*F(s, 6.5), 57.0), (*F(s, 6.5), 83.6), (*F(s, 8.3), 83.6), (*F(s, 8.3), 57.0)]
        b.f(q if s < 12.8 else q[::-1], "brick_b")
    c = (-14.3, -20.8)                                         # stair tower with a pyramid roof
    H = fr(c, 24.5)
    with b.trimmed(solid([F(12.8 - 6.62, 0.0), F(12.8 + 6.62, 0.0), F(12.8 + 6.62, 8.3), F(12.8 - 6.62, 8.3)], 50.0, 83.6), under(X),
                   solid([F(0.0, -6.6), F(27.0, -6.6), F(27.0, 6.6), F(0.0, 6.6)], 50.0, 83.6), under(R)):
        for p, q in ((H(2.6, -2.6), H(2.6, 2.6)), (H(2.6, 2.6), H(-2.6, 2.6)), (H(-2.6, 2.6), H(-2.6, -2.6))):
            E = Wall(b, p, q)
            rows(E, (84.4, 1.7, [1.85, 3.35], 0.95), (79.0, 1.7, [2.6], 1.0), (74.0, 1.7, [2.6], 1.0), (69.0, 1.7, [2.6], 1.0))
            E.cut(57.0, 87.9, "brick_r")
            bands(E, (87.4, 87.9, 0.2), (83.6, 83.9, 0.07))
    pyramid(b, c, 2.6, H.rad, 87.95, 95.6, spike=1.6)
    flat(b, [(-23.6, -24.6), (-26.4, -23.5), (-27.8, -27.0), (-25.0, -28.2)], 86.7, par=0.5)
    b.poly_prism([(-23.6, -24.6), (-26.4, -23.5), (-27.8, -27.0), (-25.0, -28.2)], 57, 86.6, "brick_b", cap=False)
    E = Wall(b, F(29.75, -6.6), F(29.75, 6.6))
    E.cut(60.0, 83.65, "brick_r")
    R.hip_eave(1)
    for s in (4.4, 19.2):
        chimney(b, F(s, 0.0), (1.5, 1.1), F.rad, 93.0, 98.6)
    return b.done()


def carriage_tower():
    """The great square tower over the carriage arch on rue Mont-Carmel."""
    b = B("Frontenac carriage tower")
    F = fr((-35.45, -37.8), 26.5)
    # centre bay, brick with a stone strip of triple windows, over the big arch
    W = side(b, F, -1, -5.55, 5.55, 7.6)
    m = 5.55
    W.hole(arch_poly(m, 60.8, 5.2, 6.4, 1.9, n=10), 1.4, "none", "ashlar")
    tunnel(b, F, 0.0, 5.2, -6.3, 6.3, 60.8, 60.8, 6.35, 1.9)
    W.archivolt(m, 65.3, 2.6, 3.25, 0.16, "stone", 12, k=1.9 / 2.6)
    W.hole(arch_poly(m + 4.35, 60.8, 1.5, 3.2, 0.5), 0.5, "joinery", "ashlar")
    W.hole(arch_poly(m - 4.35, 60.8, 1.5, 3.2, 0.5), 0.5, pane(), "ashlar")
    tri = [m - 1.45, m, m + 1.45]
    rows(W, *[(z, 1.75, tri, 1.12) for z in (83.0, 80.0, 76.6, 73.4, 70.1)])
    W.cut(58.5, 87.0, "brick", zones=[(59, "ashlar"), (68.2, "brick")])
    for u0, u1 in ((m - 2.45, m - 2.05), (m + 2.05, m + 2.45)):
        W.rect(u0, u1, 69.0, 86.0, -0.02, 0.14, "stone")
    for z0, z1 in ((71.95, 73.3), (75.3, 76.45), (78.5, 79.85), (81.9, 82.85)):
        W.rect(m - 2.05, m + 2.05, z0, z1, -0.02, 0.05, "stone")
    bands(W, (68.0, 68.95, 0.32), (79.2, 79.5, 0.07), (72.1, 72.4, 0.07))
    W.corbels(67.4, 68.02, 0.0, 0.3, 0.55, "stone", frac=0.5)
    for u, k in ((0, 1), (W.L, -1)):
        W.quoins(u, 69.0, 86.5, k, course=0.5)
    # court front, plainer
    C = side(b, F, 1, -5.55, 5.55, 7.6)
    rows(C, *[(z, 1.75, tri, 1.12) for z in (83.0, 80.0, 76.6, 73.4, 70.1)])
    C.hole(arch_poly(m, 60.8, 5.2, 6.4, 1.9, n=10), 1.4, "none", "ashlar")
    C.archivolt(m, 65.3, 2.6, 3.1, 0.1, "stone", 12, k=1.9 / 2.6)
    C.cut(57.0, 87.0, "brick_b", zones=[(58, "ashlar"), (68.4, "brick_b")])
    bands(C, (79.2, 79.5, 0.07), (72.1, 72.4, 0.07))
    for sg, f in ((-1, W), (1, C)):                          # the bays either side of the centre
        for s0, s1 in ((-8.0, -5.55), (5.55, 8.0)):
            V = side(b, F, sg, s0, s1, 6.8)
            rows(V, *[(z, 1.75, [V.L / 2], 0.95) for z in (89.0, 85.0, 81.2, 77.6, 74.0, 70.4)])
            V.cut(58.0, 92.7, "brick_r")
            bands(V, (92.1, 92.7, 0.16), (87.6, 87.9, 0.08), (79.2, 79.5, 0.07), (72.1, 72.4, 0.07))
        for s in (-5.55, 5.55):
            p, q = F(s, sg * 6.7), F(s, sg * 7.6)
            b.f([(*p, 58), (*q, 58), (*q, 87), (*p, 87)][::-1 if s * sg < 0 else 1], "stone")
    for s in (-8.0, 8.0):
        V = Wall(b, F(s, -6.8), F(s, 6.8)) if s > 0 else Wall(b, F(s, 6.8), F(s, -6.8))
        rows(V, (89.0, 1.75, [2.6, 5.4, 8.2, 11.0], 0.95), (97.0 - 11.4, 1.75, [2.6, 11.0], 0.95))
        V.cut(58.0, 92.7, "brick_r")
        bands(V, (92.1, 92.7, 0.16), (87.6, 87.9, 0.08))
    # the stone storey on its machicolations
    for sg in (-1, 1):
        V = side(b, F, sg, -6.3, 6.3, 9.0)
        m = 6.3
        rows(V, (89.7, 1.95, [m - 3.0, m, m + 3.0], 1.15, {"arch": True, "trim": False}))
        V.cut(87.4, 93.3, "stone")
        V.corbels(86.3, 87.7, -1.4, 0.0, 0.86, "stone", frac=0.42)
        b.f([V.p(0, 87.4, 0), V.p(0, 87.4, -1.5), V.p(V.L, 87.4, -1.5), V.p(V.L, 87.4, 0)], "stone_d")
        for u in (0.0, V.L):
            q = [V.p(u, 87.4, 0), V.p(u, 93.3, 0), V.p(u, 93.3, -2.3), V.p(u, 87.4, -2.3)]
            b.f(q if u else q[::-1], "stone")
        bands(V, (88.6, 88.85, 0.10), (92.7, 93.3, 0.2))
        for u in (m - 3.0, m, m + 3.0):
            V.archivolt(u, 91.07, 0.58, 0.86, 0.06, "stone_d", 8)
    # the tall roof: ridge across the wing, a flared skirt over the stone storey
    G = fr((-35.45, -37.8), 116.5)
    R = Roof(b, G, -2.65, 2.65, 112.2, 94.8, 74.8, hip0=74.7, hip1=74.7, crest=True)
    for sg in (-1, 1):
        q = lambda s, t, z: (*F(s, t), z)
        e0, e1 = q(-6.6, sg * 9.35, 93.35), q(6.6, sg * 9.35, 93.35)
        r0, r1 = q(-4.75, sg * 7.4, 94.85), q(4.75, sg * 7.4, 94.85)
        slope(b, *((e0, e1, r1, r0) if sg < 0 else (e1, e0, r0, r1)), rib=0.66)
        for s in (-1, 1):
            a, c = q(s * 6.6, sg * 9.35, 93.35), q(s * 6.6, sg * 6.0, 93.35)
            slope(b, *((a, c, q(s * 4.75, sg * 6.0, 94.85), q(s * 4.75, sg * 7.4, 94.85)) if s * sg < 0 else (c, a, q(s * 4.75, sg * 7.4, 94.85), q(s * 4.75, sg * 6.0, 94.85))), rib=0.66)
        V = side(b, F, sg, -6.3, 6.3, 9.0)
        # the stepped stone dormer on the skirt with two small copper ones beside it
        V2 = side(b, F, sg, -2.0, 2.0, 8.1)
        rows(V2, (94.6, 1.9, [1.35, 2.65], 0.98), (97.4, 1.4, [2.0], 0.8, {"arch": True}))
        out = [(0, 93.2), (4.0, 93.2), (4.0, 96.9), (3.4, 96.9), (3.4, 97.7), (2.9, 97.7), (2.9, 98.5), (2.0, 99.9), (1.1, 98.5), (1.1, 97.7), (0.6, 97.7), (0.6, 96.9), (0, 96.9)]
        V2.cut(93.2, 99.9, "stone", outline=out)
        slab(V2, out, 0.5, "stone")
        V2.prism([(0.1, 93.2), (3.9, 93.2), (3.9, 96.8), (2.0, 98.6), (0.1, 96.8)], -2.4, -0.505, "cop", front=False)
        for x, z in ((0.3, 96.9), (3.7, 96.9), (2.0, 99.8)):
            acorn(b, V2.xy(x, -0.25), z, 0.9, 0.16)
        for x in (-3.4, 7.4):
            lucarne(b, V2.xy(x - 0.55, -0.6), V2.xy(x + 0.55, -0.6), 94.5, 96.2, 1.0, 2.0, "cop")
        for x, z in ((0.0, 102.4), (-1.1, 106.2), (1.1, 106.2)):
            t = 2.65 + (112.2 - z) / R.t0
            lucarne(b, *((F(x - 0.5, -t), F(x + 0.5, -t)) if sg < 0 else (F(x + 0.5, t), F(x - 0.5, t))), z, z + 1.35, 0.6, 1.7, "cop")
    for s in (-2.65, 2.65):
        c = G(s, 0)
        b.lathe(c, [(0.5, 111.6), (0.28, 113.2), (0.40, 113.4), (0.40, 113.6), (0.12, 113.9), (0.02, 117.0)], "cop_d", 8)
    b.beam((*G(-2.6, 0), 112.25), (*G(2.6, 0), 112.25), 0.2, "cop_d")
    for sg in (-1, 1):                                       # the glazed band under the ridge (cc_31, cc_06)
        n = 10
        for k in range(n):
            q = []
            for z in (108.95, 111.45):
                half = 2.65 + (112.2 - z) / 3.66 - 0.35
                y = sg * ((112.2 - z) / R.T + 0.10)
                q += [(*G(-half + 2 * half * (k + e) / n, y), z + 0.03) for e in (0.05, 0.95)]
            f = [q[0], q[1], q[3], q[2]]
            b.f(f if sg < 0 else f[::-1], "skylight")
    # corner roofs; the fourth corner carries the boiler chimney
    for s, t in ((-5.65, -5.0), (5.65, -5.0), (-5.65, 5.0)):
        Q = Roof(b, fr(F(s, t), 116.5), -0.55, 0.55, 101.9, 92.7, 73.0, hip0=74.5, hip1=74.5)
        for e in (0, 1):
            Q.hip_eave(e)
        Q.eave(1)
        Q.eave(-1)
        for x in (-0.55, 0.55):
            b.spike(fr(F(s, t), 116.5)(x, 0), 101.8, 2.2, "cop_d")
        sg = 1 if t > 0 else -1
        tt = abs(t) + 0.55 + (101.9 - 94.0) / Q.t0
        lucarne(b, *((F(s - 0.5, -tt), F(s + 0.5, -tt)) if sg < 0 else (F(s + 0.5, tt), F(s - 0.5, tt))), 94.0, 95.6, 0.7, 1.9, "cop")
    c = (-32.4, -33.0)                                       # boiler chimney: striped base, copper-clad eight-sided shaft, steel flue (cc_31)
    b.box((*c, 88.0), (2.75, 2.5, 17.1), F.rad, "brick")
    for z in (93.6, 95.2, 96.8, 98.4, 100.0, 101.6, 103.2, 104.7):
        b.box((*c, z), (2.86, 2.6, 0.42), F.rad, "stone", bottom=True)
    H = fr(c, 26.5)
    for x in (-1.16, 1.16):
        for y in (-1.03, 1.03):
            b.box((*H(x, y), 93.0), (0.5, 0.5, 12.1), F.rad, "stone")
    b.lathe(c, [(1.55, 105.1), (1.5, 105.4), (1.28, 106.6), (1.36, 106.7), (1.36, 106.95), (1.14, 107.05), (1.14, 111.0), (1.26, 111.1), (1.26, 111.25), (1.14, 111.3), (1.14, 112.0),
                (1.32, 112.1), (1.32, 112.55), (0.4, 112.62)], ["cop_d", "cop_d", "cop_d", "cop_d", "cop", "cop", "cop_d", "cop_d", "cop", "cop", "gutter", "gutter", "gutter"], 8, ph=F.rad + PI / 8)
    for k in range(8):
        a = F.rad + PI / 8 + 2 * PI * k / 8
        p = (c[0] + 1.14 * math.cos(a), c[1] + 1.14 * math.sin(a))
        b.beam((*p, 107.0), (*p, 111.1), 0.1, "cop_d")
    b.lathe(c, [(0.42, 112.5), (0.42, 113.0), (0.26, 113.9)], "steel", 12, cap_top=True)
    c = (-30.5, -31.4)
    b.box((*c, 84.0), (3.3, 3.3, 16.2), F.rad, "brick_r")
    H = fr(c, 26.5)
    for p, q in ((H(-1.65, -1.65), H(1.65, -1.65)), (H(1.65, -1.65), H(1.65, 1.65)), (H(1.65, 1.65), H(-1.65, 1.65))):
        V = Wall(b, p, q, 0.02)
        V.rect(0, V.L, 99.7, 100.25, 0, 0.2, "stone")
        V.rect(0, V.L, 96.3, 96.6, 0, 0.08, "stone")
        V.plate(1.1, 2.2, 97.2, 99.0, 0.02, "pane")
        for z0, z1 in ((97.02, 97.2), (99.0, 99.25)):
            V.rect(0.9, 2.4, z0, z1, 0, 0.08, "stone")
    pyramid(b, c, 1.65, F.rad, 100.3, 105.2, spike=1.8)
    return b.done()


def west_side():
    """The link, the corner pavilions over rue Mont-Carmel and rue Haldimand, and the flat-roofed Claude-Pratte wing of 1993."""
    b = B("Frontenac Mont-Carmel link")
    G = fr((-58.3, -46.7), -61.9)                             # the south pavilion's plan and roof: the link stops at both
    k = (99.03 - 85.8) / math.tan(math.radians(70.0))
    pav = solid([G(-k, -7.35), G(5.1 + k, -7.35), G(5.1 + k, 7.35), G(-k, 7.35)], 50.0, 85.7)
    F2 = fr((-64.6, -21.6), -62.6)
    between = solid([F2(7.0, -8.0), F2(25.5, -8.0), F2(25.5, 8.0), F2(7.0, 8.0)], 50.0, 84.9)
    F = fr((-53.6, -47.0), 27.7)
    cap = under(Roof(B("unused"), G, 0.0, 5.1, 99.03, 85.8, 61.0, hip0=70.0, hip1=70.0))
    ROOFS.pop()
    with b.trimmed(cap):
        R = Roof(b, F, -2.1, 15.8, 95.21, 83.55, 60.5, ze_r=82.2)
    W = Wall(b, (-47.1, -52.7), (-39.8, -48.6))
    cols = [2.5, 4.0, 6.0, 7.45]
    rows(W, *[(z, 1.8, cols, 1.0) for z in (79.0, 75.6, 72.2, 68.8)])
    W.cut(60.0, 82.3, "brick", zones=[(61, "ashlar"), (67.6, "brick")])
    bands(W, (67.2, 67.7, 0.2), (71.2, 71.5, 0.07), (74.6, 74.9, 0.07), (78.1, 78.4, 0.07), (81.5, 82.2, 0.2))
    gable(b, W, R, 5.0, 3.4, 82.1, 85.6, 88.6, [pair(5.0, 83.0, 1.8, 1.0, 0.66)], pin=1.2)
    R.eave(-1, [(8.7, 3.5)], s0=5.0, s1=12.5)
    hats(R, -1, [(4.6, 5.8), (8.7, 4.3), (12.4, 5.8)])
    with b.trimmed(between, pav):
        N = side(b, F, 1, 4.0, 17.0, 6.6)
        cc = [N.at(s) for s in (6.0, 9.0, 12.0)]
        rows(N, *[(z, 1.75, cc, 1.05) for z in (80.0, 76.5, 73.0, 69.5)])
        N.cut(58.0, 83.6, "brick_b")
        bands(N, (83.1, 83.6, 0.16), (79.2, 79.5, 0.07), (75.6, 75.9, 0.07))
    R.eave(1, s0=5.0, s1=11.5)
    hats(R, 1, [(8.2, 6.4), (10.1, 4.6)])
    own = solid([(-47.1, -52.7), (-39.8, -48.6), (-43.1, -42.7), (-50.4, -46.8)], 50.0, 82.1)
    with b.trimmed(pav, own):
        turret(b, (-47.77, -51.48), 2.6, 78.9, 86.0, 94.7, [(80.0, 1.6), (83.0, 2.0)], foot=3.4, a=(-62, -98, -26, 10, -134), w=0.82, spike=3.2, seg=24, step=15)
    b.done()

    b = B("Frontenac Haldimand pavilions")
    # south pavilion
    G = fr((-58.3, -46.7), -61.9)
    P = Roof(b, G, 0.0, 5.1, 99.03, 85.8, 61.0, hip0=70.0, hip1=70.0)
    k = P.k1
    S = Wall(b, G(5.1 + k, -7.35), G(5.1 + k, 7.35))
    c0 = 7.35
    five = [c0 - 5.7, c0 - 2.5, c0 + 0.2, c0 + 2.9, c0 + 5.6]
    rows(S, (79.9, 1.6, five, 1.05, {"trim": False}), (76.3, 1.8, five, 1.05), (72.8, 1.8, five, 1.05), (69.4, 1.8, five, 1.05))
    S.hole(arch_poly(c0 - 3.0, 65.0, 2.4, 3.0, 0.8), 0.8, "dark_d", "ashlar")
    S.hole(arch_poly(c0 + 3.0, 65.0, 2.4, 3.0, 0.8), 0.8, "dark_d", "ashlar")
    S.cut(62.0, 85.38, "brick", zones=[(63, "ashlar"), (68.7, "brick"), (79.0, "stone"), (82.0, "stone")])
    bands(S, (68.5, 68.95, 0.2), (71.8, 72.1, 0.07), (75.2, 75.5, 0.07), (78.9, 79.3, 0.24), (81.9, 82.2, 0.1), (85.2, 85.8, 0.25))
    S.corbels(78.4, 78.95, 0.0, 0.22, 0.55, "stone", frac=0.5)
    gablet(b, S, c0, 4.2, 82.2, 86.2, 86.3, None, 1.2, rows=[pair(c0, 83.1, 1.8, 1.05, 0.7)], niche=False, d=0.12, fin=0, pin=1.2)
    gablet(b, S, c0, 2.7, 86.45, 88.6, 90.6, None, 2.2, rows=[(86.6, 1.6, [(c0, 0.95)], {"arch": True})], niche=False, d=0.08, fin=1.0)
    gable(b, S, P, c0 - 5.2, 2.4, 82.2, 85.9, 87.7, [(83.2, 1.7, [(c0 - 5.2, 1.05)], {})])
    P.hip_eave(1)
    P.hip_eave(0)
    E = side(b, G, 1, -k, 5.1 + k, 7.35)
    rows(E, (79.9, 1.6, [2.4, 5.6, 9.0], 1.0), (76.3, 1.8, [2.4, 5.6, 9.0], 1.0))
    E.cut(62.0, 85.38, "brick_r")
    bands(E, (85.2, 85.8, 0.2), (78.9, 79.3, 0.12))
    V = side(b, G, -1, -k, 5.1 + k, 7.35)
    rows(V, (79.9, 1.6, [3.0, 7.0, 11.5], 1.05), (83.0, 1.7, [3.0, 7.0, 11.5], 1.05))
    V.cut(62.0, 85.38, "brick_r")
    bands(V, (85.2, 85.8, 0.2), (82.0, 82.3, 0.1))
    for sg in (1, -1):
        P.eave(sg)
        hats(P, sg, [(0.6, P.at(87.0)), (4.4, P.at(87.0)), (2.5, P.at(91.5))])
    for x in (0.0, 5.1):
        b.spike(G(x, 0), 98.9, 3.0, "cop_d", r=0.11)
    # the wing between the two pavilions
    F = fr((-64.6, -21.6), -62.6)
    R = Roof(b, F, -3.5, 28.0, 95.05, 84.95, 51.6)
    for sg in (1, -1):
        V = side(b, F, sg, 7.0, 25.5, 8.0)
        cc = [V.at(s) for s in (9.0, 12.2, 15.4, 18.6, 21.8)]
        rows(V, *[(z, 1.75, cc, 1.05) for z in ((81.4,) if sg < 0 else (81.4, 77.8, 74.2, 70.6))])
        V.cut(58.0, 85.0, "brick_b")
        bands(V, (84.4, 84.95, 0.18), (80.4, 80.7, 0.08))
        R.eave(sg, s0=9.2, s1=22.4)
        hats(R, sg, [(s, 7.9) for s in (11.0, 15.0, 19.0)], w=2.0, h=1.7, hat=1.9)
        hats(R, sg, [(s, 6.0) for s in (9.0, 13.0, 16.9)], h=1.6, hat=1.7)
    # the north pavilion, in dark copper
    H = fr((-69.4, -12.4), -63.6)
    Q = Roof(b, H, 0.0, 6.93, 102.63, 86.3, 58.0, hip0=70.0, hip1=70.0, mat="dark", slats=(97.8, 100.8))
    k, h = Q.k0, Q.hl
    Q2 = Roof(b, H, -4.17, 0.5, 95.3, 83.1, 57.9, hip0=70.0, mat="dark")       # planes 199, 235
    k2, h2 = 4.17 + Q2.k0, Q2.hl
    A = Wall(b, H(-k2, h2), H(-k2, -h2))
    c0 = h2
    six = pairs([c0 - 4.9, c0, c0 + 4.9], 0.78)
    rows(A, *[(z, 1.85, six, 1.08) for z in (78.6, 74.9, 71.2, 67.4, 63.6)])
    A.cut(55.0, 83.15, "brick", zones=[(56, "ashlar"), (62.6, "brick"), (77.7, "stone")])
    bands(A, (62.4, 62.9, 0.14), (66.6, 66.9, 0.07), (70.3, 70.6, 0.07), (74.0, 74.3, 0.07), (77.5, 78.0, 0.2), (82.5, 83.1, 0.25))
    A.corbels(77.05, 77.55, 0.0, 0.18, 0.55, "stone", frac=0.5)
    gablet(b, A, c0, 4.0, 83.0, 86.4, 86.5, None, 1.4, rmat="dark", rows=[pair(c0, 83.8, 1.8, 1.05, 0.7)], niche=False, d=0.12, fin=0, pin=1.2)
    gablet(b, A, c0, 2.5, 86.4, 88.7, 90.8, None, 2.6, rmat="dark", rows=[(86.8, 1.5, [(c0, 0.95)], {"arch": True})], niche=False, d=0.08, fin=1.0)
    Q2.hip_eave(0)
    for sg in (1, -1):
        V = side(b, H, sg, -k2, -k + 0.1, h2)
        V.cut(55.0, 83.15, "brick_r")
        bands(V, (82.5, 83.1, 0.2), (77.5, 78.0, 0.14))
        Q2.eave(sg, s1=-k)
    for sg in (1, -1):                                         # the shoulders of the main block beside the bay
        V = Wall(b, H(-k, h), H(-k, h2)) if sg > 0 else Wall(b, H(-k, -h2), H(-k, -h))
        V.cut(56.0, 86.35, "brick")
        bands(V, (85.7, 86.3, 0.22), (80.4, 80.9, 0.16))
    Z = Wall(b, H(6.93 + k, -h), H(6.93 + k, h))
    rows(Z, (81.6, 1.85, [2.4, 17.9], 1.05))
    Z.cut(58.0, 86.35, "brick_b")
    bands(Z, (85.7, 86.3, 0.2))
    for sg in (1, -1):
        V = side(b, H, sg, -k, 6.93 + k, h)
        cc = pairs([4.6, 9.4, 14.2], 0.76)
        rows(V, *[(z, 1.85, cc, 1.05) for z in ((81.6,) if sg < 0 else (81.6, 77.8, 74.0, 70.2))])
        V.cut(57.0, 86.35, "brick_r", zones=[(80.6, "stone")])
        bands(V, (80.4, 80.9, 0.16), (85.7, 86.3, 0.22))
        Q.eave(sg)
        if sg > 0:
            gable(b, V, Q, 9.4, 3.6, 86.2, 90.0, 93.0, [pair(9.4, 87.0, 1.9, 1.0, 0.66)], rmat="dark")
        hats(Q, sg, [(0.2, 9.1), (6.7, 8.9)], h=1.6, hat=1.8)
        hats(Q, sg, [(1.2, 6.2), (5.7, 6.2)], h=1.4, hat=1.6)
    for e in (0, 1):
        Q.hip_eave(e)
        sg = 1 if e else -1
        for t, z in (((-5.4, 87.4), (5.4, 87.4), (0.0, 95.4), (0.0, 87.4)) if e else ((0.0, 96.4),)):
            s = (6.93 if e else 0) + sg * (102.63 - z) / Q.t0
            lucarne(b, *((H(s, t - 0.6), H(s, t + 0.6)) if e else (H(s, t + 0.6), H(s, t - 0.6))), z, z + 1.7, 0.8, 2.2, "dark")
    for x in (0.0, 6.93):
        b.spike(H(x, 0), 102.5, 3.4, "dark_d", r=0.12)
    b.done()

    b = B("Frontenac Claude-Pratte wing")
    hi = [(-81.5, -9.6), (-94.7, -15.9), (-85.3, -34.7), (-77.5, -51.3), (-71.4, -63.6), (-59.6, -57.6), (-66.6, -43.6), (-63.0, -42.6), (-72.0, -26.0)]
    lo = [(-84.0, -9.0), (-94.3, -14.2), (-98.0, -17.0), (-88.6, -35.6), (-73.9, -63.9), (-71.0, -65.0), (-59.6, -59.4), (-60.0, -57.0), (-80.0, -40.0)]
    gar = 0
    deck = [solid(p, 50.0, 73.803) for p in ([(-84.0, -9.0), (-94.3, -14.2), (-98.0, -17.0), (-88.6, -35.6), (-80.0, -40.0)],
                                             [(-88.6, -35.6), (-73.9, -63.9), (-71.0, -65.0), (-59.6, -59.4), (-60.0, -57.0), (-80.0, -40.0)])]
    for P, z0, z1, ru, top in ((lo, 55.0, 73.85, 1, 0), (hi, 70.0, 77.9, 0, 1)):
        with b.trimmed(pav, tube((-72.4, -63.9), 1.84 if ru else 1.902, 68.7, 79.6), *([] if ru else deck)):           # both stop at the pavilion; the upper storey stands on the lower roof
            P = P if pf.signed_area(P) > 0 else P[::-1]
            for i in range(len(P)):
                W = Wall(b, P[i], P[(i + 1) % len(P)])
                west = W.n[0] < -0.5 and W.L > 9
                n = max(1, int(round(W.L / 6.0)))
                us = [W.L * (k + 0.5) / n for k in range(n)]
                if ru:
                    if west or W.n[1] > 0.8 or W.n[1] < -0.8:
                        if W.L > 5:
                            rows(W, *[(z, 1.75, pairs(us, 0.72), 1.05) for z in (71.2, 67.8)])
                            for u in [W.L * k / n for k in range(1, n)]:
                                for z in (71.4, 68.0):
                                    W.sash(u, z, 0.45, 1.4)
                        if west:                                   # garage arches in the rubble base (cc_27)
                            for u in us[1:-1]:
                                g = 63.3 + (W.xy(u)[1] + 20) * -0.08
                                W.hole(arch_poly(u, min(63.6, g), 3.2, 2.9, 0.9), 0.9, "dark_d", "stone")
                                W.archivolt(u, min(63.6, g) + 2.0, 1.6, 2.0, 0.08, "stone", 10, k=0.9 / 1.6)
                    W.cut(z0, 73.7, "brick", zones=[(56, "rubble"), (66.9, "brick"), (70.4, "brick_y"), (71.0, "brick")])
                    bands(W, (66.7, 67.1, 0.14), (70.15, 70.4, 0.05), (73.3, 73.696, 0.14))
                    W.rect(-0.05, W.L + 0.05, 74.55, 74.8, -0.4, 0.10, "stone")
                    W.rect(0, W.L, 73.7, 74.546, -0.35, 0.03, "brick_r")
                else:
                    if W.L > 5 and W.n[0] < 0.6:
                        rows(W, (74.7, 1.75, pairs(us, 0.72), 1.05))
                    W.cut(z0, 77.6, "brick", zones=[(74.4, "brick")])
                    bands(W, (77.2, 77.6, 0.14))
                    W.rect(-0.05, W.L + 0.05, 78.75, 79.0, -0.5, 0.12, "stone")
                    W.rect(0, W.L, 77.604, 78.746, -0.45, 0.03, "brick_r")
            with b.trimmed(tube((-72.4, -63.9), 1.905, 68.7, 79.6)):
                b.poly_prism(inset(P, 0.36 if ru else 0.46), z1 - 0.3, z1 - 0.05, "flat")      # between the parapets
    with b.trimmed(pav):
        b.poly_prism([(-66.8, -46.8), (-70.8, -48.9), (-65.5, -59.1), (-60.5, -56.5)], 77.5, 79.95, "brick_b", top="flat")
    hi_c = solid([(-71.4, -63.6), (-59.6, -57.6), (-66.6, -43.6), (-77.5, -51.3)], 50.0, 77.5)
    lo_c = solid([(-73.9, -63.9), (-71.0, -65.0), (-59.6, -59.4), (-60.0, -57.0), (-80.0, -51.7)], 50.0, 73.7)
    with b.trimmed(hi_c, lo_c):
        turret(b, (-72.4, -63.9), 1.9, 68.6, 79.6, 86.8, [(70.2, 1.7), (73.6, 1.7), (76.9, 1.6)], mat="stone", foot=3.2, a=(-62, -105, -150, -20), w=0.8, spike=2.6, seg=22, step=17)
    # the open lantern on the north corner
    c = (-96.2, -17.6)
    with b.trimmed(solid([(-84.0, -9.0), (-94.3, -14.2), (-98.0, -17.0), (-88.6, -35.6)], 50.0, 73.7)):
        b.lathe(c, [(0.4, 66.4), (1.2, 67.6), (1.75, 69.0), (1.75, 74.7)], ["stone", "stone", "brick"], 20, cap_top=True)
    for k in range(8):
        a = 2 * PI * k / 8
        b.lathe((c[0] + 1.5 * math.cos(a), c[1] + 1.5 * math.sin(a)), [(0.16, 74.7), (0.12, 74.9), (0.12, 76.6), (0.18, 76.8)], "stone", 6)
    b.lathe(c, [(1.72, 76.8), (1.8, 76.8), (1.8, 77.2), (0.0, 77.6)], ["stone", "stone", "cop"], 20, cap_bot=True)
    # plant on the flat roof
    for c, s, z in (((-88.0, -19.6), (6.0, 3.0, 1.7), 77.8), ((-76.2, -45.6), (6.0, 2.4, 1.6), 77.8)):
        b.box((*c, z), s, math.radians(-62.6), "shed")
    # low link toward the St-Louis wing; it stops at the north pavilion and its bay
    kk = (102.63 - 86.3) / math.tan(math.radians(70.0))
    hh = (102.63 - 86.3) / math.tan(math.radians(58.0))
    k2 = 4.17 + (95.3 - 83.1) / math.tan(math.radians(70.0))
    h2 = (95.3 - 83.1) / math.tan(math.radians(57.9))
    H = fr((-69.4, -12.4), -63.6)
    north = solid([H(-kk, -hh), H(6.93 + kk, -hh), H(6.93 + kk, hh), H(-kk, hh)], 50.0, 86.2)
    bay = solid([H(-k2, -h2), H(-kk + 0.2, -h2), H(-kk + 0.2, h2), H(-k2, h2)], 50.0, 83.0)
    q = [(-83.7, -9.5), (-84.5, -7.8), (-69.7, -0.8), (-66.0, -1.0), (-68.0, 3.3), (-64.4, 5.1), (-56.0, 9.5), (-48.6, -4.0), (-62.0, -11.0)]
    q = q if pf.signed_area(q) > 0 else q[::-1]
    with b.trimmed(north, bay):
        for i in range(len(q)):
            W = Wall(b, q[i], q[(i + 1) % len(q)])
            if W.L > 7:
                n = max(2, int(W.L / 5.0))
                us = pairs([W.L * (k + 0.5) / n for k in range(n)], 0.72)
                rows(W, (65.8, 1.75, us, 1.0), (62.4, 1.75, us, 1.0))
            lane = {(-56.0, 9.5): (-58.6, 8.1), (-62.0, -11.0): (-52.0, -5.8), (-64.4, 5.1): (-58.6, 8.1), (-48.6, -4.0): (-52.0, -5.8)}
            if q[i] in lane and q[(i + 1) % len(q)] in lane and W.L > 7 and {q[i], q[(i + 1) % len(q)]} != {(-56.0, 9.5), (-48.6, -4.0)}:          # the lane runs on below the link
                x, y = lane[q[i]]
                u = (x - W.a[0]) * W.t[0] + (y - W.a[1]) * W.t[1]
                W.open = [o for o in W.open if abs(o[0][0][0] + 0.5 - u) > 3.0 or o[0][0][1] > 64]
                W.hole(arch_poly(u, 58.4, 4.4, 3.4, 0.6), 0.6, "none", "ashlar")
            W.cut(54.5, 69.7, "brick", zones=[(56, "ashlar"), (62.0, "brick")])
            bands(W, (69.4, 69.95, 0.12), (62.0, 62.2, 0.1))
        b.poly_prism(inset(q, 0.03), 69.1, 69.4, "flat")
    return b.done()


def courts():
    """Flat roofs, kitchens and glazed links in the middle of the hotel."""
    b = B("Frontenac inner court roofs")
    ne = fr((13.1, 54.0), -39.5)
    north = solid([ne(0.0, -7.6), ne(33.0, -7.6), ne(33.0, 7.6), ne(0.0, 7.6)], 50.0, 79.5, -0.12)      # clear of the sills
    with b.trimmed(SHAFT, north):
        mid = [(20.5, 24.2), (6.3, 22.3), (8.6, 1.4), (12.6, -3.6), (17.6, -1.2), (18.0, 3.4), (25.0, 5.6), (23.8, 19.0)]
        flat(b, mid, 73.45, par=0.35)
        b.poly_prism(mid, 57, 73.3, "brick_b", cap=False)
        low = [(13.3, 1.0), (14.6, -2.6), (20.2, 0.2), (24.6, 3.6), (23.6, 6.4)]
        flat(b, low, 69.95, par=0.4)
        b.poly_prism(low, 57, 69.8, "brick_b", cap=False)
        n = [(-5.6, 39.8), (-4.0, 32.0), (2.6, 18.0), (25.4, 27.5), (26.6, 23.2), (24.0, 22.6), (24.0, 19.0), (20.0, 24.0), (28.0, 28.0), (20.0, 46.0), (13.0, 46.5)]
        flat(b, [(-5.6, 39.8), (-4.0, 32.0), (2.6, 18.0), (28.0, 28.0), (20.0, 46.0), (13.0, 46.5)], 70.1, par=0.4)
        flat(b, [(20.6, 25.0), (22.9, 18.6), (26.6, 20.2), (26.6, 27.5)], 70.2, par=0.4)
        b.poly_prism([(20.6, 25.0), (22.9, 18.6), (26.6, 20.2), (26.6, 27.5)], 57, 70.1, "brick_b", cap=False)
        b.poly_prism([(23.0, -4.0), (30.0, -4.0), (30.0, 24.0), (23.0, 24.0)], 63.0, 63.4, "flat")       # floor of the light well
        q = [(18.0, 24.9), (25.6, 29.2), (18.6, 43.6), (4.0, 36.2), (9.7, 24.0)]
        b.poly_prism(q, 69.0, 71.6, "brick_b", top="flat")
        q = [(12.4, 40.6), (17.2, 30.6), (21.4, 32.8), (16.6, 42.6)]
        b.poly_prism(q, 69.0, 73.0, "brick_b", top="flat")
    Roof(b, fr((1.2, 30.4), -63.5), 0.0, 9.6, 74.2, 72.6, 48.0, mat="shed")            # rooflight along the tower's foot
    b.poly_prism([fr((1.2, 30.4), -63.5)(s, t) for s, t in ((0, -1.4), (9.6, -1.4), (9.6, 1.4), (0, 1.4))], 69.5, 72.62, "shed_d")
    Roof(b, fr((7.6, 17.6), -63.5), 0.0, 8.0, 78.0, 73.4, 48.0, mat="shed")
    c = (19.3, 14.6)                                          # glass lantern over the hall
    b.box((*c, 73.4), (3.4, 3.4, 2.0), math.radians(-63.5), "joinery", top="shed")
    for k in range(4):
        p, q = [fr(c, -63.5 + 90 * k)(s, 1.78) for s in (1.5, -1.5)]
        Wall(b, p, q).plate(0.15, 2.85, 73.8, 75.2, 0.0, "lit")
    pyramid(b, c, 1.7, math.radians(-63.5), 75.45, 78.0, mat="shed", eave=0.2, spike=0.8)
    c = (11.4, 46.6)                                          # round stair turret in the corner of the north wings
    b.lathe(c, [(1.95, 70.0), (1.95, 83.2), (2.1, 83.25), (2.1, 83.6)], ["brick_r", "stone", "stone"], 20)
    bell(b, c, [(2.35, 83.55), (1.6, 84.7), (0.08, 88.7)], seg=20, spike=1.5)
    c = (30.4, 23.2)                                          # lift head beside the stair tower
    b.box((*c, 74.32), (4.0, 4.2, 8.58), 0.0, "brick_r", top="flat")          # from the eaves up: below them the wing's own wall stands
    b.box((*c, 82.6), (4.2, 4.4, 0.4), 0.0, "stone", top="flat", bottom=True)
    # small ranges at the north end of the kitchens
    staff = fr((-43.8, 3.6), -63.4)
    with b.trimmed(solid([staff(-2.7, -4.6), staff(25.0, -4.6), staff(25.0, 4.6), staff(-2.7, 4.6)], 50.0, 65.9)):
        for pts, z in (([(-49.6, 13.8), (-52.0, 12.5), (-49.0, 6.8), (-46.6, 8.0)], 68.1), ([(-46.8, 8.6), (-41.0, 11.2), (-38.4, 6.4), (-44.4, 3.4)], 67.6), ([(-52.4, 12.3), (-55.8, 10.7), (-53.0, 5.0), (-49.6, 6.6)], 66.2)):
            b.poly_prism(pts, 55.0, z, "brick_b", top="flat")
    # slim glazed bridge from the tower to the Riverview wing
    F = fr((3.3, 17.4), 26.1)
    R = Roof(b, F, 0.0, 25.8, 79.8, 78.93, 27.0, mat="shed")
    for sg in (1, -1):
        W = side(b, F, sg, 0.0, 25.8, 1.7)
        rows(W, (74.6, 3.2, [0.9 + 1.5 * k for k in range(17)], 1.2, {"trim": False, "frame": "joinery", "blinds": 0.0, "jamb": "joinery"}))
        W.cut(71.0, 79.0, "joinery_l")
        R.eave(sg, rail=False)
    # kitchens and staff wing west of the tower
    F = fr((-43.8, 3.6), -63.4)
    R = Roof(b, F, -2.7, 25.0, 73.27, 66.0, 57.7)
    for sg in (1, -1):
        W = side(b, F, sg, -2.7, 25.0, 4.6)
        cc = [2.0 + 3.3 * k for k in range(8)]
        rows(W, (63.0, 1.7, cc, 1.0), (59.6, 1.7, cc, 1.0))
        W.cut(55.0, 66.1, "brick_b")
        R.eave(sg)
        hats(R, sg, [(s, 4.2) for s in (5.3, 8.6, 12.0, 15.1)])
    chimney(b, F(10.5, 0.4), (2.2, 1.2), F.rad, 70.0, 76.6)
    for s in (-2.7, 25.0):
        W = Wall(b, F(s, -4.6), F(s, 4.6)) if s > 0 else Wall(b, F(s, 4.6), F(s, -4.6))
        W.cut(55.0, 73.3, "brick_b", outline=[(0, 55), (9.2, 55), (9.2, 66), (4.6, 73.3), (0, 66)])
    G = fr((-32.3, -16.0), -63.4)
    Q = Roof(b, G, -1.0, 1.0, 77.0, 70.0, 58.0, hip0=62.0, hip1=62.0)
    p = [G(-1 - Q.k0, -Q.hr), G(1 + Q.k1, -Q.hr), G(1 + Q.k1, Q.hl), G(-1 - Q.k0, Q.hl)]
    b.poly_prism(p, 56.0, 70.05, "brick_b", cap=False)
    for e in (0, 1):
        Q.hip_eave(e)
    for sg in (1, -1):
        Q.eave(sg)
    flat(b, [(-57.1, -5.2), (-59.4, -6.3), (-50.0, -26.6), (-47.8, -25.5)], 67.3)
    flat(b, [(-29.0, -20.1), (-35.0, -22.5), (-32.0, -29.5), (-26.0, -26.5)], 66.7, par=0.4)
    b.poly_prism([(-29.0, -20.1), (-35.0, -22.5), (-32.0, -29.5), (-26.0, -26.5)], 57, 66.6, "brick_b", cap=False)
    return b.done()


def gallery():
    """The green timber galleries on their stone arcades along the terrace, with the café and shop doors."""
    b = B("Frontenac terrace galleries")

    def base(P, z0, z1):
        q = P if pf.signed_area(P) > 0 else P[::-1]
        b.poly_prism(q, z1 - 0.2, z1 + 0.02, "shed")
        return q

    q = base([(43.7, 30.3), (45.4, 30.3), (48.2, 27.3), (47.8, -1.4), (45.2, -4.0), (39.7, -3.9), (38.4, -2.1), (43.7, -0.4)], 55, 60.4)
    fronts = [((48.2, -2.0), (48.2, 28.0))]
    W = Wall(b, (48.0, -1.9), (48.2, 28.0))
    for u, door in ((3.3, 0), (7.25, 1), (11.1, 0), (15.05, 1), (18.95, 0), (22.9, 1), (26.8, 0)):
        z, h = (56.05, 3.3) if door else (57.0, 2.45)
        W.sash(u, z, 2.55, h, arch=0.45, transom=0.68, frame="joinery", bar="joinery", jamb="stone", blinds=0, door=True, depth=0.45)
        W.archivolt(u, z + h - 0.45, 1.28, 1.62, 0.07, "stone", 8, k=0.45 / 1.28 + 0.12)
        for x in (u - 0.62, u + 0.62):
            b.beam(W.p(x, z, -0.38), W.p(x, z + h - 0.1, -0.38), 0.07, "joinery")
    W.cut(54.8, 60.4, "ashlar")
    bands(W, (55.6, 56.05, 0.08), (59.9, 60.4, 0.2))
    W.prism([(12.6, 60.4), (17.5, 60.4), (15.05, 61.35)], -0.1, 0.25, "stone")
    for u in (5.3, 9.2, 13.1, 17.0, 20.9, 24.9):
        c = W.xy(u, 0.28)
        b.lathe(c, [(0.04, 58.3), (0.16, 58.45), (0.18, 58.9), (0.05, 59.15)], "lit", 6)
        b.beam(W.p(u, 59.1, 0.0), W.p(u, 59.1, 0.3), 0.04, "iron")
    for p, r in (((48.2, 28.0), (45.4, 30.6)), ((45.2, -4.0), (48.0, -1.9)), ((39.7, -3.9), (45.2, -4.0)), ((38.4, -2.1), (39.7, -3.9))):
        V = Wall(b, p, r)
        if V.L > 3:
            V.sash(V.L / 2, 57.0, min(1.6, V.L - 1.4), 2.45, arch=0.35, transom=0.68, frame="joinery", bar="joinery", blinds=0, depth=0.4)
        V.cut(54.8, 60.4, "ashlar")
        bands(V, (55.6, 56.05, 0.08), (59.9, 60.4, 0.2))

    def storey(P, z0, z1, ztop, back, lights):
        """A glazed timber storey: front polyline P (left to right), its roof rising to the wall behind."""
        inner = []
        for i in range(len(P) - 1):
            V = Wall(b, P[i], P[i + 1])
            n = max(1, int(round(V.L / lights)))
            w = V.L / n
            for k in range(n):
                V.sash(w * (k + 0.5), z0 + 0.75, w - 0.28, z1 - z0 - 1.05, arch=0.25, transom=0.66, frame="joinery", bar="joinery_l", jamb="joinery", blinds=0, depth=0.14)
                V.rect(w * k - 0.1, w * k + 0.1, z0, z1, -0.05, 0.12, "joinery_l")
            V.cut(z0, z1, "joinery")
            V.rect(0, V.L, z0 + 0.6, z0 + 0.72, 0, 0.08, "joinery_l")
            V.rect(-0.1, V.L + 0.1, z1 - 0.2, z1, -0.1, 0.25, "joinery_l")
        return inner

    xw = 43.6
    for u0, u1, x in ((-1.9, 28.9, 46.75),):
        storey([(43.7, u0 - 0.2), (46.0, u0 - 0.2), (x, u0 + 0.9), (x, u1 - 0.9), (46.0, u1 + 0.6), (43.7, u1 + 0.6)], 60.4, 63.4, 64.8, xw, 1.42)
    for u0, u1 in ((-2.4, 8.4), (9.9, 17.4), (18.7, 28.3)):                     # the three pavilions stand forward
        storey([(46.7, u0), (47.45, u0 + 0.7), (47.45, u1 - 0.7), (46.7, u1)], 60.4, 63.5, 64.8, xw, 1.5)
        P = [(47.75, u0 + 0.5), (47.75, u1 - 0.5)]
        slope(b, (*P[0], 63.45), (*P[1], 63.45), (45.0, u1 - 0.9, 64.45), (45.0, u0 + 0.9, 64.45), mat="shed", thick=0.12, rib=0.6)
        for e, s in ((u0, 1), (u1, -1)):
            a, c = (45.6, e - 0.1 * s, 63.45), (47.75, e + 0.5 * s, 63.45)
            q = (45.0, e + 0.9 * s, 64.45)
            slope(b, *((a, c, q, q) if s > 0 else (c, a, q, q)), mat="shed", thick=0.1, rib=0)
    slope(b, (47.0, -2.4, 63.4), (47.0, 29.6, 63.4), (43.6, 29.6, 64.85), (43.6, -2.4, 64.85), mat="shed", thick=0.12, rib=0.62)
    # the shorter gallery by the north-east front
    q = base([(23.5, 57.5), (28.3, 57.7), (38.6, 48.9), (38.3, 45.0), (37.6, 44.0), (22.0, 56.4)], 55, 60.5)
    W = Wall(b, (38.5, 48.8), (28.3, 57.6))
    for u, door in ((3.0, 0), (6.75, 1), (10.5, 0)):
        z, h = (56.05, 3.3) if door else (57.0, 2.45)
        W.sash(u, z, 2.5, h, arch=0.45, transom=0.68, frame="joinery", bar="joinery", blinds=0, door=True, depth=0.45)
        W.archivolt(u, z + h - 0.45, 1.25, 1.6, 0.07, "stone", 8, k=0.48)
    W.cut(54.8, 60.5, "ashlar")
    bands(W, (55.6, 56.05, 0.08), (60.0, 60.5, 0.2))
    for p, r in (((28.3, 57.6), (23.5, 57.5)), ((38.3, 45.0), (38.5, 48.8))):
        V = Wall(b, p, r)
        V.sash(V.L / 2, 57.0, 1.6, 2.45, arch=0.35, transom=0.68, frame="joinery", bar="joinery", blinds=0, depth=0.4)
        V.cut(54.8, 60.5, "ashlar")
        bands(V, (55.6, 56.05, 0.08), (60.0, 60.5, 0.2))
    storey([(37.7, 45.2), (38.0, 48.4), (28.1, 57.0), (24.4, 56.9)], 60.5, 63.9, 65.3, 0, 1.45)
    slope(b, (38.35, 48.6, 63.9), (28.2, 57.4, 63.9), (25.6, 53.7, 65.35), (35.4, 45.9, 65.35), mat="shed", thick=0.12, rib=0.62)
    slope(b, (28.2, 57.4, 63.9), (23.9, 57.2, 63.9), (23.0, 55.7, 65.35), (25.6, 53.7, 65.35), mat="shed", thick=0.12, rib=0)
    slope(b, (38.0, 44.6, 63.9), (38.35, 48.6, 63.9), (35.4, 45.9, 65.35), (36.6, 44.9, 65.35), mat="shed", thick=0.12, rib=0)
    return b.done()


GROUND = []


def court_z(x, y):
    """The surveyed ground (asl) near the hotel, from the 1 m terrain model."""
    if not GROUND:
        GROUND.append(np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "hotel_ground.npz"))["dtm"])
    g = GROUND[0]
    x, y = x + 130.0, y + 130.0
    i, j = int(x), int(y)
    u, v = x - i, y - j
    return float(g[j, i] * (1 - u) * (1 - v) + g[j, i + 1] * u * (1 - v) + g[j + 1, i] * (1 - u) * v + g[j + 1, i + 1] * u * v)


def joints():
    """Short return walls where two wings meet at a step, so that no daylight shows through the joint (tools/leaks.py finds them)."""
    b = B("Frontenac wall returns")

    def stub(p, q, z0, z1, zones, *zz):
        V = Wall(b, p, q)
        V.cut(z0, z1, "brick", zones=[(z0 + 1, "ashlar"), *zones])
        bands(V, *zz)

    citadel = ((59.85, 60.35, 0.12), (63.8, 64.1, 0.06), (67.0, 67.25, 0.07), (70.3, 70.6, 0.07), (73.7, 73.95, 0.07), (75.0, 75.6, 0.18))
    stub((13.3, -21.82), (15.1, -21.0), 54.5, 75.7, [(60.4, "brick"), (70.2, "brick_y"), (71.1, "brick")], *citadel)
    with b.trimmed(CORNER, tube((3.25, -27.0), 1.58, 70.1, 83.55)):
        stub((1.2, -25.7), (2.6, -28.7), 56.0, 82.2, [(62.3, "brick"), (73.3, "stone")], (62.0, 62.4, 0.12), (65.6, 65.9, 0.07), (69.6, 69.9, 0.07))
    stub((14.3, -23.2), (14.55, -22.9), 56.0, 82.3, [(62.3, "brick"), (73.3, "stone")], (62.0, 62.4, 0.12), (65.6, 65.9, 0.07), (69.6, 69.9, 0.07))
    carmel = ((66.1, 66.55, 0.30), (72.0, 72.2, 0.06), (72.8, 73.0, 0.07), (75.2, 75.4, 0.06), (76.2, 76.42, 0.07), (79.15, 79.55, 0.34), (82.75, 83.2, 0.24))
    with b.trimmed(tube((3.25, -27.0), 1.652, 70.0, 83.55)):
        for p, q in (((1.9, -27.8), (2.6, -27.49)), ((-26.0, -40.14), (-25.0, -39.7))):
            stub(p, q, 57.5, 83.65, [(65.95, "brick"), (72.4, "brick_y"), (72.95, "brick"), (75.6, "brick_y"), (76.3, "brick"), (79.6, "stone")], *carmel)
    link = ((67.2, 67.7, 0.2), (71.2, 71.5, 0.07), (74.6, 74.9, 0.07), (78.1, 78.4, 0.07), (81.5, 82.2, 0.2))
    for p, q in (((-39.8, -48.6), (-39.1, -47.1)), ((-47.2, -51.6), (-47.1, -52.7))):
        stub(p, q, 60.0, 82.3, [(67.6, "brick")], *link)
    L = fr((-65.3, 16.0), 26.4)                                # behind the west gable of the St-Louis wing
    for p, q in ((L(-4.6, -9.0), L(-2.6, -9.0)), (L(-2.6, -9.0), L(-2.6, -7.9)), (L(-2.6, 7.9), L(-2.6, 9.0)), (L(-2.6, 9.0), L(-4.6, 9.0))):
        stub(p, q, 56.0, 73.9, [(60.5, "brick_r")])
    N = fr((-11.2, 45.1), 20.3)                                # both wings run on a hand's breadth into the octagon
    stub(N(23.9, 7.58), N(23.1, 7.58), 54.8, 76.4, [(61.4, "brick"), (70.0, "brick_y"), (71.1, "brick")])
    stub(N(-0.4, 7.58), N(-1.3, 7.58), 54.8, 76.4, [(61.4, "brick"), (70.0, "brick_y"), (71.1, "brick")])
    stub(L(43.4, 8.8), L(41.0, 8.8), 54.5, 66.5, [(65.4, "stone")])      # the recess under the pavilion's west turret
    stub((20.0, 57.9), (19.4, 58.37), 55.0, 79.6, [(61.4, "brick"), (69.3, "brick_y"), (73.0, "stone"), (77.3, "brick_r")])
    stub((28.5, -14.9), (28.66, -14.63), 54.5, 75.7, [(60.4, "brick"), (70.2, "brick_y"), (71.1, "brick")])      # both sides of the slim round tower
    stub((33.56, -7.70), (33.9, -7.3), 54.8, 75.35, [(60.4, "brick")])
    stub((38.0, -1.6), (38.7, -1.38), 54.8, 66.0, [(60.4, "brick")], (60.0, 60.4, 0.12), (63.7, 64.1, 0.08))
    return b.done()


def _inside(p, ring):
    n, c = len(ring), False
    for k in range(n):
        (x0, y0), (x1, y1) = ring[k], ring[k - 1]
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            c = not c
    return c


def court_floor():
    """Granite setts in the two open courts and through the carriage ways, on the surveyed ground."""
    b = B("Frontenac court paving")
    z = court_z

    def patch(P, st=2.5, mat="setts", up=0.10):
        """A quad patch A B C D (A to B one way, A to D the other) laid on the ground."""
        A, B_, C, D = P
        n = max(1, int(math.dist(A, B_) / st))
        m = max(1, int(math.dist(A, D) / st))
        q = lambda i, j: tuple((A[k] * (1 - i / n) + B_[k] * i / n) * (1 - j / m) + (D[k] * (1 - i / n) + C[k] * i / n) * j / m for k in (0, 1))
        for i in range(n):
            for j in range(m):
                c = [q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)]
                c = c if pf.signed_area(c) > 0 else c[::-1]
                b.f([(*p, z(*p) + up) for p in c], mat)

    # both courts as one sheet that runs in under the wings, so that no bare ground shows at the foot of a wall
    ring = [(-62.0, -6.0), (-50.0, 14.0), (-22.0, 27.0), (-1.0, -15.0), (-13.0, -24.0), (-35.0, -31.0), (-50.0, -36.0)]
    A = fr((-40.0, -5.0), 26.4)
    staff = fr((-43.8, 3.6), -63.4)                            # the staff wing's axis
    with b.trimmed(solid([hotel.T(s, t) for s, t in ((-20.3, -10.0), (20.3, -10.0), (20.3, 10.0), (-20.3, 10.0))], 50.0, 100.0), solid([staff(-2.7, -4.6), staff(25.0, -4.6), staff(25.0, 4.6), staff(-2.7, 4.6)], 50.0, 66.0, -0.115)):
        for i in range(-16, 24):
            for j in range(-16, 16):
                c = [A(2.0 * i + a, 2.0 * j + e) for a, e in ((0, 0), (2, 0), (2, 2), (0, 2))]
                m = A(2.0 * i + 1, 2.0 * j + 1)
                if _inside(m, ring):
                    b.f([(*p, z(*p) + 0.17) for p in c], "setts")
    up = 0.21
    patch([(-7.4, -31.6), (-1.9, -29.2), (-7.4, -16.4), (-12.9, -18.8)], up=up)                # carriage ways
    L = fr((-65.3, 16.0), 26.4)                                # the two lanes under the St-Louis wing
    patch([L(31.8, 9.3), L(37.0, 9.3), L(37.0, -10.5), L(31.8, -10.5)], up=up)
    patch([L(-0.1, 9.0), L(5.9, 9.0), L(5.9, -9.5), L(-0.1, -9.5)], up=up)
    patch([L(0.4, -9.5), L(5.4, -9.5), (-48.9, -6.0), (-53.4, -8.0)], up=up)
    patch([(-41.6, -31.4), (-36.2, -28.9), (-29.4, -43.4), (-34.8, -45.9)], up=up)
    return b.done()


def court_front():
    """The hotel's front door on the court (cc_33): a green canopy hung on chains, lamps under its edge, four flags, stone consoles,
    and the slim brick piers between the five middle windows."""
    b = B("Frontenac court entrance")
    W = Wall(b, T(-20.3, -10.0), T(20.3, -10.0))
    m = W.L / 2 - 0.1
    H, P = 7.1, 4.7                                           # half width and depth of the canopy
    z0, z1 = 62.0, 62.6
    W.rect(m - H, m + H, z0, z1 - 0.12, 0.05, P, "joinery")
    W.rect(m - H - 0.1, m + H + 0.1, z1 - 0.12, z1, 0.05, P + 0.12, "joinery_l")
    W.rect(m - H + 0.05, m + H - 0.05, 61.3, z0 + 0.02, P - 0.08, P - 0.02, "canvas")          # the valance, front and ends
    for u in (m - H + 0.04, m + H - 0.04):
        b.f([W.p(u, 61.3, 0.1), W.p(u, 61.3, P - 0.05), W.p(u, z0, P - 0.05), W.p(u, z0, 0.1)], "canvas")
        b.f([W.p(u - 0.02, z0, 0.1), W.p(u - 0.02, z0, P - 0.05), W.p(u - 0.02, 61.3, P - 0.05), W.p(u - 0.02, 61.3, 0.1)], "canvas")
    for k in range(6):                                        # lamps, gilt knobs, chains
        u = m - H + 0.75 + (2 * H - 1.5) * k / 5
        b.lathe(W.xy(u, P + 0.24), [(0.02, 61.2), (0.14, 61.3), (0.17, 61.55), (0.13, 61.72)], "globe", 8)
        b.lathe(W.xy(u, P + 0.24), [(0.17, 61.72), (0.10, 61.86), (0.03, 62.1)], "iron", 8)
        b.beam(W.p(u, 62.1, P), W.p(u, 62.1, P + 0.26), 0.04, "iron")
        acorn(b, W.xy(u, P), z1, 0.42, 0.10, "gold")
        b.lathe(W.xy(u, 2.6), [(0.13, 62.0 - 0.06), (0.02, 61.9)], "globe", 8, cap_top=True)
    for k in range(25):
        u = m - H + 2 * H * k / 24
        b.lathe(W.xy(u, P + 0.02), [(0.045, z1), (0.03, z1 + 0.1), (0.05, z1 + 0.16), (0.0, z1 + 0.22)], "gold", 5)
    piers = [m + c for c in (-7.35, -4.3, -1.45, 1.4, 4.3, 7.35)]
    for u in piers:                                           # console, chain, pinnacle, brick pier
        W.prism([(u - 0.18, 64.35), (u + 0.18, 64.35), (u + 0.3, 64.8), (u - 0.3, 64.8)], -0.02, 0.3, "stone")
        W.rect(u - 0.28, u + 0.28, 64.8, 66.0, -0.02, 0.2, "stone")
        W.prism([(u, 65.0), (u + 0.17, 65.4), (u, 65.8), (u - 0.17, 65.4)], 0.18, 0.27, "stone_d")
        W.rect(u - 0.26, u + 0.26, 66.4, 66.75, -0.02, 0.3, "stone")
        W.prism([(u - 0.2, 66.75), (u + 0.2, 66.75), (u + 0.12, 68.1), (u, 68.45), (u - 0.12, 68.1)], -0.02, 0.24, "stone")
        W.rect(u - 0.34, u + 0.34, 68.0, 98.2, -0.02, 0.07, "tower")
        b.beam(W.p(u, 64.7, 0.3), W.p(m + (u - m) * 0.93, z1 + 0.1, P - 0.3), 0.05, "iron")
    W.rect(1.25, W.L - 1.25, 66.05, 66.42, -0.02, 0.42, "stone")
    W.rect(1.25, W.L - 1.25, 64.5, 64.7, -0.02, 0.10, "stone")
    W.rect(1.25, W.L - 1.25, 62.35, 62.5, -0.02, 0.07, "stone")
    for c in (-17.3, -13.8, -10.2, 10.15, 13.7, 17.2):        # balconettes, and lanterns by the ground windows
        u = 20.3 + c
        W.rect(u - 0.95, u + 0.95, 61.98, 62.16, -0.02, 0.55, "stone")
        for q, r in ((W.p(u - 0.9, 63.0, 0.5), W.p(u + 0.9, 63.0, 0.5)), (W.p(u - 0.9, 63.0, 0.0), W.p(u - 0.9, 63.0, 0.5)), (W.p(u + 0.9, 63.0, 0.0), W.p(u + 0.9, 63.0, 0.5))):
            b.beam(q, r, 0.045, "iron")
        for k in range(10):
            b.beam(W.p(u - 0.9 + 0.2 * k, 62.16, 0.5), W.p(u - 0.9 + 0.2 * k, 63.0, 0.5), 0.022, "iron")
        lantern(b, W.xy(u + 1.35, 0.3), 61.0)
    for k, (d, z) in enumerate(((5.3, 59.62), (4.9, 59.76))):  # two low steps in front of the doors
        W.rect(m - H + 0.4 * k, m + H - 0.4 * k, 59.2, z, 0.0, d - 0.5, "stone_d")
        b.f([W.p(m - H + 0.4 * k, z, 0.0), W.p(m - H + 0.4 * k, z, d - 0.5), W.p(m + H - 0.4 * k, z, d - 0.5), W.p(m + H - 0.4 * k, z, 0.0)], "stone_d")
    for k, img in ((-2.55, "canada"), (-0.85, "quebec"), (0.85, "quebec_city"), (2.55, "white")):
        r, tip = W.p(m + k, z1, P - 1.1), W.p(m + k * 1.06, 65.9, P + 1.9)
        b.beam(r, tip, 0.075, "iron")
        b.lathe(tip[:2], [(0.02, tip[2] - 0.06), (0.09, tip[2] + 0.02), (0.02, tip[2] + 0.1)], "gold", 8)
        FLAGS.append((r, tip, 1.25, 2.2, img))
    return b.done()


PARTS = [court_floor, court_front, joints, riverview, round_tower, weather_vane, north_east, octagon, north_west, st_louis, citadelle, mont_carmel, carriage_tower, west_side, courts, gallery]


def build_wings():
    hotel.materials()
    FLAGS.clear()
    for f in PARTS:
        f()
    flags()


def build_all():
    hotel.build_tower()
    build_wings()
