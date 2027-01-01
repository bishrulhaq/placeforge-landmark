"""The streets round the Palace of Westminster, drawn as Westminster is: Portland stone, London stock brick and red
brick, 3 to 8 storeys, slate or lead roofs with chimney stacks, sash windows as real geometry near the tower.

Why this file exists. The engine draws every mapped footprint as a flat-roofed slab with a shader window grid (a
repeating bay, 65 % glass: the office-block look) and guesses heights for unmapped buildings. For Westminster that
turned the Palace, Portcullis House, the Abbey and the whole of Whitehall into blue-windowed slabs. Here we take over,
from the project folder only (the skill is untouched), the way the Pisa project did:

  * `install()` replaces `pf_city.osm_buildings` (called by the city builder before landmark.py's neighbours run) with a
    generator that turns each mapped footprint into a house: walls in stone or brick, real window geometry (frames and
    dark glazing, a few lit warm at night), cornices, pitched or lead roofs, chimneys. Mapped `building:material`
    decides brick / stone / glass; glass is drawn only where the map says it is glass.
  * the far ring is wrapped: far buildings are capped and get pitched roofs.
  * everything the project builds by hand (Palace masses, Portcullis House, the Abbey, towers, Hall, Eye) is skipped here.
  * the Westminster Bridge approach in the terrain's "dry" field is raised, so the engine's deck, the road and the
    vehicles on it sit at street level instead of in the river's smoothed bank (see lift_bridge()).
"""
import math, random, os, json
import bmesh, bpy
import pf_core as pf
import pf_city
from pf_core import cfg

FL = 3.5                 # storey height


def lin(r, g, b):
    return tuple((c / 255.0) ** 2.2 for c in (r, g, b))


STOCK = [(lin(176, 150, 104), 3.0), (lin(168, 140, 96), 2.0), (lin(186, 160, 114), 2.0), (lin(160, 134, 98), 1.0)]
RED = [(lin(150, 76, 56), 3.0), (lin(138, 66, 50), 2.0), (lin(162, 88, 62), 1.5)]
STONE = [(lin(214, 202, 176), 3.0), (lin(224, 214, 190), 2.0), (lin(204, 192, 166), 2.0)]
STUCCO = [(lin(228, 222, 208), 3.0), (lin(220, 212, 194), 1.5)]
GREYSTONE = [(lin(158, 152, 142), 2.0), (lin(146, 142, 134), 1.5)]
GLASSWALL = [(lin(122, 126, 124), 2.0), (lin(104, 110, 112), 1.0)]
PALETTES = {"stock": STOCK, "red": RED, "stone": STONE, "stucco": STUCCO, "grey": GREYSTONE, "glass": GLASSWALL}
SLATE = [(lin(70, 74, 82), 4.0), (lin(58, 62, 70), 3.0), (lin(82, 86, 92), 1.5), (lin(172, 94, 66), 0.6)]
NAMED = {"county hall": ("stone", lin(218, 210, 188), lin(96, 130, 112)), "st thomas": ("red", lin(160, 82, 60), None),
         "methodist central hall": ("stucco", lin(236, 228, 208), lin(98, 112, 104)), "banqueting house": ("stone", lin(220, 212, 190), None),
         "jewel tower": ("grey", lin(140, 130, 112), None), "cabinet office": ("stone", lin(214, 204, 180), None),
         "queen elizabeth ii": ("stone", lin(196, 186, 166), None), "royal institution of chartered": ("stone", lin(214, 204, 180), None),
         "parliamentary estate": ("stone", lin(206, 194, 168), None), "1 millbank": ("red", lin(150, 76, 56), None)}
SHED = {"garage", "garages", "shed", "service", "transformer_tower", "greenhouse", "roof", "carport", "kiosk", "hut", "container"}
HOUSE = {"house", "detached", "semidetached_house", "terrace", "residential", "bungalow"}

