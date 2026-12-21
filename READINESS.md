# OpenWorld - Readiness

Every row serves [GOAL.md](GOAL.md) and portfolio PT08. Prior valid evidence root: `/Users/nirfeinstein/Documents/ChatGPT/almost finished projects + marketing/artifacts/production-readiness-2026-10-26` (A). Existing accepted game/provider/recovery tests are not repeated without a changed concern.

Production https://open-world.gg. FastAPI/SQLite/static studio; exact run/test/deploy/recovery commands in [PRODUCT.md](PRODUCT.md) and [OPERATIONS.md](OPERATIONS.md). Current accepted analytics release branch is codex/website-analytics; source and existing-service deployment are accepted below.

| ID | Flow or gate | Status | Evidence / next action |
|---|---|---|---|
| I1 | Opt into the separate Open World Island at /island and keep the original game at / | verified | [Live Chrome checks](qa/island-entry.md) played the original game and opened the island atlas at 375 and 1200 px. [Public route regression](tests/test_public_pages.py) covers the fixed destination. |
| I3 | Visit Hangar Lake Resort or start one private place from the running city | verified on the public game at desktop and phone widths | [Live round trip](qa/island-entry.md) opened the playable resort and private Studio, then mounted a bike in the original city. [Link and destination checks](tests/test_public_pages.py) |
| I4 | Open the existing resort from the coding-agent guide through a measurable guest entry | verified | The compiled ASGI check returned the fixed public resort for GET and HEAD without cookies. Phone rotation and desktop keyboard started the public game. [Growth launch and measurement](https://github.com/fainir/oss-growth/blob/main/COMPANY.md). |
| I2 | Preview private island pieces with the shared Open World text allowance | verified with simulated provider | [Place API regressions](tests/test_island_design.py) cover signed transport, quotas, idempotency, strict geometry and original game preservation. [Production validation](qa/island-entry.md) returned 422 before dispatch. |
| F1 | Open home directly into the city and use keyboard or landscape touch controls. Start and play Sonnet-generated games | verified | [Live homepage and control checks](qa/city-home.md) exercise direct play, loading and Retry at 375 px and 1440 px plus touch at 812 × 375. Generated game evidence is A/openworld-production-browser-playback.json. |
| F2 | Private sessions, versions and chat belong only to their caller | verified | A/openworld-live-canary.json; A/openworld-security-tests.log |
| F3 | Generate a complete edit, retain prior version, reload and explicitly share | verified | A/openworld-sonnet-live-canary.json; A/openworld-production-browser-playback.json |
| F4 | Game sandbox cannot access studio credentials/storage or privileged actions | verified | A/openworld-production-recovery.json; A/openworld-live-canary.json |
| F5 | Recovery recreates matching game/database data and invalidates old sessions | verified | A/openworld-unattended-mirror-status.json; OPERATIONS.md; accepted13 source/ASGI cases |
| F6 | Follow the current activity instructions and use the indicated keys or touch buttons | verified on the public city | [City gameplay guide](qa/city-play-guide.md) covers desktop play and compact and full-size landscape touch controls. |
| A1 | Download the signed-in caller's profile, chats and generated game files | verified | [24 source/ASGI checks and real download](qa/account-acceptance.md); matching profile/chat/version ZIP and actual owned HTML at375/1440; credentials and foreign data excluded |
| A2 | Close an account safely, remove active owned data/files and preserve other users | verified | [24 source/ASGI checks and real closure](qa/account-acceptance.md); password/typed confirmation, DB/file rollback, other-account preservation, crash intent and mandatory old-restore reconciliation; actual busy/error/retry/deletion at375/1440 |
| A3 | Read accurate privacy/storage/provider/retention/contact disclosures | verified | [Compiled public policy/contact](qa/account-acceptance.md), `/privacy` and `/account`; explicit storage/provider/retention/removed-ID/independent-copy limits. Public rollout remains G4 |
| U1 | Sign-in, store, history, key entry, account and contact at375/1440 | verified | [Actual UI](qa/account-acceptance.md):375/1440 sign-in/signup, account/data controls, contact/privacy, empty history/store and key dialog; lightweight game fixture, gameplay unchanged |
| U2 | Modal focus/keyboard,44px controls and loading/error/empty states | verified | [Actual UI](qa/account-acceptance.md):44px controls, connected labels, loading/error retries, forward/backward focus wrapping, Escape/trigger return and no overlapping modal controls; zero page errors |
| U3 | Owner admin suggestions/contacts and role-denied states at375/1440 | verified | [Actual admin acceptance](qa/account-acceptance.md), [log](qa/admin-checks.log): role denial, submitted-only opaque preview, in-page review/cancel, rollback/idempotence, contacts/read retries and safe logout; all44px and no overflow |
| G1 | Main mobile Lighthouse performance/accessibility >=90 | verified | Actual public retained base96/100, warnings[],FCP/LCP1.4s,TBT10ms,CLS0; real city/intro visually reviewed. Local actual source game90/100 retained. [Public report](qa/perf/public-mobile.report.html), [release](qa/public-release.md) |
| G2 | Current changed-source tests and dependency/security checks | verified | [29 source/ASGI checks](qa/account-checks.log), frontend syntax and Python compile pass; dependency versions unchanged from accepted zero-vulnerability audit A/openworld-dependencies-after.json |
| G3 | Truthful deploy/rollback/CI and cost guide | verified | [Current README](README.md) and [operations](OPERATIONS.md): existing service only, no reseeding/new account, scoped limits and deletion-aware restore; hosted CI passes and shared provider-budget review stays separate |
| G4 | Verified public changed release | verified | Existing rollout SUCCESS; exact public HTML/health/access guards, actual375/1440 game/start/vehicle/account/privacy/contact/sign-in and new-format independent snapshot/restore pass. No writes/provider/owner data. [Live release/rollback](qa/public-release.md) |
| G5 | Existing independent mirror uses the deletion-aware helper and current-snapshot drill | verified | Coordinator atomic two-helper update and owned foreground sync succeeded at2026-10-29T17:06:57Z; encryptedCopyVerified/restoreDrillPassed/restoreDrillRanThisCheck true, contract2; key/config/CLI/runtime preserved. [Selected evidence](qa/account-acceptance.md) |
| G6 | Hosted source checks | verified | [Current-main run41426636894](https://github.com/fainir/open-world/actions/runs/41426636894) succeeds on2122b50f. Included allowance renewed and paid overages stay capped at$0. No repeated AI/game/digest test. |

| T1 | Optional public studio analytics, explicit device choice and safe payload/route boundaries | verified | [Source and actual375/1440 acceptance](qa/analytics.md):30 ASGI and8 analytics cases, all three transports intercepted, withdrawal/races and memory lock pass. No real provider receipt is claimed |
| T2 | Existing analytics project configuration and public rollout/receipt | verified | [Actual public release](qa/analytics.md), [live375/1440](qa/analytics-live.log), [exact public config/source/health](qa/analytics-public-http.log). Genuine Google204, Mixpanel200/body1 and cross-origin Betterloop200/bodyok; actual Store action to all3, no pre-consent requests, sanitized context, withdrawal, private account/contact exclusion and GPC pass. Same existing service/data volume; dashboard visibility is not inferred from HTTP proof [December 21 recheck](qa/analytics.md#december-21-provider-recheck) confirmed all three actual provider receipts at 375 and 1440 px with the corrected QA script. |
| T3 | Reach analytics choices from the editor on a short phone | verified | [PR #32](https://github.com/fainir/open-world/pull/32) passed 102 source tests and independent touch and keyboard checks. On the live release at 09:52 Jerusalem on December 14, tracked swipes reached the control at 320 × 568 and 667 × 375. At 1440 × 900, two Escapes closed the dialog and then the editor, with focus restored at both steps. All four widths preserved draft input. The production consent check intercepted both providers after Allow and recorded no application writes. [Release](https://railway.com/project/0715cb1d-44c0-48c3-94e7-bedc0de00ede/service/f913ee3a-6dee-4891-8dd1-80dd849e6681?id=6beca086-54bd-4310-9475-f01b935f1783) · [Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) |

## Contact, email and current costs - October 31

| ID | Flow or gate | Status | Evidence / next action |
|---|---|---|---|
| C1 | New contacts remain durable and notify the operator; failures are visible and bounded | verified | [44 source/ASGI/security/recovery cases](qa/contact-costs/source.log), [real public375/1440 changed screens](qa/contact-costs/public-ui.log) and [exact source/health](qa/contact-costs/release.log) pass. Existing-service f00a3b34 SUCCESS; legacy-safe migration, duplicate/atomic claim/retry/review boundaries tested with mocked transport. Genuine notification proof remains C3. [Handoff](readiness/contact-email-costs.md) |
| C2 | Read accurate Contact, Privacy, Terms and Free / Bring your own key / Paid labels | verified | Free play/account; own Anthropic key billed by provider; no paid OpenWorld plan. No verification/recovery email promise. |
| C3 | Actual new contact notification reaches Gmail with correct reply address | verified | Root's approved real phone submission returned stored/queued at23:39:58Z and Gmail INBOX received it at23:39:59Z on October30 UTC; exact visitor Reply-To preserved. [Handoff](readiness/contact-email-costs.md) and coordinator artifacts/contact-email-costs.md. No worker sends, label manipulation or separate OpenWorld reply is claimed. |

## Limited included Claude beta - October 31

| ID | Flow or gate | Status | Evidence / next action |
|---|---|---|---|
| B1 | Prepare a bounded Claude edit without signup or key, with optional BYOK | verified | [Offline candidate acceptance](qa/claude-beta/acceptance.md): actual375/1440 functional UI, current15 focused cases, guest quotas, stop-waiting/reload/replay, private result and unchanged BYOK. Provider/game doubles are explicit; no genuine model quality or public release claimed. [Track](readiness/claude-beta.md) |
| B2 | Shared money gate, signed caller and honest availability/cost/privacy UI | verified | Coordinator enabled the existing b3dcfa2 service through the accepted signed gateway after global GO; no direct owner-key fallback. Haiku5.5 input768KiB/output8000, actor2/IP4 per rolling24h, $25 rolling30d app cap. New full-wire bound is part of B3 correction. [Track](readiness/claude-beta.md) |
| B3 | Real limited creation quality and exact changed public release | verified | Exact-source fix is live on the existing service; health/source and persistent base match. One genuine Haiku edit completed, two strict unique patches saved a private version, and all original game scripts remain unchanged. Its actual saved HTML passes Start/canvas/sandbox at 375/1440 locally; real public navigation succeeded, but a CDP body race prevented reopening that private URL. The badge partly overlaps the existing studio Edit button, so pixel-perfect layout is not claimed. [Acceptance and scope](qa/claude-beta-anchor-fix.md) |

| B4 | Continue the small free daily allowance after the original November 3 cutoff | verified | [November 1 renewal and public acceptance](qa/allowance-renewal.md). Betterloop PR #14 and OpenWorld PR #13 merged/deployed; independent DB readback confirms December 1 cutoff with unchanged caps/key/profiles. Fresh public guests get 2 included attempts at 375/1440, comparison copy is conditional with no stale end date, and one real guest edit saved a private version for $0.201129. Funding review due before December 1. |
| B5 | Keep included patches compact and help the player recover from a terminal incomplete response | verified | Four public edit 503s matched four gateway 502s with exactly 8,000 output tokens. The [local regressions](tests/test_included_ai.py) verify the matching gateway response, counted allowance, prior version and same-reference guard. Independent 375px touch and 1440px keyboard tests verified the restored draft, revised submission, uncertain and failed lookups, and focus. The [growth ledger](https://github.com/fainir/oss-growth/blob/main/COMPANY.md) records the production readback and usage follow-up. |

## Growth experiments - November 1

| ID | Flow or gate | Status | Evidence / next action |
|---|---|---|---|
| X4 | A new visitor reaches a first AI edit in one click and is asked to share it | verified | [Acceptance](qa/first-edit.md): PR #15 (625a53d) deployed as 97ea2a97 SUCCESS, live equals main. Live 375/1440 card over the real game; one real included edit via "Turn the sky purple" saved private version 2 in 15.3 s with the share prompt and 1 edit left. 73 unittest, 8 node, synthetic 375/1440 states. Weekly read: `POST /api/chat` plus `POST /api/chat/idea`. |
| X10 | Return to play after a shared-budget refusal | verified | [PR #28](https://github.com/fainir/open-world/pull/28) passed 102 tests, independent review and the first-edit browser regression. The live 375, 667 and 1440 px replays each returned to the real game through **Keep playing** and preserved the draft. [Production proof](https://github.com/fainir/oss-growth/blob/00d16bdc/qa/marketing-2026-12-10/openworld-paused-edit-recovery.md#live-recovery). |
| X11 | See the Anthropic API key requirement as soon as an image is attached | verified | [PR #29](https://github.com/fainir/open-world/pull/29) added the notice, and [PR #30](https://github.com/fainir/open-world/pull/30) kept Remove above it for short images. All 102 local tests and independent review passed. Live touch and keyboard verified both tiny and short PNGs, the key dialog and removal. [Production evidence](https://github.com/fainir/oss-growth/blob/04c9a3b7/qa/marketing-2026-12-13/openworld-image-key-handoff.md#live-release). |
| X15 | Direct Google discovery to playable pages and keep the account page accessible by link | verified | [PR #35](https://github.com/fainir/open-world/pull/35) passed all 103 local tests. The exact production account template returned 200 with one noindex tag on all three public account URLs. Both widths returned to the game. Google’s live fetch succeeded and detected the directive. Stored indexing is tracked in the company ledger. [Production evidence](qa/account-search-indexing.md#production-and-google). |

## Share loop and portal - November 3

| ID | Flow or gate | Status | Evidence / next action |
|---|---|---|---|
| X5 | A shared game page says "Made with OpenWorld - make your own", has Remix this and one-tap share; the post-edit share prompt uses the same share | verified | PR #18 squash-merged as 799e077; existing-service deployment f87ceabd-2a4a-4e14-8393-72ec409ea908 SUCCESS, /healthz ok, live equals main byte for byte ([log](qa/share-loop/live-after.log)). [Live 375/1440](qa/share-loop/live.log) on the public game Enchanted Forest: bar, game start/HUD in its frame, share sheet URL, real clipboard copy, manual box, Made with to home, Remix to the editor with a fresh chat and the ideas card; zero writes, zero page/console errors, no AI edit. [Notes](qa/share-loop.md) |
| X6 | CrazyGames readiness: current rules read, honest verdict, base-game upload zip | verified | Go for Basic Launch. [release/crazygames/README.md](release/crazygames/README.md) cites docs.crazygames.com and the 18.08.2025 terms; `build.py` writes a 3-file, 444 KB zip with no editor, link out or open-world.gg call; [zip played offline and with SDK at 375/1440](qa/crazygames/zip.log). |
| X7 | Create the CrazyGames developer account, upload the zip and submit Basic Launch | owner | Exact steps in [release/crazygames/README.md](release/crazygames/README.md#owner-steps-exact). New third-party account and terms, so the owner's click. |
| X8 | Remix opens unobstructed ideas and the guest’s own edit box | verified | [PR #36](https://github.com/fainir/open-world/pull/36) passed 103 local CI tests. The live Enchanted Forest flow showed four clear buttons and focused the edit box at 375 and 1440 px. The full share and fallback browser suite passed with zero writes. [Production evidence](qa/remix-ideas.md#production). |
| X9 | Let recipients start the published OpenWorld demos when the game is ready | verified | All five first-party shared demos now have a guarded Start and Retry. [PR #24](https://github.com/fainir/open-world/pull/24) passed 88 tests and is live. Enchanted Forest passed normal, delayed and failed loads in both the shared page and Remix on 375px and 1440px. The opaque sandbox remains in place. [Live game](https://open-world.gg/shared/0cf0e229) · [Provider readback](https://railway.com/project/0715cb1d-44c0-48c3-94e7-bedc0de00ede/service/f913ee3a-6dee-4891-8dd1-80dd849e6681?id=c9c3d130-905c-4fae-a306-766c8cc49d3f) · [Browser evidence](qa/shared-demo-startup.md). |
| X12 | Prepare the standalone guest game and covers for ZokoGames Basic Launch | verified | The unzipped game ran inside a cross-origin browser frame at 360 × 780, 740 × 360 and 1440 × 900. The game starts with a delayed or missing SDK. Touch menus can be opened and closed, and the SDK fixture records starts, pauses and resumes. [Build and artwork](release/zokogames/README.md) · [Browser check](qa/check-zokogames-zip.mjs). |
| X13 | Confirm the ZokoGames placement and play the exact guest archive in the official preview | verified | ZokoGames confirmed catalog, category, search and studio placement after approval. The public Preview recorded SDK initialization, start and stop. An anonymous download from the [review prerelease](https://github.com/fainir/open-world/releases/tag/zokogames-preview-2026-12-15) matched the tested archive byte for byte. Gmail Sent confirmed the publisher follow-up. [Placement and preview](https://github.com/fainir/oss-growth/blob/ebab6086/qa/marketing-2026-12-15/openworld-zokogames.md#publisher-placement-and-preview). |
| X14 | Complete the ZokoGames developer signup for Basic Launch submission | owner | The passwordless form is open in personal Chrome with the OpenWorld address filled in. The owner reviews the terms and completes signup. The verified archive and three covers are available for studio submission after that step. [Exact owner action](https://github.com/fainir/oss-growth/blob/ebab6086/OWNER-TODO.md#38-complete-the-zokogames-developer-signup-for-openworld). |

| X16 | Return to a saved guest game after trying another public game | verified | [PR #37](https://github.com/fainir/open-world/pull/37) passed 103 local CI tests. Production held the reviewed overlay. Both live widths recovered the saved Versions list and kept newer work safe. The real game, Remix, share and clipboard controls passed. [Production evidence](qa/guest-return.md#production). |

## Remaining buildable work

No buildable row remains in this scoped release. The limited included beta is deployed and its genuine model/parser/private-save result is accepted with the explicit browser-capture and generated-layout limits above. Earlier gameplay, private data, analytics, contacts and recovery proofs remain valid. Shared owner/provider actions stay in the portfolio ledger.

## Owner / waiting

1. Complete the passwordless [ZokoGames developer signup](https://developer.zokogames.com/signup?next=%2Fonboarding) staged in Chrome. This opens studio setup and unblocks X14.

Shared inherited credential and provider-budget actions stay in the portfolio ledger; no duplicate owner request here. Hosted CI no longer needs an allowance action. No new provider review is required for unchanged configuration.

## Log (last10)

- 2026-12-15 - ZokoGames confirmed Basic Launch catalog discovery. Its official Preview recorded start and stop from the exact guest archive. The public technical-review download matched the tested ZIP. [Review prerelease](https://github.com/fainir/open-world/releases/tag/zokogames-preview-2026-12-15).

- 2026-12-14 - Live phone and landscape swipes reached Analytics choices. Desktop Escape dismissed the dialog before the editor. Dismissal returned focus and preserved the draft. [Verified release](https://github.com/fainir/open-world/pull/32).

- 2026-11-22. Public Chrome followed the new city controls through the Diving Contest, and tested the Arcade board and Gallery controls in a compact touch viewport. [City gameplay guide](qa/city-play-guide.md)

- 2026-11-22. The public homepage starts directly in the city. Live Chrome verified keyboard focus, Retry and the landscape touch layout before and after turning the phone. [City home checks](qa/city-home.md)

- 2026-11-13 - Growth X9: shared Start and Retry verified on mobile and desktop. Remix shows touch controls on phones. The portfolio route opens the existing Enchanted Forest demo without signing in. The production check made zero writes. [Live checks](qa/shared-demo-startup.md).

- 2026-11-03 - Growth X5/X6: shared game pages get Made with, Remix this (opens the editor on that version; first edit branches a private copy) and one-tap share; the post-edit share prompt uses the same share. PR #18 (799e077) deployed as f87ceabd SUCCESS; live 375/1440 check passes. CrazyGames research says go for Basic Launch; portal zip built and played offline. No AI edit, account, variable or spend. X8 toast overlap left open.

- 2026-11-01 - Growth X4: one-click AI edit ideas over the game for new visitors, plain free-edit count, progress and a share prompt. 73 unittest/8 node cases, synthetic 375/1440 states, hosted CI; deployed 97ea2a97 from 625a53d; live 375/1440 card and one real included edit saved privately. Caps and funding unchanged.

- 2026-10-31 - Released the exact-source included patch correction. 19 focused / all 63 source cases pass; one genuine Haiku creation saved two unique patches without changing original scripts or the public base. Exact saved private artifact Start/canvas/sandbox passes 375/1440 locally; public navigation succeeded but its CDP response capture raced navigation. No model replay, access change or publication.

- 2026-10-31 - Released durable new-contact notifications, honest failure/retry/admin status, Terms and visible costs.44 source/ASGI cases and actual375/1440 changed UI/contrast pass; public source/health and existing/data volume verified. All worker writes/mail mocked; root independently verified genuine Gmail receipt/Reply-To. Existing analytics, game/model, recovery and unrelated main/video files preserved.

-2026-10-30 - Existing-service analytics deployment SUCCESS; exact public source/config/health and actual375/1440 consent/Store actions to Google/Mixpanel/Betterloop pass, including cross-origin ingest200, withdrawal/private-route/GPC exclusion and zero page errors. Same/data volume; no generation/signup/send/payment. Dashboard visibility is a separate coordinator observation.

-2026-10-30 - Public studio/privacy analytics source passes30 ASGI+8 focused cases and actual375/1440 intercepted-provider controls, payloads, withdrawal and failed-write memory lock. Configuration/real receipt/public rollout remain T2; no real provider/game/data/recovery change.

-2026-10-29 - Existing public rollout accepted. Retained public base96/100, actual375/1440 game/UI/access/source checks and current deletion-aware encrypted-copy/restore drill pass. No real account/provider/message operation; only hosted-CI owner row remains.

- 2026-10-29 - Actual-base mobile90/100 has no warnings and paints the real city/intro. Direct opaque public startup, actual touch Start/vehicle, private bookmark/logout race and mobile missing-base retry pass;29 source cases/compile/syntax pass. Existing mirror contract2 rollout/drill verified. Coordinator owns public rollout/new-format snapshot sync.

- 2026-10-29 - Submitted-only admin preview/approval, rollback/idempotence and actual375/1440 owner review/messages/logout pass24 source cases plus browser checks. Main landmark and modal layout fixed. Actual-game69/98 CPU-warned audit remains open; coordinator owns G1, mirror runtime and rollout.

- 2026-10-29 - Scoped ZIP export, atomic account closure, durable deletion/restore reconciliation, privacy and studio modal/touch fixes pass24 source/ASGI cases and actual375/1440 UI. No real provider or production work; actual-game performance, admin and coordinator rollout remain.

- 2026-10-29 - Distilled accepted gameplay, private access, actual Sonnet journey and recovery proofs; claimed missing account-data/policy/UX/release rows only. No provider request, public change or production data touched.

## Railway compatibility - November2

| ID | Flow | Status | Evidence / next action |
|---|---|---|---|
| OPS1 | Deploy current accepted OpenWorld source without retired legacy config | verified | [Completed source/configuration and public375/1440 acceptance](qa/railway-compatibility.md); SUCCESS, no resolved legacy file, exact operational manifest and original5000MB/data volume, health200 and plan0. No AI request. |
