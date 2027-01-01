# Florence Cathedral, Italy

![Florence Cathedral as a miniature by day, in autumn, in snow and at night](media/looks.webp)

Santa Maria del Fiore with Brunelleschi's brick dome, Giotto's bell tower of about 85 m and the Baptistery of San Giovanni. The top of the cross on the dome is 114.5 m above the ground. The white, green and pink marble panels are built as real shapes, not painted on.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

This gives flat ground with no hills.

The old town is flat in the model on purpose. The open height tiles were wrong there. The published page also shows the hills around the city. For that, run `pf terrain`, set every height within 1.2 km of the pin to zero in `map/terrain.json`, keep only its coarse grid, then run `pf relief`.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The cathedral, bell tower, Baptistery, three towers and domes nearby, tiled roofs and the crowds |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Figures and their sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The carvings and statues on the front are very much simpler than the real ones.
- The mosaics over the doors and the doors themselves are plain colour.
- The heights of the parts between the ground and the top were judged from photos.
- The inside is not modelled.
- City buildings are mapped outlines with typical Florence colours. Their heights are often guessed.
- The bridges over the Arno are simple slabs.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
