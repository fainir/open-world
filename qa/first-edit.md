# First AI edit in one click - November 1, 2026 (growth experiment X4)

Baseline from Railway request logs over 7 days: 420 human visitors, 180 engaged, 31 game loads, 2 AI edits (POST /api/chat), 2 shares.

## What blocked first edits

Seen as a fresh visitor on the live site in headless system Chrome at 375 (touch) and 1440:

- Phone: the game shows only a pencil icon. Nothing says the game can be changed with words, and the free allowance is invisible until the editor opens. The editor then covers the whole game (game width 0).
- Desktop: the editor opens by itself, but its three example prompts sit below the fold of a 130px message area under the creation-mode select and key button, so a visitor never sees them. The examples were also large features (day/night cycle, minimap) that a text patch edit is unlikely to land.
- The allowance reads "2 included attempts left in the rolling 24-hour allowance", which is accurate but not plain.

## What changed

- A card over the game for new visitors (no editing session yet, included mode, edits available): "Change this game with words", three one-click ideas (Make it snow, Turn the sky purple, Add a dragon), Write your own, and the plain count "2 free AI edits left" with "Each try counts, even if it fails, and comes back 24 hours after you use it."
- An idea fills and submits the normal edit box, so the existing included allowance, request reference, limits and checks apply unchanged. Caps and funding are unchanged.
- While it runs the card shows a progress bar, stage text and an elapsed clock; on failure it shows the server's reason and keeps the ideas; with none left it says so and when they come back.
- After success the private version opens with "Your version is ready" and a Share your version button (existing share link and modal) plus Try another idea.
- The card folds into a small count button when hidden or when the game takes focus on desktop. The editor's own example list now uses the same ideas.
- One-click ideas post to `/api/chat/idea`, the same handler as `/api/chat` with the same generation rate bucket, so request logs can tell them apart. Railway HTTP logs drop query strings, so a path was needed.

## Evidence

- [Source checks](first-edit/tests.log): 73 unittest cases (67 before, 6 new in tests/test_first_edit.py) and 8 analytics node cases pass; pip check, compile and overlay script syntax pass.
- [Browser check](first-edit/browser.log) with `qa/check-first-edit.mjs` against `qa/local.py --lightweight-game --included-beta` (synthetic provider, no model call): 375 and 1440 screenshots of [ideas](first-edit/ideas-375.png), [progress](first-edit/working-375.png), [ready](first-edit/ready-1440.png), [shared](first-edit/shared-375.png), [failed](first-edit/failed-375.png), [none left](first-edit/none-left-375.png) and [folded](first-edit/collapsed-375.png). The lightweight fixture proves the studio UI only, not gameplay.

## Live release

PR #15 squash-merged as 625a53d after hosted CI passed. Before deploying, live 817ca527 served exactly main (home shell, analytics, comparison, terms and privacy byte-equal). Existing-service deployment `97ea2a97-6a18-46c0-bc00-288ec0c5d652` is SUCCESS; `/healthz` ok and the live home equals the merged main build.

- [Read-only live check](first-edit/live.log) (`qa/check-first-edit-live.mjs`, never clicks an idea): fresh visitors see the card over the real game with "2 free AI edits left" at [375](first-edit/live-ideas-375.png) and [1440](first-edit/live-ideas-1440.png), inside the viewport, 44px targets, no overflow or page errors; at 1440 it [folds into the count button](first-edit/live-playing-1440.png) once the game takes focus.
- [One real included edit](first-edit/live-real-edit.log) at 375 through the "Turn the sky purple" idea: `POST /api/chat/idea` returned 200 in 15.3 s with version 2 and 1 edit left. The card showed [progress](first-edit/live-working-375.png), then the private version opened with a purple sky and the [share prompt](first-edit/live-ready-375.png). The owner's guest proof reads it; anonymous `/game/version/<id>` and `/api/versions/info/<id>` return 404 and it is not in the store. Share was not clicked. The app shows no cost; the earlier comparable guest edit settled at $0.201129.
- One extra synthetic `POST /api/chat/idea` with an empty body (422) at 12:25 UTC proved the route; exclude it from the weekly read along with the real edit at 12:28 UTC.

## Weekly read

Count AI edit attempts as `POST /api/chat` (typed in the editor) plus `POST /api/chat/idea` (one-click idea) plus `POST /api/chat/again` (the same wish after an answer that could not be used, since December 28); status 200 is a completed edit, and a saved version is followed by `GET /v/<id>`. Shares are `POST /api/versions/share`; shared plays are `GET /shared/<slug>`.

## December 26, 2026: a first edit could open a black screen

Seen with three real edits as a fresh visitor on the live site at 1270 px:

