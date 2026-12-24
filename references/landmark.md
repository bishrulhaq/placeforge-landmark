# Modelling the landmark (`P/landmark.py`)

The landmark is the only part made by hand. Everything about it comes from the photos and from published facts.

## Contract

```python
import bmesh, math
import pf_core as pf
import pf_look as look

KEEP_OUT = [(0.0, 0.0, 45.0)]      # discs (x, y, r) the generator leaves empty: the landmark's plot

def build(mp):                      # mp: the map (mp.in_water(x, y), mp.roads, mp.R, mp.free(x, y))
    ...
    return {"height": 351.5}

def update(frame, t):               # optional: called per film frame, t in seconds
    ...
```

Axes: metres, +X east, +Y north, +Z up, pin at the origin, ground at z = 0. A model drawn facing the camera can be
turned to true north at the end (see `TURN` in the Lotus example).

## Measure before modelling

1. Total height and part heights from published sources. Never from a guess.
2. On the target photo: rows of the base and of each break in the silhouette. With the base row `vb`, top row `vt`
   and height `H`, a row `v` is at height `H * (vb - v) / (vb - vt)` (a level, shifted camera keeps this linear).
3. Widths the same way: pixels x (H / (vb - vt)). A lathe profile `[(radius, z), ...]` falls straight out.
4. Proportions of the detailed parts from the **close-ups**, never the wide shot. Count repeated things (petals,
   columns, bays, floors) on the close-ups.

## Helpers (`engine/pf_core.py`)

| Call | Makes |
|---|---|
| `pf.lathe(bm, [(r, z), ...], seg=96, mat=0)` | Anything round: shafts, domes, drums. `seg=4` gives a square mast |
| `pf.extrude(bm, [(x, y), ...], z0, z1)` | Walls and slabs from a footprint |
| `pf.cube`, `pf.beam(bm, p1, p2, w)` | Blocks; struts, cables, railings |
| `pf.ribbon`, `pf.wall`, `pf.fill` | Paths, parapets, flat polygons (plazas, pools) |
| `pf.mesh_obj(name, bm, [mats], smooth=True)` | Finish a mesh as an object |
| `pf.walk(points, people=12, width=1.6)` | People on a floor the map does not have: a stair, a stage, a deck, a queue. `points` are `(x, y, z)`, z the floor; keep the line clear of walls and posts, half the width to each side |
| `pf.stand(x, y, z=None, facing=0)` | One person who stands and looks towards `facing` (compass bearing): a viewpoint, a railing, a guard |
| `pf.simple_mat(name, colour, rough, metal, bump=)` | A constant Principled material (also right in the web viewer) |
| `pf.rock_mat(name, light, dark, moss=, moss_at=, strata=, stains=, scale=)` | Rock for cliffs, gorges and crags, the same in Cycles and on the page: one material for the whole smooth-shaded mesh, moss where it is flat enough. Never a colour per triangle: the triangles show |
| `pf.glow(x, y, z, height=4.0, k=1.0)` | The light of a lamp you model yourself: head at (x, y, z), `height` metres over the ground or deck it lights. After dark the page warms paving, snow, walls, trees and people round it. The engine's own street lamps do this without a call. Works within 700 m of the centre |
| `pf.flight("steps", (x0, y0), (x1, y1), z0, z1, run, rise=0.165, mat=m)` | A wide flight of steps (a temple front, a monument, a plaza). Stills get real steps; the page gets one slope that draws them, because a step under a pixel shimmers. It climbs to the left of the line from the first point to the second. Use the real rise, and a material of its own |
| `pf.only_in(obj, "winter")` | An object that stands only part of the year (a toboggan run, a skating rink, market stalls): the page shows and hides it with the season, stills and films take `look.season` |
| `pf_city.hold_ground([(a, b, u), ...])` | For a quay wall you build yourself: foot line from `a` to `b` and `u`, the unit vector to the land. Moves the ground's slope behind the wall, where it cannot stand out in front as earth wedges. Call it once with every piece. |
| `look.mat_glass(name, colour, mullion)` | Curtain wall |
| `pf.new_mat` + `pf.nd / M / mix / ramp / noise_t ...` | Your own node shader (panel joints, cladding, LED lattices) |
| `pf.add_emission(mat, colour, strength)` | Night lighting. `pf.tod()` is `day`, `sunset` or `night` |
| `pf.time_value(nt, lambda t: ...)` | A value the film drives each frame (LED shows, beacons) |
| `pf.jet(obj, x, y, z, height, phase, burst)` | One fountain jet: a unit-height object the film stretches each frame (`obj` = None in the web export: the page draws the jet from the numbers). Film and page run the same show (`pf.jet_k`) Give the show its real times with `life.fountain_hours`: a fountain that never stops is as wrong as a stopped clock |
| `pf.clock`, `pf.spin`, `pf.flag`, `pf.fall`, `pf.ride` | Moving parts, the same in film and page: see "Moving parts" |
| `pf.viewer_color(mat, colour, rough, metal)` | The average colour a node-driven material shows in the Three.js page |
| `pf.viewer_emission(mat, colour, strength)` | Its night glow in the Three.js page |
| `pf.viewer_facade(mat, floor, panel, sill, fin, spandrel, fin_color, vary, lit, lit_color, glow)` | The floors, mullions and lit rooms of a curtain wall in the Three.js page, drawn there from world position. `look.mat_glass` sets it itself. Its rooms light up at night only when the material also has an emission: call `pf.viewer_emission(mat, (1.0, 0.75, 0.45), 1.0)` beside it |
| `pf.viewer_wire(mat, radius)` | Thin tubes (a space frame, cables) built as open prisms with smooth radial normals. The page widens them to about a pixel when they get smaller than that, so a lattice stays lines and does not break into dots |

