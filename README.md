<h1 align="center">placeforge-landmark</h1>

<p align="center">
  <b>Rebuild a real place in 3D from photos, a map pin and a radius.</b><br>
  Build Blender stills, films and interactive Three.js pages with Claude Code, Codex or Gemini CLI.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/licence-MIT-2ea44f" alt="MIT licence">
  <img src="https://img.shields.io/badge/Codex-skill-167d72" alt="Codex skill">
  <img src="https://img.shields.io/badge/Gemini%20CLI-skill-4285f4" alt="Gemini CLI skill">
  <img src="https://img.shields.io/badge/Claude%20Code-skill-d97757" alt="Claude Code skill">
  <img src="https://img.shields.io/badge/Blender-Cycles-ea7600" alt="Blender Cycles">
  <img src="https://img.shields.io/badge/Three.js-viewer-000000" alt="Three.js viewer">
  <img src="https://img.shields.io/badge/map%20data-OpenStreetMap-7ebc6f" alt="OpenStreetMap data">
</p>

<p align="center">
  <a href="https://bishrulhaq.com/demos/lotus-tower-3d.html"><b>Live 3D demo</b></a>
  &nbsp;·&nbsp;
  <a href="examples/lotus-tower/media/lotus_tower_film.mp4"><b>Watch the film</b></a>
  &nbsp;·&nbsp;
  <a href="https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d"><b>Read the article</b></a>
  &nbsp;·&nbsp;
  <a href="#examples"><b>Examples</b></a>
  &nbsp;·&nbsp;
  <a href="#looks"><b>Looks</b></a>
  &nbsp;·&nbsp;
  <a href="#install"><b>Install</b></a>
</p>

<p align="center">
  <a href="examples/lotus-tower/media/lotus_tower_film.mp4"><img src="examples/lotus-tower/media/preview.gif" width="900" alt="The Lotus Tower, Colombo, rebuilt in 3D: day, close-up, aerial, sunset and night"></a>
</p>

<p align="center"><sub>The Lotus Tower, Colombo, rebuilt from a few photos, a map pin and a 900 m radius (the film was made before the default became 1,500 m). Every frame is a Blender render. Click for the 50-second film with sound.</sub></p>

<p align="center">
  <a href="https://x.com/bishrulhaq/status/2126147732389957939">
    <img src="https://img.shields.io/badge/Watch%20the%20film%20on%20X-000000?style=for-the-badge&logo=x&logoColor=white" alt="Watch the film on X">
  </a>
</p>

## What it does

You give it reference photos of a place, its spot on the map and how many metres around it you want. It builds the
place in Blender on real OpenStreetMap data, models the landmark from your photos, and improves the result in a
loop: render, compare with the photo by numbers and by eye, fix the worst gap, render again.

<div align="center">
<table>
  <tr>
    <td align="center" width="33%"><a href="examples/lotus-tower"><img src="docs/cards/what-stills.webp" alt="A Cycles still of the Lotus Tower matched to a reference photo"></a><br><b>Stills</b><br><sub>Blender Cycles, matched to your reference photo</sub></td>
    <td align="center" width="33%"><a href="examples/lotus-tower/media/lotus_tower_film.mp4"><img src="docs/cards/what-film.webp" alt="A frame of the film at sunset"></a><br><b>A film</b><br><sub>Any length: day, sunset, night, with traffic, people, trains and a helicopter</sub></td>
    <td align="center" width="33%"><a href="https://bishrulhaq.com/demos/lotus-tower-3d.html"><img src="docs/cards/what-page.webp" alt="The interactive Three.js page"></a><br><b>An interactive page</b><br><sub>One HTML file: orbit, views, time of day, weather, looks, image export</sub></td>
  </tr>
</table>
</div>

<a id="examples"></a>
## Examples

Seventeen places, all built with the same commands. Each folder has the scene files and the steps to run them, and every
place has a live 3D page you can open in your browser. Lotus Tower, Burj Khalifa, Oriental Pearl and Eiffel Tower also
have stills and a film.

