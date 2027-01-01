# Run from <project>/map after `pf terrain`: reads terrain.broken.json (the raw tiles), writes terrain.json.
"""Clean the AWS terrarium heights for Sydney Harbour (terrain.broken.json -> terrain.json).
The raw tiles carry roof heights (24 m "ground" on the Opera House roof at the pin), a -207 m fault and harbour water
between -3 and +1 m. Steps:
1. Back to metres above sea level (the raw grid is relative to the pin's tile value, pin_m).
2. Water cells (every mapped water polygon: Port Jackson, Sydney Harbour, Farm Cove...) are set to sea level, 0 m.
3. Land: faults under -3 m replaced, buildings stripped by a grey opening (45 m fine, 120 m coarse), then smoothed;
   land is kept at least 1.0 m above the sea.
4. Bennelong Point (the Opera House podium, forecourt and broadwalk) is held flat at 3.0 m above sea level, the
   broadwalk level read off cc_38 (3 m over the water), blending out over 40 m.
5. The new reference: z = 0 is 3.0 m above sea level (pin_m = 3.0). The harbour surface lies at z = -3.0."""
import json, math
import numpy as np
from scipy import ndimage
from matplotlib.path import Path

REF = 3.0
d = json.load(open('terrain.broken.json'))
osm = json.load(open('osm.json'))
polys = [w['p'] for w in osm['water']] + [w['p'] for w in osm['far']['water']]
paths = [Path(np.array(p)) for p in polys if len(p) >= 3]
A = math.radians(13.5)

def mask_water(G):
    xs = G['x0'] + np.arange(G['nx']) * G['step']
    ys = G['y0'] + np.arange(G['ny']) * G['step']
    X, Y = np.meshgrid(xs, ys)
    pts = np.c_[X.ravel(), Y.ravel()]
    m = np.zeros(len(pts), bool)
    for p in paths:
        bb = p.get_extents()
        sel = (pts[:, 0] >= bb.x0) & (pts[:, 0] <= bb.x1) & (pts[:, 1] >= bb.y0) & (pts[:, 1] <= bb.y1) & ~m
        if sel.any():
            m[sel] |= p.contains_points(pts[sel])
    return m.reshape(G['ny'], G['nx']), X, Y

def clean(G, open_m, blur_m):
    z = np.array(G['z'], float).reshape(G['ny'], G['nx']) + d['pin_m']
    wet, X, Y = mask_water(G)
    land = ~wet
    bad = land & (z < -3)
    med = ndimage.median_filter(np.where(bad, np.nan_to_num(z), z), size=7)
    z = np.where(bad, med, z)
    # fill water with nearby land so the opening and the blur do not drag the shore down
    zl = z.copy()
    idx = ndimage.distance_transform_edt(wet, return_distances=False, return_indices=True)
    zl = zl[idx[0], idx[1]]
    k = max(3, int(round(open_m / G['step'])) | 1)
    zl = ndimage.grey_opening(zl, size=(k, k))
    zl = ndimage.gaussian_filter(zl, sigma=blur_m / G['step'])
    zl = np.maximum(zl, 1.0)
    # Bennelong Point: hold the podium plot flat at the broadwalk level
    U = X * math.sin(A) + Y * math.cos(A)
    V = X * math.cos(A) - Y * math.sin(A)
    du = np.maximum(np.maximum(np.where((V > -105) & (V < 70), -180, -130) - U, U - 120), 0)
    dv = np.maximum(np.maximum(-75 - V, V - 75), 0)
    w = np.clip(np.hypot(du, dv) / 40.0, 0, 1)
    zl = zl * w + REF * (1 - w)
    out = np.where(wet, 0.0, zl) - REF
    G['z'] = [round(float(v), 2) for v in out.ravel()]
    return out, wet

f, wf = clean(d['fine'], 45.0, 12.0)
c, wc = clean(d['coarse'], 120.0, 50.0)
d['pin_m'] = REF
d['note'] = 'cleaned by map/clean_terrain.py: water at sea level, roofs stripped (grey opening), Bennelong Point flat at 3 m ASL; z = metres above sea - 3'
json.dump(d, open('terrain.json', 'w'))
G = d['fine']
at = lambda x, y: f[int((y - G['y0']) / 5), int((x - G['x0']) / 5)] + REF
print('wet share fine', round(wf.mean(), 3), 'coarse', round(wc.mean(), 3))
print('land range ASL', round(float(f[~wf].min() + REF), 1), round(float(f[~wf].max() + REF), 1))
for p in [(0, 0), (0, -100), (-20, -150), (200, 300), (-500, 400), (-400, -300), (-800, -700), (300, -800), (-700, 700), (-600, 250)]:
    print(p, round(float(at(*p)), 1))
