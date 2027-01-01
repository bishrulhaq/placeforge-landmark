# Mont-Saint-Michel, Normandy

![Mont-Saint-Michel as a miniature by day, in autumn rain, in snow and at night](media/looks.webp)

The golden archangel on the spire stands about 157 m above the sea, over an abbey church built on a granite island.

The pictures come from the interactive page. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The map engine's ground is flat on purpose. The rock is built from `rock.json`, so do not run `pf terrain`.

The model reads the island's outline and house footprints from the map you download. Later map edits may change it a little.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The rock, abbey, village and ramparts |
| `neighbours.py` | The footbridge, ford, water channels, meadows and sand |
| `rock.json` | A 5 m height grid of the island |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Figures, sources and what is an estimate |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- House and wall heights are estimates from photos.
- The north side was not checked against a straight photo.
- The stone is flatter in colour than in real life, and less bare rock shows on the south side.
- The inside is not modelled.
- The tide does not move. Water channels and meadows are drawn by eye.

Map data © OpenStreetMap contributors (ODbL). Elevation: IGN RGE ALTI (Licence Ouverte / Etalab 2.0). The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
