"""Elizabeth Tower ("Big Ben"), Palace of Westminster, London. Figures and photo notes in RESEARCH.md.

Everything is real geometry (it must show in the web viewer): panelled limestone shaft, four dials with
blue rings, Roman numerals, minute ticks, hands and gilded surrounds, the belfry arcade, the two-stage iron
roof with dormers, the Ayrton lantern and the gilded finial.  Modelled on the post-2022 colour scheme
(Prussian blue dial rings and hands, regilded surrounds, St George shields), from the 2022-2025 photos.
Local frame is built on the tower's own axes and turned by ROT to the mapped footprint at the end.
"""
import math
import os
import sys
import bmesh
from mathutils import Matrix
import pf_core as pf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town                      # the streets as Westminster has them (stone and brick, sash windows); see town.py
town.install()

KEEP_OUT = [(0.0, 0.0, 14.0)]
ROT = math.radians(-6.0)      # mapped footprint of the tower (OSM parts) is turned 6 deg clockwise of the grid
HEIGHT = 96.0
DIAL_Z = 54.9                 # centre of the dials above ground (Wikipedia / Parliament)
DIAL_R = 3.35                 # blue ring outer radius; with the gilt rim the dial is 6.9 m (22.5 ft, Wikipedia)

# material slots
STONE, STONE_D, GOLD, IRON, GLASS, BLUE, RED, VOID, GREEN, WHITE, LAMP = range(11)


def _mats():
    m = [
        pf.simple_mat("et_anston", (0.50, 0.355, 0.20), 0.82),          # sand-coloured Anston limestone, warm in sun
        pf.simple_mat("et_stone_shade", (0.33, 0.225, 0.125), 0.86),    # recessed panels
        pf.simple_mat("et_gilt", (0.82, 0.52, 0.09), 0.34, 0.55),       # regilded ironwork
        pf.simple_mat("et_roof_iron", (0.085, 0.09, 0.10), 0.5, 0.35),  # dark cast-iron roof plates
        pf.simple_mat("et_dial_glass", (0.80, 0.82, 0.80), 0.25),       # opal glass
        pf.simple_mat("et_prussian", (0.004, 0.022, 0.075), 0.45, 0.2), # Prussian blue (dial ring, hands)
        pf.simple_mat("et_red", (0.52, 0.012, 0.012), 0.5),             # cross of St George
        pf.simple_mat("et_void", (0.012, 0.011, 0.012), 0.9),           # belfry / window openings
        pf.simple_mat("et_green", (0.025, 0.20, 0.06), 0.5),            # heraldic shields
        pf.simple_mat("et_white", (0.82, 0.80, 0.76), 0.5),
        pf.simple_mat("et_lamp", (0.9, 0.78, 0.5), 0.4),                # Ayrton lantern glass
    ]
    # night: dials glow white, belfry and lantern warm; the page fades these in after dusk
    pf.viewer_emission(m[GLASS], (1.0, 0.92, 0.75), 0.85)      # lit, not blown out: the hands must read against it
    pf.viewer_emission(m[LAMP], (1.0, 0.85, 0.55), 3.0)
    pf.viewer_emission(m[VOID], (1.0, 0.72, 0.30), 0.0)
    pf.viewer_emission(m[GOLD], (1.0, 0.62, 0.2), 0.10)
    pf.viewer_emission(m[STONE], (1.0, 0.72, 0.38), 0.17)
    pf.viewer_emission(m[STONE_D], (1.0, 0.70, 0.35), 0.12)
    if pf.tod() == "night":
        pf.add_emission(m[GLASS], (1.0, 0.90, 0.70), 2.2)
        pf.add_emission(m[LAMP], (1.0, 0.80, 0.45), 8.0)
        pf.add_emission(m[GOLD], (1.0, 0.6, 0.2), 0.25)
        pf.add_emission(m[STONE], (1.0, 0.7, 0.35), 0.35)
        pf.add_emission(m[STONE_D], (1.0, 0.7, 0.35), 0.2)
    return m


