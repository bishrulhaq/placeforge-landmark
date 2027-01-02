# Shwedagon Pagoda, Yangon

![Shwedagon Pagoda as a miniature by day, in rain, at sunset and at night](media/looks.webp)

The gilded stupa rises 99 m above a marble platform on Singuttara Hill. Small stupas, shrines and halls with
tiered roofs stand round it, and four covered stairways climb the hill.

The pictures come from the interactive page. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 bin/pf assets P
python3 bin/pf web P
```

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `landmark.py` | The stupa, the platform, the halls and the stairways. It also flattens the hilltop |
| `neighbours.py` | The Maha Wizaya Pagoda across the road and the small footbridges, kept simple |
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `place.json` | The scene: pin, radius, platform outline, colours, `facts` |
| `RESEARCH.md` | The published figures and what was estimated |
| `CREDITS.md` | The reference photos and their licences |

## How it is put together

The small stupas and the tall pyatthat spires repeat hundreds of times. Each kind is modelled once and the page
draws the copies from that one model. `landmark.py` also gives the standard visitor figures a longyi, the long
wrapped skirt, and bare feet.

## Known gaps

- The halls stand on their mapped footprints, but their roofs are made by rule. They are not portraits of each hall.
- Carving, mosaic, gold plates and jewels are shown simply.
- The images of the Buddha and the guardian lions are small plain shapes.
- Visitors are a few standard figures with a plain longyi. Their faces and shirts are simple.
- The platform outline is drawn from the photographed guide map and the map data, not from a survey.
- The hill comes from open elevation tiles. The flat top was levelled by hand.
- Karaweik hall on Kandawgyi Lake is about 2 km away, outside the map radius.
- Building interiors are not modelled.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen). The reference photos are
listed in [CREDITS.md](CREDITS.md) and are not in this repo.
