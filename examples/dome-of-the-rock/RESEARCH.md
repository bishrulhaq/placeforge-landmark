# Dome of the Rock, Jerusalem: research

The shrine stands on a raised platform in the esplanade (Haram al-Sharif / Temple Mount) in the Old City of Jerusalem.
It was completed in 691 or 692. The tile on the outside has been renewed several times, and the dome was gilded again in the 1990s.

## Figures

| Part | Figure | Source | In the model |
|---|---|---|---|
| One side of the octagon | about 20.59 m | K. A. C. Creswell, quoted in [The Origins of the Dome of the Rock](https://www.academia.edu/13036231/The_Origins_of_the_Dome_of_the_Rock); the mapped outline on OpenStreetMap measures 20.25 to 20.33 m on six sides | 20.59 m |
| Wall height without the parapet | 9.50 m | Creswell, same quotation | tile and marble reach about 9.6 m |
| Parapet | 2.60 m | Creswell, same quotation | wall top 12.1 m |
| Dome diameter | 20.2 to 20.44 m | [Wikipedia](https://en.wikipedia.org/wiki/Dome_of_the_Rock) and [Islam Museum](https://islam.museum/en/building/dome-of-the-rock/). This is the inner span | the gilded outside is about 23.5 m, read from photos |
| Height to the top of the dome | about 35 m above the platform | common references; one source says about 30 m, so this figure is not certain | 35.3 m, and 39.4 m to the tip of the crescent |
| Windows in the outer wall | 5 on each face, 40 in all | counted on photos from 2018 | 40 |
| Windows in the drum | 16 | counted by eye, not checked from all sides | 16 |

Other dimensions (porches, arch sizes, the platform's height of 4 m, the Dome of the Chain, the arcades) were read from photos
and are estimates. Places and outlines come from OpenStreetMap.

## Photos

Licensed photos from Wikimedia Commons, taken from 2015 to 2018. No newer licensed photo was found. The building's outer look
has not changed in a way these photos miss, as far as we know, but that was not checked against photos after 2018.
See [CREDITS.md](CREDITS.md).

## Map and ground

Map data © OpenStreetMap contributors. Elevation from AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and others).
The open tiles smear the esplanade's walls into slopes, so `site_dr.py` levels the esplanade and the Western Wall Plaza and
keeps the real hills round them.

## The writing

Read from two of the photos: `cc_12_commons.jpg` shows Ya-Sin 47 and 48 (36:47-48) on the wall, `cc_13_commons.jpg` shows
Al-Isra 7 (17:7) on the drum. [Wikipedia](https://en.wikipedia.org/wiki/Dome_of_the_Rock) also names both surahs on the outside.
The text in `assets/verses.json` is Tanzil's simple text, fetched from [api.alquran.cloud](https://alquran.cloud/api).
`lettering.swift` (macOS) sets it into `assets/lettering.png`, and `tiles.py` puts that on the page.
