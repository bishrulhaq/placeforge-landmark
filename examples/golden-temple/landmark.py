"""Sri Harmandir Sahib (the Golden Temple), Amritsar, with the Amrit Sarovar and the buildings round it.
Local frame: origin in the middle of the temple's platform, +y along the causeway to the Akal Takht (compass 304),
+x towards the clock tower entrance (compass 34). Heights in metres above the water. Sizes: RESEARCH.md."""
import bmesh, json, math, os, random, sys, types
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "place.json")))["landmark"]
BEAR, AT = float(P.get("bearing", 304.0)), tuple(P.get("centre", (0.6, -1.1)))
KEEP_OUT = [tuple(q) for q in P["keep"]]
A_ = -math.radians(BEAR)
rnd = random.Random(11)


def W(x, y, z=None):
    """Local to scene metres."""
    p = (AT[0] + x * math.cos(A_) - y * math.sin(A_), AT[1] + x * math.sin(A_) + y * math.cos(A_))
    return p if z is None else (p[0], p[1], z)


# ------------------------------------------------------------------------------------------------ small parts
def quad(bm, pts, m, smooth=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = m, smooth
    return f


def frame(o, n):
    """A wall's own axes: o its origin, n the outward normal (nx, ny). Returns p(a along, z up, d out)."""
    n = V((n[0], n[1], 0)).normalized()
    t = V((-n.y, n.x, 0))
    return lambda a, z, d=0.0: V(o) + t * a + V((0, 0, z)) + n * d


def arch_pts(w, h, kind, k=10):
    """The head of an opening w wide and h high, left foot to right foot: 'round', 'point' or 'cusp' (scalloped, as here)."""
    r = w / 2
    rise = min(r * (1.0 if kind == "round" else 1.15), h * 0.6)
    s = h - rise
    pts = [(-r, 0.0)]
    for i in range(k + 1):
        u = i / k
        a = math.pi * (1 - u)
        x, y = r * math.cos(a), rise * math.sin(a)
        if kind != "round":
            y = rise * (1 - abs(x / r) ** 1.7) ** 0.75
        if kind == "cusp" and 0 < i < k and i % 2:
            y -= min(0.16, w * 0.055)
            x *= 0.965
        pts.append((x, s + y))
    pts.append((r, 0.0))
    return pts


def opening(bm, p, a, z, w, h, back=None, reveal=None, frame_m=None, depth=0.25, kind="cusp", d=0.0, fw=0.14):
    """A recessed arched opening proud of nothing: a raised frame round it, dark (or silver) leaf sunk inside the frame."""
    pts = arch_pts(w, h, kind)
    if frame_m is not None:
        out = arch_pts(w + 2 * fw, h + fw, kind if kind != "cusp" else "point")
        inn = arch_pts(w, h, kind)
        for i in range(len(inn) - 1):
            (x0, z0), (x1, z1), (X0, Z0), (X1, Z1) = inn[i], inn[i + 1], out[i], out[i + 1]
            quad(bm, [p(a + X0, z + Z0, d + depth), p(a + x0, z + z0, d + depth), p(a + x1, z + z1, d + depth), p(a + X1, z + Z1, d + depth)], frame_m)
            quad(bm, [p(a + X1, z + Z1, d + depth), p(a + X1, z + Z1, d), p(a + X0, z + Z0, d), p(a + X0, z + Z0, d + depth)], frame_m)
            quad(bm, [p(a + x0, z + z0, d + depth), p(a + x0, z + z0, d), p(a + x1, z + z1, d), p(a + x1, z + z1, d + depth)], reveal if reveal is not None else frame_m)
    if back is not None:
        quad(bm, [p(a + x, z + zz, d + 0.02) for x, zz in pts], back)


def panel(bm, p, a, z, w, h, edge, fill, d=0.0, t=0.09, proud=0.07):
    """A raised frame with a sunk or coloured field: the embossed panels of the gilding and the inlay of the marble."""
    o = [(a - w / 2, z), (a + w / 2, z), (a + w / 2, z + h), (a - w / 2, z + h)]
    i = [(a - w / 2 + t, z + t), (a + w / 2 - t, z + t), (a + w / 2 - t, z + h - t), (a - w / 2 + t, z + h - t)]
    for k in range(4):
        j = (k + 1) % 4
        quad(bm, [p(*o[k], d + proud), p(*o[j], d + proud), p(*i[j], d + proud), p(*i[k], d + proud)], edge)
        quad(bm, [p(*o[j], d + proud), p(*o[k], d + proud), p(*o[k], d), p(*o[j], d)], edge)
    quad(bm, [p(*q, d + 0.015) for q in i], fill)


def flower(bm, p, a, z, r, m, m2, d=0.02):
    for k in range(6):
        u = math.tau * k / 6
        cx, cz = a + r * 0.62 * math.cos(u), z + r * 0.62 * math.sin(u)
        quad(bm, [p(cx + r * 0.36 * math.cos(u + j * math.pi / 2), cz + r * 0.36 * math.sin(u + j * math.pi / 2), d + 0.012) for j in range(4)], m if k % 2 else m2)
    quad(bm, [p(a + r * 0.22 * math.cos(j * math.pi / 2), z + r * 0.22 * math.sin(j * math.pi / 2), d + 0.02) for j in range(4)], m2)


def slab(bm, x0, y0, x1, y1, z, t, over, m):
    """A thin projecting eave (chhajja) round a rectangle, sloping down at its edge."""
    r = [V((x0, y0, z)), V((x1, y0, z)), V((x1, y1, z)), V((x0, y1, z))]
    o = [V((x0 - over, y0 - over, z - t * 2)), V((x1 + over, y0 - over, z - t * 2)), V((x1 + over, y1 + over, z - t * 2)), V((x0 - over, y1 + over, z - t * 2))]
    up = V((0, 0, t))
    for i in range(4):
        j = (i + 1) % 4
        quad(bm, [o[i] + up, o[j] + up, r[j] + up, r[i] + up], m)
        quad(bm, [o[i], o[j], o[j] + up, o[i] + up], m)
        quad(bm, [r[i], r[j], o[j], o[i]], m)


def fluted(bm, cx, cy, z, r, h, m, lobes=16, k=12, onion=0.08, amp=0.09, m2=None):
    """A low ribbed dome: a little fuller than a half ball above its foot, drawn up to a point; lobes round it."""
    n = lobes * 6
    prof = []
    for i in range(k + 1):
        u = i / k
        a = u * math.pi / 2
        rr = r * (math.cos(a) ** 0.85 + onion * math.sin(math.pi * min(1.0, u * 1.8)) if u < 1 else 0.02)
        zz = z + h * (0.86 * math.sin(a) + 0.14 * u ** 5)
        prof.append((max(0.03, rr), zz))
    R = []
    for i, (rr, zz) in enumerate(prof):
        fade = 1.0 if i < k - 2 else 0.35
        R.append([V((cx, cy, zz)) + pol(rr * (1 + amp * fade * (abs(math.sin(lobes * math.pi * j / n)) ** 0.6 - 0.65)), 360 * j / n) for j in range(n)])
    RV = [[bm.verts.new(q) for q in row] for row in R]
    for A, B in zip(RV, RV[1:]):
        for j in range(n):
            f = bm.faces.new((A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]))
            f.material_index, f.smooth = m, True


