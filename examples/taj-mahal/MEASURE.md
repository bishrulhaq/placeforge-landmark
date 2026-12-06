# Taj Mahal: measurements from licensed photos (tier 1 only)

The photos themselves are not in this repo. Photo files named cc_NN are listed with their licences in CREDITS.md, next to this file. Licences: CC BY-SA 4.0, CC0, CC BY and CC BY-NC (the NC ones, cc_05 and cc_17, are for measuring only).

Pixels are original-file pixels (x right, y down). M = front-left minaret height, finial tip to plinth-top = 540 px in cc_01.
Real sizes are quoted ONLY from the English Wikipedia "Taj Mahal" article text (fetched 2026-12-06); sentence in quotes.
Anything else is photo-measured and labelled so. Camera is close and telephoto, so nearer parts look bigger (see PERSPECTIVE).

## Target
cc_01_wikidata.jpg, "Taj Mahal (Edited).jpeg", Yann, edited by Jim Carter, CC BY-SA 4.0, 2010, 1920x1262.
Whole mausoleum, 4 minarets, from the south on the garden axis, level, full daylight, blue sky, no scaffolding, sharp.
Runner-up front shots: cc_17 (micbaun, CC BY-NC 2.0, undated, 1024x683, wider, NC licence = reference only), cc_14 (Jakub Halun, CC BY-SA 4.0, 2019-12-04, pool reflection), cc_23 (Almbauer, CC0, 2018, hazy sky), cc_05 (ndj5, CC BY-NC 2.0, scaffolding on left minaret).
place.json refs.target = refs/cc_01_wikidata.jpg, refs.since = 2000.

## Source facts (Wikipedia Taj Mahal, exact sentences)
- Height 73 m (pf photos facts, Wikidata Q9141, height_m 73.0).
- "a white marble structure standing on a 6-metre (20 ft) high square plinth with sides measuring 95.5 metres (313 ft) in length."
- "The base structure is a large multi-chambered cube with chamfered corners forming an eight-sided structure that is approximately 57.3 metres (188 ft) long on each of the four long sides."
- "Each side of the iwan is framed with a 33-metre (108 ft) high pishtaq (vaulted archway) with two similarly shaped arched balconies stacked on either side."
- "The predominant feature of the mausoleum is the 23-metre (75 ft) high marble dome that surmounts the tomb."
- "The onion shaped dome sits on a 12-metre (39 ft) high cylindrical drum with an inner diameter of 18.4 metres (60 ft)."
- "The dome is slightly asymmetrical and is topped by a 9.6-metre (31 ft) high gilded finial."
- "The four minarets, which are each more than 40 metres (130 ft) tall, are symmetrically arranged on the corners facing the chamfered corners of the main building."
- "Each minaret is composed of three almost equal parts with balconies at the intersection of the portions."
- "The entire complex sits on a platform measuring 300 metres (980 ft) in length and 8.7 metres (28.5 ft) in height on the banks of the Yamuna river."
- "At the far end of the complex stand two similar buildings built of red sandstone, one of which is designated as a mosque and the other as a jawab".
- Origins and architecture of the Taj Mahal: "The dome shape is emphasised by four smaller domed chhatris placed at its corners." and "The mosque's basic tripartite design ... a long hall surmounted by three domes." and "At the top of the tower is a final balcony surmounted by a chhatri that echoes the design of those on the tomb."
- Check: 6 plinth + 22.4 body = 28.4 roof; +12 drum = 40.4; +23 dome = 63.4; +9.6 finial = 73.0. The sourced numbers add up to 73 m exactly. Use them as the metre scale.

