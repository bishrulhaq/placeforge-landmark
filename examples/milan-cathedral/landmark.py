"""Milan Cathedral (Duomo di Milano), after refs/cc_01 and cc_29 (front), cc_35 (south-west), cc_07, cc_17 and cc_20 (roof, main spire).
Madonnina top 108.5 m, 135 spires. Local +u (x) points east along the nave to the apse, +v (y) north."""
import bmesh, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

AT, BEAR = (0.0, 5.8), 0.4      # the axis of the mapped outline, which runs 0.4 degrees off true east
KEEP_OUT = []
H = 108.5
MAR, PINK, GREY, TRIM, ROOF, GLASS, DOOR, SHADE, GOLD, LEAD, DEEP = range(11)
SPIRES = []                     # every spire made, for the count


def world(u, v, z=0.0):
    a = -math.radians(BEAR)
    return (AT[0] + u * math.cos(a) - v * math.sin(a), AT[1] + u * math.sin(a) + v * math.cos(a), z)


def quad(bm, pts, m):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index = m


def tone(i):
    return (MAR, MAR, PINK, MAR, GREY, TRIM)[i % 6]


# ---------------------------------------------------------------- openings
def outline(w, h, kind, k=6):
    """(a, z) points from the right foot over the head to the left foot."""
    hw = w / 2.0
    if kind == "round":
        sp = h - hw
        head = [(hw * math.cos(math.pi * i / (2 * k)), sp + hw * math.sin(math.pi * i / (2 * k))) for i in range(2 * k + 1)]
    else:                          # pointed: two arcs of radius w * 0.8
        R = w * 0.8
        c = hw - R
        top = math.asin(min(1.0, math.sqrt(max(0.0, R * R - c * c)) / R))
        sp = h - R * math.sin(top)
        right = [(c + R * math.cos(top * i / k), sp + R * math.sin(top * i / k)) for i in range(k + 1)]
        head = right + [(-a, z) for a, z in right[::-1][1:]]
    return [(hw, 0.0)] + head + [(-hw, 0.0)]


def window(bm, o, n, w, h, kind="pointed", fw=0.5, d=0.55, lights=3, glass=GLASS, frame=TRIM):
    """A window with a real reveal: a proud stone surround `d` deep, the glass back at the wall, stone tracery just before it."""
    n = V((n[0], n[1], 0)).normalized()
    t, o = V((-n.y, n.x, 0)), V(o)
    P = lambda a, z, q: o + t * a + V((0, 0, z)) + n * q
    A = outline(w, h, kind)
    B = outline(w + 2 * fw, h + fw, kind)
    for i in range(len(A) - 1):
        (a0, z0), (a1, z1), (b0, y0), (b1, y1) = A[i], A[i + 1], B[i], B[i + 1]
        quad(bm, [P(b0, y0, d), P(b1, y1, d), P(a1, z1, d), P(a0, z0, d)], frame)
        quad(bm, [P(a0, z0, d), P(a1, z1, d), P(a1, z1, 0.06), P(a0, z0, 0.06)], SHADE)
        quad(bm, [P(b1, y1, d), P(b0, y0, d), P(b0, y0, 0.0), P(b1, y1, 0.0)], frame)
    quad(bm, [P(a, z, 0.08) for a, z in A], glass)
    pf.beam(bm, P(-w / 2 - fw, 0, d * 0.7), P(w / 2 + fw, 0, d * 0.7), 0.35, mat=frame)      # the sill
    rise = w * 0.62 if kind == "pointed" else w / 2
    sp = h - rise
    if lights:
        for i in range(1, lights):
            a = -w / 2 + w * i / lights
            pf.beam(bm, P(a, 0, 0.18), P(a, sp + rise * 0.35, 0.18), min(0.22, w * 0.05), mat=frame)
        pf.beam(bm, P(-w / 2, sp, 0.18), P(w / 2, sp, 0.18), 0.18, mat=frame)
        if h > 9:
            for z in (sp * 0.34, sp * 0.67):
                pf.beam(bm, P(-w / 2, z, 0.18), P(w / 2, z, 0.18), 0.16, mat=frame)
        if w > 2.6 and kind == "pointed":                                                   # the round tracery in the head
            r, cz = w * 0.22, sp + rise * 0.38
            ring = [P(r * math.cos(math.pi * i / 5), cz + r * math.sin(math.pi * i / 5), 0.2) for i in range(10)]
            for i in range(10):
                pf.beam(bm, ring[i], ring[(i + 1) % 10], 0.18, mat=frame)
            for i in range(0, 10, 2):
                pf.beam(bm, P(0, cz, 0.2), ring[i], 0.12, mat=frame)


def pediment(bm, o, n, w, z, rise, m=TRIM, curved=False):
    n = V((n[0], n[1], 0)).normalized()
    t, o = V((-n.y, n.x, 0)), V((o[0], o[1], 0))
    P = lambda a, zz, q: o + t * a + V((0, 0, zz)) + n * q
    pf.beam(bm, P(-w / 2, z, 0.35), P(w / 2, z, 0.35), 0.8, 0.45, mat=m)
    if curved:
        pts = [P(w / 2 * math.cos(math.pi * i / 8), z + rise * math.sin(math.pi * i / 8), 0.35) for i in range(9)]
    else:
        pts = [P(w / 2, z, 0.35), P(0, z + rise, 0.35), P(-w / 2, z, 0.35)]
    for a, b in zip(pts, pts[1:]):
        pf.beam(bm, a, b, 0.55, 0.4, mat=m)
    quad(bm, [P(a, zz, 0.1) for a, zz in ([(w * 0.4, z + 0.3), (0, z + rise * 0.8), (-w * 0.4, z + 0.3)])], GREY)


# ---------------------------------------------------------------- stone ornaments
def statue(bm, x, y, z, h=2.0, m=TRIM):
    """A slim upright figure at true size: a tapered robe, shoulders, a head."""
    prism(bm, (x, y, z), (x, y, z + h * 0.72), h * 0.17, h * 0.11, 5, m, False, True)
    prism(bm, (x, y, z + h * 0.72), (x, y, z + h * 0.80), h * 0.12, h * 0.06, 5, m, False)
    prism(bm, (x, y, z + h * 0.80), (x, y, z + h), h * 0.085, h * 0.05, 5, m, False, True)


def pinnacle(bm, x, y, z, h, r, m=MAR):
    prism(bm, (x, y, z), (x, y, z + h * 0.45), r, r, 4, m, False, False, math.pi / 4)
    prism(bm, (x, y, z + h * 0.45), (x, y, z + h * 0.52), r * 1.45, r * 1.2, 4, TRIM, False, True, math.pi / 4)
    prism(bm, (x, y, z + h * 0.52), (x, y, z + h), r, 0.04, 4, m, False, False, math.pi / 4)
    pf.cube(bm, (x, y, z + h * 0.93), (r * 1.1, r * 0.35, r * 0.35), mat=TRIM)
    pf.cube(bm, (x, y, z + h * 0.93), (r * 0.35, r * 1.1, r * 0.35), mat=TRIM)


def spire(bm, x, y, z0, top, r=1.0, count=True):
    """A guglia: a clustered shaft with niches and little figures, two crowns of gablets and pinnacles, a needle, a statue at `top`."""
    if count:
        SPIRES.append((x, y, top))
    s = min(2.3, max(1.6, (top - z0) * 0.13))                  # the statue, true size
    h = top - s - z0
    a, b = z0 + h * 0.36, z0 + h * 0.62
    # the lower stage: a dark core, four corner shafts, so that it reads open
    prism(bm, (x, y, z0), (x, y, a), r * 0.55, r * 0.55, 4, GREY, False, False, math.pi / 4)
    for i in range(4):
        q = pol(r * 0.72, 90 * i + 45)
        prism(bm, (x + q.x, y + q.y, z0), (x + q.x, y + q.y, a), r * 0.17, r * 0.15, 4, MAR, False)
        pinnacle(bm, x + q.x * 1.12, y + q.y * 1.12, a - h * 0.04, h * 0.2, r * 0.17)
        q = pol(r * 0.72, 90 * i)
        statue(bm, x + q.x, y + q.y, z0 + h * 0.13, min(1.5, h * 0.11))
        u, w = pol(1, 90 * i), pol(1, 90 * i + 90)
        c = V((x + u.x * r * 0.7, y + u.y * r * 0.7, 0))
        for zz, k in ((z0 + h * 0.08, 1.0), (a, 1.0)):
            p0, p1, pm = c + V((w.x, w.y, 0)) * r * 0.55 * k, c - V((w.x, w.y, 0)) * r * 0.55 * k, c
            pf.beam(bm, p0 + V((0, 0, zz)), pm + V((0, 0, zz + r * 1.25)), r * 0.16, mat=TRIM)
            pf.beam(bm, p1 + V((0, 0, zz)), pm + V((0, 0, zz + r * 1.25)), r * 0.16, mat=TRIM)
    prism(bm, (x, y, a), (x, y, a + 0.25), r * 0.98, r * 0.98, 8, TRIM, False, True)
    # the middle stage
    prism(bm, (x, y, a), (x, y, b), r * 0.46, r * 0.40, 8, MAR, False)
    for i in range(4):
        q = pol(r * 0.55, 90 * i)
        prism(bm, (x + q.x, y + q.y, a), (x + q.x, y + q.y, b - h * 0.04), r * 0.1, r * 0.08, 4, TRIM, False)
        pinnacle(bm, x + q.x, y + q.y, b - h * 0.08, h * 0.13, r * 0.11)
    prism(bm, (x, y, b), (x, y, b + 0.2), r * 0.62, r * 0.62, 8, TRIM, False, True)
    # the needle with its crockets
    end = z0 + h
    prism(bm, (x, y, b), (x, y, end), r * 0.40, r * 0.13, 6, MAR, False, True)
    for k in (0.2, 0.4, 0.6, 0.8):
        zz, rr = b + (end - b) * k, r * (0.40 - 0.27 * k) + 0.16
        pf.cube(bm, (x, y, zz), (rr * 2, 0.16, 0.2), mat=TRIM)
        pf.cube(bm, (x, y, zz), (0.16, rr * 2, 0.2), mat=TRIM)
    prism(bm, (x, y, end - 0.15), (x, y, end), r * 0.3, r * 0.3, 6, TRIM, False, True)
    prism(bm, (x, y, end), (x, y, end + 0.15), r * 0.22, r * 0.22, 6, TRIM, False, True)
    statue(bm, x, y, end + 0.1, s - 0.1)


