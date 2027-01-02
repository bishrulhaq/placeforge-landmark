"""Teotihuacan: the Pyramid of the Sun (about 223 m square, 65 m), the Pyramid of the Moon (43 m), their plazas,
the Avenue of the Dead with its stepped platforms, and the Ciudadela with the Temple of the Feathered Serpent.

Site axes: s runs north along the avenue (15.5 degrees east of true north), t runs east of it; the pin is the middle
of the Sun pyramid. Platform places and sizes come from the OpenStreetMap footprints (map/osm.json)."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import mat, done, lathe
import stone as st

HERE = os.path.dirname(os.path.abspath(__file__))
B = math.radians(15.5)
AXIS = -247.0                                    # t of the avenue's centre line
rnd = random.Random(7)
KEEP_OUT = []
FOOT = []                                        # (t0, t1, s0, s1) of everything built: no plants inside


def W(t, s, z=0.0):
    return V((t * math.cos(B) + s * math.sin(B), -t * math.sin(B) + s * math.cos(B), z))


def TS(x, y):
    return (x * math.cos(B) - y * math.sin(B), x * math.sin(B) + y * math.cos(B))


def ground(t, s):
    p = W(t, s)
    return pf.gz(p.x, p.y)


def low(t0, t1, s0, s1):
    return min(ground(t0 + (t1 - t0) * i / 6, s0 + (s1 - s0) * j / 6) for i in range(7) for j in range(7))


def high(t0, t1, s0, s1):
    return max(ground(t0 + (t1 - t0) * i / 6, s0 + (s1 - s0) * j / 6) for i in range(7) for j in range(7))


# bearings of a front in the site's own directions
TO_W, TO_E, TO_S, TO_N = 285.5, 105.5, 195.5, 15.5


def frame(t, s, facing, z):
    p = W(t, s)
    return st.Frame(p.x, p.y, facing, z)


def rect(lu, lw):
    return (-lu / 2, lu / 2, -lw / 2, lw / 2)


# ------------------------------------------------------------------ materials
def materials():
    c = {"dark": (0.066, 0.048, 0.040), "mid": (0.120, 0.088, 0.068), "warm": (0.165, 0.092, 0.062), "light": (0.245, 0.195, 0.148),
         "trim": (0.230, 0.175, 0.128), "floor": (0.250, 0.180, 0.108), "step": (0.195, 0.150, 0.112), "earth": (0.27, 0.19, 0.105),
         "plaster": (0.33, 0.14, 0.09), "carve": (0.30, 0.24, 0.17), "grass": (0.20, 0.17, 0.065), "straw": (0.44, 0.33, 0.135),
         "pyr_a": (0.135, 0.100, 0.076), "pyr_b": (0.195, 0.150, 0.112), "pyr_c": (0.250, 0.200, 0.148), "court": (0.37, 0.245, 0.125), "sand": (0.43, 0.295, 0.150), "worn": (0.245, 0.180, 0.115), "soil": (0.245, 0.170, 0.085), "path": (0.50, 0.355, 0.190), "moss": (0.21, 0.19, 0.08), "canvas": (0.62, 0.64, 0.64), "nopal": (0.075, 0.135, 0.045), "maguey": (0.12, 0.19, 0.15)}
    M = [mat("te_" + k if k not in ("grass", "straw", "nopal", "maguey") else "veg_" + k, v, 0.95) for k, v in c.items()]
    return M, {k: i for i, k in enumerate(c)}


M, I = None, None


def pals():
    global ROUGH, ROUGH_WARM, PAVE, FLOOR
    ROUGH = [I["dark"], I["dark"], I["mid"], I["mid"], I["warm"], I["light"]]
    ROUGH_WARM = [I["dark"], I["mid"], I["mid"], I["warm"], I["warm"], I["light"]]
    PAVE = [I["mid"], I["floor"], I["floor"], I["light"]]
    FLOOR = [I["floor"], I["earth"], I["floor"]]


# ------------------------------------------------------------------ the two great pyramids
CAMS = ((-205.0, -75.0), (110.0, -500.0))        # (t, s) of the close and hero views: the stones stand thickest where these look


def jutting(bm, F, lo, hi, z0, z1):
    """The rows of small dark stones that stick out of the pyramid faces."""
    if st.K != 1.0:
        return
    A, B = st.corners(F, -lo[0], lo[0], -lo[1], lo[1], z0), st.corners(F, -hi[0], hi[0], -hi[1], hi[1], z1)
    rows = max(1, int((z1 - z0) / 1.35))
    for i in range(4):
        a, b, c, d = A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]
        n = (b - a).cross(d - a).normalized()
        u_ = (b - a).normalized()
        v_ = n.cross(u_).normalized()
        for r in range(rows):
            k = (r + 0.5) / rows
            l, rr = a.lerp(d, k), b.lerp(c, k)
            L = (rr - l).length
            x = rnd.uniform(0.3, 1.2)
            while x < L - 0.3:
                p = l.lerp(rr, x / L) + v_ * rnd.uniform(-0.16, 0.16)
                t, s = TS(p.x, p.y)
                near = math.hypot(t - CAMS[0][0], s - CAMS[0][1])
                facing = any((W(ct, cs) - p).dot(n) > 0 for ct, cs in CAMS)
                gap = 1.25 if near < 170 else 2.4 if facing else 5.0
                if near >= 170 and facing and math.hypot(t - CAMS[1][0], s - CAMS[1][1]) > 600:
                    gap = 3.4
                h = rnd.uniform(0.18, 0.31)
                base = [p - u_ * h - v_ * h * 0.8, p + u_ * h - v_ * h * 0.8, p + u_ * h + v_ * h * 0.8, p - u_ * h + v_ * h * 0.8]
                tip = p + n * rnd.uniform(0.26, 0.44) - v_ * 0.05
                m = I["mid"] if rnd.random() < 0.7 else I["dark"]
                for j in range(4):
                    st.quad(bm, [base[j], base[(j + 1) % 4], tip], m)
                x += gap * rnd.uniform(0.75, 1.25)


def terraced(bm, F, bodies, pal, **kw):
    """Bodies of (z0, z1, (half_u, half_w) at the foot, at the head); the ledge between two bodies is paved."""
    pal = [I["pyr_b"]]                                  # one even skin; the page draws the small stones and the slow change of tone
    for i, (z0, z1, a, b) in enumerate(bodies):
        st.tier(bm, F, (-a[0], a[0], -a[1], a[1]), (-b[0], b[0], -b[1], b[1]), z0, z1 - 1.1, pal, loose=True)
        jutting(bm, F, (a[0], a[1]), (b[0], b[1]), z0, z1 - 1.1)
        st.tier(bm, F, (-b[0] - 0.45, b[0] + 0.45, -b[1] - 0.45, b[1] + 0.45), (-b[0] - 0.15, b[0] + 0.15, -b[1] - 0.15, b[1] + 0.15), z1 - 1.1, z1 - 0.3, [I["pyr_a"], I["dark"], I["mid"]], stone=3.6, course=0.8, proud=0.05)
        st.paved(bm, F, (-b[0], b[0], -b[1], b[1]), z1, PAVE, cell=4.0)
        # the kerb of squared stones that edges every terrace
        u0, u1, w0, w1 = -b[0] - 0.55, b[0] + 0.55, -b[1] - 0.55, b[1] + 0.55
        for x0, x1, y0, y1 in ((u0, u1, w0, w0 + 0.8), (u0, u1, w1 - 0.8, w1), (u0, u0 + 0.8, w0 + 0.8, w1 - 0.8), (u1 - 0.8, u1, w0 + 0.8, w1 - 0.8)):
            st.box(bm, F, x0, x1, y0, y1, z1 - 0.3, z1 + 0.25, I["light"] if i < len(bodies) - 1 else I["mid"], bottom=True)


def front_of(bodies, z):
    """How far (w, negative = toward the front) the front face stands at height z."""
    for z0, z1, a, b in bodies:
        if z0 <= z <= z1:
            return -(a[1] + (b[1] - a[1]) * (z - z0) / (z1 - z0))
    return -bodies[-1][3][1]


def climb(bm, F, bodies, i, u0, u1, proud=1.8):
    z0, z1, a, b = bodies[i]
    st.stair(bm, F, u0, u1, -a[1] - proud - 1.2, z0, -b[1] - 0.1, z1, I["step"], I["mid"], alfarda=1.6, rise=0.5)


SUN = [(0.0, 20.0, (112.0, 110.5), (90.0, 88.5)), (20.0, 37.0, (80.0, 78.5), (63.0, 61.5)), (37.0, 49.5, (54.0, 53.0), (40.0, 39.0)),
       (49.5, 56.5, (34.0, 33.0), (28.0, 27.0)), (56.5, 63.0, (23.0, 22.5), (16.0, 15.5))]


def sun(bm):
    t, s = 5.5, 5.5
    z = ground(t - 112, s)
    F = frame(t, s, TO_W, z)
    # a skirt down into the ground, so no side hangs over the slope
    st.tier(bm, F, (-112.6, 112.6, -111.1, 111.1), (-112, 112, -110.5, 110.5), low(t - 113, t + 113, s - 113, s + 113) - z - 1.0, 0.0, ROUGH, stone=3.0, course=1.0)
    terraced(bm, F, SUN, ROUGH, course=1.3, stone=3.0, proud=0.17, jitter=0.16)
    lathe_mound(bm, F, 14.0, 63.0, 2.0)
    # the front platform (adosada): three bodies of slope and panel against the west face, its back inside the pyramid
    r = (-37.0, 37.0, -117.5, -78.0)
    zz = 0.0
    for k, (tal, tab) in enumerate(((2.6, 2.6), (2.4, 2.4), (2.3, 2.3))):
        mid, zz = st.talud_tablero(bm, F, r, zz, tal, tab, ROUGH_WARM, I["trim"], top=PAVE)
        r = (mid[0] + 3.0, mid[1] - 3.0, mid[2] + 4.2, mid[3])
    st.stair(bm, F, -8.0, 8.0, -127.5, -0.2, -116.0, 5.2, I["step"], I["mid"], alfarda=1.6, rise=0.3)
    st.stair(bm, F, -7.0, 7.0, -116.0, 5.2, -109.5, 10.0, I["step"], I["mid"], alfarda=1.4, rise=0.3)
    st.stair(bm, F, -6.0, 6.0, -109.5, 10.0, -103.0, zz, I["step"], I["mid"], alfarda=1.3, rise=0.3)
    # the split stair: two flights up the first body either side of the platform, then one broad flight, then narrower ones
    for side in (-1, 1):
        climb(bm, F, SUN, 0, side * 49 - 5.0, side * 49 + 5.0)
    climb(bm, F, SUN, 1, -11.0, 11.0)
    for side in (-1, 1):
        climb(bm, F, SUN, 2, side * 10 - 3.5, side * 10 + 3.5, 1.2)
    climb(bm, F, SUN, 3, -6.5, 6.5, 0.8)
    climb(bm, F, SUN, 4, -5.5, 5.5, 0.6)
    # the thin stone ribs that stand out on the south face (u = +110 side is north, so south is the right hand side)
    for w_, n in ((-34.0, 2), (28.0, 2), (52.0, 1), (-62.0, 1)):
        for k in range(n):
            x = w_ + 3.4 * k
            za, zb = 0.0, 13.0
            ua, ub = -(112 - 22 * za / 20), -(112 - 22 * zb / 20)
            pts = [F.p(ua - 0.7, x, za), F.p(ua - 0.7, x + 1.0, za), F.p(ub - 0.7, x + 1.0, zb), F.p(ub - 0.7, x, zb)]
            st.quad(bm, pts, I["light"])
            for a, b_ in ((0, 3), (1, 2)):
                st.quad(bm, [pts[a], pts[b_], pts[b_] + F.u * 0.9, pts[a] + F.u * 0.9], I["mid"])
    for _ in range(450):                                        # grass that has seeded itself on the back and north faces
        z0, z1, a, b_ = SUN[rnd.randrange(3)]
        k = rnd.uniform(0.05, 0.85)
        hu, hw = a[0] + (b_[0] - a[0]) * k, a[1] + (b_[1] - a[1]) * k
        x = rnd.uniform(-0.95, 0.95)
        p = F.p(x * hu, hw + 0.2, z0 + (z1 - z0) * k) if rnd.random() < 0.65 else F.p(-hu - 0.2, x * hw, z0 + (z1 - z0) * k)
        for i in range(4):
            d = V((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 0))
            blade(bm, p, d, rnd.uniform(0.25, 0.6), 0.12, I["grass"])
    FOOT.append((t - 123, t + 114, s - 112, s + 112))
    return {"z": z, "F": F}


def lathe_mound(bm, F, r, z, h):
    """The low worn hump of rubble on the flat top."""
    n = 28
    rings = []
    for k, (rr, hh) in enumerate(((1.0, 0.0), (0.72, 0.55), (0.42, 0.85), (0.1, 1.0))):
        rings.append([F.p(r * rr * math.cos(2 * math.pi * i / n) * rnd.uniform(0.9, 1.1), r * rr * math.sin(2 * math.pi * i / n) * rnd.uniform(0.9, 1.1), z + h * hh) for i in range(n)])
    for A, Bn in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            st.quad(bm, [A[i], A[j], Bn[j], Bn[i]], st.pick(ROUGH, A[i]))
    st.quad(bm, rings[-1], I["mid"])


MOON = [(0.0, 12.0, (73.0, 65.0), (61.0, 53.0)), (12.0, 22.0, (55.0, 47.0), (45.0, 37.0)), (22.0, 30.5, (40.0, 32.0), (31.5, 23.5)),
        (30.5, 37.5, (27.5, 19.5), (21.0, 13.5)), (37.5, 43.0, (17.0, 10.5), (12.5, 6.5))]


def moon(bm):
    t, s = AXIS, 768.0
    z = high(t - 30, t + 30, s - 80, s - 66)
    F = frame(t, s, TO_S, z)
    st.tier(bm, F, (-73.6, 73.6, -65.6, 65.6), (-73, 73, -65, 65), low(t - 74, t + 74, s - 95, s + 66) - z - 1.0, 0.0, ROUGH, stone=3.0, course=1.0)
    terraced(bm, F, MOON, ROUGH, course=1.25, stone=2.8, proud=0.16, jitter=0.15)
    # the five-bodied platform in front, slope and framed panel, stepping back and narrowing
    base = low(t - 50, t + 50, s - 95, s - 60) - z
    r = (-49.0, 49.0, -92.0, -52.0)
    zz = 0.0
    st.tier(bm, F, r, r, base - 1.0, 0.0, ROUGH, stone=2.5, course=1.0)
    for k, (tal, tab) in enumerate(((2.2, 2.4), (2.0, 2.3), (2.0, 2.3), (1.9, 2.2), (1.7, 2.0))):
        mid, zz = st.talud_tablero(bm, F, r, zz, tal, tab, ROUGH_WARM, I["trim"], top=PAVE)
        r = (mid[0] + 4.6, mid[1] - 4.6, mid[2] + 3.0, mid[3])
    st.stair(bm, F, -10.0, 10.0, -103.0, -0.3, -88.0, 8.6, I["step"], I["mid"], alfarda=2.0, rise=0.3)
    st.stair(bm, F, -8.0, 8.0, -88.0, 8.6, -70.0, zz + 0.1, I["step"], I["mid"], alfarda=1.8, rise=0.3)
    i0 = next(i for i, b in enumerate(MOON) if b[1] > zz + 1)
    st.stair(bm, F, -6.5, 6.5, front_of(MOON, zz) - 2.6, zz, -MOON[i0][3][1] - 0.1, MOON[i0][1], I["step"], I["mid"], alfarda=1.5)
    for i in range(i0 + 1, len(MOON)):
        climb(bm, F, MOON, i, -5.5 + 0.4 * i, 5.5 - 0.4 * i, 0.8)
    FOOT.append((t - 76, t + 76, s - 105, s + 68))
    return {"z": z, "F": F}


# ------------------------------------------------------------------ platforms
def platform(bm, t0, t1, s0, s1, facing, h, bodies=1, top=None, stairs=True, z=None, pal=None):
    """A talud-tablero platform on its mapped footprint, its stair on the face that looks `facing`."""
    t, s = (t0 + t1) / 2, (s0 + s1) / 2
    lt, ls = t1 - t0, s1 - s0
    lu, lw = (ls, lt) if facing in (TO_W, TO_E) else (lt, ls)
    z = high(t0, t1, s0, s1) - 0.3 if z is None else z
    F = frame(t, s, facing, z)
    depth = max(0.4, z - low(t0, t1, s0, s1) + 0.5)
    r = rect(lu, lw)
    st.tier(bm, F, r, r, -depth, 0.0, ROUGH, stone=2.0, course=0.6)
    zz = 0.0
    each = h / bodies
    for k in range(bodies):
        mid, zz = st.talud_tablero(bm, F, r, zz, each * 0.48, each * 0.52, pal or ROUGH_WARM, I["trim"], top=top or PAVE, inset=each * 0.42)
        r = (mid[0] + each * 0.35, mid[1] - each * 0.35, mid[2] + each * 0.35, mid[3] - each * 0.35)
    if stairs:
        sw = min(max(lu * 0.34, 3.0), 14.0)
        st.stair(bm, F, -sw / 2, sw / 2, -lw / 2 - h * 0.75 - 0.6, -0.2, -lw / 2 + h * 0.5 + 0.6, h + 0.05, I["step"], I["mid"], alfarda=min(1.1, sw * 0.14), rise=0.26)
    FOOT.append((t0 - 3, t1 + 3, s0 - 3, s1 + 3))
    return F, zz


def ruins(bm, pts, h):
    """A walled compound as it stands today: the low outer walls on the mapped outline and the rooms inside."""
    P = [TS(*p) for p in pts]
    ts, ss = [p[0] for p in P], [p[1] for p in P]
    t0, t1, s0, s1 = min(ts), max(ts), min(ss), max(ss)

    def inside(t, s):
        c = False
        for (a, b), (d, e) in zip(P, P[1:] + P[:1]):
            if (b > s) != (e > s) and t < a + (s - b) / (e - b) * (d - a):
                c = not c
        return c

    def wall(a, b, hh, wd):
        a, b = V((*a, 0)), V((*b, 0))
        L = (b - a).length
        for i in range(max(1, int(L / 6))):
            n = max(1, int(L / 6))
            p, q = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
            d = (q - p).normalized()
            e = V((-d.y, d.x, 0)) * wd / 2
            zp, zq = ground(p.x, p.y), ground(q.x, q.y)
            base = [W(*(p - e)[:2], zp - 0.3), W(*(q - e)[:2], zq - 0.3), W(*(q + e)[:2], zq - 0.3), W(*(p + e)[:2], zp - 0.3)]
            lift = hh * rnd.uniform(0.7, 1.15)
            cap_ = [W(*(p - e * 0.75)[:2], zp + lift), W(*(q - e * 0.75)[:2], zq + lift), W(*(q + e * 0.75)[:2], zq + lift), W(*(p + e * 0.75)[:2], zp + lift)]
            for k in range(4):
                j = (k + 1) % 4
                st.face(bm, base[k], base[j], cap_[j], cap_[k], ROUGH_WARM, course=1.0, stone=3.0, proud=0.04, jitter=0.05)
            st.quad(bm, cap_, I["light"])
    for a, b in zip(P, P[1:] + P[:1]):
        wall(a, b, h, 1.4)
    step = 11.0
    for i in range(int((t1 - t0) / step) + 1):
        for j in range(int((s1 - s0) / step) + 1):
            t, s = t0 + i * step + 3, s0 + j * step + 3
            if not inside(t, s):
                continue
            if inside(t + step, s) and rnd.random() < 0.72:
                wall((t, s), (t + step * rnd.choice((1.0, 0.65)), s), h * 0.6, 0.8)
            if inside(t, s + step) and rnd.random() < 0.72:
                wall((t, s), (t, s + step * rnd.choice((1.0, 0.65))), h * 0.6, 0.8)
    FOOT.append((t0 - 2, t1 + 2, s0 - 2, s1 + 2))


MODERN = ("Museo", "Gift", "Palacio de Zacuala", "Yayahuala", "Tetitla", "México Lindo")


def mapped():
    """The site's own footprints from the map: (index, name, outline, t0, t1, s0, s1)."""
    d = json.load(open(os.path.join(HERE, "map", "osm.json")))
    out = []
    for i, e in enumerate(d["buildings"]):
        P = [TS(*p) for p in e["p"]]
        t0, t1 = min(p[0] for p in P), max(p[0] for p in P)
        s0, s1 = min(p[1] for p in P), max(p[1] for p in P)
        name = e.get("name") or ""
        tm, sm = (t0 + t1) / 2, (s0 + s1) / 2
        if not (-395 < tm < 190 and -1400 < sm < 860) or e.get("am") or e["k"] in ("commercial", "roof"):
            continue
        if any(k in name for k in MODERN):
            continue
        out.append((i, name, e["p"], t0, t1, s0, s1))
    return out


