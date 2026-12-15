# Apni Boli (Our Own Way of Speaking)

**Roman Urdu autocorrect keyboard.** 
An Android keyboard whose suggestions come from how people in Pakistan actually spell when they type: **Roman Urdu, English and Punjabi in one dictionary of 9,337 spellings**, so the keyboard never forces one language's spelling. Frequencies are counted from about 20,000 real Roman Urdu comments, plus a few estimated student and Punjabi words (`data/SOURCES.md`). Built as a modified version of [FlorisBoard](https://github.com/florisboard/florisboard) (Apache 2.0). Not an official FlorisBoard release.

## How the suggestions behave

| You type | The keyboard | Why |
|---|---|---|
| `hai`, `main`, `kr`, `nhi`, `mujhy`, `tusi` | keeps it, no fix offered | Every spelling people really use is correct, whatever its language |
| `kia` | keeps `kia` first, doesn't push `kya` | Your variant is respected; other variants appear only for unknown spellings |
| `ach` | `acha`, `achha`, … | Completions, most common Lahori spelling first |
| `achhaa`, `theekk`, `bohatt` | offers `acha`, `theek`, `bohat` | Unknown spelling → closest common spellings |
| `teh` | offers `the`, `yeh`, `toh`, none bold | Close to English and Urdu words, and may be the start of `tehreek`: it won't guess |
| `assignmnet` | **assignment** (bold) | One clear winner for an unknown word |
| `LOL`, `2day` | left alone | No bold fixes for all-caps or words with digits |

"Close" is measured with Roman Urdu in mind. Dropped vowels (`kr`/`kar`), vowel swaps (`kia`/`kya`), doubled letters (`yar`/`yaar`), an extra `h` (`acha`/`achha`), `v`/`w` and `q`/`k` all count as small differences. Neighbouring keys count as smaller mistakes than distant ones.

A **bold** suggestion means the keyboard is confident the word is a typo. Pressing space (or punctuation) applies it. Bold fixes are rare by design: only for spellings not in the table, with one clear winner, never for all-caps or words with digits. If you backspace straight after an automatic fix, that word is never applied automatically again until the keyboard restarts (kept in memory only).

## How the pieces fit

```
frequency_table.csv ──► build_dictionary.py ──► app/src/main/assets/ime/dict/lahori.tsv ──► LahoriEngine (in the keyboard)
data/fixes.csv ──────┘                                                              └──► check.py (on your laptop)
test-round notes ──► testing/annoyance_log.csv ──► report.py ──► evidence/*.md
```

| Path | What it is |
|---|---|
| `app/src/main/java/org/lahorikeyboard/nlp/LahoriEngine.java` | The suggestion engine (new, plain Java, tested on a laptop) |
| `app/src/main/kotlin/.../ime/nlp/latin/LatinLanguageProvider.kt` | FlorisBoard's suggestion hook, rewritten to use the engine |
| `app/src/main/assets/ime/dict/lahori.tsv` | The dictionary the keyboard loads (generated, don't edit) |
| `lahori/data/frequency_table.csv` | The frequency table (corpus counts + estimates; see `data/SOURCES.md`) |
| `lahori/data/lexicon/` | Word lists for language labels, rude-word flags and the estimated supplement |
| `lahori/data/sample_frequency_table.csv` | Small made-up example of the format (not used) |
| `lahori/data/fixes.csv` | Every fix from the test rounds |
| `lahori/data/regression_cases.csv` | Retests: the basic promises (B01–B25) plus one or more per fix |
| `lahori/tools/` | `make_table_from_corpus.py`, `build_dictionary.py`, `check.py`, `report.py` |
| `lahori/testing/` | Test plan, consent sheet, typing tasks, observation sheet, annoyance log |
| `lahori/release/` | One-page install guide, feedback form, release checklist |
| `lahori/evidence/` | Development log, round summaries, fixed suggestions, feedback, install counts, media |
| `lahori/feedback/` | Feedback form responses and messages (consent only) |
| `.github/workflows/lahori-check.yml` | Runs all checks on every push |

Built on **FlorisBoard v0.5.2**, the last stable release. (FlorisBoard's newer development code is mid-rewrite and doesn't show suggestions.) Other FlorisBoard changes: suggestions are on by default (`AppPrefs.kt`), the app is called **Apni Boli** with its own app ID `io.github.lahorikeyboard` (so it installs next to real FlorisBoard), and the version is `0.1.0-round1`.

## Everyday commands

```
python lahori/tools/build_dictionary.py          # after changing the table or fixes.csv
python lahori/tools/check.py                     # retests + privacy checks
python lahori/tools/check.py try kia achaa teh   # see the suggestion bar for any words
python lahori/tools/report.py                    # update evidence/ after a test round
```

These need Python 3.9+ and a JDK (Android Studio includes one).

## Privacy

- The app's manifest has no INTERNET permission, so the keyboard can't send anything.
- The engine and provider never log, save or send what is typed. They don't learn from typing, and hidden suggestions are kept in memory only. `check.py` fails if logging, file writing, preferences or network code is added to either file.
- Test rounds collect only what `testing/consent.md` lists, after consent. Typed words are written down only when the tester agrees at that moment. The feedback form asks for consent first and collects no names or emails.

## Licence

FlorisBoard is © The FlorisBoard Contributors, Apache License 2.0 (see `LICENSE` at the repo root). This project modifies it; modified files keep their original headers and say what changed. New files are under the same licence.
