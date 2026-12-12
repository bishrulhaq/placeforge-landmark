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
import bmesh, json, math, os
from mathutils import Vector
import pf_core as pf

HERE = os.path.dirname(os.path.abspath(__file__))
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

KEEP_OUT = []                                 # place.json landmark.clear_rects holds the plot


def to_world(u, v, z):
    return Vector((u * math.sin(A) + v * math.cos(A), u * math.cos(A) - v * math.sin(A), z))


def outline_uv():
    """The OSM outline of the building in the (u, v) frame."""
    osm = json.load(open(os.path.join(HERE, "map", "osm.json")))
    b = next(b for b in osm["buildings"] if b.get("name") == "Sydney Opera House")
    return [(x * math.sin(A) + y * math.cos(A), x * math.cos(A) - y * math.sin(A)) for x, y in b["p"]]


# ---- materials ------------------------------------------------------------------------------------------------------
TILE, MATTE, RIM, UNDER, GRANITE, GLASS, CONC, STEP, DARK, BRONZE, PAVE = range(11)


def mats():
    m = [pf.simple_mat("soh_tile_gloss", (0.88, 0.86, 0.79), 0.22),        # glossy white tiles (sRGB about 236, 231, 218)
         pf.simple_mat("soh_tile_matte", (0.78, 0.74, 0.64), 0.55),        # matte cream tiles: the chevron lines
         pf.simple_mat("soh_shell_edge", (0.74, 0.71, 0.64), 0.5),         # the edge beams
         pf.simple_mat("soh_shell_under", (0.50, 0.44, 0.35), 0.8),        # underside: precast concrete ribs
         pf.simple_mat("soh_granite", (0.52, 0.33, 0.24), 0.75, bump=0.05),  # pink Tarana granite aggregate panels
         pf.simple_mat("soh_foyer_bronze", (0.040, 0.030, 0.022), 0.22, 0.5),  # bronze-tinted glass walls, in shade under the shells (cc_17, cc_38: near black)
         pf.simple_mat("soh_concrete", (0.62, 0.57, 0.50), 0.7),           # pedestals
         pf.simple_mat("soh_steps", (0.55, 0.38, 0.28), 0.8),              # granite steps
         pf.simple_mat("soh_shadow_band", (0.10, 0.07, 0.05), 0.4, 0.3),   # recessed glazed bands in the podium
         pf.simple_mat("soh_bronze", (0.22, 0.10, 0.05), 0.45, 0.6),       # bronze-clad canopies at the foot of the north glass walls
         pf.simple_mat("paver", (0.66, 0.58, 0.50), 0.8)]                  # forecourt granite setts (cc_20: pale pink-grey fans); "paver" gets the page's paving pattern
    g = m[GLASS]
    b = next(n for n in g.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Color"].default_value = (1.0, 0.70, 0.38, 1.0)       # warm foyer light after dark
    b.inputs["Emission Strength"].default_value = 0.0
    pf.viewer_emission(g, (1.0, 0.55, 0.22), 0.8)                          # lit foyers behind the glass after dark (cc_06)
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


def shell_mesh(bm, h, hall, clips, rib=math.radians(3.65)):
    """Outer tiled surface (chevron lids), inner underside, the edge beam along the leading edge, closed at the back edge
    and at the pedestal. Faces whose centre lies under a shell in `clips` are left out (that shell covers them)."""
    nr = max(2, int(round(h.phiK / rib)))
    cuts = [0.0, 0.07, 0.3, 0.5, 0.7, 0.93, 1.0]              # across each rib: matte border, glossy body, matte border
    phis = [h.phiK * (r + c) / nr for r in range(nr) for c in cuts[:-1]] + [h.phiK]
    q_of = [c for r in range(nr) for c in range(6)]
    ths = [h.thmax(ph) for ph in phis]
    NT = 90
    t0 = 1.6 / h.R                                            # start 1.6 m from the pole: the pedestal block fills it
    lid = 2.6                                                 # tile lid length along a rib, m ("13 segments ... 26 tile lids" on the 64 m rib)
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
    W = lambda p: hall(p)
    vo = [[bm.verts.new(W(p)) for p in col] for col in O]
    vi = [[bm.verts.new(W(p)) for p in col] for col in I]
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
            th = t0 + (ths[i] - t0) * (j + 0.5) / NT
            arc = th * h.R
            frac = abs(((cuts[q] + cuts[q + 1]) / 2) - 0.5) * 2          # 0 at the rib's centre, 1 at its sides
            band = (arc - frac * lid * 0.55) % lid                         # chevron: the lid joint bends back at the sides
            m = MATTE if q in (0, 5) or band < lid * 0.09 else TILE
            out = (vo[i][j], vo[i + 1][j], vo[i + 1][j + 1], vo[i][j + 1])
            inn = (vi[i][j], vi[i + 1][j], vi[i + 1][j + 1], vi[i][j + 1])
            quad(*out, m, rev=flip < 0)
            quad(*inn, UNDER, rev=flip > 0)
    # leading edge beam (i = 0) and back edge (i = last), pedestal end (j = 0), where kept
    last = len(phis) - 1
    for j in range(NT):
        if keep[0][j]:
            quad(vo[0][j], vo[0][j + 1], vi[0][j + 1], vi[0][j], RIM, rev=flip > 0)
        if keep[last - 1][j]:
            quad(vo[last][j], vo[last][j + 1], vi[last][j + 1], vi[last][j], RIM, rev=flip < 0)
    for i in range(last):
        if keep[i][0]:
            quad(vo[i][0], vo[i + 1][0], vi[i + 1][0], vi[i][0], CONC, rev=flip < 0)
    return O


def hall_xf(vh):
    return lambda p: to_world(p.x, p.y + vh, p.z)


def build(mp):
    M = mats()
    osm_poly = outline_uv()
    bm = bmesh.new()          # podium, steps, pedestals, plinths
    sb = bmesh.new()          # shells
    gb = bmesh.new()          # glass
    cb = bmesh.new()          # bronze canopies (cantilevers)
    world = lambda pts: [tuple(to_world(u, v, 0)[:2]) for u, v in pts]

    # ---- podium: the mapped outline, up to the podium top ---------------------------------------------------------
    pf.extrude(bm, world(osm_poly), -0.3, Z_POD, GRANITE)
    podium_bands(bm, osm_poly)
    north_blocks(bm, osm_poly, world)

    # ---- the Monumental Steps: from the forecourt (u = -91.4) up to the podium (u = -74.6), v -48 .. 38 ---------------
    # mapped as treads (OSM areas, plaza) between u -91.4 and -75.1; 10 m rise over 16.8 m: 36 steps of 0.278 x 0.467 m
    n_st = 36
    u0, u1, va, vb = -91.4, -74.6, -48.2, 38.0
    # one closed solid: the stepped profile in (u, z) pulled across v (separate slabs read as loose parts)
    prof = [(u0, -0.3)]
    for k in range(n_st):
        ua, ub, z1 = u0 + (u1 - u0) * k / n_st, u0 + (u1 - u0) * (k + 1) / n_st, Z_POD * (k + 1) / n_st
        prof += [(ua, z1), (ub, z1)]
    prof.append((u1, -0.3))
    du = to_world(1, 0, 0) - to_world(0, 0, 0)
    dv = to_world(0, 1, 0) - to_world(0, 0, 0)
    SA = [bm.verts.new(to_world(u, va, z)) for u, z in prof]
    SB = [bm.verts.new(to_world(u, vb, z)) for u, z in prof]
    npf = len(prof)
    for i in range(npf):
        j = (i + 1) % npf
        f = bm.faces.new((SA[i], SA[j], SB[j], SB[i]))
        f.material_index = STEP
        f.normal_update()
        (pu, pz), (qu, qz) = prof[i], prof[j]
        out = du * (-(qz - pz)) + Vector((0, 0, qu - pu))       # clockwise profile: outward is (-dz, du)
        if f.normal.dot(out) < 0:
            f.normal_flip()
    for vs, o in ((SA, -dv), (SB, dv)):
        f = bm.faces.new(vs)
        f.material_index = STEP
        f.normal_update()
        if f.normal.dot(o) < 0:
            f.normal_flip()

    # ---- halls ------------------------------------------------------------------------------------------------------
    tops = []
    for hname, H in HALLS.items():
        xf = hall_xf(H["vh"])
        halves = {nm: [Half(SHELLS[nm], sd, H["f"], H["ds"]) for sd in (1, -1)] for nm in H["shells"]}
        order = list(H["shells"])
        for k, nm in enumerate(order):
            clips = []
            if hname != "bennelong" and k + 1 < len(order) - 1:       # A1 under A2, A2 under A3: cut where covered
                clips = halves[order[k + 1]]
            for h in halves[nm]:
                shell_mesh(sb, h, xf, clips)
                # pedestal block: from the podium (or the hall plinth) up to the pole
                p = h.P
                for zz in range(1):
                    c = xf(Vector((p.x, p.y, (Z_POD + p.z + 1.2) / 2)))
                    pf.cube(bm, c, (2.4, 2.4, p.z + 1.2 - Z_POD + 0.05), A, GRANITE)   # clad like the hall plinth it stands in
                tops.append(h.T.z)
        # hall plinth: the granite walls round each hall, from the podium up to the pedestals (sloped like cc_38)
        ped = sorted(((halves[nm][0].P.x, halves[nm][0].P.z) for nm in order))
        def zb(s):
            if s <= ped[0][0]:
                return ped[0][1]
            for (s0, z0), (s1, z1) in zip(ped, ped[1:]):
                if s <= s1:
                    return z0 + (z1 - z0) * (s - s0) / (s1 - s0)
            return ped[-1][1]
        sides = side_shells(halves, order)
        for sdp in sides:
            side_mesh(sb, sdp, xf)
        # the hall under its shells: glass from the plinth up to the shell undersides, set back from the edge beams
        ntop = {"concert": 17.1, "joan": Z_POD + 0.9 * (17.1 - Z_POD)}.get(hname)     # north_blocks() tops
        infill(gb, halves, order, xf, zb, extra=sides, cb=cb, ntop=ntop, vh=H["vh"])
    forecourt(bm, mp, osm_poly)
    pf.mesh_obj("soh_podium", bm, M, smooth=False)
    pf.mesh_obj("soh_shells", sb, M, smooth=True)
    pf.mesh_obj("soh_glass", gb, M, smooth=False)
    co = pf.mesh_obj("soh_canopies", cb, M, smooth=False)
    if co is not None:
        co["pf_cantilever"] = 1
    # the model's ground (z = 0) is 3 m above sea level (RESEARCH.md), so the published 67 m above sea is z = 64.0
    return {"height": max(tops), "measures": {"height_above_sea": max(tops) + 3.0}}


def podium_bands(bm, poly, bands=((3.9, 4.2), (6.6, 7.0))):
    """The dark recessed lines along the podium walls (cc_38: rows about 800 and 780, z = 4.1 and 6.8 m), 0.06 m proud
    of the wall. Not on the south face: the Monumental Steps cover it."""
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n)) / 2
    sg = 1.0 if area > 0 else -1.0
    for i in range(n):
        (ua, va), (ub, vb) = poly[i], poly[(i + 1) % n]
        L = math.hypot(ub - ua, vb - va)
        if L < 0.5 or max(ua, ub) < -73.5:
            continue
        nu, nv = sg * (vb - va) / L * 0.06, -sg * (ub - ua) / L * 0.06      # outward (u, v) normal, 6 cm
        for z0, z1 in bands:
            a0, b0 = [bm.verts.new(to_world(u, v, z0)) for u, v in ((ua - nu, va - nv), (ub - nu, vb - nv))]
            a1, b1 = [bm.verts.new(to_world(u, v, z1)) for u, v in ((ua - nu, va - nv), (ub - nu, vb - nv))]
            c0, d0 = [bm.verts.new(to_world(u, v, z0)) for u, v in ((ua + nu, va + nv), (ub + nu, vb + nv))]
            c1, d1 = [bm.verts.new(to_world(u, v, z1)) for u, v in ((ua + nu, va + nv), (ub + nu, vb + nv))]
            for f in ((c0, d0, d1, c1), (a1, c1, d1, b1), (a0, b0, d0, c0)):     # front, top, bottom: a strip keyed 6 cm into the wall
                bm.faces.new(f).material_index = DARK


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


