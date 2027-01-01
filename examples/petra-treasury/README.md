# The Treasury (Al-Khazneh), Petra

![The Treasury as a miniature by day, in the rain, in snow and at night](media/looks.webp)

A tomb front 39.1 m high and 25.3 m wide, carved back into a sandstone cliff in Jordan about 2,000 years ago.
The cliffs round the court and the end of the Siq, the narrow gorge that leads to it, are built as real shapes.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 P/make_terrain.py
python3 bin/pf assets P
python3 bin/pf web P
python3 P/rockpaint.py
```

`make_terrain.py` is needed. The open elevation tiles are far too coarse for a gorge, so it lays the canyon floor
itself. It needs numpy. If you fetch the terrain again, delete `P/map/terrain.raw.json` first.

`rockpaint.py` paints the banded sandstone into the page. Run it after every `pf web`.

Then open `P/web/index.html`. The Siq button gives the famous view through the gorge.

## Files

| File | What it is |
|---|---|
| `canyon.py` | The shape of the court and the Siq, from map lines |
| `rock.py` | Turns that shape into cliffs |
| `make_terrain.py` | Fits the ground to the canyon |
| `landmark.py` | The facade, the cliffs, camels, candles and people |
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `assets/assets.json` | The downloaded models and their licences |
| `RESEARCH.md` | Figures and sources |
| `CREDITS.md` | Reference photos and their licences |

## Known gaps

- The carved figures are rough lumps. On the real front they are badly worn too, but they have more shape.
- The column capitals and friezes are much simpler than the real carving.
- The rock is smoother than real sandstone, with none of its bright swirls of colour, and it can look patchy close up.
- Cliff heights are judged by eye from photos. They are not surveyed.
- The inside chambers are not modelled.
- Snow is rare in Petra. The snow picture in the strip shows the look, not a usual day.
- Candles glow at night, after the Petra by Night shows. By day you can just see the small bags on the sand.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
