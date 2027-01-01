"""Shared helpers for landmark.py and neighbours.py: deterministic noise, the stone-course pyramid builder, boxes on the
ground, mastabas, walls. Frame: metres, +x east, +y north, pin at the origin (see landmark.py)."""
import math
import bmesh
import bpy
from mathutils import Vector
import pf_core as pf


def hsh(*a):
    """Deterministic pseudo-random 0..1 from numbers."""
    x = 0.0
    for i, v in enumerate(a):
        x += (float(v) + 1.2345) * (12.9898 + 7.233 * i)
    s = math.sin(x) * 43758.5453
    return s - math.floor(s)


def vn(x, y, z=0.0):
    """Smooth value noise 0..1."""
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    r = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
                r += w * hsh(ix + dx, iy + dy, iz + dz)
    return r


def smooth(a, b, x):
    k = max(0.0, min(1.0, (x - a) / (b - a)))
    return k * k * (3 - 2 * k)


# --------------------------------------------------------------------------------------------------------- pyramids
# material slots used by stair_pyramid (landmark.py builds them in this order)
TONES = 8                         # 0..7 limestone, dark to light
DUST = (8, 9)                     # tread dust / sand on the ledges
CASING = (10, 11)                 # Tura casing (pale)
GRANITE = (12, 13)                # Aswan granite
DARK = 14                         # openings
STEEL = 15


def course_heights(n, h, t0=1.49, tmin=0.52, k=22.0):
    if n <= 12:
        return [h / n] * n
    raw = [tmin + (t0 - tmin) * math.exp(-i / (k * n / 203.0)) for i in range(n)]
    s = h / sum(raw)
    return [r * s for r in raw]