def gablet(bm, p, t, z, w, h, m=MAR, cross=True, mull=True):
    """A slim open gable (wimperg): two slopes, a mullion, a trefoil bar and a finial cross."""
    p, t = V((p[0], p[1], z)), V((t[0], t[1], 0)).normalized()
    top = p + V((0, 0, h))
    for s in (-1, 1):
        pf.beam(bm, p + t * (s * w / 2), top, 0.22, mat=m)
        if h > 2.5:
            pf.beam(bm, p + t * (s * w / 2) + V((0, 0, h * 0.04)), p + V((0, 0, h * 0.52)), 0.14, mat=m)
    if mull:
        pf.beam(bm, p, top, 0.16, mat=m)
    if cross:
        pf.beam(bm, top, top + V((0, 0, 0.9)), 0.14, mat=TRIM)
        pf.beam(bm, top + V((0, 0, 0.55)) - t * 0.3, top + V((0, 0, 0.55)) + t * 0.3, 0.14, mat=TRIM)


def parapet(bm, a, b, z, step=2.4, gh=3.0, posts=True):
    """The marble lace round every roof: a pierced rail with gablets and small pinnacles."""
    a, b = V((a[0], a[1], z)), V((b[0], b[1], z))
    d = b - a
    L = d.length
    if L < 0.5:
        return
    t = d.normalized()
    for zz, th in ((0.12, 0.3), (1.35, 0.25)):
        pf.beam(bm, a + V((0, 0, zz)), b + V((0, 0, zz)), 0.4, th, mat=TRIM)
    n = max(1, int(round(L / step)))
    for i in range(n):
        c = a + t * (L * (i + 0.5) / n)
        if posts:
            for k in (-0.3, 0.0, 0.3):
                q = c + t * (k * L / n)
                pf.beam(bm, q + V((0, 0, 0.2)), q + V((0, 0, 1.3)), 0.16, mat=MAR)
        gablet(bm, c, t, z + 1.4, L / n * 0.8, gh * (1.0 if i % 2 else 0.78), mull=gh > 2.2)
        q = a + t * (L * i / n)
        prism(bm, q + V((0, 0, 1.3)), q + V((0, 0, 1.4 + gh * 0.75)), 0.16, 0.03, 4, MAR, False)


def flyer(bm, p0, p1, w=0.7):
    """A flying buttress from the low pier p0 up to the wall p1: a straight pierced back on a curved arch."""
    p0, p1 = V(p0), V(p1)
    pf.beam(bm, p0, p1, w, 0.45, mat=TRIM)
    d, n = p1 - p0, 8
    arch = []
    for i in range(n + 1):
        k = i / n
        q = p0 + d * k
        arch.append(V((q.x, q.y, p0.z - 3.6 + (d.z + 2.6) * math.sin(k * math.pi / 2))))
    for a, b in zip(arch, arch[1:]):
        pf.beam(bm, a, b, w * 0.8, 0.5, mat=MAR)
    for i in range(1, n):
        top = p0 + d * (i / n)
        if top.z - arch[i].z > 0.5:
            pf.beam(bm, arch[i], top, 0.22, mat=MAR)
        pf.cube(bm, (top.x, top.y, top.z + 0.5), (0.22, 0.22, 0.7), mat=TRIM)


def buttress(bm, cx, cy, nx, ny, w, d, z1, statues=True):
    """A buttress against a wall whose outward normal is (nx, ny); (cx, cy) is on the wall. Setbacks, ribs, corbelled figures."""
    n = V((nx, ny, 0)).normalized()
    t = V((-n.y, n.x, 0))
    c = V((cx, cy, 0))

    def block(w, d, za, zb, m):
        loft(bm, [[c - t * w / 2 + V((0, 0, z)), c + n * d - t * w / 2 + V((0, 0, z)), c + n * d + t * w / 2 + V((0, 0, z)), c + t * w / 2 + V((0, 0, z))] for z in (za, zb)], m)
    block(w + 0.6, d + 0.4, -0.3, 2.6, GREY)
    block(w, d, 2.6, z1 * 0.62, MAR)
    block(w * 0.86, d * 0.86, z1 * 0.62, z1, PINK)
    for z, ww, dd in ((z1 * 0.62, w, d), (z1, w * 0.86, d * 0.86), (z1 * 0.34, w, d)):
        block(ww + 0.35, dd + 0.25, z - 0.18, z + 0.18, TRIM)
    for k in (-0.34, 0.0, 0.34):
        q = c + n * (d + 0.08) + t * (k * w)
        pf.beam(bm, q + V((0, 0, 2.6)), q + V((0, 0, z1 * 0.62)), 0.22, mat=TRIM)
    for s in (-1, 1):
        q = c + n * (d + 0.06) + t * (s * w * 0.25)
        for z in (z1 * 0.72,):
            pf.beam(bm, q + V((0, 0, z)), q + V((0, 0, z1 - 0.6)), 0.18, mat=TRIM)
    if statues:
        for z in (z1 * 0.36, z1 * 0.65):
            q = c + n * ((d if z < z1 * 0.62 else d * 0.86) + 0.45)
            pf.cube(bm, (q.x, q.y, z), (0.9, 0.9, 0.35), mat=TRIM)
            statue(bm, q.x, q.y, z + 0.15, 2.1)
            prism(bm, (q.x, q.y, z + 2.7), (q.x, q.y, z + 4.5), 0.55, 0.05, 4, MAR, False, True)
    gablet(bm, c + n * (d * 0.86 + 0.05), t, z1 - 1.6, w * 0.86, 3.6, TRIM)
    for s in (-1, 1):
        q = c + n * (d * 0.7) + t * (s * w * 0.38)
        pinnacle(bm, q.x, q.y, z1, 4.2, 0.28)


