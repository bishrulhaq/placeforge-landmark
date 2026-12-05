<h1 align="center">placeforge-landmark</h1>

<p align="center">
  <b>Rebuild a real place in 3D from photos, a map pin and a radius.</b><br>
  A skill for <a href="https://claude.com/claude-code">Claude Code</a>. Blender stills, a film and an interactive Three.js page, all from one scene description.
</p>

<p align="center">
  <a href="https://bishrulhaq.com/demos/lotus-tower-3d.html"><b>Live 3D demo</b></a>
  &nbsp;·&nbsp;
  <a href="examples/lotus-tower/media/lotus_tower_film.mp4"><b>Watch the film</b></a>
  &nbsp;·&nbsp;
  <a href="https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d"><b>Read the article</b></a>
  &nbsp;·&nbsp;
  <a href="examples/lotus-tower"><b>Lotus Tower example</b></a>
  &nbsp;·&nbsp;
  <a href="examples/burj-khalifa"><b>Burj Khalifa example</b></a>
  &nbsp;·&nbsp;
  <a href="examples/oriental-pearl"><b>Oriental Pearl Tower example</b></a>
  &nbsp;·&nbsp;
  <a href="examples/eiffel-tower"><b>Eiffel Tower example</b></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/licence-MIT-2ea44f" alt="MIT licence">
  <img src="https://img.shields.io/badge/Claude%20Code-skill-d97757" alt="Claude Code skill">
  <img src="https://img.shields.io/badge/Blender-Cycles-ea7600" alt="Blender Cycles">
  <img src="https://img.shields.io/badge/Three.js-viewer-000000" alt="Three.js viewer">
  <img src="https://img.shields.io/badge/map%20data-OpenStreetMap-7ebc6f" alt="OpenStreetMap data">
</p>

<p align="center">
  <a href="examples/lotus-tower/media/lotus_tower_film.mp4"><img src="examples/lotus-tower/media/preview.gif" width="900" alt="The Lotus Tower, Colombo, rebuilt in 3D: day, close-up, aerial, sunset and night"></a>
</p>

<p align="center"><sub>The Lotus Tower, Colombo: rebuilt from a few photos, a map pin and a 900 m radius. Not a photograph. Click for the full 50-second film with sound.</sub></p>

<p align="center">
  <a href="https://x.com/bishrulhaq/status/2126147732389957939">
    <img src="https://img.shields.io/badge/Watch%20the%20film%20on%20X-000000?style=for-the-badge&logo=x&logoColor=white" alt="Watch the film on X">
  </a>
</p>

<p align="center">
  <a href="examples/lotus-tower"><img src="examples/lotus-tower/media/still_photo_view.jpg" width="760" alt="The Lotus Tower rebuilt in Blender and matched to a reference photo"></a>
</p>

<p align="center"><sub>A Blender Cycles still, matched to a reference photo.</sub></p>

## What it does

You give it reference photos of a place, where it is on the map and how many metres around it you want. It builds
the place in Blender on real OpenStreetMap data, models the landmark from your photos, and then improves the result
in a loop: render, compare with the photo by numbers and by eye, fix the worst gap, render again.

<div align="center">
<table>
  <tr>
    <td align="center" width="33%"><a href="examples/lotus-tower"><img src="examples/lotus-tower/media/still_drone.jpg" alt="A Cycles still of the tower and its neighbourhood from above"></a><br><b>Stills</b><br><sub>Blender Cycles, matched to your reference photo</sub></td>
    <td align="center" width="33%"><a href="examples/lotus-tower/media/lotus_tower_film.mp4"><img src="examples/lotus-tower/media/film_sunset.jpg" alt="A frame of the film at sunset"></a><br><b>A film</b><br><sub>Any length: day, sunset, night, with traffic, people, trains, a helicopter</sub></td>
    <td align="center" width="33%"><a href="https://bishrulhaq.com/demos/lotus-tower-3d.html"><img src="examples/lotus-tower/media/viewer_day.jpg" alt="The interactive Three.js page"></a><br><b>An interactive page</b><br><sub>One HTML file: orbit, views, a time-of-day slider, the same moving life</sub></td>
  </tr>
