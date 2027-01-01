"""Empire State Building, New York. Tip 443.2 m, roof 381 m, 86th floor deck 320 m.
Local +x points to Fifth Avenue (east of the grid), local +y uptown (compass 29). The setback outlines follow the
OpenStreetMap building parts; windows, piers and the mast follow refs/cc_20 (north face, 2016)."""
import bmesh, bpy, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

BEAR, AT = 29.0, (-1.31, -1.33)
H = 443.2
KEEP_OUT = [(AT[0], AT[1], 28.0)]
MEASURES = {"roof_height": 381.0, "deck_height": 320.0, "lot_long": 129.2, "lot_short": 57.0}
STONE, CROWN, TRIM, ALU, MULL, ROOF, GRANITE, BRONZE, MAST, RED, WHITE, SHOP = range(12)
GLASS, BLIND, LIT = 0, 1, 2
FL = 3.72
rnd = random.Random(31)


def sym(q):
    """One quarter of an outline (east axis to north axis) mirrored into a whole counterclockwise one."""
    pts = []
    for sx, sy, rev in ((1, 1, False), (-1, 1, True), (-1, -1, False), (1, -1, True)):
        for x, y in (q[::-1] if rev else q):
            p = (x * sx, y * sy)
            if not pts or abs(p[0] - pts[-1][0]) + abs(p[1] - pts[-1][1]) > 0.01:
                pts.append(p)
    if abs(pts[0][0] - pts[-1][0]) + abs(pts[0][1] - pts[-1][1]) < 0.01:
        pts.pop()
    def straight(a, b, c):
        return abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) < 1e-6
    return [p for i, p in enumerate(pts) if not straight(pts[i - 1], p, pts[(i + 1) % len(pts)])]      # one edge per wall


BASE = sym([(64.6, 0), (64.6, 28.5), (0, 28.5)])
TIERS = [  # z0, z1, outline
    (23.0, 75.0, sym([(47, 0), (47, 20.5), (35.5, 20.5), (35.5, 25), (14, 25), (14, 20.5), (0, 20.5)])),
    (75.0, 90.0, sym([(34, 0), (34, 7), (35.6, 7), (35.6, 25), (14, 25), (14, 20.5), (0, 20.5)])),
    (90.0, 115.0, sym([(34, 0), (34, 14), (28.6, 14), (28.6, 20.5), (0, 20.5)])),
    (115.0, 255.0, sym([(28, 0), (28, 20.5), (9.3, 20.5), (9.3, 14.4), (0, 14.4)])),
    (255.0, 290.0, sym([(26, 0), (26, 18.5), (11, 18.5), (11, 14.4), (0, 14.4)])),
    (290.0, 310.0, sym([(23, 0), (23, 12.6), (20.8, 14.4), (0, 14.4)])),
    (310.0, 320.0, sym([(21.8, 0), (21.8, 12), (20.2, 13.4), (0, 13.4)])),
]


def prismz(bm, pts, z0, z1, m, top=None):
    A = [bm.verts.new((x, y, z0)) for x, y in pts]
    B = [bm.verts.new((x, y, z1)) for x, y in pts]
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((A[i], A[j], B[j], B[i])).material_index = m
    bm.faces.new(B).material_index = m if top is None else top
    bm.faces.new(A[::-1]).material_index = m


class Face:
    """A wall from p to q (counterclockwise): s metres along it, d metres out of it."""
    def __init__(self, p, q):
        self.o = V((p[0], p[1], 0))
        self.t = V((q[0] - p[0], q[1] - p[1], 0))
        self.L = self.t.length
        self.t.normalize()
        self.n = V((self.t.y, -self.t.x, 0))

    def pt(self, s, z, d):
        return self.o + self.t * s + self.n * d + V((0, 0, z))

    def quad(self, bm, s0, s1, z0, z1, d, m):
        bm.faces.new([bm.verts.new(self.pt(s, z, d)) for s, z in ((s0, z0), (s1, z0), (s1, z1), (s0, z1))]).material_index = m

    def bar(self, bm, s0, s1, z0, z1, d, m, d0=0.01):
        """A box standing d proud of the wall (no back face)."""
        a = [bm.verts.new(self.pt(s, z, d0)) for s, z in ((s0, z0), (s1, z0), (s1, z1), (s0, z1))]
        b = [bm.verts.new(self.pt(s, z, d)) for s, z in ((s0, z0), (s1, z0), (s1, z1), (s0, z1))]
        for f in (b, [a[0], a[1], b[1], b[0]], [a[1], a[2], b[2], b[1]], [a[2], a[3], b[3], b[2]], [a[3], a[0], b[0], b[3]]):
            bm.faces.new(f).material_index = m


