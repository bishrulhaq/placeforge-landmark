# Great Mosque of Djenné, Mali

![The Great Mosque of Djenné as a miniature by day, in dry season light, in rain and at night](media/looks.webp)

The mosque was built from sun-dried mud brick in 1906 and 1907. It stands on a platform about 75 m square and 3 m
high. The central tower of the east wall rises about 16 m above it. People of the town plaster it again every year.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.
It does not snow in Djenné, so the third picture shows rain in place of snow.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is flat on purpose. Djenné stands on a very flat flood plain. Do not run `pf terrain`.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The mosque, and the changes that turn the engine's town into a mud town |
| `neighbours.py` | Runs the market, the river canoes and the details on the houses |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Published figures, photos used, what is a guess |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The inside is not modelled.
- The number of buttresses, windows and palm sticks comes from photos by eye. It is not a survey.
- The north side follows a photo from 2003. No newer free photo of that side was found.
- Houses are mapped outlines. Their heights, doors and corner points are added by rule.
- The market, its goods, its people and the canoes are placed by rule. The people are simple low detail figures.
- River water shows one season only.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
