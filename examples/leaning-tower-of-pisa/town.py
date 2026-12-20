"""The town round the Piazza dei Miracoli, drawn as Pisa is: 2 to 4 storeys, ochre / cream / salmon plaster, terracotta
pitched roofs, real window openings with frames and shutters, doors, cornices and chimneys.

Why this file exists. The engine draws every mapped footprint as a flat-roofed slab and puts a window grid on it by
shader (a repeating 3.4 m bay, 65 % glass: the "office block" look). It also guesses heights for unmapped buildings
(apartments up to 7 storeys, big blocks up to 5) and the generated far ring adds a few 12-storey, half glass towers.
In Pisa that reads as an office district. Here we take over, from the project folder only (the skill is untouched):

  * `install()` replaces `pf_city.osm_buildings` (called by city.build before landmark.py and neighbours.py run) with a
    generator that turns each mapped footprint into a house: heights capped at 4 storeys (mapped levels above 4 are
    capped, towers named "Torre" keep up to 32 m), pitched hip / gable roofs, truncated hips on L- and U-shaped blocks,
    plaster colours of the old town, window / shutter / door geometry (so the Three.js page has it as well).
  * the far ring is wrapped: mapped far buildings are capped at 4 storeys and drawn with pitched roofs.
  * the monuments (Duomo, Baptistery, Camposanto, the tower) are skipped here and built in neighbours.py.
"""
import math, random, os, json
import bmesh, bpy
from mathutils import Vector
import pf_core as pf
import pf_city
from pf_core import cfg

FL = 3.3                 # storey height of the old town


def lin(r, g, b):
    return tuple((c / 255.0) ** 2.2 for c in (r, g, b))


PLASTER = [(lin(222, 176, 96), 3.0), (lin(234, 216, 178), 3.0), (lin(218, 146, 112), 2.5), (lin(226, 176, 146), 1.5),
           (lin(192, 116, 80), 1.0), (lin(214, 200, 176), 1.5), (lin(230, 190, 84), 1.0), (lin(214, 130, 74), 0.8),
           (lin(238, 232, 215), 1.0), (lin(206, 168, 120), 1.2)]
TILES = [(lin(172, 84, 52), 4.0), (lin(150, 68, 44), 3.0), (lin(190, 100, 62), 2.0), (lin(128, 62, 42), 1.5), (lin(168, 108, 84), 1.0)]
NAMED = {"museo dell'opera": lin(224, 184, 96), "palazzo dell'opera": lin(232, 198, 112), "trovatelli": lin(222, 160, 128),
         "grand hotel duomo": lin(236, 222, 186), "domus comeliana": lin(214, 140, 104), "santa chiara": lin(176, 100, 70),
         "sinopie": lin(226, 200, 150), "collegio ferdinando": lin(226, 188, 120)}
SHED = {"garage", "garages", "shed", "service", "transformer_tower", "greenhouse", "roof", "carport", "kiosk", "hut", "container"}
HOUSE = {"house", "detached", "semidetached_house", "terrace", "residential", "bungalow"}

STATE = {"mats": None, "queue": [], "n": 0, "stats": {}}


