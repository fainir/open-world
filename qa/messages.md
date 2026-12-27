# What the game says can be read

Measured on 2026-12-27 in Chrome on `index.html` and on a copy of the city file from the live server: the home page, a published world and a saved or shared world, each in four windows of a computer and on three phones (one held upright). The longest message and the longest hint were shown, with points and a counter.

| | Before | Now |
|---|---|---|
| Views in which something covered something else | 21 of 21 | none |
| Computer: "Click to shoot", "Press E - Car" | behind the help with the keys, or behind the guide of the home page | above it, however many rows it has |
| Small window beside the chat: name of the weapon | on the help with the keys | above it |
| Phone: a long message | on the hint for a vehicle, on a counter at the top and on the full screen button | under the counter, in the middle |
| Phone: points | on the pause button | under it |
| Words | "CAR - F to exit" on a phone, "Tap FIRE" for a button that is called SHOOT | "tap ENTER to get out", "press E to get out", "Tap SHOOT" |
| Phone: a hint in a world with a counter and a health bar below it | behind the health bar on all nine phone views | below the lowest of them |
| "X / Click - Shoot" in the help | X fired the gun, but a world's own robot or snowman, which looks for a click, took no harm | X is the same as a click everywhere |
| The first hint of a world ("Walk to the green dragon and press E to ride it!") | only for somebody who pressed start within 1.5 seconds of loading | 1.5 seconds after the start |

![Before and now](messages.jpg)

An independent player who tried twelve worlds found it: on a computer they could not read a single start message. On its second visit it found the health bar in front of the hint and the key that did nothing to the giant robot. The stored files stay as they are: `app/backend/readable_messages.py` changes the lines while a game is sent, each one only where the game still has the old line, so a world that placed a message itself keeps it there. `index.html` has the same lines, so the builds for itch.io and CrazyGames get them with their next upload.

Run it again: `node qa/check-messages.mjs <Playwright entry> [game file] [folder for pictures]` (about one minute, no server). `LOOK=1` lists what covers what and goes on.

Not tested: a real phone, Safari. A message that a changed world draws itself can still lie on another one.
