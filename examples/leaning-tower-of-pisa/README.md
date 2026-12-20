# Leaning Tower of Pisa, Pisa

![The Leaning Tower, the Cathedral and the Baptistery on Piazza dei Miracoli](media/hero.jpg)

This interactive example uses an 800 m detailed map and a 3.2 km outer ring on AWS Terrain Tiles elevation.

The tower has its sunken marble basin, the 15-arch blind ground arcade with the bronze door, six open galleries of 30 columns each, the rail on the top gallery, and the narrower 12-arch belfry with seven bells. It leans 3.97°, and the belfry is straighter than the shaft, as the medieval builders left it.

`monuments.py` models the rest of the square at its mapped outlines: the Cathedral (Latin cross, four gallery tiers on the west front, banded marble, elliptical dome), the Baptistery (arcade, loggia, Gothic gables, a dome that is red tile on one side and lead on the other), the Camposanto and the crenellated city wall. `neighbours.py` lays the lawn and the stone paths from `data/piazza.json`.

`town.py` draws the old town as Pisa: plaster houses of two to four storeys in ochre, cream and salmon under terracotta roofs, with windows and doors as geometry near the square. It replaces the engine's generic blocks for this project and caps the few taller mapped buildings, which is an editorial choice.

The [measurement report](ACCURACY.md) checks six published dimensions. The [research notes](RESEARCH.md) record the sources and say which details are estimated.

## Rebuild

Copy the folder to a working directory. From the PlaceForge repository, substitute the path to that copy for `P`.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 bin/pf web P
python3 bin/pf shot P piazza
python3 bin/pf inspect P --no-views
```

Open `P/web/index.html`. The page loads Three.js from a CDN. The model needs no source photos to rebuild. `data/piazza.json` is included; `python3 P/prep_piazza.py` (needs shapely) makes it again from the map. The [reference list](CREDITS.md) records the images used for research. This example covers the interactive viewer only.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen).
