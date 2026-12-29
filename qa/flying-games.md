# The page for "flying games", and the stunt plane world

`/flying-games` answers people who type "flying games online free no download", "plane games online free", "airplane game online free without downloading" or "helicopter game online play free" (Google completes all of them, 2026-12-29). The page leads to the fourteenth ready-made world, `app/worlds/plane.txt`, and to the two others for pilots, the dragon and the jets.

## How the stunt plane world was made

Eleven wishes were typed one after the other, as they stand in `app/worlds/plane.txt`. Each answer was tried out before the next wish was typed, so the wishes are what a player missed: the rings were small and the plane fast, a missed ring stopped the course, the plane flew right through the walls of houses, and somebody who got out lost the rings and the clock.

After the fifth wish a tester, an AI agent that knew nothing about the game, played it for the first time. They got lost after turning away, did not notice a missed ring, could not find the plane in the list of vehicles and did not know how to get back in. Wishes six to ten answer that. The sixth answer drew an arrow that looked like a ball from behind, so the seventh asked for the flat one at the top. Then the same tester played it again: all six findings were fixed or better, walking back to the plane worked five of five times, and two messages stood on the screen too long. The eleventh wish answers that.

Claude Haiku wrote the answers, the model family the studio uses, with the studio's own instructions and with the game's code as the studio sends it. It ran as a helper on our own computer, so no visitor's allowance and no provider call of the site was used. One difference: the helper could think before it answered, the studio's model answers at once.

## What was flown on 2026-12-29

All of it with the game's own keys. Time ran by pictures, not by the clock, so a slow computer changes nothing.

| Tried | Result |
|---|---|
| start | in the seat after half a second, above the roofs, the first ring right ahead |
| the whole course, by a flying script | 43 rings in 96.6 seconds, no wall touched |
| the same, by a script that decides only three times a second and steers loosely, like a beginner | 96.4 seconds, never stuck |
| straight at the wall of a house, from many sides | the plane goes up along the wall with sparks and on over the roof, never stuck |
| turning away from the course | the arrow at the top turns until it points down, that is back, and shows the distance |
| getting out in the air, at 14 places of the course | the plane stands on the ground, at most places 10 to 40 metres away, once 97; the arrow leads to it; rings and clock wait |
| walking to the parked plane in a straight line and pressing E there | 13 of 14 times back in the air 24 metres in front of the ring where the course stopped, and through it without touching a key; once a house stood in the way |
| "Stunt plane", the first entry in the list of vehicles | the same as with E, 14 of 14 |
| a click, with a real mouse while the game holds it | barrel roll; the next ring counts double |
| a missed ring | "MISSED! +3 s", three seconds on the clock, and the counter does not count it |
| the finish | time and best time for four seconds, then a new round; the best time stays in this browser (true since `qa/kept-notes.md`; before that it was gone after a reload) |

Every control the page names for a phone, with real touches at 844 x 390:

| Touched | Result |
|---|---|
| stick to the side for a second | turns left, turns right |
| stick up, stick down | nose up, nose down |
| JUMP held for 1.5 seconds | it climbs, even with the nose down: 12 metres higher |
| SHOOT | barrel roll |
| ENTER | out of the plane |
| VEHICLE, then airplane, helicopter, paraglider, wingsuit, stunt plane | in it at once, and it flies |

The same with real keys on a computer: A, D, left and right turn; W, S, up and down move the nose; the space bar climbs; E gets out; V opens the list.

The other aircraft, in the city that everybody starts from:

| | from the city to North Town, 1,975 m | through a house |
|---|---|---|
| airplane | 17.5 s | flies through, 8 of 8 |
| helicopter | 32 s | flies through, 8 of 8 |
| paraglider | 51 s | flies through, 8 of 8 |
| wingsuit | - | lands on the roof |

The airplane crosses the world (9.8 km) in 75 seconds. The highest peak is 840 m. With the nose up and the space bar held for a minute the airplane was 8,636 m high, so there is no ceiling. All three keep moving forward: nothing hovers.

The tester took the airplane from the list and saw "a tiny blue speck". Its wings lay along the body, and at full speed the camera is far behind. The wings stand across now and the plane is two and a half times as big:

![The airplane from behind, before and after](flying-games/airplane.jpg)

## Other facts on the page

- Both wishes that the page suggests were typed into a copy of the finished world and answered by the same helper: "make it night" (a dark blue sky and a pale moon) and "let it snow" (snow falls wherever the plane goes). The whole course was flown in both, no errors.
- 25 vehicles stand in the game's list (`VDEFS`), four of them fly. In its own world the stunt plane is the first entry of the list.
- The game has no sound. Only the dinosaur world roars.
- The dragon stands a few steps away at the start of its world, the jet within reach of E; in the jet world the player has five hearts and the red planes shoot back (`app/worlds/dragon.txt`, `jet.txt`; started in both on 2026-12-29).
- In the jet world a click or SHOOT fires at the red planes, on the dragon it breathes fire for as long as it is held (both worlds say so when they start). Both start on foot.
- Getting back in with ENTER beside the parked plane, by touch: the tester did it twice, both times it worked; with E on a computer three of three times.
- Everything on this page was flown on a Mac in Chrome, the touches at 844 x 390 pixels.
- Of the city's four that fly, airplane, helicopter and paraglider start above the roofs ahead; the wingsuit starts a little above the player.
- Two free changes in 24 hours, without an account: `ACTOR_LIMIT` in `app/backend/included_ai.py`; at most four from one network (`IP_LIMIT`), and the money for all visitors together is limited too.
- No adverts: the game and the pages load none. The source is public at https://github.com/fainir/open-world.
- Turning circle: the helicopter turns faster than the airplane at half its speed (`VDEFS`). The start page begins in the wingsuit.
- GeoFS (a runway and a plane's gauges) and fly.pieter.com (asks for a name; other pilots and advert billboards in the same sky) were opened on 2026-12-26 ([open-world-browser-games.md](open-world-browser-games.md)), the page that also lists 12 games.

Not tried: a real phone.
