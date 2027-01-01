"""Sydney Opera House, Bennelong Point: the podium and the Monumental Steps, the Concert Hall and the Joan Sutherland
Theatre (four main shells each), the Bennelong restaurant (two shells), the glass walls in the shell mouths and the
glazed gaps between the shells.

Frame: metres, +x east, +y north, +z up, origin at the pin; z = 0 is the broadwalk, 3 m above sea (map/clean_terrain.py).
The building is laid out on its own axis, A_DEG east of north (the OpenStreetMap outline is rectilinear on it):
u = metres along the axis (north +), v = metres across it (east +).

The shells. Wikipedia: "a series of large precast concrete "shells", each composed of sections of a sphere of 75.2
metres (246 ft 8.6 in) radius". Lewis (1973, Ove Arup & Partners): "Each half main shell ... appears in elevation as a
curvilinear triangle standing on a vertex", "Each centre line passes through the pole of the sphere ... ribs and tile
lids radiate from the podium", rib centre lines "spaced 3.65 degrees apart", the top cut by "a vertical plane parallel
to the centre plane". So each half shell here is the patch of one sphere between two great circles through its pedestal
(the pole): the leading edge to the tip T and the back edge to the back corner K, under the hall's centre plane.
The sphere centres come from measure/solve_shells.py (the west elevation cc_38 fitted: tip, pedestal, every ridge
point); measure/shells.json holds them. MEASURE.md says what was read off which photo.
"""
import bmesh, json, math, os, sys
from mathutils import Vector
import pf_core as pf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
R = 75.2                                      # "a sphere of 75.2 metres (246 ft 8.6 in) radius"  [Wikipedia]
A_DEG = 13.5                                  # building axis, from the OSM outline (rectilinear at 13.5 deg)
A = math.radians(A_DEG)
Z_POD = 10.0                                  # podium top beside the halls: row 745..760 on cc_38 = 12.6..14.6 m above sea
TH = 0.9                                      # shell depth at the edges (rib + lid), photo estimate (cc_17 mouths)
SHELLS = json.load(open(os.path.join(HERE, "measure", "shells.json")))

# The halls. v_h: the hall's centre line (v) in the building frame; f: size relative to the Concert Hall's shells;
# ds: shift along the axis. The Joan Sutherland Theatre is the smaller hall (see MEASURE.md "Joan Sutherland").
HALLS = {
    "concert": dict(vh=-27.5, f=1.0, ds=0.0, shells=("A1", "A2", "A3", "A4")),
    "joan":    dict(vh=29.5, f=0.9, ds=-5.0, shells=("A1", "A2", "A3", "A4")),
    "bennelong": dict(vh=-36.0, f=1.0, ds=0.0, shells=("R1", "R2")),
}
PIVOT = 40.0                                  # s about which a smaller hall is scaled

KEEP_OUT = [(970.0, 262.0, 48.0)]             # Fort Denison: neighbours.py builds it, and no trees grow on it. The plot itself: landmark.clear_rects


def to_world(u, v, z):
    return Vector((u * math.sin(A) + v * math.cos(A), u * math.cos(A) - v * math.sin(A), z))


def outline_uv():
    """The OSM outline of the building in the (u, v) frame."""
    osm = json.load(open(os.path.join(HERE, "map", "osm.json")))
    b = next(b for b in osm["buildings"] if b.get("name") == "Sydney Opera House")
    return [(x * math.sin(A) + y * math.cos(A), x * math.cos(A) - y * math.sin(A)) for x, y in b["p"]]


# ---- materials ------------------------------------------------------------------------------------------------------
TILE, MATTE, RIM, UNDER, GRANITE, GLASS, CONC, STEP, DARK, BRONZE, PAVE, RISER, MULLION, BAND, POST, GLOBE, CANVAS, JOINT, LINE, TOPAZ, GREEN, LIT, SEAWALL, AWNING, RIBS = range(25)


