"""Everything round the three pyramids, hand-modelled at its mapped place (map/ruins.json is written by map/trim.py from the OSM
extract: mastabas, temples and boat pits). Frame as landmark.py. Sections: the Great Sphinx; Khafre's valley temple and the Sphinx
temple; the mortuary temples and causeways; Khufu's basalt pavement; the boat pits; the mastaba fields (Western, Eastern and
Central cemeteries); rock outcrops; the Sound and Light terraces, the panorama viewpoint and the visitor facilities; coaches and
cars in the car parks; camels, horses, carts and people (CC0 models, assets/assets.json 'props')."""
import json, math, os, random, sys
import bmesh
import bpy
from mathutils import Vector, Matrix
import pf_core as pf

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import gizalib as gl
from gizalib import hsh

PADS = json.load(open(os.path.join(D, "map", "pads.json")))
SPHINX = (331.0, -430.0)
KEEP_OUT = [(331.0, -430.0, 45.0), (125.0, -639.5, 30.0), (400.0, -460.0, 55.0)]
MEASURES = {}
MODELS = os.path.join(D, "assets", "models")


def poly_area(p):
    return abs(0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))))


def rect_of(p):
    """Oriented bounding rectangle by the polygon's principal axis: centre x, y, width, depth, rotation."""
    n = len(p)
    cx, cy = sum(q[0] for q in p) / n, sum(q[1] for q in p) / n
    sxx = sum((q[0] - cx) ** 2 for q in p)
    syy = sum((q[1] - cy) ** 2 for q in p)
    sxy = sum((q[0] - cx) * (q[1] - cy) for q in p)
    th = 0.5 * math.atan2(2 * sxy, sxx - syy)
    ca, sa = math.cos(th), math.sin(th)
    us = [(q[0] - cx) * ca + (q[1] - cy) * sa for q in p]
    vs = [-(q[0] - cx) * sa + (q[1] - cy) * ca for q in p]
    return (cx + ((max(us) + min(us)) / 2) * ca - ((max(vs) + min(vs)) / 2) * sa,
            cy + ((max(us) + min(us)) / 2) * sa + ((max(vs) + min(vs)) / 2) * ca, max(us) - min(us), max(vs) - min(vs), th)


def inside(p, x, y):
    c = False
    j = len(p) - 1
    for i in range(len(p)):
        if (p[i][1] > y) != (p[j][1] > y) and x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]:
            c = not c
        j = i
    return c


def mats():
    M = {}
    for nm, col, r in (("lime0", (0.52, 0.37, 0.19), 0.95), ("lime1", (0.58, 0.43, 0.23), 0.95), ("lime2", (0.64, 0.49, 0.28), 0.95),
                       ("dust", (0.68, 0.53, 0.31), 0.97), ("granite", (0.30, 0.14, 0.10), 0.8), ("basalt", (0.05, 0.05, 0.055), 0.6),
                       ("pale", (0.74, 0.65, 0.50), 0.9), ("dark", (0.015, 0.012, 0.01), 1.0), ("rail", (0.55, 0.50, 0.38), 0.7),
                       ("rock0", (0.40, 0.29, 0.16), 0.97), ("rock1", (0.33, 0.24, 0.13), 0.97), ("rock2", (0.47, 0.35, 0.20), 0.97), ("patch0", (0.36, 0.26, 0.14), 1.0), ("patch1", (0.70, 0.56, 0.34), 1.0), ("patch2", (0.58, 0.43, 0.24), 1.0),
                       ("mudbrick", (0.40, 0.27, 0.15), 1.0), ("shade", (0.78, 0.74, 0.66), 0.9), ("seat", (0.58, 0.52, 0.42), 0.95),
                       ("steel", (0.30, 0.31, 0.33), 0.5), ("lamp", (0.9, 0.8, 0.55), 0.4)):
        # "stone" in a name makes the page draw the wall as coursed blocks; "seat" must not be a name (it holds "sea": water)
        full = {"lime0": "gn_limestone0", "lime1": "gn_limestone1", "lime2": "gn_limestone2", "pale": "gn_stone_pale", "seat": "gn_bleacher"}.get(nm, "gn_" + nm)
        M[nm] = pf.simple_mat(full, col, r, 0.5 if nm == "steel" else 0.0)
    return M


