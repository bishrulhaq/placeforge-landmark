"""Tokyo Tower, Minato, Tokyo: steel lattice tower, 1958. Modelled from published figures (RESEARCH.md), the mapped
leg feet and FootTown outline (map/osm.json) and the licensed photos cc_22 and cc_01 (refs/CREDITS.md).

Frame: metres, +x east, +y north, +z up, origin at the map pin on the ground. The tower's centre is at CX, CY (the
mean of the four mapped leg feet) and its square plan is turned TURN degrees from the compass axes.

Heights above the ground (RESEARCH.md; the famous 150 m and 250 m are above sea level):
  333.0 tip, 252.65 top of the steel body, 223.55 Top Deck floor, 125.0 and 120.0 Main Deck floors, 40 arch   [M]
  leg spacing 88.0 m centre to centre                                                                       [M]
  digital antenna drum 13 m across, 11 m high, under the steel top                                           [M]
Read off cc_22 (telephoto from Yebisu Garden Place, 5.62 px per metre; drum top lands on 252.7 m, so the scale
holds) and checked on cc_01 (6.0 px per metre). Both see the faces about 15 degrees off square, so a side shows
1.22 times its length                                                                                        [D]:
  half-side of the structure: 25.9 m at 47.8 m, 17.0 at 83.5, 11.4 at 119, 8.7 at 156, 5.3 at 215
  (one exponential, 0.0113 per metre, from the 44 m at the ground to the Main Deck: the published base fits it)
  panel points under the Main Deck: 40, 60, 77, 92, 105.5, 119 m
  Main Deck 119 to 130 m, about 29.5 m square at the roof, 24 m at the floor; Top Deck 223.5 to 232 m, 12 m
  paint: orange to 119, white deck, orange to 159, white to 183, orange to 217, white to 241, drum white then
  orange; antenna orange to 272, white to 304, orange to 314, mast above
"""
import bmesh, json, math, os
from mathutils import Vector
import pf_core as pf
import pf_look as look

H = 333.0
STEEL = 252.65
DECK0, DECK1, DECK_ROOF = 119.0, 125.0, 130.0
TOP0, TOP1 = 223.55, 232.0
ARCH = 40.0
CX, CY = 1.6, 1.3
TURN = math.radians(11.3)          # leg feet in the map: the east leg stands 11.3 degrees north of east
SPACING = 88.0                     # centre to centre of neighbouring legs [M]
KEEP_OUT = [(CX, CY, 66.0)]        # the tower's plot: mapped FootTown, feet and roof parts go, this file rebuilds them
MEASURES = {}

PROFILE = ((0.0, SPACING / 2), (47.8, 25.9), (83.5, 17.0), (119.0, 11.4), (156.0, 8.7), (215.0, 5.3), (STEEL, 3.8))
LOW = [0.0, 20.0, ARCH, 60.0, 77.0, 92.0, 105.5, DECK0]
BANDS = ((DECK0, 0), (DECK_ROOF, 1), (159.0, 0), (183.0, 1), (217.0, 0), (241.0, 1), (247.0, 1), (STEEL, 0),
         (272.0, 0), (304.0, 1), (314.0, 0), (H + 1, 0))       # (top of band, material: 0 orange, 1 white)


def w(z):
    """Half-side of the structure (leg centre lines) at height z: exponential between the measured points."""
    for (z0, w0), (z1, w1) in zip(PROFILE, PROFILE[1:]):
        if z <= z1:
            return w0 * math.exp(math.log(w1 / w0) / (z1 - z0) * (z - z0))
    return PROFILE[-1][1]


def paint(z):
    for top, m in BANDS:
        if z < top:
            return m
    return 0


def P(u, v, z):
    """Tower frame (u, v across the faces) -> world."""
    c, s = math.cos(TURN), math.sin(TURN)
    d = math.sqrt(0.5)                               # the legs stand on the frame's diagonals
    a, b = (u - v) * d, (u + v) * d
    return Vector((CX + a * c - b * s, CY + a * s + b * c, z))


