"""The Glissades de la Terrasse Dufferin ("Au 1884"), the winter toboggan slide at the south end of the terrace: three iced lanes
on a timber bed, fences, the start platform with its stairs, the entrance arch, and toboggans going down. It stands in winter only.

Published: three ice lanes, up to 70 km/h, first built 1884 (Ville de Quebec,
https://www.ville.quebec.qc.ca/citoyens/patrimoine/espace/2017/billet_glissade.aspx). Line: OpenStreetMap way "Au 1884", 88 m.
Ground under it: HRDEM lidar, which shows the slope rising about 12 m to the south. Widths, fences, platform and arch: judged from
Wikimedia Commons "Ice slide at Dufferin Terrace in Quebec City" (Wilfredor, CC BY-SA 4.0). No height figure was found; the start
is about 15 m above the deck (lidar ground plus an estimated platform)."""
import math, random
import bpy
import pf_core as pf
from town import M, material, ngon, rect

Y0, Y1 = -293.0, -197.0                  # start (south, high) and end of the run (north, on the flat)
LANE = 1.05                              # between lane centres
RUN_Y = -220.0                           # where the slope meets the flat


def x_at(y):
    return 66.5 + (64.6 - 66.5) * (y + 289.4) / 87.6


def profile():
    """(y, z) of the ice from the start to the end: down only, never under the ground."""
    pts, low = [], pf.gz(x_at(Y0), Y0) + 3.6
    y = Y0
    while y <= Y1 + 1e-6:
        g = pf.gz(x_at(y), y)
        lift = 3.6 if y <= Y0 + 2 else max(1.0, 3.6 - (y - Y0 - 2) * 0.33)
        if y > RUN_Y:
            lift = max(0.35, 1.0 - (y - RUN_Y) * 0.08)
        low = min(low, g + lift) if y > Y0 else low
        pts.append((y, max(low, g + 0.3)))
        y += 2.0
    return pts


def box(b, x, y, z0, z1, a, c, mat):
    b.prism(rect((x, y), a, c, 0.0), z0, z1, mat)


def strip(b, pts, dx0, dx1, dz, mat):
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        b.quad((x_at(y0) + dx0, y0, z0 + dz), (x_at(y0) + dx1, y0, z0 + dz), (x_at(y1) + dx1, y1, z1 + dz), (x_at(y1) + dx0, y1, z1 + dz), mat)


def wall(b, pts, dx, z0, z1, mat):
    for (y0, a), (y1, c) in zip(pts, pts[1:]):
        q = [(x_at(y0) + dx, y0, a + z0), (x_at(y1) + dx, y1, c + z0), (x_at(y1) + dx, y1, c + z1), (x_at(y0) + dx, y0, a + z1)]
        b.face(q, mat)
        b.face(q[::-1], mat)


def structure(b, pts):
    half = 1.5 * LANE + 0.25
    strip(b, pts, -half, half, -0.04, "tw_wood")                       # the timber bed
    for k in (-1, 0, 1):
        strip(b, pts, k * LANE - 0.34, k * LANE + 0.34, 0.0, "tw_ice")
    for dx in (-1.5 * LANE, -0.5 * LANE, 0.5 * LANE, 1.5 * LANE):       # the raised ice edges between the lanes
        strip(b, pts, dx - 0.13, dx + 0.13, 0.22, "tw_ice_edge")
        for s in (-0.13, 0.13):
            wall(b, pts, dx + s, 0.0, 0.22, "tw_ice_edge")
    for s in (-half, half):
        wall(b, pts, s, -0.35, 0.05, "tw_wood_d")
        for z in (0.55, 0.95):
            wall(b, pts, s, z, z + 0.11, "tw_wood")
    for i, (y, z) in enumerate(pts):
        x = x_at(y)
        for s in (-half, half):
            box(b, x + s, y, z - 0.35, z + 1.12, 0.07, 0.07, "tw_wood")
        g = pf.gz(x, y) - 0.3
        if i % 2 == 0 and z - g > 0.7:                                  # trestles
            for s in (-half + 0.1, 0.0, half - 0.1):
                box(b, x + s, y, g, z - 0.05, 0.09, 0.09, "tw_wood_d")
            box(b, x, y, z - 0.45, z - 0.25, half, 0.08, "tw_wood_d")
            if z - g > 1.8:
                for s0, s1 in ((-half + 0.1, 0.0), (0.0, half - 0.1)):
                    q = [(x + s0, y, g + 0.3), (x + s0 + 0.14, y, g + 0.3), (x + s1, y, z - 0.45), (x + s1 - 0.14, y, z - 0.45)]
                    b.face(q, "tw_wood_d")
                    b.face(q[::-1], "tw_wood_d")


