"""Fix what the map draws badly on the plateau and in the village. Run after every pf map (and before pf build).

1. Ancient remains (mastabas, temples, the boat pits, Tomb of Hemiunu) come out of osm.json and go to ruins.json, because the
   engine would build them as plain boxes: neighbours.py models them (oriented, battered, with chapels and shafts).
   Ruins inside the Sphinx enclosure are dropped, because the hand-made Sphinx and its temples stand there.
   ruins.json is only rewritten when osm.json still holds ruins (a re-run after trim keeps the file).
2. The Sphinx's three mapped blocks (building:part) are removed.
3. Mapped sand polygons are dropped: they draw a beige sheet over the plateau and hide region.ground.
4. Buildings on the Nile-valley floor (the village of Nazlet el-Samman and the Giza sprawl beyond it) get 4-6 floors and
   unfinished red-brick, concrete and cream colours; huts on the plateau stay low."""
import json, math, os, random

D = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(D, "osm.json")
m = json.load(open(P))

T = json.load(open(os.path.join(D, "terrain.json")))["fine"]


def gz(x, y):
    i = round((x - T["x0"]) / T["step"])
    j = round((y - T["y0"]) / T["step"])
    if 0 <= i < T["nx"] and 0 <= j < T["ny"]:
        return T["z"][j * T["nx"] + i]
    return -44.0


def cen(p):
    return sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)


ANCIENT_NAMES = ("Tomb of Hemiunu", "مراكب", "Osirion", "Maquette", "للخفر", "منقرع")
keep, ruins, cut = [], [], 0
for b in m["buildings"]:
    cx, cy = cen(b["p"])
    nm = b.get("name") or ""
    if b.get("part") and 270 < cx < 400 and -460 < cy < -400:
        cut += 1
        continue
    if b["k"] == "ruins" or any(k in nm for k in ANCIENT_NAMES) and "هرم" not in nm:
        if nm == "mine":
            continue
        if 280 < cx < 440 and -525 < cy < -375 and "للخفر" not in nm:
            continue                                   # inside the Sphinx enclosure: modelled by hand
        if b["k"] != "ruins" and "هرم" in nm:
            keep.append(b)
            continue
        ruins.append({"p": b["p"], "name": nm or None})
        continue
    keep.append(b)

rp = os.path.join(D, "ruins.json")
if ruins or not os.path.exists(rp):
    json.dump(ruins, open(rp, "w"), separators=(",", ":"))
    print("ruins moved to ruins.json:", len(ruins))
else:
    print("ruins.json kept:", len(json.load(open(rp))))

# 5. The village houses that face the Sphinx enclosure. The map has the streets and only a few of the houses there; these are
#    GENERATED: low blocks in rows inside a hand-drawn outline, kept off every mapped road and building.
keep = [b for b in keep if not b.get("gen")]
# building=roof is an open canopy (the coach park, shelters); the engine stands it up as a solid windowless tower.
keep = [b for b in keep if b["k"] != "roof"]
ZONE = [(488, -255), (505, -440), (548, -448), (600, -425), (640, -395), (660, -330), (640, -262), (560, -232), (505, -228)]


def in_poly(p, x, y):
    c = False
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            c = not c
    return c


def seg_dist(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1.0)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


segs = [(a, b, 4.2 if r.get("k") not in ("footway", "path", "steps", "pedestrian", "service") else 2.6) for r in m["roads"] for a, b in zip(r["p"], r["p"][1:])
        if 420 < a[0] < 720 and -520 < a[1] < -180]
