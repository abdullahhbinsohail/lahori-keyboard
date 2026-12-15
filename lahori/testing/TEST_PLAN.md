# Test plan: three rounds, about 24 classmates

**Goal of every round:** watch people type, write down every suggestion that annoys them, fix it, and check the fix in the next round.

## Who and when

| Round | Testers | Codes | APK | What changes before it |
|---|---|---|---|---|
| 1 | 8 new testers | P01–P08 | `0.1.0-round1` (version code 120) | Dictionary from the frequency table, nothing else |
| 2 | 6 new testers + 2 from round 1 | P09–P14, plus 2 returning | `0.1.0-round2` (121) | Round 1 fixes |
| 3 | 6 new testers + 2 from rounds 1–2 | P15–P20, plus 2 returning | `0.1.0-round3` (122) | Round 2 fixes |
| Spare | 4 | P21–P24 | | For people who drop out |

New testers find new problems; returning testers tell you whether the old ones are really gone. One code per person for the whole project: a returning tester keeps their code. If you prefer the same 24 people in all three rounds, keep their codes and change only the round number.

Write the **key that links codes to names** on one separate sheet, keep it offline, and don't put it in GitHub. Destroy it after round 3 (keep it until then, so people can ask for their notes to be removed).

## One session (about 15 minutes per tester)

1. **Consent (2 min).** Read `consent.md` aloud or hand it over. No signature or tick, no test. Answer questions.
2. **Set-up (2 min).** Use a test phone with the keyboard already installed (easiest in round 1), or help them install it on their own phone with the install guide.
3. **Typing tasks (8 min).** Open a notes app, **not their real chats**. Read out the scenarios from `typing_tasks.md` for this round. Don't tell them how to spell anything; their own spelling is the whole point.
4. **Watch and ask (during the tasks).** Sit beside them and watch the suggestion strip. When they hesitate, delete a suggestion, sigh or retype, ask: *"What did you expect there?"* Then ask: *"May I write down that word?"* Only write the word if they say yes; otherwise write "withheld" and describe the problem.
5. **Two questions (2 min).** "What was the most annoying thing?" and "Did it ever push you into English or Urdu spelling you don't use?"
6. **Delete.** Clear the notes app in front of them.

Use one `observation_sheet.md` per tester per round. Keep the sheets in `testing/round-N/`, by code only (`P03.md` or a scan named `P03.jpg`).

## After each round

1. Copy every problem from the sheets into `annoyance_log.csv`: one row per problem, `status` = `open`.
2. Group duplicates: the same problem from several people stays as several rows, but they share one `fix_id` (mark the extra rows `duplicate`).
3. For each problem, choose a fix (see `HOW_TO_FIX.md`), add it to `../data/fixes.csv`, and add a retest line to `../data/regression_cases.csv`.
4. Run:
   ```
   python lahori/tools/build_dictionary.py
   python lahori/tools/check.py
   python lahori/tools/report.py
   ```
   `report.py` writes `evidence/round-N-summary.md` and `evidence/fixed_suggestions.md` and lists anything still missing.
5. Raise `projectVersionCode` and `projectVersionName` in `gradle.properties` (see the table above), build the new APK, and commit:
   ```
   git add -A
   git commit -m "Round 1: 9 fixes from 8 testers (F01-F09)"
   git tag round-1-done
   git push --follow-tags
   ```

A round is finished when every row in the log is `fixed`, `wontfix` (with a reason) or `duplicate`, and `report.py` ends with "Paper trail complete".
