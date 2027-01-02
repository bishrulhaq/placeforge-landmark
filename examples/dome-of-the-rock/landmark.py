"""Dome of the Rock, Jerusalem: the shrine itself (names start with dr_). The platform, the stairs and everything round it are
in neighbours.py. Heights are metres above the platform. The tile is a mosaic of small flat pieces in the colours of refs/cc_14,
the band of writing is a plain repeating pattern (no script)."""
import bmesh, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
import pf_city as city
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *
from site_dr import *

flatten()


def tidy_ways(mp):
    """Cut mapped ways near the eye-level views, so nobody walks into the lens; drop them on the Western Wall Plaza (neighbours.py
    paves it) and the one mapped bridge way over water that the page has no deck for."""
    cams = [tuple(v["from"][:2]) for k, v in pf.cfg("views", {}).items() if k in ("hero", "close", "street")]
    near_plaza = lambda x, y: inside(PLAZA, x, y) or edge_dist(PLAZA, x, y) < 8
    out = []
    for r in mp.roads:
        if r.get("bridge") and any(math.hypot(q[0] - 531, q[1] - 245) < 60 for q in r["p"]):
            continue
        part = []
        for x, y, *_ in city.dense(r["p"], 4.0):
            if near_plaza(x, y) or any(math.hypot(x - a, y - b) < 13 for a, b in cams):
                if len(part) > 1:
                    out.append(dict(r, p=part, id=len(out)))
                part = []
            else:
                part.append((x, y))
        if len(part) > 1:
            out.append(dict(r, p=part, id=len(out)))
    mp.roads = out
    mp.groad = city.Grid(30.0)                                  # the map's road index and drivable streets, made again from what is left
    for r in out:
        for (x0, y0), (x1, y1) in zip(r["p"], r["p"][1:]):
            L, a = math.hypot(x1 - x0, y1 - y0), math.atan2(y1 - y0, x1 - x0)
            for k in range(int(L / 5) + 1):
                f = min(k * 5 / max(L, 1e-6), 1.0)
                mp.groad.add(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, r["w"] / 2, a, r["foot"], r["id"]))
    mp.drive = [r for r in city.chain([r for r in out if not r["foot"] and r["k"] not in ("service", "track")]) if city.length(r["p"]) > 60]
    mp.areas = [a for a in mp.areas if not near_plaza(*city.centroid(a["p"]))]


def _old_city():
    """Take the walled city's mapped buildings away from the generic block maker: neighbours.py builds them in stone."""
    if getattr(city.Map, "pf_old", False):
        return
    city.Map.pf_old = True
    init = city.Map.__init__

    def patched(self, path):
        init(self, path)
        walled = lambda x, y: -860 < x < 215 and -470 < y < 640 and math.hypot(x, y) < 705
        tidy_ways(self)
        self.old, rest = [], []
        for b in self.buildings:
            x, y = city.centroid(b["p"])
            (self.old if walled(x, y) and len(b["p"]) >= 3 else rest).append(b)
        self.buildings = rest
        for b in self.old:                        # the planted plots are mapped as "religious" outlines: they are gardens, not houses
            if b.get("k") == "religious" and not b.get("h"):
                self.bmask.poly(b["p"], 0)
        rr = random.Random(3)                     # olives and cypresses in the planted plots below the platform
        for a in self.areas:
            p = a["p"]
            if a["k"] != "forest" or len(p) < 3 or not inside(ESPL, *city.centroid(p)):
                continue
            xs, ys = [q[0] for q in p], [q[1] for q in p]
            for _ in range(int(abs(city.area(p)) / 45)):
                x, y = rr.uniform(min(xs), max(xs)), rr.uniform(min(ys), max(ys))
                if city.inside(p, x, y) and edge_dist(PLATFORM, x, y) > 9 and not inside(PLATFORM, x, y) and not (-8 < x < 22 and -175 < y < -62) and not (x > 60 and -45 < y < 45):
                    self.trees.append((x, y))
    city.Map.__init__ = patched