boxes = [(min(q[0] for q in b["p"]), min(q[1] for q in b["p"]), max(q[0] for q in b["p"]), max(q[1] for q in b["p"])) for b in keep]
greens = [a["p"] for a in m["areas"] if a.get("k") in ("park", "grass", "parking", "pitch", "plaza", "pool")]
r = random.Random(41)
made = 0
x, col = 492.0, 0
while x < 650:
    w = r.uniform(9.5, 12.5)
    y = -448.0 + r.uniform(0, 4)
    while y < -230:
        d = r.uniform(7.5, 13.0)
        x0, x1, y0, y1 = x, x + w - r.uniform(0.0, 0.8), y, y + d - 0.2
        pts = [(px, py) for px in (x0, (x0 + x1) / 2, x1) for py in (y0, (y0 + y1) / 2, y1)]
        ok = all(in_poly(ZONE, px, py) and not any(in_poly([tuple(q) for q in g], px, py) for g in greens) for px, py in pts)
        ok = ok and not any(seg_dist(px, py, a, b) < hw for px, py in pts for a, b, hw in segs)
        ok = ok and not any(x0 < bx1 + 1 and x1 > bx0 - 1 and y0 < by1 + 1 and y1 > by0 - 1 for bx0, by0, bx1, by1 in boxes)
        if ok:
            near = x < 540                                     # the row facing the fence is low
            col_ = r.choice(("#b4704c", "#c58a62", "#a65f43", "#d4c2a0", "#c9a87c", "#b9a58a", "#d9b98a"))
            keep.append({"p": [[round(x0, 2), round(y0, 2)], [round(x1, 2), round(y0, 2)], [round(x1, 2), round(y1, 2)], [round(x0, 2), round(y1, 2)]],
                         "k": "yes", "gen": 1, "lv": r.choice((2, 2, 3, 3)) if near else r.choice((3, 3, 4, 4, 5)), "col": col_, "roofcol": "#a09a8e"})
            made += 1
        y += d + (r.uniform(3.0, 5.0) if r.random() < 0.2 else 0.0)
    x += w + (4.5 if col % 2 == 0 else 0.3)                    # back to back, then a lane
    col += 1
print("generated village houses facing the Sphinx:", made)

BRICK = ["#9c5a3e", "#a8664a", "#8e4f38", "#b07050"]
CONC = ["#8f8a80", "#a09a8e", "#7d7a74", "#b0aa9c"]
CREAM = ["#cdbd98", "#d4c6a4", "#c2b08a", "#bfae94"]
vil = low = 0
for b in keep:
    if b.pop("tr", None):                                  # set by an earlier run: start again from the map's own tags
        for k_ in ("lv", "h", "col", "roofcol"):
            b.pop(k_, None)
    if b["k"] not in ("yes", "hut", "roof", "residential", "house", "apartments") or b.get("h") or b.get("lv") or b.get("name"):
        continue
    b["tr"] = 1
    cx, cy = cen(b["p"])
    r = random.Random(int(cx * 7.31 + cy * 13.7) & 0xffffff)
    ar = 0.5 * abs(sum(b["p"][i][0] * b["p"][(i + 1) % len(b["p"])][1] - b["p"][(i + 1) % len(b["p"])][0] * b["p"][i][1] for i in range(len(b["p"]))))
    if b["k"] == "hut":                                   # a hut or kiosk: low, whatever the ground
        b["h"] = 3.0
        b["col"] = r.choice(CREAM)
        b["roofcol"] = r.choice(CREAM)
        low += 1
        continue
    if gz(cx, cy) < -35.0:
        b["lv"] = 1 if ar < 25 else (2 if ar < 60 else r.choice((4, 4, 5, 5, 5, 6, 6)))
        b["col"] = r.choice(BRICK if r.random() < 0.46 else (CONC if r.random() < 0.55 else CREAM))
        b["roofcol"] = r.choice(CONC)
        vil += 1
    else:
        b["h"] = 3.4
        b["col"] = r.choice(CREAM)
        b["roofcol"] = r.choice(CREAM)
        low += 1
m["buildings"] = keep
json.dump(m, open(P, "w"), separators=(",", ":"))
print("Sphinx blocks removed:", cut, " village buildings raised:", vil, " plateau huts lowered:", low)

# the mapped sand polygons draw a pale beige sheet over the plateau and hide region.ground: drop them
d = json.load(open(P))
n = len(d["areas"])
d["areas"] = [a for a in d["areas"] if a.get("k") != "sand"]
json.dump(d, open(P, "w"), separators=(",", ":"))
print("sand areas dropped:", n - len(d["areas"]))
