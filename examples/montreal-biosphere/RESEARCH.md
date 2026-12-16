# Montreal Biosphere, Île Sainte-Hélène

Pin 45.51409, -73.53143. Axes: metres, +x east, +y north, +z up, 0 at the dome's foot. The acrylic skin burned off on 20 May 1976 and the real dome has been bare steel since. The clear panes in the model are an artistic choice; the rest follows the dome as it stands now.

## Published figures used

| Figure | Value | Source |
|---|---|---|
| Height | 62 m | [Wikipedia](https://en.wikipedia.org/wiki/Montreal_Biosphere), OpenStreetMap |
| Outer diameter | 250 ft (76.2 m) | [Kitrick, geodesichelp, June 2017](https://groups.google.com/g/geodesichelp/c/fIuS_UfEP6c/m/j4Cm1sylAQAJ) |
| Equator | 80 equal parts | same thread, from the 1966 Fuller & Sadao drawings |
| Inner layer | one node per outer triangle at 121.5 ft radius, three legs, joined as hexagons | same thread |
| Tubes | about 3 in | [ArchDaily](https://www.archdaily.com/572135/ad-classics-montreal-biosphere-buckminster-fuller) |

## Worked out, not published

- Frequency 16, vertex at the top. Class I with 80 parts on the equator gives 5 x 16.
- Member lengths are evened out by relaxation. The real dome uses two tessellation methods and 23 lengths above the equator; ours are close, not the same.
- 11 level rings below the equator, estimated from cc_01.
- Tube sizes of 3.5 in (outer) and 2.875 in (inner), chosen from the ratio in cc_05.

## Read off photos, so approximate

Museum decks, hall, lift tower, columns, stair and monorail gantry: cc_01 (2017), cc_07 (2007), cc_13 (undated), cc_23 (2017), and an aerial view used only to place things. No drawings of the 1995 interior were found. The white event tent in the 2017 photos is left out because it is temporary. Night colour: cc_02 (2018, violet), cc_06 (2019, blue).

## Site

Map data © OpenStreetMap contributors. Elevation: USGS 3D Elevation Program. `map/level_site.py` levels the plot. `map/lift_bridge.py` takes out the flat Jacques-Cartier Bridge roads, and must be rerun after every `pf map`.

Pont Jacques-Cartier: main span 334 m, anchor arms 128 m, clearance 49.4 m, deck 23.1 m wide ([Structurae](https://structurae.net/en/structures/jacques-cartier-bridge), [CSCE](https://cscehistory.ca/national/jacques-cartier-bridge-montreal-qc/), [Montreal Roads](https://www.montrealroads.com/crossings/jacques-cartier/), [Archiseek](https://www.archiseek.com/?p=9574)). Approach pier spacing and the deck's height along the approaches are estimates.
