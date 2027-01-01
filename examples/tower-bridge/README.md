# Tower Bridge, London

![Tower Bridge as a miniature by day, in autumn, in snow and at night](media/looks.webp)

Towers 65 m tall and 82 m apart, with the road at 9 m and the walkways at 40 to 45 m. The axis, towers and abutments stand where OpenStreetMap has them.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 P/join_river.py
python3 bin/pf assets P
python3 bin/pf web P
```

`join_river.py` needs shapely (`pip install shapely`). Run it after every `pf map`: the Thames is mapped in four pieces here, and the joins show on the water.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The landmark |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `join_river.py` | Joins the mapped pieces of the Thames |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The bridge does not open.
- `check movers` still finds 4 walker positions in the water.
- City buildings are mapped outlines with typical London colours.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