</table>
</div>

## The loop that makes it real

<p align="center">
  <img src="examples/lotus-tower/media/loop_progress.jpg" width="900" alt="Four renders of the same view, from loop 1 to loop 22, each with what changed and its difference from the reference photo">
</p>

<p align="center"><sub>Loop 1 to loop 22 of the Lotus Tower. The bar is the difference from the reference photo: lower is better.</sub></p>

Each round: render, compare, fix the one to three largest gaps, render again. Wide view first, then the district,
the landmark, the street, a single detail. Each finished project adds its lessons to `references/lessons.md`, which
the skill reads before the next place.

## Gallery: the Lotus Tower

<div align="center">
<table>
  <tr>
    <td align="center" width="33%"><img src="examples/lotus-tower/media/viewer_night.jpg" alt="The interactive page at night"><br><sub>The interactive page after dark</sub></td>
    <td align="center" width="33%"><img src="examples/lotus-tower/media/still_street.jpg" alt="A street by the lake with a city bus"><br><sub>Street level: traffic on the correct side</sub></td>
    <td align="center" width="33%"><img src="examples/lotus-tower/media/still_helicopter.jpg" alt="A helicopter over the lake"><br><sub>A helicopter over Beira Lake</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="examples/lotus-tower/media/still_fountain.jpg" alt="The fountain on the forecourt"><br><sub>The forecourt fountain</sub></td>
    <td align="center"><img src="examples/lotus-tower/media/still_plaza.jpg" alt="The plaza at the foot of the tower"><br><sub>The plaza, close up</sub></td>
    <td align="center"><img src="examples/lotus-tower/media/film_night.jpg" alt="The tower lit at night over the city lights"><br><sub>Night: the tower's LED show</sub></td>
  </tr>
</table>
</div>

<p align="center">
  <a href="https://bishrulhaq.com/demos/lotus-tower-3d.html"><b>Open the live 3D demo</b></a><br>
  <sub>Orbit the tower, follow the bus, the train or the helicopter, drag the time from noon to night.<br>
  This demo is the hand-tuned viewer from the original Lotus Tower project; <code>pf web</code> builds a plainer page of the same kind for any place.</sub>
</p>

<p align="center">
  More stills, the full film and the run steps: <a href="examples/lotus-tower"><b>examples/lotus-tower</b></a>
</p>

## Gallery: the Burj Khalifa

<p align="center">
  <a href="https://bishrulhaq.com/demos/burj-khalifa-3d.html"><img src="examples/burj-khalifa/media/still_hero.jpg" width="900" alt="The Burj Khalifa and Downtown Dubai rendered in Blender Cycles under a clear sky"></a>
</p>

<div align="center">
<table>
  <tr>
    <td align="center" width="33%"><img src="examples/burj-khalifa/media/still_top.jpg" alt="Downtown Dubai from above: the Dubai Mall roof, the lake and the Burj's shadow"><br><sub>From above: roofs carry their plant, palms line the roads</sub></td>
    <td align="center" width="33%"><img src="examples/burj-khalifa/media/still_souk.jpg" alt="Souk Al Bahar across the lake"><br><sub>Souk Al Bahar, modelled from dated photos</sub></td>
    <td align="center" width="33%"><img src="examples/burj-khalifa/media/viewer_day.jpg" alt="The interactive page of Downtown Dubai with weather and keyboard movement"><br><sub>The page: baked Cycles light, weather, WASD</sub></td>
  </tr>
  <tr>
    <td align="center" width="33%"><img src="examples/burj-khalifa/media/still_mallroof.jpg" alt="The Dubai Mall roof with skylight vaults and plant yards"><br><sub>The Dubai Mall roof</sub></td>
    <td align="center" width="33%"><img src="examples/burj-khalifa/media/still_skyview.jpg" alt="Address Sky View, two towers joined by a bridge"><br><sub>Address Sky View</sub></td>
    <td align="center" width="33%"><img src="examples/burj-khalifa/media/inspect_address_downtown.jpg" alt="An inspection sheet: one building from every side with its faults circled"><br><sub><code>pf inspect</code>: every named building from every side</sub></td>
  </tr>
</table>
</div>

