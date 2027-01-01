# Atomium, Brussels

![Atomium as a miniature by day, in autumn, in snow and at night](media/looks.webp)

Nine 18 m spheres joined by 20 tubes, 102 m tall: a cube standing on one corner. The turn of the cube and the three stair supports come from OpenStreetMap.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 bin/pf assets P
python3 bin/pf web P
```

`pf terrain` can take about five minutes here.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `landmark.py` | The landmark |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Small details on the spheres are simplified.
- `pf verify` measures 102.2 m against the [published 102 m](https://atomium.be/the_atomium_in_figures).

Map data © OpenStreetMap contributors.
Elevation: IGN RGE ALTI (Licence Ouverte / Etalab 2.0) and AWS Terrain Tiles (Mapzen / Tilezen). The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
