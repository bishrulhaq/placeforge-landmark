# Angkor Wat, Siem Reap

![Angkor Wat as a miniature by day, near sunset, in rain and at night](media/looks.webp)

The central tower reaches 65 m, with four lotus bud towers round it on the top level. The model has the three galleries,
the libraries, the causeway with its naga rails, the two ponds, the outer wall with its gates, and the wide moat.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.
It never snows in Siem Reap, so the page has no season choice. Rain is there because the place has a wet season.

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
| `landmark.py` | The temple, causeway, walls, ponds, palms and woods |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | The figures and where they come from |
| `CREDITS.md` | The reference photos and their licences |

`landmark.py` reads `map/osm.json`, so run `pf map` first. If the map has changed since this example was made,
small things near the paths and buildings inside the moat may differ.

## Known gaps

- The carvings are not modelled. Courses, mouldings and gables stand in for them.
- The inside is not modelled.
- The towers are smoother than the real stone, and broken parts are simplified.
- The corner tower height and the level heights are estimates from photos.
- Only the height of the central tower is measured on the built model. The plan sizes are the design figures the
  model is built to. The check does not measure them again.
- The sky is paler than in the reference photo. The viewer sets the sky colour and the number of clouds.
- The trees are placed by rule, and the present day monastery buildings are left out.
- At night the model has a bright moon and added floodlights. The real temple is closed and mostly dark at night.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
