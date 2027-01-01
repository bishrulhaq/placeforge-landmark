"""Florence Cathedral (Santa Maria del Fiore) with Giotto's bell tower and the Baptistery of San Giovanni.

Local frame of the cathedral: u runs along the nave from the facade towards the apse (east), v to its left (north),
the origin is the centre of the dome. Every wall is a "Face": a is metres along it (to the right, seen from outside),
z is height, d is how far a piece stands proud of the wall."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "place.json")))["landmark"]
TH = float(P.get("axis_deg", -6.0))
C0 = V((*P.get("centre", (0.0, 0.0)), 0))
CAMP = P.get("campanile", [-100.0, -32.0])       # u, v of the bell tower's axis
BAPT = P.get("baptistery", [-152.0, 0.0])        # u, v of the Baptistery's centre
BR = float(P.get("bapt_apothem", 14.4))
UF = float(P.get("front_u", -112.0))             # the facade

WHITE, WHITE2, GREEN, PINK, TILE, TILE2, TILE3, ROUGH, GLASS, GOLD, BRONZE, LEAD, PAVE, MOSAIC, STONE, DARK = range(16)
rnd = random.Random(1296)
TILES = (TILE, TILE, TILE, TILE2, TILE3)
MATS = []


def materials():
    glow = (1.0, 0.76, 0.48)
    return [mat("fc_white", (0.76, 0.715, 0.615), 0.7, 0.0, glow, 0.3), mat("fc_whitetrim", (0.82, 0.785, 0.69), 0.65, 0.0, glow, 0.36),
            mat("fc_green", (0.045, 0.095, 0.072), 0.55, 0.0, glow, 0.015), mat("fc_pink", (0.47, 0.205, 0.16), 0.65, 0.0, glow, 0.08),
            mat("fc_tile", (0.255, 0.060, 0.025), 0.9, 0.0, (1.0, 0.6, 0.35), 0.14), mat("fc_tileb", (0.22, 0.052, 0.023), 0.9, 0.0, (1.0, 0.6, 0.35), 0.12),
            mat("fc_tilec", (0.30, 0.078, 0.032), 0.9, 0.0, (1.0, 0.6, 0.35), 0.16), mat("fc_roughbrick", (0.30, 0.17, 0.095), 0.95, 0.0, glow, 0.05),
            mat("fc_glass", (0.022, 0.028, 0.038), 0.35, 0.1, (1.0, 0.72, 0.36), 0.25), mat("fc_gold", (0.83, 0.55, 0.13), 0.3, 0.7, glow, 0.5),
            mat("fc_bronze", (0.075, 0.062, 0.040), 0.45, 0.5), mat("fc_lead", (0.27, 0.28, 0.28), 0.6, 0.1),
            mat("fc_paving", (0.30, 0.275, 0.245), 0.95), mat("fc_mosaic", (0.55, 0.36, 0.10), 0.5, 0.2, glow, 0.25),
            mat("fc_stone", (0.36, 0.33, 0.27), 0.9, 0.0, glow, 0.08), mat("fc_shadow", (0.075, 0.062, 0.055), 0.95)]


# ------------------------------------------------------------------ walls and what hangs on them
class Face:
    def __init__(s, bm, p0, p1):
        s.bm, s.o = bm, V((p0[0], p0[1], 0))
        d = V((p1[0] - p0[0], p1[1] - p0[1], 0))
        s.w = d.length
        s.t = d.normalized()
        s.n = V((s.t.y, -s.t.x, 0))

    def p(s, a, z, d=0.0):
        return s.o + s.t * a + s.n * d + V((0, 0, z))

    def poly(s, pts, m, d=0.0):
        if d > 0.17:                    # anything standing well proud of the wall is a solid moulding down to it
            return s.prism(pts, d, m, -0.02)
        f = s.bm.faces.new([s.bm.verts.new(s.p(a, z, d)) for a, z in pts])
        f.material_index = m

    def quad(s, a0, a1, z0, z1, m, d=0.0):
        if a1 - a0 > 1e-3 and z1 - z0 > 1e-3:
            s.poly([(a0, z0), (a1, z0), (a1, z1), (a0, z1)], m, d)

    def frame(s, a0, a1, z0, z1, w, m, d=0.08):
        s.quad(a0, a1, z0, z0 + w, m, d)
        s.quad(a0, a1, z1 - w, z1, m, d)
        s.quad(a0, a0 + w, z0 + w, z1 - w, m, d)
        s.quad(a1 - w, a1, z0 + w, z1 - w, m, d)

    def slab(s, a0, a1, z0, z1, d, m, back=-0.05):
        """A block standing d out of the wall."""
        q = [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]
        loft(s.bm, [[s.p(a, z, k) for a, z in q] for k in (back, d)][::-1], m)

    def prism(s, pts, d, m, back=-0.05):
        loft(s.bm, [[s.p(a, z, k) for a, z in pts] for k in (d, back)], m)

    def line(s, a0, z0, a1, z1, w, m, d=0.1):
        """A painted strip from one point to another."""
        u = V((a1 - a0, z1 - z0))
        if u.length < 1e-3:
            return
        q = V((-u.y, u.x)).normalized() * w / 2
        s.poly([(a0 - q.x, z0 - q.y), (a1 - q.x, z1 - q.y), (a1 + q.x, z1 + q.y), (a0 + q.x, z0 + q.y)], m, d)

    def path(s, pts, w, m, d=0.1):
        for (a, z), (b, y) in zip(pts, pts[1:]):
            s.line(a, z, b, y, w, m, d)

    def panels(s, a0, a1, z0, z1, cw, ch, style=0, d=0.07):
        """The marble inlay: rows of tall panels, each a dark green frame with a pink one inside."""
        nx = max(1, round((a1 - a0) / cw))
        nz = max(1, round((z1 - z0) / ch))
        w, h = (a1 - a0) / nx, (z1 - z0) / nz
        for i in range(nx):
            for j in range(nz):
                x0, y0 = a0 + i * w, z0 + j * h
                g = min(0.34, w * 0.13)
                e = min(0.28, w * 0.09)
                s.frame(x0 + e, x0 + w - e, y0 + e, y0 + h - e, g, GREEN, d)
                ix = e + g + min(0.3, w * 0.09)
                if w - 2 * ix > 0.7 and h - 2 * ix > 0.7:
                    s.frame(x0 + ix, x0 + w - ix, y0 + ix, y0 + h - ix, g * 0.8, PINK if (style + j) % 2 == 0 else GREEN, d + 0.01)
                    jx = ix + g + min(0.3, w * 0.1)
                    if style == 1 and w - 2 * jx > 0.6 and h - 2 * jx > 0.6:
                        s.quad(x0 + jx, x0 + w - jx, y0 + jx, y0 + h - jx, GREEN, d + 0.02)

    def striped(s, a0, a1, z0, z1, d=0.06, step=1.5):
        z = z0 + step * 0.6
        while z < z1 - 0.3:
            s.quad(a0, a1, z, z + step * 0.28, GREEN, d)
            z += step

    def cornice(s, z, h=0.9, d=0.7, a0=0.0, a1=None, dent=True):
        a1 = s.w if a1 is None else a1
        s.slab(a0, a1, z, z + h * 0.45, d * 0.55, WHITE2)
        s.slab(a0 - 0.01, a1 + 0.01, z + h * 0.45, z + h, d, WHITE2)
        s.quad(a0, a1, z - 0.35, z, GREEN, 0.09)
        s.quad(a0, a1, z - 0.75, z - 0.45, PINK, 0.09)
        if dent:
            n = int((a1 - a0) / 1.1)
            for i in range(n):
                x = a0 + (a1 - a0) * (i + 0.5) / n
                s.slab(x - 0.2, x + 0.2, z + h * 0.08, z + h * 0.45, d * 0.9, STONE, d * 0.5)

    def arch(s, ac, z0, w, zs, n=7, sharp=0.75):
        """Outline of a pointed (or, with sharp=0, round) arch: from the left foot over the point to the right foot."""
        h = w / 2
        if sharp <= 0:
            top = [(ac - h * math.cos(math.pi * i / (2 * n)), zs + h * math.sin(math.pi * i / (2 * n))) for i in range(2 * n + 1)]
        else:
            R = h * (1 + sharp)
            cx = ac - h + R
            a_end = math.acos((cx - ac) / R)
            left = [(cx - R * math.cos(a_end * i / n), zs + R * math.sin(a_end * i / n)) for i in range(n + 1)]
            top = left + [(2 * ac - a, z) for a, z in left[-2::-1]]
        return [(ac - h, z0)] + top + [(ac + h, z0)]

    def window(s, ac, z0, w, h, sharp=0.75, lights=2, gable=True, d=0.1):
        """A tall Gothic window: glass set in white and green mouldings, thin shafts, a steep gable over it."""
        rise = w / 2 * math.sqrt((1 + sharp) ** 2 - sharp ** 2) if sharp > 0 else w / 2
        zs = z0 + h - rise
        for grow, m, k, thick in ((0.9, WHITE2, d + 0.16, 0.34), (0.55, GREEN, d + 0.12, 0.28), (0.25, PINK, d + 0.08, 0.22)):
            s.path(s.arch(ac, z0 - 0.1, w + grow * 2, zs, sharp=sharp), thick, m, k)
        s.poly(s.arch(ac, z0, w, zs, sharp=sharp), GLASS, d)
        s.path(s.arch(ac, z0, w, zs, sharp=sharp), 0.26, WHITE2, d + 0.14)
        for i in range(1, lights):
            x = ac - w / 2 + w * i / lights
            s.slab(x - 0.09, x + 0.09, z0, zs + rise * 0.35, d + 0.16, WHITE2, d)
        for i in range(lights):
            x = ac - w / 2 + w * (i + 0.5) / lights
            s.path(s.arch(x, zs - 0.2, w / lights, zs - 0.2, 5, sharp), 0.16, WHITE2, d + 0.15)
        s.slab(ac - w / 2 - 0.9, ac + w / 2 + 0.9, z0 - 0.55, z0 - 0.15, d + 0.4, WHITE2)
        if gable:
            top = z0 + h + w * 0.95
            ww = w / 2 + 1.05
            s.path([(ac - ww, zs + rise * 0.15), (ac, top), (ac + ww, zs + rise * 0.15)], 0.42, WHITE2, d + 0.3)
            s.path([(ac - ww + 0.5, zs + rise * 0.3), (ac, top - 0.8), (ac + ww - 0.5, zs + rise * 0.3)], 0.22, GREEN, d + 0.22)
            s.ring(ac, z0 + h + w * 0.38, w * 0.16, w * 0.27, PINK, d + 0.24)
            s.slab(ac - 0.16, ac + 0.16, top - 0.2, top + 0.9, d + 0.35, WHITE2, d)
            for x in (ac - ww - 0.1, ac + ww + 0.1):
                s.slab(x - 0.22, x + 0.22, z0 - 0.2, zs + rise * 0.6, d + 0.4, WHITE2)
                s.prism([(x - 0.32, zs + rise * 0.6), (x + 0.32, zs + rise * 0.6), (x, zs + rise * 0.6 + 1.5)], d + 0.42, WHITE2, d)

    def ring(s, ac, zc, r0, r1, m, d=0.1, n=24):
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            s.poly([(ac + r1 * math.cos(a), zc + r1 * math.sin(a)), (ac + r1 * math.cos(b), zc + r1 * math.sin(b)),
                    (ac + r0 * math.cos(b), zc + r0 * math.sin(b)), (ac + r0 * math.cos(a), zc + r0 * math.sin(a))], m, d)

    def oculus(s, ac, zc, r, d=0.1):
        """A round window: deep rings of white, green and pink marble round dark glass, with a square panel behind."""
        s.frame(ac - r * 1.38, ac + r * 1.38, zc - r * 1.38, zc + r * 1.38, 0.4, GREEN, d)
        n = 28
        for r0, r1, k in ((r * 1.02, r * 1.24, 0.35), (r * 0.74, r * 0.88, 0.55)):      # two raised white rings, with a side face
            loft(s.bm, [[s.p(ac + rr * math.cos(2 * math.pi * i / n), zc + rr * math.sin(2 * math.pi * i / n), kk) for i in range(n)] for rr, kk in ((r1, -0.05), (r1, k), (r0, k), (r0, d))], WHITE2, cap=False)
        s.ring(ac, zc, r * 0.88, r * 1.02, GREEN, d + 0.14, n)
        s.ring(ac, zc, r * 0.61, r * 0.74, PINK, d + 0.1, n)
        s.poly([(ac + r * 0.61 * math.cos(2 * math.pi * i / n), zc + r * 0.61 * math.sin(2 * math.pi * i / n)) for i in range(n)], GLASS, d + 0.06)
        for i in range(8):
            a = math.pi * i / 8
            s.line(ac - r * 0.6 * math.cos(a), zc - r * 0.6 * math.sin(a), ac + r * 0.6 * math.cos(a), zc + r * 0.6 * math.sin(a), 0.1, LEAD, d + 0.08)


def walls(bm, pts, z0, z1, closed=True, mat=WHITE):
    """Wall faces round a polygon given anticlockwise; returns the Faces."""
    out = []
    for p0, p1 in zip(pts, pts[1:] + pts[:1] if closed else pts[1:]):
        f = Face(bm, p0, p1)
        f.quad(0, f.w, z0, z1, mat)
        out.append(f)
    return out


def flat(bm, pts, z, mat):
    f = bm.faces.new([bm.verts.new((x, y, z)) for x, y in pts])
    f.material_index = mat


def roofq(bm, q, mat):
    f = bm.faces.new([bm.verts.new(p) for p in q])
    f.material_index = mat
    return f


def tiled(bm, a0, a1, b0, b1, nx=8, nz=6, mats=TILES):
    """A sloping roof quad (lower edge a0 -> a1, upper edge b0 -> b1) laid in strips of slightly different tile."""
    a0, a1, b0, b1 = map(V, (a0, a1, b0, b1))
    for j in range(nz):
        for i in range(nx):
            def P(x, y):
                return a0.lerp(a1, x).lerp(b0.lerp(b1, x), y)
            q = [P(i / nx, j / nz), P((i + 1) / nx, j / nz), P((i + 1) / nx, (j + 1) / nz), P(i / nx, (j + 1) / nz)]
            if (q[2] - q[3]).length < 0.02:
                q = q[:3]
            roofq(bm, q, rnd.choice(mats))


def octagon(cx, cy, ap, turn=0.0):
    """Anticlockwise octagon of apothem ap, its faces looking along turn + 45 i degrees. Edge i faces turn + 45 i."""
    R = ap / math.cos(math.radians(22.5))
    return [(cx + R * math.cos(math.radians(turn - 22.5 + 45 * i)), cy + R * math.sin(math.radians(turn - 22.5 + 45 * i))) for i in range(8)]


def pinnacle(bm, x, y, z, h=4.0, r=0.5):
    prism(bm, (x, y, z), (x, y, z + h * 0.45), r, n=8, mat=WHITE2, smooth=False)
    prism(bm, (x, y, z + h * 0.45), (x, y, z + h), r * 1.25, 0.03, n=8, mat=WHITE2, smooth=False, cap=True)


# ------------------------------------------------------------------ the dome
AP = 25.6                     # apothem of the drum
RC = AP / math.cos(math.radians(22.5))
Z_DRUM, Z_SPRING, H_DOME = 39.0, 54.0, 36.0
RAD = 1.6 * RC                # "quinto acuto": the curve's radius is 4/5 of the span
XC = RC - RAD


def dome_r(h):
    return XC + math.sqrt(max(0.0, RAD * RAD - h * h))


def corner(i, r, z):
    a = math.radians(-22.5 + 45 * i)
    return V((r * math.cos(a), r * math.sin(a), z))


def dome(bm):
    K, N = 44, 14
    H = [H_DOME * k / K for k in range(K + 1)]
    for i in range(8):
        for k in range(K):
            r0, r1 = dome_r(H[k]), dome_r(H[k + 1])
            a0, a1 = corner(i, r0, Z_SPRING + H[k]), corner(i + 1, r0, Z_SPRING + H[k])
            b0, b1 = corner(i, r1, Z_SPRING + H[k]), corner(i + 1, r1, Z_SPRING + H[k]); b0.z = b1.z = Z_SPRING + H[k + 1]
            for j in range(N):
                q = [a0.lerp(a1, j / N), a0.lerp(a1, (j + 1) / N), b0.lerp(b1, (j + 1) / N), b0.lerp(b1, j / N)]
                roofq(bm, q, rnd.choice((TILE, TILE, TILE, TILE, TILE, TILE2, TILE3)))
        # the small square openings in the shell
        na = math.radians(45 * i)
        n, t = V((math.cos(na), math.sin(na), 0)), V((-math.sin(na), math.cos(na), 0))
        for h, off in ((5.5, (-4.5, 4.5)), (16.0, (-2.8, 2.8)), (26.0, (0.0,))):
            def skin(z):                                   # on the faceted shell itself, which is straight between its rings
                k = min(K - 1, int(z / H_DOME * K))
                t = z / H_DOME * K - k
                return (dome_r(H[k]) * (1 - t) + dome_r(H[k + 1]) * t) * math.cos(math.radians(22.5)) + 0.07
            r, r2 = skin(h), skin(h + 0.9)
            for x in off:
                roofq(bm, [n * r + t * (x - 0.4) + V((0, 0, Z_SPRING + h)), n * r + t * (x + 0.4) + V((0, 0, Z_SPRING + h)),
                           n * r2 + t * (x + 0.4) + V((0, 0, Z_SPRING + h + 0.9)), n * r2 + t * (x - 0.4) + V((0, 0, Z_SPRING + h + 0.9))], DARK)
    # the eight white marble ribs, each a thick raised band that thins towards the top
    for i in range(8):
        a = math.radians(-22.5 + 45 * i)
        d, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        rings = []
        for k in range(0, K + 1, 2):
            r, z = dome_r(H[k]), Z_SPRING + H[k]
            w, out = 1.15 - 0.4 * k / K, 1.05 - 0.35 * k / K
            rings.append([d * (r - 0.5) - t * w + V((0, 0, z)), d * (r + out * 0.55) - t * w + V((0, 0, z)), d * (r + out) - t * w * 0.45 + V((0, 0, z)),
                          d * (r + out) + t * w * 0.45 + V((0, 0, z)), d * (r + out * 0.55) + t * w + V((0, 0, z)), d * (r - 0.5) + t * w + V((0, 0, z))])
        loft(bm, rings, WHITE2, close=False)


def lantern(bm):
    z = Z_SPRING + H_DOME                       # 90 m: the ring the eight faces meet in
    r = dome_r(H_DOME)
    lathe(bm, [(r - 0.6, z - 1.4), (r + 1.0, z - 0.6), (r + 1.5, z), (r + 1.5, z + 0.5), (0.5, z + 0.5)], n=8, mat=WHITE2, smooth=False, a0=-22.5, a1=337.5)
    for i in range(8):                          # the gallery rail
        a, b = corner(i, r + 1.35, z + 0.5), corner(i + 1, r + 1.35, z + 0.5)
        for k in range(10):
            p = a.lerp(b, k / 10)
            pf.beam(bm, p, p + V((0, 0, 1.15)), 0.16, mat=WHITE2)
        pf.beam(bm, a + V((0, 0, 1.2)), b + V((0, 0, 1.2)), 0.3, mat=WHITE2)
    core = octagon(0, 0, 3.15)
    for f in walls(bm, core, z + 0.4, z + 11.6, mat=WHITE2):
        f.poly(f.arch(f.w / 2, z + 1.4, f.w - 0.9, z + 8.6, sharp=0), DARK, 0.06)
        f.path(f.arch(f.w / 2, z + 1.4, f.w - 0.9, z + 8.6, sharp=0), 0.22, WHITE2, 0.16)
        f.slab(f.w / 2 - 0.08, f.w / 2 + 0.08, z + 1.4, z + 8.6, 0.18, WHITE2)
    for i in range(8):                          # buttresses with their curled brackets, and a pinnacle on each
        a = math.radians(-22.5 + 45 * i)
        d, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        prof = [(6.3, z + 0.4), (6.3, z + 6.4), (5.7, z + 6.9), (4.9, z + 7.1), (4.2, z + 7.9), (3.8, z + 9.4), (3.2, z + 9.8), (3.2, z + 0.4)]
        loft(bm, [[d * x + t * s + V((0, 0, h)) for x, h in prof] for s in (-0.32, 0.32)], WHITE2)
        pinnacle(bm, d.x * 5.9, d.y * 5.9, z + 6.3, 3.6, 0.38)
        prism(bm, (d.x * 3.55, d.y * 3.55, z + 0.4), (d.x * 3.55, d.y * 3.55, z + 11.6), 0.36, n=8, mat=WHITE2, smooth=False)
    lathe(bm, [(3.4, z + 11.4), (4.3, z + 11.9), (4.3, z + 12.5), (3.2, z + 12.7), (3.0, z + 13.4)], n=16, mat=WHITE2, smooth=False, a0=-22.5, a1=337.5)
    for i in range(8):
        a = math.radians(-22.5 + 45 * i)
        pinnacle(bm, 3.9 * math.cos(a), 3.9 * math.sin(a), z + 12.4, 3.0, 0.34)
    lathe(bm, [(3.0, z + 13.3), (1.75, z + 16.6), (0.85, z + 19.2), (0.55, z + 19.9), (0.65, z + 20.2)], n=16, mat=WHITE, smooth=False, a0=-22.5, a1=337.5)
    for i in range(8):
        a = math.radians(-22.5 + 45 * i)
        pf.beam(bm, V((3.02 * math.cos(a), 3.02 * math.sin(a), z + 13.3)), V((0.6 * math.cos(a), 0.6 * math.sin(a), z + 20.0)), 0.3, mat=WHITE2)
    zb = z + 21.2                               # the gilded copper ball, about 2.4 m across, and the cross: 114.5 m
    lathe(bm, [(0.04 if k in (0, 10) else 1.2 * math.sin(math.pi * k / 10), zb - 1.2 * math.cos(math.pi * k / 10)) for k in range(11)], n=16, mat=GOLD)
    pf.beam(bm, V((0, 0, zb + 1.1)), V((0, 0, 114.5)), 0.24, mat=GOLD)
    pf.beam(bm, V((0, -0.8, 113.6)), V((0, 0.8, 113.6)), 0.22, mat=GOLD)


def drum(bm):
    oct_ = octagon(0, 0, AP)
    for i, f in enumerate(walls(bm, oct_, 0, Z_SPRING)):
        w = f.w
        f.cornice(Z_DRUM - 1.2, 1.2, 1.0)
        f.quad(0, w, Z_DRUM + 0.5, Z_DRUM + 0.9, GREEN, 0.07)
        for a0 in (0.9, w - 5.4):               # two columns of tall panels either side of the round window
            f.panels(a0, a0 + 4.5, Z_DRUM + 1.0, 48.4, 2.25, 3.7, 0)
        f.oculus(w / 2, 44.4, 3.05)
        f.slab(0, 0.75, Z_DRUM, Z_SPRING, 0.45, WHITE2); f.slab(w - 0.75, w, Z_DRUM, Z_SPRING, 0.45, WHITE2)
        f.cornice(48.9, 0.8, 0.8)
        if i == 7:                              # Baccio d'Agnolo's gallery: built on this one side only (south-east)
            f.quad(0.4, w - 0.4, 49.7, 53.2, WHITE, 0.1)
            n = 14
            for k in range(n):
                x = 0.5 + (w - 1.0) * (k + 0.5) / n
                f.poly(f.arch(x, 50.1, 0.95, 52.2, 4, 0), DARK, 0.14)
                f.path(f.arch(x, 50.1, 1.1, 52.2, 4, 0), 0.18, WHITE2, 0.5)
                f.slab(x - (w - 1.0) / n / 2 - 0.1, x - (w - 1.0) / n / 2 + 0.1, 49.7, 53.2, 0.75, WHITE2)
            f.slab(0.2, w - 0.2, 53.2, 54.1, 1.35, WHITE2)
        else:                                   # the other seven still show the bare brick toothing
            f.quad(0.75, w - 0.75, 49.7, 53.8, ROUGH, 0.05)
            for row, z in enumerate((50.6, 52.2)):
                for k in range(18):
                    x = 1.0 + (w - 2.0) * (k + 0.25 + 0.5 * row) / 18
                    f.slab(x - 0.18, x + 0.18, z, z + 0.4, 0.4, STONE)
            f.slab(0.2, w - 0.2, 53.7, 54.3, 0.55, STONE)


# ------------------------------------------------------------------ the three great apses (tribunes), the corner blocks and the little exedrae
def tribune(bm, ang):
    """A five-sided apse on the drum face looking along ang: chapel walls, their roofs, the upper apse and its half dome."""
    n, t = pol(1, ang), pol(1, ang + 90)
    c = n * AP

    def pts(r):
        q = [c + pol(r, ang + a) for a in (-90, -54, -18, 18, 54, 90)]
        return [(p.x, p.y) for p in q]
    low = pts(20.5)
    for f in walls(bm, low, 0, 27.0, closed=False):
        w = f.w
        f.striped(0, 1.0, 2.0, 27.0); f.striped(w - 1.0, w, 2.0, 27.0)
        f.slab(0, 0.8, 0, 27.0, 0.6, WHITE2); f.slab(w - 0.8, w, 0, 27.0, 0.6, WHITE2)
        f.slab(0, w, 0, 1.6, 0.5, STONE)
        f.panels(1.1, w - 1.1, 1.9, 7.4, 1.9, 5.4, 0)
        f.cornice(7.9, 0.5, 0.45, dent=False)
        f.window(w / 2, 9.4, 2.9, 11.5)
        for a0, a1 in ((1.1, w / 2 - 3.2), (w / 2 + 3.2, w - 1.1)):
            f.panels(a0, a1, 9.0, 22.6, 1.7, 6.8, 1)
        f.panels(1.1, w - 1.1, 23.2, 25.8, 1.25, 2.6, 0)
        f.cornice(26.6, 1.0, 0.9)
    up = pts(14.2)
    for (x0, y0), (x1, y1), (X0, Y0), (X1, Y1) in zip(low, low[1:], up, up[1:]):        # lean-to tile roof over the chapels
        tiled(bm, (x0, y0, 27.4), (x1, y1, 27.4), (X0, Y0, 31.6), (X1, Y1, 31.6), 8, 5)
    for f in walls(bm, up, 27.0, 37.6, closed=False):
        w = f.w
        f.panels(0.7, w - 0.7, 32.0, 36.2, 1.6, 4.2, 0)
        f.oculus(w / 2, 34.1, 1.25)
        f.cornice(37.0, 0.9, 0.8)
    # buttress fins on the upper apse, one over each corner
    for k, a in enumerate((-90, -54, -18, 18, 54, 90)):
        if k in (0, 5):
            continue
        d = pol(1, ang + a)
        tt = V((-d.y, d.x, 0))
        prof = [(13.6, 29.5), (20.4, 27.6), (20.4, 29.4), (19.2, 30.1), (15.2, 36.6), (14.2, 37.8), (13.6, 37.8)]
        loft(bm, [[c + d * x + tt * s + V((0, 0, h)) for x, h in prof] for s in (-0.55, 0.55)], WHITE2)
        pinnacle(bm, (c + d * 19.8).x, (c + d * 19.8).y, 28.8, 5.0, 0.55)
    # the half dome, tiled, with white ribs
    K = 8
    rr = lambda k: 13.9 * math.cos(math.radians(80) * k / K)
    zz = lambda k: 37.8 + 9.2 * math.sin(math.radians(80) * k / K)
    angs = (-90, -54, -18, 18, 54, 90)
    for a, b in zip(angs, angs[1:]):
        for k in range(K):
            q = [c + pol(rr(k), ang + a) + V((0, 0, zz(k))), c + pol(rr(k), ang + b) + V((0, 0, zz(k))),
                 c + pol(rr(k + 1), ang + b) + V((0, 0, zz(k + 1))), c + pol(rr(k + 1), ang + a) + V((0, 0, zz(k + 1)))]
            for j in range(4):
                roofq(bm, [q[0].lerp(q[1], j / 4), q[0].lerp(q[1], (j + 1) / 4), q[3].lerp(q[2], (j + 1) / 4), q[3].lerp(q[2], j / 4)], rnd.choice(TILES))
    for a in angs[1:-1]:
        for k in range(K):
            pf.beam(bm, c + pol(rr(k) + 0.25, ang + a) + V((0, 0, zz(k))), c + pol(rr(k + 1) + 0.25, ang + a) + V((0, 0, zz(k + 1))), 0.6, mat=WHITE2)
    top = c + pol(rr(K), ang)
    pinnacle(bm, c.x + n.x * 1.6, c.y + n.y * 1.6, 46.6, 3.0, 0.6)
    flat(bm, [((c + pol(rr(K), ang + a)).x, (c + pol(rr(K), ang + a)).y) for a in angs] , zz(K), LEAD)


def corner_block(bm, ang):
    """The sacristy block that fills a diagonal face, and on it the round white exedra with its niches (a "dead tribune")."""
    n, t = pol(1, ang), pol(1, ang + 90)
    half = AP * math.tan(math.radians(22.5))
    q = [n * (AP - 1) - t * half, n * (AP + 10.5) - t * (half - 1.0), n * (AP + 10.5) + t * (half - 1.0), n * (AP - 1) + t * half]
    pts = [(p.x, p.y) for p in q]
    for f in walls(bm, pts, 0, 27.0, closed=False):
        w = f.w
        f.slab(0, w, 0, 1.6, 0.5, STONE)
        f.panels(0.6, w - 0.6, 1.9, 7.4, 1.9, 5.4, 0)
        f.cornice(7.9, 0.5, 0.45, dent=False)
        f.panels(0.6, w - 0.6, 9.0, 25.8, 2.1, 8.4, 1)
        if w > 14:
            f.window(w / 2, 11.0, 2.2, 8.5)
        f.cornice(26.6, 1.0, 0.9)
    tiled(bm, (pts[1][0], pts[1][1], 27.4), (pts[2][0], pts[2][1], 27.4), (pts[0][0], pts[0][1], 29.4), (pts[3][0], pts[3][1], 29.4), 10, 4)
    c = n * (AP + 0.3)
    R = 7.2
    angs = [ang - 90 + 18 * i for i in range(11)]
    ring = [((c + pol(R, a)).x, (c + pol(R, a)).y) for a in angs]
    flat(bm, ring, 29.0, WHITE2)
    for i, f in enumerate(walls(bm, ring, 27.4, 37.6, closed=False, mat=WHITE2)):
        if i % 2 == 0:
            f.poly(f.arch(f.w / 2, 30.4, f.w - 0.55, 34.2, sharp=0), DARK, 0.05)
            f.path(f.arch(f.w / 2, 30.4, f.w - 0.55, 34.2, sharp=0), 0.3, WHITE2, 0.2)
        else:
            for x in (f.w * 0.27, f.w * 0.73):
                prism(bm, f.p(x, 30.4, 0.35), f.p(x, 35.4, 0.35), 0.28, n=8, mat=WHITE2)
        f.cornice(36.6, 1.0, 0.8, dent=False)
    for a, b in zip(angs, angs[1:]):
        p0, p1 = c + pol(R + 0.5, a), c + pol(R + 0.5, b)
        tiled(bm, (p0.x, p0.y, 37.6), (p1.x, p1.y, 37.6), (c.x, c.y, 41.2), (c.x, c.y, 41.2), 2, 3, (WHITE, WHITE2))
    pinnacle(bm, c.x + n.x * 0.6, c.y + n.y * 0.6, 40.6, 2.2, 0.4)


# ------------------------------------------------------------------ nave, aisles and facade
HN, HA = 10.8, 20.8           # half widths of the nave and of the whole front
Z_AISLE, Z_NAVE, Z_RIDGE = 27.0, 40.6, 44.8


def nave(bm):
    u0, u1 = UF + 1.5, -AP + 1.0
    bays = [u0, u0 + (u1 - u0) * 0.25, u0 + (u1 - u0) * 0.5, u0 + (u1 - u0) * 0.75, u1]
    for s in (-1, 1):                           # s = -1 south (towards the bell tower), +1 north
        y = s * HA
        f = Face(bm, (u0, y), (u1, y)) if s < 0 else Face(bm, (u1, y), (u0, y))
        f.quad(0, f.w, 0, Z_AISLE, WHITE)
        f.slab(0, f.w, 0, 1.5, 0.55, STONE)
        f.slab(0, f.w, 7.8, 8.4, 0.35, WHITE2)
        f.cornice(Z_AISLE - 0.9, 1.3, 1.2)
        L = f.w / 4
        for i in range(4):
            a = i * L
            f.panels(a + 1.5, a + L - 1.5, 1.9, 7.4, 2.1, 5.4, 0)
            wins = (L * 0.5,) if i < 2 else (L * 0.33, L * 0.68)
            cuts = [1.5]
            for x in wins:
                ww = 2.5 if i < 2 else 2.2
                f.window(a + x, 10.6, ww, 11.6)
                cuts += [x - ww / 2 - 1.5, x + ww / 2 + 1.5]
            cuts.append(L - 1.5)
            for c0, c1 in zip(cuts[::2], cuts[1::2]):
                if c1 - c0 > 1.2:
                    f.panels(a + c0, a + c1, 8.9, 23.6, 1.85, 7.3, 1)
            f.panels(a + 1.5, a + L - 1.5, 23.9, 25.5, 1.3, 1.6, 0)
        for i in range(5):                      # pilaster buttresses with their pinnacles
            a = min(max(i * L, 0.8), f.w - 0.8)
            f.slab(a - 1.1, a + 1.1, 0, Z_AISLE + 0.4, 1.0, WHITE2)
            for z in (9.5, 16.5):
                f.frame(a - 0.8, a + 0.8, z, z + 5.6, 0.25, GREEN, 1.06)
            f.quad(a - 0.8, a + 0.8, 2.2, 7.0, PINK, 1.05)
            p = f.p(a, 0, 0.35)
            pinnacle(bm, p.x, p.y, Z_AISLE + 0.4, 4.2, 0.55)
        door_a = L * 3.62 if s < 0 else L * 0.38           # the Porta dei Canonici (south) and the Porta della Mandorla (north)
        f.quad(door_a - 2.1, door_a + 2.1, 0, 7.4, BRONZE, 0.75)
        f.path(f.arch(door_a, 0, 5.4, 7.6), 0.6, WHITE2, 0.9)
        f.poly([(a_, z_) for a_, z_ in f.arch(door_a, 7.6, 4.4, 7.7)], MOSAIC, 0.8)
        f.path([(door_a - 3.6, 7.8), (door_a, 14.6), (door_a + 3.6, 7.8)], 0.5, WHITE2, 1.0)
        # aisle roof (lean-to) and the clerestory wall of the nave with its round windows
        tiled(bm, *(((u0, y * 1.0, Z_AISLE + 0.4), (u1, y, Z_AISLE + 0.4), (u0, s * HN, 31.4), (u1, s * HN, 31.4)) if s < 0 else
                    ((u1, y, Z_AISLE + 0.4), (u0, y, Z_AISLE + 0.4), (u1, s * HN, 31.4), (u0, s * HN, 31.4))), 40, 6)
        g = Face(bm, (u0, s * HN), (u1, s * HN)) if s < 0 else Face(bm, (u1, s * HN), (u0, s * HN))
        g.quad(0, g.w, Z_AISLE, Z_NAVE, WHITE)
        g.cornice(Z_NAVE - 0.6, 1.2, 1.1)
        for i in range(4):
            a = i * L
            g.oculus(a + L / 2, 35.6, 2.4)
            for c0, c1 in ((1.0, L / 2 - 3.8), (L / 2 + 3.8, L - 1.0)):
                g.panels(a + c0, a + c1, 31.8, 39.0, 1.9, 7.2, 0)
        for i in range(5):
            a = min(max(i * L, 0.6), g.w - 0.6)
            g.slab(a - 0.75, a + 0.75, 31.0, Z_NAVE, 0.8, WHITE2)
            p = g.p(a, 0, 0.3)
            pinnacle(bm, p.x, p.y, Z_NAVE + 0.5, 3.0, 0.4)
        tiled(bm, *(((u0, s * (HN + 0.9), Z_NAVE + 0.55), (u1, s * (HN + 0.9), Z_NAVE + 0.55), (u0, 0, Z_RIDGE), (u1, 0, Z_RIDGE)) if s < 0 else
                    ((u1, s * (HN + 0.9), Z_NAVE + 0.55), (u0, s * (HN + 0.9), Z_NAVE + 0.55), (u1, 0, Z_RIDGE), (u0, 0, Z_RIDGE))), 56, 7)
    pf.beam(bm, V((u0, 0, Z_RIDGE)), V((u1, 0, Z_RIDGE)), 0.7, mat=TILE2)
    # the wall where the nave roof meets the drum
    g = Face(bm, (u1 - 0.1, HN), (u1 - 0.1, -HN))
    g.poly([(0, Z_NAVE), (HN * 2, Z_NAVE), (HN, Z_RIDGE)], WHITE)


def statue(f, a, z, h, d=0.45):
    """A small plain figure in a niche: a tapering robe and a head, at its true size."""
    p = f.p(a, z, d)
    prism(f.bm, p, p + V((0, 0, h * 0.8)), h * 0.17, h * 0.09, n=8, mat=WHITE2, cap=True)
    prism(f.bm, p + V((0, 0, h * 0.78)), p + V((0, 0, h)), h * 0.09, h * 0.07, n=8, mat=WHITE2, cap=True)


def facade(bm):
    """The front of 1876 to 1887 by Emilio De Fabris. a runs left to right as you face it: north is on the left."""
    f = Face(bm, (UF, HA), (UF, -HA))
    W, m = f.w, HA
    side = HA - HN
    back = Face(bm, (UF + 1.5, -HA), (UF + 1.5, HA))
    # the front slab: side bays with sloping tops, the middle with its gable
    outline = [(0, 0), (W, 0), (W, 33.0), (W - side, 36.4), (W - side, 43.2), (m, 50.2), (side, 43.2), (side, 36.4), (0, 33.0)]
    f.poly(outline, WHITE)
    back.poly([(W - a, z) for a, z in outline][::-1], WHITE)
    for (a, z), (b, y) in zip(outline[1:], outline[2:] + outline[:1]):
        roofq(bm, [f.p(a, z), f.p(a, z, -1.5), f.p(b, y, -1.5), f.p(b, y)], WHITE2)
    f.slab(0, W, 0, 1.6, 0.7, STONE)
    for (a0, z0), (a1, z1) in (((0, 33.0), (side, 36.4)), ((side, 43.2), (m, 50.2)), ((m, 50.2), (W - side, 43.2)), ((W - side, 36.4), (W, 33.0))):
        n = max(3, int(abs(a1 - a0) / 0.95))
        for k in range(n):
            x, z = a0 + (a1 - a0) * (k + 0.5) / n, z0 + (z1 - z0) * (k + 0.5) / n
            f.poly(f.arch(x, z - 1.7, 0.6, z - 0.9, 3, 0), DARK, 0.16)
            f.slab(x - 0.14, x + 0.14, z - 0.7, z + 0.15, 0.85, WHITE2)
            f.slab(x - 0.2, x + 0.2, z + 0.4, z + 1.35, 0.5, WHITE2)
        f.line(a0, z0 + 0.25, a1, z1 + 0.25, 0.5, WHITE2, 1.0)
        for d in (0.1, 0.9):
            pf.beam(bm, f.p(a0, z0 + 0.3, d * 0.6), f.p(a1, z1 + 0.3, d * 0.6), 0.45, mat=WHITE2)
    for x in (0.9, side, W - side, W - 0.9):               # the four great pilasters
        top = 36.5 if x in (0.9, W - 0.9) else 46.0
        f.slab(x - 1.25, x + 1.25, 0, top, 1.15, WHITE2)
        for z in (2.2, 9.4, 16.8, 27.8) + ((35.6,) if top > 40 else ()):
            f.frame(x - 0.9, x + 0.9, z, z + 6.2, 0.26, GREEN, 1.2)
            f.quad(x - 0.38, x + 0.38, z + 0.8, z + 5.4, PINK, 1.21)
        for z in (9.0, 16.2, 27.2):
            f.slab(x - 1.4, x + 1.4, z, z + 0.4, 1.35, WHITE2)
        p = f.p(x, 0, 0.5)
        pinnacle(bm, p.x, p.y, top, 5.5, 0.85)
        for dx in (-0.95, 0.95):
            q = f.p(x + dx, 0, 0.9)
            pinnacle(bm, q.x, q.y, top - 1.0, 3.0, 0.3)
    # the three doors: bronze leaves, mosaic in a pointed lunette, a steep gable
    for x, dw, zd, zs, apex in ((side / 2, 3.6, 8.0, 9.2, 19.6), (m, 5.4, 10.6, 11.8, 23.6), (W - side / 2, 3.6, 8.0, 9.2, 19.6)):
        f.quad(x - dw / 2, x + dw / 2, 0, zd, BRONZE, 0.2)
        f.line(x, 0, x, zd, 0.14, DARK, 0.25)
        for k in range(1, 5):
            f.line(x - dw / 2, zd * k / 5, x + dw / 2, zd * k / 5, 0.12, GOLD, 0.24)
        f.poly(f.arch(x, zd + 0.5, dw, zs), MOSAIC, 0.2)
        for grow, mm, k, th in ((0.1, WHITE2, 1.15, 0.45), (0.8, GREEN, 0.9, 0.35), (1.45, PINK, 0.7, 0.35), (2.1, WHITE2, 0.85, 0.5)):
            f.path(f.arch(x, 0, dw + grow, zs), th, mm, k)
        f.slab(x - dw / 2, x + dw / 2, zd, zd + 0.5, 0.6, WHITE2)
        h = dw / 2 + 2.0
        f.prism([(x - h, zs + 1.2), (x + h, zs + 1.2), (x, apex)], 0.55, WHITE)
        f.path([(x - h, zs + 1.2), (x, apex), (x + h, zs + 1.2), ], 0.6, WHITE2, 1.0)
        f.path([(x - h + 1.0, zs + 1.6), (x, apex - 1.5), (x + h - 1.0, zs + 1.6)], 0.3, GREEN, 0.75)
        f.ring(x, zs + 1.2 + (apex - zs) * 0.52, dw * 0.1, dw * 0.2, MOSAIC, 0.72)
        f.ring(x, zs + 1.2 + (apex - zs) * 0.52, dw * 0.2, dw * 0.25, WHITE2, 0.9)
        statue(f, x, apex - 0.1, 2.0, 0.7)
        for e in (-h, h):
            p = f.p(x + e, 0, 0.9)
            pinnacle(bm, p.x, p.y, zs, 5.0, 0.45)
    for x0, x1 in ((2.3, side / 2 - 3.9), (side / 2 + 3.9, side - 1.4), (side + 1.4, m - 5.2), (m + 5.2, W - side - 1.4), (W - side + 1.4, W - side / 2 - 3.9), (W - side / 2 + 3.9, W - 2.3)):
        if x1 - x0 > 0.8:
            f.panels(x0, x1, 1.9, 9.0, 1.4, 7.0, 0, 0.1)
            f.panels(x0, x1, 9.6, 21.0, 1.4, 5.6, 1, 0.1)
    # the long band of niches with figures above the doors
    for x0, x1 in ((2.2, side - 1.4), (side + 1.4, W - side - 1.4), (W - side + 1.4, W - 2.2)):
        f.slab(x0, x1, 23.6, 24.2, 0.9, WHITE2)
        f.quad(x0, x1, 24.2, 27.4, PINK, 0.08)
        n = max(3, int((x1 - x0) / 1.55))
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            f.poly(f.arch(x, 24.2, 0.95, 26.2, 4), DARK, 0.14)
            f.path(f.arch(x, 24.2, 1.15, 26.2, 4), 0.2, WHITE2, 0.3)
            f.slab(x - (x1 - x0) / n / 2 - 0.09, x - (x1 - x0) / n / 2 + 0.09, 24.2, 27.4, 0.45, WHITE2)
            statue(f, x, 24.2, 2.3, 0.32)
        f.slab(x0, x1, 27.4, 28.1, 0.9, WHITE2)
    # small paired lights and statue tabernacles up the four pilasters
    for x in (0.9, side, W - side, W - 0.9):
        top = 36.5 if x in (0.9, W - 0.9) else 46.0
        for z in (29.0,) + ((37.0, 42.0) if top > 40 else ()):
            for dx in (-0.48, 0.48):
                f.poly(f.arch(x + dx, z, 0.65, z + 2.2, 4), DARK, 1.26)
                f.path(f.arch(x + dx, z, 0.75, z + 2.2, 4), 0.16, WHITE2, 1.3)
        f.poly(f.arch(x, 11.0, 1.4, 14.2, 5), DARK, 1.27)
        f.path(f.arch(x, 11.0, 1.6, 14.2, 5), 0.22, WHITE2, 1.36)
        f.path([(x - 1.25, 14.9), (x, 17.4), (x + 1.25, 14.9)], 0.3, WHITE2, 1.42)
        statue(f, x, 11.0, 3.2, 1.35)
    for x0, x1 in ((2.2, side - 1.4), (side + 1.4, W - side - 1.4), (W - side + 1.4, W - 2.2)):
        for z in (21.6, 28.5):                  # bands of small inlaid diamonds
            n = int((x1 - x0) / 0.9)
            for i in range(n):
                x = x0 + (x1 - x0) * (i + 0.5) / n
                f.poly([(x, z - 0.05), (x + 0.38, z + 0.5), (x, z + 1.05), (x - 0.38, z + 0.5)], GREEN if i % 2 else PINK, 0.18)
        for i in range(int((x1 - x0) / 1.55) + 1):  # a little gable over every niche
            n = max(3, int((x1 - x0) / 1.55))
            if i >= n:
                break
            x = x0 + (x1 - x0) * (i + 0.5) / n
            f.path([(x - 0.72, 26.6), (x, 28.3), (x + 0.72, 26.6)], 0.2, WHITE2, 0.95)
    f.frame(m - 6.0, m + 6.0, 29.2, 40.8, 0.45, PINK, 0.14)
    for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        f.ring(m + dx * 4.6, 35.0 + dz * 4.6, 0.45, 0.95, MOSAIC, 0.2, 12)
    # the rose windows
    f.oculus(m, 35.0, 4.0, 0.15)
    for x in (side / 2 + 0.2, W - side / 2 - 0.2):
        f.oculus(x, 30.7, 1.75, 0.15)
    for x0, x1 in ((2.3, side / 2 - 2.6), (side / 2 + 3.0, side - 1.4), (W - side + 1.4, W - side / 2 - 3.0), (W - side / 2 + 2.6, W - 2.3)):
        f.panels(x0, x1, 28.5, 32.8, 1.3, 4.0, 0, 0.1)
    for x0, x1 in ((side + 1.4, m - 6.0), (m + 6.0, W - side - 1.4)):
        f.panels(x0, x1, 29.0, 40.4, 1.5, 5.6, 1, 0.1)
    # the gallery of heads under the gable, the gable itself with its round medallion
    f.slab(side + 1.2, W - side - 1.2, 41.0, 41.6, 0.9, WHITE2)
    for i in range(12):
        x = side + 1.4 + (W - 2 * side - 2.8) * (i + 0.5) / 12
        f.poly(f.arch(x, 41.6, 1.1, 42.4, 4, 0), DARK, 0.1)
        f.path(f.arch(x, 41.6, 1.3, 42.4, 4, 0), 0.2, WHITE2, 0.25)
    f.slab(side + 1.2, W - side - 1.2, 43.1, 43.7, 0.9, WHITE2)
    f.path([(side + 0.8, 43.5), (m, 50.3), (W - side - 0.8, 43.5)], 0.8, WHITE2, 0.8)
    f.path([(side + 2.6, 43.9), (m, 48.9), (W - side - 2.6, 43.9)], 0.35, GREEN, 0.2)
    f.ring(m, 46.0, 1.1, 1.7, WHITE2, 0.5); f.ring(m, 46.0, 0.0001, 1.1, MOSAIC, 0.4)
    for a, z, b, y in ((0, 33.0, side, 36.4), (W - side, 36.4, W, 33.0)):
        f.line(a, z + 0.2, b, y + 0.2, 0.9, WHITE2, 0.8)
    p = f.p(m, 50.1, -0.4)
    pf.beam(bm, p, p + V((0, 0, 3.2)), 0.25, mat=GOLD)
    pf.beam(bm, p + V((0, -0.8, 2.3)), p + V((0, 0.8, 2.3)), 0.22, mat=GOLD)


# ------------------------------------------------------------------ Giotto's bell tower
def campanile(bm):
    """14.45 m square with eight-sided corner buttresses, 84.7 m to the top of the terrace rail."""
    cx, cy = CAMP
    h = 14.45 / 2 - 0.9           # wall plane; the buttresses carry the full width
    sq = [(cx - h, cy - h), (cx + h, cy - h), (cx + h, cy + h), (cx - h, cy + h)]
    stages = [(0.0, 11.6), (11.6, 23.4), (23.4, 34.2), (34.2, 47.8), (47.8, 61.4), (61.4, 81.2)]
    for i, f in enumerate(walls(bm, sq, 0, 81.2)):
        w = f.w
        x0, x1 = 1.7, w - 1.7
        # 1: the base, a row of six-sided reliefs on a panelled wall
        f.slab(0, w, 0, 1.3, 0.35, STONE)
        f.panels(x0, x1, 1.6, 5.4, 1.9, 3.8, 0)
        f.quad(x0, x1, 6.0, 10.0, PINK, 0.06)
        for k in range(7):
            x = x0 + (x1 - x0) * (k + 0.5) / 7
            r = (x1 - x0) / 7 * 0.47
            hexa = [(x + r * math.cos(math.radians(90 + 60 * j)), 8.0 + r * 1.9 * math.sin(math.radians(90 + 60 * j))) for j in range(6)]
            f.poly(hexa, WHITE, 0.1); f.path(hexa + hexa[:1], 0.2, GREEN, 0.14)
        # 2: lozenges
        f.panels(x0, x1, 12.4, 15.4, 1.5, 3.0, 1)
        for k in range(7):
            x = x0 + (x1 - x0) * (k + 0.5) / 7
            r = (x1 - x0) / 7 * 0.45
            loz = [(x, 16.2), (x + r, 18.6), (x, 21.0), (x - r, 18.6)]
            f.poly(loz, DARK if k % 2 else PINK, 0.08); f.path(loz + loz[:1], 0.24, WHITE2, 0.16)
        f.frame(x0, x1, 15.8, 21.6, 0.3, GREEN)
        # 3: four niches with figures in the middle, panels beside them
        f.quad(x0, x1, 24.4, 33.0, PINK, 0.05)
        step = (x1 - x0) / 4
        for k in range(4):
            x = x0 + step * (k + 0.5)
            f.quad(x - step * 0.42, x + step * 0.42, 24.8, 32.6, WHITE, 0.07)
            f.poly(f.arch(x, 25.4, 1.5, 29.4), DARK, 0.1)
            f.path(f.arch(x, 25.4, 1.85, 29.4), 0.3, WHITE2, 0.3)
            f.path([(x - 1.25, 30.0), (x, 32.4), (x + 1.25, 30.0)], 0.24, GREEN, 0.22)
            statue(f, x, 25.4, 3.0, 0.3)
        # 4 and 5: two floors, each with a pair of two-light windows under gables
        for z0, z1 in ((34.2, 47.8), (47.8, 61.4)):
            for x in (w / 2 - 2.35, w / 2 + 2.35):
                f.window(x, z0 + 3.0, 2.3, 7.4)
            f.panels(x0, x1, z0 + 0.7, z0 + 1.9, 1.5, 1.2, 0)
            for a0, a1 in ((x0, w / 2 - 4.7), (w / 2 + 4.7, x1)):
                if a1 - a0 > 0.5:
                    f.panels(a0, a1, z0 + 2.4, z1 - 1.5, 1.0, 5.0, 1)
        # 6: the bell chamber, one very wide three-light window each side
        f.panels(x0, x1, 62.2, 64.4, 1.5, 2.2, 0)
        f.window(w / 2, 65.4, 6.4, 13.0, lights=3, gable=False)
        f.path([(w / 2 - 4.3, 74.8), (w / 2, 80.0), (w / 2 + 4.3, 74.8)], 0.45, WHITE2, 0.4)
        f.path([(w / 2 - 3.6, 75.0), (w / 2, 79.2), (w / 2 + 3.6, 75.0)], 0.24, GREEN, 0.3)
        f.ring(w / 2, 77.2, 0.45, 0.85, PINK, 0.3)
        for a0, a1 in ((x0, w / 2 - 4.5), (w / 2 + 4.5, x1)):
            f.panels(a0, a1, 65.0, 79.8, 0.9, 7.2, 1)
        for z0, z1 in stages[:-1]:
            f.cornice(z1 - 0.55, 1.1, 0.8)
    for sx in (-1, 1):                          # the corner buttresses, banded white, green and pink
        for sy in (-1, 1):
            c = V((cx + sx * h, cy + sy * h, 0))
            oct_ = octagon(c.x, c.y, 1.45)
            for f in walls(bm, oct_, 0, 81.2):
                for z0, z1 in stages:
                    L = z1 - z0
                    n = 2 if L > 12 else 1
                    for k in range(n):
                        a, b = z0 + 0.7 + k * (L - 1.4) / n, z0 + 0.7 + (k + 1) * (L - 1.4) / n - 0.4
                        f.frame(0.12, f.w - 0.12, a, b, 0.17, GREEN, 0.05)
                        f.quad(f.w * 0.38, f.w * 0.62, a + 0.6, b - 0.6, PINK, 0.06)
                    f.slab(0, f.w, z1 - 0.55, z1 + 0.5, 0.35, WHITE2)
    # the overhanging terrace on brackets, and its rail
    for i, f in enumerate(walls(bm, [(cx - 7.3, cy - 7.3), (cx + 7.3, cy - 7.3), (cx + 7.3, cy + 7.3), (cx - 7.3, cy + 7.3)], 81.2, 82.6)):
        f.quad(0, f.w, 81.5, 81.9, GREEN, 0.05)
    o = 8.45
    rect_o = [(cx - o, cy - o), (cx + o, cy - o), (cx + o, cy + o), (cx - o, cy + o)]
    for f in walls(bm, rect_o, 82.6, 83.4, mat=WHITE2):
        for k in range(13):
            x = 0.6 + (f.w - 1.2) * k / 12
            loft(bm, [[f.p(x + s, z, d) for z, d in ((80.6, -1.4), (82.6, -0.05), (82.6, -1.4))] for s in (-0.22, 0.22)], WHITE2)
        for k in range(28):
            x = f.w * (k + 0.5) / 28
            f.slab(x - 0.13, x + 0.13, 83.4, 84.4, -0.15, WHITE2, -0.4)
        f.slab(0, f.w, 84.4, 84.7, 0.05, WHITE2, -0.5)
    flat(bm, rect_o, 83.4, WHITE)
    flat(bm, rect_o[::-1], 82.6, STONE)
    lathe(bm, [(9.2, 83.4), (0.1, 84.7)], cx, cy, 4, TILE, False, 45, 405)


# ------------------------------------------------------------------ the Baptistery
def baptistery(bm, turn):
    cx, cy = BAPT
    ap = BR
    for i, f in enumerate(walls(bm, octagon(cx, cy, ap, 0), 0, 30.4)):
        w = f.w
        f.slab(0, w, 0, 0.9, 0.45, STONE)
        for x0 in (0.0, w - 1.45):              # the striped corner piers
            f.slab(x0, x0 + 1.45, 0.9, 21.9, 0.55, WHITE2)
            z = 1.3
            while z < 21.4:
                f.quad(x0, x0 + 1.45, z, z + 0.62, GREEN, 0.58)
                z += 1.25
        bw = (w - 2.9) / 3
        for k in range(3):                      # lower tier: three bays of large framed slabs between pilasters
            a = 1.45 + k * bw
            if k:
                f.slab(a - 0.25, a + 0.25, 0.9, 11.4, 0.4, GREEN)
            f.panels(a + 0.25, a + bw - 0.25, 1.3, 7.2, bw / 2 - 0.3, 5.9, 0, 0.09)
            f.panels(a + 0.25, a + bw - 0.25, 7.5, 11.0, bw / 2 - 0.3, 3.5, 0, 0.09)
        f.cornice(11.4, 0.8, 0.7, dent=False)
        for k in range(3):                      # middle tier: three round arches on half columns, a window with a little pediment in each
            a = 1.45 + k * bw
            x = a + bw / 2
            f.path(f.arch(x, 12.4, bw - 0.4, 18.9, sharp=0), 0.42, GREEN, 0.22)
            f.path(f.arch(x, 12.4, bw - 1.2, 18.9, sharp=0), 0.24, GREEN, 0.3)
            for e in (a + 0.1, a + bw - 0.1):
                prism(bm, f.p(e, 12.2, 0.3), f.p(e, 18.9, 0.3), 0.3, n=8, mat=GREEN)
            f.quad(x - 0.55, x + 0.55, 15.4, 18.2, GLASS, 0.09)
            f.frame(x - 0.85, x + 0.85, 15.1, 18.5, 0.26, GREEN, 0.2)
            pts = [(x - 1.1, 18.6), (x, 19.7), (x + 1.1, 18.6)]
            f.path(pts + pts[:1], 0.24, GREEN, 0.25)
            for j in (-1, 1):                   # the little blind arches under the window
                f.path(f.arch(x + j * bw * 0.17, 12.4, bw * 0.27, 13.9, 4, 0), 0.22, GREEN, 0.16)
        f.cornice(21.9, 0.9, 0.8)
        f.slab(0, 1.0, 23.0, 29.6, 0.3, WHITE2); f.slab(w - 1.0, w, 23.0, 29.6, 0.3, WHITE2)
        aw = (w - 2.6) / 3                      # the attic: three framed slabs, each split by thin strips
        for k in range(3):
            a = 1.3 + k * aw
            f.frame(a + 0.3, a + aw - 0.3, 23.8, 28.6, 0.36, GREEN, 0.1)
            for j in (1, 2):
                x = a + 0.3 + (aw - 0.6) * j / 3
                f.quad(x - 0.12, x + 0.12, 24.2, 28.2, GREEN, 0.09)
        n = int(w / 0.8)
        for k in range(n):                      # the row of small green diamonds under the roof
            x = w * (k + 0.5) / n
            f.poly([(x, 29.3), (x + 0.32, 29.75), (x, 30.2), (x - 0.32, 29.75)], GREEN, 0.08)
        f.slab(0, w, 30.4, 31.2, 0.75, WHITE2)
        # the three bronze doors: east (the gilded Gates of Paradise), north and south
        turn_i = (i * 45) % 360
        if turn_i in (0, 90, 270):
            x = w / 2
            f.quad(x - 2.1, x + 2.1, 0.0, 7.4, GOLD if turn_i == 0 else BRONZE, 0.5)
            f.line(x, 0, x, 7.4, 0.15, DARK, 0.55)
            for k in range(1, 5):
                f.line(x - 2.1, 7.4 * k / 5, x + 2.1, 7.4 * k / 5, 0.16, DARK if turn_i == 0 else GOLD, 0.54)
            f.frame(x - 2.7, x + 2.7, -0.2, 8.0, 0.55, WHITE2, 0.62)
            f.slab(x - 3.0, x + 3.0, 8.0, 8.7, 0.9, WHITE2)
            for dx in (-1.4, 0.0, 1.4):
                statue(f, x + dx, 8.7, 1.9, 0.55)
    # the scarsella, the small square apse on the west
    x0, x1 = cx - ap - 5.4, cx - ap + 0.2
    for f in walls(bm, [(x0, cy - 4.6), (x1, cy - 4.6), (x1, cy + 4.6), (x0, cy + 4.6)], 0, 17.0):
        f.panels(0.4, f.w - 0.4, 1.4, 10.4, 1.8, 4.4, 1)
        f.panels(0.4, f.w - 0.4, 11.6, 15.8, 1.8, 4.2, 0)
        f.cornice(16.4, 0.8, 0.7, dent=False)
        for x0_ in (0.0, f.w - 1.0):
            z = 1.3
            f.slab(x0_, x0_ + 1.0, 0.9, 16.4, 0.4, WHITE2)
            while z < 16.0:
                f.quad(x0_, x0_ + 1.0, z, z + 0.6, GREEN, 0.43)
                z += 1.25
    tiled(bm, (x0 - 0.5, cy + 5.0, 17.3), (x0 - 0.5, cy - 5.0, 17.3), (x1, cy + 2.0, 20.4), (x1, cy - 2.0, 20.4), 6, 3, (WHITE, WHITE2))
    for q in ([(x0 - 0.5, cy - 5.0, 17.3), (x1, cy - 5.0, 17.3), (x1, cy - 2.0, 20.4)], [(x1, cy + 5.0, 17.3), (x0 - 0.5, cy + 5.0, 17.3), (x1, cy + 2.0, 20.4)]):
        roofq(bm, [V(p) for p in q], WHITE2)
    # the low white roof of eight slopes with its ribs, and the lantern
    base, top = octagon(cx, cy, ap + 0.5), octagon(cx, cy, 2.4)
    for i in range(8):
        j = (i + 1) % 8
        tiled(bm, (*base[i], 31.2), (*base[j], 31.2), (*top[i], 37.2), (*top[j], 37.2), 10, 8, (WHITE, WHITE, WHITE, LEAD, WHITE2))
        pf.beam(bm, V((*base[i], 31.35)), V((*top[i], 37.35)), 0.55, mat=WHITE2)
    flat(bm, top, 37.2, WHITE2)
    for x, y in octagon(cx, cy, 2.0):
        prism(bm, (x, y, 37.1), (x, y, 40.4), 0.28, n=8, mat=WHITE2)
    for f in walls(bm, octagon(cx, cy, 1.25), 37.1, 40.4, mat=DARK):
        pass
    lathe(bm, [(1.9, 40.3), (2.4, 40.6), (2.4, 41.0), (0.25, 43.0), (0.2, 43.3)], cx, cy, 8, WHITE2, False, -22.5, 337.5)
    lathe(bm, [(0.05, 43.2), (0.45, 43.6), (0.05, 44.0)], cx, cy, 10, GOLD)
    pf.beam(bm, V((cx, cy, 43.9)), V((cx, cy, 45.0)), 0.16, mat=GOLD)


# ------------------------------------------------------------------ the neighbours on the skyline (world metres, not the cathedral's frame)
PV_OUTLINE = [(24, -454), (26, -444), (34, -405), (10, -400), (6, -399), (5, -403), (2, -420), (-1, -431), (-1, -434), (-3, -443), (22, -453)]
BADIA, MEDICI = (124.0, -282.0), (-197.0, 216.0)
STONES, TILES_N, DARKN, TRIM, GREENN, GOLDN = range(6)


def crenels(bm, f, z, step=2.2):
    n = max(2, int(f.w / step))
    for k in range(n):
        x = f.w * (k + 0.5) / n
        f.slab(x - f.w / n * 0.3, x + f.w / n * 0.3, z, z + 1.5, 0.05, STONES, -0.5)


def corbels(bm, pts, z, out):
    """An overhanging wall walk on little arches: the sign of Florence's town hall."""
    for f in walls(bm, pts, z, z + 4.5, mat=STONES):
        n = max(3, int(f.w / 2.0))
        for k in range(n):
            x = f.w * (k + 0.5) / n
            f.poly(f.arch(x, z + 0.4, 1.0, z + 1.2, 3, 0), DARKN, 0.06)
            f.quad(x - 0.4, x + 0.4, z + 2.3, z + 3.8, DARKN, 0.06)
            loft(bm, [[f.p(x + f.w / n / 2 + s, zz, d) for zz, d in ((z - 1.8, -out), (z, 0.0), (z, -out))] for s in (-0.22, 0.22)], STONES)
        crenels(bm, f, z + 4.5)
    flat(bm, pts, z + 4.4, DARKN)
    flat(bm, pts[::-1], z, DARKN)


