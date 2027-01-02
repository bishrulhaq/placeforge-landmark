# Burj Al Arab, Dubai

![Burj Al Arab as a miniature by day, in rain, at sunset and at night](media/looks.webp)

The tip of the mast is 321 m above the sea. The model has the two wings, the white fabric sail, the big white legs and braces, the helipad at about 212 m and the restaurant across the mast. It stands on its own island with hollow stone armour, the 2016 terrace and the curved bridge to the shore. Around it are the Jumeirah Beach Hotel, Wild Wadi, the marina with its yachts, beach gardens and sunbeds. The towers of central Dubai, with Burj Khalifa, stand far off to the north east. At night the sail is lit white and then changes colour.

The pictures come from the interactive page in the diorama look. Snow is not offered, because it does not snow on this beach. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder. `map_prep.py` and `finish.py` need the Python packages `shapely`, `numpy` and `Pillow`.

```sh
python3 bin/pf map P
python3 P/map_prep.py
python3 bin/pf assets P
python3 bin/pf web P
python3 P/finish.py
```

Run `finish.py` after every `pf web`. It makes the sea go smoothly from pale to deep blue, opens the page under a clear sky and keeps the far towers visible.

The ground is flat on purpose. The shore here is flat and the sea sits at zero.

Then open `P/web/index.html`.

## Files

| File | What it is |
|---|---|
| `map_prep.py` | Takes the island and bridge out of the map, and writes `site.json` |
| `finish.py` | Small changes to the built page |
| `landmark.py` | The tower |
| `neighbours.py` | Island, terrace, bridge, hotel, water park, beaches, gardens, marina, boats and far towers |
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Figures and their sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Floor heights, widths and brace positions are read from photos, not from drawings.
- No licensed photo newer than 2015 was found. The terrace is built from the map outline and written facts.
- The order and timing of the night colours are made up. The real light show differs.
- Gardens, sunbeds, yachts and beach parasols are placed by rule, not one by one from photos.
- Burj Khalifa is at its real place and height but is a simple shape. The other far towers are only blocks, not real ones.
- Madinat Jumeirah and Wild Wadi are simple shapes.
- The inside is not modelled.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
