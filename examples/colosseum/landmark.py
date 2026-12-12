"""The Colosseum (Flavian Amphitheatre), Rome, as it stands today.

Frame: metres, +x east, +y north, +z up, origin at the map pin. The building is drawn in its own frame (u along the
major axis toward the east-south-east, v toward the north-north-east) and turned onto the map: the ellipse fitted to
the OpenStreetMap outline gives the centre (CX, CY) and the bearing of the major axis (BRG). The OSM outline itself
is about 9 % too small (it was traced along the inner ring on the south), so the sizes come from the sources below.

Everything is placed by two numbers: the bay coordinate x (0 .. 80, one per arch; bay 0 is centred on the east end of
the major axis, bay 20 on the north end of the minor axis) and the depth d (metres inward from the outer face of the
outer wall; the arena edge is d = 51, because 94 - 51 = 43 and 78 - 51 = 27, the arena's half axes).

Sources (full quotes in RESEARCH.md):
  PA  = Platner and Ashby, A Topographical Dictionary of Ancient Rome (1929), "Amphitheatrum Flavium"
  WP  = English Wikipedia "Colosseum";  ITW = Italian Wikipedia "Colosseo"
Measurements off licensed photos: MEASURE.md.
"""
import bmesh, math, random
from mathutils import Vector
import pf_core as pf

CX, CY, BRG = -3.06, 1.05, 108.58     # ellipse fitted to the OSM outline (centre, bearing of the major axis)  [OSM]
A, B = 94.0, 78.0                     # "its main axis ... is 188 metres in length, and its minor axis 156"  [PA]
NB = 80                               # "There were eighty arches in the lower arcade"                          [PA]
KEEP_OUT = [(CX, CY, 106.0)]          # the building and its travertine pavement ring (place.json clear_rects too)

UX, UY = math.sin(math.radians(BRG)), math.cos(math.radians(BRG))

# ---- heights over the outside pavement (MEASURE.md: cc_12 strip, scaled to PA's arch heights and 48.50 m) ----------
STY = 0.5                             # stylobate, "raised two steps above a pavement of travertine"            [PA]
H = 48.5                              # "The outer wall, or facade, is 48.50 metres high"                       [PA]
# storey I: arches "7.05 metres high and 4.20 wide", entablature 2.35 m, an attic over it               [PA]
S1 = dict(z0=STY, z1=12.3, a=2.10, crown=STY + 7.05, ent=(8.3, 10.65), rc=0.48, sill=0.0)
# storey II: arches "only 6.45 metres high", entablature 2.10 m, attic 1.95 m                                 [PA]
S2 = dict(z0=12.3, z1=24.4, a=2.10, crown=12.3 + 6.45, ent=(19.4, 21.5), rc=0.43, sill=1.05)
# storey III: "its arches are 6.40 metres high", attic over it 2.10 m with small windows over every second arch  [PA]
S3 = dict(z0=24.4, z1=35.9, a=2.10, crown=24.4 + 6.40, ent=(31.5, 33.6), rc=0.40, sill=1.05)
UPPER = (35.9, H)                     # the solid top storey: flat Corinthian pilasters, a window in every second bay,
                                      # "three [consoles] between each pair of pilasters"                         [PA]
WALL = 2.7                            # pier depth: "the pillars between them are 2.40 metres wide and 2.70 deep" [PA]
R2F, R2T = 8.5, 2.4                   # second ring: outer face and thickness (OSM south outline sits at d = 8.5) [OSM, D]
R2H = 34.0                            # second ring top on the south (cc_12, cc_11)                               [D]
R3F, R3T, R3H = 15.4, 2.4, 12.3       # third wall "4.50 metres inside of this" [PA]; the visitor terrace on top  [D]
ARENA = 51.0                          # arena edge: "the major axis being 86 metres long and the minor 54"       [PA]
POD = 4.0                             # "the podium, a platform raised about 4 metres above the arena"           [PA]
PIT = -6.1                            # hypogeum floor: walls "from 5.50 to 6.08 metres high"                     [PA]
PAVE = 17.5                           # "This pavement is 17.50 metres wide"                                      [PA]
OUTER = range(4, 37)                  # surviving outer arches: "arches numbered XXIII to LIV" + the north axial bay [PA]
ARENA_Z = STY                         # the arena (and today's partial floor) at the ground floor level

TRAV, TRAVW, BRICK, HYPO, RECESS, GLOW, DECK, PAVEM, GREY, RUST, EARTH, MARBLE, RUIN, TRAV2, TRAV3, POCK, DIRT, BRICK2 = range(18)
EPS = 0.003
J = 0.005                             # joint between bays, in bays (about 3 cm each side): each bay is its own closed solid


def mats():
    m = [pf.simple_mat("col_travertine", (0.62, 0.43, 0.29), 0.85, bump=0.12),
         pf.simple_mat("col_travertine_weathered", (0.50, 0.35, 0.235), 0.9, bump=0.15),
         pf.simple_mat("col_brick", (0.29, 0.115, 0.062), 0.9, bump=0.1),
         pf.simple_mat("col_hypogeum", (0.19, 0.14, 0.10), 0.95, bump=0.15),
         pf.simple_mat("col_recess", (0.30, 0.245, 0.18), 0.95),
         pf.simple_mat("col_vault", (0.33, 0.27, 0.20), 0.95),
         pf.simple_mat("col_arena_deck", (0.56, 0.47, 0.35), 0.8),
         pf.simple_mat("col_paving", (0.37, 0.335, 0.29), 0.8, bump=0.05),
         pf.simple_mat("col_modern_grey", (0.31, 0.29, 0.26), 0.9),
         pf.simple_mat("col_railing", (0.16, 0.07, 0.035), 0.5, 0.6),
         pf.simple_mat("col_earth", (0.26, 0.19, 0.12), 1.0),
         pf.simple_mat("col_marble", (0.66, 0.63, 0.57), 0.6),
         pf.simple_mat("col_ruin_core", (0.27, 0.16, 0.10), 0.95, bump=0.15),
         pf.simple_mat("col_travertine_warm", (0.66, 0.46, 0.30), 0.85, bump=0.12),
         pf.simple_mat("col_travertine_pale", (0.60, 0.45, 0.32), 0.85, bump=0.12),
         pf.simple_mat("col_clamp_holes", (0.11, 0.075, 0.05), 1.0),
         pf.simple_mat("col_earth_plaza", (0.30, 0.20, 0.12), 1.0),
         pf.simple_mat("col_brick_dark", (0.22, 0.10, 0.06), 0.9, bump=0.1)]
    # night: the ambulatories are lit from inside, so every arch glows amber (cc_08, cc_09, cc_34, cc_40)
    g = m[GLOW]
    pf.viewer_emission(g, (1.0, 0.60, 0.26), 1.6)
    if pf.tod() == "night":
        pf.add_emission(g, (1.0, 0.60, 0.26), 2.5)
    return m


# ---- the ellipse, bays and depths -------------------------------------------------------------------------------
_N = 4000
_T = [2 * math.pi * i / _N for i in range(_N + 1)]
_S = [0.0]
for i in range(_N):
    t0, t1 = _T[i], _T[i + 1]
    _S.append(_S[-1] + math.hypot(A * (math.cos(t1) - math.cos(t0)), B * (math.sin(t1) - math.sin(t0))))
PERIM = _S[-1]                        # 541.6 m (WP: "The perimeter originally measured 545 meters")


