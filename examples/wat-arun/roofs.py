"""Which mapped buildings this project builds itself, and the box each one stands on."""
import math


def box_of(p):
    """Smallest box with a side along one of the outline's edges: centre, length, width, angle."""
    best = None
    for a, b in zip(p, p[1:] + p[:1]):
        if math.dist(a, b) < 1.0:
            continue
        g = math.atan2(b[1] - a[1], b[0] - a[0])
        c, s = math.cos(g), math.sin(g)
        u = [x * c + y * s for x, y in p]
        v = [-x * s + y * c for x, y in p]
        L, W = max(u) - min(u), max(v) - min(v)
        if best is None or L * W < best[0]:
            mu, mv = (max(u) + min(u)) / 2, (max(v) + min(v)) / 2
            best = (L * W, mu * c - mv * s, mu * s + mv * c, L, W, g)
    _, cx, cy, L, W, g = best
    if W > L:
        L, W, g = W, L, g + math.pi / 2
    return cx, cy, L, W, g


def great_chedis(d):
    """The tall tiled chedis of Wat Pho: the mapped stupas about 12 m wide or more, across the river."""
    out = []
    for b in d["buildings"]:
        p = b["p"]
        if b.get("mm") != "stupa" or b.get("part") or len(p) < 3:
            continue
        x, y = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        w = max(max(q[0] for q in p) - min(q[0] for q in p), max(q[1] for q in p) - min(q[1] for q in p))
        if 300 < x < 420 and 240 < y < 320 and w > 11:
            out.append((x, y, w))
    return out


def pick(d):
    out = []
    for b in d["buildings"]:
        p = b["p"]
        if len(p) < 3 or b.get("mm") in ("stupa",):
            continue
        x, y = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        if math.hypot(x, y) < 42:
            continue
        cx, cy, L, W, g = box_of([tuple(q) for q in p])
        if L * W < 25:
            continue
        kind = None
        if -175 < x < 140 and -100 < y < 150:
            if b.get("am") == "shelter":
                kind = "sala"
            elif b["k"] == "temple":
                kind = "temple"
            elif b.get("mm") == "tower" and x < -40:
                kind = "house"
            elif len(p) <= 24 and L * W < 1100 and area(p) > 0.62 * L * W:      # the low buildings round the wat
                kind = "house"
        elif 190 < x < 780 and 190 < y < 830 and b["k"] == "yes" and L * W > 90 and W < 45 and len(p) <= 24:
            kind = "palace"
        if kind:
            out.append((b, kind, cx, cy, L, min(W, 60.0), g))
    keep = []                                   # outlines mapped one over another are roofed once, the biggest first
    for q in sorted(out, key=lambda q: -q[4] * q[5]):
        if q[1] == "palace" and any(inside(q[2], q[3], k) for k in keep if k[1] == "palace"):
            continue
        keep.append(q)
    return keep


def area(p):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2


def inside(x, y, k):
    _, _, cx, cy, L, W, g = k
    u = (x - cx) * math.cos(g) + (y - cy) * math.sin(g)
    v = -(x - cx) * math.sin(g) + (y - cy) * math.cos(g)
    return abs(u) < L / 2 and abs(v) < W / 2
