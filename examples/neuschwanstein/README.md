# Neuschwanstein Castle, Bavaria

![Neuschwanstein as a miniature: the red gatehouse in front, the white Palas and its towers behind, with the Alpsee and Hohenschwangau in the distance](media/hero.jpg)

This interactive example uses a 1,200 m detailed map and an 8.5 km outer ring. The castle hill and the valley stand on Bavaria's 1 m laser survey. The houses below (1,628 building parts, up to 3.2 km away) come from the state's 3D building survey, with their real heights and roof shapes.

`castle.py` models the castle by hand: the Palas with its two-storey loggia, stepped blind arcade and corner turrets, the 65 m north tower, the square tower, the Kemenate, the Knights' House and the red gatehouse. Window rows, bands and columns were read off dated photos. `kit.py` holds the masonry helpers it uses: walls with openings cut out, arches, corbels, battlements and roofs.

`ridge.py` builds the rock, the two courts, the gate terrace on its buttressed wall, the stairs and the paths from the survey. The pale outline in the paving of the upper court marks the keep and chapel that were planned and never built.

`landmark.py` plants about 76,000 trees on the mapped woods, up to the walls. `lodtown.py` draws the surveyed houses in plaster and tile and takes the matching map outlines out, so no house is drawn twice.

The [measurement report](ACCURACY.md) compares three heights with published figures. The [research notes](RESEARCH.md) give the sources and say what is estimated.

## Rebuild

Copy the folder to a working directory. From the PlaceForge repository, substitute the path to that copy for `P`.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
(cd P && mkdir -p data/dgm1 data/lod2 && while read -r f u; do curl -o "data/$f" "$u"; done < data/urls.txt)
python3 P/prep_survey.py
python3 bin/pf web P
python3 bin/pf shot P hero
```

The third line downloads 22 survey tiles. `prep_survey.py` (needs numpy, scipy and Pillow) puts the survey heights into `map/terrain.json` and writes `data/dem1.npz` and `data/lod2.json` again; copies of both are included.

Open `P/web/index.html`. The page loads Three.js from a CDN. The [reference list](CREDITS.md) names the photos used for research. This example covers the interactive viewer only.

## Known gaps

- The mountains beyond the village are smooth hills without rock faces.
- Marienbrücke, the bridge over the gorge, is missing.
- Hohenschwangau Castle appears as plain survey blocks.
- `pf inspect` lists 20 spots where two castle parts run into each other, such as a tower set into a wall.

Map data © OpenStreetMap contributors. Ground and building survey: Bayerische Vermessungsverwaltung, www.geodaten.bayern.de, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), changed. Outer relief: AWS Terrain Tiles (Mapzen / Tilezen). The colours in `data/murals.json` were sampled from a photo by Diego Delso and are under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
