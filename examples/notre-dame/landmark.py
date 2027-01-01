"""Notre-Dame de Paris as it stands after the reopening of December 2024.

West front after refs/cc_55 (September 2025), spire and roofs after cc_82 and cc_85 (November 2025), chevet after cc_63
(masonry, 2010: its shape did not change). The plan (pier places, roof lines, apse) follows the OpenStreetMap 3D parts.
Local axes: +y points east to the apse (compass 115), +x points south, origin under the spire."""
import bmesh, json, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *
import pf_city

# the map tags the island's slate roofs a deep navy; on the page that reads as bright blue, so it is drawn as slate grey
_colour = pf_city.colour
pf_city.colour = lambda v: _colour("#474d57" if str(v).lower() == "#2a2e52" else v)

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "place.json")))["landmark"]
BEAR, AT = float(P.get("bearing", 115.05)), tuple(P.get("centre", (4.03, 3.55)))
SB, CB = math.sin(math.radians(BEAR)), math.cos(math.radians(BEAR))


def world(x, y):
    """Local (south, east) to map (east, north)."""
    return (AT[0] + x * CB + y * SB, AT[1] - x * SB + y * CB)


KEEP_OUT = [(*world(0, y), 29.0) for y in (-58, -30, 0, 22, 40)] + [(*world(40, 31), 17.0), (*world(36, 50), 9.0)]

STONE, SHADE, DARK, WIN, LEAD, SEAM, SPIRE, GOLD, BRONZE, DOOR, YELLOW, STEEL, HUT, TRIM, PAVE, GRASS, LOUVRE, TYMP, DEEP = range(19)


def quad(bm, pts, out, m):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.normal_update()
    if f.normal.dot(out) < 0:
        f.normal_flip()
    f.material_index = m
    return f


def solid(bm, a, b, m):
    """A closed prism between two rings of the same count."""
    ra, rb = [bm.verts.new(p) for p in a], [bm.verts.new(p) for p in b]
    n = len(ra)
    fs = [bm.faces.new((ra[i], ra[(i + 1) % n], rb[(i + 1) % n], rb[i])) for i in range(n)]
    fs += [bm.faces.new(rb), bm.faces.new(ra[::-1])]
    for f in fs:
        f.material_index = m
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def shell(bm, rings, m):
    """A closed loft with its faces turned outwards, whatever order the rings came in."""
    n = len(bm.faces)
    loft(bm, rings, m)
    bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[n:])


class F:
    """A wall's own frame: u along it (to the viewer's right), z up, d out of it."""

    def __init__(self, ox, oy, nx, ny):
        self.o, self.n = V((ox, oy, 0)), V((nx, ny, 0)).normalized()
        self.t = V((-self.n.y, self.n.x, 0))

    def p(self, u, z, d=0.0):
        return self.o + self.t * u + self.n * d + V((0, 0, z))

    def poly(self, bm, pts, d0, d1, m):
        solid(bm, [self.p(u, z, d0) for u, z in pts], [self.p(u, z, d1) for u, z in pts], m)

    def box(self, bm, u0, u1, z0, z1, d0, d1, m):
        self.poly(bm, [(u0, z0), (u1, z0), (u1, z1), (u0, z1)], d0, d1, m)

    def bar(self, bm, a, b, w, d0, d1, m):
        a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
        e = (b - a).normalized()
        s = V((-e.y, e.x, 0)) * w / 2
        self.poly(bm, [((a - s).x, (a - s).y), ((b - s).x, (b - s).y), ((b + s).x, (b + s).y), ((a + s).x, (a + s).y)], d0, d1, m)


def parch(w, rise, du):
    """Height over the springing of a pointed arch of span w, at du from its middle."""
    rise = max(rise, w / 2)
    R = (w * w / 4 + rise * rise) / w
    c = (-w / 2 + R) if du <= 0 else (w / 2 - R)
    return math.sqrt(max(0.0, R * R - (du - c) ** 2))


def arch(uc, w, zb, zs, rise):
    return (uc, w / 2, lambda du: zb, lambda du: zs + parch(w, rise, du))


def rnd_hole(uc, zc, r):
    h = lambda du: math.sqrt(max(0.0, r * r - du * du))
    return (uc, r, lambda du: zc - h(du), lambda du: zc + h(du))


def wall(bm, F_, u0, u1, z0, z1, holes, d0, d1, m=STONE, n=10, back=False):
    """A wall slab with real openings, their reveals d1 - d0 deep."""
    cur = u0
    N, T = F_.n, F_.t
    def flat(a, b, lo0, hi0, lo1, hi1):
        if max(hi0 - lo0, hi1 - lo1) < 0.01:
            return
        quad(bm, [F_.p(a, lo0, d1), F_.p(b, lo1, d1), F_.p(b, hi1, d1), F_.p(a, hi0, d1)], N, m)
        if back:
            quad(bm, [F_.p(a, lo0, d0), F_.p(b, lo1, d0), F_.p(b, hi1, d0), F_.p(a, hi0, d0)], -N, m)
    for uc, hw, lo, hi in sorted(holes, key=lambda h: h[0]):
        if uc - hw > cur + 0.005:
            flat(cur, uc - hw, z0, z1, z0, z1)
        us = [uc - hw + 2 * hw * (0.5 - 0.5 * math.cos(math.pi * i / n)) for i in range(n + 1)]
        for a, b in zip(us, us[1:]):
            la, lb, ha, hb = lo(a - uc), lo(b - uc), hi(a - uc), hi(b - uc)
            flat(a, b, z0, max(z0, la), z0, max(z0, lb))
            flat(a, b, min(z1, ha), z1, min(z1, hb), z1)
            for za, zb_, up in ((ha, hb, -1), (la, lb, 1)):
                if up > 0 and max(la, lb) <= z0 + 0.01:
                    continue
                quad(bm, [F_.p(a, za, d0), F_.p(b, zb_, d0), F_.p(b, zb_, d1), F_.p(a, za, d1)], V((0, 0, up)), m)
        for s in (-1, 1):
            a, b = lo(s * hw), hi(s * hw)
            if b - a > 0.02:
                quad(bm, [F_.p(uc + s * hw, a, d0), F_.p(uc + s * hw, b, d0), F_.p(uc + s * hw, b, d1), F_.p(uc + s * hw, a, d1)], T * -s, m)
        cur = uc + hw
    if u1 > cur + 0.005:
        flat(cur, u1, z0, z1, z0, z1)


def pane(bm, F_, h, d, m=WIN, n=10):
    """The dark glass (or door) that fills a hole, set back at depth d."""
    uc, hw, lo, hi = h
    us = [uc - hw + 2 * hw * (0.5 - 0.5 * math.cos(math.pi * i / n)) for i in range(n + 1)]
    for a, b in zip(us, us[1:]):
        quad(bm, [F_.p(a, lo(a - uc), d), F_.p(b, lo(b - uc), d), F_.p(b, hi(b - uc), d), F_.p(a, hi(a - uc), d)], F_.n, m)


def band(bm, F_, uc, w, zs, rise, thick, d0, d1, m=STONE, n=8, zb=None):
    """A pointed-arch moulding `thick` wide outside span w; with zb, its jambs go down to zb."""
    R = max(rise, w / 2)
    def pts(w_, r_):
        return [(uc + du, zs + parch(w_, r_, du)) for du in [-w_ / 2 * math.cos(math.pi * i / (2 * n)) for i in range(n + 1)]] + \
               [(uc + du, zs + parch(w_, r_, du)) for du in [w_ / 2 * math.sin(math.pi * i / (2 * n)) for i in range(1, n + 1)]]
    a, b = pts(w, R), pts(w + 2 * thick, R + thick)
    for i in range(len(a) - 1):
        F_.poly(bm, [a[i], a[i + 1], b[i + 1], b[i]], d0, d1, m)
    if zb is not None:
        for s in (-1, 1):
            u = sorted((uc + s * w / 2, uc + s * (w / 2 + thick)))
            F_.box(bm, u[0], u[1], zb, zs, d0, d1, m)


def ring(bm, F_, uc, zc, r0, r1, d0, d1, m=STONE, n=28):
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        F_.poly(bm, [(uc + r0 * math.cos(a), zc + r0 * math.sin(a)), (uc + r1 * math.cos(a), zc + r1 * math.sin(a)),
                     (uc + r1 * math.cos(b), zc + r1 * math.sin(b)), (uc + r0 * math.cos(b), zc + r0 * math.sin(b))], d0, d1, m)


