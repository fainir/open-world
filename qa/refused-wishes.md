# A wish whose answer could not be used

Now and then Claude's answer cannot be saved: it stops at the limit of 8,000 tokens, or a quote in it does not name exactly one place in the game. Nothing is saved then and the game stays as it was, which is right. What happened next was not.

## What the player met before December 28, 2026

- "The proposed edit did not match uniquely. No game changes were saved. Open Edit Game and choose Check previous edit."
- The studio kept the reference of the refused request together with its words. Sending the same words again was answered "This creation was already attempted. Check saved versions; it will not be charged or sent again", every time, or stopped in the page with "Revise your draft before sending this edit again".
- The next request did not tell the model that its last answer had failed, and the log did not say why.

## What happens now

1. The card and the editor say in plain words that nothing was saved and what the next try does. One button, "Try the same wish again", stands under them while a free try is left, also after a reload. Sending the words with the normal button works as well, and so do other words: while the box holds some, the button is away, so an improved text is never lost.
2. The button is a new try of the visitor: a new reference, the same chat, one of the two free tries of the day. Nothing is ever sent by itself. The old reference stays used up on the server, and an answer that never came (status unknown) is still held until its result is known. The click ends the offer in the stored chat as well, before the answer: a wish that was saved while nobody looked is not offered a second time. The offer is stored with the game it was typed for and with a mark of the person, so it is not made in another game nor to somebody else who signs in on the same browser.
3. The refusal stays in the chat. When the last message of a chat is one, the request ends with a sentence that says what was wrong and what to do: a much smaller version, or one whole line that occurs once for every quote.
4. Every request names two lines where new code always fits, if they occur exactly once in what is shown: `let introTime=0;` for everything new, and the line `// Sky + shadow follow camera` inside `update(dt)` for what happens in every frame, in its own `{ }`. Every name that the game declares at its top stands before the first one, in the city and in all twelve public worlds. The title of the LOOP part a few lines above it is not such a place: two of the worlds declare names behind it, and a change that used them there stopped the whole game. A world with a name behind the first line is told the second one alone. The second one is reached on foot, in every vehicle and in the air; only mini games return earlier.
5. The log says why an answer was refused: `[Edit] refused: block 1 of 2 quotes no single place: 1 lines, 48 signs, found 0 times ..., most like our line '// ══ PARTICLES ══'`. It holds sizes and lines of our own city, never words of a wish or of an answer.

6. A refused wish for somebody else's shared game (`/v/<id>`) goes on in the visitor's own copy, although the page still shows the address of the shared one. Until something is saved there, that chat belongs to this page in this tab alone: the visitor's own game, its versions and its chat stay where they are, and a wish at home still changes the city. The chat of the copy starts with that wish; no line of the game before stands in it. (An independent reviewer lost their own game this way in an earlier state of this change.)
7. What a tab keeps for one person is gone for the next one, whichever way the first one left: signed out here, signed out in another tab, or the account closed. The tab stores a mark of its person, and every page compares it before it shows anything. (In an earlier state the next person saw the refused wish of the one before, and every wish they sent there was answered with "Session not found".) When the visitor's last chat is about another game, the wish starts a new chat with a copy; that used to be a dead end ("Start a new chat to branch another game").
8. The refusal is written into the chat in a thread. A snapshot of all games holds the same lock for seconds, and the server goes on meanwhile. When it cannot be written, the visitor still hears why nothing was saved.
9. A visitor with an own key gets the chat back too, so the hint reaches the next try, which they pay for.

`POST /api/chat/again` is the same handler as `/api/chat` with the same limits, so the request log shows how many people try again.

## Checks

- `tests/test_included_ai.py`, `tests/test_focus.py`, `tests/test_first_edit.py`: the answer to the studio, the second try with its hint, the third one refused by the daily limit, a chat that was closed meanwhile, the log without words, the two lines in the city. Parts of the change were taken away one at a time; each time a test failed.
- `qa/check-try-again.mjs`, against `python qa/local.py --lightweight-game --included-beta --network-tries 40`: [320](try-again/editor-320.png), [375](try-again/editor-375.png), [812 x 375](try-again/card-812x375.png) and [1440](try-again/card-1440.png) px, a reload, no try left. The provider in it is a stand-in, no model is called.
- `qa/check-try-again-edges.mjs`, against the same server: somebody else's game, the visitor's own game beside it, a click whose answer nobody sees, a lost connection, other words in the box, an image, an own key, the keyboard, signing in and out through the real dialog, signing in while Claude still works, an account closed in the same tab, a sign-out in another tab, a tab left open for ten minutes.
- The two places in a real browser: new code that uses the world's own names was put at both lines of five worlds. At the title of the LOOP part three of them stay black, at `let introTime=0;` all five run.

To judge the instructions, use answers of the real gateway: it asks the model to answer without thinking first.
