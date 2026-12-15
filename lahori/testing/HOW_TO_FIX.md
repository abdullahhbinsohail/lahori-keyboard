# Turning an annoyance into a fix

Every fix is one row in `data/fixes.csv` **and** at least one retest row in `data/regression_cases.csv` with the same `fix_id`. The retest runs on every check from then on, so a later change can't quietly bring the problem back.

## Which fix for which problem

| Problem (category) | Example | Fix in `fixes.csv` | Retest in `regression_cases.csv` |
|---|---|---|---|
| Their spelling isn't suggested (`missing_word`) | People write `nhi`; bar offers `nahi` | `add` word=`nhi`, count, language, target=`nahi` (its group) | `nhi` `first` `nhi` |
| Bold fix is wrong (`wrong_fix`) | `kyaa` (for emphasis) shown bold as `kya` | `no_autocorrect` word=`kyaa`, target=`*` (or just `kya`) | `kyaa` `no_autocorrect` |
| Wrong word wins (`wrong_fix`, `bad_order`) | `ghr` offers `gher` before `ghar` | `set_count` for the word that should rank higher | `ghr` `suggests` `ghar` |
| Pushes one language (`wrong_language`) | Roman Urdu word treated as an English typo | `add` the word with its language | `<word>` `known` |
| Rude or embarrassing (`offensive`) | slang suggested when typing a normal word | `block` the word (or mark `offensive` in the table) | `<typed>` `not_suggests` `<word>` |
| Not worth fixing | one person, very rare word | none: set the note to `wontfix` and give a reason in the log | none |

Retest `expect` values: `known`, `unknown`, `first`, `suggests` (in the first 3), `not_suggests`, `autocorrects_to`, `not_autocorrect_to`, `no_autocorrect`.

## Example (round 1)

`fixes.csv`
```
fix_id,round,date,action,word,target,count,language,reason
F01,1,2027-01-10,add,nhi,nahi,120,roman_urdu,3 testers spell it nhi
F02,1,2027-01-10,no_autocorrect,kyaa,*,,,kyaa is used for emphasis
```
`regression_cases.csv`
```
R101,F01,nhi,first,nhi,kept as typed
R102,F02,kyaa,no_autocorrect,,emphasis kept
```
`testing/annoyance_log.csv`
```
N001,1,2027-01-09,P03,T2,nhi,nahi,nhi,missing_word,2,fixed,F01
N002,1,2027-01-09,P07,T1,nhi,nahi,nhi,missing_word,2,duplicate,F01
N003,1,2027-01-09,P05,T3,kyaa,kya (bold),kyaa,wrong_fix,3,fixed,F02
```

Then:
```
python lahori/tools/build_dictionary.py
python lahori/tools/check.py try nhi kyaa     # see the result yourself
python lahori/tools/check.py                  # every retest still passes
python lahori/tools/report.py                 # updates evidence/
```

**Before fixing, check the table.** `kiya` appears 814 times in the comments and `kya` 346. One tester who wants `kya` first isn't a reason to change the ranking for everyone. Write `wontfix` with "kiya is more common in the corpus". That reasoning is good evidence too. If several testers agree, they're telling you something the corpus doesn't: fix it.

If the same rule keeps causing trouble (bold fixes in general, for example), you can switch them all off: `python lahori/tools/build_dictionary.py --autocorrect off`, or make them rarer with `--min-autocorrect-count 20`. If you do, record it as a fix row with action `no_autocorrect`, word `*`, target `*`.
