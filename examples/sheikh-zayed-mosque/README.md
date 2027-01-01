# Sheikh Zayed Grand Mosque, Abu Dhabi

![The mosque as a miniature by day, in rain, in snow and at night](media/looks.webp)

A white marble mosque with 82 domes, four minarets of about 107 m and a courtyard of about 17,000 square metres with
a flower pattern in stone. Reflecting pools lie beside the arcades.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills. It does
not snow in Abu Dhabi. The snow picture only shows what the look can do, and the page itself stays in summer.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is flat, which suits the site. Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The mosque: prayer hall, arcades, domes, minarets, courtyard floor |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | Published figures and where they come from |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The big domes and gallery domes stand where the map has them. The small domes are placed by eye.
- Heights of the arcades, drums, roofs and minaret stages are judged from photos.
- The flower pattern in the courtyard follows the style of the real one. It is not a copy.
- The carved marble and the inlaid flowers are much simpler than the real ones.
- The night projections of cloud shapes are not copied. The walls just glow blue white.
- The inside is not modelled.
- No licensed photo of the outside at night or from the air was found.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
