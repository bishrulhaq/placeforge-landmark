"""Round the cathedral: the stone arches of the bridges to the island, the Virgin's fountain."""
import bmesh, bpy, json, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *

def face(bm, q, m=0):
    f = bm.faces.new([bm.verts.new(p) for p in q])
    f.material_index = m


def bridge(bm, mp, pts, hw, spans):
    """Arches from bank to bank under the road `pts`: two spandrel walls, the vaults, piers with pointed cutwaters, parapets."""
    dense = []
    for (ax, ay, az), (bx, by, bz) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(bx - ax, by - ay) / 1.0))
        dense += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n, az + (bz - az) * i / n) for i in range(n)]
    dense.append(tuple(pts[-1]))
    wet = [i for i, p in enumerate(dense) if mp.in_water(p[0], p[1])]
    for i in range(len(dense) - 1):                          # the roadway itself, out to both parapets, wherever it crosses water
        (ax, ay, az), (bx, by, bz) = dense[i], dense[i + 1]
        if any(abs(i - j) < 6 for j in wet):
            e = V((bx - ax, by - ay, 0)).normalized()
            s_ = V((-e.y, e.x, 0)) * (hw + 1.6)
            face(bm, [V((ax, ay, az - 0.1)) - s_, V((bx, by, bz - 0.1)) - s_, V((bx, by, bz - 0.1)) + s_, V((ax, ay, az - 0.1)) + s_], 1)
    if len(wet) < 8:
        return
    i0, i1 = max(0, wet[0] - 2), min(len(dense) - 1, wet[-1] + 2)
    za, zb_ = dense[i0][2], dense[i1][2]
    a, b = V((dense[i0][0], dense[i0][1], 0)), V((dense[i1][0], dense[i1][1], 0))
    d = b - a
    L = d.length
    t = d.normalized()
    s = V((-t.y, t.x, 0))
    mid = (a + b) / 2
    water = pf.gz(mid.x, mid.y, "z")

    def top(u):
        f = i0 + (i1 - i0) * max(0.0, min(1.0, u / L))
        return dense[int(round(f))][2] - 0.08

    def at(u, side, z):
        p = a + t * u + s * side
        return V((p.x, p.y, z))
    span = L / spans
    for k in range(spans):
        u0, n = span * k, 20
        cols = []
        for i in range(n + 1):
            u = u0 + span * i / n
            r = (u - u0 - span / 2) / (span / 2 - 1.4)
            zt = top(u) - 0.25
            crown = min(top(u0 + span / 2) - 1.2, water + span * 0.3)
            zb = water - 0.6 + (crown - water + 0.6) * math.sqrt(max(0.0, 1 - r * r)) if abs(r) < 1 else water - 0.6
            cols.append((u, min(zb, zt - 0.4), zt))
        for (ua, la, ha), (ub, lb, hb) in zip(cols, cols[1:]):
            for side in (hw, -hw):
                q = [at(ua, side, la), at(ub, side, lb), at(ub, side, hb), at(ua, side, ha)]
                face(bm, q if side < 0 else q[::-1], 0)
                q = [at(ua, side * 1.03, ha), at(ub, side * 1.03, hb), at(ub, side * 1.03, hb + 0.35), at(ua, side * 1.03, ha + 0.35)]
                face(bm, q if side < 0 else q[::-1], 1)
                pf.beam(bm, at(ua, side * 0.98, top(ua) + 1.05), at(ub, side * 0.98, top(ub) + 1.05), 0.28, 0.22, mat=1)
                pf.beam(bm, at(ua, side * 0.98, top(ua)), at(ua, side * 0.98, top(ua) + 1.0), 0.2, mat=0)
            face(bm, [at(ua, -hw, la), at(ua, hw, la), at(ub, hw, lb), at(ub, -hw, lb)], 2)
    for k in range(1, spans):
        u = span * k
        zt = water + min(2.6, (top(u) - water) * 0.6)
        ring = lambda z: [at(u - 1.6, -hw - 0.1, z), at(u, -hw - 2.6, z), at(u + 1.6, -hw - 0.1, z), at(u + 1.6, hw + 0.1, z), at(u, hw + 2.6, z), at(u - 1.6, hw + 0.1, z)]
        loft(bm, [ring(water - 2.0), ring(zt)], 0)
        loft(bm, [ring(zt), [at(u, -hw, zt + 1.0), at(u, -hw, zt + 1.0), at(u, -hw, zt + 1.0), at(u, hw, zt + 1.0), at(u, hw, zt + 1.0), at(u, hw, zt + 1.0)]], 1, cap=False)


