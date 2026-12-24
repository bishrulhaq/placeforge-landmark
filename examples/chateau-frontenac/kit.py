"""Masonry kit for the hotel (after neuschwanstein/kit.py): walls with real openings, quoined stone surrounds, sash windows with
blinds, copper roofs with standing seams, spiked copper dormers, stone gabled dormers, round towers with real windows.
Heights are given in metres above sea level, as the survey has them; Z0 (the Dufferin Terrace deck) is the scene's zero."""
import contextlib
import math
import random
import bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import pf_core as pf

PI = math.pi
Z0 = 56.0
MATS = {}
ORDER = []
ROOFS = []                                      # every pitched roof as built, for tools/dormers.py
rnd = random.Random(1893)


def srgb(r, g, b):
    return tuple((c / 255.0) ** 2.2 for c in (r, g, b))


def material(key, rgb, rough=0.8, metal=0.0, glow=None, name=None):
    if key in MATS:
        return
    m = pf.simple_mat(name or "cf_" + key, srgb(*rgb), rough, metal)
    if glow:
        pf.viewer_emission(m, glow[0], glow[1])
    MATS[key] = len(ORDER)
    ORDER.append(m)


class B:
    """One building: a bmesh; every point comes in metres above sea level and is stored from the terrace deck."""

    def __init__(self, name):
        self.name, self.bm = name, bmesh.new()
        self.belts, self.late = [], []              # stone belts so far, toothed jambs still to be drawn between them

    def flush(self):
        """Draw the toothed jambs that were put off until every belt of their wall was known: a jamb stops at a belt."""
        late, self.late = self.late, []
        for W, u, z0, z1, side, mat, short, long, course, d in late:
            cuts = sorted((a, c) for w, u0, u1, a, c, dd in self.belts
                          if w.n == W.n and abs((w.a[0] - W.a[0]) * W.n[0] + (w.a[1] - W.a[1]) * W.n[1]) < 0.02
                          and u0 - 0.01 <= u + (W.a[0] - w.a[0]) * W.t[0] + (W.a[1] - w.a[1]) * W.t[1] + side * short <= u1 + 0.01
                          and c > z0 - 0.003 and a < z1 + 0.003 and dd >= d - 0.02)
            z = z0
            for a, c in cuts + [(z1, z1)]:
                e = a if a == c else a - 0.003
                if e - z > 0.12:
                    W._quoins(u, z, e, side, mat, short, long, course, d)
                z = max(z, c + 0.003)

    @contextlib.contextmanager
    def trimmed(self, *solids):
        """Everything drawn inside this block loses what lies within the given convex solids (lists of (point, outward normal)):
        a turret that stands in a wing's corner keeps only the part one can see."""
        self.flush()
        before = set(self.bm.faces)
        yield
        self.flush()
        for planes in solids:
            cand = [f for f in self.bm.faces if f not in before]
            for co, no in planes:
                co, no = Vector(co), Vector(no)
                cand = [f for f in cand if min((v.co - co).dot(no) for v in f.verts) < -1e-4]
                geom = list({e for f in cand for e in (*f.verts, *f.edges)}) + cand
                if not cand:
                    break
                r = bmesh.ops.bisect_plane(self.bm, geom=geom, plane_co=co, plane_no=no, dist=1e-4)
                cand = [f for f in r["geom"] if isinstance(f, bmesh.types.BMFace) and (f.calc_center_median() - co).dot(no) < 0]
            if cand:
                bmesh.ops.delete(self.bm, geom=cand, context="FACES")
        slivers = [f for f in self.bm.faces if f not in before and f.calc_area() < 1.2e-4] if solids else []
        if slivers:
            bmesh.ops.delete(self.bm, geom=slivers, context="FACES")

    def v(self, p):
        return self.bm.verts.new((p[0], p[1], p[2] - Z0))

    def done(self, smooth=False):
        self.flush()
        used = sorted({f.material_index for f in self.bm.faces})
        new = {m: i for i, m in enumerate(used)}
        for f in self.bm.faces:
            f.material_index = new[f.material_index]
        n = sum(len(f.verts) - 2 for f in self.bm.faces)
        o = pf.mesh_obj(self.name, self.bm, [ORDER[m] for m in used], smooth=smooth)
        pf.log("%s: %d triangles, %d materials" % (self.name, n, len(used)))
        return o

    def f(self, pts, mat):
        try:
            q = self.bm.faces.new([self.v(p) for p in pts])
            q.material_index = MATS[mat]
            return q
        except ValueError:
            return None

    def beam(self, p, q, w, mat, h=None):
        pf.beam(self.bm, (p[0], p[1], p[2] - Z0), (q[0], q[1], q[2] - Z0), w, h, mat=MATS[mat])

    # ---- free solids
    def poly_prism(self, pts, z0, z1, mat, top=None, cap=True, bottom=False):
        if pf.signed_area(pts) < 0:
            pts = pts[::-1]
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            if math.hypot(a[0] - b[0], a[1] - b[1]) > 1e-4:
                self.f([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], mat)
        if cap or bottom:
            for t in tessellate_polygon([[Vector((*p, 0)) for p in pts]]):
                (x0, y0), (x1, y1), (x2, y2) = (pts[k] for k in t)
                if (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) < 0:
                    t = t[::-1]
                if cap:
                    self.f([(*pts[k], z1) for k in t], top or mat)
                if bottom:
                    self.f([(*pts[k], z0) for k in t[::-1]], mat)

    def box(self, c, size, rot, mat, top=None, bottom=False):
        """c = centre of the base; size (along, across, up); rot in radians."""
        ca, sa = math.cos(rot), math.sin(rot)
        w, d, h = size[0] / 2, size[1] / 2, size[2]
        q = [(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca) for x, y in ((-w, -d), (w, -d), (w, d), (-w, d))]
        self.poly_prism(q, c[2], c[2] + h, mat, top=top, bottom=bottom)

    def lathe(self, c, prof, mat, seg=32, ph=0.0, cap_top=False, cap_bot=False, a0=None, a1=None):
        """prof [(r, z) ...] bottom to top; mat one key or one per band; a0..a1 (radians) for part of a turn."""
        part = a0 is not None
        n = seg + 1 if part else seg
        ang = [(a0 + (a1 - a0) * i / seg) if part else ph + 2 * PI * i / seg for i in range(n)]
        R = []
        for r, z in prof:
            if r < 1e-3:
                R.append([self.v((c[0], c[1], z))])
            else:
                R.append([self.v((c[0] + r * math.cos(a), c[1] + r * math.sin(a), z)) for a in ang])
        for k, (a, b) in enumerate(zip(R, R[1:])):
            mi = MATS[mat if isinstance(mat, str) else mat[k]]
            for i in range(seg):
                j = i + 1 if part else (i + 1) % seg
                vs = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
                u = []
                for v in vs:
                    if v not in u:
                        u.append(v)
                if len(u) > 2:
                    self.bm.faces.new(u).material_index = mi
        if cap_top and len(R[-1]) > 2:
            self.bm.faces.new(R[-1]).material_index = MATS[mat if isinstance(mat, str) else mat[-1]]
        if cap_bot and len(R[0]) > 2:
            self.bm.faces.new(R[0][::-1]).material_index = MATS[mat if isinstance(mat, str) else mat[0]]

    def arc_block(self, c, a, half, r0, r1, z0, z1, mat, z0in=None):
        zi = z0 if z0in is None else z0in
        aa, ab = a - half, a + half
        P = lambda r, an, z: (c[0] + r * math.cos(an), c[1] + r * math.sin(an), z)
        self.f([P(r1, aa, z0), P(r1, ab, z0), P(r1, ab, z1), P(r1, aa, z1)], mat)
        self.f([P(r0, aa, z1), P(r1, aa, z1), P(r1, ab, z1), P(r0, ab, z1)], mat)
        self.f([P(r0, aa, zi), P(r0, ab, zi), P(r1, ab, z0), P(r1, aa, z0)], mat)
        self.f([P(r0, aa, zi), P(r1, aa, z0), P(r1, aa, z1), P(r0, aa, z1)], mat)
        self.f([P(r1, ab, z0), P(r0, ab, zi), P(r0, ab, z1), P(r1, ab, z1)], mat)

    def corbels(self, c, r0, r1, zb, zt, n, mat, frac=0.5, ph=0.0, a0=0.0, a1=2 * PI):
        """n flared corbels carrying a ring between r0 and r1."""
        st = (a1 - a0) / n
        for k in range(n):
            a = ph + a0 + st * (k + 0.5)
            self.arc_block(c, a, st / 2 * frac, r0 - 0.05, r1, zb + (zt - zb) * 0.5, zt + 0.02, mat, z0in=zb)

    def spike(self, c, z, h, mat="cop", r=0.07, ball=True):
        """The finials on every hat, turret and ridge end: a tapering rod with a collar."""
        if ball:
            self.lathe(c, [(r, z - 0.1), (r * 2.4, z + h * 0.10), (r * 2.4, z + h * 0.13), (r, z + h * 0.20), (0.012, z + h)], mat, 6)
        else:
            self.lathe(c, [(r, z - 0.1), (0.012, z + h)], mat, 4)

    def cone(self, c, r, z0, z1, mat, seg=24, bell=0.10, eave=0.25, under=None, ribs=True, spike=0.0):
        """A round copper roof with a flared foot, seams and a spike."""
        R = r + eave
        rm = r * 0.86
        zm = z0 + (z1 - z0) * bell
        prof = [(R, z0 - 0.14), (R, z0), (rm, zm), (0.09, z1)]
        self.lathe(c, prof, [under or mat + "_d", mat, mat], seg, cap_bot=True)
        if ribs:
            for k in range(seg):
                a = 2 * PI * k / seg
                ca, sa = math.cos(a), math.sin(a)
                q = [(c[0] + (x + 0.03) * ca, c[1] + (x + 0.03) * sa, z) for x, z in ((R, z0), (rm, zm), (0.10, z1))]
                for p0, p1 in zip(q, q[1:]):
                    seam(self, p0, p1, (ca, sa, 0.25), mat + "_d")
        if spike:
            self.spike(c, z1 - 0.1, spike, mat + "_d", r=0.09)


