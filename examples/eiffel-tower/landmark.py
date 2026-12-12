"""The Eiffel Tower, Paris: wrought-iron lattice tower, 1889. Modelled from published figures (RESEARCH.md).

Frame: metres, +x east, +y north, +z up, origin at the tower centre on the ground.
The four pillars stand on the compass axes; the square plan's faces point NE, SE, SW and NW. The model is built in
a face frame (u, v) = rotated 45 degrees, one pillar at the (+u, +v) corner, then turned about z four times.

Facts used (RESEARCH.md tags):
  base square 124.90 m outer side, inner spacing 74.24 m, pillar foot 25 m square           [M] fr.wikipedia
  outer half-side w(z): 62.45 m at 0, 35.35 m at 57.63, 20.48 m at 115.73, 9.33 m at 276.13  [D] from the plan sides
  floors 57.63 / 115.73 / 276.13 (3rd, enclosed) / 279.11 m (open deck); antenna top 330 m   [M]
  arches: 74 m diameter, 39 m high (radius 37 m springing about 2 m up)                      [M] [D]
  1st-floor pavilions (Eiffel, Ferrie, Madame Brasserie), 57.63 to 64 m, outlines from OSM   [OSM]
  paint: yellow-brown in three shades, darkest at the base                                    [M] paris.fr; hex [E]
"""
import bmesh, math
from mathutils import Vector, Matrix
import pf_core as pf
import pf_look as look

H = 330.0
F1, F2, F3, F4 = 57.63, 115.73, 276.13, 279.11
MERGE = 182.0                      # the four legs close into one shaft [E]: checked on the photos
S2 = math.sqrt(0.5)

KEEP_OUT = [(0.0, 0.0, 92.0)]      # the tower's own ground: mapped pillar outlines, kiosks and trees inside go


# Platform half-sides (official plan sides / 2) [M]; the structure itself is narrower than its platforms.
PL1, PL2, PL3 = 35.35, 20.48, 9.33
PIER = 3.5                         # half the 7 m footing block under each corner chord


def w(z):
    """Outer half-side of the structure at height z: exponential segments (Weidman and Pinelis 2004: the outline is
    piecewise exponential). Base 62.45 m [M]; 32 m at the 1st floor, 17.5 m at the 2nd and the shaft's 5.6 m under
    the 3rd floor are measured on the target photo cc_09 (face-on view, 1.81 to 1.89 px/m between the floors) [D]."""
    pts = ((0.0, 62.45), (F1, 32.0), (F2, 17.5), (F3, 5.6))
    if z >= F3:
        return 5.6
    for (z0, w0), (z1, w1) in zip(pts, pts[1:]):
        if z <= z1:
            k = math.log(w1 / w0) / (z1 - z0)
            return w0 * math.exp(k * (z - z0))
    return 5.6


