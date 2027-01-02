"""Lay the bazaar fronts along the four streets (from the mapped road lines) and list the mapped footprints they and the
palace replace. Writes landmark.lots and landmark.clear_rects into place.json."""
import json, math
d = json.load(open("map/osm.json"))
if "buildings_mapped" in d:                   # a second run starts again from the mapped footprints
    d["buildings"] = d["buildings_mapped"]
else:
    d["buildings_mapped"] = d["buildings"]
p = json.load(open("place.json"))
B = math.radians(284.6)
def local(x, y):
    dx, dy = x - 0.6, y + 10.0
    return dx * math.cos(B) - dy * math.sin(B), dx * math.sin(B) + dy * math.cos(B)
def in_palace(x, y):
    u, v = local(x, y)
    return -46 < u < 52 and -6 < v < 60
def seg_d(q, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((q[0] - a[0]) * ax + (q[1] - a[1]) * ay) / max(ax * ax + ay * ay, 1e-9)))
    return math.hypot(q[0] - a[0] - ax * t, q[1] - a[1] - ay * t)
drive_kinds = ("primary", "secondary", "tertiary", "residential", "unclassified", "living_street")
drive = [r for r in d["roads"] if r["k"] in drive_kinds]
def road_gap(q):
    best = 99.0
    for r in drive:
        w = 6.4 if r["k"] in ("primary", "secondary", "tertiary") else 2.6
        for a, b in zip(r["p"], r["p"][1:]):
            best = min(best, seg_d(q, a, b) - w)
    return best
lots = []
def corners(x, y, tx, ty, w, dep):
    nx, ny = ty, -tx
    return [(x - tx * w / 2, y - ty * w / 2), (x + tx * w / 2, y + ty * w / 2),
            (x + tx * w / 2 - nx * dep, y + ty * w / 2 - ny * dep), (x - tx * w / 2 - nx * dep, y - ty * w / 2 - ny * dep)]
for r in d["roads"]:
    if r.get("name") not in ("Amer Road", "Tripolia Bazaar", "Tripolia Bazar", "Ramganj Bazaar", "Johari Bazar"):
        continue
    for a, b in zip(r["p"], r["p"][1:]):
        L = math.dist(a, b)
        if L < 7:
            continue
        tx, ty = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        for side in (1, -1):
            sx, sy = tx * side, ty * side          # t runs so that (ty, -tx) looks back at the street
            nx, ny = sy, -sx
            n = int(L // 7.2)
            for i in range(n):
                s = (i + 0.5) * L / n
                w = L / n - 0.05
                x, y = a[0] + tx * s - nx * 10.4, a[1] + ty * s - ny * 10.4
                if math.hypot(x, y) > 300:
                    continue
                pts = corners(x, y, sx, sy, w, 8.5)
                probe = pts + [(x, y), ((pts[0][0] + pts[2][0]) / 2, (pts[0][1] + pts[2][1]) / 2)]
                if any(road_gap(q) < 0.4 or in_palace(*q) for q in probe):
                    continue
                c = probe[-1]
                if any(math.dist(c, o["c"]) < 8.4 for o in lots):
                    continue
                if -345 < c[0] < -170 and 30 < c[1] < 120:
                    continue
                lots.append({"x": round(x, 2), "y": round(y, 2), "t": [round(sx, 4), round(sy, 4)], "w": round(w, 2), "c": [round(c[0], 2), round(c[1], 2)]})
def hit(b):
    q = b["p"]
    m = (sum(v[0] for v in q) / len(q), sum(v[1] for v in q) / len(q))
    pts = q + [m]
    if b.get("name", "").startswith("Saraogi") or any(in_palace(*v) for v in [m]):
        return m
    if any(math.dist(v, o["c"]) < 4.6 for v in pts for o in lots) or any(math.dist(m, o["c"]) < 7 for o in lots):
        return m
    if -345 < m[0] < -170 and 30 < m[1] < 120:
        return m                                     # the observatory: its instruments are modelled by hand
    if abs(m[0] + 334) < 20 and abs(m[1] - 333) < 20:
        return m                                     # Chandra Mahal
    return None
rects = []
for b in d["buildings"]:
    m = hit(b)
    if m:
        rects.append([round(m[0] - 0.3, 1), round(m[1] - 0.3, 1), round(m[0] + 0.3, 1), round(m[1] + 0.3, 1)])
p["landmark"]["lots"], p["landmark"]["clear_rects"] = lots, rects
json.dump(p, open("place.json", "w"), indent=1, ensure_ascii=False)
print(len(lots), "lots,", len(rects), "mapped footprints replaced")

# The old city is two to four storeys: big mapped footprints with no height must not grow into blocks of flats,
# and the City Palace ranges west of the Hawa Mahal are cream, not pink. Trees fill the palace gardens and courts.
import random
def lin(h): return [round(((int(h[i:i + 2], 16) / 255) ** 2.2) * 0.9, 4) for i in (0, 2, 4)]
def area(q): return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) / 2
rnd = random.Random(5)
near = []
for b in d["buildings"]:
    q = b["p"]
    m = (sum(v[0] for v in q) / len(q), sum(v[1] for v in q) / len(q))
    if b.get("h") or b.get("lv", 0) > 1 or area(q) < 450 or math.hypot(*m) > 600 or hit(b):
        continue
    A, cx, cy = 0.0, 0.0, 0.0
    for a, c in zip(q, q[1:] + q[:1]):
        k = a[0] * c[1] - c[0] * a[1]
        A, cx, cy = A + k, cx + (a[0] + c[0]) * k, cy + (a[1] + c[1]) * k
    m = (cx / (3 * A), cy / (3 * A))
    palace = m[0] < 0 and m[1] > -60
    near.append({"r": 9, "at": [round(m[0], 1), round(m[1], 1)], "height_m": rnd.choice((6.4, 7.0, 7.6) if math.hypot(*m) < 200 else (6.4, 9.5)),
                 "walls": lin(rnd.choice(("d6b48a", "c9a47c", "dcc29a") if palace else ("c8775c", "bd6a52", "d0876a"))), "glass": 0})
