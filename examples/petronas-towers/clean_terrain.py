# Put this file in <project>/map/ and run it from there: cd <project>/map && python3 clean_terrain.py
# Run it once, after `pf terrain`: rename the raw map/terrain.json to map/terrain.broken.json first. It reads
# terrain.broken.json and writes terrain.json. Then run `pf assets`. It needs numpy and scipy.
"""Clean the AWS terrarium heights for central Kuala Lumpur.
1. Points more than 12 m under the pin are tile faults (raw minimum -149.6 m), with a 10 m margin round each: replaced by
   the median of good neighbours.
2. An 80 m 20th-percentile filter removes roof heights (the tiles carry the city's roofs; bare ground is the low end).
3. Fine grid only: the city round KLCC is flat (the old Selangor Turf Club ground), but the tiles still carry blocks of
   tall buildings as 20 to 37 m "hills". Heights are capped at 8 m everywhere except on the hill to the south-west
   (Bukit Nanas and the rise behind it: the one connected high area holding the point (-420, -650)).
4. A box blur (30 m fine, 120 m coarse), then the fine grid is shifted so the ring 160 to 400 m from the pin lies at 0
   on its median, and the KLCC plot round the two towers is held at 0 (the level landmark.py builds on) inside 160 m,
   blending out to 260 m."""
import json
import numpy as np
from scipy import ndimage

d = json.load(open('terrain.broken.json'))


def clean(G, blur_m, fine=True, shift=0.0):
    nx, ny, st = G['nx'], G['ny'], G['step']
    z = np.array(G['z'], float).reshape(ny, nx)
    bad = ndimage.binary_dilation(z < -12, iterations=2)
    out = z.copy()
    for j, i in zip(*np.nonzero(bad)):
        sl = (slice(max(0, j - 8), j + 9), slice(max(0, i - 8), i + 9))
        ok = z[sl][~bad[sl]]
        out[j, i] = float(np.median(ok)) if ok.size else 0.0
    out = ndimage.percentile_filter(out, 20, size=max(3, int(80 / st) | 1))
    xs = G['x0'] + np.arange(nx) * st
    ys = G['y0'] + np.arange(ny) * st
    X, Y = np.meshgrid(xs, ys)
    R = np.hypot(X, Y)
    if fine:
        hill, n = ndimage.label(ndimage.binary_dilation(out > 12, iterations=4))
        jj, ii = int((-650 - G['y0']) / st), int((-420 - G['x0']) / st)
        keep = (hill == hill[jj, ii]) if hill[jj, ii] else np.zeros_like(out, bool)
        keep = ndimage.gaussian_filter(keep.astype(float), 6)
        out = np.minimum(out, 8.0) * (1 - keep) + out * keep
    out = ndimage.uniform_filter(out, size=max(1, int(blur_m / st)) | 1, mode='nearest')
    out = ndimage.uniform_filter(out, size=max(1, int(blur_m / st)) | 1, mode='nearest')
    if fine:
        shift = float(np.median(out[(R > 160) & (R < 400)]))
    out -= shift
    if fine:
        w = np.clip((R - 160.0) / 100.0, 0.0, 1.0)
        out = out * (w * w * (3 - 2 * w))
    G['z'] = [round(float(v), 2) for v in out.reshape(-1)]
    return int(bad.sum()), shift


nb, sh = clean(d['fine'], 30.0)
nc, _ = clean(d['coarse'], 120.0, fine=False, shift=sh)      # the same shift, so the two grids agree
json.dump(d, open('terrain.json', 'w'))
z = np.array(d['fine']['z'])
print('faults fixed: fine %d, coarse %d; shift %.1f m; fine range %.1f .. %.1f m' % (nb, nc, sh, z.min(), z.max()))