def t_of(x):
    """Ellipse parameter of bay coordinate x (equal arcs on the outer face; x = 0 at the east axis)."""
    s = (x % NB) / NB * PERIM
    lo, hi = 0, _N
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if _S[mid] <= s:
            lo = mid
        else:
            hi = mid
    f = (s - _S[lo]) / max(1e-9, _S[hi] - _S[lo])
    return _T[lo] + f * (_T[hi] - _T[lo]) + (2 * math.pi if x >= NB else 0.0) * 0


def local(x, d):
    t = t_of(x)
    c, s = math.cos(t), math.sin(t)
    nx, ny = B * c, A * s
    L = math.hypot(nx, ny)
    return A * c - d * nx / L, B * s - d * ny / L


def world2(u, v):
    return CX + u * UX - v * UY, CY + u * UY + v * UX


def P(x, d, z):
    u, v = local(x, d)
    wx, wy = world2(u, v)
    return Vector((wx, wy, z))


def tangent(x):
    a, b = P(x - 0.01, 0, 0), P(x + 0.01, 0, 0)
    return (b - a).normalized()


def outward(x):
    t = tangent(x)
    return Vector((t.y, -t.x, 0.0))          # the curve runs counter-clockwise: outward is to its right


# ---- small kit --------------------------------------------------------------------------------------------------
def quad(bm, a, b, c, d, mat):
    try:
        bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)]).material_index = mat
    except ValueError:
        pass


def tri(bm, a, b, c, mat):
    try:
        bm.faces.new([bm.verts.new(p) for p in (a, b, c)]).material_index = mat
    except ValueError:
        pass


def poly(bm, pts, mat):
    try:
        bm.faces.new([bm.verts.new(p) for p in pts]).material_index = mat
    except ValueError:
        pass


def obox(bm, c, size, yaw, mat):
    pf.cube(bm, c, size, rotz=yaw, mat=mat)


def yaw_of(x):
    t = tangent(x)
    return math.atan2(t.y, t.x)


class Face:
    """A vertical sheet of one bay at depth d: f in 0..1 runs along the bay from x0 to x1, z is height."""

    def __init__(self, x0, x1, d):
        self.a, self.b = P(x0, d, 0), P(x1, d, 0)
        self.w = (self.b - self.a).length

    def p(self, s, z):                      # s in metres from the bay's left end
        q = self.a + (self.b - self.a) * (s / self.w)
        return Vector((q.x, q.y, z))


def arch_pts(a, sp, cs, n=10):
    """Semicircular arch of half width a springing at sp, centred at s = cs: points left -> apex -> right."""
    return [(cs - a * math.cos(math.pi * i / n), sp + a * math.sin(math.pi * i / n)) for i in range(n + 1)]


def holed(bm, F, z0, z1, hole, mat, flip=False):
    """Sheet F from z0 to z1 with one opening. hole: ("arch", a, zb, sp) centred in the bay, or ("rect", hw, zb, zt),
    or None. flip reverses the winding (back faces)."""
    w = F.w
    cs = w / 2
    q = (lambda a, b, c, d: quad(bm, d, c, b, a, mat)) if flip else (lambda a, b, c, d: quad(bm, a, b, c, d, mat))
    if hole is None:
        q(F.p(0, z0), F.p(w, z0), F.p(w, z1), F.p(0, z1))
        return
    if hole[0] == "rect":
        _, hw, zb, zt = hole
        L, R = cs - hw, cs + hw
        q(F.p(0, z0), F.p(w, z0), F.p(w, zb), F.p(0, zb))
        q(F.p(0, zt), F.p(w, zt), F.p(w, z1), F.p(0, z1))
        q(F.p(0, zb), F.p(L, zb), F.p(L, zt), F.p(0, zt))
        q(F.p(R, zb), F.p(w, zb), F.p(w, zt), F.p(R, zt))
        return
    _, a, zb, sp = hole
    if zb > z0 + 1e-3:
        q(F.p(0, z0), F.p(w, z0), F.p(w, zb), F.p(0, zb))
    q(F.p(0, zb), F.p(cs - a, zb), F.p(cs - a, sp), F.p(0, sp))
    q(F.p(cs + a, zb), F.p(w, zb), F.p(w, sp), F.p(cs + a, sp))
    arc = arch_pts(a, sp, cs)
    n = len(arc) - 1
    outer = []                               # the matching outer boundary: left edge up, top edge across, right edge down
    for i in range(n + 1):
        ang = math.pi * i / n                # polar angle from the arch centre, pi..0 mapped through i
        th = math.pi - ang
        dx, dz = math.cos(th), math.sin(th)
        # ray from the centre (cs, sp) in direction (dx, dz) to the rectangle [0, w] x [sp, z1]
        ts = []
        if dx < -1e-9:
            ts.append((0 - cs) / dx)
        if dx > 1e-9:
            ts.append((w - cs) / dx)
        if dz > 1e-9:
            ts.append((z1 - sp) / dz)
        tt = min(t for t in ts if t > 0)
        outer.append((cs + dx * tt, sp + dz * tt))
    # include the top corners so the spandrel is closed
    pts_o, pts_i = [], []
    for i in range(n + 1):
        pts_o.append(outer[i])
        pts_i.append(arc[i])
    # left corner
    for i in range(n):
        o0, o1, i0, i1 = pts_o[i], pts_o[i + 1], pts_i[i], pts_i[i + 1]
        # insert a corner where the outer walk turns
        corner = None
        if o0[0] <= 1e-6 and o1[1] >= z1 - 1e-6 and o1[0] > 1e-6:
            corner = (0.0, z1)
        elif o0[1] >= z1 - 1e-6 and o1[0] >= w - 1e-6 and o0[0] < w - 1e-6:
            corner = (w, z1)
        if corner:
            q(F.p(*i0), F.p(*i1), F.p(*o1), F.p(*corner))
            tri_ = (lambda a, b, c: tri(bm, c, b, a, mat)) if flip else (lambda a, b, c: tri(bm, a, b, c, mat))
            tri_(F.p(*i0), F.p(*corner), F.p(*o0))
        else:
            q(F.p(*i0), F.p(*i1), F.p(*o1), F.p(*o0))


def soffit(bm, Ff, Fb, a, zb, sp, mat, n=10):
    """The jambs and the barrel of an arch through a wall between the front sheet Ff and the back sheet Fb."""
    for F0, F1 in ((Ff, Fb),):
        cs0, cs1 = F0.w / 2, F1.w / 2
        a1 = a * F1.w / F0.w
        ring0 = [(cs0 - a, zb)] + arch_pts(a, sp, cs0, n) + [(cs0 + a, zb)]
        ring1 = [(cs1 - a1, zb)] + arch_pts(a1, sp, cs1, n) + [(cs1 + a1, zb)]
        for i in range(len(ring0) - 1):
            p0, p1 = F0.p(*ring0[i]), F0.p(*ring0[i + 1])
            q0, q1 = F1.p(*ring1[i]), F1.p(*ring1[i + 1])
            if (p0 - p1).length < 1e-4:
                continue
            quad(bm, p0, q0, q1, p1, mat)
        quad(bm, F0.p(cs0 - a, zb), F0.p(cs0 + a, zb), F1.p(cs1 + a1, zb), F1.p(cs1 - a1, zb), mat) if zb > 0.6 else None


