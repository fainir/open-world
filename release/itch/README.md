# OpenWorld on itch.io

Page: https://fainir.itch.io/openworld (free, playable in the page, account `fainir`, game id 5754282). Public since 2026-12-25.
Launch post: https://fainir.itch.io/openworld/devlog/1910500/openworld-a-3d-city-in-your-browser-that-you-can-change-by-typing

The upload is the base game, the same offline build as the [CrazyGames release](../crazygames/README.md), with these differences:

- The start screen and the pause screen link to open-world.gg, where a player can change the game in their own words. The link opens a new tab.
- Browsers that block storage inside another site's frame get a stand-in, so the game still starts there.
- The start and pause menus fit a phone held sideways and a phone held upright.
- Both licences (OpenWorld and Three.js) are in the zip.

## Where visitors come from

| Link | utm_medium | utm_campaign |
|---|---|---|
| Start screen, pause screen | game | start, pause |
| Page description, "Homepage" link | page | description, homepage |
| Launch post | devlog | launch |

All of them carry `utm_source=itch`. Page views and plays are at https://itch.io/dashboard/analytics.

## Update the game

```sh
python3 -B -m release.itch.build /tmp/openworld-itch.zip
python3 -B -m unittest tests.test_itch_release
```

Open https://itch.io/game/edit/5754282, upload the new zip, tick "This file will be played in the browser", remove the old one and save. Then open the page and press Run game once.

Settings to keep: HTML, embedded in the page at 960 x 600, mobile friendly, landscape, fullscreen button on, automatic start off, scrollbars off. The AI question is answered Yes for text and for code.

## What the page may claim

Counted in `index.html` on 2026-12-25: 25 vehicles (`VDEFS`) and 29 mini games and rides (`zones.push` with type `mission`, plus the arcade and the bowling alley). All 29 were entered and left in Chrome without an error. The game has no sound, no picture files and no 3D model files. Its code was written with AI, and the page says so. A visitor of open-world.gg gets two free AI edits in 24 hours without an account (`ACTOR_LIMIT` in `app/backend/included_ai.py`).

## Checked on 2026-12-25

The unzipped build ran in a sandboxed frame on another page with storage blocked, at 960 x 600, 780 x 360 and 375 x 667: it started, paused and opened the start link in a new tab, with no errors and no request to any other site. On itch.io itself it was started and paused inside the page on a computer. It was not tried there on a real phone.
