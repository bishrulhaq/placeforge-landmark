"""Round the prangs: the walled court, the halls with their tiered roofs, the river lawn and its pavilions,
the halls of Wat Pho and the Grand Palace across the river, and the boats."""
import bmesh, bpy, json, math, os, random, sys
from mathutils import Vector as V, Matrix
import pf_core as pf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit22 import *
from roofs import pick, great_chedis, inside

rnd = random.Random(5)
(WALL, ORANGE, GREENR, RED, GOLD, WIN, STONE, RAILR, TRUNK, LEAF, LEAF2, PAVE, LAWN, GRANITE, BROWN, HULL, HULL2, HULL3, CANOPY, CANOPY2, CANOPY3, DECK, FLAG) = range(23)


def materials():
    warm = (1.0, 0.7, 0.35)
    def m(n, c, r=0.6, metal=0.0, k=0.0):
        return mat(n, c, r, metal, warm if k else None, k)
    return [m("nb_wall", (0.74, 0.72, 0.66), 0.6, k=0.12), m("nb_orange", (0.46, 0.105, 0.018), 0.4, k=0.03), m("nb_greentile", (0.025, 0.14, 0.065), 0.35),
            m("nb_redtrim", (0.21, 0.022, 0.014), 0.5), m("nb_gold", (0.78, 0.50, 0.11), 0.3, 0.8, 0.35), m("nb_window", (0.05, 0.035, 0.025), 0.3),
            m("gd_stonewhite", (0.70, 0.68, 0.62), 0.7, k=0.06), m("gd_iron", (0.27, 0.045, 0.035), 0.4), m("gd_trunk", (0.12, 0.085, 0.05), 0.9),
            m("gd_clipped", (0.035, 0.11, 0.018), 0.9), m("gd_palmleaf", (0.05, 0.14, 0.025), 0.8), m("gd_paving", (0.38, 0.34, 0.28), 0.85),
            m("gd_grass", (0.075, 0.17, 0.028), 0.95), m("gd_granite", (0.22, 0.27, 0.23), 0.7), m("gd_brownroof", (0.20, 0.07, 0.035), 0.6),
            m("bt_wood", (0.20, 0.07, 0.025), 0.5), m("bt_white", (0.72, 0.72, 0.68), 0.4), m("bt_black", (0.025, 0.022, 0.02), 0.6), m("bt_blue", (0.03, 0.14, 0.38), 0.4),
            m("bt_red", (0.45, 0.04, 0.025), 0.4), m("bt_yellow", (0.75, 0.43, 0.03), 0.4, k=0.1), m("bt_green", (0.02, 0.22, 0.14), 0.4), m("bt_orange", (0.8, 0.22, 0.01), 0.4)]


def thai_roof(bm, L, W, z, rise, over, gable_mat=GOLD, border=0.7, trim=True):
    """One gabled roof along local x: a steep upper slope and a flatter lower one, green border round an orange field,
    white pediments with gold, and a gold horn at each ridge end."""
    prof = [(-(W / 2 + over), z - rise * 0.06), (-W * 0.30, z + rise * 0.36), (0.0, z + rise), (W * 0.30, z + rise * 0.36), (W / 2 + over, z - rise * 0.06)]
    b = min(border, L * 0.18)
    xs = [-L / 2, -L / 2 + b, L / 2 - b, L / 2]
    for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
        low = (y0, z0) if z0 < z1 else (y1, z1)
        high = (y1, z1) if z0 < z1 else (y0, z0)
        f = min(0.35, border * 1.3 / max(math.dist(low, high), 0.1))
        mid = (low[0] + (high[0] - low[0]) * f, low[1] + (high[1] - low[1]) * f)
        outer = low[1] < z + rise * 0.2
        bands = ((low, mid, GREENR if outer else ORANGE), (mid, high, ORANGE))
        for lo, hi, mm in bands:
            for i in range(3):
                q = [V((xs[i], lo[0], lo[1])), V((xs[i + 1], lo[0], lo[1])), V((xs[i + 1], hi[0], hi[1])), V((xs[i], hi[0], hi[1]))]
                if lo[0] > hi[0]:
                    q = q[::-1]
                f_ = bm.faces.new([bm.verts.new(p) for p in q])
                f_.material_index = GREENR if i != 1 else mm
    for s in (-1, 1):
        x = s * (L / 2 - 0.25)
        tri = [bm.verts.new((x, y, zz)) for y, zz in (prof if s > 0 else prof[::-1])]
        bm.faces.new(tri).material_index = WALL
        if trim:
            xo = x + s * 0.06
            for k_, mm, d_ in ((1.0, gable_mat, 0.0), (0.66, GREENR, 0.02), (0.36, gable_mat, 0.04), (0.16, RED, 0.06)):
                q = [(-W * 0.33 * k_, z + rise * (0.08 + 0.3 * (1 - k_))), (W * 0.33 * k_, z + rise * (0.08 + 0.3 * (1 - k_))), (0, z + rise * (0.08 + 0.3 * (1 - k_) + 0.72 * k_))]
                bm.faces.new([bm.verts.new((xo + s * d_, y, zz)) for y, zz in (q if s > 0 else q[::-1])]).material_index = mm
            e = s * L / 2
            for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
                pf.beam(bm, V((e, y0, z0)), V((e, y1, z1)), 0.26, mat=GOLD)
            top = V((e, 0, z + rise))
            pf.beam(bm, top, top + V((s * 0.5, 0, rise * 0.14 + 0.4)), 0.24, mat=GOLD)
            pf.beam(bm, top + V((s * 0.5, 0, rise * 0.14 + 0.4)), top + V((s * 0.25, 0, rise * 0.22 + 1.0)), 0.13, mat=GOLD)
            for y0, z0 in (prof[0], prof[-1]):
                c = V((e, y0, z0))
                pf.beam(bm, c, c + V((0, 0.5 if y0 > 0 else -0.5, 0.7)), 0.18, mat=GOLD)
    pf.beam(bm, V((-L / 2, 0, z + rise)), V((L / 2, 0, z + rise)), 0.3, mat=ORANGE)


