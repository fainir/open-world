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

## Slips around the code: since December 30, 2026 the wish comes true all the same

On December 29 18 visitors sent their first wish. 10 got a game that a browser can read, 3 a game that stays black, 5 nothing; five of the 18 left without any working game. Of the 7 answers refused that day, 5 were refused because of the lines around the code. Whether the code itself fitted, nobody can know, because refused answers are not kept. The included AI answers without thinking first, and it slips there. What the 168 answers show that were saved until then (counted on the server, read-only, one sign for each kind of line, no word of a wish):

| Slip | Seen | Before | Now |
|---|---|---|---|
| a second `===` in front of the end of a block | 5 | refused | read |
| nothing behind the last block, because the description came first (every second answer now) | cannot be seen in saved answers, 2 refusals of that day fit | refused | read when the code is complete and every quoted line comes back in it |
| the last line is missing in the middle | 3 | read | read, but no longer when a sentence stands there |
| the last line is misspelt: `</>>>SEARCH` three times, `</<SEARCH`, `SEARCH` | 5 | **saved as game code, the game stays black** | read |
| in front of the last line stands the end of something that nobody opened: `</description>`, 51 times `</parameter>` | 2 | **saved as game code, the game stays black** | dropped; with other text on the line the answer is refused |
| later blocks without their first line | 2 | **10 of 11 blocks lost without a word, and 1 of 5** | read; the one with 11 blocks is refused, because its code also closes a script that it never opened |
| two changes in one block, with a `===` where one should have ended and the next one begun: quote, code, quote, code (January 1, 2027) | 1 | refused | read, when the quotes name different places of the game as it was and each change is complete by itself |

`app/backend/answer_blocks.py` gives every line one sign and reads the signs. A slip that leaves one reading is read, everything else is refused as a whole. The log then shows the signs, so the next slip can be learned: `[Edit] refused: its blocks cannot be read: S.=.=.s`.

- Old and new reader over the 168 saved answers: 153 the same, 5 only the new one can read, 10 were saved wrongly before: 9 of them are read right now, 1 is refused.
- Every change since December 24 was made once more with the new reader, 47 of them, and a browser's parser read the results: 7 saved games that stay black are fine now, no other one got worse.
- Six games that four visitors made on December 29 hold such a line. They lose it while they are sent (`without_stray_ends` in `game_response`), the stored file never changes. Of all 172 changes that visitors saved since November this heals 5 and touches none of the 159 that were fine. The other 8 that no browser can read are older and miss more than a line.
- 21,788 made-up answers with one or two random slips: the new reader takes 8,170 as they were meant (the old one 5,740) and saves 1,719 wrongly (the old one 3,574). 1,541 of those hold an unmarked sentence between two lines of code, 168 end early behind a line that looks complete.
- 116 rules of the reader were taken away, one at a time: a test noticed each of them.
- A line that can be no line of a game is never saved: signs alone, `<|endoftext|>`, a heading, the line of a patch, a tag of the answer or of a tool call, a closing tag that nobody opened, a comment that never ends. The whole answer is refused then. An unmarked sentence between two lines of code stays unseen: only a parser of the whole game can find it.
- Two changes in one block, January 1, 2027: the old and the new reader agree on all 191 answers that were saved until then (499 blocks) and on all 349,524 shapes of up to nine lines, except for the one that was refused that day, `S.=.=.=.s`. Two or four rules in a block stay unread: they make no pairs, so nobody knows what they part. An independent reviewer broke the first version twice: Claude can revise a change inside of its block (the same quote again, and both versions in the game declare a name twice), and a title between two lines of signs can stand in a comment of the new code. Both are refused as before.
- A model that thinks first makes none of these slips (5 of 5 answers to our own wishes were clean), so it cannot be used to look for them.

## Checks

- `tests/test_included_ai.py`, `tests/test_focus.py`, `tests/test_first_edit.py`: the answer to the studio, the second try with its hint, the third one refused by the daily limit, a chat that was closed meanwhile, the log without words, the two lines in the city. Parts of the change were taken away one at a time; each time a test failed.
- `qa/check-try-again.mjs`, against `python qa/local.py --lightweight-game --included-beta --network-tries 40`: [320](try-again/editor-320.png), [375](try-again/editor-375.png), [812 x 375](try-again/card-812x375.png) and [1440](try-again/card-1440.png) px, a reload, no try left. The provider in it is a stand-in, no model is called.
- `qa/check-try-again-edges.mjs`, against the same server: somebody else's game, the visitor's own game beside it, a click whose answer nobody sees, a lost connection, other words in the box, an image, an own key, the keyboard, signing in and out through the real dialog, signing in while Claude still works, an account closed in the same tab, a sign-out in another tab, a tab left open for ten minutes.
- The two places in a real browser: new code that uses the world's own names was put at both lines of five worlds. At the title of the LOOP part three of them stay black, at `let introTime=0;` all five run.

To judge the instructions, use answers of the real gateway: it asks the model to answer without thinking first.
