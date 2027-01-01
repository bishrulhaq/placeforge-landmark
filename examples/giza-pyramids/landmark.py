"""The Giza pyramid complex as it stands today (Dec 2026). Frame: metres, +x east, +y north, the pin 23 m south and 5 m west of
Khufu's centre (the centre of the mapped outline). Figures and sources: RESEARCH.md and place.json facts.
The three great pyramids and the six queens' pyramids are stone-course meshes (gizalib.stair_pyramid): steps of three courses, blocks
with ragged depth, corners that lost stones, dust on the ledges, tones that vary block to block. Khufu: flat top about 10 m with a
survey mast, the original entrance with its chevron gable (about 17 m up, 7.9 m east of the centre line) and Al-Ma'mun's robbers'
tunnel (about 7 m up). Khafre: the smooth Tura casing cap with its ragged lower edge. Menkaure: granite lower courses, the vertical
gash on the north face. Pads under the monuments: map/level_site.py writes map/pads.json (heights over Khufu's base)."""
import json, math, os, sys
import bmesh
import bpy
import pf_core as pf

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import gizalib as gl
from gizalib import hsh

PADS = json.load(open(os.path.join(D, "map", "pads.json")))
KHUFU = dict(c=(4.8, 22.4), bx=230.33, by=230.33, h=138.5, top_hw=5.2, n=203, pad="khufu")
KHAFRE = dict(c=(-368.8, -351.3), bx=215.25, by=215.25, h=136.4, top_hw=5.3, n=210, pad="khafre", cap=36.0)
MENKAURE = dict(c=(-556.3, -728.0), bx=102.2, by=104.6, h=61.0, top_hw=2.3, n=90, pad="menkaure")
# name, centre, base, height now, pad, steps, smooth casing?
QUEENS = [("G1-a", (201.5, -37.6), 49.5, 13.0, "queens", 8, False), ("G1-b", (197.1, -91.6), 50.0, 17.0, "queens", 9, False),
          ("G1-c", (197.1, -149.0), 46.25, 21.0, "queens", 10, False),
          ("G3-a", (-565.8, -834.6), 44.0, 25.4, "menkaure", 12, True), ("G3-b", (-613.3, -833.7), 31.2, 16.0, "menkaure", 4, False),
          ("G3-c", (-658.6, -835.2), 28.4, 8.5, "menkaure", 3, False)]
KEEP_OUT = [(336.0, -430.0, 45.0), (125.0, -639.5, 30.0),
            (4.8, 22.4, 128.0), (-368.8, -351.3, 120.0), (-556.3, -728.0, 60.0)] + [(x, y, b * 0.6) for _, (x, y), b, _, _, _, _ in QUEENS]
MEASURES = {}


def materials():
    tones = [(0.37, 0.26, 0.13), (0.41, 0.29, 0.15), (0.45, 0.33, 0.17), (0.49, 0.36, 0.19), (0.53, 0.39, 0.21), (0.57, 0.43, 0.23),
             (0.61, 0.47, 0.26), (0.65, 0.51, 0.29)]
    m = [pf.simple_mat("gz_lime%d" % i, c, 0.95) for i, c in enumerate(tones)]
    m += [pf.simple_mat("gz_dust0", (0.62, 0.50, 0.30), 0.97), pf.simple_mat("gz_dust1", (0.71, 0.59, 0.37), 0.97),
          pf.simple_mat("gz_casing0", (0.56, 0.46, 0.31), 0.9), pf.simple_mat("gz_casing1", (0.50, 0.41, 0.28), 0.9),
          pf.simple_mat("gz_granite0", (0.30, 0.20, 0.16), 0.8), pf.simple_mat("gz_granite1", (0.22, 0.13, 0.10), 0.8),
          pf.simple_mat("gz_dark", (0.012, 0.010, 0.008), 1.0), pf.simple_mat("gz_steel", (0.30, 0.31, 0.33), 0.5, 0.6)]
    return m