class Kit:
    """Bars as raw vertex and face lists (bmesh operators are far too slow for thousands of members)."""

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def bar(self, a, b, wd, mat=None):
        d = b - a
        L = d.length
        if L < 0.05:
            return
        mat = paint((a.z + b.z) / 2) if mat is None else mat
        d = d / L
        t1 = d.cross(Vector((0, 0, 1)))
        if t1.length < 1e-3:
            t1 = Vector((1, 0, 0))
        t1.normalize()
        t2 = d.cross(t1)
        k = len(self.v)
        for p in (a, b):
            for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                self.v.append(tuple(p + t1 * (s1 * wd / 2) + t2 * (s2 * wd / 2)))
        for i in range(4):
            j = (i + 1) % 4
            self.f.append((k + i, k + j, k + 4 + j, k + 4 + i))
        self.f += [(k + 3, k + 2, k + 1, k), (k + 4, k + 5, k + 6, k + 7)]
        self.m += [mat] * 6

    def split(self, a, b, wd, n=1):
        """A bar that crosses paint bands is cut where they meet."""
        cuts = sorted({t for top, _ in BANDS for t in [(top - a.z) / (b.z - a.z)] if 0.02 < t < 0.98} if abs(b.z - a.z) > 0.5 else set())
        pts = [a] + [a.lerp(b, t) for t in cuts] + [b]
        for p, q in zip(pts, pts[1:]):
            self.bar(p, q, wd)

    def girder(self, a, b, depth, wd, side, pitch=2.2):
        """A lattice girder: two flanges `depth` apart along `side`, a zigzag web between."""
        d = side.normalized() * depth / 2
        self.split(a + d, b + d, wd)
        self.split(a - d, b - d, wd)
        n = max(2, int((b - a).length / pitch))
        for i in range(n):
            s = 1 if i % 2 == 0 else -1
            self.bar(a.lerp(b, i / n) + d * s, a.lerp(b, (i + 1) / n) - d * s, wd * 0.5)

    def obj(self, name, mats):
        import bpy
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m_ in mats:
            me.materials.append(m_)
        me.polygons.foreach_set("material_index", self.m)
        me.update()
        return pf.link_obj(bpy.data.objects.new(name, me))


CORNERS = ((1, 1), (-1, 1), (-1, -1), (1, -1))


def leg_w(z):
    """Side of one leg's own box section."""
    return max(1.1, 7.5 * math.exp(-z / 95.0))