## PERSPECTIVE (why raw ratios lie)
Rear minaret height / front minaret height: cc_01 307/540 = 0.57; cc_17 250/336 = 0.74.
Plinth is 95.5 m deep, so camera distance to the front corners D = 95.5 x 0.57/(1-0.57) = about 125 m (cc_01); about 273 m (cc_17).
Depth factor for a part dz metres behind the plinth front = D/(D+dz). In cc_01: body front face (dz about 20 m) 0.86; dome centre (dz about 47 m) 0.73.
Check: finial-tip height over plinth top 643 px / M 540 = 1.19 raw, /0.73 = 1.64; sources (73-6)/41.6 = 1.61. Good. cc_17 gives 1.24/0.85 = 1.46 (noisier). Use the depth-corrected numbers below.

## Measurements, cc_01 (file cc_01_wikidata.jpg, Yann/Jim Carter, CC BY-SA 4.0, 2010). Grid-read, about +/-4 px.
Plinth
- Plinth foot y 1015, top parapet y 936: 79 px. Width x 330 to 1650 = 1320 px. Height/width 0.060 (sources 6/95.5 = 0.063, match).
- Plinth height / M = 0.146 (6 m / 41.6 m = 0.144, match).
Main body (cube with chamfers)
- Outer width x 670 to 1300 = 630 px = 0.477 of plinth width raw; depth-corrected /0.86 = 0.555 (source 57.3/95.5 = 0.60).
- Roofline (parapet) y 680: 256 px above plinth top = 0.47 M raw; /0.86 = 0.55 M = 22.8 m on top of the 6 m plinth = 28.8 m above ground (source 28.4, match).
- Chamfered corners: each shows 2 stacked arches (upper and lower niche) each, as the wing faces do.
- Central pishtaq: outer frame x 859 to 1115 = 256 px (0.41 of body width), frame top y 657 (279 px above plinth top = 0.52 M raw, /0.86 = 0.60 M = 25 m + 6 = 31 m, source 33 m).
- Pishtaq arch opening x 905 to 1065 = 160 px (0.625 of frame width); apex y 710, floor y 925: opening height 215 px (1.34 x its width). Pointed (four-centred) arch.
- Each side of the iwan: 2 stacked arched niches (upper and lower), one column each side. Seen in cc_01: 2 stacked niches per wing side, plus 2 stacked narrower niches on each chamfer, so 4 stacked pairs across the front view. Upper niche about y 740 to 810, lower about y 860 to 930.
- Above the arch: a rectangular calligraphy-and-vine band, y 690 to 700, full frame width.
- Flanking tall slender guldasta pinnacles at the pishtaq edges x 855 and 1112, tip y 575 = 105 px above roof = 0.19 M (about 8 m).
- Further small spires on the roof corners: 2 to 3 per visible corner (x 690, 740, 1230, 1280 and others), count not certain.
Drum, dome, finial (all at dome depth, factor 0.73)
- Drum: dome junction y 565 to roof y 678 = 113 px. Scale from sources (44.6 m above roof = 388 px y 292 to 680) = 0.115 m/px: drum 13 m (source 12 m, match).
- Dome bulb: lotus petal rim y 392 to junction y 565 = 173 px = 19.9 m (source 23 m; photo is 13 % low).
- Finial tip y 292 to petal rim y 392 = 100 px = 11.5 m (source 9.6 m). The crescent-and-balls shape: crescent top, then 3 balls (big middle one at y 342), stem down to a lotus petal ring (y 375 to 392).
- Dome widest x 844 to 1125 = 281 px at y 530; above the widest point it narrows: width 217 at y 450, 122 at the petal rim y 415. The bulge is widest at about 0.23 of dome height above the drum junction; the dome overhangs the drum (drum band x 860 to 1115 = 255 px, dome/drum 1.10).
- Dome width / body width = 0.446 raw, about 0.51 depth-corrected, about 28.7 m (no source sentence for outer dome diameter; drum inner diameter is 18.4 m).
- Dome height (junction to petal rim) / width = 173/281 = 0.62. Add the finial: 0.97.
- Drum top frieze: one band of small cusped arches (about y 560 to 600) then 2 plain mouldings down to the roof.
Corner chhatris (the "four smaller domed chhatris", 2 front ones seen)
- Dome width 85 px (x 765 to 850 and x 1120 to 1205), brim 112 px (x 753 to 865). Centres x 807 and 1163, so +/-178 px from dome centre x 985 = +/-0.28 of body width (about 16 m).
- Roof base y 685, dome top y 565, finial tip y 540: 145 px = 0.27 M total height (about 11 m at the 0.86 of the main scale).
- Pavilion: 8 columns in plan, 3 open pointed arches seen on the front, flat projecting brim, then onion dome with a flared lotus ring and a finial. Domes echo the main dome shape.
Minarets (cc_01 front-left minaret x 385; front-right x 1590; rear ones x 618 and 1157)
- Height 540 px (finial tip y 395, base y 935) = 1.00 M (source "more than 40 m", use 41.6 m).
- Balcony ring heights above base / M: 0.25 (y 800), 0.51 (y 660), 0.80 (y 505). So 3 balconies, then the chhatri 0.20 M tall on top. The three shaft sections are 0.25, 0.26, 0.29 of M ("three almost equal parts", match).
- Shaft diameter: 78 px at base (0.144 M), 62 px under the top balcony (taper 0.79). Balcony ring widths 88, 81, 68 px (bottom to top). Chhatri brim 70 px, chhatri dome 50 px wide. Finial 23 px above the dome.
- Minaret centre sits 55 px (0.042 of plinth width, about 4 m) inside the plinth corner; the minaret base is a square-plinth block merging with the plinth top.
- Front minaret centres x 385 and 1590 = 1205 px = 0.913 of plinth width.
- Shaft cladding: white marble block courses, visible as horizontal bands (count not made).

