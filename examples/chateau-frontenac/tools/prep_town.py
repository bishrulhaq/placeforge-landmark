"""Prepare data/town.json (every old-town building as walls and fitted roof planes) (the ground is
map/terrain.json). Plain Python with numpy and shapely; run from anywhere.

Datum: scene z = height above sea level - 56.0 (the Dufferin Terrace deck), the same as kit.Z0."""
import json, math, os
import numpy as np
from shapely.geometry import Polygon, Point, box, LineString
from shapely.ops import unary_union, split
from shapely import contains_xy

P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
Z0 = 56.0
osm = json.load(open(P + "map/osm.json"))
L = np.load(P + "data/hrdem1200.npz")
DSM, DTM = L["dsm"], L["dtm"]


def samp(A, x, y):
    """Bilinear value of a 1 m raster (row = y + 1200, col = x + 1200)."""
    fx, fy = np.clip(np.asarray(x) + 1200.0, 0, 2399.0), np.clip(np.asarray(y) + 1200.0, 0, 2399.0)
    i, j = fx.astype(int), fy.astype(int)
    a, b = fx - i, fy - j
    return (A[j, i] * (1 - a) * (1 - b) + A[j, i + 1] * a * (1 - b) + A[j + 1, i] * (1 - a) * b + A[j + 1, i + 1] * a * b)


# ------------------------------------------------------------------ which footprints
def poly(p):
    q = Polygon(p)
    if not q.is_valid:
        q = q.buffer(0)
        if q.geom_type != "Polygon":
            q = max(q.geoms, key=lambda g: g.area)
    return q


B = osm["buildings"]
hotel = poly(B[0]["p"])
# modelled by hand in town.py / terrace.py
SPECIAL = {"price": 15, "trinity": 42, "post_dome": 641, "ndv": 97, "bas_nave": 635, "bas_n": 636, "bas_s": 638, "bas_s2": 639}
TERRACE_SKIP = {187}
MINE = [(-130, 106)]                          # footprints inside a tower that town.py builds                       # the Frontenac kiosk
GATES = ("Porte Saint-Louis", "Porte Kent", "Porte Saint-Jean", "Porte Prescott", "Porte de la Citadelle")
use, skip = [], []
kiosks = [(42, 112), (88, -301), (88, -201), (48, -41), (70, 12), (77, -87)]
for i, b in enumerate(B):
    q = poly(b["p"])
    c = q.centroid
    far = math.hypot(c.x, c.y)
    if far > 720 and b.get("name") not in ("Hôtel du Parlement",):
        continue
    if i == 0 or q.intersection(hotel).area > 0.6 * q.area:
        continue
    if any(math.hypot(c.x - x, c.y - y) < 8 for x, y in kiosks) and q.area < 120:
        skip.append(i)
        continue
    if any(math.hypot(c.x - x, c.y - y) < 6 for x, y in MINE) and q.area < 110:
        skip.append(i)
        continue
    if i in SPECIAL.values() or i in TERRACE_SKIP or b.get("name") in GATES or b.get("name") == "Funiculaire":
        skip.append(i)
        continue
    use.append(i)


# ------------------------------------------------------------------ frames and fitting
def frame(q):
    r = q.minimum_rotated_rectangle
    c = list(r.exterior.coords)[:4]
    e0 = (c[1][0] - c[0][0], c[1][1] - c[0][1])
    e1 = (c[2][0] - c[1][0], c[2][1] - c[1][1])
    l0, l1 = math.hypot(*e0), math.hypot(*e1)
    e, A, Bh = (e0, l0, l1) if l0 >= l1 else (e1, l1, l0)
    th = math.atan2(e[1], e[0])
    cx, cy = r.centroid.x, r.centroid.y
    return cx, cy, th, max(A / 2, 0.5), max(Bh / 2, 0.5)


