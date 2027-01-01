"""Mont-Saint-Michel, Normandy. Scene z = metres above the sand of the bay (the sand is 4 m above sea level), so the
top of the gilded archangel (157.1 m above sea level) is at 153.1. The rock comes from the IGN RGE ALTI survey (rock.json).
The abbey follows refs/cc_16, cc_17 and cc_18 (seen from the south) and the mapped 3D parts; the village and the
ramparts stand on the mapped footprints."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V, noise
import pf_core as pf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import mat, pol, prism, loft, box, lathe

KEEP_OUT = [(0.0, 0.0, 190.0)]
rnd = random.Random(12)
F = 74.6                       # church floor (78.6 m above sea level)
TOWER = 109.3                  # top of the crossing tower's masonry (113.3)
TIP = 153.1                    # top of the archangel (157.1)
MATS = ("granite", "granite2", "dressed", "slate", "slatepale", "copper", "gold", "window", "render", "render2", "timber", "brick", "ramp", "green", "leaf", "lamplit")
GRAN, GRAN2, TRIM, SLATE, SLATEP, COPPER, GOLD, WIN, RENDER, RENDER2, TIMBER, BRICK, RAMP, GREEN, LEAF, LIT = range(len(MATS))

R = json.load(open(os.path.join(HERE, "rock.json")))
OSM = json.load(open(os.path.join(HERE, "map", "osm.json")))
RING = [tuple(p) for p in OSM["coast"][0]["p"]]
if RING[0] == RING[-1]:
    RING = RING[:-1]


def dem(x, y):
    fx, fy = (x - R["x0"]) / R["step"], (y - R["y0"]) / R["step"]
    i, j = max(0, min(len(R["z"][0]) - 2, int(fx))), max(0, min(len(R["z"]) - 2, int(fy)))
    u, v = min(1, max(0, fx - i)), min(1, max(0, fy - j))
    z = R["z"]
    return (z[j][i] * (1 - u) + z[j][i + 1] * u) * (1 - v) + (z[j + 1][i] * (1 - u) + z[j + 1][i + 1] * u) * v


def inside(x, y, P):
    c = False
    for (a, b), (d, e) in zip(P, P[1:] + P[:1]):
        if (b > y) != (e > y) and x < (d - a) * (y - b) / (e - b) + a:
            c = not c
    return c


class Frame:
    """A local frame: u along the building, v to its left, z up."""
    def __init__(s, x, y, deg):
        s.o, s.u = V((x, y, 0)), V((math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0))
        s.v = V((-s.u.y, s.u.x, 0))

    def __call__(s, u, v, z=0.0):
        return s.o + s.u * u + s.v * v + V((0, 0, z))

    def local(s, x, y):
        d = V((x, y, 0)) - s.o
        return d.dot(s.u), d.dot(s.v)


CH = Frame(-7.0, -1.0, 22.0)   # the church: origin under the spire, u to the choir (compass 68)
ME = Frame(0.0, 40.0, 9.0)     # the Merveille on the north side (compass 81)


def rock_z(x, y):
    """The surveyed ground, held down where the abbey's own walls stand (the survey fills them in as ground)."""
    z = dem(x, y)
    u, v = CH.local(x, y)
    for (a, b, c, d, top) in ((-60, -36, -22, 16, 56), (-36, -8, -34, -12, 50), (-8, 40, -38, -13, 48), (-31, 36, -13, 16, 64)):
        e = max(a - u, u - b, c - v, v - d, 0.0)
        z = min(z, top + e * 1.6)
    u, v = ME.local(x, y)
    e = max(-33 - u, u - 40, -16 - v, v - 2.0, 0.0)
    return max(0.0, min(z, 58 + e * 1.6))


# ---------------------------------------------------------------- small parts

