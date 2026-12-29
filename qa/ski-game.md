# The page for "ski game online free", and the ski race world

`/ski-game` answers people who type "ski game online free", "3d ski game online", "ski race game online", "downhill ski browser game" or "alpine ski game online" (Google completes all of them, 2026-12-29). For these words small sites with a single game hold the first places in Google, not the big portals. The page leads to the fifteenth ready-made world, `app/worlds/ski.txt`, and to two others, the snowy city and the stunt plane.

## How the ski race world was made

Nineteen wishes were typed one after the other, as they stand in `app/worlds/ski.txt`. Each answer was tried out before the next wish was typed, so the wishes are what a player missed: the skier stood still in flat snow, the mountain looked empty, the white band of the run hung in the air like a roof, a ski jump threw the skier 40 metres up, somebody who hit a tree slid around it forever, at the finish there was no time to read the result, and nobody could ski on into the city without being sent up again.

Three first tries were thrown away before that. The words were too short ("i want to ski down the big snow mountain ..."): once the slope was very short, once the skier rode on rails and could not leave the gates, once the skis slid backwards. The first wish that is kept says what the skis do when nobody presses a key.

Claude Haiku wrote the answers, the model family the studio uses, with the studio's own instructions and with the game's code as the studio sends it. It ran as a helper on our own computer, so no visitor's allowance and no provider call of the site was used. One difference: the helper could think before it answered, the studio's model answers at once.

## A tester who had never seen it

The tester was an AI agent with a computer and a phone-sized screen, twice on 2026-12-29.

- After ten wishes: "No second run, and I would not send it to a friend." The skis rode through the gates by themselves, braking to look around put the skier back on the run, the phone said "press E", the camera sat in the trees, and the clock stood still while the skis were off. Wishes eleven to fourteen are the answers.
- After fourteen: "Second run: yes, one, to beat my time. Send to a friend: still no." The finish was one line of text and off it went again, and the points of the first run stayed in the second. Wishes fifteen to seventeen are the answers: the skis brake, a card shows the result, and a new run starts with 0 points.
- A third reader, a judge who compared this page with the game's code, found that crossing the line of the red ring anywhere sent the skier up again. Wish eighteen: only the ring itself does. Then the judge saw that the skis no longer braked for somebody who came through the arch at its side: wish nineteen.
- Left as it is: speed, time and gates are not shown on foot while the clock goes on, and from the helicopter one sees a lot of sky, as in the city itself.

## What was ridden on 2026-12-29

The game's own keys, in the game's own program without a picture, so that a slow computer changes nothing. The run is 2,969 m long on the snow, from 831 m down to the arch at 80 m above the sea, with 34 gates and six ski jumps (`skiGates`, `SKI_JUMPS`). The highest peak of the world is 839 m.

| Rider | Clock | Gates | With 3 s for each missed gate |
|---|---|---|---|
| Steers well, crouched all the way (W) | 88.07 s | 32 of 34 | 94.07 s |
| Steers well, upright | 185.85 s | 30 of 34 | 197.85 s |
| Only holds W | 98.47 s | 12 of 34 | 164.47 s |
| Presses nothing | 193.50 s | 12 of 34 | 259.50 s |

- Upright the skis reach 80 km/h, crouched 130. The longest flight is 276 m, over the last jump, crouched.
- A trick pressed in each flight more than two metres above the snow counted in 14 of 15 flights (once the next one came before the first was over).
- At the finish, with W still held, the skis stood still after about five seconds, 11 m in front of the red ring, and the card stayed. The space bar brought the skier back to the top with 0 points, and so did riding through the ring itself. A second run gave the same result.
- After the finish, W held again: a touch to the right goes through the ring and up to the top, straight on passes 9 m beside its middle and ends at the houses at the edge of the city, 15 m above the sea. Four metres beside the middle the ring still takes you up, six metres beside it you ski on; the ring is 14 m wide and stands so low that it is about 10 m wide at the height of the snow.
- Who turns away at the finish, up to 30 m to the side, is braked too, and the card stays.
- 24 riders who steer at random for a minute, off the run too: nobody stood still for more than five seconds.
- The card fits on 1280 x 800, on an upright phone and on a phone on its side, and leaves the JUMP button free.

## Other facts on the page

- The race starts with 3, 2, 1, GO, and the next gate glows orange. A trick in the air gives 200 points. Who hits a tree goes on slowly around it for a second and a half; who makes less than 20 m in five seconds, or stands still for three, is back on the run at the last gate.
- From the start the helicopter was flown to the next peak, 745 m high and 390 m away, in 15 seconds, with the game's keys, and the player got out on the snow there.
- The other two worlds: 43 rings (`app/worlds/plane.txt`), three snowmen who throw snowballs (`app/worlds/winter.txt`). The last jump goes over the forest beside the run.
- 25 vehicles stand in the game's list (`VDEFS`). On the run snowboard, skis, snowmobile, helicopter and car were taken from it: the ski race takes its own skis off, each one drives, and after getting out one stands on the snow.
- The game has no sound, no other racers and no picture or 3D model files: trees, people and houses are shapes that the code draws. 3,787 fir trees stand beside the run.
- The best time is kept in the player's browser: a shared world runs in a closed frame without storage of its own, and the page around it keeps what the world saves (`app/backend/kept_notes.py`, checked in `qa/kept-notes.md`). Safari throws such things away after a week without a visit.
- Both wishes that the page suggests were typed into a copy of the finished world and answered by the same helper: "make it night" and "let it snow". The race was ridden to the end in both, with the same time as before.
- Two free changes in 24 hours, without an account: `ACTOR_LIMIT` in `app/backend/included_ai.py`; at most four from one network (`IP_LIMIT`), and the money for all visitors together is limited too.
- No adverts: the game and the pages load none. The source is public at https://github.com/fainir/open-world.
- The list of 14 ski games stands on snowboardia.com, which is ours too; the page says so. Its facts are in that game's own repository.
- Everything on this page was tried on a Mac in Chrome, the touches at 844 x 390 pixels.
