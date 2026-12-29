# A vehicle from the list starts where it works

December 29, 2026. Found while the page about driving was checked: whoever chose skis stood on grass and read "Need snow!".

## What was wrong, measured in the city on the live server and in `index.html`

| What | Before | Now |
| --- | --- | --- |
| Skis, snowboard, snowmobile | put at x -830, where the ground is 13 to 52 high; snow begins at 25, white snow at 110 | at a height of 300 on the snow, facing the city. From there the slope falls to the city without one climb (61 lines from z -600 to 600) |
| Boats, jet ski, surfboard, submarine | put at x 830, dry sand on 75 of 75 lines | at the first place that is deep enough (x 890 to 1340), facing the sea |
| Getting into a car again | it faced the other way for 15 of 36 directions: the game turns a vehicle with a quaternion and then read the angle y | it looks where it looked before |
| Slope (`index.html` only, the live city has none) | the sign was wrong: skis did 1 to 6 metres in two and a half seconds downhill, and every car was faster uphill | downhill is faster, uphill slower |
| Mountain | drawn from points 45 m apart, but one stood on the exact formula: more than a metre in or above the snow on 64 of 100 places, up to 15 | one stands on what is drawn, 0.00 apart on 300 places. It is computed 20 times faster, too (0.65 instead of 13 microseconds) |
| The list says | "Use arrows & enter to select" | "Click or tap one. Arrow keys and Enter work too" |

The city, the meadow, the beach and the desert keep their formula: there the two are less than a metre apart, and a level field that somebody asks for is a first line in `getH`, which still counts everywhere, on the mountain too.

`app/backend/vehicle_starts.py` gives the same lines to the city on the live server and to every saved world while they are sent. Each line goes in only where the game still has the old one. Read on the live server: every saved change still has the old lines of the list, and of those with a ground of their own none builds anything on the mountain.

## Checked

`node qa/check-vehicles.mjs <Playwright entry> [game file] [folder for pictures]` (about 40 seconds, no server): all 25 vehicles, each chosen in a street, on the beach, in the sea, at the foot of the mountain, in the town in the north and in the desert; 36 times out of a car, motorcycle or horse and in again; 300 places on the mountain; no errors.

- `index.html` and a copy of the city on the live server: no faults.
- The same city without the repair (`RAW=1`): 47 of 150 starts wrong and 15 of 36 directions.

Eleven seconds on skis (`ski-run`): 300 m down to the grass, 55 metres a second, in the air over every edge.

![On skis above the city](vehicles/skis.jpg)

Not tried: a real phone.
