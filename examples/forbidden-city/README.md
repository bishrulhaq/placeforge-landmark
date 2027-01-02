# Forbidden City, Beijing

![The Forbidden City as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The walled palace is 961 m long and 753 m wide, with a moat around it and Jingshan hill to the north. The model has the main gates and halls, the marble terrace, the bridge over the moat, the stream with five bridges, the corner towers and hundreds of yellow tiled roofs on mapped footprints.

The page opens in summer all year, the green look of most photos, although many of Beijing's trees are bare from about December to March. Winter, snow, autumn and blossom are in the season menu.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is flat, apart from Jingshan hill, which the code builds itself. You do not need `pf terrain`.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The palace, the roofs, the hill and the visitors |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | The figures used and where they came from |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Roofs away from the fixed viewpoints are plainer than the near ones, to keep the page light.
- The grey houses outside the walls are partly made up to fill gaps in the map.
- Heights of most smaller buildings are estimates.
- Some walls around the inner courtyards are simpler than the real ones.
- Carving, painted patterns and roof animals are only shown as small blocks and colour bands.
- Insides are not modelled.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
