# Machu Picchu: what was read off the licensed photos and the map (tier 1 only)

Pixels are original-file pixels (x right, y down). Published numbers are in RESEARCH.md with their sentences; this file
holds only ratios read off photos, numbers derived from the map and the terrain tiles, and the estimates the model
had to make where neither gave a number. Marks: [P] photo, [D] map + terrain, [E] estimate.

## Target

refs/cc_06_commons.jpg, "Machu Picchu, 2023 (012).jpg", Draceane, CC BY-SA 4.0, taken 2023-05-26, 1920x1280.
The postcard view: from the terraces by the Guardhouse (Casa del Guardian, OSM way 1591393591, x 38, y -239 m
from the pin) looking NNW over the citadel, Huayna Picchu behind, Huchuy Picchu to its left, the Urubamba gorge
on the right. Daylight, level horizon, sharp. No EXIF (focal length unknown).
Runner-ups: cc_01 (Martin St-Amant, CC BY-SA 3.0, 2009, same view, golden light; older), cc_60 (2010), cc_29 (2015).
Plan check: cc_37 "Floorplan" (Bhasker Thodla, CC BY 3.0, 2017-09-04), taken from Huayna Picchu looking SSE.
place.json refs.target = refs/cc_06_commons.jpg, refs.since = 2000 (no large change of the ruins since; the visitor
circuits and the bus road are older than the photos used).

## Where things are (OpenStreetMap points, metres east / north of the pin)

| place | x | y | OSM |
|---|---|---|---|
| Huayna Picchu summit, ele 2693 | -107 | 712 | node 1696000048 |
| Huchuy Picchu, ele 2479 | -185 | 236 | node 3675820727 |
| Sacred Rock (Roca Sagrada) | -87 | 150 | node 9726879350 |
| Intihuatana | -74 | 3 | node 874540036 |
| Principal Temple | -44 | -51 | node 4621573692 |
| Temple of the Three Windows | -28 | -58 | node 4621576989 |
| Sacred Plaza | -35 | -63 | node 5852235125 |
| Temple of the Sun (Torreon) | 27 | -108 | node 874540057 |
| Royal Residence | 15 | -84 | node 4621571190 |
| Quarry (Caos Granitico) | -33 | -119 | node 12940704693 |
| City gate | -5 | -182 | node 874540069 |
| Guardhouse (Casa del Guardian) | 38 | -239 | way 1591393591 |
| Funerary Rock | 31 | -253 | node 13198843223 |
| Group of the Three Doorways | 5 | 47 | way 844988184 |

The pin (-13.1631, -72.5450) lies on the east edge of the Main Plaza lawn (OSM grass way 43, centre -64, 49 m).

## Terrain [D]

- AWS terrain tiles: the pin's ground is 2,439.76 m (Wikipedia: citadel 2,430 m; es.wikipedia 2,438 m).
- The tiles flatten Huayna Picchu to +143 m over the pin (2,583 m) and put the top about 150 m north of the mapped
  summit. map/clean_terrain.py raises it to the mapped and published 2,693 m (+253.2 m) at the OSM peak with a cone
  (slope 1.5 for 90 m, then 0.9; 1.25 times longer north-south), merged with max(). Huchuy Picchu the same, to 2,479 m.
- The river in the tiles under the OSM Urubamba centre line: mean -505 m under the pin (about 1,935 m asl). The
  citadel's "cliffs drop 450 m" (RESEARCH.md, W) is of the same order.
- A whole-grid shift test (the OSM river line against the tile minimum, +/-200 m) found the tiles registered to
  within 20 m, so only the peaks were corrected.

## Terraces [D]

- The map draws the agricultural terraces of the eastern slope as single grass treads (OSM ways listed as grass
  areas 7-14 and 15-29 in map/osm.json). Their centres are 2.9 to 3.4 m apart; the tiles fall 1.0 to 1.5 m from one
  tread to the next. Model riser RISER = 1.5 m. cc_10 (Diego Delso, CC BY-SA 4.0, 2015) shows the plaza terraces of
  the same order (a seated visitor against a riser: about 2 m) [P].

## Houses [P] / [E]

- cc_10 (2015-07-30): a visitor standing by the large wall right of centre is 52 px tall (1.7 m assumed for an
  adult [E]); the wall beside him is about 130 px: wall height about 4.2 m. Model eaves 3.8 m (rooms over 30 m^2),
  3.2 m (smaller), +/-0.3 m varied.
- Gable pitch on cc_10: right-hand gable rise 100 px over half-width 70 px = 55 degrees; another 38/30 = 52 degrees;
  left group 40/30 = 53 degrees. Model 55 degrees. es.wikipedia gives thatch pitches "de hasta 63 grados".
- Wall thickness 0.8 m, doorway 1.0 m at the foot, 0.8 m at the lintel, 1.9 m high, windows 0.55/0.42 m wide from
  1.15 to 1.85 m: [E]. The trapezoid shape (wider at the foot) is published (ES).
- Thatched (reconstructed) huts: hipped / gabled ichu thatch on stone walls, cc_19 and cc_56 (Diego Delso, 2015) on
  the agricultural terraces; the Guardhouse thatch on cc_37 (2017). Modelled as gable thatch, 0.35 m thick, 0.6 m
  eaves [E].

## Named stones [E]

No published sizes were found (RESEARCH.md, Not found). Sizes are estimates, proportions from the photos:
- Intihuatana (cc_53, 2015): base block about 1.4 times as long as wide, the post about 0.17 of the block's length
  wide and a little taller than wide. Model block 2.6 x 1.8 x 1.2 m, post 0.45 x 0.4 x 0.7 m.
- Sacred Rock: a flat-faced stone on a wide pedestal (ES). Model slab 7.0 x 0.9 m, 3.1 m high, pedestal 9 x 4 m.
- Funerary Rock: block 3.6 x 1.8 x 1.0 m with a 0.4 m step.
- Torreon: curved wall radius 5.2 m, 4.6 m high, two trapezoid windows, door in the straight side.
