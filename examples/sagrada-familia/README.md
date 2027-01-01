# Sagrada Família, Barcelona

![Sagrada Família as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The basilica as it stood in November 2026. The Tower of Jesus Christ and its cross reach 172.5 m. Fourteen of
the planned eighteen towers stand. The four Glory towers are not built, and three cranes are still on the site.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

Then open `P/web/index.html`. The Pond view is the well known picture from the park on the Nativity side.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The landmark |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | Figures, sources and the date of the evidence |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- There are no statues. The Nativity carving is shown as smooth lumps and hanging stone shapes, and the Passion front
  has no figures at all. There is no lettering.
- Tower widths, the fronts, the nave, the apse and the cranes were judged by eye from photos.
- The inside is not modelled.
- The ground is flat. The real site falls gently towards the sea.
- City buildings are mapped outlines with typical Barcelona colours.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md).
