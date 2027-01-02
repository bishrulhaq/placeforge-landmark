"""python3 tools_terrain.py P: level the temple terrace and Kandy Lake in P/map/terrain.json, write P/levels.json.
The open elevation tiles carry trees and roofs in this valley. Heights are then measured from the terrace (0 m)."""
import json, math, os, shutil, sys
os.chdir(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
if not os.path.exists('map/terrain_orig.json'): shutil.copy('map/terrain.json', 'map/terrain_orig.json')
d = json.load(open('map/terrain_orig.json')); m = json.load(open('map/osm.json'))
lakes = [o['p'] for o in m['water'] if o.get('name') == 'Kandy Lake' or o['k'] == 'moat']
def inside(p, x, y):
    c = False
    for a, b in zip(p, p[1:] + p[:1]):
        if (a[1] > y) != (b[1] > y) and x < a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]): c = not c
    return c
def segd(x, y, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]; t = max(0, min(1, ((x-a[0])*dx+(y-a[1])*dy)/((dx*dx+dy*dy) or 1)))
    return math.hypot(x-a[0]-t*dx, y-a[1]-t*dy)
g = d['fine']
vals = sorted(g['z'][j*g['nx']+i] for j in range(g['ny']) for i in range(g['nx'])
              if any(inside(p, g['x0']+i*g['step'], g['y0']+j*g['step']) for p in lakes))
L = round(vals[int(len(vals)*0.3)], 2); Z = round(L + 1.8, 2)
print('lake', L, 'terrace', Z)
for k in ('fine', 'coarse'):
    g = d[k]
    for j in range(g['ny']):
        y = g['y0'] + j*g['step']
        if not -320 < y < 260: continue
        for i in range(g['nx']):
            x = g['x0'] + i*g['step']
            if not -480 < x < 620: continue
            n = j*g['nx']+i; z = g['z'][n]
            if any(inside(p, x, y) for p in lakes): g['z'][n] = L; continue
            # the shore: a low bank just over the water
            ds = min(segd(x, y, a, b) for p in lakes[:] for a, b in zip(p, p[1:]+p[:1]))
            if ds < 22:
                t = max(0, min(1, (ds-10)/12)); z = (Z-0.4 if z < Z+6 else min(z, Z+4))*(1-t) + z*t
            # the terrace: the temple, the palace and the open ground before it
            dx = max(-235-x, x-62, 0); dy = max(-62-y, y-172, 0); r = math.hypot(dx, dy)
            if r < 45:
                t = max(0, min(1, r/45)); t = t*t*(3-2*t); z = Z*(1-t) + z*t
            g['z'][n] = round(z, 2)
# heights are measured from the temple terrace: it becomes 0
for k in ('fine', 'coarse'):
    d[k]['z'] = [round(v - Z, 2) for v in d[k]['z']]
d['pin_m'] = d['pin_m'] + Z
L, Z = round(L - Z, 2), 0.0
json.dump(d, open('map/terrain.json', 'w'))
json.dump({'lake': L, 'terrace': Z}, open('levels.json', 'w'))
