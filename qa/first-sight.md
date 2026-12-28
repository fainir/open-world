# A changed game starts right in front of the wish - December 27, 2026

## Why

Claude was never told where the player starts and how big things are. So it built well and put it somewhere: "add a castle" stood 1.5 km behind the player, dinosaurs waited in the forest, and "giant whales" were about 17 units long with their tails. Somebody who typed such a wish and watched the first quarter of a minute saw the same game as before.

A first version of this change kept the start in the air and told Claude which place in that view is free. Measured, that was not good enough: from 100 units up a person is not in the picture for the first six seconds and at most 13 pixels tall until the landing, and a castle is a small spot; the start on the beach faced a house wall; a second thing stood hidden behind the first one. So the start now moves to the wish and not the wish to the start.

## What changed

The instructions to Claude (`first_sight()` in `app/backend/agent.py`) sort a wish into one of three kinds:

1. The wish names a place, or it belongs in water: it is built there and the game starts there on foot (the beach, the edge of the sea, the desert, the middle of the city, or another place on free ground).
2. The wish changes only the whole world, the sound or the screen, or how the player glides, or it brings something that flies along with the player: the game starts in the air as always.
3. Everything else, also what the player looks like, wears or rides: the game starts on foot on a level meadow just outside the city, with the wish in front.

(Since December 28 the answer only names the place and the server moves the player there: see the last part.) They say how far ahead small, big and flat things, houses, whales in the sky, companions and pursuers are, that most of them stand beside the middle because the player covers it, how far to the side a small window shows, that something that moves keeps its whole path in there, where a moon hangs so that it is in the picture, how bright a night is, which way `yaw` and `rgt()` point, how big a person, a car and a house are, and how big "big" and "giant" are at least. A change to something the game has already (all cars blue) puts one of it beside the player. Something tall in the city and something on the mountain are seen from the usual start in the air. A world whose start was moved by an earlier change keeps its start; the text then gives the distances that fit, for a start on foot or for one in the air, and puts the new thing beside the earlier one.

`focus.py` shows an edit what earlier edits built, up to 30,000 characters of it, so that a second thing stands beside the first one and not in it. Older lines that said the opposite ("place it outside the city", "always inside a zone") are changed, and the list of names is the real one (`cam`, `P`, `R`; before it named `camera`, `player` and `renderer`, which the game does not have).

The last part of the text says what makes a wish work when it is played: what attacks can be shot, how a throw flies so that it hits, how wide a fire must be to be seen by its rider, how small a thing to collect or kick may be, that whatever catches the player costs one of five hearts, how far the camera stands from a long ride, where hearts and counters stand, which keys are free, and that everything finished or stuck starts again.

The tip "Flying from the mountains!" is shown only to a player who flies (`app/backend/game_security.py`).

The base game, its start, the limits and the prices stay as they are. The instructions are about 11,600 characters longer than before. A whole request is about 182,000 characters, by our estimate 88,000 to 95,000 tokens and so below the 100,000 at which the price per token goes up; the real count is read from the first real edit.

## Checks

