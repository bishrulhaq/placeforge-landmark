# Speed of the web page

## Check first

Every export prints one line, `check budget: ...`, and a `WARNING` line with a hint for each value over its limit.
It never fails the export. The limits are estimates, set from the four pages measured in December 2026. They have not
been tested on a phone.

| budget | limit | how to cut |
| --- | --- | --- |
| page | 30 MB | fewer or simpler hand-built meshes, a smaller bake |
| mesh triangles | 1,000,000 | coarser far meshes, fewer segments on round things |
| trees | 100,000 | more far-tree thinning, lower `web.tree_full_r` |
| full trees | 30,000 | lower `web.tree_full_r` in place.json |
| mesh draw calls | 500 | fewer materials in hand-built models, shared between buildings |
| texture memory | 450 MB | `pf bake` at a lower resolution |

## Measure

    pf bench PROJECT                       # load steps, memory, frame time and calls, photo and diorama
    pf bench PROJECT --ablate              # switch one feature off at a time: what does the frame really pay for?
    pf bench PROJECT --cold --load-only    # first visit, no shader in the driver's cache
    pf bench PROJECT --phone --hash ""     # phone screen and touch, CPU slowed 4x. The GPU is still this machine's
    python3 tools/bench.py a=OLD.html b=NEW.html --runs 2     # A and B interleaved in one run

Frame time is measured with vsync off over a fixed camera orbit at 1600x1000 with `q=high`, so the governor is off.
Other programs using the machine change the numbers a lot (the same page can read 30 or 90 ms). Only compare two pages
measured in the same run, and repeat. GPU timer queries exist on the Mac (ANGLE Metal) but the passes overlap on that
GPU and add up to more than the frame, so use `--ablate`.

To check that a speed change did not change the picture:

    python3 tools/samepic.py shoot before/ name=OLD.html
    python3 tools/samepic.py shoot after/  name=NEW.html
    python3 tools/samepic.py diff before after out/

It freezes time (`freeze=12`) and compares photo, diorama and watercolour, day, night and winter. Read the diff sheets.

## What a frame costs

Measured on an Apple M1 Pro, Neuschwanstein (77,861 trees), hero view, photo, before the changes. One feature off at a
time, from a frame of about 90 ms.

| switched off | saved |
| --- | --- |
| trees | 64 ms |
| all instanced things | 68 ms |
| static meshes | 41 ms |
| water reflection | 25 ms |
| sun shadows | 8 ms |
| ambient occlusion, bloom, tilt shift | about 0 |

Halving the resolution took the frame from 91 to 42 ms. Stopping the trees swaying changed nothing.

## Rules

1. Measure before changing. What looks expensive often is not.
2. The page uses a logarithmic depth buffer. It writes depth per pixel, so the GPU cannot skip hidden surfaces. Things
   made of many small triangles write the same depth in the vertex shader instead (`vertexDepth`). Do not use that on
   big triangles (ground, walls): the depth is only right at the corners.
3. Never draw one canvas gradient or path per tree or per point at load. Loop over a typed array.
4. Trees are split into square tiles, so that the camera, the mirror and the sun each skip what they cannot see. The
   mirror and the shadow use a simpler tree. Only tiles within 80 m of the camera draw single leaves and boughs, because
   that shader cuts holes and stops the GPU from skipping hidden pixels. In winter the near tiles draw branches and twigs as
   geometry; the shadow and the mirror draw the branches only.
   The nearest broadleaf trees (photo style) are drawn finer on top of that: leaf cards on real limbs, or in winter a tree
   of bent, forked limbs, within 70 m (36 m bare; 45 and 24 m on a phone), at most 90 trees in view (40 bare). Past the radius
   nothing changes, and the shadow and the mirror never see them. `#cards=0` turns them off, for comparing.
5. Do not draw what is hidden: the ground disk under a terrain mesh is switched off.
6. Meshes are packed without loss by `viewer/build.py` (shared corners, delta indices, byte shuffle) and unpacked in
   the page. A new mesh layout needs both ends changed.
7. Small static meshes with the same material are merged per 500 m cell.
8. A phone or a computer with little memory gets a smaller mirror, a 2048 shadow map and half-size bake maps.
   `#q=high` turns that off.
9. Load the page once after every edit of `viewer/template.html`. A script error leaves a blank page and the export
   does not notice.
