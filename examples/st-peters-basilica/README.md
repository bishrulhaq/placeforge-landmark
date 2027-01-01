# St Peter's Basilica and Square, Vatican City

![St Peter's as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The cross on the dome is 136.57 m above the ground. Maderno's front is 116 m wide, and Bernini's two colonnades hold the square.

The model has the front with its giant columns, statues and two clocks, the ribbed dome and lantern, the smaller domes, the colonnades column by column as the map has them, the obelisk, both fountains, the Apostolic Palace and the Sistine Chapel.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is flat in this model, so there is no Vatican hill. `pf terrain` was not run.

Then open `P/web/index.html`.

The list of mapped buildings to remove (`landmark.clear_rects` in `place.json`) was made from the map of January 2027. If the map changes, a plain box may show through the model.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The landmark |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | The figures, their sources and what was guessed |
| `CREDITS.md` | The reference photos and their licences |

## The two clocks

The south clock (on the left, seen from the square) shows the time in Rome. The north clock has one hand and counts Italian hours from dusk. The page cannot follow that, so its hand stays still.

## Known gaps

- The ground is flat. In life the square climbs to the church and a hill rises behind it.
- Statues, capitals and carved arms are simple shapes. The mosaics and reliefs are missing.
- The Apostolic Palace is a plain version of the mapped outline. The height of several roofs was judged by eye.
- The inside is not modelled.
- City buildings are mapped outlines. Near the church they are painted cream and ochre by rule, not house by house. A few heights there were set by eye.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
