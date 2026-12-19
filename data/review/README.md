# Review queue

`candidates.csv` lists possible observations and origin claims that
`src/ingest/observe.py` found in cached report text (ICCRA report pages;
Vigay's descriptions, odd effects and notes) by keyword. They are **not**
in the observations or claims tables: keywords miss and mislead (a spot
check found "made by" matching "not mechanically made by people"), so a
person confirms each one first.

| Column | Meaning |
|---|---|
| `table`, `kind` | Where it would go and as what (see [docs/data-model.md](../../docs/data-model.md)) |
| `cue` | The words that matched. Sentences stay in the cache, to keep archive prose out of the repo |
| `negated` | `yes` when the sentence negates the cue ("no tracks leading into the circle"): a reported absence, also evidence |
| `sentence_no` | Which sentence of the source text, for finding it in the cache |
| `status` | `unreviewed`; set to `confirmed` or `rejected` on review |

First run (2026-12-19): 707 candidates. The largest groups are ICCRA's
"eyewitness report only" notes (269, which matter for how reliable a
report is), hoax claims (106), soil and plant samples (50), magnetic (45)
and radiation (44) readings, and lights seen (38). Only 2 time-window
cues were found, so the darkness test (T-A1) will need another source for
"the field was empty the day before".

```bash
python3 -I src/ingest/observe.py
```