<div align="center">
<table>
  <tr>
    <td colspan="2" valign="top" align="center">
      <a href="examples/lotus-tower"><img width="100%" src="docs/cards/lotus-tower.webp" alt="The Lotus Tower and Beira Lake from a drone"></a><br>
      <b>Lotus Tower</b>, Colombo · 351.5 m<br>
      <sub><a href="https://bishrulhaq.com/demos/lotus-tower-3d.html">Live page</a> · <a href="examples/lotus-tower/media/lotus_tower_film.mp4">Film</a> · <a href="examples/lotus-tower">Folder</a></sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top" align="center">
      <a href="examples/burj-khalifa"><img width="100%" src="docs/cards/burj-khalifa.webp" alt="The Burj Khalifa and Downtown Dubai"></a><br>
      <b>Burj Khalifa</b>, Dubai · 829.8 m<br>
      <sub><a href="https://bishrulhaq.com/demos/burj-khalifa-3d.html">Live page</a> · <a href="examples/burj-khalifa/media/burj_khalifa_film.mp4">Film</a> · <a href="examples/burj-khalifa">Folder</a></sub>
    </td>
    <td width="50%" valign="top" align="center">
      <a href="examples/oriental-pearl"><img width="100%" src="docs/cards/oriental-pearl.webp" alt="The Oriental Pearl Tower across the Huangpu at sunset"></a><br>
      <b>Oriental Pearl Tower</b>, Shanghai · 468 m<br>
      <sub><a href="https://bishrulhaq.com/demos/oriental-pearl-3d.html">Live page</a> · <a href="examples/oriental-pearl/media/oriental_pearl_film.mp4">Film</a> · <a href="examples/oriental-pearl">Folder</a></sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top" align="center">
      <a href="examples/eiffel-tower"><img width="100%" src="docs/cards/eiffel-tower.webp" alt="The Eiffel Tower in a low sun seen from the Trocadero"></a><br>
      <b>Eiffel Tower</b>, Paris · 330 m<br>
      <sub><a href="https://bishrulhaq.com/demos/eiffel-tower-3d.html">Live page</a> · <a href="examples/eiffel-tower/media/eiffel_tower_film.mp4">Film</a> · <a href="examples/eiffel-tower">Folder</a></sub>
    </td>
    <td width="50%" valign="top" align="center">
      <a href="examples/taj-mahal"><img width="100%" src="docs/cards/taj-mahal.webp" alt="The Taj Mahal and its walled garden beside the Yamuna as a miniature"></a><br>
      <b>Taj Mahal</b>, Agra · 73 m<br>
      <sub><a href="https://bishrulhaq.com/demos/taj-mahal-3d.html">Live page</a> · <a href="examples/taj-mahal">Folder</a></sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top" align="center">
      <a href="examples/golden-gate-bridge"><img width="100%" src="docs/cards/golden-gate-bridge.webp" alt="The Golden Gate Bridge across the strait as a miniature, with the Marin Headlands behind"></a><br>
      <b>Golden Gate Bridge</b>, San Francisco · 227.4 m towers<br>
      <sub><a href="https://bishrulhaq.com/demos/golden-gate-bridge-3d.html">Live page</a> · <a href="examples/golden-gate-bridge">Folder</a></sub>
    </td>
    <td width="50%" valign="top" align="center">
      <a href="examples/sydney-opera-house"><img width="100%" src="docs/cards/sydney-opera-house.webp" alt="The Sydney Opera House on Bennelong Point as a miniature, with the Harbour Bridge behind"></a><br>
      <b>Sydney Opera House</b>, Sydney · 67 m<br>
      <sub><a href="https://bishrulhaq.com/demos/sydney-opera-house-3d.html">Live page</a> · <a href="examples/sydney-opera-house">Folder</a></sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top" align="center">
      <a href="examples/petronas-towers"><img width="100%" src="docs/cards/petronas-towers.webp" alt="The Petronas Twin Towers and their skybridge over KLCC Park as a miniature"></a><br>
      <b>Petronas Twin Towers</b>, Kuala Lumpur · 451.9 m<br>
      <sub><a href="https://bishrulhaq.com/demos/petronas-towers-3d.html">Live page</a> · <a href="examples/petronas-towers">Folder</a></sub>
    </td>
    <td width="50%" valign="top" align="center">
      <a href="examples/colosseum"><img width="100%" src="docs/cards/colosseum.webp" alt="The Colosseum in Rome as a miniature, with its tall north wall and the lower broken south ring"></a><br>
      <b>Colosseum</b>, Rome · 48.5 m<br>
      <sub><a href="https://bishrulhaq.com/demos/colosseum-3d.html">Live page</a> · <a href="examples/colosseum">Folder</a></sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top" align="center">
      <a href="examples/machu-picchu"><img width="100%" src="docs/cards/machu-picchu.webp" alt="Machu Picchu as a miniature, with Huayna Picchu behind and the Urubamba gorge on both sides"></a><br>
      <b>Machu Picchu</b>, Peru · 2,430 m<br>
      <sub><a href="https://bishrulhaq.com/demos/machu-picchu-3d.html">Live page</a> · <a href="examples/machu-picchu">Folder</a></sub>
    </td>
    <td width="50%" valign="top" align="center">
      <a href="examples/kiyomizu-dera"><img width="100%" src="docs/cards/kiyomizu-dera.webp" alt="Kiyomizu-dera in Kyoto as a miniature: the main hall on its timber stage among autumn trees, the pagoda behind"></a><br>
      <b>Kiyomizu-dera</b>, Kyoto · stage 13 m above the slope<br>
      <sub><a href="https://bishrulhaq.com/demos/kiyomizu-dera-3d.html">Live page</a> · <a href="examples/kiyomizu-dera">Folder</a></sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top" align="center">
      <a href="examples/tokyo-tower"><img width="100%" src="docs/cards/tokyo-tower.webp" alt="Tokyo Tower in its district: orange and white lattice tower, the towers of Minato behind"></a><br>
      <b>Tokyo Tower</b>, Tokyo · 333 m, four published figures checked<br>
      <sub><a href="https://bishrulhaq.com/demos/tokyo-tower-3d.html">Live page</a> · <a href="examples/tokyo-tower">Folder</a></sub>
    </td>
    <td width="50%" valign="top" align="center">
      <a href="examples/washington-monument"><img width="100%" src="docs/cards/washington-monument.webp" alt="Washington Monument on the National Mall"></a><br>
      <b>Washington Monument</b>, Washington, DC · three published dimensions checked<br>
      <sub><a href="https://bishrulhaq.com/demos/washington-monument-3d.html">Live page</a> · <a href="examples/washington-monument">Folder</a></sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top" align="center">
      <a href="examples/montreal-biosphere"><img width="100%" src="docs/cards/montreal-biosphere.webp" alt="The Montreal Biosphere on Île Sainte-Hélène, a steel lattice dome with glass panes, the downtown towers and Mount Royal behind"></a><br>
      <b>Montreal Biosphere</b>, Montréal · 62 m, 16-frequency geodesic dome<br>
      <sub><a href="https://bishrulhaq.com/demos/montreal-biosphere-3d.html">Live page</a> · <a href="examples/montreal-biosphere">Folder</a></sub>
    </td>
    <td width="50%" valign="top" align="center">
      <a href="examples/leaning-tower-of-pisa"><img width="100%" src="docs/cards/leaning-tower-of-pisa.webp" alt="The Leaning Tower of Pisa with the Cathedral and the Baptistery on the lawns of Piazza dei Miracoli, the old town of terracotta roofs behind"></a><br>
      <b>Leaning Tower of Pisa</b>, Pisa · 56.7 m, 3.97° lean, six published dimensions checked<br>
      <sub><a href="https://bishrulhaq.com/demos/leaning-tower-of-pisa-3d.html">Live page</a> · <a href="examples/leaning-tower-of-pisa">Folder</a></sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top" align="center">
      <a href="examples/neuschwanstein"><img width="100%" src="docs/cards/neuschwanstein.webp" alt="Neuschwanstein Castle in snow: the red gatehouse, the white towers and the forest all round"></a><br>
      <b>Neuschwanstein Castle</b>, Bavaria · 65 m north tower, on 1 m survey ground<br>
      <sub><a href="https://bishrulhaq.com/demos/neuschwanstein-3d.html">Live page</a> · <a href="examples/neuschwanstein">Folder</a></sub>
    </td>
    <td width="50%" valign="top" align="center">
      <a href="examples/chateau-frontenac"><img width="100%" src="docs/cards/chateau-frontenac.webp" alt="Château Frontenac in snow: the copper roofs, the central tower and the terrace over the St Lawrence"></a><br>
      <b>Château Frontenac</b>, Québec City · 79.9 m, roofs measured from laser survey points<br>
      <sub><a href="https://bishrulhaq.com/demos/chateau-frontenac-3d.html">Live page</a> · <a href="examples/chateau-frontenac">Folder</a></sub>
    </td>
  </tr>
