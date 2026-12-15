# Development log

Problems found while building the keyboard, before any classmate tested it, and how each was fixed. Times are Pakistan time (UTC+5). Each commit and check run is on GitHub with its own timestamp.

| Date | Problem found | How it was found | Fix | Commit |
|---|---|---|---|---|
| 2026-12-16 | A sample word list gave guessed rankings | Planning | Counted real frequencies: 264,148 words from ~20,000 Roman Urdu comments (Sharf 2017) → 9,337 spellings, plus 44 estimated student and Punjabi words | `cd36b3a` |
| 2026-12-16 | With the real list, `achaa` and `ghr` were "corrected" in tests, but people really write them (6× and 39×) | Retests B15, B18 failed | Tests changed to match real usage: spellings people use are kept as typed | `cd36b3a` |
| 2026-12-16 | `teh` showed only `tehreek…` and never offered `the`, because short typos are also the start of real words | Trying the engine on the full list | Completions and fixes now share one score; nothing bold while the word may be unfinished (retests B19, B20) | `cd36b3a` |
| 2026-12-16 | The install guide and release checklist were missing from the repo | Checking files before pushing | FlorisBoard's settings hid any folder called `release`; added an exception (`lahori/.gitignore`) | `52cf6b0` |
| 2026-12-16 | On a real phone, no suggestions appeared at all | Installing on my phone | FlorisBoard's newest code is mid-rewrite: it never asked for suggestions and ignored taps. Moved to FlorisBoard v0.5.2, the last stable release | `b4b2907` |
| 2026-12-16 | The app wouldn't build on v0.5.2 | GitHub build failed (FlorisBoard CI, `b4b2907`) | A library version it needed had been deleted from its server; switched to the published release with identical code | `961d0d4` |
| 2026-12-16 | A wrong automatic fix couldn't be undone by backspace | Reading how v0.5.2 handles backspace | Backspacing right after an automatic fix stops that word being auto-applied again until the keyboard restarts (memory only) | `b4b2907` |
| 2026-12-16 | Confirmed working on a phone: suggestions appear, taps insert, bold fixes apply on space | Manual test on my phone | none needed | `961d0d4` |

Automatic checks on every push: 25 retests (`data/regression_cases.csv`) plus privacy checks (no internet permission; nothing typed is logged, saved or sent).
