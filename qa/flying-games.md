# The page for "flying games", and the stunt plane world

`/flying-games` answers people who type "flying games online free no download", "plane games online free", "airplane game online free without downloading" or "helicopter game online play free" (Google completes all of them, 2026-12-29). The page leads to the fourteenth ready-made world, `app/worlds/plane.txt`, and to the two others for pilots, the dragon and the jets.

## How the stunt plane world was made

Five wishes were typed one after the other, as they stand on its card on `/worlds`. Each answer was tried out before the next wish was typed, so the wishes are what a player missed: the rings were small and the plane fast, a missed ring stopped the course, the plane flew right through the walls of houses, and somebody who got out lost the rings and the clock.

Claude Haiku wrote the answers, the model family the studio uses, with the studio's own instructions and with the game's code as the studio sends it. It ran as a helper on our own computer, so no visitor's allowance and no provider call of the site was used. One difference: the helper could think before it answered, the studio's model answers at once.

## What was flown on 2026-12-29

All of it with the game's own keys. Time ran by pictures, not by the clock, so a slow computer changes nothing.

| Tried | Result |
|---|---|
| start | in the seat after half a second, above the roofs, the first ring right ahead |
| the whole course, by a flying script | 43 rings in 93.8 seconds, no wall touched |
| the same, by a script that decides only three times a second and steers loosely, like a beginner | 96.7 seconds, never stuck |
| straight at the wall of a house, from many sides | the plane goes up along the wall with sparks and on over the roof, never stuck |
| getting out in the air | the plane sinks to the ground, rings and clock wait |
| "Stunt" in the list of vehicles | the same plane again, and the course goes on with the ring where it stopped |
| a click, with a real mouse while the game holds it | barrel roll; the next ring counts double |
| a missed ring | three seconds on the clock |
| the finish | time and best time for four seconds, then a new round; the best time stays in this browser |

Every control the page names for a phone, with real touches at 844 x 390:

| Touched | Result |
|---|---|
| stick to the side for a second | turns left, turns right |
| stick up, stick down | nose up, nose down |
| JUMP held for 1.5 seconds | 26 metres higher |
| SHOOT | barrel roll |
| ENTER | out of the plane |
| VEHICLE, then airplane, helicopter, paraglider, wingsuit, stunt | in it at once, and it flies |

The same with real keys on a computer: A, D, left and right turn; W, S, up and down move the nose; the space bar climbs; E gets out; V opens the list.

The other aircraft, in the city that everybody starts from:

| | from the city to North Town, 1,975 m | through a house |
|---|---|---|
| airplane | 17.5 s | flies through, 8 of 8 |
| helicopter | 32 s | flies through, 8 of 8 |
| paraglider | 51 s | flies through, 8 of 8 |
| wingsuit | - | lands on the roof |

The airplane crosses the world (9.8 km) in 75 seconds. The highest peak is 840 m. With the nose up and the space bar held for a minute the airplane was 8,636 m high, so there is no ceiling. All three keep moving forward: nothing hovers.

## Other facts on the page

- Both wishes that the page suggests were typed into a copy of the finished world and answered by the same helper: "make it night" (a dark blue sky and a pale moon) and "let it snow" (snow falls wherever the plane goes). The whole course was flown in both, no errors.
- 25 vehicles stand in the game's list (`VDEFS`), four of them fly. In its own world the stunt plane stands in the list too.
- The game has no sound. Only the dinosaur world roars.
- GeoFS and fly.pieter.com were opened on 2026-12-26 ([open-world-browser-games.md](open-world-browser-games.md)).

Not tried: a real phone.
