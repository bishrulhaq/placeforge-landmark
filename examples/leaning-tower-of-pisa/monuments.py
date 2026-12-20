"""Geometry helpers and the three monuments of the Piazza dei Miracoli besides the tower: the Cathedral (Duomo), the
Baptistery and the Camposanto, plus the crenellated city wall. Everything is plain faces (no shader tricks) so the
Blender stills and the Three.js page show the same arches, galleries and bands.

Plan figures come from the OpenStreetMap building:part outlines in map/osm.json (the Duomo's nave, transept, apse and
dome ring; the Baptistery's rings; the Camposanto outline); heights from the mapped `height` tags and the published
figures in RESEARCH.md. East is +x, north is +y, the facade of the Duomo looks west."""
import math, json, os
import bmesh
from mathutils import Vector
import pf_core as pf


def lin(r, g, b):
    return tuple((c / 255.0) ** 2.2 for c in (r, g, b))


# ---------------------------------------------------------------- materials
MAT_DEFS = [
    ("white", lin(229, 222, 206), 0.62, 0.0),      # San Giuliano white marble
    ("grey", lin(170, 168, 162), 0.66, 0.0),       # grey marble bands
    ("warm", lin(206, 190, 160), 0.7, 0.0),        # weathered marble, cornices
    ("dark", lin(122, 116, 106), 0.9, 0.0),           # recess of a blind arch
    ("deep", lin(98, 92, 84), 0.9, 0.0),           # open gallery, deep shadow
    ("lead", lin(134, 137, 138), 0.5, 0.1),       # lead roofs (nave, transept, apses, dome)
    ("tile", lin(168, 76, 46), 0.74, 0.0),         # red terracotta (Baptistery dome, west side)
    ("tile2", lin(146, 64, 40), 0.76, 0.0),        # the alternate gore of the dome
    ("slate", lin(98, 101, 105), 0.62, 0.05),      # Camposanto roof (lead over timber)
    ("brick", lin(170, 96, 68), 0.85, 0.0),        # brick (Camposanto end wing, chapel)
    ("wall_lo", lin(146, 128, 104), 0.9, 0.0),     # city wall, lower courses (grey San Giuliano / panchina)
    ("wall_hi", lin(178, 140, 108), 0.9, 0.0),     # city wall, upper courses (pink Asciano breccia)
    ("bronze", lin(70, 52, 34), 0.5, 0.5),         # doors
    ("gold", lin(214, 176, 74), 0.4, 0.6),         # crosses, the ball on the dome
    ("paving", lin(206, 198, 180), 0.8, 0.0),      # marble apron
    ("steps", lin(216, 210, 198), 0.75, 0.0),      # Baptistery steps
    ("sand", lin(196, 178, 140), 0.85, 0.0),       # Cappella dome stone
]
NAMES = [m[0] for m in MAT_DEFS]
MI = {n: i for i, n in enumerate(NAMES)}
_mats = []


def mats():
    if not _mats:
        for n, c, r, m in MAT_DEFS:
            _mats.append(pf.simple_mat("pisa_" + n, c, r, m))
    return _mats


# ---------------------------------------------------------------- faces
def fc(bm, pts, mat, out=None, up=False):
    try:
        f = bm.faces.new([bm.verts.new(p) for p in pts])
    except ValueError:
        return None
    f.material_index = MI[mat] if isinstance(mat, str) else mat
    f.normal_update()
    if up and f.normal.z < 0:
        f.normal_flip()
    elif out is not None:
        c = f.calc_center_median()
        o = out if len(out) == 3 else (out[0], out[1], 0.0)
        if f.normal.x * o[0] + f.normal.y * o[1] + f.normal.z * o[2] < 0:
            f.normal_flip()
    return f


def box3(bm, x0, x1, y0, y1, z0, z1, mat, bottom=False):
    fc(bm, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], mat, out=(0, -1, 0))
    fc(bm, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], mat, out=(1, 0, 0))
    fc(bm, [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], mat, out=(0, 1, 0))
    fc(bm, [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], mat, out=(-1, 0, 0))
    fc(bm, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat, up=True)
    if bottom:
        fc(bm, [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], mat, out=(0, 0, -1))


def prism(bm, x, y, r, z0, z1, seg, mat, caps=True, rot=0.0):
    ring = [(x + r * math.cos(rot + 2 * math.pi * i / seg), y + r * math.sin(rot + 2 * math.pi * i / seg)) for i in range(seg)]
    for i in range(seg):
        a, b = ring[i], ring[(i + 1) % seg]
        fc(bm, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], mat, out=((a[0] + b[0]) / 2 - x, (a[1] + b[1]) / 2 - y))
    if caps:
        fc(bm, [(p[0], p[1], z1) for p in ring], mat, up=True)


def band_wall(bm, a, b, z0, z1, mw, mg, course=0.52, off=0.0, first_grey=False):
    """A wall between a and b (2D, counter-clockwise outline: outward is to the right) in alternating white and grey courses."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 0.05:
        return
    tx, ty = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = ty, -tx
    n = max(1, int(round((z1 - z0) / course)))
    for i in range(n):
        za, zb = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        m = mg if (i % 2 == (0 if first_grey else 1)) else mw
        ax, ay, bx, by = a[0] + nx * off, a[1] + ny * off, b[0] + nx * off, b[1] + ny * off
        fc(bm, [(ax, ay, za), (bx, by, za), (bx, by, zb), (ax, ay, zb)], m, out=(nx, ny))


def arch_overlay(bm, a, b, u, w, z_sill, z_spr, mat_panel, mat_ring, off=0.07, ring=0.2, seg=6, mat_col=None):
    """A blind arch on the wall a->b centred u metres along it: dark recess polygon with a light archivolt round it."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    tx, ty = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = ty, -tx
    P = lambda uu, z, o: (a[0] + tx * uu + nx * o, a[1] + ty * uu + ny * o, z)
    r = w / 2
    pts = [P(u - r, z_sill, off), P(u + r, z_sill, off)]
    for k in range(seg + 1):
        th = math.pi * k / seg
        pts.append(P(u + r * math.cos(th), z_spr + r * math.sin(th), off))
    fc(bm, pts, mat_panel, out=(nx, ny))
    if ring > 0:
        for k in range(seg):
            t0, t1 = math.pi * k / seg, math.pi * (k + 1) / seg
            fc(bm, [P(u + r * math.cos(t0), z_spr + r * math.sin(t0), off + 0.03), P(u + (r + ring) * math.cos(t0), z_spr + (r + ring) * math.sin(t0), off + 0.03),
                    P(u + (r + ring) * math.cos(t1), z_spr + (r + ring) * math.sin(t1), off + 0.03), P(u + r * math.cos(t1), z_spr + r * math.sin(t1), off + 0.03)],
               mat_ring, out=(nx, ny))
        for sd in (-1, 1):
            xx = u + sd * r
            fc(bm, [P(xx - ring / 2, z_sill, off + 0.03), P(xx + ring / 2, z_sill, off + 0.03), P(xx + ring / 2, z_spr, off + 0.03), P(xx - ring / 2, z_spr, off + 0.03)], mat_ring, out=(nx, ny))


