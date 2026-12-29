# A tap on a trackpad fires like a click

December 29, 2026. Found while testing with a real mouse: a click that is shorter than one picture did nothing.

Many people with a laptop tap the trackpad instead of pressing it. The computer then sends the press and the release of the button in the same moment ("essentially zero time between them", a WebKit developer writes in [bug 219670](https://bugs.webkit.org/show_bug.cgi?id=219670)). The game asks once per picture whether the button is down, 60 times a second at best, so it saw nothing: no shot, no throw in a mini game, no fire from the dragon.

Now the release waits until the game has drawn one more picture. A held button works as before, and it ends when it is let go. `index.html` has the new lines, and `app/backend/short_clicks.py` adds them to older games while they are sent: the city on the live server and the worlds that visitors saved. The stored files stay as they are. A game whose author changed these two lines keeps its own.

## Checked

| | five taps | five clicks of 80 ms |
|---|---|---|
| before | 0 shots | 5 shots |
| now | 5 shots | 5 shots |

- `node qa/check-trackpad-tap.mjs <Playwright entry> [game file]` (about 25 seconds, no server), on `index.html` and on a copy of the city on the live server: the table above, two quick presses with the second one held, and the release.
- A finger on SHOOT needs nothing: with taps of 60 ms all ten fired, at 60 pictures a second and at 7.
- `tests/test_short_clicks.py`: every game the site sends has the lines once, the stored file stays, a world with its own line keeps it, no ready-made world puts the old lines back.

Not tried: a real trackpad. The check sends both events in one moment, as the tap does.