def to_uv(fr, x, y):
    cx, cy, th = fr[:3]
    c, s = math.cos(th), math.sin(th)
    return (x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c


def cloud(q):
    """Lidar samples inside a footprint, kept off its edge."""
    inner = q.buffer(-0.6)
    if inner.is_empty or inner.area < 4:
        inner = q
    x0, y0, x1, y1 = inner.bounds
    st = 0.5 if (x1 - x0) * (y1 - y0) < 900 else 1.0
    X, Y = np.meshgrid(np.arange(x0 + st / 2, x1, st), np.arange(y0 + st / 2, y1, st))
    m = contains_xy(inner, X, Y)
    X, Y = X[m], Y[m]
    if len(X) < 4:
        c = q.representative_point()
        X, Y = np.array([c.x]), np.array([c.y])
    return X, Y, samp(DSM, X, Y)


def robust(M, z, iters=5):
    w = np.ones(len(z))
    for _ in range(iters):
        sw = np.sqrt(w)[:, None]
        coef = np.linalg.lstsq(M * sw, z * sw[:, 0], rcond=None)[0]
        r = np.abs(M @ coef - z)
        w = np.where(r < 0.7, 1.0, 0.7 / np.maximum(r, 1e-6))
    r = np.abs(M @ coef - z)
    return coef, float(np.mean(np.minimum(r, 3.0)))


def fit(q, ground):
    """Best roof for a part: (error, form, frame, planes[(c0, cu, cv)] in the part's frame, eave, ridge) in metres asl."""
    fr = frame(q)
    A, Bh = fr[3], fr[4]
    X, Y, Z = cloud(q)
    u, v = to_uv(fr, X, Y)
    one = np.ones_like(u)
    cands = []
    med = float(np.median(Z))
    cands.append((float(np.mean(np.minimum(np.abs(Z - med), 3.0))), "flat", [(med, 0, 0)], 0.0))
    if len(Z) >= 6:
        def linear(form, f, planes_of, pen):
            M = np.stack([one, f], 1)
            (e, k), err = robust(M, Z)
            if 0.5 < k < 2.2 * max(Bh, 3):
                cands.append((err + pen, form, planes_of(e, k), k))
        dv, du = 1 - np.abs(v) / Bh, (A - np.abs(u)) / Bh
        linear("gable", dv, lambda e, k: [(e + k, 0, -k / Bh), (e + k, 0, k / Bh)], 0.0)
        linear("gablex", 1 - np.abs(u) / A, lambda e, k: [(e + k, -k / A, 0), (e + k, k / A, 0)], 0.12)
        linear("hip", np.minimum(dv, du), lambda e, k: [(e + k, 0, -k / Bh), (e + k, 0, k / Bh), (e + k * A / Bh, -k / Bh, 0), (e + k * A / Bh, k / Bh, 0)], 0.04)
        m = min(1.7, 0.45 * Bh)
        for form, d, pen in (("mansard", Bh - np.abs(v), 0.03), ("mansard_hip", np.minimum(Bh - np.abs(v), A - np.abs(u)), 0.06)):
            M = np.stack([one, np.minimum(d, m), np.maximum(d - m, 0)], 1)
            (e, s1, s2), err = robust(M, Z)
            if 0.7 < s1 < 3.5 and -0.02 <= s2 < 0.8 * s1:
                s2 = max(s2, 0.06)
                pl = []
                for sg in (1, -1):                                     # d = B - sg*v
                    pl += [(e + s1 * Bh, 0, -sg * s1), (e + s1 * m + s2 * (Bh - m), 0, -sg * s2)]
                    if form == "mansard_hip":
                        pl += [(e + s1 * A, -sg * s1, 0), (e + s1 * m + s2 * (A - m), -sg * s2, 0)]
                cands.append((err + pen, form, pl, s1 * m + s2 * (Bh - m)))
        M = np.stack([one, v / Bh], 1)
        (e, k), err = robust(M, Z)
        if abs(k) > 0.6:
            cands.append((err + 0.15, "shed", [(e, 0, k / Bh)], abs(k)))
    err, form, pl, rise = min(cands, key=lambda c: c[0])
    ev = lambda uu, vv: min(c + a * uu + b * vv for c, a, b in pl)
    eave = min(ev(uu, vv) for uu in (-A, A) for vv in (-Bh, Bh))
    ridge = max(ev(uu, vv) for uu in (-A, 0, A) for vv in (-Bh, 0, Bh))
    # walls of at least one storey
    lift = max(0.0, ground + 2.8 - eave)
    if lift:
        pl = [(c + lift, a, b) for c, a, b in pl]
        eave, ridge = eave + lift, ridge + lift
    return err, form, fr, pl, eave, ridge


# ------------------------------------------------------------------ decomposition into wings
def pieces(g):
    if g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon"]


def cut_lines(q, fr):
    cx, cy, th = fr[:3]
    c, s = math.cos(th), math.sin(th)
    A, Bh = fr[3], fr[4]
    us, vs = [], []
    for x, y in list(q.exterior.coords)[:-1] + [p for r in q.interiors for p in r.coords]:
        u, v = to_uv(fr, x, y)
        us.append(u)
        vs.append(v)
    out = []
    for vals, ext, axis in ((us, A, 0), (vs, Bh, 1)):
        cand = sorted(set(round(a, 0) for a in vals) | {round(-ext + 2 * ext * k / 4) for k in (1, 2, 3)})
        cand = [a for a in cand if -ext + 2.5 < a < ext - 2.5]
        if len(cand) > 24:
            cand = cand[:: len(cand) // 24 + 1]
        for a in cand:
            R = 1500.0
            p0, p1 = ((a, -R), (a, R)) if axis == 0 else ((-R, a), (R, a))
            out.append(LineString([(cx + uu * c - vv * s, cy + uu * s + vv * c) for uu, vv in (p0, p1)]))
    return out


def score(parts, ground):
    tot = bad = 0.0
    for p in parts:
        r = p.area / max(p.minimum_rotated_rectangle.area, 1e-6)
        err = fit(p, ground)[0]
        tot += p.area
        bad += p.area * (err + 2.5 * max(0.0, 0.92 - r))
    return bad / max(tot, 1e-6)


def decompose(q, ground, depth=0):
    r = q.area / max(q.minimum_rotated_rectangle.area, 1e-6)
    err = fit(q, ground)[0]
    cur = err + 2.5 * max(0.0, 0.92 - r)
    big = q.area > 60 and depth < (7 if q.area > 1500 else 4)
    if q.interiors and depth < 8:
        big, cur = True, cur + 5.0
    if not big or cur < 0.62:
        return [q]
    best = None
    for ln in cut_lines(q, frame(q)):
        if not ln.intersects(q):
            continue
        try:
            ps = [p for p in pieces(split(q, ln)) if p.area > 3]
        except Exception:
            continue
        if len(ps) < 2 or len(ps) > 4 or min(p.area for p in ps) < 18:
            continue
        sc = score(ps, ground)
        if best is None or sc < best[0]:
            best = (sc, ps)
    if best is None or (best[0] > cur * 0.86 and not q.interiors):
        return [q]
    return [x for p in best[1] for x in decompose(p, ground, depth + 1)]


def roof_faces(q, fr, pl):
    """The footprint cut where the roof planes meet: [(ring, plane index)]."""
    cx, cy, th = fr[:3]
    c, s = math.cos(th), math.sin(th)
    world = []                                            # planes as z = a0 + ax*x + ay*y
    for c0, cu, cv in pl:
        ax, ay = cu * c - cv * s, cu * s + cv * c
        world.append((c0 - ax * cx - ay * cy, ax, ay))
    out = []
    R = 3000.0
    for i, pi in enumerate(world):
        g = q
        for j, pj in enumerate(world):
            if i == j:
                continue
            d0, dx, dy = pi[0] - pj[0], pi[1] - pj[1], pi[2] - pj[2]    # keep where d <= 0
            n = math.hypot(dx, dy)
            if n < 1e-9:
                if d0 > 1e-9 or (abs(d0) <= 1e-9 and j < i):
                    g = None
                    break
                continue
            nx, ny = dx / n, dy / n
            px, py = cx, cy
            t = (d0 + dx * px + dy * py) / n
            px, py = px - nx * t, py - ny * t
            tx, ty = -ny, nx
            half = Polygon([(px + tx * R, py + ty * R), (px - tx * R, py - ty * R), (px - tx * R - nx * R, py - ty * R - ny * R), (px + tx * R - nx * R, py + ty * R - ny * R)])
            g = g.intersection(half)
            if g.is_empty:
                g = None
                break
        if g is None:
            continue
        for p in pieces(g):
            if p.area > 0.2:
                p = p.simplify(0.02)
                out.append(([(round(x, 2), round(y, 2)) for x, y in list(p.exterior.coords)[:-1]], i))
    return out, world


# ------------------------------------------------------------------ run
out = []
stats = {}
for n, i in enumerate(use):
    b = B[i]
    q = poly(b["p"]).simplify(0.4)
    if q.area < 9:
        continue
    X, Y, Z = cloud(q)
    ring = list(q.exterior.coords)[:-1]
    gpts = [(x, y) for x, y in ring] + [((x0 + x1) / 2, (y0 + y1) / 2) for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])]
    gs = samp(DTM, [p[0] for p in gpts], [p[1] for p in gpts])
    ground = float(np.percentile(gs, 60))
    top = float(np.percentile(Z, 75))
    if top - ground < 1.8:                        # demolished or a slab: a low shed
        stats["low"] = stats.get("low", 0) + 1
    parts = []
    for p in decompose(q, ground):
        p = p.simplify(0.05)
        err, form, fr, pl, eave, ridge = fit(p, ground)
        faces, world = roof_faces(p, fr, pl)
        if p.exterior.is_ccw is False:
            p = Polygon(list(p.exterior.coords)[::-1], [r for r in p.interiors])
        rings = [[(round(x, 2), round(y, 2)) for x, y in list(p.exterior.coords)[:-1]]]
        for h in p.interiors:
            hh = list(h.coords)[:-1]
            if Polygon(hh).exterior.is_ccw:
                hh = hh[::-1]
            rings.append([(round(x, 2), round(y, 2)) for x, y in hh])
        stats[form] = stats.get(form, 0) + 1
        parts.append(dict(rings=rings, form=form, fr=[round(v, 3) for v in fr], planes=[[round(float(w[0]) - Z0, 4), round(float(w[1]), 4), round(float(w[2]), 4)] for w in world],
                          faces=[[f, k] for f, k in faces], eave=round(eave - Z0, 2), ridge=round(ridge - Z0, 2), err=round(err, 2)))
    c = q.centroid
    out.append(dict(i=i, name=b.get("name"), c=[round(c.x, 1), round(c.y, 1)], z0=round(float(gs.min()) - 0.6 - Z0, 2), ground=round(ground - Z0, 2),
                    roofcol=b.get("roofcol"), col=b.get("col"), parts=parts))


