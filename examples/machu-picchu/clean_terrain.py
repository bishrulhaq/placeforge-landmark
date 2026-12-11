"""Clean the AWS terrarium heights for Machu Picchu (terrain.raw.json -> terrain.json, site_surface.json).

Run from this folder: python3 clean_terrain.py

1. Huayna Picchu. The tiles (SRTM-based, about 30 m cells, steep Andes) flatten the peak to +143 m over the pin
   (2,583 m) and put it about 150 m north of the summit. OpenStreetMap maps the peak as node 1696000048
   "Montana Huayna Picchu" (-13.1566647, -72.5459857) with ele=2693, and its summit ruins (way 942151351) beside it;
   Wikipedia gives the same 2,693 m (RESEARCH.md, HP). The pin's ground is 2,439.76 m in the tiles, so the summit is
   set to 2693 - 2439.76 = +253.2 m there, as a steep cone (slope 1.5 for 90 m, then 0.9) merged into the tiles with
   max(): only ground under the cone is raised. Huchuy Picchu (OSM node 3675820727, ele=2479) the same way, +39.2 m.
2. The citadel (SITE, shared with landmark.py through site.json): its ground is smoothed (gauss, 6 m) into
   site_surface.json, which landmark.py turns into stepped terraces; under the site the engine's ground is lowered
   2 m beneath that surface, fading out over the last 12 m inside the edge, so the terrace mesh always lies on top.
"""
import json, math
import numpy as np

PIN_ASL = 2439.76
PEAKS = [  # (x, y, top relative to the pin, steep slope, steep run, outer slope, y stretch)
    (-107.0, 712.0, 2693.0 - PIN_ASL, 1.5, 90.0, 0.9, 1.25),   # Huayna Picchu, OSM ele + Wikipedia 2,693 m
    (-185.0, 236.0, 2479.0 - PIN_ASL, 2.0, 30.0, 1.0, 1.0),    # Huchuy Picchu, OSM ele 2479
]
SITE = [(-130, 190), (-80, 195), (-20, 125), (30, 120), (70, 95), (115, 40), (120, -60), (200, -150), (185, -215),
        (120, -225), (80, -280), (20, -300), (-30, -260), (-40, -200), (-90, -150), (-120, -60), (-135, 40)]
DROP, FADE, SIGMA = 2.0, 12.0, 6.0
# the urban sector (landmark.py flattens its relief to 30 % for broad platforms): the ground goes under that too
URBAN = [(-100, 172), (-55, 182), (-15, 122), (30, 112), (58, 62), (60, -15), (75, -50), (100, -95), (60, -125),
         (35, -160), (10, -185), (-25, -180), (-40, -140), (-60, -80), (-110, -30), (-115, 40), (-110, 120)]
URBAN_FLAT, URBAN_FADE = 0.4, 25.0


def inside(p, x, y):
    c = False
    for i in range(len(p)):
        (x1, y1), (x2, y2) = p[i - 1], p[i]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def edge_dist(p, x, y):
    best = 1e9
    for i in range(len(p)):
        (x1, y1), (x2, y2) = p[i - 1], p[i]
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - x1 - t * dx, y - y1 - t * dy))
    return best


def peaks(G):
    z = np.array(G['z'], float).reshape(G['ny'], G['nx'])
    xs = G['x0'] + np.arange(G['nx']) * G['step']
    ys = G['y0'] + np.arange(G['ny']) * G['step']
    X, Y = np.meshgrid(xs, ys)
    for (px, py, top, s1, run, s2, ystr) in PEAKS:
        dx, dy = X - px, (Y - py) / ystr
        dx = np.where(dx < 0, dx * 1.35, dx * 0.9)       # Huayna Picchu: sheer west face, a long ridge down to the east (cc_06, cc_10)
        dy = np.where(dy < 0, dy * 1.1, dy)
        r = np.hypot(dx, dy) if ystr > 1.0 else np.hypot(X - px, Y - py)
        r = np.maximum(r - 4.0, 0.0)
        if ystr > 1.0:
            # Huayna Picchu is a sugarloaf, not a cone (user's photos 2026-12-11): a rounded, craggy top and walls
            # that steepen toward near-vertical (drop H * (r / R) ** 1.8 to R, slope 1.8 H / R = 2.8 there),
            # ribbed by gullies down the fall line, then the outer slope s2 below
            H, R = 205.0, 125.0
            ang = np.arctan2(dy, dx)
            rib = (np.sin(ang * 9.0 + r * 0.035) * 0.5 + np.sin(ang * 17.0 - r * 0.05) * 0.3 + np.sin(ang * 31.0 + r * 0.11) * 0.2) * 11.0 * np.clip((r - 45.0) / 30.0, 0, 1)
            # a BLUNT top (user, 2026-12-11, repeatedly: "the tip must not be sharp"): a broad rounded crown about 90 m
            # across that falls only 18 m, then near-vertical walls (slope about 2.5) down to H below the top
            RT, DT = 45.0, 18.0
            drop = np.where(r < RT, DT * (r / RT) ** 2, DT + (H - DT) * np.clip((r - RT) / (R - RT), 0, 1) ** 1.05)
            cone = np.where(r < R, top - drop + rib, top - H - s2 * (r - R))
        else:                                            # Huchuy Picchu: a blunt knoll too (user, 2026-12-11), crown 30 m across
            RT, DT = 15.0, 5.0
            cone = np.where(r < RT, top - DT * (r / RT) ** 2, np.where(r < RT + run, top - DT - s1 * (r - RT), top - DT - s1 * run - s2 * (r - RT - run)))
        z = np.maximum(z, cone)
    return z


