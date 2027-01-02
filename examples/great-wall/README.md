# The Great Wall at Mutianyu, China

![The Great Wall at Mutianyu as a miniature by day, in autumn, in snow and at night](media/looks.webp)

Mutianyu is a stretch of the Great Wall north of Beijing. The wall here is 4 to 5 m wide on top, with battlements on
both sides, and it climbs a wooded ridge. The model follows the mapped line and places each mapped tower on it.

The pictures come from the interactive page. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 P/sharpen.py
python3 bin/pf relief P
python3 bin/pf assets P
python3 bin/pf web P
python3 P/season.py
```

Run `sharpen.py` after `pf terrain`. The open elevation tiles round off the ridge, and it puts the crest back under
the wall. It needs numpy.

Run `season.py` after every `pf web`. The viewer drapes a summer satellite colour over the far hills, and this edits
the built page so that they turn brown in winter and olive and rust in autumn.

The page opens in summer all year, the green ridge of the well known photos. The other seasons are in the menu.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `landmark.py` | The wall, the towers, the cable car and the woods |
| `walldata.json` | Wall line, towers and cable car from OpenStreetMap |
| `sharpen.py` | Lifts the ridge under the wall and tidies the map |
| `season.py` | Puts the far hills in the same season as the near woods |
| `kit22.py` | Shared shape helpers, not used by this landmark |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | Figures, sources and what is assumed |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Tower sizes come from map outlines. No survey of single towers was used.
- Which towers have a tiled guard house was not checked one by one.
- The ridge is smoother than the real one, and the cliffs are missing.
- The woods are planted by rule. No single tree is mapped.
- The insides of the towers are not modelled.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and
others). Land cover for the far hills: ESA WorldCover 2021 (CC BY 4.0, contains modified Copernicus Sentinel data).
The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
