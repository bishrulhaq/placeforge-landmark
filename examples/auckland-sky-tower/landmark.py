"""Sky Tower, Auckland. 328 m. Levels from OpenStreetMap building parts and the engineering paper (RESEARCH.md);
widths measured on refs/cc_05 and cc_40 against the 12 m shaft."""
import bmesh, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

H = 328.0
AT = (-3.1, -1.0)                                                  # the shaft's centre on the map
KEEP_OUT = [(AT[0], AT[1], 14.0)]
CONC, JOINT, CLAD, LINE, BAND, GLASS, WHITE, DARK, MAST, RED, LIFT = range(11)
MEASURES = {"main_obs": 185.2, "sky_deck": 220.0, "mast_len": 91.6}
LEG_ANG = [22.5 + 45 * i for i in range(8)]
WIN_ANG = (0.0, 135.0, 225.0)


def materials():
    return [mat("st_conc", (0.52, 0.50, 0.45), 0.85, 0.0, (0.16, 0.30, 1.0), 0.30), mat("st_joint", (0.30, 0.29, 0.26), 0.9, 0.0, (0.16, 0.30, 1.0), 0.16),
            mat("st_clad", (0.64, 0.66, 0.68), 0.38, 0.35, (0.10, 0.28, 1.0), 0.55), mat("st_line", (0.30, 0.32, 0.35), 0.45, 0.4, (0.05, 0.75, 1.0), 0.9),
            mat("st_band", (0.012, 0.016, 0.024), 0.18, 0.5), mat("st_glass", (0.022, 0.075, 0.085), 0.08, 0.55, (1.0, 0.74, 0.42), 0.55),
            mat("st_white", (0.70, 0.71, 0.70), 0.5, 0.1, (0.55, 0.65, 1.0), 0.45), mat("st_dark", (0.05, 0.055, 0.06), 0.5, 0.3),
            mat("st_mast", (0.55, 0.57, 0.58), 0.45, 0.35, (0.20, 0.35, 1.0), 0.7), mat("st_red", (0.45, 0.04, 0.03), 0.4, 0.0, (1.0, 0.05, 0.03), 6.0),
            mat("st_lift", (0.02, 0.03, 0.04), 0.2, 0.4, (1.0, 0.80, 0.50), 0.6)]


def disc(bm, r, z0, z1, m=WHITE, n=72, inner=0.3):
    lathe(bm, [(inner, z0), (r, z0), (r, z1), (inner, z1), (inner, z0)], n=n, mat=m, smooth=False)


def hoop(bm, r, z, t=0.25, h=0.25, m=WHITE, n=72):
    lathe(bm, [(r - t, z), (r + t, z), (r + t, z + h), (r - t, z + h), (r - t, z)], n=n, mat=m, smooth=False)


def glazing(bm, r0, z0, r1, z1, bays, frame=DARK, w=0.14, glass=GLASS, mid=False):
    """A ring of flat panes between two radii, with a proud mullion at every joint and rails top and bottom."""
    lathe(bm, [(r0, z0), (r1, z1)], n=bays, mat=glass, smooth=False)
    for i in range(bays):
        a = 360.0 * i / bays
        pf.beam(bm, pol(r0 + 0.08, a, z0), pol(r1 + 0.08, a, z1), w, mat=frame)
    for r, z in ((r0, z0), (r1, z1)):
        hoop(bm, r + 0.05, z - 0.12, 0.14, 0.24, frame, bays)
    if mid:
        hoop(bm, (r0 + r1) / 2 + 0.03, (z0 + z1) / 2, 0.07, 0.12, frame, bays)


def cladding(bm, prof, joints=64, rings=(), course=2.4):
    """Silver panels: the shell, every panel joint, and the broad grey rings the photos show."""
    lathe(bm, [(r, z) for z, r in prof], n=joints, mat=CLAD, smooth=True)
    for i in range(joints):
        a = 360.0 * i / joints
        for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
            pf.beam(bm, pol(r0 + 0.03, a, z0), pol(r1 + 0.03, a, z1), 0.07, mat=LINE)
    z = prof[0][0] + course
    while z < prof[-1][0] - 0.5:
        hoop(bm, lerp(prof, z) + 0.01, z, 0.04, 0.08, LINE, joints)
        z += course
    for z, h in rings:
        lathe(bm, [(lerp(prof, z) + 0.07, z), (lerp(prof, z + h) + 0.07, z + h)], n=joints, mat=LINE, smooth=True)