def stair_pyramid(name, mats, c, bx, by, h, top_hw, z0, n=203, g=3, seed=1, bw=4.0, rag=1.0, cap_h=0.0, cap_seed=0,
                  granite=(0, 0, 0, 0), gash=None, collapse=None, tone_bias=0.0, sink=4.0):
    """One connected mesh. The faces are stairs of `g` courses per step (n courses, together h metres), each step a polyline of
    blocks with ragged depth, corners that lose stones, treads in dust. cap_h > 0: the surviving smooth casing over the top
    cap_h metres, its lower edge ragged. granite: height of the granite course on each face (S, E, N, W).
    gash: (u centre, z0, z1, half width at top, depth) on the north face. collapse: (z_start, spread) rubble top.
    Returns (object, info) with info['top'] the top ring z and half sizes, 'rows' the (z_mid, hx, hy) of the steps."""
    hx0, hy0 = bx / 2.0, by / 2.0
    thx, thy = top_hw, top_hw * by / bx
    kx, ky = (hx0 - thx) / h, (hy0 - thy) / h
    wxf = lambda z: hx0 - kx * z
    wyf = lambda z: hy0 - ky * z
    ch = course_heights(n, h)
    zs = [0.0]
    for i in range(0, n, g):
        zs.append(zs[-1] + sum(ch[i:i + g]))
    zs[-1] = h
    nb = len(zs) - 1
    b = bmesh.new()
    rnd = lambda *a: hsh(seed, *a)
    CORN = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    NORM = ((0, -1), (1, 0), (0, 1), (-1, 0))
    ce = [cap_h and (h - cap_h) + 3.5 * (rnd(7, k, cap_seed) - 0.5) * 2 for k in range(4)] if cap_h else [1e9] * 4

    def cap_edge(f, u):
        if not cap_h:
            return 1e9
        base = ce[f] * (1 - u) + ce[(f + 1) % 4] * u
        return base + 7.0 * (vn(f * 3.3 + u * 6.0, cap_seed + 4.7) - 0.5) * math.sin(math.pi * u) \
            + 4.0 * (vn(f * 1.7 + u * 17.0, cap_seed + 9.1) - 0.5) * math.sin(math.pi * u)

    def cone(k, z, off=0.0):
        sx, sy = CORN[k]
        return (c[0] + sx * (wxf(z) + off), c[1] + sy * (wyf(z) + off), z0 + z)

    rows = []
    info = {"rows": []}
    for i in range(nb):
        zlo, zhi = zs[i], zs[i + 1]
        zm = 0.5 * (zlo + zhi)
        wx, wy = wxf(zm), wyf(zm)
        # corners of the stair at this step: stones missing at the corners
        dl = []
        for k in range(4):
            r = rnd(i, k, 3)
            dl.append(rag * (0.0 if r < 0.55 else (0.3 + 1.6 * rnd(i, k, 4) ** 2)))
        cz = lambda k, zz, dd=0.0: (c[0] + CORN[k][0] * (wx - dl[k]), c[1] + CORN[k][1] * (wy - dl[k]), z0 + zz)
        faces = []
        for f in range(4):
            k0, k1 = f, (f + 1) % 4
            A, B = cz(k0, 0), cz(k1, 0)
            L = math.hypot(B[0] - A[0], B[1] - A[1])
            nc = max(3, int(round(L / bw)))
            us = [0.0] + [min(0.98, max(0.02, (j + (rnd(i, f, j, 11) - 0.5) * 0.7) / nc)) for j in range(1, nc)] + [1.0]
            faces.append((f, A, B, us, L))
        lo, up = {}, {}
        zlo_geo = -sink if i == 0 else zlo
        for f, A, B, us, L in faces:
            nrm = NORM[f]
            tvec = ((B[0] - A[0]) / L, (B[1] - A[1]) / L)
            for j, u in enumerate(us):
                corner = j == 0 or j == len(us) - 1
                kk = f if j == 0 else (f + 1) % 4
                for lvl, zz in ((0, zlo_geo), (1, zhi)):
                    zr = zlo if lvl == 0 else zhi
                    key = (f, j, lvl)
                    if corner:
                        ck = ("c", kk, lvl)
                        if ck in lo:
                            v = lo[ck]
                        else:
                            if cap_h and zr >= ce[kk]:
                                p = cone(kk, zr, 0.15)
                            else:
                                px, py, _ = cz(kk, 0)
                                p = (px, py, z0 + zz)
                            v = b.verts.new(p)
                            v.tag = bool(cap_h and zr >= ce[kk])
                            lo[ck] = v
                        (lo if lvl == 0 else up)[key] = v
                        continue
                    ceil_ = cap_edge(f, u)
                    is_cap = bool(cap_h and zr >= ceil_)
                    if is_cap:
                        p0, p1 = cone(f, zr, 0.15), cone((f + 1) % 4, zr, 0.15)
                        p = (p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u, z0 + zz)
                    else:
                        px, py = A[0] + (B[0] - A[0]) * u, A[1] + (B[1] - A[1]) * u
                        gr = zhi <= granite[f]
                        amp = 0.55 * rag * (2.2 if gr else 1.0)
                        d = amp * (vn(px * 0.4, py * 0.4, zm * 0.5 + f * 5.0) - 0.62) + (rnd(i, f, j, 5) - 0.5) * 0.28 * rag
                        if rnd(i, f, j, 6) < 0.035 * rag:
                            d -= 0.7 + rnd(i, f, j, 8)
                        if lvl == 1:
                            d += (rnd(i, f, j, 9) - 0.5) * 0.14
                        if gash and f == 2:
                            gu, gz0, gz1, ghw, gdp = gash
                            zq = zr
                            if gz0 <= zq <= gz1:
                                t_ = (zq - gz0) / (gz1 - gz0)
                                hw = ghw * (0.75 + 0.25 * t_)
                                dx = abs(px - gu)
                                prof = smooth(hw, hw * 0.35, dx) if dx < hw else 0.0
                                d -= gdp * prof * (0.35 + 0.65 * math.sin(math.pi * min(1.0, 0.15 + t_ * 0.9)))
                        px += nrm[0] * d
                        py += nrm[1] * d
                        p = (px, py, z0 + zz)
                    v = b.verts.new(p)
                    v.tag = is_cap
                    (lo if lvl == 0 else up)[key] = v
        rows.append((faces, lo, up, zlo, zhi, zm))
        info["rows"].append((zm, wx, wy))
    # surfaces
    def tone(f, i, j, x, y, z):
        v = 0.55 * vn(x * 0.05 + 3.1, y * 0.05, z * 0.11) + 0.45 * hsh(seed, f, i, j) + tone_bias
        return max(0, min(TONES - 1, int(v * TONES)))

    def add(vs, m):
        uniq = []
        for v in vs:
            if v not in uniq:
                uniq.append(v)
        if len(uniq) < 3:
            return
        try:
            fc = b.faces.new(uniq)
            fc.material_index = m
        except ValueError:
            pass

    for i, (faces, lo, up, zlo, zhi, zm) in enumerate(rows):
        for f, A, B, us, L in faces:
            for j in range(len(us) - 1):
                q = (lo[(f, j, 0)], lo[(f, j + 1, 0)], up[(f, j + 1, 1)], up[(f, j, 1)])
                cx = sum(v.co.x for v in q) / 4
                cy = sum(v.co.y for v in q) / 4
                if all(v.tag for v in q):
                    m = CASING[(i + (1 if hsh(seed, f, i, j) < 0.3 else 0)) % 2]
                elif zhi <= granite[f]:
                    m = GRANITE[0] if hsh(seed, f, i, j, 2) < 0.7 else GRANITE[1]
                else:
                    m = tone(f, i, j, cx, cy, zm)
                    if gash and f == 2 and gash[1] <= zm <= gash[2]:               # the breach reads dark: its walls are in shadow
                        t_ = (zm - gash[1]) / (gash[2] - gash[1])
                        if abs(cx - gash[0]) < gash[3] * (0.75 + 0.25 * t_) * 0.85:
                            m = 0 if hsh(seed, f, i, j, 4) < 0.7 else 1
                add(q, m)
        # the tread, from the top of this step in to the foot of the next
        if i + 1 < len(rows):
            f2, lo2, up2 = rows[i + 1][0], rows[i + 1][1], None
            for f, A, B, us, L in faces:
                us2 = rows[i + 1][0][f][3]
                Ta = [up[(f, j, 1)] for j in range(len(us))]
                Bb = [rows[i + 1][1][(f, j, 0)] for j in range(len(us2))]
                ja = jb = 0
                while ja < len(us) - 1 or jb < len(us2) - 1:
                    adv_a = jb >= len(us2) - 1 or (ja < len(us) - 1 and us[ja + 1] <= us2[jb + 1])
                    if adv_a:
                        tri = (Ta[ja], Ta[ja + 1], Bb[jb])
                        ja += 1
                    else:
                        tri = (Ta[ja], Bb[jb + 1], Bb[jb])
                        jb += 1
                    if all(v.tag for v in tri):
                        continue
                    m = DUST[0] if hsh(seed, f, i, ja, jb) < 0.6 else DUST[1]
                    add(tri, m)
    # platform on top, floor underneath
    faces = rows[-1][0]
    ring = []
    for f, A, B, us, L in faces:
        for j in range(len(us) - 1):
            ring.append(rows[-1][2][(f, j, 1)])
    add(ring, DUST[0])
    ring0 = []
    for f, A, B, us, L in faces:
        for j in range(len(us) - 1):
            ring0.append(rows[0][1][(f, j, 0)])
    add(ring0[::-1], 0)
    for v in b.verts:
        v.tag = False
    o = pf.mesh_obj(name, b, mats)
    info["top_z"] = z0 + h
    info["z0"] = z0
    info["wxf"], info["wyf"], info["zs"] = wxf, wyf, zs
    return o, info


