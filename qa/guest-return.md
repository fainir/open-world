# Return to a saved OpenWorld game after previewing another

An anonymous guest followed **Remix this** from Enchanted Forest. The live studio opened a fresh chat. On returning home, the saved game still opened, but **Versions** showed no versions and the earlier chat was missing. The same check reproduced the browser session-pointer loss at 375 and 1440 px using an isolated saved-game fixture and zero writes to production.

Keep a preview’s state in that browser entry until an edit produces a saved version. A guest should be able to reload the preview, return to the earlier game and see its saved versions, or create a separate game in the preview. The [History API](https://developer.mozilla.org/en-US/docs/Web/API/History/replaceState) can retain an entry’s state when the Remix parameter is removed from the displayed URL.

## Browser checks

The [guest return check](check-guest-return.mjs) passed at 375 and 1440 px in a disposable studio. Opening Versions repaired the old missing session pointer when the stored game appeared in its authorized session. Shared Remix and Store previews kept the earlier saved game available. An unsaved chat survived reload, and a second edit continued from the same branch. Failed replies kept the earlier game. A successful edit replaced the resume point with the new saved version. Reload reused the pending request in the same preview, and a fresh preview got its own request. A second-tab identity reset cleared the first tab’s preview and its draft while the reply was held. All writes used intercepted fixtures.

A separate two-tab check held the history response while another tab wrote a newer chat. Recovery left that newer pointer and transcript intact.

## Production

[PR #37](https://github.com/fainir/open-world/pull/37) passed all 103 local CI tests at the merged PR head. An independent reviewer confirmed the preview reload, cross-tab identity reset and concurrent recovery results at both widths. The existing [Railway deployment](https://railway.com/project/0715cb1d-44c0-48c3-94e7-bedc0de00ede/service/f913ee3a-6dee-4891-8dd1-80dd849e6681?id=77a34707-e85c-4300-acd9-707f0d101de5) reported Success for the merged commit. The live page contained that exact overlay, and the database, game files and recovery were healthy.

By **11:35 Jerusalem on December 21**, the guest return and full shared-game checks both passed against production at 375 and 1440 px. The former used synthetic game responses, held reads and intercepted edits. The latter started the real Enchanted Forest game and checked the share sheet, clipboard, mobile Remix, mouse and keyboard entry, and the allowance fallback. It recorded zero writes and browser errors. Keep these controls outside the later return cohort.