def arcade_wall(bm, a, b, z0, z1, tiers, mw="white", mg="grey", pitch=4.2, course=0.5, margin=1.0, trim=0.05):
    """Banded marble wall with tiers of blind arches. tiers: [(z_sill, z_spring, width)]."""
    band_wall(bm, a, b, z0, z1, mw, mg, course)
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int((L - 2 * margin) / pitch))
    p = (L - 2 * margin) / n
    for i in range(n):
        u = margin + p * (i + 0.5)
        for zs, zp, w in tiers:
            if zp + w / 2 < z1:
                arch_overlay(bm, a, b, u, min(w, p * 0.78), zs, zp, "dark", "white")
    # pilasters between the bays
    tx, ty = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = ty, -tx
    for i in range(n + 1):
        u = margin + p * i
        x0, y0 = a[0] + tx * (u - 0.25), a[1] + ty * (u - 0.25)
        x1, y1 = a[0] + tx * (u + 0.25), a[1] + ty * (u + 0.25)
        o = 0.14
        fc(bm, [(x0 + nx * o, y0 + ny * o, z0), (x1 + nx * o, y1 + ny * o, z0), (x1 + nx * o, y1 + ny * o, z1), (x0 + nx * o, y0 + ny * o, z1)], mw, out=(nx, ny))
    # cornice at the top
    g = trim                                                   # gap at both ends: each wall's cornice is its own piece, not a hoop round the building
    ca, cb = (a[0] + tx * g, a[1] + ty * g), (b[0] - tx * g, b[1] - ty * g)
    for (za, zb, m) in ((z1 - 0.5, z1 - 0.05, mw), (z1 - 0.05, z1 + 0.28, "warm")):
        ax, ay, bx, by = ca[0] + nx * 0.22, ca[1] + ny * 0.22, cb[0] + nx * 0.22, cb[1] + ny * 0.22
        fc(bm, [(ax, ay, za), (bx, by, za), (bx, by, zb), (ax, ay, zb)], m, out=(nx, ny))
    ax, ay, bx, by = ca[0] + nx * 0.22, ca[1] + ny * 0.22, cb[0] + nx * 0.22, cb[1] + ny * 0.22
    fc(bm, [(ca[0], ca[1], z1 + 0.28), (cb[0], cb[1], z1 + 0.28), (bx, by, z1 + 0.28), (ax, ay, z1 + 0.28)], "warm", up=True)


def gable_x(bm, x0, x1, y0, y1, ze, zr, mroof, mwall, end0=True, end1=True):
    ym = (y0 + y1) / 2
    fc(bm, [(x0, y0, ze), (x1, y0, ze), (x1, ym, zr), (x0, ym, zr)], mroof, up=True)
    fc(bm, [(x0, y1, ze), (x0, ym, zr), (x1, ym, zr), (x1, y1, ze)], mroof, up=True)
    if end0:
        fc(bm, [(x0, y0, ze), (x0, ym, zr), (x0, y1, ze)], mwall, out=(-1, 0, 0))
    if end1:
        fc(bm, [(x1, y0, ze), (x1, y1, ze), (x1, ym, zr)], mwall, out=(1, 0, 0))


def gable_y(bm, x0, x1, y0, y1, ze, zr, mroof, mwall, end0=True, end1=True):
    xm = (x0 + x1) / 2
    fc(bm, [(x0, y0, ze), (xm, y0, zr), (xm, y1, zr), (x0, y1, ze)], mroof, up=True)
    fc(bm, [(x1, y0, ze), (x1, y1, ze), (xm, y1, zr), (xm, y0, zr)], mroof, up=True)
    if end0:
        fc(bm, [(x0, y0, ze), (x1, y0, ze), (xm, y0, zr)], mwall, out=(0, -1, 0))
    if end1:
        fc(bm, [(x0, y1, ze), (xm, y1, zr), (x1, y1, ze)], mwall, out=(0, 1, 0))


def shed(bm, x0, x1, y0, z0, y1, z1, mroof):
    """A lean-to roof along x: low edge at y0 (height z0), high edge at y1 (z1)."""
    fc(bm, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)], mroof, up=True)


def shed_y(bm, y0, y1, x0, z0, x1, z1, mroof):
    fc(bm, [(x0, y0, z0), (x0, y1, z0), (x1, y1, z1), (x1, y0, z1)], mroof, up=True)


# ---------------------------------------------------------------- the Duomo
def ellipse_pts(cx, cy, rx, ry, a0, a1, n):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def gallery(bm, x, ya, yb, z0, z1, ncol, mfront="white", mback="deep", depth=0.9, arch_ring=True):
    """An open colonnaded gallery on the west facade plane x (looking -x): dark back wall, thin columns, arches over them."""
    pitch = (yb - ya) / ncol
    # the dark inner wall and floor strip
    fc(bm, [(x - 0.04, ya, z0), (x - 0.04, yb, z0), (x - 0.04, yb, z1), (x - 0.04, ya, z1)], mback, out=(-1, 0, 0))
    h = z1 - z0
    rad = pitch / 2 * 0.86
    zs = z1 - rad - 0.55                       # spring of the arches
    for i in range(ncol):
        yc = ya + pitch * (i + 0.5)
        # arch panel (dark opening) with a light archivolt
        pts = [(x - 0.10, yc - rad, z0 + 0.25), (x - 0.10, yc + rad, z0 + 0.25)]
        for k in range(7):
            th = math.pi * k / 6
            pts.append((x - 0.10, yc + rad * math.cos(th), zs + rad * math.sin(th)))
        fc(bm, pts, "deep", out=(-1, 0, 0))
        if arch_ring:
            for k in range(6):
                t0, t1 = math.pi * k / 6, math.pi * (k + 1) / 6
                r2 = rad + 0.22
                fc(bm, [(x - 0.13, yc + rad * math.cos(t0), zs + rad * math.sin(t0)), (x - 0.13, yc + r2 * math.cos(t0), zs + r2 * math.sin(t0)),
                        (x - 0.13, yc + r2 * math.cos(t1), zs + r2 * math.sin(t1)), (x - 0.13, yc + rad * math.cos(t1), zs + rad * math.sin(t1))], mfront, out=(-1, 0, 0))
    for i in range(ncol + 1):
        yc = ya + pitch * i
        prism(bm, x - 0.30, yc, 0.15, z0 + 0.25, zs, 6, mfront)


