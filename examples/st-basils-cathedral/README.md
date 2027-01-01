# St Basil's Cathedral, Moscow

![St Basil's Cathedral as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The cathedral on Red Square, 65 m to the top of the middle cross. Every dome has its own pattern, built as real
shapes: twisted ribs, zigzag bands, pointed studs and diamond scales. Around it are the Spasskaya Tower with
working clocks, the Kremlin wall, the GUM roofs and the river.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is flat on purpose, so do not run `pf terrain`.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The cathedral, the Spasskaya Tower, the wall details, GUM's roofs, the square and its visitors |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | Figures, sources and the list of domes |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The real square slopes down to the river. Here the ground is flat.
- The painted floral panels and brick patterns are much simpler than the real ones.
- Dome sizes come from the map and from photos, not from a survey. Rib and stud counts were judged by eye.
- The Minin and Pozharsky monument in front of the cathedral is left out.
- The paving stones near the cathedral are bigger than the real ones.
- The inside is not modelled.
- City buildings are mapped outlines with typical Moscow colours.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
