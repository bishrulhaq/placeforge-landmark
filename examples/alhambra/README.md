# Alhambra, Granada

![The Alhambra as a miniature by day, in autumn, in snow and at night](media/looks.webp)

Red towers and walls on a wooded ridge above the Darro, with the Palace of Charles V, the church of Santa María,
the palace courts, the Alcazaba and the Generalife. The Sierra Nevada stands behind.

The page opens in summer. In real winter many of the elms on the slope are bare: choose "Winter, no snow" in the
Season menu to see that.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 P/dem.py
python3 bin/pf relief P
python3 bin/pf assets P
python3 bin/pf web P
```

`dem.py` swaps the open elevation tiles for Spain's 5 m laser survey. Do not skip it: the open tiles flatten the hill.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The landmark |
| `plan.json` | Outlines of the walls, towers and halls, from OpenStreetMap |
| `dem.py` | Fetches the survey heights |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Figures and their sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Inside the palaces there is no carved plaster and no tilework.
- The fountain in the Court of the Lions is a plain basin. The lions are not modelled.
- Most tower heights and all windows are judged by eye from photos.
- The Generalife and its gardens are simpler than the real ones.
- The small bridges over the Darro are flat decks at road level.
- The trees are simple shapes. The mix of trees on the slope is judged by eye.
- The Partal portico has plain arches and a simple lozenge net, not its real carving.
- City buildings are mapped outlines with typical Granada colours.

Map data © OpenStreetMap contributors. Elevation: IGN-CNIG MDT05 (CC BY 4.0) and AWS Terrain Tiles. Land cover:
ESA WorldCover 2021 (CC BY 4.0). The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
