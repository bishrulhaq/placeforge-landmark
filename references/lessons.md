# Lessons: what made each place real

Add two or three lines per finished project. Read this before starting a new place. This file is how the skill
improves from one use to the next.

## Lotus Tower, Colombo (Nov 2026; 22 loops, 3 films)

- The diff fell 927 -> 353 over ten loops; the three biggest drops were: the near city made low-rise (1 to 2
  floors, no towers within 2.5 km), the bud rebuilt from close-ups, and the haze layer lowered from 1,420 m to 820 m.
- Real map inside the radius changed what users believed: one identified building fixed the compass (bearing 355).
- Placeholders were each noticed: box cars, peg people, a blur disc casting a round shadow. Downloaded CC0 models
  replaced all of them. Liveries were painted by position in the shader over a downloaded bus body; check the
  newest photos, fleets change colour.
- Trees close up need leaf cards; clumps alone read as green boulders.
- Night: one saturated LED colour at a time, low emission strengths, no haze slab, no cloud deck.
- Film: birds without wing motion and a frozen helicopter read as fake and were cut. Star-streak flares were cut.
- People must not be decimated: at 420 triangles a walker turned to shreds. Vehicles survive 1,100.
- A rotor's hub is not its bounding-box centre (blades make the box lopsided): use the hub material's faces.
- Viewer: 58 M triangles a frame came from hundreds of downloaded vehicles in three passes; distance culling and
  keeping small things out of reflections fixed the frame rate.

## Burj Khalifa, Dubai (Nov 2026; 7 loops, 1 film, one RTX 4090 for 143 min, $0.88)

- Look in the map before modelling. OpenStreetMap carried the tower as 35 `building:part` outlines with heights, and
  they agreed with the published tier order. The model is those outlines extruded; only the pinnacle, the crowns and
  the facade shader are hand work. The same parts showed the pin was 21 m off the tower's centre: move the pin first.
- A named neighbour can be missing from the map as fetched. The Dubai Mall is a `shop=mall` relation with a few 3D
  parts inside; the fetcher dropped the whole outline. Count the big buildings a local would name against `map/preview.png`.
- A tall landmark puts cameras above the haze. That exposed three faults at once: black ground (the haze floor lay on
  the ground plane), a dark line on the horizon (the ground ended at 30 km, the sky under the horizon is dark) and a
  bright one (a haze box as large as the ground). Check a top-down view and a high orbit early.
- Desert: `region.ground` sand, exposure about half a stop under the default, clouds off, far ring dense. With the
  default exposure every roof and the ground burn to white.
- Time one frame before and after each new detail. Spray whose density varied inside the jets made every film frame
  four times slower, even off screen; one constant density gave the speed back.
- Check the direction of anything that moves against its nose. The helicopter flew tail first (a sign), and its orbit
  passed through a 370 m tower until the clearance check raised it. Judge the nose from a frame where the travel
  direction is certain (two frames a second apart), not from one still.
- Licensed photo sources gave many views from the tower and almost none of it. The match target was a night photo;
  the day look was judged by eye against close-ups. Ask for a daylight, level, whole-landmark photo at intake.
- The user judged the neighbours next, and in the web viewer, not in the stills: generic blocks beside a careful
  landmark read as "not sane". The named neighbours need their own pass (section 5b), and every detail has to exist
  in the viewer too: arches, windows and balcony bands as geometry, floor and mullion grids through `pf.viewer_facade`.
- A pale stone in shade under a blue sky renders grey-green. Warm the base colour beyond the photo sample and check
  the shaded side against a photo of the shaded side.
- A dolly whose look point travels past the camera swings the view into the sky halfway. Keep both look points far
  from the camera path, and pick a frame from the middle of every shot, not only its ends.
- After two detail passes the user still felt "no realism at all". More small parts were not the answer; five scene-wide
  things were (now "What makes a render read as fake" in SKILL.md). The sun stood behind the subjects, so every front
  was flat grey: a real late-afternoon position that side-lights the views changed more than any model. Tower glass
  was grey noise: a tinted mirror with one tint per tower and panes a hair out of plane made the district read as
  glass. The far city was a generated ring: 38,825 mapped buildings out to 6 km put the real skyline, the low
  districts and the coast where they are. Wide lenses tilted up made towers lean: level views with lens shift.
  Deep haze with two volume bounces is a dark wall: `look.haze_glow`, and a haze layer taller than every camera.
- Know each reference photo's date. Most licensed photos of this place were from 2010 to 2015, before the opera
  house, a re-clad hotel and a mall extension. `pf photos --dates` lists them; `refs.since` marks the old ones.
  Search by a neighbour's own name to find recent photos of it.