def face(bm, pts, m, sm=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = m, sm
    return f


def opening(bm, o, t, n, w, h, kind="round", m=WIN, frame=TRIM, depth=0.35):
    """A window or arch on a wall: o the sill's middle on the wall, t along, n out. A dark pane just proud of the wall
    inside a surround that stands `depth` proud, so it reads as a reveal with its own shadow."""
    def outline(w, h):
        if kind == "square":
            return [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
        if kind == "round":
            s = h - w / 2
            return [(-w / 2, 0), (w / 2, 0)] + [(w / 2 * math.cos(math.pi * i / 6), s + w / 2 * math.sin(math.pi * i / 6)) for i in range(7)]
        s = max(h * 0.25, h - w * 0.87)       # pointed
        top = h - s
        right = [(w / 2 - w * (1 - math.cos(math.radians(60 * i / 3))), s + top * math.sin(math.radians(60 * i / 3)) / math.sin(math.radians(60))) for i in range(4)]
        return [(-w / 2, 0)] + [(w / 2, 0)] + right + [(-a, c) for a, c in right[-2::-1]]
    P = lambda a, c, d: o + t * a + V((0, 0, c)) + n * d
    inner = outline(w, h)
    face(bm, [P(a, c, 0.06) for a, c in inner], m)
    if frame is not None:
        b = min(0.45, w * 0.22)
        outer = outline(w + 2 * b, h + b)
        k = len(inner)
        for i in range(k):
            j = (i + 1) % k
            (a, c), (d, e), (p, q), (r, s) = inner[i], inner[j], outer[i], outer[j]
            face(bm, [P(a, c, depth), P(p, q, depth), P(r, s, depth), P(d, e, depth)], frame)
            face(bm, [P(a, c, 0.06), P(a, c, depth), P(d, e, depth), P(d, e, 0.06)], frame)
            face(bm, [P(p, q, depth), P(p, q, 0.0), P(r, s, 0.0), P(r, s, depth)], frame)


def arch_ring(bm, o, t, n, w, h, th=0.9, d=0.9, m=GRAN):
    """A tall blind pointed arch: two piers and a pointed head standing `d` proud of the wall."""
    s = h - w * 0.87
    pts = [(w / 2, 0), (w / 2, s)] + [(w / 2 - w * (1 - math.cos(math.radians(a))), s + w * math.sin(math.radians(a))) for a in (20, 40, 60)]
    pts += [(-a, c) for a, c in pts[-2::-1]]
    P = lambda a, c, e: o + t * a + V((0, 0, c)) + n * e
    out = [(a + math.copysign(th, a) if abs(a) > 1e-6 else 0.0, c + (th if c > s + 0.1 else 0.0)) for a, c in pts]
    for i in range(len(pts) - 1):
        (a, c), (e, f), (p, q), (r, u) = pts[i], pts[i + 1], out[i], out[i + 1]
        face(bm, [P(a, c, d), P(p, q, d), P(r, u, d), P(e, f, d)], m)
        face(bm, [P(a, c, 0), P(a, c, d), P(e, f, d), P(e, f, 0)], m)
        face(bm, [P(p, q, d), P(p, q, 0), P(r, u, 0), P(r, u, d)], m)


def buttress(bm, o, t, n, w, d0, d1, z0, z1, m=GRAN, cap=TRIM):
    """A buttress on a wall: d0 deep at z0, d1 at z1, with a sloped stone cap."""
    P = lambda a, e, z: o + t * a + n * e + V((0, 0, z))
    loft(bm, [[P(-w / 2, -0.2, z0), P(w / 2, -0.2, z0), P(w / 2, d0, z0), P(-w / 2, d0, z0)],
              [P(-w / 2, -0.2, z1), P(w / 2, -0.2, z1), P(w / 2, d1, z1), P(-w / 2, d1, z1)]], m, cap=False)
    loft(bm, [[P(-w / 2, -0.2, z1), P(w / 2, -0.2, z1), P(w / 2, d1, z1), P(-w / 2, d1, z1)],
              [P(-w / 2, -0.2, z1 + d1 * 1.2), P(w / 2, -0.2, z1 + d1 * 1.2), P(w / 2, 0.02, z1 + d1 * 1.2), P(-w / 2, 0.02, z1 + d1 * 1.2)]], cap)


def block(bm, fr, u0, u1, v0, v1, z0, z1, m=GRAN):
    loft(bm, [[fr(u0, v0, z), fr(u1, v0, z), fr(u1, v1, z), fr(u0, v1, z)] for z in (z0, z1)], m)


def gable(bm, fr, u0, u1, v0, v1, eave, ridge, roof=SLATE, wall=GRAN, over=0.35, hipped=0.0):
    """A pitched slate roof with its ridge along u; gable walls at both ends (or hips, run `hipped` metres)."""
    vm, k = (v0 + v1) / 2, 0.08
    a, b = fr(u0 + hipped, vm, ridge), fr(u1 - hipped, vm, ridge)
    e = [fr(u0 - k, v0 - over, eave), fr(u1 + k, v0 - over, eave), fr(u1 + k, v1 + over, eave), fr(u0 - k, v1 + over, eave)]
    face(bm, [e[0], e[1], b, a], roof)
    face(bm, [e[2], e[3], a, b], roof)
    end = roof if hipped else wall
    face(bm, [e[3], e[0], a], end)
    face(bm, [e[1], e[2], b], end)
    pf.beam(bm, a + V((0, 0, 0.05)), b + V((0, 0, 0.05)), 0.3, mat=SLATE)


def cone(bm, x, y, z, r, h, m=SLATE, n=14, ball=True):
    lathe(bm, [(r, z), (r * 0.55, z + h * 0.45), (0.06, z + h)], x, y, n, m, False)
    if ball:
        prism(bm, (x, y, z + h - 0.1), (x, y, z + h + 1.2), 0.08, 0.02, 5, GRAN2, False)


def wall_windows(bm, fr, side, at, u0, u1, zs, step, w, h, kind="square", frame=TRIM, jitter=0.0, depth=0.25, lit=0.0):
    """Rows of windows on the wall at v=`at` (side -1 south, +1 north) of a frame."""
    n = int((u1 - u0) / step)
    for z in zs:
        for i in range(n):
            if jitter and rnd.random() < jitter:
                continue
            u = u0 + (u1 - u0) * (i + 0.5) / n
            opening(bm, fr(u, at, z), fr.u * -side, fr.v * side, w, h, kind, LIT if lit and rnd.random() < lit else WIN, frame, depth)


def cornice(bm, fr, u0, u1, v0, v1, z, h=0.5, out=0.4, m=TRIM):
    for a, b, c, d in ((u0 - out, u1 + out, v0 - out, v0), (u0 - out, u1 + out, v1, v1 + out), (u0 - out, u0, v0, v1), (u1, u1 + out, v0, v1)):
        block(bm, fr, a, b, c, d, z, z + h, m)


def corbels(bm, fr, side, at, u0, u1, z, step=1.0, s=0.4, m=TRIM):
    n = max(1, int((u1 - u0) / step))
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        block(bm, fr, u - s * 0.4, u + s * 0.4, *sorted((at, at + side * s)), z - s * 1.4, z, m)


def balustrade(bm, a, b, h=1.1, step=1.1, m=TRIM):
    a, b = V(a), V(b)
    n = max(1, int((b - a).length / step))
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        prism(bm, p, p + V((0, 0, h)), 0.14, 0.14, 4, m, False)
    pf.beam(bm, a + V((0, 0, h)), b + V((0, 0, h)), 0.28, mat=m)


# ---------------------------------------------------------------- the abbey church

def pinnacle(bm, p, z0, z1, ztip, s=1.3):
    """A buttress pier: a square shaft with string courses, four small gablets and spirelets, a crocketed pyramid."""
    x, y = p.x, p.y
    prism(bm, (x, y, z0), (x, y, z1), s * 0.75, s * 0.62, 4, GRAN2, False, True, math.radians(CH_DEG + 45))
    for z in (z0 + (z1 - z0) * 0.45, z1 - 0.4):
        prism(bm, (x, y, z), (x, y, z + 0.4), s * 0.9, s * 0.9, 4, TRIM, False, True, math.radians(CH_DEG + 45))
    for a in (0, 90, 180, 270):
        d = pol(s * 0.62, a + CH_DEG)
        prism(bm, (x + d.x, y + d.y, z1 - 2.6), (x + d.x, y + d.y, z1 + 0.4), 0.22, 0.2, 4, TRIM, False)
        prism(bm, (x + d.x, y + d.y, z1 + 0.4), (x + d.x, y + d.y, z1 + 2.6), 0.3, 0.02, 4, GRAN2, False)
    prism(bm, (x, y, z1), (x, y, ztip), s * 0.6, 0.06, 4, GRAN2, False, False, math.radians(CH_DEG + 45))
    for i in range(1, 5):
        z = z1 + (ztip - z1) * i / 5
        r = s * 0.6 * (1 - i / 5) + 0.12
        for a in range(45, 405, 90):
            d = pol(r, a + CH_DEG)
            prism(bm, (x + d.x, y + d.y, z), (x + d.x * 1.25, y + d.y * 1.25, z + 0.45), 0.12, 0.03, 4, TRIM, False)
    prism(bm, (x, y, ztip - 0.2), (x, y, ztip + 0.9), 0.1, 0.1, 4, TRIM, False)


CH_DEG = 22.0


def flyer(bm, a, b, th=0.65, w=0.8, m=TRIM):
    """A flying buttress: a quarter arc from the pier (a, low) up to the clerestory wall (b, high)."""
    a, b = V(a), V(b)
    flat = V((b.x - a.x, b.y - a.y, 0))
    pts = [a + flat * (1 - math.cos(math.radians(90 * i / 7))) + V((0, 0, (b.z - a.z) * math.sin(math.radians(90 * i / 7)))) for i in range(8)]
    side = V((-flat.y, flat.x, 0)).normalized() * w / 2
    for p, q in zip(pts, pts[1:]):
        loft(bm, [[p - side, p + side, p + side + V((0, 0, th)), p - side + V((0, 0, th))], [q - side, q + side, q + side + V((0, 0, th)), q - side + V((0, 0, th))]], m)
    pf.beam(bm, a + V((0, 0, 2.2)), b + V((0, 0, 1.8)), 0.4, 0.5, mat=TRIM)      # the raking strut with its openwork
    for i in (2, 4, 6):
        p = pts[i]
        t = i / 7
        top = a.z + 2.2 + (b.z + 1.8 - a.z - 2.2) * (1 - math.cos(math.radians(90 * t)))
        if top > p.z + th:
            pf.beam(bm, p + V((0, 0, th)), V((p.x, p.y, top)), 0.22, 0.3, mat=TRIM)


def church(bm, tw, fl):
    u_, v_ = CH.u, CH.v
    # crypts and understructure
    block(bm, CH, -30, 19, -11, 11, 50, F, GRAN)
    lathe(bm, [(14.0, 50), (14.0, F)], *CH(19, 0).xy, 20, GRAN, False, CH_DEG - 90, CH_DEG + 90)
    # ---- nave: aisles, clerestory, slate roofs
    for s in (-1, 1):
        v0, v1 = sorted((s * 5.6, s * 11.0))
        block(bm, CH, -30, -6.4, v0, v1, F, F + 9.5)
        o, i = s * 11.4, s * 5.6
        q = [CH(-30.2, o, F + 9.4), CH(-6.4, o, F + 9.4), CH(-6.4, i, F + 12.4), CH(-30.2, i, F + 12.4)]
        face(bm, q if s < 0 else q[::-1], SLATE)
        face(bm, [CH(-30, s * 11, F + 9.4), CH(-30, i, F + 9.4), CH(-30, i, F + 12.4)], GRAN)
        wall_windows(bm, CH, s, s * 11.0, -29, -7, (F + 3.2,), 5.4, 1.5, 3.8, "round", TRIM, depth=0.4)
        wall_windows(bm, CH, s, s * 5.6, -29.5, -7, (F + 12.9,), 5.4, 1.2, 2.9, "round", TRIM, depth=0.45)
        corbels(bm, CH, s, s * 5.6, -29.8, -7, F + 16.6, 0.9)
        corbels(bm, CH, s, s * 11.0, -29.8, -7, F + 9.4, 1.0, 0.35)
        for i2 in range(5):
            u = -29.4 + 5.4 * i2
            buttress(bm, CH(u, s * 5.6), u_, v_ * s, 0.9, 0.7, 0.55, F + 12, F + 15.6)
            buttress(bm, CH(u, s * 11.0), u_, v_ * s, 1.2, 1.4, 0.7, F, F + 7.5)
    block(bm, CH, -30, -6.4, -5.6, 5.6, F, F + 16.5)
    gable(bm, CH, -30, -6.4, -5.9, 5.9, F + 16.5, F + 21.0)
    # west front, rebuilt in 1780: a plain classical face with a pediment, pilasters and a door
    block(bm, CH, -31.2, -30, -8.5, 8.5, F, F + 13.5, TRIM)
    for v in (-8.0, -3.6, 3.6, 8.0):
        block(bm, CH, -31.7, -31.2, v - 0.55, v + 0.55, F, F + 13.5, TRIM)
    block(bm, CH, -31.9, -30, -9.0, 9.0, F + 13.5, F + 14.4, TRIM)
    loft(bm, [[CH(u, -6.0, F + 14.4), CH(u, 6.0, F + 14.4), CH(u, 0, F + 18.0)] for u in (-31.7, -30.2)], TRIM)
    opening(bm, CH(-31.2, 0, F + 0.1), -v_, -u_, 2.8, 5.2, "round", WIN, TRIM, 0.6)
    for v in (-5.8, 5.8):
        opening(bm, CH(-31.2, v, F + 1.6), -v_, -u_, 1.5, 3.4, "round", WIN, TRIM, 0.4)
    opening(bm, CH(-31.2, 0, F + 8.2), -v_, -u_, 2.4, 3.8, "round", WIN, TRIM, 0.4)
    # ---- transept, its gables and round windows
    block(bm, CH, -6.4, 6.4, -17.5, 17.5, F - 6, F + 16.5)
    tr = Frame(*CH(0, 0).xy, CH_DEG + 90)        # ridge across the church
    gable(bm, tr, -17.5, 17.5, -6.4, 6.4, F + 16.5, F + 22.6)
    for s in (-1, 1):
        o = CH(0, s * 17.5, F + 14.4)
        t, n = u_ * -s, v_ * s
        for i in range(20):
            a, b = math.tau * i / 20, math.tau * (i + 1) / 20
            P = lambda a, r, d: o + t * (r * math.cos(a)) + V((0, 0, r * math.sin(a))) + n * d
            face(bm, [P(a, 1.75, 0.5), P(a, 2.25, 0.5), P(b, 2.25, 0.5), P(b, 1.75, 0.5)], TRIM)
            face(bm, [P(a, 1.75, 0.06), P(a, 1.75, 0.5), P(b, 1.75, 0.5), P(b, 1.75, 0.06)], TRIM)
            face(bm, [P(a, 2.25, 0.5), P(a, 2.25, 0.0), P(b, 2.25, 0.0), P(b, 2.25, 0.5)], TRIM)
            face(bm, [o + n * 0.06, P(a, 1.75, 0.06), P(b, 1.75, 0.06)], WIN)
        for a in range(0, 180, 45):
            d = t * math.cos(math.radians(a)) + V((0, 0, math.sin(math.radians(a))))
            pf.beam(bm, o + n * 0.2 - d * 1.7, o + n * 0.2 + d * 1.7, 0.16, mat=TRIM)
        for du in (-5.9, 5.9):
            buttress(bm, CH(du, s * 17.5), u_, n, 1.4, 1.6, 0.8, F - 6, F + 13)
        for du in (-3.2, 3.2):
            opening(bm, CH(du, s * 17.5, F + 3.0), t, n, 1.6, 5.2, "round", WIN, TRIM, 0.45)
        # the raking stone copings of the gable
        for du in (-6.6, 6.6):
            pf.beam(bm, CH(du, s * 17.65, F + 16.5), CH(0, s * 17.65, F + 22.9), 0.55, 0.55, mat=TRIM)
    # the round stair turret with its slate cone at the nave and transept corner
    for s, u, v in ((-1, -7.4, -11.0),):
        x, y = CH(u, v).xy
        prism(bm, (x, y, F - 8), (x, y, F + 19.2), 2.1, 2.1, 14, GRAN, False, True)
        prism(bm, (x, y, F + 18.6), (x, y, F + 19.3), 2.35, 2.35, 14, TRIM, False, True)
        cone(bm, x, y, F + 19.3, 2.4, 4.4)
    # ---- the crossing tower: two stages of round-headed openings, triple bays at the top, a steep slate pyramid
    block(tw, CH, -6.75, 6.75, -6.75, 6.75, F + 14, TOWER)
    for d in range(4):
        fr = Frame(*CH(0, 0).xy, CH_DEG + 90 * d)
        n, t = fr.u, fr.v
        for a in (-3.2, 3.2):
            opening(tw, fr(6.75, a, F + 19.6), t, n, 1.3, 3.4, "round", WIN, TRIM, 0.45)
        for a in (-2.6, 0.0, 2.6):
            opening(tw, fr(6.75, a, F + 26.4), t, n, 1.45, 5.8, "round", WIN, TRIM, 0.7)
        for a in (-6.4, -1.3, 1.3, 6.4):
            prism(tw, fr(7.0, a, F + 26.4), fr(7.0, a, F + 31.4), 0.2, 0.2, 6, TRIM, False)
        for i in range(15):
            a = -6.4 + 12.8 * i / 14
            block(tw, fr, 6.75, 7.15, a - 0.18, a + 0.18, TOWER - 1.5, TOWER - 0.7, TRIM)
        block(tw, fr, 6.75, 7.3, -7.3, 7.3, TOWER - 0.7, TOWER, TRIM)
        block(tw, fr, 6.75, 7.05, -7.05, 7.05, F + 24.0, F + 24.5, TRIM)
        block(tw, fr, 6.75, 7.05, -7.05, 7.05, F + 17.5, F + 18.0, TRIM)
        block(tw, fr, 6.75, 7.25, -6.9, -5.8, F + 14, TOWER - 0.7, GRAN)
        block(tw, fr, 6.75, 7.25, 5.8, 6.9, F + 14, TOWER - 0.7, GRAN)
    x, y = CH(0, 0).xy
    sq = math.radians(CH_DEG + 45)
    prism(bm, (x, y, TOWER), (x, y, TOWER + 0.6), 7.6 * 1.414, 6.8 * 1.414, 4, SLATE, False, True, sq)
    prism(bm, (x, y, TOWER + 0.6), (x, y, TOWER + 11.6), 6.8 * 1.414, 2.0 * 1.414, 4, SLATEP, False, False, sq)
    for d in range(4):                                                              # a small louvre on each face
        p = pol(5.4, CH_DEG + 90 * d)
        prism(bm, (x + p.x, y + p.y, TOWER + 3.4), (x + p.x, y + p.y, TOWER + 4.8), 0.55, 0.55, 4, SLATE, False, True, sq)
        prism(bm, (x + p.x, y + p.y, TOWER + 4.8), (x + p.x, y + p.y, TOWER + 5.8), 0.75, 0.02, 4, SLATE, False, False, sq)
    # ---- the spire of 1897: slate neck, copper gallery and open lantern with gilded pinnacles, the needle
    z = TOWER + 11.0
    lathe(bm, [(2.55, z), (2.0, z + 3.1)], x, y, 8, SLATE, False)
    lathe(bm, [(2.0, z + 3.0), (3.25, z + 3.5), (3.3, z + 3.9), (0.05, z + 4.0)], x, y, 16, COPPER, False)
    g = z + 3.9
    for i in range(16):
        d = pol(3.1, i * 22.5)
        prism(bm, (x + d.x, y + d.y, g), (x + d.x, y + d.y, g + 1.1), 0.09, 0.09, 4, COPPER, False)
        e = pol(3.1, i * 22.5 + 22.5)
        pf.beam(bm, V((x + d.x, y + d.y, g + 1.1)), V((x + e.x, y + e.y, g + 1.1)), 0.14, mat=COPPER)
    lathe(bm, [(1.05, g), (1.05, g + 5.2)], x, y, 8, SLATE, False)
    for i in range(8):
        d = pol(1.95, i * 45 + 22.5)
        prism(bm, (x + d.x, y + d.y, g), (x + d.x, y + d.y, g + 4.6), 0.2, 0.17, 6, COPPER, False)
        prism(bm, (x + d.x, y + d.y, g + 5.2), (x + d.x, y + d.y, g + 7.4), 0.2, 0.08, 6, COPPER, False)
        prism(bm, (x + d.x, y + d.y, g + 7.4), (x + d.x, y + d.y, g + 10.0), 0.17, 0.02, 5, GOLD, False)
        e = pol(1.95, i * 45 + 67.5)
        a0, a1 = V((x + d.x, y + d.y, g + 3.6)), V((x + e.x, y + e.y, g + 3.6))
        m = (a0 + a1) / 2 + V((0, 0, 1.3))
        pf.beam(bm, a0, m, 0.18, mat=COPPER)
        pf.beam(bm, m, a1, 0.18, mat=COPPER)
        prism(bm, m, m + V((0, 0, 1.1)), 0.12, 0.02, 4, GOLD, False)
    lathe(bm, [(2.05, g + 4.8), (2.2, g + 5.0), (2.2, g + 5.4), (1.75, g + 5.6)], x, y, 8, COPPER, False)
    lathe(bm, [(2.25, g + 5.25), (2.25, g + 5.65)], x, y, 8, GOLD, False)
    n0, n1 = g + 5.5, TIP - 4.1
    lathe(bm, [(1.6, n0), (1.15, n0 + 3.5), (0.22, n1), (0.14, n1 + 0.3)], x, y, 8, COPPER, False)
    for i in range(1, 12):
        zz = n0 + (n1 - n0) * i / 12
        r = 1.15 * (n1 - zz) / (n1 - n0 - 3.5) + 0.22
        for a in range(0, 360, 90):
            d = pol(min(r, 1.4), a)
            prism(bm, (x + d.x * 0.8, y + d.y * 0.8, zz), (x + d.x * 1.3, y + d.y * 1.3, zz + 0.35), 0.1, 0.03, 4, COPPER, False)
    archangel(bm, x, y, TIP - 4.0)
    choir(bm)


def archangel(bm, x, y, z):
    """The gilded Saint Michael by Fremiet, about 4 m with the sword: a ball, a plain figure, raised sword, open wings."""
    lathe(bm, [(0.08, z - 0.2), (0.42, z + 0.15), (0.08, z + 0.55)], x, y, 10, GOLD)
    for s in (-0.17, 0.17):
        prism(bm, (x + s, y, z + 0.45), (x + s * 0.7, y, z + 1.4), 0.13, 0.17, 6, GOLD)
    prism(bm, (x, y, z + 1.35), (x, y, z + 2.35), 0.3, 0.38, 8, GOLD, True, True)
    lathe(bm, [(0.05, z + 2.35), (0.25, z + 2.55), (0.22, z + 2.75), (0.03, z + 2.9)], x, y, 10, GOLD)
    prism(bm, (x + 0.3, y, z + 2.2), (x + 0.65, y, z + 2.85), 0.11, 0.08, 6, GOLD)
    prism(bm, (x + 0.65, y, z + 2.85), (x + 0.2, y, z + 4.0), 0.07, 0.03, 4, GOLD, False)       # the sword
    prism(bm, (x - 0.3, y, z + 2.2), (x - 0.7, y - 0.15, z + 1.7), 0.11, 0.08, 6, GOLD)
    for s in (-1, 1):
        w = [V((x + s * 0.18, y + 0.15, z + 2.25)), V((x + s * 0.9, y + 0.3, z + 3.45)), V((x + s * 1.55, y + 0.35, z + 3.55)), V((x + s * 1.1, y + 0.3, z + 2.7)), V((x + s * 0.75, y + 0.25, z + 1.9)), V((x + s * 0.3, y + 0.18, z + 1.7))]
        loft(bm, [w, [p + V((0, 0.07, 0)) for p in w]], GOLD)


def choir(bm):
    """The Flamboyant Gothic choir (1448 to 1521): ambulatory with chapels, flying buttresses, pinnacles, tall clerestory."""
    cx = 19.0
    c = CH(cx, 0)
    segs = [(CH(6.4, -6.2), CH(cx, -6.2))] + [(CH(cx, 0) + CH.u * (6.2 * math.cos(math.radians(a))) + CH.v * (6.2 * math.sin(math.radians(a))),
                                               CH(cx, 0) + CH.u * (6.2 * math.cos(math.radians(a + 36))) + CH.v * (6.2 * math.sin(math.radians(a + 36)))) for a in range(-90, 90, 36)] + [(CH(cx, 6.2), CH(6.4, 6.2))]
    upper = [segs[0][0]] + [s[1] for s in segs]
    amb = [CH(6.4, -13.5), CH(cx, -13.5)] + [CH(cx, 0) + CH.u * (13.5 * math.cos(math.radians(a))) + CH.v * (13.5 * math.sin(math.radians(a))) for a in range(-54, 55, 36)] + [CH(cx, 13.5), CH(6.4, 13.5)]
    up = V((0, 0, 1))
    loft(bm, [[p + up * z for p in amb] for z in (F - 8, F + 11)], GRAN)
    loft(bm, [[p + up * z for p in upper] for z in (F + 10, F + 25.6)], GRAN2)
    for a, b in zip(amb, amb[1:] + amb[:1]):
        t = (b - a).normalized()
        n = V((t.y, -t.x, 0))
        L = (b - a).length
        if (a + b).dot(CH.u) / 2 > CH(6.5, 0).dot(CH.u):
            k = max(1, int(L / 6.0))
            for i in range(k):
                p = a.lerp(b, (i + 0.5) / k)
                opening(bm, p + up * (F + 2.2), t, n, 2.4, 7.0, "pointed", WIN, TRIM, 0.45)
                for dd in (-0.4, 0.4):
                    block_p = p + t * dd + n * 0.15
                    pf.beam(bm, block_p + up * (F + 2.2), block_p + up * (F + 7.6), 0.12, mat=TRIM)
                opening(bm, p + up * (F - 6.5), t, n, 1.6, 3.4, "pointed", WIN, TRIM, 0.4)
        balustrade(bm, a + n * 0.2 + up * (F + 11), b + n * 0.2 + up * (F + 11), 1.3, 1.0)
        face(bm, [a + up * (F + 11.05), b + up * (F + 11.05), CH(cx, 0, F + 12.6)], SLATE)
    for a, b in segs:
        t = (b - a).normalized()
        n = V((t.y, -t.x, 0))
        L = (b - a).length
        k = max(1, int(L / 4.2))
        for i in range(k):
            p = a.lerp(b, (i + 0.5) / k)
            opening(bm, p + up * (F + 14.8), t, n, min(3.0, L / k - 0.8), 9.6, "pointed", WIN, TRIM, 0.55)
            for dd in (-0.45, 0.45):
                q = p + t * dd + n * 0.18
                pf.beam(bm, q + up * (F + 14.8), q + up * (F + 21.8), 0.13, mat=TRIM)
            pf.beam(bm, p - t * 1.3 + n * 0.18 + up * (F + 21.8), p + t * 1.3 + n * 0.18 + up * (F + 21.8), 0.14, mat=TRIM)
        pf.beam(bm, a + up * (F + 25.7), b + up * (F + 25.7), 0.6, 0.5, mat=TRIM)
        balustrade(bm, a + n * 0.35 + up * (F + 25.9), b + n * 0.35 + up * (F + 25.9), 1.4, 0.8)
    # the steep slate roof, ridge 104.5
    ra, rb = CH(5.5, 0, F + 31.0), CH(cx, 0, F + 31.0)
    face(bm, [upper[0] + up * (F + 26), upper[1] + up * (F + 26), rb, ra], SLATE)
    for a, b in zip(upper[1:-2], upper[2:-1]):
        face(bm, [a + up * (F + 26), b + up * (F + 26), rb], SLATE)
    face(bm, [upper[-2] + up * (F + 26), upper[-1] + up * (F + 26), ra, rb], SLATE)
    face(bm, [upper[-1] + up * (F + 26), upper[0] + up * (F + 26), ra], GRAN2)
    pf.beam(bm, ra, rb, 0.35, mat=TRIM)
    prism(bm, rb, rb + up * 3.0, 0.16, 0.05, 6, TRIM, False)
    # buttress piers with pinnacles, and two tiers of flyers to the clerestory
    piers = [(CH(10.5, -14.2), CH(10.5, -6.4)), (CH(15.5, -14.2), CH(15.5, -6.4)), (CH(10.5, 14.2), CH(10.5, 6.4)), (CH(15.5, 14.2), CH(15.5, 6.4))]
    for a in (-90, -54, -18, 18, 54, 90):
        d = CH.u * math.cos(math.radians(a)) + CH.v * math.sin(math.radians(a))
        piers.append((CH(cx, 0) + d * 14.2, CH(cx, 0) + d * 6.5))
    for i, (p, q) in enumerate(piers):
        tall = F + 34.0 if i % 3 == 0 else F + 31.5
        pinnacle(bm, p, F - 6, F + 25.0, tall + 1.0, 2.0)
        flyer(bm, p.lerp(q, 0.08) + up * (F + 12.5), q + up * (F + 18.0))
        flyer(bm, p.lerp(q, 0.08) + up * (F + 18.0), q + up * (F + 23.0), 0.5, 0.65)
        pinnacle(bm, p.lerp(q, -0.06), F + 11, F + 14, F + 19.5, 0.7)


# ---------------------------------------------------------------- the abbey buildings round the church

def lodging(bm, fr, u0, u1, v0, v1, z0, eave, ridge, south=True, win=(), blind=0, butt=0, roof=SLATE, wall=GRAN, hipped=0.0):
    block(bm, fr, u0, u1, v0, v1, z0, eave, wall)
    gable(bm, fr, u0, u1, v0, v1, eave, ridge, roof, wall, 0.35, hipped)
    side, at = (-1, v0) if south else (1, v1)
    for (z, w, h, step, kind) in win:
        wall_windows(bm, fr, side, at, u0 + 1.0, u1 - 1.0, (z,), step, w, h, kind, TRIM, 0.08, 0.22)
    pf.beam(bm, fr(u0, at, eave - 0.25), fr(u1, at, eave - 0.25), 0.55, 0.5, mat=TRIM)
    if blind:
        w = (u1 - u0 - 2.0) / blind
        for i in range(blind):
            arch_ring(bm, fr(u0 + 1.0 + w * (i + 0.5), at, z0 + 4), fr.u * -side, fr.v * side, w - 1.3, eave - z0 - 8.5, 0.6, 0.9, TRIM)
    for i in range(butt):
        u = u0 + 0.8 + (u1 - u0 - 1.6) * i / max(1, butt - 1)
        buttress(bm, fr(u, at), fr.u, fr.v * side, 1.5, 3.0, 1.2, z0 - 2, eave - 10)
    for i in range(int((u1 - u0) / 7)):                                    # chimneys
        u = u0 + 3.5 + 7 * i
        block(bm, fr, u - 0.45, u + 0.45, (v0 + v1) / 2 - 0.9, (v0 + v1) / 2 + 0.9, ridge - 2.0, ridge + 1.6, TRIM)


def south_range(bm, fl):
    """The tall monks' lodgings that face the footbridge, the terrace on its three great arches and the west buildings."""
    # central block and eastern block
    lodging(bm, CH, -6.5, 17.0, -31.5, -17.0, 44, F + 6.2, F + 10.6, True, [(F + 3.4, 1.1, 1.7, 3.0, "square"), (F - 0.6, 0.9, 1.5, 3.4, "square"), (F - 5.0, 0.9, 1.6, 4.4, "square"), (F - 12.0, 0.8, 1.4, 5.0, "square"), (F - 19.0, 0.8, 1.3, 6.0, "square")], 0, 3)
    corbels(bm, CH, -1, -31.5, -5.5, 16.0, F + 1.9, 1.0, 0.45)
    lodging(bm, CH, 17.6, 33.0, -33.5, -17.0, 42, F + 6.6, F + 11.2, True, [(F + 3.6, 1.0, 1.7, 2.6, "square"), (F - 7.0, 0.9, 1.5, 4.6, "square"), (F - 14.0, 0.8, 1.4, 5.0, "square"), (F - 21.0, 0.8, 1.3, 5.0, "square")], 4, 5)
    for i in range(4):
        u = 20.0 + 3.6 * i
        opening(bm, CH(u, -33.5, F - 3.6), CH.u, -CH.v, 1.3, 4.6, "pointed", WIN, TRIM, 0.4)
    # the turret between them, on its corbel
    x, y = CH(-6.5, -31.8).xy
    prism(bm, (x, y, 46), (x, y, F - 16), 1.3, 1.3, 8, GRAN, False, True)
    prism(bm, (x, y, F - 16), (x, y, F - 13.6), 1.3, 2.1, 8, TRIM, False)
    prism(bm, (x, y, F - 13.6), (x, y, F + 7.2), 2.1, 2.1, 8, GRAN, False, True)
    for z in (F - 8, F - 1, F + 4):
        opening(bm, V((x, y, z)) - CH.v * 2.0, CH.u, -CH.v, 0.6, 1.4, "square", WIN, None)
    cone(bm, x, y, F + 7.2, 2.4, 5.0)
    # the terrace (floor F) on three great pointed arches, with the porch of the south transept door behind it
    block(bm, CH, -27.0, -6.5, -25.0, -11.0, 40, F, GRAN)
    for i in range(3):
        u = -27.0 + 20.5 * (i + 0.5) / 3
        arch_ring(bm, CH(u, -25.0, 50), CH.u, -CH.v, 5.2, F - 53.5, 0.9, 1.5, TRIM)
        opening(bm, CH(u, -25.0, F - 13.0), CH.u, -CH.v, 0.9, 1.6, "square", WIN, TRIM, 0.25)
    for u in (-27.0, -20.2, -13.4, -6.9):
        buttress(bm, CH(u, -25.0), CH.u, -CH.v, 1.4, 2.4, 1.3, 40, F - 9)
    block(bm, CH, -27.3, -6.3, -25.4, -24.6, F - 1.0, F + 1.1, TRIM)
    opening(bm, CH(-17, -11.0, F + 0.1), CH.u, -CH.v, 3.6, 6.4, "pointed", WIN, TRIM, 0.9)
    loft(bm, [[CH(-21.0, v, F + 7.0), CH(-13.0, v, F + 7.0), CH(-17.0, v, F + 10.4)] for v in (-12.2, -11.0)], TRIM)
    # the long ramp of the old hoist (the poulain), from the rock up into the middle arch
    a, b = CH(-15.0, -38.0, 40), CH(-13.4, -26.4, F - 13)
    pf.beam(bm, a, b, 2.2, 1.0, mat=GRAN2)
    for s in (-1, 1):
        pf.beam(bm, a + CH.u * s * 1.2 + V((0, 0, 1.1)), b + CH.u * s * 1.2 + V((0, 0, 1.1)), 0.4, 0.5, mat=TRIM)
    for k in (0.15, 0.4, 0.65, 0.9):
        p = a.lerp(b, k)
        pf.beam(bm, V((p.x, p.y, 32)), p, 1.8, 1.8, mat=GRAN)
    # the lodging west of the terrace
    lodging(bm, CH, -40.0, -27.0, -26.0, -13.0, 40, F + 1.5, F + 5.5, True, [(F - 3.6, 1.0, 1.8, 2.8, "square"), (F - 9.0, 0.9, 1.6, 3.0, "round"), (F - 15.5, 0.9, 1.6, 3.2, "square"), (F - 22, 0.8, 1.3, 3.5, "square")], 0, 3)
    # the west platform and the broken-looking substructures under it, with their arches and big buttresses
    block(fl, CH, -58.0, -40.0, -15.0, 11.0, 38, F, GRAN)
    block(bm, CH, -40.0, -30.0, -13.0, 11.0, 38, F, GRAN)
    for side, at in ((-1, -15.0), (1, 11.0)):
        wall_windows(bm, CH, side, at, -57, -41, (F - 7.0,), 4.0, 2.0, 3.8, "round", TRIM, 0.0, 0.7)
        wall_windows(bm, CH, side, at, -57, -41, (F - 14.5,), 5.4, 3.4, 4.6, "round", TRIM, 0.0, 0.9)
        for u in (-57.4, -51.5, -45.0, -40.5):
            buttress(bm, CH(u, at), CH.u, CH.v * side, 1.8, 4.2, 1.2, 36, F - 5)
    for dv in (-9.0, -2.0, 5.0):
        buttress(bm, CH(-58.0, dv), CH.v, -CH.u, 2.0, 4.5, 1.2, 36, F - 6)
    for z in (F, ):
        for a, b in (((-58, -15), (-30, -15)), ((-58, 11), (-30, 11)), ((-58, -15), (-58, 11))):
            pf.beam(bm, CH(*a, z + 0.5), CH(*b, z + 0.5), 0.7, 1.1, mat=TRIM)
    # east of the church: the Belle Chaise hall and the abbot's lodgings down to the gatehouse
    e = Frame(42.0, 10.0, 100.0)
    lodging(bm, e, -8.0, 9.0, -8.0, 6.0, 46, F + 3.0, F + 10.0, True, [], 0, 0)
    wall_windows(bm, e, -1, -8.0, -7.0, 8.0, (F - 6, F - 12), 3.0, 0.9, 1.7, "square", TRIM)
    for u in (-5.0, 0.0, 5.0):
        opening(bm, e(u, -8.0, F - 2.4), e.u, -e.v, 2.0, 4.8, "pointed", WIN, TRIM, 0.4)
    for u in (-8.0, -2.5, 3.0, 9.0):
        buttress(bm, e(u, -8.0), e.u, -e.v, 1.2, 2.0, 0.9, 46, F - 3)
    f2 = Frame(26.0, -17.0, 38.0)
    lodging(bm, f2, -2.0, 22.0, -7.0, 5.0, 45, F + 1.0, F + 6.5, True, [(F - 3.5, 0.9, 1.6, 2.8, "square"), (F - 9, 0.9, 1.6, 3.0, "square"), (F - 16, 0.8, 1.4, 3.6, "square")], 0, 4)
    x, y = 47.5, 0.5                                                   # Tour Perrine
    prism(bm, (x, y, 46), (x, y, F + 3), 3.6, 3.4, 8, GRAN, False, True)
    corb = prism(bm, (x, y, F + 2.6), (x, y, F + 3.4), 3.9, 3.9, 8, TRIM, False, True)
    cone(bm, x, y, F + 3.4, 3.9, 7.0, SLATE, 8)
    # the Chatelet: the gatehouse with its two round towers facing the village stair
    g = Frame(49.5, 21.0, 0.0)
    block(bm, g, -5.0, 1.5, -4.6, 4.6, 44, F - 5)
    gable(bm, Frame(47.7, 21.0, 90.0), -4.6, 4.6, -3.3, 3.3, F - 5, F + 1.0)
    opening(bm, g(1.5, 0, 52), g.v, g.u, 3.0, 5.4, "pointed", WIN, TRIM, 0.8)
    for s in (-1, 1):
        x, y = g(1.6, s * 3.6).xy
        prism(bm, (x, y, 44), (x, y, F - 8), 2.3, 2.1, 12, GRAN, False, True)
        prism(bm, (x, y, F - 8), (x, y, F - 6.6), 2.1, 2.7, 12, TRIM, False)
        prism(bm, (x, y, F - 6.6), (x, y, F - 4.4), 2.7, 2.7, 12, GRAN, False, True)
        for i in range(10):
            p = pol(2.5, 36 * i)
            box(bm, x + p.x - 0.3, y + p.y - 0.3, x + p.x + 0.3, y + p.y + 0.3, F - 4.4, F - 3.4, TRIM)
        for z in (56, 61):
            opening(bm, V((x + 2.15, y, z)), V((0, 1, 0)), V((1, 0, 0)), 0.5, 1.5, "square", WIN, None)
    # the pointed turrets seen to the right of the choir
    for (x, y, top) in ((41.0, 24.0, F + 16.5), (38.0, 31.0, F + 13.0)):
        prism(bm, (x, y, 60), (x, y, top - 7.5), 1.7, 1.7, 8, GRAN, False, True)
        cone(bm, x, y, top - 7.5, 2.0, 7.5, SLATE, 8)


def merveille(bm):
    """The Merveille (1211 to 1228): the tall north wall with its buttresses, halls in three storeys, the refectory
    under a steep slate roof to the east and the cloister on top to the west."""
    f = ME
    # east part: almonry, guests' hall, refectory
    block(bm, f, 1.0, 37.0, -13.0, 1.5, 38, F + 8.2, GRAN)
    gable(bm, f, 1.0, 37.0, -13.0, 1.5, F + 8.2, F + 15.6)
    # west part: cellar, knights' hall, cloister roofs round an open garden
    block(bm, f, -31.0, 1.0, -15.0, 1.5, 38, F - 0.4, GRAN)
    block(bm, f, -31.0, 1.0, 0.0, 1.5, F - 0.4, F + 4.4, GRAN)
    block(bm, f, -31.0, -29.5, -15.0, 0.0, F - 0.4, F + 4.4, GRAN)
    block(bm, f, -29.5, 1.0, -15.0, -13.5, F - 0.4, F + 4.4, GRAN)
    inner = [(-25.5, -11.0), (-3.5, -11.0), (-3.5, -3.6), (-25.5, -3.6)]
    outer = [(-29.5, -13.5), (1.0, -13.5), (1.0, 0.0), (-29.5, 0.0)]
    for i in range(4):
        j = (i + 1) % 4
        face(bm, [f(*outer[i], F + 4.5), f(*outer[j], F + 4.5), f(*inner[j], F + 2.9), f(*inner[i], F + 2.9)], SLATE)
        a, b = f(*inner[i], F), f(*inner[j], F)
        n = int((b - a).length / 1.5)
        for k in range(n + 1):
            p = a.lerp(b, k / n)
            prism(bm, p, p + V((0, 0, 2.9)), 0.13, 0.13, 6, TRIM, False)
        pf.beam(bm, a + V((0, 0, 2.8)), b + V((0, 0, 2.8)), 0.3, 0.45, mat=TRIM)
    face(bm, [f(*p, F - 0.35) for p in inner], GREEN)
    for side, at in ((1, 1.5),):
        t, n = f.u * -1, f.v
        for i in range(15):                                                   # the buttresses
            u = -31.0 + 68.0 * i / 14
            buttress(bm, f(u, at), f.u, n, 1.5, 3.6, 1.1, 36, F + (1.0 if u < 1 else 4.5))
        for i in range(14):
            u = -31.0 + 68.0 * (i + 0.5) / 14
            opening(bm, f(u, at, F - 30.0), t, n, 1.1, 1.8, "square", WIN, TRIM, 0.3)
            opening(bm, f(u, at, F - 21.0), t, n, 1.9, 5.4, "pointed", WIN, TRIM, 0.45)
            if u < 1:
                opening(bm, f(u, at, F - 10.5), t, n, 2.2, 6.4, "pointed", WIN, TRIM, 0.5)
            else:
                opening(bm, f(u - 1.1, at, F - 10.0), t, n, 1.1, 5.0, "pointed", WIN, TRIM, 0.4)
                opening(bm, f(u + 1.1, at, F - 10.0), t, n, 1.1, 5.0, "pointed", WIN, TRIM, 0.4)
        for i in range(27):                                                   # the refectory's narrow slits
            u = 2.0 + 34.0 * i / 26
            opening(bm, f(u, at, F + 0.8), t, n, 0.5, 4.6, "round", WIN, TRIM, 0.45)
        corbels(bm, f, 1, at, 1.5, 36.5, F + 8.3, 1.2, 0.45)
    for u, at, n, t in ((37.0, 0, f.u, f.v), (-31.0, 0, -f.u, -f.v)):
        for v in (-9.5, -4.5):
            for z in (F - 20, F - 9):
                opening(bm, f(u, v, z), t, n, 1.7, 5.2, "pointed", WIN, TRIM, 0.45)
        for v in (-13.0, 1.0):
            buttress(bm, f(u, v), f.v, n, 1.5, 2.8, 1.0, 38, F + 1)
    wall_windows(bm, f, -1, -13.0, 20.0, 36.0, (F + 2.0,), 3.2, 1.2, 2.6, "pointed")
    for u in (1.0, 37.0):                                                     # corner turrets
        x, y = f(u, 2.0).xy
        prism(bm, (x, y, 36), (x, y, F + 10.5), 2.0, 2.0, 8, GRAN, False, True)
        cone(bm, x, y, F + 10.5, 2.3, 5.5, SLATE, 8)


# ---------------------------------------------------------------- village, ramparts, rock

def min_rect(pts):
    best = None
    for (a, b), (c, d) in zip(pts, pts[1:] + pts[:1]):
        if math.hypot(c - a, d - b) < 0.5:
            continue
        th = math.atan2(d - b, c - a)
        cs, sn = math.cos(th), math.sin(th)
        us = [x * cs + y * sn for x, y in pts]
        vs = [-x * sn + y * cs for x, y in pts]
        A = (max(us) - min(us)) * (max(vs) - min(vs))
        if best is None or A < best[0]:
            mu, mv = (max(us) + min(us)) / 2, (max(vs) + min(vs)) / 2
            best = (A, mu * cs - mv * sn, mu * sn + mv * cs, th, max(us) - min(us), max(vs) - min(vs))
    _, x, y, th, L, W = best
    if W > L:
        L, W, th = W, L, th + math.pi / 2
    return x, y, math.degrees(th), L, W


HOUSES = []


def house(bm, x, y, deg, L, W, h, style=None, z=None):
    f = Frame(x, y, deg)
    L, W = max(3.0, L - 0.3), max(3.0, W - 0.3)
    corners = [f(a * L / 2, b * W / 2).xy for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    zs = [rock_z(*c) for c in corners] + [rock_z(x, y)]
    z0, gz = min(zs) - 1.5, (z if z is not None else sum(zs) / 5)
    eave = gz + h
    style = style or rnd.choice(["stone", "stone", "stone", "dark", "render", "timber"])
    wall = {"stone": GRAN, "dark": GRAN2, "render": rnd.choice((RENDER, RENDER2)), "timber": RENDER}[style]
    block(bm, f, -L / 2, L / 2, -W / 2, W / 2, z0, eave, wall)
    rise = min(6.0, W * rnd.uniform(0.55, 0.72))
    roof = SLATE if rnd.random() < 0.85 else SLATEP
    gable(bm, f, -L / 2, L / 2, -W / 2, W / 2, eave, eave + rise, roof, wall, 0.3)
    for end in (-L / 2 + 0.45, L / 2 - 0.45):                                # chimney stacks on the gables
        if rnd.random() < 0.75:
            top = eave + rise + rnd.uniform(0.9, 1.8)
            block(bm, f, end - 0.35, end + 0.35, -0.8, 0.8, eave + rise * 0.55, top, wall if wall != RENDER else BRICK)
            for d in (-0.45, 0.25):
                prism(bm, f(end, d, top - 0.05), f(end, d, top + 0.65), 0.14, 0.12, 6, BRICK, False)
    floors = max(1, int(h / 2.9))
    for side in (-1, 1):
        at = side * W / 2
        for k in range(floors):
            zz = gz + 0.9 + 2.9 * k
            if zz + 1.6 > eave:
                break
            wall_windows(bm, f, side, at, -L / 2 + 0.4, L / 2 - 0.4, (zz,), 2.4, 0.95, 1.45, "square", TRIM if style != "timber" else TIMBER, 0.05, 0.14, 0.14)
        if style == "timber":
            for i in range(int(L / 1.2) + 1):
                u = -L / 2 + 0.1 + (L - 0.2) * i / max(1, int(L / 1.2))
                pf.beam(bm, f(u, at + side * 0.06, gz + 2.9), f(u, at + side * 0.06, eave), 0.16, 0.14, mat=TIMBER)
            for k in range(1, floors + 1):
                zz = min(eave - 0.1, gz + 2.9 * k)
                pf.beam(bm, f(-L / 2, at + side * 0.08, zz), f(L / 2, at + side * 0.08, zz), 0.22, 0.2, mat=TIMBER)
        # dormers
        for i in range(int(L / 4.0)):
            if rnd.random() < 0.3:
                continue
            u = -L / 2 + L * (i + 0.5) / int(L / 4.0)
            vd = at - side * 0.35
            block(bm, f, u - 0.65, u + 0.65, *sorted((vd, vd - side * 1.4)), eave + 0.05, eave + 1.5, TRIM)
            opening(bm, f(u, vd, eave + 0.3), f.u * -side, f.v * side, 0.75, 1.0, "square", WIN, None)
            gable(bm, Frame(*f(u, vd - side * 0.8).xy, deg + 90), -0.95, 0.95, -0.75, 0.75, eave + 1.5, eave + 2.35, roof, TRIM, 0.1)
    for end, n in ((-L / 2, -f.u), (L / 2, f.u)):
        for k in range(floors):
            zz = gz + 0.9 + 2.9 * k
            if zz + 1.6 < eave:
                opening(bm, f(end, 0, zz), f.v if end > 0 else -f.v, n, 0.9, 1.4, "square", WIN, TRIM, 0.14)
    HOUSES.append((x, y, max(L, W) / 2))


def village(bm):
    ab = lambda x, y: (CH.local(x, y)[0] > -62 and CH.local(x, y)[0] < 44 and -36 < CH.local(x, y)[1] < 22) or (-32 < ME.local(x, y)[0] < 40 and -18 < ME.local(x, y)[1] < 6)
    for b in OSM["buildings"]:
        p = [tuple(q) for q in b["p"]]
        x, y = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        name, k = b.get("name") or "", b.get("k")
        if not inside(x, y, RING) and not (-100 < y < -60 and -110 < x < -30):
            continue
        if b.get("part") or b.get("mm") in ("tower", "storage_tank", "stairs_tower") or k in ("roof", "bridge", "toilets") or name in ("Cloître", "Tour de l'Avancée", "Fontaine Saint-Aubert"):
            continue
        if name in ("La Merveille", "Belle Chaise", "Le Châtelet", "Logis abbatiaux", "Tour Perrine") or ab(x, y):
            continue
        cx, cy, deg, L, W = min_rect(p)
        if L < 3 or W < 2.5:
            continue
        if name == "Église Saint-Pierre":
            parish(bm, cx, cy, deg, L, W)
            continue
        if name == "Chapelle Saint-Aubert":
            z = max(6.0, rock_z(cx, cy))
            lathe(bm, [(4.5, -0.3), (3.6, z * 0.6), (3.3, z)], cx, cy, 10, GRAN2, False)
            f = Frame(cx, cy, deg)
            block(bm, f, -2.6, 2.6, -1.8, 1.8, z - 0.5, z + 2.8)
            gable(bm, f, -2.6, 2.6, -1.8, 1.8, z + 2.8, z + 4.6)
            opening(bm, f(2.6, 0, z), f.v, f.u, 0.9, 1.8, "round")
            continue
        if k == "government":                                              # Les Fanils, the pale barracks by the entrance
            f = Frame(cx, cy, deg)
            f = Frame(cx, cy, deg)
            block(bm, f, -max(L, 22) / 2 - 0.8, max(L, 22) / 2 + 0.8, -max(W, 9) / 2 - 0.8, max(W, 9) / 2 + 0.8, -0.5, 5.0, RAMP)
            house(bm, cx, cy, deg, max(L, 22), max(W, 9), 11.0, "render", 5.0)
            continue
        h = 2.9 * (b.get("lv") or rnd.choice((2, 2, 3, 3) if cy > -40 else (2, 2, 2, 3))) + rnd.uniform(0.2, 1.0)
        if L > 22 or W > 14:                                               # a long block becomes a row of houses
            n = max(2, int(L / 9))
            f = Frame(cx, cy, deg)
            for i in range(n):
                u = -L / 2 + L * (i + 0.5) / n
                if inside(*f(u, 0).xy, p) or L < 30:
                    house(bm, *f(u, 0).xy, deg, L / n, min(W, 10), h + rnd.uniform(-1.4, 1.4))
        else:
            house(bm, cx, cy, deg, L, W, h)


def parish(bm, cx, cy, deg, L, W):
    """The small parish church of Saint-Pierre, half way up the village."""
    f = Frame(cx, cy, 20.0)
    z = rock_z(cx, cy)
    block(bm, f, -7.5, 6.0, -4.0, 4.0, z - 4, z + 7.5)
    gable(bm, f, -7.5, 6.0, -4.0, 4.0, z + 7.5, z + 12.0)
    lathe(bm, [(4.0, z - 4), (4.0, z + 5.5), (0.1, z + 8.5)], *f(6.0, 0).xy, 7, GRAN, False, 20 - 90, 110)
    block(bm, f, -9.5, -5.5, -6.5, -2.5, z - 4, z + 12.5)
    cone(bm, *f(-7.5, -4.5).xy, z + 12.5, 3.0, 5.5, SLATE, 4)
    for side in (-1, 1):
        wall_windows(bm, f, side, side * 4.0, -5.0, 5.0, (z + 2.2,), 3.2, 1.3, 3.4, "pointed")


TOWERS = []


def rampart_tower(bm, x, y, r, top, roof=0.0, foot=-0.6):
    prism(bm, (x, y, foot), (x, y, top * 0.42), r * 1.14, r, 20, RAMP, False)
    prism(bm, (x, y, top * 0.42), (x, y, top - 2.2), r, r, 20, RAMP, False)
    prism(bm, (x, y, top - 2.2), (x, y, top - 1.4), r, r + 0.7, 20, GRAN2, False)
    prism(bm, (x, y, top - 1.4), (x, y, top), r + 0.7, r + 0.7, 20, RAMP, False, True)
    n = int(r * 3.4)
    for i in range(n):
        a = 360 * i / n
        p = pol(r + 0.4, a)
        prism(bm, (x + p.x, y + p.y, top - 2.9), (x + p.x, y + p.y, top - 1.7), 0.18, 0.3, 4, TRIM, False)
        q = pol(r + 0.5, a)
        pf.beam(bm, V((x + q.x, y + q.y, top - 0.1)), V((x + q.x, y + q.y, top + 0.9)), 0.9, 0.5, mat=RAMP)
    for a in range(20, 380, 72):
        p = pol(r * 0.995, a)
        t = pol(1, a + 90)
        opening(bm, V((x + p.x, y + p.y, top * 0.55)), t, p.normalized(), 0.45, 1.2, "square", WIN, TRIM, 0.2)
    if roof:
        cone(bm, x, y, top + 0.6, r * 0.9, roof, SLATE, 20)
    TOWERS.append((x, y, r))


def ramparts(bm):
    """The wall of the 13th to 15th centuries round the south and east, on the mapped shore, with its towers."""
    def near(p):
        return min(range(len(RING)), key=lambda i: math.dist(RING[i], p))
    i0, i1 = near((-108, -58)), near((80, 92))
    a = [RING[(i0 + k) % len(RING)] for k in range((i1 - i0) % len(RING) + 1)]
    b = [RING[(i0 - k) % len(RING)] for k in range((i0 - i1) % len(RING) + 1)]
    line = a if min(p[1] for p in a) < min(p[1] for p in b) and max(p[0] for p in a) > 100 else b
    pts = [V((line[0][0], line[0][1], 0))]
    for p in line[1:]:
        q = V((p[0], p[1], 0))
        if (q - pts[-1]).length > 2.5:
            pts.append(q)
    up = V((0, 0, 1))
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        t = (q - p).normalized()
        n = V((-t.y, t.x, 0))
        m = (p + q) / 2
        if inside(m.x + n.x * 2, m.y + n.y * 2, RING):
            n = -n
        low = m.x < -4 and m.y < -40          # under the crag on the south-west the rock itself is the wall
        top = 5.0 if low else 10.5 if m.y < 40 else 8.5
        a0, a1 = p - t * 0.3, q + t * 0.3
        loft(bm, [[a0 + n * 0.9 - up * 0.6, a1 + n * 0.9 - up * 0.6, a1 - n * 1.8 - up * 0.6, a0 - n * 1.8 - up * 0.6],
                  [a0 + up * 2.5, a1 + up * 2.5, a1 - n * 1.8 + up * 2.5, a0 - n * 1.8 + up * 2.5]], RAMP, cap=False)
        loft(bm, [[a0 + up * 2.5, a1 + up * 2.5, a1 - n * 1.8 + up * 2.5, a0 - n * 1.8 + up * 2.5],
                  [a0 + up * (top - 1.4), a1 + up * (top - 1.4), a1 - n * 1.8 + up * (top - 1.4), a0 - n * 1.8 + up * (top - 1.4)]], RAMP)
        loft(bm, [[a0 + n * 0.55 + up * (top - 1.4), a1 + n * 0.55 + up * (top - 1.4), a1 + n * 0.05 + up * (top - 1.4), a0 + n * 0.05 + up * (top - 1.4)],
                  [a0 + n * 0.55 + up * (top + 0.2), a1 + n * 0.55 + up * (top + 0.2), a1 + n * 0.05 + up * (top + 0.2), a0 + n * 0.05 + up * (top + 0.2)]], RAMP)
        L = (q - p).length
        k = max(1, int(L / 1.1))
        for j in range(k):
            c = p.lerp(q, (j + 0.5) / k)
            pf.beam(bm, c + n * 0.35 + up * (top - 2.2), c + n * 0.35 + up * (top - 1.3), 0.35, 0.65, mat=GRAN2)
        k = max(1, int(L / 2.0))
        for j in range(k):
            c = p.lerp(q, (j + 0.5) / k)
            pf.beam(bm, c + n * 0.3 + up * (top + 0.15), c + n * 0.3 + up * (top + 1.1), 0.5, 1.15, mat=RAMP)
        pf.beam(bm, a0 + n * 0.62 + up * 2.4, a1 + n * 0.62 + up * 2.4, 0.25, 0.3, mat=TRIM)
    # towers, clockwise from the south-west
    rampart_tower(bm, -111.0, -53.0, 7.6, 14.5)                               # Tour Gabriel
    prism(bm, (-111, -53, 14.5), (-111, -53, 20.5), 2.6, 2.6, 14, RAMP, False, True)
    cone(bm, -111, -53, 20.5, 3.0, 3.6, SLATE, 14)
    rampart_tower(bm, 53.5, -113.0, 5.2, 13.5, 6.0)                           # Tour du Roi
    rampart_tower(bm, 68.5, -111.5, 4.6, 12.0, 6.5)                           # Tour de l'Arcade
    rampart_tower(bm, 119.5, -84.5, 6.8, 13.0)                                # Tour de la Liberte
    rampart_tower(bm, 140.0, -24.5, 6.4, 15.5)                                # Tour Basse
    rampart_tower(bm, 135.5, 21.0, 5.6, 13.0)                                 # Demi-Lune
    rampart_tower(bm, 127.0, 47.0, 7.2, 12.5)                                 # Tour Boucle
    rampart_tower(bm, 77.5, 90.0, 6.0, 15.0)                                  # Tour du Nord
    # the gate towards the footbridge: the Porte de l'Avancee and the Porte du Roi
    for x, y, w, h in ((8.0, -113.5, 13.0, 7.0), (44.0, -112.0, 9.0, 13.0)):
        f = Frame(x, y, 8.0)
        block(bm, f, -w / 2, w / 2, -2.5, 2.5, -0.5, h, RAMP)
        opening(bm, f(-w / 4, -2.5, 0.0), f.u, -f.v, 2.8, 4.4, "round", WIN, TRIM, 0.7)
        if w > 10:
            opening(bm, f(w / 4, -2.5, 0.0), f.u, -f.v, 1.4, 2.6, "round", WIN, TRIM, 0.5)
        if h > 10:
            gable(bm, f, -w / 2, w / 2, -2.5, 2.5, h, h + 5.0)
            for u in (-2.6, 0, 2.6):
                opening(bm, f(u, -2.5, 7.4), f.u, -f.v, 1.0, 1.7, "square", WIN, TRIM, 0.25)
        else:
            for i in range(int(w / 1.6)):
                block(bm, f, -w / 2 + i * 1.6, -w / 2 + i * 1.6 + 0.9, -2.5, -2.0, h, h + 0.9, RAMP)


def pillette(bm):
    """The Pillette lookout turret and the wall that climbs the crag beside it (refs/cc_39, cc_16)."""
    x, y = -29.0, -87.0
    z = rock_z(x, y)
    prism(bm, (x, y, z - 5), (x, y, z + 7), 1.9, 1.7, 12, GRAN, False, True)
    prism(bm, (x, y, z + 6.4), (x, y, z + 7.2), 2.1, 2.1, 12, TRIM, False, True)
    cone(bm, x, y, z + 7.2, 2.2, 3.6)
    line = [(-29.0, -87.0), (-18.0, -76.0), (-6.0, -68.0), (10.0, -62.0), (24.0, -60.0)]
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        a, b = V((x0, y0, rock_z(x0, y0))), V((x1, y1, rock_z(x1, y1)))
        pf.beam(bm, a + V((0, 0, -1.0)), b + V((0, 0, -1.0)), 1.1, 7.0, mat=GRAN2)
        pf.beam(bm, a + V((0, 0, 2.7)), b + V((0, 0, 2.7)), 1.4, 0.4, mat=TRIM)


def garden_walls(bm):
    """The retaining walls that terrace the south and east slopes: each follows one height of the ground."""
    cx, cy = -7.0, -1.0
    for level, b0, b1 in ((20.0, 188, 292), (31.0, 215, 345), (43.0, 245, 330), (24.0, 320, 400)):
        pts = []
        for a in range(b0, b1 + 1, 4):
            d = pol(1, a)
            r = 130.0
            while r > 15 and rock_z(cx + d.x * r, cy + d.y * r) < level:
                r -= 0.8
            pts.append(V((cx + d.x * r, cy + d.y * r, level)))
        for p, q in zip(pts, pts[1:]):
            if (q - p).length > 16:
                continue
            t = (q - p).normalized() * 0.3
            pf.beam(bm, p - t + V((0, 0, -1.5)), q + t + V((0, 0, -1.5)), 0.9, 5.0, mat=GRAN)
            pf.beam(bm, p - t + V((0, 0, 1.1)), q + t + V((0, 0, 1.1)), 1.1, 0.35, mat=TRIM)


def surf(x, y):
    """The rock as drawn: the held survey plus small noise for crags. Everything that grows or lies on it uses this."""
    z = rock_z(x, y)
    e = min((math.dist((x, y), p) for p in RING), default=20.0)
    crag = noise.fractal(V((x * 0.07, y * 0.07, z * 0.05)), 0.7, 2.0, 4)
    amp = min(1.0, max(0.0, (z - 5) / 18)) * min(1.0, e / 10)
    return max(-0.2, z + crag * 3.2 * amp) if z > 1 else z


def rock(mp, M):
    """The granite rock itself, from the survey, with small noise for crags; grass and scrub settle on the gentler parts."""
    st = 2.2
    xs, ys = [-145 + st * i for i in range(132)], [-125 + st * i for i in range(110)]
    bm = bmesh.new()
    P = {}

    def seg_near(x, y):
        best = None
        for (a, b), (c, d) in zip(RING, RING[1:] + RING[:1]):
            dx, dy = c - a, d - b
            k = max(0, min(1, ((x - a) * dx + (y - b) * dy) / (dx * dx + dy * dy + 1e-9)))
            q = (a + dx * k, b + dy * k)
            e = math.dist((x, y), q)
            if best is None or e < best[0]:
                best = (e, q)
        return best
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            ins = inside(x, y, RING)
            e, q = seg_near(x, y)
            if not ins and e > st * 1.5:
                continue
            if not ins or e < 2.0:
                xx, yy, z = q[0], q[1], -0.5
                xx, yy = xx + (x - xx) * 0.05, yy + (y - yy) * 0.05
            else:
                z = surf(x, y)
                xx, yy = x, y
            P[i, j] = bm.verts.new((xx, yy, z))
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            k = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if all(a in P for a in k):
                f = bm.faces.new([P[a] for a in k])
                f.smooth = True
    pf.mesh_obj("ms_rock", bm, [M])


def crags(mat_rock):
    """Broken granite standing out of the slopes, thickest on the south-west crag above the entrance (refs/cc_39)."""
    bm = bmesh.new()
    k = 0
    while k < 520:
        if k < 330:
            x, y = rnd.uniform(-75, 8), rnd.uniform(-100, -52)
        else:
            x, y = rnd.uniform(-130, 90), rnd.uniform(-95, 100)
        k += 1
        if not inside(x, y, RING) or not all(math.dist((x, y), (a, b)) > c + 2.5 for a, b, c in HOUSES + TOWERS):
            continue
        u, v = CH.local(x, y)
        if -60 < u < 42 and -40 < v < 18:
            continue
        u, v = ME.local(x, y)
        if -34 < u < 41 and -18 < v < 8:
            continue
        z = surf(x, y)
        if z < 2.5 or (k > 330 and not (noise.noise(V((x * 0.05, y * 0.05, 1.0))) > 0.12)):
            continue
        r = rnd.uniform(1.4, 3.6)
        c = V((x, y, z - r * 0.25))
        before = len(bm.verts)
        vs = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)["verts"]
        tilt = rnd.uniform(0, 6.28)
        for w in vs:
            n = 1.0 + 0.5 * noise.noise(w.co * (1.6 / r) + V((k, 0, 0)))
            p = w.co * n
            p = V((p.x * math.cos(tilt) - p.y * math.sin(tilt), p.x * math.sin(tilt) + p.y * math.cos(tilt), p.z * 1.15 + p.x * 0.35))
            w.co = c + p
    pf.mesh_obj("ms_crags", bm, [mat_rock])


def evergreens(bm):
    """Holm oaks and ivy that keep their leaves all year, in clumps on the south and east slopes."""
    got = 0
    for _ in range(3000):
        x, y = rnd.uniform(-70, 85), rnd.uniform(-88, -30)
        u, v = CH.local(x, y)
        if -60 < u < 42 and -41 < v < 18:
            continue
        if not inside(x, y, RING) or not all(math.dist((x, y), (a, b)) > c + 3.5 for a, b, c in HOUSES + TOWERS):
            continue
        z = surf(x, y)
        if z < 14 or noise.noise(V((x * 0.06, y * 0.06, 11.0))) < 0.0:
            continue
        h = rnd.uniform(2.0, 4.2)
        prism(bm, (x, y, z - 0.5), (x, y, z + h * 0.7), 0.25, 0.18, 5, TIMBER, False)
        for i in range(5):
            d = pol(rnd.uniform(0.3, 1.8), rnd.uniform(0, 360))
            bmesh_blob(bm, V((x + d.x, y + d.y, z + h * rnd.uniform(0.55, 1.15))), rnd.uniform(1.0, 2.1), LEAF)
        got += 1
        if got >= 85:
            break


def greenery(bm, mp):
    """Trees and bushes on the slopes, thickest on the south and north, never on a roof or a wall."""
    trees = []
    forests = [[tuple(p) for p in a["p"]] for a in OSM["areas"] if a.get("k") in ("forest", "park", "scrub", "grass")]

    def clear(x, y, r):
        u, v = CH.local(x, y)
        if -60 - r < u < 44 + r and -39 - r < v < 18 + r:
            return False
        u, v = ME.local(x, y)
        if -33 - r < u < 40 + r and -18 - r < v < 7 + r:
            return False
        return all(math.dist((x, y), (a, b)) > c + r for a, b, c in HOUSES + TOWERS)
    n = 0
    while n < 2600:
        x, y = rnd.uniform(-135, 130), rnd.uniform(-105, 105)
        n += 1
        if not inside(x, y, RING) or not clear(x, y, 2.0):
            continue
        z = surf(x, y)
        if z < 10:
            continue
        g = noise.noise(V((x * 0.045, y * 0.045, 5.0)))
        green = any(inside(x, y, f) for f in forests)
        if not green and g < 0.05:
            continue
        if (green or g > 0.22) and rnd.random() < 0.45 and len(trees) < 420:
            trees.append((x, y, z - 0.8, rnd.uniform(0.42, 0.72), rnd.choice((0, 0, 1, 1, 1, 0, 0, 1, 4)), rnd.uniform(0, 6.28)))
        elif rnd.random() < 0.6:
            r = rnd.uniform(0.9, 2.3)
            bmesh_blob(bm, V((x, y, z - r * 0.1)), r, LEAF if rnd.random() < 0.6 else GREEN)
    mp.extra_trees = trees


def bmesh_blob(bm, c, r, m):
    """A low, rounded, ragged shrub hugging the ground."""
    top = bm.verts.new(c + V((0, 0, r * 0.8)))
    low = bm.verts.new(c - V((0, 0, r * 0.8)))
    rings = []
    for rr, zz in ((0.72, -0.3), (1.0, 0.1), (0.68, 0.55)):
        ring = []
        for i in range(9):
            p = pol(r * rr * rnd.uniform(0.8, 1.2), i * 40 + zz * 30)
            ring.append(bm.verts.new(c + V((p.x, p.y, (zz + rnd.uniform(-0.12, 0.12)) * r))))
        rings.append(ring)
    for i in range(9):
        j = (i + 1) % 9
        fs = [bm.faces.new((rings[0][j], rings[0][i], low)), bm.faces.new((rings[2][i], rings[2][j], top))]
        fs += [bm.faces.new((a[i], a[j], b[j], b[i])) for a, b in zip(rings, rings[1:])]
        for f in fs:
            f.material_index, f.smooth = m, True


def build(mp):
    mp.areas = [a for a in mp.areas if a["k"] != "wetland"]          # the mapped tidal flats are bare sand, not woods
    M = [mat("ms_granite", (0.31, 0.235, 0.14), 0.92, ), mat("ms_granite2", (0.23, 0.18, 0.11), 0.92, ), mat("ms_dressed", (0.43, 0.34, 0.21), 0.9, ),
         mat("ms_slate", (0.048, 0.055, 0.070), 0.85), mat("ms_slatepale", (0.12, 0.13, 0.145), 0.8), mat("ms_copper", (0.085, 0.19, 0.15), 0.55, 0.3, (0.6, 0.9, 0.8), 0.05),
         mat("ms_gold", (0.90, 0.60, 0.13), 0.3, 0.7, (1.0, 0.75, 0.3), 0.9), mat("ms_window", (0.018, 0.024, 0.032), 0.3, 0.0, (1.0, 0.68, 0.30), 0.10),
         mat("ms_render", (0.55, 0.50, 0.40), 0.9), mat("ms_render2", (0.40, 0.33, 0.22), 0.9), mat("ms_timber", (0.085, 0.038, 0.02), 0.85), mat("ms_brick", (0.25, 0.085, 0.045), 0.9),
         mat("ms_ramp", (0.43, 0.32, 0.17), 0.92, ), mat("ms_grass", (0.07, 0.125, 0.026), 0.95), mat("ms_leaf", (0.035, 0.072, 0.020), 0.95),
         mat("ms_lamplit", (0.020, 0.024, 0.030), 0.3, 0.0, (1.0, 0.62, 0.25), 1.6)]
    r = pf.rock_mat("ms_rock", (0.30, 0.25, 0.17), (0.11, 0.095, 0.068), moss=(0.060, 0.100, 0.028), moss_at=(0.52, 0.76), strata=0.25, stains=0.45, scale=1.0)
    rock(mp, r)
    tw, fl = bmesh.new(), bmesh.new()
    for name, fn in (("ms_church", lambda b: church(b, tw, fl)), ("ms_lodgings", lambda b: (south_range(b, fl), merveille(b))), ("ms_village", village), ("ms_ramparts", lambda b: (ramparts(b), garden_walls(b), pillette(b)))):
        bm = bmesh.new()
        fn(bm)
        pf.mesh_obj(name, bm, M)
    pf.mesh_obj("ms_tower", tw, M)
    pf.mesh_obj("ms_platform", fl, M)
    crags(r)
    b = bmesh.new()
    evergreens(b)
    greenery(b, mp)
    pf.mesh_obj("ms_shrubs", b, M)
    people(mp)
    return {"height": TIP}


def people(mp):
    for r in OSM["roads"]:                       # street lamps of the village, as pools of light after dark
        if r.get("name") == "Grande Rue":
            for x, y in r["p"][::3]:
                if inside(x, y, RING):
                    pf.glow(x, y, rock_z(x, y) + 3.2, 3.2, 0.8)
    # the west platform, the terrace, the village street and the sand before the gate
    for i in range(26):
        u, v = rnd.uniform(-55, -34), rnd.uniform(-11, 8)
        pf.stand(*CH(u, v).xy, F + 0.02, rnd.uniform(0, 360))
    pf.walk([(*CH(-56, -8).xy, F + 0.02), (*CH(-34, -4).xy, F + 0.02)], 14, 7.0)
    pf.walk([(*CH(-25, -19).xy, F + 0.02), (*CH(-9, -19).xy, F + 0.02)], 10, 4.0)
    for i in range(24):
        x, y = rnd.uniform(-45, 2), rnd.uniform(-148, -114)
        pf.stand(x, y, 0.05, rnd.uniform(-40, 40))
    pf.walk([(-16, -150, 0.05), (2, -130, 0.05), (6, -119, 0.05)], 18, 6.0)
    pf.walk([(-42, -122, 0.05), (-8, -126, 0.05)], 9, 5.0)
    for r in OSM["roads"]:                       # the village street and stairs, as mapped
        pts = [(x, y, rock_z(x, y) + 0.05) for x, y in r["p"] if inside(x, y, RING)]
        if len(pts) > 1 and (r.get("name") == "Grande Rue" or r.get("k") in ("footway", "steps", "pedestrian")):
            long = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
            if long > 12:
                pf.walk(pts, int(long / (3.0 if r.get("name") == "Grande Rue" else 14.0)), 1.8 if r.get("name") == "Grande Rue" else 0.8)
