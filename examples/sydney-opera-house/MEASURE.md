# Sydney Opera House: measurements

Project frame: metres east (x) and north (y) of the pin, z up. z = 0 is 3 m above sea level; the harbour surface is z = -3.
Building frame: hall axis A = 13.5 degrees east of north. u = x sinA + y cosA (along the halls, positive to the north), v = x cosA - y sinA (across, positive to the east).

## Shell geometry (Utzon's spherical solution)

Every half shell is a patch of one sphere of radius 75.2 m (RESEARCH.md), between two great circles through the shell's pedestal and cut at the hall's centre plane (the ridge).
For each half shell the sphere centre C and the half width w were fitted by least squares (`measure/solve_shells.py`) to points read off photo cc_38.

### Scale of cc_38

- Camera: GPS from the file's EXIF, at (-418.8, 200.5), 58 mm lens on full frame, 2.5 m above the podium datum.
- Scale at the hall: k = 0.1367 m per pixel. Water line at row 852.
- Distance along the hall: s = 94.6 - (x - 340) * k. Height: z = (852 - y) * k - 3.
- Top silhouette: `measure/cc_38_silhouette.txt`, every 5 px.

### Points read (cc_38 pixels) and fit (metres, building frame)

| shell | tip T (u, z) | pedestal P (u, z) | keel K (u, z) | sphere centre C | w | max fit error m | ridge points |
|---|---|---|---|---|---|---|---|
| A1 | 89.405, 42.111 | 62.065, 17.095 | 48.0, 30.638 | 86.136, -30.176, -26.721 | 26.0 (fixed, OSM north lobe) | 0.29 | 34 |
| A2 | 65.209, 50.313 | 40.603, 11.627 | 30.0, 35.756 | 69.891, -43.524, -10.822 | 22.0 (fixed) | 0.26 | 15 |
| A3 | 47.575, 63.983 | 22.149, 9.986 | 7.796, 31.448 | 64.182, -40.921, 3.11 | 21.055 | 0.27 | 56 |
| A4 | -24.056, 35.003 | -16.81, 9.986 | 7.796, 31.448 | -13.244, -57.878, -11.77 | 14.017 | 0.6 | 43 |
| R1 | -24.056, 23.793 | -37.315, 9.85 | -39.366, 19.966 | -21.981, -63.168, -16.952 | 5.4 | 0.1 | 21 |
| R2 | -64.655, 23.52 | -50.986, 7.526 | -39.366, 19.966 | -59.42, -51.452, -31.077 | 12.53 | 0.08 | 34 |

A1 and A2 keels are hidden in cc_38; their keel heights came from the neighbouring shell and the w was fixed from the OSM roof outline.
The highest tip (A3, Concert Hall) is 64.0 m in the project frame, 67 m above sea level (stated height 67 m, RESEARCH.md).

### Halls

| hall | v of centre plane | scale f | shift along u |
|---|---|---|---|
| Concert Hall (west) | -27.5 | 1.0 | 0 |
| Joan Sutherland Theatre (east) | 29.5 | 0.9 | -5.0 |
| Bennelong restaurant | -36.0 | 1.0 | 0 |

The Joan Sutherland Theatre is a scaled copy of the Concert Hall set, checked by hand against cc_14 (tips within about 1 to 2 m once the restaurant lines up).

## Photo checks (silhouette overlap, `measure/fitview.py`)

| photo | camera | IoU model vs photo | note |
|---|---|---|---|
| cc_38 | GPS (-418.8, 200.5), 58 mm | 0.753, shift 2 px, scale 1.01 | valid: Concert Hall and camera agree |
| cc_26 | GPS (-254.7, 323.4), 50 mm | 0.275 to 0.344 | not valid: warm-lit cream shells fail the white mask, scale ran to the search bound |
| cc_29 | GPS (118.7, 177.3), 24 mm | 0.241 | not valid: wide, possibly corrected or stitched |
| cc_14 | GPS (530, -458), 53 mm equivalent | 0.37 | not valid: dusk sky breaks the mask |

## Harbour Bridge (from cc_14)

Scale 0.4635 m per pixel at the bridge, from the 89 m pylon (RESEARCH.md). Read: top of arch 134 m above sea, deck about 55.6 m above sea (published 49 m clearance to the water at mid span is quoted in RESEARCH.md as unconfirmed).
Ends of the span from OSM: south (-543, 294), north (-280, 793). Half span 252 m.

## Side shells, glass and canopies (loop 2, 2026-12-07)