- A canal bank mapped as coastline that ends inside the far radius closed into a "sea" over the whole city: no people
  were placed, with no error. Watch the counts in the build log after every map change; the engine now drops such
  a polygon and says so.
- Night: an even quarter of windows lit at full power is a white checkerboard. Vary the lit share per building
  (3 to 30%), the brightness per window, keep colours warm, and give the sky a glow.
- A volume lit only by the sky is blue-grey smoke. Fountain spray needs a little emission of its own by day to stay
  white, and a narrow column: a wide faint one is a ghost.
- The web viewer capped the orbit at the horizon, so every view from street level looking up at the tower was
  flipped to an aerial one. Open each view button in `pf shot` after adding views; do not assume they work.
- Delegating the named neighbours to a second agent while the engine was reworked halved the wall time. Give it one
  file, the dated photo list and the free checks (`pf build`, `pf shot`), and render its work in Cycles yourself.
- Bare lids were the loudest "no detail": every flat roof got a coping wall that follows the real outline (1 m, thin),
  then equipment sized from reality (AC condensers 1 x 0.7 x 1.1 m in rows, chillers, 4 m cooling towers on big roofs,
  lift overruns, white GRP tanks on low rise, turquoise rooftop pools with a deck, helipads on a few tall towers, patches
  of gravel and dark membrane), placed inside the footprint with a margin, not on its bounding box. The far ring of
  38,000 buildings got a parapet only inside 3 km and one box each, capped by `far.roof_boxes`, so the page grew little.
- Anything added on top must stand on something: record every flat top and every rider, and check at the end of the
  build that each rider's base z equals a roof below it and its corners are inside it ("self-check" in the log, 0 is
  the target). It caught crowns shrunk about the centroid of a concave footprint, screen walls laid on the bounding
  box, and far tanks given a 0.4 m "stand" that was never built.
- Greenery read real as geometry plus a lawn shader: mowing stripes and sprinkler-patch tones in the lawn material, clipped
  hedges and shrub mounds along park edges, grass-and-palm medians between opposite one-way carriageways, date palms
  every 10 to 14 m on boulevards and 6 m back from the lake. Name the materials "grass..." so the page shades them green.
- Water: a dark teal body (about 0.006, 0.06, 0.056 linear), a Fresnel tint toward grazing angles, broad deeper patches
  and a fine fourth ripple scale. Sky: clouds painted into the world shader (cumulus on a plane 1.8 km up with a
  sun-facing lit edge, thin cirrus at 8 km) cost nothing per frame and show from any camera height; volumes only for
  the "cloudy" weather (soft shadows). `look.weather` = clear | fair | cloudy | dust. Turning the sun disc on must
  come after the sky node's Vector input is linked, or Blender drops the input.
- The licensed aerials show the Burj Lake pale turquoise from above (about 40, 200, 170 sRGB), not dark teal: a dark body
  colour is right only at grazing angles. `region.water` is a mid teal-green with the Fresnel tint doing the depth.
- Tone check with `pf compare P <render> --tone` against the same-subject photo found the cause of "no clarity" in numbers:
  a washed, shadowless frame (5th percentile luma 130 vs 54 in the photo, contrast 27 vs 56). Lower sky fill (`look.sky_light`
  0.2), sun 4.5, thinner haze and compositor contrast 20 with the Medium High AgX look brought contrast within 4 of the photo.
