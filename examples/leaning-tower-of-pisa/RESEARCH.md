# Leaning Tower of Pisa — Architectural Dimensions & Sources

- **Location**: Piazza del Duomo (Piazza dei Miracoli), Pisa, Italy (`43.7230159° N, 10.3966322° E`)
- **Height (high / north side)**: `56.67 m` (185 ft 11 in) — Opera della Primaziale Pisana / Wikipedia
- **Height (low / south side)**: `55.86 m` (183 ft 3 in)
- **Base outer diameter**: `15.484 m` (radius `7.742 m`)
- **Lean**: `3.97°` south after the 1993–2001 stabilization (~3.9 m horizontal overhang at the top). Because builders tried to compensate for the tilt during the second and third construction phases (1272–1278 and 1360–1372), the tower has a subtle banana curve and the 8th-floor belfry leans less (~2.2°) than the lower shaft.
- **Structure**:
  - Sunken circular marble basin (*catino*, dug 1838) around the base.
  - **Story 1 (Ground floor)**: Blind arcade with 15 engaged half-columns, semicircular arches, and Pisan lozenge reliefs.
  - **Stories 2–7**: Six open circular colonnade galleries, each with 30 freestanding white/grey San Giuliano marble columns and semicircular arches around an inner cylindrical core.
  - **Story 8 (Belfry)**: Recessed narrower cylinder (~11.7 m diameter) with 12 arched bays housing 7 bronze bells.
- **Materials**: White and pale grey San Giuliano marble/limestone with subtle horizontal grey banding; dark bronze entrance door and bells; warm Tuscan terracotta roofs and ochre/cream plaster in the surrounding historic centre.

## Piazza dei Miracoli: the other monuments and the town

Published figures (entered in `place.json` `facts`, checked by `pf verify`):

- **Baptistery**: height 54.86 m, diameter 34.13 m, circumference 107.24 m, begun 1152. The dome is split by side, not by height: red tile on the west (sea) side, lead on the east side. Sources: https://en.wikipedia.org/wiki/Pisa_Baptistery, https://www.opapisa.it/en/square-of-miracles/baptistery/
- **Cathedral (Duomo)**: about 100 m long, west facade 35.40 m wide and 34.20 m high with four tiers of open galleries over a blind arcade; begun 1064, consecrated 26 September 1118. Source: https://www.italyguides.it/en/tuscany/pisa/piazza-dei-miracoli/cathedral-of-pisa and https://en.wikipedia.org/wiki/Pisa_Cathedral. No source fetched states the nave roof is lead; the lead-grey roof follows the project brief, not a survey.
- **Camposanto**: begun 1278 (Wikipedia; the Opera says 1277), 43 blind arches on the outer wall (https://it.wikipedia.org/wiki/Camposanto_(Pisa)); the lead roof collapsed in the 1944 fire. No dimensions are published; the model takes its outline (about 128 x 44 m) from OpenStreetMap.
- **City wall (Mura di Pisa)**: about 11 m high, about 2.2 m thick, crenellated; OSM tags the north and west stretches (ways 262190756, 302682353, 1007139356, fetched through Overpass, ODbL). Source: https://it.wikipedia.org/wiki/Mura_di_Pisa
- **Piazza**: UNESCO site since 1987, 8.87 ha, called the "Prato dei Miracoli" by D'Annunzio in 1910. Source: https://en.wikipedia.org/wiki/Piazza_dei_Miracoli
- **Tower**: began to sink in 1178, after building reached the second floor; 1990-2001 stabilisation cut the lean by about 45 cm; closed 7 January 1990, reopened 15 December 2001. Sources: https://en.wikipedia.org/wiki/Leaning_Tower_of_Pisa, https://www.opapisa.it/en/square-of-miracles/tower/

## Why the town looked like office blocks, and the fix

The engine draws every mapped footprint as a flat-roofed slab with a shader window grid, and guesses 2 to 7 floors. For Pisa that gave grey-blue apartment slabs, glass towers in the generated far ring, and a blue-windowed cylinder for the Baptistery. `town.py` replaces the engine's building generator from `landmark.py` (the skill engine is untouched): plaster walls (ochre, cream, salmon), 2 to 4 storeys, terracotta hip and gable roofs, real window and door geometry near the piazza, far buildings capped at 14 m. `place.json` sets floors, pitched share, palettes and tree mix (cypress and conifer, no palms).
