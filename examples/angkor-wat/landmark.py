"""Angkor Wat, Siem Reap, after refs/cc_01 (from the west pond), cc_19 (central tower), cc_34 and cc_37 (west front) and cc_07 (from the air).
Local frame: the origin is the middle of the central tower, +x is east, +y is north; the whole frame is turned 0.69 degrees
clockwise to follow the mapped causeway. Plan sizes: published figures and the mapped outlines. Carving is not modelled."""
import bmesh, json, math, os, random, sys
from mathutils import Vector as V
import pf_core as pf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit22 import *
from kit22 import done as kit_done

AT, TURN = (-6.3, -1.9), 0.69
KEEP_OUT = [(-6.0, 0.0, 20.0)]
STONE, LIGHT, ROOF, PLINTH, VOID, LATER, PAVE, PAD, FLOWER, TRUNK, FROND, FROND2, DRY, WOOD, STAIN, WARM, PALE, EARTH = range(18)
rnd = random.Random(11)


def face(bm, pts, m, sm=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index, f.smooth = m, sm
    return f


# ---------------------------------------------------------------- towers
def redent(cx, cy, r, z, s=1.0):
    """A square with stepped-in corners, counter-clockwise, 36 points."""
    q = [(1.0, 0.42), (0.87, 0.42), (0.87, 0.64), (0.75, 0.64), (0.75, 0.75), (0.64, 0.75), (0.64, 0.87), (0.42, 0.87), (0.42, 1.0)]
    out = []
    for k in range(4):
        c, sn = ((1, 0), (0, 1), (-1, 0), (0, -1))[k]
        for x, y in [(1.0, -0.42)] + q[:-1]:
            out.append(V((cx + (x * c - y * sn) * r, cy + (x * sn + y * c) * r, z)))
    return out


def spike(bm, x, y, z, w, h, nx, ny, m=LIGHT):
    """An antefix: a pointed leaf standing on a cornice, leaning in a little."""
    n = V((nx, ny, 0)).normalized()
    t = V((-n.y, n.x, 0))
    o = V((x, y, z))
    base = [o + t * w / 2 + n * 0.22, o - t * w / 2 + n * 0.22, o - t * w / 2 - n * 0.2, o + t * w / 2 - n * 0.2]
    mid = [o + t * w * 0.42 + V((0, 0, h * 0.55)) + n * 0.1, o - t * w * 0.42 + V((0, 0, h * 0.55)) + n * 0.1]
    tip = o + V((0, 0, h)) - n * 0.08
    face(bm, [base[1], base[0], mid[0], mid[1]], m)
    face(bm, [mid[1], mid[0], tip], m)
    face(bm, [base[0], base[3], tip, mid[0]], m)
    face(bm, [base[2], base[1], mid[1], tip], m)
    face(bm, [base[3], base[2], tip], m)


def pediment(bm, x, y, z, w, h, nx, ny, m=LIGHT, deep=0.5, tym=STONE):
    """A Khmer gable: a pointed, flame-edged arch with a sunk middle."""
    n = V((nx, ny, 0)).normalized()
    t = V((-n.y, n.x, 0))
    o = V((x, y, z))
    side = [(0.50, 0.0), (0.56, 0.14), (0.44, 0.22), (0.47, 0.38), (0.35, 0.45), (0.35, 0.60), (0.22, 0.65), (0.20, 0.79), (0.09, 0.82), (0.0, 1.0)]
    pts = side + [(-a, b) for a, b in side[-2::-1]]
    front = [o + t * (a * w) + V((0, 0, b * h)) + n * deep for a, b in pts]
    back = [p - n * deep * 1.4 for p in front]
    face(bm, front, m)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        face(bm, [front[j], front[i], back[i], back[j]], m)
    inner = [o + t * (a * w * 0.6) + V((0, 0, b * h * 0.6 + h * 0.03)) + n * (deep + 0.03) for a, b in pts]
    face(bm, inner, tym)


def bud(bm, cx, cy, z0, top, r, shrine=0.2, tiers=9, porches=True):
    """A lotus-bud tower: a redented shrine, then tiers that shrink on a curve, each with a cornice and a row of antefixes."""
    H = top - z0
    zb = z0 + H * shrine
    loft(bm, [redent(cx, cy, r * a, z0 + (zb - z0) * b) for a, b in
              ((1.12, 0), (1.12, 0.07), (1.03, 0.1), (1.03, 0.16), (0.96, 0.2), (0.96, 0.84), (1.04, 0.87), (1.08, 0.93), (1.08, 0.97), (0.97, 1.0))], STONE)
    prof = [(0, 0.99), (0.15, 1.01), (0.32, 0.95), (0.48, 0.84), (0.62, 0.70), (0.74, 0.51), (0.84, 0.35), (0.92, 0.21), (1.0, 0.07)]
    B = top - zb
    hs = [0.935 ** i for i in range(tiers)]
    k = B * 0.86 / sum(hs)
    z = zb
    for i, s in enumerate(hs):
        h = s * k
        t = (z - zb) / B
        rr, rn = r * lerp(prof, t), r * lerp(prof, t + h / B)
        loft(bm, [redent(cx, cy, rr * 0.80, z - 0.05), redent(cx, cy, rr * 0.80, z + h * 0.46)], STONE, cap=False)
        loft(bm, [redent(cx, cy, a, z + h * b) for a, b in ((rr * 0.82, 0.44), (rr * 1.04, 0.60), (rr * 1.04, 0.74), (rn * 0.84, 1.0))], LIGHT if i % 3 == 1 else STONE, cap=True)
        zc = z + h * 0.72
        ring = redent(cx, cy, rr * 0.99, zc)
        # outer corners of the redented plan, and the middle of each face
        for q in range(4):
            for j in (0, 1, 3, 5, 7):
                p = ring[q * 9 + j]
                d = p - V((cx, cy, p.z))
                nx, ny = (1 if d.x > 0 else -1) if abs(d.x) >= abs(d.y) else 0, (1 if d.y > 0 else -1) if abs(d.y) > abs(d.x) else 0
                if j in (0, 1):
                    spike(bm, p.x - nx * 0.1, p.y - ny * 0.1, zc, rr * 0.2, h * 0.92, nx, ny)
                else:
                    spike(bm, p.x * 1.0, p.y * 1.0, zc, rr * 0.22, h * 1.0, d.x, d.y)
            a = q * math.pi / 2
            nx, ny = round(math.cos(a)), round(math.sin(a))
            pediment(bm, cx + nx * rr * 0.93, cy + ny * rr * 0.93, z + h * 0.1, rr * 0.52, h * (1.3 if i < 6 else 1.1), nx, ny, LIGHT, rr * 0.13)
        z += h
    # the lotus crown
    rc = r * lerp(prof, (z - zb) / B)
    hc = top - z
    rings = [(1.02, 0), (1.14, 0.1), (0.88, 0.18), (0.72, 0.24), (0.9, 0.34), (0.64, 0.43), (0.46, 0.48), (0.62, 0.58), (0.4, 0.66), (0.26, 0.72), (0.34, 0.84), (0.24, 0.94), (0.05, 1.0)]
    lathe(bm, [(rc * a, z + hc * b) for a, b in rings], cx, cy, 16, STONE, False)
    for i in range(12):
        a = math.radians(30 * i + 15)
        spike(bm, cx + math.cos(a) * rc * 1.05, cy + math.sin(a) * rc * 1.05, z + hc * 0.1, rc * 0.4, hc * 0.22, math.cos(a), math.sin(a))
        spike(bm, cx + math.cos(a) * rc * 0.8, cy + math.sin(a) * rc * 0.8, z + hc * 0.35, rc * 0.28, hc * 0.18, math.cos(a), math.sin(a))
    if porches:
        for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            tx, ty = -ny, nx
            for d, w, ht in ((r * 1.18, r * 1.25, H * 0.17), (r * 1.62, r * 0.95, H * 0.12)):
                xa, ya = cx + nx * r * 0.9, cy + ny * r * 0.9
                xb, yb = cx + nx * d, cy + ny * d
                box(bm, min(xa, xb) - abs(tx) * w / 2, min(ya, yb) - abs(ty) * w / 2, max(xa, xb) + abs(tx) * w / 2, max(ya, yb) + abs(ty) * w / 2, z0, z0 + ht * 0.7, STONE)
                vault(bm, (xa, ya), (xb, yb), w / 2 + 0.25, z0 + ht * 0.7, ht * 0.35, ROOF, ribs=0.9, crest=False)
                pediment(bm, xb, yb, z0 + ht * 0.68, w * 1.1, ht * 0.75, nx, ny)
                door(bm, xb + nx * 0.03, yb + ny * 0.03, z0 + 0.3, w * 0.4, ht * 0.52, nx, ny)


def stump(bm, cx, cy, z0, top, r, tiers=3):
    """A tower that has lost its bud: a shrine and a few tiers with a broken top."""
    H = top - z0
    loft(bm, [redent(cx, cy, r * a, z0 + H * b) for a, b in ((1.08, 0), (1.08, 0.05), (0.96, 0.08), (0.96, 0.42), (1.08, 0.46), (1.08, 0.5), (0.9, 0.52))], STONE)
    z, h = z0 + H * 0.52, H * 0.48 / tiers
    for i in range(tiers):
        rr = r * (0.9 - 0.07 * i)
        loft(bm, [redent(cx, cy, a, z + h * b) for a, b in ((rr * 0.9, -0.05), (rr * 0.9, 0.55), (rr * 1.05, 0.65), (rr * 1.05, 0.8), (rr * 0.85, 1.0))], STONE)
        ring = redent(cx, cy, rr, z + h * 0.78)
        for j in range(0, 36, 3 if i < tiers - 1 else 2):
            p = ring[j]
            spike(bm, p.x, p.y, p.z, rr * 0.2, h * rnd.uniform(0.35, 0.8), p.x - cx, p.y - cy, STONE)
        z += h
    for i in range(7):
        x, y = cx + rnd.uniform(-.6, .6) * r, cy + rnd.uniform(-.6, .6) * r
        box(bm, x - 0.7, y - 0.7, x + 0.7, y + 0.7, z - 0.4, z + rnd.uniform(0.3, 1.8), STONE)


# ---------------------------------------------------------------- galleries
def section(half, rise, n=5):
    """A pointed (ogival) vault in cross-section: (across, up)."""
    left = [(-half * math.cos(math.radians(90 * i / n)) ** 0.75, rise * (i / n) ** 0.72) for i in range(n)]
    return left + [(0, rise * 1.06)] + [(-a, b) for a, b in left[::-1]]


def vault(bm, a, b, half, z, rise, m=ROOF, ribs=1.1, crest=True, ends=True):
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    d = b - a
    L = d.length
    if L < 0.05:
        return
    u = d / L
    v = V((-u.y, u.x, 0))
    S = section(half, rise)
    R = [[p + v * s + V((0, 0, z + h)) for s, h in S] for p in (a, b)]
    for i in range(len(S) - 1):
        face(bm, [R[0][i + 1], R[0][i], R[1][i], R[1][i + 1]], m)
    if ends:
        face(bm, R[0], STONE)
        face(bm, R[1][::-1], STONE)
    face(bm, [R[0][0], R[0][-1], R[1][-1], R[1][0]], STONE)
    if ribs:                                                                               # the rows of curved stone tiles
        n = int(L / ribs)
        for k in range(n):
            p = a + u * (L * (k + 0.5) / max(1, n))
            for i in (0, 1, 2, 3, 4, 6, 7, 8, 9):
                q = [p + v * S[j][0] * 1.035 + u * e + V((0, 0, z + S[j][1] * 1.035 + 0.03)) for j, e in ((i, -0.2), (i + 1, -0.2), (i + 1, 0.2), (i, 0.2))]
                face(bm, q, m)
    if crest:
        bar(bm, a + V((0, 0, z + rise * 1.1)), b + V((0, 0, z + rise * 1.1)), 0.35, 0.3, LIGHT)
        n = int(L / 2.0)
        for k in range(n):
            p = a + u * (L * (k + 0.5) / n)
            spike(bm, p.x, p.y, z + rise * 1.06 + 0.15, 0.55, 0.75, v.x, v.y, STONE)
        for s in (-1, 1):                                                                  # eave band
            bar(bm, a + v * s * half + V((0, 0, z + 0.05)), b + v * s * half + V((0, 0, z + 0.05)), 0.4, 0.38, LIGHT)


def bar(bm, p1, p2, w, h, m):
    pf.beam(bm, p1, p2, w, h, mat=m)


def door(bm, x, y, z, w, h, nx, ny):
    n = V((nx, ny, 0)).normalized()
    t = V((-n.y, n.x, 0))
    o = V((x, y, z)) + n * 0.08
    face(bm, [o - t * w / 2, o + t * w / 2, o + t * w / 2 + V((0, 0, h)), o - t * w / 2 + V((0, 0, h))], VOID)
    for s in (-1, 1):
        bar(bm, o + t * s * (w / 2 + 0.16), o + t * s * (w / 2 + 0.16) + V((0, 0, h)), 0.32, 0.32, LIGHT)
    bar(bm, o - t * (w / 2 + 0.45) + V((0, 0, h + 0.2)), o + t * (w / 2 + 0.45) + V((0, 0, h + 0.2)), 0.4, 0.4, LIGHT)


def window(bm, o, t, n, w, h, bars=5):
    face(bm, [o + n * 0.04, o + t * w + n * 0.04, o + t * w + n * 0.04 + V((0, 0, h)), o + n * 0.04 + V((0, 0, h))], VOID)
    for i in range(bars):
        x = w * (i + 0.5) / bars
        p = o + t * x + n * 0.12
        d = t * (w / bars * 0.24)
        face(bm, [p - d, p + d, p + d + V((0, 0, h)), p - d + V((0, 0, h))], STONE)
    for z in (-0.12, h + 0.12):
        bar(bm, o + V((0, 0, z)) + n * 0.1 - t * 0.2, o + t * (w + 0.2) + V((0, 0, z)) + n * 0.1, 0.18, 0.24, LIGHT)


def gallery(bm, a, b, z, wall=5.0, half=2.4, rise=2.8, aisle=True, back_windows=False, pitch=3.0):
    """A gallery from a to b; its outer side is to the right of that direction. Colonnade and half-vault outside."""
    A, B = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    d = B - A
    L = d.length
    if L < 0.5:
        return
    u = d / L
    o = V((u.y, -u.x, 0))
    at = lambda s, v, h: A + u * s + o * v + V((0, 0, h))

    def slab(v0, v1, z0, z1, m):
        pts = [at(0, v0, z0), at(L, v0, z0), at(L, v1, z0), at(0, v1, z0)]
        loft(bm, [[p for p in pts], [p + V((0, 0, z1 - z0)) for p in pts]], m)
    slab(-half, -half + 0.7, z, z + wall, STONE)                                            # the back wall
    slab(-half - 0.2, half + 0.25, z + wall - 0.7, z + wall + 0.02, STONE)                  # the entablature over the pillars
    for h, dv in ((wall - 0.75, 0.35), (wall - 0.25, 0.5)):
        bar(bm, at(0, half + dv * 0.6, z + h), at(L, half + dv * 0.6, z + h), 0.25, 0.22, LIGHT)
    n = max(1, int(round(L / pitch)))
    for i in range(n + 1):
        s = L * i / n
        s = min(max(s, 0.25), L - 0.25)
        box_at(bm, at(s, half - 0.25, z), u, 0.52, 0.52, wall - 0.7, STONE)
        box_at(bm, at(s, half - 0.25, z + wall - 1.1), u, 0.75, 0.72, 0.4, LIGHT)
        if aisle:
            box_at(bm, at(s, half + 2.05, z), u, 0.42, 0.42, wall * 0.48, STONE)
            box_at(bm, at(s, half + 2.05, z + wall * 0.48), u, 0.62, 0.62, 0.2, LIGHT)
    if aisle:
        zlo, zhi = z + wall * 0.48 + 0.2, z + wall * 0.80
        S = [(half + 2.45, 0.0), (half + 2.15, 0.42), (half + 1.55, 0.72), (half + 0.8, 0.92), (half - 0.05, 1.0)]
        R = [[at(s, v, zlo + (zhi - zlo) * h) for v, h in S] for s in (0, L)]
        for i in range(len(S) - 1):
            face(bm, [R[0][i], R[0][i + 1], R[1][i + 1], R[1][i]], ROOF)
        face(bm, [at(0, half + 2.45, zlo - 0.35), at(L, half + 2.45, zlo - 0.35), R[1][0], R[0][0]], STONE)
        face(bm, [at(0, half + 2.45, zlo - 0.35), at(0, half - 0.05, zlo - 0.35), at(L, half - 0.05, zlo - 0.35), at(L, half + 2.45, zlo - 0.35)][::-1], VOID)
        for e, order in ((0, 1), (L, -1)):
            face(bm, ([at(e, half - 0.05, zlo - 0.35), at(e, half + 2.45, zlo - 0.35)] + [at(e, v, zlo + (zhi - zlo) * h) for v, h in S])[::order], STONE)
        m = int(L / 1.1)
        for k in range(m):
            s = L * (k + 0.5) / m
            for i in range(len(S) - 1):
                q = [at(s + e, S[j][0] * 1.0, zlo + (zhi - zlo) * S[j][1] + 0.07) for j, e in ((i, -0.2), (i + 1, -0.2), (i + 1, 0.2), (i, 0.2))]
                face(bm, q, ROOF)
    else:
        slab(half - 0.75, half - 0.45, z, z + wall - 0.7, STONE)
        for i in range(n):
            s = L * (i + 0.5) / n
            window(bm, at(s - 0.8, half - 0.45, z + wall * 0.22), u, o, 1.6, wall * 0.45)
    if back_windows:
        for i in range(n):
            s = L * (i + 0.5) / n
            window(bm, at(s - 0.8, -half, z + wall * 0.25), u, -o, 1.6, wall * 0.4, 4)
    vault(bm, (at(0, 0, 0).x, at(0, 0, 0).y), (at(L, 0, 0).x, at(L, 0, 0).y), half + 0.35, z + wall, rise)


def box_at(bm, p, u, lu, lv, h, m):
    v = V((-u.y, u.x, 0))
    q = [p + u * a * lu / 2 + v * b * lv / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top = [c + V((0, 0, h)) for c in q]
    for i in range(4):
        j = (i + 1) % 4
        face(bm, [q[i], q[j], top[j], top[i]], m)
    face(bm, top, m)


def pavilion(bm, cx, cy, z, half=3.6, wall=7.0, arm=7.5, rise=3.4, faces=((1, 0), (-1, 0), (0, 1), (0, -1))):
    """The cross-shaped entrance pavilion (gopura) and corner pavilion: two tiers of crossed vaults, a gable over every porch."""
    box(bm, cx - half, cy - half, cx + half, cy + half, z, z + wall + 1.8, STONE)
    for s in (-1, 1):
        vault(bm, (cx - half - 0.4, cy), (cx + half + 0.4, cy), half * 0.72, z + wall + 1.8, rise, ribs=0.9) if s > 0 else vault(bm, (cx, cy - half - 0.4), (cx, cy + half + 0.4), half * 0.72, z + wall + 1.8, rise, ribs=0.9)
    for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        pediment(bm, cx + nx * (half + 0.5), cy + ny * (half + 0.5), z + wall + 1.7, half * 1.55, rise * 1.35, nx, ny)
        for e in (-1, 1):
            spike(bm, cx + nx * half - ny * e * half, cy + ny * half + nx * e * half, z + wall + 1.8, 0.9, 1.6, nx, ny, STONE)
    for nx, ny in faces:
        tx, ty = -ny, nx
        w = half * 0.72
        xa, ya, xb, yb = cx + nx * half, cy + ny * half, cx + nx * arm, cy + ny * arm
        box(bm, min(xa, xb) - abs(tx) * w, min(ya, yb) - abs(ty) * w, max(xa, xb) + abs(tx) * w, max(ya, yb) + abs(ty) * w, z, z + wall * 0.82, STONE)
        vault(bm, (xa, ya), (xb + nx * 0.3, yb + ny * 0.3), w + 0.3, z + wall * 0.82, rise * 0.72, ribs=0.9)
        pediment(bm, xb + nx * 0.25, yb + ny * 0.25, z + wall * 0.78, w * 2.5, rise * 1.15, nx, ny)
        door(bm, xb, yb, z + 0.4, w * 0.95, wall * 0.6, nx, ny)
        for e in (-1, 1):                                                                  # porch pillars
            px, py = xb + nx * 1.7 + tx * e * w * 0.8, yb + ny * 1.7 + ty * e * w * 0.8
            box(bm, px - 0.28, py - 0.28, px + 0.28, py + 0.28, z, z + wall * 0.62, STONE)
            box(bm, px - 0.42, py - 0.42, px + 0.42, py + 0.42, z + wall * 0.62, z + wall * 0.68, LIGHT)
        vault(bm, (xb, yb), (xb + nx * 2.1, yb + ny * 2.1), w * 0.92, z + wall * 0.68, rise * 0.4, ribs=0.9, crest=False)
        pediment(bm, xb + nx * 2.1, yb + ny * 2.1, z + wall * 0.66, w * 2.1, rise * 0.85, nx, ny, LIGHT, 0.35)


def plinth(bm, x0, y0, x1, y1, z0, z1, out=1.6, tiers=1):
    """A moulded stone base: bands in and out, dark in the hollows."""
    H = (z1 - z0) / tiers
    for t in range(tiers):
        g = out * (tiers - 1 - t)
        a = z0 + H * t
        for f0, f1, e, m in ((0, .12, 1.0, PLINTH), (.12, .22, .65, STONE), (.22, .34, .85, PLINTH), (.34, .62, .25, PLINTH), (.62, .72, .8, STONE), (.72, .84, .45, PLINTH), (.84, 1.0, .9, STONE)):
            r = g + e
            hip(bm, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 + 2 * r, y1 - y0 + 2 * r, a + H * f0, a + H * f1, x1 - x0 + 2 * r, y1 - y0 + 2 * r, m)


def stairs(bm, x, y, nx, ny, z0, z1, w=4.0, run=None, m=PLINTH, cheeks=True):
    """A stair that climbs to (x, y) from outside; (nx, ny) points away from the building."""
    run = run or (z1 - z0) * 0.8
    n = max(4, int((z1 - z0) / 0.4))
    for i in range(n):
        d = run * (n - i) / n
        xa, ya, xb, yb = x - nx * 0.6, y - ny * 0.6, x + nx * d, y + ny * d
        box(bm, min(xa, xb) - abs(ny) * w / 2, min(ya, yb) - abs(nx) * w / 2, max(xa, xb) + abs(ny) * w / 2, max(ya, yb) + abs(nx) * w / 2,
            z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n, m if i % 2 else STONE)
    if cheeks:
        for e in (-1, 1):
            for k, (d, h) in enumerate(((run, .34), (run * .66, .67), (run * .33, 1.0))):
                cx, cy = x + nx * (d - run * .17) - ny * e * (w / 2 + 0.6), y + ny * (d - run * .17) + nx * e * (w / 2 + 0.6)
                box(bm, cx - 0.65 - abs(nx) * run * .1, cy - 0.65 - abs(ny) * run * .1, cx + 0.65 + abs(nx) * run * .1, cy + 0.65 + abs(ny) * run * .1, z0, z0 + (z1 - z0) * h + 0.25, STONE)


def library(bm, cx, cy, z, L=34.0, W=17.0, base=2.6, wall=5.6):
    """A library: a high nave with low side aisles, a porch of pillars and a stair at each end (long side east-west)."""
    plinth(bm, cx - L / 2, cy - W / 2, cx + L / 2, cy + W / 2, z, z + base, 1.2)
    z += base
    nl, nw = L * 0.5, W * 0.42
    box(bm, cx - nl / 2, cy - nw / 2, cx + nl / 2, cy + nw / 2, z, z + wall, STONE)
    vault(bm, (cx - nl / 2 - 0.5, cy), (cx + nl / 2 + 0.5, cy), nw / 2 + 0.4, z + wall, 2.9, ribs=0.9)
    for s in (-1, 1):
        y = cy + s * (nw / 2 + 1.2)
        box(bm, cx - nl / 2, min(y - 1.2, y + 1.2), cx + nl / 2, max(y - 1.2, y + 1.2), z, z + wall * 0.5, STONE)
        vault(bm, (cx - nl / 2, cy + s * (nw / 2 - 0.1)), (cx + nl / 2, cy + s * (nw / 2 - 0.1)), 2.6, z + wall * 0.5, 1.7, ribs=0.9, crest=False)
        for i in range(4):
            window(bm, V((cx - nl / 2 + 1.2 + i * nl / 4, cy + s * (nw / 2 + 2.4), z + wall * 0.14)), V((1, 0, 0)), V((0, s, 0)), nl / 4 - 2.0, wall * 0.26, 3)
    for s in (-1, 1):
        xa = cx + s * nl / 2
        box(bm, min(xa, xa + s * 3.5), cy - nw * 0.38, max(xa, xa + s * 3.5), cy + nw * 0.38, z, z + wall * 0.75, STONE)
        vault(bm, (xa, cy), (xa + s * 3.9, cy), nw * 0.42, z + wall * 0.75, 2.2, ribs=0.9)
        pediment(bm, xa + s * 3.55, cy, z + wall * 0.7, nw * 0.95, 3.6, s, 0)
        pediment(bm, xa + s * 0.5, cy, z + wall + 0.1, nw * 1.0, 3.8, s, 0)
        door(bm, xa + s * 3.5, cy, z + 0.2, 2.0, wall * 0.5, s, 0)
        for ex in (4.4, 6.6):
            for ey in (-2.6, 2.6):
                x = xa + s * ex
                box(bm, x - 0.26, cy + ey - 0.26, x + 0.26, cy + ey + 0.26, z, z + wall * 0.6, LIGHT)
        box(bm, min(xa + s * 3.6, xa + s * 7.0), cy - 3.1, max(xa + s * 3.6, xa + s * 7.0), cy + 3.1, z + wall * 0.6, z + wall * 0.6 + 0.55, STONE)
        stairs(bm, cx + s * (L / 2 + 1.0), cy, s, 0, z - base, z, 3.4)


# ---------------------------------------------------------------- causeway, palms, ponds
def naga_head(bm, x, y, z, nx, ny, s=1.0):
    n = V((nx, ny, 0)).normalized()
    t = V((-n.y, n.x, 0))
    o = V((x, y, z))
    pts = [(-0.25, -0.4), (-0.55, 0.4), (-1.25, 0.9), (-1.0, 1.35), (-1.15, 1.9), (-0.62, 1.8), (-0.4, 2.4), (0, 2.75), (0.4, 2.4), (0.62, 1.8), (1.15, 1.9), (1.0, 1.35), (1.25, 0.9), (0.55, 0.4), (0.25, -0.4)]
    F = [o + t * a * s + V((0, 0, b * s)) + n * 0.25 * s for a, b in pts]
    B = [p - n * 0.5 * s for p in F]
    face(bm, F, STONE)
    face(bm, B[::-1], STONE)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        face(bm, [F[j], F[i], B[i], B[j]], PLINTH)


def rail(bm, a, b, z, head_a=True, head_b=True):
    """The naga balustrade: a thick round body on short moulded posts, a fan of heads at each end."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    d = b - a
    L = d.length
    u = d / L
    prism(bm, a + V((0, 0, z + 0.78)), b + V((0, 0, z + 0.78)), 0.24, n=6, mat=PLINTH, cap=True)
    n = max(1, int(L / 3.0))
    for i in range(n + 1):
        p = a + u * (L * i / n)
        box_at(bm, p + V((0, 0, z)), u, 0.5, 0.5, 0.2, STONE)
        box_at(bm, p + V((0, 0, z + 0.2)), u, 0.28, 0.28, 0.4, STONE)
    if head_a:
        naga_head(bm, a.x, a.y, z + 0.4, -u.x, -u.y, 0.75)
    if head_b:
        naga_head(bm, b.x, b.y, z + 0.4, u.x, u.y, 0.75)


def palm(bm, x, y, h, z=0.0):
    """A sugar palm: a thin bare trunk, a round head of stiff fan leaves, dead brown ones hanging under it. One joined mesh."""
    lean = V((rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), 0))
    rings = [[bm.verts.new(V((x, y, z)) + lean * f + pol(r, 360 * i / 7, zz)) for i in range(7)] for f, r, zz in ((0, 0.42, -0.3), (0.35, 0.27, h * 0.5), (1.0, 0.24, h - 0.4))]
    top = V((x, y, z + h)) + lean
    tv = bm.verts.new(top)
    for A, B in zip(rings, rings[1:]):
        for i in range(7):
            f = bm.faces.new((A[i], A[(i + 1) % 7], B[(i + 1) % 7], B[i]))
            f.material_index = TRUNK
    for i in range(7):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 7], tv)).material_index = TRUNK
    R = min(4.0, 2.7 + h * 0.06)
    n, dead = (46, 8) if h > 22 else (34, 6)                                   # the two tall ones stand close to the first view
    for i in range(n + dead):
        if i < n:                                                             # spread evenly over a ball, so the head reads round
            sz = -0.55 + 1.55 * (i + 0.5) / n
            el = math.asin(max(-1.0, min(1.0, sz)))
        else:
            el = math.radians(rnd.uniform(-75, -50))
        az = i * 2.39996 + rnd.uniform(-.15, .15)
        d = V((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        side = d.cross(V((0, 0, 1))).normalized()
        c = top + d * R * 0.48
        m = DRY if i >= n else (FROND if i % 3 == 0 else FROND2)
        cv = bm.verts.new(c)
        bm.faces.new((tv, cv, bm.verts.new(top + side * 0.14))).material_index = m
        rim = []
        for k in range(9):
            a = math.radians(-112 + 28 * k)
            rr = R * (0.70 if k % 2 == 0 else 0.34)
            rim.append(bm.verts.new(c + d * math.cos(a) * rr + side * math.sin(a) * rr - V((0, 0, 0.20 * rr * abs(math.sin(a))))))
        for p, q in zip(rim, rim[1:]):
            bm.faces.new((cv, p, q)).material_index = m


def inside(p, x, y):
    c = False
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            c = not c
    return c


def forest(osm):
    """The woods the photos and the satellite view show: inside the wall (not on the lawns) and all round the moat.
    The tree places are made up; only the areas are taken from the map."""
    r = random.Random(29)
    polys = [a["p"] for a in osm["areas"] if a["k"] in ("grass", "residential", "commercial", "plaza", "pier")] + [w["p"] for w in osm["water"]]
    boxes = [(min(x for x, y in p), min(y for x, y in p), max(x for x, y in p), max(y for x, y in p), p) for p in polys]
    busy = set()
    for road in osm["roads"]:
        for (ax, ay), (bx, by) in zip(road["p"], road["p"][1:]):
            n = int(math.hypot(bx - ax, by - ay) / 3) + 1
            for i in range(n + 1):
                x, y = ax + (bx - ax) * i / n, ay + (by - ay) * i / n
                if road["k"] not in ("footway", "path", "track") or abs(x) > 850 or abs(y) > 700:
                    busy.add((int(x // 7), int(y // 7)))
    out = []

    def sow(step, want):
        y = -1550.0
        while y < 1550:
            x = -1600.0
            while x < 1550:
                px, py = x + r.uniform(-.4, .4) * step, y + r.uniform(-.4, .4) * step
                x += step
                if not want(px, py) or (int(px // 7), int(py // 7)) in busy:
                    continue
                if any(a <= px <= c and b <= py <= d and inside(p, px, py) for a, b, c, d, p in boxes):
                    continue
                k = r.choices((0, 1, 2), (5, 4, 2))[0]
                out.append((px, py, 0.0, r.uniform(0.85, 1.6), k, r.uniform(0, 6.3)))
            y += step

    def island(x, y):
        if not (-540 < x < 462 and -390 < y < 392):
            return False
        if -215 < x < 150 and -140 < y < 140:                         # the temple and its lawns
            return False
        if x <= -215 and abs(y - 3) < 105 + 25 * math.sin(x * 0.03):   # the open ground along the causeway
            return False
        return not (x > 150 and abs(y) < 14)                           # the way to the east gate
    outer = lambda x, y: (x < -835 or x > 735 or abs(y) > 690) and math.hypot(x, y) < 1500 and not (x < -800 and abs(y - 5) < 45)
    sow(10.5, island)
    sow(15.0, outer)
    return out


def weathered(name, bm, mats, bearing=0.0, at=(0.0, 0.0), z=0.0):
    """Dark rain streaks, warm and pale patches over the sandstone, then the kit's done()."""
    from mathutils import noise
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])                  # vaults and slabs are lofted either way round
    for f in bm.faces:
        if f.material_index not in (STONE, LIGHT, PLINTH, ROOF):
            continue
        c = f.calc_center_median()
        streak = noise.noise(V((c.x * 0.55, c.y * 0.55, c.z * 0.09))) + 0.45 * noise.noise(c * 1.7)
        patch = noise.noise(c * 0.13 + V((7.0, 3.0, 1.0)))
        if streak > 0.28:
            f.material_index = STAIN
        elif patch > 0.32 and f.material_index != ROOF:
            f.material_index = WARM
        elif patch < -0.36 and f.material_index != ROOF:
            f.material_index = PALE
    return kit_done(name, bm, mats, bearing, at, z)


