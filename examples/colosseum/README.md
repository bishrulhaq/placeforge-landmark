# Example: Colosseum, Rome

A place built with this skill: the Colosseum, 188 x 156 m in plan and 48.5 m high, as it stands today. Only the
north side of the outer wall still stands (arches XXIII to LIV, 33 bays), held at each end by a brick buttress from
the 19th century. On the south the old second ring is now the outside wall. Inside are the terrace, the radial walls,
the podium and the open hypogeum. The Arch of Constantine stands to the west. It was made from licensed photos, a map
pin and a 1,000 m radius. Use it as the worked example for a ruin: a ring that only partly stands, a broken outline
on the map, a pit dug into the ground, and old remains round it that the map marks as buildings.

**Live 3D page:** [bishrulhaq.com/demos/colosseum-3d.html](https://bishrulhaq.com/demos/colosseum-3d.html)  ·  **Article:** [bishrulhaq.com/posts/rebuild-any-landmark-in-3d](https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d)

The live page is one 26.3 MB file, so open it on a laptop or a desktop.

**There is no film and there are no Cycles stills for this one.** Blender ran headless to build and export the scene,
and the interactive Three.js page is the result. Every image below is a picture of that page.

| Diorama (the page, `style=diorama`) | Watercolour (`style=watercolour`) |
|---|---|
| ![The Colosseum as a miniature diorama, the tall north wall behind the lower south ring](media/style_diorama.jpg) | ![The Colosseum as a watercolour painting](media/style_watercolour.jpg) |

| Night on the page: floodlit stone and lit arches |
|---|
| ![The Colosseum at night, floodlit warm white, with amber light under the arches](media/viewer_night.jpg) |

The night view is matched to a night photo from 2015 (cc_34 in `CREDITS.md`). The ten floodlights are in `place.json`
(`web.floodlights`). Open the night view with `#night&t=-12` on the page address.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and
others). The reference photos used for measuring are listed with their licences in [`CREDITS.md`](CREDITS.md); the
photos themselves are not in this repo.

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The scene: pin, 1,000 m radius, views (photo, aerial, inside, north, arch, top, night), `clear_rects` over the mapped plan, `region` (Roman wall colours, 85 % pitched roofs), `neighbours` (the arch dropped from the city, the Palatine and the Temple of Venus and Roma kept low), `web` (10 floodlights), `life` |
| `landmark.py` | The amphitheatre: 80 bays on the ellipse fitted to the map, the standing north wall with its three arcaded storeys and solid top storey, the Stern and Valadier buttresses, the second ring as today's south face, the terrace, the radial walls, the podium, the rebuilt seating sector, the hypogeum and the partial arena floor, the pavement, the posts and the night lights |
| `neighbours.py` | The Arch of Constantine on its mapped outline: three passages, four columns a face, statues, attic, roundels and frieze |
| `RESEARCH.md` | The published figures behind the model, each with its source sentence, and the places where sources disagree |
| `MEASURE.md` | What was measured on the licensed photos and on the map outline: the ellipse fit, storey heights, the arch, colours |
| `CREDITS.md` | Licence and author of each reference photo (the photos are not shipped) |
| `clean_terrain.py` | Cleans the terrain tiles round the Colosseum and digs the arena pit. Put it in `<project>/map/` and run it from there |
| `media/` | The three images above, made from the web page |

## How to use it

```
pf init <P> --name "Colosseum" --lat 41.8902572 --lon 12.4923841 --radius 1000 --height 48.5
```

1. Copy `place.json`, `landmark.py` and `neighbours.py` into `<P>`.
2. `pf map`
3. `pf terrain`. The tiles are a surface model, so the Colosseum shows in them as a ring bump with a bowl inside.
   Rename `<P>/map/terrain.json` to `<P>/map/terrain.raw.json`, copy `clean_terrain.py` into `<P>/map/`, and run
   `cd <P>/map && python3 clean_terrain.py`. It writes a clean `terrain.json`.
4. `pf assets`
5. `pf web`