def rect_tunnel(bm, Ff, Fb, hw, zb, zt, mat):
    cs0, cs1 = Ff.w / 2, Fb.w / 2
    hw1 = hw * Fb.w / Ff.w
    c0 = [(cs0 - hw, zb), (cs0 + hw, zb), (cs0 + hw, zt), (cs0 - hw, zt)]
    c1 = [(cs1 - hw1, zb), (cs1 + hw1, zb), (cs1 + hw1, zt), (cs1 - hw1, zt)]
    for i in range(4):
        quad(bm, Ff.p(*c0[i]), Ff.p(*c0[(i + 1) % 4]), Fb.p(*c1[(i + 1) % 4]), Fb.p(*c1[i]), mat)


def lid(bm, x0, x1, d0, d1, z, mat, n=1, down=False):
    """A horizontal strip between depths d0 and d1 over x0..x1 (tops of walls, floors, terraces)."""
    for k in range(n):
        xa, xb = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
        a, b, c, d = P(xa, d0, z), P(xb, d0, z), P(xb, d1, z), P(xa, d1, z)
        if down:
            quad(bm, d, c, b, a, mat)
        else:
            quad(bm, a, b, c, d, mat)


def endcap(bm, x, d0, d1, z0, z1, mat, side):
    a, b, c, d = P(x, d0, z0), P(x, d1, z0), P(x, d1, z1), P(x, d0, z1)
    if side > 0:
        quad(bm, a, b, c, d, mat)
    else:
        quad(bm, d, c, b, a, mat)


def band(bm, x0, x1, d, proj, z0, z1, mat, n_per_bay=1, top_back=0.0):
    """A moulding round the curve: front face proj m proud of depth d, with its top and underside back to the wall."""
    n = max(1, int(round((x1 - x0) * n_per_bay)))
    for k in range(n):
        xa, xb = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
        fa, fb = P(xa, d - proj, z0), P(xb, d - proj, z0)
        ga, gb = P(xa, d - proj, z1), P(xb, d - proj, z1)
        wa, wb = P(xa, d + top_back, z1), P(xb, d + top_back, z1)
        ua, ub = P(xa, d, z0), P(xb, d, z0)
        quad(bm, fa, fb, gb, ga, mat)              # front
        quad(bm, ga, gb, wb, wa, mat)              # top
        quad(bm, ua, ub, fb, fa, mat)              # underside
    for x, s in ((x0, -1), (x1, 1)):
        a, b, c, e = P(x, d, z0), P(x, d - proj, z0), P(x, d - proj, z1), P(x, d + top_back, z1)
        if s > 0:
            poly(bm, [a, b, c, e], mat)
        else:
            poly(bm, [e, c, b, a], mat)


def half_column(bm, x, d, z0, z1, rc, mat, seg=9):
    """An engaged column on the face at depth d: its axis 0.35 rc proud of the face, closed by a flat back inside the
    wall and flat ends (a closed solid)."""
    o = outward(x)
    t = tangent(x)
    c0 = P(x, d, 0) + o * (rc * 0.35)
    ring = []
    for i in range(seg + 1):
        ph = math.radians(-125 + 250 * i / seg)
        ring.append(o * (rc * math.cos(ph)) + t * (rc * math.sin(ph)))
    lo = [c0 + r + Vector((0, 0, z0)) for r in ring]
    hi = [c0 + r + Vector((0, 0, z1)) for r in ring]
    for i in range(seg):
        quad(bm, lo[i], lo[i + 1], hi[i + 1], hi[i], mat)
    quad(bm, lo[seg], lo[0], hi[0], hi[seg], mat)
    poly(bm, lo[::-1], mat)
    poly(bm, hi, mat)


def cap_block(bm, x, d, zc0, zc1, w, proj, mat):
    """A box keyed 0.1 m into the wall at depth d, `proj` m proud (capitals, bases, pedestals, consoles)."""
    o = outward(x)
    c = P(x, d, 0) + o * (proj / 2 - 0.1)
    obox(bm, (c.x, c.y, (zc0 + zc1) / 2), (w, proj + 0.1, zc1 - zc0), yaw_of(x), mat)



def archivolt(cm, k, d, S, a=None, w=0.42, proj=0.12, mat=TRAV):
    """The moulded band round an arch on the face at depth d, and the impost blocks it springs from (cc_45, cc_26).
    Ten closed voussoir blocks, each keyed 5 cm into the wall."""
    F = Face(k - 0.5 + J, k + 0.5 - J, d)
    a = S["a"] if a is None else a
    sp = S["crown"] - S["a"]
    cs = F.w / 2
    o = outward(k)
    e, b = o * proj, o * -0.05
    inner = arch_pts(a, sp, cs, 10)
    outer = arch_pts(a + w, sp, cs, 10)
    for i in range(len(inner) - 1):
        p0, p1 = F.p(*inner[i]), F.p(*inner[i + 1])
        q0, q1 = F.p(*outer[i]), F.p(*outer[i + 1])
        hexa(cm, p0 + b, p1 + b, q1 + b, q0 + b, p0 + e, p1 + e, q1 + e, q0 + e, mat)
    for s0 in (cs - a - 0.55, cs + a):                          # imposts
        c = F.p(s0 + 0.275, sp - 0.18) + o * (0.09 - 0.05)
        obox(cm, (c.x, c.y, c.z), (0.75, 0.18 + 0.05, 0.36), yaw_of(k), mat)


def gates(gm, k, d, S, a):
    """The iron gates that close the ground-floor arches today (cc_12, cc_45): bars up to the springing."""
    F = Face(k - 0.5, k + 0.5, d)
    sp = S["crown"] - S["a"]
    cs = F.w / 2
    n = int(2 * a / 0.28)
    for i in range(1, n):
        s0 = cs - a + 2 * a * i / n
        p = F.p(s0, 0)
        pf.beam(gm, (p.x, p.y, STY), (p.x, p.y, sp + 0.6), 0.035, mat=0)
    for z in (STY + 0.15, sp - 0.2, sp + 0.55):
        pa, pb = F.p(cs - a + 0.02, z), F.p(cs + a - 0.02, z)
        pf.beam(gm, pa, pb, 0.05, mat=0)


# ---- closed solids: every bay of every wall is its own closed part (pf inspect tests insides by ray parity) ------
def tone(k, s):
    """Travertine tone of one bay and storey: the facade is a patchwork of warmer, paler and greyer blocks (cc_12, cc_45)."""
    h = (k * 7 + s * 13 + (k * k) % 5) % 10
    return TRAV if h < 5 else (TRAV2 if h < 8 else TRAV3)


def scale_hole(hole, f):
    if hole is None:
        return None
    return (hole[0], hole[1] * f, hole[2], hole[3])


def _jfix(x0, x1, d):
    """Bays are cut J bays short of each pier; where a bay is narrow (near the ends of the major axis, deep inside)
    that joint would be under the 2 cm weld distance, so it is widened to 2.5 cm at depth d."""
    def at(base):
        w = (P(base + 0.5, d, 0) - P(base - 0.5, d, 0)).length
        return max(J, 0.025 / max(w, 0.1))
    b0, b1 = x0 - J, x1 + J
    if abs(b0 * 2 - round(b0 * 2)) < 1e-6:
        x0 = b0 + at(b0)
    if abs(b1 * 2 - round(b1 * 2)) < 1e-6:
        x1 = b1 - at(b1)
    return x0, x1


