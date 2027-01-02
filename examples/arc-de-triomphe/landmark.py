"""Arc de Triomphe de l'Étoile, Paris, after refs/cc_01 (2026, east face), cc_05, cc_23 (vault), cc_13, cc_31, cc_39, cc_44 (flame).
49.54 m high, 44.82 m long, 22.21 m deep; great vault 29.19 x 14.62 m, side vaults 18.68 x 8.44 m.

Local frame: +x runs along the long fronts (towards compass 25), +y goes through the great arch towards La Défense
(compass 295). The east front (Champs-Élysées) faces -y. Heights and places of parts were read off cc_01."""
import bmesh, bpy, importlib.util, json, math, os, random, sys
from mathutils import Vector as V, Matrix
import pf_core as pf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import *
import sculpt

_spec = importlib.util.spec_from_file_location("paris_town", os.path.join(HERE, "town.py"))
town = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(town)
town.install()

import pf_life


def _off_the_roundabout():
    """No one walks on the roundabout: cut every walkers' path (the third argument marks one) where it nears the arch."""
    if getattr(pf_life, "_arc", False):
        return
    pf_life._arc, real = True, pf_life.over_decks

    def over_decks(mp, p, lift=None):
        if lift is None:
            return real(mp, p)
        runs, run = [], []
        for (x0, y0), (x1, y1) in zip(p, p[1:]):
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 4.0))
            for i in range(n + 1):
                q = (x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)
                if math.hypot(q[0], q[1]) > 97.0:
                    run.append(q)
                elif run:
                    runs.append(run)
                    run = []
        runs.append(run)
        return [o for r in runs if len(r) > 3 for o in real(mp, r, lift)]
    pf_life.over_decks = over_decks


_off_the_roundabout()

P = json.load(open(os.path.join(HERE, "place.json")))["landmark"]
BEAR, AT = float(P.get("bearing", 295.3)), tuple(P.get("centre", (0.6, -1.5)))
HW, HD = 22.41, 11.105          # half length, half depth
MR, MS = 7.31, 21.88            # great vault: radius, springing (apex 29.19)
SR, SS = 4.22, 14.46            # side vaults (apex 18.68)
ENT = 34.6                      # underside of the architrave
KEEP_OUT = [(AT[0], AT[1], 44.0)]
ST, SH, DK, VA, VD, BR, GR, CB, PV, FL, IRON, F1, F2, F3 = range(14)
rnd = random.Random(11)
FRONT, BACK, RIGHT, LEFT = (0, -1), (0, 1), (1, 0), (-1, 0)


def world(u, v, z=0.0):
    """Local (x, y, z) -> scene, for people and other things the engine places."""
    a = -math.radians(BEAR)
    return (AT[0] + u * math.cos(a) - v * math.sin(a), AT[1] + u * math.sin(a) + v * math.cos(a), z)


class Face:
    """A front of the arch: u runs to the viewer's right, z up, d out of the wall."""
    def __init__(self, n):
        self.n = V((n[0], n[1], 0))
        self.t = V((-n[1], n[0], 0))
        self.w = HW if n[1] else HD
        self.o = self.n * (HD if n[1] else HW)

    def __call__(self, u, z, d=0.0):
        return self.o + self.t * u + self.n * d + V((0, 0, z))

    def box(self, bm, u0, u1, z0, z1, d0, d1, m=ST):
        loft(bm, [[self(u0, z, d1), self(u1, z, d1), self(u1, z, d0), self(u0, z, d0)] for z in (z0, z1)], m)


def face(bm, pts, m, want=None):
    """One polygon, turned so that its normal points towards `want`."""
    if want is not None and len(pts) > 2:
        n = V((0, 0, 0))
        for a, b in zip(pts, pts[1:] + pts[:1]):
            n += V(a).cross(V(b))
        if n.dot(V(want)) < 0:
            pts = pts[::-1]
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index = m
    return f