_old_city()
KEEP_OUT = [(-8.0, -2.5, 62.0), (-6.0, 55.0, 52.0), (20.0, -30.0, 46.0), (-35.0, -35.0, 34.0), (40.0, 65.0, 44.0), (-55.0, 55.0, 30.0)]
MEASURES = {}
rnd = random.Random(11)
# colours, screen hex from refs/cc_14 and cc_04, turned to linear light
PAL = {"cobalt": "#233764", "turq": "#33788a", "navy": "#1b2849", "white": "#b0b3ac", "yellow": "#927a46", "green": "#2f6656",
       "tx_wall": "#4d6079", "tx_drum": "#59657a", "tx_win": "#5c6870", "tx_blind": "#4a5f80", "tx_script": "#3a4868", "tx_panel": "#55687c", "dark": "#1c2530",
       "lblue": "#5a7290", "lattice": "#a9a797", "marble": "#dfd9cb", "marble2": "#cbc4b4", "marble3": "#b5ada0", "ochre": "#b98d5e", "vein": "#8f8a82", "lead": "#7d858a",
       "lead2": "#6a7277", "wood": "#4a2f22", "stone": "#d2c6a8", "column": "#c9bda8", "colred": "#a88478", "colgreen": "#7f8a78"}
GOLDS = {"gold": (0.95, 0.47, 0.022), "gold2": (0.84, 0.38, 0.012), "gold3": (1.0, 0.56, 0.045), "goldd": (0.45, 0.19, 0.006)}


def lin(h):
    return tuple(round((int(h[i:i + 2], 16) / 255) ** 2.2, 4) for i in (1, 3, 5))


class Bag:
    """One mesh being built, with materials by name."""

    def __init__(self):
        self.bm, self.names = bmesh.new(), []

    def m(self, name):
        if name not in self.names:
            self.names.append(name)
        return self.names.index(name)

    def face(self, pts, name, smooth=False):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.material_index, f.smooth = self.m(name), smooth
        return f

    def done(self, obj, mats):
        return pf.mesh_obj(obj, self.bm, [mats(n) for n in self.names])


_MATS = {}


def material(n):
    if n not in _MATS:
        if n in GOLDS:
            m = mat("dr_" + n, GOLDS[n], 0.34, 0.62, (1.0, 0.50, 0.08), 0.22 if n != "goldd" else 0.07)
        else:
            c = lin(PAL[n])
            glow = (1.0, 0.86, 0.62) if n.startswith("tx_") or n in ("marble", "marble2", "white", "turq", "cobalt", "yellow", "green", "stone") else None
            m = mat("dr_" + n, c, 0.5 if n.startswith("tx_") or n in ("cobalt", "turq", "navy", "white", "yellow", "green", "lblue") else 0.75, 0.0,
                    tuple(0.3 + 0.7 * v for v in c) if glow else None, 0.14)
        _MATS[n] = m
    return _MATS[n]


def mosaic(bag, u0, u1, h0, h1, du, dh, paint, pt, maxrun=10000):
    """Flat pieces: paint(u, h) names the colour of each small cell (None: a hole); equal cells are joined into rectangles."""
    nu, nh = max(1, int(round((u1 - u0) / du))), max(1, int(round((h1 - h0) / dh)))
    du, dh = (u1 - u0) / nu, (h1 - h0) / nh
    g = [[paint(u0 + (i + 0.5) * du, h0 + (j + 0.5) * dh) for i in range(nu)] for j in range(nh)]
    used = [[False] * nu for _ in range(nh)]
    for j in range(nh):
        i = 0
        while i < nu:
            c = g[j][i]
            if c is None or used[j][i]:
                i += 1
                continue
            e = i + 1
            while e < nu and e - i < maxrun and g[j][e] == c and not used[j][e]:
                e += 1
            t = j + 1
            while t < nh and all(g[t][k] == c and not used[t][k] for k in range(i, e)):
                t += 1
            for jj in range(j, t):
                used[jj][i:e] = [True] * (e - i)
            a, b, lo, hi = u0 + i * du, u0 + e * du, h0 + j * dh, h0 + t * dh
            bag.face([pt(a, lo), pt(b, lo), pt(b, hi), pt(a, hi)], c)
            i = e