def block(bm, x0, x1, d0, d1, z0, z1, hole, mf, mb, ms, mt=None):
    """One bay of a wall from depth d0 (outer face) to d1, z0 to z1, with an arch or a window through it: a closed solid."""
    x0, x1 = _jfix(x0, x1, max(d0, d1))
    z0, z1 = z0 + EPS, z1 - EPS                # stacked blocks keep 6 mm apart: no shared faces inside one part
    if hole is not None and hole[2] < z0:
        hole = (hole[0], hole[1], z0, hole[3])
    Ff, Fb = Face(x0, x1, d0), Face(x0, x1, d1)
    hb = scale_hole(hole, Fb.w / Ff.w)
    holed(bm, Ff, z0, z1, hole, mf)
    holed(bm, Fb, z0, z1, hb, mb, flip=True)
    mt = mb if mt is None else mt
    open_bottom = False
    if hole is not None:
        if hole[0] == "arch":
            soffit(bm, Ff, Fb, hole[1], hole[2], hole[3], ms)
        else:
            rect_tunnel(bm, Ff, Fb, hole[1], hole[2], hole[3], ms)
        open_bottom = hole[2] <= z0 + 1e-3
    quad(bm, Ff.p(0, z1), Ff.p(Ff.w, z1), Fb.p(Fb.w, z1), Fb.p(0, z1), mt)
    if open_bottom:
        a, ab, cs, cb = hole[1], hb[1], Ff.w / 2, Fb.w / 2
        quad(bm, Fb.p(0, z0), Fb.p(cb - ab, z0), Ff.p(cs - a, z0), Ff.p(0, z0), mt)
        quad(bm, Fb.p(cb + ab, z0), Fb.p(Fb.w, z0), Ff.p(Ff.w, z0), Ff.p(cs + a, z0), mt)
    else:
        quad(bm, Fb.p(0, z0), Fb.p(Fb.w, z0), Ff.p(Ff.w, z0), Ff.p(0, z0), mt)
    quad(bm, Ff.p(0, z0), Fb.p(0, z0), Fb.p(0, z1), Ff.p(0, z1), mt)
    quad(bm, Fb.p(Fb.w, z0), Ff.p(Ff.w, z0), Ff.p(Ff.w, z1), Fb.p(Fb.w, z1), mt)


def prism(bm, x0, x1, prof, mat, n=1):
    """A closed solid: the polygon prof [(d, z), ...] swept along the curve from bay x0 to bay x1 (n chords)."""
    x0, x1 = _jfix(x0, x1, max(d for d, z in prof))
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    m = len(prof)
    for i in range(n):
        for j in range(m):
            (da, za), (db, zb) = prof[j], prof[(j + 1) % m]
            quad(bm, P(xs[i], da, za), P(xs[i + 1], da, za), P(xs[i + 1], db, zb), P(xs[i], db, zb), mat)
    poly(bm, [P(x0, d, z) for d, z in prof][::-1], mat)
    poly(bm, [P(x1, d, z) for d, z in prof], mat)


def rp(d0, d1, z0, z1):
    return [(d0, z0), (d1, z0), (d1, z1), (d0, z1)]


def hexa(bm, a, b, c, d, e, f, g, h, mat):
    """Eight corners (bottom a b c d, top e f g h above them): a closed six-sided solid."""
    quad(bm, d, c, b, a, mat)
    quad(bm, e, f, g, h, mat)
    for p, q, r, s in ((a, b, f, e), (b, c, g, f), (c, d, h, g), (d, a, e, h)):
        quad(bm, p, q, r, s, mat)


def band2(cm, x0, x1, d, proj, z0, z1, mat, gap=J):
    """A moulding round the curve as closed pieces, pier to pier, each `gap` bays short of the pier (pedestals stand
    in the gaps), its back 5 cm into the wall."""
    n = int(round(x1 - x0))
    for i in range(n):
        a, b = x0 + i + gap, x0 + i + 1 - gap
        prism(cm, a, b, rp(d - proj, d + 0.05, z0, z1), mat)


def pockmarks(pm, k, d, z0, z1, a, sp, n, rnd, clear=0.0):
    """The holes left where the iron clamps were torn out of the travertine (cc_12, cc_11): dark patches 1.5 cm proud
    of the face of bay k at depth d, kept off the arch opening and `clear` m off the pier centres (the columns)."""
    F = Face(k - 0.5, k + 0.5, d)
    cs = F.w / 2
    o = outward(k)
    for _ in range(n):
        for _try in range(8):
            s = rnd.uniform(0.25, F.w - 0.25)
            z = rnd.uniform(z0 + 0.4, z1 - 0.4)
            if s < clear or s > F.w - clear:
                continue
            dx = abs(s - cs)
            if dx < a + 0.25 and z < sp + math.sqrt(max(0.0, (a + 0.3) ** 2 - dx * dx)):
                continue
            w, h = rnd.uniform(0.16, 0.30), rnd.uniform(0.14, 0.26)
            e = o * 0.015
            quad(pm, F.p(s - w / 2, z - h / 2) + e, F.p(s + w / 2, z - h / 2) + e, F.p(s + w / 2, z + h / 2) + e, F.p(s - w / 2, z + h / 2) + e, 0)
            break


# ---- the outer wall (north side), with the 19th-century buttresses ---------------------------------------------
S3A = (S3["ent"][1], S3["z1"])        # the third attic: 33.6 to 35.9 m, small windows over every second arch [PA]


def outer_wall(bm, pm, rnd):
    for k in OUTER:
        xa, xb = k - 0.5 + J, k + 0.5 - J
        for si, S in enumerate((S1, S2, S3)):
            z1 = S["z1"] if S is not S3 else S3A[0]
            hole = ("arch", S["a"], S["z0"] + S["sill"], S["crown"] - S["a"])
            block(bm, xa, xb, 0.0, WALL, S["z0"], z1, hole, tone(k, si), TRAVW, GLOW)
            pockmarks(pm, k, 0.0, S["z0"], S["ent"][0], S["a"], S["crown"] - S["a"], 4, rnd, clear=0.8)
        block(bm, xa, xb, 0.0, WALL, S3A[0], S3A[1], ("rect", 0.45, 34.4, 35.3) if k % 2 == 0 else None, tone(k, 3), TRAVW, RECESS)
        block(bm, xa, xb, 0.0, WALL, UPPER[0], UPPER[1], ("rect", 0.65, 37.0, 39.1) if k % 2 == 1 else None, tone(k, 4), TRAVW, RECESS)
        pockmarks(pm, k, 0.0, UPPER[0] + 1.0, 44.5, 0.0, 0.0, 5, rnd, clear=0.7)