def seam(b, p0, p1, n, mat, w=0.07, h=0.07):
    """A standing seam: two narrow faces meeting in an edge."""
    P0, P1, N = Vector(p0), Vector(p1), Vector(n).normalized()
    d = (P1 - P0)
    if d.length < 0.2:
        return
    s = d.cross(N).normalized() * (w / 2)
    a, c, e, g = P0 - s, P1 - s, P1 + s, P0 + s
    t0, t1 = P0 + N * h, P1 + N * h
    b.f([a, t0, t1, c], mat)
    b.f([t0, g, e, t1], mat)


def arch_poly(u, z0, w, h, arch=True, n=6, rise=None):
    """An opening's outline (counter-clockwise). arch: True = half round, or a number = the rise of a flatter arch in metres."""
    a, b = u - w / 2, u + w / 2
    if not arch:
        return [(a, z0), (b, z0), (b, z0 + h), (a, z0 + h)]
    k = w / 2 if arch is True else float(arch)
    zs = z0 + h - k
    return [(a, z0), (b, z0)] + [(u + w / 2 * math.cos(PI * i / n), zs + k * math.sin(PI * i / n)) for i in range(n + 1)]


def clip(poly, z, keep_above):
    out = []
    n = len(poly)
    ins = (lambda p: p[1] >= z - 1e-9) if keep_above else (lambda p: p[1] <= z + 1e-9)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if ins(a):
            out.append(a)
        if ins(a) != ins(b):
            t = (z - a[1]) / (b[1] - a[1])
            out.append((a[0] + t * (b[0] - a[0]), z))
    return out


def pane():
    k = rnd.random()
    return "lit" if k < 0.42 else "pane"