There is no `pf render` step here, because this example has no Cycles render.

This example needs the engine's handling of mapped ruins (`engine/pf_city.py`). A map building tagged
`building=ruins` with no height used to get the default floors and a window grid, so ancient remains came out as
office blocks 4 to 6 floors high. Now such a building is 1.5 to 6 m high, with no windows, in brick, tufa or
travertine colours, and with no pitched roof, parapet or roof gear. There is no key to set: the tag does it. Remains
mapped with another tag are kept low with a `neighbours` entry (`at`, `r`, `height_m` and `"plain": true`).

## How it was made (the order that worked)

1. Facts first. Platner and Ashby (1929) give 188 x 156 m and 48.50 m, and the arch and entablature heights of each
   storey. Wikipedia gives 189 x 156 m and 48 m, the Italian Wikipedia 187.5 x 156.5 m. The model uses Platner and
   Ashby. `RESEARCH.md` lists each figure with its sentence.
2. The plan from the map. An ellipse fitted to the OpenStreetMap outline gave the centre and the bearing of the long
   axis (108.6 degrees). Its half axes, 88.8 x 69.9 m, are only 0.91 of the published 94 x 78 m on the south side,
   because the outline there follows the second ring, 8.5 m inside the lost outer wall. So the centre and the bearing
   come from the map, and the size from the book.
3. Which parts stand. Platner and Ashby say arches XXIII to LIV stand: 33 bays on the north. The rest of the outer
   wall is low pier stumps. The Stern buttress (1807) closes the east end and the Valadier buttress (1820s) the west.
4. Storey heights from one photo (cc_12), read off a strip of the wall that faces the camera, then checked against
   Platner and Ashby. The arch heights agree to 0.3 m. `MEASURE.md` has the numbers.
5. Details. Every bay of every wall is its own closed solid, with joints of at least 2.5 cm and stacked blocks 6 mm
   apart. That took `pf inspect` from 13 blocking issues to 0 (3 warnings are left).
6. The camera. The first guess put the camera of cc_12 west-south-west. In the photo the Valadier buttress is in the
   middle with the standing wall broad on the left, so the camera is west-north-west. The `photo` view stands at
   (-145, 40) m with a 20 mm lens.
7. The neighbours. The Palatine and the Temple of Venus and Roma are mapped as buildings without heights, so they
   came out as blocks of flats. `neighbours` entries keep them at 4 m and 3 m, and the engine now keeps
   `building=ruins` low (see above). The Arch of Constantine is dropped from the city and built in `neighbours.py`.
8. The ground. `clean_terrain.py` blurs the building out of the tiles, holds the plot at 0 out to 22 m past the
   outer wall, and digs the arena to -6.1 m, the height Platner and Ashby give for the hypogeum walls.
   `landmark.foot_m` is -6.1 so the pit does not fail the height check.
9. Night. Ten floodlights (`web.floodlights`, power 260, angle 28 degrees) in a neutral warm white, and amber light
   under the arches, matched to cc_34.

## Still approximate

- Flat colours only. There is no stone, brick or ruin texture, so close views read as a clean model, not a ruin.
- The inside ruins are simplified: regular radial walls, block-shaped podium cells, no broken vault tops.
- The city round it is generic: windows on a uniform grid, no shutters, cornices or roof tiles. Forum buildings
  mapped without heights still get default heights outside the two low discs.
- The Arch of Constantine has no relief panels or column flutes. It has the porphyry backing to the roundels on both
  sides, and cc_42 shows it on one.
- Missing small things: the 2026 footbridge over the hypogeum (cc_13), the fences and panels at the foot (cc_12),
  and crowds at the scale of the real site.
- The terrain tiles fall about 3.5 m to the west of the building, where the real Via Sacra rises.
- The page was matched to the photos by eye on layout. There is no Cycles render, so there is no `pf compare` number.

## Looks: diorama and watercolour

The pictures at the top are the web page with `#style=diorama` and `#style=watercolour` on the address. On the page:
the **Look** switch, and **Save image** for a PNG up to 4K.
