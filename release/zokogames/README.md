# OpenWorld City Sandbox for ZokoGames

The Basic Launch candidate is the existing guest game. Players can glide into the city, drive and explore. Desktop players use WASD or the arrow keys and the mouse. On a phone, turn sideways and use the on-screen controls. The portal classifies the audience and reviews the build. The game includes stylized combat. [Submission guide](https://docs.zokogames.com/getting-started/submission-walkthrough).

## Build and check the package

From the repository root, run `python3 -B -m release.zokogames.build /path/to/openworld-zokogames.zip`. The build uses the playable base game, the pinned Three.js files from the existing offline release, and one ZokoGames SDK script. The game reports when play starts, pauses and resumes to the portal. [Gameplay signals](https://docs.zokogames.com/sdk/game).

Unpack the archive and serve it on a loopback HTTP address. Run `node qa/check-zokogames-zip.mjs http://127.0.0.1:PORT /path/to/playwright/index.mjs`. The check plays in a cross-origin frame and intercepts the SDK so coverage includes normal loading, a delayed SDK, and guest play when the SDK is missing.

Use the [landscape](media/cover-landscape-1920x1080.png), [portrait](media/cover-portrait-800x1200.png) and [square](media/cover-square-800x800.png) gameplay covers. Each is a title-free frame from the existing [gameplay recordings](../crazygames/media) four seconds into play. The developer guide lists three covers for submission and two preview videos for Full Launch. [Artwork requirements](https://docs.zokogames.com/requirements/covers).

## Proposed listing

**Open World City Sandbox**

Glide from the mountains into a city you can explore on foot, by bike or behind the wheel. Land near the beach, try a vehicle, or stop at one of the city’s arcade activities. Play in the browser as a guest.

Basic Launch is an ad-free audience test. The developer console requires a studio account and accepted terms for submission. The OpenWorld owner can make that decision after the publisher confirms the proposed placement. [Launch stages](https://docs.zokogames.com/getting-started/launch-stages) · [Developer terms](https://www.zokogames.com/developer-terms).
