# Giza pyramids: figures, sources and rebuild steps

## Published figures used

Each figure is read from the page named. Rows marked "fact" are also in place.json `facts` and are checked by `pf verify`
(renders/ACCURACY.md). The base lengths, the 203 courses and the queens' bases are inputs to the generator, so those rows
confirm the build used the figure; the heights, the Sphinx length, height and width are measured on the finished meshes.

| Subject | Figure | Source |
|---|---|---|
| Great Pyramid | base 230.33 m, height now 138.5 m (146.6 m when built), slope 51 deg 50' 40", 203 courses remain (lowest 1.49 m, near the top about 0.5 m) | https://en.wikipedia.org/wiki/Great_Pyramid_of_Giza (fact) |
| Great Pyramid | original entrance on the north face 15 royal cubits (7.9 m) east of the centre line, in the 19th layer about 17 m above the base; Al-Ma'mun's robbers' tunnel forced in about 820 AD through the 6th-7th layer about 7 m up and 27 m long | same |
| Great Pyramid | about 1,000 tonnes of stone missing from the top, so the summit is a platform about 10 m across; David Gill put a survey mast there in 1874 | same |
| Great Pyramid | mortuary temple 52.2 m north-south by 40 m east-west, only the black basalt paving survives; Khufu's ship 43.6 m long; boat pits: two on the south side (the museum over them was taken down in 2021, not modelled) and three boat-shaped pits east; G1-d satellite found 1991-93 | same |
| Pyramid of Khafre | base 215.25 m, height now 136.4 m (143.5 m when built), slope 53 deg 10', pink granite lowest course, smooth Tura limestone casing still on the top part (photo measure: about 29 % of the height) | https://en.wikipedia.org/wiki/Pyramid_of_Khafre (fact) |
| Pyramid of Khafre | stands on bedrock about 10 m higher than the Great Pyramid (modelled as a +10 m pad); causeway 494.6 m long from the valley temple; valley temple faced in red granite; mortuary temple blocks up to about 400 t | same |
| Pyramid of Menkaure | height now about 61 m (65.5 m when built), base 102.2 x 104.6 m, slope 51 deg 20' 25"; the lowest 16 courses were to be Aswan granite (over 20 m), only 7 got it; vertical breach on the north face cut in 1196 by workers of Sultan al-Aziz Uthman; entrance about 4.2 m up (Vyse, 1837); causeway over 600 m | https://en.wikipedia.org/wiki/Pyramid_of_Menkaure (fact) |
| Menkaure's satellites | G3-a the only true pyramid, base 84 cubits (44 m), slope 52 deg 15', original height about 28 m; G3-b and G3-c four-stage and three-stage stepped pyramids | same (fact, G3-a base) |
| Queens' pyramids east of Khufu | G1-a base about 49.5 m; G1-b 50 m; G1-c 46.25 m (heights now 13, 17 and 21 m are estimates from photos: rubble to 15 m is visible at G1-c) | https://en.wikipedia.org/wiki/Pyramid_G1-a , https://en.wikipedia.org/wiki/Pyramid_G1-b , https://en.wikipedia.org/wiki/Pyramid_G1-c (facts) |
| Great Sphinx | 73 m long, 20 m high, 19 m wide at the haunches, faces due east; carved from the quarry floor, the Sphinx temple built from the stone cut from its ditch; Dream Stele of Thutmose IV between the paws; part of the headdress fell in 1926; concrete collar 1931 | https://en.wikipedia.org/wiki/Great_Sphinx_of_Giza (facts) |
| Giza plateau | about 60 m above sea level; necropolis about 9 km west of the Nile | https://en.wikipedia.org/wiki/Giza_Plateau , https://en.wikipedia.org/wiki/Giza_Necropolis |
| Grand Egyptian Museum | opened 1 Nov 2025, about 2 km from the pyramids, eastern facade 46 m high, over 800 m long, triangular alabaster/limestone/glass panels (outside the 1.5 km radius: not modelled as a building) | https://www.dezeen.com/2025/10/29/grand-egyptian-museum-heneghan-peng-architects/ |

## What each detail is built from

