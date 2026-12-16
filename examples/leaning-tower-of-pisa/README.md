# Leaning Tower of Pisa, Pisa

![Leaning Tower of Pisa on Piazza dei Miracoli](media/hero.jpg)

This interactive example uses an 800 m detailed map and a 3.2 km outer ring on AWS Terrain Tiles elevation. The model includes the sunken circular *catino* basin, the 15-arch blind ground arcade with bronze entrance door, six 30-column open colonnade galleries, the top gallery safety rail, the narrower 12-arch belfry with seven bronze bells, and the subtle banana curve from medieval tilt-correction attempts (3.97° overall lean, straighter ~2.2° belfry). Beside it, `neighbours.py` restores the 18 mapped OpenStreetMap green lawns of Piazza dei Miracoli and models the Romanesque Pisa Cathedral (Duomo). The [measurement report](ACCURACY.md) checks three published dimensions. The [research notes](RESEARCH.md) record sources and architectural details.

## Rebuild

Copy the folder to a working directory. From the PlaceForge repository, substitute the path to that copy for `P`.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 bin/pf web P
python3 bin/pf shot P hero
python3 bin/pf inspect P --no-views
```

Open `P/web/index.html`. The page loads Three.js from a CDN. The model needs no source photos to rebuild. This example covers the interactive viewer only.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen).
