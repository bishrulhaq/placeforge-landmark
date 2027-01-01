"""The Registan, Samarkand: the three madrasas, the square, the south platform and the Chorsu dome.
Plan positions from OpenStreetMap footprints and parts; heights from published figures and the refs/ photos (see RESEARCH.md).
Each madrasa is built in its own frame: local +y is the way its front looks (to the square), the front line is y = 0."""
import bmesh, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

SAND, SAND2, TURQ, COBALT, WHITE, GOLD, DARK, ORANGE, WOOD, PLASTER, GREEN, PAVE, PAVE2, TURQ2, BUFF, MARBLE, DOME, DOME2, GREENDK, FLAGB, TILEB, TILET, IN1, IN2 = range(24)
LIFT = 1.4                                                                   # the terrace the madrasas stand on, above the square
KEEP_OUT = [(-80, -8, 44), (-25, 95, 44), (60, 22, 44), (95, 74, 22), (-6, 5, 45), (8, -68, 20), (-18, -70, 18)]
Z = V((0, 0, 1))
rnd = random.Random(11)
#          front centre,  front bearing, width between the corner axes, depth
ULUGH = ((-39.7, -0.8), 79.2, 54.6, 82.4)
SHERDOR = ((27.0, 15.9), 258.6, 57.1, 67.0)
TILYA = ((-16.7, 58.5), 169.1, 68.7, 75.0)
MEASURES = {"ulugh_minaret": 33.15, "ulugh_width": ULUGH[2], "ulugh_depth": ULUGH[3], "ulugh_portal": 30.5 + 0.35, "sherdor_portal": 29.5 + 0.35, "tilya_depth": TILYA[3]}


# ---------------------------------------------------------------- frames: F(u, v, d) is a point u to the right, v up, d out of a surface
def plane(o, n):
    o, n = V(o), V(n).normalized()
    u = Z.cross(n)
    return lambda a, b, d=0.0: o + u * a + Z * b + n * d


def tube_frame(cx, cy, rad, lean=(0.0, 0.0), top=1.0):
    """u is the way round in metres of the base circle, v the height. rad(v) is the radius; lean = top offset at height `top`."""
    R0 = rad(0.0)

    def F(a, b, d=0.0):
        t = a / R0
        r = rad(b) + d
        return V((cx + lean[0] * b / top + r * math.cos(t), cy + lean[1] * b / top + r * math.sin(t), b))
    return F


def face(bm, pts, m, smooth=False):
    q = [bm.verts.new(p) for p in pts]
    try:
        f = bm.faces.new(q)
    except ValueError:
        return
    f.material_index, f.smooth = m, smooth


def quad(bm, F, u0, v0, u1, v1, d, m):
    face(bm, [F(u0, v0, d), F(u1, v0, d), F(u1, v1, d), F(u0, v1, d)], m)


def poly(bm, F, pts, d, m):
    face(bm, [F(a, b, d) for a, b in pts], m)


def disc(bm, F, u, v, r, d, m, n=8, turn=22.5):
    poly(bm, F, [(u + r * math.cos(math.radians(turn + 360 * i / n)), v + r * math.sin(math.radians(turn + 360 * i / n))) for i in range(n)], d, m)


def stroke(bm, F, pts, w, d, m):
    for (a, b), (c, e) in zip(pts, pts[1:]):
        dx, dy = c - a, e - b
        L = math.hypot(dx, dy) or 1.0
        px, py = -dy / L * w / 2, dx / L * w / 2
        poly(bm, F, [(a - px, b - py), (c - px, e - py), (c + px, e + py), (a + px, b + py)], d, m)


