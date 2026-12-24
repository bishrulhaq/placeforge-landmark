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

## Neuschwanstein (December 2026)

- Against a low sun, forest and meadow turned grey-white. The renderer gives every rough surface a mirror sheen at
  grazing angles; leaves, soil and rock have almost none. They are matte now. Always look at one view toward the sun.
- A cliff coloured triangle by triangle shows its triangles, however good the survey under it is. Use one `pf.rock_mat`
  on a smooth-shaded mesh and let the material carry the moss, stains and joints.
- Falling leaves need a tree. They used to fill a box as tall as the view was wide, at up to 3 m each, so Tokyo's sky was full
  of leaves at 150 m. Now each one lets go of a real crown, is 10 cm wide and lands under it. From the air you see none,
  which is right. The same test fits anything that fills the air: where does it start, how big is it, where does it end.
- Big flat leaves read as crumpled paper from 100 m. Crowns in leaf are lumpy soft balls with a fringe of small leaves;
  the open leaf clusters are kept for winter, where they are cut to twigs.
- The map file holds the radius and the far ring, and the ring repeats roads, streams and ponds. A project that removes a
  thing from the map to model it must remove it from both, or the old one shows through the new.
- A lake draped on terrain tilts by metres. Set its cells to one level before anything floats on it.
- `check moving` compares boats with the water height. A warning there found a lake that looked fine from the castle.
- Two of the ready-made view buttons were useless: one camera stood inside a tree, the other saw only sky. Nobody had
  pressed them. The export now runs `check views`; press each button yourself as well.
- Walk the courts at eye level. A house had no wall above the lower roof that leans on it, so its chimney hung in the
  open. From the air and in `pf inspect` it looked complete, because nothing floated or crossed.
- On a phone the open panel covered the castle. On narrow screens the panel now starts closed and the lens is wider.
- Flat ice on the lake looked like paper. The pieces need an edge you can see and a slightly different tone each.

## Trees that fit the place (December 2026)

- Spruces stood round the Colosseum because `conifer` was the only evergreen. `pine` (umbrella pine) and `cypress` did more
  for "this is Rome" than any work on the building.
- Green crowns in Washington in December gave the page away as a model. `region.seasons` now has `bare`.
- A bare tree cut out of its leaf clusters looks like shredded metal from ten steps away. Close trees need real branches.

## Night on the page (December 2026)

- Bright lamp globes over black snow look wrong at once: light has to land on something. `pf.glow` gives every lamp a pool
  of light that also reaches walls, trunks and people.
- Not every window is lit. A facade with all its windows white reads as cardboard; light about a third, unevenly.

## Big Ben, moving parts (December 2026)

- The dials were painted at 10:10 for every hour of the day. Anything that moves in the real place is a separate
  object, registered (`pf.clock`, `pf.flag`, `pf.spin`, `pf.fall`), or the place looks dead.
- The numerals had been mirrored on all four faces (III on the left) and no render comparison caught it: zoom a dial
  to full size and read it. Take hand lengths from the photo's dial, not from the published overall length (which
  includes the tail).

## Speed of the page (December 2026)

- `logarithmicDepthBuffer` writes depth per fragment, so the GPU shades every hidden tree. Writing the same value in the
  vertex shader for small-triangle things (`vertexDepth`) halved the frame time of a 78,000-tree forest.
- One canvas gradient per tree cost 2.4 s of load. A loop over a typed array does the same spots in milliseconds.
- Measure before adding levels of detail: what was expensive was not what looked expensive (ambient occlusion and bloom
  cost almost nothing here, depth writes and a ground disk hidden under the terrain cost a lot).

## Paths that stay on the ground, and a soft horizon

- A thinned lawn hides the paths drawn on it. On the National Mall 20 % of the path area was under grass, by up to 4 m: merging flat
  neighbours keeps the height of every remaining point, but a face 200 m long runs straight through hollows and humps. The exporter now
  splits such faces again (`web.refine`), and the page tests ground and lawns for depth as if they lay 0.4 m lower. The second half needs no
  new export: `python3 viewer/build.py P` is enough.
