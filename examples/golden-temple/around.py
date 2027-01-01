"""Round the pool: the marble parikrama and its patterned floor, the white arcaded buildings, the Akal Takht,
the clock tower entrance and the two towers of the Ramgarhia Bunga. Called from landmark.py."""
import bmesh, math, random
from mathutils import Vector as V
import pf_core as pf
from kit22 import *

rnd = random.Random(5)
FLOOR = 0.45                                                                # the parikrama above the water
POOL = [(-75.5, -73.5), (75.0, -73.5), (75.0, 72.0), (-75.5, 72.0)]          # the water's edge (from the mapped sarovar)
IN = (-91.0, -86.0, 92.0, 92.0)                                              # the front of the arcades: x0, y0, x1, y1
OUT = (-103.0, -97.0, 104.0, 104.0)


def build(L, M, mp):
    MB, MB2, GOLD, GOLD2, DARK, SILVER, INR, ING, INK, LAMP, GLASS, STONE = range(12)
    paving(L, M)
    arcades(L, M)
    akal_takht(L, M)
    clock_tower(L, M)
    bungas(L, M)
    pilgrims(L)
    trees(L, mp)


def paving(L, M):
    MB, MB2, INK, INR, STONE = L.MB, L.MB2, L.INK, L.INR, L.STONE
    b = bmesh.new()
    P = POOL
    outer = [(OUT[0], OUT[1]), (OUT[2], OUT[1]), (OUT[2], 122.0), (OUT[0], 122.0)]
    for i in range(4):
        j = (i + 1) % 4
        L.quad(b, [V((*outer[i], FLOOR)), V((*outer[j], FLOOR)), V((*P[j], FLOOR)), V((*P[i], FLOOR))], MB)
        # the pool's own edge: a step down into the water and the drop below it
        a, c = V((*P[i], 0)), V((*P[j], 0))
        d = (c - a).normalized()
        inw = V((-d.y, d.x, 0))                                              # the ring runs anticlockwise: this points into the pool
        for k, (off, z) in enumerate(((0.0, FLOOR), (0.55, 0.2))):
            u, v = a + inw * off, c + inw * off
            L.quad(b, [V((u.x, u.y, z)), V((v.x, v.y, z)), V((v.x, v.y, -0.5)), V((u.x, u.y, -0.5))][::-1], MB2)
            if k:
                L.quad(b, [V((a.x, a.y, z)), V((c.x, c.y, z)), V((v.x, v.y, z)), V((u.x, u.y, z))][::-1], MB)
    # the patterned floor: a dark border by the water, then squares with turned squares in them, black, red and white
    def band(off, w, m, z=0.006):
        q = [V((P[0][0] - off, P[0][1] - off, FLOOR + z)), V((P[1][0] + off, P[1][1] - off, FLOOR + z)), V((P[2][0] + off, P[2][1] + off, FLOOR + z)), V((P[3][0] - off, P[3][1] + off, FLOOR + z))]
        o = [V((P[0][0] - off - w, P[0][1] - off - w, FLOOR + z)), V((P[1][0] + off + w, P[1][1] - off - w, FLOOR + z)), V((P[2][0] + off + w, P[2][1] + off + w, FLOOR + z)), V((P[3][0] - off - w, P[3][1] + off + w, FLOOR + z))]
        for i in range(4):
            j = (i + 1) % 4
            L.quad(b, [o[i], o[j], q[j], q[i]], m)
    for off, w, m in ((0.35, 0.16, INK), (2.6, 0.16, INK), (3.0, 0.14, INR), (5.1, 0.5, 14), (5.6, 1.7, 13), (7.3, 0.5, 14), (9.6, 0.16, INK), (12.4, 0.16, INK), (12.8, 0.14, INR)):
        band(off, w, m)
    step = 3.0
    rect_ = lambda cx, cy, hw, hh, m, z: L.quad(b, [V((cx - hw, cy - hh, FLOOR + z)), V((cx + hw, cy - hh, FLOOR + z)), V((cx + hw, cy + hh, FLOOR + z)), V((cx - hw, cy + hh, FLOOR + z))], m)
    x = OUT[0] + 1.8
    while x < OUT[2] - 1:
        y = OUT[1] + 1.8
        while y < 120:
            d = max(P[0][0] - x, x - P[1][0], P[0][1] - y, y - P[2][1])          # distance out from the water
            inside = IN[0] + 1 < x < IN[2] - 1 and IN[1] + 1 < y < IN[3] - 1 or abs(x) < 38 and 90 < y < 119
            if inside and d > 0.9 and d < 2.4:                                # the inlaid lattice by the water
                rect_(x, y, 0.75, 0.75, INK, 0.012)
                L.quad(b, [V((x + .7, y, FLOOR + .022)), V((x, y + .7, FLOOR + .022)), V((x - .7, y, FLOOR + .022)), V((x, y - .7, FLOOR + .022))], MB)
                rect_(x, y, 0.22, 0.22, STONE, 0.03)
            elif inside and d > 3.4 and not 4.4 < d < 8.6 and not 9.0 < d < 13.4 or inside and d > 13.6:
                i, j = int(round(x / step)), int(round(y / step))
                rect_(x, y, 1.32, 1.32, INK if (i + j) % 2 else STONE, 0.012)
                rect_(x, y, 1.18, 1.18, MB, 0.022)
                if (i + j) % 2 == 0:
                    rect_(x, y, 0.22, 0.22, INR, 0.03)
            y += step
        x += step
    done("pv_parikrama", b, M, L.BEAR, L.AT)
    b = bmesh.new()                                                           # the strip of the pool the map's outline leaves short
    L.quad(b, [V((0.3, -74.0, 0.03)), V((31.4, -74.0, 0.03)), V((31.4, -67.6, 0.03)), V((0.3, -67.6, 0.03))], 0)
    done("pv_poolstrip", b, [pf.simple_mat("sarovar_water", (0.02, 0.05, 0.045), 0.1)], L.BEAR, L.AT)
    b = bmesh.new()                                                           # lamps round the water
    for i in range(4):
        a, c = V((*P[i], 0)), V((*P[(i + 1) % 4], 0))
        d = (c - a).normalized()
        out = V((d.y, -d.x, 0))
        n = int((c - a).length // 12)
        for k in range(1, n):
            q = a.lerp(c, k / n) + out * 0.9
            if i == 2 and abs(q.x + 0.5) < 11:
                continue
            L.lamp_post(b, q.x, q.y, FLOOR, L.GOLD, L.LAMP, MB, 2.4)
            if k % 2:
                pf.glow(*L.W(q.x, q.y, FLOOR + 2.7), 2.5, 0.5)
    done("pv_lamps", b, M, L.BEAR, L.AT)


def arcade(L, b, a, c, n, depth=12.0, floors=2, fh=4.3, domes=True, uh=3.3):
    """A white block whose front runs from a to c (outward normal n, towards the pool): deep arches on every floor."""
    MB, MB2, DARK, GOLD = L.MB, L.MB2, L.DARK, L.GOLD
    a, c = V((*a, 0)), V((*c, 0))
    Ln = (c - a).length
    mid = (a + c) / 2
    p = L.frame(mid, n)
    t = p(1, 0) - p(0, 0)
    if (c - a).dot(t) < 0:
        a, c = c, a
    bays = max(1, int(round(Ln / 3.1)))
    bw = Ln / bays
    top = FLOOR + fh + uh * 2
    R = 1.6                                                                   # how deep the gallery is behind the arches
    z, w = FLOOR, bw - 0.6
    for i in range(bays):
        x = -Ln / 2 + bw * i
        cx = x + bw / 2
        pts = L.arch_pts(w, fh - 0.7, "round", 8)
        for x0, x1 in ((x, cx - w / 2), (cx + w / 2, x + bw)):
            L.quad(b, [p(x0, z), p(x1, z), p(x1, z + fh), p(x0, z + fh)], MB)
        for (u0, v0), (u1, v1) in zip(pts[1:-1], pts[2:-1]):
            L.quad(b, [p(cx + u0, z + v0), p(cx + u1, z + v1), p(cx + u1, z + fh), p(cx + u0, z + fh)], MB)
        for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
            L.quad(b, [p(cx + u0, z + v0, -0.5), p(cx + u1, z + v1, -0.5), p(cx + u1, z + v1), p(cx + u0, z + v0)], MB2)
        if i % 3 == 1:
            L.opening(b, p, cx, z, 1.2, 2.4, L.GLASS, MB2, MB2, 0.1, "cusp", -R, 0.12)
    L.quad(b, [p(-Ln / 2, z + fh - 0.02, -R), p(Ln / 2, z + fh - 0.02, -R), p(Ln / 2, z + fh - 0.02, -0.5), p(-Ln / 2, z + fh - 0.02, -0.5)], MB2)
    L.quad(b, [p(-Ln / 2, z, -R), p(Ln / 2, z, -R), p(Ln / 2, z + fh, -R), p(-Ln / 2, z + fh, -R)], MB2)
    for fl in (0, 1):                                                        # the two upper floors
        z = FLOOR + fh + fl * uh
        L.quad(b, [p(-Ln / 2, z), p(Ln / 2, z), p(Ln / 2, z + uh), p(-Ln / 2, z + uh)], MB)
        pf.beam(b, p(-Ln / 2, z + 0.02, 0.35), p(Ln / 2, z + 0.02, 0.35), 0.7, 0.18, mat=MB)
        pf.beam(b, p(-Ln / 2, z + 0.95, 0.6), p(Ln / 2, z + 0.95, 0.6), 0.1, 0.12, mat=MB)
        for i in range(bays * 4):
            a = -Ln / 2 + Ln * (i + 0.5) / (bays * 4)
            pf.beam(b, p(a, z + 0.1, 0.6), p(a, z + 0.92, 0.6), 0.09, mat=MB2 if i % 4 else MB)
        for i in range(bays):
            cx = -Ln / 2 + bw * (i + 0.5)
            L.opening(b, p, cx, z + 0.2, 1.15 if (i % 5) else 1.7, uh - 0.75, L.DARK if (i + fl) % 4 else L.GLASS, MB2, MB, 0.12, "cusp", 0.0, 0.14)
    # the body behind, its flat roof and the parapet with little domes
    for x0 in (-Ln / 2, Ln / 2):
        L.quad(b, [p(x0, FLOOR, 0), p(x0, FLOOR, -depth), p(x0, top, -depth), p(x0, top, 0)], MB)
    L.quad(b, [p(-Ln / 2, -0.3, -depth), p(Ln / 2, -0.3, -depth), p(Ln / 2, top, -depth), p(-Ln / 2, top, -depth)], MB)
    back = L.frame(p(0, 0, -depth), (-n[0], -n[1]))                          # the town side: a window to every bay
    for i in range(bays):
        for fl in range(3):
            L.opening(b, back, -Ln / 2 + bw * (i + 0.5), FLOOR + fl * 3.5 + 0.9, 1.25, 2.4, L.DARK, MB2, MB2, 0.1, "cusp", 0.0, 0.12)
    pf.beam(b, back(-Ln / 2, FLOOR + fh, 0.15), back(Ln / 2, FLOOR + fh, 0.15), 0.4, 0.25, mat=MB2)
    L.quad(b, [p(-Ln / 2, top, 0), p(Ln / 2, top, 0), p(Ln / 2, top, -depth), p(-Ln / 2, top, -depth)], MB2)
    pf.beam(b, p(-Ln / 2, top + 0.05, 0.4), p(Ln / 2, top + 0.05, 0.4), 0.7, 0.14, mat=MB)
    for i in range(bays):
        cx = -Ln / 2 + bw * (i + 0.5)
        L.panel(b, p, cx, top + 0.1, bw - 0.5, 0.8, MB, MB2, -0.15, 0.1, 0.14)
        q = p(cx - bw / 2, top + 0.1, -0.05)
        box(b, q.x - 0.18, q.y - 0.18, q.x + 0.18, q.y + 0.18, q.z, q.z + 1.0, MB)
        L.domelet(b, q.x, q.y, q.z + 1.0, 0.2, MB)
        if domes and i % 8 == 3:
            q = p(cx, top, -2.2)
            L.chhatri(b, q.x, q.y, q.z, 1.25, 3.6, GOLD if i % 24 == 3 else MB, DARK, MB)


def arcades(L, M):
    b = bmesh.new()
    x0, y0, x1, y1 = IN
    d = 12.0
    arcade(L, b, (x0, y0 - 0.01), (x1, y0 - 0.01), (0, 1), d)                  # south-east (the bunga towers stand behind it)
    arcade(L, b, (x0, y0), (x0, y1), (1, 0), d)                                # south-west
    arcade(L, b, (x1, y0), (x1, -1.0), (-1, 0), d)                             # north-east, each side of the clock tower
    arcade(L, b, (x1, 19.0), (x1, y1), (-1, 0), d)
    arcade(L, b, (x0, y1), (-40.0, y1), (0, -1), d)                            # north-west, open before the Akal Takht
    arcade(L, b, (40.0, y1), (x1, y1), (0, -1), d)
    for cx, cy in ((x0 - 6, y0 - 5.5), (x1 + 6, y0 - 5.5), (x0 - 6, y1 + 6), (x1 + 6, y1 + 6)):      # corner pavilions
        box(b, cx - 6, cy - 5.5, cx + 6, cy + 6, -0.3, FLOOR + 11.2, L.MB)
        for p, w, name in L.sides(cx - 6, cy - 5.5, cx + 6, cy + 6):
            for z in (1.0, 5.0, 8.2):
                for a in (-3.6, 0, 3.6):
                    L.opening(b, p, a, FLOOR + z, 1.9, 2.6, L.DARK, L.MB2, L.MB2, 0.15, "cusp", 0.0, 0.2)
        L.slab(b, cx - 6, cy - 5.5, cx + 6, cy + 6, FLOOR + 11.3, 0.16, 0.6, L.MB)
        L.chhatri(b, cx, cy, FLOOR + 11.3, 2.4, 5.4, L.GOLD, L.DARK, L.MB)
        for sx in (-5, 5):
            for sy in (-4.5, 5):
                L.chhatri(b, cx + sx, cy + sy, FLOOR + 11.3, 0.75, 2.4, L.MB, L.DARK, L.MB)
    done("nb_arcades", b, M, L.BEAR, L.AT)


def storey(L, b, x0, y0, x1, y1, z, h, bays, aw, m, back, faces=("front", "back", "left", "right"), frame_m=None, eave=0.5, gilt=False):
    box(b, x0, y0, x1, y1, z, z + h, m)
    for p, w, name in L.sides(x0, y0, x1, y1):
        if name not in faces:
            continue
        k = bays if name in ("front", "back") else max(1, int(round(bays * w / (x1 - x0))))
        for i in range(k):
            a = -w / 2 + w / k * (i + 0.5)
            L.opening(b, p, a, z + 0.35, min(aw, w / k - 0.45), h - 0.9, back, L.MB2, frame_m if frame_m is not None else L.MB2, 0.22, "cusp", 0.0, 0.18)
        for i in range(k + 1):
            a = -w / 2 + w / k * i
            prism(b, p(a, z, 0.1), p(a, z + h - 0.2, 0.1), 0.14, n=8, mat=L.MB2)
    L.slab(b, x0, y0, x1, y1, z + h, 0.14, eave, m)
    if gilt:
        for p, w, name in L.sides(x0, y0, x1, y1):
            pf.beam(b, p(-w / 2 - eave, z + h - 0.3, eave - 0.02), p(w / 2 + eave, z + h - 0.3, eave - 0.02), 0.06, 0.24, mat=L.GOLD2)
            pf.beam(b, p(-w / 2, z + h + 0.75, eave - 0.2), p(w / 2, z + h + 0.75, eave - 0.2), 0.1, 0.1, mat=L.MB)
            for i in range(int(w / 0.6)):
                a = -w / 2 + 0.3 + i * 0.6
                pf.beam(b, p(a, z + h, eave - 0.2), p(a, z + h + 0.75, eave - 0.2), 0.12, mat=L.MB)


def parapet(L, b, x0, y0, x1, y1, z, m, dm):
    for p, w, name in L.sides(x0, y0, x1, y1):
        n = max(2, int(w / 1.5))
        for i in range(n):
            a = -w / 2 + w * (i + 0.5) / n
            L.panel(b, p, a, z, w / n - 0.14, 0.75, m, L.MB2, -0.16, 0.1, 0.14)
            q = p(a, z + 0.75, -0.1)
            L.domelet(b, q.x, q.y, q.z, 0.2, dm, m)


def akal_takht(L, M):
    """Five storeys of white marble facing the causeway, with gilded curved roofs and a great gilded dome."""
    b = bmesh.new()
    cx, y0, y1 = 0.0, 123.0, 142.0
    z = FLOOR
    box(b, cx - 17.5, y0 - 2.5, cx + 17.5, y0, -0.3, z + 1.1, L.MB)          # the raised terrace in front, with steps
    for i in range(4):
        box(b, cx - 5, y0 - 2.5 - 0.4 * (i + 1), cx + 5, y0 - 2.5 - 0.4 * i, -0.3, z + 1.1 - 0.27 * (i + 1), L.MB2)
    L.lattice_rail(b, (cx - 17.3, y0 - 2.4), (cx - 5.2, y0 - 2.4), z + 1.1, L.MB, post=2.4)
    L.lattice_rail(b, (cx + 5.2, y0 - 2.4), (cx + 17.3, y0 - 2.4), z + 1.1, L.MB, post=2.4)
    storey(L, b, cx - 16.5, y0, cx + 16.5, y1, z, 5.2, 9, 2.6, L.MB, L.DARK, frame_m=L.GOLD, gilt=True)
    storey(L, b, cx - 16.0, y0 + 0.4, cx + 16.0, y1, z + 5.34, 4.6, 11, 1.9, L.MB, L.DARK, gilt=True)
    storey(L, b, cx - 15.0, y0 + 1.4, cx + 15.0, y1 - 0.5, z + 10.08, 4.2, 9, 2.1, L.MB, L.DARK, eave=0.9, gilt=True)
    p = L.frame((cx, y0 + 0.4, 0), (0, -1))                                   # the gilded balcony in the middle of the front
    L.jharokha(b, p, 0, z + 6.3, 7.5, 2.6, 1.6, L.GOLD, L.GOLD2, L.DARK, 5)
    for s in (-1, 1):
        L.jharokha(b, p, s * 11.5, z + 6.2, 3.0, 2.3, 0.9, L.GOLD, L.GOLD2, L.DARK, 2)
    p = L.frame((cx, y0 + 1.4, 0), (0, -1))
    L.bangla(b, p, 0, z + 14.0, 10.0, 1.6, 2.0, -0.4, 1.5, L.GOLD, L.GOLD2)
    zt = z + 14.42
    parapet(L, b, cx - 15.0, y0 + 1.4, cx + 15.0, y1 - 0.5, zt, L.MB, L.GOLD)
    storey(L, b, cx - 9.5, y0 + 4.0, cx + 9.5, y1 - 2.5, zt, 4.0, 5, 2.2, L.MB, L.DARK, frame_m=L.GOLD)
    parapet(L, b, cx - 9.5, y0 + 4.0, cx + 9.5, y1 - 2.5, zt + 4.14, L.MB, L.GOLD)
    for sx in (-13.2, 13.2):
        for sy in (y0 + 3.2, y1 - 2.4):
            prism(b, (cx + sx * 1.18, sy, z + 5.0), (cx + sx * 1.18, sy, zt + 0.6), 0.7, 1.15, 8, L.MB, False, True)
            L.chhatri(b, cx + sx * 1.18, sy, zt + 0.6, 1.35, 4.2, L.GOLD, L.DARK, L.MB)
    for sx in (-8.4, 8.4):
        for sy in (y0 + 5.0, y1 - 3.6):
            L.chhatri(b, cx + sx, sy, zt + 4.14, 0.8, 2.6, L.GOLD, L.DARK, L.MB)
    cy = (y0 + y1) / 2 + 0.5
    zd = zt + 4.14
    lathe(b, [(5.4, zd), (5.4, zd + 2.4), (5.9, zd + 2.55), (5.2, zd + 2.75)], cx, cy, 16, L.GOLD, False)
    for i in range(16):
        u = 22.5 * i + 11.25
        q = pol(5.4 * math.cos(math.radians(11.25)), u)
        pp = L.frame((cx + q.x, cy + q.y, 0), (q.x, q.y))
        L.opening(b, pp, 0, zd + 0.25, 1.1, 1.9, L.DARK, L.GOLD2, L.GOLD2, 0.12, "cusp", 0.0, 0.1)
    L.lotus(b, cx, cy, zd + 2.7, 5.1, 1.3, 32, L.GOLD, 0.5)
    L.fluted(b, cx, cy, zd + 2.75, 5.0, 5.2, L.GOLD, 28, 16, 0.08, 0.06)
    L.lotus(b, cx, cy, zd + 7.9, 1.4, 0.8, 16, L.GOLD, 0.6, False)
    L.kalash(b, cx, cy, zd + 7.9, 1.5, L.GOLD)
    done("nb_akaltakht", b, M, L.BEAR, L.AT)
    b = bmesh.new()                                                           # the two tall flag masts, the Nishan Sahibs
    flags = []
    for sx in (24.0, 31.0):
        x, y = sx, 113.0
        box(b, x - 1.6, y - 1.6, x + 1.6, y + 1.6, FLOOR, FLOOR + 0.8, L.MB)
        box(b, x - 1.0, y - 1.0, x + 1.0, y + 1.0, FLOOR + 0.8, FLOOR + 1.5, L.MB2)
        H = 33.0 if sx < 28 else 31.0
        prism(b, (x, y, FLOOR + 1.4), (x, y, H), 0.42, 0.24, 12, L.GOLD2)
        for k in range(8):
            lathe(b, [(0.5, 4.0 + k * 3.4), (0.5, 4.25 + k * 3.4)], x, y, 10, L.GOLD2, False)
        L.kalash(b, x, y, H, 0.6, L.GOLD, False)
        pf.beam(b, V((x, y, H + 1.5)), V((x, y, H + 2.6)), 0.06, mat=L.GOLD)
        flags.append((x, y, H))
    done("nb_masts", b, M, L.BEAR, L.AT)
    for x, y, H in flags:
        pf.flag(L.W(x, y, H - 3.4), L.W(x, y, H - 0.4), 5.2, [(0.88, 0.30, 0.01)])


def clock_tower(L, M):
    """The Ghanta Ghar Deori, the main way in on the north-east side: a white gateway tower with four clocks and a gilded dome."""
    b = bmesh.new()
    x0, x1, y0, y1 = 91.0, 104.0, -1.0, 19.0
    z = FLOOR
    cy = (y0 + y1) / 2
    for a, c in ((y0, cy - 3.0), (cy + 3.0, y1)):
        box(b, x0, a, x1, c, -0.3, z + 10.4, L.MB)
    box(b, x0, cy - 3.0, x1, cy + 3.0, z + 4.9, z + 10.4, L.MB)
    for p, w, name in ((L.frame((x0, cy, 0), (-1, 0)), 20.0, "pool"), (L.frame((x1, cy, 0), (1, 0)), 20.0, "town")):
        L.opening(b, p, 0, z, 5.8, 4.85, None, L.MB2, L.MB2, 0.3, "cusp", 0.0, 0.5)
        L.opening(b, p, 0, z, 5.8, 4.85, None, L.GOLD, L.GOLD, 0.45, "cusp", 0.0, 0.16)
        for a in (-7.0, 7.0):
            L.opening(b, p, a, z + 0.6, 2.4, 4.0, L.DARK, L.MB2, L.MB2, 0.2, "cusp", 0.0, 0.25)
            L.opening(b, p, a, z + 6.0, 2.0, 3.0, L.DARK, L.MB2, L.MB2, 0.16, "cusp", 0.0, 0.18)
        for a in (-2.6, 0, 2.6):
            L.opening(b, p, a, z + 7.7, 1.7, 2.2, L.DARK, L.MB2, L.GOLD, 0.14, "cusp", 0.0, 0.12)
        for a in (-9.6, -4.5, 4.5, 9.6):
            prism(b, p(a, z, 0.15), p(a, z + 10.3, 0.15), 0.28, n=8, mat=L.MB)
    L.slab(b, x0, y0, x1, y1, z + 5.6, 0.14, 0.4, L.MB2)
    L.slab(b, x0, y0, x1, y1, z + 10.55, 0.18, 0.8, L.MB)
    parapet(L, b, x0, y0, x1, y1, z + 10.55, L.MB, L.GOLD)
    for sx in (x0 + 1.2, x1 - 1.2):
        for sy in (y0 + 1.4, y1 - 1.4):
            L.chhatri(b, sx, sy, z + 10.55, 1.25, 3.9, L.MB, L.DARK, L.MB)
    # the tower: a middle storey of arches, then the clock stage
    cx = (x0 + x1) / 2
    storey(L, b, cx - 4.4, cy - 4.4, cx + 4.4, cy + 4.4, z + 10.55, 4.4, 3, 1.8, L.MB, L.DARK)
    z2 = z + 15.1
    parapet(L, b, cx - 4.4, cy - 4.4, cx + 4.4, cy + 4.4, z2, L.MB, L.GOLD)
    box(b, cx - 3.2, cy - 3.2, cx + 3.2, cy + 3.2, z2, z2 + 5.0, L.MB)
    for sx in (-3.2, 3.2):
        for sy in (-3.2, 3.2):
            prism(b, (cx + sx, cy + sy, z2), (cx + sx, cy + sy, z2 + 5.2), 0.38, n=8, mat=L.MB)
            L.fluted(b, cx + sx, cy + sy, z2 + 5.2, 0.55, 0.8, L.GOLD, 10, 8)
            L.kalash(b, cx + sx, cy + sy, z2 + 5.95, 0.25, L.GOLD, False)
    L.slab(b, cx - 3.2, cy - 3.2, cx + 3.2, cy + 3.2, z2 + 5.1, 0.16, 0.5, L.MB)
    lathe(b, [(2.6, z2 + 5.1), (2.6, z2 + 6.1), (2.9, z2 + 6.25), (2.5, z2 + 6.4)], cx, cy, 16, L.MB, False)
    L.lotus(b, cx, cy, z2 + 6.35, 2.5, 0.65, 24, L.GOLD, 0.3)
    L.fluted(b, cx, cy, z2 + 6.4, 2.45, 2.7, L.GOLD, 20, 14, 0.09, 0.07)
    L.kalash(b, cx, cy, z2 + 9.0, 0.9, L.GOLD)
    zc, R = z2 + 2.6, 1.45
    dials = []
    for n in ((-1, 0), (1, 0), (0, 1), (0, -1)):
        p = L.frame((cx + n[0] * 3.2, cy + n[1] * 3.2, 0), n)
        ring = lambda r, d: [p(r * math.sin(math.tau * i / 32), zc + r * math.cos(math.tau * i / 32), d) for i in range(32)]
        A, B, C = ring(R + 0.22, 0.1), ring(R, 0.14), ring(R + 0.22, 0.0)
        for i in range(32):
            j = (i + 1) % 32
            L.quad(b, [A[i], B[i], B[j], A[j]], L.INK)
            L.quad(b, [C[i], A[i], A[j], C[j]], L.GOLD)
        L.quad(b, ring(R, 0.09), L.MB)
        for k in range(12):
            u = math.tau * k / 12
            pf.beam(b, p(R * 0.74 * math.sin(u), zc + R * 0.74 * math.cos(u), 0.12), p(R * 0.93 * math.sin(u), zc + R * 0.93 * math.cos(u), 0.12), 0.14 if k % 3 == 0 else 0.08, 0.02, mat=L.INK)
        dials.append((n, p))
    done("nb_clocktower", b, M, L.BEAR, L.AT)
    ink = [M[L.INK]]
    for i, (n, p) in enumerate(dials):
        hands = []
        for name, length, width, off in (("hour", 0.82, 0.18, 0.17), ("minute", 1.24, 0.11, 0.22)):
            hb = bmesh.new()
            pf.beam(hb, p(0, zc - 0.25, off), p(0, zc + length, off), width, 0.03, mat=0)
            hands.append(done("nb_%s%d" % (name, i), hb, ink, L.BEAR, L.AT))
        c, q = L.W(*p(0, zc, 0.14).xy, zc), L.W(*p(0, zc, 1.14).xy, zc)
        pf.clock(hands[0], hands[1], c, (q[0] - c[0], q[1] - c[1], 0.0))


def bungas(L, M):
    """The two octagonal towers of the Ramgarhia Bunga, red sandstone, behind the south-east side."""
    b = bmesh.new()
    for x in (-46.0, -24.0):
        y = -104.0
        R = lambda z: 3.4 - 0.3 * (z - 6.5) / 18.5
        lathe(b, [(4.0, -0.3), (3.9, 6.0), (R(6.5), 6.5), (R(11), 11.0)], x, y, 8, L.STONE, False, 22.5, 382.5)
        for za, zb in ((11.0, 18.0), (18.0, 25.0)):
            lathe(b, [(R(za), za + 0.35), (R(zb), zb)], x, y, 8, L.STONE, False, 22.5, 382.5)
        for z in (11.0, 18.0, 25.0):
            lathe(b, [(R(z), z), (R(z) + 0.6, z), (R(z) + 0.6, z + 0.25), (R(z), z + 0.35)], x, y, 8, L.MB2, False, 22.5, 382.5)
        for z in (8.0, 14.0, 21.0):
            for i in range(8):
                q = pol(R(z + 1.2) * math.cos(math.radians(22.5)), 45 * i)
                p = L.frame((x + q.x, y + q.y, 0), (q.x, q.y))
                L.opening(b, p, 0, z, 1.1, 2.3, L.DARK, L.MB2, L.MB2, 0.15, "cusp", 0.0, 0.12)
        L.chhatri(b, x, y, 25.3, 2.5, 6.0, L.MB, L.DARK, L.STONE)
    # the red gateway block between them
    box(b, -42.0, -108.0, -28.0, -99.0, -0.3, 12.5, L.STONE)
    for p, w, name in L.sides(-42.0, -108.0, -28.0, -99.0):
        for z in (1.0, 5.2, 8.9):
            for a in (-4.0, 0.0, 4.0):
                L.opening(b, p, a, z, 1.9 if w > 10 else 1.2, 2.8, L.DARK, L.MB2, L.MB2, 0.15, "cusp", 0.0, 0.16)
    L.slab(b, -42.0, -108.0, -28.0, -99.0, 12.6, 0.16, 0.6, L.MB2)
    for x in (-40.5, -35.0, -29.5):
        L.chhatri(b, x, -101.0, 12.6, 1.2 if x != -35.0 else 1.9, 3.4 if x != -35.0 else 4.8, L.MB, L.DARK, L.STONE)
    done("nb_bungas", b, M, L.BEAR, L.AT)


def trees(L, mp):
    """The old trees by the water (the Dukh Bhanjani Ber on the clock tower side is the best known); places from the photos."""
    mp.extra_trees = [(*L.W(x, y), FLOOR, k, 0, r) for x, y, k, r in ((80.0, 42.0, 1.05, 0.4), (80.0, -40.0, 0.7, 2.0), (-62.0, 79.0, 0.8, 1.0))]


def pilgrims(L):
    """People with covered heads walking the parikrama clockwise and queuing on the causeway; none in the water."""
    z = FLOOR + 0.03
    def ring(off, zz):
        P = POOL
        q = [(P[0][0] - off, P[0][1] - off), (P[3][0] - off, P[3][1] + off), (P[2][0] + off, P[2][1] + off), (P[1][0] + off, P[1][1] - off)]
        return [(*L.W(*v), zz) for v in q + q[:1]]
    for off, n, w in ((3.2, 190, 2.6), (8.3, 150, 3.6), (15.0, 70, 2.5)):
        pf.walk(ring(off, z), n, w)
    for x in (-1.9, 0.9):
        pf.walk([(*L.W(x, 14.5), L.DECK + 0.02), (*L.W(x, 69.0), L.DECK + 0.02)], 60, 1.7)
    pf.walk([(*L.W(-30, 98), z), (*L.W(30, 98), z)], 60, 12)
    pf.walk([(*L.W(-36, 111), z), (*L.W(20, 110), z)], 40, 10)
    pf.walk([(*L.W(89, 9), z), (*L.W(76, 9), z)], 24, 5)
    for i in range(70):
        x, y = rnd.uniform(-22, 20), rnd.uniform(82, 118)
        pf.stand(*L.W(x, y), z, facing=(L.BEAR + 180) % 360)
    for i in range(40):
        x, y = rnd.uniform(-9, 8), rnd.uniform(8.0, 12.2)
        pf.stand(*L.W(x, y), L.DECK + 0.02, facing=(L.BEAR + 180) % 360)
