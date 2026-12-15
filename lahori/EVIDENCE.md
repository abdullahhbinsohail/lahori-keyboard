# Evidence map

Each point of the project brief, and where its evidence lives.

| Brief | Done by | Evidence |
|---|---|---|
| Suggests the spellings Lahoris actually use, in Roman Urdu, English and Punjabi, without forcing one language | `LahoriEngine.java`: one mixed dictionary; every known spelling is correct; variants are respected; bold fixes only for unknown words with a clear winner | Retests B01–B25 in `data/regression_cases.csv`; `python lahori/tools/check.py` output; the "Lahori checks" run on GitHub |
| Load a frequency table into FlorisBoard | `tools/make_table_from_corpus.py` counts 264,148 words of real Roman Urdu text → `data/frequency_table.csv` → `tools/build_dictionary.py` → `app/src/main/assets/ime/dict/lahori.tsv`, loaded by `LatinLanguageProvider.kt` | `data/SOURCES.md` (corpus citation, limits); the `source` column on every row; the dictionary header records the table's SHA-256 and build date |
| Three test rounds with about 24 classmates | `testing/TEST_PLAN.md`, `typing_tasks.md`, `observation_sheet.md` | `testing/round-1..3/` sheets (codes only), `testing/annoyance_log.csv`, `evidence/round-N-summary.md` |
| Note every annoying suggestion, fix it, test again | `testing/HOW_TO_FIX.md`: each note → fix in `data/fixes.csv` → retest in `data/regression_cases.csv`; returning testers recheck in the next round | `evidence/fixed_suggestions.md` (fix, what annoyed testers, how many reported it, retest result); tags `round-1-done`… |
| Release to students at your school and friends' schools | `release/RELEASE_CHECKLIST.md`, GitHub Releases | Release `v1.0.0` page with the APK and its date |
| One-page install guide | `release/INSTALL.md` (also as a shareable doc / PDF) | The file and its commit history |
| Ask users before collecting any feedback | `testing/consent.md` read and ticked before every session; consent is the feedback form's first question | Ticked consent boxes on the sheets; form structure in `release/feedback_form.md` |
| Never collect what they type | No INTERNET permission; engine and provider never log, store or send input (`check.py` enforces it); tasks typed in a notes app, not real chats; words noted only with permission | `check.py` "Privacy checks" output; the commit removing FlorisBoard's debug logging of suggestions |
| Code on GitHub with dated commits | Fork of FlorisBoard (built on v0.5.2) with commits for each milestone | Commit history, tags, Actions run history |
