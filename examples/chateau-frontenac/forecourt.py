"""The paved forecourt between the hotel's river corner and the Champlain monument: asphalt round with its pale ring, the broad granite
slabs, garden islands with flower beds, brick walks, stone bollards. Outlines: photo cc_24 through its solved camera
(tools/trace24.py, data/forecourt.json). The tufts of the beds and all colours are by eye."""
import json, math, os, random
import pf_core as pf
from kit import *
import wings

D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "forecourt.json")))
XMIN = -11.5                                                 # the kerb of rue du Fort
KEEP_OUT = [(37, 62.5, 14), (21, 70, 12), (8, 77, 12), (20, 85, 12), (32, 84, 13), (8, 95, 13), (20, 104, 11), (35, 100, 11), (-4, 72, 9), (0, 106, 8), (44, 76, 8)]


def clip(P, ax, v, keep_more):
    """Sutherland-Hodgman against one axis line."""
    out = []
    for a, b in zip(P[-1:] + P[:-1], P):
        ia, ib = (a[ax] >= v) == keep_more or a[ax] == v, (b[ax] >= v) == keep_more or b[ax] == v
        if ia != ib:
            t = (v - a[ax]) / (b[ax] - a[ax])
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        if ib:
            out.append(tuple(b))
    return out


try:
    from terrace import WEST, interp                         # the west edge of the terrace deck
except Exception:                                            # the hotel also builds without the town
    WEST = None


def level(p, up):
    """Height (asl) of a layer that lies `up` over the ground: the surveyed ground, or the page's own when that is higher. The
    boards of the terrace lie 0.30 m up and run in under this paving, so the last metres before their edge rise onto them."""
    z = max(wings.court_z(*p), pf.gz(*p) + 56.0) + up
    if WEST is None:
        return z
    t = min(max((p[0] - interp(WEST, p[1]) + 6.0) / 3.8, 0.0), 1.0)
    return max(z, z + (56.30 + up * 0.25 - z) * t)


def sheet(b, P, up, mat, g=2.0, skirt=0.0, smat=None):
    """A flat shape laid on the surveyed ground, cut on a grid so that it follows it; skirt = depth of its edge."""
    P = clip([tuple(p) for p in P], 0, XMIN, True)
    if len(P) < 3:
        return
    if pf.signed_area(P) < 0:
        P = P[::-1]
    Z = lambda p: level(p, up)
    x0, y0 = min(p[0] for p in P), min(p[1] for p in P)
    x1, y1 = max(p[0] for p in P), max(p[1] for p in P)
    for i in range(math.floor(x0 / g), math.ceil(x1 / g)):
        S = clip(clip(P, 0, i * g, True), 0, (i + 1) * g, False) if P else []
        if len(S) < 3:
            continue
        for j in range(math.floor(y0 / g), math.ceil(y1 / g)):
            C = clip(clip(S, 1, j * g, True), 1, (j + 1) * g, False)
            q = [p for k, p in enumerate(C) if math.dist(p, C[k - 1]) > 0.01]
            if len(q) > 2 and abs(pf.signed_area(q)) > 0.01:
                b.f([(*p, Z(p)) for p in q], mat)
    if skirt:
        for a, c in zip(P, P[1:] + P[:1]):
            n = max(1, int(math.dist(a, c) / g))
            for k in range(n):
                p, q = [(a[0] + (c[0] - a[0]) * t / n, a[1] + (c[1] - a[1]) * t / n) for t in (k, k + 1)]
                b.f([(*p, Z(p) - skirt), (*q, Z(q) - skirt), (*q, Z(q)), (*p, Z(p))], smat or mat)


def ring(c, r, n=48):
    return [(c[0] + r * math.cos(2 * PI * k / n), c[1] + r * math.sin(2 * PI * k / n)) for k in range(n)]


def within(p, P):
    return wings._inside(p, P)


def beds(b, P, mats, rng, step=0.30):
    """Flowers as low four-sided tufts in rows, taller to the middle of the bed."""
    x0, y0 = min(p[0] for p in P), min(p[1] for p in P)
    x1, y1 = max(p[0] for p in P), max(p[1] for p in P)
    x = x0
    while x < x1:
        y = y0
        while y < y1:
            p = (x + rng.uniform(-0.11, 0.11), y + rng.uniform(-0.11, 0.11))
            y += step
            if not within(p, P):
                continue
            z, h, r, a = level(p, 0.42), rng.uniform(0.14, 0.34), rng.uniform(0.10, 0.17), rng.uniform(0, 1.5)
            q = [(p[0] + r * math.cos(a + PI * k / 2), p[1] + r * math.sin(a + PI * k / 2), z + h * 0.45) for k in range(4)]
            t = (p[0], p[1], z + h)
            m = rng.choice(mats)
            for k in range(4):
                b.f([q[k], q[(k + 1) % 4], t], m)
        x += step