class Wall:
    """A wall plane from a to c (seen from outside, a is on the left, c on the right). u runs a to c, d outward."""

    def __init__(self, b, a, c, d=0.0):
        self.b = b
        self.L = math.hypot(c[0] - a[0], c[1] - a[1])
        self.t = ((c[0] - a[0]) / self.L, (c[1] - a[1]) / self.L)
        self.n = (self.t[1], -self.t[0])
        self.a = (a[0] + self.n[0] * d, a[1] + self.n[1] * d)
        self.open = []
        self.rot = math.atan2(self.t[1], self.t[0])

    def p(self, u, z, d=0.0):
        return (self.a[0] + self.t[0] * u + self.n[0] * d, self.a[1] + self.t[1] * u + self.n[1] * d, z)

    def xy(self, u, d=0.0):
        return self.p(u, 0, d)[:2]

    # ---- solids in the wall's plane
    def prism(self, poly, d0, d1, mat, side=None, front=True):
        d0 = 0.001 if -0.06 < d0 < 0.001 else d0
        A = sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))
        if A < 0:
            poly = poly[::-1]
        n = len(poly)
        if front:
            for t in tessellate_polygon([[Vector((*q, 0)) for q in poly]]):
                (x0, y0), (x1, y1), (x2, y2) = (poly[k] for k in t)
                if (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) < 0:
                    t = t[::-1]
                self.b.f([self.p(*poly[k], d1) for k in t], mat)
        for i in range(n):
            q, r = poly[i], poly[(i + 1) % n]
            if abs(q[0] - r[0]) + abs(q[1] - r[1]) > 1e-5:
                self.b.f([self.p(*q, d0), self.p(*r, d0), self.p(*r, d1), self.p(*q, d1)], side or mat)

    def rect(self, u0, u1, z0, z1, d0, d1, mat):
        d0 = 0.001 if -0.06 < d0 < 0.001 else d0               # belts and frames sit on the wall, they are not sunk into it
        if u1 - u0 > 1.5 and z1 - z0 < 0.9 and d0 < 0.05:
            self.b.belts.append((self, u0, u1, z0, z1, d1))
        self.b.f([self.p(u0, z0, d1), self.p(u1, z0, d1), self.p(u1, z1, d1), self.p(u0, z1, d1)], mat)
        for q, r in (((u0, z0), (u1, z0)), ((u1, z0), (u1, z1)), ((u1, z1), (u0, z1)), ((u0, z1), (u0, z0))):
            self.b.f([self.p(*q, d0), self.p(*r, d0), self.p(*r, d1), self.p(*q, d1)], mat)

    def plate(self, u0, u1, z0, z1, d, mat):
        self.b.f([self.p(u0, z0, d), self.p(u1, z0, d), self.p(u1, z1, d), self.p(u0, z1, d)], mat)

    def band(self, z0, z1, d, mat, u0=None, u1=None):
        self.rect(-d if u0 is None else u0, self.L + d if u1 is None else u1, z0, z1, -0.05, d, mat)

    def archivolt(self, u, zs, r0, r1, d, mat, n=8, k=1.0, d0=-0.05):
        P = [(u + r1 * math.cos(PI * i / n), zs + r1 * k * math.sin(PI * i / n)) for i in range(n + 1)]
        P += [(u + r0 * math.cos(PI * i / n), zs + r0 * k * math.sin(PI * i / n)) for i in range(n, -1, -1)]
        self.prism(P, d0, d, mat)

    def corbels(self, zb, zt, d0, d1, pitch, mat, u0=0.0, u1=None, frac=0.5):
        """A row of flared corbels under a projecting storey (from depth d0 at the foot to d1 at the head)."""
        u1 = self.L if u1 is None else u1
        n = max(1, int(round((u1 - u0) / pitch)))
        st = (u1 - u0) / n
        zm = zb + (zt - zb) * 0.5
        for k in range(n):
            a, c = u0 + st * (k + 0.5 - frac / 2), u0 + st * (k + 0.5 + frac / 2)
            P = self.p
            self.b.f([P(a, zm, d1), P(c, zm, d1), P(c, zt, d1), P(a, zt, d1)], mat)
            self.b.f([P(a, zb, d0), P(c, zb, d0), P(c, zm, d1), P(a, zm, d1)], mat)
            self.b.f([P(a, zb, d0), P(a, zm, d1), P(a, zt, d1), P(a, zt, d0)], mat)
            self.b.f([P(c, zb, d0), P(c, zt, d0), P(c, zt, d1), P(c, zm, d1)], mat)

    def quoins(self, u, z0, z1, side, mat="stone", short=0.20, long=0.42, course=0.36, d=0.045):
        """Toothed stone jamb beside an opening: side -1 grows to the left of u, +1 to the right. Drawn by B.flush, between the belts."""
        self.b.late.append((self, u, z0, z1, side, mat, short, long, course, d))

    def _quoins(self, u, z0, z1, side, mat, short, long, course, d):
        n = max(1, int(round((z1 - z0) / course)))
        st = (z1 - z0) / n
        pts = []
        for k in range(n):
            w = long if k % 2 == 0 else short
            pts += [(u + side * w, z0 + k * st), (u + side * w, z0 + (k + 1) * st)]
        poly = [(u, z0)] + pts + [(u, z1)]
        self.prism(poly, -0.02, d, mat)

    # ---- openings
    def hole(self, poly, depth=0.30, glass=None, jamb="stone"):
        self.open.append((poly, depth, glass or pane(), jamb))

    def sash(self, u, z, w, h, arch=False, transom=None, depth=0.30, jamb="stone", frame="sash", blinds=0.75, bar="stone", door=False):
        """One window: the opening, its dark sash frame, a meeting rail, and usually a blind part way down."""
        self.hole(arch_poly(u, z, w, h, arch), depth, jamb=jamb)
        t, d = 0.075, -depth + 0.05
        a, c = u - w / 2, u + w / 2
        k = 0 if not arch else (w / 2 if arch is True else float(arch))
        zt = z + h - k
        self.plate(a, a + t, z, zt, d, frame)
        self.plate(c - t, c, z, zt, d, frame)
        self.plate(a, c, z, z + t * 1.3, d, frame)
        if not arch:
            self.plate(a, c, z + h - t, z + h, d, frame)
        if transom:
            self.rect(a, c, z + h * transom - 0.08, z + h * transom + 0.08, -depth, -0.03, bar)
        else:
            self.plate(a, c, z + h * 0.5 - 0.035, z + h * 0.5 + 0.035, d, frame)
        if door:
            self.plate(u - t * 0.6, u + t * 0.6, z, zt, d, frame)
        elif rnd.random() < blinds:
            drop = rnd.choice((0.30, 0.42, 0.5, 0.5, 0.62))
            top = zt if arch else z + h - t
            lo = max(z + 0.2, z + h * (1 - drop))
            if top - lo > 0.1:
                self.plate(a + t, c - t, lo, top, d - 0.02, rnd.choice(("blind", "blind", "blind_b")))

    def windows(self, z, h, cols, trim=True, lintel=True, sill=True, gap=0.9, mat="stone", **kw):
        """A row of windows [(u, w), ...]; close neighbours share one stone surround with mullions between them."""
        cols = sorted(cols)
        groups = [[cols[0]]] if cols else []
        for q in cols[1:]:
            p = groups[-1][-1]
            if q[0] - q[1] / 2 - (p[0] + p[1] / 2) < gap:
                groups[-1].append(q)
            else:
                groups.append([q])
        for g in groups:
            for u, w in g:
                self.sash(u, z, w, h, **kw)
            if not trim:
                continue
            a, c = g[0][0] - g[0][1] / 2, g[-1][0] + g[-1][1] / 2
            arch = kw.get("arch")
            top = z + h - (0 if not arch else g[0][1] / 2 if arch is True else float(arch))
            self.quoins(a, z, top, -1, mat)
            self.quoins(c, z, top, 1, mat)
            for (u0, w0), (u1, w1) in zip(g, g[1:]):
                self.rect(u0 + w0 / 2, u1 - w1 / 2, z, top, -0.02, 0.045, mat)
            if arch:
                for u, w in g:
                    self.archivolt(u, top, w / 2 + 0.005, w / 2 + 0.24, 0.05, mat, 6, k=1.0 if arch is True else float(arch) / (w / 2))
            elif lintel:
                self.rect(a - 0.34, c + 0.34, z + h, z + h + 0.28, -0.02, 0.055, mat)
            if sill:
                self.rect(a - 0.26, c + 0.26, z - 0.17, z, -0.02, 0.11, mat)

    def cut(self, z0, z1, mat, outline=None, zones=()):
        """The wall itself with every opening cut out. zones = [(z, mat), ...]: the material from z upwards (mat below the first)."""
        out = outline or [(0, z0), (self.L, z0), (self.L, z1), (0, z1)]
        lo, hi = min(p[1] for p in out), max(p[1] for p in out)
        spans = sorted((min(p[1] for p in o[0]), max(p[1] for p in o[0])) for o in self.open)
        cuts = [lo]
        top = None
        for a, b in spans:
            if top is not None and a > top + 0.1:
                cuts.append((a + top) / 2)
            top = b if top is None else max(top, b)
        cuts.append(hi)
        for z, _ in zones:
            if lo < z < hi and not any(a < z < c for a, c in spans):
                cuts.append(z)
        cuts = sorted(set(cuts))

        def m_at(z):
            m = mat
            for zz, k in zones:
                if z > zz:
                    m = k
            return m
        for za, zb in zip(cuts, cuts[1:]):
            q = clip(clip(out, za, True), zb, False)
            hs = [o for o in self.open if za - 1e-6 <= min(p[1] for p in o[0]) and max(p[1] for p in o[0]) <= zb + 1e-6]
            hs.sort(key=lambda o: o[0][0][0])
            groups = [hs[i:i + 4] for i in range(0, len(hs), 4)] or [[]]
            us = [min(p[0] for p in q)]
            for g0, g1 in zip(groups, groups[1:]):
                us.append((max(p[0] for o in g0 for p in o[0]) + min(p[0] for o in g1 for p in o[0])) / 2)
            us.append(max(p[0] for p in q))
            for (ua, ub), g in zip(zip(us, us[1:]), groups):
                sw = lambda P: [(y, x) for x, y in P]
                s = sw(clip(clip(sw(q), ua, True), ub, False))
                s = [p for i, p in enumerate(s) if abs(p[0] - s[i - 1][0]) + abs(p[1] - s[i - 1][1]) > 1e-6]
                if len(s) < 3:
                    continue
                loops = [[Vector((*p, 0)) for p in s]] + [[Vector((*p, 0)) for p in o[0]] for o in g]
                flat = [p for l in loops for p in l]
                area = 0.0
                m = m_at((za + zb) / 2)
                for t in tessellate_polygon(loops):
                    A, C, D = (flat[k] for k in t)
                    k = (C.x - A.x) * (D.y - A.y) - (D.x - A.x) * (C.y - A.y)
                    if abs(k) < 1e-9:
                        continue
                    area += abs(k) / 2
                    if k < 0:
                        C, D = D, C
                    self.b.f([self.p(v.x, v.y) for v in (A, C, D)], m)
                ar = lambda P: abs(sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P)))) / 2
                want = ar(s) - sum(ar(o[0]) for o in g)
                if abs(area - want) > 0.02 * max(want, 1):
                    pf.log("KIT WARNING wall %s z %.1f..%.1f u %.1f..%.1f: area %.2f, wanted %.2f" % (self.b.name, za, zb, ua, ub, area, want))
        for poly, dp, gl, jamb in self.open:
            n = len(poly)
            for i in range(n):
                a, b = poly[i], poly[(i + 1) % n]
                self.b.f([self.p(*a, 0), self.p(*a, -dp), self.p(*b, -dp), self.p(*b, 0)], jamb)
            if gl == "none":                                  # an open passage: nothing behind the jambs
                continue
            for t in tessellate_polygon([[Vector((*p, 0)) for p in poly]]):
                A, C, D = (poly[k] for k in t)
                if (C[0] - A[0]) * (D[1] - A[1]) - (D[0] - A[0]) * (C[1] - A[1]) < 0:
                    C, D = D, C
                self.b.f([self.p(*v, -dp) for v in (A, C, D)], gl)
        self.open = []


