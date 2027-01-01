# Cathedral of Brasília, Brazil

![The Cathedral of Brasília as a miniature by day, in late afternoon, in rain and at night](media/looks.webp)

Oscar Niemeyer's cathedral: 16 white concrete columns that lean in to a ring and flare out again, with glass in blue,
green, brown and clear waves between them. Round it are the ring pool, the dark ramp to the door, the bell tower with
four bells, the egg-shaped baptistery and four bronze evangelists. Further out are the 17 ministry slabs of the
Esplanade, the white dome of the National Museum and the National Library.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

Brasília has no snow and its autumn does not turn red, so the strip shows day, late afternoon, rain and night.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is flat in this model.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The cathedral, square, pool, bell tower, baptistery and statues |
| `neighbours.py` | The ministry slabs, National Museum and National Library |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Figures and their sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The ramp does not go down. It is a flat strip that gets darker toward the door.
- The inside is not modelled, so the hanging angels are missing.
- The glass colours are a pattern in the style of Marianne Peretti's waves, not a copy of her design.
- The column tips are 35 m above the square. Sources give about 40 m, likely counted from the floor inside.
- The evangelists are plain slim figures without faces.
- The pool is 12 m wide as published, a little wider than the map draws it.
- The museum and library are simpler than the real ones, and other city buildings are mapped outlines with typical colours.
- A miniature-scale sky and generic trees stand in for the real ones.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
