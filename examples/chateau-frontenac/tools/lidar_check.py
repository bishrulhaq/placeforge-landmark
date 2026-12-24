"""Hotel mesh against the lidar: blender -b --factory-startup -P tools/lidar_check.py -- . OUT_DIR
Rays go straight down on a 0.5 m grid; the first hit is set against the highest lidar return in the same cell."""
import json, math, os, sys
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]
PROJ, OUT = os.path.abspath(a[0]), a[1]
sys.argv = sys.argv[:sys.argv.index("--") + 1] + ["project=" + PROJ]
sys.path[:0] = [PROJ, os.path.join(os.path.dirname(PROJ), "placeforge-landmark", "engine")]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
import pf_core as pf
pf.init(PROJ)
import wings
wings.build_all()
X0, X1, Y0, Y1, S = -104.0, 56.0, -72.0, 72.0, 0.5
nx, ny = int((X1 - X0) / S), int((Y1 - Y0) / S)
d = np.load(os.path.join(PROJ, "data", "hotel_lidar.npz"))
xyz, cl = d["xyz"] / 100.0, d["cl"]
ix, iy = ((xyz[:, 0] - X0) / S).astype(int), ((xyz[:, 1] - Y0) / S).astype(int)
ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny) & (cl != 7) & (cl != 18)
L = np.full((ny, nx), -1e9)
np.maximum.at(L, (iy[ok], ix[ok]), xyz[ok, 2])
B_ = np.zeros((ny, nx), bool)
bld = ok & (cl == 6)
B_[iy[bld], ix[bld]] = True
M = np.full((ny, nx), np.nan)
W = np.full((ny, nx), -1, int)
trees = []
for o in bpy.data.objects:
    if o.type == "MESH":
        me = o.data
        trees.append((o.name, BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])))
for k, (n, t) in enumerate(trees):
    for j in range(ny):
        for i in range(nx):
            h = t.ray_cast(Vector((X0 + (i + .5) * S, Y0 + (j + .5) * S, 200)), Vector((0, 0, -1)))
            if h[0] is not None and not (M[j, i] >= h[0].z + 56):
                M[j, i], W[j, i] = h[0].z + 56, k
D = M - np.where(L > 0, L, np.nan)
np.savez_compressed(os.path.join(OUT, "lidar_check.npz"), M=M, L=L, W=W, B=B_, names=[n for n, _ in trees])
v = B_ & ~np.isnan(D)
q = np.abs(D[v])
print("LC cells %d, model covers %.1f%% of the building cells, median |dz| %.2f m, within 0.5 m %.1f%%, within 1 m %.1f%%, within 2 m %.1f%%" % (v.sum(), 100 * v.sum() / B_.sum(), np.median(q), 100 * (q < .5).mean(), 100 * (q < 1).mean(), 100 * (q < 2).mean()))
import re                                                   # the same inside the hotel's own plot (the box also holds neighbours)
src = open(os.path.join(PROJ, "landmark.py")).read()
PLOT = eval(re.search(r"^PLOT = (\[.*?\])$", src, re.S | re.M).group(1))
xx, yy = np.meshgrid(X0 + (np.arange(nx) + .5) * S, Y0 + (np.arange(ny) + .5) * S)
inp = np.zeros((ny, nx), bool)
for (xa, ya), (xb, yb) in zip(PLOT, PLOT[1:] + PLOT[:1]):
    if ya != yb:
        inp ^= ((ya > yy) != (yb > yy)) & (xx < (xb - xa) * (yy - ya) / (yb - ya) + xa)
w = v & inp
q = np.abs(D[w])
print("LC plot: %d cells, covered %.1f%%, median |dz| %.2f m, within 0.5 m %.1f%%, within 1 m %.1f%%, within 2 m %.1f%%" % (w.sum(), 100 * w.sum() / (B_ & inp).sum(), np.median(q), 100 * (q < .5).mean(), 100 * (q < 1).mean(), 100 * (q < 2).mean()))
for k, (n, _) in enumerate(trees):
    m = v & (W == k)
    if m.sum() > 50:
        e = D[m]
        print("LC %-36s %6d cells  median %+.2f  |median| %.2f  within 1 m %5.1f%%  top %.1f / %.1f" % (n, m.sum(), np.median(e), np.median(abs(e)), 100 * (abs(e) < 1).mean(), M[m].max(), L[m].max()))