def lintel(bm, x0, x1, axis, r, spring, top, m=ST, n=28):
    """The solid over a vault: from the arch curve up to `top`. The vault runs along `axis` ('y' great, 'x' side) from x0 to x1."""
    pos = (lambda c, a, z: V((c, a, z))) if axis == "y" else (lambda c, a, z: V((a, c, z)))
    for i in range(n):
        t0, t1 = math.pi * i / n, math.pi * (i + 1) / n
        c0, c1 = r * math.cos(t0), r * math.cos(t1)
        z0, z1 = spring + r * math.sin(t0), spring + r * math.sin(t1)
        for a, s in ((x0, -1), (x1, 1)):
            face(bm, [pos(c0, a, z0), pos(c1, a, z1), pos(c1, a, top), pos(c0, a, top)], m, pos(0, s, 0))
        face(bm, [pos(c0, x0, z0), pos(c1, x0, z1), pos(c1, x1, z1), pos(c0, x1, z0)], m, pos(-(c0 + c1) / 2, 0, spring - (z0 + z1) / 2))


def vault(bm, axis, r, spring, a0, a1, cols, rows, edge):
    """The coffered ceiling: plain stone bands at both mouths (`edge` wide) and cols x rows sunk panels with a rosette each."""
    def pt(th, a, rr):
        c, z = rr * math.cos(th), spring + rr * math.sin(th)
        return V((c, a, z)) if axis == "y" else V((a, c, z))

    def patch(t0, t1, b0, b1, rr, m, k=1):
        for i in range(k):
            s0, s1 = t0 + (t1 - t0) * i / k, t0 + (t1 - t0) * (i + 1) / k
            tm = (s0 + s1) / 2
            face(bm, [pt(s0, b0, rr), pt(s1, b0, rr), pt(s1, b1, rr), pt(s0, b1, rr)], m, -(pt(tm, 0, 1.0) - pt(tm, 0, 0.0)))
    for b0, b1 in ((a0, a0 + edge), (a1 - edge, a1)):
        patch(0, math.pi, b0, b1, r + 0.02, VA, 36)
        for b in (b0 + 0.25, (b0 + b1) / 2, b1 - 0.35):                      # the garland mouldings near each mouth
            for i in range(36):
                s0, s1 = math.pi * i / 36, math.pi * (i + 1) / 36
                pf.beam(bm, pt(s0, b, r - 0.04), pt(s1, b, r - 0.04), 0.16, mat=ST)
    da, dt = (a1 - a0 - 2 * edge) / rows, math.pi / cols
    for i in range(cols):
        t0, t1 = i * dt, (i + 1) * dt
        for j in range(rows):
            b0, b1 = a0 + edge + j * da, a0 + edge + (j + 1) * da
            mt, mb = min(0.22 / r, dt * 0.2), 0.22
            i0, i1, j0, j1 = t0 + mt, t1 - mt, b0 + mb, b1 - mb
            patch(t0, t1, b0, j0, r, VA, 3)
            patch(t0, t1, j1, b1, r, VA, 3)
            patch(t0, i0, j0, j1, r, VA)
            patch(i1, t1, j0, j1, r, VA)
            deep = r + 0.42
            patch(i0, i1, j0, j1, deep, VD, 2)
            tc, bc = (i0 + i1) / 2, (j0 + j1) / 2
            for th, b, want in ((i0, None, 1), (i1, None, -1)):
                q = [pt(th, j0, r), pt(th, j1, r), pt(th, j1, deep), pt(th, j0, deep)]
                face(bm, q, ST, pt(tc, bc, deep) - pt(th, bc, deep))
            for b in (j0, j1):
                q = [pt(i0, b, r), pt(i1, b, r), pt(i1, b, deep), pt(i0, b, deep)]
                face(bm, q, ST, pt(tc, bc, deep) - pt(tc, b, deep))
            rr, rb = (i1 - i0) * 0.27, (j1 - j0) * 0.27                          # rosette
            ring = [pt(tc + rr * (1.25, 0.6)[k % 2] * math.cos(k * math.pi / 8), bc + rb * (1.25, 0.6)[k % 2] * math.sin(k * math.pi / 8), deep - (0.02, 0.16)[k % 2]) for k in range(16)]
            tip = pt(tc, bc, deep - 0.28)
            for k in range(16):
                face(bm, [ring[k], ring[(k + 1) % 16], tip], VA, tip - pt(tc, bc, deep + 1))


