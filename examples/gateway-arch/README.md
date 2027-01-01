# Gateway Arch, St. Louis

![Gateway Arch as a miniature by day, in autumn, in snow and at night](media/looks.webp)

192 m high and 192 m wide. The arch follows the curve published by the National Park Service, with a triangular section that gets thinner towards the top.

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

- Downtown colours are typical for the city, with a few known buildings set by eye from photos.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
