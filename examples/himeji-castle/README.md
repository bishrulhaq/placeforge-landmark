# Himeji Castle, Japan

![Himeji Castle as a miniature by day, in autumn, in snow and at night](media/looks.webp)

The white keep stands 31.5 m tall on a stone base of 14.85 m, on a hill above the city. It has five roofs outside.
Three small keeps and the corridors between them close a small court. Below are the stone walls, the white plaster
walls with round, triangle and square loopholes, the gates and the turrets.

The pictures come from the interactive page in the diorama look. This example has no film or Cycles stills.

## Build it

Copy this folder to a working directory and put its path in place of `P`. Run these from the PlaceForge folder.

```sh
python3 bin/pf map P
python3 bin/pf terrain P
python3 bin/pf assets P
python3 bin/pf web P
```

The ground comes from the Japanese national survey (5 m tiles), so the hill is real.

Then open `P/web/index.html`. The season menu has blossom for spring.

## Files

| File | What it is |
|---|---|
| `kit22.py` | Shared helpers for lofts and boxes |
| `landmark.py` | The keeps, roofs, stone walls, turrets, gates and the wooden bridge |
| `place.json` | The scene: pin, radius, colours, wall lines, `facts` |
| `RESEARCH.md` | Figures and their sources, and which gable is on which roof |
| `CREDITS.md` | The reference photos and their licences |

## Known gaps

- The small keeps and the height of each roof are estimates from photos.
- The carved details on the gables and the fish ornaments are simple shapes.
- The stones of the walls are drawn as a pattern, not cut one by one.
- The turrets and gates stand on the mapped outlines. Their heights and windows are not measured.
- The trees are general kinds, not the real pines and cherries one by one. In the blossom season every broadleaf crown turns pink or white, so the hill is pinker than the real one.
- Most small bridges over the outer water are drawn flat, from the map.
- The inside is not modelled.
- City buildings are mapped outlines with typical colours.

Map data © OpenStreetMap contributors. Ground heights: GSI Japan elevation tiles. The reference photos are listed in
[CREDITS.md](CREDITS.md) and are not in this repo.
