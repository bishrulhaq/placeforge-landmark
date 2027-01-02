"""Chrysler Building, New York. Tip 318.9 m, roof 282 m. Local +x points east (toward Third Avenue), local +y
uptown (compass 29); Lexington Avenue is the west side, 42nd Street the south side. Lower setbacks follow the
OpenStreetMap building parts; the shaft, crown, ornaments and entrances follow the photos in refs/."""
import bmesh, bpy, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

BEAR, AT = 29.0, (0.0, 0.0)
H = 318.9
# the plot, and small discs along the Lexington pavement so no generated street tree stands before the great doorway
KEEP_OUT = [(0.0, 0.0, 36.0)] + [(x * math.cos(math.radians(BEAR)) + y * math.sin(math.radians(BEAR)),
                                  -x * math.sin(math.radians(BEAR)) + y * math.cos(math.radians(BEAR)), 9.0)
                                 for x in (-38.0, -49.0) for y in range(-30, 21, 10)]
MEASURES = {"roof_height": 282.0, "eagle_level": 214.0, "frieze_level": 107.0}
FL = 3.56                                   # 274 m top floor / 77 floors
BRICK, GREY, BLACK, MARBLE, GRANITE, ALU, STEEL, STEEL2, BRIGHT, ROOF, TUBE, RED = range(12)
GLASS, BLIND, LIT = 0, 1, 2
rnd = random.Random(1930)

# half widths of the shaft: east-west and north-south, and of the cross arms at its top
SX, SY, ARM = 14.5, 17.5, 9.5
# the crown, from the photos: (apex height, half width, distance of its face from the axis). Row 0 is the brick gable.
CROWN = [(243.0, 6.9, 13.2), (249.5, 9.0, 11.6), (256.5, 8.2, 10.4), (263.5, 7.2, 9.0), (270.0, 6.0, 7.4),
         (276.0, 4.7, 5.6), (282.0, 3.3, 3.9), (288.0, 2.0, 2.5)]
TRI = [0, 8, 5, 5, 5, 3, 3, 1]               # triangular windows counted on each terrace (cc_32)
RISE = 1.3                                    # arch height over half width
BASE_Z = 213.0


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

    def poly(self, bm, pts, d, m):
        """A flat shape on the wall: pts are (s, z), counterclockwise seen from outside."""
        f = bm.faces.new([bm.verts.new(self.pt(s, z, d)) for s, z in pts])
        f.material_index = m

    def quad(self, bm, s0, s1, z0, z1, d, m):
        self.poly(bm, ((s0, z0), (s1, z0), (s1, z1), (s0, z1)), d, m)

    def bar(self, bm, s0, s1, z0, z1, d, m, d0=0.0):
        """A box standing d proud of the wall (no back face)."""
        self.slab(bm, ((s0, z0), (s1, z0), (s1, z1), (s0, z1)), d, m, d0)

    def slab(self, bm, pts, d, m, d0=0.0):
        a = [bm.verts.new(self.pt(s, z, d0)) for s, z in pts]
        b = [bm.verts.new(self.pt(s, z, d)) for s, z in pts]
        bm.faces.new(b).material_index = m
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((a[i], a[j], b[j], b[i])).material_index = m


