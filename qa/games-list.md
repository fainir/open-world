# The list of games shows pictures

December 29, 2026. Found while looking at the live site on a computer and at phone size.

## The list

The purple button at the top opens every published game. It was a list of names, the newest first, so the best worlds stood at the end and nothing said what one would play.

- Each game has its picture on top, and a press on the picture plays it, as the button "Play" does. The ready-made worlds bring their picture along (`app/static/worlds/`), five older games have one in `app/static/games/`, and the city shows its own.
- "Our picks" is the first view: the ready-made worlds in the order of `/worlds`, then everybody's games, the newest first. "Recent" and "Top Starred" stand beside it, as before.
- A game that a visitor publishes has no picture, so its card is only shorter. Nothing is made up for it.

![The list on a computer and on a phone](games-list/list.jpg)

## Checked

- `tests/test_worlds.py`: the order of the three views, a picture that exists for each of our worlds and none for a stranger's game, the same games on three pages as on one.
- `node qa/check-modal-layout.mjs <fixture.json> <Playwright entry>` against `python qa/local.py --lightweight-game`, at 375 and 1440 pixels: no button in the list lies on another, Escape closes it and gives the keyboard back to the button that opened it. This check still waited for two sentences of October; it waits for today's now.
- The checks for a guest who comes back, the first edit, the card after a change and the shared page.
- The list at 1280, 844, 375 and 320 pixels: every picture loads, nothing scrolls sideways, every button is at least 44 pixels, a press on a picture opens that world.
- A reviewer who had not written it found nothing wrong in the list itself: names with HTML, quotes, Hebrew and emoji, long words, strange page numbers, invented picture addresses, two taps at once, the keyboard. A picture that did not load showed the browser's broken frame and the focus frame of the first picture was cut off; both are repaired.

Not tried: a real phone.

## January 1, 2027: pictures alone did not help, now it says what you do there

| | People on the home page | Opened the list | Started a game from it |
|---|---|---|---|
| Names only, December 22 to 28 | 201 | 41 | 22 of 43 (two came by another page) |
| of these December 25, 15:00 to December 29, 05:57 | 140 | 24 | 9 |
| With pictures, December 29, 06:00 to January 1, 14:05 | 344 | 64 | 14 |

All times UTC. The numbers are small and the visitors are different ones (ChatGPT sends half of them now), so this does not prove that the pictures do harm, but they brought no gain. What people had started before were mostly names that promise another place ("Enchanted Forest" four times out of nine), while three of our first four pictures showed the city they had just come from. And nothing said what one does in a world.

- The button above the city says "15 more games", before it was "Open World". A test counts the worlds. Above a changed game it still shows that game's name.
- Under "Game Store" stands "All free. Pick one and it starts."
- Each of our worlds has one short line in place of its maker and date: "Fly over the city and breathe fire". It is the line `short:` in the world's file, at most 34 characters, so it takes two lines on a phone. Without it the world does not load. A game that a visitor published keeps its maker and its date.
- A star shows its number from the first star on. "0" under every new world read as if nobody liked it. A screen reader hears whose star it is, how many there are and whether it is set.
- The first four look like four different places: the city from above with a dragon, a castle at night, snow, the moon. The order of `/worlds` is the same.

![The list on a phone](games-list/list-375.png)

`PLAYWRIGHT_MODULE=<Playwright entry> node qa/check-games-list.mjs <address>` against `python qa/local.py --lightweight-game` measures all of it at 320, 375, 812 x 375, 768 and 1280 pixels, and gives a star and takes it back with a test account.

## Seen on the way: our buttons over the game

In the editor the button with the game's name lies over the clock of a changed game, and the full screen button over two of its hearts. A first repair moved the game's own texts below the buttons. The same reviewer broke it twice, because an AI writes these texts and any arrangement comes: a hidden "GAME OVER" was pulled into the picture, a clock landed on a health bar, and one line in the wrong place carried all messages away. It was taken out again.

Now the game is left alone. In a changed game the three buttons, and the small one for a free edit or for sharing, stand in a bar of 52 pixels above the game, as on a shared page, and the game fills everything below it. Nothing of ours can cover anything then, whatever the game writes and wherever. The city itself, which leaves room for the buttons, keeps the whole screen. `node qa/check-buttons-above.mjs <address> <Playwright entry>` against `python qa/local.py` measures it at seven sizes, with every text of the small button and beside the open editor.

The reviewer found two faults of the bar, both repaired: with the open editor in a window of 601 to 745 pixels the game's name lay on the small button, and the small button's text was cut off ("Editing your ga..." without its clock). In the bar it now says two or three words: "Try an edit", "Editing 0:42", "Share version", "Try again". The check fails when one of the repairs is taken out.