# ---- the tile patterns (u, h in metres): the same motifs as the close-up photos
def diamonds(u, h, size=0.72):
    a, b = (u / size) % 1.0 - 0.5, (h / size) % 1.0 - 0.5
    d = abs(a) + abs(b)
    if d < 0.14:
        return "navy"
    if d < 0.5:
        return "yellow" if min(abs(a), abs(b)) > 0.05 else "navy"
    e = abs(abs(a) - 0.5) + abs(abs(b) - 0.5)
    return "cobalt" if e < 0.16 else "white" if e < 0.34 else "lblue"


def stars(u, h, size=0.42):
    a, b = (u / size) % 1.0 - 0.5, (h / size) % 1.0 - 0.5
    if max(abs(a), abs(b)) < 0.2 or abs(a) + abs(b) < 0.3:
        return "navy"
    return "green" if (abs(a) + abs(b) < 0.62) else "turq"


def bluework(u, h, size=0.46):
    a, b = abs((u / size) % 1.0 - 0.5), abs((h / size) % 1.0 - 0.5)
    if abs(a - b) < 0.07 or a + b < 0.17:
        return "cobalt"
    if a + b < 0.34:
        return "white"
    return "lblue" if a + b < 0.6 else "white" if a + b < 0.7 else "navy"


def bricks(u, h, step=0.2):
    return "turq" if int(math.floor(u / step) + math.floor(h / 0.5)) % 2 else "cobalt"


def writing(u, h, h0, h1):
    """The band where the real building carries writing: here a plain chain of rings and dots in white on blue."""
    y = (h - h0) / (h1 - h0)
    if y < 0.1 or y > 0.9:
        return "turq"
    x = (u / 0.62) % 1.0 - 0.5
    r = math.hypot(x * 0.62, (y - 0.5) * (h1 - h0))
    if 0.17 < r < 0.25 or r < 0.06:
        return "white"
    if abs(y - 0.5) < 0.07 and abs(x) > 0.38:
        return "white"
    if abs(abs(x) - 0.5) < 0.07 and 0.2 < y < 0.8:
        return "white"
    return "navy"


def frame_of(b):
    """Of a wall facing compass bearing b: outward normal and the direction to the right as one looks at it."""
    n = V((math.sin(math.radians(b)), math.cos(math.radians(b)), 0))
    return n, V((-n.y, n.x, 0))


def arch_pts(cx, w, sill, spring, n=8, point=0.62):
    """A pointed arch outline, from bottom left, over the top, to bottom right."""
    a = w / 2
    R = a * (1 + point)
    off = R - a
    top = math.sqrt(R * R - off * off)
    left = [(cx + off - R * math.cos(math.asin(min(1, top / R)) * i / n), spring + R * math.sin(math.asin(min(1, top / R)) * i / n)) for i in range(n + 1)]
    right = [(2 * cx - x, h) for x, h in left[::-1]]
    return [(cx - a, sill)] + left + right[1:] + [(cx + a, sill)]


def in_arch(u, h, cx, w, sill, spring, point=0.62):
    a = w / 2
    if abs(u - cx) > a or h < sill:
        return False
    if h <= spring:
        return True
    R = a * (1 + point)
    off = R - a
    return math.hypot(abs(u - cx) + off, h - spring) <= R