def curtain(gb, bm, halves, order, xf, zb):
    """Glass under the shells: along the leading edge of the front shell (the mouth), the back shell (the south
    mouth) and along both sides between the pedestals. Each wall runs from the plinth up to the shell's underside."""
    allh = [h for nm in order for h in halves[nm]]
    for sd in (0, 1):
        f0, b0 = halves[order[0]][sd], halves[order[-1]][sd]
        path = []
        for h in (f0,):                       # front mouth: tip -> pedestal along the leading edge, 1.4 m inside
            n = 24
            for i in range(n + 1):
                th = h.thmax(0.0) * (1 - i / n)
                th = max(th, 2.0 / h.R)
                p = h.X(th, 0.04)
                path.append(Vector((p.x - 1.4 * h.face, p.y * 0.97, 0)))
        for nm in order[1:-1]:
            P = halves[nm][sd].P
            path.append(Vector((P.x, P.y * 0.96, 0)))
        h = b0
        n = 24
        for i in range(n + 1):
            th = h.thmax(0.0) * i / n
            th = max(th, 2.0 / h.R)
            p = h.X(th, 0.04)
            path.append(Vector((p.x - 1.4 * h.face, p.y * 0.97, 0)))
        # walk the path in 1.5 m steps; top = shell underside (or carried over from the last covered point)
        pts = []
        for a, b in zip(path, path[1:]):
            L = (b - a).length
            k = max(1, int(L / 1.5))
            for i in range(k):
                pts.append(a + (b - a) * (i / k))
        pts.append(path[-1])
        tops = [under_z(allh, p.x, p.y) for p in pts]
        last = None
        for i, t in enumerate(tops):
            if t is None:
                tops[i] = last
            else:
                last = t
        for i in range(len(tops) - 1, -1, -1):
            if tops[i] is None:
                tops[i] = tops[i + 1] if i + 1 < len(tops) else zb(pts[i].x) + 3
        for a, b, ta, tb in zip(pts, pts[1:], tops, tops[1:]):
            za, zb_ = zb(a.x) - 0.3, zb(b.x) - 0.3
            ta, tb = max(ta - 0.25, za + 0.5), max(tb - 0.25, zb_ + 0.5)
            vs = [xf(Vector((a.x, a.y, za))), xf(Vector((b.x, b.y, zb_))), xf(Vector((b.x, b.y, tb))), xf(Vector((a.x, a.y, ta)))]
            gb.faces.new([gb.verts.new(v) for v in vs]).material_index = GLASS
        # plinth under the curtain: granite, from the podium top to the pedestal line
        for a, b in zip(pts, pts[1:]):
            za, zb_ = zb(a.x), zb(b.x)
            if max(za, zb_) <= Z_POD + 0.05:
                continue
            vs = [xf(Vector((a.x, a.y, Z_POD - 0.05))), xf(Vector((b.x, b.y, Z_POD - 0.05))), xf(Vector((b.x, b.y, zb_))), xf(Vector((a.x, a.y, za)))]
            bm.faces.new([bm.verts.new(v) for v in vs]).material_index = GRANITE



