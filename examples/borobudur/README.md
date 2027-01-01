# Borobudur, Indonesia

![Borobudur as a miniature by day, in rain, in hazy early light and at night](media/looks.webp)

A 9th century Buddhist monument in Central Java. It has five square levels and three round ones, 72 openwork stupas
and one large plain stupa on top, 35.4 m above the ground.

The pictures come from the interactive page in the diorama look. It does not snow here, so the four pictures show
a dry day, rain, hazy early light and night. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf terrain P --far 12000
python3 P/clean_terrain.py
python3 bin/pf relief P
python3 bin/pf web P
```

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The landmark |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `clean_terrain.py` | Takes the monument out of the height tiles |
| `RESEARCH.md` | Figures and their sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Relief panels are a shallow rhythm of stone, not carved pictures. Seated figures are small simple shapes.
- The hidden base with its 160 reliefs is not shown.
- Level heights are judged from photos, not surveyed.
- Gates, lions and water spouts are simplified.
- Night lighting is a soft glow chosen for the look, not the real floodlights.
- Rice fields are not drawn as paddies. They show only as open green land.
- The carved corner at the south-east foot, where part of the hidden base is open, is not shown.
- Two small road bridges over the river, outside the detailed area, have no deck in the scene.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles. Land cover: ESA WorldCover 2021 (CC BY 4.0,
contains modified Copernicus Sentinel data). The reference photos are listed in [CREDITS.md](CREDITS.md) and are not
in this repo.
