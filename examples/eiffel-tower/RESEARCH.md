# Eiffel Tower (Paris) - research for a procedural Blender rebuild

Frame: metres, origin = tower centre at ground, +x E, +y N, +z up. Map: `map/osm.json` (OSM, ODbL, fetched 2026-12-03, centre 48.85826 N, 2.2945 E).
Tags: **[M]** measured/published figure, **[OSM]** read from the map file, **[D]** derived by me from other numbers, **[E]** estimate/unverified.
Access note: toureiffel.paris, sete.toureiffel.paris, structurae.net, architectmagazine.com and dezeen.com returned HTTP 403 to my fetcher. Figures from them come from search-result snippets or Wikipedia and are marked "snippet". Re-check against the official key-figures page before numbers are locked.

Source keys:
- FRW = https://fr.wikipedia.org/wiki/Tour_Eiffel
- ENW = https://en.wikipedia.org/wiki/Eiffel_Tower
- OFF-HIST = https://www.toureiffel.paris/en/news/history-and-culture/300-330-meters-story-towers-height (snippet)
- OFF-LIGHT = https://www.toureiffel.paris/en/the-monument/lights and https://www.toureiffel.paris/en/news/history-and-culture/brief-history-towers-lighting (snippet)
- OFF-LIFT = https://www.toureiffel.paris/en/the-monument/lifts (snippet)
- STR = https://structurae.net/en/structures/20000021 (snippet)
- WP04 = Weidman and Pinelis 2004, Comptes Rendus Mecanique 332(7) 571-584, https://digitalcommons.mtu.edu/michigantech-p/6271 (abstract only)

---
## 1. Overall frame

| Item | Value | Tag / source |
|---|---|---|
| Total height now | 330 m since 15 Mar 2022 (DAB+ antenna added 6 m). 2000-2022: 324 m; 1994: 318.70 m; 1957 mast: 320.75 m; 1889: 300 m (312.27 m with flag) | [M] OFF-HIST, FRW, ENW |
| Architectural height (no antenna) | 300 m | [M] ENW |
| Top public platform ("4th floor", open deck) | 279.11 m above ground (312.61 m asl) | [M] FRW |
| 3rd floor (enclosed) floor | 276.13 m | [M] FRW, STR; OSM minh 276.13 |
| Ground level | 33.50 m asl | [M] FRW |
| Base square | 125 m a side. Outer spacing between pillars 124.90 m; inner spacing 74.24 m | [M] FRW |
| Pillar foot (soubassement) | 25 m square, 4 m high | [M] FRW |
| Pillar foot in OSM | about 26 x 26 m square, rotated 45 deg to the axes | [OSM] |
| Outer corner to outer corner | about 122-125 m (OSM extents +/-61..62.5 m in the 45 deg frame; official 124.90 m) | [OSM]/[M] |
| Centre-to-centre of neighbouring pillars | official numbers give 124.90 - 25 = about 99.9 m. OSM gives about 97 m. Disagree by about 3 m; use 99.9 m | [D] |
| Pillar centre to origin | about 63 m along its compass axis (below) | [OSM] |
| Legs | 4 pillars, 16 arbaletriers (4 per pillar) inclined 54 deg, on 16 foundation blocks | [M] FRW |
| Mass | 7,300 t wrought iron; about 10,100 t with lifts, shops, antennas; 18,038 parts; 2.5 million rivets; 116 antennas | [M] ENW, FRW |
| Sway | up to 9 cm in wind; 18 cm thermal lean away from the sun | [M] ENW |

**Leg azimuths [OSM].** The pillars sit on the compass axes, so the square's *faces* point NE/SE/SW/NW.

| Pillar | OSM name | Footprint centre (x, y) m | Bounding box |
|---|---|---|---|
| North | Pilier Nord | (-2.7, 64.0) | x -17.8..15.9, y 53.9..86.8 |
| East | Pilier Est | (63.2, -0.6) | x 54.5..87.1, y -15.8..18.0 |
| South | Pilier Sud | (1.8, -63.5) | x -16.1..17.8, y -86.8..-54.2 |
| West | Pilier Ouest | (-62.0, -0.3) | x -87.0..-54.2, y -17.7..16.0 |

