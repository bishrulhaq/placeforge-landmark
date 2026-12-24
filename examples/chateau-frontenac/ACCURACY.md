# Château Frontenac: the model against the published figures

From `pf verify` (measured on the built scene, not typed in).

| What | Published | Model | Off by | Allowed | Result |
|---|---|---|---|---|---|
| Height (landmark.height_m) | 88.6 m | 88.6 m | -0.0 m (-0.0%) | 3.5 m | ok |
| [Ridge of the central tower above the terrace deck (lidar 135.3 m less 56.0 m)](https://open.canada.ca/data/en/dataset/7069387e-9986-4297-9f55-0288e9676947) | 79.3 m | 79.3 m | +0.0 m (+0.0%) | 1.6 m | ok |
| [Height of the hotel](https://en.wikipedia.org/wiki/Ch%C3%A2teau_Frontenac) | 79.9 m | 79.3 m | -0.6 m (-0.8%) | 1.6 m | ok |

The first row is the engine's own check of `landmark.height_m` in `place.json`: the tip of the model above the terrace deck. It is not a published figure.