def lotus(bm, cx, cy, z, r, h, n, m, out=0.22, up=True):
    """A ring of petals standing round a dome's foot (or hanging from it)."""
    s = 1 if up else -1
    for i in range(n):
        a = 360 * (i + 0.5) / n
        w = 180 / n
        b0, b1 = V((cx, cy, z)) + pol(r, a - w), V((cx, cy, z)) + pol(r, a + w)
        m0, m1 = V((cx, cy, z + s * h * 0.6)) + pol(r + out * 0.9, a - w * 0.75), V((cx, cy, z + s * h * 0.6)) + pol(r + out * 0.9, a + w * 0.75)
        tip = V((cx, cy, z + s * h)) + pol(r + out * 0.35, a)
        quad(bm, [b0, b1, m1, m0] if up else [m0, m1, b1, b0], m, True)
        quad(bm, [m0, m1, tip] if up else [tip, m1, m0], m, True)


def kalash(bm, x, y, z, s, m, parasol=True):
    """The gilded finial: inverted lotus, pot, discs, a small parasol and the spike."""
    lathe(bm, [(0.95 * s, z - 0.15 * s), (1.0 * s, z + 0.1 * s), (0.45 * s, z + 0.42 * s), (0.3 * s, z + 0.6 * s), (0.62 * s, z + 0.85 * s), (0.66 * s, z + 1.05 * s), (0.3 * s, z + 1.35 * s),
               (0.16 * s, z + 1.5 * s), (0.34 * s, z + 1.68 * s), (0.12 * s, z + 1.85 * s), (0.08 * s, z + 2.2 * s)], x, y, 16, m)
    if parasol:
        lathe(bm, [(0.06 * s, z + 2.15 * s), (0.75 * s, z + 2.18 * s), (0.5 * s, z + 2.4 * s), (0.2 * s, z + 2.55 * s), (0.22 * s, z + 2.7 * s), (0.07 * s, z + 2.85 * s), (0.02, z + 3.5 * s)], x, y, 16, m)
    else:
        lathe(bm, [(0.08 * s, z + 2.15 * s), (0.2 * s, z + 2.35 * s), (0.02, z + 3.0 * s)], x, y, 10, m)


def domelet(bm, x, y, z, r, m, m2=None):
    """The little gilded domes that line every parapet."""
    lathe(bm, [(r * 0.75, z), (r * 0.75, z + r * 0.5), (r * 1.12, z + r * 0.62), (r * 0.8, z + r * 0.68)], x, y, 8, m2 if m2 is not None else m, False)
    lathe(bm, [(r * 0.8, z + r * 0.66), (r * 0.98, z + r * 1.05), (r * 0.86, z + r * 1.5), (r * 0.48, z + r * 1.86), (r * 0.12, z + r * 2.05), (r * 0.2, z + r * 2.25), (0.02, z + r * 2.75)], x, y, 10, m)


