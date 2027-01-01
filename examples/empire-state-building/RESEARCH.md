# Empire State Building: what the model is built from

## Published figures

| What | Figure | Source |
|---|---|---|
| Height to the antenna tip | 443.2 m (1,454 ft) | https://en.wikipedia.org/wiki/Empire_State_Building |
| Roof height | 381 m (1,250 ft) | same |
| 102nd floor | 373.1 m (1,224 ft) | same |
| 86th floor observatory | 320 m (1,050 ft) | https://www.skyscrapercenter.com/building/id/261 |
| Lot | 129.2 m east to west, 57 m north to south | Wikipedia |
| Setbacks above floors | 5, 21, 25, 30, 72, 81, 85 | Wikipedia |
| Materials | Indiana limestone, black granite at street level, aluminium and steel spandrels, steel mullions | Wikipedia |
| Windows | 6,514 | Wikipedia |
| Opened | 1931 | Wikidata Q9188 |

## From the map

The heights and outlines of the setbacks above the five storey base come from OpenStreetMap building parts
(75, 90, 115, 255, 290, 310, 320 and 330 m). The same data gives the turn of the street grid, 29 degrees.

## From the photos

- `cc_20` (north face from Rockefeller Center, 2016): groups of window strips between limestone piers, the
  three pairs of strips in the middle, the pointed stone caps, the stepped floors over the deck, the mast with
  its glass faces and winged corners, the two round floors near the top and the antenna.
- `cc_02` to `cc_16` (views from the observatories, 2021): roofs and colours of the city round the building.

## By eye or by proportion

- The Fifth Avenue entrance, the shop fronts and the eagles were modelled from general knowledge of the front.
  No licensed photo of the entrance was fetched, so treat them as a likeness, not a survey.
- Roof plant and aerials on the setbacks.
- The number of windows. The model draws fewer and larger windows than the real 6,514.
- The Chrysler Building (319 m) is outside the 800 m radius and was missing from the far map data. It is a
  simple model in `neighbours.py`.

## Night

The page shows an ordinary night in white. The real building changes the colour of its top for holidays and events.
