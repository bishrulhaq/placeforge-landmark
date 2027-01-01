# Brandenburg Gate, Berlin

![The Brandenburg Gate as a miniature by day, in autumn, in snow and at night](media/looks.webp)

Twelve Doric columns, five passages and the Quadriga on top: a winged goddess in a chariot behind four horses. The
top of her staff is about 26 m above Pariser Platz.

Round it are the two gatehouses, Pariser Platz with its fountains, the Tiergarten, the Reichstag and the stelae of
the Holocaust memorial.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground is flat, as it is here.

Then open `P/web/index.html`.

`landmark.py` takes two things off the map before the city is built: the memorial stelae and the Reichstag dome.
`neighbours.py` draws both again.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts, lathes and boxes |
| `landmark.py` | The gate, the Quadriga and the gatehouses |
| `neighbours.py` | Memorial stelae, fountains, lamps, paving and two far towers |
| `stelae.json` | The outlines of the stelae, from OpenStreetMap |
| `place.json` | The scene: pin, radius, colours, `facts` |
| `RESEARCH.md` | The figures and their sources |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The Quadriga is a simple model made to be seen from the square. Close up the horses and the goddess are much
  plainer than the real statue, so the page has no close view of it.
- The carved reliefs only suggest crowds of draped figures. They do not copy the real scenes.
- The stele heights are made up within the real range of 0.2 to 4.7 m. The real ground under them also dips, and here
  it is flat.
- The Victory Column and the TV tower are plain shapes on the far skyline.
- The paving bands on the square are a simple pattern, not a survey of the real layout.
- Buildings round the square are mapped outlines with typical colours, not their real fronts.
- No bicycles are shown in the passages, only people on foot.

Map data © OpenStreetMap contributors. The reference photos are listed in [CREDITS.md](CREDITS.md) and are not in this repo.