def rose(bm, F_, uc, zc, r, d, petals=12, m=TRIM):
    """Glass disc with its stone tracery: rim, spokes, two rings of little arches."""
    pane(bm, F_, rnd_hole(uc, zc, r), d - 0.25, WIN, 24)
    ring(bm, F_, uc, zc, r * 0.93, r * 1.02, d - 0.15, d + 0.2, m)
    ring(bm, F_, uc, zc, r * 0.44, r * 0.50, d - 0.15, d + 0.1, m)
    ring(bm, F_, uc, zc, r * 0.12, r * 0.17, d - 0.15, d + 0.12, m, 16)
    for k, r0, r1 in ((petals, 0.17, 0.46), (petals * 2, 0.49, 0.80)):
        for i in range(k):
            a = 2 * math.pi * (i + 0.5) / k
            F_.bar(bm, (uc + r * r0 * math.cos(a), zc + r * r0 * math.sin(a)), (uc + r * r1 * math.cos(a), zc + r * r1 * math.sin(a)), max(0.13, r * 0.028), d - 0.12, d + 0.08, m)
            pr = math.pi * r * r1 / k                                                       # the petal's round head
            cu, cz = uc + r * r1 * math.cos(a + math.pi / k), zc + r * r1 * math.sin(a + math.pi / k)
            for j in range(4):
                b0, b1 = a + math.pi / k - math.pi / 2 + math.pi * j / 4, a + math.pi / k - math.pi / 2 + math.pi * (j + 1) / 4
                F_.bar(bm, (cu + pr * math.cos(b0), cz + pr * math.sin(b0)), (cu + pr * math.cos(b1), cz + pr * math.sin(b1)), max(0.1, r * 0.022), d - 0.12, d + 0.06, m)


def window(bm, F_, uc, w, zb, zs, rise, d, lights=2, glass=True):
    """Tracery in an opening: mullions, sub-arches and an oculus."""
    if glass:
        pane(bm, F_, arch(uc, w, zb, zs, rise), d)
    lw = w / lights
    for i in range(1, lights):
        F_.box(bm, uc - w / 2 + lw * i - 0.09, uc - w / 2 + lw * i + 0.09, zb, zs + lw * 0.5, d, d + 0.18, TRIM)
    for i in range(lights):
        band(bm, F_, uc - w / 2 + lw * (i + 0.5), lw - 0.18, zs - lw * 0.35, lw * 0.6, 0.12, d, d + 0.16, TRIM, 3)
    zc, r = zs + rise * 0.42, min(w * 0.23, rise * 0.34)
    ring(bm, F_, uc, zc, r * 0.8, r, d, d + 0.18, TRIM, 12)


def rail(bm, F_, u0, u1, z, h, d0, d1, step=0.55, m=STONE):
    """An openwork stone parapet: base, posts, coping."""
    F_.box(bm, u0, u1, z, z + h * 0.18, d0, d1, m)
    F_.box(bm, u0, u1, z + h * 0.84, z + h, d0 - 0.06, d1 + 0.06, m)
    k = max(1, int((u1 - u0) / step))
    for i in range(k + 1):
        u = u0 + (u1 - u0) * i / k
        F_.box(bm, u - 0.08, u + 0.08, z + h * 0.18, z + h * 0.84, d0 + 0.05, d1 - 0.05, m)


def gable(bm, F_, uc, w, z0, z1, d0, d1, m=STONE, rim=True):
    F_.poly(bm, [(uc - w / 2, z0), (uc + w / 2, z0), (uc, z1)], d0, d1, m)
    if rim:
        for s in (-1, 1):
            F_.bar(bm, (uc + s * w / 2, z0), (uc, z1), 0.28, d0, d1 + 0.15, TRIM)
        F_.box(bm, uc - 0.12, uc + 0.12, z1 - 0.1, z1 + 0.9, (d0 + d1) / 2 - 0.12, (d0 + d1) / 2 + 0.12, TRIM)


def pinnacle(bm, x, y, z0, h, r, m=STONE):
    """A square shaft, four little gables' cap and a spike with knobs."""
    sh = h * 0.42
    box(bm, x - r, y - r, x + r, y + r, z0, z0 + sh, m)
    box(bm, x - r * 1.25, y - r * 1.25, x + r * 1.25, y + r * 1.25, z0 + sh, z0 + sh + 0.22, TRIM)
    loft(bm, [rect(x, y, r * 1.7, r * 1.7, z0 + sh + 0.2), rect(x, y, 0.08, 0.08, z0 + h)], m)
    for k in (0.3, 0.55, 0.78):
        s = r * 1.7 * (1 - k) + 0.22
        box(bm, x - s / 2, y - 0.06, x + s / 2, y + 0.06, z0 + sh + (h - sh) * k, z0 + sh + (h - sh) * k + 0.12, TRIM)
        box(bm, x - 0.06, y - s / 2, x + 0.06, y + s / 2, z0 + sh + (h - sh) * k, z0 + sh + (h - sh) * k + 0.12, TRIM)


def bx(bm, xs, y0, y1, z0, z1, m=0):
    """A box between two x's given in either order."""
    box(bm, min(xs), y0, max(xs), y1, z0, z1, m)


def figure(bm, x, y, z, h, m, nx=0.0, ny=0.0):
    """A small upright statue: robe, shoulders, head."""
    prism(bm, (x, y, z), (x, y, z + h * 0.55), h * 0.15, h * 0.11, 6, m, True, True)
    prism(bm, (x, y, z + h * 0.55), (x, y, z + h * 0.80), h * 0.11, h * 0.13, 6, m, True, True)
    prism(bm, (x, y, z + h * 0.82), (x, y, z + h), h * 0.085, h * 0.065, 6, m, True, True)