def keep_dry(mp):
    """Nothing of the street life stands on open water: bridge ways with no modelled arches, lamps and walkers are dropped."""
    import pf_city, pf_life

    def wet(x, y):
        return mp.in_water(x, y) and not mp.deck_at(x, y)
    drop = [r for r in mp.roads if r.get("bridge") and any(wet(x, y) for x, y, *_ in pf_city.dense(r["p"], 3.0))]
    for seq in (mp.roads, mp.drive):
        seq[:] = [r for r in seq if all(r is not q for q in drop)]
    pf.log("dry: %d bridge way(s) with no deck left out" % len(drop))
    lamps0 = pf_city.street_lamps

    def lamps(mp_, rng):
        pts, kept, z = lamps0(mp_, rng), [], {}
        for i, q in enumerate(pts):
            if i not in mp_.deck_lamp_z and mp_.in_water(q[0], q[1]):
                continue
            if i in mp_.deck_lamp_z:
                z[len(kept)] = mp_.deck_lamp_z[i]
            kept.append(q)
        mp_.deck_lamp_z = z
        pf.log("dry: %d lamp(s) over water left out" % (len(pts) - len(kept)))
        return kept
    pf_city.street_lamps = lamps
    build0 = pf_life.build

    def life(mp_, rng, H):
        L = build0(mp_, rng, H)
        gone = []
        for w in L.walkers:
            o, mi, pi, s0, v, off, ph = w
            if pi in L.path_z:
                continue
            path, Lp = L.paths[pi]
            for k in range(int(Lp / 1.5) + 1):
                x, y, a = pf_city.walk(path, min(Lp, 1.5 * k))
                if any(wet(x - math.sin(a) * o_, y + math.cos(a) * o_) for o_ in (off - 0.4, off, off + 0.4)):
                    gone.append(w)
                    break
        for w in gone:
            L.walkers.remove(w)
            bpy.data.objects.remove(w[0])
        pf.log("dry: %d walker(s) whose path reaches water left out" % len(gone))
        return L
    pf_life.build = life


def build(mp):
    keep_dry(mp)
    stone = mat("br_stone", (0.46, 0.41, 0.31), 0.9, 0.0, (1.0, 0.75, 0.45), 0.06)
    cap = mat("br_cap", (0.56, 0.50, 0.39), 0.9, 0.0, (1.0, 0.75, 0.45), 0.08)
    vault = mat("br_vault", (0.16, 0.14, 0.11), 1.0)
    bm = bmesh.new()
    for d in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "place.json"))).get("decks", []):
        L = sum(math.dist(a[:2], b[:2]) for a, b in zip(d["line"], d["line"][1:]))
        bridge(bm, mp, d["line"], max(4.5, d["half_width"] - 1.5), max(1, min(5, int(round(L / 38)))))
    box(bm, 20.0, 240.0, 30.0, 248.0, -0.6, -0.2, 1)          # the last step of the north bridge onto its quay
    pf.mesh_obj("nd_bridges", bm, [stone, cap, vault])
    # the Virgin's fountain in the garden behind the apse: eight-sided basin, shaft, open canopy and spire
    bm = bmesh.new()
    x, y = 108.7, -44.2
    lathe(bm, [(5.4, -0.2), (5.4, 0.7), (5.0, 0.7), (5.0, 0.35), (0.3, 0.35)], x, y, 8, 0, False)
    lathe(bm, [(2.3, 0.3), (2.3, 1.3), (1.9, 1.35), (0.2, 1.4)], x, y, 8, 1, False)
    lathe(bm, [(1.15, 1.3), (1.15, 3.9), (1.4, 4.0), (1.4, 4.4), (0.2, 4.45)], x, y, 8, 0, False)
    for i in range(3):
        q = pol(0.85, 120 * i + 30)
        prism(bm, (x + q.x, y + q.y, 4.3), (x + q.x, y + q.y, 7.6), 0.16, n=6, mat=1, cap=True)
    prism(bm, (x, y, 4.3), (x, y, 6.6), 0.28, 0.18, 7, 1, True, True)
    lathe(bm, [(0.1, 7.5), (1.3, 7.55), (1.3, 7.9), (0.06, 11.6)], x, y, 6, 1, False)
    pf.mesh_obj("nd_fountain", bm, [stone, cap])
    parvis_and_mansards(mp)


