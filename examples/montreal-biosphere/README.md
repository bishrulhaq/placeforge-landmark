# Example: Montreal Biosphere, Île Sainte-Hélène

The steel dome Buckminster Fuller designed for the United States pavilion at Expo 67, with the museum that now stands
inside it, the island park, the St. Lawrence and downtown Montréal behind. It was made from licensed photos, a map pin
and a 1,500 m radius.

There is no film and there are no Cycles stills for this one. Blender ran headless to build and export the scene, and
the interactive Three.js page is the result. Every image below is a picture of that page.

| The page, hero view | Across the pond |
|---|---|
| ![The dome on its island, with the river, the downtown towers and Mount Royal behind](media/hero.jpg) | ![The dome from the pond, with the museum decks and lift tower visible through the lattice](media/pond.jpg) |

| Diorama (`style=diorama`) | Watercolour (`style=watercolour`) |
|---|---|
| ![The Biosphere as a miniature among colourful trees](media/style_diorama.jpg) | ![The Biosphere as a watercolour painting](media/style_watercolour.jpg) |

Map data © OpenStreetMap contributors. Elevation: USGS 3D Elevation Program. The reference photos used for measuring are
listed with their licences in [`CREDITS.md`](CREDITS.md); the photos themselves are not in this repo.

## The glass is not there today

The dome had an acrylic skin until a fire on 20 May 1976. Only the steel is left. This model adds clear panes as a nod to
1967, and everything else follows the dome as it stands now. To see the bare steel, remove the `bio_skin` mesh in
`landmark.py`.

## Measured against the published figures

From `pf verify` (`place.json` `facts`), measured on the built scene:

| What | Published | Model | Result |
|---|---|---|---|
| [Height](https://en.wikipedia.org/wiki/Montreal_Biosphere) | 62.0 m | 62.0 m | ok |
| [Dome diameter (250 ft)](https://groups.google.com/g/geodesichelp/c/fIuS_UfEP6c/m/j4Cm1sylAQAJ) | 76.2 m | 76.2 m | ok |

## How the dome is built

- The outer layer is a 16-frequency icosahedral grid with a vertex at the top. That gives the equator 80 equal parts, the
  count Chris Kitrick read from the 1966 Fuller & Sadao drawings.
- Each outer triangle has one inner node, at a radius of 121.5 ft, held by three legs. The inner nodes join into hexagons.
- Below the equator there are 11 level rings, estimated from a photo.
- In all: 2,201 outer nodes, 6,520 outer tubes, 12,960 legs and 6,440 inner tubes.

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The scene: pin, 1,500 m radius, views, `facts` |
| `landmark.py` | The dome, its clear panes, the museum decks, hall, lift tower and stair, the pond, the globe and the entrance promenade |
| `neighbours.py` | Pont Jacques-Cartier at its real height, with its 334 m main span |
| `map/level_site.py` | Levels the plot under the dome, where the elevation grid has a 4 m slope |
| `map/lift_bridge.py` | Takes the bridge's roads out of the flat map and saves its centre line for `neighbours.py` |
| `RESEARCH.md` | The published figures, what was worked out from them and what was read off photos |
| `CREDITS.md` | The licensed reference photos |

## Build it

`pip install shapely` first. The river has islands in it, and without shapely Île Sainte-Hélène is drawn as water.

```bash
cp -r examples/montreal-biosphere biosphere
pf map biosphere
pf terrain biosphere
python3 biosphere/map/level_site.py
python3 biosphere/map/lift_bridge.py    # again after every pf map
pf assets biosphere
pf verify biosphere
pf web biosphere
```

## Still approximate

- The real dome mixes two grid methods and has 23 tube lengths above the equator. Ours has one grid with the lengths evened out.
- The museum inside is read from photos. We found no drawings of the 1995 interior.
- The Jacques-Cartier truss outline and the spacing of its approach piers are estimates.
- Downtown buildings are mapped outlines with plain walls.
- `pf inspect` still lists five blocking "pierce" flags. Four are dome legs meeting the outer tubes at a node, and the fifth is
  the bridge truss touching the underside of the deck. We left them.