def strip(bag, pt, pts, wd, d, colours, step=1):
    """A raised band along a line of (u, h) points, its pieces coloured in turn."""
    P2 = [V((u, h, 0)) for u, h in pts]
    seg = []
    for a, b in zip(P2, P2[1:]):
        k = max(1, int((b - a).length / 0.22))
        seg += [a.lerp(b, i / k) for i in range(k)]
    seg.append(P2[-1])
    side = []
    for i, p in enumerate(seg):
        t = (seg[min(i + 1, len(seg) - 1)] - seg[max(i - 1, 0)]).normalized()
        side.append(V((-t.y, t.x, 0)) * wd / 2)
    for i in range(len(seg) - 1):
        a, b, sa, sb = seg[i], seg[i + 1], side[i], side[i + 1]
        q = [(a - sa), (b - sb), (b + sb), (a + sa)]
        bag.face([pt(p.x, p.y, d) for p in q], colours[i % len(colours)])
        bag.face([pt((a - sa).x, (a - sa).y, d - 0.068), pt((b - sb).x, (b - sb).y, d - 0.068), pt((b - sb).x, (b - sb).y, d), pt((a - sa).x, (a - sa).y, d)], colours[i % len(colours)])
        bag.face([pt((a + sa).x, (a + sa).y, d), pt((b + sb).x, (b + sb).y, d), pt((b + sb).x, (b + sb).y, d - 0.068), pt((a + sa).x, (a + sa).y, d - 0.068)], colours[i % len(colours)])


def mitre(u, d):
    """A piece that runs the whole width of a face ends on the corner's mitre, whatever its depth."""
    if abs(u) < SIDE / 2 - 0.01:
        return u
    return math.copysign((APO + d) * math.tan(math.radians(22.5)), u)


def slab(bag, pt, u0, u1, h0, h1, d0, d1, name):
    """A block standing out from a wall, from depth d0 to d1."""
    F = [pt(mitre(u0, d1), h0, d1), pt(mitre(u1, d1), h0, d1), pt(mitre(u1, d1), h1, d1), pt(mitre(u0, d1), h1, d1)]
    B = [pt(mitre(u0, d0), h0, d0), pt(mitre(u1, d0), h0, d0), pt(mitre(u1, d0), h1, d0), pt(mitre(u0, d0), h1, d0)]
    bag.face(F, name)
    for i in range(4):
        j = (i + 1) % 4
        bag.face([B[i], B[j], F[j], F[i]], name)


BAY = 2.87
AW, SILL, SPR = 1.72, 5.15, 7.15