def tower(K):
    zs = LOW + [DECK_ROOF] + [DECK_ROOF + (STEEL - DECK_ROOF) * i / 14 for i in range(1, 15)]
    for z0, z1 in zip(zs, zs[1:]):
        a0, a1, s0, s1 = w(z0), w(z1), leg_w(z0) / 2, leg_w(z1) / 2
        chord = max(0.28, 0.9 - z0 * 0.0026)
        for cu, cv in CORNERS:                                   # four legs, each a box of four chords, laced
            sec0 = [P(cu * a0 + du * s0, cv * a0 + dv * s0, z0) for du, dv in CORNERS]
            sec1 = [P(cu * a1 + du * s1, cv * a1 + dv * s1, z1) for du, dv in CORNERS]
            n = max(1, int(round((z1 - z0) / max(2.0, leg_w(z0) * 0.9))))
            for k in range(4):
                K.split(sec0[k], sec1[k], chord)
                j = (k + 1) % 4
                for i in range(n):
                    p0, p1 = sec0[k].lerp(sec1[k], i / n), sec0[k].lerp(sec1[k], (i + 1) / n)
                    q0, q1 = sec0[j].lerp(sec1[j], i / n), sec0[j].lerp(sec1[j], (i + 1) / n)
                    K.bar(p0, q1, chord * 0.42)
                    K.bar(p0, q0, chord * 0.42)
                    if z0 < DECK0:
                        K.bar(q0, p1, chord * 0.42)
        if z0 < ARCH - 0.1:
            continue                                             # under the arch the legs stand free
        gd, gw = max(0.7, 2.6 - z0 * 0.009), max(0.2, 0.5 - z0 * 0.0013)
        for i in range(4):                                       # the four faces
            (u0, v0), (u1, v1) = CORNERS[i], CORNERS[(i + 1) % 4]
            A0, B0, A1, B1 = P(u0 * a0, v0 * a0, z0), P(u1 * a0, v1 * a0, z0), P(u0 * a1, v0 * a1, z1), P(u1 * a1, v1 * a1, z1)
            K.girder(A0, B0, gd, gw, Vector((0, 0, 1)))          # the belt at every panel point
            if DECK0 - 0.1 < z0 < DECK_ROOF - 0.1:
                continue                                         # the Main Deck fills this panel
            M0, M1 = A0.lerp(B0, 0.5), A1.lerp(B1, 0.5)
            if z0 < DECK0:                                       # big panels: a cross in each half and a post between
                side = (B0 - A0)
                for p, q in ((A0, M1), (M0, A1), (M0, B1), (B0, M1)):
                    K.girder(p, q, gd * 0.55, gw * 0.8, side, pitch=3.0)
                K.split(M0, M1, gw * 1.3)
                K.bar(A0.lerp(A1, 0.5), M0.lerp(M1, 0.5), gw * 0.6)
                K.bar(B0.lerp(B1, 0.5), M0.lerp(M1, 0.5), gw * 0.6)
            else:
                K.split(A0, B1, gw * 1.2)
                K.split(B0, A1, gw * 1.2)
    a = w(STEEL)
    for i in range(4):
        (u0, v0), (u1, v1) = CORNERS[i], CORNERS[(i + 1) % 4]
        K.girder(P(u0 * a, v0 * a, STEEL), P(u1 * a, v1 * a, STEEL), 0.7, 0.2, Vector((0, 0, 1)))


def arches(K):
    """Between the feet, on each face: a lattice arch springing 6 m up the legs, crown under the 40 m belt."""
    for i in range(4):
        (u0, v0), (u1, v1) = CORNERS[i], CORNERS[(i + 1) % 4]
        pts = []
        for k in range(17):
            t = k / 16
            z = 6.0 + (ARCH - 3.0 - 6.0) * math.sin(math.pi * t)
            a = w(z) - leg_w(z) * 0.5
            e = -1 + 2 * t                                       # along the face, leg to leg
            mu, mv = (u0 + u1) / 2, (v0 + v1) / 2                # the face's outward direction
            tu, tv = (u1 - u0) / 2, (v1 - v0) / 2
            pts.append(P(mu * a + tu * a * e, mv * a + tv * a * e, z))
        for p, q in zip(pts, pts[1:]):
            K.girder(p, q, 2.2, 0.42, Vector((0, 0, 1)), pitch=2.4)
        a40 = w(ARCH)
        for k in (4, 6, 8, 10, 12):                              # spandrel posts up to the belt
            e = -1 + 2 * k / 16
            top = P((u0 + u1) / 2 * a40 + (u1 - u0) / 2 * a40 * e, (v0 + v1) / 2 * a40 + (v1 - v0) / 2 * a40 * e, ARCH)
            K.bar(pts[k], top, 0.35)


