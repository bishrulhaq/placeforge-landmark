"""Turns the mapped building:parts of the Palace of Westminster into a clean plan of non-overlapping rectangles.

Run with the system python (needs numpy and Pillow), once; writes palace_plan.json next to it. neighbours.py
reads that file inside Blender and builds one closed solid per rectangle (walls with a pitched roof), so nothing
overlaps and nothing needs the engine's stand-ins.

Method: rotate the plan so the Palace's own axes are the grid axes (the river front leans 6.6 degrees off north),
paint every mapped part into a 0.5 m raster (the highest part wins where parts overlap), cut each part's cells into
maximal rectangles, then find for each rectangle edge which stretch is exposed to the air and how high the
neighbouring block next to it is (so windows are only drawn on wall that can be seen).
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
THETA = math.radians(6.6)
CELL = 0.5
REGION = (-85.0, 70.0, -292.0, -12.0)           # x0, x1, y0, y1 of the Palace in world metres
HALL_ID = 2026
VT = (-55.0, -262.0, 17.5)
CT = (-9.5, -146.0, 14.5)
FRONT = [(63.9, -18), (63.0, -30), (61.3, -36), (61.0, -48), (49.2, -54), (47.9, -66), (46.8, -72), (45.3, -84),
         (44.1, -96), (42.8, -108), (41.4, -120), (40.4, -126), (39.1, -138), (38.4, -144), (37.0, -156), (35.8, -162),
         (35.0, -168), (33.5, -180), (32.6, -192), (31.4, -198), (30.4, -204), (29.4, -210), (28.1, -222), (27.5, -228),
         (26.1, -234), (25.1, -246), (34.9, -252), (34.8, -258), (33.9, -264), (32.7, -270), (32.4, -276), (31.6, -282)]
FRONT_SLAB = 6.4                                  # the hand-built river wall is 6 m thick


def to_uv(x, y):
    c, s = math.cos(THETA), math.sin(THETA)
    return x * c - y * s, x * s + y * c


def to_xy(u, v):
    c, s = math.cos(THETA), math.sin(THETA)
    return u * c + v * s, -u * s + v * c


def area(p):
    return 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def min_rect(p):
    best = None
    for a in range(0, 180):
        t = math.radians(a)
        c, s = math.cos(t), math.sin(t)
        us = [x * c + y * s for x, y in p]
        vs = [-x * s + y * c for x, y in p]
        A = (max(us) - min(us)) * (max(vs) - min(vs))
        if best is None or A < best[0]:
            best = (A, t, min(us), max(us), min(vs), max(vs))
    return best


def main():
    d = json.load(open(os.path.join(HERE, "map", "osm.json")))
    B = d["buildings"]
    hall = min_rect([tuple(q) for q in B[HALL_ID]["p"]])
    parts = []
    for i, b in enumerate(B):
        p = b["p"]
        if not p or len(p) < 3:
            continue
        cx = sum(q[0] for q in p) / len(p)
        cy = sum(q[1] for q in p) / len(p)
        if not (REGION[0] < cx < REGION[1] and REGION[2] < cy < REGION[3]):
            continue
        if not b.get("part") or i == HALL_ID:
            continue
        ar = abs(area(p))
        if ar < 20.0:
            continue
        if math.hypot(cx, cy) < 16.0:
            continue
        # the Hall's own buttress parts: the hand-built Hall has its buttresses
        A_, t_, a0, a1, b0, b1 = hall
        pu = cx * math.cos(t_) + cy * math.sin(t_)
        pv = -cx * math.sin(t_) + cy * math.cos(t_)
        lu, lv = (2.0, 7.0) if (a1 - a0) >= (b1 - b0) else (7.0, 2.0)
        if a0 - lu < pu < a1 + lu and b0 - lv < pv < b1 + lv:
            continue
        parts.append((i, b, ar))
    print("parts used:", len(parts))
    # raster in the aligned frame
    pts_uv = [to_uv(q[0], q[1]) for (_, b, _) in parts for q in b["p"]]
    u0 = min(u for u, v in pts_uv) - 4
    u1 = max(u for u, v in pts_uv) + 4
    v0 = min(v for u, v in pts_uv) - 4
    v1 = max(v for u, v in pts_uv) + 4
    W = int((u1 - u0) / CELL) + 1
    H = int((v1 - v0) / CELL) + 1
    img = Image.new("I", (W, H), 0)
    dr = ImageDraw.Draw(img)

    def px(u, v):
        return ((u - u0) / CELL, (v1 - v) / CELL)

    def eff_h(b, ar):
        h = float(b.get("h") or 14.0)
        if ar > 200 and h < 16.0:
            h = 16.0
        return h
    order = sorted(parts, key=lambda t: (eff_h(t[1], t[2]), -t[2]))
    meta = {}
    for k, (i, b, ar) in enumerate(order, start=1):
        poly = [px(*to_uv(q[0], q[1])) for q in b["p"]]
        dr.polygon(poly, fill=k)
        meta[k] = {"id": i, "h": eff_h(b, ar), "roof": b.get("roof"), "roofh": b.get("roofh"), "ar": ar}
    own = np.array(img, dtype=np.int32)
    # masks: Hall, Victoria Tower, Central Tower (hand-built), river-front slab
    ys, xs = np.mgrid[0:H, 0:W]
    uu = u0 + (xs + 0.5) * CELL
    vv = v1 - (ys + 0.5) * CELL
    wx = uu * math.cos(THETA) + vv * math.sin(THETA)
    wy = -uu * math.sin(THETA) + vv * math.cos(THETA)
    A, t, hu0, hu1, hv0, hv1 = hall
    hu = wx * math.cos(t) + wy * math.sin(t)
    hv = -wx * math.sin(t) + wy * math.cos(t)
    own[(hu > hu0 - 1.2) & (hu < hu1 + 1.2) & (hv > hv0 - 1.2) & (hv < hv1 + 1.2)] = -1
    own[np.hypot(wx - VT[0], wy - VT[1]) < VT[2]] = -1
    own[np.hypot(wx - CT[0], wy - CT[1]) < CT[2]] = -1
    fy = [q[1] for q in FRONT][::-1]
    fx = [q[0] for q in FRONT][::-1]
    xfront = np.interp(wy, fy, fx)
    own[wx > xfront - FRONT_SLAB] = -2
    # cut rectangles per owner
    used = np.zeros_like(own, dtype=bool)
    rid = np.zeros_like(own, dtype=np.int32)
    rects = []
    for y in range(H):
        row = own[y]
        x = 0
        while x < W:
            o = row[x]
            if o <= 0 or used[y, x]:
                x += 1
                continue
            x2 = x
            while x2 + 1 < W and own[y, x2 + 1] == o and not used[y, x2 + 1]:
                x2 += 1
            y2 = y
            while y2 + 1 < H and np.all(own[y2 + 1, x:x2 + 1] == o) and not np.any(used[y2 + 1, x:x2 + 1]):
                y2 += 1
            used[y:y2 + 1, x:x2 + 1] = True
            rects.append((int(o), x, x2 + 1, y, y2 + 1))
            x = x2 + 1
    print("raw rects:", len(rects))
    keep = []
    for (o, xa, xb, ya, yb) in rects:
        wd = (xb - xa) * CELL
        ln = (yb - ya) * CELL
        if wd * ln < 9.0 or min(wd, ln) < 2.0:
            continue
        keep.append((o, xa, xb, ya, yb))
    print("kept rects:", len(keep))
    rid[:] = 0
    for n, (o, xa, xb, ya, yb) in enumerate(keep, start=1):
        rid[ya:yb, xa:xb] = n
    out = []
    for n, (o, xa, xb, ya, yb) in enumerate(keep, start=1):
        m = meta[o]
        ua, ub = u0 + xa * CELL, u0 + xb * CELL
        vb, va = v1 - ya * CELL, v1 - yb * CELL          # v of top row edge and bottom row edge
        va, vb = min(va, vb), max(va, vb)
        r = {"u0": ua, "u1": ub, "v0": va, "v1": vb, "h": m["h"], "roof": m["roof"], "roofh": m["roofh"], "id": m["id"], "edges": []}
        # edges: 0 = low v (south side in the aligned frame), 1 = high v (north), 2 = low u (west), 3 = high u (east)
        for side in range(4):
            segs = []
            if side in (0, 1):
                nx_range = range(xa, xb)
            else:
                nx_range = range(yb - 1, ya - 1, -1)
            cur = None
            for k in nx_range:
                if side == 0:
                    yy, xx = yb, k
                elif side == 1:
                    yy, xx = ya - 1, k
                elif side == 2:
                    yy, xx = k, xa - 1
                else:
                    yy, xx = k, xb
                if 0 <= yy < H and 0 <= xx < W:
                    nr = rid[yy, xx]
                    no = own[yy, xx]
                else:
                    nr, no = 0, 0
                if no in (-1, -2):
                    zmin = 999.0
                elif nr > 0 and nr != n:
                    zmin = keep_h(keep, meta, nr)
                else:
                    zmin = 0.0
                if side in (0, 1):
                    pos = u0 + k * CELL
                else:
                    pos = v1 - (k + 1) * CELL
                if cur is not None and abs(cur[2] - zmin) < 0.01:
                    cur[1] = pos + CELL
                else:
                    if cur is not None:
                        segs.append(cur)
                    cur = [pos, pos + CELL, zmin]
            if cur is not None:
                segs.append(cur)
            r["edges"].append([[round(a, 2), round(b, 2), round(z, 1)] for a, b, z in segs if z < 900 and (b - a) >= 2.0])
        out.append(r)
    json.dump({"theta_deg": math.degrees(THETA), "cell": CELL, "rects": out}, open(os.path.join(HERE, "palace_plan.json"), "w"))
    print("wrote", len(out), "rects")
    # a preview
    pv = Image.new("RGB", (W, H), (235, 235, 225))
    pd = ImageDraw.Draw(pv)
    for r in out:
        a = px(r["u0"], r["v1"])
        b = px(r["u1"], r["v0"])
        pd.rectangle([a, b], fill=(int(min(255, r["h"] * 6)), 140, 120), outline=(0, 0, 0))
    pv.save(os.path.join("/private/tmp/claude-502/s/203352369083/scratchpad/bigben", "plan_preview.png"))


def keep_h(keep, meta, n):
    """Height of the neighbour's wall top (its eaves): the mapped height less the roof's rise, as palace.py builds it."""
    o, xa, xb, ya, yb = keep[n - 1]
    m = meta[o]
    short = min((xb - xa), (yb - ya)) * CELL
    h = max(m["h"], 6.0)
    if m["roof"] == "pyramidal" and short <= 16.0 and h >= 20.0:
        rise = min(float(m["roofh"] or 0.0) or 0.8 * short, 10.0)
    elif short >= 4.5:
        rise = min(0.24 * short, 4.6)
    else:
        rise = 0.0
    return max(h - rise, 4.0) + 0.15


if __name__ == "__main__":
    main()
