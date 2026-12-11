# Example: Machu Picchu, Peru

The tenth place built with this skill: the Inca citadel on its saddle at 2,430 m, with Huayna Picchu standing about
260 m above it, the Urubamba gorge on three sides and the cloud forest on every slope. It was made from licensed photos,
a map pin and a 1,100 m radius. Use it as the worked example for a mountain site: a peak rebuilt where the elevation
tiles flatten it, bare rock on steep ground, far ranges out to 9 km, and ruins drawn as stone walls on stepped platforms.

**Live 3D page:** [bishrulhaq.com/demos/machu-picchu-3d.html](https://bishrulhaq.com/demos/machu-picchu-3d.html)  ·  **Article:** [bishrulhaq.com/posts/rebuild-any-landmark-in-3d](https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d)

The live page is one 15.2 MB file, so open it on a laptop or a desktop.

**There is no film and there are no Cycles stills for this one.** Blender ran headless to build and export the scene,
and the interactive Three.js page is the result. Every image below is a picture of that page.

| Diorama (the page, `style=diorama`) | Watercolour (`style=watercolour`) |
|---|---|
| ![Machu Picchu as a miniature, with Huayna Picchu behind and the Urubamba on both sides](media/style_diorama.jpg) | ![Machu Picchu as a watercolour painting](media/style_watercolour.jpg) |

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and
others). The reference photos used for measuring are listed with their licences in [`CREDITS.md`](CREDITS.md); the
photos themselves are not in this repo.

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The scene: pin, 1,100 m radius, far terrain to 9 km, views (the Guardhouse, diorama, from Huayna Picchu, the Main Plaza, the gorge), `look`, `region`, `areas.skip` (forest polygons left to the ground colour), `web` (rock on steep ground, no far roof mosaic, stone masonry, near and far trees, forest ground) |
| `landmark.py` | The citadel: platforms stepped 3 m apart, kancha walls round the room groups with gaps for the paths, granite colours, the terraces, and the forest planted on the slopes |
| `RESEARCH.md` | The published figures behind the model, each with its source sentence |
| `MEASURE.md` | What was measured on the licensed photos |
| `CREDITS.md` | Licence and author of each reference photo (the photos are not shipped) |
| `clean_terrain.py` | Rebuilds Huayna Picchu and Huchuy Picchu to their published heights with blunt, rounded crowns and gullies, and flattens the urban ground. Put it in `<project>/map/` and run it from there |
| `drop_huayna_trail.py` | Removes the footpaths on Huayna Picchu from `osm.json` (a pale trail reads as a white zigzag on the peak). Run it after every `pf map` |
| `media/` | The two images above, made from the web page |

## How to use it

```
pf init <P> --name "Machu Picchu" --lat -13.1631 --lon -72.545 --radius 1100 --height 60
```

1. Copy `place.json` and `landmark.py` into `<P>`.
2. `pf map`, then copy `drop_huayna_trail.py` into `<P>/map/` and run `cd <P>/map && python3 drop_huayna_trail.py`.
3. `pf terrain --far 9000`. Rename `<P>/map/terrain.json` to `<P>/map/terrain.raw.json`, copy `clean_terrain.py` into
   `<P>/map/`, and run `cd <P>/map && python3 clean_terrain.py`. It writes `terrain.json` and `site_surface.json`.
4. `pf assets`
5. `pf web`

There is no `pf render` step here, because this example has no Cycles render.

## How it was made (the order that worked)

1. Facts first. The citadel is at 2,430 m, Huayna Picchu at 2,693 m (about 260 m higher), the built area is about
   530 m by 200 m with 172 buildings, and cliffs drop 450 m to the river. `RESEARCH.md` has each figure with its sentence.
2. The mountains. The elevation tiles turn Huayna Picchu into a low, smooth cone. `clean_terrain.py` rebuilds it to its
   published height. The crown is wide and rounded, the sides steepen toward vertical, and gullies run down the fall line.
   `web.rock` paints steep ground as dark rock, as the photos show.
3. The far view. `pf terrain --far 9000` brings the real ranges behind the site. `web.far_mosaic: false` keeps the far
   ground as forest; the city roof mosaic read as a checker pattern on the hills.
4. The ruins. A city flattened onto lawns read as loose huts. Platforms stepped 3 m apart and kancha walls round the room
   groups made it read as the photos. `web.masonry` draws the stone materials as block masonry with dark joints.
5. The forest. From the ruins the cloud forest is a dense carpet of small crowns. `web.tree_full_r` keeps full trees
   within 450 m and draws a lighter canopy beyond, which took the page from 4 fps to about 16 fps.
6. Colour. Warm granite, lime lawns and blue-green mountains, matched to the postcard view from the Guardhouse.

## Still approximate

- The model is the outside of the citadel. Roofs, doorways and niches are not built one by one.
- Huayna Picchu's shape is rebuilt from its published height and the photos, not from a survey.
- The trees are planted by slope and height, not from mapped trees.
- In diorama style the river takes the diorama water colour (teal), not the brown of the real Urubamba.

## Looks: diorama and watercolour

The pictures at the top are the web page with `#style=diorama` and `#style=watercolour` on the address. On the page:
the **Look** switch, and **Save image** for a PNG up to 4K.
