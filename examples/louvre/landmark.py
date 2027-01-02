"""The Louvre: I. M. Pei's glass pyramid (1989) in the Cour Napoleon, the three small pyramids, the pools, the palace
wings and pavilions, the Cour Carree and the Arc de Triomphe du Carrousel.

Everything is drawn in the palace's own frame: u runs along the palace towards the Cour Carree (east-south-east), v runs
across it towards the Rue de Rivoli (north), in metres from the centre of the pyramid. Plan positions come from the
mapped outline; storey heights and ornament are estimates from photos (see RESEARCH.md).
"""
import importlib.util, json, math, os, random, sys
import bmesh, bpy
from mathutils import Vector as V
import pf_core as pf
import pf_city

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import prism, loft, mat

A = math.radians(-20.7)
CA, SA = math.cos(A), math.sin(A)
C = (-2.4, -0.2)                       # centre of the pyramid, metres from the map pin
ARCH = (-234.7, -8.3)                  # the Carrousel arch, in u, v
KEEP_OUT = []


def W(u, v):
    return (C[0] + u * CA - v * SA, C[1] + u * SA + v * CA)


def UV(x, y):
    x, y = x - C[0], y - C[1]
    return (x * CA + y * SA, -x * SA + y * CA)


def bearing(du, dv):
    """Compass bearing of a direction given in u, v."""
    x, y = du * CA - dv * SA, du * SA + dv * CA
    return math.degrees(math.atan2(x, y)) % 360.0


def in_court(u, v, m=0.0):
    return -100 - m < u < 127 + m and abs(v) < 63 + m


def in_palace(u, v):
    return (-92 < u < 134 and 63 < abs(v) < 150) or (124 < u < 300 and -95 < v < 95) or \
        (-380 < u <= -90 and -156 < v < -108) or (-354 < u <= -86 and 118 < v < 175)


# ------------------------------------------------------------------------------------- what the map has that we rebuild
def _drop_mapped():
    if getattr(pf_city, "_louvre", False):
        return
    pf_city._louvre = True
    init = pf_city.Map.__init__

    def __init__(self, path):
        load = pf_city.json.load

        def filtered(f):                              # foot ways in the courts go before the engine numbers its roads
            d = load(f)
            if "roads" in d:
                d["roads"] = [r for r in d["roads"] if r["k"] in pf_city.FOOT or not any(in_roundabout(*UV(*q)) for q in r["p"])]
                d["roads"] = [r for r in d["roads"] if not (r["k"] in pf_city.FOOT and any(in_court(*UV(*q)) or in_palace(*UV(*q)) for q in r["p"]))]
            return d
        pf_city.json.load = filtered
        try:
            init(self, path)
        finally:
            pf_city.json.load = load
        uvc = lambda p: UV(sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))

        def gone(b):
            u, v = uvc(b["p"])
            return b.get("name") in ("Palais du Louvre", "Carrousel du Louvre") or in_court(u, v, 2) or in_palace(u, v) or \
                math.hypot(u - ARCH[0], v - ARCH[1]) < 16
        n = len(self.buildings)
        self.buildings = [b for b in self.buildings if not gone(b)]
        inside = lambda x, y: in_court(*UV(x, y)) or in_palace(*UV(x, y))
        self.trees = [t for t in self.trees if not inside(t[0], t[1]) and math.dist(UV(t[0], t[1]), ARCH) > 42]
        self.points = [p for p in self.points if not inside(p["x"], p["y"])]
        have = list(self.trees)
        for u in range(-338, -188, 9):                  # rows of limes either side of the Carrousel garden
            for v in (-92, -83, -74, 68, 78, 88):
                p = W(u, v)
                if math.hypot(u - ARCH[0], v - ARCH[1]) > 46 and all(math.dist(p, (t[0], t[1])) > 6 for t in have):
                    self.trees.append(p)
        self.areas = [a for a in self.areas if not (a["k"] == "parking" and -400 < UV(*a["p"][0])[0] < -150 and abs(UV(*a["p"][0])[1]) < 160)]
        self.areas = [a for a in self.areas if not inside(sum(q[0] for q in a["p"]) / len(a["p"]), sum(q[1] for q in a["p"]) / len(a["p"]))]
        keep = [i for i, p in enumerate(self.water) if not inside(sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))]
        self.water, self.water_tags = [self.water[i] for i in keep], [self.water_tags[i] for i in keep]
        self.keep_rects = list(self.keep_rects)
        pf.log("louvre: %d mapped footprints left to landmark.py" % (n - len(self.buildings)))
    pf_city.Map.__init__ = __init__
    kept = pf_city.Map.kept_out

    def kept_out(self, x, y, m=0.0):
        u, v = UV(x, y)
        return in_court(u, v, m) or in_palace(u, v) or kept(self, x, y, m)
    pf_city.Map.kept_out = kept_out


_spec = importlib.util.spec_from_file_location("paris_town", os.path.join(HERE, "town.py"))
town = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(town)
town.install()                                     # the streets as Haussmann Paris
_drop_mapped()


# ------------------------------------------------------------------------------------------------------------- helpers
def face(bm, pts, m):
    try:
        f = bm.faces.new([bm.verts.new(p) for p in pts])
    except ValueError:
        return None
    f.material_index = m
    return f


def box(bm, u0, u1, v0, v1, z0, z1, m, bottom=False):
    r = lambda z: [V((u0, v0, z)), V((u1, v0, z)), V((u1, v1, z)), V((u0, v1, z))]
    lo, hi = r(z0), r(z1)
    for i in range(4):
        j = (i + 1) % 4
        face(bm, [lo[i], lo[j], hi[j], hi[i]], m)
    face(bm, hi, m)
    if bottom:
        face(bm, lo[::-1], m)