def square(cx, cy, h, turn=0.0):
    a = math.radians(turn)
    return [(cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)) for x, y in ((-h, -h), (h, -h), (h, h), (-h, h))]


def skyline():
    glow = (1.0, 0.72, 0.42)
    M = [mat("nb_stone", (0.30, 0.205, 0.115), 0.9, 0.0, glow, 0.2), mat("nb_tile", (0.24, 0.07, 0.032), 0.9), mat("nb_dark", (0.03, 0.025, 0.022), 0.7, 0.0, glow, 0.4),
         mat("nb_trim", (0.66, 0.62, 0.52), 0.8, 0.0, glow, 0.1), mat("nb_copper", (0.16, 0.34, 0.27), 0.7), mat("nb_gold", (0.8, 0.55, 0.15), 0.35, 0.7)]
    b = bmesh.new()
    pts = PV_OUTLINE                                          # Palazzo Vecchio: the stone block, its wall walk, Arnolfo's tower (94 m)
    for f in walls(b, pts, 0, 34.0, mat=STONES):
        if f.w > 8:
            n = int(f.w / 5.0)
            for k in range(n):
                x = f.w * (k + 0.5) / n
                for z in (12.0, 22.0):
                    f.poly(f.arch(x, z, 2.2, z + 3.2, 4, 0), DARKN, 0.08)
                    f.path(f.arch(x, z, 2.5, z + 3.2, 4, 0), 0.3, TRIM, 0.12)
    mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    wide = [(mx + (x - mx) * 1.08, my + (y - my) * 1.05) for x, y in pts]
    corbels(b, wide, 35.5, 1.6)
    walls(b, pts, 34.0, 35.6, mat=STONES)
    for f in walls(b, square(3.5, -426, 3.8, 10), 34.0, 60.0, mat=STONES):
        for z in (45.0, 53.0):
            f.quad(f.w / 2 - 0.4, f.w / 2 + 0.4, z, z + 1.8, DARKN, 0.05)
        f.ring(f.w / 2, 49.5, 0.01, 1.7, TRIM, 0.08)
        f.ring(f.w / 2, 49.5, 1.7, 2.1, GOLDN, 0.1)
    corbels(b, square(3.5, -426, 5.6, 10), 61.5, 1.8)
    for x, y in square(3.5, -426, 3.0, 10):
        prism(b, (x, y, 66.0), (x, y, 77.0), 1.0, n=12, mat=STONES)
    walls(b, square(3.5, -426, 1.2, 10), 66.0, 77.0, mat=DARKN)
    corbels(b, square(3.5, -426, 4.5, 10), 77.5, 1.4)
    lathe(b, [(4.2, 82.0), (0.15, 89.0)], 3.5, -426, 4, STONES, False, 55, 415)
    pf.beam(b, V((3.5, -426, 88.5)), V((3.5, -426, 94.0)), 0.25, mat=GOLDN)
    x, y = BADIA                                              # the Badia Fiorentina: a six-sided bell tower with a sharp spire (about 70 m)
    hexa = [(x + 3.7 * math.cos(math.radians(60 * i)), y + 3.7 * math.sin(math.radians(60 * i))) for i in range(6)]
    for f in walls(b, hexa, 0, 51.0, mat=STONES):
        for z in (28.0, 36.0, 44.0):
            f.poly(f.arch(f.w / 2, z, 1.6, z + 3.0), DARKN, 0.06)
        for z in (26.5, 34.5, 42.5, 50.2):
            f.slab(0, f.w, z, z + 0.6, 0.3, TRIM)
        f.poly([(0.2, 51.0), (f.w - 0.2, 51.0), (f.w / 2, 55.0)], STONES, 0.1)
    lathe(b, [(3.6, 51.0), (0.1, 70.0)], x, y, 6, STONES, False)
    x, y = MEDICI                                             # the Chapel of the Princes at San Lorenzo: a big tiled octagon dome (about 59 m)
    for f in walls(b, octagon(x, y, 14.0), 0, 34.0, mat=STONES):
        f.slab(0, f.w, 33.0, 34.2, 0.8, TRIM)
        f.poly(f.arch(f.w / 2, 22.0, 3.6, 28.0, 5, 0), DARKN, 0.08)
        f.path(f.arch(f.w / 2, 22.0, 4.2, 28.0, 5, 0), 0.5, TRIM, 0.15)
    K = 8
    for k in range(K):
        a0, a1 = math.radians(86 * k / K), math.radians(86 * (k + 1) / K)
        lo, hi = octagon(x, y, 13.4 * math.cos(a0)), octagon(x, y, max(2.6, 13.4 * math.cos(a1)))
        for i in range(8):
            j = (i + 1) % 8
            roofq(b, [(*lo[i], 34 + 18 * math.sin(a0)), (*lo[j], 34 + 18 * math.sin(a0)), (*hi[j], 34 + 18 * math.sin(a1)), (*hi[i], 34 + 18 * math.sin(a1))], TILES_N)
    for i, (px, py) in enumerate(octagon(x, y, 13.45)):
        pf.beam(b, V((px, py, 34.2)), V((x + (px - x) * 0.72, y + (py - y) * 0.72, 46.6)), 0.6, mat=TRIM)
    lathe(b, [(3.0, 51.5), (3.0, 55.5), (3.5, 56.0), (0.2, 58.4)], x, y, 8, TRIM, False, 22.5, 382.5)
    pf.beam(b, V((x, y, 58.0)), V((x, y, 60.0)), 0.25, mat=GOLDN)
    done("nb_skyline", b, M)


