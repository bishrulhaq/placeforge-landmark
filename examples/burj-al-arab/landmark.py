"""Burj Al Arab, Dubai, after refs/cc_02 (the north side, 2015), cc_03 (the sail from inland, 2014), cc_24 (the foot, 2011) and cc_01
(night, 2013). Local frame: u runs from the mast towards the sail (local +y, compass 127), v across (local +x). z is metres above the sea:
the island deck is at 5.5 and the tip of the mast at 321."""
import bmesh, json, math, os, sys
from mathutils import Vector
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "place.json")))["landmark"]
AT, BEAR = tuple(P.get("centre", (-50.0, 42.0))), float(P.get("bearing", 127.0))
KEEP_OUT = [(0.0, 0.0, 140.0)]
Z0, ROOF, TIP = 5.5, 211.0, 321.0
FLOORS = [18.0 + 7.42 * i for i in range(27)]          # 26 floors of suites above the lobby, up to 211
WHITE, SAIL, GLASS, DARK, PALE, GOLD, SAIL2 = range(7)
# the night show on the sail: one colour after another, white first
SHOW = [(0.85, 0.88, 1.0), (0.05, 0.16, 1.0), (0.42, 0.07, 1.0), (1.0, 0.06, 0.42), (0.02, 0.75, 0.70), (1.0, 0.42, 0.05)]
UW = [(5, 78), (60, 82), (120, 76), (170, 66), (196, 56), (212, 50)]          # the front end of the two wings
UF = [(5, 92), (40, 97), (80, 98), (130, 92), (170, 80), (196, 68), (212, 60)]          # the belly of the sail
ARC_U = [(5, 60), (80, 66), (134, 61), (195, 49), (240, 33), (262, 20), (276, 3)]
ARC_V = [(5, 40), (40, 45), (90, 46), (140, 41), (200, 30), (250, 13), (276, 2.6)]


def W(u, z):
    """Half width of the V's outer face at u metres from the mast."""
    uw = lerp(UW, z)
    return 4.0 + (0.414 * uw - 1.0) * u / uw


def to_world(u, v, z):
    a = -math.radians(BEAR)
    return (AT[0] + v * math.cos(a) - u * math.sin(a), AT[1] + v * math.sin(a) + u * math.cos(a), z)


def pts(u, v, z):
    return Vector((v, u, z))


def quad(bm, q, m, smooth=False):
    f = bm.faces.new([bm.verts.new(p) for p in q])
    f.material_index, f.smooth = m, smooth


def bar(bm, a, b, r0, r1=None, n=6, m=WHITE):
    prism(bm, a, b, r0, r1, n, m, n > 6, True)


def wing_ring(s, z):
    uw = lerp(UW, z)
    w = W(uw, z)
    r = [pts(0, s * 3.9, z), pts(uw, s * w, z), pts(uw - 2.0, s * max(w - 14.0, 5.0), z), pts(20, s * 3.0, z)]
    return r if s > 0 else r[::-1]


def outside(bm, a, b, z0, z1, off, m):
    """A panel proud of a wall that runs from a to b (u, v), on the side away from the axis."""
    (u0, v0), (u1, v1) = a, b
    d = Vector((v1 - v0, u1 - u0, 0)).normalized()
    n = Vector((-d.y, d.x, 0))
    mid = Vector(((v0 + v1) / 2, (u0 + u1) / 2, 0))
    if n.dot(mid - Vector((0, 40, 0))) < 0:
        n = -n
    A, B = Vector((v0, u0, 0)), Vector((v1, u1, 0))
    loft(bm, [[A - n * 0.1 + Vector((0, 0, z)), B - n * 0.1 + Vector((0, 0, z)), B + n * off + Vector((0, 0, z)), A + n * off + Vector((0, 0, z))] for z in (z0, z1)], m)


