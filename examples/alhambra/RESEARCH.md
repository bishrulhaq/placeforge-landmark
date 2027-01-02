# Alhambra: research

## Published figures used

| What | Figure | Source |
|---|---|---|
| Torre de Comares, height | about 45 m | https://en.wikipedia.org/wiki/Comares_Palace |
| Torre de Comares, width | about 16 m | https://en.wikipedia.org/wiki/Comares_Palace |
| Court of the Myrtles | 36.6 m long, 23 to 23.5 m wide; pool 34 m by 7.1 m | https://en.wikipedia.org/wiki/Comares_Palace |
| Court of the Lions | about 28.7 m by 15.6 m | https://en.wikipedia.org/wiki/Court_of_the_Lions |
| Court of the Lions, columns | 124 | search summaries of guide pages, not checked against a survey |
| Torre de la Vela | 26.8 m high, 16 m by 16 m | https://alhambradegranada.org/en/info/alcazaba/watchtower.asp |
| Torre del Homenaje | 26 m | https://en.wikipedia.org/wiki/Alhambra |
| Palace of Charles V | 63 m square, 17 m high | https://en.wikipedia.org/wiki/Palace_of_Charles_V |

The model's measured values beside these are printed by `pf verify`.

## Plan

Outlines of the outer wall, 30 towers, the palace halls, the courts, the church and the Palace of Charles V come from
OpenStreetMap and are kept in `plan.json`. The outline of the Generalife's wings was read from the same map and typed in
by hand as straight wings.

## Ground

The open terrain tiles are about 30 m wide and round the hill off by up to 25 m. `dem.py` replaces them with Spain's
5 m laser survey (IGN-CNIG MDT05, CC BY 4.0). The survey gives, in metres above the sea: Charles V 777, Court of the
Myrtles 772, Court of the Lions 772, the north foot of the Comares tower 749, the Darro below 697, the Mirador de San
Nicolás 768, the Generalife 804. The far hills and the Sierra Nevada come from `pf relief` (AWS Terrain Tiles and ESA
WorldCover), out to 32 km.

## By eye, from the photos

Heights of all other towers and halls, every window, the roof pitches, the colours, the gardens, the cypresses and the
church tower. The main references are the Mirador de San Nicolás photos in `refs/` (credits in CREDITS.md). The newest
dated photos used are from 2023.

## Decisions

- No one was there to ask. Radius 900 m. No Cycles renders.
- The fountain in the Court of the Lions is a plain twelve-sided basin on twelve plain supports. The lions are not modelled.
- The pond courts are seen from above. Only the Partal portico has a tile band and a plain lozenge net. No real carving is copied.
- The page opens in its summer look, also in winter, because the green wood is how the hill is known. From December to February many of the real elms are bare. Pick "Winter, no snow" to see that.
- The share of pines and cypresses in the wood below the wall is a guess from the photos.
- The night lighting is judged by eye. No lighting plan was found.
- `far_radius_m` is 9000 so that the haze leaves the Sierra Nevada in sight. No buildings were fetched past 3.6 km, and the outer part of that ring is dropped to keep the page small.

## Not modelled, or only roughly

- The interiors, and the carved plaster and tiles.
- The baths, the Partal houses and the ruins are very simple or left out.
- The Generalife's gardens are simpler than the real ones.
- The small bridges over the Darro are flat decks at road level.