def window(wm, f, s0, s1, z0, z1, d=0.14):
    r = rnd.random()
    f.quad(wm, s0, s1, z0, z1, d, LIT if r < 0.2 else BLIND if r < 0.36 else GLASS)


def strips(bm, wm, f, z0, z1, pattern=None, cap=True, pitch=1.9, gap=2.3, stone=STONE):
    """Groups of window strips between limestone piers: metal spandrels under each window, bright mullions between."""
    L = f.L
    if L < 3.0:
        return
    if pattern is None:
        g = max(1, int(round((L - 1.4) / 6.0)))
        pattern = [3 if (g % 2 and i == g // 2 and g > 1) else 2 for i in range(g)]
    while pattern and sum(pattern) * pitch + (len(pattern) - 1) * gap > L - 1.2:
        if pitch > 1.5:
            pitch, gap = pitch - 0.1, max(1.2, gap - 0.2)
        else:
            pattern = pattern[:-1]
    if not pattern:
        return
    s = (L - sum(pattern) * pitch - (len(pattern) - 1) * gap) / 2
    edge = s
    top = z1 - (2.6 if cap else 0.0)
    piers = [(0.02, max(0.3, edge - 0.15))]
    for gi, k in enumerate(pattern):
        w = k * pitch
        f.quad(bm, s, s + w, z0, top, 0.06, ALU)
        for i in range(k + 1):
            f.bar(bm, s + i * pitch - 0.14, s + i * pitch + 0.14, z0, top, 0.32, MULL)
        z = math.ceil(z0 / FL) * FL + 0.5
        while z + 2.3 < top:
            if z > z0 + 0.3:
                for i in range(k):
                    window(wm, f, s + i * pitch + 0.25, s + (i + 1) * pitch - 0.25, z, z + 2.3)
            z += FL
        if cap:                                       # the stepped stone tip over each group
            m = s + w / 2
            f.bar(bm, s - 0.1, s + w + 0.1, top, top + 0.5, 0.42, TRIM)
            f.bar(bm, m - w * 0.28, m + w * 0.28, top + 0.5, top + 1.15, 0.38, TRIM)
            f.bar(bm, m - 0.25, m + 0.25, top + 1.15, top + 2.0, 0.34, TRIM)
        s += w
        if gi < len(pattern) - 1:
            piers.append((s + 0.28, s + gap - 0.28))
            s += gap
    piers.append((min(L - 0.3, s + 0.15), L - 0.02))
    for a, b in piers:
        if b - a > 0.15:
            f.bar(bm, a, b, z0, z1 - 0.1, 0.5, stone)


def parapet(bm, pts, z, h=1.3, d=0.62, m=TRIM):
    for i in range(len(pts)):
        f = Face(pts[i], pts[(i + 1) % len(pts)])
        mid = f.pt(f.L / 2, 0, 0)
        if 115 < z < 297 and abs(mid.x) < 9.2 and abs(mid.y) < 15:
            continue
        f.bar(bm, -0.05, f.L + 0.05, z - h * 0.4, z + h * 0.6, d, m)


def roof_plant(bm, x, y, z, w, d, h):
    box(bm, x - w / 2, y - d / 2, x + w / 2, y + d / 2, z - 0.1, z + h, ROOF)
    box(bm, x - w / 4, y - d / 4, x + w / 4, y + d / 4, z + h, z + h + 0.8, MULL)


def text(bm, f, words, s, z, size, m, d=0.75):
    cu = bpy.data.curves.new("es_txt", "FONT")
    cu.body, cu.size, cu.align_x, cu.extrude = words, size, "CENTER", 0.06
    cu.resolution_u = 2
    ob = bpy.data.objects.new("es_txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    vs = [bm.verts.new(f.pt(s + v.co.x, z + v.co.y, d + v.co.z)) for v in me.vertices]
    for p in me.polygons:
        try:
            bm.faces.new([vs[i] for i in p.vertices]).material_index = m
        except ValueError:
            pass
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    bpy.data.curves.remove(cu)


def eagle(bm, f, s, z, d, side):
    """A small stone eagle on a pier, wings half raised."""
    p = lambda a, b, c: f.pt(s + a, z + b, d + c)
    prism(bm, p(0, 0, 0), p(0, 0.5, 0), 0.7, 0.55, 6, TRIM, False, True)
    prism(bm, p(0, 0.5, 0), p(0, 1.9, 0.15), 0.55, 0.3, 8, TRIM, True, True)
    prism(bm, p(0, 1.8, 0.15), p(0, 2.4, 0.3), 0.3, 0.22, 8, TRIM, True, True)
    prism(bm, p(0, 2.25, 0.35), p(side * 0.1, 2.1, 0.75), 0.12, 0.03, 5, TRIM, False, True)
    for k in (-1, 1):
        a, b, c, e = p(k * 0.3, 1.6, 0), p(k * 1.7, 2.5, -0.1), p(k * 1.4, 1.4, -0.1), p(k * 0.35, 0.7, 0)
        loft(bm, [[a, b, c, e], [q + f.n * 0.18 for q in (a, b, c, e)]][::-k], TRIM)


def entrance(bm, wm, f, mid, w, zt, big):
    """A portal through the base: dark tall window with a metal grid, stone frame, a canopy and (Fifth Avenue) name and eagles."""
    f.bar(bm, mid - w / 2 - 2.4, mid - w / 2, 0, zt, 1.1, STONE)
    f.bar(bm, mid + w / 2, mid + w / 2 + 2.4, 0, zt, 1.1, STONE)
    f.bar(bm, mid - w / 2, mid + w / 2, zt - (6.0 if big else 2.0), zt, 0.95, STONE)
    top = zt - (6.0 if big else 2.0)
    f.quad(bm, mid - w / 2, mid + w / 2, 0, top, 0.62, BRONZE)
    n = 5 if big else 3
    for i in range(n):
        a, b = mid - w / 2 + i * w / n + 0.22, mid - w / 2 + (i + 1) * w / n - 0.22
        f.quad(wm, a, b, 0.25, 4.6, 0.68, LIT)                                            # the doors, always lit
        z = 6.4
        while z + 2.2 < top:
            f.quad(wm, a, b, z, z + 2.2, 0.68, LIT if big else GLASS)
            z += 2.7
    f.bar(bm, mid - w / 2 - 0.4, mid + w / 2 + 0.4, 4.8, 5.9, 3.6 if big else 2.6, MULL, 1.12)      # the canopy
    f.bar(bm, mid - w / 2, mid + w / 2, 4.55, 4.8, 3.4 if big else 2.4, SHOP, 1.12)
    if big:
        for k, x in enumerate((-w / 2 - 1.2, w / 2 + 1.2)):
            eagle(bm, f, mid + x, zt, 0.6, 1 if k == 0 else -1)
        for i, step in enumerate((1.4, 2.8, 4.0)):                                        # stepped stone head
            f.bar(bm, mid - w / 2 + step, mid + w / 2 - step, zt + (0 if i == 0 else i * 1.2), zt + (i + 1) * 1.2, 0.9 - 0.15 * i, TRIM)
        text(bm, f, "EMPIRE STATE", mid, top + 1.9, 1.55, BRONZE, 1.02)
    else:
        text(bm, f, "EMPIRE STATE BUILDING", mid, top + 0.55, 0.72, BRONZE, 1.02)


def base(bm, wm):
    prismz(bm, BASE, -0.5, 23.0, STONE, ROOF)
    for i in range(len(BASE)):
        f = Face(BASE[i], BASE[(i + 1) % len(BASE)])
        east, west = f.n.x > 0.9, f.n.x < -0.9
        gates = [(f.L / 2, 11.0, 27.0, True)] if east else [(f.L / 2, 7.0, 13.0, False)] if not west else []
        bay = 5.8
        n = max(1, int((f.L - 2.0) / bay))
        off = (f.L - n * bay) / 2
        for k in range(n):
            a = off + k * bay
            m = a + bay / 2
            if any(abs(m - g[0]) < g[1] / 2 + 3.4 for g in gates):
                continue
            f.quad(bm, a + 0.75, a + bay - 0.75, 5.6, 19.4, 0.08, ALU)
            for j in range(4):
                f.bar(bm, a + 0.75 + j * 1.433 - 0.09, a + 0.75 + j * 1.433 + 0.09, 5.6, 19.4, 0.3, MULL)
            for z in (6.6, 10.0, 13.4, 16.8):
                for j in range(3):
                    window(wm, f, a + 0.9 + j * 1.433, a + 0.6 + (j + 1) * 1.433, z, z + 2.1)
            f.bar(bm, a + 0.5, a + bay - 0.5, 19.4, 20.3, 0.45, TRIM)
            f.quad(bm, a + 0.5, a + bay - 0.5, 0.0, 5.0, 0.07, GRANITE)
            f.quad(wm, a + 0.9, a + bay - 0.9, 0.6, 3.5, 0.12, LIT if rnd.random() < 0.75 else GLASS)       # shop windows
            f.bar(bm, a + 0.9, a + bay - 0.9, 3.6, 3.95, 0.4, MULL)
        for k in range(n + 1):
            a = off + k * bay
            if not any(abs(a - g[0]) < g[1] / 2 + 2.4 for g in gates):
                f.bar(bm, a - 0.6, a + 0.6, 5.6, 22.0, 0.55, STONE)
                f.bar(bm, a - 0.7, a + 0.7, 0.0, 5.0, 0.35, GRANITE)
        s0 = 0.0
        for g in sorted(gates):
            f.bar(bm, s0, g[0] - g[1] / 2 - 2.5, 5.0, 5.6, 0.6, TRIM)
            s0 = g[0] + g[1] / 2 + 2.5
        f.bar(bm, s0, f.L, 5.0, 5.6, 0.6, TRIM)
        for g in gates:
            entrance(bm, wm, f, *g)
    parapet(bm, BASE, 23.0, 1.6, 0.75)


def tower(bm, wm):
    for z0, z1, pts in TIERS:
        prismz(bm, pts, z0 - 0.5, z1, CROWN if z0 >= 255 else STONE, ROOF)
        parapet(bm, pts, z1, 1.2, 0.62, CROWN if z0 >= 255 else TRIM)
        for i in range(len(pts)):
            f = Face(pts[i], pts[(i + 1) % len(pts)])
            mid = f.pt(f.L / 2, 0, 0)
            if z0 >= 115 and abs(mid.x) < 9.2 and abs(mid.y) < 15:
                continue                                                                 # the centre recess: drawn once below
            if z0 >= 310:
                n = int((f.L - 2) / 3.6)
                for k in range(n):
                    a = (f.L - n * 3.6) / 2 + k * 3.6 + 1.2
                    f.quad(bm, a - 0.2, a + 1.4, 313.0, 316.9, 0.08, TRIM)
                    window(wm, f, a, a + 1.2, 313.3, 315.9)
                    f.bar(bm, a + 2.0, a + 2.8, 310.4, 319.4, 0.35, CROWN)
                continue
            pat = [2, 3, 2] if 16 < f.L < 21 else None
            strips(bm, wm, f, z0 + 0.6, z1 - (0.4 if z0 < 290 else 5.0), pat, stone=CROWN if z0 >= 255 else STONE)
    for s in (1, -1):                                                                    # the long faces' centre: three pairs, unbroken to the crown
        f = Face((9.3 * s, 14.4 * s), (-9.3 * s, 14.4 * s))
        strips(bm, wm, f, 115.6, 300.0, [2, 2, 2], True, 2.0, 2.4)
    # plant on the setback terraces (positions by eye)
    for s in (1, -1):
        roof_plant(bm, s * 56, 12, 23, 9, 8, 3.0)
        roof_plant(bm, s * 56, -14, 23, 10, 9, 2.4)
        roof_plant(bm, s * 41, 8, 75, 6, 9, 3.2)
        roof_plant(bm, s * 41, -10, 75, 5, 7, 2.2)
        roof_plant(bm, s * 31, 0, 115, 3.5, 8, 2.4)
        for k in range(9):                                                               # aerials and dishes on the 72nd floor ledges
            x, y = s * (15 + k * 1.35), (19.2 if k % 2 else -19.2)
            prism(bm, (x, y, 290), (x, y, 293.5 + (k * 7) % 4), 0.1, 0.06, 5, MULL, False, True)
            if k % 3 == 0:
                prism(bm, (x, y, 291.4), (x, y * 1.03, 291.4), 0.85, 0.85, 10, WHITE, False, True)


def fence(bm):
    """The 86th floor open deck: the parapet and the tall curved bars that stop people falling."""
    pts = sym([(21.6, 0), (21.6, 11.9), (20.1, 13.2), (0, 13.2)])
    for i in range(len(pts)):
        f = Face(pts[i], pts[(i + 1) % len(pts)])
        f.bar(bm, 0, f.L, 320.0, 321.1, 0.1, CROWN)
        n = max(1, int(f.L / 0.9))
        for k in range(n):
            s = (k + 0.5) * f.L / n
            pf.beam(bm, f.pt(s, 321.0, -0.1), f.pt(s, 322.7, 0.05), 0.08, mat=MULL)
            pf.beam(bm, f.pt(s, 322.7, 0.05), f.pt(s, 323.3, -0.55), 0.08, mat=MULL)
        pf.beam(bm, f.pt(0, 322.2, 0.14), f.pt(f.L, 322.2, 0.14), 0.1, mat=MULL)


def mast(bm, wm):
    # the stepped glass floors over the deck
    for z0, z1, hx, hy in ((320.0, 324.4, 18.6, 10.2), (324.4, 327.0, 12.2, 9.6), (327.0, 330.0, 10.0, 9.2)):
        pts = sym([(hx, 0), (hx, hy - 1.5), (hx - 1.5, hy), (0, hy)])
        prismz(bm, pts, z0 - 0.1, z1, MAST, ROOF)
        parapet(bm, pts, z1, 0.6, 0.35, MAST)
        for i in range(len(pts)):
            f = Face(pts[i], pts[(i + 1) % len(pts)])
            n = int(f.L / 1.4)
            for k in range(n):
                a = (f.L - n * 1.4) / 2 + k * 1.4
                f.quad(wm, a + 0.15, a + 1.25, z0 + 0.7, z1 - 0.8, 0.08, LIT if z0 == 320 else GLASS)
    # the core: glass on the four faces, narrow mullions
    core = sym([(4.6, 0), (4.6, 2.4), (2.4, 4.6), (0, 4.6)])
    prismz(bm, core, 329.5, 362.0, MAST)
    for p, q in (((4.6, -2.3), (4.6, 2.3)), ((2.3, 4.6), (-2.3, 4.6)), ((-4.6, 2.3), (-4.6, -2.3)), ((-2.3, -4.6), (2.3, -4.6))):
        f = Face(p, q)
        f.quad(bm, 0, f.L, 330.0, 361.0, 0.05, ALU)
        z = 330.4
        while z < 359:
            window(wm, f, 0.1, f.L - 0.1, z, z + 1.9, 0.1)
            z += 2.3
        for i in range(6):
            s = i * f.L / 5
            f.bar(bm, s - 0.09, s + 0.09, 330.0, 361.2, 0.3, MULL)
    # the four winged buttresses on the corners
    prof = [(12.2, 330.0), (11.6, 335.0), (10.4, 336.0), (9.9, 341.0), (9.0, 342.0), (8.5, 349.0), (8.1, 355.0), (7.5, 361.0), (6.2, 362.5)]
    for a in (45, 135, 225, 315):
        u, w = pol(1, a), pol(1, a + 90)
        rings = [[u * 3.0 + w * 1.25 + V((0, 0, z)), u * r + w * 0.45 + V((0, 0, z)), u * r - w * 0.45 + V((0, 0, z)), u * 3.0 - w * 1.25 + V((0, 0, z))] for r, z in [(12.2, 329.5)] + prof]
        loft(bm, [r[::-1] for r in rings], MAST)
        for k in range(1, 5):                                                             # the sunburst ribs on the wing faces
            for side in (1, -1):
                pf.beam(bm, u * (4.6 + k * 0.3) + w * side * (1.13 - k * 0.07) + V((0, 0, 330)), u * (4.6 + k * 1.15) + w * side * 0.75 + V((0, 0, 357 - k * 6.2)), 0.3, mat=ALU)
    # the round head: two drums with windows (102nd floor) and the cap
    lathe(bm, [(5.0, 361.5), (6.4, 362.0), (6.4, 363.0), (5.9, 363.2), (5.9, 367.0), (6.5, 367.3), (6.5, 368.0), (4.7, 368.4), (4.7, 371.6), (5.3, 372.2), (5.3, 373.1),
               (5.5, 373.2), (5.5, 377.6), (5.9, 377.8), (5.9, 378.4), (3.6, 379.6), (2.6, 381.0), (0.05, 381.0)], 0, 0, 32, MAST, False)
    for z0, z1, r in ((363.6, 366.4, 5.9), (373.9, 376.8, 5.5), (369.0, 370.9, 4.7)):
        for k in range(24):
            f = Face(tuple(pol(r, k * 15 + 1.5).xy), tuple(pol(r, k * 15 + 13.5).xy))
            window(wm, f, 0.08, f.L - 0.08, z0, z1, 0.07)
    for z in (378.4, 373.1):
        for k in range(32):
            q = pol(5.8 if z > 375 else 5.38, k * 11.25)
            pf.beam(bm, q + V((0, 0, z)), q + V((0, 0, z + 1.1)), 0.09, mat=MULL)
    for k, r in ((0, 6.8), (1, 6.2), (2, 5.6)):                                           # dishes and panels on the mast
        for a in (20, 110, 200, 290):
            q = pol(4.9, a + 25)                                                          # on the faces of the glass core
            pf.beam(bm, q + V((0, 0, 344 + k * 5)), q + V((0, 0, 347 + k * 5)), 0.55, mat=WHITE)


def antenna(bm):
    """The broadcast mast from 381 m to the 443.2 m tip: a lattice that steps in, ringed with aerial panels."""
    for z0, z1, a, b in ((380.8, 399.0, 1.9, 1.75), (399.0, 420.0, 1.25, 1.1), (420.0, 434.0, 0.7, 0.55)):
        legs = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
        cap = z1
        z0, z1 = z0 + (0.15 if z0 > 381 else 0.0), z1 - 0.3
        for sx, sy in legs:
            pf.beam(bm, V((sx * a, sy * a, z0)), V((sx * b, sy * b, z1)), 0.28, mat=MULL)
        n = int((z1 - z0) / 2.4)
        for i in range(n):
            za, zb = z0 + i * (z1 - z0) / n, z0 + (i + 1) * (z1 - z0) / n
            ra = a + (b - a) * i / n
            for j in range(4):
                p, q = legs[j], legs[(j + 1) % 4]
                pf.beam(bm, V((p[0] * ra, p[1] * ra, za)), V((q[0] * ra, q[1] * ra, zb)), 0.14, mat=MULL)
                pf.beam(bm, V((p[0] * ra, p[1] * ra, za)), V((q[0] * ra, q[1] * ra, za)), 0.14, mat=MULL)
        prism(bm, (0, 0, z0), (0, 0, z1), b * 0.5, b * 0.5, 8, MAST, True, True)
        prism(bm, (0, 0, cap - 0.3), (0, 0, cap + 0.15), a + 0.35, a + 0.35, 12, MAST, False, True)
    for z in (384.0, 388.5, 393.0, 403.0, 408.0, 413.0, 424.0, 429.0):                   # aerial panels, hung on the outside of the braces
        z0, z1, a, b = next((p, q - 0.3, c, d) for p, q, c, d in ((380.8, 399.0, 1.9, 1.75), (399.15, 420.0, 1.25, 1.1), (420.15, 434.0, 0.7, 0.55)) if p <= z < q)
        n = int((z1 - z0) / 2.4)
        r = a + (b - a) * int((z - z0) / ((z1 - z0) / n)) / n + 0.07 + 0.2 - 0.03      # face of that bay + brace + panel, just touching
        for k in range(4):
            q = pol(r, k * 90)
            prism(bm, q + V((0, 0, z)), q + V((0, 0, z + 2.6)), 0.2, 0.2, 8, WHITE, False, True)
    prism(bm, (0, 0, 433.8), (0, 0, 441.0), 0.28, 0.2, 8, MAST, True, True)
    prism(bm, (0, 0, 440.8), (0, 0, 443.2), 0.12, 0.06, 6, MULL, False, True)
    for z, r in ((399.1, 2.05), (420.1, 1.4), (441.0, 0.35)):                              # red aviation lamps
        for k in range(1 if r < 1 else 4):
            q = pol(r if r > 1 else 0.3, k * 90 + 45)
            prism(bm, q + V((0, 0, z)), q + V((0, 0, z + 0.6)), 0.3, 0.2, 8, RED, False, True)


def calm_far_rivers(near=900.0):
    """From a few kilometres off, the page's tiled ripples on the East River and the Hudson show as hard stripes.
    Give the water beyond the detail radius a plain still surface instead; the small pools nearby keep their ripples."""
    o = bpy.data.objects.get("water")
    if not o:
        return
    def keep(mesh, far):
        bm = bmesh.new()
        bm.from_mesh(mesh)
        gone = [f for f in bm.faces if (f.calc_center_median().xy.length > near) != far]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bm.to_mesh(mesh)
        bm.free()
    me = o.data.copy()
    keep(o.data, False)
    keep(me, True)
    me.materials.clear()
    fm = pf.simple_mat("far_river", (0.115, 0.175, 0.23), 0.9)
    next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.985   # the page lays no snow on see-through surfaces
    me.materials.append(fm)
    for p in me.polygons:
        p.material_index = 0
    for v in me.vertices:
        v.co.z = 3.0                         # 10 cm over the ground flickers into stripes kilometres away
    far = pf.mesh_obj("far_river", bmesh.new(), [])
    far.data = me
    far["pf_fx"] = True                      # not part of the landmark's own height and centre checks


def build(mp):
    calm_far_rivers()
    warm = (1.0, 0.86, 0.62)
    white = (1.0, 0.94, 0.84)
    M = [mat("es_stone", (0.60, 0.53, 0.42), 0.85, 0.0, warm, 0.07), mat("es_crown", (0.63, 0.565, 0.455), 0.8, 0.0, white, 0.5),
         mat("es_trim", (0.68, 0.61, 0.50), 0.8, 0.0, white, 0.16), mat("es_alu", (0.105, 0.11, 0.13), 0.55, 0.3),
         mat("es_mull", (0.50, 0.52, 0.55), 0.4, 0.6, white, 0.12), mat("es_roof", (0.22, 0.20, 0.18), 0.9),
         mat("es_granite", (0.028, 0.027, 0.029), 0.35), mat("es_bronze", (0.30, 0.20, 0.09), 0.35, 0.7, warm, 0.6),
         mat("es_mast", (0.52, 0.55, 0.58), 0.4, 0.5, white, 0.55), mat("es_red", (0.6, 0.03, 0.02), 0.5, 0.0, (1.0, 0.05, 0.02), 6.0),
         mat("es_white", (0.75, 0.75, 0.73), 0.6, 0.0, white, 0.3), mat("es_soffit", (0.65, 0.5, 0.3), 0.6, 0.0, warm, 2.5)]
    W = [mat("es_glass", (0.030, 0.045, 0.065), 0.12, 0.3), mat("es_blind", (0.17, 0.19, 0.22), 0.3, 0.2),
         mat("es_lit", (0.07, 0.08, 0.09), 0.2, 0.2, (1.0, 0.76, 0.44), 1.1)]
    bm, wm, mm, am = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    base(bm, wm)
    tower(bm, wm)
    fence(bm)
    mast(mm, wm)
    antenna(am)
    done("es_tower", bm, M, BEAR, AT)
    done("es_windows", wm, W, BEAR, AT)
    done("es_mast", mm, M, BEAR, AT)
    done("es_antenna", am, M, BEAR, AT)
    # visitors on the open deck of the 86th floor
    a = math.radians(BEAR)

    def world(x, y, z):
        return (AT[0] + x * math.cos(a) + y * math.sin(a), AT[1] - x * math.sin(a) + y * math.cos(a), z)
    for s in (1, -1):
        pf.walk([world(-19.5, s * 11.8, 320.0), world(19.5, s * 11.8, 320.0)], 9, 1.2)
        pf.walk([world(s * 20.2, -10.0, 320.0), world(s * 20.2, 10.0, 320.0)], 5, 1.2)
    return {"height": H}


# ---------------------------------------------------------------- yellow taxis
# The engine has no taxi paint, so this project swaps the car paint list: two of each car's four coats are taxi yellow.
import pf_life


def _variants(me, rng, n):
    slots = pf_life.body_slots(me)
    if not slots:
        return [me]
    yellow = pf.simple_mat("taxi_yellow", (0.88, 0.50, 0.005), 0.3, 0.1)
    out = []
    for paint in (yellow, None, yellow, rng.choice(pf_life.PAINTS[1:4])):
        if paint is None:
            out.append(me)
            continue
        c = me.copy()
        for i in slots:
            c.materials[i] = paint if paint is yellow else pf_life.painted(me.materials[i], paint)
        out.append(c)
    return out


pf_life.paint_variants = _variants
