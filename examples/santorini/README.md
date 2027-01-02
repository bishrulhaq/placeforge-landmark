# Oia, Santorini

![Oia as a miniature by day, in autumn, in rain and at night](media/looks.webp)

White houses on the rim of the caldera, three blue domes with their bell tower, windmills, the castle ruin at the west end and the small harbour of Ammoudi under the red cliff.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
cp P/map/terrain.json P/map/terrain_raw.json
python3 P/sharpen.py
python3 bin/pf assets P
python3 bin/pf web P
python3 P/extras.py
```

The open elevation tiles round the cliff into one smooth slope. `sharpen.py` cuts it into steeper rock faces, by eye from photos.

`extras.py` makes the page open in clear weather with a deeper blue sky.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The houses, churches, windmills, castle, cliff rock and boats |
| `sharpen.py` | Steepens the cliff in the elevation data |
| `extras.py` | Sets the clear weather and blue sky in the exported page |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Houses are built from simple parts. Only a few of the churches are shaped from photos. The rest of the village is typical, not house by house.
- Many houses on the cliff are filled in where the map has none.
- The cliff is sharpened by hand, so its exact shape is not surveyed.
- The far caldera wall is steepened by hand and has a ragged foot. It still looks flatter than in photos.
- Terraces are made by rule, so they look more regular than the real ones.
- Shadows on the white walls are weaker and less blue than in photos.
- The three-dome view is placed by eye, not surveyed.
- Oia has no snow in the season menu.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
