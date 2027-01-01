# Giza Pyramids, Giza

![Giza Pyramids as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The three great pyramids with their stone courses, the Sphinx, the causeways, the tombs and the village at the edge of the plateau.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Measured against the published figures

| What | Published | Model |
|---|---|---|
| Great Pyramid, height now | 138.5 m | 138.5 m |
| Great Pyramid, base | 230.3 m | 230.3 m |
| Great Pyramid, stone courses | 203 | 203 |
| Khafre, height now | 136.4 m | 136.4 m |
| Menkaure, height now | 61.0 m | 61.0 m |
| Sphinx, length | 73.0 m | 73.7 m |
| Sphinx, height | 20.0 m | 20.3 m |

From `pf verify`. The sources are in `place.json` under `facts`.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 P/map/level_site.py
python3 P/map/trim.py
python3 bin/pf assets P
python3 bin/pf web P
```

Run `map/trim.py` again after every `pf map`. `sphinx_sculpt.py` rebuilds `sphinx_mesh.npz` and needs numpy; the finished mesh is included.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `landmark.py` | The landmark |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `neighbours.py` | The buildings and sights around it |
| `gizalib.py` | Shared helpers for stone courses |
| `sphinx.py` | Puts the Sphinx in place |
| `sphinx_sculpt.py` | Shapes the Sphinx |
| `sphinx_mesh.npz` | The finished Sphinx mesh |
| `map/level_site.py` | Shapes the plateau and the valley edge |
| `map/trim.py` | Moves the mapped ruins out of the plain buildings |
| `RESEARCH.md` | Published figures and sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The elevation tiles are coarse, so the ground was levelled under each monument by script.
- The Sphinx is about 1 m wider at the haunches than published (20.1 m against 19 m).

Map data © OpenStreetMap contributors.
Elevation: AWS Terrain Tiles (Mapzen / Tilezen). The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