def tower(b, pts):
    """The start platform and the stairs up to it."""
    y, z = pts[0]
    x = x_at(y)
    cy = y - 3.0
    box(b, x, cy, z - 0.3, z - 0.04, 3.0, 3.0, "tw_wood")
    for dx in (-2.8, 0.0, 2.8):
        for dy in (-2.8, 0.0, 2.8):
            g = pf.gz(x + dx, cy + dy) - 0.3
            if z - g > 0.4:
                box(b, x + dx, cy + dy, g, z - 0.3, 0.12, 0.12, "tw_wood_d")
    for dx, dy, a, c in ((-3.0, 0.0, 0.05, 3.0), (0.0, -3.0, 3.0, 0.05)):
        for h in (0.6, 1.05):
            box(b, x + dx, cy + dy, z + h, z + h + 0.1, a, c, "tw_wood")
    for dx in (-3.0, 3.0):
        for dy in (-3.0, 0.0, 3.0):
            box(b, x + dx, cy + dy, z, z + 3.0, 0.09, 0.09, "tw_wood_d")
    r = rect((x, cy), 3.3, 3.3, 0.0)                                    # a small roof over the loading platform
    box(b, x, cy, z + 2.94, z + 3.02, 3.3, 3.3, "tw_green")            # its eaves board rests on the posts
    for i in range(4):
        a, c = r[i], r[(i + 1) % 4]
        b.face([(*a, z + 3.0), (*c, z + 3.0), (x, cy, z + 4.4)], "tw_green")
    # the stairs: beside the platform, climbing southward from the ground
    sx = x + 4.2
    top = cy - 0.5
    g = pf.gz(sx, top + 9.0)
    n = max(4, int((z - g) / 0.19))
    for i in range(n):
        h = g + (z - g) * (i + 1) / n
        yy = top + 9.0 - 9.0 * (i + 0.5) / n
        box(b, sx, yy, h - 0.07, h, 1.0, 4.6 / n, "tw_wood")
        if i % 4 == 0:
            for s in (-1.05, 1.05):
                box(b, sx + s, yy, pf.gz(sx, yy) - 0.3, h + 1.0, 0.06, 0.06, "tw_wood_d")
    for s in (-1.05, 1.05):
        q = [(sx + s, top + 9.0, g + 0.9), (sx + s, top, z + 0.9), (sx + s, top, z + 1.02), (sx + s, top + 9.0, g + 1.02)]
        b.face(q, "tw_wood")
        b.face(q[::-1], "tw_wood")
    box(b, x + 3.6, top - 0.6, z - 0.2, z - 0.04, 1.6, 1.2, "tw_wood")