def build_duomo(bm, zg):
    M = lambda n: n
    mw, mg, ml = "white", "grey", "lead"
    zb = zg + 0.04                 # walls stand on the marble apron (its top is zg), 4 cm clear of it so they do not run through it
    XW, XE = -122.4, -33.7
    Y0, Y1 = 11.5, 47.9           # outer aisle walls (nave + choir)
    NY0, NY1 = 21.5, 38.4         # central nave
    TX0, TX1 = -69.7, -44.6       # transept body (with its aisles)
    CX0, CX1 = -63.4, -52.1       # central transept
    TY0, TY1 = -2.2, 62.2
    z = lambda h: zg + h
    # ---- outer walls, edge by edge (counter-clockwise: outward on the right)
    outline = [(XW, Y0), (TX0, Y0), (TX0, TY0), (TX1, TY0), (TX1, Y0), (XE, Y0), (XE, 21.4), None, (XE, 37.9), (XE, Y1), (TX1, Y1), (TX1, TY1), (TX0, TY1), (TX0, Y1), (XW, Y1)]
    edges = []
    for i in range(len(outline)):
        a, b = outline[i], outline[(i + 1) % len(outline)]
        if a is None or b is None:
            continue
        edges.append((a, b))
    for (a, b) in edges:
        if abs(a[0] - XW) < 0.1 and abs(b[0] - XW) < 0.1:
            continue                                   # the facade is built separately
        arcade_wall(bm, a, b, zb, zg + 17.5, [(zg + 0.9, zg + 6.0, 3.3), (zg + 9.0, zg + 13.6, 2.9)], mw, mg)
    # ---- facade (west) built below
    # ---- nave: stepped aisle roofs, clerestory, central gabled roof (lead)
    nave_spans = [(XW + 0.5, TX0), (TX1, XE)]
    for (xa, xb) in nave_spans:
        # south side (y 11.5 -> 21.5)
        shed(bm, xa, xb, Y0, z(17.9), Y0 + 5.0, z(20.6), ml)
        band_wall(bm, (xa, Y0 + 5.0), (xb, Y0 + 5.0), z(20.6), z(22.4), mw, mg, 0.5)         # riser wall facing south
        shed(bm, xa, xb, Y0 + 5.0, z(22.4), NY0, z(25.0), ml)
        band_wall(bm, (xa, NY0), (xb, NY0), z(25.0), z(29.5), mw, mg, 0.5)
        # north side (y 47.9 -> 38.4)
        shed(bm, xa, xb, Y1, z(17.9), Y1 - 5.0, z(20.6), ml)
        band_wall(bm, (xb, Y1 - 5.0), (xa, Y1 - 5.0), z(20.6), z(22.4), mw, mg, 0.5)
        shed(bm, xa, xb, Y1 - 5.0, z(22.4), NY1, z(25.0), ml)
        band_wall(bm, (xb, NY1), (xa, NY1), z(25.0), z(29.5), mw, mg, 0.5)
        # clerestory windows: small dark arches
        for (ya, a_, b_) in ((NY0, (xa, NY0), (xb, NY0)), (NY1, (xb, NY1), (xa, NY1))):
            L = abs(xb - xa)
            n = max(1, int((L - 2) / 4.2))
            p = (L - 2) / n
            for i in range(n):
                arch_overlay(bm, a_, b_, 1.0 + p * (i + 0.5), 1.5, z(26.2), z(27.6), "dark", "white", ring=0.14)
    # the nave roof stops at the dome (x -67.8 and -48.2) and its clerestory wall runs on to those ends
    XC0, XC1 = -67.8, -48.2
    for (xa, xb, side) in ((TX0, XC0, 0), (XC1, TX1, 1)):
        band_wall(bm, (xa, NY0), (xb, NY0), z(17.5), z(29.5), mw, mg, 0.5)
        band_wall(bm, (xb, NY1), (xa, NY1), z(17.5), z(29.5), mw, mg, 0.5)
    gable_x(bm, XW + 0.5, XC0, NY0, NY1, z(29.5), z(35.0), ml, mw, end0=False, end1=True)
    gable_x(bm, XC1, XE, NY0, NY1, z(29.5), z(35.0), ml, mw, end0=True, end1=False)
    # ---- transept: sheds either side of the central gable (not across the nave crossing), clerestory, central gable
    for (ya, yb) in ((TY0, NY0), (NY1, TY1)):
        shed_y(bm, ya, yb, TX0, z(17.9), CX0, z(23.2), ml)
        shed_y(bm, ya, yb, TX1, z(17.9), CX1, z(23.2), ml)
        band_wall(bm, (CX0, yb), (CX0, ya), z(23.2), z(29.5), mw, mg, 0.5)                 # faces west (+ outward from the central block is -x)
        band_wall(bm, (CX1, ya), (CX1, yb), z(23.2), z(29.5), mw, mg, 0.5)
    gable_y(bm, CX0, CX1, TY0, NY0, z(29.5), z(35.0), ml, mw, end0=False, end1=True)         # the central transept roof stops short of the dome too
    gable_y(bm, CX0, CX1, NY1, TY1, z(29.5), z(35.0), ml, mw, end0=True, end1=False)
    # transept end walls above the aisles: gable fronts, banded with a blind arcade
    for yy, sgn in ((TY0, -1), (TY1, 1)):
        a, b = ((CX0, yy), (CX1, yy)) if sgn < 0 else ((CX1, yy), (CX0, yy))
        band_wall(bm, a, b, z(17.5), z(29.5), mw, mg, 0.5, off=0.02)
        L = 11.3
        for i in range(4):
            arch_overlay(bm, a, b, 1.4 + i * 2.8, 1.8, z(24.6), z(27.0), "dark", "white", ring=0.15)
        # triangular gable
        xm = (CX0 + CX1) / 2
        fc(bm, [(CX0, yy, z(29.5)), (CX1, yy, z(29.5)), (xm, yy, z(35.0))] if sgn < 0 else [(CX1, yy, z(29.5)), (CX0, yy, z(29.5)), (xm, yy, z(35.0))], mw, out=(0, sgn))
    # end walls of the transept side aisles (the roofs lean against them)
    for yy, sgn in ((TY0, -1), (TY1, 1)):
        for xo, xi in ((TX0, CX0), (TX1, CX1)):
            fc(bm, [(xo, yy, z(17.5)), (xi, yy, z(17.5)), (xi, yy, z(23.2)), (xo, yy, z(17.9))], mw, out=(0, sgn))
    # nave aisle ends against the choir's east wall and the facade
    for xx, sgn in ((XE, 1), (XW + 0.5, -1)):
        for (ya_, yb_, sg2) in ((Y0, NY0, 1), (Y1, NY1, -1)):
            fc(bm, [(xx, ya_, z(17.5)), (xx, ya_ + sg2 * 5.0, z(17.5)), (xx, ya_ + sg2 * 5.0, z(22.4)), (xx, ya_, z(17.9))] if False else
               [(xx, ya_, z(17.5)), (xx, ya_ + sg2 * 5.0, z(17.5)), (xx, ya_ + sg2 * 5.0, z(22.4)), (xx, ya_, z(17.9))], mw, out=(sgn, 0))
            fc(bm, [(xx, ya_ + sg2 * 5.0, z(17.5)), (xx, yb_, z(17.5)), (xx, yb_, z(29.5)), (xx, ya_ + sg2 * 5.0, z(22.4))], mw, out=(sgn, 0))
    # ---- apses: east (choir) and the two transept arms
    def apse(cx, cy, rx, ry, a0, a1, h_wall, h_roof, seg=14, rows=((0.9, 6.0, 2.6), (8.5, 13.0, 2.4))):
        pts_ = ellipse_pts(cx, cy, rx, ry, a0, a1, seg)
        for i in range(seg):
            a, b = pts_[i], pts_[i + 1]
            # outward normal to the right of a->b requires counter-clockwise travel: a0 < a1 is CCW
            band_wall(bm, a, b, zb, zg + h_wall, mw, mg, 0.5)
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L > 1.6:
                for zs, zp, w in rows:
                    arch_overlay(bm, a, b, L / 2, min(w, L * 0.8), zg + zs, zg + zp, "dark", "white", ring=0.14)
        # top gallery band + half cone roof
        apex = (cx, cy, zg + h_roof)
        rim = [(p[0], p[1], zg + h_wall) for p in pts_]
        for i in range(seg):
            fc(bm, [rim[i], rim[i + 1], apex], ml, up=True)
        # cornice ring
        for i in range(seg):
            a, b = pts_[i], pts_[i + 1]
            c = ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy)
            k = 1.02
            fc(bm, [(a[0], a[1], zg + h_wall - 0.55), (b[0], b[1], zg + h_wall - 0.55), (b[0], b[1], zg + h_wall), (a[0], a[1], zg + h_wall)], "warm", out=c)
    apse(XE, 29.65, 10.4, 8.3, -math.pi / 2, math.pi / 2, 24.5, 31.0, seg=16, rows=((0.9, 6.0, 2.8), (8.9, 13.6, 2.6), (16.0, 19.6, 2.2)))
    apse((CX0 + CX1) / 2, TY1, 5.7, 4.8, 0.0, math.pi, 18.0, 24.0, seg=12, rows=((0.9, 5.5, 2.4), (8.0, 12.0, 2.0)))
    apse((CX0 + CX1) / 2, TY0, 5.7, 4.8, math.pi, 2 * math.pi, 18.0, 24.0, seg=12, rows=((0.9, 5.5, 2.4), (8.0, 12.0, 2.0)))
    # ---- crossing dome: elliptical drum with the Gothic loggia, lead dome, lantern
    dx, dy, ra, rb = -58.0, 30.0, 9.25, 6.8
    seg = 36
    ring = lambda zz, k=1.0: [(dx + ra * k * math.cos(2 * math.pi * i / seg), dy + rb * k * math.sin(2 * math.pi * i / seg), zz) for i in range(seg)]
    def sleeve(r0, r1, mat, out_ok=True):
        for i in range(seg):
            j = (i + 1) % seg
            c = ((r0[i][0] + r0[j][0]) / 2 - dx, (r0[i][1] + r0[j][1]) / 2 - dy)
            fc(bm, [r0[i], r0[j], r1[j], r1[i]], mat, out=c)
    zs_ = [z(22.5), z(26.0), z(29.0), z(31.0)]
    for k in range(3):
        sleeve(ring(zs_[k]), ring(zs_[k + 1]), "white" if k != 1 else "grey")
    # loggia ring 31 -> 35.2: slender columns and arches with a dark back
    z_lo, z_hi = z(31.0), z(35.2)
    sleeve(ring(z_lo, 0.985), ring(z_hi, 0.985), "deep")
    for (k0, k1, zz, up_) in ((0.985, 1.0, z_lo, True), (1.0, 1.04, z_lo, True), (0.985, 1.02, z_hi, True), (1.02, 1.04, z_hi, True)):        # ledge and soffit rings join the drum, loggia, lintel and cornice into one piece
        r0_, r1_ = ring(zz, k0), ring(zz, k1)
        for i in range(seg):
            j = (i + 1) % seg
            fc(bm, [r0_[i], r0_[j], r1_[j], r1_[i]], "warm", up=up_)
    nco = 28
    for i in range(nco):
        ang = 2 * math.pi * (i + 0.5) / nco
        cx_, cy_ = dx + ra * 1.0 * math.cos(ang), dy + rb * 1.0 * math.sin(ang)
        prism(bm, cx_, cy_, 0.17, z_lo, z_hi - 0.9, 5, "white")
    # arcade lintel band and cornice
    sleeve(ring(z_hi - 0.9, 1.02), ring(z_hi, 1.02), "white")
    sleeve(ring(z_hi, 1.04), ring(z_hi + 0.5, 1.04), "warm")
    top = ring(z_hi + 0.5, 1.04)
    ctop = [(p[0], p[1], p[2]) for p in top]
    # lead dome: ellipsoid cap from z_hi to z_hi + 8.6, with ribs
    rings = []
    nr = 8
    for k in range(nr + 1):
        ph = (math.pi / 2) * k / nr
        s = math.cos(ph) * 1.04 if k < nr else 0.0
        rings.append([(dx + ra * 1.0 * s * math.cos(2 * math.pi * i / seg), dy + rb * 1.0 * s * math.sin(2 * math.pi * i / seg), z_hi + 0.5 + 8.2 * math.sin(ph)) for i in range(seg)])
    for k in range(nr - 1):
        for i in range(seg):
            j = (i + 1) % seg
            fc(bm, [rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]], "lead", up=True)
    lanternz = rings[nr - 1][0][2]
    for i in range(seg):
        j = (i + 1) % seg
        fc(bm, [rings[nr - 1][i], rings[nr - 1][j], (dx, dy, rings[nr][0][2])], "lead", up=True)
    for i in range(0, seg, 4):                                  # ribs: eight thin ridges up the dome
        for k in range(nr - 1):
            a, b = rings[k][i], rings[k + 1][i]
            fc(bm, [(a[0], a[1], a[2] + 0.1), (b[0], b[1], b[2] + 0.1), (b[0] + 0.2, b[1], b[2] + 0.1), (a[0] + 0.2, a[1], a[2] + 0.1)], "warm", up=True)
    zt = rings[nr][0][2]
    prism(bm, dx, dy, 1.25, zt - 0.4, zt + 2.2, 8, "white")
    cone = [(dx + 1.25 * math.cos(2 * math.pi * i / 8), dy + 1.25 * math.sin(2 * math.pi * i / 8), zt + 2.2) for i in range(8)]
    for i in range(8):
        fc(bm, [cone[i], cone[(i + 1) % 8], (dx, dy, zt + 3.9)], "lead", up=True)
    prism(bm, dx, dy, 0.28, zt + 3.45, zt + 5.0, 6, "gold")
    # ---- west facade: blind arcade of seven arches, four tiers of open galleries, pediment with the Madonna
    xf = XW
    depth = 3.2
    ya, yb = Y0, Y1
    W = yb - ya
    yc0 = (ya + yb) / 2
    box3(bm, xf, xf + depth, ya, yb, zb, z(9.6), "white")
    band_wall(bm, (xf, yb), (xf, ya), zb, z(9.6), "white", "grey", 0.8)
    pitch = W / 7.0
    for i in range(7):
        yc = ya + pitch * (i + 0.5)
        a_, b_ = (xf, yb), (xf, ya)
        u = yb - yc
        w = pitch * 0.74
        door = i in (2, 3, 4)
        arch_overlay(bm, a_, b_, u, w, zg + 0.7, zg + 5.4, "bronze" if door else "dark", "white", off=0.1, ring=0.28, seg=8)
        if door:
            arch_overlay(bm, a_, b_, u, w * 0.6, zg + 0.7, zg + 3.0, "deep", "grey", off=0.14, ring=0.12, seg=6)
    for i in range(8):
        prism(bm, xf - 0.28, ya + pitch * i, 0.24, zg + 0.7, zg + 5.4, 7, "white")
    fc(bm, [(xf - 0.3, yb, z(9.0)), (xf - 0.3, ya, z(9.0)), (xf - 0.3, ya, z(9.6)), (xf - 0.3, yb, z(9.6))], "warm", out=(-1, 0, 0))
    # tiers: (z0, z1, y0, y1, columns): each narrower than the one below, the top one under the pediment
    tiers = [(9.6, 14.4, ya + 0.6, yb - 0.6, 24), (14.4, 19.2, ya + 1.4, yb - 1.4, 22), (19.2, 23.8, ya + 5.2, yb - 5.2, 17), (23.8, 28.0, yc0 - 8.4, yc0 + 8.4, 13)]
    for (h0, h1, y0_, y1_, nc) in tiers:
        box3(bm, xf, xf + depth, y0_, y1_, z(h0 - 0.1), z(h1), "white")
        gallery(bm, xf, y0_, y1_, z(h0), z(h1 - 0.45), nc)
        fc(bm, [(xf - 0.2, y1_ + 0.05, z(h0 - 0.1)), (xf - 0.2, y0_ - 0.05, z(h0 - 0.1)), (xf - 0.2, y0_ - 0.05, z(h0 + 0.2)), (xf - 0.2, y1_ + 0.05, z(h0 + 0.2))], "grey", out=(-1, 0, 0))
        fc(bm, [(xf - 0.3, y1_ + 0.1, z(h1 - 0.45)), (xf - 0.3, y0_ - 0.1, z(h1 - 0.45)), (xf - 0.3, y0_ - 0.1, z(h1)), (xf - 0.3, y1_ + 0.1, z(h1))], "warm", out=(-1, 0, 0))
        fc(bm, [(xf - 0.3, y0_ - 0.1, z(h1)), (xf - 0.3, y1_ + 0.1, z(h1)), (xf + depth, y1_ + 0.1, z(h1)), (xf + depth, y0_ - 0.1, z(h1))], "warm", up=True)
    # pediment: lead gable on the top tier with a marble triangle in front
    fc(bm, [(xf - 0.3, yc0 + 8.5, z(28.0)), (xf - 0.3, yc0 - 8.5, z(28.0)), (xf - 0.3, yc0, z(34.6))], "white", out=(-1, 0, 0))
    gable_x(bm, xf - 0.3, xf + depth, yc0 - 8.5, yc0 + 8.5, z(28.0), z(34.6), "lead", "white", end0=False, end1=False)
    fc(bm, [(xf - 0.3, yc0 + 7.0, z(28.7)), (xf - 0.3, yc0 - 7.0, z(28.7)), (xf - 0.31, yc0, z(33.2))], "grey", out=(-1, 0, 0))
    fc(bm, [(xf - 0.32, yc0 + 5.6, z(28.9)), (xf - 0.32, yc0 - 5.6, z(28.9)), (xf - 0.33, yc0, z(32.2))], "white", out=(-1, 0, 0))
    prism(bm, xf + 0.8, yc0, 0.3, z(34.6), z(36.4), 6, "gold")
    # facade flanks: lead roofs of the aisles behind it
    for (ya_, yb_, zl) in ((ya, ya + 1.4, 20.6), (yb - 1.4, yb, 20.6)):
        pass
    return {"top": zt + 5.0 - zg}


