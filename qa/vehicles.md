# A vehicle from the list starts where it works

December 29, 2026. Found while the page about driving was checked: whoever chose skis stood on grass and read "Need snow!".

## What was wrong, measured in the city on the live server and in `index.html`

| What | Before | Now |
| --- | --- | --- |
| Skis, snowboard, snowmobile | put at x -830, where the ground is 13 to 52 high; snow begins at 25, white snow at 110 | at a height of 300 on the snow, facing the city. From there the slope falls to the city without one climb (61 lines from z -600 to 600) |
| Boats, jet ski, surfboard, submarine | put at x 830, dry sand on 75 of 75 lines | at the first place that is deep enough (x 890 to 1340), facing the sea; whoever stands on dry sand at x 800 or more is taken there too |
| Plane, helicopter, paraglider | 20 metres above the street, in front of a wall | above the highest roof on the 300 metres ahead |
| Getting into a car again | it faced the other way for 15 of 36 directions: the game turns a vehicle with a quaternion, and a turned mesh says the opposite angle y | a car is set upright when somebody gets out, so the angle is right, also for a game that puts the car back with `rotation.y` (PLAY AGAIN in the taxi world, 12 directions) |
| Slope (`index.html` only, the live city has none) | the sign was wrong: skis did 1 to 6 metres in two and a half seconds downhill, and every car was faster uphill | downhill is faster, uphill slower |
| Mountain | drawn from points 45 m apart, but one stood on the exact formula: more than a metre in or above the snow on 64 of 100 places, up to 15 | one stands on what is drawn, 0.00 apart on 300 places. It is computed 20 times faster, too |
| The list says | "Use arrows & enter to select" | "Click or tap one. Arrow keys and Enter work too" |

The city, the meadow, the beach and the desert keep their formula: there the two are at most a metre and a half apart, mostly less than 30 centimetres. A level field that somebody asks for is a new first line in `getH`, and it still counts everywhere. The points of the mountain are read once: a game that changes the ground while it runs must also empty `drawnMountainH.points`.

`app/backend/vehicle_starts.py` gives the same lines to the city on the live server and to every saved world while they are sent. Each line goes in only where the game still has the old one and none of the new names. For the mountain the ground function is cut in two, so that goes in only where the game still draws its ground from the same points and nothing but comments and level fields stands above the cut. A dry run on the live server (read only, counts): every saved change gets the lines for the vehicles, a few keep a ground of their own, no game gets a line twice.

## Checked

`node qa/check-vehicles.mjs <Playwright entry> [game file] [folder for pictures]` (about 50 seconds, no server): all 25 vehicles, each chosen in nine places (a street, the middle of the city, the beach, dry sand at the water, the sea, the coast in the far south, the foot of the mountain, the town in the north, the desert); 72 times into a car, motorcycle or horse again or put back by the game; 300 places on the mountain; and eight kinds of edited games, which must still be programs with a ground after the server has sent them.

- `index.html` and a copy of the city on the live server: no faults, no errors.
- Both without the repair (`RAW=1`): 75 of 225 starts wrong, 15 of 72 directions, the mountain up to 14 m away.

On skis from the summit to the grass: eleven seconds, 55 metres a second, in the air over every edge.

A reviewer who had not written it ran the whole game in Node, three times, at the end with all 114 earlier builds of the city. The first version of this repair turned the taxi the wrong way after PLAY AGAIN, left boats on land for a player at x 800 or more and counted an added hill twice when an edit renames `getH`. The second one stopped games from starting when an edit had put a value into the first line of `getH`, or had changed one of the new lines. The third look found four rarer edits of that kind and three builds from February whose planes could not be picked any more. All of it is repaired and part of the check or of `tests/test_vehicle_starts.py`.

![Skis, boat, plane and helicopter two and a half seconds after they were chosen in a street](vehicles/starts.jpg)

Not tried: a real phone.