def text(label, y, z, size):
    """Lettering on the arch, facing north, as a mesh."""
    cu = bpy.data.curves.new("tw_slide_sign", "FONT")
    cu.body, cu.size, cu.align_x = label, size, "CENTER"
    tmp = bpy.data.objects.new("tw_slide_sign_font", cu)
    pf.link_obj(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    x = x_at(y)
    for v in me.vertices:
        u, w = v.co.x, v.co.y
        v.co = (x - u, y + 0.09, z + w)
    me.materials.clear()
    me.materials.append(material("tw_wood_d", (92, 66, 44), 0.85))
    o = pf.link_obj(bpy.data.objects.new("tw_slide_sign", me))
    o["pf_fx"] = 1
    pf.only_in(o, "winter")


def arch(b):
    y = -201.0
    x = x_at(y)
    z = pf.gz(x, y)
    for s in (-2.3, 2.3):
        box(b, x + s, y, z, z + 3.9, 0.12, 0.12, "tw_wood")
    box(b, x, y, z + 3.7, z + 3.9, 2.5, 0.1, "tw_wood")
    box(b, x, y, z + 3.05, z + 3.7, 1.75, 0.06, "tw_sign")
    text("GLISSADES DE LA TERRASSE", y, z + 3.42, 0.2)
    text("DEPUIS 1884", y, z + 3.15, 0.2)


def lights(b, pts):
    """Lamps on the fence posts, lit at night."""
    half = 1.5 * LANE + 0.25
    for i, (y, z) in enumerate(pts[::3]):
        for s in (-half, half):
            box(b, x_at(y) + s, y, z + 1.12, z + 1.34, 0.1, 0.1, "tw_lantern")
        if i % 2 == 0:                                             # one pool of light for every second pair, side by side in turn
            s = half if i % 4 else -half
            pf.glow(x_at(y) + s, y, z + 1.34, height=1.3, k=0.3)


def toboggan(name, seed):
    """A traine sauvage with three riders, +X forward, its underside at the origin."""
    r = random.Random(seed)
    b = M(name)
    box(b, 0.0, 0.0, 0.03, 0.09, 1.15, 0.29, "tw_wood")
    curl = [(1.15, 0.03), (1.35, 0.10), (1.43, 0.25), (1.35, 0.37), (1.24, 0.36)]
    for (x0, z0), (x1, z1) in zip(curl, curl[1:]):
        q = [(x0, -0.29, z0), (x0, 0.29, z0), (x1, 0.29, z1), (x1, -0.29, z1)]
        b.face(q, "tw_wood_d")
        b.face(q[::-1], "tw_wood_d")
    for i, x in enumerate((0.55, -0.05, -0.65)):
        coat = r.choice(("tw_s_red", "tw_s_blue", "tw_s_green", "tw_s_black", "tw_s_yellow", "tw_s_plum"))
        box(b, x, 0.0, 0.09, 0.66, 0.16, 0.23, coat)
        b.prism(ngon((x + 0.04, 0.0), 0.13, 8), 0.68, 0.90, "tw_skin")
        b.prism(ngon((x + 0.04, 0.0), 0.14, 8), 0.86, 0.97, r.choice(("tw_s_red", "tw_s_blue", "tw_white")))
        for s in (-0.19, 0.19):
            box(b, x + 0.28, s, 0.11, 0.27, 0.27, 0.07, "tw_iron")
    o = b.done()
    pf.only_in(o, "winter")
    return o


def rides(pts):
    """Two toboggans on each lane: quick down the slope, slower along the flat, then gone until the next run.
    The mean speed down (16 m/s) is under the published top speed of 19.4 m/s (70 km/h)."""
    split = next(i for i, (y, z) in enumerate(pts) if y >= RUN_Y)
    va, vb, period = 16.0, 8.0, 16.0
    for lane, k in enumerate((-1, 0, 1)):
        path = [(x_at(y) + k * LANE, y, z + 0.03) for y, z in pts]
        a, c = path[:split + 1], path[split:]
        la = sum(math.dist(p, q) for p, q in zip(a, a[1:]))
        lc = sum(math.dist(p, q) for p, q in zip(c, c[1:]))
        pitch = math.atan2(a[0][2] - a[-1][2], a[-1][1] - a[0][1])
        for n in range(2):
            tau = n * period / 2 + lane * 2.3
            oa, ob = toboggan("tw_toboggan_%d_%d_a" % (lane, n), lane * 7 + n), toboggan("tw_toboggan_%d_%d_b" % (lane, n), lane * 7 + n)
            pf.ride(oa, a, "once", speed=va, s0=(tau % period) * va, dwell=period - la / va, rock=[("Y", 0.0, 1.0, 0.0, pitch)])
            pf.ride(ob, c, "once", speed=vb, s0=((tau - la / va) % period) * vb, dwell=period - lc / vb)
    pf.log("slide: 3 lanes, start %.1f m above the deck, %.0f m run, 6 toboggans" % (pts[0][1], Y1 - Y0))


def build(mp=None):
    if not hasattr(pf, "only_in") or not hasattr(pf, "ride"):
        pf.log("slide: left out, this engine cannot show an object in winter only")
        return
    for k, c, r, m, g in (("tw_wood", (142, 108, 74), .85, 0, 0), ("tw_wood_d", (92, 66, 44), .85, 0, 0), ("tw_ice", (188, 214, 228), .12, .1, .03),
                          ("tw_ice_edge", (226, 238, 244), .35, 0, .03), ("tw_sign", (226, 214, 184), .8, 0, .3), ("tw_skin", (188, 142, 116), .8, 0, 0),
                          ("tw_lantern", (250, 214, 150), .4, 0, 1.6)):
        material(k, c, r, m, glow=g)
    pts = profile()
    b = M("tw_slide")
    structure(b, pts)
    tower(b, pts)
    arch(b)
    lights(b, pts)
    pf.only_in(b.done(), "winter")
    if hasattr(pf, "ride"):
        rides(pts)
