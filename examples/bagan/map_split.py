"""Run after `pf map`: python3 map_split.py
Takes the temples and the earth tracks out of map/osm.json, so that landmark.py can build them itself.
map/osm_full.json keeps the map as fetched; map/temples.json lists what landmark.py draws."""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.join(HERE, "map")
FULL = os.path.join(M, "osm_full.json")
if not os.path.exists(FULL) or os.path.getmtime(os.path.join(M, "osm.json")) > os.path.getmtime(os.path.join(M, "temples.json")):
    os.replace(os.path.join(M, "osm.json"), FULL)
m = json.load(open(FULL))
PAVED = ("secondary", "secondary_link", "primary", "tertiary", "motorway_link")
# places landmark.py models by hand: (x, y, radius). Nothing mapped inside is built twice.
HAND = [(-11, 4, 98), (-500, -228, 55), (-179, -782, 45), (1401, -649, 55), (525, -966, 62), (1194, 860, 42),
        (-1163, -93, 45), (-759, 261, 22), (-1030, 605, 22), (-1046, -1054, 52), (-557, 1, 26), (2740, 2710, 70)]


def inside(x, y, p):
    c = False
    for (a, b), (d, e) in zip(p, p[1:] + p[:1]):
        if (b > y) != (e > y) and x < a + (y - b) / (e - b) * (d - a):
            c = not c
    return c


def rect(p):
    """The smallest rectangle round a footprint: centre, long side, short side, angle of the long side."""
    best = None
    for (a, b), (c, d) in zip(p, p[1:] + p[:1]):
        t = math.atan2(d - b, c - a)
        co, si = math.cos(t), math.sin(t)
        u = [x * co + y * si for x, y in p]
        v = [y * co - x * si for x, y in p]
        w, h = max(u) - min(u), max(v) - min(v)
        if w > 0.5 and h > 0.5 and (best is None or w * h < best[0]):
            mu, mv = (max(u) + min(u)) / 2, (max(v) + min(v)) / 2
            best = (w * h, mu * co - mv * si, mu * si + mv * co, w, h, t)
    if not best:
        return None
    _, x, y, w, h, t = best
    if h > w:
        w, h, t = h, w, t + math.pi / 2
    return x, y, w, h, t


res = [a["p"] for a in m["areas"] if a["k"] == "residential"]
far_res = [a["p"] for a in m["far"]["areas"] if a.get("k") == "residential"]
keep, near, far = [], [], []
for b in m["buildings"]:
    r = rect(b["p"])
    if r is None:
        continue
    x, y, w, h, t = r
    if any(math.hypot(x - a, y - c) < d for a, c, d in HAND):
        continue
    holy = b.get("am") == "place_of_worship" or b.get("k") == "ruins" or "Phaya" in b.get("name", "") or "Pagoda" in b.get("name", "")
    village = b.get("k") == "hotel" or any(inside(x, y, p) for p in res)
    if b.get("part") or (not holy and (village or w * h > 1200)):
        keep.append(b)
    else:
        near.append([round(x, 1), round(y, 1), round(w, 1), round(h, 1), round(t, 3), 1 if b.get("k") == "ruins" else 0, 1 if holy else 0])
far_keep = []
for f in m["far"]["buildings"]:
    x, y, w, h, t = f[:5]
    if any(math.hypot(x - a, y - c) < d for a, c, d in HAND):
        continue
    if max(w, h) > 75 or any(inside(x, y, p) for p in far_res):
        far_keep.append(f)
    else:
        far.append([x, y, w, h, t])
m["buildings"], m["far"]["buildings"] = keep, far_keep
tracks = []
for key in (None, "far"):
    src = m if key is None else m["far"]
    for r in src["roads"]:
        if r.get("k") not in PAVED:
            tracks.append([r.get("k"), r["p"]])
    src["roads"] = [dict(r, k="motorway_link") for r in src["roads"] if r.get("k") in PAVED or r.get("k") == "motorway_link"]      # a plain country road: the engine gives this kind no pavements and no rows of trees
json.dump(m, open(os.path.join(M, "osm.json"), "w"))
json.dump({"near": near, "far": far, "tracks": tracks, "village": res, "far_village": far_res}, open(os.path.join(M, "temples.json"), "w"))
print("temples near %d, far %d, tracks %d, houses kept %d + %d far" % (len(near), len(far), len(tracks), len(keep), len(far_keep)))
