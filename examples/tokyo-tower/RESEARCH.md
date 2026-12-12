# Tokyo Tower (Minato, Tokyo): research for a procedural rebuild

Frame: metres, origin = tower centre at ground, +x east, +y north, +z up. Pin 35.65858 N, 139.74543 E.
Tags: **[M]** published figure, **[OSM]** read from the map, **[D]** derived from other numbers, **[E]** estimate, unverified.

Source keys:
- JAW = https://ja.wikipedia.org/wiki/東京タワー
- ENW = https://en.wikipedia.org/wiki/Tokyo_Tower
- OFF = https://www.tokyotower.co.jp/en/about/data.html
- DWG = http://kiti.main.jp/Tower/tower3.htm (table of design-drawing heights; labels unreadable, numbers read)
- CTBUH = https://www.skyscrapercenter.com

## 1. Heights

The well-known "150 m" and "250 m" deck heights are above sea level. Above the ground the decks are about 25 m lower.
The model uses the above-ground values.

| Item | Above ground | Published round figure | Tag / source |
|---|---|---|---|
| Total height | 333.0 m (ENW: 332.9 m) | 333 m | [M] JAW, ENW, DWG |
| Height above sea level | 351 m; ground datum 18.0 m T.P. | | [M] JAW |
| Main Deck, lower floor | 120.0 m | | [M] DWG |
| Main Deck, upper floor | 125.0 m | "150 m" | [M] JAW, DWG, OFF |
| Top Deck | 223.55 m | "250 m" (ENW 249.6 m) | [M] JAW, DWG, OFF |
| Top of the steel tower body | 252.65 m | | [M] JAW, DWG |
| Antenna above it | 80.35 m | 80 m (JAW), 90 m (ENW) | [D] 333 - 252.65 |
| Escape walkways | 53 m and 88 m | | [M] JAW |
| Legs join in an arch | 40 m | | [M] JAW |

- Digital antenna (2003): a cylinder 13 m across and 11 m high [M] JAW.
- The antenna tip bent in the 2011 earthquake and was replaced in 2012 (old support: cylinder 25 m long, 37 cm across; new: square section) [M] JAW, ENW.

## 2. Base and structure

- Leg spacing 88.0 m centre to centre [M] JAW. A looser "about 80 m x 80 m" also circulates [E].
- Leg orientation: not published. Read from the mapped leg footprints [OSM].
- Each leg stands on 8 concrete piles (2 m across, 15 m long, 3.5 m bases), tied underground with 20 steel rods of 5 cm [M] JAW.
- Steel about 4,000 t; riveted up to 141.1 m, galvanised and bolted above; 168,000 rivets, 45,000 bolts [M] JAW.
- Outside stairs to the Main Deck: 590 steps (JAW) or about 660 (ENW) [M].
- Site 15,577 m2, building area 4,470 m2 [M] JAW.
- Not found: width at the decks, the outline curve, panel and bracing counts, deck plan sizes, lift shaft size. These come from the photos.

## 3. Paint

- International orange and white [M] JAW. 11 bands originally, 7 since 1986 [M] JAW.
- The Main Deck is white. Sources disagree on the legs below it: check recent photos.
- Band boundaries in metres: not published. Read from the photos.
- Repainted about every 5 to 7 years; 94,000 m2 [M] JAW.

## 4. FootTown (the building under the tower)

- 5 storeys above ground (the official floor list: 1F, 2F, 3F, 5F, roof, basement) [M] JAW, ENW.
- Dark brown exterior since the 2005 renovation [M] JAW.
- Height and plan: from the map [OSM].

## 5. Lighting

- Landmark Light (1989): 180 lamps (JAW; ENW 176). Orange sodium 2 Oct to 6 Jul, white metal halide 7 Jul to 1 Oct [M].
  Split: antenna 12, Top Deck upper 16, Top Deck to Main Deck 40, Main Deck lower 16, Main Deck to FootTown roof 84, leg bases 12 [M] JAW.
- Diamond Veil (2008): 17 tiers, 276 lamps, 7 colours [M] JAW, ENW. Infinity Diamond Veil (2019): 268 LED lights on 17 tiers [M].

## 6. Neighbours

| Building | Height | Floors | Year | Source |
|---|---|---|---|---|
| Mori JP Tower (Azabudai Hills) | 325.2 m (ENW), 327.2 m (CTBUH), 330 m (Mori) | 64 | 2023 | [M] CTBUH building 35022 |
| The Prince Park Tower Tokyo | 104.5 m | 30 | 2005 | [M] CTBUH building 25694 |
| Atago Green Hills Mori Tower | 188 m | not found | 2001 | [M] Wikipedia skyline list |
| Toranomon Hills Mori Tower | 255 m | 52 | 2014 | [M] ENW Toranomon Hills |
| Toranomon Hills Station Tower | 266 m | | 2023 | [M] ENW Toranomon Hills |
| Roppongi Hills Mori Tower | 238 m | 54 | 2003 | [M] ENW Roppongi Hills |

Zojo-ji main hall (Daiden, 1974): no published or surveyed height found; 23 m is my estimate from photo cc_01 [E]. Zojo-ji (Sangedatsumon gate 1622, main hall 1974), Tokyo Prince Hotel, Reiyukai Shakaden, NEC Supertower: figures not
found in this pass [E]. Measured heights for all of them come from `pf heights` (Project PLATEAU survey).

## 7. Photos

The skyline last changed in 2023 (Mori JP Tower). `refs.since` = 2023.
