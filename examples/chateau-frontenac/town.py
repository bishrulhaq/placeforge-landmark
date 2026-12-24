"""The old town round the Chateau: every mapped building within 700 m as surveyed (data/town.json: walls and roof planes
fitted to the Canadian HRDEM lidar by tools/prep_town.py), and the buildings a local would name, shaped by
hand from the lidar and dated photos (Price Building, post office, City Hall, basilica, Holy Trinity, Notre-Dame-des-
Victoires, Parliament, the gates). Also the tower clocks and the flags on public buildings.

Scene metres, +X east, +Y north, z = height above sea level - 56."""
import json, math, os, random
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import pf_core as pf
import pf_city as city

PI = math.pi
# the outline of Place Royale (OSM way), for its paving
SQUARE_WAY = [(164.7, 149.4), (164.4, 152.0), (161.9, 162.1), (161.3, 164.2), (167.5, 166.3), (183.6, 170.0), (190.4, 171.5), (193.8, 157.9), (190.1, 157.2),
              (195.6, 127.5), (169.2, 129.1), (168.8, 135.0)]
MATS = {}


def srgb(r, g, b):
    return tuple((c / 255.0) ** 2.2 for c in (r, g, b))


def material(key, rgb, rough=0.85, metal=0.0, glow=0.0, warm=(1.0, 0.76, 0.48)):
    if key not in MATS:
        m = bpy.data.materials.get(key) or pf.simple_mat(key, srgb(*rgb), rough, metal)
        if glow:
            pf.viewer_emission(m, warm, glow)
        MATS[key] = m
    return MATS[key]


def materials():
    for k, c, g in (("tw_grey", (158, 152, 141), .08), ("tw_stone", (180, 171, 154), .10), ("tw_dstone", (132, 127, 118), .05),
                    ("tw_brick", (152, 84, 64), .07), ("tw_dbrick", (124, 68, 56), .05), ("tw_cream", (222, 208, 176), .10),
                    ("tw_white", (232, 229, 220), .09), ("tw_ochre", (198, 160, 104), .08), ("tw_price", (196, 184, 158), .22),
                    ("tw_trim", (236, 234, 226), .04), ("tw_band", (92, 86, 78), 0), ("tw_chim", (122, 100, 88), 0)):
        material(k, c, 0.86, glow=g * 0.5)                   # warm spill on the walls at night, the hotel stays the brightest
    for k, c, r, m in (("tw_tin", (168, 176, 182), .42, .45), ("tw_slate", (74, 76, 84), .6, .2), ("tw_copper", (100, 142, 124), .6, .15),
                       ("tw_red", (160, 56, 46), .55, .15), ("tw_blue", (66, 96, 130), .55, .2), ("tw_gravel", (118, 114, 106), .95, 0),
                       ("tw_brown", (102, 74, 62), .65, .1)):
        material(k, c, r, m)
    for k, c in (("tw_s_red", (164, 48, 42)), ("tw_s_green", (44, 96, 72)), ("tw_s_blue", (44, 74, 126)), ("tw_s_yellow", (212, 162, 56)),
                 ("tw_s_plum", (108, 56, 84)), ("tw_s_black", (48, 46, 48))):
        material(k, c, 0.6, glow=.18)
    for k in ("tw_grey", "tw_stone", "tw_dstone", "tw_brick", "tw_dbrick", "tw_cream", "tw_white", "tw_ochre"):
        painted(k)
    material("tw_pane", (54, 64, 74), 0.22)
    material("tw_lit", (62, 60, 58), 0.3, glow=1.15, warm=(1.0, 0.72, 0.38))
    material("tw_iron", (36, 40, 40), 0.55, 0.4)
    material("tw_dial", (236, 232, 218), 0.5, glow=0.55)
    material("tw_hand", (20, 20, 22), 0.5)


def painted(k):
    """A wall whose windows the page draws itself (pf.viewer_facade): no triangles, for houses seen from afar.
    Blender shows the plain wall colour."""
    key = k + "_far"
    if key in MATS or bpy.data.materials.get(key):
        MATS.setdefault(key, bpy.data.materials.get(key))
        return
    wall = MATS[k].node_tree.nodes
    col = next(n for n in wall if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value[:3]
    m = pf.simple_mat(key, tuple(col), 0.86)
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    rgb = nt.nodes.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = (*col, 1.0)
    nt.links.new(rgb.outputs[0], p.inputs["Base Color"])          # a linked colour: the page keeps diffuse_color, the glass
    m.diffuse_color = (*srgb(62, 70, 80), 1.0)
    pf.viewer_emission(m, (1.0, 0.76, 0.48), 0.05)
    pf.viewer_facade(m, floor=3.1, panel=2.4, sill=0.5, fin=0.29, spandrel=col, fin_color=col, vary=0.16, lit=0.22, lit_color=(1.0, 0.72, 0.38))
    MATS[key] = m


class M:
    """A mesh gathered as plain lists (much faster than bmesh for tens of thousands of faces)."""

    def __init__(self, name):
        self.name, self.v, self.f, self.m, self.used = name, [], [], [], []

    def face(self, pts, mat):
        if len(pts) < 3:
            return
        if mat not in self.used:
            self.used.append(mat)
        n = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(n, n + len(pts))))
        self.m.append(self.used.index(mat))

    def quad(self, a, b, c, d, mat):
        self.face((a, b, c, d), mat)

    def cap(self, ring, z, mat):
        pts = [Vector((x, y, 0)) for x, y in ring]
        for t in tessellate_polygon([pts]):
            (ax, ay), (bx, by), (cx, cy) = (ring[k] for k in t)
            if (bx - ax) * (cy - ay) - (cx - ax) * (by - ay) < 0:
                t = t[::-1]
            self.face([(ring[k][0], ring[k][1], z) for k in t], mat)

    def prism(self, ring, z0, z1, mat, top=None):
        for i in range(len(ring)):
            (ax, ay), (bx, by) = ring[i], ring[(i + 1) % len(ring)]
            self.quad((ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1), mat)
        if top is not False:
            self.cap(ring, z1, top or mat)

    def frustum(self, r0, r1, z0, z1, mat, cap=None):
        """Between two rings with the same number of corners."""
        n = len(r0)
        for i in range(n):
            j = (i + 1) % n
            self.quad((*r0[i], z0), (*r0[j], z0), (*r1[j], z1), (*r1[i], z1), mat)
        if cap:
            self.cap(r1, z1, cap)

    def cone(self, c, r, z0, z1, mat, n=8, ph=None):
        ph = PI / n if ph is None else ph
        ring = [(c[0] + r * math.cos(ph + 2 * PI * i / n), c[1] + r * math.sin(ph + 2 * PI * i / n)) for i in range(n)]
        for i in range(n):
            self.face([(*ring[i], z0), (*ring[(i + 1) % n], z0), (c[0], c[1], z1)], mat)

    def done(self):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        for k in self.used:
            me.materials.append(MATS[k])
        me.polygons.foreach_set("material_index", self.m)
        me.update()
        o = pf.link_obj(bpy.data.objects.new(self.name, me))
        o["pf_fx"] = 1                   # the engine's height and footing checks are about the hotel, not the town round it
        pf.log("%s: %d triangles" % (self.name, sum(len(f) - 2 for f in self.f)))
        return o


def ngon(c, r, n=8, ph=None):
    ph = PI / n if ph is None else ph
    return [(c[0] + r * math.cos(ph + 2 * PI * i / n), c[1] + r * math.sin(ph + 2 * PI * i / n)) for i in range(n)]


def rect(c, a, b, th):
    """A rectangle of half sizes a (along th) and b, counter-clockwise."""
    co, si = math.cos(th), math.sin(th)
    return [(c[0] + u * co - v * si, c[1] + u * si + v * co) for u, v in ((-a, -b), (a, -b), (a, b), (-a, b))]


def onface(c, t, n, u, z, d):
    """A point on a wall through c with along-direction t and outward normal n."""
    return (c[0] + t[0] * u + n[0] * d, c[1] + t[1] * u + n[1] * d, z)