def ring(b, c, r, z0, z1, mat, wins=(), step=7.0, a0=-180.0, a1=180.0, depth=0.30, jamb="stone", inner=None):
    """One storey of a round tower with real openings. wins = [(angle deg, width, sill z, height[, opts]), ...]."""
    ws = sorted((w for w in wins), key=lambda w: w[0])
    edges = []
    for w in ws:
        h = math.degrees(math.asin(min(0.99, w[1] / 2 / r)))
        edges.append((w[0] - h, w[0] + h, w))
    P = lambda a, z, rr=r: (c[0] + rr * math.cos(math.radians(a)), c[1] + rr * math.sin(math.radians(a)), z)
    cur = a0
    for e0, e1, w in edges + [(a1, a1, None)]:
        n = max(1, int(math.ceil((e0 - cur) / step - 1e-6))) if e0 - cur > 1e-6 else 0
        for k in range(n):
            s, t = cur + (e0 - cur) * k / n, cur + (e0 - cur) * (k + 1) / n
            b.f([P(s, z0), P(t, z0), P(t, z1), P(s, z1)], mat)
        if w:
            a, z, wd, hh = w[0], w[2], w[1], w[3]
            o = w[4] if len(w) > 4 else {}
            # the chord across the opening, counter-clockwise like every outer wall, so that its normal points out
            W = Wall(b, P(e0, 0)[:2], P(e1, 0)[:2])
            W.sash(W.L / 2, z, W.L - 0.002, hh, depth=depth, jamb=jamb, **o)
            W.cut(z0, z1, mat)
        cur = e1