def g(z):
    """Inner half-side: the open square between the legs. 37.12 m at the ground (74.24 m inner spacing)."""
    pts = ((0.0, 37.12), (F1, 17.0), (F2, 8.4), (MERGE, 0.0))
    if z >= MERGE:
        return 0.0
    for (z0, g0), (z1, g1) in zip(pts, pts[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            return g0 + (g1 - g0) * t
    return 0.0


def P(u, v, z, q=0):
    """Face frame (u, v) of quadrant q -> world. Quadrant 0 holds the north pillar."""
    a = q * math.pi / 2
    u, v = u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)
    return Vector(((u - v) * S2, (u + v) * S2, z))


class Kit:
    """Bars as raw vertex and face lists (tens of thousands: bmesh operators are far too slow for that), plus a
    bmesh for the few solid parts. Material slots: 0 iron, 1 stone, 2 glass, 3 deck, 4 lamp, 5 frieze, 6 frame,
    7 mesh fence, 8 mast."""

    def __init__(self):
        self.bm = bmesh.new()
        self.v, self.f, self.m = [], [], []
        self.n = 0

    def bar(self, a, b, wd, h=None, mat=0):
        d = b - a
        L = d.length
        if L < 0.05:
            return
        d = d / L
        t1 = d.cross(Vector((0, 0, 1)))
        if t1.length < 1e-3:
            t1 = Vector((1, 0, 0))
        t1.normalize()
        t2 = d.cross(t1)
        hw, hh = wd / 2, (h or wd) / 2
        k = len(self.v)
        for p in (a, b):
            for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                self.v.append(tuple(p + t1 * (s1 * hw) + t2 * (s2 * hh)))
        for i in range(4):
            j = (i + 1) % 4
            self.f.append((k + i, k + j, k + 4 + j, k + 4 + i))
            self.m.append(mat)
        self.f.append((k + 3, k + 2, k + 1, k))
        self.f.append((k + 4, k + 5, k + 6, k + 7))
        self.m += [mat, mat]
        self.n += 1

    def bars_object(self, name, mats):
        import bpy
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m_ in mats:
            me.materials.append(m_)
        me.polygons.foreach_set("material_index", self.m)
        me.update()
        return pf.link_obj(bpy.data.objects.new(name, me))

    def girder(self, a, b, depth, wd, side, mat=0, pitch=1.1):
        """A lattice girder from a to b: two flanges `depth` apart along `side`, a zigzag web between them. This is
        how every big member of the tower is built, and why it reads as lace from afar."""
        d = side.normalized() * depth / 2
        self.bar(a + d, b + d, wd, mat=mat)
        self.bar(a - d, b - d, wd, mat=mat)
        L = (b - a).length
        n = max(2, int(L / pitch))
        for i in range(n):
            p0 = a + (b - a) * (i / n)
            p1 = a + (b - a) * ((i + 1) / n)
            s = 1 if i % 2 == 0 else -1
            self.bar(p0 + d * s, p1 - d * s, wd * 0.45, mat=mat)

    def quad(self, pts, mat):
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = mat
        return f


def levels(z0, z1, n):
    return [z0 + (z1 - z0) * i / n for i in range(n + 1)]


def leg_section(z):
    """Corners (u, v) of the (+, +) leg's section at height z, outer corner first."""
    W, G = w(z), g(z)
    e = PIER * max(0.0, 1.0 - z / F1)    # the chords stand on 7 m masonry piers: inset them so the piers, not the chords, fill the 25 m foot
    W, G = W - e, G + e
    return [(W, W), (G, W), (G, G), (W, G)]


def chord_size(z):
    """Depth of a corner column's lattice box: about 3.2 m at the foot, 1.2 m at the 2nd floor [E, photos]."""
    return max(0.9, 3.2 - z * 0.0175)


def build_leg(K, q):
    """One pillar from the ground to where the legs merge: four corner chords, every face X-braced with lattice
    girders, a belt at every panel. Panels grow from about 6 m at the foot to 11 m near the merge."""
    zs = levels(0.0, F1, 9) + levels(F1, F2, 7)[1:] + levels(F2, MERGE, 6)[1:]
    for k in range(4):                                   # corner chords, bent at every panel point (the curve)
        for z0, z1 in zip(zs, zs[1:]):
            a, b = leg_section(z0)[k], leg_section(z1)[k]
            K.girder(P(a[0], a[1], z0, q), P(b[0], b[1], z1, q), chord_size(z0), max(0.3, chord_size(z0) * 0.28),
                     P(1, -1, 0, q) - P(0, 0, 0, q) if k in (0, 2) else P(1, 1, 0, q) - P(0, 0, 0, q), pitch=1.4)
    for z0, z1 in zip(zs, zs[1:]):
        s0, s1 = leg_section(z0), leg_section(z1)
        wd = max(0.28, 0.62 - z0 * 0.0024)
        dep = max(0.9, 1.9 - z0 * 0.006)
        for k in range(4):                               # the four faces of the leg
            a0, b0 = s0[k], s0[(k + 1) % 4]
            a1, b1 = s1[k], s1[(k + 1) % 4]
            A0, B0, A1, B1 = (P(p[0], p[1], z, q) for p, z in ((a0, z0), (b0, z0), (a1, z1), (b1, z1)))
            nrm = (B0 - A0).cross(A1 - A0)
            side = nrm.cross(A1 - B0) if nrm.length > 1e-6 else Vector((0, 0, 1))
            if (B0 - A0).length < 0.6:
                continue
            K.girder(A0, B1, dep, wd, (B0 - A0), pitch=0.9)      # St Andrew's cross of lattice girders
            K.girder(B0, A1, dep, wd, (B0 - A0), pitch=0.9)
            if z0 > 0.5:                                          # belt girder (the foot has its masonry pier)
                K.girder(A0, B0, dep * 0.8, wd * 0.9, Vector((0, 0, 1)), pitch=1.0)
            # the secondary lattice inside each panel: a smaller cross in each half and light ties
            M0, M1 = A0.lerp(B0, 0.5), A1.lerp(B1, 0.5)
            Mm = (A0 + B0 + A1 + B1) / 4
            for p_, q_ in ((A0, Mm), (B0, Mm), (A1, Mm), (B1, Mm), (M0, Mm), (M1, Mm)):
                K.bar(p_, q_, wd * 0.45)
            for i in (1, 2, 3):
                f = i / 4
                K.bar(A0.lerp(A1, f), B0.lerp(B1, f), wd * 0.3)


def build_shaft(K):
    """Above the merge: one square shaft, four corner chords on w(z), faces X-braced, a ring at every panel."""
    zs = levels(MERGE, F3, 12)
    for q in range(4):
        for z0, z1 in zip(zs, zs[1:]):
            c0, c1 = P(w(z0), w(z0), z0, q), P(w(z1), w(z1), z1, q)
            K.girder(c0, c1, 1.3, 0.42, P(1, -1, 0, q) - P(0, 0, 0, q), pitch=1.0)
            d0, d1 = P(w(z0), -w(z0), z0, q), P(w(z1), -w(z1), z1, q)
            K.girder(c0, d1, 0.9, 0.3, d0 - c0, pitch=0.8)
            K.girder(d0, c1, 0.9, 0.3, d0 - c0, pitch=0.8)
            K.girder(c0, d0, 0.8, 0.3, Vector((0, 0, 1)), pitch=0.9)
            for i in (1, 2):
                f = i / 3
                K.bar(c0.lerp(c1, f), d0.lerp(d1, f), 0.1)
    # the lift shaft up the middle: four guide columns and cross ties, seen through the lattice
    for su, sv in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        K.bar(P(2.2 * su, 2.2 * sv, F2), P(2.2 * su, 2.2 * sv, F3), 0.35)
    for z in levels(F2, F3, 24):
        for q in range(4):
            K.bar(P(2.2, 2.2, z, q), P(2.2, -2.2, z, q), 0.18)


def build_arches(K):
    """On each face, between the legs: an arch of 37 m radius springing about 2 m up, crown at 39 m, a lattice
    girder ring with a lattice spandrel up to the 1st-floor girder."""
    R, zc = 37.0, 2.0
    for q in range(4):
        def at(t, z):
            # t across the face (-1 .. 1 = leg to leg), on the face plane between the legs' middles at height z
            u = w(z) - 0.5 * (w(z) - g(z))
            return P(u, t * u, z, q) if False else P(u, t * 37.0, z, q)
        pts = []
        for i in range(37):
            a = math.pi * i / 36
            x, z = -R * math.cos(a), zc + R * math.sin(a)
            u = w(z) - 0.42 * (w(z) - g(z))
            pts.append(P(u, x, z, q))
        for a_, b_ in zip(pts, pts[1:]):
            K.girder(a_, b_, 3.4, 0.5, Vector((0, 0, 1)), pitch=0.8)
        # spandrel: vertical struts from the arch to the girder under the 1st floor, and a lattice of diagonals
        top = F1 - 7.5
        for i in range(2, 35, 2):
            a = math.pi * i / 36
            x, z = -R * math.cos(a), zc + R * math.sin(a)
            if z >= top:
                continue
            u0 = w(z) - 0.42 * (w(z) - g(z))
            u1 = w(top) - 0.42 * (w(top) - g(top))
            K.bar(P(u0, x, z, q), P(u1, x, top, q), 0.4)
            if i + 2 < 35:
                a2 = math.pi * (i + 2) / 36
                x2, z2 = -R * math.cos(a2), zc + R * math.sin(a2)
                if z2 < top:
                    K.bar(P(u0, x, z, q), P(w(top) - 0.42 * (w(top) - g(top)), x2, top, q), 0.25)
                    K.bar(P(w(z2) - 0.42 * (w(z2) - g(z2)), x2, z2, q), P(u1, x, top, q), 0.25)


def floor_girder(K, z_top, depth, half, q, mats, frieze=False):
    """The deep lattice girder round a floor, on one face (from leg to leg), and the floor's edge."""
    zb = z_top - depth
    hw = half
    a, b = P(hw, -hw, zb, q), P(hw, hw, zb, q)
    a1, b1 = P(hw, -hw, z_top, q), P(hw, hw, z_top, q)
    K.bar(a, b, 0.9)
    K.bar(a1, b1, 1.0)
    K.bar(a.lerp(a1, 0.5), b.lerp(b1, 0.5), 0.5)
    n = int(2 * hw / 1.8)
    for i in range(n + 1):
        f = i / n
        K.bar(a.lerp(b, f), a1.lerp(b1, f), 0.3)
        if i < n:
            K.bar(a.lerp(b, f), a1.lerp(b1, (i + 1) / n), 0.2)
            K.bar(a.lerp(b, (i + 1) / n), a1.lerp(b1, f), 0.2)
    if frieze:            # the band that carries the 72 names: a solid fascia under the deck edge
        o = P(0.35, 0, 0, q) - P(0, 0, 0, q)
        K.quad([a1.lerp(a, 0.42) + o, b1.lerp(b, 0.42) + o, b1 + o, a1 + o], 5)
        # small arcades along the girder's lower edge (the 1st floor's scalloped skirt)
        m = int(2 * hw / 4.6)
        for i in range(m):
            p0, p1 = a.lerp(b, i / m), a.lerp(b, (i + 1) / m)
            mid = (p0 + p1) / 2 + Vector((0, 0, 1.6))
            K.bar(p0, mid, 0.14)
            K.bar(mid, p1, 0.14)


def deck(K, z, outer, inner, thick, mat=3):
    """A square ring slab (u, v frame) with its central void."""
    for q in range(4):
        pts = [P(inner, -inner, z, q), P(outer, -outer, z, q), P(outer, outer, z, q), P(inner, inner, z, q)]
        K.quad(pts, mat)
        lo = [p - Vector((0, 0, thick)) for p in pts]
        K.quad(list(reversed(lo)), mat)
        K.quad([lo[1], lo[2], pts[2], pts[1]], mat)
    joists(K, z - thick, outer, inner)


def joists(K, z, outer, inner, step=3.2, size=0.45):
    """The steel grid under a floor (cross girders and ring girders), seen from below between the legs [E]."""
    zz = z - size * 0.6
    for q in range(4):
        n = int(2 * outer / step)
        for i in range(1, n):                        # girders running out from the void to the edge
            v = -outer + 2 * outer * i / n
            u0 = max(inner, abs(v))
            if outer - u0 > 1.0:
                K.bar(P(u0, v, zz, q), P(outer, v, zz, q), size)
        u = inner + step
        while u < outer - 0.5:                       # ring girders parallel to the face
            K.bar(P(u, -u, zz - size, q), P(u, u, zz - size, q), size)
            u += step


def railing(K, z, half, h=1.2, mat=2):
    """Glass balustrade (1st floor since 2014) or mesh fence, round a square edge."""
    for q in range(4):
        a, b = P(half, -half, z, q), P(half, half, z, q)
        K.quad([a, b, b + Vector((0, 0, h)), a + Vector((0, 0, h))], mat)
        K.bar(a + Vector((0, 0, h)), b + Vector((0, 0, h)), 0.08)
        n = int(2 * half / 1.6)
        for i in range(n + 1):
            p = a.lerp(b, i / n)
            K.bar(p, p + Vector((0, 0, h)), 0.06)


def pavilion(K, xy, z0, z1):
    """A glass pavilion on the 1st floor from its OSM outline (world x, y)."""
    pts = [Vector((x, y, z0)) for x, y in xy]
    top = [p + Vector((0, 0, z1 - z0)) for p in pts]
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        K.quad([pts[i], pts[j], top[j], top[i]], 2)
        n = max(1, int((pts[j] - pts[i]).length / 1.5))
        for k in range(n + 1):                      # mullions
            p = pts[i].lerp(pts[j], k / n)
            K.bar(p, p + Vector((0, 0, z1 - z0)), 0.07, mat=6)
    K.quad(top, 6)
    K.bar(top[0], top[1], 0.25, mat=6)


def build_top(K):
    """3rd floor (enclosed 276.13, open deck 279.11), the campanile and lantern, the antennas to 330 m."""
    s = PL3
    deck(K, F3, s, 2.6, 0.6)
    for q in range(4):                                           # the enclosed level: glazed walls, steel frame
        a, b = P(s - 0.6, -(s - 0.6), F3, q), P(s - 0.6, s - 0.6, F3, q)
        K.quad([a, b, b + Vector((0, 0, F4 - F3 - 0.2)), a + Vector((0, 0, F4 - F3 - 0.2))], 2)
        for i in range(9):
            p = a.lerp(b, i / 8)
            K.bar(p, p + Vector((0, 0, F4 - F3)), 0.12)
    deck(K, F4, s + 0.4, 0.5, 0.4)
    for q in range(4):                                           # the open deck's tall mesh fence
        a, b = P(s + 0.4, -(s + 0.4), F4, q), P(s + 0.4, s + 0.4, F4, q)
        K.quad([a, b, b + Vector((0, 0, 2.6)), a + Vector((0, 0, 2.6))], 7)
        K.bar(a + Vector((0, 0, 2.6)), b + Vector((0, 0, 2.6)), 0.1)
        for i in range(13):
            p = a.lerp(b, i / 12)
            K.bar(p, p + Vector((0, 0, 2.6)), 0.08)
    # campanile: four corner posts with arched heads to the lantern platform (about 287 m)
    zc = 287.0
    for q in range(4):
        c = P(4.2, 4.2, F4, q)
        K.girder(c, P(3.4, 3.4, zc, q), 0.5, 0.22, P(1, -1, 0, q) - P(0, 0, 0, q), pitch=0.8)
        a, b = P(3.4, 3.4, zc - 2.5, q), P(3.4, -3.4, zc - 2.5, q)
        prev = a
        for i in range(1, 9):
            t = i / 8
            p = a.lerp(b, t) + Vector((0, 0, 2.5 * math.sin(math.pi * t)))
            K.bar(prev, p, 0.2)
            prev = p
        K.bar(P(3.4, 3.4, zc, q), P(3.4, -3.4, zc, q), 0.3)
    pf.lathe(K.bm, [(3.9, zc), (3.9, zc + 0.5), (2.6, zc + 0.6), (2.4, zc + 4.0), (2.8, zc + 4.2), (2.8, zc + 4.8),
                    (2.0, zc + 6.5), (1.85, zc + 7.0)], seg=16, mat=0, cap_top=True)   # the lantern drum and cupola
    pf.lathe(K.bm, [(1.8, 294.0), (1.8, 300.0), (1.25, 300.2), (1.1, 312.0), (0.75, 312.2), (0.55, 324.0),
                    (0.22, 324.2), (0.12, 330.0), (0.02, 330.0)], seg=8, mat=8, cap_top=True)  # antenna mast
    for z in (303.0, 307.5, 316.0, 320.0):                       # antenna dishes and panels on the mast
        for k in range(3):
            a = 2 * math.pi * k / 3 + z
            K.bar(Vector((0, 0, z)), Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, z)), 0.08, mat=8)
            pf.cube(K.bm, (math.cos(a) * 1.7, math.sin(a) * 1.7, z + 0.6), (0.5, 0.25, 1.4), rotz=a, mat=8)


