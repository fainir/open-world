# A changed game starts right in front of the wish - December 27, 2026

## Why

Claude was never told where the player starts and how big things are. So it built well and put it somewhere: "add a castle" stood 1.5 km behind the player, dinosaurs waited in the forest, and "giant whales" were about 17 units long with their tails. Somebody who typed such a wish and watched the first quarter of a minute saw the same game as before.

A first version of this change kept the start in the air and told Claude which place in that view is free. Measured, that was not good enough: from 100 units up a person is not in the picture for the first six seconds and at most 13 pixels tall until the landing, and a castle is a small spot; the start on the beach faced a house wall; a second thing stood hidden behind the first one. So the start now moves to the wish and not the wish to the start.

## What changed

The instructions to Claude (`first_sight()` in `app/backend/agent.py`) sort a wish into one of three kinds:

1. The wish names a place, or it belongs in water: it is built there and the game starts there on foot (the beach, the edge of the sea, the desert, the middle of the city, or another place on free ground).
2. The wish changes only the whole world, the sound or the screen, or how the player glides, or it brings something that flies along with the player: the game starts in the air as always.
3. Everything else, also what the player looks like, wears or rides: the game starts on foot on a level meadow just outside the city, with the wish in front.

They give four lines to copy for the start on foot, and say how far ahead small things, houses, flat things, whales in the sky and companions are, how far to the side a small window shows, that something that moves keeps its whole path in there, which way `yaw` and `rgt()` point, how big a person, a car and a house are, and how big "big" and "giant" are at least. A change to something the game has already (all cars blue) puts one of it beside the player. A world whose start was moved by an earlier change keeps its start; the text then gives the distances that fit, for a start on foot or for one in the air.

`focus.py` shows an edit what earlier edits built, up to 30,000 characters of it, so that a second thing stands beside the first one and not in it. Older lines that said the opposite ("place it outside the city", "always inside a zone") are changed, and the list of names is the real one (`cam`, `P`, `R`; before it named `camera`, `player` and `renderer`, which the game does not have).

The tip "Flying from the mountains!" is shown only to a player who flies (`app/backend/game_security.py`).

The base game, its start, the limits and the prices stay as they are. The instructions are about 5,800 characters longer than before. A whole request is about 176,500 characters, by our estimate 95,500 tokens and so below the 100,000 at which the price per token goes up; the real count is read from the first real edit.

## Checks

- `qa/check-first-sight.mjs` reads the places, distances, directions and sizes out of the instructions and measures them in the running game, in the smallest usual window (1024 pixels wide, with the chat open beside the game): the start, the flight and the landing; that all five places are free, looked at from above; that from each start on foot people, a house, a castle, whales, companions and something small that goes in a circle are in the picture from the third to the fourteenth second and the player covers none of the small ones; that a car or a boat beside the player answers to E at once and drives off straight ahead; that level ground is level and a field on it is seen from its edge; that no start draws more than 1.3 times as many things as the usual one; how many people fit, and that they walk away. It passes on `index.html` and on a copy of the older city file that the live server uses. If somebody moves the start or builds on one of these places, it fails. Advice is not measured (what counts as "big", which wish belongs where).
- To see whether that check really measures, 41 statements of the text were changed one at a time, for example "left" to "right" or 30 units to 8. It stopped at 38 of them. Two of the other three changes were no mistakes: the free ground on the meadow and on the beach reaches farther than the text says. The last one puts a small companion 3 units ahead in place of 6, where a player sees it too.
- `tests/test_first_sight.py` (6 cases): the city gets its numbers, a moved start gets the general rules with the distances of its own kind of start, own keys too; every name in the text exists in the game, and so do the lines that the text asks to replace; the tip.
- Sixteen wishes, written as the server would send them, were answered by the same model outside production, applied by the real editor code and opened in Chrome in a window of 980 by 720 without touching a key. All were saved without an error of the game. In 12 of them the first answer was in the picture from the second second on, and large enough. In four it was not: a jetpack hung unseen under the glider, a castle after the whales stood 400 units away, a shark swam off after three seconds, a castle in the night stood small 138 units away. The text was repaired after each of the four, and the same wish asked again was in the picture. The other twelve were not asked again after these repairs.

| Wish | What a player sees who does nothing |
|---|---|
| add a castle | a castle with red roofs fills the middle of the picture |
| make it night and add zombies that chase me | night, two big zombies with glowing eyes beside the player |
| the same world, then: add a castle | a dark castle straight ahead, the zombies' eyes in front of it |
| let giant whales swim through the sky | two whales over the sea, seen from the edge of the water |
| the same world, then: add a castle | a castle on a rock in the sea, under the whales |
| add a boat i can drive | a boat right ahead, "Press E - Boat" |
| add a shark | a shark circles beside the player at the edge of the water |
| add a giant robot | stands above the player on the meadow |
| add a giant robot that destroys the city | marches over the meadow toward the city |
| add a flock of birds (twice) | once a flock ahead in the usual flight for eight seconds, once a flock over the meadow all the time |
| give me a jetpack | a jetpack on the player's back |
| give my character big white wings so i can fly | big white wings on the player's back, the camera a little farther away |
| add a football field with players | begins just ahead, with a goal and players in three colours |
| make all the cars blue and twice as fast | a blue car beside the player, "Press E - Car" |
| add a casino i can go into | a red casino with a lit sign on the meadow |

An earlier round of the same day, with the text before the places in the water and the repairs above, gave this picture (eight seconds after the start):

![Four wishes before and now](first-sight/before-and-now.jpg)

One answer per wish shows the direction, not a rate: Claude writes a little differently each time. What real wishes do from now on is counted in the saved games (place of the new thing against the start of that game), without reading a wish.
