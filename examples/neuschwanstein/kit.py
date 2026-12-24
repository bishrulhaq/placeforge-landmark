"""Masonry kit: walls with real openings (jambs, glass, colonnettes, relieving arches, sills), corbel friezes,
crenellated rings, seamed metal roofs. All sizes in metres. Everything goes into one bmesh per building (class B)."""
import math
import bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import pf_core as pf

PI = math.pi
SEAT = 0.025        # clear of the checker's 2 cm weld, too small to see
MATS = {}
ORDER = []


def srgb(r, g, b):
    return tuple((c / 255.0) ** 2.2 for c in (r, g, b))


def material(key, rgb, rough=0.8, metal=0.0, glow=None, name=None):
    """name: the material's own name, where the page keys on it ("stone" draws ashlar, "glass" a curtain wall)."""
    if key in MATS:
        return
    m = pf.simple_mat(name or "nsw_" + key, srgb(*rgb), rough, metal)
    if glow:
        pf.viewer_emission(m, glow[0], glow[1])
    MATS[key] = len(ORDER)
    ORDER.append(m)


class B:
    """One building: a bmesh plus finishing."""

    def __init__(self, name):
        self.name, self.bm = name, bmesh.new()

    def done(self, smooth=False):
        bmesh.ops.recalc_face_normals(self.bm, faces=[f for f in self.bm.faces if f.tag])
        return pf.mesh_obj(self.name, self.bm, ORDER, smooth=smooth)

    def f(self, pts, mat):
        try:
            q = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
            q.material_index = MATS[mat]
            return q
        except ValueError:
            return None

    # ---- free solids
    def poly_prism(self, pts, z0, z1, mat, top=None, cap=True, bottom=False):
        """Footprint extruded; pts any winding."""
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

    def box(self, c, size, rot, mat):
        """c = centre of the base; size (along, across, up); rot in radians."""
        ca, sa = math.cos(rot), math.sin(rot)
        w, d, h = size[0] / 2, size[1] / 2, size[2]
        q = [(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca) for x, y in ((-w, -d), (w, -d), (w, d), (-w, d))]
        self.poly_prism(q, c[2], c[2] + h, mat, bottom=True)

    def lathe(self, c, prof, mat, seg=32, ph=0.0, cap_top=False, cap_bot=False, cut=None, front=None):
        """prof [(r, z) ...] bottom to top; mat one key or one per band.
        cut = (q, radius(z)): leave open whatever lies inside a second round body standing at q (its corbelled turret)."""
        if cut:
            q, rq = cut
            d = math.hypot(q[0] - c[0], q[1] - c[1])
            a0 = math.atan2(q[1] - c[1], q[0] - c[0])
            R = []
            for r, z in prof:
                r2 = rq(z)
                k = (r * r + d * d - r2 * r2) / (2 * r * d)
                h = math.acos(max(-1.0, min(1.0, k)))
                R.append([self.bm.verts.new((c[0] + r * math.cos(a0 + h + (2 * PI - 2 * h) * i / seg), c[1] + r * math.sin(a0 + h + (2 * PI - 2 * h) * i / seg), z)) for i in range(seg + 1)])
            for j, (a, b) in enumerate(zip(R, R[1:])):
                for i in range(seg):
                    self.bm.faces.new((a[i], a[i + 1], b[i + 1], b[i])).material_index = MATS[mat if isinstance(mat, str) else mat[j]]
            return
        R = []
        for r, z in prof:
            if r < 1e-3:
                R.append([self.bm.verts.new((c[0], c[1], z))])
            else:
                R.append([self.bm.verts.new((c[0] + r * math.cos(ph + 2 * PI * i / seg), c[1] + r * math.sin(ph + 2 * PI * i / seg), z)) for i in range(seg)])
        for k, (a, b) in enumerate(zip(R, R[1:])):
            mi = MATS[mat if isinstance(mat, str) else mat[k]]
            for i in range(seg):
                j = (i + 1) % seg
                vs = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
                u = []
                for v in vs:
                    if v not in u:
                        u.append(v)
                if len(u) > 2:
                    self.bm.faces.new(u).material_index = mi
        if front:                                       # front = (a point on the wall, its outward normal)
            (ox, oy), (nx, ny) = front
            flat = []
            for v in (v for ring in R for v in ring):
                d = (v.co.x - ox) * nx + (v.co.y - oy) * ny
                if d < 0.02:
                    v.co.x += (0.02 - d) * nx
                    v.co.y += (0.02 - d) * ny
                    flat.append(v)
            flat = set(flat)
            bmesh.ops.delete(self.bm, geom=[f for f in {f for v in flat for f in v.link_faces} if all(v in flat for v in f.verts)], context="FACES_ONLY")
        if cap_top and len(R[-1]) > 2:
            self.bm.faces.new(R[-1]).material_index = MATS[mat if isinstance(mat, str) else mat[-1]]
        if cap_bot and len(R[0]) > 2:
            self.bm.faces.new(R[0][::-1]).material_index = MATS[mat if isinstance(mat, str) else mat[0]]

    def arc_block(self, c, a, half, r0, r1, z0, z1, mat, z0in=None, steps=1):
        """A block on a ring: angle a +- half, radius r0..r1, z0..z1; z0in: lower inner edge (a corbel wedge)."""
        zi = z0 if z0in is None else z0in
        for s in range(steps):
            aa, ab = a - half + 2 * half * s / steps, a - half + 2 * half * (s + 1) / steps
            P = lambda r, an, z: (c[0] + r * math.cos(an), c[1] + r * math.sin(an), z)
            self.f([P(r1, aa, z0), P(r1, ab, z0), P(r1, ab, z1), P(r1, aa, z1)], mat)
            self.f([P(r0, aa, z1), P(r1, aa, z1), P(r1, ab, z1), P(r0, ab, z1)], mat)
            self.f([P(r0, aa, zi), P(r0, ab, zi), P(r1, ab, z0), P(r1, aa, z0)], mat)
            if s == 0:
                self.f([P(r0, aa, zi), P(r1, aa, z0), P(r1, aa, z1), P(r0, aa, z1)], mat)
            if s == steps - 1:
                self.f([P(r1, ab, z0), P(r0, ab, zi), P(r0, ab, z1), P(r1, ab, z1)], mat)

    def corbel_ring(self, c, r0, r1, zb, zt, n, mat, frac=0.45, ph=0.0):
        """n flared corbels carrying a ring; the ring's underside is drawn at zt by the caller's lathe."""
        for k in range(n):
            a = ph + 2 * PI * (k + 0.5) / n
            zm = zb + (zt - zb) * 0.55
            self.arc_block(c, a, PI / n * frac, r0 - 0.05, r1, zm, zt + 0.02, mat, z0in=zb)

    def merlons(self, c, r0, r1, z0, z1, n, mat, frac=0.58, ph=0.0):
        for k in range(n):
            self.arc_block(c, ph + 2 * PI * (k + 0.5) / n, PI / n * frac, r0, r1, z0, z1, mat)

    def ring_window(self, c, r, a, z, w, h, seg=32, arch=True, frame="lime_l", pane="glass", wide=0.16):
        """A small window on a round tower: a frame plate and a pane, both standing just proud of the curve."""
        t = (-math.sin(a), math.cos(a))
        n = (math.cos(a), math.sin(a))
        o = (c[0] + n[0] * r - t[0] * w, c[1] + n[1] * r - t[1] * w)
        W = Wall(self, o, (o[0] + t[0] * 2 * w, o[1] + t[1] * 2 * w))
        W.prism(arch_poly(w, z - wide, w + 2 * wide, h + 2 * wide, arch), -0.25, 0.07, frame)
        W.prism(arch_poly(w, z, w, h, arch), 0.0, 0.10, pane)

    def finial(self, c, z, h, mat="bronze", r=0.16, vane=False):
        """Turned finial: stacked balls, a rod, optionally a weather vane."""
        p = [(r * 1.6, z - 0.15), (r * 1.7, z), (r * 0.7, z + 0.10 * h), (r * 1.5, z + 0.20 * h), (r * 0.6, z + 0.28 * h), (r * 1.9, z + 0.40 * h),
             (r * 0.5, z + 0.50 * h), (r * 1.0, z + 0.57 * h), (r * 0.35, z + 0.64 * h), (r * 0.30, z + h), (0, z + h + 0.05)]
        self.lathe(c, p, mat, 10)
        if vane:
            self.box((c[0], c[1], z + 0.80 * h), (1.5, 0.07, 0.09), 0.5, mat)
            self.box((c[0], c[1], z + 0.80 * h), (1.1, 0.07, 0.09), 0.5 + PI / 2, mat)
            self.box((c[0] + 0.55 * math.cos(0.5), c[1] + 0.55 * math.sin(0.5), z + 0.82 * h), (0.8, 0.06, 0.55), 0.5, mat)

    def cone_roof(self, c, r, z0, z1, mat="slate", seg=16, ribs=True, bell=0.0):
        prof = [(r, z0 - 0.12), (r, z0)]
        if bell:
            prof += [(r * (1 - bell), z0 + (z1 - z0) * 0.18), (r * 0.16, z0 + (z1 - z0) * 0.86)]
        prof += [(0.08, z1)]
        self.lathe(c, prof, mat, seg, cap_bot=True)
        if ribs:
            for k in range(seg):
                a = 2 * PI * k / seg
                p0 = (c[0] + (r + .02) * math.cos(a), c[1] + (r + .02) * math.sin(a), z0)
                p1 = (c[0] + 0.1 * math.cos(a), c[1] + 0.1 * math.sin(a), z1)
                if not bell:
                    pf.beam(self.bm, p0, p1, 0.07, mat=MATS[mat + "_d"])