# ------------------------------------------------------------------------------------------------------------ west front
def west(bm):
    W = F(0.0, -68.4, 0.0, -1.0)                                   # u = x (south to the viewer's right), d = out to the west
    back = -2.7
    portals = ((-14.7, 10.4, 5.6, 7.8, True), (0.0, 12.8, 6.6, 9.2, False), (14.7, 10.0, 6.3, 8.2, False))   # centre, span, springing, rise, gable
    holes = [arch(u, w, 0.0, zs, r) for u, w, zs, r, _ in portals]
    wall(bm, W, -23.8, 23.8, 0.0, 16.4, holes, back, 0.0)
    for u, w, zs, r, gab in portals:
        band(bm, W, u, w, zs, r, 0.3, -0.05, 0.32, TRIM, 10, 0.0)          # the outer hood mould
        for k in range(5):                                          # five continuous mouldings, each half a metre deeper
            wk, rk = w - 1.1 * k - 1.1, r - 0.55 * (k + 1)
            band(bm, W, u, wk, zs, rk, 0.56, -0.5 * (k + 1) - 0.05, -0.5 * k - 0.05, STONE, 10, 0.0)
            band(bm, W, u, wk + 0.62, zs, rk + 0.31, 0.2, -0.5 * k - 0.09, -0.5 * k - 0.025, SHADE, 10, 0.0)  # the shadow line between two mouldings
            band(bm, W, u, wk, zs, rk, 0.17, -0.5 * k - 0.12, -0.5 * k + 0.13, TRIM, 10, 0.0)          # the roll on its inner edge
            for s_ in (-1, 1):                                       # capitals where the arch springs
                W.box(bm, u + s_ * (wk / 2 + 0.2) - 0.26, u + s_ * (wk / 2 + 0.2) + 0.26, zs - 0.3, zs + 0.06, -0.5 * k - 0.15, -0.5 * k + 0.17, TRIM)
        wi = w - 5.5
        inner = arch(u, wi, 0.0, zs, r - 2.75)
        pane(bm, W, inner, back + 0.06, TYMP)                       # the tympanum in soft low relief over the two doors
        top = zs + parch(wi, r - 2.75, 0.0)
        for z, n_, h in ((zs - 0.05, 7, 1.05), (zs + 1.3, 5, 1.0), (zs + 2.6, 1, 1.5)):
            hw = max(0.5, wi / 2 - (0.05 if z < zs + 1 else 0.6 if z < zs + 2 else 1.5))
            if z + 0.6 > top:
                continue
            W.box(bm, u - hw, u + hw, z, z + 0.14, back + 0.05, back + 0.24, STONE)
            step_ = 2 * hw / n_ if n_ > 1 else 1.2
            for i in range(n_):
                cu = u - hw + step_ * (i + 0.5) if n_ > 1 else u
                hh, ww = min(h, top - z - 0.2), min(0.52, step_ * 0.72)
                if abs(cu - u) + ww / 2 > wi / 2 - 0.1:
                    continue
                W.poly(bm, [(cu - ww / 2, z + 0.14), (cu + ww / 2, z + 0.14), (cu + ww * 0.36, z + hh * 0.72), (cu, z + hh), (cu - ww * 0.36, z + hh * 0.72)],
                       back + 0.05, back + 0.17, STONE)
        for s_ in (-1, 1):                                           # the doors and their ironwork
            d0, d1 = sorted((u + s_ * 0.3, u + s_ * (wi / 2 - 0.08)))
            W.box(bm, d0, d1, 0.0, 5.0, back + 0.05, back + 0.14, DOOR)
            mu, hw = (d0 + d1) / 2, (d1 - d0) / 2
            for z in (0.9, 2.5, 4.1):
                W.box(bm, d0 + 0.08, d1 - 0.08, z - 0.05, z + 0.05, back + 0.13, back + 0.18, DARK)
                for t in (-0.5, 0.5):
                    ring(bm, W, mu + t * hw, z, 0.24, 0.31, back + 0.13, back + 0.17, DARK, 10)
        W.box(bm, u - 0.3, u + 0.3, 0.0, zs - 0.1, back + 0.05, back + 0.45, STONE)          # the middle pier
        W.box(bm, u - wi / 2, u + wi / 2, 5.0, zs, back + 0.05, back + 0.2, STONE)           # the lintel
        for s_ in (-1, 1):                                           # slim jamb shafts under the mouldings
            for i in range(5):
                q = W.p(u + s_ * (w / 2 - 0.55 * i - 0.78), 0, -0.5 * i + 0.06)
                prism(bm, q + V((0, 0, 1.6)), q + V((0, 0, zs - 0.28)), 0.12, 0.11, 8, TRIM, True, True)
            W.box(bm, *sorted((u + s_ * (wi / 2), u + s_ * (w / 2 - 0.1))), 0.0, 1.6, -2.6, -0.55, SHADE)
        if gab:
            W.bar(bm, (u - w / 2 - 0.4, zs + 3.2), (u, 15.9), 0.4, 0.0, 0.35, TRIM)
            W.bar(bm, (u + w / 2 + 0.4, zs + 3.2), (u, 15.9), 0.4, 0.0, 0.35, TRIM)
    # ---- the gallery of kings: 28 worn upright figures between slim shafts
    W.box(bm, -23.8, 23.8, 16.4, 16.9, -0.4, 0.55, TRIM)
    W.box(bm, -23.8, 23.8, 16.9, 21.0, -2.7, -0.75, DEEP)
    step = 45.4 / 28
    for i in range(29):
        u = -22.7 + step * i
        W.box(bm, u - 0.13, u + 0.13, 16.9, 20.3, -0.75, 0.42, TRIM)
    for i in range(28):
        u = -22.7 + step * (i + 0.5)
        q = W.p(u, 0, 0.08)
        figure(bm, q.x, q.y, 16.9, 3.25, TRIM)
        band(bm, W, u, step - 0.5, 20.1, 0.65, 0.22, -0.7, 0.45, TRIM, 3)
    W.box(bm, -23.8, 23.8, 21.0, 21.6, -2.7, 0.5, STONE)
    rail(bm, W, -23.6, 23.6, 21.6, 1.9, 0.45, 0.85, 0.62)          # the balustrade over the kings
    W.box(bm, -23.8, 23.8, 21.2, 21.65, 0.4, 0.95, TRIM)
    # ---- the rose and the paired windows
    R = rnd_hole(0.0, 27.7, 6.3)
    side = []
    for s in (-1, 1):
        for k in (-1, 1):
            side.append(arch(s * 15.2 + k * 2.4, 3.4, 22.6, 27.0, 2.7))
    wall(bm, W, -23.8, 23.8, 21.6, 35.6, [R] + side, -2.2, 0.0, n=16)
    wall(bm, W, -23.8, 23.8, 35.6, 36.4, [], -1.4, 0.35)
    for k, r in enumerate((6.3, 5.85, 5.4)):
        ring(bm, W, 0.0, 27.7, r - 0.45, r + 0.02, -0.5 * (k + 1) - 0.12, -0.5 * k - 0.04, TRIM if k % 2 == 0 else STONE, 40)
    rose(bm, W, 0.0, 27.7, 4.75, -1.7, 12)
    band(bm, W, 0.0, 13.6, 27.7, 7.5, 0.4, 0.0, 0.3, TRIM, 14)
    for du in (-1.3, 0.0, 1.3):                                      # the Virgin and two angels before the rose
        q = W.p(du, 0, -0.2)
        figure(bm, q.x, q.y, 22.6, 3.3 if du == 0 else 2.8, TRIM)
    for s in (-1, 1):
        u = s * 15.2
        for k in (-1, 1):
            h = arch(u + k * 2.4, 3.4, 22.6, 27.0, 2.7)
            window(bm, W, u + k * 2.4, 3.4, 22.6, 27.0, 2.7, -2.0, 2)
            for j in (1, 2):                                         # stepped orders round each light
                band(bm, W, u + k * 2.4, 3.4 - 0.34 * j, 27.0, 2.7 - 0.17 * j, 0.19, -0.6 * j - 0.25, -0.6 * j + 0.1, TRIM if j == 1 else STONE, 8, 22.6)
            band(bm, W, u + k * 2.4, 3.4, 27.0, 2.7, 0.4, 0.0, 0.25, TRIM, 6, 22.6)
        band(bm, W, u, 10.8, 26.6, 7.2, 0.4, 0.0, 0.3, TRIM, 12)
        rose(bm, W, u, 31.4, 1.75, 0.15, 8)
        q = W.p(u, 0, 0.2)
        figure(bm, q.x, q.y, 23.4, 2.5, TRIM)
    # ---- the open gallery of slim columns
    gal = []
    step = 1.32
    for u0, u1 in ((-21.9, -9.3), (-6.6, 6.6), (9.3, 21.9)):
        k = int(round((u1 - u0) / step))
        s = (u1 - u0) / k
        gal.append((u0, u1, k, s))
    holes = []
    for u0, u1, k, s in gal:
        for i in range(k):
            holes.append(arch(u0 + s * (i + 0.5), s - 0.2, 36.9, 43.2, 1.25))
    wall(bm, W, -23.6, 23.6, 36.4, 45.6, holes, -0.55, -0.15, n=4, back=True)
    for s_ in (-1, 1):                                              # shadow behind the gallery on the towers; the middle is open to the sky
        W.box(bm, *sorted((s_ * 9.3, s_ * 21.9)), 36.4, 45.4, -2.68, -2.55, DEEP)
    for u0, u1, k, s in gal:
        for i in range(k + 1):
            p0 = W.p(u0 + s * i, 36.4, 0.4)
            prism(bm, p0, p0 + V((0, 0, 6.7)), 0.11, 0.1, 6, TRIM, True, True)
            W.box(bm, u0 + s * i - 0.2, u0 + s * i + 0.2, 36.4, 36.75, 0.2, 0.6, TRIM)
            W.box(bm, u0 + s * i - 0.2, u0 + s * i + 0.2, 43.05, 43.4, -0.2, 0.6, TRIM)
        for i in range(k):
            u = u0 + s * (i + 0.5)
            band(bm, W, u, s - 0.36, 43.2, 1.25, 0.18, 0.22, 0.52, TRIM, 5)
            ring(bm, W, u, 44.9, 0.26, 0.45, -0.2, 0.0, TRIM, 8)
        for i in range(k + 1):
            u = u0 + s * i
            p0 = W.p(u, 36.4, -0.1)
            prism(bm, p0, p0 + V((0, 0, 7.0)), 0.14, 0.13, 6, TRIM, True, True)
            W.box(bm, u - 0.22, u + 0.22, 43.0, 43.35, -0.5, 0.1, TRIM)
    W.box(bm, -23.8, 23.8, 45.6, 46.3, -1.2, 0.55, TRIM)
    rail(bm, W, -23.6, 23.6, 46.3, 1.5, 0.1, 0.45, 0.6)
    for i in range(-23, 24, 4):                                      # gargoyle stubs under the cornice
        W.box(bm, i - 0.15, i + 0.15, 45.7, 46.1, 0.4, 1.3, SHADE)
    # ---- the four great buttresses, stepped back as they rise
    for u in (-23.4, -7.9, 7.9, 23.4):
        for z0, z1, d, w in ((0, 16.4, 1.4, 2.7), (16.4, 23.2, 0.0, 2.55), (23.2, 36.4, 1.3, 2.4), (36.4, 46.3, 1.0, 2.2)):
            W.box(bm, u - w / 2, u + w / 2, z0, z1, 0.0, d, STONE)
            W.box(bm, u - w / 2 - 0.1, u + w / 2 + 0.1, z1 - 0.25, z1 + 0.05, -0.05, d + 0.12, TRIM)
        gable(bm, W, u, 2.6, 30.0, 33.0, 0.0, 0.95)
        gable(bm, W, u, 2.5, 16.5, 18.6, 0.0, 1.15)
        q = W.p(u, 0, 1.55)
        if abs(u) > 1:
            W.box(bm, u - 0.75, u + 0.75, 5.2, 5.7, 1.3, 1.9, TRIM)
            figure(bm, q.x, q.y, 5.7, 3.4, TRIM)
            gable(bm, W, u, 1.5, 9.4, 11.4, 1.3, 1.75)
    # ---- the block behind the front: sides and back of the two lower towers
    for s in (-1, 1):
        S = F(s * 23.6, -59.9, s, 0.0)
        hs = [arch(0.0, 4.6, 24.0, 29.5, 3.4), arch(-2.3, 2.4, 38.0, 42.5, 2.0), arch(2.3, 2.4, 38.0, 42.5, 2.0), arch(0.0, 4.0, 4.0, 10.0, 3.0)]
        wall(bm, S, -8.5, 8.5, 0.0, 16.4, [hs[3]], -0.8, 0.0)
        wall(bm, S, -8.5, 8.5, 16.4, 36.4, [hs[0]], -0.8, 0.0)
        wall(bm, S, -8.5, 8.5, 36.4, 46.3, hs[1:3], -0.8, 0.0)
        for h in hs:
            pane(bm, S, h, -0.75)
        window(bm, S, 0.0, 4.6, 24.0, 29.5, 3.4, -0.7, 2, False)
        for z in (16.4, 36.4, 45.9):
            S.box(bm, -8.6, 8.6, z, z + 0.4, -0.1, 0.4, TRIM)
        rail(bm, S, -8.4, 8.4, 46.3, 1.5, 0.05, 0.35)
        for u in (-8.4, 8.4):
            S.box(bm, u - 0.7, u + 0.7, 0.0, 45.9, 0.0, 0.7, STONE)
        bx(bm, (s * 5.4, s * 22.8), -65.7, -51.6, 0.0, 46.0, STONE)
    box(bm, -5.4, -65.7, 5.4, -52.4, 0.0, 33.0, STONE)
    box(bm, -5.4, -65.7, 5.4, -52.4, 33.0, 33.4, LEAD)
    # the back wall of the gallery between the towers shows sky: only the gable of the nave roof stands behind it
    # ---- the two towers
    for s in (-1, 1):
        cx, cy, hx, hy = s * 14.5, -60.0, 8.3, 8.0
        for nx, ny, hw, half in ((0, -1, hx, hy), (0, 1, hx, hy), (1, 0, hy, hx), (-1, 0, hy, hx)):
            T = F(cx + nx * half, cy + ny * half, nx, ny)
            hs = [arch(k * 2.55, 2.9, 47.6, 59.2, 3.0) for k in (-1, 1)]
            wall(bm, T, -hw + 0.4, hw - 0.4, 46.3, 66.2, hs, -1.3, 0.0, n=12)
            for h, k in zip(hs, (-1, 1)):
                u = k * 2.55
                pane(bm, T, h, -1.25, DARK)
                for z in range(48, 61):                              # the slats of the belfry louvres
                    if z % 2 == 0:
                        T.box(bm, u - 1.45, u + 1.45, z, z + 0.55, -1.2, -0.75, LOUVRE)
                T.box(bm, u - 0.1, u + 0.1, 47.6, 60.0, -0.9, -0.6, TRIM)
                for j in range(2):
                    band(bm, T, u, 2.9 + 0.76 * j, 59.2, 3.0 + 0.38 * j, 0.36, 0.0, 0.5 - 0.2 * j, TRIM if j == 0 else STONE, 7, 47.6 if j == 0 else None)
                gable(bm, T, u, 4.4, 62.6, 65.4, 0.0, 0.22, STONE, False)
                T.bar(bm, (u - 2.2, 62.6), (u, 65.6), 0.22, 0.2, 0.5, TRIM)
                T.bar(bm, (u + 2.2, 62.6), (u, 65.6), 0.22, 0.2, 0.5, TRIM)
            for u in (-hw + 1.5, 0.0, hw - 1.5):                     # the slim shafts between and beside the openings
                for du in (-0.28, 0.28):
                    p0 = T.p(u + du * (1 if u == 0 else 1.6), 46.3, 0.22)
                    prism(bm, p0, p0 + V((0, 0, 19.0)), 0.17, 0.15, 6, TRIM, True, True)
            T.box(bm, -hw - 0.2, hw + 0.2, 65.9, 67.2, -0.3, 0.6, TRIM)
            for i in range(int(2 * hw / 1.0)):
                T.box(bm, -hw + 0.5 + i, -hw + 0.85 + i, 65.45, 65.9, 0.0, 0.5, STONE)
            rail(bm, T, -hw + 0.2, hw - 0.2, 67.2, 1.8, 0.0, 0.3, 0.55)
        for a in (-1, 1):                                            # the corner buttresses with their rows of crockets
            for b in (-1, 1):
                x, y = cx + a * (hx - 0.45), cy + b * (hy - 0.45)
                box(bm, x - 0.95, y - 0.95, x + 0.95, y + 0.95, 46.3, 66.2, STONE)
                box(bm, x - 0.7, y - 0.7, x + 0.7, y + 0.7, 66.2, 68.6, STONE)
                for z in range(48, 66):
                    prism(bm, (x + a * 1.08, y + b * 1.08, z), (x + a * 1.08, y + b * 1.08, z + 0.35), 0.2, n=4, mat=TRIM, cap=True)
                for z in (52.0, 58.5, 64.0):
                    box(bm, x - 1.08, y - 1.08, x + 1.08, y + 1.08, z, z + 0.3, TRIM)
                pinnacle(bm, x, y, 68.6, 2.6 if not (a == s and b == -1) else 1.0, 0.38)
        box(bm, cx - hx + 1.3, cy - hy + 1.3, cx + hx - 1.3, cy + hy - 1.3, 46.3, 47.4, SHADE)
        box(bm, cx - hx + 0.5, cy - hy + 0.5, cx + hx - 0.5, cy + hy - 0.5, 65.8, 66.6, LEAD)
        # the cap of the stair turret at the outer front corner
        x, y = cx + s * (hx - 1.6), cy - hy + 1.6
        lathe(bm, [(1.35, 66.5), (1.35, 68.5), (1.55, 68.65), (1.55, 69.0)], x, y, 8, STONE, False)
        lathe(bm, [(1.6, 68.95), (0.1, 72.0)], x, y, 8, TRIM, False)