def wall_dress(bm, a, b, n, bays, z_top, win_w, win_z, win_h, lights=3):
    """One stretch of aisle wall from a to b: a tall traceried window per bay with its gable, thin ribs and string courses."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    n = V((n[0], n[1], 0)).normalized()
    t = (b - a).normalized()
    L = (b - a).length
    for k, z in enumerate((2.6, win_z - 1.0, z_top - 3.4, z_top - 0.4)):
        pf.beam(bm, a + n * 0.18 + V((0, 0, z)), b + n * 0.18 + V((0, 0, z)), 0.4, 0.5 if k == 3 else 0.3, mat=TRIM)
    for i in range(bays):
        c = a + t * (L * (i + 0.5) / bays)
        window(bm, c + V((0, 0, win_z)), n, win_w, win_h, lights=lights, d=0.75, fw=0.6)
        gablet(bm, c + n * 0.85, t, win_z + win_h - win_w * 0.45, win_w + 1.4, win_w * 1.15, TRIM, mull=False)
        for s in (-1, 1):
            q = c + t * (s * (win_w / 2 + 1.15)) + n * 0.22
            pf.beam(bm, q + V((0, 0, 2.6)), q + V((0, 0, z_top - 3.4)), 0.3, mat=TRIM)
            statue(bm, q.x + n.x * 0.25, q.y + n.y * 0.25, win_z + win_h * 0.42, 1.7)
        for j in range(5):                                                                 # the blind arches under the roof
            q = c + t * ((j - 2) * L / bays / 5.4) + n * 0.2
            pf.beam(bm, q + V((0, 0, z_top - 3.2)), q + V((0, 0, z_top - 1.4)), 0.18, mat=TRIM)
            gablet(bm, q, t, z_top - 1.5, L / bays / 5.6, 1.1, TRIM, False, False)


def roof(bm, u0, u1, va, za, vb, zb):
    """A marble slab roof rising from (va, za) to (vb, zb), running along u."""
    q = [(va, za - 0.6), (va, za), (vb, zb), (vb, za - 0.6)]
    loft(bm, [[V((u, v, z)) for v, z in q] for u in (u0, u1)], ROOF)
    n = int((u1 - u0) / 2.4)
    for i in range(1, n):
        u = u0 + (u1 - u0) * i / n
        pf.beam(bm, (u, va, za + 0.04), (u, vb, zb + 0.04), 0.14, 0.1, mat=GREY)


def roof_v(bm, v0, v1, ua, za, ub, zb):
    q = [(ua, za - 0.6), (ua, za), (ub, zb), (ub, za - 0.6)]
    loft(bm, [[V((u, v, z)) for u, z in q] for v in (v0, v1)], ROOF)
    n = int(abs(v1 - v0) / 2.4)
    for i in range(1, n):
        v = v0 + (v1 - v0) * i / n
        pf.beam(bm, (ua, v, za + 0.04), (ub, v, zb + 0.04), 0.14, 0.1, mat=GREY)


def blocks(bm, u0, u1, hv, z0, z1, n=9):
    """A stretch of wall in bands of slightly different marble."""
    for i in range(n):
        box(bm, u0, -hv, u1, hv, z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n, tone(i * 5 + int(z1)))


# ---------------------------------------------------------------- the facade
FX = -97.6                                    # the face of the facade wall
# where the tops of the open gables lie, by distance from the middle (cc_01)
SLOPE = [(0, 55.4), (5.3, 50.0), (11.6, 45.0), (17.8, 40.5), (21.1, 36.5), (27.1, 32.0), (34, 29.0)]
PIERS = ((30.25, 6.3, 31.0), (19.45, 3.3, 39.5), (8.45, 6.3, 46.5))      # centre, width, shaft top


def hsh(a, b, c=0):
    return (math.sin(a * 12.9898 + b * 78.233 + c * 37.719) * 43758.5453) % 1.0


def marble(a, b, c=0):
    """One block's marble: mostly cream and white, some pink, a few grey."""
    r = hsh(a, b, c)
    return MAR if r < 0.44 else TRIM if r < 0.70 else PINK if r < 0.89 else GREY


def blockwork(bm, u0, u1, v0, v1, z0, z1, bh=1.15, bw=1.9, seed=0, deep=False):
    """A wall laid block by block, each block its own tone, joints staggered."""
    rows = max(1, int(round((z1 - z0) / bh)))
    for j in range(rows):
        za, zb = z0 + (z1 - z0) * j / rows, z0 + (z1 - z0) * (j + 1) / rows
        n = max(1, int(round((v1 - v0) / bw)))
        cuts = [v0] + [v0 + (v1 - v0) * (i + (hsh(i, j, seed) - 0.5) * 0.6) / n for i in range(1, n)] + [v1]
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            box(bm, u0, a, u1, b, za, zb, (DEEP if hsh(i, j, seed) < 0.6 else GREY) if deep else marble(i + seed, j, int(v0)))


def tri(bm, a, b, t=0.22, m=TRIM, d=None):
    pf.beam(bm, a, b, t, d or t, mat=m)


def fleuron(bm, x, v, z, s=1.0):
    """The stone flower cross on top of a gable."""
    pf.beam(bm, (x, v, z - 0.1), (x, v, z + 1.0 * s), 0.2 * s, mat=TRIM)
    pf.cube(bm, (x, v, z + 0.62 * s), (0.24 * s, 0.78 * s, 0.22 * s), mat=TRIM)
    pf.cube(bm, (x, v, z + 0.34 * s), (0.3 * s, 0.42 * s, 0.16 * s), mat=TRIM)
    pf.cube(bm, (x, v, z + 1.02 * s), (0.18 * s, 0.34 * s, 0.22 * s), mat=TRIM)


def pointed(bm, x, v, w, z, rise, t=0.24, m=TRIM, n=5):
    """A pointed arch as a curved stone bar, springing at height z."""
    for s in (-1, 1):
        pts = [V((x, v + s * (w / 2) * math.cos(math.pi / 2 * i / n), z + rise * math.sin(math.pi / 2 * i / n) ** 0.85)) for i in range(n + 1)]
        for a, b in zip(pts, pts[1:]):
            pf.beam(bm, a, b, t, mat=m)


def ring(bm, x, v, z, r, t=0.18, n=10):
    pts = [V((x, v + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n))) for i in range(n)]
    for i in range(n):
        pf.beam(bm, pts[i], pts[(i + 1) % n], t, mat=TRIM)
    for i in range(4):                                                                     # the four points of the quatrefoil
        a = math.pi / 4 + math.pi / 2 * i
        pf.beam(bm, (x, v + r * math.cos(a), z + r * math.sin(a)), (x, v + r * 0.42 * math.cos(a), z + r * 0.42 * math.sin(a)), t * 1.3, mat=TRIM)


def gable_unit(bm, x, v, z, w, top, dark=False):
    """One open gable of the crest: two shafts with pinnacles, a lancet, a quatrefoil, a steep crocketed gable, a flower cross.
    Everything between the stone bars is open sky."""
    h = top - z - 0.9
    hw = w / 2
    sp, ap = z + h * 0.40, z + h * 0.57
    for s in (-1, 1):
        e = v + s * hw
        tri(bm, (x, e, z), (x, e, z + h * 0.66), 0.26)
        prism(bm, (x, e, z + h * 0.66), (x, e, z + h * 0.72), 0.22, 0.22, 4, MAR, False, True)
        prism(bm, (x, e, z + h * 0.72), (x, e, z + h * 0.86 + 0.3), 0.18, 0.02, 4, MAR, False)
        pf.cube(bm, (x, e, z + h * 0.80), (0.16, 0.42, 0.14), mat=TRIM)
    if dark:                                                                               # the iron grilles low in the middle gables
        box(bm, x + 0.12, v - hw + 0.15, x + 0.2, v + hw - 0.15, z, sp - 0.1, GLASS)
    tri(bm, (x, v, z), (x, v, sp - 0.2), 0.18, MAR)
    for s in (-1, 1):
        pointed(bm, x, v + s * hw / 2, hw, sp - w * 0.34, w * 0.34, 0.17, MAR, 3)
    pointed(bm, x, v, w, sp, ap - sp, 0.24)
    ring(bm, x, v, z + h * 0.665, min(w * 0.22, h * 0.09))
    foot = z + h * 0.56
    for s in (-1, 1):
        a, b = V((x - 0.05, v + s * hw, foot)), V((x - 0.05, v, z + h))
        tri(bm, a, b, 0.28)
        for k in (0.2, 0.42, 0.64, 0.84):                                                  # the crockets
            p = a + (b - a) * k
            pf.cube(bm, (p.x, p.y + s * 0.2, p.z + 0.12), (0.2, 0.22, 0.3), mat=TRIM)
    fleuron(bm, x - 0.05, v, z + h, min(1.25, 0.6 + w * 0.3))


def frieze(bm, x, v0, v1, z, step=0.95):
    """The row of little ogee arches that hangs under every cornice."""
    n = max(1, int(round((v1 - v0) / step)))
    s = (v1 - v0) / n
    box(bm, x - 0.18, v0, x + 0.2, v1, z, z + 0.28, TRIM)
    for i in range(n):
        v = v0 + s * (i + 0.5)
        for e in (-1, 1):
            pf.beam(bm, (x - 0.05, v + e * s * 0.48, z - 0.62), (x - 0.05, v, z - 0.08), 0.13, mat=TRIM)
        pf.cube(bm, (x - 0.05, v0 + s * i, z - 0.74), (0.24, 0.2, 0.34), mat=MAR)
        pf.cube(bm, (x - 0.1, v, z + 0.45), (0.22, 0.3, 0.34), mat=TRIM)


def crest_rail(bm, x, v0, v1, z):
    """The pierced parapet the gables stand on."""
    frieze(bm, x - 0.25, v0, v1, z - 0.3)
    n = max(2, int((v1 - v0) / 0.55))
    for i in range(n + 1):
        v = v0 + (v1 - v0) * i / n
        tri(bm, (x - 0.15, v, z), (x - 0.15, v, z + 1.05), 0.17, MAR)
    box(bm, x - 0.35, v0, x + 0.05, v1, z + 1.05, z + 1.3, TRIM)