# --------------------------------------------------------------------------------------------------------- small things
def box(b, x0, y0, z0, x1, y1, z1, m=0):
    pf.cube(b, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), mat=m)


def rect(c, w, d, rot=0.0):
    """Corners of a rectangle centred c, w along its x, d along its y, turned rot radians."""
    ca, sa = math.cos(rot), math.sin(rot)
    return [(c[0] + ca * x - sa * y, c[1] + sa * x + ca * y) for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def on_ground(pts):
    """Lowest and highest terrain under a footprint."""
    zs = [pf.gz(x, y) for x, y in pts]
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    zs.append(pf.gz(cx, cy))
    return min(zs), max(zs)


def battered(b, pts, z0, h, batter, m_side=0, m_top=0, skirt=0.8):
    """A mastaba: a footprint with sides that lean in (batter m per m of height), a flat top, and a skirt under the ground."""
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    lo = [b.verts.new((x, y, z0 - skirt)) for x, y in pts]
    base = [b.verts.new((x, y, z0)) for x, y in pts]
    ins = []
    for x, y in pts:
        dx, dy = cx - x, cy - y
        d = math.hypot(dx, dy) or 1.0
        k = min(batter * h, 0.35 * d) / d
        ins.append(b.verts.new((x + dx * k, y + dy * k, z0 + h)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        b.faces.new((lo[i], lo[j], base[j], base[i])).material_index = m_side
        b.faces.new((base[i], base[j], ins[j], ins[i])).material_index = m_side
    b.faces.new(ins).material_index = m_top
    b.faces.new(lo[::-1]).material_index = m_side
    return ins
