"""St Basil's Cathedral, Moscow, with the Spasskaya Tower, the Kremlin wall's merlons, GUM's roofs and Red Square.

Church frame: local +x is the church's east (bearing 63), local +y its north (bearing 333), origin under the tall tent roof.
Plan and dome heights follow the OpenStreetMap 3D parts; patterns and colours follow the licensed photos in refs/."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

HERE = os.path.dirname(os.path.abspath(__file__))
CW, BEAR = (0.2, -1.5), -27.0                                  # centre of the tent roof, and the turn of the church
SP, SPB = (-106.7, 1.4), -23.0                                 # Spasskaya Tower
KEEP_OUT = [(CW[0], CW[1], 34.0), (SP[0], SP[1], 12.5)]
TAU = 2 * math.pi
MEASURES = {}

# The map tags the Kremlin's walls and towers with a bright orange. Draw them in the colour of the real brick.
import pf_city
if not getattr(pf_city, "_sb_colour", None):
    pf_city._sb_colour = pf_city.colour
    pf_city.colour = lambda v: (0.34, 0.066, 0.038) if str(v or "").lower() == "#ec8859" else pf_city._sb_colour(v)

# The engine draws a pitched roof only on a part that starts at the ground, so the Kremlin towers' tent roofs (parts that
# start high up) would come out as flat blocks. Take them out of the map before the city is built and draw them here.
TENTS, WALLS = [], []
if not getattr(pf_city.Map, "_sb_init", None):
    pf_city.Map._sb_init = pf_city.Map.__init__

    def _init(self, path):
        pf_city.Map._sb_init(self, path)
        keep = []
        for bl in self.buildings:
            x, y = bl["p"][0]
            if bl.get("k") == "wall" and str(bl.get("col") or "").lower() == "#ec8859":      # the Kremlin wall: drawn here, under its merlons
                WALLS.append(bl)
                continue
            if bl.get("part") and bl.get("roof") == "pyramidal" and float(bl.get("minh") or 0) > 0 and str(bl.get("col") or "").lower() == "#ec8859" \
                    and math.hypot(x, y) < 900 and math.hypot(x - SP[0], y - SP[1]) > 14:
                TENTS.append(bl)
            else:
                keep.append(bl)
        self.buildings = keep
    pf_city.Map.__init__ = _init


def kremlin_tents():
    b = bmesh.new()
    for bl in TENTS:
        P = [V((p[0], p[1], 0)) for p in bl["p"]]
        if (P[0] - P[-1]).length < 0.01:
            P = P[:-1]
        z1, z0 = float(bl["h"]), float(bl.get("minh") or 0)
        ze = max(z0, z1 - float(bl.get("roofh") or (z1 - z0)))
        area = sum(P[i].x * P[(i + 1) % len(P)].y - P[(i + 1) % len(P)].x * P[i].y for i in range(len(P)))
        if area < 0:
            P = P[::-1]
        mid = V((sum(p.x for p in P) / len(P), sum(p.y for p in P) / len(P), 0))
        m = "roof" if str(bl.get("roofcol") or "").lower() != "white" else "white"
        for i in range(len(P)):
            a, c = P[i], P[(i + 1) % len(P)]
            if ze > z0:
                face(b, [a + V((0, 0, z0)), c + V((0, 0, z0)), c + V((0, 0, ze)), a + V((0, 0, ze))], "krem")
            face(b, [a + V((0, 0, ze)), c + V((0, 0, ze)), mid + V((0, 0, z1))], m)
        if (P[0] - mid).length > 2.0:
            prism(b, mid + V((0, 0, z1 - 0.5)), mid + V((0, 0, z1 + 1.8)), 0.18, 0.04, 6, IX["gold"])
    done("kr_tents", b, M)["pf_fx"] = True          # far towers (Troitskaya is 80 m): not part of the landmark height check


# ------------------------------------------------------------------------------------------------ materials
M, IX = [], {}


def add(key, name, rgb, rough=0.8, metal=0.0, glow=None, k=0.0):
    IX[key] = len(M)
    M.append(mat(name, rgb, rough, metal, glow, k))


def paint(key, name, rgb, k=0.26):
    """A painted dome sheet. Drawn as a panel material, so the page's winter snow does not bury its colour."""
    add(key, name, rgb, 0.4, 0.0, (rgb[0], rgb[1] * 0.82, rgb[2] * 0.60), k)          # lit by warm floodlamps
    pf.viewer_panels(M[-1], cols=1, rows=1, mull=0.0, transom=0.0, frame=-1.0, ridge=0.0, glass=(rgb, rgb), low=rgb, line=rgb,
                     led_line=1.0, led_glass=1.0, metal=0.0)


def materials():
    M.clear(); IX.clear()
    warm = (1.0, 0.62, 0.34)
    add("brick", "sb_brick", (0.47, 0.105, 0.055), 0.9, 0.0, (1.0, 0.17, 0.04), 0.27)
    add("brick2", "sb_brickdeep", (0.30, 0.062, 0.035), 0.9, 0.0, (1.0, 0.34, 0.15), 0.14)
    add("white", "sb_whitestone", (0.76, 0.72, 0.65), 0.85, 0.0, (1.0, 0.76, 0.42), 0.38)
    add("pink", "sb_pinktrim", (0.70, 0.17, 0.09), 0.85, 0.0, (1.0, 0.34, 0.10), 0.34)
    add("roof", "sb_greenroof", (0.035, 0.17, 0.095), 0.55, 0.15, (0.3, 1.0, 0.6), 0.03)
    add("teal", "sb_kokogreen", (0.030, 0.20, 0.14), 0.6, 0.0, (0.3, 1.0, 0.7), 0.05)
    add("gold", "sb_gold", (0.86, 0.55, 0.11), 0.3, 0.75, (1.0, 0.72, 0.25), 0.55)
    add("dark", "sb_window", (0.028, 0.032, 0.042), 0.35, 0.0, warm, 0.5)
    add("tent", "sb_tentbrick", (0.52, 0.10, 0.032), 0.8, 0.0, (1.0, 0.20, 0.04), 0.34)
    add("blueflower", "sb_paintblue", (0.13, 0.22, 0.37), 0.8, 0.0, (0.5, 0.7, 1.0), 0.06)
    add("bellroof", "sb_belltent", (0.040, 0.075, 0.050), 0.6, 0.1, (0.3, 1.0, 0.6), 0.02)
    add("cream", "sb_creamstone", (0.66, 0.56, 0.38), 0.85, 0.0, (1.0, 0.80, 0.52), 0.24)
    add("gumroof", "sb_gumsheet", (0.20, 0.30, 0.32), 0.35, 0.35, warm, 0.06)
    add("gumrib", "sb_gumrib", (0.55, 0.58, 0.56), 0.6, 0.2)
    add("cobble", "sb_cobble", (0.066, 0.058, 0.055), 0.85)
    add("sett_a", "sb_sett_a", (0.105, 0.090, 0.084), 0.8)
    add("sett_b", "sb_sett_b", (0.150, 0.128, 0.116), 0.8)
    add("sett_c", "sb_sett_c", (0.078, 0.068, 0.068), 0.8)
    add("granite", "sb_granite", (0.23, 0.105, 0.085), 0.7, 0.0, warm, 0.06)
    add("greyst", "sb_greystone", (0.20, 0.19, 0.18), 0.85)
    add("iron", "sb_iron", (0.018, 0.020, 0.022), 0.5, 0.4)
    add("bronze", "sb_bronze", (0.055, 0.13, 0.095), 0.5, 0.5, warm, 0.04)
    add("krem", "sb_kremlinbrick", (0.36, 0.068, 0.038), 0.9, 0.0, (1.0, 0.30, 0.14), 0.16)
    add("star", "sb_ruby", (0.55, 0.012, 0.012), 0.25, 0.3, (1.0, 0.03, 0.02), 2.2)
    add("bulb", "sb_bulbs", (0.75, 0.66, 0.45), 0.6, 0.0, (1.0, 0.72, 0.30), 2.5)
    add("dial", "sb_dial", (0.008, 0.009, 0.012), 0.4, 0.0)
    for key, rgb in (("d_blue", (0.015, 0.16, 0.48)), ("d_white", (0.74, 0.76, 0.76)), ("d_green", (0.045, 0.22, 0.095)), ("d_cream", (0.66, 0.56, 0.27)),
                     ("d_red", (0.50, 0.035, 0.050)), ("d_deepred", (0.23, 0.012, 0.028)), ("d_rose", (0.72, 0.20, 0.20)), ("d_yellow", (0.80, 0.43, 0.022)),
                     ("d_dkgreen", (0.018, 0.15, 0.080)), ("d_teal", (0.018, 0.22, 0.20)), ("d_crimson", (0.27, 0.030, 0.085)), ("d_stud", (0.36, 0.022, 0.035))):
        paint(key, "sb_" + key[2:] + "sheet", rgb)


