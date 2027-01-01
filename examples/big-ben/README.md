# Big Ben (Elizabeth Tower), London

![Big Ben (Elizabeth Tower) as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The 96 m clock tower with the Palace of Westminster, Westminster Bridge and the streets behind. The clocks show the real time in London.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Measured against the published figures

| What | Published | Model |
|---|---|---|
| Height to the tip | 96.0 m | 96.0 m |
| Tower width at 47 m | 12.0 m | 12.2 m |
| Dial, across | 6.9 m | 6.9 m |
| Dial centre, height | 54.9 m | 54.9 m |

From `pf verify`. The sources are in `place.json` under `facts`.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 bin/pf assets P
python3 bin/pf web P
```

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `landmark.py` | The landmark |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `neighbours.py` | The buildings and sights around it |
| `palace.py` | The Palace of Westminster |
| `palace_plan.json` | Its floor plan as blocks, written by `make_palace_plan.py` |
| `make_palace_plan.py` | Works the plan out from the map |
| `town.py` | The streets in stone and brick |
| `RESEARCH.md` | Published figures and sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Victoria Tower, the Central Tower and Westminster Hall are simplified.
- The [research notes](RESEARCH.md) list which small details are estimates.

Map data © OpenStreetMap contributors.
Elevation: AWS Terrain Tiles (Mapzen / Tilezen). The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