- `qa/check-first-sight.mjs` reads the places, distances, directions and sizes out of the instructions and measures them in the running game, in the smallest usual window (1024 pixels wide, with the chat open beside the game): the start, the flight and the landing; that all five places are free, looked at from above; that from each start on foot people, a house, a castle, whales, companions, a planet and something small that goes in a circle are in the picture from the third to the fourteenth second, that the player covers none of the small ones and leaves more than 60% of a big thing in sight, and that something that chases the player is seen at its start and where it stops; that the player outruns it; that the picture of the sky ends where the text says; that something on the mountain and something 60 units high in the city are in the picture from the start in the air; that a car or a boat beside the player answers to E at once and drives off straight ahead; that level ground is level and a field on it is seen from its edge; that no start draws more than 1.3 times as many things as the usual one; how many people fit, and that they walk away. It passes on `index.html` and on a copy of the older city file that the live server uses. If somebody moves the start or builds on one of these places, it fails. Advice is not measured (what counts as "big", which wish belongs where).
- To see whether that check really measures, 41 statements of an earlier version of the text were changed one at a time, for example "left" to "right" or 30 units to 8. It noticed 37 of them. The other four put nothing out of sight: the free ground on the meadow, on the beach and in the desert reaches farther than the text says, and a small companion 3 units ahead in place of 6 is seen too.
- `tests/test_first_sight.py` (6 cases): the city gets its numbers, a moved start gets the general rules with the distances of its own kind of start, own keys too; every name in the text exists in the game, and so do the lines that the text asks to replace; the tip.
- Wishes, written as the server would send them, were answered by the same model outside production, applied by the real editor code and opened in Chrome without touching a key. The first sixteen were all saved without an error of the game, but five answers were not good enough: a jetpack hung unseen under the glider, a castle after the whales stood 400 units away, a shark swam off after three seconds, a castle in the night stood small 138 units away, and two zombies stood behind the player's head. The text was repaired and the same wish asked again.
- About thirty-five more answers, among them second wishes in the same world, showed what was still missing: a T-rex caught the player after a second, a race track was visible only from below, a night was too dark to see anything, a camera shook too hard, an earth in the sky could be reached, and one world stayed black because the new code borrowed a helper that exists only inside another function. Each of these became a sentence of the text, and the same wish then gave a good picture.
- An independent reader tried to break it: 40 other starts, 59 wishes in 12 worlds. It found that a moon hung above the picture, that a pursuer hid behind the player, that a tower in the city showed only its foot, and that a track larger than its level ground lay under the grass. All of it is in the text now and measured by the check.
- Ten worlds of two wishes each were then played to the end by a script that walks, rides, shoots and throws with the game's own keys. Four of them looked right and did not work: the first gun reaches 180 units and the giant robot stood 241 away, so a minute of shooting did nothing; 14 snowballs of 14 flew over the snowmen; and the fire of a dragon was hidden behind the dragon for the person who rides it. A car that drove over a big ramp on a race track flew up to 290 units high, and the race was won in the air, because the game's own ramps throw harder the bigger they are. Zombies that somebody only wished to be chased by could not be shot either. The cause of the snowballs is the camera: somebody who walks does not see their `pitch`, so a throw along it goes into the ground or over all heads. After the last part of the text was written and the same wishes were asked again, the robot fell after 8 seconds of shooting, 8 throws brought down all three snowmen, the fire is a wide ring around the dragon as long as the button is held, the car jumps 11 units high and drives its three laps on the track, and six zombies fell in 2 seconds and came back. The check measures these sentences too: how high a throw passes where a person stands, how much of a wide and of a thin fire a rider sees, how far a car flies from ramps of three sizes, and how far the first gun reaches.
- Then an independent player, who knew neither the code nor the wishes behind it, tried twelve such worlds for an hour, on a computer and on a phone. My scripts had shown that every promise can be kept; the player found what happens otherwise: zombies caught them and then only stood there, zombies appeared inside the walls of the castle and stayed there, the camera sat inside the dragon, the key for snowballs also switched the full screen, a jet left in the air hung there for good, and four worlds had nothing left to do after ten seconds. The text has a line for each of these now. Eight wishes were asked again and played: hearts go one by one and everything begins again, the dragon is seen from behind and flies through all eight rings, crystals and chests come back at new places, snowballs have a key and a button of their own.
- A second visit of that player in newer versions of the same worlds found two more traps, and both are explained in the text now: in the game's shooting code `dir` is as long as the gun reaches, so a hit test that takes it for a direction of length 1 never hits (a pirate ship could not be sunk), and players or attackers who run after the same thing ended inside each other (16 footballers in one block).
- Known: a small model does not follow every sentence every time. A castle that was asked for after whales in the sky still stood in front of them, three times in a row.