def area(P):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1]))) / 2


def platforms(bm_av, bm_moon, bm_ruin):
    n = 0
    for i, name, pts, t0, t1, s0, s1 in mapped():
        tm, sm, lt, ls = (t0 + t1) / 2, (s0 + s1) / 2, t1 - t0, s1 - s0
        if name.startswith(("Pirámide", "Templo", "Adosada")) or (abs(tm - 6) < 25 and abs(sm - 6) < 25):
            continue
        if -420 < tm < 200 and sm < -970:
            continue                                                    # the Ciudadela builds its own
        fill = area([TS(*p) for p in pts]) / max(1.0, lt * ls)
        moon_plaza = 470 < sm < 670 and -345 < tm < -140 and fill > 0.75 and 25 < max(lt, ls) < 45
        if moon_plaza:
            facing = TO_E if tm < AXIS - 40 else TO_W if tm > AXIS + 40 else TO_S
            platform(bm_moon, t0, t1, s0, s1, facing, 10.5 if max(lt, ls) > 32 else 8.5, bodies=4)
            n += 1
        elif fill > 0.7 and min(lt, ls) > 6 and max(lt, ls) < 60:
            facing = TO_E if tm < AXIS else TO_W
            h = min(6.0, max(2.8, min(lt, ls) * 0.3))
            platform(bm_av, t0, t1, s0, s1, facing, h, bodies=2 if h > 3.5 else 1, stairs=min(lt, ls) > 11)
            n += 1
        else:
            ruins(bm_ruin, pts, 2.6 if "Quetzalp" in name else 1.5 if fill < 0.7 else 2.0)
            n += 1
    # the altar in the middle of the Moon's plaza, and the low walls across the avenue that make its sunken courts
    platform(bm_moon, AXIS - 10, AXIS + 10, 612, 632, TO_S, 2.6)
    F = frame(AXIS, 650, TO_S, ground(AXIS, 650) + 0.1)
    for u0, u1, w0, w1 in ((-13, 13, -13, -11.6), (-13, 13, 11.6, 13), (-13, -11.6, -11.6, 11.6), (11.6, 13, -11.6, 11.6)):
        st.tier(bm_moon, F, (u0, u1, w0, w1), (u0 + 0.15, u1 - 0.15, w0 + 0.15, w1 - 0.15), -0.8, 1.7, ROUGH, top=PAVE, course=0.55, stone=1.1)
    for u, w in ((0, 0), (-6, 0), (6, 0), (0, -6), (0, 6), (-8, -8), (8, -8), (-8, 8), (8, 8)):
        st.tier(bm_moon, F, (u - 1.7, u + 1.7, w - 1.7, w + 1.7), (u - 1.3, u + 1.3, w - 1.3, w + 1.3), -0.2, 1.3, ROUGH_WARM, top=PAVE, course=0.45, stone=0.8)
    for s in (-145, -255, -353, -490, -580):
        z = high(AXIS - 34, AXIS + 34, s - 5, s + 5) - 0.6
        platform(bm_av, AXIS - 34, AXIS + 34, s - 4.5, s + 4.5, TO_S, 2.0, stairs=False, z=z)
        F = frame(AXIS, s, TO_S, z)
        for sign in (1, -1):
            st.stair(bm_av, F, -9, 9, -sign * 8.0, ground(AXIS, s - sign * 8) - z, -sign * 3.6, 2.05, I["step"], I["mid"], alfarda=1.0, rise=0.25)
    print("teotihuacan: %d mapped platforms and compounds" % n)


