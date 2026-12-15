# Setup: GitHub, the frequency table, and building the app

## 1. Put it on GitHub (dated commits from day one)

1. Sign in to GitHub and open `https://github.com/florisboard/florisboard` → **Fork**. Name it e.g. `lahori-keyboard`.
2. Clone your fork and move to the FlorisBoard version these changes were made against:
   ```
   git clone https://github.com/YOUR-USERNAME/lahori-keyboard.git
   cd lahori-keyboard
   git checkout -b main-lahori d92cf48825ef2d751c751b7f1838af9f87603ffb
   ```
3. Apply the Lahori changes, either:
   - **with the patch:** `git apply lahori-keyboard.patch`, or
   - **with the zip:** unzip `lahori-keyboard-files.zip` into the folder and let it overwrite files. Then delete `app/src/main/assets/ime/dict/data.json` (FlorisBoard's old test word list, no longer used).
4. Set your name for commits, then make the first commit:
   ```
   git config user.name "Your Name"
   git config user.email "you@example.com"
   git add -A
   git commit -m "Add Lahori suggestion engine, dictionary pipeline and test kit"
   git push -u origin main-lahori
   ```
5. On GitHub: **Settings → General → Default branch → `main-lahori`**. Under **Actions**, allow workflows. From now on each push runs two checks: "Lahori checks" (dictionary, retests, privacy) and "FlorisBoard CI" (builds the whole app). A green tick on both means the app compiles and every promise still holds.

**Commit little and often.** The dates are your evidence. Useful milestones:

| When | Commit message example | Tag |
|---|---|---|
| Table added | `Add frequency table from Roman Urdu corpus (9,337 spellings)` | `table-loaded` |
| Round 1 done | `Round 1: 9 fixes from 8 testers (F01-F09)` | `round-1-done` |
| Round 2 done | `Round 2: ...` | `round-2-done` |
| Round 3 done | `Round 3: ...` | `round-3-done` |
| Release | `Release 1.0.0` | `v1.0.0` |

Tag with `git tag round-1-done` and push with `git push --follow-tags`.

## 2. The frequency table

`lahori/data/frequency_table.csv` is already filled: 9,337 spellings counted from real Roman Urdu comments, plus a few estimated words (`data/SOURCES.md` explains). To add or replace rows (Excel: **Save As → CSV UTF-8**), use these columns:

| Column | Required | Example | Notes |
|---|---|---|---|
| `spelling` | yes | `kia` | One word, as people wrote it |
| `count` | yes | `310` | Times you saw it |
| `language` | recommended | `roman_urdu` | `roman_urdu`, `english` or `punjabi` (`ur`, `en`, `pa` work too); two as `english;roman_urdu` |
| `word_group` | recommended | `kya` | Same value for every spelling of one word |
| `offensive` | optional | `yes` | Hidden when the offensive filter is on (it's on by default) |

Other header names like `word`, `frequency`, `lang`, `group` are recognised. A spelling used in two languages (`main`, `to`) can have two rows. Then:

```
python lahori/tools/build_dictionary.py
python lahori/tools/check.py
```

The baseline retests (B01–B25) use common words like `hai`, `kr`, `tusi`. If one fails after you change the table, either the word is now missing (fine: delete that line from `regression_cases.csv` and note why), or something needs a fix.

## 3. Build the app

**Easiest, no install:** after a push, open GitHub → **Actions → FlorisBoard CI →** the latest run → **Artifacts → app-debug.apk**. This debug build is fine for test rounds. Each CI build is signed with a different temporary key, so testers must uninstall the old one before installing a new one.

**On your laptop (needed for the final release):**
1. Install Android Studio. Open the project folder and let it sync (it downloads the Android SDK and Gradle the first time, which takes a while).
2. **Build → Build App Bundle(s) / APK(s) → Build APK(s).** The debug APK is in `app/build/outputs/apk/debug/`. Builds from the same laptop use the same debug key, so updates install over each other.
3. For the release, follow `release/RELEASE_CHECKLIST.md` (signed APK with your own key).

Before each round, raise `projectVersionCode` in `gradle.properties` by 1 and change `projectVersionName` (`0.1.0-round2`, ...). Phones refuse an update with the same or a lower code.

## 4. Check it on a phone

Install the APK, follow `release/INSTALL.md`, and type `kia`, `tusi`, `assignmnet`, `teh` into any app. You should see what `python lahori/tools/check.py try kia tusi assignmnet teh` shows. If the suggestion bar stays empty, open the app → **Typing** and check that **Display suggestions** is on.