def hall(bm, cx, cy, L, W, ang, kind="temple", detail=True):
    """A Thai hall on its mapped footprint: white walls, dark windows in gold frames, columns, and stacked roofs."""
    n0 = len(bm.verts)
    big = kind == "temple" and L * W > 200
    wall = min(max(W * 0.36, 2.8), 8.5)
    rise = min(W * 0.52, 9.5)
    porch = big and detail
    Lw, Ww = (L - 5.0, W - 4.0) if porch else (L - 1.2, W - 1.2)
    if porch:
        box(bm, -L / 2, -W / 2, L / 2, W / 2, 0.0, 0.9, STONE)
        nx, ny = int(L / 3.4), 2
        for i in range(nx + 1):
            for s in (-1, 1):
                x, y = -L / 2 + 0.6 + (L - 1.2) * i / nx, s * (W / 2 - 0.6)
                box(bm, x - 0.32, y - 0.32, x + 0.32, y + 0.32, 0.9, wall + 0.7, WALL)
                box(bm, x - 0.45, y - 0.45, x + 0.45, y + 0.45, wall + 0.2, wall + 0.72, GOLD)
    box(bm, -Lw / 2, -Ww / 2, Lw / 2, Ww / 2, 0.0, wall + 0.75, WALL)
    if detail:
        for side, length, off in ((0, Lw, Ww / 2), (1, Ww, Lw / 2)):
            m = max(1, int(length / 3.2))
            for i in range(m):
                u = -length / 2 + length * (i + 0.5) / m
                for s in (-1, 1):
                    def P(a, z, d):
                        return V((u + a, s * (off + d), z)) if side == 0 else V((s * (off + d), u + a, z))
                    z0, z1 = 1.5 if big else 0.9, wall * 0.74
                    for d, ww, za, zb, mm in ((0.04, 0.72, z0 - 0.2, z1 + 0.2, GOLD), (0.08, 0.48, z0, z1, WIN)):
                        q = [P(-ww, za, d), P(ww, za, d), P(ww, zb, d), P(-ww, zb, d)]
                        if (s > 0) == (side == 0):
                            q = q[::-1]
                        bm.faces.new([bm.verts.new(p) for p in q]).material_index = mm
                    if big:
                        a, b, c = P(-0.85, z1 + 0.25, 0.1), P(0.85, z1 + 0.25, 0.1), P(0, z1 + 1.5, 0.1)
                        bm.faces.new([bm.verts.new(p) for p in ((a, b, c) if (s > 0) != (side == 0) else (b, a, c))]).material_index = GOLD
    top = wall + 0.75
    if big:
        over = 0.5
        box(bm, -L / 2 - 0.1, -W / 2 - 0.1, L / 2 + 0.1, W / 2 + 0.1, top - 0.28, top, RED)
        skirt = rise * 0.22
        hip(bm, 0, 0, L + 1.2, W + 1.4, top, top + skirt, L * 0.9, W * 0.74, ORANGE)
        for s in (-1, 1):
            pf.beam(bm, V((-L / 2 - 0.6, s * (W / 2 + 0.7), top + 0.08)), V((L / 2 + 0.6, s * (W / 2 + 0.7), top + 0.08)), 0.3, mat=GREENR)
        thai_roof(bm, L * 0.94, W * 0.72, top + skirt - 0.1, rise * 0.74, over, border=0.9, trim=detail)
        thai_roof(bm, L * 0.70, W * 0.62, top + skirt + rise * 0.27, rise * 0.68, over, border=0.8, trim=detail)
        if L > 24:
            thai_roof(bm, L * 0.48, W * 0.54, top + skirt + rise * 0.50, rise * 0.62, over, border=0.7, trim=detail)
    else:
        thai_roof(bm, L + 0.3, W - 0.4, top, rise, 0.55, border=0.55, trim=detail and kind == "temple")
        if kind == "temple" and L > 9:
            thai_roof(bm, L * 0.62, W * 0.7, top + rise * 0.34, rise * 0.78, 0.35, border=0.45, trim=detail)
    M = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(ang, 4, "Z")
    bm.verts.ensure_lookup_table()
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[n0:])