def long_platform(bm, t0, t1, s0, s1, h):
    """A long low bank that follows the ground: sloped stone sides and a flat top."""
    along_s = (s1 - s0) > (t1 - t0)
    L = (s1 - s0) if along_s else (t1 - t0)
    n = max(1, int(L / 14))
    ins = h * 0.8
    rows = []
    for i in range(n + 1):
        if along_s:
            s = s0 + L * i / n
            zz = ground((t0 + t1) / 2, s)
            rows.append([W(t1, s, zz - 0.8), W(t1 - ins, s, zz + h), W(t0 + ins, s, zz + h), W(t0, s, zz - 0.8)])
        else:
            t = t0 + L * i / n
            zz = ground(t, (s0 + s1) / 2)
            rows.append([W(t, s0, zz - 0.8), W(t, s0 + ins, zz + h), W(t, s1 - ins, zz + h), W(t, s1, zz - 0.8)])
    for a, b in zip(rows, rows[1:]):
        st.face(bm, a[0], b[0], b[1], a[1], ROUGH, course=1.0, stone=3.2)
        st.face(bm, b[3], a[3], a[2], b[2], ROUGH, course=1.0, stone=3.2)
        st.quad(bm, [a[1], b[1], b[2], a[2]], st.pick(FLOOR, a[1]))
    for r in (rows[0][::-1], rows[-1]):
        st.quad(bm, r, I["mid"])
    FOOT.append((t0 - 2, t1 + 2, s0 - 2, s1 + 2))


