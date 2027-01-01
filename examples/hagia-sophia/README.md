# Hagia Sophia, Istanbul

![Hagia Sophia as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The dome reaches 55.6 m, with four minarets of about 60 m and the sultans' tombs on the square beside it.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is flat on purpose. The open elevation tiles were wrong here, so do not run `pf terrain`.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The landmark |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The slope down to the sea is missing, because the ground is flat.
- The inside is not modelled.
- City buildings are mapped outlines with typical Istanbul colours.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
