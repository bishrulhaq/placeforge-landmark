"""placeforge engine, city: the real neighbourhood from OpenStreetMap (map/osm.json, made by tools/osm_fetch.py)
turned into geometry. Mapped things are drawn as mapped; the generator only fills what the map leaves empty
(unmapped streets inside the radius, and the far ring out to the horizon).

Data (c) OpenStreetMap contributors, ODbL.
"""
import bpy, bmesh, itertools, json, math, os, random
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.geometry import tessellate_polygon
import pf_core as pf
import pf_look as look
from pf_core import cfg

WIDTH = {"motorway": 11.0, "motorway_link": 6.0, "trunk": 9.0, "primary": 8.5, "trunk_link": 6.0, "primary_link": 6.0,
         "secondary": 8.0, "secondary_link": 6.0, "tertiary": 7.5, "tertiary_link": 5.5, "residential": 6.0,
         "living_street": 5.0, "unclassified": 6.0, "service": 4.0, "track": 3.0, "pedestrian": 5.0, "footway": 2.0,
         "cycleway": 2.0, "path": 1.6, "steps": 2.2, "busway": 7.0, "road": 6.0}
FOOT = ("pedestrian", "footway", "path", "steps", "cycleway", "bridleway", "corridor")
SKIP_ROADS = ("proposed", "construction", "razed", "abandoned", "platform", "elevator", "bus_stop", "rest_area", "services", "raceway", "via_ferrata")
BIG = ("motorway", "trunk", "primary", "secondary", "tertiary")
LOW = ("house", "detached", "semidetached_house", "bungalow", "hut", "shed", "garage", "garages", "cabin", "farm_auxiliary",
       "kiosk", "roof", "carport", "greenhouse", "static_caravan", "terrace", "residential")
SHED = ("industrial", "warehouse", "shed", "hangar", "garage", "garages", "manufacture", "barn", "farm_auxiliary", "roof", "carport")
NAMED = {"white": "#f2f2f2", "black": "#1a1a1a", "grey": "#808080", "gray": "#808080", "red": "#a03020", "brown": "#6b4a32",
         "yellow": "#d8c060", "beige": "#d6c8a8", "cream": "#e8dfc8", "green": "#4a7050", "blue": "#4a6890", "orange": "#c87838",
         "pink": "#d8a0a0", "silver": "#b8b8bc", "tan": "#c8a878", "maroon": "#682828", "lightgrey": "#c0c0c0", "darkgrey": "#505050"}


def colour(s):
    """An OSM colour tag (#rrggbb or a name) as linear RGB, or None."""
    if not s:
        return None
    s = NAMED.get(s.strip().lower().replace(" ", "").replace("_", ""), s.strip())
    if s.startswith("#") and len(s) in (4, 7):
        h = s[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        try:
            return tuple(((int(h[i:i + 2], 16) / 255.0) ** 2.2) * 0.85 for i in (0, 2, 4))
        except ValueError:
            return None
    return None


def area(p):
    return pf.signed_area(p)


def centroid(p):
    return sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)


def inside(poly, x, y):
    c = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def obb(p):
    """Smallest rectangle round a footprint: centre x, y, width, depth, angle of the width axis."""
    best = None
    for i in range(len(p)):
        (x0, y0), (x1, y1) = p[i], p[(i + 1) % len(p)]
        if math.hypot(x1 - x0, y1 - y0) < 0.5:
            continue
        a = math.atan2(y1 - y0, x1 - x0)
        c, s = math.cos(a), math.sin(a)
        us = [x * c + y * s for x, y in p]
        vs = [-x * s + y * c for x, y in p]
        w, d = max(us) - min(us), max(vs) - min(vs)
        if best is None or w * d < best[0]:
            u, v = (max(us) + min(us)) / 2, (max(vs) + min(vs)) / 2
            best = (w * d, u * c - v * s, u * s + v * c, w, d, a)
    return best[1:] if best else (*centroid(p), 1.0, 1.0, 0.0)


def length(p):
    return sum(math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]) for i in range(len(p) - 1))


def walk(p, s):
    """Point and heading at distance s along a polyline."""
    for i in range(len(p) - 1):
        (x0, y0), (x1, y1) = p[i], p[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        if s <= L or i == len(p) - 2:
            f = s / max(L, 1e-6)
            return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, math.atan2(y1 - y0, x1 - x0)
        s -= L
    return p[-1][0], p[-1][1], 0.0


def fillet(p, r):
    """A polyline with its corners rounded over r metres: what a ship follows, since it cannot turn on the spot."""
    out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        la, lc = math.dist(a, b), math.dist(b, c)
        d = min(r, la * 0.45, lc * 0.45)
        if d < 1.0:
            out.append(b)
            continue
        s, e = [tuple(b[k] + (q[k] - b[k]) * d / l for k in (0, 1)) for q, l in ((a, la), (c, lc))]
        for i in range(7):
            t = i / 6
            out.append(tuple((1 - t) ** 2 * s[k] + 2 * t * (1 - t) * b[k] + t * t * e[k] for k in (0, 1)))
    return out + [p[-1]] if len(p) > 1 else out


def thin(p, step):
    out = [p[0]]
    for q in p[1:-1]:
        if math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) >= step:
            out.append(q)
    if len(p) > 1:
        out.append(p[-1])
    return out


def dense(p, step):
    """Points along a line, none further apart than step."""
    out = [tuple(p[0][:2])]
    for a, b in zip(p, p[1:]):
        k = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step)))
        out += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(1, k + 1)]
    return out


def chain(items, directed=False):
    """Join ways that meet end to end and share a key (OSM splits one street or one shore into many ways)."""
    items = [dict(i, p=list(i["p"])) for i in items]
    while True:
        ends = {}
        for idx, it in enumerate(items):
            if it is not None:
                for e in (0, -1):
                    ends.setdefault((round(it["p"][e][0], 1), round(it["p"][e][1], 1), it.get("key")), []).append((idx, e))
        done = True
        for lst in ends.values():
            if len(lst) != 2 or lst[0][0] == lst[1][0]:
                continue
            (i, ei), (j, ej) = lst
            a, b = items[i], items[j]
            if a is None or b is None:
                continue
            if directed or a.get("oneway"):
                if ei == 0 and ej == -1:
                    i, j, a, b, ei, ej = j, i, b, a, ej, ei
                elif not (ei == -1 and ej == 0):
                    continue
            pa = a["p"] if ei == -1 else a["p"][::-1]
            pb = b["p"] if ej == 0 else b["p"][::-1]
            a["p"] = pa + pb[1:]
            items[j] = None
            done = False
        if done:
            return [i for i in items if i]


