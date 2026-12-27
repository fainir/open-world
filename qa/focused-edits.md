# An edit reads the part of the game it needs - December 27, 2026

## Why

Every included edit sent the whole game to Claude: about 400,000 tokens. Above 100,000 tokens Claude Haiku 5.5 costs five times as much per token ([prices](https://platform.claude.com/docs/en/about-claude/pricing)), so one small change cost about 21 cents of the $25 that all visitors share in 30 days. A world also grew with every edit, and after a few of them it no longer fit into one request and could not be changed any more.

## What changed

`app/backend/focus.py` picks what one edit gets to see, at most 155,000 characters with the request and the earlier messages:

- every section title, word for word, so something new can be placed in front of any section;
- the code most changes touch (page, state, sky, light, walking, camera, the frame loop and so on);
- the sections the request is about, found by its words and by what the code calls them ("zombie" also means NPC, alien and damage);
- code that earlier edits added, because "make it bigger" is about that;
- in the room that is left, the helpers most of the game uses. A request in words the list does not know, or in another script, gets those.

A part that is not shown leaves one numbered line with the names it defines. Claude edits this shorter text and the server puts the parts back. An edit that lost, repeated or moved such a line is refused, and nothing is saved. A section title that was quoted with a word more or less still counts when only one title fits.

A wish may now have 40,000 characters (before: 16,000). Unchanged: two tries per person and four per network in 24 hours, the $25, the 8,000 tokens of an answer, the 768 KiB of a request, and edits with an own key.

## Checks

- `tests/test_focus.py` (15 cases) and `tests/test_included_ai.py`: the game comes back exactly, a world far over 768 KiB is edited, long wishes and old messages leave at least 100,000 characters to the game. Each of ten deliberate mistakes in the code made a test fail.
- Past edits stored on the server, counted there without reading a request: every one of them can be put back exactly; 87% of the places they changed are in the new view, and in 98% of the edits at least one is.
- Eight requests written as the server would send them, answered once each by the same model outside production, then applied by the real editor code and opened in Chrome: a dragon, a night with a moon, blue and faster cars, zombies, a girl with pink hair (in Spanish), snow (in Arabic), a game design of 11,616 characters, and "make it twice as big and let it breathe fire" on the dragon's world. All eight were saved, start at 60 frames a second and add no error. One of them needed the title rule above. The zombies walk up to the player and fall when shot; a lantern of the design lights up after one second and gives five sparks.

![Night, snow, the dragon and a lit lantern](focused-edits/four-worlds.jpg)

The answers came from the same model, but not through the shared gateway. The first real edits are read right after the release.
