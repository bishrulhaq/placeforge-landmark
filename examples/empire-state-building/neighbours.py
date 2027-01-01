"""The Chrysler Building, 930 m away, outside the detail radius and missing from the far map. 319 m, by proportion from photos."""
import bmesh, math, os, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

AT = (861.0, 354.0)


def build(mp):
    warm = (1.0, 0.9, 0.7)
    M = [mat("ch_brick", (0.52, 0.51, 0.49), 0.85), mat("ch_glass", (0.035, 0.045, 0.06), 0.15, 0.3),
         mat("ch_steel", (0.55, 0.57, 0.60), 0.3, 0.8, warm, 0.12), mat("ch_light", (0.7, 0.68, 0.6), 0.5, 0.0, (1.0, 0.92, 0.72), 2.2)]
    b = bmesh.new()
    for lx, ly, z0, z1 in ((60, 56, 0, 70), (46, 50, 70, 105), (34, 42, 105, 140), (29, 29, 140, 246)):
        box(b, -lx / 2, -ly / 2, lx / 2, ly / 2, z0 - 0.5, z1, 0)
        for s in (-1, 1):                                  # window strips on all four faces
            for x in range(-int(lx / 2) + 3, int(lx / 2) - 2, 4):
                box(b, x, s * ly / 2 - 0.15, x + 1.8, s * ly / 2 + 0.15, z0 + 2, z1 - 3, 1)
            for y in range(-int(ly / 2) + 3, int(ly / 2) - 2, 4):
                box(b, s * lx / 2 - 0.15, y, s * lx / 2 + 0.15, y + 1.8, z0 + 2, z1 - 3, 1)
    # the crown: seven arches on each face, each narrower and higher, with their triangle windows
    for i in range(7):
        h, z0 = 13.5 - i * 1.55, 246 + i * 5.4
        z1 = z0 + h * 0.9
        for turn in (0, 1):
            ring = []
            for d in (-h, h):
                pts = [(h * math.cos(math.pi * k / 12), z1 + h * math.sin(math.pi * k / 12)) for k in range(13)]
                pts = [(h, z0 - 2)] + pts + [(-h, z0 - 2)]
                ring.append([V((d, x, z) if turn else (x, d, z)) for x, z in pts])
            loft(b, ring, 2)
            if i < 6:
                for s in (-1, 1):
                    for k in range(1, 6):
                        a = math.pi * (k + 0.0) / 6
                        pts = [(h * r * math.cos(a + da), z1 + h * r * math.sin(a + da)) for r, da in ((0.93, 0), (0.62, 0.12), (0.62, -0.12))]
                        pts = [V((s * (h + 0.12), x, z) if turn else (x, s * (h + 0.12), z)) for x, z in pts]
                        b.faces.new([b.verts.new(p) for p in pts]).material_index = 3
    lathe(b, [(2.6, 281), (1.3, 290), (0.55, 302), (0.06, 319)], n=8, mat=2, smooth=False)
    done("ch_tower", b, M, 29.0, AT)
    return {}