# ------------------------------------------------------------------ the Ciudadela
def ciudadela(bm, bt):
    t0, t1, s0, s1 = -218.0, 188.0, -1388.0, -984.0
    z = ground(-20, -1186)
    H = 6.0
    for a, b_, c, d in ((t0 + 30, t1, s1 - 28, s1), (t0 + 30, t1, s0, s0 + 28), (t1 - 28, t1, s0 + 28, s1 - 28), (t0, t0 + 30, s0, s1)):
        long_platform(bm, a, b_, c, d, H)
    # the fifteen small temple platforms on the walls
    for t in (-139, -85, -33, 15):
        for s, face in ((-1009, TO_S), (-1364, TO_N)):
            platform(bm, t - 11, t + 11, s - 11, s + 11, face, 3.4, z=ground(t, s) + H - 0.2)
    for s in (-1100, -1156, -1213, -1269):
        platform(bm, -205, -185, s - 11, s + 11, TO_E, 2.8, z=ground(-195, s) + H - 0.2)
    for s in (-1140, -1189, -1238):
        platform(bm, 149, 171, s - 11, s + 11, TO_W, 3.4, z=ground(160, s) + H - 0.2)
    # the great stair up the west wall from the avenue, and the one down into the court
    F = frame(-203, -1186, TO_W, ground(-220, -1186))
    st.stair(bm, F, -20, 20, -24.0, -0.3, -10.0, ground(-203, -1186) - F.o.z + H, I["step"], I["mid"], alfarda=2.4, rise=0.3)
    F = frame(-203, -1186, TO_E, ground(-175, -1186))
    st.stair(bm, F, -16, 16, -26.0, -0.3, -10.0, ground(-203, -1186) - F.o.z + H, I["step"], I["mid"], alfarda=2.0, rise=0.3)
    platform(bm, -88, -68, -1196, -1176, TO_W, 2.4)
    # the Temple of the Feathered Serpent: seven bodies of slope and framed panel, painted stone heads on its west front
    t, s = 51.0, -1187.0
    zt = ground(t - 40, s)
    F = frame(t, s, TO_W, zt)
    r = rect(65.0, 65.0)
    st.tier(bt, F, r, r, low(t - 33, t + 33, s - 33, s + 33) - zt - 0.8, 0.0, ROUGH, stone=2.0)
    zz = 0.0
    for k in range(6):                                           # the west front: bodies of slope and framed panel, with heads
        mid, top = st.talud_tablero(bt, F, (-26.0, 26.0, -32.5 + 1.25 * k, -20.0), zz, 1.15, 1.85, ROUGH_WARM, I["trim"], top=PAVE, inset=0.95)
        zc = zz + 2.05
        u, j = mid[0] + 2.2, 0
        while u < mid[1] - 2.0:
            big = (j + k) % 2
            st.box(bt, F, u - 0.55, u + 0.55, mid[2] - (1.2 if big else 0.7), mid[2], zc - 0.5, zc + 0.5, I["carve"], bottom=True)
            st.box(bt, F, u - 0.3, u + 0.3, mid[2] - (1.7 if big else 1.0), mid[2] - (1.2 if big else 0.7), zc - 0.28, zc + 0.12, I["carve"], bottom=True)
            for m in range(6):                                   # the wavy body of the serpent between the heads
                x = u + 0.8 + m * 0.45
                if x + 0.45 < mid[1] - 0.5:
                    dz = 0.22 * math.sin(m * 1.4)
                    st.box(bt, F, x, x + 0.45, mid[2] - 0.2, mid[2], zc - 0.2 + dz, zc + 0.15 + dz, I["carve"], bottom=True)
            u += 4.4
            j += 1
        zz = top
    # the rest of the pyramid stands today as a rough rubble mound with worn steps
    for z0, z1, a, b_ in ((0.0, 7.0, 32.5, 27.5), (7.0, 13.5, 26.0, 21.0), (13.5, 18.5, 19.5, 14.0)):
        st.tier(bt, F, (-a, a, -21.0 + (32.5 - a) * 0.5, a), (-b_, b_, -19.0 + (32.5 - b_) * 0.5, b_), z0, z1, ROUGH_WARM, top=ROUGH, course=0.9, stone=1.6, proud=0.35, jitter=0.6)
    st.stair(bt, F, -6.5, 6.5, -41.0, 0.0, -26.0, zz, I["step"], I["carve"], alfarda=1.5)
    platform(bt, -21, 4, -1212, -1161, TO_W, 12.0, bodies=4, z=zt - 0.2, pal=ROUGH)
    FOOT.append((t - 45, t + 36, s - 36, s + 36))
    # the palaces either side of the temple: low room walls on old floors
    for s0, s1 in ((-1142, -1060), (-1312, -1232)):
        ruins(bm, [(W(a_, b_).x, W(a_, b_).y) for a_, b_ in ((0, s0), (100, s0), (100, s1), (0, s1))], 1.5)
        for i in range(12):
            for j in range(10):
                q = [W(x, y, ground(x, y) + 0.12) for x, y in ((i * 100 / 12, s0 + j * (s1 - s0) / 10), ((i + 1) * 100 / 12, s0 + j * (s1 - s0) / 10),
                                                              ((i + 1) * 100 / 12, s0 + (j + 1) * (s1 - s0) / 10), (i * 100 / 12, s0 + (j + 1) * (s1 - s0) / 10))]
                st.quad(bm, q, I["court"] if (i + j) % 5 else I["light"])
    for t_, s_ in ((-53, -1189), (-68, -1272)):
        zg = ground(t_, s_)
        F = frame(t_, s_, TO_W, zg)
        for u in (-6.5, 0.0, 6.5):
            for w in (-7.5, 7.5):
                st.box(bm, F, u - 0.12, u + 0.12, w - 0.12, w + 0.12, -0.3, 3.0, I["light"])
        st.tier(bm, F, (-7.4, 7.4, -8.6, 8.6), (-6.6, 6.6, -0.3, 0.3), 3.0, 3.9, [I["canvas"]], top=[I["canvas"]], course=1.0, stone=4.0, proud=0.0, jitter=0.0)
    return {"z": z, "top": zt + zz}


