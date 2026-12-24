# Château Frontenac: what the model stands on

Scene origin: 46.8118175 N, 71.2051438 W. Zero height is the Dufferin Terrace deck, 56.0 m above sea level. All heights below are above sea level (asl) unless they say otherwise.

## Facts used

| Fact | Value | Source |
|---|---|---|
| Height of the hotel | 79.9 m, 18 floors | [Wikipedia](https://en.wikipedia.org/wiki/Ch%C3%A2teau_Frontenac) |
| Height of the ground | 54 m (the survey gives 56.0 m at the terrace) | same page |
| Ridge of the central tower | 135.3 m, so 79.3 m above the terrace deck | CanElevation lidar, read by us |
| First building | Bruce Price, opened 1893 | [Ville de Québec](https://www.ville.quebec.qc.ca/citoyens/patrimoine/quartiers/vieux_quebec/interet/hotel_chateau_frontenac.aspx), Wikipedia |
| Extensions | W. S. Maxwell, 1908-09 and 1920-24 | Wikipedia |
| Central tower finished | 1924 | Ville de Québec |
| Copper roof renewed | from 2012 | [Structurae](https://structurae.net/fr/ouvrages/chateau-frontenac), [Global News](https://globalnews.ca/news/228248/caisse-subsidiary-to-spend-66-million-on-chateau-frontenac-facelift) |
| Masonry repairs, scaffolds in some photos | 2018-2026 | [Atwill-Morin](https://atwill-morin.com/en/?p=2755) |

## Survey data

- Lidar point cloud Quebec_Levis_2017 and the 1 m elevation model, [CanElevation Series, Natural Resources Canada](https://open.canada.ca/data/en/dataset/7069387e-9986-4297-9f55-0288e9676947), Open Government Licence Canada. The roof planes, ridges, eaves, cones and chimneys of the hotel were read from these points.
- OpenStreetMap for the plan outline and the streets.
- AWS Terrain Tiles for a few coarse cells and the far hills.

## Photo cameras

Ten photos were solved into cameras (position, direction, lens) from corners known in the lidar: cc_06, cc_17, cc_20, cc_23, cc_24, cc_31, cc_35, cc_36, cc_38 and cc_40, saved in `data/photo_cams.json`. In cc_31, taken from Lévis, one metre on the river front is 18.6 pixels and the main points agree within about 0.4 m. The two street photos cc_35 and cc_36 give the same window places on rue Saint-Louis within about 0.6 m of each other. The gables of the north-east wing come out at the same places in cc_38 and cc_40 within 0.5 m. The model was laid beside the photos from the same camera. Authors and licences are in [CREDITS.md](CREDITS.md). The photos themselves are not included.

## How close the hotel is to the lidar

Highest lidar return in each 0.5 m cell inside the hotel plot against the model, 36,360 cells (`tools/lidar_check.py`):

| Measure | Result |
|---|---|
| Cells the model covers | 97.6 % |
| Median height difference | 0.35 m |
| Within 0.5 m | 60.5 % |
| Within 1 m | 74.1 % |
| Within 2 m | 86.0 % |

The check needs the lidar points in `data/hotel_lidar.npz`, which are too large to include. The table shows the result of our run.

On very steep roofs the highest return in a cell sits above the middle of the cell, so those roofs read low by up to 0.8 m although the plane fits. The lidar is from 2017.

## What stands behind each part

| Part | Shape and height from | Wall detail from |
|---|---|---|
| Central tower | lidar, cc_24, cc_31 | cc_20, cc_24, cc_31 |
| Riverview wing, round tower | lidar, cc_31 | cc_31, cc_06, cc_23, cc_39 |
| North-east wing and the octagon at its corner | lidar for roofs, cc_38 and cc_40 for gables and windows | cc_38, cc_40 |
| Mont-Carmel wing and its gables | lidar | cc_24, cc_31 |
| Saint-Louis wing: six ballroom windows, basement, lane arch | lidar for the roof and gables; cc_35, cc_36 measured on the wall plane | cc_35, cc_36, cc_30 |
| Entrance bay on rue Saint-Louis: three arches, balcony storey, bracket with three flags | cc_35 for heights, cc_34 for the layout | cc_34 |
| West gable, blank brick, and its two corner turrets | lidar for place and tip | cc_41 |
| Saint-Louis pavilion and its corbelled turrets | lidar | cc_17, cc_34, cc_36, cc_38 |
| Court front of the tower: canopy on chains, lamps, four flags, stone consoles | widths from the window rhythm of the tower | cc_33 |
| Claude-Pratte wing | lidar | few photos, see below |
| Carriage tower, chimneys, stair towers | lidar | cc_17, cc_20, cc_24 |
| Forecourt toward the Champlain monument: asphalt round, granite slabs, garden islands, brick walks, bollards | cc_24 traced through its solved camera onto the lidar ground (`tools/trace24.py`) | flower colours cc_24, tufts invented |
| Weather vane on the round tower | lidar point for the place, cc_31 and cc_20 for the shape, cc_38 | same |

## Estimated, or not known

- Court: only the tower's front is in a licensed photo (cc_33). The canopy's height and depth were read from it by proportion, so they may be off by about half a metre. The other court walls follow the storey heights of the street side.
- Saint-Louis pavilion, ground storey: the left half is in cc_30, the right half is its mirror image.
- Lane arch in the west: left edge and crown measured in cc_36, the right edge mirrored.
- The street photos date from 2013 and 2014. Repairs since then may have changed details such as signs, lamps and the canopy.
- Claude-Pratte wing: roof exact, windows by rhythm only.
- The small room beside the south stair tower: outline from lidar, walls invented.
- People in the court: number and paths invented.
- The brick bond (76 mm courses, 225 mm bricks) and the granite setts of the court are patterns of normal size, not measured.
- The photos differ in light, so we compared the balance of red, green and blue, and left the brightness out. Green to red and blue to red of the median tone: brick 0.65 to 0.75 and 0.41 to 0.56 in four photos (cc_23, cc_24, cc_38, cc_39), 0.67 to 0.72 and 0.51 to 0.59 in three page views. Stone 0.97 and 0.85 to 0.96 in the photos, 0.97 to 1.03 and 0.91 to 1.00 in the page.
- Night: no light plan was found. The floodlights and the glow of the walls follow the look of cc_30. Which windows are lit, the six of the ballroom included, is invented.
- Snow is what the viewer lays on level faces. It is not a record of a real day.

## Flags

Three over the entrance on rue Saint-Louis: Quebec, Canada, Quebec City (cc_34, also cc_30 of 2023, cc_35, cc_38). Four on the court canopy: Canada, Quebec, Quebec City and the hotel's white flag (cc_33). The pictures are drawn by `tools/flags.py`; the ship on the city's flag is simplified. Canada's flag is the drawing from the Montreal Biosphere project.

## Left out on purpose

- The lettering on the hotel's own white flag. The cloth is plain white here.
- Signs of shops and restaurants.
- Clock: no dial was seen on the hotel.
- Scaffolds of the masonry repairs.