def plate(b, c, t, n, u, z, w, h, d, mat):
    b.quad(onface(c, t, n, u - w / 2, z, d), onface(c, t, n, u + w / 2, z, d), onface(c, t, n, u + w / 2, z + h, d), onface(c, t, n, u - w / 2, z + h, d), mat)


def window(b, c, t, n, u, z, w, h, lit, frame=True, bars=False):
    if frame:
        plate(b, c, t, n, u, z - 0.12, w + 0.24, h + 0.26, 0.04, "tw_trim")
    plate(b, c, t, n, u, z, w, h, 0.07, "tw_lit" if lit else "tw_pane")
    if bars:
        plate(b, c, t, n, u, z, 0.07, h, 0.09, "tw_trim")
        plate(b, c, t, n, u, z + h * 0.55, w, 0.07, 0.09, "tw_trim")


# ------------------------------------------------------------------ the surveyed buildings
def inside(p, x, y):
    return city.inside(p, x, y)


class Index:
    """All parts in a grid, to know what hides a wall."""

    def __init__(self, data):
        self.g = {}
        for i, bl in enumerate(data):
            for k, p in enumerate(bl["parts"]):
                ring = p["rings"][0]
                xs, ys = [q[0] for q in ring], [q[1] for q in ring]
                for gx in range(int(min(xs) // 20), int(max(xs) // 20) + 1):
                    for gy in range(int(min(ys) // 20), int(max(ys) // 20) + 1):
                        self.g.setdefault((gx, gy), []).append((i, k, p))

    def cover(self, x, y, me):
        """The height of whatever stands at (x, y), other than part me."""
        best = -1e9
        for i, k, p in self.g.get((int(x // 20), int(y // 20)), ()):
            if (i, k) != me and inside(p["rings"][0], x, y) and not any(inside(h, x, y) for h in p["rings"][1:]):
                best = max(best, height(p, x, y))
        return best


def height(p, x, y):
    return min(c + a * x + b * y for c, a, b in p["planes"])


def lower_town(c):
    return 75 < c[0] < 330 and -120 < c[1] < 300


def style(bl):
    """Wall, roof and shopfront for one building, the same every run."""
    r = random.Random(bl["i"] * 7919 + 13)
    c = bl["c"]
    steep = any(p["form"] not in ("flat", "shed") for p in bl["parts"])
    low = lower_town(c)
    walls = (("tw_grey", 34), ("tw_stone", 20), ("tw_white", 14), ("tw_cream", 14), ("tw_brick", 10), ("tw_dstone", 8)) if low else \
        (("tw_grey", 28), ("tw_stone", 18), ("tw_brick", 22), ("tw_cream", 12), ("tw_white", 8), ("tw_dbrick", 8), ("tw_ochre", 4))
    pick = lambda table: r.choices([t[0] for t in table], [t[1] for t in table])[0]
    wall = pick(walls)
    if steep:
        roof = pick((("tw_tin", 34), ("tw_red", 22 if low else 14), ("tw_slate", 26), ("tw_copper", 14), ("tw_blue", 4), ("tw_brown", 5)))
    else:
        roof = pick((("tw_gravel", 55), ("tw_slate", 22), ("tw_tin", 18), ("tw_copper", 5)))
    name = bl["name"] or ""
    if bl["i"] in (61, 62, 63, 80) or "Ursulines" in name or "Augustines" in name or "Hôtel-Dieu" in name:
        wall, roof = "tw_stone", "tw_tin"                  # the Seminaire and the convents: pale stone under tin
    if bl["i"] in (551, 609, 617, 571):                    # the Ursuline cloister
        wall, roof = "tw_grey", "tw_tin"
    if name.startswith("Bâtiment") or "Royal 22e" in name or "Mess des" in name:
        wall, roof = "tw_grey", "tw_copper"
    if bl["i"] in (186, 233):
        wall = "tw_stone" if bl["i"] == 233 else "tw_grey"
        roof = "tw_copper" if bl["i"] == 233 else "tw_gravel"
    if name == "Hotel Clarendon":
        wall, roof = "tw_brick", "tw_slate"
    rc = bl.get("roofcol")
    if rc and len(rc) == 7:
        try:
            R, G, B = (int(rc[i:i + 2], 16) for i in (1, 3, 5))
            roof = "tw_red" if R > G * 1.25 else "tw_copper" if G > R * 1.08 else "tw_blue" if B > R * 1.2 else "tw_tin" if R > 130 else "tw_slate"
        except ValueError:
            pass
    shop = None
    if low and r.random() < 0.75 or (name == "" and r.random() < 0.1 and 150 < c[1] < 560 and -420 < c[0] < -40):
        shop = pick((("tw_s_red", 24), ("tw_s_green", 22), ("tw_s_blue", 18), ("tw_s_yellow", 14), ("tw_s_plum", 8), ("tw_s_black", 14)))
    return wall, roof, shop, r


def build_part(b, bl, bi, ki, p, st, index):
    wall, roof, shop, r = st
    me = (bi, ki)
    d0 = math.hypot(*bl["c"])
    near = d0 < 330 or (lower_town(bl["c"]) and d0 < 420)      # real windows with frames; farther off the page paints them
    z0 = bl["z0"]
    flat = p["form"] == "flat"
    para = 0.6 if flat else 0.0
    # roof
    for ring, k in p["faces"]:
        c, a, bb = p["planes"][k]
        pts = [(x, y, c + a * x + bb * y) for x, y in ring]
        if len(pts) > 2:
            area = sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))
            b.face(pts if area > 0 else pts[::-1], roof)
    verts = [v for ring, k in p["faces"] for v in ring]
    ground_at = lambda x, y: pf.gz(x, y)
    nwin = 0
    for ring in p["rings"]:
        for i in range(len(ring)):
            a, c_ = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(a, c_)
            if L < 0.15:
                continue
            t = ((c_[0] - a[0]) / L, (c_[1] - a[1]) / L)
            n = (t[1], -t[0])
            us = {0.0, round(L, 2)}
            for x, y in verts:
                u = (x - a[0]) * t[0] + (y - a[1]) * t[1]
                if 0.1 < u < L - 0.1 and abs((x - a[0]) * t[1] - (y - a[1]) * t[0]) < 0.06:
                    us.add(round(u, 2))
            us = sorted(us)
            tops = [height(p, a[0] + t[0] * u, a[1] + t[1] * u) + para for u in us]
            cov = [index.cover(a[0] + t[0] * L * f + n[0] * 0.45, a[1] + t[1] * L * f + n[1] * 0.45, me) for f in (0.2, 0.5, 0.8)]
            if min(cov) >= max(tops) - 0.3:
                continue                                        # a party wall
            seen = min(cov)
            zb = max(z0, seen - 0.6) if seen > -1e8 else z0
            poly = [(a[0], a[1], zb), (c_[0], c_[1], zb)]
            poly += [(a[0] + t[0] * u, a[1] + t[1] * u, max(z, zb + 0.05)) for u, z in zip(us[::-1], tops[::-1])]
            modelled = near and not flat or near and max(tops) - zb > 3
            mx, my = a[0] + t[0] * L / 2 + n[0] * 1.5, a[1] + t[1] * L / 2 + n[1] * 1.5
            fronted = modelled and lower_town(bl["c"]) and street.front(mx, my)
            face = street.wall_mat(wall, bl["i"]) if fronted else wall if modelled else wall + "_far"
            b.face(poly, face)
            if flat:                                            # the parapet's inner side
                e = tops[0]
                q0, q1 = (a[0] - n[0] * 0.25, a[1] - n[1] * 0.25), (c_[0] - n[0] * 0.25, c_[1] - n[1] * 0.25)
                b.quad((*q1, e - para), (*q0, e - para), (*q0, e), (*q1, e), wall)
                b.quad((a[0], a[1], e), (c_[0], c_[1], e), (*q1, e), (*q0, e), "tw_band")
            eave = min(tops) - para
            if seen > eave - 0.4 or L < 1.6:
                continue
            open_ = max(cov) < eave - 2.0 or seen < -1e8
            gz = max(ground_at(a[0] + n[0] * 1.0 + t[0] * L / 2, a[1] + n[1] * 1.0 + t[1] * L / 2), z0 + 0.6)
            gz = max(gz, seen + 0.2)
            if not near:
                continue
            if not flat and len(us) == 2 and d0 < 170 and open_:    # the cornice under the eaves
                plate(b, a, t, n, L / 2, eave - 0.22, L, 0.22, 0.09, "tw_trim" if wall not in ("tw_white", "tw_cream") else "tw_band")
            if fronted and open_:
                street.wall(b, a, t, n, L, gz, eave, shop, r, bl["i"])
                if len(us) > 2 and max(tops) - eave > 2.6 and L > 3 and height(p, a[0] + t[0] * L / 2, a[1] + t[1] * L / 2) > eave + 2.2:
                    street.casement(b, a, t, n, L / 2, eave + 0.35, 0.75, 1.0, "tw_trim", r.random() < 0.3)
                continue
            front = shop
            z = gz + 1.0
            if front and L > 3 and eave - gz > 5.0 and open_:
                plate(b, a, t, n, L / 2, gz, L - 0.2, 3.1, 0.03, shop)
                k = max(1, int((L - 0.6) / 2.4))
                for j in range(k):
                    u = (j + 0.5) * L / k
                    window(b, a, t, n, u, gz + 0.45, min(1.7, L / k - 0.5), 2.0, r.random() < 0.75, frame=False, bars=False)
                plate(b, a, t, n, L / 2, gz + 3.1, L - 0.1, 0.18, 0.14, "tw_trim")
                z = gz + 4.0
            floor = 3.1 if wall != "tw_stone" else 3.4
            wh = 1.55
            k = max(1, int((L - 0.5) / 2.45))
            ww = min(1.05, L / k - 0.55)
            if ww < 0.5:
                continue
            while z + wh < eave - 0.3 and nwin < 400:
                for j in range(k):
                    u = (j + 0.5) * L / k
                    if not open_:
                        x, y = a[0] + t[0] * u + n[0] * 0.45, a[1] + t[1] * u + n[1] * 0.45
                        if index.cover(x, y, me) > z:
                            continue
                    window(b, a, t, n, u, z, ww, wh, r.random() < 0.3, frame=True, bars=d0 < 105)
                    nwin += 1
                z += floor
            # the small window up in a gable
            if len(us) > 2 and max(tops) - eave > 2.6 and L > 3:
                u = L / 2
                if height(p, a[0] + t[0] * u, a[1] + t[1] * u) > eave + 2.2:
                    window(b, a, t, n, u, eave + 0.3, 0.75, 1.0, r.random() < 0.3)
    if not flat and p["form"] != "shed":
        roof_trim(b, bl, p, st, index, me, near, d0)
    elif flat and d0 < 500:
        ring = p["rings"][0]
        cx, cy, th, A, B = p["fr"]
        if A * B > 14 and r.random() < 0.8:
            for _ in range(1 + int(min(A * B / 60, 3))):
                u, v = r.uniform(-.6, .6) * A, r.uniform(-.6, .6) * B
                x, y = cx + u * math.cos(th) - v * math.sin(th), cy + u * math.sin(th) + v * math.cos(th)
                if inside(ring, x, y):
                    z = height(p, x, y)
                    b.prism(rect((x, y), r.uniform(.5, 1.4), r.uniform(.4, 1.0), th), z - 0.1, z + r.uniform(.7, 1.6), r.choice(("tw_gravel", "tw_tin", "tw_dstone")))


def roof_trim(b, bl, p, st, index, me, near, d0):
    """Dormers, chimneys and the raised fire walls of Quebec's gables."""
    wall, roof, shop, r = st
    cx, cy, th, A, B = p["fr"]
    co, si = math.cos(th), math.sin(th)
    W = lambda u, v, z: (cx + u * co - v * si, cy + u * si + v * co, z)
    H = lambda u, v: height(p, cx + u * co - v * si, cy + u * si + v * co)
    ring = p["rings"][0]
    ins = lambda u, v: inside(ring, *W(u, v, 0)[:2])
    eave = p["eave"]
    ridge = p["ridge"]
    rise = ridge - eave
    if rise < 1.2:
        return
    mans = p["form"].startswith("mansard")
    d = 0.75 if mans else max(0.8, 0.18 * B)
    if d0 < 450 and A > 2.2 and B > 2.4:
        k = int((2 * A - 1.6) / (2.7 if near else 4.0))
        for sg in (1, -1):
            slope = (H(0, sg * (B - d - 0.3)) - H(0, sg * (B - d))) / 0.3
            if slope < 0.45:
                continue
            for j in range(k):
                u = -A + 0.8 + (j + 0.5) * (2 * A - 1.6) / k
                if not ins(u, sg * (B - d)) or index.cover(*W(u, sg * (B - d * 0.5), 0)[:2], me) > eave:
                    continue
                zf = H(u, sg * (B - d))
                hz, hw = 1.25, 0.55
                back = min(B - 0.15, max(0.0, B - d - hz / slope - 0.15))
                vf, vb = sg * (B - d + 0.1), sg * back
                if ridge - zf < 1.3:
                    continue
                zt = zf + hz
                P = lambda uu, v, z: W(u + uu, v, z)
                pts = lambda lst: lst if sg > 0 else lst[::-1]
                b.face(pts([P(hw, vf, zf - 0.05), P(-hw, vf, zf - 0.05), P(-hw, vf, zt), P(0, vf, zt + 0.55), P(hw, vf, zt)]), "tw_trim" if wall not in ("tw_brick", "tw_dbrick") else wall)
                b.face(pts([P(.34, vf + sg * .03, zf + .15), P(-.34, vf + sg * .03, zf + .15), P(-.34, vf + sg * .03, zt - .05), P(.34, vf + sg * .03, zt - .05)]),
                       "tw_lit" if r.random() < 0.22 else "tw_pane")
                for s in (hw, -hw):
                    b.face([P(s, vf, zf - 0.05), P(s, vf, zt), P(s, vb, H(u, vb) + 0.05)], roof)
                for s in (hw + .12, -hw - .12):
                    q = [P(s, vf + sg * .12, zt - .02), P(0, vf + sg * .12, zt + .66), P(0, sg * max(0, back - .3), zt + .66), P(s, vb, zt - .02)]
                    b.face(q if (s > 0) == (sg > 0) else q[::-1], roof)
    gabled = p["form"] in ("gable", "mansard")
    if not (near or d0 < 520):
        return
    stone = wall in ("tw_grey", "tw_stone", "tw_brick", "tw_dbrick", "tw_dstone")
    ends = (-1, 1)
    if gabled and stone and (bl["i"] % 3 or lower_town(bl["c"])) and A > 3:            # fire walls: the gable stands proud of the roof
        vs = [-B, -B * 0.5, 0.0, B * 0.5, B] if not mans else [-B, -B + 1.7, 0.0, B - 1.7, B]
        for sg in ends:
            u0, u1 = sg * A, sg * (A - 0.4)
            if not (ins(sg * (A - 0.25), 0) and ins(sg * (A - 0.25), B * 0.7) and ins(sg * (A - 0.25), -B * 0.7)):
                continue
            zs = [H(sg * (A - 0.02), v * 0.999) for v in vs]
            for j in range(len(vs) - 1):
                v0, v1, a0, a1 = vs[j], vs[j + 1], zs[j] + 0.45, zs[j + 1] + 0.45
                out = [W(u0, v0, zs[j] - 0.1), W(u0, v1, zs[j + 1] - 0.1), W(u0, v1, a1), W(u0, v0, a0)]
                inn = [W(u1, v1, zs[j + 1] - 0.1), W(u1, v0, zs[j] - 0.1), W(u1, v0, a0), W(u1, v1, a1)]
                top = [W(u0, v0, a0), W(u0, v1, a1), W(u1, v1, a1), W(u1, v0, a0)]
                for q, m in ((out, wall), (inn, wall), (top, "tw_band")):
                    b.face(q if sg > 0 else q[::-1], m)
    if A > 2.5 and (gabled or r.random() < 0.6):               # chimneys at the ends
        for sg in ends:
            if r.random() < 0.2 or not ins(sg * (A - 0.7), 0):
                continue
            z = H(sg * (A - 0.7), 0)
            c = W(sg * (A - 0.7), 0, 0)[:2]
            if math.dist(c, (-209.5, 256.8)) < 9:
                continue                                          # City Hall's clock tower stands clear
            m = "tw_chim" if wall != "tw_white" else "tw_white"
            b.prism(rect(c, 0.33, 0.75, th), z - 0.8, z + 1.25, m)
            b.prism(rect(c, 0.40, 0.82, th), z + 1.21, z + 1.42, "tw_band")


# ------------------------------------------------------------------ clocks and flags
CLOCKS = []       # (where, centre, radius): for the report and the preview


def clock(b, c, n, r, name, ring="tw_iron"):
    """A dial facing n at c: rim, white face, twelve marks as modelled, and two hands the engine turns (pf.clock)."""
    n = Vector((n[0], n[1], 0)).normalized()
    t = Vector((-n.y, n.x, 0))
    c = Vector(c)
    up = Vector((0, 0, 1))
    P = lambda a, rr, d: tuple(c + t * (math.sin(a) * rr) + up * (math.cos(a) * rr) + n * d)
    N = 24
    for i in range(N):
        a0, a1 = 2 * PI * i / N, 2 * PI * (i + 1) / N
        b.face([P(a0, r * 1.14, 0.06), P(a0, r, 0.09), P(a1, r, 0.09), P(a1, r * 1.14, 0.06)][::-1], ring)
        b.face([tuple(c + n * 0.08), P(a1, r, 0.08), P(a0, r, 0.08)][::-1], "tw_dial")
    for h in range(12):
        a = 2 * PI * h / 12
        w = 0.035 if h % 3 else 0.06
        b.face([P(a - w, r * 0.74, 0.095), P(a + w, r * 0.74, 0.095), P(a + w * 0.6, r * 0.95, 0.095), P(a - w * 0.6, r * 0.95, 0.095)], "tw_hand")
    hands = []
    for kind, ln, wd, d in (("hour", 0.55, 0.075, 0.12), ("minute", 0.84, 0.048, 0.15)):
        m = M("tw_%s_%s_%d" % (kind, name, len(CLOCKS)))
        m.face([tuple(c + t * x * r + up * z * r + n * d) for x, z in ((-wd, -0.16), (wd, -0.16), (wd * 0.45, ln), (-wd * 0.45, ln))], "tw_hand")
        hands.append(m.done())
    CLOCKS.append((name, tuple(c), r))
    if hasattr(pf, "clock"):
        pf.clock(hands[0], hands[1], tuple(c), tuple(n))


def flag_colours(kind):
    """Canada's and Quebec's flags as plain blocks of colour, hoist to fly."""
    return [(0.6, 0.02, 0.04), (0.82, 0.82, 0.82), (0.6, 0.02, 0.04)] if kind == "ca" else [(0.0, 0.07, 0.35), (0.82, 0.82, 0.82), (0.0, 0.07, 0.35)]


def flagpole(b, x, y, z0, z1, kind, length=2.6):
    b.prism(ngon((x, y), 0.07, 6), z0, z1, "tw_trim")
    b.prism(ngon((x, y), 0.14, 6), z1, z1 + 0.2, "tw_trim")
    h = length * (0.5 if kind == "ca" else 0.66)
    if hasattr(pf, "flag"):
        img = "assets/flags/%s.png" % ("canada" if kind == "ca" else "quebec")      # drawn by the hotel's tools/flags.py
        if not os.path.exists(os.path.join(pf.PROJECT, img)):
            img = flag_colours(kind)                                                # plain bands until then
        pf.flag((x, y, z1 - h - 0.05), (x, y, z1 - 0.05), length, img)
    else:                                                     # until the engine has moving flags: a waved cloth
        m = "tw_flag_%s" % kind
        material(m, (190, 30, 40) if kind == "ca" else (24, 66, 148), 0.8)
        for i in range(6):
            s0, s1 = i / 6, (i + 1) / 6
            w = lambda s: (x + s * length, y + 0.16 * math.sin(s * 7.0), z1 - h - 0.25 * s)
            q = [w(s0), w(s1), (w(s1)[0], w(s1)[1], w(s1)[2] + h), (w(s0)[0], w(s0)[1], w(s0)[2] + h)]
            mm = "tw_white" if (kind == "ca" and 1 <= i <= 4) or (kind == "qc" and i == 2) else m
            b.face(q, mm)
            b.face(q[::-1], mm)


# ------------------------------------------------------------------ the named buildings
def facade_windows(b, ring, z0, z1, floor, pitch, ww, wh, skip_short=2.0, lit=0.3, seed=1, frame=True, arched=False):
    r = random.Random(seed)
    for i in range(len(ring)):
        a, c = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(a, c)
        if L < skip_short:
            continue
        t = ((c[0] - a[0]) / L, (c[1] - a[1]) / L)
        n = (t[1], -t[0])
        k = max(1, int((L - 0.4) / pitch))
        z = z0
        while z + wh <= z1:
            for j in range(k):
                u = (j + 0.5) * L / k
                window(b, a, t, n, u, z, min(ww, L / k - 0.4), wh, r.random() < lit, frame=frame)
                if arched:
                    b.face([onface(a, t, n, u + math.cos(PI * s / 6) * ww / 2, z + wh + math.sin(PI * s / 6) * ww / 2, 0.07) for s in range(7)], "tw_pane")
            z += floor


def price(b, q):
    """Edifice Price (1929-30, art deco): stepped stone shaft, steep green copper roof. Set-backs from the lidar."""
    cx, cy, th, A, B = q["fr"]
    co, si = math.cos(th), math.sin(th)
    lv = q["levels"]

    def ring(k):
        _, u0, u1, v0, v1, _ = lv[k]
        u, v = (u0 + u1) / 2, (v0 + v1) / 2
        return rect((cx + u * co - v * si, cy + u * si + v * co), (u1 - u0) / 2, (v1 - v0) / 2, th)
    base = q["ground"] - 0.6
    zs = [base, 34.0, 49.0, 56.0, 62.5]
    rings = [q["p"], ring(1), ring(2), ring(3)]
    for k, p in enumerate(rings):
        b.prism(p, zs[k], zs[k + 1], "tw_price", top="tw_gravel")
        b.prism(p, zs[k + 1], zs[k + 1] + 0.7, "tw_trim", top=False)
        facade_windows(b, p, (q["ground"] + 5.0) if k == 0 else zs[k] + 0.9, zs[k + 1] - 0.5, 3.55, 2.5, 1.15, 2.1, seed=k)
    facade_windows(b, q["p"], q["ground"] + 0.8, q["ground"] + 4.2, 5, 3.4, 2.0, 2.8, arched=True, lit=0.8)
    top = ring(3)
    mid = [(cx + (x - cx) * 0.62, cy + (y - cy) * 0.55) for x, y in top]
    b.frustum(top, mid, 62.5, 73.0, "tw_copper", cap="tw_copper")
    facade_windows(b, [(cx + (x - cx) * 0.93, cy + (y - cy) * 0.93) for x, y in top], 63.5, 65.6, 4, 2.4, 0.9, 1.3, seed=9)
    cap = ring(5)
    c = (sum(x for x, y in cap) / 4, sum(y for x, y in cap) / 4)
    b.prism(rect(c, 1.8, 1.4, th), 73.0, 76.5, "tw_brown", top=False)
    b.cone(c, 2.3, 76.5, 79.3, "tw_copper", 4, th + PI / 4)
    b.prism(ngon(c, 0.12, 6), 79.0, 83.0, "tw_iron")


def post_office(b, q):
    """The dome of the old post office (Edifice Louis-S.-St-Laurent): drum with the clock, green copper dome, flag."""
    p = q["p"]
    c = (sum(x for x, y in p) / len(p), sum(y for x, y in p) / len(p))
    b.prism(rect(c, 5.2, 5.2, 0.0), 8.0, 18.6, "tw_stone")
    b.prism(rect(c, 5.6, 5.6, 0.0), 18.6, 19.4, "tw_trim")
    b.prism(ngon(c, 4.6, 8), 19.4, 25.0, "tw_stone")
    b.prism(ngon(c, 5.0, 8), 25.0, 25.7, "tw_trim")
    prof = [(4.5, 25.7), (4.3, 27.4), (3.5, 29.2), (2.2, 30.5), (1.0, 31.0)]
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        b.frustum(ngon(c, r0, 16), ngon(c, r1, 16), z0, z1, "tw_copper")
    b.prism(ngon(c, 1.0, 8), 31.0, 33.0, "tw_stone", top=False)
    b.cone(c, 1.3, 33.0, 34.4, "tw_copper")
    clock(b, (c[0], c[1] + 5.24, 16.2), (0, 1), 1.35, "post")
    for a in (PI / 4, 3 * PI / 4, 5 * PI / 4, 7 * PI / 4):
        b.cone((c[0] + 5.8 * math.cos(a), c[1] + 5.8 * math.sin(a)), 0.7, 18.6, 21.4, "tw_trim", 6)
    flagpole(b, c[0], c[1], 34.0, 40.0, "ca", 3.6)


def city_hall(b):
    """City Hall's clock tower (square stone shaft, corbelled head, steep dark pyramid) and its corner pavilions.
    Place and top (25 m over the terrace) from the lidar."""
    ground = pf.gz(-209, 257) - 0.6
    c, th = (-209.5, 256.8), math.radians(-4.0)
    b.prism(rect(c, 3.0, 3.0, th), ground, 17.2, "tw_grey", top=False)
    facade_windows(b, rect(c, 3.0, 3.0, th), 0.0, 9.5, 4.2, 2.8, 1.0, 2.0, seed=4)
    facade_windows(b, rect(c, 3.0, 3.0, th), 11.0, 12.6, 9, 2.2, 0.7, 1.1, seed=5)
    b.prism(rect(c, 3.5, 3.5, th), 17.2, 18.6, "tw_iron")
    b.frustum(rect(c, 3.3, 3.3, th), rect(c, 0.2, 0.2, th), 18.6, 25.6, "tw_slate", cap="tw_slate")
    b.prism(ngon(c, 0.1, 6), 25.6, 27.4, "tw_iron")
    for k in (1, 2, 0):                                       # north, west and east; the south face meets the main roof
        a = th + k * PI / 2
        n = (math.cos(a), math.sin(a))
        clock(b, (c[0] + n[0] * 3.02, c[1] + n[1] * 3.02, 15.2), n, 1.1, "cityhall%d" % k)
    for x, y in ((-233.0, 228.0), (-207.0, 226.0), (-222.0, 262.0)):
        z = 14.0
        b.frustum(rect((x, y), 4.0, 4.0, th), rect((x, y), 0.8, 0.8, th), z, z + 8.5, "tw_copper", cap="tw_iron")
        b.prism(rect((x, y), 3.8, 3.8, th), ground, z, "tw_stone", top=False)
        facade_windows(b, rect((x, y), 3.8, 3.8, th), 1.0, z - 0.5, 4.2, 2.6, 1.1, 2.3, seed=int(x))
    for x, kind in ((-226.0, "qc"), (-220.0, "ca"), (-214.0, "qc")):
        flagpole(b, x, 214.0, pf.gz(x, 214.0), pf.gz(x, 214.0) + 11.0, kind, 2.4)


def basilica(b, sp):
    """Notre-Dame de Quebec: long stone nave under tin, west front with its two unlike towers."""
    p = sp["bas_nave"]["p"]
    g = sp["bas_nave"]["ground"] - 0.6
    # nave frame: west to east
    th = math.radians(-7.0)
    co, si = math.cos(th), math.sin(th)
    c = (-62.0, 217.5)
    W = lambda u, v, z: (c[0] + u * co - v * si, c[1] + u * si + v * co, z)
    nave = rect(c, 31.0, 7.6, th)
    b.prism(nave, g, 14.5, "tw_stone", top=False)
    for sg in (1, -1):
        q = [W(-31, sg * 8.0, 14.3), W(31, sg * 8.0, 14.3), W(31, 0, 23.0), W(-31, 0, 23.0)]
        b.face(q if sg < 0 else q[::-1], "tw_tin")
    for u, sg in ((31, 1), (-31, -1)):
        q = [W(u, -7.6, 14.3), W(u, 7.6, 14.3), W(u, 0, 22.9)]
        b.face(q if sg > 0 else q[::-1], "tw_stone")
    for sg in (1, -1):                                          # aisles
        a = [(W(u, sg * v, 0)[0], W(u, sg * v, 0)[1]) for u, v in ((-28, 7.6), (24, 7.6), (24, 13.0), (-28, 13.0))]
        if sg < 0:
            a = a[::-1]
        b.prism(a, g, 7.5, "tw_stone", top="tw_tin")
        facade_windows(b, a, 0.5, 6.0, 9, 5.2, 1.5, 3.2, arched=True, seed=2)
    facade_windows(b, nave, 9.2, 12.5, 9, 5.2, 1.4, 2.4, arched=True, seed=3)
    front = rect(W(-33.0, 0, 0)[:2], 2.0, 12.0, th)
    b.prism(front, g, 15.0, "tw_stone")
    facade_windows(b, front, -5.0, 11.0, 6.5, 6.0, 2.0, 3.4, arched=True, seed=6, lit=0.5)
    ped = [W(-35.05, -8, 15.0), W(-35.05, 0, 21.0), W(-35.05, 8, 15.0)]
    b.face(ped, "tw_stone")
    for v, tall in ((-9.0, True), (9.6, False)):               # south tower with the spire, north tower with the cupola
        t = W(-32.0, v, 0)[:2]
        b.prism(rect(t, 4.0, 4.0, th), g, 18.0, "tw_stone")
        b.prism(rect(t, 4.4, 4.4, th), 18.0, 18.7, "tw_trim")
        facade_windows(b, rect(t, 4.0, 4.0, th), 11.0, 16.5, 8, 4.0, 1.4, 2.8, arched=True, seed=7)
        if tall:
            b.prism(ngon(t, 3.3, 8), 18.7, 25.0, "tw_trim", top="tw_tin")
            facade_windows(b, ngon(t, 3.3, 8), 19.8, 23.0, 9, 2.4, 1.0, 2.2, arched=True, skip_short=1.5, seed=8)
            b.frustum(ngon(t, 3.5, 8), ngon(t, 1.9, 8), 25.0, 27.5, "tw_tin")
            b.prism(ngon(t, 1.8, 8), 27.5, 30.5, "tw_trim")
            b.cone(t, 2.1, 30.5, 37.5, "tw_tin")
        else:
            b.prism(ngon(t, 3.0, 8), 18.7, 21.2, "tw_trim", top="tw_tin")
            b.frustum(ngon(t, 3.0, 8), ngon(t, 1.6, 8), 21.2, 23.0, "tw_tin", cap="tw_tin")
        b.prism(ngon(t, 0.08, 5), 23.0 if not tall else 37.3, 24.6 if not tall else 39.4, "tw_iron")
    b.prism(rect((-44.0, 228.0), 4.0, 7.0, th), sp["bas_n"]["ground"] - 8, 4.0, "tw_stone", top="tw_tin")


def trinity(b, q):
    """Holy Trinity Cathedral (1804): pedimented stone box under green copper, clock tower and copper spire at the west."""
    p = q["p"]
    pts = sorted(p, key=lambda v: v[0])
    cx, cy = sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)
    e = max(((p[i], p[(i + 1) % len(p)]) for i in range(len(p))), key=lambda s: math.dist(*s))
    th = math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0])
    if math.cos(th) < 0:
        th += PI
    co, si = math.cos(th), math.sin(th)
    us = [(x - cx) * co + (y - cy) * si for x, y in p]
    vs = [-(x - cx) * si + (y - cy) * co for x, y in p]
    A, B = (max(us) - min(us)) / 2, (max(vs) - min(vs)) / 2
    W = lambda u, v, z: (cx + u * co - v * si, cy + u * si + v * co, z)
    g = q["ground"] - 0.6
    ring = rect((cx, cy), A, B, th)
    eave, ridge = 8.5, 14.5
    b.prism(ring, g, eave, "tw_stone", top=False)
    facade_windows(b, ring, -1.6, 7.0, 6.0, 4.6, 1.5, 2.9, arched=True, seed=11)
    for sg in (1, -1):
        r_ = [W(-A - .3, sg * (B + .5), eave - .15), W(A + .3, sg * (B + .5), eave - .15), W(A + .3, 0, ridge), W(-A - .3, 0, ridge)]
        b.face(r_ if sg < 0 else r_[::-1], "tw_copper")
    for u, sg in ((A, 1), (-A, -1)):
        r_ = [W(u, -B, eave), W(u, B, eave), W(u, 0, ridge - .1)]
        b.face(r_ if sg > 0 else r_[::-1], "tw_stone")
    t = W(-A + 3.6, 0, 0)[:2]
    b.prism(rect(t, 3.3, 3.3, th), eave, 17.0, "tw_stone")
    facade_windows(b, rect(t, 3.3, 3.3, th), 13.4, 15.8, 9, 5, 1.2, 1.7, arched=True, seed=12)
    b.prism(rect(t, 3.6, 3.6, th), 17.0, 17.7, "tw_copper")
    b.prism(ngon(t, 2.9, 8, th + PI / 8), 17.7, 22.6, "tw_copper")
    b.prism(ngon(t, 3.2, 8, th + PI / 8), 22.6, 23.2, "tw_copper")
    b.prism(ngon(t, 2.0, 8, th + PI / 8), 23.2, 27.0, "tw_copper")
    facade_windows(b, ngon(t, 2.0, 8, th + PI / 8), 23.8, 25.8, 9, 1.4, 0.6, 1.4, skip_short=1.0, seed=13, frame=False)
    b.frustum(ngon(t, 2.4, 8, th + PI / 8), ngon(t, 1.3, 8, th + PI / 8), 27.0, 28.4, "tw_copper", cap="tw_copper")
    b.cone(t, 1.35, 28.4, 39.0, "tw_copper")
    b.prism(ngon(t, 0.07, 5), 38.8, 41.0, "tw_iron")
    for k in range(4):
        a = th + k * PI / 2
        n = (math.cos(a), math.sin(a))
        rr = 2.9 * math.cos(PI / 8)
        clock(b, (t[0] + n[0] * rr, t[1] + n[1] * rr, 20.3), n, 1.15, "trinity%d" % k)


def victoires(b, q):
    """Notre-Dame-des-Victoires (1688-1723) on Place Royale: fieldstone, cut-stone door case and window surrounds, two round
    windows in the gable over the door, tin roof and a two-stage clocher. Layout and proportions from photo ph/ndv_6."""
    street.mats()
    p = q["p"]
    cx, cy = sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)
    e = max(((p[i], p[(i + 1) % len(p)]) for i in range(len(p))), key=lambda s: math.dist(*s))
    th = math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0])
    if math.sin(th) < 0:
        th += PI                                              # u runs north, towards the square
    co, si = math.cos(th), math.sin(th)
    us = [(x - cx) * co + (y - cy) * si for x, y in p]
    A = (max(us) - min(us)) / 2
    B = 7.0
    W = lambda u, v, z: (cx + u * co - v * si, cy + u * si + v * co, z)
    g = pf.gz(cx, cy) - 0.2
    eave, ridge = g + 9.4, g + 16.2
    ring = rect((cx, cy), A, B, th)
    b.prism(ring, g - 0.4, eave, "tw_field_lit", top=False)
    for sg in (1, -1):
        r_ = [W(-A, sg * (B + .3), eave - .1), W(A - .35, sg * (B + .3), eave - .1), W(A - .35, 0, ridge), W(-A, 0, ridge)]
        b.face(r_ if sg < 0 else r_[::-1], "tw_tin")
    for u, sg in ((A, 1), (-A, -1)):
        r_ = [W(u, -B, eave), W(u, B, eave), W(u, 0, ridge + .25)]
        b.face(r_ if sg > 0 else r_[::-1], "tw_field_lit")
    t, n = (-si, co), (co, si)                                # along and out of the front
    F = W(A, 0, 0)[:2]

    def stone(u, z, w, h, d=0.06):
        plate(b, F, t, n, u, z, w, h, d, "tw_cut")

    def disc(u, z, r, d, mat, m=16):
        b.face([onface(F, t, n, u + r * math.cos(2 * PI * k / m), z + r * math.sin(2 * PI * k / m), d) for k in range(m)], mat)

    def bar(c, t_, n_, u0, z0, u1, z1, w, d, mat):
        L = math.hypot(u1 - u0, z1 - z0)
        du, dz = -(z1 - z0) / L * w / 2, (u1 - u0) / L * w / 2
        b.quad(onface(c, t_, n_, u0 - du, z0 - dz, d), onface(c, t_, n_, u1 - du, z1 - dz, d), onface(c, t_, n_, u1 + du, z1 + dz, d), onface(c, t_, n_, u0 + du, z0 + dz, d), mat)

    def arched(c, t_, n_, u, z, w, h, mat_in, door_=False):
        """A round-headed opening: stone surround, frame, glass or timber, glazing bars."""
        def head(r, zz, d, mat):
            b.face([onface(c, t_, n_, u + r, zz, d)] + [onface(c, t_, n_, u + r * math.cos(PI * k / 8), zz + r * math.sin(PI * k / 8), d) for k in range(1, 8)]
                   + [onface(c, t_, n_, u - r, zz, d)], mat)
        top = z + h - w / 2
        plate(b, c, t_, n_, u, z - 0.18, w + 0.5, top - z + 0.18, 0.04, "tw_cut")
        head(w / 2 + 0.25, top, 0.04, "tw_cut")
        plate(b, c, t_, n_, u, z, w, top - z, 0.06, "tw_trim" if not door_ else "tw_door_w")
        head(w / 2, top, 0.06, "tw_trim")
        plate(b, c, t_, n_, u, z + 0.06, w - 0.16, top - z - 0.08, 0.07, mat_in)
        head(w / 2 - 0.09, top, 0.07, "tw_pane" if not door_ else "tw_lit")
        for k in range(1, 6 if door_ else 4):
            a_ = PI * k / (6 if door_ else 4)
            bar(c, t_, n_, u, top, u + (w / 2 - 0.08) * math.cos(a_), top + (w / 2 - 0.08) * math.sin(a_), 0.05, 0.08, "tw_trim")
        plate(b, c, t_, n_, u, z, 0.08, top - z, 0.085, "tw_trim" if not door_ else "tw_iron")
        plate(b, c, t_, n_, u, top - 0.04, w, 0.09, 0.085, "tw_trim")
        if not door_:
            for f in (0.33, 0.66):
                plate(b, c, t_, n_, u, z + (top - z) * f, w - 0.1, 0.045, 0.08, "tw_trim")
        else:
            for s in (-w / 4, w / 4):
                for zz, hh in ((0.25, 1.0), (1.5, top - z - 1.75)):
                    plate(b, c, t_, n_, u + s, z + zz, w / 2 - 0.3, hh, 0.08, "tw_door_w")

    arched(F, t, n, 0.0, g + 0.3, 2.3, 4.6, "tw_door_w", door_=True)
    for s in (-1.75, 1.75):                                   # the door case: pilasters, entablature, name board
        stone(s, g + 0.2, 0.5, 4.9, 0.16)
        stone(s, g + 0.2, 0.66, 0.5, 0.2)
        stone(s, g + 5.1, 0.66, 0.24, 0.2)
    stone(0.0, g + 5.34, 4.5, 0.62, 0.18)
    stone(0.0, g + 5.96, 4.8, 0.18, 0.3)
    for k in range(20):
        if k not in (3, 9):
            plate(b, F, t, n, -1.55 + k * 0.163, g + 5.52, 0.09, 0.22, 0.2, "tw_band")
    for k in range(3):
        stone(0.0, g + 0.3 - 0.16 * (k + 1), 4.2 + 0.7 * k, 0.16, 0.5 + 0.35 * k)
    for u in (-4.6, 4.6):
        arched(F, t, n, u, g + 2.2, 1.35, 3.1, "tw_pane")
    for z, rr in ((g + 8.3, 1.05), (g + 11.9, 0.8)):          # the two round windows, one over the other
        disc(0.0, z, rr + 0.22, 0.05, "tw_cut")
        disc(0.0, z, rr, 0.065, "tw_trim")
        disc(0.0, z, rr - 0.1, 0.08, "tw_pane")
        for k in range(4):
            a_ = PI * k / 4
            bar((F), t, n, -(rr - 0.08) * math.cos(a_), z - (rr - 0.08) * math.sin(a_), (rr - 0.08) * math.cos(a_), z + (rr - 0.08) * math.sin(a_), 0.05, 0.095, "tw_trim")
        m = 16
        for k in range(m):
            a0, a1 = 2 * PI * k / m, 2 * PI * (k + 1) / m
            bar(F, t, n, rr * 0.5 * math.cos(a0), z + rr * 0.5 * math.sin(a0), rr * 0.5 * math.cos(a1), z + rr * 0.5 * math.sin(a1), 0.05, 0.1, "tw_trim")
    for s in (-1, 1):                                         # corner quoins and the raking cornice of the gable
        for k in range(16):
            stone(s * (B - (0.3 if k % 2 else 0.45)), g + 0.3 + k * 0.56, 0.6 if k % 2 else 0.9, 0.46, 0.05)
        bar(F, t, n, s * (B + 0.25), eave - 0.1, 0.0, ridge + 0.3, 0.32, 0.22, "tw_trim")
    for sg in (1, -1):                                        # the arched windows down both sides
        side, out = W(0, sg * B, 0)[:2], (-si * sg, co * sg)
        for k in range(4):
            arched(side, (co, si), out, -A + 2 * A * (k + 0.5) / 4, g + 2.6, 1.5, 4.4, "tw_pane")
    # the bronze bust of Louis XIV on its pedestal in the square (size estimated from photo ph ndv_6)
    px, py = 178.0, 141.0
    z = pf.gz(px, py)
    b.prism(ngon((px, py), 0.85, 8), z - 0.2, z + 0.35, "tw_grey")
    b.prism(ngon((px, py), 0.45, 8), z + 0.35, z + 2.35, "tw_grey")
    material("tw_bronze", (44, 52, 42), 0.45, metal=0.8)
    b.prism(ngon((px, py), 0.34, 8), z + 2.35, z + 2.95, "tw_bronze")
    b.prism(ngon((px, py), 0.2, 8), z + 2.95, z + 3.35, "tw_bronze")
    s = W(A - 2.4, 0, 0)[:2]                                  # the clocher over the front
    sq = rect(s, 1.45, 1.45, th)
    b.prism(sq, ridge - 2.6, ridge + 1.5, "tw_tin", top=False)
    b.prism(rect(s, 1.65, 1.65, th), ridge + 1.5, ridge + 1.78, "tw_trim")
    b.prism(ngon(s, 1.25, 8), ridge + 1.78, ridge + 4.5, "tw_white", top=False)
    for k in range(4):                                        # the four bell openings
        a_ = th + k * PI / 2
        n_ = (math.cos(a_), math.sin(a_))
        t_ = (-n_[1], n_[0])
        F_ = (s[0] + n_[0] * 1.16, s[1] + n_[1] * 1.16)
        b.face([onface(F_, t_, n_, 0.34, ridge + 2.2, 0.02)] + [onface(F_, t_, n_, 0.34 * math.cos(PI * m / 6), ridge + 3.5 + 0.34 * math.sin(PI * m / 6), 0.02) for m in range(7)]
               + [onface(F_, t_, n_, -0.34, ridge + 2.2, 0.02)], "tw_pane")
        for u in (-0.46, 0.46):
            plate(b, F_, t_, n_, u, ridge + 1.8, 0.16, 2.6, 0.06, "tw_trim")
    b.prism(ngon(s, 1.55, 8), ridge + 4.5, ridge + 4.8, "tw_trim")
    b.frustum(ngon(s, 1.35, 8), ngon(s, 0.75, 8), ridge + 4.8, ridge + 5.9, "tw_tin")
    b.cone(s, 0.75, ridge + 5.9, ridge + 11.6, "tw_tin")
    b.prism(ngon(s, 0.05, 5), ridge + 11.4, ridge + 13.0, "tw_iron")
    plate(b, s, (-si, co), (co, si), 0.0, ridge + 12.35, 0.75, 0.09, 0.0, "tw_iron")


