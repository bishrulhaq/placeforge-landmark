# Put this file in <project>/map/ and run it from there: cd <project>/map && python3 clean_terrain.py
# Run it once, after `pf terrain`: rename the raw map/terrain.json to map/terrain.broken.json first. It reads
# terrain.broken.json and writes terrain.json. Then run `pf assets`.
"""Clean the AWS terrarium heights for Agra (terrain.broken.json -> terrain.json).
1. Points more than 30 m under the pin are tile faults (min -3359 m): replaced by the median of their good neighbours.
2. A box blur (35 m fine, 120 m coarse): the tiles carry +/- 7 m of noise and roof heights on this flat river plain.
3. The walled complex (garden, terrace, forecourt) is held at 0, the level landmark.py builds on, and blends out over
   40 m; right north of the terrace the bank lies 8.7 m under the terrace top (TZ = 1 m, so at -7.7 m) and falls on
   to the river over 60 m, so the riverfront platform shows
   ("The entire complex sits on a platform measuring 300 metres ... and 8.7 metres (28.5 ft) in height on the banks
   of the Yamuna river", Wikipedia)."""
import json, statistics
d = json.load(open('terrain.broken.json'))
AX, TY1 = -1.0, 52.5
RECT = (AX - 158.0, -520.0, AX + 158.0, TY1)

def clean(G, blur_m):
    nx, ny, z = G['nx'], G['ny'], list(G['z'])
    bad = [v < -30 for v in z]
    for j in range(ny):
        for i in range(nx):
            if bad[j * nx + i]:
                nb = [z[jj * nx + ii] for jj in range(max(0, j - 3), min(ny, j + 4)) for ii in range(max(0, i - 3), min(nx, i + 4)) if not bad[jj * nx + ii]]
                z[j * nx + i] = statistics.median(nb) if nb else 0.0
    r = max(1, int(blur_m / G['step'] / 2))
    for _ in range(2):                                   # separable box blur, twice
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
    for j in range(ny):
        for i in range(nx):
            x, y = G['x0'] + i * G['step'], G['y0'] + j * G['step']
            dx = max(RECT[0] - x, 0, x - RECT[2]); dyS = max(RECT[1] - y, 0); dyN = max(y - RECT[3], 0)
            if dyN > 0 and RECT[0] - 40 < x < RECT[2] + 40:
                w = min(1.0, dyN / 30.0)                   # the riverfront: a quick fall from the terrace
            else:
                w = min(1.0, (dx * dx + dyS * dyS + dyN * dyN) ** 0.5 / 40.0)
            k = j * nx + i
            z[k] = z[k] * w if z[k] < 0 or w < 1 else z[k]
            if dyN > 0 and RECT[0] - 40 < x < RECT[2] + 40:
                z[k] = min(z[k], -7.7 - 3.0 * min(1.0, dyN / 60.0))   # the bank at the wall's foot, never a hump
    G['z'] = [round(v, 2) for v in z]

clean(d['fine'], 35.0)
clean(d['coarse'], 120.0)
d['note'] = 'cleaned by clean_terrain.py (faults replaced, blurred, complex held flat)'
json.dump(d, open('terrain.json', 'w'))
G = d['fine']; nx = G['nx']
at = lambda x, y: G['z'][int((y - G['y0']) / 5) * nx + int((x - G['x0']) / 5)]
print('axis profile', [round(at(-1, y), 1) for y in range(-600, 700, 50)])
print('range', min(G['z']), max(G['z']))
