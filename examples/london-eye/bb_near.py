"""Named neighbours of Big Ben, modelled by hand on their mapped outlines (OpenStreetMap building:parts).

Palace of Westminster (river front with Gothic bays and pinnacles, Victoria Tower, Central Tower spire,
Westminster Hall), Westminster Abbey, Westminster Bridge arches and lamps, the London Eye.
The mapped stand-ins are removed with landmark.clear_rects in place.json (Palace and Abbey blocks).
"""
import json
import math
import os
import sys
import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon
import pf_core as pf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bb_palace as palace

ROT = math.radians(-6.0)
PALACE_RECT = (-82.0, -300.0, 72.0, -12.0)
ABBEY_RECT = (-290.0, -215.0, -106.0, -92.0)

(WALL, WALL_D, ROOF, LEAD, GOLD, WIN, ABBEY, ABBEY_R, GREEN, STEEL, CAPS, PAVE, PCSTONE, ZINC, BRONZE, BLACK) = range(16)
WIN_LIT, WIN_DIM = 16, 17
MI = {"WALL": WALL, "ROOF": ROOF, "WIN": WIN, "ABBEY": ABBEY, "PCSTONE": PCSTONE, "ZINC": ZINC, "BRONZE": BRONZE, "BLACK": BLACK}


def mats():
    m = [
        pf.simple_mat("pw_stone", (0.43, 0.30, 0.145), 0.88),           # Anston / Clipsham limestone, honey
        pf.simple_mat("pw_stone_d", (0.26, 0.18, 0.09), 0.9),
        pf.simple_mat("pw_slate", (0.07, 0.075, 0.085), 0.55, 0.2),
        pf.simple_mat("pw_lead", (0.13, 0.135, 0.14), 0.6, 0.2),
        pf.simple_mat("pw_gilt", (0.8, 0.5, 0.09), 0.35, 0.5),
        pf.simple_mat("pw_window", (0.06, 0.052, 0.048), 0.15, 0.3),
        pf.simple_mat("abbey_stone", (0.56, 0.49, 0.36), 0.88),
        pf.simple_mat("abbey_roof", (0.08, 0.085, 0.09), 0.6),
        pf.simple_mat("bridge_green", (0.02, 0.2, 0.07), 0.45, 0.3),     # Westminster Bridge green
        pf.simple_mat("eye_steel", (0.82, 0.84, 0.86), 0.35, 0.4),
        pf.simple_mat("eye_pod", (0.9, 0.92, 0.95), 0.3, 0.1),
        pf.simple_mat("pw_paving", (0.3, 0.27, 0.22), 0.9),
        pf.simple_mat("pc_stone", (0.48, 0.40, 0.28), 0.85),
        pf.simple_mat("pc_zinc", (0.12, 0.125, 0.13), 0.5, 0.4),
        pf.simple_mat("pc_bronze", (0.22, 0.14, 0.07), 0.4, 0.6),
        pf.simple_mat("pc_black", (0.015, 0.015, 0.015), 0.6),
        pf.simple_mat("pw_window_lit", (0.06, 0.052, 0.048), 0.15, 0.3),      # WIN_LIT and WIN_DIM: light_windows()
        pf.simple_mat("pw_window_dim", (0.06, 0.052, 0.048), 0.15, 0.3),
    ]
    pf.viewer_emission(m[WALL], (1.0, 0.72, 0.38), 0.12)
    pf.viewer_emission(m[WALL_D], (1.0, 0.7, 0.35), 0.1)
    pf.viewer_emission(m[WIN_LIT], (1.0, 0.47, 0.11), 0.55)
    pf.viewer_emission(m[WIN_DIM], (1.0, 0.40, 0.08), 0.22)
    pf.viewer_emission(m[GOLD], (1.0, 0.62, 0.2), 0.12)
    pf.viewer_emission(m[ABBEY], (1.0, 0.55, 0.2), 0.04)
    pf.viewer_emission(m[GREEN], (0.4, 0.9, 0.5), 0.05)
    pf.viewer_emission(m[STEEL], (0.6, 0.7, 1.0), 0.55)
    pf.viewer_emission(m[CAPS], (1.0, 0.85, 0.6), 0.6)
    if pf.tod() == "night":
        pf.add_emission(m[WIN_LIT], (1.0, 0.47, 0.11), 3.0)
        pf.add_emission(m[WIN_DIM], (1.0, 0.40, 0.08), 1.0)
        pf.add_emission(m[WALL], (1.0, 0.7, 0.35), 0.3)
        pf.add_emission(m[WALL_D], (1.0, 0.7, 0.35), 0.18)
        pf.add_emission(m[ABBEY], (1.0, 0.8, 0.5), 0.25)
        pf.add_emission(m[STEEL], (0.5, 0.65, 1.0), 1.2)
        pf.add_emission(m[CAPS], (1.0, 0.8, 0.5), 2.0)
    return m