def mats():
    m = [pf.simple_mat("soh_tile_gloss", (0.97, 0.88, 0.69), 0.55),      # cream white; rough, so no white hot spot
         pf.simple_mat("soh_tile_matte", (0.88, 0.79, 0.60), 0.75),      # the matte lid borders, only a little darker
         pf.simple_mat("soh_shell_edge", (0.66, 0.58, 0.44), 0.7),         # pale concrete edge beams (cc_20)
         pf.simple_mat("soh_shell_under", (0.36, 0.28, 0.19), 0.85),       # underside: precast concrete
         pf.simple_mat("soh_granite", (0.50, 0.305, 0.205), 0.8),          # pink-brown Tarana granite aggregate panels
         pf.simple_mat("soh_glass_core", (0.030, 0.022, 0.014), 0.3, 0.3),  # the dark inside, well behind the glass walls
         pf.simple_mat("soh_concrete", (0.60, 0.52, 0.40), 0.75),
         pf.simple_mat("soh_steps", (0.215, 0.135, 0.100), 0.85),
         pf.simple_mat("soh_shadow_band", (0.045, 0.035, 0.028), 0.6),     # slits and door openings
         pf.simple_mat("soh_bronze", (0.24, 0.105, 0.045), 0.45, 0.6),     # bronze-clad canopies
         pf.simple_mat("soh_paving", (0.56, 0.40, 0.30), 0.85),            # forecourt and broadwalk granite (cc_20, cc_17)
         pf.simple_mat("soh_risers", (0.36, 0.235, 0.175), 0.85),
         pf.simple_mat("soh_mullion", (0.40, 0.34, 0.22), 0.4, 0.7),       # the thin steel glazing bars
         pf.simple_mat("soh_paving_band", (0.38, 0.22, 0.17), 0.85),       # darker pink bands across the paving (cc_20)
         pf.simple_mat("soh_post", (0.075, 0.050, 0.035), 0.45, 0.6),      # bollards, rails, lamp posts
         pf.simple_mat("soh_lamp_globe", (0.80, 0.80, 0.76), 0.2),
         pf.simple_mat("soh_canvas", (0.70, 0.55, 0.33), 0.85),            # terrace umbrellas (cc_17)
         pf.simple_mat("soh_joint", (0.24, 0.14, 0.095), 0.85),            # open joints between the granite panels
         pf.simple_mat("soh_tile_line", (0.62, 0.53, 0.36), 0.8),          # chevron lid joints
         pf.simple_mat("soh_glass_topaz", (0.20, 0.135, 0.055), 0.08, 0.55),   # French topaz glass (cc_20)
         pf.simple_mat("soh_glass_green", (0.012, 0.026, 0.022), 0.12, 0.35),    # the green-tinted side walls (cc_17, cc_08)
         pf.simple_mat("soh_glass_window", (0.11, 0.115, 0.12), 0.08, 0.6),   # window bands of the podium, lit at night
         pf.simple_mat("soh_seawall", (0.38, 0.245, 0.165), 0.85),
         pf.simple_mat("soh_awning", (0.55, 0.34, 0.17), 0.7),             # the sloped tan canopies over doors (cc_17)
         pf.simple_mat("soh_rib", (0.46, 0.37, 0.25), 0.8)]                # the fan of precast ribs under the shells
    pf.viewer_emission(m[GLOBE], (1.0, 0.86, 0.62), 1.6)
    pf.viewer_emission(m[TOPAZ], (1.0, 0.40, 0.05), 0.75)                 # gold foyers after dark (cc_42, 2026)
    pf.viewer_emission(m[GREEN], (1.0, 0.42, 0.06), 0.30)
    pf.viewer_emission(m[LIT], (1.0, 0.48, 0.10), 0.7)
    pf.viewer_emission(m[GLASS], (1.0, 0.40, 0.08), 0.3)
    return m


