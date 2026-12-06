# Example: Oriental Pearl Tower, Shanghai

The third place built with this skill: the 468 m Oriental Pearl Tower in Lujiazui, Shanghai, with the Huangpu River,
the Bund and the Pudong skyline, from licensed photos, a map pin and a 1,500 m radius (2,003 mapped buildings inside it, plus 23,597 mapped buildings in the far ring out to 6 km). It is the worked example for
a landmark made of spheres, columns and lattices instead of mapped tiers, for a night light show that runs the same
in Cycles and on the web page, for river traffic, and for a film split across two rented GPUs.

**Live 3D page:** [bishrulhaq.com/demos/oriental-pearl-3d.html](https://bishrulhaq.com/demos/oriental-pearl-3d.html)  ·  **Article:** [bishrulhaq.com/posts/rebuild-any-landmark-in-3d](https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d)

[![Play the Oriental Pearl Tower film](media/intro_card.jpg)](media/oriental_pearl_film.mp4)

**The film** (50 s: the opening card, then sunset, day and night, rendered on two rented RTX 5090s at once): [`media/oriental_pearl_film.mp4`](media/oriental_pearl_film.mp4). Music: "Titan" by Scott Buckley, CC BY 4.0, www.scottbuckley.com.au.

![All final stills](media/finals_sheet.jpg)

## Stills (Blender Cycles, RTX 5090, 1920 x 1080)

| From the Bund, day | From the Bund, sunset |
|---|---|
| ![Day](media/still_fromthebund.jpg) | ![Sunset](media/still_sunset.jpg) |

| From the Bund, night (the sphere light show) | Hero |
|---|---|
| ![Night](media/still_night.jpg) | ![Hero](media/still_hero.jpg) |

| The spheres | The spheres at sunset |
|---|---|
| ![Spheres](media/still_spheres.jpg) | ![Spheres at sunset](media/still_spheres_sunset.jpg) |

| Shanghai Tower | Shanghai World Financial Center |
|---|---|
| ![Shanghai Tower](media/still_shtower.jpg) | ![SWFC](media/still_swfc.jpg) |

| Jin Mao Tower | The Bund |
|---|---|
| ![Jin Mao](media/still_jinmao.jpg) | ![Bund](media/still_bund.jpg) |

| The Huangpu River | The base |
|---|---|
| ![River](media/still_river.jpg) | ![Base](media/still_base.jpg) |

| The web page (`pf web`, baked light) | From the Bund on the web page |
|---|---|
| ![Viewer](media/viewer_hero.jpg) | ![Viewer from the Bund](media/viewer_fromthebund.jpg) |

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The scene: pin, radius, 8 views, sun, `look` (exposure per time of day, haze, a darker and rougher river), `region` (Shanghai: plane trees on the streets, glass and stone towers), neighbour drops, river boat lanes, film and web settings |
| `landmark.py` | The tower: three 9 m columns and three inclined legs from the mapped parts, the lower and upper spheres with their lattice bands, portholes and observation decks, six red links and five small spheres, leg spheres, the glass lift core, the latticed shaft, the space module, the mast and antenna, aviation lights, the base halls and tensile canopies, and the night show (spheres cycling through pink, red, magenta, purple and violet every 4 s, columns washed) |
| `neighbours.py` | Hand-modelled neighbours: Shanghai Tower (632 m, twisting, with its setback rings), Shanghai World Financial Center (the aperture), Jin Mao Tower (13 tiers and crown), Two IFC, and on the Bund the Peace Hotel, the Customs House and the HSBC building |

To use it: `pf init <P> --name "Oriental Pearl Tower" --lat 31.2418955 --lon 121.4952604 --radius 1500 --height 468`,
copy these three files into `<P>`, then `pf photos`, `pf map`, `pf assets`, `pf build`, `pf inspect`, `pf render`.

## How it was made (the order that worked)

1. Map and camera, the pin moved 5.7 m onto the tower's centre, then the tower from its mapped building parts.
2. Tone against dated photos: lower exposure, less sky light and haze, and a darker, rougher river, until the
   render sat within 11 to 17 luma of the photos. Street trees follow the region (`region.street_tree`) instead of
   the Dubai palms.
3. **`pf inspect` to zero blocking** (from 79). The fixes that worked: each lattice as one welded wireframe, every
   tube capped, tube ends clipped to the sphere they enter, convex prisms for the mast, rings 1 to 2 cm off the
   surface with the same number of sides as the part they wrap, and `pf_cantilever` on the parts that are meant to
   overhang.
4. The night look: pink spheres, a dark observation band and washed columns, with the same colours on the web page
   through `pf.viewer_show` and `pf.viewer_emission`.
5. River traffic: ferries, cargo ships and tugs (CC0) on hand-drawn lanes along the Huangpu (`life.boat_lanes`).
6. The film on two RTX 5090s at once: each machine skips the frames the other renders, encodes its own half, and the
   halves are joined here. The final stills and the light bake ran on the first machine after its half. GPU cost for
   film, finals and bake: about $1.40.

## Still approximate

- The base halls and tensile canopies follow photos only roughly.
- The Peace Hotel is lower than the real one, and the Bund facades are generic.
- The circular pedestrian bridge at the Lujiazui roundabout is not modelled.
- From straight above the river and the shadows read too dark in Cycles, so there is no top-down still.

## Credits

Map data (c) OpenStreetMap contributors (ODbL). Boat, vehicle, people and helicopter models: see the project's
`assets/assets.json` (CC0 / CC-BY as listed). Music: "Titan" by Scott Buckley, CC BY 4.0. Comments in `landmark.py` and
`neighbours.py` name reference photos by their local file names; those photos are not included.

## Looks: diorama and watercolour

The same scene with `look.style=diorama` and `look.style=watercolour` (web page, `#view&style=...`; Cycles renders
the same styles). On the page: the **Look** switch, and **Save image** for a PNG up to 4K.

| Diorama | Watercolour |
|---|---|
| ![Lujiazui as a miniature diorama](media/style_diorama.jpg) | ![Lujiazui as a watercolour painting](media/style_watercolour.jpg) |
