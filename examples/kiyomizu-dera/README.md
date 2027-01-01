# Example: Kiyomizu-dera, Kyoto

The eleventh place built with this skill: the main hall of Kiyomizu-dera on the Higashiyama hillside, with its timber
stage about 13 m above the slope, the three-storey pagoda to the west and the temple roofs among autumn maples. It was made
from licensed photos, a map pin and a 360 m radius. Use it as the worked example for a small hillside temple: a pin
moved onto the mapped hall, a cliff the elevation tiles smooth away, and a timber frame that has to join cleanly at
every post.

**Live 3D page:** [bishrulhaq.com/world?place=kiyomizu-dera](https://bishrulhaq.com/world?place=kiyomizu-dera)  ·  **Article:** [bishrulhaq.com/posts/rebuild-any-landmark-in-3d](https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d)

**There is no film and there are no Cycles stills for this one.** Blender ran headless to build and export the scene,
and the interactive Three.js page is the result. Every image below is a picture of that page.

| Diorama (the page, `style=diorama`) | Watercolour (`style=watercolour`) |
|---|---|
| ![Kiyomizu-dera as a miniature: the main hall on its timber stage among autumn trees, the pagoda behind](media/style_diorama.jpg) | ![Kiyomizu-dera as a watercolour painting](media/style_watercolour.jpg) |

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and
others). The reference photos used for measuring are listed with their licences in [`CREDITS.md`](CREDITS.md); the
photos themselves are not in this repo.

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The scene: pin on the main hall (OSM way 102164590), 360 m radius, far ring to 1,650 m, views (main hall first, the precinct, the stage, below the stage, front, Higashiyama, the pagoda, the Nio gate), `clear_rects` over the hall and the pagoda, `region` (pitched roofs, mostly maples), `areas.skip` (forest polygons left to the ground colour), `neighbours` (mapped stand-ins dropped where `neighbours.py` models them), `web` (four floodlights, forest ground, no far roof mosaic) |
| `landmark.py` | The main hall: patched cypress bark roof with flared corners and gilt gables, the packed board stage on its weathered grey timber grid, rails, lanterns, the maples and cedars of the valley |
| `neighbours.py` | The three-storey pagoda at (-105, 24) m, the Otowa falls, the other temple halls and gates on their mapped footprints, and the visitors |
| `clean_terrain.py` | Moves the untouched elevation grid from the first pin to the main hall, lowers the valley under the stage and levels the building platform |
| `RESEARCH.md` | The published figures behind the model, each with its source, and what is approximated |
| `CREDITS.md` | Licence and author of each reference photo (the photos are not shipped) |
| `media/` | The two images above, made from the web page |

## How to use it

```
pf init <P> --name "Kiyomizu-dera" --lat 34.994303 --lon 135.7844389 --radius 360 --height 19
```

The pin above is the one the map gives for the whole complex. The terrain is fetched there first, because
`clean_terrain.py` expects that grid.

1. `pf terrain <P> --far 1800`, then rename `<P>/map/terrain.json` to `<P>/map/original.json`.
2. Copy `place.json`, `landmark.py`, `neighbours.py` and `clean_terrain.py` into `<P>`. This `place.json` moves the pin
   to the main hall (34.994842, 135.784987).
3. `cd <P> && python3 clean_terrain.py`. It writes `map/terrain.json` centred on the hall.
4. `pf map <P>`, then `pf heights <P>` (surveyed building heights from Project PLATEAU).
5. `pf assets <P>`
6. `pf web <P>`, then check it with `pf shot <P> hero` and `pf inspect <P>`.

There is no `pf render` step here, because this example has no Cycles render.

## How it was made (the order that worked)

1. Facts first. The temple's own history puts the stage about 13 m above its base. The national registry records nine
   by seven bays with a front stage and wings. `RESEARCH.md` has each figure with its source.
2. The pin. The map pin for the complex sat about 78 m from the main hall. The hall (OSM way 102164590) and the stage
   are mapped separately, so the project is centred on the hall and the hall turns about 9 degrees from east-west.
3. The cliff. The 5 m elevation tiles smooth the drop under the stage into a gentle slope. `clean_terrain.py` keeps the
   original grid and makes the correction in one place, so it can be checked and redone.
4. The frame. The first inspection found 14 groups of clashing parts. Crossbeams now end at their posts, corner posts
   are not doubled, and the pagoda finial shaft is split at each ring. The third pass had zero blocking groups.
5. The cameras. The first view looks from the south east, the side most photos are taken from.
6. Autumn. The page picks each tree's autumn colour from its place in the tree list. `landmark.py` orders that list so
   the maples near the hall turn crimson and the hill behind stays mostly green, as in the photos.

## Limits

The 19 m ridge height, the pagoda proportions, brackets, roof curves, neighbouring roof heights, planting and the
number of visitors are estimates. Tree crowns look rounder and more solid than real maples, and the reds are paler in
sun than in the photos. The stone wall below the walk to the pagoda and the halls' interiors are not modelled.
