# Notre-Dame de Paris

![Notre-Dame as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The cathedral as it stands after it reopened in December 2024: two west towers of 69 m, the new spire of 96 m with
its golden rooster, a new lead roof, pale cleaned stone and the flying buttresses round the east end. The works
seen in recent photos are there too: scaffolding round the east end, a yellow crane and site cabins.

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

The bridge decks in `place.json` take their heights from the IGN terrain at the river banks.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The cathedral, the sacristy, the scaffolding and the crane |
| `neighbours.py` | Bridge arches, the square, the fountain, mansard roofs, and keeping street life off the water |
| `place.json` | The scene: pin, radius, colours, bridge decks, boat lanes, `facts` |
| `RESEARCH.md` | Figures, sources and photo dates |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Statues and door carvings are simple upright shapes in low relief.
- The horse statue of Charlemagne on the square is left out.
- A few mapped footbridge or side ways over water are left out rather than drawn without a bridge under them.
- The stone tracery of the windows is simpler than the real one.
- The crane and scaffolding follow photos from 2025 and a report from 2026. They may have changed since.
- The inside is not modelled.
- City blocks are mapped outlines with typical Paris colours. Their mansard roofs are added by rule, not surveyed.

Map data © OpenStreetMap contributors. Elevation: IGN RGE ALTI (Licence Ouverte 2.0). The reference photos are
listed in [CREDITS.md](CREDITS.md) and are not in this repo.