def face(bag, k):
    b = NORTH + 45 * k
    n, t = frame_of(b)
    o = V((C[0], C[1], PLAT))

    def P(u, h, d=0.0):
        return o + n * (APO + d) + t * u + V((0, 0, h))
    half = SIDE / 2
    cardinal = k % 2 == 0
    centres = [(i - 3) * BAY for i in range(7)]

    def nearest(u):
        i = max(0, min(6, int(round(u / BAY)) + 3))
        return i, u - centres[i]

    # the glazed wall: flat pieces with the seven arches left open; the tile itself is a drawing laid on them (tiles.py)
    def flat(pts, name="tx_wall"):
        bag.face([P(u, h) for u, h in pts], name)
    for i, cx in enumerate(centres):
        u0, u1 = -half if i == 0 else cx - BAY / 2, half if i == 6 else cx + BAY / 2
        line = arch_pts(cx, AW + 0.34, SILL - 0.12, SPR, 10)
        (bl, sill), br = line[0], line[-1][0]
        flat([(u0, 4.75), (u1, 4.75), (u1, sill), (br, sill), (bl, sill), (u0, sill)])
        flat([(u0, sill), (bl, sill), (bl, SPR), (bl, 12.05), (u0, 12.05)])
        flat([(br, sill), (u1, sill), (u1, 12.05), (br, 12.05), (br, SPR)])
        arc = line[1:-1]
        for (a, ha), (b_, hb) in zip(arc, arc[1:]):
            if b_ - a > 1e-6:
                flat([(a, ha), (b_, hb), (b_, 12.05), (a, 12.05)])

    # ---- the seven arches of each face: five windows with their stone lattice and two blind panels at the ends
    for i, cx in enumerate(centres):
        blind = i in (0, 6)
        d = -0.32
        bag.face([P(u, h, d) for u, h in arch_pts(cx, AW + 0.4, SILL - 0.15, SPR, 10)], "tx_blind" if blind else "tx_win")
        line = arch_pts(cx, AW + 0.34, SILL - 0.12, SPR, 10)
        for (u0, h0), (u1, h1) in zip(line, line[1:]):          # the depth of the opening
            bag.face([P(u0, h0, d), P(u1, h1, d), P(u1, h1, 0), P(u0, h0, 0)], "cobalt")
        bag.face([P(line[-1][0], line[-1][1], d), P(line[0][0], line[0][1], d), P(line[0][0], line[0][1], 0), P(line[-1][0], line[-1][1], 0)], "turq")
        strip(bag, P, arch_pts(cx, AW + 0.36, SILL - 0.08, SPR, 10) + [(cx - (AW + 0.36) / 2, SILL - 0.08)], 0.2, 0.07, ["turq", "turq", "cobalt"])
        strip(bag, P, arch_pts(cx, AW - 0.12, SILL + 0.14, SPR, 10) + [(cx - (AW - 0.12) / 2, SILL + 0.14)], 0.13, d + 0.07, ["turq", "cobalt"])

    # ---- the marble below: tall slabs in pale stone, pilaster strips, inlaid figures
    window = not cardinal

    def marble(u, h):
        i, x = nearest(u)
        if h < 0.55:
            return "marble" if int(u / 1.6 + 40) % 2 else "marble2"
        if h > 4.5:
            return "marble" if h < 4.68 else "marble3"
        ax = abs(x)
        if ax > 1.08:
            return "marble2" if ax < 1.38 else "marble3"
        if ax > 1.0 or h < 0.72 or h > 4.32:
            return "marble3"
        if window and i == 3 and ax < 0.75 and 1.2 < h < 3.5:
            return "dark" if (u % 0.25 > 0.07 and h % 0.25 > 0.07) else "vein"
        s = (i * 7 + k * 3) % 4
        yy = h - 2.5
        if 1.5 > abs(yy) and ax < 0.82:
            if abs(ax - 0.78) < 0.05 or abs(abs(yy) - 1.44) < 0.05:
                return "vein" if s % 2 else "ochre"
            if s == 0:
                r = math.hypot(x, yy)
                if 0.52 < r < 0.62 or abs(math.hypot(x, abs(yy) - 1.0) - 0.3) < 0.05:
                    return "ochre"
            elif s == 1 and abs(ax / 0.7 + abs(yy) / 1.3 - 1.0) < 0.07:
                return "vein"
            elif s == 2 and (abs((ax + abs(yy)) % 0.62 - 0.31) < 0.04) and ax < 0.7:
                return "ochre"
        v = math.sin(u * 3.1 + h * 1.7 + 2.2 * math.sin(h * 2.3 + u)) + 0.5 * math.sin(u * 9.0 - h * 5.0)
        return "marble2" if v > 0.95 else "marble"
    mosaic(bag, -half, half, 0.0, 4.75, 0.09, 0.09, marble, P)
    for i in range(8):
        u = max(-half + 0.14, min(half - 0.14, (i - 3.5) * BAY))
        slab(bag, P, u - 0.17, u + 0.17, 0.55, 4.5, 0.0, 0.1, "marble")
    slab(bag, P, -half, half, 0.0, 0.5, 0.0, 0.22, "marble2")
    slab(bag, P, -half, half, 4.56, 4.74, 0.0, 0.14, "marble3")
    # ---- ledges, the small spouts under the upper band, and the coping of the parapet
    slab(bag, P, -half, half, 9.55, 9.7, 0.0, 0.14, "turq")
    for i in range(7):
        u = (i - 3) * BAY + BAY / 2 - 0.4
        slab(bag, P, u - 0.08, u + 0.08, 9.72, 9.86, 0.0, 0.5, "lead2")
    for u0, u1, h0, h1, d, m in ((-half - 0.07, half + 0.07, 12.05, 12.14, 0.14, "marble2"),):
        slab(bag, P, u0, u1, h0, h1, -0.6, d, m)
    bag.face([P(mitre(-half, -0.6), 10.9, -0.6), P(mitre(-half, -0.6), 12.05, -0.6), P(mitre(half, -0.6), 12.05, -0.6), P(mitre(half, -0.6), 10.9, -0.6)][::-1], "lead2")

    if cardinal:
        porch(bag, k, P, n, t)