# ------------------------------------------------------------------------------------------------- nave, choir and apse
APSE_Y = 41.0
NAVE_PIERS = [-49.0, -42.7, -36.7, -31.0, -25.4, -19.9, -14.4]
NAVE_ENDS = [-51.6, -45.8, -39.7, -33.8, -28.2, -22.6, -17.1, -7.4]
CHOIR_PIERS = [15.0, 20.3, 25.8, 31.4, 36.6]
CHOIR_ENDS = [7.4, 12.4, 17.7, 23.0, 28.6, 34.0, 41.0]


def bay(bm, p0, p1, z0, z1, win, gab=None, par=True, depth=0.6):
    """One bay of wall from p0 to p1 (left to right seen from outside) with a traceried window."""
    p0, p1 = V((p0[0], p0[1], 0)), V((p1[0], p1[1], 0))
    d = p1 - p0
    L = d.length
    n = V((d.y, -d.x, 0)).normalized()
    mid = (p0 + p1) / 2
    B = F(mid.x, mid.y, n.x, n.y)
    w, zb, zs, rise, lights = win
    w = min(w, L - 0.7)
    wall(bm, B, -L / 2, L / 2, z0, z1, [arch(0.0, w, zb, zs, rise)], -depth, 0.0)
    window(bm, B, 0.0, w, zb, zs, rise, -depth + 0.05, lights)
    band(bm, B, 0.0, w, zs, rise, 0.3, 0.0, 0.2, TRIM, 6)
    B.box(bm, -L / 2, L / 2, z1 - 0.35, z1 + 0.15, -0.2, 0.45, TRIM)
    if par:
        rail(bm, B, -L / 2 + 0.1, L / 2 - 0.1, z1 + 0.15, 1.15, 0.05, 0.3, 0.7)
    if gab:
        gable(bm, B, 0.0, gab[0], gab[1], gab[2], -0.15, 0.25)
        ring(bm, B, 0.0, gab[1] + (gab[2] - gab[1]) * 0.36, 0.35, 0.55, 0.2, 0.34, TRIM, 10)
    return B