def chhatri(bm, x, y, z, r, h, gold, dark, shaft=None):
    """An open eight-pillared kiosk with a wide eave and a fluted dome."""
    shaft = gold if shaft is None else shaft
    lathe(bm, [(r * 1.12, z - 0.05), (r * 1.12, z + 0.35), (r, z + 0.4)], x, y, 8, shaft, False, 22.5, 382.5)
    lathe(bm, [(r * 0.5, z + 0.4), (r * 0.5, z + h * 0.52)], x, y, 8, dark, False, 22.5, 382.5)
    for i in range(8):
        a = 45 * i + 22.5
        q = V((x, y, 0)) + pol(r * 0.92, a)
        prism(bm, (q.x, q.y, z + 0.35), (q.x, q.y, z + h * 0.45), r * 0.09, n=6, mat=shaft)
        a2 = 45 * i + 67.5
        q2 = V((x, y, 0)) + pol(r * 0.92, a2)
        mid = (q + q2) / 2
        for u, v, zu, zv in ((q, mid, 0.34, 0.47), (mid, q2, 0.47, 0.34)):
            quad(bm, [V((u.x, u.y, z + h * zu)), V((v.x, v.y, z + h * zv)), V((v.x, v.y, z + h * 0.52)), V((u.x, u.y, z + h * 0.52))], shaft)
    lathe(bm, [(r * 0.45, z + h * 0.52), (r * 0.95, z + h * 0.52), (r * 1.48, z + h * 0.5), (r * 1.5, z + h * 0.53), (r * 1.0, z + h * 0.6), (r * 0.98, z + h * 0.66)], x, y, 8, gold, False, 22.5, 382.5)
    fluted(bm, x, y, z + h * 0.66, r * 1.08, h * 0.44, gold, 12, 9)
    lotus(bm, x, y, z + h * 0.66, r * 1.07, h * 0.13, 16, gold, 0.06)
    kalash(bm, x, y, z + h * 1.08, r * 0.34, gold, False)


def bangla(bm, p, a, z, w, h, rise, d0, d1, gold, face):
    """The curved Bengal roof on a projecting bay: drooping at both ends, arched over the middle; d0..d1 out from the wall."""
    n = 14
    C = [(a - w / 2 + w * i / n, z + rise * math.sin(math.pi * i / n) ** 0.8) for i in range(n + 1)]
    for (x0, z0), (x1, z1) in zip(C, C[1:]):
        quad(bm, [p(x0, z0 + 0.22, d1), p(x1, z1 + 0.22, d1), p(x1, z1 + 0.34, d0), p(x0, z0 + 0.34, d0)], gold, True)
        quad(bm, [p(x0, z0, d1), p(x1, z1, d1), p(x1, z1 + 0.22, d1), p(x0, z0 + 0.22, d1)], gold)
        quad(bm, [p(x1, z1, d1), p(x0, z0, d1), p(x0, z0, d0), p(x1, z1, d0)], face)
        quad(bm, [p(x0, z, d0 + 0.05), p(x1, z, d0 + 0.05), p(x1, z1, d0 + 0.05), p(x0, z0, d0 + 0.05)], face)
    for x0, z0 in ((a, z + rise + 0.3), (a - w / 2, z + 0.25), (a + w / 2, z + 0.25)):
        q = p(x0, z0, (d0 + d1) / 2)
        kalash(bm, q.x, q.y, q.z, 0.24, gold, False)


def jharokha(bm, p, a, z, w, h, out, gold, gold2, dark, ncol=3):
    """A projecting oriel window: corbelled foot, slim columns, arches, an eave and a curved roof."""
    lo = [p(a - w / 2, z, out), p(a + w / 2, z, out), p(a + w / 2, z, 0), p(a - w / 2, z, 0)]
    for k, (s, zz) in enumerate(((0.75, -0.3), (0.45, -0.6), (0.15, -0.9))):
        up = [p(a - w / 2 * (s + 0.2), z + zz + 0.32, out * (s + 0.2)), p(a + w / 2 * (s + 0.2), z + zz + 0.32, out * (s + 0.2))]
        dn = [p(a - w / 2 * s, z + zz, out * s * 0.6), p(a + w / 2 * s, z + zz, out * s * 0.6)]
        quad(bm, [dn[0], dn[1], up[1], up[0]], gold if k % 2 else gold2)
    quad(bm, [lo[0], lo[3], lo[2], lo[1]], gold2)
    for i in range(ncol + 1):
        x = a - w / 2 + 0.08 + (w - 0.16) * i / ncol
        prism(bm, p(x, z, out - 0.08), p(x, z + h, out - 0.08), 0.075, n=6, mat=gold)
    for i in range(ncol):
        cw = (w - 0.16) / ncol
        x = a - w / 2 + 0.08 + cw * (i + 0.5)
        opening(bm, p, x, z + 0.45, cw - 0.18, h - 0.75, dark, gold2, gold, 0.1, "cusp", out * 0.35, 0.09)
        panel(bm, p, x, z + 0.04, cw - 0.16, 0.36, gold, gold2, out - 0.14)
    for x0, x1 in ((a - w / 2, a - w / 2), (a + w / 2, a + w / 2)):
        quad(bm, [p(x0, z, 0), p(x0, z, out * 0.4), p(x0, z + h, out * 0.4), p(x0, z + h, 0)], gold2)
    quad(bm, [p(a - w / 2 - 0.2, z + h, out + 0.3), p(a + w / 2 + 0.2, z + h, out + 0.3), p(a + w / 2 + 0.2, z + h + 0.15, 0), p(a - w / 2 - 0.2, z + h + 0.15, 0)], gold)
    quad(bm, [p(a - w / 2 - 0.2, z + h, out + 0.3), p(a - w / 2 - 0.2, z + h + 0.15, 0), p(a + w / 2 + 0.2, z + h + 0.15, 0), p(a + w / 2 + 0.2, z + h, out + 0.3)], gold2)
    bangla(bm, p, a, z + h + 0.1, w + 0.3, h, 0.65, 0.0, out + 0.2, gold, gold2)


