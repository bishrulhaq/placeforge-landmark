# Example: Tokyo Tower, Tokyo

The twelfth place built with this skill, and the first one built with the accuracy tools: surveyed building heights
(`pf heights`), survey terrain (`pf terrain`, GSI), published figures checked on the model (`pf verify`) and a check
that everything that moves is where it can be (`check movers`). It was made from licensed photos, a map pin and a
1,000 m radius.

**There is no film and there are no Cycles stills for this one.** Blender ran headless to build and export the scene,
and the interactive Three.js page is the result. Every image below is a picture of that page.

| The page, hero view | Close, from the west |
|---|---|
| ![Tokyo Tower in its district: orange and white lattice tower over Shiba Park, towers of Minato behind](media/hero.jpg) | ![The tower's upper half: Main Deck, paint bands, Top Deck and the antenna drum](media/close.jpg) |

| Diorama (`style=diorama`) | Watercolour (`style=watercolour`) |
|---|---|
| ![Tokyo Tower as a miniature](media/style_diorama.jpg) | ![Tokyo Tower as a watercolour painting](media/style_watercolour.jpg) |

Map data © OpenStreetMap contributors. Elevation: GSI Japan (elevation tiles). Building heights: Project PLATEAU, MLIT
Japan (CC BY 4.0). The reference photos used for measuring are listed with their licences in [`CREDITS.md`](CREDITS.md);
the photos themselves are not in this repo.

## Measured against the published figures

From `pf verify` (`place.json` `facts`), measured on the built scene:

| What | Published | Model | Result |
|---|---|---|---|
| [Height to the tip](https://ja.wikipedia.org/wiki/東京タワー) | 333.0 m | 333.0 m | ok |
| [Top of the steel tower body](https://ja.wikipedia.org/wiki/東京タワー) | 252.65 m | 253.1 m | ok |
| [Leg spacing, centre to centre](https://ja.wikipedia.org/wiki/東京タワー) | 88.0 m | 88.0 m | ok |
| [Digital antenna drum, across](https://ja.wikipedia.org/wiki/東京タワー) | 13.0 m | 12.9 m | ok |

The deck heights in the model are above the ground: 120 m and 125 m for the Main Deck, 223.55 m for the Top Deck. The
"150 m" and "250 m" on the signs are above sea level; the ground is about 18 m up, and the model would be 25 m too
tall at each deck if it used them.

## What the new tools did here

- `pf heights`: the map had a height for 388 of the 5,510 footprints inside the radius. Project PLATEAU filled
  4,760 more; 362 are still guessed. In the far ring 44,065 of 54,533 buildings are measured.
- `pf terrain`: the 5 m GSI survey grid. The tower's ground is 18.5 m above sea level and Shiba Park falls away east.
- Leg positions and the 11 degree turn of the plan come from the four mapped leg feet, FootTown from its mapped outline.
- Widths come from two photos. The first reading assumed a corner-on view and made the tower 15 % slim. The
  corrected widths fall on one exponential curve from the published 88 m base to the Main Deck, which is the test
  that caught the error.

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The scene: pin, 1,000 m radius, `facts`, the solved camera for photo cc_01, looked-up colours for Zojo-ji, Mori JP Tower and the Prince hotels |
| `landmark.py` | The tower: four laced legs on an exponential profile, belts and bracing at the panel points, arches, lift shaft, both decks, the antenna drum and mast, FootTown and the leg feet |
| `RESEARCH.md` | The published figures behind the model, each with its source, and what was not found |
| `CREDITS.md` | The licensed reference photos |

To build it: `pf map`, `pf terrain`, `pf heights`, `pf photos` in a copy of this folder, then `pf verify` and `pf web`.

## Still approximate

- The shape was checked against one photo by overlay and against a second by measurement. No Cycles render loop was run.
- Zojo-ji's main hall and gate are mapped outlines with looked-up colours; the hall's 23 m height is an estimate.
- Bracing counts under the Main Deck follow the panel points seen in the photos; member sizes are estimates.
- Paint band heights are read from a photo; they are not published.
- Night lighting is a plain warm glow, without the 17 tiers of the Diamond Veil.