# ---- one half shell -------------------------------------------------------------------------------------------------
class Half:
    """The patch of the sphere (centre C, radius R) between the great circles from the pole Pd to T and to K, on the
    side of the hall's centre plane v = 0 where the pedestal stands (side = +1 or -1). Local hall coordinates
    (s, v, z): s along the hall axis, metres, scaled by the hall's f."""

    def __init__(self, d, side, f=1.0, ds=0.0):
        sc = lambda s: PIVOT + f * (s - PIVOT) + ds
        sz = lambda z: Z_POD + f * (z - Z_POD)
        self.R = R * f
        self.side = side
        self.C = Vector((sc(d["C"][0]), side * f * d["C"][1], sz(d["C"][2])))
        self.P = Vector((sc(d["P"][0]), side * f * d["w"], sz(d["P"][1])))
        self.T = Vector((sc(d["T"][0]), 0.0, sz(d["T"][1])))
        self.K = Vector((sc(d["K"][0]), 0.0, sz(d["K"][1])))
        self.face = d["face"]
        self.n = (self.P - self.C).normalized()
        t = self.T - self.C
        self.e1 = (t - self.n * t.dot(self.n)).normalized()
        self.e2 = self.n.cross(self.e1)
        k = self.K - self.C
        self.phiK = math.atan2(k.dot(self.e2), k.dot(self.e1))
        if self.phiK < 0:
            self.e2 = -self.e2
            self.phiK = -self.phiK

    def X(self, th, ph, r=None):
        r = self.R if r is None else r
        return self.C + (self.n * math.cos(th) + (self.e1 * math.cos(ph) + self.e2 * math.sin(ph)) * math.sin(th)) * r

    def thmax(self, ph):
        """Polar angle where the meridian at azimuth ph meets the centre plane v = 0 (tabulated, linear between)."""
        tab = self.__dict__.get("_tab")
        if tab is None:
            tab = self._tab = [self.thmax_exact(self.phiK * i / 160) for i in range(161)]
        x = max(0.0, min(160.0, ph / self.phiK * 160)) if self.phiK > 0 else 0.0
        i = min(159, int(x))
        return tab[i] + (tab[i + 1] - tab[i]) * (x - i)

    def thmax_exact(self, ph):
        f = lambda th: self.X(th, ph).y * self.side
        lo, hi, prev = 0.0, None, f(0.0)
        for i in range(1, 400):
            th = math.pi * i / 400
            if f(th) <= 0:
                lo, hi = math.pi * (i - 1) / 400, th
                break
        if hi is None:
            return math.pi * 0.9
        for _ in range(40):
            mid = (lo + hi) / 2
            if f(mid) > 0:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    def covers(self, p, depth=12.0, margin=0.0):
        """True when p lies under this half shell (inside its sphere, within its patch, at most `depth` m under it).
        margin: metres to stay inside the leading and back edges (the glass walls are set back from the edge beams)."""
        if p.y * self.side < -0.01:
            return False
        d = p - self.C
        L = d.length
        if L > self.R or L < self.R - depth:
            return False
        u = d / L
        c = u.dot(self.n)
        th = math.acos(max(-1.0, min(1.0, c)))
        q = u - self.n * c
        if q.length < 1e-9:
            return True
        ph = math.atan2(q.dot(self.e2), q.dot(self.e1))
        dm = margin / max(self.R * math.sin(th), 1e-6)
        if ph < dm - 1e-4 or ph > self.phiK - dm + 1e-4:
            return False
        return th <= self.thmax(ph) + 1e-4


