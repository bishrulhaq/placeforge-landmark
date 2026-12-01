"""Camera plans for the building inspector (no bpy: used inside Blender for the clear-view check and outside it by tools/inspect.py).
Blender coordinates, metres. A camera is {"label", "pos", "tgt", "fov", "kind", "issue" (index in the building's issue list or None)}."""
import math


def tan(d):
    return math.tan(math.radians(d))


DIRS = [("N", 0, 1), ("NE", 1, 1), ("E", 1, 0), ("SE", 1, -1), ("S", 0, -1), ("SW", -1, -1), ("W", -1, 0), ("NW", -1, 1)]


def plan(b, issues, max_close=10):
    """The views of one building bbox [x0,y0,z0,x1,y1,z1]: 8 street, 8 mid height, 4 high oblique, straight down, 4 ground-up, a close-up per issue."""
    x0, y0, z0, x1, y1, z1 = b
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    H = max(z1, 5.0)
    hx, hy = (x1 - x0) / 2, (y1 - y0) / 2
    rh = math.hypot(hx, hy)
    F = 50.0
    d = max(H / (2 * tan(F / 2)) * 1.1, rh * 1.6, 45.0)
    out = []

    def cam(label, pos, tgt, fov, kind, issue=None):
        out.append({"label": label, "pos": [float(v) for v in pos], "tgt": [float(v) for v in tgt], "fov": fov, "kind": kind, "issue": issue, "rh": rh})

    for nm, dx, dy in DIRS:
        n = math.hypot(dx, dy)
        cam("street from " + nm, (cx + dx / n * d, cy + dy / n * d, 4.0), (cx, cy, H * 0.5), F, "street")
    for nm, dx, dy in DIRS:
        n = math.hypot(dx, dy)
        cam("mid height from " + nm, (cx + dx / n * d, cy + dy / n * d, H * 0.5), (cx, cy, H * 0.5), F, "mid")
    for nm, dx, dy in DIRS[1::2]:
        n = math.hypot(dx, dy)
        cam("high oblique from " + nm, (cx + dx / n * d * 0.8, cy + dy / n * d * 0.8, H + d * 0.35), (cx, cy, H * 0.45), F, "oblique")
    cam("straight down", (cx, cy - 0.5, H + max(rh * 1.3 / tan(F / 2), 40.0)), (cx, cy, 0.0), F, "top")
    for nm, dx, dy in DIRS[0::2]:
        n = math.hypot(dx, dy)
        fp = (cx + dx * hx, cy + dy * hy)
        du = min(max(H * 0.25, 25.0), 160.0)
        cam("ground up at %s face" % nm, (fp[0] + dx / n * du, fp[1] + dy / n * du, 2.0), (fp[0], fp[1], H * 0.7), 75.0, "up")
    kinds = {}
    for k, i in enumerate(issues):
        if i["severity"] != "info":
            kinds.setdefault(i["kind"], []).append((k, i))
    for v in kinds.values():
        v.sort(key=lambda t: (t[1]["severity"] != "blocking", -(t[1].get("depth") or t[1].get("gap") or 0)))
    order = []
    while any(kinds.values()):                       # one of each kind in turn, blockers first, so the close-ups are not all the same defect
        for kd in sorted(kinds, key=lambda q: (kinds[q][0][1]["severity"] != "blocking" if kinds[q] else 1, q)):
            if kinds[kd]:
                order.append(kinds[kd].pop(0))
    seen = []
    for k, i in order:
        a = i["at"]
        if any(math.dist(a, s) < 5.0 for s in seen) or len(seen) >= max_close:
            continue
        seen.append(a)
        ox, oy = a[0] - cx, a[1] - cy
        n = math.hypot(ox, oy)
        ox, oy = (ox / n, oy / n) if n > 1 else (0.0, -1.0)
        dist = min(max(max(i["size"]) * 2.0 + 8.0, 22.0), 80.0)
        cam("close-up #%d %s" % (k + 1, i["kind"]), (a[0] + ox * dist, a[1] + oy * dist, a[2] + dist * 0.35), a, 50.0, "close", k)
    return out


def project(p, cam, tgt, fov, aspect):
    f = [tgt[k] - cam[k] for k in range(3)]
    n = math.sqrt(sum(v * v for v in f))
    f = [v / n for v in f]
    r = [f[1], -f[0], 0.0]
    rn = math.hypot(r[0], r[1]) or 1.0
    r = [r[0] / rn, r[1] / rn, 0.0]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    v = [p[k] - cam[k] for k in range(3)]
    zc = sum(v[k] * f[k] for k in range(3))
    if zc <= 0.5:
        return None
    xs = sum(v[k] * r[k] for k in range(3)) / (zc * tan(fov / 2) * aspect)
    ys = sum(v[k] * u[k] for k in range(3)) / (zc * tan(fov / 2))
    if abs(xs) > 1.05 or abs(ys) > 1.05:
        return None
    return ((xs + 1) / 2, (1 - ys) / 2)
