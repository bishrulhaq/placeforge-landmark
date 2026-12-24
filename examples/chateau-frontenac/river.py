"""The St Lawrence side of the town: the wooded cliff and its rock, the quay walls, the fortification walls and the
Citadelle's ramparts (OSM lines, heights from the lidar ground), the Quebec to Levis ferry crossing on its mapped route,
and the Laurentian hills far to the north.

Scene metres, z = height above sea level - 56; the river is about z = -56."""
import json, math, os, random
import bpy
import pf_core as pf
import pf_city as city
import terrace
from town import M, material, materials, ngon, rect, inside

PI = math.pi
FERRY_DOCKS = ((270.0, 0.0), (1280.0, -133.0))            # OSM ferry terminals
FERRY_MID = (846.0, -88.0)                                # OSM way 160012029
FERRY_LENGTH, FERRY_BEAM = 60.93, 21.37                   # STQ, NM Lomer-Gouin (1971)


def mats():
    materials()
    for k, c, r, m, g in (("tw_rock", (96, 92, 84), .97, 0, 0), ("tw_rock_b", (78, 76, 68), .97, 0, 0), ("tw_quay", (150, 144, 132), .9, 0, .03),
                          ("tw_turf", (96, 122, 62), .95, 0, 0), ("tw_hill", (96, 116, 134), 1.0, 0, 0), ("tw_hill_b", (122, 142, 162), 1.0, 0, 0),
                          ("tw_hull", (28, 58, 128), .45, .2, 0), ("tw_boot", (30, 30, 34), .6, 0, 0), ("tw_boat_white", (232, 236, 238), .5, .05, 0),
                          ("tw_boat_glass", (48, 62, 76), .2, .1, 0), ("tw_boat_deck", (112, 118, 122), .8, 0, 0)):
        material(k, c, r, m, glow=g)


# ------------------------------------------------------------------ cliff
def cliffs(b, mp):
    """Rock faces where the ground is steep, broken up so they catch the light, and trees crowding the slopes."""
    r = random.Random(1608)
    st = 4.0
    trees = []
    jig = lambda x, y: (((x * 12.9898 + y * 78.233) % 7.0) / 7.0, ((x * 39.425 + y * 11.135) % 5.0) / 5.0)

    def P(x, y):
        a, c = jig(x, y)
        px, py = x + (a - 0.5) * 2.2, y + (c - 0.5) * 2.2
        z = pf.gz(px, py) + 0.25 + 0.9 * a * c
        if -310 < py < 125 and px < terrace.interp(terrace.EAST, py) + 3.0:
            z = min(z, -0.45)                                   # rock never comes up through the terrace deck
        return (px, py, z)
    n = 0
    y = -1050.0
    while y < 600.0:
        x = -520.0
        while x < 240.0:
            h = [pf.gz(x, y), pf.gz(x + st, y), pf.gz(x + st, y + st), pf.gz(x, y + st)]
            steep = (max(h) - min(h)) / st
            funi = 58 < x < 114 and 72 < y < 90
            if steep > 0.75 and min(h) < -3 and not funi and not (x < 45 and -120 < y < 130):
                q = [P(x, y), P(x + st, y), P(x + st, y + st), P(x, y + st)]
                m = "tw_rock" if r.random() < 0.6 or hasattr(pf, "rock_mat") else "tw_rock_b"    # one material where the engine textures it
                b.face([q[0], q[1], q[2]], m)
                b.face([q[0], q[2], q[3]], m)
                n += 1
                if r.random() < (0.7 if steep < 1.7 else 0.3):
                    tx, ty = x + r.random() * st, y + r.random() * st
                    if not mp.in_building(tx, ty) and not mp.in_water(tx, ty):
                        trees.append((tx, ty, 0.0, r.uniform(0.5, 0.95), r.choice((0, 0, 1, 1, 4)), r.uniform(0, 6.283)))
            x += st
        y += st
    mp.extra_trees = list(getattr(mp, "extra_trees", []) or []) + trees
    pf.log("river: %d cliff cells of rock, %d trees on the slopes" % (n, len(trees)))


