# Look: what to tune, in what order

Fix in this order. Later items cannot rescue earlier ones.

## 1. Geometry and placement (`edge match` low, doubled edges in `_blend.jpg`)

- Landmark right, surroundings wrong scale: the focal length. Longer lens = surroundings larger. Rerun `pf camera`.
- Everything shifted sideways: `--col`, or the bearing. Tilted: the photo's horizon is not level (not supported).
- Landmark the wrong shape: back to `landmark.py` with the close-ups.
- The ordinary city decides realism first. From a high viewpoint a low-rise city is roofs and trees; a few percent
  too many mid-rises reads as a skyscraper forest. Set `region.default_floors`, `infill.floors`, `far.urban`.

## 2. Exposure and sky

- `look.exposure.<tod>` in stops. Compare the sky regions first.
- The physical sky can come out pale at high sun. `look.sky = "gradient"` with `look.sky_stops` sampled from the
  photo is often closer. `look.sky_light` lower than `look.sky_camera` removes a cyan cast on walls.
- `look.haze.<tod>` and `look.haze_top_m`: a haze layer that is too tall greys the low sky; 800 m keeps it blue.
- `look.weather` (clear | fair | cloudy | dust, or `look.weather=cloudy` on the command) sets clouds, cloud shadows, sun, haze and exposure together. `look.clouds` is the coverage 0..1 of the sky-painted clouds (cheap); volumes only come with `look.cloud_volume` > 0 (cloudy).
- Old note: volumetric clouds beat any painted sky. Keep `look.cloud_shadows` false when the photo is in full
  sun (one cloud shadow can land exactly on the landmark).
- Sun: `pf sun P --when "<date time>" --tz <hours> --write day` if the photo's time is known; otherwise read the
  shadows (direction on the map gives the bearing, length over height gives the elevation).

## 3. Materials and colours

- `region.walls`, `region.roofs_flat`, `region.roofs_pitched`, `region.pitched_share`: sample real roofs and
  walls from the photo (convert sRGB to linear: `(v / 255) ** 2.2`).
- `region.weathering`: streaks, patchy roofs, rust on sheds. Clean cities 0.2, monsoon cities 1.0.
- `region.water`: the body colour. Reflections do most of the work; too bright a body colour looks like paint.
- Trees: `region.trees` mix and `region.tree_density`. Dark crowns read as holes: keep foliage sunlit.
- Ground textures and vehicle models make the close views: `pf assets P`.

## 4. Detail density, then small props

- `region.roof_tanks`, `life.street_lamps`, `life.vehicles`, `life.people`.
- Close views need their own grade: more sky fill and less contrast than the wide photo view
  (`look.sky_light=0.9 look.contrast=3 agx=base`).
- Night: no haze, no cloud deck (lit by thousands of lamps they turn to noise). Windows lit about a quarter.

## Reading `pf compare`

- `colour diff`: sum of absolute sRGB differences of the region means. Use `compare.regions` in `place.json`
  (sky top, sky horizon, water, the landmark's parts, near city, far city) so the number means something.
- `edge match`: correlation of the edge maps, 1 = edges coincide. Fix geometry before colour while it is low.
- Numbers find the gap; eyes decide. Open `_sbs.jpg` and `_blend.jpg` every loop.
- Log every loop: `pf log P loop07 "what changed" "worst gap now"`. A diff that rises after a change is information.

## 5. Finishing a still like a photograph (`look.photo`)

All keys are optional; every one can be given on the render command line (`look.photo.grain=0`, `look.photo.bloom=0.08`).
`samples_final` (640) and `noise_final` (0.01) apply to a render without `samples=` (a final): adaptive sampling,
OpenImageDenoise with albedo and normal passes, accurate prefilter. `filter_px` (1.8) is the Blackman-Harris pixel
filter width: a hair of lens softness. `bloom` (0.04) is a round highlight bloom (never streaks, stars or ghosts),
`ca` (0.004) lens dispersion toward the edges, `vignette` (0.16), `grain` (0.025, luma), `warm` (0.035, warm
highlights and neutral shadows by day), `look` = base | mh | high | punchy (the AgX look). `look.photo_refs` maps each
view to the licensed photo (refs/cc_*) of the same subject and time of day; `pf compare P <render> --tone` prints the
tone and colour of render and photo per band (mean, contrast, percentiles, saturation, warmth) for views that are not
pixel-aligned. Never map a view to refs/web_*.

## 6. The diorama style (`look.style=diorama`)

A miniature model city instead of a photograph: `pf render P --view diorama look.style=diorama`. One word sets
clear weather, saturation 1.45, contrast 3, a 9 degree sun (soft shadows), more sky fill, a tenth of the haze,
no grain or aberration, punchy AgX, clean walls (weathering 0, no facade photos), puffy model-railway trees and the
water mixed toward teal, and a tilt-shift blur. It reads best from high and oblique (30 to 45 degrees down, 40 to
50 mm): add a `diorama` view. Put the tilt-shift band on the landmark's base with `look.tilt_shift.focus`. On the
page: the Look buttons, or `index.html#view&style=diorama`; the tilt-shift fades out below 250 m of camera height.

## 7. The watercolour style (`look.style=watercolour`)

A painted travel sketch: wandering wet edges, Kuwahara brush patches, grey pigment along every edge, uneven washes,
cold-press paper grain and a ragged paper border (`look.paint.*`). Fair weather, soft sun, puffy trees, a blue-grey
lake. Same on the page (`#view&style=watercolour`, `?brush=4` for the patch size).

## Moving models follow the style

Cars, buses, trains, boats, people and the helicopter are downloaded photoreal models. In a style they are restyled
(`look.style_models` in Cycles, the paint and cloth materials on the page): diorama = toy plastic, no metal, clear
coat, colours up; watercolour = matte, no gloss, colours a little drained. Glass and cut-outs are left alone.