| Wish | What a player sees who does nothing |
|---|---|
| add a castle | a castle with red roofs fills the middle of the picture |
| make it night and add zombies that chase me (asked again) | a night in which people and houses are seen, zombies with glowing eyes on both sides of the player |
| the same world, then: add a castle (asked again) | a castle a little left of the middle, the zombies in front of it on both sides |
| let giant whales swim through the sky | two whales over the sea, seen from the edge of the water |
| the same world, then: add a castle | a castle on a rock in the sea; the whales swim behind it and come out at its side |
| add a boat i can drive | a boat right ahead, "Press E - Boat" |
| add a shark | a shark circles beside the player at the edge of the water |
| add a giant robot | stands above the player on the meadow |
| add a giant robot that destroys the city (asked again) | stands on the meadow a little right of the middle and fires at the city |
| Make it night with lots of stars and a big moon. | the usual start in the air, stars and a big moon over the dark blue city |
| put a castle on the mountain | the usual start in the air, the castle on the slope ahead grows as the player glides toward it |
| add big dinosaurs that walk around and roar | two dinosaurs as high as a house, one on each side |
| the same world, then: let a T-rex chase me and count how long I survive | a T-rex comes from ahead on the right, stops, roars and hunts; a timer counts |
| add a flock of birds (twice) | once a flock ahead in the usual flight for eight seconds, once a flock over the meadow all the time |
| give me a jetpack | a jetpack on the player's back |
| give my character big white wings so i can fly | big white wings on the player's back, the camera a little farther away |
| add a football field with players | begins just ahead, with a goal and players in three colours |
| make all the cars blue and twice as fast | a blue car beside the player, "Press E - Car" |
| add a casino i can go into | a red casino with a lit sign on the meadow |

An earlier round of the same day, with the text before the places in the water and the repairs above, gave this picture (eight seconds after the start):

![Four wishes before and now](first-sight/before-and-now.jpg)

One answer per wish shows the direction, not a rate: Claude writes a little differently each time. What real wishes do from now on is counted in the saved games (place of the new thing against the start of that game), without reading a wish.

## December 28: the first two real edits, and why the server now moves the player

The day this went live, two wishes were typed on the live site as a new visitor. Both were saved, after 10 and 13 seconds, and both worlds still started far from the wish. "add a castle" stood on the meadow, 283 units from the start that the text gives, and the player was in the air 800 units away. The answer even said "The game starts on foot in the meadow", but it did not replace the five lines. "add dinosaurs" was built well, and again no line of the start was changed.

The sample answers above came from the same model, but it thought before it answered. The shared gateway asks it to answer without thinking first. It then knows the place, forgets the second step and gets distances wrong. So the second step is no longer the model's job:

- The answer names the place in its first line: `<start>meadow</start>`, beach, sea, desert, city, air, or `same`. While saving, `app/backend/wish_start.py` puts the lines of that place into `startGame()` and one comment behind them.
- While sending a game with that comment, the server adds a short finder. The ground at these five places is empty in the city, so whatever stands there is somebody's wish. The finder measures it. When the start that the text gives shows at least three quarters of what the best spot shows, nothing moves. Otherwise the player starts at the best spot: all of it in the picture, and close. It also works when the answer named no place or the wrong one.
- Without anything on that ground (night, snow, wings, a flock that flies along) the start stays as it is. A start that somebody wrote in another way is never touched, and neither is any world saved before.
- A later change can choose another place: "let me start at the beach", or a tower in the city after a castle on the meadow. Then the finder looks at that place alone. "Let me start at the beach" needs no code at all: the name of the place is the whole change.

Checked:

- An independent reviewer tried to break the first version and did, mostly with a second change in the same world: a new dragon stood behind the player, because an old castle of forty parts counted more; a beach that the answer had chosen was left for the castle on the meadow; a start that the model wrote itself at the harbor was overwritten; an airship over the meadow pulled the player down onto empty grass; a castle built over the start left the player in its wall; and the line that names the place, written among the code, was saved as code. All of these are repaired: what stands close together now counts as one thing, a place that is chosen later stays, and the line is taken out of the answer before the code is read. Their second look found one more hole, made by these repairs: an answer whose blocks nobody can read was saved with only the start moved, and the player would have read "Added a castle". Such an answer is refused again.
- `qa/check-wish-start.mjs` puts boxes of many sizes where a wish may stand, runs the finder, plays three seconds and looks for them in the picture: 32 cases in a small computer window and on a phone held sideways, among them all of the reviewer's, a castle far away, a chest in the grass, six people, something beside the picture, the wrong place named, and nothing at all; then a wood of 200 trees, one large shape, and shapes that are broken or as large as the world. With any one of five repairs taken out, the check fails.
- The finder takes about 35 ms on a Mac and 130 ms at a quarter of its speed, in a world with 4,400 things.
- The two real worlds of that visitor: the castle fills the middle of the picture, and the dinosaurs stand left and right with the castle behind them.
- 30 worlds that were already good (18 sample answers and the twelve ready-made ones): the finder keeps the start of every one. With the start put back to the usual one, as if the answer had forgotten it, 21 start in front of the wish again. Of the other nine, three belong in the air anyway, five need the named place, because their wish is on the player's back or gets its place only once the game runs, and one moves the player in a way of its own.
- The title screen left open for three minutes, in `index.html` and in the city of the live server, looked at every five seconds: none of the game's own people, cars or animals comes to the five places. Only one of its sharks swims at the sea, and the finder leaves the city's eight sharks out.
- Known and left alone: a crowd that is one group counts as one large thing, so the player starts about 34 units away from it instead of 12; and many loose trees all over the city can put a player who would glide onto the meadow, in front of a few of them.
- `tests/test_wish_start.py`: every place from every start, answers without or with an unknown place, starts of other kinds, the numbers of the text, and that a saved file never holds the finder.