def flyer(bm, c, r0, r1, z_foot, z_low1, z_top0, z_top1, th=0.6):
    """An arched strut in the vertical plane from the pier (radius r0) up to the wall (r1). c(r, z) gives a point."""
    n = 12
    def lo(t):
        return z_foot + (z_low1 - z_foot) * math.sin(t * math.pi / 2)
    def hi(t):
        return z_top0 + (z_top1 - z_top0) * t
    for i in range(n):
        a, b = i / n, (i + 1) / n
        ra, rb = r0 + (r1 - r0) * a, r0 + (r1 - r0) * b
        pts = [(ra, lo(a)), (rb, lo(b)), (rb, hi(b)), (ra, hi(a))]
        solid(bm, [c(r, z, -th / 2) for r, z in pts], [c(r, z, th / 2) for r, z in pts], STONE)
        pts = [(ra, hi(a)), (rb, hi(b)), (rb, hi(b) + 0.3), (ra, hi(a) + 0.3)]
        solid(bm, [c(r, z, -th / 2 - 0.14) for r, z in pts], [c(r, z, th / 2 + 0.14) for r, z in pts], TRIM)


def buttress(bm, c, outer=23.2):
    """The pier, its pinnacle and the two tiers of flying struts in one radial plane. c(radius, z, sideways)."""
    def blk(r0, r1, z0, z1, h, m=STONE):
        solid(bm, [c(r, z, -h) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))], [c(r, z, h) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))], m)
    blk(outer - 2.4, outer + 0.5, 0.0, 11.8, 0.75)
    blk(outer - 2.4, outer - 0.1, 11.8, 17.5, 0.65)
    blk(outer - 2.2, outer - 0.6, 17.5, 21.5, 0.55)
    for z, r1, h in ((11.8, outer + 0.65, 0.9), (17.5, outer + 0.05, 0.8), (21.5, outer - 0.45, 0.7)):
        blk(outer - 2.5, r1, z - 0.2, z + 0.1, h, TRIM)
    p = c(outer - 1.4, 21.5, 0)
    pinnacle(bm, p.x, p.y, 21.5, 7.0, 0.5)
    blk(13.9, 15.3, 21.0, 25.4, 0.45)                                # the middle pier on the gallery wall
    p = c(14.6, 25.4, 0)
    pinnacle(bm, p.x, p.y, 25.4, 3.8, 0.34)
    flyer(bm, c, outer - 2.0, 7.2, 16.0, 29.6, 21.0, 31.6, 0.55)     # the long high flyer
    flyer(bm, c, outer - 2.2, 14.8, 11.5, 20.6, 15.2, 22.4, 0.5)     # the low one to the gallery


def nave(bm):
    for s in (-1, 1):
        for ends, piers in ((NAVE_ENDS, NAVE_PIERS), (CHOIR_ENDS, CHOIR_PIERS)):
            for a, b in zip(ends, ends[1:]):
                def run(x):
                    return ((s * x, a), (s * x, b)) if s > 0 else ((s * x, b), (s * x, a))
                bay(bm, *run(7.2), 22.0, 33.0, (4.3, 24.6, 28.6, 2.9, 2))
                bay(bm, *run(14.4), 10.5, 21.6, (3.9, 13.4, 17.4, 2.7, 2), None, True, 0.5)
                bay(bm, *run(22.6), 0.0, 10.8, (4.2, 2.2, 6.4, 3.0, 4), (min(5.0, b - a - 0.4), 10.8, 15.2), True, 0.7)
            for y in piers:
                c = lambda r, z, w, s=s, y=y: V((s * r, y + w, z))
                buttress(bm, c)
        for a, b in ((NAVE_ENDS[0], -7.4), (7.4, APSE_Y)):
            bx(bm, (s * 14.2, s * 21.9), a, b, 10.2, 10.9, LEAD)      # chapel roofs
            shell(bm, [[V((s * 13.9, y, 21.5)), V((s * 7.0, y, 24.2)), V((s * 7.0, y, 21.0)), V((s * 13.9, y, 21.0))] for y in (a, b)], LEAD)
            bx(bm, (s * 6.4, s * 6.6), a, b, 10.0, 33.0, SHADE)      # the dark behind the windows
            bx(bm, (s * 13.5, s * 13.7), a, b, 0.0, 21.0, SHADE)
            bx(bm, (s * 21.4, s * 21.6), a, b, 0.0, 10.2, SHADE)
    # ---- the apse: chapels, gallery and high wall as half polygons round (0, APSE_Y)
    def arc(r, k):
        return [(r * math.cos(math.pi * i / k), APSE_Y + r * math.sin(math.pi * i / k)) for i in range(k + 1)]
    for r, z0, z1, k, win, gab, dp in ((7.2, 22.0, 33.0, 5, (3.4, 24.0, 28.6, 3.0, 2), None, 0.6), (14.4, 10.5, 21.6, 9, (3.6, 13.4, 17.4, 2.6, 2), (4.4, 21.6, 24.6), 0.5),
                                       (22.6, 0.0, 10.8, 11, (4.2, 2.2, 6.4, 3.0, 4), (5.0, 10.8, 15.2), 0.7)):
        pts = arc(r, k)                                            # from +x round to -x
        for a, b in zip(pts, pts[1:]):
            bay(bm, a, b, z0, z1, win, gab, True, dp)
        lathe(bm, [(r - 0.9, z0), (r - 0.9, z1 - 0.4)], 0.0, APSE_Y, 2 * k, SHADE, False, 0.0, 180.0)
    lathe(bm, [(22.3, 10.3), (13.8, 11.2)], 0.0, APSE_Y, 24, LEAD, False, 0.0, 180.0)
    lathe(bm, [(13.9, 21.4), (7.0, 24.4)], 0.0, APSE_Y, 24, LEAD, False, 0.0, 180.0)
    for x, y in ((20.1, 50.8), (7.3, 61.6), (-10.0, 60.5), (-20.8, 49.2), (22.4, 41.6), (-22.4, 41.6)):
        a = math.atan2(y - APSE_Y, x)
        u, v = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        buttress(bm, lambda r, z, w, u=u, v=v: V((0, APSE_Y, z)) + u * r + v * w, math.hypot(x, y - APSE_Y) - 0.4)


def roofs(bm):
    ridge, eave, hw = 43.6, 33.1, 7.7

    def gable_roof(axis, a, b, half):
        P_ = (lambda s, t, z: V((s, t, z))) if axis == "y" else (lambda s, t, z: V((t, s, z)))
        for s in (-1, 1):
            quad(bm, [P_(s * half, a, eave), P_(s * half, b, eave), P_(0, b, ridge), P_(0, a, ridge)], P_(s, 0, 1), LEAD)
            n = int((b - a) / 0.95)
            for i in range(n + 1):                                   # the standing seams of the new lead sheets
                t = a + (b - a) * i / n
                pf.beam(bm, P_(s * half, t, eave + 0.08), P_(0.12 * s, t, ridge + 0.02), 0.1, mat=SEAM)
        pf.beam(bm, P_(0, a, ridge + 0.05), P_(0, b, ridge + 0.05), 0.4, mat=SEAM)
        for i in range(int((b - a) / 0.75)):                         # the openwork crest along the ridge
            t = a + 0.4 + 0.75 * i
            pf.beam(bm, P_(0, t, ridge), P_(0, t, ridge + (1.35 if i % 3 == 0 else 0.95)), 0.13, mat=SEAM)
        pf.beam(bm, P_(0, a, ridge + 0.7), P_(0, b, ridge + 0.7), 0.1, mat=SEAM)

    gable_roof("y", -51.6, APSE_Y, hw)
    gable_roof("x", -22.9, -1.0, 7.3)
    gable_roof("x", 1.0, 22.9, 7.3)
    # the west end of the nave roof closes with a gable; the apse with a half cone
    quad(bm, [V((-hw, -51.6, eave)), V((hw, -51.6, eave)), V((0, -51.6, ridge))], V((0, -1, 0)), STONE)
    n = 24
    for i in range(n):
        a, b = math.pi * i / n, math.pi * (i + 1) / n
        quad(bm, [V((hw * math.cos(a), APSE_Y + hw * math.sin(a), eave)), V((hw * math.cos(b), APSE_Y + hw * math.sin(b), eave)), V((0, APSE_Y, ridge))],
             V((math.cos((a + b) / 2), math.sin((a + b) / 2), 0.6)), LEAD)
    for i in range(n + 1):
        a = math.pi * i / n
        pf.beam(bm, V((hw * math.cos(a), APSE_Y + hw * math.sin(a), eave + 0.08)), V((0, APSE_Y, ridge + 0.05)), 0.1, mat=SEAM)
    pf.beam(bm, V((0, APSE_Y, ridge)), V((0, APSE_Y, ridge + 2.6)), 0.14, mat=SEAM)
    figure(bm, 0.0, APSE_Y, ridge + 2.4, 1.6, GOLD)
    for s in (-1, 1):                                                # little dormers
        for y in (-40.0, -24.0, 22.0):
            W_ = F(s * 5.6, y, s, 0)
            W_.box(bm, -0.55, 0.55, 35.4, 36.9, -0.5, 0.3, LEAD)
            gable(bm, W_, 0.0, 1.35, 36.9, 38.1, -0.9, 0.35, LEAD, False)