- Triangles without width cost as much as real ones. A few slivers in a lawn outline, cut to the terrain grid, became 182,000 of that page's
  193,000 lawn triangles and 58 seconds of every export. `pf.drop_slivers` removes them before the cut. When a layer has many more triangles
  than twice its points, look for slivers.
- Lawns are built on the terrain grid's own points from the start (`pf.fill_ground`, a constrained triangulation). The old fill used the
  outline only: long thin faces from edge to edge, cut afterwards into 1.8 million pieces on the National Mall. Now it is 355,000, built in
  1.3 seconds. Cutting only the edges that leave the ground was tried too and was slower (146 seconds for the lawns against 19).
- The ground is lowered under streets when the scene is built. Anything that adds ground points later has to use that lowered height
  (`pf.gz_arr(x, y, "low")`): the first version of the exporter's refinement put its points back at full height, and on Neuschwanstein's
  slopes 8 % of the path area sank into the hill (1.3 % after the fix). It also spends its triangles under paths first now.
- Never raise a ground layer to win a depth fight. Paving lifted by 0.1 m covered the whole green of the Piazza dei Miracoli, which the
  project lays 0.2 m over the ground, and every automatic check still passed. Compare each new page with the last good one, view by view.
- Rock painted in one tone reads as bare soil, worst of all in the snow. Beds, joints, cracks, a little scrub and snow on the ledges fix it.
  Season tints are for lawns: keep them off rock.
- Do not invent planting. The generator put clipped hedges round every lawn of every city because the first city with lawns was Dubai. They
  are off now unless `region.hedges` asks for them. Before you switch it on, find a photo that shows them.
- Sun glints on glass towers are about a hundred times brighter than the sky. In the blurred water mirror they smear into white columns, so
  the mirror's brightness is capped by day and left alone at night, when lamps should shine in the water.
- Land and sea fade to the colour of the sky just above the horizon. With one fixed haze colour a hard line showed where the world ends.
- After an export, look at the paths from 100 to 300 m away, not only at the landmark: broken paths show there first.

## Water that lies flat (December 2026)

- A survey is rough over water: spray, piers, bridges and the seabed are in it. Draped on that, the Golden Gate's sea
  tilted over 190 square kilometres and rose to 34 m, and nobody had noticed because every view looked down on it.
  Look across the water from 3 m up, once, at every place that has any.
- One height per polygon, set on the water's own points. Reading it back from the terrain grid lets the shore points climb
  the bank.
- Ships take their height from the water near the centre. Taking it from the last lake in the file put them on a hill.
- A 5 m terrain grid cannot make a quay: the ground slopes from the bank to the bed over a whole cell and cuts through
  the wall in a row of teeth. The points beside the wall have to move to it, and the page's mesh thinning must leave them alone.
- Not every steep shore is a quay. Where the land keeps climbing behind the waterline it is a natural bank, and a wall there
  looks like a dam.

## A town of streets without houses (December 2026)

- In much of the world the map has every street and almost no house. Giza stood in empty sand with a street grid drawn on it,
  when the real plateau ends at a wall of brick flats. The build log gave it away: 511 buildings for 1,430 roads. Look at that
  ratio at every place; under one building per road the town is missing, and `infill` and `far.fill` put it back.
- Keep generated houses off the monument's own ground. Its roads are tour roads, and no map tag says so.
- A generated town takes the page's wide modern windows unless `web.windows` says otherwise. Old Agra looked like a business park
  until it had small windows and shutters.

## Night, looked at from far and near (December 2026)

- Look at night views through a long lens and from far away too. Stars drawn as cells of a grid were fine at 24 mm and white squares
  at 200 mm. They are points now, and a big city shows only the bright ones.
- Block, brick and sheet patterns on a curved surface (a statue, a rounded wall) far from the pin once smeared into noise, because the
  distance along the wall changed with every pixel's direction. The viewer now measures along the nearer map axis there. Look at one curved
  wall up close in the page before you add joints as geometry.
- Stone does not glow. A wall with lit rooms behind it needs `glow=0.1` in `pf.viewer_facade`; the default lights the whole wall, which
  is right for a tower with lit fins and turned Paris into beige slabs.