- `pf inspect` on ring-shaped parts (balcony rings, rails, rims around a shaft) reports "sticks out of a concave face" because it samples the part's centroid, which lies inside the shaft. Build such rings as bays (arcs with 4 cm joints, see `arc_lathe`/`bays` in examples/lotus-tower/landmark.py) so each piece's centroid is on the ring. Close open lathe shells (floor, roof lid, top cap): an open shell breaks the inside test. Stack layered petals with a radial gap larger than the glass thickness (checked numerically), start them 0.2 m off the core, and keep decorative bumps 15 cm clear of a wall so no vertex welds by chance. Never run `pf inspect` through the heavy runner yourself: it wraps itself, and a second wrap deadlocks on the lock.
- Lake colour on the page is `web.water` {deep, shallow} in place.json (linear RGB); the default teal suits Dubai, not a green-brown lake like Beira.
- Oriental Pearl Tower (spheres, columns, lattices): build each lattice band as one welded wireframe (`bmesh.ops.wireframe` on a triangulated band), cap every tube, clip tube ends to the sphere they enter (the root toward the bar's far end), use convex prisms for mast sections, and keep rings 1 to 2 cm off a surface with the same side count as the part they wrap. Mark parts meant to overhang with `pf_cantilever`. That took `pf inspect` from 79 blocking faults to 0.
- A camera dolly that looks fine at its midpoint can end inside a canopy or tree: check the first, middle and last frame of every moving shot, not only the preview frame. Canopies at the Oriental Pearl's base lie along the gaps between its legs, so a dolly straight in along a gap ends under a sail.
- A film can be split across two rented machines with no engine change: give each machine empty placeholder PNGs for the frames the other renders (the engine skips existing frame files), encode one mp4 per machine with `-start_number` and `-frames:v`, and join them here with `ffmpeg -f concat -c copy`. Run `pf film encode` with a `PF_GPU_NAME` that has no machine, or it pulls the render machine's own `film_raw.mp4` over the joined one.
- The rented x86 machine and an ARM Mac build different generic cities from the same seed (about 10 % of boxes; one last-bit maths difference changes a branch, and every later draw from the shared random stream shifts). `pf web` now uses the baked city as the render machine built it and leaves out the local buildings inside the bake's radius, instead of dropping the baked light.
- From straight above, a river and building shadows read nearly black in Cycles (no sky fill reaches them). Raising exposure does not fix it: leave top-down stills out or add fill light.
- Check free disk space before a film: an encode or a pull that fails with "No space left on device" can look like an ffmpeg error (exit 228) or a silent partial file.

## Eiffel Tower, Paris (Dec 2026; 6 loops, terrain, film)

- An open lattice landmark shows everything under it. The engine's vehicle source models sat visible at the origin, which every solid landmark had hidden; they now live in an excluded collection. Look under and through an open landmark in the first loop.
- Measure the outline of a curved tower on the target photo (the width at each floor and the merge height) and build it from exponential segments between those points. The first guessed curve read thin and wrong from 640 m.
- Colour grading gave nothing after the shapes matched. AgX Medium High with contrast 20 crushed the trees, and a hand-set sky gradient came out grey (AgX desaturates strong blues). The default look plus a warmer low sun (`look.sun_color`) scored best: 1287 against 1771 at the start.
- Hilly or terraced ground needs `pf terrain`. The Trocadero terrace is 27 m above the tower's foot. With a flat ground the photo camera's height and every street view were wrong.
- Light effects (beacon beams, flash cards) must carry the object property `pf_fx`. Otherwise the height check reads the beam's end and fails, and the helicopter's orbit is pushed out to clear a 2.4 km "landmark".
- A camera looking steeply up (more than about 78 degrees) was turned to face straight down, because only the topdown move was expected there; it rendered a full-frame lawn. Steep views now track normally; only straight-down views use the topdown rotation.
- A floor seen from straight below reads as a silhouette against the sky, as it does in real photos from there. A test view from the side shows whether its material and light are right before you chase a "black" underside.
- Beacon beams as emissive cones read as solid white bars. Make them dim, thin, faded with distance and soft at the edges (Layer Weight facing), tilted a degree or two up.
- River boats need `life.boat_lanes` traced from the water polygon, and `life.boat_offsets` sized to the river (20 m for the Seine; the default 70 and 150 m suit the Huangpu). Use `life.skip_models` for models that do not belong (no container ships in central Paris).

- Roads laid on terrain by their corners alone cut through the ground between them: a 50 m road quad runs straight
  through every hump, and the ground showed through the Eiffel quays as light patches from the top-down shot. Now the
  flat layers are split to 8 m edges before draping (`pf.cut_to_grid`), the ground grid is split on the same diagonal
  `pf.gz` samples, and the ground is lowered 12 cm under every road, plaza, rail and lawn (`pf.sink_ground`). Exact
  per-face cutting along every grid line was tried first and never finished on the whole city: keep it bulk.

## Taj Mahal, Agra (Dec 2026; Three.js page only, no Cycles render)

- A walled complex is more than its landmark. The map's garden layer (beds, channels, cypress rows, 62 fountains) was traced
  about 10 m east of the mausoleum's 3D parts. `landmark.clear_rects` drops the map's own plot and `landmark.py` redraws the
  beds, channels and trees from the same map data, shifted onto one axis. The far ring repeats the inner ponds and beds:
  clear those too, or the page's water mask paints foam and a dark "deep" patch 10 m off the pools.
- Published part heights that add up to the stated total are the best scale: plinth 6 + body 22.4 + drum 12 + dome 23 +
  finial 9.6 = 73 m. Sources disagree on the drum (12 m vs 7 m) and the dome (23, 35, 44.4 m). The sum decided.
- A close, telephoto target photo needs depth correction before any ratio is used: rear minaret / front minaret gave the
  camera distance, and every part was scaled by D / (D + depth).
- Decorative bands round a tower or shaft must be open sleeves (`extrude(..., cap=False)`). Walls must stop at the tower's
  face, and small pavilions must stand on the garden walk, not start below it. That took `pf inspect` from 19 blocking to 0.
- Terrain tiles came back with faults here (a -3,359 m minimum). `map/clean_terrain.py` replaces the faults, blurs the noise,
  holds the walled plot at 0 and cuts the river bank 8.7 m under the terrace. `landmark.foot_m` lets the river wall go below -1 m.
- A diorama of a dry-climate place needs calmer crowns: `web.diorama_trees {accent: 0, greens: [...]}`. Even 4 % accent showed.
- A long walled complex fits a tall frame only on an oblique azimuth along it (the Taj: az 58, target 30 m east of the axis).
- Night: a landmark lit after dark gets `web.floodlights` (spot lamps that switch on with the street lights) and small
  emissive lamp boxes. Spot power about 380 at 80 m; ten times that blows out under bloom. `#moon=0.3` adds a faint moon.

## Machu Picchu, Peru (Dec 2026; Three.js page only)

- A mountain site is judged on its mountains. SRTM tiles flatten a sugarloaf peak into a smooth cone: rebuild the peak to its
  published height with a profile that steepens toward vertical and gullies down the fall line, set `web.rock` (bare rock
  on steep ground) and fetch terrain to 9 km (`pf terrain --far 9000`) so the real ranges stand behind it. With
  `web.far_mosaic: false` the far ground stays forest, not the city roof mosaic (which read as a checker pattern on hills).
- Ruins need walls, not houses: a city flattened onto lawns read as loose huts. Platforms stepped 3 m apart, kancha walls
  round rooms the map draws close together, and `web.masonry` (the stone materials drawn as procedural block masonry on the
  page) made it read as the photos. Shoot from where the postcard is taken (the Guardhouse), low, ruins below and peak above.
- Cloud forest from the ruins is a dense carpet: many small crowns, not big single trees. Hide trails you cannot see from
  the delivered views (a pale road on a peak reads as a white zigzag). 230k diorama trees ran at 4 fps: `web.tree_full_r`
  keeps full crowns near the site and draws a lighter trunkless canopy beyond (16 fps).

## Kiyomizu-dera, Kyoto (December 2026)

- The temple pin was about 78 m from the main hall. Check the mapped hall and stage footprints before centring the project. Elevation tiles smooth the cliff, so preserve the original grid and document local corrections.
- End crossbeams at their posts and split the pagoda finial shaft at each ring. Test a portrait from the actual camera position, since the uphill view can put the camera inside the forest.

## Golden Gate, second look (2026-12-13)

- Ships "in the air" were a camera under the sea: the page let the camera go below the water wherever the seabed
  lay below it. The camera's floor is now the higher of the ground and the water. When a mover looks wrong, check
  where the camera is before touching the mover.
- The mirror pass drew the seabed too. It is now cut at the water line, and far reflections on open water are
  smeared, as chop does.
- A band of stripes on the sea beside the bridge was the bridge's own shadow (deck truss and suspenders). Switch
  reflection and foam off (`#refl=0`, `#foam=0`) to tell a shadow from a reflection before fixing either.
- Reading widths off a photo needs the view angle to the faces. Tokyo Tower came out 15 % slim from assuming a
  corner-on view; the test that caught it: the widths must fall on one smooth curve down to the published base.

## Montreal Biosphere (December 2026)

- An island in a river is an inner ring of the water relation. Without `shapely` the map step leaves it flooded and
  prints a note. With it, the river is split into pieces that have no holes, and no bank is drawn where pieces meet.
- 26,000 thin tubes turned into dots at a distance. Mark their material with `pf.viewer_wire(mat, radius)`.
- A transparent glass material without a facade grid is drawn as clear glazing: faint face on, reflective toward the edge.
  Keep the alpha low (0.055 here), or the dome looks like frosted plastic.
- `pf web` spent over 13 minutes merging a perfectly flat river bed. `web.simplify_deg: 0` brought it down to 2.
- A bridge over water is drawn flat on the map. For a high one, take its roads out of `map/osm.json`, model the bridge
  in `neighbours.py` and repeat that after every `pf map`.
- Material names containing "sea" are drawn as water.