def outer_orders(cm):
    """Columns, capitals, bases, entablatures, pedestals, pilasters, consoles and the cornice of the outer wall."""
    x0, x1 = OUTER.start - 0.5, OUTER.stop - 0.5
    piers = [x0 + i for i in range(int(x1 - x0) + 1)]
    for S, pedestal, gap in ((S1, None, 0.09), (S2, S1, 0.085), (S3, S2, J)):
        e0, e1 = S["ent"]
        for x in piers:
            if x in (x0, x1):
                continue
            half_column(cm, x, 0.0, S["z0"] + 0.45, e0 - 0.55, S["rc"], TRAV)
            cap_block(cm, x, 0.0, S["z0"], S["z0"] + 0.45, S["rc"] * 2.5, S["rc"] * 1.9, TRAV)          # base
            cap_block(cm, x, 0.0, e0 - 0.55, e0, S["rc"] * 2.7, S["rc"] * 2.0, TRAV)                    # capital
            if pedestal:
                pe = pedestal["ent"][1]
                cap_block(cm, x, 0.0, pe, S["z0"], S["rc"] * 2.7, 0.75, TRAV)                         # pedestal block
        ent = [(-0.62, e0), (0.05, e0), (0.05, e1), (-0.95, e1), (-0.95, e1 - 0.55), (-0.5, e1 - 0.55), (-0.5, e0 + 0.9), (-0.62, e0 + 0.9)]
        for i in range(int(x1 - x0)):                                                                   # architrave, frieze, cornice
            prism(cm, x0 + i + J, x0 + i + 1 - J, ent, TRAV)
        z1 = S["z1"]
        if S is not S3:                                                                                 # attic / pedestal course (the third attic is the wall itself)
            att = [(-0.22, e1 + 0.006), (0.05, e1 + 0.006), (0.05, z1), (-0.35, z1), (-0.35, z1 - 0.25), (-0.22, z1 - 0.25)]
        else:
            att = rp(-0.35, 0.05, z1 - 0.25, z1)
        for i in range(int(x1 - x0)):
            prism(cm, x0 + i + gap, x0 + i + 1 - gap, att, TRAV)
        for k in range(int(x0 + 0.5), int(x1 + 0.5)):
            if k in (OUTER.start, OUTER.start + 1):                     # walled up by Stern
                continue
            archivolt(cm, k, 0.0, S)
    # the top storey: flat pilasters, their capitals, three consoles a bay, the entablature and the cornice
    for x in piers:
        if x in (x0, x1):
            continue
        cap_block(cm, x, 0.0, UPPER[0], 45.0, 1.0, 0.14, TRAV)
        cap_block(cm, x, 0.0, 45.0, 45.8, 1.25, 0.30, TRAV)
    for k in range(int(x0 + 0.5), int(x1 + 0.5)):
        for f in (-0.27, 0.0, 0.27):
            cap_block(cm, k + f, 0.0, 41.2, 41.9, 0.42, 0.55, TRAV)
    top = [(-0.25, 45.8), (0.05, 45.8), (0.05, H - 0.05), (-0.85, H - 0.05), (-0.85, 47.4), (-0.25, 47.4)]
    for i in range(int(x1 - x0)):
        prism(cm, x0 + i + J, x0 + i + 1 - J, top, TRAV)


def stern_buttress(bm):
    """1807, Raffaele Stern: a plain brick spur at the east end, the first two arches of each order walled up (ITW).
    In plan it fills the ring from the outer face to the second ring; in elevation a wedge from the top down to the
    ground over about 1.6 bays (cc_23). One closed solid."""
    xe = OUTER.start - 0.5 - J                 # the end of the standing wall
    L, n = 1.6, 8
    d0, d1 = -0.3, R2F - 0.05
    xs = [xe - L * i / n for i in range(n + 1)]
    zs = [H - (H - 2.0) * (i / n) ** 0.8 for i in range(n + 1)]
    for i in range(n):
        xa, xb, za, zb = xs[i], xs[i + 1], zs[i], zs[i + 1]
        quad(bm, P(xb, d0, STY), P(xa, d0, STY), P(xa, d0, za), P(xb, d0, zb), BRICK)
        quad(bm, P(xa, d1, STY), P(xb, d1, STY), P(xb, d1, zb), P(xa, d1, za), BRICK)
        quad(bm, P(xb, d0, zb), P(xa, d0, za), P(xa, d1, za), P(xb, d1, zb), BRICK)
        quad(bm, P(xa, d0, STY), P(xb, d0, STY), P(xb, d1, STY), P(xa, d1, STY), BRICK)
    endcap(bm, xs[-1], d0, d1, STY, zs[-1], BRICK, -1)
    endcap(bm, xs[0], d0, d1, STY, zs[0], BRICK, 1)
    # the two walled-up arches of each order behind it (brick infill set 0.4 m into the arch)
    for k in (OUTER.start, OUTER.start + 1):
        for S in (S1, S2, S3):
            Ff = Face(k - 0.5 + J, k + 0.5 - J, 0.4)
            zb = S["z0"] + S["sill"]
            sp = S["crown"] - S["a"]
            pts = [Ff.p(*p) for p in [(Ff.w / 2 - S["a"], zb)] + arch_pts(S["a"], sp, Ff.w / 2) + [(Ff.w / 2 + S["a"], zb)]]
            fan(bm, pts, BRICK2)


def fan(bm, pts, mat):
    c = sum(pts, Vector()) / len(pts)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if (a - b).length > 1e-4:
            tri(bm, c, a, b, mat)


def wedge(bm, xa, xb, za, zb, base, d0, d1, mat):
    """A solid brick wedge over one bay: its top falls from za (at xa) to zb (at xb), its bottom is `base`."""
    hexa(bm, P(xa, d0, base), P(xb, d0, base), P(xb, d1, base), P(xa, d1, base),
         P(xa, d0, za), P(xb, d0, zb), P(xb, d1, zb), P(xa, d1, za), mat)


def valadier_buttress(bm, cm):
    """1823-27, Giuseppe Valadier: at the west end the wall goes on for two more bays in brick, with arches like the
    old ones and travertine capitals, and its top falls in a slope from the cornice to the second order (ITW, cc_12)."""
    xs = OUTER.stop - 0.5                       # west end of the old wall
    for (xa, xb, orders, za, zb) in ((xs, xs + 1.0, (S1, S2, S3), H, S3["z1"] + 0.4), (xs + 1.0, xs + 2.0, (S1, S2), S3["z1"], S2["z1"] + 0.4)):
        for S in orders:
            hole = ("arch", S["a"], S["z0"] + S["sill"], S["crown"] - S["a"])
            block(bm, xa + J, xb - J, 0.0, WALL, S["z0"], S["z1"], hole, BRICK, BRICK, GLOW)
            if xb < xs + 1.5:
                cap_block(cm, xb, 0.0, S["ent"][0] - 0.55, S["ent"][0], S["rc"] * 2.7, S["rc"] * 1.6, TRAV)
        wedge(bm, xa + J, xb - J, za, zb, orders[-1]["z1"] + 0.006, 0.0, WALL, BRICK)
    for S in (S1, S2):                          # its cornice lines go on in travertine
        band2(cm, xs, xs + 2.0, 0.0, 0.62, S["ent"][0], S["ent"][0] + 0.9, TRAV)
        band2(cm, xs, xs + 2.0, 0.0, 0.95, S["ent"][1] - 0.55, S["ent"][1], TRAV)


# ---- the second and third rings, the corridors between them ------------------------------------------------------
R2_STOREY3 = dict(z0=24.4, z1=R2H, a=1.8, crown=24.4 + 5.6, ent=(31.5, 31.5), rc=0.0, sill=1.05)


def north_bay(k):
    return k in OUTER or k in (OUTER.start - 1, OUTER.stop, OUTER.stop + 1)