- What a pattern becomes when it is smaller than a pixel must be its own average, or a town changes brightness as you fly away.

## Shores, boats and mapped shapes (December 2026)

- Surf belongs to the sea. A pond, a canal or a slow river with a white foam line reads as wrong at once; the engine now decides by the
  kind of water (`region.shore_foam`).
- Boats follow the water too. A cargo ship on a city river gives the place away. Float each model at its own painted waterline, or red
  bottoms and propellers hang in the air.
- Look for the islands. Rome's Tiber Island, the Ile de la Cite and Roosevelt Island were all drawn as river, because those maps were
  fetched before the fetcher cut islands out of the water. `pf map P --water` makes the water shapes again from the saved download, offline,
  and touches nothing else in the map.
- Never thin narrow strips (pavements, kerbs, road paint) with a collapse decimation: they turn into diamonds.
- A map area that laps over a river must be cut at the waterline, or the lawn climbs the river wall as a green ramp.
- Cars in a car park stand in bays with empty ones between them. An even row along the edge looks like a fence.
- A change that draws one more random number moves every boat after it. If a boat then lands ashore, its lane was wrong before: move the
  lane, never the check.

## Floodlights, bridges and the first night switch (December 2026)

- A floodlight close to its wall burns a white hole in it. The page now flattens the fall-off near the lamp and all lamps together stop at
  a soft ceiling; choose `power` so that power divided by the throw is about 2.
- A river or lake cut into pieces round its islands is still one sheet of water. The engine gives pieces that meet along a cut the same
  level; before that, a strip of land ran across the Tiber at each seam.
- Cars drive on the deck of a modelled high bridge only when `decks` says where it is. Read the export's `check decks` line.
- Switching the floodlights on once froze the page for up to 2.7 seconds, because every material was compiled again in one frame. The page
  now prepares the night set in the background after loading. When you add a light, never change the number of lights in the frame loop
  (`visible`, `castShadow`): change its intensity.

## Windows on low ground
The generated town at Nazlet el-Semman, 40 m below the pyramids, had blank walls: the building shader started the first row of windows at
2.8 m above the pin, not above the street. Whatever a shader measures upward on a wall (ground floor, splash dirt, first windows) is
measured from the ground at that wall: `gz` on the city mesh in Blender, `aGz` on the page. Check one street well below the pin and one
well above it.

## Rain, litter and what a season may show
Umbrellas stood at the ground's height while their owners walked on a deck: whatever is attached to a walker takes the walker's own height
(`P.z` on the page). Look at every raised path in the rain. A real umbrella is 1.1 m across and mostly dark. Litter made from noise turns
into blotches at eye level; draw single leaves, one per cell, and fade to their mean colour past 30 m. A season that never comes to a place
is not offered there: `web.seasons`.

A shader that does not compile throws no exception. The page runs on and the objects that use it are missing: a helper with `fwidth` in the
noise code, which vertex shaders share, took all the trees away. `pf shot`, `pf inspect` print console errors; read them.

## Nights without floodlights
Machu Picchu and the Taj Mahal were black, or lit like a stadium. Look up whether a place is floodlit at all. If not, give it the moon
(`web.moon`) and only the lamps it has. The night sky follows the size of the mapped city by itself: warm at the horizon over Paris, deep blue
with more stars over the Andes.

## What only a visitor finds
Pictures of single views never showed these: coming back to the tab lowered the quality each time until the page was at its worst, a slider
could not be moved with the arrow keys, and after the browser took the graphics memory away the sky's light was gone. Run
`python3 tools/test_page.py P` on a finished page; it does what a visitor does and takes under a minute.

## Fountains

- A jet drawn as a tube reads as a mast from across the water and as a chess pawn from close by. What the photos show is a thin core that
  breaks into drops at a pointed tip, a skirt of falling water that is widest low down, and a veil of mist that joins one nozzle to the next.
  After dark the light comes from the nozzles, so the foot is bright and the tip is dim.
- A fountain has opening hours like anything else. Look them up, put them in `life.fountain_hours`, and check three pictures: before the first
  show, during it, and after dark.
- A page held still for a picture (`#freeze`) must jump to the state it would reach, or a test shows a fountain that never starts.