def _cover_z(allh, s, v, margin):
    """Underside height (0.25 m under it) of the lowest shell over (s, v), counting only points at least `margin` m
    inside a shell's leading and back edges; None where no shell covers."""
    best = None
    for h in allh:
        if v * h.side < -0.01:
            continue
        d2 = h.R * h.R - (s - h.C.x) ** 2 - (v - h.C.y) ** 2
        if d2 <= 0:
            continue
        if h.covers(Vector((s, v, h.C.z + math.sqrt(d2))), depth=0.5, margin=margin):
            ri = h.R - TH
            z = h.C.z + math.sqrt(max(ri * ri - (s - h.C.x) ** 2 - (v - h.C.y) ** 2, 0.0)) - 0.25
            best = z if best is None else min(best, z)
    return best


def infill(gb, halves, order, xf, zb, margin=3.0, dang=1.5, extra=(), cb=None, front_deg=38.0, ntop=None, vh=0.0):
    """The glass walls under a hall's shells. The outline of the area the shells cover (kept `margin` m inside their
    leading and back edges, so the glass sits back under the edge beams as on cc_17 and cc_38) is traced by rays from
    the hall's middle; a wall stands on that outline from the podium to the shell underside: granite up to the hall
    plinth line (zb), bronze glass above it. The two sides are mirror images (Lewis: each shell is "two half-shells
    symmetrical about the central axis of the hall")."""
    allh = [h for nm in order for h in halves[nm]]
    sc = sum(h.P.x for h in allh) / len(allh)
    ss = [p for h in allh for p in (h.P.x, h.T.x, h.K.x)]
    W = max(abs(h.P.y) for h in allh) + 2.0
    allh = allh + list(extra)
    # the covered area on a 0.5 m grid (one side, mirrored), its outer boundary traced cell by cell, then smoothed
    g = 0.5
    s0 = min(ss) - 4.0
    ns, nv = int((max(ss) + 4.0 - s0) / g) + 1, int(W / g) + 1
    cov = [[_cover_z(allh, s0 + i * g, j * g, margin) is not None for j in range(nv)] for i in range(ns)]
    # close small gaps (two cells) so the hall is one region: dilate, then erode
    def grow(c, val):
        out = [row[:] for row in c]
        for i in range(ns):
            for j in range(nv):
                if c[i][j] != val:
                    for di in (-1, 0, 1):
                        for dj in (-1, 0, 1):
                            ii, jj = i + di, abs(j + dj)
                            if 0 <= ii < ns and jj < nv and c[ii][jj] == val:
                                out[i][j] = val
        return out
    for val in (True, True, True, False, False, False):
        cov = grow(cov, val)
    M = lambda i, j: 0 <= i < ns and abs(j) < nv and cov[i][abs(j)]
    start = None
    for i in range(ns):
        if M(i, 0):
            start = (i, 0)
            break
    if start is None:
        return
    nb = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
    cells, cur, back = [start], start, 0                # Moore neighbour tracing, entering from the -s side
    for _ in range(20000):
        for k in range(8):
            d = (back + 1 + k) % 8
            q = (cur[0] + nb[d][0], cur[1] + nb[d][1])
            if M(*q):
                back = (d + 4) % 8
                cur = q
                break
        else:
            break
        if cur == start:
            break
        cells.append(cur)
    raw = [(s0 + i * g, j * g) for i, j in cells]
    n = len(raw)
    sm = [(sum(raw[(i + k) % n][0] for k in range(-3, 4)) / 7, sum(raw[(i + k) % n][1] for k in range(-3, 4)) / 7) for i in range(n)]
    loop, acc = [sm[0]], 0.0                           # resample at 1 m
    for i in range(1, n + 1):
        p0, p1 = sm[i - 1], sm[i % n]
        acc += math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if acc >= 1.0:
            loop.append(p1)
            acc = 0.0
    # front (harbour) mouth: the outline's points ahead of the hall's middle, within front_deg of the axis
    angs = [abs(math.degrees(math.atan2(v, s_ - sc))) for s_, v in loop]
    tops = []
    for i, (s_, v) in enumerate(loop):
        t = None
        dl = math.hypot(s_ - sc, v) or 1.0
        for k in range(0, 17):                       # the closed and smoothed outline can lie just outside: move it in
            r = 0.05 + 0.25 * k
            q = (s_ - (s_ - sc) / dl * r, v - v / dl * r)
            t = _cover_z(allh, q[0], q[1], 0.0)
            if t is not None:
                loop[i] = q
                break
        tops.append(t if t is not None else zb(s_) + 0.5)
    # 0.25 m steps, each with the top of the shell right above it: a top interpolated across two shells cuts through them
    fl, ft = [], []
    for i in range(len(loop)):
        (sa, va), (sb, vb) = loop[i], loop[(i + 1) % len(loop)]
        ta, tb = tops[i], tops[(i + 1) % len(loop)]
        for j in range(4):
            q = (sa + (sb - sa) * j / 4, va + (vb - va) * j / 4)
            t = ta if j == 0 else _cover_z(allh, q[0], q[1], 0.0)
            fl.append(q)
            ft.append(min(ta, tb) if t is None else t)
    for i in range(len(fl)):
        (sa, va), (sb, vb) = fl[i], fl[(i + 1) % len(fl)]
        if math.hypot(sb - sa, vb - va) < 1e-3:
            continue
        ta, tb = ft[i], ft[(i + 1) % len(fl)]
        ba = max(Z_POD, _block_top(sa, va + vh), _block_top(sb, vb + vh),
                 _block_top((sa + sb) / 2, (va + vb) / 2 + vh))          # stand on a north block, flat across a tier edge
        bb = ba
        za, zb_ = max(min(zb(sa), ta), ba), max(min(zb(sb), tb), bb)                          # granite never above the shell
        for (z0a, z0b, z1a, z1b, m) in ((ba, bb, za, zb_, GRANITE), (za, zb_, ta, tb, GLASS)):
            if min(z1a - z0a, z1b - z0b) < 0.05:
                continue
            vs = [xf(Vector((sa, va, z0a))), xf(Vector((sb, vb, z0b))), xf(Vector((sb, vb, z1b))), xf(Vector((sa, va, z1a)))]
            f = gb.faces.new([gb.verts.new(q) for q in vs])
            f.material_index = m
    # bronze canopies at the foot of the north (harbour) glass walls: cc_17, cc_38 (sloped, about 3.5 m out)
    if cb is not None:
        for i in range(len(loop) - 1):
            if angs[i] > front_deg or angs[i + 1] > front_deg:
                continue
            q = []
            for k in (i, i + 1):
                s_, v = loop[k]
                a = math.radians(angs[k]) * (1 if v >= 0 else -1)      # outward, away from the hall's middle
                z0 = max(zb(s_) + 0.4, (ntop or 0.0) + 1.65)    # clear of the north podium block under it
                q.append((Vector((s_, v, z0)), Vector((s_ + 3.5 * math.cos(a), v + 3.5 * math.sin(a), z0 - 1.4))))
            vs = [xf(q[0][0]), xf(q[0][1]), xf(q[1][1]), xf(q[1][0])]
            cb.faces.new([cb.verts.new(p) for p in vs]).material_index = BRONZE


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


