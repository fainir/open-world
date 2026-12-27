# OpenWorld - agent notes

Production work follows the ship and production-ready skills in ~/.agents/skills/ (shared by Codex and
Claude Code). READINESS.md is the definition of done; PRODUCT.md is the spec; GOAL.md is the goal sentence.

- Run / test / deploy: see PRODUCT.md "Stack and hosting".
- Owner-only items: one exact action at a time (owner-actions skill). Third-party reviews are waiting rows.
- Evidence under qa/. Commit and push after each verified flow. Only commit files you changed.

## Working here
- Use qa/local.py with an explicit minimal environment for offline QA; app/run.py loads local .env. The --lightweight-game fixture proves functional account/editor UI only and must never be used as a game or performance pass. (2026-10-29)
- Account restore requires current surviving deleted-accounts.json evidence. Source recovery.py stays stdlib-only because the existing independent mirror copies it outside the app package; update that existing runtime helper with the coordinator rollout, retaining key/config/CLI. (2026-10-29)
- Public base games load directly in their existing opaque iframe response; private versions retain bearer-authenticated fetch/srcdoc and a revision guard so delayed HTML cannot repaint after logout. Verify actual Start/gameplay separately from functional fixtures. (2026-10-29)
- Live analytics QA uses the default Playwright service-worker policy: serviceWorkers:block injects a navigator.serviceWorker read that throws in the existing opaque game iframe. Keep the app sandbox unchanged; actual browser fetch response clones can verify provider bodies when DevTools response.text stalls. (2026-10-30) (2026-10-30)
- Guard browser addInitScript helpers with window === top before reading studio storage; the accepted opaque game iframe intentionally rejects localStorage access. (2026-10-31)
- Exact SEARCH/REPLACE prompts must show the same original source the parser edits; a minified view can produce zero-match anchors. Capture response clones before navigation when QA needs the body, and keep saved-artifact rendering distinct from private production access proof. (2026-10-31)
- Railway HTTP logs keep the path but drop the query string, so attribute requests with a distinct path (one-click ideas post to /api/chat/idea, same handler and generation bucket as /api/chat). Capture a live edit's JSON with route.fetch then route.fulfill; it avoids the navigation response-body race. (2026-11-01)
- Shared games: /shared/<slug> is a first-party bar page around the opaque /game/shared/<slug> frame; QA with qa/check-share-loop.mjs. Headless Chrome has navigator.share but it never settles, so stub it; a public game's start handlers exist only after its module runs (wait for link[rel=manifest] in the frame). CrazyGames upload: python3 release/crazygames/build.py [--sdk]. (2026-11-03)
- A complete game iframe document can still have a failed or pending module. Verify the real base with delayed and failed imports and require a first tap or keyboard activation after the game signals readiness. (2026-11-09)
- Check attachment control geometry with both tiny and short, wide images. The global 44 px control size can be taller than the thumbnail. (2026-12-13)
- Pictures of the game: never emulate device_scale_factor in Playwright. The sandboxed game frame then draws in only 1/scale of the window (a black border that players never see). Use scale 1, or launch Chrome with --force-device-scale-factor, and hide buttons only after the game has started. (2026-12-26)
- The local CI runs only the unit tests, and these miss most mistakes in how the game starts. Before a release that touches quick_start.py, base_game_startup.py or the start of index.html, also run `node qa/check-quick-start.mjs <Playwright entry>` (no server, about 40 s), once for index.html and once for a copy of the city file on the live server. (2026-12-27)
- Ready-made worlds of `/worlds`: one file per world in `app/worlds`, written by `qa/make-world.py` from a world the editor made, plus a 640 x 360 picture `<name>.webp` and a 1200 x 630 one `<name>-card.jpg` for shared links in `app/static/worlds`. At start `add_worlds()` adds or updates them under fixed ids and addresses and touches no other row. They are built from index.html, so after a change there run `tests/test_worlds.py`: a piece that no longer fits its one place fails. (2026-12-27)
- A change to what the game writes on the screen (messages, points, buttons, the help with the keys) also needs `node qa/check-messages.mjs <Playwright entry>` (no server, about one minute): it measures in 21 views whether anything covers anything else.