</table>
</div>

<a id="looks"></a>
## Looks

You can draw the same scene three ways. Set `look.style=photo | diorama | watercolour` in `place.json`
or on any render command. The web page has a Look switch and a Save image button (a PNG of the view, up to 4K).

| | Diorama | Watercolour |
|---|---|---|
| **Lotus Tower** | <img src="examples/lotus-tower/media/style_diorama.jpg" width="420" alt="The Lotus Tower as a miniature diorama"> | <img src="examples/lotus-tower/media/style_watercolour.jpg" width="420" alt="The Lotus Tower as a watercolour painting"> |
| **Burj Khalifa** | <img src="examples/burj-khalifa/media/style_diorama.jpg" width="420" alt="Downtown Dubai as a miniature diorama"> | <img src="examples/burj-khalifa/media/style_watercolour.jpg" width="420" alt="Downtown Dubai as a watercolour painting"> |
| **Oriental Pearl** | <img src="examples/oriental-pearl/media/style_diorama.jpg" width="420" alt="Lujiazui as a miniature diorama"> | <img src="examples/oriental-pearl/media/style_watercolour.jpg" width="420" alt="Lujiazui as a watercolour painting"> |
| **Eiffel Tower** | <img src="examples/eiffel-tower/media/style_diorama.jpg" width="420" alt="Paris as a miniature diorama"> | <img src="examples/eiffel-tower/media/style_watercolour.jpg" width="420" alt="Paris as a watercolour painting"> |
| **Taj Mahal** | <img src="examples/taj-mahal/media/style_diorama.jpg" width="420" alt="The Taj Mahal complex as a miniature diorama"> | <img src="examples/taj-mahal/media/style_watercolour.jpg" width="420" alt="The Taj Mahal complex as a watercolour painting"> |
| **Golden Gate** | <img src="examples/golden-gate-bridge/media/style_diorama.jpg" width="420" alt="The Golden Gate Bridge as a miniature diorama"> | <img src="examples/golden-gate-bridge/media/style_watercolour.jpg" width="420" alt="The Golden Gate Bridge as a watercolour painting"> |
| **Sydney Opera House** | <img src="examples/sydney-opera-house/media/style_diorama.jpg" width="420" alt="The Sydney Opera House and the Harbour Bridge as a miniature diorama"> | <img src="examples/sydney-opera-house/media/style_watercolour.jpg" width="420" alt="The Sydney Opera House and the Harbour Bridge as a watercolour painting"> |
| **Petronas Towers** | <img src="examples/petronas-towers/media/style_diorama.jpg" width="420" alt="The Petronas Twin Towers as a miniature diorama"> | <img src="examples/petronas-towers/media/style_watercolour.jpg" width="420" alt="The Petronas Twin Towers as a watercolour painting"> |
| **Colosseum** | <img src="examples/colosseum/media/style_diorama.jpg" width="420" alt="The Colosseum as a miniature diorama"> | <img src="examples/colosseum/media/style_watercolour.jpg" width="420" alt="The Colosseum as a watercolour painting"> |
| **Machu Picchu** | <img src="examples/machu-picchu/media/style_diorama.jpg" width="420" alt="Machu Picchu as a miniature diorama"> | <img src="examples/machu-picchu/media/style_watercolour.jpg" width="420" alt="Machu Picchu as a watercolour painting"> |
| **Kiyomizu-dera** | <img src="examples/kiyomizu-dera/media/style_diorama.jpg" width="420" alt="Kiyomizu-dera as a miniature diorama"> | <img src="examples/kiyomizu-dera/media/style_watercolour.jpg" width="420" alt="Kiyomizu-dera as a watercolour painting"> |
| **Montreal Biosphere** | <img src="examples/montreal-biosphere/media/style_diorama.jpg" width="420" alt="The Montreal Biosphere as a miniature diorama"> | <img src="examples/montreal-biosphere/media/style_watercolour.jpg" width="420" alt="The Montreal Biosphere as a watercolour painting"> |

