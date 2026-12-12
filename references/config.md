# place.json: every key

One file describes the place. Anything missing takes the default in `engine/pf_core.py` (`DEFAULTS`). Any key can be
overridden for one run with a dotted argument: `pf render P look.exposure.day=0.6`. Colours are linear RGB, 0 to 1.
Positions are metres east, north, up from the pin. Bearings are compass degrees (0 north, 90 east).

| Key | Meaning |
|---|---|
| `name`, `lat`, `lon` | The place and its pin (the landmark's centre) |
| `radius_m` | Full-detail radius: mapped streets, footprints, trees |
| `far_radius_m` | How far the generated city reaches (`"auto"` = 4 x radius, 3 to 8 km) |
| `landmark.height_m` | Total height; frames the automatic views and film shots |
| `landmark.clear_radius_m` | Clear mapped footprints and trees within this distance of the pin (or use `KEEP_OUT` in `landmark.py`) |
| `landmark.remove_names` | Names of mapped buildings to drop (the map's stand-in for the landmark) |
| `landmark.clear_rects` | `[[x0, y0, x1, y1], ...]`: the landmark's own walled plot (a garden, a court) that `landmark.py` rebuilds. Mapped buildings, parks, ponds, footpaths, waterways, trees and benches whose centre lies inside are dropped (the far ring's copies too) and nothing is generated there. In `landmark.py`, `mp.extra_trees = [(x, y, z, scale, kind, rot), ...]` plants trees there that the engine and the page draw like its own (kind: 0 broad, 1 round, 2 tall, 3 palm, 4 conifer) |
| `landmark.foot_m` | the landmark's lowest point in metres when it steps down a slope on purpose (the Taj Mahal's river terrace stands on a wall down to its bank). Without it the build fails when the lowest point is under -1 m |
| `web.diorama_trees` | `{accent: 0.04, greens: [[r, g, b], ...]}`: the page's diorama crown colours for this place (default: bright model-railway greens, 18 % autumn accents). Calm them for a dry-climate garden |
| `web.credit` | one more credit line under the OpenStreetMap one at the foot of the page panel, for other data the scene uses (for example the elevation tiles) |
| `refs.target` | The photo the still must match |
| `cameras` | Written by `pf camera --photo refs/FILE`: one solved camera per extra reference photo, keyed by the file's name, with its `photo`. Renders as the view `photo:<name>`; `pf outline --photo <name>` scores it |
| `facts` | Published figures the model must meet: `[{"what", "value", "measure", "tol", "tol_m", "z", "match", "source", "hard"}]`. Checked on every build, shown by `pf verify`, written to `renders/ACCURACY.md` (SKILL.md section 5) |
| `camera` | Written by `pf camera`: `focal_px`, `horizon_row`, `height_m`, `distance_m`, `bearing_deg`, `offset_right_m`, `ref_w`, `ref_h` |
| `views` | Extra cameras: `{"name": {"from": [x, y, z], "to": [x, y, z], "lens": 35}}`. Add `"level": true` for a level camera with the lens shifted (verticals stay vertical) |
| `refs.since` | Year of the place's last big change: older reference photos are marked OLD, newer ones are fetched first |
| `compare.regions` | Named boxes on the target in its own pixels `[x0, y0, x1, y1]`: sky, water, the landmark's parts. With them `pf compare` scores those; without, a 6 x 4 grid |
| `time.tod` | `day`, `sunset` or `night` (or `tod=night` per run) |
| `time.<tod>.sun_elevation`, `.sun_bearing` | Where the sun (moon at night) is. `pf sun P --when ... --tz ... --write day` computes it |
| `look.exposure` | Per time of day, in stops |
| `look.style` | `photo` (default), `diorama` or `watercolour`. diorama: the miniature toy-city look (clean walls, saturated colour, soft sun, puffy trees, teal water, tilt-shift). Sets the keys below and others; a key on the command line still wins |
| `look.paint.amount`, `.size`, `.edges`, `.wobble`, `.paper`, `.border` | Watercolour finish (0 = off; the watercolour style sets 1): brush patch size and edge wobble as shares of the width, edge pigment, paper grain, the ragged paper border |
| `look.tilt_shift.blur`, `.focus`, `.band` | Tilt-shift: blur as a share of the image width (0 = off), the sharp band's centre (0 bottom, 1 top) and half height |
| `look.sun_angle` | Sun disc size in degrees (0.6). Bigger = softer shadows |
| `region.trees_style` | `branch` (grown branches, default) or `puff` (round toy crowns, set by the diorama style) |
| `region.trees_faceted` | true (set by diorama): puff trees as flat-shaded low-poly icospheres with per-tree colour; false: smooth balls (watercolour) |
| `region.tree_accent` | diorama share of trees in an autumn / pink colour instead of green, default 0.18 (the page's `?accent`) |
| `look.toy_clouds` | diorama: number of faceted white puff clouds above the city that cast soft shadows and drift in films; default 8 in diorama, 0 otherwise. (`look.clouds` is the sky-painted cover, a different thing) |
| `look.toy_cloud_height` | base height of the toy clouds in m; 0 = above the tallest building (default) |
| `look.toy_cloud_shadow` | how see-through the toy clouds are to shadow rays, 0 = full black shadow, 1 = none; default 0.75 (soft toy shadows). In a still, clouds cut by the frame edge (6% margin) or over the landmark / another cloud are removed |
| `look.agx` | `base`, `mh`, `punchy`, `none` (processed tourist photos: punchy) |
| `look.saturation`, `look.contrast` | Compositor finish |
| `look.sky` | `physical`, or `gradient` with `look.sky_stops` `[[height 0..1, [r, g, b]], ...]` matched to the photo |
| `look.sky_camera`, `look.sky_light` | Sky brightness as seen, and as a light source (split to kill a cyan cast) |
| `look.sun_strength` | Per time of day |
| `look.haze` | Scatter density per metre, per time of day (0 = none). `look.haze_top_m`: thickness of the haze layer |
| `look.clouds` | 0 to 1 cover of volumetric clouds. `look.cloud_shadows`: false when the photo is in full sun |
| `region.drive` | `left` or `right` |
| `region.floor_m`, `region.default_floors` | Storey height; floors of buildings the map gives no height for |
| `region.walls`, `region.roofs_flat`, `region.roofs_pitched` | Weighted palettes `[[[r, g, b], weight], ...]` |
| `region.pitched_share` | Share of small buildings with pitched roofs. `region.glass_share`: tall buildings as curtain wall |
| `region.roof_tanks` | 0 to 1: rooftop water tanks (South Asia, Mediterranean, Latin America) |
| `region.weathering` | 0 clean, 1 monsoon streaks and patchy roofs |
| `region.trees` | Mix of `broad`, `round`, `tall`, `palm`, `conifer`. `region.tree_density`: multiplier. `region.street_tree`: the kind planted in rows along boulevards, medians and the waterfront (default `palm`) |
| `region.ground` | `[dark, light]`: bare land, when the default earth and worn grass is wrong (desert cities: sand) |
| `region.water`, `region.sea` | Body colours. `region.shore`: `soft` or `wall`. `region.wind_bearing`. `region.water_rough` (0.05, a still lake; 0.15 to 0.25 for a busy, choppy river) and `region.water_wave` (2.0) |
| `neighbours` | A list of overrides for single mapped buildings: `{"match": "part of its name"}` or `{"at": [x, y], "r": 0}`, optionally `"part": true` or `false` (only a mapped 3D part, or only an outline, when both carry the name), then any of `height_m`, `walls` and `roof` (linear RGB), `glass` (0 or 1), `drop` (true: `neighbours.py` models it by hand). `pf neighbours P` lists the candidates |
| `infill.density` | `"auto"`, 0 (off) to 1: lots along streets the map shows without buildings |
| `infill.lot_m`, `infill.floors` | Lot size range and floors of generated buildings |
| `far.urban`, `far.trees` | Density of the generated far ring (used only where the map has few buildings there) |
| `far.mapped_min` | From this many mapped far buildings on (400), the far city is the mapped one, not a generated ring |
| `look.haze_glow` | Brightness of deep haze (0 = off; 0.5 to 1 stops the far haze reading as a dark wall). `look.haze_color` |
| `look.sky_mirror` | How much of the camera's sky brightness reflections see (1) |
| `look.night_glow` | Glow of the night sky over a city (1; 2 to 3 for a big one). `look.window_light`: lit-window strength |
| `region.glass_ripple` | How far each curtain-wall pane sits out of plane (0.03); `region.tower_tops`: false = plain flat lids |
| `life.rotor_blur` | 1: helicopter blades as a smeared disc, the way a camera sees them; 0: sharp blades |
| `life.vehicles`, `life.people` | 0 to 1. `life.street_lamps`: true or false |
| `life.helicopter` | 1 or 0. `life.heli_radius`, `life.heli_height` in metres (0 = from the landmark's height), `life.heli_bearing`: where on its circle it is at time 0, `life.heli_speed` (30 m/s), `life.heli_clear_m` (60): the distance it keeps from the landmark and from buildings; the circle is widened or raised to hold it |
| `life.boat_lanes` | River traffic: a list of centre lines `[[x, y], ...]` drawn along a river; boats (assets with role `boat`) run both ways in two lanes each side. `life.boats` (0.5): how many, 0 to 1. `life.boat_draft` (1.6 m): how deep the hull sits |
| `web.water` | `{"deep": [r, g, b], "shallow": [r, g, b]}` (linear): the page's lake and river body colours, for brown or green water instead of the default teal |
| `web.simplify_deg`, `web.simplify_min`, `web.mesh_tris_max`, `web.quant` | Page size, for every mesh but the landmark's. Meshes of `simplify_min` faces (60000) or more get their flat neighbours merged (planar dissolve, angle limit `simplify_deg` degrees, 0.5; 0 = off), then collapse-decimated to at most `mesh_tris_max` triangles per object (100000; 0 = off), each material on its own so borders stay, and `ground_drop` (0.2 m) lowers a decimated ground so it cannot poke through streets. `quant` (64): positions snap to 1/quant m and normals to 1/128 so gzip packs them tighter (0 = off) |
| `web.far_from_r`, `web.far_low_m` | Page size: beyond `far_from_r` x radius (2; 0 = off) only one in three generated buildings lower than `far_low_m` (12 m) is sent: they sit in the haze and a dense city's far ring is most of the boxes |
| `web.paved_lift`, `web.lawn_max`, `web.deck_lift` | Page, anti-flicker heights in metres: lawns and medians lie at most 0.075 over the terrain, paved areas (paths, plazas) 0.10 above their usual height; bridge asphalt goes up 0.04 (paver 0.08) over the bridge concrete. Positions keep 4 mm in height (`web.quant` rounds only x and y) |
| `web.water_lift` | Page: anything lying on a river's or lake's surface (piers, low quays, bridge decks at water level; pools excepted) is raised to this many metres (0.3; 0 = off) above the water so it does not flicker against it |
| `web.links` | Links shown in the Three.js page's panel: `{"Read the article": "https://...", "GitHub": "https://..."}` |
| `web.rock` | `{"color": [r, g, b], "from": 0.55, "to": 0.38}` (linear): the page paints ground this steep as bare rock, fading in between the two values of the ground normal's up component (`to` is fully rock). For a mountain site whose cliffs the photos show bare |
| `web.far_mosaic` | `false` turns off the roof mosaic the page paints on far ground (default on, for a city). On mountains it reads as a checker pattern |
| `web.forest_ground` | `true`: the page speckles the ground with canopy colour, so a slope between trees reads as forest, not lawn |
| `web.tree_full_r` | Metres from the centre (default 1.05 x radius) within which the page draws full trees; beyond it, a lighter canopy (in diorama style, a low trunkless crown). Lower it for a large forest: 450 took Machu Picchu's 130k trees from 4 to 16 fps |
| `web.masonry` | List of material names the page draws as stone block masonry (random blocks with dark joints), for example `["mp_granite"]`. Off unless listed |
| `areas.skip` | List of land-use kinds (`forest`, `scrub`, `wetland`, ...) not draped as fills; the ground colour (`region.ground`) shows instead and their trees are still planted. On a wooded mountainside the draped forest made millions of faces |
| `render.w`, `render.h`, `render.samples`, `render.preview_pct`, `render.preview_samples` | Stills |
| `film.fps`, `film.w`, `film.h`, `film.samples` | Films |