def visitors(mp, w):
    """People on the square: small groups standing before the three doors, others strolling across."""
    rnd = random.Random(11)

    def free(p):
        return not (mp.in_water(*p) or mp.in_building(*p))
    for _ in range(46):                                        # groups of one to four, thickest near the doors
        x, y = rnd.uniform(-26.0, 28.0), -73.0 - 48.0 * rnd.random() ** 1.6
        for k in range(rnd.randint(1, 4)):
            p = w(x + rnd.uniform(-1.4, 1.4), y + rnd.uniform(-1.4, 1.4))
            if free(p):
                pf.stand(p[0], p[1], pf.gz(*p) + 0.165, 115.0 + rnd.uniform(-50.0, 50.0) + (180.0 if rnd.random() < 0.2 else 0.0))
    for a, b, n in (((-28, -76), (30, -79), 16), ((-24, -88), (26, -102), 14), ((-2, -72), (4, -150), 18), ((28, -96), (-26, -130), 12), ((-20, -118), (30, -112), 10)):
        pts = [w(a[0] + (b[0] - a[0]) * t / 12.0, a[1] + (b[1] - a[1]) * t / 12.0) for t in range(13)]
        pf.walk([(p[0], p[1], pf.gz(*p) + 0.165) for p in pts if free(p)], n, 4.0)


