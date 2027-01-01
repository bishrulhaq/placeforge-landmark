# Golden Temple, Amritsar

![The Golden Temple as a miniature by day, in rain, at sunset and at night](media/looks.webp)

The gilded temple stands in the middle of a sacred pool about 150 m wide, joined to the walkway by a causeway of about 60 m. The Akal Takht, the clock tower entrance and the white arcades stand round it.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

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
| `landmark.py` | The temple, the causeway and the gateway |
| `around.py` | The pool, walkway, buildings round it and the people. `landmark.py` loads it |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | Published figures, sources and choices |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- Heights above the first floor were judged from photos. No survey drawing was found.
- The gold is flat panels in relief. Real carving and Gurmukhi writing are not copied.
- The buildings round the pool are simplified. Many city houses are generated, not real.
- The clock has plain marks. The real dial has Roman numerals.
- The people with head coverings were made by a script that is not in this folder. A build from this folder uses the standard figures.
- The inside is not modelled.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
