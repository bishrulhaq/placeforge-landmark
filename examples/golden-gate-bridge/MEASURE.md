# Golden Gate Bridge: what was read off the licensed photos

Pixels are original-file pixels (x right, y down). The photos are listed with their licences in refs/CREDITS.md.
Published numbers and their sentences are in RESEARCH.md; this file holds only what the photos added or checked.

## Target
cc_35_commons.jpg, "Golden Gate Bridge seen from Battery Spencer", Christoph Strässler, 2018-04-13, 1920 x 1080.
The classic view from the north-west: north (Marin) tower left of centre, the main span running to the south tower,
San Francisco behind. Sharp, full sun, no fog. Second view: cc_60_commons.jpg (same author, 2018-04-13, from Alcatraz,
telephoto side elevation of the south half, the Fort Point arch and pylons). Third: cc_57_commons.jpg (CaryXz5,
2022-11-25, from the Fort Point sea wall).

## cc_35: the north tower (grid read, about +/- 4 px)
- Tower top (top strut cap) y 85; roadway at the tower y 760. Published: 152 m from roadway to top (75.0 m to 227.4 m),
  so 0.2252 m per px at the tower's distance.
- Strut bands (top and bottom of each fascia) and the openings between them, from the top down:
  top strut y 110 to 163 -> 223.6 to 211.5 m; opening 163 to 247; strut 247 to 296 -> 192.3 to 181.1 m; opening 296 to
  385; strut 385 to 435 -> 160.7 to 149.3 m; opening 435 to 545; strut 545 to 610 -> 124.1 to 109.3 m; opening 610 to
  the deck. OSM strut parts are 215-223, 185-193, 151-161, 111-121: the photo's bands are 1 to 3 m taller because the
  fascia plates (Strauss: "cased in steel plate enclosures") are larger than the members. Model: 213-224.6, 182-193,
  150-161, 110-123 m.
- Opening heights 84, 89, 110 and 150 px: they shrink upward ("The strut spacing, which diminishes progressively from
  floor line to tower top"); the model gives 19, 21, 27 and 35 m.
- The top corners of each opening carry two small steps (brackets): modelled as two stepped blocks under each strut.
- The legs show vertical grooves and set-backs at strut heights; outer faces step in at about 123, 162 and 195 m (OSM
  part breaks). Modelled with the OSM part outlines plus 30 cm pilasters on the faces.
- Under the deck: one horizontal strut, one big X below it, then the pier (the lower X is behind the hill here; cc_67 and
  cc_71 show both). Matches "two panels of diagonals".
- Camera: horizon of the bay shore y 500; the tower's centre column x 850. Terrain at Battery Spencer (map/terrain.json)
  is 130 to 136 m; the photo's rows give a camera about 130 to 140 m up. Bearing from (-342, 1001) to the tower 142 deg,
  plus the tower's 110 px left of centre: 144.8 deg. Lens: the tower's 152 m over the deck spans 675 px at 463 m, so
  f = 2,056 px, 38.5 mm on a 36 mm width. View "hero" in place.json.

## cc_60: the Fort Point arch and the pylons (side elevation)
- Scale: the south tower, water (y 815) to top (y 305), 510 px for 227.4 m: 0.445 m per px.
- Shore pylon S1: top y 656, roadway y 675: about 9 m over the roadway. Anchorage pylon S2: about 7 m. Both are pairs of
  stepped concrete shafts from the ground. Model: S1/N1 9.5 m, S2/N2 7.5 m over the roadway, stepped twice.
- Arch springing about y 793 against ground y 817: about 11 m up. With the published "the roadway is 185 feet above the
  springing line" it would be 10.0 m; the model uses 12.0 m so the ribs clear the mapped fort (15 m) at the fort's corner.
- The arch rib is a trussed band about 3 to 4 m deep (model 3.4 m) with spandrel posts and diagonals up to the deck.
- Deck truss band about 20 px = 9 m deep at the tower's distance (model 8.5 m truss, 9.36 m to low steel).

## Colour
- cc_35, sunlit north face of the north tower legs: median sRGB (227, 103, 76); shaded leg (71, 14, 25).
- Model albedo: linear (0.52, 0.076, 0.044) = sRGB #bf4e3b, the OSM building:colour, close to the District's
  CMYK 0/69/100/6 once printed paint and weathering are allowed for.
- cc_60, pylon concrete: pale grey-beige. Model linear (0.42, 0.39, 0.34).

## Counted
- Suspenders: not countable on any one photo (too many, overlapping). The model uses the published 50 ft spacing and
  250 pairs (RESEARCH.md).
- Lamp posts: cc_35 shows one each side about every second suspender: one every 100 ft in the model.

## Cameras re-solved for the page (2026-12-07, second session)
- cc_35 (hero): the first camera (-342, 1001, 137) stood behind the Battery Spencer ridge in the terrain (ridge 142.8 m
  between it and the tower). The true horizon is not the far shore row: the shore 5 km off lies about 48 px under it,
  so the horizon is near y 452. Rows 85 (top, 227.4 m), 760 (deck, 75.0 m) and 452 give an eye 144.4 m up and 4.44 px
  per metre at the tower. Searching the terrain grid for points 139.5 to 143.5 m high whose bearing puts the north
  tower at x 850 and the south tower at x 1582 gave (-265, 875), 316 m from the tower, f = 1,404 px. The horizon above
  the frame centre means the camera looks 3.6 deg down. On the page the tower came out 15 % too large, so the lens is
  22.9 mm; the eye was raised to 152 m because the page's thinned ground hid the near deck.
- cc_57 (fortpoint): the columns of S2 (265), S1 (700), the south tower (1230) and the north tower (1683), with a phone
  lens of f = 1,300 to 1,480 px, fit best at (385, -1188) on the sea wall (ground 5 m), f = 1,300 px (24.4 mm), yaw
  132.6 deg, rms 6 px. The far water line at y 790 puts the view 3.1 deg up.
- cc_60 (alcatraz): from Alcatraz's west shore the three columns (S2 460, S1 700, south tower 1470) give yaw 198.7 deg
  and f = 11,600 px; the tower's 227.4 m over 510 px checks the distance (2.31 vs 2.25 px per m). The camera is at
  (4700, 760, 10), 209 mm.

## Colour on the page
- With albedo #bf4e3b the page showed the sunlit legs near sRGB (175, 70, 60), duller than cc_35's (227, 103, 76). The
  albedo is now linear (0.66, 0.115, 0.06). The sun is set to the photo's day at 17:30 local (el 25.5, bearing 261.8):
  the deck's shadow falls east on the water in cc_35, and the tower faces seen from Battery Spencer are lit.