# ---------------------------------------------------------------- the Baptistery
def cyl_arch(bm, cx, cy, R, thc, w, z_sill, z_spr, mat_panel, mat_ring, off=0.08, ring=0.2, seg=6):
    """A blind arch drawn on a cylinder of radius R: u metres along the wall becomes an angle u / R."""
    P = lambda u, z, o: (cx + (R + o) * math.cos(thc + u / R), cy + (R + o) * math.sin(thc + u / R), z)
    r = w / 2
    pts = [P(-r, z_sill, off), P(r, z_sill, off)]
    for k in range(seg + 1):
        th = math.pi * k / seg
        pts.append(P(r * math.cos(th), z_spr + r * math.sin(th), off))
    out = (math.cos(thc), math.sin(thc))
    fc(bm, pts, mat_panel, out=out)
    if ring > 0:
        for k in range(seg):
            t0, t1 = math.pi * k / seg, math.pi * (k + 1) / seg
            fc(bm, [P(r * math.cos(t0), z_spr + r * math.sin(t0), off + 0.03), P((r + ring) * math.cos(t0), z_spr + (r + ring) * math.sin(t0), off + 0.03),
                    P((r + ring) * math.cos(t1), z_spr + (r + ring) * math.sin(t1), off + 0.03), P(r * math.cos(t1), z_spr + r * math.sin(t1), off + 0.03)], mat_ring, out=out)
        for sd in (-1, 1):
            u = sd * r
            fc(bm, [P(u - ring / 2, z_sill, off + 0.03), P(u + ring / 2, z_sill, off + 0.03), P(u + ring / 2, z_spr, off + 0.03), P(u - ring / 2, z_spr, off + 0.03)], mat_ring, out=out)