def lamp_post(bm, x, y, z, gold, lamp, marble, h=2.3):
    """A lantern on a slim gilded post, as along the causeway and the pool."""
    box(bm, x - 0.2, y - 0.2, x + 0.2, y + 0.2, z, z + 0.55, marble)
    prism(bm, (x, y, z + 0.5), (x, y, z + h), 0.06, 0.045, 6, gold)
    lathe(bm, [(0.07, z + h), (0.24, z + h + 0.12), (0.25, z + h + 0.5), (0.1, z + h + 0.56)], x, y, 6, lamp, False)
    lathe(bm, [(0.33, z + h + 0.5), (0.12, z + h + 0.72), (0.02, z + h + 0.98)], x, y, 6, gold, False)


def lattice_rail(bm, a, b, z, marble, dark=None, post=2.0, h=1.0):
    """A marble balustrade: posts with knobs, two rails and a crossed lattice between."""
    a, b = V((a[0], a[1], z)), V((b[0], b[1], z))
    L = (b - a).length
    n = max(1, int(round(L / post)))
    up = V((0, 0, 1))
    for i in range(n + 1):
        q = a.lerp(b, i / n)
        box(bm, q.x - 0.13, q.y - 0.13, q.x + 0.13, q.y + 0.13, z, z + h + 0.12, marble)
        domelet(bm, q.x, q.y, z + h + 0.12, 0.1, marble)
    pf.beam(bm, a + up * (h - 0.06), b + up * (h - 0.06), 0.14, 0.12, mat=marble)
    pf.beam(bm, a + up * 0.08, b + up * 0.08, 0.14, 0.12, mat=marble)
    for i in range(n * 3):
        q, r = a.lerp(b, i / (n * 3)), a.lerp(b, (i + 1) / (n * 3))
        pf.beam(bm, q + up * 0.1, r + up * (h - 0.1), 0.05, mat=marble)
        pf.beam(bm, q + up * (h - 0.1), r + up * 0.1, 0.05, mat=marble)


# ------------------------------------------------------------------------------------------------ the temple
MB, MB2, GOLD, GOLD2, DARK, SILVER, INR, ING, INK, LAMP, GLASS, STONE = range(12)
BLUE, CARPET, MATTING = 12, 13, 14
DECK = 0.75            # the platform and causeway floor above the water