# ------------------------------------------------------------------ plants
def free(t, s, pad=1.0):
    return not any(a - pad < t < b and c - pad < s < d for a, b, c, d in FOOT)


def blade(bm, p, d, up, w, m):
    side = d.cross(V((0, 0, 1))).normalized() * w
    tip = p + d * 1.0 + V((0, 0, up))
    st.quad(bm, [p - side, p + side, tip], m)


def tuft(bm, t, s, k):
    p = W(t, s, ground(t, s) - 0.05)
    m = I["straw"] if rnd.random() < 0.7 else I["grass"]
    for i in range(3):
        a = rnd.uniform(0, 6.28)
        d = V((math.cos(a), math.sin(a), 0)) * rnd.uniform(0.15, 0.45) * k
        blade(bm, p + d * 0.4, d, rnd.uniform(0.3, 0.75) * k, 0.07 * k, m)


def nopal(bm, t, s, k):
    """A prickly pear: flat oval pads growing out of one another."""
    def pad(base, up, n, r, depth):
        up = up.normalized()
        side = up.cross(n).normalized()
        c = base + up * r
        ring = [c + side * math.cos(2 * math.pi * i / 7) * r * 0.72 + up * math.sin(2 * math.pi * i / 7) * r for i in range(7)]
        for e in (n * 0.07 * r, -n * 0.07 * r):
            front = [q * 1.0 + e for q in ring]
            st.quad(bm, front if e.dot(n) > 0 else front[::-1], I["nopal"])
        for i in range(7):
            j = (i + 1) % 7
            st.quad(bm, [ring[i] - n * 0.07 * r, ring[j] - n * 0.07 * r, ring[j] + n * 0.07 * r, ring[i] + n * 0.07 * r], I["nopal"])
        if depth:
            for sg in (-1, 1):
                if rnd.random() < 0.85:
                    d2 = (up + side * sg * rnd.uniform(0.3, 0.9)).normalized()
                    n2 = (n + side * rnd.uniform(-0.8, 0.8)).normalized()
                    n2 = (n2 - d2 * n2.dot(d2)).normalized()
                    pad(c + d2 * r * 0.85, d2, n2, r * 0.85, depth - 1)
    base = W(t, s, ground(t, s) - 0.1)
    for i in range(rnd.randint(2, 4)):
        a = rnd.uniform(0, 6.28)
        n = V((math.cos(a), math.sin(a), 0))
        pad(base + n * rnd.uniform(0, 0.6) * k, V((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 1)), n, 0.55 * k, 1)


