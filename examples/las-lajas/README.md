# Las Lajas Sanctuary, Colombia

![Las Lajas Sanctuary as a miniature by day, in rain, in the evening and at night](media/looks.webp)

A grey and white church on a bridge across the gorge of the Guáitara river, near Ipiales. It is a working church and a
place of pilgrimage. It is near the equator and does not snow, so no snow picture is shown.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
cp P/map/osm.json P/map/osm_orig.json
cp P/map/terrain.json P/map/terrain_srtm.json
python3 P/prep.py
python3 bin/pf assets P
python3 bin/pf web P
```

`prep.py` needs numpy, and must be run from inside `P`.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `terr.py` | The gorge: the open height data with a canyon cut into it |
| `prep.py` | Writes the ground and the map the build uses |
| `church.py` | The church and the bridge (meshes named `LL_`) |
| `landmark.py` | The canyon walls, river, paths, shops, trees and pilgrims |
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | Figures, sources and what is estimated |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Published heights (bridge 50 m, 100 m in all) do not fit the photos. The model uses 30 m and 75 m.
- The spire's height is read from two photos. It could be a few metres out.
- The open height data cannot see the gorge, so its shape is read from photos.
- The paintings over the doors are plain muted patches of colour. The carved figures are simple.
- The inside is not modelled.
- The village shops are typical ones, not the real ones.
- The night lighting is a plain warm floodlight. The real colours were not checked against a photo.
- The waterfalls are thin and faint, and their places are approximate.
- The low path by the river is left out.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen). The reference photos are listed
in [CREDITS.md](CREDITS.md) and are not in this repo.