def ring2(bm, cm, pm, rnd):
    """The second ring: on the south it is today's outside wall (cc_11, cc_12). Two open arcaded orders of travertine
    piers, then a third order whose arches are mostly walled up, under a brick top with a rectangular window in every
    second bay. On the north it stands behind the outer wall and rises to the attic floor."""
    for k in range(NB):
        north = north_bay(k)
        top = UPPER[0] if north else R2H
        xa, xb = k - 0.5 + J, k + 0.5 - J
        for si, S in enumerate((S1, S2)):
            hole = ("arch", S["a"] * 0.92, S["z0"] + S["sill"], S["crown"] - S["a"])
            block(bm, xa, xb, R2F, R2F + R2T, S["z0"], S["z1"], hole, TRAVW if north else tone(k, si + 5), TRAVW, GLOW)
            if not north:
                pockmarks(pm, k, R2F, S["z0"], S["z1"], S["a"] * 0.92, S["crown"] - S["a"], 9, rnd)
        S = R2_STOREY3
        zb, sp = S["z0"] + S["sill"], S["crown"] - S["a"]
        if k % 3 == 1:                                     # one arch in three still open in the third order
            hole, ms = ("arch", S["a"], zb, sp), GLOW
        elif k % 2 == 0 and not north:                     # walled up in brick, with a window high in every second bay
            hole, ms = ("rect", 0.6, 30.6, 32.9), RECESS
        else:
            hole, ms = None, RECESS
        block(bm, xa, xb, R2F, R2F + R2T, S["z0"], top, hole, BRICK if (k * 5) % 7 else BRICK2, BRICK, ms)
        # travertine piers stand proud of the brick in the third order (cc_11, cc_12)
        if not north:
            cap_block(cm, k - 0.5, R2F, 24.4, 24.4 + 4.6 + (k * 37 % 5) * 0.6, 1.5, 0.28, TRAVW)
    # cornice-like ledges of the two arcaded orders on the outside face (south)
    for S in (S1, S2):
        band2(cm, OUTER.stop + 2 - 0.5, NB + OUTER.start - 1 - 0.5, R2F, 0.35, S["ent"][0] + 0.4, S["ent"][0] + 1.3, TRAVW, gap=0.12)


def ring3(bm, rm):
    """The third ring: a plain arcaded wall the height of the first order; the visitors' terrace runs over the
    corridor between it and the second ring, with today's railing on its inner edge (cc_17, cc_33)."""
    for k in range(NB):
        xa, xb = k - 0.5 + J, k + 0.5 - J
        a = 1.6
        block(bm, xa, xb, R3F, R3F + R3T, STY, R3H, ("arch", a, STY, 7.0 - a), TRAVW, BRICK, GLOW)
        prism(bm, xa, xb, rp(R2F + R2T + 0.03, R3F - 0.03, R3H - 0.5, R3H), GREY)
        # railing: posts and two rails, 0.15 m in from the inner edge
        dr = R3F + R3T - 0.15
        posts = [k - 0.45, k + 0.05, k + 0.55]
        for x in posts[:2]:
            p = P(x, dr, 0)
            pf.beam(rm, (p.x, p.y, R3H), (p.x, p.y, R3H + 1.1), 0.06, mat=0)
        for xa_, xb_ in zip(posts, posts[1:]):             # rails from post to post, ending inside each post
            for z in (R3H + 0.55, R3H + 1.0):
                pa, pb = P(xa_, dr, z), P(xb_, dr, z)
                dv = (pb - pa).normalized() * 0.02
                pf.beam(rm, pa + dv, pb - dv, 0.05, mat=0)


def corridors(bm):
    """Vaulted floors of the ambulatories between the outer wall and the second ring (north)."""
    for k in range(OUTER.start, OUTER.stop + 2):
        zs = (S1["z1"], S2["z1"], S3["z1"]) if k < OUTER.stop + 1 else (S1["z1"], S2["z1"])
        for z in zs:
            prism(bm, k - 0.5 + J, k + 0.5 - J, rp(WALL + 0.03, R2F - 0.03, z - 0.6, z), TRAVW)


# ---- the cavea: radial walls, ring corridors, the podium, the restored seating ----------------------------------
FIN0, FIN1 = R3F + R3T + 0.03, 44.0   # the radial walls run from the third ring to the podium platform
FZ0, FZ1 = 9.0, 4.6                   # their sloping tops: 3 m of the brick terrace wall shows above them (cc_17, cc_33)
SEAT = (13.5, 27.5)                   # the rebuilt seating sector on the north (cc_33 right, cc_37 left)


def fin_z(d):
    return FZ0 + (FZ1 - FZ0) * (d - FIN0) / (FIN1 - FIN0)


def fin(bm, x, da, db, ztop, ruin, mat, hw=0.65, n=4, z0=STY):
    """One radial wall between depths da and db, its top on the line ztop(d), ruined by up to 2.2 m in the middle,
    with the rounded crest of its raking vault. A closed solid."""
    t = tangent(x)
    prof = []
    for i in range(n + 1):
        d = da + (db - da) * i / n
        prof.append((d, ztop(d) - 2.2 * ruin * math.sin(math.pi * i / n)))
    for i in range(n):
        (d0, z0_), (d1, z1_) = prof[i], prof[i + 1]
        for s in (-1, 1):
            a, b = P(x, d0, z0) + t * (s * hw), P(x, d1, z0) + t * (s * hw)
            c, e = P(x, d1, z1_) + t * (s * hw), P(x, d0, z0_) + t * (s * hw)
            if s > 0:
                quad(bm, a, b, c, e, mat)
            else:
                quad(bm, e, c, b, a, mat)
        ra, rb = P(x, d0, z0_ + 0.35), P(x, d1, z1_ + 0.35)
        quad(bm, P(x, d0, z0_) - t * hw, P(x, d1, z1_) - t * hw, rb, ra, HYPO)
        quad(bm, ra, rb, P(x, d1, z1_) + t * hw, P(x, d0, z0_) + t * hw, HYPO)
        quad(bm, P(x, d1, z0) - t * hw, P(x, d0, z0) - t * hw, P(x, d0, z0) + t * hw, P(x, d1, z0) + t * hw, mat)
    for (d, z), s in ((prof[0], 1), (prof[-1], -1)):
        pts = [P(x, d, z0) - t * hw, P(x, d, z0) + t * hw, P(x, d, z) + t * hw, P(x, d, z + 0.35), P(x, d, z) - t * hw]
        poly(bm, pts if s > 0 else pts[::-1], mat)


DM, DMT = 30.0, 1.6                   # the middle ring corridor wall


def cavea(bm, rnd):
    zt = fin_z(DM) + 0.45
    # radial walls under the lost seating, one per pier of the outer arcade (PA: "These radiating walls correspond in
    # number to the piers of the lower arcade"), broken by the middle ring
    for k in range(NB):
        x = k - 0.5
        seat = SEAT[0] <= x <= SEAT[1]
        fin(bm, x, FIN0, DM - 0.03, fin_z, 0.0 if seat else rnd.random(), RUIN)
        fin(bm, x, DM + DMT + 0.03, FIN1, fin_z, 0.0 if seat else rnd.random(), RUIN)
    # the upper raking walls over the terrace, against the second ring: the toothed line under the brick top (cc_17)
    up = lambda d: 13.3 + (20.5 - 13.3) * (R3F - 0.03 - d) / (R3F - R2F - R2T - 0.06)
    for k in range(NB):
        fin(bm, k - 0.5, R2F + R2T + 0.03, R3F - 0.03, up, 0.6 * rnd.random(), RUIN, hw=0.5, z0=R3H)
    # the middle ring corridor: an arcade with a grey protective roof over its vault (cc_17)
    for k in range(NB):
        xa, xb = k - 0.5 + J, k + 0.5 - J
        Ff = Face(xa, xb, DM)
        a = min(1.3, Ff.w * 0.30)
        block(bm, xa, xb, DM, DM + DMT, STY, zt, ("arch", a, STY, 4.6 - a), RUIN, RUIN, RECESS, GREY)
    # the podium: a block 4 m over the arena with doors through it, its brick face down into the hypogeum, the marble
    # parapet on the arena edge (cc_28), and the ruined brick chambers on its platform (cc_17, cc_33)
    for k in range(NB):
        xa, xb = k - 0.5 + J, k + 0.5 - J
        block(bm, xa, xb, FIN1 + 0.1, ARENA - 1.53, STY, ARENA_Z + POD, ("rect", 0.9, STY, 2.8), TRAVW, BRICK, RECESS, PAVEM)
        prism(bm, xa, xb, rp(ARENA - 1.5, ARENA, PIT, ARENA_Z + POD), BRICK)
        prism(bm, xa, xb, rp(ARENA - 0.6, ARENA, ARENA_Z + POD + 0.006, ARENA_Z + POD + 0.85), MARBLE)
        if rnd.random() < 0.6:                      # one low block of broken cells per bay, most bays (cc_17)
            f0 = rnd.uniform(0.06, 0.2)
            f1 = f0 + rnd.uniform(0.45, 0.72)
            h = rnd.uniform(0.7, 1.9)
            if True:
                prism(bm, k - 0.5 + f0, k - 0.5 + f1, rp(FIN1 + 0.4, ARENA - 1.9, ARENA_Z + POD, ARENA_Z + POD + h), BRICK if rnd.random() < 0.6 else RUIN)


