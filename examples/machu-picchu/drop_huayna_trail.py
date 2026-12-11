"""Drop the Huayna Picchu trail from osm.json (kept whole in osm.with_trail.json): the foot ways that lie mostly north
of the Sacred Rock (y > 215 m). From the ruins the trail is hidden in the growth (user's reference photos, 2026-12-11),
and drawn as a pale road it read as a white zigzag on the peak. Rerun after every `pf map`."""
import json
o = json.load(open('osm.with_trail.json'))
o['roads'] = [r for r in o['roads'] if not (r.get('k') in ('footway', 'path', 'steps') and sum(q[1] for q in r['p']) / len(r['p']) > 215)]
json.dump(o, open('osm.json', 'w'))