# ------------------------------------------------------------------------------------------------ small parts
def face(bm, pts, m, smooth=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = IX[m] if isinstance(m, str) else m, smooth
    return f


def frame(c, a):
    """(origin, outward normal, tangent to the right seen from outside) of a wall that faces angle a (degrees from +x)."""
    n = pol(1.0, a)
    return V(c), n, V((-n.y, n.x, 0))


def arc(w, h, k=10, point=0.0):
    """The head of an arch: points from the right springing to the left one, height h, `point` makes it slightly ogee."""
    return [(w / 2 * math.cos(math.pi * i / k), h * math.sin(math.pi * i / k) + point * h * max(0.0, 1 - abs(i - k / 2) / (k * 0.18))) for i in range(k + 1)]


def slab(bm, o, n, t, pts, d0, d1, m):
    """A flat shape (points along the wall, height) from depth d0 to d1 off the wall."""
    A = [o + t * a + V((0, 0, c)) + n * d0 for a, c in pts]
    B = [o + t * a + V((0, 0, c)) + n * d1 for a, c in pts]
    face(bm, B, m)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        face(bm, [A[i], A[j], B[j], B[i]], m)


def bar(bm, o, n, t, p, q, d, w, m):
    pf.beam(bm, o + t * p[0] + V((0, 0, p[1])) + n * d, o + t * q[0] + V((0, 0, q[1])) + n * d, w, mat=IX[m])


def arch(bm, o, n, t, w, spring, rise, d, thick, m, point=0.0):
    """A raised arch band."""
    P = arc(w, rise, 10, point)
    for p, q in zip(P, P[1:]):
        bar(bm, o, n, t, (p[0], spring + p[1]), (q[0], spring + q[1]), d, thick, m)


def window(bm, o, n, t, w, h, d=0.04, trim="white", bars=False):
    """A round-headed window with a raised surround: h is the whole height."""
    spring = h - w / 2
    slab(bm, o, n, t, [(w / 2, 0)] + [(x, spring + z) for x, z in arc(w, w / 2, 8)] + [(-w / 2, 0)], 0.0, d, "dark")
    for x in (-w / 2, w / 2):
        bar(bm, o, n, t, (x, 0), (x, spring), d + 0.05, 0.16, trim)
    arch(bm, o, n, t, w, spring, w / 2, d + 0.05, 0.17, trim)
    bar(bm, o, n, t, (-w / 2 - 0.15, 0), (w / 2 + 0.15, 0), d + 0.06, 0.18, trim)
    if bars:
        bar(bm, o, n, t, (0, 0), (0, h), d + 0.02, 0.07, "greyst")
        for i in range(1, int(h / 0.6)):
            bar(bm, o, n, t, (-w / 2, i * 0.6), (w / 2, i * 0.6), d + 0.02, 0.06, "greyst")


def kokoshnik(bm, o, n, t, w, h, d=0.35, fill="brick", eye=True, edge="pink"):
    """The rounded, slightly pointed gable: a solid half disc with a green metal edge, two rings and a round boss."""
    P = arc(w, h, 12, 0.10)
    slab(bm, o, n, t, P, -0.25, d, fill)
    arch(bm, o, n, t, w, 0.0, h, d + 0.02, 0.24, edge, 0.10)
    arch(bm, o, n, t, w * 0.82, 0.0, h * 0.80, d + 0.07, 0.17, "white", 0.06)
    arch(bm, o, n, t, w * 0.54, 0.0, h * 0.50, d + 0.07, 0.13, "pink")
    if eye:
        r = min(w, h) * 0.12
        slab(bm, o, n, t, [(r * math.cos(TAU * i / 10), h * 0.24 + r * math.sin(TAU * i / 10)) for i in range(10)], d, d + 0.09, "white")
        slab(bm, o, n, t, [(r * .5 * math.cos(TAU * i / 8), h * 0.24 + r * .5 * math.sin(TAU * i / 8)) for i in range(8)], d + 0.09, d + 0.12, "dark")


def octa(bm, c, ap0, ap1, z0, z1, m, cap=True):
    """An eight-sided drum with flat faces toward the church's axes and diagonals; ap = distance to a face."""
    k = 1 / math.cos(math.radians(22.5))
    loft(bm, [[V((c[0], c[1], z)) + pol(a * k, 22.5 + 45 * i) for i in range(8)] for a, z in ((ap0, z0), (ap1, z1))], IX[m], False, cap)


def ring(bm, c, r, z, h, m, n=8, a0=22.5):
    """A cornice: a flat band standing out."""
    lathe(bm, [(r - 0.3, z), (r, z + h * 0.25), (r, z + h), (r - 0.3, z + h + 0.05)], c[0], c[1], n, IX[m], False, a0, a0 + 360)


def cornice(bm, c, ap, z, m="white", deep=0.35, n=8, corbels=True):
    k = 1 / math.cos(math.radians(180.0 / n))
    a0 = 180.0 / n
    ring(bm, c, (ap + deep * 0.6) * k, z, 0.18, m, n, a0)
    ring(bm, c, (ap + deep) * k, z + 0.32, 0.22, m, n, a0)
    ring(bm, c, (ap + deep * 0.45) * k, z + 0.16, 0.18, "pink", n, a0)
    if corbels and n == 8:
        for i in range(8):
            o, nn, t = frame((c[0], c[1], 0), 45 * i)
            wf = 2 * ap * math.tan(math.radians(22.5))
            cnt = max(3, int(wf / 0.55))
            for j in range(cnt):
                x = -wf / 2 + wf * (j + 0.5) / cnt
                p = o + nn * ap + t * x + V((0, 0, z - 0.2))
                pf.beam(bm, p, p + nn * deep * 0.5, 0.22, 0.3, mat=IX["brick"])


def lace(bm, c, r, z, n, h=0.55):
    """The gilded fretwork under the domes and eaves: a gold band with a row of pointed drops."""
    lathe(bm, [(r, z), (r + 0.05, z + h * 0.45)], c[0], c[1], n * 2, IX["gold"], False)
    for i in range(n):
        a = 360.0 * i / n
        o, nn, t = frame((c[0], c[1], z), a)
        w = TAU * r / n * 0.42
        face(bm, [o + nn * r + t * -w, o + nn * r + V((0, 0, -h * 0.55)), o + nn * r + t * w], "gold")


def cross(bm, c, z0, z1):
    """The three-bar cross on its ball. The church faces east and west, so the bars run north to south."""
    x, y = c[0], c[1]
    h = z1 - z0
    rb = min(0.48, h * 0.11)
    dome(bm, x, y, z0 + rb, rb, n=12, k=5, mat=IX["gold"])
    lathe(bm, [(0.05, z0), (rb * 0.75, z0 + rb * 0.3), (rb, z0 + rb)], x, y, 12, IX["gold"])
    base = z0 + 2 * rb
    ch = z1 - base
    pf.beam(bm, V((x, y, base - 0.1)), V((x, y, z1)), 0.17, mat=IX["gold"])
    for f, half, tilt in ((0.62, 0.27, 0.0), (0.82, 0.14, 0.0), (0.30, 0.17, 0.10)):
        pf.beam(bm, V((x, y - ch * half, base + ch * (f + tilt * 0.5))), V((x, y + ch * half, base + ch * (f - tilt * 0.5))), 0.15, mat=IX["gold"])


# ------------------------------------------------------------------------------------------------ domes
PROF = [(0, .70), (.05, .82), (.10, .91), (.18, .985), (.26, 1.0), (.36, .975), (.46, .90), (.56, .775), (.66, .61), (.75, .445), (.83, .30), (.90, .19), (.95, .11), (1.0, .05)]


def dp(c, z0, R, H, t, th, k=1.0, out=0.0):
    r = R * lerp(PROF, t) * k + out
    return V((c[0] + r * math.cos(th), c[1] + r * math.sin(th), z0 + H * t))


def dome_ribs(bm, c, z0, R, H, cols, n, twist, amp=0.11, seg=7, rows=26):
    """Rounded ribs that climb the onion, each its own sheet colour."""
    N = n * seg
    lob = [(1 - amp) + amp * math.sin(math.pi * (j % seg) / seg) ** 0.6 for j in range(seg)]
    G = [[bm.verts.new(dp(c, z0, R, H, k / rows, TAU * j / N + twist * k / rows, lob[j % seg])) for j in range(N)] for k in range(rows + 1)]
    for k in range(rows):
        for j in range(N):
            i = (j + 1) % N
            f = bm.faces.new((G[k][j], G[k][i], G[k + 1][i], G[k + 1][j]))
            f.material_index, f.smooth = IX[cols[(j // seg) % len(cols)]], True


def dome_zigzag(bm, c, z0, R, H, cols, bands, teeth, depth=0.85):
    """Chevron bands round the onion, each standing out from the one above."""
    N = teeth * 4
    tri = [0.0, 0.5, 1.0, 0.5]

    def t_of(k, j):
        return min(1.0, max(0.0, (k + depth * (tri[j % 4] - 0.5)) / bands))
    for b in range(-1, bands + 1):
        m = IX[cols[b % len(cols)]]
        for j in range(N):
            i = (j + 1) % N
            th, th2 = TAU * j / N, TAU * (j + 1) / N
            rows = []
            for s, out in ((0.0, 0.17), (0.5, 0.10), (1.0, 0.0)):
                a = t_of(b, j) + (t_of(b + 1, j) - t_of(b, j)) * s
                a2 = t_of(b, i) + (t_of(b + 1, i) - t_of(b, i)) * s
                rows.append((dp(c, z0, R, H, a, th, out=out), dp(c, z0, R, H, a2, th2, out=out)))
            if (rows[0][0] - rows[2][0]).length < 1e-4 and (rows[0][1] - rows[2][1]).length < 1e-4:
                continue
            for (p, q), (r, s) in zip(rows, rows[1:]):
                face(bm, [p, q, s, r], m)
            lip = (dp(c, z0, R, H, t_of(b, j), th), dp(c, z0, R, H, t_of(b, i), th2))
            face(bm, [lip[0], lip[1], rows[0][1], rows[0][0]], m)


def dome_studs(bm, c, z0, R, H, lower, upper, n, rows, out=0.42):
    """A net of diamonds, each raised to a point: lower facets one colour, upper facets another.
    lower/upper: functions of (column, row) giving a material name."""
    def P(x, k, push=0.0):
        t = min(1.0, max(0.0, k / rows))
        return dp(c, z0, R, H, t, TAU * x / n, out=push)
    for k in range(rows + 1):
        s = 0.5 * (k % 2)
        h = out * min(1.0, lerp(PROF, k / rows) * 1.3)
        if k in (0, rows):
            h *= 0.3
        for i in range(n):
            x = i + s
            L, B, Rr, T = P(x - 0.5, k), P(x, k - 1), P(x + 0.5, k), P(x, k + 1)
            A = P(x, k, h)
            for a, b, m in ((L, B, lower(i, k)), (B, Rr, lower(i + 1, k)), (Rr, T, upper(i + 1, k)), (T, L, upper(i, k))):
                if (a - b).length > 1e-3:
                    face(bm, [A, a, b], m)


def pyramids(bm, c, z0, R, H, m, n, ts, size, twist=0.0):
    """Small four-sided points set on a ribbed dome (the chapel of St Basil)."""
    for row, t in enumerate(ts):
        for i in range(n):
            th = TAU * (i + 0.5 * (row % 2)) / n + twist * t
            p = dp(c, z0, R, H, t, th)
            nn = V((math.cos(th), math.sin(th), 0.25 if t > 0.5 else -0.05)).normalized()
            u = V((-math.sin(th), math.cos(th), 0))
            w = nn.cross(u)
            q = [p + u * size - nn * 0.08, p + w * size - nn * 0.08, p - u * size - nn * 0.08, p - w * size - nn * 0.08]
            A = p + nn * size * 1.7
            for j in range(4):
                face(bm, [A, q[j], q[(j + 1) % 4]], m)


def topping(bm, c, z0, R, H, top, neck="d_green"):
    """Neck, ball and cross above an onion."""
    zt = z0 + H
    tall = min(1.2 + R * 0.65, top - zt - 0.8)                  # the cross and its ball; the painted spike takes the rest
    zc = top - tall
    lathe(bm, [(R * 0.17, zt - H * 0.06), (R * 0.10, zt + (zc - zt) * 0.3), (0.13, zc + 0.1)], c[0], c[1], 10, IX[neck])
    cross(bm, c, zc, top)


def drum(bm, c, r, z0, z1, windows=8, bands=(0.28, 0.72), wh=2.2):
    """The tall neck under a dome: brick, white bands, thin windows, corbels and the gold lace."""
    n = 32
    lathe(bm, [(r, z0), (r, z1)], c[0], c[1], n, IX["brick"], False)
    for f in bands:
        z = z0 + (z1 - z0) * f
        ring(bm, c, r + 0.17, z, 0.2, "white", n, 0)
    for i in range(windows):
        a = 360.0 * i / windows
        o, nn, t = frame((c[0], c[1], 0), a)
        window(bm, o + nn * (r + 0.02) + V((0, 0, z0 + (z1 - z0 - wh) * 0.45)), nn, t, 0.5, wh, 0.05)
    ring(bm, c, r + 0.22, z1 - 0.75, 0.2, "white", n, 0)
    ring(bm, c, r + 0.34, z1 - 0.35, 0.3, "brick", n, 0)
    ring(bm, c, r + 0.42, z1 - 0.06, 0.16, "white", n, 0)
    lace(bm, c, r + 0.50, z1 + 0.05, max(20, int(r * 12)))


# ------------------------------------------------------------------------------------------------ the chapels
def large_chapel(b, d, c, z_dome, R, H, top, west=False):
    """One of the four big eight-sided chapels on the axes."""
    ap = 4.25
    k = math.tan(math.radians(22.5))
    octa(b, c, ap, ap, 5.0, 19.4, "brick")
    for i in range(8):
        corner = V((c[0], c[1], 0)) + pol(ap / math.cos(math.radians(22.5)) + 0.04, 22.5 + 45 * i)
        pf.beam(b, corner + V((0, 0, 11.5)), corner + V((0, 0, 19.0)), 0.34, mat=IX["pink"])
        o, n, t = frame(V((c[0], c[1], 0)) + pol(ap, 45 * i), 45 * i)
        wf = 2 * ap * k
        # the steep triangular gable with a window standing in it
        slab(b, o, n, t, [(-wf * 0.47, 12.6), (wf * 0.47, 12.6), (0, 19.1)], 0.0, 0.13, "brick2")
        for s in (-1, 1):
            bar(b, o, n, t, (s * wf * 0.47, 12.6), (0, 19.1), 0.19, 0.25, "white")
            bar(b, o, n, t, (s * wf * 0.27, 12.6), (s * 0.02, 17.6), 0.19, 0.13, "pink")
            bar(b, o, n, t, (s * wf * 0.40, 15.4), (s * wf * 0.40, 19.0), 0.07, 0.17, "white")
        window(b, o + V((0, 0, 12.9)), n, t, 0.85, 2.7, 0.18, "white", True)
        bar(b, o, n, t, (-wf / 2, 12.35), (wf / 2, 12.35), 0.08, 0.3, "white")
        for j in (-1, 0, 1):                                              # small white crosses set in the frieze
            bar(b, o, n, t, (j * 0.85 - 0.24, 20.65), (j * 0.85 + 0.24, 20.65), 0.16, 0.15, "white")
            bar(b, o, n, t, (j * 0.85, 20.41), (j * 0.85, 20.89), 0.16, 0.15, "white")
    cornice(b, c, ap, 11.4, "white", 0.3)
    cornice(b, c, ap, 19.4, "white", 0.4)
    octa(b, c, ap, ap, 19.9, 21.2, "brick")
    cornice(b, c, ap, 21.15, "white", 0.45)
    # a ring of kokoshniks, then the narrower eight-sided neck
    octa(b, c, ap - 0.5, 3.1, 21.6, 24.0, "roof")
    for i in range(8):
        o, n, t = frame(V((c[0], c[1], 21.65)) + pol(ap - 0.25, 45 * i), 45 * i)
        kokoshnik(b, o, n, t, 2 * (ap - 0.1) * k * 0.99, 2.15, 0.3, "white" if west else "brick", west)
    r2 = 2.95
    z1 = z_dome - 0.35
    if west:
        for i in range(8):
            o, n, t = frame(V((c[0], c[1], 23.5)) + pol(r2 + 0.15, 45 * i + 22.5), 45 * i + 22.5)
            kokoshnik(b, o, n, t, 2.1, 1.55, 0.2, "brick", False)
    octa(b, c, r2, r2, 22.5, z1, "brick")
    for i in range(8):
        o, n, t = frame(V((c[0], c[1], 0)) + pol(r2, 45 * i), 45 * i)
        window(b, o + V((0, 0, z1 - 3.7)), n, t, 0.55, 2.0, 0.08)
        wf = 2 * r2 * k
        if not west:
            bar(b, o, n, t, (-wf * 0.42, z1 - 1.55), (0, z1 - 0.8), 0.09, 0.14, "white")
            bar(b, o, n, t, (wf * 0.42, z1 - 1.55), (0, z1 - 0.8), 0.09, 0.14, "white")
        corner = V((c[0], c[1], 0)) + pol(r2 / math.cos(math.radians(22.5)), 22.5 + 45 * i)
        pf.beam(b, corner + V((0, 0, 23.5)), corner + V((0, 0, z1 - 0.6)), 0.26, mat=IX["white"])
    cornice(b, c, r2, z1 - 4.15, "white", 0.25, corbels=False)
    cornice(b, c, r2, z1 - 0.65, "white", 0.4)
    lace(b, c, (r2 + 0.5) / math.cos(math.radians(11)), z1 + 0.02, 44, 0.65)
    lathe(b, [(R * 0.70, z1), (R * 0.70, z_dome + 0.05)], c[0], c[1], 48, IX["roof"], False)
    topping(b, c, z_dome, R, H, top, "d_red" if west else "d_green")


def small_chapel(b, c, z_dome, R, H, top):
    """One of the four small chapels on the diagonals: a stack of three rings of kokoshniks under a round drum."""
    octa(b, c, 2.9, 2.9, 5.0, 12.4, "brick")
    cornice(b, c, 2.9, 11.8, "white", 0.3)
    for tier, (z, ap, h) in enumerate(((12.5, 3.05, 2.35), (14.75, 2.65, 2.15), (16.85, 2.3, 1.95))):
        turn = 22.5 * (tier % 2)
        lathe(b, [(ap + 0.05, z), (ap - 0.55, z + h + 0.1)], c[0], c[1], 16, IX["teal"], False)
        for i in range(8):
            a = 45 * i + turn
            o, n, t = frame(V((c[0], c[1], z)) + pol(ap, a), a)
            kokoshnik(b, o, n, t, 2 * ap * math.tan(math.radians(22.5)) * 1.07, h, 0.2, "brick", False)
    r = 1.95
    drum(b, c, r, 18.7, z_dome - 0.1, 8, (0.22,), 2.1)
    for i in range(8):
        o, n, t = frame(V((c[0], c[1], 0)) + pol(r + 0.05, 45 * i + 22.5), 45 * i + 22.5)
        arch(b, o, n, t, 1.15, 19.05, 0.55, 0.08, 0.14, "white")
    lathe(b, [(R * 0.70, z_dome - 0.1), (R * 0.70, z_dome + 0.05)], c[0], c[1], 32, IX["roof"], False)
    topping(b, c, z_dome, R, H, top)


def central(b, d):
    c = (0.0, 0.0)
    k = math.tan(math.radians(22.5))
    octa(b, c, 7.0, 7.0, 5.0, 23.0, "brick")
    for z in (11.6, 16.0, 22.8):
        cornice(b, c, 7.0, z, "white", 0.35)
    for i in range(8):
        o, n, t = frame(V((c[0], c[1], 0)) + pol(7.0, 45 * i), 45 * i)
        for x in (-1.25, 1.25):
            window(b, o + t * x + V((0, 0, 17.4)), n, t, 1.2, 3.9, 0.08, "white", True)
            arch(b, o + t * x, n, t, 1.9, 20.9, 1.0, 0.16, 0.2, "white", 0.15)
        window(b, o + V((0, 0, 12.6)), n, t, 1.0, 2.6, 0.08)
        corner = V((0, 0, 0)) + pol(7.0 / math.cos(math.radians(22.5)), 22.5 + 45 * i)
        prism(b, corner + V((0, 0, 16.5)), corner + V((0, 0, 22.8)), 0.42, n=10, mat=IX["white"])
        for j, z in enumerate((17.6, 19.0, 20.4, 21.8)):
            prism(b, corner + V((0, 0, z)), corner + V((0, 0, z + 0.55)), 0.52, n=10, mat=IX["pink"], cap=True)
    octa(b, c, 6.2, 6.2, 23.2, 29.4, "brick")
    for i in range(8):
        o, n, t = frame(V((0, 0, 0)) + pol(6.2, 45 * i), 45 * i)
        window(b, o + V((0, 0, 24.5)), n, t, 1.1, 3.0, 0.08, "white", True)
        for s in (-1, 1):
            bar(b, o, n, t, (s * 2.3, 23.7), (s * 1.35, 27.6), 0.1, 0.22, "white")
            bar(b, o, n, t, (s * 0.65, 25.2), (s * 1.35, 27.6), 0.1, 0.22, "white")
    cornice(b, c, 6.2, 29.1, "white", 0.5)
    # three rings of white-edged kokoshniks with star bosses, each set back
    for tier, (z, ap, h) in enumerate(((29.8, 5.9, 3.1), (32.8, 5.25, 2.85), (35.6, 4.65, 2.6))):
        octa(b, c, ap - 0.15, ap - 0.75, z, z + 3.1, "brick")
        turn = 22.5 if tier == 1 else 0.0
        for i in range(8):
            a = 45 * i + turn
            o, n, t = frame(V((0, 0, z)) + pol(ap + 0.05, a), a)
            wf = 2 * ap * k
            if tier == 1:
                kokoshnik(b, o, n, t, wf * 0.98, h, 0.25, "brick", True)
            else:
                for x in (-wf / 4, wf / 4):
                    kokoshnik(b, o + t * x, n, t, wf / 2 * 0.98, h * 0.78, 0.25, "brick", True)
    cornice(b, c, 4.25, 38.5, "white", 0.55)
    octa(b, c, 4.15, 4.15, 39.0, 40.4, "brick")
    cornice(b, c, 4.15, 40.2, "roof", 0.6, corbels=False)
    for i in range(8):                                                    # the crown of small gables round the foot of the tent
        o, n, t = frame(V((0, 0, 40.7)) + pol(4.25, 45 * i), 45 * i)
        for x in (-0.85, 0.85):
            slab(b, o + t * x, n, t, [(-0.8, 0), (0.8, 0), (0, 1.9)], -0.2, 0.15, "white")
            slab(b, o + t * x, n, t, [(-0.45, 0.2), (0.45, 0.2), (0, 1.25)], 0.15, 0.2, "tent")
    octa(b, c, 4.0, 1.15, 40.8, 54.0, "tent")
    for i in range(8):
        a = 22.5 + 45 * i
        k1 = 1 / math.cos(math.radians(22.5))
        p0, p1 = pol(4.0 * k1, a) + V((0, 0, 40.8)), pol(1.15 * k1, a) + V((0, 0, 54.0))
        pf.beam(b, p0, p1, 0.24, mat=IX["white"])
        for j in range(1, 16):
            p = p0.lerp(p1, j / 16) + pol(0.16, a)
            dome(b, p.x, p.y, p.z, 0.17, n=6, k=2, mat=IX["gold"])
        m0, m1 = pol(4.0, 45 * i) + V((0, 0, 40.8)), pol(1.15, 45 * i) + V((0, 0, 54.0))
        for j in range(1, 6):                                              # glazed tile diamonds on each face
            p = m0.lerp(m1, j / 7.5) + pol(0.06, 45 * i)
            o, n, t = frame(p, 45 * i)
            s = 0.42 - j * 0.04
            slab(b, p, n, t, [(-s * .6, 0), (0, -s), (s * .6, 0), (0, s)], -0.1, 0.06, "white" if j % 2 else "teal")
    cornice(b, c, 1.2, 53.8, "white", 0.35, corbels=False)
    drum(d, c, 1.05, 54.4, 56.9, 8, (0.3,), 1.1)
    dome_ribs(d, c, 56.9, 1.85, 3.9, ["gold"], 16, 0.0, 0.06, 5, 18)
    topping(d, c, 56.9, 1.85, 3.9, 65.0, "gold")


def chapels(b, d):
    central(b, d)
    # north: blue and white
    large_chapel(b, d, (0.0, 13.4), 28.2, 4.75, 8.4, 44.0)
    dome_ribs(d, (0.0, 13.4), 28.2, 4.75, 8.4, ["d_blue", "d_white"], 24, 0.55, 0.10)
    # east (Trinity): fat green and cream ribs twisted hard
    large_chapel(b, d, (14.2, 0.0), 28.2, 4.75, 8.4, 44.0)
    dome_ribs(d, (14.2, 0.0), 28.2, 4.75, 8.4, ["d_green", "d_cream"], 18, 2.3, 0.17, 8)
    # south (St Nicholas): red and white chevrons
    large_chapel(b, d, (0.0, -14.0), 28.2, 4.75, 8.4, 44.0)
    dome_zigzag(d, (0.0, -14.0), 28.2, 4.7, 8.4, ["d_red", "d_white", "d_deepred", "d_white", "d_rose", "d_white"], 12, 18, 1.0)
    # west (Entry into Jerusalem): red and green pyramids
    large_chapel(b, d, (-14.5, 0.0), 29.6, 4.6, 8.6, 46.0, True)
    dome_studs(d, (-14.5, 0.0), 29.6, 4.5, 8.6, lambda i, k: "d_red", lambda i, k: "d_dkgreen", 18, 12, 0.48)
    # diagonals
    ne, se, sw, nw = (8.5, 7.3), (8.6, -7.6), (-8.4, -7.5), (-8.4, 7.3)
    for c in (ne, se, sw, nw):
        small_chapel(b, c, 22.4, 3.15, 5.6, 33.0)
    dome_studs(d, ne, 22.4, 3.1, 5.6, lambda i, k: "d_teal" if (i + k // 2) % 2 else "d_crimson", lambda i, k: "d_teal" if (i + k // 2) % 2 else "d_crimson", 18, 14, 0.09)
    dome_ribs(d, se, 22.4, 3.15, 5.6, ["d_green", "d_cream"], 32, 2.0, 0.10, 5)
    for c in (sw, nw):
        dome_studs(d, c, 22.4, 3.05, 5.6, lambda i, k: "d_yellow", lambda i, k: "d_dkgreen", 16, 11, 0.34)


def st_basil(b, d):
    """The low chapel of St Basil at the north-east corner, and the white and red wing round it."""
    c = (15.6, 9.4)
    octa(b, c, 3.0, 3.0, 0.0, 9.6, "brick")
    cornice(b, c, 3.0, 5.4, "white", 0.3)
    cornice(b, c, 3.0, 9.3, "white", 0.4)
    lace(b, c, 3.75, 10.0, 40, 0.7)
    for i in range(8):
        o, n, t = frame(V((c[0], c[1], 0)) + pol(3.0, 45 * i), 45 * i)
        window(b, o + V((0, 0, 1.6)), n, t, 0.9, 2.4, 0.1, "white", True)
        kokoshnik(b, o + V((0, 0, 9.9)), n, t, 2.4, 1.5, 0.15, "white", False)
    drum(b, c, 2.0, 10.4, 16.6, 8, (0.12, 0.45, 0.62), 1.9)
    lathe(b, [(2.1, 16.6), (2.1, 16.8)], c[0], c[1], 32, IX["roof"], False)
    dome_ribs(d, c, 16.8, 3.1, 5.2, ["d_green", "d_cream"], 24, 0.7, 0.13, 6)
    pyramids(d, c, 16.8, 3.08, 5.2, "d_stud", 12, (0.13, 0.26, 0.40, 0.53, 0.66), 0.24, 0.7)
    topping(d, c, 16.8, 3.1, 5.2, 27.0)
    # the two-storey white wing with red frames, east side
    for x0, y0, x1, y1, h in ((16.5, -1.0, 20.5, 7.0, 8.6), (11.0, 11.8, 18.5, 15.6, 5.2)):
        box(b, x0, y0, x1, y1, 0.0, h, IX["white"])
        hip(b, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 + 0.9, y1 - y0 + 0.9, h, h + 1.8, (x1 - x0) * 0.4, (y1 - y0) * 0.4, IX["roof"])
        for ang, ln, org in ((0, y1 - y0, (x1, (y0 + y1) / 2)), (90, x1 - x0, ((x0 + x1) / 2, y1)), (270, x1 - x0, ((x0 + x1) / 2, y0))):
            o, n, t = frame((org[0], org[1], 0), ang)
            for s in (-1, 1):
                bar(b, o, n, t, (s * ln / 2, 0), (s * ln / 2, h), 0.02, 0.45, "pink")
            for z in (0.25, h * 0.5, h - 0.2):
                bar(b, o, n, t, (-ln / 2, z), (ln / 2, z), 0.04, 0.3, "pink")
            cnt = max(1, int(ln / 2.6))
            for j in range(cnt):
                x = -ln / 2 + ln * (j + 0.5) / cnt
                for z in ((1.2,) if h < 7 else (1.2, 5.4)):
                    window(b, o + t * x + V((0, 0, z)), n, t, 0.9, 1.9, 0.07, "pink", True)
            for z in (h,):
                for j in range(int(ln / 0.42)):
                    x = -ln / 2 + 0.42 * (j + 0.5)
                    face(b, [o + n * 0.5 + t * (x - 0.19) + V((0, 0, z)), o + n * 0.5 + t * x + V((0, 0, z - 0.45)), o + n * 0.5 + t * (x + 0.19) + V((0, 0, z))], "gold")
    # the round apse with its gold lace, facing north-east
    ac = (19.0, 10.5)
    lathe(b, [(3.4, 0.0), (3.4, 5.2)], ac[0], ac[1], 28, IX["brick"], False, -40, 130)
    lathe(b, [(3.6, 5.2), (3.6, 5.5), (0.1, 7.0)], ac[0], ac[1], 28, IX["roof"], False, -40, 130)
    for a in (-10, 45, 100):
        o, n, t = frame(V((ac[0], ac[1], 0)) + pol(3.4, a), a)
        window(b, o + V((0, 0, 1.4)), n, t, 0.8, 2.1, 0.1, "white", True)
    for a in range(-40, 131, 8):
        o, n, t = frame(V((ac[0], ac[1], 5.2)) + pol(3.65, a), a)
        face(b, [o + t * -0.22, o + V((0, 0, -0.5)), o + t * 0.22], "gold")


# ------------------------------------------------------------------------------------------------ gallery, porches
def gallery(w, outline):
    """The raised walk round the chapels, on the outline the map carries, in world axes."""
    P = [V((p[0], p[1], 0)) for p in outline]
    area = sum(P[i].x * P[(i + 1) % len(P)].y - P[(i + 1) % len(P)].x * P[i].y for i in range(len(P)))
    if area < 0:
        P = P[::-1]
    loft(w, [[p + V((0, 0, z)) for p in P] for z in (0.0, 6.0)], IX["brick"])
    loft(w, [[p + V((0, 0, z)) for p in P] for z in (6.0, 10.2)], IX["white"])
    mid = V((sum(p.x for p in P) / len(P), sum(p.y for p in P) / len(P), 0))
    inner = [mid + (p - mid) * 0.72 for p in P]
    loft(w, [[p + (p - mid).normalized() * 0.55 + V((0, 0, 10.25)) for p in P], [p + V((0, 0, 12.1)) for p in inner]], IX["roof"], False, False)
    loft(w, [[p + V((0, 0, z)) for p in inner] for z in (12.0, 12.1)], IX["roof"])
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        L = (b - a).length
        if L < 1.5:
            continue
        t = (b - a) / L
        n = V((t.y, -t.x, 0))
        o = (a + b) / 2
        # plinth, string courses and the painted parapet
        for z, h, d, m in ((0.35, 0.7, 0.16, "greyst"), (4.9, 0.2, 0.12, "white"), (5.85, 0.4, 0.3, "white"), (6.4, 0.22, 0.16, "pink"), (7.55, 0.24, 0.22, "white"), (10.05, 0.25, 0.3, "pink")):
            bar(w, o, n, t, (-L / 2, z), (L / 2, z), d, h, m)
        cnt = max(1, int(L / 3.4))
        for j in range(cnt):                                              # blind arches of the ground storey
            x = -L / 2 + L * (j + 0.5) / cnt
            wa = min(2.5, L / cnt - 0.7)
            if wa < 0.8:
                continue
            slab(w, o + t * x, n, t, [(wa / 2, 0.7)] + [(px, 3.0 + pz) for px, pz in arc(wa, wa / 2 * 0.9, 8)] + [(-wa / 2, 0.7)], 0.0, 0.05, "brick2")
            arch(w, o + t * x, n, t, wa, 3.0, wa / 2 * 0.9, 0.14, 0.24, "white")
            arch(w, o + t * x, n, t, wa + 0.5, 3.0, wa / 2 * 0.9 + 0.28, 0.10, 0.14, "pink")
            for s in (-1, 1):
                bar(w, o + t * x, n, t, (s * wa / 2, 0.7), (s * wa / 2, 3.0), 0.14, 0.24, "white")
            window(w, o + t * x + V((0, 0, 1.4)), n, t, 0.55, 1.3, 0.09, "white", True)
        cnt = max(1, int(L / 1.9))
        sp = L / cnt
        for j in range(cnt):                                              # arcaded windows of the walk, painted panels under them
            x = -L / 2 + sp * (j + 0.5)
            ww = sp * 0.66
            window(w, o + t * x + V((0, 0, 7.75)), n, t, ww, 1.85, 0.06, "pink")
            q = o + t * x
            for ex, m in ((1.0, "pink"), (0.72, "white")):
                hw = sp * 0.34 * ex
                slab(w, q, n, t, [(-hw, 6.95 - 0.45 * ex), (hw, 6.95 - 0.45 * ex), (hw, 6.95 + 0.45 * ex), (-hw, 6.95 + 0.45 * ex)], 0.02 + (1 - ex) * 0.2, 0.08 + (1 - ex) * 0.2, m)
            for dx, dz, m in ((0, 0, "blueflower"), (-0.17, 0.17, "pink"), (0.17, -0.17, "pink"), (0.17, 0.17, "teal"), (-0.17, -0.17, "teal")):
                slab(w, q + t * dx, n, t, [(-0.09, 6.95 + dz), (0, 6.85 + dz), (0.09, 6.95 + dz), (0, 7.05 + dz)], 0.14, 0.18, m)
            for s in (-1, 1):
                bar(w, o + t * (x + s * sp / 2), n, t, (0, 6.3), (0, 10.0), 0.12, 0.3, "pink")
            for dx, dz, m in ((-ww * 0.55, 9.7, "blueflower"), (ww * 0.55, 9.7, "pink"), (0, 9.85, "teal")):
                slab(w, q + t * dx, n, t, [(-0.14, dz), (0, dz - 0.14), (0.14, dz), (0, dz + 0.14)], 0.02, 0.07, m)
        for j in range(int(L / 0.45)):
            x = -L / 2 + 0.45 * (j + 0.5)
            face(w, [o + n * 0.28 + t * (x - 0.2) + V((0, 0, 10.15)), o + n * 0.28 + t * x + V((0, 0, 9.65)), o + n * 0.28 + t * (x + 0.2) + V((0, 0, 10.15))], "gold")


def tent_roof(b, c, z0, z1, r, m="roof", ribs="cream"):
    """The porch tent: eight green tiled faces with pale ribs and a gilded spike."""
    ring(b, c, r + 0.25, z0 - 0.3, 0.3, "pink", 8, 22.5)
    lathe(b, [(r, z0), (0.22, z1)], c[0], c[1], 8, IX[m], False, 22.5, 382.5)
    for i in range(8):
        p = pol(r, 22.5 + 45 * i)
        pf.beam(b, V((c[0] + p.x, c[1] + p.y, z0)), V((c[0], c[1], z1)), 0.17, mat=IX[ribs])
    lace(b, c, r + 0.28, z0 - 0.05, 28, 0.45)
    lathe(b, [(0.24, z1 - 0.15), (0.34, z1 + 0.25), (0.10, z1 + 0.6), (0.24, z1 + 0.9), (0.05, z1 + 1.9)], c[0], c[1], 10, IX["gold"])


def open_porch(b, c, z0, z1, half, zt0, zt1, rt):
    """A square porch: four fat piers, double arches on every side, a hanging stone drop, a tent over it."""
    x, y = c
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = x + sx * half, y + sy * half
            box(b, px - 0.65, py - 0.65, px + 0.65, py + 0.65, z0, z0 + 1.3, IX["white"])
            box(b, px - 0.48, py - 0.48, px + 0.48, py + 0.48, z0 + 1.3, z1 - 0.9, IX["white"])
            for z, h in ((z0 + 1.3, 0.25), (z0 + 2.9, 0.18), (z1 - 1.15, 0.28)):
                box(b, px - 0.6, py - 0.6, px + 0.6, py + 0.6, z, z + h, IX["pink"])
            for ang, ox, oy in ((0, 0.48, 0), (180, -0.48, 0), (90, 0, 0.48), (270, 0, -0.48)):
                o, n, t = frame((px + ox, py + oy, 0), ang)
                slab(b, o, n, t, [(-0.3, z0 + 1.75), (0.3, z0 + 1.75), (0.3, z0 + 2.7), (-0.3, z0 + 2.7)], 0.0, 0.04, "pink")
                slab(b, o, n, t, [(-0.17, z0 + 1.9), (0.17, z0 + 1.9), (0.17, z0 + 2.55), (-0.17, z0 + 2.55)], 0.04, 0.07, "white")
    w = 2 * half + 1.1
    for ang, ox, oy in ((0, half, 0), (180, -half, 0), (90, 0, half), (270, 0, -half)):
        o, n, t = frame((x + ox, y + oy, 0), ang)
        spring = z1 - 0.9
        rise = 1.25
        top = z1 + 1.0
        P = arc(w - 1.4, rise, 12)
        for (ax, az), (bx, bz) in zip(P, P[1:]):                          # the spandrel wall above the arch
            face(b, [o + n * 0.4 + t * ax + V((0, 0, spring + az)), o + n * 0.4 + t * ax + V((0, 0, top)),
                     o + n * 0.4 + t * bx + V((0, 0, top)), o + n * 0.4 + t * bx + V((0, 0, spring + bz))], "white")
        for s in (-1, 1):
            slab(b, o + t * (s * (w / 2 - 0.35)), n, t, [(-0.35, spring), (0.35, spring), (0.35, top), (-0.35, top)], 0.0, 0.4, "white")
        arch(b, o, n, t, w - 1.4, spring, rise, 0.5, 0.26, "pink")
        arch(b, o, n, t, w - 0.7, spring, rise + 0.38, 0.5, 0.18, "pink")
        for s in (-1, 1):
            arch(b, o + t * (s * (w - 1.4) / 4), n, t, (w - 1.4) / 2, spring - 0.45, 0.75, 0.48, 0.18, "pink")
        prism(b, o + n * 0.4 + V((0, 0, spring - 0.45)), o + n * 0.4 + V((0, 0, spring - 1.15)), 0.22, 0.05, 8, IX["white"])
        for px, dz, m in ((-1.5, 0.55, "blueflower"), (1.5, 0.55, "blueflower"), (-0.9, 0.75, "teal"), (0.9, 0.75, "teal"), (0, 0.82, "pink")):
            slab(b, o + t * px * (w / 5), n, t, [(-0.16, top - dz), (0, top - dz - 0.2), (0.16, top - dz), (0, top - dz + 0.2)], 0.4, 0.45, m)
    loft(b, [rect(x, y, w, w, z1 + 1.0), rect(x, y, w + 0.5, w + 0.5, z1 + 1.15), rect(x, y, w + 0.5, w + 0.5, z1 + 1.35)], IX["pink"])
    hip(b, x, y, w + 0.6, w + 0.6, z1 + 1.35, zt0, rt * 1.6, rt * 1.6, IX["roof"])
    tent_roof(b, c, zt0, zt1, rt)


def porches(b):
    """The two stair porches on the west side: an open porch at the foot, a covered flight, a second tent at the top."""
    for s in (-1, 1):
        x = -14.4
        open_porch(b, (x, s * 22.6), 0.0, 4.0, 1.9, 6.6, 13.6, 2.4)
        y0, y1 = s * 20.2, s * 15.2
        nstep = 22
        for j in range(nstep):
            ya, yb = y0 + (y1 - y0) * j / nstep, y0 + (y1 - y0) * (j + 1) / nstep
            box(b, x - 1.6, min(ya, yb), x + 1.6, max(ya, yb), 0.0, 5.8 * (j + 1) / nstep, IX["greyst"])
        for side in (-1.9, 1.9):                                          # the stair walls with their slanting arches and roof
            xx = x + side
            face(b, [V((xx, y0, 0)), V((xx, y1, 0)), V((xx, y1, 6.9)), V((xx, y0, 1.1))], "white")
            pf.beam(b, V((xx, y0, 1.2)), V((xx, y1, 7.0)), 0.5, 0.35, mat=IX["pink"])
            pf.beam(b, V((xx, y0, 4.7)), V((xx, y1, 9.9)), 0.55, 0.5, mat=IX["white"])
            pf.beam(b, V((xx, y0, 4.3)), V((xx, y1, 9.5)), 0.4, 0.2, mat=IX["pink"])
            for j in range(4):
                f = j / 3.0
                y = y0 + (y1 - y0) * f
                zb = 1.1 + 5.8 * f
                box(b, xx - 0.28, y - 0.28, xx + 0.28, y + 0.28, zb - 0.6, zb + 3.5, IX["white"])
                box(b, xx - 0.36, y - 0.36, xx + 0.36, y + 0.36, zb + 2.6, zb + 2.85, IX["pink"])
            for j in range(9):
                f = (j + 0.5) / 9.0
                y = y0 + (y1 - y0) * f
                o, n, t = frame((xx + (0.06 if side > 0 else -0.06), y, 5.8 * f), 0 if side > 0 else 180)
                slab(b, o, n, t, [(-0.18, 0.35), (0, 0.15), (0.18, 0.35), (0, 0.55)], 0.0, 0.05, "blueflower" if j % 2 else "pink")
        face(b, [V((x - 2.3, y0, 5.0)), V((x + 2.3, y0, 5.0)), V((x, y0, 6.4))], "white")
        for a, c in ((-2.4, 0.0), (0.0, 2.4)):
            za, zc = (5.0, 6.4) if a < 0 else (6.4, 5.0)
            face(b, [V((x + a, y0, za)), V((x + c, y0, zc)), V((x + c, y1, zc + 5.4)), V((x + a, y1, za + 5.4))], "roof")
        box(b, x - 2.0, s * 13.6 - 1.9, x + 2.0, s * 13.6 + 1.9, 0.0, 5.8, IX["brick"])
        for ang, ox, oy in ((180, -2.0, 0), (90, 0, 1.9), (270, 0, -1.9)):
            o, n, t = frame((x + ox, s * 13.6 + oy, 0), ang)
            slab(b, o, n, t, [(1.4, 0.2)] + [(px, 2.9 + pz) for px, pz in arc(2.8, 1.4, 10)] + [(-1.4, 0.2)], 0.0, 0.05, "dark")
            arch(b, o, n, t, 2.8, 2.9, 1.4, 0.12, 0.34, "white")
            arch(b, o, n, t, 3.4, 2.9, 1.75, 0.08, 0.16, "pink")
            for sgn in (-1, 1):
                bar(b, o, n, t, (sgn * 1.4, 0.2), (sgn * 1.4, 2.9), 0.12, 0.34, "white")
            bar(b, o, n, t, (-1.95, 5.5), (1.95, 5.5), 0.14, 0.4, "white")
        open_porch(b, (x, s * 13.6), 5.8, 8.7, 1.65, 11.2, 16.0, 2.1)


# ------------------------------------------------------------------------------------------------ bell tower
def bell_tower(b, d):
    c = (22.6, -15.6)
    x, y = c
    box(b, x - 3.8, y - 3.8, x + 3.8, y + 3.8, 0.0, 11.4, IX["white"])
    for ang, ox, oy in ((0, 3.8, 0), (180, -3.8, 0), (90, 0, 3.8), (270, 0, -3.8)):
        o, n, t = frame((x + ox, y + oy, 0), ang)
        for s in (-1, 0, 1):
            bar(b, o, n, t, (s * 3.75, 0), (s * 3.75, 11.4), 0.02, 0.5 if s else 0.25, "pink")
        for z in (0.5, 5.6, 11.0):
            bar(b, o, n, t, (-3.9, z), (3.9, z), 0.08, 0.5, "pink")
        for s in (-1.9, 1.9):
            for z in (1.6, 7.0):
                window(b, o + t * s + V((0, 0, z)), n, t, 1.2, 2.5, 0.1, "pink", True)
                bar(b, o + t * s, n, t, (-1.0, z + 2.7), (0, z + 3.5), 0.14, 0.2, "pink")
                bar(b, o + t * s, n, t, (1.0, z + 2.7), (0, z + 3.5), 0.14, 0.2, "pink")
        for j in range(18):
            u = -3.8 + 7.6 * (j + 0.5) / 18
            face(b, [o + n * 0.55 + t * (u - 0.2) + V((0, 0, 11.55)), o + n * 0.55 + t * u + V((0, 0, 11.05)), o + n * 0.55 + t * (u + 0.2) + V((0, 0, 11.55))], "gold")
    hip(b, x, y, 8.7, 8.7, 11.5, 13.0, 6.2, 6.2, IX["roof"])
    octa(b, c, 3.15, 3.15, 12.4, 13.6, "brick")
    k = 1 / math.cos(math.radians(22.5))
    for i in range(8):
        p = pol(3.0 * k, 22.5 + 45 * i)
        prism(b, (x + p.x, y + p.y, 13.6), (x + p.x, y + p.y, 17.6), 0.52, n=10, mat=IX["brick"])
        for z in (14.4, 16.4):
            prism(b, (x + p.x, y + p.y, z), (x + p.x, y + p.y, z + 0.35), 0.66, n=10, mat=IX["white"], cap=True)
        o, n, t = frame(V((x, y, 0)) + pol(3.05, 45 * i), 45 * i)
        arch(b, o, n, t, 1.65, 16.8, 0.9, 0.12, 0.42, "white")
        arch(b, o, n, t, 2.1, 16.8, 1.2, 0.08, 0.2, "pink")
        bar(b, o, n, t, (-1.0, 14.0), (1.0, 14.0), 0.05, 0.12, "iron")
        kokoshnik(b, o + V((0, 0, 18.6)), n, t, 2.35, 1.35, 0.15, "white", False)
    lathe(b, [(0.15, 16.6), (0.55, 16.4), (0.85, 15.2), (1.15, 14.7), (0.9, 14.7)], x, y, 16, IX["bronze"])
    octa(b, c, 3.15, 3.15, 17.6, 18.6, "brick")
    cornice(b, c, 3.15, 18.3, "white", 0.3, corbels=False)
    octa(b, c, 3.2, 0.55, 19.0, 31.4, "bellroof")
    for i in range(8):
        a = 22.5 + 45 * i
        pf.beam(b, pol(3.2 * k, a) + V((x, y, 19.0)), pol(0.55 * k, a) + V((x, y, 31.4)), 0.2, mat=IX["cream"])
        for row, f in enumerate((0.10, 0.34, 0.58)):                       # three rows of little gabled windows
            if row % 2 != i % 2 and row == 2:
                continue
            ap = 3.2 + (0.55 - 3.2) * f
            o, n, t = frame(V((x, y, 19.0 + 12.4 * f)) + pol(ap, 45 * i), 45 * i)
            s = 1.0 - row * 0.2
            slab(b, o, n, t, [(-0.5 * s, 0), (0.5 * s, 0), (0.5 * s, 0.85 * s), (0, 1.5 * s), (-0.5 * s, 0.85 * s)], -0.3, 0.16, "brick")
            slab(b, o, n, t, [(-0.22 * s, 0.12), (0.22 * s, 0.12), (0.22 * s, 0.7 * s), (0, 0.9 * s), (-0.22 * s, 0.7 * s)], 0.16, 0.2, "dark")
            bar(b, o, n, t, (-0.6 * s, 0.8 * s), (0, 1.6 * s), 0.18, 0.12, "white")
            bar(b, o, n, t, (0.6 * s, 0.8 * s), (0, 1.6 * s), 0.18, 0.12, "white")
    drum(d, c, 0.55, 31.2, 32.6, 4, (0.4,), 0.6)
    dome_ribs(d, c, 32.6, 1.15, 2.1, ["d_dkgreen"], 12, 0.0, 0.08, 4, 12)
    topping(d, c, 32.6, 1.15, 2.1, 37.0)


# ------------------------------------------------------------------------------------------------ Spasskaya Tower
def merlon(bm, p, t, n, w, h, m):
    """A Kremlin swallowtail merlon standing at p, running along t, thickness along n."""
    d = n * 0.36
    pts = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (w * 0.18, h), (0, h * 0.62), (-w * 0.18, h), (-w / 2, h)]
    A = [p + t * a + V((0, 0, c)) - d for a, c in pts]
    B = [p + t * a + V((0, 0, c)) + d for a, c in pts]
    face(bm, B, m)
    face(bm, A[::-1], m)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        face(bm, [A[i], A[j], B[j], B[i]], m)


def pinnacle(bm, x, y, z, h, r=0.5):
    box(bm, x - r * .7, y - r * .7, x + r * .7, y + r * .7, z, z + h * 0.35, IX["white"])
    lathe(bm, [(r, z + h * 0.35), (r * .8, z + h * 0.45), (0.05, z + h * 0.92)], x, y, 8, IX["white"], False)
    dome(bm, x, y, z + h * 0.9, 0.16, n=6, k=3, mat=IX["gold"])


SIDES = ((0, 1, 0), (90, 0, 1), (180, -1, 0), (270, 0, -1))


def spasskaya():
    b = bmesh.new()
    h0 = 7.2
    box(b, -h0, -h0, h0, h0, -0.3, 27.0, IX["krem"])
    for ang, ux, uy in SIDES:
        o, n, t = frame((ux * h0, uy * h0, 0), ang)
        for s in (-6.9, 6.9):
            bar(b, o, n, t, (s, 0), (s, 27.0), 0.06, 0.6, "krem")
        for z in (12.0, 21.5):
            bar(b, o, n, t, (-7.3, z), (7.3, z), 0.16, 0.35, "white")
        for s in (-3.2, 0, 3.2):
            window(b, o + t * s + V((0, 0, 22.6)), n, t, 1.2, 3.2, 0.1)
        # the white Gothic frieze
        bar(b, o, n, t, (-7.5, 27.1), (7.5, 27.1), 0.25, 0.7, "white")
        for i in range(7):
            x = -6.0 + 2.0 * i
            slab(b, o + t * x, n, t, [(-0.72, 27.5), (0.72, 27.5), (0.72, 29.4), (0, 30.5), (-0.72, 29.4)], -0.2, 0.06, "brick2")
            for s in (-0.85, 0.85):
                bar(b, o + t * x, n, t, (s, 27.4), (s, 30.0), 0.14, 0.24, "white")
            bar(b, o + t * x, n, t, (-0.85, 29.5), (0, 30.9), 0.14, 0.24, "white")
            bar(b, o + t * x, n, t, (0.85, 29.5), (0, 30.9), 0.14, 0.24, "white")
        bar(b, o, n, t, (-7.5, 31.3), (7.5, 31.3), 0.2, 0.5, "white")
        for x in (-2.4, 2.4):
            p = o + t * x
            pinnacle(b, p.x, p.y, 31.5, 3.4, 0.42)
    box(b, -6.9, -6.9, 6.9, 6.9, 27.0, 31.6, IX["krem"])
    for sx in (-7.1, 7.1):
        for sy in (-7.1, 7.1):
            pinnacle(b, sx, sy, 31.4, 6.4, 0.8)
    # clock stage
    h1 = 4.9
    box(b, -h1, -h1, h1, h1, 31.5, 43.4, IX["krem"])
    hip(b, 0, 0, 13.6, 13.6, 31.5, 32.8, 10.0, 10.0, IX["roof"])
    for ang, ux, uy in SIDES:
        o, n, t = frame((ux * h1, uy * h1, 0), ang)
        for s in (-4.75, 4.75):
            bar(b, o, n, t, (s, 31.5), (s, 43.4), 0.1, 0.6, "white")
        bar(b, o, n, t, (-5.1, 43.3), (5.1, 43.3), 0.25, 0.5, "white")
        bar(b, o, n, t, (-5.0, 34.6), (5.0, 34.6), 0.15, 0.4, "white")
        bar(b, o, n, t, (-4.6, 40.4), (0, 43.6), 0.22, 0.4, "white")
        bar(b, o, n, t, (4.6, 40.4), (0, 43.6), 0.22, 0.4, "white")
    for sx in (-4.9, 4.9):
        for sy in (-4.9, 4.9):
            pinnacle(b, sx, sy, 43.4, 4.0, 0.6)
    # belfry
    octa(b, (0, 0), 4.0, 4.0, 43.4, 45.2, "krem")
    cornice(b, (0, 0), 4.0, 44.6, "white", 0.35, corbels=False)
    k = 1 / math.cos(math.radians(22.5))
    for i in range(8):
        p = pol(3.6 * k, 22.5 + 45 * i)
        prism(b, (p.x, p.y, 45.0), (p.x, p.y, 49.4), 0.42, n=8, mat=IX["white"])
        pinnacle(b, p.x * 1.1, p.y * 1.1, 49.9, 3.0, 0.38)
        o, n, t = frame(pol(3.65, 45 * i), 45 * i)
        arch(b, o, n, t, 2.25, 48.4, 1.25, 0.05, 0.42, "white")
        slab(b, o, n, t, [(-1.3, 49.9), (1.3, 49.9), (0, 51.4)], -0.3, 0.05, "roof")
    octa(b, (0, 0), 1.6, 1.6, 45.0, 50.0, "brick2")
    octa(b, (0, 0), 3.7, 3.7, 49.6, 50.4, "krem")
    cornice(b, (0, 0), 3.6, 50.1, "white", 0.3, corbels=False)
    # the green tiled spire and the star
    octa(b, (0, 0), 3.25, 0.4, 50.7, 66.8, "roof")
    for i in range(8):
        a = 22.5 + 45 * i
        p0, p1 = pol(3.25 * k, a) + V((0, 0, 50.7)), pol(0.4 * k, a) + V((0, 0, 66.8))
        pf.beam(b, p0, p1, 0.18, mat=IX["cream"])
        for j in range(1, 7):
            o, n, t = frame(pol(3.25 + (0.4 - 3.25) * j / 8, 45 * i) + V((0, 0, 50.7 + 16.1 * j / 8)), 45 * i)
            s = 0.34 - j * 0.03
            slab(b, o, n, t, [(-s, 0), (0, -s), (s, 0), (0, s)], -0.1, 0.06, "cream" if j % 2 else "gold")
    lathe(b, [(0.45, 66.6), (0.6, 67.0), (0.25, 67.5), (0.35, 68.0)], 0, 0, 10, IX["gold"])
    zc, Ro = 69.4, 1.6
    pts = [((Ro if i % 2 == 0 else Ro * 0.42) * math.sin(math.pi * i / 5), zc + (Ro if i % 2 == 0 else Ro * 0.42) * math.cos(math.pi * i / 5)) for i in range(10)]
    for sgn in (-1, 1):
        for i in range(10):
            j = (i + 1) % 10
            q = [V((0.34 * sgn, 0, zc)), V((0, pts[i][0], pts[i][1])), V((0, pts[j][0], pts[j][1]))]
            face(b, q if sgn < 0 else q[::-1], "star")
    for i in range(10):
        j = (i + 1) % 10
        pf.beam(b, V((0, pts[i][0], pts[i][1])), V((0, pts[j][0], pts[j][1])), 0.14, mat=IX["gold"])
    # the gate house in front, toward the square, and its doorway
    box(b, h0, -6.0, h0 + 7.0, 6.0, -0.3, 17.5, IX["krem"])
    bar(b, V((h0 + 7.0, 0, 0)), V((1, 0, 0)), V((0, 1, 0)), (-6.1, 16.6), (6.1, 16.6), 0.1, 0.4, "white")
    o, n, t = frame((h0 + 7.0, 0, 0), 0)
    for s in (-1, 1):
        slab(b, o + t * (s * 4.4), n, t, [(-1.6, 0), (1.6, 0), (1.6, 4.6), (-1.6, 4.6)], 0.0, 0.25, "white")
    slab(b, o, n, t, [(2.4, 0)] + [(x, 5.2 + z) for x, z in arc(4.8, 2.6, 10)] + [(-2.4, 0)], 0.0, 0.08, "dark")
    arch(b, o, n, t, 5.2, 5.2, 2.8, 0.2, 0.5, "white")
    slab(b, o, n, t, [(-1.0, 10.0), (1.0, 10.0), (1.0, 12.6), (-1.0, 12.6)], 0.0, 0.18, "white")
    slab(b, o, n, t, [(-0.65, 10.35), (0.65, 10.35), (0.65, 12.25), (-0.65, 12.25)], 0.18, 0.22, "gold")
    for i in range(5):
        y = -5.2 + 2.6 * i
        merlon(b, V((h0 + 6.6, y, 17.5)), V((0, 1, 0)), V((1, 0, 0)), 1.5, 2.1, "krem")
    for x in (h0 + 1.6, h0 + 4.2):
        for s in (-5.6, 5.6):
            merlon(b, V((x, s, 17.5)), V((1, 0, 0)), V((0, 1, 0)), 1.5, 2.1, "krem")
    done("sp_tower", b, M, SPB, SP)
    # four dials with hands that tell Moscow time
    turn = math.radians(-SPB)
    rot = lambda v: V((v[0] * math.cos(turn) - v[1] * math.sin(turn), v[0] * math.sin(turn) + v[1] * math.cos(turn), v[2]))
    R = 3.06
    zd = 38.9
    for idx, (ang, ux, uy) in enumerate(SIDES):
        d = bmesh.new()
        n = pol(1, ang)
        t = V((-n.y, n.x, 0))
        o = n * (h1 + 0.28) + V((0, 0, zd))
        circ = lambda r, k=40: [(r * math.sin(TAU * i / k), r * math.cos(TAU * i / k)) for i in range(k)][::-1]
        slab(d, o, n, t, circ(R + 0.3), -0.3, 0.0, "gold")
        slab(d, o, n, t, circ(R), 0.0, 0.06, "dial")
        for r in (R * 0.97, R * 0.66):
            P = circ(r, 40)
            for p, q in zip(P, P[1:] + P[:1]):
                bar(d, o, n, t, p, q, 0.08, 0.07, "gold")
        for h in range(12):
            a = TAU * h / 12
            u = V((math.sin(a), math.cos(a)))
            for off in ((-0.14, 0.14) if h % 3 else (-0.24, 0, 0.24)):
                s = V((math.cos(a), -math.sin(a))) * off
                bar(d, o, n, t, tuple(u * R * 0.70 + s), tuple(u * R * 0.93 + s), 0.09, 0.09, "gold")
        done("sp_dial%d" % idx, d, M, SPB, SP)
        hands = []
        for nm, ln, wd, off in (("hour", R * 0.62, 0.28, 0.16), ("minute", R * 0.92, 0.18, 0.24)):
            hb = bmesh.new()
            slab(hb, o + n * off, n, t, [(-wd, -0.6), (wd, -0.6), (wd * .6, ln * 0.8), (0, ln), (-wd * .6, ln * 0.8)], -0.02, 0.03, "gold")
            hands.append(done("sp_hand_%s%d" % (nm, idx), hb, M, SPB, SP))
        centre = rot(o + n * 0.25) + V((SP[0], SP[1], 0))
        pf.clock(hands[0], hands[1], tuple(centre), tuple(rot(n)), step=60.0)


# ------------------------------------------------------------------------------------------------ the square and its edges
def kremlin_merlons(mp_data):
    b = bmesh.new()
    for bl in WALLS:
        P = [V((p[0], p[1], 0)) for p in bl["p"]]
        h = float(bl.get("h") or 9.0)
        area = sum(P[i].x * P[(i + 1) % len(P)].y - P[(i + 1) % len(P)].x * P[i].y for i in range(len(P)))
        if area < 0:
            P = P[::-1]
        if (P[0] - P[-1]).length < 0.01:
            P = P[:-1]
        pf.extrude(b, [(p.x, p.y) for p in P], 0.0, h, IX["krem"])
        carry = 1.2
        for i in range(len(P)):
            a, c = P[i], P[(i + 1) % len(P)]
            L = (c - a).length
            if L < 1e-3:
                continue
            t = (c - a) / L
            inward = V((-t.y, t.x, 0))
            while carry < L:
                p = a + t * carry + inward * 0.38 + V((0, 0, h - 0.05))
                if math.hypot(p.x - SP[0], p.y - SP[1]) > 12.5 and math.hypot(p.x, p.y) < 760:
                    merlon(b, p, t, inward, 1.25, 1.9, "krem")
                carry += 2.35
            carry -= L
    done("kr_merlons", b, M)


def gum_roofs(mp_data):
    """GUM's three glass barrel roofs along its long axis, and two tent-roofed towers over the middle of its front."""
    g = next((bl for bl in mp_data["buildings"] if "ГУМ" in (bl.get("name") or "")), None)
    if not g:
        return
    P = g["p"]
    best = None
    for deg in range(0, 180):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        u = [x * c + y * s for x, y in P]
        v = [-x * s + y * c for x, y in P]
        ar = (max(u) - min(u)) * (max(v) - min(v))
        if best is None or ar < best[0]:
            best = (ar, deg, min(u), max(u), min(v), max(v))
    _, deg, u0, u1, v0, v1 = best
    if u1 - u0 < v1 - v0:                                                  # make u the long side
        deg, u0, u1, v0, v1 = deg + 90, v0, v1, -u1, -u0
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    W = lambda u, v, z: V((u * c - v * s, u * s + v * c, z))
    mu, mv = (u0 + u1) / 2, (v0 + v1) / 2
    zr = 19.8
    front = -1 if (W(mu, v0, 0) - V((-150, 150, 0))).length < (W(mu, v1, 0) - V((-150, 150, 0))).length else 1
    b = bmesh.new()
    wid = v1 - v0
    for lane in (-0.27, 0.0, 0.27):
        vv = mv + lane * wid
        r = 5.6
        a, e = u0 + 11, u1 - 11
        seg = 12
        prof = [(r * math.cos(math.pi * i / seg), r * 0.72 * math.sin(math.pi * i / seg)) for i in range(seg + 1)]
        for i in range(seg):
            face(b, [W(a, vv + prof[i][0], zr + prof[i][1]), W(a, vv + prof[i + 1][0], zr + prof[i + 1][1]), W(e, vv + prof[i + 1][0], zr + prof[i + 1][1]), W(e, vv + prof[i][0], zr + prof[i][1])], "gumroof")
        for end in (a, e):
            face(b, [W(end, vv + x, zr + z) for x, z in prof], "gumroof")
        nb = int((e - a) / 5.0)
        for j in range(nb + 1):
            u = a + (e - a) * j / nb
            for i in range(seg):
                pf.beam(b, W(u, vv + prof[i][0], zr + prof[i][1] + 0.08), W(u, vv + prof[i + 1][0], zr + prof[i + 1][1] + 0.08), 0.22, mat=IX["gumrib"])
    vf = (v0 + 5.0) if front < 0 else (v1 - 5.0)
    for du, h in ((-9, 14.0), (9, 14.0), (u0 - mu + 9, 8.0), (u1 - mu - 9, 8.0)):
        cu = mu + du
        ring_ = lambda hw, z: [W(cu - hw, vf - hw, z), W(cu + hw, vf - hw, z), W(cu + hw, vf + hw, z), W(cu - hw, vf + hw, z)]
        loft(b, [ring_(4.2, 0.0), ring_(4.2, 24.0)], IX["cream"])
        loft(b, [ring_(4.7, 24.0), ring_(0.4, 24.0 + h)], IX["roof"])
        pf.beam(b, W(cu, vf, 23.5 + h), W(cu, vf, 26.5 + h), 0.25, mat=IX["gold"])
    done("gum_roofs", b, M)


def gum_bulbs(mp_data):
    g = next((bl for bl in mp_data["buildings"] if "ГУМ" in (bl.get("name") or "")), None)
    if not g:
        return
    b = bmesh.new()
    P = [V((p[0], p[1], 0)) for p in g["p"]]
    mid = V((sum(p.x for p in P) / len(P), sum(p.y for p in P) / len(P), 0))
    for z in (9.0, 19.1):
        for a, c in zip(P, P[1:] + P[:1]):
            L = (c - a).length
            if L < 0.2:
                continue
            pf.beam(b, a + (a - mid).normalized() * 0.45 + V((0, 0, z)), c + (c - mid).normalized() * 0.45 + V((0, 0, z)), 0.16, mat=IX["bulb"])
    done("gum_bulbs", b, M)


SQUARE = [(-300, 268), (-214, 345), (-150, 330), (-40, 215), (28, 150), (36, 92), (18, 46), (34, 22), (44, -32), (22, -62), (2, -66), (-22, -108), (-34, -188),
          (-66, -192), (-78, -110), (-94, -44), (-88, 2), (-96, 34), (-140, 84), (-196, 158), (-250, 228)]


def ground(mp_data):
    b = bmesh.new()
    pf.fill(b, SQUARE, 0.07, IX["cobble"])
    # the painted lines of the square, which run beside GUM
    a, e = V((-232, 250, 0.09)), V((-48, 62, 0.09))
    side = V((188, 184, 0)).normalized()
    for off, w in ((-26.0, 0.22), (-14.0, 0.22), (14.0, 0.22), (26.0, 0.22)):
        pf.beam(b, a + side * off, e + side * off, w, 0.02, mat=IX["greyst"])
    # the low granite wall and iron railing round the south and east sides of the cathedral
    for i in range(70):
        a = math.radians(-135 + 165 * i / 70.0)
        a2 = math.radians(-135 + 165 * (i + 1) / 70.0)
        p = V((CW[0] + 35 * math.cos(a), CW[1] + 35 * math.sin(a), 0))
        q = V((CW[0] + 35 * math.cos(a2), CW[1] + 35 * math.sin(a2), 0))
        pf.beam(b, p + V((0, 0, 0.45)), q + V((0, 0, 0.45)), 0.7, 0.9, mat=IX["greyst"])
        pf.beam(b, p + V((0, 0, 1.9)), q + V((0, 0, 1.9)), 0.08, mat=IX["iron"])
        for f in (0.0, 0.25, 0.5, 0.75):
            r = p.lerp(q, f)
            pf.beam(b, r + V((0, 0, 0.9)), r + V((0, 0, 1.95 if f else 2.2)), 0.07 if f else 0.22, mat=IX["iron"])
    done("sq_ground", b, M)


def in_poly(x, y, P):
    inside = False
    for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside


def setts(outline):
    """Paving stones round the cathedral, where a camera can come close: real stones in three tones on dark joints."""
    rng = random.Random(7)
    b = bmesh.new()
    u = V((-184.0, 188.0, 0)).normalized()                       # the rows run with the square
    v = V((-u.y, u.x, 0))
    step_u, step_v, reach = 0.62, 0.38, 84.0
    n, m = int(reach / step_u) + 1, int(reach / step_v) + 1
    gal = [(p[0], p[1]) for p in outline]

    def open_ground(p):
        return (math.hypot(p.x - CW[0], p.y - CW[1]) < reach and in_poly(p.x, p.y, SQUARE)
                and math.hypot(p.x - SP[0], p.y - SP[1]) > 14.0 and not in_poly(p.x, p.y, gal))
    c0 = V((CW[0], CW[1], 0))
    for j in range(-m, m + 1):
        for i in range(-n, n + 1):
            c = c0 + u * (step_u * (i + 0.5 * (j % 2))) + v * (step_v * j)
            if not open_ground(c):
                continue
            k = rng.random()
            mat = IX["sett_a" if k < 0.45 else "sett_b" if k < 0.8 else "sett_c"]
            hu, hv = u * (0.28 + rng.uniform(-0.015, 0.01)), v * (0.16 + rng.uniform(-0.01, 0.006))
            face_ = [b.verts.new((q.x, q.y, 0.085)) for q in (c - hu - hv, c + hu - hv, c + hu + hv, c - hu + hv)]
            f = b.faces.new(face_)
            f.material_index = mat
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
    done("sq_setts", b, M)


def visitors():
    """People on the square: slow walks and small groups standing to look."""
    for pts, n in (([(-62, 30), (-58, -34)], 14), ([(-46, 40), (-14, 47), (16, 44)], 12), ([(-78, 6), (-120, 70), (-170, 150)], 40),
                   ([(-50, 62), (-110, 130), (-190, 240)], 36), ([(-70, 44), (-46, 12), (-44, -16)], 10), ([(-92, 30), (-40, 96), (-8, 140)], 24)):
        pf.walk([(x, y, 0.1) for x, y in pts], n, 6.0)
    rng = random.Random(11)
    for gx, gy in ((-44, 14), (-58, 2), (-52, 26), (-68, -16), (-36, 44), (-80, 40), (-96, 80), (-62, 58)):
        for _ in range(rng.randrange(2, 6)):
            x, y = gx + rng.uniform(-2.2, 2.2), gy + rng.uniform(-2.2, 2.2)
            pf.stand(x, y, 0.1, math.degrees(math.atan2(CW[0] - x, CW[1] - y)) % 360.0)


# ------------------------------------------------------------------------------------------------ build
def build(mp):
    materials()
    data = json.load(open(os.path.join(HERE, "map", "osm.json")))
    outline = next(bl["p"] for bl in data["buildings"] if bl.get("part") and abs(float(bl.get("h") or 0) - 11.8) < 0.01 and abs(float(bl.get("minh") or 0) - 11.0) < 0.01
                   and math.hypot(bl["p"][0][0], bl["p"][0][1]) < 40)
    b, d = bmesh.new(), bmesh.new()
    chapels(b, d)
    st_basil(b, d)
    porches(b)
    bell_tower(b, d)
    done("sb_church", b, M, BEAR, CW)
    done("sb_domes", d, M, BEAR, CW)
    w = bmesh.new()
    gallery(w, outline)
    done("sb_gallery", w, M)
    spasskaya()
    kremlin_merlons(data)
    kremlin_tents()
    gum_roofs(data)
    ground(data)
    setts(outline)
    visitors()
    for i in range(14):
        a = TAU * i / 14
        pf.glow(CW[0] + 29 * math.cos(a), CW[1] + 29 * math.sin(a), 0.0, 3.0, 1.2)
    gum_bulbs(data)
    return {"height": 71.0}