# ---------------------------------------------------------------- tile work
def banna(bm, F, u0, u1, v0, v1, cell=0.45, P=8, line=COBALT, heart=TURQ, d=0.03, region=None, cols=None, twin=None):
    """Banna'i work: thin stepped diagonal lines of glazed brick on the sand brick, in framed panels."""
    cell, P = 0.16, 8
    if cols:                                                                             # round a drum or shaft the pattern has to close on itself
        nu = P * max(1, int(round((u1 - u0) / cell / P)))
        panels = [(u0, u1, nu)]
    elif region:
        panels = [(u0, u1, max(1, int(round((u1 - u0) / cell))))]
    else:
        gap = 0.5
        n = max(1, int(math.ceil((u1 - u0) / 4.5)))
        w = (u1 - u0 - gap * (n - 1)) / n
        panels = []
        for i in range(n):
            x = u0 + i * (w + gap)
            if w > 0.9 and v1 - v0 > 0.9:
                stroke(bm, F, [(x, v0), (x + w, v0), (x + w, v1), (x, v1), (x, v0)], 0.07, d, TILEB)
                panels.append((x + 0.2, x + w - 0.2, max(1, int(round((w - 0.4) / cell)))))
        v0, v1 = v0 + 0.2, v1 - 0.2
    nv = max(1, int(round((v1 - v0) / cell)))
    for x0, x1, nu in panels:
        du, dv = (x1 - x0) / nu, (v1 - v0) / nv
        for j in range(nv):
            for i in range(nu):
                k, l = (i + j) % P, (i - j) % P
                if k == 0:
                    m = TILEB if (i + j) % (3 * P) == 0 else TILET
                elif l == 0:
                    m = TILEB if (i - j) % (3 * P) == 0 else TILET
                elif abs(k - P // 2) + abs(l - P // 2) == 0:
                    m = TILEB
                else:
                    continue
                a, b = x0 + i * du, v0 + j * dv
                if region and not region(a + du / 2, b + dv / 2):
                    continue
                quad(bm, F, a + 0.004, b + 0.004, a + du - 0.004, b + dv - 0.004, d, m)


def script(bm, F, u0, u1, v0, v1, d=0.03, bg=COBALT, ink=PLASTER, edge=TURQ, seg=2.0):
    """An inscription band: a dark field with white upright and curling strokes. A pattern, not real writing."""
    n = max(1, int(math.ceil((u1 - u0) / seg)))
    w = (u1 - u0) / n
    h = v1 - v0
    for i in range(n):
        quad(bm, F, u0 + i * w, v0, u0 + (i + 1) * w, v1, d, bg)
        for e0, e1 in ((0.0, 0.08), (0.92, 1.0)):
            quad(bm, F, u0 + i * w, v0 + h * e0, u0 + (i + 1) * w, v0 + h * e1, d + 0.02, edge)
    x = u0 + 0.15
    t = max(0.05, h * 0.055)
    while x < u1 - h * 0.35:
        s = rnd.uniform(0.35, 0.65) * h
        stroke(bm, F, [(x, v0 + h * 0.18), (x, v0 + h * rnd.uniform(0.55, 0.84))], t, d + 0.04, ink)
        y = v0 + h * rnd.uniform(0.25, 0.45)
        stroke(bm, F, [(x, y), (x + s * 0.5, y - h * 0.08), (x + s * 0.75, y + h * 0.14)], t, d + 0.045, ink if rnd.random() < 0.8 else GOLD)
        x += s


def rosettes(bm, F, u0, u1, v0, v1, region, step=1.25, d=0.04):
    """Spandrel mosaic: rosettes joined by curling stems."""
    j = 0
    v = v0 + step * 0.4
    while v < v1:
        u = u0 + step * (0.5 if j % 2 else 0.05)
        while u < u1:
            if region(u, v) and region(u + 0.35, v) and region(u - 0.35, v) and region(u, v - 0.35):
                disc(bm, F, u, v, step * 0.30, d, TURQ)
                disc(bm, F, u, v, step * 0.17, d + 0.01, WHITE, 6)
                disc(bm, F, u, v, step * 0.08, d + 0.02, GOLD, 6)
                for k in range(3):
                    a0 = rnd.uniform(0, 6.28)
                    pts = [(u + step * (0.34 + 0.07 * i) * math.cos(a0 + 0.55 * i), v + step * (0.34 + 0.07 * i) * math.sin(a0 + 0.55 * i)) for i in range(4)]
                    if all(region(a, b) for a, b in pts):
                        stroke(bm, F, pts, step * 0.05, d + 0.005 * k, (GREEN, WHITE, GOLD)[k])
            u += step
        v += step * 0.86
        j += 1


def stars(bm, F, u0, u1, v0, v1, region=None, step=1.6, d=0.04, a=TURQ, b=WHITE):
    j = 0
    v = v0 + step / 2
    while v < v1:
        u = u0 + step / 2
        i = 0
        while u < u1:
            if region is None or (region(u - step * .4, v) and region(u + step * .4, v) and region(u, v - step * .4) and region(u, v + step * .4)):
                r = step * 0.42
                disc(bm, F, u, v, r, d, a if (i + j) % 2 == 0 else b, 4, 0)
                disc(bm, F, u, v, r, d + 0.01, a if (i + j) % 2 == 0 else b, 4, 45)
                disc(bm, F, u, v, r * 0.45, d + 0.02, COBALT if (i + j) % 2 == 0 else TURQ, 8)
            u += step
            i += 1
        v += step
        j += 1


# ---------------------------------------------------------------- pointed (four-centred) arch
def arch4(a, h, n=8):
    """The right half, from the springing (a, 0) to the apex (0, h): a tight arc at the shoulder, a wide one up to the point."""
    r1 = 0.52 * a
    for phi in (62, 56, 50, 44, 38, 30, 24, 18):
        p = math.radians(phi)
        jx, jy = a - r1 + r1 * math.cos(p), r1 * math.sin(p)
        dx, dy = -math.cos(p), -math.sin(p)                       # from the joint toward the first centre
        qx, qy = jx, jy - h
        dot = dx * qx + dy * qy
        if dot < -1e-6 and jy < h:
            R = -(qx * qx + qy * qy) / (2 * dot)
            if R > r1:
                break
    c1 = (a - r1, 0.0)
    c2 = (jx + R * dx, jy + R * dy)
    pts = [(c1[0] + r1 * math.cos(p * i / n), r1 * math.sin(p * i / n)) for i in range(n + 1)]
    t0, t1 = math.atan2(jy - c2[1], jx - c2[0]), math.atan2(h - c2[1], -c2[0])
    pts += [(c2[0] + R * math.cos(t0 + (t1 - t0) * i / n), c2[1] + R * math.sin(t0 + (t1 - t0) * i / n)) for i in range(1, n + 1)]
    pts[-1] = (0.0, h)
    return pts


def arch_path(c, a, v0, spring, h, n=8):
    """The whole opening edge from the left foot over the point to the right foot."""
    R = arch4(a, h, n)
    return [(c - a, v0)] + [(c - x, spring + y) for x, y in R] + [(c + x, spring + y) for x, y in R[::-1][1:]] + [(c + a, v0)]


def arch_has(c, a, v0, spring, h):
    R = arch4(a, h, 10)

    def inside(u, v):
        x = abs(u - c)
        if x > a or v < v0:
            return False
        if v <= spring:
            return True
        y = v - spring
        for (x0, y0), (x1, y1) in zip(R, R[1:]):
            if y0 <= y <= y1:
                return x <= x0 + (x1 - x0) * (y - y0) / max(1e-6, y1 - y0)
        return False
    return inside


def front_with_arch(bm, F, u0, u1, v0, v1, c, a, spring, h, m, d=0.0, n=8):
    """A wall face from u0..u1, v0..v1 with a pointed opening down to v0."""
    if c - a - u0 > 0.01:
        quad(bm, F, u0, v0, c - a, v1, d, m)
    if u1 - c - a > 0.01:
        quad(bm, F, c + a, v0, u1, v1, d, m)
    P = arch_path(c, a, v0, spring, h, n)[1:-1]
    for (x, y), (x2, y2) in zip(P, P[1:]):
        poly(bm, F, [(x, y), (x2, y2), (x2, v1), (x, v1)], d, m)


def niche(bm, F, c, a, v0, spring, h, depth, side=SAND2, back=SAND, deco=True, door=True):
    """The inside of a pointed opening: sides, back wall, a wooden door and a lattice window with a tiled head."""
    P = arch_path(c, a, v0, spring, h, 6)
    for (x, y), (x2, y2) in zip(P, P[1:]):
        face(bm, [F(x, y, 0), F(x, y, -depth), F(x2, y2, -depth), F(x2, y2, 0)], side)
    face(bm, [F(x, y, -depth) for x, y in P[::-1]][::-1], back)
    if door:
        dw = a * 0.52
        top = v0 + (spring - v0) * 0.72
        quad(bm, F, c - dw - 0.12, v0, c + dw + 0.12, top + 0.15, -depth + 0.03, TURQ)
        quad(bm, F, c - dw, v0, c + dw, top, -depth + 0.05, DARK)
        for x in (-0.5, 0.0, 0.5):
            quad(bm, F, c + x * dw - 0.05, v0, c + x * dw + 0.05, top * 1.0 - 0.1, -depth + 0.07, WOOD)
        k = arch4(a * 0.6, h * 0.62, 5)
        y0 = top + (spring - v0) * 0.12
        pts = [(c - x, y0 + y) for x, y in k] + [(c + x, y0 + y) for x, y in k[::-1][1:]]
        if y0 + h * 0.62 < spring + h - 0.15:
            poly(bm, F, pts[::-1], -depth + 0.04, DARK)
            stroke(bm, F, pts + [pts[0]], 0.14, -depth + 0.07, TURQ)
            for x in (-0.3, 0.0, 0.3):
                stroke(bm, F, [(c + x * a, y0), (c + x * a, y0 + h * 0.62 * (0.85 - abs(x)))], 0.07, -depth + 0.06, WHITE)
    if deco:
        stroke(bm, F, arch_path(c, a + 0.02, v0, spring, h, 6), 0.18, 0.012, TURQ)


def blind_arch(bm, F, c, a, v0, spring, h, fill, frame=COBALT, d=0.05):
    P = arch_path(c, a, v0, spring, h, 6)
    poly(bm, F, P[::-1][::-1] if False else P, d, fill) if False else None
    for (x, y), (x2, y2) in zip(P[1:-1], P[2:-1]):
        poly(bm, F, [(x, v0), (x2, v0), (x2, y2), (x, y)] if x2 > x else [(x, y), (x2, y2), (x2, v0), (x, v0)], d, fill)
    stroke(bm, F, P, 0.16, d + 0.02, frame)


def wall_bay(bm, F, u0, u1, v0, v1, spring, h, depth, a=None, m=SAND, spandrel=True, door=True):
    """One bay of a two-storey range: a pointed niche in a tiled frame."""
    c = (u0 + u1) / 2
    a = a or (u1 - u0) * 0.36
    front_with_arch(bm, F, u0, u1, v0, v1, c, a, spring, h, m, 0.0, 6)
    niche(bm, F, c, a, v0, spring, h, depth, door=door)
    if spandrel:
        has = arch_has(c, a + 0.22, v0, spring, h + 0.28)
        x0, x1, y1 = c - a - 0.25, c + a + 0.25, min(v1 - 0.3, spring + h + 0.5)
        quad_r = lambda u, v: x0 < u < x1 and spring < v < y1 and not has(u, v)
        # spandrel mosaic as small squares, cobalt with turquoise and white flecks
        cs = 0.17
        for j in range(int((y1 - spring) / cs)):
            for i in range(int((x1 - x0) / cs)):
                u, v = x0 + i * cs, spring + j * cs
                if quad_r(u + cs / 2, v + cs / 2) and ((i + j) % 4 == 0 or (i - j) % 4 == 0):
                    quad(bm, F, u, v, u + cs, v + cs, 0.035, TILET if (i + j) % 4 == 0 else TILEB)
        stroke(bm, F, [(x0 - 0.15, v0), (x0 - 0.15, y1 + 0.15), (x1 + 0.15, y1 + 0.15), (x1 + 0.15, v0)], 0.16, 0.05, TURQ)
        stroke(bm, F, [(x0 - 0.34, v0), (x0 - 0.34, y1 + 0.34), (x1 + 0.34, y1 + 0.34), (x1 + 0.34, v0)], 0.1, 0.05, WHITE)


# ---------------------------------------------------------------- the portal (pishtaq) with its deep arched hall (iwan)
def iwan(bm, F, c, a, spring, h, D, vault_m=(SAND2, BUFF, COBALT, TURQ), back_deco=True, loggia=False):
    """A half-octagon recess under a faceted half dome that ends at the pointed front arch."""
    R = arch4(a, h, 10)
    plan = [(-1.0, 0.0), (-1.0, -0.55), (-0.55, -1.0), (0.55, -1.0), (1.0, -0.55), (1.0, 0.0)]
    cut = [2, 3, 5, 3, 2]
    ring = []
    for (p, q), (p2, q2), k in zip(plan, plan[1:], cut):
        ring += [(p + (p2 - p) * i / k, q + (q2 - q) * i / k) for i in range(k)]
    ring.append(plan[-1])
    def row(z, k):
        return [F(c + p * a * k, z, q * D * k) for p, q in ring]
    def band(A, B, m):
        for i in range(len(ring) - 1):
            face(bm, [A[i], A[i + 1], B[i + 1], B[i]], m)
    for z0, z1, m in ((0.0, 1.8, COBALT), (1.8, spring * 0.6, IN1), (spring * 0.6, spring, IN1)):
        band(row(z0, 1.0), row(z1, 1.0), m)

    def wide(y):                                                                          # how wide the pointed arch still is at this height
        for (x0, y0), (x1, y1) in zip(R, R[1:]):
            if y0 <= y <= y1:
                return max(0.002, (x0 + (x1 - x0) * (y - y0) / max(1e-6, y1 - y0)) / a)
        return 0.002
    N = max(3, min(7, int(round(h / 1.15))))
    for t in range(N):
        y0, y1 = h * t / N, h * (t + 1) / N
        k, kn = wide(y0), wide(y1)
        A, B = row(spring + y0, k), row(spring + y1, k)
        band(A, B, IN1)
        band(B, row(spring + y1, kn), IN2)                                               # the underside of the next step
        length = [0.0]
        for p0, p1 in zip(A, A[1:]):
            length.append(length[-1] + (p1 - p0).length)
        cells = int(length[-1] / 0.95)
        axis = F(c, spring + y0, 0)
        def at(x):
            for i in range(len(A) - 1):
                if x <= length[i + 1] or i == len(A) - 2:
                    f = (x - length[i]) / max(1e-6, length[i + 1] - length[i])
                    p = A[i].lerp(A[i + 1], min(1.0, max(0.0, f)))
                    tg = (A[i + 1] - A[i]).normalized()
                    n = Z.cross(tg)
                    if n.dot(axis - p) < 0:
                        n = -n
                    return p + n * 0.07
        H = y1 - y0
        for i in range(cells):
            w = length[-1] / cells
            x = w * (i + 0.5) + (w * 0.25 if t % 2 else -w * 0.25)
            P0, P1 = at(x - w * 0.36), at(x + w * 0.36)
            Q0, Q1, T = P0 + Z * H * 0.5, P1 + Z * H * 0.5, at(x) + Z * H * 0.96
            face(bm, [P0, P1, Q1, T, Q0], IN2)
            for e0, e1 in ((P0, Q0), (Q0, T), (T, Q1), (Q1, P1)):
                prism(bm, e0, e1, 0.055, n=4, mat=BUFF if (i + t) % 3 else TILET)
    if not back_deco:
        return
    # the back wall: a smaller arched doorway, a grille window above and tile panels on the side facets
    B = lambda u, v, d=0.0: F(u, v, -D + d)
    w = a * 0.44
    if loggia:                                                               # Tilya-Kori: two storeys of three arched cells at the back
        bw = a * 1.1 / 3
        for i in range(3):
            for v0, v1 in ((0.0, spring * 0.46), (spring * 0.5, spring * 0.96)):
                uc = c - bw + i * bw
                sp_j = v0 + (v1 - v0) * 0.58
                blind_arch(bm, B, uc, bw * 0.38, v0, sp_j, bw * 0.36, DARK, TURQ, 0.14)
                stroke(bm, B, [(uc - bw * 0.48, v0), (uc - bw * 0.48, v1), (uc + bw * 0.48, v1), (uc + bw * 0.48, v0)], 0.14, 0.12, COBALT)
                stroke(bm, B, [(uc, v0), (uc, sp_j - 0.2)], 0.1, 0.18, WOOD)
        banna(bm, B, c - a * 0.55, c + a * 0.55, 0.2, spring * 0.98, 0.3, 6, COBALT, TURQ, 0.05)
    else:
        banna(bm, B, c - a * 0.55, c + a * 0.55, 1.8, spring * 0.98, 0.42, 8, COBALT, TURQ, 0.03, region=lambda u, v: not (abs(u - c) < w * 0.75 and v < spring * 0.9), twin=TURQ)
    for s in (-1, 1):
        for (p, q), (p2, q2) in (((1.0, -0.55), (0.55, -1.0)), ((1.0, 0.0), (1.0, -0.55))):
            A0, A1 = F(c + p * s * a, 0, q * D), F(c + p2 * s * a, 0, q2 * D)
            if s < 0:
                A0, A1 = A1, A0
            L, t = (A1 - A0).length, (A1 - A0).normalized()
            G = lambda u, v, d=0.0, A0=A0, t=t, n=Z.cross(t): A0 + t * u + Z * v + n * d
            quad(bm, G, 0.1, 0.0, L - 0.1, 1.8, 0.04, MARBLE)
            banna(bm, G, 0.15, L - 0.15, 1.9, spring * 0.98, 0.42, 8, COBALT, TURQ, 0.03, twin=TURQ if s else None)
    if loggia or D < 4:                                                      # the small courtyard halls keep plain lattice
        return
    stars(bm, B, c - w - 0.5, c + w + 0.5, 0.3, spring * 0.98, region=lambda u, v: not (abs(u - c) < w * 0.72 and v < spring * 0.62), step=0.9, d=0.05)
    dh = spring * 0.40
    blind_arch(bm, B, c, w * 0.62, 0.0, dh, dh * 0.42, DARK, TURQ, 0.12)
    blind_arch(bm, B, c, w * 0.46, spring * 0.68, spring * 0.86, w * 0.5, DARK, WHITE, 0.12)
    for x in (-0.24, 0.0, 0.24):
        stroke(bm, B, [(c + x * w, spring * 0.68), (c + x * w, spring * 0.86 + w * 0.5 * (0.75 - abs(x)))], 0.09, 0.16, WOOD)
    script(bm, B, c - w, c + w, spring * 0.90 - 0.1, spring * 0.90 + 0.9, 0.08)


def portal(bm, y, W, H, a, spring, h, D, thick, style="ulugh", v0=0.0):
    loggia = style == "tilya"
    """The tall framed front. Face at y, looking +y; the block runs back `thick` metres."""
    F = plane((0, y, 0), (0, 1, 0))
    u0, u1 = -W / 2, W / 2
    front_with_arch(bm, F, u0, u1, v0, H, 0, a, spring, h, SAND, 0.0, 10)
    iwan(bm, F, 0, a, spring, h, D, loggia=loggia)
    yb = y - thick
    for s in (-1, 1):                                                                    # the sides of the block and its back
        S = plane((s * W / 2, y - thick / 2, 0), (s, 0, 0))
        quad(bm, S, -thick / 2, 0, thick / 2, H, 0.0, SAND)
        banna(bm, S, -thick / 2 + 0.6, thick / 2 - 0.6, 14.6, H - 3.2, 0.55, 8, TURQ, COBALT)
        script(bm, S, -thick / 2 + 0.3, thick / 2 - 0.3, H - 2.6, H - 0.9)
    B = plane((0, yb, 0), (0, -1, 0))
    quad(bm, B, -W / 2, 0, W / 2, H, 0.0, SAND)
    banna(bm, B, -W / 2 + 1, W / 2 - 1, 14.6, H - 2.1, 0.6, 10, COBALT, TURQ)
    box(bm, -W / 2, yb, W / 2, y, H - 0.05, H + 0.04, SAND)
    for x0, y0, x1, y1 in ((-W / 2, yb, W / 2, yb + 0.5), (-W / 2, y - 0.5, W / 2, y), (-W / 2, yb + 0.5, -W / 2 + 0.5, y - 0.5), (W / 2 - 0.5, yb + 0.5, W / 2, y - 0.5)):
        box(bm, x0, y0, x1, y1, H, H + 0.7, SAND)
        box(bm, x0 - 0.08, y0 - 0.08, x1 + 0.08, y1 + 0.08, H + 0.7, H + 0.9, IN1)
    nr = int(W / 3.2)
    for i in range(1, nr):                                                               # the ribs of the roof
        x = -W / 2 + W * i / nr
        box(bm, x - 0.18, yb + 0.5, x + 0.18, y - 0.5, H, H + 0.16, IN1)
    stroke(bm, B, [(-W / 2 + 0.35, 0), (-W / 2 + 0.35, H - 0.4), (W / 2 - 0.35, H - 0.4), (W / 2 - 0.35, 0)], 0.22, 0.04, TILEB)
    script(bm, B, -W / 2 + 0.8, W / 2 - 0.8, H - 1.6, H - 0.7, 0.05)
    # -- the face: nested borders, jamb panels, spandrels, inscription along the top
    jw = (W / 2 - a)                                                                      # room on each side of the opening
    top = H - 0.25
    for off, w, m in ((0.25, 0.28, TURQ), (0.72, 0.16, WHITE)):
        stroke(bm, F, [(u0 + off, 0), (u0 + off, top - off + 0.25), (u1 - off, top - off + 0.25), (u1 - off, 0)], w, 0.05, m)
    sp_top = spring + h + {'ulugh': 1.25, 'sherdor': 3.4, 'tilya': 2.2}[style]
    script(bm, F, u0 + 1.1, u1 - 1.1, H - 3.1, H - 1.1, 0.04)
    if H - 3.4 - sp_top > 1.4:
        stars(bm, F, u0 + 1.2, u1 - 1.2, sp_top + 0.35, H - 3.4, step=min(1.7, H - 3.4 - sp_top - 0.1), d=0.05)
    for s in (-1, 1):
        x0, x1 = sorted((s * (a + 1.15), s * (W / 2 - 1.2)))
        if x1 - x0 > 1.2:
            # tall panels on the jambs: a dado, then a stack of pointed blind arches full of lattice
            quad(bm, F, x0, 0.0, x1, 2.2, 0.07, MARBLE)
            v = 2.5
            zmax = H - 3.5
            n = 4
            hh = (zmax - v) / n
            c, aw = (x0 + x1) / 2, (x1 - x0) / 2 - 0.2
            for i in range(n):
                stroke(bm, F, [(x0, v), (x1, v), (x1, v + hh - 0.25), (x0, v + hh - 0.25), (x0, v)], 0.2, 0.05, COBALT if i % 2 else TURQ)
                sp_j, rise = v + 0.25 + (hh - 0.8) * 0.62, (hh - 0.8) * 0.38
                inside = arch_has(c, aw, v + 0.25, sp_j, rise)
                banna(bm, F, x0 + 0.1, x1 - 0.1, v + 0.25, v + hh - 0.5, 0.27, 6, COBALT if i % 2 else TURQ, TURQ if i % 2 else COBALT, 0.05, region=inside)
                stroke(bm, F, arch_path(c, aw, v + 0.25, sp_j, rise, 6), 0.16, 0.07, WHITE)
                v += hh
        sx0, sx1 = sorted((s * (a + 0.95), s * (a + 0.65)))
        stroke(bm, F, [(s * (a + 0.95), 0), (s * (a + 0.95), sp_top)], 0.34, 0.06, COBALT)
    stroke(bm, F, [(-(a + 0.95), sp_top), (a + 0.95, sp_top)], 0.34, 0.06, COBALT)
    stroke(bm, F, [(-(a + 0.95), sp_top + 0.28), (a + 0.95, sp_top + 0.28)], 0.14, 0.065, GOLD)
    # the spandrels
    has = arch_has(0, a + 0.42, 0, spring, h + 0.55)
    reg = lambda u, v: -(a + 0.7) < u < (a + 0.7) and spring - 0.3 < v < sp_top - 0.2 and not has(u, v)
    front_with_arch(bm, F, -(a + 0.8), a + 0.8, spring - 0.4, sp_top - 0.15, 0, a + 0.42, spring, h + 0.55, COBALT, 0.04, 10)
    if style == "sherdor":
        for s in (-1, 1):
            tiger(bm, F, s, a, spring, h, sp_top)
        rosettes(bm, F, -(a + 0.6), a + 0.6, spring, sp_top - 0.2, lambda u, v: reg(u, v) and not (a * 0.3 < abs(u) and v > spring + h - 2.0) and not (abs(u) < a * 0.35 and v > spring + h + 1.0), 0.95, 0.05)
    elif style == "ulugh":
        stars(bm, F, -(a + 0.6), a + 0.6, spring, sp_top - 0.15, reg, 1.3, 0.05, TURQ, WHITE)
    else:
        rosettes(bm, F, -(a + 0.6), a + 0.6, spring, sp_top - 0.15, reg, 1.15, 0.05)
    if style == "tilya" and H - 3.4 - sp_top > 0.8:                                       # the plain brick field above the mosaic
        quad(bm, F, -(a + 0.6), sp_top + 0.45, a + 0.6, min(sp_top + 2.8, H - 3.45), 0.09, BUFF)
    if style == "tilya":
        for s2 in (-1, 1):
            cu, cv = s2 * a * 0.66, spring + h * 0.80
            disc(bm, F, cu, cv, 1.05, 0.18, GOLD, 16)
            disc(bm, F, cu, cv, 0.72, 0.24, GREEN, 16)
            disc(bm, F, cu, cv, 0.36, 0.30, GOLD, 12)
    # the twisted rope moulding round the arch and on down to the ground
    P = arch_path(0, a + 0.18, 0, spring, h + 0.25, 14)
    for i, ((x, y0), (x2, y2)) in enumerate(zip(P, P[1:])):
        p, q = F(x, y0, 0.12), F(x2, y2, 0.12)
        L = (q - p).length
        n = max(1, int(L / 0.7))
        for k in range(n):
            prism(bm, p.lerp(q, k / n), p.lerp(q, (k + 1) / n), 0.28, n=6, mat=(TURQ, TURQ, COBALT, WHITE)[(i + k) % 4])


def tiger(bm, F, s, a, spring, h, sp_top):
    """The Sher-Dor mosaic as flat shapes: a striped tiger chasing a white deer, the sun with a face rising behind it."""
    k = 0.82
    cx, cy = s * a * 0.66, spring + h - 0.1
    X = lambda p, q: (cx + s * p * k, cy + q * k)          # p grows outwards (away from the middle), so the tiger faces the middle

    def P(pts, d, m):
        q = [X(p, q) for p, q in pts]
        poly(bm, F, q if s > 0 else q[::-1], d, m)
    # sun behind the haunches
    sx, sy = X(0.75, 0.95)
    for i in range(16):
        t = 2 * math.pi * i / 16
        poly(bm, F, [(sx + 1.15 * k * math.cos(t - 0.14), sy + 1.15 * k * math.sin(t - 0.14)), (sx + 1.75 * k * math.cos(t), sy + 1.75 * k * math.sin(t)), (sx + 1.15 * k * math.cos(t + 0.14), sy + 1.15 * k * math.sin(t + 0.14))], 0.07, GOLD)
    disc(bm, F, sx, sy, 1.2 * k, 0.075, GOLD, 16)
    disc(bm, F, sx, sy, 0.82 * k, 0.08, BUFF, 14)
    for q in (-0.3, 0.3):
        disc(bm, F, sx + q * k, sy + 0.18 * k, 0.11 * k, 0.085, DARK, 6)
    stroke(bm, F, [(sx - 0.25 * k, sy - 0.3 * k), (sx, sy - 0.42 * k), (sx + 0.25 * k, sy - 0.3 * k)], 0.08, 0.085, DARK)
    # tiger: body, chest, legs, head, tail, stripes
    P([(-1.6, -0.5), (-0.7, -0.85), (0.9, -0.55), (2.0, -0.7), (2.35, 0.2), (1.6, 0.75), (0.2, 0.45), (-0.9, 0.75), (-1.75, 0.35)], 0.10, ORANGE)
    P([(-2.75, 0.35), (-2.55, -0.25), (-1.9, -0.45), (-1.35, -0.1), (-1.3, 0.75), (-1.75, 1.15), (-2.45, 1.0)], 0.12, ORANGE)
    P([(-2.4, 0.95), (-2.3, 1.45), (-2.0, 1.05)], 0.121, ORANGE)
    P([(-1.75, 1.1), (-1.5, 1.5), (-1.35, 0.95)], 0.121, ORANGE)
    for leg in ([(-1.5, -0.4), (-2.5, -1.35), (-2.15, -1.55), (-1.0, -0.7)], [(-0.75, -0.75), (-1.05, -1.75), (-0.6, -1.8), (-0.2, -0.8)],
                [(1.0, -0.5), (0.75, -1.7), (1.2, -1.75), (1.6, -0.6)], [(1.8, -0.6), (2.55, -1.55), (2.9, -1.3), (2.35, 0.0)]):
        P(leg, 0.105, ORANGE)
    stroke(bm, F, [X(2.2, 0.3), X(2.9, 0.8), X(3.0, 1.6), X(2.5, 2.1), X(1.9, 2.0)], 0.22 * k, 0.11, ORANGE)
    for p in (-0.9, -0.35, 0.2, 0.75, 1.3, 1.85):
        stroke(bm, F, [X(p, 0.5), X(p + 0.15, 0.0), X(p - 0.05, -0.45)], 0.13 * k, 0.13, DARK)
    for p, q in ((-2.25, 0.55), (-1.75, 0.6)):
        disc(bm, F, *X(p, q), 0.12 * k, 0.135, DARK, 6)
    stroke(bm, F, [X(-2.65, 0.1), X(-2.2, -0.05), X(-1.85, 0.08)], 0.07, 0.135, WHITE)
    # the deer running ahead of it, low toward the point of the arch
    dx, dy = s * a * 0.2, spring + h + 1.9
    Y = lambda p, q: (dx + s * p * k * 0.62, dy + q * k * 0.62)

    def Q(pts, d, m):
        q = [Y(p, q) for p, q in pts]
        poly(bm, F, q if s > 0 else q[::-1], d, m)
    Q([(-1.0, -0.2), (0.3, -0.35), (1.2, -0.15), (1.1, 0.4), (0.0, 0.35), (-0.9, 0.4)], 0.10, WHITE)
    Q([(-1.5, 0.55), (-1.15, 0.2), (-0.7, 0.2), (-0.75, 0.6), (-1.25, 0.95), (-1.7, 0.8)], 0.11, WHITE)
    for p, q, e, f in ((-0.8, -0.2, -1.6, -0.75), (-0.4, -0.25, -0.8, -1.0), (0.9, -0.2, 1.6, -0.9), (1.1, 0.0, 2.0, -0.45)):
        stroke(bm, F, [Y(p, q), Y(e, f)], 0.14 * k, 0.11, WHITE)
    stroke(bm, F, [Y(-1.2, 0.9), Y(-1.0, 1.4), Y(-0.6, 1.55)], 0.1 * k, 0.12, GOLD)


# ---------------------------------------------------------------- minarets, domes, turrets
def minaret(bm, x, y, H, r0, r1, lean, phase=0):
    rad = lambda v: r0 + (r1 - r0) * min(1.0, v / (H - 3.2))
    F = tube_frame(x, y, rad, lean, H)
    C = 2 * math.pi * r0
    M = lambda z: (x + lean[0] * z / H, y + lean[1] * z / H)
    # the shaft
    n = 40
    zs = [0.0, 2.2, 7.5, 14.0, 21.0, H - 3.2]
    for z0, z1 in zip(zs, zs[1:]):
        for i in range(n):
            a, b = C * i / n, C * (i + 1) / n
            face(bm, [F(a, z0), F(b, z0), F(b, z1), F(a, z1)], SAND, True)
    banna(bm, F, 0, C, 5.4, H - 7.3, C / 40, 10, COBALT, TURQ, 0.04, cols=40, twin=TURQ)
    script(bm, F, 0, C, H - 6.9, H - 4.6, 0.05, seg=C / 24)
    for z, h, m, d in ((2.9, 0.25, TURQ, 0.08), (4.6, 0.35, WHITE, 0.07), (5.05, 0.3, COBALT, 0.07), (H - 7.35, 0.35, TURQ, 0.08), (H - 4.45, 0.3, WHITE, 0.08)):
        for i in range(32):
            quad(bm, F, C * i / 32, z, C * (i + 1) / 32, z + h, d, m)
    for i in range(16):
        u = C * (i + 0.5) / 16
        blind_arch(bm, F, u, C / 16 * 0.33, 3.3, 4.0, 0.45, COBALT if i % 2 else TURQ, WHITE, 0.08)
    # the corbelled head: rows of little niches stepping out, then a low cap
    cx, cy = M(H - 3.2)
    for k, (r, z) in enumerate(((r1 + 0.15, H - 4.0), (r1 + 0.35, H - 3.2), (r1 + 0.55, H - 2.4))):
        m = 24
        for i in range(m):
            a0, a1 = 360 * (i + 0.5 * (k % 2)) / m, 360 * (i + 1 + 0.5 * (k % 2)) / m
            am = (a0 + a1) / 2
            foot = V((cx, cy, z)) + pol(r - 0.35, am)
            p, q = V((cx, cy, z + 0.8)) + pol(r, a0), V((cx, cy, z + 0.8)) + pol(r, a1)
            face(bm, [foot, q, p], (TURQ, COBALT, BUFF)[(i + k) % 3])
        lathe(bm, [(r - 0.35, z), (r - 0.3, z + 0.8)], cx, cy, 24, SAND2, False)
    lathe(bm, [(r1 + 0.58, H - 1.6), (r1 + 0.66, H - 1.45), (r1 + 0.66, H - 0.85), (r1 + 0.55, H - 0.75)], cx, cy, 24, TURQ, False)
    lathe(bm, [(r1 + 0.55, H - 0.8), (r1 * 0.75, H - 0.65), (r1 * 0.7, H), (0.05, H + 0.15)], cx, cy, 24, SAND2, False)
    lathe(bm, [(r0 + 0.35, -0.05), (r0 + 0.35, 2.6), (r0 + 0.1, 2.75), (r0 - 0.05, 2.8)], x, y, 16, MARBLE, False)


def ribbed_dome(bm, cx, cy, z, R, H, ribs, m=DOME, m2=None, bulge=(0.0, 0.07, 0.095, 0.07)):
    m2 = DOME2 if m2 is None else m2
    """A bulbous melon dome: swelling out above the drum, ribbed, closing to a soft point."""
    prof = [(1.0, 0.0), (1.07, 0.07), (1.12, 0.17), (1.13, 0.27), (1.09, 0.40), (0.99, 0.54), (0.83, 0.68), (0.61, 0.81), (0.36, 0.91), (0.14, 0.975), (0.015, 1.0)]
    per = 4
    n = ribs * per
    R2 = []
    for rf, t in prof:
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n
            r = R * rf * (1 + bulge[i % per] * min(1.0, rf * 1.6))
            row.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z + H * t)))
        R2.append(row)
    for k in range(len(prof) - 1):
        A, B = R2[k], R2[k + 1]
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((A[i], A[j], B[j], B[i]))
            f.material_index, f.smooth = (m2 if i % per in (0, 3) else m), max(bulge) == 0
    lathe(bm, [(0.35, z + H - 0.25), (0.6, z + H + 0.25), (0.2, z + H + 0.75), (0.36, z + H + 1.1), (0.1, z + H + 1.45), (0.22, z + H + 1.75), (0.03, z + H + 2.4)], cx, cy, 10, GOLD)


