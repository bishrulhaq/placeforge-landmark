# Example: Taj Mahal, Agra

The fifth place built with this skill: the Taj Mahal, 73 m tall with four minarets that are each more than 40 m,
on its river terrace above the Yamuna, with the walled garden, the mosque and the Jawab, and the great gate. It was
made from licensed photos, a map pin and a 1,500 m radius. Use it as the worked example for a walled complex (the
landmark is more than one building), for cleaning faulty terrain tiles, for a river bank that sits below the
terrace, for inlay work and deep arches made of real geometry, and for a pool that mirrors the building.

**Live 3D page:** [bishrulhaq.com/world?place=taj-mahal](https://bishrulhaq.com/world?place=taj-mahal)  ·  **Article:** [bishrulhaq.com/posts/rebuild-any-landmark-in-3d](https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d)

The page is one 15 MB file. The live page changes only when a new build is published.

The page opens on the view most people know: low on the long pool, looking straight at the tomb.

**There is no film and there are no Cycles stills for this one.** Blender ran headless to build and export the scene,
and the interactive Three.js page is the result. Every image below is a picture of that page.

| Diorama (the page, `style=diorama`) | Watercolour (`style=watercolour`) |
|---|---|
| ![The Taj Mahal complex as a miniature diorama](media/style_diorama.jpg) | ![The Taj Mahal complex as a watercolour painting](media/style_watercolour.jpg) |

| Night on the page: moonlight and path lamps |
|---|
| ![The Taj Mahal at night in moonlight, with small lamps along the garden paths](media/viewer_night.jpg) |

The Taj is not floodlit, so the night view has only moonlight, the garden path lamps and lanterns at the great gate.
The official site says night viewing is available "on full moon night and two nights before and two nights after the
full moon" (tajmahal.gov.in/night-view.aspx). The lamp positions are estimates.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and
others). The reference photos used for measuring are listed with their licences in [`CREDITS.md`](CREDITS.md); the
photos themselves are not in this repo.

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The scene: pin, 1,500 m radius, views (the reflecting pool, the great arch, in the gardens, diorama, the Yamuna, the mosque, the great gate), `look`, `region`, `web` (calmer diorama tree colours, moonlight, the water colours, links), `life` |
| `landmark.py` | The complex: the mausoleum on its plinth, dome, drum, finial, the four minarets and corner chhatris, the mosque and the Jawab, the river terrace and its wall with arches, the inlay, script bands and ribbed arches, the garden redrawn from the map data (beds, channels, cypress rows, 62 fountains from OpenStreetMap), the great gate and the garden walls, the visitors and the night lamps |
| `RESEARCH.md` | The published figures behind the model, each with its source sentence, and the places where sources disagree |
| `MEASURE.md` | What was measured on the licensed photos: depth-corrected proportions, minaret balconies, dome outline, colours |
| `CREDITS.md` | Licence and author of each reference photo (the photos are not shipped) |
| `ganj.py` | Makes the old quarter south of the walls (Taj Ganj). Its houses are generated, not mapped. Put it in `<project>/map/` |
| `clean_terrain.py` | Repairs the terrain tiles for Agra. Put it in `<project>/map/` and run it from there |
| `media/` | The three images above, made from the web page |

## How to use it

```
pf init <P> --name "Taj Mahal" --lat 27.1750075 --lon 78.0421013 --radius 1500 --height 74
```

1. Copy `place.json` and `landmark.py` into `<P>`.
2. `pf map`, then copy `ganj.py` into `<P>/map/` and run `python3 <P>/map/ganj.py`.
3. `pf terrain`. The tiles for Agra come back with faults (one point at -3,359 m). Rename `<P>/map/terrain.json` to
   `<P>/map/terrain.broken.json`, copy `clean_terrain.py` into `<P>/map/`, and run `cd <P>/map && python3 clean_terrain.py`.
   It writes a clean `terrain.json`.
4. `pf assets`
5. `pf web`

There is no `pf render` step here, because this example has no Cycles render.

## How it was made (the order that worked)

1. Facts first. The published part heights add up to the stated total: plinth 6 m + body 22.4 m + drum 12 m + dome 23 m
   + finial 9.6 m = 73 m. Sources disagree on the drum (12 m or about 7 m) and the dome (23 m, about 35 m or 44.4 m), and
   the sum decided. `RESEARCH.md` lists each figure with its sentence.
2. The target photo was taken close with a long lens, so no ratio could be used raw. The rear minaret against the front
   minaret gave the camera distance, and every part was scaled by D / (D + depth). `MEASURE.md` has the numbers.
3. The garden. The map's garden layer was traced about 10 m east of the mausoleum's 3D parts. `landmark.clear_rects`
   drops the map's own plot, and `landmark.py` redraws the beds, channels and cypress rows from the same map data,
   shifted onto one axis. The far ring repeats the inner ponds and beds, so those are cleared too. Otherwise the page's
   water mask paints foam and a dark patch 10 m off the pools.
4. Details. Decorative bands round a tower are open sleeves (`extrude(..., cap=False)`). Walls stop at the tower's
   face, and small pavilions stand on the garden walk. That took `pf inspect` from 19 blocking issues to 0.
5. The ground. `clean_terrain.py` replaces the faulty points, blurs the tile noise, holds the walled plot at 0 and cuts
   the river bank 8.7 m under the terrace, the height Wikipedia gives for the platform. `landmark.foot_m` lets the river
   wall go below -1 m without failing the height check.
6. The diorama look for a dry place. `web.diorama_trees` gives calmer tree crowns (`accent: 0`); even 4 % accent showed.
7. Ornament. The page has no picture textures, so the inlay, the script and the vault ribs are thin geometry 5 cm
   proud of the wall. It sits in a mesh of its own (`ornament_taj`), so a cut-down model of the tomb stays clean.
8. The mirror in the pool. The viewer mirrors the water nearest the camera. The water needs corners near the camera
   (cut the pool into short pieces) and nothing solid under it: a kerb made as one slab hid the whole reflection.

## Still approximate

- The model is the outside of the complex. Interiors are not built. The script bands are strokes, not real lettering,
  and the flower inlay is a pattern, not a copy.
- The reflection is rippled and fainter than on a still morning.
- No published figure was found for the mosque and Jawab footprints, the minaret tilt in degrees or the great gate's
  size. Those sizes come from photo measurements (`MEASURE.md`).
- The trees in the outer beds stand on a grid that matches an aerial photo from 2019, not mapped one by one.

## Looks: diorama and watercolour

The pictures at the top are the web page with `#style=diorama` and `#style=watercolour` on the address. On the page:
the **Look** switch, and **Save image** for a PNG up to 4K.