# ------------------------------------------------------------------ put it all together
def to_world(x, y):
    a = math.radians(TH)
    return (C0.x + x * math.cos(a) - y * math.sin(a), C0.y + x * math.sin(a) + y * math.cos(a))


MEASURES = {}
EXTENT = {}


def finish(name, bm, mats):
    EXTENT[name] = [(min(v.co[i] for v in bm.verts), max(v.co[i] for v in bm.verts)) for i in range(3)]      # in the cathedral's own axes
    return done(name, bm, mats, -TH, (C0.x, C0.y))


def _discs():
    out = [(*to_world(0, 0), 48.0)]
    for u in range(int(UF) + 8, -30, 14):
        out.append((*to_world(u, 0), 25.0))
    out.append((*to_world(*CAMP), 13.0))
    out.append((*to_world(*BAPT), 22.0))
    out += [(11.0, -426.0, 9.0), (3.0, -426.0, 6.0), (35.0, -453.0, 5.0), (BADIA[0], BADIA[1], 4.0), (MEDICI[0], MEDICI[1], 15.0)]
    return out


KEEP_OUT = _discs()


def tile_roofs():
    """Almost every roof in old Florence is low and tiled. The engine draws larger footprints flat with roof plant, so
    for this project a flat-topped building gets a tiled slope on its own outline, and a chimney or two."""
    import pf_city as city
    flat_poly, cols = city.Blocks.poly, [(0.27, 0.085, 0.040), (0.21, 0.072, 0.038), (0.31, 0.12, 0.055), (0.18, 0.08, 0.048), (0.29, 0.14, 0.075), (0.15, 0.07, 0.045)]
    r = random.Random(11)

    def inset(pts, d):
        out, n = [], len(pts)
        for i in range(n):
            a, b, c = V((*pts[i - 1], 0)), V((*pts[i], 0)), V((*pts[(i + 1) % n], 0))
            u, v = (b - a).normalized(), (c - b).normalized()
            p, q = V((-u.y, u.x, 0)), V((-v.y, v.x, 0))
            k = 1 + p.dot(q)
            m = (p + q) / k if k > 0.35 else (p + q).normalized() * 1.6
            out.append((b.x + m.x * d, b.y + m.y * d))
        for i in range(n):                        # an edge that turned round means the inset is too deep for this outline
            e0 = V((pts[(i + 1) % n][0] - pts[i][0], pts[(i + 1) % n][1] - pts[i][1]))
            e1 = V((out[(i + 1) % n][0] - out[i][0], out[(i + 1) % n][1] - out[i][1]))
            if e0.length > 0.5 and e0.dot(e1) <= 0 or not city.inside(pts, *out[i]):
                return None
        return out

    def poly(B, pts, h, wall, roofc, glass=0.0, rnd=0.5, z0=0.0):
        flat_poly(B, pts, h, wall, roofc, glass, rnd, z0=z0)
        if z0 > 0.5 or B.rider or h > 40 or not 3 < len(pts) <= 40:
            return
        q = [pts[0]]
        for p in pts[1:]:
            if math.dist(p, q[-1]) > 1.2:
                q.append(p)
        if len(q) < 3:
            return
        for d in (4.0, 2.6, 1.5, 0.8):
            inner = inset(q, d)
            if inner:
                break
        else:
            return
        c = tuple(x * r.uniform(0.9, 1.1) for x in r.choice(cols))
        top, n = h + min(2.0, d * 0.42), len(q)
        for i in range(n):
            j = (i + 1) % n
            k = 1.0 + 0.09 * ((i % 3) - 1)
            B.shell([(*q[i], h + 0.05), (*q[j], h + 0.05), (*inner[j], top), (*inner[i], top)], tuple(x * k for x in c), rnd)
        for t in city.tessellate_polygon([[city.Vector((x, y, 0)) for x, y in inner]]):
            a, b, e = (inner[i] for i in t)
            if (b[0] - a[0]) * (e[1] - a[1]) - (b[1] - a[1]) * (e[0] - a[0]) < 0:
                a, e = e, a
            B.shell([(*a, top), (*b, top), (*e, top)], c, rnd)
        cx, cy = sum(p[0] for p in inner) / len(inner), sum(p[1] for p in inner) / len(inner)
        for _ in range(r.randint(0, 2)):
            x, y = cx + r.uniform(-2.5, 2.5), cy + r.uniform(-2.5, 2.5)
            if city.inside(inner, x, y) and cx * cx + cy * cy < 550 ** 2:
                B.box(x, y, 0.9, 0.7, r.uniform(0.9, 1.5), r.uniform(0, 3.1), wall, c, 0.0, 0.01, z0=top)
    city.Blocks.poly = poly
    city.parapet = lambda *a, **k: 0
    city.roof_gear = lambda *a, **k: None
    city.roof_clutter = lambda *a, **k: None


