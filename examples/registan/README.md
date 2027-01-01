# The Registan, Samarkand

![The Registan as a miniature by day, in autumn, in snow and at night](media/looks.webp)

Three madrasas round one square: Ulugh Beg to the west, Tilya-Kori to the north and Sher-Dor to the east. The minarets
are about 33 m high. Sher-Dor has two ribbed domes and two tigers over its door. Tilya-Kori has a tall blue dome.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is flat. The madrasas stand on low terraces so that the square sits below them.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The three madrasas, the square and the Chorsu dome |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Figures and where they come from |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The tile patterns are simpler than the real ones. The writing is an abstract pattern, not real text.
- The tigers, deer and suns are flat shapes.
- Courtyards are simplified and the insides are not modelled.
- Published portal heights do not agree with the photos. The model follows the photos.
- City buildings are mapped outlines with typical local colours.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
