# Sydney Opera House: research (dimensions for the 3D model)

Quotes are copied from the page text. Fetched 2026-12-07.

Sources:
- W = https://en.wikipedia.org/wiki/Sydney_Opera_House (plain-text extract, MediaWiki API)
- L = Michael Lewis (Ove Arup & Partners), "Roof Cladding of the Sydney Opera House", Journal and Proceedings of the
  Royal Society of New South Wales, vol. 106, 1973, pp. 18-32: https://royalsoc.org.au/wp-content/uploads/2024/09/106_12_lewis.pdf
- B = https://en.wikipedia.org/wiki/Sydney_Harbour_Bridge (plain-text extract, MediaWiki API)
- D = Wikidata Q45178 through `pf photos` (refs/_facts.json)
- RB = Utzon's Red Book drawings on Wikimedia Commons, "Site Plan (Sydney Opera House) (5373322823).jpg" and
  "First Floor Plan (Sydney Opera House) (5373921522).jpg" (State Records NSW, CC BY 2.0), refs/extra/. These are the
  1958 scheme, so they were used only for the arrangement (two halls side by side, the restaurant by the steps), never
  for a dimension.
- OSM = OpenStreetMap, the building outline "Sydney Opera House" and its two roof parts (map/osm.json)

## The Opera House

