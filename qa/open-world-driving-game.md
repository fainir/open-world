# The page for "open world driving game", and the taxi world

`/open-world-driving-game` answers people who type "open world driving game" or "open world car game" with "browser", "online" or "free" (Google completes all of them, 2026-12-28). Before this page every search that reached us was our name or the words "open world". The page leads to the thirteenth ready-made world, `app/worlds/taxi.txt`, and to the two others for drivers.

## How the taxi world was made

Six wishes were typed one after the other, as they stand on its card on `/worlds`. Each answer was tried out before the next wish was typed, so the wishes are what a player missed: the arrow was hard to read from behind, 15 seconds were not enough for a long ride, hardly any other cars were to be seen, then all of them were blue and the beam of light filled the screen green. `qa/make-world.py` turned the result into the edits of `app/worlds/taxi.txt`.

A model with the rules of the studio wrote the answers; no visitor's allowance and no provider call of the site was used.

## What was driven on 2026-12-29

All of it in Chrome on a Mac with the game's own keys. Time ran by pictures, not by the clock, so a slow computer changes nothing.

The taxi:

| Tried | Result |
|---|---|
| start, eight times | always at (-418, 75) on a free street, sitting in the taxi |
| five rides in a row by a driving script | 134 seconds, $371, 112 seconds left on the clock, never stuck |
| clock at zero, on a computer | "PLAY AGAIN" (H) and "DRIVE ON" (Z) both work |
| clock at zero, with touches at 844 x 390 | both buttons work, 163 x 51 and 192 x 51 pixels |
| other cars, 60 seconds | 22 in all, 8 to 15 of them within 60 metres, none in a house, 0.2 to 0.4 ms a picture |

The roads, in the car:

| From | To | Way | Time |
|---|---|---|---|
| city | forest, over the mountain | 1,021 m, highest point 500 m | 16.7 s |
| city | desert | 1,648 m | 26.4 s |
| city | North Town | 1,975 m, never higher than 41 m | 36 s |
| Mountain Village | North Town | 1,960 m, highest point 303 m | 31.4 s |
| race track, one lap | | 1,714 m, ten computer cars, all moving | 63 s |

The same road from the city to North Town (x = 0, from z = 760 to z = 2700), with Shift held all the way:

| Motorbike | Car | Quad bike | Go-kart | Horse | Kick scooter | Bicycle | Skateboard |
|---|---|---|---|---|---|---|---|
| 24.1 s | 29.6 s | 34.9 s | 38.4 s | 42.6 s | 54.5 s | 59.6 s | 68.0 s |

Waiting beside the race track: two cars, a motorbike, three go-karts, a quad bike and a kick scooter. The page names four of them.

Off the road, eight seconds straight ahead in the car: 450 to 454 m on the meadow, the desert's sand, the beach, the mountain's snow and in the forest. It is as fast there as on the road. Against a wall the car stops, and it backs out again; nothing breaks.

Speeds: every land vehicle was driven until it went no faster. The order is the one of the game's list (`VDEFS`), and `tests/test_public_pages.py` compares the page with that list. Shift does not raise the top speed, it only gets there sooner. The list in the game writes "km/h" behind its numbers, but they are metres a second, so the page gives an order and times instead of a speed.

## Not tested

A real phone, a real iPhone, Firefox, and a person other than us at the wheel.
