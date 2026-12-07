# Colosseum: measurements from licensed photos (tier 1 only)

The photos (cc_NN) are not shipped; their licences and authors are in CREDITS.md. Pixels are original-file
pixels (x right, y down). Published sizes are in RESEARCH.md; this file only says what was read off which photo.

## Plan and placement (OpenStreetMap)
- The OSM outline of relation 1834818 "Colosseo" (135 points) was fitted with a general conic: centre (-3.06, 1.05) m
  from the pin, major axis bearing 108.58 degrees (WNW to ESE), half axes 88.8 x 69.9 m.
- Against the published 94 x 78 m half axes the outline sits at 0.89 to 0.95 of the ellipse all round (0.91 on the
  south side). The south side of today's building is the second ring, 8.5 m inside the outer face: so the outline
  was traced along the second ring and its centre and bearing are used, its size is not.
- The Arch of Constantine outline (4 points) gives its centre (-142.3, -54.7) and the bearing of its long side
  (103 degrees); it is 25.4 x 6.9 m on the map against 25.9 x 7.4 m published.

## Storey heights: cc_12 (Colosseo 2020, FeaturedPics, Wikimedia Commons, 2020-10-28, 1920 x 1345)
A stitched, level view from the west-north-west (the Via Sacra by the Temple of Venus and Roma; matched on the page at about (-145, 40) m, looking at (-20, 5), the `photo` view in place.json). The strip x 520 to 760 (the outer wall near the Valadier spur,
almost face-on) was enlarged 2x and read against a 10 px scale. At column x = 605:

| feature | y (px) | height over ground (px) |
|---|---|---|
| ground (pavement) | 1100 | 0 |
| arch I crown | 940 | 160 |
| storey II column base (top of attic I) | 843 | 257 |
| arch II crown | 700 | 400 |
| storey III column base (top of attic II) | 585 | 515 |
| arch III crown | 450 | 650 |
| top of attic III, foot of the solid storey | 310 | 790 |
| console row | 205 | 895 |
| pilaster capitals | 140 | 960 |
| top of cornice | 65 | 1035 |

- Shares of the 48.5 m: storey I 0.248, II 0.249, III 0.266, top 0.237.
- Scale check against PA: arch I crown 160 px; arch II from its sill (y 825) to crown (y 690) 135 px = 6.35 m at
  0.047 m/px (PA: 6.45 m). Arch III from y 560 to 430, 130 px = 6.1 m (PA: 6.40 m). The photo agrees with PA to 0.3 m.
- Heights used (m over the pavement): stylobate 0.5; storey I 0.5 to 12.3 (arch crown 7.55); storey II 12.3 to 24.4
  (crown 18.75); storey III 24.4 to 35.9 (crown 30.8, entablature 31.5 to 33.6, attic 33.6 to 35.9 with its windows
  at 34.4 to 35.3); top storey 35.9 to 48.5 (consoles 41.2 to 41.9, pilaster capitals 45.0 to 45.8, cornice 47.4 to 48.5).
- Windows of the top storey: the larger openings (about 1.3 x 2.1 m) sit low in the solid storey (y 265 to 300 at
  x 450), the small attic windows (about 0.9 x 0.9 m) under them in the third attic (y 350 to 370 at x 548). They
  alternate along the wall.

## The second ring (today's outside on the south): cc_12 right half and cc_11
cc_12, crop x 1150 to 1800, bay at x 1450 (further away than the strip above, so read in its own storey):
- ground y 1110, top of storey I y 920 (190 px), top of storey II y 760, top of the brick wall y 582.
- With storey I = 11.8 m (12.3 - 0.5), 0.062 m/px: top of the ring = 33 to 34 m. Model: 34.0 m.
- cc_11 (Rob Sheridan, CC BY-NC-SA 2.0, 2009, a telephoto of the south side): two open travertine arcades, a third
  order whose piers stand proud and whose arches are mostly walled up in brick (one in three open), then a brick top
  with relieving arches and rectangular windows in about every second bay.

## The outer wall's extent: PA and cc_23
- PA: "arches numbered XXIII to LIV" stand: 32 numbered arches plus the unnumbered north axial entrance between
  XXXVIII and XXXIX = 33 bays, 16 each side of the north end of the minor axis. Model: bays 4 to 36 (bay 20 north).
- cc_23 (Aeroshot.it, CC BY-SA, 2017-08-19, aerial from the south-east): the Stern spur at the east end is a tall
  narrow brick wedge whose foot runs about 1.5 bays along the ring; the Valadier spur at the west end steps down
  over two bays (cc_12: from the cornice at x 640 to the second order at x 830, then storeys I and II to x 1100).

## Interior: cc_17, cc_33, cc_37, cc_28
- cc_33 (Formermanas, 2022-11-12), taken from the east end looking west: the rebuilt arena floor covers the near
  (east) third of the arena, up to a straight edge with a rust-brown steel railing; beyond it the hypogeum: a straight
  central passage on the major axis, and on each side long walls that curve with the arena at their ends. The grey
  rebuilt seating sector is on the right (north).
- cc_17 (SRP1998, 2026-09-02): radial walls with sloping, rounded tops (the remains of raking vaults), a middle ring
  corridor with an arcade and a grey protective roof, the visitors' terrace on top of a brick wall the height of
  the first order, and above it the arcades and the windowed brick top of the second ring.
- Model numbers read from these views: the terrace (third ring top) at 12.3 m; radial walls from the third ring
  (12.0 m) down to the podium platform (4.6 m); the middle ring at 30 m in, 8.6 m high; restored seating over bays
  13.5 to 27.5.

## Arch of Constantine: cc_42 (qwesy qwesy, CC BY-SA, 2013-03-24, the north face, slightly oblique)
Scale: width 25.9 m = 1085 px (x 105 to 1190), 0.0239 m/px; top y 40; ground hidden by people, taken at y 920 so
that 21 m = 880 px (the same scale as the width).
- Main cornice y 300 (14.8 m): attic 14.8 to 21 m.
- Central passage x 540 to 835 (6.6 to 7.0 m, nearer side bigger), crown y 460 (11.0 m). Model 6.6 x 11.3 m.
- Side passages 176 px wide on the far side (4.2 m, oblique), crown y 590 (7.9 m). Model 3.6 x 7.6 m.
- Column axes x 205, 485, 870, 1130: 4.6 and 11.0 m each side of the middle (averaged over both sides).
- Roundels y 425 to 525 (2.4 m across) over the side passages, the frieze band y 540 to 575 under them.
- Statues on the attic over each column, y 100 to 245 (3.5 m) on plinths y 245 to 290.

## Colours (sRGB of small sunlit patches, hints only; white balance baked in)
- Travertine of the outer wall, cc_04/cc_29 midday: about (200, 180, 150).
- Brick of the spurs and the second ring top, cc_11/cc_12: about (165, 95, 70).
- Hypogeum walls, cc_31: (130, 95, 70) mixed brick and tuff.

## Camera of cc_12 (checked on the page, 2026-12-07)
- The first guess (camera west-south-west at (-150, -5)) put the Valadier spur at the left edge and hid the standing
  wall. In cc_12 the spur is in the middle with the standing wall broad on the left: the faces of bays 30 to 36 face
  the north-west, so the camera stands west-north-west. Four page cameras were tried; (-145, 40, 1.7 m) looking at
  (-20, 5, 21 m) with a 20 mm lens gives the photo's layout (wall left, spur centre, the lower second ring to the right).
