"""The named neighbours: the Esplanade's ministry slabs, the National Museum and the National Library. Outlines and places
from OpenStreetMap; the looks after licensed photos."""
import bmesh, json, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

HERE = os.path.dirname(os.path.abspath(__file__))
SLABS = json.load(open(os.path.join(HERE, "place.json")))["ministries"]      # [x, y, long, wide, bearing of the long axis]
MUS = (-278.8, 103.7)


def ministry(i, x, y, L, W, bear, M):
    """Ten floors, about 38 m: green glass on one long side, brise-soleil on the other, blank pale end walls."""
    glass, band, end, roof, dark, louvre = range(6)
    bm = bmesh.new()
    hl, hw = L / 2, W / 2
    box(bm, -hw + 1.6, -hl + 1.5, hw - 1.6, hl - 1.5, 0.0, 3.6, dark)              # the set back ground floor
    for s in (-1, 1):
        for j in range(13):
            prism(bm, V((s * (hw - 0.6), -hl + 3 + j * (L - 6) / 12, 0)), V((s * (hw - 0.6), -hl + 3 + j * (L - 6) / 12, 3.7)), 0.35, n=6)
    box(bm, -hw, -hl + 0.5, hw, hl - 0.5, 3.6, 36.4, glass)
    for f in range(11):
        z = 3.6 + f * 3.28
        box(bm, -hw - 0.22, -hl + 0.5, hw + 0.22, hl - 0.5, z - 0.2, z + 0.42 if f < 10 else z + 0.9, band)
    n = int(L / 3.4)
    for j in range(1, n):
        y0 = -hl + 0.5 + j * (L - 1) / n
        box(bm, -hw - 0.3, y0 - 0.07, -hw, y0 + 0.07, 3.6, 36.4, band)              # glass side: thin uprights
        box(bm, hw, y0 - 0.5, hw + 0.5, y0 + 0.5 if j % 2 else y0 - 0.2, 4.0, 36.0, louvre)   # the other side: sun blinds
    for s in (-1, 1):                                                              # end walls
        box(bm, -hw - 0.5, s * hl - (0.6 if s > 0 else -0.0), hw + 0.5, s * hl + (0.0 if s > 0 else 0.6), 0.0, 38.0, end)
        box(bm, -0.5, s * (hl + 0.03) - 0.02, 0.5, s * (hl + 0.03) + 0.02, 5.0, 36.0, dark)
    box(bm, -hw + 0.4, -hl + 1.0, hw - 0.4, hl - 1.0, 36.4, 36.9, roof)
    for j, y0 in enumerate((-L * 0.28, L * 0.06, L * 0.30)):
        box(bm, -hw * 0.6, y0 - 4, hw * 0.55, y0 + 3 + j, 36.9, 38.6, roof)
    done("ministry_%02d" % i, bm, M, bear, (x, y))


def museum(white, soft, dark, paving):
    """The National Museum: a white dome 80 m across and 28 m high, a long ramp to its mouth, and a looping walk."""
    cx, cy = MUS
    bm = bmesh.new()
    dome(bm, cx, cy, 0.0, 40.0, 28.0, n=96, k=22)
    pf.mesh_obj("museum_dome", bm, [white])
    bm = bmesh.new()                                                     # the dark mouth at the head of the west ramp
    a = math.atan2(122 - cy, -315 - cx)
    n, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    loft(bm, [[V((cx, cy, z)) + n * d + t * s for d, s in ((30.0, -5.0), (out, -5.0), (out, 5.0), (30.0, 5.0))] for z, out in ((7.0, 39.0), (13.0, 35.9))], 0)
    pf.mesh_obj("museum_mouth", bm, [dark])
    bm = bmesh.new()
    top, foot = V((cx, cy, 0)) + n * 37.5, V((cx, cy, 0)) + n * 98.0
    loft(bm, [[p + t * s + V((0, 0, z)) for s, z in ((-4.2, z1 - th), (4.2, z1 - th), (4.2, z1), (-4.2, z1))] for p, z1, th in ((foot, 0.35, 0.35), (top, 7.4, 1.1))], 0)
    for s in (-4.2, 3.85):
        loft(bm, [[p + t * (s + a2) + V((0, 0, z1 + b2)) for a2, b2 in ((0, 0), (0.35, 0), (0.35, 1.0), (0, 1.0))] for p, z1 in ((foot, 0.3), (top, 7.35))], 0)
    for f in (0.35, 0.65):
        p = top.lerp(foot, f)
        prism(bm, p, p + V((0, 0, 7.4 * (1 - f) - 0.6)), 0.7, n=8)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    pf.mesh_obj("museum_ramp", bm, [soft])

    def walk(name, a0, a1, r_in, out, z0, z1):                     # a flat curved walk that leaves the dome and comes back
        bm = bmesh.new()
        rows = []
        for i in range(33):
            u = i / 32.0
            ang = math.radians(a0 + (a1 - a0) * u)
            ro = r_in + out * math.sin(math.pi * u) + 0.5
            ri = max(r_in - 3.5, ro - 5.5)
            z = z0 + (z1 - z0) * u
            d = V((math.cos(ang), math.sin(ang), 0))
            rows.append([V((cx, cy, z - 0.55)) + d * ri, V((cx, cy, z - 0.55)) + d * ro, V((cx, cy, z + 0.7)) + d * ro, V((cx, cy, z + 0.7)) + d * (ro - 0.35),
                         V((cx, cy, z)) + d * (ro - 0.35), V((cx, cy, z)) + d * ri])
        loft(bm, rows, 0, False)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        pf.mesh_obj(name, bm, [soft])
    walk("museum_loop", 42, 132, 37.0, 16.0, 8.5, 8.5)
    walk("museum_walk_south", 222, 320, 37.5, 9.0, 5.0, 5.0)
    bm = bmesh.new()
    lathe(bm, [(16.5, 0.0), (16.5, 3.0), (0.05, 3.4)], -357.9, 81.0, 48, 0, False)
    pf.mesh_obj("museum_annex", bm, [soft])