def drum(bm, cx, cy, z0, z1, R, windows=16):
    """The tall round neck under a dome: a brick drum with an inscription, small windows and a corbelled collar."""
    F = tube_frame(cx, cy, lambda v: R)
    C = 2 * math.pi * R
    lathe(bm, [(R, z0), (R, z1)], cx, cy, 48, SAND, False)
    H = z1 - z0
    banna(bm, F, 0, C, z0 + 0.4, z0 + H * 0.42, 0.42, 8, COBALT, TURQ, 0.04, cols=int(C / 0.42 / 8) * 8)
    script(bm, F, 0, C, z0 + H * 0.52, z0 + H * 0.84, 0.05, seg=C / 32)
    for z, h, m in ((z0 + H * 0.45, 0.25, TURQ), (z0 + H * 0.87, 0.2, WHITE)):
        for i in range(48):
            quad(bm, F, C * i / 48, z, C * (i + 1) / 48, z + h, 0.07, m)
    for i in range(windows):
        u = C * (i + 0.5) / windows
        blind_arch(bm, F, u, C / windows * 0.16, z0 + H * 0.12, z0 + H * 0.28, H * 0.09, DARK, WHITE, 0.09)
    for i in range(48):
        a0, a1 = 7.5 * i, 7.5 * (i + 1)
        foot = V((cx, cy, z1 - 0.8)) + pol(R + 0.05, a0 + 3.75)
        face(bm, [foot, V((cx, cy, z1)) + pol(R * 1.06, a1), V((cx, cy, z1)) + pol(R * 1.06, a0)], COBALT if i % 2 else TURQ)
    lathe(bm, [(R * 1.06, z1), (R * 1.06, z1 + 0.4), (R * 0.98, z1 + 0.45)], cx, cy, 48, SAND2, False)


