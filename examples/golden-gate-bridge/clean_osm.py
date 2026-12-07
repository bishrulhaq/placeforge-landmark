# Run after every `pf map`, from <project>/map: python3 clean_osm.py
"""Two land-cover polygons are larger than 5 km2: a 28.8 km2 scrub multipolygon over the Marin Headlands and the
6 km2 Presidio park outline. The engine cuts every flat layer to 8 m edges to lay it on the terrain, and these two
turned 12,305 area faces into 20.8 million (488 s) in the first build. They are taken out; place.json region.ground
gives the bare hills the headlands' grass-and-scrub colours instead. A copy of the original is kept as osm.full.json."""
import json, os
src = 'osm.full.json' if os.path.exists('osm.full.json') else 'osm.json'
d = json.load(open(src))
if src == 'osm.json':
    json.dump(d, open('osm.full.json', 'w'))

def area(p):
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2

n0 = len(d['areas'])
d['areas'] = [a for a in d['areas'] if area(a['p']) < 5e6]
f = d.get('far') or {}
m0 = len(f.get('areas', []))
if f.get('areas'):
    f['areas'] = [a for a in f['areas'] if area(a['p']) < 5e6]
json.dump(d, open('osm.json', 'w'))
print('areas dropped: near %d, far %d' % (n0 - len(d['areas']), m0 - len(f.get('areas', []))))