def faces(pts):
    return [Face(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]


def box_pts(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def prismz(bm, pts, z0, z1, m, top=ROOF):
    A = [bm.verts.new((x, y, z0)) for x, y in pts]
    B = [bm.verts.new((x, y, z1)) for x, y in pts]
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((A[i], A[j], B[j], B[i])).material_index = m
    bm.faces.new(B).material_index = top
    bm.faces.new(A[::-1]).material_index = m


def window(wm, f, s0, s1, z0, z1, d=0.06, lit=0.16):
    r = rnd.random()
    f.quad(wm, s0, s1, z0, z1, d, LIT if r < lit else BLIND if r < lit + 0.17 else GLASS)


def parapet(bm, pts, z, m=MARBLE, h=1.2, d=0.3):
    for f in faces(pts):
        f.bar(bm, -d, f.L + d, z - 0.5, z + h, d, m, -0.25)


# ---------------------------------------------------------------- the lower floors
def punched(bm, wm, f, z0, z1, bay=3.1, win=1.85, strip=True):
    """White brick with a regular grid of flush windows and thin marble strips (the basket weave)."""
    n = int((f.L - 1.2) / bay)
    if n < 1:
        return
    off = (f.L - n * bay) / 2
    for i in range(int((z1 - z0 - 0.5) / FL)):
        z = z0 + 0.9 + i * FL
        for k in range(n):
            a = off + k * bay + (bay - win) / 2
            window(wm, f, a, a + win, z, z + 2.05)
        if strip:
            f.quad(bm, 0.05, f.L - 0.05, z - 0.42, z - 0.12, 0.03, MARBLE)
            if i % 2 == 0:
                f.quad(bm, 0.05, f.L - 0.05, z + 2.2, z + 2.34, 0.03, GREY)
    if strip:
        for k in range(n + 1):
            a = off + k * bay
            f.quad(bm, a - 0.12, a + 0.12, z0 + 0.3, z1 - 0.3, 0.045, MARBLE)


def vertical(bm, wm, f, z0, z1, bay=3.4):
    """The second setback: white piers, window strips with aluminium spandrels."""
    n = int((f.L - 1.0) / bay)
    if n < 1:
        return
    off = (f.L - n * bay) / 2
    for k in range(n):
        a = off + k * bay + 0.7
        b = a + bay - 1.4
        f.quad(bm, a, b, z0 + 0.4, z1 - 1.4, 0.04, ALU)
        z = z0 + 0.9
        while z + 2.1 < z1 - 1.3:
            window(wm, f, a + 0.12, (a + b) / 2 - 0.05, z, z + 2.1, 0.08)
            window(wm, f, (a + b) / 2 + 0.05, b - 0.12, z, z + 2.1, 0.08)
            f.poly(bm, (((a + b) / 2 - 0.75, z - 1.15), ((a + b) / 2 + 0.75, z - 1.15), ((a + b) / 2, z - 0.15)), 0.09, BRIGHT)
            z += FL
        f.bar(bm, a - 0.55, a - 0.05, z0, z1 - 0.6, 0.35, BRICK)
        f.bar(bm, b + 0.05, b + 0.55, z0, z1 - 0.6, 0.35, BRICK)


def banded(bm, wm, f, z0, z1):
    """The third setback: grey and black brick bands, and the zigzag at its head."""
    n = int((f.L - 1.0) / 2.7)
    if n < 1:
        return
    off = (f.L - n * 2.7) / 2
    z = z0 + 0.9
    while z + 2.0 < z1 - 4.0:
        for k in range(n):
            window(wm, f, off + k * 2.7 + 0.45, off + k * 2.7 + 2.25, z, z + 1.9)
        f.quad(bm, 0.05, f.L - 0.05, z - 0.95, z - 0.35, 0.03, GREY)
        f.quad(bm, 0.05, f.L - 0.05, z - 1.4, z - 1.15, 0.035, BLACK)
        z += FL
    m = max(1, int(f.L / 3.0))
    w = f.L / m
    for k in range(m):                       # zigzag teeth of dark brick
        f.poly(bm, ((k * w + 0.1, z1 - 3.9), ((k + 1) * w - 0.1, z1 - 3.9), ((k + 0.5) * w, z1 - 0.9)), 0.04, GREY)
        f.poly(bm, ((k * w + 0.75, z1 - 3.9), ((k + 1) * w - 0.75, z1 - 3.9), ((k + 0.5) * w, z1 - 2.2)), 0.07, BRICK)
    f.quad(bm, 0.05, f.L - 0.05, z1 - 4.3, z1 - 4.0, 0.035, BLACK)


def pineapple(bm, x, y, z):
    """The nine foot steel ornament at the corners of the 24th floor."""
    lathe(bm, [(0.45, z), (0.35, z + 0.5), (0.8, z + 1.2), (0.65, z + 1.9), (0.3, z + 2.4), (0.04, z + 2.75)], x, y, 10, BRIGHT, False)
    for a in range(0, 360, 45):
        u = pol(1, a)
        prism(bm, V((x, y, z + 0.4)) + u * 0.4, V((x, y, z + 2.1)) + u * 0.95, 0.16, 0.03, 4, STEEL, False, True)


NW = [(-31.7, 12.0), (29.0, 12.0), (31.6, 30.4), (-31.7, 30.4)]
SW = [(-31.8, -32.1), (20.2, -32.1), (22.6, -13.5), (-31.8, -13.5)]
PLOT = [(-31.8, -32.1), (20.2, -32.1), (22.6, -13.5), (29.0, 12.0), (31.6, 30.4), (-31.7, 30.4), (-31.8, 12.0), (-31.8, -13.5)]


def lower(bm, wm, om):
    # floors 1 to 4 cover the whole lot: black granite at the street, white marble above
    prismz(bm, PLOT, -0.6, 15.0, MARBLE)
    for f in faces(PLOT):
        f.bar(bm, -0.06, f.L + 0.06, -0.6, 5.6, 0.14, GRANITE, -0.05)
        f.bar(bm, -0.1, f.L + 0.1, 5.6, 6.0, 0.3, STEEL, -0.05)
        n = int((f.L - 1.0) / 4.2)
        if n < 1:
            continue
        off = (f.L - n * 4.2) / 2
        for k in range(n):
            a = off + k * 4.2 + 0.45
            f.quad(bm, a, a + 3.3, 0.45, 4.6, 0.16, STEEL)                  # Nirosta shop frames
            for j in range(3):
                window(wm, f, a + 0.1 + j * 1.065, a + 1.05 + j * 1.065, 0.55, 4.45, 0.19, 0.55)
            for i in range(3):
                z = 6.6 + i * 2.8
                window(wm, f, a + 0.3, a + 1.6, z, z + 2.0)
                window(wm, f, a + 1.75, a + 3.05, z, z + 2.0)
            f.poly(bm, ((a + 0.6, 6.5), (a + 1.65, 6.05), (a + 2.7, 6.5)), 0.05, BRIGHT)
        f.bar(bm, -0.1, f.L + 0.1, 14.6, 15.3, 0.3, MARBLE, -0.05)
    # the two wings that step back to the north and south; the light courts stay open on the west and east
    for pts, z0, z1 in ((NW, 15.0, 55.0), (SW, 15.0, 55.0),
                        (box_pts(-26.0, 12.0, 26.0, 24.8), 55.0, 65.0), (box_pts(-26.0, -25.9, 21.0, -13.5), 55.0, 65.0)):
        prismz(bm, pts, z0 - 0.4, z1, BRICK)
        for f in faces(pts):
            punched(bm, wm, f, z0, z1)
        parapet(bm, pts, z1)
    core = box_pts(-14.5, -20.0, 14.5, 20.0)
    prismz(bm, core, 14.6, 80.2, BRICK)
    for f in faces(core):
        punched(bm, wm, f, 15.0, 80.0)
    for pts in (box_pts(-23.2, 11.9, 23.4, 22.0), box_pts(-23.2, -23.5, 21.4, -13.5)):        # second setback, to floor 23
        prismz(bm, pts, 64.6, 80.0, BRICK)
        for f in faces(pts):
            vertical(bm, wm, f, 65.0, 80.0)
        parapet(bm, pts, 80.0)
        for x, y in pts:
            if abs(x) > 15:
                pineapple(om, x - math.copysign(0.7, x), y - math.copysign(0.7, y), 81.2)
    d = box_pts(-17.0, -21.0, 17.0, 21.0)                                                     # third setback, floors 24 to 27
    prismz(bm, d, 79.8, 96.5, BRICK)
    for f in faces(d):
        banded(bm, wm, f, 80.0, 96.5)
    parapet(bm, d, 96.5, MARBLE, 0.8)


# ---------------------------------------------------------------- floor 31: the frieze of wheels and the radiator caps
def wheel(bm, f, s, z, r):
    def ring(r0, r1, d, m, a0=0.0, a1=360.0, n=20):
        for i in range(n):
            u, w = math.radians(a0 + (a1 - a0) * i / n), math.radians(a0 + (a1 - a0) * (i + 1) / n)
            f.poly(bm, ((s + r0 * math.cos(u), z + r0 * math.sin(u)), (s + r1 * math.cos(u), z + r1 * math.sin(u)),
                        (s + r1 * math.cos(w), z + r1 * math.sin(w)), (s + r0 * math.cos(w), z + r0 * math.sin(w))), d, m)
    ring(0.95, 1.5, 0.07, GREY)
    ring(0.7, 0.95, 0.09, MARBLE)
    ring(0.38, 0.7, 0.07, GREY)
    f.slab(bm, [(s + 0.38 * math.cos(i * math.pi / 6), z + 0.38 * math.sin(i * math.pi / 6)) for i in range(12)], 0.3, BRIGHT, 0.0)
    ring(1.65, 2.05, 0.06, GREY, 25.0, 155.0, 10)                                              # the mudguard


def thirtyfirst(bm, wm, om):
    e = box_pts(-15.0, -19.6, 15.0, 19.6)
    prismz(bm, e, 96.3, 107.0, BRICK)
    for f in faces(e):
        for z in (97.4,):
            n = int((f.L - 2.0) / 2.7)
            off = (f.L - n * 2.7) / 2
            for k in range(n):
                window(wm, f, off + k * 2.7 + 0.5, off + k * 2.7 + 2.2, z, z + 1.9)
        f.quad(bm, 0.05, f.L - 0.05, 99.9, 100.3, 0.03, BLACK)
        f.quad(bm, 0.05, f.L - 0.05, 106.2, 106.6, 0.03, GREY)
        n = int((f.L - 3.0) / 4.6)
        off = (f.L - n * 4.6) / 2
        for k in range(n):
            wheel(bm, f, off + (k + 0.5) * 4.6, 102.9, 1.5)
        for k in range(n + 1):
            f.quad(bm, off + k * 4.6 - 0.25, off + k * 4.6 + 0.25, 100.4, 106.0, 0.04, GREY)
    parapet(bm, e, 107.0, STEEL, 0.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            radiator_cap(bm, om, sx, sy)


def radiator_cap(bm, om, sx, sy):
    """The corner swells out and carries a winged steel radiator cap, about 4.6 m (15 feet) across."""
    u = V((sx, sy, 0)).normalized()
    w = V((-u.y, u.x, 0))
    c = V((sx * 15.0, sy * 19.6, 0))
    rings = []
    for out, half, z in ((-1.2, 1.5, 98.0), (-0.9, 1.3, 103.0), (0.0, 1.0, 105.5), (0.9, 0.85, 107.0)):
        p = c + u * out + V((0, 0, z))
        rings.append([p - u * 1.2 - w * half, p + u * 0.4 - w * half * 0.6, p + u * 0.4 + w * half * 0.6, p - u * 1.2 + w * half])
    loft(bm, rings, BRICK)
    q = c + u * 1.3
    lathe(om, [(0.55, 105.6), (0.75, 106.8), (1.35, 108.2), (1.7, 108.7), (1.75, 109.2), (1.35, 109.5), (0.05, 109.7)], q.x, q.y, 16, STEEL, True)
    head = q + V((0, 0, 110.5))
    prism(om, head - u * 0.7, head + u * 0.8, 0.85, 0.7, 12, BRIGHT, True, True)
    prism(om, head + u * 0.75, head + u * 1.2, 0.85, 0.85, 12, STEEL, True, True)       # the threaded cap end
    prism(om, head + u * 1.2, head + u * 1.4, 0.45, 0.3, 12, BRIGHT, True, True)
    for side in (-1, 1):                     # the wings: four long feathers stacked and swept back, 15 feet tip to tip
        for k in range(4):
            a = head + w * side * 0.55 - u * (0.1 + k * 0.12) + V((0, 0, 0.75 - k * 0.42))
            b = a + w * side * (1.85 - k * 0.22) - u * (0.55 + k * 0.08) + V((0, 0, 0.75))
            rings = [[a + u * 0.14, a - u * 0.14, a - u * 0.14 + V((0, 0, 0.36)), a + u * 0.14 + V((0, 0, 0.36))],
                     [b + u * 0.10, b - u * 0.10, b - u * 0.10 + V((0, 0, 0.34)), b + u * 0.10 + V((0, 0, 0.34))]]
            if side < 0:                   # the mirrored wing: keep its faces looking out
                rings = [r[::-1] for r in rings]
            loft(om, rings, BRIGHT if k % 2 == 0 else STEEL)


# ---------------------------------------------------------------- the shaft, floors 31 to 61
def shaft_face(bm, wm, f, z0, z1):
    """Three groups of window strips between white piers; corners banded in black brick."""
    mid = f.L / 2
    for c in (-5.9, 0.0, 5.9):
        a, b = mid + c - 1.9, mid + c + 1.9
        z = z0 + 1.0
        while z + 2.0 < z1:
            window(wm, f, a + 0.15, a + 1.75, z, z + 2.0)
            window(wm, f, b - 1.75, b - 0.15, z, z + 2.0)
            for j in range(6):                                              # striped spandrels, grey and white brick
                s = a + 0.2 + j * 0.62
                f.quad(bm, s, s + 0.3, z - 1.45, z - 0.06, 0.04, GREY)
            z += FL
        f.bar(bm, mid + c - 0.16, mid + c + 0.16, z0, z1, 0.22, MARBLE)
    for c in (-2.95, 2.95, -8.65, 8.65):
        f.bar(bm, mid + c - 0.72, mid + c + 0.72, z0, z1 + 0.3, 0.42, BRICK)
    corner = mid - 9.4                                                      # the corner zone on each side
    for a, b in ((0.0, corner), (f.L - corner, f.L)):
        if b - a < 2.0:
            continue
        z = z0 + 1.0
        while z + 2.0 < z1 - 2.0:
            n = 2 if b - a > 6.5 else 1
            w = (b - a - 1.4) / n
            for k in range(n):
                window(wm, f, a + 0.7 + k * w + 0.25, a + 0.7 + (k + 1) * w - 0.25, z, z + 1.9)
            f.quad(bm, a + 0.02, b - 0.02, z - 1.15, z - 0.4, 0.045, BLACK)
            z += FL


def shaft(bm, wm):
    body = box_pts(-SX, -SY, SX, SY)
    prismz(bm, body, 106.8, 204.0, BRICK)
    for f in faces(body):
        shaft_face(bm, wm, f, 107.4, 203.5)
    parapet(bm, body, 204.0, MARBLE, 0.9)
    cross = [(-ARM, -SY), (ARM, -SY), (ARM, -ARM), (SX, -ARM), (SX, ARM), (ARM, ARM), (ARM, SY), (-ARM, SY), (-ARM, ARM), (-SX, ARM), (-SX, -ARM), (-ARM, -ARM)]
    prismz(bm, cross, 203.8, 214.0, BRICK)
    for f in faces(cross):
        if f.L > 15:                                                        # the four arm ends
            mid = f.L / 2
            for c in (-5.9, 0.0, 5.9):
                z = 205.0
                while z < 211:
                    window(wm, f, mid + c - 1.6, mid + c - 0.2, z, z + 2.0)
                    window(wm, f, mid + c + 0.2, mid + c + 1.6, z, z + 2.0)
                    z += FL
                f.bar(bm, mid + c - 0.14, mid + c + 0.14, 204.9, 212.6, 0.22, MARBLE)
            for c in (-2.95, 2.95, -8.65, 8.65):
                f.bar(bm, mid + c - 0.65, mid + c + 0.65, 204.9, 213.6, 0.3, BRICK)
    parapet(bm, cross, 214.0, STEEL, 0.5, 0.25)


# ---------------------------------------------------------------- the eagles of floor 61
def eagle(om, root, u):
    """A steel eagle head leaning out from a corner: neck, swept feathers, head and hooked beak."""
    w = V((-u.y, u.x, 0))
    p = lambda a, b, c: root + u * a + w * b + V((0, 0, c))

    def sect(a, hw, z0, z1):
        return [p(a, -hw, z0), p(a, hw, z0), p(a, hw * 0.75, z1), p(a, -hw * 0.75, z1)]
    loft(om, [sect(-0.4, 0.85, -2.6, 0.25), sect(0.9, 0.72, -1.25, 0.3), sect(1.9, 0.5, -0.45, 0.4), sect(2.6, 0.42, -0.2, 0.55),
              sect(3.15, 0.36, -0.15, 0.35)], STEEL)
    loft(om, [sect(3.1, 0.24, -0.1, 0.22), sect(3.55, 0.16, -0.35, 0.02), sect(3.6, 0.08, -0.75, -0.35)], BRIGHT)
    for side in (-1, 1):
        for k in range(3):
            a, b = p(-0.1, side * (0.72 + k * 0.1), -0.1 - k * 0.55), p(2.0 - k * 0.45, side * 0.5, 0.15 - k * 0.5)
            prism(om, a, b, 0.17, 0.1, 5, BRIGHT, False, True)
        prism(om, p(2.75, side * 0.38, 0.2), p(2.75, side * 0.45, 0.2), 0.08, 0.08, 8, GRANITE, False, True)


def eagles(om):
    for a in (0, 90, 180, 270):
        u = pol(1, a)
        u = V((round(u.x), round(u.y), 0))
        w = V((-u.y, u.x, 0))
        reach = SX if u.x else SY
        for s in (-1, 1):
            eagle(om, u * (reach - 0.2) + w * s * (ARM - 0.55) + V((0, 0, 213.6)), u)


# ---------------------------------------------------------------- the crown
def arch_z(t, apex, w):
    h = RISE * w
    return apex - h + h * math.sqrt(max(0.0, 1.0 - (t / w) ** 2))


def inside(t, z, k):
    apex, w, _ = CROWN[k]
    if abs(t) > w:
        return False
    return z <= apex - RISE * w or z <= arch_z(t, apex, w)


def exit_r(k, zc, th):
    """Distance from (0, zc) along angle th to the outline of arch k."""
    lo, hi = 0.0, 60.0
    for _ in range(28):
        m = (lo + hi) / 2
        if inside(m * math.cos(th), zc + m * math.sin(th), k):
            lo = m
        else:
            hi = m
    return lo


def profile(w, apex, n=24):
    """The arch outline from the right springing over the top to the left one."""
    s = apex - RISE * w
    return [(w * math.cos(math.pi * i / n), s + RISE * w * math.sin(math.pi * i / n)) for i in range(n + 1)]


def arm_face(a):
    """A face frame for crown face a: s runs to the right seen from outside, s = 0 on the axis."""
    u = pol(1, a)
    u = V((round(u.x), round(u.y), 0))
    f = Face((0, 0), (1, 0))
    f.o, f.t, f.n, f.L = V((0, 0, 0)), V((-u.y, u.x, 0)), u, 1.0
    return f


def vault(bm, f, k):
    """One barrel of the crown, from the axis out to its face: walls, ribbed roof and front."""
    apex, w, d = CROWN[k]
    pts = [(w, BASE_Z)] + profile(w, apex) + [(-w, BASE_Z)]
    back = [bm.verts.new(f.pt(s, z, 0.0)) for s, z in pts]
    front = [bm.verts.new(f.pt(s, z, d)) for s, z in pts]
    for i in range(len(pts) - 1):
        face = bm.faces.new((front[i], back[i], back[i + 1], front[i + 1]))
        face.material_index, face.smooth = STEEL, True
    bm.faces.new(front).material_index = BRICK if k == 0 else STEEL2


def rim(bm, f, k, d, width=0.55, proud=0.45, mat_=BRIGHT, drop=None, grow=0.06):
    """The raised lip that ends each terrace."""
    apex, w, _ = CROWN[k]
    out = profile(w + grow, apex + grow, 30)
    inn = profile(w - width, apex - width, 30)
    if drop is not None:
        out = [(out[0][0], drop)] + out + [(out[-1][0], drop)]
        inn = [(inn[0][0], drop)] + inn + [(inn[-1][0], drop)]
    O = [bm.verts.new(f.pt(s, z, d + proud)) for s, z in out]
    I = [bm.verts.new(f.pt(s, z, d + proud)) for s, z in inn]
    Ob = [bm.verts.new(f.pt(s, z, d - 0.35)) for s, z in out]
    for i in range(len(out) - 1):
        bm.faces.new((I[i], O[i], O[i + 1], I[i + 1])).material_index = mat_
        bm.faces.new((O[i], Ob[i], Ob[i + 1], O[i + 1])).material_index = mat_


def sunburst(bm, wm, f, k):
    """The visible crescent of terrace k: pleated ribs radiating from the middle, and its triangular windows."""
    apex, w, d = CROWN[k]
    pa, pw, _ = CROWN[k - 1]
    zc = pa - RISE * pw - 1.5

    def span(th):
        return exit_r(k - 1, zc, th), exit_r(k, zc, th)

    ths = [math.radians(-35 + 250 * i / 500) for i in range(501)]
    seen = [th for th in ths if (lambda r: r[1] - r[0] > 0.7)(span(th))]
    if not seen:
        return
    lo, hi = min(seen), max(seen)
    lo, hi = max(lo, math.radians(-8)), min(hi, math.radians(188))
    n = max(10, int((hi - lo) * (w * 1.15) / 0.62))
    col = []
    for i in range(n + 1):
        th = lo + (hi - lo) * i / n
        r0, r1 = span(th)
        r1 = max(r0 + 0.02, r1 - 0.15)
        dd = d + (0.24 if i % 2 else 0.03)
        col.append(((r0 * math.cos(th), zc + r0 * math.sin(th)), (r1 * math.cos(th), zc + r1 * math.sin(th)), dd))
    for i, ((a0, a1, da), (b0, b1, db)) in enumerate(zip(col, col[1:])):
        q = [f.pt(a0[0], a0[1], da), f.pt(a1[0], a1[1], da), f.pt(b1[0], b1[1], db), f.pt(b0[0], b0[1], db)]
        bm.faces.new([bm.verts.new(p) for p in q]).material_index = STEEL if (i // 2) % 2 else BRIGHT
        if i % 2 == 0:                                                      # the riveted seam on each ridge
            p, r = f.pt(b0[0], b0[1], db + 0.02), f.pt(b1[0], b1[1], db + 0.02)
            e = (r - p).cross(f.n).normalized() * 0.05
            bm.faces.new([bm.verts.new(v) for v in (p - e, p + e, r + e, r - e)]).material_index = STEEL2
    count = TRI[k]
    if k == 1:
        a0, a1 = math.radians(2), math.radians(178)
    else:
        good = [th for th in ths if (lambda r: r[1] - r[0] > 2.6)(span(th))]
        a0, a1 = (min(good), max(good)) if good else (lo, hi)
        a0, a1 = max(a0, math.radians(14)), min(a1, math.radians(166))
    for j in range(count):
        th = (a0 + a1) / 2 if count == 1 else a0 + (a1 - a0) * (j + 0.5) / count
        r0, r1 = span(th)
        u = V((math.cos(th), math.sin(th), 0))
        t = V((-u.y, u.x, 0))
        deep = r1 - r0 - 0.5
        if deep < 1.0:
            continue
        arc = (a1 - a0) / count * (r0 + deep * 0.3)
        half = min(0.34 * deep, 0.42 * arc, 1.45)
        base, tip = r0 + 0.25, r0 + 0.25 + deep * 0.9

        def at(r, side, dd):
            return f.pt(r * u.x + side * t.x, zc + r * u.y + side * t.y, d + dd)

        def tri(b_, h_, tip_, dd, m, mesh):
            mesh.faces.new([mesh.verts.new(p) for p in (at(b_, -h_, dd), at(tip_, 0, dd), at(b_, h_, dd))][::-1]).material_index = m
        tri(base - 0.05, half + 0.32, tip + 0.6, 0.28, BRIGHT, bm)
        tri(base + 0.12, half, tip, 0.33, GLASS, wm)
        for sgn in (-1, 1):                                                 # the tube lights that draw a V at night
            a, b = at(base + 0.12, sgn * half, 0.37), at(tip, 0, 0.37)
            e = (b - a).cross(f.n).normalized() * 0.07
            bm.faces.new([bm.verts.new(v) for v in (a - e, a + e, b + e, b - e)]).material_index = TUBE
        a, b = at(base + 0.12, 0, 0.38), at(tip - 0.1, 0, 0.38)
        e = t.x * f.t * 0.05 + V((0, 0, t.y * 0.05))
        bm.faces.new([bm.verts.new(v) for v in (a - e, a + e, b + e, b - e)]).material_index = STEEL
        frac = 0.55
        a, b = at(base + deep * 0.9 * frac, -half * (1 - frac), 0.39), at(base + deep * 0.9 * frac, half * (1 - frac), 0.39)
        e = u.x * f.t * 0.045 + V((0, 0, u.y * 0.045))
        bm.faces.new([bm.verts.new(v) for v in (a - e, a + e, b + e, b - e)]).material_index = STEEL
    for j in range(count + 1):                                              # bright points between the windows
        th = a0 + (a1 - a0) * j / count
        r0, r1 = span(th)
        if r1 - r0 < 1.0:
            continue
        u = V((math.cos(th), math.sin(th), 0))
        t = V((-u.y, u.x, 0))
        P = [(r0 * u.x + t.x * s, zc + r0 * u.y + t.y * s) for s in (-0.42, 0.42)]
        q = (r0 + (r1 - r0) * 0.72)
        tip = f.pt(q * u.x, zc + q * u.y, d + 0.3)
        a, b = f.pt(P[0][0], P[0][1], d + 0.06), f.pt(P[1][0], P[1][1], d + 0.06)
        ridge = f.pt(r0 * u.x, zc + r0 * u.y, d + 0.55)
        for tr, m in (((a, ridge, tip), STEEL), ((ridge, b, tip), BRIGHT)):
            bm.faces.new([bm.verts.new(p) for p in tr]).material_index = m


def gable(bm, wm, f):
    """The brick face under the crown, with its tall arched window."""
    apex, w, d = CROWN[0]
    o = Face((0, 0), (1, 0))
    o.o, o.t, o.n, o.L = f.n * d, f.t, f.n, 1.0
    top = 236.0
    o.quad(bm, -1.75, 1.75, 214.5, top, 0.03, GREY)
    z = 215.2
    while z + 2.1 < top - 0.5:
        window(wm, o, -1.6, -0.2, z, z + 2.1)
        window(wm, o, 0.2, 1.6, z, z + 2.1)
        for s in (-1.2, -0.6, 0.6, 1.2):
            o.quad(bm, s - 0.16, s + 0.16, z - 1.3, z - 0.1, 0.05, MARBLE)
        z += FL
    n = 10
    half = [(1.6 * math.cos(math.pi * i / n), top + 0.2 + 1.9 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    o.poly(wm, half, 0.07, GLASS)
    for i in range(n):
        a, b = half[i], half[i + 1]
        o.slab(bm, (a, (a[0] * 1.16, a[1] + (a[1] - top) * 0.14 + 0.05), (b[0] * 1.16, b[1] + (b[1] - top) * 0.14 + 0.05), b), 0.2, MARBLE)
    o.bar(bm, -0.14, 0.14, 214.5, top + 2.0, 0.22, MARBLE)
    for s in (-1, 1):
        o.bar(bm, s * 1.75 - 0.18, s * 1.75 + 0.18, 214.5, top + 0.4, 0.22, MARBLE)
        z = 215.2
        while z + 2.0 < 236.5:
            window(wm, o, s * 4.2 - 0.75, s * 4.2 + 0.75, z, z + 1.95)
            o.quad(bm, s * 5.9 - 0.8, s * 5.9 + 0.8, z - 0.9, z - 0.2, 0.04, GREY)
            o.quad(bm, s * 2.7 - 0.6, s * 2.7 + 0.6, z - 0.9, z - 0.2, 0.04, GREY)
            z += FL
        window(wm, o, s * 2.1 - 0.5, s * 2.1 + 0.5, 238.6, 240.0)


def crown(bm, wm):
    for a in (0, 90, 180, 270):
        f = arm_face(a)
        for k in range(len(CROWN)):
            vault(bm, f, k)
        gable(bm, wm, f)
        apex, w, d = CROWN[0]
        rim(bm, f, 0, d, 0.35, 0.5, BRIGHT, 214.0, 0.15)
        rim(bm, f, 0, d, 0.2, 0.22, STEEL, 214.0, 0.6)
        # the steel legs beside the gable, with their own column of windows
        o = Face((0, 0), (1, 0))
        o.o, o.t, o.n, o.L = f.n * CROWN[1][2], f.t, f.n, 1.0
        for s in (-1, 1):
            z = 215.2
            while z < 234:
                window(wm, o, s * 8.0 - 0.65, s * 8.0 + 0.65, z, z + 2.0)
                o.slab(bm, ((s * 8.0 - 0.9, z - 0.7), (s * 8.0 + 0.9, z - 0.1), (s * 8.0 + 0.9, z + 0.05), (s * 8.0 - 0.9, z - 0.35))[::1], 0.25, BRIGHT)
                z += FL
            o.bar(bm, s * 8.85 - 0.15, s * 8.85 + 0.15, 214.0, 238.0, 0.3, BRIGHT)
        for k in range(1, len(CROWN)):
            sunburst(bm, wm, f, k)
            rim(bm, f, k, CROWN[k][2], 0.6 if k < 5 else 0.4, 0.5, BRIGHT, 214.0 if k == 1 else None)


def spire(bm):
    """The needle, 185 feet long and 8 feet square at its foot: most of the foot is hidden inside the top arches."""
    lathe(bm, [(1.9, 279.0), (1.7, 288.0), (1.05, 292.5), (0.9, 293.0)], 0, 0, 8, STEEL, False)
    prof = [(1.0, 292.8), (0.72, 298.0), (0.4, 308.0), (0.2, 314.0), (0.05, 318.9)]
    lathe(bm, prof, 0, 0, 8, BRIGHT, False)
    for z in [293.5 + 1.8 * i for i in range(9)]:
        r = lerp([(b, a) for a, b in prof], z)
        lathe(bm, [(r + 0.02, z), (r + 0.07, z + 0.12), (r + 0.01, z + 0.24)], 0, 0, 8, STEEL2, False)
    for a in (0, 90, 180, 270):
        u = pol(1, a)
        for z, r in ((291.0, 1.3), (294.5, 0.9)):
            prism(bm, u * r * 0.5 + V((0, 0, z)), u * r + V((0, 0, z + 2.4)), 0.22, 0.03, 4, STEEL, False, True)
    for z, reach in ((268.5, 6.2), (280.5, 4.4)):                           # the radio aerials seen in every photo
        for a in (0, 180):
            u = pol(1, a)
            pf.beam(bm, u * 1.0 + V((0, 0, z)), u * reach + V((0, 0, z)), 0.16, mat=STEEL2)
            for k in range(3):
                q = u * (reach - k * 0.55) + V((0, 0, z))
                pf.beam(bm, q, q + V((0, 0, 2.0)), 0.07, mat=STEEL2)


# ---------------------------------------------------------------- the two great doorways
def text(bm, f, words, s, z, size, m, d):
    cu = bpy.data.curves.new("cb_txt", "FONT")
    cu.body, cu.size, cu.align_x = words, size, "CENTER"
    cu.resolution_u = 2
    ob = bpy.data.objects.new("cb_txt", cu)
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


def entrance(bm, wm, f, mid, number):
    """Three storeys of black granite round a tall metal and glass screen with zigzag patterns (cc_12, cc_14)."""
    P = lambda s, z: (mid + s, z)
    # the frame: jambs that slant in to a narrow head
    for side in (-1, 1):
        q = [P(side * 5.6, -0.3), P(side * 3.7, -0.3), P(side * 3.7, 9.0), P(side * 2.5, 12.6), P(side * 3.2, 14.2), P(side * 5.6, 11.4)]
        f.slab(bm, q if side > 0 else q[::-1], 1.15, GRANITE)
        r = [P(side * 3.7, 0.0), P(side * 3.35, 0.0), P(side * 3.35, 8.9), P(side * 2.2, 12.3), P(side * 2.5, 12.6), P(side * 3.7, 9.0)]
        f.slab(bm, r if side > 0 else r[::-1], 0.8, STEEL)
    f.slab(bm, [P(-2.5, 12.6), P(2.5, 12.6), P(3.2, 14.2), P(-3.2, 14.2)], 1.15, GRANITE)
    screen = [P(-3.35, 0.0), P(3.35, 0.0), P(3.35, 8.9), P(2.2, 12.3), P(-2.2, 12.3), P(-3.35, 8.9)]
    f.poly(wm, screen, 0.2, LIT)
    for s in (-3.35, -1.15, 1.15, 3.35):
        f.bar(bm, mid + s - 0.07, mid + s + 0.07, 0.0, 8.9 if abs(s) > 2 else 12.3, 0.34, STEEL)
    for z in (4.2, 6.4, 8.9, 10.6):
        half = 3.35 if z <= 8.9 else 3.35 - (z - 8.9) * 1.15 / 3.4
        f.bar(bm, mid - half, mid + half, z - 0.05, z + 0.05, 0.32, STEEL)
    for c in (-2.25, 0.0, 2.25):                                            # the zigzags over the doors
        for s in (-1, 1):
            f.slab(bm, [P(c, 6.4), P(c, 6.0), P(c + s * 1.05, 4.2), P(c + s * 1.05, 4.6)][::s], 0.31, BRIGHT)
            f.slab(bm, [P(c, 5.3), P(c, 5.0), P(c + s * 0.6, 4.2), P(c + s * 0.6, 4.5)][::s], 0.31, BRIGHT)
    f.bar(bm, mid - 3.35, mid + 3.35, 3.35, 4.2, 0.55, STEEL)
    for k in range(16):
        s = mid - 3.2 + k * 0.42
        f.poly(bm, ((s, 3.5), (s + 0.36, 3.5), (s + 0.18, 4.05)), 0.57, BLACK)
    for c in (-2.25, 0.0, 2.25):                                            # revolving doors
        f.bar(bm, mid + c - 0.95, mid + c + 0.95, 3.05, 3.35, 0.9, STEEL)
        f.quad(wm, mid + c - 0.85, mid + c + 0.85, 0.05, 3.0, 0.42, GLASS)
        for s in (-0.9, 0.0, 0.9):
            f.bar(bm, mid + c + s - 0.05, mid + c + s + 0.05, 0.0, 3.05, 0.6, STEEL)
    text(bm, f, number, mid, 7.1, 0.9, BLACK, 0.36)
    text(bm, f, "THE CHRYSLER BUILDING", mid, 13.05, 0.46, BRIGHT, 1.17)


def build(mp):
    warm, white = (1.0, 0.82, 0.55), (0.92, 0.95, 1.0)
    M = [mat("cb_brick", (0.56, 0.555, 0.53), 0.75, 0.0, white, 0.05), mat("cb_grey", (0.17, 0.175, 0.185), 0.7),
         mat("cb_black", (0.028, 0.029, 0.033), 0.6), mat("cb_marble", (0.70, 0.69, 0.66), 0.5, 0.0, white, 0.06),
         mat("cb_granite", (0.017, 0.016, 0.018), 0.22, 0.1), mat("cb_alu", (0.20, 0.21, 0.23), 0.4, 0.6),
         mat("cb_steel", (0.52, 0.54, 0.57), 0.26, 0.85, white, 0.10), mat("cb_steel2", (0.20, 0.22, 0.25), 0.34, 0.8),
         mat("cb_bright", (0.86, 0.87, 0.88), 0.16, 0.85, white, 0.22), mat("cb_roof", (0.20, 0.19, 0.18), 0.9),
         mat("cb_tube", (0.55, 0.57, 0.60), 0.3, 0.6, white, 3.2), mat("cb_red", (0.5, 0.03, 0.02), 0.5, 0.0, (1.0, 0.05, 0.02), 5.0)]
    W = [mat("cb_glass", (0.030, 0.042, 0.058), 0.12, 0.3), mat("cb_blind", (0.22, 0.22, 0.21), 0.5, 0.1),
         mat("cb_lit", (0.16, 0.13, 0.08), 0.3, 0.1, warm, 1.0)]
    bm, wm, om, cm, cw, dm, dw = (bmesh.new() for _ in range(7))
    lower(bm, wm, om)
    thirtyfirst(bm, wm, om)
    shaft(bm, wm)
    eagles(om)
    crown(cm, cw)
    spire(cm)
    west = Face((-31.8, 30.4), (-31.8, -32.1))                              # Lexington Avenue
    entrance(dm, dw, west, 31.5, "405")
    south = Face((-31.8, -32.1), (20.2, -32.1))                             # 42nd Street
    entrance(dm, dw, south, 24.0, "135")
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        prism(cm, (sx * 2.2, sy * 2.2, 280.0), (sx * 2.2, sy * 2.2, 281.0), 0.25, 0.18, 8, RED, False, True)
    for name, mesh, mats in (("cb_shaft", bm, M), ("cb_windows", wm, W), ("cb_ornaments", om, M), ("cb_crown", cm, M),
                             ("cb_crown_windows", cw, W), ("cb_doors", dm, M), ("cb_door_glass", dw, W)):
        done(name, mesh, mats, BEAR, AT)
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


# ---------------------------------------------------------------- nobody in front of the street camera
_build_life = pf_life.build


def _clear_lens(mp, rng, H=60.0):
    """No walker's line passes within 9 m of the street view's lens (place.json life.no_cars does the same for traffic)."""
    life = _build_life(mp, rng, H)
    if not life:
        return life
    cx, cy = (pf.cfg("views") or {})["street"]["from"][:2]
    keep = []
    for w in life.walkers:
        path, length = life.paths[w[2]]
        near = False
        for i in range(int(length) + 1):
            x, y, a = pf_life.city.walk(path, min(i, length - 0.01))
            if math.hypot(x - math.sin(a) * w[5] - cx, y + math.cos(a) * w[5] - cy) < 9.0:
                near = True
                break
        if near:
            bpy.data.objects.remove(w[0])
        else:
            keep.append(w)
    life.walkers = keep
    return life


pf_life.build = _clear_lens
