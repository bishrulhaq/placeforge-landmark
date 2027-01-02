# Hawa Mahal, Jaipur

![Hawa Mahal as a miniature by day, in rain, at sunset and at night](media/looks.webp)

The five-storey pink front of 1799 on the bazaar road, with its honeycomb of bay windows. The model has the
street front, the two towers, the side ranges, the cream back with its courtyards, roof terraces, railings, small
domed kiosks and ramp, the pink bazaar, the old city round it and the great sundial of Jantar Mantar.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 P/flat_city.py
python3 bin/pf relief P
python3 bin/pf assets P
python3 P/lots.py
python3 bin/pf web P
```

Run `lots.py` again after every new map fetch. The town is laid flat because the open height tiles are noisy
there. The hills further out keep their shape.

The parked motorbikes and scooters are optional. Download the two models listed in [CREDITS.md](CREDITS.md) as
GLB files into `P/assets/models/`, named `motorbike.glb` and `scooter.glb`.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `landmark.py` | The Hawa Mahal |
| `neighbours.py` | Bazaar, sundial, City Palace tower, railing, rickshaws, people and their clothes |
| `shape.py` | The drawing kit for walls, arches, screens and domes |
| `lots.py` | Lays out the shops, fills the blocks with houses and plants trees |
| `flat_city.py` | Flattens the town in the height data |
| `kit22.py` | Shared helpers for lofts and boxes |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | The figures and where they come from |
| `CREDITS.md` | Reference photos, models and data |

## The old city round the palace

The map has few buildings behind and beside the palace. Photos show houses built wall to wall with many big trees.
So `lots.py` fills the empty blocks between the mapped streets by rule: flat-roofed pink, cream and grey houses,
some with a room on the roof, narrow lanes and trees. No house goes on a mapped street, building or open area.
These houses and trees look plausible, but they are not the real ones. `lots.py` writes them into the map file of
your own copy and keeps the mapped footprints apart, so you can run it again.

## Height and width

The figure usually given is 15 m. We measured about 18.7 m to the tallest finial and 24 m across from a photo.
The 15 m matches the roof of the fourth storey. See [RESEARCH.md](RESEARCH.md).

## Known gaps

- It does not have all 953 small windows.
- Sizes of parts come from photos. No measured survey was used.
- The courtyards are laid out by eye. The inside is not modelled.
- Shops, houses and most trees are made by rule in the local style. They are not real buildings.
- People wear simple shapes for saris, kurtas and turbans, with no folds or patterns.
- Traffic is cut on one lane for a short stretch in front of the street camera.
- The auto-rickshaws are parked and have no drivers.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
