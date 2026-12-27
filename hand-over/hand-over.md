**Where I stopped:** all four depths are attempted. Shore is complete (71 hand-checked facts plus spec review). Shallows is complete and tested: six adapters, one command, 22 tests green, 221 facts on `data/`. Deep is a one-page design grounded in measured results. Open Sea is a measured 9-week replay with a labelled year extrapolation. What is *not* done: no user interface, no review queue, no database, and OCR covers only the Kestrin bill layout and this report layout.

## What the assistant can say today

- The October electricity total: **$56,238.89**, `documented`, from `IMG_4471.jpg` "Total due" — it equals the sum of the four printed charge lines, and each energy line equals quantity × rate. Source place is on the row.
- The November total: **$54,956.00**, but status `estimated`, because the meter rows on that bill carry `E`. It must be said as an estimate, with the bill date 3 December.
- October consumption **368,659 kWh**, provable two ways: day 299,808 + night 68,851 on the bill, and the same figure quoted in the scanned report. The two agree.
- What a price is **for a given period**: e.g. BTL-G33 is 248.0000 per 1,000 under agreement LM-2026-04 (until 31/03/2027) and 270.3200 from 1 December. Both rows exist.
- Packed litres per week, per line, per product, from 107 distinct ERP postings: November 1,521,652 L; week 45 457,534 L, 46 447,421 L, 47 358,087 L, 48 258,610 L.
- Who said what and when: every chat line is a fact with a speaker and a timestamp.

## What it must not say yet

- **"November electricity cost $54,956"** as a plain fact. It must say the reading is estimated.
- **"September gas cost …"** anything. There is no September gas bill in `data/`; Tomas asks for it on 20 October and it never appears. The answer is "I do not have it".
- **"Glass has a two-week cover target"** as a current rule. Both statements exist (14 Oct and 11 Nov); the assistant must show the disagreement and who said what, not pick one.
- **"Changeover takes 30 minutes"** without "on line A" — Ravi disputes it on line B.
- **"The cooling job saved one third"** as a measured saving. It is a claim quoted from the assistant pilot report of September 2026, which is not in the folder.
- **Any price for END-202-T before 1 December.** `Price list 2026!D10` is blank; the December sheet prices it later and must not be back-dated.
- **Any total that counts the five duplicate ERP rows twice,** and any weekly total that mismatches those above.

## Test results you can quote

- 22 of 22 tests pass (`python -m unittest -v`), about 75 s, most of it OCR.
- 31 of 31 money and quantity fields hand-checked against the papers agree exactly.
- Two runs on `data/` are byte-identical (36 KB CSV).
- 6 of 6 files read; each has exactly one `file` row; a corrupt `.jpg` is refused with a reason and no content rows.
- Measured replay: 221 facts over 9 weeks, 25.68 s total, 36,608 bytes of retained CSV rows.

## Three traps in the files, and how each is handled

1. `IMG_4502.jpg` is stored rotated 90° and its meter rows are marked `E`. The reader finds the right rotation by scoring document anchors, and marks the total `estimated`.
2. `Halvorsen_price_list_2026.xlsx` sheet 2 says "ignore the earlier list". The code keeps both periods, so October cannot be priced at December rates.
3. Five ERP rows are exact duplicates (6/109, 89/110, 90/111, 96/112, 99/113). Identical rows collapse to one observation that keeps both line numbers; differing rows would both survive as `conflicting`.

## What I would build next, in order

1. A review queue so Tomas can see a `needs_review` row next to the page image and accept or reject it without editing the evidence.
2. Adapters for a second bill layout and a second report layout; until then those files are `refused`, which is safe but not useful.
3. A read layer that answers "what did we pay in October" from `(key, period)` and refuses when the period is missing — the design is in `work/deep-design.md`, not yet code.

## Where to look first

`work/shallows-notes.md` (results and limits), `work/shore-spec-review.md` (why the draft spec would mislead), `work/deep-design.md` (the whole system on one page).
