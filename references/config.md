# place.json: every key

One file describes the place. Anything missing takes the default in `engine/pf_core.py` (`DEFAULTS`). Any key can be
overridden for one run with a dotted argument: `pf render P look.exposure.day=0.6`. Colours are linear RGB, 0 to 1.
Positions are metres east, north, up from the pin. Bearings are compass degrees (0 north, 90 east).

| Key | Meaning |
|---|---|
| `name`, `lat`, `lon` | The place and its pin (the landmark's centre) |
| `timezone` | IANA name (`"Europe/London"`). The page's clocks show the present time there, summer time included. Without it they take whole hours from the longitude and say so |
| `time.date` | The date the film's clocks are worked out for (`"2026-06-21"`), so a render does not depend on the day it runs |
| `time.<tod>.clock` | `"HH:MM"` the clocks show at film second 0 for that time of day (argument `clock=HH:MM` for one run). Without it: the time the preset's sun stands there; night is 21:00 |
| `look.wind` | Wind strength in the film for flags, vanes and wind-driven parts (1; rain weather adds 1.7x, as on the page) |
| `radius_m` | Full-detail radius: mapped streets, footprints, trees |
| `far_radius_m` | How far the generated city reaches (`"auto"` = 4 x radius, 3 to 8 km) |
| `landmark.height_m` | Total height; frames the automatic views and film shots |
| `landmark.clear_radius_m` | Clear mapped footprints and trees within this distance of the pin (or use `KEEP_OUT` in `landmark.py`) |
| `landmark.remove_names` | Names of mapped buildings to drop (the map's stand-in for the landmark) |
| `landmark.clear_rects` | `[[x0, y0, x1, y1], ...]`: the landmark's own walled plot (a garden, a court) that `landmark.py` rebuilds. Mapped buildings, parks, ponds, footpaths, waterways, trees and benches whose centre lies inside are dropped (the far ring's copies too) and nothing is generated there. In `landmark.py`, `mp.extra_trees = [(x, y, z, scale, kind, rot), ...]` plants trees there that the engine and the page draw like its own (kind: 0 broad, 1 round, 2 tall, 3 palm, 4 conifer) |
| `landmark.foot_m` | the landmark's lowest point in metres when it steps down a slope on purpose (the Taj Mahal's river terrace stands on a wall down to its bank). Without it the build fails when the lowest point is under -1 m |
| `web.diorama_trees` | `{accent: 0.04, greens: [[r, g, b], ...]}`: the page's diorama crown colours for this place (default: bright model-railway greens, 18 % autumn accents). Calm them for a dry-climate garden |
| `web.floodlights` | lamps the page aims at the landmark after dark: `[{"from": [x, y, z], "to": [x, y, z], "power": 120, "angle": 30, "color": [1, 0.8, 0.55]}]`. `power` divided by the distance from `from` to `to` is the light at `to`: about 2 is a soft wash, 5 is bright. The fall-off flattens near the lamp and all lamps together stop at a soft ceiling, so a surface never burns out. The full light covers 0.4 of `angle` and fades out at 1.35 of it |
| `web.moon` | The page's nights under a full moon, for a place that nobody floodlights (the Taj Mahal, Machu Picchu, a rock in the jungle): a cool light with soft shadows, `0` to `2`, `1` a bright full moon. Default 0: a lit city needs none, and an unlit place is black without it |
| `web.loader` | the loading screen: `{"place": "City, Country", "status": "..."}`; every key is in `viewer/build.py` |
| `web.credit` | one more credit line under the OpenStreetMap one at the foot of the page panel, for other data the scene uses (for example the elevation tiles) |
| `refs.target` | The photo the still must match |
| `cameras` | Written by `pf camera --photo refs/FILE`: one solved camera per extra reference photo, keyed by the file's name, with its `photo`. Renders as the view `photo:<name>`; `pf outline --photo <name>` scores it |
| `facts` | Published figures the model must meet: `[{"what", "value", "measure", "tol", "tol_m", "z", "match", "source", "hard"}]`. Checked on every build, shown by `pf verify`, written to `renders/ACCURACY.md` (SKILL.md section 5) |
| `camera` | Written by `pf camera`: `focal_px`, `horizon_row`, `height_m`, `distance_m`, `bearing_deg`, `offset_right_m`, `ref_w`, `ref_h` |
| `views` | Extra cameras: `{"name": {"from": [x, y, z], "to": [x, y, z], "lens": 35}}`. Add `"level": true` for a level camera with the lens shifted (verticals stay vertical), `"ground": true` to add the ground height to the camera |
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
| `region.hedges` | Share (0 to 1) of parks and lawns that get a clipped hedge and shrub beds along their edge, and of divided roads a hedge down the middle. Default 0: the map does not carry them, so switch it on only where photos show them (Dubai 1, Shanghai's Lujiazui lawns 0.4) |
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
| `region.walls_tall`, `region.walls_big` | Optional palettes for buildings over 28 m, and for lower ones over 700 m2. Without them every building draws from `region.walls` |
| `region.mat_walls` | `{"brick": [[[r, g, b], weight], ...], "stone": [...]}`: wall colours for buildings the map tags with that `building:material` but no colour |
| `region.plain_kinds` | Building kinds (`castle`, `city_wall`) or mapped colours (`#dfd8bf`) drawn as bare masonry, without rows of windows |
| `region.hide_covered` | `true`: a building mapped twice, or a part wholly inside a bigger one, is drawn once; their walls would coincide and flicker |
| `region.facade_styles` | The page's window layouts by weight: `{"punched": 0.6, "ribbon": 0.1, "piers": 0.15, "balcony": 0.1, "grid": 0.05, "shops": 0.4}`. One layout per building, brick always punched; `shops` is the share with shopfronts. Without the key every building has the same grid |
| `region.pitched_share` | Share of small buildings with pitched roofs (from 0.8 up also in the far ring's mapped towns; `far.pitched_share` sets that alone). `region.glass_share`: tall buildings as curtain wall |
| `region.roof_tanks` | 0 to 1: rooftop water tanks (South Asia, Mediterranean, Latin America) |
| `region.weathering` | 0 clean, 1 monsoon streaks and patchy roofs |
| `region.trees` | Mix of `broad`, `round`, `tall`, `palm`, `conifer` (spruce), `cypress` (slim Mediterranean one), `pine` (umbrella pine). Look up what grows there: spruces do not stand in Rome. `region.tree_density`: multiplier. `region.street_tree`: the kind planted in rows along boulevards, medians and the waterfront (default `palm`) |
| `region.ground` | `[dark, light]`: bare land, when the default earth and worn grass is wrong (desert cities: sand) |
| `region.water`, `region.sea` | Body colours. `region.shore`: `soft` or `wall`. `region.wind_bearing`. `region.water_rough` (0.05, a still lake; 0.15 to 0.25 for a busy, choppy river) and `region.water_wave` (2.0) |
| `neighbours` | A list of overrides for single mapped buildings: `{"match": "part of its name"}` or `{"at": [x, y], "r": 0}`, optionally `"part": true` or `false` (only a mapped 3D part, or only an outline, when both carry the name), then any of `height_m`, `walls` and `roof` (linear RGB), `glass` (0 or 1), `drop` (true: `neighbours.py` models it by hand). `pf neighbours P` lists the candidates |
| `decks` | Bridge decks the project models itself, high over the water or the land. What the map has inside one goes up onto it: bridge ways and anything over water, with their vehicles, people, trains and lamps. A street on land that only passes under stays on the ground. Give each deck as `{"line": [[x, y, z], ...], "half_width": 25}`: the centre line, `z` the deck's top in scene metres at each point. Or `{"name": "part of the mapped way's name", "z": 55.6, "half_width": 25}` for a level deck along the named ways. The deck stops at the ends of `line`, so run it on until it meets the ground |
| `decks[].draw`, `.traffic`, `.lamps` | `draw` (false): the engine lays no street, slab or rail there, because the model carries them; true: it draws them at deck height. `traffic` (true): false leaves vehicles, people, trains and lamps off the deck as well. `lamps` (true): false when the model has its own lamp posts |
| `infill.density` | `"auto"`, 0 (off) to 1: lots along streets the map shows without buildings |
| `infill.lot_m`, `infill.floors` | Lot size range and floors of generated buildings |
| `infill.roads`, `infill.gap_m`, `infill.setback_m`, `infill.clear_m`, `infill.drop` | For a packed old town whose streets are mapped and houses are not: the street kinds that get houses (`["residential", "tertiary"]`), the gap between houses (default `[1, 5]`; under a metre they stand wall to wall), the distance to the kerb (`[2.5, 5]`), how close to a mapped building one may stand (30), and discs `[x, y, r]` that stay empty (the monument's own ground, where the roads are tour roads) |
| `far.urban`, `far.trees` | Density of the generated far ring (used only where the map has few buildings there) |
| `far.fill` | `true`: rows of plain houses on the far ring's mapped residential land, where the map has the quarter but not its houses. `{"floors": [3, 8], "max": 14000, "areas": [[[x, y], ...]]}` adds outlines of built-up land the map leaves blank (say so in RESEARCH.md: the outline is yours, the houses are generated) Used only where the far ring is the mapped one (`far.mapped_min`); `far.drop` discs stay empty. |
| `far.mapped_min` | From this many mapped far buildings on (400), the far city is the mapped one, not a generated ring |
| `look.haze_glow` | Brightness of deep haze (0 = off; 0.5 to 1 stops the far haze reading as a dark wall). `look.haze_color` |
| `look.sky_mirror` | How much of the camera's sky brightness reflections see (1) |
| `look.night_glow` | Glow of the night sky over a city (1; 2 to 3 for a big one). `look.window_light`: lit-window strength |
| `region.glass_ripple` | How far each curtain-wall pane sits out of plane (0.03); `region.tower_tops`: false = plain flat lids |
| `life.rotor_blur` | 1: helicopter blades as a smeared disc, the way a camera sees them; 0: sharp blades |
| `life.vehicles`, `life.people` | 0 to 1. `life.street_lamps`: true or false |
| `life.no_cars` | Car-free circles, `[[x, y, radius], ...]` in metres from the pin: no moving traffic and no parked cars inside them (the Taj Mahal's 500 m zone, a pedestrian old town) |
| `life.bus_share` | Share of buses among the vehicles on main roads, 0 to 1 (default 0.07). Raise it where buses fill the street, from a traffic count or a street photo of the place |
| `life.night_people` | Share of the walkers still out after dark, 0 to 1 (default 0.6). Near 0 for a park or a monument that closes at dusk, 0.9 for a square that fills up in the evening |
| `life.fountain_hours` | When the fountain jets (`pf.jet`) play, by the clock of the place: `[[13, 13.6], [18, 23]]`. Outside these hours the basin lies still. Without the key they always play. `#jets=1` in the address shows them at any hour |
| `life.walks` | People where the map has no path (a stair, a stage, a bridge deck): `[{"p": [[x, y, z], ...], "people": 20, "width": 2}]`, `z` the floor they walk on, left out = the ground. They go there and back and keep to one side. From code: `pf.walk`, `pf.stand` |
| `life.helicopter` | 1 or 0. `life.heli_radius`, `life.heli_height` in metres (0 = from the landmark's height), `life.heli_bearing`: where on its circle it is at time 0, `life.heli_speed` (30 m/s), `life.heli_clear_m` (60): the distance it keeps from the landmark and from buildings; the circle is widened or raised to hold it |
| `life.balloon`, `life.smoke`, `life.birds` | What the page starts with (each has a switch in the panel): a hot-air balloon (`false`; set `true` only where balloons really fly, many landmarks stand in closed airspace), chimney smoke (`true` from 35 degrees latitude, off in hot countries), bird flocks (`true`) |
| `life.smoke_from` | Tops of real chimneys that smoke, `[[x, y, z], ...]` in scene metres. Without it the page picks a few low flat roofs. Set `life.smoke` to `false` where homes do not burn fuel (Reykjavik is heated by hot springs) |
| `region.seasons` | Months in which the place really looks that way: `{"winter": [12, 1, 2, 3], "autumn": [10, 11], "blossom": [4]}`. `winter` means lying snow. For a city whose trees are bare in winter but where snow is rare (London, Paris, Washington) use `"bare": [12, 1, 2, 3]` instead. The page opens in the season of today's date at the place; `#season=summer` overrides it. Without the key it is always summer |
| `web.seasons` | The seasons the page's menu offers, for a place where some never come: `["summer"]` for Dubai or Giza, `["summer", "autumn"]` for Sydney. Without the key every place offers all five, except one in the tropics that lists no `region.seasons`: it has summer only and no menu |
| `terrain.level_lakes` | Default true: each still water (lake, pond, basin) gets one level, a low one from the survey under it, and lawns mapped across it are cut away. A long thin polygon that falls is treated as a river and keeps its slope. Set false when a large lake is really mapped as several steps. |
| `terrain.sea_level` | Default true, needs a terrain source that knows the pin's height above the sea (`pin_m`). The sea lies at exactly that level out to the horizon. Harbours, estuaries and tidal rivers (large water within 3 m of it) share one height. |
| `region.shore_foam` | Page: the surf line at the water's edge. By default a harbour, bay or the coast's sea has it (1), a river found level with the sea has a faint one (0.35), and lakes, canals, pools and other rivers have none. One number (0 to 1) sets all water; a table sets it by mapped name or kind, such as `{"river": 0.3, "Burj Lake": 0}`. |
| `region.quay_color`, `region.quay_max`, `region.quay_slope`, `region.quay_top` | For `region.shore: "wall"`. The wall's stone (linear RGB), the highest bank that still gets a wall (9 m), how far the land may climb in the 10 m behind the shore before it counts as a natural bank (3 m), the width of the coping (0.5 m). |
| `region.fit_rivers` | Default true: a river or canal without a mapped width is made as narrow as the streets beside it leave it (the default 30 m flooded the quays of city creeks). |
| `region.ice` | What the water does in winter on the page: left out = stays open (most rivers, harbours, the sea), `full` = frozen over (a mountain lake), `floes` = open water with drifting pans of ice (the St. Lawrence at Quebec). `region.ice_drift` `[east, north]` in metres a second is the way the floes move with the current |
| `life.boat_jitter` | Metres a boat may lie off its place in the lane, either side (15) |
| `life.boat_lanes` | River traffic: a list of centre lines `[[x, y], ...]` drawn along a river; boats (assets with role `boat`) run both ways in two lanes each side. `life.boats` (0.5): how many, 0 to 1. Ferry, cargo ship, tug and tour boat each float at their own painted waterline; `life.boat_draft` (1.6 m) sets how deep any other model sits. A line whose last point equals its first is a closed run: boats go one way round it and never jump from its end to its start (a ferry in and out of its quay) |
| `life.boat_models` | The boat models that may sail, such as `["tourboat", "ferry"]`. By default the water decides: sea and harbour get ferries and ships; a river or canal gets the engine's own long glazed tour boat (`tourboat`), ferries only where the map has a ferry route, and ships only where the water is 250 m wide or more. A lane no model suits stays empty. |
| `life.boat_turn` | Metres of radius for the bends of a boat lane, default 45. A lane drawn with sharp corners is rounded, so that a boat turns the way a boat turns. |
| `web.water` | `{"deep": [r, g, b], "shallow": [r, g, b]}` (linear): the page's lake and river body colours, for brown or green water instead of the default teal |
| `web.simplify_deg`, `web.simplify_min`, `web.mesh_tris_max`, `web.quant` | Page size, for every mesh but the landmark's. Meshes of `simplify_min` faces (60000) or more get their flat neighbours merged (planar dissolve, angle limit `simplify_deg` degrees, 0.5; 0 = off), then collapse-decimated to at most `mesh_tris_max` triangles per object (100000; 0 = off), each material on its own so borders stay, and `ground_drop` (0.2 m) lowers a decimated ground so it cannot poke through streets. `quant` (64): positions snap to 1/quant m and normals to 1/128 so gzip packs them tighter (0 = off) |
| `web.windows` | Window shape of the mapped buildings that have no facade of their own, for old towns: {"side": 0.32, "sill": 0.28, "head": 0.78, "shutter": [0.10, 0.13, 0.08]}. `side` is the wall left and right of the window as a share of a 3.4 m bay, `sill` and `head` are shares of the storey height, `shutter` (optional, linear RGB) colours half of the windows as closed shutters. Without it windows are wide, as in modern blocks |
| `web.refine`, `web.refine_max` | On terrain the ground, streets and lawns are split again wherever a thinned face lies more than `refine` metres (0.12; 0 = off) above or below the real ground, so paths stay in sight on slopes. At most `refine_max` new triangles per object (60 % of `mesh_tris_max`), the worst places first |
| `web.far_from_r`, `web.far_low_m` | Page size: beyond `far_from_r` x radius (2; 0 = off) only one in three generated buildings lower than `far_low_m` (12 m) is sent: they sit in the haze and a dense city's far ring is most of the boxes |
| `web.paved_lift`, `web.lawn_max`, `web.deck_lift` | Page, anti-flicker heights in metres: lawns and medians lie at most 0.075 over the terrain, paved areas (paths, plazas) stay at their usual height (`paved_lift` raises them, default 0: a lift of 0.1 covers lawns and aprons the landmark lays itself); bridge asphalt goes up 0.04 (paver 0.08) over the bridge concrete. Positions keep 4 mm in height (`web.quant` rounds only x and y) |
| `web.water_lift` | Page: flat layers lying on a river's or lake's surface (roads, paving, lawns, thin sheets; pools excepted) are raised to this many metres (0.3; 0 = off) above the water so it does not flicker against it |
| `web.links` | Links shown in the Three.js page's panel: `{"Read the article": "https://...", "GitHub": "https://..."}` |
| `web.rock` | `{"color": [r, g, b], "from": 0.55, "to": 0.38}` (linear): the page paints ground this steep as bare rock, fading in between the two values of the ground normal's up component (`to` is fully rock). For a mountain site whose cliffs the photos show bare. Close up it has beds with a ledge and a joint, cracks and scrub, and in winter snow lies on the ledges: `bed` is the bed height in metres (default 2.4), `scrub` 0 to 1 (default 0.6; 0 in a desert) |
| `web.far_mosaic` | `false` turns off the roof mosaic the page paints on far ground (default on, for a city). On mountains it reads as a checker pattern |
| `relief` | What `pf relief P` makes and how it is used, all optional: `reach_m` (28000), `tree_line_m` and `snow_line_m` (metres above sea level; guessed from the latitude, look them up), `from_m` / `to_m` (metres from the pin where the ground hands over to the texture; 1.35 and 1.7 x radius), `palette` (`{"wood": [[r, g, b], [r, g, b]], ...}` dark and light, linear; keys `wood`, `meadow`, `alp`, `shrub`, `rock`, `scree`, `ledge`, `field`, `town`, `bare`, `water`, `snow`). `false` = not used. Run `pf relief` again after changing anything but `from_m` / `to_m` |
| `web.balance` | `[r, g, b]`, e.g. `[1.045, 1.0, 0.915]`: diorama look only, takes the sky's blue off pale stone and white paint by day; fades out at night |
| `web.water.real` | `true` beside `deep` and `shallow`: the diorama look keeps the river's own colour (a brown Mississippi) instead of toy teal |
| `web.patterns` kinds `plaster`, `courses` | `{"kind": "plaster", "under": [r, g, b], "worn": 0.45}`: old painted plaster, the coat below showing in patches. `courses` takes `"age": 0.75`: dark lichen on old stone |
| `web.forest_ground` | `true`: the page speckles the ground with canopy colour, so a slope between trees reads as forest, not lawn |
| `web.tree_full_r` | Metres from the centre (default 1.05 x radius) within which the page draws full trees; beyond it, a lighter canopy (in diorama style, a low trunkless crown). Lower it for a large forest: 450 took Machu Picchu's 130k trees from 4 to 16 fps |
| `web.masonry` | List of material names the page draws as stone block masonry (random blocks with dark joints), for example `["mp_granite"]`. Off unless listed |
| `web.masonry_size` | `{"material name": [width, height]}`: stone size in metres for a material in `web.masonry`, laid less regularly than the default 0.58 x 0.40 (field stone houses: 0.36 x 0.22) |
| `web.patterns` | `{"material name": "brick"}`: what the page draws on a material, at its real size. `{"kind": "courses", "size": [0.95, 0.55]}` is old cut stone in level rows with rain stains (block length and height in metres). `brick` (76 mm courses, running bond, joints), `copper` (green sheets with seams, run-off streaks and patina), `metal` (the same for dark or bare sheet roofs), `setts` (0.12 m granite rows; `{"kind": "setts", "angle": 26.4}` turns them to the building). `{"kind": "steps", "rise": 0.165, "foot": 4.2}` draws steps on a slope that runs through their edges, `foot` being the height of its lower end (`pf.flight` sets this up by itself). A name ending in `*` matches every material that starts with it. Each fades to one tone from afar |
| `areas.skip` | List of land-use kinds (`forest`, `scrub`, `wetland`, ...) not draped as fills; the ground colour (`region.ground`) shows instead and their trees are still planted. On a wooded mountainside the draped forest made millions of faces |
| `render.w`, `render.h`, `render.samples`, `render.preview_pct`, `render.preview_samples` | Stills |
| `film.fps`, `film.w`, `film.h`, `film.samples` | Films |

## Defaults that changed in December 2026

A project made earlier can look a little different after an update. The key brings the old look back.

| What | Before | Now | To get the old look |
|---|---|---|---|
| Clipped hedges round lawns | always | none, since most were invented | `region.hedges` 1 |
| Paving on the page | 0.10 m above its place | at its place, so lawns and steps you lay yourself stay visible | `web.paved_lift` 0.1 |
| Chimney smoke on the page | everywhere | only 35 degrees or more from the equator | `life.smoke` true |
| Low banks with `region.shore` "wall" and terrain | a wall at least 1 m high everywhere | a wall only where the land stands above the water; a bank that keeps climbing stays natural | none, build the wall in `landmark.py` |

Mapped shapes the engine builds on its own (no keys):

- `roof:shape` dome or onion on a round outline gets a dome, `roof:height` high, or half its width. A dome part that starts on the ground with no height is a globe (30 m wide or more) or a half ball. One as high as it is wide is a globe.
- `roof:shape` hipped-and-gabled or pagoda is an East Asian hall: deep eaves, upturned corners, a gable over a hipped skirt. A pagoda gets one skirt of eaves per level.
- `roof:colour` colours these and pitched roofs. A `neighbours` entry with `roof` wins over it.
- A long thin part with `min_height` 3 to 25 m and nothing under it stands on columns, never on a road, a railway or water.
- A mapped pier in the water stands on piles when it reaches the bank. Otherwise it is a floating pontoon with a gangway.
- Car parks have painted bays; parked cars stand in them with gaps.
- A lawn, marsh or beach that laps over water is cut off there, so it does not climb the bank or river wall.

`web.strip_tris_max` (50000): paving, kerbs and road paint up to this many triangles are not thinned for the page, because thinning breaks narrow strips into diamonds. Larger ones are thinned as before.
