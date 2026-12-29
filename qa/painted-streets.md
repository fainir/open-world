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
- `tests/test_painted_streets.py`: every game the site sends has the line once, the stored file stays, a world with its own ground keeps it, no ready-made world puts the old line back.
