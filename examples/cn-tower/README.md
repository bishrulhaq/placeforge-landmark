# CN Tower, Toronto

![CN Tower as a miniature by day, in autumn, in snow and at night](media/looks.webp)

553.3 m tall: a hexagonal core with three legs that thin out towards the pod, and the Rogers Centre beside it.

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

- The Rogers Centre roof is always closed.
- City buildings are mapped outlines with typical Toronto colours.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
