# Fushimi Inari Taisha, Kyoto

![Fushimi Inari Taisha as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The shrine at the foot of Mount Inari: the vermilion Romon gate of 1589 behind its big torii, and the paths of gates up the hill.
The model has 1,457 gates along those paths. Of these, 783 are in the two Senbon Torii rows. The whole mountain is said to have about 10,000.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 bin/pf heights P
python3 bin/pf assets P
python3 bin/pf web P
```

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `torii.py` | One torii, built once and then repeated |
| `kanji.py` | The brush strokes for the writing on the gates |
| `routes.py` | The torii paths, taken from the map |
| `landmark.py` | The Romon, the big torii, and the code for everything round them |
| `neighbours.py` | Calls the code for the halls, paths and forest |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | Figures, sources and estimates |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Heights are estimates from photos. Only the plan and the paths are mapped.
- The inside of the halls is not modelled, and the small sub-shrines are simplified.
- Only a part of the way up the mountain is inside the model.
- The writing on the gates is only "dedicated", a date and "built". No donor names.
- The kimono figures and the trees are simple shapes.
- The page draws the vermilion a little darker than it looks in sunlit photos.
- City buildings are mapped outlines with typical Kyoto colours.

Map data © OpenStreetMap contributors. Elevation: GSI Japan. Building heights: Project PLATEAU, MLIT Japan (CC BY 4.0).
The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