def lidar_info(i):
    b = B[i]
    q = poly(b["p"])
    X, Y, Z = cloud(q)
    ring = list(q.exterior.coords)[:-1]
    return dict(p=[[round(x, 2), round(y, 2)] for x, y in (ring if q.exterior.is_ccw else ring[::-1])],
                ground=round(float(samp(DTM, [p[0] for p in ring], [p[1] for p in ring]).min()) - Z0, 2),
                p50=round(float(np.median(Z)) - Z0, 2), p90=round(float(np.percentile(Z, 90)) - Z0, 2), top=round(float(Z.max()) - Z0, 2), name=b.get("name"))


special = {k: lidar_info(i) for k, i in SPECIAL.items()}
# Price Building set-backs: the outline of the survey's points above each level
q = poly(B[15]["p"])
fr = frame(q)
X, Y, Z = cloud(q.buffer(0.5))
levels = []
for lv in (60, 90, 105, 112, 120, 126, 132):
    m = Z > lv
    u, v = to_uv(fr, X[m], Y[m])
    levels.append([lv - Z0, float(np.percentile(u, 2)), float(np.percentile(u, 98)), float(np.percentile(v, 2)), float(np.percentile(v, 98)), int(m.sum())])
special["price"]["fr"] = [float(v) for v in fr]
special["price"]["levels"] = levels

gates = [dict(name=b["name"], **{k: v for k, v in lidar_info(i).items() if k != "name"}) for i, b in enumerate(B) if b.get("name") in GATES]
drop = [[round(float(v), 1) for v in np.mean(B[i]["p"], axis=0)] for i in use + skip]
json.dump(dict(buildings=out, special=special, gates=gates, drop=drop), open(P + "data/town.json", "w"), separators=(",", ":"))
print(len(out), "buildings,", sum(len(b["parts"]) for b in out), "parts", stats)
print("price levels", levels)
for k, v in special.items():
    print(k, v["ground"], v["p50"], v["p90"], v["top"], len(v["p"]))
e = [p["err"] for b in out for p in b["parts"]]
print("roof fit error m: median %.2f, 90th %.2f" % (np.median(e), np.percentile(e, 90)))

