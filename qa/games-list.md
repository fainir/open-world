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

`app/backend/editor_buttons.py` adds a few lines to a game that the editor loads (`/game/version/<id>`), and only there. An AI wrote these games after a visitor's wish, so any arrangement may come. The rule is simple for that reason:

- All words that stand still in the strip under the buttons move down by the same distance, and whatever they would then lie on moves along. So things that stood clear of each other stay clear.
- Where something large leaves no room, nothing moves, and it stays as it was before.
- Left alone: what moves by itself (the arrow of the taxi), what waits above the picture until it is needed ("GAME OVER"), a black strip or a shadow without words, and a layer over the whole picture.
- In full screen everything goes back up. On an upright phone the game is turned, so its words move away from the same edge of the screen.
- One CSS rule with `translate` does it. No margin, place or transform of the game changes, so a game that reads its own places and writes them back gets what it had. The stored game never changes.

![The taxi in the editor, before and after](games-list/clock.jpg)

## Checked

- `node qa/check-editor-buttons.mjs <address>` against `python qa/local.py` (the real game, about 90 seconds): the worlds with a clock, hearts, a chest counter and a health bar, on a computer, a phone and an upright phone, with rows, an arrow and a text of the check's own added. The first of the 13 looks goes without the repair, and there the clock is covered. Before that, sixteen small pages with other arrangements: a panel that waits above the picture, a bar over the whole width, a long line below the hearts, a style that is written anew ten times a second, a panel dragged by its own place.
- A reviewer who had not written it broke the first version in seven ways (a hidden "GAME OVER" was pulled into the picture, a bar landed on the line below it, a dragged panel flew away). It was written anew on the rule above, and those cases are in the check now.
- All 13 ready-made worlds on a computer, a phone and an upright phone, 11 seconds each, and with the reviewer's bar, mission line and panel added: nothing lies on anything it was clear of before, and nothing leaves the picture. 600 name tags cost about 5 thousandths of a second, five times a second.
- `tests/test_worlds.py`: the order of the three views, a picture that exists for each of our worlds and none for a stranger's game, the same games on three pages as on one, and the repair only at the address of the editor.
- `node qa/check-modal-layout.mjs <fixture.json> <Playwright entry>` against `python qa/local.py --lightweight-game`, at 375 and 1440 pixels: no button in the list lies on another, Escape closes it and gives the keyboard back to the button that opened it. This check still waited for two sentences of October; it waits for today's now.
- The checks for a guest who comes back, the first edit, the card after a change and the shared page.
- The list at 1280, 844, 375 and 320 pixels: every picture loads, nothing scrolls sideways, every button is at least 44 pixels, a press on a picture opens that world.

Not tried: a real phone.