1. "Add a dragon" worked in 16 seconds, but the dragon was 18 units long and circled 230 units above the city centre. The game starts at the city's edge and looks along it, so the dragon was out of view.
2. A typed wish for a dragon that flies with the player was saved, the card said "Your version is ready", and the world stayed black with `Uncaught SyntaxError: Unexpected token '<<'`. The answer held two edit blocks and the first one had no closing line. The reader ran on to the end of the second block and saved its marks as game code.

What changed:

- A block that is not closed ends where the next block, the description or the suggestions start. The answer that broke the world now reads as two blocks.
- An answer with a block that still cannot be read, or with marks left inside a replacement, is refused with "The proposed edit was not complete. No game changes were saved."
- The instructions to Claude say to close every block before the next one starts.
- "Add a dragon" now asks for a dragon that flies beside the player from the first second.
- With the editor open, the title bar with the version's description sits over the game only. Measured at 1440, 1270, 700 and 375 px: it no longer covers the "Edit Game" heading, and long titles end with dots.

Checks: the three new tests fail with the old reader and pass with the new one. `qa/check-first-edit.mjs` passes at 320, 375 and 1440 px.

After the release (`9cf358e`), one real click on "Add a dragon" on the live site as a new visitor, 19:41 UTC: the new version opened 15 seconds later without edit marks and without errors. The dragon can be seen from the first second, still small against the slope, and from second 2 it flies ahead of the player on the left ([picture at second 4](first-edit-dragon.jpg)).

Leave our own four edits of that day (19:05, 19:13, 19:21 and 19:41 UTC) out of the weekly read. The one of 19:13 is the dragon in the README's film.

## December 27, 2026: a pasted game design got "Request failed"

People paste whole game designs into the edit box. A text over 8,000 characters was refused by the server and the page only said "Request failed", so nobody could know that the length was the reason.

What changed:

- The page counts while the text is still in the box. Over the limit it says how long the text is, how much one edit can read and what to do, and sends nothing ([375](first-edit/too-long-375.png), [1440](first-edit/too-long-1440.png)).
- One edit reads up to 16,000 characters. That is no more text than before: every wish used to be sent to Claude twice, once as history and once with the game, and now goes out once.
- Later the same day an edit began to read only [the parts of the game it needs](focused-edits.md). One edit now reads up to 40,000 characters, and the next point is history.
- The 768 KiB limit of a request stays. On today's game it leaves 19,057 bytes for a first wish. A changed world leaves less, so earlier messages drop out first, the oldest before the others. When the wish itself still does not fit, the answer says about how many characters to cut, and no try is used up.
- The conversation Claude gets always starts with the visitor's own words. From the fourth edit in one chat on it used to start with an answer.

Checks: six of the new tests fail with the old code. One of them sends the longest wish beside the real `index.html`, so it fails when the game has grown too large for it. `qa/check-first-edit.mjs` passes at 320, 375 and 1440 px.

## December 28, 2026: the finished change did not say what it was

Claude ends every change with a short text: what is new, where it stands and which keys use it. Nobody could read it. The chat in the editor was 32 px high after a change, on every screen, because the rows above it, the next ideas and the links below had taken the room. The card over the game said "Your version is ready" and nothing about the version. Its button "Try another idea" offered snow, a purple sky and a dragon, although Claude had just named three ideas for this very world.

What changed:

- The card says what Claude built and how to play it ([375](after-change/card-375.png), [on its side](after-change/card-812.png), [1440](after-change/card-1440.png)).
- "Try another idea" offers Claude's three ideas for this world. They are stored with the version they were made for: an older version, the plain city and a remix of somebody else's game start with the general ones.
- The chat is at least 200 px high and shows the newest answer. In a window that is too low for everything the edit box stays in sight ([1280 x 720](after-change/editor-1280.png)).
- The cross that closes the editor stands in the corner where the edit button was, however far the editor is scrolled. On a phone held sideways it used to scroll away. On a phone the editor starts below the buttons in the corners, so nothing of it slides under them.
- The card never grows out of a low window; it scrolls.
- After a refused wish a low window shows the part of the editor with the reason and the button. The larger chat had pushed it out of sight at 320 x 568.

The text about the change stays in the tab's own storage. When somebody signs out or somebody else signs in, it leaves the page at once, together with the ideas and a draft in the box.

Check: `qa/check-after-change.mjs`, against `python qa/local.py --lightweight-game --included-beta --network-tries 40`, at 320 x 568, 375 x 812, 667 x 375, 812 x 375, 1280 x 720 and 1440 x 900. The same steps were also played in WebKit, the engine of Safari on the iPhone, at 375 x 667 and 667 x 375. That showed a card of 440 px beside an editor that leaves 367: it is narrower there now.