def forecourt(bm, mp, poly, cell=3.0):
    """The Opera House forecourt south of the Monumental Steps: paved in granite setts (cc_20). The map has no area
    for it (a car park loop runs under it), so the ground there would read as lawn. 3 m cells on the ground, 5 cm up,
    from the foot of the steps (u = -91.4) 55 m south, between the Circular Quay promenade and the garden wall
    (v -52 to 42); cells over water are left out."""
    for i in range(int(55 / cell)):
        u0 = -91.8 - (i + 1) * cell                      # 0.4 m clear of the bottom step (no shared faces)
        for j in range(int(94 / cell)):
            v0 = -52.0 + j * cell
            if any(_inside(poly, u0 + a, v0 + b) for a in (-0.5, 0, cell / 2, cell, cell + 0.5)
                   for b in (-0.5, 0, cell / 2, cell, cell + 0.5)) or \
                    any(u0 - 0.5 <= pu <= u0 + cell + 0.5 and v0 - 0.5 <= pv <= v0 + cell + 0.5 for pu, pv in poly):
                continue                                  # the building's own outline (box office end) stands there
            c = to_world(u0 + cell / 2, v0 + cell / 2, 0)
            if mp is not None and hasattr(mp, "in_water") and mp.in_water(c.x, c.y):
                continue
            q = [to_world(u, v, 0) for u, v in ((u0, v0), (u0 + cell, v0), (u0 + cell, v0 + cell), (u0, v0 + cell))]
            vs = [bm.verts.new((p.x, p.y, pf.gz(p.x, p.y) + 0.05)) for p in q]
            f = bm.faces.new(vs)
            f.material_index = PAVE
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