def carving(bm, x, v, z, w, h, n=16, seed=0):
    """A carved panel: a shaded ground with a crowd of small raised shapes."""
    box(bm, x - 0.04, v - w / 2, x + 0.06, v + w / 2, z, z + h, GREY)
    for i in range(n):
        a, b = hsh(i, seed, 1), (i + 0.5) / n
        pf.cube(bm, (x - 0.12 - 0.1 * hsh(i, seed, 2), v - w / 2 + w * b, z + h * (0.2 + 0.45 * a)), (0.18, w / n * 0.8, h * (0.3 + 0.35 * hsh(i, seed, 3))), mat=TRIM)
        pf.cube(bm, (x - 0.15, v - w / 2 + w * b, z + h * (0.5 + 0.35 * a)), (0.16, 0.2, 0.2), mat=TRIM)
    for zz in (z - 0.12, z + h):
        box(bm, x - 0.22, v - w / 2 - 0.1, x + 0.05, v + w / 2 + 0.1, zz, zz + 0.14, TRIM)


def canopy(bm, x, v, z, r=0.42, h=3.8):
    """The tall carved stone canopies that hang in a row across the buttresses."""
    prism(bm, (x, v, z), (x, v, z + 0.5), r * 0.25, r, 6, TRIM, False, True)
    prism(bm, (x, v, z + 0.5), (x, v, z + h * 0.45), r * 0.72, r * 0.72, 6, MAR, False)
    for k in (0.24, 0.45):
        prism(bm, (x, v, z + h * k), (x, v, z + h * k + 0.18), r, r, 6, TRIM, False, True)
    for e in (-1, 1):
        prism(bm, (x - 0.1, v + e * r * 0.8, z + h * 0.45), (x - 0.1, v + e * r * 0.8, z + h * 0.72), 0.1, 0.01, 4, TRIM, False)
    prism(bm, (x, v, z + h * 0.48), (x, v, z + h), r * 0.62, 0.03, 6, TRIM, False)


def corbel_figure(bm, x, v, z, h=2.6):
    """A figure on a corbel under its little gabled hood; x is the shaft's face."""
    loft(bm, [rect(x - 0.12, v, 0.24, 0.35, z - 1.0), rect(x - 0.35, v, 0.75, 0.9, z)], TRIM)
    statue(bm, x - 0.42, v, z, h)
    zz = z + h + 0.15
    for e in (-1, 1):
        tri(bm, (x - 0.5, v + e * 0.55, zz), (x - 0.5, v, zz + 1.1), 0.16)
    box(bm, x - 0.55, v - 0.55, x, v + 0.55, zz - 0.12, zz + 0.05, TRIM)
    fleuron(bm, x - 0.45, v, zz + 1.05, 0.55)


def niche(bm, x, v, z, w=1.05, h=3.4):
    """A pointed niche with its figure, two thin shafts in front."""
    box(bm, x - 0.04, v - w / 2, x + 0.05, v + w / 2, z, z + h * 0.74, SHADE)
    pointed(bm, x - 0.2, v, w, z + h * 0.74, h * 0.26, 0.2, TRIM, 3)
    for e in (-1, 1):
        tri(bm, (x - 0.2, v + e * w / 2, z), (x - 0.2, v + e * w / 2, z + h * 0.74), 0.18)
    loft(bm, [rect(x - 0.12, v, 0.24, 0.3, z - 0.8), rect(x - 0.3, v, 0.6, 0.8, z + 0.05)], TRIM)
    statue(bm, x - 0.3, v, z + 0.05, h * 0.66)


def pier(bm, s, c, w, top, seed):
    """One of the six great buttresses: a deep core, slim shafts standing out from it with shade between them, and on the
    shafts, level by level: carved panels, figures on corbels, hanging canopies, friezes, niches and gables."""
    v = s * c
    wide = w > 4
    shafts = (-w * 0.38, 0.0, w * 0.38) if wide else (-w * 0.28, w * 0.28)
    sw = w * 0.22 if wide else w * 0.36
    mid = 25.6
    D = lambda z: 3.0 if z < mid else 2.3                                                  # how far a shaft stands out
    C = lambda z: 1.9 if z < mid else 1.35                                                 # and the core behind it
    # plinth with its carved panels
    box(bm, FX - 3.3, v - w / 2 - 0.3, FX, v + w / 2 + 0.3, -0.3, 1.9, GREY)
    blockwork(bm, FX - 3.05, FX, v - w / 2 - 0.1, v + w / 2 + 0.1, 1.9, 5.6, 0.95, 1.4, seed)
    for i, dv in enumerate((-w * 0.24, w * 0.24) if wide else (0.0,)):
        carving(bm, FX - 3.09, v + dv, 2.6, w * 0.36 if wide else w * 0.7, 1.9, 9, seed + i)
    frieze(bm, FX - 3.12, v - w / 2 - 0.2, v + w / 2 + 0.2, 5.6, 0.8)
    # the core
    blockwork(bm, FX - C(6), -95.8, v - w / 2, v + w / 2, 5.6, mid, 1.15, 1.6, seed + 3, True)
    blockwork(bm, FX - C(30), -95.8, v - w / 2, v + w / 2, mid, top, 1.15, 1.6, seed + 4, True)
    # the shafts
    for k, dv in enumerate(shafts):
        y = v + dv
        for za, zb in ((5.6, mid), (mid, top - 1.0)):
            d = D(za + 0.1)
            rows = int((zb - za) / 1.6)
            for j in range(rows):
                box(bm, FX - d, y - sw / 2, FX - C(za + 0.1) + 0.02, y + sw / 2, za + (zb - za) * j / rows, za + (zb - za) * (j + 1) / rows, marble(k * 5 + seed, j, 2))
            for e in (-1, 1):                                                              # the thin rolls on the edges
                tri(bm, (FX - d - 0.06, y + e * sw * 0.42, za), (FX - d - 0.06, y + e * sw * 0.42, zb), 0.17, TRIM)
        low = 6.9 if (k + (seed % 2)) % 2 == 0 else 8.3
        corbel_figure(bm, FX - 3.0, y, low, 2.5)
        if k == 1 or not wide:                                                             # atlas figures at the foot
            statue(bm, FX - 3.25, y, 3.9, 1.7)
        canopy(bm, FX - 3.32, y, 12.4 + 0.9 * ((k + seed) % 2), min(0.48, sw * 0.5), 4.2)
        for z0 in (18.0 + 1.2 * (k % 2),):                                                 # a slim blind gable half way up
            for e in (-1, 1):
                tri(bm, (FX - 3.12, y + e * sw / 2, z0), (FX - 3.12, y, z0 + 3.0), 0.17)
            fleuron(bm, FX - 3.14, y, z0 + 2.9, 0.6)
        frieze(bm, FX - 3.12, y - sw / 2 - 0.12, y + sw / 2 + 0.12, 24.6, 0.62)
        if top > 30:
            z0 = 26.4 + 0.8 * (k % 2)
            for e in (-1, 1):
                tri(bm, (FX - 2.42, y + e * sw * 0.56, z0), (FX - 2.42, y, z0 + 3.6), 0.2)
            tri(bm, (FX - 2.42, y, z0), (FX - 2.42, y, z0 + 2.6), 0.12, MAR)
            fleuron(bm, FX - 2.44, y, z0 + 3.5, 0.7)
        # the crown of the buttress
        frieze(bm, FX - 2.4, y - sw / 2 - 0.15, y + sw / 2 + 0.15, top - 1.0, 0.6)
        gh = 4.8 if (k == 1 or not wide) else 3.8
        gable_unit(bm, FX - 2.15, y, top - 0.6, min(sw * 1.35, 1.75), top - 0.6 + gh + 0.9)
    # figures in niches in the slots between the shafts, higher up
    slots = [(a + b) / 2 for a, b in zip(shafts, shafts[1:])]
    if top > 38:
        for dv in slots:
            niche(bm, FX - 1.42, v + dv, 32.6 if not wide else 36.0, min(1.05, w * 0.22), 3.8)
    if wide:
        for dv in slots:                                                                   # and the long dark slits
            box(bm, FX - 1.96, v + dv - 0.16, FX - 1.9, v + dv + 0.16, 18.0, 23.0, SHADE)
    # ledges that run round the whole buttress
    for z in (11.2, mid - 0.2, top - 0.2):
        box(bm, FX - C(z - 0.3) - 0.25, v - w / 2 - 0.25, FX, v + w / 2 + 0.25, z, z + 0.3, TRIM)
    for sy in (-1, 1):                                                                     # the flanks: rolls, small gables, pinnacles
        e = v + sy * (w / 2 + 0.08)
        for x in (FX - 1.5, FX - 0.6):
            tri(bm, (x, e, 2.0), (x, e, top), 0.2, TRIM)
        for z in (9.0, 20.0, min(29.0, top - 4)):
            for d in (-1, 1):
                tri(bm, (FX - 1.05 + d * 0.55, e, z), (FX - 1.05, e, z + 2.4), 0.16)
        pinnacle(bm, FX - 1.5, v + sy * w * 0.47, top, 6.4, 0.3)