- Pyramids (landmark.py, gizalib.py): one connected mesh each, steps of three courses (203 courses, so 68 treads on the Great
  Pyramid), course heights 1.49 m at the foot down to about 0.5 m at the top, ragged depth and lost corner stones by noise,
  dust on the treads, eight limestone tones plus dust, casing and granite materials. Khufu's flat top, survey mast, original
  entrance with chevron beams and the robbers' tunnel with its steel stair are a second object. Khafre's cap is a smooth
  cone from the top 36 m with a ragged lower edge, over a granite course. Menkaure has seven granite courses and the
  gash on the north face (3.4 m half width at the foot, narrowing up). Queens: G1 three stepped ruins, G3-a a smooth
  pyramid with granite foot, G3-b/c stepped.
- Terrain (map/level_site.py): AWS terrain tiles (SRTM), reshaped: the escarpment steepened to the real drop to the valley
  floor, rock benches, OSM cliff lines cut, dunes south and west, pads under the three pyramids (Khufu 0, Khafre +10, Menkaure
  +14 m), a quarried hollow for the Sphinx (floor -41.5 m, open east).
- Sphinx (sphinx_sculpt.py, sphinx.py): one smooth mesh from a signed distance field (surface nets), written to
  sphinx_mesh.npz; after a change of shape run `python3 sphinx_sculpt.py` (`--preview DIR` draws the outline from the
  photo viewpoints without Blender). Overall 73 x 19 x 20 m (https://en.wikipedia.org/wiki/Great_Sphinx_of_Giza); head
  5.88 m chin to uraeus and face 4.45 m wide are Lehner's survey figures as quoted in a preprint that is not peer
  reviewed (https://www.preprints.org/manuscript/202611.0906 search result, treat as close, not certain). Every other
  measure is estimated by eye from refs/cc_77, cc_80 (head, side), cc_02, cc_94 (front), cc_73, cc_75, cc_86 (body,
  paws, south side), cc_78 (rump and tail). Bed levels, stripe spacing and stone colours are estimates.
- Temples, causeways, mastabas, boat pits, rocks, terraces, viewpoint, coaches, camels, horses, people (neighbours.py). The
  outlines come from map/ruins.json (written by map/trim.py from OpenStreetMap: 614 mastabas, temples, boat pits, Tomb of
  Hemiunu). Where the map is silent the Khufu mortuary temple, Menkaure's mortuary temple, Khafre's causeway and
  Menkaure's causeway are placed from the published positions and lengths.

## Town, night (24 Dec 2026)

- The village edge is DRAWN BY HAND and many of its houses are GENERATED: `far.fill.areas` in place.json is a hand-drawn
  outline of the built-up land the map leaves blank; the `infill.drop` circles are a hand-drawn stand-in for the plateau
  fence; `infill` houses stand along mapped streets; map/trim.py adds a few dozen low houses opposite the Sphinx. None
  of these is a mapped building.
- Night: no floodlights. The page uses `web.moon` 1. The monuments are lit for the evening Sound and Light shows; no
  source was found that says they stay floodlit on an ordinary night after or outside the shows, so this is a choice,
  not a confirmed fact.

## Assets

Cars, buses and people come from the other projects' CC0 set (assets/assets.json). Camel, horse and horse-cart are CC0
downloads from Grab3D (listed under `props` in assets/assets.json with their licence and URL).

## Rebuild order

pf map, pf terrain, python3 map/level_site.py, python3 map/trim.py, pf assets, pf build, pf verify, pf web.
`map/trim.py` must run again after every `pf map`. `check named` is skipped in place.json: the mapped named temples and
boat pits are modelled by hand in neighbours.py and no longer exist as footprints.
Social looks: python3 capture.py (output in social/).

Credit: map (c) OpenStreetMap contributors (ODbL). Elevation: AWS Terrain Tiles (SRTM and others).
Reference photos and their licences: refs/CREDITS.md.

Mapped `building=roof` outlines (5, open canopies) are dropped by `map/trim.py`: the engine would stand them up as solid blocks.

After dark `life.night_people` is 0.02: the plateau closes in the afternoon. The seated audience of the sound and light show is not modelled.
