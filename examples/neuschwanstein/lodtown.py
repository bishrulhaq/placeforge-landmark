"""The houses round the castle from the Bavarian building survey (LoD2): real footprints, heights and roof shapes, with plaster
walls, tiled roofs and windows. Each house is set on the scene's own ground."""
import json, math, os
import pf_core as pf
from kit import B, material
from ridge import RECT
from hohenschwangau import SOLIDS


def _load():
    d = json.load(open(os.path.join(pf.PROJECT, "data", "lod2.json")))
    return [b for b in d if math.hypot(*b["c"]) <= 3200 and not (RECT[0] < b["c"][0] < RECT[2] and RECT[1] < b["c"][1] < RECT[3])]


def drop_far(boxes):
    """The same for the outer ring, whose buildings are boxes [x, y, w, d, ...]."""
    grid = {}
    for b in _load():
        grid.setdefault((int(b["c"][0] // 40), int(b["c"][1] // 40)), []).append(b["c"])
    out = [m for m in boxes if not any(math.hypot(m[0] - c[0], m[1] - c[1]) < 34 for a in (-1, 0, 1) for e in (-1, 0, 1)
                                       for c in grid.get((int(m[0] // 40) + a, int(m[1] // 40) + e), []))]
    pf.log("lodtown: %d of %d outer boxes replaced by surveyed houses" % (len(boxes) - len(out), len(boxes)))
    return out


def drop_mapped(buildings):
    """The map's outlines without those the survey has (the engine would draw both)."""
    grid = {}
    for b in _load():
        grid.setdefault((int(b["c"][0] // 40), int(b["c"][1] // 40)), []).append(b["c"])
    out = []
    for m in buildings:
        x = sum(p[0] for p in m["p"]) / len(m["p"]); y = sum(p[1] for p in m["p"]) / len(m["p"])
        i, j = int(x // 40), int(y // 40)
        if RECT[0] < x < RECT[2] and RECT[1] < y < RECT[3]:
            continue
        if any(math.hypot(x - c[0], y - c[1]) < 34 for a in (-1, 0, 1) for e in (-1, 0, 1) for c in grid.get((i + a, j + e), [])):
            continue
        out.append(m)
    pf.log("lodtown: %d of %d mapped outlines replaced by surveyed houses" % (len(buildings) - len(out), len(buildings)))
    return out


def build(mp=None):
    walls = [("town_w0", (236, 231, 219)), ("town_w1", (229, 214, 182)), ("town_w2", (222, 205, 160)), ("town_w3", (226, 224, 220))]
    roofs = [("town_r0", (158, 80, 56)), ("town_r1", (136, 68, 50)), ("town_r2", (112, 72, 58)), ("town_r3", (120, 116, 112))]
    for k, c in walls:
        material(k, c, 0.85, glow=((1.0, 0.8, 0.55), 0.02), name="nsw_house_" + k)
    for k, c in roofs:
        material(k, c, 0.8, name="nsw_tile_" + k)
    material("town_glass", (44, 48, 56), 0.3, name="nsw_house_pane")
    material("town_lit", (60, 54, 46), 0.3, glow=((1.0, 0.72, 0.38), 1.3), name="nsw_house_pane_lit")
    material("town_wood", (120, 82, 54), 0.85, name="nsw_house_boards")
    b = B("Schwangau houses")
    n = w = 0
    for q in _load():
        if any(k in SOLIDS for k in q["name"]):          # Hohenschwangau Castle has its own file
            continue
        cx, cy = q["c"]
        d = math.hypot(cx, cy)
        h = int(abs(cx * 13.7 + cy * 7.3)) 
        z0 = min(v[2] for k, p in q["f"] for v in p)
        G = [p for k, p in q["f"] if k == "G"]
        base = min([pf.gz(v[0], v[1]) for p in G for v in p] or [pf.gz(cx, cy)])
        dz = base - 0.4 - z0
        wm, rm = walls[h % 4][0], roofs[(h // 5) % 8 % 4 if h % 3 else 0][0]
        for k, p in q["f"]:
            if k == "G" or len(p) < 3:
                continue
            P = [(v[0], v[1], v[2] + dz) for v in p]
            b.f(P, wm if k == "W" else rm)
            if k == "W" and d < 1700:
                p = [v for i, v in enumerate(p) if math.dist(v, p[i - 1]) > 0.05]
                m_ = len(p)
                if m_ < 4:
                    continue
                i0 = min(range(m_), key=lambda i: (round(p[i][2] + p[(i + 1) % m_][2], 1), -math.dist(p[i][:2], p[(i + 1) % m_][:2])))
                a, c = p[i0], p[(i0 + 1) % m_]
                L = math.dist(a[:2], c[:2])
                H = min(p[i0 - 1][2], p[(i0 + 2) % m_][2]) - z0
                if L < 3.5 or H < 3:
                    continue
                t = ((c[0] - a[0]) / L, (c[1] - a[1]) / L)
                nx, ny = t[1], -t[0]
                mx, my = (a[0] + c[0]) / 2 - cx, (a[1] + c[1]) / 2 - cy
                if nx * mx + ny * my < 0:
                    nx, ny = -nx, -ny
                m = max(1, int(L // 2.9))
                for f in range(int((H - 0.6) // 2.8)):
                    for i in range(m):
                        u = (i + .5) * L / m
                        zz = base + 1.2 + f * 2.8
                        o = [(a[0] + t[0] * (u + s) + nx * .06, a[1] + t[1] * (u + s) + ny * .06, zz + e) for s, e in ((-.5, 0), (.5, 0), (.5, 1.25), (-.5, 1.25))]
                        if (o[1][0] - o[0][0]) * ny - (o[1][1] - o[0][1]) * nx > 0:
                            o = o[::-1]
                        b.f(o, "town_lit" if (h + i * 7 + f * 3) % 4 == 0 else "town_glass")
                        w += 1
        n += 1
    ob = b.done()
    pf.log("lodtown: %d surveyed houses, %d windows, %d faces" % (n, w, len(ob.data.polygons)))
    return ob
