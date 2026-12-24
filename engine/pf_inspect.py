"""placeforge engine, building identity / geometry inspector (stage A of `pf inspect`).

Runs inside the normal build (pf_scene.py ... inspect=1, nothing is rendered). Every hand-modelled object (landmark bk_*, neighbours nb_*)
is split into loose parts (vertices within 2 cm are one), the parts are grouped into buildings, and each part is checked:

  floating     lowest point more than 5 cm above what is under it and touching nothing (blocking)
  pierce       a part whose volume sits inside another part's volume by more than 0.3 m (blocking when the part is 1.5 m or more across)
  overhang     downward faces with more than 12 m of nothing beneath them (warn; give the object the custom property pf_cantilever, or list
               its group in place.json inspect.cantilever, when it is meant)
  normals      closed parts with inverted volume, or neighbouring faces whose winding disagrees (warn)
  nonmanifold  edges shared by three or more faces (warn);  zeroarea  faces under 1 cm2 (warn)
  zfight       two faces in the same plane, same direction, same place (warn)
  height       modelled top vs mapped / place.json height;  outline  parts more than 2 m outside the mapped outline (warn)

Arguments: out=<dir> (default <project>/renders/inspect), only=a,b (building names, substring), blocks=N (also audit the generated blocks within N m).
Writes <out>/<slug>.json per building and <out>/_summary.json. Pure geometry: no render, no GPU.
"""
import bpy, json, math, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import pf_core as pf
import pf_cams
from pf_core import arg, cfg

SKIP = re.compile(r"^(sky|haze|clouds|sun|cam|trees|street_lamps|life_|p\d_|pf_tmp|bk_jet|lamp$)")
GROUND_LEVEL = re.compile(r"^(roads|rails|grass_hedges|areas|water|sea|shore|islands)$")   # flat at the ground: the ground plane stands for them
XTREE = re.compile(r"^(city|bridges)$")
FOOTPRINT_OBJ = re.compile(r"(tops|shaft)")
# Group names for the objects of one building (first word after nb_ / bk_). Override or extend in place.json: inspect.groups {"souk": {"name": ..., "osm": [...]}}
HINTS = {"souk": ("Souk Al Bahar", ["Souk Al Bahar"]), "address": ("Address Downtown", ["The Address - Downtown Dubai"]),
         "opera": ("Dubai Opera", ["Dubai Opera"]), "mall": ("Dubai Mall", ["The Dubai Mall"]), "zaabeel": ("Zaabeel Garage", ["Zaabeel Parking"]),
         "promenade": ("Promenade", []), "abras": ("Promenade", [])}