- Side shells. Between two neighbouring main shells of a hall the photos show tiled surfaces down to the hall plinth
  (cc_38, crop x 300 to 400 and under the A3/A4 junction). Lewis: "Side shells (D) are spherical triangles which link
  main and louvre shells ... each shell forms part of the surface of the same sphere." Each is built as the spherical
  triangle of radius 75.2 m through the two pedestals (0.6 m up) and a third corner: where the front shell's back edge
  goes under the next shell (A1 under A2, A2 under A3), or the shared back corner K (A3 and A4, R1 and R2). Of the two
  spheres through those three points the one whose patch bulges out and up is used.
- Glass walls. The area the shells cover is sampled on a 0.5 m grid in hall coordinates, kept 3.0 m inside the main
  shells' leading and back edges (0.8 m inside the side shells), closed over gaps of up to 1 m, and its outline traced
  and smoothed. A wall stands on that outline: granite from the podium to the hall plinth line, then bronze glass up to
  0.25 m under the lowest shell above. The 3 m set-back is read off cc_17 (north mouths): the glass sits well behind
  the edge beams and the ribbed underside shows between them.
- Bronze canopies: 3.5 m out and 1.4 m down from the foot of the glass, on the harbour (north) mouths only (within
  38 degrees of the hall axis), as on cc_17 and cc_38 (the brown sloped roofs under A1 and the restaurant's R1).

## Photo checks after loop 2 (web page shots, panel hidden)

| photo | view | what agrees | what does not |
|---|---|---|---|
| cc_38 (2019) | west | every tip, pedestal and ridge of the Concert Hall and the restaurant within a few pixels (the overlay `measure/overlay.py`); the side shells fill the A1/A2 and A3/A4 gaps | the podium is one flat block at 10 m; the photo shows stepped terraces at the north end and window bands |
| cc_26 (2019) | northwest | shell order and heights of both halls, restaurant, podium length | the north end podium of the photo is a multi-storey curved front with deep horizontal bands |
| cc_14 (2019) | chair | the Opera House in front of the left half of the bridge arch, the south pylons left of it, the restaurant at the left end; widths within about 10 % | dusk light; pylons are flat grey, not granite |

## Podium north blocks, forecourt and bridge deck (loops 4 and 5)

- North blocks. cc_38 and cc_26 show the podium rising in two set-back tiers under the north mouths of both halls
  (the foyer levels behind the bronze canopies). Each hall gets a block clipped to the OSM outline from u = 74 m
  (Concert Hall; the Joan Sutherland Theatre scaled by its hall length) to the north end, in two tiers: inset 1.5 m
  up to half height, inset 4.0 m up to the top at 17.1 m (Concert Hall), each inset taken from the convex hull of the clipped outline lobe. The glass walls stand on these blocks where
  they overlap (wall foot = top of the block under it).
- Forecourt. South of the Monumental Steps the photos (cc_20) show a large paved square. It is laid as 3 m paver cells
  from u = -91.4 to -146.4 m and v = -52 to 42 m, 5 cm above the ground, skipping water and the building outline.
- Harbour Bridge deck. The arch's lower chord passes through the deck level near the pylons. The deck is cut into
  three spans with 3.2 m slots where the chord crosses, and hangers are only built where the chord is more than 6 m
  above the deck, as on cc_14.

## Podium, glass and site (redo, 1 January 2027)
- West wall (cc_38, 0.1367 m per pixel): slits at 6.2 to 7.0 m, a glazed ground floor 3 m high with columns every 3 m
  and a canopy from u = -30 to 16 m, doors under small canopies, an outside stair from u = 54 (foot) to 79 (top). The
  east side repeats the west side, which is an assumption.
- North ends (cc_17): glazed ground floor, sloped canopy at 3.6 m, a second window band at 7 to 8.3 m.
- Glass: each wall starts on a curve 0.15 m under the shell and 1.5 m inside its leading edge. The end mouths fold out
  to a foot about 4.5 m beyond the pedestals; the side walls stop on the shell in front. Bars about every 1.4 m.
- Tile joints: one chevron per 2.6 m lid on every 3.65 degree rib.
- Broadwalk: the edge is the mapped harbour shore. Its wall drops vertically to below the water. Paving 3 m above sea.
- Forecourt: flat to u = -172 m, closed by a 9.5 m sandstone wall (height estimated). `clean_terrain.py` holds the
  ground flat that far.
- Steps rails, lamp spacing (11 m), bollards, umbrellas, crowd: estimates from cc_20, cc_41 and cc_17.