def _mats():
    if STATE["mats"]:
        return STATE["mats"]
    M = {}
    M["walls"] = [pf.simple_mat("town_plaster_%d" % i, c, 0.88) for i, (c, _) in enumerate(PLASTER)]
    M["wall_w"] = [w for _, w in PLASTER]
    M["roofs"] = [pf.simple_mat("town_tile_%d" % i, c, 0.78) for i, (c, _) in enumerate(TILES)]
    M["roof_w"] = [w for _, w in TILES]
    M["flat"] = pf.simple_mat("town_flatroof", lin(96, 88, 82), 0.9)
    M["stone"] = pf.simple_mat("town_stone", lin(196, 182, 158), 0.85)
    M["glass"] = pf.simple_mat("town_window", lin(40, 46, 54), 0.18)
    M["lit"] = pf.simple_mat("town_window_lit", lin(40, 46, 54), 0.18)
    pf.viewer_emission(M["lit"], (1.0, 0.72, 0.38), 0.9)
    M["frame"] = pf.simple_mat("town_frame", lin(238, 230, 212), 0.8)
    M["sh_green"] = pf.simple_mat("town_shutter_green", lin(66, 92, 66), 0.8)
    M["sh_brown"] = pf.simple_mat("town_shutter_brown", lin(116, 76, 50), 0.8)
    M["door"] = pf.simple_mat("town_door", lin(72, 48, 34), 0.7)
    M["chim"] = pf.simple_mat("town_chimney", lin(158, 92, 66), 0.85)
    M["cornice"] = pf.simple_mat("town_cornice", lin(226, 214, 190), 0.8)
    mats = M["walls"] + M["roofs"] + [M["flat"], M["stone"], M["glass"], M["lit"], M["frame"], M["sh_green"], M["sh_brown"],
                                       M["door"], M["chim"], M["cornice"]]
    nw, nr = len(M["walls"]), len(M["roofs"])
    M["list"] = mats
    M["idx"] = {"flat": nw + nr, "stone": nw + nr + 1, "glass": nw + nr + 2, "lit": nw + nr + 3, "frame": nw + nr + 4,
                "sh_green": nw + nr + 5, "sh_brown": nw + nr + 6, "door": nw + nr + 7, "chim": nw + nr + 8, "cornice": nw + nr + 9}
    STATE["mats"] = M
    return M


def wpick(rng, weights):
    r = rng.random() * sum(weights)
    for i, w in enumerate(weights):
        r -= w
        if r <= 0:
            return i
    return len(weights) - 1


# ------------------------------------------------------------------ geometry helpers (a bmesh with shared material list)
def face(bm, pts, mat):
    try:
        f = bm.faces.new([bm.verts.new(p) for p in pts])
        f.material_index = mat
        f.normal_update()
        return f
    except ValueError:
        return None


def clean(p, tol=0.35):
    """Drop repeated and nearly collinear corners."""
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


def storeys(b, r, ar, near):
    """Number of floors: mapped levels capped at 4, else by kind and footprint (an old town of 2 to 4 storeys)."""
    k = b["k"]
    if b.get("lv"):
        return int(max(1, min(4, round(b["lv"]))))
    if b.get("h"):
        return int(max(1, min(4, round((b["h"] - 0.9) / FL))))
    if k in SHED:
        return 1
    if k in HOUSE:
        return 2 if ar < 160 else 3
    if k in ("church", "chapel", "cathedral"):
        return 3
    if ar < 45:
        return 1 if r.random() < 0.6 else 2
    if ar < 120:
        return r.choice((2, 2, 3))
    return r.choice((3, 3, 4)) if near else r.choice((2, 3, 3, 4))


