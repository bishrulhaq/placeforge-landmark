"""The Great Wall of China at Mutianyu, Huairou, Beijing, for the Three.js page.

Frame: metres, +x east, +y north, +z up, origin at the pin. The wall's line and the towers' places and outlines are
OpenStreetMap's (walldata.json, (c) OpenStreetMap contributors, ODbL). Heights of the ground come from `pf terrain`
and `sharpen.py`. Facts and sources: RESEARCH.md. Everything the wall is made of starts with "gw_".

Marks: [M] published, [OSM] the map, [P] read off a photo, [E] an estimate.
"""
import bmesh, json, math, os, random
from mathutils import Vector
import pf_core as pf

V = Vector
KEEP_OUT = []

# ---- numbers --------------------------------------------------------------------------------------------------------
WALL_H = 6.0        # walkway over the ground on the ridge line; [M] "7-8 m high" with the parapet
HALF_TOP = 2.5      # half the width on top, 5 m [M] "4-5 m wide"
HALF_BASE = 3.1     # the faces lean in a little [P]
PAR_T = 0.5         # parapet thickness [P]
SILL, MERLON = 1.05, 1.8      # crenel sill and merlon top over the walkway [P] against people in cc_01
PITCH, SOLID = 2.3, 1.65      # merlon spacing and length [P] cc_01, cc_51
STEP = 0.28                   # riser of the stairs on steep ground [E]
STOREY = 5.4                  # tower wall over the walkway, to the corbel band [P] cc_01
NEAR_R = 1150.0               # merlons, loopholes and stairs in full inside this distance of the centre

# towers that carry a guard house with a tiled roof, as the photos show: the corner tower and the towers of the
# popular middle stretch [P]; which mapped tower is which was not checked tower by tower
HOUSES = ("Jingmen", "Tower 6", "Tower 14", "Tower 20")

GRANITE, BRICK, PAVE, CAP, DARK, TILE, TRIM, WOOD, STEEL, RED, CABIN, GLASS = range(12)


def mats():
    return [pf.simple_mat("gw_granite", (0.34, 0.275, 0.18), 0.9),
            pf.simple_mat("gw_brick", (0.24, 0.20, 0.145), 0.9),
            pf.simple_mat("gw_pave", (0.52, 0.47, 0.37), 0.92),
            pf.simple_mat("gw_cap", (0.22, 0.20, 0.17), 0.85),
            pf.simple_mat("gw_dark", (0.010, 0.009, 0.008), 0.7),
            pf.simple_mat("gw_tile", (0.045, 0.048, 0.052), 0.7),
            pf.simple_mat("gw_trim", (0.46, 0.41, 0.32), 0.85),
            pf.simple_mat("gw_wood", (0.16, 0.09, 0.045), 0.8),
            pf.simple_mat("gw_steel", (0.20, 0.22, 0.23), 0.4, 0.8),
            pf.simple_mat("gw_red", (0.35, 0.03, 0.02), 0.6),
            pf.simple_mat("gw_cabin", (0.62, 0.62, 0.60), 0.4),
            pf.simple_mat("gw_glass", (0.03, 0.06, 0.08), 0.15)]


def data():
    return json.load(open(os.path.join(pf.PROJECT, "walldata.json")))


# ---- geometry helpers -----------------------------------------------------------------------------------------------
def face(bm, pts, mat):
    try:
        bm.faces.new([bm.verts.new(p) for p in pts]).material_index = mat
    except ValueError:
        pass


def quad(bm, a, b, c, d, mat, out):
    """A quad whose front looks along `out`."""
    a, b, c, d = V(a), V(b), V(c), V(d)
    n = (b - a).cross(c - a) + (c - a).cross(d - a)
    face(bm, (a, b, c, d) if n.dot(V(out)) >= 0 else (d, c, b, a), mat)


def solid(bm, bot, top, mat, cap=None, base=False):
    """A block from four bottom and four top corners, both counterclockwise seen from above."""
    for i in range(4):
        j = (i + 1) % 4
        face(bm, (bot[i], bot[j], top[j], top[i]), mat)
    face(bm, top, mat if cap is None else cap)
    if base:
        face(bm, bot[::-1], mat)


class Frame:
    """A local box frame: u along, v left of it."""

    def __init__(self, cx, cy, ang):
        self.c = V((cx, cy, 0.0))
        self.u = V((math.cos(ang), math.sin(ang), 0.0))
        self.v = V((-self.u.y, self.u.x, 0.0))

    def p(self, a, b, z):
        return self.c + self.u * a + self.v * b + V((0.0, 0.0, z))

    def box(self, bm, a0, a1, b0, b1, z0, z1, mat, cap=None, base=False):
        solid(bm, [self.p(a0, b0, z0), self.p(a1, b0, z0), self.p(a1, b1, z0), self.p(a0, b1, z0)],
              [self.p(a0, b0, z1), self.p(a1, b0, z1), self.p(a1, b1, z1), self.p(a0, b1, z1)], mat, cap, base)


# ---- the line of the wall -------------------------------------------------------------------------------------------
def resample(line, step):
    pts = [V((line[0][0], line[0][1]))]
    left = step
    for a, b in zip(line, line[1:]):
        a, b = V((a[0], a[1])), V((b[0], b[1]))
        L = (b - a).length
        d = left
        while d < L:
            pts.append(a.lerp(b, d / L))
            d += step
        left = d - L
    end = V((line[-1][0], line[-1][1]))
    if (end - pts[-1]).length > step * 0.4:
        pts.append(end)
    return pts