tile_roofs()


def crowds():
    """Florence's square is full all day: walkers round the three buildings and groups looking up at them."""
    def path(pts, n, w):
        pf.walk([(*to_world(u, v), 0.12) for u, v in pts], people=n, width=w)
    path([(-118, -20), (-118, 24)], 55, 7.0)
    path([(-132, 22), (-150, 24), (-172, 14), (-176, -4), (-170, -22), (-150, -27), (-128, -22)], 110, 5.0)
    path([(-88, -28), (-55, -29), (-20, -29), (-8, -31)], 60, 5.0)
    path([(-100, 28), (-60, 28), (-20, 29), (-2, 36)], 90, 5.0)
    path([(-6, -44), (12, -50), (38, -40), (48, -12), (48, 10), (38, 38), (12, 49), (-6, 40)], 110, 4.0)
    path([(-135, -12), (-133, 14)], 30, 3.0)              # the queue and watchers at the Gates of Paradise
    path([(-113, 5), (-113, 30), (-100, 27), (-70, 25)], 70, 1.4)      # the queue to go in
    r = random.Random(5)
    for u, v, du, dv, n in ((-122, -6, 5, 12, 25), (-83, -42, 8, 3, 12), (-130, 2, 2, 8, 20)):
        for _ in range(n):
            pf.stand(*to_world(u + r.uniform(-du, du), v + r.uniform(-dv, dv)), z=0.12, facing=r.uniform(0, 360))