def khufu_details(mats, info, z0):
    c, wyf = KHUFU["c"], info["wyf"]
    b = bmesh.new()
    top = z0 + KHUFU["h"]
    # the survey mast on the summit (David Gill set one up in 1874) and a few loose blocks
    pf.beam(b, (c[0] + 1.5, c[1] - 0.5, top), (c[0] + 1.5, c[1] - 0.5, top + 4.5), 0.18, mat=gl.STEEL)
    pf.beam(b, (c[0] + 1.5, c[1] - 0.5, top + 3.9), (c[0] + 2.7, c[1] - 0.5, top + 4.6), 0.07, mat=gl.STEEL)
    for dx, dy, s in ((-2.5, 1.5, 0.9), (0.5, -2.2, 0.7), (2.8, 2.0, 0.8)):
        gl.box(b, c[0] + dx - s / 2, c[1] + dy - s / 2, top - 0.2, c[0] + dx + s / 2, c[1] + dy + s / 2, top + s * 0.7, 4)
    # north face: the original entrance (course 19, about 17 m up, 15 cubits = 7.9 m east of the centre line) under its chevron gable
    ex, ez = c[0] + 7.9, z0 + 17.0
    ys = c[1] + wyf(17.0) + 0.2
    gl.box(b, ex - 0.6, ys - 1.4, ez - 0.7, ex + 0.6, ys + 0.25, ez + 0.6, gl.DARK)
    pf.beam(b, (ex - 3.6, ys + 0.3, ez - 0.2), (ex, ys + 0.3, ez + 3.9), 1.5, 1.2, mat=6)
    pf.beam(b, (ex, ys + 0.3, ez + 3.9), (ex + 3.6, ys + 0.3, ez - 0.2), 1.5, 1.2, mat=6)
    # Al-Ma'mun's tunnel: forced through the 6th and 7th courses about 7 m up; the visitors' way in, with a steel stair up to it
    rx, rz = c[0] + 4.0, z0 + 7.0
    yr = c[1] + wyf(7.0) + 0.1
    gl.box(b, rx - 1.1, yr - 1.8, rz - 0.9, rx + 1.1, yr + 0.3, rz + 0.9, gl.DARK)
    pf.beam(b, (rx, yr + 10.5, pf.gz(rx, yr + 10.5) + 0.2), (rx, yr + 0.4, rz - 0.9), 1.6, 0.14, mat=gl.STEEL)
    gl.box(b, rx - 2.0, yr + 0.3, rz - 1.0, rx + 2.0, yr + 1.5, rz - 0.8, gl.STEEL)
    pf.mesh_obj("Great Pyramid entrance and mast", b, mats)


def build(mp):
    # the roads here are sandy grey asphalt, not the engine's near-black (it reads as water beside the sand), and the
    # paths across the plateau are packed sand and stone
    for name, col in (("asphalt", (0.20, 0.165, 0.12)), ("paver", (0.42, 0.33, 0.20))):
        if name in bpy.data.materials:
            pf.viewer_color(bpy.data.materials[name], col, rough=0.95)
    mats = materials()
    objs = {}
    z0s = {}
    for nm, p, seed in (("Khufu pyramid", KHUFU, 3), ("Khafre pyramid", KHAFRE, 5), ("Menkaure pyramid", MENKAURE, 9)):
        z0 = PADS[p["pad"]]
        extra = {}
        if nm.startswith("Khafre"):
            extra = dict(cap_h=p["cap"], cap_seed=2, bw=4.0)
        if nm.startswith("Menkaure"):
            extra = dict(granite=(7.0, 9.0, 11.0, 7.0), rag=1.15, bw=3.4,
                         gash=(p["c"][0] + 1.0, 13.0, 41.0, 3.4, 8.5))
        if nm.startswith("Khufu"):
            extra = dict(bw=4.2, tone_bias=0.03)
        o, info = gl.stair_pyramid(nm, mats, p["c"], p["bx"], p["by"], p["h"], p["top_hw"], z0, n=p["n"], g=3, seed=seed, **extra)
        objs[nm] = (o, info)
        z0s[nm] = z0
        if nm.startswith("Khufu"):
            khufu_details(mats, info, z0)
    for nm, c, base, hgt, pad, steps, smooth in QUEENS:
        z0 = PADS[pad]
        hx = base / 2.0
        top_hw = max(1.2, hx - hgt / 1.28)
        kw = dict(n=steps, g=1, bw=3.5, rag=1.3, seed=hash(nm) % 97)
        if smooth:
            kw.update(cap_h=hgt - 5.0, cap_seed=4, granite=(5.0, 5.0, 5.0, 5.0), rag=0.5)
        gl.stair_pyramid("Queens pyramid " + nm, mats, c, base, base, hgt, top_hw, z0, **kw)
    MEASURES.update({"khufu_base": KHUFU["bx"], "khafre_base": KHAFRE["bx"], "khafre_height": KHAFRE["h"], "menkaure_height": MENKAURE["h"],
                     "khufu_courses": float(KHUFU["n"]), "g1a_base": QUEENS[0][2], "g1b_base": QUEENS[1][2], "g1c_base": QUEENS[2][2],
                     "g3a_base": QUEENS[3][2], "menkaure_base_x": MENKAURE["bx"], "menkaure_base_y": MENKAURE["by"]})
    pf.MEASURES.update(MEASURES)
    return {"height": KHUFU["h"] + PADS["khufu"] + 4.6}
