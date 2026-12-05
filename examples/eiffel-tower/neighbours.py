"""Named neighbours modelled by hand.

Dome des Invalides (Eglise du Dome, Jules Hardouin-Mansart, 1706): 107 m to the top of the cross [M] en.wikipedia;
dome about 27.5 m across [M]; the dome is lead with gilded ribs and trophies, regilded 1989 and 2024; lantern and
spire gilded. Position: the far-ring footprint centred at (1321, -355), 55 x 69 m [OSM]; its guessed box is dropped
(place.json far.drop). Proportions of drum, attic and lantern from the 2023-2024 photos [E].
"""
import bmesh, math
import pf_core as pf

X, Y = 1321.0, -352.0


def build(mp):
    z0 = pf.gz(X, Y)
    X_, Y_ = X, Y
    stone = pf.simple_mat("inv_stone", (0.58, 0.53, 0.43), 0.75, bump=0.15)
    lead = pf.simple_mat("inv_lead", (0.10, 0.11, 0.12), 0.35, 0.6)
    gold = pf.simple_mat("inv_gold", (0.85, 0.60, 0.22), 0.25, 1.0)
    roof = pf.simple_mat("inv_roof", (0.14, 0.15, 0.16), 0.5, 0.3)
    bm = bmesh.new()
    # the church: a square block with corner pavilions, two storeys of the facade, low roofs
    pf.extrude(bm, [(0 - 30, 0 - 30), (0 + 30, 0 - 30), (0 + 30, 0 + 30), (0 - 30, 0 + 30)], z0 - 1, z0 + 24.0, mat=0)
    pf.extrude(bm, [(0 - 31, 0 - 31), (0 + 31, 0 - 31), (0 + 31, 0 + 31), (0 - 31, 0 + 31)], z0 + 24.0, z0 + 25.2, mat=0)
    pf.extrude(bm, [(0 - 22, 0 - 22), (0 + 22, 0 - 22), (0 + 22, 0 + 22), (0 - 22, 0 + 22)], z0 + 25.2, z0 + 30.0, mat=2)
    pf.extrude(bm, [(0 - 10, 0 - 37), (0 + 10, 0 - 37), (0 + 10, 0 - 30), (0 - 10, 0 - 30)], z0 - 1, z0 + 32.0, mat=0)   # south portico
    # drum with its columns, attic, dome, lantern and spire
    prof = [(15.2, z0 + 30.0), (15.2, z0 + 47.0), (15.8, z0 + 47.5), (15.8, z0 + 49.0), (13.8, z0 + 49.3), (13.8, z0 + 56.0),
            (14.4, z0 + 56.4)]
    pf.lathe(bm, prof, seg=48, mat=0)
    dome = []
    for i in range(13):
        a = math.pi / 2 * i / 12
        dome.append((14.2 * math.cos(a) + 0.01, z0 + 56.4 + 22.0 * math.sin(a)))
    pf.lathe(bm, dome, seg=48, mat=1)
    for k in range(24):                                     # gilded ribs over the lead
        a = 2 * math.pi * k / 24
        pts = [(math.cos(a) * (r + 0.12), math.sin(a) * (r + 0.12), z) for r, z in dome[:-2]]
        for (x0, y0, za), (x1, y1, zb) in zip(pts, pts[1:]):
            pf.beam(bm, (x0, y0, za), (x1, y1, zb), 0.55, 0.25, mat=2)
    pf.lathe(bm, [(3.6, z0 + 77.8), (3.6, z0 + 86.0), (4.0, z0 + 86.4), (2.6, z0 + 89.0), (1.4, z0 + 95.0), (0.6, z0 + 99.0),
                  (0.25, z0 + 106.0), (0.02, z0 + 107.0)], seg=16, mat=2, cap_top=True)
    pf.mesh_obj("invalides_dome", bm, [stone, lead, gold, roof], smooth=False, loc=(X_, Y_, 0))