SMALL = 1.0            # a floating part smaller than this (a beacon, a bolt) is a warning, not a blocker
LATERAL = 0.2          # a part within this distance of another surface (any side) is held by it, not floating
DOWN = Vector((0, 0, -1))
UP = Vector((0, 0, 1))
SKEW = Vector((0.267, 0.534, 0.802)).normalized()
AXES = [Vector(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "x"


def components(n, a, b):
    """Connected components of n nodes joined by the edges a-b (numpy hooking + pointer jumping)."""
    lab = np.arange(n)
    while True:
        la, lb = lab[a], lab[b]
        m = np.minimum(la, lb)
        new = lab.copy()
        np.minimum.at(new, la, m)
        np.minimum.at(new, lb, m)
        new = new[new]
        while True:
            nn = new[new]
            if (nn == new).all():
                break
            new = nn
        if (new == lab).all():
            return lab
        lab = new


def weld_ids(co):
    q = np.round(co / 0.02).astype(np.int64) + (1 << 20)
    key = (q[:, 0] << 42) | (q[:, 1] << 21) | q[:, 2]
    return np.unique(key, return_inverse=True)[1].reshape(-1)


class Scene:
    """Every visible mesh as world-space numpy arrays, plus part labels for the audited objects."""

    def __init__(self, audited_names):
        dg = bpy.context.evaluated_depsgraph_get()
        self.obj, V, LV, LE, LS, LT, PN, PA, EV = [], [], [], [], [], [], [], [], []
        self.vbase, self.pbase, self.lbase, self.ebase = [0], [0], [0], [0]
        for o in bpy.context.scene.objects:
            if o.type != "MESH" or o.hide_render or SKIP.match(o.name) or (GROUND_LEVEL.match(o.name) and o.name not in audited_names):
                continue
            me = o.evaluated_get(dg).to_mesh()
            nv, npoly, nl, ne = len(me.vertices), len(me.polygons), len(me.loops), len(me.edges)
            if not npoly:
                o.evaluated_get(dg).to_mesh_clear()
                continue
            co = np.empty(nv * 3)
            me.vertices.foreach_get("co", co)
            M = np.array(o.matrix_world)
            co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            lv, le, ls, lt = (np.empty(k, np.int32) for k in (nl, nl, npoly, npoly))
            me.loops.foreach_get("vertex_index", lv)
            me.loops.foreach_get("edge_index", le)
            me.polygons.foreach_get("loop_start", ls)
            me.polygons.foreach_get("loop_total", lt)
            pn, pa, ev = np.empty(npoly * 3), np.empty(npoly), np.empty(ne * 2, np.int32)
            me.polygons.foreach_get("normal", pn)
            me.polygons.foreach_get("area", pa)
            me.edges.foreach_get("vertices", ev)
            M3 = M[:3, :3]
            pn = pn.reshape(-1, 3) @ np.linalg.inv(M3)
            pn /= np.maximum(np.linalg.norm(pn, axis=1, keepdims=True), 1e-12)
            V.append(co)
            LV.append(lv + self.vbase[-1])
            LE.append(le + self.ebase[-1])
            LS.append(ls + self.lbase[-1])
            LT.append(lt)
            PN.append(pn)
            PA.append(pa * abs(np.linalg.det(M3)) ** (2 / 3))
            EV.append(ev.reshape(-1, 2) + self.vbase[-1])
            self.obj.append(o)
            for base, k in zip((self.vbase, self.pbase, self.lbase, self.ebase), (nv, npoly, nl, ne)):
                base.append(base[-1] + k)
            o.evaluated_get(dg).to_mesh_clear()
        cat = np.concatenate
        self.V, self.LV, self.LE, self.LS, self.LT, self.PN, self.PA, self.EV = (cat(x) for x in (V, LV, LE, LS, LT, PN, PA, EV))
        self.P = len(self.LS)
        self.poly_obj = np.repeat(np.arange(len(self.obj)), np.diff(self.pbase))
        self.poly_of_loop = np.repeat(np.arange(self.P), self.LT)
        # centroid per polygon
        lc = self.V[self.LV]
        self.PC = np.stack([np.bincount(self.poly_of_loop, lc[:, k], self.P) for k in range(3)], 1) / self.LT[:, None]

    def poly_verts(self, i):
        return self.LV[self.LS[i]:self.LS[i] + self.LT[i]]

    def tree(self, mask=None):
        """BVH of the masked polygons; also returns the map from the tree's polygon index back to ours."""
        idx = np.arange(self.P) if mask is None else np.nonzero(mask)[0]
        verts = self.V.tolist()
        lv = self.LV.tolist()
        polys = [tuple(lv[s:s + t]) for s, t in zip(self.LS[idx].tolist(), self.LT[idx].tolist())]
        return BVHTree.FromPolygons(verts, polys, all_triangles=False), idx


def is_cantilever(o, group):
    if o.get("pf_cantilever"):
        return True
    return any(c.lower() in group.lower() or c.lower() in o.name.lower() for c in (cfg("inspect.cantilever") or []))


LANDMARK_NAMES = set()     # objects landmark.py made (pf.LANDMARK), whatever their prefix


def group_of(oname, centroid, footprints):
    base = re.sub(r"^(nb|bk)_", "", oname)
    if oname.startswith("bk_") or oname in LANDMARK_NAMES:
        return cfg("name") or "Landmark"
    if FOOTPRINT_OBJ.search(oname):
        best, ba = None, 1e18
        for fp in footprints:
            x0, y0, x1, y1 = fp["bbox"]
            if x0 - 6 <= centroid[0] <= x1 + 6 and y0 - 6 <= centroid[1] <= y1 + 6 and fp["area"] < ba:
                best, ba = fp["name"], fp["area"]
        return best or "Tower tops (unassigned)"
    stem = base.split("_")[0]
    over = cfg("inspect.groups", {}) or {}
    if stem in over:
        return over[stem]["name"]
    if stem in HINTS:
        return HINTS[stem][0]
    return stem.title()


def read_footprints():
    """Named mapped buildings the neighbours script or place.json refers to: {name, osm outlines, height}."""
    names = []
    p = os.path.join(pf.PROJECT, "neighbours.py")
    if os.path.exists(p):
        names += re.findall(r'(?:named|mapped)\(\s*"([^"]+)"', open(p).read())
    names += [n["match"] for n in (cfg("neighbours") or []) if isinstance(n, dict) and n.get("match")]
    osmp = os.path.join(pf.PROJECT, "map", "osm.json")
    osm = json.load(open(osmp))["buildings"] if os.path.exists(osmp) else []
    over_h = {n["match"].lower(): n.get("height_m") for n in (cfg("neighbours") or []) if isinstance(n, dict) and n.get("match") and n.get("height_m")}
    out = {}
    for nm in dict.fromkeys(names):
        polys, hs = [], []
        for b in osm:
            n = (b.get("name_en") or "") + "|" + (b.get("name") or "")
            if nm.lower() in n.lower():
                polys.append([(float(x), float(y)) for x, y in b["p"]])
                hs.append(float(b.get("h") or 0))
        if not polys:
            continue
        pts = [q for pl in polys for q in pl]
        bb = (min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts))
        out[nm] = {"name": nm, "polys": polys, "bbox": bb, "area": (bb[2] - bb[0]) * (bb[3] - bb[1]), "h": max(over_h.get(nm.lower(), 0) or 0, max(hs))}
    return out


def osm_for(group, fps, over):
    """Outlines and height the map has for a building group."""
    stem = next((s for s, (nm, _) in HINTS.items() if nm == group), None)
    keys = (over.get(stem, {}).get("osm") if stem in over else None) or (HINTS[stem][1] if stem in HINTS else [group])
    polys, h = [], 0.0
    for k in keys:
        for nm, f in fps.items():
            if k.lower() == nm.lower() or nm.lower() == group.lower():
                polys += f["polys"]
                h = max(h, f["h"])
    return polys, h


def pip(x, y, poly):
    c = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            c = not c
        j = i
    return c


def seg_d(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / (dx * dx + dy * dy + 1e-12)))
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def outside_dist(x, y, polys):
    """Distance of a point outside every outline (0 when inside one)."""
    best = 1e9
    for pl in polys:
        if pip(x, y, pl):
            return 0.0
        best = min(best, min(seg_d(x, y, pl[i], pl[(i + 1) % len(pl)]) for i in range(len(pl))))
    return best