## Moving parts

Register what moves; the engine moves it as a pure function of time, in the film and on the page. A registered mesh is
exported as modelled: never merged, thinned or baked. Keep each moving part its own object, in world coordinates.

**Clock.** Model each hand pointing to 12 (along `face_up`), flat, a little proud of the numerals, the minute hand
in front of the hour hand, with its real outline from a close photo. `normal` points out of the dial. Do not leave a
painted pair of hands behind.

```python
pf.clock(hour_obj, minute_obj, (0.0, -6.4, 54.9), (0, -1, 0), step=2.0)      # one call per dial
```

`step` is how often the minute hand jumps, in seconds, when the real clock does not creep (find a source). Pass
`second=` only if the real dial has a second hand. The page shows the present time at the place (`timezone`). Once the
visitor moves the sun, or when the page's sky is dark while the real sun is up, it shows the time at which the sun
stands there that day. The film shows the shot's own time of day (`time.<tod>.clock`, else worked out from that sun).
For tests: `#freeze=0&now=2026-12-24T15:30:00Z`; `#freeze` alone starts at 10:10. Check the numerals read clockwise
from outside: a face-local frame whose sideways axis points left mirrors the whole dial.

**Flag.** Model the pole; register the cloth. `length` is the fly. An image (600 px wide is plenty) or colour bands.

```python
pf.flag((0, 0, 95.0), (0, 0, 98.2), 6.4, "assets/flag_union.png")
pf.flag((12, 3, 20.0), (12, 3, 22.0), 3.0, [(0.8, 0.8, 0.8), (0.6, 0.02, 0.02)])      # linear RGB, top to bottom
```

**Spin and weather vane.** `rpm` turns it right-handed about `axis`. `wind=True` with no rpm is a vane, modelled with
its pointer toward +Y (north). A wheel's pods must look the same at any angle, or they will visibly tumble.

```python
pf.spin(wheel_obj, (344.0, 292.0, 69.0), (1, 0, 0), rpm=1 / 30)      # a big wheel, one turn in 30 minutes
pf.spin(vane_obj, (0, 0, 31.0), (0, 0, 1), wind=True)
```

**Ride.** Anything that follows a path: a cable cabin ("shuttle", with `dwell` at the stations and `ramp` to speed up), a boat on its course ("loop", `water=True`), a paraglider from launch to landing ("once"). Model the rider in its own axes, +X forward, origin at the point on the path; riders sharing a mesh are drawn as one. `pf check moving` wants a loop closed, a boat on the water and, with `stations=(a, b)`, a shuttle ending at both.

```python
pf.ride(cabin, rope_points, "shuttle", speed=10.0, ramp=18.0, dwell=75.0, stations=(valley, top))
pf.ride(boat, oval, speed=1.1, water=True, summer=True, bob=(0.015, 2.7, 0.0))
```

**Fall.** The lip, each step and the pool as points, top first; a width in metres, or one per point. Model the rock behind it. The water breaks into strands toward the sides and the foot, bulges out over each step, speeds up on the way down and throws mist in proportion to the drop (none for a thin stream under 6 m). A width of 0.45 m or less gives a round cord that breaks into drops.

```python
pf.fall([(10, 5, 42), (10, 3.5, 30), (10.5, 3, 18), (11, 2, 0)], [4, 6, 7, 9], "main fall")
```

## Order of work (each step is a loop: `pf render P --view close`)

1. Big volumes and the silhouette. Check against the blend overlay before any detail.
2. The silhouette's corners: where shapes meet (collars, cornices, setbacks, the crown).
3. Materials: start with constant colours sampled from the photo in sunlight, then joints and panels.
4. Small parts: railings, antennas, plant rooms, the plinth and the plaza it stands on. This is the detail pass of
   SKILL.md, section 6: work from the table of things seen in the close-ups, not from memory of the building.
5. Night: a few emissive materials at low strength. Bright saturated emission turns white under AgX.

Rules that came from real mistakes:

- A detail drawn only in a node shader is absent from the web viewer. Openings and bands: geometry. Grids: `pf.viewer_facade`.
- Outer layers must be outermost. Draw overlapping shells in the order they are seen.
- Faceted glass is flat-shaded panels with some metal, not a smooth mirror.
- Every part meets the ground or another part. Look from below and from above.
- Anything translucent used as a motion trick (rotor blur) must not cast a shadow.
- Names decide what the page draws: a material or object with the word water, sea, pool or lake in its name (`taj_pool`, `klcc_water`) becomes water with ripples and
  reflections, unless the name also says shore. Whole words only, so a `seawall` stays stone.
- Water in the air (fountain jets, spray) is a volume, not a surface: a white cone reads as a bowling pin. Keep it thin, and
  dim at night. Give it one constant density: a density that varies inside the volume (noise, a fade with height) made
  every frame four times slower, even with the jets out of shot. Time one frame before and after adding any volume. Leave moving water out of the web viewer unless it moves there too (`pf.arg("export") == "web"`).
- For recognisable objects on the plot (helicopter, statue, vehicles) find a CC0 or CC-BY model before modelling.
  `pf_life.load_model(path, name, collection, yaw, length=...)` imports a GLB in the engine's axes.