class Frame:
    """Face-local helpers: face f has outward normal at 90 + 90 f degrees; s along the face, d outward, z up."""

    def __init__(self, bm):
        self.bm = bm

    @staticmethod
    def pos(f, s, d, half):
        a = math.radians(90 + 90 * f)
        n = (math.cos(a), math.sin(a))
        t = (math.cos(a - math.pi / 2), math.sin(a - math.pi / 2))
        r = half + d
        return n[0] * r + t[0] * s, n[1] * r + t[1] * s

    def box(self, f, s0, s1, d0, d1, z0, z1, half, mat):
        x, y = self.pos(f, (s0 + s1) / 2, (d0 + d1) / 2, half)
        pf.cube(self.bm, (x, y, (z0 + z1) / 2), (s1 - s0, d1 - d0, z1 - z0),
                rotz=math.radians(90 + 90 * f - 90), mat=mat)

    def tri_head(self, f, s, w, d0, d1, z, hgt, half, mat):
        """Triangular (pointed arch / gable) prism on a face: base width w at z, apex z+hgt."""
        pts = []
        for (ss, zz) in ((s - w / 2, z), (s + w / 2, z), (s, z + hgt)):
            for d in (d0, d1):
                x, y = self.pos(f, ss, d, half)
                pts.append(self.bm.verts.new((x, y, zz)))
        a0, a1, b0, b1, c0, c1 = pts
        F = self.bm.faces.new
        for fc in ((a0, b0, c0), (b1, a1, c1)):
            F(fc).material_index = mat
        for fc in ((a0, a1, b1, b0), (b0, b1, c1, c0), (c0, c1, a1, a0)):
            F(fc).material_index = mat

    def disc(self, f, cx_s, cz, r, d0, d1, half, mat, seg=48, ring_in=None):
        """Round plate in the face plane (axis along the normal), optional hole radius ring_in."""
        bm = self.bm
        def ring(rr, d):
            out = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                x, y = self.pos(f, cx_s + rr * math.cos(a), d, half)
                out.append(bm.verts.new((x, y, cz + rr * math.sin(a))))
            return out
        o0, o1 = ring(r, d0), ring(r, d1)
        self.last = o1
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((o0[i], o0[j], o1[j], o1[i])).material_index = mat
        if ring_in:
            i0, i1 = ring(ring_in, d0), ring(ring_in, d1)
            for i in range(seg):
                j = (i + 1) % seg
                bm.faces.new((o1[i], o1[j], i1[j], i1[i])).material_index = mat
                bm.faces.new((i0[j], i0[i], i1[i], i1[j])).material_index = mat
                bm.faces.new((i0[i], i0[j], o0[j], o0[i])).material_index = mat
        else:
            bm.faces.new(o1).material_index = mat
            bm.faces.new(o0[::-1]).material_index = mat

    def bar(self, f, p0, p1, d0, d1, w, half, mat):
        """A flat stroke in the face plane from (s,z) p0 to p1, thickness w, from d0 to d1 outward."""
        (s0, z0), (s1, z1) = p0, p1
        L = math.hypot(s1 - s0, z1 - z0)
        if L < 1e-6:
            return
        ang = math.atan2(z1 - z0, s1 - s0)
        us, uz = math.cos(ang), math.sin(ang)
        ns, nz = -uz * w / 2, us * w / 2
        bm = self.bm
        v = []
        for (ss, zz) in ((s0 + ns, z0 + nz), (s1 + ns, z1 + nz), (s1 - ns, z1 - nz), (s0 - ns, z0 - nz)):
            for d in (d0, d1):
                x, y = self.pos(f, ss, d, half)
                v.append(bm.verts.new((x, y, zz)))
        a0, a1, b0, b1, c0, c1, e0, e1 = v
        F = bm.faces.new
        for fc in ((a1, b1, c1, e1), (e0, c0, b0, a0), (a0, b0, b1, a1), (b0, c0, c1, b1), (c0, e0, e1, c1), (e0, a0, a1, e1)):
            F(fc).material_index = mat