def parvis_and_mansards(mp):
    """The pale stone square before the west front, and the zinc mansard roofs of the blocks round about."""
    from mathutils.geometry import tessellate_polygon
    B, A = math.radians(115.05), (4.03, 3.55)
    w = lambda x, y: (A[0] + x * math.cos(B) + y * math.sin(B), A[1] - x * math.sin(B) + y * math.cos(B))
    bm, vs = bmesh.new(), {}
    for i in range(36):                                        # pale stone paving on one smooth skin; its joints are drawn by the page
        for j in range(63):
            q = [(i + di, j + dj) for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1))]
            pts = [w(-33.0 + 2.0 * k, -196.0 + 2.0 * l) for k, l in q]
            if any(mp.in_water(*p) or mp.in_building(*p) for p in pts):
                continue
            for k, p in zip(q, pts):
                if k not in vs:
                    vs[k] = bm.verts.new((p[0], p[1], pf.gz(*p) + 0.16))
            f = bm.faces.new([vs[k] for k in q])
            f.smooth = True
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
    o = pf.mesh_obj("nd_parvis", bm, [mat("br_paving", (0.50, 0.45, 0.35), 0.95)])
    o["pf_cantilever"] = True
    visitors(mp, w)
    zinc = [mat("br_zinc", (0.17, 0.20, 0.24), 0.6, 0.2), mat("br_zinc2", (0.24, 0.27, 0.30), 0.6, 0.2), mat("br_zinctop", (0.30, 0.32, 0.33), 0.7, 0.1),
            mat("br_pot", (0.36, 0.14, 0.07), 0.9), mat("br_chimney", (0.52, 0.45, 0.33), 0.9), mat("br_dormer", (0.03, 0.04, 0.06), 0.4, 0.1, (1.0, 0.7, 0.35), 0.8)]
    data = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "map", "osm.json")))["buildings"]
    floor = float(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "place.json")))["region"]["floor_m"])
    bm, rnd, count = bmesh.new(), random.Random(5), 0
    for b in data:
        p = [tuple(q) for q in b["p"]]
        if len(p) > 1 and p[0] == p[-1]:
            p = p[:-1]
        cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        lv = b.get("lv") or 0
        if b.get("part") or b.get("h") or b.get("minh") or b.get("roof") or not 4 <= lv <= 8 or len(p) > 60 or math.hypot(cx, cy) > 520 or math.hypot(cx - 4, cy - 3) < 80:
            continue
        if b["k"] not in ("yes", "apartments", "house", "residential", "hotel", "retail", "commercial", "office"):
            continue
        area = sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(p, p[1:] + p[:1])) / 2
        if not 70 < abs(area) < 6000:
            continue
        if area < 0:
            p.reverse()
        n = len(p)

        def inset(d):
            out = []
            for i in range(n):
                a, q, c = V((*p[i - 1], 0)), V((*p[i], 0)), V((*p[(i + 1) % n], 0))
                e0, e1 = (q - a).normalized(), (c - q).normalized()
                n0, n1 = V((-e0.y, e0.x, 0)), V((-e1.y, e1.x, 0))
                m = n0 + n1
                k = m.dot(n0)
                m = m * (d / k) if abs(k) > 0.35 else n0 * d
                out.append(q + m)
            return out
        low = inset(-0.16)
        for depth in (1.5, 0.9, 0.45):
            high = inset(depth)
            if all((high[(i + 1) % n] - high[i]).dot(V((*p[(i + 1) % n], 0)) - V((*p[i], 0))) > 0 for i in range(n) if math.dist(p[i], p[(i + 1) % n]) > 0.3):
                break
        else:
            continue
        z = min(pf.gz(*q) for q in p) + lv * floor + 0.4
        m = rnd.randrange(2)
        for i in range(n):
            j = (i + 1) % n
            face(bm, [(low[i].x, low[i].y, z), (low[j].x, low[j].y, z), (high[j].x, high[j].y, z + 3.0), (high[i].x, high[i].y, z + 3.0)], m)
            d = low[j] - low[i]
            L = d.length
            nrm = V((d.y, -d.x, 0)).normalized()
            for k in range(int(L / 5.0)):                        # dormer windows
                c = low[i] + d * ((k + 0.5) / int(L / 5.0)) - nrm * 0.5
                t = d.normalized()
                q = [c - t * 0.55, c + t * 0.55]
                solid_ = [V((q[0].x, q[0].y, z + 0.7)), V((q[1].x, q[1].y, z + 0.7)), V((q[1].x, q[1].y, z + 2.2)), V((q[0].x, q[0].y, z + 2.2))]
                face(bm, [v + nrm * 0.22 for v in solid_], 5)
                face(bm, [V((v.x, v.y, z + 2.22)) for v in (q[0] + nrm * 0.35, q[1] + nrm * 0.35, q[1] - nrm * 0.6, q[0] - nrm * 0.6)], 1 - m)
        tri = tessellate_polygon([high])
        for t in tri:
            face(bm, [(high[i].x, high[i].y, z + 3.0) for i in t], 2)
        for i in range(0, n, 3):                                 # chimney walls with their red pots
            a, c = high[i], high[(i + 1) % n]
            if (c - a).length < 5:
                continue
            u = a.lerp(c, 0.25 + 0.5 * rnd.random())
            box(bm, u.x - 0.9, u.y - 0.35, u.x + 0.9, u.y + 0.35, z + 2.9, z + 4.4, 4)
            box(bm, u.x - 0.75, u.y - 0.18, u.x + 0.75, u.y + 0.18, z + 4.4, z + 4.8, 3)
        count += 1
    o = pf.mesh_obj("nd_mansards", bm, zinc)
    o["pf_cantilever"] = True
    print("pf: mansard roofs", count)