- Centres are within about 2.5 deg of due N/E/S/W (map skew; ignore, or rotate the tower about -1 deg).
- FRW: each pillar faces a cardinal point; the Champ de Mars runs SE to NW. The faces point to Trocadero (bearing about 314 deg) and Ecole Militaire (about 114 deg).
- Pillar roles (FRW, OFF-LIFT snippet): East and West = inclined Fives-Lille lifts to the 2nd floor; North = electric lift and ticket office; South = Jules Verne lift and staff lift. OSM maps the North pillar ticket office at (-7.5, 58.5) and the SETE building at (10, 61).

**Leg incline and curve.**
- 54 deg to the ground for the lowest straight members [M] FRW. The outer profile then curves toward vertical.
- No closed formula in the sources. WP04: the true outline is two piecewise-continuous exponentials with different growth rates (Eiffel's wind-moment principle; different safety factors for the two parts). Rates are not given in the abstract.
- **Working profile [D]** from the outer plan sides (FRW): half-side w = 62.45 m at ground, 35.35 m at 57.63 m (side 70.69), 20.48 m at 115.73 m (side 40.96), 9.33 m at 276.13 m (side 18.65). Rate k = ln(w2/w1)/dz: 0-57.63 m: -0.0099 /m; 57.63-115.73 m: -0.0094 /m; 115.73-276.13 m: -0.0049 /m. Use w(z) = w1*exp(k*(z-z1)) per segment for the outer face. This matches the two-rate finding (the curve eases above the 2nd floor). Plan sections are squares rotated 45 deg to the compass axes.

## 2. Platforms and top

| Level | Floor height | Plan / area | Notes | Source |
|---|---|---|---|---|
| 1st floor | 57.63 m | outer side 70.69 m; 4,200 m2 (table) vs 4,220 m2 (text); about 2,500 people | outside promenade 2.6 m wide (ENW). OSM pavilions 57.63-64 m | [M] FRW, STR |
| 2nd floor | 115.73 m | outer side 40.96 m; 1,650 m2 (FRW) vs 1,400 m2 (STR snippet): sources disagree; about 1,600 people; restaurant 500 m2 | | [M] |
| 3rd floor (enclosed) | 276.13 m | outer side 18.65 m; 350 m2; about 400 people | OSM heptagon, 276.13-300 m, about 24 m across | [M] FRW, [OSM] |
| Open deck ("4th floor") | 279.11 m | outer side 18.65 m | Eiffel's office is a wax-museum reconstruction on the 3rd floor (it was first the weather lab, then Ferrie's lab from 1903) | [M] FRW |
| Leg merge | no single height | the four corner columns stay separate to the top; side shrinks 40.96 m at 115.73 m to 18.65 m at 276.13 m. No source gives a merge height | [E] | |
| Intermediate platform | not found in any source I could open | treat as [E]; place between about 150 and 200 m and check on photos | [E] | |

**OSM upper shaft (simplified).** Four wedge polygons from 115.73 to 276.1 m, outer vertices on the axes at about +/-23.8 m (diamond of side about 33.7 m, smaller than the official 40.96 m). Use the official numbers and treat OSM as a cross-check. An octagon of radius about 1.8 m runs 300-330 m (antenna). The 2nd-floor roof polygons reach about +/-43 m.

