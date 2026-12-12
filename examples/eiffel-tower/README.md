# Example: Eiffel Tower, Paris

The fourth place built with this skill: the 330 m Eiffel Tower on the Champ de Mars, with the Seine, the Trocadéro
and the 7th arrondissement round it. It was made from licensed photos, a map pin and a 1,500 m radius, with 10,094
mapped buildings inside the radius and 109,922 more in the far ring out to 6 km. Use it as the worked example for an
open lattice landmark (you can see through it, so everything under and inside it shows), for real ground heights
(`pf terrain`), for boats on a narrow river, and for a night sparkle with a turning beacon.

**Live 3D page:** [bishrulhaq.com/demos/eiffel-tower-3d.html](https://bishrulhaq.com/demos/eiffel-tower-3d.html)  ·  **Article:** [bishrulhaq.com/posts/rebuild-any-landmark-in-3d](https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d)

The live page is 45.6 MB, so open it on a laptop or a desktop.

[![Play the Eiffel Tower film](media/intro_card.jpg)](media/eiffel_tower_film.mp4)

**The film** (51 s: the opening card, then sunset, day and night, rendered on two rented RTX 4090s at once):
[`media/eiffel_tower_film.mp4`](media/eiffel_tower_film.mp4). Music: "Titan" by Scott Buckley, CC BY 4.0,
www.scottbuckley.com.au. Ground heights: IGN RGE ALTI (Licence Ouverte / Etalab 2.0). Map data © OpenStreetMap
contributors.

## Frames from the film (Blender Cycles, 1920 x 1080)

| From the Trocadéro, sunset | Orbit at sunset |
|---|---|
| ![Sunset](media/film_sunset.jpg) | ![Sunset orbit](media/film_orbit.jpg) |

| A tour boat on the Seine | Beside the helicopter |
|---|---|
| ![Seine](media/film_seine.jpg) | ![Helicopter](media/film_heli.jpg) |

| Under the tower, looking up | From straight above |
|---|---|
| ![Legs](media/film_legs.jpg) | ![Top down](media/film_top.jpg) |

| Night orbit | Night, the sparkle and the beacon |
|---|---|
| ![Night orbit](media/film_night_orbit.jpg) | ![Night](media/film_night.jpg) |

## What is in this folder

| File | What it is |
|---|---|
| `place.json` | The scene: pin, 1,500 m radius, views, the sun for day and for sunset on 21 June, `look` (haze, a warmer low sun, night glow), `region` (Paris: stone walls, grey roofs), neighbour colours (Palais de Chaillot, Palais de l'Alma, Palais d'Iéna, the Modern Art Museum, Musée Guimet), boat lanes down the Seine, film and web settings |
| `landmark.py` | The tower: 32,263 lattice bars on the four curved legs, from published figures and the outline measured on the target photo, the arches, the three floors with girders under them, the top and the antenna, and the night lighting (golden wash, 7,993 sparkle bulbs, the turning beacon) |
| `neighbours.py` | Hand-modelled neighbour: the Dôme des Invalides (107 m, the lead dome with its gilded ribs and lantern) |
| `RESEARCH.md` | The published figures behind the model, each tagged measured, from the map, derived or estimated, with its source |

To use it: `pf init <P> --name "Eiffel Tower" --lat 48.85826 --lon 2.2945 --radius 1500 --height 330`, copy `place.json`,
`landmark.py` and `neighbours.py` into `<P>`, then `pf photos`, `pf map`, `pf terrain`, `pf assets`, `pf build`, `pf render`.

## How it was made (the order that worked)

1. Map and photos, then the ground: `pf terrain` with IGN RGE ALTI, a 5 m grid over the radius. The Trocadéro
   terrace stands 27 m above the tower's foot, and on flat ground the photo camera and every street view were wrong.
2. The tower from the target photo: the width at each floor and the height where the legs merge, joined by
   exponential curves. The first guessed curve read thin from 640 m.
3. Six compare loops. Colour grading gained nothing once the shapes matched. The default look plus a warmer low sun
   (`look.sun_color`) scored best: a colour difference of 1287, against 1771 at the start.
4. The open tower showed what solid towers had hidden: the source models of the cars and boats at the scene centre
   (now in an excluded collection), and a camera looking steeply up that was turned to face the ground (fixed in
   `pf_cam.py`).
5. Night: the beacon beams as dim, thin cones that fade with distance, tagged `pf_fx` so the height check ignores them.
6. Boats on one lane down the middle of the Seine (`life.boat_lanes`, `life.boat_offsets` 20 m), without the
   container ships (`life.skip_models`).
7. The film on two RTX 4090s at once, each machine on its own frames. The top-down shot then showed pale patches on
   the quays: roads laid on the terrain by their corners alone. The engine now splits roads, plazas and lawns into
   pieces of 8 m at most before it lays them on the ground, and lowers the ground 12 cm under them. The film was
   rendered again. GPU cost for both films: $3.40.

## Measured against the published figures

`pf verify` builds the scene, measures the tower and sets it beside the figures in `place.json` `facts`:

| What | Published | Model | Off by | Result |
|---|---|---|---|---|
| [Height to the antenna tip](https://www.toureiffel.paris/en/news/history-and-culture/300-330-meters-story-towers-height) | 330.0 m | 330.0 m | 0.0 m | ok |
| [Base, outer spacing of the pillars](https://fr.wikipedia.org/wiki/Tour_Eiffel) | 124.9 m | 131.9 m | +7.0 m (+5.6%) | off |
| [First floor, outer side](https://fr.wikipedia.org/wiki/Tour_Eiffel) | 70.7 m | 70.7 m | 0.0 m | ok |
| [Second floor, outer side](https://fr.wikipedia.org/wiki/Tour_Eiffel) | 41.0 m | 41.0 m | 0.0 m | ok |
| [Third floor, outer side](https://fr.wikipedia.org/wiki/Tour_Eiffel) | 18.6 m | 19.6 m | +0.9 m (+5.0%) | off |

The two misses are open. The base is measured on everything the model has in the lowest 4 m, masonry feet
included, and the third floor on its balcony rail; both rows are warnings (`"hard": false`) until the model or the
measured slice is corrected.

## Still approximate

- From directly below, the floors read as dark silhouettes against the sky, as they do in photos taken from there.
- `pf inspect` finds no blocking fault, but it still lists 38 smaller issues on the tower and 6 on the Dôme des Invalides.
- Only the Dôme des Invalides is modelled by hand; the other neighbours are mapped outlines with looked-up colours.

## Looks: diorama and watercolour

The same scene with `look.style=diorama` and `look.style=watercolour` (web page, `#view&style=...`; Cycles renders
the same styles). On the page: the **Look** switch, and **Save image** for a PNG up to 4K.

| Diorama | Watercolour |
|---|---|
| ![Paris round the tower as a miniature diorama](media/style_diorama.jpg) | ![Paris round the tower as a watercolour painting](media/style_watercolour.jpg) |