Photo, the default, uses physically based light and is matched to your reference photo. Diorama turns the place
into a model city on a table: clean walls, saturated colour, a soft sun, faceted trees in greens with a few autumn colours,
toy clouds, teal water and a tilt-shift blur that fades out at street level. Watercolour paints it as a sketch, with brush patches, wet edges
that wander, pigment along the edges, uneven washes, paper grain and a ragged paper border.

Cars, buses, trains, boats, people and the helicopter follow the look too: toy plastic in the diorama, matte paint
in the watercolour. The images above are from the web page (`#view&style=diorama`); Cycles renders the same styles.

### Weather, seasons and life on the page

The web page has a Weather menu (with rain), a Season menu (summer, autumn, winter, winter with no snow, blossom), a Sun height slider
and a Wind slider. Trees and palms sway in passing gusts. As the sun goes down, the windows, street lamps and car lights
switch on one at a time. Winter brings snow and frozen-looking water, autumn leaves that fall from the trees near you, blossom pink crowns and
petals, rain streaks, puddles and rings on the water. Boats leave wakes, foam laps the sea shore, birds circle over parks
and water, a few chimneys smoke and hot-air balloons drift over the city by day. Each of these has a tick box under
Extras. A sound button, off by default, plays city hum, wind, birds, rain and water, all synthesised in the browser.
The same settings work in the address: `#season=winter&weather=rain&wind=1.5`.

