# El Castillo, Chichén Itzá

![El Castillo as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The Temple of Kukulcán: nine terraces on a 55.3 m base, 24 m to the platform, a 6 m temple on top and four stairs of 91 steps.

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

- Where the restored stone ends and the rubble starts is placed by eye.
- The equinox snake shadow was not checked.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
