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

## Seen on the way: our buttons over the game

In the editor the button with the game's name lies over the clock of a changed game, and the full screen button over two of its hearts. A first repair moved the game's own texts below the buttons. The same reviewer broke it twice, because an AI writes these texts and any arrangement comes: a hidden "GAME OVER" was pulled into the picture, a clock landed on a health bar, and one line in the wrong place carried all messages away. It was taken out again.

Now the game is left alone. In a changed game the three buttons, and the small one for a free edit or for sharing, stand in a bar of 52 pixels above the game, as on a shared page, and the game fills everything below it. Nothing of ours can cover anything then, whatever the game writes and wherever. The city itself, which leaves room for the buttons, keeps the whole screen. `node qa/check-buttons-above.mjs <address> <Playwright entry>` against `python qa/local.py` measures it at seven sizes, with every text of the small button and beside the open editor.

The reviewer found two faults of the bar, both repaired: with the open editor in a window of 601 to 745 pixels the game's name lay on the small button, and the small button's text was cut off ("Editing your ga..." without its clock). In the bar it now says two or three words: "Try an edit", "Editing 0:42", "Share version", "Try again". The check fails when one of the repairs is taken out.
