# The page for "open world driving game", and the taxi world

`/open-world-driving-game` answers people who type "open world driving game" or "open world car game" with "browser", "online" or "free" (Google completes all of them, 2026-12-28). Before this page every search that reached us was our name or the words "open world". The page leads to the thirteenth ready-made world, `app/worlds/taxi.txt`, and to the two others for drivers.

## How the taxi world was made

Seven wishes were typed one after the other, as they stand on its card on `/worlds`. Each answer was tried out before the next wish was typed, so the wishes are what a player missed: the arrow was hard to read from behind, 15 seconds were not enough for a long ride, hardly any other cars were to be seen, then all of them were blue and the beam of light filled the screen green. The seventh wish holds what a tester found, an AI agent that had never seen the world: the two buttons at the end did not answer the mouse, because the game was still holding it; nothing led back to the taxi after getting out; and the first message covered the road on a phone. `qa/make-world.py` turned the result into the edits of `app/worlds/taxi.txt`.

Claude Haiku wrote the answers, the model family the studio uses, with the studio's own instructions and with the game's code as the studio sends it. It ran as a helper on our own computer, so no visitor's allowance and no provider call of the site was used. One difference: the helper could think before it answered, the studio's model answers at once.

## What was driven on 2026-12-29

All of it in Chrome on a Mac with the game's own keys. Time ran by pictures, not by the clock, so a slow computer changes nothing.

The taxi, after its seventh wish:

| Tried | Result |
|---|---|
| start, eight times | always at (-418, 75) on a free street, sitting in the taxi. Since the painted streets lie between the houses ([painted-streets.md](painted-streets.md)) that place is an empty square, so the taxi waits at (-430, 93), in the right-hand lane of the street beside it |
| five rides in a row by a driving script | 107 seconds, $461, 145 seconds left on the clock, never stuck |
| clock at zero, on a computer | "PLAY AGAIN" (H) and "DRIVE ON" (Z) both work |
| clock at zero, with touches at 844 x 390 | both buttons work, 163 x 51 and 192 x 51 pixels |
| a real mouse click on "PLAY AGAIN" and on "DRIVE ON" while the game holds the mouse | both answer; before the seventh wish neither did |
| getting out and going away | an arrow on the screen and "BACK TO TAXI: 173 m" lead back |
| "PLAY AGAIN" far away from the start | the taxi stands at the start again, and after one second the camera is behind it |
| other cars | 22 in all in eight colours, 6 to 15 of them within 60 metres, none in a house, 0.1 to 0.4 ms a picture |
| driving into the beam of light | the beam is hidden while the taxi is inside it; before the sixth wish the whole screen turned green |

Every control the page names for a phone, with real touches at 844 x 390, two fingers for the stick and BOOST:

| Touched | Result |
|---|---|
| stick up for 0.9 seconds | 24 metres a second; with a second finger on BOOST 43 |
| stick down | brakes, then goes back |
| stick up and to the side | turns left, turns right |
| ENTER, and ENTER again | out of the taxi, and in again |
| VEHICLE, then boat | in the boat at once, at the edge of the sea, and off it goes |
| VEHICLE, then motorcycle, then airplane | in it at once; it drives, it flies |
| VEHICLE, then ski | on December 29 on grass at the foot of the mountain, with the words "Need snow!", so the page did not name skis. Since the repair in `qa/vehicles.md`: at a height of 300 on the snow, facing the city, eleven seconds down to the grass |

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

## Other facts on the page

- 25 vehicles stand in the game's list (`VDEFS`), among them boats, a plane, a helicopter, a submarine and a skateboard. `tests/test_public_pages.py` counts them.
- Both wishes that the page suggests were typed into a copy of the taxi world and answered by the same helper. "make it a rainy night": rain all around, a dark sky, and the rides, the arrow and the clock work as before. "let a police car chase me": two police cars that catch up, five hearts, and one can shoot them. Two rides in each, no errors.
- The game has no sound. Only the dinosaur world roars.
- Beside the race track wait two cars, a motorbike, three go-karts, a quad bike and a kick scooter.
- Slow Roads is named "on a computer", because on a phone-sized screen we did not get as far as its car ([open-world-browser-games.md](open-world-browser-games.md)).

## Not tested

A real phone, a real iPhone, Firefox, and a person other than us at the wheel.