def sala(bm, cx, cy, L, W, ang):
    """A riverside pavilion: stone floor, square columns, a low tiled hip roof with upturned green edge."""
    n0 = len(bm.verts)
    box(bm, -L / 2, -W / 2, L / 2, W / 2, 0.0, 0.5, GRANITE)
    for x in (-L / 2 + 0.5, 0.0, L / 2 - 0.5):
        for y in (-W / 2 + 0.5, W / 2 - 0.5):
            box(bm, x - 0.22, y - 0.22, x + 0.22, y + 0.22, 0.5, 3.6, WALL)
    box(bm, -L / 2, -W / 2, L / 2, W / 2, 3.45, 3.8, WALL)
    hip(bm, 0, 0, L + 1.6, W + 1.6, 3.8, 4.5, L * 0.85, W * 0.7, GREENR)
    hip(bm, 0, 0, L * 0.85, W * 0.7, 4.5, 6.2, L * 0.55, 0.2, GRANITE)
    pf.beam(bm, V((-L * 0.28, 0, 6.2)), V((L * 0.28, 0, 6.2)), 0.28, mat=WALL)
    for s in (-1, 1):
        pf.beam(bm, V((s * L * 0.28, 0, 6.2)), V((s * L * 0.34, 0, 7.0)), 0.2, mat=WALL)
    bm.verts.ensure_lookup_table()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(ang, 4, "Z"), verts=bm.verts[n0:])


def ball(bm, x, y, z, r, m, sq=0.85):
    prof = [(max(0.05, r * math.sin(math.pi * i / 6)), z - r * sq * math.cos(math.pi * i / 6)) for i in range(7)]
    lathe(bm, prof, x, y, n=9, mat=m, smooth=True)


def topiary(bm, x, y, h):
    """The clipped trees of the court: a short twisted trunk carrying several trimmed balls."""
    prism(bm, (x, y, 0), (x, y, h * 0.75), 0.16, 0.09, 6, mat=TRUNK)
    ball(bm, x, y, h * 0.93, h * 0.15, LEAF)
    for i in range(6):
        a = i * 2.4
        z = h * (0.36 + 0.08 * i)
        r = h * 0.24 * (1 - i * 0.07)
        p = V((x + r * math.cos(a), y + r * math.sin(a), z))
        pf.beam(bm, V((x, y, z - 0.3)), p, 0.09, mat=TRUNK)
        ball(bm, p.x, p.y, p.z + 0.15, h * 0.115, LEAF, 0.7)


def palm(bm, x, y, h):
    prism(bm, (x, y, 0), (x, y, h), 0.22, 0.13, 7, mat=TRUNK, cap=True)
    for i in range(11):
        a = i * 2 * math.pi / 11 + rnd.random() * 0.3
        d, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        mid = V((x, y, h)) + d * 1.5 + V((0, 0, 0.8))
        end = V((x, y, h)) + d * 3.0 + V((0, 0, -0.6 - rnd.random() * 0.6))
        for q in ([V((x, y, h)), mid + t * 0.45, mid - t * 0.45], [mid + t * 0.45, end, mid - t * 0.45]):
            bm.faces.new([bm.verts.new(p) for p in q]).material_index = PALM if False else LEAF2


def flat(bm, pts, z, m):
    n0 = len(bm.faces)
    pf.fill(bm, pts, z)
    bm.faces.ensure_lookup_table()
    for i in range(n0, len(bm.faces)):
        bm.faces[i].material_index = m


def in_prang(p):
    """Whether a court wall point would stand inside a corner prang or a mondop with its steps."""
    a = math.radians(90 - 72)
    x, y = p.x * math.cos(a) + p.y * math.sin(a), -p.x * math.sin(a) + p.y * math.cos(a)
    corner = abs(abs(x) - 22.5) < 4.4 and abs(abs(y) - 22.5) < 4.4
    mondop = (max(abs(x), abs(y)) < 28.0 and min(abs(x), abs(y)) < 7.0)
    return corner or mondop


