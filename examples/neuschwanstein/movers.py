"""What moves round Neuschwanstein: the Tegelbergbahn's two cabins, rowing boats on the Alpsee and paragliders off the
Tegelberg. Every pose is a pure function of time (`pose`), so the film and the page can show the same motion.

Sources. Cableway: OpenStreetMap way 24555306 (stations, the one support, 44 to a cabin, 4 minutes); line speed 10 m/s
(https://lift-world.info/en/lifts/760/datas.htm); 2146 m, support 38 m (https://en.wikipedia.org/wiki/Tegelberg_Cable_Car);
the 2021 cabins, navy with dark glazing, from Commons "Neue Kabine (2021) der Tegelbergbahn" (Woiakl, CC BY-SA 4.0).
Boats: OpenStreetMap way 120935726 "Bootsverleih am Alpsee" (rowing and pedal boats, May to October). No pedal boats
here: no good model. Paragliding: https://www.tegelbergbahn.de/en/summer/activities/paragliding-an-hang-gliding
(start by the top station, landing by the valley station; DHV site). The horse carriages are real but left out: no good
open wagon model (see the report).
Estimated: rope sag, the two ropes' spacing, the dwell in the stations, boat courses, flight courses.

The engine moves these as rides (pf.RIDES, see references/landmark.md) in the film and on the page."""
import json, math, random

import bpy
import bmesh
from mathutils import Matrix, Vector

import pf_core as pf

LAT0 = 47.5575522
RIDES = []


def local(lat, lon):
    return ((lon - 10.7496959) * 111320.0 * math.cos(math.radians(LAT0)), (lat - LAT0) * 110574.0)


VALLEY, PYLON, TOP = local(47.5681888, 10.7562201), local(47.5612147, 10.774985), local(47.5596223, 10.7789855)
BOATHOUSE = local(47.5518861, 10.7344237)


# ------------------------------------------------------------------ the motion
def travelled(r, t):
    """Metres along the path at film second t, or None while the rider is out of sight."""
    L, v = r["len"], r["speed"]
    if r["mode"] == "loop":
        return (r["s0"] + v * t) % L
    if r["mode"] == "once":                                    # launch to landing, then a pause before the next one
        s = (r["s0"] + v * t) % (L + r["dwell"] * v)
        return s if s <= L else None
    a, d = r["ramp"], r["dwell"]                               # shuttle: up, wait, down, wait
    T = L / v + a
    u = (r["s0"] + t) % (2 * (T + d))

    def run(u):
        if u < a:
            return v * u * u / (2 * a)
        if u < T - a:
            return v * (u - a / 2)
        return L - v * (T - u) ** 2 / (2 * a)
    if u < T:
        return run(u)
    if u < T + d:
        return L
    if u < 2 * T + d:
        return L - run(u - T - d)
    return 0.0


def pose(r, t):
    """4x4 matrix of the rider at film second t (None: hidden)."""
    s = travelled(r, t)
    if s is None:
        return None
    P, C = r["path"], r["cum"]
    lo, hi = 1, len(P) - 1
    while lo < hi:
        m = (lo + hi) // 2
        if C[m] < s:
            lo = m + 1
        else:
            hi = m
    a, b = P[lo - 1], P[lo]
    f = min(max((s - C[lo - 1]) / ((C[lo] - C[lo - 1]) or 1), 0.0), 1.0)
    x, y, z = (a[i] + (b[i] - a[i]) * f for i in range(3))
    yaw = r["yaw"] if r["yaw"] is not None else math.atan2(b[1] - a[1], b[0] - a[0])
    amp, per, ph = r["bob"]
    if amp:
        z += amp * math.sin(2 * math.pi * t / per + ph)
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z")
    if r["roll"]:
        M = M @ Matrix.Rotation(r["roll"], 4, "X")
    if r["off"]:
        M = M @ Matrix.Translation(r["off"])
    for axis, amp, per, ph, mid in r["rock"]:
        M = M @ Matrix.Rotation(mid + amp * math.sin(2 * math.pi * t / per + ph), 4, axis)
    return M