def ring_quoins(b, c, r, a, w, z0, z1, side, mat="stone"):
    """Toothed jamb on the curve beside a window group (a = angle of the opening's edge, side +1 = growing angle)."""
    n = max(2, int(round((z1 - z0) / 0.36)))
    st = (z1 - z0) / n
    for k in range(n):
        wd = 0.42 if k % 2 == 0 else 0.2
        h = math.degrees(wd / r) / 2
        b.arc_block(c, math.radians(a + side * h), math.radians(h), r - 0.02, r + 0.045, z0 + k * st, z0 + (k + 1) * st, mat)


def slope(b, e0, e1, r1, r0, mat="cop", thick=0.20, rib=0.66, lip=True):
    """One roof slope: eave e0-e1, ridge r0-r1 (3D points, e0 below r0), a sheet with standing seams."""
    E0, E1, R1, R0 = (Vector(p) for p in (e0, e1, r1, r0))
    n = (E1 - E0).cross(R0 - E0)
    if n.length < 1e-6:
        n = (E1 - E0).cross(R1 - E0)
    n.normalize()
    if n.z < 0:
        n = -n
    dn = n * thick
    top = [E0, E1, R1, R0] if (R1 - R0).length > 1e-3 else [E0, E1, R1]
    if (top[1] - top[0]).cross(top[2] - top[0]).dot(n) < 0:
        top = top[::-1]
    b.f([tuple(p) for p in top], mat)
    if lip:
        for i in range(len(top)):
            p, q = top[i], top[(i + 1) % len(top)]
            b.f([tuple(p - dn), tuple(q - dn), tuple(q), tuple(p)], mat + "_d")
        b.f([tuple(p - dn) for p in top[::-1]], mat + "_d")
    if rib:
        # seams run straight up the slope, at even spacing along the eave, clipped to the slope's own outline
        ex = (E1 - E0).normalized()
        up = n.cross(ex)
        if up.z < 0:
            up = -up
        Q = [((p - E0).dot(ex), (p - E0).dot(up)) for p in top]
        L = (E1 - E0).length
        m = max(1, int(L / rib))
        for k in range(1, m):
            x = L * k / m
            ys = []
            for i in range(len(Q)):
                (x0, y0), (x1, y1) = Q[i], Q[(i + 1) % len(Q)]
                if (x0 - x) * (x1 - x) < 0:
                    ys.append(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
            if len(ys) >= 2 and max(ys) - min(ys) > 0.5:
                seam(b, E0 + ex * x + up * min(ys) + n * 0.005, E0 + ex * x + up * max(ys) + n * 0.005, n, mat + "_d")


def solid(pts, z0, z1, inset=-0.004):
    """A convex upright block (plan points, metres above sea level) as planes for B.trimmed. It reaches 4 mm past its faces,
    so that what is trimmed ends just clear of the wall it runs into."""
    pts = pts if pf.signed_area(pts) > 0 else pts[::-1]
    out = [((0, 0, z0 - Z0), (0, 0, -1)), ((0, 0, z1 - Z0), (0, 0, 1))]
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        if (x1 - x0) * (y2 - y1) - (y1 - y0) * (x2 - x1) < -1e-6:
            raise ValueError("solid: the plan is not convex at %s" % (pts[(i + 1) % n],))
        L = math.hypot(x1 - x0, y1 - y0)
        no = ((y1 - y0) / L, -(x1 - x0) / L, 0.0)
        out.append(((x0 - no[0] * inset, y0 - no[1] * inset, 0.0), no))
    return out


def tube(c, r, z0, z1, n=24):
    """A round shaft as planes for B.trimmed: walls and eaves that meet a turret stop at its face."""
    q = r / math.cos(PI / n)
    return solid([(c[0] + q * math.cos(2 * PI * i / n), c[1] + q * math.sin(2 * PI * i / n)) for i in range(n)], z0, z1, 0.0)


def under(R, inset=-0.004, drop=0.8):
    """The space under a Roof as planes for B.trimmed: a smaller roof that runs into a bigger one stops at its slopes."""
    out = [((0, 0, R.ze - drop - Z0), (0, 0, -1)), ((0, 0, R.zr - Z0), (0, 0, 1))]
    a = Vector((*R.F(0, 0), 0))
    ex, ey = Vector((*R.F(1, 0), 0)) - a, Vector((*R.F(0, 1), 0)) - a
    up = Vector((0, 0, 1))
    rows = [(ey, R.T, R.F(0, R.flat)), (-ey, R.T, R.F(0, -R.flat))]
    rows.append((-ex, R.t0 or None, R.F(R.s0, 0)))
    rows.append((ex, R.t1 or None, R.F(R.s1, 0)))
    for d, T, p in rows:
        no = d.copy() if T is None else (d * T + up).normalized()
        co = Vector((*p, R.zr - Z0)) - no * inset
        out.append((tuple(co), tuple(no)))
    return out


def fr(p0, deg):
    """(s, t) to world: s along the axis from p0, t to its left."""
    a = math.radians(deg)
    ax, nx = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    F = lambda s, t: (p0[0] + ax[0] * s + nx[0] * t, p0[1] + ax[1] * s + nx[1] * t)
    F.deg = deg
    F.rad = a
    return F


class Roof:
    """A pitched wing: ridge from s0 to s1 at zr. ze is the height where the slope meets the wall line; the eaves run on past it.
    Ends are hipped (hip slope in degrees) or open (None). flat = half width of a flat top."""

    def __init__(self, b, F, s0, s1, zr, ze, pitch, hip0=None, hip1=None, mat="cop", ze_r=None, rib=0.66, flat=0.0, over=0.36, crest=True, mat_l=None, slats=None, rib_top=None):
        # rib_top: height above which the right-hand rib of the far hip is left out, where another slope runs on past it
        self.ml = mat_l or mat                      # the left slope may have been re-clad on its own
        self.b, self.F, self.zr, self.ze, self.mat, self.over = b, F, zr, ze, mat, over
        T = math.tan(math.radians(pitch))
        self.T = T
        self.s0, self.s1 = s0, s1
        zl, zq = ze, ze if ze_r is None else ze_r
        self.zl, self.zq = zl, zq
        self.hl, self.hr = (zr - zl) / T + flat, (zr - zq) / T + flat
        self.flat = flat
        ROOFS.append({"b": b.name, "p0": [round(q, 3) for q in F(0, 0)], "deg": F.deg, "s0": s0, "s1": s1, "zr": zr, "zl": zl, "zq": zq, "T": T, "flat": flat, "hl": self.hl, "hr": self.hr})
        self.t0 = 0.0 if hip0 is None else math.tan(math.radians(hip0))
        self.t1 = 0.0 if hip1 is None else math.tan(math.radians(hip1))
        k0 = (zr - ze) / self.t0 if hip0 else 0.0
        k1 = (zr - ze) / self.t1 if hip1 else 0.0
        self.k0, self.k1 = k0, k1
        P = lambda s, t, z: (*F(s, t), z)
        self.P = P
        for side, h, z in ((1, self.hl, zl), (-1, self.hr, zq)):
            if slats:                               # an open band (z from, z to) of the long slopes, closed only by slats
                za, zb = slats
                q = lambda v: (P(s0 - ((zr - v) / self.t0 if hip0 else 0), side * (flat + (zr - v) / T), v), P(s1 + ((zr - v) / self.t1 if hip1 else 0), side * (flat + (zr - v) / T), v))
                for lo, hi in ((z, za), (zb, zr - 0.02)):
                    (a0, a1), (c0, c1) = q(lo), q(hi)
                    slope(b, *((a1, a0, c0, c1) if side > 0 else (a0, a1, c1, c0)), mat=self.ml if side > 0 else mat, rib=rib, thick=0.14)
                (a0, a1), (c0, c1) = q(za), q(zb)
                k0b, k1b = (zr - zb) / self.t0 if hip0 else 0.0, (zr - zb) / self.t1 if hip1 else 0.0
                sa, sb = s0 - k0b, s1 + k1b
                n = max(3, int((sb - sa) / 0.92))
                for i in range(n + 1):
                    x = sa + (sb - sa) * i / n
                    b.beam(P(x, side * (flat + (zr - za) / T), za), P(x, side * (flat + (zr - zb) / T), zb), 0.34, mat, 0.12)
                if side > 0:
                    m = flat + (zr - za) / T
                    b.f([P(s0, -m, za), P(s1, -m, za), P(s1, m, za), P(s0, m, za)], mat + "_d")
                continue
            e0, e1 = P(s0 - k0, side * h, z), P(s1 + k1, side * h, z)
            r0, r1 = P(s0, side * flat, zr), P(s1, side * flat, zr)
            slope(b, *((e1, e0, r0, r1) if side > 0 else (e0, e1, r1, r0)), mat=self.ml if side > 0 else mat, rib=rib, thick=0.14)
        for hip, s, k, sg in ((hip0, s0, k0, -1), (hip1, s1, k1, 1)):
            if hip:
                a, c = P(s + sg * k, -sg * (self.hr if sg > 0 else self.hl), ze), P(s + sg * k, sg * (self.hl if sg > 0 else self.hr), ze)
                if rib_top and sg > 0:                      # two pieces; the upper one is drawn in from the covered edge
                    v = (zr - rib_top) / (zr - ze)
                    m0, m1 = P(s + k * v, -(flat + (self.hr - flat) * v), rib_top), P(s + k * v, flat + (self.hl - flat) * v, rib_top)
                    n0 = P(s + k * v, -(flat + (self.hr - flat) * v) + 0.4, rib_top)
                    slope(b, a, c, m1, m0, mat=mat, rib=rib, thick=0.14)
                    slope(b, n0, m1, P(s, flat + 0.42, zr), P(s, flat + 0.4, zr), mat=mat, rib=rib, thick=0.14, lip=False)
                else:
                    slope(b, a, c, P(s, sg * flat, zr), P(s, -sg * flat, zr), mat=mat, rib=rib, thick=0.14)
                for t, h in ((1, self.hl), (-1, self.hr)):
                    top = P(s, t * flat, zr + 0.02)
                    if rib_top and sg > 0 and t < 0:
                        v = (zr - rib_top) / (zr - ze)
                        top = P(s + k * v, t * (flat + (h - flat) * v), rib_top + 0.02)
                    b.beam(P(s + sg * k, t * h, ze + 0.02), top, 0.16, mat + "_d")
        if flat:
            b.f([P(s0, -flat, zr), P(s1, -flat, zr), P(s1, flat, zr), P(s0, flat, zr)], mat)
            b.f([P(s0, flat, zr - 0.14), P(s1, flat, zr - 0.14), P(s1, -flat, zr - 0.14), P(s0, -flat, zr - 0.14)], mat + "_d")
            for t in (-flat, flat):
                b.beam(P(s0, t, zr + 0.03), P(s1, t, zr + 0.03), 0.16, mat + "_d")
        elif crest:
            b.beam(P(s0, 0, zr + 0.05), P(s1, 0, zr + 0.05), 0.24, mat + "_d")

    def z(self, t):
        return self.zr - max(0.0, abs(t) - self.flat) * self.T

    def at(self, z):
        """Distance from the ridge where the slope passes height z."""
        return self.flat + (self.zr - z) / self.T

    def eave(self, side, skips=(), s0=None, s1=None, rail=True, gutter="gutter", cut0=False, cut1=False):
        """The overhang with its dark gutter and snow rail, left out where stone dormers [(centre, width)] cut through it."""
        b, P, o, T = self.b, self.P, self.over, self.T
        mt = self.ml if side > 0 else self.mat
        h, z = (self.hl, self.zl) if side > 0 else (self.hr, self.zq)
        a0 = self.s0 - self.k0 if s0 is None else s0
        a1 = self.s1 + self.k1 if s1 is None else s1
        m0 = o * T / self.t0 if self.t0 and s0 is None else 0.0
        m1 = o * T / self.t1 if self.t1 and s1 is None else 0.0
        runs, cur = [], a0
        for c, w in sorted(skips):
            if c - w / 2 > cur + 0.05:
                runs.append((cur, c - w / 2))
            cur = max(cur, c + w / 2)
        if a1 > cur + 0.05:
            runs.append((cur, a1))
        for u0, u1 in runs:
            v0, v1 = u0 - (m0 if u0 == a0 else 0), u1 + (m1 if u1 == a1 else 0)
            i0, i1, o0, o1 = P(u0, side * h, z), P(u1, side * h, z), P(v0, side * (h + o), z - o * T), P(v1, side * (h + o), z - o * T)
            q = [o1, o0, i0, i1] if side > 0 else [o0, o1, i1, i0]
            b.f(q, mt)
            zb = z - o * T - 0.10
            j0, j1, g0, g1 = P(u0, side * (h - 0.05), zb), P(u1, side * (h - 0.05), zb), P(v0, side * (h + o), zb), P(v1, side * (h + o), zb)
            b.f([g0, g1, j1, j0] if side > 0 else [g1, g0, j0, j1], mt + "_d")
            b.f([o0, o1, g1, g0] if side > 0 else [o1, o0, g0, g1], mt + "_d")
            b.beam(P(v0, side * (h + o + 0.05), z - o * T - 0.06), P(v1, side * (h + o + 0.05), z - o * T - 0.06), 0.16, gutter)
            for s, i, oo, g, j in ((u0, i0, o0, g0, j0), (u1, i1, o1, g1, j1)):
                b.f([i, oo, g, j], mt + "_d")
            if rail and u1 - u0 > 1.0:
                t = h - 0.15
                zz = self.z(t) if side > 0 or self.zq == self.zl else z + 0.15 * T
                n = max(1, int((u1 - u0) / 1.3))
                for k in range(n + 1):
                    s = u0 + 0.1 + (u1 - u0 - 0.2) * k / n
                    b.beam(P(s, side * t, zz - 0.05), P(s, side * t, zz + 0.36), 0.035, gutter)
                b.beam(P(u0 + 0.1, side * t, zz + 0.36), P(u1 - 0.1, side * t, zz + 0.36), 0.035, gutter)

    def hip_eave(self, end, gutter="gutter"):
        b, P, o, T = self.b, self.P, self.over, self.T
        sg = 1 if end else -1
        th = self.t1 if end else self.t0
        s = (self.s1 + self.k1) if end else (self.s0 - self.k0)
        m = o * T / th
        z = self.ze
        i0, i1 = P(s, -self.hr, z), P(s, self.hl, z)
        o0, o1 = P(s + sg * m, -(self.hr + o), z - o * T), P(s + sg * m, self.hl + o, z - o * T)
        b.f([o0, o1, i1, i0] if sg > 0 else [o1, o0, i0, i1], self.mat)
        zb = z - o * T - 0.10
        g0, g1 = P(s + sg * m, -(self.hr + o), zb), P(s + sg * m, self.hl + o, zb)
        j0, j1 = P(s, -self.hr, zb), P(s, self.hl, zb)
        b.f([g1, g0, j0, j1] if sg > 0 else [g0, g1, j1, j0], self.mat + "_d")
        b.f([g0, g1, o1, o0] if sg > 0 else [g1, g0, o0, o1], self.mat + "_d")
        b.beam(P(s + sg * (m + 0.05), -(self.hr + o), z - o * T - 0.06), P(s + sg * (m + 0.05), self.hl + o, z - o * T - 0.06), 0.16, gutter)

    def lucarne(self, side, s, t, w=1.25, h=1.75, hat=2.2, mat=None, win=True, louvre=False):
        """A small copper dormer: a boxed window in the slope under a flared pyramid hat with a spike. t = distance of its face from the ridge."""
        b, F = self.b, self.F
        m = mat or (self.ml if side > 0 else self.mat)
        z0 = self.z(t)
        z1 = z0 + h
        p, q = (F(s + w / 2, t), F(s - w / 2, t)) if side > 0 else (F(s - w / 2, -t), F(s + w / 2, -t))
        lucarne(b, p, q, z0, z1, h / self.T + 0.15, hat, m, win, louvre)


def lucarne(b, p, q, z0, z1, back, hat, m, win=True, louvre=False):
    W = Wall(b, p, q)
    w = W.L
    d = m + "_d"
    W.b.f([W.p(0, z0 - 0.1, 0), W.p(0, z1, 0), W.p(0, z1, -back), W.p(0, z0 - 0.1, -0.1)], d)
    W.b.f([W.p(w, z0 - 0.1, 0), W.p(w, z0 - 0.1, -0.1), W.p(w, z1, -back), W.p(w, z1, 0)], d)
    u0, u1, za, zb = 0.17, w - 0.17, z0 + 0.22, z1 - 0.16
    # the front is a frame round a recessed window
    for a, c, e, g in ((0, u0, z0 - 0.1, z1), (u1, w, z0 - 0.1, z1), (u0, u1, z0 - 0.1, za), (u0, u1, zb, z1)):
        W.plate(a, c, e, g, 0.0, d)
    dp = -0.14
    for (a, e), (c, g) in (((u0, za), (u1, za)), ((u1, za), (u1, zb)), ((u1, zb), (u0, zb)), ((u0, zb), (u0, za))):
        b.f([W.p(a, e, 0), W.p(a, e, dp), W.p(c, g, dp), W.p(c, g, 0)], d)
    if louvre:
        W.plate(u0, u1, za, zb, dp, "louvre")
    else:
        W.plate(u0, u1, za, zb, dp, pane())
        zm = (za + zb) / 2
        W.plate(u0, u1, zm - 0.03, zm + 0.03, dp + 0.03, "sash")
        W.plate(u0, u0 + 0.05, za, zb, dp + 0.03, "sash")
        W.plate(u1 - 0.05, u1, za, zb, dp + 0.03, "sash")
        if rnd.random() < 0.75:
            W.plate(u0 + 0.05, u1 - 0.05, zm + 0.03 if rnd.random() < 0.6 else za + 0.35, zb, dp + 0.015, "blind")
    # the hat
    o = 0.26
    cu, cd = w / 2, -w / 2
    R = [(o + w / 2, z1 - 0.02), (w * 0.30, z1 + hat * 0.36), (0.035, z1 + hat)]
    c = W.xy(cu, cd)
    rt2 = math.sqrt(2)
    b.lathe(c, [(r * rt2, z) for r, z in R], m, 4, ph=W.rot + PI / 4, cap_bot=True)
    for k in range(4):
        a = W.rot + PI / 4 + k * PI / 2
        for (r0, za_), (r1, zb_) in zip(R, R[1:]):
            seam(b, (c[0] + r0 * rt2 * math.cos(a), c[1] + r0 * rt2 * math.sin(a), za_), (c[0] + r1 * rt2 * math.cos(a), c[1] + r1 * rt2 * math.sin(a), zb_), (math.cos(a), math.sin(a), 0.5), d, 0.06, 0.03)
    b.spike(c, z1 + hat - 0.05, hat * 0.42, d, r=0.045, ball=False)


def acorn(b, c, z, h=0.95, r=0.17, mat="stone"):
    b.lathe(c, [(r * 1.25, z), (r * 1.25, z + h * 0.16), (r * 0.6, z + h * 0.22), (r * 0.55, z + h * 0.34), (r * 1.15, z + h * 0.48), (r * 1.0, z + h * 0.62), (r * 0.35, z + h * 0.86), (0, z + h)], mat, 7)


def coping(W, u0, z0, u1, z1, w, d0, d1, mat):
    """Sloping stone along a gable, from the eave (u0, z0) to the apex (u1, z1)."""
    dx, dz = u1 - u0, z1 - z0
    L = math.hypot(dx, dz)
    nx, nz = -dz / L * w, dx / L * w
    if nz < 0:
        nx, nz = -nx, -nz
    W.prism([(u0, z0), (u1, z1), (u1 + nx * 0.0, z1 + abs(nz) + abs(nx) * dz / max(abs(dx), 1e-6) * 0.0 + w), (u0 + nx, z0 + nz)], d0, d1, mat)


def gablet(b, W, u, w, z0, z1, zp, cols, back, mat="stone", rmat="cop", rows=(), side_pins=True, brick=None, niche=True, d=0.0, fin=1.0, pin=1.0):
    """A stone dormer standing in the wall's plane: front from z0 to z1, pediment up to zp, copper roof running back 'back' metres."""
    a, c = u - w / 2, u + w / 2
    V = Wall(b, W.xy(a, d), W.xy(c, d))
    for z, h, cc, kw in rows:
        V.windows(z, h, [(x - a, q) for x, q in cc], trim=False, **kw)
    out = [(0, z0), (w, z0), (w, z1), (w / 2, zp), (0, z1)]
    V.cut(z0, zp, mat, outline=out, zones=[(z1 + 0.02, brick or mat)])
    # cheeks and the string course under the pediment
    P = V.p
    b.f([P(0, z0, 0), P(0, z1, 0), P(0, z1, -back * 0.72), P(0, z0, -0.2)], mat)
    b.f([P(w, z0, 0), P(w, z0, -0.2), P(w, z1, -back * 0.72), P(w, z1, 0)], mat)
    V.rect(-0.12, w + 0.12, z1 - 0.26, z1 - 0.02, -0.25, 0.12, mat)
    h = zp - z1
    for s, u0 in ((1, -0.16), (-1, w + 0.16)):
        coping(V, u0, z1 - 0.02, w / 2, zp + 0.10, 0.20, -0.30, 0.10, mat)
        if side_pins:
            acorn(b, V.xy(0.14 if s > 0 else w - 0.14, -0.12), z1 + 0.05, pin, 0.13 * min(1.6, max(1.0, pin ** 0.6)), mat)
    if niche and h > 1.3:
        V.rect(w / 2 - 0.27, w / 2 + 0.27, z1 + h * 0.22, z1 + h * 0.62, -0.02, 0.05, mat)
    if fin:
        acorn(b, V.xy(w / 2, -0.10), zp + 0.12, fin, 0.16, mat)
    # copper roof behind the gable
    e = 0.12
    r0, r1 = P(w / 2, zp - 0.02, -0.28), P(w / 2, zp - 0.02, -back)
    for x, sg in ((-e, 1), (w + e, -1)):
        ze = z1 - e * h / (w / 2)
        p0, p1 = P(x, ze, -0.28), P(x, ze, -back)
        slope(b, *((p1, p0, r0, r1) if sg > 0 else (p0, p1, r1, r0)), mat=rmat, thick=0.08, rib=0.6, lip=False)
    b.beam(r0, r1, 0.14, rmat + "_d")