def build_building(bm, M, b, r, near_r, mp, detail):
    p = clean(b["p"])
    if len(p) < 3:
        return None
    ar = abs(pf.signed_area(p))
    if ar < 5:
        return None
    if pf.signed_area(p) < 0:
        p.reverse()
    cx = sum(q[0] for q in p) / len(p)
    cy = sum(q[1] for q in p) / len(p)
    nm = ((b.get("name") or "") + " " + (b.get("name_en") or "")).lower()
    k = b["k"]
    tower = "torre" in nm or b.get("mm") == "tower"
    idx = M["idx"]
    wi = wpick(r, M["wall_w"])
    named_col = next((c for key, c in NAMED.items() if key in nm), None)
    ri = wpick(r, M["roof_w"])
    floors = storeys(b, r, ar, near_r < 330.0)
    he = 0.9 + floors * FL
    if tower:
        he = min(max(b.get("h") or 0, 12.0), 28.0) if b.get("h") else 16.0
        floors = max(1, int((he - 0.9) / FL))
    elif k in SHED:
        he = 2.8 + r.uniform(0, 0.6)
    elif b.get("h") and not b.get("lv"):
        he = max(2.8, min(b["h"], 0.9 + floors * FL + 0.8))
    zb = pf.gz_min(p)
    z0 = zb - 0.5
    ze = zb + he
    wall_mat = wi
    if named_col is not None or tower or k in ("church", "chapel"):
        # a named building in its own colour: an extra material per colour keeps the palette honest
        key = ("c", tuple(round(c, 3) for c in (named_col or (lin(196, 170, 130) if tower else lin(230, 214, 180)))))
        cache = STATE.setdefault("extra", {})
        if key not in cache:
            m = pf.simple_mat("town_named_%d" % len(cache), key[1], 0.86)
            M["list"].append(m)
            cache[key] = len(M["list"]) - 1
        wall_mat = cache[key]
    n = len(p)
    # --- walls
    for i in range(n):
        a, c = p[i], p[(i + 1) % n]
        face(bm, [(a[0], a[1], z0), (c[0], c[1], z0), (c[0], c[1], ze), (a[0], a[1], ze)], wall_mat)
    # --- cornice: a stepped band under the eaves
    if not (k in SHED and ar < 150):
        for i in range(n):
            a, c = p[i], p[(i + 1) % n]
            L = math.hypot(c[0] - a[0], c[1] - a[1])
            if L < 2.5:
                continue
            nx, ny = (c[1] - a[1]) / L, -(c[0] - a[0]) / L
            o = 0.22
            q = [(a[0] + nx * o, a[1] + ny * o), (c[0] + nx * o, c[1] + ny * o)]
            face(bm, [(a[0], a[1], ze - 0.45), (q[0][0], q[0][1], ze - 0.45), (q[1][0], q[1][1], ze - 0.45), (c[0], c[1], ze - 0.45)], idx["cornice"])
            face(bm, [(q[0][0], q[0][1], ze - 0.45), (q[1][0], q[1][1], ze - 0.45), (q[1][0], q[1][1], ze), (q[0][0], q[0][1], ze)], idx["cornice"])
    # --- roof
    flat = b.get("roof") == "flat" or (k in SHED and r.random() < 0.5)
    ox, oy, w, d, rot = pf_city.obb(p)
    D = max(min(w, d), 1.0)
    roof_mat = len(M["walls"]) + ri
    top = ze
    chimney_at = None
    if flat:
        f = face(bm, [(q[0], q[1], ze) for q in p], idx["flat"])
        if f is not None and f.normal.z < 0:
            f.normal_flip()
    elif n == 4 and ar / max(w * d, 1e-6) > 0.8:
        # a rectangle: hipped (compact) or gabled (long) roof on the real corners
        A, Bp, C, Dp = p
        e0 = math.hypot(Bp[0] - A[0], Bp[1] - A[1])
        e1 = math.hypot(C[0] - Bp[0], C[1] - Bp[1])
        if e0 < e1:                                  # make AB the long side
            A, Bp, C, Dp = Bp, C, Dp, A
            e0, e1 = e1, e0
        Dd = e1
        rise = min(3.6, 0.27 * Dd)
        zr = ze + rise
        U = ((A[0] + Dp[0]) / 2, (A[1] + Dp[1]) / 2)
        V = ((Bp[0] + C[0]) / 2, (Bp[1] + C[1]) / 2)
        gable = e0 / Dd > 1.25 and r.random() < 0.55
        ux, uy = (V[0] - U[0]) / max(math.hypot(V[0] - U[0], V[1] - U[1]), 1e-6), (V[1] - U[1]) / max(math.hypot(V[0] - U[0], V[1] - U[1]), 1e-6)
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
                # gable walls face outwards: away from the roof centre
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
        chimney_at = ((R1[0] + R2[0]) / 2, (R1[1] + R2[1]) / 2, zr, Dd)
    else:
        # L / U / courtyard blocks: a truncated hip (sloping eaves, small flat top)
        t = min(6.5, 0.42 * 2.0 * ar / max(sum(math.hypot(p[(i + 1) % n][0] - p[i][0], p[(i + 1) % n][1] - p[i][1]) for i in range(n)), 1.0) * 1.0 + 0.0)
        t = max(0.8, t)
        rise = min(3.6, 0.55 * t)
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
    # --- chimneys on small pitched roofs
    if chimney_at and ar < 420 and r.random() < 0.4:
        x, y, z, Dd = chimney_at
        s = 0.42
        zc = z + 1.1
        for (ax, ay), (bx, by) in (((x - s, y - s), (x + s, y - s)), ((x + s, y - s), (x + s, y + s)), ((x + s, y + s), (x - s, y + s)), ((x - s, y + s), (x - s, y - s))):
            face(bm, [(ax, ay, z - 0.5), (bx, by, z - 0.5), (bx, by, zc), (ax, ay, zc)], idx["chim"])
        face(bm, [(x - s, y - s, zc), (x + s, y - s, zc), (x + s, y + s, zc), (x - s, y + s, zc)], idx["chim"])
    # --- windows, shutters, doors
    pitch = r.uniform(3.0, 3.8)
    shut = idx["sh_green"] if r.random() < 0.5 else idx["sh_brown"]
    has_shutters = r.random() < 0.6
    lit_share = r.uniform(0.05, 0.3)
    door_edge = -1
    longest = 0.0
    for i in range(n):
        L = math.hypot(p[(i + 1) % n][0] - p[i][0], p[(i + 1) % n][1] - p[i][1])
        if L > longest:
            longest, door_edge = L, i
    if k in SHED and ar < 150:
        return (top, cx, cy)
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
        nb = max(1, int((L - 1.8) / pitch) + 1) if L >= 4.2 else 1
        span = pitch * (nb - 1)
        for j in range(nb):
            u = L / 2 + (j - (nb - 1) / 2.0) * pitch
            if u < 0.8 or u > L - 0.8:
                continue
            px, py = a[0] + tx * u, a[1] + ty * u
            door_here = (i == door_edge and j == nb // 2 and r.random() < 0.85)
            for fl in range(floors):
                if door_here and fl == 0:
                    wd, hd = 1.5, 2.5
                    o = 0.09
                    q = [(px - tx * wd / 2 + nx * o, py - ty * wd / 2 + ny * o), (px + tx * wd / 2 + nx * o, py + ty * wd / 2 + ny * o)]
                    face(bm, [(q[0][0], q[0][1], zb), (q[1][0], q[1][1], zb), (q[1][0], q[1][1], zb + hd), (q[0][0], q[0][1], zb + hd)], idx["door"])
                    continue
                zc = zb + 2.15 + fl * FL + (0.25 if fl == 0 else 0.0)
                gw, gh = 0.95, 1.55
                if fl == 0:
                    gh = 1.35
                lit = idx["lit"] if r.random() < lit_share else idx["glass"]
                if detail:
                    o1, o2 = 0.07, 0.11
                    fw, fh = gw + 0.3, gh + 0.34
                    for off, ww, hh, mat in ((o1, fw, fh, idx["frame"]), (o2, gw, gh, lit)):
                        q0 = (px - tx * ww / 2 + nx * off, py - ty * ww / 2 + ny * off)
                        q1 = (px + tx * ww / 2 + nx * off, py + ty * ww / 2 + ny * off)
                        face(bm, [(q0[0], q0[1], zc - hh / 2), (q1[0], q1[1], zc - hh / 2), (q1[0], q1[1], zc + hh / 2), (q0[0], q0[1], zc + hh / 2)], mat)
                    if has_shutters:
                        for sd in (-1, 1):
                            c0 = fw / 2 + 0.02
                            q0 = (px + tx * sd * c0 + nx * o2, py + ty * sd * c0 + ny * o2)
                            q1 = (px + tx * sd * (c0 + 0.5) + nx * o2, py + ty * sd * (c0 + 0.5) + ny * o2)
                            if sd < 0:
                                q0, q1 = q1, q0
                            face(bm, [(q0[0], q0[1], zc - gh / 2 - 0.05), (q1[0], q1[1], zc - gh / 2 - 0.05), (q1[0], q1[1], zc + gh / 2 + 0.05), (q0[0], q0[1], zc + gh / 2 + 0.05)], shut)
                else:
                    o2 = 0.11
                    q0 = (px - tx * gw / 2 + nx * o2, py - ty * gw / 2 + ny * o2)
                    q1 = (px + tx * gw / 2 + nx * o2, py + ty * gw / 2 + ny * o2)
                    face(bm, [(q0[0], q0[1], zc - gh / 2), (q1[0], q1[1], zc - gh / 2), (q1[0], q1[1], zc + gh / 2), (q0[0], q0[1], zc + gh / 2)], lit)
    return (top, cx, cy)


# ------------------------------------------------------------------ the monuments the town leaves to neighbours.py
def special(b):
    """True for what neighbours.py models by hand (or the engine must not draw twice)."""
    x = sum(q[0] for q in b["p"]) / len(b["p"])
    y = sum(q[1] for q in b["p"]) / len(b["p"])
    nm = (b.get("name") or "").lower()
    if b.get("part"):
        return True                                     # building:part pieces: the monuments' own parts, tower detail
    if math.hypot(x, y) < 17.0:
        return True                                     # the Leaning Tower
    if math.hypot(x + 196.0, y - 28.0) < 42.0:
        return True                                     # Baptistery
    if -128.0 < x < -18.0 and -10.0 < y < 70.0:
        return True                                     # Duomo
    if "camposanto" in nm or "cappella dal pozzo" in nm:
        return True
    return False


def install():
    if getattr(pf_city, "_pisa_town", False):
        return
    pf_city._pisa_town = True
    orig_far = pf_city.far_city

    def osm_buildings(mp, B, rng):
        M = _mats()
        tiles = {}
        n = 0
        t0 = len(B.tops)
        tower_names = 0
        for b in mp.buildings:
            if special(b):
                continue
            p = b["p"]
            cx = sum(q[0] for q in p) / len(p)
            cy = sum(q[1] for q in p) / len(p)
            r = random.Random(int(cx * 7.31 + cy * 13.7) & 0xffffff)
            key = (int(math.floor(cx / 260.0)), int(math.floor(cy / 260.0)))
            bm = tiles.get(key)
            if bm is None:
                bm = tiles[key] = bmesh.new()
            near_r = math.hypot(cx + 40.0, cy)
            res = build_building(bm, M, b, r, near_r, mp, detail=near_r < 230.0)
            if res:
                n += 1
                B.tops.append((cx, cy, 0.5 * math.sqrt(abs(pf.signed_area(p))) * 1.4, pf.gz(cx, cy) + res[0]))
        nf = 0
        for (i, j), bm in sorted(tiles.items()):
            nf += len(bm.faces)
            # unused materials are harmless; one shared list keeps every tile identical
            pf.mesh_obj("town_%d_%d" % (i, j), bm, M["list"])
        pf.log("town: %d mapped buildings drawn as Pisa houses (%d faces in %d tiles)" % (n, nf, len(tiles)))
        STATE["n"] = n
        return n

    pf_city.osm_buildings = osm_buildings

    class FarProxy:
        """Far-ring boxes with a pitched roof instead of a flat lid (the engine draws flat ones there)."""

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
            if (h and h > 14.0) or (lv and lv > 4):
                capped += 1
            if h:
                fb[5] = min(h, 14.0)
            if lv:
                fb[6] = min(lv, 4)
            out.append(fb)
        mp.far_buildings = out
        pf.log("town: far ring: %d mapped buildings, %d capped at 4 storeys" % (len(out), capped))
        # pitched roofs carry no parapets or roof clutter (the engine's riders stand on flat lids only)
        keep = (pf_city.parapet, pf_city.roof_gear)
        pf_city.parapet = lambda *a, **k: None
        pf_city.roof_gear = lambda *a, **k: None
        try:
            return orig_far(mp, FarProxy(B), trees, rng)
        finally:
            pf_city.parapet, pf_city.roof_gear = keep

    pf_city.far_city = far_city
