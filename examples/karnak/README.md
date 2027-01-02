# Karnak, Luxor

![Karnak as a miniature by day, at sunset, in watercolour and at night](media/looks.webp)

The Precinct of Amun-Re, with the Great Hypostyle Hall and its 134 columns. The 12 columns down the middle are 21 m high.

The pictures come from the interactive page. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
python3 P/carve.py P
```

Run `carve.py` again after every `pf web`. It adds the carved stone, the weathering and the flagstones to the page. The browser draws them itself, so the download stays small.

The ground is flat, which suits the Nile valley. `pf terrain` was not used.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The temple, its walls, lake, sphinxes and palms |
| `carve.py` | Stone surfaces added to the finished page |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | Figures, sources and what was decided by eye |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The carving is made of abstract marks, cartouche ovals and figures in outline. It is not real writing and does not copy any real scene.
- Colour on the columns is a light suggestion of the paint that is left.
- The mudbrick enclosure wall was traced by eye.
- Heights of most walls and later pylons are estimates. Their broken tops and fallen blocks are made up.
- Rows of stored blocks, paths, ropes, signs and scrub are placed by eye.
- The fields west of the Nile are placed by eye. The map data has none there.
- Many small chapels are plain ruined walls. The precincts of Mut and Montu are not modelled.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
