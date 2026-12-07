# Example: Sydney Opera House

A place built with this skill: the Sydney Opera House on Bennelong Point, its highest shell 67 m above the sea, with
the Concert Hall, the Joan Sutherland Theatre and the Bennelong restaurant on their podium, the Monumental Steps and the
forecourt, and the Sydney Harbour Bridge across the water. It was made from licensed photos, a map pin and a 1,500 m
radius. Use it as the worked example for a landmark whose form follows one stated rule (every shell is a piece of one
sphere), for fitting that rule to a photo by least squares, for a hand-built neighbour (the bridge) that replaces the
map's stand-in, for terrain that carries roof heights, and for a harbour scene with floodlights at night.

**Live 3D page:** [bishrulhaq.com/demos/sydney-opera-house-3d.html](https://bishrulhaq.com/demos/sydney-opera-house-3d.html)  ·  **Article:** [bishrulhaq.com/posts/rebuild-any-landmark-in-3d](https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d)

The live page is one 40.5 MB file, so open it on a laptop or a desktop.

**There is no film and there are no Cycles stills for this one.** Blender ran headless to build and export the scene,
and the interactive Three.js page is the result. Every image below is a picture of that page.

| Diorama (the page, `style=diorama`) | Watercolour (`style=watercolour`) |
|---|---|
| ![The Sydney Opera House on Bennelong Point as a miniature diorama, with the Harbour Bridge behind](media/style_diorama.jpg) | ![The Sydney Opera House and the Harbour Bridge as a watercolour painting](media/style_watercolour.jpg) |

| Night on the page: the sails floodlit, the bridge dark with deck lamps |
|---|
| ![The Sydney Opera House at night, its sails lit warm white, with the Harbour Bridge and the city lights behind](media/viewer_night.jpg) |

All three are seen from the south-east, over the forecourt, with the bridge about 1 km behind. The address carried
`&weather=clear` and a `cam=` position. The night view is matched to the night photo cc_06. The four floodlights are in
`place.json` (`web.floodlights`).

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and
others). The reference photos used for measuring are listed with their licences in [`CREDITS.md`](CREDITS.md); the
photos themselves are not in this repo.

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The scene: pin, 1,500 m radius, views (west from the ferry, north-east, north-west, Mrs Macquarie's Chair, the bridge, the Monumental Steps, diorama), the afternoon sun of photo cc_38, `look`, `region` (left-hand traffic, harbour water), `neighbours` (drops the mapped Harbour Bridge), `web` (water colours, four floodlights, links) |
| `landmark.py` | The Opera House: the shells as patches of one 75.2 m sphere with edge beams and glossy and matte tile lids, the side shells, the bronze glass walls and canopies in the shell mouths, the granite podium with its two-tier north blocks, the 36-tread Monumental Steps and the paved forecourt |
| `neighbours.py` | The Sydney Harbour Bridge by hand: the arch on the mapped pylon centres, hangers, the slotted deck and the four 89 m pylons |
| `measure/` | `shells.json` (the fitted sphere centres, read by `landmark.py`), `solve_shells.py` (the fit) and `cc_38_silhouette.txt` (the shell tops read off photo cc_38, which the fit uses) |
| `RESEARCH.md` | The published figures behind the model, each with its source sentence, and the places where sources disagree |
| `MEASURE.md` | What was measured on the licensed photos: the photo scale, the shell points and fit errors, the halls, the bridge, the glass walls, the podium blocks |
| `CREDITS.md` | Licence and author of each reference photo (the photos are not shipped) |
| `clean_terrain.py` | Repairs the terrain tiles for Sydney Harbour. Put it in `<project>/map/` and run it from there |
| `media/` | The three images above, made from the web page |

## How to use it

```
pf init <P> --name "Sydney Opera House" --lat -33.857198 --lon 151.2151234 --radius 1500 --height 64
```

1. Copy `place.json`, `landmark.py`, `neighbours.py` and the `measure/` folder into `<P>`.
2. `pf map`
3. `pf terrain`. The tiles for Sydney Harbour carry roof heights (24 m of "ground" on the Opera House roof at the pin)
   and a -207 m fault. Rename `<P>/map/terrain.json` to `<P>/map/terrain.broken.json`, copy `clean_terrain.py` into
   `<P>/map/`, and run `cd <P>/map && python3 clean_terrain.py`. It writes a clean `terrain.json`.
4. `pf assets`
5. `pf web`

There is no `pf render` step here, because this example has no Cycles render. To redo the shell fit from the photo,
run `python3 measure/solve_shells.py`; it rewrites `measure/shells.json`.

## How it was made (the order that worked)

1. Facts first. Wikipedia says every shell is "composed of sections of a sphere of 75.2 metres" radius, and Lewis (1973,
   Ove Arup & Partners) says each half shell is "a curvilinear triangle standing on a vertex", with ribs that run along
   great circles through the pole. The highest roof point is 67 m above sea level. The model's ground is the broadwalk,
   3 m above the sea, so the top tip stands at 64 m. `RESEARCH.md` lists each figure with its sentence.
2. The ground. `clean_terrain.py` sets every mapped water area to sea level, strips the buildings out of the tiles,
   replaces the fault and holds Bennelong Point flat at 3.0 m above sea, the broadwalk level read off photo cc_38.
3. The shells. Each half shell is the patch of the 75.2 m sphere between two great circles through its pedestal, cut at
   the hall's centre plane. The tip, the pedestal, the back corner and every ridge point were read off the west photo
   cc_38 (0.1367 m per pixel), and `measure/solve_shells.py` fitted each sphere centre by least squares. The largest fit
   error is 0.6 m (shell A4); most are under 0.3 m. The Joan Sutherland Theatre is the Concert Hall set at 0.9 scale,
   checked against photo cc_14. The side shells between the main shells are spherical triangles on the same sphere.
4. The glass. On the first page the shells read as thin blades. The cause was the glass curtain: it carried a top over
   points no shell covered and stood in front of the shells. It was replaced by walls on the traced outline of the
   covered area, 3 m behind the shell edges, as photo cc_17 shows. The glass then mirrored the bright sky as pale
   stripes, so it became an opaque dark bronze (in the shade of the shells it is near black on every photo), lit warm
   at night. Tracing the outline on a 0.5 m grid, not on rays, stopped it folding over itself.
5. The podium and the bridge. The north ends rise in two set-back tiers under the harbour mouths, up to 17.1 m on the
   Concert Hall. The forecourt is paved in 3 m cells. `neighbours.py` builds the bridge from the published 504 m span,
   134 m summit and 89 m pylons; the deck height, 55.6 m above sea, was read off photo cc_14. The map's own bridge is
   dropped in `place.json`.
6. Clean geometry. `pf inspect` went from 50 blocking issues to 22, then 2, then 0. The fixes: the glass walls cut into
   0.25 m steps under the exact shell underside, slots in the bridge deck where the arch chord passes through it, the
   steps as one closed solid, and the north tiers inset by clipping the outline's convex hull (the old offset crossed
   itself). The 198 warnings left are not blocking: 124 normals (mostly the two shell halves winding opposite ways, not
   visible on the page) and 74 z-fighting faces on the bridge.
7. Night. `web.floodlights` adds four spot lamps on the sails (power 256 to 351, 44 degree cone), matched to the night
   photo cc_06: the sails warm white, the bridge dark with deck lamps, the city windows lit.

## Still approximate

- The podium has no window bands, panel joints, railings or lit edge, and the north tiers are plain slabs.
- The ribbed undersides of the shells are flat colour only. The glass has no mullions or folds, and its top edge under
  the shells is stepped in 0.25 m pieces, which reads as a saw tooth from the steps view.
- In the afternoon sun of cc_38 the Monumental Steps are in shade and read as one dark wall. The stair rails and the
  side stair are missing, and the forecourt is plain pale grey.
- At night the foyer glow is faint and the podium is dark, where the photo shows strong gold foyers and lit window
  bands. The page's night sky is brownish, not near-black blue.
- The bridge pylons are plain blocks and the truss is simplified.
- The viewer reads `weather.preset`, not `look.weather`, so a plain page load may open in the default weather. The
  images here were shot with `&weather=clear` on the address.

## Looks: diorama and watercolour

The pictures at the top are the web page with `#style=diorama` and `#style=watercolour` on the address. On the page:
the **Look** switch, and **Save image** for a PNG up to 4K.
