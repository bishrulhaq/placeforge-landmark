# Tikal, Guatemala

![The Great Plaza of Tikal as a miniature by day, in rain, at sunset and at night](media/looks.webp)

The Great Plaza with Temple I (47 m) and Temple II (38 m) facing each other, the North and Central Acropolis, and the tops of Temples III, IV and V standing out of the rainforest.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is flat on purpose. The open elevation tiles measure the tree tops here, so do not run `pf terrain`.

Then open `P/web/index.html`. The view called canopy looks from the top of Temple IV.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared shape helpers. This landmark keeps its stone tools in `landmark.py` |
| `landmark.py` | The temples, acropolis buildings, stelae, ground and forest |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Where each figure comes from |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The ground is flat, so the ridges and causeway ramps of the real site are missing.
- The acropolis buildings are placed by the map but shaped by eye.
- The carvings, stucco masks and the king on the roof comb are rough blocks, not copies.
- The trees are a handful of shapes repeated, not real species.
- No monkeys.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
