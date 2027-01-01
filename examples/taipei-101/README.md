# Taipei 101, Taipei

![Taipei 101 as a miniature by day, in autumn, in snow and at night](media/looks.webp)

508 m tall: a tapering foot, eight flared modules of eight floors each, then the crown and spire. The stage heights come from OpenStreetMap and photos.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The landmark |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The damper ball inside the tower is not modelled.
- City buildings are mapped outlines with typical Taipei colours.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
