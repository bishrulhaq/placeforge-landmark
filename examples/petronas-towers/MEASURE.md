# Petronas Twin Towers: measurements from licensed photos (tier 1 only)

Photos: refs/cc_NN, licences and authors in refs/CREDITS.md. Pixels are original-file pixels (x right, y down).
Real sizes are quoted only from the sources in RESEARCH.md. Everything here is photo-measured and labelled so.

## Photos used
- cc_52: "2016 Kuala Lumpur, Petronas Towers (10).jpg", Marcin Konsek, 2016-02-14, 1920x4061. From Jalan Ampang (north-west), both towers whole, both bustles in front, the bridge and its legs, the Suria KLCC entrance rotunda. Target photo. It has been corrected for converging verticals (see below), so its vertical scale is not linear.
- cc_20: "The Petronas Twin Towers At Sunrise (2025).jpg", WikiSantaClaus, 2025-05-05, 1920x2560. Distant, from an upper floor, both towers from the tips down to the bridge. The best photo for heights: far away, so the perspective is small.
- cc_36: "Petronas Towers (18354584094).jpg", Jorge Láscar, 2014-04-22. One tower's pinnacle from the other tower's upper floors: the pinnacle stages.
- cc_51, cc_57 (Shesmax, 2019-12-14): the crown and setbacks close up. cc_29 (Slyronit, 2022-11-27): the entrance rotunda and the tower bases at the plaza. cc_33 (Bruce Poon, 2022-07-30), cc_43 (Marcin Konsek, 2016-02-14), cc_47 (Vyacheslav Argenberg, 2008-03-24): night.

## Scale checks
- cc_52: the floor bands repeat every 36.1, 35.9, 35.2 and 36.1 px (FFT of the column-mean brightness, rows 1300 to 3300, both towers). At the published 4.0 m floor height that is about 9.0 px/m. The tower centres are 967 px apart (x 368 and 1335): 107.4 m on that scale; OpenStreetMap puts them 106.9 m apart. The shaft is 520 px wide (x 108 to 628 at row 2300): 57.8 m, against 58.3 m for the OSM outline's star points. So the OSM plan size is right. (Scaling from the tip down to the bridge instead gives 8.4 px/m and a ground row below the street in the photo: the photo's vertical scale is stretched by the perspective correction, so cc_52 is used for widths only.)
- cc_20, left tower: tip at row 618; the bridge's lower edge at row 2005 and its top at 1955 (50 px for the published 9.45 m). With the tip at 451.9 m and the bridge's underside at 170 m: 4.92 px/m. The floor bands repeat every 19.7 to 21.2 px there (4.9 to 5.3 px/m at 4.0 m a floor): agrees within 4 %. Ground row by this scale: 2841.

## Tiers (cc_20, left tower; height = (2841 - row) / 4.92; width = silhouette in m at 4.92 px/m; read every 10 rows)
| height (m) | width (m) | part |
|---|---|---|
| 195 to 255 | 61.0 (left edge x 622 to 627, steady) | shaft |
| 256 to 305 | 53.3 to 55.7 | tier 2 |
| 307 to 347 | 45.5 to 47.8 | tier 3 |
| 350 to 357 | (clouds behind; not readable) | tier 4 |
| 360 to 364 | 36.4 to 37.8 | tier 4 |
| 366 to 370 | 28.9 to 31.7 | tier 5 |
| 370 to 380 | 27.0 to 28.3 | tier 6, top floors; roof at 378.6 m [published] |
| 382 to 392 | 20.9 to 23.6 | pinnacle stage 1 |
| 394 to 403 | 14.8 to 16.7 | pinnacle stage 2 |
| 404 to 409 | 5.1 to 8.5 | pinnacle stages 3 and 4 |
| 413 to 419 | 5.5 | the ringed ball (rows 781 to 808 in the 1.6x zoom) |
| 419 to 451.9 | 2.6 falling to 1.0 | mast |

The silhouette includes the sunshade ledges, about 1 m each side. Star point radius of each tier = (width - 2) / 2, scaled by 29.15 / 29.5 so the shaft matches the OSM outline: tier 2 26.0, tier 3 22.0, tier 4 17.6, tier 5 about 15, tier 6 13.0 m. The OSM parts give 27.1, 24.25, 19.3 and 12.95 m (their heights are rounder and lower: 295, 325, 355, 370 m). The model takes the photo's heights and the mean of the two radii: 26.4, 22.8, 18.2, 15.5, 13.0 m.

Setbacks in floors: 255 m is about level 60, 306 m about level 73, 347.5 m about level 82; 4.0 m floors from level 41 at 170 m (published) would put level 82 at 334 m, so the upper floors are taller than 4.0 m on average (the published top floor, level 88, is at 375 m).