def door(bm, v, w, h, seed):
    """A bronze door in a deep carved surround: stepped jambs, columns, a carved lintel and a curved pediment."""
    big = w > 4
    z = 1.1
    box(bm, FX - 0.14, v - w / 2, FX + 0.02, v + w / 2, z, z + h, DOOR)
    cols, rows = (4, 7) if big else (2, 5)
    for i in range(cols):                                                                   # the panels of the leaves
        for j in range(rows):
            y = v - w / 2 + w * (i + 0.5) / cols
            za = z + 0.25 + (h - 0.5) * j / rows
            box(bm, FX - 0.22, y - w / cols * 0.34, FX - 0.12, y + w / cols * 0.34, za, za + (h - 0.5) / rows * 0.74, LEAD)
            pf.cube(bm, (FX - 0.27, y, za + (h - 0.5) / rows * 0.37), (0.1, w / cols * 0.3, (h - 0.5) / rows * 0.3), mat=DOOR)
    tri(bm, (FX - 0.24, v, z), (FX - 0.24, v, z + h), 0.14, DOOR)
    step = 0.42 if big else 0.34
    for e in (-1, 1):
        for k in range(3):                                                                 # three orders, each standing further out
            y = v + e * (w / 2 + step * (k + 0.5))
            d = 0.55 + 0.5 * k
            box(bm, FX - d, y - step / 2, FX, y + step / 2, 0.9, z + h + step * k, TRIM if k != 1 else PINK)
            tri(bm, (FX - d - 0.05, y, 1.6), (FX - d - 0.05, y, z + h - 0.2), 0.12, GREY)
        y = v + e * (w / 2 + step * 3 + 0.35)
        box(bm, FX - 2.1, y - 0.42, FX - 0.9, y + 0.42, 0.9, 2.3, GREY)
        prism(bm, (FX - 1.75, y, 2.3), (FX - 1.75, y, z + h + 0.4), 0.33 if big else 0.27, 0.27 if big else 0.22, 10, MAR, True)
        box(bm, FX - 2.15, y - 0.45, FX - 1.3, y + 0.45, z + h + 0.4, z + h + 1.0, TRIM)
        box(bm, FX - 1.3, y - 0.3, FX, y + 0.3, 0.9, z + h + 1.0, MAR)
    half = w / 2 + step * 3 + 0.8
    for k in range(3):                                                                     # the head of the opening, stepped like the jambs
        d = 0.55 + 0.5 * k
        box(bm, FX - d, v - w / 2 - step * (k + 1), FX, v + w / 2 + step * (k + 1), z + h + step * k, z + h + step * (k + 1), TRIM)
    for e in (-1, 1):                                                                      # the rounded shoulders of the doorway
        loft(bm, [[V((x, v + e * w / 2, z + h)), V((x, v + e * (w / 2 - w * 0.16), z + h)), V((x, v + e * w / 2, z + h - w * 0.16))] for x in (FX - 0.6, FX)], TRIM)
    lz = z + h + step * 3
    lh = 2.0 if big else 1.25
    carving(bm, FX - 1.3, v, lz, half * 2 - 0.8, lh, 22 if big else 12, seed)
    box(bm, FX - 1.3, v - half + 0.4, FX, v + half - 0.4, lz, lz + lh, MAR)
    cz = lz + lh + 0.14
    box(bm, FX - 2.25, v - half - 0.15, FX, v + half + 0.15, cz, cz + 0.45, TRIM)
    rise = 2.5 if big else 1.45
    arc = [(half * math.cos(math.pi * i / 10), rise * math.sin(math.pi * i / 10)) for i in range(11)]
    for (a, za), (b, zb) in zip(arc, arc[1:]):
        pf.beam(bm, (FX - 1.7, v + a, cz + 0.5 + za), (FX - 1.7, v + b, cz + 0.5 + zb), 1.1, 0.42, mat=TRIM)
    loft(bm, [[V((x, v + a * 0.97, cz + 0.45 + q * 0.97)) for a, q in arc] for x in (FX - 0.8, FX)], MAR)
    carving(bm, FX - 0.86, v, cz + 0.55, half * 1.25, rise * 0.62, 14 if big else 7, seed + 7)


def framed_window(bm, v, z, w, h, pz, rise, seed):
    """The round-headed windows of the lower front, with side columns, a balcony and a broken pediment."""
    window(bm, (FX, v, z), (-1, 0), w, h, "round", fw=0.6, d=0.9, lights=3)
    half = w / 2 + 1.05
    for e in (-1, 1):
        prism(bm, (FX - 1.05, v + e * (w / 2 + 0.75), z - 0.2), (FX - 1.05, v + e * (w / 2 + 0.75), pz - 0.6), 0.2, 0.17, 8, TRIM, True)
        box(bm, FX - 1.35, v + e * (w / 2 + 0.75) - 0.3, FX, v + e * (w / 2 + 0.75) + 0.3, pz - 0.6, pz - 0.15, TRIM)
    box(bm, FX - 1.4, v - half, FX, v + half, pz - 0.15, pz + 0.25, TRIM)
    for a, b in ((-half, 0.0), (half, 0.0)):
        pf.beam(bm, (FX - 1.1, v + a, pz + 0.3), (FX - 1.1, v + b, pz + 0.3 + rise), 0.8, 0.36, mat=TRIM)
    carving(bm, FX - 0.5, v, pz + 0.35, half * 1.1, rise * 0.55, 8, seed)
    for zz in (z - 1.9, z - 0.45):
        box(bm, FX - 1.25, v - half, FX, v + half, zz, zz + 0.35, TRIM)
    for i in range(9):
        tri(bm, (FX - 1.05, v - half + 0.25 + i * (2 * half - 0.5) / 8, z - 1.55), (FX - 1.05, v - half + 0.25 + i * (2 * half - 0.5) / 8, z - 0.45), 0.17, MAR)


def facade(bm):
    n = (-1, 0)
    for i, (v0, v1, top) in enumerate(((-33.4, -19.5, 24.6), (-19.5, -8.5, 31.5), (-8.5, 8.5, 45.4), (8.5, 19.5, 31.5), (19.5, 33.4, 24.6))):
        blockwork(bm, FX, -95.6, v0, v1, -0.3, top, 1.1, 1.75, 11 + i)
    # the stone darkens where the wall runs back into a buttress
    for s in (-1, 1):
        for c, w, top in PIERS:
            for e in (-1, 1):
                v = s * c + e * (w / 2 + 0.5)
                if abs(v) < 33.4:
                    zt = 24.6 if abs(v) > 19.5 else 31.5 if abs(v) > 8.5 else 45.4
                    box(bm, FX - 0.06, v - 0.5, FX + 0.05, v + 0.5, 5.6, zt - 1.4, DEEP)
    # the five doors, the middle one much the biggest
    door(bm, 0.0, 5.0, 9.2, 1)
    for i, v in enumerate((-14.5, 14.5, -24.1, 24.1)):
        door(bm, v, 2.9, 5.9, 2 + i)
    # windows
    for i, v in enumerate((-24.1, -14.5, 14.5, 24.1)):
        framed_window(bm, v, 13.2, 2.4, 5.0, 19.2, 1.5, 20 + i)
    for i, v in enumerate((-14.5, 14.5)):
        window(bm, (FX, v, 22.0), n, 2.8, 6.6, fw=0.75, d=0.9, lights=3)
        gablet(bm, (FX - 0.95, v), (0, 1), 26.6, 4.3, 3.6, TRIM, True, False)
        for e in (-1, 1):
            tri(bm, (FX - 0.9, v + e * 2.35, 22.0), (FX - 0.9, v + e * 2.35, 27.0), 0.26)
            statue(bm, FX - 0.7, v + e * 2.35, 22.6, 2.0)
            pinnacle(bm, FX - 0.9, v + e * 2.35, 27.0, 2.8, 0.22)
    framed_window(bm, 0.0, 19.6, 3.5, 6.0, 28.0, 2.1, 30)
    box(bm, FX - 0.35, -2.2, FX, 2.2, 26.3, 27.7, TRIM)
    for i in range(12):                                                                   # the lettering over the middle window, as marks
        pf.cube(bm, (FX - 0.37, -1.65 + i * 0.3, 27.0), (0.05, 0.16, 0.42), mat=SHADE)
    box(bm, FX - 1.7, -4.3, FX, 4.3, 17.6, 18.2, TRIM)                                     # the middle balcony on its brackets
    for i in range(6):
        loft(bm, [rect(FX - 0.25, -3.7 + i * 1.48, 0.5, 0.5, 16.4), rect(FX - 0.75, -3.7 + i * 1.48, 1.5, 0.6, 17.6)], MAR)
    for s in (-1, 1):
        statue(bm, FX - 0.9, s * 3.5, 18.2, 2.9)
    window(bm, (FX, 0, 31.6), n, 3.9, 10.4, fw=0.9, d=1.0, lights=4)
    gablet(bm, (FX - 1.05, 0.0), (0, 1), 39.4, 6.0, 5.0, TRIM, True, False)
    for e in (-1, 1):
        niche(bm, FX - 0.02, e * 4.1, 33.0, 1.1, 3.8)
    # friezes under the rails, and string courses
    for v0, v1, top in ((-27.1, -21.1, 24.6), (-17.8, -11.6, 31.5), (-5.3, 5.3, 45.4), (11.6, 17.8, 31.5), (21.1, 27.1, 24.6)):
        frieze(bm, FX - 0.35, v0, v1, top - 1.4, 0.8)
    for v0, v1 in ((-27.1, -21.1), (-17.8, -11.6), (11.6, 17.8), (21.1, 27.1)):
        box(bm, FX - 0.45, v0, FX, v1, 11.2, 11.5, TRIM)
    frieze(bm, FX - 0.35, -5.3, 5.3, 30.4, 0.8)
    # the piers, and the spires over them
    for s in (-1, 1):
        for k, (c, w, top) in enumerate(PIERS):
            pier(bm, s, c, w, top, k * 2 + (1 if s > 0 else 0))
        for dv, z1, r in ((-1.9, 41.5, 0.9), (0.2, 45.0, 1.05), (2.2, 42.5, 0.9)):
            spire(bm, -96.6, s * (30.25 + dv), 30.9, z1, r)
        spire(bm, -96.6, s * 19.45, 39.4, 54.5, 1.35)
        for dv, z1 in ((-1.75, 63.6), (1.75, 62.6)):
            spire(bm, -96.6, s * (8.45 + dv), 46.4, z1, 1.4)
    # the stepped crest of open gables
    X = FX + 0.3
    for v0, v1, z, k in ((-27.1, -21.1, 24.6, 3), (-17.8, -11.6, 31.5, 3), (11.6, 17.8, 31.5, 3), (21.1, 27.1, 24.6, 3)):
        crest_rail(bm, X, v0, v1, z)
        w = (v1 - v0) / k
        for i in range(k):
            v = v0 + w * (i + 0.5)
            gable_unit(bm, X, v, z + 1.3, w * 0.9, lerp(SLOPE, abs(v)))
        for i in range(k + 1):
            v = v0 + w * i
            pinnacle(bm, X + 0.25, v, z + 1.3, max(3.0, (lerp(SLOPE, abs(v)) - z) * 0.72), 0.2)
    crest_rail(bm, X, -5.3, 5.3, 45.4)
    for v, w, top in ((0.0, 2.3, 55.4), (-2.0, 1.55, 53.2), (2.0, 1.55, 53.2), (-3.55, 1.45, 51.8), (3.55, 1.45, 51.8), (-4.85, 1.0, 50.6), (4.85, 1.0, 50.6)):
        gable_unit(bm, X - (0.06 if w > 2 else 0.0), v, 46.7, w, top, abs(v) < 3)
    for v in (-4.35, -2.8, -1.25, 1.25, 2.8, 4.35):
        pinnacle(bm, X + 0.25, v, 46.7, lerp(SLOPE, abs(v)) - 47.2, 0.2)
    # steps
    for i in range(4):
        box(bm, FX - 5.9 + i * 0.6, -36.0, FX - 1.0, 36.0, -0.3, 0.28 * (i + 1), GREY)


