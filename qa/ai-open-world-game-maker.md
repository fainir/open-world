# The page for "AI open world game maker"

`/ai-open-world-game-maker` answers people who want to make an open world with AI. Google completes "ai open world game" to "generator" and "maker", often with "free" or "no download". Until now nothing on this site answered that search.

## What the page does

A wish typed there, or one of five ideas, goes into the studio through this tab's storage (`ow_wish`), never through an address. The studio (`startWaitingWish` in `overlay.html`) takes it out of the storage first and then sends it through the normal edit box, so the same allowance, length limit and checks apply and a reload does not send it again. It starts from the base world, also for somebody who already has a version. With no free try left, with a text that is too long, or with the visitor's own key selected, the text waits in the editor and nothing is sent.

When no wish can come true right now, the page says so on top of the form, before anybody types, with a link to the ready-made worlds: "The free tries are used up for now, yours or those of your internet connection. The next one comes back in 23 hours." or "The free AI is paused right now, so a new world may not get made." (since 2026-12-30). It looks again when the visitor comes back to the tab, and says nothing to somebody who uses an own key. Paused means: the shared AI refused a wish before it asked the model, and nobody got an answer since. One such refusal counts for ten minutes, because requests that still run can hold the last money for a moment; one that repeats it later counts for six hours. A wish sent all the same is a real try, so the first one that is answered ends the notice for everybody. Before, on December 29, 15 of 16 visitors of this page sent a wish, and one of them pressed the button 36 more times after the two free tries were used up, because no page said when the next one comes back.

Somebody who already has a world in this browser sees "You already have a world in this browser. Open it to add to it." The home page opens that last world. After a second wish from this page the studio only remembers the new one, and the page says so. An older world keeps its address: opened there, a new change goes on in that world's own chat. Before, the server refused it with "Start a new chat to branch another game" (`test_an_older_world_goes_on_in_its_own_chat_and_a_foreign_one_does_not`; walked through in a browser with two worlds from this page and a third change on the first one).

"Usually ready in less than a minute": the included edits of the 30 days before took 3 to 33 seconds each at the AI provider.

Checks: `tests/test_public_pages.py` (`WorldMaker`) and `qa/check-world-maker.mjs` against `qa/local.py --lightweight-game --included-beta` at 320, 375 and 1280 px ([phone](ai-open-world-game-maker/page-375.jpg), [computer](ai-open-world-game-maker/page-1280.jpg), [while Claude works](ai-open-world-game-maker/working-375.jpg), [no try left](ai-open-world-game-maker/none-left-375.jpg), [no try left, seen before typing](ai-open-world-game-maker/page-none-left-375.jpg), [the free AI paused](ai-open-world-game-maker/page-paused-375.jpg), [a wish sent all the same](ai-open-world-game-maker/paused-375.jpg), [the reason on a phone held sideways](ai-open-world-game-maker/paused-812x375.jpg)). With the real game file and a held answer, the request left at once and the world ran behind the progress card at 1280 and 375 px, without errors.

## The four pictures

| Picture | Wish | Where it was made |
|---|---|---|
| Dragon | "Add a big friendly dragon built from simple shapes, 120 units long, that slowly circles over the city centre at a height of 200, with flapping wings. Make it huge ..." | the live site, 2026-12-26 at 19:13 UTC, a still from the film in the README |
| Night | "make it night with lots of stars and a big moon" | test on 2026-12-27 |
| Character | "quiero que el personaje sea una chica con pelo rosa y vestido morado" | test on 2026-12-27 |
| Snow | "اجعل الثلج يتساقط في كل مكان وتكون الأرض بيضاء" | test on 2026-12-27 |

In that test Claude Haiku 5.5, the model of the included edits, got the request the server writes, and its answer went through the server's own edit code into the real `index.html`. All eight answers of the test opened a running world; seven were saved at once and the eighth, the zombies, after a fix to how a section title is found, which is part of the next release (row X22). In the test the zombies chased the player and died when shot, cars were blue and twice as fast, and lanterns gave sparks that a counter added up. The camera was placed for the pictures; nothing in them was drawn or retouched.

## The other makers, 2026-12-27

Opened in a fresh Chrome on a Mac without signing in. No account was made anywhere.

| Maker | What the create button led to | What is free, in the maker's own words |
|---|---|---|
| [PlayDrop](https://www.playdrop.ai/create/open-world) | "We saved your prompt! Create an account to build your game." Apple, Google or X | "Free credits every day", "A free account gets 10 changes per game. Paying is optional." |
| [Rosebud AI](https://rosebud.ai/ai-game-creator) | "Sign in to Rosebud": Google, Microsoft or email | [Prices](https://rosebud.ai/pricing): "The Free plan starts you with 10,000 credits and no credit card, and in eligible regions those credits refill every week"; "~2,000 credits: Edit your game with Rosie, the default AI"; "Pro and higher plans let you download your project code and export a Windows build you can publish on Steam" |
| [Tesana](https://tesana.com/) | "Welcome to Tesana. Sign up to create and play games": Google, Discord or email | "any account can plan a game with the AI for free. Building it needs a paid plan or credits"; [prices](https://tesana.com/pricing): "Export for web, macOS & Windows" and "Download source code of your original games" from the Pro plan |
| [Gamable](https://www.gamable.dev/open-world-game-maker) | a register page: email, password, date of birth, "Free account. No code. 30 seconds." | [Prices](https://www.gamable.dev/pricing): "Playing is free. The AI builds and changes your games with credits", 500 for $5. Nothing there says whether a new account gets some |
| [Summer Engine](https://www.summerengine.com/ai-open-world-game-maker) | not pressed: a program for the computer ([download](https://www.summerengine.com/download): "Apple-silicon Macs (2020 or newer)", "Windows 10 or newer") | [Prices](https://www.summerengine.com/pricing): "Free App", "$6 in one-time welcome credits for hosted AI"; "export to Windows and macOS for Steam" |

Multiplayer, in their own words: PlayDrop "2 to 4 friends arrive in the same world, each on their own device" and "rooms of up to 8 signed-in players"; Rosebud AI "Multiplayer included. Co-op and PvP without server setup"; Tesana "Hosting, multiplayer & in-game transactions built in"; Summer Engine "Ask for multiplayer and Summer runs a server for every match". Gamable's pages do not mention it. Summer Engine: "Describe the world you want and Summer Engine builds the terrain" and "a real 3D project on your machine".

Rosebud's prices were read again in full for `/rosebud-alternative` on the same day: the free plan has 10,000 credits a week in place of 8,000; every other price and plan line on our page still holds.

Read these pages again by March 27, 2027, or when somebody reports a mistake.

## Read in the weekly numbers

`GET /ai-open-world-game-maker`, then `POST /api/chat` from the same visitor. Judge on January 27, 2027: 30 views in Google in 28 days, and one in five visitors of the page sends a wish.