def drape_ribbon(b, pts, hw, lift, m, step=5.0, top=0.0):
    """A strip of width 2*hw along a polyline, laid on the ground (every `step` m) plus `lift`."""
    path = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        k = max(1, int(L / step))
        for i in range(k):
            path.append((x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k))
    path.append(pts[-1])
    left, right = [], []
    for i, (x, y) in enumerate(path):
        a = path[max(i - 1, 0)]
        c = path[min(i + 1, len(path) - 1)]
        dx, dy = c[0] - a[0], c[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        zl = pf.gz(x + nx * hw, y + ny * hw) + lift
        zr = pf.gz(x - nx * hw, y - ny * hw) + lift
        left.append(b.verts.new((x + nx * hw, y + ny * hw, zl)))
        right.append(b.verts.new((x - nx * hw, y - ny * hw, zr)))
    for i in range(len(path) - 1):
        b.faces.new((right[i], right[i + 1], left[i + 1], left[i])).material_index = m
    return path


# ------------------------------------------------------------------------------------------------------------------ temples
def walled_rect(b, c, w, d, rot, z0, wall_t, h, m_wall, m_top=None, gaps=(), skirt=1.0):
    """Four walls of thickness wall_t round a rectangle (outer size w x d, turned by rot); `gaps` = list of (side, offset, width)
    to leave doorways in: side 0 south, 1 east, 2 north, 3 west (in the rectangle's own frame)."""
    ca, sa = math.cos(rot), math.sin(rot)

    def P(u, v):
        return (c[0] + ca * u - sa * v, c[1] + sa * u + ca * v)

    hw, hd = w / 2, d / 2
    segs = [(-hw, -hd, hw, -hd + wall_t, 0), (hw - wall_t, -hd, hw, hd, 1), (-hw, hd - wall_t, hw, hd, 2), (-hw, -hd, -hw + wall_t, hd, 3)]
    for u0, v0, u1, v1, side in segs:
        cuts = [(o - gw / 2, o + gw / 2) for sd, o, gw in gaps if sd == side]
        along = (u0, u1) if side in (0, 2) else (v0, v1)
        edges = [along[0]]
        for a, bb in sorted(cuts):
            edges += [a, bb]
        edges.append(along[1])
        for k in range(0, len(edges), 2):
            a, bb = edges[k], edges[k + 1]
            if bb - a < 0.5:
                continue
            q = [(a, v0), (bb, v0), (bb, v1), (a, v1)] if side in (0, 2) else [(u0, a), (u1, a), (u1, bb), (u0, bb)]
            pts = [P(*t) for t in q]
            lo = min(pf.gz(*pt) for pt in pts) - skirt
            gl.battered(b, pts, lo + skirt, h + (z0 - lo - skirt), 0.0, m_wall, m_top if m_top is not None else m_wall, skirt=skirt)


def pillars(b, c, rot, rows, cols, du, dv, size, h, z0, m):
    ca, sa = math.cos(rot), math.sin(rot)
    for i in range(rows):
        for j in range(cols):
            u, v = (j - (cols - 1) / 2) * du, (i - (rows - 1) / 2) * dv
            x, y = c[0] + ca * u - sa * v, c[1] + sa * u + ca * v
            g = pf.gz(x, y)
            pf.cube(b, (x, y, g + h / 2 - 0.4), (size, size, h + 0.8), rotz=rot, mat=m)


def temples(M, ml):
    # Khafre's valley temple and the Sphinx temple, east of the Sphinx; the Sphinx faces its temple (mapped: 404,-486 and 405,-433)
    b = bmesh.new()
    z = pf.gz(404, -486)
    walled_rect(b, (405, -487), 46.0, 44.0, 0.0, z, 6.5, 8.0, 4, 3, gaps=[(1, 0, 3.0), (1, 12, 3.0), (3, 0, 4.0)])      # granite-faced megalithic walls
    pillars(b, (402, -487), 0.0, 5, 3, 7.0, 6.2, 2.4, 4.6, z, 4)                                                       # the T-shaped hall's granite piers
    gl.box(b, 389.0, -502.0, z - 0.3, 421.0, -472.0, z + 0.25, 3)                                                                # alabaster floor
    pf.mesh_obj("Khafre valley temple", b, [M[k] for k in ("lime0", "lime1", "lime2", "dust", "granite")])
    b = bmesh.new()
    z = pf.gz(399, -433)
    walled_rect(b, (399, -433), 50.0, 48.0, 0.0, z, 5.0, 6.5, 0, 3, gaps=[(1, 0, 4.0), (3, 0, 4.0), (0, 0, 3.0)])
    pillars(b, (399, -433), 0.0, 4, 6, 6.2, 7.0, 2.0, 5.4, z, 1)                                                          # 24 piers round the open court
    pf.mesh_obj("Sphinx temple", b, [M[k] for k in ("lime0", "lime1", "lime2", "dust")])
    # Amenhotep II's little temple north of it, and the mud-brick enclosure wall of Thutmose IV round the Sphinx's front
    b = bmesh.new()
    z = pf.gz(380, -397)
    walled_rect(b, (380, -397), 22.0, 16.0, 0.0, z, 2.2, 3.2, 12, 12)
    for x0, y0, x1, y1 in ((296, -386, 396, -383.5), (332, -477, 396, -474.5)):
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        lo = min(pf.gz(*p) for p in pts)
        gl.battered(b, pts, lo + 0.5, 3.0, 0.0, 12, 12)
    pf.mesh_obj("Sphinx mud-brick walls", b, [M["lime0"]] * 12 + [M["mudbrick"]])
    # Khafre's mortuary temple against the east face (mapped outline), Menkaure's two temples (low ruins)
    for p in ml:
        nm = p.get("name") or ""
        if "للخفر" in nm:
            cx, cy, w, d, th = rect_of(p["p"])
            b = bmesh.new()
            z = min(pf.gz(x, y) for x, y in p["p"])
            walled_rect(b, (cx, cy), max(w, d), min(w, d), th if w >= d else th + math.pi / 2, z, 4.5, 4.0, 0, 3, gaps=[(1, 0, 6.0), (3, 0, 6.0), (0, 8, 3.0)])
            c2 = (cx, cy)
            pillars(b, c2, th if w >= d else th + math.pi / 2, 3, 6, 8.0, 7.0, 2.2, 5.2, z, 1)
            pf.mesh_obj("Khafre mortuary temple", b, [M[k] for k in ("lime0", "lime1", "lime2", "dust", "granite")])
        elif "منقرع" in nm:
            cx, cy, w, d, th = rect_of(p["p"])
            b = bmesh.new()
            z = min(pf.gz(x, y) for x, y in p["p"])
            walled_rect(b, (cx, cy), w, d, th, z, 3.0, 2.6, 12, 12)
            walled_rect(b, (cx, cy), w * 0.55, d * 0.5, th, z, 2.4, 2.0, 12, 12)
            pf.mesh_obj("Menkaure valley temple", b, [M["lime0"]] * 12 + [M["mudbrick"]])
    b = bmesh.new()                                      # Menkaure's mortuary temple, east of his pyramid
    z = pf.gz(-476, -728)
    walled_rect(b, (-476, -728), 42.0, 34.0, 0.0, z, 3.5, 3.2, 0, 3, gaps=[(1, 0, 4.0)])
    pf.mesh_obj("Menkaure mortuary temple", b, [M[k] for k in ("lime0", "lime1", "lime2", "dust")])
    # Khufu's mortuary temple: black basalt pavement, 52.2 m north-south and 40 m east-west, and stumps of its limestone walls
    b = bmesh.new()
    cxk, cyk = 146.0, 22.4
    z = pf.gz(cxk, cyk)
    gl.box(b, cxk - 20, cyk - 26.1, z - 0.4, cxk + 20, cyk + 26.1, z + 0.12, 5)
    for u in range(-3, 4):
        for v in range(-4, 5):
            if hsh(u, v, 77) < 0.12:
                gl.box(b, cxk + u * 5.6 - 1.2, cyk + v * 5.6 - 2.0, z + 0.1, cxk + u * 5.6 + 1.2, cyk + v * 5.6 + 2.0, z + 0.1 + 0.4 + hsh(u, v) * 1.0, 3)
    for x0, y0, x1, y1 in ((cxk - 20, cyk - 26.1, cxk - 17.5, cyk + 26.1), (cxk + 17.5, cyk - 26.1, cxk + 20, cyk + 26.1), (cxk - 20, cyk - 26.1, cxk + 20, cyk - 24)):
        gl.box(b, x0, y0, z + 0.1, x1, y1, z + 0.9, 0)
    pf.mesh_obj("Khufu mortuary temple pavement", b, [M["lime1"], M["lime1"], M["lime1"], M["lime2"], M["lime0"], M["basalt"]])


def causeways(M):
    # Khafre's causeway: 494.6 m from the valley temple up to the mortuary temple, a paved way between low walls (Wikipedia)
    b = bmesh.new()
    path = drape_ribbon(b, [(383.0, -478.0), (250.0, -445.0), (100.0, -405.0), (-40.0, -372.0), (-112.0, -352.0)], 4.2, 0.55, 3, step=6.0)
    pf.mesh_obj("Khafre causeway", b, [M["lime0"], M["lime1"], M["lime2"], M["pale"]])
    b = bmesh.new()
    for sgn in (-1, 1):
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy)
            nx, ny = -dy / L, dx / L
            a = (x0 + nx * 4.6 * sgn, y0 + ny * 4.6 * sgn)
            c = (x1 + nx * 4.6 * sgn, y1 + ny * 4.6 * sgn)
            z = max(pf.gz(*a), pf.gz(*c)) + 0.55
            pf.beam(b, (a[0], a[1], z + 0.6), (c[0], c[1], z + 0.6), 1.0, 1.4, mat=0)
    pf.mesh_obj("Khafre causeway walls", b, [M["lime1"]])
    b = bmesh.new()                                                  # Menkaure's causeway, more than 600 m, mud-brick corridor
    drape_ribbon(b, [(197.0, -733.0), (60.0, -731.0), (-120.0, -730.0), (-300.0, -729.0), (-440.0, -728.0)], 3.6, 0.5, 0, step=8.0)
    pf.mesh_obj("Menkaure causeway", b, [M["pale"]])


