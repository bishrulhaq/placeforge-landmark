# Empire State Building, New York

![The Empire State Building as a miniature by day, in autumn rain, in snow and at night](media/looks.webp)

The antenna tip is 443.2 m above Fifth Avenue and the roof is 381 m. The setbacks follow the map, and the
windows, piers, winged mast, 86th floor deck and antenna are modelled as real shapes. Yellow taxis drive the
avenues. The Chrysler Building stands in the distance.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is flat. Terrain was not fetched.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The landmark, and the taxi paint |
| `neighbours.py` | The Chrysler Building |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | Figures, sources and what was done by eye |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The Fifth Avenue entrance, shop fronts and eagles are a likeness. No licensed photo of them was used.
- The model draws fewer and larger windows than the real 6,514.
- The night is white. The real top changes colour on some evenings.
- City buildings are mapped outlines and heights with typical Midtown colours.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
