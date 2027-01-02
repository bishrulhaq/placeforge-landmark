# The Rock-Hewn Churches of Lalibela, Ethiopia

![The northern group as a miniature by day, in rain, in the evening and at night](media/looks.webp)

These churches were cut downwards out of solid red rock. This is the northern group, with Bete Medhane Alem,
33.5 m long, in its deep courtyard. Beside it are Bete Maryam, Bete Meskel, Bete Danagel, Bete Golgotha and
Bete Mikael, joined by trenches, steps and tunnel doors. The two big shelter roofs of 2008 stand over them.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.
It is a living place of worship. Pilgrims are shown on the ground and on steps only.

The Church of Saint George, about 400 m away, has its own example.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 P/prep.py
python3 bin/pf assets P
python3 bin/pf web P
```

`prep.py` cuts the courtyards into the ground. Run it after `pf terrain` and before `pf web`.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `prep.py` | The courtyards, trenches and ground heights |
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The churches, the rock, the shelters, the town and the people |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Figures and sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The insides are not modelled.
- Bete Maryam and the smaller churches are simpler than the real ones, and have no published sizes here.
- Courtyard depths, trench shapes and shelter heights were judged from photos.
- The shelter roofs hide much of the churches from above. Look from the courtyard or from the edge under them.
- Houses away from the map data are placed by the model, not surveyed.
- No licensed photo newer than 2018 was found.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