def gauss(z, sig_cells):
    k = int(3 * sig_cells) + 1
    w = np.exp(-0.5 * (np.arange(-k, k + 1) / sig_cells) ** 2)
    w /= w.sum()
    p = np.pad(z, k, mode='edge')
    p = np.apply_along_axis(lambda v: np.convolve(v, w, 'valid'), 1, p)
    p = np.apply_along_axis(lambda v: np.convolve(v, w, 'valid'), 0, p)
    return p


d = json.load(open('terrain.raw.json'))
for key in ('fine', 'coarse'):
    G = d[key]
    z = peaks(G)
    if key == 'fine':
        s = gauss(z, SIGMA / G['step'])
        xs = G['x0'] + np.arange(G['nx']) * G['step']
        ys = G['y0'] + np.arange(G['ny']) * G['step']
        x0, x1 = min(p[0] for p in SITE) - 10, max(p[0] for p in SITE) + 10
        y0, y1 = min(p[1] for p in SITE) - 10, max(p[1] for p in SITE) + 10
        i0, i1 = int((x0 - G['x0']) / G['step']), int((x1 - G['x0']) / G['step']) + 1
        j0, j1 = int((y0 - G['y0']) / G['step']), int((y1 - G['y0']) / G['step']) + 1
        surf = s[j0:j1 + 1, i0:i1 + 1]
        json.dump({'x0': float(xs[i0]), 'y0': float(ys[j0]), 'step': G['step'], 'nx': int(i1 - i0 + 1),
                   'ny': int(j1 - j0 + 1), 'z': [round(float(v), 3) for v in surf.ravel()],
                   'note': 'smoothed ground (gauss 6 m) of the citadel, metres over the pin; landmark.py terraces it'},
                  open('site_surface.json', 'w'))
        ic, jc = int(round((-20.0 - G['x0']) / G['step'])), int(round((0.0 - G['y0']) / G['step']))
        zc = s[jc, ic]
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                x, y = xs[i], ys[j]
                if inside(SITE, x, y):
                    w = min(1.0, edge_dist(SITE, x, y) / FADE)
                    flat = s[j, i]
                    if inside(URBAN, x, y):
                        flat = s[j, i] + min(1.0, edge_dist(URBAN, x, y) / URBAN_FADE) * URBAN_FLAT * (zc - s[j, i])
                    low = min(z[j, i], s[j, i], flat) - DROP - (3.0 if inside(URBAN, x, y) else 0.0)   # town platforms step down to 3 m below the smooth surface
                    z[j, i] = z[j, i] * (1 - w) + low * w
    G['z'] = [round(float(v), 2) for v in z.ravel()]
json.dump({'pin_m': PIN_ASL, 'site': SITE, 'urban': URBAN, 'urban_flat': URBAN_FLAT, 'urban_fade': URBAN_FADE}, open('site.json', 'w'))
d['note'] = 'cleaned by clean_terrain.py (Huayna Picchu and Huchuy Picchu to their mapped heights, citadel lowered under the terraces)'
json.dump(d, open('terrain.json', 'w'))
G = d['fine']
z = np.array(G['z']).reshape(G['ny'], G['nx'])
at = lambda x, y: z[int(round((y - G['y0']) / G['step'])), int(round((x - G['x0']) / G['step']))]
print('Huayna Picchu %.1f m over the pin = %.1f m asl' % (at(-107, 712), at(-107, 712) + PIN_ASL))
print('Huchuy Picchu %.1f m = %.1f m asl' % (at(-185, 236), at(-185, 236) + PIN_ASL))
print('range', z.min(), z.max())