def cluster(items, link=12.0):
    """Merge issues of one kind on one object that lie within `link` m of each other (stacked floors, repeated struts) into one entry."""
    order = sorted(items, key=lambda i: (i["severity"] != "blocking", i["kind"], -(i.get("depth") or i.get("gap") or i.get("count") or 0)))
    out = []
    for i in order:
        for c in out:
            if c["kind"] == i["kind"] and c["severity"] == i["severity"] and c["object"] == i["object"] and any(math.dist(i["at"], m["at"]) <= link for m in c["_m"]):
                c["_m"].append(i)
                break
        else:
            out.append(dict(i, _m=[i]))
    res = []
    for c in out:
        m = c.pop("_m")
        c["count"] = len(m)
        if len(m) > 1:
            c["parts"] = [x["part"] for x in m[:8]]
            c["extent"] = [[round(min(x["at"][k] for x in m), 1) for k in range(3)], [round(max(x["at"][k] for x in m), 1) for k in range(3)]]
            c["detail"] += "  [+%d similar between %s and %s]" % (len(m) - 1, c["extent"][0], c["extent"][1])
        res.append(c)
    return res


def part_tris(S, p, limit=700):
    """World triangles (flat x,y,z list) of a part, fans of its faces, thinned to `limit`."""
    tris = []
    for i in p["polys"][:: max(1, len(p["polys"]) // limit)]:
        vs = S.poly_verts(i)
        for k in range(1, len(vs) - 1):
            for v in (vs[0], vs[k], vs[k + 1]):
                tris += [round(float(x), 2) for x in S.V[v]]
    return tris


def clear_views(cams, issues, S, parts, T, tidx, pp):
    """Move every camera that sits inside geometry or looks at a wall in front of its nose until it has a clear line of sight to its target
    (out along its own direction, up, or both); a camera that cannot be cleared keeps its place and is flagged no_clear_view. Close-ups also
    carry the triangles of the faulty part (and the part it crosses) so the page can tint them."""
    def inside(pos):
        o, n = Vector(pos), 0
        for _ in range(40):
            loc, nrm, i, dist = T.ray_cast(o, SKEW, 4000.0)
            if loc is None:
                break
            n += 1
            o = loc + SKEW * 0.002
        return n % 2 == 1

    def clear(pos, tgt, close, rh):
        if pos[2] < 1.0 or inside(pos):
            return False
        d = Vector([tgt[k] - pos[k] for k in range(3)])
        L = d.length
        loc, nrm, i, dist = T.ray_cast(Vector(pos), d / L, L)
        if loc is None:
            return True
        margin = 8.0 if close else max(1.5 * rh, 40.0)
        return dist >= 5.0 and dist >= L - margin

    for c in cams:
        close = c["kind"] == "close"
        pos, tgt = c["pos"], c["tgt"]
        if clear(pos, tgt, close, c["rh"]):
            continue
        ux, uy = pos[0] - tgt[0], pos[1] - tgt[1]
        n = math.hypot(ux, uy) or 1.0
        ux, uy = ux / n, uy / n
        low = c["kind"] in ("street", "up")
        scales = (1.0, 1.25, 1.6, 2.1, 3.0) if not c["kind"] == "top" else (1.0,)
        dzs = (0.0, 8.0, 20.0, 45.0, 90.0) if low else (0.0, 25.0, 70.0, 150.0)
        cand = sorted(((s_, dz) for s_ in scales for dz in dzs), key=lambda t: (t[0] - 1.0) * 2 + t[1] / 60.0)
        for s_, dz in cand:
            q = (tgt[0] + ux * n * s_, tgt[1] + uy * n * s_, pos[2] + dz + (0.0 if close else 0.0))
            if close:
                q = (tgt[0] + ux * n * s_, tgt[1] + uy * n * s_, pos[2] + dz * 0.4)
            if clear(q, tgt, close, c["rh"]):
                c["pos"] = [round(v, 2) for v in q]
                c["moved"] = True
                break
        else:
            c["no_clear_view"] = True
        c["pos"] = [round(v, 2) for v in c["pos"]]
        c["tgt"] = [round(v, 2) for v in c["tgt"]]
        if close and c["issue"] is not None:
            pass
    for c in cams:
        c["pos"] = [round(v, 2) for v in c["pos"]]
        c["tgt"] = [round(v, 2) for v in c["tgt"]]
        if c["kind"] == "close" and c["issue"] is not None:
            i = issues[c["issue"]]
            hl = []
            if i.get("pid") is not None and i["pid"] < len(parts):
                hl.append({"color": "#ff00ff", "tris": part_tris(S, parts[i["pid"]])})
            if i.get("other_pid") is not None and i["other_pid"] < len(parts):
                hl.append({"color": "#00e5ff", "tris": part_tris(S, parts[i["other_pid"]], 400)})
            c["hl"] = hl
    return cams


def run(mp=None, audited=None, outdir=None):
    t0 = time.time()
    out = outdir or arg("out") or os.path.join(pf.PROJECT, "renders", "inspect")
    os.makedirs(out, exist_ok=True)
    only = [s.strip().lower() for s in (arg("only") or "").split(",") if s.strip()]
    blocks = float(arg("blocks", 0) or 0)
    audited = audited or {o.name for o in list(getattr(pf, "LANDMARK", [])) + list(getattr(pf, "NEIGHBOURS", [])) if not SKIP.match(o.name)}
    # pf_ground: a modelled ground (terraces cut into a hillside) that parts stand on and are set into, like the city's
    # blocks: it holds them up, but it is not a building part, so walls set into it are not "piercing" it
    grounds = {o.name for o in bpy.data.objects if o.get("pf_ground")}
    audited = audited - grounds - {o.name for o in pf.moving_objects()}      # hands, cloth, water: pf_checks.moving looks at those
    LANDMARK_NAMES.update(o.name for o in getattr(pf, "LANDMARK", []))
    if blocks:
        audited.add("city")
    S = Scene(audited)
    pf.log("inspect: %d objects, %d faces gathered in %.1f s" % (len(S.obj), S.P, time.time() - t0))
    fps = read_footprints()
    over = cfg("inspect.groups", {}) or {}

    # ---- loose parts of the audited objects
    pp = np.full(S.P, -1, np.int64)                 # entity of each polygon: part id (>= 0) or -(object index + 1)
    parts = []
    for oi, o in enumerate(S.obj):
        p0, p1 = S.pbase[oi], S.pbase[oi + 1]
        if o.name not in audited:
            pp[p0:p1] = -(oi + 1)
            continue
        v0, v1 = S.vbase[oi], S.vbase[oi + 1]
        l0, l1 = S.lbase[oi], S.lbase[oi + 1]
        w = weld_ids(S.V[v0:v1])
        nw = int(w.max()) + 1
        lv = S.LV[l0:l1] - v0
        first = np.repeat(w[S.LV[S.LS[p0:p1]] - v0], S.LT[p0:p1])
        comp = components(nw, first, w[lv])
        pc = comp[w[S.LV[S.LS[p0:p1]] - v0]]
        _, pid = np.unique(pc, return_inverse=True)
        pid = pid.reshape(-1)
        base = len(parts)
        pp[p0:p1] = pid + base
        order = np.argsort(pid, kind="stable")
        cuts = np.searchsorted(pid[order], np.arange(pid.max() + 2))
        lp = pid[S.poly_of_loop[l0:l1] - p0]
        lorder = np.argsort(lp, kind="stable")
        lcuts = np.searchsorted(lp[lorder], np.arange(pid.max() + 2))
        for k in range(pid.max() + 1):
            polys = order[cuts[k]:cuts[k + 1]] + p0
            vs = np.unique(S.LV[lorder[lcuts[k]:lcuts[k + 1]] + l0])
            co = S.V[vs]
            lo, hi = co.min(0), co.max(0)
            parts.append({"id": base + k, "oi": oi, "obj": o.name, "polys": polys, "verts": vs, "lo": lo, "hi": hi})
    pf.log("inspect: %d loose parts in %.1f s" % (len(parts), time.time() - t0))
    # name, group
    cnt = {}
    for p in parts:
        c = (p["lo"] + p["hi"]) / 2
        p["group"] = "Mapped blocks" if p["obj"] == "city" else group_of(p["obj"], c, list(fps.values()))
        if p["obj"] == "city" and (math.hypot(c[0], c[1]) > blocks):
            p["group"] = None
        cnt[p["obj"]] = cnt.get(p["obj"], 0) + 1
        p["name"] = "%s#%d" % (p["obj"], cnt[p["obj"]])
        p["size"] = (p["hi"] - p["lo"]).tolist()
    sel = [p for p in parts if p["group"] and (not only or any(s in p["group"].lower() for s in only))]
    sel_ids = {p["id"] for p in sel}
    pf.log("inspect: groups %s" % sorted({p["group"] for p in sel}))

    # ---- trees
    T, tidx = S.tree()
    TA, aidx = S.tree(pp >= 0)
    xmask = np.array([(bool(XTREE.match(S.obj[i].name)) or S.obj[i].name in grounds) and S.obj[i].name not in audited for i in S.poly_obj])
    TX, xidx = S.tree(xmask) if xmask.any() else (None, None)
    pf.log("inspect: trees built, %.1f s" % (time.time() - t0))

    def ent_name(e):
        return parts[e]["name"] if e >= 0 else S.obj[-e - 1].name

    issues = {p["group"]: [] for p in sel}

    def add(p, kind, sev, at, detail, **kw):
        d = {"kind": kind, "severity": sev, "part": p["name"], "object": p["obj"], "pid": p["id"], "at": [round(float(x), 2) for x in at],
             "size": [round(float(x), 2) for x in p["size"]], "detail": detail}
        d.update(kw)
        issues[p["group"]].append(d)

    def cast(origin, d, my, maxn=10):
        """Nearest hit of the ray that is not part `my`: (distance, entity, location) or None."""
        o = Vector(origin)
        tot = 0.0
        for _ in range(maxn):
            loc, nrm, i, dist = T.ray_cast(o, d, 3000.0)
            if loc is None:
                return None
            tot += dist
            e = pp[tidx[i]]
            if e == my:
                o = loc + d * 0.002
                continue
            return tot, e, loc
        return None

    pairs = {}
    for name, A, B, bi in (("aa", TA, TA, aidx), ("ax", TA, TX, xidx)):
        if B is None:
            continue
        for i, j in A.overlap(B):
            ea, eb = int(pp[aidx[i]]), int(pp[bi[j]])
            if ea == eb or (ea not in sel_ids and eb not in sel_ids):
                continue
            k = (min(ea, eb), max(ea, eb)) if name == "aa" else (ea, eb)
            r = pairs.setdefault(k, [set(), np.zeros(3)])
            hit = (i, j) if k == (ea, eb) else (j, i)
            if hit in r[0]:                               # a tree against itself gives each pair both ways round: once is enough for the place
                continue
            r[0].add(hit)
            r[1] += (S.PC[aidx[i]] + S.PC[bi[j]]) / 2
    crossing = {e for k in pairs for e in k if e >= 0}        # a part that crosses another is held by it (or pierces it): not floating

    # ---- floating
    for p in sel:
        if p["lo"][2] < 0.06 or p["obj"] == "city" or p["id"] in crossing:
            continue
        vs = p["verts"]
        co = S.V[vs]
        low = co[co[:, 2] < p["lo"][2] + 0.15]
        samp = low[:: max(1, len(low) // 10)][:12]
        rnd = co[:: max(1, len(co) // 10)][:10]
        ext = [co[np.argmin(co[:, 0])], co[np.argmax(co[:, 0])], co[np.argmin(co[:, 1])], co[np.argmax(co[:, 1])], co[np.argmax(co[:, 2])]]
        touch, gaps, under = False, [], None
        for v in samp:
            h = cast((v[0], v[1], v[2] + 0.02), DOWN, p["id"])
            g = (h[0] - 0.02) if h else 999.0
            gaps.append(g)
            if h and under is None:
                under = ent_name(h[1])
            if g <= 0.05:
                touch = True
        if not touch:
            for v in list(samp[:6]) + ext + list(rnd):         # lateral support: a wall, floor or frame within LATERAL m of any side holds the part
                for d in AXES:
                    h = cast(v, d, p["id"])
                    if h and h[0] <= LATERAL:
                        touch = True
                        break
                if touch:
                    break
        if not touch:                                    # buried in another solid: an odd number of other faces along a ray
            for v in list(samp[:4]) + ext[:2]:
                o, n = Vector(v) + SKEW * 0.01, 0
                for _ in range(40):
                    loc, nrm, i, dist = T.ray_cast(o, SKEW, 3000.0)
                    if loc is None:
                        break
                    if pp[tidx[i]] != p["id"]:
                        n += 1
                    o = loc + SKEW * 0.002
                if n % 2 == 1:
                    touch = True
                    break
        if not touch and min(gaps) > 0.05:
            c = low.mean(0)
            add(p, "floating", "blocking" if max(p["size"]) >= SMALL else "warn", c, "lowest point %.2f m above %s, touches nothing" % (min(gaps), under or "nothing"), gap=round(min(gaps), 2))

    # ---- piercing / intersection
    def tree_of(e):
        if e >= 0:
            m = np.zeros(S.P, bool)
            m[parts[e]["polys"]] = True
            return S.tree(m)[0]
        return TX

    cache = {}

    def inside(Q, v):
        o, n = Vector(v), 0
        for _ in range(40):
            loc, nrm, i, dist = Q.ray_cast(o, SKEW, 3000.0)
            if loc is None:
                break
            n += 1
            o = loc + SKEW * 0.002
        return n % 2 == 1

    def analyse(p, e, near):
        """Part p against entity e: (deepest sink of p into e in m, where, share of p's samples inside e, p has faces outside e that are open to the air)."""
        if e not in cache:
            cache[e] = tree_of(e)
        Q = cache[e]
        if Q is None:
            return 0.0, None, 0.0, False
        co = S.V[p["verts"]]
        pick = np.argsort(np.linalg.norm(co - near, axis=1))[:160] if len(co) > 160 else np.arange(len(co))
        samp = np.concatenate([co[pick], co[:: max(1, len(co) // 120)], co.mean(0, keepdims=True), ((co.mean(0) + near) / 2).reshape(1, 3), near.reshape(1, 3),
                               S.PC[p["polys"]][:: max(1, len(p["polys"]) // 30)]])
        best, where, n_in = 0.0, None, 0
        for v in samp:
            if inside(Q, v):
                n_in += 1
                d = Q.find_nearest(Vector(v))
                if d[0] is not None and d[3] > best:
                    best, where = d[3], v
        vis = False
        for i in p["polys"][:: max(1, len(p["polys"]) // 30)]:         # a face outside e whose front is open to the air for 80 m: seen from outside
            c = S.PC[i]
            if inside(Q, c):
                continue
            n = S.PN[i]
            if T.ray_cast(Vector(c + n * 0.05), Vector(n), 80.0)[0] is None:
                vis = True
                break
        return best, where, n_in / len(samp), vis

    def pieces(p, e):
        """The parts of p that lie outside entity e (more than 30 cm away from it), split into connected pieces.
        Returns (number of distinct sides of e they stick out of, True if a piece sits inside e's bounding box i.e. sticks out of a concave face)."""
        Q = cache[e]
        polys = p["polys"][:8000]
        vs = p["verts"]
        w = weld_ids(S.V[vs])
        loops = np.concatenate([np.arange(S.LS[i], S.LS[i] + S.LT[i]) for i in polys])
        lw = w[np.searchsorted(vs, S.LV[loops])]
        offs = np.concatenate([[0], np.cumsum(S.LT[polys])[:-1]])
        pfw = lw[offs]                                   # welded id of each polygon's first vertex
        first = np.repeat(pfw, S.LT[polys])
        out = np.zeros(len(polys), bool)
        dist = np.zeros(len(polys))
        nrm = np.zeros((len(polys), 3))
        for k, i in enumerate(polys):
            c = Vector(S.PC[i])
            if inside(Q, c):
                continue
            d = Q.find_nearest(c)
            if d[0] is None or d[3] < 0.05:
                continue
            out[k], dist[k], nrm[k] = True, d[3], d[1]
        if not out.any():
            return 0, False
        keep = np.repeat(out, S.LT[polys])
        comp = components(int(w.max()) + 1, first[keep], lw[keep])
        lab = comp[pfw[out]]
        normals, concave = [], False
        bb = (parts[e]["lo"], parts[e]["hi"]) if e >= 0 else None
        for L in np.unique(lab):
            ks = np.nonzero(out)[0][np.asarray(lab) == L]
            if dist[ks].max() < 0.3:
                continue
            j = ks[np.argmin(dist[ks])]
            nvec = nrm[j]
            if not any(float(np.dot(nvec, q)) > 0.5 for q in normals):
                normals.append(nvec)
            if bb is not None:
                c = S.PC[polys[ks]].mean(0)
                if all(bb[0][k_] < c[k_] < bb[1][k_] for k_ in range(3)):
                    concave = True
        return len(normals), concave

    def thin_cross(x, y):
        """Part x runs through the thin part y (a floor plate, a glass sheet): it reaches 30 cm or more past both faces."""
        sz = y["hi"] - y["lo"]
        ax = int(np.argmin(sz))
        if sz[ax] >= 0.6:
            return False
        for k in range(3):
            if k != ax and (x["hi"][k] < y["lo"][k] or x["lo"][k] > y["hi"][k] or (x["hi"][k] - x["lo"][k]) > sz[k] + 0.3):    # a wall bigger than the plate is not run through by it
                return False
        return x["lo"][ax] < y["lo"][ax] - 0.3 and x["hi"][ax] > y["hi"][ax] + 0.3

    pf.log("inspect: %d intersecting part pairs, %.1f s" % (len(pairs), time.time() - t0))
    classes = {}
    for (ea, eb), (pset, acc) in sorted(pairs.items(), key=lambda kv: -len(kv[1][0]))[:500]:
        n = len(pset)
        pa = parts[ea]
        at = acc / max(1, n)
        r1 = analyse(pa, eb, at)
        r2 = analyse(parts[eb], ea, at) if eb >= 0 else (0.0, None, 0.0, False)
        (depth, w, frac, vis), who, other, oid, e_in = (r1, pa, ent_name(eb), eb, eb) if r1[0] >= r2[0] else (r2, parts[eb], pa["name"], ea, ea)
        thin = None
        if eb >= 0:
            for x, y in ((pa, parts[eb]), (parts[eb], pa)):
                if thin_cross(x, y):
                    thin = (x, y)
        if thin:
            who, other, oid = thin[0], thin[1]["name"], thin[1]["id"]
        if who["group"] not in issues:
            who = pa if pa["group"] in issues else parts[eb]
        if who["group"] not in issues:
            continue
        cl = classes.setdefault(who["group"], {"through": 0, "keyed": 0, "hidden": 0, "shallow": 0})
        where = w if w is not None else at
        kw = dict(depth=round(depth, 2), other=other, other_pid=oid if oid >= 0 else None)
        if thin:
            cl["through"] += 1
            add(who, "pierce", "blocking" if max(who["size"]) >= 1.5 else "warn", at, "%s runs through the thin part %s (%d crossing faces)" % (who["name"], other, n), **kw)
        elif depth <= 0.3:                                     # tiers that share a face or nest by under 30 cm
            cl["shallow"] += 1
        elif frac >= 0.98 or not vis:                          # buried in the other part, or only its hidden side is crossed: nothing to see
            cl["hidden"] += 1
            add(who, "buried", "info", where, "%s sits %.2f m inside %s, not visible from outside (%d crossing faces)" % (who["name"], depth, other, n), **kw)
        else:
            sides, concave = pieces(who, e_in)
            if sides >= 2 or concave:                          # enters one face and comes out of another, or sticks out of a concave face
                cl["through"] += 1
                add(who, "pierce", "blocking" if max(who["size"]) >= 1.5 else "warn", where,
                    "%s %s %s (sinks %.2f m, %d crossing faces)" % (who["name"], "passes through" if sides >= 2 else "sticks out of a concave face of", other, depth, n), **kw)
            else:                                              # keyed in at one face and standing out of it: how a balcony, canopy or fin is built
                cl["keyed"] += 1
                add(who, "keyed", "info", where, "%s is keyed %.2f m into %s and stands out of one face (%d crossing faces)" % (who["name"], depth, other, n), **kw)
    pf.log("inspect: piercing checked, %.1f s" % (time.time() - t0))

    # ---- overhangs
    for p in sel:
        if p["obj"] == "city" or p["lo"][2] < 1.0:
            continue
        o = S.obj[p["oi"]]
        if is_cantilever(o, p["group"]):
            continue
        poly = p["polys"]
        dn = poly[(S.PN[poly][:, 2] < -0.7) & (S.PA[poly] > 0.5)]
        if not len(dn):
            continue
        dn = dn[np.argsort(-S.PA[dn])[:40]]
        far_area, at, dmax = 0.0, np.zeros(3), 0.0
        for i in dn:
            c = S.PC[i]
            h2 = cast((c[0], c[1], c[2] + 0.02), DOWN, p["id"])      # something other than this part within 20 cm below: it rests on it
            if h2 and h2[0] - 0.02 <= LATERAL:
                continue
            loc, nrm, k, dist = T.ray_cast(Vector((c[0], c[1], c[2] - 0.03)), DOWN, 3000.0)
            d = (c[2] - 0.03 - loc.z) if loc is not None else c[2]
            if d > 12.0:
                far_area += S.PA[i]
                at += c * S.PA[i]
                dmax = max(dmax, d)
        if far_area >= 25.0:
            add(p, "overhang", "warn", at / far_area, "%.0f m2 of underside has %.0f m of nothing below it (a cantilever? mark pf_cantilever)" % (far_area, dmax), drop=round(dmax, 1))

    # ---- mesh integrity: per part counts from per-edge numpy
    e_count = np.bincount(S.LE, minlength=len(S.EV))
    nxt = np.arange(len(S.LV)) + 1
    nxt[S.LS + S.LT - 1] = S.LS
    ef, et = S.LV, S.LV[nxt]
    # orientation of the two loops on one manifold edge must be opposite
    order = np.argsort(S.LE, kind="stable")
    le_s = S.LE[order]
    pair = np.nonzero((le_s[:-1] == le_s[1:]) & (e_count[le_s[:-1]] == 2))[0]
    a, b = order[pair], order[pair + 1]
    bad_loops = a[(ef[a] == ef[b]) & (et[a] == et[b])]
    nm_loops = np.nonzero(e_count[S.LE] > 2)[0]
    open_loops = np.nonzero(e_count[S.LE] == 1)[0]
    # signed volume of triangle fans
    tri_poly = np.repeat(np.arange(S.P), np.maximum(S.LT - 2, 0))
    tri_k = np.arange(len(tri_poly)) - np.repeat(np.cumsum(np.maximum(S.LT - 2, 0)) - np.maximum(S.LT - 2, 0), np.maximum(S.LT - 2, 0))
    a0 = S.V[S.LV[S.LS[tri_poly]]]
    a1 = S.V[S.LV[S.LS[tri_poly] + tri_k + 1]]
    a2 = S.V[S.LV[S.LS[tri_poly] + tri_k + 2]]
    tri_vol = np.einsum("ij,ij->i", a0, np.cross(a1, a2)) / 6.0
    for p in sel:
        pid = p["id"]
        poly = p["polys"]
        pset = None
        z = poly[S.PA[poly] < 1e-4]
        if len(z):
            add(p, "zeroarea", "warn", S.PC[z].mean(0), "%d face(s) under 1 cm2" % len(z), count=int(len(z)))
        mine = lambda loops: loops[pp[S.poly_of_loop[loops]] == pid] if len(loops) else loops
        nm = mine(nm_loops)
        op = mine(open_loops)
        bd = mine(bad_loops)
        if len(nm):
            add(p, "nonmanifold", "warn", S.PC[S.poly_of_loop[nm]].mean(0), "%d edge side(s) shared by 3+ faces" % len(nm), count=int(len(nm)))
        if len(bd):
            add(p, "normals", "warn", S.PC[S.poly_of_loop[bd]].mean(0), "%d edge(s) where neighbouring faces wind opposite ways (flipped faces)" % (len(bd) // 1), count=int(len(bd)))
        elif not len(op) and not len(nm):
            vol = tri_vol[pp[tri_poly] == pid].sum()
            if vol < -0.01 * max(1.0, float(np.prod(p["size"])) ** 0.5):
                add(p, "normals", "warn", (p["lo"] + p["hi"]) / 2, "closed part has inverted volume (%.1f m3): normals point inwards" % vol, volume=round(float(vol), 1))
        p["open_edges"] = int(len(op))

    # coplanar duplicates
    selp = np.nonzero(np.isin(pp, list(sel_ids)))[0]
    selp = selp[S.PA[selp] > 0.02]
    if len(selp):
        q = np.concatenate([np.round(S.PC[selp] / 0.03), np.round(S.PN[selp] / 0.05)], 1).astype(np.int64)
        _, inv, cn = np.unique(q, axis=0, return_inverse=True, return_counts=True)
        inv = inv.reshape(-1)
        dup = selp[cn[inv] > 1]
        seen = set()
        for i in dup:
            e = int(pp[i])
            if e in seen:
                continue
            seen.add(e)
            mine = dup[pp[dup] == e]
            p = parts[e]
            add(p, "zfight", "warn", S.PC[mine].mean(0), "%d face(s) sit exactly on another face of the same direction (z-fighting)" % len(mine), count=int(len(mine)))

    # ---- height and outline against the map, per group
    result = []
    for g in sorted(issues):
        gp = [p for p in sel if p["group"] == g]
        lo = np.min([p["lo"] for p in gp], 0)
        hi = np.max([p["hi"] for p in gp], 0)
        polys_o, hmap = osm_for(g, fps, over)
        if g == (cfg("name") or ""):
            hmap = float(cfg("landmark.height_m", 0) or 0)
        bb = [float(lo[0]), float(lo[1]), float(lo[2]), float(hi[0]), float(hi[1]), float(hi[2])]
        for pl in polys_o:
            for x, y in pl:
                bb[0], bb[1], bb[3], bb[4] = min(bb[0], x), min(bb[1], y), max(bb[3], x), max(bb[4], y)
        top = float(hi[2])
        if polys_o and g != (cfg("name") or ""):                       # the mapped body under the crown counts toward the building's top
            top = max(top, hmap)
        bb[5] = max(bb[5], top)
        info = {"top_m": round(float(hi[2]), 1), "map_height_m": round(hmap, 1) or None}
        if hmap and not blocks and g not in ("Promenade",) and "unassigned" not in g and (hi[2] < hmap - max(3.0, 0.03 * hmap) or hi[2] > hmap + max(6.0, 0.03 * hmap)):
            cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
            if g == (cfg("name") or "") or hi[2] > hmap:
                issues[g].append({"kind": "height", "severity": "warn", "part": g, "object": "", "at": [round(cx, 1), round(cy, 1), round(float(hi[2]), 1)], "size": [0, 0, 0],
                                  "detail": "modelled top %.1f m vs mapped / place.json %.1f m" % (hi[2], hmap)})
        if polys_o:
            for p in gp:
                if p["obj"] == "city":
                    continue
                co = S.V[p["verts"]]
                co = co[co[:, 2] < 8.0]
                if not len(co):
                    continue
                far = 0.0
                for v in co[:: max(1, len(co) // 60)]:
                    d = outside_dist(v[0], v[1], polys_o)
                    if d > far:
                        far, fv = d, v
                if far > 2.0:
                    add(p, "outline", "warn", fv, "ground-level geometry %.1f m outside the mapped outline" % far, dist=round(far, 1))
        for i in issues[g]:
            i["group"] = g
        raw = issues[g]
        issues[g] = cluster(raw)
        res = {"raw_issue_count": len(raw), "raw": raw, "building": g, "slug": slug(g), "bbox": [round(x, 2) for x in bb], "parts": len(gp), "objects": sorted({p["obj"] for p in gp}), "info": info,
               "issues": sorted(issues[g], key=lambda i: (i["severity"] != "blocking", i["kind"], -i["at"][2]))}
        res["pierce_classes"] = classes.get(g, {"through": 0, "keyed": 0, "hidden": 0, "shallow": 0})
        res["cams"] = clear_views(pf_cams.plan(res["bbox"], res["issues"]), res["issues"], S, parts, T, tidx, pp)
        json.dump(res, open(os.path.join(out, res["slug"] + ".json"), "w"), indent=1)
        result.append(res)
    json.dump({"project": pf.PROJECT, "seconds": round(time.time() - t0, 1), "buildings": [{"building": r["building"], "slug": r["slug"], "parts": r["parts"],
                                                                                            "blocking": sum(i["severity"] == "blocking" for i in r["issues"]), "issues": len(r["issues"])} for r in result]},
              open(os.path.join(out, "_summary.json"), "w"), indent=1)
    nb = sum(i["severity"] == "blocking" for r in result for i in r["issues"])
    pf.log("INSPECT %d building(s), %d issue(s), %d blocking, %.1f s" % (len(result), sum(len(r["issues"]) for r in result), nb, time.time() - t0))


def selftest():
    """A tower with a crown resting on it (clean), a strut 10 cm off its wall (clean), a box floating in the air, a slab driven through the
    tower and a slab ending inside it. Prints SELFTEST OK only if exactly those defects are found and nothing else."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import bmesh

    def box(name, x0, y0, z0, x1, y1, z1):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = ((x0, x1)[v.co.x > 0], (y0, y1)[v.co.y > 0], (z0, z1)[v.co.z > 0])
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o

    box("ground", -500, -500, -1, 500, 500, 0)
    box("bk_tower", -10, -10, 0, 10, 10, 100)
    box("bk_crown", -4, -4, 100, 4, 4, 120)                  # sits on the roof
    box("bk_strut", 10.1, -1, 40, 13, 1, 42)                 # 10 cm off the wall: held by it
    box("bk_float", 60, 0, 30, 65, 5, 35)                    # in the air
    box("bk_slab_through", -30, 14, 50, 30, 18, 52)          # beside the tower, in the air: floats
    box("bk_slab_pierce", -30, -2, 60, 30, 2, 62)            # driven through the tower, 20 m of it inside
    box("bk_slab_end", 0, 20, 70, 6, 24, 72)                 # in the open air: floats
    box("bk_end_inside", 5, -3, 80, 25, 3, 82)               # one end buried in the tower, the other sticking out: keyed in, not a defect
    box("bk_balcony", 8, -3, 30, 13, 3, 30.2)                # a balcony slab keyed 2 m into the wall, 3 m out: how it is built
    box("bk_pillar", 100, -10, 0, 102, -8, 10)               # a floor plate on a pillar ...
    box("bk_plate", 100, -10, 10, 120, 10, 10.3)
    box("bk_blade", 108, -3, 7, 108.3, 3, 15)                # ... and a blade driven through the plate: the Address defect
    names = {o.name for o in bpy.data.objects if o.name.startswith("bk_")}
    pf.LANDMARK = [o for o in bpy.data.objects if o.name in names]
    out = os.path.join(pf.PROJECT, "renders", "inspect", "_selftest")
    run(None, audited=names, outdir=out)
    res = json.load(open(os.path.join(out, _selftest_slug() + ".json")))
    got = {(i["kind"], i["object"]) for i in res["issues"] if i["severity"] == "blocking"}
    want = {("floating", "bk_float"), ("floating", "bk_slab_through"), ("floating", "bk_slab_end"), ("pierce", "bk_slab_pierce"), ("pierce", "bk_blade")}
    keyed = {i["object"] for i in res["issues"] if i["kind"] == "keyed"}
    ok = got == want and {"bk_balcony", "bk_end_inside"} <= keyed
    pf.log("SELFTEST %s: found %s; expected %s; keyed (info) %s" % ("OK" if ok else "FAIL", sorted(got), sorted(want), sorted(keyed)))
    if not ok:
        for i in res["issues"]:
            pf.log("   ", i["severity"], i["kind"], i["part"], i["detail"])


def _selftest_slug():
    return slug(cfg("name") or "Landmark")


if __name__ == "__main__":                     # blender -b --python pf_inspect.py -- project=<dir> selftest=1
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    pf.init(arg("project"))
    selftest()
