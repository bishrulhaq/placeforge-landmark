# Temple of Heaven, Beijing

![The Temple of Heaven as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The Hall of Prayer for Good Harvests stands 38 m high on three round marble terraces, with three roofs of blue tiles.
The scene also has its court and side halls, the long raised walk to the south, the Imperial Vault of Heaven
inside the Echo Wall and the three tiers of the Circular Mound.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 P/map/clean.py
python3 bin/pf assets P
python3 bin/pf web P
```

Run the second line after `pf map`, and again each time you fetch the map. It removes covered ditches. Without it, a few cars drive through water.
Beijing is flat here, so no terrain is fetched.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The hall, the court, the walls, the vault, the mound and the rows of cypresses |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `map/clean.py` | Removes covered water from the map |
| `RESEARCH.md` | The figures and where they come from |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The insides of the halls are not modelled.
- The painted dragons and the stone carvings are simple shapes, not copies of the real art.
- The bracket sets are simpler than the real ones, and their number is not counted from the building.
- The court is flat. The real Danbi Bridge rises towards the north.
- Gates, side halls and walls are sized from the map and judged by eye from photos.
- The cypresses are planted in even rows. The real trees are not mapped one by one.
- City buildings are mapped outlines with typical Beijing colours.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
