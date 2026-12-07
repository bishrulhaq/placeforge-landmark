# Put this file in <project>/map/ and run it from there: cd <project>/map && python3 clean_terrain.py
# Run it once, after `pf terrain`: rename the raw map/terrain.json to map/terrain.raw.json first. It reads
# terrain.raw.json (the tiles as fetched) and writes terrain.json. Then run `pf assets`.
"""Clean the AWS terrarium heights round the Colosseum (terrain.raw.json -> terrain.json).

1. The tiles are a surface model: the Colosseum itself shows as a ring bump with a bowl inside it (from -11 m to
   +10 m round the pin). A box blur (60 m fine, 160 m coarse) takes the building out; the level is then shifted so
   the median ring 100 to 170 m from the pin (the paved piazza round the building) sits at 0.
2. The building and its travertine pavement (17.50 m wide, Platner and Ashby) are held flat at 0 out to 22 m past
   the outer wall, and blend back into the hills (Oppian to the north, Caelian to the south) over 70 m.
3. The arena is dug out: the hypogeum walls "stand on a brick pavement and are from 5.50 to 6.08 metres high"
   (Platner and Ashby), so the pit floor lies at -6.1 m under the arena rim (the arena ellipse is 86 x 54 m).
   The pit edge cells are hidden under the podium wall that landmark.py builds.
"""
import json, math, statistics

CX, CY, BRG = -3.06, 1.05, 108.58          # ellipse centre and major-axis bearing, fitted to the OSM outline
A, B = 94.0, 78.0                          # outer wall semi-axes: 188 x 156 m (Platner and Ashby)
AA, AB = 43.0, 27.0                        # arena semi-axes: 86 x 54 m (Platner and Ashby)
PIT = -6.1
ux, uy = math.sin(math.radians(BRG)), math.cos(math.radians(BRG))

def local(x, y):
    dx, dy = x - CX, y - CY
    return dx * ux + dy * uy, -dx * uy + dy * ux

def out_dist(x, y, a, b):
    """Rough distance in metres outside the ellipse (a, b); negative inside."""
    u, v = local(x, y)
    s = math.sqrt((u / a) ** 2 + (v / b) ** 2)
    r = math.hypot(u, v)
    return r - r / s if s > 1e-6 else -min(a, b)

d = json.load(open('terrain.raw.json'))

def blur(G, m):
    nx, ny, z = G['nx'], G['ny'], list(G['z'])
    r = max(1, int(m / G['step'] / 2))
    for _ in range(2):
        t = z[:]
        for j in range(ny):
            row = t[j * nx:(j + 1) * nx]; pre = [0.0]
            for v in row: pre.append(pre[-1] + v)
            for i in range(nx):
                a, b = max(0, i - r), min(nx - 1, i + r)
                z[j * nx + i] = (pre[b + 1] - pre[a]) / (b - a + 1)
        t = z[:]
        for i in range(nx):
            col = [t[j * nx + i] for j in range(ny)]; pre = [0.0]
            for v in col: pre.append(pre[-1] + v)
            for j in range(ny):
                a, b = max(0, j - r), min(ny - 1, j + r)
                z[j * nx + i] = (pre[b + 1] - pre[a]) / (b - a + 1)
    return z

def at(G, z, x, y):
    i = int(round((x - G['x0']) / G['step'])); j = int(round((y - G['y0']) / G['step']))
    return z[j * G['nx'] + i]

F = d['fine']
zf = blur(F, 60.0)
ring = [at(F, zf, r * math.cos(t * math.pi / 36), r * math.sin(t * math.pi / 36)) for r in (100, 120, 140, 160, 170) for t in range(72)]
shift = -statistics.median(ring)
print('shift', round(shift, 2))

def finish(G, z):
    out = []
    for j in range(G['ny']):
        for i in range(G['nx']):
            x, y = G['x0'] + i * G['step'], G['y0'] + j * G['step']
            v = z[j * G['nx'] + i] + shift
            o = out_dist(x, y, A, B) - 22.0
            w = 0.0 if o <= 0 else min(1.0, o / 70.0)
            w = w * w * (3 - 2 * w)
            v = v * w
            u, vv = local(x, y)
            s = math.sqrt((u / (AA + 1.5)) ** 2 + (vv / (AB + 1.5)) ** 2)
            if s < 1.0:
                v = PIT
            out.append(round(v, 2))
    G['z'] = out
    if 'bed' in G:
        G['bed'] = out[:]

finish(F, zf)
C = d['coarse']
finish(C, blur(C, 160.0))
d['note'] = 'cleaned by clean_terrain.py (building blurred out, plot held at 0, arena pit dug to -6.1 m)'
json.dump(d, open('terrain.json', 'w'))
G = d['fine']
print('E-W', [round(at(G, G['z'], x, 0), 1) for x in range(-300, 301, 25)])
print('N-S', [round(at(G, G['z'], 0, y), 1) for y in range(-300, 301, 25)])
print('range', min(G['z']), max(G['z']))