class Side:
    """A side shell: the spherical triangle (sphere radius R, Lewis: "Side shells (D) are spherical triangles which link
    main and louvre shells ... each shell forms part of the surface of the same sphere") through the pedestals of two
    neighbouring main shells and the point where the front shell's back edge goes under the next shell (or their
    shared back corner). It bulges out and up, like the main shells."""

    def __init__(self, a, b, c, side, R_):
        self.R, self.side = R_, side
        self.V = [a, b, c]
        ab, ac = b - a, c - a
        n = ab.cross(ac)
        cc = a + (n.cross(ab) * ac.dot(ac) + ac.cross(n) * ab.dot(ab)) / (2 * n.dot(n))       # circumcentre
        rc2 = (a - cc).dot(a - cc)
        t = math.sqrt(max(R_ * R_ - rc2, 1.0))
        nn = n.normalized()
        out = Vector((0.0, float(side), 0.6)).normalized()
        g = (a + b + c) / 3
        C1, C2 = cc + nn * t, cc - nn * t
        self.C = C1 if (g - C1).dot(out) > (g - C2).dot(out) else C2
        self.U = [(q - self.C).normalized() for q in self.V]
        self.E = []
        for i in range(3):
            e = self.U[i].cross(self.U[(i + 1) % 3]).normalized()
            if e.dot(self.U[(i + 2) % 3]) < 0:
                e = -e
            self.E.append(e)

    def X(self, w, r=None):
        """Point at barycentric weights w on the sphere (radius r)."""
        q = self.U[0] * w[0] + self.U[1] * w[1] + self.U[2] * w[2]
        return self.C + q.normalized() * (self.R if r is None else r)

    def covers(self, p, depth=12.0, margin=0.0):
        if p.y * self.side < -0.01:
            return False
        d = p - self.C
        L = d.length
        if L > self.R or L < self.R - depth:
            return False
        u = d / L
        sm = math.sin(min(margin, 0.8) / self.R)          # side shells are narrow: keep the glass close under them
        return all(u.dot(e) >= sm - 1e-6 for e in self.E)


def side_mesh(bm, sd, hall, n=14):
    """Outer tiles, inner concrete and the three rims of a side shell."""
    grid = {}
    for i in range(n + 1):
        for j in range(n + 1 - i):
            w = (1 - (i + j) / n, i / n, j / n)
            grid[(i, j)] = (bm.verts.new(hall(sd.X(w))), bm.verts.new(hall(sd.X(w, sd.R - TH))))
    flip = (sd.U[1] - sd.U[0]).cross(sd.U[2] - sd.U[0]).dot(sd.U[0]) < 0

    def tri(a, b, c, m, inner=False):
        vs = [grid[k][1 if inner else 0] for k in (a, b, c)]
        if flip != inner:
            vs = vs[::-1]
        try:
            bm.faces.new(vs).material_index = m
        except ValueError:
            pass
    for i in range(n):
        for j in range(n - i):
            m = MATTE if i % 4 == 0 else TILE              # matte lid joints, every fourth row
            tri((i, j), (i + 1, j), (i, j + 1), m)
            tri((i, j), (i + 1, j), (i, j + 1), UNDER, True)
            if j < n - i - 1:
                tri((i + 1, j), (i + 1, j + 1), (i, j + 1), m)
                tri((i + 1, j), (i + 1, j + 1), (i, j + 1), UNDER, True)
    edges = ([(0, j) for j in range(n + 1)], [(i, n - i) for i in range(n + 1)], [(i, 0) for i in range(n, -1, -1)])
    for e in edges:
        for k0, k1 in zip(e, e[1:]):
            vs = [grid[k0][0], grid[k1][0], grid[k1][1], grid[k0][1]]
            try:
                bm.faces.new(vs).material_index = RIM
            except ValueError:
                pass


def side_shells(halves, order):
    """The side shells of one hall, both halves: between each pair of neighbouring shells along the hall."""
    out = []
    for k in range(len(order) - 1):
        for si in (0, 1):
            a, b = halves[order[k]][si], halves[order[k + 1]][si]
            if a.face != b.face:                  # back to back (A3 / A4, R1 / R2): their shared back corner
                X = (a.K + b.K) / 2
            else:                                 # A1 under A2: where the front shell's back edge dives under the next
                X = a.K
                tm = a.thmax(a.phiK)
                for i in range(1, 81):
                    q = a.X(tm * i / 80, a.phiK)
                    if b.covers(q, depth=12.0):
                        X = q
                        break
            sdp = Side(a.P + Vector((0, 0, 0.6)), b.P + Vector((0, 0, 0.6)), X, a.side, a.R)
            out.append(sdp)
    return out


def _strip(bm, a, b, out, w, mat):
    """A thin flat line from a to b lying on a surface whose outward normal is `out`."""
    t = (b - a)
    n = t.cross(out)
    if n.length < 1e-6:
        return
    n = n.normalized() * (w / 2)
    vs = [bm.verts.new(p) for p in (a - n, b - n, b + n, a + n)]
    f = bm.faces.new(vs)
    f.material_index = mat
    f.normal_update()
    if f.normal.dot(out) < 0:
        f.normal_flip()


