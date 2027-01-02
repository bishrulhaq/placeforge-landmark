# Wat Arun, Bangkok

![Wat Arun as a miniature by day, in rain, at sunset and at night](media/looks.webp)

The Temple of Dawn stands on the west bank of the Chao Phraya. Its central prang is 66.8 m high here, with four
smaller prangs at the corners and four small pavilions between them. Across the river are Wat Pho and part of the
Grand Palace.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is flat, and no terrain data was used.

`place.json` lists tiny boxes that remove mapped buildings which this project draws itself. They were worked out from
the map as it was when this was made, by the rules in `roofs.py`. If the map has changed since, a building may show
twice.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The prangs, the pavilions, stairs, screens and small figures |
| `neighbours.py` | The court wall, the halls, Wat Pho's chedis, the river wall, trees, paving and boats |
| `roofs.py` | Which mapped buildings get a Thai roof |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Figures, sources and why this height |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Published heights run from about 67 m to 86 m. This model uses 66.8 m, which is nearest to what the photos show.
- The corner prangs stand 45 m apart, a little wider than on the map (41.7 m), to match the shape in photos. Their
  height of 31.5 m comes from photos.
- The porcelain flowers are small flat shapes in bands. The real ones are in relief and all differ.
- Trees, paving and small pavilions in the temple grounds are placed by eye.
- Figures of bearers and riders are plain and small.
- The roofs of the halls follow one pattern. Their real carvings are not modelled.
- The insides are not modelled.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
