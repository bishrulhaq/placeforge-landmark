# Research

## Figures

| What | Figure | Source | Model |
|---|---|---|---|
| Sun, height | 65 m (other pages give 71 m and 75 m) | INAH journal Arqueología; English Wikipedia | 65.0 m |
| Sun, sides | about 222 m by 225 m | Lonely Planet; English Wikipedia | 221 m by 224 m |
| Moon, height | 43 m or 45 m | Spanish Wikipedia | 43.0 m |
| Moon, sides | 130 to 140 m by 150 to 156 m | Spanish Wikipedia | 146 m by 130 m |
| Avenue, width | about 40 to 45 m | English Wikipedia | 40 to 42 m |

- https://revistas.inah.gob.mx/index.php/arqueologia/article/download/18327/19713/39517
- https://en.wikipedia.org/wiki/Pyramid_of_the_Sun
- https://www.lonelyplanet.com/pois/1086148
- https://es.wikipedia.org/wiki/Pir%C3%A1mide_de_la_Luna
- https://en.wikipedia.org/wiki/Teotihuacan

## Places and directions

- The avenue runs about 15.5 degrees east of true north. The footprints on OpenStreetMap agree.
- The platform positions and sizes come from OpenStreetMap footprints. Their heights are estimates.
- The map does not have every platform along the avenue. Gaps are filled with plain platforms, guessed from the
  aerial photos.
- The Ciudadela is built about 400 m square. Its south side lies past the 1,300 m map edge, so the south
  platforms mirror the north ones.

## Visitors

Nobody is placed on either pyramid.

- The Sun has been closed to climbing since 2020, and INAH repeated this in spring 2026.
- The Moon reopened as far as its first platform in May 2025. It closed on 20 April 2026 and sources disagree
  on what is open now. The model leaves it empty.
- A guide page that records these dates: https://visitmexicocityguide.com/teotihuacan/

Check the official site before a visit.

## Balloons

Sunrise balloon flights over the site are sold by several local operators, so the page has a balloon.
Rules for where they may fly were not found.

## Ground

The open tiles put the ground under the Sun about 60 m too high. `fix_terrain.py` fills both footprints from the
land round them. After that the avenue rises about 30 m from the Ciudadela to the Moon. This slope was not checked
against a survey.

## Checks not made

- The Moon platforms, the Moon plaza and the Ciudadela were compared with openly licensed photos by eye only.
  No sizes were measured from them.
- No measured drawing of the terraces, stairs or the serpent temple was used.
- Balloon flight paths on the page are made up.
- `pf inspect` was run with much bigger stones than the page has, because the full scene needs too much memory.
  It was run before the avenue platforms, the new stonework and the extra plants were added, and not again.