def transepts(bm):
    for s in (-1, 1):
        # side walls of the arms, clerestory windows above the aisle roofs
        for y, ny in ((-7.4, -1), (7.4, 1)):
            mid = s * 15.6
            A = F(mid, y, 0, ny)
            hs = [arch(k * 4.1, 3.6, 23.6, 28.4, 2.7) for k in (-1, 1)]
            wall(bm, A, -8.4, 8.4, 0.0, 33.1, hs, -0.7, 0.0)
            for k in (-1, 1):
                window(bm, A, k * 4.1, 3.6, 23.6, 28.4, 2.7, -0.65, 2)
                band(bm, A, k * 4.1, 3.6, 28.4, 2.7, 0.3, 0.0, 0.2, TRIM, 6)
            A.box(bm, -8.4, 8.4, 32.8, 33.3, -0.2, 0.45, TRIM)
            rail(bm, A, -8.3, 8.3, 33.3, 1.15, 0.05, 0.3, 0.7)
        bx(bm, (s * 8.0, s * 23.2), -6.6, 6.6, 0.0, 22.0, SHADE)
        # the front of the arm: portal, glazed gallery, the great rose, the gable
        T = F(s * 23.4, 0.0, s, 0.0)
        door = arch(0.0, 6.6, 0.0, 4.6, 5.2)
        wall(bm, T, -6.9, 6.9, 0.0, 12.6, [door], -1.8, 0.0, n=16)
        for k in range(4):
            band(bm, T, 0.0, 6.6 - 0.8 * (k + 1), 4.6, 5.2 - 0.4 * (k + 1), 0.42, -0.4 * (k + 1), -0.4 * k - 0.04, TRIM if k % 2 == 0 else STONE, 8, 0.0)
        pane(bm, T, arch(0.0, 3.4, 0.0, 4.6, 3.6), -1.75, SHADE)
        T.box(bm, -1.6, 1.6, 0.0, 4.2, -1.72, -1.6, DOOR)
        gable(bm, T, 0.0, 9.0, 7.0, 15.2, -0.05, 0.3)
        ring(bm, T, 0.0, 11.6, 0.9, 1.2, 0.3, 0.42, TRIM, 14)
        gal = [arch(-5.4 + 1.2 * i, 0.95, 13.4, 17.4, 0.9) for i in range(10)]
        wall(bm, T, -6.9, 6.9, 12.6, 19.2, gal, -0.6, 0.0, n=4)
        for h in gal:
            pane(bm, T, h, -0.55)
        rail(bm, T, -6.8, 6.8, 19.0, 1.0, 0.0, 0.3, 0.45)
        R = rnd_hole(0.0, 26.5, 6.5)
        wall(bm, T, -6.9, 6.9, 19.2, 33.4, [R], -1.0, 0.0, n=28)
        ring(bm, T, 0.0, 26.5, 6.45, 6.75, -0.5, 0.1, TRIM, 40)
        rose(bm, T, 0.0, 26.5, 6.42, -0.65, 16)
        for u in (-5.9, 5.9):
            for z in (21.4, 31.6):
                ring(bm, T, u, z, 0.55, 0.8, 0.0, 0.18, TRIM, 10)
        T.box(bm, -7.0, 7.0, 33.2, 33.8, -0.4, 0.5, TRIM)
        rail(bm, T, -6.9, 6.9, 33.8, 1.4, 0.05, 0.35, 0.5)
        G = F(s * 22.9, 0.0, s, 0.0)
        gable(bm, G, 0.0, 15.2, 33.1, 45.6, -0.5, 0.0)
        rose(bm, G, 0.0, 38.2, 2.5, 0.06, 8)
        q = G.p(0, 0, -0.25)
        figure(bm, q.x, q.y, 46.2, 2.2, STONE)
        for u in (-7.9, 7.9):                                        # the two turrets with open lanterns and spirelets
            p = T.p(u, 0, -0.4)
            lathe(bm, [(1.35, 0.0), (1.3, 33.0), (1.55, 33.2), (1.55, 33.8)], p.x, p.y, 8, STONE, False)
            for z in (12.6, 19.2):
                lathe(bm, [(1.36, z), (1.55, z + 0.15), (1.36, z + 0.35)], p.x, p.y, 8, TRIM, False)
            for i in range(8):
                q = pol(1.05, 45 * i + 22.5)
                prism(bm, (p.x + q.x, p.y + q.y, 33.8), (p.x + q.x, p.y + q.y, 39.0), 0.2, n=5, mat=TRIM, cap=True)
            lathe(bm, [(1.3, 38.8), (1.5, 39.1), (1.25, 39.6)], p.x, p.y, 8, TRIM, False)
            lathe(bm, [(1.25, 39.5), (0.08, 47.8)], p.x, p.y, 8, STONE, False)
            for i in range(8):
                q = pol(1.25, 45 * i + 22.5)
                pinnacle(bm, p.x + q.x, p.y + q.y, 39.1, 2.6, 0.14)


