<h1 align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/banner.webp">
    <img src="docs/banner-moving.webp" alt="PlaceForge: any real place, rebuilt in 3D from photos and a map pin. Flat maps of London, Istanbul and Singapore rise into model cities." width="100%">
  </picture>
</h1>

<p align="center">
  PlaceForge is a skill for Claude Code, Codex and Gemini CLI.<br>
  Your agent builds the place in Blender on real map data. You get stills, a film or a 3D page you can explore.
</p>

<p align="center">
  <a href="https://bishrulhaq.com/world"><b>Open the world</b></a> &nbsp;·&nbsp;
  <a href="#places"><b>76 places</b></a> &nbsp;·&nbsp;
  <a href="#install"><b>Install</b></a> &nbsp;·&nbsp;
  <a href="https://bishrulhaq.com/posts/rebuild-any-landmark-in-3d"><b>How it was made</b></a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-2ea44f" alt="MIT licence"></a>
  <img src="https://img.shields.io/badge/Blender-4.2%2B-ea7600" alt="Blender 4.2 or newer">
  <img src="https://img.shields.io/badge/map%20data-OpenStreetMap-7ebc6f" alt="OpenStreetMap data">
</p>

## Ask for a place

> Rebuild the Lotus Tower in Colombo from the photos in ~/Pictures/lotus. 1,500 m radius. I want a still, a 30 second
> film and a web page.

Every street, building outline, river and park comes from OpenStreetMap. Your agent models the landmark from your photos.
It renders the scene, compares it with a photo, fixes the biggest difference and repeats. You can ask for any of these:

<table>
  <tr>
    <td align="center" width="33%" valign="top"><a href="examples/lotus-tower"><img src="docs/cards/what-stills.webp" alt="A still of the Lotus Tower matched to a reference photo"></a><br><b>Stills</b><br><sub>Blender renders, matched to your photo</sub></td>
    <td align="center" width="33%" valign="top"><a href="examples/lotus-tower/media/lotus_tower_film.mp4"><img src="docs/cards/what-film.webp" alt="A frame of the Lotus Tower film at sunset"></a><br><b>A film</b><br><sub>Day, sunset and night, with traffic, people and trains. <a href="https://x.com/bishrulhaq/status/2126147732389957939">Watch on X</a></sub></td>
    <td align="center" width="33%" valign="top"><a href="https://bishrulhaq.com/world?place=lotus-tower"><img src="docs/cards/what-page.webp" alt="The interactive page of the Lotus Tower"></a><br><b>A 3D page</b><br><sub>One HTML file. Change the time, weather and season</sub></td>
  </tr>
</table>

<a id="places"></a><a id="examples"></a>
## 76 places