def arch_band(bm, F, cz, r0, r1, d, m=ST, n=40):
    """A flat arched moulding on a face: a ring r0..r1 round (0, cz), d proud of the wall."""
    for i in range(n):
        t0, t1 = math.pi * i / n, math.pi * (i + 1) / n
        q = lambda r, t, dd: F(-r * math.cos(t), cz + r * math.sin(t), dd)
        face(bm, [q(r0, t0, d), q(r0, t1, d), q(r1, t1, d), q(r1, t0, d)], m, F.n)
        face(bm, [q(r1, t0, d), q(r1, t1, d), q(r1, t1, 0), q(r1, t0, 0)], m, q(r1, (t0 + t1) / 2, 0) - F(0, cz))
        face(bm, [q(r0, t0, d), q(r0, t1, d), q(r0, t1, -0.05), q(r0, t0, -0.05)], m, F(0, cz) - q(r0, (t0 + t1) / 2, 0))


def meander(bm, F, u0, u1, z0, z1, d):
    """The Greek key, cut as small raised bars."""
    n = max(1, int((u1 - u0) / 1.15))
    s = (u1 - u0) / n
    h = z1 - z0
    for i in range(n):
        u = u0 + i * s
        for a, b, c, e in ((0, .14, 0, 1), (.14, .86, .84, 1), (.72, .86, .24, .84), (.36, .72, .24, .40), (.36, .50, .40, .62), (.14, 1.0, 0, .12)):
            F.box(bm, u + a * s, u + b * s, z0 + c * h, z0 + e * h, d - 0.02, d + 0.09, ST)


def shield(bm, F, u, z, d):
    c = F(u, z, d)
    for r0, r1, dd, m in ((0.86, 0.80, 0.22, ST), (0.66, 0.60, 0.27, SH), (0.52, 0.30, 0.36, ST)):
        prism(bm, F(u, z, d - 0.05), F(u, z, d + dd), r0, r1, n=20, mat=m, cap=True)
    for i in range(12):                                          # the name of a battle, as dark cut letters
        x = u - 0.46 + i * 0.084
        if rnd.random() < 0.85:
            F.box(bm, x, x + 0.045, z - 0.07, z + 0.09, d + 0.34, d + 0.375, DK)