<p align="center">
  <a href="https://bishrulhaq.com/demos/burj-khalifa-3d.html"><b>Open the live page</b></a> &nbsp;·&nbsp; all 23 stills and the run steps: <a href="examples/burj-khalifa"><b>examples/burj-khalifa</b></a>
</p>

## Gallery: the Oriental Pearl Tower

<p align="center">
  <a href="https://bishrulhaq.com/demos/oriental-pearl-3d.html"><img src="examples/oriental-pearl/media/still_sunset.jpg" width="900" alt="The Oriental Pearl Tower and the Pudong skyline across the Huangpu River at sunset, rendered in Blender Cycles"></a>
</p>

<div align="center">
<table>
  <tr>
    <td align="center" width="33%"><img src="examples/oriental-pearl/media/still_night.jpg" alt="The tower at night with its spheres lit pink"><br><sub>Night: the sphere light show, the same on the page</sub></td>
    <td align="center" width="33%"><img src="examples/oriental-pearl/media/still_spheres.jpg" alt="The upper sphere and the lattice bands up close"><br><sub>Spheres, lattices and links, inspected to zero faults</sub></td>
    <td align="center" width="33%"><img src="examples/oriental-pearl/media/viewer_hero.jpg" alt="The interactive page of Lujiazui with the river and boats"><br><sub>The page: baked light, river traffic</sub></td>
  </tr>
</table>
</div>

<p align="center">
  <a href="https://bishrulhaq.com/demos/oriental-pearl-3d.html"><b>Open the live page</b></a> &nbsp;·&nbsp; the stills, the film and the run steps: <a href="examples/oriental-pearl"><b>examples/oriental-pearl</b></a>
</p>

## Gallery: the Eiffel Tower

<p align="center">
  <a href="examples/eiffel-tower/media/eiffel_tower_film.mp4"><img src="examples/eiffel-tower/media/film_sunset.jpg" width="900" alt="The Eiffel Tower lit by a low sun over the roofs of Paris, seen from the Trocadero, rendered in Blender Cycles"></a>
</p>

<div align="center">
<table>
  <tr>
    <td align="center" width="33%"><img src="examples/eiffel-tower/media/film_legs.jpg" alt="Looking up from under the tower through the first floor"><br><sub>32,263 lattice bars, seen from under the tower</sub></td>
    <td align="center" width="33%"><img src="examples/eiffel-tower/media/film_top.jpg" alt="The Champ de Mars and the Seine from straight above"><br><sub>Real ground heights from <code>pf terrain</code> (IGN)</sub></td>
    <td align="center" width="33%"><img src="examples/eiffel-tower/media/film_night.jpg" alt="The tower glowing gold at night with the sparkle and the beacon"><br><sub>Night: the sparkle and the turning beacon</sub></td>
  </tr>
</table>
</div>

<p align="center">
  <a href="examples/eiffel-tower/media/eiffel_tower_film.mp4"><b>Watch the film</b></a> &nbsp;·&nbsp; the frames, the files and the run steps: <a href="examples/eiffel-tower"><b>examples/eiffel-tower</b></a>
</p>

## What you need

