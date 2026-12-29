# The streets lie between the houses

December 29, 2026. Found while race courses through the city were being tried: a car on a street from west to east drove on the pavement, and the painted street ran through the houses beside it.

The ground of the city is one picture of a crossing that repeats every 42 metres. From north to south it met the gaps between the houses, from west to east it lay 18 metres off, because 1,500 metres of city do not hold a whole number of pictures and the picture is laid from the other end. All 1,043 houses of the city stood on a painted street.

One line moves the picture: `cTex.offset.y=(ST-CS)/BK`. `index.html` has it, and `app/backend/painted_streets.py` adds it to older games while they are sent: the city on the live server and the worlds that visitors saved. The stored files stay as they are. A game whose author changed the ground keeps its own.

![Straight from above, before and now](painted-streets.jpg)

## Checked

| | houses on a painted street | streets from west to east in their gap | streets from north to south in their gap |
|---|---|---|---|
| before | 1,043 of 1,043 | 0 of 35 | 35 of 35 |
| now | 0 of 1,043 | 35 of 35 | 35 of 35 |

- `node qa/check-painted-streets.mjs <Playwright entry> [game file] [folder for pictures]` (about 15 seconds, no server), on `index.html` and on a copy of the city on the live server.
- `tests/test_painted_streets.py`: every game the site sends has the line once, the stored file stays, a world with its own ground keeps it, no ready-made world puts the old line back, the taxi waits on a street.
- Worlds that visitors saved, counted on the server without reading any: 191 different ones. All have the line once and the same three numbers before it, none moves the ground itself. Nine have other colours or something added to the picture or the houses; no street and no house was moved.

## The taxi

A reviewer found what the wrong paint had carried: `app/worlds/taxi.txt` started at (-418, 75), and the only street there was the painted one. The place is an empty square. Now the taxi waits at (-430, 93), in the right-hand lane of the street beside it, with its first passengers 48 metres ahead. PLAY AGAIN goes back there, the 22 other cars drive around that place, and the three pictures of that world were taken again.

The start itself stays (-418, 75), because the server knows that place: when somebody adds something later, it moves the start in front of it, and the taxi comes along. It pulls onto the street only when it still stands on the square. Tried with a castle on the meadow (the taxi stands in front of it, as before), a rainy night and two police cars (both start on the street).

The second review found two gaps in that, both repaired and measured in the game:
- The AI that makes later wishes was still told the place of the square, and what it puts 6 to 20 metres ahead of that stands beside the taxi. `first_sight` in `app/backend/agent.py` now names the place of the taxi, wherever the changed game starts. Five small things, 6 to 30 metres ahead: one of them was in the first picture before, now all five are. A house or a castle would have stood across the street, because the rules put it in the middle: for the taxi they say that it belongs on the empty block at the right. A house of 14 and a castle of 28 metres there are whole in the first picture, and the street stays free. Tried on December 29 with a small model in the place of the game's AI, which got exactly the text the server sends: "add a castle", "add a big dinosaur" and "put a red sports car next to me". Castle and dinosaur went on the empty block, the car beside the taxi; all three are in the first picture at 960 and 375 pixels width, and the lane stays free. (The car came out white: the model painted it by a rule that misses white and black cars.)
- Whoever already held W while the game started had moved some millimetres, and then the taxi stayed on the square. Now it pulls out from anywhere within two metres.

Driven again by the script, on this spot: five rides in 113 seconds, $434, never stuck; the end of the clock at computer and phone size; PLAY AGAIN near and 990 metres away, and with a real mouse click while the game holds the mouse; DRIVE ON, getting out and the arrow back to the taxi; eight starts with nothing between the taxi and the first circle, 1.9 seconds with W alone. Not tried again: a real phone.
