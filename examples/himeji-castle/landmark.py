"""Himeji Castle, Japan: the main keep (five roofs outside), its three small keeps and the corridors between them, the curved stone
base, and the gates, turrets and plaster walls round them. Gable places after refs/cc_01, cc_26, cc_38, cc_40 and the Japanese
Wikipedia page on the keep. Local +x runs along the long side of the keep (5.35 degrees south of east), local +y to the north."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V, Matrix
import pf_core as pf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import mat, prism, loft, box

P = json.load(open(os.path.join(HERE, "place.json")))["landmark"]
BEAR, AT = float(P.get("bearing", 5.35)), tuple(P.get("centre", (11.85, -12.05)))
BASE_H = 14.85                                   # stone base of the keep
KEEP_H = 31.5                                    # the wooden keep on it, to the top of the fish
rnd = random.Random(11)
MEASURES = {}

# materials, in this order
WHITE, TILE, RIB, RIDGE, WIN, DARK, STONE, CORNER, SHADE, GOLD, WOOD, PAVE = range(12)

# ---------------------------------------------------------------------------------------------------- the compound on the map
# the ground inside the inner moat: every mapped building here is redrawn as a castle building
PLOT = [(-285, -20), (-190, 30), (-70, 72), (45, 70), (150, 5), (175, -110), (160, -200), (110, -260), (85, -385), (-40, -395), (-110, -335), (-215, -285), (-275, -190)]


def _inside(poly, x, y):
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
            c = not c
    return c


def _rect_of(p):
    """The smallest turned rectangle round a footprint: centre, long side, short side, angle of the long side."""
    best = None
    for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
        a = math.atan2(y1 - y0, x1 - x0)
        c, s = math.cos(a), math.sin(a)
        u = [x * c + y * s for x, y in p]
        v = [-x * s + y * c for x, y in p]
        area = (max(u) - min(u)) * (max(v) - min(v))
        if best is None or area < best[0]:
            mu, mv = (max(u) + min(u)) / 2, (max(v) + min(v)) / 2
            best = (area, (mu * c - mv * s, mu * s + mv * c), max(u) - min(u), max(v) - min(v), a)
    _, ctr, lu, lv, a = best
    if lv > lu:
        lu, lv, a = lv, lu, a + math.pi / 2
    return ctr, lu, lv, a


def _compound():
    path = os.path.join(HERE, "map", "osm.json")
    if not os.path.exists(path):
        return []
    out = []
    for b in json.load(open(path))["buildings"]:
        p = [(float(x), float(y)) for x, y in b["p"]]
        cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        if len(p) >= 3 and _inside(PLOT, cx, cy):
            out.append(dict(b, p=p, c=(cx, cy)))
    return out


BUILT = _compound()
KEEP_OUT = [(AT[0], AT[1], 27.0), (-14.0, 6.0, 24.0), (10.0, 10.0, 20.0), (10.0, -56.0, 27.0), (-28.0, -38.0, 14.0)] + [(b["c"][0], b["c"][1], max(2.0, min(8.0, math.sqrt(abs(_rect_of(b["p"])[1] * _rect_of(b["p"])[2])) / 2))) for b in BUILT]


# ---------------------------------------------------------------------------------------------------- small helpers
class frame:
    """Everything made inside is turned by `ang` radians and moved to (x, y, z)."""

    def __init__(self, bm, x=0.0, y=0.0, z=0.0, ang=0.0):
        self.bm, self.M = bm, Matrix.Translation((x, y, z)) @ Matrix.Rotation(ang, 4, "Z")

    def __enter__(self):
        self.n = len(self.bm.verts)
        return self

    def __exit__(self, *a):
        self.bm.verts.ensure_lookup_table()
        bmesh.ops.transform(self.bm, matrix=self.M, verts=self.bm.verts[self.n:])


def face(bm, pts, m, smooth=False):
    f = bm.faces.new([bm.verts.new(V(p)) for p in pts])
    f.material_index, f.smooth = m, smooth
    return f


def sp(k, a, o, z):
    """A point of side k (0 south, 1 east, 2 north, 3 west): a along the face, o out from the middle."""
    x, y = ((a, -o), (o, a), (-a, o), (-o, -a))[k]
    return V((x, y, z))


def sbox(bm, k, a0, a1, o0, o1, z0, z1, m):
    loft(bm, [[sp(k, a0, o1, z), sp(k, a1, o1, z), sp(k, a1, o0, z), sp(k, a0, o0, z)] for z in (z0, z1)], m)


def ridge(bm, pts, r, m=RIDGE):
    for a, b in zip(pts, pts[1:]):
        prism(bm, a, b, r, n=4, mat=m, smooth=False, cap=True, turn=math.pi / 4)


def ornament(bm, p, s=0.4, m=DARK):
    loft(bm, [[p + V((dx * s * w, dy * s * w, z * s)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z in ((0.55, -0.3), (0.7, 0.5), (0.15, 1.3))], m)


# ---------------------------------------------------------------------------------------------------- roofs
def skirt(bm, w, d, iw, idp, ze, zt, over, lift=0.7, bumps=(), pitch=0.55, brackets=True, sides=(0, 1, 2, 3), soffit=True):
    """A tiled roof all round: from the eaves (walls w x d plus `over`) up to a rectangle iw x idp. Eaves turn up at the corners.
    bumps: (side, centre, half width, height) of a curved gable (karahafu) that lifts the eave. White plaster ribs cover the tile joints."""
    for k in sides:
        L, Lo = (w / 2 + over, d / 2 + over) if k in (0, 2) else (d / 2 + over, w / 2 + over)
        Li, oi = (iw / 2, idp / 2) if k in (0, 2) else (idp / 2, iw / 2)
        mine = [b[1:] for b in bumps if b[0] == k]

        def bump(a):
            h = 0.0
            for c, hw, hh in mine:
                t = abs(a - c) / hw
                if t < 1.0:
                    h = max(h, hh * (0.5 + 0.5 * math.cos(math.pi * t)) ** 1.2)
            return h

        def pt(f, s, dz=0.0):
            half = L + (Li - L) * s
            a = f * half
            b = bump(a) * max(0.0, 1.0 - s) ** 0.8
            return sp(k, a, Lo + (oi - Lo) * s + (0.25 * min(1.0, bump(a)) * (1 - s)), ze + (zt - ze) * s ** 1.35 + lift * abs(f) ** 5 * (1 - s) ** 2 + b + dz)
        n = max(6, int(2 * L / 1.5))
        fs = [-1 + 2 * i / n for i in range(n + 1)] + [-0.93, 0.93]
        for c, hw, hh in mine:
            fs += [max(-1, min(1, (c + hw * t) / L)) for t in [i / 7 - 1 for i in range(15)]]
        fs = sorted(set(round(f, 4) for f in fs))
        S = (0.0, 0.25, 0.55, 1.0)
        for f0, f1 in zip(fs, fs[1:]):
            for s0, s1 in zip(S, S[1:]):
                face(bm, [pt(f0, s0), pt(f1, s0), pt(f1, s1), pt(f0, s1)], TILE, True)
            face(bm, [pt(f0, 0, -0.16), pt(f1, 0, -0.16), pt(f1, 0), pt(f0, 0)], RIB)                       # the tile ends along the eave
            face(bm, [pt(f0, 0, -0.48), pt(f1, 0, -0.48), pt(f1, 0, -0.16), pt(f0, 0, -0.16)], WHITE)      # the thick plastered eave
            if soffit:
                def under(f):
                    a = f * (L - over)
                    return sp(k, a, Lo - over - 0.02, ze - 0.05 + bump(f * L) * 0.75)
                face(bm, [under(f0), under(f1), pt(f1, 0, -0.48), pt(f0, 0, -0.48)], SHADE)
        # ribs: white plaster over the joints, straight up the slope
        m = int((2 * L - 0.3) / pitch)
        for i in range(m + 1):
            a = -L + 0.15 + (2 * L - 0.3) * i / max(1, m)
            smax = 1.0 if abs(a) <= Li else max(0.0, (L - abs(a)) / max(1e-6, L - Li))
            if smax < 0.06:
                continue
            ss = [smax * t for t in (0.0, 0.3, 0.62, 1.0)]
            pts = []
            for s in ss:
                half = L + (Li - L) * s
                pts.append([pt(max(-1, min(1, (a + da) / half)), s, dz) for da, dz in ((-0.12, 0.01), (0.0, 0.14), (0.12, 0.01))])
            for A, B in zip(pts, pts[1:]):
                for j in (0, 1):
                    face(bm, [A[j], A[j + 1], B[j + 1], B[j]], RIB)
            face(bm, [pts[0][0] + sp(k, 0, 0.03, 0), pts[0][2] + sp(k, 0, 0.03, 0), pts[0][1] + sp(k, 0, 0.03, 0)], DARK)
        # the ridge down each corner, with a raised end
        hipline = [pt(1.0, s, 0.17) for s in (0.0, 0.22, 0.5, 0.75, 1.0)]
        ridge(bm, hipline, 0.24)
        ornament(bm, hipline[0] + V((0, 0, 0.05)), 0.32)
        if brackets and soffit:
            nb = int(2 * (L - over) / 1.9)
            for i in range(nb + 1):
                a = -(L - over) + 0.35 + (2 * (L - over) - 0.7) * i / max(1, nb)
                if bump(a) > 0.2:
                    continue
                q = [(Lo - over - 0.03, ze - 1.05), (Lo - over + 0.2, ze - 1.05), (Lo - 0.35, ze - 0.42), (Lo - over - 0.03, ze - 0.05)]
                loft(bm, [[sp(k, a + da, o, z) for o, z in q] for da in (0.13, -0.13)], WHITE)
        for c, hw, hh in mine:      # the hanging board and the little ridge of a curved gable
            ridge(bm, [pt(c / L, s, 0.22) for s in (0.0, 0.3, 0.65, 1.0)], 0.2)
            ornament(bm, pt(c / L, 0.0, 0.25), 0.3)
            o = Lo + 0.27
            face(bm, [sp(k, c - 0.6, o, ze + hh - 0.5), sp(k, c, o, ze + hh - 1.15), sp(k, c + 0.6, o, ze + hh - 0.5), sp(k, c, o, ze + hh - 0.25)], RIDGE)


def gable(bm, k, c, w, h, z0, of, ob, over=0.55, window=False, pitch=0.55):
    """A triangular gable on side k: white wall at distance `of` from the middle, tiled slopes running back to `ob`, ridge and fish on top."""
    hw, zr = w / 2, z0 + h
    ofr = of + over

    def curve(t, side):      # t 0 at the ridge, 1 at the foot
        return c + side * (hw + 0.55) * t, z0 - 0.15 + (h + 0.5) * (1 - t) ** 1.45 + 0.28 * t ** 6
    T = (0.0, 0.18, 0.4, 0.65, 0.85, 1.0)
    face(bm, [sp(k, c - hw + 0.35, of, z0 - 0.5), sp(k, c + hw - 0.35, of, z0 - 0.5), sp(k, c + hw - 0.35, of, z0), sp(k, c, of, zr - 0.05), sp(k, c - hw + 0.35, of, z0)], WHITE)
    for side in (-1, 1):
        for t0, t1 in zip(T, T[1:]):
            (a0, y0), (a1, y1) = curve(t0, side), curve(t1, side)
            q = [sp(k, a0, ofr, y0), sp(k, a0, ob, y0), sp(k, a1, ob, y1), sp(k, a1, ofr, y1)]
            face(bm, q if side < 0 else q[::-1], TILE, True)
            # the verge: a ridge of tiles, then the deep white barge board under it
            q = [sp(k, a0, ofr, y0), sp(k, a1, ofr, y1), sp(k, a1, ofr, y1 - 0.22), sp(k, a0, ofr, y0 - 0.22)]
            face(bm, q if side > 0 else q[::-1], RIB)
            q = [sp(k, a0, ofr - 0.12, y0 - 0.22), sp(k, a1, ofr - 0.12, y1 - 0.22), sp(k, a1, ofr - 0.12, y1 - 0.72), sp(k, a0, ofr - 0.12, y0 - 0.72)]
            face(bm, q if side > 0 else q[::-1], WHITE)
            q = [sp(k, a0, of, y0 - 0.72), sp(k, a1, of, y1 - 0.72), sp(k, a1, ofr - 0.12, y1 - 0.72), sp(k, a0, ofr - 0.12, y0 - 0.72)]
            face(bm, q if side > 0 else q[::-1], SHADE)
        ridge(bm, [sp(k, curve(t, side)[0], ofr - 0.1, curve(t, side)[1] + 0.14) for t in T], 0.18)
        n = int((ofr - ob - 0.5) / pitch)
        for i in range(n):
            o = ofr - 0.55 - pitch * i
            pts = [[sp(k, curve(t, side)[0], o + do, curve(t, side)[1] + dz) for do, dz in ((-0.12, 0.01), (0.0, 0.14), (0.12, 0.01))] for t in (0.0, 0.3, 0.65, 1.0)]
            for A, B in zip(pts, pts[1:]):
                for j in (0, 1):
                    face(bm, [A[j], A[j + 1], B[j + 1], B[j]], RIB)
    ridge(bm, [sp(k, c, ofr, zr + 0.5), sp(k, c, ob, zr + 0.5)], 0.3)
    ornament(bm, sp(k, c, ofr - 0.1, zr + 0.65), 0.5)
    s = min(1.0, w / 12.0)      # the carved pendant under the point
    o = ofr - 0.05
    face(bm, [sp(k, c - 1.1 * s, o, zr - 0.9), sp(k, c - 0.45 * s, o, zr - 1.9 * s - 0.4), sp(k, c, o, zr - 1.5 * s - 0.4), sp(k, c + 0.45 * s, o, zr - 1.9 * s - 0.4),
              sp(k, c + 1.1 * s, o, zr - 0.9), sp(k, c, o, zr - 0.45)], RIDGE)
    if window:
        wall_window(bm, k, c, of, z0 + 0.35, min(w * 0.36, 5.0), min(1.25, h * 0.28), int(min(w * 0.36, 5.0) / 0.5))
    elif h > 2.2:
        for da in (-0.55, 0.15):
            sbox(bm, k, c + da, c + da + 0.4, of - 0.02, of + 0.05, z0 + 0.35, z0 + 0.95, WIN)


def wall_window(bm, k, a, o, z, w, h, bars=3):
    """A dark opening with white bars, a sill and a lintel."""
    face(bm, [sp(k, a - w / 2, o + 0.03, z), sp(k, a + w / 2, o + 0.03, z), sp(k, a + w / 2, o + 0.03, z + h), sp(k, a - w / 2, o + 0.03, z + h)], WIN)
    for i in range(1, bars + 1):
        b = a - w / 2 + w * i / (bars + 1)
        face(bm, [sp(k, b - 0.08, o + 0.09, z), sp(k, b + 0.08, o + 0.09, z), sp(k, b + 0.08, o + 0.09, z + h), sp(k, b - 0.08, o + 0.09, z + h)], WHITE)
    for z0, z1 in ((z - 0.16, z), (z + h, z + h + 0.18)):
        sbox(bm, k, a - w / 2 - 0.12, a + w / 2 + 0.12, o - 0.02, o + 0.14, z0, z1, WHITE)
    for a0 in (a - w / 2 - 0.12, a + w / 2):
        sbox(bm, k, a0, a0 + 0.12, o - 0.02, o + 0.12, z, z + h, WHITE)


def bell_window(bm, k, a, o, z, w=1.15, h=1.75):
    """The bell-shaped window of the small keeps, in a dark and gilded frame."""
    def outline(g):
        hw = w / 2 + g
        pts = [(a - hw - 0.1, z - g), (a + hw + 0.1, z - g), (a + hw * 0.92, z + h * 0.45)]
        pts += [(a + hw * 0.85 * math.cos(math.radians(t)), z + h * 0.55 + (h * 0.45 + g) * math.sin(math.radians(t))) for t in (10, 40, 65)]
        pts += [(a, z + h + g + 0.2)]
        pts += [(a + hw * 0.85 * math.cos(math.radians(t)), z + h * 0.55 + (h * 0.45 + g) * math.sin(math.radians(t))) for t in (115, 140, 170)]
        return pts + [(a - hw * 0.92, z + h * 0.45)]
    face(bm, [sp(k, x, o + 0.04, y) for x, y in outline(0.17)], DARK)
    face(bm, [sp(k, x, o + 0.07, y) for x, y in outline(0.06)], GOLD)
    face(bm, [sp(k, x, o + 0.10, y) for x, y in outline(-0.03)], WIN)


def shachi(bm, x, y, z, dirx, s=1.0):
    """The fish ornament: head down on the ridge, tail in the air."""
    pts = [V((x + dirx * a * s, y, z + b * s)) for a, b in ((0.35, 0.1), (0.0, 0.35), (-0.2, 0.75), (-0.12, 1.1), (0.1, 1.35))]
    for (p, q), (r0, r1) in zip(zip(pts, pts[1:]), ((0.26, 0.24), (0.24, 0.17), (0.17, 0.11), (0.11, 0.07))):
        prism(bm, p, q, r0 * s, r1 * s, n=6, mat=DARK, cap=True)
    t = pts[-1]
    for dy in (-1, 1):
        face(bm, [t + V((0, 0, -0.15 * s)), t + V((dirx * 0.4 * s, dy * 0.28 * s, 0.25 * s)), t + V((0, 0, 0.05 * s))], DARK)
        face(bm, [pts[1] + V((0, dy * 0.18 * s, 0)), pts[1] + V((-dirx * 0.1 * s, dy * 0.55 * s, 0.35 * s)), pts[2] + V((0, dy * 0.15 * s, 0))], DARK)


def top_roof(bm, w, d, ze, ridge_z, over, lift=0.9, bumps=(), fish=1.0):
    """The hip-and-gable roof on top: a skirt, then two slopes with a gable at each end of the long side."""
    long_x = w >= d
    iw, idp = (w * 0.86, d * 0.62) if long_x else (w * 0.62, d * 0.86)
    zt = ze + (ridge_z - ze) * 0.36
    skirt(bm, w, d, iw, idp, ze, zt, over, lift, bumps)
    L, half = (iw, idp) if long_x else (idp, iw)
    for k in ((1, 3) if long_x else (0, 2)):
        gable(bm, k, 0.0, half - 0.1, ridge_z - zt - 0.35, zt - 0.15, L / 2 - 0.25, 0.0, over=0.55)
    for s in (-1, 1):
        x, y = (s * (L / 2 - 0.1), 0.0) if long_x else (0.0, s * (L / 2 - 0.1))
        if long_x:
            shachi(bm, x, y, ridge_z + 0.25, -s, fish)
        else:
            with frame(bm, x, y, ridge_z + 0.25, math.pi / 2):
                shachi(bm, 0, 0, 0, -s, fish)


def floor(bm, w, d, z0, z1):
    box(bm, -w / 2, -d / 2, w / 2, d / 2, z0, z1, WHITE)
    for k, (L, o) in enumerate(((w, d), (d, w), (w, d), (d, w))):      # two plaster mouldings that catch the light
        sbox(bm, k, -L / 2 - 0.06, L / 2 + 0.06, o / 2 - 0.02, o / 2 + 0.09, z1 - 1.25, z1 - 1.13, WHITE)


def row(bm, k, dist, z, places, w=0.75, h=1.35, bars=2, pair=0.0):
    for a in places:
        for p in ((a - pair / 2, a + pair / 2) if pair else (a,)):
            wall_window(bm, k, p, dist, z, w, h, bars)


# ---------------------------------------------------------------------------------------------------- the main keep
def main_keep(bm):
    W1, D1, W2, D2, W3, D3, W4, D4, W5, D5 = 25.6, 19.7, 25.0, 19.2, 21.6, 15.8, 17.6, 12.0, 13.8, 9.9
    floor(bm, W1, D1, 0.0, 5.1)
    floor(bm, W2, D2, 4.6, 10.4)
    floor(bm, W3, D3, 10.4, 16.0)
    floor(bm, W4, D4, 16.0, 21.4)
    floor(bm, W5, D5, 21.4, 26.4)
    # roof 1: a lean-to all round, a curved gable on the east side
    skirt(bm, W1, D1, W2, D2, 4.5, 5.9, 1.9, 0.55, [(1, 0.0, 4.2, 1.3)])
    # roof 2: the big gables east and west start here; a wide curved gable on the south over a projecting lattice window
    skirt(bm, W2, D2, W3, D3, 9.5, 12.2, 1.9, 0.75, [(0, 0.0, 6.2, 1.55)])
    skirt(bm, W3, D3, W4, D4, 14.9, 17.5, 1.9, 0.75)
    skirt(bm, W4, D4, W5, D5, 20.3, 22.8, 1.9, 0.75, [(1, 0.0, 3.6, 1.35), (3, 0.0, 3.6, 1.35)])
    top_roof(bm, W5, D5, 25.7, KEEP_H - 1.55, 2.0, 0.9, [(0, 0.0, 3.8, 1.25), (2, 0.0, 3.8, 1.25)], fish=1.1)
    # the two great gables (east and west), from the second roof up through the third
    for k in (1, 3):
        gable(bm, k, 0.0, 14.6, 6.8, 10.45, W2 / 2 + 0.55, W4 / 2 - 0.3, over=0.8, window=True)
    # south and north: a pair of gables on the third roof, one on the fourth
    for k in (0, 2):
        for c in (-5.3, 5.3):
            gable(bm, k, c, 8.2, 3.7, 15.35, D3 / 2 + 0.85, D4 / 2 - 0.3)
        gable(bm, k, 0.0, 7.4, 3.5, 20.75, D4 / 2 + 0.85, D5 / 2 - 0.3)
    gable(bm, 3, -6.2, 5.6, 2.5, 4.85, W1 / 2 + 1.0, W2 / 2 - 0.3)      # the small gable low on the west face
    # the projecting lattice bay under the south curved gable
    sbox(bm, 0, -4.9, 4.9, D2 / 2 - 0.1, D2 / 2 + 0.75, 5.9, 9.4, WHITE)
    wall_window(bm, 0, 0.0, D2 / 2 + 0.75, 6.9, 9.0, 1.7, 17)
    sbox(bm, 1, -3.6, 3.6, W1 / 2 - 0.1, W1 / 2 + 0.7, 1.0, 4.4, WHITE)
    wall_window(bm, 1, 0.0, W1 / 2 + 0.7, 1.9, 6.6, 1.6, 12)
    # windows, floor by floor
    for k, (L, o) in enumerate(((W1, D1), (D1, W1), (W1, D1), (D1, W1))):
        n = int(L / 5.2)
        row(bm, k, o / 2, 1.9, [-L / 2 + 3.0 + (L - 6.0) * i / (n - 1) for i in range(n)] if k != 1 else [-7.4, 7.4], 0.85, 1.35, 3, pair=1.4)
    for k, (L, o) in enumerate(((W2, D2), (D2, W2), (W2, D2), (D2, W2))):
        row(bm, k, o / 2, 6.6, [-9.4, -6.9, 6.9, 9.4] if k in (0, 2) else [-7.4, 7.4], 0.75, 1.45, 2)
    for k, (L, o) in enumerate(((W3, D3), (D3, W3), (W3, D3), (D3, W3))):
        row(bm, k, o / 2, 12.3, [-8.6, -4.4, -1.6, 1.6, 4.4, 8.6] if k in (0, 2) else [-5.9, 5.9], 0.7, 1.4, 2)
    for k, (L, o) in enumerate(((W4, D4), (D4, W4), (W4, D4), (D4, W4))):
        row(bm, k, o / 2, 17.8, [-6.4, -2.6, 0.0, 2.6, 6.4] if k in (0, 2) else [-3.4, 3.4], 0.7, 1.15, 2)
    # the top floor: tall windows, and posts and beams that show in the plaster
    for k, (L, o) in enumerate(((W5, D5), (D5, W5), (W5, D5), (D5, W5))):
        for a in ([-2.5, -0.85, 0.85, 2.5] if k in (0, 2) else [-2.0, 0.0, 2.0]):
            wall_window(bm, k, a, o / 2, 22.9, 0.95, 1.8, 1)
        for i in range(8):
            a = -L / 2 + 0.12 + (L - 0.24) * i / 7
            sbox(bm, k, a - 0.1, a + 0.1, o / 2 - 0.02, o / 2 + 0.07, 22.6, 25.6, WHITE)
        sbox(bm, k, -L / 2, L / 2, o / 2 - 0.02, o / 2 + 0.1, 24.95, 25.15, WHITE)
    # stone-drop bays at the corners
    for k, a in ((0, -11.4), (0, 11.4), (1, -8.4), (3, 8.4)):
        o = (D1 if k in (0, 2) else W1) / 2
        loft(bm, [[sp(k, a - 1.2, o + d, z), sp(k, a + 1.2, o + d, z), sp(k, a + 1.2, o - 0.1, z), sp(k, a - 1.2, o - 0.1, z)] for d, z in ((0.75, 0.15), (0.05, 2.5))], WHITE)
    MEASURES["ground_floor_long"], MEASURES["ground_floor_short"] = W1, D1
    MEASURES["top_floor_long"], MEASURES["top_floor_short"] = W5, D5


def small_keep(bm, w, d, ridge_z, gables=(), bells=(0, 3), karahafu=()):
    """A three-roofed small keep. gables: sides with a triangle on the second roof; karahafu: sides with a curved eave on the first."""
    h = ridge_z
    e1, e2, e3 = h * 0.29, h * 0.54, h * 0.80
    w2, d2, w3, d3 = w * 0.84, d * 0.84, w * 0.60, d * 0.62
    floor(bm, w, d, 0.0, e1 + 0.6)
    floor(bm, w2, d2, e1 + 0.5, e2 + 0.6)
    floor(bm, w3, d3, e2 + 0.5, e3 + 0.6)
    skirt(bm, w, d, w2, d2, e1, e1 + 1.15, 1.35, 0.5, [(k, 0.0, 3.0, 0.95) for k in karahafu])
    skirt(bm, w2, d2, w3, d3, e2, e2 + 1.6, 1.3, 0.55)
    top_roof(bm, w3, d3, e3, h - 0.85, 1.35, 0.65, fish=0.62)
    for k in gables:
        L, o = (w2, d2) if k in (0, 2) else (d2, w2)
        o3 = d3 if k in (0, 2) else w3
        gable(bm, k, 0.0, L * 0.62, h * 0.17, e2 + 0.3, o / 2 + 0.6, o3 / 2 - 0.25)
    for k, (L, o) in enumerate(((w, d), (d, w), (w, d), (d, w))):
        row(bm, k, o / 2, e1 * 0.36, [-L * 0.28, L * 0.28], 0.65, 1.1, 2, pair=1.1)
        row(bm, k, (d2 if k in (0, 2) else w2) / 2, e1 + 1.7, [-L * 0.24, 0.0, L * 0.24], 0.6, 1.0, 2)
        a, oo = (w3, d3) if k in (0, 2) else (d3, w3)
        if k in bells:
            for p in (-a * 0.24, a * 0.24):
                bell_window(bm, k, p, oo / 2, e2 + 1.95, 0.95, min(1.6, e3 - e2 - 2.4))
        else:
            row(bm, k, oo / 2, e2 + 2.0, [-a * 0.22, a * 0.22], 0.65, 1.15, 2)


def corridor(bm, length, depth, e1=4.3, e2=8.4, top=10.6):
    """A two-storey corridor between two keeps, its long side along x."""
    floor(bm, length, depth, 0.0, e2 + 0.4)
    skirt(bm, length, depth, length, depth - 0.1, e1, e1 + 0.9, 1.1, 0.0, brackets=True, sides=(0, 2))
    skirt(bm, length, depth, length, 0.4, e2, top, 1.15, 0.0, sides=(0, 2))
    ridge(bm, [V((-length / 2 - 0.4, 0, top + 0.2)), V((length / 2 + 0.4, 0, top + 0.2))], 0.3)
    for k in (0, 2):
        n = max(1, int(length / 3.4))
        for i in range(n):
            a = -length / 2 + length * (i + 0.5) / n
            wall_window(bm, k, a, depth / 2, 1.4, 0.7, 1.15, 2)
            row(bm, k, depth / 2, 5.9, [a], 0.65, 1.2, 2, pair=1.0)


# ---------------------------------------------------------------------------------------------------- stone
def offset(poly, e):
    """A polygon (counter-clockwise) moved outwards by e."""
    out = []
    n = len(poly)
    for i in range(n):
        p0, p, p1 = V((*poly[i - 1], 0)), V((*poly[i], 0)), V((*poly[(i + 1) % n], 0))
        d0, d1 = (p - p0).normalized(), (p1 - p).normalized()
        n0, n1 = V((d0.y, -d0.x, 0)), V((d1.y, -d1.x, 0))
        m = (n0 + n1) / max(0.4, 1 + n0.dot(n1))
        out.append((p.x + m.x * e, p.y + m.y * e))
    return out


def stone_base(bm, poly, top, foot, batter=0.34, top_mat=PAVE, corners=True):
    """The curved stone base: nearly upright at the top, spreading at the foot like a fan."""
    H = top - foot
    K = 9
    rings = []
    for i in range(K + 1):
        t = 1 - i / K                                    # bottom first
        rings.append([V((x, y, top - H * t)) for x, y in offset(poly, batter * H * (0.28 * t + 0.72 * t ** 3.0))])
    loft(bm, rings, STONE, cap=False)
    face(bm, rings[-1], top_mat)
    if not corners:
        return
    n = len(poly)
    for i in range(n):
        a, b, c = V((*poly[i - 1], 0)), V((*poly[i], 0)), V((*poly[(i + 1) % n], 0))
        if (b - a).cross(c - b).z <= 0.1:
            continue
        z, j = top - 0.04, 0
        while z - 0.8 > foot + 1.0:
            t = (top - z + 0.4) / H
            e = batter * H * (0.28 * t + 0.72 * t ** 3.0)
            p = V((*offset(poly, e)[i], 0))
            u, w = (a - b).normalized(), (c - b).normalized()
            if j % 2:
                u, w = w, u
            q = [p + (u + w) * -0.12, p + u * 2.1 + w * -0.12, p + u * 2.1 + w * 0.8, p + w * 0.8 + u * -0.12]
            if (q[1] - q[0]).cross(q[3] - q[0]).z < 0:
                q.reverse()
            loft(bm, [[v + V((0, 0, zz)) for v in q] for zz in (z - 0.74, z)], CORNER)
            z, j = z - 0.8, j + 1


# ---------------------------------------------------------------------------------------------------- walls, turrets, gates
def loophole(bm, k, a, o, z, kind):
    n, r, turn = ((8, 0.23, 0.39), (3, 0.31, math.pi / 2), (4, 0.25, math.pi / 4))[kind]
    face(bm, [sp(k, a + r * math.cos(turn + 2 * math.pi * i / n), o, z + r * math.sin(turn + 2 * math.pi * i / n)) for i in range(n)], WIN)


def dobei(bm, line, z_of=None, footing=0.9, h=2.0):
    """A white plaster wall with its own little tiled roof and round, triangle and square loopholes, stepping with the ground."""
    n = 0
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.5:
            continue
        m = max(1, int(round(L / 7.0)))
        for i in range(m):
            ax, ay = x0 + (x1 - x0) * i / m, y0 + (y1 - y0) * i / m
            bx, by = x0 + (x1 - x0) * (i + 1) / m, y0 + (y1 - y0) * (i + 1) / m
            l = L / m
            g = [z_of(x, y) if z_of else pf.gz(x, y) for x, y in ((ax, ay), ((ax + bx) / 2, (ay + by) / 2), (bx, by))]
            z = g[1]
            with frame(bm, (ax + bx) / 2, (ay + by) / 2, z, math.atan2(by - ay, bx - ax)):
                box(bm, -l / 2 - 0.05, -0.5, l / 2 + 0.05, 0.5, min(g) - z - 0.8, footing, STONE)
                box(bm, -l / 2 - 0.02, -0.28, l / 2 + 0.02, 0.28, footing, footing + h, WHITE)
                zt = footing + h
                for s in (-1, 1):
                    q = [V((-l / 2 - 0.08, s * 0.78, zt - 0.05)), V((l / 2 + 0.08, s * 0.78, zt - 0.05)), V((l / 2 + 0.08, 0, zt + 0.55)), V((-l / 2 - 0.08, 0, zt + 0.55))]
                    face(bm, q if s < 0 else q[::-1], TILE)
                    q = [V((-l / 2 - 0.08, s * 0.78, zt - 0.17)), V((l / 2 + 0.08, s * 0.78, zt - 0.17)), V((l / 2 + 0.08, s * 0.78, zt - 0.05)), V((-l / 2 - 0.08, s * 0.78, zt - 0.05))]
                    face(bm, q if s < 0 else q[::-1], RIB)
                    j = 0
                    while -l / 2 + 0.3 + j * 0.85 < l / 2:
                        x = -l / 2 + 0.3 + j * 0.85
                        A = [V((x - 0.1, s * 0.77, zt - 0.03)), V((x, s * 0.77, zt + 0.07)), V((x + 0.1, s * 0.77, zt - 0.03))]
                        B = [V((x - 0.1, 0, zt + 0.57)), V((x, 0, zt + 0.67)), V((x + 0.1, 0, zt + 0.57))]
                        for e in (0, 1):
                            face(bm, [A[e], A[e + 1], B[e + 1], B[e]], RIB)
                        j += 1
                ridge(bm, [V((-l / 2 - 0.1, 0, zt + 0.65)), V((l / 2 + 0.1, 0, zt + 0.65))], 0.15)
                for e in (-1, 1):
                    face(bm, [V((e * (l / 2 + 0.06), -0.75, zt - 0.1)), V((e * (l / 2 + 0.06), 0.75, zt - 0.1)), V((e * (l / 2 + 0.06), 0, zt + 0.55))][::e], WHITE)
                j = 0
                while -l / 2 + 1.2 + j * 2.3 < l / 2 - 0.4:
                    for k in (0, 2):
                        loophole(bm, k, (-l / 2 + 1.2 + j * 2.3) * (1 if k == 0 else -1), 0.292, footing + 0.85, n % 3)
                    j, n = j + 1, n + 1


def house(bm, L, D, h, two=False, fish=False, footing=0.9, below=1.5):
    """A turret, gate house or store of the castle: white walls under a hip-and-gable tiled roof. Long side along x."""
    loft(bm, [[V((sx * (L / 2 + 0.25 + e), sy * (D / 2 + 0.25 + e), z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for e, z in ((0.3 * (below + footing), -below), (0.1 * (below + footing), -below * 0.45), (0.0, footing))], STONE)
    z = footing
    floor(bm, L, D, z, z + h + 0.4)
    ov = min(1.1, 0.22 * D + 0.35)
    if two:
        skirt(bm, L, D, L * 0.9, D * 0.82, z + h * 0.5, z + h * 0.5 + 0.85, ov, 0.3, brackets=False)
        floor(bm, L * 0.9, D * 0.82, z + h * 0.5, z + h + 0.9)
        L, D, h = L * 0.9, D * 0.82, h + 0.5
    ze, zr = z + h, z + h + max(1.5, min(3.4, D * 0.38))
    skirt(bm, L, D, max(0.4, L - D * 0.55), D * 0.55, ze, ze + (zr - ze) * 0.45, ov, 0.4, brackets=False, pitch=0.8)
    iw, zt = max(0.4, L - D * 0.55), ze + (zr - ze) * 0.45
    for k in (1, 3):
        gable(bm, k, 0.0, D * 0.55, zr - zt - 0.2, zt - 0.1, iw / 2 - 0.15, 0.0, over=0.4)
    if fish:
        for s in (-1, 1):
            shachi(bm, s * (iw / 2 - 0.1), 0, zr + 0.2, -s, 0.5)
    for k, (a, o) in enumerate(((L, D), (D, L), (L, D), (D, L))):
        n = int(a / 3.6)
        row(bm, k, o / 2, z + 1.1, [-a / 2 + a * (i + 0.5) / n for i in range(n)], 0.65, 1.0, 2)


def gate(bm, L, D, h=3.4):
    """A gate: two stone-footed piers, a dark timber door and a plastered room with a tiled roof over them."""
    for s in (-1, 1):
        box(bm, s * L / 2 - 0.5, -D / 2, s * L / 2 + 0.5, D / 2, -1.0, h, WOOD)
    box(bm, -L / 2 + 0.5, -0.1, L / 2 - 0.5, 0.1, -0.5, h, DARK)
    for i in range(1, int(L / 0.5)):
        x = -L / 2 + i * 0.5
        box(bm, x - 0.04, -0.16, x + 0.04, 0.16, -0.4, h, WOOD)
    floor(bm, L + 1.4, D + 0.6, h, h + 2.4)
    skirt(bm, L + 1.4, D + 0.6, max(0.4, L - D * 0.4), D * 0.4, h + 2.1, h + 2.9, 0.9, 0.35, brackets=False)
    iw = max(0.4, L - D * 0.4)
    for k in (1, 3):
        gable(bm, k, 0.0, D * 0.4 + 0.6, 1.1, h + 2.8, iw / 2 - 0.1, 0.0, over=0.35)
    for k in (0, 2):
        row(bm, k, (D + 0.6) / 2, h + 0.7, [-L * 0.28, 0.0, L * 0.28], 0.65, 0.9, 2)


# ---------------------------------------------------------------------------------------------------- the whole castle
def build(mp):
    glow = (1.0, 0.93, 0.82)
    M = [mat("hm_white", (0.96, 0.94, 0.88), 0.85, 0.0, glow, 0.16), mat("hm_tile", (0.085, 0.098, 0.115), 0.55, 0.1, (0.8, 0.86, 1.0), 0.03),
         mat("hm_rib", (0.52, 0.535, 0.545), 0.8, 0.0, glow, 0.02), mat("hm_ridge", (0.30, 0.32, 0.34), 0.7, 0.0, glow, 0.015), mat("hm_window", (0.022, 0.024, 0.028), 0.4, 0.0, (1.0, 0.72, 0.36), 0.12),
         mat("hm_dark", (0.045, 0.050, 0.056), 0.6), mat("hm_stone", (0.25, 0.225, 0.175), 0.92, 0.0, (1.0, 0.78, 0.52), 0.01), mat("hm_cornerstone", (0.42, 0.37, 0.27), 0.92, 0.0, (1.0, 0.78, 0.52), 0.01),
         mat("hm_eaves_white", (0.84, 0.82, 0.77), 0.9, 0.0, glow, 0.08), mat("hm_gold", (0.55, 0.38, 0.10), 0.35, 0.6), mat("hm_timber", (0.075, 0.048, 0.030), 0.85), mat("hm_earth", (0.36, 0.30, 0.20), 0.95)]
    c, s = math.cos(math.radians(-BEAR)), math.sin(math.radians(-BEAR))
    world = lambda x, y: (AT[0] + x * c - y * s, AT[1] + x * s + y * c)
    # the outline of the stone platform under the keeps (local), counter-clockwise
    plat = [(-32.8, -3.4), (-21.6, -3.4), (-13.4, -3.4), (-13.4, -10.3), (13.2, -10.3), (13.2, 10.2), (10.4, 12.6), (10.4, 22.6), (2.4, 23.4), (-22.0, 24.8), (-22.0, 27.0), (-34.6, 27.0), (-34.6, 15.4), (-32.8, 10.4)]
    wpl = [world(*p) for p in plat]
    ring = []
    for a, b in zip(wpl, wpl[1:] + wpl[:1]):
        for i in range(4):
            ring.append((a[0] + (b[0] - a[0]) * i / 4, a[1] + (b[1] - a[1]) * i / 4))
    gs = [pf.gz(x, y) for x, y in ring]
    south = [pf.gz(*world(x, -26.0)) for x in (-30, -20, -10, 0, 10)]
    ground = max(gs)
    foot = min(min(gs), min(south))
    top = max(float(P.get("base_top", 0.0)), foot + BASE_H, ground + 3.0)      # the keep stands on 14.85 m of stone above its lowest side
    pf.log("himeji: ground round the keep %.1f to %.1f m, south foot %.1f, stone top %.1f" % (min(gs), ground, min(south), top))
    MEASURES["stone_base"] = top - foot

    b = bmesh.new()
    stone_base(b, plat, top, foot - 1.0, 0.34)
    done(b, "hm_stonebase", M)

    b = bmesh.new()
    with frame(b, 0, 0, top):
        main_keep(b)
    done(b, "hm_mainkeep", M)
    MEASURES["keep_above_base"] = max(v.co.z for v in bpy_obj("hm_mainkeep").data.vertices) - top

    b = bmesh.new()
    with frame(b, -27.2, 2.4, top - 0.05):
        small_keep(b, 10.4, 9.4, 15.6, gables=(0, 3), bells=(0, 3), karahafu=(3,))          # west
    with frame(b, -27.8, 21.0, top - 0.1):
        small_keep(b, 11.8, 10.4, 17.2, gables=(0, 3), bells=(0, 1, 2, 3), karahafu=(0, 3))  # north-west (inui)
    with frame(b, 6.2, 18.4, top - 0.15):
        small_keep(b, 7.8, 7.0, 13.2, gables=(1,), bells=(1, 2), karahafu=(1,))              # east
    with frame(b, -17.3, 1.2, top - 0.2):
        corridor(b, 10.0, 7.0, 4.1, 7.8, 10.0)                  # main keep to the west keep
    with frame(b, -28.0, 11.4, top - 0.25, math.pi / 2):
        corridor(b, 10.2, 7.2, 4.3, 8.1, 10.4)                  # west to north-west
    with frame(b, -9.9, 20.9, top - 0.3, math.radians(-3)):
        corridor(b, 25.0, 6.4, 4.2, 7.9, 10.0)                  # north-west to east
    with frame(b, 6.2, 12.6, top - 0.35, math.pi / 2):
        corridor(b, 6.6, 6.0, 4.0, 7.4, 9.3)                    # east to the main keep
    done(b, "hm_smallkeeps", M)

    # ---- turrets, gates and stores on the map's own footprints, each on the ground under it
    b, st = bmesh.new(), bmesh.new()
    corner_pts = [world(*p) for p in plat]
    for B in BUILT:
        p = B["p"]
        (cx, cy), L, D, ang = _rect_of(p)
        name = (B.get("name") or "") + " " + (B.get("name_en") or "")
        lx, ly = (cx - AT[0]) * c + (cy - AT[1]) * s, -(cx - AT[0]) * s + (cy - AT[1]) * c
        if B.get("k") == "castle" or (-35 < lx < 14 and -13 < ly < 28):      # the keeps are modelled above
            continue
        if L < 2.0 or B.get("am") == "toilets" and L < 6:
            continue
        g = [pf.gz(x, y) for x, y in p] + [pf.gz(cx, cy)]
        z = sorted(g)[len(g) // 2]
        below = z - min(g) + 1.0
        area = 0.5 * abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1])))
        with frame(b, cx, cy, z, ang):
            if "門" in name or B.get("k") == "roof":
                with frame(b, 0, 0, 0, 0):
                    gate(b, max(3.2, L - 1.4), max(2.6, min(D, 5.5)))
            elif area < 0.55 * L * D and L > 20:
                pass
            else:
                tower = ("櫓" in name and D >= 5.5 and L < 16) or (L < 22 and D > 9)
                house(b, max(2.5, L - 0.8), max(2.5, min(D - 0.6, 12.0)), 5.4 if tower else 3.2, two=tower, fish=tower, below=below)
        if area < 0.55 * L * D and L > 20 and not ("門" in name or B.get("k") == "roof"):
            # a long bent corridor: one roofed run along each long side of its outline, narrow enough to stay inside it
            run = max(4.0, min(7.0, 2 * area / max(1.0, sum(math.dist(p0, p1) for p0, p1 in zip(p, p[1:] + p[:1])))))
            ccw = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1])) > 0
            edges = sorted(zip(p, p[1:] + p[:1]), key=lambda e: -math.dist(*e))
            used = []
            for p0, p1 in edges:
                l = math.dist(p0, p1)
                if l < 7.0:
                    continue
                tx, ty = (p1[0] - p0[0]) / l, (p1[1] - p0[1]) / l
                nx, ny = (-ty, tx) if ccw else (ty, -tx)                           # into the footprint
                mx, my = (p0[0] + p1[0]) / 2 + nx * run / 2, (p0[1] + p1[1]) / 2 + ny * run / 2
                if any(math.hypot(mx - ux, my - uy) < max(run * 1.1, ul * 0.45) for ux, uy, ul in used):
                    continue
                used.append((mx, my, l))
                gg = [pf.gz(p0[0], p0[1]), pf.gz(mx, my), pf.gz(p1[0], p1[1])]
                with frame(b, mx, my, sorted(gg)[1] + 0.03 * len(used), math.atan2(ty, tx)):
                    house(b, l - 0.3, run - 0.5, 3.0 + 0.05 * len(used), below=sorted(gg)[1] - min(gg) + 1.0)
    done(b, "hm_turrets", M)

    # ---- the plaster walls, and the stone terraces that step the ground up to the keep (lines by eye from the map and photos)
    b = bmesh.new()
    for line in P.get("walls", []):
        dobei(b, [tuple(q) for q in line], footing=0.9)
    done(b, "hm_walls", M)
    b = bmesh.new()
    for line in P.get("terraces", []):
        stone_run(b, [tuple(q) for q in line])
    done(b, "hm_terraces", M)
    b = bmesh.new()
    sakura_bridge(b, (-121.5, -398.6), (-91.5, -392.5))
    done(b, "hm_bridge", M)
    plant(mp)
    MEASURES["keep_and_base"] = MEASURES["keep_above_base"] + MEASURES["stone_base"]
    return {"height": top + KEEP_H, "measures": MEASURES}


def stone_run(bm, line):
    """A stone retaining wall along a mapped line: the face looks to the lower ground, as tall as the step in the survey."""
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.5:
            continue
        tx, ty = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = ty, -tx
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if sum(pf.gz(mx + nx * d, my + ny * d) - pf.gz(mx - nx * d, my - ny * d) for d in (3, 7)) > 0:
            nx, ny = -nx, -ny
        m = max(1, int(round(L / 8.0)))
        for i in range(m):
            a = V((x0 + tx * L * i / m, y0 + ty * L * i / m, 0))
            bb = V((x0 + tx * L * (i + 1) / m, y0 + ty * L * (i + 1) / m, 0))
            low = [min(pf.gz(q.x + nx * d, q.y + ny * d) for d in (1, 4, 7)) for q in (a, bb)]
            high = [max(pf.gz(q.x - nx * d, q.y - ny * d) for d in (1, 4)) for q in (a, bb)]
            foot = min(low)
            top = max(foot + 2.0, min(foot + 13.0, (high[0] + high[1]) / 2 + 0.7))
            H = top - foot + 1.0
            n = V((nx, ny, 0))
            prof = [(0.30 * H * (0.35 * t + 0.65 * t ** 2.6), top - H * t) for t in (1, 0.72, 0.45, 0.2, 0.0)]
            loft(bm, [[a + n * e + V((0, 0, z)), bb + n * e + V((0, 0, z)), bb - n * 1.4 + V((0, 0, z)), a - n * 1.4 + V((0, 0, z))] for e, z in prof], STONE, cap=False)
            face(bm, [a + n * 0 + V((0, 0, top)), bb + V((0, 0, top)), bb - n * 1.4 + V((0, 0, top)), a - n * 1.4 + V((0, 0, top))], PAVE)


def sakura_bridge(bm, p0, p1, w=7.0):
    """The wooden Sakuramon bridge to the Otemon gate: a gently arched deck on posts, with railings."""
    L = math.dist(p0, p1)
    z0 = z1 = max(pf.gz(*p0), pf.gz(*p1)) + 0.15
    with frame(bm, p0[0], p0[1], 0.0, math.atan2(p1[1] - p0[1], p1[0] - p0[0])):
        n = 12
        deck = [(L * i / n, z0 + (z1 - z0) * i / n + 1.2 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for (x0, a), (x1, c) in zip(deck, deck[1:]):
            loft(bm, [[V((x0, -w / 2, a + d)), V((x1, -w / 2, c + d)), V((x1, w / 2, c + d)), V((x0, w / 2, a + d))] for d in (-0.4, 0.0)], WOOD)
            for s in (-1, 1):
                for h, r in ((0.55, 0.09), (1.15, 0.14)):
                    prism(bm, (x0, s * (w / 2 - 0.2), a + h), (x1, s * (w / 2 - 0.2), c + h), r, n=4, mat=WOOD, smooth=False)
        for i, (x, a) in enumerate(deck):
            for s in (-1, 1):
                box(bm, x - 0.13, s * (w / 2 - 0.2) - 0.13, x + 0.13, s * (w / 2 - 0.2) + 0.13, a - 0.05, a + 1.3, WOOD)
                box(bm, x - 0.17, s * (w / 2 - 0.2) - 0.17, x + 0.17, s * (w / 2 - 0.2) + 0.17, a + 1.3, a + 1.5, DARK)
                if i % 3 == 0 and 0 < i < n:
                    box(bm, x - 0.22, s * (w / 2 - 0.9) - 0.22, x + 0.22, s * (w / 2 - 0.9) + 0.22, min(z0, z1) - 4.5, a - 0.35, WOOD)


# The engine stands every tree on a bare trunk (city trees). The hill of this castle is a closed wood: crowns down to the
# ground, touching. A tree planted below the ground by SINK x its size hides its trunk (kinds: 0 broad, 1 round, 6 pine).
SINK = {0: 4.0, 1: 2.5, 2: 4.0}
TOP = {0: 9.8, 1: 7.9, 6: 13.4}                         # crown top above the foot at size 1


def _seg(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1.0)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


class _Lines:
    """Wall lines in 20 m cells, for the gap from a tree to the nearest one."""
    def __init__(self, lines):
        self.c = {}
        for line in lines:
            for a, b in zip(line, line[1:]):
                for i in range(int((min(a[0], b[0]) - 12) // 20), int((max(a[0], b[0]) + 12) // 20) + 1):
                    for j in range(int((min(a[1], b[1]) - 12) // 20), int((max(a[1], b[1]) + 12) // 20) + 1):
                        self.c.setdefault((i, j), []).append((a, b))

    def gap(self, x, y):
        return min((_seg(x, y, a, b) for a, b in self.c.get((int(x // 20), int(y // 20)), ())), default=99.0)


def plant(mp):
    """A closed broadleaf wood on the slopes, a few dark pines in it, cherries round the lawn. No crown on a wall, roof or
    water, and none tall enough to hide the white walls and turrets behind it when seen from the south."""
    walls, stones = _Lines(P.get("walls", [])), _Lines(P.get("terraces", []))
    sight = [(b["c"][0], b["c"][1]) for b in BUILT]      # what must stay visible: turrets, gates, wall runs
    for line in P.get("walls", []):
        for a, b in zip(line, line[1:]):
            n = int(math.hypot(b[0] - a[0], b[1] - a[1]) / 6) + 1
            sight += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    sight = [(x, y, pf.gz(x, y)) for x, y in sight]

    def blocked(x, y, r):
        if mp.in_water(x, y) or mp.in_building(x, y):
            return True
        return any(mp.in_water(x + dx, y + dy) or mp.in_building(x + dx, y + dy) for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r)))

    def put(x, y, kind, sc, sink):
        gap = min(walls.gap(x, y) - 0.8, stones.gap(x, y) + 1.4)
        sc = min(sc, gap / (3.0 if kind != 6 else 4.2))                       # crown radius at size 1
        base = pf.gz(x, y)
        top = min((z + 2.0 - 0.1 * (ty - y) for tx, ty, z in sight if abs(tx - x) < 10 and 0 < ty - y < 45), default=1e9)
        if y > -170:                                                           # only the castle's own ground
            sc = min(sc, (top - base) / (TOP[kind] - sink))
        if sc < 0.4 or blocked(x, y, 2.2 * sc):
            return
        trees.append((x, y, -sink * sc, sc, kind, rnd.uniform(0, 6.28)))

    trees = []
    for line, step, kind, jit, sc in P.get("groves", []):
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            for i in range(int(L / step) + 1):
                x = x0 + (x1 - x0) * i * step / max(L, 1) + rnd.uniform(-jit, jit)
                y = y0 + (y1 - y0) * i * step / max(L, 1) + rnd.uniform(-jit, jit)
                put(x, y, kind, sc * rnd.uniform(0.85, 1.2), 5.0 if kind == 6 else 2.4)
    step = 5.0
    for gx in range(int(-285 / step), int(175 / step)):
        for gy in range(int(-215 / step), int(75 / step)):
            x, y = gx * step + rnd.uniform(-1.8, 1.8), gy * step + rnd.uniform(-1.8, 1.8)
            if not _inside(PLOT, x, y):
                continue
            slope = math.hypot(pf.gz(x + 5, y) - pf.gz(x - 5, y), pf.gz(x, y + 5) - pf.gz(x, y - 5)) / 10
            if -112 < x < 30 and y < -175:               # the Sannomaru lawn stays open
                continue
            if -52 < x < 62 and -50 < y < 46 and slope < 0.2:          # the courts by the keeps
                continue
            k = rnd.random()
            kind = 6 if k < 0.12 else 0 if k < 0.42 else 1
            put(x, y, kind, rnd.uniform(0.75, 1.25) * (0.7 if kind == 6 else 1.0), {0: 4.0, 1: 2.5, 6: 8.0}[kind])

    # the engine's own trees (mapped, park and street): none of them on the castle plot, and shorter stems elsewhere
    city = sys.modules[type(mp).__module__]
    finish = city.finish

    def finish_here(mp_, B, mapped, rng):
        kept = [(t[0], t[1], t[2] - 0.9 * SINK.get(t[4], 0.0) * t[3], *t[3:]) for t in mapped if not _inside(PLOT, t[0], t[1])]
        return finish(mp_, B, kept, rng)

    city.finish = finish_here
    mp.extra_trees = list(getattr(mp, "extra_trees", None) or []) + trees


def done(bm, name, M):
    """The keeps are built in their own frame; turn them onto the map. Everything else is already in map coordinates."""
    if name in ("hm_stonebase", "hm_mainkeep", "hm_smallkeeps"):
        bmesh.ops.transform(bm, matrix=Matrix.Translation((AT[0], AT[1], 0)) @ Matrix.Rotation(-math.radians(BEAR), 4, "Z"), verts=bm.verts)
    if len(bm.faces):
        pf.mesh_obj(name, bm, M)
    else:
        bm.free()


def bpy_obj(name):
    import bpy
    return bpy.data.objects[name]