## Cross-check, cc_17 (micbaun, CC BY-NC 2.0, undated, 1024x683; read from a 1.4x enlargement)
- Minaret balconies above base / total: 0.255, 0.51, 0.80; chhatri 0.20 (same as cc_01).
- Minaret base diameter 0.136 of minaret height, top shaft 0.106.
- Dome width / body width 0.46 (cc_01: 0.446). Body / plinth width 0.52 raw (0.58 depth-corrected).
- Chhatri dome width / minaret height 0.16 (cc_01: 0.157). Chhatri total height / M 0.29 (cc_01: 0.27).
- Rear minaret / front minaret 0.74, so D about 273 m.
- cc_17 finial was cropped by my box, not used.

## Garden, pool, plinth (cc_01, cc_14, cc_73)
- Long central water channel with 5 fountains in a row (cc_01 shows a line of fountain jets down the channel, count not made); raised red-pink sandstone paths either side; lawn parterres with cypress trees in rows (cc_01 x 260 to 800 and x 1100 to 1650, count not made).
- Pink-red sandstone paving strip along the pool edge (cc_14, cc_01).
- cc_73 aerial (Architguptaaviatorflight, CC BY-SA 4.0, 2019-10-04): four-part garden, 2 main walkways crossing, central channel, wide lawns, many trees, mosque on the left and jawab on the right at the ends of the red sandstone terrace, marble plinth in the middle, then the Yamuna north of the terrace, a wide pale sand bank beyond it, then green fields and a distant town.
- cc_73 plan: plinth plus minarets x 520 to 830 (310 px = 95.5 m, so 3.25 px/m); terrace red sandstone x 300 to 1010; mosque x 222 to 345 and jawab x 1005 to 1128 (about 125 px wide, foreshortened), each about 0.40 of the plinth width; gap plinth edge to mosque about 175 px (about 54 m).
- Platform 300 m long, 8.7 m high (source); the terrace in cc_73 is about 710 px = about 218 m at the plinth scale (oblique view, not trusted).