def ease(pts, n=2):
    """Take the kinks out of the mapped line."""
    for _ in range(n):
        pts = [pts[0]] + [(pts[i - 1] + pts[i] * 2 + pts[i + 1]) / 4 for i in range(1, len(pts) - 1)] + [pts[-1]]
    return pts


def floors(pts):
    """The walkway's height at every point: the ground under it, smoothed, and WALL_H over that."""
    g = [pf.gz(p.x, p.y) for p in pts]
    n = len(g)
    z = []
    for i in range(n):
        w = [(max(0.0, 1.0 - abs(k) / 7.0), g[min(n - 1, max(0, i + k))]) for k in range(-6, 7)]
        z.append(sum(a * b for a, b in w) / sum(a for a, _ in w) + WALL_H)
    return [max(z[i], g[i] + 3.6) for i in range(n)]


def normals(pts):
    out = []
    for i, p in enumerate(pts):
        d = pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]
        d = d.normalized() if d.length > 1e-6 else V((1.0, 0.0))
        out.append(V((-d.y, d.x)))
    return out


def P3(p, n, off, z):
    return V((p.x + n.x * off, p.y + n.y * off, z))


def build_run(bm, pts, z, nrm, i0, i1, near, rng):
    """The wall from sample i0 to i1: body, walkway or stairs, parapets on both sides."""
    for i in range(i0, i1):
        a, b, na, nb = pts[i], pts[i + 1], nrm[i], nrm[i + 1]
        za, zb = z[i], z[i + 1]
        L = (b - a).length
        if L < 0.05:
            continue
        for s in (1.0, -1.0):
            out = V((na.x * s, na.y * s, 0.15))
            ga = min(pf.gz(*(a + na * s * HALF_BASE).to_tuple()), za - 3.0) - 1.4
            gb = min(pf.gz(*(b + nb * s * HALF_BASE).to_tuple()), zb - 3.0) - 1.4
            # the face: granite blocks below, brick for the last courses under the walkway
            quad(bm, P3(a, na, s * HALF_BASE, ga), P3(b, nb, s * HALF_BASE, gb), P3(b, nb, s * (HALF_TOP + 0.1), zb - 1.2), P3(a, na, s * (HALF_TOP + 0.1), za - 1.2), GRANITE, out)
            quad(bm, P3(a, na, s * (HALF_TOP + 0.1), za - 1.2), P3(b, nb, s * (HALF_TOP + 0.1), zb - 1.2), P3(b, nb, s * HALF_TOP, zb + SILL), P3(a, na, s * HALF_TOP, za + SILL), BRICK, out)
            if near:
                # a string course of long stones at walkway height
                quad(bm, P3(a, na, s * (HALF_TOP + 0.22), za - 0.12), P3(b, nb, s * (HALF_TOP + 0.22), zb - 0.12), P3(b, nb, s * (HALF_TOP + 0.22), zb + 0.1), P3(a, na, s * (HALF_TOP + 0.22), za + 0.1), TRIM, out)
                quad(bm, P3(a, na, s * (HALF_TOP + 0.22), za + 0.1), P3(b, nb, s * (HALF_TOP + 0.22), zb + 0.1), P3(b, nb, s * HALF_TOP, zb + 0.1), P3(a, na, s * HALF_TOP, za + 0.1), TRIM, (0, 0, 1))
                quad(bm, P3(a, na, s * (HALF_TOP + 0.22), za - 0.12), P3(b, nb, s * (HALF_TOP + 0.22), zb - 0.12), P3(b, nb, s * HALF_TOP, zb - 0.12), P3(a, na, s * HALF_TOP, za - 0.12), TRIM, (0, 0, -1))
            # inner face and top of the parapet's solid part
            inn = HALF_TOP - PAR_T
            quad(bm, P3(a, na, s * inn, za - 0.6), P3(b, nb, s * inn, zb - 0.6), P3(b, nb, s * inn, zb + SILL), P3(a, na, s * inn, za + SILL), BRICK, (-na.x * s, -na.y * s, 0))
            quad(bm, P3(a, na, s * inn, za + SILL), P3(b, nb, s * inn, zb + SILL), P3(b, nb, s * HALF_TOP, zb + SILL), P3(a, na, s * HALF_TOP, za + SILL), CAP, (0, 0, 1))
        # the walkway: a ramp, or stairs where it is steep
        slope = abs(zb - za) / L
        w = HALF_TOP - PAR_T
        if near and slope > 0.2:
            n = max(1, int(round(abs(zb - za) / STEP)))
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                p0, p1, m0, m1 = a.lerp(b, t0), a.lerp(b, t1), na.lerp(nb, t0), na.lerp(nb, t1)
                h = za + (zb - za) * (t1 if zb > za else t0)
                hp = za + (zb - za) * (t0 if zb > za else t1)
                quad(bm, P3(p0, m0, w, h), P3(p0, m0, -w, h), P3(p1, m1, -w, h), P3(p1, m1, w, h), PAVE, (0, 0, 1))
                pr, mr = (p0, m0) if zb > za else (p1, m1)
                d = (a - b) if zb > za else (b - a)
                quad(bm, P3(pr, mr, w, hp), P3(pr, mr, -w, hp), P3(pr, mr, -w, h), P3(pr, mr, w, h), CAP, (d.x, d.y, 0))
        else:
            quad(bm, P3(a, na, w, za), P3(a, na, -w, za), P3(b, nb, -w, zb), P3(b, nb, w, zb), PAVE, (0, 0, 1))
    # the two ends of the run
    for i, sgn in ((i0, -1.0), (i1, 1.0)):
        p, n = pts[i], nrm[i]
        g = pf.gz(p.x, p.y) - 1.4
        d = (n.y * sgn, -n.x * sgn, 0.0)
        quad(bm, P3(p, n, -HALF_BASE, g), P3(p, n, HALF_BASE, g), P3(p, n, HALF_TOP, z[i]), P3(p, n, -HALF_TOP, z[i]), GRANITE, d)
    # merlons
    cum = [0.0]
    for i in range(i0, i1):
        cum.append(cum[-1] + (pts[i + 1] - pts[i]).length)
    total = cum[-1]

    def at(s):
        for k in range(len(cum) - 1):
            if s <= cum[k + 1] or k == len(cum) - 2:
                t = (s - cum[k]) / max(1e-6, cum[k + 1] - cum[k])
                i = i0 + k
                return pts[i].lerp(pts[i + 1], t), nrm[i].lerp(nrm[i + 1], t).normalized(), z[i] + (z[i + 1] - z[i]) * t
    if total < 2.0:
        return
    pitch = PITCH if near else PITCH * 3
    solid_len = SOLID if near else SOLID * 3
    count = max(1, int(total / pitch))
    off = (total - count * pitch) / 2 + (pitch - solid_len) / 2
    for k in range(count):
        s0 = off + k * pitch
        p0, n0, z0 = at(s0)
        p1, n1, z1 = at(s0 + solid_len)
        zt = max((z0 + z1) / 2 + MERLON, max(z0, z1) + SILL + 0.3)      # stepped on a steep pitch
        for s in (1.0, -1.0):
            o, inn = s * HALF_TOP, s * (HALF_TOP - PAR_T)
            lo, hi = (o, inn) if s < 0 else (inn, o)
            bot = [P3(p0, n0, lo, z0 + SILL), P3(p1, n1, lo, z1 + SILL), P3(p1, n1, hi, z1 + SILL), P3(p0, n0, hi, z0 + SILL)]
            top = [P3(p0, n0, lo, zt), P3(p1, n1, lo, zt), P3(p1, n1, hi, zt), P3(p0, n0, hi, zt)]
            solid(bm, bot, top, BRICK)
            if near:      # the weathered coping stone on each merlon
                e = 0.07
                l2, h2 = lo - e, hi + e
                d = (p1 - p0).normalized() * e
                c = [P3(p0 - d, n0, l2, zt - 0.05), P3(p1 + d, n1, l2, zt - 0.05), P3(p1 + d, n1, h2, zt - 0.05), P3(p0 - d, n0, h2, zt - 0.05)]      # bedded into the merlon
                ridge = [P3(p0, n0, (lo + hi) / 2, zt + 0.07), P3(p1, n1, (lo + hi) / 2, zt + 0.07)]
                quad(bm, c[0], c[1], ridge[1], ridge[0], CAP, (-n0.x, -n0.y, 1))
                quad(bm, c[3], c[2], ridge[1], ridge[0], CAP, (n0.x, n0.y, 1))
                face(bm, (c[0], ridge[0], c[3]), CAP)
                face(bm, (c[2], ridge[1], c[1]), CAP)
        if near:
            # the small arched loophole under the crenel, on both outer faces [P] cc_01, cc_51
            pm, nm, zm = at(min(total, s0 + solid_len + (pitch - solid_len) / 2))
            t = V((nm.y, -nm.x))
            for s in (1.0, -1.0):
                o = s * (HALF_TOP + 0.035)
                q = [(-0.14, 0.40), (0.14, 0.40), (0.14, 0.68), (0.07, 0.80), (0.0, 0.84), (-0.07, 0.80), (-0.14, 0.68)]
                ring = [P3(pm + t * a, nm, o, zm + h) for a, h in q]
                nn = (ring[1] - ring[0]).cross(ring[2] - ring[0])
                face(bm, ring if nn.dot(V((nm.x * s, nm.y * s, 0))) > 0 else ring[::-1], DARK)
        if near and k % 5 == 2:      # a stone spout that drains the walkway [P]
            s = 1.0 if (k // 5) % 2 else -1.0
            f = Frame(p0.x, p0.y, math.atan2(n0.y * s, n0.x * s))
            f.box(bm, HALF_TOP, HALF_TOP + 0.7, -0.13, 0.13, z0 - 0.06, z0 + 0.1, TRIM, base=True)


# ---- a wall face with real arched openings --------------------------------------------------------------------------
def arch_face(bm, o, u, n, width, z0, z1, holes, mat, depth=0.55, ring=True):
    """A flat wall from o along u (width), facing n, with arched holes (centre, w, sill, spring): the reveals go
    `depth` in to a dark back, and a stone surround stands proud round each."""
    up = V((0, 0, 1))

    def p(a, z, d=0.0):
        return o + u * a + up * z - n * d

    def q(a, b, c, d_, m, out):
        quad(bm, a, b, c, d_, m, out)
    holes = sorted(holes)
    x = 0.0
    N = 8
    for cx, w, sill, spring in holes:
        a0, a1, r = cx - w / 2, cx + w / 2, w / 2
        q(p(x, z0), p(a0, z0), p(a0, z1), p(x, z1), mat, n)
        if sill > z0 + 0.01:
            q(p(a0, z0), p(a1, z0), p(a1, sill), p(a0, sill), mat, n)
            q(p(a0, sill), p(a1, sill), p(a1, sill, depth), p(a0, sill, depth), TRIM, up)
        arc = [(cx - r * math.cos(math.pi * i / N), spring + r * math.sin(math.pi * i / N)) for i in range(N + 1)]
        for (xa, za), (xb, zb) in zip(arc, arc[1:]):
            q(p(xa, za), p(xb, zb), p(xb, z1), p(xa, z1), mat, n)
            q(p(xa, za), p(xb, zb), p(xb, zb, depth), p(xa, za, depth), TRIM, V((0, 0, -1)) + u * (cx - xa))
        q(p(a0, sill), p(a0, spring), p(a0, spring, depth), p(a0, sill, depth), TRIM, u)
        q(p(a1, sill), p(a1, spring), p(a1, spring, depth), p(a1, sill, depth), TRIM, -u)
        back = [p(a0, sill, depth), p(a1, sill, depth)] + [p(xx, zz, depth) for xx, zz in reversed(arc)]
        nn = (back[1] - back[0]).cross(back[2] - back[0])
        face(bm, back if nn.dot(n) > 0 else back[::-1], DARK)
        if ring:
            outer = [(cx - (r + 0.26) * math.cos(math.pi * i / N), spring + (r + 0.26) * math.sin(math.pi * i / N)) for i in range(N + 1)]
            for i in range(N):
                q(p(arc[i][0], arc[i][1], -0.07), p(arc[i + 1][0], arc[i + 1][1], -0.07), p(outer[i + 1][0], outer[i + 1][1], -0.07), p(outer[i][0], outer[i][1], -0.07), TRIM, n)
                q(p(outer[i][0], outer[i][1], -0.07), p(outer[i + 1][0], outer[i + 1][1], -0.07), p(outer[i + 1][0], outer[i + 1][1]), p(outer[i][0], outer[i][1]), TRIM, up)
            for a, b in ((a0 - 0.26, a0), (a1, a1 + 0.26)):
                q(p(a, sill, -0.07), p(b, sill, -0.07), p(b, spring, -0.07), p(a, spring, -0.07), TRIM, n)
        x = a1
    q(p(x, z0), p(width, z0), p(width, z1), p(x, z1), mat, n)


def roof(bm, f, la, lb, z, rise):
    """A gabled roof of grey tiles, ridge along u, with curved slopes, rows of tile ribs and raised ridge ends."""
    ea, eb = la / 2 + 0.7, lb / 2 + 0.85

    def zz(t, a):         # t 0 at the ridge, 1 at the eave: a hollow curve, eaves kicked up at the ends
        return z + rise * (1 - t) ** 1.45 + 0.35 * t * t * (abs(a) / ea) ** 4
    N, M = 6, 8
    for s in (1.0, -1.0):
        for i in range(M):
            a0, a1 = -ea + 2 * ea * i / M, -ea + 2 * ea * (i + 1) / M
            for j in range(N):
                t0, t1 = j / N, (j + 1) / N
                quad(bm, f.p(a0, s * eb * t0, zz(t0, a0)), f.p(a1, s * eb * t0, zz(t0, a1)), f.p(a1, s * eb * t1, zz(t1, a1)), f.p(a0, s * eb * t1, zz(t1, a0)), TILE, (0, 0, 1))
            quad(bm, f.p(a0, s * eb, zz(1, a0) - 0.16), f.p(a1, s * eb, zz(1, a1) - 0.16), f.p(a1, s * eb, zz(1, a1)), f.p(a0, s * eb, zz(1, a0)), CAP, f.v * s)
            quad(bm, f.p(a0, s * eb, zz(1, a0) - 0.16), f.p(a1, s * eb, zz(1, a1) - 0.16), f.p(a1, s * (lb / 2 - 0.05), z - 0.12), f.p(a0, s * (lb / 2 - 0.05), z - 0.12), WOOD, (0, 0, -1))
        k = int(2 * ea / 0.55)
        for i in range(k + 1):        # tile ribs
            a = -ea + 2 * ea * i / k
            for j in range(N):
                t0, t1 = j / N, (j + 1) / N
                quad(bm, f.p(a - 0.09, s * eb * t0, zz(t0, a) + 0.08), f.p(a + 0.09, s * eb * t0, zz(t0, a) + 0.08), f.p(a + 0.09, s * eb * t1, zz(t1, a) + 0.08), f.p(a - 0.09, s * eb * t1, zz(t1, a) + 0.08), TILE, (0, 0, 1))
        # verge boards down the gable ends
        for a in (-ea, ea):
            for j in range(N):
                t0, t1 = j / N, (j + 1) / N
                quad(bm, f.p(a, s * eb * t0, zz(t0, a) - 0.22), f.p(a, s * eb * t1, zz(t1, a) - 0.22), f.p(a, s * eb * t1, zz(t1, a) + 0.14), f.p(a, s * eb * t0, zz(t0, a) + 0.14), CAP, f.u * a)
    f.box(bm, -ea, ea, -0.17, 0.17, z + rise - 0.05, z + rise + 0.34, CAP, base=True)
    for a in (-ea, ea):
        f.box(bm, a - 0.22, a + 0.22, -0.2, 0.2, z + rise + 0.25, z + rise + 0.85, CAP, base=True)
    # gable walls
    for s in (1.0, -1.0):
        a = s * (la / 2 - 0.02)
        tri = [f.p(a, -lb / 2, z - 0.1), f.p(a, lb / 2, z - 0.1), f.p(a, lb / 4, z + rise * 0.37), f.p(a, 0, z + rise - 0.1), f.p(a, -lb / 4, z + rise * 0.37)]
        face(bm, tri if s > 0 else tri[::-1], BRICK)


def parapet(bm, f, la, lb, z, sill=0.95, top=1.75):
    """A crenellated parapet round a flat roof."""
    t = 0.45
    for a0, a1, b0, b1, along in ((-la / 2, la / 2, lb / 2 - t, lb / 2, True), (-la / 2, la / 2, -lb / 2, -lb / 2 + t, True),
                                  (la / 2 - t, la / 2, -lb / 2 + t, lb / 2 - t, False), (-la / 2, -la / 2 + t, -lb / 2 + t, lb / 2 - t, False)):
        f.box(bm, a0, a1, b0, b1, z, z + sill, BRICK, CAP)
        lo, hi = (a0, a1) if along else (b0, b1)
        k = max(2, int(round((hi - lo) / 2.0)))
        w = (hi - lo) / (k * 1.45 - 0.45)
        for i in range(k):
            s = lo + i * w * 1.45
            box = (s, s + w, b0, b1) if along else (a0, a1, s, s + w)
            f.box(bm, *box, z + sill, z + top, BRICK, CAP)
            f.box(bm, box[0] - 0.07, box[1] + 0.07, box[2] - 0.07, box[3] + 0.07, z + top, z + top + 0.14, CAP, base=True)


def tower(bm, f, la, lb, floor, house, axis_doors=True, storey=STOREY):
    """A watchtower: stone plinth to the walkway, a brick storey with arched doors and windows, a band of stone
    corbels, drain holes and the crenellated roof; some carry a tiled guard house."""
    g = min(pf.gz(*f.p(a * la / 2, b * lb / 2, 0).to_2d().to_tuple()) for a in (-1, 0, 1) for b in (-1, 0, 1)) - 1.5
    bot = [f.p(-la / 2 - 0.55, -lb / 2 - 0.55, g), f.p(la / 2 + 0.55, -lb / 2 - 0.55, g), f.p(la / 2 + 0.55, lb / 2 + 0.55, g), f.p(-la / 2 - 0.55, lb / 2 + 0.55, g)]
    top = [f.p(-la / 2 - 0.1, -lb / 2 - 0.1, floor - 0.1), f.p(la / 2 + 0.1, -lb / 2 - 0.1, floor - 0.1), f.p(la / 2 + 0.1, lb / 2 + 0.1, floor - 0.1), f.p(-la / 2 - 0.1, lb / 2 + 0.1, floor - 0.1)]
    solid(bm, bot, top, GRANITE)
    f.box(bm, -la / 2 - 0.28, la / 2 + 0.28, -lb / 2 - 0.28, lb / 2 + 0.28, floor - 0.1, floor + 0.18, TRIM, base=True)
    z0, z1 = floor + 0.18, floor + storey
    for o, u, n, w, end in ((f.p(la / 2, -lb / 2, 0), f.v, f.u, lb, True), (f.p(-la / 2, lb / 2, 0), -f.v, -f.u, lb, True),
                            (f.p(la / 2, lb / 2, 0), -f.u, f.v, la, False), (f.p(-la / 2, -lb / 2, 0), f.u, -f.v, la, False)):
        holes = []
        if end and axis_doors:
            holes.append((w / 2, 1.35, z0, floor + 2.1))
            for a in (w * 0.18, w * 0.82):
                holes.append((a, 0.75, floor + 1.35, floor + 2.35))
        else:
            k = 3 if w < 10.5 else 4       # cc_51: three or four arched windows to a side
            for i in range(k):
                holes.append((w * (i + 0.5 + 0.25 * (1 - 2 * (i + 0.5) / k)) / k, 0.8, floor + 1.7, floor + 2.75))
        arch_face(bm, o, u, n, w, z0, z1, holes, BRICK)
    # corbel band: two projecting courses on a row of small blocks
    f.box(bm, -la / 2 - 0.3, la / 2 + 0.3, -lb / 2 - 0.3, lb / 2 + 0.3, z1, z1 + 0.22, TRIM, base=True)
    for side, w in ((1, la), (-1, la)):
        k = int(w / 0.5)
        for i in range(k):
            a = -w / 2 + (i + 0.25) * w / k
            f.box(bm, a, a + 0.24, side * lb / 2 - 0.02 * side - 0.02, side * lb / 2 + side * 0.2, z1 - 0.28, z1, TRIM, base=True) if side > 0 else \
                f.box(bm, a, a + 0.24, -lb / 2 - 0.2, -lb / 2 + 0.02, z1 - 0.28, z1, TRIM, base=True)
    for side in (1, -1):
        k = int(lb / 0.5)
        for i in range(k):
            b = -lb / 2 + (i + 0.25) * lb / k
            a0, a1 = (la / 2 - 0.02, la / 2 + 0.2) if side > 0 else (-la / 2 - 0.2, -la / 2 + 0.02)
            f.box(bm, a0, a1, b, b + 0.24, z1 - 0.28, z1, TRIM, base=True)
    # the storey over the band, with the row of square drain holes
    z2 = z1 + 0.22
    f.box(bm, -la / 2, la / 2, -lb / 2, lb / 2, z2, z2 + 0.85, BRICK, PAVE)
    for o, u, n, w in ((f.p(la / 2, -lb / 2, 0), f.v, f.u, lb), (f.p(-la / 2, lb / 2, 0), -f.v, -f.u, lb), (f.p(la / 2, lb / 2, 0), -f.u, f.v, la), (f.p(-la / 2, -lb / 2, 0), f.u, -f.v, la)):
        k = int(w / 1.6)
        for i in range(k):
            a = (i + 0.5) * w / k
            c = o + u * a + n * 0.03
            quad(bm, c + u * -0.14 + V((0, 0, z2 + 0.3)), c + u * 0.14 + V((0, 0, z2 + 0.3)), c + u * 0.14 + V((0, 0, z2 + 0.6)), c + u * -0.14 + V((0, 0, z2 + 0.6)), DARK, n)
    zr = z2 + 0.85
    f.box(bm, -la / 2 - 0.18, la / 2 + 0.18, -lb / 2 - 0.18, lb / 2 + 0.18, zr, zr + 0.16, TRIM, PAVE, base=True)
    parapet(bm, f, la + 0.2, lb + 0.2, zr + 0.16)
    if house:
        ha, hb, hz = la * 0.62, lb * 0.56, zr + 0.16
        h = 2.9
        for o, u, n, w, door in ((f.p(ha / 2, -hb / 2, 0), f.v, f.u, hb, False), (f.p(-ha / 2, hb / 2, 0), -f.v, -f.u, hb, False),
                                 (f.p(ha / 2, hb / 2, 0), -f.u, f.v, ha, True), (f.p(-ha / 2, -hb / 2, 0), f.u, -f.v, ha, True)):
            holes = [(w / 2, 1.1, hz, hz + 1.5)] if door else [(w / 2, 0.8, hz + 0.9, hz + 1.6)]
            arch_face(bm, o, u, n, w, hz, hz + h, holes, BRICK, depth=0.4)
        roof(bm, f, ha, hb, hz + h, 2.1)


# ---- the cable car ---------------------------------------------------------------------------------------------------
def cable_car(bm, ms, line):
    """Line and stations from the map (aerialway=cable_car). Pylon places and heights are estimates [E]."""
    top, bot = V(line[0]), V(line[1])
    d = (bot - top).normalized()
    side = V((-d.y, d.x))
    K = 12
    xy = [top.lerp(bot, i / K) for i in range(K + 1)]
    g = [pf.gz(p.x, p.y) for p in xy]
    z = [g[0] + 7.0] + [g[i] + 14.0 for i in range(1, K)] + [g[K] + 7.0]
    for _ in range(40):       # a taut rope: never below the straight run between its neighbours
        for i in range(1, K):
            z[i] = max(z[i], (z[i - 1] + z[i + 1]) / 2)
    for s in (1.0, -1.0):
        for i in range(K):
            a, b = xy[i] + side * 2.6 * s, xy[i + 1] + side * 2.6 * s
            pf.beam(bm, (a.x, a.y, z[i]), (b.x, b.y, z[i + 1]), 0.14, 0.14, STEEL)
    for i in (2, 4, 6, 8, 10):
        p = xy[i]
        pf.beam(bm, (p.x, p.y, g[i] - 2.0), (p.x, p.y, z[i] + 0.7), 0.8, 0.8, STEEL)
        pf.beam(bm, (p.x - side.x * 3.2, p.y - side.y * 3.2, z[i] + 0.5), (p.x + side.x * 3.2, p.y + side.y * 3.2, z[i] + 0.5), 0.45, 0.45, STEEL)
    for i, p in ((0, top), (K, bot)):
        f = Frame(p.x, p.y, math.atan2(d.y, d.x))
        gmin = min(pf.gz(*f.p(a, b, 0).to_2d().to_tuple()) for a in (-6, 6) for b in (-5, 5))
        f.box(bm, -6, 6, -5, 5, gmin - 1.0, g[i] + 2.5, GRANITE)
        for a in (-5.5, 5.5):
            for b in (-4.5, 4.5):
                f.box(bm, a - 0.25, a + 0.25, b - 0.25, b + 0.25, g[i] + 2.5, z[i] + 1.0, RED)
        roof(bm, f, 11.0, 9.0, z[i] + 1.0, 2.4)
    loop = [(p.x + side.x * 2.6, p.y + side.y * 2.6, z[i] - 3.0) for i, p in enumerate(xy)]
    loop += [(p.x - side.x * 2.6, p.y - side.y * 2.6, z[i] - 3.0) for i, p in reversed(list(enumerate(xy)))]
    loop.append(loop[0])
    length = sum(math.dist(a, b) for a, b in zip(loop, loop[1:]))
    cab = bmesh.new()
    c = Frame(0, 0, 0)
    c.box(cab, -1.1, 1.1, -0.9, 0.9, 0.0, 0.8, CABIN, base=True)
    c.box(cab, -1.05, 1.05, -0.86, 0.86, 0.8, 1.75, GLASS)
    c.box(cab, -1.15, 1.15, -0.95, 0.95, 1.75, 2.0, RED, base=True)
    c.box(cab, -0.08, 0.08, -0.08, 0.08, 2.0, 3.0, STEEL, base=True)
    first = pf.mesh_obj("gw_cabin00", cab, ms)
    n = 10
    for k in range(n):
        o = first if k == 0 else first.copy()
        if k:
            o.name = "gw_cabin%02d" % k
            first.users_collection[0].objects.link(o)
        pf.ride(o, loop, "loop", speed=3.0, s0=length * k / n)


# ---- build ----------------------------------------------------------------------------------------------------------
def build(mp):
    rng = random.Random(8)
    ms = mats()
    D = data()
    bm = bmesh.new()
    towers = [t for t in D["towers"]]
    lines = {}
    for name, raw in D["wall"].items():
        pts = ease(resample(raw, 2.6 if name == "main" else 5.0))
        lines[name] = (pts, floors(pts), normals(pts))
    # where each tower sits on a line, and which way it faces
    placed = []
    for t in towers:
        c = V(t["c"])
        best = min(((name, i, (p - c).length) for name, (pts, _, _) in lines.items() for i, p in enumerate(pts)), key=lambda q: q[2])
        name, i, dist = best
        if dist > 30.0:
            continue
        pts, z, nrm = lines[name]
        d = pts[min(len(pts) - 1, i + 3)] - pts[max(0, i - 3)]
        ang = math.atan2(d.y, d.x)
        la = lb = 10.0
        if t["poly"]:
            u = V((math.cos(ang), math.sin(ang)))
            v = V((-u.y, u.x))
            a = [(V(q) - c).dot(u) for q in t["poly"]]
            b = [(V(q) - c).dot(v) for q in t["poly"]]
            la, lb = max(a) - min(a), max(b) - min(b)
        la, lb = min(13.0, max(9.0, la)), min(12.0, max(8.5, lb))
        cen = c.lerp(pts[i], 0.5)
        placed.append(dict(t=t, line=name, i=i, c=cen, ang=ang, la=la, lb=lb, z=z[i]))
    # the walkway lies level through each tower
    for q in placed:
        pts, z, nrm = lines[q["line"]]
        half = q["la"] / 2
        for j, p in enumerate(pts):
            d = (p - q["c"]).length
            if d < half + 1.0:
                z[j] = q["z"]
            elif d < half + 9.0 and abs(j - q["i"]) < 14:
                k = (d - half - 1.0) / 8.0
                z[j] = q["z"] + (z[j] - q["z"]) * k
    # the wall between the towers
    for name, (pts, z, nrm) in lines.items():
        inside = [any(q["line"] == name and (p - q["c"]).length < q["la"] / 2 - 0.3 for q in placed) for p in pts]
        i = 0
        while i < len(pts) - 1:
            if inside[i] and inside[i + 1]:
                i += 1
                continue
            j = i
            near = pts[i].length < NEAR_R
            while j < len(pts) - 1 and not (inside[j] and inside[j + 1]) and (pts[j].length < NEAR_R) == near and j - i < 60:
                j += 1
            build_run(bm, pts, z, nrm, i, j, near, rng)
            i = j
    zg = None
    for q in placed:
        nm = q["t"]["name"]
        if nm.startswith("Zhengguan"):
            zg = q
            continue
        f = Frame(q["c"].x, q["c"].y, q["ang"])
        tower(bm, f, q["la"], q["lb"], q["z"], any(nm == h or nm.startswith(h + ";") for h in HOUSES))
    measures = {}
    if zg:
        # Zhengguan Pass: three towers on one terrace. [M] 37.76 m north to south, 15.1 m east to west, 14.15 m high
        pts = lines[zg["line"]][0]
        f = Frame(zg["c"].x, zg["c"].y, math.radians(100.0))
        corners = [f.p(a, b, 0) for a in (-18.88, 0, 18.88) for b in (-7.55, 7.55)]
        gmin = min(pf.gz(p.x, p.y) for p in corners)
        floor = zg["z"]
        f.box(bm, -18.88, 18.88, -7.55, 7.55, gmin - 1.5, floor, GRANITE, PAVE)
        parapet(bm, f, 37.76, 15.1, floor)
        for a, w, h in ((0.0, 9.6, 5.0), (-12.6, 8.0, 3.9), (12.6, 8.0, 3.9)):
            p = f.p(a, 0, 0)
            g = Frame(p.x, p.y, math.radians(100.0))
            tower(bm, g, w, 8.6, floor, True, storey=h)
    o = pf.mesh_obj("gw_wall", bm, ms)
    cb = bmesh.new()
    cable_car(cb, ms, D["cable"])
    pf.mesh_obj("gw_cable", cb, ms)

    # people on the wall, most on the stretch between the cable car and the corner tower [E]
    pts, z, nrm = lines["main"]
    chunk = 36
    for i in range(0, len(pts) - 1, chunk):
        run = list(range(i, min(len(pts), i + chunk + 1)))
        mid = pts[run[len(run) // 2]]
        if mid.length > 900 or len(run) < 4:
            continue
        path = []
        for j in run[::2]:
            path.append((pts[j].x, pts[j].y, z[j] + 0.02))
        busy = 16 if mid.length < 450 else 7
        pf.walk(path, people=busy, width=2.6)
    if not pf.arg("nowoods"):          # nowoods=1: leave the trees out, for a check that has to fit in memory
        forest(mp, lines, placed, D)

    main = sum(math.dist(a, b) for a, b in zip(D["wall"]["main"], D["wall"]["main"][1:]))
    measures.update(wall_top_width=2 * HALF_TOP, walkway_over_ground=WALL_H, wall_with_parapet=WALL_H + MERLON,
                    towers_modelled=len(placed), main_line_km=round(main / 1000, 2),
                    zhengguan_terrace_length=37.76, zhengguan_terrace_width=15.1)
    json.dump({"towers": [[q["t"]["name"], round(q["c"].x, 1), round(q["c"].y, 1), round(q["z"], 1), round(q["la"], 1), round(q["lb"], 1), round(math.degrees(q["ang"]))] for q in placed],
               "main": [[round(p.x, 1), round(p.y, 1), round(h, 1)] for p, h in zip(pts, z)][::4]},
              open(os.path.join(pf.PROJECT, "map", "built.json"), "w"))
    zmax = max(v.co.z for v in o.data.vertices)
    return {"height": 60.0, "measures": measures}


def forest(mp, lines, placed, D):
    """The woods on every slope: trees where nothing is mapped, kept back from the wall and small beside it."""
    rng = random.Random(3)
    cell = 20.0
    near = {}
    for name, (pts, _, _) in lines.items():
        for p in pts:
            near.setdefault((int(p.x // cell), int(p.y // cell)), []).append((p.x, p.y))
    for a, b in ((D["cable"][0], D["cable"][1]),):
        for i in range(80):
            x, y = a[0] + (b[0] - a[0]) * i / 79, a[1] + (b[1] - a[1]) * i / 79
            near.setdefault((int(x // cell), int(y // cell)), []).append((x, y))

    def dist(x, y):
        i, j = int(x // cell), int(y // cell)
        best = 99.0
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for px, py in near.get((i + di, j + dj), ()):
                    best = min(best, math.hypot(px - x, py - y))
        return best
    road = {}
    for r in mp.roads:
        q = r["p"] if isinstance(r, dict) and "p" in r else None
        if q:
            for a, b in zip(q, q[1:]):
                n = max(1, int(math.dist(a, b) / 4))
                for i in range(n + 1):
                    x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                    road[(int(x // 5), int(y // 5))] = 1
    trees = list(getattr(mp, "extra_trees", []))
    CROWN = {0: 5.2, 1: 3.5, 4: 3.3}      # crown radius of the viewer's broad, round and conifer trees at scale 1
    STRIP = HALF_BASE + 2.4              # from the middle of the wall to the nearest leaves
    keep = [(q["c"].x, q["c"].y, 27.0 if q["t"]["name"].startswith("Zheng") else 9.0) for q in placed]

    def dark(x, y):
        """Patches of pines, fixed in place: 0 to 1."""
        return (math.sin(x * 0.031 + 1.7) * math.sin(y * 0.043 + 0.4) + math.sin((x + y) * 0.017) + 2.0) / 4.0

    def plant(x, y, kind, s, smin):
        dw = dist(x, y)
        dt = min((math.hypot(cx - x, cy - y) - rt for cx, cy, rt in keep), default=99.0)
        # the crown stops short of the wall face and of the towers; a tree that would not fit grows smaller
        s = min(s, (dw - STRIP) / CROWN[kind] + 0.12, dt / CROWN[kind] + 0.12)
        if s < smin:
            return
        i5, j5 = int(x // 5), int(y // 5)
        if any((i5 + a, j5 + b) in road for a in (-1, 0, 1) for b in (-1, 0, 1)) or not mp.free(x, y):
            return
        trees.append((round(x, 1), round(y, 1), -0.3, round(s * 20) / 20, kind, round(rng.uniform(0, 6.2) * 2) / 2))      # z from the ground (the engine adds it)

    def kind_at(x, y):
        k = rng.random()
        if k < 0.07 + 0.45 * max(0.0, dark(x, y) - 0.55):
            return 4
        return 1 if k < 0.70 else 0

    # three rings round the stretch the cameras look at: closed canopy near, thinner and bigger crowns far off
    cx, cy = -130.0, 190.0
    for r0, r1, step, lo, hi in ((0.0, 420.0, 5.3, 0.72, 1.1), (420.0, 760.0, 6.7, 0.9, 1.3), (760.0, 1500.0, 10.0, 1.25, 1.7)):
        n = int(r1 / step) + 1
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                x = cx + i * step + rng.uniform(-0.38, 0.38) * step
                y = cy + j * step + rng.uniform(-0.38, 0.38) * step
                if not r0 <= math.hypot(x - cx, y - cy) < r1 or math.hypot(x, y) > 1420.0:
                    continue
                kind = kind_at(x, y)
                s = rng.uniform(lo, hi) * (0.85 if kind == 4 else 1.0)
                plant(x, y, kind, s, 0.3)
    # young growth along both sides of the wall, so no bare strip shows between the crowns and the stone
    for name, (pts, _, _) in lines.items():
        for a, b in zip(pts, pts[1:]):
            if (a.x - cx) ** 2 + (a.y - cy) ** 2 > 650.0 ** 2:
                continue
            d = b - a
            L = d.length
            if L < 0.1:
                continue
            nx, ny = -d.y / L, d.x / L
            for side in (1.0, -1.0):
                for _ in range(max(1, int(L / 2.6))):
                    t, off = rng.random(), side * rng.uniform(STRIP + 1.0, STRIP + 6.0)
                    plant(a.x + d.x * t + nx * off, a.y + d.y * t + ny * off, 1, rng.uniform(0.4, 0.65), 0.3)
    mp.extra_trees = trees
    pf.log("gw: %d trees on the hills" % len(trees))
