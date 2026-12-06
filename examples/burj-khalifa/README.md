# Example: Burj Khalifa, Dubai

The second place built with this skill: the 829.8 m Burj Khalifa in Downtown Dubai with its district, from licensed
photos, a map pin and a 1,500 m radius (2,523 mapped buildings inside it, plus 37,482 mapped buildings in the far ring out to 6 km). It is the worked example
for everything added after the Lotus Tower: named neighbours modelled by hand, generic roof detail and greenery,
weather presets, the photographic finish, `pf inspect` and `pf bake`.

**Live 3D page:** [bishrulhaq.com/demos/burj-khalifa-3d.html](https://bishrulhaq.com/demos/burj-khalifa-3d.html)  ·  **Article:** [bishrulhaq.com/posts/rebuild-any-landmark-in-3d](https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d)

[![Play the Burj Khalifa film](media/intro_card.jpg)](media/burj_khalifa_film.mp4)

**The film** (51 s: the opening card, then sunset, day and night, rendered on four rented RTX 4090s at once): [`media/burj_khalifa_film.mp4`](media/burj_khalifa_film.mp4). Music: "Titan" by Scott Buckley, CC BY 4.0, www.scottbuckley.com.au.

![All final stills](media/finals_sheet.jpg)

## Stills (Blender Cycles, RTX 4090, about 40 s each at 1920 x 1080)

| Hero | From above |
|---|---|
| ![Hero](media/still_hero.jpg) | ![Top](media/still_top.jpg) |

| Souk Al Bahar | Dubai Mall roof |
|---|---|
| ![Souk](media/still_souk.jpg) | ![Mall roof](media/still_mallroof.jpg) |

| Dubai Fountain | Address Downtown |
|---|---|
| ![Fountain](media/still_fountain.jpg) | ![Address](media/still_address.jpg) |

| Address Sky View | Podium and park |
|---|---|
| ![Sky View](media/still_skyview.jpg) | ![Podium](media/still_podium.jpg) |

| Dubai Opera | From the lake |
|---|---|
| ![Opera](media/still_opera.jpg) | ![Lake](media/still_lake.jpg) |

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The whole scene description: pin, radius, 21 views, sun, `look` (weather, photo finish, grade), `region` (Dubai: sand, palms, glass towers, no roof tanks), neighbour overrides and drops, `inspect` reference overrides |
| `landmark.py` | The tower: 35 mapped tier outlines merged into one height field (one closed mesh, no buried or crossing walls), wind screens with fins, mechanical louvre bands, the pinnacle and collars, aviation lights, podium gardens |
| `neighbours.py` | Hand-modelled neighbours: Souk Al Bahar (stone, arcades, portal, mashrabiya, bridge), Dubai Mall (roof levels, skylight vaults, atria, plant yards, lake front, car parks), Address Downtown (drum, blade, balconies), Dubai Opera, Address Sky View, tower crowns, promenade, abras |

To use it: `pf init <P> --name "Burj Khalifa" --lat 25.1972198 --lon 55.2741563 --radius 1500 --height 829.8`, copy these
three files into `<P>`, then `pf photos`, `pf map`, `pf assets`, `pf build`, `pf inspect`, `pf render`.

## How it was made (the order that worked)

1. Map, camera and the tower from its mapped tiers; neighbours as mapped, then real heights and colours, then modelled.
2. Realism pass, scene-wide: a real late-afternoon sun that side-lights the views; tower glass as tinted mirrors; the
   mapped far city; level views; haze with glow.
3. Detail pass: roof equipment and parapets on every building, hedges, medians and palm rows, the Mall roof, crowns.
4. **`pf inspect` to zero blocking.** Every named building shot from 8 directions, high obliques, top-down and looking
   up, with floating and pass-through checks. It found 165 blocking faults the eye had missed (crowns floating up to
   569 m above their tiers, a blade slab through glass floors, café tables hovering 0.7 m over their stems, 1,078
   z-fighting faces). See `media/inspect_address_downtown.jpg`.
5. Finals on five rented RTX 4090s in parallel (`PF_GPU_NAME=s1..s5`), the light bake on a sixth (`pf bake --remote`,
   about 4 minutes). Grade chosen from three variants rendered side by side. GPU cost for bake + finals: about $1.50.

## Still approximate

- Kempinski, Il Primo and Fountain Views crowns are from published facts only (no photos of their tops found).
- The lake reads lighter than in most photos at ground level.
- Towers beyond the named ones keep generic facades; far buildings without a mapped height are low guesses.

## Credits

Map data (c) OpenStreetMap contributors (ODbL). The reference photo on `media/inspect_address_downtown.jpg` is
"The Address, Dubai" by PlannedCity, CC BY-ND 2.0 (https://www.flickr.com/photos/52746393@N02/7190320806), shown
unmodified. Vehicle, people and helicopter models: see the project's `assets/assets.json` (CC0 / CC-BY as listed).
Comments in `neighbours.py` name reference photos by their local file names; those photos are not included.

## Looks: diorama and watercolour

The same scene with `look.style=diorama` and `look.style=watercolour` (web page, `#view&style=...`; Cycles renders
the same styles). On the page: the **Look** switch, and **Save image** for a PNG up to 4K.

| Diorama | Watercolour |
|---|---|
| ![Downtown Dubai as a miniature diorama](media/style_diorama.jpg) | ![Downtown Dubai as a watercolour painting](media/style_watercolour.jpg) |
