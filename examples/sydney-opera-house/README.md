# Example: Sydney Opera House

A place built with this skill: the Sydney Opera House on Bennelong Point, its highest shell 67 m above the sea, with
the Concert Hall, the Joan Sutherland Theatre and the Bennelong restaurant on their podium, the Monumental Steps and the
forecourt, and the Sydney Harbour Bridge across the water. It was made from licensed photos, a map pin and a 1,500 m
radius. Use it as the worked example for a landmark whose form follows one stated rule (every shell is a piece of one
sphere), for fitting that rule to a photo by least squares, for a hand-built neighbour (the bridge) that replaces the
map's stand-in, for terrain that carries roof heights, and for a harbour scene with floodlights at night.

**Live 3D page:** [bishrulhaq.com/world?place=sydney-opera-house](https://bishrulhaq.com/world?place=sydney-opera-house)  ·  **Article:** [bishrulhaq.com/posts/rebuild-any-landmark-in-3d](https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d)

The page is one file of about 21 MB.

**There is no film and there are no Cycles stills for this one.** Blender ran headless to build and export the scene,
and the interactive Three.js page is the result. Every image below is a picture of that page.

| Diorama (the page, `style=diorama`) | Watercolour (`style=watercolour`) |
|---|---|
| ![The Sydney Opera House on Bennelong Point as a miniature diorama, with the Harbour Bridge behind](media/style_diorama.jpg) | ![The Sydney Opera House and the Harbour Bridge as a watercolour painting](media/style_watercolour.jpg) |

| Night on the page: the sails floodlit, gold glass in the foyers, lamps along the water |
|---|
| ![The Sydney Opera House at night, its sails lit warm white, reflected in the harbour](media/viewer_night.jpg) |

The pictures are the page itself with `style=diorama`, `style=watercolour` or `t=-8` on the address. The night look
follows two photos of February 2026. The floodlights are in `place.json` (`web.floodlights`).

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and
others). The reference photos used for measuring are listed with their licences in [`CREDITS.md`](CREDITS.md); the
photos themselves are not in this repo.

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The scene: pin, 1,500 m radius, views (harbour west, wide, shells and glass, forecourt, top, diorama, Mrs Macquarie's Chair, the steps, north-west, the bridge), an afternoon sun, `region`, `neighbours` (drops the mapped Harbour Bridge), `web` (water colours, floodlights, paving pattern, links, loader) |
| `landmark.py` | The shells as patches of one 75.2 m sphere with chevron tile joints, concrete ribs and edge beams, the side shells and the podium with its two-tier north ends |
| `glasswalls.py` | The folded bronze glass in the end mouths with its bars and canopies, and the green side walls |
| `site_parts.py` | Panel joints, window bands, canopies, railings and outside stairs, the broadwalk and sea wall, the step rails, forecourt wall, lamps, bollards, umbrellas and people |
| `neighbours.py` | The Sydney Harbour Bridge, Fort Denison and the sailing boats |
| `page_fix.py` | Run after `pf web`. The viewer ignores `look.weather`, and its sky and sea are paler than the photos; this changes those few lines in the built page. Put it in `<project>/tools/` |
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

1. Copy `place.json`, `landmark.py`, `glasswalls.py`, `site_parts.py`, `neighbours.py` and the `measure/` folder into `<P>`,
   and `page_fix.py` into `<P>/tools/`.
2. `pf map`
3. `pf terrain`. The tiles for Sydney Harbour carry roof heights (24 m of "ground" on the Opera House roof at the pin)
   and a -207 m fault. Rename `<P>/map/terrain.json` to `<P>/map/terrain.broken.json`, copy `clean_terrain.py` into
   `<P>/map/`, and run `cd <P>/map && python3 clean_terrain.py`. It writes a clean `terrain.json`.
4. `pf assets`
5. `pf web`, then `python3 <P>/tools/page_fix.py`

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
4. The glass. Each wall hangs from a clean curve just inside a shell edge. The end mouths fold out towards the floor,
   with thin bars about every 1.4 m; the side walls are green and stop on the shell in front.
5. The podium and the site. Joints, slits, window bands, canopies and the outside stair were placed from the west photo
   cc_38, the north ends from cc_17 and the steps from cc_20. The broadwalk is one slab on the mapped shore, so its
   edge drops straight into the water. The bridge uses the published 504 m span, 134 m summit and 89 m pylons.
6. Night. The glass and window bands glow gold, globe lamps line the water and floodlights light the sails.

## Still approximate

- The east side of the podium repeats the west side. Window, door and stair sizes are estimates from photos.
- The glass is simpler than the real folded panels, and its bars and the shells do not meet perfectly everywhere:
  `pf inspect` lists a few pieces of glass and shell that pass through each other.
- The water mirrors more and is smoother than the harbour usually is.
- The slope south of the forecourt is barer than the Royal Botanic Garden, and Circular Quay uses the map's plain
  buildings and piers.
- At night the stone and the reflections are brighter than in the photos.
- The bridge truss and pylons are simplified.

## Looks: diorama and watercolour

The pictures at the top are the web page with `#style=diorama` and `#style=watercolour` on the address. On the page:
the **Look** switch, and **Save image** for a PNG up to 4K.