def restored_seating(bm):
    """A sector of the seating rebuilt in modern grey material on the north side, laid on the radial walls (cc_33
    right, cc_37 left): steps 0.8 m deep down the slope of the walls, each a closed block resting on the walls."""
    x0, x1 = SEAT
    d0, d1 = DM + DMT + 0.4, FIN1 - 0.4
    n = int((d1 - d0) / 0.8)
    for i in range(n):
        da, db = d0 + i * 0.8, d0 + (i + 1) * 0.8
        for k in range(int(x0 + 0.5), int(x1 + 0.5)):
            prism(bm, k - 0.5 + J, k + 0.5 - J, rp(da, db, fin_z(da), fin_z(db) + 0.4), GREY)


# ---- the arena: hypogeum and the partial floor ------------------------------------------------------------------
AA, AB = A - ARENA, B - ARENA         # 43 x 27 m half axes


def arena_xy(u, v, z):
    x, y = world2(u, v)
    return Vector((x, y, z))


def arena_ring(d, n=320):
    """The arena's edge (the podium face is the outer ellipse moved in by `d`), as local (u, v) points."""
    return [local(NB * i / n, d) for i in range(n)]


def wall_line(bm, pts, z0, tops, th, mat, gaps=()):
    """A wall of thickness th along a polyline of local (u, v) points with per-point top heights; closed pieces."""
    for i in range(len(pts) - 1):
        if i in gaps:
            continue
        (u0, v0), (u1, v1) = pts[i], pts[i + 1]
        L = math.hypot(u1 - u0, v1 - v0)
        if L < 0.05:
            continue
        nu, nv = -(v1 - v0) / L * th / 2, (u1 - u0) / L * th / 2
        za, zb = tops[i], tops[i + 1]
        a0, b0 = arena_xy(u0 + nu, v0 + nv, z0), arena_xy(u1 + nu, v1 + nv, z0)
        a1, b1 = arena_xy(u0 - nu, v0 - nv, z0), arena_xy(u1 - nu, v1 - nv, z0)
        quad(bm, a0, b0, arena_xy(u1 + nu, v1 + nv, zb), arena_xy(u0 + nu, v0 + nv, za), mat)
        quad(bm, b1, a1, arena_xy(u0 - nu, v0 - nv, za), arena_xy(u1 - nu, v1 - nv, zb), mat)
        quad(bm, arena_xy(u0 + nu, v0 + nv, za), arena_xy(u1 + nu, v1 + nv, zb), arena_xy(u1 - nu, v1 - nv, zb), arena_xy(u0 - nu, v0 - nv, za), mat)
        quad(bm, b0, a0, a1, b1, mat)
        if i == 0 or (i - 1) in gaps:
            quad(bm, a1, a0, arena_xy(u0 + nu, v0 + nv, za), arena_xy(u0 - nu, v0 - nv, za), mat)
        if i == len(pts) - 2 or (i + 1) in gaps:
            quad(bm, b0, b1, arena_xy(u1 - nu, v1 - nv, zb), arena_xy(u1 + nu, v1 + nv, zb), mat)


FLOOR_U = 14.0                         # today's arena floor covers the east end, from here to the podium (cc_33)


def hypogeum(bm):
    """Under the arena: a central passage on the major axis and, on each side, six walls that follow the curve of the
    arena (ITW: "un ampio passaggio centrale lungo l'asse maggiore e in dodici corridoi curvilinei"; PA: walls "some of
    which follow the curve of the building, while others are parallel to the major axis ... from 5.50 to 6.08 metres
    high"). Ruined tops, cross walls between the corridors (the cages and lift shafts), a brick pavement."""
    rnd = random.Random(11)
    ring = [arena_xy(u, v, PIT + 0.02) for u, v in arena_ring(ARENA + 0.02, 160)]
    c = arena_xy(0, 0, PIT + 0.02)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        tri(bm, c, b, a, EARTH)

    def top(u):
        if u > FLOOR_U - 1.0:
            return ARENA_Z - 0.3
        return PIT + 4.3 + 1.8 * rnd.random()
    # central passage walls
    for s in (-1, 1):
        pts = [(u, s * 2.4) for u in [-41.0 + 2.0 * i for i in range(42)]]
        wall_line(bm, pts, PIT, [top(u) for u, _ in pts], 1.0, HYPO, gaps={6, 13, 20, 27, 34})
    # six curved walls on each side
    for j, inset in enumerate((2.6, 6.0, 9.4, 12.8, 16.2, 19.6)):
        a, b = AA - inset, AB - inset
        if b < 4.2:
            continue
        lo = math.radians(14 + 3 * j)
        for side in (1, -1):
            pts = []
            n = 40
            for i in range(n + 1):
                t = lo + (math.pi - 2 * lo) * i / n
                pts.append((a * math.cos(t), side * b * math.sin(t)))
            gaps = {i for i in range(n) if (i + j) % 9 == 4}
            wall_line(bm, pts, PIT, [top(u) for u, _ in pts], 0.9, HYPO, gaps=gaps)
    # the perimeter ring of cells just inside the podium wall: cross walls every bay
    for i in range(80):
        u0, v0 = local(i + 0.5, ARENA + 0.04)
        u1, v1 = local(i + 0.5, ARENA + 2.0)
        tz = top(u0)
        wall_line(bm, [(u0, v0), (u1, v1)], PIT, [tz, tz], 0.7, HYPO)
    # cross walls between the curved corridors (cages), staggered, stopping at the faces of the curved walls
    insets = (2.6, 6.0, 9.4, 12.8, 16.2, 19.6)
    for j in range(5):
        i0, i1 = insets[j], insets[j + 1]
        for i in range(-8, 9):
            if (i + j) % 2:
                continue
            u = i * 4.4
            for side in (1, -1):
                a0, b0 = AA - i0, AB - i0
                a1, b1 = AA - i1, AB - i1
                if abs(u) > a1 - 1.0 or b1 < 4.5:
                    continue
                va = side * (b0 * math.sqrt(max(0.0, 1 - (u / a0) ** 2)) - 0.5)
                vb = side * (b1 * math.sqrt(max(0.0, 1 - (u / a1) ** 2)) + 0.5)
                if side * (va - vb) < 0.6:
                    continue
                tz = top(u)
                wall_line(bm, [(u, va), (u, vb)], PIT, [tz, tz], 0.6, HYPO)


