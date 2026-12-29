# The site answers first, then it copies everything

**What happened.** On December 29, 2026 at 23:03 a release stopped the old server, as always with a volume, and the new one did not answer within the 30 seconds that Railway waits for `/healthz`. Railway gave up on it and nothing was running. The site was gone from 23:03:37 to about 23:09, until the same release went out again with a longer limit. The code of that release was fine.

**Why.** At every start the server made two verified copies of everything, one before and one after the tables are brought up to date, and answered nobody until both were done. A copy reads, packs and checks every saved game. With 374 games (267 MB) each took 12 to 15 seconds. The release before had answered after 28 of its 30 seconds. Every saved game made it worse, and 47 were saved that day alone.

**Now.** The server answers first and makes its copy right afterwards. A copy still comes first when the release changes the tables, and when there is no valid copy from the last 48 hours. Whether the tables will change is not guessed: the change is tried on an empty copy of them (`will_change()` in `app/backend/database.py`), and when that cannot be tried, the server copies first. What a stopped server left of an unfinished copy is removed at the next start.

| Checked | Before | Now |
|---|---|---|
| Real server on a Mac, 60 saved games: first good answer of `/healthz` | 13.7 s | 2.4 s |
| Copies made before that answer, and after it | 2, 0 | 0, 1 |
| Home page while the copy runs (129 calls) | nobody could call it | middle 12 ms, slowest 162 ms |

- `tests/test_server_start.py` starts the real server code five times in a folder of its own: a first start, an ordinary one, one with older tables and an unfinished copy, one with a copy of 49 hours ago, and one with a table that cannot be tried on a copy. With the old start most of its tests fail.
- Somebody who did not write it tried to lose something: the server was killed in the middle of the copy before a change of the tables, between two changes, in the middle of the later copy and in the middle of an account closure, and games, chats and closures were saved while a copy ran. After every restart all rows and files were there, and the closed account was gone, from the new copy too. `will_change()` was right for 78 altered versions of the tables.
- The structure of the live tables (no contents) was read on December 29: a start would not change them, so it does not wait.

**Live since December 30, 00:40.** The site was asked once a second while the servers changed: the last answer came at 00:40:10, the next at 00:40:21. The new server was ready 2.3 seconds after its container started, inside the normal 30 seconds and without a settings file. Its copy was finished 14 seconds later: 382 files, private to the server, nothing unfinished left. The 16 ready-made worlds, the main pages and a best time after a reload were checked on the live site.

**Keep in mind.** Every version before this one makes two copies before it answers. Whoever goes back to one needs a longer limit than 30 seconds, or nothing will be running again. A release that changes the tables still waits for one whole copy. At 374 games that is about 15 seconds, and the limit is 30. Before such a release, look at how long the last copy took. The setting itself lives with the other service settings, as [README](../README.md#railway-compatibility) says. A `railway.json` in the uploaded folder still worked that evening, although Railway has announced its end for December 1, so do not count on it.

**Not solved here.** `verify` in `app/backend/recovery.py` refuses copies of more than 2 GB unpacked, and seven copies fill the volume of 5 GB at about 1.8 GB of games. Look again on January 20. And only the seven newest copies stay: on a day with many releases, like this one, all of them are from the same day.
