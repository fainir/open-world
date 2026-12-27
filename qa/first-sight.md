# A wish stands where the player looks - December 27, 2026

## Why

Claude was never told where the player starts and how big things are. So it built well and put it somewhere: "add a castle" stood 1.5 km behind the player, a UFO circled high above the other end of the city, dinosaurs waited in the forest, and "giant whales" were 13 units long. Somebody who typed such a wish and watched the first quarter of a minute saw the same game as before.

## What changed

The instructions to Claude (`FIRST_SIGHT` in `app/backend/agent.py`) now say:

- where the game starts, which way the player looks, when and where they land, and which place in that view is free, for things on the ground and for things in the air;
- that people and animals start in that view, and that what follows the player keeps ahead of them, because the camera flies behind;
- that a wish for a far place (the beach) moves the start there;
- how big a unit is, and what "big" and "giant" mean at least;
- that the new thing is there from the first frame, not only after a key or a walk.

A world whose start was moved by an earlier change gets the same rule in general words instead of the numbers of the city. Older lines that said the opposite ("place it outside the city", "always inside a zone", "visible from 400 units") are changed, and the list of names is now the real one (`cam`, `P`, `R`; before it named `camera`, `player` and `renderer`, which the game does not have). The game itself, the limits and the size of a request stay as they are.

## Checks

- `qa/check-first-sight.mjs` plays the city without touching a key and measures what the text says: start, landing after 14 seconds, nothing on the free strip, and both recommended places in the picture from the first second on. It passes on `index.html` and on a copy of the older city file that the live server uses. If somebody moves the start of the game, it fails.
- `tests/test_first_sight.py` (3 cases): the city gets the numbers, a moved start gets the general rule, own keys too; every name in the text exists in the game. Six deliberate mistakes were noticed.
- The same wishes before and after, written as the server would send them, answered once each by the same model outside production, applied by the real editor code and opened in Chrome without touching a key:

| Wish | Before | Now |
|---|---|---|
| add a castle | 1.5 km behind the player | in front of the landing place, in view after 2 seconds |
| add a ufo | circled 230 units up above the other side of the city | hovers ahead, in view after 2 seconds |
| add dinosaurs | in the forest, 1 km to the side | two large ones and a pack of small ones at the landing place, one runs along |
| Make it sunset and let giant whales swim between the towers | sunset, and whales 13 units long | sunset, and three whales over 100 units long ahead |

  In the four games of the old kind the new thing was not once in the picture during the first 14 seconds (the sunset was); in the four new ones it was. Seven more wishes got the new instructions only: a night with a big moon (the moon hangs in view), zombies (they reach the player at the landing), a robot that follows (it floats ahead and to the side), a dog, a giant roller coaster, ramps on the beach and then a castle in that world (the start had moved to the beach, and the castle stands in its view). All were saved by the editor code, and none added an error. A first robot walked behind the player, where the camera never looks; the line about the camera comes from that.

![Castle, UFO, dinosaurs and whales, before and now](first-sight/before-and-now.jpg)

One answer per wish shows the direction, not a rate: Claude writes a little differently each time.
