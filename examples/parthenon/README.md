# The Parthenon, Athens

![The Parthenon as a miniature by day, in autumn, in winter and at night](media/looks.webp)

The ruin as it stood in late 2026, on top of the Acropolis. The stylobate is 69.5 x 30.88 m and the columns
are 10.43 m tall. Around it: the walls and rock, the Propylaea, the Temple of Athena Nike, the Erechtheion,
two theatres on the south slope and the city.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## What you see of today

- The gaps in the south side, the broken gables and the open roof.
- No scaffolding outside the west front. It was taken down for good in June 2026.
- A frame still standing inside, behind the western columns.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 bin/pf relief P
python3 bin/pf assets P
python3 bin/pf web P
```

Then open `P/web/index.html`.

The open elevation tiles make the Acropolis a smooth hill. `landmark.py` cuts it back to a flat top with sheer
sides, and shapes the two theatres, while the scene is built.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The temple, the rock and the other monuments |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | Sizes, what stands today, sources and guesses |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- No sculpture: the metopes and the gable figures are plain stone.
- The slight curve of the steps and the inward lean of the columns are not modelled.
- The other monuments are simplified, and their sizes are by eye.
- The heights of the rock and the walls are by eye.
- City buildings are mapped outlines with typical Athens colours.

Map data © OpenStreetMap contributors.