Things that move in the real place move here too. Clock faces show the local time, flags follow the wind, and fountains
play during their real opening hours when you give them. After dark, fewer people are out, and buses, trains and boats
have their cabins lit.

### Postcard loops

`pf loop P` records the page as a video that repeats without a seam: 8 seconds at 30 fps by default, in 9:16, 16:9
or 1:1, with a slow orbit and a one second crossfade from the end into the start. `--style`, `--season`, `--t` and
`--view` pick the shot, `--watermark logo.png` puts your logo on every frame and `--gif` writes a GIF next to the MP4.

## The render and compare loop

<p align="center">
  <img src="examples/lotus-tower/media/loop_progress.jpg" width="900" alt="Four renders of the same view, from loop 1 to loop 22, each with what changed and its difference from the reference photo">
</p>

<p align="center"><sub>Loop 1 to loop 22 of the Lotus Tower. The bar is the difference from the reference photo: lower is better.</sub></p>

Each round renders, compares and fixes the one to three largest gaps. It starts with the wide view, then moves to the
district, the landmark, the street and single details. Each finished project adds its lessons to `references/lessons.md`, which the
skill reads before the next place.

<details>
<summary><b>More from each place</b> (stills, night, close-ups, inspection sheets)</summary>

### Lotus Tower

<div align="center">
<table>
  <tr>
    <td align="center" width="33%"><img src="examples/lotus-tower/media/viewer_night.jpg" alt="The interactive page at night"><br><sub>The page after dark</sub></td>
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

### Burj Khalifa

<div align="center">
<table>
  <tr>
    <td align="center" width="33%"><img src="examples/burj-khalifa/media/still_top.jpg" alt="Downtown Dubai from above"><br><sub>From above: roofs carry their plant, palms line the roads</sub></td>
    <td align="center" width="33%"><img src="examples/burj-khalifa/media/still_souk.jpg" alt="Souk Al Bahar across the lake"><br><sub>Souk Al Bahar, modelled from dated photos</sub></td>
    <td align="center" width="33%"><img src="examples/burj-khalifa/media/viewer_day.jpg" alt="The interactive page of Downtown Dubai"><br><sub>The page: baked Cycles light, weather, WASD</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="examples/burj-khalifa/media/still_mallroof.jpg" alt="The Dubai Mall roof"><br><sub>The Dubai Mall roof</sub></td>
    <td align="center"><img src="examples/burj-khalifa/media/still_skyview.jpg" alt="Address Sky View"><br><sub>Address Sky View</sub></td>
    <td align="center"><img src="examples/burj-khalifa/media/inspect_address_downtown.jpg" alt="An inspection sheet"><br><sub><code>pf inspect</code>: every named building from every side</sub></td>
  </tr>
</table>
</div>

### Oriental Pearl Tower