def shell_mesh(bm, rb, h, hall, clips, rib=math.radians(3.65)):
    """Outer tiled surface, inner concrete, the rims; the chevron lid joints and rib lines as thin strips on top; the
    concrete ribs fanning from the pedestal underneath and the edge beam along the leading edge. Faces whose centre lies
    under a shell in `clips` are left out (that shell covers them)."""
    nr = max(2, int(round(h.phiK / rib)))
    cuts = [0.0, 0.09, 0.5, 0.91, 1.0]                       # matte border, glossy body, matte border
    phis = [h.phiK * (r + c) / nr for r in range(nr) for c in cuts[:-1]] + [h.phiK]
    q_of = [c for r in range(nr) for c in range(4)]
    ths = [h.thmax(ph) for ph in phis]
    NT = 44
    t0 = 1.6 / h.R
    O, I = [], []
    for ph, tm in zip(phis, ths):
        col_o, col_i = [], []
        for j in range(NT + 1):
            th = t0 + (tm - t0) * j / NT
            po = h.X(th, ph)
            pi_ = h.X(th, ph, h.R - TH)
            if j == NT:
                pi_.y = 0.0
            col_o.append(po)
            col_i.append(pi_)
        O.append(col_o)
        I.append(col_i)
    vo = [[bm.verts.new(hall(p)) for p in col] for col in O]
    vi = [[bm.verts.new(hall(p)) for p in col] for col in I]
    keep = [[True] * NT for _ in range(len(phis) - 1)]
    for i in range(len(phis) - 1):
        for j in range(NT):
            c = (O[i][j] + O[i + 1][j + 1]) / 2
            if any(s.covers(c) for s in clips):
                keep[i][j] = False
    flip = h.side * (1 if h.e2.cross(h.e1).dot(h.n) > 0 else -1)

    def quad(a, b, c_, d, m, rev=False):
        vs = [a, b, c_, d]
        if rev:
            vs = vs[::-1]
        try:
            bm.faces.new(vs).material_index = m
        except ValueError:
            pass
    for i in range(len(phis) - 1):
        q = q_of[i]
        for j in range(NT):
            if not keep[i][j]:
                continue
            quad(vo[i][j], vo[i + 1][j], vo[i + 1][j + 1], vo[i][j + 1], MATTE if q in (0, 3) else TILE, rev=flip < 0)
            quad(vi[i][j], vi[i + 1][j], vi[i + 1][j + 1], vi[i][j + 1], UNDER, rev=flip > 0)
    last = len(phis) - 1
    for j in range(NT):
        if keep[0][j]:
            quad(vo[0][j], vo[0][j + 1], vi[0][j + 1], vi[0][j], RIM, rev=flip > 0)
        if keep[last - 1][j]:
            quad(vo[last][j], vo[last][j + 1], vi[last][j + 1], vi[last][j], RIM, rev=flip < 0)
    for i in range(last):
        if keep[i][0]:
            quad(vo[i][0], vo[i + 1][0], vi[i + 1][0], vi[i][0], CONC, rev=flip < 0)

    C = hall(h.C)
    hidden = lambda p: any(s.covers(p) for s in clips)

    def line(p, q, w, mat, lift=0.05):
        if hidden((p + q) / 2):
            return
        a, b = hall(h.C + (p - h.C) * ((h.R + lift) / h.R)), hall(h.C + (q - h.C) * ((h.R + lift) / h.R))
        _strip(bm, a, b, ((a + b) / 2 - C).normalized(), w, mat)
    lid = 2.6                                                # "13 segments ... 26 tile lids" on the 64 m rib
    for r in range(nr):
        pa, pm, pb = (h.phiK * (r + c) / nr for c in (0.0, 0.5, 1.0))
        # the chevron: each lid joint points up the shell in the middle of its rib
        arc = 4.0
        while True:
            A, M_, B = arc / h.R, (arc + 1.25) / h.R, arc / h.R
            if M_ > h.thmax(pm) - 0.004:
                break
            if A < h.thmax(pa) and B < h.thmax(pb):
                line(h.X(A, pa), h.X(M_, pm), 0.10, LINE)
                line(h.X(M_, pm), h.X(B, pb), 0.10, LINE)
            arc += lid
        # the rib's side joint on top, and its precast rib underneath
        tm = h.thmax(pa)
        n = 14
        for k in range(n):
            ta, tb = t0 + (tm - t0) * k / n, t0 + (tm - t0) * (k + 1) / n
            if r:
                line(h.X(ta, pa), h.X(tb, pa), 0.09, LINE, 0.055)
                a, b = h.X(ta, pa, h.R - TH - 0.18), h.X(tb, pa, h.R - TH - 0.18)
                if abs(a.y) > 0.5 and abs(b.y) > 0.5 and not (hidden((a + b) / 2) or hidden(a) or hidden(b)):
                    g = 0.25 + 0.75 * math.sin(ta + (tb - ta) / 2) / max(math.sin(tm), 0.1)
                    pf.beam(rb, hall(a), hall(b), 0.55 * g, 0.55, RIBS)
    # the edge beam: a broad pale concrete band along the leading edge, just inside it
    tm = h.thmax(0.0)
    n = 24
    for k in range(n):
        ta, tb = t0 + (tm - t0) * k / n, t0 + (tm - 0.012 - t0) * (k + 1) / n
        off = lambda t: min(0.75 / (h.R * max(math.sin(t), 0.05)), h.phiK * 0.2)
        a, b = h.X(ta, off(ta), h.R - TH - 0.25), h.X(tb, off(tb), h.R - TH - 0.25)
        if not hidden((a + b) / 2):
            pf.beam(rb, hall(a), hall(b), 1.25, 0.8, RIM)
        a, b = h.X(ta, off(ta) * 0.6), h.X(tb, off(tb) * 0.6)
        line(a, b, 0.9, RIM, 0.08)
    return O


