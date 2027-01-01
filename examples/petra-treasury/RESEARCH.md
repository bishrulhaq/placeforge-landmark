# Research notes: Al-Khazneh (the Treasury), Petra

## Figures used

| What | Value | Source |
|---|---|---|
| Facade height | 39.1 m | https://en.wikipedia.org/wiki/Al-Khazneh |
| Facade width | 25.3 m | https://en.wikipedia.org/wiki/Al-Khazneh |
| Made | early 1st century AD | https://en.wikipedia.org/wiki/Al-Khazneh |
| The Siq | about 1.2 km long, 3 to 12 m wide, walls about 80 m | https://pdtra.gov.jo/Pages/viewpage?pageID=107 |
| Pin | 30.322084, 35.451556 (middle of the facade's front) | OpenStreetMap way 488848937 |
| Facade looks | about 69 degrees (east north east) | worked out from the same way |
| Canyon walls in plan | mapped cliff and bare rock lines | OpenStreetMap ways 629034791, 488853025, 397778886, path 659361292 |

Other sources give slightly different sizes (38.77 m by 24.9 m, and others). The model uses 39.1 m by 25.3 m.

## From the photos

The heights of the two storeys, the column positions, the pediments, the tholos and the urn are read off front
photos and shared out over the published 39.1 m. Photos taken from the ground squash the upper parts, so treat
single parts as close to right, not surveyed.

- Lower storey: six Corinthian columns, a pediment over the middle four, a carved frieze, an attic band.
- Upper storey: two pavilions under the halves of a broken pediment, a round tholos with a tent roof and an urn.
- Reliefs: badly worn. They are built as rough lumps in the right places and sizes. They are not statues.
- Recess: flat back, side walls that splay outward, rows of small square holes up both sides.
- The siq view follows a photo dated November 2026, seen from the end of the Siq.

## The ground

The open elevation tiles are far too coarse for a gorge a few metres wide, and they put the canyon floor about
37 m below the pin's tile height. `make_terrain.py` lays the canyon floor flat, lifts it gently up the Siq and
blends it into the tiles about 95 m out.

## Not checked

- The crowd and camel positions are made up.

- Heights of the cliffs. They are shaped by eye from photos.
- The width of the Siq at each point. It is a smooth guess between 3 and 12 m, narrowed at the last bend.
- The exact form of the chambers inside. Only the dark doorways are modelled.