def column(bag, p, height, r=0.22, shaft="column"):
    """Base, shaft and a flared capital."""
    i = bag.m
    prism(bag.bm, p, p + V((0, 0, 0.35)), r * 1.5, r * 1.5, 8, i("marble2"), False, True)
    prism(bag.bm, p + V((0, 0, 0.35)), p + V((0, 0, height - 0.55)), r, r * 0.86, 12, i(shaft), True)
    prism(bag.bm, p + V((0, 0, height - 0.55)), p + V((0, 0, height - 0.15)), r * 0.9, r * 1.55, 8, i("stone"), False)
    prism(bag.bm, p + V((0, 0, height - 0.15)), p + V((0, 0, height)), r * 1.75, r * 1.75, 4, i("stone"), False, True, math.pi / 4)


def porch(bag, k, P, n, t):
    """The doorway in the middle of each cardinal face: a wooden door, a vaulted hood on columns, and flat canopies at the sides."""
    south = k == 4
    slab(bag, P, -1.25, 1.25, 0.0, 4.35, 0.02, 0.2, "wood")
    for u in (-1.25, -0.04, 1.17):
        slab(bag, P, u, u + 0.08, 0.0, 4.35, 0.201, 0.26, "dark")
    for h in (1.4, 2.9):
        for u0, u1 in ((-1.17, -0.04), (0.04, 1.17)):
            slab(bag, P, u0, u1, h, h + 0.08, 0.201, 0.25, "dark")
    # the tympanum over the door
    bag.face([P(u, h, 0.201) for u, h in arch_pts(0, 3.0, 4.48, 4.9, 10, 0.25)], "tx_script")
    slab(bag, P, -1.45, 1.45, 4.48, 5.6, 0.072, 0.2, "navy")
    slab(bag, P, -0.7, 0.7, 5.6, 6.6, 0.072, 0.2, "navy")
    slab(bag, P, -1.55, 1.55, 4.28, 4.48, 0.0, 0.34, "marble2")
    # the hood: a half round vault standing out on columns
    R, spr, deep, N = 2.15, 4.9, 2.4, 16
    ring = [(R * math.cos(math.pi * i / N), spr + R * math.sin(math.pi * i / N)) for i in range(N + 1)]
    for (u0, h0), (u1, h1) in zip(ring, ring[1:]):
        bag.face([P(u0, h0, 0.075), P(u1, h1, 0.075), P(u1, h1, deep), P(u0, h0, deep)][::-1], "ochre")        # underside
        a0, a1 = (u0 * 1.14, spr + (h0 - spr) * 1.14), (u1 * 1.14, spr + (h1 - spr) * 1.14)
        bag.face([P(a0[0], a0[1], 0.075), P(a1[0], a1[1], 0.075), P(a1[0], a1[1], deep), P(a0[0], a0[1], deep)], "lead" if int((u0 + 9) * 3) % 2 else "lead2", True)
        bag.face([P(u0, h0, deep), P(a0[0], a0[1], deep), P(a1[0], a1[1], deep), P(u1, h1, deep)], "turq")
    strip(bag, P, [(u * 1.07, spr + (h - spr) * 1.07) for u, h in ring], 0.28, deep + 0.05, ["turq", "cobalt", "white"])
    for u in (-2.35, 2.35):
        slab(bag, P, u - 0.36, u + 0.36, 4.5, spr + 0.05, 0.0, deep + 0.05, "stone")
        column(bag, P(u, 0, deep - 0.25), 4.5, 0.25, "colred" if u < 0 else "colgreen")
        column(bag, P(u, 0, 0.5), 4.5, 0.22)
    # flat roofs on columns either side: four on the south face each side, one pair elsewhere
    cols = [3.9, 6.25, 8.2] if south else [3.9]
    reach = cols[-1] + 0.45
    for s in (-1, 1):
        u0, u1 = sorted((s * 2.7, s * reach))
        slab(bag, P, u0, u1, 4.52, 4.86, 0.0, 2.35, "wood")
        slab(bag, P, u0 - 0.06, u1 + 0.06, 4.86, 4.98, 0.0, 2.45, "lead2")
        for j, u in enumerate(cols):
            column(bag, P(s * u, 0, 2.05), 4.52, 0.22, ("column", "colgreen", "colred")[j % 3])