def hall_xf(vh):
    return lambda p: to_world(p.x, p.y + vh, p.z)


def build(mp):
    import importlib, types, site_parts as sp, glasswalls as gw
    sp.L = gw.L = types.SimpleNamespace(**globals())
    M = mats()
    osm_poly = outline_uv()
    bm = bmesh.new()          # podium, steps, pedestals, plinths
    sb = bmesh.new()          # shells
    gb = bmesh.new()          # glass
    rb = bmesh.new()          # ribs and edge beams under the shells
    cb = bmesh.new()          # canopies (cantilevers)
    walk = bmesh.new()        # broadwalk, forecourt, sea wall
    world = lambda pts: [tuple(to_world(u, v, 0)[:2]) for u, v in pts]

    pf.extrude(bm, world(osm_poly), 0.10, Z_POD, GRANITE)       # it stands on the paving
    north_blocks(bm, osm_poly, world)

    # ---- the Monumental Steps: from the forecourt (u = -91.4) up to the podium (u = -74.6), v -48 .. 38
    u0, u1, va, vb = -91.4, -74.6, -48.2, 38.0
    fm = pf.simple_mat("soh_flight", (0.33, 0.20, 0.135), 0.85)
    p, q = to_world(u0, va, 0), to_world(u0, vb, 0)
    du = to_world(1, 0, 0) - to_world(0, 0, 0)
    if (q.y - p.y) * -du.x + (q.x - p.x) * du.y < 0:
        p, q = q, p
    pf.flight("soh_flight", (p.x, p.y), (q.x, q.y), 0.08, Z_POD, u1 - u0, 0.152, fm)

    tops = []
    for hname, H in HALLS.items():
        xf = hall_xf(H["vh"])
        halves = {nm: [Half(SHELLS[nm], sd, H["f"], H["ds"]) for sd in (1, -1)] for nm in H["shells"]}
        order = list(H["shells"])
        for k, nm in enumerate(order):
            clips = []
            if hname != "bennelong" and k + 1 < len(order) - 1:
                clips = halves[order[k + 1]]
            for h in halves[nm]:
                shell_mesh(sb, rb, h, xf, clips)
                p = h.P
                c = xf(Vector((p.x, p.y, (Z_POD + p.z + 1.2) / 2)))
                pf.cube(bm, c, (2.4, 2.4, p.z + 1.2 - Z_POD + 0.05), A, GRANITE)
                tops.append(h.T.z)
        ped = sorted(((halves[nm][0].P.x, halves[nm][0].P.z) for nm in order))

        def zb(s, ped=ped):
            if s <= ped[0][0]:
                return ped[0][1]
            for (s0, z0), (s1, z1) in zip(ped, ped[1:]):
                if s <= s1:
                    return z0 + (z1 - z0) * (s - s0) / (s1 - s0)
            return ped[-1][1]
        sides = side_shells(halves, order)
        for sdp in sides:
            side_mesh(sb, sdp, xf)
            side_base(bm, gb, sdp, xf, H["vh"])
        gw.walls(gb, cb, halves, order, xf, zb, H["vh"], sides)
    sp.podium(bm, cb, osm_poly)
    sp.broadwalk(walk, mp, osm_poly)
    sp.steps(bm, u0, u1, va, vb)
    sp.cliff_wall(walk)
    sp.furniture(walk, mp, osm_poly)
    sp.people(mp, u0, u1, va, vb)
    pf.mesh_obj("soh_podium", bm, M, smooth=False)
    pf.mesh_obj("soh_shells", sb, M, smooth=True)
    pf.mesh_obj("soh_glass", gb, M, smooth=False)
    pf.mesh_obj("soh_broadwalk", walk, M, smooth=False)
    for nm, mesh in (("soh_ribs", rb), ("soh_canopies", cb)):
        o = pf.mesh_obj(nm, mesh, M, smooth=False)
        if o is not None:
            o["pf_cantilever"] = 1
    return {"height": max(tops), "measures": {"height_above_sea": max(tops) + 3.0}}


