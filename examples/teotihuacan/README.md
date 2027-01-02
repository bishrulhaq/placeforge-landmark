# Teotihuacan, State of Mexico

![Teotihuacan as a miniature by day, in rain, at sunset and at night](media/looks.webp)

The Pyramid of the Sun (about 65 m high), the Pyramid of the Moon (about 43 m), the Avenue of the Dead between their
platforms, and the Ciudadela with the Temple of the Feathered Serpent. Cerro Gordo stands behind the Moon.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.
Snow is not shown, because it does not lie here.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 P/fix_terrain.py
python3 bin/pf relief P
python3 bin/pf assets P
python3 bin/pf web P
```

Do not skip `fix_terrain.py`. The open elevation tiles count both pyramids as hills, so the ground has to be
filled in under them.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `landmark.py` | The pyramids, platforms, Ciudadela, plants and visitors |
| `stone.py` | Rough and irregular stone faces, slope and panel platforms, stairs |
| `kit22.py` | Shared helpers |
| `fix_terrain.py` | Takes the pyramids out of the ground heights |
| `place.json` | The scene: pin, radius, colours, views, `facts` |
| `RESEARCH.md` | Figures, sources and what was decided |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The pyramid faces are flat, with small stones standing out in rows and the rest drawn as a pattern on the page.
  The real faces are rounder rubble set in mortar.
- Many platforms along the avenue are added to fill gaps in the map. Their sizes are not real ones.
- Trees and bushes are scattered by chance, not mapped one by one.
- Terrace heights and the stair layout on the Sun were judged by eye from photos, not surveyed.
- The carved heads on the Feathered Serpent temple are plain blocks.
- Murals, insides and tunnels are not modelled.
- The houses of the towns round the site are only roughly right.
- The page shows dry season colours all year.
- The avenue floor is simple from street level, with plain pebbles and grass tufts.
- `pf inspect` only fits in memory with bigger stones (`PF_STONE_LIGHT=1`). It was run on an earlier build and reported stones and stair
  blocks that overlap where one body is set into another. These were left in.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen). Land cover: ESA WorldCover
2021 (CC BY 4.0, contains modified Copernicus Sentinel data). The reference photos are listed in
[CREDITS.md](CREDITS.md) and are not in this repo.