def maguey(bm, t, s, k):
    """An agave: a rosette of thick pointed leaves."""
    p = W(t, s, ground(t, s) - 0.1)
    for i in range(17):
        a = i * 2.4
        lift = 0.25 + 1.5 * (i / 17)
        d = V((math.cos(a), math.sin(a), 0))
        side = V((-d.y, d.x, 0)) * 0.16 * k
        mid = p + d * 0.65 * k / (0.6 + lift * 0.5) + V((0, 0, 0.65 * k * lift / 1.4))
        tip = p + d * 1.5 * k / (0.6 + lift * 0.55) + V((0, 0, 1.45 * k * lift / 1.5))
        st.quad(bm, [p - side * 0.5, mid - side, mid + side, p + side * 0.5], I["maguey"])
        st.quad(bm, [mid - side, tip, mid + side], I["maguey"])


def plants(mp):
    g, c = bmesh.new(), bmesh.new()
    inside = lambda: (rnd.uniform(-560, 380), rnd.uniform(-1300, 1000))
    open_ = lambda t, s, pad: free(t, s, pad) and abs(t - AXIS) > 34 and not (-340 < t < -150 and 455 < s < 680) and not (-190 < t < 165 and -1360 < s < -1010)

    def near_road(t, s):
        p = W(t, s)
        for r in mp.roads:
            q = r.get("p") or []
            for a, b in zip(q, q[1:]):
                ax, ay, dx, dy = a[0], a[1], b[0] - a[0], b[1] - a[1]
                l2 = dx * dx + dy * dy
                u = 0 if not l2 else max(0, min(1, ((p.x - ax) * dx + (p.y - ay) * dy) / l2))
                if math.hypot(p.x - ax - dx * u, p.y - ay - dy * u) < 5.0:
                    return True
        return False
    n = 0
    while n < (1700 if st.K == 1.0 else 0):
        t, s = inside()
        if open_(t, s, 1.5):
            tuft(g, t, s, rnd.uniform(1.1, 2.3))
            n += 1
    n = 0
    while n < (1500 if st.K == 1.0 else 0):          # grass along both edges of the avenue
        t = AXIS + rnd.choice((-1, 1)) * (rnd.uniform(19.0, 22.5))
        tuft(g, t, rnd.uniform(-940, 640) if rnd.random() < 0.6 else rnd.uniform(320, 520), rnd.uniform(0.6, 1.3))
        n += 1
    for _ in range(900 if st.K == 1.0 else 0):       # tufts in the joints and along the platform feet near the street view
        tuft(g, AXIS + rnd.choice((-1, 1)) * rnd.uniform(9.0, 44.0), rnd.uniform(568, 665), rnd.uniform(0.35, 0.9))
    n = 0
    while n < (220 if st.K == 1.0 else 0):
        t, s = inside()
        if open_(t, s, 4) and not near_road(t, s):
            (nopal if rnd.random() < 0.6 else maguey)(c, t, s, rnd.uniform(0.8, 1.5))
            n += 1
    trees, groves = [], [inside() for _ in range(260)]
    while len(trees) < 10000:
        t, s = rnd.choice(groves)
        t, s = t + rnd.gauss(0, 28), s + rnd.gauss(0, 28)
        if rnd.random() < 0.4:
            t, s = inside()
        bush = rnd.random() < 0.7
        # the plazas stay open: the Sun's, the Moon's and the Ciudadela's court
        if not open_(t, s, 2.5 if bush else 7) or (-232 < t < 178 and -156 < s < 166) or near_road(t, s):
            continue
        p = W(t, s)
        trees.append((p.x, p.y, ground(t, s), rnd.uniform(0.12, 0.28) if bush else rnd.uniform(0.5, 1.0), 1 if rnd.random() < 0.6 else 0, rnd.uniform(0, 6.28)))
    mp.extra_trees = trees
    return g, c


