"""Rough volcanic stone shapes: coursed faces, talud-tablero platforms and stairs.

Faces are real geometry: every course is a row of stones, each stone its own quad with its own shade,
stepped a little proud of the row above, so the courses show in Blender and on the page."""
import math, os, random
from mathutils import Vector as V

rnd = random.Random(11)
# PF_STONE_LIGHT=1 lays the stones much bigger: the same shapes with a fraction of the faces, for `pf inspect` (memory)
K = 12.0 if os.environ.get("PF_STONE_LIGHT") == "1" else 1.0
RISER = None                  # material index for stair risers (set by the model): darker, so the steps read


def quad(bm, pts, m, smooth=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = m, smooth
    return f


def _noise(x, y, z):
    return (math.sin(x * 0.071 + y * 0.053) + math.sin(y * 0.117 - z * 0.23 + 1.7) + math.sin((x - y) * 0.031 + z * 0.41) + 1.3 * math.sin(x * 0.29 + z * 0.9) * math.sin(y * 0.33 - z * 0.7)) / 3.0


def pick(pal, p):
    """A palette is a list of material indices from dark to light: big soft patches plus stone to stone scatter."""
    t = 0.5 + _noise(p.x, p.y, p.z) * 0.75 + rnd.uniform(-0.28, 0.28)
    return pal[max(0, min(len(pal) - 1, int(t * len(pal))))]


def face(bm, a, b, c, d, pal, course=0.75, stone=1.5, proud=0.09, jitter=0.07, tenons=0.0, tenon_mat=None):
    """A sloping wall: a, b along the foot (left to right seen from outside), c above b, d above a."""
    a, b, c, d = V(a), V(b), V(c), V(d)
    course, stone = course * K * 1.15, stone * K * 1.45
    n = (b - a).cross(d - a)
    if n.length < 1e-6:
        n = (b - a).cross(c - a)
    n.normalize()
    height = ((d - a).length + (c - b).length) / 2
    rows = max(1, int(round(height / course)))
    for r in range(rows):
        t0, t1 = r / rows, (r + 1) / rows
        l0, r0 = a.lerp(d, t0), b.lerp(c, t0)
        l1, r1 = a.lerp(d, t1), b.lerp(c, t1)
        width = max((r0 - l0).length, (r1 - l1).length)
        k = max(1, int(round(width / stone)))
        us = [0.0] + [(i + rnd.uniform(-0.25, 0.25)) / k for i in range(1, k)] + [1.0]
        for u0, u1 in zip(us, us[1:]):
            out = n * (proud + rnd.uniform(-jitter, jitter) * 0.5)
            p0, p1 = l0.lerp(r0, u0) + out, l0.lerp(r0, u1) + out
            p2, p3 = l1.lerp(r1, u1) + out * 0.25, l1.lerp(r1, u0) + out * 0.25
            m = pick(pal, p0)
            quad(bm, [p0, p1, p2, p3], m)
            if tenons and rnd.random() < tenons and r % 3 == 1 and (p1 - p0).length > 0.6:
                mid = (p0 + p1 + p2 + p3) / 4
                stud(bm, mid, (b - a).normalized(), n, 0.22, 0.4, tenon_mat if tenon_mat is not None else m)
        # the little shelf on top of the course, which catches the sun
        quad(bm, [l1 + n * (proud * 0.25), r1 + n * (proud * 0.25), r1, l1], pal[len(pal) // 2])


def rubble(bm, a, b, c, d, pal, cell=9.0, relief=0.0):
    """A sloping wall of irregular stones: a grid whose corners are shaken, so no course line runs straight."""
    a, b, c, d = V(a), V(b), V(c), V(d)
    cell *= K
    n = (b - a).cross(d - a)
    if n.length < 1e-6:
        n = (b - a).cross(c - a)
    n.normalize()
    rows = max(1, int(round(((d - a).length + (c - b).length) / 2 / (cell * 0.85))))
    k = max(1, int(round(max((b - a).length, (c - d).length) / cell)))
    P = []
    for j in range(rows + 1):
        row = []
        for i in range(k + 1):
            u = (i + (rnd.uniform(-0.38, 0.38) if 0 < i < k else 0)) / k
            v = (j + (rnd.uniform(-0.38, 0.38) if 0 < j < rows else 0)) / rows
            p = a.lerp(d, v).lerp(b.lerp(c, v), u)
            row.append(p + n * (0.1 + rnd.uniform(-relief, relief) * 0.5))
        P.append(row)
    for j in range(rows):
        for i in range(k):
            q = [P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]]
            t = 0.5 + _noise(q[0].x, q[0].y, q[0].z) * 0.5 + rnd.uniform(-0.5, 0.5)
            quad(bm, q, pal[max(0, min(len(pal) - 1, int(t * len(pal))))])


def stud(bm, p, along, n, size, out, m):
    u, w = along * size / 2, n.cross(along).normalized() * size / 2
    o = n * out
    base = [p - u - w, p + u - w, p + u + w, p - u + w]
    tip = [q + o for q in base]
    quad(bm, tip, m)
    for i in range(4):
        j = (i + 1) % 4
        quad(bm, [base[i], base[j], tip[j], tip[i]], m)


class Frame:
    """A local frame on the ground: u across (to the right seen from the front), w into the building from the front, z up."""

    def __init__(self, cx, cy, bearing, z=0.0):
        """`bearing` is the compass direction the front looks."""
        b = math.radians(bearing)
        self.o = V((cx, cy, z))
        self.f = V((math.sin(b), math.cos(b), 0))              # out of the front
        self.u = V((-math.cos(b), math.sin(b), 0))             # to the right, seen from the front
        self.z = V((0, 0, 1))

    def p(self, u, w, z):
        """u right, w back from the centre (negative = toward the front), z above the frame's ground."""
        return self.o + self.u * u - self.f * w + self.z * z


def corners(F, u0, u1, w0, w1, z):
    return [F.p(u0, w0, z), F.p(u1, w0, z), F.p(u1, w1, z), F.p(u0, w1, z)]


def tier(bm, F, lo, hi, z0, z1, pal, top=None, loose=False, **kw):
    """A sloping platform body: lo and hi are (u0, u1, w0, w1) at z0 and z1."""
    A, B = corners(F, *lo, z0), corners(F, *hi, z1)
    for i in range(4):
        j = (i + 1) % 4
        if loose:
            rubble(bm, A[i], A[j], B[j], B[i], pal)
        else:
            face(bm, A[i], A[j], B[j], B[i], pal, **kw)
    if top is not None:
        paved(bm, F, hi, z1, top)


def paved(bm, F, r, z, pal, cell=5.0):
    cell = cell * K * 1.7
    u0, u1, w0, w1 = r
    ku, kw_ = max(1, int((u1 - u0) / cell)), max(1, int((w1 - w0) / cell))
    for i in range(ku):
        for j in range(kw_):
            a, b = u0 + (u1 - u0) * i / ku, u0 + (u1 - u0) * (i + 1) / ku
            c, d = w0 + (w1 - w0) * j / kw_, w0 + (w1 - w0) * (j + 1) / kw_
            q = [F.p(a, c, z), F.p(b, c, z), F.p(b, d, z), F.p(a, d, z)]
            quad(bm, q, pick(pal, q[0]))


def shrink(r, d):
    return (r[0] + d, r[1] - d, r[2] + d, r[3] - d)


def box(bm, F, u0, u1, w0, w1, z0, z1, m, top=None, bottom=False):
    A, B = corners(F, u0, u1, w0, w1, z0), corners(F, u0, u1, w0, w1, z1)
    for i in range(4):
        j = (i + 1) % 4
        quad(bm, [A[i], A[j], B[j], B[i]], m)
    quad(bm, B, top if top is not None else m)
    if bottom:
        quad(bm, A[::-1], m)


def stair(bm, F, u0, u1, w0, z0, w1, z1, m_step, m_side, alfarda=1.4, rise=0.3):
    """A flight from (w0, z0) at the foot to (w1, z1) at the head, with a sloping stone beam (alfarda) each side."""
    n = max(2, int(round((z1 - z0) / rise)))
    dz, dw = (z1 - z0) / n, (w1 - w0) / n
    for i in range(n):
        a, b, zz = w0 + dw * i, w0 + dw * (i + 1), z0 + dz * (i + 1)
        quad(bm, [F.p(u0, a, zz - dz), F.p(u1, a, zz - dz), F.p(u1, a, zz), F.p(u0, a, zz)], m_side if RISER is None else RISER)
        quad(bm, [F.p(u0, a, zz), F.p(u1, a, zz), F.p(u1, b, zz), F.p(u0, b, zz)], m_step)
    if not alfarda:
        return
    for a, b in ((u0 - alfarda, u0), (u1, u1 + alfarda)):
        lift = 0.55
        top = [F.p(a, w0, z0 + lift), F.p(b, w0, z0 + lift), F.p(b, w1, z1 + lift), F.p(a, w1, z1 + lift)]
        low = [F.p(a, w0, z0 - 0.6), F.p(b, w0, z0 - 0.6), F.p(b, w1, z0 - 0.6), F.p(a, w1, z0 - 0.6)]
        quad(bm, top, m_side)
        quad(bm, [low[0], low[1], top[1], top[0]], m_side)
        quad(bm, [low[1], low[2], top[2], top[1]], m_side)
        quad(bm, [low[3], low[0], top[0], top[3]], m_side)
        quad(bm, [low[2], low[3], top[3], top[2]], m_side)


def talud_tablero(bm, F, r, z0, talud, tablero, pal, trim, top=None, inset=None, course=1.1, stone=2.6):
    """One body of the Teotihuacan kind: a sloping foot (talud), then an upright panel (tablero) in a proud frame.
    r is the footprint (u0, u1, w0, w1) at the foot. Returns the top footprint and height."""
    inset = talud * 0.75 if inset is None else inset
    mid = shrink(r, inset)
    z1 = z0 + talud
    tier(bm, F, r, mid, z0, z1, pal, course=course, stone=stone)
    z2 = z1 + tablero
    lip = min(0.28, tablero * 0.18)
    tier(bm, F, mid, mid, z1, z2, pal, course=max(0.5, tablero / 2.5), stone=stone, proud=0.03, jitter=0.03)
    o = shrink(mid, -0.22)
    # the frame: a cornice top and bottom, and uprights at the corners and along long sides
    for za, zb in ((z1, z1 + lip), (z2 - lip, z2)):
        u0, u1, w0, w1 = o
        for x0, x1, y0, y1 in ((u0, u1, w0, w0 + 0.45), (u0, u1, w1 - 0.45, w1), (u0, u0 + 0.45, w0 + 0.45, w1 - 0.45), (u1 - 0.45, u1, w0 + 0.45, w1 - 0.45)):
            box(bm, F, x0, x1, y0, y1, za, zb, trim, bottom=True)
    u0, u1, w0, w1 = o
    nu = max(1, int((u1 - u0) / 9.0))
    nw = max(1, int((w1 - w0) / 9.0))
    for i in range(nu + 1):
        x = u0 + (u1 - u0 - 0.35) * i / nu
        for y0, y1 in ((w0, w0 + 0.35), (w1 - 0.35, w1)):
            box(bm, F, x, x + 0.35, y0, y1, z1 + lip, z2 - lip, trim)
    for i in range(1, nw):
        y = w0 + (w1 - w0) * i / nw
        for x0, x1 in ((u0, u0 + 0.35), (u1 - 0.35, u1)):
            box(bm, F, x0, x1, y, y + 0.35, z1 + lip, z2 - lip, trim)
    if top is not None:
        paved(bm, F, mid, z2, top)
    return mid, z2