def turret(bm, x, y, H, r):
    """Tilya-Kori's slim corner tower with a little cupola."""
    F = tube_frame(x, y, lambda v: r)
    C = 2 * math.pi * r
    lathe(bm, [(r + 0.15, 0), (r + 0.15, 1.6), (r, 1.65), (r, H - 3.2)], x, y, 24, SAND, False)
    banna(bm, F, 0, C, 2.2, H - 5.2, 0.4, 7, COBALT, TURQ, 0.04, cols=28)
    script(bm, F, 0, C, H - 4.9, H - 3.7, 0.05, seg=C / 12)
    lathe(bm, [(r, H - 3.2), (r + 0.45, H - 2.4), (r + 0.45, H - 2.0), (r * 0.85, H - 1.8), (r * 0.85, H - 0.6)], x, y, 24, SAND2, False)
    for i in range(8):
        q = tube_frame(x, y, lambda v: r * 0.85)
        blind_arch(bm, q, 2 * math.pi * r * 0.85 * (i + 0.5) / 8, 0.26, H - 1.75, H - 1.15, 0.4, DARK, TURQ, 0.04)
    ribbed_dome(bm, x, y, H - 0.6, r * 0.9, r * 1.3, 12, TURQ2, TURQ2, (0.0, 0.0, 0.0, 0.0))


