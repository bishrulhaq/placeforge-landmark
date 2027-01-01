# Church of Saint George, Lalibela

![The church as a miniature by day, in rain, in snow and at night](media/looks.webp)

A church about 12 m high, cut down into solid red rock. Its roof is a cross that sits level with the ground around it.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.
Snow does not fall in Lalibela. The snow picture only shows the season switch.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder,
except `prep.py`, which you run from inside `P`.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 bin/pf relief P
(cd P && python3 prep.py)
python3 bin/pf assets P
python3 bin/pf web P
```

`prep.py` flattens the ground by the church, sets the level inside the pit and takes the church outline off the map.
If you fetch the map again, delete `map/osm_orig.json` and `map/terrain_orig.json` before you run it.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `landmark.py` | The church, pit, trench, rock and houses |
| `prep.py` | Gets the map and ground ready for the pit |
| `kit22.py` | Shared helpers |
| `place.json` | The scene: pin, radius, colours, `facts`, views |
| `RESEARCH.md` | Figures and their sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The pit and trench shapes are judged from photos. No survey was used.
- The rock looks smoother than the real rock, and the lichen is less fine.
- The people are stock figures and do not wear local dress.
- The inside is not modelled.
- The other churches of Lalibela are not modelled in detail.
- The trees and grass further out may be thicker and greener than in the dry season.
- The change from bare rock to grass round the pit looks patchy from above.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