# ----------------------------------------------------------------------------------------------------------- the spire
def spire(bm):
    def octa(r, z, turn=22.5):
        return [V((r * math.cos(math.radians(45 * i + turn)), r * math.sin(math.radians(45 * i + turn)), z)) for i in range(8)]

    def posts(r, z0, z1, pr, core):
        pts = octa(r, z0)
        for i, p in enumerate(pts):
            prism(bm, p, p + V((0, 0, z1 - z0)), pr, n=6, mat=SPIRE, cap=True)
            q = pts[(i + 1) % 8]
            mid = (p + q) / 2
            E = F(mid.x, mid.y, mid.x, mid.y)
            w = (q - p).length - pr * 2
            band(bm, E, 0.0, w, z1 - w * 0.9 - 0.3, w * 0.75, 0.22, -0.15, 0.15, SPIRE, 4)
            ring(bm, E, 0.0, z1 - 0.25, 0.16, 0.34, -0.1, 0.12, SPIRE, 8)
        prism(bm, (0, 0, z0), (0, 0, z1), core, n=8, mat=SPIRE)
    loft(bm, [octa(3.1, 41.0), octa(3.0, 50.6)], SPIRE, False)
    loft(bm, [octa(3.35, 50.4), octa(3.35, 51.2)], SEAM)
    loft(bm, [octa(3.3, 45.6), octa(3.3, 46.2)], SEAM, False)
    for z0 in (41.6, 46.2):                                                                        # lozenges and gablets on the lead drum
        pts = octa(3.08, z0)
        for i, p in enumerate(pts):
            q = pts[(i + 1) % 8]
            mid = (p + q) / 2
            E = F(mid.x, mid.y, mid.x, mid.y)
            for a, b in (((-0.9, 2.0), (0.0, 3.8)), ((0.0, 3.8), (0.9, 2.0)), ((0.9, 2.0), (0.0, 0.2)), ((0.0, 0.2), (-0.9, 2.0))):
                E.bar(bm, (a[0], z0 + a[1]), (b[0], z0 + b[1]), 0.16, -0.05, 0.12, SEAM)
    posts(2.75, 51.2, 58.0, 0.34, 1.35)
    for k, (rr, z0, z1, w) in enumerate(((4.1, 43.0, 59.5, 0.62), (3.15, 58.5, 67.5, 0.42))):      # the rings of tall pinnacles that widen each stage
        for i, p in enumerate(octa(rr, z0, 0.0 if k else 22.5)):
            loft(bm, [rect(p.x, p.y, w, w, z0), rect(p.x, p.y, w, w, z0 + (z1 - z0) * 0.6)], SPIRE)
            loft(bm, [rect(p.x, p.y, w * 1.35, w * 1.35, z0 + (z1 - z0) * 0.6), rect(p.x, p.y, w * 1.35, w * 1.35, z0 + (z1 - z0) * 0.62)], SEAM)
            loft(bm, [rect(p.x, p.y, w * 1.05, w * 1.05, z0 + (z1 - z0) * 0.62), rect(p.x, p.y, 0.05, 0.05, z1)], SPIRE)
            d = V((p.x, p.y, 0)).normalized()
            for zz, zi in ((z0 + (z1 - z0) * 0.25, 1.4), (z0 + (z1 - z0) * 0.55, 1.6)):           # the little flying braces back to the core
                pf.beam(bm, V((p.x, p.y, zz)), d * (rr - 1.5) + V((0, 0, zz + zi)), 0.18, mat=SPIRE)
    for z, r in ((55.6, 3.0), (62.4, 2.35)):                                                       # gables over the openings
        pts = octa(r, z)
        for i, p in enumerate(pts):
            q = pts[(i + 1) % 8]
            mid = (p + q) / 2
            gable(bm, F(mid.x, mid.y, mid.x, mid.y), 0.0, (q - p).length, z, z + 3.1, -0.05, 0.12, SPIRE, False)
    loft(bm, [octa(3.15, 57.9), octa(3.15, 58.5)], SEAM)
    for p, q in zip(octa(3.0, 58.5), octa(3.0, 58.5)[1:] + octa(3.0, 58.5)[:1]):
        pf.beam(bm, p + V((0, 0, 0.95)), q + V((0, 0, 0.95)), 0.18, mat=SEAM)
        for k in range(4):
            a = p.lerp(q, k / 4)
            pf.beam(bm, a, a + V((0, 0, 1.0)), 0.12, mat=SEAM)
    posts(2.05, 58.5, 64.6, 0.27, 1.05)
    loft(bm, [octa(2.35, 64.5), octa(2.35, 65.0)], SEAM)
    for i, p in enumerate(octa(2.25, 64.8)):                          # the crown of little gables and spikes
        loft(bm, [rect(p.x, p.y, 0.5, 0.5, 64.9), rect(p.x, p.y, 0.5, 0.5, 66.4)], SPIRE)
        loft(bm, [rect(p.x, p.y, 0.55, 0.55, 66.3), rect(p.x, p.y, 0.05, 0.05, 70.5 if i % 2 else 69.0)], SPIRE)
        q = octa(2.25, 64.8)[(i + 1) % 8]
        mid = (p + q) / 2
        gable(bm, F(mid.x, mid.y, mid.x, mid.y), 0.0, (q - p).length, 65.0, 68.0, -0.2, 0.05, SPIRE, False)
    prof = [(2.05, 64.8), (1.45, 69.0), (0.28, 88.8)]
    loft(bm, [octa(r, z) for r, z in prof], SPIRE, False)
    for z10 in range(695, 880, 16):                                   # crockets up the eight edges
        z = z10 / 10
        r = lerp([(z_, r_) for r_, z_ in prof], z)
        for p in octa(1.0, z):
            d = V((p.x, p.y, 0)).normalized()
            pf.beam(bm, d * (r - 0.05) + V((0, 0, z)), d * (r + 0.42) + V((0, 0, z + 0.25)), 0.17, mat=SPIRE)
            pf.beam(bm, d * (r + 0.42) + V((0, 0, z + 0.25)), d * (r + 0.48) + V((0, 0, z + 0.62)), 0.14, mat=SPIRE)
    lathe(bm, [(0.25, 88.7), (0.62, 88.95), (0.66, 89.3), (0.3, 89.8), (0.12, 89.9)], 0, 0, 12, GOLD)
    pf.beam(bm, V((0, 0, 89.8)), V((0, 0, 95.0)), 0.16, mat=GOLD)
    pf.beam(bm, V((-1.05, 0, 92.4)), V((1.05, 0, 92.4)), 0.14, mat=GOLD)
    lathe(bm, [(0.08, 91.0), (0.28, 91.25), (0.08, 91.5)], 0, 0, 8, GOLD)
    # the golden rooster: body, raised neck and head, comb, wing and a fan of tail feathers
    cock = [[(-0.30, 95.15), (0.10, 95.02), (0.34, 95.30), (0.24, 95.55), (-0.22, 95.50)],
            [(0.16, 95.45), (0.38, 95.35), (0.46, 95.82), (0.30, 95.86)],
            [(0.30, 95.80), (0.50, 95.78), (0.64, 95.84), (0.44, 96.0), (0.32, 95.96)],
            [(-0.22, 95.20), (-0.20, 95.46), (-0.62, 95.98), (-0.82, 95.80), (-0.60, 95.62), (-0.78, 95.42), (-0.50, 95.30)],
            [(-0.06, 94.84), (0.10, 94.84), (0.06, 95.10), (-0.02, 95.10)]]
    for k, pts in enumerate(cock):
        w = 0.12 if k in (0, 2) else 0.07
        solid(bm, [V((-w, y, z)) for y, z in pts], [V((w, y, z)) for y, z in pts], GOLD)
    # the apostles and evangelists' beasts, four to each corner of the crossing, stepping up the roof valleys
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(4):
                t = 0.18 + 0.19 * k
                x, y, z = sx * 7.7 * (1 - t), sy * 7.3 * (1 - t), 33.1 + 10.5 * t
                box(bm, x - 0.4, y - 0.4, x + 0.4, y + 0.4, z - 0.5, z + 0.55, SEAM)
                figure(bm, x, y, z + 0.55, 3.0 if k else 2.2, BRONZE)
            pf.beam(bm, V((sx * 7.7, sy * 7.3, 33.2)), V((sx * 1.9, sy * 1.9, 41.2)), 0.45, mat=SEAM)


# ------------------------------------------------------------------------------- sacristy, works on the chevet, crane
def hall(bm, x0, x1, y0, y1, wall_h, ridge, along="y"):
    for nx, ny, cx, cy, L in ((1, 0, x1, (y0 + y1) / 2, y1 - y0), (-1, 0, x0, (y0 + y1) / 2, y1 - y0), (0, 1, (x0 + x1) / 2, y1, x1 - x0), (0, -1, (x0 + x1) / 2, y0, x1 - x0)):
        B = F(cx, cy, nx, ny)
        k = max(1, int(L / 3.6))
        hs = [arch(-L / 2 + L * (i + 0.5) / k, 1.7, 2.0, wall_h * 0.52, 1.5) for i in range(k)]
        wall(bm, B, -L / 2, L / 2, 0.0, wall_h, hs, -0.45, 0.0, n=6)
        for h in hs:
            pane(bm, B, h, -0.4)
        B.box(bm, -L / 2, L / 2, wall_h - 0.3, wall_h + 0.1, -0.1, 0.35, TRIM)
        rail(bm, B, -L / 2, L / 2, wall_h + 0.1, 1.0, 0.0, 0.25, 0.7)
        for i in range(k + 1):
            u = -L / 2 + L * i / k
            p = B.p(u, 0, 0.2)
            box(bm, p.x - 0.35, p.y - 0.35, p.x + 0.35, p.y + 0.35, 0.0, wall_h, STONE)
            pinnacle(bm, p.x, p.y, wall_h, 2.6, 0.22)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if along == "y":
        d = (x1 - x0) / 2 - 0.25
        shell(bm, [[V((mx - d, y, wall_h)), V((mx + d, y, wall_h)), V((mx, y, ridge))] for y in (y0 + 0.25, y1 - 0.25)], LEAD)
    else:
        d = (y1 - y0) / 2 - 0.25
        shell(bm, [[V((x, my - d, wall_h)), V((x, my + d, wall_h)), V((x, my, ridge))] for x in (x0 + 0.25, x1 - 0.25)], LEAD)


