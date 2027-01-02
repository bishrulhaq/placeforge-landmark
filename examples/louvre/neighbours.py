"""Round the Louvre: the bridges over the Seine. Stone arches for the Pont Neuf, Pont Royal and Pont du Carrousel,
an iron deck on slim piers for the two footbridges."""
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
    stone = pf.simple_mat("br_stone", (0.46, 0.40, 0.29), 0.9)
    top = pf.simple_mat("br_paving", (0.25, 0.23, 0.20), 0.85)
    under = pf.simple_mat("br_vault", (0.20, 0.17, 0.12), 0.95)
    iron = pf.simple_mat("br_iron", (0.06, 0.07, 0.065), 0.5, 0.5)
    bm = bmesh.new()
    for d in pf.cfg("decks", []) or []:
        pts, hw = d["line"], d["half_width"]
        L = math.dist(pts[0][:2], pts[-1][:2])
        bridge(bm, mp, pts, hw, max(3, int(L / (22 if d.get("foot") else 30))))
    mesh = pf.mesh_obj("bridges", bm, [stone, top, under, iron])
