# Run once after `pf terrain`, from <project>/map: rename map/terrain.json to map/terrain.raw.json first.
"""Golden Gate: the pin (mid span) stands over the strait, so the tiles' ground at the pin is the sea floor
(-94.29 m). The engine measures every height from the pin's ground, which would put the sea surface 94 m up.
Here heights are moved back to mean sea level (pin_m 0), and everything under the sea (bathymetry, down to
-114 m) is held at -3 m, just under the water surface, as the engine's river bed is."""
import json
d = json.load(open('terrain.raw.json'))
pin = float(d['pin_m'])
for k in ('fine', 'coarse'):
    g = d[k]
    g['z'] = [round(max(-3.0, v + pin), 2) for v in g['z']]
d['pin_m'] = 0.0
d['note'] = 'heights above mean sea level; sea floor held at -3 m (clean_terrain.py)'
json.dump(d, open('terrain.json', 'w'), separators=(',', ':'))
z = d['fine']['z']
print('fine grid: %.1f to %.1f m above sea' % (min(z), max(z)))
