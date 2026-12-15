# Where the frequency table comes from

`frequency_table.csv` has 9,337 spellings. Every row's `source` column says which of two places it came from.

| Source | Rows | What it is |
|---|---|---|
| `corpus` | 9,293 | Counted in about 20,000 public comments and product reviews written in Roman Urdu by Pakistani users (Facebook pages, Twitter, e-commerce sites), 264,148 words in all. Only words seen 3 or more times are kept, so one-off typos drop out but spellings people really use (`nhi` 370×, `bht` 300×, `kr` 612×) stay. |
| `estimated` | 44 | Words the comments lack but students text all the time (`quiz`, `deadline`, `tmrw`) and Punjabi spellings (`kiddan`, `paaji`). Counts are estimates on the same scale, not measurements. |

Corpus: Sharf, Z. (2017). *Roman Urdu Data Set.* UCI Machine Learning Repository. https://doi.org/10.24432/C58325. Copy used: https://github.com/Smat26/Roman-Urdu-Dataset (GPL-3.0). Only word counts are kept here, never any sentence.

**Limits, stated plainly.**
- The comments are from Pakistan generally, not only Lahore, and lean towards news, politics and shopping. That's why `imran`, `nawaz` and `delivery` rank high.
- Punjabi is thin: most Punjabi rows are estimated.
- Language labels are automatic and approximate (see `tools/make_table_from_corpus.py`). They are only shown in tools; the keyboard treats every language the same.
- 7 rude words are flagged `offensive`, so FlorisBoard's default filter never suggests them.

**To rebuild it:**
```
pip install wordfreq
git clone https://github.com/Smat26/Roman-Urdu-Dataset.git ../Roman-Urdu-Dataset
python lahori/tools/make_table_from_corpus.py "../Roman-Urdu-Dataset/Dataset/Roman Urdu DataSet.csv"
python lahori/tools/build_dictionary.py
```
Word lists that steer the labels, the flags and the supplement are in `data/lexicon/`.

**If you collect your own spellings later** (a survey or test-round notes), add them as rows to this table, or to `fixes.csv` as `add` rows, and rebuild.