def frustum(bm, z0, z1, h0, h1, mat, cap=True):
    """Square hip roof (truncated pyramid) from half-width h0 at z0 to h1 at z1 (h1 = 0: point)."""
    lo = [bm.verts.new((x * h0, y * h0, z0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if h1 > 1e-6:
        hi = [bm.verts.new((x * h1, y * h1, z1)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = mat
        if cap:
            bm.faces.new(hi[::-1]).material_index = mat
    else:
        tip = bm.verts.new((0, 0, z1))
        for i in range(4):
            bm.faces.new((lo[i], lo[(i + 1) % 4], tip)).material_index = mat
    bm.faces.new(lo[::-1]).material_index = mat


# Roman numerals from strokes: each numeral is a list of (s0, z0, s1, z1) in a 1 x 1.6 box centred at 0
def _numeral_strokes(txt):
    H = 0.8
    def I(x): return [(x, -H, x, H)]
    def V(x): return [(x - .4, H, x, -H), (x + .4, H, x, -H)]
    def X(x): return [(x - .4, H, x + .4, -H), (x + .4, H, x - .4, -H)]
    glyph = {"I": (I, .22), "V": (V, .95), "X": (X, .95)}
    widths = [glyph[c][1] for c in txt]
    gap = .12
    total = sum(widths) + gap * (len(txt) - 1)
    out, x = [], -total / 2
    for c, w in zip(txt, widths):
        out += glyph[c][0](x + w / 2)
        x += w + gap
    return out


# The hands' outlines as the 2022 restoration painted them (refs/cc_19, cc_22): (x to the viewer's right, z up) in
# metres from the hub, pointing to 12; right half only, mirrored. Sizes scaled to this model's dial: the minute hand
# reaches the minute ring, the hour hand the foot of the numerals.
MINUTE_HAND = [(0.0, -1.02), (.07, -.98), (.11, -.86), (.21, -.80), (.20, -.68), (.10, -.64), (.17, -.54), (.13, -.44),
               (.055, -.38), (.075, 0.0), (.085, .30), (.04, 2.70), (.0, 2.88)]
HOUR_HAND = [(0.0, -.84), (.08, -.78), (.07, -.68), (.19, -.66), (.20, -.52), (.09, -.50), (.055, -.40), (.085, 0.0),
             (.07, 1.02), (.11, 1.08), (.25, 1.17), (.14, 1.27), (.31, 1.37), (.22, 1.46), (.08, 1.46), (.06, 1.58), (0.0, 1.78)]


def _hand(name, f, half_outline, d0, d1, mats):
    """One hand as a flat plate d0..d1 out from face f, pointing to 12."""
    pts = half_outline + [(-x, z) for x, z in reversed(half_outline[1:-1])]
    bm = bmesh.new()
    lo = [bm.verts.new((*Frame.pos(f, -x, d0, 5.7), DIAL_Z + z)) for x, z in pts]      # +s is the viewer's left
    hi = [bm.verts.new((*Frame.pos(f, -x, d1, 5.7), DIAL_Z + z)) for x, z in pts]
    faces = [bm.faces.new(lo), bm.faces.new(hi)]
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
    for fc in faces:
        fc.material_index = BLUE
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return pf.mesh_obj(name, _finish(bm), mats)


NUMERALS = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]


# Block capitals on a 2 x 4 grid for the gilt inscription under each dial: strokes as "x0y0x1y1"
CAPS_STROKES = {
    "D": "0004 0414 1423 2321 2110 1000", "O": "0004 0424 2420 2000", "M": "0004 0412 1224 2420", "I": "1014",
    "N": "0004 0420 2024", "E": "0004 0424 0212 0020", "S": "2404 0402 0222 2220 2000", "A": "0014 1420 0121",
    "L": "0400 0020", "V": "0410 1024", "F": "0004 0424 0212", "C": "2404 0400 0020", "R": "0004 0424 2422 2202 0220",
    "G": "2404 0400 0020 2022 2212", "T": "0424 1410", "P": "0004 0424 2422 2202", "C.": ""}
MOTTO = "DOMINE SALVAM FAC REGINAM NOSTRAM VICTORIAM PRIMAM"


def _motto(F, f, half, width, z, hgt):
    """The Latin line, block capitals (the real one is blackletter), laid out as seen: the frame's +s is the viewer's left."""
    step = width / len(MOTTO)
    for i, ch in enumerate(MOTTO):
        x = -width / 2 + i * step
        for st in CAPS_STROKES.get(ch, "").split():
            x0, y0, x1, y1 = (int(v) for v in st)
            F.bar(f, (-(x + x0 * step * .36), z + y0 * hgt / 4), (-(x + x1 * step * .36), z + y1 * hgt / 4), .36, .39, .028, half, GOLD)


def _spandrels(F, f, half):
    """Gilt tracery on the dark ground between the dial and its square frame: a large quatrefoil roundel in each corner,
    smaller circles running out along both sides, and an inner gilt line (refs/cc_05, cc_22; pattern simplified)."""
    def ring(s, dz, r, w=.055):
        F.disc(f, s, DIAL_Z + dz, r, .30, .36, half, GOLD, seg=10, ring_in=r - w)
    for sx in (-1, 1):
        for sz in (-1, 1):
            ring(sx * 3.12, sz * 3.12, .58, .08)
            for dx, dz in ((.23, 0), (-.23, 0), (0, .23), (0, -.23)):
                ring(sx * 3.12 + dx, sz * 3.12 + dz, .23)
            F.disc(f, sx * 3.12, DIAL_Z + sz * 3.12, .15, .30, .42, half, GOLD, seg=10)
            for a, b, r in ((3.58, 1.95, .28), (3.72, 1.22, .18), (3.64, 2.52, .17)):
                for s, dz in ((a, b), (b, a)):
                    ring(sx * s, sz * dz, r)
    for k in (-1, 1):                                                   # the inner line round the square
        F.box(f, -3.93, 3.93, .30, .34, DIAL_Z + k * 3.86 - .03, DIAL_Z + k * 3.86 + .03, half, GOLD)
        F.box(f, k * 3.86 - .03, k * 3.86 + .03, .30, .34, DIAL_Z - 3.83, DIAL_Z + 3.83, half, GOLD)


def build(mp):
    mats = _mats()
    measures = {}

    # ---------------------------------------------------------------- shaft
    bm = bmesh.new()
    F = Frame(bm)
    HALF = 5.7          # core half width (11.4 m); buttresses and pilasters reach 6.0 (12 m)
    pf.cube(bm, (0, 0, 1.1), (12.9, 12.9, 3.2), mat=STONE_D)              # plinth, 12.9 m, -0.5 .. 2.7
    pf.cube(bm, (0, 0, 2.9), (12.5, 12.5, 0.4), mat=STONE)                 # plinth cap
    pf.cube(bm, (0, 0, 30.1), (2 * HALF, 2 * HALF, 60.4), mat=STONE)       # core, 0 .. 60.3
    for sx in (-1, 1):
        for sy in (-1, 1):
            pf.cube(bm, (sx * 5.35, sy * 5.35, 25.6), (1.3, 1.3, 50.5), mat=STONE)        # corner shafts to 50.9
            pf.cube(bm, (sx * 5.35, sy * 5.35, 51.0), (1.45, 1.45, 0.4), mat=STONE_D)     # cap course
    bay_s = [-4.075, -2.475, -.825, .825, 2.475, 4.075]
    pil_s = [-3.3, -1.65, 0.0, 1.65, 3.3]
    for f in range(4):
        for s in pil_s:                                   # pilasters between the bays
            F.box(f, s - .25, s + .25, 0, .32, 3.1, 47.2, HALF, STONE)
            F.box(f, s - .3, s + .3, 0, .4, 47.2, 47.9, HALF, STONE)      # pilaster caps
        for z, d, h in ((13.2, .5, .3), (34.0, .55, .35), (47.9, .75, .45), (50.5, .7, .45)):
            F.box(f, -5.9, 5.9, 0, d, z, z + h, HALF, STONE)                # string courses
        for s in bay_s:
            F.box(f, s - .5, s + .5, 0, .05, 3.3, 13.0, HALF, STONE_D)      # lower panels
            for z in (4.3, 7.7, 11.1):                                       # blind quatrefoil panels
                F.box(f, s - .3, s + .3, .05, .12, z, z + 2.0, HALF, STONE_D)
            for z in (14.3, 18.5, 22.7, 26.9, 31.1):                         # window slits up the shaft
                F.box(f, s - .13, s + .13, .0, .06, z, z + 3.2, HALF, VOID)
                F.tri_head(f, s, .26, .0, .06, z + 3.2, .3, HALF, VOID)
            for z in (35.2, 38.3):                                           # upper tall panels
                F.box(f, s - .4, s + .4, 0, .06, z, z + 2.6, HALF, STONE_D)
                F.box(f, s - .13, s + .13, .06, .1, z + .3, z + 2.3, HALF, VOID)
            F.box(f, s - .5, s + .5, 0, .06, 41.3, 44.6, HALF, STONE_D)      # arch-headed panel
            F.tri_head(f, s, 1.0, 0, .06, 44.6, 1.7, HALF, STONE_D)
            F.box(f, s - .14, s + .14, .06, .1, 41.8, 44.0, HALF, VOID)
            F.box(f, s - .27, s + .27, 0, .08, 48.3, 49.9, HALF, VOID)       # small windows under the clock stage
            F.tri_head(f, s, .54, 0, .08, 49.9, .5, HALF, VOID)
    measures["shaft_width"] = 2 * (5.35 + .65)

    # ------------------------------------------------------------- clock stage
    for f in range(4):
        # gilded surround: frame bars + corner roundels, then blue ring, opal face
        S, Z0, Z1 = 4.3, DIAL_Z - 4.3, DIAL_Z + 4.3
        F.box(f, -S, S, 0, .22, Z0, Z1, HALF, GOLD)
        F.box(f, -S + .35, S - .35, .22, .30, Z0 + .35, Z1 - .35, HALF, IRON)     # black ground under the gilt tracery
        for sx in (-1, 1):                                                          # gilded flanking colonnettes
            zs = [50.9, 51.5, 51.7, 54.8, 55.0, 58.1, 58.3, 59.9]           # shaft pieces between the rings, so nothing pierces
            for za, zb in zip(zs[0::2], zs[1::2]):
                F.box(f, sx * 4.75 - .16, sx * 4.75 + .16, 0, .5, za, zb, HALF, GOLD)
            for z in (51.6, 54.9, 58.2):
                F.box(f, sx * 4.75 - .26, sx * 4.75 + .26, 0, .6, z - .1, z + .1, HALF, GOLD)
        F.disc(f, 0, DIAL_Z, DIAL_R + .1, .30, .50, HALF, GOLD, seg=64, ring_in=DIAL_R - .12)
        rim = [v.co.copy() for v in F.last]
        measures['dial_diameter'] = max((a - b).length for a in rim for b in rim[:16])
        measures['dial_centre'] = sum(v.z for v in rim) / len(rim)
        F.disc(f, 0, DIAL_Z, DIAL_R - .12, .30, .62, HALF, BLUE, seg=64, ring_in=2.93)
        F.disc(f, 0, DIAL_Z, 2.93, .30, .56, HALF, GLASS, seg=64)
        _spandrels(F, f, HALF)
        # Frame's +s is the viewer's LEFT on every face, so the numerals are laid out as seen and then mirrored
        # (without this III stood on the left)
        for i in range(12):                                                         # numerals
            a = math.radians(90 - 30 * i)
            rc = 2.40
            cs, cz = rc * math.cos(a), rc * math.sin(a)
            up = (math.cos(a), math.sin(a))      # numeral's up points outward
            rt = (up[1], -up[0])
            for (a0, b0, a1, b1) in _numeral_strokes(NUMERALS[i]):
                sc = .37
                p0 = (cs + (a0 * rt[0] + b0 * up[0]) * sc, cz + (a0 * rt[1] + b0 * up[1]) * sc)
                p1 = (cs + (a1 * rt[0] + b1 * up[0]) * sc, cz + (a1 * rt[1] + b1 * up[1]) * sc)
                F.bar(f, (-p0[0], DIAL_Z + p0[1]), (-p1[0], DIAL_Z + p1[1]), .56, .62, .085, HALF, BLUE)
        for i in range(60):                                                         # minute marks
            a = math.radians(90 - 6 * i)
            r0, r1 = 2.72, 2.93 - (.0 if i % 5 else .0)
            wdt = .07 if i % 5 else .1
            F.bar(f, (r0 * math.cos(a), DIAL_Z + r0 * math.sin(a)), (r1 * math.cos(a), DIAL_Z + r1 * math.sin(a)),
                  .56, .60, wdt, HALF, BLUE)
        for i in range(24):                                                         # gilt tracery in the opal glass
            a = math.radians(15 * i + 7.5)
            F.bar(f, (.55 * math.cos(a), DIAL_Z + .55 * math.sin(a)), (1.75 * math.cos(a), DIAL_Z + 1.75 * math.sin(a)),
                  .56, .58, .03, HALF, GOLD)
        F.disc(f, 0, DIAL_Z, 1.8, .56, .58, HALF, GOLD, seg=36, ring_in=1.75)
        F.disc(f, 0, DIAL_Z, .24, .56, .84, HALF, BLUE, seg=16)                     # the hub the hands turn on
        # St George shields along the top of the clock stage
        for k in range(6):
            s = -3.6 + 1.44 * k
            F.box(f, s - .27, s + .27, 0, .12, 59.5, 60.15, HALF, WHITE)
            F.box(f, s - .04, s + .04, .12, .16, 59.5, 60.15, HALF, RED)
            F.box(f, s - .27, s + .27, .12, .16, 59.75, 59.9, HALF, RED)
        # the inscription band under the dial: black, gilt lettering, above the string course
        F.box(f, -3.95, 3.95, .22, .36, 50.98, 51.32, HALF, IRON)
        _motto(F, f, HALF, 7.6, 51.04, .22)
    # measure dial from the model itself
    dial_verts = [v.co for v in bm.verts]
    pf.MEASURES.update(measures)

    # ---------------------------------------------------------------- belfry
    BH = 5.35
    pf.cube(bm, (0, 0, 62.55), (2 * BH, 2 * BH, 4.5), mat=STONE)                    # 60.3 .. 64.8
    pf.cube(bm, (0, 0, 60.5), (12.0, 12.0, .4), mat=STONE_D)                         # clock-stage cornice
    for sx in (-1, 1):
        for sy in (-1, 1):
            pf.cube(bm, (sx * 5.2, sy * 5.2, 62.75), (1.2, 1.2, 4.1), mat=STONE)
    for f in range(4):
        for k in range(6):
            s = -3.05 + 1.22 * k
            F.box(f, s - .3, s + .3, 0, .1, 61.1, 63.8, BH, VOID)
            F.tri_head(f, s, .6, 0, .1, 63.8, .9, BH, VOID)
            F.box(f, s - .36, s - .3, 0, .22, 61.1, 64.7, BH, STONE)             # mullion-shafts between the arches
        F.box(f, -5.4, 5.4, 0, .35, 61.3, 61.6, BH, GOLD)                          # gilt belfry sill
        F.box(f, -5.6, 5.6, 0, .55, 64.8, 65.3, BH, STONE_D)                       # corbel table
        F.box(f, -5.95, 5.95, 0, .7, 65.3, 65.55, BH, GOLD)                        # gilded cresting rail
        for k in range(12):
            s = -5.5 + 1.0 * k
            F.box(f, s - .13, s + .13, .1, .45, 65.55, 66.25, BH, GOLD)           # cresting fleurons
            F.tri_head(f, s, .3, .1, .45, 66.25, .35, BH, GOLD)
        for k in range(7):
            s = -4.5 + 1.5 * k
            F.box(f, s - .2, s + .2, .5, .6, 64.95, 65.3, BH, GREEN if k % 2 else RED)   # arms / shields
    pf.mesh_obj("ET shaft and belfry", _finish(bm), mats)

    # ---------------------------------------------------------------- hands: separate objects, so they can move
    for f in range(4):
        hour = _hand("ET hand hour %d" % f, f, HOUR_HAND, .64, .70, mats)
        minute = _hand("ET hand minute %d" % f, f, MINUTE_HAND, .73, .79, mats)
        x, y = Frame.pos(f, 0.0, .75, 5.7)
        c, sn = math.cos(ROT), math.sin(ROT)
        a = math.radians(90 + 90 * f) + ROT
        centre, normal = (x * c - y * sn, x * sn + y * c, DIAL_Z), (math.cos(a), math.sin(a), 0.0)
        if hasattr(pf, "clock"):
            # the minute hand steps with the escapement, released every two seconds:
            # https://www.eng.cam.ac.uk/node/3501
            pf.clock(hour, minute, centre, normal, step=2.0)
        else:                                             # an engine without moving parts: frozen at ten past ten
            from mathutils import Vector
            for o, deg in ((hour, 305.0), (minute, 60.0)):
                c3 = Vector(centre)
                o.data.transform(Matrix.Translation(c3) @ Matrix.Rotation(math.radians(-deg), 4, Vector(normal)) @ Matrix.Translation(-c3))

    # ---------------------------------------------------------------- roofs
    bm = bmesh.new()
    F = Frame(bm)
    R0, R1 = 5.65, 3.55
    Z0, Z1 = 65.8, 72.4
    frustum(bm, Z0, Z1, R0, R1, IRON)
    # panel ribs along the slope
    def slope_half(z, za, zb, ha, hb):
        return ha + (hb - ha) * (z - za) / (zb - za)
    for f in range(4):
        for k in range(15):
            s = -5.2 + 10.4 * k / 14
            sb = s
            st = s * R1 / R0
            F.box(f, sb - .04, sb + .04, 0, .06, Z0 + .05, Z0 + .06, R0, GOLD)
            x0, y0 = F.pos(f, sb, .05, R0)
            x1, y1 = F.pos(f, st, .05, R1)
            pf.beam(bm, (x0, y0, Z0 + .03), (x1, y1, Z1 - .03), .07, .05, mat=IRON)
        for rowz, n in ((67.6, 5), (70.1, 3)):
            h = slope_half(rowz, Z0, Z1, R0, R1)
            for k in range(n):
                s = (k - (n - 1) / 2) * (h * 2 * .72 / max(n - 1, 1))
                _dormer(F, f, s, rowz, h, GOLD, VOID, IRON)
        # eave cresting
        F.box(f, -R0 - .15, R0 + .15, 0, .22, Z0 - .05, Z0 + .3, R0 + .05, GOLD)
    pf.mesh_obj("ET roof lower", _finish(bm), mats)

    # lantern (Ayrton light) and upper spire
    bm = bmesh.new()
    F = Frame(bm)
    LH = 3.0
    pf.cube(bm, (0, 0, 72.7), (2 * 3.55, 2 * 3.55, .6), mat=GOLD)                    # lantern base / balcony
    pf.cube(bm, (0, 0, 76.0), (2 * 2.45, 2 * 2.45, 6.1), mat=LAMP)                    # glazed lantern core
    for f in range(4):
        F.box(f, -3.1, 3.1, 0, .35, 73.0, 73.4, 3.3, GOLD)
        for k in range(9):                                                            # balcony rail posts
            s = -2.9 + .725 * k
            F.box(f, s - .035, s + .035, .1, .17, 73.4, 74.3, 3.3, GOLD)
        F.box(f, -3.0, 3.0, .08, .2, 74.3, 74.4, 3.3, GOLD)
        for k in range(8):                                                            # slim gilt shafts of the lantern arcade
            s = -2.45 + 0.7 * k
            F.box(f, s - .07, s + .07, 0, .2, 73.4, 78.3, 2.45, GOLD)
            F.tri_head(f, s + .35, .6, 0, .12, 76.8, 1.5, 2.45, GOLD) if k < 7 else None
        F.box(f, -3.05, 3.05, 0, .5, 78.3, 78.8, 2.5, GOLD)                           # lantern cornice
        for k in range(10):
            s = -2.7 + .6 * k
            F.box(f, s - .1, s + .1, .15, .5, 78.8, 79.2, 2.5, GOLD)
    S0, S1, Zs0, Zs1 = 2.8, 0.30, 79.1, 91.4
    frustum(bm, Zs0, Zs1, S0, S1, IRON)
    for f in range(4):
        for k in range(8):
            s = -2.4 + 4.8 * k / 7
            x0, y0 = F.pos(f, s, .04, S0)
            x1, y1 = F.pos(f, s * S1 / S0, .04, S1)
            pf.beam(bm, (x0, y0, Zs0 + .03), (x1, y1, Zs1 - .03), .06, .05, mat=IRON)
        for rowz, n in ((81.2, 3), (84.4, 2), (87.2, 1)):
            h = slope_half(rowz, Zs0, Zs1, S0, S1)
            for k in range(n):
                s = (k - (n - 1) / 2) * (h * 2 * .66 / max(n - 1, 1)) if n > 1 else 0
                _dormer(F, f, s, rowz, h, GOLD, VOID, IRON, small=True)
    # corner pinnacles along the roof edge (thin gilt spikes, visible in every photo)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for (px, pz0, pz1) in ((5.95, 65.56, 74.2),):
                x, y = sx * px, sy * px
                pf.beam(bm, (x, y, pz0), (x, y, pz1), .16, .16, mat=GOLD)
                pf.beam(bm, (x, y, pz1), (x, y, pz1 + .6), .06, .06, mat=GOLD)
    for f in range(4):
        for s in (-2.8, 2.8):
            x, y = F.pos(f, s, 0, 5.85)
            pf.beam(bm, (x, y, 65.6), (x, y, 69.2), .1, .1, mat=GOLD)
            pf.beam(bm, (x, y, 69.2), (x, y, 69.8), .04, .04, mat=GOLD)
    pf.mesh_obj("ET spire and lantern", _finish(bm), mats)

    # finial
    bm = bmesh.new()
    pf.lathe(bm, [(.5, 91.4), (.62, 91.7), (.4, 92.1), (.5, 92.5), (.3, 92.8), (.18, 93.3), (.28, 93.9), (.18, 94.3), (.1, 94.6)],
             seg=12, mat=GOLD)
    pf.lathe(bm, [(.1, 94.6), (.1, 95.5), (.2, 95.6), (.2, 95.85), (.05, 96.0)], seg=10, mat=GOLD, cap_top=True)
    for z in (94.9, 95.25):
        pf.beam(bm, (-.55, 0, z), (.55, 0, z), .06, .06, mat=GOLD)
        pf.beam(bm, (0, -.55, z), (0, .55, z), .06, .06, mat=GOLD)
    pf.mesh_obj("ET finial", _finish(bm), mats, smooth=False)

    return {"height": HEIGHT, "measures": measures}


def _dormer(F, f, s, z, half, gold, void, iron, small=False):
    w = .36 if small else .66
    h = .5 if small else .9
    d0 = -.2
    d1 = .45 if small else .7
    F.box(f, s - w / 2, s + w / 2, d0, d1, z, z + h, half, iron)
    F.tri_head(f, s, w + .12, d0, d1 + .05, z + h, w * .75, half, gold)
    F.box(f, s - w / 2 + .09, s + w / 2 - .09, d1, d1 + .03, z + .1, z + h - .05, half, void)


def _finish(bm):
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(ROT, 3, "Z"))
    return bm
