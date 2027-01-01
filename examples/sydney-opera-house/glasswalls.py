"""The glass walls of the Opera House. Each one hangs from a clean curve just inside a shell's leading edge.
End mouths (the front shells, the south-facing shells and the restaurant) come down to the floor in a folded surface:
the top tilts out under the shell's overhang, a knee kinks further out and the foot sits near the pedestals (cc_17,
cc_20). The side walls of the shells behind the front one are green-tinted crescents that stop on the shell in front
(cc_17, cc_08). Steel mullions every 1.4 m. L is landmark.py's namespace, set by its build()."""
import math
from mathutils import Vector
import pf_core as pf

L = None
BOT_BULGE = 4.5        # metres the foot of an end wall stands out beyond the pedestal line, at the hall's middle


def _top_curve(h, step=1.4):
    """Points (s, |v|, z) on the shell's underside just inside its leading edge, from the ridge (v = 0) to the pedestal."""
    R = h.R - L.TH - 0.15
    pts = []
    n = 160
    for i in range(n + 1):
        th = h.thmax(0.0) * (1.0 - i / n)
        th = max(th, 3.0 / h.R)
        ph = min(1.5 / (R * max(math.sin(th), 1e-3)), h.phiK * 0.3)
        # where that meridian meets the hall's middle, never past it
        th = min(th if i else h.thmax(ph), h.thmax(ph))
        p = h.X(th, ph, R)
        pts.append(Vector((p.x, max(p.y * h.side, 0.0), p.z)))
    pts[0].y = 0.0
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        while b.y - out[-1].y >= step:
            t = (out[-1].y + step - a.y) / max(b.y - a.y, 1e-6)
            q = a.lerp(b, min(max(t, 0.0), 1.0))
            q.y = out[-1].y + step
            out.append(q)
    return out


def _face(gb, pts, mat):
    f = gb.faces.new([gb.verts.new(p) for p in pts])
    f.material_index = mat


def _wall(gb, xf, cols, mat, transoms=3.4):
    """cols: lists of points from the foot to the top (hall coordinates, signed v). Panes between them, mullions on them."""
    for a, b in zip(cols, cols[1:]):
        for k in range(len(a) - 1):
            _face(gb, [xf(a[k]), xf(b[k]), xf(b[k + 1]), xf(a[k + 1])], mat)
    for c in cols:
        for p, q in zip(c, c[1:]):
            if (q - p).length > 0.2:
                pf.beam(gb, xf(p), xf(q), 0.13, 0.13, L.MULLION)
    for a, b in zip(cols, cols[1:]):
        for k in range(len(a)):
            if 0 < k:
                pf.beam(gb, xf(a[k]), xf(b[k]), 0.11, 0.11, L.MULLION)


def mouth(gb, cb, h2, xf, zb, vh, canopy):
    """The glass wall of an end mouth, both halves, and the canopy that flares out over its entrance."""
    for h in h2:
        top = _top_curve(h)
        if len(top) < 3:
            continue
        w = max(abs(h.P.y), 1.0)
        ped_s = h.P.x
        cols = []
        for i, t in enumerate(top):
            v = t.y * h.side
            k = max(0.0, 1.0 - (t.y / w) ** 2)
            z0 = max(L.Z_POD, L._block_top(t.x, v + vh), L._block_top(ped_s, v * 0.95 + vh))
            if t.z - z0 < 1.2:
                continue
            pleat = 0.35 if i % 2 else -0.15
            foot_s = ped_s + h.face * (BOT_BULGE * k + 0.6 + pleat)
            zk = z0 + min(0.34 * (t.z - z0), 9.0)
            knee_s = foot_s + (t.x - foot_s) * 0.25 + h.face * (3.0 * k + pleat)
            vf = v * 0.97
            foot = Vector((foot_s, vf, z0))
            knee = Vector((knee_s, v * 0.985, zk))
            up = knee.lerp(Vector((t.x, v, t.z)), 0.5)
            head = Vector((t.x - h.face * 0.25, v, t.z))
            for p in (knee, up):                                # the fold never breaks out through the shell
                under = L.under_z(h2, p.x, p.y)
                if under is not None:
                    p.z = min(p.z, under - 0.15)
            cols.append([foot, knee, up, head])
        if len(cols) < 2:
            continue
        _wall(gb, xf, cols, L.TOPAZ)
        if canopy is None:
            continue
        # canopy: a thin sloped skirt 3.6 m over the foot, reaching out, on struts
        out, drop = canopy
        rim = []
        for c in cols:
            foot, knee = c[0], c[1]
            t = min(1.0, 3.8 / max(knee.z - foot.z, 0.1))
            a = foot.lerp(knee, t)
            d = Vector((h.face, a.y / w * 0.8, 0.0)).normalized()
            b = a + d * out - Vector((0, 0, drop))
            rim.append((a, b, foot))
        for (a, b, f), (a2, b2, f2) in zip(rim, rim[1:]):
            _face(cb, [xf(a), xf(a2), xf(b2), xf(b)], L.BRONZE)
            pf.beam(cb, xf(b), xf(b2), 0.25, 0.35, L.MULLION)
        for j, (a, b, f) in enumerate(rim):
            if j % 3 == 0:
                pf.beam(cb, xf(Vector((b.x, b.y, b.z - 0.15))), xf(Vector((f.x, f.y, f.z + 0.3))), 0.18, 0.18, L.POST)


def crescent(gb, h2, prev, sides, xf, zb):
    """The side wall of a shell that rises behind another one: down from its leading edge to the shell in front."""
    for h in h2:
        top = _top_curve(h, 1.2)
        cols = []
        for t in top:
            s, v = t.x - h.face * 2.0, t.y * h.side
            low = None
            for sd in sides:                      # the side shells already fill most of the gap
                q = Vector((s, v, 0.0))
                d2 = sd.R * sd.R - (s - sd.C.x) ** 2 - (v - sd.C.y) ** 2
                if d2 > 0:
                    q.z = sd.C.z + math.sqrt(d2)
                    if sd.covers(q, depth=0.5):
                        low = q.z if low is None else max(low, q.z)
            for c in prev:
                if v * c.side < -0.01:
                    continue
                d2 = c.R * c.R - (s - c.C.x) ** 2 - (v - c.C.y) ** 2
                if d2 <= 0:
                    continue
                z = c.C.z + math.sqrt(d2)
                if c.covers(Vector((s, v, z)), depth=0.5):
                    low = z if low is None else max(low, z)
            if low is None:
                low = max(zb(s), L.Z_POD)
            low += 0.02
            if t.z - low < 0.6:
                continue
            foot = Vector((s + h.face * 0.5, v * 0.985, low))
            head = Vector((t.x - h.face * 1.6, v, t.z - 0.5))
            cols.append([foot, foot.lerp(head, 0.5) + Vector((h.face * 0.35, 0, 0)), head])
        if len(cols) > 1:
            _wall(gb, xf, cols, L.GREEN)


def walls(gb, cb, halves, order, xf, zb, vh, sides):
    if order[0].startswith("R"):                      # the restaurant: both ends are glass mouths
        for nm in order:
            mouth(gb, cb, halves[nm], xf, zb, vh, (2.2, 0.8))
        return
    mouth(gb, cb, halves[order[0]], xf, zb, vh, (4.5, 1.5))          # the harbour mouth: the big bronze canopy
    mouth(gb, cb, halves[order[-1]], xf, zb, vh, (2.0, 0.6))         # the south mouth, over the top of the steps
    for a, b in zip(order[:-2], order[1:-1]):
        crescent(gb, halves[b], halves[a], sides, xf, zb)
