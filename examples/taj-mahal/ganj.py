"""Taj Ganj, the old quarter that comes up to the south side of the forecourt. The map has its lanes and only a handful of
its houses, so these are GENERATED: 2 and 3 storey houses, painted or bare brick, packed in rows between the mapped lanes,
off every mapped road, building, garden, grove and pond. Run after pf map (before pf build); safe to run again."""
import json, math, os, random

D = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(D, "osm.json")
m = json.load(open(P))
keep = [b for b in m["buildings"] if not b.get("gen")]
ZONE = (-430.0, -1000.0, 430.0, -524.0)          # x0, y0, x1, y1: south of the forecourt wall (-520)
COLS = ("#9c5a44", "#a4634a", "#8f5240", "#a96a4e", "#9a5b47", "#6d8fae", "#6f9d99", "#c68f8a", "#c79a56", "#bda766", "#cdbd9a", "#d8d2c4", "#dcd6c8", "#8c9a6c", "#a0968a", "#b98062")
ROOFS = ("#98928a", "#8a7f74", "#a99c8c", "#9c6a55", "#b5ad9f")


def seg_dist(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1.0)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


def in_poly(p, x, y):
    c = False
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            c = not c
    return c


near = lambda p: any(ZONE[0] - 60 < x < ZONE[2] + 60 and ZONE[1] - 60 < y < ZONE[3] + 60 for x, y in p)
segs = [(a, b, 1.6 if r.get("k") in ("footway", "path", "steps") else 3.4) for r in m["roads"] for a, b in zip(r["p"], r["p"][1:]) if near((a, b))]
boxes = [(min(q[0] for q in b["p"]), min(q[1] for q in b["p"]), max(q[0] for q in b["p"]), max(q[1] for q in b["p"])) for b in keep]
closed = [[tuple(q) for q in a["p"]] for a in m["areas"] if a.get("k") not in ("residential", "commercial")]
closed += [[tuple(q) for q in w["p"]] for w in m["water"]]
r = random.Random(1632)
made = 0
x, col = ZONE[0], 0
while x < ZONE[2]:
    w = r.uniform(5.5, 8.5)
    y = ZONE[1] + r.uniform(0, 4)
    while y < ZONE[3] - 4:
        d = r.uniform(4.5, 8.5)
        x0, x1, y0, y1 = x, x + w - r.uniform(0.0, 0.5), y, min(y + d - 0.15, ZONE[3])
        pts = [(px, py) for px in (x0, (x0 + x1) / 2, x1) for py in (y0, (y0 + y1) / 2, y1)]
        ok = not any(seg_dist(px, py, a, b) < hw for px, py in pts for a, b, hw in segs)
        ok = ok and not any(x0 < bx1 + 0.8 and x1 > bx0 - 0.8 and y0 < by1 + 0.8 and y1 > by0 - 0.8 for bx0, by0, bx1, by1 in boxes)
        ok = ok and not any(in_poly(g, px, py) for g in closed for px, py in pts)
        if ok and r.random() > 0.04:
            keep.append({"p": [[round(x0, 2), round(y0, 2)], [round(x1, 2), round(y0, 2)], [round(x1, 2), round(y1, 2)], [round(x0, 2), round(y1, 2)]],
                         "k": "yes", "gen": 1, "lv": r.choice((2, 2, 2, 3, 3)), "col": r.choice(COLS), "roofcol": r.choice(ROOFS)})
            made += 1
        y += d + (r.uniform(2.0, 3.0) if r.random() < 0.15 else 0.0)
    x += w + (3.0 if col % 2 == 0 else 0.2)          # back to back, then a lane
    col += 1
m["buildings"] = keep
json.dump(m, open(P, "w"), separators=(",", ":"))
print("Taj Ganj houses generated:", made)
