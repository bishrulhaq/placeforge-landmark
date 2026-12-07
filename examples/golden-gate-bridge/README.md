# Example: Golden Gate Bridge, San Francisco

The sixth place built with this skill: the Golden Gate Bridge, with its two 227.4 m towers, the 1,280 m main span,
the two main cables, 250 pairs of suspenders, the stiffening truss, the shore and anchorage pylons, the steel arch
over Fort Point and the approach towers, on the strait between San Francisco and the Marin Headlands. It was made
from licensed photos, a map pin and a 2,500 m radius. Use it as the worked example for a landmark that is not a
building (a bridge drawn in its own frame along its axis), for a pin that stands over water, for removing map areas
too big to build, and for cameras solved from photos.

**Live 3D page:** [bishrulhaq.com/demos/golden-gate-bridge-3d.html](https://bishrulhaq.com/demos/golden-gate-bridge-3d.html)  ·  **Article:** [bishrulhaq.com/posts/rebuild-any-landmark-in-3d](https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d)

The live page is one file of about 26 MB, so open it on a laptop or a desktop.

**There is no film and there are no Cycles stills for this one.** Blender ran headless to build and export the scene,
and the interactive Three.js page is the result. Every image below is a picture of that page.

| Diorama (the page, `style=diorama`) | Watercolour (`style=watercolour`) |
|---|---|
| ![The Golden Gate Bridge and the Marin Headlands as a miniature diorama](media/style_diorama.jpg) | ![The Golden Gate Bridge from Battery Spencer as a watercolour painting](media/style_watercolour.jpg) |

| Night on the page: the towers floodlit, amber deck lamps, the city lit behind |
|---|
| ![The Golden Gate Bridge at night from Battery Spencer, the north tower lit from below](media/viewer_night.jpg) |

The night lights follow the District's lighting page (GG-COLOR in `RESEARCH.md`): floodlights at sidewalk level
pointed up the towers, amber lamp heads on the roadway, red lights on the main cables and a red beacon on each tower.
The tower floodlights are in `place.json` (`web.floodlights`): six spot lamps per tower stand in for the real sets.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and
others). The reference photos used for measuring are listed with their licences in [`CREDITS.md`](CREDITS.md); the
photos themselves are not in this repo.

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The scene: pin, 2,500 m radius, views (Battery Spencer, the Fort Point sea wall, the north tower, the deck, aerial, Crissy Field, Alcatraz, the south tower pier), the sun of the photo day, `region` (conifers, the bay's water colours, headland ground), `web` (water colours, 12 floodlights, `simplify_deg: 0`), `life` (one boat lane under the bridge), Fort Point in brick colours |
| `landmark.py` | The bridge: the towers with their stepped legs, four portal struts, ribbing and stepped opening corners, saddles and beacons, the pier and its fender ring, the main cables and backstays, the suspenders, the Warren truss, floor beams and bracing, the deck with lanes, median barrier, railings and lamp posts, the 2024 net, the shore and anchorage pylons, the Fort Point arch, the anchorage housings, the approach towers, and the night lights |
| `RESEARCH.md` | The published figures behind the model, each with its source sentence, what came from the map, what was derived, and where sources disagree |
| `MEASURE.md` | What was read off the licensed photos: strut heights, the arch and pylons, colours, and how the three cameras were solved |
| `CREDITS.md` | Licence and author of each reference photo (the photos are not shipped) |
| `clean_osm.py` | Drops the two map areas larger than 5 km² (the Marin Headlands scrub and the Presidio park outline). Put it in `<project>/map/` and run it from there |
| `clean_terrain.py` | Moves the terrain back to sea level, because the pin stands over the strait. Put it in `<project>/map/` and run it from there |
| `media/` | The three images above, made from the web page |

## How to use it

```
pf init <P> --name "Golden Gate Bridge" --lat 37.819758 --lon -122.478563 --radius 2500 --height 227.4
```

1. Copy `place.json` and `landmark.py` into `<P>`.
2. `pf map`. Then copy `clean_osm.py` into `<P>/map/` and run `cd <P>/map && python3 clean_osm.py`. It keeps the
   original as `osm.full.json`.
3. `pf terrain`. Rename `<P>/map/terrain.json` to `<P>/map/terrain.raw.json`, copy `clean_terrain.py` into `<P>/map/`,
   and run `cd <P>/map && python3 clean_terrain.py`. It writes a `terrain.json` with heights above mean sea level.
4. `pf assets`
5. `pf web`

There is no `pf render` step here, because this example has no Cycles render.

## How it was made (the order that worked)

1. Facts first. The District gives a 1,280 m main span, towers 227 m above the water and 152 m above the roadway, so
   the roadway at the towers is 75.0 m. Strauss's 1938 report gives the mid span levels: roadway 266.70 ft (81.29 m),
   cable 276 ft and a sag of 470 ft (143.3 m). The deck is a parabola through those levels. The mapped tower parts
   stand 1,275.8 m apart, 0.3 % short, so the model uses 1,280 m on the mapped axis (bearing 354.69 degrees).
2. The map. Two land-cover areas were larger than 5 km²: a 28.8 km² scrub area over the headlands and the 6 km²
   Presidio outline. Cut to the ground, they turned 12,305 area faces into 20.8 million (488 s). `clean_osm.py`
   drops them, and `region.ground` gives the bare hills a grass and scrub colour instead.
3. The ground. The pin is mid span, over the sea, so the tiles put the ground at the pin on the sea floor (-94.29 m),
   and the sea surface would have stood 94 m up. `clean_terrain.py` measures from sea level and holds the sea floor
   at -3 m. `landmark.foot_m` is -3.5, and `landmark.on_water` keeps all the coast polygons.
4. The towers. The four strut bands were read off the Battery Spencer photo (cc_35) at 0.2252 m per pixel. They came
   out 1 to 3 m taller than the mapped strut parts, because the steel plate casing is larger than the members. The
   openings shrink upward, 35, 27, 21 and 19 m in the model, as Strauss describes.
5. Details. `pf inspect --pages` found 7 blocking issues on the first run: floor beams over the Fort Point arch that
   rested on nothing, a net arm inside a truss opening, and a balcony cut 1 cm into a tower leg. All were fixed in
   the model. Now it lists 34 issues, 0 blocking.
6. The page. `pf web` hung on the 2.68 million face ground. `web.simplify_deg: 0` skips that step, and the page
   builds in about 90 s.
7. Cameras from the photos. The first hero camera stood behind the Battery Spencer ridge. The tower top, the deck
   and the true horizon in cc_35 give an eye 144 m up; the view is now at (-265, 875, 152), 22.9 mm. The Fort Point
   camera was under the ground; four columns in cc_57 put it at (385, -1188, 7), 24.4 mm, with a 6 px rms fit. A
   new view from Alcatraz (cc_60) is at (4700, 760, 10), 209 mm, and its scale checks: 2.31 against 2.25 px per metre.
8. Colour. The page showed the sunlit legs near sRGB (175, 70, 60) against the photo's (227, 103, 76). The paint is
   now linear (0.66, 0.115, 0.06), and the sun is set to the photo's day, 2018-04-13 at 17:30 (elevation 25.5,
   bearing 261.8). Suspenders are drawn 0.14 m thick so they do not break up on the page.

## Still approximate

- The page's sky and water are hazier and greyer than the deep blue in the photos, and the paint reads a little pink
  in shade.
- The page's thinned ground is smoother than the real headlands. There are no shrubs in the foreground, and the north
  anchorage block shows in the hero view where a hill hides it in cc_35.
- In the 209 mm Alcatraz view two ships seem to float at deck height. From a free camera they sit on the water. The
  cause is not found.
- At night the floodlight hotspots on the undersides of the struts are too bright. The real towers are dimmer at the
  top.
- The 2024 net is built from published numbers. None of the reference photos shows it. Temporary work wraps, the
  microwave antennas and rivet heads are left out.

## Looks: diorama and watercolour

The pictures at the top are the web page with `#style=diorama` and `#style=watercolour` on the address. The diorama
picture uses a free camera: `#aerial&style=diorama&cam=1700,-1700,1100,0,0,60`. The night picture is
`#hero&t=-8` (the sun 8 degrees under the horizon). On the page: the **Look** switch, and **Save image** for a PNG up
to 4K.
