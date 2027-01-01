# The Parthenon: research notes

## Dimensions

| Part | Published | In the model | Source |
|---|---|---|---|
| Stylobate (top step) | 69.5 x 30.88 m | 69.50 x 30.88 m | Wikipedia "Parthenon", World History Encyclopedia |
| Outer columns | 8 x 17, 46 in all | 8 x 17 positions (46) | Wikipedia |
| Column height | 10.43 m (sources give 10.4 to 10.5 m) | 10.43 m | Wikipedia, World History Encyclopedia |
| Lower diameter | 1.9 m, corner columns a little thicker | 1.91 m, corners 1.95 m | same |
| Height above the stylobate to the top of the cornice | 13.72 m | 13.72 m | Wikidata Q10288 |

The stylobate's slight upward curve and the inward lean of the columns are not modelled.

## What stands today (late 2026)

- West front: all eight columns, architrave, frieze, cornice and most of the gable wall. The top of the gable is
  ragged. Photos of October 2026 show a white new section in the middle.
- East front: all eight columns, architrave, frieze, cornice and only the two corners of the gable.
- North side: all 17 columns with architrave and frieze. Cornice only near the corners.
- South side: columns 1 to 8 (counted from the west) and 13 to 17 stand with architrave. Columns 9 to 12 are
  broken stumps. Many metope panels are missing.
- Inside: the west porch has its six columns with architrave and frieze. Three columns of the east porch are
  full height and three are part height. Most of the inner walls are gone. The west doorway still stands.
- No roof.

Which columns and walls stand, and where, comes from the OpenStreetMap stone-by-stone mapping of the temple,
checked against photos.

## Scaffolding

The outside scaffolding on the west front was taken down for good, as announced on 18 June 2026 by the Greek
culture ministry (Orthodox Times, 19 June 2026; GreekReporter, 18 June 2026). Photos dated 23 October 2026 show
a clean west front with a frame still standing behind the columns, inside the temple. The model shows that.
Nothing rises above the roof line in those photos, so no tall crane is modelled. The layout of the inner frame,
the small hoist and the stored blocks is by eye.

## Photos used

- Giles Laurent, 6 October 2025: south-west corner, the south side, the steps.
- Carl L. Thunberg, 23 October 2026: west front, gable, the view from the Acropolis Museum.
- Skander Zarrad, November 2025: east front; the Odeon of Herodes Atticus.
- Nikos Kitsakis, October 2025: the whole rock from the Pnyx.
- Syawwwish, 2025: the Propylaea, the north wall, the Temple of Athena Nike.

## The rock and the other buildings

- The open elevation tiles round the Acropolis off into a smooth hill. The model cuts them to a flat top and
  sheer sides along the cliff line in OpenStreetMap. Heights on top and the depth of the walls are by eye.
- The Erechtheion, Propylaea, Temple of Athena Nike, Odeon of Herodes Atticus, Theatre of Dionysus and Stoa of
  Eumenes are simplified models. The six maidens are plain figures. Their sizes are by eye from the map and photos.

## Checks and what they still flag

- The published sizes above are checked against the built model (`pf verify`).
- `pf inspect` still lists parts that cross each other: the loose boulders set into the cliff, the overlapping
  seat rows of the two theatres, the olive tree and the small beams of the Erechtheion. These are meant to
  overlap. It also lists one column drum as loose, because each drum joint is drawn as a thin gap.
