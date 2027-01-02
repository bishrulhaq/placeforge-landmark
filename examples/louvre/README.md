# The Louvre, Paris

![The Louvre as a miniature by day, in autumn, in snow and at night](media/looks.webp)

I. M. Pei's glass pyramid stands 21.6 m high in the middle of the Cour Napoleon, with the old palace on three sides. The model has
the pyramid's net of diamonds and triangles, the three small pyramids, the pools and fountains, the arcades and slate domes of the
palace, the Cour Carree, the Carrousel arch, the Seine and its bridges, and the queue at the door.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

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
| `kit22.py` | Shared helpers for lofts and bars |
| `landmark.py` | The pyramids, the palace and the arch |
| `neighbours.py` | The bridges over the Seine |
| `town.py` | The streets round the Louvre as Paris houses |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | Figures and their sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The carving on the palace is much simpler than the real one. Statues are plain shapes with no faces.
- Storey and dome heights are estimated from photos.
- The entrance hall is really below ground. It is shown at court level.
- The museum rooms are not modelled.
- The Carrousel arch has no carved reliefs.
- City buildings are mapped outlines with typical Paris walls and zinc roofs.

Map data © OpenStreetMap contributors. Elevation: IGN RGE ALTI. The reference photos are listed in [CREDITS.md](CREDITS.md) and are
not in this repo.