- [Claude Code](https://claude.com/claude-code)
- [Blender](https://www.blender.org/download/) 4.2 or newer (tested with 5.2), Python 3.9+, `pip install pillow`
- For films: `ffmpeg`. For viewer screenshots: Chrome and `pip install websocket-client`
- A place to render: your own GPU or CPU, **or** a rented GPU on [Vast.ai](https://vast.ai) (about $0.30 to $0.50
  an hour for an RTX 4090), **or** any Linux machine you can reach over SSH

## Install

As a Claude Code skill:

```bash
git clone https://github.com/bishrulhaq/placeforge-landmark ~/.claude/skills/placeforge-landmark
```

Then ask Claude Code:

> Rebuild the Lotus Tower in Colombo from the photos in ~/Pictures/lotus. 900 m radius. I want a still, a 30 second
> film and a web page.

Claude asks for anything missing (photos, the pin, the radius, the outputs, where to render), then works through
the steps below.

## How it works

| Step | Command | What happens |
|---|---|---|
| Find the pin | `pf locate "Lotus Tower Colombo"` | Name, maps link or `lat,lon` to coordinates |
| Start a project | `pf init P --lat .. --lon .. --radius 900 --photos DIR` | `place.json`, `.env`, `landmark.py` |
| No photos? | `pf photos P` | Licensed photos near the pin and by name (Wikimedia Commons, Wikidata, Openverse), with credits. Opt-in `--browser` adds a web image search for references |
| Real map | `pf map P` | Streets, footprints, heights, water, coast, railways, parks, trees inside the radius |
| Ground heights | `pf terrain P` | A 5 m grid of real ground heights over the radius (IGN in France, open terrain tiles elsewhere): streets, water, trees and buildings follow it |
| Read the photos | `pf refs P` | Contact sheet and a pixel grid on the target photo |
| Match the camera | `pf camera P --horizon .. --base-row .. --top-row ..` | Camera distance, height, lens and compass from one photo |
| Model the landmark | edit `P/landmark.py` | The one hand-made part, measured from the photos |
| Loop | `pf render`, `pf compare`, `pf log` | Render, compare, fix the worst gap, again |
| Film | `pf film plan / render / encode` | Shots in a JSON file; frames; MP4 with fades and music |
| Web | `pf web P` | Blender to Three.js: `P/web/index.html` |

The loop is recursive: wide view first, then the district, the landmark, the street, a single detail; each level
sends fixes back to the one scene description. And each finished project adds its lessons to
`references/lessons.md`, which the skill reads before the next place.

## Where renders run

Copy `.env.example` to `.env` in your project (`pf init` does it) and choose:

```ini
PF_COMPUTE=local      # this machine: Apple Metal, NVIDIA OptiX/CUDA, AMD HIP, Intel oneAPI, else the CPU
PF_COMPUTE=vast       # rent a GPU by the hour: add VAST_API_KEY and VAST_MAX_PRICE
PF_COMPUTE=ssh        # a machine you already have: add PF_SSH_HOST, PF_SSH_USER, PF_SSH_KEY
```

Your key never leaves `.env`. A rented machine is destroyed when the frames are down (`pf gpu P down`).

## Example

```bash
pf init lotus --name "Lotus Tower" --lat 6.92703 --lon 79.85828 --radius 900 --height 351.5
cp examples/lotus-tower/place.json examples/lotus-tower/landmark.py lotus/
pf map lotus && pf assets lotus
pf web lotus            # open lotus/web/index.html
```

The Burj Khalifa works the same way with three files: `place.json`, `landmark.py` and `neighbours.py` from
`examples/burj-khalifa` (pin 25.1972198, 55.2741563, radius 1000, height 829.8).

## Honest limits

- The ground is flat unless you fetch its heights with `pf terrain` (IGN RGE ALTI in France, open terrain tiles elsewhere, which are coarser).
- Flyovers and tunnels are drawn at grade. Bridges over water get a deck.
- Beyond the detailed radius the city is generated, not mapped building by building.
- The landmark is modelled by Claude from your photos. Its quality depends on the photos (close-ups matter most)
  and on how many loops you let it run.
- Traffic follows lanes without junction rules; people only walk.
- The page `pf web` builds is plainer than the Lotus Tower live demo: no cloud layer, no mirror reflections on the
  water, no follow buttons yet.

## Credits and licences

- Code: MIT (see `LICENSE`).
- Map data: (c) [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, ODbL. Credit it wherever you
  show a result.
- Default models (cars, van, bus, people, train, helicopter): Quaternius (via Poly Pizza) and Grab3D, CC0. Ground textures: Poly Haven, CC0. The list and
  every licence: `assets.default.json`.
- Your reference photos stay yours (or their photographers'). They are references, never published by this tool.
- Photos found by `pf photos`: the licensed ones come with author and licence in `refs/CREDITS.md`. The opt-in web
  image search (`--browser`) reads a public results page with [CloakBrowser](https://github.com/CloakHQ/CloakBrowser)
  (installed on first use, version 0.6.3, free build; your own Chrome if that fails): read-only, without login, a
  few searches at most, and it stops at any verification wall. What it finds has no known licence and is for
  reference only.