## Plan (OpenStreetMap outline, checked on cc_52)
- Tower 1 base outline: star points at 29.0 to 29.2 m, at 34, 79, 124, ... degrees from east. Tower 2: 3, 48, 93, ... degrees. Mirror images about the line through the entrance (bearing 319.5 degrees), the line the complex is built on.
- Between two points: an arc from 24.4 m (where it leaves the star edge, 11.5 degrees either side of the arc's middle) out to 27.5 m. A circle through those points is centred 22.37 m out with radius 5.13 m: the centre is the star's inner corner (0.7654 x 29.15 = 22.31 m). So each arc is a circle round the inner corner, radius 0.176 of the point radius.
- Bustles: circles of 11.3 m radius, 43 m from their tower's centre, toward the north-west; both on the Jalan Ampang side (cc_52 shows them in front of both towers).

## Pinnacle (cc_36 for the stages, scaled to cc_20's heights)
cc_36 is shot from about the same height, so ratios to the top tier's width (355 px in a 600 px wide crop) are used:
- stage 1: drum of fluted columns, 0.79 of the top tier (about 21.7 m across), rings top and bottom, a shoulder of rounded lobes: 378.6 to 392 m.
- stage 2: 0.58 (16 m), 392 to 398.4 m. Stage 3: 0.37 (10.5 m), 398.4 to 404 m. Stage 4: 0.23 (7 m), 404 to 409.4 m.
- neck 3.2 m across up to the ball; the ball is ringed with horizontal fins (cc_36, cc_51), 0.25 of the top tier in cc_36 (6.8 m) and 5.5 m in cc_20: 6.3 m used, centre 415.75 m.
- mast from 418.7 m to the tip, 2.0 m at its foot and a small collar and knob at the top (cc_20 zoom, cc_57).

## Skybridge and legs (cc_52, cc_29)
- Bridge: a two-storey glass box between steel chords, posts about every 3 m, a band between the decks; a steel pylon at mid-span that stands proud of the bridge above and below (cc_52, rows 2400 to 2530 at x 870 to 890).
- Legs: one pair of tubes each side (cc_52 shows each leg as two lines), from the pylon's foot down to a bearing block on each tower's face; they meet the facade about 44 to 48 m under the bridge (published: 51 m long, bolted at level 29). In cc_52 the foot is 397 px under the bridge's underside and the half span 204 px, a ratio of 1.95; the model, with 51 m legs over the measured half gap, gives 1.9.

## Entrance rotunda (cc_29, cc_52)
A glazed half drum between the towers on the plaza, under a steel canopy ring on tall columns, about 20 to 25 m high and a little over half as wide as the gap between the towers (cc_29). Modelled as a 15 m radius half drum to 19 m, a 17 m canopy ring to 23.5 m, 11 columns.

## Night (cc_33, cc_43, cc_47, cc_05)
Both towers glow silver-white over their whole height (the steel lit, the glass dark between), the pinnacles and the crown the brightest; the bridge glazing warm; offices lit unevenly. No coloured light show on the towers in these photos.

## Camera solves for the side-by-sides (2026-12-07, second session)
The three target photos are upright-corrected: a level camera with the lens shifted, which the page imitates with
`camera.setViewOffset` (renders/compare/levelshot.py). Each camera was solved by least squares from points with known
3D positions: both tips (451.9 m), both ball centres (415.75 m), the bridge's top at mid-span and at both ends (179.45 m).
- cc_61 (Konsek, 2016-03-06): pixels T1 tip 519,449; T2 tip 1383,238; balls 517,751 and 1383,570; bridge top mid 930,2648, ends 700,2665 and 1145,2625. Camera on the line through (300,-200) to (340,-230) m from the pin (bearing about 124 degrees, over Tasik Simfoni); placed at (330,-235), 20 m up: bearing 307.1, f 3410 px, cx 1031, cy 3989; rms 9 px.
- cc_43 (Konsek, 2016-02-14, blue hour): T1 tip 620,379; T2 tip 1409,167; balls 619,672 and 1409,470; bridge top mid 985,2357, ends 800,2380 and 1155,2342. Placed at (310,-215), 15 m up: bearing 306.2, f 2870 px, cx 1064, cy 3612; rms 11 px.
- cc_52 (target): tips 422,170 and 1320,192; balls 424,470 and 1323,495; bridge top 2410 to 2412, pylon x 875, ends 650 and 1100; leg feet 680,2880 and 1075,2880; bustle crown centres about 277,2000 and 1247,2020. The point set is not self-consistent for one pinhole (the bustles say the camera is 290 m out and 75 m to the side, the vertical spacing says about 231 m): the upright correction also changed the aspect. The page view uses the entrance axis at Jalan Ampang, (-146,171), 1.7 m up, bearing 139.5, f 1890 px, cx 871, cy 3950.
- Ball size: cc_61 shows the ball about 7 m across at 8.4 px/m (tip to ball centre 302 px for 36.15 m); with cc_36 (0.25 of the top tier, 6.8 m) the model now uses 6.8 m (was 6.3 m).
- Facade: on the cc_61 close-up (rows 1800 to 2300) the steel spandrel and sunshade take about 45 % of each floor; the glass is green-teal, not blue.
- Night (cc_43, cc_33): warm gold floors at the bridge (163 to 188 m) and on tier 2 just above the first setback (about 266 to 283 m, from rows 440 to 470 of the 900 px view scaled between tip and bridge); the crown tiers brighter than the shaft; the shafts grey-silver, not white.
