# A changed game starts right in front of the wish - December 27, 2026

## Why

Claude was never told where the player starts and how big things are. So it built well and put it somewhere: "add a castle" stood 1.5 km behind the player, dinosaurs waited in the forest, and "giant whales" were about 17 units long with their tails. Somebody who typed such a wish and watched the first quarter of a minute saw the same game as before.

A first version of this change kept the start in the air and told Claude which place in that view is free. Measured, that was not good enough: from 100 units up people, dogs and zombies cannot be seen for the first nine seconds and a castle is a small spot; the start on the beach faced a house wall; a second thing stood hidden behind the first one. So the start now moves to the wish and not the wish to the start.

## What changed

The instructions to Claude (`first_sight()` in `app/backend/agent.py`) sort a wish into one of three kinds:

1. The whole world changes, or something flies by itself: the game starts in the air as always, and what flies is in that view.
2. The wish names a place: it is built there and the game starts there on foot (the beach, the desert, the middle of the city, or another place on free ground).
3. Everything else, also what the player looks like, wears or rides: the game starts on foot on a level meadow west of the city, with the wish in front.

They give four lines to copy for the start on foot, and say how far ahead small things, houses, flat things and companions stand, which way `yaw` and `rgt()` point, how big a person, a car and a house are, and how big "big" and "giant" are at least. A change to something the game has already (all cars blue) puts one of it in front of the player. A world whose start was moved by an earlier change keeps it and gets the same rules in general words.

`focus.py` shows every edit what earlier edits built, so that a second thing stands beside the first one and not in it. Older lines that said the opposite ("place it outside the city", "always inside a zone") are changed, and the list of names is the real one (`cam`, `P`, `R`; before it named `camera`, `player` and `renderer`, which the game does not have).

The base game, its start, the limits and the prices stay as they are. The instructions are 4,200 characters longer than before; the whole request stays under the size at which the price per token goes up (estimated, to be read from the first real edit).

## Checks

- `qa/check-first-sight.mjs` reads the numbers out of the instructions and measures each of them in the running game: the start, the flight and the landing; that all six stretches of ground are free, looked at from above; that from each of the four starts on foot a person 6 to 30 units ahead is at least 27 pixels tall, a house, a castle and a companion are in the picture for all of the first 12 seconds and a field is seen from above its edge; that no start draws more than 1.3 times as many things as the usual one; directions, sizes and the number of people. It passes on `index.html` and on a copy of the older city file that the live server uses. If somebody moves the start or builds on the meadow, it fails.
- To see whether the check really measures, NOTICED_LINE
- `tests/test_first_sight.py` (5 cases): the city gets its numbers, a moved start gets the general rules, own keys too; every name in the text exists in the game, and so do the lines that the text asks to replace.
- Eleven wishes, written as the server would send them, answered once each by the same model outside production with the final text, applied by the real editor code and opened in Chrome without touching a key. All were saved without an error, and in all of them the wish is in the picture two seconds after the start:

| Wish | Before | Now |
|---|---|---|
| add a castle | 1.5 km behind the player | fills the middle of the picture |
| the same world, then: add a haunted house | not tried | stands beside the castle |
| add dinosaurs | in the forest, 1 km to the side | a large one and three smaller ones ahead |
| add zombies that chase me and die when i shoot them | not seen from the air | five walk at the player and stand before them after 8 seconds |
| Make it sunset and let giant whales swim between the towers | sunset, and whales 17 units long that nobody sees | sunset, and three whales 160 units long over the first streets |
| add a dog that follows me | not tried | trots ahead and to the left |
| add a football field | not tried | begins at the player's feet, with goals |
| put big ramps on the beach | not tried | the game starts on the beach between two big ramps |
| make all the cars blue and twice as fast | not one car in the picture | a blue car 8 units ahead |
| a girl with pink hair and a purple dress (in Spanish) | a purple dot under the glider | in the middle of the picture |
| the one-click dragon | flies ahead (its text says where) | flies ahead, the start in the air is kept |

![Four wishes before and now, eight seconds after the start](first-sight/before-and-now.jpg)

One answer per wish shows the direction, not a rate: Claude writes a little differently each time. What real wishes do from now on is counted in the saved games (place of the new thing against the start of that game), without reading a wish.