## Mosque (west, left of the Taj) and jawab (east), count from cc_07, cc_36, cc_37, cc_40, cc_41, cc_73
Mosque: cc_07 (Jakub Halun, CC BY-SA 4.0, 2019-12-04, front-on), cc_36 (Harsh7284, CC BY-SA 4.0, 2021-12-19), cc_40/cc_41 (2023-02-23).
- Red sandstone, one long hall facade, 3 white marble domes on the roof: 1 large central, 2 flanking, a bit smaller (central one visibly larger in cc_07).
- Facade: central pishtaq with a big pointed arch in a rectangular white marble frame (with a white band and floral inlay at the arch spandrel); 2 side ground arches; so 3 ground arches in the front view. Above each side arch: 1 small blind arched niche in a panel.
- Chhatris: 2 large domed pavilions at the facade ends (8 columns, onion dome), each with 1 smaller chhatri behind it (cc_36 left end). Slender guldasta pinnacles (red, zigzag bands): 2 on the pishtaq edges and 1 on each side of the end towers, tips higher than the end chhatris.
- Pishtaq is slightly taller than the side wings (cc_07); height/width not measured.
- Domes: onion shape with a flared lotus petal ring and gold finial; same outline as the Taj dome, drum short.
- Standing on a red sandstone terrace; in front, a square water tank (cc_07, cc_38, olive green water).
Jawab: same outline as mosque (cc_73 shows it mirrored, 3 domes, 2 end chhatris). Source: "lacking a mihrab"; the floor pattern differs (not visible from outside).

## Great Gate, Darwaza-i-Rauza (south, cc_19, cc_59, cc_63, cc_50, cc_69)
cc_19 (Jakub Halun, CC BY-SA 4.0, 2019-12-04, front-on, 1920x1277).
- Red sandstone, a central pishtaq (taller block) with a big pointed arch with a deep vaulted recess and a white marble frame with floral and calligraphy band.
- Crowning row of 11 small white domes with finials on the top of the pishtaq above an open arcade of 11 cusped arches (counted in cc_19).
- 2 large domed chhatris at the front corner towers, one each side of the central block; 2 more chhatris on the other 2 corners (cc_50, cc_69, cc_49: 4 corner chhatris in all).
- Each side wing: 2 rows of arched niches (upper + lower) per face, a row of small domes along the roof edge count not made.
- Slender zigzag-band guldasta pinnacles at the pishtaq edges, 2 on the front.
- 3 ground-floor entrance openings.

## Colours, sRGB hex, median of a small patch (camera and white balance baked in, treat as hints)
- Marble sunlit: dome #bdbbac (cc_01); plinth wall #a6a69c; minaret shaft #abab9a; marble in warm low sun (cc_73 plinth top) #c8b4a5; mosque dome in warm light (cc_36) #e6d9d8.
- Marble shade: arch recess #8f866a; deep side recess #777360.
- Sky: #7a9dc5 (cc_01 mid-sky).
- Red sandstone: sunlit gate #82392b (cc_19); mosque wall #753f33 (cc_07, left) and #60291b (right panel); terrace paving #a57152 (cc_07); aerial hazy terrace #7b6a67 (cc_73); garden path (pink-red) #af8c7a (cc_01).
- Garden lawn: #69743c (cc_01 sunlit), #718743 (cc_37), #586c23 (cc_73 aerial), #374418 (cc_14 shade). Cypress lit #52682b, shade #1b1f0c.
- Pool water (reflecting): #8f8b65 (cc_01), #8c836e (cc_14): reflects sky and marble, olive-grey.
- Yamuna from the air (cc_73): water #64787f (grey-blue-green), pale sand bank #b8b09d, far-bank green #4e5a4a.

## Contact sheet note
84 licensed photos kept in the project's refs folder (not shipped here), 23 non-Taj, interiors, details, sepia, Delhi aerials set aside (Mumbai hotel, camels, flowers, inlay, interior arches, calligraphy pillar, sepia old photos, cow cart, flag photo).
Credits: CREDITS.md. Photos with an NC licence (cc_05, cc_17) are reference only, not shown.
