# Angkor Wat, Siem Reap, Cambodia: research

Pin: 13.41247, 103.86699. The mapped central tower sits about 7 m from it. The temple faces west.
Radius 1000 m, because the moat is about 1.5 by 1.3 km.

## Published figures (also in `place.json` `facts`)

All from https://en.wikipedia.org/wiki/Angkor_Wat

| What | Figure |
|---|---|
| Central tower above the ground | 65 m |
| Central tower above the top level | 43 m |
| Outer gallery | 215 by 187 m |
| Second enclosure | 115 by 100 m |
| Top level (the Bakan) | 60 m square |
| Causeway from the west gate | 350 m |
| Outer wall | 1024 by 802 m, 4.5 m high |
| Moat | 190 m wide, about 1.5 by 1.3 km outside |

## From the map (OpenStreetMap)

The moat, the two ponds, the libraries, the gates, the causeway line and the plan of the galleries and five towers.
The temple follows the mapped causeway, which is turned 0.69 degrees from east.

## Read off the photos (estimates, not published)

| What | Value in the model |
|---|---|
| Top of the four corner towers | 51.5 m |
| Floors of the three levels | 4.4, 12 and 23 m |
| Tops of the broken corner towers of the second level | about 30 to 32 m |
| Curve of the bud towers, number of tiers | by eye |
| Heights of the gates and libraries | by eye |

The map gives 43 m for the corner towers. The photo taken from the west pond gives about 51 m, so the model follows the photo.

## Surroundings

- The ground is flat. The temple stands on a flat plain, so no elevation tiles were used.
- The woods and the sugar palms are placed by rule and by eye. Their areas are real, each tree is not.
- The monastery buildings that stand inside the moat today are left out.

## What the check measures

`pf verify` measures the tower height on the built model. The plan sizes it lists are the numbers the model is built to, reported by `landmark.py`, not measured again.