def drum_and_dome(bag, dome_bag):
    o = V((C[0], C[1], PLAT))
    R = 11.25

    def P(a, h, r=R):
        x = math.radians(a)
        return o + V((r * math.sin(x), r * math.cos(x), h))
    # the sloping lead roof from the parapet up to the drum
    for k in range(8):
        a0, a1 = NORTH + 45 * k - 22.5, NORTH + 45 * k + 22.5
        outer = (APO - 0.55) / math.cos(math.radians(22.5))
        steps = 12
        for i in range(steps):
            f0, f1 = i / steps, (i + 1) / steps
            chord = lambda f: P(a0, 10.9, outer).lerp(P(a1, 10.9, outer), f)
            bag.face([chord(f0), chord(f1), P(a0 + 45 * f1, 12.7), P(a0 + 45 * f0, 12.7)], "lead" if i % 2 else "lead2")
    # the drum: sixteen windows and sixteen tile panels by turns, a band round the top
    for i in range(128):                                      # its tile is a drawing laid on it (tiles.py)
        a0, a1 = 360 * i / 128, 360 * (i + 1) / 128
        bag.face([P(a0, 12.5), P(a1, 12.5), P(a1, 19.6), P(a0, 19.6)], "tx_drum", True)
    for k in range(4):                                      # the four broad piers of the drum
        a = NORTH + 45 + 90 * k
        for da0, da1 in ((-5.5, -1.8), (-1.8, 1.8), (1.8, 5.5)):
            bag.face([P(a + da0, 12.4, R + 0.28), P(a + da1, 12.4, R + 0.28), P(a + da1, 19.6, R + 0.28), P(a + da0, 19.6, R + 0.28)], "tx_drum")
        for da in (-5.5, 5.5):
            q = [P(a + da, 12.4, R - 0.05), P(a + da, 12.4, R + 0.28), P(a + da, 19.6, R + 0.28), P(a + da, 19.6, R - 0.05)]
            bag.face(q if da < 0 else q[::-1], "white")
    # the gilded eaves
    lathe(dome_bag.bm, [(R - 0.1, 19.35 + PLAT), (12.15, 19.55 + PLAT), (12.25, 19.9 + PLAT), (12.0, 20.05 + PLAT), (11.62, 20.4 + PLAT)], C[0], C[1], 96, dome_bag.m("goldd"), False)
    for i in range(64):
        a = 360 * i / 64
        bag.face([P(a - 0.7, 19.05, R + 0.06), P(a + 0.7, 19.05, R + 0.06), P(a + 0.7, 19.5, 12.0), P(a - 0.7, 19.5, 12.0)], "wood")
    # the dome: rows of gilded plates, each row a little different, with raised seams between the columns of plates
    prof = [(0.0, 11.6), (0.07, 11.74), (0.14, 11.75), (0.24, 11.55), (0.34, 11.15), (0.45, 10.45), (0.56, 9.45), (0.66, 8.25), (0.75, 6.9), (0.83, 5.35),
            (0.90, 3.7), (0.955, 2.15), (0.99, 0.9), (1.0, 0.35)]
    base, top = 20.4, 35.3
    rows = 24
    zr = [(base + (top - base) * j / rows, lerp(prof, j / rows)) for j in range(rows + 1)]
    zr[-1] = (top, 0.35)
    N = 72
    for (z0, r0), (z1, r1) in zip(zr, zr[1:]):
        for i in range(N):
            a0, a1 = 360 * i / N, 360 * (i + 1) / N
            g = rnd.choices(("gold", "gold2", "gold3"), (6, 2, 2))[0]
            dome_bag.face([P(a0, z0, r0), P(a1, z0, r0), P(a1, z1, r1), P(a0, z1, r1)], g, True)
            dome_bag.face([P(a0, z0, r0 + 0.012), P(a1, z0, r0 + 0.012), P(a1, z0 + 0.06, r0 + 0.012 + (r1 - r0) * 0.06 / (z1 - z0)), P(a0, z0 + 0.06, r0 + 0.012 + (r1 - r0) * 0.06 / (z1 - z0))], "goldd")
    for i in range(N):
        a = 360 * i / N
        for (z0, r0), (z1, r1) in zip(zr[:-1], zr[1:]):
            w0, w1 = math.degrees(0.04 / max(r0, 0.6)), math.degrees(0.04 / max(r1, 0.6))
            dome_bag.face([P(a - w0, z0, r0 + 0.035), P(a + w0, z0, r0 + 0.035), P(a + w1, z1, r1 + 0.035), P(a - w1, z1, r1 + 0.035)], "gold3" if i % 2 else "goldd")
    # the finial: gilded bulbs on a stem and an open crescent ring
    lathe(dome_bag.bm, [(0.42, PLAT + 35.3), (0.42, PLAT + 35.6), (0.78, PLAT + 36.05), (0.7, PLAT + 36.35), (0.16, PLAT + 36.8), (0.14, PLAT + 37.0), (0.46, PLAT + 37.3),
                        (0.14, PLAT + 37.65), (0.12, PLAT + 37.8), (0.26, PLAT + 38.0), (0.09, PLAT + 38.3), (0.09, PLAT + 38.5)], C[0], C[1], 16, dome_bag.m("gold"), True)
    face_n, face_t = frame_of(NORTH + 180)
    c = o + V((0, 0, 38.95))
    M = 22
    pts = []
    for i in range(M + 1):
        x = math.radians(115 + 310 * i / M)                   # open at the top
        pts.append((c + face_t * (0.47 * math.cos(x)) + V((0, 0, 0.47 * math.sin(x))), 0.04 + 0.08 * math.sin(math.pi * i / M)))
    rings = []                                                # one tube, its rings shared, so no piece crosses the next
    for i, (p, r) in enumerate(pts):
        d = (pts[min(i + 1, M)][0] - pts[max(i - 1, 0)][0]).normalized()
        s1 = face_n
        s2 = d.cross(s1).normalized()
        rings.append([dome_bag.bm.verts.new(p + (s1 * math.cos(math.tau * j / 8) + s2 * math.sin(math.tau * j / 8)) * r) for j in range(8)])
    for a, b_ in zip(rings, rings[1:]):
        for j in range(8):
            f = dome_bag.bm.faces.new((a[j], a[(j + 1) % 8], b_[(j + 1) % 8], b_[j]))
            f.material_index, f.smooth = dome_bag.m("gold"), True
    for end in (rings[0][::-1], rings[-1]):
        dome_bag.bm.faces.new(end).material_index = dome_bag.m("gold")


