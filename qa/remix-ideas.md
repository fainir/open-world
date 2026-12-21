# OpenWorld Remix ideas on a phone

On the public [Enchanted Forest](https://open-world.gg/shared/0cf0e229) page, a guest followed **Remix this** at 375 px. The editor opened, but the temporary Remix message covered all four starter buttons. The same message did not cover the buttons at 1440 px. The browser checks made zero write requests.

The idea card now tells the guest they are making their own copy. The editor waits for its allowance response and shows the standalone message when the idea controls are hidden. **Write your own** focuses the edit box.

The edited [browser regression](check-share-loop.mjs) uses the real game in a disposable server. It holds the allowance response, confirms the unobstructed card after release, taps or clicks **Write your own** and checks the visible fallback when no free edit remains. The original gameplay, share sheet, clipboard and manual-copy checks passed at both widths. The 44 px targets and opaque game frame passed, with zero writes and no browser errors. Local CI passed 103 tests.
