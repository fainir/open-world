# What a game saves survives a reload

A game runs in a closed frame with an origin of its own, so the browser gives it no storage. Until December 29, 2026 it got an
empty one in memory: a best time, the player's look and every setting were gone after a reload, although the games save them.

## How it works now

- The page around the game keeps one note per game in this browser (`localStorage`, key `ow_kept:` and the game's address):
  `app/static/js/kept.js`, written into the shared page and the studio by `app/backend/kept_notes.py`.
- The game gets its note when it starts: behind the `#` of its address, which browsers never send to a server, or for a private
  version in a tag in front of its code. Its own script reads it before any code of the game runs.
- The game tells the page each change, twice a second at most. The page takes it only from the frame it shows, only for the game
  it shows, and only as a list of at most 100 pairs of words and 20,000 characters.
- At most 40 games; the ones not played for the longest time go first. When a game saves more than fits, the small things stay.
- `ow_build` is never kept: the base game marks its own file with it and loads again when it differs.
- A game that breaks while it starts gets a clean start the next time, so a reload still repairs it.
- A changed version starts with an empty note: its track or rules may be different, and so is its best time.
- Nothing is sent to the server. `sessionStorage` still ends with the page.

## Checks

- `node qa/check-kept-notes.mjs <fixture.json> <playwright>` against `python qa/local.py --lightweight-game`, at 375 and 1440 px:
  reload, new tab, the game's own restart, removing, another game, a game that writes for another one or opens it in its frame,
  twelve malformed notes, a message from outside the frame, too much, odd signs, a broken start, 45 games, the base game, a
  private version, a browser that keeps nothing.
- Seven deliberately broken copies, one rule missing in each: every one is noticed.
- WebKit (Safari's engine): shared page and private version, reload and own restart, with a note of 17,000 characters.
- `tests/test_kept_notes.py`: the shared page allows exactly the one script it carries, and every game gets its note before its own code.

## Limits

- Safari throws away what a site keeps when nobody visits it for seven days.
- Firefox is not on this machine; what it needs (it opens the frame's last address after a reload) is in the code and untested.
- Two open tabs with the same game: the one that saves last wins.
