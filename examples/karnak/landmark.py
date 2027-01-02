"""The Precinct of Amun-Re at Karnak, Luxor. Local +x runs along the temple axis from the river (bearing 117),
local +y to bearing 27; y = 0 is the axis. Plan positions of pylons and walls follow the OpenStreetMap footprints,
the hall's column grid the published plan: 16 rows, 12 great columns in the two middle rows, 61 on each side."""
import bmesh, bpy, json, math, os, random, sys
from mathutils import Vector as V, Matrix
import pf_core as pf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import *

BEAR = 27.0
EX, EY = V((math.sin(math.radians(117)), math.cos(math.radians(117)))), V((math.sin(math.radians(27)), math.cos(math.radians(27))))
AT = (EY.x * 11.0, EY.y * 11.0)


def W(u, y):
    """Local (along the axis, across it) to world metres."""
    return (AT[0] + EX.x * u + EY.x * y, AT[1] + EX.y * u + EY.y * y)


def L(e, n):
    e, n = e - AT[0], n - AT[1]
    return (e * EX.x + n * EX.y, e * EY.x + n * EY.y)


# the precinct's mudbrick wall, local (u, y): traced by eye against the map, so its line is approximate
PRECINCT = [(-128, 61), (-128, 185), (60, 205), (300, 165), (335, 40), (335, -175), (225, -205), (60, -235), (25, -365),
            (-75, -378), (-180, -372), (-180, -250), (-140, -200), (-140, -56), (-128, -55)]
KEEP_OUT = []
rnd = random.Random(11)
SAND, COL, PALE, CARVE, RED_P, BLUE_P, OCHRE, SOFFIT, RUB, MUD, MUD2, GRAN, GRAN2, PAVE, DARK, WALL, LINTEL, GRAVEL, SCRUB, ROPE, SKIN, WHITE, NAVY, CLAY, TEAL, BLACK, STRAW, ROSE, FIELD1, FIELD2, FIELD3 = range(31)
MEASURES = {}
H_GREAT, H_SMALL = 21.0, 15.0
UC = 0.5                                    # middle of the hall along the axis
GREAT_Y, ROWS_Y = 5.7, [12.9, 19.0, 25.1, 31.2, 37.3, 43.4, 49.5]


def mats():
    warm = (1.0, 0.62, 0.28)
    t = [("ka_sand", (0.57, 0.315, 0.11), 0.10), ("ka_shaft", (0.62, 0.32, 0.10), 0.16), ("ka_pale", (0.66, 0.41, 0.17), 0.12),
         ("ka_carve", (0.38, 0.19, 0.062), 0.05), ("ka_red", (0.38, 0.12, 0.035), 0.05), ("ka_blue", (0.20, 0.25, 0.17), 0.05),
         ("ka_ochre", (0.58, 0.29, 0.05), 0.08), ("ka_soffit", (0.40, 0.22, 0.065), 0.14), ("ka_rubble", (0.48, 0.28, 0.12), 0.05),
         ("ka_mudbrick", (0.27, 0.165, 0.085), 0.0), ("ka_mudbrick2", (0.34, 0.22, 0.12), 0.0), ("ka_granite", (0.46, 0.22, 0.13), 0.22),
         ("ka_granite2", (0.33, 0.155, 0.095), 0.18), ("ka_paving", (0.56, 0.38, 0.19), 0.03), ("ka_dark", (0.035, 0.022, 0.012), 0.0),
         ("ka_wallcarve", (0.57, 0.315, 0.11), 0.10), ("ka_lintel", (0.58, 0.33, 0.12), 0.12), ("ka_gravel", (0.40, 0.29, 0.17), 0.0),
         ("ka_scrub", (0.10, 0.13, 0.04), 0.0), ("ka_rope", (0.16, 0.09, 0.04), 0.0),
         ("ka_skin", (0.35, 0.17, 0.09), 0.0), ("ka_cloth_white", (0.72, 0.69, 0.60), 0.0), ("ka_cloth_navy", (0.03, 0.06, 0.15), 0.0),
         ("ka_cloth_clay", (0.35, 0.08, 0.04), 0.0), ("ka_cloth_teal", (0.03, 0.17, 0.17), 0.0), ("ka_cloth_black", (0.025, 0.025, 0.03), 0.0),
         ("ka_cloth_straw", (0.55, 0.38, 0.14), 0.0), ("ka_cloth_rose", (0.50, 0.17, 0.17), 0.0),
         ("kg_field1", (0.07, 0.17, 0.025), 0.0), ("kg_field2", (0.12, 0.22, 0.04), 0.0), ("kg_field3", (0.30, 0.25, 0.08), 0.0)]
    return [mat(n, c, 0.92, 0.0, warm if k else None, k) for n, c, k in t]


def obj(name, bm, M):
    return done(name, bm, M, BEAR, AT)


