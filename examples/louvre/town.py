"""The streets round the Louvre, drawn as Haussmann Paris: cream limestone, six floors of tall narrow windows, a grey zinc
mansard with small dormers, stone chimney walls.

The engine draws a mapped footprint as a flat-roofed slab, which here read as white office blocks. This file replaces
`pf_city.osm_buildings` for the footprints within 700 m of the Louvre.
Each wall is one flat face; the windows are drawn by the page from the material (pf.viewer_facade), so they cost no
triangles. Buildings that place.json names, building parts, sheds and anything over 35 m stay with the engine. Past
720 m the engine's blocks stay, with cream walls and zinc-grey roofs from place.json. Cycles shows plain cream walls.

Floor height, bay, roof slope, dormer spacing and colours are estimates from photos of central Paris.
"""
import math, random
import bmesh
import pf_core as pf
import pf_city

R_NEAR = 700.0        # houses of our own inside this
R_DORMER = 260.0      # dormers and chimneys inside this
FL, BAY = 3.2, 2.4    # floor height and window bay, metres
WALLS = [(0.56, 0.48, 0.33), (0.50, 0.42, 0.29), (0.60, 0.53, 0.39)]      # linear RGB, Lutetian limestone
GLASS = (0.050, 0.058, 0.070)


def _mats():
    out = []
    for i, c in enumerate(WALLS):
        m = pf.simple_mat("paris_wall_%d" % i, c, 0.85)
        # a linked base colour: the export then keeps the viewer colour below (a constant one would overwrite it)
        nt = m.node_tree
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = (*c, 1.0)
        nt.links.new(rgb.outputs[0], next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
        # the page: the material is the glass, the bands between floors and the piers between windows are the stone
        pf.viewer_color(m, GLASS, 0.35, 0.0)
        pf.viewer_facade(m, floor=FL, panel=BAY, sill=0.34, fin=0.29, spandrel=c, fin_color=c, vary=0.12,
                         lit=0.22, lit_color=(15.0, 9.0, 3.8), glow=0.1)
        pf.viewer_emission(m, (1.0, 0.66, 0.36), 0.02)        # barely any on the stone (it striped the piers); drives the lit rooms
        out.append(m)
    zinc = pf.simple_mat("paris_zinc", (0.17, 0.19, 0.22), 0.45, 0.35)
    zinc_top = pf.simple_mat("paris_zinc_top", (0.23, 0.25, 0.28), 0.55, 0.25)
    stone = pf.simple_mat("paris_cornice", (0.64, 0.57, 0.43), 0.85)
    dark = pf.simple_mat("paris_dormer_pane", (0.03, 0.035, 0.045), 0.2)
    pot = pf.simple_mat("paris_chimney_pot", (0.38, 0.15, 0.08), 0.85)
    return out + [zinc, zinc_top, stone, dark, pot]


ZINC, TOP, STONE, DARK, POT = 3, 4, 5, 6, 7


def _face(bm, pts, mat):
    try:
        f = bm.faces.new([bm.verts.new(p) for p in pts])
    except ValueError:
        return None
    f.material_index = mat
    return f


def _clean(p):
    q = []
    for x, y in p:
        if not q or math.hypot(x - q[-1][0], y - q[-1][1]) > 0.6:
            q.append((x, y))
    if len(q) > 1 and math.hypot(q[0][0] - q[-1][0], q[0][1] - q[-1][1]) <= 0.6:
        q.pop()
    changed = True
    while changed and len(q) > 3:            # corners that turn by under half a metre are not corners
        changed = False
        for i in range(len(q)):
            a, b, c = q[i - 1], q[i], q[(i + 1) % len(q)]
            L = math.hypot(c[0] - a[0], c[1] - a[1])
            if L > 1e-6 and abs((c[0] - a[0]) * (a[1] - b[1]) - (a[0] - b[0]) * (c[1] - a[1])) / L < 0.3:
                q.pop(i)
                changed = True
                break
    return q


def house(bm, b, p, h, mp, near):
    r = random.Random(int(p[0][0] * 7.31 + p[0][1] * 13.7) & 0xffffff)
    n = len(p)
    cx, cy = sum(q[0] for q in p) / n, sum(q[1] for q in p) / n
    zb = pf.gz_min(p)
    big = h >= 11.0
    wall = r.randrange(len(WALLS))
    # the page counts floors from height 0: end the wall on a floor line so no window is cut by the cornice
    ze = math.floor((zb + max(h - (3.0 if big else 0.0), 3.2)) / FL + 0.5) * FL + 0.12
    if ze < zb + 3.0:
        ze += FL
    for i in range(n):
        a, c = p[i], p[(i + 1) % n]
        _face(bm, [(a[0], a[1], zb - 0.5), (c[0], c[1], zb - 0.5), (c[0], c[1], ze), (a[0], a[1], ze)], wall)
    edges = []
    for i in range(n):
        a, c = p[i], p[(i + 1) % n]
        L = math.hypot(c[0] - a[0], c[1] - a[1])
        if L < 2.0:
            continue
        tx, ty = (c[0] - a[0]) / L, (c[1] - a[1]) / L
        edges.append((a, c, L, tx, ty, ty, -tx))
    street = [e for e in edges if not mp.in_building((e[0][0] + e[1][0]) / 2 + e[5] * 1.4, (e[0][1] + e[1][1]) / 2 + e[6] * 1.4)]
    if near < 450.0:                                                    # the cornice on the street fronts
        for a, c, L, tx, ty, nx, ny in street:
            o = 0.35
            _face(bm, [(a[0] + nx * o, a[1] + ny * o, ze - 0.3), (c[0] + nx * o, c[1] + ny * o, ze - 0.3),
                       (c[0] + nx * o, c[1] + ny * o, ze + 0.08), (a[0] + nx * o, a[1] + ny * o, ze + 0.08)], STONE)
    # the mansard: a steep zinc slope all round, then a low cap
    rise, inset = (2.9, 1.5) if big else (1.4, 1.2)
    top = ze + rise
    per = sum(e[2] for e in edges) or 1.0
    inset = min(inset, max(0.3, 1.2 * abs(pf.signed_area(p)) / per))
    try:
        f = bm.faces.new([bm.verts.new((q[0], q[1], ze)) for q in p])
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
        res = bmesh.ops.inset_region(bm, faces=[f], thickness=inset, depth=rise, use_even_offset=True, use_boundary=True)
        zs = [v.co.z for v in f.verts]
        if max(zs) - ze > rise * 1.6 or min(zs) < ze - 0.5:             # an inset that ran wild on a thin footprint
            raise ValueError
        for s in res["faces"]:
            s.material_index = ZINC
        f.material_index = TOP
    except Exception:
        _face(bm, [(q[0], q[1], ze) for q in p], TOP)
        top = ze
    if near < R_DORMER and big and top > ze:
        for a, c, L, tx, ty, nx, ny in street:
            k = int((L - 1.0) / BAY)
            for j in range(k):
                u = L / 2 + (j - (k - 1) / 2) * BAY
                x, y = a[0] + tx * u, a[1] + ty * u
                w, o, z0, z1 = 0.55, -0.3, ze + 0.55, ze + 1.85
                q = lambda s, d, z: (x + tx * s + nx * d, y + ty * s + ny * d, z)
                _face(bm, [q(-w, o, z0), q(w, o, z0), q(w, o, z1), q(-w, o, z1)], STONE)
                _face(bm, [q(-w + 0.14, o + 0.02, z0 + 0.14), q(w - 0.14, o + 0.02, z0 + 0.14), q(w - 0.14, o + 0.02, z1 - 0.12),
                           q(-w + 0.14, o + 0.02, z1 - 0.12)], DARK)
                _face(bm, [q(-w, o, z1), q(w, o, z1), q(w, -inset, z1 + 0.12), q(-w, -inset, z1 + 0.12)], ZINC)
        if edges:                                                       # one chimney wall across the roof, with pots
            a, c, L, tx, ty, nx, ny = max(edges, key=lambda e: e[2])
            u = L * r.uniform(0.25, 0.75)
            x, y = a[0] + tx * u - nx * (inset + 1.6), a[1] + ty * u - ny * (inset + 1.6)
            if pf_city.inside(p, x, y):
                q = lambda d, s, z: (x + nx * d + tx * s, y + ny * d + ty * s, z)
                for s in (-0.3, 0.3):
                    _face(bm, [q(-1.3, s, top - 0.6), q(1.3, s, top - 0.6), q(1.3, s, top + 1.0), q(-1.3, s, top + 1.0)], wall_stone())
                _face(bm, [q(-1.3, -0.3, top + 1.0), q(1.3, -0.3, top + 1.0), q(1.3, 0.3, top + 1.0), q(-1.3, 0.3, top + 1.0)], STONE)
                for d in (-0.8, 0.0, 0.8):
                    for s0, s1 in ((-0.12, 0.12), (0.12, -0.12)):
                        _face(bm, [q(d + s0, -0.12, top + 1.0), q(d + s1, 0.12, top + 1.0), q(d + s1, 0.12, top + 1.45),
                                   q(d + s0, -0.12, top + 1.45)], POT)
    return (top, cx, cy)


def wall_stone():
    return STONE


def install():
    if getattr(pf_city, "_paris_town", False):
        return
    pf_city._paris_town = True
    engine_buildings = pf_city.osm_buildings

    def osm_buildings(mp, B, rng):
        rules = pf.cfg("neighbours", []) or []
        mine, rest = [], []
        for b in mp.buildings:
            p = b["p"]
            cx, cy = pf_city.centroid(p)
            ar = abs(pf_city.area(p))
            r = random.Random(int(cx * 7.31 + cy * 13.7) & 0xffffff)
            take = math.hypot(cx, cy) < R_NEAR and not b.get("part") and b["k"] not in pf_city.SHED and b["k"] != "ruins" \
                and ar > 20 and not mp.kept_out(cx, cy) and not (mp.keep_out and pf_city.inside(p, 0.0, 0.0)) \
                and not (rules and pf_city.neighbour_rule(b, cx, cy, rules))
            if take:
                h = pf_city.height_of(b, r, ar)
                take = h <= 35.0
            if take:
                mine.append((b, h, cx, cy, ar))
            else:
                rest.append(b)
        every, mp.buildings = mp.buildings, rest
        try:
            n = engine_buildings(mp, B, rng)
        finally:
            mp.buildings = every
        mats = _mats()
        tiles, faces, drawn = {}, 0, 0
        for b, h, cx, cy, ar in mine:
            p = _clean(b["p"])
            if len(p) < 3:
                continue
            if pf.signed_area(p) < 0:
                p.reverse()
            key = (int(math.floor(cx / 360.0)), int(math.floor(cy / 360.0)))
            if key not in tiles:
                tiles[key] = bmesh.new()
            top, _, _ = house(tiles[key], b, p, h, mp, math.hypot(cx, cy))
            B.tops.append((cx, cy, 0.7 * math.sqrt(ar), top))
            drawn += 1
        for (i, j), bm in sorted(tiles.items()):
            bm.normal_update()
            faces += len(bm.faces)
            pf.mesh_obj("paris_%d_%d" % (i, j), bm, mats)
        pf.log("town: %d footprints drawn as Paris houses (%d faces in %d tiles)" % (drawn, faces, len(tiles)))
        return n + drawn

    pf_city.osm_buildings = osm_buildings