def ride(o, path, mode="loop", speed=1.0, s0=0.0, ramp=1.0, dwell=0.0, yaw=None, roll=0.0, off=None, rock=(), bob=(0, 1, 0), water=False, summer=False):
    """Register one moving thing. o: an object whose mesh is in its own axes (+X forward), origin at the point that
    follows the path. water: it floats on the lake. summer: not there in winter."""
    cum = [0.0]
    for a, b in zip(path, path[1:]):
        cum.append(cum[-1] + math.dist(a, b))
    o["pf_fx"] = 1
    r = dict(o=o, path=[tuple(map(float, p)) for p in path], cum=cum, len=cum[-1], mode=mode, speed=float(speed), s0=float(s0), ramp=float(ramp),
             dwell=float(dwell), yaw=yaw, roll=roll, off=off, rock=list(rock), bob=bob, water=water, summer=summer)
    RIDES.append(r)
    place(r, 0.0)
    return r


def place(r, t):
    M = pose(r, t)
    r["o"].hide_render = M is None
    if M is not None:
        r["o"].matrix_basis = M


def update(t):
    for r in RIDES:
        place(r, t)


def install_engine():
    """Hand the riders to the engine: the film moves them with its other movers, and nothing bakes or merges them."""
    pf.RIDES = RIDES
    if getattr(pf, "_rides_hooked", False) or not hasattr(pf, "movers_update"):
        return
    pf._rides_hooked = True
    upd, objs = pf.movers_update, pf.moving_objects

    def movers_update(t):
        upd(t)
        update(t)
    pf.movers_update = movers_update
    pf.moving_objects = lambda: objs() + [r["o"] for r in RIDES]


# ------------------------------------------------------------------ meshes
def _mat(name, rgb, rough=0.6, metal=0.0):
    name = "nsw_mv_" + name
    return bpy.data.materials.get(name) or pf.simple_mat(name, tuple((c / 255.0) ** 2.2 for c in rgb), rough, metal)


