"""Small shape kit shared by the Day 22 to 30 landmarks (copied into each project)."""
import bmesh, math
from mathutils import Vector, Matrix
import pf_core as pf

V = Vector


def mat(name, rgb, rough=0.6, metal=0.0, glow=None, k=1.0):
    m = pf.simple_mat(name, rgb, rough, metal)
    if glow:
        pf.add_emission(m, glow, k if pf.tod() == "night" else 0.0)
        pf.viewer_emission(m, glow, k)
    return m


def pol(r, a, z=0.0):
    return V((r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z))


def lerp(tab, x):
    for (a, p), (b, q) in zip(tab, tab[1:]):
        if x <= b:
            t = max(0.0, (x - a) / (b - a))
            return p + (q - p) * t
    return tab[-1][1]


def prism(bm, a, b, r0, r1=None, n=12, mat=0, smooth=True, cap=False, turn=0.0):
    """A round (or n-sided) bar from a to b."""
    a, b, r1 = V(a), V(b), r0 if r1 is None else r1
    d = (b - a).normalized()
    u = d.cross(V((0, 0, 1)) if abs(d.z) < 0.95 else V((0, 1, 0))).normalized()
    w = d.cross(u)
    R = [[bm.verts.new(p + (u * math.cos(turn + 2 * math.pi * i / n) + w * math.sin(turn + 2 * math.pi * i / n)) * r) for i in range(n)] for p, r in ((a, r0), (b, r1))]
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((R[0][i], R[0][j], R[1][j], R[1][i]))
        f.material_index, f.smooth = mat, smooth
    if cap:
        bm.faces.new(R[1]).material_index = mat
        bm.faces.new(R[0][::-1]).material_index = mat


def loft(bm, rings, mat=0, smooth=False, cap=True, close=True):
    """Rings of points (same count), bottom to top."""
    R = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(R[0])
    for A, B in zip(R, R[1:]):
        for i in range(n if close else n - 1):
            j = (i + 1) % n
            f = bm.faces.new((A[i], A[j], B[j], B[i]))
            f.material_index, f.smooth = mat, smooth
    if cap:
        bm.faces.new(R[-1]).material_index = mat
        bm.faces.new(R[0][::-1]).material_index = mat


def rect(cx, cy, lx, ly, z):
    return [V((cx + sx * lx / 2, cy + sy * ly / 2, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def box(bm, x0, y0, x1, y1, z0, z1, mat=0):
    loft(bm, [[V((x0, y0, z)), V((x1, y0, z)), V((x1, y1, z)), V((x0, y1, z))] for z in (z0, z1)], mat)


def hip(bm, cx, cy, lx, ly, z0, z1, tx=0.0, ty=0.0, mat=0):
    """A roof or taper from lx x ly at z0 to tx x ty at z1."""
    loft(bm, [rect(cx, cy, lx, ly, z0), rect(cx, cy, max(tx, 0.05), max(ty, 0.05), z1)], mat)


def lathe(bm, prof, cx=0.0, cy=0.0, n=64, mat=0, smooth=True, a0=0.0, a1=360.0):
    full = abs(a1 - a0 - 360) < 1e-6
    m = n if full else n + 1
    R = [[bm.verts.new((cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)), z)) for i in range(m)] for r, z in prof]
    for A, B in zip(R, R[1:]):
        for i in range(n):
            j = (i + 1) % m
            f = bm.faces.new((A[i], A[j], B[j], B[i]))
            f.material_index, f.smooth = mat, smooth


def dome(bm, cx, cy, z, r, h=None, n=64, k=14, mat=0, a0=0.0, a1=360.0, tip=0.02):
    h = h or r
    lathe(bm, [(max(tip, r * math.cos(math.pi / 2 * i / k)), z + h * math.sin(math.pi / 2 * i / k)) for i in range(k + 1)], cx, cy, n, mat, True, a0, a1)


def done(name, bm, mats, bearing=0.0, at=(0.0, 0.0), z=0.0):
    """Turn the local frame (local +y points to compass `bearing`), move it to its place, make the object."""
    M = Matrix.Translation((at[0], at[1], z)) @ Matrix.Rotation(-math.radians(bearing), 4, "Z")
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return pf.mesh_obj(name, bm, mats)
