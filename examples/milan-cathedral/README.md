# Milan Cathedral, Milan

![Milan Cathedral as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The Duomo di Milano, with its marble front, 135 spires and the golden Madonnina 108.5 m above the ground.
The square, the Galleria arch and glass roof, the porticoes and the trams are modelled round it.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

Central Milan is flat, so the ground is flat and `pf terrain` is not used.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The cathedral |
| `neighbours.py` | The Galleria, porticoes, square, monument, lamps and trams |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | Figures and their sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The carved figures and reliefs are simple shapes. The real cathedral has far more carving.
- The front is less deep than in photos, and its marble looks paler and more even.
- The open gables along the top of the front are simpler than the real ones, with less tracery.
- The heights of the spires and of the parts of the front were judged by eye from photos.
- Scaffolding seen in some photos is left out. The inside is not modelled.
- City buildings are mapped outlines with typical Milan colours.
- The trams are simple models and run back and forth on one mapped track.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