def court(bm, mp_json):
    """The fenced court: the outline is the mapped one. White base and posts, red iron railings with gilt badges."""
    out = [b for b in mp_json["buildings"] if b.get("mm") == "stupa" and b.get("part") and len(b["p"]) > 20][0]["p"]
    flat(bm, out, 0.13, PAVE)
    axes = [pol(1, 90 - 72 + 90 * k) for k in range(4)]
    for a, b in zip(out, out[1:] + out[:1]):
        a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
        d = b - a
        L = d.length
        if L < 0.3:
            continue
        m = max(1, int(round(L / 2.8)))
        for j in range(m):
            u, w = a + d * (j / m), a + d * ((j + 1) / m)
            c = (u + w) / 2
            if any(c.normalized().dot(x) > 0.9945 for x in axes) or in_prang(u) or in_prang(w) or in_prang(c):      # the gates; and the wall ends where a prang or mondop stands
                continue
            pf.beam(bm, u + V((0, 0, 0.5)), w + V((0, 0, 0.5)), 0.5, 1.0, mat=STONE)
            box(bm, u.x - 0.3, u.y - 0.3, u.x + 0.3, u.y + 0.3, 0.0, 2.9, STONE)
            hip(bm, u.x, u.y, 0.75, 0.75, 2.9, 3.45, 0.05, 0.05, STONE)
            k = int((w - u).length / 0.28)
            for i in range(1, k):
                p = u.lerp(w, i / k)
                pf.beam(bm, p + V((0, 0, 0.95)), p + V((0, 0, 2.35 + 0.35 * math.sin(math.pi * i / k))), 0.045, mat=RAILR)
            for z in (1.25, 2.15):
                pf.beam(bm, u + V((0, 0, z)), w + V((0, 0, z)), 0.07, mat=RAILR)
            t = (w - u).normalized()
            g = c + V((0, 0, 2.55))
            for s in (-1, 1):
                nn = V((t.y, -t.x, 0)) * 0.05 * s
                q = [g + nn - t * 0.4, g + nn - V((0, 0, 0.3)), g + nn + t * 0.4, g + nn + V((0, 0, 0.5))]
                bm.faces.new([bm.verts.new(p) for p in (q if s > 0 else q[::-1])]).material_index = GOLD


def gate(bm, x, y, ang, w=2.6):
    """The white arched gate with a pointed, notched crown."""
    n0 = len(bm.verts)
    for s in (-1, 1):
        box(bm, -0.45, s * w / 2 - 0.45, 0.45, s * w / 2 + 0.45, 0.0, 3.6, WALL)
    for i, (hw, z, hz) in enumerate(((w / 2 + 0.7, 3.6, 0.5), (w / 2 + 0.25, 4.1, 0.6), (w / 2 - 0.25, 4.7, 0.6), (w / 2 - 0.75, 5.3, 0.55))):
        box(bm, -0.42 + 0.05 * i, -hw, 0.42 - 0.05 * i, hw, z, z + hz, WALL)
        for s in (-1, 1):
            pf.beam(bm, V((0, s * hw, z + hz)), V((0, s * (hw + 0.25), z + hz + 0.75)), 0.16, mat=WALL)
    pf.beam(bm, V((0, 0, 5.8)), V((0, 0, 7.4)), 0.2, mat=WALL)
    bm.verts.ensure_lookup_table()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, 0)) @ Matrix.Rotation(ang, 4, "Z"), verts=bm.verts[n0:])


def hull(bm, L, W, sheer, mat0, mat1, n=14, prow=1.0):
    """A boat hull along +x, waterline at z 0, narrow at both ends, the bow lifted by `prow`."""
    R = []
    for i in range(n + 1):
        u = i / n * 2 - 1
        w = W / 2 * max(0.06, 1 - abs(u) ** 2.6)
        lift = (max(0, u) ** 4) * prow + (max(0, -u) ** 5) * prow * 0.4
        x = u * L / 2
        R.append([V((x, -w * 0.55, -0.35 + lift * 0.7)), V((x, w * 0.55, -0.35 + lift * 0.7)), V((x, w, sheer + lift)), V((x, -w, sheer + lift))])
    for A, B in zip(R, R[1:]):
        for k, m in ((0, mat0), (1, mat0), (2, mat1), (3, mat0)):
            j = (k + 1) % 4
            bm.faces.new([bm.verts.new(p) for p in (A[k], B[k], B[j], A[j])]).material_index = m
    for r in (R[0], R[-1][::-1]):
        bm.faces.new([bm.verts.new(p) for p in r]).material_index = mat0


def roofed(bm, x0, x1, w, z0, z1, m, posts=5, body=None):
    for i in range(posts):
        x = x0 + (x1 - x0) * i / (posts - 1)
        for s in (-1, 1):
            pf.beam(bm, V((x, s * w / 2, z0 - 0.1)), V((x, s * w / 2, z1 + 0.05)), 0.08, mat=HULL2 if body is None else body)
    loft(bm, [[V((x, -w / 2 - 0.15, z1)), V((x, w / 2 + 0.15, z1)), V((x, w * 0.3, z1 + 0.22)), V((x, -w * 0.3, z1 + 0.22))] for x in (x0 - 0.3, x1 + 0.3)], m)


def longtail(col):
    bm = bmesh.new()
    hull(bm, 14.0, 2.0, 0.65, BROWN, col, prow=1.5)
    roofed(bm, -3.6, 2.6, 1.6, 0.65, 2.05, col)
    for x in (-2.8, -1.6, -0.4, 0.8, 2.0):
        box(bm, x, -0.7, x + 0.35, 0.7, 0.4, 0.95, CANOPY if x % 2 > 1 else HULL2)
    box(bm, -5.6, -0.35, -4.7, 0.35, 0.65, 1.35, HULL2)
    pf.beam(bm, V((-5.4, 0, 1.3)), V((-9.8, 0, -0.1)), 0.1, mat=HULL2)
    pf.beam(bm, V((6.7, 0, 1.7)), V((7.6, 0, 2.9)), 0.12, mat=BROWN)
    for k, m in enumerate((CANOPY, HULL3, FLAG)):
        pf.beam(bm, V((6.85 + 0.15 * k, 0, 1.9 + 0.2 * k)), V((6.75 + 0.15 * k, 0, 2.2 + 0.2 * k)), 0.3, mat=m)
    return pf.mesh_obj("bt_longtail", bm, MATS)


