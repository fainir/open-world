# OpenWorld on itch.io

Page: https://fainir.itch.io/openworld (free, playable in the page, account `fainir`, game id 5754282). Public since 2026-12-25.
Launch post: https://fainir.itch.io/openworld/devlog/1910500/openworld-a-3d-city-in-your-browser-that-you-can-change-by-typing

The upload opens with a page to choose from: the city, and every world of [app/worlds](../../app/worlds) that open-world.gg/worlds shows too. Each of them is the same offline build as the [CrazyGames release](../crazygames/README.md), with these differences:

- The start screen and the pause screen lead back to all worlds, and to open-world.gg, where a player can change this very world in their own words. That link opens a new tab.
- Browsers that block storage inside another site's frame get a stand-in, so the game still starts there.
- The start and pause menus fit a phone held sideways and a phone held upright.
- Both licences (OpenWorld and Three.js) are in the zip.

The page is [menu.html](menu.html); the build puts the worlds into it. A new world appears here with the next build.

## Where visitors come from

| Link | utm_medium | utm_campaign |
|---|---|---|
| Page to choose a world, start screen, pause screen | game | menu, start, pause |
| Page description, "Homepage" link | page | description, homepage |
| Launch post | devlog | launch |

All of them carry `utm_source=itch`. Page views and plays are at https://itch.io/dashboard/analytics.

## Update the game

```sh
.venv-ci/bin/python -B -m release.itch.build /tmp/openworld-itch.zip
.venv-ci/bin/python -B -m unittest tests.test_itch_release
node qa/check-itch.mjs <Playwright entry> <folder of the unpacked zip> [evidence folder]
```

Any Python with this repo's requirements will do. The last line chooses, starts, pauses and leaves every world, and waits for its first hint, in a frame of another site with storage blocked, at 960 x 600, 780 x 360 and 375 x 667.

Open https://itch.io/game/edit/5754282, upload the new zip, tick "This file will be played in the browser", remove the old one and save. Then open the page and press Run game once.

Settings to keep: HTML, embedded in the page at 960 x 600, mobile friendly, landscape, fullscreen button on, automatic start off, scrollbars off. The AI question is answered Yes for text and for code.

## What the page may claim

Counted in `index.html` on 2026-12-25: 25 vehicles (`VDEFS`) and 29 mini games and rides (`zones.push` with type `mission`, plus the arcade and the bowling alley). All 29 were entered and left in Chrome without an error. The city has no sound, no picture files and no 3D model files; of the twelve worlds only the dinosaurs roar, and that is made in code. The pictures in the zip are screenshots for the page to choose from. The worlds were made on 2026-12-27 by typing the sentences on open-world.gg/worlds; a script and an independent player played each of them to its end. The code was written with AI, and the page says so. A visitor of open-world.gg gets two free AI edits in 24 hours without an account (`ACTOR_LIMIT` in `app/backend/included_ai.py`).

## Checked on 2026-12-25

The unzipped build ran in a sandboxed frame on another page with storage blocked, at 960 x 600, 780 x 360 and 375 x 667: it started, paused and opened the start link in a new tab, with no errors and no request to any other site. On itch.io itself it was started and paused inside the page on a computer. It was not tried there on a real phone.