def sides(x0, y0, x1, y1):
    """The four faces of a rectangle as (p, width, name)."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return [(frame((cx, y1, 0), (0, 1)), x1 - x0, "front"), (frame((cx, y0, 0), (0, -1)), x1 - x0, "back"),
            (frame((x1, cy, 0), (1, 0)), y1 - y0, "right"), (frame((x0, cy, 0), (-1, 0)), y1 - y0, "left")]


def relief(bm, p, a, z, w, h, n=1):
    """An embossed gilt panel: a frame, a smaller arched frame inside and a boss, as on the copper sheets."""
    panel(bm, p, a, z, w, h, GOLD, GOLD2, 0.0, 0.08, 0.07)
    if w > 0.5 and h > 0.5:
        panel(bm, p, a, z + h * 0.16, w * 0.62, h * 0.68, GOLD, GOLD, 0.02, 0.06, 0.07)
        flower(bm, p, a, z + h * 0.5, min(w, h) * 0.22, GOLD2, GOLD, 0.06)


def gilt_window(bm, p, a, z, w, h):
    """A tall window of the first floor: slim columns, a dark opening with a rail, a cusped arch and its carved head."""
    quad(bm, [p(a - w / 2, z, 0.03), p(a + w / 2, z, 0.03), p(a + w / 2, z + h, 0.03), p(a - w / 2, z + h, 0.03)], DARK)
    for s in (-1, 1):
        prism(bm, p(a + s * (w / 2 + 0.09), z - 0.1, 0.12), p(a + s * (w / 2 + 0.09), z + h, 0.12), 0.085, n=8, mat=GOLD)
    pf.beam(bm, p(a - w / 2, z + 0.55, 0.14), p(a + w / 2, z + 0.55, 0.14), 0.07, mat=GOLD)
    for i in range(1, 5):
        x = a - w / 2 + w * i / 5
        pf.beam(bm, p(x, z, 0.14), p(x, z + 0.55, 0.14), 0.04, mat=GOLD)
    pf.beam(bm, p(a - w / 2 - 0.2, z - 0.08, 0.16), p(a + w / 2 + 0.2, z - 0.08, 0.16), 0.2, 0.14, mat=GOLD)
    opening(bm, p, a, z + h + 0.05, w, 0.85, GOLD2, GOLD2, GOLD, 0.14, "cusp", 0.0, 0.12)
    flower(bm, p, a, z + h + 0.4, 0.22, GOLD, GOLD, 0.06)


def temple(bm):
    z0 = DECK
    # the platform, its steps down to the water at the back (Har ki Pauri), the blue line at the water and the rail
    foot = ((-11.2, -8.5), (-5.0, -14.0), (4.0, -14.0), (10.2, -8.5), (10.2, 12.9), (-11.2, 12.9))
    loft(bm, [[V((x, y, z)) for x, y in foot] for z in (-0.4, z0)], MB)
    for (ax, ay), (bx, by) in zip(foot, foot[1:] + foot[:1]):
        pf.beam(bm, V((ax, ay, 0.14)), V((bx, by, 0.14)), 0.16, 0.26, mat=BLUE)
    for i in range(3):
        box(bm, -4.2, -14.0 - 0.45 * (i + 1), 3.4, -14.0 - 0.45 * i, -0.4, z0 - 0.25 * (i + 1), MB)
    runs = (((-11.0, 12.7), (-3.9, 12.7)), ((2.9, 12.7), (10.0, 12.7)), ((10.0, 12.7), (10.0, -8.4)), ((10.0, -8.4), (4.2, -13.5)), ((-11.0, -8.4), (-11.0, 12.7)), ((-5.1, -13.5), (-11.0, -8.4)))
    for a, b in runs:
        lattice_rail(bm, a, b, z0, MB, post=2.2, h=0.85)
        pf.beam(bm, V((a[0], a[1], z0 + 1.08)), V((b[0], b[1], z0 + 1.08)), 0.07, mat=GOLD)
    for x, y in ((-11.0, 12.7), (10.0, 12.7), (10.0, -8.4), (-11.0, -8.4), (10.0, 2.2), (-11.0, 2.2), (4.2, -13.5), (-5.1, -13.5)):
        # the gilt lantern shrines on white pedestals round the platform
        lathe(bm, [(0.42, z0), (0.3, z0 + 0.35), (0.55, z0 + 1.05), (0.6, z0 + 1.35)], x, y, 10, MB, False)
        box(bm, x - 0.36, y - 0.36, x + 0.36, y + 0.36, z0 + 1.35, z0 + 2.3, LAMP)
        for sx in (-0.38, 0.38):
            for sy in (-0.38, 0.38):
                prism(bm, (x + sx, y + sy, z0 + 1.35), (x + sx, y + sy, z0 + 2.35), 0.08, n=6, mat=GOLD)
        slab(bm, x - 0.42, y - 0.42, x + 0.42, y + 0.42, z0 + 2.42, 0.07, 0.18, GOLD)
        fluted(bm, x, y, z0 + 2.42, 0.44, 0.52, GOLD, 10, 7)
        kalash(bm, x, y, z0 + 2.9, 0.2, GOLD, False)
        pf.glow(*W(x, y, z0 + 1.9), 1.9, 0.4)
    # ---- the ground floor: white marble, panelled and inlaid
    x0, x1, y0, y1 = -7.2, 6.2, -5.8, 7.6
    zc = z0 + 3.7
    box(bm, x0, y0, x1, y1, z0, zc, MB)
    for p, w, name in sides(x0, y0, x1, y1):
        opening(bm, p, 0, z0, 2.5, 3.35, SILVER if name == "front" else DARK, GOLD, GOLD, 0.24, "cusp", 0.0, 0.3)
        panel(bm, p, 0, z0 + 3.3, 3.4, 0.4, GOLD, GOLD2, 0.05)
        pf.beam(bm, p(0, z0, 0.08), p(0, z0 + 2.2, 0.08), 0.06, mat=INK)
        for s in (-1, 1):
            for a in (2.75, 4.55):
                a *= s
                panel(bm, p, a, z0 + 0.12, 1.55, 0.95, MB2, MB)
                flower(bm, p, a, z0 + 0.6, 0.34, INR, ING, 0.02)
                panel(bm, p, a, z0 + 1.2, 1.55, 1.75, MB2, MB)
                opening(bm, p, a, z0 + 1.4, 0.85, 1.35, MB, MB2, MB2, 0.07, "cusp", 0.02, 0.09)
                flower(bm, p, a, z0 + 1.9, 0.24, ING, INR, 0.05)
                panel(bm, p, a, z0 + 3.05, 1.55, 0.55, MB2, MB)
            pf.beam(bm, p(s * (w / 2 - 0.35), z0, 0.12), p(s * (w / 2 - 0.35), zc, 0.12), 0.7, 0.24, mat=MB)
    slab(bm, x0, y0, x1, y1, zc + 0.16, 0.1, 0.32, GOLD)
    # ---- the first floor: all gilded, rows of tall windows and embossed panels
    z1, z2 = zc + 0.16, z0 + 8.1
    box(bm, x0 + 0.02, y0 + 0.02, x1 - 0.02, y1 - 0.02, zc, z2, GOLD)
    for p, w, name in sides(x0, y0, x1, y1):
        if name in ("left", "back"):
            jharokha(bm, p, 0, z1 + 0.9, 3.6, 2.0, 0.9, GOLD, GOLD2, DARK, 3)
        else:
            for a in (-1.55, 0.0, 1.55):
                gilt_window(bm, p, a, z1 + 1.05, 1.0, 1.85)
        for s in (-1, 1):
            gilt_window(bm, p, s * 4.75, z1 + 1.15, 0.8, 1.6)
            relief(bm, p, s * 3.3, z1 + 0.9, 1.15, 1.5)
            relief(bm, p, s * 3.3, z1 + 2.5, 1.15, 1.0)
            relief(bm, p, s * 6.05, z1 + 0.9, 0.9, 1.5)
            relief(bm, p, s * 6.05, z1 + 2.5, 0.9, 1.0)
            for i in range(3):
                for k in range(8):
                    flower(bm, p, s * (2.55 + 0.01 * i) if i == 0 else s * (4.05 if i == 1 else 5.45), z1 + 0.95 + k * 0.4, 0.15, GOLD2, GOLD, 0.03)
            prism(bm, p(s * (w / 2 - 0.05), z1, 0.1), p(s * (w / 2 - 0.05), z2, 0.1), 0.22, n=8, mat=GOLD)
        for i in range(11):
            relief(bm, p, -w / 2 + w * (i + 0.5) / 11, z1 + 0.06, w / 11 - 0.1, 0.72)
        for i in range(28):
            panel(bm, p, -w / 2 + w * (i + 0.5) / 28, z2 - 0.62, w / 28 - 0.08, 0.46, GOLD, GOLD2, 0.0, 0.06, 0.05)
    slab(bm, x0, y0, x1, y1, z2 + 0.1, 0.18, 0.85, GOLD)
    # ---- the tall parapet: two rows of blind arches, then the long row of little domes
    zp, zt = z2 + 0.1, z0 + 10.6
    box(bm, x0 + 0.1, y0 + 0.1, x1 - 0.1, y1 - 0.1, zp, zt, GOLD)
    for p, w, name in sides(x0 + 0.1, y0 + 0.1, x1 - 0.1, y1 - 0.1):
        for i in range(14):
            a = -w / 2 + w * (i + 0.5) / 14
            opening(bm, p, a, zp + 0.2, w / 14 - 0.28, 1.15, GOLD2, GOLD2, GOLD, 0.07, "cusp", 0.0, 0.08)
            panel(bm, p, a, zp + 1.55, w / 14 - 0.1, 0.7, GOLD, GOLD2, 0.0, 0.06, 0.06)
        pf.beam(bm, p(-w / 2, zp + 1.45, 0.08), p(w / 2, zp + 1.45, 0.08), 0.12, 0.16, mat=GOLD)
        pf.beam(bm, p(-w / 2, zt, 0.1), p(w / 2, zt, 0.1), 0.24, 0.2, mat=GOLD)
        for i in range(19):
            a = -w / 2 + 1.5 + (w - 3.0) * i / 18
            q = p(a, zt + 0.1, -0.18)
            domelet(bm, q.x, q.y, q.z, 0.23, GOLD)
    # ---- the four corner kiosks on their raised blocks
    for sx in (x0 + 1.15, x1 - 1.15):
        for sy in (y0 + 1.15, y1 - 1.15):
            box(bm, sx - 1.2, sy - 1.2, sx + 1.2, sy + 1.2, zp, zt + 0.35, GOLD)
            slab(bm, sx - 1.2, sy - 1.2, sx + 1.2, sy + 1.2, zt + 0.45, 0.07, 0.12, GOLD)
            for p, w, name in sides(sx - 1.2, sy - 1.2, sx + 1.2, sy + 1.2):
                for a in (-0.56, 0.56):
                    relief(bm, p, a, zp + 0.25, 0.95, 1.15)
                    relief(bm, p, a, zp + 1.55, 0.95, 1.05)
            chhatri(bm, sx, sy, zt + 0.45, 1.12, 3.7, GOLD, DARK)
            for dx in (-1.05, 1.05):
                for dy in (-1.05, 1.05):
                    domelet(bm, sx + dx, sy + dy, zt + 0.45, 0.17, GOLD)
    # ---- the curved pediments, the small upper room and the great low dome
    for p, w, name in sides(x0 + 0.1, y0 + 0.1, x1 - 0.1, y1 - 0.1):
        bangla(bm, p, 0, zt - 0.35, 4.6, 1.0, 1.25, -0.35, 0.3, GOLD, GOLD2)
        opening(bm, p, 0, zt - 0.3, 2.6, 1.3, GOLD2, GOLD2, GOLD, 0.14, "cusp", 0.1, 0.12)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 - 0.2
    h = 3.5
    a0, a1, b0, b1 = cx - h, cx + h, cy - h, cy + h
    z4 = z0 + 12.9
    box(bm, a0, b0, a1, b1, zp, z4, GOLD)
    for p, w, name in sides(a0, b0, a1, b1):
        for a in (-2.2, 0.0, 2.2):
            opening(bm, p, a, zt - 0.1, 1.1, 1.5, DARK, GOLD2, GOLD, 0.13, "cusp", 0.0, 0.12)
        for i in range(12):
            panel(bm, p, -w / 2 + w * (i + 0.5) / 12, z4 - 0.42, w / 12 - 0.08, 0.3, GOLD, GOLD2, 0.0, 0.05, 0.05)
    slab(bm, a0, b0, a1, b1, z4 + 0.06, 0.1, 0.5, GOLD)
    for p, w, name in sides(a0, b0, a1, b1):
        bangla(bm, p, 0, z4 - 0.15, 3.2, 0.5, 0.7, -0.2, 0.45, GOLD, GOLD2)
        for i in range(12):
            q = p(-w / 2 + w * (i + 0.5) / 12, z4 + 0.12, -0.15)
            domelet(bm, q.x, q.y, q.z, 0.22, GOLD)
    for sx in (a0 + 0.1, a1 - 0.1):
        for sy in (b0 + 0.1, b1 - 0.1):
            prism(bm, (sx, sy, z4), (sx, sy, z4 + 0.8), 0.34, 0.28, 8, GOLD2)
            fluted(bm, sx, sy, z4 + 0.8, 0.45, 0.62, GOLD, 10, 8)
            kalash(bm, sx, sy, z4 + 1.37, 0.24, GOLD, False)
    lathe(bm, [(2.85, z4), (2.85, z4 + 0.4), (3.05, z4 + 0.5), (2.7, z4 + 0.62)], cx, cy, 32, GOLD2, False)
    lotus(bm, cx, cy, z4 + 0.5, 2.85, 0.8, 28, GOLD, 0.32)
    fluted(bm, cx, cy, z4 + 0.6, 2.8, 2.9, GOLD, 24, 16, 0.08, 0.075)
    lotus(bm, cx, cy, z4 + 3.4, 1.05, 0.5, 16, GOLD, 0.55, False)
    kalash(bm, cx, cy, z4 + 3.38, 0.95, GOLD)
    return z4 + 3.38 + 3.5 * 0.95


def causeway(bm):
    z = DECK
    box(bm, -3.7, 12.8, 2.7, 70.6, 0.15, z, MB)
    for i in range(16):                                                     # the piers and low arches under the deck
        y = 12.9 + i * 3.85
        box(bm, -3.55, y, 2.55, y + 0.85, -0.5, 0.2, MB2)
    for i in range(29):                                                     # floor squares
        y = 13.2 + i * 2.0
        for j, x in enumerate((-2.6, -1.05, 0.05, 1.6)):
            m = MB2 if j in (0, 3) else (INK if (i + j) % 2 else STONE)
            quad(bm, [V((x - 0.45, y, z + 0.015)), V((x + 0.45, y, z + 0.015)), V((x + 0.45, y + 1.0, z + 0.015)), V((x - 0.45, y + 1.0, z + 0.015))], m)
    for x in (-3.55, 2.55):
        lattice_rail(bm, (x, 13.0), (x, 70.4), z, MB, post=3.6, h=1.0)
        for i in range(16):
            y = 14.8 + i * 3.6
            lamp_post(bm, x - 0.45 if x < 0 else x + 0.45, y, z, GOLD, LAMP, MB, 2.0)
            if i % 2 == 0:
                pf.glow(*W(x, y, z + 2.8), 2.0, 0.35)


    # the light canopy the pilgrims queue under
    slab(bm, -3.75, 13.2, 2.75, 70.4, z + 3.75, 0.08, 0.25, MB)
    for x in (-4.0, 3.0):
        pf.beam(bm, V((x, 13.2, z + 3.62)), V((x, 70.4, z + 3.62)), 0.08, 0.22, mat=GOLD)
    for i in range(16):
        y = 13.4 + i * 3.8
        for x in (-3.45, 2.45):
            prism(bm, (x, y, z + 1.0), (x, y, z + 3.7), 0.055, n=6, mat=GOLD)


def deori(bm):
    """Darshani Deori, the gateway at the land end of the causeway: two storeys of inlaid marble, silver doors, gilded roof."""
    z = DECK
    y0, y1 = 70.6, 78.4
    cx = -0.5
    for sx in (-1, 1):
        xa, xb = sorted((cx + sx * 2.1, cx + sx * 9.6))
        box(bm, xa, y0, xb, y1, -0.4, z + 7.6, MB)
    box(bm, cx - 2.1, y0, cx + 2.1, y1, z + 3.9, z + 7.6, MB)
    box(bm, cx - 2.1, y0, cx + 2.1, y1, -0.4, z, MB2)
    for p, w, name in ((frame((cx, y1, 0), (0, 1)), 19.2, "front"), (frame((cx, y0, 0), (0, -1)), 19.2, "back")):
        opening(bm, p, 0, z, 4.1, 3.9, None, MB2, MB2, 0.22, "cusp", 0.0, 0.4)
        opening(bm, p, 0, z, 4.1, 3.9, None, GOLD, GOLD, 0.34, "cusp", 0.0, 0.14)
        for s in (-1, 1):
            quad(bm, [p(s * 2.1, z, -0.3), p(s * 1.2, z, -1.6), p(s * 1.2, z + 3.4, -1.6), p(s * 2.1, z + 3.4, -0.3)][::s], SILVER)
            for a in (s * 4.3, s * 7.5):
                opening(bm, p, a, z + 0.9, 1.6, 2.9, DARK, MB2, MB2, 0.18, "cusp", 0.0, 0.25)
                panel(bm, p, a, z + 0.08, 2.4, 0.7, MB2, MB)
                flower(bm, p, a, z + 0.43, 0.3, INR, ING)
                opening(bm, p, a, z + 5.0, 1.35, 2.0, DARK, MB2, GOLD, 0.16, "cusp", 0.0, 0.14)
                for dx in (-1.25, 1.25):
                    for k in range(8):
                        flower(bm, p, a + dx, z + 0.6 + k * 0.85, 0.17, INR, ING, 0.01)
        jharokha(bm, p, 0, z + 5.6, 3.0, 1.6, 0.6, GOLD, GOLD2, DARK, 3)
    for p, w, name in ((frame((cx + 9.6, (y0 + y1) / 2, 0), (1, 0)), 7.8, "r"), (frame((cx - 9.6, (y0 + y1) / 2, 0), (-1, 0)), 7.8, "l")):
        for a in (-2.2, 2.2):
            opening(bm, p, a, z + 0.9, 1.4, 2.8, DARK, MB2, MB2, 0.18, "cusp", -0.01, 0.22)
            panel(bm, p, a, z + 0.74, 1.9, 0.18, MB2, MB2, -0.02, 0.05, 0.14)
            opening(bm, p, a, z + 4.9, 1.2, 2.0, DARK, MB2, MB2, 0.16, "cusp", -0.01)
            panel(bm, p, a, z + 4.74, 1.9, 0.18, MB2, MB2, -0.02, 0.05, 0.14)
    for zz, over in ((z + 4.55, 0.3), (z + 7.6, 0.6)):
        slab(bm, cx - 9.6, y0, cx + 9.6, y1, zz, 0.14, over, MB2)
    zp = z + 7.74
    for p, w, name in sides(cx - 9.6, y0, cx + 9.6, y1):
        n = int(w / 1.25)
        for i in range(n):
            a = -w / 2 + w * (i + 0.5) / n
            panel(bm, p, a, zp, w / n - 0.12, 0.75, MB, MB2, -0.18, 0.1, 0.15)
            q = p(a, zp + 0.75, -0.1)
            domelet(bm, q.x, q.y, q.z, 0.17, GOLD, MB)
    for sx in (-8.5, 8.5):
        for sy in (y0 + 1.1, y1 - 1.1):
            chhatri(bm, cx + sx, sy, zp, 0.85, 2.9, GOLD, DARK, MB)
    # the middle pavilion with its gilded curved roof
    box(bm, cx - 3.4, y0 + 1.2, cx + 3.4, y1 - 1.2, zp, zp + 2.0, MB)
    for p, w, name in sides(cx - 3.4, y0 + 1.2, cx + 3.4, y1 - 1.2):
        for a in (-w / 3.4, 0, w / 3.4):
            opening(bm, p, a, zp + 0.25, min(1.2, w / 4.4), 1.4, DARK, MB2, GOLD, 0.14, "cusp")
    n = 16
    for i in range(n):
        u0, u1 = i / n, (i + 1) / n
        for yy0, yy1, k0, k1 in ((y0 + 0.7, (y0 + y1) / 2, 0.0, 1.0), ((y0 + y1) / 2, y1 - 0.7, 1.0, 0.0)):
            pt = lambda u, yy, k: V((cx - 3.9 + 7.8 * u, yy, zp + 2.0 + 0.5 * math.sin(math.pi * u) ** 0.8 + k * 1.5 * math.sin(math.pi * u) ** 0.35 + 0.15 * k))
            quad(bm, [pt(u0, yy0, k0), pt(u1, yy0, k0), pt(u1, yy1, k1), pt(u0, yy1, k1)], MB, True)
    for sy, ny in ((y0 + 0.7, -1), (y1 - 0.7, 1)):
        pts = [V((cx - 3.9 + 7.8 * i / n, sy, zp + 2.0 + 0.5 * math.sin(math.pi * i / n) ** 0.8)) for i in range(n + 1)]
        quad(bm, pts[::-ny] + [V((cx, sy, zp + 1.9))], MB2)
    for x in (-2.6, 0, 2.6):
        u = (x + 3.9) / 7.8
        kalash(bm, cx + x, (y0 + y1) / 2, zp + 2.1 + 2.0 * math.sin(math.pi * u) ** 0.6, 0.45, GOLD)


def mats():
    warm = (1.0, 0.66, 0.30)
    return [mat("gt_marble", (0.80, 0.78, 0.72), 0.45, 0.0, (0.86, 0.86, 0.90), 0.12), mat("gt_marbleb", (0.62, 0.58, 0.50), 0.55, 0.0, (0.86, 0.86, 0.90), 0.08),
            mat("gt_gold", (1.0, 0.575, 0.045), 0.23, 0.72, (1.0, 0.40, 0.02), 0.28), mat("gt_goldb", (0.66, 0.27, 0.008), 0.33, 0.68, (1.0, 0.32, 0.01), 0.13),
            mat("gt_dark", (0.045, 0.028, 0.015), 0.5, 0.0, (1.0, 0.48, 0.09), 0.3), mat("gt_silver", (0.62, 0.61, 0.58), 0.3, 0.9, warm, 0.25),
            mat("gt_inlayred", (0.36, 0.045, 0.03), 0.4), mat("gt_inlaygreen", (0.04, 0.17, 0.09), 0.4), mat("gt_inlayblack", (0.05, 0.05, 0.06), 0.4),
            mat("gt_lamp", (0.9, 0.86, 0.7), 0.3, 0.0, (1.0, 0.72, 0.34), 1.3), mat("gt_glass", (0.05, 0.07, 0.09), 0.2, 0.0, warm, 0.5), mat("gt_redstone", (0.42, 0.14, 0.09), 0.6, 0.0, warm, 0.1), mat("gt_blue", (0.015, 0.10, 0.34), 0.5), mat("gt_carpet", (0.33, 0.015, 0.012), 0.95), mat("gt_mat", (0.30, 0.17, 0.065), 0.95)]


def build(mp):
    M = mats()
    b = bmesh.new()
    top = temple(b)
    done("gt_harmandir", b, M, BEAR, AT)
    b = bmesh.new()
    prism(b, (-7.6, 4.0, DECK), (-7.6, 4.0, DECK + 15.0), 0.07, 0.04, 6, GOLD)
    done("gt_flagpole", b, M, BEAR, AT)
    pf.flag(W(-7.6, 4.0, DECK + 13.4), W(-7.6, 4.0, DECK + 14.9), 1.9, [(0.88, 0.30, 0.01)])
    b = bmesh.new()
    causeway(b)
    done("gt_causeway", b, M, BEAR, AT)
    b = bmesh.new()
    deori(b)
    done("gt_deori", b, M, BEAR, AT)
    import around
    around.build(types.SimpleNamespace(**globals()), M, mp)
    return {"height": round(top, 2), "measures": {"first_floor_roof": 8.1, "platform_width": 21.4, "causeway_length": 57.8, "pool_long": 150.0, "pool_short": 145.5}}