def quad(bm, pts, m, sm=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = m, sm


def block(bm, x0, x1, y0, y1, z0, z1, m=SAND, bx0=0.0, bx1=None, by0=0.0, by1=None):
    """A stone mass whose faces lean in by bx0/bx1/by0/by1 metres at the top."""
    bx1 = bx0 if bx1 is None else bx1
    by1 = by0 if by1 is None else by1
    loft(bm, [[V((x0, y0, z0)), V((x1, y0, z0)), V((x1, y1, z0)), V((x0, y1, z0))],
              [V((x0 + bx0, y0 + by0, z1)), V((x1 - bx1, y0 + by0, z1)), V((x1 - bx1, y1 - by1, z1)), V((x0 + bx0, y1 - by1, z1))]], m)


SOLID = []                       # discs (u, y, radius) where something stands: no visitor inside
LAKE = []                       # the sacred lake's outline in local (u, y): nothing is scattered in the water


def dry(u, y, gap=9.0):
    if not LAKE:
        d = json.load(open(os.path.join(HERE, "map", "osm.json")))
        p = min((w["p"] for w in d["water"]), key=lambda p: math.hypot(sum(q[0] for q in p) / len(p) - 89, sum(q[1] for q in p) / len(p) + 182))
        LAKE.extend(L(*q) for q in p)
    return not any(in_poly(LAKE, u + dx, y + dy) for dx, dy in ((0, 0), (gap, 0), (-gap, 0), (0, gap), (0, -gap), (gap, gap), (-gap, -gap)))


def rubble(bm, cx, cy, rx, ry, n, z=0.0, s=1.0):
    """Fallen blocks, squared and lying any way."""
    for _ in range(n):
        x, y = cx + rnd.uniform(-rx, rx), cy + rnd.uniform(-ry, ry)
        if not dry(x, y):
            continue
        a, w, d, h = rnd.uniform(0, 3.14), rnd.uniform(0.7, 2.0) * s, rnd.uniform(0.5, 1.2) * s, rnd.uniform(0.45, 1.0) * s
        c, si = math.cos(a), math.sin(a)
        r = [V((x + c * px - si * py, y + si * px + c * py, z - 0.05)) for px, py in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
        loft(bm, [r, [p + V((0, 0, h)) for p in r]], rnd.choice((RUB, SAND, PALE)))


# ---------------------------------------------------------------- columns
def column_mesh(bm, great, variant):
    """Smooth shaft and capital in one skin. The carved registers, paint and weathering are drawn on the page (carve.py)."""
    seg = 28
    if great:
        base_r, base_h, total, abac, ab_h = 2.55, 0.9, H_GREAT, 2.5, 1.4
        prof = [(1.52, 0.9), (1.66, 1.6), (1.74, 2.6), (1.78, 4.0), (1.74, 7.0), (1.66, 12.0), (1.54, 17.0)]
        for k in range(3):                                          # the ties under the capital
            z = 17.0 + k * 0.28
            prof += [(1.60, z + 0.02), (1.61, z + 0.22), (1.54, z + 0.28)]
        prof += [(1.62, 17.95), (1.72, 18.6), (1.98, 19.5), (2.38, 20.3), (2.70, 20.85), (2.68, 20.97), (2.55, 21.0), (1.0, 21.0)]
    else:
        base_r, base_h, total, abac, ab_h = 1.88, 0.8, H_SMALL, 2.2, 1.0
        prof = [(1.28, 0.8), (1.38, 1.4), (1.43, 2.2), (1.45, 3.4), (1.40, 6.0), (1.33, 8.5), (1.15, 11.25)]
        for k in range(3):
            z = 11.25 + k * 0.28
            prof += [(1.20, z + 0.02), (1.21, z + 0.22), (1.15, z + 0.28)]
        prof += [(1.24, 12.3), (1.40, 12.8), (1.44, 13.4), (1.36, 13.9), (1.06, 14.9), (1.0, 15.0)]
    lathe(bm, [(base_r, -0.1), (base_r, base_h * 0.5 - 0.02), (base_r - 0.05, base_h * 0.5), (base_r - 0.02, base_h * 0.5 + 0.03), (base_r - 0.06, base_h - 0.1), (base_r - 0.22, base_h), (0.5, base_h)], n=seg, mat=RUB, smooth=False)
    lathe(bm, prof, n=seg, mat=COL)
    box(bm, -abac / 2, -abac / 2, abac / 2, abac / 2, total, total + ab_h, SAND)


def columns(M, coll_spots):
    meshes = {}
    for i, (u, y, great, z_scale) in enumerate(coll_spots):
        var = 0
        key = (great, var)
        if key not in meshes:
            bm = bmesh.new()
            column_mesh(bm, great, var)
            meshes[key] = pf.mesh_obj("ka_column_%s" % ("great" if great else "bud"), bm, M)
            first = meshes[key]
            ob = first
        else:
            ob = bpy.data.objects.new("ka_column", meshes[key].data)
            meshes[key].users_collection[0].objects.link(ob)
        x, yy = W(u, y)
        ob.location = (x, yy, 0.0)
        ob.rotation_euler = (0, 0, math.radians(90 - 117))


def hall(M):
    spots = [(UC + du, s * GREAT_Y, True, 1.0) for s in (-1, 1) for du in (-20, -12, -4, 4, 12, 20)]
    us = [UC + 5.6 * (i - 4) for i in range(9)]
    for s in (-1, 1):
        for j, y in enumerate(ROWS_Y):
            for u in (us[1:8] if j == 0 else us):
                spots.append((u, s * y, False, 1.0))
    columns(M, spots)
    SOLID.extend((u, y, 3.0 if g else 2.4) for u, y, g, _ in spots)
    SOLID.extend([(45.8, -5.6, 3.5), (68.0, 5.8, 3.8), (-42.5, 7.6, 4.0)] + [(u, s_ * 7.2, 2.6) for u in (-96, -89, -82, -75, -68) for s_ in (-1, 1)])
    MEASURES["columns"] = len(spots)
    b = bmesh.new()
    # architraves: east to west on the side rows (a few are gone), on the great rows only partly
    for s in (-1, 1):
        for j, y in enumerate(ROWS_Y):
            span = us[1:8] if j == 0 else us
            for a, c in zip(span, span[1:]):
                if j > 0 and rnd.random() < (0.10 if s < 0 else 0.22):
                    continue
                box(b, a + 0.03, s * y - 0.8, c - 0.03, s * y + 0.8, 16.0, 17.6, LINTEL)
        gus = [UC + d for d in (-20, -12, -4, 4, 12, 20)]
        for i, (a, c) in enumerate(zip(gus, gus[1:])):
            if (s < 0 and i != 1) or (s > 0 and i in (3, 4)):
                box(b, a + 0.03, s * GREAT_Y - 1.0, c - 0.03, s * GREAT_Y + 1.0, 22.4, 24.0, LINTEL)
    # the clerestory: piers over the first side row and stone grilles between them. South side best kept.
    grille_bays = {-1: (1, 2, 3, 4, 5, 6), 1: (3, 4, 5)}
    for s in (-1, 1):
        y = s * ROWS_Y[0]
        bays = grille_bays[s]
        for i in range(1, 8):
            u = us[i]
            full = i in bays or (i - 1) in bays
            box(b, u - 0.85, y - 0.75, u + 0.85, y + 0.75, 17.6, 23.0 if full else 18.6 + rnd.random() * 1.6, SAND)
        for i in bays:
            a, c = us[i] + 0.85, us[i + 1] - 0.85
            box(b, a - 0.01, y - 0.55, c + 0.01, y + 0.55, 17.6, 18.5, SAND)
            box(b, a - 0.01, y - 0.55, c + 0.01, y + 0.55, 22.1, 23.0, SAND)
            n = 6
            w = (c - a) / n
            for k in range(n + 1):
                xa = a + k * w
                box(b, max(a - 0.01, xa - 0.17), y - 0.28, min(c + 0.01, xa + 0.17), y + 0.28, 18.5, 22.1, PALE)
        a, c = us[min(bays)] - 0.9, us[max(bays) + 1] + 0.9
        box(b, a, y - 1.0, c, y + 1.0, 23.0, 24.0, SAND)
        # a cornice below the windows
        box(b, us[1] - 1.0, y - 1.05, us[7] + 1.0, y + 1.05, 17.6, 17.95, PALE)
    # roof slabs still in place: patches over the side aisles, and one stretch of the high roof
    for s, j, i0, i1 in ((-1, 0, 1, 7), (-1, 1, 3, 8), (1, 0, 4, 7), (1, 5, 0, 3), (-1, 5, 5, 8)):
        y0, y1 = sorted((s * ROWS_Y[j], s * ROWS_Y[j + 1]))
        for i in range(i0, i1):
            box(b, us[i] + 0.06, y0 + 0.06, us[i + 1] - 0.06, y1 - 0.06, 17.6, 18.5, SAND)
            for k, m in enumerate((SOFFIT, RED_P, SOFFIT, BLUE_P, SOFFIT, CARVE, SOFFIT)):
                xa, xb = us[i] + 0.3 + k * 0.72, us[i] + 0.3 + k * 0.72 + (0.62 if m == SOFFIT else 0.1)
                xa, xb = (xa, xb) if m == SOFFIT else (xa, xa + 0.1)
                quad(b, [V((xa, y0 + 0.9, 17.57)), V((xa, y1 - 0.9, 17.57)), V((xb, y1 - 0.9, 17.57)), V((xb, y0 + 0.9, 17.57))], m)
    # the north and south walls, with a door each
    for s in (-1, 1):
        y0, y1 = sorted((s * 51.6, s * 54.2))
        u = -26.0
        while u < 27.0:
            u1 = min(27.0, u + 4.4)
            h = (17.6 if s > 0 else 14.5) + rnd.uniform(-1.5, 0.4)
            spans = ((u, min(u1, -2.5)), (max(u, 3.5), u1)) if u < 3.5 and u1 > -2.5 else ((u, u1),)
            for a, c in spans:
                if c - a > 0.05:
                    crumble(b, a, c, y0, y1, h - 2.6, h + 0.4, WALL, along="x")
            if len(spans) == 2:
                box(b, max(u, -2.5), y0, min(u1, 3.5), y1, 9.0, 11.0, WALL)
            u = u1
    obj("ka_hall", b, M)
    MEASURES["hall_across"] = 2 * 51.6
    MEASURES["hall_deep"] = 26.5 + 26.0


def crumble(bm, x0, x1, y0, y1, core, h, m=SAND, bat=0.0, course=0.7, along="y", core_m=None):
    """A broken wall or pylon: a solid core up to `core`, then courses of single blocks that give out one by one, so the
    top steps down and corners are missing. The run of the wall is `along` x or y. One stack always reaches `h`."""
    core = max(0.3, core)
    block(bm, x0, x1, y0, y1, -0.1, core, m if core_m is None else core_m, bat)
    a0, a1, b0, b1 = (y0 + bat, y1 - bat, x0 + bat, x1 - bat) if along == "y" else (x0 + bat, x1 - bat, y0 + bat, y1 - bat)
    n = max(1, int(round((a1 - a0) / 2.6)))
    step = (a1 - a0) / n
    peak = rnd.randrange(n)
    tops, v = [], rnd.random()
    for i in range(n):
        v = min(1.0, max(0.0, v + rnd.uniform(-0.2, 0.2)))
        tops.append(h if i == peak else core + (h - core) * v)
    thick = b1 - b0
    rows = max(1, min(3, int(thick / 2.2)))
    for i in range(n):
        for r in range(rows):
            ta, tb = b0 + thick * r / rows, b0 + thick * (r + 1) / rows
            top = tops[i] if (r == 0 or i == peak) else max(core, tops[i] - rnd.choice((0.0, 0.0, course, 2 * course)))
            z = core
            while z < top - 0.15:
                z1 = min(top, z + course)
                if top - z1 < 0.2:
                    z1 = top
                j0, j1 = rnd.uniform(0.0, 0.05), rnd.uniform(0.0, 0.05)
                p, q = a0 + step * i + rnd.uniform(0.0, 0.06), a0 + step * (i + 1) - rnd.uniform(0.0, 0.06)
                xa, xb, ya, yb = (ta + j0, tb - j1, p, q) if along == "y" else (p, q, ta + j0, tb - j1)
                box(bm, xa, ya, xb, yb, z - 0.02, z1, RUB if rnd.random() < 0.12 else m)
                z = z1


def tower(bm, x0, x1, y0, y1, h, outer, bxm, ragged=1.6, windows=0, carve=0.0):
    """One pylon tower: faces lean in, the top broken in steps of block work. carve: its faces carry relief."""
    core = h - max(ragged * 1.8, 2.2)
    m = WALL if carve else SAND
    crumble(bm, x0, x1, y0, y1, core, h, SAND, bxm * core / max(h, 1.0), 0.72, "y", m)
    for x, d in ((x0, -1), (x1, 1)):                                   # fallen blocks at the foot
        rubble(bm, x + d * 2.2, (y0 + y1) / 2, 1.2, (y1 - y0) / 2.4, int((y1 - y0) / 7), 0.0, 1.0) if carve else None
    if windows:
        b_ = bxm * core / h
        for z in (h * 0.55, h * 0.68):
            for i in range(windows):
                yy = y0 + (y1 - y0) * (i + 0.75) / (windows + 0.5)
                for xf, d in ((x0 + b_ * min(z, core) / core, -1), (x1 - b_ * min(z, core) / core, 1)):
                    box(bm, xf - 0.1, yy - 0.45, xf + 0.1, yy + 0.45, z, z + 1.0, DARK)


def broken(bm, x0, x1, y0, y1, h):
    """A pylon tower that is mostly gone: stepped stumps of block work with gaps and fallen stone."""
    y = y0
    while y < y1 - 0.5:
        c = min(y1, y + rnd.uniform(4.0, 9.0))
        hh = h * rnd.choice((0.3, 0.45, 0.65, 0.85, 1.0))
        crumble(bm, x0 + rnd.uniform(0, 0.6), x1 - rnd.uniform(0, 0.6), y, c, hh * 0.35, hh, SAND, 0.15)
        rubble(bm, x0 - 1.6, (y + c) / 2, 1.2, (c - y) / 2, 4)
        rubble(bm, x1 + 1.6, (y + c) / 2, 1.2, (c - y) / 2, 4)
        y = c + (rnd.uniform(1.2, 2.0) if rnd.random() < 0.3 else 0.0)


def gate(bm, x0, x1, half, h, lintel=True):
    """The door through a pylon: two jambs with a lintel and a rounded-off cornice over it."""
    for s in (-1, 1):
        a, c = sorted((s * half, s * (half + 1.6)))
        box(bm, x0 - 0.4, a, x1 + 0.4, c, -0.1, h, PALE)
    if lintel:
        box(bm, x0 - 0.4, -half - 0.02, x1 + 0.4, half + 0.02, h - 2.6, h - 0.8, PALE)
        block(bm, x0 - 0.5, x1 + 0.5, -half - 1.7, half + 1.7, h, h + 1.1, SAND, -0.5)
        for xf, d in ((x0 - 0.42, -1), (x1 + 0.42, 1)):
            for m, dz in ((OCHRE, 0), (BLUE_P, 0.45), (RED_P, 0.9)):
                box(bm, xf - 0.04, -half, xf + 0.04, half, h - 2.3 + dz, h - 2.0 + dz, m)


def pylons(M):
    b = bmesh.new()
    # first pylon: unfinished, never carved. 113 m wide, 15 m thick; towers as measured
    tower(b, -135, -120, -53.6, -5.0, 31.65, -1, 2.6, 2.2, 5)
    tower(b, -135, -120, 5.0, 59.4, 21.7, 1, 2.0, 1.8, 5)
    gate(b, -133, -122, 3.6, 17.0, False)
    MEASURES["pylon_wide"] = 59.4 + 53.6
    MEASURES["pylon_south"] = 31.65
    MEASURES["pylon_north"] = 21.7
    obj("ka_pylon1", b, M)
    b = bmesh.new()
    tower(b, -39, -26.2, -43, -5.0, 24.0, -1, 1.8, 3.5, 0, 14)
    tower(b, -39, -26.2, 5.0, 55, 27.0, 1, 2.0, 4.5, 0, 14)
    gate(b, -38, -27, 3.5, 22.0)
    rubble(b, -42, 30, 2, 16, 26)
    rubble(b, -42, -28, 2, 10, 14)
    obj("ka_pylon2", b, M)
    b = bmesh.new()
    tower(b, 27.2, 38, -45, -5.0, 14.0, -1, 1.1, 8.0, 0, 6)
    tower(b, 27.2, 38, 3.8, 47, 15.5, 1, 1.2, 9.0, 0, 6)
    gate(b, 28, 37, 2.9, 15.5)
    # fourth, fifth, sixth: lower and much broken
    for x0, x1, ya, yb, h, ha in ((53, 60.5, -46, 32, 12.5, 2.4), (75.6, 83.6, -46, 31, 9.0, 2.4), (91.4, 96, -26, 25, 7.5, 2.0)):
        broken(b, x0, x1, ya, -ha - 1.6, h)
        broken(b, x0, x1, ha + 1.6, yb, h * 0.9)
        gate(b, x0 + 0.5, x1 - 0.5, ha, h * 0.95, h < 8)
    obj("ka_pylons", b, M)


def bud_col(bm, x, y, h, r, z=0.0, cap=True):
    lathe(bm, [(r * 1.35, z - 0.1), (r * 1.35, z + 0.45), (r * 0.92, z + 0.5), (r * 1.06, z + 1.6), (r * 0.82, z + h * 0.76)] +
              ([(r * 0.86, z + h * 0.77), (r * 1.05, z + h * 0.84), (r * 0.72, z + h), (0.05, z + h)] if cap else [(0.05, z + h * 0.76 + 0.02)]), x, y, 12, COL, False)
    if cap:
        box(bm, x - r * 0.85, y - r * 0.85, x + r * 0.85, y + r * 0.85, z + h, z + h + r * 0.6, SAND)
        for k in range(3):
            zz = z + h * 0.72 + k * 0.16
            lathe(bm, [(r * 0.85, zz), (r * 0.90, zz + 0.04), (r * 0.85, zz + 0.08)], x, y, 12, CARVE, False)


def open_col(bm, x, y, h, r):
    lathe(bm, [(r * 1.6, -0.1), (r * 1.6, 1.3), (r * 0.94, 1.35), (r * 1.08, 3.0), (r * 0.84, h * 0.82), (r * 0.9, h * 0.85),
               (r * 1.15, h * 0.90), (r * 2.05, h - 0.35), (r * 2.0, h - 0.25), (r * 0.6, h - 0.25)], x, y, 20, COL, True)
    box(bm, x - r * 0.75, y - r * 0.75, x + r * 0.75, y + r * 0.75, h - 0.27, h, SAND)
    for z in [2.4 + k * (h * 0.74 - 2.4) / 22 for k in range(23)]:      # the drum joints
        rr = r * (1.08 - 0.24 * (z - 3.0) / (h * 0.82 - 3.0)) if z > 3 else r * 1.05
        lathe(bm, [(rr - 0.02, z), (rr + 0.025, z + 0.03), (rr - 0.02, z + 0.06)], x, y, 20, CARVE, False)


def oval(bm, rings, m, n=12):
    """A smooth body through ellipses (x, z centre, half width, half height), along +x."""
    R = [[bm.verts.new((x, w * math.cos(2 * math.pi * i / n), z + hh * math.sin(2 * math.pi * i / n))) for i in range(n)] for x, z, w, hh in rings]
    for A, B in zip(R, R[1:]):
        for i in range(n):
            f = bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
            f.material_index, f.smooth = m, True
    bm.faces.new(R[0][::-1]).material_index = m
    bm.faces.new(R[-1]).material_index = m


def ram_mesh(bm):
    """Looking along +x, on its plinth. About 3.3 m long and 2.3 m high in all."""
    box(bm, -1.85, -0.85, 1.85, 0.85, -0.05, 0.18, RUB)
    box(bm, -1.62, -0.66, 1.62, 0.66, 0.18, 0.92, SAND)
    box(bm, -1.74, -0.76, 1.74, 0.76, 0.92, 1.08, PALE)
    oval(bm, [(-1.55, 1.40, 0.12, 0.16), (-1.40, 1.48, 0.38, 0.40), (-1.00, 1.56, 0.47, 0.49), (-0.50, 1.47, 0.34, 0.40), (0.05, 1.47, 0.34, 0.40), (0.55, 1.55, 0.40, 0.48), (0.90, 1.52, 0.30, 0.42), (1.02, 1.45, 0.10, 0.20)], PALE)
    oval(bm, [(0.45, 1.75, 0.30, 0.34), (0.70, 2.05, 0.25, 0.30), (0.88, 2.30, 0.20, 0.23)], PALE)      # neck and mane
    oval(bm, [(0.68, 2.34, 0.10, 0.12), (0.84, 2.40, 0.23, 0.25), (1.08, 2.34, 0.19, 0.21), (1.34, 2.16, 0.11, 0.13), (1.46, 2.08, 0.05, 0.07)], PALE)      # head and nose
    for side in (-1, 1):
        oval(bm, [(-1.15, 1.22, 0.06, 0.08), (-0.95, 1.30, 0.14, 0.22), (-0.55, 1.22, 0.13, 0.14), (-0.20, 1.16, 0.09, 0.08)], PALE, 8)
        for v in bm.verts[-32:]:
            v.co.y += side * 0.42
        oval(bm, [(0.45, 1.20, 0.13, 0.13), (1.45, 1.18, 0.11, 0.10), (1.66, 1.14, 0.12, 0.07), (1.72, 1.12, 0.04, 0.04)], PALE, 8)      # foreleg
        for v in bm.verts[-32:]:
            v.co.y += side * 0.24
        pts = [V((0.88 + 0.30 * r * math.cos(a), side * (0.23 + 0.10 * k / 7), 2.32 + 0.30 * r * math.sin(a))) for k, (a, r) in enumerate([(1.5 + 0.72 * i, 1.0 - 0.07 * i) for i in range(8)])]
        for k, (p0, p1) in enumerate(zip(pts, pts[1:])):
            prism(bm, p0, p1, 0.085 - k * 0.008, 0.077 - k * 0.008, 8, RUB, True, True)


RAMS = {}


def ram(M, x, y, face, s=1.0, local=True):
    """A small ram-headed sphinx: one shared mesh. x, y in the local frame unless local=False."""
    if "o" not in RAMS:
        bm = bmesh.new()
        ram_mesh(bm)
        RAMS["o"] = ob = pf.mesh_obj("ka_ram", bm, M)
    else:
        ob = bpy.data.objects.new("ka_ram", RAMS["o"].data)
        RAMS["o"].users_collection[0].objects.link(ob)
    yaw = math.atan2(face[1], face[0])
    if local:
        x, y = W(x, y)
        yaw += math.radians(-27)
    ob.location, ob.scale, ob.rotation_euler = (x, y, 0.0), (s, s, s), (0, 0, yaw)


def pharaoh(bm, x, y, h, face, z=0.0):
    """A standing royal statue as a simple block figure: no face."""
    f, t = V((face[0], face[1], 0)), V((-face[1], face[0], 0))
    o = V((x, y, z))

    def part(a, w, z0, z1, da=0.0, w1=None):
        w1 = w if w1 is None else w1
        loft(bm, [[o + f * (da + sa * aa) + t * sw * ww + V((0, 0, zz)) for sa, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for zz, ww, aa in ((z0, w, a), (z1, w1, a))], PALE)
    part(h * 0.14, h * 0.15, -0.05, h * 0.12)
    part(h * 0.035, h * 0.075, h * 0.12, h * 0.45, h * 0.03)
    part(h * 0.055, h * 0.085, h * 0.45, h * 0.56)
    part(h * 0.05, h * 0.075, h * 0.56, h * 0.74, 0.0, h * 0.12)
    part(h * 0.045, h * 0.055, h * 0.75, h * 0.84, 0.0, h * 0.05)
    part(h * 0.035, h * 0.045, h * 0.84, h * 0.97, -h * 0.005, h * 0.02)
    part(h * 0.03, h * 0.14, -0.05, h * 0.86, -h * 0.09, h * 0.05)                 # back pillar


def courtyard(M):
    b = bmesh.new()
    # side walls of the great court with their rows of bud columns
    for s in (-1, 1):
        yw = s * 42.0
        spans = ((-121, -40),) if s > 0 else ((-121, -84), (-55, -40))
        for a, c in spans:
            y0, y1 = sorted((yw, yw + s * 2.4))
            u = a
            while u < c - 0.1:
                u1 = min(c, u + 5)
                crumble(b, u, u1, y0, y1, 8.6 + rnd.uniform(-1.4, 0.4), 12.0 + rnd.uniform(-1.2, 0.0), SAND, along='x')
                u = u1
            u = a + 2.4
            while u < c - 1.0:
                if not (s > 0 and u < -99):
                    bud_col(b, u, s * 37.6, 9.2, 1.05)
                u += 4.6
            lo, hi = (-97.0, c) if s > 0 else (a, c)
            y0, y1 = sorted((s * 36.6, s * 38.6))
            box(b, lo + 1.0, y0, hi - 0.6, y1, 9.83, 11.0, SAND)
    obj("ka_court", b, M)
    # Taharqa's kiosk: one column still stands, the other nine are stumps
    b = bmesh.new()
    for i, u in enumerate((-96, -89, -82, -75, -68)):
        for s in (-1, 1):
            if (i, s) == (3, -1):
                open_col(b, u, s * 7.2, 21.0, 1.35)
            else:
                hh = 1.25 + rnd.choice((0.2, 0.7, 2.1))
                lathe(b, [(2.15, -0.1), (2.15, 1.2), (1.45, 1.25), (1.42, hh), (0.05, hh + 0.05)], u, s * 7.2, 16, RUB, False)
    MEASURES["taharqa"] = 21.0
    obj("ka_taharqa", b, M)
    b = bmesh.new()
    # the shrine of Seti II, three dark doors, in the north-west corner
    block(b, -119.5, -99, 24, 36, -0.1, 6.4, SAND, 0.35)
    block(b, -119.9, -98.6, 23.6, 36.4, 6.4, 7.2, PALE, -0.35)
    for u in (-115.5, -109.3, -103):
        box(b, u - 1.1, 23.9, u + 1.1, 24.25, 0.0, 3.8, DARK)
    # two ram sphinx rows moved to the sides of the court
    for s in (-1, 1):
        u = -97.0 if s > 0 else -118.0
        while u < (-42 if s > 0 else -86):
            ram(M, u, s * 31.5, (0, -s), 0.9) if near_cam(u, s * 31.5) > 9.5 else None
            u += 3.4
    # the statue before the second pylon
    pharaoh(b, -42.5, 7.6, 11.0, (-1, 0), 1.6)
    box(b, -45, 5.2, -40, 10.0, -0.1, 1.65, RUB)
    # the small temple of Ramesses III, across the south wall
    tower(b, -82.5, -71.6, -40.5, -34, 12.5, 0, 0.6, 0.8, 0, 1)
    tower(b, -68.4, -57.5, -40.5, -34, 12.5, 0, 0.6, 0.8, 0, 1)
    box(b, -72.6, -39.5, -67.4, -35.5, 7.4, 9.4, PALE)
    for a, c in ((-82.0, -80.2), (-59.8, -58)):
        box(b, a, -92, c, -40.4, -0.1, 8.6, SAND)
    box(b, -82.0, -94, -58, -92, -0.1, 8.6, SAND)
    for k in range(8):
        y = -44.0 - 3.6 * k
        for u, d in ((-77.6, 1), (-62.4, -1)):
            box(b, u - 1.0, y - 0.8, u + 1.0, y + 0.8, -0.1, 7.2, SAND)
            if k < 7:
                pharaoh(b, u + d * 1.35, y, 5.6, (d, 0), 0.5)
    for s0, s1 in ((-80.3, -76.6), (-63.4, -59.7)):
        box(b, s0, -70, s1, -42.5, 7.2, 8.4, SAND)
    box(b, -80.3, -92.1, -59.7, -72, 7.2, 8.4, SAND)
    for u in (-77, -73, -67, -63):
        for y in (-76, -82, -88):
            bud_col(b, u, y, 6.4, 0.75)
    # the Bubastite gate beside it
    for u in (-53, -44):
        box(b, u, -43.5, u + 4, -40, -0.1, 12.5 if u < -50 else 10.0, SAND)
    obj("ka_courttemples", b, M)
    # the mudbrick ramp that the builders never cleared away, against the back of the first pylon
    b = bmesh.new()
    for y0, y1, h, reach in ((7.0, 22.0, 13.0, 17.0), (-30.0, -16.0, 6.0, 8.0)):
        n = int(h / 0.65)
        for i in range(n):
            f = i / n
            u1 = -120.6 + reach * (1 - f) + rnd.uniform(-0.6, 0.6)
            box(b, -121.0, y0 + f * 2.5 + rnd.uniform(-0.4, 0.4), u1, y1 - f * 2.5 + rnd.uniform(-0.4, 0.4), i * 0.65 - 0.05, (i + 1) * 0.65, MUD if i % 3 else MUD2)
        rubble(b, -121 + reach, (y0 + y1) / 2, 2.0, (y1 - y0) / 2, 22, 0.0, 0.8)
    obj("ka_ramp", b, M)


def obelisk(bm, x, y, h, w0, w1, m=GRAN, z0=0.0):
    tip = h * 0.10
    box(bm, x - w0 * 0.95, y - w0 * 0.95, x + w0 * 0.95, y + w0 * 0.95, z0 - 0.1, z0 + 0.9, RUB)
    loft(bm, [rect(x, y, w0, w0, z0 + 0.9), rect(x, y, w0 * 0.93, w0 * 0.93, z0 + h * 0.3)], GRAN2)
    loft(bm, [rect(x, y, w0 * 0.93, w0 * 0.93, z0 + h * 0.3), rect(x, y, w1, w1, z0 + h - tip)], m)
    loft(bm, [rect(x, y, w1, w1, z0 + h - tip), rect(x, y, 0.06, 0.06, z0 + h)], m)
    zz = z0 + 2.0
    while zz < z0 + h - tip - 1.0:                       # one line of cut signs down each face
        k = (zz - z0 - 0.9) / (h - tip - 0.9)
        half = (w0 + (w1 - w0) * k) / 2 + 0.025
        gap = rnd.uniform(0.16, 0.5)
        for ax, d in ((0, -1), (0, 1), (1, -1), (1, 1)):
            a, bb = -rnd.uniform(0.15, 0.4), rnd.uniform(0.15, 0.4)
            p = [(a, zz), (bb, zz), (bb, zz + gap * 0.6), (a, zz + gap * 0.6)]
            q = [V((x + t, y + d * half, z)) if ax else V((x + d * half, y + t, z)) for t, z in p]
            quad(bm, q if (d > 0) != bool(ax) else q[::-1], CARVE)
        for ax, d in ((0, -1), (0, 1), (1, -1), (1, 1)):
            for t in (-0.52, 0.46):
                q = [(t, zz - 0.05), (t + 0.06, zz - 0.05), (t + 0.06, zz + 0.6), (t, zz + 0.6)]
                q = [V((x + a, y + d * half, z)) if ax else V((x + d * half, y + a, z)) for a, z in q]
                quad(bm, q if (d > 0) != bool(ax) else q[::-1], CARVE)
        zz += 0.62


def obelisks(M):
    b = bmesh.new()
    obelisk(b, 45.8, -5.6, 21.2, 1.9, 1.25)
    obelisk(b, 68.0, 5.8, 29.5, 2.45, 1.75)
    MEASURES["obelisk_hatshepsut"] = 29.5
    MEASURES["obelisk_thutmose"] = 21.2
    obj("ka_obelisks", b, M)


def far_side(M):
    b = bmesh.new()
    # the sanctuary of pink and dark granite
    for y0, y1 in ((-5.5, -3.6), (3.6, 5.5)):
        for a, c, h in ((101.5, 105.0, 6.4), (106.4, 111.0, 4.6), (111.0, 117.5, 6.0)):      # a side door between
            crumble(b, a, c, y0, y1, h - 2.2, h, GRAN2, course=0.6, along="x")
        box(b, 105.0, y0, 106.4, y1, 3.2, 4.2, GRAN)
    box(b, 101.5, -5.6, 104.5, 5.6, 5.2, 6.0, GRAN)
    for y in (-2.2, 2.2):                                    # the two pillars of Thutmose III
        box(b, 120.5, y - 0.55, 121.6, y + 0.55, -0.1, 6.8, GRAN)
    # rooms round it: broken walls with door gaps
    for u in range(98, 126, 7):
        for s in (-1, 1):
            hh = rnd.uniform(2.0, 5.5)
            crumble(b, u, u + 2.2, s * 9 - 0.7, s * 9 + 0.7, hh * 0.4, hh, along="x")
            crumble(b, u + 3.6, u + 5.8, s * 9 - 0.7, s * 9 + 0.7, hh * 0.3, hh * 0.8, along="x")
            hh = rnd.uniform(1.4, 4.4)
            crumble(b, u, u + 1.2, min(s * 9.8, s * 15), max(s * 9.8, s * 15), hh * 0.4, hh)
            crumble(b, u, u + 1.2, min(s * 16.6, s * 22), max(s * 16.6, s * 22), hh * 0.3, hh * 0.9)
    rubble(b, 136, 0, 10, 24, 120)
    # the festival hall of Thutmose III: a roofed hall on a ring of square pillars and two rows of tent-pole columns
    x0, x1, ya, yb = 150.0, 176.0, -30.0, 30.0
    for u in (x0 - 1.0, x1):
        for a, c in ((ya, -4.0), (4.0, yb)):
            crumble(b, u, u + 1.4, a, c, 6.4, 8.4)
    for y in (ya - 1.4, yb):
        crumble(b, x0 - 1.0, x1 + 1.4, y, y + 1.4, 6.4, 8.4, along='x')
    for i in range(14):
        y = ya + 2.6 + i * 4.23
        for u in (x0 + 3.0, x1 - 2.6):
            box(b, u - 0.55, y - 0.55, u + 0.55, y + 0.55, -0.1, 6.2, PALE)
    for i in range(10):
        y = ya + 3.5 + i * 5.9
        for u in (x0 + 9.5, x1 - 9.1):
            lathe(b, [(0.7, -0.1), (0.62, 7.6), (1.0, 8.2)], u, y, 10, COL, False)
    for a, c in ((x0, x0 + 6.4), (x1 - 6.0, x1)):
        box(b, a, ya, c, yb, 6.2, 7.2, SAND)
    box(b, x0 + 7, ya, x1 - 6.8, yb, 8.2, 9.4, SAND)
    for u in (x0 + 7, x1 - 7.6):
        box(b, u, ya, u + 0.8, yb, 7.6, 8.2, PALE)
    for s in (-1, 1):                                        # store rooms behind
        for u in range(180, 222, 6):
            hh = rnd.uniform(1.6, 4.8)
            crumble(b, u, u + 1.1, min(s * 8, s * 17), max(s * 8, s * 17), hh * 0.4, hh)
            crumble(b, u, u + 1.1, min(s * 19, s * 28), max(s * 19, s * 28), hh * 0.3, hh * 0.85)
        crumble(b, 180, 220, s * 28 - 0.6, s * 28 + 0.6, 1.6, 3.8, along="x")
    obj("ka_inner", b, M)


def mapped(M, mp):
    """Walls, the southern pylons and the smaller temples on their mapped outlines."""
    d = json.load(open(os.path.join(HERE, "map", "osm.json")))
    b, py = bmesh.new(), bmesh.new()
    own = lambda u, y: -140 < u < 225 and -44 < y < 48        # modelled above
    pylon_h = {"السابع": 9.0, "الثامن": 18.0, "التاسع": 12.0, "العاشر": 15.0}
    for bl in d["buildings"]:
        name, kind, p = bl.get("name") or "", bl.get("k"), bl["p"]
        if len(p) > 2 and p[0] == p[-1]:
            p = p[:-1]
        cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        u, y = L(cx, cy)
        q = [L(*a) for a in p]
        h = next((v for k, v in pylon_h.items() if k in name), None)
        if h is not None:
            mx, my = sum(a for a, _ in q) / len(q), sum(c for _, c in q) / len(q)
            far = max(q, key=lambda a: math.hypot(a[0] - mx, a[1] - my))
            ang = math.atan2(far[1] - my, far[0] - mx)
            es = sorted((math.hypot(q[(i + 1) % len(q)][0] - q[i][0], q[(i + 1) % len(q)][1] - q[i][1]), i) for i in range(len(q)))
            i0 = es[-1][1]                                   # the longest side gives the tower's direction
            ang = math.atan2(q[(i0 + 1) % len(q)][1] - q[i0][1], q[(i0 + 1) % len(q)][0] - q[i0][0])
            ca, sa = math.cos(ang), math.sin(ang)
            loc = [((a - mx) * ca + (c - my) * sa, -(a - mx) * sa + (c - my) * ca) for a, c in q]
            lx0, lx1 = min(a for a, _ in loc), max(a for a, _ in loc)
            ly0, ly1 = min(c for _, c in loc), max(c for _, c in loc)
            ly0, ly1 = ly0 * 0.85, ly1 * 0.85
            t = bmesh.new()
            crumble(t, lx0, lx1, ly0, ly1, h * 0.55, h, SAND, 0.9, 0.75, "x")
            for d in (ly0 - 1.8, ly1 + 1.8):
                rubble_local = (lx1 - lx0) / 2
                for _ in range(16):
                    x, y_ = rnd.uniform(lx0, lx1), d + rnd.uniform(-1.2, 1.2)
                    box(t, x, y_, x + rnd.uniform(0.8, 1.8), y_ + rnd.uniform(0.6, 1.1), -0.05, rnd.uniform(0.4, 0.9), rnd.choice((RUB, SAND)))
            bmesh.ops.transform(t, matrix=Matrix.Translation((mx, my, 0)) @ Matrix.Rotation(ang, 4, "Z"), verts=t.verts)
            me = bpy.data.meshes.new("t")
            t.to_mesh(me)
            t.free()
            py.from_mesh(me)
            bpy.data.meshes.remove(me)
            continue
        if name == "Temple of Khonsu" or "خونسو" in name or own(u, y):
            continue
        if not any(L(cx, cy)) or not in_poly(PRECINCT, u, y):
            continue
        if "exterior wall" in name:
            for i in range(len(q)):
                a, c = V((q[i][0], q[i][1], 0)), V((q[(i + 1) % len(q)][0], q[(i + 1) % len(q)][1], 0))
                if (c - a).length > 3.0:
                    lowwall(b, a, c, 1.3, rnd.uniform(8.0, 9.8), WALL)
                    rubble(b, (a.x + c.x) / 2, (a.y + c.y) / 2, abs(c.x - a.x) / 2 + 2, abs(c.y - a.y) / 2 + 2, int((c - a).length / 6))
            continue
        if kind not in ("ruins", "temple", "religious"):
            continue
        tall = 7.0 if ("ptah" in name.lower() or "بتاح" in name or "الأوبت" in name) else rnd.uniform(2.2, 4.8)
        for i in range(len(q)):
            a, c = V((q[i][0], q[i][1], 0)), V((q[(i + 1) % len(q)][0], q[(i + 1) % len(q)][1], 0))
            if (c - a).length > 4.0:                          # a door gap in the long sides
                lowwall(b, a, a.lerp(c, 0.5 - 1.0 / (c - a).length), 1.0, tall)
                lowwall(b, a.lerp(c, 0.5 + 1.0 / (c - a).length), c, 1.0, tall)
            else:
                lowwall(b, a, c, 1.0, tall)
        rubble(b, u, y, 5, 5, 10)
    obj("ka_southpylons", py, M)
    obj("ka_ruins", b, M)


def in_poly(poly, x, y):
    inside = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            inside = not inside
    return inside


def seg_wall(bm, a, c, w, h, m, top=None, z0=-0.1):
    d = (c - a).normalized()
    t = V((-d.y, d.x, 0))
    tw = w if top is None else top
    loft(bm, [[a - t * w / 2 + V((0, 0, z0)), c - t * w / 2 + V((0, 0, z0)), c + t * w / 2 + V((0, 0, z0)), a + t * w / 2 + V((0, 0, z0))],
              [a - t * tw / 2 + V((0, 0, h)), c - t * tw / 2 + V((0, 0, h)), c + t * tw / 2 + V((0, 0, h)), a + t * tw / 2 + V((0, 0, h))]], m)


def lowwall(bm, a, c, w, h, m=SAND):
    """A ruined wall, block on block: uneven height along it, gaps, stones beside it."""
    d = c - a
    ln = d.length
    if ln < 0.6:
        return
    d.normalize()
    t = V((-d.y, d.x, 0))
    s0, hh = 0.0, h * rnd.uniform(0.5, 1.0)
    while s0 < ln - 0.3:
        s1 = min(ln, s0 + rnd.uniform(1.1, 2.4))
        hh = min(h, max(0.45, hh + rnd.uniform(-0.9, 0.9)))
        if rnd.random() < 0.07:
            s0 = s1
            continue
        z = -0.05
        while z < hh - 0.2:
            z1 = min(hh, z + 0.6)
            off = t * rnd.uniform(-0.05, 0.05)
            seg_wall(bm, a + d * (s0 + rnd.uniform(0, 0.08)) + off, a + d * (s1 - rnd.uniform(0, 0.08)) + off, w * rnd.uniform(0.9, 1.0), z1, RUB if rnd.random() < 0.15 else m, None, z - 0.02)
            z = z1
        s0 = s1


def khonsu(M):
    """The temple of Khonsu, its gate pylon facing south down the avenue. Local frame turned to its own axis."""
    b = bmesh.new()
    # built along +x (inwards) and then turned: x = 0 at the pylon face
    for s in (-1, 1):
        a, c = sorted((s * 2.8, s * 16.5))
        tower(b, 0, 8.5, a, c, 17.5, s, 1.3, 1.0, 0, 13)
    gate(b, 0.5, 8.0, 2.6, 13.0)
    for s in (-1, 1):
        box(b, 8.5, s * 14.0 - 0.8, 66, s * 14.0 + 0.8, -0.1, 10.0, SAND)
        u = 12.0
        while u < 33:
            for yy in (s * 11.0, s * 7.6):
                bud_col(b, u, yy, 6.6, 0.8)
            u += 3.8
        box(b, 10.5, min(s * 6.6, s * 14), 34, max(s * 6.6, s * 14), 7.1, 8.3, SAND)
    box(b, 34, -14.8, 66, 14.8, 10.0, 11.0, SAND)
    for s in (-1, 1):
        box(b, 34, min(s * 3, s * 14.8), 35.4, max(s * 3, s * 14.8), -0.1, 10.0, SAND)
    box(b, 34, -3.02, 35.4, 3.02, 7.5, 10.0, PALE)
    box(b, 66, -14.8, 68, 14.8, -0.1, 10.0, SAND)
    P = [(-231.0, -209.4), (-205.9, -224.0)]                # the mapped south face
    mid = ((P[0][0] + P[1][0]) / 2, (P[0][1] + P[1][1]) / 2)
    bearing = 30.0
    o = done("ka_khonsu", b, M, bearing - 90.0, mid)


def enclosure(M, mp):
    """The mudbrick wall round the precinct, worn into humps, and the palms that grow along it."""
    b = bmesh.new()
    gates = [(-128, 0, 62), (-100, -375, 12), (335, 0, 12), (150, 198, 18)]
    P = [V((u, y, 0)) for u, y in PRECINCT]
    for a, c in zip(P, P[1:] + P[:1]):
        ln = (c - a).length
        n = max(1, int(ln / 7.0))
        prev = rnd.uniform(6.5, 9.5)
        for k in range(n):
            p, q = a.lerp(c, k / n), a.lerp(c, (k + 1) / n)
            m = (p + q) / 2
            if any(math.hypot(m.x - g[0], m.y - g[1]) < g[2] for g in gates):
                continue
            prev = min(11.0, max(4.0, prev + rnd.uniform(-1.6, 1.6)))
            seg_wall(b, p, q, 9.0, prev, MUD if rnd.random() < 0.7 else MUD2, 5.0)
    done("kg_enclosure", b, M, BEAR, AT)


EYES = [(-23.6, 2.4), (-11.5, -16.0), (-186.0, -1.0), (-105.0, 0.0)]      # the eye-level cameras: hero, close, street, court


def near_cam(u, y):
    return min(math.hypot(u - a, y - c) for a, c in EYES)


def free(u, y, gap=10.0):
    return near_cam(u, y) > gap and dry(u, y, 3.0)


def scrub(bm, x, y, r):
    for _ in range(3):
        cx, cy, rr = x + rnd.uniform(-r, r), y + rnd.uniform(-r, r), r * rnd.uniform(0.5, 0.9)
        lathe(bm, [(rr * 0.55, -0.05), (rr, rr * 0.35), (0.05, rr * 0.85)], cx, cy, 6, SCRUB, False)


def details(M):
    b = bmesh.new()

    def strip(pts, w, m, z):
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            d = V((bx - ax, by - ay, 0))
            t = V((-d.y, d.x, 0)).normalized() * w / 2
            quad(b, [V((ax, ay, z)) - t, V((bx, by, z)) - t, V((bx, by, z)) + t, V((ax, ay, z)) + t], m)

    def rope(pts, gap=3.0):
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            a, c = V((ax, ay, 0)), V((bx, by, 0))
            n = max(1, int((c - a).length / gap))
            for i in range(n):
                p, q = a.lerp(c, i / n), a.lerp(c, (i + 1) / n)
                if free(p.x, p.y, 9.0) and free(q.x, q.y, 9.0):
                    prism(b, p, p + V((0, 0, 0.95)), 0.05, 0.04, 6, DARK, False, True)
                    mid = (p + q) / 2 + V((0, 0, 0.72))
                    prism(b, p + V((0, 0, 0.9)), mid, 0.022, n=4, mat=ROPE)
                    prism(b, mid, q + V((0, 0, 0.9)), 0.022, n=4, mat=ROPE)

    def sign(u, y, turn=0.0):
        if not free(u, y):
            return
        for d in (-0.45, 0.45):
            prism(b, (u + d * math.sin(turn), y + d * math.cos(turn), 0), (u + d * math.sin(turn), y + d * math.cos(turn), 1.1), 0.035, n=5, mat=DARK)
        t = V((math.sin(turn), math.cos(turn), 0))
        seg_wall(b, V((u, y, 0)) - t * 0.6, V((u, y, 0)) + t * 0.6, 0.06, 1.55, NAVY, None, 0.85)
        seg_wall(b, V((u, y, 0)) - t * 0.48, V((u, y, 0)) + t * 0.48, 0.075, 1.40, WHITE, None, 1.22)
    # paved ways and courts
    strip([(26, 0), (150, 0)], 11.0, PAVE, 0.08)
    strip([(45, -40), (45, 34)], 9.0, PAVE, 0.07)
    strip([(-246, 0), (-134, 0)], 8.0, PAVE, 0.08)
    strip([(68, -4), (68, 26)], 14.0, PAVE, 0.085)
    # gravel paths: south from the court and the hall to the lake and Khonsu
    ways = [[(0, -54), (0, -76), (55, -96), (108, -104)], [(0, -76), (-44, -92), (-52, -170), (-62, -250), (-92, -300)],
            [(45, -40), (52, -96)], [(140, -8), (140, -66), (206, -76), (236, -130)], [(-110, -56), (-96, -130), (-52, -170)], [(108, -104), (112, -200), (60, -205)]]
    for w in ways:
        strip(w, 4.6, GRAVEL, 0.055 + rnd.random() * 0.01)
        for side in (-2.7, 2.7):
            rope([(a, c + side) for a, c in w], 3.4)
    for s in (-1, 1):
        rope([(-232, s * 5.0), (-140, s * 5.0)], 3.2)
    for u, y in ((45.8, -5.6), (68, 5.8)):
        rope([(u - 3.2, y - 3.2), (u + 3.2, y - 3.2), (u + 3.2, y + 3.2), (u - 3.2, y + 3.2), (u - 3.2, y - 3.2)], 2.2)
    for u, y, t in ((-134, -9, 0), (-118, 8, 0), (-34, -10, 0), (40, 9, 1.57), (3, -58, 1.57), (62, -100, 1.57), (150, -70, 0), (-56, -180, 0), (212, -60, 1.57), (-240, 7, 0)):
        sign(u, y, t)
    # blocks the repair teams have laid out in rows, each on two low sleepers
    for cu, cy, nx, ny in ((62, -62, 12, 4), (126, -62, 10, 4), (60, 66, 16, 6), (150, 66, 14, 6), (-96, 66, 14, 8), (-100, -108, 10, 7), (236, -10, 8, 12), (10, -150, 12, 6), (-30, 100, 20, 6), (110, 110, 22, 7), (-90, -200, 7, 9), (252, -95, 9, 6)):
        for j in range(ny):
            y = cy + j * 3.1
            for i in range(nx):
                u = cu + i * 2.5
                if rnd.random() < 0.82 and free(u, y, 12):
                    w, d, h = rnd.uniform(1.0, 2.0), rnd.uniform(0.7, 1.2), rnd.uniform(0.45, 0.95)
                    for e in (-w * 0.3, w * 0.3):
                        box(b, u + e - 0.12, y - d / 2, u + e + 0.12, y + d / 2, -0.05, 0.2, MUD2)
                    box(b, u - w / 2, y - d / 2, u + w / 2, y + d / 2, 0.18, 0.18 + h, rnd.choice((SAND, SAND, PALE, RUB)))
    # pebbles and dry scrub over the bare ground, greener round the lake
    for _ in range(2400):
        u, y = rnd.uniform(-120, 320), rnd.uniform(-220, 170)
        if free(u, y) and not (-122 < u < 224 and -46 < y < 60):
            x, z = rnd.uniform(0.15, 0.55), rnd.uniform(0.1, 0.3)
            box(b, u, y, u + x, y + x * rnd.uniform(0.6, 1.4), -0.03, z, RUB if rnd.random() < 0.6 else SAND)
    if not LAKE:
        dry(0, 0)
    cu, cy = sum(p[0] for p in LAKE) / len(LAKE), sum(p[1] for p in LAKE) / len(LAKE)
    for _ in range(420):
        a = rnd.uniform(0, 6.283)
        u, y = cu + math.cos(a) * rnd.uniform(70, 118), cy + math.sin(a) * rnd.uniform(50, 96)
        if dry(u, y, 8.0) and y < -52:
            scrub(b, u, y, rnd.uniform(0.5, 1.4))
    for _ in range(700):
        u, y = rnd.uniform(-125, 325), rnd.uniform(-330, 190)
        if free(u, y) and in_poly(PRECINCT, u, y) and not (-135 < u < 228 and -52 < y < 62):
            scrub(b, u, y, rnd.uniform(0.25, 0.9))
    # footings of lost rooms and storehouses, and patches of darker trodden earth
    made = 0
    while made < 110:
        u, y = rnd.uniform(-122, 322), rnd.uniform(-330, 188)
        x0, y0 = W(u, y)
        if not (in_poly(PRECINCT, u, y) and free(u, y, 14) and dry(u, y, 14.0)) or (-135 < u < 228 and -52 < y < 62):
            continue
        made += 1
        lx, ly = rnd.uniform(5, 14), rnd.uniform(4, 10)
        if made % 3:
            corners = [V((u, y, 0)), V((u + lx, y, 0)), V((u + lx, y + ly, 0)), V((u, y + ly, 0))]
            for i in range(rnd.choice((2, 3, 4))):
                lowwall(b, corners[i], corners[(i + 1) % 4], rnd.uniform(0.8, 1.3), rnd.uniform(0.5, 1.4), rnd.choice((SAND, MUD2, MUD, RUB)))
        else:
            n = 9
            pts = [V((u + math.cos(i / n * 6.283) * lx * rnd.uniform(0.6, 1.2), y + math.sin(i / n * 6.283) * ly * rnd.uniform(0.6, 1.2), 0.02 + made * 0.0002)) for i in range(n)]
            f = b.faces.new([b.verts.new(q) for q in pts])
            f.material_index = GRAVEL
    done("kg_details", b, M, BEAR, AT)


def fields(M, mp):
    """The farmland of the west bank, beyond the Nile. Placed by eye: the map data carries none there."""
    d = json.load(open(os.path.join(HERE, "map", "osm.json")))
    river = max(d["water"], key=lambda w: len(w["p"]))["p"]
    far = d.get("far") or {}
    built = [(a[0], a[1]) for a in far.get("buildings", [])]
    r = random.Random(8)
    b = bmesh.new()

    def west(y):
        xs = [ax + (bx - ax) * (y - ay) / (by - ay) for (ax, ay), (bx, by) in zip(river, river[1:] + river[:1]) if (ay > y) != (by > y)]
        return min(xs) if xs else None
    palms = []
    y = -1500.0
    while y < 1300:
        e = west(y + 40)
        x = (e or -1300) - 45
        while x > -2900:
            w = r.uniform(45, 120)
            if not any(x - w - 20 < a < x + 20 and y - 20 < c < y + 100 for a, c in built):
                m = r.choice((FIELD1, FIELD1, FIELD2, FIELD2, FIELD3))
                quad(b, [V((x - w + 2, y + 2, 0.12)), V((x - 2, y + 2, 0.12)), V((x - 2, y + 78, 0.12)), V((x - w + 2, y + 78, 0.12))], m)
                if r.random() < 0.3:
                    for k in range(7):
                        palms.append((x - w + k * w / 7, y + 80 + r.uniform(-2, 2), 0.0, r.uniform(0.8, 1.2), 3, r.uniform(0, 6.28)))
            x -= w
        y += 80
    done("kg_fields", b, M)["pf_fx"] = 1      # far farmland: not part of the landmark
    mp.far_palms = palms


def ground(M, mp):
    b = bmesh.new()
    def flat(x0, x1, y0, y1, z=0.05, m=PAVE):
        quad(b, [V((x0, y0, z)), V((x1, y0, z)), V((x1, y1, z)), V((x0, y1, z))], m)
    flat(-232, -135, -6, 6)                      # the way up from the river
    flat(-120, -39, -36, 36, 0.04)
    flat(-26.2, 27.2, -51.6, 51.6, 0.06)
    flat(27.2, 126, -5, 5, 0.07)
    for x in range(-120, -40, 4):                # slab joints
        for y in range(-36, 36, 4):
            if rnd.random() < 0.07:
                flat(x + 0.1, x + 3.9, y + 0.1, y + 3.9, 0.052, RUB)
    for x in range(-26, 27, 3):
        for y in range(-51, 51, 3):
            if rnd.random() < 0.18:
                flat(x + 0.08, x + 2.92, y + 0.08, y + 2.92, 0.07, PALE if rnd.random() < 0.5 else RUB)
    block(b, -246, -232, -14, 14, -0.1, 1.4, SAND, 0.5)     # the old landing stage
    # stones lying in rows on the open ground, as the repair teams sorted them
    for cu, cy, nx, ny in ((30, -75, 10, 4), (60, 80, 12, 5), (130, 75, 14, 4), (-70, 95, 8, 6), (100, -75, 9, 5), (250, 60, 10, 6), (270, -80, 8, 8)):
        for i in range(nx):
            for j in range(ny):
                if rnd.random() < 0.8:
                    rubble(b, cu + i * 2.6, cy + j * 2.4, 0.3, 0.3, 1, 0.0, 0.9)
    for cu, cy, rx, ry, n in ((14, -68, 16, 10, 40), (66, -30, 6, 10, 40), (66, 28, 6, 12, 40), (86, -34, 5, 12, 30), (40, 30, 6, 10, 30), (200, 60, 30, 20, 90), (60, -130, 30, 14, 40), (-10, 90, 30, 16, 50)):
        rubble(b, cu, cy, rx, ry, n)
    for cu, cy, ru, ry, n in ((150, 110, 110, 55, 34), (240, -30, 50, 40, 22), (60, -120, 40, 25, 12), (-60, 120, 50, 40, 20), (-40, -130, 30, 40, 10), (150, -150, 40, 30, 10)):
        for _ in range(n):
            a = V((cu + rnd.uniform(-ru, ru), cy + rnd.uniform(-ry, ry), 0))
            c = a + (V((1, 0, 0)) if rnd.random() < 0.5 else V((0, 1, 0))) * rnd.uniform(5, 18)
            if dry(a.x, a.y) and dry(c.x, c.y) and dry((a.x + c.x) / 2, (a.y + c.y) / 2):
                lowwall(b, a, c, rnd.uniform(0.9, 1.6), rnd.uniform(0.7, 2.2), rnd.choice((SAND, SAND, RUB, MUD2)))
    done("kg_ground", b, M, BEAR, AT)
    details(M)
    fields(M, mp)


def sphinxes(M):
    u = -226.0
    while u < -139:
        for s in (-1, 1):
            if near_cam(u, s * 10.2) > 9.5:
                ram(M, u, s * 10.2, (0, -s))
        u += 4.3
    # the avenue to Luxor, south from the temple of Khonsu
    a, c = V((-222, -226, 0)), V((-527, -594, 0))
    d = (c - a).normalized()
    t = V((-d.y, d.x, 0))
    s = 8.0
    while s < (c - a).length:
        p = a + d * s
        if math.hypot(p.x, p.y) < 760:
            for k in (-1, 1):
                q = p + t * k * 7.5
                ram(M, q.x, q.y, (-t.x * k, -t.y * k), 0.72, False)
        s += 7.0


def lake(M, mp):
    d = json.load(open(os.path.join(HERE, "map", "osm.json")))
    p = next(w["p"] for w in d["water"] if abs(sum(q[0] for q in w["p"]) / len(w["p"]) - 89) < 60 and abs(sum(q[1] for q in w["p"]) / len(w["p"]) + 182) < 60)
    if p[0] == p[-1]:
        p = p[:-1]
    b = bmesh.new()
    cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
    for i in range(len(p)):
        a, c = V((p[i][0], p[i][1], 0)), V((p[(i + 1) % len(p)][0], p[(i + 1) % len(p)][1], 0))
        if (c - a).length < 0.3:
            continue
        out = V((a.y - c.y, c.x - a.x, 0)).normalized()
        if out.dot((a + c) / 2 - V((cx, cy, 0))) < 0:
            out = -out
        for k, (off, h) in enumerate(((0.5, 0.45), (1.4, 0.8), (2.4, 1.15), (4.0, 1.25))):
            seg_wall(b, a + out * off, c + out * off, 1.1 if k < 3 else 2.2, h, PALE if k < 3 else SAND)
    done("ka_lakesteps", b, M)
    # the great scarab of Amenhotep III on its round pillar, off the north-west corner
    corner = min(p, key=lambda q: q[0] - q[1] * 0.8)
    x, y = corner[0] - 11.0, corner[1] + 7.0
    b = bmesh.new()
    lathe(b, [(1.45, -0.1), (1.25, 2.1), (1.4, 2.25), (0.05, 2.3)], x, y, 24, GRAN2, False)
    for z, r, h in ((2.3, 1.15, 0.35), (2.65, 1.0, 0.35), (3.0, 0.72, 0.25)):
        loft(b, [[V((x + r * math.cos(a / 8 * math.pi), y + r * 0.72 * math.sin(a / 8 * math.pi), zz)) for a in range(16)] for zz, r in ((z, r), (z + h, r * 0.8))], GRAN)
    box(b, x + 0.8, y - 0.35, x + 1.35, y + 0.35, 2.3, 2.75, GRAN)
    done("ka_scarab", b, M)
    # the broken top of Hatshepsut's other obelisk, lying close by
    b = bmesh.new()
    o = V((corner[0] - 18.0, corner[1] - 4.0, 0))
    r0 = [o + V((0, s * 1.1, z)) for s, z in ((-1, 0.0), (1, 0.0), (1, 2.2), (-1, 2.2))]
    r1 = [o + V((7.5, s * 0.9, z + 0.1)) for s, z in ((-1, 0.0), (1, 0.0), (1, 1.8), (-1, 1.8))]
    r2 = [o + V((10.4, s * 0.03, 0.95 + z)) for s, z in ((-1, 0.0), (1, 0.0), (1, 0.06), (-1, 0.06))]
    loft(b, [r0, r1, r2], GRAN)
    done("ka_fallenobelisk", b, M)
    return corner


def figure(bm, u, y, turn, coat, legs, hat, robe):
    """One visitor, 1.55 to 1.8 m: trousers or a long galabiya, a head with a hat, cap, wrap or bare hair."""
    k = rnd.uniform(0.92, 1.05)
    c, si = math.cos(turn), math.sin(turn)

    def ring(a, w, d, z, off=0.0, n=8):
        return [V((u + c * (off + d * math.cos(2 * math.pi * i / n)) - si * (a + w * math.sin(2 * math.pi * i / n)), y + si * (off + d * math.cos(2 * math.pi * i / n)) + c * (a + w * math.sin(2 * math.pi * i / n)), z * k)) for i in range(n)]

    def body(spec, m, a=0.0, off=0.0):
        loft(bm, [ring(a, w, d, z, off) for z, w, d in spec], m, True)
    if robe:
        body([(0.03, 0.26, 0.19), (0.55, 0.21, 0.15), (1.0, 0.19, 0.13), (1.35, 0.23, 0.13), (1.46, 0.18, 0.11), (1.52, 0.06, 0.06)], coat)
    else:
        for side in (-0.1, 0.1):
            body([(0.02, 0.065, 0.075), (0.5, 0.075, 0.08), (0.92, 0.095, 0.1)], legs, side, rnd.uniform(-0.1, 0.1))
        body([(0.86, 0.18, 0.12), (1.05, 0.16, 0.11), (1.36, 0.22, 0.13), (1.47, 0.17, 0.10), (1.52, 0.06, 0.06)], coat)
    for side in (-0.27, 0.27):
        body([(0.80, 0.035, 0.04), (1.15, 0.05, 0.055), (1.42, 0.06, 0.065)], coat, side)
    body([(1.50, 0.05, 0.05), (1.56, 0.095, 0.10), (1.66, 0.105, 0.11), (1.75, 0.06, 0.07)], SKIN)
    if hat == 0:                                                   # a brimmed sun hat
        body([(1.69, 0.21, 0.21), (1.71, 0.11, 0.11), (1.79, 0.09, 0.09), (1.80, 0.02, 0.02)], STRAW)
    elif hat == 1:                                                 # a white wrap
        body([(1.66, 0.125, 0.13), (1.74, 0.15, 0.15), (1.81, 0.09, 0.09)], WHITE, 0.0, -0.02)
    else:
        body([(1.64, 0.115, 0.12), (1.73, 0.11, 0.115), (1.78, 0.05, 0.05)], rnd.choice((BLACK, BLACK, CLAY, NAVY)), 0.0, -0.035)


def people(M, mp):
    def walk(a, c, n, w=1.6):
        """Only the stretches that stay out of the first 9 m of every eye-level camera."""
        a, c = V((a[0], a[1], 0)), V((c[0], c[1], 0))
        ln = (c - a).length
        d = (c - a) / ln
        runs, start = [], None
        for i in range(int(ln) + 2):
            s = min(ln, float(i))
            p = a + d * s
            ok = near_cam(p.x, p.y) > 9.0 + w / 2 and dry(p.x, p.y, 4.0)
            if ok and start is None:
                start = s
            if start is not None and (not ok or s >= ln):
                end = s if ok else s - 1.0
                if end - start > 6:
                    runs.append((start, end))
                start = None
        tot = sum(e - s for s, e in runs) or 1.0
        for s, e in runs:
            p, q = a + d * s, a + d * e
            pf.walk([(*W(p.x, p.y), 0.09), (*W(q.x, q.y), 0.09)], max(1, int(round(n * (e - s) / tot))), w)
    walk((-14, 0.3), (24, 0.3), 14, 4.0)
    walk((-22, 16.0), (22, 16.0), 6, 1.6)
    walk((-22, -28.2), (22, -28.2), 4, 1.2)
    walk((-148, 0), (-176, 0), 10, 6)
    walk((-118, 12), (-42, 10), 16, 4)
    walk((-108, -18), (-50, -20), 12, 6)
    walk((40, 2), (98, 1), 12, 3)
    walk((0, -60), (0, -76), 4, 3)
    walk((55, -96), (108, -104), 6, 3)
    b = bmesh.new()
    coats = (WHITE, WHITE, NAVY, CLAY, TEAL, ROSE, STRAW, BLACK)
    n = 0
    for cu, cy, k in ((-2, 2.0, 9), (9, -2.5, 7), (18, 1.5, 6), (6, -16, 5), (-14, 16, 4), (-8, -28, 4), (-60, -12, 9), (-84, 16, 8), (-70, 4, 6), (-52, 20, 5), (-157, 1.5, 7), (-170, -3, 5),
                      (-212, 2, 6), (-128, 0, 5), (46, 9, 10), (66, -2, 7), (74, 4, 5), (88, -1, 4), (112, 0, 5), (3, -62, 5), (100, -102, 8), (142, -62, 4), (-46, -96, 4), (212, -76, 6), (33, -6, 4)):
        hat_group = rnd.random()
        for i in range(k):
            u, y = cu + rnd.gauss(0, 1.5), cy + rnd.gauss(0, 1.2)
            if near_cam(u, y) < 9.5 or not dry(u, y, 4.0) or any(math.hypot(u - a, y - c) < r for a, c, r in SOLID):
                continue
            guide = i == 0 and hat_group < 0.6
            figure(b, u, y, rnd.uniform(0, 6.283), WHITE if guide else rnd.choice(coats), rnd.choice((NAVY, BLACK, STRAW, TEAL)), 1 if guide else rnd.choice((0, 0, 2, 2, 2)), guide or rnd.random() < 0.1)
            n += 1
    done("kg_visitors", b, M, BEAR, AT)
    MEASURES["visitor_figures"] = n


def palms(mp):
    d = json.load(open(os.path.join(HERE, "map", "osm.json")))
    out = []
    r = random.Random(3)

    def clear(u, y):
        return not (-250 < u < 228 and -60 < y < 62) and not (-130 < u < -10 and -380 < y < -50)
    for t in d["trees"]:
        u, y = L(t[0], t[1])
        if in_poly(PRECINCT, u, y) and clear(u, y):
            out.append((t[0], t[1], 0.0, r.uniform(0.8, 1.15), 3, r.uniform(0, 6.28)))
    # palm groves on open ground east and south of the wall (placed by eye, not mapped)
    houses = [(sum(q[0] for q in b["p"]) / len(b["p"]), sum(q[1] for q in b["p"]) / len(b["p"])) for b in d["buildings"]]
    roads = [(a, c) for rd in d["roads"] for a, c in zip(rd["p"], rd["p"][1:])]

    def near_road(x, y):
        for (ax, ay), (bx, by) in roads:
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1.0)))
            if math.hypot(x - ax - t * dx, y - ay - t * dy) < 7.0:
                return True
        return False
    for cu, cy, ru, ry, n in ((400, 40, 45, 120, 260), (300, -290, 90, 55, 220), (150, -330, 80, 60, 180), (100, 265, 120, 35, 140), (-170, 130, 22, 45, 40), (-215, -120, 40, 50, 60), (-200, 45, 35, 22, 22), (-200, -40, 35, 20, 22)):
        for _ in range(n):
            u, y = cu + r.uniform(-ru, ru), cy + r.uniform(-ry, ry)
            x, yy = W(u, y)
            if in_poly(PRECINCT, u, y) or near_road(x, yy) or any(math.hypot(x - a, yy - c) < 14 for a, c in houses):
                continue
            out.append((x, yy, 0.0, r.uniform(0.75, 1.2), 3, r.uniform(0, 6.28)))
    if not LAKE:
        dry(0, 0)
    lu, ly = sum(p[0] for p in LAKE) / len(LAKE), sum(p[1] for p in LAKE) / len(LAKE)
    for _ in range(90):
        a = r.uniform(0, 6.283)
        u, y = lu + math.cos(a) * r.uniform(74, 104), ly + math.sin(a) * r.uniform(52, 84)
        if dry(u, y, 8.0) and y < -50:
            x, yy = W(u, y)
            out.append((x, yy, 0.0, r.uniform(0.7, 1.1), 3, r.uniform(0, 6.28)))
    mp.extra_trees = out + getattr(mp, "far_palms", [])


def build(mp):
    M = mats()
    hall(M)
    pylons(M)
    courtyard(M)
    obelisks(M)
    far_side(M)
    mapped(M, mp)
    khonsu(M)
    enclosure(M, mp)
    ground(M, mp)
    sphinxes(M)
    lake(M, mp)
    people(M, mp)
    palms(mp)
    pf.MEASURES.update(MEASURES)
    return {"height": 31.65, "measures": MEASURES}