## December 28, evening: the third real edit stood beside the strip

The first castle that a test visitor wished for on the new release was saved after 9 seconds, and its answer named the meadow. But it stood at x=-300, z=1050, and the strip that the text gives for the meadow ends at x=-340. The finder searched that strip only. It saw two of the six small houses around the castle, stood the player in front of those, and the castle was cut off at the left edge of the picture.

A small model does not keep to every number, so the finder is more generous than the text now:

- It searches all the ground that is free: the meadow from the park to the hills (x=-700 to -255, z=780 to 1500), the whole desert north of the city, the beach and the sea down to z=-210. Both cities, `index.html` and the older file on the live server, have the same ground there: the same heights on a grid of 12,513 points, nothing built, and 69 trees, palms and cactuses.
- The player may stand anywhere on it, except in the water (one only wades there), on the ramps beside the meadow and close behind one of the city's trees.
- What stands far off to the side of the usual start no longer counts as seen well, even if three quarters of it are in the picture. Among spots that show the wish equally well and closely, the one with the wish nearest to the middle of the picture wins. Something as small as a house stands a little beside the middle, or the player would hide it.
- Something flat, a field or a pool, is a thin line from 80 units away, although all of it is in the picture. How far off something may be depends on how high it looks, not on how long it is. Without this rule the football field and the race track of /worlds would have started 90 units behind their usual start, the field as a green line on the horizon. The random boxes of the test had not shown it, the comparison of all sample worlds did.
- Nobody starts on the field itself or in the pool: from there one does not see it. The rule that keeps the player out of walls did not help, because a field never reaches the eyes. One of 20 random fields showed it.
- A wide thing is looked at in seven points along each side, not in three. With three, a field of 120 units was judged by its edges and its middle, and a start at its corner looked as good as one before it. Every thing has an equal share of the 300 points of one search, so that a large old castle does not take them from the small new dragon beside it.
- One thing that fills a sixth of the picture before the player already stays as it is.
- Nobody starts in or behind something that stands at another place. With an old castle on the sand and a new ship on the sea the player stood in the courtyard of the castle and looked at its wall.
- Balloons, meteors or flying saucers over the whole land keep the flight: from the air one sees many of them, from the ground hardly one. The finder only knows what hangs over the free ground, because the city has its own things in the sky. Of 40 balloons strewn over the map it saw two, both over the desert, and stood the player under them; there they look larger than from the air, 44 against 26 pixels.
- A small boat straight ahead of the start at sea hid behind the player's own back. One step aside in the water is enough, so the player no longer goes back to the sand for it.
- More than seven things strewn over a whole place leave the player where the answer put them, as long as something is well in view from there. And no search looks at more than 2,500 spots, so that the first click stays quick on a phone.
- The city puts 25 to 41 wooden crates and barrels into its streets at random (`spawnTarget`). In two of a hundred visits one of them stands in the empty block, and the finder took it for the wish: a night with a big moon started on a street, in front of a crate. That was live for some hours on this day. The check failed once in four runs because of it, and only the search for that one failure found it.

Checked:

