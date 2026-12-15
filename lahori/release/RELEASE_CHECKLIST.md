# Release checklist (after round 3)

## Data and checks
- [ ] `lahori/data/frequency_table.csv` includes any spellings you collected in the test rounds
- [ ] `python lahori/tools/build_dictionary.py --release` succeeds
- [ ] `python lahori/tools/check.py --release` ends with **ALL CHECKS PASSED**
- [ ] `python lahori/tools/report.py` ends with **Paper trail complete**
- [ ] The "Lahori checks" workflow on GitHub shows a green tick for the release commit

## Build a signed APK (Android Studio)
- [ ] `gradle.properties`: `projectVersionCode` raised (e.g. 123) and `projectVersionName=1.0.0`
- [ ] **Build → Generate Signed App Bundle or APK → APK → Create new keystore**. Save the keystore file and passwords somewhere safe and **outside the repo**; every future update must be signed with the same key.
- [ ] Build variant **release**. The APK is in `app/release/`.
- [ ] Open it with **Build → Analyze APK**. In `AndroidManifest.xml`, check that there is no `android.permission.INTERNET` (libraries can add permissions when the app is built, so check the built APK, not just the source).
- [ ] Install it on a phone that never had a test version, then follow `INSTALL.md` word for word. Fix the guide anywhere it's wrong.

## Publish
- [ ] GitHub → **Releases → Draft a new release**, tag `v1.0.0`, attach the APK, paste a short changelog (number of spellings, fixes from the three rounds)
- [ ] Put the real release link, repo link and feedback-form link into `INSTALL.md` and the shared guide
- [ ] Make a QR code for the release link (any free QR generator) for posters
- [ ] Share the guide with your school and friends' schools. Ask a teacher or society before putting posters up.

## Licence (FlorisBoard is Apache 2.0)
- [ ] `LICENSE` file kept unchanged at the repo root
- [ ] README says the app is based on FlorisBoard and is not an official FlorisBoard release
- [ ] Modified source files keep their original copyright headers and say what was changed