# ---------------------------------------------------------------- ranges round a courtyard
def range_wall(bm, F, u0, u1, H, bay=4.6, storeys=2, depth=1.3, dado=True):
    """A two-storey row of cells: pointed niches one above another."""
    n = max(1, int(round((u1 - u0) / bay)))
    w = (u1 - u0) / n
    sh = (H - 0.9) / storeys
    for i in range(n):
        for s in range(storeys):
            v0 = s * sh
            a = w * 0.34
            wall_bay(bm, F, u0 + i * w, u0 + (i + 1) * w, v0, v0 + sh, v0 + sh * 0.56, min(sh * 0.34, a * 0.95), depth, a)
    quad(bm, F, u0, storeys * sh, u1, H, 0.0, SAND)
    script(bm, F, u0, u1, H - 0.75, H - 0.15, 0.04, bg=COBALT, seg=2.5)


def court(bm, x0, x1, y0, y1, H, iwans=True):
    """Four faces looking into the courtyard from the inner rectangle x0..x1, y0..y1."""
    sides = (((0, y0, 0), (0, 1, 0), x1 - x0, x0 + x1), ((0, y1, 0), (0, -1, 0), x1 - x0, x0 + x1), ((x0, 0, 0), (1, 0, 0), y1 - y0, y0 + y1), ((x1, 0, 0), (-1, 0, 0), y1 - y0, y0 + y1))
    for (ox, oy, oz), n, L, mid in sides:
        o = (mid / 2 if ox == 0 else ox, mid / 2 if oy == 0 and ox != 0 else oy, 0)
        F = plane(o, n)
        if iwans:
            pw = min(12.0, L * 0.34)
            range_wall(bm, F, -L / 2, -pw / 2, H)
            range_wall(bm, F, pw / 2, L / 2, H)
            front_with_arch(bm, F, -pw / 2, pw / 2, 0, H + 5.0, 0, pw * 0.32, H * 0.55, pw * 0.27, SAND, 0.15, 8)
            iwan(bm, lambda a, b, d=0.0, F=F: F(a, b, d + 0.15), 0, pw * 0.32, H * 0.55, pw * 0.27, 2.6, back_deco=True)
            quad(bm, F, -pw / 2, H + 5.0, pw / 2, H + 5.25, 0.15, SAND2)
            for s in (-1, 1):
                face(bm, [F(s * pw / 2, 0, 0.15), F(s * pw / 2, H + 5.0, 0.15), F(s * pw / 2, H + 5.0, -1.2), F(s * pw / 2, 0, -1.2)][::s], SAND)
            face(bm, [F(-pw / 2, H, -1.2), F(pw / 2, H, -1.2), F(pw / 2, H + 5.0, -1.2), F(-pw / 2, H + 5.0, -1.2)][::-1], SAND)
            script(bm, F, -pw / 2 + 0.4, pw / 2 - 0.4, H + 3.4, H + 4.6, 0.19)
            stroke(bm, F, [(-pw / 2 + 0.25, 0), (-pw / 2 + 0.25, H + 4.85), (pw / 2 - 0.25, H + 4.85), (pw / 2 - 0.25, 0)], 0.25, 0.2, TURQ)
        else:
            range_wall(bm, F, -L / 2, L / 2, H)


def outer(bm, F, u0, u1, H, bays=True):
    """A plain outer flank or back: brick, sparse tile lattice, a cornice band and a row of small windows."""
    quad(bm, F, u0, 0, u1, H, 0.0, SAND)
    n = max(1, int((u1 - u0) / 6.0))
    w = (u1 - u0) / n
    for i in range(n):
        u = u0 + (i + 0.5) * w
        blind_arch(bm, F, u, 1.5, 7.2, 9.0, 1.4, DARK if bays and i % 2 else SAND2, SAND2, 0.04)
        banna(bm, F, u - w * 0.42, u + w * 0.42, 2.0, 6.4, 0.5, 8, COBALT, TURQ, 0.03)
    script(bm, F, u0 + 0.5, u1 - 0.5, H - 1.7, H - 0.6, 0.04, seg=3.0)
    quad(bm, F, u0, 0.0, u1, 2.0, 0.05, MARBLE)


def roof(bm, x0, x1, y0, y1, H):
    face(bm, [V((x0, y0, H)), V((x1, y0, H)), V((x1, y1, H)), V((x0, y1, H))], SAND2)


def coping(bm, x0, y0, x1, y1, H):
    box(bm, min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), H, H + 0.5, BUFF)