# ------------------------------------------------------------------ people
def visitors():
    """People on the avenue and plazas only: nobody on the pyramids (see RESEARCH.md)."""
    def path(pts, n, width):
        P = []
        for (a, b), (c, d) in zip(pts, pts[1:]):
            k = max(1, int(math.hypot(c - a, d - b) / 12))
            for i in range(k):
                t, s = a + (c - a) * i / k, b + (d - b) * i / k
                p = W(t, s)
                P.append((p.x, p.y, pf.gz(p.x, p.y) + 0.1))
        t, s = pts[-1]
        p = W(t, s)
        P.append((p.x, p.y, pf.gz(p.x, p.y) + 0.1))
        pf.walk(P, people=n, width=width)
    for t, s0, s1, n in ((-262, -130, 140, 34), (-236, -60, 250, 30), (-252, 160, 330, 30), (-252, 385, 430, 10), (-238, 290, 335, 8), (-236, 578, 660, 14), (-260, 576, 655, 14), (-250, -138, -20, 14)):
        path([(t, s0), (t, s1)], n, 9.0)
    path([(-205, -10), (-140, -10), (-128, 40)], 26, 5.0)
    path([(-240, 5), (-150, 5)], 18, 6.0)
    path([(-290, 585), (-250, 645), (-205, 590)], 26, 7.0)
    path([(-130, -126), (150, -126)], 20, 4.0)
    for _ in range(46):
        t, s = rnd.choice(((-247, 640), (-247, 585), (-165, 20), (-180, -25), (-247, 250), (-134, 5)))
        t, s = t + rnd.uniform(-11, 11), s + rnd.uniform(-9, 9)
        if not free(t, s, 0.5):
            continue
        p = W(t, s)
        pf.stand(p.x, p.y, pf.gz(p.x, p.y) + 0.05, facing=rnd.uniform(0, 360))