def light_windows(objs):
    """After dark about a third of the windows are lit, unevenly: some wings busy, some dark, two brightnesses.
    A window is the glass parts that share a place on the wall (its box and its pointed head)."""
    rnd = lambda *k: __import__("random").Random(hash(k)).random()
    count = [0, 0, 0]
    for o in objs:
        me = o.data
        slot = {m.name: i for i, m in enumerate(me.materials) if m}
        if "pw_window" not in slot or "pw_window_lit" not in slot:
            continue
        win = slot["pw_window"]
        bm = bmesh.new()
        bm.from_mesh(me)
        faces = {f for f in bm.faces if f.material_index == win}
        parts = {}
        while faces:
            stack = [faces.pop()]
            isle = []
            while stack:
                f = stack.pop()
                isle.append(f)
                for v in f.verts:
                    for g in v.link_faces:
                        if g in faces:
                            faces.remove(g)
                            stack.append(g)
            co = [v.co for f in isle for v in f.verts]
            x = (min(c.x for c in co) + max(c.x for c in co)) / 2
            y = (min(c.y for c in co) + max(c.y for c in co)) / 2
            parts.setdefault((round(x * 2), round(y * 2)), []).append((min(c.z for c in co), max(c.z for c in co), isle))
        for (kx, ky), col in parts.items():
            col.sort(key=lambda t: t[0])
            top, win_z, pick = -1e9, 0.0, win
            for z0, z1, isle in col:
                if z0 > top + 0.4:          # a new window up the wall
                    win_z = z0
                    share = 0.33 * (0.2 + 1.6 * rnd(kx // 18, ky // 18, int(z0 // 5.0)))      # by stretch and storey
                    r = rnd(kx, ky, int(z0 * 2))
                    pick = slot["pw_window_lit"] if r < share * 0.65 else slot["pw_window_dim"] if r < share else win
                    count[0 if pick == win else 1 if pick == slot["pw_window_lit"] else 2] += 1
                top = max(top, z1)
                for f in isle:
                    f.material_index = pick
        bm.to_mesh(me)
        bm.free()
    pf.log("neighbours: windows after dark: %d dark, %d lit, %d dim" % tuple(count))


def _fin(bm, rot=True):
    return bm


def _obj(name, bm, ms, smooth=False):
    pf.mesh_obj(name, bm, ms, smooth=smooth)


def area(p):
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2


def min_rect(p):
    best = None
    for a in range(0, 90):
        t = math.radians(a)
        c, s = math.cos(t), math.sin(t)
        xs = [q[0] * c + q[1] * s for q in p]
        ys = [-q[0] * s + q[1] * c for q in p]
        A = (max(xs) - min(xs)) * (max(ys) - min(ys))
        if best is None or A < best[0]:
            best = (A, t, min(xs), max(xs), min(ys), max(ys))
    return best


def roof_of(bm, p, z, roof, roofh, mr, mw):
    """Roof on the polygon p at z: gabled (ridge along the long side) / pyramidal / flat parapet."""
    if len(p) > 12 or roof in (None, "flat", "") or roofh <= 0.3:
        return False
    A, t, x0, x1, y0, y1 = min_rect(p)
    if A < 1 or area(p) < 0.7 * A:
        return False
    c, s = math.cos(t), math.sin(t)
    def back(u, v, zz):
        return bm.verts.new((u * c - v * s, u * s + v * c, zz))
    cu, cv = (x0 + x1) / 2, (y0 + y1) / 2
    if roof in ("pyramidal", "hipped"):
        corners = [back(x0, y0, z), back(x1, y0, z), back(x1, y1, z), back(x0, y1, z)]
        tip = back(cu, cv, z + roofh)
        for i in range(4):
            bm.faces.new((corners[i], corners[(i + 1) % 4], tip)).material_index = mr
        return True
    corners = [back(x0, y0, z), back(x1, y0, z), back(x1, y1, z), back(x0, y1, z)]
    if (x1 - x0) >= (y1 - y0):
        r0, r1 = back(x0, cv, z + roofh), back(x1, cv, z + roofh)
        bm.faces.new((corners[0], corners[1], r1, r0)).material_index = mr
        bm.faces.new((corners[2], corners[3], r0, r1)).material_index = mr
        bm.faces.new((corners[3], corners[0], r0)).material_index = mw
        bm.faces.new((corners[1], corners[2], r1)).material_index = mw
    else:
        r0, r1 = back(cu, y0, z + roofh), back(cu, y1, z + roofh)
        bm.faces.new((corners[0], corners[3], r1, r0)).material_index = mr
        bm.faces.new((corners[2], corners[1], r0, r1)).material_index = mr
        bm.faces.new((corners[1], corners[0], r0)).material_index = mw
        bm.faces.new((corners[3], corners[2], r1)).material_index = mw
    return True


def masses(bm_w, bm_r, rect, skip_ids, skip_discs, mw, mr, mw_flat=None, scale_h=1.0):
    """The mapped building parts inside rect, extruded with stone walls and dark roofs."""
    data = json.load(open(os.path.join(pf.PROJECT, "map", "osm.json")))
    n = 0
    for i, b in enumerate(data["buildings"]):
        p = b["p"]
        if len(p) < 3:
            continue
        cx = sum(q[0] for q in p) / len(p)
        cy = sum(q[1] for q in p) / len(p)
        if not (rect[0] < cx < rect[2] and rect[1] < cy < rect[3]):
            continue
        h = b.get("h")
        if not h or i in skip_ids:
            continue
        if any(math.hypot(cx - dx, cy - dy) < dr for dx, dy, dr in skip_discs):
            continue
        h = float(h) * scale_h
        minh = float(b.get("minh") or 0)
        roof = b.get("roof")
        roofh = float(b.get("roofh") or 0)
        if roof in ("gabled", "hipped", "mansard") and not roofh:
            Ar, t, x0, x1, y0, y1 = min_rect(p)
            roofh = min(7.0, 0.30 * min(x1 - x0, y1 - y0))
        if roof == "skillion":
            roof, roofh = None, 0
        if roof == "pyramidal" and not roofh:
            roofh = 6.0
        if roof in ("gabled", "hipped", "mansard", "pyramidal"):
            eave = h - roofh
        else:
            eave = h
        if eave <= minh + 0.5:
            continue
        z0 = (pf.gz(cx, cy) - 0.4) if minh <= 0 else minh
        pf.extrude(bm_w, [tuple(q) for q in p], z0, eave, mat=mw, cap=False)
        done = False
        if len(p) <= 12 and roof in ("gabled", "hipped", "mansard", "pyramidal"):
            done = roof_of(bm_r, [tuple(q) for q in p], eave, "hipped" if roof == "mansard" else roof, roofh, mr, mw)
        if not done:
            pf.fill(bm_r, [tuple(q) for q in p], eave + 0.02, mat=mr)
        n += 1
    return n


# ------------------------------------------------------------------ oriented boxes
def obox(bm, c, t, n, s0, s1, d0, d1, z0, z1, mat):
    """Box on a wall: c point on the wall line, t unit along, n unit outward; s along, d outward."""
    cs, cd = (s0 + s1) / 2, (d0 + d1) / 2
    x, y = c[0] + t[0] * cs + n[0] * cd, c[1] + t[1] * cs + n[1] * cd
    pf.cube(bm, (x, y, (z0 + z1) / 2), (s1 - s0, d1 - d0, z1 - z0), rotz=math.atan2(t[1], t[0]), mat=mat)


def otri(bm, c, t, n, s, w, d0, d1, z, hgt, mat):
    """Triangular (gable / pointed head) prism on a wall."""
    pts = []
    for (ss, zz) in ((s - w / 2, z), (s + w / 2, z), (s, z + hgt)):
        for d in (d0, d1):
            pts.append(bm.verts.new((c[0] + t[0] * ss + n[0] * d, c[1] + t[1] * ss + n[1] * d, zz)))
    a0, a1, b0, b1, c0, c1 = pts
    F = bm.faces.new
    for fc in ((a0, b0, c0), (b1, a1, c1)):
        F(fc).material_index = mat
    for fc in ((a0, a1, b1, b0), (b0, b1, c1, c0), (c0, c1, a1, a0)):
        F(fc).material_index = mat


def pinnacle(bm, x, y, z0, w, hbody, hspire, mat, rot=0.0):
    pf.cube(bm, (x, y, z0 + hbody / 2), (w, w, hbody), rotz=rot, mat=mat)
    top = z0 + hbody
    c, s = math.cos(rot), math.sin(rot)
    base = [bm.verts.new((x + (a * c - b * s) * w * .5, y + (a * s + b * c) * w * .5, top)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    tip = bm.verts.new((x, y, top + hspire))
    for i in range(4):
        bm.faces.new((base[i], base[(i + 1) % 4], tip)).material_index = mat


def rot(x, y, a=ROT):
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


# ------------------------------------------------------------------ river front
FRONT = [(63.9, -18), (63.0, -30), (61.3, -36), (61.0, -48), (49.2, -54), (47.9, -66), (46.8, -72), (45.3, -84),
         (44.1, -96), (42.8, -108), (41.4, -120), (40.4, -126), (39.1, -138), (38.4, -144), (37.0, -156), (35.8, -162),
         (35.0, -168), (33.5, -180), (32.6, -192), (31.4, -198), (30.4, -204), (29.4, -210), (28.1, -222), (27.5, -228),
         (26.1, -234), (25.1, -246), (34.9, -252), (34.8, -258), (33.9, -264), (32.7, -270), (32.4, -276), (31.6, -282)]


def river_front(bm, bm_g, bm_w):
    """Repeated Gothic bays along the river front: piers with pinnacles, tracery windows, string courses, parapet."""
    pts = [(x + 0.0, y) for x, y in FRONT]
    # smooth through the middle section: use the straight run between y=-54 and y=-246 for facade bays
    runs = [[(49.2, -54), (25.1, -246)], [(34.9, -252), (31.6, -282)], [(63.9, -18), (61.0, -48)]]
    nb = 0
    for (p0, p1) in runs:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        t = (dx / L, dy / L)
        n = (-t[1], t[0])               # t runs south (down); outward (east) must have +x
        if n[0] < 0:
            n = (-n[0], -n[1])
        obox(bm, p0, t, n, 0, L, -6.0, 0.0, -8.5, 24.0, WALL)           # the river wall itself, from the water (-6.8 m) up
        bays = max(1, int(L / 4.6))
        step = L / bays
        for k in range(bays):
            s_mid = (k + .5) * step
            c = (p0[0] + t[0] * 0, p0[1] + t[1] * 0)
            # piers at bay boundaries
            for kk in (k, k + 1) if k == bays - 1 else (k,):
                s = kk * step
                obox(bm, p0, t, n, s - .5, s + .5, 0, .65, -8.5, 24.0, WALL)
                obox(bm, p0, t, n, s - .62, s + .62, 0, .8, 24.0, 25.0, WALL)
                x, y = p0[0] + t[0] * s + n[0] * .3, p0[1] + t[1] * s + n[1] * .3
                pinnacle(bm, x, y, 25.0, .9, 1.2, 2.6, WALL, rot=math.atan2(t[1], t[0]))
            half = step / 2 - 1.0
            # three window tiers with pointed heads and a mullion
            for z0, z1 in ((2.4, 5.8), (8.3, 14.6), (17.0, 22.0)):
                obox(bm, p0, t, n, s_mid - half, s_mid + half, 0, .08, z0, z1, WIN)
                otri(bm, p0, t, n, s_mid, 2 * half, 0, .08, z1, 1.3, WIN)
                obox(bm, p0, t, n, s_mid - .07, s_mid + .07, .08, .14, z0, z1 + .9, WALL)
                obox(bm, p0, t, n, s_mid - half - .15, s_mid + half + .15, 0, .22, z0 - .22, z0, WALL)
                otri(bm, p0, t, n, s_mid, 2 * half + .3, .08, .2, z1 + .0, 1.55, WALL_D) if False else None
            nb += 1
        # string courses and pierced parapet, one run per bay between the piers (never through them)
        for k in range(bays):
            s0, s1 = k * step + .55, (k + 1) * step - .55
            for z, d, h in ((7.4, .45, .45), (15.9, .45, .4), (24.0, .6, 1.0), (-.2, .5, .5)):
                obox(bm, p0, t, n, s0, s1, 0, d, z, z + h, WALL)
            m = int((s1 - s0) / .75)
            for j in range(m):
                s = s0 + .3 + j * (s1 - s0 - .6) / max(m - 1, 1)
                obox(bm, p0, t, n, s - .12, s + .12, 0.05, .45, 25.0, 26.2, WALL)
    return nb


def fewer_calls():
    """A draw call is one material on one object. Small parts take a near material, so the page stays under 500 calls."""
    for name, swaps in (("Portcullis House", {"pc_black": "pc_bronze"}), ("Westminster Abbey", {"pc_zinc": "pw_slate"}),
                        ("Palace of Westminster", {"pc_zinc": "pw_slate", "pw_canvas_green": "pc_bronze"}),
                        ("Westminster Bridge", {"br_kerb": "br_paving"})):
        ob = bpy.data.objects.get(name)
        if ob is None:
            pf.log("neighbours: fewer_calls: no object %s" % name)
            continue
        names = [m.name if m else "" for m in ob.data.materials]
        for a, b in swaps.items():
            if a in names and b in names:
                i, j = names.index(a), names.index(b)
                for f in ob.data.polygons:
                    if f.material_index == i:
                        f.material_index = j
            else:
                pf.log("neighbours: fewer_calls: %s has no %s and %s" % (name, a, b))


def build(mp):
    before = set(bpy.data.objects)
    ms = mats()
    bm_w, bm_r, bm_f = bmesh.new(), bmesh.new(), bmesh.new()
    VT = (-55.0, -262.0)
    CT = (-9.5, -146.0)
    # the Palace body, the Abbey and the other mapped blocks stay the engine's stand-ins (place.json neighbours: stone walls,
    # slate roofs, no glass); the hand-built parts below stand on and beside them
    n_b = river_front(bm_f, bm_f, bm_w)
    pf.log("neighbours: %d river-front bays" % n_b)
    _obj("Palace of Westminster river front", bm_f, ms)
    bm_w.free()
    bm_r.free()
    data = json.load(open(os.path.join(pf.PROJECT, "map", "osm.json")))

    palace.palace(ms, MI, mp, pf.PROJECT)
    palace.portcullis(ms, MI)
    palace.abbey(ms, MI)
    victoria_tower(ms, VT)
    central_tower(ms, CT)
    westminster_hall(ms, data)
    bridge(ms, data, mp)
    london_eye(ms)
    terrace(ms)
    parliament_square(ms)
    mine = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
    light_windows(mine)
    one_palace(mine)
    floodlight([o for o in bpy.data.objects if o.type == "MESH"])      # the tower (landmark.py, built first) too
    fewer_calls()
    return None


# ------------------------------------------------------------------ the river terrace

def terrace(ms):
    """The palace's terrace: a paved walk about 11 m wide on a stone wall that drops into the Thames, with a parapet and
    marquees (refs; widths, marquee sizes and stripe colours estimated)."""
    bm = bmesh.new()
    green = pf.simple_mat("pw_canvas_green", (0.02, 0.16, 0.07), 0.8)
    p0, p1 = (49.2, -54.0), (25.1, -246.0)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    t = (dx / L, dy / L)
    n = (-t[1], t[0])
    if n[0] < 0:
        n = (-n[0], -n[1])
    at = lambda s, d: (p0[0] + t[0] * s + n[0] * d, p0[1] + t[1] * s + n[1] * d)
    obox(bm, p0, t, n, 0, L, 0.0, 11.2, -8.5, 0.0, WALL)
    obox(bm, p0, t, n, 0, L, 0.0, 11.2, 0.0, 0.2, PAVE)
    obox(bm, p0, t, n, 0, L, 11.2, 11.6, -8.5, 1.15, WALL)                          # river wall and parapet
    obox(bm, p0, t, n, 0, L, 11.05, 11.75, 1.15, 1.32, WALL)                        # coping
    obox(bm, p0, t, n, 0, L, 11.6, 11.9, -5.2, -4.8, WALL)                        # tide ledge
    for k in range(int(L / 9.6) + 1):
        obox(bm, p0, t, n, k * 9.6 - .5 if k else 0, min(L, k * 9.6 + .5), 11.6, 12.0, -8.5, 1.45, WALL)
    slot = ms + [green]                      # the light stripes are the paving stone, the red ones bronze: no more draw calls
    C, RD, GN = PAVE, BRONZE, len(ms)
    for s0, stripe in ((14.0, GN), (46.0, GN), (132.0, RD), (164.0, RD)):
        s1 = s0 + 19.0
        for k in range(5):
            for d in (3.0, 8.8):
                pf.beam(bm, (*at(s0 + k * 4.75, d), 0.2), (*at(s0 + k * 4.75, d), 2.7), .12, .12, mat=WALL)
        m = 12
        for k in range(m):                                                           # striped pitched roof and valance
            a, b = s0 + k * (s1 - s0) / m, s0 + (k + 1) * (s1 - s0) / m
            mi = stripe if k % 2 else C
            for (da, za), (db, zb) in (((2.8, 2.7), (5.9, 3.9)), ((5.9, 3.9), (9.0, 2.7)), ((2.8, 2.35), (2.8, 2.7)), ((9.0, 2.35), (9.0, 2.7))):
                q = [bm.verts.new((*at(a, da), za)), bm.verts.new((*at(b, da), za)), bm.verts.new((*at(b, db), zb)), bm.verts.new((*at(a, db), zb))]
                bm.faces.new(q).material_index = mi
    for k in range(int(L / 8)):                                                      # floodlamps at the wall's foot, lamps on the walk
        pf.glow(*at(4 + k * 8.0, 1.6), 0.2 + 2.6, height=2.6, k=0.35)
    _obj("Palace terrace", bm, slot)


# ------------------------------------------------------------------ Parliament Square
def parliament_square(ms):
    """The lawn's statues and flag poles (the lawn and its planes come from map/osm.json). Positions estimated."""
    bm = bmesh.new()
    spots = [(-122, 20), (-124, -38), (-186, 14), (-186, -8), (-186, -26), (-140, 25), (-158, 25), (-150, -40), (-168, -40)]
    for x, y in spots:
        z = pf.gz(x, y)
        pf.cube(bm, (x, y, z + 1.1), (1.5, 1.5, 2.6), mat=WALL)
        pf.cube(bm, (x, y, z + 2.5), (1.8, 1.8, .2), mat=WALL)
        tmp = bmesh.new()
        pf.lathe(tmp, [(.38, 2.6), (.34, 3.5), (.55, 4.4), (.2, 4.75), (.27, 4.95), (.22, 5.2), (.02, 5.3)], seg=8, mat=BRONZE)
        for v in tmp.verts:
            v.co.x += x
            v.co.y += y
            v.co.z += z
        me = bpy.data.meshes.new("statue")
        tmp.to_mesh(me)
        tmp.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    for k in range(8):
        x, y = -118.5, -34.0 + k * 6.0
        z = pf.gz(x, y)
        pf.beam(bm, (x, y, z), (x, y, z + 12.0), .16, .16, mat=ZINC)
        pf.cube(bm, (x, y, z + 12.1), (.3, .3, .2), mat=BRONZE)
    _obj("Parliament Square statues", bm, ms)


# ------------------------------------------------------------------ draw calls
def one_palace(objs):
    """The palace's hand-built parts share their materials: joined into one mesh they are one draw call per material."""
    names = ("Palace of Westminster", "Victoria Tower", "Central Tower", "Westminster Hall", "Palace terrace", "Parliament Square statues")
    part = sorted((o for o in objs if o.name.startswith(names) and "flag" not in o.name.lower() and not o.parent
                   and not o.animation_data), key=lambda o: o.name)
    if len(part) < 2:
        return
    bpy.ops.object.select_all(action="DESELECT")
    for o in part:
        o.select_set(True)
    bpy.context.view_layer.objects.active = part[0]
    bpy.ops.object.join()
    part[0].name = "Palace of Westminster"
    pf.log("neighbours: %d palace parts joined" % len(part))


# ------------------------------------------------------------------ floodlighting on the page
def floodlight(objs):
    """Warm light from below for the page: the stone's glow is brightest at the foot and fades with height, a little more
    in the recesses between the buttresses. Faces are cut at the band heights (estimated from night photos)."""
    bands = ((9.0, .17), (30.0, .075), (1e9, .038))      # three: each band is a draw call per stone and mesh
    colour = (1.0, 0.50, 0.15)
    made = {}
    for o in objs:
        names = [m.name if m else "" for m in o.data.materials]
        stone = {i for i, nm in enumerate(names) if nm in ("pw_stone", "pw_stone_d", "et_anston", "et_stone_shade")}
        if not stone:
            continue
        mw = o.matrix_world
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for z, _ in bands[:-1]:
            geom = [f for f in bm.faces if f.material_index in stone]
            geom += list({e for f in geom for e in f.edges}) + list({v for f in geom for v in f.verts})
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=mw.inverted() @ Vector((0, 0, z)), plane_no=(0, 0, 1))
        slot = {}
        for f in bm.faces:
            if f.material_index not in stone:
                continue
            zc = (mw @ f.calc_center_median()).z
            b = next(i for i, (top, _) in enumerate(bands) if zc < top)
            key = (f.material_index, b)
            if key not in slot:
                base = o.data.materials[f.material_index]
                k = (base.name, b)
                if k not in made:
                    made[k] = base.copy()
                    made[k].name = "%s_flood%d" % (base.name, b)
                    pf.viewer_emission(made[k], colour, bands[b][1] * (1.3 if base.name.endswith(("_d", "_shade")) else 1.0))
                o.data.materials.append(made[k])
                slot[key] = len(o.data.materials) - 1
            f.material_index = slot[key]
        bm.to_mesh(o.data)
        bm.free()


# ------------------------------------------------------------------ Victoria Tower
def victoria_tower(ms, c):
    bm = bmesh.new()
    W = 11.4                      # half width: 22.8 m, 75 ft
    cx, cy = c
    def at(x, y):
        a, b = rot(x, y)
        return cx + a, cy + b
    def cube(x, y, z, w, d, h, mat=WALL):
        a, b = at(x, y)
        pf.cube(bm, (a, b, z), (w, d, h), rotz=ROT, mat=mat)
    z0 = pf.gz(cx, cy) - 0.5
    cube(0, 0, (z0 + 77) / 2, 2 * W, 2 * W, 77 - z0)                        # shaft to the parapet course
    # corner buttress turrets running up the full height
    for sx in (-1, 1):
        for sy in (-1, 1):
            cube(sx * (W - .2), sy * (W - .2), (z0 + 86) / 2, 3.6, 3.6, 86 - z0)
            x, y = at(sx * (W - .2), sy * (W - .2))
            pinnacle(bm, x, y, 86.0, 2.8, 4.0, 8.0, WALL, rot=ROT)
    for f in range(4):
        a = f * math.pi / 2 + ROT
        t = (math.cos(a), math.sin(a))
        n = (-t[1], t[0])
        ctr = at(0, 0)
        base = (ctr[0] + n[0] * W, ctr[1] + n[1] * W)
        # Sovereign's entrance arch on the west face (f == 2 faces west after ROT) and window tiers elsewhere
        if f == 2:
            obox(bm, base, t, n, -4.2, 4.2, 0, .2, z0, z0 + 15.0, WALL_D)
            otri(bm, base, t, n, 0, 8.4, 0, .2, z0 + 15.0, 5.0, WALL_D)
            obox(bm, base, t, n, -2.8, 2.8, .2, .3, z0, z0 + 12.0, WIN)
            otri(bm, base, t, n, 0, 5.6, .2, .3, z0 + 12.0, 3.4, WIN)
        for tier, (za, zb) in enumerate(((9.0, 15.0), (19.0, 26.0), (33.0, 39.0), (45.0, 51.0), (57.0, 63.0), (67.0, 73.0))):
            for k in (-1, 0, 1):
                s = k * 5.0
                obox(bm, base, t, n, s - 1.2, s + 1.2, 0, .15, za, zb, WIN)
                otri(bm, base, t, n, s, 2.4, 0, .15, zb, 1.6, WIN)
                obox(bm, base, t, n, s - 1.5, s + 1.5, 0, .35, za - .3, za, WALL)
        for z in (30.0, 42.0, 54.0, 64.0, 74.0, 77.0):
            obox(bm, base, t, n, -W + 1.0, W - 1.0, 0, .6, z, z + .6, WALL)
        for k in range(14):                                               # pierced parapet
            s = -W + 1.2 + k * (2 * W - 2.4) / 13
            obox(bm, base, t, n, s - .3, s + .3, 0, .6, 77.6, 79.0, WALL)
    # central iron-roofed crown and flagstaff
    cube(0, 0, 78.2, 2 * W - 3, 2 * W - 3, 2.4, WALL)
    a, b = at(0, 0)
    tmp = bmesh.new()
    pf.lathe(tmp, [(10.6, 78.9), (7.8, 83.0), (3.1, 88.0), (1.0, 92.0)], seg=4, mat=ROOF, cap_top=True)
    bmesh.ops.rotate(tmp, verts=tmp.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(ROT + math.pi / 4, 3, "Z"))
    bmesh.ops.translate(tmp, verts=tmp.verts, vec=(a, b, 0))
    _obj("Victoria Tower crown", tmp, ms)
    pf.beam(bm, (a, b, 91.8), (a, b, 98.5), .16, .16, mat=GOLD)
    if hasattr(pf, "flag"):          # the Union Flag, flown daily; its size here is an estimate from photos (6.4 x 3.2 m)
        pf.flag((a, b, 95.0), (a, b, 98.2), 6.4, "assets/flag_union.png", name="Victoria Tower flag")
    _obj("Victoria Tower", bm, ms)


# ------------------------------------------------------------------ Central Tower
def central_tower(ms, c):
    bm = bmesh.new()
    cx, cy = c
    z0 = 24.0
    # octagonal stone stage and drum (Central Lobby roof at about 24 m), then the lead spire to 91 m
    pf.lathe(bm, [(7.4, z0 - 1.0), (7.4, z0 + 1.2), (6.4, z0 + 1.4), (6.4, z0 + 13.0), (5.6, z0 + 13.0), (5.6, z0 + 15.0)], seg=8, mat=WALL)
    for v in bm.verts:
        v.co.x += cx
        v.co.y += cy
    # after the shift: added before it, the block moved to twice its place and stood blank beside Victoria Tower
    pf.cube(bm, (cx, cy, (pf.gz(cx, cy) - .5 + z0) / 2), (21.0, 21.0, z0 - pf.gz(cx, cy) + .5), rotz=ROT, mat=WALL)   # Central Lobby block
    # the stone lantern: eight piers round a dark core between two cornices, then the stone spire
    fm = bmesh.new()
    pf.lathe(fm, [(5.6, z0 + 15.0), (5.6, z0 + 16.0), (3.2, z0 + 16.2), (3.2, z0 + 29.0), (5.0, z0 + 29.4), (5.0, z0 + 30.4),
                  (3.7, z0 + 30.6), (2.5, 66.0), (1.3, 79.0), (.75, 85.0), (.12, 91.0)], seg=8, mat=WALL)
    for f in fm.faces:
        c = f.calc_center_median()
        if z0 + 16.3 < c.z < z0 + 28.9:
            f.material_index = WIN
    for v in fm.verts:
        v.co.x += cx
        v.co.y += cy
    # windows on the octagonal stage: dark lancets on each of the 8 faces
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        for k in (-1, 0, 1):
            ang = a + k * 0.16
            x, y = cx + 6.45 * math.cos(ang), cy + 6.45 * math.sin(ang)
            pf.cube(bm, (x, y, z0 + 8.0), (.9, .3, 7.0), rotz=ang, mat=WIN)
            x, y = cx + 7.55 * math.cos(a), cy + 7.55 * math.sin(a)
        pinnacle(bm, cx + 6.95 * math.cos(a + math.pi / 8), cy + 6.95 * math.sin(a + math.pi / 8), z0 + 1.2, .9, 12.0, 3.5, WALL, rot=a + math.pi / 8)
    for i in range(8):
        a = i * math.pi / 4
        px, py = cx + 4.5 * math.cos(a), cy + 4.5 * math.sin(a)
        pf.beam(fm, (px, py, z0 + 15.8), (px, py, z0 + 29.6), 1.0, 1.0, mat=WALL)                    # piers
        pinnacle(fm, cx + 4.9 * math.cos(a), cy + 4.9 * math.sin(a), z0 + 30.0, .7, 2.6, 4.0, WALL, rot=a)
        pf.beam(fm, (cx + 3.7 * math.cos(a), cy + 3.7 * math.sin(a), z0 + 30.6), (cx + .2 * math.cos(a), cy + .2 * math.sin(a), 90.5), .3, .3, mat=WALL)   # ribs
    _obj("Central Tower base", bm, ms)
    _obj("Central Tower spire", fm, ms)


# ------------------------------------------------------------------ Westminster Hall
def _in_other(data, x, y, skip, margin=2.2):
    """True when (x, y) lies inside (or within margin of) another mapped building, so a wall buttress would sink into it."""
    for i, b in enumerate(data["buildings"]):
        if i in skip:
            continue
        p = b["p"]
        xs = [q[0] for q in p]
        ys = [q[1] for q in p]
        if x < min(xs) - margin or x > max(xs) + margin or y < min(ys) - margin or y > max(ys) + margin:
            continue
        for dx, dy in ((0, 0), (margin, 0), (-margin, 0), (0, margin), (0, -margin)):
            inside = False
            qx, qy = x + dx, y + dy
            j = len(p) - 1
            for k2 in range(len(p)):
                if (p[k2][1] > qy) != (p[j][1] > qy) and qx < (p[j][0] - p[k2][0]) * (qy - p[k2][1]) / (p[j][1] - p[k2][1]) + p[k2][0]:
                    inside = not inside
                j = k2
            if inside:
                return True
    return False


def westminster_hall(ms, data):
    b = data["buildings"][2026]
    p = [tuple(q) for q in b["p"]]
    A, t, x0, x1, y0, y1 = min_rect(p)
    bm = bmesh.new()
    c, s = math.cos(t), math.sin(t)
    def back(u, v):
        return u * c - v * s, u * s + v * c
    cu, cv = (x0 + x1) / 2, (y0 + y1) / 2
    cx, cy = back(cu, cv)
    zg = pf.gz(cx, cy) - 0.4
    long_u = (x1 - x0) >= (y1 - y0)
    L, Wd = (x1 - x0, y1 - y0) if long_u else (y1 - y0, x1 - x0)
    ang = t if long_u else t + math.pi / 2
    tv = (math.cos(ang), math.sin(ang))
    nv = (-tv[1], tv[0])
    ctr = (cx, cy)
    EAVE, RIDGE = 19.5, 28.0
    # walls with a buttress every 5 m, window above each bay
    pf.cube(bm, (cx, cy, (zg + EAVE) / 2), (L, Wd, EAVE - zg), rotz=ang, mat=WALL)
    nb = int(L / 5.0)
    for side in (-1, 1):
        base = (cx + nv[0] * side * Wd / 2, cy + nv[1] * side * Wd / 2)
        nn = (nv[0] * side, nv[1] * side)
        tt = (tv[0], tv[1])
        for k in range(nb):
            sp = -L / 2 + k * L / nb
            bx, by = base[0] + tt[0] * sp + nn[0] * .5, base[1] + tt[1] * sp + nn[1] * .5
            if k >= 1 and not _in_other(data, bx, by, (2026, 25)):
                obox(bm, base, tt, nn, sp - .5, sp + .5, 0, 1.0, zg, EAVE + .6, WALL)
                pinnacle(bm, bx, by, EAVE + .6, .8, .8, 2.6, WALL, rot=ang)
            sm = sp + L / nb / 2
            obox(bm, base, tt, nn, sm - 1.0, sm + 1.0, 0, .1, 9.0, 17.0, WIN)
            otri(bm, base, tt, nn, sm, 2.0, 0, .1, 17.0, 1.6, WIN)
        obox(bm, base, tt, nn, -L / 2, L / 2, 0, .45, EAVE - .6, EAVE, WALL)
    # gabled roof: slate, ridge along the hall, 28 m
    rm = bmesh.new()
    def P(sl, sd, z):
        return rm.verts.new((cx + tv[0] * sl + nv[0] * sd, cy + tv[1] * sl + nv[1] * sd, z))
    hl = L / 2
    hw = Wd / 2 + .3
    r0, r1 = P(-hl, 0, RIDGE), P(hl, 0, RIDGE)
    c0, c1, c2, c3 = P(-hl, -hw, EAVE), P(hl, -hw, EAVE), P(hl, hw, EAVE), P(-hl, hw, EAVE)
    rm.faces.new((c0, c1, r1, r0)).material_index = ROOF
    rm.faces.new((c2, c3, r0, r1)).material_index = ROOF
    rm.faces.new((c3, c0, r0)).material_index = WALL
    rm.faces.new((c1, c2, r1)).material_index = WALL
    # north gable (the end facing New Palace Yard): big window flanked by two towers
    end = max((1, -1), key=lambda sgn: sgn * (tv[1]))      # the end with larger y
    base = (cx + tv[0] * end * hl, cy + tv[1] * end * hl)
    nn = (tv[0] * end, tv[1] * end)
    tt = (-nn[1], nn[0])
    obox(bm, base, tt, nn, -3.0, 3.0, 0, .12, 6.0, 20.0, WIN)
    otri(bm, base, tt, nn, 0, 6.0, 0, .12, 20.0, 4.5, WIN)
    for sd in (-1, 1):
        px = base[0] + tt[0] * sd * (Wd / 2 - 2.6) + nn[0] * 1.8
        py = base[1] + tt[1] * sd * (Wd / 2 - 2.6) + nn[1] * 1.8
        pf.cube(bm, (px, py, (zg + 26.0) / 2), (3.6, 3.6, 26.0 - zg), rotz=ang, mat=WALL)
        pinnacle(bm, px, py, 26.0, 3.0, .8, 8.0, WALL, rot=ang)
    _obj("Westminster Hall", bm, ms)
    _obj("Westminster Hall roof", rm, ms)


# ------------------------------------------------------------------ Westminster Abbey
def abbey(ms):
    bw, br = bmesh.new(), bmesh.new()
    n = masses(bw, br, ABBEY_RECT, set(), [], ABBEY, ABBEY_R)
    pf.log("neighbours: %d Abbey masses from the map" % n)
    _obj("Westminster Abbey", bw, ms)
    _obj("Westminster Abbey roofs", br, ms)


def _engine_deck(mp):
    """The deck height the engine drapes the mapped bridge at (pf_city.deck_drape): banks' height, water + 1.5 at least."""
    best = None
    for kind, w, run in (getattr(mp, "bridges", None) or []):
        mid = run[len(run) // 2]
        if abs(mid[1] - 18) < 40 and 80 < mid[0] < 300 and (best is None or w > best[1]):
            best = (run, w)
    if best is None:
        pf.log("neighbours: no engine bridge found, deck guessed")
        return 1.0, 1.0
    run = best[0]
    def bank(e, d):
        ux, uy = e[0] - d[0], e[1] - d[1]
        L = max(math.hypot(ux, uy), 1e-6)
        ux, uy = ux / L, uy / L
        return max(pf.gz(e[0] + ux * k, e[1] + uy * k) for k in (0.0, 6.0, 12.0, 24.0))
    mid = run[len(run) // 2]
    zw = pf.gz(mid[0], mid[1], "z") + 1.5
    z0 = max(bank(run[0], run[1]), zw)
    z1 = max(bank(run[-1], run[-2]), zw)
    pf.log("neighbours: engine bridge deck %.2f -> %.2f m (run %d pts, width %.1f)" % (z0, z1, len(run), best[1]))
    return z0, z1


# ------------------------------------------------------------------ Westminster Bridge
# Seven cast-iron arches, painted green, with a trefoil-pierced parapet and three-globe lamps, 26 m wide
# (https://en.wikipedia.org/wiki/Westminster_Bridge; refs/cc_24_commons.jpg). The engine drapes each mapped way of a
# bridge on its own, which gave a broken road and pavements a metre apart, so the whole deck is built here instead.
BR_X0, BR_X1 = 69.0, 318.0
APRONS, APRON_HALF = ((40.0, BR_X0 + 0.5), (BR_X1 - 0.5, 348.0)), 18.0       # the paved quay ends (estimate)
BR_ROAD, BR_HALF = 8.0, 13.0        # half widths: carriageway with cycle lanes, and the whole deck (split estimated)
BR_KERB = 0.16                      # pavement above the reference level: the height the engine stands mapped walkers on


def br_y(x):
    """The bridge's centre line: straight, on the mapped road."""
    return 22.0 + (11.2 - 22.0) * (x - BR_X0) / (BR_X1 - BR_X0)


def br_over(x, y, m=15.5):
    return BR_X0 < x < BR_X1 and abs(y - br_y(x)) < m


def on_apron(x, y):
    return any(a < x < b and abs(y - br_y(x)) < APRON_HALF for a, b in APRONS)


def _clear_engine_deck(mp):
    """Take away what the engine laid where the bridge stands: its decks, road ribbons, lamps and any tree."""
    for name in ("bridges", "roads", "areas", "grass_hedges", "rails", "street_lamps"):
        o = bpy.data.objects.get(name)
        if o is None or o.type != "MESH":
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for x in (BR_X0, BR_X1):                                   # cut long faces at the abutments first
            near = [f for f in bm.faces if br_over(x, f.calc_center_median().y, 40.0) or
                    (min(v.co.x for v in f.verts) < x < max(v.co.x for v in f.verts) and abs(f.verts[0].co.y - br_y(x)) < 40.0)]
            geom = list({g for f in near for g in [f, *f.edges, *f.verts]})
            if geom:
                bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(x, 0.0, 0.0), plane_no=(1.0, 0.0, 0.0))
        if name != "bridges":          # these meshes are still a few big flat faces: cut them on the apron's four edges first
            k = br_y(1.0) - br_y(0.0)
            for a, b in APRONS:
                for co, no in (((a, 0, 0), (1, 0, 0)), ((b, 0, 0), (1, 0, 0)),
                               ((0, br_y(0.0) - APRON_HALF, 0), (-k, 1, 0)), ((0, br_y(0.0) + APRON_HALF, 0), (-k, 1, 0))):
                    near = []
                    for f in bm.faces:
                        xs, ys = [v.co.x for v in f.verts], [v.co.y for v in f.verts]
                        if min(xs) < b and max(xs) > a and min(ys) < br_y(a) + APRON_HALF and max(ys) > br_y(b) - APRON_HALF:
                            near.append(f)
                    geom = list({g for f in near for g in [f, *f.edges, *f.verts]})
                    if geom:
                        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=Vector(no).normalized())
        dead = [f for f in bm.faces if br_over(f.calc_center_median().x, f.calc_center_median().y) or
                (name == "bridges" and 48.0 < f.calc_center_median().x < 338.0 and        # stray deck ends on the quays
                 abs(f.calc_center_median().y - br_y(f.calc_center_median().x)) < 20.0)]
        if name != "bridges":                                      # the quay ends are paved anew
            seen = set(dead)
            dead += [f for f in bm.faces if f not in seen and on_apron(f.calc_center_median().x, f.calc_center_median().y)]
        bmesh.ops.delete(bm, geom=dead, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    mp.bridges = [b for b in mp.bridges if not br_over(*b[2][len(b[2]) // 2][:2], 30.0)]      # nothing left to drape on them
    mp.lamps = [t for t in getattr(mp, "lamps", []) if not br_over(t[0], t[1])]
    keep = list(getattr(mp, "keep_rects", ()))
    for k in range(int((BR_X1 - BR_X0) / 20) + 1):                  # no tree grows out of the deck
        xa, xb = BR_X0 + 20 * k, min(BR_X0 + 20 * k + 20, BR_X1)
        keep.append((xa, br_y(xb) - 15.0, xb, br_y(xa) + 15.0))
    for a, b in APRONS:
        keep.append((a, br_y(b) - APRON_HALF - 1.0, b, br_y(a) + APRON_HALF + 1.0))
    mp.keep_rects = keep


def _level_ground(deck):
    """Cars and walkers stand on the terrain's "dry" field: set it to the deck across the bridge and its ends."""
    if not pf.TERRAIN:
        return
    for key in ("fine", "coarse"):
        g = pf.TERRAIN.get(key)
        if not g:
            continue
        for j in range(g["ny"]):
            y = g["y0"] + j * g["step"]
            for i in range(g["nx"]):
                x = g["x0"] + i * g["step"]
                far = max(APRONS[0][0] - x, x - APRONS[1][1], abs(y - br_y(x)) - APRON_HALF, 0.0)
                if far < 12.0:          # the streets round the quay ends slope up to them over 12 m
                    t = far / 12.0
                    g["dry"][j, i] = g["dry"][j, i] * t + deck(x) / pf.TERRAIN["scale"] * (1.0 - t)
    o = bpy.data.objects.get("ground")      # the ground mesh is already built: bring its land up to the quay ends too
    if o is None:
        return
    for v in o.data.vertices:
        x, y = v.co.x, v.co.y
        far = max(APRONS[0][0] - x, x - APRONS[1][1], abs(y - br_y(x)) - APRON_HALF, 0.0)
        if far == 0.0 and not BR_X0 + 1.0 < x < BR_X1 - 1.0:
            v.co.z = min(v.co.z, deck(x) - 0.3)        # never up through the paving
        if far < 12.0 and v.co.z > -2.0 and not BR_X0 + 1.0 < x < BR_X1 - 1.0:      # land only, never the river bed
            want = deck(x) - (0.3 if far == 0.0 else 0.08)
            if want > v.co.z:
                v.co.z += (want - v.co.z) * (1.0 - far / 12.0)


def _trefoil_panel(bm, P, d0, d1, w, z0, h, mat):
    """One parapet panel with a trefoil opening. P(s, d, z): s along the bridge, d through the parapet."""
    lobes = [(w / 2 + 0.13 * math.cos(a), z0 + h * 0.52 + 0.13 * math.sin(a)) for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
    cx, cz, hole = w / 2, z0 + h * 0.52, []
    for k in range(24):
        a = 2 * math.pi * k / 24
        ux, uz, far = math.cos(a), math.sin(a), 0.0
        for lx, lz in lobes:                                        # the farthest way out of any of three circles
            bx, bz = lx - cx, lz - cz
            along = bx * ux + bz * uz
            under = 0.17 ** 2 - (bx * bx + bz * bz - along * along)
            if under >= 0:
                far = max(far, along + math.sqrt(under))
        hole.append((cx + ux * far, cz + uz * far))
    outer = [(0.0, z0), (w, z0), (w, z0 + h), (0.0, z0 + h)]
    flat = outer + hole
    tris = tessellate_polygon([[Vector((x, z, 0.0)) for x, z in outer], [Vector((x, z, 0.0)) for x, z in hole]])
    for d, flip in ((d0, False), (d1, True)):
        vs = [bm.verts.new(P(x, d, z)) for x, z in flat]
        for t in tris:
            bm.faces.new([vs[i] for i in (t[::-1] if flip else t)]).material_index = mat
    for i in range(len(hole)):                                      # the sides of the opening
        (x0, za), (x1, zb) = hole[i], hole[(i + 1) % len(hole)]
        bm.faces.new([bm.verts.new(p) for p in (P(x0, d0, za), P(x1, d0, zb), P(x1, d1, zb), P(x0, d1, za))]).material_index = mat


def bridge(ms, data, mp=None):
    d_a, d_b = _engine_deck(mp)

    def deck_z(x):
        return d_a + (d_b - d_a) * (max(BR_X0, min(BR_X1, x)) - BR_X0) / (BR_X1 - BR_X0)
    _clear_engine_deck(mp)
    _level_ground(deck_z)
    spans = [30.5, 33.5, 36.6, 38.6, 36.6, 33.5, 30.5]
    L = BR_X1 - BR_X0
    piers = [BR_X0]
    for s_ in spans:
        piers.append(piers[-1] + s_ * L / sum(spans))
    zwater, zk, B = -6.8, BR_KERB, BR_HALF            # the engine's Thames is one sheet at -6.8 m
    bm = bmesh.new()
    GRN, PIER, GLOW, ASPH, PAV, KERB, PAINT = range(7)

    def strip(xa, xb, o0, o1, za, zb, mat):
        """A level strip between offsets o0 < o1 from the centre line, za and zb above the deck."""
        v = [bm.verts.new((x, br_y(x) + o, deck_z(x) + z)) for x, o, z in ((xa, o0, za), (xb, o0, za), (xb, o1, zb), (xa, o1, zb))]
        bm.faces.new(v).material_index = mat

    n = 50
    for k in range(n):
        xa, xb = BR_X0 + L * k / n, BR_X0 + L * (k + 1) / n
        strip(xa, xb, -BR_ROAD, BR_ROAD, 0.05, 0.05, ASPH)
        for sd in (-1, 1):
            strip(xa, xb, min(sd * BR_ROAD, sd * B), max(sd * BR_ROAD, sd * B), zk, zk, PAV)
            face = [(xa, sd * BR_ROAD, 0.05), (xb, sd * BR_ROAD, 0.05), (xb, sd * BR_ROAD, zk), (xa, sd * BR_ROAD, zk)]
            v = [bm.verts.new((x, br_y(x) + o, deck_z(x) + z)) for x, o, z in face]
            bm.faces.new(v if sd > 0 else v[::-1]).material_index = KERB
            for off in (5.6, 7.7):                                  # cycle lane and edge lines
                strip(xa, xb, sd * off - 0.07, sd * off + 0.07, 0.065, 0.065, PAINT)
        strip(xb, xa, -B, B, -0.9, -0.9, GRN)                       # the underside, facing down
    k = BR_X0 + 3.0
    while k < BR_X1 - 6.0:                                          # centre line
        strip(k, k + 3.0, -0.08, 0.08, 0.065, 0.065, PAINT)
        k += 9.0
    for side in (-1, 1):
        y_at = lambda x, d, side=side: br_y(x) + side * (B + d)
        for xa, xb in zip(piers, piers[1:]):                        # the arched fascia of each span
            m = 20
            def hz(x):
                u = max(0.0, min(1.0, (x - xa) / (xb - xa)))
                return zwater + 0.3 + (deck_z(x) - 1.0 - zwater - 0.3) * math.sin(math.pi * u) ** 0.55
            for i in range(m):
                x0, x1 = xa + (xb - xa) * i / m, xa + (xb - xa) * (i + 1) / m
                for d in (0.0, -0.5):
                    v = [bm.verts.new((x, y_at(x, d), z)) for x, z in ((x0, hz(x0)), (x1, hz(x1)), (x1, deck_z(x1) + zk), (x0, deck_z(x0) + zk))]
                    bm.faces.new(v if (side > 0) == (d == 0.0) else v[::-1]).material_index = GRN
                v = [bm.verts.new((x, y_at(x, d), hz(x))) for x, d in ((x0, -0.5), (x1, -0.5), (x1, 0.0), (x0, 0.0))]
                bm.faces.new(v if side > 0 else v[::-1]).material_index = GRN
                pf.beam(bm, (x0, y_at(x0, 0.12), hz(x0) + 0.25), (x1, y_at(x1, 0.12), hz(x1) + 0.25), 0.22, 0.45, mat=GRN)   # the rib
        count = int(L / 0.83)
        step = L / count
        for i in range(count):
            x = BR_X0 + i * step
            P = lambda s, d, z, x=x: (x + s, y_at(x + s, d), deck_z(x + s) + zk + z)
            _trefoil_panel(bm, P, -0.28, -0.06, step, 0.12, 0.86, GRN)
        for i in range(n):                                          # plinth, handrail and the string course
            x0, x1 = BR_X0 + L * i / n, BR_X0 + L * (i + 1) / n
            for z, d, w, h in ((0.06, -0.17, 0.36, 0.12), (1.04, -0.17, 0.34, 0.13), (-0.12, 0.14, 0.3, 0.24)):
                pf.beam(bm, (x0, y_at(x0, d), deck_z(x0) + zk + z), (x1, y_at(x1, d), deck_z(x1) + zk + z), w, h, mat=GRN)
        lamp_x = sorted(piers + [(a + b) / 2 for a, b in zip(piers, piers[1:])])
        for x in lamp_x:                                            # a pier block, its post and three globes
            x = min(max(x, BR_X0 + 0.5), BR_X1 - 0.5)
            y, z = y_at(x, -0.17), deck_z(x) + zk
            pf.cube(bm, (x, y, z + 0.62), (0.62, 0.5, 1.24), mat=GRN)
            pf.beam(bm, (x, y, z + 1.2), (x, y, z + 3.9), 0.16, 0.16, mat=GRN)
            pf.beam(bm, (x - 0.55, y, z + 3.25), (x + 0.55, y, z + 3.25), 0.09, 0.09, mat=GRN)
            if hasattr(pf, "glow"):
                pf.glow(x, y, z + 3.6, height=3.6, k=0.8)
            for gx, gz_ in ((-0.55, 3.52), (0.55, 3.52), (0.0, 4.15)):
                got = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.25, matrix=Matrix.Translation((x + gx, y, z + gz_)))
                for f in {f for v in got["verts"] for f in v.link_faces}:
                    f.material_index = GLOW
    for xp in piers[1:-1]:
        pf.cube(bm, (xp, br_y(xp), (zwater - 2 + deck_z(xp) - 0.9) / 2), (4.0, 2 * B - 0.4, deck_z(xp) - 0.9 - zwater + 2), mat=PIER)
    for xa, xb in APRONS:          # the two quay ends: one level paved table, the mapped streets straight across it in asphalt
        def sheet(x0, x1, z, mat):
            strip(x0, x1, -APRON_HALF, APRON_HALF, z, z, mat)
        nx = int((xb - xa) / 3.0) + 1
        for i in range(nx):
            sheet(xa + (xb - xa) * i / nx, xa + (xb - xa) * (i + 1) / nx, 0.04, PAV)
        for r in mp.roads:
            if r["foot"] or r["bridge"]:
                continue
            for (px, py, *_), (qx, qy, *_) in zip(r["p"], r["p"][1:]):
                m = int(math.hypot(qx - px, qy - py) / 1.5) + 1
                for i in range(m):
                    ax, ay = px + (qx - px) * i / m, py + (qy - py) * i / m
                    bx, by = px + (qx - px) * (i + 1) / m, py + (qy - py) * (i + 1) / m
                    d = math.hypot(bx - ax, by - ay)
                    if d < 0.01:
                        continue
                    nx_, ny_ = -(by - ay) / d * r["w"] / 2, (bx - ax) / d * r["w"] / 2
                    q = [(ax - nx_, ay - ny_), (bx - nx_, by - ny_), (bx + nx_, by + ny_), (ax + nx_, ay + ny_)]
                    if all(xa <= x <= xb and abs(y - br_y(x)) <= APRON_HALF for x, y in q):
                        bm.faces.new([bm.verts.new((x, y, deck_z(x) + 0.055)) for x, y in q]).material_index = ASPH
        strip(xa, xb, -BR_ROAD, BR_ROAD, 0.07, 0.07, ASPH)          # the bridge's own carriageway runs on to the quay
        for off in (-7.7, 7.7, 0.0):
            strip(xa, xb, off - 0.07, off + 0.07, 0.085, 0.085, PAINT)
        end, out = (xa, -1.0) if xa < BR_X0 else (xb, 1.0)          # the landward end: a paved slope down to the streets,
        for i in range(6):                                          # under their own paving, so no gap shows the wall
            for j in range(18):
                q = [(end + out * 2.0 * (i + u), br_y(end + out * 2.0 * (i + u)) - APRON_HALF + 2.0 * (j + v)) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
                f = bm.faces.new([bm.verts.new((x, y, pf.gz(x, y) + 0.03)) for x, y in q])
                f.material_index = PAV
                f.normal_update()
                if f.normal.z < 0:
                    f.normal_flip()
        rim = [(xa, -APRON_HALF), (xb, -APRON_HALF), (xb, APRON_HALF), (xa, APRON_HALF)]
        for (x0, o0), (x1, o1) in zip(rim, rim[1:] + rim[:1]):      # stone walls down
            bm.faces.new([bm.verts.new((x, br_y(x) + o, z)) for x, o, z in
                          ((x0, o0, zwater - 2), (x1, o1, zwater - 2), (x1, o1, deck_z(x1) + 0.04), (x0, o0, deck_z(x0) + 0.04))]).material_index = PIER
    extra = [pf.simple_mat("br_asphalt", (0.05, 0.05, 0.055), 0.8), pf.simple_mat("br_paving", (0.30, 0.28, 0.25), 0.85),
             pf.simple_mat("br_kerb", (0.45, 0.45, 0.43), 0.8), pf.simple_mat("br_paint", (0.55, 0.55, 0.52), 0.7)]
    _obj("Westminster Bridge", bm, [ms[GREEN], ms[WALL_D], ms[CAPS]] + extra)
    if hasattr(pf, "walk"):          # the two pavements are crowded day-long; how many is an estimate
        for side in (-1, 1):
            pf.walk([(x, br_y(x) + side * 10.3, deck_z(x) + zk) for x in (BR_X0 + 3, 193.5, BR_X1 - 3)], people=70, width=3.0)


# ------------------------------------------------------------------ London Eye
def london_eye(ms):
    bm, wheel = bmesh.new(), bmesh.new()          # the wheel turns, its A-frame stands
    cx, cy = 344.0, 292.0
    R = 60.0
    hubz = 69.0
    ang = math.radians(10 + 90)         # wheel plane runs along the river bank, facing the Thames (west)
    tv = (math.cos(ang), math.sin(ang))
    nv = (-tv[1], tv[0])
    def pt(u, v, d=0.0):
        return (cx + tv[0] * u + nv[0] * d, cy + tv[1] * u + nv[1] * d, hubz + v)
    for d in (-1.4, 1.4):
        # rim as a polygon ring of beams
        N = 64
        for i in range(N):
            a0, a1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
            pf.beam(wheel, pt(R * math.cos(a0), R * math.sin(a0), d), pt(R * math.cos(a1), R * math.sin(a1), d), .5, .5, mat=0)
    for i in range(32):
        a = 2 * math.pi * i / 32
        for d in (-1.4, 1.4):
            pf.beam(wheel, pt(1.2 * math.cos(a), 1.2 * math.sin(a), d * .3), pt((R - .3) * math.cos(a), (R - .3) * math.sin(a), d), .08, .08, mat=0)
        pf.beam(wheel, pt(R * math.cos(a), R * math.sin(a), -1.4), pt(R * math.cos(a), R * math.sin(a), 1.4), .3, .3, mat=0)
    # 32 egg capsules on the river side of the rim
    for i in range(32):
        a = 2 * math.pi * (i + .5) / 32
        x, y, z = pt((R + 1.1) * math.cos(a), (R + 1.1) * math.sin(a), 2.4)
        # a pod round about the wheel's axle, so it looks the same however far the wheel has turned
        turn = Matrix.Rotation(ang, 3, "Z")
        got = bmesh.ops.create_icosphere(wheel, subdivisions=2, radius=1.0, matrix=Matrix.Translation((x, y, z)) @ turn.to_4x4() @ Matrix.Diagonal((1.9, 2.6, 1.9, 1.0)))
        for face in {fc for v in got["verts"] for fc in v.link_faces}:
            face.material_index = 1
    # hub and the A-frame cantilever leg
    pf.beam(wheel, pt(0, 0, -3), pt(0, 0, 3), 3.0, 3.0, mat=0)
    for sd in (-1, 1):
        pf.beam(bm, (cx - tv[0] * 0 + nv[0] * sd * 4.5 - nv[0] * 0, cy + nv[1] * sd * 4.5, 0.0), pt(0, 0, 0), .9, .9, mat=0) if False else None
    base_a = (cx + tv[0] * -26, cy + tv[1] * -26, 0.0)
    base_b = (cx + tv[0] * 26, cy + tv[1] * 26, 0.0)
    for d in (-3.0, 3.0):
        pf.beam(bm, (base_a[0] + nv[0] * d, base_a[1] + nv[1] * d, 0.0), pt(0, 0, d * .3), 1.1, 1.1, mat=0)
        pf.beam(bm, (base_b[0] + nv[0] * d, base_b[1] + nv[1] * d, 0.0), pt(0, 0, d * .3), 1.1, 1.1, mat=0)
    mats_e = [ms[STEEL], ms[CAPS]]
    _obj("London Eye", bm, mats_e)
    pf.mesh_obj("London Eye wheel", wheel, mats_e)
    if hasattr(pf, "spin"):          # one turn in about 30 minutes (https://en.wikipedia.org/wiki/London_Eye). Clockwise as seen
        # from the river: anticlockwise from the South Bank (https://colwoodwheelworks.co.uk/the-london-eye-millennium-wheel/),
        # a secondary source; the axis here points to the river, so the turn is negative.
        pf.spin(bpy.data.objects["London Eye wheel"], (cx, cy, hubz), (nv[0], nv[1], 0.0), rpm=-1.0 / 30.0)
