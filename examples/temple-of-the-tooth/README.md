# Temple of the Sacred Tooth Relic, Kandy

![Sri Dalada Maligawa as a miniature by day, in rain, at sunset and at night. No snow: Kandy is in the tropics](media/looks.webp)

Sri Dalada Maligawa stands beside Kandy Lake. This scene has the white eight sided Paththirippuwa in its moat, the golden canopy
over the inner shrine, the cloud wall with its lamp holes, the lake with its island and Queen's Bath, and the old palace buildings.

The pictures come from the interactive page. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 P/tools_terrain.py P
python3 bin/pf relief P
python3 P/tools_relief.py P
python3 bin/pf assets P
cp P/flag_buddhist.png P/assets/
python3 P/tools_white.py P
python3 bin/pf web P
python3 P/tools_trees.py P
```

`python3 P/tools_terrain.py` levels the temple ground and the lake, because the open elevation tiles are rough here.
`python3 P/tools_relief.py` mends a few bad height points far off, which drew a false needle on the skyline.
`python3 P/tools_white.py` dresses the visitors in white.
`python3 P/tools_trees.py` gives the trees mixed greens. Run it again after each `pf web`.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The temple: octagon, shrine and canopy, ranges, gate |
| `neighbours.py` | Cloud wall, moat walls, island, Queen's Bath, audience hall, palace, grounds, forest |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `tools_terrain.py` | Levels the temple ground and the lake |
| `tools_relief.py` | Mends bad far heights |
| `tools_white.py` | Repaints the visitors' clothes white |
| `tools_trees.py` | Mixed, darker tree greens in the Photo look |
| `flag_buddhist.png` | The Buddhist flag on the poles (copy it to `P/assets/`) |
| `RESEARCH.md` | Figures and their sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Only the canopy area and the cloud wall length are published. All heights are read from photos.
- The carvings, the stone elephants and the painted insides are not modelled. The inside is not shown.
- The roofs and walls behind the octagon are simpler than the real ones.
- Lake and temple levels were set by hand, so they are not surveyed levels.
- City buildings are mapped outlines with typical Sri Lankan colours.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
