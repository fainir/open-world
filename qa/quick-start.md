# The game starts in half the time - December 27, 2026 (X24)

## Why

On a phone the game took long to appear, and until then the screen listed keyboard keys that a phone does not have. Nearly all of that time was spent inside the game file, not in the server or the line.

## What changed

`app/backend/quick_start.py` changes the game while it is sent. The stored file stays as it is. Each step looks for one exact text and is left out when that text does not stand there exactly once.

| Step | Before | Now |
|---|---|---|
| Three.js | asked for after the whole game had arrived; 201 KB | asked for with the first lines; the small file of the same package, 135 KB. Its classes have lost their names, so one line gives them back before the game runs. A game that loads the library in a second place keeps the full file |
| Building the shapes | every copy of a shape first built a new default shape and threw it away | a plain copy that keeps its kind and its size |
| First round of the loop (city only) | drew the whole city while the game was still being set up; nobody saw it | does everything else, but does not draw |
| First picture (city only) | prepared everything in view at once | shows the 600 things that look largest and all big ones; the rest follows within the next 28 pictures |

The first two also work for worlds that people changed: the texts stand in all but a few of the stored ones. The last two are only for the city itself, because a changed world may draw or copy something just once as it starts: a map, a mirror, a still picture behind its title. An independent reviewer built such worlds against the first version of this change, where they lost that picture, and one of them is part of the check now.

The city is known by its whole text: the `index.html` of this repository, or the older build that the live server still has (`KNOWN_CITIES`). An approved suggestion takes the city's place at the same address and may draw a map just once as well, so it is sent like any other changed world. When the live file is replaced by a build that is in neither place, it starts about half a second later until its SHA-256 stands there too; nothing else changes.

While it loads, a phone now shows how to steer, in the words of the play guide, and that it is played sideways. The help has a dark backing, because it also stands over the moving city: contrast at least 9.9 to 1. Computers keep the list of keys.

![Loading on a phone, before and now](quick-start/loading-on-a-phone.jpg)

## Checks

- `qa/check-quick-start.mjs` plays the old and the new start with the same random numbers and the same clock. After 30 steps and after 200 steps every one of about 9,000 things has the same shape, place and look, the camera and the player are in the same place, and the picture is the same to the last pixel, for the city, for a changed world and for one that takes a mirror picture and a map just once, wraps the drawing, paints by class name and asks a copied shape for its size ([picture](quick-start/a-world-somebody-made.jpg)). Five deliberate mistakes in the code were each noticed.
- The city on the live server is an older build than `index.html` (725,574 bytes, SHA-256 `868f570b9b82`). The same check was run on a copy of exactly that file, with the same result: 4.8 seconds before, 2.4 now.
- It also measures the first picture on a phone screen with a processor six times slower than an Apple M1: 4.8 seconds before, 2.4 now. With a slow line as well (4 Mbit/s, 150 ms) it was 5.5 before and 2.8 now; on a computer 1.3 before and 0.8 now (middle one of five). A world that somebody changed: 5.2 before, 3.5 now.
- `qa/check-game-startup.mjs` at 375 and 1440: loading, touch buttons, menus, pause, turning the phone, full screen, the diving contest, the arcade and the shooting gallery. A lost request for Three.js is now repeated by itself; with the source down the Retry button still appears and works.
- `qa/check-private-startup.mjs`: private worlds still load with their owner's key only. A changed world was also opened the way the studio does it, inside its sandboxed frame.
- `tests/test_quick_start.py` (9 cases) and `tests/test_base_startup.py`.

## Live

Since December 27, 2026, 07:39 UTC (`d220780`). The home page that https://open-world.gg sends is letter for letter what this code makes from the build on the server, with every step on. Opened in Chrome at 375 and 1280 px together with a shared world and the maker page: no script error, no failed request, the game plays. Not tested: Safari, Firefox, and real phones.

First picture before and now: ![before](quick-start/first-picture-before.jpg) ![now](quick-start/first-picture-after.jpg)
