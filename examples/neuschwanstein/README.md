# Neuschwanstein Castle, Bavaria

![Neuschwanstein in snow: the red gatehouse in front, the white Palas and its towers behind, forest all round](media/hero.jpg)

[Open the live page](https://bishrulhaq.com/demos/neuschwanstein-3d.html)

The page shows full detail within 1,200 m, simple buildings out to 8.5 km and the real mountains out to 28 km. The castle hill and the valley stand on Bavaria's 1 m laser survey. The houses below (1,624 of them, up to 3.2 km away) come from the state's 3D building survey, with their real heights and roof shapes.

The page opens in today's season in Bavaria: snow and a frozen Alpsee from December to March, autumn colour in October and November, green for the rest of the year.

![The same castle as a miniature in summer](media/diorama.jpg)

## What each file does

`castle.py` models the castle by hand: the Palas with its two-storey loggia, stepped blind arcade and corner turrets, the 65 m north tower, the square tower, the Kemenate, the Knights' House and the red gatehouse. Window rows, bands and columns were read off dated photos. The clock in the lower court shows the time in Bavaria. `kit.py` holds the masonry helpers: walls with openings cut out, arches, corbels, battlements and roofs.

`ridge.py` builds the rock, the two courts, the gate terrace on its buttressed wall, the stairs and the paths from the survey. The pale outline in the paving of the upper court marks the keep and chapel that were planned and never built.

`gorge.py` cuts the Pöllat gorge behind the castle from the same survey, with its stream and the waterfall. `marienbruecke.py` puts the iron bridge across it, 83 m above the pool, with people at the railing.

`hohenschwangau.py` is the yellow castle over the village, 1 km away. `movers.py` runs the Tegelberg cable car, the rowing boats on the Alpsee and the paragliders. The boats stay in when the lake is frozen.

`landmark.py` plants about 77,000 trees on the mapped woods, up to the walls. `lodtown.py` draws the surveyed houses in plaster and tile and takes the matching map outlines out, so no house is drawn twice.

![Marienbrücke over the Pöllat gorge in winter](media/marienbruecke.jpg)

The [measurement report](ACCURACY.md) compares three heights with published figures. The [research notes](RESEARCH.md) give the sources and say what is estimated.

## Rebuild

Copy the folder to a working directory. From the PlaceForge repository, substitute the path to that copy for `P`.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
(cd P && mkdir -p data/dgm1 data/lod2 && while read -r f u; do curl -o "data/$f" "$u"; done < data/urls.txt)
python3 P/prep_survey.py
python3 P/gorge.py
python3 bin/pf relief P
python3 bin/pf assets P
python3 bin/pf web P
python3 bin/pf shot P hero
```

The third line downloads 22 survey tiles. `prep_survey.py`, `gorge.py` and `pf relief` need numpy, scipy and Pillow: `pip install numpy scipy pillow`. The first script puts the survey heights into `map/terrain.json` and writes `data/dem1.npz` and `data/lod2.json`; the second writes `data/gorge.npz`. Copies of all three files are included.

Open `P/web/index.html`. The page loads Three.js from a CDN. The [reference list](CREDITS.md) names the photos used for research. This example covers the interactive viewer only.

## Known gaps

- The horse carriages that take visitors up the hill are missing, because no free model looked right.
- The survey shows the waterfall dropping about 47 m in steps. The map gives 30 m, probably for the last drop only.
- Parts of the north side of the castle are estimated, since no photo in the set shows them.
- The frame rate has not been tested on a phone.

Map data © OpenStreetMap contributors. Ground and building survey: Bayerische Vermessungsverwaltung, www.geodaten.bayern.de, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), changed. Outer relief: AWS Terrain Tiles (Mapzen / Tilezen). Land cover: ESA WorldCover 2021, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), contains modified Copernicus Sentinel data. The colours in `data/murals.json` were sampled from a photo by Diego Delso and are under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