def antenna(K, bm):
    """Above the steel body: a square lattice mast to 314 m, then the pole to the tip."""
    zs = [STEEL + (314.0 - STEEL) * i / 12 for i in range(13)]
    half = lambda z: 2.2 - 1.5 * (z - STEEL) / (314.0 - STEEL)
    for z0, z1 in zip(zs, zs[1:]):
        for i in range(4):
            (u0, v0), (u1, v1) = CORNERS[i], CORNERS[(i + 1) % 4]
            A0, B0, A1, B1 = (P(u * half(z), v * half(z), z) for u, v, z in ((u0, v0, z0), (u1, v1, z0), (u0, v0, z1), (u1, v1, z1)))
            K.split(A0, A1, 0.26)
            K.bar(A0, B0, 0.14)
            K.bar(A0, B1, 0.12)
            K.bar(B0, A1, 0.12)
    for z in (262.0, 281.0, 296.0):                              # antenna panels on the mast
        for i in range(4):
            u, v = CORNERS[i]
            K.bar(P(u * (half(z) + 0.9), v * (half(z) + 0.9), z), P(u * (half(z) + 0.9), v * (half(z) + 0.9), z + 7.0), 0.5)
    for z0, z1, r, m in ((314.0, 322.0, 0.45, 0), (322.0, 328.0, 0.32, 1), (328.0, H, 0.2, 0)):
        pf.lathe(bm, [(r, z0), (r * 0.8, z1)], seg=10, mat=m, cap_top=True)


def box(bm, half0, half1, z0, z1, mat, cap=True):
    """A square prism in the tower frame, turned 45 degrees to it like the decks (their sides face the tower's faces)."""
    lo = [bm.verts.new(P(u * half0, v * half0, z0)) for u, v in CORNERS]
    hi = [bm.verts.new(P(u * half1, v * half1, z1)) for u, v in CORNERS]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = mat
    if cap:
        bm.faces.new(hi).material_index = mat
        bm.faces.new(lo[::-1]).material_index = mat


def decks(bm):
    """Main Deck: two storeys, white, wider at the roof than at the floor, a band of glass round each storey.
    Top Deck: a small glazed room on a platform. Digital antenna drum under the steel top."""
    s = math.sqrt(0.5)                                            # P() puts (u, u) on a leg: decks use the same corners
    f0, f1 = 12.0, 14.75                                          # half-sides 12 m (floor) and 14.75 m (roof)
    k = lambda z: (f0 + (f1 - f0) * (z - DECK0) / (DECK_ROOF - DECK0))
    for z0, z1, m in ((DECK0, 120.6, 2), (120.6, 123.6, 3), (123.6, 125.6, 2), (125.6, 128.6, 3), (128.6, DECK_ROOF, 2)):
        box(bm, k(z0), k(z1), z0, z1, m)
    box(bm, 15.1, 15.1, DECK_ROOF, DECK_ROOF + 0.5, 2)            # roof edge
    box(bm, 10.0, 10.0, DECK_ROOF + 0.5, DECK_ROOF + 4.0, 2)        # plant on the roof
    for z0, z1, h0, h1, m in ((TOP0 - 1.2, TOP0, 7.2, 7.2, 2), (TOP0, TOP0 + 1.0, 6.05, 6.05, 2), (TOP0 + 1.0, TOP0 + 3.6, 6.05, 6.05, 3),
                              (TOP0 + 3.6, TOP1, 6.05, 6.4, 2)):
        box(bm, h0, h1, z0, z1, m)
    for z0, z1, m in ((241.0, 246.6, 2), (246.6, STEEL, 4)):       # the drum: 13 m across, 11 m high [M]
        pf.lathe(bm, [(0.1, z0), (6.5, z0), (6.5, z1), (0.1, z1)], seg=32, mat=m)
    for z in (136.0, 141.0, 147.0):                               # microwave dishes above the Main Deck
        for u, v in ((1, 0.2), (-1, -0.3)):
            a = w(z) + 1.0
            pf.lathe(bm, [(0.05, 0.0), (1.3, 0.35)], seg=14, mat=2)
            for vert in bm.verts[-28:]:
                x, y, zz = vert.co
                vert.co = P(u * a, v * a, z) + Vector((x, zz * u, y))


