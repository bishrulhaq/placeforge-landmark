# Potala Palace, Lhasa

![The Potala Palace as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The White Palace and the Red Palace stand on the Red Hill, about 117 m above the city. The model has the leaning
walls, the black window frames, the dark red friezes, the gilded roofs, the long stair ramps, the walled Zhol village
and the bare mountains round the valley.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf terrain P
python3 P/hill.py
python3 bin/pf relief P
python3 bin/pf web P
```

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The palace, the stairs, the village and the hill's rocks and bushes |
| `neighbours.py` | The memorial on the square to the south |
| `hill.py` | Shapes the Red Hill in the terrain file |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Figures, sources and what is estimated |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Block sizes were read from photos. They are estimates.
- The hill is shaped by eye. It is not a survey.
- The back of the palace has less detail than the front.
- Silk hangings, carvings and gilded ornament are simple shapes.
- The inside is not modelled.
- The Zhol houses use mapped outlines. Their heights are typical, not measured.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles. Land cover: ESA WorldCover 2021 (CC BY 4.0).
The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