# ---------------------------------------------------------------- the long sides
BUT = [-85.3, -75.7, -66.0, -56.2, -46.7, -37.0, -27.4]      # buttress lines, as mapped


def nave(bm):
    blocks(bm, -95.9, -23.0, 30.3, -0.3, 24.6)
    blocks(bm, -95.9, -7.6, 19.0, 24.4, 32.0, 3)
    blocks(bm, -95.9, 43.0, 8.8, 26.0, 44.0, 6)
    for s in (-1, 1):
        roof(bm, -96.0, -23.0, s * 30.0, 25.0, s * 19.0, 27.2)
        roof(bm, -96.0, -7.6, s * 18.8, 32.4, s * 8.8, 34.6)
        roof(bm, -96.0, -7.6, s * 9.0, 44.2, s * 0.02, 47.6)
        for u in BUT:
            buttress(bm, u, s * 30.3, 0, s, 3.1, 2.6, 27.0)
            spire(bm, u, s * 30.9, 27.0, 43.0, 1.1)
            spire(bm, u, s * 19.0, 31.8, 52.0, 1.15)
            spire(bm, u, s * 8.9, 43.8, 60.0, 1.15)
            flyer(bm, (u, s * 30.0, 28.2), (u, s * 19.6, 33.6))
            flyer(bm, (u, s * 18.4, 36.2), (u, s * 9.2, 43.0))
            for v, za, zb in ((19.0, 26.4, 34.0), (8.9, 33.4, 45.6)):
                box(bm, u - 0.75, s * v - 0.75, u + 0.75, s * v + 0.75, za, zb, TRIM)
        parapet(bm, (-95.5, s * 30.3), (-23.0, s * 30.3), 24.6, 2.4, 3.2)
        parapet(bm, (-95.5, s * 19.0), (-16.0, s * 19.0), 32.0, 2.4, 2.4)
        parapet(bm, (-95.5, s * 8.8), (-7.6, s * 8.8), 43.9, 2.4, 2.2)
        edges = [-96.6] + BUT + [-22.6]
        for a, b in zip(edges, edges[1:]):
            c, w = (a + b) / 2, min(4.4, b - a - 4.6)
            wall_dress(bm, (a + 1.5, s * 30.3), (b - 1.5, s * 30.3), (0, s), 1, 24.6, w, 6.4, 13.8, 3)
            window(bm, (c, s * 19.0, 27.6), (0, s), 2.8, 3.6, d=0.4, lights=2)
            window(bm, (c, s * 8.8, 35.6), (0, s), 3.4, 6.4, d=0.4, lights=3)
    # the ridge and the clerestory of the east arm
    for s in (-1, 1):
        roof(bm, 10.6, 43.0, s * 9.0, 44.2, s * 0.02, 47.6)
        parapet(bm, (10.6, s * 8.8), (43.0, s * 8.8), 43.9, 2.4, 2.2)
        for u in (18.0, 26.5, 35.0):
            window(bm, (u, s * 8.8, 35.6), (0, s), 3.4, 6.4, d=0.4, lights=3)
    for u, v in ((-94.0, 19.0), (-94.0, -19.0), (-94.0, 8.9), (-94.0, -8.9)):              # the spires behind the facade
        spire(bm, u, v, 31.8 if abs(v) > 10 else 43.8, 51.0 if abs(v) > 10 else 59.0, 1.1)