def arena_floor(bm, rm):
    """Today's arena floor at the east end (rebuilt in 2000) as a deck over the hypogeum, with a railing on its edge."""
    edge = [(u, v) for u, v in arena_ring(ARENA + 0.04, 640) if u >= FLOOR_U]
    edge.sort(key=lambda p: math.atan2(p[1], p[0]))
    vmax = math.sqrt(max(0.0, 1 - (FLOOR_U / AA) ** 2)) * AB * 0.984
    pts = [(FLOOR_U, -vmax)] + edge + [(FLOOR_U, vmax)]
    top = [arena_xy(u, v, ARENA_Z) for u, v in pts]
    bot = [arena_xy(u, v, ARENA_Z - 0.3) for u, v in pts]
    cu = FLOOR_U + (AA - FLOOR_U) * 0.45
    c_top, c_bot = arena_xy(cu, 0, ARENA_Z), arena_xy(cu, 0, ARENA_Z - 0.3)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        tri(bm, c_top, top[i], top[j], DECK)
        tri(bm, c_bot, bot[j], bot[i], RECESS)
        quad(bm, bot[i], bot[j], top[j], top[i], DECK)
    # the railing on the open edge (rust-brown steel, cc_33): posts every 2 m and two rails
    a, b = pts[-1], pts[0]
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    m = int(L / 2.0)
    for i in range(m + 1):
        u = a[0] + (b[0] - a[0]) * i / m
        v = a[1] + (b[1] - a[1]) * i / m
        p = arena_xy(u + 0.3, v * 0.97, ARENA_Z)
        pf.beam(rm, (p.x, p.y, ARENA_Z), (p.x, p.y, ARENA_Z + 1.1), 0.07, mat=0)
    for z in (ARENA_Z + 0.55, ARENA_Z + 1.1):
        pa, pb = arena_xy(a[0] + 0.3, a[1] * 0.97, z), arena_xy(b[0] + 0.3, b[1] * 0.97, z)
        pf.beam(rm, pa, pb, 0.06, mat=0)


# ---- the platform, the lost south arcade, the pavement and its posts -------------------------------------------
def platform(bm, cm):
    rnd = random.Random(3)
    for k in range(NB):
        xa, xb = k - 0.5 + J, k + 0.5 - J
        prism(bm, xa, xb, rp(-PAVE - 1.6, -1.63, -0.12, 0.03), PAVEM)                      # travertine pavement, 17.50 m wide (PA)
        prism(bm, xa, xb, rp(-1.6, -0.83, -0.12, STY / 2), TRAV)                           # the two steps of the stylobate
        prism(bm, xa, xb, rp(-0.8, ARENA - 1.53, -0.12, STY), TRAVW if k in OUTER else PAVEM)
        # where the outer arcade fell (the south): the stumps of its piers on the stylobate (cc_23)
        lost = k not in OUTER and not (OUTER.start - 2 <= k < OUTER.start) and not (OUTER.stop <= k < OUTER.stop + 2)
        if lost:
            h = 0.4 + 0.9 * rnd.random()
            cap_block(cm, k - 0.5, 2.4, STY, STY + h, 2.4, 2.4, TRAVW)
    # five stone posts at the outer edge of the pavement on the side of the Caelian (PA: "five of which on the east
    # side are in situ"; ITW: "visibili quelli sul lato verso il Celio")
    for i, k in enumerate((66, 68, 70, 72, 74)):
        p = P(k, -PAVE - 1.0, 0)
        obox(cm, (p.x, p.y, 0.98), (0.55, 0.55, 1.9), yaw_of(k), TRAV)


# ---- the ground west of the building: the packed-earth plaza by the Meta Sudans (cc_12, cc_23) -------------------
WEST = [(-112.8, 27.6), (-136.4, 36.5), (-163.3, -35.5), (-118.6, -45.7), (-113.8, -25.2), (-115.9, -16.5),
        (-117.2, -7.6), (-117.5, 1.3), (-116.9, 10.2), (-115.3, 19.0)]           # the map's "grass" polygon there [OSM]


def inside(x, y, poly_):
    c = False
    for (x0, y0), (x1, y1) in zip(poly_, poly_[1:] + poly_[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def west_plaza(gm):
    """Packed earth draped on the ground in 3 m cells (the map calls it grass; every photo since 2015 shows bare earth)."""
    s = 3.0
    xs = [p[0] for p in WEST]
    ys = [p[1] for p in WEST]
    x = min(xs)
    while x < max(xs):
        y = min(ys)
        while y < max(ys):
            if inside(x + s / 2, y + s / 2, WEST):
                c = [(x, y), (x + s, y), (x + s, y + s), (x, y + s)]
                quad(gm, *[Vector((cx, cy, pf.gz(cx, cy) + 0.06)) for cx, cy in c], 0)
            y += s
        x += s


# ---- build ------------------------------------------------------------------------------------------------------
def build(mp):
    M = mats()
    rnd = random.Random(5)
    bm = bmesh.new()          # walls and arcades
    cm = bmesh.new()          # orders and mouldings (proud of the walls)
    hm = bmesh.new()          # hypogeum
    am = bmesh.new()          # arena floor railing
    pm = bmesh.new()          # clamp holes
    rm = bmesh.new()          # terrace railing
    outer_wall(bm, pm, rnd)
    outer_orders(cm)
    stern_buttress(bm)
    valadier_buttress(bm, cm)
    ring2(bm, cm, pm, rnd)
    ring3(bm, rm)
    corridors(bm)
    cavea(bm, rnd)
    restored_seating(bm)
    platform(bm, cm)
    hypogeum(hm)
    arena_floor(hm, am)
    o1 = pf.mesh_obj("colosseum_walls", bm, M, smooth=False)
    o2 = pf.mesh_obj("colosseum_orders", cm, M, smooth=False)
    o2["pf_cantilever"] = 1
    o3 = pf.mesh_obj("colosseum_hypogeum", hm, M, smooth=False)
    o4 = pf.mesh_obj("colosseum_railing", am, [M[RUST]], smooth=False)
    pf.mesh_obj("colosseum_clamp_holes", pm, [M[POCK]], smooth=False)
    gm = bmesh.new()
    iron = pf.simple_mat("col_gate_iron", (0.03, 0.03, 0.03), 0.5, 0.7)
    for k in OUTER:
        if k not in (OUTER.start, OUTER.start + 1):
            gates(gm, k, 1.35, S1, S1["a"])
    for k in range(NB):
        if k not in OUTER and k not in range(OUTER.start - 2, OUTER.start) and k not in range(OUTER.stop, OUTER.stop + 2):
            gates(gm, k, R2F + R2T / 2, S1, S1["a"] * 0.92)
    pf.mesh_obj("colosseum_gates", gm, [iron], smooth=False)
    pf.mesh_obj("colosseum_terrace_railing", rm, [iron], smooth=False)
    em = bmesh.new()
    west_plaza(em)
    pf.mesh_obj("colosseum_west_plaza", em, [M[DIRT]], smooth=False)
    # the plan of the outer wall alone (published 188 x 156 m is the wall, not the plaza, gates or steps round it)
    import pf_checks
    ring = [(v.co.x, v.co.y) for v in o2.data.vertices if 2.0 <= v.co.z <= 40.0]
    long_, short = pf_checks._sides(ring) if len(ring) > 3 else (0.0, 0.0)
    return {"height": H, "measures": {"wall_long": long_, "wall_short": short}}