def under_z(halves_all, s, v):
    """Height of the lowest shell underside over (s, v) in hall coordinates, or None."""
    best = None
    for h in halves_all:
        if v * h.side < -0.01:
            continue
        r = h.R - TH
        dd = r * r - (s - h.C.x) ** 2 - (v - h.C.y) ** 2
        if dd <= 0:
            continue
        z = h.C.z + math.sqrt(dd)
        p = Vector((s, v, h.C.z + math.sqrt(max(h.R * h.R - (s - h.C.x) ** 2 - (v - h.C.y) ** 2, 0))))
        if h.covers(p, depth=0.5):
            best = z if best is None else min(best, z)
    return best


def _clip(poly, a, b, c):
    """Sutherland-Hodgman: the part of poly where a*u + b*v >= c."""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        fp, fq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if fp >= 0:
            out.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _hull(pts):
    """Convex hull (monotone chain), counter-clockwise."""
    p = sorted(set(pts))
    if len(p) < 3:
        return p
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for q in p:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(p):
        while len(hi) >= 2 and cr(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    return lo[:-1] + hi[:-1]


def _inset(poly, d):
    """Inset by d metres: the polygon clipped by every edge's line moved d inward (exact for a convex lobe, a little
    smaller where it is concave, never self-crossing; a miter offset spiked at the short clipped edges)."""
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    sg = 1.0 if area > 0 else -1.0
    out = list(poly)
    for i in range(n):
        (ua, va), (ub, vb) = poly[i], poly[(i + 1) % n]
        L = math.hypot(ub - ua, vb - va)
        if L < 0.5:
            continue
        nu, nv = -sg * (vb - va) / L, sg * (ub - ua) / L          # inward normal
        out = _clip(out, nu, nv, nu * ua + nv * va + d)
        if len(out) < 3:
            return []
    return out


BLOCKS = []                                   # (tier outline in (u, v), its top): north_blocks() fills it


def _inside(poly, u, v):
    c = False
    for i in range(len(poly)):
        (u1, v1), (u2, v2) = poly[i], poly[i - 1]
        if (v1 > v) != (v2 > v) and u < (u2 - u1) * (v - v1) / (v2 - v1) + u1:
            c = not c
    return c


def _block_top(u, v):
    """Top of the highest north-block tier at (u, v), or Z_POD."""
    t = Z_POD
    for poly, top in BLOCKS:
        if top > t and _inside(poly, u, v):
            t = top
    return t


def north_blocks(bm, poly, world):
    """The raised north ends of the podium under each hall's harbour mouth, in tiers (cc_38 west elevation, left end:
    the podium top steps up from the broadwalk level 10 m to 13.5 m about 1.5 m in from the edge and to 17.1 m about
    4 m in; the flat top runs from the north tip back to s = 74 m, where the hall plinth starts to slope down).
    The Joan Sutherland Theatre's block is the same, scaled with its hall (MEASURE.md)."""
    BLOCKS.clear()
    for vsign, u0, top in ((-1, 74.0, 17.1), (1, PIVOT + 0.9 * (74.0 - PIVOT) - 5.0, Z_POD + 0.9 * (17.1 - Z_POD))):
        part = _clip(_clip(poly, 1.0, 0.0, u0), 0.0, float(vsign), 1.0)
        # keep the points of the clipped lobe in order and drop near-duplicates (short OSM edges spike a miter)
        clean = []
        for q in part:
            if not clean or math.hypot(q[0] - clean[-1][0], q[1] - clean[-1][1]) > 1.2:
                clean.append(q)
        if len(clean) < 3:
            continue
        mid = Z_POD + (top - Z_POD) * 0.5
        for d, z0, z1 in ((1.5, Z_POD - 0.05, mid), (4.0, mid - 0.05, top)):
            tier = _inset(_hull(clean), d)
            if len(tier) < 3:
                continue
            BLOCKS.append((tier, z1))
            pf.extrude(bm, world(tier), z0, z1, GRANITE)


def side_base(bm, gb, sd, xf, vh, n=16):
    """Under a side shell's lower edge, between its two pedestals: a granite sill and bronze glass up to the shell, so no
    gap with a ragged back shows under the shell (cc_38: the plinth and its windows meet the shells)."""
    pts = [sd.X((1 - i / n, i / n, 0.0), sd.R - 0.5 * TH) for i in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        fa = max(Z_POD, _block_top(a.x, a.y + vh)) - 0.05
        fb = max(Z_POD, _block_top(b.x, b.y + vh)) - 0.05
        if a.z - fa < 0.15 and b.z - fb < 0.15:
            continue
        a_z, b_z = max(a.z, fa), max(b.z, fb)
        ma, mb = fa + 0.6 * (a_z - fa), fb + 0.6 * (b_z - fb)
        for z0a, z0b, z1a, z1b, mat, mesh in ((fa, fb, ma, mb, GRANITE, bm), (ma, mb, a_z, b_z, GLASS, gb)):
            q = [xf(Vector((a.x, a.y, z0a))), xf(Vector((b.x, b.y, z0b))), xf(Vector((b.x, b.y, z1b))), xf(Vector((a.x, a.y, z1a)))]
            mesh.faces.new([mesh.verts.new(p) for p in q]).material_index = mat


def _ball(bm, c, r, mat):
    """A small octagonal globe."""
    rings = [(math.cos(a) * r, math.sin(a) * r) for a in (-math.pi / 2 + math.pi * i / 4 for i in range(5))]
    vs = [[bm.verts.new(c + Vector((w * math.cos(k * math.pi / 4), w * math.sin(k * math.pi / 4), z))) for k in range(8)]
          if 0 < i < 4 else [bm.verts.new(c + Vector((0, 0, z)))] for i, (w, z) in enumerate(rings)]
    for i in range(4):
        for k in range(8):
            a, b = vs[i], vs[i + 1]
            q = [a[k % len(a)], a[(k + 1) % len(a)], b[(k + 1) % len(b)], b[k % len(b)]]
            q = [x for n_, x in enumerate(q) if x not in q[:n_]]
            bm.faces.new(q).material_index = mat