# ---------------------------------------------------------------- the transept
def transept(bm):
    for s in (-1, 1):
        for za, zb, u0, u1 in ((-0.3, 24.55, -23.0, 26.0), (24.3, 31.95, -16.0, 19.0), (26.0, 43.9, -7.6, 10.6)):
            k = max(2, int((zb - za) / 2.8))
            for i in range(k):
                box(bm, u0, min(0, s * 39.0), u1, max(0, s * 39.0), za + (zb - za) * i / k, za + (zb - za) * (i + 1) / k, tone(i * 5 + int(zb)))
        # roofs of the arm
        for a, b in (((-23.0, 25.0), (-16.0, 27.2)), ((26.0, 25.0), (19.0, 27.2)), ((-16.0, 32.3), (-7.6, 34.6)), ((19.0, 32.3), (10.6, 34.6)), ((-7.6, 44.2), (1.5, 47.5)), ((10.6, 44.2), (1.48, 47.5))):
            roof_v(bm, min(s * 9, s * 38.9), max(s * 9, s * 38.9), a[0], a[1], b[0], b[1])
        for u in (-23.0, 26.0):
            parapet(bm, (u, s * 30.3), (u, s * 39.0), 24.6, 2.4, 3.0)
            nn = (-1 if u < 0 else 1, 0)
            wall_dress(bm, (u, s * 30.8), (u, s * 38.4), nn, 1, 24.6, 4.0, 6.4, 13.8)
            buttress(bm, u, s * 34.6 if u < 0 else s * 38.0, nn[0], 0, 2.4, 1.6, 27.0, u < 0)
            spire(bm, u, s * 30.6, 24.4, 44.0, 1.1)
        for u in (-16.0, 19.0):
            parapet(bm, (u, s * 19.0), (u, s * 39.0), 32.0, 2.4, 2.4)
            for v in (24.5, 33.5):
                window(bm, (u, s * v, 27.4), (-1 if u < 0 else 1, 0), 2.8, 3.8, d=0.4, lights=2)
            for v, z in ((27.0, 51.0), (38.6, 53.0)):
                spire(bm, u, s * v, 31.8, z, 1.1)
            flyer(bm, (u + (-6.6 if u < 0 else 6.6), s * 29.0, 28.2), (u + (-0.4 if u < 0 else 0.4), s * 29.0, 33.4))
        for u in (-7.6, 10.6):
            parapet(bm, (u, s * 9.0), (u, s * 39.0), 43.9, 2.4, 2.2)
            for v in (17.0, 25.0, 33.0):
                window(bm, (u, s * v, 35.6), (-1 if u < 0 else 1, 0), 3.4, 6.4, d=0.4)
            for v, z in ((20.0, 60.0), (29.0, 60.0), (38.4, 62.0)):
                spire(bm, u, s * v, 43.8, z, 1.15)
                if v < 30:
                    flyer(bm, (u + (-8.2 if u < 0 else 8.2), s * v, 36.2), (u + (-0.6 if u < 0 else 0.6), s * v, 43.0))
        # the end wall: gables, three tall windows, buttresses with spires, the round chapel
        nn = (0, s)
        for u, w, z0, h in ((-16.0, 4.6, 6.0, 15.5), (19.0, 4.6, 6.0, 15.5)):
            window(bm, (u, s * 39.0, z0), nn, w, h, d=0.8, fw=0.65)
        window(bm, (1.5, s * 39.0, 25.6), nn, 5.6, 14.0, d=0.7, lights=4)
        for u in (-22.2, -10.0, 13.0, 25.2):
            buttress(bm, u, s * 39.0, 0, s, 2.7, 2.2, 27.0)
        for u, z, top in ((-22.2, 27.0, 44.0), (-10.0, 27.0, 49.0), (13.0, 27.0, 49.0), (25.2, 27.0, 44.0), (-4.6, 32.0, 53.0), (7.6, 32.0, 53.0)):
            spire(bm, u, s * 39.6, z, top, 1.1)
        parapet(bm, (-23.0, s * 39.0), (-7.6, s * 39.0), 24.6, 2.2, 3.4)
        parapet(bm, (10.6, s * 39.0), (26.0, s * 39.0), 24.6, 2.2, 3.4)
        for u0, u1, z in ((-16.0, -7.6, 32.0), (10.6, 19.0, 32.0), (-7.6, 10.6, 43.9)):
            k = int((u1 - u0) / 1.6)
            for i in range(k):
                u = u0 + (u1 - u0) * (i + 0.5) / k
                gablet(bm, (u, s * 39.0), (1, 0), z, (u1 - u0) / k * 1.1, max(3.0, 11.0 - abs(u - 1.5) * 0.75))
        # the chapel that sticks out of the arm's end
        pts = [(-6.4, 39.0), (-2.6, 43.6), (5.6, 43.6), (9.4, 39.0)]
        ring = [(u, s * v) for u, v in pts]
        for za, zb, m in ((-0.3, 7.0, MAR), (7.0, 14.0, PINK), (14.0, 21.0, MAR)):
            loft(bm, [[V((u, v, z)) for u, v in (ring if s > 0 else ring[::-1])] for z in (za, zb)], m)
        loft(bm, [[V((u, v, 21.0)) for u, v in (ring if s > 0 else ring[::-1])], [V((1.5 + (u - 1.5) * 0.15, s * 39.2 + (v - s * 39.2) * 0.15, 25.4)) for u, v in (ring if s > 0 else ring[::-1])]], ROOF)
        for (u0, v0), (u1, v1) in zip(ring, ring[1:]):
            mid = ((u0 + u1) / 2, (v0 + v1) / 2)
            d = V((u1 - u0, v1 - v0, 0)).normalized()
            n = V((-d.y, d.x, 0))
            if n.y * s < 0:
                n = -n
            window(bm, (mid[0], mid[1], 5.6), (n.x, n.y), 2.8, 11.5, d=0.6, fw=0.45, lights=2)
            parapet(bm, (u0, v0), (u1, v1), 21.0, 2.0, 2.4)
        for u, v in ring[1:3]:
            prism(bm, (u, v, -0.3), (u, v, 22.0), 0.8, 0.65, 8, MAR, False)
            pinnacle(bm, u, v, 22.0, 6.5, 0.45)


# ---------------------------------------------------------------- the choir and apse
APSE = [(43.0, 22.0), (45.0, 19.4), (56.0, 8.6), (56.0, -8.6), (45.0, -19.4), (43.0, -22.0)]


def apse(bm):
    blocks(bm, 26.0, 43.0, 30.3, -0.3, 24.6)
    blocks(bm, 10.6, 43.0, 19.0, 24.4, 32.0, 3)
    for s in (-1, 1):
        roof(bm, 26.0, 43.0, s * 30.0, 25.0, s * 19.0, 27.2)
        roof(bm, 19.0, 43.0, s * 18.8, 32.4, s * 8.8, 34.6)
        parapet(bm, (26.0, s * 30.3), (43.0, s * 30.3), 24.6, 2.4, 3.2)
        parapet(bm, (19.0, s * 19.0), (43.0, s * 19.0), 32.0, 2.4, 2.4)
        wall_dress(bm, (27.0, s * 30.3), (42.0, s * 30.3), (0, s), 2, 24.6, 4.0, 6.4, 13.8)
        window(bm, (43.0, s * 26.2, 6.4), (1, 0), 4.0, 13.8, d=0.7)
        for u, top in ((26.6, 45.0), (34.6, 43.0), (42.6, 43.0)):
            buttress(bm, u, s * 30.3, 0, s, 2.8, 2.2, 27.0)
            spire(bm, u, s * 30.8, 27.0, top, 1.1)
        for u in (30.0, 38.0):
            spire(bm, u, s * 19.0, 31.8, 51.0, 1.1)
            flyer(bm, (u, s * 30.0, 28.2), (u, s * 19.6, 33.6))
            flyer(bm, (u, s * 18.4, 36.2), (u, s * 9.2, 43.0))
        for u in (26.0, 34.0, 42.0):
            spire(bm, u, s * 8.9, 43.8, 59.0, 1.15)
    # the many-sided end: walls in bands, the three giant windows, buttresses between them
    for za, zb, k in ((-0.3, 8.0, 0), (8.0, 16.0, 2), (16.0, 24.6, 3)):
        loft(bm, [[V((u, v, z)) for u, v in APSE[::-1]] for z in (za, zb)], tone(k))
    inner = [(43.0, 19.0), (50.0, 9.0), (51.0, 0.0), (50.0, -9.0), (43.0, -19.0)]
    loft(bm, [[V((u, v, 24.4)) for u, v in inner[::-1]], [V((43.0 + (u - 43.0) * 0.55, v * 0.62, 30.0)) for u, v in inner[::-1]]], ROOF)
    crown = [(43.0, 8.8), (46.0, 6.0), (47.5, 0.0), (46.0, -6.0), (43.0, -8.8)]
    loft(bm, [[V((u, v, z)) for u, v in crown[::-1]] for z in (26.0, 43.9)], MAR)
    loft(bm, [[V((u, v, 43.9)) for u, v in crown[::-1]], [V((43.0 + (u - 43.0) * 0.1, v * 0.1, 47.4)) for u, v in crown[::-1]]], ROOF)
    for (u0, v0), (u1, v1) in zip(crown, crown[1:]):
        parapet(bm, (u0, v0), (u1, v1), 43.9, 2.0, 2.0)
    for (u0, v0), (u1, v1) in zip(APSE[1:4], APSE[2:5]):
        mid = ((u0 + u1) / 2, (v0 + v1) / 2)
        d = V((u1 - u0, v1 - v0, 0)).normalized()
        n = V((-d.y, d.x, 0))
        if n.x < 0:
            n = -n
        t = (d.x, d.y)
        window(bm, (mid[0], mid[1], 4.4), (n.x, n.y), 8.5, 19.6, d=0.9, fw=0.8, lights=6)
        for i in range(1, 6):                                                              # a fuller tracery in the great windows
            a = -4.25 + 8.5 * i / 6
            p = V((mid[0], mid[1], 0)) + d * a + n * 0.22
            gablet(bm, (p.x, p.y), t, 14.6, 1.5, 2.6, TRIM, False, False)
        gablet(bm, (mid[0] + n.x, mid[1] + n.y), t, 22.0, 10.5, 7.0, TRIM)
    for (u0, v0), (u1, v1) in zip(APSE, APSE[1:]):
        parapet(bm, (u0, v0), (u1, v1), 24.6, 2.2, 3.4)
    for u, v in APSE[1:5]:
        n = V((u - 40.0, v, 0)).normalized()
        buttress(bm, u - n.x * 0.4, v - n.y * 0.4, n.x, n.y, 2.8, 2.4, 27.0)
        spire(bm, u + n.x * 0.4, v + n.y * 0.4, 27.0, 44.0, 1.15)
        flyer(bm, (u - n.x * 0.5, v - n.y * 0.5, 28.2), (43.0 + (u - 43.0) * 0.4, v * 0.45, 36.0))
    for u, v in ((50.0, 9.0), (50.0, -9.0), (47.0, 13.5), (47.0, -13.5)):
        box(bm, u - 0.6, v - 0.6, u + 0.6, v + 0.6, 24.4, 32.0, TRIM)
        spire(bm, u, v, 31.8, 50.0, 1.05)
    for u, v, top in ((47.4, 0.0, 61.0), (44.5, 7.4, 56.0), (44.5, -7.4, 56.0)):
        spire(bm, u, v, 43.6, top, 1.05)
    box(bm, 51.4, -0.6, 52.6, 0.6, 24.4, 30.0, TRIM)
    spire(bm, 52.0, 0.0, 29.8, 47.0, 1.0)


