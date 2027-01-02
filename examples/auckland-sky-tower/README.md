# Sky Tower, Auckland

![Sky Tower as a miniature by day, in autumn, in rain and at night](media/looks.webp)

The tower is 328 m tall. It stands on eight legs beside the Waitematā Harbour.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 P/fix_terrain.py P
python3 bin/pf assets P
python3 bin/pf web P
python3 P/fix_page.py P
```

`fix_terrain.py` lowers the Viaduct basins to harbour level, because the elevation survey reads the quays and
boats there as ground. The last line works round two limits of the viewer. It opens the page in clear weather and lets you see
Rangitoto, 11 km away.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The tower |
| `neighbours.py` | The Harbour Bridge, Rangitoto, ferries, yachts and a footbridge |
| `bridge.json`, `rangitoto.json` | The bridge's line and the island's heights. Copy both into `P/map/` |
| `fix_terrain.py` | Brings the Viaduct basins down to harbour level |
| `fix_page.py` | Opens the page in clear weather with a far horizon |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | The figures and where they come from |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The heights of the pod's rings come from the map. No published drawing gives them.
- The legs are judged from photos taken from below.
- The tower's night colours change in real life. The page shows one of them, blue.
- Yachts are placed by rule. Their number and places are not surveyed.
- The Harbour Bridge has no traffic.
- City buildings are mapped outlines with typical colours.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles. The reference photos are listed in
[CREDITS.md](CREDITS.md) and are not in this repo.
