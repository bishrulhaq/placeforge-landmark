# The Great Wall at Mutianyu: what is known and what is assumed

Mutianyu is in Huairou District, north of Beijing. Mutianyu was chosen over Jinshanling because OpenStreetMap maps
its wall line and its towers one by one.

## Published facts

| What | Figure | Source |
|---|---|---|
| Wall height | 7 to 8 m (Wikipedia says 7 to 8.5 m) | https://www.travelchinaguide.com/china_great_wall/scene/beijing/mutianyu-construction.htm |
| Width on top | 4 to 5 m | same |
| Battlements | on both sides | same, and the photos |
| Stone | mostly granite | same |
| Watchtowers | 22 on a 2,250 m stretch (other pages say 20 or 23) | https://en.wikipedia.org/wiki/Mutianyu |
| First built | mid 500s, Northern Qi | https://en.wikipedia.org/wiki/Mutianyu |
| Rebuilt | 1569 | https://en.wikipedia.org/wiki/Mutianyu |
| Zhengguan Pass platform | 37.76 m by 15.1 m, 14.15 m high with its battlement | https://www.chinadaily.com.cn/a/202406/06/WS6661764da31082fc043cb468.html |
| Pass height above sea | about 486 m | travel guide figure |
| Tower 14 | the top station of the cable car | travel guides; the map's cable car ends beside it |
| Tower 20 | the highest tower of the visitor stretch | travel guides |

## From the map

- The wall line, tower places and tower outlines: OpenStreetMap (`walldata.json`).
- The cable car line: OpenStreetMap (`aerialway=cable_car`).

## Read off photos, or estimated

- Walkway 6 m over the ground on the ridge line, 5 m wide. Parapet 1.8 m.
- Battlements on a 2.3 m rhythm. Stair riser 0.28 m.
- Tower storey 5.4 m, three or four arched windows to a side, corbel band, drain holes.
- Which towers carry a tiled guard house. The photos show that some do. Tower by tower it was not checked.
- The way the three Zhengguan towers sit on their platform, and which way the platform turns.
- Cable car pylon places and heights, and the cabin shape.
- The woods. No tree is mapped, so trees are planted by rule on all open ground, up to about 3 m from the wall face,
  with smaller growth along the foot and patches of pines. Their size and mix are judged from the photos.
- The far hills in winter and autumn. The land cover picture is a summer one and is recoloured by rule.

## The ground

The open elevation tiles are about 30 m across. They put the ridge under the mapped wall line, which is a good sign,
but they round the crest off. `sharpen.py` lifts the ground under the wall back to the crest found within 12 m of the
line (about 3.5 m on the middle cell, 21 m at the most on the fine grid). It also removes mapped footpaths, which are
the walk on the wall itself and trails under the trees, and the wall and tower outlines that the map holds as
buildings, so that no house is drawn inside the wall.

The model's ground at Zhengguan Pass comes out near 492 m above sea, close to the published 486 m.

## Not checked

- No survey of single towers was found. Tower sizes come from the map outlines, held between 9 and 13 m.
- No photo newer than 2021 was found among the licensed ones.