def build(mp):
    pale = (0.62, 0.70, 1.0)
    M = [mat("aw_stone", (0.265, 0.168, 0.088), 0.95), mat("aw_light", (0.395, 0.262, 0.132), 0.95), mat("aw_roof", (0.062, 0.046, 0.038), 0.95),
         mat("aw_plinth", (0.082, 0.065, 0.050), 0.95), mat("aw_void", (0.010, 0.008, 0.007), 0.9), mat("aw_laterite", (0.20, 0.105, 0.060), 0.95),
         mat("aw_paving", (0.235, 0.195, 0.145), 0.95), mat("aw_lilypad", (0.050, 0.092, 0.022), 0.7), mat("aw_lotus", (0.55, 0.09, 0.14), 0.7),
         mat("aw_palmtrunk", (0.100, 0.075, 0.055), 0.95), mat("aw_frond", (0.090, 0.180, 0.040), 0.8), mat("aw_frondlight", (0.170, 0.280, 0.070), 0.8),
         mat("aw_frond_dry", (0.23, 0.15, 0.065), 0.9), mat("aw_wood", (0.15, 0.085, 0.040), 0.9),
         mat("aw_stain", (0.060, 0.048, 0.040), 0.95), mat("aw_warm", (0.300, 0.170, 0.075), 0.95), mat("aw_pale", (0.340, 0.285, 0.205), 0.95), mat("aw_earth", (0.27, 0.115, 0.045), 0.95)]
    done = weathered
    cos, sin = math.cos(math.radians(-TURN)), math.sin(math.radians(-TURN))
    world = lambda x, y: (AT[0] + x * cos - y * sin, AT[1] + x * sin + y * cos)

    # ================= third enclosure (the outer gallery, 215 by 187 m)
    t = bmesh.new()
    X0, X1, Y = -120.0, 95.0, 93.5
    plinth(t, X0, -Y, X1, Y, 0.0, 4.4, 1.2, 2)
    z = 4.4
    gx0, gx1, gy = -114.0, 89.0, 87.0
    mx = -12.0
    # the colonnade runs counter-clockwise, so the right-hand side is outside
    for a, b in (((gx0 + 6, -gy), (mx - 7, -gy)), ((mx + 7, -gy), (gx1 - 6, -gy)), ((gx1, -gy + 6), (gx1, -7)), ((gx1, 7), (gx1, gy - 6)),
                 ((gx1 - 6, gy), (mx + 7, gy)), ((mx - 7, gy), (gx0 + 6, gy)), ((gx0, gy - 6), (gx0, 30)), ((gx0, -30), (gx0, -gy + 6))):
        gallery(t, a, b, z, 5.2, 2.3, 2.9)
    for y0, y1 in ((9.0, 23.0), (-23.0, -9.0)):                                              # the west front steps up between its three doors
        gallery(t, (gx0, y1), (gx0, y0), z, 6.0, 2.5, 3.0)
    for cx, cy in ((gx0, -gy), (gx1, -gy), (gx1, gy), (gx0, gy)):
        pavilion(t, cx, cy, z, 4.2, 6.6, 8.0, 3.4)
        for nx, ny in ((math.copysign(1, cx - mx), 0), (0, math.copysign(1, cy))):
            stairs(t, cx + nx * 9.6, cy + ny * 9.6, nx, ny, 0, 4.4, 3.2)
    pavilion(t, gx0 - 0.5, 0.0, z, 5.0, 8.6, 9.5, 4.2)                                       # the west gopura, three doors
    stump_z = z + 8.6 + 1.8 + 4.2
    stairs(t, gx0 - 11.5, 0, -1, 0, 1.4, 4.4, 5.0)
    for y in (-26.5, 26.5):
        pavilion(t, gx0, y, z, 3.6, 7.0, 7.4, 3.4)
        stairs(t, gx0 - 9.4, y, -1, 0, 0, 4.4, 4.0)
    for cx, cy, nx, ny in ((gx1, 0, 1, 0), (mx, -gy, 0, -1), (mx, gy, 0, 1)):
        pavilion(t, cx, cy, z, 4.6, 7.2, 9.0, 3.8)
        stairs(t, cx + nx * 11.2, cy + ny * 11.2, nx, ny, 0, 4.4, 4.5)
    done("aw_gallery3", t, M, TURN, AT)

    # ================= the cross-shaped cloister (Preah Poan) and the four libraries inside
    c = bmesh.new()
    for y in (-22.0, 0.0, 22.0):
        gallery(c, (-109.0, y), (-66.0, y), z, 5.6, 2.0, 2.4, False)
    for x in (-108.0, -87.0):
        gallery(c, (x, -22.0), (x, 22.0), z, 5.6, 2.0, 2.4, False)
    pavilion(c, -87.0, 0.0, z, 3.4, 7.0, 6.0, 3.0, ((-1, 0), (1, 0)))
    for s in (-1, 1):
        library(c, -89.0, s * 66.0, z, 30.0, 15.0, 2.2, 5.0)
    stairs(c, -66.0, 0.0, -1, 0, z, 12.0, 6.0, 9.0)
    for y in (-22.0, 22.0):
        stairs(c, -67.0, y, -1, 0, z, 12.0, 3.5, 8.0)
    done("aw_cloister", c, M, TURN, AT)

    # ================= second enclosure (115 by 100 m)
    s2 = bmesh.new()
    x0, x1, y1 = -65.0, 50.0, 47.5
    plinth(s2, x0 - 2.5, -y1 - 2.5, x1 + 2.5, y1 + 2.5, z - 0.2, 12.0, 1.3, 2)
    for a, b in (((x0, -y1), (x1, -y1)), ((x1, -y1), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, -y1))):
        k = 4.9 / math.hypot(b[0] - a[0], b[1] - a[1])
        gallery(s2, (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k), (b[0] - (b[0] - a[0]) * k, b[1] - (b[1] - a[1]) * k), 12.0, 5.4, 2.3, 2.7, False, True)
    for cx, cy in ((x0, -y1), (x1, -y1), (x1, y1), (x0, y1)):
        stump(s2, cx, cy, 12.0, rnd.uniform(29.5, 32.0), 5.2)
    pavilion(s2, x0, 0.0, 12.0, 4.4, 7.4, 8.6, 3.6)
    for y in (-24.0, 24.0):
        pavilion(s2, x0, y, 12.0, 2.8, 6.0, 5.6, 2.8, ((-1, 0), (1, 0)))
    for cx, cy, nx, ny in ((x1, 0, 1, 0), (-7.5, -y1, 0, -1), (-7.5, y1, 0, 1)):
        pavilion(s2, cx, cy, 12.0, 3.8, 6.6, 7.6, 3.2)
        stairs(s2, cx + nx * 10.0, cy + ny * 10.0, nx, ny, z, 12.0, 4.0)
    for s in (-1, 1):
        library(s2, -49.0, s * 16.0, 12.0, 15.0, 8.0, 1.4, 3.4)
    done("aw_gallery2", s2, M, TURN, AT)

    # ================= the Bakan: the stepped top level and its five towers
    b = bmesh.new()
    plinth(b, -29.0, -29.0, 29.0, 29.0, 12.0, 23.0, 1.5, 3)
    for k in (-25.0, 0.0, 25.0):
        for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            stairs(b, nx * 30.2 + abs(ny) * k, ny * 30.2 + abs(nx) * k, nx, ny, 12.0, 23.0, 2.6 if k else 3.4, 6.5)
    for a, e in (((-20, -25), (20, -25)), ((25, -20), (25, 20)), ((20, 25), (-20, 25)), ((-25, 20), (-25, -20))):
        gallery(b, a, e, 23.0, 4.6, 2.1, 2.5, False, True)
    for cx, cy in ((-25.0, 0.0), (25.0, 0.0), (0.0, -25.0), (0.0, 25.0)):
        pavilion(b, cx, cy, 23.0, 3.2, 5.8, 6.0, 3.0)
    for a, e in (((-23, 0), (-9, 0)), ((9, 0), (23, 0)), ((0, -23), (0, -9)), ((0, 9), (0, 23))):       # the axial galleries to the shrine
        gallery(b, a, e, 23.0, 4.6, 1.8, 2.4, False)
    done("aw_bakan", b, M, TURN, AT)
    tw = bmesh.new()
    for cx in (-25.0, 25.0):
        for cy in (-25.0, 25.0):
            bud(tw, cx, cy, 23.0, 51.5, 5.3, 0.2, 8)
    done("aw_towers", tw, M, TURN, AT)
    ct = bmesh.new()
    plinth(ct, -8.5, -8.5, 8.5, 8.5, 23.0, 27.0, 0.6)
    bud(ct, 0.0, 0.0, 27.0, 65.0, 6.9, 0.19, 9)
    done("aw_central_tower", ct, M, TURN, AT)

    # ================= terrace of honour, causeway, naga balustrades
    w = bmesh.new()
    T = 2.6
    for x0_, y0_, x1_, y1_ in ((-172.0, -6.0, -133.0, 6.0), (-158.0, -17.0, -147.0, 17.0)):
        plinth(w, x0_, y0_, x1_, y1_, 0.0, T, 0.3)
        box(w, x0_, y0_, x1_, y1_, T, T + 0.05, PAVE)
    box(w, -133.0, -7.0, -121.0, 7.0, 0.0, 2.4, STONE)
    box(w, -133.0, -3.0, -126.0, 3.0, 2.4, 3.2, PAVE)
    stairs(w, -172.3, 0, -1, 0, 1.4, T, 7.0, 2.4, STONE)
    for s in (-1, 1):
        stairs(w, -152.5, s * 17.3, 0, s, 0, T, 5.0)
        rail(w, (-171.5, s * 5.6), (-158.5, s * 5.6), T)
        rail(w, (-146.5, s * 5.6), (-134.0, s * 5.6), T, False, False)
        rail(w, (-157.6, s * 6.5), (-157.6, s * 16.4), T, False)
        rail(w, (-147.4, s * 6.5), (-147.4, s * 16.4), T, False)
        for x in (-177.0, -130.0):                                                             # guardian lions
            box(w, x - 0.9, s * 7.6 - 0.7, x + 0.9, s * 7.6 + 0.7, 0, 1.4, PLINTH)
            box(w, x - 0.35, s * 7.6 - 0.55, x + 0.65, s * 7.6 + 0.55, 1.4, 2.5, STONE)
            box(w, x - 0.8, s * 7.6 - 0.45, x - 0.15, s * 7.6 + 0.45, 2.2, 3.2, STONE)
    XW = -551.0                                                                                # the outer west gopura stands here
    yc = lambda x: 0.0
    CAUSE = 1.4
    box(w, XW + 8.0, -4.8, -173.0, 4.8, -0.3, CAUSE, STONE)
    box(w, XW + 8.0, -3.9, -173.0, 3.9, CAUSE, CAUSE + 0.04, PAVE)
    box(w, -790.0, -4.6, XW - 8.0, 4.6, -0.8, CAUSE, STONE)
    box(w, -790.0, -3.9, XW - 8.0, 3.9, CAUSE, CAUSE + 0.04, PAVE)
    for h in (0.35, 0.95):
        box(w, XW + 8.0, -5.1, -173.0, 5.1, h, h + 0.18, PLINTH)
        box(w, -790.0, -4.9, XW - 8.0, 4.9, h, h + 0.18, PLINTH)
    gaps = (-232.0, -300.0, -376.0, -440.0, -500.0)
    edges = [XW + 10.0] + [g + d for g in sorted(gaps) for d in (-3.0, 3.0)] + [-178.0]
    for s in (-1, 1):
        for a, e in zip(edges[0::2], edges[1::2]):
            rail(w, (a, s * 4.4), (e, s * 4.4), CAUSE)
        rail(w, (-786.0, s * 4.2), (XW - 12.0, s * 4.2), CAUSE)
        for g in gaps:
            stairs(w, g, s * 4.9, 0, s, 0, CAUSE, 4.6, 2.4, STONE)
    for x in range(-778, -565, 9):                                                            # the causeway's piers in the moat
        for s in (-1, 1):
            box(w, x - 0.9, s * 4.6 - 0.5, x + 0.9, s * 4.6 + 0.5, -0.6, 1.0, PLINTH)
    done("aw_causeway", w, M, TURN, AT)

    # ================= the four outer libraries
    lb = bmesh.new()
    for s in (-1, 1):
        library(lb, -370.0, s * 31.5, 0.0, 36.0, 19.0, 3.0, 5.6)
    done("aw_libraries", lb, M, TURN, AT)

    # ================= outer wall, the western gopura (235 m wide) and the three smaller gates
    o = bmesh.new()
    XE, YW = 473.0, 401.0
    for a, e in (((XW, -YW), (XW, -118)), ((XW, 118), (XW, YW)), ((XW, YW), (-8, YW)), ((8, YW), (XE, YW)), ((XE, YW), (XE, 14)), ((XE, -14), (XE, -YW)), ((XE, -YW), (8, -YW)), ((-8, -YW), (XW, -YW))):
        x0_, x1_ = sorted((a[0], e[0]))
        y0_, y1_ = sorted((a[1], e[1]))
        box(o, x0_ - 0.6, y0_ - 0.6, x1_ + 0.6, y1_ + 0.6, -0.2, 4.0, LATER)
        box(o, x0_ - 0.85, y0_ - 0.85, x1_ + 0.85, y1_ + 0.85, 4.0, 4.5, PLINTH)
    plinth(o, XW - 5, -112, XW + 5, 112, 0.0, 1.9, 0.8)
    for a, e in (((XW, 108), (XW, 38)), ((XW, -38), (XW, -108)), ((XW, 23), (XW, 6)), ((XW, -6), (XW, -23))):
        gallery(o, a, e, 1.9, 4.4, 2.2, 2.4, abs(a[1]) > 30 or abs(e[1]) > 30)
    for y, top in ((0.0, 22.0), (28.0, 18.5), (-28.0, 17.0)):
        pavilion(o, XW, y, 1.9, 4.2, 6.0, 7.6, 3.0, ((-1, 0), (1, 0)))
        stump(o, XW, y, 9.0, top, 5.0, 3)
        for s in (-1, 1):
            stairs(o, XW + s * 9.6, y, s, 0, 0.0 if y else CAUSE - 0.2, 1.9, 4.0, 2.0, STONE)
    for y in (-111.0, 111.0):
        pavilion(o, XW, y, 1.9, 4.0, 6.4, 7.0, 3.2, ((-1, 0), (1, 0), (0, math.copysign(1, y))))
    for cx, cy, f in ((XE, 0.0, ((1, 0), (-1, 0), (0, 1), (0, -1))), (0.0, YW, ((0, 1), (0, -1), (1, 0), (-1, 0))), (0.0, -YW, ((0, 1), (0, -1), (1, 0), (-1, 0)))):
        plinth(o, cx - 8, cy - 8, cx + 8, cy + 8, 0.0, 1.2, 0.5)
        pavilion(o, cx, cy, 1.2, 4.4, 5.6, 11.0, 3.0, f)
    done("aw_wall", o, M, TURN, AT)

    # ================= the stepped stone banks of the moat (mapped edges)
    mb = bmesh.new()

    def bank(x0_, y0_, x1_, y1_, into, z1):
        """A thin stepped kerb along one edge of the moat; into = +1 when the water lies at larger x or y."""
        if abs(y1_ - y0_) < 0.1:
            box(mb, min(x0_, x1_), y0_ - (1.4 if into > 0 else 0), max(x0_, x1_), y0_ + (0 if into > 0 else 1.4), -0.4, z1, LATER)
            box(mb, min(x0_, x1_), y0_ - (0 if into > 0 else 1.1), max(x0_, x1_), y0_ + (1.1 if into > 0 else 0), -0.4, z1 * 0.45, PLINTH)
        else:
            box(mb, x0_ - (1.4 if into > 0 else 0), min(y0_, y1_), x0_ + (0 if into > 0 else 1.4), max(y0_, y1_), -0.4, z1, LATER)
            box(mb, x0_ - (0 if into > 0 else 1.1), min(y0_, y1_), x0_ + (1.1 if into > 0 else 0), max(y0_, y1_), -0.4, z1 * 0.45, PLINTH)

    osm = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "map", "osm.json")))
    for wt in osm["water"]:
        if wt["k"] != "moat":
            continue
        p = wt["p"]
        for a, e in zip(p, p[1:] + p[:1]):
            d = V((e[0] - a[0], e[1] - a[1], 0))
            if d.length < 6:
                continue
            u = d.normalized()
            n = V((-u.y, u.x, 0))
            mid = V(((a[0] + e[0]) / 2, (a[1] + e[1]) / 2, 0))
            wet = lambda q: sum(1 for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]) if (ay > q.y) != (by > q.y) and q.x < ax + (bx - ax) * (q.y - ay) / (by - ay)) % 2 == 1
            if not wet(mid + n * 2):
                n = -n
            if -840 < mid.x < -540 and abs(mid.y - 6) < 14:                                  # the causeway's own edge
                continue
            for k, (off, wd, h, m) in enumerate(((-0.7, 1.4, 0.75, LATER), (0.55, 1.1, 0.35, PLINTH))):
                q = [V((a[0], a[1], -0.4)) + n * (off - wd / 2), V((e[0], e[1], -0.4)) + n * (off - wd / 2),
                     V((e[0], e[1], -0.4)) + n * (off + wd / 2), V((a[0], a[1], -0.4)) + n * (off + wd / 2)]
                loft(mb, [q, [v + V((0, 0, h + 0.4)) for v in q]], m)
    done("aw_moat_banks", mb, M)

    # ================= water lilies and lotus on the two ponds
    pads = bmesh.new()
    for wt in osm["water"]:
        if wt["k"] != "reservoir":
            continue
        xs, ys = [q[0] for q in wt["p"]], [q[1] for q in wt["p"]]
        north = sum(ys) > 0
        for i in range(12000 if north else 5000):
            x = rnd.uniform(min(xs) + 1.5, max(xs) - 1.5)
            y = rnd.uniform(min(ys) + 1.5, max(ys) - 1.5)
            u = (x - min(xs)) / (max(xs) - min(xs))
            if u < 0.30 + 0.10 * math.sin(y * 0.21) and (u < 0.22 or rnd.random() < 0.9):     # open water at the near end keeps the mirror
                continue
            if math.sin(x * 0.17) * math.sin(y * 0.23) > 0.45:
                continue
            r, a = rnd.uniform(0.28, 0.52), rnd.uniform(0, 6.3)
            face(pads, [V((x + r * math.cos(a + k * 0.785), y + r * math.sin(a + k * 0.785), 0.09 + rnd.random() * 0.02)) for k in range(8)], (PAD, PAD, PAD, DRY, DRY, EARTH, FROND2)[rnd.randrange(7)])
            if rnd.random() < 0.018:
                spike(pads, x, y, 0.08, 0.08, 0.22, math.cos(a), math.sin(a), FLOWER)
        if north:
            x = min(xs)
            face(pads, [V((x - 8, min(ys) - 2, 0.12)), V((x + 0.5, min(ys) - 2, 0.12)), V((x + 1.8, (min(ys) + max(ys)) / 2, 0.12)), V((x + 0.5, max(ys) + 2, 0.12)), V((x - 8, max(ys) + 2, 0.12))], EARTH)
        for a, e in zip(wt["p"], wt["p"][1:] + wt["p"][:1]):
            if north and a[0] < min(xs) + 3 and e[0] < min(xs) + 3:              # the near bank is bare earth
                continue
            bar(pads, (a[0], a[1], 0.15), (e[0], e[1], 0.15), 1.2, 0.5, LATER)
    done("aw_lilies", pads, M)

    # ================= sugar palms, where the photos show them
    pm = bmesh.new()
    spots = [(-194, 78, 27), (-205, 17, 26), (-140, 45, 10), (-137, 31, 9), (-139, -36, 11), (-141, -50, 10), (-143, 66, 11), (-140, -72, 9),
             (-190, 22, 9), (-200, -24, 10), (-215, 27, 11), (-225, -21, 9), (-148, 104, 14), (-158, -108, 13), (-212, 90, 12), (-224, 101, 15),
             (-215, -92, 13), (-230, -101, 12), (-300, 93, 16), (-262, 100, 12), (-285, -95, 14), (-330, -62, 17), (-340, 66, 15), (-318, 22, 10),
             (-405, -58, 13), (-420, 52, 12), (-455, -30, 14), (-470, 40, 11), (-505, -46, 15), (-520, 24, 12), (118, 40, 13), (124, -52, 15), (60, 112, 12), (20, -118, 14)]
    stood = []

    def stand(x, y, h):
        if all(math.hypot(x - a, y - b) > 8.0 for a, b in stood):
            stood.append((x, y))
            palm(pm, x, y, h)
    for x, y, h in spots:
        stand(x + rnd.uniform(-2, 2), y + rnd.uniform(-2, 2), h + rnd.uniform(-1, 1))
    for i in range(70):                                                                        # loose groves toward the wall
        x = rnd.uniform(-520, -230)
        y = rnd.choice((-1, 1)) * rnd.uniform(105, 170)
        stand(x, y, rnd.uniform(9, 20))
    done("aw_palms", pm, M, TURN, AT)

    mp.extra_trees = forest(osm)

    # ================= visitors on the causeway and the terrace
    for a, e, z_, n in (((-548, 0), (-176, 0), CAUSE + 0.04, 70), ((-780, 0), (-562, 0), CAUSE + 0.04, 28), ((-170, 0), (-136, 0), T + 0.05, 10)):
        pf.walk([(*world(*a), z_), (*world(*e), z_)], n, 5.0)
    return {"height": 65.0}


# plan sizes the model is built to, reported for `pf verify`
MEASURES = {"gallery_ew": 215.0, "gallery_ns": 187.0, "second_ew": 120.0, "second_ns": 100.0, "bakan": 58.0, "causeway": 370.0,
            "wall_ew": 1024.0, "wall_ns": 802.0, "wall_h": 4.5}
