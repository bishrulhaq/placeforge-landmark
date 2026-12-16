# Washington Monument, Washington, DC

![Washington Monument above the National Mall](media/hero.jpg)

This interactive example uses a 1 km detailed map and a 4 km outer ring. The model includes two marble colors, a narrow transition band, the pyramidion with eight observation windows, the east entrance and the circle of flags. The [measurement report](ACCURACY.md) covers the height, shaft and width at the observation level. The [research notes](RESEARCH.md) identify estimated details.

## Rebuild

Copy the folder to a working directory. From the PlaceForge repository, substitute the path to that copy for P.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 bin/pf web P
python3 bin/pf shot P hero
python3 bin/pf inspect P --no-views
```

Open P/web/index.html. The page loads Three.js from a CDN. The model needs no source photos to rebuild. The [reference list](CREDITS.md) records the images used for research. This example covers the interactive viewer only.

Map data © OpenStreetMap contributors. Elevation from the USGS 3D Elevation Program.