def body(bm, W, D, H, side_front, side_flank, back_h=None):
    """The block behind the front: flanks, back, roofs and the courtyard with its cells."""
    w = W / 2
    cx, cy0, cy1 = w - side_flank, -D + side_flank, -side_front
    court(bm, -cx, cx, cy0, cy1, H - 1.2)
    for s in (-1, 1):
        F = plane((s * w, -D / 2, 0), (s, 0, 0))
        outer(bm, F, -D / 2 + 1.5, D / 2 - 1.5, H)
        quad(bm, F, D / 2 - 1.5 if s < 0 else -D / 2, 0, D / 2 if s < 0 else -D / 2 + 1.5, H, 0.0, SAND)
        quad(bm, F, -D / 2 if s < 0 else D / 2 - 1.5, 0, -D / 2 + 1.5 if s < 0 else D / 2, H, 0.0, SAND)
        coping(bm, s * w - s * 0.5, -D, s * w + s * 0.1, 0.0 - 0.6, H)
    outer(bm, plane((0, -D, 0), (0, -1, 0)), -w, w, H)
    coping(bm, -w, -D - 0.1, w, -D + 0.5, H)
    roof(bm, -w, w, -D, cy0, H)
    roof(bm, -w, -cx, cy0, cy1, H)
    roof(bm, cx, w, cy0, cy1, H)
    roof(bm, -w, w, cy1, -0.8, H)
    face(bm, [V((-cx, cy0, 0.12)), V((cx, cy0, 0.12)), V((cx, cy1, 0.12)), V((-cx, cy1, 0.12))], PAVE)
    for i in range(1, 8):                                                                       # low roof domes over the cells
        for s in (-1, 1):
            y = -D + i * D / 8
            dome(bm, s * (w - side_flank / 2), y, H - 0.05, 2.0, 0.9, 12, 3, SAND2)
    for i in range(1, 6):
        dome(bm, -w + i * W / 6, -D + side_flank / 2, H - 0.05, 2.2, 1.0, 12, 3, SAND2)


# ---------------------------------------------------------------- Ulugh Beg and Sher-Dor: the two with minarets
def flank_front(bm, W, PW, H):
    """The short front walls between the portal and a minaret: one tall niche over a door, in a tiled frame."""
    F = plane((0, 0, 0), (0, 1, 0))
    for s in (-1, 1):
        u0, u1 = sorted((s * PW / 2, s * (W / 2 - 1.2)))
        # F.u runs to the viewer's right; the wall is symmetrical, so either side uses the same code
        c, a = (u0 + u1) / 2, (u1 - u0) * 0.31
        spring, h = 8.0, a * 0.75
        front_with_arch(bm, F, u0, u1, 0, H, c, a, spring, h, SAND, 0.0, 8)
        P = arch_path(c, a, 0, spring, h, 8)
        for (x, y), (x2, y2) in zip(P, P[1:]):
            face(bm, [F(x, y, 0), F(x, y, -2.4), F(x2, y2, -2.4), F(x2, y2, 0)], SAND2)
        B = lambda p, q, d=0.0: F(p, q, -2.4 + d)
        front_with_arch(bm, B, c - a, c + a, 0, spring + h, c, a * 0.62, 3.6, a * 0.5, SAND, 0.0, 6)
        niche(bm, B, c, a * 0.62, 0, 3.6, a * 0.5, 0.9, door=True)
        stars(bm, B, c - a + 0.1, c + a - 0.1, 6.0, spring, step=1.0, d=0.05)
        script(bm, B, c - a, c + a, 5.0, 5.9, 0.04)
        rosettes(bm, B, c - a, c + a, spring, spring + h, arch_has(c, a - 0.1, 0, spring, h - 0.1), 0.9, 0.05)
        stroke(bm, F, arch_path(c, a + 0.15, 0, spring, h + 0.2, 10), 0.3, 0.08, TURQ)
        top = spring + h + 1.0
        reg_has = arch_has(c, a + 0.35, 0, spring, h + 0.45)
        front_with_arch(bm, F, c - a - 0.6, c + a + 0.6, spring - 0.3, top, c, a + 0.35, spring, h + 0.45, COBALT, 0.04, 8)
        rosettes(bm, F, c - a - 0.6, c + a + 0.6, spring, top, lambda u, v: abs(u - c) < a + 0.55 and v < top - 0.1 and not reg_has(u, v), 0.85, 0.05)
        stroke(bm, F, [(c - a - 0.75, 0), (c - a - 0.75, top + 0.15), (c + a + 0.75, top + 0.15), (c + a + 0.75, 0)], 0.3, 0.05, COBALT)
        stroke(bm, F, [(c - a - 1.15, 0), (c - a - 1.15, top + 0.55), (c + a + 1.15, top + 0.55), (c + a + 1.15, 0)], 0.16, 0.05, WHITE)
        banna(bm, F, u0 + 0.15, c - a - 1.35, 2.4, H - 2.4, 0.3, 10, COBALT, TURQ)
        banna(bm, F, c + a + 1.35, u1 - 0.15, 2.4, H - 2.4, 0.3, 10, COBALT, TURQ)
        if H - top - 3.0 > 0.8:
            stars(bm, F, u0 + 0.3, u1 - 0.3, top + 0.8, H - 2.6, step=min(1.4, H - top - 3.4), d=0.05)
        script(bm, F, u0, u1, H - 2.3, H - 0.6, 0.05)
        quad(bm, F, u0, 0, c - a - 0.1, 2.2, 0.09, MARBLE)
        quad(bm, F, c + a + 0.1, 0, u1, 2.2, 0.09, MARBLE)
        coping(bm, u0, -0.8, u1, 0.15, H)
        quad(bm, plane((0, -0.8, 0), (0, -1, 0)), u0, H - 2.0, u1, H, 0.0, SAND)


def terrace(bm, W, D, front, steps_w):
    """The marble-faced terrace above the square, with a flight of steps in front of the portal."""
    box(bm, -W / 2 - 3.4, -D - 2.5, W / 2 + 3.4, front, -LIFT, -0.04, MARBLE)
    slab(bm, -W / 2 - 3.2, -D - 2.3, W / 2 + 3.2, front - 0.2, -0.02, PAVE)
    for k in range(7):
        box(bm, -steps_w / 2, front, steps_w / 2, front + 0.42 * (7 - k), -LIFT + 0.2 * k, -LIFT + 0.2 * (k + 1) - 0.005, MARBLE if k % 2 else PAVE2)
    for i in range(int((W + 6.4) / 1.6)):
        x = -W / 2 - 3.2 + 1.6 * i
        if abs(x + 0.7) > steps_w / 2 + 0.8:
            quad(bm, plane((0, front + 0.03, 0), (0, 1, 0)), -x - 1.4, -LIFT + 0.2, -x, -0.3, 0.0, PAVE2)


def twin(mp_name, spec, M, H_wall, PW, PH, arch, MH, lean, style, domes=False, back_minarets=True):
    (at, bear, W, D) = spec
    bm = bmesh.new()
    a, spring, h = arch
    portal(bm, 2.8, PW, PH, a, spring, h, 8.5, 12.0, style)
    flank_front(bm, W, PW, H_wall)
    body(bm, W, D, 12.4, 13.0, 10.0)
    quad(bm, plane((0, -13.0 - 0.0, 0), (0, -1, 0)), -W / 2, 12.0, W / 2, H_wall, 0.0, SAND)
    for s in (-1, 1):
        quad(bm, plane((s * W / 2, -6.5, 0), (s, 0, 0)), -6.5, 0, 6.5, H_wall, 0.0, SAND)
        banna(bm, plane((s * W / 2, -6.5, 0), (s, 0, 0)), -6.0, 6.0, 2.0, H_wall - 3.0, 0.45, 8, COBALT, TURQ)
        script(bm, plane((s * W / 2, -6.5, 0), (s, 0, 0)), -6.5, 6.5, H_wall - 2.3, H_wall - 0.6, 0.05)
    roof(bm, -W / 2, W / 2, -13.0, -0.8, H_wall)
    for i, (x, y) in enumerate(((-W / 2, 0.0), (W / 2, 0.0), (-W / 2, -D), (W / 2, -D))):
        if i >= 2 and not back_minarets:
            lathe(bm, [(2.2, 0), (2.0, 15.0)], x, y, 16, SAND, False)
            ribbed_dome(bm, x, y, 15.0, 1.9, 2.0, 12, SAND2)
            continue
        front = i < 2
        minaret(bm, x, y, MH if front else MH - 2.0, 2.2 if front else 1.85, 1.65 if front else 1.4, lean[i], 0 if front else 1)
    if domes:
        for s in (-1, 1):
            x, y = s * 20.5, -8.0
            box(bm, x - 4.6, y - 4.4, x + 4.6, y + 4.4, H_wall, H_wall + 1.2, SAND)
            drum(bm, x, y, H_wall + 1.2, 20.6, 3.75, 12)
            F = tube_frame(x, y, lambda v: 3.75)
            for i in range(32):                                                             # the fringe of pendants under the swelling dome
                u = 2 * math.pi * 3.75 * (i + 0.5) / 32
                face(bm, [F(u - 0.36, 22.1, 0.42), F(u, 20.9, 0.15), F(u + 0.36, 22.1, 0.42)], COBALT if i % 2 else DOME2)
            lathe(bm, [(3.75, 21.0), (4.15, 22.0)], x, y, 64, DOME2, False)
            ribbed_dome(bm, x, y, 21.9, 4.15, 8.0, 40)
    else:
        for s in (-1, 1):                                                                   # the low domes over the corner halls
            x, y = s * 20.0, -8.0
            drum(bm, x, y, H_wall, H_wall + 2.0, 3.8, 8)
            dome(bm, x, y, H_wall + 2.4, 3.8, 2.8, 24, 6, SAND2)
    terrace(bm, W, D, 7.0, 20.0)
    done(mp_name, bm, M, bear, at, LIFT)


