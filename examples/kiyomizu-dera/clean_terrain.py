"""Recreate the local cliff correction from the untouched Terrain Tiles grid.
Run from the project folder after `pf terrain`, with the untouched grid renamed to map/original.json."""
import json
from pathlib import Path

p=Path(__file__).parent
cfg=json.loads((p/'place.json').read_text())
d=json.loads((p/'map/original.json').read_text())
d.update(lat=cfg['lat'],lon=cfg['lon'],pin_m=d['pin_m']+14)
for g in (d['fine'],d['coarse']):
 g['x0']-=50
 g['y0']-=60
 for i,v in enumerate(g['z']):
  x=g['x0']+i%g['nx']*g['step']
  y=g['y0']+i//g['nx']*g['step']
  a=x*.988+y*.155;b=y*.988-x*.155
  # Correct the smoothed cliff below the stage, blending back to terrain tiles.
  w=max(0,min(1,(34-abs(a))/12,(30-b)/13,(b+46)/15))
  z=.45-11.2*max(0,min(1,(-b-5)/15))
  g['z'][i]=round((v-14)*(1-w)+w*z,3)
(p/'map/terrain.json').write_text(json.dumps(d,separators=(',',':')))
