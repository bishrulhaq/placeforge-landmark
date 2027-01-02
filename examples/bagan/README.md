# Bagan, Myanmar

![The Ananda Temple at Bagan as a miniature by day, in rain, at sunset and at night](media/looks.webp)

The Ananda Temple stands 51 m high in the middle of a plain full of brick temples. The page also has
Thatbyinnyu, Shwesandaw, Dhammayangyi, Sulamani, Htilominlo, Gawdawpalin and about 1,500 smaller
temples on their mapped places.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 P/map_split.py
python3 bin/pf assets P
python3 P/skyline.py
python3 bin/pf web P
python3 P/web_extras.py
```

`map_split.py` takes the temples and earth tracks out of the map so the model can build them itself.
`skyline.py` works out the line of the far western hills from public height data and writes
`map/skyline.json`. `web_extras.py` adds more balloons, a light morning haze, a thin low mist, those
hills, and stands the trees a little lower in the ground. Run it after every `pf web`.

The ground is flat, which suits the plain.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The temples, tracks, fields and trees |
| `map_split.py` | Sorts the map into temples, houses and tracks |
| `web_extras.py` | Balloons, mist and far hills on the finished page |
| `skyline.py` | The line of the far hills from height data |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Sizes, sources and gaps |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Only the Ananda is modelled in fine detail. The small temples take six general shapes.
- Carvings, tiles and statues are simplified.
- The heights of several temples are judged from photos.
- The river banks are missing. The far hills are only a flat outline.
- The mist is thin flat layers. It shows only when you look from above.
- Balloons really fly only from about October to April. The page shows them all year.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