def footings(K):
    """Each leg stands on four masonry piers (16 in all) under its corner chords."""
    for q in range(4):
        for cu, cv in leg_section(0.0):
            c = P(cu, cv, 0.0, q)
            pf.cube(K.bm, (c.x, c.y, 1.0), (7.0, 7.0, 3.2), rotz=math.radians(45 + 90 * q), mat=1)


def paint():
    """Yellow-brown in three shades, darkest at the base and lightest at the top [M]; hex values estimated from
    the 2022-2024 photos [E]: #6B5738, #7F6842, #957C50."""
    def lin(h):
        return tuple(((int(h[i:i + 2], 16) / 255.0 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4))
    m, nt, out = pf.new_mat("eiffel_iron")
    gm = pf.geo(nt)
    _, _, z = pf.sep(nt, gm.outputs["Position"])
    zz = pf.maprange(nt, z, 0.0, 300.0, 0.0, 1.0)
    col = pf.ramp(nt, zz, [(0.0, lin("6B5738")), (0.4, lin("7F6842")), (1.0, lin("957C50"))])
    grime = pf.maprange(nt, pf.noise_t(nt, gm.outputs["Position"], 0.35, 4, 0.6), 0.3, 0.7, 0.86, 1.08)
    col = pf.mix(nt, 1.0, col, grime, "MULTIPLY")
    p = pf.principled(nt, col, 0.52, 0.0, spec=0.45)
    nt.links.new(p.outputs[0], out.inputs[0])
    pf.viewer_color(m, lin("7F6842"), 0.55, 0.0)
    # the web page is built in day mode and fades this in after dusk: export the floodlight colour always
    pf.viewer_emission(m, (1.0, 0.52, 0.16), float(pf.cfg("landmark_glow_web", 0.45)))
    if pf.tod() == "night":           # 336 sodium projectors inside the structure: warm amber, about 2000 K [M]
        pf.add_emission(m, (1.0, 0.52, 0.16), float(pf.cfg("landmark_glow", 1.3)))
    return m


BEACON = []


def night_extras(K):
    """Night only: the sparkle (about 20,000 flash bulbs, 5 minutes on the hour [M]) as small emissive cards spread
    over the lattice, each flashing at random a few times a second; and the beacon (4 xenon projectors, 80 km
    range [M]) as two opposed beams turning slowly from the top."""
    import bpy, random
    rng = random.Random(9)
    bm = bmesh.new()
    vs = K.v
    n = 0
    for k in range(0, len(vs) - 8, 8 * 4):                     # a bulb on every fourth bar, at its middle
        if n > 8000:
            break
        a, b = Vector(vs[k]), Vector(vs[k + 6])
        c = (a + b) / 2
        if c.z < 2.0 or c.z > 300.0:
            continue
        s_ = 0.35
        for d in ((s_, 0, 0), (0, s_, 0)):
            q = [c + Vector(d) * sx + Vector((0, 0, s_)) * sz for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f = bm.faces.new([bm.verts.new(p_) for p_ in q])
        n += 1
    m, nt, out = pf.new_mat("eiffel_sparkle")
    gm = pf.geo(nt)
    wn = pf.nd(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    snap = pf.VM(nt, "SNAP", gm.outputs["Position"], (1.5, 1.5, 1.5))
    nt.links.new(snap, wn.inputs["Vector"])
    tv = pf.time_value(nt, lambda t: math.floor(t * 14.0) * 0.6180339)
    flash = pf.M(nt, "GREATER_THAN", pf.M(nt, "FRACT", pf.M(nt, "ADD", pf.M(nt, "MULTIPLY", wn.outputs["Value"], 37.0), tv)), 0.80)
    em = pf.nd(nt, "ShaderNodeEmission", {"Color": (0.85, 0.92, 1.0, 1.0)})
    nt.links.new(pf.M(nt, "MULTIPLY", flash, float(pf.cfg("landmark_sparkle", 60.0))), em.inputs["Strength"])
    tr = pf.nd(nt, "ShaderNodeBsdfTransparent")
    mx = pf.nd(nt, "ShaderNodeMixShader")
    nt.links.new(flash, mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    o = pf.mesh_obj("eiffel_sparkle", bm, [m])
    o["pf_fx"] = 1
    o.visible_shadow = False
    # beacon: two long thin cones from the top, additive light, no shadow
    bm = bmesh.new()
    for sgn in (1, -1):
        r = bmesh.ops.create_cone(bm, cap_ends=False, segments=12, radius1=0.4, radius2=25.0, depth=2400.0,
                                  matrix=Matrix.Rotation(sgn * math.radians(2.0), 4, "Y") @ Matrix.Translation((sgn * 1200.0, 0, 0)) @ Matrix.Rotation(sgn * math.pi / 2, 4, "Y"))
    bm2 = bm
    bm_m, nt, out = pf.new_mat("eiffel_beacon")
    tc = pf.nd(nt, "ShaderNodeTexCoord")
    ox, oy, oz = pf.sep(nt, tc.outputs["Object"])
    fade = pf.M(nt, "POWER", pf.maprange(nt, pf.M(nt, "ABSOLUTE", ox), 0.0, 2400.0, 1.0, 0.0), 2.5)
    lw = pf.nd(nt, "ShaderNodeLayerWeight", {"Blend": 0.5})      # a thin shaft of lit haze: soft at its edges, never a solid bar
    soft = pf.M(nt, "POWER", pf.M(nt, "SUBTRACT", 1.0, lw.outputs["Facing"]), 2.0)
    em = pf.nd(nt, "ShaderNodeEmission", {"Color": (0.9, 0.95, 1.0, 1.0)})
    nt.links.new(pf.M(nt, "MULTIPLY", pf.M(nt, "MULTIPLY", fade, soft), float(pf.cfg("landmark_beam", 0.22))), em.inputs["Strength"])
    tr = pf.nd(nt, "ShaderNodeBsdfTransparent")
    ad = pf.nd(nt, "ShaderNodeAddShader")
    nt.links.new(tr.outputs[0], ad.inputs[0])
    nt.links.new(em.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], out.inputs[0])
    o = pf.mesh_obj("eiffel_beacon", bm2, [bm_m], loc=(0, 0, 291.0))
    o["pf_fx"] = 1
    o.visible_shadow = False
    BEACON.append(o)
    pf.log("eiffel: %d sparkle bulbs, beacon" % n)


def update(frame, t):
    """The film calls this every frame: the beacon turns (about one turn every 9 s) [E]."""
    for o in BEACON:
        o.rotation_euler = (0.0, 0.0, -t * 2 * math.pi / 9.0)


def build(mp):
    K = Kit()
    for q in range(4):
        build_leg(K, q)
    build_shaft(K)
    build_arches(K)
    # 1st floor: the deep girder with the names frieze, the deck and its void, the glass balustrade
    for q in range(4):
        floor_girder(K, F1, 7.5, PL1 - 0.8, q, None, frieze=True)
    deck(K, F1, PL1, g(F1) - 0.3, 0.8)
    railing(K, F1, PL1 - 0.1, 1.2)
    railing(K, F1, g(F1) - 0.2, 1.1)
    for xy in (((21.3, 4.3), (3.0, 22.3), (12.3, 31.6), (30.6, 13.6)),          # Pavillon Gustave Eiffel (NE)
               ((-13.6, -31.1), (-31.9, -13.1), (-22.6, -3.8), (-4.3, -21.8)),  # Pavillon Ferrie (SW)
               ((-21.1, 2.4), (-31.5, 12.3), (-13.3, 31.1), (-2.9, 21.1))):     # Madame Brasserie (NW)
        pavilion(K, xy, F1, 63.8)
    # 2nd floor: girder, two-level platform, kiosks, railing
    for q in range(4):
        floor_girder(K, F2, 6.0, PL2 - 0.8, q, None)
    deck(K, F2, PL2, 3.4, 0.7)
    railing(K, F2, PL2 - 0.1, 1.3)
    deck(K, F2 + 5.2, PL2 - 4.5, 3.4, 0.5)
    railing(K, F2 + 5.2, PL2 - 4.6, 1.2, mat=7)
    for q in range(4):
        a, b = P(PL2 - 7.0, -(PL2 - 10.0), F2, q), P(PL2 - 7.0, PL2 - 10.0, F2, q)
        K.quad([a, b, b + Vector((0, 0, 4.8)), a + Vector((0, 0, 4.8))], 2)
    # a slim gallery ring at the merge, as seen on the photos [E]
    for q in range(4):
        floor_girder(K, MERGE + 2.0, 2.0, w(MERGE) + 0.3, q, None)
    build_top(K)
    footings(K)
    iron = paint()
    stone = pf.simple_mat("eiffel_footing", (0.46, 0.43, 0.37), 0.8, bump=0.2)
    glass = look.mat_glass("eiffel_glass", (0.10, 0.13, 0.14), mullion=1.5)
    deck_m = pf.simple_mat("eiffel_deck", (0.20, 0.16, 0.10), 0.6)
    lampm = pf.simple_mat("eiffel_lamp", (0.8, 0.8, 0.75), 0.3)
    frieze = pf.simple_mat("eiffel_frieze", (0.20, 0.155, 0.085), 0.45, 0.3)
    frame = pf.simple_mat("eiffel_frame", (0.16, 0.13, 0.09), 0.5, 0.4)
    mesh = pf.simple_mat("eiffel_mesh", (0.14, 0.12, 0.09), 0.6)
    mast = pf.simple_mat("eiffel_mast", (0.55, 0.52, 0.48), 0.4, 0.3)
    if pf.tod() == "night":
        pf.add_emission(frieze, (1.0, 0.6, 0.25), 1.5)
        pf.add_emission(glass, (1.0, 0.75, 0.45), 0.6)
    pf.log("eiffel: %d bars" % K.n)
    if pf.tod() == "night" and pf.arg("export") != "web":
        night_extras(K)
    mats = [iron, stone, glass, deck_m, lampm, frieze, frame, mesh, mast]
    K.bars_object("eiffel_iron", mats)
    pf.mesh_obj("eiffel_parts", K.bm, mats, smooth=False)
    return {"height": H}