def tilya(M):
    (at, bear, W, D) = TILYA
    bm = bmesh.new()
    PW, PH = 27.0, 26.5
    H = 13.8
    portal(bm, 2.4, PW, PH, 6.9, 12.4, 7.3, 8.0, 11.0, "tilya")
    F = plane((0, 0, 0), (0, 1, 0))
    for s in (-1, 1):                                                                       # the two wings: arched loggias in two storeys
        u0, u1 = sorted((s * PW / 2, s * (W / 2 - 1.0)))
        n = 4
        w = (u1 - u0) / n
        for i in range(n):
            for k, (v0, v1, spring, h) in enumerate(((0.0, 6.4, 3.4, 1.75), (6.4, 12.1, 9.2, 1.7))):
                wall_bay(bm, F, u0 + i * w, u0 + (i + 1) * w, v0, v1, spring, h, 2.0, w * 0.35)
        quad(bm, F, u0, 12.1, u1, H, 0.0, SAND)
        script(bm, F, u0, u1, 12.35, 13.55, 0.04)
        coping(bm, u0, -0.7, u1, 0.15, H)
        quad(bm, plane((0, -0.7, 0), (0, -1, 0)), u0, 10.5, u1, H, 0.0, SAND)
    body(bm, W, D, 10.5, 11.0, 9.0)
    for s in (-1, 1):
        x0, x1 = sorted((s * PW / 2, s * W / 2))
        roof(bm, x0, x1, -11.0, -0.7, 12.3)
        quad(bm, plane((0, -11.0, 0), (0, -1, 0)), x0, 9.0, x1, 12.3, 0.0, SAND)
        S = plane((s * W / 2, -5.5, 0), (s, 0, 0))
        quad(bm, S, -5.5, 0, 5.5, H, 0.0, SAND)
        range_wall(bm, plane((s * (W / 2 + 0.02), -5.5, 0), (s, 0, 0)), -5.0, 5.0, 12.8)
        turret(bm, s * W / 2, 0.0, 18.0, 1.75)
        turret(bm, s * W / 2, -D, 14.5, 1.3)
    # the mosque: a square hall on the west side of the court with the tall blue dome (seen to the left of the portal)
    dx, dy = 31.4 - 0.0, -38.0
    # place it where the map draws its drum (scene -56, 89.4)
    px, py = -56.2 - at[0], 89.4 - at[1]
    b = math.radians(bear)
    dx = px * math.cos(b) - py * math.sin(b)
    dy = px * math.sin(b) + py * math.cos(b)
    box(bm, dx - 8.6, dy - 8.6, dx + 8.6, dy + 8.6, 0, 15.5, SAND)
    for n, ox, oy in (((0, 1, 0), 0, 8.62), ((1, 0, 0), 8.62, 0), ((-1, 0, 0), -8.62, 0), ((0, -1, 0), 0, -8.62)):
        G = plane((dx + ox, dy + oy, 0), n)
        script(bm, G, -8.6, 8.6, 13.8, 15.1, 0.04)
        banna(bm, G, -8.0, 8.0, 11.2, 13.4, 0.42, 6, COBALT, TURQ)
    lathe(bm, [(8.2, 15.5), (7.8, 17.4)], dx, dy, 8, SAND, False, 22.5, 382.5)
    lathe(bm, [(7.8, 17.4), (5.9, 17.9)], dx, dy, 8, SAND2, False, 22.5, 382.5)
    drum(bm, dx, dy, 17.6, 24.0, 5.9, 16)
    ribbed_dome(bm, dx, dy, 24.4, 5.9, 10.0, 16, TURQ2, TURQ2, (0.0, 0.0, 0.0, 0.0))
    terrace(bm, W, D, 6.0, 24.0)
    done("rg_tilya_kori", bm, M, bear, at, LIFT)


# ---------------------------------------------------------------- the square, the platform, the gardens, the Chorsu dome
def slab(bm, x0, y0, x1, y1, z, m):
    face(bm, [V((x0, y0, z)), V((x1, y0, z)), V((x1, y1, z)), V((x0, y1, z))], m)


def sy(x, y):
    """The square's own axes: turned 11 degrees like the south faces of the buildings."""
    a = math.radians(11.0)
    return V((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), 0))


def sq(bm, x0, y0, x1, y1, z, m):
    face(bm, [sy(*p) + V((0, 0, z)) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], m)


def sbox(bm, x0, y0, x1, y1, z0, z1, m):
    loft(bm, [[sy(*p) + V((0, 0, z)) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))] for z in (z0, z1)], m)


def square(M):
    bm = bmesh.new()
    X0, X1, Y0, Y1 = -30.0, 26.0, -46.0, 47.0                                        # in the turned axes
    sq(bm, X0, Y0, X1, Y1, 0.14, PAVE)
    # pale stone laid in large fields with darker borders and diamonds
    nx, ny = 8, 13
    wx, wy = (X1 - X0) / nx, (Y1 - Y0) / ny
    for i in range(nx + 1):
        sq(bm, X0 + i * wx - 0.09, Y0, X0 + i * wx + 0.09, Y1, 0.165, PAVE2)
    for j in range(ny + 1):
        sq(bm, X0, Y0 + j * wy - 0.09, X1, Y0 + j * wy + 0.09, 0.17, PAVE2)
    for i in range(nx):
        for j in range(ny):
            cx, cy = X0 + (i + 0.5) * wx, Y0 + (j + 0.5) * wy
            r = 0.5 if (i + j) % 2 else 0.22
            face(bm, [sy(cx + p, cy + q) + V((0, 0, 0.18)) for p, q in ((-r, 0), (0, -r), (r, 0), (0, r))], PAVE2)
    # the south end: wide steps up to the viewing terrace, a parapet and lamp posts
    for k in range(8):
        y1, y0 = Y0 - 0.55 * k, Y0 - 0.55 * (k + 1)
        sbox(bm, X0 - 3, y0, X1 + 3, y1, 0.0, 0.17 * (k + 1), PAVE2 if k % 2 else PAVE)
    top, yt = 0.17 * 8, Y0 - 0.55 * 8
    for i in range(24):
        x = X0 - 3 + (X1 - X0 + 6) * (i + 0.5) / 24
        sbox(bm, x - 0.9, yt - 9.06, x + 0.9, yt - 9.0, 0.35, top - 0.35, PAVE2)
    sbox(bm, X0 - 3, yt - 9.0, X1 + 3, yt, 0.0, top, PAVE)
    for i in range(12):
        sq(bm, X0 - 3 + i * (X1 - X0 + 6) / 12 - 0.15, yt - 8.6, X0 - 3 + i * (X1 - X0 + 6) / 12 + 0.15, yt - 0.3, top + 0.02, PAVE2)
    for x in [X0 - 2.5 + i * 2.44 for i in range(int((X1 - X0 + 5) / 2.44) + 1)]:
        sbox(bm, x - 0.18, yt - 8.9, x + 0.18, yt - 8.5, top, top + 0.95, BUFF)
    sbox(bm, X0 - 3, yt - 8.95, X1 + 3, yt - 8.45, top + 0.95, top + 1.15, BUFF)
    # behind the terrace: a paved walk and lawn beds down to the street
    y1 = yt - 9.0
    sq(bm, X0 - 3, y1 - 16.0, X1 + 3, y1, 0.13, PAVE)
    for x0, x1 in ((X0 - 1, -13.0), (-8.0, 4.0), (9.0, X1 + 1)):
        sbox(bm, x0, y1 - 12.5, x1, y1 - 3.0, 0.0, 0.3, PAVE2)
        sbox(bm, x0 + 0.3, y1 - 12.2, x1 - 0.3, y1 - 3.3, 0.3, 0.36, GREEN)
        for i in range(int((x1 - x0 - 1) / 1.4)):
            p = sy(x0 + 1.0 + 1.4 * i, y1 - 4.2)
            disc(bm, lambda u, v, d=0.0, p=p: V((p.x + u, p.y + v, d)), 0, 0, 0.45, 0.38, ORANGE if i % 2 else WHITE, 6)
    sq(bm, X0 - 3, y1 - 44.0, X1 + 3, y1 - 16.0, 0.125, PAVE)
    for x0, x1 in ((X0 - 1, -13.0), (-8.0, 4.0), (9.0, X1 + 1)):
        sq(bm, x0, y1 - 41.0, x1, y1 - 18.0, 0.16, GREEN)
    # lamp posts along the sides of the square
    for x in (X0 - 1.2, X1 + 1.2):
        for y in (-40, -24, -8, 8, 24, 40):
            p = sy(x, y)
            prism(bm, p, p + V((0, 0, 4.2)), 0.13, 0.08, 8, DARK, True, True)
            prism(bm, p, p + V((0, 0, 0.5)), 0.28, 0.2, 8, DARK, True, True)
            box(bm, p.x - 0.28, p.y - 0.28, p.x + 0.28, p.y + 0.28, 4.2, 4.75, WHITE)
            prism(bm, p + V((0, 0, 4.75)), p + V((0, 0, 5.15)), 0.36, 0.04, 8, DARK, False, True)
    # low clipped hedges and flower beds at the foot of the terrace and beside the steps
    for x0, x1 in ((X0 - 17, X0 - 4), (X1 + 4, X1 + 17)):
        for k in range(4):
            y = -50 - 5.0 * k
            sbox(bm, x0, y, x1, y + 2.6, 0.0, 0.25, PAVE2)
            sbox(bm, x0 + 0.25, y + 0.25, x1 - 0.25, y + 2.35, 0.25, 0.55, GREEN)
            for i in range(int((x1 - x0) / 1.3)):
                p = sy(x0 + 0.8 + 1.3 * i, y + 1.3)
                disc(bm, lambda u, v, d=0.0, p=p: V((p.x + u, p.y + v, d)), 0, 0, 0.42, 0.57, ORANGE if (i + k) % 2 else WHITE, 6)
    # the low stone platform of the Shaybanid graves beside Sher-Dor
    box(bm, 25.5, 70.5, 33.5, 77.5, 0, 1.6, BUFF)
    for i in range(3):
        for j in range(4):
            box(bm, 26.4 + 1.9 * j, 71.3 + 2.0 * i, 27.6 + 1.9 * j, 72.2 + 2.0 * i, 1.6, 1.95, WHITE)
    done("rg_square", bm, M)


