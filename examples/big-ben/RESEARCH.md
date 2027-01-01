# Big Ben (Elizabeth Tower), Palace of Westminster, London: research

Pin: 51.5006944, -0.1245749 (the OSM Elizabeth Tower node, `pf locate`; the mapped tower parts centre within 1 m of it).
Radius 1000 m. The Thames runs north-south here; the tower stands on the Palace's north-west corner beside Westminster Bridge.
The mapped tower and Palace are turned about 6 degrees clockwise of the grid (minimum-rectangle fit of the OSM parts), `ROT = -6 deg`.

## Published figures (all written to `place.json` `facts`)

| What | Figure | Source |
|---|---|---|
| Tower height | 96 m (316 ft) | https://en.wikipedia.org/wiki/Elizabeth_Tower |
| Base | square, 12 m (40 ft) a side; 3.7 m thick concrete foundation | https://en.wikipedia.org/wiki/Elizabeth_Tower |
| Dial diameter | 6.9 m (22.5 ft); Parliament lists 7 m | https://en.wikipedia.org/wiki/Elizabeth_Tower |
| Dial centre above ground | 54.9 m (180 ft) | https://en.wikipedia.org/wiki/Elizabeth_Tower |
| Hands | hour 2.7 m (8.75 ft), minute 4.3 m (14 ft) | https://en.wikipedia.org/wiki/Big_Ben |
| Dial glass | 324 pieces of opal glass per dial, 1,296 in all | https://en.wikipedia.org/wiki/Elizabeth_Tower |
| Numerals | Roman, 60 cm high (Parliament's clock facts) | https://www.parliament.uk (via search, page blocks automated fetch) |
| Stone / roof | Anston limestone over brick; 2,567 cast-iron roof tiles, refurbished 2017-2021 | https://en.wikipedia.org/wiki/Big_Ben |
| Lean | 230 mm over 55 m (about 1/240), 500 mm at the finial | https://en.wikipedia.org/wiki/Elizabeth_Tower |
| Steps | 290 to the clock room, 44 to the belfry, 59 to the top of the spire | https://en.wikipedia.org/wiki/Elizabeth_Tower |
| Great Bell | 13.7 tonnes (13.5 long tons), recast bell 2.29 m tall, 2.74 m wide | https://en.wikipedia.org/wiki/Big_Ben |
| Ayrton Light | lantern above the belfry, lit whenever the House of Commons sits after dark; added 1873 | https://en.wikipedia.org/wiki/Ayrton_Light |
| Restoration colours | dial frames and hands back to Prussian blue (painted black in the 1930s), faces regilded, St George shields repainted; works 2017-2021, scaffold off April 2022 | https://en.wikipedia.org/wiki/Elizabeth_Tower |
| Renamed | Clock Tower to Elizabeth Tower in 2012 | https://en.wikipedia.org/wiki/Palace_of_Westminster |
| Victoria Tower | 98.5 m (323 ft); tallest secular building in the world on completion in 1858 | https://en.wikipedia.org/wiki/Palace_of_Westminster |
| Central Tower | 91 m (299 ft) | https://en.wikipedia.org/wiki/Palace_of_Westminster |
| Palace | 112,476 m2 floor area, over 1,100 rooms, 100 staircases, 4.8 km of passages | https://en.wikipedia.org/wiki/Palace_of_Westminster |
| River front | about 265 m, the longest facade of any London building (Parliament); Structurae says nearly 300 m end to end | https://www.parliament.uk ; https://structurae.net/en/structures/palace-of-westminster |
| Westminster Hall | roof by Hugh Herland for Richard II, 1393; floor area about 1,547 m2 | https://en.wikipedia.org/wiki/Westminster_Hall |
| Westminster Bridge | 7 cast-iron arches, 250 m (820 ft) long, 26 m (85 ft) wide, opened 24 May 1862, green, Thomas Page with Gothic detail by Barry | https://en.wikipedia.org/wiki/Westminster_Bridge |
| Portcullis House | Michael Hopkins and Partners, opened 2001, bronze and oak, tall chimneys that work as natural ventilation | https://en.wikipedia.org/wiki/Portcullis_House |
| London Eye | 135 m (not fetched; common figure) | https://en.wikipedia.org/wiki/London_Eye |

Not found in a fetchable source: numeral height from a primary page, spire/finial stage heights, belfry plan size, Ayrton lantern size.
Stage heights in the model are measured off a 2022 photo (see below) and are approximate.

## What the model stands on (photos)

- `refs/cc_19_commons.jpg` (2022-12-26): the post-restoration dial: Prussian blue ring, numerals and hands, gilded square surround
  with corner roundels, gilded flanking colonnettes, six St George shields above the dial, six pointed belfry arches per face,
  gold cresting with green and red shields, a lower hipped iron roof with two rows of small dormers (lucarnes), the glazed gilt lantern,
  the upper spire with three rows of tiny dormers, a gilded finial. Stage z-heights were read off it using the published
  dial centre (54.9 m) and tip (96 m) as scale (about 37 px per metre on the 1243 px wide copy).
- `refs/cc_22_commons.jpg` (2022-12-26), `cc_25` (2024-09), `cc_27` (2024-10), `cc_10`/`cc_13`/`cc_18` (2025-01): proportions of tower against the Palace.
- `cc_12`, `cc_23` (2024-11, 2025-12): night look: dials and belfry lit, the lantern lit, Palace floodlit warm.
- OLD photos (before 2022) used for nothing.

## Not modelled / approximate (also in the final report)
- Palace body: the OSM building parts (about 450) are extruded at their mapped heights with stone walls and dark roofs; the river front
  (54 Gothic bays, pinnacles, parapet) is hand-built along the mapped front line, so it reads as the Palace but is not window-for-window.
- Victoria Tower, Central Tower, Westminster Hall are simplified (panels, pinnacles, crown) from published heights and mapped outlines.
- London Eye: static wheel, 32 capsules.

## Why the Palace and the streets read as office blocks, and the fix (second pass)

The engine draws every mapped footprint as a flat-roofed slab with a shader window grid (a repeating blue-glazed bay), so the mapped Palace parts, Portcullis House, the Abbey and all of Whitehall came out as blue-windowed office slabs. Three project-local files replace that, with the skill untouched:

- `town.py` replaces the engine's building and far-ring generators (installed from the top of `landmark.py`, the way the Pisa project does it). Walls are London stock brick, red brick, Portland stone or stucco, chosen from the mapped `building:material` where the map has one, 3 to 9 storeys, slate or lead roofs, chimney stacks, sash windows and doors as real geometry within 330 m of the tower and dark window bands further out. No blue glazing: glass is drawn only for buildings the map tags as glass. It also lifts the Westminster Bridge corridor in the terrain's dry field so the deck sits 2.4 to 2.9 m above the pin's ground (the 5 m terrain tiles had smoothed the quays to about -3 m, a deck nearly in the river), and removes the one footpath walker the engine let stand in water (a park lake).
- `make_palace_plan.py` turns the mapped Palace building:parts into `palace_plan.json`: 214 non-overlapping rectangles (the highest part wins where parts overlap, 10 cm joints) with, for every wall, the stretches that are exposed to the air. `palace.py` builds each as one closed solid with a pitched slate roof, then gives exposed wall shallow raised piers, recessed pointed windows (dark grey-brown, warm at night), a string course under the eaves and a pinnacle on each pier head. The river front, Victoria Tower, Central Tower and Westminster Hall stay hand-built in `neighbours.py`.
- `palace.py` also builds Portcullis House from its mapped ring footprints (stone piers, bronze-framed dark glass, grey zinc lids, the 14 black chimneys with flared hats) and Westminster Abbey (nave and aisles with the pitched roof, two west towers with corner pinnacles, transept, choir, the Henry VII chapel with eight turrets, the chapter house).

## Added after the review (estimates)

- Terrace width, parapet, marquee number, size and stripe colours: estimated from the mapped outline and photos.
- Positions of the statues, flag poles and plane trees on Parliament Square: estimated.
- Red bus: size of the New Routemaster, 11.23 x 2.52 x 4.39 m (https://en.wikipedia.org/wiki/New_Routemaster); shape simplified.
- Dial tracery: simplified from refs/cc_05 and cc_22; the real inscription is in blackletter.
- Floodlight band heights and strengths: estimated.
- Share of buses on main roads (life.bus_share 0.12): Department for Transport annual average daily flows, 2025 (marked "Estimated" at these points): Westminster Bridge 2,240 buses and coaches of 14,143 motor vehicles (count point 48578, https://roadtraffic.dft.gov.uk/count-points/48578), Bridge Street 2,206 of 21,188 (48553), west of Parliament Square 1,069 of 12,542 (56890, counted). Together 11.5 percent. The bridge alone is about 16 percent.
