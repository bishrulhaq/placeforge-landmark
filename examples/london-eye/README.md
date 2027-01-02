# London Eye, London

![The London Eye as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The wheel is 135 m high and 120 m across, with 32 capsules. It turns once in 30 minutes and the capsules stay level.

The scene also has County Hall with its courtyards and green lantern tower, the Shell Centre tower, the newer blocks
beside it, Jubilee Gardens, the Thames with river boats, Westminster Bridge, and Big Ben with
the Palace of Westminster across the water. Big Ben's four clocks show London time. After dark the rim glows pink.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 P/flat_ground.py P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is level on purpose. The open height data treats buildings as bumps here, so `flat_ground.py` sets the
land flat and the river 5 m below it.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `landmark.py` | The wheel, the capsules, the boarding deck and the pier |
| `hall.py` | County Hall, the Shell Centre and nearby towers, the footbridge masts and Waterloo Bridge piers |
| `bb.py`, `bb_tower.py`, `bb_near.py`, `bb_palace.py` | Big Ben, the Palace and Westminster Bridge, from the Big Ben example |
| `bb_hall.json`, `palace_plan.json`, `assets/flag_union.png` | Data those files read |
| `flat_ground.py` | Makes the level ground |
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Figures and their sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Capsule size, rim sections and cable layout are read off photos, not from drawings.
- The way the wheel turns (anticlockwise seen from the river) is not confirmed by a source.
- The riders in the capsules are simple dark shapes. The capsules have no sponsor logos.
- County Hall is simpler than the real building. Its courtyards are placed by eye from photos.
- The heights of the lantern tower and the window sizes of the towers are estimates from photos.
- Waterloo Bridge is a plain deck on square piers, without its arches.
- The Palace is a lighter copy of the Big Ben example. Westminster Abbey is a plain mapped shape.
- Other buildings are mapped outlines with typical London colours.

Map data © OpenStreetMap contributors (ODbL). Open height data: AWS Terrain Tiles, used only to find the grid.
The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
