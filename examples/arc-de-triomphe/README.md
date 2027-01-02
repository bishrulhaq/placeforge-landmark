# Arc de Triomphe, Paris

![The Arc de Triomphe as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The arch is 49.54 m high, 44.82 m long and 22.21 m deep. The model has the great vault and the two side vaults with
their sunk ceiling panels, the four large carved groups, the frieze, the 30 shields on the top storey, the roof
terrace, the tomb of the Unknown Soldier with its flame, and the round square with its twelve avenues.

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
| `landmark.py` | The arch, the square, the tomb and the people |
| `sculpt.py` | The carved groups and smaller reliefs |
| `town.py` | Paris houses with grey zinc roofs |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Figures, sources and choices made |
| `CREDITS.md` | The reference photos and data sources |

## Known gaps

- The carving is simpler than the real stone. Faces have no features, and the small reliefs repeat a few shapes.
- La Résistance de 1814 follows written accounts, not a photograph.
- The names cut into the walls are rows of dark marks, not readable text.
- The large flag hung on national days is not shown.
- The inside of the arch, with its stairs and museum, is not modelled.
- City buildings are mapped outlines with typical Paris walls and roofs.

Map data © OpenStreetMap contributors. Ground heights from IGN RGE ALTI. The reference photos are listed in
[CREDITS.md](CREDITS.md) and are not in this repo.
