# Space Needle, Seattle

![Space Needle as a miniature by day, in autumn, in snow and at night](media/looks.webp)

184.4 m tall, with the saucer 42 m across and the observation deck at 158.5 m. The curve of the legs was read off three photos.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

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
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The landmark |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Downtown buildings are mapped outlines with typical Seattle colours, not surveyed house by house.

Map data © OpenStreetMap contributors.
Elevation: USGS 3D Elevation Program. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
