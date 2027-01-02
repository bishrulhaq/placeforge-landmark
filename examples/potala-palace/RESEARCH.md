# Potala Palace: research notes

## Published figures

| What | Figure | Source | In the model |
|---|---|---|---|
| Height of the palace on the Red Hill | 117 m | Wikidata Q71229; Wikipedia gives 119 m | 117 m from the plain to the highest roof ornament |
| Storeys | 13 | https://en.wikipedia.org/wiki/Potala_Palace | window rows follow the photos, they are not a floor count |
| Length east to west | 360 m (also given as 400 m) | https://www.tibetguru.com/lhasa/attractions/potala-palace/structure.htm , Wikipedia | 374 m, from the OpenStreetMap outline |
| Depth north to south | 270 m (also given as 350 m) | same two pages | not matched: these include ground beyond the buildings |
| Ground at the site | about 3,700 m above the sea | Wikipedia | elevation tiles: 3,722 m at the map pin |

Dates: the White Palace was lived in from 1649. The Red Palace was added from 1690 to 1694. The palace joined the
World Heritage list in 1994. Visits to the roof stopped after the 2006 restoration, so the model puts no people there.

## Photos used

- cc_02 (2015), the front from the south: widths and heights of every block, stair ramps, colours.
- cc_04 (2015), night: which walls are lit and how.
- cc_12 (2012): the east end, the round bastion, the dark curtained galleries.
- cc_18 (2011): the black hangings with white emblems.
- cc_01 (2006): the shape of the hill from the south west.

Widths and heights were read from cc_02 at about 0.2 m a pixel. They are estimates from one photo, not survey figures.

## The hill

The open elevation tiles are coarse here and include the mass of the palace. `hill.py` shapes the ridge under the
buildings by eye from the photos and keeps the survey for the next hill to the south west. The mountains round the
city come from `pf relief`.