# hand-built groups the town leaves alone: (x0, x1, y0, y1)
PALACE = (-86.0, 71.0, -298.0, -12.0)
PORTC = (-72.0, 16.0, 30.0, 106.0)
ABBEY = (-296.0, -104.0, -216.0, -92.0)
EYE = (318.0, 388.0, 222.0, 366.0)          # the London Eye is mapped as 400 little parts: neighbours.py builds the wheel

STATE = {"mats": None, "parts": None, "n": 0}


def _mats():
    if STATE["mats"]:
        return STATE["mats"]
    M = {"pal": {}, "pal_w": {}}
    lst = []

    def add(name, col, rough=0.85):
        lst.append(pf.simple_mat(name, col, rough))
        return len(lst) - 1
    for key, pal in PALETTES.items():
        M["pal"][key] = [add("town_%s_%d" % (key, i), c) for i, (c, _) in enumerate(pal)]
        M["pal_w"][key] = [w for _, w in pal]
    M["roof"] = [add("town_slate_%d" % i, c, 0.6) for i, (c, _) in enumerate(SLATE)]
    M["roof_w"] = [w for _, w in SLATE]
    M["flat"] = add("town_leadroof", lin(104, 106, 108), 0.7)
    M["stone"] = add("town_dressing", lin(222, 212, 188), 0.8)
    M["glass"] = add("town_window", lin(34, 31, 30), 0.2)
    M["glassband"] = add("town_window_band", lin(44, 42, 42), 0.25)
    lst.append(pf.simple_mat("town_window_lit", lin(34, 31, 30), 0.2))
    pf.viewer_emission(lst[-1], (1.0, 0.72, 0.38), 0.9)
    M["lit"] = len(lst) - 1
    M["frame"] = add("town_frame", lin(238, 232, 218), 0.8)
    M["door"] = add("town_door", lin(40, 44, 48), 0.7)
    M["chim"] = add("town_chimney", lin(150, 84, 62), 0.85)
    M["plant"] = add("town_plant", lin(120, 122, 124), 0.8)
    M["curtain"] = add("town_curtainglass", lin(58, 66, 70), 0.15)
    M["extra"] = {}
    M["list"] = lst
    STATE["mats"] = M
    return M


def wpick(rng, weights):
    r = rng.random() * sum(weights)
    for i, w in enumerate(weights):
        r -= w
        if r <= 0:
            return i
    return len(weights) - 1


def face(bm, pts, mat):
    try:
        f = bm.faces.new([bm.verts.new(p) for p in pts])
        f.material_index = mat
        f.normal_update()
        return f
    except ValueError:
        return None


def clean(p, tol=0.35):
    q = []
    for pt in p:
        if not q or math.hypot(pt[0] - q[-1][0], pt[1] - q[-1][1]) > 0.25:
            q.append(pt)
    if len(q) > 1 and math.hypot(q[0][0] - q[-1][0], q[0][1] - q[-1][1]) <= 0.25:
        q.pop()
    changed = True
    while changed and len(q) > 3:
        changed = False
        for i in range(len(q)):
            a, b, c = q[i - 1], q[i], q[(i + 1) % len(q)]
            L = math.hypot(c[0] - a[0], c[1] - a[1])
            if L < 1e-6:
                continue
            d = abs((c[0] - a[0]) * (a[1] - b[1]) - (a[0] - b[0]) * (c[1] - a[1])) / L
            if d < tol * 0.5:
                q.pop(i)
                changed = True
                break
    return q


def _in(rect, x, y):
    return rect[0] < x < rect[1] and rect[2] < y < rect[3]


def _cen(p):
    return sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)


def _inside(p, x, y):
    ins = False
    j = len(p) - 1
    for i in range(len(p)):
        if (p[i][1] > y) != (p[j][1] > y) and x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]:
            ins = not ins
        j = i
    return ins