def build(mp):
    bag = Bag()
    for k in range(8):
        face(bag, k)
    for k in range(8):                                        # slim corner shafts where two faces meet
        a = math.radians(NORTH + 45 * k + 22.5)
        r = APO / math.cos(math.radians(22.5))
        p = V((C[0] + r * math.sin(a), C[1] + r * math.cos(a), PLAT))
        prism(bag.bm, p, p + V((0, 0, 4.75)), 0.24, None, 8, bag.m("marble2"), False, True)
    body = bag.done("dr_octagon", material)
    d, g = Bag(), Bag()
    drum_and_dome(d, g)
    parts = [body, d.done("dr_drum", material), g.done("dr_dome", material)]
    for o in parts:
        pf.log("part %s: %d triangles" % (o.name, sum(len(p.vertices) - 2 for p in o.data.polygons)))
    # what was built, for the facts table
    n, t = frame_of(NORTH)
    vs = [v.co for v in body.data.vertices if abs(v.co.z - (PLAT + 12.08)) < 0.08]
    MEASURES["side"] = 2 * APO * math.tan(math.radians(22.5))
    MEASURES["wall_top"] = max(v.z for v in (x.co for x in body.data.vertices)) - PLAT
    MEASURES["dome_top"] = 35.3
    MEASURES["windows_per_face"] = 5
    return {"height": 39.4 + PLAT, "measures": MEASURES}