def works(bm, sc):
    """What still stands in 2026: light scaffolding round the chevet, a tower crane at the south-east, white site cabins."""
    def lift(pts, z1, depth=1.3):
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            L = math.hypot(bx - ax, by - ay)
            k = max(1, int(round(L / 2.6)))
            n = V((by - ay, -(bx - ax), 0)).normalized()
            if n.dot(V((ax + bx, ay + by - 2 * APSE_Y, 0))) < 0:
                n = -n
            for i in range(k):
                a = V((ax + (bx - ax) * i / k, ay + (by - ay) * i / k, 0))
                b = V((ax + (bx - ax) * (i + 1) / k, ay + (by - ay) * (i + 1) / k, 0))
                for off in (0.0, depth):
                    pf.beam(sc, a + n * off, a + n * off + V((0, 0, z1 + 1.0)), 0.09, mat=0)
                    for j in range(1, int(z1 / 2.0) + 1):
                        pf.beam(sc, a + n * off + V((0, 0, 2.0 * j)), b + n * off + V((0, 0, 2.0 * j)), 0.07, mat=0)
                for j in range(1, int(z1 / 2.0) + 1):
                    pf.beam(sc, a + V((0, 0, 2.0 * j)), a + n * depth + V((0, 0, 2.0 * j)), 0.07, mat=0)
                    pf.beam(sc, a + n * depth + V((0, 0, 2.0 * j - 2.0)), b + n * depth + V((0, 0, 2.0 * j)), 0.05, mat=0)
                    if j % 3 == 0:
                        solid(sc, [p + V((0, 0, 2.0 * j)) for p in (a + n * 0.1, b + n * 0.1, b + n * depth, a + n * depth)],
                              [p + V((0, 0, 2.0 * j + 0.08)) for p in (a + n * 0.1, b + n * 0.1, b + n * depth, a + n * depth)], 1)
    R = 24.6
    lift([(R * math.cos(math.pi * i / 12), APSE_Y + R * math.sin(math.pi * i / 12)) for i in range(13)], 14.0)
    lift([(-24.6, 13.0), (-24.6, APSE_Y)], 14.0)
    # the tower crane (November 2025 photos)
    cx, cy, H = 33.0, 52.0, 78.0
    box(bm, cx - 3.0, cy - 3.0, cx + 3.0, cy + 3.0, 0.0, 0.8, STEEL)
    cs = [(-0.9, -0.9), (0.9, -0.9), (0.9, 0.9), (-0.9, 0.9)]
    for i, (a, b) in enumerate(cs):
        c, d = cs[(i + 1) % 4]
        pf.beam(bm, V((cx + a, cy + b, 0.5)), V((cx + a, cy + b, H)), 0.22, mat=YELLOW)
        z = 0.8
        k = 0
        while z + 2.2 <= H:
            p, q = (a, b), (c, d)
            if k % 2:
                p, q = q, p
            pf.beam(bm, V((cx + p[0], cy + p[1], z)), V((cx + q[0], cy + q[1], z + 2.2)), 0.11, mat=YELLOW)
            pf.beam(bm, V((cx + a, cy + b, z)), V((cx + c, cy + d, z)), 0.09, mat=YELLOW)
            z, k = z + 2.2, k + 1
    jib = V((-0.86, -0.5, 0.0)).normalized()
    side = V((-jib.y, jib.x, 0))
    top = V((cx, cy, H))
    if True:
        a, b = -12.0, 34.0
        for off, dz in ((-0.7, 0.0), (0.7, 0.0), (0.0, 1.5)):
            pf.beam(bm, top + jib * a + side * off + V((0, 0, dz)), top + jib * b + side * off + V((0, 0, dz)), 0.2, mat=YELLOW)
        t = a
        while t + 2.0 <= b:
            for off in (-0.7, 0.7):
                pf.beam(bm, top + jib * t + side * off, top + jib * (t + 1.0) + V((0, 0, 1.5)), 0.1, mat=YELLOW)
                pf.beam(bm, top + jib * (t + 1.0) + V((0, 0, 1.5)), top + jib * (t + 2.0) + side * off, 0.1, mat=YELLOW)
            pf.beam(bm, top + jib * t - side * 0.7, top + jib * t + side * 0.7, 0.1, mat=YELLOW)
            t += 2.0
    for k in (9.5, 11.5):
        pf.beam(bm, top + jib * -k + V((0, 0, -0.6)), top + jib * -k + V((0, 0, 1.2)), 1.7, 1.0, mat=HUT)
    pf.beam(bm, top + V((0, 0, -1.6)), top + V((0, 0, 0.0)), 1.6, mat=HUT)
    hook = top + jib * 24.0
    pf.beam(bm, hook, hook + V((0, 0, -9.0)), 0.07, mat=STEEL)
    pf.beam(bm, hook + V((0, 0, -9.6)), hook + V((0, 0, -9.0)), 0.5, mat=STEEL)
    # white site cabins at the south-east
    for x, y, lx, ly, n in ((30.0, 60.0, 6.0, 9.0, 3), (36.0, 50.0, 5.0, 7.0, 2)):
        for j in range(n):
            box(bm, x - lx / 2, y - ly / 2, x + lx / 2, y + ly / 2, 2.8 * j, 2.8 * j + 2.6, HUT)
            box(bm, x - lx / 2 - 0.08, y - ly / 2 - 0.08, x + lx / 2 + 0.08, y + ly / 2 + 0.08, 2.8 * j + 2.6, 2.8 * j + 2.8, STEEL)
            for i in range(int(ly / 2.2)):
                for s in (-1, 1):
                    xx = x + s * (lx / 2 + 0.02)
                    quad(bm, [V((xx, y - ly / 2 + 0.6 + 2.2 * i, 2.8 * j + 1.0)), V((xx, y - ly / 2 + 1.8 + 2.2 * i, 2.8 * j + 1.0)),
                              V((xx, y - ly / 2 + 1.8 + 2.2 * i, 2.8 * j + 2.0)), V((xx, y - ly / 2 + 0.6 + 2.2 * i, 2.8 * j + 2.0))], V((s, 0, 0)), WIN)


def build(mp):
    warm = (1.0, 0.72, 0.42)
    M = [mat("nd_stone", (0.68, 0.555, 0.36), 0.9, 0.0, warm, 0.16), mat("nd_shade", (0.27, 0.215, 0.14), 0.95, 0.0, warm, 0.09),
         mat("nd_dark", (0.018, 0.018, 0.022), 0.9), mat("nd_window", (0.032, 0.040, 0.055), 0.3, 0.1, (1.0, 0.66, 0.3), 0.22),
         mat("nd_lead", (0.33, 0.36, 0.385), 0.55, 0.25, (0.7, 0.8, 1.0), 0.025), mat("nd_leadseam", (0.23, 0.255, 0.28), 0.55, 0.25, (0.7, 0.8, 1.0), 0.02),
         mat("nd_spirelead", (0.085, 0.095, 0.11), 0.55, 0.3, warm, 0.07), mat("nd_gold", (0.95, 0.62, 0.14), 0.25, 0.85, (1.0, 0.75, 0.3), 0.9),
         mat("nd_bronze", (0.045, 0.085, 0.060), 0.6, 0.4, warm, 0.1), mat("nd_door", (0.13, 0.032, 0.018), 0.65),
         mat("nd_crane", (0.85, 0.42, 0.015), 0.5, 0.2), mat("nd_steel", (0.22, 0.23, 0.24), 0.5, 0.5), mat("nd_cabin", (0.72, 0.73, 0.72), 0.6),
         mat("nd_trim", (0.76, 0.64, 0.44), 0.9, 0.0, warm, 0.2), mat("nd_paving", (0.50, 0.46, 0.38), 0.9), mat("nd_lawn", (0.09, 0.14, 0.035), 1.0),
         mat("nd_louvre", (0.075, 0.08, 0.09), 0.6, 0.3),
         mat("nd_tymp", (0.34, 0.26, 0.155), 0.95, 0.0, warm, 0.1), mat("nd_deep", (0.085, 0.062, 0.038), 1.0, 0.0, warm, 0.05)]
    xs, ys, towers = [], [], 0.0
    for name, fn in (("nd_west", west), ("nd_nave", nave), ("nd_roofs", roofs), ("nd_transepts", transepts), ("nd_spire", spire)):
        b = bmesh.new()
        fn(b)
        xs += [v.co.x for v in b.verts]
        ys += [v.co.y for v in b.verts]
        if name == "nd_west":                                          # the parapet of the towers, pinnacles left out
            towers = max(v.co.z for v in b.verts if abs(abs(v.co.x) - 14.5) < 6 and -68.5 < v.co.y < -66)
        done(name, b, M, BEAR, AT)
    b = bmesh.new()
    hall(b, 36.0, 51.5, 25.0, 35.0, 11.0, 17.5, "x")
    hall(b, 29.0, 45.0, 11.0, 24.9, 8.5, 12.5, "y")
    box(b, 22.6, 18.0, 29.0, 31.0, 0.0, 7.0, STONE)
    loft(b, [rect(25.8, 24.5, 6.4, 13.0, 7.0), rect(25.8, 24.5, 0.1, 9.0, 9.6)], LEAD)
    done("nd_sacristy", b, M, BEAR, AT)
    b, sc = bmesh.new(), bmesh.new()
    works(b, sc)
    done("nd_works", b, M, BEAR, AT)
    wire = pf.simple_mat("nd_scaffold", (0.30, 0.31, 0.32), 0.5, 0.6)
    done("nd_scaffold", sc, [wire, mat("nd_boards", (0.35, 0.27, 0.16), 0.9)], BEAR, AT)
    return {"height": 96.0, "measures": {"tower_height": round(towers, 2), "church_length": round(max(ys) - min(ys), 1),
                                         "church_width": round(max(xs) - min(xs), 1), "west_rose": round(2 * 4.75 * 1.02, 2), "transept_rose": round(2 * 6.42 * 1.02, 2)}}