def parliament(b):
    """Hotel du Parlement (1877-86): the quadrangle from the map, mansard roofs, and the central clock tower on the
    front, about 52 m to its top, flying Quebec's flag. Outline: OSM relation 196002."""
    outer = [(-728, -370), (-755, -342), (-685, -281), (-658, -312), (-649, -317), (-652, -319), (-624, -351), (-628, -356), (-694, -411), (-719, -381), (-730, -372)]
    g = min(pf.gz(x, y) for x, y in outer) - 0.6
    base = pf.gz(-650, -310)
    eave = base + 17.0
    corners = [(-755, -342), (-685, -281), (-624, -351), (-694, -411)]          # clockwise seen from above
    corners = corners[::-1]
    cx, cy = sum(x for x, y in corners) / 4, sum(y for x, y in corners) / 4
    for i in range(4):
        a, c = corners[i], corners[(i + 1) % 4]
        L = math.dist(a, c)
        t = ((c[0] - a[0]) / L, (c[1] - a[1]) / L)
        n = (t[1], -t[0])
        th = math.atan2(t[1], t[0])
        mid = ((a[0] + c[0]) / 2 - n[0] * 9.0, (a[1] + c[1]) / 2 - n[1] * 9.0)
        wing = rect(mid, L / 2, 9.0, th)
        b.prism(wing, g, eave, "tw_stone", top=False)
        facade_windows(b, wing[:2], base + 1.2, eave - 0.4, 4.1, 3.6, 1.5, 2.5, seed=20 + i)
        b.frustum(wing, rect(mid, L / 2 - 3.0, 4.5, th), eave, eave + 6.0, "tw_slate", cap="tw_copper")
        for u in (-L / 2 + 6.0, L / 2 - 6.0, 0.0):
            p = (mid[0] + t[0] * u + n[0] * 0.8, mid[1] + t[1] * u + n[1] * 0.8)
            b.prism(rect(p, 5.0, 8.8, th), g, eave + 2.5, "tw_stone", top=False)
            facade_windows(b, rect(p, 5.0, 8.8, th)[:2], base + 1.2, eave + 2.0, 4.1, 3.2, 1.4, 2.5, seed=30 + i)
            b.frustum(rect(p, 5.0, 8.8, th), rect(p, 1.2, 3.0, th), eave + 2.5, eave + 11.0, "tw_slate", cap="tw_iron")
    # the tower, in the middle of the north-east front
    a, c = (-685, -281), (-624, -351)
    L = math.dist(a, c)
    t = ((c[0] - a[0]) / L, (c[1] - a[1]) / L)
    n = (-t[1], t[0])
    if n[0] * ((a[0] + c[0]) / 2 - cx) + n[1] * ((a[1] + c[1]) / 2 - cy) < 0:
        n = (-n[0], -n[1])
    th = math.atan2(t[1], t[0])
    s = ((a[0] + c[0]) / 2 + n[0] * 0.5, (a[1] + c[1]) / 2 + n[1] * 0.5)
    b.prism(rect(s, 6.0, 6.0, th), g, base + 33.0, "tw_stone")
    facade_windows(b, rect(s, 6.0, 6.0, th), base + 1.2, base + 27.0, 4.3, 3.6, 1.6, 2.6, seed=40, arched=False)
    for k, u in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        p = (s[0] + t[0] * 5.6 * u + n[0] * 5.6 * k, s[1] + t[1] * 5.6 * u + n[1] * 5.6 * k)
        b.prism(ngon(p, 1.3, 8), base + 22.0, base + 36.0, "tw_stone", top=False)
        b.cone(p, 1.6, base + 36.0, base + 40.0, "tw_tin")
    b.prism(rect(s, 6.5, 6.5, th), base + 33.0, base + 34.0, "tw_trim")
    b.frustum(rect(s, 5.4, 5.4, th), rect(s, 2.4, 2.4, th), base + 34.0, base + 45.0, "tw_slate", cap="tw_iron")
    b.prism(rect(s, 2.2, 2.2, th), base + 45.0, base + 47.0, "tw_iron")
    for nn in (n, t, (-t[0], -t[1])):
        clock(b, (s[0] + nn[0] * 6.02, s[1] + nn[1] * 6.02, base + 30.0), nn, 1.6, "parliament")
    flagpole(b, s[0], s[1], base + 47.0, base + 55.0, "qc", 5.0)


