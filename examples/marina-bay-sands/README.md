# Marina Bay Sands, Singapore

![Marina Bay Sands as a miniature by day, in autumn, in snow and at night](media/looks.webp)

Three hotel towers of 193 m under a 340 m SkyPark. The tower corners and the SkyPark outline are mapped footprints. The splayed legs, the hull and the lotus-shaped museum were read off photos.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The landmark |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- `check movers` still finds 2 vehicle positions in the water.
- Snow never falls in Singapore. The page offers it because `web.seasons` asks for it.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
