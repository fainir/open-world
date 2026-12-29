# The sun shines on the mountain

December 29, 2026. Found while a ski world was being made: the whole mountain was dark blue, only the foot of it was white.

The game carries the sun along with the player so that its shadows are always near. It carried it along in two directions and forgot the height: the sun stood 212 metres above the sea, and so below everybody who was higher than that. On the peak (839 m) the light came from 626 metres under the player's feet. The snow was dark blue, and every plane, dragon and jet high in the air had its light from below.

One line, `P.y+` in front of the sun's height. `index.html` has it, and `app/backend/high_sun.py` adds it to older games while they are sent: the city on the live server and the worlds that visitors saved. The stored files stay as they are. A game whose author changed this line keeps its own.

![The peak before and now](high-sun.jpg)

## Checked

| | sun above a player at the start | sun above a player on the peak | snow on the peak, red / blue (0 to 255) |
|---|---|---|---|
| before | 105 m | -626 m | 161 / 213 |
| now | 214 m | 214 m | 232 / 236 |

- `node qa/check-high-sun.mjs <Playwright entry> [game file] [folder for pictures]` (about 15 seconds, no server), on `index.html` and on a copy of the city on the live server.
- `tests/test_high_sun.py`: every game the site sends has the line once, the stored file stays, a world with its own sun keeps it, no ready-made world puts the old line back.