The first 30 were built for a challenge [on X](https://x.com/bishrulhaq): 30 landmarks in 30 days. Forty-six more came after it.
You can walk into 75 of them from [one globe](https://bishrulhaq.com/world): pick a place and it opens in 3D in your browser.
Their code is in [`examples`](examples), so you can build them yourself.

<table>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=eiffel-tower"><img width="100%" src="docs/wall/eiffel-tower.webp" alt="Eiffel Tower, Paris, as a miniature"></a><br>
      <b>Eiffel Tower</b><br><sub>Paris</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=eiffel-tower">Open in 3D</a> · <a href="examples/eiffel-tower/media/eiffel_tower_film.mp4">Film</a> · <a href="examples/eiffel-tower">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=lotus-tower"><img width="100%" src="docs/wall/lotus-tower.webp" alt="Lotus Tower, Colombo, as a miniature"></a><br>
      <b>Lotus Tower</b><br><sub>Colombo</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=lotus-tower">Open in 3D</a> · <a href="examples/lotus-tower/media/lotus_tower_film.mp4">Film</a> · <a href="examples/lotus-tower">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=burj-khalifa"><img width="100%" src="docs/wall/burj-khalifa.webp" alt="Burj Khalifa, Dubai, as a miniature"></a><br>
      <b>Burj Khalifa</b><br><sub>Dubai</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=burj-khalifa">Open in 3D</a> · <a href="examples/burj-khalifa/media/burj_khalifa_film.mp4">Film</a> · <a href="examples/burj-khalifa">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=oriental-pearl"><img width="100%" src="docs/wall/oriental-pearl.webp" alt="Oriental Pearl, Shanghai, as a miniature"></a><br>
      <b>Oriental Pearl</b><br><sub>Shanghai</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=oriental-pearl">Open in 3D</a> · <a href="examples/oriental-pearl/media/oriental_pearl_film.mp4">Film</a> · <a href="examples/oriental-pearl">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=taj-mahal"><img width="100%" src="docs/wall/taj-mahal.webp" alt="Taj Mahal, Agra, as a miniature"></a><br>
      <b>Taj Mahal</b><br><sub>Agra</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=taj-mahal">Open in 3D</a> · <a href="examples/taj-mahal">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=machu-picchu"><img width="100%" src="docs/wall/machu-picchu.webp" alt="Machu Picchu, Peru, as a miniature"></a><br>
      <b>Machu Picchu</b><br><sub>Peru</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=machu-picchu">Open in 3D</a> · <a href="examples/machu-picchu">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=colosseum"><img width="100%" src="docs/wall/colosseum.webp" alt="Colosseum, Rome, as a miniature"></a><br>
      <b>Colosseum</b><br><sub>Rome</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=colosseum">Open in 3D</a> · <a href="examples/colosseum">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=golden-gate-bridge"><img width="100%" src="docs/wall/golden-gate-bridge.webp" alt="Golden Gate, San Francisco, as a miniature"></a><br>
      <b>Golden Gate</b><br><sub>San Francisco</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=golden-gate-bridge">Open in 3D</a> · <a href="examples/golden-gate-bridge">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=sydney-opera-house"><img width="100%" src="docs/wall/sydney-opera-house.webp" alt="Opera House, Sydney, as a miniature"></a><br>
      <b>Opera House</b><br><sub>Sydney</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=sydney-opera-house">Open in 3D</a> · <a href="examples/sydney-opera-house">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=petronas-towers"><img width="100%" src="docs/wall/petronas-towers.webp" alt="Petronas Towers, Kuala Lumpur, as a miniature"></a><br>
      <b>Petronas Towers</b><br><sub>Kuala Lumpur</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=petronas-towers">Open in 3D</a> · <a href="examples/petronas-towers">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=montreal-biosphere"><img width="100%" src="docs/wall/montreal-biosphere.webp" alt="Biosphere, Montréal, as a miniature"></a><br>
      <b>Biosphere</b><br><sub>Montréal</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=montreal-biosphere">Open in 3D</a> · <a href="examples/montreal-biosphere">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=kiyomizu-dera"><img width="100%" src="docs/wall/kiyomizu-dera.webp" alt="Kiyomizu-dera, Kyoto, as a miniature"></a><br>
      <b>Kiyomizu-dera</b><br><sub>Kyoto</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=kiyomizu-dera">Open in 3D</a> · <a href="examples/kiyomizu-dera">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=tokyo-tower"><img width="100%" src="docs/wall/tokyo-tower.webp" alt="Tokyo Tower, Tokyo, as a miniature"></a><br>
      <b>Tokyo Tower</b><br><sub>Tokyo</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=tokyo-tower">Open in 3D</a> · <a href="examples/tokyo-tower">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=washington-monument"><img width="100%" src="docs/wall/washington-monument.webp" alt="Washington Monument, Washington, DC, as a miniature"></a><br>
      <b>Washington Monument</b><br><sub>Washington, DC</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=washington-monument">Open in 3D</a> · <a href="examples/washington-monument">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=leaning-tower-of-pisa"><img width="100%" src="docs/wall/leaning-tower-of-pisa.webp" alt="Leaning Tower, Pisa, as a miniature"></a><br>
      <b>Leaning Tower</b><br><sub>Pisa</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=leaning-tower-of-pisa">Open in 3D</a> · <a href="examples/leaning-tower-of-pisa">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=giza-pyramids"><img width="100%" src="docs/wall/giza-pyramids.webp" alt="Pyramids, Giza, as a miniature"></a><br>
      <b>Pyramids</b><br><sub>Giza</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=giza-pyramids">Open in 3D</a> · <a href="examples/giza-pyramids">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=big-ben"><img width="100%" src="docs/wall/big-ben.webp" alt="Big Ben, London, as a miniature"></a><br>
      <b>Big Ben</b><br><sub>London</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=big-ben">Open in 3D</a> · <a href="examples/big-ben">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=neuschwanstein"><img width="100%" src="docs/wall/neuschwanstein.webp" alt="Neuschwanstein, Bavaria, as a miniature"></a><br>
      <b>Neuschwanstein</b><br><sub>Bavaria</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=neuschwanstein">Open in 3D</a> · <a href="examples/neuschwanstein">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=chateau-frontenac"><img width="100%" src="docs/wall/chateau-frontenac.webp" alt="Château Frontenac, Québec City, as a miniature"></a><br>
      <b>Château Frontenac</b><br><sub>Québec City</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=chateau-frontenac">Open in 3D</a> · <a href="examples/chateau-frontenac">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://x.com/bishrulhaq/status/2136379252098683093"><img width="100%" src="docs/wall/silent-night-chapel.webp" alt="Silent Night Chapel, Oberndorf, as a miniature"></a><br>
      <b>Silent Night Chapel</b><br><sub>Oberndorf</sub><br>
      <sub><a href="https://x.com/bishrulhaq/status/2136379252098683093">See it on X</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=atomium"><img width="100%" src="docs/wall/atomium.webp" alt="Atomium, Brussels, as a miniature"></a><br>
      <b>Atomium</b><br><sub>Brussels</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=atomium">Open in 3D</a> · <a href="examples/atomium">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=space-needle"><img width="100%" src="docs/wall/space-needle.webp" alt="Space Needle, Seattle, as a miniature"></a><br>
      <b>Space Needle</b><br><sub>Seattle</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=space-needle">Open in 3D</a> · <a href="examples/space-needle">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=tower-bridge"><img width="100%" src="docs/wall/tower-bridge.webp" alt="Tower Bridge, London, as a miniature"></a><br>
      <b>Tower Bridge</b><br><sub>London</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=tower-bridge">Open in 3D</a> · <a href="examples/tower-bridge">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=marina-bay-sands"><img width="100%" src="docs/wall/marina-bay-sands.webp" alt="Marina Bay Sands, Singapore, as a miniature"></a><br>
      <b>Marina Bay Sands</b><br><sub>Singapore</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=marina-bay-sands">Open in 3D</a> · <a href="examples/marina-bay-sands">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=gateway-arch"><img width="100%" src="docs/wall/gateway-arch.webp" alt="Gateway Arch, St. Louis, as a miniature"></a><br>
      <b>Gateway Arch</b><br><sub>St. Louis</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=gateway-arch">Open in 3D</a> · <a href="examples/gateway-arch">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=taipei-101"><img width="100%" src="docs/wall/taipei-101.webp" alt="Taipei 101, Taipei, as a miniature"></a><br>
      <b>Taipei 101</b><br><sub>Taipei</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=taipei-101">Open in 3D</a> · <a href="examples/taipei-101">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=cn-tower"><img width="100%" src="docs/wall/cn-tower.webp" alt="CN Tower, Toronto, as a miniature"></a><br>
      <b>CN Tower</b><br><sub>Toronto</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=cn-tower">Open in 3D</a> · <a href="examples/cn-tower">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=hallgrimskirkja"><img width="100%" src="docs/wall/hallgrimskirkja.webp" alt="Hallgrímskirkja, Reykjavík, as a miniature"></a><br>
      <b>Hallgrímskirkja</b><br><sub>Reykjavík</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=hallgrimskirkja">Open in 3D</a> · <a href="examples/hallgrimskirkja">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=chichen-itza"><img width="100%" src="docs/wall/chichen-itza.webp" alt="El Castillo, Chichén Itzá, as a miniature"></a><br>
      <b>El Castillo</b><br><sub>Chichén Itzá</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=chichen-itza">Open in 3D</a> · <a href="examples/chichen-itza">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=hagia-sophia"><img width="100%" src="docs/wall/hagia-sophia.webp" alt="Hagia Sophia, Istanbul, as a miniature"></a><br>
      <b>Hagia Sophia</b><br><sub>Istanbul</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=hagia-sophia">Open in 3D</a> · <a href="examples/hagia-sophia">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=temple-of-heaven"><img width="100%" src="docs/wall/temple-of-heaven.webp" alt="Temple of Heaven, Beijing, as a miniature"></a><br>
      <b>Temple of Heaven</b><br><sub>Beijing</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=temple-of-heaven">Open in 3D</a> · <a href="examples/temple-of-heaven">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=angkor-wat"><img width="100%" src="docs/wall/angkor-wat.webp" alt="Angkor Wat, Siem Reap, as a miniature"></a><br>
      <b>Angkor Wat</b><br><sub>Siem Reap</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=angkor-wat">Open in 3D</a> · <a href="examples/angkor-wat">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=great-mosque-of-djenne"><img width="100%" src="docs/wall/great-mosque-of-djenne.webp" alt="Great Mosque of Djenné, Mali, as a miniature"></a><br>
      <b>Great Mosque of Djenné</b><br><sub>Mali</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=great-mosque-of-djenne">Open in 3D</a> · <a href="examples/great-mosque-of-djenne">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=cathedral-of-brasilia"><img width="100%" src="docs/wall/cathedral-of-brasilia.webp" alt="Cathedral of Brasília, Brazil, as a miniature"></a><br>
      <b>Cathedral of Brasília</b><br><sub>Brazil</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=cathedral-of-brasilia">Open in 3D</a> · <a href="examples/cathedral-of-brasilia">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=st-basils-cathedral"><img width="100%" src="docs/wall/st-basils-cathedral.webp" alt="St Basil's Cathedral, Moscow, as a miniature"></a><br>
      <b>St Basil's Cathedral</b><br><sub>Moscow</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=st-basils-cathedral">Open in 3D</a> · <a href="examples/st-basils-cathedral">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=petra-treasury"><img width="100%" src="docs/wall/petra-treasury.webp" alt="The Treasury, Petra, as a miniature"></a><br>
      <b>The Treasury</b><br><sub>Petra</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=petra-treasury">Open in 3D</a> · <a href="examples/petra-treasury">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=parthenon"><img width="100%" src="docs/wall/parthenon.webp" alt="Parthenon, Athens, as a miniature"></a><br>
      <b>Parthenon</b><br><sub>Athens</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=parthenon">Open in 3D</a> · <a href="examples/parthenon">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=registan"><img width="100%" src="docs/wall/registan.webp" alt="Registan, Samarkand, as a miniature"></a><br>
      <b>Registan</b><br><sub>Samarkand</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=registan">Open in 3D</a> · <a href="examples/registan">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=borobudur"><img width="100%" src="docs/wall/borobudur.webp" alt="Borobudur, Central Java, as a miniature"></a><br>
      <b>Borobudur</b><br><sub>Central Java</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=borobudur">Open in 3D</a> · <a href="examples/borobudur">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=church-of-saint-george"><img width="100%" src="docs/wall/church-of-saint-george.webp" alt="Church of Saint George, Lalibela, as a miniature"></a><br>
      <b>Church of Saint George</b><br><sub>Lalibela</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=church-of-saint-george">Open in 3D</a> · <a href="examples/church-of-saint-george">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=sagrada-familia"><img width="100%" src="docs/wall/sagrada-familia.webp" alt="Sagrada Família, Barcelona, as a miniature"></a><br>
      <b>Sagrada Família</b><br><sub>Barcelona</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=sagrada-familia">Open in 3D</a> · <a href="examples/sagrada-familia">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=notre-dame"><img width="100%" src="docs/wall/notre-dame.webp" alt="Notre-Dame, Paris, as a miniature"></a><br>
      <b>Notre-Dame</b><br><sub>Paris</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=notre-dame">Open in 3D</a> · <a href="examples/notre-dame">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=himeji-castle"><img width="100%" src="docs/wall/himeji-castle.webp" alt="Himeji Castle, Himeji, as a miniature"></a><br>
      <b>Himeji Castle</b><br><sub>Himeji</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=himeji-castle">Open in 3D</a> · <a href="examples/himeji-castle">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=stonehenge"><img width="100%" src="docs/wall/stonehenge.webp" alt="Stonehenge, Wiltshire, as a miniature"></a><br>
      <b>Stonehenge</b><br><sub>Wiltshire</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=stonehenge">Open in 3D</a> · <a href="examples/stonehenge">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=brandenburg-gate"><img width="100%" src="docs/wall/brandenburg-gate.webp" alt="Brandenburg Gate, Berlin, as a miniature"></a><br>
      <b>Brandenburg Gate</b><br><sub>Berlin</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=brandenburg-gate">Open in 3D</a> · <a href="examples/brandenburg-gate">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=golden-temple"><img width="100%" src="docs/wall/golden-temple.webp" alt="Golden Temple, Amritsar, as a miniature"></a><br>
      <b>Golden Temple</b><br><sub>Amritsar</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=golden-temple">Open in 3D</a> · <a href="examples/golden-temple">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=mont-saint-michel"><img width="100%" src="docs/wall/mont-saint-michel.webp" alt="Mont-Saint-Michel, Normandy, as a miniature"></a><br>
      <b>Mont-Saint-Michel</b><br><sub>Normandy</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=mont-saint-michel">Open in 3D</a> · <a href="examples/mont-saint-michel">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=empire-state-building"><img width="100%" src="docs/wall/empire-state-building.webp" alt="Empire State Building, New York, as a miniature"></a><br>
      <b>Empire State Building</b><br><sub>New York</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=empire-state-building">Open in 3D</a> · <a href="examples/empire-state-building">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=florence-cathedral"><img width="100%" src="docs/wall/florence-cathedral.webp" alt="Florence Cathedral, Florence, as a miniature"></a><br>
      <b>Florence Cathedral</b><br><sub>Florence</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=florence-cathedral">Open in 3D</a> · <a href="examples/florence-cathedral">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=st-peters-basilica"><img width="100%" src="docs/wall/st-peters-basilica.webp" alt="St Peter's Basilica, Vatican City, as a miniature"></a><br>
      <b>St Peter's Basilica</b><br><sub>Vatican City</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=st-peters-basilica">Open in 3D</a> · <a href="examples/st-peters-basilica">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=sheikh-zayed-mosque"><img width="100%" src="docs/wall/sheikh-zayed-mosque.webp" alt="Sheikh Zayed Grand Mosque, Abu Dhabi, as a miniature"></a><br>
      <b>Sheikh Zayed Grand Mosque</b><br><sub>Abu Dhabi</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=sheikh-zayed-mosque">Open in 3D</a> · <a href="examples/sheikh-zayed-mosque">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=arc-de-triomphe"><img width="100%" src="docs/wall/arc-de-triomphe.webp" alt="Arc de Triomphe, Paris, as a miniature"></a><br>
      <b>Arc de Triomphe</b><br><sub>Paris</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=arc-de-triomphe">Open in 3D</a> · <a href="examples/arc-de-triomphe">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=great-wall"><img width="100%" src="docs/wall/great-wall.webp" alt="Great Wall at Mutianyu, Beijing, as a miniature"></a><br>
      <b>Great Wall at Mutianyu</b><br><sub>Beijing</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=great-wall">Open in 3D</a> · <a href="examples/great-wall">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=temple-of-the-tooth"><img width="100%" src="docs/wall/temple-of-the-tooth.webp" alt="Temple of the Tooth, Kandy, as a miniature"></a><br>
      <b>Temple of the Tooth</b><br><sub>Kandy</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=temple-of-the-tooth">Open in 3D</a> · <a href="examples/temple-of-the-tooth">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=forbidden-city"><img width="100%" src="docs/wall/forbidden-city.webp" alt="Forbidden City, Beijing, as a miniature"></a><br>
      <b>Forbidden City</b><br><sub>Beijing</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=forbidden-city">Open in 3D</a> · <a href="examples/forbidden-city">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=louvre"><img width="100%" src="docs/wall/louvre.webp" alt="Louvre, Paris, as a miniature"></a><br>
      <b>Louvre</b><br><sub>Paris</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=louvre">Open in 3D</a> · <a href="examples/louvre">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=alhambra"><img width="100%" src="docs/wall/alhambra.webp" alt="Alhambra, Granada, as a miniature"></a><br>
      <b>Alhambra</b><br><sub>Granada</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=alhambra">Open in 3D</a> · <a href="examples/alhambra">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=dome-of-the-rock"><img width="100%" src="docs/wall/dome-of-the-rock.webp" alt="Dome of the Rock, Jerusalem, as a miniature"></a><br>
      <b>Dome of the Rock</b><br><sub>Jerusalem</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=dome-of-the-rock">Open in 3D</a> · <a href="examples/dome-of-the-rock">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=santorini"><img width="100%" src="docs/wall/santorini.webp" alt="Santorini, Oia, as a miniature"></a><br>
      <b>Santorini</b><br><sub>Oia</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=santorini">Open in 3D</a> · <a href="examples/santorini">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=karnak"><img width="100%" src="docs/wall/karnak.webp" alt="Karnak, Luxor, as a miniature"></a><br>
      <b>Karnak</b><br><sub>Luxor</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=karnak">Open in 3D</a> · <a href="examples/karnak">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=potala-palace"><img width="100%" src="docs/wall/potala-palace.webp" alt="Potala Palace, Lhasa, as a miniature"></a><br>
      <b>Potala Palace</b><br><sub>Lhasa</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=potala-palace">Open in 3D</a> · <a href="examples/potala-palace">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=milan-cathedral"><img width="100%" src="docs/wall/milan-cathedral.webp" alt="Milan Cathedral, Milan, as a miniature"></a><br>
      <b>Milan Cathedral</b><br><sub>Milan</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=milan-cathedral">Open in 3D</a> · <a href="examples/milan-cathedral">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=london-eye"><img width="100%" src="docs/wall/london-eye.webp" alt="London Eye, London, as a miniature"></a><br>
      <b>London Eye</b><br><sub>London</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=london-eye">Open in 3D</a> · <a href="examples/london-eye">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=burj-al-arab"><img width="100%" src="docs/wall/burj-al-arab.webp" alt="Burj Al Arab, Dubai, as a miniature"></a><br>
      <b>Burj Al Arab</b><br><sub>Dubai</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=burj-al-arab">Open in 3D</a> · <a href="examples/burj-al-arab">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=teotihuacan"><img width="100%" src="docs/wall/teotihuacan.webp" alt="Teotihuacan, Mexico, as a miniature"></a><br>
      <b>Teotihuacan</b><br><sub>Mexico</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=teotihuacan">Open in 3D</a> · <a href="examples/teotihuacan">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=tikal"><img width="100%" src="docs/wall/tikal.webp" alt="Tikal, Guatemala, as a miniature"></a><br>
      <b>Tikal</b><br><sub>Guatemala</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=tikal">Open in 3D</a> · <a href="examples/tikal">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=wat-arun"><img width="100%" src="docs/wall/wat-arun.webp" alt="Wat Arun, Bangkok, as a miniature"></a><br>
      <b>Wat Arun</b><br><sub>Bangkok</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=wat-arun">Open in 3D</a> · <a href="examples/wat-arun">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=shwedagon-pagoda"><img width="100%" src="docs/wall/shwedagon-pagoda.webp" alt="Shwedagon Pagoda, Yangon, as a miniature"></a><br>
      <b>Shwedagon Pagoda</b><br><sub>Yangon</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=shwedagon-pagoda">Open in 3D</a> · <a href="examples/shwedagon-pagoda">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=hawa-mahal"><img width="100%" src="docs/wall/hawa-mahal.webp" alt="Hawa Mahal, Jaipur, as a miniature"></a><br>
      <b>Hawa Mahal</b><br><sub>Jaipur</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=hawa-mahal">Open in 3D</a> · <a href="examples/hawa-mahal">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=fushimi-inari"><img width="100%" src="docs/wall/fushimi-inari.webp" alt="Fushimi Inari, Kyoto, as a miniature"></a><br>
      <b>Fushimi Inari</b><br><sub>Kyoto</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=fushimi-inari">Open in 3D</a> · <a href="examples/fushimi-inari">Code</a></sub>
    </td>
  </tr>
  <tr>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=chrysler-building"><img width="100%" src="docs/wall/chrysler-building.webp" alt="Chrysler Building, New York, as a miniature"></a><br>
      <b>Chrysler Building</b><br><sub>New York</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=chrysler-building">Open in 3D</a> · <a href="examples/chrysler-building">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=bagan"><img width="100%" src="docs/wall/bagan.webp" alt="Bagan, Mandalay Region, as a miniature"></a><br>
      <b>Bagan</b><br><sub>Mandalay Region</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=bagan">Open in 3D</a> · <a href="examples/bagan">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=lalibela"><img width="100%" src="docs/wall/lalibela.webp" alt="Bete Medhane Alem, Lalibela, as a miniature"></a><br>
      <b>Bete Medhane Alem</b><br><sub>Lalibela</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=lalibela">Open in 3D</a> · <a href="examples/lalibela">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=uluru"><img width="100%" src="docs/wall/uluru.webp" alt="Uluru, Northern Territory, as a miniature"></a><br>
      <b>Uluru</b><br><sub>Northern Territory</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=uluru">Open in 3D</a> · <a href="examples/uluru">Code</a></sub>
    </td>
    <td width="20%" valign="top" align="center">
      <a href="https://bishrulhaq.com/world?place=las-lajas"><img width="100%" src="docs/wall/las-lajas.webp" alt="Las Lajas Sanctuary, Ipiales, as a miniature"></a><br>
      <b>Las Lajas Sanctuary</b><br><sub>Ipiales</sub><br>
      <sub><a href="https://bishrulhaq.com/world?place=las-lajas">Open in 3D</a> · <a href="examples/las-lajas">Code</a></sub>
    </td>
  </tr>
</table>

<a id="looks"></a>
## One place, many looks

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/seasons.webp">
    <img src="docs/seasons-moving.webp" alt="Sydney Opera House, Neuschwanstein, Hagia Sophia, Kiyomizu-dera and Marina Bay Sands change from blossom to autumn, snow and night" width="100%">
  </picture>
</p>

You can draw the same scene three ways: photo, diorama or watercolour. Set `look.style` in `place.json` or on any render
command. The web page has a Look switch, and a Save image button that makes a PNG of up to 4K.

Photo, the default, uses physically based light and is matched to your reference photo. Diorama turns the place
into a model city on a table: clean walls, saturated colour, a soft sun, faceted trees in greens with a few autumn colours,
toy clouds, teal water and a tilt-shift blur that fades out at street level. Watercolour paints it as a sketch, with brush patches, wet edges
that wander, pigment along the edges, uneven washes, paper grain and a ragged paper border.

Cars, buses, trains, boats, people and the helicopter follow the look too: toy plastic in the diorama, matte paint
in the watercolour. The images above are from the web page (`#view&style=diorama`); Cycles renders the same styles.

<details>
<summary><b>Compare diorama and watercolour</b> in twelve places</summary>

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

</details>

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
<summary><b>More pictures</b> from the four places with films</summary>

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

### Your first place

Ask for it in your own words, like the request at the top of this page. Your agent asks for anything missing (photos, the pin,
the radius, the outputs, where to render), then works through the steps below.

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