def body(b):
    """The stone mass: four legs, the fills over the vaults, frieze, cornices, attic and terrace."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = sorted((sx * MR, sx * HW))
            y0, y1 = sorted((sy * SR, sy * HD))
            box(b, x0, y0, x1, y1, -0.6, SS, ST)
            box(b, x0 - 0.45, y0 - 0.45, x1 + 0.45, y1 + 0.45, -0.6, 0.55, GR)
            box(b, x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3, 0.55, 1.45, ST)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * MR, sx * HW))
        lintel(b, x0, x1, "x", SR + 0.55, SS, MS)
        for sy in (-1, 1):                                    # what is left of the pier beside the side vault's curve
            y0, y1 = sorted((sy * (SR + 0.55), sy * HD))
            box(b, x0, y0, x1, y1, SS, MS, ST)
        box(b, x0, -HD, x1, HD, MS, ENT, ST)
        vault(b, "x", SR, SS, x0, x1, 7, 6, 1.5)
    lintel(b, -HD, HD, "y", MR + 0.55, MS, ENT, ST, 40)
    vault(b, "y", MR, MS, -HD, HD, 9, 7, 2.1)
    # frieze bed, cornice, attic
    box(b, -HW, -HD, HW, HD, ENT, 37.7, SH)
    for z0, z1, d, m in ((ENT, 35.0, 0.25, ST), (35.0, 35.45, 0.48, ST), (37.7, 38.05, 0.35, ST), (38.05, 38.55, 0.6, ST), (39.2, 39.55, 2.15, ST),
                         (39.55, 40.4, 2.45, ST), (40.4, 40.65, 2.7, ST), (40.65, 41.55, 2.05, SH), (41.55, 41.95, 2.35, ST), (41.95, 42.55, 0.6, ST),
                         (42.55, 42.9, 0.35, ST), (46.85, 47.1, 0.4, ST), (47.1, 47.55, 0.75, ST), (47.55, 47.8, 0.95, ST)):
        box(b, -HW - d, -HD - d, HW + d, HD + d, z0, z1, m)
    box(b, -HW, -HD, HW, HD, 38.55, 39.2, SH)
    box(b, -HW - 0.12, -HD - 0.12, HW + 0.12, HD + 0.12, 42.9, 46.85, ST)
    box(b, -HW + 0.6, -HD + 0.6, HW - 0.6, HD - 0.6, 47.8, 47.9, GR)             # terrace floor
    hip(b, 0, 0, 17.0, 10.0, 47.9, 48.6, 12.0, 6.0, PV)                          # the low roof over the top hall
    hip(b, 0, 0, 7.0, 4.0, 48.6, 49.0, 5.0, 2.5, PV)


def dress(b, F):
    long = F.w > 15
    w = F.w
    inner = MR if long else SR                      # half width of this face's own arch
    # Greek-key band and impost cornice on the piers, at the springing of the great arch
    z0 = 19.9
    for u0, u1 in ((-w, -inner if long else -w), (inner if long else w, w)) if long else ((-w, w),):
        if u1 - u0 < 0.1:
            continue
        F.box(b, u0 - (0.3 if u0 <= -w + .01 else 0), u1 + (0.3 if u1 >= w - .01 else 0), z0 - 0.35, z0, -0.05, 0.35)
        F.box(b, u0, u1, z0, z0 + 1.2, -0.05, 0.14, SH)
        meander(b, F, u0 + 0.15, u1 - 0.15, z0 + 0.12, z0 + 1.08, 0.14)
        for a, c, d in ((1.2, 1.5, 0.4), (1.5, 1.75, 0.65), (1.75, 2.0, 0.85)):
            F.box(b, u0 - (d if u0 <= -w + .01 else 0), u1 + (d if u1 >= w - .01 else 0), z0 + a, z0 + c, -0.05, d)
    # the arch mouldings
    cz = MS if long else SS
    R = MR if long else SR
    arch_band(b, F, cz, R, R + 0.42, 0.28)
    arch_band(b, F, cz, R + 0.42, R + (1.25 if long else 0.85), 0.14, ST)
    arch_band(b, F, cz, R + (1.25 if long else 0.85), R + (1.5 if long else 1.05), 0.42)
    top = cz + R + (1.5 if long else 1.05)
    F.box(b, -0.75, 0.75, top - 1.7, top + 0.35, 0.0, 0.75)                      # the keystone console
    F.box(b, -0.55, 0.55, top - 2.15, top - 1.7, 0.0, 0.5)
    for k in (-0.35, 0, 0.35):
        F.box(b, k - 0.08, k + 0.08, top - 1.6, top + 0.2, 0.75, 0.88, SH)
    # the framed battle panels
    for u, wid, zz0, zz1 in (((-14.9, 10.3, 25.0, 31.5), (14.9, 10.3, 25.0, 31.5)) if long else ((0.0, 10.2, 25.0, 31.5),)):
        F.box(b, u - wid / 2 + 0.55, u + wid / 2 - 0.55, zz0 + 0.55, zz1 - 0.55, -0.02, 0.06, SH)
        for inset, th, d in ((0.0, 0.25, 0.42), (0.25, 0.22, 0.22), (0.47, 0.12, 0.34)):
            a, c, e, f = u - wid / 2 + inset, u + wid / 2 - inset, zz0 + inset, zz1 - inset
            F.box(b, a, c, f - th, f, -0.02, d)
            F.box(b, a, c, e, e + th, -0.02, d)
            F.box(b, a, a + th, e + th, f - th, -0.02, d)
            F.box(b, c - th, c, e + th, f - th, -0.02, d)
    if long:                                                                 # spandrel field
        F.box(b, -9.4, 9.4, 32.35, 32.65, -0.02, 0.3)
        for s in (-1, 1):
            F.box(b, s * 9.4 - 0.14, s * 9.4 + 0.14, 23.2, 32.5, -0.02, 0.3)
    # a string line under the panels and above them
    F.box(b, -w, w, 33.2, 33.45, -0.02, 0.18)
    # dentils, then the big brackets under the cornice
    for i in range(int(2 * w / 0.62)):
        u = -w + 0.31 + i * 0.62
        F.box(b, u - 0.19, u + 0.19, 38.12, 38.5, 0.6, 0.98)
    n = int(2 * w / 1.36)
    for i in range(n + 1):
        u = -w + 2 * w * i / n
        F.box(b, u - 0.3, u + 0.3, 38.62, 39.2, -0.02, 1.95)
        F.box(b, u - 0.3, u + 0.3, 38.15, 38.62, 0.55, 1.05)
    # upper band of the cornice: palm leaves and lion heads
    for i in range(int(2 * (w + 2.0) / 0.5)):
        u = -w - 2.0 + 0.25 + i * 0.5
        F.box(b, u - 0.09, u + 0.09, 40.75, 41.45, 2.0, 2.2)
    # the attic: shields between pilasters with swords
    k = 11 if long else 4
    us = [(i - (k - 1) / 2) * 3.95 for i in range(k)]
    for u in us:
        shield(b, F, u, 44.9, 0.12)
        prism(b, F(u, 41.2, 2.1), F(u, 41.2, 2.72), 0.36, 0.3, n=8, mat=ST, cap=True)            # lion head
        prism(b, F(u, 41.05, 2.6), F(u, 41.05, 2.9), 0.17, 0.12, n=6, mat=ST, cap=True)
    for u in [us[0] - 1.97] + [u + 1.97 for u in us]:
        uu = max(-w + 0.6, min(w - 0.6, u))
        F.box(b, uu - 0.58, uu + 0.58, 42.9, 46.85, 0.05, 0.3)
        F.box(b, uu - 0.38, uu + 0.38, 43.25, 46.45, 0.3, 0.33, SH)
        F.box(b, uu - 0.07, uu + 0.07, 43.4, 46.3, 0.33, 0.46)                    # the sword
        F.box(b, uu - 0.3, uu + 0.3, 45.55, 45.72, 0.33, 0.48)
        for s in (-1, 1):
            prism(b, F(uu, 44.0, 0.33), F(uu + s * 0.3, 45.3, 0.33), 0.07, 0.03, n=5, mat=ST, cap=True)
    for i in range(int(2 * w / 0.55)):
        u = -w + 0.28 + i * 0.55
        F.box(b, u - 0.15, u + 0.15, 46.55, 46.85, 0.1, 0.5)
    # the crest on the parapet: big and small palm ornaments, thin iron spikes between them
    n = int(round(2 * w / 1.975))
    for i in range(n + 1):
        u = -w - 0.2 + (2 * w + 0.4) * i / n
        big = i % 2 == 0
        h = 1.74 if big else 1.15
        F.box(b, u - 0.32, u + 0.32, 47.8, 48.1, 0.25, 0.7)
        for j in range(-3, 4):
            a = j * 0.36
            L = (h - 0.3) * (1 - 0.1 * abs(j))
            prism(b, F(u, 48.1, 0.48), F(u + math.sin(a) * L * 0.6, 48.1 + math.cos(a) * L, 0.48), 0.09, 0.14 if big else 0.1, n=5, mat=ST, cap=True)
        if i < n:
            for j in range(1, 7):
                x = u + (2 * w + 0.4) / n * j / 7
                F.box(b, x - 0.025, x + 0.025, 47.8, 48.75, 0.45, 0.5, IRON)
    F.box(b, -w - 0.2, w + 0.2, 47.8, 48.12, 0.2, 0.62)


def inscriptions(b):
    """The names under the arch, as rows of small dark cut letters on the inner walls of the piers."""
    for sx in (-1, 1):
        x = sx * MR
        for y0, y1 in ((-HD + 0.9, -SR - 0.6), (SR + 0.6, HD - 0.9)):
            for zb_, zt in ((2.4, 6.6), (7.4, 11.6), (12.4, 16.6)):
                for k, yc in enumerate([y0 + 0.5 + i * (y1 - y0 - 1.0) / 6 for i in range(7)]):
                    z = zb_ + 0.2
                    stop = zt - 0.2 - rnd.random() * 1.4
                    while z < stop:
                        h, w = rnd.uniform(0.07, 0.11), rnd.uniform(0.09, 0.24)
                        face(b, [V((x - sx * 0.012, yc - w, z)), V((x - sx * 0.012, yc + w, z)), V((x - sx * 0.012, yc + w, z + h)), V((x - sx * 0.012, yc - w, z + h))], VA, (-sx, 0, 0))
                        z += h + 0.1
                for z in (zb_, zt):
                    box(b, *sorted((x, x - sx * 0.14))[:1], y0, sorted((x, x - sx * 0.14))[1], y1, z, z + 0.14, ST)


def sides_of_vault(b):
    """The carved panels high on the inner walls, over the side arches."""
    for sx in (-1, 1):
        x = sx * MR
        xa, xb = sorted((x, x - sx * 0.3))
        for y0, y1, z0, z1 in ((-5.6, 5.6, 19.15, 19.4), ):
            pass
        for y0, y1, z0, z1 in ((-9.3, -5.2, 13.0, 19.2), (5.2, 9.3, 13.0, 19.2)):     # the spandrel figures' fields
            box(b, xa, y0, xb, y1, z1, z1 + 0.2, ST)


def ground(b, mp):
    """The paved island, the cobbled ring, the ring of stone posts, the chains, the tomb and its flame."""
    def ring(r0, r1, z, m, n=180):
        k = max(1, int((r1 - r0) / 3.0))
        G = [[(AT[0] + (r0 + (r1 - r0) * j / k) * math.cos(2 * math.pi * i / n), AT[1] + (r0 + (r1 - r0) * j / k) * math.sin(2 * math.pi * i / n)) for i in range(n)] for j in range(k + 1)]
        R = [[b.verts.new((x, y, pf.gz(x, y) + z)) for x, y in row] for row in G]
        for A, B in zip(R, R[1:]):
            for i in range(n):
                f = b.faces.new((A[i], B[i], B[(i + 1) % n], A[(i + 1) % n]))
                f.material_index = m
    ring(0.05, 46.0, 0.17, PV)
    ring(46.0, 49.0, 0.21, GR, 120)
    ring(49.0, 88.0, 0.19, CB)
    for r0 in (55.0, 63.0, 71.0, 79.0, 86.0):
        ring(r0, r0 + 0.5, 0.2, GR)
    for i in range(96):                                                       # the round stone posts
        a = 2 * math.pi * (i + 0.5) / 96
        x, y = AT[0] + 44.5 * math.cos(a), AT[1] + 44.5 * math.sin(a)
        z = pf.gz(x, y) + 0.1
        lathe(b, [(0.34, z), (0.31, z + 0.92), (0.24, z + 1.0), (0.02, z + 1.02)], x, y, 10, ST, False)


def chains(b, pts, h=0.9):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 2.2))
        for i in range(n):
            a = V((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, 0))
            c = V((x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (i + 1) / n, 0))
            prism(b, (a.x, a.y, 0), (a.x, a.y, h + 0.1), 0.11, 0.09, n=6, mat=IRON, cap=True)
            prev = V((a.x, a.y, h))
            for k in range(1, 6):
                p = a.lerp(c, k / 5)
                q = V((p.x, p.y, h - 0.28 * math.sin(math.pi * k / 5)))
                pf.beam(b, prev, q, 0.06, mat=IRON)
                prev = q
        prism(b, (x1, y1, 0), (x1, y1, h + 0.1), 0.11, 0.09, n=6, mat=IRON, cap=True)


def tomb(b, flame):
    z = 0.18
    box(b, -1.5, -0.9, 1.5, 3.9, z, z + 0.12, GR)                      # the granite slab over the grave
    for i in range(9):                                                 # its inscription
        for j in range(3):
            if rnd.random() < 0.85:
                box(b, -0.9 + i * 0.2, 0.7 + j * 0.45, -0.76 + i * 0.2, 0.88 + j * 0.45, z + 0.12, z + 0.135, BR)
    lathe(b, [(1.35, z), (1.3, z + 0.14), (0.45, z + 0.3), (0.42, z + 0.42), (0.3, z + 0.42)], 0, -2.4, 40, BR, False)
    for i in range(40):                                                # the sword blades of the bronze shield
        a = 9 * i
        p, q = pol(0.5, a), pol(1.25, a)
        pf.beam(b, V((p.x, p.y - 2.4, z + 0.31)), V((q.x, q.y - 2.4, z + 0.17)), 0.07, mat=BR)
    lathe(b, [(0.3, z + 0.42), (0.02, z + 0.38)], 0, -2.4, 16, IRON, False)
    for cx, cy in ((1.9, -1.8), (-1.9, -1.4), (1.7, 1.4)):            # wreaths
        for i in range(46):
            a, r = rnd.random() * 6.28, rnd.random() ** 0.5 * 0.55
            prism(b, (cx + r * math.cos(a), cy + r * math.sin(a), z), (cx + r * math.cos(a), cy + r * math.sin(a), z + 0.2 + rnd.random() * 0.12), 0.11, 0.04, n=5, mat=(F1, F2, F3)[i % 3], cap=True)
    chains(b, [(-3.6, -4.6), (3.6, -4.6), (3.6, 5.2), (-3.6, 5.2), (-3.6, -4.6)], 0.8)
    for s in (-1, 1):                                                   # the chains in front of the two long fronts
        chains(b, [(-19, s * 14.6), (-2.5, s * 14.6)], 0.85)
        chains(b, [(2.5, s * 14.6), (19, s * 14.6)], 0.85)
    for i in range(3):                                                  # the flame: three twisted tongues, turned so it flickers
        a = 2.1 * i
        prism(flame, (0.09 * math.cos(a), -2.4 + 0.09 * math.sin(a), z + 0.42), (0.04 * math.cos(a + 2), -2.4 + 0.04 * math.sin(a + 2), z + 0.95 - 0.12 * i), 0.12, 0.01, n=5, mat=0, cap=True)


def people():
    r = random.Random(5)

    def free(u, v):
        if abs(u) < HW + 1.5 and abs(v) < HD + 1.5 and not (abs(u) < MR - 1 or (abs(v) < SR - 1)):
            return False
        return not (abs(u) < 4.5 and -5.5 < v < 6.2)
    n = 0
    while n < 150:                                                      # visitors on the island, in small groups
        a, d = r.random() * 6.28, r.uniform(8, 42)
        u, v = d * math.cos(a), d * math.sin(a) * 0.85
        if not free(u, v):
            continue
        for _ in range(r.choice((1, 2, 2, 3, 4))):
            x, y, _z = world(u + r.uniform(-1.2, 1.2), v + r.uniform(-1.2, 1.2))
            pf.stand(x, y, None, r.random() * 360)
            n += 1
    for u in (-5.5, 5.5):                                              # round the tomb
        for i in range(9):
            x, y, _z = world(u + r.uniform(-0.6, 0.6), -5 + i * 1.3)
            pf.stand(x, y, None, (BEAR + (90 if u < 0 else -90)) % 360)
    for rad, n in ((26.0, 22), (36.0, 26)):
        pf.walk([world(rad * math.cos(2 * math.pi * i / 24), rad * 0.8 * math.sin(2 * math.pi * i / 24), 0.18) for i in range(25)], people=n, width=3.0)
    for i in range(46):                                                  # on the roof terrace
        s = r.choice((-1, 1))
        if i % 3:
            u, v = r.uniform(-HW + 1.2, HW - 1.2), s * r.uniform(HD - 2.2, HD - 1.1)
        else:
            u, v = s * r.uniform(HW - 2.2, HW - 1.1), r.uniform(-HD + 1.2, HD - 1.2)
        x, y, z = world(u, v, pf.gz(AT[0], AT[1]) + 47.9)
        pf.stand(x, y, z, r.random() * 360)


def build(mp):
    glow = (1.0, 0.68, 0.30)
    stone = (0.84, 0.71, 0.49)
    M = [mat("at_stone", stone, 0.88, 0.0, glow, 0.30), mat("at_shade", (0.47, 0.41, 0.31), 0.9, 0.0, glow, 0.22), mat("at_carving_dark", (0.115, 0.095, 0.068), 0.9, 0.0, glow, 0.05),
         mat("at_vault", (0.33, 0.28, 0.20), 0.9, 0.0, glow, 0.20), mat("at_coffer", (0.17, 0.14, 0.095), 0.95, 0.0, glow, 0.16), mat("at_bronze", (0.20, 0.12, 0.05), 0.45, 0.7),
         mat("br_granite", (0.25, 0.235, 0.215), 0.85), mat("br_cobbles", (0.115, 0.112, 0.11), 0.8), mat("br_paving", (0.25, 0.24, 0.225), 0.85), mat("at_relief", stone, 0.88, 0.0, glow, 0.30),
         mat("at_iron", (0.018, 0.018, 0.02), 0.5, 0.4), mat("at_flower_red", (0.4, 0.01, 0.015), 0.7), mat("at_flower_blue", (0.02, 0.05, 0.35), 0.7), mat("at_flower_white", (0.75, 0.6, 0.06), 0.7)]
    z = pf.gz(AT[0], AT[1])
    b = bmesh.new()
    body(b)
    faces = [Face(n) for n in (FRONT, BACK, RIGHT, LEFT)]
    for F in faces:
        dress(b, F)
    inscriptions(b)
    sides_of_vault(b)
    done("at_arch", b, M, BEAR, AT, z)
    # the carving: one object per great group (fused into one stone mass), one for the smaller reliefs
    for F, u, kind in ((faces[0], -14.9, "triumph"), (faces[0], 14.9, "depart"), (faces[1], -14.9, "peace"), (faces[1], 14.9, "resist")):
        g = bmesh.new()
        F.box(g, u - 3.9, u + 3.9, -0.5, 1.6, -0.1, 1.9)                       # the pedestal under the group
        F.box(g, u - 3.4, u + 3.4, 1.6, 5.6, -0.1, 1.45)
        for z0_, z1_, d, wd in ((5.6, 6.0, 1.65, 3.55), (6.0, 6.35, 1.95, 3.8), (6.35, 6.65, 2.15, 4.0), (6.65, 7.4, 1.8, 3.6)):
            F.box(g, u - wd, u + wd, z0_, z1_, -0.1, d)
        done("at_pedestal_" + kind, g, M, BEAR, AT, z)
        sculpt.group("at_group_" + kind, kind, F, u, [M[9], M[SH]], BEAR, AT, z)
    s = bmesh.new()
    for F in faces:
        sculpt.small_reliefs(s, F, F.w > 15, MR if F.w > 15 else SR, MS if F.w > 15 else SS, 9)
    for sx in (-1, 1):                                                          # the long panels on the inner walls, over the side arches
        F = Face((-sx, 0))
        F.o = V((sx * MR, 0, 0))
        for zz in (19.85, 21.72):
            F.box(s, -4.6, 4.6, zz, zz + 0.16, -0.05, 0.22, ST)
        for sy in (-1, 1):
            F.box(s, sy * 4.6 - 0.12, sy * 4.6 + 0.12, 19.85, 21.88, -0.05, 0.22, ST)
        F.box(s, -4.5, 4.5, 20.0, 21.72, -0.05, 0.03, SH)
        sculpt.crowd(s, F, -4.4, 4.4, 20.02, 1.65, 0.24, 9, random.Random(3 + sx))
    done("at_reliefs", s, M, BEAR, AT, z)
    g, fl = bmesh.new(), bmesh.new()
    ground(g, mp)
    done("br_ground", g, M)
    t = bmesh.new()
    tomb(t, fl)
    done("at_tomb", t, M, BEAR, AT, z)
    fm = pf.simple_mat("at_flame", (1.0, 0.33, 0.03), 0.5)
    pf.add_emission(fm, (1.0, 0.42, 0.05), 6.0)
    pf.viewer_emission(fm, (1.0, 0.42, 0.05), 3.0)
    fo = done("at_flame_fire", fl, [fm], BEAR, AT, z)
    fx, fy, _ = world(0, -2.4)
    pf.spin(fo, (fx, fy, z + 0.6), (0, 0, 1), rpm=47)
    pf.glow(fx, fy, z + 1.4, height=1.2, k=0.5)
    people()
    return {"height": 49.54}


# the sizes pf verify compares with the published ones
MEASURES = {"arch_length": 2 * HW, "arch_depth": 2 * HD, "great_vault_height": MS + MR, "great_vault_width": 2 * MR,
            "side_vault_height": SS + SR, "side_vault_width": 2 * SR}
