# Chrysler Building, New York

![The Chrysler Building as a miniature by day, in the rain, in snow and at night](media/looks.webp)

The tip of the spire is 318.9 m up. The model has the steel crown with its seven terraces and triangle windows,
the eagle heads, the winged radiator caps, the frieze of wheels and the black granite doorways.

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
| `landmark.py` | The Chrysler Building, and yellow taxis |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Heights with sources, and what was worked out from photos |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Floor and arch heights are not published. They come from floor numbers and photos.
- The Lexington Avenue doorway copies the 42nd Street one.
- The lobby and its ceiling painting are not modelled.
- There are fewer windows than the real 3,862.
- Buildings around it are mapped outlines with simple walls. Grand Central has no arched windows.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