def build(mp):
    white = mat("ba_white", (0.90, 0.90, 0.87), 0.45, 0.0, (0.35, 0.45, 1.0), 0.22)
    sail = mat("ba_sail", (0.93, 0.91, 0.86), 0.65, 0.0, (0.85, 0.88, 1.0), 0.55)
    sail2 = mat("ba_sail_bay", (0.90, 0.88, 0.83), 0.65, 0.0, (0.85, 0.88, 1.0), 0.40)
    pf.viewer_show(sail, SHOW, step=5.0, fade=1.5, strength=0.55)
    pf.viewer_show(sail2, SHOW, step=5.0, fade=1.5, strength=0.36)
    glass = mat("ba_glass", (0.085, 0.215, 0.33), 0.10, 0.50, (1.0, 0.78, 0.45), 0.10)
    dark = mat("ba_dark", (0.030, 0.050, 0.075), 0.15, 0.5)
    pale = mat("ba_pale", (0.52, 0.56, 0.60), 0.4, 0.2)
    gold = mat("ba_gold", (0.75, 0.52, 0.16), 0.3, 0.9, (1.0, 0.7, 0.3), 0.6)
    mats = [white, sail, glass, dark, pale, gold, sail2]
    pf.viewer_facade(glass, floor=3.71, panel=2.2, sill=0.08, fin=0.05, spandrel=(0.09, 0.22, 0.34), fin_color=(0.55, 0.62, 0.68), lit=0.42, lit_color=(1.0, 0.75, 0.42))

    # the two wings of the V: blue glass, with a white slab at every floor on the sides and the front ends
    b = bmesh.new()
    zs = [Z0] + FLOORS
    for s in (-1, 1):
        loft(b, [wing_ring(s, z) for z in zs], GLASS)
        for z in FLOORS:
            uw = lerp(UW, z)
            w = W(uw, z)
            outside(b, (0, s * 3.9), (uw, s * w), z - 1.9, z + 0.6, 0.45, WHITE)
            outside(b, (uw, s * w), (uw - 2.0, s * max(w - 14.0, 5.0)), z - 1.9, z + 0.6, 0.45, WHITE)
        for z0, z1 in zip(zs, zs[1:]):                                              # the white corner posts
            for u_of, v_of in ((lambda z: lerp(UW, z) + 0.2, lambda z: s * W(lerp(UW, z), z)), (lambda z: lerp(UW, z) - 1.8, lambda z: s * max(W(lerp(UW, z), z) - 14.0, 5.0))):
                bar(b, pts(u_of(z0), v_of(z0), z0), pts(u_of(z1), v_of(z1), z1 + 0.2), 0.55, n=4)
    # the roof between the wings
    uw = lerp(UW, ROOF)
    w = W(uw, ROOF)
    loft(b, [[pts(0, -3.9, z), pts(uw, -w, z), pts(uw + 3, 0, z), pts(uw, w, z), pts(0, 3.9, z)] for z in (ROOF - 0.4, ROOF + 1.2)], PALE)
    for s in (-1, 1):
        bar(b, pts(0, s * 3.9, ROOF + 2.2), pts(uw, s * w, ROOF + 2.2), 0.25, n=4)
        bar(b, pts(uw, s * w, ROOF + 2.2), pts(uw + 3, 0, ROOF + 2.2), 0.25, n=4)
        for i in range(9):
            u = uw * i / 8
            bar(b, pts(u, s * (3.9 + (w - 3.9) * i / 8), ROOF + 1.0), pts(u, s * (3.9 + (w - 3.9) * i / 8), ROOF + 2.4), 0.12, n=4)
    for u, v, lu, lv in ((14, 0, 10, 5), (28, -6, 6, 5), (28, 6, 6, 5), (38, 0, 5, 9)):
        box(b, v - lv / 2, u - lu / 2, v + lv / 2, u + lu / 2, ROOF + 1.1, ROOF + 3.4, PALE)
        box(b, v - lv / 2 + 0.6, u - lu / 2 + 0.6, v + lv / 2 - 0.6, u + lu / 2 - 0.6, ROOF + 3.35, ROOF + 3.9, DARK)
    # dark glass behind the head of the sail, with its two white struts up to the helipad
    uw = lerp(UW, 196)
    hs = W(uw, 196) - 13.0
    quad(b, [pts(uw - 1, -hs - 2, 193), pts(uw - 1, hs + 2, 193), pts(lerp(UW, ROOF) - 1, hs + 1, ROOF), pts(lerp(UW, ROOF) - 1, -hs - 1, ROOF)], DARK)
    for s in (-1, 1):
        bar(b, pts(uw + 10, s * (hs - 1), 196.5), pts(57, 0, 209), 0.55)
    done("ba_wings", b, mats, BEAR, AT)

    # the sail: a double skin of white fabric in bays, each bay bellying out between its two steel trusses
    b = bmesh.new()
    NV, SEG, Z_TOP, Z_BOT = 16, 5, 196.0, 18.0
    seams = [Z_BOT + (Z_TOP - Z_BOT) * i / 13 for i in range(14)]

    def sail_pt(z, t, puff):
        uw, uf = lerp(UW, z), lerp(UF, z)
        hs = W(uw, z) - 13.0
        return pts(uw - 1.6 + (uf - uw + 1.6) * (1 - t * t) + puff * (1 - 0.5 * t * t), t * hs, z)
    rows = []
    for a, c in zip(seams, seams[1:]):
        for k in range(SEG + (1 if c == seams[-1] else 0)):
            f = k / SEG
            rows.append([b.verts.new(sail_pt(a + (c - a) * f, -1 + 2 * i / NV, 2.9 * math.sin(math.pi * f) ** 0.55)) for i in range(NV + 1)])
    for A, B in zip(rows, rows[1:]):
        for i in range(NV):
            f = b.faces.new((A[i + 1], A[i], B[i], B[i + 1]))
            f.material_index, f.smooth = SAIL if (rows.index(A) // SEG) % 2 == 0 else SAIL2, True
    for z in seams:
        line = [sail_pt(z, -1 + 2 * i / 10, 0.15) for i in range(11)]
        for p, q in zip(line, line[1:]):
            bar(b, p, q, 0.32, n=5, m=PALE)
    for i in (0, NV):                                                               # the edge cables, on the skin
        line = [v.co.copy() for v in [r[i] for r in rows]]
        for p, q in zip(line, line[1:]):
            bar(b, p, q, 0.5, n=5)
    done("ba_sail", b, mats, BEAR, AT)

    # the exoskeleton: a great bowed leg each side, horizontal braces every 63 m and one long diagonal in each bay
    b = bmesh.new()
    arc = lambda s, z: pts(lerp(ARC_U, z), s * lerp(ARC_V, z), z)
    az = [5.0, 20, 40, 60, 80, 100, 120, 134, 150, 165, 180, 195, 210, 225, 240, 252, 262, 270, 276]
    for s in (-1, 1):
        for z0, z1 in zip(az, az[1:]):
            r = lambda z: lerp([(5, 3.5), (140, 3.1), (276, 1.5)], z)
            prism(b, arc(s, z0), arc(s, z1 + 0.15), r(z0), r(z1), 4, WHITE, False, True, math.pi / 4)
        face = lambda u, z: pts(u, s * (W(u, z) + 1.4), z)
        for z in (69.0, 134.0, 195.0):
            bar(b, pts(1, s * 4.6, z), face(lerp(ARC_U, z), z + 2), 1.25, n=4)
            bar(b, face(lerp(ARC_U, z), z + 2), arc(s, z + 2), 1.1, n=4)
        for z0, z1 in ((20.0, 69.0), (71.0, 134.0), (136.0, 195.0)):
            u1 = lerp(ARC_U, z1) - 2
            bar(b, face(u1, z1 - 1), face(3, z0 + 2), 0.85, n=6)
            bar(b, face(u1 * 0.5 + 2, (z0 + z1) / 2), face(2, z1 - 3), 0.45, n=5)
        for i in range(1, 27, 2):                                                    # short ties from the leg to the wing
            z = FLOORS[i]
            bar(b, arc(s, z), face(lerp(ARC_U, z) - 4, z), 0.38, n=5)
        bar(b, pts(2, s * 3, 240), arc(s, 238), 0.8, n=4)
    done("ba_frame", b, mats, BEAR, AT)

    # the mast: a white concrete spine, the lift shaft's dark glass behind it, the blade above the roof and the needle
    b = bmesh.new()
    loft(b, [rect(0, -2.5, 9.0, 12.0, Z0), rect(0, -2.5, 8.6, 11.0, 150), rect(0, -2.0, 7.4, 9.0, 214)], WHITE)
    for z in FLOORS:
        box(b, -4.55, -8.3, 4.55, 3.4, z - 0.12, z + 0.12, PALE) if z < 150 else None
    box(b, -1.6, -10.2, 1.6, -7.2, Z0, 200, DARK)
    loft(b, [rect(0, -1.5, 4.6, 8.0, 213), rect(0, -1.0, 3.6, 6.4, 258), rect(0, 0.0, 2.4, 3.4, 280)], WHITE)
    lathe(b, [(1.35, 279), (1.1, 292), (0.75, 306), (0.28, 320), (0.06, TIP)], 0, 0, 10, WHITE)
    for z in (222, 231, 240, 249):
        bar(b, pts(2, -2.0, z), pts(2, 2.0, z + 7), 0.3, n=4, m=PALE)
    done("ba_mast", b, mats, BEAR, AT)

    # Al Muntaha, the restaurant slung across the mast 200 m up: a long lens with a band of windows
    b = bmesh.new()

    def lens(z, k, n=40):
        return [pts(-10.5 + 9.0 * k * math.sin(2 * math.pi * i / n), 25.0 * k * math.cos(2 * math.pi * i / n), z) for i in range(n)][::-1]
    for z0, k0, z1, k1, m in ((194.5, 0.40, 197.0, 0.86, WHITE), (197.0, 0.86, 198.2, 1.0, WHITE), (198.2, 0.96, 201.8, 0.99, DARK), (201.8, 1.02, 203.2, 0.97, WHITE), (203.2, 0.97, 204.6, 0.60, PALE)):
        loft(b, [lens(z0, k0), lens(z1, k1)], m)
    done("ba_muntaha", b, mats, BEAR, AT)

    # the helipad: a thin flat round deck, held out over the head of the sail by slanted struts (no solid cone under it)
    b = bmesh.new()
    lathe(b, [(0.05, 210.9), (11.5, 211.1), (12.0, 211.5), (12.0, 212.3), (0.05, 212.3)], 0, 67, 40, WHITE, False)
    lathe(b, [(12.05, 211.6), (12.05, 212.05)], 0, 67, 40, PALE, False)
    lathe(b, [(7.6, 212.36), (9.0, 212.36)], 0, 67, 40, PALE, False)
    for x0 in (-2.6, 2.0):
        box(b, x0, 64.0, x0 + 0.6, 70.0, 212.28, 212.42, GOLD)
    box(b, -2.0, 66.7, 2.0, 67.3, 212.28, 212.42, GOLD)
    for s in (-1, 1):
        foot = pts(52.0, s * 4.0, 196.0)
        for u, v in ((74.0, 7.0), (66.0, 9.5), (59.0, 6.0)):
            bar(b, foot, pts(u, s * v, 211.1), 0.5)
        bar(b, pts(48, s * 7, ROOF), pts(57, s * 7, 211.4), 0.7)
        bar(b, pts(57, s * 7, 211.4), pts(74.0, s * 7, 211.1), 0.4, n=4)
    bar(b, pts(52, -4, 196), pts(52, 4, 196), 0.5)
    done("ba_helipad", b, mats, BEAR, AT)

    # the foot: a glass lobby under a white curved canopy
    b = bmesh.new()

    def plan(k, z, out=0.0):
        arcp = [pts(54 + (44 + out) * math.cos(math.radians(a)) * k, (41 + out) * math.sin(math.radians(a)) * k, z) for a in range(-90, 91, 12)]
        return [pts(0, -5 - out, z)] + arcp + [pts(0, 5 + out, z)]
    loft(b, [plan(1.0, Z0 - 0.2), plan(1.0, 16.6)], DARK)
    loft(b, [plan(1.0, 16.4, 4.5), plan(1.0, 17.2, 5.0), plan(1.0, 18.3, 1.0)], WHITE)
    p0 = plan(1.0, Z0, 0.35)
    for a, c in zip(p0, p0[1:]):
        L = (c - a).length
        for i in range(int(L / 4.5) + 1):
            q = a.lerp(c, i / (int(L / 4.5) + 1))
            bar(b, q, q + Vector((0, 0, 11.2)), 0.16, n=4, m=PALE)
        bar(b, a + Vector((0, 0, 5.4)), c + Vector((0, 0, 5.4)), 0.22, n=4, m=GOLD)
    done("ba_lobby", b, mats, BEAR, AT)
    return {"height": TIP}