def gates(b, data):
    """The city gates: stone piers, the arch over the street left open, pointed turrets on Saint-Louis."""
    for q in data:
        p = q["p"]
        cx, cy = sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)
        e = max(((p[i], p[(i + 1) % len(p)]) for i in range(len(p))), key=lambda s: math.dist(*s))
        th = math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0])
        co, si = math.cos(th), math.sin(th)
        us = [(x - cx) * co + (y - cy) * si for x, y in p]
        vs = [-(x - cx) * si + (y - cy) * co for x, y in p]
        A, B = (max(us) - min(us)) / 2, min((max(vs) - min(vs)) / 2, 4.0)
        um, vm = (max(us) + min(us)) / 2, (max(vs) + min(vs)) / 2
        C = lambda u, v: (cx + (um + u) * co - (vm + v) * si, cy + (um + u) * si + (vm + v) * co)
        g = pf.gz(*C(0, 0))
        top = g + (9.5 if A > 8 else 7.5)
        gap = min(4.2, A * 0.5)
        for sg in (1, -1):
            pier = rect(C(sg * (gap + (A - gap) / 2), 0), (A - gap) / 2, B, th)
            b.prism(pier, g - 2.0, top, "tw_grey")
            facade_windows(b, pier, g + 3.0, top - 1.0, 9, 4.5, 0.5, 1.2, seed=50)
        # the arch
        N = 8
        for v, s in ((B, 1), (-B, -1)):
            for i in range(N):
                a0, a1 = PI * i / N, PI * (i + 1) / N
                P = lambda a, z=None: (*C(-gap * math.cos(a), v), g + 3.4 + gap * 0.55 * math.sin(a) if z is None else z)
                q_ = [P(a0), P(a1), P(a1, top), P(a0, top)]
                b.face(q_ if s < 0 else q_[::-1], "tw_grey")
        b.cap([C(-gap, -B), C(gap, -B), C(gap, B), C(-gap, B)], top, "tw_grey")
        for i in range(int(2 * A / 1.6)):                       # crenels
            u = -A + 0.8 + i * 1.6
            for v in (B - 0.25, -B + 0.25):
                b.prism(rect(C(u, v), 0.45, 0.25, th), top, top + 0.8, "tw_grey")
        if "Louis" in q["name"] or "Jean" in q["name"]:
            for sg in (1, -1):
                c = C(sg * (gap + 1.6), B - 0.4)
                b.prism(ngon(c, 1.5, 8), g, top + 3.0, "tw_grey", top=False)
                b.cone(c, 1.85, top + 3.0, top + 7.6, "tw_copper")