| key | value | source | exact quote |
|---|---|---|---|
| shells_sphere | every shell a section of one sphere, radius 75.2 m | W | "The facility features a modern expressionist design, with a series of large precast concrete "shells", each composed of sections of a sphere of 75.2 metres (246 ft 8.6 in) radius, forming the roofs of the structure, set on a monumental podium." |
| sphere_radius_L | 246 ft (75 m) | L | "Each triangle which forms the outer surface of the shell is a portion of a sphere whose radius is 246 ft (75 m)." |
| footprint | 1.8 ha, 183 m long, 120 m wide | W | "The building covers 1.8 hectares (4.4 acres) of land and is 183 m (600 ft) long and 120 m (394 ft) wide at its widest point." |
| highest_point | 67 m above sea level | W | "The highest roof point is 67 metres above sea-level which is the same height as that of a 22-storey building." |
| height_D | 67 m | D | Wikidata height 67.0 (refs/_facts.json) |
| largest_shell | 54.6 m from its springing point | L | "The height to the top of the largest shell from its springing point is 179 feet (54.6 m)." |
| longest_rib | 64 m along its centre line, 13 segments, 26 lids | L | "The longest rib is made from 13 segments covered with 26 tile lids; the arc length measured along its centre line is 210 ft (64 m)." |
| shell_names | main A1-A4, side D5-D8, louvre C9-C10 per hall; restaurant roofed the same way | L | "The roof structure covers the two main halls and the restaurant. There are three main elements forming each roof structure (Figure 1) - main shells (A1, A2, A3, A4), side shells (D5, D6, D7, D8) and louvre shells (C9, C10)." |
| two_halves | each shell two mirrored halves | L | "Each shell is made up of two half-shells symmetrical about the central axis of the hall." |
| half_shell_shape | a curvilinear triangle standing on a vertex | L | "Each half main shell (A1, A2, A3, A4) appears in elevation as a curvilinear triangle standing on a vertex." |
| ribs | great circles through the pole, 3.65 deg apart, radiating from the podium | L | "The centre line of each rib is a great circle of the sphere. Centre lines are spaced 3.65° apart throughout each main shell. Each centre line passes through the pole of the sphere. In this way ribs and tile lids radiate from the podium and become wider up the shell" |
| pedestal | ribs meet in one concrete pedestal | L | "The ribs coalesce into a reinforced concrete pedestal (J) which provides a common spring point for all the main shell precast concrete segments." |
| ridge_cut | top of each shell cut by a vertical plane parallel to the centre plane | L | "At the top of each shell the pattern of standard tile lids is terminated when the curved surface of the shell intersects a vertical plane parallel to the centre plane of each building." |
| side_shells | spherical triangles on the same sphere linking main and louvre shells | L | "Side shells (D) are spherical triangles which link main and louvre shells - geometric derivation is shown in Figure 4. Here again each shell forms part of the surface of the same sphere." |
| tiles_count_colours | 1,056,006 tiles, glossy white and matte cream, chevron pattern | W | "Though the shells appear uniformly white from a distance, they actually feature a subtle chevron pattern composed of 1,056,006 tiles in two colours: glossy white and matte cream." |
| tile_size | 120 mm square | W | "It took three years of development to produce the effect Utzon wanted in what became known as the Sydney Tile, 120mm square." |
| tile_size_L | 4 3/4 in (120 mm), 10 mm thick, about 1,000,000 tiles on 4,253 lids | L | "Standard tiles are 4¾ x 4¾ in (120x120mm) and 5/8 in (10mm) thick - there are approximately 1,000,000 tiles cast on to 4,253 tile lids and eight different tile types." |
| tile_finish | matt and glazed, pattern marks the lid edges | L | "There are two types of finish, "matt" and "glazed" which have been arranged in a specific pattern on the lids - although a close scrutiny of the tiles shows a marked difference between the two materials, the difference in reflectiveness creates a subtle pattern on the surface which defines the edges of the tile lids" |
| podium_cladding | pink Tarana granite aggregate panels; glass curtain walls in the foyers | W | "Apart from the tile of the shells and the glass curtain walls of the foyer spaces, the building's exterior is largely clad with aggregate panels composed of pink granite quarried at Tarana." |
| roof_sections | 2,194 precast sections up to 15 t | W | "The roof is made of 2,194 pre-cast concrete sections, which weigh up to 15 tonnes each." |
| piers | 588 piers to 25 m under sea level | W | "It is supported on 588 concrete piers sunk as much as 25 m (82 ft) below sea level." |
| site | all of Bennelong Point, between Sydney Cove and Farm Cove | W | "The building and its surrounds occupy the whole of Bennelong Point on Sydney Harbour, between Sydney Cove and Farm Cove, adjacent to the Sydney central business district, Royal Botanic Garden, and near to the Sydney Harbour Bridge." |
| steps | the Monumental Steps used as seating | W | "Outdoor Forecourt: A flexible open-air venue with a wide range of configuration options, including the possibility of utilising the Monumental Steps as audience seating" |
| completed | 1973 (no change to the outer form since; the shells and podium photos from 2006 to 2024 agree) | D / W | Wikidata inception 1973 (refs/_facts.json) |
| night | the sails are lit at night; special lightings are a separate cost | W | "In 2023, the New South Wales Government scrapped plans to light the sails of the Sydney Opera House in honour of the coronation of King Charles." (only says special lightings exist; the ordinary night look is taken from the night photo cc_06) |

Not found with a source sentence (measured from photos instead, see MEASURE.md): the podium height, the step count, the
height of each shell, the Joan Sutherland Theatre's shell heights, the restaurant's shell heights, the hall widths.

## The Sydney Harbour Bridge (neighbours.py)

