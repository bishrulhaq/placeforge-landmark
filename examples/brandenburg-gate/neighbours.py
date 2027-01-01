"""What stands round the gate and needs modelling by hand: the field of stelae of the Holocaust memorial, the fountains
of Pariser Platz, the historic lamps, and two things on the far skyline (Victory Column, TV tower)."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

rnd = random.Random(2005)
HERE = os.path.dirname(os.path.abspath(__file__))


def stelae():
    m = [mat("bg_stele", (0.165, 0.165, 0.17), 0.75), mat("bg_stelefloor", (0.20, 0.195, 0.19), 0.95)]
    S = json.load(open(os.path.join(HERE, "stelae.json")))
    xs = [p[0] for q in S for p in q]
    ys = [p[1] for q in S for p in q]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    b = bmesh.new()
    for q in S:
        cx, cy = sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)
        d = min(cx - x0, x1 - cx, cy - y0, y1 - cy)                       # low at the edges, tall in the middle
        t = min(1.0, max(0.0, d / 42.0))
        h = max(0.2, min(4.7, 0.25 + 3.9 * t * t * (3 - 2 * t) + rnd.uniform(-0.35, 0.65) * (0.3 + t)))
        tx, ty = rnd.uniform(-0.025, 0.025) * h, rnd.uniform(-0.025, 0.025) * h       # each leans a hair
        loft(b, [[V((x, y, 0.0)) for x, y in q], [V((x + tx, y + ty, h)) for x, y in q]], 0, False, False)
        b.faces.new([b.verts.new((x + tx, y + ty, h)) for x, y in q]).material_index = 0
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    done("bg_stelae", b, m)
    g = bmesh.new()
    box(g, x0 - 3, y0 - 3, x1 + 3, y1 + 3, -0.12, 0.012, 1)
    done("bg_stelae_paving", g, m)


def lamps():
    """The old candelabra of Pariser Platz and Platz des 18. März: a black post with two glass lanterns."""
    m = [mat("bg_iron", (0.025, 0.03, 0.03), 0.5, 0.6), mat("bg_lampglass", (0.75, 0.72, 0.62), 0.3, 0.0, (1.0, 0.72, 0.38), 3.0)]
    b = bmesh.new()
    for x, y in ((20, -27), (20, 27), (40, -20), (36, 40), (66, -17), (52, 44), (100, -10), (100, 24), (-24, -24), (-24, 24)):
        lathe(b, [(0.38, 0.0), (0.36, 0.5), (0.17, 0.8), (0.10, 4.6), (0.16, 4.8), (0.06, 5.0), (0.05, 6.1)], x, y, 10, 0)
        for s in (-1, 1):
            prism(b, (x, y, 4.8), (x, y + s * 0.8, 5.2), 0.045, n=5, mat=0)
            loft(b, [rect(x, y + s * 0.8, 0.24, 0.24, 5.2), rect(x, y + s * 0.8, 0.46, 0.46, 5.75)], 1)
            hip(b, x, y + s * 0.8, 0.54, 0.54, 5.75, 6.05, mat=0)
        pf.glow(x, y, 5.5, 5.5, 0.6)
    done("bg_lamps", b, m)


def fountains():
    m = [mat("bg_basin", (0.42, 0.38, 0.32), 0.8, 0.0, (1.0, 0.7, 0.4), 0.05)]
    b = bmesh.new()
    for cx, cy in ((83.6, -31.8), (75.2, 46.8)):
        lathe(b, [(6.4, -0.05), (6.4, 0.38), (6.0, 0.38), (6.0, 0.06)], cx, cy, 40, 0, False)
        lathe(b, [(0.7, 0.0), (0.45, 0.5), (0.9, 0.75), (0.05, 0.8)], cx, cy, 20, 0, False)
        pf.jet(None, cx, cy, 0.75, 3.4, 0.0)
        for i in range(12):
            q = pol(4.2, 30 * i)
            pf.jet(None, cx + q.x, cy + q.y, 0.12, 1.3, i / 12.0)
    done("bg_fountains", b, m)


def skyline():
    m = [mat("bg_column", (0.42, 0.25, 0.20), 0.8, 0.0, (1.0, 0.65, 0.35), 0.25), mat("bg_gold", (0.85, 0.58, 0.14), 0.3, 0.7, (1.0, 0.75, 0.3), 0.6),
         mat("bg_tvshaft", (0.46, 0.45, 0.43), 0.8, 0.0, (1.0, 0.8, 0.6), 0.10), mat("bg_tvsteel", (0.55, 0.57, 0.60), 0.3, 0.6, (0.9, 0.9, 1.0), 0.18),
         mat("bg_tvred", (0.5, 0.05, 0.03), 0.6, 0.0, (1.0, 0.1, 0.05), 0.8), mat("bg_white", (0.75, 0.74, 0.72), 0.6)]
    b = bmesh.new()                                   # Victory Column, 67 m, about 1.9 km west at the end of the avenue
    x, y = -1873.0, -199.0
    lathe(b, [(14, 0), (14, 3), (9, 3), (9, 9), (7, 9.5), (0.1, 9.5)], x, y, 24, 0, False)
    lathe(b, [(5.0, 9.4), (5.0, 13.05)], x, y, 24, 0, False)
    lathe(b, [(4.9, 13), (7.5, 13), (7.5, 14), (3.9, 14), (3.4, 50.5), (4.6, 51), (4.6, 53.5), (1.6, 54)], x, y, 24, 0, False)
    for i in range(16):
        q = pol(6.6, 22.5 * i)
        prism(b, (x + q.x, y + q.y, 9), (x + q.x, y + q.y, 13), 0.55, n=8, mat=0)
    for z in (27.0, 39.0):
        lathe(b, [(3.9, z), (3.9, z + 0.8)], x, y, 24, 1, False)
    lathe(b, [(1.2, 54), (1.9, 57), (0.9, 60), (0.5, 62), (0.6, 63), (0.05, 64)], x, y, 10, 1)
    for s in (-1, 1):
        f = b.faces.new([b.verts.new(p) for p in ((x, y, 61), (x, y + s * 4.2, 65.5), (x, y + s * 1.2, 60))])
        f.material_index = 1
    prism(b, (x, y, 60), (x + 0.4, y, 67), 0.25, 0.1, 6, 1)
    x, y = 2150.0, 505.0                              # Fernsehturm, 368 m
    lathe(b, [(16, 0), (9, 30), (6.2, 100), (4.8, 200)], x, y, 24, 2)
    for k in range(0, 13):                            # the faceted steel sphere
        a0, a1 = math.pi * k / 13, math.pi * (k + 1) / 13
        lathe(b, [(16 * math.sin(a0) + 0.1, 212 - 16 * math.cos(a0)), (16 * math.sin(a1) + 0.1, 212 - 16 * math.cos(a1))], x, y, 24, 3, False)
    lathe(b, [(4.8, 228), (4.2, 250), (2.2, 252)], x, y, 16, 2, False)
    z = 252.0
    for k in range(10):
        lathe(b, [(2.2 - k * 0.17, z), (2.1 - k * 0.17, z + 11.6)], x, y, 10, 4 if k % 2 else 5, False)
        z += 11.6
    done("bg_skyline", b, m)


def cobbles(mp):
    """Pariser Platz: small granite cobbles crossed by bands and an apron of paler slabs, laid over the square's mapped
    outline and left off its lawns and basins."""
    m = [mat("bg_cobble", (0.150, 0.132, 0.115), 0.95), mat("bg_flag", (0.345, 0.310, 0.255), 0.9), mat("bg_cobble_pale", (0.185, 0.165, 0.142), 0.95),
         mat("bg_cobble_dark", (0.118, 0.105, 0.094), 0.95), mat("bg_lawn", (0.075, 0.150, 0.030), 0.95), mat("bg_basin", (0.05, 0.17, 0.22), 0.15, 0.1)]
    d = json.load(open(os.path.join(HERE, "map", "osm.json")))
    plaza = max((a["p"] for a in d["areas"] if a.get("k") == "plaza" and a.get("name") == "Pariser Platz"), key=len)
    lawns = [a["p"] for a in d["areas"] if a.get("k") == "grass"]
    basins = [w["p"] for w in d["water"] if isinstance(w, dict)]

    def inside(p, x, y):
        c = False
        for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
            if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
                c = not c
        return c

    def kind(x, y):
        if not inside(plaza, x, y) or x < 6.0:
            return None
        if any(inside(h, x, y) for h in basins):
            return 5
        if any(inside(h, x, y) for h in lawns):
            return 4
        if x < 17.0 or (x - 6.0) % 19.0 < 1.5 or abs(abs(y - 4.0) - 13.0) < 0.8:      # the apron, cross bands, the middle walk
            return 1
        r = random.Random(int(x * 2) * 4099 + int(y * 2)).random()                  # stone by stone: cobbles never read as one flat tone
        return 2 if r < 0.2 else 3 if r < 0.4 else 0
    b = bmesh.new()
    xs = [q[0] for q in plaza]
    ys = [q[1] for q in plaza]
    S, z = 0.5, 0.08
    y = min(ys)
    while y < max(ys):
        x, run, x0 = min(xs), None, 0.0
        while True:
            k = kind(x + S / 2, y + S / 2) if x < max(xs) else None
            if k != run:
                if run is not None:
                    b.faces.new([b.verts.new(q) for q in ((x0, y, z), (x, y, z), (x, y + S, z), (x0, y + S, z))]).material_index = run
                run, x0 = k, x
            if x >= max(xs):
                break
            x += S
        y += S
    for ring in lawns + basins:                                                     # stone kerbs round the lawns and basins
        if not all(inside(plaza, x, y) for x, y in ring):
            continue
        for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
            e = V((x1 - x0, y1 - y0, 0))
            if e.length < 0.05:
                continue
            side = V((-e.y, e.x, 0)).normalized() * 0.4
            p, q = V((x0, y0, 0.14)) - e.normalized() * 0.25, V((x1, y1, 0.14)) + e.normalized() * 0.25
            b.faces.new([b.verts.new(v) for v in (p - side, q - side, q + side, p + side)]).material_index = 1
    done("bg_paving_square", b, m)


def reichstag_dome():
    """Norman Foster's glass dome: about 40 m across, ribs and rings of white steel, a walkway ring at its foot.
    Centre and base height are the map's."""
    m = [mat("bg_domeglass", (0.22, 0.33, 0.40), 0.12, 0.7, (1.0, 0.86, 0.62), 0.45), mat("bg_domesteel", (0.68, 0.70, 0.72), 0.35, 0.5, (1.0, 0.9, 0.75), 0.35)]
    b = bmesh.new()
    cx, cy, z0, R, H, n = -108.0, 256.0, 30.2, 19.6, 23.6, 24
    prof = [(R * math.cos(t), z0 + H * math.sin(t)) for t in (math.radians(76.0 * i / 16) for i in range(17))]
    lathe(b, prof, cx, cy, n * 2, 0, False)
    for i in range(n):
        a = 2 * math.pi * i / n
        for (r, z), (r2, z2) in zip(prof, prof[1:]):
            prism(b, (cx + (r + 0.3) * math.cos(a), cy + (r + 0.3) * math.sin(a), z), (cx + (r2 + 0.3) * math.cos(a), cy + (r2 + 0.3) * math.sin(a), z2), 0.22, n=4, mat=1)
    for r, z in prof[::1]:
        lathe(b, [(r + 0.005, z - 0.08), (r + 0.07, z), (r + 0.005, z + 0.08)], cx, cy, n * 2, 1, False)
    r, z = prof[-1]
    lathe(b, [(r + 0.58, z - 0.3), (r + 0.58, z + 0.4), (r + 1.1, z + 0.4)], cx, cy, n * 2, 1, False)
    lathe(b, [(R + 1.2, z0 - 0.2), (R + 1.2, z0 + 0.9), (R + 0.58, z0 + 0.9)], cx, cy, n * 2, 1, False)
    done("bg_reichstag_dome", b, m)


def build(mp):
    reichstag_dome()
    cobbles(mp)
    stelae()
    lamps()
    fountains()
    skyline()
