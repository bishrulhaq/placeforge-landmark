# Château Frontenac, Québec City

![Château Frontenac in snow, seen from over the river: the copper roofs, the central tower and the Dufferin Terrace](media/hero.jpg)

The page shows full detail within 1,000 m and simple buildings out to 8 km. The ground under the hotel and the old town comes from Canada's 1 m laser survey. The hotel's roofs and chimneys were measured from the survey's laser points. The 1,040 houses around it take their walls and roof slopes from the survey too.

The page opens in today's season in Québec. In winter there is snow on the roofs, ice on the St Lawrence and people on the toboggan slide. In summer the slide is gone and the flower beds are out.

![The hotel, the Governors' Garden and the terrace in summer](media/diorama.jpg)

## What each file does

`hotel.py` and `wings.py` model the hotel by hand: the central tower, the round tower over the river, the wings round the courts, the entrance on rue Saint-Louis and the copper roofs with their dormers. Rows of windows, stone bands and gables were measured on dated photos. `kit.py` holds the masonry helpers.

`terrace.py` builds the Dufferin Terrace with its railing, six kiosks, cannons and the Champlain monument. It also moves the funicular cars down to Petit-Champlain. `forecourt.py` is the paved ground between the hotel and the monument.

`slide.py` is the toboggan slide, with three iced lanes and sleds going down. It stands in winter only.

`town.py` draws the surveyed houses. The best known buildings are modelled by hand: the Price Building, the old post office, City Hall, the basilica, Holy Trinity, Notre-Dame-des-Victoires, the Parliament and the city gates. The tower clocks show the time in Québec. `street.py` adds doors, shop fronts and lanterns in Place Royale and Petit-Champlain.

`river.py` makes the cliff, the city walls, the quays and the ferry to Lévis, which crosses on its mapped route.

![The hotel from Place d'Armes on a snowy day, with the flags of Québec](media/place-darmes.jpg)

The [measurement report](ACCURACY.md) compares the height with published figures. The [research notes](RESEARCH.md) give the source for each part and say what is estimated.

## Rebuild

Copy the folder to a working directory. From the PlaceForge repository, substitute the path to that copy for `P`.

```sh
python3 bin/pf map P
gunzip -c P/data/terrain.json.gz > P/map/terrain.json
python3 bin/pf assets P
python3 bin/pf web P
python3 bin/pf shot P hero
```

The second line puts the survey heights in place. `prep_terrain.py` and `tools/prep_town.py` made the ground and the houses from the survey rasters, which are too large to include. The research notes link to the source.

Open `P/web/index.html`. The page loads Three.js from a CDN. The [reference list](CREDITS.md) names the photos used for research. This example covers the interactive viewer only.

## Known gaps

- The windows of the Claude-Pratte wing follow the rhythm of the other wings, since few photos show them.
- Only one wall of the inner court is in a licensed photo. The others are estimated.
- Place d'Armes is dim at night, because its lamps are not modelled.
- A few steep slopes stay green in winter.
- The frame rate has not been tested on a phone.

Map data © OpenStreetMap contributors. Ground and building survey: Natural Resources Canada, CanElevation Series, changed. Contains information licensed under the [Open Government Licence - Canada](https://open.canada.ca/en/open-government-licence-canada). Outer relief: AWS Terrain Tiles (Mapzen / Tilezen).