| key | value | source | exact quote |
|---|---|---|---|
| type | steel through arch | B | "The Sydney Harbour Bridge is a steel through arch bridge in Sydney, New South Wales, Australia, spanning Sydney Harbour from the central business district (CBD) to the North Shore." |
| height_width | 134 m top to water, 48.8 m wide | B | "It is the eleventh-longest spanning-arch bridge in the world and the tallest steel arch bridge, measuring 134 m (440 ft) from top to water level. It was also the world's widest long-span bridge, at 48.8 m (160 ft) wide" |
| arch_trusses | two 28-panel trusses, 18 m deep at the crown, 57 m at the ends | B | "The arch is composed of two 28-panel arch trusses; their heights vary from 18 m (59 ft) at the centre of the arch, to 57 m (187 ft) at the ends next to the pylons." |
| span_summit | 504 m span, summit 134 m above mean sea level | B | "The arch has a span of 504 m (1,654 ft), and its summit is 134 m (440 ft) above mean sea level" |
| pylons | four, 89 m, concrete faced with granite | B | "At each end of the arch stands a pair of 89-metre-high (292 ft) concrete pylons, faced with granite." |
| pylons_purpose | no structural purpose | B | "Abutments at the base of the pylons are essential to support the loads from the arch and hold its span firmly in place, but the pylons themselves have no structural purpose." |
| deck | six lanes + two, rail on the west, footway east, cycleway west | B | "There are six original lanes of road traffic through the main roadway, plus an additional two lanes of road traffic on its eastern side, using lanes that were formerly tram tracks. Adjacent to the road traffic, a path for pedestrian use runs along the eastern side of the bridge, whilst a dedicated path for bicycle use runs along the western side. Between the main roadway and the western bicycle path lies the North Shore railway line." |
| hangers | vertical hangers carry crossbeams and the deck | B | "The vertical hangers were attached to the arch, and these were then joined with horizontal crossbeams." |
| pylon_heights_OSM | pylon parts mapped at 89 m (height) and 59 m (min_height) | OSM | "Sydney Harbour Bridge - South East Pylon" height 89, min_height 59 |
| deck_height | about 49 m clearance (BridgeClimb) / 170 ft (52 m) deck (Engineers Australia) | web search summary only, pages not readable (403 / challenge) | not quoted: the model takes the deck from the photos (MEASURE.md) and states 49 to 52 m as unconfirmed |

## Conflicts and choices
- Sphere radius: 75.2 m (W) and 75 m (L, from 246 ft). 246 ft 8.6 in = 75.2 m, so they agree; the model uses 75.2.
- Height: 67 m above sea (W, D). The model's ground (z = 0) is 3 m above sea, so the highest tip stands at z = 64.0.
- Largest shell 54.6 m above its springing point (L). With the top at 67 m above sea, the springing point is at 12.4 m
  above sea. The west photo puts the pedestal of that shell at row 757 = 10.0 m above the model ground = 13.0 m above
  sea; 0.6 m apart, inside the reading error.
- 183 x 120 m (W) against the mapped outline 169 x 114 m on the building's own axis: W's numbers include more than
  the mapped building (the broadwalk and the steps). The model uses the mapped outline for the podium.

## Estimates added 24 December 2026 (from the reference photos; no published figure used)
- Monumental Steps: 24 steps of 0.417 x 0.70 m over the 10 m rise. The real stair has more, smaller steps; drawn that fine
  they shimmered on the page (a tread was under a pixel).
- Glazing bars: an upright every 1.5 m, a level bar every 4.5 m (cc_20, cc_17).
- Under the side shells: a granite sill (60 %) and bronze glass up to the shell (cc_38).
- Paving: granite bands every 7.5 m (cc_20). Bollard rows, quay rail, globe lamp posts, umbrellas: places and spacings
  estimated (cc_09, cc_17, cc_20, cc_21). The apron's extent is the mapped water and the podium outline.
- Covered way: the mouths of the vehicle concourse at both ends of the steps (mapped as a tunnel at u = -67); opening
  5.3 x 4.2 m and its canopy read off cc_20.
- Walkers: numbers and routes estimated.
- Fort Denison: wall outline and tower plan from OSM; wall 5.5 m, tower 12.5 m and the gun ports are estimated.
- Night light on the podium top: five soft lamps, a look judgement after night photos.

## Redo of 1 January 2027: what the newer photos settle
- Night: two photos of February 2026 (Gage Skidmore, cc_42 and cc_43 in CREDITS.md) show the ordinary night look: white
  sails, gold glass in the foyers, small globe lamps along the water and a dim stone podium.
- Glass: photos of 2019 and 2023 show bronze glass in the end mouths and green-tinted side walls on thin bars.
- Podium, terraces, sea wall and canopies: read off the photos listed in MEASURE.md. No published figures were used
  for them; all their sizes are estimates.