def _outlines_with_parts(mp):
    """Outline buildings that have mapped building:parts inside: the parts are the building, the outline is skipped."""
    if STATE["parts"] is not None:
        return STATE["parts"]
    parts = [_cen(b["p"]) for b in mp.buildings if b.get("part")]
    skip = set()
    for i, b in enumerate(mp.buildings):
        if b.get("part"):
            continue
        p = b["p"]
        xs = [q[0] for q in p]
        ys = [q[1] for q in p]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        for (cx, cy) in parts:
            if x0 < cx < x1 and y0 < cy < y1 and _inside(p, cx, cy):
                skip.add(i)
                break
    STATE["parts"] = skip
    return skip


def special(mp, i, b):
    """True for what neighbours.py builds by hand (or the engine must not draw twice)."""
    p = b["p"]
    x, y = _cen(p)
    if b["k"] == "air_shaft" or (b.get("name") or "").startswith("Cromwell Green"):
        return True      # a 1 m vent and a glass security pavilion: as ordinary houses they read as sheds at the tower's foot
    if math.hypot(x, y) < 16.0:
        return True                                    # Elizabeth Tower and its mapped parts
    if _in(PALACE, x, y) or _in(PORTC, x, y) or _in(ABBEY, x, y) or _in(EYE, x, y):
        return True
    if i in _outlines_with_parts(mp):
        return True
    return False


def storeys(b, r, ar, near):
    k = b["k"]
    if b.get("lv"):
        return int(max(1, min(9, round(b["lv"]))))
    if b.get("h"):
        return int(max(1, min(12, round((b["h"] - 1.0) / FL))))
    if k in SHED:
        return 1
    if k in HOUSE:
        return 3 if ar < 120 else 4
    if k in ("church", "chapel", "cathedral"):
        return 3
    if ar < 50:
        return r.choice((2, 3, 3))
    if ar < 200:
        return r.choice((4, 5, 5, 6))
    return r.choice((5, 6, 6, 7)) if near else r.choice((4, 5, 6))


def _wall_material(M, r, b, nm, ar, floors):
    """(material index, palette key). Named buildings get their own colour; the mapped building:material decides the rest."""
    for key, (pk, col, roofcol) in NAMED.items():
        if key in nm:
            ck = ("n", key)
            if ck not in M["extra"]:
                M["list"].append(pf.simple_mat("town_named_%s" % key.replace(" ", "_"), col, 0.86))
                M["extra"][ck] = len(M["list"]) - 1
            return M["extra"][ck], pk, roofcol
    mat = b.get("mat")
    if mat == "glass":
        pk = "glass"
    elif mat in ("brick",):
        pk = "red" if r.random() < 0.55 else "stock"
    elif mat in ("stone", "sandstone"):
        pk = "stone"
    elif mat == "plaster":
        pk = "stucco"
    elif mat == "concrete":
        pk = "grey"
    else:
        x = r.random()
        pk = "stock" if x < 0.46 else ("red" if x < 0.76 else ("stone" if x < 0.94 else "stucco"))
        if (b.get("h") or 0) > 45:
            pk = "grey"
    return M["pal"][pk][wpick(r, M["pal_w"][pk])], pk, None