def arch_poly(u, z0, w, h, arch=True, n=6, pointed=False):
    """An opening's outline (counter-clockwise): a rectangle with a round (or pointed) head. h is the total height."""
    a, b = u - w / 2, u + w / 2
    if not arch:
        return [(a, z0), (b, z0), (b, z0 + h), (a, z0 + h)]
    if pointed:
        zs = z0 + h - w * 0.87
        pts = [(a, z0), (b, z0), (b, zs)]
        for i in range(1, n):
            t = i / n * PI / 3
            pts.append((a + w * math.cos(t), zs + w * math.sin(t)))
        pts.append((u, z0 + h))
        for i in range(n - 1, 0, -1):
            t = i / n * PI / 3
            pts.append((b - w * math.cos(t), zs + w * math.sin(t)))
        return pts + [(a, zs)]
    r = w / 2
    zs = z0 + h - r
    return [(a, z0), (b, z0)] + [(u + r * math.cos(PI * i / n), zs + r * math.sin(PI * i / n)) for i in range(n + 1)]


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


class Wall:
    """A wall plane from a to b (seen from outside, a is on the left, b on the right). u runs a to b, d outward."""

    seat = -0.05           # back face of string courses and corbel tables; SEAT lays them on the wall instead of into it
    frames = None          # a material key: glazed openings get a mullion and a transom (six triangles each)

    def __init__(self, b, a, c):
        self.b = b
        self.a = a
        self.L = math.hypot(c[0] - a[0], c[1] - a[1])
        self.t = ((c[0] - a[0]) / self.L, (c[1] - a[1]) / self.L)
        self.n = (self.t[1], -self.t[0])
        self.open = []
        self.rot = math.atan2(self.t[1], self.t[0])

    def p(self, u, z, d=0.0):
        return (self.a[0] + self.t[0] * u + self.n[0] * d, self.a[1] + self.t[1] * u + self.n[1] * d, z)

    # ---- solids in the wall's plane
    def prism(self, poly, d0, d1, mat, side=None):
        """A polygon in (u, z), counter-clockwise, standing from depth d0 to d1 (outward)."""
        A = sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))
        if A < 0:
            poly = poly[::-1]
        n = len(poly)
        for t in tessellate_polygon([[Vector((*q, 0)) for q in poly]]):
            (x0, y0), (x1, y1), (x2, y2) = (poly[k] for k in t)
            if (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) < 0:
                t = t[::-1]
            if abs((x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)) < 3e-4:       # a sliver along a straight run of points
                continue
            self.b.f([self.p(*poly[k], d1) for k in t], mat)
        for i in range(n):
            q, r = poly[i], poly[(i + 1) % n]
            if abs(q[0] - r[0]) + abs(q[1] - r[1]) > 1e-5:
                self.b.f([self.p(*q, d0), self.p(*r, d0), self.p(*r, d1), self.p(*q, d1)], side or mat)

    def rect(self, u0, u1, z0, z1, d0, d1, mat):
        self.prism([(u0, z0), (u1, z0), (u1, z1), (u0, z1)], d0, d1, mat)

    def band(self, z0, z1, d, mat, u0=None, u1=None):
        # a string course lies on its wall: keyed into it, the wall's own faces would run through the thin stone
        self.rect(-d if u0 is None else u0, self.L + d if u1 is None else u1, z0, z1, self.seat, d, mat)

    def archivolt(self, u, zs, r0, r1, d, mat, n=8):
        """A half ring over a window: inner radius r0, outer r1, springing at zs."""
        P = [(u + r1 * math.cos(PI * i / n), zs + r1 * math.sin(PI * i / n)) for i in range(n + 1)]
        P += [(u + r0 * math.cos(PI * i / n), zs + r0 * math.sin(PI * i / n)) for i in range(n, -1, -1)]
        self.prism(P, -0.05, d, mat)

    def col(self, u, z0, z1, d, r, mat, seg=7):
        x, y, _ = self.p(u, 0, d)
        self.b.lathe((x, y), [(r * 1.5, z0), (r * 1.5, z0 + 0.1), (r, z0 + 0.14), (r, z1 - 0.3), (r * 1.7, z1 - 0.06), (r * 1.7, z1)], mat, seg, cap_top=True)

    def frieze(self, z1, h, d, mat, pitch=0.8, u0=0.0, u1=None):
        """Round-arched corbel table hanging under a band: a strip with small arches cut from its lower edge."""
        u1 = self.L if u1 is None else u1
        n = max(1, int(round((u1 - u0) / pitch)))
        w = (u1 - u0) / n
        r = w * 0.34
        zb = z1 - h
        zs = zb + h * 0.18
        for part in range(0, n, 12):                    # short runs: long outlines tessellate badly
            m = min(12, n - part)
            a = u0 + part * w
            P = [(a + m * w, z1), (a, z1), (a, zb)]
            for k in range(m):
                c = a + (k + 0.5) * w
                P += [(c - r, zb), (c - r, zs)] + [(c + r * math.cos(PI - PI * i / 4), zs + r * math.sin(PI * i / 4)) for i in range(1, 4)] + [(c + r, zs), (c + r, zb)]
            P.append((a + m * w, zb))
            self.prism(P, self.seat, d, mat)

    def merlons(self, z0, z1, w, gap, d0, d1, mat, u0=0.0, u1=None):
        u1 = self.L if u1 is None else u1
        n = max(1, int(round((u1 - u0 + gap) / (w + gap))))
        s = (u1 - u0 + gap) / n
        for k in range(n):
            self.rect(u0 + k * s, u0 + k * s + s - gap, z0, z1, d0, d1, mat)

    # ---- openings
    def hole(self, poly, depth=0.38, pane="glass", jamb="lime_l"):
        self.open.append((poly, depth, pane, jamb))

    def lights(self, u, z0, n=2, w=0.62, h=2.2, gap=0.24, relief=True, trim="lime_l", pane="glass", sill=True, cols=True, arch=True, rz=None):
        """n round-headed lights with colonnettes between them, a sill, and a relieving arch over the group."""
        s = w + gap
        for k in range(n):
            self.hole(arch_poly(u + (k - (n - 1) / 2) * s, z0, w, h, arch), pane=pane, jamb=trim)
        W = n * s + 0.10
        if cols and n > 1:
            for k in range(n - 1):
                self.col(u + (k - (n - 2) / 2) * s, z0, z0 + h - w / 2 + 0.05, 0.05, 0.085, trim)
        if sill:
            self.rect(u - W / 2 - 0.12, u + W / 2 + 0.12, z0 - 0.17, z0 - 0.01, -0.05, 0.16, trim)
        for k in range(n):                              # each light's own little archivolt
            if arch:
                self.archivolt(u + (k - (n - 1) / 2) * s, z0 + h - w / 2, w / 2 + 0.01, w / 2 + gap / 2, 0.07, trim, 6)
        if relief:
            r = W / 2 + 0.1
            zs = z0 + h - w / 2 if rz is None else rz
            self.archivolt(u, zs, r, r + 0.24, 0.10, trim, 10)

    def slot(self, u, z0, w=0.5, h=1.5, arch=True, trim="lime_l", pane="glass"):
        self.hole(arch_poly(u, z0, w, h, arch), pane=pane, jamb=trim)
        self.rect(u - w / 2 - 0.12, u + w / 2 + 0.12, z0 - 0.14, z0 - 0.01, -0.05, 0.12, trim)

    def blind(self, u, z0, w, h, trim="lime_l", mat="lime_d"):
        self.hole(arch_poly(u, z0, w, h), 0.18, mat, trim)
        self.archivolt(u, z0 + h - w / 2, w / 2 + 0.02, w / 2 + 0.26, 0.09, trim)

    def cut(self, z0, z1, mat, outline=None, low=None):
        """Draw the wall itself, z0 to z1 (or an outline polygon), with every opening cut out, its jambs and its glass."""
        out = outline or [(0, z0), (self.L, z0), (self.L, z1), (0, z1)]
        lo, hi = min(p[1] for p in out), max(p[1] for p in out)
        spans = sorted((min(p[1] for p in o[0]), max(p[1] for p in o[0])) for o in self.open)
        cuts = [lo]
        top = None
        for a, b in spans:                              # storeys: a cut wherever no opening is crossed
            if top is not None and a > top + 0.1:
                cuts.append((a + top) / 2)
            top = b if top is None else max(top, b)
        cuts.append(hi)
        if low is not None and lo < low[0] < hi and not any(a < low[0] < c for a, c in spans):
            cuts = sorted(set(cuts + [low[0]]))         # a clean joint where the masonry changes
        for za, zb in zip(cuts, cuts[1:]):
            q = clip(clip(out, za, True), zb, False)
            hs = [o for o in self.open if za - 1e-6 <= min(p[1] for p in o[0]) and max(p[1] for p in o[0]) <= zb + 1e-6]
            hs.sort(key=lambda o: o[0][0][0])
            # split along u as well, so that no strip carries more than a few holes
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
                for t in tessellate_polygon(loops):
                    A, C, D = (flat[k] for k in t)
                    k = (C.x - A.x) * (D.y - A.y) - (D.x - A.x) * (C.y - A.y)
                    if abs(k) < 1e-9:
                        continue
                    area += abs(k) / 2
                    if k < 0:
                        C, D = D, C
                    m = mat if low is None or (za + zb) / 2 > low[0] else low[1]
                    self.b.f([self.p(v.x, v.y) for v in (A, C, D)], m)
                ar = lambda P: abs(sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P)))) / 2
                want = ar(s) - sum(ar(o[0]) for o in g)
                if abs(area - want) > 0.02 * max(want, 1):
                    pf.log("KIT WARNING wall %s z %.1f..%.1f u %.1f..%.1f: area %.2f, wanted %.2f" % (self.b.name, za, zb, ua, ub, area, want))
        for poly, dp, pane, jamb in self.open:
            n = len(poly)
            for i in range(n):
                a, b = poly[i], poly[(i + 1) % n]
                self.b.f([self.p(*a, 0), self.p(*a, -dp), self.p(*b, -dp), self.p(*b, 0)], jamb)
            if pane is None:                             # open to the wall behind
                continue
            if Wall.frames and pane in ("glass", "glasslit"):
                u0, u1 = min(p[0] for p in poly), max(p[0] for p in poly)
                z0, z1 = min(p[1] for p in poly), max(p[1] for p in poly)
                if .5 <= u1 - u0 <= 1.7 and z1 - z0 >= 1.2:
                    m, zt, d = (u0 + u1) / 2, z1 - (u1 - u0) / 2, -dp + .03
                    for a0, a1, b0, b1 in ((m - .03, m + .03, z0, z1 - .02), (u0, m - .03, zt, zt + .07), (m + .03, u1, zt, zt + .07)):
                        self.b.f([self.p(a0, b0, d), self.p(a1, b0, d), self.p(a1, b1, d), self.p(a0, b1, d)], Wall.frames)
            for t in tessellate_polygon([[Vector((*p, 0)) for p in poly]]):
                A, C, D = (poly[k] for k in t)
                if (C[0] - A[0]) * (D[1] - A[1]) - (D[0] - A[0]) * (C[1] - A[1]) < 0:
                    C, D = D, C
                self.b.f([self.p(*v, -dp) for v in (A, C, D)], pane)