class Grid:
    def __init__(self, cell):
        self.c, self.d = cell, {}

    def add(self, x, y, item):
        self.d.setdefault((int(x // self.c), int(y // self.c)), []).append(item)

    def near(self, x, y):
        i, j = int(x // self.c), int(y // self.c)
        for a in (i - 1, i, i + 1):
            for b in (j - 1, j, j + 1):
                yield from self.d.get((a, b), ())


class Lots:
    """The footprints taken so far, as turned rectangles: a new house may touch one, not run into it."""

    def __init__(self):
        self.g, self.big = Grid(80.0), []

    def add(self, x, y, w, d, rot):
        it = (x, y, w / 2, d / 2, math.cos(rot), math.sin(rot))
        (self.big.append(it) if w * w + d * d > 78.0 ** 2 else self.g.add(x, y, it))

    def hits(self, x, y, w, d, rot, slack=0.15):
        """True when the rectangle overlaps one already there by more than `slack` metres (separating axes)."""
        a, b, c, s = w / 2 - slack, d / 2 - slack, math.cos(rot), math.sin(rot)
        for qx, qy, qa, qb, qc, qs in itertools.chain(self.g.near(x, y), self.big):
            dx, dy = qx - x, qy - y
            if dx * dx + dy * dy > (math.hypot(a, b) + math.hypot(qa, qb)) ** 2:
                continue
            m, n = abs(c * qc + s * qs), abs(c * qs - s * qc)
            if abs(dx * c + dy * s) < a + qa * m + qb * n and abs(dy * c - dx * s) < b + qa * n + qb * m and \
                    abs(dx * qc + dy * qs) < qa + a * m + b * n and abs(dy * qc - dx * qs) < qb + a * n + b * m:
                return True
        return False


class Mask:
    """A raster of yes / no over a square (thousands of wet / dry questions while the city is generated)."""

    def __init__(self, half, cell):
        self.h, self.c = half, cell
        self.n = int(2 * half / cell) + 2
        self.rows = [bytearray(self.n) for _ in range(self.n)]

    def poly(self, p, v=1):
        ys = [q[1] for q in p]
        j0, j1 = max(0, int((min(ys) + self.h) / self.c)), min(self.n - 1, int((max(ys) + self.h) / self.c) + 1)
        n = len(p)
        for j in range(j0, j1 + 1):
            y = -self.h + (j + 0.5) * self.c
            xs = []
            for i in range(n):
                (x0, y0), (x1, y1) = p[i], p[(i + 1) % n]
                if (y0 > y) != (y1 > y):
                    xs.append(x0 + (x1 - x0) * (y - y0) / (y1 - y0))
            xs.sort()
            row = self.rows[j]
            for k in range(0, len(xs) - 1, 2):
                i0 = max(0, int((xs[k] + self.h) / self.c + 0.5))
                i1 = min(self.n, int((xs[k + 1] + self.h) / self.c + 0.5))
                if i1 > i0:
                    row[i0:i1] = bytes([v]) * (i1 - i0)

    def line(self, p, hw):
        r = max(1, int(hw / self.c))
        L, s = length(p), 0.0
        while s <= L:
            x, y, _ = walk(p, s)
            i, j = int((x + self.h) / self.c), int((y + self.h) / self.c)
            i0, i1 = max(0, i - r), min(self.n, i + r + 1)
            if i1 > i0:                                   # an empty or reversed slice assignment would shorten the row
                for b in range(max(0, j - r), min(self.n, j + r + 1)):
                    self.rows[b][i0:i1] = b"\x01" * (i1 - i0)
            s += self.c

    def get(self, x, y):
        i, j = int((x + self.h) / self.c), int((y + self.h) / self.c)
        return 0 <= i < self.n and 0 <= j < self.n and self.rows[j][i]

    def covers(self, x, y):
        return abs(x) <= self.h and abs(y) <= self.h        # the edge counts: the fine ground grid ends exactly on it


def clip_circle(p, R):
    """The parts of a polyline inside the circle of radius R, with exact entry and exit points on it."""
    runs, cur = [], []
    for (x0, y0), (x1, y1) in zip(p, p[1:]):
        dx, dy = x1 - x0, y1 - y0
        a = dx * dx + dy * dy
        if a < 1e-9:
            continue
        b = 2 * (x0 * dx + y0 * dy)
        c = x0 * x0 + y0 * y0 - R * R
        disc = b * b - 4 * a * c
        ts = []
        if disc > 0:
            sq = math.sqrt(disc)
            ts = [t for t in ((-b - sq) / (2 * a), (-b + sq) / (2 * a)) if 0.0 < t < 1.0]
        ins = c <= 0
        if ins and not cur:
            cur = [(x0, y0)]
        for t in ts:
            q = (x0 + dx * t, y0 + dy * t)
            if ins:
                cur.append(q)
                runs.append(cur)
                cur = []
            else:
                cur = [q]
            ins = not ins
        if ins:
            cur.append((x1, y1))
    if len(cur) > 1:
        runs.append(cur)
    return runs


def sea_polygons(coast, R):
    """OpenStreetMap coastlines run with the land on their left. Close each stretch along the circle of radius R on
    its right-hand side: those polygons are the sea. Closed loops inside are islands (returned separately)."""
    ways = chain([{"p": c["p"], "key": 0} for c in coast], directed=True)
    runs, islands = [], []
    for w in ways:
        p = w["p"]
        if p[0] == p[-1] and all(x * x + y * y < R * R for x, y in p):
            islands.append(p[:-1])
            continue
        for r in clip_circle(p, R * 0.985):
            if len(r) >= 2:
                runs.append(r)
    ang = lambda q: math.atan2(q[1], q[0])
    polys, used = [], set()
    for s in range(len(runs)):
        if s in used:
            continue
        poly, i = [], s
        for _ in range(len(runs) + 1):
            used.add(i)
            poly += runs[i]
            a0 = ang(runs[i][-1])
            # clockwise along the circle (sea on the right of the coast) to the next stretch's start
            best, bd = None, 1e9
            for k in range(len(runs)):
                d = (a0 - ang(runs[k][0])) % (2 * math.pi)
                if d < bd and (k == s or k not in used):
                    best, bd = k, d
            n = max(1, int(bd / math.radians(4)))
            rr = R * 0.985
            poly += [(rr * math.cos(a0 - bd * t / n), rr * math.sin(a0 - bd * t / n)) for t in range(1, n)]
            if best == s or best is None:
                break
            i = best
        if len(poly) >= 3:
            polys.append(poly)
    # the pin stands on land. A stretch of coast that stops short inside the circle (a canal bank mapped as coast, a
    # gap in the data) closes round the wrong side, and that "sea" swallows the whole place: drop it.
    # A pin on the water (a bridge's mid span: place.json landmark.on_water true, as pf_checks reads it) is the exception: keep them all.
    if cfg("landmark.on_water", False):
        return polys, islands
    dry = [p for p in polys if not inside(p, 0.0, 0.0)]
    if len(dry) < len(polys):
        pf.log("sea: dropped %d coast polygon(s) that covered the pin (open coast stretch inside the far radius)" % (len(polys) - len(dry)))
    return dry, islands


class Map:
    """The place's map in world metres, with fast lookups."""

    def __init__(self, path):
        d = json.load(open(path))
        self.heights_credit = ((d.get("meta") or {}).get("heights") or {}).get("attribution")      # pf heights: who measured them
        # landmark.clear_rects: [[x0, y0, x1, y1], ...] the landmark's own walled plot (a garden, a court) that landmark.py
        # rebuilds: mapped buildings, parks, ponds, footpaths, trees and benches whose centre lies inside are dropped, and
        # nothing is generated there (kept_out). Empty by default.
        self.keep_rects = [tuple(float(v) for v in r) for r in (cfg("landmark.clear_rects", []) or [])]
        if self.keep_rects:
            inr = lambda x, y: any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in self.keep_rects)
            mid = lambda p: (sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))
            n0 = [len(d[k]) for k in ("buildings", "areas", "water", "trees", "points", "roads")]
            d["buildings"] = [b for b in d["buildings"] if len(b["p"]) < 3 or not inr(*mid(b["p"]))]
            d["areas"] = [a for a in d["areas"] if len(a["p"]) < 3 or not inr(*mid(a["p"]))]
            d["water"] = [w for w in d["water"] if len(w["p"]) < 3 or not inr(*mid(w["p"]))]
            d["trees"] = [t for t in d["trees"] if not inr(t[0], t[1])]
            d["points"] = [p for p in d.get("points", []) if not inr(p["x"], p["y"])]
            d["roads"] = [r for r in d["roads"] if r["k"] not in FOOT or not inr(*mid(r["p"]))]
            n0.append(len(d.get("waterways", [])))
            d["waterways"] = [w for w in d.get("waterways", []) if not inr(*mid(w["p"]))]      # garden channels mapped as lines
            far = d.get("far") or {}
            for k in ("water", "areas", "waterways"):                    # the far ring repeats what lies inside the radius
                if far.get(k):
                    far[k] = [w for w in far[k] if len(w["p"]) < 2 or not inr(*mid(w["p"]))]
            print("clear_rects: dropped buildings %d, areas %d, water %d, trees %d, points %d, footpaths %d, waterways %d" % tuple(
                a - len(d[k]) for a, k in zip(n0, ("buildings", "areas", "water", "trees", "points", "roads", "waterways"))))
        self.meta = d.get("meta", {})
        self.R = float(cfg("radius_m"))
        fr = cfg("far_radius_m")
        self.FR = max(self.R, min(8000.0, max(3000.0, 4 * self.R)) if fr in ("auto", None) else float(fr))
        far = d.get("far") or {}
        self.has_far = bool(far)
        self.far_buildings = far.get("buildings") or []      # mapped buildings beyond the radius: [x, y, w, d, angle, h, levels(, footprint)]
        tp = lambda p: [(float(x), float(y)) for x, y in p]
        self.buildings = []
        for b in d["buildings"]:
            p = tp(b["p"])
            if len(p) < 3 or abs(area(p)) < 4.0:
                continue
            if area(p) < 0:
                p.reverse()
            self.buildings.append(dict(b, p=p))
        self.roads = []
        for i, r in enumerate(d["roads"]):
            if r["k"] in SKIP_ROADS or r.get("tunnel"):
                continue
            foot = r["k"] in FOOT
            w = r["lanes"] * 3.3 if r.get("lanes") and not foot else WIDTH.get(r["k"], 5.0)
            self.roads.append({"p": tp(r["p"]), "k": r["k"], "w": w, "foot": foot, "oneway": bool(r.get("oneway")), "id": len(self.roads),
                               "bridge": bool(r.get("bridge")), "key": (r.get("name") or r["k"], r["k"], bool(r.get("oneway")), w)})
        self.rails = [{"p": tp(r["p"]), "k": r.get("k", "rail"), "service": r.get("service", "main"), "key": r.get("service", "main")}
                      for r in d["rails"] if not r.get("tunnel")]
        self.areas = []
        for a in d["areas"] + [dict(a, far=1) for a in far.get("areas", [])]:
            p = tp(a["p"])
            if len(p) < 3:
                continue
            if area(p) < 0:
                p.reverse()
            xs, ys = [q[0] for q in p], [q[1] for q in p]
            self.areas.append({"p": p, "k": a["k"], "sport": a.get("sport"), "far": a.get("far", 0), "bb": (min(xs), min(ys), max(xs), max(ys))})
        self.garea = Grid(200.0)
        for a in self.areas:
            bb = a["bb"]
            for i in range(int(bb[0] // 200), int(bb[2] // 200) + 1):
                for j in range(int(bb[1] // 200), int(bb[3] // 200) + 1):
                    self.garea.d.setdefault((i, j), []).append(a)
        self.ferries = [tp(f["p"]) for f in d.get("ferries", [])]      # mapped ferry routes: where ferries sail
        self.trees = [tuple(t) for t in d["trees"]]
        self.points = d.get("points", [])
        # water: polygons (lakes, river banks), centre lines (rivers, canals), the sea from the coastline
        seen, self.water, self.water_tags = set(), [], []
        for w in d["water"] + far.get("water", []):
            p = thin(tp(w["p"]), 3.0)
            k = (round(p[0][0]), round(p[0][1]), len(p))
            if len(p) >= 3 and k not in seen and abs(area(p)) > 30:
                seen.add(k)
                self.water.append(p)
                self.water_tags.append((w.get("k") or "water", w.get("name") or ""))
        self.waterways = [{"p": tp(w["p"]), "w": float(w["w"])} for w in (far.get("waterways") or d["waterways"]) if not w.get("tunnel")]
        self.narrow_rivers()
        coast = far.get("coast") or d["coast"]
        self.sea, self.islands = sea_polygons([{"p": thin(tp(c["p"]), 6.0)} for c in coast], self.FR * 1.6 if coast else 1.0) if coast else ([], [])
        E = self.R * 1.15
        self.wet = Mask(E, max(2.0, E / 450.0))
        self.wet_far = Mask(self.FR * 1.1, max(12.0, self.FR / 260.0))
        for mk in (self.wet, self.wet_far):
            for p in self.water + self.sea:
                mk.poly(p)
            for p in self.islands:
                mk.poly(p, 0)
            for w in self.waterways:
                if w["w"] >= mk.c:
                    mk.line(w["p"], w["w"] / 2)
        self.bmask = Mask(E, max(2.0, E / 450.0))
        for b in self.buildings:
            self.bmask.poly(b["p"])
        # lookups
        self.groad, self.grail, self.gbld = Grid(30.0), Grid(30.0), Grid(25.0)
        for r in self.roads:
            hw = r["w"] / 2
            for (x0, y0), (x1, y1) in zip(r["p"], r["p"][1:]):
                L = math.hypot(x1 - x0, y1 - y0)
                a = math.atan2(y1 - y0, x1 - x0)
                for k in range(int(L / 5) + 1):
                    f = min(k * 5 / max(L, 1e-6), 1.0)
                    self.groad.add(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, hw, a, r["foot"], r["id"]))
        for r in self.rails:
            for (x0, y0), (x1, y1) in zip(r["p"], r["p"][1:]):
                L = math.hypot(x1 - x0, y1 - y0)
                for k in range(int(L / 5) + 1):
                    f = min(k * 5 / max(L, 1e-6), 1.0)
                    self.grail.add(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f))
        for b in self.buildings:
            p = b["p"]
            self.gbld.add(*centroid(p), centroid(p))
            for i in range(len(p)):
                (x0, y0), (x1, y1) = p[i], p[(i + 1) % len(p)]
                L = math.hypot(x1 - x0, y1 - y0)
                for k in range(int(L / 4) + 1):
                    f = min(k * 4 / max(L, 1e-6), 1.0)
                    q = (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f)
                    self.gbld.add(*q, q)
        # long drivable streets and running lines: traffic, trains, lamps, pavements
        self.drive = [r for r in chain([r for r in self.roads if not r["foot"] and r["k"] not in ("service", "track")]) if length(r["p"]) > 60]
        self.tracks = sorted(chain([r for r in self.rails if r["service"] == "main" and r["k"] == "rail"]), key=lambda r: -length(r["p"]))
        self.keep_out = []          # (x, y, r): nothing generated here (the landmark's own ground)
        cr = float(cfg("landmark.clear_radius_m", 0) or 0)
        if cr > 0:
            self.keep_out.append((0.0, 0.0, cr))
        self.load_decks()

    # ---- modelled bridge decks (place.json "decks"): what the map has on them goes up there -------------------------
    def load_decks(self):
        self.decks, self.deck_grid, self.deck_lamp_z = [], Grid(30.0), {}
        for k, d in enumerate(cfg("decks", []) or []):
            name = str(d.get("name") or "").lower()
            named = [r for r in self.roads if name and name in str(r["key"][0]).lower()]
            line = [tuple(map(float, q)) for q in (d.get("line") or [])]
            if name and not named:
                pf.check(False, "decks: no mapped way is named %r" % d.get("name"))
            if len(line) >= 2:
                lines, z = [line], None
            elif named and d.get("z") is not None:
                lines, z = [r["p"] for r in named], float(d["z"])
            else:
                pf.check(False, "decks[%d]: give \"line\": [[x, y, z], ...], or \"name\" and \"z\"" % k)
                continue
            self.decks.append({"lines": lines, "z": z, "hw": float(d.get("half_width", 25)), "draw": bool(d.get("draw", False)),
                               "traffic": bool(d.get("traffic", True)), "lamps": bool(d.get("lamps", True))})
        if not self.decks:
            return
        for r in self.roads:
            if r["bridge"]:
                for x, y, *_ in dense(r["p"], 4.0):
                    self.deck_grid.add(x, y, (x, y))

    def deck_under(self, x, y):
        """(deck, its height) where (x, y) lies in a modelled deck's corridor, else None. The corridor does not reach past
        the ends of its line."""
        for d in self.decks:
            best = None
            for line in d["lines"]:
                for i, (a, b) in enumerate(zip(line, line[1:])):
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    u = ((x - a[0]) * dx + (y - a[1]) * dy) / max(dx * dx + dy * dy, 1e-9)
                    if d["z"] is None and ((i == 0 and u < 0) or (i == len(line) - 2 and u > 1)):
                        continue
                    u = max(0.0, min(1.0, u))
                    off = math.hypot(a[0] + u * dx - x, a[1] + u * dy - y)
                    if off <= d["hw"] and (best is None or off < best[0]):
                        best = (off, d["z"] if d["z"] is not None else a[2] + (b[2] - a[2]) * u)
            if best:
                return d, best[1]
        return None

    def deck_at(self, x, y):
        """As deck_under, but only for what belongs up there: a mapped bridge way, or anything over water. A street on
        land that crosses under the deck stays on the ground."""
        if not self.decks:
            return None
        u = self.deck_under(x, y)
        if u and (self.in_water(x, y) or any(math.hypot(x - qx, y - qy) < 4.0 for qx, qy in self.deck_grid.near(x, y))):
            return u
        return None

    def on_deck(self, p, step=6.0):
        """A way cut where it goes on and off the modelled decks: [(deck or None, points, deck heights or None)]. The
        points are the way's own plus more every `step` metres, so heights follow the deck. Short breaks are bridged."""
        pts = [tuple(p[0][:2])]
        for a, b in zip(p, p[1:]):
            n = max(1, int(math.ceil(math.dist(a[:2], b[:2]) / step)))
            pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
        hit = [self.deck_at(*q) for q in pts]
        last = None
        for i, h in enumerate(hit):
            if h:
                if last is not None and 1 < i - last <= int(40 / step) + 1:
                    for j in range(last + 1, i):
                        hit[j] = self.deck_under(*pts[j])
                last = i
        out, i = [], 0
        while i < len(pts):
            d = hit[i][0] if hit[i] else None
            j = i
            while j + 1 < len(pts) and (hit[j + 1][0] if hit[j + 1] else None) is d:
                j += 1
            a, b = (i, min(j + 1, len(pts) - 1)) if d is None else (i, j)
            if d is None and i > 0:
                a = i - 1
            if b > a:
                out.append((d, pts[a:b + 1], None if d is None else [h[1] for h in hit[a:b + 1]]))
            i = j + 1
        return out

    def off_deck(self, p):
        """The parts of a way that are not on a modelled deck (the whole way, untouched, when none is)."""
        if not self.decks:
            return [p]
        cut = self.on_deck(p)
        return [p] if all(d is None for d, _, _ in cut) else [q for d, q, _ in cut if d is None]

    def narrow_rivers(self):
        """A river or canal with no mapped width gets a default one (30 m, 10 m), which floods the quays of a city creek.
        Where streets run beside it, it is as wide as they leave it."""
        import numpy as np
        pts = [(x, y, r["w"] / 2) for r in self.roads if not r["foot"] and not r["bridge"] for x, y, *_ in dense(r["p"], 12.0)]
        if not pts or not cfg("region.fit_rivers", True):
            return
        P, n = np.array(pts, float), 0
        for w in self.waterways:
            if w["w"] not in (30.0, 10.0):
                continue
            q = np.array([(x, y) for x, y, *_ in dense(w["p"], 15.0)], float)
            q = q[np.hypot(q[:, 0], q[:, 1]) < self.R * 1.3]
            if len(q) < 4:
                continue
            gap = np.array([(np.hypot(P[:, 0] - x, P[:, 1] - y) - P[:, 2]).min() for x, y in q])
            beside = gap[(gap > 2.5) & (gap < 40)]              # (nearer: a street crossing it)
            if len(beside) < 0.35 * len(q):
                continue
            fit = max(4.0, 2.0 * (float(np.percentile(beside, 20)) - 2.5))
            if fit < w["w"]:
                w["w"], n = fit, n + 1
        if n:
            pf.log("map: %d river(s) and canal(s) with no mapped width narrowed to fit between their streets" % n)

    def in_water(self, x, y):
        return bool(self.wet.get(x, y) if self.wet.covers(x, y) else self.wet_far.get(x, y))

    def in_building(self, x, y):
        return bool(self.bmask.get(x, y))

    def kept_out(self, x, y, m=0.0):
        return any((x - a) ** 2 + (y - b) ** 2 < (r + m) ** 2 for a, b, r in self.keep_out) or \
            any(r[0] - m <= x <= r[2] + m and r[1] - m <= y <= r[3] + m for r in getattr(self, "keep_rects", ()))

    def road_near(self, x, y, drive_only=False, skip=None):
        """(gap to the road's edge in metres, the road's direction) for the nearest road within about 45 m."""
        best = None
        for qx, qy, hw, a, foot, rid in self.groad.near(x, y):
            if (drive_only and foot) or rid == skip:
                continue
            g = math.hypot(x - qx, y - qy) - hw
            if best is None or g < best[0]:
                best = (g, a)
        return best

    def rail_dist(self, x, y):
        return min((math.hypot(x - qx, y - qy) for qx, qy in self.grail.near(x, y)), default=1e9)

    def bld_dist(self, x, y, reach=25.0):
        """Metres to the nearest mapped building's points. Sure up to 25 m; pass a longer reach to look farther."""
        if reach > 25.0:
            k, c = int(math.ceil(reach / 25.0)), self.gbld.c
            i, j = int(x // c), int(y // c)
            return min((math.hypot(x - qx, y - qy) for a in range(i - k, i + k + 1) for b in range(j - k, j + k + 1)
                        for qx, qy in self.gbld.d.get((a, b), ())), default=1e9)
        return min((math.hypot(x - qx, y - qy) for qx, qy in self.gbld.near(x, y)), default=1e9)

    def in_area(self, x, y):
        for a in self.garea.d.get((int(x // 200), int(y // 200)), ()):
            bb = a["bb"]
            if bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3] and inside(a["p"], x, y):
                return a["k"]
        return None

    def free(self, x, y, m=1.0):
        """Open, dry ground: not water, building, road, railway or the landmark's own plot."""
        if self.in_water(x, y) or self.in_building(x, y) or self.kept_out(x, y, m):
            return False
        r = self.road_near(x, y)
        return not (r and r[0] < m) and self.rail_dist(x, y) > 3.0 + m


# ---------------------------------------------------------------- buildings
class Blocks:
    """Many buildings as one mesh, with face attributes for the buildings material."""

    def __init__(self):
        self.v, self.f, self.col, self.roof, self.glass, self.rnd = [], [], [], [], [], []
        self.params = []          # one row per box, for the web viewer
        self.polys = []           # extruded footprints, for the web viewer
        self.extra = []           # other roof shapes (domes, hall roofs), triangles ready for the web viewer: 9 numbers a corner as its footprints
        self.tops = []            # (x, y, reach, top z) of every building: what a flight path must clear
        self.rider = False        # True while roof equipment, parapets and crowns are added: they are checked to stand on something
        self.sup, self.rid = {}, []
        self.hold = False
        self.dz, self.dz_box = 0.0, None   # terrain: the ground under the current building, and its bounds

    def _ground(self, P, z0):
        """Terrain offset for a box or footprint. A part standing on the ground (z0 about 0) starts a building: its
        walls start at the lowest ground under it. Anything higher (setbacks, crowns, roof gear, parapets) stays on
        the building it belongs to, unless it is outside that building's bounds (a part of another building)."""
        if not pf.TERRAIN:
            return 0.0
        if self.hold:                   # parts of one building drawn piece by piece: all on the same ground
            return self.dz
        cx, cy = sum(q[0] for q in P) / len(P), sum(q[1] for q in P) / len(P)
        bb = self.dz_box
        inb = bb and bb[0] - 1 <= cx <= bb[2] + 1 and bb[1] - 1 <= cy <= bb[3] + 1
        if (z0 < 0.5 and not self.rider) or not inb:
            self.dz = pf.gz_min(P)
            xs, ys = [q[0] for q in P], [q[1] for q in P]
            if not self.rider:              # a building, or a part of one in the air: its riders follow it
                self.dz_box = (min(xs), min(ys), max(xs), max(ys))
        elif not self.rider:                # a part in the air that stays on the building under it: its own riders (a parapet
            xs, ys = [q[0] for q in P], [q[1] for q in P]      # round an overhanging storey) stay with it too
            self.dz_box = (min(bb[0], min(xs)), min(bb[1], min(ys)), max(bb[2], max(xs)), max(bb[3], max(ys)))
        return self.dz

    def _note(self, P, z0, h, flat):
        """Self-check bookkeeping: every flat top is a support; every rider must stand on one at its own base height."""
        cx, cy = sum(q[0] for q in P) / len(P), sum(q[1] for q in P) / len(P)
        if flat:
            xs, ys = [q[0] for q in P], [q[1] for q in P]
            item = (P, z0 + h, 0.0)
            for i in range(int(min(xs) // 60), int(max(xs) // 60) + 1):
                for j in range(int(min(ys) // 60), int(max(ys) // 60) + 1):
                    self.sup.setdefault((i, j), []).append(item)
        if self.rider:
            self.rid.append((P, z0, cx, cy, self.rider))

    def floating(self):
        """(riders whose base is not on the roof below them, riders checked, first few offenders)."""
        bad = []
        for P, z0, cx, cy, lab in self.rid:
            ok = False
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for SP, top, rad in self.sup.get((int(cx // 60) + i, int(cy // 60) + j), ()):
                        if abs(top - z0) <= 0.03 and all(inside(SP, qx, qy) or edge_gap(SP, qx, qy) < 0.5 for qx, qy in P):
                            ok = True
                            break
                    if ok:
                        break
                if ok:
                    break
            if not ok:
                near = sorted({round(t_, 1) for i in (-1, 0, 1) for j in (-1, 0, 1) for SP, t_, _ in self.sup.get((int(cx // 60) + i, int(cy // 60) + j), ()) if inside(SP, cx, cy)})
                bad.append((lab, round(cx), round(cy), round(z0, 1), near[:4], [(round(qx), round(qy)) for qx, qy in P][:2]))
        from collections import Counter
        return len(bad), len(self.rid), dict(Counter(b[0] for b in bad)), bad[:3]

    def face(self, idx, col, roof, glass, rnd):
        self.f.append(idx)
        self.col.append(col)
        self.roof.append(roof)
        self.glass.append(glass)
        self.rnd.append(rnd)

    def box(self, cx, cy, w, d, h, rot, wall, roofc, glass=0.0, rnd=0.5, z0=0.0, pitch=0.0, top=True):
        c, s = math.cos(rot), math.sin(rot)
        P = [(cx + x * c - y * s, cy + x * s + y * c) for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
        z0 = z0 + self._ground(P, z0)
        self.params.append((cx, cy, z0, w, d, h, rot, pitch, 1.0 if top else 0.0, *wall, *roofc, glass, rnd))
        self.tops.append((cx, cy, 0.5 * math.hypot(w, d), z0 + h))
        self._note(P, z0, h, pitch <= 0 and top)
        b = len(self.v)
        self.v += [(x, y, z0) for x, y in P] + [(x, y, z0 + h) for x, y in P]
        for i in range(4):
            j = (i + 1) % 4
            self.face((b + i, b + j, b + 4 + j, b + 4 + i), wall, 0.0, glass, rnd)
        if pitch <= 0:
            if top:
                self.face((b + 4, b + 5, b + 6, b + 7), roofc, 1.0, 0.0, rnd)
            return
        L, D = (w, d) if w >= d else (d, w)                     # hipped roof: ridge along the longer side
        ridge = max(L - D, 0.0) / 2
        r1, r2 = ((-ridge, 0.0), (ridge, 0.0)) if w >= d else ((0.0, -ridge), (0.0, ridge))
        e = len(self.v)
        self.v += [(cx + x * c - y * s, cy + x * s + y * c, z0 + h + pitch * D) for x, y in (r1, r2)]
        t = [b + 4, b + 5, b + 6, b + 7]
        if w >= d:
            quads, tris = ((t[0], t[1], e + 1, e), (t[2], t[3], e, e + 1)), ((t[1], t[2], e + 1), (t[3], t[0], e))
        else:
            quads, tris = ((t[1], t[2], e + 1, e), (t[3], t[0], e, e + 1)), ((t[0], t[1], e), (t[2], t[3], e + 1))
        for q in quads + tris:
            self.face(q, roofc, 1.0, 0.0, rnd)

    def poly(self, pts, h, wall, roofc, glass=0.0, rnd=0.5, z0=0.0):
        """A footprint (counter-clockwise) extruded to a flat roof."""
        z0 = z0 + self._ground(pts, z0)
        mx, my = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
        self.tops.append((mx, my, max(math.hypot(q[0] - mx, q[1] - my) for q in pts), z0 + h))
        self._note(pts, z0, h, True)
        self.polys.append([round(h, 2), round(z0, 2), *[round(c, 3) for c in (*wall, *roofc)], glass, round(rnd, 3),
                           [round(c, 2) for q in pts for c in q]])
        n, b = len(pts), len(self.v)
        self.v += [(x, y, z0) for x, y in pts] + [(x, y, z0 + h) for x, y in pts]
        for i in range(n):
            j = (i + 1) % n
            self.face((b + i, b + j, b + n + j, b + n + i), wall, 0.0, glass, rnd)
        for t in tessellate_polygon([[Vector((x, y, 0.0)) for x, y in pts]]):
            (x0, y0), (x1, y1), (x2, y2) = (pts[k] for k in t)
            if (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) < 0:
                t = t[::-1]
            self.face(tuple(b + n + k for k in t), roofc, 1.0, 0.0, rnd)

    def shell(self, pts, col, rnd=0.5):
        """One flat face of a shaped roof, for Cycles and for the page. pts: (x, y, z) anticlockwise seen from outside,
        z from the building's own ground (self.dz)."""
        P = [(x, y, z + self.dz) for x, y, z in pts]
        b = len(self.v)
        self.v += P
        self.face(tuple(range(b, b + len(P))), col, 1.0, 0.0, rnd)
        for i in range(1, len(P) - 1):
            for q in (P[0], P[i], P[i + 1]):
                self.extra += [*q, *col, 1.0, 0.0, rnd]

    def round_roof(self, ring, cx, cy, profile, col, rnd=0.5):
        """A roof of revolution over a ring of footprint points (anticlockwise). profile: [(share of the ring's radius, height)]
        from the bottom up; a last share of 0 closes it."""
        rows = [[(cx + (x - cx) * s, cy + (y - cy) * s, z) for x, y in ring] for s, z in profile]
        n = len(ring)
        for lo, hi, (s, _) in zip(rows, rows[1:], profile[1:]):
            for i in range(n):
                j = (i + 1) % n
                self.shell([lo[i], lo[j], hi[j], hi[i]] if s > 0 else [lo[i], lo[j], hi[i]], col, rnd)
        self.tops.append((cx, cy, max(math.hypot(x - cx, y - cy) for x, y in ring) * max(s for s, _ in profile), profile[-1][1] + self.dz))

    def build(self, name, mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.update()
        me.attributes.new("col", "FLOAT_COLOR", "FACE").data.foreach_set("color", [x for c in self.col for x in (*c, 1.0)])
        for nm, vals in (("roof", self.roof), ("glass", self.glass), ("rnd", self.rnd)):
            me.attributes.new(nm, "FLOAT", "FACE").data.foreach_set("value", vals)
        if pf.TERRAIN and self.v:                       # the ground under each wall: windows and dirt count from it
            me.attributes.new("gz", "FLOAT", "POINT").data.foreach_set("value", pf.gz_arr([v[0] for v in self.v], [v[1] for v in self.v]))
        me.materials.append(mat)
        return pf.link_obj(bpy.data.objects.new(name, me))


def pick(rng, table):
    r = rng.random() * sum(w for _, w in table)
    for c, w in table:
        r -= w
        if r <= 0:
            return tuple(c)
    return tuple(table[-1][0])


def jitter(rng, c, k=0.08):
    f = 1 + rng.uniform(-k, k)
    return tuple(min(1.0, max(0.0, x * f + rng.uniform(-k, k) * 0.15)) for x in c)


def roof_clutter(B, rng, pts, h, wall, big):
    """What flat roofs carry: a stair room, plant, water tanks where the region uses them."""
    cx, cy = centroid(pts)
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    spots = []
    for _ in range(12):
        x, y = rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))
        x, y = cx + (x - cx) * 0.7, cy + (y - cy) * 0.7
        if inside(pts, x, y) and all(inside(pts, x + dx, y + dy) for dx, dy in ((2.2, 2.2), (-2.2, 2.2), (2.2, -2.2), (-2.2, -2.2))):
            spots.append((x, y))
    rot = rng.uniform(0, math.pi)
    tanks = float(cfg("region.roof_tanks", 0.0))
    ar = abs(area(pts))
    if ar > 2500:                 # a hall, a mall, a depot: rows of plant and skylights, not three boxes on a bare slab
        cell = 16.0 if ar < 20000 else 26.0
        rot = obb(pts)[4]
        nx, ny = int((max(xs) - min(xs)) / cell), int((max(ys) - min(ys)) / cell)
        for i in range(nx):
            for j in range(ny):
                x, y = min(xs) + (i + 0.5 + rng.uniform(-0.2, 0.2)) * cell, min(ys) + (j + 0.5 + rng.uniform(-0.2, 0.2)) * cell
                u = rng.random()
                if u > 0.55 or not inside(pts, x, y) or not all(inside(pts, x + dx, y + dy) for dx, dy in ((5, 5), (-5, 5), (5, -5), (-5, -5))):
                    continue
                if u < 0.14:      # a skylight strip
                    B.box(x, y, rng.uniform(6, 11), 2.2, 0.9, rot, (0.55, 0.57, 0.58), (0.22, 0.30, 0.36), 0.0, 0.01, z0=h)
                elif u < 0.40:    # an air handling unit
                    B.box(x, y, rng.uniform(2.5, 5.5), rng.uniform(1.8, 2.6), rng.uniform(1.4, 2.4), rot, (0.56, 0.57, 0.58), (0.5, 0.5, 0.5), 0.0, 0.01, z0=h)
                else:             # a stair or lift room
                    B.box(x, y, rng.uniform(3.5, 6.0), rng.uniform(3.0, 5.0), rng.uniform(2.6, 3.4), rot, wall, (0.34, 0.34, 0.33), 0.0, 0.01, z0=h)
        return
    for x, y in spots[:(3 if big else 1)]:
        r = rng.random()
        if r < tanks:
            tc = rng.choice(((0.025, 0.025, 0.03), (0.025, 0.025, 0.03), (0.04, 0.12, 0.38), (0.6, 0.6, 0.58)))
            B.box(x, y, 1.3, 1.3, 1.5, rot + 0.7, tc, tc, 0.0, 0.01, z0=h + 0.4)
        elif r < tanks + 0.4 and h > 6:
            B.box(x, y, 3.2, 3.6, 2.8, rot, wall, (0.3, 0.3, 0.28), 0.0, 0.01, z0=h)
        elif big:
            B.box(x, y, 2.4, 1.6, 1.3, rot, (0.55, 0.56, 0.57), (0.5, 0.5, 0.5), 0.0, 0.01, z0=h)


# ---------------------------------------------------------------- roofs: parapets and the equipment a real roof carries
GREY = (0.62, 0.63, 0.64)
COPING = (0.52, 0.51, 0.48)
ROOF_BOXES = [0]          # boxes the roof pass added (the build log reports it: they travel to the web page)


def edge_gap(pts, x, y):
    """Distance from a point to the nearest wall of a footprint."""
    best, n = 1e9, len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
        g = math.hypot(x - (x0 + dx * t), y - (y0 + dy * t))
        if g < best:
            best = g
    return best


def fits(pts, x, y, gap):
    """A spot on the roof at least `gap` metres inside every wall."""
    return inside(pts, x, y) and edge_gap(pts, x, y) >= gap


def parapet(B, pts, h, wall, hgt=1.0, t=0.3, cap=36):
    """A thin coping wall round the roof edge, following the outline (not its bounding box)."""
    q = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - q[-1][0], p[1] - q[-1][1]) >= 1.6:
            q.append(p)
    if len(q) < 3 or len(q) > cap:
        return 0
    B.rider = "parapet"
    cop = (min(1.0, wall[0] * 1.1 + 0.18), min(1.0, wall[1] * 1.1 + 0.18), min(1.0, wall[2] * 1.1 + 0.18))
    for i in range(len(q)):
        (x0, y0), (x1, y1) = q[i], q[(i + 1) % len(q)]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.8:
            continue
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L                       # footprints run counter-clockwise: left is inside
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        e = t * 0.25 + 0.01
        if not all(inside(pts, px, py) or edge_gap(pts, px, py) < 0.5 for px, py in (
                (x0 - ux * e + nx * t, y0 - uy * e + ny * t), (x1 + ux * e + nx * t, y1 + uy * e + ny * t),
                (x0 - ux * e, y0 - uy * e), (x1 + ux * e, y1 + uy * e))):
            continue                                                 # a chord across a concave outline would hang over the edge
        B.box((x0 + x1) / 2 + nx * t / 2, (y0 + y1) / 2 + ny * t / 2, L + t * 0.5, t, hgt, math.atan2(y1 - y0, x1 - x0), cop, COPING, 0.0, 0.01, z0=h)
    B.rider = False
    ROOF_BOXES[0] += len(q)
    return len(q)


def cyl(B, x, y, r, h, z0, col, roofc, seg=10):
    B.poly([(x + r * math.cos(2 * math.pi * k / seg), y + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)], h, col, roofc, 0.0, 0.01, z0=z0)


def roof_gear(B, rng, pts, h, wall, lvl=1, z0=None, pool_ok=True, heli=False):
    """What a Dubai roof carries, sized from real equipment and placed inside the real outline, not on a grid that
    ignores its shape: rows of AC condensers, chillers and cooling towers (big roofs), a lift overrun and a plant room,
    white GRP water tanks (low rise), a rooftop pool and deck (some residential towers), a helipad (a few tall ones),
    and patches of gravel, dark membrane and white coating. lvl 0 = far and cheap (one box), 1 = a building, 2 = the
    top of a tower (sparse). z0 = roof height."""
    B.rider = "gear"
    try:
        _roof_gear(B, rng, pts, h, wall, lvl, z0, pool_ok, heli)
    finally:
        B.rider = False


def _roof_gear(B, rng, pts, h, wall, lvl, z0, pool_ok, heli):
    z = h if z0 is None else z0
    ar = abs(area(pts))
    ox, oy, w, d, rot = obb(pts)
    c, s = math.cos(rot), math.sin(rot)
    W = lambda u, v: (ox + u * c - v * s, oy + u * s + v * c)
    placed = []

    def put(u, v, bw, bd, bh, col, roofc, rz=0.0, rr=0.0, edge=1.0):
        x, y = W(u, v)
        hx, hy = bw / 2 + 0.4, bd / 2 + 0.4
        for sx, sy in ((hx, hy), (-hx, hy), (hx, -hy), (-hx, -hy)):
            qx, qy = W(u + sx, v + sy)
            if not fits(pts, qx, qy, edge):
                return False
        rad = math.hypot(bw, bd) / 2
        if any(math.hypot(x - a, y - b) < rad + r2 for a, b, r2 in placed):
            return False
        placed.append((x, y, rad))
        B.box(x, y, bw, bd, bh, rot + rr, col, roofc, 0.0, 0.01, z0=z + rz)
        ROOF_BOXES[0] += 1
        return True

    if lvl == 0:                                                     # the far ring: one box, found by a few tries
        for _ in range(3):
            u, v = rng.uniform(-0.3, 0.3) * w, rng.uniform(-0.3, 0.3) * d
            k = rng.random()
            if k < 0.45:
                ok = put(u, v, rng.uniform(3.0, 5.0), rng.uniform(2.6, 4.0), rng.uniform(2.4, 3.2), wall, (0.34, 0.34, 0.33), edge=1.5)
            elif k < 0.8:
                ok = put(u, v, rng.uniform(2.6, 5.0), 0.9, 1.15, GREY, (0.25, 0.26, 0.27), edge=1.5)
            else:
                ok = put(u, v, 1.7, 1.7, 2.0, (0.8, 0.8, 0.78), (0.82, 0.82, 0.8), edge=1.5)
            if ok:
                return
        return
    big = ar > 900
    inset = 1.6
    if heli:                                                         # a helipad: pad, painted ring, an H
        for u, v in ((0.0, 0.0), (0.12 * w, 0.0), (-0.12 * w, 0.0), (0.0, 0.12 * d), (0.0, -0.12 * d)):
            x, y = W(u, v)
            if fits(pts, x, y, 12.0):
                cyl(B, x, y, 10.6, 0.14, z, (0.78, 0.78, 0.74), (0.78, 0.78, 0.74), 18)
                cyl(B, x, y, 9.6, 0.2, z, (0.10, 0.14, 0.11), (0.11, 0.15, 0.12), 18)
                for bu, bv, bw_, bd_ in ((-2.0, 0.0, 0.55, 5.2), (2.0, 0.0, 0.55, 5.2), (0.0, 0.0, 4.0, 0.55)):
                    px, py = W(u + bu, v + bv)
                    B.box(px, py, bw_, bd_, 0.24, rot, (0.9, 0.9, 0.88), (0.9, 0.9, 0.88), 0.0, 0.01, z0=z)
                ROOF_BOXES[0] += 3
                placed.append((x, y, 11.0))
                break
    if lvl == 1 and pool_ok and ar > 420 and z > 14 and rng.random() < 0.16:     # a rooftop pool on a deck
        pw, pd = rng.uniform(8.0, 13.0), rng.uniform(3.6, 5.2)
        for _ in range(8):
            u, v = rng.uniform(-0.25, 0.25) * w, rng.uniform(-0.25, 0.25) * d
            if all(fits(pts, *W(u + sx * (pw / 2 + 1.6), v + sy * (pd / 2 + 1.6)), 1.2) for sx in (-1, 1) for sy in (-1, 1)) and \
                    all(math.hypot(W(u, v)[0] - a, W(u, v)[1] - b) > r2 + 8 for a, b, r2 in placed):
                x, y = W(u, v)
                B.box(x, y, pw + 3.2, pd + 3.2, 0.10, rot, (0.55, 0.50, 0.42), (0.62, 0.56, 0.46), 0.0, 0.01, z0=z)
                B.box(x, y, pw, pd, 0.16, rot, (0.03, 0.42, 0.50), (0.02, 0.50, 0.58), 0.0, 0.01, z0=z)
                for k in range(3):                                   # loungers on the deck
                    lx, ly = W(u - pw / 2 + 2.0 + k * 1.6, v + pd / 2 + 1.0)
                    B.box(lx, ly, 0.7, 1.9, 0.35, rot, (0.9, 0.9, 0.88), (0.9, 0.9, 0.88), 0.0, 0.01, z0=z + 0.1)
                ROOF_BOXES[0] += 5
                placed.append((x, y, math.hypot(pw, pd) / 2 + 2.0))
                break
    if lvl == 1 and rng.random() < 0.7:                              # patches of a different roofing: gravel, dark membrane, white coating
        for _ in range(rng.randint(1, 3)):
            pw, pd = rng.uniform(0.2, 0.5) * w, rng.uniform(0.2, 0.5) * d
            u, v = rng.uniform(-0.3, 0.3) * w, rng.uniform(-0.3, 0.3) * d
            if all(fits(pts, *W(u + sx * pw / 2, v + sy * pd / 2), 0.6) for sx in (-1, 1) for sy in (-1, 1)):
                tone = rng.choice(((0.47, 0.44, 0.39), (0.13, 0.13, 0.14), (0.70, 0.70, 0.67), (0.38, 0.30, 0.24)))
                x, y = W(u, v)
                B.box(x, y, pw, pd, 0.05, rot, tone, tone, 0.0, 0.01, z0=z)
                ROOF_BOXES[0] += 1
    sp = (1 if lvl == 2 else 2 if not big else 3)
    for _ in range(sp):                                              # lift overrun / plant room
        k = rng.random()
        for _ in range(4):
            u, v = rng.uniform(-0.32, 0.32) * w, rng.uniform(-0.32, 0.32) * d
            if k < 0.5 and put(u, v, rng.uniform(5.0, 8.0), rng.uniform(3.5, 5.5), rng.uniform(2.8, 3.6), wall, (0.34, 0.34, 0.33), edge=inset):
                break
            if k >= 0.5 and put(u, v, rng.uniform(2.8, 3.6), rng.uniform(2.8, 3.6), rng.uniform(3.2, 4.2), wall, (0.30, 0.30, 0.29), edge=inset):
                break
    if lvl == 1 and z < 22 and rng.random() < 0.55:                  # white GRP water tanks (Dubai low rise uses them)
        for _ in range(4):
            u, v = rng.uniform(-0.35, 0.35) * w, rng.uniform(-0.35, 0.35) * d
            x, y = W(u, v)
            r = rng.uniform(0.9, 1.5)
            if all(fits(pts, *W(u + sx * (r + 0.4), v + sy * (r + 0.4)), inset) for sx in (-1, 1) for sy in (-1, 1)) and \
                    all(math.hypot(x - a, y - b) > r + r2 for a, b, r2 in placed):
                for k in range(rng.choice((1, 2, 2, 3))):
                    tx, ty = W(u + k * (2 * r + 0.5), v)
                    if fits(pts, tx, ty, r + 1.0):
                        cyl(B, tx, ty, r, rng.uniform(1.7, 2.3), z + 0.45, (0.83, 0.84, 0.82), (0.88, 0.88, 0.86))
                        B.box(tx, ty, 2.2 * r, 2.2 * r, 0.45, rot, (0.35, 0.35, 0.34), (0.35, 0.35, 0.34), 0.0, 0.01, z0=z)
                        ROOF_BOXES[0] += 2
                        placed.append((tx, ty, r))
                break
    ac = rng.randint(2, 4) if lvl == 2 else rng.randint(3, 6) if not big else rng.randint(5, 9)
    for row in range(ac // 3 + 1):                                   # condenser rows along a wall, each unit about 1 x 0.7 x 1.1 m
        side = rng.choice((-1, 1))
        v = side * (d / 2 - 1.9 - row * 1.5)
        u0 = rng.uniform(-0.4, 0.2) * w
        n = rng.randint(3, 9) if lvl == 1 else rng.randint(2, 4)
        for k in range(n):
            put(u0 + k * 1.2, v, 1.0, 0.75, rng.uniform(1.0, 1.25), (0.66, 0.67, 0.68), (0.22, 0.23, 0.24), edge=1.2)
    if big and lvl >= 1 and ar > 1200:                               # chillers and a bank of cooling towers
        for _ in range(rng.randint(1, 2)):
            put(rng.uniform(-0.3, 0.3) * w, rng.uniform(-0.3, 0.3) * d, rng.uniform(5.0, 7.0), 2.4, 2.5, GREY, (0.36, 0.37, 0.38), edge=2.0)
        u0, v0 = rng.uniform(-0.3, 0.3) * w, rng.uniform(-0.3, 0.3) * d
        for k in range(rng.randint(2, 4)):
            if put(u0 + k * 4.8, v0, 4.2, 4.2, 4.0, (0.30, 0.38, 0.43), (0.06, 0.07, 0.08), edge=2.0):
                x, y = W(u0 + k * 4.8, v0)
                B.box(x, y, 2.6, 2.6, 0.7, rot, (0.2, 0.2, 0.2), (0.07, 0.07, 0.07), 0.0, 0.01, z0=z + 4.0)
                ROOF_BOXES[0] += 1


def shrink(pts, k):
    cx, cy = centroid(pts)
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]


def tower(B, rng, pts, h, wall, roofc, glass, rnd, z0=0.0, mast=True):
    """A tall building, crown included, to the height h. A footprint pulled straight up to a flat lid is the mark of
    a generated city: real towers step in for a plant floor, carry a screen wall round the cooling towers, a lift
    overrun, a mast. The crown is taken out of h, so a mapped height stays true. False = too small or low for one
    (the caller draws the plain block)."""
    ar = abs(area(pts))
    if h - z0 < 45 or ar < 250 or len(pts) > 40 or cfg("region.tower_tops", True) in (False, 0, "off"):
        return False
    ox, oy, w, d, rot = obb(pts)
    kind = rng.random()
    heli = h - z0 > 120 and ar > 900 and rng.random() < 0.16 and any(fits(pts, ox + u * w, oy + v * d, 12.0) for u, v in ((0, 0), (0.12, 0), (-0.12, 0), (0, 0.12), (0, -0.12)))
    steps = []                                        # (footprint scale, height, colours, glass, rnd)
    if heli:                                          # a helipad crown: flat lid with the pad, set back from the parapet
        kind = 2.0
    elif kind < 0.45:                                   # a stepped crown: one or two set-backs
        steps = [(k, dh, wall, roofc, glass, rnd) for k, dh in ((0.84, rng.uniform(4.0, 9.0)), (0.62, rng.uniform(3.5, 8.0)))[:rng.choice((1, 2, 2))]]
    elif kind < 0.8:                                  # a plant room inside a screen wall (the wall is the body's last floors)
        steps = [(0.5, rng.uniform(2.5, 4.5), (0.42, 0.43, 0.44), (0.36, 0.36, 0.36), 0.0, 0.01)]
    else:                                             # a plain plant room and lift overrun
        steps = [(0.55, rng.uniform(3.5, 6.0), jitter(rng, (0.5, 0.5, 0.5)), (0.36, 0.36, 0.36), 0.0, 0.01)]
    cc = (ox, oy) if inside(pts, ox, oy) else centroid(pts)
    good, prev = [], pts                              # every set-back must lie inside the one below it (a concave footprint would overhang)
    for k, dh, wc, rc, gl, rn in steps:
        poly = None
        for kk in (k, k * 0.75, k * 0.55):
            q = [(cc[0] + (x - cc[0]) * kk, cc[1] + (y - cc[1]) * kk) for x, y in pts]
            if all(inside(prev, x, y) and edge_gap(prev, x, y) >= 0.3 for x, y in q):
                poly = q
                break
        if poly is None:
            break
        good.append((poly, dh, wc, rc, gl, rn))
        prev = poly
    steps = good
    screen = 0.45 <= kind < 0.8 and bool(steps)
    body = h - sum(s_[1] for s_ in steps)
    B.poly(pts, body - z0, wall, roofc, glass, rnd, z0=z0)
    if screen:                                        # the screen wall: a coping 2 to 4 m tall following the outline
        parapet(B, pts, body, wall, hgt=min(steps[0][1], rng.uniform(2.0, 4.0)), t=max(0.5, min(w, d) * 0.03))
    else:
        parapet(B, pts, body, wall, hgt=1.2)
    if heli or not steps:
        roof_gear(B, rng, pts, body, wall, 2, heli=heli)
    z = body
    for i, (poly, dh, wc, rc, gl, rn) in enumerate(steps):
        B.rider = "crown"
        B.poly(poly, dh, wc, rc, gl, rn, z0=z)
        B.rider = False
        z += dh
        if i == len(steps) - 1 and ar > 500:
            roof_gear(B, rng, poly, z, wc, 2)
    top = steps[-1][0] if steps else pts
    if mast and h > 110 and rng.random() < 0.45 and fits(top, cc[0], cc[1], 1.0):   # a mast on the tallest (not when the height is mapped: it would overshoot)
        B.rider = "mast"
        B.box(cc[0], cc[1], 1.2, 1.2, rng.uniform(0.06, 0.16) * h, rng.uniform(0, 1.5), (0.6, 0.6, 0.62), (0.6, 0.6, 0.62), 0.0, 0.01, z0=z)
        B.rider = False
    return True


def lot(B, rng, px, py, w, d, h, rot, wall, roofc, rnd, flat=True):
    """A generated building lot: the main block, often an annex one floor higher or lower, a parapet, roof clutter."""
    c, s_ = math.cos(rot), math.sin(rot)
    FL = float(cfg("region.floor_m", 3.2))
    if rng.random() < 0.4:
        aw, ad = w * rng.uniform(0.4, 0.65), d * rng.uniform(0.5, 0.8)
        ox, oy = rng.choice((-1, 1)) * (w / 2 + aw / 2 - 0.5), rng.uniform(-0.3, 0.3) * d
        B.box(px + ox * c - oy * s_, py + ox * s_ + oy * c, aw, ad, max(FL, h + rng.choice((-FL, -FL, FL))), rot, jitter(rng, wall, 0.12),
              jitter(rng, pick(rng, cfg("region.roofs_flat"))), 0.0, rnd)
    if not flat:
        B.box(px, py, w, d, h, rot, wall, roofc, 0.0, rnd, pitch=0.32)
        return
    B.box(px, py, w, d, h, rot, wall, roofc, 0.0, rnd)
    P = [(px + x * c - y * s_, py + x * s_ + y * c) for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    parapet(B, P, h, wall, hgt=rng.uniform(0.8, 1.1))
    if w * d > 2500:
        roof_clutter(B, rng, P, h, wall, True)
    else:
        roof_gear(B, rng, P, h, wall, 1)


def height_of(b, rng, ar):
    FL = float(cfg("region.floor_m", 3.2))
    if b.get("h"):
        return max(2.5, b["h"])
    if b.get("lv"):
        return max(2.5, b["lv"] * FL + (0.4 if b["lv"] > 1 else 0.0))
    k = b["k"]
    lo, hi = cfg("region.default_floors", [1, 4])
    if k in SHED:
        return rng.uniform(4.5, 9.0) if ar > 150 else rng.uniform(2.6, 4.0)
    if k == "ruins":                       # ancient remains: broken walls a few metres high, not a block of flats
        return rng.uniform(1.5, 6.0)
    if k in LOW:
        return FL * rng.choice((1, 1, 2)) + 0.3
    if k in ("church", "cathedral", "chapel", "mosque", "temple", "synagogue", "shrine"):
        return rng.uniform(9.0, 18.0)
    if k in ("apartments", "dormitory", "hotel", "office", "commercial", "hospital", "university", "civic", "government", "public"):
        return FL * rng.randint(max(2, lo + 1), max(3, hi + 3))
    if ar < 60:
        return FL * 1 + 0.3
    if ar < 250:
        return FL * rng.randint(lo, max(lo, hi - 1))
    return FL * rng.randint(max(1, lo), hi + (1 if ar > 900 else 0))


def neighbour_rule(b, cx, cy, rules):
    """The place.json "neighbours" entry for this mapped building, or None. An entry names a building the way a
    visitor would ("match": part of its name or English name, any case) or points at it ("at": [x, y] inside its
    footprint, or within "r" metres of its centre)."""
    nm = ((b.get("name") or "") + " | " + (b.get("name_en") or "")).lower()
    for r in rules:
        if "part" in r and bool(r["part"]) != bool(b.get("part")):      # "part": true = only a mapped 3D part, false = only an outline
            continue
        m = (r.get("match") or "").lower()
        if m and m in nm:
            return r
        if r.get("at"):
            x, y = r["at"]
            if inside(b["p"], x, y) or math.hypot(cx - x, cy - y) <= float(r.get("r", 0)):
                return r
    return None


ROUND = ("dome", "onion")
HALL = ("hipped-and-gabled", "pagoda")        # the East Asian hall roof (irimoya): deep eaves, upturned corners, a gable over a hipped skirt
TILE = (0.085, 0.09, 0.10)                    # grey roof tile, where the map gives no colour
ONION = ((0.86, 0.0), (1.08, 0.16), (1.12, 0.30), (0.98, 0.46), (0.68, 0.62), (0.34, 0.76), (0.12, 0.88), (0.0, 1.0))


def domed(B, b, p, h, z0, known, wall, col, rnd):
    """roof:shape dome or onion on a round or many-sided footprint: walls up to the dome's foot, then the dome. A part
    that starts on the ground with no height at all is a globe (30 m wide or more) or a half ball; one whose height
    equals its width is a globe. False: the outline is not round enough, draw it as before."""
    ar, per = abs(area(p)), sum(math.dist(a, c) for a, c in zip(p, p[1:] + p[:1]))
    if ar < 3.0 or 4 * math.pi * ar / max(per * per, 1e-9) < 0.72:
        return False
    cx, cy = centroid(p)
    R = math.sqrt(ar / math.pi)
    ring = p if 8 <= len(p) <= 32 else [(cx + R * math.cos(2 * math.pi * k / 24), cy + R * math.sin(2 * math.pi * k / 24)) for k in range(24)]
    FL = float(cfg("region.floor_m", 3.2))
    rise = float(b.get("roofh") or (float(b["rooflv"]) * FL * 0.8 if b.get("rooflv") else R))
    globe = False
    if not known:                       # nothing says how high: a ball on the ground, or a dome of half its width where the part starts in the air
        globe = z0 < 0.5 and 2 * R >= 30 and not b.get("roofh")
        top = z0 + (1.9 * R if globe else rise)
    else:
        top = h if b.get("h") or not b.get("lv") else h + rise      # building:height holds the roof, building:levels does not
        globe = abs((top - z0) - 2 * R) < 0.3 * R
    if globe:
        zc = top - R
        lat0 = math.asin(max(-1.0, min(1.0, (z0 - zc) / R)))
        prof = [(math.cos(a), zc + R * math.sin(a)) for a in (lat0 + (math.pi / 2 - lat0) * k / 14 for k in range(15))]
        prof[-1] = (0.0, top)
        B._ground(ring, z0)
    else:
        rise = min(rise, top - z0)
        foot = top - rise
        if foot - z0 > 0.3:
            B.poly(p, foot - z0, wall, col, 0.0, rnd, z0=z0)
        else:
            B._ground(ring, z0)
        if b.get("roof") == "onion":
            prof = [(s, foot + rise * t) for s, t in ONION]
        else:
            prof = [(math.cos(math.pi / 2 * k / 8), foot + rise * math.sin(math.pi / 2 * k / 8)) for k in range(9)]
        prof[-1] = (0.0, top)
    B.round_roof(ring, cx, cy, prof, col, rnd)
    return True


def hall(B, b, p, h, z0, known, wall, col):
    """A temple or palace hall: plain walls with timber posts, under one hip-and-gable roof (pagoda: one more skirt of
    eaves for every further mapped level). Sizes are shares of the footprint, the proportions of the halls in photographs."""
    ox, oy, w, d, rot = obb(p)
    if d > w:
        w, d, rot = d, w, rot + math.pi / 2
    if d < 4.0 or abs(area(p)) < 0.5 * w * d:
        return False
    FL = float(cfg("region.floor_m", 3.2))
    rise = float(b.get("roofh") or (float(b["rooflv"]) * FL * 0.8 if b.get("rooflv") else 0.34 * d))
    if known:
        rise = min(rise, 0.55 * (h - z0))
        eaves = max(z0 + 2.2, h - rise)
    else:
        eaves = max(z0 + 3.5, min(z0 + 0.3 * d, h))
    c, s = math.cos(rot), math.sin(rot)
    P = lambda u, v, z: (ox + u * c - v * s, oy + u * s + v * c, z)
    dark = tuple(x * 0.35 for x in wall)
    tiers = max(1, min(int(b.get("lv") or 1), 5)) if b.get("roof") == "pagoda" else 1
    step = (eaves - z0) / tiers
    for t in range(tiers):
        f = 0.84 ** t
        L, D, base, top = w * f, d * f, z0 + step * t, z0 + step * (t + 1)
        B.box(ox, oy, L, D, top - base, rot, wall, dark, 0.0, 0.02, z0=base, top=False)
        B.hold = True
        if t == 0 and D >= 8:                     # posts round the hall, one bay every 4 m or so
            for n_, half, along in ((max(3, int(L / 4.2)), D / 2, True), (max(3, int(D / 4.2)), L / 2, False)):
                for i in range(n_ + 1):
                    a = -(L if along else D) / 2 + (L if along else D) * i / n_
                    for side in (-1, 1):
                        u, v = (a, side * (half + 0.12)) if along else (side * (half + 0.12), a)
                        x, y, _ = P(u, v, 0)
                        B.box(x, y, 0.45, 0.45, top - base, rot, dark, dark, 0.0, 0.02, z0=base, top=False)
        over = min(3.2, max(0.6, 0.11 * D))
        A, H = L / 2 + over, D / 2 + over          # half sizes at the eaves
        lift = min(1.6, 0.6 * over)                # the corners swing up
        last = t == tiers - 1
        a = 0.45 * H                               # how far in the lower, hipped part reaches
        z1 = top + 0.32 * rise
        if not last:
            a, z1 = H - 0.84 * D / 2, top + min(0.45 * step, 0.3 * rise)
        eave = [P(u, v, top + (lift if u and v else 0.0) - 0.15) for u, v in ((-A, -H), (0, -H), (A, -H), (A, 0), (A, H), (0, H), (-A, H), (-A, 0))]
        inner = [P(u, v, z1) for u, v in ((-(A - a), -(H - a)), (0, -(H - a)), (A - a, -(H - a)), (A - a, 0), (A - a, H - a), (0, H - a), (-(A - a), H - a), (-(A - a), 0))]
        under = [P(u, v, top - 0.2) for u, v in ((-L / 2, -D / 2), (0, -D / 2), (L / 2, -D / 2), (L / 2, 0), (L / 2, D / 2), (0, D / 2), (-L / 2, D / 2), (-L / 2, 0))]
        for i in range(8):
            j = (i + 1) % 8
            B.shell([eave[i], eave[j], inner[j]], col, 0.3)
            B.shell([eave[i], inner[j], inner[i]], col, 0.3)
            B.shell([eave[j], eave[i], under[i], under[j]], dark, 0.02)
        if not last:
            continue
        G, V = A - a, H - a                        # the gable stands on the inner rectangle
        zr, vm = top + rise, 0.45 * V
        zm = z1 + 0.40 * (zr - z1)
        for sd in (-1, 1):
            v0, v1 = P(-G, sd * V, z1), P(G, sd * V, z1)
            m0, m1 = P(-G, sd * vm, zm), P(G, sd * vm, zm)
            r0, r1 = P(-G, 0, zr), P(G, 0, zr)
            for q in ((v0, v1, m1, m0), (m0, m1, r1, r0)):
                B.shell(list(q) if sd < 0 else list(q[::-1]), col, 0.3)
        for sd in (-1, 1):
            q = [P(sd * G, -V, z1), P(sd * G, V, z1), P(sd * G, vm, zm), P(sd * G, 0, zr), P(sd * G, -vm, zm)]
            B.shell(q if sd > 0 else q[::-1], tuple(x * 0.8 for x in wall), 0.02)
        rw, rh = min(1.4, 0.045 * D), min(1.6, 0.07 * rise + 0.3)          # the heavy ridge
        x, y, _ = P(0, 0, 0)
        B.box(x, y, 2 * G + rw, rw, rh, rot, tuple(q * 0.7 for q in col), tuple(q * 0.7 for q in col), 0.0, 0.02, z0=zr - 0.2)
    B.hold = False
    return True


def columns(mp, B, b, p, z0, h, dz):
    """A raised walkway or link the map draws in the air (min_height 3 to 25 m, long and thin) with nothing mapped under it
    stands on plain columns about 14 m apart: never on a road, a railway, water or a building; a column with no free place
    within a few metres is left out."""
    ox, oy, w, d, rot = obb(p)
    if d > w:
        w, d, rot = d, w, rot + math.pi / 2
    if not 3.0 <= z0 <= 25.0 or h - z0 > 9.0 or w < 10.0 or w < 2.2 * d or abs(area(p)) > 3000.0:
        return 0
    c, s = math.cos(rot), math.sin(rot)
    under = [o["p"] for o in mp.buildings if o is not b and float(o.get("minh", 0.0)) < z0 - 0.5
             and math.hypot(o["p"][0][0] - ox, o["p"][0][1] - oy) < w + 150.0]
    pts = [(ox + u * c, oy + u * s) for u in (w * (k / 12 - 0.5) for k in range(1, 12))]
    if sum(any(inside(q, x, y) for q in under) for x, y in pts) > 0.3 * len(pts):
        return 0                        # it rests on what is below it
    spans = max(1, round((w - 2.0) / 14.0))
    n = 0
    for i in range(spans + 1):
        u0 = -(w / 2 - 1.0) + (w - 2.0) * i / spans
        for v0 in ((-(d / 2 - 0.6), d / 2 - 0.6) if d > 8.0 else (0.0,)):
            for du, dv in [(0, 0)] + [(a * k, 0) for k in (1.5, 3.0, 4.5) for a in (1, -1)] + [(a * k, e) for k in (0, 3.0) for a in (1,) for e in (-d / 3, d / 3)]:
                u, v = u0 + du, v0 + dv
                x, y = ox + u * c - v * s, oy + u * s + v * c
                road = mp.road_near(x, y, drive_only=True)
                if abs(u) <= w / 2 and (inside(p, x, y) or edge_gap(p, x, y) < 0.5) and not mp.in_water(x, y) and (road is None or road[0] > 0.6) \
                        and mp.rail_dist(x, y) > 2.5 and not any(inside(q, x, y) for q in under):
                    ht = dz + z0 - (pf.gz(x, y) if pf.TERRAIN else 0.0)
                    if ht > 1.0:
                        B.box(x, y, 0.6, 0.6, ht, rot, (0.40, 0.39, 0.37), (0.40, 0.39, 0.37), 0.0, 0.02, top=False)
                        n += 1
                    break
    return n


def covered(blds):
    """Mapped buildings that need no drawing because another one stands on the same walls: the same outline mapped twice, or a
    part wholly inside a bigger one from foot to top. Drawn, their walls coincide and flicker between two colours
    (region.hide_covered). Returns the ids of the ones to leave out; a named building wins over its nameless copy."""
    FL = float(cfg("region.floor_m", 3.2))
    top = [float(b["h"]) if b.get("h") else (float(b["lv"]) * FL + 0.4 if b.get("lv") else None) for b in blds]
    foot = [float(b.get("minh") or 0.0) for b in blds]
    box = [(min(q[0] for q in b["p"]), min(q[1] for q in b["p"]), max(q[0] for q in b["p"]), max(q[1] for q in b["p"])) for b in blds]
    ar, out = [abs(area(b["p"])) for b in blds], set()

    def hidden(a, b):
        if a in out or b in out or ar[a] > ar[b] * 1.02 or any(box[a][k] < box[b][k] - 0.3 for k in (0, 1)) or any(box[a][k] > box[b][k] + 0.3 for k in (2, 3)):
            return False
        same = ar[a] > ar[b] * 0.98
        if top[b] is None and not (same and top[a] is None):
            return False
        if top[a] is None:
            if foot[b] > 0.1 or (blds[a].get("name") and not blds[b].get("name")) or (same and top[b] is None and foot[a] != foot[b]):
                return False
        else:
            flat = (blds[b].get("roof") or "flat") == "flat"
            if foot[a] < foot[b] - 0.1 or top[a] > top[b] - (0.0 if flat else float(blds[b].get("roofh") or 0.3 * (top[b] - foot[b]))) + 0.1:
                return False
        p = blds[b]["p"]
        return all(inside(p, q[0], q[1]) or edge_gap(p, q[0], q[1]) < 0.3 for q in blds[a]["p"])

    order = sorted(range(len(blds)), key=lambda i: box[i][0])
    for n, i in enumerate(order):
        for j in order[n + 1:]:
            if box[j][0] > box[i][2]:
                break
            if box[j][1] > box[i][3] or box[j][3] < box[i][1]:
                continue
            if hidden(i, j):
                out.add(i)
            elif hidden(j, i):
                out.add(j)
    return {id(blds[i]) for i in out}


def osm_buildings(mp, B, rng):
    """Every mapped footprint, at its mapped height where the map knows it, in the region's colours otherwise.
    place.json "neighbours" overrides single buildings: height_m, walls, roof (linear RGB), glass (0 or 1), or
    drop (true: neighbours.py models it by hand)."""
    rules = cfg("neighbours", []) or []
    used = set()
    walls, flat, pitched = cfg("region.walls"), cfg("region.roofs_flat"), cfg("region.roofs_pitched")
    share, gshare = float(cfg("region.pitched_share", 0.35)), float(cfg("region.glass_share", 0.5))
    tall_walls, big_walls, plain = cfg("region.walls_tall", None), cfg("region.walls_big", None), set(cfg("region.plain_kinds", None) or ())
    names = [n.lower() for n in cfg("landmark.remove_names", [])]
    skip = set()
    if cfg("region.hide_covered", False):
        skip = covered([b for b in mp.buildings if not mp.kept_out(*centroid(b["p"])) and not (rules and (neighbour_rule(b, *centroid(b["p"]), rules) or {}).get("drop"))])
        pf.log("buildings: %d left out, they stand on the walls of another" % len(skip))
    n = 0
    for b in mp.buildings:
        if id(b) in skip:
            continue
        p = b["p"]
        cx, cy = centroid(p)
        if mp.kept_out(cx, cy) or (mp.keep_out and inside(p, 0.0, 0.0)) or (b.get("name", "").lower() in names and names):
            continue
        r = random.Random(int(cx * 7.31 + cy * 13.7) & 0xffffff)
        ar = abs(area(p))
        nb = neighbour_rule(b, cx, cy, rules) if rules else None
        if nb is not None:
            used.add(id(nb))
            if nb.get("drop"):
                continue
        h = height_of(b, r, ar)
        if nb and nb.get("height_m") and not b.get("part"):
            h = float(nb["height_m"])
        z0 = min(float(b.get("minh", 0.0)), h - 1.0)
        by_mat = (cfg("region.mat_walls", None) or {}).get(str(b.get("mat") or "").lower())      # brick, stone ... as tagged, when no colour is
        wall = colour(b.get("col")) or jitter(r, pick(r, by_mat or (tall_walls if tall_walls and h > 28.0 else big_walls if big_walls and ar > 700.0 else walls)))
        rnd = r.uniform(0.06, 1.0)
        if b["k"] in SHED:
            rnd = 0.02
            wall = jitter(r, r.choice(((0.45, 0.47, 0.48), (0.36, 0.40, 0.44), (0.50, 0.46, 0.38), (0.30, 0.36, 0.40))))
        elif b["k"] in plain or (b.get("col") and str(b["col"]).lower() in plain):                  # castle and city walls: bare masonry, no rows of windows
            rnd = 0.04
        elif b["k"] == "ruins":                # no windows; old brick, tufa and travertine
            rnd = 0.02
            wall = jitter(r, r.choice(((0.40, 0.20, 0.12), (0.46, 0.33, 0.22), (0.55, 0.46, 0.34))))
        glass = 1.0 if (h > 38 and r.random() < gshare) or b.get("mat") == "glass" else 0.0
        if nb:
            if nb.get("walls"):
                wall = tuple(nb["walls"])
            if "glass" in nb:
                glass = float(nb["glass"])
            if nb.get("roof"):
                b = dict(b, roofcol=None, _roof=tuple(nb["roof"]))
        ox, oy, w, d, rot = obb(p)
        shape = b.get("roof")
        known = bool(b.get("h") or b.get("lv") or (nb and nb.get("height_m")))
        if shape in ROUND:
            col = b.get("_roof") or colour(b.get("roofcol")) or colour(b.get("col")) or (0.45, 0.50, 0.56)
            if domed(B, b, p, h, z0, known, wall, col, rnd):
                n += 1
                continue
        elif shape in HALL and b["k"] not in SHED:
            if hall(B, b, p, h, max(0.0, z0), known, wall, b.get("_roof") or colour(b.get("roofcol")) or TILE):
                n += 1
                continue
        mapped_pitch = shape in ("gabled", "hipped", "pyramidal", "half-hipped", "gambrel", "mansard", "saltbox", "hipped-and-gabled")
        # a roof the map states is pitched is drawn pitched on a rougher outline too; a guessed one only on a clean rectangle
        boxy = ar / max(w * d, 1e-6) > (0.72 if mapped_pitch else 0.84) and len(p) <= (12 if mapped_pitch else 8)
        want_pitch = mapped_pitch or \
            (shape is None and b["k"] not in SHED and b["k"] != "ruins" and h < 11 and ar < 380 and r.random() < share)
        if want_pitch and boxy and z0 == 0:
            D = max(min(w, d), 0.5)
            rise = (0.3 if D < 14 else 0.18) * D
            if b.get("roofh"):                 # roof:height, as mapped
                rise = float(b["roofh"])
            elif b.get("rooflv"):
                rise = float(b["rooflv"]) * float(cfg("region.floor_m", 3.2)) * 0.8
            eaves = h
            if b.get("h") and not (nb and nb.get("height_m")):
                # a known height is the building's, roof included: a tagged one is the ridge, a measured one (pf heights:
                # the median of the survey's points on the roof) the roof's middle. The walls stop below it.
                rise = min(rise, 0.6 * h)
                eaves = max(2.2, h - rise * (0.5 if b.get("hsrc") else 1.0))
            B.box(ox, oy, w, d, eaves, rot, wall, b.get("_roof") or colour(b.get("roofcol")) or jitter(r, pick(r, pitched)), 0.0, rnd, pitch=rise / D)
        else:
            roofc = b.get("_roof") or colour(b.get("roofcol")) or jitter(r, pick(r, flat))
            if b["k"] in SHED:
                roofc = jitter(r, r.choice(((0.42, 0.44, 0.45), (0.30, 0.32, 0.34), (0.36, 0.22, 0.16))))
            if b["k"] == "ruins":
                roofc = tuple(c * 0.85 for c in wall)
            mapped_h = bool(b.get("h") or (nb and nb.get("height_m")))
            towered = False
            if not (b.get("part") or (nb and nb.get("plain")) or b["k"] == "ruins"):
                towered = tower(B, r, p, h, wall, roofc, glass, rnd, z0=z0, mast=not mapped_h)
            if not towered:
                B.poly(p, h - z0, wall, roofc, glass, rnd, z0=z0)
                if z0 >= 3.0:
                    columns(mp, B, b, p, z0, h, B.dz)
                if not (b.get("part") or (nb and nb.get("plain")) or b["k"] == "ruins"):
                    if not (b["k"] in SHED and ar < 120):
                        parapet(B, p, h, wall, hgt=1.2 if h > 12 else 0.9)
                    if ar > 2500:
                        roof_clutter(B, r, p, h, wall, True)
                    elif ar > 40:
                        roof_gear(B, r, p, h, wall, 1)
        n += 1
    for nb in rules:
        if id(nb) not in used:
            pf.log("neighbours: no mapped building matches", nb.get("match") or nb.get("at"), "(see: pf neighbours)")
            pf.check(False, "neighbours: no mapped building matches %r (see: pf neighbours)" % (nb.get("match") or nb.get("at")))
    return n


def infill(mp, B, trees, rng):
    """Streets the map shows without buildings (thinly mapped regions): lots along both sides, aligned to the street.
    A mapped building within 30 m switches it off for that spot, so well-mapped places are left exactly as mapped."""
    dens = cfg("infill.density", "auto")
    if dens in (0, "0", False, None):
        return 0
    dens = 0.75 if dens == "auto" else float(dens)
    lo, hi = cfg("infill.lot_m", [9, 16])
    flo, fhi = cfg("infill.floors", [1, 3])
    kinds, (g0, g1), (b0, b1) = cfg("infill.roads", None), cfg("infill.gap_m", [1.0, 5.0]), cfg("infill.setback_m", [2.5, 5.0])
    drops = [tuple(map(float, q)) for q in (cfg("infill.drop", []) or [])]      # [x, y, r]: no generated house here
    near = float(cfg("infill.clear_m", 30.0))      # this close to a mapped building nothing is invented
    reach = near if near > 30.0 else 25.0          # (the default keeps its old reach, so finished places do not change)
    tight, taken = g0 < 1.0, Lots()                # a gap under a metre: houses wall to wall, as in an old town
    mp.lots = taken
    FL = float(cfg("region.floor_m", 3.2))
    walls, flat, pitched = cfg("region.walls"), cfg("region.roofs_flat"), cfg("region.roofs_pitched")
    share = float(cfg("region.pitched_share", 0.35))
    placed = Grid(20.0)
    n = 0
    for r in mp.roads:
        if (r["k"] not in kinds) if kinds else (r["foot"] or r["k"] in ("motorway", "motorway_link", "trunk_link", "track")):
            continue
        L, s = length(r["p"]), rng.uniform(4, 10)
        while s < L - 4:
            w, d = rng.uniform(lo, hi), rng.uniform(lo, hi)
            x, y, a = walk(r["p"], s + w / 2 if tight else s)
            s += max(w + rng.uniform(g0, g1), 1.0)
            for side in (1, -1):
                if rng.random() > dens:
                    continue
                off = r["w"] / 2 + rng.uniform(b0, b1) + d / 2
                px, py = x - math.sin(a) * off * side, y + math.cos(a) * off * side
                if any(math.hypot(px - qx, py - qy) < qr for qx, qy, qr in drops):
                    continue
                if px * px + py * py > mp.R ** 2 or mp.bld_dist(px, py, reach) < near or not mp.free(px, py, 2.0):
                    continue
                if mp.in_area(px, py) in ("park", "grass", "forest", "pitch", "parking", "railyard", "sand", "scrub", "plaza", "farm", "pool", "wetland", "construction"):
                    continue
                corners = [(px + cx * math.cos(a) - cy * math.sin(a), py + cx * math.sin(a) + cy * math.cos(a))
                           for cx, cy in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
                if any(not mp.free(cx, cy, 0.5) for cx, cy in corners):
                    continue
                if taken.hits(px, py, w, d, a) if tight else any(math.hypot(px - qx, py - qy) < (max(w, d) + qs) * 0.62 for qx, qy, qs in placed.near(px, py)):
                    continue
                placed.add(px, py, (px, py, max(w, d)))
                taken.add(px, py, w, d, a)
                tile = rng.random() < share
                lot(B, rng, px, py, w, d, FL * rng.randint(flo, fhi) + 0.3, a, jitter(rng, pick(rng, walls)),
                    jitter(rng, pick(rng, pitched if tile else flat)), rng.uniform(0.06, 1.0), flat=not tile)
                n += 1
                if rng.random() < 0.3 * float(cfg("region.tree_density", 1.0)):
                    tx, ty = px - math.sin(a) * (d / 2 + 3) * side, py + math.cos(a) * (d / 2 + 3) * side
                    if mp.free(tx, ty, 1.0):
                        trees.append(tree_at(rng, tx, ty))
    return n


def far_fill(mp, B, FL, walls, flat):
    """`far.fill`: plain houses in rows on the far ring's mapped residential land, where the map has the quarter but not its houses.
    `far.fill.areas` adds outlines of built-up land the map leaves blank. Nothing is put on other land, on a mapped building, in a `far.drop` disc or on water."""
    F = cfg("far.fill", None)
    if not F:
        return 0
    F = F if isinstance(F, dict) else {}
    lo, hi = F.get("floors", cfg("region.default_floors", [1, 4]))
    polys = [a["p"] for a in mp.areas if a["far"] and a["k"] == "residential"] + [[tuple(map(float, q)) for q in p] for p in F.get("areas", [])]
    taken, cap, n = getattr(mp, "lots", None) or Lots(), int(F.get("max", 14000)), 0
    drops = [tuple(map(float, q)) for q in (cfg("far.drop", []) or [])]
    for fb in mp.far_buildings:
        taken.add(fb[0], fb[1], fb[2] + 3.0, fb[3] + 3.0, fb[4])                   # a mapped building and a little air
    BL, todo = 260.0, []                                                           # quarters: one street direction each
    for p in polys:
        x0, x1, y0, y1 = min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p)
        for i in range(int(x0 // BL), int(x1 // BL) + 1):
            for j in range(int(y0 // BL), int(y1 // BL) + 1):
                todo.append((math.hypot((i + 0.5) * BL, (j + 0.5) * BL), i, j, p))
    for r0, i, j, p in sorted(todo, key=lambda t: t[:3]):
        if r0 > mp.FR or n >= cap:
            break
        q = random.Random(i * 7919 + j * 104729)
        ang = q.uniform(-0.25, 0.25) + q.choice((0.0, 0.5))
        c, s_, k = math.cos(ang), math.sin(ang), 1.0 + 1.6 * max(0.0, r0 - mp.R) / max(mp.FR - mp.R, 1.0)      # coarser houses with distance
        v, row = -BL * 0.72, 0
        while v < BL * 0.72:
            u = -BL * 0.72
            while u < BL * 0.72 and n < cap:
                w, d = k * q.uniform(11, 18), k * q.uniform(11, 14)
                x, y = (i + 0.5) * BL + (u + w / 2) * c - v * s_, (j + 0.5) * BL + (u + w / 2) * s_ + v * c
                u += w + (0.0 if q.random() < 0.8 else k * q.uniform(4, 9))
                if int(x // BL) != i or int(y // BL) != j or math.hypot(x, y) > mp.FR or math.hypot(x, y) < mp.R * 1.01 or not inside(p, x, y):
                    continue
                if mp.in_area(x, y) not in (None, "residential", "commercial") or not mp.free(x, y, 6.0 * k) or q.random() < 0.06:
                    continue
                if any((x - a) ** 2 + (y - b) ** 2 < e * e for a, b, e in drops) or taken.hits(x, y, w, d, ang):
                    continue
                taken.add(x, y, w, d, ang)
                B.box(x, y, w, d, FL * q.randint(lo, hi) + 0.3, ang, jitter(q, pick(q, walls)), jitter(q, pick(q, flat)), 0.0, q.uniform(0.06, 1.0))
                n += 1
            v += k * (14.5 if row % 2 == 0 else 22.0)                              # back to back, then a street
            row += 1
    pf.log("far fill: %d plain houses on mapped residential land%s" % (n, " (capped by far.fill.max)" if n >= cap else ""))
    return n


def far_city(mp, B, trees, rng):
    """Beyond the detailed radius, out to far_radius_m: blocks and tree clumps thinning with distance, kept off the
    water, shaped by the far ring's land use where the map has it. This is what the horizon is made of."""
    urban, tk = float(cfg("far.urban", 0.65)), float(cfg("far.trees", 0.5)) * float(cfg("region.tree_density", 1.0))
    if mp.FR <= mp.R * 1.05 or urban <= 0:
        return 0
    FL = float(cfg("region.floor_m", 3.2))
    walls, flat, pitched = cfg("region.walls"), cfg("region.roofs_flat"), cfg("region.roofs_pitched")
    share = float(cfg("region.pitched_share", 0.35))
    lo, hi = cfg("region.default_floors", [1, 4])
    use_lu = mp.has_far and any(a["far"] and a["k"] in ("residential", "commercial", "industrial") for a in mp.areas)
    n = 0
    budget = [int(cfg("far.roof_boxes", 48000))]

    def far_roof(B, r, P, h, wallc, d2, ar):
        """A parapet on the near far-ring roofs and one box of equipment: cheap, and capped by far.roof_boxes."""
        if budget[0] <= 0 or ar < 140 or h < 4.5 or len(P) > 14:
            return
        c0 = ROOF_BOXES[0]
        if d2 < 3000.0 ** 2 and ar >= 200 and (h < 100 or d2 < 2000.0 ** 2):
            parapet(B, P, h, wallc, hgt=1.0 if h < 30 else 1.2, cap=14)
        if r.random() < 0.6 and ar >= 180 and h < 150:
            roof_gear(B, r, P, h, wallc, 0)
        budget[0] -= ROOF_BOXES[0] - c0

    if len(mp.far_buildings) >= int(cfg("far.mapped_min", 400)):
        # the map knows the far city building by building: place those, at their mapped heights. The real skyline
        # (where the towers stand, where the low houses are, where there is nothing) is what a generated ring cannot give.
        gshare = float(cfg("region.glass_share", 0.5))
        lim = mp.FR ** 2
        drops = [tuple(map(float, q)) for q in (cfg("far.drop", []) or [])]     # [x, y, r]: modelled in neighbours.py
        tiled = float(cfg("far.pitched_share", share if share >= 0.8 else 0.0))      # a region of tiled roofs: its far towns have them too
        for fb in mp.far_buildings:
            if drops and any((fb[0] - a) ** 2 + (fb[1] - b_) ** 2 < r_ * r_ for a, b_, r_ in drops):
                continue
            x, y, w, d, rot, h, lv = fb[:7]
            if x * x + y * y > lim or mp.bld_dist(x, y) < 8.0:
                continue
            r = random.Random(int(x * 7.31 + y * 13.7) & 0xffffff)
            ar = w * d
            if not h:
                h = lv * FL + 0.4 if lv else (FL * r.choice((1, 1, 2)) + 0.3 if ar < 500 else FL * r.randint(max(1, lo), max(2, hi - 2)) + 0.3)
            wallc, roofc, rnd = jitter(r, pick(r, (cfg("region.walls_tall", None) or walls) if h > 28.0 else walls)), jitter(r, pick(r, flat)), r.uniform(0.06, 1.0)
            glass = 1.0 if h > 38 and r.random() < gshare else 0.0
            if len(fb) > 7:
                p = [(fb[7][i], fb[7][i + 1]) for i in range(0, len(fb[7]), 2)]
                if area(p) < 0:
                    p.reverse()
                if not tower(B, r, p, h, wallc, roofc, glass, rnd, mast=False):
                    B.poly(p, h, wallc, roofc, glass, rnd)
                    far_roof(B, r, p, h, wallc, x * x + y * y, ar)
            else:
                if ar > 1500 and h < 12 and r.random() < 0.5:
                    rnd = 0.02                                   # a big low block: a shed, a hall
                if ar < 900 and h < 16 and r.random() < tiled:
                    B.box(x, y, w, d, max(2.6, h * 0.72), rot, wallc, jitter(r, pick(r, pitched)), 0.0, rnd, pitch=0.38)
                    n += 1
                    continue
                B.box(x, y, w, d, h, rot, wallc, roofc, glass, rnd)
                c_, s_ = math.cos(rot), math.sin(rot)
                far_roof(B, r, [(x + u * c_ - v * s_, y + u * s_ + v * c_) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))],
                         h, wallc, x * x + y * y, ar)
            n += 1
            if ar < 700 and r.random() < 0.35 * tk:
                trees.append(tree_at(r, x + r.uniform(-1, 1) * (w / 2 + 3), y + r.uniform(-1, 1) * (d / 2 + 3), 1.1))
        n += far_fill(mp, B, FL, walls, flat)
        pf.log("far city: %d mapped buildings placed (no generated ring); roof pass: %d boxes in all, %d of them in the far ring" % (
            n, ROOF_BOXES[0], int(cfg("far.roof_boxes", 48000)) - budget[0]))
        return n
    if cfg("far.fill", None):
        pf.log("far fill: not used, the ring is generated here (only %d mapped far buildings, far.mapped_min %d)" % (
            len(mp.far_buildings), int(cfg("far.mapped_min", 400))))
    ring = mp.R
    while ring < mp.FR:
        cell = 26.0 + 60.0 * (ring - mp.R) / max(mp.FR - mp.R, 1.0)
        circ = 2 * math.pi * (ring + cell / 2)
        for k in range(int(circ / cell)):
            a = 2 * math.pi * k / int(circ / cell) + ring * 0.01
            rr = ring + cell * rng.uniform(0.15, 0.85)
            x, y = rr * math.cos(a) + rng.uniform(-0.3, 0.3) * cell, rr * math.sin(a) + rng.uniform(-0.3, 0.3) * cell
            if x * x + y * y < (mp.R * 0.97) ** 2 and mp.bld_dist(x, y) < 40:
                continue
            if mp.in_water(x, y) or mp.in_water(x + cell * 0.4, y) or mp.in_water(x, y + cell * 0.4) or mp.in_water(x - cell * 0.4, y - cell * 0.4):
                continue
            lu = mp.in_area(x, y)
            if lu in ("forest", "park", "scrub", "wetland"):
                for _ in range(3 if lu == "forest" else 1):
                    trees.append(tree_at(rng, x + rng.uniform(-0.4, 0.4) * cell, y + rng.uniform(-0.4, 0.4) * cell, 1.25))
                continue
            if lu in ("grass", "pitch", "farm", "sand", "railyard", "parking", "pier"):
                continue
            p_build = urban if not use_lu else (0.9 if lu in ("residential", "commercial", "industrial") else urban * 0.35)
            if rng.random() < p_build:
                w, d = cell * rng.uniform(0.38, 0.75), cell * rng.uniform(0.38, 0.75)
                tall = rng.random() < 0.03
                h = FL * (rng.randint(hi + 2, hi + 12) if tall else rng.randint(lo, hi)) + 0.3
                tile = (not tall) and rng.random() < share
                wallc = jitter(rng, pick(rng, walls))
                if lu == "industrial":
                    B.box(x, y, w * 1.3, d * 1.3, rng.uniform(6, 11), rng.uniform(0, math.pi), jitter(rng, (0.42, 0.44, 0.46)), jitter(rng, (0.4, 0.42, 0.43)), 0.0, 0.02)
                else:
                    B.box(x, y, w, d, h, rng.uniform(0, math.pi), wallc, jitter(rng, pick(rng, pitched if tile else flat)),
                          1.0 if tall and rng.random() < 0.5 else 0.0, rng.uniform(0.06, 1.0), pitch=0.3 if tile else 0.0)
                n += 1
            if rng.random() < 0.55 * tk:
                trees.append(tree_at(rng, x + rng.uniform(-0.5, 0.5) * cell, y + rng.uniform(-0.5, 0.5) * cell, 1.2))
        ring += cell
    return n


# ---------------------------------------------------------------- trees and lamps
KINDS = ["broad", "round", "tall", "palm", "conifer", "cypress", "pine"]      # cypress: the slim Mediterranean one; pine: the umbrella pine of Rome


def tree_at(rng, x, y, k=1.0):
    w = cfg("region.trees")
    r = rng.random() * (sum(w.get(n, 0.0) for n in KINDS) or 1.0)
    kind = 0
    for i, nme in enumerate(KINDS):
        r -= w.get(nme, 0.0)
        if r <= 0:
            kind = i
            break
    u = rng.random()                                  # varied ages: a few big old crowns, some young ones
    return (x, y, 0.0, k * (rng.uniform(1.3, 1.65) if u < 0.1 else rng.uniform(0.5, 0.7) if u < 0.28 else rng.uniform(0.8, 1.25)), kind, rng.uniform(0, 6.283))


def mapped_here(mp, a):
    """How many mapped single trees stand inside an area."""
    bb = a["bb"]
    return sum(1 for x, y in mp.trees if bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3] and inside(a["p"], x, y))


def place_trees(mp, rng):
    """Mapped trees first, then woods, parks and street trees where the map says there is green."""
    tk = float(cfg("region.tree_density", 1.0))
    trees = [tree_at(rng, x, y) for x, y in mp.trees if not mp.in_building(x, y) and not mp.kept_out(x, y)]
    per = {"forest": 55.0, "park": 420.0, "scrub": 160.0, "residential": 1400.0, "wetland": 300.0}
    for a in mp.areas:
        if a["k"] not in per or a["far"]:
            continue
        bb = a["bb"]
        n = min(5000, int((bb[2] - bb[0]) * (bb[3] - bb[1]) / per[a["k"]] * tk))
        if mapped_here(mp, a) >= 0.25 * abs(area(a["p"])) / per[a["k"]]:
            continue                    # the mapper has drawn this park's trees one by one: they are where they are
        for _ in range(n):
            x, y = rng.uniform(bb[0], bb[2]), rng.uniform(bb[1], bb[3])
            if x * x + y * y < (mp.R * 1.05) ** 2 and inside(a["p"], x, y) and mp.free(x, y, 1.5):
                trees.append(tree_at(rng, x, y, 0.55 if a["k"] == "scrub" else 1.0))
    for r in mp.drive:
        if r["k"] in ("motorway", "trunk"):
            continue
        L, s = length(r["p"]), rng.uniform(8, 30)
        while s < L - 6:
            x, y, a = walk(r["p"], s)
            s += rng.uniform(16, 40)
            if rng.random() > 0.3 * tk:
                continue
            side = rng.choice((1, -1))
            off = r["w"] / 2 + 2.6
            tx, ty = x - math.sin(a) * off * side, y + math.cos(a) * off * side
            if tx * tx + ty * ty < mp.R ** 2 and mp.free(tx, ty, 1.2):
                trees.append(tree_at(rng, tx, ty, 0.8))
    return trees


def palm(rng, x, y, k=1.0):
    return (x, y, 0.0, k * rng.choice((rng.uniform(0.8, 1.05), rng.uniform(0.95, 1.3), rng.uniform(1.1, 1.45))), 3, rng.uniform(0, 6.283))


def street_tree(rng, x, y, k=1.0):
    """The tree planted in rows along boulevards, medians and the waterfront: `region.street_tree` (a KINDS name;
    default palm, as in the Gulf; Shanghai: broad, its plane trees)."""
    kind = str(cfg("region.street_tree", "palm"))
    if kind == "palm":
        return palm(rng, x, y, k)
    return (x, y, 0.0, k * rng.uniform(0.85, 1.2), KINDS.index(kind) if kind in KINDS else 0, rng.uniform(0, 6.283))


def hedge(bm, pts, hw, h, mat, rng):
    """A clipped hedge along a polyline: a flat top and two faces, height and width wandering a little."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.2:
            continue
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L
        hh, ww = h * rng.uniform(0.85, 1.15), hw * rng.uniform(0.85, 1.2)
        a = [bm.verts.new((x0 + nx * s * ww, y0 + ny * s * ww, 0.08)) for s in (-1, 1)]
        b = [bm.verts.new((x1 + nx * s * ww, y1 + ny * s * ww, 0.08)) for s in (-1, 1)]
        ta = [bm.verts.new((x0 + nx * s * ww * 0.8, y0 + ny * s * ww * 0.8, hh)) for s in (-1, 1)]
        tb = [bm.verts.new((x1 + nx * s * ww * 0.8, y1 + ny * s * ww * 0.8, hh)) for s in (-1, 1)]
        for q in ((a[0], b[0], tb[0], ta[0]), (b[1], a[1], ta[1], tb[1]), (ta[0], tb[0], tb[1], ta[1])):
            try:
                bm.faces.new(q).material_index = mat
            except ValueError:
                pass


def mound(bm, x, y, r, h, rng, mat):
    """A shrub: a low rounded mass."""
    ico = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=Matrix.Translation((x, y, 0.0)))
    for v in ico["verts"]:
        v.co.x = x + (v.co.x - x) * r * rng.uniform(0.85, 1.15)
        v.co.y = y + (v.co.y - y) * r * rng.uniform(0.85, 1.15)
        v.co.z = max(0.05, v.co.z * h * rng.uniform(0.85, 1.15) + h * 0.35)
    for f in {f for v in ico["verts"] for f in v.link_faces}:
        f.material_index = mat


def medians(mp):
    """Strips between the two carriageways of a divided road: [polyline, width] where one-way streets run side by side
    in opposite directions with a gap between them."""
    runs, seen = [], set()
    for r in mp.drive:
        if not r.get("oneway") or r["k"] in ("motorway", "motorway_link", "trunk_link"):
            continue
        L, s, cur, wd = length(r["p"]), 0.0, [], []
        while s <= L:
            x, y, a = walk(r["p"], s)
            s += 6.0
            best = None
            for qx, qy, hw, qa, foot, rid in mp.groad.near(x, y):
                o = mp.roads[rid]
                if foot or o["key"] == r["key"] or not o["oneway"] or math.cos(a - qa) > -0.8:
                    continue
                dd = math.hypot(qx - x, qy - y)
                gap = dd - r["w"] / 2 - hw
                if 3.0 < dd < 34.0 and gap >= 1.6 and (best is None or dd < best[0]):
                    best = (dd, qx, qy, gap)
            if best and not mp.in_water((x + best[1]) / 2, (y + best[2]) / 2):
                mx, my = (x + best[1]) / 2, (y + best[2]) / 2
                if (round(mx / 4), round(my / 4)) in seen:
                    best = None
                else:
                    seen.add((round(mx / 4), round(my / 4)))
                    cur.append((mx, my))
                    wd.append(best[3])
            if not best and cur:
                if len(cur) >= 3:
                    runs.append((cur, sum(wd) / len(wd)))
                cur, wd = [], []
        if len(cur) >= 3:
            runs.append((cur, sum(wd) / len(wd)))
    return runs


def greenery(mp, trees, rng):
    """Green medians and rows of street trees along the boulevards and round the lake. Clipped hedges and shrub beds
    along the edges of parks and lawns only where the place has them (`region.hedges`, the share of lawns that get them:
    1 in Dubai, 0 on the National Mall): the map does not carry them, so they are an invention anywhere else. All of it
    as real geometry (materials named "grass" so the web page shades them green too)."""
    share = float(cfg("region.hedges", 0.0))
    tk = float(cfg("region.tree_density", 1.0))
    hedge_mat, lawn_mat = look.mat_shrub(), look.mat_lawn("grass_median")
    bm = bmesh.new()
    spare = bmesh.new()                                                # hedges of lawns that get none: built all the same, so the trees stay where they are
    nh = nm = nb = 0
    ok = lambda x, y, m=0.9: x * x + y * y < (mp.R * 1.02) ** 2 and mp.free(x, y, m)
    # park and lawn edges: a hedge on the pavement side, shrub beds just inside
    for a in mp.areas:
        if a["k"] not in ("park", "grass") or a["far"] or abs(area(a["p"])) < 500:
            continue
        p, n = a["p"], len(a["p"])
        has = int(abs(p[0][0] * 7.0 + p[0][1] * 13.0)) % 100 < share * 100
        to = bm if has else spare
        for i in range(n):
            (x0, y0), (x1, y1) = p[i], p[(i + 1) % n]
            L = math.hypot(x1 - x0, y1 - y0)
            if L < 6.0:
                continue
            nx, ny = -(y1 - y0) / L, (x1 - x0) / L                    # inside, for a counter-clockwise outline
            run, s = [], 0.0
            while s <= L:
                x, y = x0 + (x1 - x0) * s / L + nx * 0.8, y0 + (y1 - y0) * s / L + ny * 0.8
                good = inside(p, x, y) and ok(x, y, 0.2) and not mp.in_water(x + nx * 0.5, y + ny * 0.5) and ((int(s / 14.0) * 7 + i) % 10) < 7
                if good:
                    run.append((x, y))
                if (not good or s + 3.0 > L) and len(run) >= 2:
                    hedge(to, run, 0.38, rng.uniform(0.7, 1.1), 0, rng)
                    nh += (len(run) - 1) * has
                    run = []
                elif not good:
                    run = []
                s += 3.0
            for _ in range(int(L / 26.0)):                              # a shrub bed
                if rng.random() > 0.75:
                    continue
                s = rng.uniform(1.0, L - 1.0)
                bx, by = x0 + (x1 - x0) * s / L + nx * rng.uniform(2.2, 3.6), y0 + (y1 - y0) * s / L + ny * rng.uniform(2.2, 3.6)
                if inside(p, bx, by) and ok(bx, by, 0.5):
                    for _ in range(rng.randint(4, 8)):
                        px, py = bx + rng.gauss(0, 1.4), by + rng.gauss(0, 1.4)
                        if inside(p, px, py) and ok(px, py, 0.3):
                            mound(to, px, py, rng.uniform(0.55, 1.1), rng.uniform(0.5, 0.95), rng, 0)
                            nb += has
    # medians: grass strip, a clipped hedge down the middle, palms
    for pts, gap in medians(mp):
        pts = thin(pts, 3.0)
        if len(pts) < 3:
            continue
        pf.ribbon(bm, pts, max(0.5, gap / 2 - 0.35), 0.10, 1)
        if gap > 2.4:
            hedge(bm if share > 0 else spare, pts, 0.32, 0.75, 0, rng)
        L, s = length(pts), rng.uniform(2, 6)
        while s < L - 3:
            x, y, _ = walk(pts, s)
            s += rng.uniform(9.0, 12.5)
            if ok(x, y, 0.2) and gap > 2.4 and rng.random() < 0.85 * min(1.0, tk + 0.3):
                trees.append(street_tree(rng, x, y, 0.95))
        nm += 1
    # date palms in rows along boulevards, both sides
    nr = 0
    for r in mp.drive:
        if r["k"] not in ("primary", "secondary", "tertiary", "trunk") or r["w"] < 6.0:
            continue
        L = length(r["p"])
        for side in (1, -1):
            s = rng.uniform(4, 10)
            while s < L - 5:
                x, y, a = walk(r["p"], s)
                s += rng.uniform(10.0, 14.0)
                off = r["w"] / 2 + 3.4
                tx, ty = x - math.sin(a) * off * side, y + math.cos(a) * off * side
                if ok(tx, ty, 1.0) and rng.random() < 0.75 * min(1.0, tk + 0.3):
                    trees.append(street_tree(rng, tx, ty))
                    nr += 1
    # the lake promenade: palms a few metres back from the water's edge
    nl = 0
    for p in mp.water:
        if abs(area(p)) < 4000 or sum(x * x + y * y < (mp.R * 1.05) ** 2 for x, y in p) < 4:
            continue
        n = len(p)
        for i in range(n):
            (x0, y0), (x1, y1) = p[i], p[(i + 1) % n]
            L = math.hypot(x1 - x0, y1 - y0)
            if L < 4.0:
                continue
            nx, ny = -(y1 - y0) / L, (x1 - x0) / L
            if mp.in_water((x0 + x1) / 2 + nx * 3.0, (y0 + y1) / 2 + ny * 3.0):
                nx, ny = -nx, -ny
            s = rng.uniform(1, 5)
            while s < L:
                x, y = x0 + (x1 - x0) * s / L + nx * 6.0, y0 + (y1 - y0) * s / L + ny * 6.0
                s += rng.uniform(9.0, 13.0)
                if ok(x, y, 1.2) and not mp.in_water(x + nx * 2, y + ny * 2) and rng.random() < 0.8:
                    trees.append(street_tree(rng, x, y, 1.05))
                    nl += 1
    spare.free()
    if len(bm.faces):
        pf.mesh_obj("grass_hedges", bm, [hedge_mat, lawn_mat], smooth=False)
    else:
        bm.free()
    pf.log("greenery: %d hedge runs, %d shrubs, %d medians, %d boulevard trees, %d waterfront trees" % (nh, nb, nm, nr, nl))


# Broadleaf crowns, grown as branches: trunk, limbs, twigs, leaf sprays on the twigs and small leaf masses inside
# for body. Sizes are the proto's (the scatter scales each tree 0.5 to 1.65). trunk = clear stem height, h = total
# height, w = crown width, angle = how far limbs lean out (degrees), depth = branching orders, kids = per branch.
BROAD = dict(trunk=3.0, r=0.34, h=12.5, w=11.0, crown=0.62, angle=48, depth=4, kids=4, limbs=5, droop=0.10)   # plane, chestnut
ROUND = dict(trunk=2.2, r=0.24, h=8.5, w=7.0, crown=0.70, angle=42, depth=4, kids=3, limbs=4, droop=0.06)    # lime, maple, small street trees
TALL = dict(trunk=1.4, r=0.22, h=13.0, w=4.2, crown=0.88, angle=18, depth=3, kids=4, limbs=7, droop=0.02)    # poplar, cypress-like columns
CYPRESS = dict(trunk=0.6, r=0.20, h=12.6, w=2.6, crown=0.95, angle=9, depth=3, kids=5, limbs=9, droop=0.0)   # Mediterranean cypress
PINE = dict(trunk=8.6, r=0.36, h=13.4, w=10.4, crown=0.36, angle=62, depth=4, kids=4, limbs=6, droop=0.02)    # umbrella pine


def puff_tree(name, sp, mats, coll):
    """A diorama tree: a short trunk and a crown of a few overlapping balls, like a model-railway tree. Same
    height and width as the branch tree of the same kind, so the scatter's scales still fit. region.trees_faceted
    (diorama): low-poly icospheres (subdivision 1), flat shaded, like the web page; else smooth balls."""
    faceted = bool(cfg("region.trees_faceted", False))
    rng = random.Random(hash(name) & 0xFFFF)
    bm = bmesh.new()
    h, w, tz = sp["h"], sp["w"], sp["trunk"]
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=sp["r"] * 1.1, radius2=sp["r"] * 0.7,
                              depth=tz + 1.5, matrix=Matrix.Translation((0, 0, (tz + 1.5) / 2)))
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = 1
    cz, ch = tz + (h - tz) / 2, (h - tz)
    rx, rz = w / 2, ch / 2
    balls = [(0.0, 0.0, 0.0, 0.62)]
    n = 7 if w / max(ch, 0.1) > 0.7 else 5
    for k in range(n):                                          # a ring of balls round the middle, a few on top
        a = 2 * math.pi * k / n + rng.uniform(-0.3, 0.3)
        up = rng.uniform(-0.45, 0.55)
        balls.append((math.cos(a) * 0.52, math.sin(a) * 0.52, up, rng.uniform(0.40, 0.52)))
    for k in range(3):
        a = rng.uniform(0, 2 * math.pi)
        balls.append((math.cos(a) * 0.2, math.sin(a) * 0.2, 0.55, rng.uniform(0.36, 0.46)))
    for bx, by, bz, br in balls:
        rr = br * min(rx, rz) if rx > rz else br * rx
        sz = rz / rx if rz > rx else 1.0                        # tall kinds: stretched balls
        m = Matrix.Translation((bx * rx, by * rx, cz + bz * rz * 0.75)) @ Matrix.Diagonal((1.0, 1.0, sz, 1.0))
        res = bmesh.ops.create_icosphere(bm, subdivisions=1 if faceted else 2, radius=rr, matrix=m)
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = 0
    return pf.mesh_obj(name, bm, mats, smooth=not faceted, coll=coll)


def branch_tree(name, sp, mats, coll):
    """One broadleaf tree as geometry: a tapering trunk, limbs spread round it by the golden angle, each branch
    bending a little and ending inside the crown's ellipsoid, twigs carrying leaf-spray cards, and a few leaf
    masses round the second-order branches so the crown has body from afar. Limbs show through the gaps."""
    rng = random.Random(sum(map(ord, name)) * 31)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    H, W, T = sp["h"], sp["w"], sp["trunk"]
    cz = T + (H - T) * 0.5                              # crown centre
    ax, az = W / 2, (H - T) / 2

    def inside(v):
        return (v.x / ax) ** 2 + (v.y / ax) ** 2 + ((v.z - cz) / az) ** 2 <= 1.0

    def tube(pts, r0, r1, seg):
        """A tapering tube along pts; ring frames carried along the curve (parallel transport) so it never twists."""
        n = len(pts)
        rings = []
        t1 = None
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            if t1 is None:
                t1 = d.cross(Vector((0.31, 0.17, 0.93)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
            else:
                t1 = (t1 - d * t1.dot(d)).normalized()
            t2 = d.cross(t1)
            r = r0 + (r1 - r0) * i / max(n - 1, 1)
            rings.append([bm.verts.new(p + (t1 * math.cos(2 * math.pi * k / seg) + t2 * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
        for ra, rb in zip(rings, rings[1:]):
            for k in range(seg):
                f = bm.faces.new((ra[k], ra[(k + 1) % seg], rb[(k + 1) % seg], rb[k]))
                f.material_index = 1
        if n > 1:
            f = bm.faces.new(list(reversed(rings[-1])))     # cap the tip
            f.material_index = 1

    def card(o, nrm, sz):
        t1 = nrm.cross(Vector((0, 0, 1)))
        t1 = t1.normalized() if t1.length > 1e-3 else Vector((1, 0, 0))
        t2 = nrm.cross(t1)
        a_ = rng.uniform(0, 6.283)
        u = (t1 * math.cos(a_) + t2 * math.sin(a_)) * sz
        w = nrm.cross(u).normalized() * sz * 0.8
        f = bm.faces.new([bm.verts.new(o - u - w), bm.verts.new(o + u - w), bm.verts.new(o + u + w), bm.verts.new(o - u + w)])
        f.material_index = 2
        for loop, uvc in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[uvl].uv = uvc

    def spray(c, rr, n):
        """A cluster of leaf-spray cards filling a small sphere: foliage with body and a broken edge."""
        for _ in range(n):
            v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
            v = v.normalized() * rr * rng.random() ** 0.4
            o = c + v
            nrm = (v.normalized() * 0.7 + Vector((rng.uniform(-.6, .6), rng.uniform(-.6, .6), rng.uniform(0, .9)))).normalized()
            card(o, nrm, rng.uniform(0.4, 0.75))

    def grow(p0, d, L, r0, depth):
        nseg = max(3, int(L / 0.7))
        pts, p, dd = [p0], p0.copy(), d.copy()
        for i in range(nseg):
            dd = (dd + Vector((rng.gauss(0, 0.12), rng.gauss(0, 0.12), rng.gauss(0, 0.08) - sp["droop"] * (depth / sp["depth"])))).normalized()
            q = p + dd * (L / nseg)
            if depth > 0 and not inside(q) and i > 0:     # the crown's outline stops it
                break
            pts.append(q)
            p = q
        r1 = max(0.012, r0 * 0.55)
        tube(pts, r0, r1, 6 if depth == 0 else 5 if depth == 1 else 3)
        if depth >= sp["depth"] - 1:                       # twigs: leaf sprays along them, a cluster at the tip
            for i in range(1, len(pts)):
                spray(pts[i], 0.55, 4)
            spray(pts[-1], rng.uniform(0.8, 1.2), 16)
        if depth >= sp["depth"]:
            return
        nk = sp["kids"] if depth else sp["limbs"]
        for k in range(nk):
            f = rng.uniform(0.35, 0.95) if depth else 1.0
            at = pts[min(len(pts) - 1, max(1, int(f * (len(pts) - 1))))]
            az_ = 2.39996 * k + rng.uniform(-0.3, 0.3)
            up = math.radians(90 - sp["angle"] * rng.uniform(0.75, 1.2) * (1.0 if depth < 2 else 1.25))
            side = Vector((math.cos(az_), math.sin(az_), 0))
            nd_ = (side * math.cos(up) + Vector((0, 0, math.sin(up)))) if depth == 0 else (d * 0.55 + side * math.cos(up) + Vector((0, 0, math.sin(up) * 0.5))).normalized()
            grow(at, nd_.normalized(), L * rng.uniform(0.55, 0.75) * (1.25 if depth == 0 else 1.0), r1 * 0.85 if depth == 0 else r1 * 0.7, depth + 1)

    # trunk to the crown base, then limbs from there; the trunk carries on as a leader into the crown
    lean = Vector((rng.gauss(0, 0.03), rng.gauss(0, 0.03), 0))
    trunk = [Vector((0, 0, T * i / 4)) + lean * (T * i / 4) for i in range(5)]
    tube(trunk, sp["r"], sp["r"] * 0.8, 8)
    grow(trunk[-1], Vector((0, 0, 1)), (H - T) * 0.62, sp["r"] * 0.75, 1)
    for k in range(sp["limbs"]):
        a_ = 2.39996 * k
        z = T + (H - T) * 0.12 * rng.random()
        up = math.radians(90 - sp["angle"] * rng.uniform(0.8, 1.15))
        d = Vector((math.cos(a_) * math.cos(up), math.sin(a_) * math.cos(up), math.sin(up)))
        grow(Vector((0, 0, z)), d, max(W, H - T) * 0.62, sp["r"] * 0.6, 1)
    # a shaded core inside the crown (smooth, well inside the sprays): from afar the crown has depth, not sky
    core = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0, matrix=Matrix.Translation((0, 0, cz + az * 0.1)))
    for v in core["verts"]:
        q = v.co - Vector((0, 0, cz + az * 0.1))
        v.co = Vector((0, 0, cz + az * 0.1)) + Vector((q.x * ax * 0.62, q.y * ax * 0.62, q.z * az * 0.62)) * (1 + 0.15 * noise.noise(v.co * 0.5))
    pf.mesh_obj(name, bm, mats, coll=coll, smooth=True)


def tree_protos(kinds=range(5)):
    """Tree shapes in a collection left out of the view layer; the scatter instances them. Names sort in KINDS order.
    The Mediterranean two are grown only where the place plants them."""
    coll = pf.collection("tree_protos")
    leaves, cards, bark = look.mat_leaves(), look.mat_leaf_cards(), pf.simple_mat("bark", (0.10, 0.08, 0.06), 0.9)
    dark = look.mat_leaves("needles", [(0.0, (0.020, 0.055, 0.025)), (0.5, (0.030, 0.075, 0.030)), (1.0, (0.045, 0.095, 0.035))])
    puff = str(cfg("region.trees_style", "branch")) == "puff"
    if puff:                                                    # diorama: round toy crowns on a stick
        leaves = look.mat_leaves_toy(greens=None if cfg("region.trees_faceted", False) else look.TOY_GREENS)   # diorama: faceted, mixed colours; watercolour: smooth greens
        dark = look.mat_leaves_toy("needles_toy", [(0.0, (0.030, 0.140, 0.040)), (1.0, (0.055, 0.190, 0.060))])
        palm_leaves = look.mat_leaves_toy("palm_toy", look.TOY_GREENS)      # palms and conifers stay green (as on the page)
    for name, sp in (("p0_broad", BROAD), ("p1_round", ROUND), ("p2_tall", TALL)):
        if puff:
            puff_tree(name, sp, [leaves, bark], coll)
        else:
            branch_tree(name, sp, [leaves, bark, cards], coll)
    bm = bmesh.new()                                            # palm
    pts = [Vector((0.6 * math.sin(i / 10 * 1.2) * i / 10, 0, 13.0 * i / 10)) for i in range(11)]
    for a, b in zip(pts, pts[1:]):
        r = bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=0.24, radius2=0.2, depth=(b - a).length,
                                  matrix=Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4())
        for f in {f for v in r["verts"] for f in v.link_faces}:
            f.material_index = 1
    rng = random.Random(77)
    for k in range(14):
        az, up, L = 2 * math.pi * k / 14 + rng.uniform(-0.15, 0.15), rng.uniform(0.2, 0.9), rng.uniform(4.0, 5.5)
        prev = None
        for i in range(9):
            t = i / 8
            dv = Vector((math.cos(az) * L * t, math.sin(az) * L * t, (up * t - 1.4 * t * t) * L * 0.45))
            side = Vector((-math.sin(az), math.cos(az), 0)) * 0.55 * math.sin(math.pi * min(t * 1.1, 1.0)) + Vector((0, 0, 0.001))
            a_, b_ = bm.verts.new(pts[-1] + dv - side), bm.verts.new(pts[-1] + dv + side)
            if prev:
                bm.faces.new((prev[0], prev[1], b_, a_))
            prev = (a_, b_)
    pf.mesh_obj("p3_palm", bm, [palm_leaves if puff else leaves, bark], coll=coll)
    bm = bmesh.new()                                            # conifer: stacked, drooping skirts
    r = bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=0.3, radius2=0.08, depth=14.0, matrix=Matrix.Translation((0, 0, 7.0)))
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = 1
    rng = random.Random(5)
    for i in range(9):
        z, rr = 2.2 + i * 1.35, 3.3 * (1 - i / 9.5)
        seg = 11
        ring0 = [bm.verts.new((rr * rng.uniform(0.82, 1.1) * math.cos(2 * math.pi * k / seg + i), rr * rng.uniform(0.82, 1.1) * math.sin(2 * math.pi * k / seg + i), z - 0.5)) for k in range(seg)]
        top = bm.verts.new((0, 0, z + 2.0))
        for k in range(seg):
            bm.faces.new((ring0[k], ring0[(k + 1) % seg], top))
    pf.mesh_obj("p4_conifer", bm, [dark, bark], coll=coll)
    if max(kinds, default=0) > 4:
        for name, sp in (("p5_cypress", CYPRESS), ("p6_pine", PINE)):
            if puff:
                puff_tree(name, sp, [dark, bark], coll)
            else:
                branch_tree(name, sp, [dark, bark, look.mat_leaf_cards()], coll)
    bpy.context.view_layer.layer_collection.children[coll.name].exclude = True
    return coll


def scatter(name, pts, coll):
    """Instance the collection's children on points: (x, y, z, scale, kind index, rotation about Z)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(p[0], p[1], p[2]) for p in pts], [], [])
    me.attributes.new("scl", "FLOAT", "POINT").data.foreach_set("value", [p[3] for p in pts])
    me.attributes.new("kind", "INT", "POINT").data.foreach_set("value", [int(p[4]) for p in pts])
    me.attributes.new("rot", "FLOAT", "POINT").data.foreach_set("value", [p[5] for p in pts])
    o = pf.link_obj(bpy.data.objects.new(name, me))
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi, go = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
    iop, ci = ng.nodes.new("GeometryNodeInstanceOnPoints"), ng.nodes.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = coll
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True

    def named(n, t):
        a = ng.nodes.new("GeometryNodeInputNamedAttribute")
        a.data_type = t
        a.inputs["Name"].default_value = n
        return a.outputs["Attribute"]

    cz = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(named("rot", "FLOAT"), cz.inputs["Z"])
    try:
        e2r = ng.nodes.new("FunctionNodeEulerToRotation")
        ng.links.new(cz.outputs[0], e2r.inputs[0])
        rot_out = e2r.outputs[0]
    except Exception:
        rot_out = cz.outputs[0]
    ng.links.new(gi.outputs[0], iop.inputs["Points"])
    ng.links.new(ci.outputs[0], iop.inputs["Instance"])
    iop.inputs["Pick Instance"].default_value = True
    ng.links.new(named("kind", "INT"), iop.inputs["Instance Index"])
    ng.links.new(rot_out, iop.inputs["Rotation"])
    ng.links.new(named("scl", "FLOAT"), iop.inputs["Scale"])
    ng.links.new(iop.outputs[0], go.inputs[0])
    o.modifiers.new("scatter", "NODES").node_group = ng
    return o


def street_lamps(mp, rng):
    """Lamp posts: the mapped ones, and along main streets where the map has none. Lit at night."""
    if not cfg("life.street_lamps", True):
        return []
    pts = [(q["x"], q["y"], 0.0, 1.0, 0, rng.uniform(0, 6.283)) for q in mp.points if q["k"] == "lamp"]
    if len(pts) < 20:
        for r in mp.drive:
            if r["k"] not in BIG and r["k"] != "residential":
                continue
            gap = 32.0 if r["k"] in BIG else 45.0
            L, s, side = length(r["p"]), 6.0, 1
            while s < L - 4:
                x, y, a = walk(r["p"], s)
                off = r["w"] / 2 + 0.7
                lx, ly = x - math.sin(a) * off * side, y + math.cos(a) * off * side
                if lx * lx + ly * ly < mp.R ** 2 and (mp.deck_at(x, y) or not mp.in_water(lx, ly) and not mp.in_building(lx, ly)):
                    pts.append((lx, ly, 0.0, 1.0, 0, a - math.pi / 2 * side))
                s += gap
                side = -side
    if mp.decks:                           # lamps on a modelled deck stand on it (z is kept relative to the ground: drape adds it back)
        kept = []
        for q in pts:
            u = mp.deck_at(q[0], q[1])
            if u is None:
                kept.append(q)
            elif u[0]["lamps"] and u[0]["traffic"]:
                mp.deck_lamp_z[len(kept)] = u[1]
                kept.append((q[0], q[1], u[1] - (pf.gz(q[0], q[1]) if pf.TERRAIN else 0.0), *q[3:]))
        pts = kept
    if not pts:
        return []
    night = pf.tod() == "night"
    coll = pf.collection("lamp_protos")
    bm = bmesh.new()
    pf.beam(bm, (0, 0, 0), (0, 0, 8.0), 0.14, mat=0)
    pf.beam(bm, (0, 0, 7.9), (1.6, 0, 8.3), 0.09, mat=0)
    pf.cube(bm, (1.7, 0, 8.25), (0.7, 0.28, 0.1), mat=1)
    head = pf.emit_mat("lamp_head", (1.0, 0.78, 0.5), 60.0) if night else pf.simple_mat("lamp_head", (0.85, 0.85, 0.8), 0.3)
    pf.mesh_obj("lamp", bm, [pf.simple_mat("lamp_post", (0.22, 0.23, 0.24), 0.5, 0.6), head], coll=coll)
    bpy.context.view_layer.layer_collection.children[coll.name].exclude = True
    scatter("street_lamps", pts, coll)
    if night:
        near = sorted(pts, key=lambda p: p[0] ** 2 + p[1] ** 2)[:int(pf.arg("lamps", 900))]
        lc = pf.collection("lamp_lights")
        ld = bpy.data.lights.new("lamp_light", "POINT")
        ld.energy, ld.color, ld.shadow_soft_size = 900.0, (1.0, 0.76, 0.48), 0.25
        for x, y, z0, _, _, a in near:
            o = bpy.data.objects.new("ll", ld)
            o.location = (x + math.cos(a) * 1.7, y + math.sin(a) * 1.7, 8.0 + z0)
            lc.objects.link(o)
    return pts


# ---------------------------------------------------------------- ground, water, roads, railways
def quay_walls(mp):
    """The stretches of shore that get a quay wall (region.shore: "wall"): [(a, b, unit vector to the land, top at a, top at b,
    water level)]. Neighbouring pieces share their height, so the coping runs through. A bank that keeps climbing
    behind the shore (a cliff, a wooded slope) is a natural one and stays bare."""
    out = []
    if cfg("region.shore", "soft") != "wall" or not pf.TERRAIN:
        return out
    for p in mp.water + mp.sea:
        n, seg = len(p), {}
        for i in range(n):
            (x0, y0), (x1, y1) = p[i], p[(i + 1) % n]
            L = math.hypot(x1 - x0, y1 - y0)
            if max(x0 * x0 + y0 * y0, x1 * x1 + y1 * y1) > (mp.R * 1.1) ** 2 or L < 0.3:
                continue
            nx, ny, mx, my = -(y1 - y0) / L, (x1 - x0) / L, (x0 + x1) / 2, (y0 + y1) / 2
            if mp.in_water(mx + nx * 5, my + ny * 5) and mp.in_water(mx - nx * 5, my - ny * 5):
                continue
            if mp.in_water(mx + nx * 2.5, my + ny * 2.5):
                nx, ny = -nx, -ny
            zw = pf.gz(mx - nx * 3.0, my - ny * 3.0, "z")
            zb = max(pf.gz(mx + nx * d, my + ny * d) for d in (3.0, 6.0))
            if zb - zw > 0.8 and zb - zw < float(cfg("region.quay_max", 9.0)) and pf.gz(mx + nx * 16.0, my + ny * 16.0) - zb < float(cfg("region.quay_slope", 3.0)):
                seg[i] = (nx, ny, zw, zb)
        for i in [i for i in seg if (i - 1) % n not in seg]:       # a stray piece in a natural bank is no quay
            run, m = 0.0, i
            while m in seg and run < 15.0:
                run, m = run + math.dist(p[m], p[(m + 1) % n]), (m + 1) % n
            while run < 15.0 and i != m:
                del seg[i]
                i = (i + 1) % n
        for i, (nx, ny, zw, zb) in seg.items():
            q = [seg[k][3] if k in seg and abs(seg[k][3] - zb) < 1.5 else zb for k in ((i - 1) % n, (i + 1) % n)]
            out.append((p[i], p[(i + 1) % n], (nx, ny), (zb + q[0]) / 2, (zb + q[1]) / 2, zw))
    return out


def quay_snap(g, quays, front):
    """The ground's points on both sides of a quay wall, moved to it: {(j, i): (x, y)}. The survey's grid drops from the
    bank to the bed over a whole cell, which stands out in front of the wall as a row of earth wedges."""
    nx, ny, st, x0, y0, wet = g["nx"], g["ny"], g["step"], g["x0"], g["y0"], g["wet"]
    w = np.pad(wet, 1, mode="edge")
    near = np.zeros_like(w)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            near |= np.roll(np.roll(w, dj, 0), di, 1) != w
    near, best, to = near[1:-1, 1:-1], {}, {}
    for (ax, ay), (bx, by), (ux, uy), _, _, _ in quays:
        L2, pad = (bx - ax) ** 2 + (by - ay) ** 2, 1.5 * st
        for j in range(max(0, int((min(ay, by) - pad - y0) / st)), min(ny, int((max(ay, by) + pad - y0) / st) + 2)):
            for i in range(max(0, int((min(ax, bx) - pad - x0) / st)), min(nx, int((max(ax, bx) + pad - x0) / st) + 2)):
                if near[j, i]:
                    x, y = x0 + i * st, y0 + j * st
                    t = min(1.0, max(0.0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L2))
                    px, py = ax + t * (bx - ax), ay + t * (by - ay)
                    d = math.hypot(x - px, y - py)
                    if d < pad and d < best.get((j, i), 1e9):
                        k = 0.06 if wet[j, i] else 0.46
                        best[(j, i)], to[(j, i)] = d, (px + ux * k, py + uy * k)
    for c, (x, y) in to.items():                      # the shore turns within a cell: behind its other walls too
        for _ in range(4):
            h, px, py, ux, uy = front(x, y)
            if wet[c] or h > 0.2 or abs(h) > 9:
                break
            x, y = px + ux * 0.46, py + uy * 0.46
        to[c] = (x, y)
    return to


def quay_front(quays, cell=12.0):
    """front(x, y): how far a point lies behind (+) or in front of (-) the nearest quay wall, that wall's nearest point
    and its unit vector to the land."""
    box, ends = {}, {}
    for q in quays:
        (ax, ay), (bx, by) = q[0], q[1]
        for e in ((round(ax, 1), round(ay, 1)), (round(bx, 1), round(by, 1))):
            ends[e] = ends.get(e, 0) + 1
        for i in range(int((min(ax, bx) - 9) // cell), int((max(ax, bx) + 9) // cell) + 1):
            for j in range(int((min(ay, by) - 9) // cell), int((max(ay, by) + 9) // cell) + 1):
                box.setdefault((i, j), []).append((ax, ay, bx - ax, by - ay, q[2][0], q[2][1]))

    def front(x, y):
        best, side, w = 1e9, 0.0, (x, y, 0.0, 0.0)
        for ax, ay, dx, dy, ux, uy in box.get((int(x // cell), int(y // cell)), ()):
            t = min(1.0, max(0.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            ex, ey = x - ax - t * dx, y - ay - t * dy
            d, h = math.hypot(ex, ey), ex * ux + ey * uy
            if d < best - 0.02 or d < best + 0.02 and abs(h) > abs(side):      # at a corner the wall the point faces decides
                best, side, w = min(d, best), h, (x - ex, y - ey, ux, uy)
        if ends.get((round(w[0], 1), round(w[1], 1))) == 1:      # past the end of a wall the natural bank goes on: nothing is lowered there
            side = 0.0
        return (side, *w)
    return front


def hold_ground(walls):
    """For quay walls a project builds itself (neighbours.py): the ground's slope from the bank to the bed moves behind them,
    or it stands out in front as a row of earth wedges. walls: [((x, y), (x, y), (ux, uy))], the wall's foot line and its unit
    vector to the land. Call it once with every piece, after pf_city.build. Returns how many ground points moved."""
    g, o = (pf.TERRAIN or {}).get("fine"), bpy.data.objects.get("ground")
    walls = [(tuple(a), tuple(b), tuple(u), 0.0, 0.0, 0.0) for a, b, u in walls if math.dist(a, b) > 0.05]
    if not g or o is None or "wet" not in g or not walls:
        return 0
    to, nx, vs = quay_snap(g, walls, quay_front(walls)), g["nx"], o.data.vertices      # the fine grid's points come first in the mesh
    for (j, i), (x, y) in to.items():
        vs[j * nx + i].co.x, vs[j * nx + i].co.y = x, y
    pf.KEEP.update((round(x * 10), round(y * 10)) for x, y in to.values())
    o.data.update()
    pf.log("terrain: %d ground points moved behind %d piece(s) of the project's own quay wall" % (len(to), len(walls)))
    return len(to)


def terrain_ground(mp, mat, R, quays=()):
    """The ground as the terrain: the fine grid over the radius, the coarse one round it (its cells under the fine
    grid left out) and the world beyond at the coarse grid's edge height. Under water the bed is a little below the
    surface."""
    T = pf.TERRAIN
    bm = bmesh.new()
    fine, step, low, front = T.get("fine"), [], 0, quay_front(quays)
    for key in ("fine", "coarse"):
        g = T.get(key)
        if not g:
            continue
        nx, ny, st, x0, y0 = g["nx"], g["ny"], g["step"], g["x0"], g["y0"]
        sc = T["scale"]
        to = quay_snap(g, quays, front) if quays and key == "fine" and "wet" in g else {}
        pf.KEEP.update((round(x * 10), round(y * 10)) for x, y in to.values())
        vs = [[bm.verts.new((*to.get((j, i), (x0 + i * st, y0 + j * st)), float(g["bed"][j, i]) * sc)) for i in range(nx)] for j in range(ny)]
        for j in range(ny - 1):
            for i in range(nx - 1):
                if key == "coarse" and fine:
                    fx0, fy0 = fine["x0"], fine["y0"]
                    fx1, fy1 = fx0 + (fine["nx"] - 1) * fine["step"], fy0 + (fine["ny"] - 1) * fine["step"]
                    ax, ay = x0 + i * st, y0 + j * st
                    if ax >= fx0 and ay >= fy0 and ax + st <= fx1 and ay + st <= fy1:
                        continue
                for q in (((j, i), (j, i + 1), (j + 1, i + 1)), ((j, i), (j + 1, i + 1), (j + 1, i))):      # split on the diagonal pf.gz samples
                    v = [vs[b][a] for b, a in q]
                    if to and any(c in to for c in q) and not all(g["wet"][c] for c in q):
                        c = [k.co for k in v]
                        m = [((c[k].x + c[k - 1].x) / 2, (c[k].y + c[k - 1].y) / 2) for k in range(3)]
                        if any(front(*k)[0] < -0.2 for k in m) and all(c in to or g["wet"][max(0, c[0] - 1):c[0] + 2, max(0, c[1] - 1):c[1] + 2].all() for c in q):         # it cuts across a corner of the water: down to the bed with it,
                            top, cap = max(k.z for k, o in zip(c, q) if not g["wet"][o]), []        # and the bank's part of it stays up
                            for k in range(3):
                                for (x, y), wet, z in ((m[k], True, top), ((c[k].x, c[k].y), g["wet"][q[k]], c[k].z)):
                                    h, px, py, ux, uy = front(x, y)
                                    if (x, y) == m[k] and h > -0.2:
                                        continue
                                    if h < 0.0:
                                        x, y = px + ux * 0.06, py + uy * 0.06
                                    cap.append((x, y, top if wet else z))
                            pf.KEEP.update((round(x * 10), round(y * 10)) for x, y, _ in cap)
                            lo = min(k.z for k in c)
                            v = [bm.verts.new((k.x, k.y, min(k.z, lo))) for k in c]
                            cv = [bm.verts.new(k) for k in cap]
                            for k in range(1, len(cv) - 1):
                                step.append(len(bm.faces))
                                bm.faces.new((cv[0], cv[k], cv[k + 1]))
                            low += 1
                        step.append(len(bm.faces))          # the drop behind a quay wall: flat, or it would darken the bank's edge
                    bm.faces.new(v)
    g = T.get("coarse") or fine
    edge = float(np.median(np.concatenate([g["z"][0], g["z"][-1], g["z"][:, 0], g["z"][:, -1]]))) * T["scale"] - 0.3
    if "wet" in g:                                        # a coast: past the grid the world is mostly sea, not the median hillside
        zb, wb = (np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]) for a in (g["z"], g["wet"]))
        if wb.mean() > 0.3:
            edge = min(edge, float(np.median(zb[wb])) * T["scale"] - 1.5)
    e0, e1 = g["x0"], g["x0"] + (g["nx"] - 1) * g["step"]
    f0, f1 = g["y0"], g["y0"] + (g["ny"] - 1) * g["step"]
    ring = [(-R, -R), (R, -R), (R, R), (-R, R)]
    inner = [(e0, f0), (e1, f0), (e1, f1), (e0, f1)]
    ov = [bm.verts.new((x, y, edge)) for x, y in ring]
    iv = [bm.verts.new((x, y, edge)) for x, y in inner]
    for k in range(4):
        bm.faces.new((ov[k], ov[(k + 1) % 4], iv[(k + 1) % 4], iv[k]))
    nf = len(bm.faces)
    o = pf.mesh_obj("ground", bm, [mat], smooth=True)
    for k in step:
        f = o.data.polygons[k]
        f.use_smooth = False
        if f.normal.z < -0.001:                           # moved past each other, the points turned it upside down
            f.flip()
    if quays:
        pf.log("terrain: %d piece(s) of quay wall, %d ground faces beside them, %d laid on the bed" % (len(quays), len(step), low))
    pf.log("terrain: ground mesh %d faces, world beyond at %.1f m" % (nf, edge))


def ground(mp):
    R = max(mp.FR * 6.0, 200000.0)          # past the horizon of a camera 2 km up: no edge of the world in the frame
    quays = quay_walls(mp)
    if pf.TERRAIN:
        terrain_ground(mp, look.mat_ground(mp.R, mp.FR), R, quays)
    else:
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=R)
        pf.mesh_obj("ground", bm, [look.mat_ground(mp.R, mp.FR)])
    lake = look.mat_water("water", tuple(cfg("region.water")), float(cfg("region.water_rough", 0.05)), float(cfg("region.water_wave", 2.0)))
    sea = look.mat_water("sea", tuple(cfg("region.sea")), 0.12, 0.6)
    if mp.water or mp.waterways:
        bm = bmesh.new()
        pf.SPANS.clear()
        levels = [foam_level(kd, nm, kd == "river" and k in pf.TIDAL) for k, (kd, nm) in enumerate(mp.water_tags)]
        steps = sorted(set(levels) | {0})
        for k, p in enumerate(mp.water):
            n0, f0 = len(bm.verts), len(bm.faces)
            pf.fill(bm, p, 0.10)
            pf.SPANS.append((n0, len(bm.verts), k))
            bm.faces.ensure_lookup_table()
            for i in range(f0, len(bm.faces)):
                bm.faces[i].material_index = steps.index(levels[k])
        for w in mp.waterways:
            pf.ribbon(bm, thin(w["p"], 4.0), w["w"] / 2, 0.09)
        pf.mesh_obj("water", bm, [lake if not s else look.mat_water("water_foam%d" % s, tuple(cfg("region.water")), float(cfg("region.water_rough", 0.05)), float(cfg("region.water_wave", 2.0))) for s in steps])
    if mp.sea:
        bm = bmesh.new()
        for p in mp.sea:
            pf.fill(bm, p, 0.10)
        pf.mesh_obj("sea", bm, [sea])
    if mp.islands:
        bm = bmesh.new()
        for p in mp.islands:
            pf.fill(bm, p, 0.13)
        pf.mesh_obj("islands", bm, [pf.tex_mat("island_ground", "leafy_grass", 3.5, (0.55, 0.95, 0.40), (0.10, 0.15, 0.05))])
    shore = cfg("region.shore", "soft")
    bm = bmesh.new()
    for p in mp.water + mp.sea:
        n = len(p)
        for i in range(n):
            (x0, y0), (x1, y1) = p[i], p[(i + 1) % n]
            if max(x0 * x0 + y0 * y0, x1 * x1 + y1 * y1) > (mp.R * 1.1) ** 2 or math.hypot(x1 - x0, y1 - y0) < 0.3:
                continue
            ex, ey = (y0 - y1) / math.hypot(x1 - x0, y1 - y0) * 5.0, (x1 - x0) / math.hypot(x1 - x0, y1 - y0) * 5.0
            if mp.in_water((x0 + x1) / 2 + ex, (y0 + y1) / 2 + ey) and mp.in_water((x0 + x1) / 2 - ex, (y0 + y1) / 2 - ey):
                continue                                        # a seam between two pieces of one river, not a shore
            if shore == "wall" and pf.TERRAIN:                 # built from quay_walls below
                continue
            elif shore == "wall":
                pf.wall(bm, [(x0, y0), (x1, y1)], 0.0, 0.0, 1.0)
            else:                                               # a damp margin just outside the waterline
                L = math.hypot(x1 - x0, y1 - y0)
                nx, ny = -(y1 - y0) / L, (x1 - x0) / L
                if mp.in_water((x0 + x1) / 2 + nx * 2.5, (y0 + y1) / 2 + ny * 2.5):
                    nx, ny = -nx, -ny
                pf.ribbon(bm, [(x0 + nx * 1.4, y0 + ny * 1.4), (x1 + nx * 1.4, y1 + ny * 1.4)], 1.6, 0.02, ext=True)
    for (x0, y0), (x1, y1), (nx, ny), h0, h1, zw in quays:     # a wall from under the water up to the bank, and its coping
        w = float(cfg("region.quay_top", 0.5))
        q = [(x0, y0, zw - 0.6), (x1, y1, zw - 0.6), (x1, y1, h1 + 0.4), (x0, y0, h0 + 0.4),
             (x1 + nx * w, y1 + ny * w, h1 + 0.4), (x0 + nx * w, y0 + ny * w, h0 + 0.4), (x1 + nx * w, y1 + ny * w, h1 - 0.3), (x0 + nx * w, y0 + ny * w, h0 - 0.3)]
        v = [bm.verts.new(c) for c in q]
        for f in ((0, 1, 2, 3), (3, 2, 4, 5), (5, 4, 6, 7)):
            bm.faces.new([v[k] for k in (f if (x1 - x0) * ny - (y1 - y0) * nx > 0 else f[::-1])])
    if len(bm.faces):
        pf.mesh_obj("shore", bm, [look.mat_embankment(sorted(q[5] for q in quays)[len(quays) // 2] if quays else 0.0) if shore == "wall" else pf.simple_mat("shore_mud", (0.11, 0.10, 0.075), 0.55, bump=0.2)])
    else:
        bm.free()


def wet_runs(mp, p, step=5.0):
    """Stretches of a polyline that cross water: [(start, end distance along it)]."""
    L, s, runs, a = length(p), 0.0, [], None
    while s <= L:
        x, y, _ = walk(p, s)
        if mp.in_water(x, y):
            a = s if a is None else a
        elif a is not None:
            runs.append((a, s))
            a = None
        s += step
    if a is not None:
        runs.append((a, L))
    return [(max(0.0, a - 4.0), min(L, b + 4.0)) for a, b in runs if b - a >= step]


def sub(p, a, b, step=4.0):
    out, s = [], a
    while s < b:
        out.append(walk(p, s)[:2])
        s += step
    out.append(walk(p, b)[:2])
    return out


def hull2(pts):
    pts = sorted(set((round(x, 2), round(y, 2)) for x, y in pts))
    if len(pts) < 3:
        return pts
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def slab_decks(bm, bridges):
    """One solid slab under every bridge: parallel carriageways and footways of one bridge (Pont d'Iena has two roads and three footways)
    leave water between their strips. Runs that lie close together share a slab: the hull of their edges, a little wider."""
    n = len(bridges)
    par = list(range(n))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for i in range(n):
        for j in range(i + 1, n):
            if bridges[i][0] == 2 or bridges[j][0] == 2:
                continue
            lim = (bridges[i][1] + bridges[j][1]) / 2 + 4.0
            if any(math.hypot(a[0] - b[0], a[1] - b[1]) < lim for a in bridges[i][2] for b in bridges[j][2]):
                par[find(i)] = find(j)
    groups = {}
    for i in range(n):
        if bridges[i][0] != 2:
            groups.setdefault(find(i), []).append(i)
    for ids in groups.values():
        if len(ids) < 2:
            continue
        pts = []
        for i in ids:
            hw = bridges[i][1] / 2 + 0.5
            for x, y in bridges[i][2]:
                pts += [(x + hw * math.cos(a), y + hw * math.sin(a)) for a in (0, 1.0472, 2.0944, 3.1416, 4.1888, 5.236)]
        h = hull2(pts)
        if len(h) < 3:
            continue
        area = abs(sum(h[k][0] * h[(k + 1) % len(h)][1] - h[(k + 1) % len(h)][0] * h[k][1] for k in range(len(h)))) / 2
        strips = sum(sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(bridges[i][2], bridges[i][2][1:])) * (bridges[i][1] + 1.0) for i in ids)
        if area <= 2.2 * strips:                    # a hull much larger than its strips joined two different bridges: leave those as they are
            pf.fill(bm, h, 0.02, 0)         # well under the ribbons (0.15 and up): asphalt and paving stay on top


OPEN_SEA = ("harbour", "bay", "sea", "strait", "ocean", "fjord", "sound")


def foam_level(kind, name, tidal=False):
    """Shore foam of one water body on the page, 0 to 100: the open sea breaks on its shore, a tidal river laps faintly at
    its walls, a lake, a canal, a pool and every other river lie calm. place.json region.shore_foam overrides: one number
    (0 to 1) for all water, or a table by the body's mapped name or kind ("sea", "harbour", "river", "lake"...)."""
    o = cfg("region.shore_foam")
    if isinstance(o, dict):
        o = o.get(name, o.get(kind))
    if o is None:
        o = 1.0 if kind in OPEN_SEA else 0.35 if tidal else 0.0
    return int(round(100 * min(max(float(o), 0.0), 1.0)))


def straighten(pts, tol=0.06):
    """The polyline without the points that lie within tol of the line through their neighbours."""
    if len(pts) < 3:
        return pts
    keep, stack = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        (ax, ay), (bx, by) = pts[i], pts[j]
        L = math.hypot(bx - ax, by - ay)
        far, at = tol, None
        for k in range(i + 1, j):
            x, y = pts[k]
            d = abs((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / L if L > 1e-6 else math.hypot(x - ax, y - ay)
            if d > far:
                far, at = d, k
        if at is not None:
            keep.add(at)
            stack += [(i, at), (at, j)]
    return [pts[k] for k in sorted(keep)]


def pavement(bm, run, off, side):
    """One unbroken pavement along a stretch of street: the paving and its kerb as one strip each, the pieces sharing their
    corners (mitred). Loose 4 m quads were thinned by the page's exporter into diamonds and slivers on the grass."""
    run = straighten(run)
    if len(run) < 2:
        return
    nrm = []
    for (x0, y0), (x1, y1) in zip(run, run[1:]):
        L = math.hypot(x1 - x0, y1 - y0) or 1.0
        nrm.append((-(y1 - y0) / L, (x1 - x0) / L))
    mit = []
    for i in range(len(run)):
        a, b = nrm[max(i - 1, 0)], nrm[min(i, len(nrm) - 1)]
        mx, my = a[0] + b[0], a[1] + b[1]
        d = max(mx * a[0] + my * a[1], 0.6)          # 0.6: a hairpin does not shoot a corner far off
        mit.append((mx / d, my / d))
    at = lambda o, z: [bm.verts.new((x + mx * o, y + my * o, z)) for (x, y), (mx, my) in zip(run, mit)]
    rows = [(at(off - 1.0, 0.15), at(off + 1.0, 0.15), 2), (at(off - side * 1.0, 0.05), at(off - side * 1.0, 0.15), 3)]
    for lo, hi, mat in rows:
        for i in range(len(run) - 1):
            bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i])).material_index = mat


def over_water(mp, a):
    """A mapped pier or landing stage that stands in the water (not a paved quay, and not the outline of a road bridge)."""
    p = a["p"]
    if min(math.hypot(*q) for q in p) > mp.R * 1.05:
        return False
    bb = a["bb"]
    S = [(bb[0] + (bb[2] - bb[0]) * (i + 0.5) / 12, bb[1] + (bb[3] - bb[1]) * (j + 0.5) / 12) for i in range(12) for j in range(12)]
    S = [q for q in S if inside(p, *q)] or [(q[0], q[1]) for q in p]
    if sum(mp.in_water(*q) for q in S) < 0.6 * len(S):
        return False
    return not any(r["bridge"] and not r["foot"] and any(inside(p, x, y) for x, y, *_ in dense(r["p"], 8.0)) for r in mp.roads)


def nearest_land(mp, pts, reach=45.0):
    """(metres, point on the outline, point on land) of the shortest way ashore from an outline, or None."""
    best = None
    for x, y, *_ in dense(pts + pts[:1], 3.0):
        for k in range(24):
            c, s = math.cos(math.tau * k / 24), math.sin(math.tau * k / 24)
            d = 1.0
            while d < (best[0] if best else reach):
                if not mp.in_water(x + c * d, y + s * d):
                    best = (d, (x, y), (x + c * (d + 2.0), y + s * (d + 2.0)))
                    break
                d += 1.0
    return best


def piers(mp):
    """A pier that touches the bank stands on piles. One that does not is a pontoon: a hull floating at the water with a
    gangway to the nearest bank and the dolphins (posts) that hold it."""
    if not mp.piers:
        return
    bm = bmesh.new()
    n_pier = n_pont = 0
    for p in mp.piers:
        cx, cy = centroid(p)
        wz = (pf.gz(cx, cy, "z") if pf.TERRAIN else 0.0) + 0.10
        ashore = any(not mp.in_water(x, y) for x, y, *_ in dense(p + p[:1], 3.0))
        top, bot = wz + (1.3 if ashore else 0.9), wz + (0.9 if ashore else -0.4)

        def post(x, y, r, z0, z1, mat):
            c = [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]
            pf.wall(bm, c + c[:1], 0.0, z0, z1, mat)
            pf.fill(bm, c, z1, mat)
        pf.fill(bm, p, top, 0)
        pf.wall(bm, p + p[:1], 0.0, bot, top, 1)
        if ashore:
            n_pier += 1
            for x, y, *_ in (dense(p + p[:1], 9.0) if math.hypot(cx, cy) < mp.R * 0.6 else ()):
                post(x, y, 0.2, wz - 0.8, top - 0.05, 2)
        else:
            n_pont += 1
            for x, y in p[::max(1, len(p) // 4)]:
                post(x + (cx - x) * 0.05, y + (cy - y) * 0.05, 0.3, wz - 0.8, wz + 2.6, 2)
            way = nearest_land(mp, p)
            if way:
                _, (ax, ay), (bx, by) = way
                zb = (pf.gz(bx, by) if pf.TERRAIN else 0.0) + 0.2
                L = math.hypot(bx - ax, by - ay)
                nx, ny = -(by - ay) / L, (bx - ax) / L
                v = [bm.verts.new((x + nx * o, y + ny * o, z)) for x, y, z, o in ((ax, ay, top + 0.02, -1.1), (bx, by, zb, -1.1), (bx, by, zb, 1.1), (ax, ay, top + 0.02, 1.1))]
                bm.faces.new(v).material_index = 0
                for o in (-1.1, 1.1):                   # hand rails
                    v = [bm.verts.new((x + nx * o, y + ny * o, z)) for x, y, z in ((ax, ay, top + 0.9), (bx, by, zb + 0.9), (bx, by, zb + 1.02), (ax, ay, top + 1.02))]
                    bm.faces.new(v).material_index = 2
    pf.mesh_obj("piers", bm, [pf.simple_mat("pier_deck", (0.26, 0.23, 0.19), 0.85), pf.simple_mat("pontoon_hull", (0.07, 0.08, 0.09), 0.55, 0.3),
                              pf.simple_mat("pier_pile", (0.08, 0.065, 0.05), 0.9)])
    pf.log("piers: %d on piles, %d floating pontoon(s)" % (n_pier, n_pont))


def car_parks(mp):
    return sorted((a for a in mp.areas if a["k"] == "parking" and not a["far"]), key=lambda a: min(x * x + y * y for x, y in a["p"]))


def parking_bays(mp, a):
    """Where cars stand on a mapped car park: [(x, y, heading across the row, row number)], rows along the long side,
    back to back between driving aisles, 2.6 by 5 m a bay; none on a building, a mapped road or outside the outline."""
    cx, cy, w, d, rot = obb(a["p"])
    if d > w:
        w, d, rot = d, w, rot + math.pi / 2
    c, s = math.cos(rot), math.sin(rot)
    rows, v = [], -d / 2 + 2.6
    if d < 12.0:
        rows = [0.0]
    while d >= 12.0 and v <= d / 2 - 2.4:
        rows.append(v)
        v += 11.0 if len(rows) % 2 else 5.0          # one row, the aisle, then two back to back, the aisle
    out = []
    for j, v in enumerate(rows):
        u = -w / 2 + 2.0
        while u < w / 2 - 1.3:
            x, y = cx + u * c - v * s, cy + u * s + v * c
            ends = [(x - e * s, y + e * c) for e in (-2.2, 0.0, 2.2)]
            road = mp.road_near(x, y, drive_only=True)
            if all(inside(a["p"], *q) and not mp.in_building(*q) and not mp.in_water(*q) for q in ends) and (road is None or road[0] > 1.0):
                out.append((x, y, rot + math.pi / 2, j))
            u += 2.6
    return out


def surfaces(mp):
    """Streets, footpaths, pavements, lane lines, bridges over water, railways, parks, pitches, car parks, plazas."""
    asphalt = pf.tex_mat("asphalt", "asphalt_02", 5.0, (0.62, 0.62, 0.64), (0.05, 0.05, 0.055))
    paint = pf.simple_mat("road_paint", (0.55, 0.55, 0.52), 0.7)
    paver = pf.tex_mat("paver", "interlocking_concrete_pavers", 2.4, (0.95, 0.92, 0.88), (0.34, 0.31, 0.27))
    concrete = pf.simple_mat("bridge_concrete", (0.48, 0.47, 0.44), 0.85, bump=0.15)
    bm, bridges = bmesh.new(), []
    up = bmesh.new()                       # streets and tracks the engine draws on a modelled deck (decks "draw": true)
    for r in (dict(r, p=q) for r in mp.roads for q in mp.off_deck(r["p"])):
        zr, kr = 0.045 if r["foot"] else 0.06 + 0.002 * (r["id"] % 5), 2 if r["foot"] else 0
        runs = wet_runs(mp, r["p"]) if (r["w"] >= 3.0 or r["foot"]) else []
        if not runs:
            pf.ribbon(bm, r["p"], r["w"] / 2, zr, kr)
            continue
        pos = 0.0                                               # the street itself stops at the water: the bridge deck carries it (a ribbon over the river would lie under the deck, coplanar with it)
        for a, b in runs + [(length(r["p"]), length(r["p"]))]:
            if a - pos > 1.0:
                pf.ribbon(bm, sub(r["p"], pos, a), r["w"] / 2, zr, kr)
            pos = b
        for a, b in runs:
            bridges.append((1 if r["foot"] else 0, r["w"], sub(r["p"], a, b)))
    if mp.decks:
        for r in mp.roads:
            for d, q, _ in mp.on_deck(r["p"]):
                if d and d["draw"]:
                    pf.ribbon(up, q, r["w"] / 2, 0.06, 2 if r["foot"] else 0, ext=False)
                    if not r["foot"] and r["w"] >= 6.5:
                        for i in range(0, len(q) - 1, 2):
                            pf.ribbon(up, q[i:i + 2], 0.08, 0.08, 1, ext=False)
    for r in mp.drive:
        L = length(r["p"])
        if r["w"] >= 6.5:                                       # dashed centre line
            k = 2.0
            while k < L - 4:
                x0, y0, a = walk(r["p"], k)
                if not mp.deck_at(x0, y0):
                    pf.ribbon(bm, [(x0, y0), (x0 + 3 * math.cos(a), y0 + 3 * math.sin(a))], 0.08, 0.08, 1, ext=False)
                k += 10.0
        if r["k"] in ("motorway", "motorway_link", "trunk"):
            continue
        for side in (1, -1):                                    # pavements, broken where another street joins
            off, k, run = side * (r["w"] / 2 + 1.05), 0.0, []
            while k < L:
                x0, y0, a = walk(r["p"], k)
                x1, y1, _ = walk(r["p"], min(k + 4.0, L))
                mx, my = (x0 + x1) / 2 - math.sin(a) * off, (y0 + y1) / 2 + math.cos(a) * off
                k += 4.0
                if mx * mx + my * my > (mp.R * 1.05) ** 2 or mp.in_water(mx, my) or mp.in_building(mx, my) or mp.deck_at((x0 + x1) / 2, (y0 + y1) / 2) or \
                        any(math.hypot(mx - qx, my - qy) < hw + 1.2 and not foot and mp.roads[rid]["key"] != r["key"]
                            for qx, qy, hw, _, foot, rid in mp.groad.near(mx, my)):
                    pavement(bm, run, off, side)
                    run = []
                    continue
                if run and math.dist(run[-1], (x0, y0)) > 0.05:      # a bend inside the last step
                    run.append((x0, y0))
                run = run or [(x0, y0)]
                run.append((x1, y1))
            pavement(bm, run, off, side)
    lines = 0
    for a in car_parks(mp):                                     # painted bays on the car parks
        for x, y, h, _ in parking_bays(mp, a):
            if lines >= 2500:
                break
            px, py = x + 1.3 * math.sin(h), y - 1.3 * math.cos(h)
            pf.ribbon(bm, [(px - 2.3 * math.cos(h), py - 2.3 * math.sin(h)), (px + 2.3 * math.cos(h), py + 2.3 * math.sin(h))], 0.05, 0.08, 1, ext=False)
            lines += 1
    pf.mesh_obj("roads", bm, [asphalt, paint, paver, pf.simple_mat("kerb", (0.5, 0.5, 0.47), 0.8)])
    if mp.rails:
        ballast = pf.tex_mat("ballast", "gravel_stones", 2.0, (0.80, 0.72, 0.64), (0.23, 0.20, 0.17), bump=0.6)
        bm = bmesh.new()
        total = sum(length(r["p"]) for r in mp.rails)
        for r in mp.rails if mp.decks else ():
            for d, q, _ in mp.on_deck(r["p"]):
                if d and d["draw"]:
                    for sd in (-0.7175, 0.7175):
                        pf.ribbon(up, q, 0.075, 0.19, 3, off=sd, ext=False)
        for r in (dict(r, p=q) for r in mp.rails for q in mp.off_deck(r["p"])):
            tram = r["k"] in ("tram", "light_rail")
            g = 0.7175 if not tram else 0.7175
            if not tram:
                pf.ribbon(bm, r["p"], 2.5, 0.04, 0)
                pf.ribbon(bm, r["p"], 1.7, 0.12, 0)
            for sd in (-g, g):
                pf.ribbon(bm, r["p"], 0.075, 0.19 if not tram else 0.07, 1, off=sd)
                pf.ribbon(bm, r["p"], 0.036, 0.30 if not tram else 0.085, 3, off=sd)
            if not tram and total < 25000:
                L, k = length(r["p"]), 0.3
                while k < L:
                    x, y, a = walk(r["p"], k)
                    if x * x + y * y < (mp.R * 0.8) ** 2:
                        ca, sa = math.cos(a) * 0.125, math.sin(a) * 0.125
                        pf.ribbon(bm, [(x - ca, y - sa), (x + ca, y + sa)], 1.3, 0.165, 2, ext=False)
                    k += 0.65
            for a, b in wet_runs(mp, r["p"]):
                bridges.append((2, 4.4, sub(r["p"], a, b)))
        pf.mesh_obj("rails", bm, [ballast, pf.simple_mat("rail", (0.10, 0.08, 0.07), 0.5, 0.6), pf.simple_mat("sleeper", (0.40, 0.39, 0.36), 0.9),
                                  pf.simple_mat("rail_head", (0.45, 0.44, 0.42), 0.25, 0.9)])
    if bridges:
        bm = bmesh.new()
        slab_decks(bm, bridges)
        for kind, w, run in bridges:
            hw = w / 2
            if kind == 2:
                pf.ribbon(bm, run, hw, 0.14, 3)
                for sd in (1, -1):
                    pf.wall(bm, run, sd * hw, 0.0, 0.85, 3)
            else:
                pf.ribbon(bm, run, hw + 0.5, 0.15, 0)
                pf.ribbon(bm, run, hw, 0.165, 2 if kind else 1)
                for sd in (1, -1):
                    pf.wall(bm, run, sd * (hw + 0.5), 0.0, 1.05, 0)
                    pf.wall(bm, run, sd * (hw + 0.3), 0.165, 1.05, 0)
                    pf.ribbon(bm, run, 0.1, 1.05, 0, off=sd * (hw + 0.4))
        pf.mesh_obj("bridges", bm, [concrete, asphalt, paver, pf.simple_mat("girder", (0.10, 0.11, 0.12), 0.6, 0.5)])
    mp.bridges = bridges
    if len(up.faces):                      # not draped: it takes the deck's height, not the ground's
        for v in up.verts:
            u = mp.deck_under(v.co.x, v.co.y)
            v.co.z += u[1] if u else 0.0
        pf.mesh_obj("deck_ways", up, [asphalt, paint, paver, pf.simple_mat("rail", (0.10, 0.08, 0.07), 0.5, 0.6)])
    else:
        up.free()
    grass = look.mat_lawn()
    mats = [grass, paver, pf.simple_mat("court", (0.04, 0.17, 0.26), 0.6), look.mat_water("pool", (0.04, 0.22, 0.30), 0.05, 0.3),
            pf.tex_mat("sand", "sand_01", 3.0, (1.0, 0.95, 0.85), (0.55, 0.47, 0.33), bump=0.3), asphalt,
            pf.simple_mat("woodland_floor", (0.05, 0.075, 0.025), 0.9, bump=0.3), pf.simple_mat("farmland", (0.20, 0.19, 0.09), 0.9, bump=0.2),
            pf.simple_mat("gravel", (0.30, 0.285, 0.26), 0.95, bump=0.3)]          # a building site: graded gravel and compacted fill, not the bare land round it
    idx = {"park": 0, "grass": 0, "pitch": 0, "plaza": 1, "pier": 1, "pool": 3, "sand": 4, "parking": 5, "forest": 6, "scrub": 6, "wetland": 6, "farm": 7, "construction": 8}
    # areas.skip: land-use kinds left to the bare ground colour (region.ground) instead of a draped fill. On a wooded
    # mountainside (Machu Picchu) the forest and scrub polygons cover whole slopes, and cutting them to the terrain grid
    # made 16 million faces; their trees are planted either way.
    skip = set(cfg("areas.skip", []) or [])
    bm, mp.piers = bmesh.new(), []
    for a in mp.areas:
        if a["k"] not in idx or a["k"] in skip:
            continue
        if a["k"] == "pier" and over_water(mp, a):
            mp.piers.append(a["p"])          # built by piers(): a slab draped on the river lay on the water like a white bar
            continue
        mat = idx[a["k"]]
        if a["k"] == "pitch" and a.get("sport") in ("tennis", "basketball", "multi", "netball", "volleyball"):
            mat = 2
        pf.fill_ground(bm, thin(a["p"], 8.0) if a["far"] else a["p"], (0.1 if mat == 3 else 0.035 if mat != 6 else 0.02) - (0.012 if a["far"] else 0.0), mat,
                       dry=a["k"] not in ("pool", "pier"))
    if len(bm.faces):
        pf.mesh_obj("areas", bm, mats)
    else:
        bm.free()
    piers(mp)


def build(seed=1, keep_out=()):
    """The whole place except the landmark. keep_out: [(x, y, r)] discs the landmark claims. Returns (map, blocks, trees)."""
    path = os.path.join(pf.PROJECT, "map", "osm.json")
    if not os.path.exists(path):
        raise SystemExit("pf: no map yet. Run: pf map %s" % pf.PROJECT)
    rng = random.Random(seed)
    mp = Map(path)
    mp.keep_out += [tuple(k) for k in keep_out]
    pf.LAKES[:] = [[tuple(q[:2]) for q in p] for p in mp.water]
    pf.SEAS[:], pf.ISLES[:] = [[tuple(q[:2]) for q in p] for p in mp.sea], [[tuple(q[:2]) for q in p] for p in mp.islands]
    pf.terrain_dry(mp.in_water)
    pf.log("map: %d buildings, %d roads, %d rails, %d water, sea %d, radius %.0f m, far %.0f m (%s)" % (
        len(mp.buildings), len(mp.roads), len(mp.rails), len(mp.water), len(mp.sea), mp.R, mp.FR, "mapped" if mp.has_far else "procedural"))
    ground(mp)
    surfaces(mp)
    B = Blocks()
    n = osm_buildings(mp, B, rng)
    trees = place_trees(mp, rng)
    greenery(mp, trees, rng)
    ni = infill(mp, B, trees, rng)
    nf = far_city(mp, B, trees, rng)
    pf.log("buildings: %d mapped, %d infill, %d far; trees %d" % (n, ni, nf, len(trees)))
    if n < 30 and ni == 0:
        pf.log("WARNING: almost nothing is mapped here and infill is off; set infill.density in place.json")
    return mp, B, trees


def deck_drape(mp, obj):
    """A bridge deck runs straight from its bank to the other bank: the 'dry' field has the river bed in it, so draping a deck on it
    put the deck on the water (and its layers coplanar). Each vertex rises by the line between the ground at both ends of the nearest run."""
    if obj is None or not pf.TERRAIN or not getattr(mp, "bridges", None):
        return
    import numpy as np
    me = obj.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    best = np.full(n, 1e18)
    add = np.zeros(n)
    for kind, w, run in mp.bridges:
        P = np.array(run, float)
        if len(P) < 2:
            continue
        seg = P[1:] - P[:-1]
        sl = np.hypot(seg[:, 0], seg[:, 1])
        cum = np.concatenate([[0.0], np.cumsum(sl)])
        tot = max(cum[-1], 1e-6)
        def bank(e, d):                 # the bank's height: the dry field sags towards the river bed at the water's edge, so look up to 24 m inland and keep the highest
            u = e - d
            u = u / max(float(np.hypot(*u)), 1e-6)
            return max(pf.gz(*(e + u * k)) for k in (0.0, 6.0, 12.0, 24.0))
        mid = P[len(P) // 2]
        zw = pf.gz(mid[0], mid[1], "z") + 1.5      # a deck clears the water by 1.5 m at least: a quay lower than the river's surface must not drag it into the water
        z0, z1 = max(bank(P[0], P[1]), zw), max(bank(P[-1], P[-2]), zw)
        xy = co[:, :2]
        box = (xy[:, 0] > P[:, 0].min() - w - 3) & (xy[:, 0] < P[:, 0].max() + w + 3) & (xy[:, 1] > P[:, 1].min() - w - 3) & (xy[:, 1] < P[:, 1].max() + w + 3)
        ids = np.where(box)[0]
        if not len(ids):
            continue
        V = xy[ids]
        d2 = np.full(len(ids), 1e18)
        fr = np.zeros(len(ids))
        for k in range(len(seg)):
            t = np.clip(((V - P[k]) @ seg[k]) / max(sl[k] ** 2, 1e-9), 0.0, 1.0)
            q = P[k] + t[:, None] * seg[k]
            dd = ((V - q) ** 2).sum(1)
            m = dd < d2
            d2[m] = dd[m]
            fr[m] = (cum[k] + t[m] * sl[k]) / tot
        ok = (d2 < best[ids]) & (d2 < (w + 3) ** 2)
        best[ids[ok]] = d2[ok]
        add[ids[ok]] = z0 + (z1 - z0) * fr[ok]
    miss = best > 1e17
    if miss.any():
        add[miss] = [pf.gz(x, y) for x, y in co[miss][:, :2]]
    co[:, 2] += add
    me.vertices.foreach_set("co", co.ravel())
    me.update()


def plaza_lawn(mp, obj):
    """A plaza mapped inside a park (the Parvis in the Trocadero gardens) has the park's lawn under it, and a park mapped
    round a lake has it over the water wherever a bank stands higher: drop the lawn, wood and field faces whose centre
    lies in a plaza or in water (islands stay)."""
    if obj is None:
        return 0
    import numpy as np
    polys = [np.array(a["p"], float) for a in mp.areas if a["k"] in ("plaza", "pier") and len(a["p"]) >= 3]
    lakes = [np.array([q[:2] for q in p], float) for p in mp.water if len(p) >= 3]
    if not polys and not lakes:
        return 0
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    gi = [i for i, m in enumerate(obj.data.materials) if m and m.name in ("grass", "woodland_floor", "farmland")]
    lawn = [i for i, m in enumerate(obj.data.materials) if m and m.name == "grass"]
    fs = [f for f in bm.faces if f.material_index in gi]
    if not fs:
        bm.free()
        return 0
    C = np.array([(f.calc_center_median().x, f.calc_center_median().y) for f in fs])
    inside = np.zeros(len(fs), bool)
    grass = np.array([f.material_index in lawn for f in fs])
    for n, P in enumerate(polys + lakes):
        m = (grass if n < len(polys) else True) & (C[:, 0] > P[:, 0].min()) & (C[:, 0] < P[:, 0].max()) & (C[:, 1] > P[:, 1].min()) & (C[:, 1] < P[:, 1].max())
        if not m.any():
            continue
        x, y = C[m, 0], C[m, 1]
        ins = np.zeros(m.sum(), bool)
        x0, y0 = P[-1]
        for x1, y1 in P:
            cross = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / ((y1 - y0) or 1e-12) + x0)
            ins ^= cross
            x0, y0 = x1, y1
        hit = np.where(m)[0][ins]
        inside[hit if n < len(polys) else [h for h in hit if mp.in_water(C[h, 0], C[h, 1])]] = True
    dead = [f for f, k in zip(fs, inside) if k]
    if dead:
        bmesh.ops.delete(bm, geom=dead, context="FACES")
        bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return len(dead)


def finish(mp, B, trees, rng):
    """After the landmark has claimed its ground: drop trees it displaced, then make the big meshes."""
    n0 = len(trees)
    pools = [(a["bb"], a["p"]) for a in mp.areas if a["k"] == "pool"]      # a pool lies in a park, and the park's trees stood in it
    trees = [t for t in trees if not mp.kept_out(t[0], t[1], 2.0) and not mp.in_water(t[0], t[1]) and not mp.in_building(t[0], t[1])
             and not any(b[0] <= t[0] <= b[2] and b[1] <= t[1] <= b[3] and inside(q, t[0], t[1]) for b, q in pools)]
    pf.log("self-check: %d tree(s) dropped (landmark ground, water or a building)" % (n0 - len(trees)))
    extra = list(getattr(mp, "extra_trees", None) or [])     # planted by landmark.py on its own ground: (x, y, z, scale, kind, rot)
    if extra:
        trees += [tuple(t) for t in extra]
        pf.log("landmark trees: %d planted by landmark.py" % len(extra))
    nbad, nrid, kinds, ex = B.floating()
    pf.log("self-check: roof riders %d, floating (base not on a roof below) %d %s%s" % (nrid, nbad, kinds, " e.g. " + str(ex) if nbad else ""))
    pf.check(nbad == 0, "%d roof rider(s) float above the roof below them %s" % (nbad, kinds))
    pf.check(n0 == 0 or (n0 - len(trees)) < 0.4 * n0, "%d of %d trees were dropped (landmark ground, water or a building): is a water polygon covering land?" % (n0 - len(trees), n0), hard=False)
    mp.tops = B.tops
    B.build("city", look.mat_buildings())
    if pf.TERRAIN:
        trees = [(t[0], t[1], t[2] + pf.gz(t[0], t[1]), *t[3:]) for t in trees]
    if trees:
        scatter("trees", trees, tree_protos({int(t[4]) for t in trees}))
    mp.lamps = street_lamps(mp, rng)
    if pf.TERRAIN:                      # everything laid flat on the ground follows it: streets on the dry field
        for name, field in (("roads", "dry"), ("areas", "dry"), ("rails", "dry"), ("grass_hedges", "dry"),
                            ("street_lamps", "dry"), ("islands", "dry"), ("water", "z"), ("sea", "z")) + ((("shore", "z"),) if cfg("region.shore", "soft") != "wall" else ()):
            pf.drape(bpy.data.objects.get(name), field, cut=name in ("roads", "areas", "rails", "grass_hedges", "islands"))
        for o in bpy.data.objects:
            if o.name.startswith("ll") and o.type == "LIGHT":
                pf.drape(o, keep_shape=True)
        lv, o = pf.sea_level(), bpy.data.objects.get("sea")
        if lv is not None and o is not None:                    # one height to the horizon, past the terrain's grids as well
            for v in o.data.vertices:
                v.co.z = lv * pf.TERRAIN["scale"] + 0.10
            o.data.update()
        o = bpy.data.objects.get("water")
        if o is not None:                                       # a point on the shore sits between water and bank: draped, it would climb the bank
            for a, b, k in pf.SPANS:
                if k in pf.LEVELS:
                    for n in range(a, b):
                        o.data.vertices[n].co.z = pf.LEVELS[k] * pf.TERRAIN["scale"] + 0.10
            o.data.update()
        deck_drape(mp, bpy.data.objects.get("bridges"))
        nlawn = plaza_lawn(mp, bpy.data.objects.get("areas"))
        if nlawn:
            pf.log("terrain: %d lawn faces under plazas and over water removed" % nlawn)
        nm = pf.sink_ground(bpy.data.objects.get("ground"), [bpy.data.objects.get(n) for n in ("roads", "areas", "rails", "islands")])
        pf.log("terrain: streets, water, trees and lamps laid on the ground; %d ground points lowered under them" % nm)
    return trees
