# The list of games shows pictures, and a world's clock stands clear of the editor's buttons

December 29, 2026. Found while looking at the live site on a computer and at phone size.

## The list

The purple button at the top opens every published game. It was a list of names, the newest first, so the best worlds stood at the end and nothing said what one would play.

- Each game has its picture on top, and a press on the picture plays it, as the button "Play" does. The ready-made worlds bring their picture along (`app/static/worlds/`), five older games have one in `app/static/games/`, and the city shows its own.
- "Our picks" is the first view: the ready-made worlds in the order of `/worlds`, then everybody's games, the newest first. "Recent" and "Top Starred" stand beside it, as before.
- A game that a visitor publishes has no picture, so its card is only shorter. Nothing is made up for it.

![The list on a computer and on a phone](games-list/list.jpg)

## The clock behind the button

The editor lays three buttons over the upper edge of the game: full screen, the list of games, the chat. A changed game writes its clock, its points and its hearts in just these places, because the text for Claude says so, and there they belong when the game is played or shared: there nothing covers them. In the editor "TIME 58 $0 Green circle: 48 m" stood behind the name of the game, and two of five hearts stood behind the full screen button.

`app/backend/editor_buttons.py` adds a few lines to a game that the editor loads (`/game/version/<id>`), and only there. What stands still under the buttons moves below them, what follows close below moves along, and a message that would then lie on a counter makes room. What wanders over the picture, such as the arrow of the taxi, is left alone. In full screen everything goes back up. On an upright phone the game is turned, so its words move away from the same edge of the screen. The stored game never changes.

![The taxi in the editor, before and after](games-list/clock.jpg)

## Checked

- `node qa/check-editor-buttons.mjs <address>` against `python qa/local.py` (the real game, about 90 seconds): the worlds with a clock, hearts, a chest counter and a health bar, on a computer, a phone and an upright phone, with rows, an arrow and a text of the check's own added. The first of the 13 looks goes without the repair, and there the clock is covered.
- `tests/test_worlds.py`: the order of the three views, a picture that exists for each of our worlds and none for a stranger's game, the same games on three pages as on one, and the repair only at the address of the editor.
- `node qa/check-modal-layout.mjs <fixture.json> <Playwright entry>` against `python qa/local.py --lightweight-game`, at 375 and 1440 pixels: no button in the list lies on another, Escape closes it and gives the keyboard back to the button that opened it. This check still waited for two sentences of October; it waits for today's now.
- The checks for a guest who comes back, the first edit, the card after a change and the shared page.
- The list at 1280, 844, 375 and 320 pixels: every picture loads, nothing scrolls sideways, every button is at least 44 pixels, a press on a picture opens that world.

Not tried: a real phone.