def slope(b, e0, e1, r1, r0, mat="slate", thick=0.22, rib=0.8):
    """One roof slope: eave e0-e1, ridge r0-r1 (3D points, e0 below r0), a slab with standing seams."""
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
    b.f([tuple(p - dn) for p in top[::-1]], mat)
    for i in range(len(top)):
        p, q = top[i], top[(i + 1) % len(top)]
        b.f([tuple(p - dn), tuple(q - dn), tuple(q), tuple(p)], mat)
    if rib:
        m = max(1, int((E1 - E0).length / rib))
        for k in range(1, m):
            t = k / m
            lo, hi = E0.lerp(E1, t), R0.lerp(R1, t)
            if (hi - lo).length < 0.5:
                continue
            pf.beam(b.bm, lo + n * 0.02, hi + n * 0.02, 0.07, mat=MATS[mat + "_d"])


def slope_poly(b, pts, mat="slate", thick=0.22, ribs=()):
    """A roof slope of any outline (3D points in one plane), a slab; ribs: seam lines [(low, high), ...] the caller has clipped."""
    P = [Vector(p) for p in pts]
    n = sum((P[i - 1].cross(P[i]) for i in range(len(P))), Vector()).normalized()
    if n.z < 0:
        n, P = -n, P[::-1]
    tris = tessellate_polygon([[Vector((p.x, p.y, 0)) for p in P]])
    for t in tris:
        a, c, d = (P[k] for k in t)
        if (c - a).cross(d - a).dot(n) < 0:
            c, d = d, c
        b.f([tuple(a), tuple(c), tuple(d)], mat)
        b.f([tuple(q - n * thick) for q in (a, d, c)], mat)
    for i in range(len(P)):
        p, q = P[i - 1], P[i]
        b.f([tuple(p - n * thick), tuple(q - n * thick), tuple(q), tuple(p)], mat)
    for lo, hi in ribs:
        if (Vector(hi) - Vector(lo)).length > 0.4:
            pf.beam(b.bm, Vector(lo) + n * 0.02, Vector(hi) + n * 0.02, 0.07, mat=MATS[mat + "_d"])


def frame(o, deg):
    """(s, t) to world: s along the axis, t to its right (south for an axis running east)."""
    a = math.radians(deg)
    ax, nx = (math.cos(a), math.sin(a)), (math.sin(a), -math.cos(a))
    return lambda s, t: (o[0] + ax[0] * s + nx[0] * t, o[1] + ax[1] * s + nx[1] * t)
