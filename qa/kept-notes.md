# What a game saves survives a reload

A game runs in a closed frame with an origin of its own, so the browser gives it no storage. Until December 29, 2026 it got an
empty one in memory: a best time, the player's look and every setting were gone after a reload, although the games save them.

## How it works now

- The page around the game keeps one note per game in this browser (`localStorage`, key `ow_kept:` and the game's address):
  `app/static/js/kept.js`, written into the shared page and the studio by `app/backend/kept_notes.py`.
- Every start by the page gets a new frame, and the name of that frame holds the note. A frame keeps its name when the game in it
  starts itself again, in whatever way it does that. Our script reads the name before any code of the game runs and hides it: the
  game finds its `window.name` empty, as before, and may call something of its own `name` or `parent`.
- The game tells the page each change at once. The page takes it only from the frame it shows, only for the game it started in it,
  and only as pairs of words. It writes four times a second at most, and once more when the player leaves.
- Only what changed is sent and saved, so two tabs with the same game do not undo each other.
- One game may keep 50,000 characters in 100 things, all games together a million. What does not fit is left out and the rest
  stays; the games not played for the longest time go first.
- `ow_build` is never kept: the base game marks its own file with it and loads again when it differs.
- What a game saved may be the reason why it breaks. When two starts in a row break with the same error within ten seconds, the next
  one is a clean one, so reloading still repairs a game. An error that also came when nothing was saved never counts, and neither do a
  refused pointer lock, a graphics card that refuses, a request that failed, a notice about sizes or a script that did not load. A start
  without an error, or a minute after which somebody still plays, forgets the last one.
- A game whose saves always break it (code that reads a save has never run before, because there was none) needs that clean start again
  and again. At the second one without a good start in between nothing is kept for it any more, so after four broken starts at the most it
  always runs, as it did before.
- A version changed by a wish has an address of its own and starts with an empty note.
- Whoever signs out leaves nothing of the private versions behind, also when one still runs in a second tab. Shared games and the base
  game keep their note.
- Nothing is sent to the server. `sessionStorage` still ends with the page.

## Checks

- `node qa/check-kept-rules.mjs`: the rules about broken starts with a clock that can be turned, in a few seconds and without a
  browser. Sixty made-up players with a tap that throws keep their best time in all 720 later visits; before these rules 41 of 694
  lost it.
- `node qa/check-kept-notes.mjs <fixture.json> <playwright>` against `python qa/local.py --lightweight-game`, at 375 and 1440 px:
  reload, new tab, four ways in which a game starts itself again, removing, another game, a game that writes for another one or
  opens it in its own frame, fifteen malformed or oversized messages, a message from outside the frame, signing in and out on the
  home page and in a second tab, a private version, a hostile version that pretends to be the base game while its player signs out.
  At 1280 px: too much, odd signs, starts that break, errors that must not count, leaving right after a best time, two tabs, a million
  characters, a browser that keeps nothing. Its five parts (`phone`, `computer`, `breaks`, `errors`, `off`, as a last word) have a
  visitor of their own each and can run at the same time.
- 58 deliberately broken copies, one rule missing in each: every one is noticed by one of the two checks.
- WebKit (Safari's engine): the restarts and a reload on the shared page, two starts with the same error and the clean one after them,
  signing in and out on the home page, a private version with a restart and a reload.
- `tests/test_kept_notes.py`: the shared page allows exactly the one script it carries, and every game gets its note before its own code.

## Limits

- Safari throws away what a site keeps when nobody visits it for seven days.
- Firefox is not on this machine. Nothing here depends on an address after `#`, on which browsers differ, but it is untested there.
- A ready-made world keeps its address when its file changes. Whoever changes a track gives its best time a new name in the file.
- A game may save 100 things of 16,384 characters each, as before, but now all its visits count together. A list that only grows
  reaches this one day, and the game gets the same kind of error as from a full storage.
- A harmless error costs a best time when it comes in two visits in a row that both end within a minute, and never came while nothing
  was saved. Safari hides the texts of errors in a closed frame, so all of them count as the same one there.
- Three kinds of bad saves are not repaired by reloading: one that breaks the game only after ten seconds; one that comes in the first ten
  seconds of the very first visit and throws the same error already then; and in Safari any, when the first visit had some harmless error.
- What a game saves only in the moment in which the page closes can be lost.
