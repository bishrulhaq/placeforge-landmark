# Dome of the Rock, Jerusalem

![The Dome of the Rock as a miniature by day, in rain, in snow and at night](media/looks.webp)

The gilded dome rises about 35 m above its raised platform, on an eight-sided building with sides of about 20.6 m.

The page shows the shrine with its marble and tile, the platform with its stairs and arcades, the Dome of the Chain and other
small domes, Al-Aqsa Mosque, the walls of the esplanade (Haram al-Sharif / Temple Mount), the Western Wall and the roofs of the
Old City. The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 bin/pf assets P
python3 bin/pf web P
python3 P/tiles.py
```

Run `tiles.py` after every `pf web`. It needs Pillow. It draws the tile and puts it into the page, and it also stops the
diorama's clouds from casting shadows. Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `landmark.py` | The shrine: octagon, tile, drum, dome and porches |
| `neighbours.py` | Everything round it |
| `tiles.py` | Draws the glazed tile and adds it to the built page |
| `site_dr.py` | Shared places, heights and the levelling of the ground |
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Figures and their sources |
| `CREDITS.md` | The reference photos and their licences |

`landmark.py` also changes some things in the engine while it builds. It levels the ground of the esplanade. It takes the
Old City's buildings away from the generic block maker so that `neighbours.py` can build them in stone. It cuts mapped paths
near the eye-level views and on the Western Wall Plaza, and drops one mapped bridge outside the walls.

## Known gaps

- The tile is drawn by code from photos. The motifs are simpler than the real ones and repeat more.
- The two bands of writing hold real text: Surah Ya-Sin 1 to 48 round the eight sides and Surah Al-Isra 1 to 7 round the drum.
  Photos from 2018 show Ya-Sin 47 and 48 on a side and Al-Isra 7 on the drum. Which side each verse is on, and where the text
  starts and ends, are not known here and are our choice. The real letters are stacked in two tiers; here they run in one line,
  in the Diwan Thuluth font, without pause signs or the small raised alif.
- Only the outside is modelled.
- Porches, arcades, small domes, minarets and church domes are sized by eye from photos.
- Windows, doors and roof domes on Old City houses are made up. Their outlines are from the map.
- The ground is levelled by hand round the walls, and it is rough in places near the Western Wall Plaza.
- The reference photos date from 2015 to 2018.

Map data © OpenStreetMap contributors. Elevation: AWS Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED, NED, ETOPO1 and others).
The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