**First floor.**
- Frieze: 72 names of French scientists, engineers and mathematicians (active 1789-1889), gold letters on the girders below the 1st floor; painted over in the early 20th century, restored 1986-87 (FRW, ENW). FRW says 72 women scientists are to be added in September 2026.
- Renovation 2012-2014 by Moatti-Riviere: glass floor panels around the central void, glass balustrade replacing the grille, rebuilt Pavillon Gustave Eiffel and Pavillon Ferrie, restaurant now Madame Brasserie. Inaugurated 6 Oct 2014 (architectmagazine.com, dezeen.com, toureiffel.paris snippets; BBC 6 Oct 2014 cited by ENW). FRW says works were 2012-2013, the press says 2014 opening. Both fit.
- Balustrade height and glass panel size: not found [E] 1.1-1.2 m.
- OSM pavilions (all 57.63-64 m): Pavillon Eiffel (21.3,4.3),(3.0,22.3),(12.3,31.6),(30.6,13.6) on the NE face; Pavillon Ferrie (-13.6,-31.1),(-31.9,-13.1),(-22.6,-3.8),(-4.3,-21.8) on the SW face; Madame Brasserie (-21.1,2.4),(-31.5,12.3),(-13.3,31.1),(-2.9,21.1) on the NW face. Each about 26 x 13 m. The SE face (toward the Champ de Mars) has none on the map.

**Top.**
- The 1889 lantern sat on four semicircular arches with a Fresnel beacon (OFF-LIGHT snippet). 1957 mast and later antennas stand on the summit; 116 antennas (FRW).
- DAB+ antenna 15 Mar 2022: +6 m (324 to 330 m).
- Beacon: 4 xenon arc projectors, 24 kW, 80 km range, installed about 2000 (lightzoomlumiere.fr). Rotation is an illusion (four spotlights swept in turn).
- Lantern, campanile and antenna dimensions: not found [E]. Lantern about 3-4 m wide. Keep a 1.8 m radius core as in OSM.

## 3. Decorative arches and frieze
- One arch on each face between neighbouring pillars. They are the only non-structural elements, from Sauvestre's sketches (ENW).
- Height 39 m above ground, diameter 74 m [M] FRW. A 74 m diameter semicircle has a 37 m rise, so the arch springs about 2 m above ground (the 4 m footing top is partly hidden). Model it as a circular arc of radius 37 m [D]. Ornamental grille work with a lattice-filled spandrel up to the 1st-floor girder. Spandrel pattern and rosettes [E]; check on photos 1-2 below.
- Frieze: 72 names on the outer 1st-floor girders, all four faces. Panel width about 1.5-2 m per name [E].

## 4. Lattice design
- Four corner box columns per pillar, sloped 54 deg at the base [M] FRW. Section sizes not found. [E] about 0.8-1.0 m square at the base tapering to about 0.4 m at the 2nd floor.
- Each pillar lattice has 28 triangulated quadrilaterals, with horizontal traverses every 50 m (FRW design description).
- Bracing: St Andrew's crosses (X braces) in each panel; horizontal belt girders at each level. Eiffel found the outer curve carries the wind moment, so whole-structure diagonal bracing could be cut (ScienceDaily summary of WP04).
- **Modelling rule [E].** Ground to 1st floor: dense small X cells (about 3-5 m panels). 1st to 2nd: larger, more open panels. Above the 2nd floor: the four columns close in; X-braced square panels shrink in plan but keep similar height; horizontal rings and slim diagonals; a tapered open shaft. WP04 counts 29 contiguous panels in the profile.
- Dark rivet heads show in close-ups (2.5 million).

## 5. Lifts
| Route | Equipment | Notes | Source |
|---|---|---|---|
| Ground to 2nd, East and West pillars | Fives-Lille hydraulic, 1899; revised 1986-87, 1992, 1995, 2005; West lift rebuilt 2008-2014 for about EUR 36 m (110 passengers vs 92, 2 m/s, 300 kW) | cabins in inclined shafts following the leg slope | FRW, OFF-LIFT snippet |
| North pillar | electric, commissioned 1965 (another page says 1964); renovation 2019-2024 | dates disagree | OFF-LIFT snippets |
| South pillar | Otis electric lift for Jules Verne (1983) plus a service/freight lift | | ENW, OFF-LIFT |
| 2nd to 3rd | two double-cabin electric lifts in pairs (four cabins); 1982 design; the 1889 Edoux lift was replaced in 1983 | vertical shaft in the upper tower, cabins visible through the lattice | ENW, FRW |
| Total | 8 lifts; round trip 8 min 50 s; 1 min 15 s per stop | | ENW |
- 1889 originals: 2 Roux-Combaluzier and Lepape (ground to 1st), 2 Otis (ground to 2nd), 1 Edoux (2nd to 3rd) (FRW footnote).