# ---------------------------------------------------------------- the lantern tower and the main spire
def octa(r, z, cx=1.5):
    return [V((cx + r * math.cos(math.radians(22.5 + 45 * i)), r * math.sin(math.radians(22.5 + 45 * i)), z)) for i in range(8)]


def ring_rail(bm, r, z, gh, n_per=2):
    p = octa(r, z)
    for i in range(8):
        parapet(bm, (p[i].x, p[i].y), (p[(i + 1) % 8].x, p[(i + 1) % 8].y), z, (p[1] - p[0]).length / n_per, gh, True)


def tiburio(bm):
    cx = 1.5
    for za, zb, m in ((43.0, 48.0, MAR), (48.0, 53.0, PINK), (53.0, 57.0, MAR)):
        loft(bm, [octa(10.6, za), octa(10.6, zb)], m)
    loft(bm, [octa(11.0, 56.8), octa(11.0, 57.4)], TRIM)
    for i in range(8):
        a = 45.0 * i
        n = pol(1, a)
        o = (cx + n.x * 10.6 * math.cos(math.radians(22.5)), n.y * 10.6 * math.cos(math.radians(22.5)))
        window(bm, (o[0], o[1], 46.4), (n.x, n.y), 4.2, 8.6, d=0.6, lights=3)
        gablet(bm, (o[0] + n.x * 0.65, o[1] + n.y * 0.65), (-n.y, n.x), 53.4, 5.6, 6.0, TRIM)
    ring_rail(bm, 10.9, 57.4, 3.2, 3)
    loft(bm, [octa(10.2, 57.0), octa(4.6, 63.0)], ROOF)
    for i, p in enumerate(octa(10.8, 0)):
        prism(bm, (p.x, p.y, 43.0), (p.x, p.y, 57.6), 0.95, 0.8, 8, TRIM, False, True)
        spire(bm, p.x, p.y, 57.4, 68.0, 0.75)
        # the curved buttresses that climb to the spire
        pts = [V((cx + (p.x - cx) * (1.0 - 0.66 * k), p.y * (1.0 - 0.66 * k), 60.0 + 12.0 * k * k)) for k in [j / 7 for j in range(8)]]
        for u, v in zip(pts, pts[1:]):
            pf.beam(bm, u, v, 0.55, 0.8, mat=TRIM)
        for q in pts[1:-1:2]:
            pinnacle(bm, q.x, q.y, q.z, 2.4, 0.18)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):                                    # the four turrets round the lantern
        x, y = cx + sx * 9.4, sy * 9.4
        prism(bm, (x, y, 43.0), (x, y, 55.0), 1.9, 1.6, 8, MAR, False, True)
        for z in (47.0, 51.0, 55.0):
            prism(bm, (x, y, z), (x, y, z + 0.3), 2.1, 2.1, 8, TRIM, False, True)
        spire(bm, x, y, 55.2, 70.0, 1.6)
    # the main spire: two open octagons with a gallery each, the needle, the golden figure
    for z0, z1, r in ((62.0, 77.0, 3.9), (77.3, 91.0, 2.7)):
        prism(bm, (cx, 0, z0), (cx, 0, z1), r * 0.34, r * 0.3, 8, GREY, False)
        for p in octa(r, 0):
            prism(bm, (p.x, p.y, z0), (p.x, p.y, z1), 0.34, 0.28, 4, MAR, False)
        for z in (z0 + (z1 - z0) * 0.45, z1 - 1.5):
            ring = octa(r, z)
            for i in range(8):
                a, b = ring[i], ring[(i + 1) % 8]
                mid = (a + b) / 2 + V((0, 0, 1.3))
                pf.beam(bm, a, mid, 0.24, mat=TRIM)
                pf.beam(bm, mid, b, 0.24, mat=TRIM)
                pf.beam(bm, a, b, 0.22, mat=TRIM)
        for p in octa(r + 0.5, 0):
            pinnacle(bm, p.x, p.y, z0 + 1.0, (z1 - z0) * 0.5, 0.24)
        loft(bm, [octa(r + 0.2, z1 - 0.4), octa(r + 0.9, z1), octa(r + 0.9, z1 + 0.35)], TRIM)
        ring_rail(bm, r + 0.75, z1 + 0.35, 0.9, 2)
    for p in octa(2.2, 91.35):
        statue(bm, p.x, p.y, 91.4, 1.7)
    prism(bm, (cx, 0, 91.2), (cx, 0, 95.0), 1.65, 1.35, 8, MAR, False)
    for p in octa(1.7, 0):
        pinnacle(bm, p.x, p.y, 92.5, 4.4, 0.16)
    prism(bm, (cx, 0, 95.0), (cx, 0, 103.6), 1.3, 0.38, 8, MAR, False)
    for z in (96.5, 98.2, 99.9, 101.6):
        r = 1.3 - 0.92 * (z - 95) / 8.6 + 0.25
        prism(bm, (cx, 0, z), (cx, 0, z + 0.18), r, r, 8, TRIM, False, True)
    prism(bm, (cx, 0, 103.6), (cx, 0, 104.34), 0.6, 0.75, 8, TRIM, False, True)
    # the Madonnina, 4.16 m with her halo: a plain gilded figure
    prism(bm, (cx, 0, 104.34), (cx, 0, 106.6), 0.72, 0.38, 10, GOLD, True, True)
    prism(bm, (cx, 0, 106.6), (cx, 0, 107.3), 0.42, 0.24, 10, GOLD, True, True)
    prism(bm, (cx, 0, 107.3), (cx, 0, 107.95), 0.24, 0.2, 10, GOLD, True, True)
    for s in (-1, 1):
        pf.beam(bm, (cx, s * 0.3, 106.9), (cx - 0.25, s * 0.95, 106.2), 0.2, mat=GOLD)
    halo = [V((cx + 0.05, 0.42 * math.cos(math.pi * i / 6), 108.04 + 0.42 * math.sin(math.pi * i / 6))) for i in range(12)]
    for i in range(12):
        pf.beam(bm, halo[i], halo[(i + 1) % 12], 0.08, mat=GOLD)
    pf.beam(bm, (cx - 0.25, -0.95, 105.2), (cx - 0.25, -0.95, 108.4), 0.09, mat=GOLD)      # her lance
    pf.cube(bm, (cx - 0.25, -0.95, 108.0), (0.08, 0.6, 0.08), mat=GOLD)


def build(mp):
    SPIRES.clear()
    glow = (1.0, 0.80, 0.55)
    M = [mat("md_marble", (0.95, 0.86, 0.70), 0.7, 0.0, glow, 0.13), mat("md_pinkmarble", (0.89, 0.66, 0.52), 0.7, 0.0, glow, 0.13),
         mat("md_greymarble", (0.70, 0.63, 0.55), 0.75, 0.0, glow, 0.10), mat("md_trim", (0.99, 0.93, 0.79), 0.65, 0.0, glow, 0.15),
         mat("md_roofslab", (0.52, 0.48, 0.43), 0.85, 0.0, glow, 0.05), mat("md_glass", (0.035, 0.045, 0.045), 0.25, 0.1, (1.0, 0.68, 0.34), 0.35),
         mat("md_bronze", (0.014, 0.011, 0.008), 0.5, 0.35), mat("md_shade", (0.22, 0.18, 0.15), 0.9, 0.0, glow, 0.05),
         mat("md_gold", (0.90, 0.58, 0.10), 0.3, 0.7, (1.0, 0.76, 0.3), 1.1), mat("md_bronzepanel", (0.045, 0.032, 0.020), 0.4, 0.5),
         mat("md_deepmarble", (0.48, 0.39, 0.30), 0.85, 0.0, glow, 0.05)]
    for name, part in (("md_front", (facade,)), ("md_nave", (nave,)), ("md_transept", (transept,)), ("md_apse", (apse,)), ("md_lantern", (tiburio,))):
        bm = bmesh.new()
        for f in part:
            f(bm)
        done(name, bm, M, BEAR, AT)
    pf.log("duomo: %d spires (the main one counted separately)" % len(SPIRES))
    # visitors on the roof terraces, as on the real roof: along both sides of the great roof and on the lower ones
    def way(u0, u1, v, z, n, w=1.4):
        pf.walk([world(u0 + (u1 - u0) * i / 4, v, z) for i in range(5)], n, w)
    for s in (-1, 1):
        way(-90, -14, s * 2.6, 46.65, 20, 2.4)
        way(-90, -26, s * 24.0, 26.25, 9, 1.4)
    way(14, 40, 2.6, 46.65, 8, 2.0)
    for i in range(46):
        u, v = -91 + i * 1.55, (1 if i % 3 else -1) * (1.2 + (i * 7 % 11) * 0.5)
        pf.stand(*world(u, v)[:2], 47.6 - 3.4 * abs(v) / 9.0, (i * 53) % 360)
    return {"height": H}
