# Evidence

The six kinds of proof this project keeps, where each lives, and how it stays up to date. Everything is real and dated: nothing here is written in advance of it happening.

| # | Proof | Where | How it's kept | Status |
|---|---|---|---|---|
| 1 | Code on GitHub with dated commits | [Commit history](https://github.com/abdullahhbinsohail/lahori-keyboard/commits/main-lahori) · [check runs](https://github.com/abdullahhbinsohail/lahori-keyboard/actions) · `evidence/development_log.md` | Every push is timestamped by GitHub and runs the retests and an app build | Ongoing |
| 2 | Notes from each test round and the list of fixed suggestions | `testing/round-1..3/` (sheets, codes only) · `testing/annoyance_log.csv` · `evidence/round-N-summary.md` · `evidence/fixed_suggestions.md` | `python lahori/tools/report.py` after each round | After each round |
| 3 | Screenshots and a screen recording | `evidence/media/` (add them yourself) | Name files by date: `2026-12-16-assignment-fix.png` | You add |
| 4 | The install guide | `release/INSTALL.md` (also a shareable doc that exports to PDF) | Edit when steps change | Done |
| 5 | Feedback messages from users | `feedback/` → `evidence/feedback.md` | `python lahori/tools/import_feedback.py`; consent-only, no names | After release |
| 6 | Install counts | `evidence/install_counts.md` · `evidence/download_history.csv` · `evidence/manual_installs.csv` | GitHub release downloads, recorded every Monday by a workflow; in-person installs entered by hand | After first release |

## What each brief point maps to

| Brief | Evidence |
|---|---|
| Suggest the spellings people use, without forcing one language | Retests B01–B25 (`data/regression_cases.csv`), run on every push |
| Load a frequency table into FlorisBoard | `data/frequency_table.csv` + `data/SOURCES.md`; the dictionary header records the table's SHA-256 |
| Three test rounds with about 24 classmates; fix and retest | #2 above; each fix has a retest that runs from then on |
| Release with a one-page install guide | #4 and #6; GitHub Release page |
| Ask before collecting feedback; never collect what they type | `testing/consent.md`; the consent-first form; `check.py` privacy checks; the app has no internet permission |

## Honest limits to state in your write-up

- The frequency table is counted from a public Pakistan-wide Roman Urdu dataset plus 44 estimated words, not a Lahore-only study (`data/SOURCES.md`).
- "Install counts" are GitHub download counts plus installs you saw yourself. The app can't count installs, by design.