def boat_pits(M, ml):
    b = bmesh.new()
    specs = [(5.0, -106.0, 40.0, 6.0, 0.0), (5.0, -119.5, 40.0, 6.0, 0.0)]          # the two south pits; the museum over them is gone (2021)
    for p in ml:
        if "مراكب" in (p.get("name") or ""):
            cx, cy, w, d, th = rect_of(p["p"])
            specs.append((cx, cy, max(w, d), min(w, d), th if w >= d else th + math.pi / 2))
    for cx, cy, L, W, th in specs:
        ca, sa = math.cos(th), math.sin(th)
        corners = [(cx + ca * u - sa * v, cy + sa * u + ca * v) for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
        z = max(pf.gz(*q) for q in corners) + 0.05
        pf.extrude(b, [(cx + ca * u - sa * v, cy + sa * u + ca * v) for u, v in ((-L / 2 - 1.0, -W / 2 - 1.0), (L / 2 + 1.0, -W / 2 - 1.0), (L / 2 + 1.0, W / 2 + 1.0), (-L / 2 - 1.0, W / 2 + 1.0))], z - 0.2, z + 0.5, 1)
        pf.extrude(b, corners, z + 0.5, z + 0.56, 7)                                 # the pit: a dark rectangle in its pale kerb
        # railing posts on the long sides
        for k in range(0, int(L // 4) + 1):
            for sg in (-1, 1):
                u, v = -L / 2 - 0.4 + k * 4.0, sg * (W / 2 + 0.7)
                x, y = cx + ca * u - sa * v, cy + sa * u + ca * v
                pf.beam(b, (x, y, z + 0.3), (x, y, z + 1.4), 0.1, mat=2)
    pf.mesh_obj("Khufu boat pits", b, [M["lime0"], M["lime2"], M["rail"], M["pale"], M["granite"], M["basalt"], M["dust"], M["dark"]])


# ------------------------------------------------------------------------------------------------------------------ mastabas
def mastabas(M, ml):
    tones = [M["lime0"], M["lime1"], M["lime2"], M["dust"], M["dark"]]
    chunks = [bmesh.new() for _ in range(3)]
    used = 0
    taken = []                                                 # outlines already built: the map draws some tombs on top of others
    order = sorted(range(len(ml)), key=lambda k: -poly_area(ml[k]["p"]))
    for i in order:
        p = ml[i]
        nm = p.get("name") or ""
        if "للخفر" in nm or "منقرع" in nm or "مراكب" in nm or p.get("skip"):
            continue
        a = poly_area(p["p"])
        if a < 25:
            continue
        cx, cy, w, d, th = rect_of(p["p"])
        if any(a[0] == "r" and abs(cx - a[1]) < a[3] + math.hypot(w, d) / 2 and abs(cy - a[2]) < a[4] + math.hypot(w, d) / 2 for a in AVOID):
            continue
        mine = gl.rect((cx, cy), max(w * 0.96, 3.0) + 1.0, max(d * 0.96, 3.0) + 1.0, th)
        if any(inside(q, cx, cy) or any(inside(q, *c) for c in mine) or any(inside(mine, *c) for c in q) for q in taken):
            continue
        taken.append(mine)
        b = chunks[i % 3]
        if a > 2200:                                              # a walled field, not a tomb: a low platform with a rim
            pts = p["p"]
            lo = min(pf.gz(*q) for q in pts)
            gl.battered(b, pts, lo + 0.6, 1.1, 0.25, 0, 3)
            continue
        w, d = max(w * 0.96, 3.0), max(d * 0.96, 3.0)
        corners = gl.rect((cx, cy), w, d, th)
        lo, hi = gl.on_ground(corners)
        h = min(1.4 + 1.6 * hsh(i, 1) + a * 0.0025, 4.4)
        m = int(hsh(i, 2) * 3)
        # sides are the battered limestone; top is paler
        ins = gl.battered(b, corners, lo + 0.4, h + (hi - lo) * 0.6, 0.12, m, 3, skirt=1.2 + (hi - lo))
        if a > 450 and hsh(i, 6) < 0.35:                            # a chapel block against the east side
            ca, sa = math.cos(th), math.sin(th)
            x, y = cx + ca * (w / 2 + 1.1), cy + sa * (w / 2 + 1.1)
            pf.cube(b, (x, y, lo + 1.6), (2.2, min(d * 0.35, 4.5), 3.0), rotz=th, mat=1)
        used += 1
    for k, b in enumerate(chunks):
        pf.mesh_obj("Mastabas %d" % (k + 1), b, tones)
    MEASURES["mastabas"] = float(used)
    return used


# ------------------------------------------------------------------------------------------------------------------ rocks
def rock_mesh(b, x, y, r, seed, m, flat=0.55):
    z = pf.gz(x, y)
    vs = []
    n = 7
    top = b.verts.new((x + (hsh(seed, 1) - 0.5) * r * 0.4, y + (hsh(seed, 2) - 0.5) * r * 0.4, z + r * flat * (0.8 + 0.5 * hsh(seed, 3))))
    ring = []
    for i in range(n):
        a = 2 * math.pi * (i + hsh(seed, 4, i) * 0.4) / n
        rr = r * (0.7 + 0.5 * hsh(seed, 5, i))
        ring.append(b.verts.new((x + math.cos(a) * rr, y + math.sin(a) * rr, pf.gz(x + math.cos(a) * rr, y + math.sin(a) * rr) - 0.55 - 0.3 * r)))
    mid = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5 + hsh(seed, 7, i) * 0.3) / n
        rr = r * (0.55 + 0.3 * hsh(seed, 8, i))
        mid.append(b.verts.new((x + math.cos(a) * rr, y + math.sin(a) * rr, z + r * flat * (0.45 + 0.3 * hsh(seed, 9, i)))))
    for i in range(n):
        j = (i + 1) % n
        b.faces.new((ring[i], ring[j], mid[j])).material_index = m
        b.faces.new((ring[i], mid[j], mid[i])).material_index = m
        b.faces.new((mid[i], mid[j], top)).material_index = m
    return top


def outcrops(M, mp):
    """Limestone boulders and ledges: thick on the scarps and wadi edges, thin on the open plateau; none on the village side."""
    b = [bmesh.new() for _ in range(2)]
    rnd = random.Random(5)
    n = 0
    tries = 0
    while n < 2300 and tries < 60000:
        tries += 1
        x, y = rnd.uniform(-1500, 1100), rnd.uniform(-1500, 1100)
        if math.hypot(x - 5, y - 22) < 135 or math.hypot(x + 369, y + 351) < 125 or math.hypot(x + 556, y + 728) < 85 or (x > 200 and -250 < y < 120):
            continue
        z = pf.gz(x, y)
        if z < -41.0 or not free(x, y, 6.0) or (-600 < x < -140 and -150 < y < 260) or (150 < x < 420 and -300 < y < 130) or math.hypot(x + 939, y + 48) < 12 or math.hypot(x + 239, y + 1228) < 12:
            continue                                               # the valley floor, or something built there
        sl = abs(pf.gz(x + 6, y) - pf.gz(x - 6, y)) + abs(pf.gz(x, y + 6) - pf.gz(x, y - 6))
        p = 0.05 + min(sl / 7.0, 1.0) * 0.9
        if rnd.random() > p:
            continue
        r = rnd.choice((0.8, 1.1, 1.5, 2.0, 2.8)) * (1.0 + 1.0 * min(sl / 8.0, 1.0) * rnd.random())
        if any(math.hypot(x - qx, y - qy) < r * 1.5 + qr * 1.5 + 0.8 for qx, qy, qr in ROCKS):
            continue
        rock_mesh(b[n % 2], x, y, r, n, int(rnd.random() * 3))
        ROCKS.append((x, y, r))
        n += 1
    for k, bb in enumerate(b):
        pf.mesh_obj("Rock outcrops %d" % (k + 1), bb, [M["rock0"], M["rock1"], M["rock2"]], smooth=True)
    MEASURES["rocks"] = float(n)


def patches(M, ml, mp):
    """Flat blotches of darker rock, pale wind-blown sand and rust-coloured gravel laid on the plateau and the sand to break up the
    single sand colour, and wheel-worn tracks between the sites."""
    rnd = random.Random(21)
    cents = [rect_of(p["p"])[:2] for p in ml]
    done = []
    b = bmesh.new()
    n = 0
    tries = 0
    while n < 260 and tries < 20000:
        tries += 1
        x, y = rnd.uniform(-1450, 1000), rnd.uniform(-1450, 1000)
        z = pf.gz(x, y)
        if z < -40.0 or math.hypot(x - 5, y - 22) < 150 or math.hypot(x + 369, y + 351) < 140 or math.hypot(x + 556, y + 728) < 100 or (x > 250 and -560 < y < -330):
            continue
        r = rnd.uniform(9, 38)
        if any(abs(cx - x) < r + 25 and abs(cy - y) < r + 25 for cx, cy in cents) or not free(x, y, r * 1.3 + 4.0):
            continue
        if any(math.hypot(x - qx, y - qy) < r * 1.3 + qr + 3.0 for qx, qy, qr in ROCKS):
            continue
        sl = abs(pf.gz(x + 8, y) - pf.gz(x - 8, y)) + abs(pf.gz(x, y + 8) - pf.gz(x, y - 8))
        if sl > 3.5:
            continue
        if any(math.hypot(x - qx, y - qy) < r + qr + 4 for qx, qy, qr in done):
            continue
        done.append((x, y, r))
        m = rnd.choice((0, 0, 1, 1, 2))
        ang = rnd.uniform(0, math.pi)
        el = rnd.uniform(0.45, 1.0)
        c0 = b.verts.new((x, y, pf.gz(x, y) + 0.14))
        rings = []
        for rr in (0.5, 1.0):
            ring = []
            for i in range(12):
                a = 2 * math.pi * i / 12
                k = r * rr * (0.75 + 0.4 * hsh(n, i, int(rr * 10)))
                u, v = k * math.cos(a), k * el * math.sin(a)
                px, py = x + u * math.cos(ang) - v * math.sin(ang), y + u * math.sin(ang) + v * math.cos(ang)
                ring.append(b.verts.new((px, py, pf.gz(px, py) + 0.14 - 0.1 * (rr > 0.9))))
            rings.append(ring)
        for i in range(12):
            j = (i + 1) % 12
            b.faces.new((c0, rings[0][i], rings[0][j])).material_index = m + 0
            b.faces.new((rings[0][i], rings[1][i], rings[1][j], rings[0][j])).material_index = m
        n += 1
    pf.mesh_obj("Ground patches", b, [M["patch0"], M["patch1"], M["patch2"]])
    MEASURES["patches"] = float(n)


# ------------------------------------------------------------------------------------------------------------------ visitors
def terraces(M):
    """Sound and Light show: stepped seating facing the Sphinx on the plateau's lip east of it (mapped 'Sound & Light Show' at 544,-514)."""
    b = bmesh.new()
    cx, cy = 548.0, -512.0
    z = pf.gz(cx, cy)
    for r in range(7):
        x0 = cx + r * 3.6
        gl.box(b, x0, cy - 34 + r * 1.4, z - 0.5, x0 + 3.2, cy + 34 - r * 1.4, z + 0.45 * (r + 1), 14)
    gl.box(b, cx - 12, cy - 10, z - 0.3, cx - 3, cy + 10, z + 0.35, 6)                      # the control platform
    for k in range(-3, 4):
        pf.beam(b, (cx - 20, cy + k * 12, z), (cx - 20, cy + k * 12, z + 6.5), 0.22, mat=15)   # lamp masts: the show's projectors
        gl.box(b, cx - 20.3, cy + k * 12 - 0.5, z + 6.4, cx - 19.7, cy + k * 12 + 0.5, z + 7.0, 16)
    pf.mesh_obj("Sound and Light terraces", b, [M["lime0"], M["lime1"], M["lime2"], M["dust"], M["dark"], M["basalt"], M["pale"], M["dark"], M["rail"], M["rail"], M["rail"], M["rail"], M["rail"], M["rail"], M["seat"], M["steel"], M["lamp"]])


def viewpoint(M):
    """The panorama point between Khufu and Khafre (mapped 'pyramids of Giza' viewpoint at 18,-387): a paved terrace with a railing."""
    b = bmesh.new()
    cx, cy = 18.0, -387.0
    z = pf.gz(cx, cy)
    gl.box(b, cx - 9, cy - 5, z - 0.4, cx + 9, cy + 5, z + 0.55, 0)
    for k in range(0, 19):
        x = cx - 9 + k
        pf.beam(b, (x, cy + 5.0, z + 0.55), (x, cy + 5.0, z + 1.6), 0.07, mat=1)
    pf.beam(b, (cx - 9, cy + 5.0, z + 1.6), (cx + 9, cy + 5.0, z + 1.6), 0.07, mat=1)
    gl.box(b, cx - 3.5, cy - 4.0, z + 0.55, cx + 3.5, cy - 1.5, z + 3.2, 2)                      # a small shaded kiosk
    gl.box(b, cx - 4.2, cy - 4.6, z + 3.2, cx + 4.2, cy - 0.9, z + 3.45, 3)
    pf.mesh_obj("Panorama viewpoint", b, [M["pale"], M["steel"], M["shade"], M["dust"]])


def mena_house_wall(M):
    pass


# ------------------------------------------------------------------------------------------------------------------ models
def load(fname, name, **kw):
    import pf_life
    coll = pf.collection("nb_protos", hidden=True)
    return pf_life.load_model(os.path.join(MODELS, fname), name, coll, **kw)


def decimated(o, faces):
    """A copy of the object's mesh cut down to about `faces` triangles. The prototype sits in an excluded collection, which the
    depsgraph skips, so it is linked into the scene for the moment."""
    me = o.data
    if len(me.polygons) <= faces:
        return me
    sc = bpy.context.scene.collection
    sc.objects.link(o)
    md = o.modifiers.new("dec", "DECIMATE")
    md.ratio = max(0.0005, faces / float(len(me.polygons)))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    sc.objects.unlink(o)
    pf.log("camel mesh: %d -> %d faces" % (len(me.polygons), len(new.polygons)))
    return new


def slim(o, tris):
    """Cut a prototype down for the page: forty cars at 14,000 triangles each would be most of the file."""
    if o:
        o.data = decimated(o, tris)
    return o


def put(name, me, x, y, yaw, scale=1.0, dz=0.0):
    o = bpy.data.objects.new(name, me)
    o.location = (x, y, pf.gz(x, y) + dz)
    o.rotation_euler = (0, 0, math.radians(yaw))
    o.scale = (scale,) * 3
    pf.link_obj(o)
    return o


def recolour(me, repl):
    """A copy of a mesh with some materials replaced: {old material name part: (r, g, b)}."""
    new = me.copy()
    for i, m in enumerate(new.materials):
        for key, col in repl.items():
            if m and key in m.name:
                new.materials[i] = pf.simple_mat("gn_" + key + "_%d" % int(col[0] * 100 + col[1] * 10), col, 0.5)
    return new


def parking_slots(poly, w, L, rnd):
    """Stall centres on a grid inside a polygon, along its longest side."""
    cx, cy, ww, dd, th = rect_of(poly)
    ca, sa = math.cos(th), math.sin(th)
    out = []
    u = -ww / 2 + L / 2 + 1.0
    while u < ww / 2 - L / 2:
        v = -dd / 2 + w / 2 + 1.0
        while v < dd / 2 - w / 2:
            x, y = cx + ca * u - sa * v, cy + sa * u + ca * v
            if inside(poly, x, y) and inside(poly, x + ca * L / 2, y + sa * L / 2) and inside(poly, x - ca * L / 2, y - sa * L / 2):
                out.append((x, y, math.degrees(th)))
            v += w + 0.6
        u += L + 2.0
    return out


AVOID = []
ROCKS = []


def free(x, y, r=1.5):
    """True where nothing built (a ruin, a temple, a pyramid's footing, a causeway) is within r metres of the point."""
    for a in AVOID:
        if a[0] == "d":
            if math.hypot(x - a[1], y - a[2]) < a[3] + r:
                return False
        elif abs(x - a[1]) < a[3] + r and abs(y - a[2]) < a[4] + r:
            return False
    return True


def avoid_list(ml):
    for p in ml:
        cx, cy, w, d, th = rect_of(p["p"])
        AVOID.append(("d", cx, cy, math.hypot(w, d) / 2 + 2.5))
    for x, y, r in ((405, -487, 36), (399, -433, 38), (380, -397, 16), (338, -431, 62), (548, -512, 46), (125, -640, 36), (-476, -728, 30), (207, -735, 26)):
        AVOID.append(("d", x, y, r))
    for x in range(300, 400, 14):
        AVOID.append(("d", x, -385, 5))
    for x in range(332, 400, 14):
        AVOID.append(("d", x, -476, 5))
    cw = [(383, -478), (250, -445), (100, -405), (-40, -372), (-112, -352)]
    for (x0, y0), (x1, y1) in zip(cw, cw[1:]):
        for k in range(int(math.hypot(x1 - x0, y1 - y0) // 12) + 1):
            t = k * 12.0 / max(math.hypot(x1 - x0, y1 - y0), 1.0)
            AVOID.append(("d", x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 9))
    for x in range(-400, 200, 40):
        AVOID.append(("d", x, -731 + (x + 400) * 0.005, 6))
    for cx, cy, hw, hh in ((4.8, 22.4, 120, 120), (-368.8, -351.3, 112, 112), (-556.3, -728, 56, 57), (146, 22.4, 24, 29), (5, -113, 24, 9), (18, -387, 11, 7)):
        AVOID.append(("r", cx, cy, hw, hh))
    for cx, cy, b in ((201.5, -37.6, 49.5), (197.1, -91.6, 50), (197.1, -149, 46.25), (-565.8, -834.6, 44), (-613.3, -833.7, 31.2), (-658.6, -835.2, 28.4)):
        AVOID.append(("r", cx, cy, b / 2 + 3, b / 2 + 3))


def visitors(M, mp):
    rnd = random.Random(11)
    # coaches (the engine itself parks cars in the mapped car parks): pulled up at the Sphinx and the pyramids' roads and in the big lots
    coach = slim(load("city-bus.glb", "nb_p_coach", yaw=90, length=12.2), 3500)
    ncoach = 0
    if coach:
        white = recolour(coach.data, {"body_pbr": (0.85, 0.85, 0.83), "paint_sky": (0.2, 0.35, 0.55)})
        blue = recolour(coach.data, {"body_pbr": (0.18, 0.30, 0.52), "paint_sky": (0.85, 0.85, 0.83)})
        cream = recolour(coach.data, {"body_pbr": (0.82, 0.74, 0.55), "paint_sky": (0.5, 0.2, 0.1)})
        bodies = [white, white, blue, cream]
        for x, y, yaw in ((603, -432, 90), (598, -418, 90), (583, -392, 100), (-122, -265, 0), (-130, -240, 5), (90, 215, 180), (104, 218, 180), (572, -640, 90), (572, -652, 90)):
            if on_plateau(x, y) and (x, y) not in ((-122, -265), (90, 215)):   # two shuttle stops stay; no coaches otherwise
                continue
            if free(x, y, 8) or True:
                put("nb_coach_%d" % ncoach, white if on_plateau(x, y) else rnd.choice(bodies), x, y, yaw)
                ncoach += 1
    MEASURES["coaches"] = float(ncoach)
    people = []
    for fn, nm in (("person_man.glb", "man"), ("person_woman_casual.glb", "woman"), ("person_woman_dress.glb", "dress")):
        for i in range(3):
            o = slim(load(fn, "nb_p_%s_%d" % (nm, i), yaw=90, height=1.72, action="walk", frame=1 + i * 6), 1100)
            if o:
                people.append(o.data)
    groups = [((452, -450, 12, 32), 14), ((330, -372, 35, 5), 8), ((18, -396, 10, 3), 6), ((140, 160, 25, 10), 8), ((150, 100, 10, 25), 7),
              ((135, -125, 10, 14), 6), ((-240, -480, 20, 10), 6), ((-235, -350, 6, 45), 7), ((-440, -690, 20, 12), 6), ((592, -512, 22, 24), 10),
              ((592, -410, 12, 12), 8), ((-230, 150, 20, 20), 4)]
    npeople = 0
    for (gx, gy, gw, gd), cnt in groups:
        placed = tries = 0
        while placed < cnt and tries < 200 and people:
            tries += 1
            x, y = gx + rnd.uniform(-gw, gw), gy + rnd.uniform(-gd, gd)
            if not free(x, y, 1.2):
                continue
            put("nb_person_%d" % npeople, rnd.choice(people), x, y, rnd.uniform(0, 360), rnd.uniform(0.94, 1.06))
            npeople += 1
            placed += 1
    MEASURES["people_placed"] = float(npeople)
    cam = load("dromedary-camel.glb", "nb_p_camel", yaw=90, length=3.2)
    ncam = 0
    camels_at = []
    if cam:
        cdata = decimated(cam, 3200)
        hump = max(v.co.z for v in cdata.vertices if abs(v.co.x) < 0.5)
        cme = recolour(cdata, {"Material": (0.50, 0.36, 0.20)})
        rider_src = [p for p in people if p]
        robes = [(0.80, 0.76, 0.66), (0.20, 0.30, 0.42), (0.55, 0.50, 0.42), (0.12, 0.12, 0.13), (0.68, 0.58, 0.40)]
        for (gx, gy, gw, gd), cnt in (((455, -430, 15, 42), 6), ((165, 150, 20, 15), 5), ((140, -135, 14, 14), 4), ((-300, -500, 25, 20), 5),
                                      ((-440, -650, 20, 20), 4), ((30, -425, 25, 12), 5), ((-230, -300, 8, 25), 4)):
            yaw0 = rnd.uniform(0, 360)
            placed = tries = 0
            while placed < cnt and tries < 200:
                tries += 1
                x, y = gx + rnd.uniform(-gw, gw), gy + rnd.uniform(-gd, gd)
                if not free(x, y, 3.0) or any(math.hypot(x - cx2, y - cy2) < 5.0 for cx2, cy2 in camels_at):
                    continue
                camels_at.append((x, y))
                yaw = yaw0 + rnd.uniform(-35, 35)
                sc = rnd.uniform(0.94, 1.06)
                put("nb_camel_%d" % ncam, cme, x, y, yaw, sc)
                if placed % 2 == 0:
                    rider(x, y, yaw, sc, hump, rnd.choice(robes), rnd, rider_src, rnd)
                ncam += 1
                placed += 1
    MEASURES["camels"] = float(ncam)
    horse = load("low-poly-horse.glb", "nb_p_horse", yaw=90, length=2.3)
    cart = slim(load("horse-cart.glb", "nb_p_cart", yaw=90, length=3.8, skip=["apples", "crate"]), 2500)
    nh = 0
    horses_at = []
    if horse:
        for (gx, gy, gw, gd), cnt in (((75, 185, 14, 8), 4), ((612, -300, 10, 25), 3), ((-150, -250, 10, 15), 3)):
            placed = tries = 0
            while placed < cnt and tries < 100:
                tries += 1
                x, y = gx + rnd.uniform(-gw, gw), gy + rnd.uniform(-gd, gd)
                yaw = rnd.uniform(0, 360)
                ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                if not (free(x, y, 3.0) and free(x - ca * 3.3, y - sa * 3.3, 2.5)):
                    continue
                if any(math.hypot(x - hx, y - hy) < 9.0 for hx, hy in horses_at):      # a horse and its cart reach 6 m: no two share ground
                    continue
                horses_at.append((x, y))
                put("nb_horse_%d" % nh, horse.data, x, y, yaw)
                if cart and placed % 2 == 1:
                    put("nb_cart_%d" % nh, cart.data, x - ca * 3.3, y - sa * 3.3, yaw)
                nh += 1
                placed += 1
    MEASURES["horses"] = float(nh)
    for o in list(pf.collection("nb_protos").objects):         # the prototypes were only for copying their meshes
        bpy.data.objects.remove(o, do_unlink=True)


def rider(x, y, yaw, sc, hump, robe, rnd, srcs, r2):
    """A man in a galabeya on a camel: the torso of a downloaded person set on the hump, a robe in a lathe over the saddle."""
    if not srcs:
        return
    me = rnd.choice(srcs).copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0.95), plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(me)
    bm.free()
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    zt = pf.gz(x, y) + hump * sc
    sr = sc * 0.95
    o = bpy.data.objects.new("nb_rider", me)
    o.location = (x, y, zt - 0.95 * sr + 0.03)
    o.rotation_euler = (0, 0, math.radians(yaw))
    o.scale = (sr,) * 3
    pf.link_obj(o)
    b = bmesh.new()
    pf.lathe(b, [(0.40 * sc, zt), (0.34 * sc, zt + 0.22), (0.24 * sc, zt + 0.46)], seg=10)
    pf.mesh_obj("nb_robe", b, [pf.simple_mat("gn_robe_%d" % int(robe[0] * 100 + robe[2] * 10), robe, 0.9)], loc=(x, y, 0))


# ------------------------------------------------------------------------------------------------------------------ main
# Private cars and tour coaches have been kept off the plateau since April 2025; visitors ride electric shuttle buses
# (https://english.ahram.org.eg/News/544317.aspx, https://www.euronews.com/2025/04/24/egypt-travel-pyramids-of-giza-revamp-project-hopes-to-curb-congestion-and-aggressive-vendo).
# The circle round the monuments is an estimate of the fenced ground; place.json life.no_cars holds the same numbers.
CAR_FREE = (-200.0, -300.0, 720.0)


def on_plateau(x, y):
    return math.hypot(x - CAR_FREE[0], y - CAR_FREE[1]) < CAR_FREE[2]


def car_free(mp):
    """People on foot on the longer mapped ways beyond the 600 m the engine fills itself (the engine keeps
    traffic and parked cars out of life.no_cars)."""
    ways = []
    for r in mp.roads:
        q = [tuple(t[:2]) for t in r["p"]]
        L = sum(math.dist(u, v) for u, v in zip(q, q[1:]))
        m = q[len(q) // 2]
        if L > 180 and on_plateau(*m) and math.hypot(*m) > 450:
            ways.append((L, q))
    total = 0
    if hasattr(pf, "walk"):
        for L, q in sorted(ways, reverse=True)[:8]:
            k = max(6, int(L / 45))
            pf.walk(q, k, 2.5)
            total += k
    pf.log("giza: %d walkers on %d long ways of the car-free plateau" % (total, min(8, len(ways))))


def build(mp):
    car_free(mp)
    M = mats()
    ml = []
    rp = os.path.join(D, "map", "ruins.json")
    if os.path.exists(rp):
        ml = json.load(open(rp))
    avoid_list(ml)
    steps = (("sphinx", lambda: sphinx_build(M)), ("temples", lambda: temples(M, ml)), ("causeways", lambda: causeways(M)),
             ("boat pits", lambda: boat_pits(M, ml)), ("mastabas", lambda: mastabas(M, ml)), ("outcrops", lambda: outcrops(M, mp)), ("patches", lambda: patches(M, ml, mp)),
             ("terraces", lambda: terraces(M)), ("viewpoint", lambda: viewpoint(M)), ("visitors", lambda: visitors(M, mp)))
    for nm, fn in steps:
        try:
            fn()
        except Exception as e:
            import traceback
            pf.log("NEIGHBOURS step failed:", nm, repr(e))
            pf.log(traceback.format_exc()[-600:])
    # the coaches come with one copy of each material per model loaded; identical ones are one material (draw calls)
    for o in bpy.data.objects:
        for slot in getattr(o, "material_slots", []):
            mat = slot.material
            if mat and mat.name.startswith("city-bus") and mat.name[-4:-3] == ".":
                base = bpy.data.materials.get(mat.name[:-4])
                if base and all(abs(a - b) < 0.01 for a, b in zip(base.diffuse_color, mat.diffuse_color)):
                    slot.material = base
    # Khentkawes I's tomb: a rock plinth with a smaller block on top, 18.5 m in all (mapped 45 x 44 m)
    b = bmesh.new()
    z1 = pf.gz(125.0, -639.5)
    pf.cube(b, (125.0, -639.5, z1 + 3.5), (45.2, 43.8, 13.0), mat=0)
    pf.cube(b, (125.0, -639.5, z1 + 14.25), (28.0, 21.0, 8.5), mat=1)
    pf.mesh_obj("Khentkawes tomb", b, [M["lime0"], M["lime1"]])
    pf.MEASURES.update(MEASURES)
    return {}


def sphinx_build(M):
    import sphinx
    z0 = pf.gz(*SPHINX)
    tones = [pf.simple_mat("gn_sphinx_body", (0.52, 0.37, 0.175), 0.95),
             pf.simple_mat("gn_sphinx_stone", (0.56, 0.42, 0.23), 0.93),        # "stone" in the name: the page draws coursed blocks
             pf.simple_mat("gn_sphinx_head", (0.37, 0.25, 0.135), 0.9),
             pf.simple_mat("gn_sphinx_band", (0.29, 0.195, 0.105), 0.92),
             pf.simple_mat("gn_sphinx_bed", (0.42, 0.29, 0.14), 0.97),
             pf.simple_mat("gn_sphinx_stele", (0.11, 0.05, 0.04), 0.97)]
    ob = sphinx.build(SPHINX[0], SPHINX[1], z0, tones)
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    MEASURES["sphinx_length"] = max(v.x for v in vs) - min(v.x for v in vs)
    MEASURES["sphinx_height"] = max(v.z for v in vs) - z0
    MEASURES["sphinx_width"] = max(v.y for v in vs) - min(v.y for v in vs)