near = [n for n in near if not any(math.dist(n["at"], q) < 2 for q in ((-131.0, 54.5), (-304.5, 196.2)))]     # drawn as parts or hidden under another
p["neighbours"] = near
p["region"].update(default_floors=[2, 2], facade_styles={"punched": 1.0, "balcony": 0.1})
json.dump(p, open("place.json", "w"), indent=1, ensure_ascii=False)
# The map has few footprints behind and beside the palace, where photos show a city built wall to wall. Fill the blocks
# between the mapped streets by rule: rows of flat-roofed houses back to back with narrow lanes, some with a roof room,
# and green trees, thickest towards the City Palace and Jantar Mantar. Nothing goes on a road, on a mapped footprint or
# on a mapped open area. These houses are plausible, not surveyed.
if "trees_mapped" not in d:                      # keep the mapped trees apart, so a second run does not pile trees up
    d["trees_mapped"] = d["trees"]
n0 = d["trees_mapped"]
CELL = 30.0
def bucket(items):
    g = {}
    for item, pts in items:
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        for i in range(int((min(xs) - 12) // CELL), int((max(xs) + 12) // CELL) + 1):
            for j in range(int((min(ys) - 12) // CELL), int((max(ys) + 12) // CELL) + 1):
                g.setdefault((i, j), []).append(item)
    return g
def inside(q, x, y):
    n = False
    for a, c in zip(q, q[1:] + q[:1]):
        if (a[1] > y) != (c[1] > y) and x < a[0] + (c[0] - a[0]) * (y - a[1]) / (c[1] - a[1]):
            n = not n
    return n
solid = bucket([(b["p"], b["p"]) for b in d["buildings"] if not hit(b) and not inside(b["p"], 0.0, 0.0)] + [(a["p"], a["p"]) for a in d["areas"]])
streets = bucket([((a, c, 6.4 if r["k"] in ("primary", "secondary", "tertiary") else 2.6 if r["k"] in drive_kinds else 1.4), (a, c))
                  for r in d["roads"] for a, c in zip(r["p"], r["p"][1:])])
def taken(x, y):
    u, v = local(x, y)
    if (-19.3 < u < 19.3 and -8 < v < 36) or (-23 < u < 23 and 35 < v < 59.5) or (-35 < u < 38 and -8 < v < 11) or (-42 < u < 44 and -46 < v < -18):
        return True                                  # the palace, its wings and courts, the ground the cameras stand on
    if (-345 < x < -170 and 30 < y < 130) or math.hypot(x + 334, y - 333) < 34:
        return True                                  # Jantar Mantar and Chandra Mahal, modelled by hand
    k = (int(x // CELL), int(y // CELL))
    if any(seg_d((x, y), a, c) < w + 0.6 for a, c, w in streets.get(k, ())):
        return True
    return any(inside(q, x, y) or any(seg_d((x, y), a, c) < 0.7 for a, c in zip(q, q[1:] + q[:1])) for q in solid.get(k, ()))
ang = math.radians(-13.0)
U, Vv = (math.cos(ang), math.sin(ang)), (-math.sin(ang), math.cos(ang))
def at(i, j):
    return [round(U[0] * i + Vv[0] * j, 2), round(U[1] * i + Vv[1] * j, 2)]
def fits(i0, i1, j0, j1):
    nx, ny = max(2, int((i1 - i0) / 2.5)), max(2, int((j1 - j0) / 2.5))
    if any(taken(*at(i0 + (i1 - i0) * a / nx, j0 + (j1 - j0) * b / ny)) for a in range(nx + 1) for b in range(ny + 1)):
        return False
    c = at((i0 + i1) / 2, (j0 + j1) / 2)
    for q in solid.get((int(c[0] // CELL), int(c[1] // CELL)), ()):          # no mapped corner inside the new house
        for x, y in q:
            if i0 < x * U[0] + y * U[1] < i1 and j0 < x * Vv[0] + y * Vv[1] < j1:
                return False
    return True
def rect(i0, i1, j0, j1):
    return [at(i0, j0), at(i1, j0), at(i1, j1), at(i0, j1)]
PINKS, CREAMS, GREYS = ("#cc7860", "#c46a52", "#d48c70", "#c9725a"), ("#e0c49a", "#d8bb8c", "#e6d0aa"), ("#bdb4a8", "#c9c0b2")
ROOFS = ("#b89880", "#a89c90", "#c4a890", "#b58a72", "#cbbba4")
new, trees, made = [], [], 0
R_FILL, j, row = 400.0, -460.0, 0
while j < 460.0:
    dep = rnd.uniform(8.0, 11.0)
    i, lane = -460.0 + rnd.uniform(0, 5), rnd.randint(3, 6)
    while i < 460.0:
        w = rnd.uniform(6.5, 11.5)
        x, y = at(i + w / 2, j + dep / 2)
        if math.hypot(x, y) < R_FILL:
            green = -430 < x < -40 and -30 < y < 500
            cell = (i, i + w - 0.12, j, j + dep - 0.12)
            if not fits(*cell):
                cell = (i + 0.8, i + w * 0.62, j + 0.8, j + dep * 0.62)
                cell = cell if fits(*cell) else None
            if cell and rnd.random() < (0.2 if green else 0.06):
                for _ in range(rnd.randint(1, 3)):
                    trees.append(at(rnd.uniform(cell[0] + 1.5, cell[1] - 1.5), rnd.uniform(cell[2] + 1.5, cell[3] - 1.5)))
            elif cell:
                i0, i1, j0, j1 = cell
                kind = rnd.random()
                creamy = 0.6 if x < -50 and y > -60 else 0.25
                wall = rnd.choice(CREAMS if kind < creamy else GREYS if kind < creamy + 0.1 else PINKS)
                h = rnd.choice((6.4, 6.8, 7.2, 9.6, 9.9, 5.0))
                new.append({"p": rect(*cell), "k": "yes", "h": h, "col": wall, "roofcol": rnd.choice(ROOFS)})
                made += 1
                if rnd.random() < 0.3 and i1 - i0 > 5.5 and j1 - j0 > 5.5:
                    a, b = rnd.choice((i0 + 0.3, i1 - 3.5)), rnd.choice((j0 + 0.3, j1 - 3.5))
                    new.append({"p": rect(a, a + 3.2, b, b + 3.2), "k": "yes", "minh": h, "h": h + 2.6, "col": wall, "roofcol": rnd.choice(ROOFS)})
        i += w
        lane -= 1
        if not lane:
            i, lane = i + 2.4, rnd.randint(3, 6)
    row += 1
    j += dep + (2.6 if row % 2 == 0 else 0.15)
for _ in range(3000):                             # garden trees wherever ground is left towards the City Palace
    x, y = rnd.uniform(-420, -30), rnd.uniform(-30, 500)
    if len(trees) < 1500 and not taken(x, y) and not any(inside(h["p"], x, y) for h in new if abs(h["p"][0][0] - x) < 15 and abs(h["p"][0][1] - y) < 15):
        trees.append([round(x, 1), round(y, 1)])
def W(u, v):
    return 0.6 + u * math.cos(B) + v * math.sin(B), -10.0 - u * math.sin(B) + v * math.cos(B)
for _ in range(900):                              # a few trees in the gaps close round the courts
    u, v = rnd.choice((-1, 1)) * rnd.uniform(21, 48), rnd.uniform(10, 85)
    x, y = W(u, v)
    if len(trees) < 1560 and not taken(x, y) and all(math.dist((x, y), t) > 5 for t in trees[-60:]) and not any(
            inside(h["p"], x + dx, y + dy) for h in new if abs(h["p"][0][0] - x) < 18 and abs(h["p"][0][1] - y) < 18
            for dx, dy in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2))):
        trees.append([round(x, 1), round(y, 1)])
d["buildings"] = d["buildings"] + new
d["trees"] = n0 + trees
json.dump(d, open("map/osm.json", "w"))
p["landmark"].pop("houses", None)
json.dump(p, open("place.json", "w"), indent=1, ensure_ascii=False)
print(len(near), "big footprints held low")
print(made, "houses,", len(new) - made, "roof rooms,", len(trees), "trees")
