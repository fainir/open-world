# A wish whose answer could not be used

Now and then Claude's answer cannot be saved: it stops at the limit of 8,000 tokens, or a quote in it does not name exactly one place in the game. Nothing is saved then and the game stays as it was, which is right. What happened next was not.

## What the player met before December 28, 2026

- "The proposed edit did not match uniquely. No game changes were saved. Open Edit Game and choose Check previous edit."
- The studio kept the reference of the refused request together with its words. Sending the same words again was answered "This creation was already attempted. Check saved versions; it will not be charged or sent again", every time, or stopped in the page with "Revise your draft before sending this edit again".
- The next request did not tell the model that its last answer had failed, and the log did not say why.

## What happens now

1. The card and the editor say in plain words that nothing was saved and what the next try does. One button, "Try the same wish again", stands under them while a free try is left, also after a reload. Sending the words with the normal button works as well.
2. The button is a new try of the visitor: a new reference, the same chat, one of the two free tries of the day. Nothing is ever sent by itself. The old reference stays used up on the server, and an answer that never came (status unknown) is still held until its result is known.
3. The refusal stays in the chat. When the last message of a chat is one, the request ends with a sentence that says what was wrong and what to do: a much smaller version, or one whole line that occurs once for every quote.
4. Every request names two lines where new code always fits, if they occur exactly once in what is shown: the title of the LOOP part for everything new, and the line `// Sky + shadow follow camera` inside `update(dt)` for what happens in every frame. Everything that the game declares at its top, except the clock of its intro, stands before the first one. The second one is reached on foot, in every vehicle and in the air; only mini games return earlier.
5. The log says why an answer was refused: `[Edit] refused: block 1 of 2 quotes no single place: 1 lines, 48 signs, found 0 times ..., most like our line '// ══ PARTICLES ══'`. It holds sizes and lines of our own city, never words of a wish or of an answer.

`POST /api/chat/again` is the same handler as `/api/chat` with the same limits, so the request log shows how many people try again.

## Checks

- `tests/test_included_ai.py`, `tests/test_focus.py`, `tests/test_first_edit.py`: the answer to the studio, the second try with its hint, the third one refused by the daily limit, a chat that was closed meanwhile, the log without words, the two lines in the city. Nine parts of the change were taken away one at a time; each time a test failed.
- `qa/check-try-again.mjs`, against `python qa/local.py --lightweight-game --included-beta --network-tries 40`: [320](try-again/editor-320.png), [375](try-again/editor-375.png), [812 x 375](try-again/card-812x375.png) and [1440](try-again/card-1440.png) px, a reload, no try left. The provider in it is a stand-in, no model is called.

To judge the instructions, use answers of the real gateway: it asks the model to answer without thinking first.