def build(mp):
    M = materials()
    crowds()
    b = bmesh.new(); dome(b); lantern(b); finish("fc_dome", b, M)
    b = bmesh.new(); drum(b)
    for a in (-90, 0, 90):
        tribune(b, a)
    for a in (-135, -45, 45, 135):
        corner_block(b, a)
    finish("fc_apses", b, M)
    b = bmesh.new(); nave(b); finish("fc_nave", b, M)
    b = bmesh.new(); facade(b); finish("fc_facade", b, M)
    b = bmesh.new(); campanile(b); finish("fc_campanile", b, M)
    b = bmesh.new(); baptistery(b, 0); finish("fc_baptistery", b, M)
    parts = [EXTENT[n] for n in ("fc_dome", "fc_apses", "fc_nave", "fc_facade")]
    MEASURES["length"] = round(max(e[0][1] for e in parts) - min(e[0][0] for e in parts), 1)
    MEASURES["crossing"] = round(max(e[1][1] for e in parts) - min(e[1][0] for e in parts), 1)
    b = bmesh.new()
    pf.beam(b, V((*CAMP, 84.4)), V((*CAMP, 95.0)), 0.22, mat=LEAD)       # the iron pole on the bell tower
    finish("fc_pole", b, M)
    skyline()
    return {"height": 114.5}
