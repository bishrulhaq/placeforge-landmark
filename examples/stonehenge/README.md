# Stonehenge, Wiltshire

![Stonehenge as a miniature by day, in winter, in snow and at night](media/looks.webp)

The ruin as it stands today, stone by stone: 17 stones and 6 lintels of the outer circle, three whole trilithons, the
tall stone 56 with its peg, the fallen stones, the small bluestones and the leaning Heel Stone. Round it are the bank and
ditch, the visitor path, burial mounds, fields, sheep and the A303 road.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run the `bin/pf` commands from the PlaceForge
folder and `prep.py` from inside `P`.

```sh
python3 bin/pf map P
python3 bin/pf terrain P --source terrarium
(cd P && python3 prep.py)
python3 bin/pf assets P
python3 bin/pf web P
python3 P/postweb.py
```

`prep.py` leaves out a road tunnel that is on the map but was never built. The barrows, fields and woods come from
`land.json`, which is already here.

`postweb.py` edits the built page. It draws the lichen and the turf, sets the stones into the grass and lights them at
night. Run it once after every `pf web`. Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `stones_plan.py` | The outline and number of every stone, traced from a published plan |
| `landmark.py` | The stones, the earthworks and the land round them |
| `land.json` | Barrows, fields and woods from OpenStreetMap |
| `prep.py` | Map clean up |
| `postweb.py` | Stone skin, turf, shadows and night light on the page |
| `kit22.py` | Shared helpers |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Sources, figures and what is estimated |
| `CREDITS.md` | The plan and the reference photos with their licences |

## Known gaps

- Stone shapes above the ground plan are made by rule from photos. They are not a survey.
- The shape, chips and pits of each stone are read by eye or made by rule. Lichen and streaks are a drawn pattern.
- Carvings on the stones are not modelled.
- Many heights are estimates. `RESEARCH.md` says which.
- The ground heights are coarse (Terrarium tiles), and the bank and ditch are shallow shapes laid on top.
- Stones cast no shadows by moonlight.
- The visitor centre is outside the scene.

Map data © OpenStreetMap contributors (ODbL). Stone plan by Anthony Johnson (CC BY-SA 3.0). The reference photos are
listed in [CREDITS.md](CREDITS.md) and are not in this repo.