def express(col=FLAG):
    bm = bmesh.new()
    hull(bm, 22.0, 4.6, 0.9, HULL, HULL, prow=0.8)
    box(bm, -8.5, -1.9, 6.0, 1.9, 0.8, 1.4, HULL)
    box(bm, -8.4, -1.86, 5.9, 1.86, 1.4, 2.2, HULL2)
    for i in range(13):
        box(bm, -8.45 + i * 1.2, -1.9, -8.25 + i * 1.2, 1.9, 1.38, 2.22, HULL)
    box(bm, -8.8, -2.1, 6.3, 2.1, 2.2, 2.4, col)
    box(bm, 6.0, -1.2, 8.0, 1.2, 0.9, 2.3, HULL)
    box(bm, 7.9, -1.1, 8.05, 1.1, 1.55, 2.1, HULL2)
    return pf.mesh_obj("bt_express", bm, MATS)


def crossferry():
    bm = bmesh.new()
    hull(bm, 16.0, 5.4, 0.9, HULL3, HULL, prow=0.25)
    roofed(bm, -5.0, 5.0, 4.4, 0.9, 3.0, CANOPY2, 6, HULL)
    for s in (-1, 1):
        pf.beam(bm, V((-6, s * 2.4, 1.6)), V((6, s * 2.4, 1.6)), 0.1, mat=HULL)
    box(bm, -1.0, -1.0, 1.0, 1.0, 3.2, 4.2, HULL)
    return pf.mesh_obj("bt_ferry", bm, MATS)