def cyl_band(bm, cx, cy, R, z0, z1, n, mat, mat2=None, course=0.0, off=0.0, ang0=0.0):
    for i in range(n):
        a0, a1 = ang0 + 2 * math.pi * i / n, ang0 + 2 * math.pi * (i + 1) / n
        am = (a0 + a1) / 2
        if course:
            k = max(1, int(round((z1 - z0) / course)))
            for j in range(k):
                za, zb = z0 + (z1 - z0) * j / k, z0 + (z1 - z0) * (j + 1) / k
                m = mat2 if (mat2 and j % 2) else mat
                fc(bm, [(cx + (R + off) * math.cos(a0), cy + (R + off) * math.sin(a0), za), (cx + (R + off) * math.cos(a1), cy + (R + off) * math.sin(a1), za),
                        (cx + (R + off) * math.cos(a1), cy + (R + off) * math.sin(a1), zb), (cx + (R + off) * math.cos(a0), cy + (R + off) * math.sin(a0), zb)], m, out=(math.cos(am), math.sin(am)))
        else:
            fc(bm, [(cx + (R + off) * math.cos(a0), cy + (R + off) * math.sin(a0), z0), (cx + (R + off) * math.cos(a1), cy + (R + off) * math.sin(a1), z0),
                    (cx + (R + off) * math.cos(a1), cy + (R + off) * math.sin(a1), z1), (cx + (R + off) * math.cos(a0), cy + (R + off) * math.sin(a0), z1)], mat, out=(math.cos(am), math.sin(am)))