<div align="center">
<table>
  <tr>
    <td align="center" width="33%"><img src="examples/oriental-pearl/media/still_night.jpg" alt="The tower at night with its spheres lit pink"><br><sub>Night: the sphere light show, the same on the page</sub></td>
    <td align="center" width="33%"><img src="examples/oriental-pearl/media/still_spheres.jpg" alt="The upper sphere and the lattice bands up close"><br><sub>Spheres, lattices and links, inspected to zero faults</sub></td>
    <td align="center" width="33%"><img src="examples/oriental-pearl/media/viewer_hero.jpg" alt="The interactive page of Lujiazui"><br><sub>The page: baked light, river traffic</sub></td>
  </tr>
</table>
</div>

### Eiffel Tower

<div align="center">
<table>
  <tr>
    <td align="center" width="33%"><img src="examples/eiffel-tower/media/film_legs.jpg" alt="Looking up from under the tower"><br><sub>32,263 lattice bars, seen from under the tower</sub></td>
    <td align="center" width="33%"><img src="examples/eiffel-tower/media/film_top.jpg" alt="The Champ de Mars and the Seine from above"><br><sub>Real ground heights from <code>pf terrain</code> (IGN)</sub></td>
    <td align="center" width="33%"><img src="examples/eiffel-tower/media/film_night.jpg" alt="The tower glowing gold at night"><br><sub>Night: the sparkle and the turning beacon</sub></td>
  </tr>
</table>
</div>

</details>

<a id="install"></a>
## Install

What you need:

- [Claude Code](https://claude.com/claude-code), [Codex](https://developers.openai.com/codex/skills/) or [Gemini CLI](https://geminicli.com/docs/cli/skills/)
- [Blender](https://www.blender.org/download/) 4.2 or newer (tested with 5.2), Python 3.9+, `pip install pillow`
- For `pf relief` (hills and mountains): `pip install numpy scipy`
- For islands in rivers and lakes: `pip install shapely`
- For films: `ffmpeg`. For page screenshots: Chrome and `pip install websocket-client`
- Somewhere to render: your own GPU or CPU, a rented GPU on [Vast.ai](https://vast.ai) (about $0.30 to $0.50 an
  hour for an RTX 4090), or any Linux machine you can reach over SSH

### Codex and Gemini CLI

Both tools find the same skill, so for a personal install you only clone it once.

```bash
git clone https://github.com/bishrulhaq/placeforge-landmark ~/.agents/skills/placeforge-landmark
python3 ~/.agents/skills/placeforge-landmark/bin/pf doctor
```

In Codex, open `/skills` or type `$placeforge-landmark` followed by your request.
In Gemini CLI, run `/skills reload` and `/skills list`, then ask to use PlaceForge Landmark.
Approve activation when prompted. Restart the client if discovery has not refreshed.

### Claude Code

```bash
git clone https://github.com/bishrulhaq/placeforge-landmark ~/.claude/skills/placeforge-landmark
```

Invoke `/placeforge-landmark` with your request.

### Already have a checkout?

From the checkout, link it to an existing project directory. Use your home directory in place of the
project path for personal installation. Links require symlink support and keep using this checkout as it changes.

```bash
python3 tools/link_skill.py "/path/to/project"           # Codex and Gemini CLI
python3 tools/link_skill.py "/path/to/project" --claude  # Claude Code
```

### Example prompt

> Rebuild the Lotus Tower in Colombo from the photos in ~/Pictures/lotus. 1,500 m radius. I want a still, a 30 second
> film and a web page.

Your agent asks for anything missing (photos, the pin, the radius, the outputs, where to render), then works through
the steps below.

## How it works

| Step | Command | What happens |
|---|---|---|
| Find the pin | `pf locate "Lotus Tower Colombo"` | Name, maps link or `lat,lon` to coordinates |
| Start a project | `pf init P --lat .. --lon .. --radius 900 --photos DIR` | `place.json`, `.env`, `landmark.py` |
| No photos? | `pf photos P` | Licensed photos by name and near the pin (Wikimedia Commons, Wikidata, Openverse), with credits. Opt-in `--browser` adds a web image search for references |
| Real map | `pf map P` | Streets, footprints, heights, water, coast, railways, parks, trees inside the radius |
| Ground heights | `pf terrain P` | A 5 m grid of real ground heights (IGN in France, GSI in Japan, USGS 3DEP in the US, open terrain tiles elsewhere) |
| Far hills | `pf relief P` | Real hills and mountains out to 28 km, for inland places |
| Building heights | `pf heights P` | Surveyed heights for footprints the map has none for (Project PLATEAU in Japan, any city GeoJSON elsewhere) |
| Read the photos | `pf refs P` | Contact sheet and a pixel grid on the target photo |
| Match the camera | `pf camera P --horizon .. --base-row .. --top-row ..` | Camera distance, height, lens and compass from one photo |
| Model the landmark | edit `P/landmark.py` | The one hand-made part, measured from the photos |
| Check the figures | `pf verify P` | Published dimensions in `place.json` `facts` against what the model measures: `renders/ACCURACY.md` |
| Check the shape | `pf outline P <render>` | The skyline of photo and render, scored without light or season. `pf camera --photo` adds more photos to check against |
| Count a facade | `pf facade P <photo> --quad ..` | Floors and bays of one facade, counted from a photo |
| Loop | `pf render`, `pf compare`, `pf log` | Render, compare, fix the worst gap, again |
| Pick a look | `pf render P look.style=diorama` | Photo, diorama or watercolour, for stills, films and the page |
| Film | `pf film plan / render / encode` | Shots in a JSON file, frames, an MP4 with fades and music |
| Web | `pf web P` | Blender to Three.js: `P/web/index.html` |

## Where renders run

Copy `.env.example` to `.env` in your project (`pf init` does it) and choose one:

```ini
PF_COMPUTE=local      # this machine: Apple Metal, NVIDIA OptiX/CUDA, AMD HIP, Intel oneAPI, else the CPU
PF_COMPUTE=vast       # rent a GPU by the hour: add VAST_API_KEY and VAST_MAX_PRICE
PF_COMPUTE=ssh        # a machine you already have: add PF_SSH_HOST, PF_SSH_USER, PF_SSH_KEY
```

Your key never leaves `.env`. A rented machine is destroyed once the frames are down (`pf gpu P down`).

## Quick start with an example

Run these from the placeforge-landmark folder.

```bash
python3 bin/pf init lotus --name "Lotus Tower" --lat 6.92703 --lon 79.85828 --radius 1500 --height 351.5
cp examples/lotus-tower/place.json examples/lotus-tower/landmark.py lotus/
python3 bin/pf map lotus && python3 bin/pf assets lotus
python3 bin/pf web lotus            # open lotus/web/index.html, then try Look: diorama
```

The Burj Khalifa works the same way with `place.json`, `landmark.py` and `neighbours.py` from
`examples/burj-khalifa` (pin 25.1972198, 55.2741563, radius 1500, height 829.8).

## Limits

- The ground is flat unless you fetch its heights with `pf terrain` (IGN RGE ALTI in France, GSI in Japan, USGS 3DEP in the contiguous US, coarser open terrain tiles elsewhere).
- Building heights the map lacks are guessed unless `pf heights` finds a survey: automatic in Japan, from a GeoJSON file you supply elsewhere.
- Flyovers and tunnels are drawn at grade. Bridges over water get a deck.
- Beyond the detailed radius the city is the mapped far ring (every mapped building out to `far_radius_m`, drawn as simple boxes). The engine generates buildings there only when fewer than 400 are mapped.
- The agent models the landmark from your photos. Its quality depends on the photos (close-ups matter most) and on
  how many loops you let it run.
- Traffic follows lanes without junction rules. People walk or stand. They do not sit or cross a street.
- The diorama and watercolour looks are filters and material changes on the same 3D models. The watercolour
  page is heavier to draw than the others.

## Credits and licences

- Code: MIT (see `LICENSE`).
- Map data: (c) [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, ODbL. Credit it wherever you
  show a result.
- Default models (cars, van, bus, people, train, helicopter): Quaternius (via Poly Pizza) and Grab3D, CC0. Ground
  textures: Poly Haven, CC0. The list and every licence: `assets.default.json`.
- The Neuschwanstein and Château Frontenac examples use government survey data and other open data. Each folder
  lists the credit lines to show with a result.
- Your reference photos stay yours (or their photographers'). They are references, never published by this tool.
- Photos found by `pf photos`: the licensed ones come with author and licence in `refs/CREDITS.md`. The opt-in web
  image search (`--browser`) reads a public results page with [CloakBrowser](https://github.com/CloakHQ/CloakBrowser)
  (installed on first use, version 0.6.3, free build; your own Chrome if that fails): read-only, without login, a
  few searches at most, and it stops at any verification wall. What it finds has no known licence and is for
  reference only.