class M:
    """A small mesh builder in the model's own axes."""

    def __init__(self):
        self.bm, self.mats = bmesh.new(), []

    def mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def f(self, pts, m, smooth=False):
        q = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        q.material_index, q.smooth = self.mi(m), smooth

    def box(self, x0, x1, y0, y1, z0, z1, m):
        P = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.f([P[i] for i in q], m)

    def rod(self, a, b, r, m, n=6, r1=None):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        u = d.orthogonal().normalized()
        v = d.cross(u)
        r1 = r if r1 is None else r1
        A = [a + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * r for i in range(n)]
        B = [b + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * r1 for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            self.f([A[i], A[j], B[j], B[i]], m, True)
        self.f(A[::-1], m)
        self.f(B, m)

    def rope(self, P, r, m, n=3):
        """One tube along a polyline, its rings shared, so the page can widen it to a pixel far off without tearing it."""
        rings = []
        for i, p in enumerate(P):
            d = (Vector(P[min(i + 1, len(P) - 1)]) - Vector(P[max(i - 1, 0)])).normalized()
            u = d.cross(Vector((0, 0, 1))).normalized()
            v = u.cross(d)
            rings.append([self.bm.verts.new(Vector(p) + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * r) for k in range(n)])
        if m not in self.mats:
            self.mats.append(m)
        for A, B in zip(rings, rings[1:]):
            for k in range(n):
                f = self.bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
                f.material_index, f.smooth = self.mats.index(m), True

    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        return me


def _obj(name, me):
    return pf.link_obj(bpy.data.objects.new(name, me))


# ------------------------------------------------------------------ the Tegelbergbahn
HANG = 9.2                                                      # cabin floor below the carrying rope (carriage, hanger, cabin)
SIDE = 4.6                                                      # each carrying rope off the line's middle


def cabin_mesh():
    """One of the 2021 cabins: origin on the rope, +X up the line, the cabin hanging plumb below."""
    navy, glass = _mat("cab_navy", (34, 48, 82), 0.35, 0.3), _mat("cab_glass", (22, 30, 42), 0.08, 0.2)
    band, steel = _mat("cab_band", (168, 172, 176), 0.5, 0.4), _mat("cab_steel", (92, 96, 102), 0.45, 0.7)
    b = M()
    L, W = 2.5, 1.55                                            # half length and half width

    def ring(z, l, w, c=0.55):
        return [(x, y, z) for x, y in ((l - c, -w), (l, -w + c), (l, w - c), (l - c, w), (-l + c, w), (-l, w - c), (-l, -w + c), (-l + c, -w))]
    z0 = -HANG
    R = [ring(z0, L - .25, W - .2), ring(z0 + .25, L, W), ring(z0 + .95, L + .03, W + .03), ring(z0 + 2.3, L + .03, W + .03), ring(z0 + 2.6, L - .06, W - .06), ring(z0 + 2.85, L - .5, W - .4)]
    for k, m in enumerate((navy, navy, glass, navy, navy)):
        for i in range(8):
            j = (i + 1) % 8
            b.f([R[k][i], R[k][j], R[k + 1][j], R[k + 1][i]], m)
    b.f(R[0][::-1], steel)
    b.f(R[-1], steel)
    for x in (-1.75, -.62, .62, 1.75):                          # window posts
        for s in (-1, 1):
            b.box(x - .045, x + .045, s * (W + .02), s * (W + .07), z0 + .95, z0 + 2.3, navy) if s > 0 else b.box(x - .045, x + .045, -W - .07, -W - .02, z0 + .95, z0 + 2.3, navy)
    for s in (-1, 1):                                            # the pale band along the floor and the lettering's stripe
        y0, y1 = sorted((s * (W + .035), s * (W + .05)))
        b.box(-L + .6, L - .6, y0, y1, z0 + .28, z0 + .4, band)
        b.box(-.9, .5, y0, y1, z0 + .55, z0 + .72, band)
    b.rod((0, 0, z0 + 2.8), (0, 0, z0 + 3.4), .3, navy, 8, .2)
    b.rod((0, 0, z0 + 3.2), (-.35, 0, -1.6), .22, navy, 8, .17)        # the hanger arm, up to the carriage
    b.rod((-.35, 0, -1.6), (0, 0, -.45), .17, navy, 8)
    for s in (-.17, .17):                                        # its ladder
        b.rod((.34, s, z0 + 3.0), (.04, s, -.6), .025, band, 4)
    for k in range(16):
        u = k / 16
        b.rod((.34 - .3 * u, -.17, z0 + 3.0 + (-.6 - z0 - 3.0) * u), (.34 - .3 * u, .17, z0 + 3.0 + (-.6 - z0 - 3.0) * u), .018, band, 4)
    for s in (-.2, .2):                                          # the carriage on the rope: two cheeks and eight wheels
        b.f([(-1.7, s, .12), (-1.2, s, -.3), (1.2, s, -.3), (1.7, s, .12)], steel)
        b.f([(1.7, s + .01, .12), (1.2, s + .01, -.3), (-1.2, s + .01, -.3), (-1.7, s + .01, .12)], steel)
    b.box(-.6, .6, -.2, .2, -.55, -.28, steel)
    for x in (-1.5, -1.05, -.6, -.2, .2, .6, 1.05, 1.5):
        b.rod((x, -.12, .14), (x, .12, .14), .13, steel, 8)
    return b.mesh("Tegelbergbahn cabin")


def ropeway(mp):
    """The line: two carrying ropes and two hauling ropes over one concrete support, a cabin on each side."""
    dx, dy = TOP[0] - VALLEY[0], TOP[1] - VALLEY[1]
    yaw = math.atan2(dy, dx)
    nx, ny = -math.sin(yaw), math.cos(yaw)
    za = pf.gz(*VALLEY) + 9.5                                     # the valley station's sheaves (LoD2 roof 11.4 m over ground)
    zp = pf.gz(*PYLON) + 38.5
    zb = pf.gz(*TOP) + 13.0                                       # top station (LoD2: 17 m)
    spans = [(VALLEY, za, PYLON, zp, 26.0), (PYLON, zp, TOP, zb, 5.0)]     # (from, z, to, z, sag at mid span: estimated)
    line = [(VALLEY[0], VALLEY[1], za)]
    for a, z0, c, z1, sag in spans:
        L = math.dist(a, c)
        n = int(L / 12)
        for k in range(1, n + 1):
            u = k / n
            line.append((a[0] + (c[0] - a[0]) * u, a[1] + (c[1] - a[1]) * u, z0 + (z1 - z0) * u - 4 * sag * u * (1 - u)))
    least = min((p[2] - HANG - pf.gz(p[0], p[1]), p) for p in line[6:-6])
    steel = _mat("rope", (70, 72, 76), 0.4, 0.8)
    pf.viewer_wire(steel, 0.06)
    b = M()
    cabin = cabin_mesh()
    for k, side in enumerate((-SIDE, SIDE)):
        P = [(x + nx * side, y + ny * side, z) for x, y, z in line]
        for drop in (0.0, -0.75):                                # carrying rope (48 mm) and hauling rope (26 mm)
            b.rope([(x, y, z + drop) for x, y, z in P], 0.05 if drop == 0 else 0.03, steel)
        path = P if k == 0 else P[::-1]                           # one goes up while the other comes down: they pass mid line
        o = _obj("Tegelbergbahn cabin %d" % (k + 1), cabin)
        ride(o, path, "shuttle", speed=10.0, ramp=18.0, dwell=75.0, s0=118.0, yaw=yaw)
    conc = _mat("pylon_concrete", (176, 174, 168), 0.9)
    gz = pf.gz(*PYLON)
    Rz = Matrix.Rotation(yaw, 3, "Z")
    at = lambda u, v, z: (PYLON[0] + (Rz @ Vector((u, v, 0))).x, PYLON[1] + (Rz @ Vector((u, v, 0))).y, z)
    levels = [(gz - 3, 3.4, 2.6), (gz + 20, 2.3, 1.8), (gz + 37, 1.6, 1.5)]
    for (z0, u0, v0), (z1, u1, v1) in zip(levels, levels[1:]):
        A = [at(u0, v0, z0), at(-u0, v0, z0), at(-u0, -v0, z0), at(u0, -v0, z0)]
        B_ = [at(u1, v1, z1), at(-u1, v1, z1), at(-u1, -v1, z1), at(u1, -v1, z1)]
        for i in range(4):
            j = (i + 1) % 4
            b.f([A[i], A[j], B_[j], B_[i]], conc)
    b.rod(at(0, -SIDE - 1.4, gz + 37.2), at(0, SIDE + 1.4, gz + 37.2), .55, conc, 8)
    for side in (-SIDE, SIDE):                                    # the saddles the ropes ride over
        b.rod(at(-2.6, side, gz + 37.6), at(0, side, gz + 38.4), .2, steel, 6)
        b.rod(at(0, side, gz + 38.4), at(2.6, side, gz + 37.6), .2, steel, 6)
    o = _obj("Tegelbergbahn line", b.mesh("Tegelbergbahn line"))
    o["pf_cantilever"] = True
    length = sum(math.dist(a, c) for a, c in zip(line, line[1:]))
    pf.log("movers: Tegelbergbahn %.0f m of rope, %.0f m rise, least room under a cabin %.0f m (outside the stations)" % (length, zb - za, least[0]))


# ------------------------------------------------------------------ rowing boats
def _inside(P, x, y):
    c = False
    for i in range(len(P)):
        (a, b), (d, e) = P[i - 1], P[i]
        if (b > y) != (e > y) and x < (d - a) * (y - b) / (e - b) + a:
            c = not c
    return c


def _shore(P, x, y):
    best = 1e9, (x, y), (1.0, 0.0)
    for i in range(len(P)):
        (ax, ay), (bx, by) = P[i - 1], P[i]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy or 1.0
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
        d = math.hypot(x - ax - t * dx, y - ay - t * dy)
        if d < best[0]:
            best = d, (ax + t * dx, ay + t * dy), (dx / math.sqrt(L2), dy / math.sqrt(L2))
    return best


def flatten_lake(P, level):
    """The engine drapes a lake's big triangles from its shore points, so banks tilt the water by metres (measured 3 m
    mid lake here). Lay the Alpsee's part of the water and shore meshes level, right after the engine drapes them."""
    xs, ys = [p[0] for p in P], [p[1] for p in P]
    for g in (pf.TERRAIN.get("fine"), pf.TERRAIN.get("coarse")):          # the grid's water height too, one cell past the shore
        if not g:
            continue
        st = g["step"]
        for j in range(max(0, int((min(ys) - g["y0"]) / st) - 1), min(g["ny"], int((max(ys) - g["y0"]) / st) + 3)):
            for i in range(max(0, int((min(xs) - g["x0"]) / st) - 1), min(g["nx"], int((max(xs) - g["x0"]) / st) + 3)):
                x, y = g["x0"] + i * st, g["y0"] + j * st
                if _inside(P, x, y) or _shore(P, x, y)[0] < 1.5 * st:
                    g["z"][j, i] = level / pf.TERRAIN["scale"]
    before = pf.drape

    def drape(obj, field="dry", keep_shape=False, cut=False):
        before(obj, field, keep_shape, cut)
        if obj is None or obj.name not in ("water", "shore"):
            return
        n = 0
        for v in obj.data.vertices:
            x, y = v.co.x, v.co.y
            if min(xs) - 9 < x < max(xs) + 9 and min(ys) - 9 < y < max(ys) + 9 and (_inside(P, x, y) or _shore(P, x, y)[0] < 9):
                base = pf.gz(x, y, field)                             # keep the vertex's own height over the water
                if v.co.z - base < 0.6:
                    v.co.z = level + (v.co.z - base - 0.10)
                    n += 1
        pf.log("movers: %d points of the %s mesh laid level on the Alpsee at %.2f m" % (n, obj.name, level))
    pf.drape = drape


def hull_mesh(name, paint):
    """A 4 m rowing boat: lofted hull, open inside, gunwale, floor and two thwarts. Origin at the waterline, +X the bow."""
    white, wood = _mat("boat_" + name, paint, 0.45), _mat("boat_wood", (146, 102, 62), 0.6)
    inner = _mat("boat_inside", (176, 150, 112), 0.7)
    b = M()
    st = [(-1.9, .46, .10, .36), (-1.45, .66, -.08, .34), (-.7, .74, -.13, .32), (.1, .74, -.13, .32), (.9, .60, -.10, .36), (1.55, .34, -.03, .42), (2.1, .02, .22, .50)]

    def sec(x, w, keel, top, k=1.0):
        return [(x, -w * k, top), (x, -w * .9 * k, keel + (top - keel) * .42), (x, -w * .55 * k, keel + .02), (x, 0, keel), (x, w * .55 * k, keel + .02), (x, w * .9 * k, keel + (top - keel) * .42), (x, w * k, top)]
    for s0, s1 in zip(st, st[1:]):
        A, B_ = sec(*s0), sec(*s1)
        for i in range(6):
            b.f([A[i], B_[i], B_[i + 1], A[i + 1]], white, True)
        A, B_ = sec(*s0, .9), sec(*s1, .9)
        for i in range(6):
            q = [A[i + 1], B_[i + 1], B_[i], A[i]]
            q = [(x, y, max(z + .035, -.02)) for x, y, z in q]      # the floor boards sit above the water
            b.f(q, inner)
        for sg in (-1, 1):
            b.rod((s0[0], sg * s0[1], s0[3]), (s1[0], sg * s1[1], s1[3]), .04, wood, 5)
    x, w, k, t = st[0]
    b.f(sec(x, w, k, t)[::-1], white)
    for x, w in ((-1.35, .62), (-.15, .70), (.95, .55)):
        b.box(x - .13, x + .13, -w, w, .19, .24, wood)
    return b.mesh("rowing boat " + name)


def person_mesh(name, coat):
    """Someone sitting, facing +X: origin on the seat."""
    c, skin = _mat("coat_" + name, coat, 0.85), _mat("skin", (214, 168, 138), 0.7)
    legs, hair = _mat("legs", (54, 60, 78), 0.85), _mat("hair", (70, 50, 38), 0.8)
    b = M()
    b.rod((0, 0, .02), (.03, 0, .55), .17, c, 9, .19)
    b.rod((.03, 0, .55), (.04, 0, .64), .19, c, 9, .07)
    b.rod((.04, 0, .62), (.05, 0, .72), .05, skin, 7)
    b.rod((.05, 0, .70), (.05, 0, .84), .085, skin, 8, .11)
    b.rod((.05, 0, .84), (.04, 0, .95), .115, hair, 8, .02)
    for s in (-.11, .11):
        b.rod((0, s, .07), (.44, s, .12), .085, legs, 7, .065)
        b.rod((.44, s, .12), (.62, s, -.17), .06, legs, 7, .05)
        b.rod((.02, s * 1.8, .48), (.22, s * 2.0, .27), .055, c, 6, .045)
        b.rod((.22, s * 2.0, .27), (.46, s * 1.6, .33), .042, c, 6, .035)
    return b.mesh("sitting " + name)


def oar_mesh(side):
    wood, red = _mat("oar_wood", (196, 160, 108), 0.6), _mat("oar_blade", (176, 56, 44), 0.5)
    b = M()
    b.rod((0, -side * .75, 0), (0, side * 1.45, 0), .028, wood, 6)
    b.box(-.02, .02, *sorted((side * 1.42, side * 1.92)), -.09, .09, red)
    return b.mesh("oar %d" % side)


def boats(mp, seed=1879):
    path = [w for w in json.load(open(pf.PROJECT + "/map/osm.json")) ["water"] if w.get("name") == "Alpsee"]
    if not path:
        return
    P = [tuple(q) for q in max(path, key=lambda w: len(w["p"]))["p"]]
    pts = [(x, y) for x in range(-1900, -1100, 40) for y in range(-1200, -450, 40) if _inside(P, x, y) and _shore(P, x, y)[0] > 25]
    z = sorted(pf.gz(x, y, "z") for x, y in pts)[len(pts) // 2]      # the lake's level: the survey's, mid water
    flatten_lake(P, z + 0.10)
    z += 0.10                                                        # where the engine draws the surface
    rng = random.Random(seed)
    hulls = [hull_mesh("white", (226, 224, 214)), hull_mesh("green", (52, 104, 88)), hull_mesh("blue", (58, 92, 140)), hull_mesh("varnish", (150, 96, 52))]
    crew = [person_mesh(n, c) for n, c in (("red", (178, 52, 48)), ("blue", (52, 84, 140)), ("yellow", (214, 172, 62)), ("white", (226, 224, 218)))]
    oars = {s: oar_mesh(s) for s in (-1, 1)}
    ring_ok = lambda q: all(_inside(P, x, y) and _shore(P, x, y)[0] > 14 for x, y in q)
    out, tries, bx, by = [], 0, *BOATHOUSE
    while len(out) < 9 and tries < 4000:
        tries += 1
        cx, cy = bx + rng.uniform(-420, 120), by + rng.uniform(-420, 160)
        a, c, rot = rng.uniform(35, 95), rng.uniform(18, 45), rng.uniform(0, math.pi)
        n = int(2 * math.pi * a / 4)
        q = []
        for k in range(n + 1):
            u = 2 * math.pi * k / n
            x, y = a * math.cos(u), c * math.sin(u) * (1 + .18 * math.sin(3 * u))
            q.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
        if not ring_ok(q) or any(math.hypot(cx - o[0], cy - o[1]) < 70 for o in out):
            continue
        if rng.random() < .5:
            q = q[::-1]
        out.append((cx, cy))
        line = [(x, y, z) for x, y in q]
        speed, s0, per = rng.uniform(.8, 1.4), rng.uniform(0, 500), rng.uniform(2.6, 3.4)
        ph = rng.uniform(0, 6.28)
        bob = (0.015, 2.7, ph)
        kw = dict(speed=speed, s0=s0, water=True, summer=True, bob=bob)
        ride(_obj("boat %d" % len(out), hulls[len(out) % 4]), line, **kw)
        # the rower sits amidships with the back to the bow; a friend in the stern looks forward
        ride(_obj("boat %d rower" % len(out), crew[len(out) % 4]), line, off=(-.15, 0, .22), rock=[("Z", 0.0, 1.0, 0.0, math.pi), ("Y", .24, per, ph + math.pi / 2, 0.0)], **kw)
        ride(_obj("boat %d friend" % len(out), crew[(len(out) + 2) % 4]), line, off=(-1.4, 0, .22), **kw)
        for s in (-1, 1):
            # blade: aft while it is down in the water, forward again while lifted
            ride(_obj("boat %d oar %d" % (len(out), s), oars[s]), line, off=(.22, s * .76, .40),
                 rock=[("Z", s * .5, per, ph - math.pi / 2, 0.0), ("X", -s * .16, per, ph, -s * .06)], **kw)
    # boats tied up by the boathouse, lying off the bank
    _, (sx, sy), (tx, ty) = _shore(P, bx, by)
    nx, ny = -ty, tx
    if not _inside(P, sx + nx * 6, sy + ny * 6):
        nx, ny = -nx, -ny
    moored = 0
    for k in range(-4, 5):
        x, y = sx + tx * k * 2.1 + nx * 4.0, sy + ty * k * 2.1 + ny * 4.0
        if not _inside(P, x, y) or _shore(P, x, y)[0] < 2.3:
            continue
        moored += 1
        line = [(x, y, z), (x - nx, y - ny, z)]
        ride(_obj("boat moored %d" % moored, hulls[(k + 4) % 4]), line, speed=0.0, yaw=math.atan2(-ny, -nx), water=True, summer=True, bob=(0.02, 2.3, k * 1.3))
    pf.log("movers: %d rowing boats out on the Alpsee, %d tied up, water at %.1f m" % (len(out), moored, z))


# ------------------------------------------------------------------ paragliders
def wing_mesh(name, c1, c2):
    """A paraglider: an 11 m arched wing of cells with an aerofoil section, its lines, and the pilot seated in the harness.
    Origin at the pilot, +X forward."""
    a, b_ = _mat("wing_" + name, c1, 0.6), _mat("wing2_" + name, c2, 0.6)
    under, line = _mat("wing_under", (222, 222, 216), 0.7), _mat("wing_line", (60, 60, 64), 0.6)
    b = M()
    n, R, span = 22, 7.4, 1.5                                      # cells, arc radius over the pilot, half angle of the arc
    st = []
    for i in range(n + 1):
        u = 2 * i / n - 1
        th = u * span * .62
        chord = 2.7 * math.sqrt(max(0.06, 1 - (u * .96) ** 2))
        c = Vector((-.18 * u * u * 2, R * math.sin(th) * 1.02, R * math.cos(th) - .4))
        nrm = Vector((0, math.sin(th), math.cos(th)))
        prof = [(.5, 0.0), (.35, .12), (.05, .14), (-.25, .09), (-.5, 0.0)]      # nose to tail: chordwise, thickness
        top = [c + Vector((x * chord, 0, 0)) + nrm * t * chord for x, t in prof]
        bot = [c + Vector((x * chord, 0, 0)) + nrm * t * chord * .12 for x, t in prof]
        st.append((top, bot, c, chord))
    for i, (s0, s1) in enumerate(zip(st, st[1:])):
        col = b_ if i % 5 in (2,) or i < 2 or i > n - 3 else a
        for k in range(4):
            b.f([s0[0][k], s0[0][k + 1], s1[0][k + 1], s1[0][k]], col, True)
            b.f([s0[1][k], s1[1][k], s1[1][k + 1], s0[1][k + 1]], under, True)
    for top, bot, _, _ in (st[0], st[-1]):
        b.f(top + bot[::-1][1:-1], a)
    for i in range(1, n, 3):
        _, bot, c, chord = st[i]
        riser = Vector((0, .28 if c.y > 0 else -.28, .75))
        for k in (1, 3):
            b.rod(bot[k], riser, .012, line, 3)
    for s in (-.28, .28):
        b.rod((0, s, .75), (0, s * .7, .25), .025, line, 4)
    pod = _mat("harness_" + name, (44, 46, 54), 0.7)
    b.rod((-.35, 0, .1), (.55, 0, -.05), .27, pod, 8, .2)
    b.rod((.55, 0, -.05), (1.05, 0, 0.0), .2, pod, 8, .07)
    b.rod((-.25, 0, .15), (-.1, 0, .72), .22, b_, 9, .17)
    b.rod((-.06, 0, .75), (-.02, 0, 1.0), .12, _mat("helmet", (232, 232, 228), 0.4), 8, .07)
    return b.mesh("paraglider " + name)


def _smooth_line(pts, step=8.0):
    out = []
    n = len(pts)
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        m = max(2, int(math.dist(p1, p2) / step))
        for k in range(m):
            t = k / m
            out.append(tuple(.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(3)))
    out.append(pts[-1])
    return out


def _lift_clear(line, room, ends=0):
    """No course through a hill: each point at least `room` over the scene's ground, less at the two ends."""
    n = len(line)
    out = []
    for i, (x, y, z) in enumerate(line):
        r = room * (min(1.0, min(i, n - 1 - i) / ends) if ends else 1.0)
        out.append((x, y, max(z, pf.gz(x, y) + r)))
    return out


def paragliders(mp, seed=1968):
    rng = random.Random(seed)
    colours = [((214, 48, 42), (240, 236, 228)), ((236, 186, 38), (36, 44, 60)), ((38, 110, 190), (236, 236, 236)), ((64, 156, 84), (232, 208, 60)), ((230, 108, 34), (40, 60, 120)), ((160, 60, 150), (238, 230, 220))]
    wings = [wing_mesh(str(i), a, b) for i, (a, b) in enumerate(colours)]
    zt = pf.gz(*TOP)
    k = 0
    # soaring in the lift along the face below the launch: flattened circles
    for cx, cy, a, c, z in ((1900, 560, 210, 100, zt + 40), (1640, 700, 260, 130, zt - 70), (2120, 640, 150, 90, zt + 110)):
        n = int(2 * math.pi * a / 9)
        line = [(cx + a * math.cos(2 * math.pi * i / n), cy + c * math.sin(2 * math.pi * i / n), z + 22 * math.sin(2 * math.pi * i / n * 2)) for i in range(n)]
        line = _lift_clear(line + line[:1], 60.0)
        line[-1] = line[0]
        ride(_obj("paraglider %d" % (k + 1), wings[k]), line, speed=10.5, s0=rng.uniform(0, 900), roll=-0.2, summer=False)
        k += 1
    # flights down to the landing field by the valley station
    land = (VALLEY[0] - 90, VALLEY[1] - 40)
    gl = pf.gz(*land)
    start = (TOP[0] - 45, TOP[1] + 45)
    z0 = pf.gz(*start) + 6
    for j, mid in enumerate((((1850, 620), (1350, 560), (1050, 1000)), ((1800, 800), (1250, 1150), (900, 750)), ((2000, 700), (1500, 900), (800, 950)))):
        pts = [(start[0], start[1], z0), (start[0] - 90, start[1] + 110, z0 - 10)]
        for i, (x, y) in enumerate(mid):
            pts.append((x, y, z0 + (gl + 330 - z0) * (i + 1) / 3))
        for i in range(17):                                        # lose the last height in circles over the field
            u = i / 16
            ang = u * 4.5 * math.pi + j
            r = 110 * (1 - .4 * u)
            pts.append((land[0] + r * math.cos(ang), land[1] + r * math.sin(ang), gl + 300 - 270 * u))
        pts += [(land[0] + 60, land[1] - 10, gl + 12), (land[0], land[1], gl + 1.2)]
        line = _lift_clear(_smooth_line(pts), 45.0, ends=18)
        ride(_obj("paraglider %d" % (k + 1), wings[k]), line, "once", speed=10.5, s0=(j * 0.33 + .08) * 3800, dwell=40.0)
        k += 1
    pf.log("movers: %d paragliders (3 soaring by the launch, 3 gliding down to the valley station)" % k)


def build(mp=None):
    """Call in neighbours.py, after the others."""
    del RIDES[:]
    ropeway(mp)
    boats(mp)
    paragliders(mp)
    install_engine()
    pf.log("movers: %d moving things registered" % len(RIDES))


def preview():
    build()