def build_building(bm, M, b, r, near_r, mp, detail):
    p = clean(b["p"])
    if len(p) < 3:
        return None
    ar = abs(pf.signed_area(p))
    if ar < 5:
        return None
    if pf.signed_area(p) < 0:
        p.reverse()
    cx, cy = _cen(p)
    nm = ((b.get("name") or "") + " " + (b.get("name_en") or "")).lower()
    k = b["k"]
    floors = storeys(b, r, ar, near_r < 400.0)
    wall_mat, pk, named_roof = _wall_material(M, r, b, nm, ar, floors)
    glassy = pk == "glass"
    shape = b.get("roof")
    mapped_pitch = shape in ("gabled", "hipped", "pyramidal", "half-hipped", "gambrel", "mansard", "saltbox", "hipped-and-gabled", "skillion")
    flat = (shape in ("flat", None) and not (shape is None and k in HOUSE)) and not (named_roof is not None)
    if shape is None and k not in SHED and ar < 260 and floors <= 5 and r.random() < 0.55:
        flat = False
    if mapped_pitch:
        flat = False
    if glassy:
        flat = True
    ox, oy, w, d, rot = pf_city.obb(p)
    D = max(min(w, d), 1.0)
    zb = pf.gz_min(p)
    z0 = zb - 0.5
    if b.get("h"):
        he = b["h"]
        if not flat:
            rise_est = min(0.3 * D, 5.0)
            if b.get("roofh"):
                rise_est = min(float(b["roofh"]), 0.45 * he)
            he = max(3.0, he - rise_est)
        floors = max(1, int(round((he - 1.0) / FL)))
        he = zb + he
    elif k in SHED:
        he = zb + 2.8 + r.uniform(0, 0.6)
    else:
        he = zb + 1.0 + floors * FL
    ze = he
    n = len(p)
    idx = M
    # --- walls
    for i in range(n):
        a, c = p[i], p[(i + 1) % n]
        face(bm, [(a[0], a[1], z0), (c[0], c[1], z0), (c[0], c[1], ze), (a[0], a[1], ze)], wall_mat)
    # --- cornice + string course
    if not (k in SHED and ar < 150):
        for i in range(n):
            a, c = p[i], p[(i + 1) % n]
            L = math.hypot(c[0] - a[0], c[1] - a[1])
            if L < 2.5:
                continue
            nx, ny = (c[1] - a[1]) / L, -(c[0] - a[0]) / L
            o = 0.28
            q = [(a[0] + nx * o, a[1] + ny * o), (c[0] + nx * o, c[1] + ny * o)]
            for zc_, hh in ((ze - 0.55, 0.55),):
                face(bm, [(a[0], a[1], zc_), (q[0][0], q[0][1], zc_), (q[1][0], q[1][1], zc_), (c[0], c[1], zc_)], M["stone"])
                face(bm, [(q[0][0], q[0][1], zc_), (q[1][0], q[1][1], zc_), (q[1][0], q[1][1], zc_ + hh), (q[0][0], q[0][1], zc_ + hh)], M["stone"])
    # --- roof
    roof_i = len(M["pal"]["stock"]) * 0
    ri = wpick(r, M["roof_w"])
    roof_mat = M["roof"][ri]
    top = ze
    chimney_at = None
    if flat:
        f = face(bm, [(q[0], q[1], ze) for q in p], M["flat"])
        if f is not None and f.normal.z < 0:
            f.normal_flip()
        if ar > 250 and not glassy:
            # a lift overrun and plant on a big flat roof
            sx, sy = cx, cy
            hw = min(2.4, D * 0.12)
            if _inside(p, sx, sy):
                for (ax, ay), (bx, by) in (((sx - hw, sy - hw), (sx + hw, sy - hw)), ((sx + hw, sy - hw), (sx + hw, sy + hw)),
                                           ((sx + hw, sy + hw), (sx - hw, sy + hw)), ((sx - hw, sy + hw), (sx - hw, sy - hw))):
                    face(bm, [(ax, ay, ze), (bx, by, ze), (bx, by, ze + 2.2), (ax, ay, ze + 2.2)], M["plant"])
                face(bm, [(sx - hw, sy - hw, ze + 2.2), (sx + hw, sy - hw, ze + 2.2), (sx + hw, sy + hw, ze + 2.2), (sx - hw, sy + hw, ze + 2.2)], M["plant"])
    elif n == 4 and ar / max(w * d, 1e-6) > 0.8:
        A, Bp, C, Dp = p
        e0 = math.hypot(Bp[0] - A[0], Bp[1] - A[1])
        e1 = math.hypot(C[0] - Bp[0], C[1] - Bp[1])
        if e0 < e1:
            A, Bp, C, Dp = Bp, C, Dp, A
            e0, e1 = e1, e0
        Dd = e1
        rise = min(5.0, 0.3 * Dd)
        if b.get("roofh"):
            rise = min(float(b["roofh"]), 8.0)
        zr = ze + rise
        U = ((A[0] + Dp[0]) / 2, (A[1] + Dp[1]) / 2)
        V = ((Bp[0] + C[0]) / 2, (Bp[1] + C[1]) / 2)
        gable = e0 / Dd > 1.25 and shape != "pyramidal" and shape != "hipped"
        ln = max(math.hypot(V[0] - U[0], V[1] - U[1]), 1e-6)
        ux, uy = (V[0] - U[0]) / ln, (V[1] - U[1]) / ln
        s = 0.0 if gable else Dd / 2
        R1 = (U[0] + ux * s, U[1] + uy * s, zr)
        R2 = (V[0] - ux * s, V[1] - uy * s, zr)
        E = lambda q: (q[0], q[1], ze)
        for fpts in ([E(A), E(Bp), R2, R1], [E(C), E(Dp), R1, R2]):
            f = face(bm, fpts, roof_mat)
            if f is not None and f.normal.z < 0:
                f.normal_flip()
        if gable:
            for fpts in ([E(Dp), E(A), R1], [E(Bp), E(C), R2]):
                f = face(bm, fpts, wall_mat)
                if f is not None:
                    c0 = f.calc_center_median()
                    if (c0.x - cx) * f.normal.x + (c0.y - cy) * f.normal.y < 0:
                        f.normal_flip()
        else:
            for fpts in ([E(Dp), E(A), R1], [E(Bp), E(C), R2]):
                f = face(bm, fpts, roof_mat)
                if f is not None and f.normal.z < 0:
                    f.normal_flip()
        top = zr
        chimney_at = (U, V, zr, Dd, gable)
    else:
        t = max(0.8, min(6.5, 0.42 * 2.0 * ar / max(sum(math.hypot(p[(i + 1) % n][0] - p[i][0], p[(i + 1) % n][1] - p[i][1]) for i in range(n)), 1.0)))
        rise = min(4.5, 0.55 * t)
        vs = [bm.verts.new((q[0], q[1], ze)) for q in p]
        try:
            f = bm.faces.new(vs)
            f.material_index = roof_mat
            if f.normal.z < 0:
                f.normal_flip()
            res = bmesh.ops.inset_region(bm, faces=[f], thickness=t, depth=rise, use_even_offset=True, use_boundary=True)
            for sf in res["faces"]:
                sf.material_index = roof_mat
                sf.normal_update()
                if sf.normal.z < 0:
                    sf.normal_flip()
            top = ze + rise
        except Exception:
            pass
    # --- chimney stacks along the ridge of a pitched roof
    if chimney_at and ar < 700 and floors <= 8:
        U, V, zr, Dd, gable = chimney_at
        cnt = 2 if ar < 140 else 3
        for j in range(cnt):
            tt = (j + 0.8) / (cnt + 0.6)
            x = U[0] + (V[0] - U[0]) * tt
            y = U[1] + (V[1] - U[1]) * tt
            s = 0.4
            zc = zr + 1.5
            for (ax, ay), (bx, by) in (((x - s, y - s), (x + s, y - s)), ((x + s, y - s), (x + s, y + s)), ((x + s, y + s), (x - s, y + s)), ((x - s, y + s), (x - s, y - s))):
                face(bm, [(ax, ay, zr - 0.7), (bx, by, zr - 0.7), (bx, by, zc), (ax, ay, zc)], M["chim"])
            face(bm, [(x - s, y - s, zc), (x + s, y - s, zc), (x + s, y + s, zc), (x - s, y + s, zc)], M["chim"])
    # --- windows, doors
    if k in SHED and ar < 150:
        return (top, cx, cy)
    pitch = r.uniform(2.8, 3.4)
    lit_share = r.uniform(0.04, 0.22)
    door_edge, longest = -1, 0.0
    for i in range(n):
        L = math.hypot(p[(i + 1) % n][0] - p[i][0], p[(i + 1) % n][1] - p[i][1])
        if L > longest:
            longest, door_edge = L, i
    glazing = M["curtain"] if glassy else M["glass"]
    for i in range(n):
        a, c = p[i], p[(i + 1) % n]
        L = math.hypot(c[0] - a[0], c[1] - a[1])
        if L < 3.0:
            continue
        tx, ty = (c[0] - a[0]) / L, (c[1] - a[1]) / L
        nx, ny = ty, -tx
        mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
        if mp.in_building(mx + nx * 1.4, my + ny * 1.4):
            continue                                    # a party wall: no windows on it
        if not detail:
            # a band of dark glazing per floor: reads as rows of windows from a distance, no blue grid
            o = 0.07
            for fl in range(floors):
                zc = zb + 2.35 + fl * FL + (0.35 if fl == 0 else 0)
                if zc + 0.8 > ze - 0.4:
                    break
                q0 = (a[0] + tx * 1.0 + nx * o, a[1] + ty * 1.0 + ny * o)
                q1 = (c[0] - tx * 1.0 + nx * o, c[1] - ty * 1.0 + ny * o)
                if L < 4.0:
                    continue
                face(bm, [(q0[0], q0[1], zc - 0.8), (q1[0], q1[1], zc - 0.8), (q1[0], q1[1], zc + 0.8), (q0[0], q0[1], zc + 0.8)], glazing if not glassy else M["curtain"])
            continue
        nb = max(1, int((L - 1.8) / pitch) + 1) if L >= 4.2 else 1
        for j in range(nb):
            u = L / 2 + (j - (nb - 1) / 2.0) * pitch
            if u < 0.8 or u > L - 0.8:
                continue
            px, py = a[0] + tx * u, a[1] + ty * u
            door_here = (i == door_edge and j == nb // 2 and r.random() < 0.8 and not glassy)
            for fl in range(floors):
                zc = zb + 2.3 + fl * FL + (0.35 if fl == 0 else 0.0)
                if zc + 1.0 > ze - 0.3:
                    break
                if door_here and fl == 0:
                    wd, hd = 1.4, 2.6
                    o = 0.10
                    q = [(px - tx * wd / 2 + nx * o, py - ty * wd / 2 + ny * o), (px + tx * wd / 2 + nx * o, py + ty * wd / 2 + ny * o)]
                    face(bm, [(q[0][0], q[0][1], zb), (q[1][0], q[1][1], zb), (q[1][0], q[1][1], zb + hd), (q[0][0], q[0][1], zb + hd)], M["door"])
                    continue
                gw, gh = (1.05, 1.9) if fl < floors - 1 or floors == 1 else (0.95, 1.6)
                if glassy:
                    gw, gh = pitch - 0.35, FL - 0.9
                lit = M["lit"] if r.random() < lit_share else glazing
                o1, o2 = 0.07, 0.11
                fw, fh = gw + 0.34, gh + 0.34
                for off, ww, hh, mat in ((o1, fw, fh, M["frame"] if not glassy else M["plant"]), (o2, gw, gh, lit)):
                    q0 = (px - tx * ww / 2 + nx * off, py - ty * ww / 2 + ny * off)
                    q1 = (px + tx * ww / 2 + nx * off, py + ty * ww / 2 + ny * off)
                    face(bm, [(q0[0], q0[1], zc - hh / 2), (q1[0], q1[1], zc - hh / 2), (q1[0], q1[1], zc + hh / 2), (q0[0], q0[1], zc + hh / 2)], mat)
                if not glassy:
                    o3 = 0.125                           # the sash bar across the middle of the pane
                    q0 = (px - tx * gw / 2 + nx * o3, py - ty * gw / 2 + ny * o3)
                    q1 = (px + tx * gw / 2 + nx * o3, py + ty * gw / 2 + ny * o3)
                    face(bm, [(q0[0], q0[1], zc - 0.03), (q1[0], q1[1], zc - 0.03), (q1[0], q1[1], zc + 0.03), (q0[0], q0[1], zc + 0.03)], M["frame"])
    return (top, cx, cy)


def lift_bridge(mp):
    """Westminster Bridge: the terrain tiles smooth the quays, so the engine's deck (banks' height) came out at about -3 m,
    nearly in the river. Raise the dry field in a corridor round the mapped bridge to a deck 2.4 .. 2.9 m above the pin's
    ground, which is what the street at the Palace end and the Lambeth embankment read as (about 6-7 m over the water)."""
    import numpy as np
    if not pf.TERRAIN:
        return
    line = [(48.0, 24.0), (69.0, 24.0), (106.0, 22.0), (135.0, 19.0), (173.0, 18.0), (180.0, 18.0), (317.0, 12.0), (345.0, 12.0)]

    def yline(x):
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            if x0 <= x <= x1:
                return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        return line[-1][1]

    def target(x):
        if x < 62.0:
            return 2.4
        return 2.4 + (min(x, 330.0) - 62.0) / (330.0 - 62.0) * 0.5
    nlift = 0
    for key in ("fine", "coarse"):
        g = pf.TERRAIN.get(key)
        if not g:
            continue
        dry = g["dry"]
        for j in range(g["ny"]):
            y = g["y0"] + j * g["step"]
            if y < -20 or y > 60:
                continue
            for i in range(g["nx"]):
                x = g["x0"] + i * g["step"]
                if x < 44 or x > 340:
                    continue
                if abs(y - yline(x)) > 17.0:
                    continue
                t = target(x)
                if x < 62.0:
                    f = (x - 44.0) / 18.0                   # blend the approach in from the old ground
                    t = dry[j, i] + (max(t, dry[j, i]) - dry[j, i]) * f
                if dry[j, i] < t:
                    dry[j, i] = t
                    nlift += 1
    pf.log("town: Westminster Bridge corridor raised: %d dry-field cells (deck about 2.4 to 2.9 m)" % nlift)


def install():
    if getattr(pf_city, "_westminster_town", False):
        return
    pf_city._westminster_town = True
    orig_far = pf_city.far_city

    def osm_buildings(mp, B, rng):
        M = _mats()
        lift_bridge(mp)
        tiles = {}
        n = 0
        skipped = 0
        for i, b in enumerate(mp.buildings):
            if special(mp, i, b):
                skipped += 1
                continue
            p = b["p"]
            cx, cy = _cen(p)
            if mp.kept_out(cx, cy):
                continue
            r = random.Random(int(cx * 7.31 + cy * 13.7) & 0xffffff)
            key = (int(math.floor(cx / 260.0)), int(math.floor(cy / 260.0)))
            if math.hypot(cx, cy) > 700.0:        # the outer streets in 780 m tiles: fewer draw calls (500 budget), same picture
                key = (100 + int(math.floor(cx / 780.0)), int(math.floor(cy / 780.0)))
            bm = tiles.get(key)
            if bm is None:
                bm = tiles[key] = bmesh.new()
            near_r = math.hypot(cx, cy)
            res = build_building(bm, M, b, r, near_r, mp, detail=near_r < 330.0)
            if res:
                n += 1
                B.tops.append((cx, cy, 0.5 * math.sqrt(abs(pf.signed_area(p))) * 1.4, pf.gz(cx, cy) + res[0]))
        nf = 0
        for (i, j), bm in sorted(tiles.items()):
            nf += len(bm.faces)
            pf.mesh_obj("town_%d_%d" % (i, j), bm, M["list"])
        pf.log("town: %d mapped buildings drawn as Westminster houses (%d faces in %d tiles), %d left to the hand-built groups" % (n, nf, len(tiles), skipped))
        STATE["n"] = n
        return n

    pf_city.osm_buildings = osm_buildings

    class FarProxy:
        """Far-ring boxes with a pitched roof instead of a flat lid."""

        def __init__(self, B):
            object.__setattr__(self, "_B", B)

        def __getattr__(self, k):
            return getattr(self._B, k)

        def __setattr__(self, k, v):
            setattr(self._B, k, v)

        def box(self, *a, **kw):
            if len(a) >= 10 and "z0" not in kw and "pitch" not in kw and a[4] < 16.0 and min(a[2], a[3]) >= 5.0 and not a[8]:
                kw["pitch"] = 0.26
            return self._B.box(*a, **kw)

    def far_city(mp, B, trees, rng):
        capped = 0
        out = []
        for fb in mp.far_buildings:
            fb = list(fb)
            h, lv = fb[5], fb[6]
            if (h and h > 30.0) or (lv and lv > 8):
                capped += 1
            if h:
                fb[5] = min(h, 30.0)
            if lv:
                fb[6] = min(lv, 8)
            out.append(fb)
        mp.far_buildings = out
        pf.log("town: far ring: %d mapped buildings, %d capped at 30 m" % (len(out), capped))
        keep = (pf_city.parapet, pf_city.roof_gear)
        pf_city.parapet = lambda *a, **k: None
        pf_city.roof_gear = lambda *a, **k: None
        try:
            return orig_far(mp, FarProxy(B), trees, rng)
        finally:
            pf_city.parapet, pf_city.roof_gear = keep

    pf_city.far_city = far_city
    _fix_walkers()


def _fix_walkers():
    """The engine lets a few footpath walkers cross water that is not a bridge (a park lake, a quay corner). Walk every
    walker through two minutes of its day, drop the ones that stand in water further than a bridge's half width from
    any bridge, and say which."""
    import pf_checks
    orig = pf_checks.run

    def run(mp, L, H):
        try:
            lines = [r["p"] for r in mp.roads if r.get("bridge")]
            span = [(a, b) for p in lines for a, b in zip(p, p[1:])]

            def near_bridge(x, y, m=14.5):
                for (ax, ay), (bx, by) in span:
                    if min(ax, bx) - m < x < max(ax, bx) + m and min(ay, by) - m < y < max(ay, by) + m:
                        dx, dy = bx - ax, by - ay
                        f = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
                        if math.hypot(ax + f * dx - x, ay + f * dy - y) < m:
                            return True
                return False
            bad = {}
            for t in range(0, 121, 4):
                L.update(0, float(t))
                for k, w in enumerate(L.walkers):
                    o = w[0]
                    x, y = o.location.x, o.location.y
                    if k not in bad and mp.in_water(x, y) and not near_bridge(x, y):
                        bad[k] = (x, y, t)
            L.update(0, 0.0)
            # mapped-path walkers on Westminster Bridge would stand in its carriageway: its pavements have their own
            off_deck = [k for k, w in enumerate(L.walkers) if w[2] not in L.path_z and
                        69.0 < w[0].location.x < 318.0 and abs(w[0].location.y - (22.0 - 10.8 * (w[0].location.x - 69.0) / 249.0)) < 14.0]
            if off_deck:
                for k in reversed(off_deck):
                    bpy.data.objects.remove(L.walkers[k][0], do_unlink=True)
                    del L.walkers[k]
                bad = {}
                for t in range(0, 121, 4):
                    L.update(0, float(t))
                    for k, w in enumerate(L.walkers):
                        x, y = w[0].location.x, w[0].location.y
                        if k not in bad and mp.in_water(x, y) and not near_bridge(x, y):
                            bad[k] = (x, y, t)
                L.update(0, 0.0)
                pf.log("walkers: %d from the map taken off Westminster Bridge" % len(off_deck))
            if bad:
                for k, (x, y, t) in sorted(bad.items()):
                    pf.log("walkers: #%d stood in water at (%.0f, %.0f), t=%d s, removed" % (k, x, y, t))
                keep = []
                for k, w in enumerate(list(L.walkers)):
                    if k in bad:
                        o = w[0]
                        for ch in list(o.children_recursive):
                            bpy.data.objects.remove(ch, do_unlink=True)
                        bpy.data.objects.remove(o, do_unlink=True)
                    else:
                        keep.append(w)
                L.walkers[:] = keep
            pf.log("walkers: %d checked over two minutes, %d removed from water" % (len(L.walkers) + len(bad), len(bad)))
        except Exception as e:
            pf.log("walkers: water check failed", repr(e))
        return orig(mp, L, H)
    pf_checks.run = run