def build(mp):
    rng = random.Random(24)
    for k, c, r, n in (("fc_concrete", (168, 163, 154), 0.92, "cf_pale_concrete"), ("fc_asphalt", (120, 118, 114), 0.95, "cf_forecourt_asphalt"), ("fc_slab", (172, 167, 156), 0.9, "cf_forecourt_slab"),
                       ("fc_ring", (186, 180, 168), 0.9, "cf_forecourt_ring"), ("fc_brick", (146, 92, 80), 0.92, "cf_walk_red"), ("fc_grass", (86, 112, 52), 0.95, "grass_forecourt"),
                       ("fc_soil", (70, 56, 46), 0.95, "cf_soil"), ("fc_red", (196, 62, 44), 0.9, "cf_flower_red"), ("fc_pink", (206, 120, 120), 0.9, "cf_flower_pink"), ("fc_wine", (96, 38, 52), 0.9, "cf_flower_wine"),
                       ("fc_gold", (222, 170, 48), 0.9, "cf_flower_gold"), ("fc_leaf", (74, 104, 50), 0.9, "grass_flower_leaf"), ("fc_white", (222, 220, 212), 0.8, "cf_flower_white")):
        material(k, c, r, name=n)
    b = B("cf forecourt")
    fl = B("cf flowers")
    st = B("cf bollards")
    sheet(b, D["base"], 0.21, "fc_concrete", skirt=0.45)
    for i, P in enumerate(D["asphalt"]):                     # the two pieces overlap: one a little higher
        sheet(b, P, 0.24 + 0.03 * i, "fc_asphalt")
    c, r, r1 = D["ring"]["c"], D["ring"]["r"], D["ring"]["r1"]
    sheet(b, ring(c, r1), 0.31, "fc_ring", skirt=0.05)
    sheet(b, ring(c, r), 0.35, "fc_asphalt", skirt=0.03)
    for P in D["slabs"]:
        sheet(b, P, 0.31, "fc_slab", skirt=0.05)
        a, c, d, e = [tuple(q) for q in P] if len(P) == 4 else (None,) * 4
        if a:                                                # the joints between the granite slabs
            lerp = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            for t in (0.25, 0.5, 0.75):
                for p, q in ((lerp(a, c, t), lerp(e, d, t)), (lerp(a, e, t), lerp(c, d, t))):
                    L = math.dist(p, q)
                    nx, ny = -(q[1] - p[1]) / L * 0.04, (q[0] - p[0]) / L * 0.04
                    sheet(b, [(p[0] - nx, p[1] - ny), (q[0] - nx, q[1] - ny), (q[0] + nx, q[1] + ny), (p[0] + nx, p[1] + ny)], 0.325, "fc_concrete")
    for P in D["brick"]:
        sheet(b, P, 0.29, "fc_brick", skirt=0.07)
    for P in D["grass"]:
        sheet(b, P, 0.39, "fc_grass", skirt=0.18, smat="fc_ring")
    for kind, mats in (("red", ["fc_red", "fc_red", "fc_wine", "fc_pink", "fc_leaf"]), ("wine", ["fc_wine", "fc_wine", "fc_red", "fc_leaf", "fc_white"]), ("gold", ["fc_gold", "fc_gold", "fc_wine", "fc_leaf"])):
        for P in D["beds"][kind]:
            sheet(b, P, 0.43, "fc_soil")
            beds(fl, P, mats, rng)
    n = 0
    for x, y in D["bollards"]:
        for _ in range(12):                                  # they stand on the walk, not in the lawn
            if any(within((x, y), P) for P in D["grass"]):
                x -= 0.25
        if x < XMIN + 0.4:
            continue
        z = level((x, y), 0.16)
        st.lathe((x, y), [(0.30, z), (0.30, z + 0.12), (0.20, z + 0.2), (0.22, z + 0.62), (0.33, z + 0.74), (0.30, z + 0.86), (0.05, z + 0.92)], "stone", 10, cap_top=True)
        n += 1
    ob = b.done()
    st.done()
    material("fc_snow", (222, 228, 238), 0.95, name="cf_snow_bank")
    sn = B("cf forecourt snow")                              # winter: a plain snow platform where the paving was, down to the ground
    sheet(sn, D["base"], 0.27, "fc_snow", skirt=1.6)
    so = sn.done()
    if hasattr(pf, "only_in"):
        pf.only_in(so, "winter")
    o = fl.done()
    if hasattr(pf, "only_in"):                               # flowers planted in May; in winter the paving and its kerbs lie under the snow
        pf.only_in(o, "blossom", "summer", "autumn")
        pf.only_in(ob, "blossom", "summer", "autumn", "bare")
    pf.log("forecourt: %d bollards" % n)