# ------------------------------------------------------------------ into the engine
def data():
    """The houses as fitted from the lidar (data/town.json, made by tools/prep_town.py)."""
    return json.load(open(os.path.join(pf.PROJECT, "data", "town.json")))


def install():
    """Before the city is built: take out of the map every building this file draws."""
    if getattr(city.Map, "_tw_town", False):
        return
    city.Map._tw_town = True
    drop = data()["drop"] + [[-688.0, -348.0]]
    grid = {}
    for x, y in drop:
        grid.setdefault((int(x // 10), int(y // 10)), []).append((x, y))
    orig = city.Map.__init__

    def init(self, path):
        orig(self, path)
        keep = []
        for bl in self.buildings:
            p = bl["p"]
            x, y = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
            i, j = int(x // 10), int(y // 10)
            hit = any(math.hypot(x - a, y - c) < 2.0 for di in (-1, 0, 1) for dj in (-1, 0, 1) for a, c in grid.get((i + di, j + dj), ()))
            if not hit:
                keep.append(bl)
        pf.log("town: %d of %d mapped footprints are drawn by town.py" % (len(self.buildings) - len(keep), len(self.buildings)))
        self.buildings = keep

    city.Map.__init__ = init


def flatten_slivers(d):
    """A narrow part whose fitted roof drops far more than its width is the lidar's edge, not a roof: it ran a red plane down to
    the ground. Give it a flat top at the height of the roof beside it."""
    n = 0
    for bl in d:
        for p in bl["parts"]:
            B = p["fr"][4]
            if p["form"] == "shed" and p["ridge"] - p["eave"] > 2.4 * B + 1.0:
                others = [q["eave"] for q in bl["parts"] if q is not p and q["form"] != "flat"]
                z = max(others) if others else (p["eave"] + p["ridge"]) / 2
                p.update(planes=[[z, 0.0, 0.0] for _ in p["planes"]], form="flat", eave=z, ridge=z)
                n += 1
    pf.log("town: %d sliver roofs made flat" % n)


def build(mp=None):
    materials()
    street.mats()
    CLOCKS.clear()
    d = data()
    bl_ = d["buildings"]
    flatten_slivers(bl_)
    index = Index(bl_)
    groups = {k: M("tw_houses_" + k) for k in ("low", "west", "north", "north2", "south", "south2")}

    def group(c):
        if lower_town(c):
            return "low"
        if c[0] < -330:
            return "west"
        if c[1] > 120:
            return "north" if c[1] < 340 else "north2"
        return "south" if c[1] > -150 else "south2"
    for bi, bl in enumerate(bl_):
        st = style(bl)
        b = groups[group(bl["c"])]
        for ki, p in enumerate(bl["parts"]):
            build_part(b, bl, bi, ki, p, st, index)
    pave = M("tw_square")
    street.paving(pave, SQUARE_WAY, lambda x, y: index.cover(x, y, (-1, -1)) > -1e8)
    pave.done()
    street.strollers(mp)
    tris = 0
    for b in groups.values():
        o = b.done()
        tris += sum(len(f) - 2 for f in b.f)
    sp = d["special"]
    b = M("tw_named")
    price(b, sp["price"])
    post_office(b, sp["post_dome"])
    city_hall(b)
    basilica(b, sp)
    trinity(b, sp["trinity"])
    victoires(b, sp["ndv"])
    b.done()
    tris += sum(len(f) - 2 for f in b.f)
    b = M("tw_parliament_gates")
    parliament(b)
    gates(b, d["gates"])
    b.done()
    tris += sum(len(f) - 2 for f in b.f)
    pf.log("town: %d buildings, %d triangles, %d clock dials" % (len(bl_), tris, len(CLOCKS)))

import street                       # last: street.py takes its helpers from this module