def chorsu(M):
    """The domed trading hall east of Sher-Dor: a round of brick arches, six small domes and a tall middle one."""
    bm = bmesh.new()
    cx, cy = 95.0, 74.0
    n = 18
    R = 15.5
    for i in range(n):
        a0, a1 = 360 * i / n, 360 * (i + 1) / n
        p, q = V((cx, cy, 0)) + pol(R, a0), V((cx, cy, 0)) + pol(R, a1)
        L = (q - p).length
        t = (q - p).normalized()
        nn = t.cross(Z)
        F = lambda u, v, d=0.0, p=p, t=t, nn=nn: p + t * u + Z * v + nn * d
        front_with_arch(bm, F, 0, L, 0, 6.6, L / 2, L * 0.34, 3.2, 1.9, SAND, 0.0, 6)
        niche(bm, F, L / 2, L * 0.34, 0, 3.2, 1.9, 1.0, deco=False, door=i % 3 == 0)
        quad(bm, F, 0, 5.8, L, 6.4, 0.06, BUFF)
    face(bm, [V((cx, cy, 6.6)) + pol(R, 360 * i / n) for i in range(n)], SAND2)
    for k in range(6):
        q = V((cx, cy, 0)) + pol(10.3, 60 * k + 15)
        lathe(bm, [(3.1, 6.6), (3.1, 7.4)], q.x, q.y, 20, SAND, False)
        dome(bm, q.x, q.y, 7.4, 3.1, 2.4, 20, 6, SAND2)
    lathe(bm, [(7.6, 6.6), (7.6, 9.4), (7.0, 9.8)], cx, cy, 8, SAND, False)
    lathe(bm, [(5.4, 9.6), (5.4, 13.0), (5.8, 13.3), (5.6, 13.6)], cx, cy, 24, SAND, False)
    for i in range(12):
        F = tube_frame(cx, cy, lambda v: 5.4)
        blind_arch(bm, F, 2 * math.pi * 5.4 * (i + 0.5) / 12, 0.65, 10.4, 11.7, 0.75, DARK, BUFF, 0.06)
    dome(bm, cx, cy, 13.5, 5.6, 5.6, 32, 10, SAND2)
    lathe(bm, [(0.5, 19.0), (0.7, 19.5), (0.15, 20.1), (0.03, 21.0)], cx, cy, 10, SAND2)
    done("rg_chorsu", bm, M)


def junipers_flags(M):
    """Clipped conical junipers in front of the side madrasas, and the flags beside Sher-Dor."""
    bm = bmesh.new()
    spots = []
    for (at, bear, W, D) in (ULUGH, SHERDOR):
        b = math.radians(bear)
        for lx, ly in ((-W / 2 - 1.5, 4.5), (-W / 2 + 6.0, 4.5), (W / 2 - 6.0, 4.5), (W / 2 + 1.5, 4.5)):
            spots.append((at[0] + lx * math.cos(b) + ly * math.sin(b), at[1] - lx * math.sin(b) + ly * math.cos(b)))
    for x, y in spots:
        lathe(bm, [(0.2, LIFT), (1.05, LIFT + 0.5), (1.15, LIFT + 1.5), (0.75, LIFT + 3.0), (0.05, LIFT + 4.6)], x, y, 10, GREENDK, False)
    done("rg_junipers", bm, M)
    at, bear, W, D = SHERDOR
    b = math.radians(bear)
    P = bmesh.new()
    for i, lx in enumerate((-W / 2 + 2.6, -W / 2 + 4.6, -W / 2 + 6.6)):
        ly = 5.8
        x, y = at[0] + lx * math.cos(b) + ly * math.sin(b), at[1] - lx * math.sin(b) + ly * math.cos(b)
        prism(P, (x, y, LIFT), (x, y, LIFT + 12.0), 0.09, 0.05, 8, WHITE, True, True)
        pf.flag((x, y, LIFT + 10.2), (x, y, LIFT + 11.8), 2.6, [(0.0, 0.33, 0.65), (0.8, 0.8, 0.78), (0.03, 0.30, 0.09)], sag=0.25, name="rg_flag%d" % i)
    done("rg_poles", P, M)


def trees(mp):
    """Rows of trees in the gardens beside and behind the madrasas, clear of the square."""
    r = random.Random(3)
    T = []
    for x0, x1, y0, y1, n, kinds in ((-112, -45, -112, -52, 120, (0, 1, 2)), (36, 125, -100, -30, 90, (0, 1, 4)), (-100, -76, 45, 120, 28, (2, 0)),
                                     (22, 70, 66, 140, 40, (0, 1)), (112, 132, -10, 80, 26, (2, 4)), (-150, -132, -50, 60, 36, (0, 2))):
        got = 0
        for _ in range(n * 6):
            if got >= n:
                break
            x, y = r.uniform(x0, x1), r.uniform(y0, y1)
            if any(math.hypot(x - a, y - b) < 4.5 for a, b, *_ in T) or (18 < x < 40 and 66 < y < 82) or (76 < x < 114 and 55 < y < 93):
                continue
            k = r.choice(kinds)
            T.append((x, y, 0.0, r.uniform(0.7, 1.15) * (0.7 if k == 4 else 1.0), k, r.uniform(0, 360)))
            got += 1
    mp.extra_trees = T


def build(mp):
    warm = (1.0, 0.62, 0.30)
    M = [mat("rg_brick", (0.55, 0.36, 0.18), 0.9, 0.0, warm, 0.2), mat("rg_brickshade", (0.40, 0.27, 0.15), 0.9, 0.0, warm, 0.11),
         mat("rg_turquoise", (0.10, 0.27, 0.25), 0.4, 0.0, (0.25,0.55,0.35), 0.05), mat("rg_cobalt", (0.045, 0.065, 0.12), 0.4, 0.0, (0.2,0.25,0.6), 0.035),
         mat("rg_white", (0.70, 0.66, 0.55), 0.55, 0.0, (1.0,0.75,0.45), 0.11), mat("rg_gold", (0.70, 0.43, 0.07), 0.4, 0.25, (1.0,0.68,0.22), 0.4),
         mat("rg_opening", (0.04, 0.03, 0.025), 0.8, 0.0, (1.0,0.55,0.2), 0.45), mat("rg_tiger", (0.62, 0.23, 0.035), 0.5, 0.0, warm, 0.22),
         mat("rg_wood", (0.16, 0.08, 0.035), 0.8), mat("rg_plaster", (0.62, 0.52, 0.36), 0.9),
         mat("rg_hedge", (0.05, 0.13, 0.03), 0.9), mat("rg_paving", (0.50, 0.36, 0.27), 0.85), mat("rg_pavingdark", (0.33, 0.25, 0.20), 0.85),
         mat("rg_bluebright", (0.004, 0.36, 0.46), 0.3, 0.0, (0.15,0.65,0.6), 0.13), mat("rg_buff", (0.55, 0.42, 0.25), 0.8, 0.0, warm, 0.16),
         mat("rg_marble", (0.50, 0.48, 0.43), 0.6, 0.0, warm, 0.13), mat("rg_domegreen", (0.035, 0.23, 0.19), 0.3, 0.0, (0.15,0.7,0.5), 0.12),
         mat("rg_domegreen2", (0.015, 0.11, 0.11), 0.35, 0.0, (0.15,0.6,0.5), 0.08), mat("rg_juniper", (0.022, 0.07, 0.022), 0.95), mat("rg_flagblue", (0.0, 0.2, 0.5), 0.6),
         mat("rg_tileblue", (0.075, 0.105, 0.17), 0.5, 0.0, (0.25,0.3,0.6), 0.03), mat("rg_tileturq", (0.13, 0.30, 0.27), 0.5, 0.0, (0.25,0.55,0.4), 0.04),
         mat("rg_vault", (0.27, 0.17, 0.085), 0.9, 0.0, warm, 0.13), mat("rg_vaultshade", (0.13, 0.085, 0.052), 0.9, 0.0, warm, 0.07)]
    twin("rg_ulugh_beg", ULUGH, M, 13.8, 29.0, 30.5, (8.4, 14.0, 8.6), 33.0, ((0.45, 0.25), (-0.3, 0.2), (0.0, 0.0), (0.0, 0.0)), "ulugh")
    twin("rg_sher_dor", SHERDOR, M, 14.0, 28.6, 29.5, (8.1, 13.0, 8.4), 31.0, ((0.2, 0.1), (-0.35, 0.15), (0.0, 0.0), (0.0, 0.0)), "sherdor", domes=True, back_minarets=False)
    tilya(M)
    square(M)
    chorsu(M)
    junipers_flags(M)
    trees(mp)
    return {"height": 38.2}
