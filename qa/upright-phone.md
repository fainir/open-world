# Steering on a phone that is held upright

Measured on 2026-12-27 in Chrome with real touches, phone 390 x 844, on `index.html` and on a copy of the city file from the live server.

When a phone is held upright, the game turns its page by 90 degrees, so that the picture still fills the glass. A finger keeps moving on the glass. The home page translated the finger's path. A world that somebody changed or shared did not, because its page is sent without the home page's additions.

| In a changed world, phone upright | Before | Now |
|---|---|---|
| Push the stick forward | the player turns right, 2.5 radians in one second, and does not walk | walks forward |
| Push it back | turns left | walks back |
| Push it left or right | walks forward or back | turns left or right |
| The thumb of the stick | slides sideways, away from the finger | stays under the finger |
| Drag the picture to the side | looks up or down | looks to that side |
| Phone turned, and the home page | right | the same as before |

The repair is in one place now, `app/backend/upright_phone.py`. It is used while a game is sent, because the city on the live server and the worlds people saved come from older files. `index.html` has the same lines, so the builds for itch.io and CrazyGames get them with their next upload. A world whose edit rewrote these lines, or repaired the stick itself in a line below them, is sent as it is and keeps its own steering; when this was written no saved world had done either.

Run it again: `node qa/check-upright-phone.mjs <Playwright entry> [game file]` (about 30 seconds, no server). On the code before this change it stops at the first push of the stick in a changed world.

Since December 28, 2026 the home page and the twelve worlds were also started in WebKit, the engine of the iPhone's Safari, at 390 x 844: they run without errors. Steering with a finger was not tried there. Not tested: a real phone.