def shaft(K, bm):
    """The lift shaft from FootTown's roof to the Main Deck: three cars in a braced frame, dark."""
    box(bm, 3.4, 3.4, 20.0, DECK0, 5, cap=False)
    for z in [20.0 + i * 5.5 for i in range(19)]:
        for i in range(4):
            (u0, v0), (u1, v1) = CORNERS[i], CORNERS[(i + 1) % 4]
            K.bar(P(u0 * 4.8, v0 * 4.8, z), P(u1 * 4.8, v1 * 4.8, z), 0.3, mat=0)
    for u, v in CORNERS:
        K.bar(P(u * 4.8, v * 4.8, 20.0), P(u * 4.8, v * 4.8, DECK0), 0.45, mat=0)
    for z in (53.0, 88.0):                                        # escape walkways from the shaft out to the legs [M]
        for u, v in CORNERS:
            K.bar(P(u * 4.8, v * 4.8, z), P(u * w(z), v * w(z), z), 0.9, mat=0)


def foot_town(bm, mp):
    """FootTown: the mapped outline, five storeys, dark brown since 2005. Leg feet: concrete blocks."""
    try:
        osm = json.load(open(os.path.join(pf.PROJECT, "map", "osm.json")))
        out = next(b["p"] for b in osm["buildings"] if b.get("name_en") == "Tokyo Tower")
    except Exception:
        out = [(-43, -44), (45, -44), (45, 40), (-43, 40)]
    pf.extrude(bm, [tuple(p) for p in out], 0.0, 19.0, mat=6)
    pf.extrude(bm, [tuple(p) for p in out], 19.0, 20.0, mat=7)
    r = SPACING / 2
    feet = []
    for u, v in CORNERS:
        c = P(u * r, v * r, 0.0)
        feet.append(c)
        pf.cube(bm, (c.x, c.y, 3.5), (10.5, 10.5, 7.0), rotz=TURN + math.pi / 4, mat=7)
    MEASURES["leg_spacing"] = (feet[0] - feet[1]).length          # as built: centre to centre of neighbouring feet


def build(mp):
    lin = lambda h: tuple(((int(h[i:i + 2], 16) / 255.0) ** 2.2) for i in (0, 2, 4))
    orange = pf.simple_mat("tt_orange", lin("E8501E"), 0.5, 0.1)
    white = pf.simple_mat("tt_white", lin("ECEAE4"), 0.5, 0.1)
    deck = pf.simple_mat("tt_deck", lin("E6E4DE"), 0.6)
    glass = pf.simple_mat("tt_glass", (0.03, 0.05, 0.07), 0.12, 0.6)
    drum = pf.simple_mat("tt_drum_orange", lin("E8501E"), 0.5, 0.1)
    dark = pf.simple_mat("tt_shaft", (0.16, 0.15, 0.15), 0.6, 0.2)       # the lift shaft reads dark grey through the lattice (cc_22)
    brown = pf.simple_mat("tt_foottown", lin("4A3A32"), 0.8)
    conc = pf.simple_mat("tt_concrete", (0.5, 0.5, 0.48), 0.9)
    mats = [orange, white, deck, glass, drum, dark, brown, conc]
    K = Kit()
    bm = bmesh.new()
    tower(K)
    arches(K)
    shaft(K, bm)
    KA = Kit()
    antenna(KA, bm)
    decks(bm)
    base = bmesh.new()
    foot_town(base, mp)
    if pf.tod() == "night":                                       # Landmark Light, winter: warm orange floodlight on the steel
        pf.add_emission(orange, (1.0, 0.45, 0.12), 1.4)
        pf.add_emission(white, (1.0, 0.75, 0.5), 1.0)
        pf.add_emission(drum, (1.0, 0.45, 0.12), 1.4)
        pf.add_emission(glass, (1.0, 0.85, 0.6), 1.2)
    for m, c in ((orange, (1.0, 0.45, 0.12)), (white, (1.0, 0.75, 0.5)), (drum, (1.0, 0.45, 0.12)), (glass, (1.0, 0.85, 0.6))):
        pf.viewer_emission(m, c, 0.5)
    K.obj("tt_steel", mats)
    KA.obj("tt_antenna", mats)
    pf.mesh_obj("tt_parts", bm, mats, smooth=False)
    pf.mesh_obj("tt_foottown", base, mats, smooth=False)
    return {"height": H}
