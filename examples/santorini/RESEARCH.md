# Oia, Santorini: research notes

## Figures

| What | Figure | Source | In the model |
|---|---|---|---|
| Pin | 36.4614 N, 25.3750 E | OpenStreetMap | Same |
| Village height above the sea | 70 to 100 m | [Wikipedia, Oia](https://en.wikipedia.org/wiki/Oia,_Greece) | About 133 m at the pin, from the open elevation tiles |
| Village length along the rim | Almost 2 km | Same page | The page shows 800 m round the pin in detail |
| Steps down to Ammoudi Bay | About 278 (other sites say 200 to 350) | [Komoot](https://www.komoot.com/highlight/5724411) and travel sites | Stairways follow the mapped paths. Steps are not counted |

The height does not agree between sources. The model keeps the elevation data and says so here.

No published sizes were found for the domes, the bell tower or the windmills. They are estimated from photos.

## What the photos showed

| Part | Photo | Year |
|---|---|---|
| Three blue domes, bell tower, red cliff, the dark islet | `cc_02` | 2025 |
| Ammoudi harbour, red rock, the stairway | `cc_18` | 2016 |
| Windmills with their sails, thatched caps, the tan dome | `cc_27` | 2016 |
| Cave houses, blue doors, terraces and pools | `cc_43` | 2013 |
| Castle ruin | `cc_44` | 2013 |
| Church with three bells | `cc_21` | 2012 |

Older photos were used only for old buildings and rock.

## Decisions

- The ground comes from the open elevation tiles, then `sharpen.py` makes the cliff faces steeper.
- The rock is laid in bands of black, grey, red, rust and tan. The bands follow photos, not a geology map.
- Windmill sails stand still.
- Visitors stand and walk on lanes, courts and the castle platform, not on roofs.
