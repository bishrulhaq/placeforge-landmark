# Uluru, Northern Territory, Australia

![Uluru as a miniature by day, in rain, at sunset and at night](media/looks.webp)

Uluru rises 348 m above a flat red plain, and it is 9.4 km round at the foot. Kata Tjuta stands on the western horizon, about
30 km away.

Uluru is a sacred place of the Anangu people, so this model has nobody on the rock and no climbing route (the climb closed on
26 October 2019), and the north-east face they ask visitors not to photograph closely is shown only in broad shape, with no
camera near it.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills. The third
picture shows sunset in place of snow, which does not fall here.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder. `prep.py`
needs numpy, scipy and Pillow, and fetches about 80 MB of elevation data.

```sh
python3 bin/pf map P
python3 P/prep.py
python3 bin/pf assets P
python3 bin/pf web P
```

Do not run `pf terrain`: `prep.py` writes the ground itself. Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers |
| `landmark.py` | The rock, fallen blocks, Kata Tjuta, the dunes and the desert plants |
| `prep.py` | Elevation data to ground, rock heights and Kata Tjuta |
| `map/outline.json` | The mapped outline of the rock |
| `place.json` | The scene: pin, views, colours, `facts` |
| `RESEARCH.md` | Figures and sources |
| `CREDITS.md` | Photos and data |

## Known gaps

- The rock's broad shape is a 30 m radar survey. Gullies, ribs, caves and stains are a likeness made from photos, not a survey.
- The model is 3.2 km long against a published 3.6 km.
- Close to, the edges of the water stains look jagged.
- Plants, dunes and fallen blocks are placed by rule. The plain is modelled flat.
- The sun is set to light the gullies and does not match one date.
- On a narrow phone screen the first view cuts off the two ends of the rock.
- Buildings of the Mutitjulu community, which is not open to visitors, are left out.
- Three small shelter roofs on the sunset side are left out.