def build(mp):
    M = materials()
    b = bmesh.new()
    # --- shaft, eight raked legs, the collar they meet in
    lathe(b, [(6.0, -2.0), (6.0, 150.0)], n=64, mat=CONC)
    z = 4.8
    while z < 149:
        if not 33 < z < 47:
            hoop(b, 6.0, z, 0.03, 0.09, JOINT, 64)
        z += 4.8
    for a in LEG_ANG:
        foot, head = pol(12.4, a, -2.0), pol(7.25, a, 37.0)
        prism(b, foot, head, 1.2, 1.15, n=20, mat=CONC, cap=True)
        for k in range(1, 8):                                      # the pour joints of the precast legs
            p, q = foot.lerp(head, k / 8), foot.lerp(head, k / 8 + 0.002)
            prism(b, p, q, 1.22, 1.22, n=20, mat=JOINT, smooth=False)
    lathe(b, [(5.9, 32.5), (8.6, 36.0), (8.6, 43.5), (6.0, 46.5)], n=64, mat=CONC, smooth=False)
    for z in (36.0, 39.7, 43.5):
        hoop(b, 8.62, z - 0.08, 0.05, 0.16, JOINT, 64)
    # lift windows: tall narrow slots, one column to a lift shaft
    for a in WIN_ANG:
        z = 50.0
        while z < 120:
            c = lambda r, zz, s: pol(r, a, zz) + pol(s, a + 90, 0)
            pf.beam(b, c(5.98, z, 0), c(5.98, z + 3.9, 0), 1.25, 0.16, mat=LIFT)
            for s in (-0.72, 0.72):
                pf.beam(b, c(6.08, z - 0.15, s), c(6.08, z + 4.05, s), 0.18, mat=CONC)
            for zz in (z - 0.15, z + 4.05):
                pf.beam(b, c(6.08, zz, -0.8), c(6.08, zz, 0.8), 0.18, mat=CONC)
            z += 5.6
    # tall open slots under the pod, between the ribs
    for i in range(8):
        a = 45 * i
        for z0, z1, r in ((124.0, 130.5, 5.98), (132.5, 139.5, 5.98), (141.5, 149.0, 5.98)):
            c = lambda rr, zz, s: pol(rr, a, zz) + pol(s, a + 90, 0)
            pf.beam(b, c(r, z0, 0), c(r, z1, 0), 1.5, 0.14, mat=DARK)
            for s in (-0.85, 0.85):
                pf.beam(b, c(r + 0.12, z0 - 0.15, s), c(r + 0.12, z1 + 0.15, s), 0.22, mat=CONC)
            for zz in (z0 - 0.15, z1 + 0.15):
                pf.beam(b, c(r + 0.12, zz, -0.95), c(r + 0.12, zz, 0.95), 0.22, mat=CONC)
    # the eight thin ribs that flare out of the shaft into the pod, each with a proud edge
    for a in LEG_ANG:
        prof = ((116, 6.02), (126, 6.35), (134, 7.05), (141, 8.05), (146, 8.95), (150.8, 9.85))
        n, t = pol(1, a), pol(1, a + 90) * 0.17
        rows = [[V((0, 0, z)) + n * 5.9 - t, V((0, 0, z)) + n * r - t, V((0, 0, z)) + n * r + t, V((0, 0, z)) + n * 5.9 + t]
                for z, r in prof]
        loft(b, rows, CONC)
        for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
            pf.beam(b, pol(r0, a, z0), pol(r1, a, z1), 0.6, 0.22, mat=CONC)
    done("st_shaft", b, M, 0.0, AT)

    b = bmesh.new()
    # --- the pod, bottom to top
    lathe(b, [(6.0, 150.8), (9.4, 150.8), (9.45, 150.0), (9.62, 150.0)], n=64, mat=DARK, smooth=False)      # the shadowed soffit
    for i in range(8):                                             # a shallow arch from rib to rib
        a = 22.5 + 45 * i
        for k in range(12):
            u, v = k / 12, (k + 1) / 12
            pf.beam(b, pol(9.64, a + 45 * u, 149.3 + 1.1 * math.sin(math.pi * u)), pol(9.64, a + 45 * v, 149.3 + 1.1 * math.sin(math.pi * v)), 0.3, 0.45, mat=WHITE)
    cladding(b, [(150.0, 9.6), (154.0, 10.05), (159.0, 10.4), (165.0, 10.56)], 64, rings=((155.0, 0.75), (159.6, 0.75)))
    lathe(b, [(10.57, 165.0), (10.7, 169.0), (10.8, 173.5)], n=64, mat=BAND, smooth=True)      # the black band
    for i in range(64):
        a = 360 * i / 64
        pf.beam(b, pol(10.58, a, 165), pol(10.82, a, 173.5), 0.05, mat=DARK)
    for z in (167.1, 169.25, 171.4):
        hoop(b, lerp([(165, 10.57), (169, 10.7), (173.5, 10.8)], z), z, 0.04, 0.07, DARK, 64)
    cladding(b, [(173.5, 10.8), (176.0, 10.85), (179.0, 10.85)], 64, rings=((175.8, 0.35),), course=1.6)
    # level with the white slanting posts
    glazing(b, 10.6, 179.0, 11.7, 182.6, 48, DARK, 0.1)
    for i in range(24):
        a = 15 * i + 4
        pf.beam(b, pol(10.9, a, 178.8), pol(12.95, a, 183.0), 0.28, 0.55, mat=WHITE)
    hoop(b, 13.0, 182.7, 0.25, 0.45, WHITE, 72)
    disc(b, 14.1, 183.0, 183.5, WHITE, inner=5.0)
    # main observation level, glass leaning out
    glazing(b, 12.8, 183.5, 14.0, 186.9, 72, DARK, 0.12)
    # sunshade: an open ring of slats
    disc(b, 14.6, 186.9, 187.35, WHITE, inner=9.0)
    for r in (15.0, 15.6):
        hoop(b, r, 187.05, 0.11, 0.16, WHITE)
    hoop(b, 16.2, 186.95, 0.18, 0.38, WHITE)
    for i in range(72):
        pf.beam(b, pol(14.4, 5 * i, 187.15), pol(16.3, 5 * i, 187.15), 0.16, mat=WHITE)
    # restaurant and lookout: the biggest glass
    glazing(b, 14.5, 187.35, 15.9, 192.4, 72, DARK, 0.12, mid=True)
    disc(b, 16.3, 192.4, 193.2, WHITE, inner=8.0)
    glazing(b, 14.5, 193.2, 14.9, 194.7, 64, WHITE, 0.16)
    # SkyWalk: a narrow ring standing well clear of the pod on thin radial brackets, sky between them
    disc(b, 15.3, 194.7, 195.3, WHITE, inner=6.0)
    lathe(b, [(19.05, 195.0), (20.25, 195.0), (20.25, 195.6), (19.05, 195.6), (19.05, 195.0)], n=96, mat=WHITE, smooth=False)
    for i in range(36):
        a = 10 * i
        pf.beam(b, pol(15.0, a, 195.1), pol(19.2, a, 195.25), 0.22, 0.5, mat=WHITE)
        pf.beam(b, pol(15.9, a, 192.7), pol(19.15, a, 195.05), 0.18, mat=WHITE)
        pf.beam(b, pol(20.15, a, 195.5), pol(20.9, a, 197.9), 0.13, mat=WHITE)      # the raked posts of the walkers' safety rail
        pf.beam(b, pol(14.2, a, 197.9), pol(20.9, a, 197.9), 0.05, mat=WHITE)
    hoop(b, 20.9, 197.85, 0.1, 0.14, WHITE, 96)
    for i in range(72):                                            # handrail of the walkway
        pf.beam(b, pol(19.2, 5 * i, 195.55), pol(19.2, 5 * i, 196.7), 0.06, mat=DARK)
    hoop(b, 19.2, 196.65, 0.05, 0.08, DARK, 96)
    for a in (35, 210):                                            # dishes on the deck inside the ring
        prism(b, pol(14.5, a, 196.6), pol(15.1, a, 196.6), 0.85, 0.85, n=20, mat=WHITE, cap=True)
        pf.beam(b, pol(14.5, a, 195.25), pol(14.5, a, 196.6), 0.25, mat=DARK)
    # the silver neck
    disc(b, 9.2, 195.2, 197.8, DARK, inner=5.0)
    cladding(b, [(197.8, 7.75), (203.0, 7.35), (209.0, 6.75), (214.0, 6.3), (217.0, 6.1)], 48, rings=((203.6, 0.7), (208.4, 0.35)))
    # Sky Deck
    disc(b, 8.0, 216.4, 216.9, WHITE, inner=3.0)
    hoop(b, 8.6, 217.0, 0.12, 0.2, WHITE, 64)
    for i in range(32):
        a = 11.25 * i
        pf.beam(b, pol(6.0, a, 216.7), pol(8.8, a, 217.2), 0.15, mat=WHITE)
        pf.beam(b, pol(7.6, a, 216.6), pol(9.0, a, 223.0), 0.1, mat=WHITE) if i % 2 == 0 else None
    glazing(b, 6.5, 217.2, 8.2, 223.0, 48, DARK, 0.1, mid=True)
    disc(b, 9.5, 223.0, 224.0, CLAD, inner=2.0)
    for i in range(48):
        pf.beam(b, pol(7.5, 7.5 * i, 224.02), pol(9.52, 7.5 * i, 224.02), 0.06, mat=LINE)
    hoop(b, 9.2, 224.9, 0.04, 0.06, DARK, 64)
    for i in range(32):
        pf.beam(b, pol(9.2, 11.25 * i, 224.0), pol(9.2, 11.25 * i, 224.95), 0.05, mat=DARK)
    # upper neck and cap
    cladding(b, [(224.0, 5.7), (228.0, 5.25), (233.0, 4.55), (235.0, 4.5)], 32, rings=((228.4, 0.5),), course=2.2)
    disc(b, 5.4, 235.0, 236.4, CLAD, inner=0.5)
    for i in range(32):
        pf.beam(b, pol(3.0, 11.25 * i, 236.42), pol(5.42, 11.25 * i, 236.42), 0.05, mat=LINE)
    done("st_pod", b, M, 0.0, AT)

    b = bmesh.new()
    # --- mast: five steel tubes, 4 m down to 0.5 m, with flanges, platforms and aerials
    lathe(b, [(2.05, 236.4), (2.0, 254.0)], n=24, mat=MAST)
    for z in (240.5, 245.0, 249.5):
        hoop(b, 2.08, z, 0.05, 0.18, LINE, 24)
    for r, z0, z1 in ((1.5, 254.0, 272.0), (1.0, 272.0, 292.0), (0.6, 292.0, 310.0), (0.25, 310.0, H)):
        lathe(b, [(r, z0), (r, z1), (0.05, z1)], n=16 if r > 0.5 else 8, mat=MAST)
    for z, r, core in ((254, 2.7, 1.9), (272, 2.2, 1.4), (292, 1.7, 0.9), (310, 1.2, 0.5), (236.5, 3.0, 2.0)):
        disc(b, r, z - 0.15, z + 0.15, WHITE, n=24, inner=core)
        for i in range(12):
            pf.beam(b, pol(r - 0.05, 30 * i, z), pol(r - 0.05, 30 * i, z + 1.14), 0.12, mat=WHITE)
        hoop(b, r - 0.05, z + 1.1, 0.04, 0.06, WHITE, 24)
    for z0, z1, r, n in ((255.0, 271.0, 2.25, 8), (273.0, 291.0, 1.65, 6), (293.0, 309.0, 1.15, 4)):      # cages of aerials
        for i in range(n):
            a = 360 * i / n
            pf.beam(b, pol(r, a, z0), pol(r, a, z1), 0.13, mat=WHITE)
            z = z0 + 0.6
            while z < z1:
                pf.beam(b, pol(r - (r * 0.45), a, z), pol(r, a, z), 0.07, mat=MAST)
                pf.beam(b, pol(r, a, z), pol(r, a + 360 / n, z), 0.06, mat=MAST)
                z += 2.4
    for i in range(9):                                             # whip aerials and panels near the top
        a, z = 137 * i, 311.0 + 1.75 * i
        pf.beam(b, pol(0.2, a, z), pol(0.95, a, z), 0.08, mat=MAST)
        pf.beam(b, pol(0.95, a, z - 0.5), pol(0.95, a, z + 0.9), 0.14, mat=WHITE)
    for z, r in ((236.4, 5.1), (272.15, 2.0), (309.6, 1.05)):      # aircraft warning lights
        for a in (45, 165, 285):
            pf.cube(b, pol(r, a, z + 0.25), (0.5, 0.5, 0.5), mat=RED)
    pf.cube(b, V((0, 0, H - 0.25)), (0.5, 0.5, 0.5), mat=RED)
    done("st_mast", b, M, 0.0, AT)
    return {"height": H}