class Wall:
    """A wall from a to b (the outside is on the right of a -> b turned clockwise: walk a building anticlockwise)."""

    def __init__(self, bm, a, b):
        self.bm = bm
        self.a = V((a[0], a[1], 0))
        d = V((b[0] - a[0], b[1] - a[1], 0))
        self.L = d.length
        self.t = d.normalized()
        self.n = V((self.t.y, -self.t.x, 0))

    def P(self, s, d, z):
        return self.a + self.t * s + self.n * d + V((0, 0, z))

    def quad(self, s0, s1, z0, z1, d, m):
        face(self.bm, [self.P(s0, d, z0), self.P(s1, d, z0), self.P(s1, d, z1), self.P(s0, d, z1)], m)

    def block(self, s0, s1, z0, z1, d0, d1, m):
        """A box standing proud of the wall, from depth d0 (inside) to d1 (front)."""
        self.quad(s0, s1, z0, z1, d1, m)
        P = self.P
        face(self.bm, [P(s0, d1, z1), P(s1, d1, z1), P(s1, d0, z1), P(s0, d0, z1)], m)
        face(self.bm, [P(s0, d0, z0), P(s1, d0, z0), P(s1, d1, z0), P(s0, d1, z0)], m)
        face(self.bm, [P(s0, d0, z0), P(s0, d1, z0), P(s0, d1, z1), P(s0, d0, z1)], m)
        face(self.bm, [P(s1, d1, z0), P(s1, d0, z0), P(s1, d0, z1), P(s1, d1, z1)], m)

    def column(self, s, z0, z1, d, r, m, mc, n=6):
        prism(self.bm, self.P(s, d, z0), self.P(s, d, z1), r, r * 0.86, n=n, mat=m, smooth=True)
        self.block(s - r * 1.35, s + r * 1.35, z1, z1 + 0.65, d - r * 1.3, d + r * 1.35, mc)
        self.block(s - r * 1.25, s + r * 1.25, z0 - 0.45, z0, d - r * 1.2, d + r * 1.25, mc)

    def arch(self, s0, s1, z0, z1, sc, hw, spring, d, depth, m, mg, n=7):
        """The wall face s0..s1, z0..z1 at depth d with a round-headed opening (centre sc, half width hw, springing
        `spring`), its reveal, and the dark glass `depth` back."""
        P, bm = self.P, self.bm
        self.quad(s0, sc - hw, z0, z1, d, m)
        self.quad(sc + hw, s1, z0, z1, d, m)
        arc = [(sc + hw * math.cos(math.pi * i / n), spring + hw * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for (sa, za), (sb, zb) in zip(arc, arc[1:]):
            face(bm, [P(sb, d, zb), P(sa, d, za), P(sa, d, z1), P(sb, d, z1)], m)
        edge = [(sc - hw, z0)] + [(sc + hw, z0)] + arc
        k = d - depth
        for (sa, za), (sb, zb) in zip(edge, edge[1:] + edge[:1]):
            face(bm, [P(sa, d, za), P(sb, d, zb), P(sb, k, zb), P(sa, k, za)], m)
        if mg is not None:
            face(bm, [P(s, k, z) for s, z in edge], lit(mg))
            if mg == WIN:
                self.bars(sc, 2 * hw, z0, spring, k, 2)
                self.quad(sc - hw - 0.05, sc + hw + 0.05, spring - 0.05, spring + 0.05, k + 0.07, FRAME)
                for a in (45, 135):
                    c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
                    face(bm, [P(sc + dx, k + 0.06, spring + dz) for dx, dz in
                              ((q * 0.05, -c * 0.05), ((hw + 0.06) * c + q * 0.05, (hw + 0.06) * q - c * 0.05),
                               ((hw + 0.06) * c - q * 0.05, (hw + 0.06) * q + c * 0.05), (-q * 0.05, c * 0.05))], FRAME)

    def window(self, s0, s1, z0, z1, sc, w, wz0, wz1, d, depth, m, mg, mt=None):
        """The wall face with a square window, its reveal, the glass and (mt) a stone frame cross."""
        P, bm = self.P, self.bm
        a, b = sc - w / 2, sc + w / 2
        self.quad(s0, a, z0, z1, d, m)
        self.quad(b, s1, z0, z1, d, m)
        self.quad(a, b, z0, wz0, d, m)
        self.quad(a, b, wz1, z1, d, m)
        k = d - depth
        ring = [(a, wz0), (b, wz0), (b, wz1), (a, wz1)]
        for (sa, za), (sb, zb) in zip(ring, ring[1:] + ring[:1]):
            face(bm, [P(sa, d, za), P(sb, d, zb), P(sb, k, zb), P(sa, k, za)], m)
        self.quad(a, b, wz0, wz1, k, lit(mg))
        if mg == WIN:
            self.bars(sc, w, wz0, wz1, k, 3 if mt is not None else 1)

    def bars(self, sc, w, z0, z1, k, cross=2):
        """White glazing bars just in front of the glass, their ends let into the stone."""
        self.quad(sc - 0.055, sc + 0.055, z0 - 0.05, z1 + 0.05, k + 0.05, FRAME)
        for i in range(1, cross + 1):
            z = z0 + (z1 - z0) * i / (cross + 1)
            self.quad(sc - w / 2 - 0.05, sc + w / 2 + 0.05, z - 0.045, z + 0.045, k + 0.06, FRAME)

    def archivolt(self, sc, hw, spring, d, n=10, wide=0.34, proud=0.18, m=None):
        """The raised stone band round an arch, its keystone and the two imposts."""
        P = self.P
        m = TRIM if m is None else m
        pts = [[(sc + r * math.cos(math.pi * i / n), spring + r * math.sin(math.pi * i / n)) for i in range(n + 1)] for r in (hw, hw + wide)]
        for i in range(n):
            (a, b), (c, e) = (pts[0][i], pts[0][i + 1]), (pts[1][i], pts[1][i + 1])
            face(self.bm, [P(c[0], d + proud, c[1]), P(e[0], d + proud, e[1]), P(b[0], d + proud, b[1]), P(a[0], d + proud, a[1])], m)
            face(self.bm, [P(c[0], d - 0.02, c[1]), P(e[0], d - 0.02, e[1]), P(e[0], d + proud, e[1]), P(c[0], d + proud, c[1])], m)
        self.block(sc - 0.22, sc + 0.22, spring + hw - 0.15, spring + hw + wide + 0.25, d - 0.05, d + proud + 0.14, m)
        for x in (sc - hw - wide / 2, sc + hw + wide / 2):
            self.block(x - wide * 0.7, x + wide * 0.7, spring - 0.3, spring, d - 0.05, d + proud + 0.06, m)


# materials, by index
STONE, TRIM, WIN, SLATE, LEAD, FIGURE, SHADE, UNLIT, FRAME, GALLERY, IRON = range(11)
_lit = random.Random(5)


def lit(m):
    return UNLIT if m == WIN and _lit.random() < 0.55 else m


def statue(w, s, d, z, h=2.5, rnd=None):
    """A small standing figure at its true size: a robed body and a head, no face."""
    bm = w.bm
    w.block(s - 0.45, s + 0.45, z, z + 0.35, d - 0.4, d + 0.4, TRIM)
    prism(bm, w.P(s, d, z + 0.35), w.P(s, d, z + 0.35 + h * 0.74), 0.38, 0.24, n=6, mat=FIGURE, cap=True)
    prism(bm, w.P(s, d, z + 0.35 + h * 0.74), w.P(s, d, z + 0.35 + h), 0.2, 0.13, n=6, mat=FIGURE, cap=True)


def pediment(w, s, z, hw, h, d, segmental=False):
    P, bm = w.P, w.bm
    if segmental:
        top = [(s + hw * math.cos(math.pi * i / 6), z + h * math.sin(math.pi * i / 6)) for i in range(7)]
    else:
        top = [(s + hw, z), (s, z + h), (s - hw, z)]
    face(bm, [P(a, d, b) for a, b in top], TRIM)
    for (a, za), (b, zb) in zip(top, top[1:]):
        face(bm, [P(a, d, za), P(a, d - 0.35, za), P(b, d - 0.35, zb), P(b, d, zb)], TRIM)


def column(w, s, d, z0, z1, r, n=8):
    """A column with its base and a flaring leaf capital."""
    P = w.P
    w.block(s - r * 1.35, s + r * 1.35, z0, z0 + 0.3, d - r * 1.3, d + r * 1.3, TRIM)
    prism(w.bm, P(s, d, z0 + 0.28), P(s, d, z1 - 0.65), r, r * 0.86, n=n, mat=TRIM, smooth=True)
    prism(w.bm, P(s, d, z1 - 0.68), P(s, d, z1 - 0.18), r * 0.9, r * 1.4, n=n, mat=FIGURE)
    w.block(s - r * 1.5, s + r * 1.5, z1 - 0.2, z1, d - r * 1.3, d + r * 1.5, TRIM)


def pilaster(w, s, z0, z1, half=0.2, proud=0.24):
    w.block(s - half * 1.35, s + half * 1.35, z0, z0 + 0.35, -0.05, proud + 0.08, TRIM)
    w.block(s - half, s + half, z0 + 0.33, z1 - 0.48, -0.05, proud, TRIM)
    w.block(s - half * 1.3, s + half * 1.3, z1 - 0.5, z1 - 0.12, -0.05, proud + 0.06, FIGURE)
    w.block(s - half * 1.5, s + half * 1.5, z1 - 0.14, z1, -0.05, proud + 0.12, TRIM)


def cornice(w, z, h, out, d0=0.0, dent=True):
    """A cornice in two steps with a row of dentils under it."""
    w.block(0, w.L, z - h, z - h * 0.45, d0 - 0.05, out * 0.6, TRIM)
    w.block(0, w.L, z - h * 0.47, z, d0 - 0.05, out, TRIM)
    if dent:
        for i in range(int(w.L / 0.7)):
            s = 0.2 + i * 0.7
            w.block(s, s + 0.28, z - h - 0.22, z - h + 0.02, d0 - 0.02, out * 0.55, TRIM)


def balustrade(w, z, d, h=1.0, step=0.5, s0=0.0, s1=None):
    s1 = w.L if s1 is None else s1
    n = max(1, int((s1 - s0) / step))
    for i in range(n + 1):
        s = min(max(s0 + i * (s1 - s0) / n, s0 + 0.08), s1 - 0.08)
        w.quad(s - 0.08, s + 0.08, z - 0.02, z + h - 0.12, d, TRIM)
    w.block(s0, s1, z + h - 0.14, z + h, d - 0.14, d + 0.14, TRIM)


def surround(w, a, b, z0, z1, proud=0.16, wide=0.26):
    """The moulded stone frame of a window."""
    w.block(a - wide, a, z0, z1, -0.05, proud, TRIM)
    w.block(b, b + wide, z0, z1, -0.05, proud, TRIM)
    w.block(a - wide, b + wide, z1 - 0.02, z1 + wide, -0.05, proud + 0.04, TRIM)
    w.block(a - wide - 0.15, b + wide + 0.15, z0 - 0.28, z0 + 0.02, -0.05, proud + 0.14, TRIM)


def urn(w, s, d, z):
    prism(w.bm, w.P(s, d, z), w.P(s, d, z + 0.55), 0.16, 0.32, n=6, mat=TRIM, cap=True)
    prism(w.bm, w.P(s, d, z + 0.53), w.P(s, d, z + 1.1), 0.34, 0.06, n=6, mat=TRIM, cap=True)


def upper_floors(w, s0, s1, ww, z_2, seg):
    """The first floor window under its pediment and the carved attic of one bay."""
    z_a, z_1 = 8.4, 15.9
    sc, bw = (s0 + s1) / 2, s1 - s0
    wa, wb = z_a + 1.6, z_a + 5.4
    w.window(s0, s1, z_a, z_1, sc, ww, wa, wb, 0.0, 0.55, STONE, WIN, TRIM)
    surround(w, sc - ww / 2, sc + ww / 2, wa, wb)
    for x in (sc - ww / 2 - 0.16, sc + ww / 2 + 0.16):                    # brackets that carry the pediment
        w.block(x - 0.12, x + 0.12, wb + 0.2, wb + 0.62, -0.05, 0.3, FIGURE)
    w.block(sc - ww / 2 - 0.5, sc + ww / 2 + 0.5, wb + 0.58, wb + 0.82, -0.05, 0.45, TRIM)
    pediment(w, sc, wb + 0.8, ww / 2 + 0.55, 0.95, 0.42, segmental=seg)
    prism(w.bm, w.P(sc, 0.4, wb + 0.95), w.P(sc, 0.48, wb + 0.95), 0.34, n=8, mat=FIGURE, cap=True)
    aw, a0, a1 = min(bw * 0.24, 1.25), z_1 + 1.35, z_2 - 1.7              # attic: a small round-headed window
    w.arch(s0, s1, z_1, z_2, sc, aw / 2, a1, 0.0, 0.4, STONE, None, n=6)
    w.quad(sc - aw / 2, sc + aw / 2, z_1, a0, 0.0, STONE)
    w.quad(sc - aw / 2, sc + aw / 2, a0, a1 + aw / 2, -0.38, lit(WIN))
    w.bars(sc, aw, a0, a1, -0.38, 2)
    w.archivolt(sc, aw / 2, a1, 0.0, n=6, wide=0.2, proud=0.14)
    w.block(sc - aw / 2 - 0.28, sc + aw / 2 + 0.28, a0 - 0.24, a0 + 0.02, -0.05, 0.28, TRIM)
    for x in (sc - aw / 2 - 0.62, sc + aw / 2 + 0.62):                    # carved figures either side
        w.block(x - 0.2, x + 0.2, a0, a1 + 0.2, -0.05, 0.1, FIGURE)
        prism(w.bm, w.P(x, 0.1, a1 + 0.35), w.P(x, 0.2, a1 + 0.35), 0.24, n=6, mat=FIGURE, cap=True)


def court_front(w, terrace):
    """The Cour Napoleon front (1850s): an open arcade with paired columns, statues on the terrace over it, framed
    windows under pediments between paired pilasters, a carved attic and a balustrade with vases."""
    n = max(1, int(round(w.L / 5.4)))
    bw = w.L / n
    z_a, z_1, z_2 = 8.4, 15.9, 21.0
    f = 3.4 if terrace else 0.0
    for i in range(n):
        s0, sc, s1 = i * bw, (i + 0.5) * bw, (i + 1) * bw
        hw = min(bw * 0.29, 1.6)
        if terrace:
            w.arch(s0, s1, -2.0, z_a, sc, hw, 4.9, f, 0.85, STONE, None, n=10)
            w.arch(s0, s1, -2.0, z_a - 1.3, sc, 0.95, 3.9, 0.0, 0.35, GALLERY, WIN, n=8)
            w.archivolt(sc, 0.95, 3.9, 0.0, n=8, wide=0.22, proud=0.1)
            face(w.bm, [w.P(s0, 0, z_a), w.P(s1, 0, z_a), w.P(s1, f, z_a), w.P(s0, f, z_a)], TRIM)
            face(w.bm, [w.P(s0, 0, z_a - 1.3), w.P(s0, f - 0.85, z_a - 1.3), w.P(s1, f - 0.85, z_a - 1.3), w.P(s1, 0, z_a - 1.3)], GALLERY)
        else:
            w.arch(s0, s1, -2.0, z_a, sc, hw, 4.9, 0.0, 0.9, STONE, WIN, n=10)
        w.archivolt(sc, hw, 4.9, f)
        for x in (sc - hw - 0.3, sc + hw + 0.3):                          # carved spandrels
            prism(w.bm, w.P(x, f - 0.04, 6.85), w.P(x, f + 0.1, 6.85), 0.3, n=6, mat=FIGURE, cap=True)
        upper_floors(w, s0, s1, min(bw * 0.38, 2.0), z_2, i % 2 == 1)
    for i in range(n + 1):
        s = min(max(i * bw, 0.62), w.L - 0.62)
        for ds in (-0.4, 0.4):
            w.block(s + ds - 0.34, s + ds + 0.34, -2.0, 1.25, f - 0.05, f + 0.62, TRIM)
            column(w, s + ds, f + 0.3, 1.23, z_a - 0.95, 0.27)
            pilaster(w, s + ds, z_a + 0.3, z_1 - 0.78)
            pilaster(w, s + ds, z_1 - 0.04, z_2 - 0.8, 0.17, 0.2)
        w.block(s - 0.82, s + 0.82, z_a - 0.97, z_a - 0.3, f - 0.1, f + 0.66, TRIM)
        w.block(s - 0.72, s + 0.72, z_a + 0.3, z_a + 1.5, f - 0.62, f + 0.2, TRIM)          # pedestal
        if terrace:
            statue(w, s, f - 0.2, z_a + 1.48, 2.7)
        urn(w, s, 0.3, z_2 + 1.0)
    cornice(w, z_a + 0.35, 0.7, f + 0.55, f - 0.5 if terrace else 0.0)
    cornice(w, z_1, 0.75, 0.6)
    cornice(w, z_2, 0.65, 0.8)
    for i in range(n):
        balustrade(w, z_a + 0.33, f + 0.1, 1.05, 0.42, i * bw + 0.7, (i + 1) * bw - 0.7)
        balustrade(w, z_2 - 0.02, 0.3, 1.05, 0.55, i * bw + 0.3, (i + 1) * bw - 0.3)
    for i in range(n + 1):
        s = min(max(i * bw, 0.35), w.L - 0.35)
        w.block(s - 0.35, s + 0.35, z_2, z_2 + 1.05, 0.05, 0.55, TRIM)


def pavilion_front(w, big):
    """A Cour Napoleon pavilion front: a great doorway arch, a tall arched window over it, and paired columns on two
    levels (the third stands on the top storey)."""
    L = w.L
    z_a, z_1, z_2 = 8.4, 15.9, 21.0
    cw = L * 0.4
    xs = [0.0, (L - cw) / 2, (L + cw) / 2, L]
    for j in range(3):
        s0, s1 = xs[j], xs[j + 1]
        sc, bw = (s0 + s1) / 2, s1 - s0
        if j == 1:
            hw = min(cw * 0.27, 2.7)
            w.arch(s0, s1, -2.0, z_a, sc, hw, 4.4, 0.0, 1.6, STONE, WIN, n=12)
            w.archivolt(sc, hw, 4.4, 0.0, n=12, wide=0.5, proud=0.3)
            hu = min(cw * 0.23, 2.3)
            w.arch(s0, s1, z_a, z_1, sc, hu, z_1 - hu - 0.9, 0.0, 0.7, STONE, WIN, n=12)
            w.archivolt(sc, hu, z_1 - hu - 0.9, 0.0, n=12, wide=0.42, proud=0.26)
            for k in (-1, 1):                                              # extra bars in the tall window
                w.quad(sc + k * hu * 0.5 - 0.05, sc + k * hu * 0.5 + 0.05, z_a - 0.05, z_1 - hu - 0.4, -0.65, FRAME)
                x = sc + k * (hw + 0.6)                                    # carved figures beside both arches
                w.block(x - 0.3, x + 0.3, 5.6, 7.2, -0.05, 0.16, FIGURE)
                x = sc + k * (hu + 0.75)
                w.block(x - 0.3, x + 0.3, 13.2, 14.9, -0.05, 0.16, FIGURE)
            w.window(s0, s1, z_1, z_2, sc, 2.4, z_1 + 1.4, z_2 - 1.4, 0.0, 0.45, STONE, WIN, TRIM)
            surround(w, sc - 1.2, sc + 1.2, z_1 + 1.4, z_2 - 1.4)
            w.block(sc - cw * 0.36, sc + cw * 0.36, z_a - 0.95, z_a - 0.4, -0.05, 0.14, SHADE)      # the name plate
        else:
            ww = min(bw * 0.3, 1.9)
            w.arch(s0, s1, -2.0, z_a, sc, min(bw * 0.22, 1.35), 4.4, 0.0, 0.9, STONE, WIN, n=10)
            w.archivolt(sc, min(bw * 0.22, 1.35), 4.4, 0.0)
            upper_floors(w, s0, s1, ww, z_2, False)
    for x in xs:
        s = min(max(x, 1.25), L - 1.25)
        w.block(s - 1.3, s + 1.3, -2.0, 1.1, -0.05, 1.55, TRIM)
        for ds in (-0.62, 0.62):
            column(w, s + ds, 0.95, 1.08, 7.75, 0.44, 10)
            w.block(s + ds - 0.5, s + ds + 0.5, z_a + 0.3, z_a + 1.35, -0.05, 1.35, TRIM)
            column(w, s + ds, 0.85, z_a + 1.33, z_1 - 0.95, 0.38, 10)
            pilaster(w, s + ds, z_1 - 0.04, z_2 - 0.8, 0.22, 0.3)
        for za, zb, d in ((7.73, z_a + 0.35, 1.55), (z_1 - 0.97, z_1 + 0.05, 1.45)):
            w.block(s - 1.25, s + 1.25, za, zb, -0.05, d, TRIM)
        statue(w, s, 0.9, z_1 + 0.03, 2.9)
    cornice(w, z_a + 0.35, 0.7, 0.55)
    cornice(w, z_1, 0.75, 0.6)
    cornice(w, z_2, 0.65, 0.85)
    balustrade(w, z_2 - 0.02, 0.4, 1.05, 0.5)


def facade(bm, a, b, lod=1, top=21.0, terrace=False, bay=5.4):
    """One palace front from a to b: a ground floor of round arches, a first floor of tall windows under pediments,
    an attic. lod 2: columns, frames and figures (the courts). terrace: the arcade stands forward as a gallery with a
    walk on top, a balustrade and the statues of famous people (the Cour Napoleon's north and south sides)."""
    w = Wall(bm, a, b)
    if w.L < 1.5:
        return
    if lod > 2:
        court_front(w, terrace)
        return
    n = max(1, int(round(w.L / bay)))
    bw = w.L / n
    z_a, z_1, z_2 = 8.4, 15.9, top
    fwd = 3.4 if terrace else 0.0
    for i in range(n):
        s0, sc, s1 = i * bw, (i + 0.5) * bw, (i + 1) * bw
        hw = min(bw * 0.31, 1.75)
        if terrace:                                                     # open gallery: you see into it
            w.arch(s0, s1, -2.0, z_a, sc, hw, 4.7, fwd, 0.7, STONE, None)
            w.quad(s0, s1, -2.0, z_a, 0.0, SHADE)
            w.quad(sc - 0.9, sc + 0.9, 0.1, 4.6, 0.04, WIN)
            face(bm, [w.P(s0, 0, z_a), w.P(s1, 0, z_a), w.P(s1, fwd, z_a), w.P(s0, fwd, z_a)], TRIM)
            face(bm, [w.P(s0, 0, z_a - 1.3), w.P(s0, fwd - 0.7, z_a - 1.3), w.P(s1, fwd - 0.7, z_a - 1.3), w.P(s1, 0, z_a - 1.3)], SHADE)
        else:
            w.arch(s0, s1, -2.0, z_a, sc, hw, 4.9, 0.0, 0.75, STONE, WIN)
        ww = min(bw * 0.38, 2.1)
        w.window(s0, s1, z_a, z_1, sc, ww, z_a + 1.5, z_a + 5.6, 0.0, 0.5, STONE, WIN, TRIM if lod > 1 else None)
        w.window(s0, s1, z_1, z_2, sc, ww * 0.85, z_1 + 1.3, z_2 - 1.4, 0.0, 0.35, STONE, WIN)
        pediment(w, sc, z_a + 5.9, ww / 2 + 0.45, 0.85, 0.34, segmental=i % 2 == 1)
        if lod > 1:
            w.block(sc - ww / 2 - 0.4, sc + ww / 2 + 0.4, z_a + 5.6, z_a + 5.9, -0.05, 0.34, TRIM)
            w.block(sc - ww / 2 - 0.25, sc + ww / 2 + 0.25, z_a + 1.2, z_a + 1.5, -0.05, 0.3, TRIM)
            w.block(sc - 0.22, sc + 0.22, 4.9 + hw - 0.25, 4.9 + hw + 0.45, fwd - 0.05, fwd + 0.28, TRIM)      # keystone
            w.block(sc - ww * 0.42, sc + ww * 0.42, z_2 - 1.15, z_2 - 0.6, -0.05, 0.18, FIGURE)                  # carved panel
    for i in range(n + 1):
        s = min(max(i * bw, 0.5), w.L - 0.5)
        if lod > 1:
            if terrace:
                w.column(s, 0.75, 7.0, fwd + 0.28, 0.36, TRIM, TRIM)
            else:
                w.block(s - 0.42, s + 0.42, -2.0, 7.4, 0.0, 0.3, TRIM)
            w.column(s, z_a + 0.75, z_1 - 1.4, 0.45, 0.36, TRIM, TRIM)
            w.block(s - 0.4, s + 0.4, z_1 - 0.05, z_2 - 0.5, -0.05, 0.22, TRIM)
        else:
            w.block(s - 0.32, s + 0.32, z_a + 0.3, z_1 - 0.7, -0.05, 0.26, TRIM)
        if terrace:
            statue(w, s, fwd - 0.35, z_a + 0.35, 2.4)
    w.block(0, w.L, z_a - 0.35, z_a + 0.35, 0.0 if not terrace else fwd - 0.5, fwd + 0.55, TRIM)
    w.block(0, w.L, z_1 - 0.75, z_1, 0.0, 0.6, TRIM)
    w.block(0, w.L, z_2 - 0.55, z_2, 0.0, 0.75, TRIM)
    w.block(0, w.L, z_2 + 0.75, z_2 + 0.95, 0.1, 0.4, TRIM)                                                   # balustrade rail
    for i in range(int(w.L / (0.9 if lod > 1 else 2.7)) + 1):
        s = min(0.2 + i * (0.9 if lod > 1 else 2.7), w.L - 0.2)
        w.quad(s - 0.12, s + 0.12, z_2, z_2 + 0.75, 0.25, TRIM)
    if terrace:
        w.block(0, w.L, z_a + 1.35, z_a + 1.55, fwd - 0.05, fwd + 0.25, TRIM)
        for i in range(int(w.L / 0.9) + 1):
            s = min(0.2 + i * 0.9, w.L - 0.2)
            w.quad(s - 0.12, s + 0.12, z_a + 0.35, z_a + 1.35, fwd + 0.1, TRIM)


def colonnade(bm, a, b):
    """The east front of the Cour Carree (Perrault): a plain ground floor, paired giant columns, a flat balustrade."""
    w = Wall(bm, a, b)
    n = max(1, int(round(w.L / 6.2)))
    bw = w.L / n
    for i in range(n):
        s0, sc, s1 = i * bw, (i + 0.5) * bw, (i + 1) * bw
        w.window(s0, s1, -2.0, 9.5, sc, 2.0, 3.0, 6.6, 0.0, 0.5, STONE, WIN)
        w.window(s0, s1, 9.5, 21.0, sc, 2.2, 11.0, 16.0, -1.6, 0.4, SHADE, WIN)
        pediment(w, sc, 6.9, 1.5, 0.7, 0.3)
    for i in range(n + 1):
        s = min(max(i * bw, 1.2), w.L - 1.2)
        for ds in (-0.75, 0.75):
            w.column(s + ds, 10.2, 18.6, 0.35, 0.55, TRIM, TRIM, n=8)
    face(bm, [w.P(0, -1.6, 9.5), w.P(w.L, -1.6, 9.5), w.P(w.L, 0, 9.5), w.P(0, 0, 9.5)], TRIM)
    w.block(0, w.L, 9.2, 9.9, -0.2, 0.9, TRIM)
    w.block(0, w.L, 19.25, 21.0, -1.7, 0.95, TRIM)
    w.block(0, w.L, 21.9, 22.1, 0.1, 0.5, TRIM)
    for i in range(int(w.L / 1.2) + 1):
        s = min(0.3 + i * 1.2, w.L - 0.3)
        w.quad(s - 0.15, s + 0.15, 21.0, 21.9, 0.3, TRIM)


def dormer(w, s, d, z, round_=False):
    w.block(s - 0.62, s + 0.62, z, z + 1.7, d - 1.2, d, TRIM)
    w.quad(s - 0.36, s + 0.36, z + 0.3, z + 1.4, d + 0.03, lit(WIN))
    w.bars(s, 0.72, z + 0.3, z + 1.4, d + 0.02, 1)
    for x in (s - 0.62, s + 0.62):
        w.block(x - 0.14, x + 0.14, z, z + 1.2, d - 0.2, d + 0.22, TRIM)
    pediment(w, s, z + 1.7, 0.85, 0.6, d + 0.05, segmental=round_)
    face(w.bm, [w.P(s - 0.75, d, z + 1.72), w.P(s, d, z + 2.3), w.P(s, d - 1.6, z + 2.3), w.P(s - 0.75, d - 1.6, z + 1.72)], LEAD)
    face(w.bm, [w.P(s, d, z + 2.3), w.P(s + 0.75, d, z + 1.72), w.P(s + 0.75, d - 1.6, z + 1.72), w.P(s, d - 1.6, z + 2.3)], LEAD)


def chimney(bm, u, v, z0, z1, au=0.6, av=1.4):
    box(bm, u - au, u + au, v - av, v + av, z0, z1, STONE)
    box(bm, u - au - 0.2, u + au + 0.2, v - av - 0.2, v + av + 0.2, z1, z1 + 0.35, TRIM)
    for k in (-0.7, 0.0, 0.7):
        box(bm, u - 0.18, u + 0.18, v + k - 0.18, v + k + 0.18, z1 + 0.35, z1 + 0.9, LEAD)


def wing(bm, quad, fronts, z=21.0, roof=5.2, dorm=True):
    """A wing on four corners (u, v), anticlockwise. fronts[i] is the edge from corner i: None for a hidden or plain
    wall, or a dict for facade() ('col': True for the colonnade). A slate mansard with dormers and chimney stacks."""
    q = [V((u, v, 0)) for u, v in quad]
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        f = fronts[i]
        if f is None:
            w = Wall(bm, a, b)
            w.quad(0, w.L, -2.0, z, 0.0, STONE)
        elif f == 0:
            pass
        elif f.get("col"):
            colonnade(bm, a, b)
        else:
            facade(bm, a, b, top=z, **f)
    face(bm, [p + V((0, 0, z - 0.05)) for p in q], LEAD)
    if roof <= 0:
        return
    cen = sum(q, V((0, 0, 0))) / 4
    e0, e1 = (q[1] - q[0]).length, (q[2] - q[1]).length
    wid = min(e0, e1)
    ins = min(2.4, wid * 0.22)

    def ring(inset, h):
        out = []
        for i in range(4):
            p, a, b = q[i], q[i - 1], q[(i + 1) % 4]
            da, db = (a - p).normalized(), (b - p).normalized()
            out.append(p + (da + db) * inset + V((0, 0, h)))
        return out
    loft(bm, [ring(0.15, z), ring(ins, z + roof * 0.8)], SLATE, cap=False)
    loft(bm, [ring(ins, z + roof * 0.8), ring(wid * 0.5 - 0.25, z + roof)], SLATE, cap=False)
    face(bm, ring(wid * 0.5 - 0.25, z + roof), LEAD)
    r = ring(wid * 0.5 - 0.25, z + roof)
    for a, b in ((r[0], r[1]), (r[1], r[2]), (r[2], r[3]), (r[3], r[0])):
        L = (b - a).length
        if L > 6:
            pf.beam(bm, a + V((0, 0, 0.55)), b + V((0, 0, 0.55)), 0.1, mat=IRON)
            for i in range(int(L / 1.1) + 1):
                p = a.lerp(b, i / (int(L / 1.1) + 1))
                pf.beam(bm, p - V((0, 0, 0.05)), p + V((0, 0, 0.85)), 0.09, mat=IRON)
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        f = fronts[i]
        if not dorm or not f or f.get("col"):
            continue
        w = Wall(bm, a, b)
        n = max(1, int(round(w.L / f.get("bay", 5.4))))
        for k in range(n):
            if w.L > 12 and 2.0 < (k + 0.5) * w.L / n < w.L - 2.0:
                dormer(w, (k + 0.5) * w.L / n, -0.45, z + 0.8, round_=k % 2 == 1)
    long = (q[1] - q[0]) if e0 >= e1 else (q[2] - q[1])
    L = long.length
    t = long.normalized()
    k = int(L / 16)
    for j in range(k):
        p = cen + t * ((j + 0.5) / k - 0.5) * L
        chimney(bm, p.x, p.y, z + roof - 1.5, z + roof + 2.6, 0.55 if abs(t.x) > 0.7 else 1.4, 1.4 if abs(t.x) > 0.7 else 0.55)


def rect4(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def pavilion(bm, cu, cv, half, depth, out, lod=2, big=True, clock=False):
    """A pavilion: a taller block whose front looks along `out` (a unit (u, v) vector), with a carved top storey, a
    pediment, and a square slate dome with a flat crown and tall chimneys."""
    o = V((out[0], out[1], 0))
    t = V((-o.y, o.x, 0))
    c = V((cu, cv, 0))
    front = lambda s, d, z=0.0: c + t * s + o * d + V((0, 0, z))
    q = [front(-half, -depth), front(-half, 0), front(half, 0), front(half, -depth)]
    # q runs anticlockwise (so walls face out): back-left, front-left, front-right, back-right
    z = 21.0
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        if (b - a).length > 1:
            if i == 1 and lod > 2:
                pavilion_front(Wall(bm, a, b), big)
            else:
                facade(bm, a, b, lod=min(lod, 2) if i == 1 else 1, top=z, bay=half * 2 / (3 if half < 13 else 5))
    # the top storey, set a little back
    up = 27.5 if big else 25.5
    r = [front(-half + 0.6, -depth + 0.6), front(half - 0.6, -depth + 0.6), front(half - 0.6, -0.6), front(-half + 0.6, -0.6)][::-1]      # anticlockwise
    for i in range(4):
        a, b = r[i], r[(i + 1) % 4]
        m = Wall(bm, a, b)
        front_side = m.n.dot(o) > 0.9
        k = 3 if m.L > 12 else 2
        for j in range(k):
            s0, s1 = j * m.L / k, (j + 1) * m.L / k
            hh = min(1.15, m.L / k * 0.24)
            m.arch(s0, s1, z, up, (s0 + s1) / 2, hh, z + 3.1, 0.0, 0.45, STONE, WIN, n=8 if lod > 2 else 6)
            if lod > 2:
                m.archivolt((s0 + s1) / 2, hh, z + 3.1, 0.0, n=8, wide=0.25, proud=0.16)
        for j in range(k + 1):
            s = min(max(j * m.L / k, 0.45), m.L - 0.45)
            if lod > 2 and front_side:
                for ds in (-0.4, 0.4):
                    x = min(max(s + ds, 0.35), m.L - 0.35)
                    column(m, x, 0.42, z + 0.05, up - 0.55, 0.28)
            elif lod > 1:
                m.column(s, z + 1.1, up - 1.2, 0.4, 0.34, TRIM, TRIM)
            if front_side or lod > 1:
                statue(m, s, 0.35, up + 0.55, 2.2)
        m.block(-0.4, m.L + 0.4, up - 0.6, up, 0.0, 0.8, TRIM)
        m.block(-0.2, m.L + 0.2, up, up + 0.55, -0.2, 0.35, TRIM)
        if front_side:                                 # the carved pediment
            mid, hw, h = m.L / 2, m.L * 0.34, 4.0 if big else 3.0
            pediment(m, mid, up + 0.5, hw, h, 0.75)
            pediment(m, mid, up + 0.9, hw * 0.78, h * 0.68, 0.95)
            for x, hh in ((-0.42, 0.9), (-0.22, 1.7), (0.0, 2.2), (0.22, 1.7), (0.42, 0.9)):
                prism(bm, m.P(mid + x * hw, 1.1, up + 1.0), m.P(mid + x * hw, 1.1, up + 1.0 + hh * h / 4.0), 0.5, 0.25, n=6, mat=FIGURE, cap=True)
            statue(m, mid, 0.3, up + 0.5 + h, 2.4)
            if clock:
                prism(bm, m.P(mid, 1.0, up + 2.0), m.P(mid, 1.2, up + 2.0), 1.25, n=20, mat=TRIM, cap=True)
                prism(bm, m.P(mid, 1.2, up + 2.0), m.P(mid, 1.26, up + 2.0), 1.0, n=20, mat=WIN, cap=True)
    # the square dome: a short upright foot, steep curved sides, a wide flat crown ringed with iron cresting
    hu, hv = half - 0.9, depth / 2 - 0.9
    mid = front(0, -depth / 2)

    def ring(k, h):
        return [mid + t * (sx * hu * k) + o * (sy * hv * k) + V((0, 0, h)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    H = 16.5 if big else 11.5
    prof = [(1.0, 0.0), (0.995, 0.13), (0.965, 0.34), (0.90, 0.55), (0.805, 0.73), (0.70, 0.86), (0.58, 0.955), (0.52, 1.0)]
    R = [ring(k, up + H * h) for k, h in prof]
    loft(bm, R, SLATE, cap=False)
    face(bm, R[-1], LEAD)
    for i in range(4):                                 # lead hips, the foot and crown mouldings
        j = (i + 1) % 4
        for A0, B0 in zip(R, R[1:]):
            pf.beam(bm, A0[i], B0[i], 0.5, mat=LEAD)
        pf.beam(bm, R[1][i], R[1][j], 0.35, mat=LEAD)
        pf.beam(bm, R[-1][i], R[-1][j], 0.65, mat=LEAD)
        a, b = R[-1][i], R[-1][j]
        n = max(2, int((b - a).length / 0.75))
        for k in range(n + 1):                         # cresting
            p = a.lerp(b, k / n)
            pf.beam(bm, p, p + V((0, 0, 1.7 if k % 2 == 0 else 1.15)), 0.13, mat=IRON)
        for z in (0.55, 1.15):
            pf.beam(bm, a + V((0, 0, z)), b + V((0, 0, z)), 0.1, mat=IRON)
        prism(bm, a, a + V((0, 0, 3.2)), 0.3, 0.03, n=5, mat=IRON)
        for x in (0.3, 0.7):                           # small round windows in the slate
            lo = R[1][i].lerp(R[1][j], x)
            hi = R[3][i].lerp(R[3][j], x)
            p = lo.lerp(hi, 0.45)
            out = ((R[1][i] + R[1][j]) / 2 - mid)
            out.z = 0
            out.normalize()
            prism(bm, p - out * 0.5, p + out * 0.45, 0.62, n=10, mat=TRIM, cap=True)
            prism(bm, p + out * 0.45, p + out * 0.5, 0.4, n=10, mat=WIN, cap=True)
    for sx in (-1, 1):                                 # tall stone chimney stacks beside the dome
        for sy in (-1, 1):
            p = mid + t * (sx * (half - 0.9)) + o * (sy * depth * 0.2)
            au, av = (0.55, 1.05) if abs(t.x) > 0.5 else (1.05, 0.55)
            top = up + H * (0.86 if big else 0.8)
            box(bm, p.x - au, p.x + au, p.y - av, p.y + av, up - 0.3, top, STONE)
            for zz, e in ((up + H * 0.3, 0.16), (top - 0.9, 0.2), (top, 0.28)):
                box(bm, p.x - au - e, p.x + au + e, p.y - av - e, p.y + av + e, zz, zz + 0.35, TRIM, bottom=True)
            for k in (-0.55, 0.0, 0.55):
                du, dv = (0.0, k) if abs(t.x) > 0.5 else (k, 0.0)
                box(bm, p.x + du - 0.17, p.x + du + 0.17, p.y + dv - 0.17, p.y + dv + 0.17, top + 0.3, top + 1.0, LEAD)
    f = Wall(bm, front(half, -1.5), front(-half, -1.5))
    if f.n.dot(o) < 0:
        f = Wall(bm, front(-half, -1.5), front(half, -1.5))
    for s in (f.L * 0.5,):                             # the stone lucarne at the foot of the dome
        f.block(s - 1.8, s + 1.8, up + 0.2, up + 4.8, -2.2, -0.2, TRIM)
        prism(bm, f.P(s, -0.25, up + 3.0), f.P(s, -0.08, up + 3.0), 1.0, n=14, mat=FIGURE, cap=True)
        prism(bm, f.P(s, -0.1, up + 3.0), f.P(s, -0.02, up + 3.0), 0.7, n=14, mat=WIN, cap=True)
        pediment(f, s, up + 4.8, 2.3, 1.4, -0.15, segmental=True)
        for x in (s - 2.2, s + 2.2):
            prism(bm, f.P(x, -0.7, up + 0.3), f.P(x, -0.7, up + 2.6), 0.5, 0.18, n=6, mat=FIGURE, cap=True)
    return up + H


# ------------------------------------------------------------------------------------------------------------ pyramids
def pyramid(bm, cu, cv, half, h, z0, n, turn=0.0, door=False):
    """A glass pyramid: four flat panes (material 0) and the steel net (1) that cuts each face into n * (n - 1) / 2
    diamonds and n triangles, as on the real one."""
    base = [V((cu, cv, z0)) + V((math.cos(turn + math.radians(a)), math.sin(turn + math.radians(a)), 0)) * half * math.sqrt(2)
            for a in (225, 315, 45, 135)]                                            # s-w, s-e, n-e, n-w
    apex = V((cu, cv, z0 + h))
    r = max(0.045, half * 0.0042)
    for k in range(4):
        a, b = base[k], base[(k + 1) % 4]
        west = door and (a.x + b.x) / 2 < cu - half * 0.8
        nrm = (b - a).cross(apex - a).normalized()
        face(bm, [a, b, apex], 0)
        off = nrm * 0.05
        for i in range(1, n):
            d = a.lerp(b, i / n)
            prism(bm, d + off, b.lerp(apex, 1 - i / n) + off, r, n=3, mat=1)         # parallel to the edge a-apex
            prism(bm, d + off, a.lerp(apex, i / n) + off, r, n=3, mat=1)             # parallel to the edge b-apex
        prism(bm, a + off, apex, r * 3, n=5, mat=1)
        prism(bm, a + off, b + off, r * 3.2, n=4, mat=1)
        if west:                                                                    # the entrance: a dark porch and doors
            m, t = a.lerp(b, 0.5), (b - a).normalized()
            out = V((nrm.x, nrm.y, 0)).normalized()
            P = lambda s, d, z: m + t * s + out * d + V((0, 0, z))
            face(bm, [P(-3.4, 0.15, 0.05), P(3.4, 0.15, 0.05), P(3.4, -1.9, 3.3), P(-3.4, -1.9, 3.3)], 2)
            for s in (-3.4, -1.15, 1.15, 3.4):
                pf.beam(bm, P(s, 0.25, 0.0), P(s, 0.25, 2.9), 0.16, mat=1)
            pf.beam(bm, P(-3.6, 0.3, 2.95), P(3.6, 0.3, 2.95), 0.5, 0.25, mat=1)
    prism(bm, apex - V((0, 0, 0.5)), apex + V((0, 0, 0.12)), r * 5, 0.02, n=4, mat=1)


def place(o, z=0.0):
    """Palace frame to the world."""
    o.rotation_euler = (0, 0, A)
    o.location = (C[0], C[1], z)
    return o


def mesh(name, bm, mats, z=0.0):
    return place(pf.mesh_obj(name, bm, mats), z)


def arch(bm, z0):
    """The Arc de Triomphe du Carrousel (1808): 19 m high, 23 m wide, 7.3 m deep. One tall arch, two low ones, eight red
    marble columns, an attic and the gilt four-horse group on top (drawn small and plain). Materials: 0 stone, 1 trim,
    2 red marble, 3 gilt bronze, 4 shade."""
    # the arch stands square to the long sight line, turned from the palace frame
    ang = math.radians(64.0) - A
    c = V((ARCH[0], ARCH[1], z0))
    t = V((math.cos(ang), math.sin(ang), 0))
    o = V((t.y, -t.x, 0))
    P = lambda s, d, z: c + t * s + o * d + V((0, 0, z))
    W_, D = 11.1, 3.65
    for side in (1, -1):
        w = Wall(bm, P(-W_ * side, D * side, 0), P(W_ * side, D * side, 0))
        m = w.L / 2
        w.arch(0, m - 6.4, z0, z0 + 12.6, m - 8.4, 1.35, z0 + 2.95, 0.0, D, 0, None)
        w.arch(m - 6.4, m + 6.4, z0, z0 + 12.6, m, 2.35, z0 + 4.1, 0.0, D, 0, None, n=10)
        w.arch(m + 6.4, w.L, z0, z0 + 12.6, m + 8.4, 1.35, z0 + 2.95, 0.0, D, 0, None)
        for s in (-10.5, -6.4, -3.2, 3.2, 6.4, 10.5):
            if True:
                w.column(m + s, z0 + 2.2, z0 + 9.3, 0.75, 0.38, 2, 1, n=10)
                w.block(m + s - 0.65, m + s + 0.65, z0, z0 + 1.75, 0.0, 1.35, 1)
        w.block(-0.4, w.L + 0.4, z0 + 10.1, z0 + 11.4, -0.1, 0.75, 1)
        w.block(0, w.L, z0 + 11.7, z0 + 12.25, -0.1, 0.16, 2)
        w.block(1.0, w.L - 1.0, z0 + 12.6, z0 + 15.9, -D, -0.35, 0)
        w.block(0.8, w.L - 0.8, z0 + 15.9, z0 + 16.4, -D, 0.0, 1)
        for s in (-9.0, -5.0, 5.0, 9.0):
            prism(bm, w.P(m + s, 0.0, z0 + 12.25), w.P(m + s, 0.0, z0 + 15.0), 0.34, 0.2, n=6, mat=1, cap=True)
    for s in (-W_, W_):                                                              # the ends
        a, b = (P(s, -D, 0), P(s, D, 0)) if s > 0 else (P(s, D, 0), P(s, -D, 0))
        w = Wall(bm, a, b)
        w.arch(0, w.L, z0, z0 + 12.6, w.L / 2, 1.35, z0 + 2.95, 0.0, 0.4, 0, 4)
    box_at = lambda s0, s1, d, z1, z2, m: loft(bm, [[P(s0, d, z), P(s1, d, z), P(s1, -d, z), P(s0, -d, z)] for z in (z1, z2)], m)
    face(bm, [P(-W_, -D, 12.6), P(W_, -D, 12.6), P(W_, D, 12.6), P(-W_, D, 12.6)], 1)
    box_at(-3.2, 3.2, 1.6, 16.4, 17.0, 1)
    for s in (-1.8, -0.6, 0.6, 1.8):                                                 # four horses, plain, at their true size
        prism(bm, P(s, -0.9, 17.9), P(s, 0.7, 18.0), 0.36, 0.3, n=6, mat=3, cap=True)
        for d in (-0.8, 0.55):
            pf.beam(bm, P(s, d, 17.0), P(s, d, 17.9), 0.16, mat=3)
        pf.beam(bm, P(s, 0.6, 18.0), P(s, 1.15, 18.7), 0.26, mat=3)
        pf.beam(bm, P(s, 1.1, 18.75), P(s, 1.55, 18.5), 0.2, mat=3)
    prism(bm, P(0, -1.3, 17.0), P(0, -1.3, 19.0), 0.4, 0.15, n=6, mat=3, cap=True)
    for s in (-2.75, 2.75):
        prism(bm, P(s, 0.9, 17.0), P(s, 0.9, 19.0), 0.3, 0.12, n=6, mat=3, cap=True)


def in_roundabout(u, v):
    return -200 < u < -90 and abs(v) < 135


def carrousel_garden(z0):
    """The Place du Carrousel roads as one unbroken asphalt surface, and the lawns, clipped hedges round them, of the
    garden by the arch. Outlines and road lines come from the map."""
    d = json.load(open(os.path.join(HERE, "map", "osm.json")))
    asphalt = mat("lv_asphalt", (0.105, 0.105, 0.108), 0.92)
    grass = mat("lv_grass", (0.07, 0.15, 0.028), 0.95)
    hedge_m = bpy.data.materials["lv_hedge"]
    g = lambda u, v, up: V((u, v, pf.gz(*W(u, v)) - z0 + up))
    bm = bmesh.new()
    k = 0
    for r in d["roads"]:
        if r["k"] in pf_city.FOOT or r.get("tunnel"):
            continue
        q = [V((*UV(*p), 0)) for p in r["p"]]
        if not any(in_roundabout(p.x, p.y) for p in q):
            continue
        k += 1
        up, hw = 0.17 + 0.002 * (k % 9), 3.4
        pts = [q[0]]
        for a, b in zip(q, q[1:]):
            n = int((b - a).length / 4.0) + 1
            pts += [a.lerp(b, i / n) for i in range(1, n + 1)]
        side = []
        for i, p in enumerate(pts):
            t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
            side.append(V((-t.y, t.x, 0)).normalized() * hw)
        for (p, s), (p2, s2) in zip(zip(pts, side), zip(pts[1:], side[1:])):
            face(bm, [g(p.x - s.x, p.y - s.y, up), g(p2.x - s2.x, p2.y - s2.y, up), g(p2.x + s2.x, p2.y + s2.y, up), g(p.x + s.x, p.y + s.y, up)], 0)
        for p in (pts[0], pts[-1]):
            face(bm, [g(p.x + hw * math.cos(a * math.pi / 6), p.y + hw * math.sin(a * math.pi / 6), up + 0.001) for a in range(12)], 0)
    mesh("cg_roads", bm, [asphalt], z0)
    bm = bmesh.new()
    for a in d["areas"]:
        if a["k"] not in ("grass", "park"):
            continue
        q = [UV(*p) for p in a["p"]]
        cu, cv = sum(u for u, v in q) / len(q), sum(v for u, v in q) / len(q)
        if not (-400 < cu < -160 and abs(cv) < 100):
            continue
        us, vs = [u for u, v in q], [v for u, v in q]
        u = min(us)
        while u < max(us):
            v = min(vs)
            while v < max(vs):
                if pf_city.inside(q, u + 1.25, v + 1.25) and math.hypot(u - ARCH[0], v - ARCH[1]) > 17:
                    face(bm, [g(u, v, 0.32), g(u + 2.5, v, 0.32), g(u + 2.5, v + 2.5, 0.32), g(u, v + 2.5, 0.32)], 0)
                v += 2.5
            u += 2.5
        for p0, p1 in zip(q, q[1:] + q[:1]):
            p0, p1 = V((*p0, 0)), V((*p1, 0))
            n = int((p1 - p0).length / 6.0) + 1
            for i in range(n):
                p, r = p0.lerp(p1, i / n), p0.lerp(p1, (i + 1) / n)
                if math.hypot(p.x - ARCH[0], p.y - ARCH[1]) > 18 and (r - p).length > 0.3:
                    pf.beam(bm, g(p.x, p.y, 0.55), g(r.x, r.y, 0.55), 1.0, 1.0, mat=1)
    mesh("cg_lawns", bm, [grass, hedge_m], z0)


def build(mp):
    rnd = random.Random(11)
    z0 = pf.gz(*W(0, 0))
    gold = (1.0, 0.60, 0.19)
    mats = [mat("lv_stone", (0.50, 0.41, 0.27), 0.9, 0.0, gold, 0.15), mat("lv_trim", (0.60, 0.51, 0.36), 0.85, 0.0, gold, 0.21),
            mat("lv_window", (0.115, 0.165, 0.225), 0.1, 0.45, (1.0, 0.66, 0.28), 0.75), mat("lv_slate", (0.085, 0.098, 0.125), 0.55, 0.25, (0.6, 0.65, 0.8), 0.012),
            mat("lv_lead", (0.17, 0.19, 0.22), 0.5, 0.35, gold, 0.07), mat("lv_figure", (0.43, 0.35, 0.23), 0.9, 0.0, gold, 0.22),
            mat("lv_shade", (0.22, 0.175, 0.11), 0.95, 0.0, gold, 0.45),
            mat("lv_window_unlit", (0.115, 0.165, 0.225), 0.1, 0.45, (1.0, 0.66, 0.28), 0.05),
            mat("lv_frame", (0.66, 0.66, 0.62), 0.6, 0.0, gold, 0.12), mat("lv_gallery", (0.27, 0.215, 0.135), 0.95, 0.0, gold, 0.5),
            mat("lv_cresting", (0.035, 0.04, 0.05), 0.5, 0.5)]
    bm = bmesh.new()
    court = dict(lod=3, terrace=True)
    face_court = dict(lod=3)
    plain = dict(lod=1)
    fine = dict(lod=2)
    # ---- Richelieu (north) and Denon (south) wings: the court side between the pavilions, the outer sides
    for u0, u1 in ((-66.0, -14.0), (14.0, 68.0)):
        wing(bm, rect4(u0, u1, 66.4, 82), [court, 0, None, 0], roof=6.0)
        wing(bm, rect4(u0, u1, -82, -66.4), [None, 0, court, 0], roof=6.0)
    north = lambda u: 129.0 + 0.091 * (114.0 - u)
    wing(bm, [(-86, north(-86) - 17), (114, north(114) - 17), (114, north(114)), (-86, north(-86))], [None, plain, plain, plain])
    wing(bm, rect4(-90, 118, -139, -122), [plain, plain, None, plain])
    for u0, u1 in ((-87, -68), (-10, 12), (68, 81), (101, 116)):               # cross ranges between the covered courts
        wing(bm, rect4(u0, u1, 82, north(u1) - 17), [0, 0, 0, plain if u0 == -87 else 0], roof=5.0)
    for u0, u1 in ((-88, -68), (-10, 12), (68, 118)):
        wing(bm, rect4(u0, u1, -122, -82), [0, 0, 0, plain if u0 == -88 else 0], roof=5.0)
    # ends of the two wings towards the Tuileries, and the joins to the Cour Carree
    wing(bm, rect4(-87, -84, 63, 82), [0, 0, 0, fine], roof=0)
    wing(bm, rect4(-87, -84, -82, -64), [0, 0, 0, fine], roof=0)
    wing(bm, rect4(88, 127, 66.4, 82), [face_court, 0, 0, 0], roof=5.5)
    wing(bm, rect4(88, 127, -82, -66.4), [0, 0, face_court, 0], roof=5.5)
    wing(bm, rect4(116, 130, 82, 92), [0, plain, plain, 0])
    wing(bm, rect4(118, 130, -90, -82), [plain, plain, 0, 0])
    # glazed roofs over the sculpture courts
    glass = mat("lv_courtroof_glass", (0.20, 0.24, 0.27), 0.12, 0.4, (1.0, 0.72, 0.4), 0.12)
    steel = mat("lv_steel", (0.42, 0.44, 0.46), 0.35, 0.8, (1.0, 0.64, 0.24), 1.15)
    pf.viewer_wire(steel, 0.075)
    roofs = bmesh.new()
    for u0, u1, v0, v1, h in ((-68, -10, 82, 113, 19), (12, 68, 82, 113, 19), (81, 101, 82, 111, 19), (-68, -10, -122, -82, 17), (12, 68, -122, -82, 14)):
        cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
        top = V((cu, cv, h + 4.0))
        q = [V((u0, v0, h)), V((u1, v0, h)), V((u1, v1, h)), V((u0, v1, h))]
        for i in range(4):
            a, b = q[i], q[(i + 1) % 4]
            face(roofs, [a, b, top], 0)
            pf.beam(roofs, a, top, 0.3, mat=1)
            for k in range(1, 8):
                pf.beam(roofs, a.lerp(b, k / 8), a.lerp(b, k / 8).lerp(top, 0.92), 0.16, mat=1)
    mesh("lv_courtroofs", roofs, [glass, steel], z0)
    # ---- Sully: the west range of the Cour Carree, facing the pyramid
    wing(bm, rect4(128, 155, -63, -14), [0, fine, 0, face_court])
    wing(bm, rect4(128, 155, 14, 63), [0, fine, 0, face_court])
    wing(bm, rect4(128, 155, 63, 92), [0, fine, plain, 0])
    wing(bm, rect4(128, 155, -90, -63), [plain, fine, 0, 0])
    wing(bm, rect4(155, 270, 61, 91), [fine, 0, plain, 0])
    wing(bm, rect4(155, 270, -89, -57), [plain, 0, fine, 0])
    wing(bm, rect4(270, 295, -89, 91), [plain, {"col": True}, plain, fine], z=21.0, roof=2.2, dorm=False)
    # ---- the long galleries to the Tuileries: Rivoli (north) and along the Seine (south)
    riv = lambda u: 126.0 - 0.092 * (u + 86.0)
    wing(bm, [(-227, riv(-227)), (-86, riv(-86)), (-86, riv(-86) + 21), (-227, riv(-227) + 21)], [plain, 0, plain, plain])
    wing(bm, [(-326, riv(-326) + 6), (-227, riv(-227)), (-227, riv(-227) + 21), (-326, riv(-326) + 25)], [plain, 0, plain, 0])
    wing(bm, [(-187, -130), (-90, -127), (-90, -110), (-187, -112)], [plain, plain, plain, 0])
    wing(bm, [(-252, -134), (-187, -130), (-187, -110), (-252, -111)], [plain, 0, plain, plain])
    wing(bm, [(-352, -147), (-252, -134), (-252, -123), (-352, -124)], [plain, 0, plain, 0])
    # ---- pavilions
    for cu, half, big in ((-76.0, 10.5, False), (0.0, 14.0, True), (78.0, 10.5, False)):
        pavilion(bm, cu, 62.0, half, 22.0, (0, -1), lod=3, big=big)
        pavilion(bm, cu, -62.0, half, 22.0, (0, 1), lod=3, big=big)
    pavilion(bm, 125.5, 0.0, 14.0, 30.0, (-1, 0), lod=3, clock=True)                       # Pavillon de l'Horloge (Sully)
    pavilion(bm, 126.5, 60.0, 8.0, 20.0, (-1, 0), lod=3, big=False)
    pavilion(bm, 126.5, -60.0, 8.0, 20.0, (-1, 0), lod=3, big=False)
    # the Cour Carree's own sides and corners
    pavilion(bm, 212.0, 61.0, 11.0, 22.0, (0, -1), lod=1, big=False)
    pavilion(bm, 212.0, -57.0, 11.0, 22.0, (0, 1), lod=1, big=False)
    pavilion(bm, 269.0, 2.0, 11.0, 24.0, (-1, 0), lod=1, big=False)
    pavilion(bm, 155.5, 2.0, 11.0, 24.0, (1, 0), lod=1, big=False)
    # the end pavilions at the Tuileries
    pavilion(bm, -363.0, -123.0, 13.0, 30.0, (0, 1), lod=1, big=True)                # Flore
    pavilion(bm, -338.0, 171.0, 12.0, 30.0, (0, 1), lod=1, big=True)                 # Marsan
    pavilion(bm, -220.0, -110.0, 9.0, 20.0, (0, 1), lod=1, big=False)                # Lesdiguieres
    mesh("lv_palace", bm, mats, z0)
    # ---- the pyramids
    pane = mat("lv_pyramid_glass", (0.16, 0.23, 0.26), 0.06, 0.55, (1.0, 0.60, 0.20), 0.16)
    next(n for n in pane.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.30
    porch = mat("lv_porch", (0.015, 0.018, 0.022), 0.4, 0.0, (1.0, 0.72, 0.36), 0.9)
    pm = bmesh.new()
    pyramid(pm, 0.0, 0.0, 17.71, 21.64, 0.05, 18, door=True)
    mesh("lv_pyramid", pm, [pane, steel, porch], z0)
    sm = bmesh.new()
    for cu, cv in ((45.9, 0.0), (0.5, 45.3), (0.4, -45.3)):
        pyramid(sm, cu, cv, 3.94, 4.9, 0.05, 6, turn=math.radians(45))
    mesh("lv_smallpyramids", sm, [pane, steel, porch], z0)
    # inside: the hall floor and the winding stair (the real hall lies below the court; here it is shown at court level)
    hall = mat("lv_hall", (0.46, 0.38, 0.25), 0.7, 0.0, (1.0, 0.64, 0.24), 0.9)
    stair = mat("lv_stair", (0.55, 0.52, 0.45), 0.5, 0.2, (1.0, 0.74, 0.40), 1.1)
    hm = bmesh.new()
    box(hm, -16.4, 16.4, -16.4, 16.4, 0.0, 0.16, 0)
    prism(hm, (2.5, 0, 0.1), (2.5, 0, 6.2), 0.9, n=12, mat=1, cap=True)
    prev = None
    for i in range(49):
        a = math.radians(i * 11.0)
        ring = [V((2.5 + math.cos(a) * r, math.sin(a) * r, 0.3 + 5.4 * i / 48)) for r in (2.2, 4.6)]
        if prev:
            face(hm, [prev[0], prev[1], ring[1], ring[0]], 1)
            pf.beam(hm, prev[1] + V((0, 0, 1.0)), ring[1] + V((0, 0, 1.0)), 0.14, mat=1)
            face(hm, [prev[1], prev[1] - V((0, 0, 0.5)), ring[1] - V((0, 0, 0.5)), ring[1]], 1)
        prev = ring
    mesh("lv_hall", hm, [hall, stair], z0)
    # ---- the court: paving with granite bands, pools with black rims and fountains
    pave = mat("lv_paving", (0.30, 0.27, 0.22), 0.85)
    band = mat("lv_granite", (0.085, 0.078, 0.068), 0.7, 0.0)
    water = mat("lv_pool", (0.035, 0.05, 0.06), 0.05, 0.2)
    cm = bmesh.new()
    for u0, u1, v0, v1 in ((-100, -87, -63, 63), (-87, 127, -66.4, 66.4), (155, 270, -55, 59)):
        nu = int((u1 - u0) / 10) + 1
        nv = int((v1 - v0) / 10) + 1
        for i in range(nu):
            for j in range(nv):
                a, b = u0 + (u1 - u0) * i / nu, u0 + (u1 - u0) * (i + 1) / nu
                c, d = v0 + (v1 - v0) * j / nv, v0 + (v1 - v0) * (j + 1) / nv
                zz = lambda u, v: pf.gz(*W(u, v)) - z0 + 0.10
                face(cm, [(a, c, zz(a, c)), (b, c, zz(b, c)), (b, d, zz(b, d)), (a, d, zz(a, d))], 0)

    def strip(a, b, wd, z, m):
        a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
        s = (b - a).normalized().cross(V((0, 0, 1))) * wd / 2
        n = int((b - a).length / 8) + 1                                           # follow the ground
        for i in range(n):
            p, q = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
            for c in (p, q):
                c.z = pf.gz(*W(c.x, c.y)) - z0 + z
            face(cm, [p + s, q + s, q - s, p - s], m)
    for k, u in enumerate(range(-80, 121, 20)):                                    # the granite grid
        if abs(u) > 44:
            strip((u, -58), (u, 58), 0.45, 0.13 + 0.001 * k, 1)
    for v in (-50, 50):
        strip((-98, v), (120, v), 0.45, 0.15, 1)
    for s in (1, -1):
        strip((-20, 40 * s), (41, 40 * s), 1.6, 0.17, 1)
        strip((-44 , 12 * s), (-19, 12 * s), 0.5, 0.19, 1)
    strip((40, -40), (40, 40), 1.6, 0.21, 1)
    polys = [[(-1.5, -37.6), (-37.4, -37.6), (-19.9, -20.1), (-7.8, -31.9)], [(-1.8, 37.6), (-7.8, 31.9), (-19.9, 20.1), (-37.4, 37.6)],
             [(2.1, -37.6), (37.6, -37.4), (37.6, -2.4)], [(37.6, 2.5), (37.6, 37.3), (2.0, 37.5)],
             [(34.8, -2.6), (19.5, -2.6), (19.5, -17.9)], [(19.5, 17.9), (19.5, 2.6), (34.8, 2.6)],
             [(17.9, -19.5), (2.6, -19.5), (2.6, -34.8)], [(2.6, 34.8), (2.6, 19.5), (17.9, 19.5)]]
    for p in polys:
        area = sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
        if area < 0:
            p = p[::-1]
        zs = [pf.gz(*W(a[0] + (b[0] - a[0]) * t / 8, a[1] + (b[1] - a[1]) * t / 8)) - z0
              for a, b in zip(p, p[1:] + p[:1]) for t in range(8)]
        top, low = max(zs) + 0.49, min(zs)
        face(cm, [(u, v, top - 0.19) for u, v in p], 2)
        for a, b in zip(p, p[1:] + p[:1]):
            pf.beam(cm, V((a[0], a[1], (top + low) / 2)), V((b[0], b[1], (top + low) / 2)), 0.8, top - low, mat=1)
    # the Cour Carree's round basin
    ring = [(212 + 11 * math.cos(math.radians(a)), 2 + 11 * math.sin(math.radians(a))) for a in range(0, 360, 15)]
    zs = [pf.gz(*W(u, v)) - z0 for u, v in ring]
    top, low = max(zs) + 0.57, min(zs)
    face(cm, [(u, v, top - 0.21) for u, v in ring], 2)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        pf.beam(cm, V((a[0], a[1], (top + low) / 2)), V((b[0], b[1], (top + low) / 2)), 0.9, top - low, mat=1)
    mesh("cg_court_ground", cm, [pave, band, water], z0)
    for k, (u, v, h) in enumerate(((27, -27, 6.5), (27, 27, 6.5), (31, -8.5, 3.5), (31, 8.5, 3.5), (8.5, 30, 3.5), (8.5, -30, 3.5), (-22, 31, 4.5), (-22, -31, 4.5), (212, 2, 5.0))):
        x, y = W(u, v)
        pf.jet(None, x, y, pf.gz(x, y) + 0.45, h, 0.7 * k)
    # the inverted pyramid's skylight in the middle of the roundabout: a low glass square inside a clipped hedge
    rm = bmesh.new()
    zr = pf.gz(*W(-136.0, -0.5)) - z0
    pyramid(rm, -136.0, -0.5, 8.0, 1.3, zr + 0.35, 6)
    for a, b in (((-147, -11.5), (-125, -11.5)), ((-125, -11.5), (-125, 10.5)), ((-125, 10.5), (-147, 10.5)), ((-147, 10.5), (-147, -11.5))):
        pf.beam(rm, V((a[0], a[1], zr + 0.6)), V((b[0], b[1], zr + 0.6)), 1.6, 1.1, mat=2)
    mesh("cg_inverted_pyramid", rm, [pane, steel, mat("lv_hedge", (0.035, 0.075, 0.025), 0.95)], z0)
    hg = bmesh.new()                                # the clipped yew rows that fan out west of the arch
    for k in range(-4, 5):
        if k == 0:
            continue
        a = math.radians(180 + k * 14)
        for r0 in range(46, 118, 12):
            p = [(ARCH[0] + math.cos(a) * r, ARCH[1] + math.sin(a) * r) for r in (r0, r0 + 11.5)]
            za, zb = (pf.gz(*W(*q)) - z0 for q in p)
            pf.beam(hg, V((p[0][0], p[0][1], za + 0.5)), V((p[1][0], p[1][1], zb + 0.5)), 1.3, 1.8, mat=0)
    mesh("cg_yew_hedges", hg, [bpy.data.materials["lv_hedge"]], z0)
    # ---- the Carrousel arch
    am = bmesh.new()
    arch(am, 0.0)
    zA = pf.gz(*W(*ARCH))
    mesh("lv_carrousel_arch", am, [mats[STONE], mats[TRIM], mat("lv_redmarble", (0.30, 0.09, 0.07), 0.45, 0.0, gold, 0.18),
                                   mat("lv_gilt", (0.55, 0.38, 0.09), 0.35, 0.8, gold, 0.5), mats[SHADE]], zA)
    carrousel_garden(z0)
    # ---- lamps, the bronze horseman copy on its block, the queue barriers
    iron = mat("lv_iron", (0.035, 0.038, 0.042), 0.5, 0.5)
    lamp = mat("lv_lamp", (0.75, 0.62, 0.38), 0.4, 0.0, (1.0, 0.72, 0.34), 5.0)
    fm = bmesh.new()

    def post(u, v):
        z = pf.gz(*W(u, v)) - z0
        prism(fm, (u, v, z), (u, v, z + 4.35), 0.16, 0.09, n=8, mat=0, cap=True)
        prism(fm, (u, v, z), (u, v, z + 0.8), 0.34, 0.2, n=8, mat=0, cap=True)
        prism(fm, (u, v, z + 4.2), (u, v, z + 4.95), 0.2, 0.36, n=6, mat=1, cap=True)
        prism(fm, (u, v, z + 4.95), (u, v, z + 5.35), 0.42, 0.04, n=6, mat=0)
    for u in range(-72, 121, 16):
        for v in (-57.5, 57.5):
            post(u, v)
    for v in (-42, 42):
        post(118, v)
        post(-92, v)
    # Louis XIV (a lead copy of Bernini's horseman), plain and small, on the long sight line
    hu, hv = -61.5, -17.1
    zs = pf.gz(*W(hu, hv)) - z0
    box(fm, hu - 2.2, hu + 2.2, hv - 1.3, hv + 1.3, zs, zs + 2.6, 2)
    prism(fm, (hu - 1.1, hv, zs + 3.9), (hu + 0.9, hv, zs + 4.4), 0.6, 0.52, n=8, mat=0, cap=True)
    for du, dv in ((-1.0, -0.35), (-1.0, 0.35)):
        pf.beam(fm, V((hu + du, hv + dv, zs + 2.6)), V((hu + du, hv + dv, zs + 3.9)), 0.24, mat=0)
    for dv in (-0.3, 0.3):
        pf.beam(fm, V((hu + 0.8, hv + dv, zs + 4.2)), V((hu + 1.7, hv + dv, zs + 4.5)), 0.22, mat=0)
        pf.beam(fm, V((hu + 1.7, hv + dv, zs + 4.5)), V((hu + 1.8, hv + dv, zs + 3.7)), 0.18, mat=0)
    pf.beam(fm, V((hu + 0.8, hv, zs + 4.5)), V((hu + 1.4, hv, zs + 5.6)), 0.5, mat=0)
    pf.beam(fm, V((hu + 1.3, hv, zs + 5.6)), V((hu + 2.0, hv, zs + 5.35)), 0.34, mat=0)
    prism(fm, (hu - 0.2, hv, zs + 4.6), (hu - 0.2, hv, zs + 5.9), 0.34, 0.22, n=8, mat=0, cap=True)
    prism(fm, (hu - 0.2, hv, zs + 5.9), (hu - 0.2, hv, zs + 6.35), 0.2, 0.14, n=8, mat=0, cap=True)
    # the queue: rope lines west of the doors, people standing in them
    facing_door = bearing(1, 0)
    lanes = [-6.0, -3.6, -1.2, 1.2]
    for k, v in enumerate(lanes + [3.6]):
        for u in range(-46, -20, 3):
            z = pf.gz(*W(u, v)) - z0
            prism(fm, (u, v - 0.0, z), (u, v, z + 1.05), 0.07, n=5, mat=0, cap=True)
            if u < -22:
                pf.beam(fm, V((u, v, z + 0.95)), V((u + 3, v, z + 0.95)), 0.05, mat=0)
    mesh("cg_furniture", fm, [iron, lamp, mats[STONE]], z0)
    for v in lanes:
        u = -20.5
        while u > -45:
            x, y = W(u + rnd.uniform(-0.2, 0.2), v + 1.2 + rnd.uniform(-0.35, 0.35))
            pf.stand(x, y, None, facing_door + rnd.uniform(-35, 35))
            u -= rnd.uniform(0.75, 1.4)
    u = -46.0
    while u > -75:
        x, y = W(u + rnd.uniform(-0.3, 0.3), -4.8 + rnd.uniform(-0.6, 0.6))
        pf.stand(x, y, None, facing_door + rnd.uniform(-40, 40))
        u -= rnd.uniform(0.8, 1.5)

    def free(u, v):
        if math.hypot(u + 58, v - 17) < 15 or abs(u) < 41 and abs(v) < 41 or math.hypot(u - hu, v - hv) < 4 or (-48 < u < -19 and -8 < v < 5):
            return False
        return all(math.hypot(u - a, v - b) > 8 for a, b in ((45.9, 0), (0.5, 45.3), (0.4, -45.3)))
    n = 0
    while n < 230:
        u, v = rnd.uniform(-98, 115), rnd.uniform(-54, 54)
        if not free(u, v):
            continue
        for _ in range(rnd.choice((1, 1, 2, 2, 3, 4))):
            a, b = u + rnd.uniform(-1.3, 1.3), v + rnd.uniform(-1.3, 1.3)
            if free(a, b):
                x, y = W(a, b)
                pf.stand(x, y, None, rnd.uniform(0, 360) if rnd.random() < 0.6 else bearing(-a, -b))
                n += 1
    # round the pools' edge: people sitting is beyond the engine, so they stand and look
    for i in range(46):
        u, v = rnd.choice(((rnd.uniform(-36, 38), rnd.choice((-40.5, 40.5))), (41.0, rnd.uniform(-38, 38))))
        if free(u + (0.1 if u == 41 else 0), v * 1.01):
            x, y = W(u, v)
            pf.stand(x, y, None, bearing(-u, -v))

    def walk(pts, k, wd):
        pf.walk([(*W(u, v), pf.gz(*W(u, v)) + 0.1) for u, v in pts], k, wd)
    walk([(-140, 6), (-100, 4), (-78, -8), (-62, -24), (-46, -36), (-42, -46)], 26, 5.0)
    walk([(-42, 49), (0, 53), (44, 50), (52, 20), (52, -20), (44, -50), (0, -53), (-42, -49)], 60, 5.0)
    walk([(54, 4), (90, 6), (122, 3)], 24, 5.0)
    walk([(-90, -40), (-50, -45), (-20, -51), (30, -58), (100, -52)], 24, 4.0)
    walk([(-90, 48), (-60, 46), (-30, 55), (30, 58), (100, 52)], 24, 4.0)
    walk([(160, 2), (195, 2)], 10, 4.0)
    walk([(230, 2), (264, 2)], 8, 4.0)
    walk([(212, -50), (212, -14)], 8, 3.0)
    walk([(-228, -8), (-200, -6), (-160, 2), (-142, 6)], 18, 6.0)
    return {"height": 47.2, "measures": {"pyramid_height": 21.64, "pyramid_base": 35.42, "arch_height": 19.0, "arch_width": 2 * 11.1 + 0.8}}