def barge():
    bm = bmesh.new()
    hull(bm, 24.0, 7.0, 1.3, HULL2, BROWN, prow=0.7)
    n = 10
    arc = [(3.0 * math.cos(math.pi * i / n), 1.25 + 1.7 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    loft(bm, [[V((x, a, b)) for a, b in arc] for x in (-8.0, 7.0)], BROWN, close=True)
    return pf.mesh_obj("bt_barge", bm, MATS)


def tug():
    bm = bmesh.new()
    hull(bm, 10.0, 4.0, 1.0, HULL2, FLAG, prow=0.5)
    box(bm, -2.5, -1.4, 1.5, 1.4, 0.9, 2.8, HULL)
    box(bm, -1.6, -1.45, 1.0, 1.45, 1.9, 2.5, HULL2)
    box(bm, -2.8, -1.7, 1.8, 1.7, 2.8, 3.0, HULL3)
    prism(bm, (-1.8, 0, 3.0), (-1.9, 0, 4.4), 0.3, n=8, mat=CANOPY, cap=True)
    return pf.mesh_obj("bt_tug", bm, MATS)


# river centre (y, x) read from the mapped banks
CENTRE = [(-300, 491), (-200, 386), (-120, 332), (0, 217), (90, 150), (180, 80), (315, -5), (400, -45), (550, -90), (700, -112)]


def lane(off, z=0.12):
    """A closed run: up the river `off` metres east of the middle, back down `off` metres west of it."""
    up = [(x + off, y, z) for y, x in CENTRE]
    down = [(x - off, y, z) for y, x in CENTRE[::-1]]
    return up + down + [up[0]]


def boats():
    def copies(o, path, speed, starts, bob=0.04):
        for i, s in enumerate(starts):
            q = o if i == 0 else bpy.data.objects.new(o.name + str(i), o.data)
            if i:
                o.users_collection[0].objects.link(q)
            ln = sum(math.dist(a, b) for a, b in zip(path, path[1:]))
            pf.ride(q, path, speed=speed, s0=s * ln, water=True, bob=(bob, 2.6 + i * 0.3, i))
    copies(longtail(CANOPY), lane(54), 7.5, (0.03, 0.47, 0.55))
    copies(longtail(HULL3), lane(46), 6.5, (0.12, 0.40, 0.72, 0.93))
    copies(express(), lane(31), 5.5, (0.06, 0.44, 0.80))
    copies(express(HULL3), lane(31), 5.5, (0.27, 0.62))
    path = lane(11)
    ln = sum(math.dist(a, b) for a, b in zip(path, path[1:]))
    for s0 in (0.10, 0.52):
        pf.ride(tug(), path, speed=2.2, s0=s0 * ln, water=True)
        copies(barge(), path, 2.2, [s0 - 30 / ln, s0 - 56 / ln], 0.02)
    ferry = crossferry()
    pf.ride(ferry, [(127.0, 18.0, 0.12), (150.0, 20.0, 0.12), (262.0, 38.0, 0.12), (283.0, 40.0, 0.12)], "shuttle", speed=3.0, ramp=14.0, dwell=22.0, water=True)


def bigtree(bm, x, y, h):
    """A large shady riverside tree: a forked trunk and a broad, uneven crown of many leaf clumps."""
    prism(bm, (x, y, 0), (x, y, h * 0.42), 0.34, 0.2, 7, mat=TRUNK)
    R = h * 0.42
    clumps = [(0.0, 0.0, h * 0.70, R * 0.72)]
    for i in range(9):
        a = i * 2.4 + rnd.random()
        r = R * rnd.uniform(0.45, 0.8)
        clumps.append((r * math.cos(a), r * math.sin(a), h * rnd.uniform(0.5, 0.78), R * rnd.uniform(0.34, 0.5)))
    for i, (dx, dy, z, r) in enumerate(clumps):
        if i % 3 == 1:
            pf.beam(bm, V((x, y, h * 0.36)), V((x + dx, y + dy, z)), 0.14, mat=TRUNK)
        lathe(bm, [(max(0.05, r * math.sin(math.pi * k / 4)), z - r * 0.72 * math.cos(math.pi * k / 4)) for k in range(5)], x + dx, y + dy, n=7, mat=LEAF if i % 3 else LEAF2, smooth=True)


def near_way(mp, x, y, m):
    for r in mp.roads:
        for a, b in zip(r["p"], r["p"][1:]):
            ax, ay, bx, by = a[0], a[1], b[0], b[1]
            if min(ax, bx) - 20 < x < max(ax, bx) + 20 and min(ay, by) - 20 < y < max(ay, by) + 20:
                dx, dy = bx - ax, by - ay
                f = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
                if math.hypot(ax + f * dx - x, ay + f * dy - y) < m + r.get("w", 4) / 2:
                    return True
    return False


def clear_of(mp, boxes, x, y, m):
    for ox, oy in ((0, 0), (m, 0), (-m, 0), (0, m), (0, -m)):
        if mp.in_water(x + ox, y + oy) or mp.in_building(x + ox, y + oy) or any(inside(x + ox, y + oy, k) for k in boxes):
            return False
    return True


def grounds(mp, boxes):
    """The trees of the river gardens, and the paved yards, trees and small pavilions of the monastery behind."""
    bm = bmesh.new()
    for x, y, h in ((43, 26, 11.5), (50, 44, 12.5), (37, 58, 11.0), (64, 42, 10.0), (72, 24, 9.5), (46, -18, 11.0), (60, -26, 12.0), (78, -30, 11.0), (38, -34, 12.5),
                    (26, 50, 10.0), (30, 66, 12.0), (46, 66, 10.5), (62, 56, 9.0), (96, -28, 10.5), (88, 2, 8.5), (82, 16, 9.0), (50, -38, 13.0), (68, -44, 12.0),
                    (22, -42, 11.0), (6, -48, 12.0), (-14, -46, 10.0), (14, 48, 9.0), (-6, 52, 10.5), (-26, 50, 11.0), (20, 78, 12.0), (54, -6, 7.0), (94, -10, 8.0)):
        if clear_of(mp, boxes, x, y, 2.5) and not (36 < x < 82 and -36 < y < -10):      # the street view looks along here
            bigtree(bm, x, y, h)
    for x, y, h in ((41, 8, 3.4), (52, 14, 3.0), (66, 18, 3.4), (80, 28, 3.0), (40, -6, 3.6), (52, -8, 2.8), (62, 12, 2.6), (74, -14, 3.4), (90, -18, 3.0),
                    (36, 16, 2.8), (-40, -10, 3.2), (-40, 12, 3.4), (-52, -12, 3.0), (-52, 14, 3.2)):
        if clear_of(mp, boxes, x, y, 1.0):
            topiary(bm, x, y, h)
    pf.mesh_obj("gd_trees", bm, MATS)
    bm = bmesh.new()
    S, placed = 5.2, 0
    for i in range(-24, 5):
        for j in range(-18, 20):
            x, y = i * S, j * S
            if not clear_of(mp, boxes, x, y, S * 0.62) or near_way(mp, x, y, S * 0.6) or (abs(x) < 37 and abs(y) < 37) or (x > -34 and abs(y) < 40) or (x > 4 and -45 < y < 75):
                continue
            r = rnd.random()
            green = (i // 3 + j // 2) % 4 == 0
            h = S / 2 - 0.09
            flat(bm, [(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)], 0.12, LAWN if green else PAVE)
            if green and r < 0.7:
                bigtree(bm, x + rnd.uniform(-1, 1), y + rnd.uniform(-1, 1), rnd.uniform(6.5, 10.0))
            elif r < 0.10:
                bigtree(bm, x, y, rnd.uniform(6.0, 9.0))
            elif r > 0.955 and clear_of(mp, boxes, x, y, 5.0) and placed < 12:
                sala(bm, x, y, 6.5, 5.0, math.radians(18))
                placed += 1
    # the short road bridge over the canal to the south: deck and parapets
    a, b = V((273.73, -658.62, 0)), V((276.95, -660.86, 0))
    t = (b - a).normalized()
    n = V((-t.y, t.x, 0))
    a, b = a - t * 5.0, b + t * 5.0
    loft(bm, [[p + n * s + V((0, 0, z)) for s, z in ((-7.0, -0.1), (7.0, -0.1), (7.0, 0.14), (-7.0, 0.14))] for p in (a, b)], PAVE)
    for s in (-7.0, 7.0):
        pf.beam(bm, a + n * s + V((0, 0, 0.6)), b + n * s + V((0, 0, 0.6)), 0.3, 0.9, mat=STONE)
    pf.mesh_obj("gd_yards", bm, MATS)


def dry(mp, ways):
    """The map has paths and lanes that run on past a bank or beside a canal. Cut each where the way, its pavements or
    its lanes would be over water, so that nobody walks or drives on the river."""
    out = []
    for r in ways:
        if r.get("bridge"):
            out.append(r)
            continue
        half = 0.6 if r.get("foot") else r["w"] / 2 + 1.7
        pts = [(r["p"][0][0], r["p"][0][1])]
        for a, b in zip(r["p"], r["p"][1:]):
            n = max(1, int(math.dist(a[:2], b[:2]) / 1.5))
            pts += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
        bad = []
        for i, (x, y) in enumerate(pts):
            u, v = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            g = math.atan2(v[1] - u[1], v[0] - u[0])
            bad.append(any(mp.in_water(x - math.sin(g) * o + math.cos(g) * q, y + math.cos(g) * o + math.sin(g) * q)
                           for o in [half * k / 5 for k in range(-5, 6)] for q in (-1.5, -0.75, 0.0, 0.75, 1.5)))
        if not any(bad):
            out.append(r)
            continue
        run = []
        for q, w in zip(pts + [None], bad + [True]):
            if w:
                if len(run) > 1:
                    out.append(dict(r, p=run))
                run = []
            else:
                run.append(q)
    # two lanes whose water the engine only draws after this script runs: found by "check movers", dropped by their ends
    wet = ({(-732, -100), (-987, -39)}, {(-350, 39), (-564, -36)})
    return [r for r in out if {(round(r["p"][0][0]), round(r["p"][0][1])), (round(r["p"][-1][0]), round(r["p"][-1][1]))} not in wet]


def dry_ways(mp):
    mp.roads[:] = dry(mp, mp.roads)
    mp.drive[:] = dry(mp, mp.drive)              # the engine's own joined-up copy, which the traffic drives on


def build(mp):
    global MATS
    MATS = materials()
    d = json.load(open(os.path.join(HERE, "map", "osm.json")))
    groups = {"nb_temple": bmesh.new(), "nb_palace": bmesh.new(), "nb_salas": bmesh.new()}
    for b, kind, cx, cy, L, W, ang in pick(d):
        if kind == "sala":
            sala(groups["nb_salas"], cx, cy, L, W, ang)
        elif kind == "palace":
            hall(groups["nb_palace"], cx, cy, L, W, ang, "temple", False)
        else:
            hall(groups["nb_temple"], cx, cy, L, W, ang, "temple" if kind == "temple" else "house", True)
    for n, bm in groups.items():
        pf.mesh_obj(n, bm, MATS)
    grounds(mp, pick(d))
    dry_ways(mp)
    bm = bmesh.new()                                      # Wat Pho's great chedis: tiled in different colours
    for i, (x, y, w) in enumerate(great_chedis(d)):
        col = (GREENR, WALL, GOLD, HULL, ORANGE)[i % 5]
        H_ = 42.0 if w > 14.5 else 36.0
        a, z = w * 0.92, 0.0
        for k in range(5):
            box(bm, x - a / 2, y - a / 2, x + a / 2, y + a / 2, z, z + 2.3, col)
            box(bm, x - a / 2 - 0.3, y - a / 2 - 0.3, x + a / 2 + 0.3, y + a / 2 + 0.3, z + 2.3, z + 2.8, WALL)
            z, a = z + 2.8, a * 0.83
        lathe(bm, [(a * 0.52, z), (a * 0.56, z + 1.0), (a * 0.38, z + 6.0), (a * 0.42, z + 6.8), (a * 0.28, z + 7.5), (a * 0.06, H_ - 5.0), (0.25, H_ - 2.0), (0.04, H_)], x, y, n=12, mat=col, smooth=False)
        for s in range(8):
            u = z + 8.0 + s * (H_ - 14.0 - z) / 8
            lathe(bm, [(a * 0.27 * (1 - s / 10), u), (a * 0.33 * (1 - s / 10), u + 0.3), (a * 0.25 * (1 - s / 10), u + 0.6)], x, y, n=12, mat=GOLD if s % 2 else col, smooth=False)
    pf.mesh_obj("nb_chedis", bm, MATS)
    bm = bmesh.new()                                      # the three spires of Chakri Maha Prasat
    for x, y in ((259, 703), (243, 688), (276, 717)):
        box(bm, x - 2.2, y - 2.2, x + 2.2, y + 2.2, 0.0, 22.0, WALL)
        z, a = 22.0, 6.0
        for i in range(6):
            hip(bm, x, y, a, a, z, z + 1.6, a * 0.55, a * 0.55, ORANGE if i % 2 == 0 else GREENR)
            z, a = z + 1.25, a * 0.8
        lathe(bm, [(0.9, z - 0.1), (0.5, z + 1.5), (0.65, z + 2.0), (0.25, z + 4.5), (0.04, z + 9.0)], x, y, n=8, mat=GOLD)
    pf.mesh_obj("nb_spires", bm, MATS)
    bm = bmesh.new()
    # lawn between the court and the river wall, with paved walks
    lawn = [(36, -34), (112, -36), (100, 2), (76, 33), (58, 56), (43, 80), (16, 82), (14, 44), (38, 8)]
    flat(bm, lawn, 0.115, LAWN)
    for a, b, w in (((28, 9), (108, 34), 5.0), ((48, -28), (44, 66), 3.4), ((82, -30), (52, 58), 3.0)):
        a, b = V((a[0], a[1], 0.15)), V((b[0], b[1], 0.15))
        t = (b - a).normalized()
        n = V((-t.y, t.x, 0)) * w / 2
        bm.faces.new([bm.verts.new(p) for p in (a - n, b - n, b + n, a + n)]).material_index = PAVE
    court(bm, d)
    pf.mesh_obj("gd_court", bm, MATS)
    bm = bmesh.new()
    for k in range(4):
        a = math.radians(90 - 72 + 90 * k)
        r = 29.6 if k % 2 == 0 else 28.4
        gate(bm, r * math.cos(a), r * math.sin(a), a)
    for x, y, h in ((44, 31, 4.6), (62, -4, 5.2), (60, 24, 3.6), (34, -38, 4.4), (78, 3, 4.0), (54, 40, 3.4), (28, 56, 4.8), (84, -20, 4.6),
                    (24, 68, 4.0), (92, -24, 3.8), (70, -14, 3.2)):
        topiary(bm, x, y, h)
    for x, y, h in ((30, 74, 9.0), (58, 50, 8.0), (95, -30, 10.0), (70, -32, 8.5)):
        palm(bm, x, y, h)
    for x, y in ((48, 20), (56, 12), (64, 30), (33, 55), (86, -20), (22, 50)):      # low round shrubs
        ball(bm, x, y, 0.55, 0.75, LEAF)
    # the white river wall and its posts
    bank = [(146, -36), (124, -30), (108, -2), (92, 28), (76, 52), (60, 72), (44, 90), (30, 110)]
    for a, b in zip(bank, bank[1:]):
        a, b = V((a[0] - 5.0, a[1] - 2.0, 0)), V((b[0] - 5.0, b[1] - 2.0, 0))
        m = max(1, int((b - a).length / 3.2))
        for j in range(m):
            u, w = a.lerp(b, j / m), a.lerp(b, (j + 1) / m)
            c = (u + w) / 2
            if (c - V((99.5, 14.5, 0))).length < 7.0:               # the way down to the ferry
                continue
            e_ = (w - u).normalized() * 0.32
            pf.beam(bm, u + e_ + V((0, 0, 0.6)), w - e_ + V((0, 0, 0.6)), 0.55, 1.2, mat=STONE)
            box(bm, u.x - 0.36, u.y - 0.36, u.x + 0.36, u.y + 0.36, 0.0, 1.7, STONE)
            hip(bm, u.x, u.y, 0.85, 0.85, 1.7, 2.1, 0.05, 0.05, STONE)
    gate(bm, 99.0, 14.5, math.radians(20), 3.4)
    pf.mesh_obj("gd_garden", bm, MATS)
    boats()
    for i, (y, col) in enumerate(((-9, CANOPY), (-19, HULL3), (57, CANOPY2))):      # long-tails waiting at the bank
        o = longtail(col)
        o.name = "bt_moored%d" % i
        o.location = (107 - 0.62 * y + 12 + (i % 2) * 2.5, y, 0.12)
        o.rotation_euler.z = math.radians(118)
    # visitors: in the court, on the lawn walks, at the pier
    for k in range(4):
        pts = []
        for i in range(5):
            a = math.radians(90 - 72 + 90 * k - 34 + 17 * i)
            r = (25.6, 25.2, 28.4, 25.2, 25.6)[i]
            pts.append((r * math.cos(a), r * math.sin(a), 0.15))
        pf.walk(pts[:2], 5, 1.6)
        pf.walk(pts[3:], 5, 1.6)
    pf.walk([(32, 10, 0.17), (84, 26, 0.17)], 16, 3.5)
    pf.walk([(48, -25, 0.17), (44, 62, 0.17)], 10, 2.4)
    for x, y, f in ((37, 14, 250), (40, 8, 250), (55, 20, 240), (58, 22, 270), (80, 22, 80), (82, 27, 80), (45, -2, 270), (62, 15, 60)):
        pf.stand(x, y, 0.15, f)