def library(white, dark):
    """The National Library: a long white block with grey sun screens over a row of arches, and three white stair towers."""
    screen = mat("library_screen", (0.17, 0.165, 0.155), 0.8)
    bm = bmesh.new()
    L, W = 108.0, 20.0
    hl, hw = L / 2, W / 2
    box(bm, -hw + 2.5, -hl + 2, hw - 2.5, hl - 2, 0.0, 4.5, 2)
    box(bm, -hw, -hl, hw, hl, 4.5, 20.0, 0)
    towers = (-hl * 0.52, 0.06 * L, hl - 3)
    for s in (-1, 1):
        cuts = [-hl + 3] + ([v for y in towers[:2] for v in (y - 3.1, y + 3.1)] + [hl - 6.1] if s > 0 else [hl - 3])
        for y0, y1 in zip(cuts[::2], cuts[1::2]):                  # grey sun screens between the towers, slats on their face
            box(bm, min(s * hw, s * (hw + 0.2)), y0, max(s * hw, s * (hw + 0.2)), y1, 9.4, 18.8, 1)
            z = 9.9
            while z < 18.6:
                box(bm, min(s * (hw + 0.2), s * (hw + 0.38)), y0, max(s * (hw + 0.2), s * (hw + 0.38)), y1, z, z + 0.22, 1)
                z += 0.8
        y = -hl + 4.5
        while y < hl - 4:                                          # arches
            if s < 0 or all(abs(y - t) > 4.7 for t in towers):
                pts = [(-1.5, 4.55), (1.5, 4.55), (1.5, 6.2)] + [(1.5 * math.cos(math.pi * i / 8), 6.2 + 1.5 * math.sin(math.pi * i / 8)) for i in range(1, 8)] + [(-1.5, 6.2)]
                loft(bm, [[V((s * (hw + d), y + a, z)) for a, z in pts] for d in (0.0, 0.12)], 2)
            y += 4.2
    for y in towers:
        box(bm, hw, y - 3, hw + 4.0, y + 3, 0.0, 23.0, 0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    done("national_library", bm, [white, screen, dark], 17.0, (-507.5, 172.0))


def build(mp):
    glass = mat("min_glass", (0.045, 0.16, 0.12), 0.12, 0.55, (1.0, 0.82, 0.52), 0.0)
    pf.viewer_facade(glass, floor=3.28, panel=1.7, sill=0.05, fin=0.06, spandrel=(0.035, 0.09, 0.075), fin_color=(0.40, 0.43, 0.40), vary=0.5, lit=0.22, lit_color=(1.0, 0.84, 0.55), glow=1.0)
    pf.viewer_emission(glass, (1.0, 0.8, 0.5), 0.55)
    M = [glass, mat("min_band", (0.50, 0.52, 0.47), 0.6), mat("min_end", (0.66, 0.63, 0.55), 0.8), mat("min_roof", (0.33, 0.32, 0.29), 0.85),
         mat("min_dark", (0.03, 0.035, 0.035), 0.4, 0.3), mat("min_louvre", (0.17, 0.28, 0.23), 0.5, 0.2)]
    for i, (x, y, L, W, b) in enumerate(SLABS):
        ministry(i, x, y, L, W, b, M)
    white = mat("museum_white", (0.80, 0.79, 0.76), 0.6, 0.0, (0.85, 0.90, 1.0), 0.12)
    soft = mat("museum_ramp_white", (0.70, 0.69, 0.66), 0.65, 0.0, (0.85, 0.90, 1.0), 0.07)
    dark = mat("museum_dark", (0.012, 0.012, 0.014), 0.3, 0.3, (1.0, 0.75, 0.45), 0.5)
    museum(white, soft, dark, None)
    library(soft, dark)