def surface(bm, t0, t1, s0, s1, cell, lift):
    """One skin of pale packed earth, smooth and of one material: the page gives it its speckle and soft patches."""
    nt, ns = max(1, int((t1 - t0) / cell)), max(1, int((s1 - s0) / cell))
    P = [[bm.verts.new(W(t, s, ground(t, s) + lift)) for t in (t0 + (t1 - t0) * i / nt for i in range(nt + 1))]
         for s in (s0 + (s1 - s0) * j / ns for j in range(ns + 1))]
    for j in range(ns):
        for i in range(nt):
            fc = bm.faces.new([P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]])
            fc.material_index, fc.smooth = I["sand"], True


def footpath(bm, t, s0, s1, sway, half):
    """A line trodden paler by walkers, wandering a little."""
    s, prev = s0, None
    while s <= s1:
        x = t + sway * math.sin(s * 0.045) + sway * 0.5 * math.sin(s * 0.013 + 2.0)
        w = half * (1.0 + 0.3 * math.sin(s * 0.11))
        cur = (W(x - w, s, ground(x - w, s) + 0.19), W(x + w, s, ground(x + w, s) + 0.19))
        if prev:
            st.quad(bm, [prev[0], prev[1], cur[1], cur[0]], I["path"])
        prev = cur
        s += 3.0


def avenue_floor(bm):
    surface(bm, AXIS - 22, AXIS + 22, -975.0, 660.0, 3.6, 0.16)
    surface(bm, -335, -160, 520, 680, 6.0, 0.13)
    surface(bm, -215, -112, -40, 50, 6.0, 0.13)
    footpath(bm, AXIS - 6, -560, 660, 3.0, 1.1)
    footpath(bm, AXIS + 9, -140, 640, 2.4, 0.7)
    for k in range(2600 if st.K == 1.0 else 0):          # pebbles lying in the earth, thickest round the street view
        if k < 900:
            t, s = AXIS + rnd.uniform(-21, 21), rnd.uniform(-560, 640)
        else:
            t, s = AXIS + rnd.uniform(-42, 48), rnd.uniform(560, 650)
        r = rnd.uniform(0.05, 0.17)
        z = ground(t, s) + 0.17
        base = [W(t + r * math.cos(a), s + r * math.sin(a) * 0.8, z - 0.02) for a in (0.3, 1.9, 3.5, 5.0)]
        top = W(t, s, z + r * 0.28)
        m = I[rnd.choice(("worn", "worn", "soil", "mid", "trim", "path"))]
        for i in range(4):
            st.quad(bm, [base[i], base[(i + 1) % 4], top], m)


def rows(bm, mp):
    """The low stepped platforms that line the avenue almost without a break: the map has only some of them."""
    n = 0
    for side in (-1, 1):
        inner, outer = AXIS + side * 23.0, AXIS + side * 36.0
        lo, hi = min(inner, outer), max(inner, outer)
        s = -965.0
        while s < 500:
            L = rnd.uniform(15, 30)
            taken = [d for a, b, c, d in FOOT if a < hi and b > lo and c < s + L and d > s]
            cross = any(s - 6 < x < s + L + 6 for x in (-145, -255, -353, -490, -580))
            gap = (side > 0 and -45 < s + L / 2 < 55)            # the way through to the Sun
            if taken or cross or gap:
                s = max(taken) + 1.5 if taken else s + 7
                continue
            deep = rnd.uniform(10, 15)
            t0, t1 = sorted((inner, inner + side * deep))
            h = rnd.choice((2.6, 3.0, 3.6, 4.2, 4.8))
            platform(bm, t0, t1, s, s + L, TO_E if side < 0 else TO_W, h, bodies=2 if h > 3 else 1, stairs=rnd.random() < 0.7)
            del FOOT[-1]
            FOOT.append((t0 - 1, t1 + 1, s - 1, s + L + 1))
            n += 1
            s += L + rnd.uniform(1.5, 4.0)
    print("teotihuacan: %d platforms added along the avenue" % n)


def build(mp):
    global M, I
    M, I = materials()
    pals()
    st.RISER = I["mid"]
    bs, bm_, ba, br, bc, bt, bf = (bmesh.new() for _ in range(7))
    S = sun(bs)
    Mo = moon(bm_)
    platforms(ba, bm_, br)
    rows(ba, mp)
    # the platform that frames the Sun on the north, east and south
    long_platform(br, -118, 176, 150, 164, 3.2)
    long_platform(br, -118, 176, -154, -140, 3.2)
    long_platform(br, 162, 176, -140, 150, 3.2)
    C = ciudadela(bc, bt)
    avenue_floor(bf)
    g, c = plants(mp)
    for name, bm in (("te_sun", bs), ("te_moon", bm_), ("te_avenue", ba), ("te_compounds", br), ("te_ciudadela", bc), ("te_serpent", bt), ("ground_avenue", bf)):
        print("teotihuacan tris", name, sum(len(f.verts) - 2 for f in bm.faces))
        done(name, bm, M)
    done("veg_grass", g, M)
    done("veg_cactus", c, M)
    visitors()
    top = lambda F, bodies: F.o.z + bodies[-1][1]
    return {"height": 65.0, "sun_height": 65.0, "moon_height": MOON[-1][1]}


MEASURES = {"sun_height": 63.0 + 2.0, "sun_side_ew": 2 * SUN[0][2][1], "sun_side_ns": 2 * SUN[0][2][0], "moon_height": MOON[-1][1],
            "moon_wide": 2 * MOON[0][2][0], "moon_deep": 2 * MOON[0][2][1]}