## 6. Paint
- The tower is now **yellow-brown** (jaune brun). History: "brun Tour Eiffel" since 1968; 19th campaign 2009-2010; 20th campaign began 2019 and was due to end 2022; the tower "returned to the yellow-brown Gustave Eiffel wanted in 1907" for the 2024 Games (https://www.paris.fr/pages/les-sept-couleurs-de-la-tour-eiffel-16827; https://new.societechimiquedefrance.fr/wp-content/uploads/2022/03/Valeur-HD.pdf snippet; FRW: "a more golden colour" for the Games).
- Disagreement: ENW says yellow-brown in 2010; FRW and paris.fr place the golden shade in the 2019-2022 campaign. I found no 2024-2026 repaint; next planned about 2030 (FRW). Every 7 years, about 60 t per campaign (ENW).
- Three shades, darkest at the bottom, lightest at the top, so the tower looks uniform against the sky (paris.fr, ENW).
- No official hex or Pantone found. **Estimates [E]** from the photos below: bottom #6B5738 (107,87,56); middle #7F6842 (127,104,66); top #957C50 (149,124,80). Grazing sun shifts it to #A98A55; cold overcast to grey-brown #6F6556. OSM uses #706550.

## 7. Night lighting
- Golden: 336 high-pressure sodium projectors (official; FRW says 352), 1 kW lamps inside the structure, switched on 31 Dec 1985, designer Pierre Bideau; full power after about 8 minutes (OFF-LIGHT snippet). Warm amber, about 2000 K [E].
- Sparkle: about 20,000 bulbs, 5 minutes at the top of each hour from dusk (installed for 2000; permanent since 21 Jun 2003). Last sparkle normally 23:00 with lights off at 23:45 (since 23 Sep 2022). Summer: tower closes 00:45, lights and sparkle until 01:00. Christmas 2025: sparkle until midnight (OFF-LIGHT, sortiraparis.com snippets). Hours vary with the season.
- Beacon: 80 km range, 24 kW xenon, white, from dusk to close (lightzoomlumiere.fr). The 1889 beacon had red, white and blue beams (ENW).
- Olympic rings: 29 x 13 m, about 30 t, on the 1st floor for 2024. Mayor announced 31 Aug 2024 they would stay; removed overnight 26-27 Sep 2024 (FRW). ENW cites the proposal to keep them.

## 8. Base and site
- Ground 33.50 m asl [M]. Seine normal level about 26 m asl, so the quay is about 7 m lower [E].
- Champ de Mars [OSM]: park centre (320, -296), nearest edge 98 m, extends SE. Fontaine de Mars (578, 13). Place de Sydney (-108, -233); bus parking (-8, 247); disabled parking (-51, 224).
- Pont d'Iena [M]: 155 m long, 35 m wide, five 28 m arches, opened 1814, four warrior statues at the ends (ENW). OSM: bridge centre (-181, 170); road ends (-79, 92). Passerelle Debilly (178, 475) [OSM].
- Quai Branly [OSM]: promenade (10, 231); Port de la Bourdonnais (-58, 213). Seine polygon nearest edge about 190 m, NW.
- Security (2018): bulletproof glass about 6.5 cm thick on two sides (Seine and Champ de Mars), 3.24 m steel grille on the other two (FRW). Press: 2.5 m (euronews/frommers snippets), 3 m volumes (world-architects snippet). Heights disagree 2.5 / 3 / 3.24 m; use about 3 m. Checkpoint gates; vehicle bollards on both road axes.
- Ground buildings [OSM]: SETE (10, 61) 3 m; North pillar ticket office (-7.5, 58.5) 3 m; Carrousel de la Tour Eiffel cafe (-134, 86) 5 m; TDF broadcast centre outbuildings (-25, -93).
- Trees [OSM]: 7,207 mapped; 46 within 100 m, 432 within 200 m, 1,588 within 400 m.
- Trocadero [OSM]: Jardins du Trocadero centre (-359, 321), nearest edge 359 m. Fontaine de Varsovie basin nearest edge 401 m, near Place de Varsovie (-264, 222). Parvis des Libertes et des Droits de l'Homme (-443, 430).
- Two small ponds mapped 53-60 m from origin: unexplained, check before modelling.

## 9. Neighbours (x east, y north, metres from the tower)
[OSM] = read from the map. Others use lat/lon from Wikipedia-style coordinates converted to the local frame [E, about +/-30 m].

| Landmark | x, y | Distance, bearing | Height / features | Source |
|---|---|---|---|---|
| Palais de Chaillot | wings (-521,368) and (-377,510); centre about (-471,454) | 654 m, 314 deg | 30 m (OSM); curved colonnaded wings, gilded statues, esplanade | [OSM]; ENW 48.86234 N 2.28807 E |
| Trocadero esplanade and gardens | gardens (-359,321); parvis (-443,430) | | terraced gardens, Warsaw fountains | [OSM] |
| Musee du quai Branly | about (242, 305) | 389 m, 38 deg | main building 210 m long on pilotis about 10 m up; glass wall to the quay; 800 m2 living wall by Patrick Blanc, about 15,000 plants. Height not found, about 25 m [E] | ENW (Branly); [E] |
| Ecole Militaire | about (835, -374) | 915 m, 114 deg | low classical building at the far end of the Champ de Mars, about 20-25 m [E] | [E] |
| Pont d'Iena | (-181, 170) | about 250 m | 155 x 35 m | [OSM], ENW |
| Pont de Bir-Hakeim | (-496, -300) | 585 m, 236 deg | 237 x 24.7 m; steel arch bridge; upper level carries Metro Line 6 on a steel viaduct colonnade; statue La France renaissante on the island | [OSM], ENW |
| Front de Seine / Beaugrenelle | Tour Seine (-633,-732) 98 m; Tour de Mars (-581,-713) 98 m; Tour Evasion 2000 (-528,-797) 93 m; Dalle de Beaugrenelle (-570,-751); Tour Mercure (-578,-660) | about 1,000 m, 220-230 deg | 1970s residential slab towers | [OSM] |
| Tour Montparnasse | about (2010, -1766) | 2,676 m, 131 deg | 210 m, dark slab | [E] position |
| Maison de la Radio | about (-1069, -674) | 1,264 m, 238 deg | round building with a central tower, about 68 m [E] | [E] |
| Dome des Invalides | about (1329, -330) | 1,369 m, 104 deg | 107 m, gold dome | [E] |
| Sacre-Coeur | about (3558, 3162) | 4,760 m, 48 deg | white domed basilica on Montmartre | [E] |
| La Defense | Grande Arche about (-4277, 3741); Tour First about (-3948, 3796) | 5.5-5.7 km, 311-314 deg | towers to about 231 m (First); behind the Trocadero line (photo 7) | [E]. Outside the 3.6 km OSM far layer |
| Statue of Liberty replica, Ile aux Cygnes | about (-1129, -870) | 1,425 m, 232 deg | about 11.5 m, faces west | [E] |

Check: the far buildings in the OSM file (32,978 of them) have no height above 60 m, so tall neighbours there need manual heights. My lat/lon conversion reproduced OSM for Chaillot and Bir-Hakeim within about 30 m, but for Pont d'Iena and the Warsaw fountains my coordinates were off, so I used OSM for those.

## 10. Licensed reference photos (Wikimedia Commons; URL = https://commons.wikimedia.org/wiki/File:NAME with underscores)
"seen" = I looked at a thumbnail. The rest are chosen by title and date only.

| # | File name | Date | Licence | Shows |
|---|---|---|---|---|
| 1 | A1 Eifel Tower wmc60.jpg | 2022-06-01 | CC BY-SA 4.0 | seen: low angle at the base, leg lattice and arch, golden-yellow paint |
| 2 | Tour Eiffel depuis son pied est (septembre 2023).JPG | 2023-09-09 | CC BY-SA 4.0 | seen: whole tower from the east foot, arch, 1st and 2nd floors |
| 3 | Tour-de-eiffel.jpg | 2023-06-14 | CC BY-SA 4.0 | seen: Champ de Mars alley, security fence, trees |
| 4 | Tour Eiffel sur fond bleu.jpg | 2019-09-11 | CC BY-SA 4.0 | seen: up the leg to the 1st floor, lattice close-up (before the repaint, greyer) |
| 5 | Olympic rings on the Eiffel Tower 2024 (11).jpg | 2024-07-06 | CC BY 4.0 | seen: 1st-floor edge, balustrade, girder frieze, 2024 colour, rings |
| 6 | Eiffel Tower from Jardins du Trocadero6.jpg | 2022-10-12 | CC BY-SA 2.0 | seen: from Trocadero over Pont d'Iena |
| 7 | Tour Eiffel Paris 2024.jpg | 2024-05-23 | CC BY-SA 4.0 | seen: from the south-east, Trocadero behind, La Defense skyline |
| 8 | Eiffel Tower, Paris 12 June 2023.jpg | 2023-06-12 | CC0 | seen: golden night lighting from Invalides |
| 9 | Eiffel Tower from Passerelle Debilly at night.jpg | 2023-09-12 | CC BY-SA 4.0 | night, river side; not viewed |
| 10 | La tour Effeil de nuit.jpg | 2024-04-11 | CC BY-SA 4.0 | night; not viewed |
| 11 | Champ de Mars and Tour Montparnasse from Eiffel Tower - 1.jpg | 2023-09-11 | CC BY-SA 4.0 | Champ de Mars layout; not viewed |
| 12 | Eiffel Tower and La Defense from Tour Montparnasse.jpg | 2023-09-11 | CC BY-SA 4.0 | Defense skyline; not viewed |
| 13 | Sensors at the top of the Eiffel Tower.jpg | 2016-04-26 | CC BY-SA 4.0 | summit close-up; older than 2019; not viewed |
| 14 | Second floor of the Eiffel Tower (35506027651).jpg | 2017-06-18 | CC BY 2.0 | 2nd floor; older than 2019; not viewed |
| 15 | Sparkly Eiffel Tower (15820194953).jpg | 2014-12-29 | CC BY-SA 2.0 | sparkle; older than 2019; not viewed. The video "Eiffel Tower, Paris 2022.webm" (2022-10-22, CC BY 3.0) may also show it |

Gaps: I found no 2019+ Commons photo that I could confirm of the arch underside, the glass floor, the DAB+ antenna or the sparkle. Next, search the Commons categories "Eiffel Tower by night", "First floor of the Eiffel Tower" and "Arches of the Eiffel Tower".

## Ten visual features that decide whether a render reads as the real tower
1. The concave two-rate exponential outline: 54 deg legs sweeping up to a needle.
2. The four big arches (39 m high, 74 m span) between the pillars.
3. The thin, wide 1st-floor deck with the gold 72-name frieze and glass balustrade.
4. The small square 2nd-floor slab (side 40.96 m) on the narrowing legs.
5. X-braced lattice: dense small cells in the lower legs, open panels above, slim rings up the shaft, dark rivets.
6. Square plan: pillars on the compass points, faces at 45 deg, arches on the faces.
7. Yellow-brown paint in three shades, dark at the base and light at the top, never grey or black.
8. The slim 3rd floor with open deck, lantern and 330 m antenna.
9. Warm sodium gold at night, a 5-minute sparkle on the hour, and the sweeping white beacon.
10. The setting: Champ de Mars alley and trees, glass and grille fence, Pont d'Iena, Trocadero with Palais de Chaillot, Front de Seine slabs, Montparnasse and La Defense on the skyline.