def cyl_ring(bm, cx, cy, N, r0, r1, z, mat, up=True):
    """Flat ring between radii r0 and r1 on the same N-gon as cyl_band, so its edges weld to the walls it joins."""
    for i in range(N):
        a0, a1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
        f = fc(bm, [(cx + r0 * math.cos(a0), cy + r0 * math.sin(a0), z), (cx + r0 * math.cos(a1), cy + r0 * math.sin(a1), z),
                    (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1), z), (cx + r1 * math.cos(a0), cy + r1 * math.sin(a0), z)], mat, up=up)
        if f is not None and not up:
            f.normal_update()
            if f.normal.z > 0:
                f.normal_flip()


def build_baptistery(bm, cx, cy, zg, top_h=54.86):
    R = 17.07
    N = 40
    # three polygonal steps
    for k, (r_, h_) in enumerate(((20.6, 0.22), (19.5, 0.42), (18.4, 0.62))):
        n = 16
        ring0 = [(cx + r_ * math.cos(2 * math.pi * (i + 0.5) / n) / math.cos(math.pi / n), cy + r_ * math.sin(2 * math.pi * (i + 0.5) / n) / math.cos(math.pi / n)) for i in range(n)]
        zb_ = zg - 0.3
        for i in range(n):
            a, b = ring0[i], ring0[(i + 1) % n]
            fc(bm, [(a[0], a[1], zb_), (b[0], b[1], zb_), (b[0], b[1], zg + h_), (a[0], a[1], zg + h_)], "steps", out=((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy))
        if k == 2:
            fc(bm, [(p[0], p[1], zg + h_) for p in ring0], "steps", up=True)
    z0 = zg + 0.62
    # tier 1: blind arcade, white with grey courses, 20 arches with engaged columns
    cyl_band(bm, cx, cy, R, z0, zg + 12.4, N, "white", "grey", course=0.55)
    for k in range(20):
        th = 2 * math.pi * k / 20                           # arches at multiples of 18 deg: those at 0, 90, 180, 270 are the portals below
        if k % 5 == 0:
            cyl_arch(bm, cx, cy, R, th, 3.4, z0 + 0.05, zg + 4.2, "bronze", "grey", off=0.13, ring=0.18, seg=7)
            continue
        cyl_arch(bm, cx, cy, R, th, 3.5, z0 + 0.1, zg + 8.2, "dark", "white", off=0.08, ring=0.3, seg=7)
        prism(bm, cx + (R + 0.18) * math.cos(th + math.pi / 20), cy + (R + 0.18) * math.sin(th + math.pi / 20), 0.28, z0, zg + 9.6, 7, "white")
    cyl_band(bm, cx, cy, R + 0.35, zg + 12.4, zg + 13.0, N, "warm")
    cyl_ring(bm, cx, cy, N, R, R + 0.35, zg + 12.4, "warm", up=False)            # soffit and top of each cornice tie it to the drum walls
    cyl_ring(bm, cx, cy, N, R - 0.4, R + 0.35, zg + 13.0, "warm", up=True)
    cyl_band(bm, cx, cy, R, zg + 12.4, zg + 12.43, N, "warm") if False else None
    # tier 2: loggia of 40 small arches under a cornice
    cyl_band(bm, cx, cy, R - 0.4, zg + 13.0, zg + 22.4, N, "dark")
    for k in range(40):
        th = 2 * math.pi * (k + 0.5) / 40
        cyl_arch(bm, cx, cy, R - 0.4, th, 1.9, zg + 13.3, zg + 19.3, "deep", "white", off=0.06, ring=0.2, seg=6)
        prism(bm, cx + (R - 0.1) * math.cos(th + math.pi / 40), cy + (R - 0.1) * math.sin(th + math.pi / 40), 0.2, zg + 13.0, zg + 19.3, 6, "white")
    cyl_band(bm, cx, cy, R + 0.1, zg + 22.4, zg + 23.4, N, "white", "grey", course=0.5)
    cyl_band(bm, cx, cy, R + 0.35, zg + 23.4, zg + 23.8, N, "warm")
    cyl_ring(bm, cx, cy, N, R - 0.4, R + 0.1, zg + 22.4, "warm", up=False)
    cyl_ring(bm, cx, cy, N, R + 0.1, R + 0.35, zg + 23.4, "warm", up=True)
    cyl_ring(bm, cx, cy, N, R - 0.6, R + 0.35, zg + 23.8, "warm", up=True)
    # tier 3: Gothic tier: wall with pointed windows, gables (wimpergs) and pinnacles
    cyl_band(bm, cx, cy, R - 0.6, zg + 23.8, zg + 33.2, N, "white", "grey", course=0.6)
    cyl_band(bm, cx, cy, R - 0.45, zg + 33.2, zg + 33.9, N, "warm")
    cyl_ring(bm, cx, cy, N, R - 0.6, R - 0.45, zg + 33.2, "warm", up=False)
    for k in range(20):
        th = 2 * math.pi * (k + 0.5) / 20
        # pointed window
        cyl_arch(bm, cx, cy, R - 0.6, th, 2.0, zg + 25.0, zg + 28.0, "dark", "white", off=0.06, ring=0.18, seg=4)
        # gable (wimperg): triangle standing proud of the wall over the arch
        wdt = 4.4
        P = lambda u, z, o: (cx + (R - 0.6 + o) * math.cos(th + u / (R - 0.6)), cy + (R - 0.6 + o) * math.sin(th + u / (R - 0.6)), z)
        fc(bm, [P(-wdt / 2, zg + 29.0, 0.12), P(wdt / 2, zg + 29.0, 0.12), P(0, zg + 33.0, 0.12)], "white", out=(math.cos(th), math.sin(th)))
        fc(bm, [P(-wdt / 2 + 0.5, zg + 29.2, 0.15), P(wdt / 2 - 0.5, zg + 29.2, 0.15), P(0, zg + 32.2, 0.15)], "grey", out=(math.cos(th), math.sin(th)))
        # pinnacle between gables
        thp = th + math.pi / 20
        x_, y_ = cx + (R - 0.25) * math.cos(thp), cy + (R - 0.25) * math.sin(thp)
        prism(bm, x_, y_, 0.28, zg + 28.0, zg + 34.4, 5, "white", caps=False)
        for i in range(5):
            a0 = 2 * math.pi * i / 5
            a1 = 2 * math.pi * (i + 1) / 5
            fc(bm, [(x_ + 0.28 * math.cos(a0), y_ + 0.28 * math.sin(a0), zg + 34.4), (x_ + 0.28 * math.cos(a1), y_ + 0.28 * math.sin(a1), zg + 34.4), (x_, y_, zg + 36.0)], "white", up=True)
    # terrace ring (lead) and the dome: lower part red tile on the sea (west) side, lead on the east side
    prof = [(15.6, 33.9), (15.0, 36.2), (13.9, 39.2), (12.3, 42.2), (10.4, 44.8), (8.3, 47.0), (6.2, 48.9), (4.4, 50.3), (3.9, 51.1)]
    NG = 32
    ring_at = lambda r_, zz, i: (cx + r_ * math.cos(2 * math.pi * i / NG), cy + r_ * math.sin(2 * math.pi * i / NG), zg + zz)
    for i in range(NG):
        j = (i + 1) % NG
        am = 2 * math.pi * (i + 0.5) / NG
        west = math.cos(am) < 0.0
        for k in range(len(prof) - 1):
            (r0, z0_), (r1, z1_) = prof[k], prof[k + 1]
            if prof[k][1] >= 46.0:
                mat = "lead"
            else:
                mat = ("tile" if i % 2 == 0 else "tile2") if west else "lead"
            fc(bm, [ring_at(r0, z0_, i), ring_at(r0, z0_, j), ring_at(r1, z1_, j), ring_at(r1, z1_, i)], mat, up=True)
    # terrace between the gothic wall and the dome
    for i in range(NG):
        j = (i + 1) % NG
        fc(bm, [ring_at(R - 0.45, 33.9, i), ring_at(R - 0.45, 33.9, j), ring_at(15.6, 33.9, j), ring_at(15.6, 33.9, i)], "lead", up=True)
    # lantern: drum, lead cone, the statue of St John the Baptist
    zr = zg + 51.1
    prism(bm, cx, cy, 3.9, zr, zr + 1.4, 16, "lead", caps=False)
    for i in range(16):
        a0, a1 = 2 * math.pi * i / 16, 2 * math.pi * (i + 1) / 16
        fc(bm, [(cx + 3.9 * math.cos(a0), cy + 3.9 * math.sin(a0), zr + 1.4), (cx + 3.9 * math.cos(a1), cy + 3.9 * math.sin(a1), zr + 1.4), (cx, cy, zg + 53.5)], "lead", up=True)
    prism(bm, cx, cy, 0.34, zg + 53.25, zg + top_h, 6, "white")
    return {"top": top_h}


# ---------------------------------------------------------------- the Camposanto and its chapel
def build_camposanto(bm, outer, zg, court_lawn_bm=None):
    """Outer wall with 43 blind arches in white marble, a slate roof ring falling inwards and the cloister arcade round the court."""
    zb = zg - 0.5
    n = len(outer)
    HW = 11.0
    for i in range(n):
        a, b = outer[i], outer[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1.0:
            continue
        if L < 20 and a[0] < -190:
            band_wall(bm, a, b, zb, zg + HW, "brick", "brick", 1.5)               # the brick end wing
            fc(bm, [(a[0], a[1], zg + HW), (b[0], b[1], zg + HW), (b[0], b[1], zg + HW + 0.3), (a[0], a[1], zg + HW + 0.3)], "warm", out=(b[1] - a[1], -(b[0] - a[0])))
            continue
        arcade_wall(bm, a, b, zb, zg + HW, [(zg + 0.8, zg + 6.4, 2.3)], "white", "grey", pitch=3.0, course=0.9, margin=0.8, trim=0.3)
    # roof ring: slate, falling from the outer wall to the court
    vs = [bm.verts.new((p[0], p[1], zg + HW + 0.3)) for p in outer]
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    res = bmesh.ops.inset_region(bm, faces=[f], thickness=10.5, depth=-3.4, use_even_offset=True, use_boundary=True)
    for sf in res["faces"]:
        sf.material_index = MI["slate"]
        sf.normal_update()
        if sf.normal.z < 0:
            sf.normal_flip()
    inner = [(v.co.x, v.co.y, v.co.z) for v in f.verts]
    bmesh.ops.delete(bm, geom=[f], context="FACES_ONLY")
    # the inner cloister wall (white, Gothic tracery windows) facing the court
    m = len(inner)
    ring = inner
    zi = zg + HW + 0.3 - 3.4
    for i in range(m):
        a, b = ring[i], ring[(i + 1) % m]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 0.5:
            continue
        # traverse reversed so the wall faces the court
        A, B = (b[0], b[1]), (a[0], a[1])
        band_wall(bm, A, B, zb, zi, "white", "white", 2.0)
        n_ = max(1, int((L - 1.0) / 3.0))
        p = (L - 1.0) / n_
        for k in range(n_):
            arch_overlay(bm, A, B, 0.5 + p * (k + 0.5), min(2.0, p * 0.7), zg + 1.0, zg + 4.6, "deep", "white", off=0.1, ring=0.22, seg=6)
    return {"inner": inner}


def build_cappella(bm, pts, zg):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zb = zg - 0.5
    box3(bm, x0, x1, y0, y1, zb, zg + 11.0, "brick")
    box3(bm, x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, zg + 11.0, zg + 11.6, "warm")
    r = 3.9
    seg = 12
    prof = [(r, zg + 11.6), (r, zg + 13.2), (r * 0.99, zg + 13.5), (r * 0.9, zg + 14.6), (r * 0.7, zg + 15.6), (r * 0.4, zg + 16.4), (0.0, zg + 16.8)]
    rings = [[(cx + rr * math.cos(2 * math.pi * i / seg), cy + rr * math.sin(2 * math.pi * i / seg), zz) for i in range(seg)] for rr, zz in prof[:-1]]
    for k in range(len(rings) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            fc(bm, [rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]], "sand", out=(math.cos(2 * math.pi * (i + 0.5) / seg), math.sin(2 * math.pi * (i + 0.5) / seg), 0.3))
    for i in range(seg):
        j = (i + 1) % seg
        fc(bm, [rings[-1][i], rings[-1][j], (cx, cy, prof[-1][1])], "sand", up=True)
    for sd in (0, 1):                                    # small round-headed windows on two faces
        pass


# ---------------------------------------------------------------- the city wall
def rbox(bm, cx, cy, L, W, z0, z1, ang, mat, top_mat=None):
    c, s = math.cos(ang), math.sin(ang)
    P = lambda u, v, z: (cx + u * c - v * s, cy + u * s + v * c, z)
    hl, hw = L / 2, W / 2
    fc(bm, [P(-hl, -hw, z0), P(hl, -hw, z0), P(hl, -hw, z1), P(-hl, -hw, z1)], mat, out=(s, -c))
    fc(bm, [P(hl, -hw, z0), P(hl, hw, z0), P(hl, hw, z1), P(hl, -hw, z1)], mat, out=(c, s))
    fc(bm, [P(hl, hw, z0), P(-hl, hw, z0), P(-hl, hw, z1), P(hl, hw, z1)], mat, out=(-s, c))
    fc(bm, [P(-hl, hw, z0), P(-hl, -hw, z0), P(-hl, -hw, z1), P(-hl, hw, z1)], mat, out=(-c, -s))
    fc(bm, [P(-hl, -hw, z1), P(hl, -hw, z1), P(hl, hw, z1), P(-hl, hw, z1)], top_mat or mat, up=True)


def build_wall(bm, lines, height=11.0, thick=2.2):
    n_mer = 0
    for line in lines:
        for i in range(len(line) - 1):
            a, b = line[i], line[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 1.0:
                continue
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            zg = min(pf.gz(a[0], a[1]), pf.gz(b[0], b[1]), pf.gz(cx, cy)) - 0.6
            ext = 0.0 if i == len(line) - 2 else 0.5
            rbox(bm, cx, cy, L + 0.6, thick, zg, zg + 6.2, ang, "wall_lo")
            rbox(bm, cx, cy, L + 0.6, thick * 0.96, zg + 6.2, zg + height, ang, "wall_hi")
            # walkway course
            rbox(bm, cx, cy, L + 0.6, thick + 0.3, zg + height - 0.4, zg + height, ang, "warm")
            # merlons on both faces
            k = int(L / 2.3)
            c, s = math.cos(ang), math.sin(ang)
            for q in range(k):
                u = -L / 2 + (q + 0.5) * L / k
                for sd in (-1, 1):
                    v = sd * (thick / 2 - 0.2)
                    rbox(bm, cx + u * c - v * s, cy + u * s + v * c, 1.15, 0.5, zg + height, zg + height + 1.5, ang, "wall_hi")
                    n_mer += 1
    return n_mer
