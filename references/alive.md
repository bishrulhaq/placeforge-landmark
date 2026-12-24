# Is the place alive? Checklist for a new landmark

Do this twice: once before modelling (make the list), once on the built page (tick it).
For each item write: what it is, does it move, when, source link, how you checked it on the page.

## Find out
1. Official site of the landmark: opening hours, light shows, fountain times, flags, lifts.
2. Transport operator of the city: trains, trams, ferries, funiculars, cable cars, bus type and colour.
3. Photos and video from the last two years, day and night, from the postcard view and from the ground.
4. Map data: clock, fountain, waterfall, flagpole, ferry route, tram line, aerialway, pedestrian zone.
5. Recent news: vehicle bans, renovations, scaffolding, closed rides, new rules for animals.
6. Aviation rules: may helicopters, balloons or drones fly there at all?

## Always
7. Country and clock: driving side set on purpose, time zone set, clocks show the local time.
8. Season: foliage, snow, ice and rainy season match the month and climate. London and Paris stand bare in January, mostly
   without snow. Tree species fit too: look up the five commonest street and park trees.
9. Vehicles: the local bus, taxi, rickshaw and train types. No cars where cars are banned.
10. People: how many, where they stand, queue, climb and sit. An empty famous site looks dead.
11. Flags: the right flag, the right poles, moving with the same wind as trees and smoke.
12. Night: what is lit, what colour, what changes, what switches off late. Aircraft lights blink.
13. Animals: birds of that place, plus the ones visitors talk about (monkeys, llamas, camels, deer).
14. Named neighbours and mountains that appear in the classic photo.
15. Nothing invented: no smoke in a hot city, no balloons in closed airspace, no boats on dry land.

## By kind of place
16. Tower: lifts and lift cars, beacon, sparkle or LED show, warning lights, summit flag, rooftop wind.
17. Palace, castle, parliament: tower clock and chimes, weather vanes, flags, guards and their change, fountains, carriages.
18. Bridge: traffic and trains on the deck, walkers and cyclists, ships under it, beacons, fog, foghorns.
19. Temple, shrine, tomb: bells, water (spring, tank, fountain), incense smoke, lanterns, queues, animals, vehicle limits.
20. River or harbour city: ferries with real routes and piers, tour boats, moored boats that bob, wakes, quays with people.
21. Mountain, gorge, forest: waterfalls, river flow, drifting cloud, cable car or shuttle, hikers, paragliders.
22. Desert: dust, heat, pack animals that walk, shuttle routes, no lawns, no chimney smoke.
23. Ancient site: visitors on the permitted paths only, barriers, guards, animals, sound and light show.
24. Park or garden: fountains with their hours, ponds, rides that turn (carousel, wheel), joggers.

## Rules for building what moves
25. Motion is a pure function of time, so film and page agree and a test can freeze it.
26. Real speed and period: a wheel that takes 30 minutes must not spin like a fan.
27. Timed events (hourly sparkle, evening show) follow the local clock and have a preview switch.
28. Movers keep their place: boats on water, road vehicles on roads, trains on rail, people on ground or decks.

## Verify on the page
29. Open the page at the landmark's local day and night. Look at both.
30. Take the same view at two frozen times (URL freeze=0 and freeze=8). Compare: each listed mover changed.
31. Read clocks against the time zone at two hours of the day.
32. Low camera at street, water and deck level: look for floating, sunk, crossing or wrong side movers.
33. Turn a full circle from high up: look for terrain walls, holes, missing water and missing skyline.
34. Count near the landmark: moving vehicles, parked cars, walkers, boats. Compare with a real photo.
35. Check the frame rate on an ordinary laptop after adding movers.
36. Press every view button on the page, on a wide window and on a phone-sized one. `check views` in the export log
    moves an automatic camera that is inside the ground, a tree or a wall, or that sees only sky. For the views you wrote
    in place.json it only warns, so fix those by hand.
37. Look at people up close in the season the page opens in. In winter the page gives bare arms and legs sleeves and
    trousers; check that nobody stands in snow in summer clothes, and that no flower bed is in bloom.
38. Anything on the list that you did not build goes in the project notes as missing, with the reason.

## Which tool builds what

| Thing | How |
|---|---|
| Tower clock at local time | `pf.clock`, `timezone` in place.json |
| Ferris wheel, carousel, radar, weather vane | `pf.spin` (`wind=True` for a vane) |
| Flags | `pf.flag` |
| Waterfall, cascade | `pf.fall` |
| Fountain, with its show times | `pf.jet`, `life.fountain_hours` |
| Lamps you model yourself | `pf.glow`, so that they light the ground and the people |
| Visitors on stairs, stages and decks, people at a railing | `pf.walk`, `pf.stand`, `life.walks` |
| Car-free zones | `life.no_cars` |
| Ferries in and out of a quay | `life.boat_lanes`, a line that ends where it starts |
| Snow, autumn colour, blossom in the right months | `region.seasons` |
| Rivers and lakes in winter | `region.ice`: `full` or `floes`, left out where water stays open |
| Winter-only and summer-only things | `pf.only_in` |
| Winter in a city without lying snow: bare trees, dull lawns | `region.seasons` with `bare` instead of `winter` |
| Umbrella pines and cypresses | `region.trees`: `pine`, `cypress` |
| Winter clothes on the walking people | done by the page in winter, nothing to set |
| Lakes that lie level, rivers that fit between their banks | `terrain.level_lakes`, `region.fit_rivers` |
| Streets with no parked cars either | `life.no_cars` (it covers moving and parked cars) |
| Mountains and far land | `pf relief` |
| Cliffs, gorges, crags | `pf.rock_mat` on one smooth-shaded mesh |
