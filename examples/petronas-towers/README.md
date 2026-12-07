# Example: Petronas Twin Towers, Kuala Lumpur

A place built with this skill: the Petronas Twin Towers, two 88-storey towers of 451.9 m joined by a
double-deck skybridge at 170 m, with the round bustle beside each tower, the pinnacles, and the Suria KLCC podium at
their feet. It was made from licensed photos, a map pin and a 1,500 m radius. Use it as the worked example for a
landmark that is two buildings built as mirror images, for a plan drawn from one repeated outline, for matching
upright-corrected photos with a level camera and a lens shift, and for a night page with floodlights.

**Live 3D page:** [bishrulhaq.com/demos/petronas-towers-3d.html](https://bishrulhaq.com/demos/petronas-towers-3d.html)  ·  **Article:** [bishrulhaq.com/posts/rebuild-any-landmark-in-3d](https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d)

The live page is one 34.5 MB file, so open it on a laptop or a desktop.

**There is no film and there are no Cycles stills for this one.** Blender ran headless to build and export the scene,
and the interactive Three.js page is the result. Every image below is a picture of that page.

| Diorama (the page, `style=diorama`) | Watercolour (`style=watercolour`) |
|---|---|
| ![The Petronas Twin Towers and the skybridge as a miniature diorama](media/style_diorama.jpg) | ![The Petronas Twin Towers as a watercolour painting](media/style_watercolour.jpg) |

| Night on the page: both towers floodlit |
|---|
| ![The Petronas Twin Towers at night, the steel lit silver, the crowns brighter and warm bands at the skybridge](media/viewer_night.jpg) |

The night view is matched to licensed night photos from 2008, 2016 and 2022 (cc_47, cc_43, cc_33). All three show both
towers lit. No written source on the lighting scheme was found. The floodlights are in `place.json` (`web.floodlights`).

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and
others). The reference photos used for measuring are listed with their licences in [`CREDITS.md`](CREDITS.md); the
photos themselves are not in this repo.

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The scene: pin, 1,500 m radius, views (Jalan Ampang, the park, across the city, the pinnacle, the skybridge, over KLCC, across the lake), `region` (left-hand traffic, palm street trees), `web` (the water colours, 12 floodlights) |
| `landmark.py` | Both towers in six tiers on the eight-point star plan, a steel band and sunshade at every floor, the setback parapets, the pinnacles (fluted drums, ringed ball, mast), the skybridge with its two decks, pylon and arch legs, the bustles and their links, the Suria KLCC podium and the entrance rotunda, and the night lighting |
| `RESEARCH.md` | The published figures behind the model, each with its source sentence, and the facts that did not survive a check |
| `MEASURE.md` | What was measured on the licensed photos: scale checks, tier heights and widths, the plan, the pinnacle, the camera solves |
| `CREDITS.md` | Licence and author of each reference photo (the photos are not shipped) |
| `clean_terrain.py` | Repairs the terrain tiles for central Kuala Lumpur. Put it in `<project>/map/` and run it from there |
| `media/` | The three images above, made from the web page |

## How to use it

```
pf init <P> --name "Petronas Twin Towers" --lat 3.1579193 --lon 101.7117913 --radius 1500 --height 451.9
```

1. Copy `place.json` and `landmark.py` into `<P>`.
2. `pf map`
3. `pf terrain`. The tiles for central Kuala Lumpur come back with faults (the raw minimum is -149.6 m) and they carry
   the roofs of tall buildings as hills. Rename `<P>/map/terrain.json` to `<P>/map/terrain.broken.json`, copy
   `clean_terrain.py` into `<P>/map/`, and run `cd <P>/map && python3 clean_terrain.py`. It writes a clean `terrain.json`.
4. `pf assets`
5. `pf web`

There is no `pf render` step here, because this example has no Cycles render.

## How it was made (the order that worked)

1. Facts first. Wikipedia gives 451.9 m and 88 floors. The German Wikipedia gives the top floor's roof at 378.6 m and a
   73.5 m pinnacle: 452.1 m, close to the total. Wikidata gives 1483 for the height, which is the height in feet, so it
   was not used. `RESEARCH.md` lists each figure with its sentence.
2. The plan. Every tier is one outline, scaled: an eight-point star from two squares (the Rub el Hizb) with an arc in
   each inner corner. The OpenStreetMap outline gives star points at 29.15 m and arcs of radius 5.13 m centred 22.37 m
   out. That is an arc of 0.176 of the point radius round the star's inner corner. The photo cc_52 agrees: tower centres
   107.4 m apart on its floor scale, against 106.9 m on the map. Tower 2 is Tower 1 mirrored about the entrance axis.
3. The tiers. The setbacks at 255, 306, 347.5, 358 and 366 m were read off a distant photo (cc_20) at 4.92 px/m. No
   published list of setback heights was found. The tier radii are the mean of the photo and the map: 26.4, 22.8, 18.2,
   15.5 and 13.0 m.
4. The floors. 41 floors over the 170 m below the bridge and 48 over the 208.6 m above it, so the bridge and the roof
   land where the sources put them. The steel band and sunshade are geometry, about 45 % of a floor (cc_61).
5. The camera. The target photos are upright-corrected, so a tilted page camera made the towers flare.
   A small shot script (`levelshot.py`, kept in the project and not shipped here) uses a level camera and a lens
   shift through `camera.setViewOffset`. Each camera was solved by least squares from both tips, both balls and three bridge points:
   rms 9 px on cc_61 and 11 px on cc_43. Headless Chrome keeps 87 px of the window, which stretched the shots 4.6 %
   sideways until the view followed the page's real inner height. After that the tips, the tower widths and the gap
   matched cc_61 within 3 px at 1100 px height.
6. Details. The ball went from 6.3 m to 6.8 m, the flutes were cut deeper, the bustles got their crown lip, and
   the glass turned green-teal. `pf inspect --pages` ends with 0 blocking issues and 1 warning (2 z-fighting faces on the mast
   collar).
7. Night. The first night page was white and blown out. The shafts are now lit low and grey-silver, the crown tiers
   brighter, with warm gold floors at 163 to 188 m and 266 to 283 m (cc_43). `web.floodlights` adds 8 spot lamps of
   power 900 at the base and 4 of power 250 at the crown.
8. The ground. `clean_terrain.py` replaces the faulty points, removes roof heights with an 80 m low-percentile filter,
   caps the flat city at 8 m except on the hill to the south-west (Bukit Nanas), and holds the KLCC plot at 0 inside
   160 m, blending out to 260 m.

## Still approximate

- The bustle crown sits about 25 % higher above the bridge than in cc_52. No published bustle height was found, so the
  map's 185 m is kept.
- The vertical bright fins at the star points and arc edges are not modelled. The lobby's perimeter columns and the
  rotunda tiers are simplified, and the pinnacle flutes are a 16-lobe lathe.
- At night the Suria KLCC facade and the fountain show are dark on the page.
- There are no aviation lights; none could be confirmed on the licensed photos.
- Generated trees partly block the foot of the park and lake views.
- The model is the outside of the towers. Interiors are not built.

## Looks: diorama and watercolour

The pictures at the top are the web page with `#style=diorama` and `#style=watercolour` on the address. On the page:
the **Look** switch, and **Save image** for a PNG up to 4K.