def rock(o):
    """One smooth surface for the cliff: weld the cells and let the engine's rock material draw beds, stains and ledge moss.
    Cap Diamant is dark grey shale and limestone in thin strong beds (colours judged by eye from the photos in refs/)."""
    if not hasattr(pf, "rock_mat"):
        return
    me = o.data
    seen, V, to = {}, [], []
    for v in me.vertices:
        k = (round(v.co.x, 2), round(v.co.y, 2))
        if k not in seen:
            seen[k] = len(V)
            V.append(tuple(v.co))
        to.append(seen[k])
    F = [[to[i] for i in p.vertices] for p in me.polygons]
    me.clear_geometry()
    me.from_pydata(V, [], F)
    me.materials.clear()
    me.materials.append(pf.rock_mat("tw_cliff_rock", (0.17, 0.16, 0.14), (0.05, 0.05, 0.046), moss=(0.045, 0.07, 0.022), moss_at=(0.44, 0.68), strata=0.7, scale=0.6))
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    me.update()


# ------------------------------------------------------------------ quays and walls
def quays(b, mp):
    """A stone face and coping along the water's edge within a kilometre."""
    n, held = 0, []
    for p in mp.water:
        for i in range(len(p)):
            (ax, ay), (bx, by) = p[i], p[(i + 1) % len(p)]
            L = math.hypot(bx - ax, by - ay)
            if L < 0.5 or math.hypot((ax + bx) / 2, (ay + by) / 2) > 1500 or L > 400:
                continue
            nx, ny = (by - ay) / L, -(bx - ax) / L
            mx, my = (ax + bx) / 2, (ay + by) / 2
            if mp.in_water(mx + nx * 5, my + ny * 5):
                nx, ny = -nx, -ny                                    # now towards the land
            if mp.in_water(mx + nx * 5, my + ny * 5):
                continue
            held.append(((ax, ay), (bx, by), (nx, ny)))
            k = max(1, int(L // 14))
            for j in range(k):
                q = lambda f: (ax + (bx - ax) * f, ay + (by - ay) * f)
                u, v = q(j / k), q((j + 1) / k)
                top = lambda w: max(-54.2, min(pf.gz(w[0] + nx * 6, w[1] + ny * 6) + 0.25, -50.0))
                zu, zv = top(u), top(v)
                quad = [(*u, -57.5), (*v, -57.5), (*v, zv), (*u, zu)]
                b.face(quad, "tw_quay")
                b.face(quad[::-1], "tw_quay")
                b.face([(*u, zu), (*v, zv), (v[0] + nx * 1.6, v[1] + ny * 1.6, zv), (u[0] + nx * 1.6, u[1] + ny * 1.6, zu)], "tw_trim")
                n += 1
    pf.log("river: %d pieces of quay wall" % n)
    if hasattr(city, "hold_ground"):
        city.hold_ground(held)                       # the ground's slope stands behind the wall, not in front of it


GATES = ((-467, -269), (-568, 8), (-608, 108), (-246, -454), (63, 155))


def ramparts(b, mp, lines):
    """The city walls and the Citadelle's: a stone revetment between the low and the high ground beside each mapped line."""
    total = 0.0
    for line in lines:
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            L = math.hypot(bx - ax, by - ay)
            if L < 0.6:
                continue
            tx, ty = (bx - ax) / L, (by - ay) / L
            nx, ny = -ty, tx
            k = max(1, int(math.ceil(L / 8.0)))
            for j in range(k):
                u = (ax + tx * L * j / k, ay + ty * L * j / k)
                v = (ax + tx * L * (j + 1) / k, ay + ty * L * (j + 1) / k)
                mx, my = (u[0] + v[0]) / 2, (u[1] + v[1]) / 2
                if any(math.hypot(mx - gx, my - gy) < 11 for gx, gy in GATES) or (-10 < mx < 100 and -320 < my < 125):
                    continue
                rd = mp.road_near(mx, my, drive_only=True)
                if rd and rd[0] < 0.5:
                    continue                                       # a street runs through
                ha, hb = pf.gz(mx + nx * 7, my + ny * 7), pf.gz(mx - nx * 7, my - ny * 7)
                side = 1.0 if ha < hb else -1.0                    # towards the low ground
                low, high = min(ha, hb), max(ha, hb)
                top = max(high + 0.9, low + 4.0)
                foot = lambda w: min(low, pf.gz(w[0] + nx * side * 2, w[1] + ny * side * 2)) - 0.8
                Q = lambda w, d, z: (w[0] + nx * side * d, w[1] + ny * side * d, z)
                batter = min(1.6, (top - low) * 0.14)
                out = [Q(u, 0.7 + batter, foot(u)), Q(v, 0.7 + batter, foot(v)), Q(v, 0.7, top), Q(u, 0.7, top)]
                inn = [Q(v, -0.7, high - 1.0), Q(u, -0.7, high - 1.0), Q(u, -0.7, top), Q(v, -0.7, top)]
                for q in (out, inn):
                    b.face(q if side < 0 else q[::-1], "tw_grey")
                cap = [Q(u, 0.7, top), Q(v, 0.7, top), Q(v, -0.7, top), Q(u, -0.7, top)]
                b.face(cap if side < 0 else cap[::-1], "tw_turf" if top - low > 6 else "tw_trim")
                total += L / k
    pf.log("river: %.0f m of fortification wall" % total)


def hills(b):
    """The Laurentians north of the city, 22 to 34 km off (heights by eye from photos: estimated)."""
    for dist, base_h, amp, mat, seed in ((22000.0, 240.0, 190.0, "tw_hill", 5), (33000.0, 520.0, 300.0, "tw_hill_b", 9)):
        r = random.Random(seed)
        ph = [r.uniform(0, 6.3) for _ in range(3)]
        N = 70
        prev = None
        for i in range(N + 1):
            az = math.radians(-105 + 210.0 * i / N)                # bearing from north
            end = min(1.0, min(i, N - i) / 10.0)
            h = (base_h + amp * (0.5 * math.sin(az * 5 + ph[0]) + 0.3 * math.sin(az * 13 + ph[1]) + 0.2 * math.sin(az * 29 + ph[2]))) * end
            x, y = dist * math.sin(az), dist * math.cos(az)
            cur = ((x, y, -60.0), (x * 1.04, y * 1.04, -56.0 + max(h, 0.0)))
            if prev:
                q = [prev[0], cur[0], cur[1], prev[1]]
                b.face(q, mat)
            prev = cur


# ------------------------------------------------------------------ the ferry
def ferry_mesh():
    """The double-ended Levis ferry: blue hull, two white decks of windows, wheelhouse, mast and stack."""
    b = M("tw_ferry_hull")
    L, W = FERRY_LENGTH / 2, FERRY_BEAM / 2

    def plan(kl, kw):
        half = [(-L, -0.45), (-L * 0.82, -0.82), (-L * 0.55, -1.0), (L * 0.55, -1.0), (L * 0.82, -0.82), (L, -0.45)]
        return [(x * kl, w * W * kw) for x, w in half] + [(x * kl, -w * W * kw) for x, w in half[::-1]]
    b.frustum(plan(0.94, 0.86), plan(0.97, 0.94), -1.6, 0.25, "tw_boot")
    b.frustum(plan(0.97, 0.94), plan(1.0, 1.0), 0.25, 2.2, "tw_hull")
    b.cap(plan(1.0, 1.0), 2.2, "tw_boat_deck")
    b.prism(plan(1.0, 1.0), 2.2, 3.0, "tw_boat_white", top=False)
    z = 2.2
    for k, (a, w, h) in enumerate(((21.0, 9.2, 3.9), (23.0, 9.8, 2.9))):
        ring = rect((0, 0), a, w, 0.0)
        b.prism(ring, z, z + h, "tw_boat_white")
        b.cap(rect((0, 0), a + 1.2, w + 0.5, 0.0), z + h + 0.06, "tw_boat_deck")
        for side in (-1, 1):
            n = int(2 * a / (3.2 if k == 0 else 2.0))
            for i in range(n):
                x = -a + (i + 0.5) * 2 * a / n
                wz = (z + 1.3, z + h - 0.6) if k == 0 else (z + 0.9, z + h - 0.5)
                q = [(x - 0.7, side * (w + 0.05), wz[0]), (x + 0.7, side * (w + 0.05), wz[0]), (x + 0.7, side * (w + 0.05), wz[1]), (x - 0.7, side * (w + 0.05), wz[1])]
                b.face(q if side < 0 else q[::-1], "tw_boat_glass")
        for end in (-1, 1):
            q = [(end * (a + 0.05), -w * 0.8, z + 1.2), (end * (a + 0.05), w * 0.8, z + 1.2), (end * (a + 0.05), w * 0.8, z + h - 0.6), (end * (a + 0.05), -w * 0.8, z + h - 0.6)]
            b.face(q if end > 0 else q[::-1], "tw_boat_glass")
        z += h + 0.1
    for side in (-1, 1):                                            # rails of the top deck
        b.prism(rect((0, side * 10.1), 24.0, 0.05, 0.0), z + 0.95, z + 1.05, "tw_boat_white")
        for i in range(13):
            b.prism(rect((-24.0 + i * 4.0, side * 10.1), 0.05, 0.05, 0.0), z, z + 1.0, "tw_boat_white", top=False)
    for end in (-1, 1):                                             # a wheelhouse at each end
        b.prism(rect((end * 15.0, 0), 3.2, 3.6, 0.0), z, z + 1.0, "tw_boat_white")
        b.prism(rect((end * 15.0, 0), 3.0, 3.4, 0.0), z + 1.0, z + 2.4, "tw_boat_glass")
        b.prism(rect((end * 15.0, 0), 3.4, 3.8, 0.0), z + 2.4, z + 2.8, "tw_boat_white")
    b.prism(rect((0, 0), 2.6, 2.0, 0.0), z, z + 3.6, "tw_boat_white")
    b.prism(rect((0, 0), 2.7, 2.1, 0.0), z + 3.6, z + 4.6, "tw_hull")
    for x in (-8.0, 8.0):
        b.prism(ngon((x, 0), 0.18, 6), z, z + 9.0, "tw_boat_white")
        b.prism(rect((x, 0), 0.08, 2.0, 0.0), z + 7.2, z + 7.35, "tw_boat_white")
    o = b.done()
    me = o.data
    bpy.data.objects.remove(o)
    return me


def ferry(mp):
    """Over and back on the mapped route, resting at each terminal (tiny steps to and fro: it has no front or back)."""
    import pf_life
    mid = FERRY_MID

    def berth(end):
        dx, dy = mid[0] - end[0], mid[1] - end[1]
        L = math.hypot(dx, dy)
        d = 0.0
        while d < 250 and not all(mp.in_water(end[0] + dx / L * (d + k), end[1] + dy / L * (d + k)) for k in (0, 12, 24, 36)):
            d += 2.0
        d += FERRY_LENGTH / 2 + 2.0
        return (end[0] + dx / L * d, end[1] + dy / L * d)
    a, c = berth(FERRY_DOCKS[0]), berth(FERRY_DOCKS[1])
    speed, wait = 4.0, 60.0

    def rest(p, q):
        """Tiny steps at p along the line to q."""
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        s = (p[0] + (q[0] - p[0]) / L * 0.5, p[1] + (q[1] - p[1]) / L * 0.5)
        return [p, s] * int(speed * wait)
    path = rest(a, mid) + [a, mid, c] + rest(c, mid) + [c, mid, a]
    total = city.length(path)
    me = ferry_mesh()
    orig = pf_life.build

    def build(mp_, rng, H=60.0):
        L = orig(mp_, rng, H) or pf_life.Life()
        coll = pf.collection("life")
        pi = len(L.protos)
        L.protos.append(me)
        L.roles.append("boat")
        li = len(L.lanes)
        L.lanes.append((path, total))
        o = bpy.data.objects.new("life_boat_ferry", me)
        coll.objects.link(o)
        L.cars.append([o, pi, li, speed * wait + 180.0, speed, 0.0, 0.1])          # starts out in the river
        L.__dict__.pop("_boat", None)
        L.update(1, 0.0)
        pf.log("river: ferry crosses %.0f m in %.0f s, waits %.0f s" % (math.dist(a, mid) + math.dist(mid, c), (math.dist(a, mid) + math.dist(mid, c)) / speed, wait))
        return L

    pf_life.build = build


def dry_walkers():
    """The engine's footway walkers follow mapped paths, one of which runs off a quay into the river: take off anyone who
    would be in the water at any moment of the first five minutes."""
    import pf_life
    orig = pf_life.build

    def build(mp, rng, H=60.0):
        L = orig(mp, rng, H)
        if L is None or not L.walkers:
            return L
        wet = set()
        for k in range(300):
            L.update(0, k * 1.0 + (0.3 if k % 7 == 0 else 0.0))
            for w in L.walkers:
                p = w[0].location
                if mp.in_water(p.x, p.y):
                    wet.add(w[0])
        for t in (7.3, 19.1, 43.7):
            L.update(0, t)
            wet.update(w[0] for w in L.walkers if mp.in_water(w[0].location.x, w[0].location.y))
        if wet:
            pf.log("river: %d walker(s) taken off a path that runs into the water, at %s" % (len(wet), [(round(o.location.x), round(o.location.y)) for o in wet]))
            L.walkers[:] = [w for w in L.walkers if w[0] not in wet]
            for o in wet:
                bpy.data.objects.remove(o)
        L.update(1, 0.0)
        return L

    pf_life.build = build


def build(mp):
    mats()
    dry_walkers()
    b = M("tw_cliff")
    cliffs(b, mp)
    rock(b.done())
    b = M("tw_quays_walls")
    quays(b, mp)
    p = os.path.join(pf.PROJECT, "data", "town_lines.json")
    if os.path.exists(p):
        ramparts(b, mp, json.load(open(p))["walls"])
    hills(b)
    b.done()
    ferry(mp)
