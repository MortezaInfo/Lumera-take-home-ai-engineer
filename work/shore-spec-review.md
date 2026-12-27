# Review of the fact-store draft spec v0.3

The draft has a good shape, and three of its rules would make the assistant answer confidently and wrongly on our own files. I would change those before writing code. Each criticism names a file, a place and what goes wrong.

## 1. "One row per key; a new fact replaces the old one"

This erases disagreements, and our files are full of them.

**Glass cover.** On 14 October Nell writes: "every product keeps two weeks of cover. Glass too. No exceptions." On 11 November she writes: "Glass has no cover target. It never had one. We make glass to order only. Do not build glass stock." (`shift-leads-group-chat.txt`, lines 14 and 38.) Under the draft the second message overwrites the first, and the store now says glass never had a target — a claim about the past made only in November. Anyone asking "did we ever plan glass cover?" gets a false history.

**Changeover time.** 19 October: Nell says "A changeover is 30 minutes. Plan with 30 please, not more." Ravi answers: "Not on line B it isn't." One key cannot hold both, yet the planner needs both: 30 minutes on line A, longer on line B. With one row, one voice disappears — the one that arrived first.

**Why it matters for the ERP too.** Five order/batch pairs appear twice with identical quantities (rows 6/109, 89/110, 90/111, 96/112, 99/113). A single-row store that replaces "the same key" turns 112 posted rows into a number nobody can audit. Had the two rows differed, overwriting would pick a winner by arrival order rather than by evidence.

**Instead:** keep observations, not a single answer. A key may have many rows, each with its own period, speaker and source; the *reader* resolves them per question. Where two observations conflict, mark both and say so. `work/shallows-ingest/` already does this: `price.CAN-330-B` exists twice, once for the April agreement and once for December.

## 2. "If a file does not give a value, the store keeps the last known value, so the assistant can always answer"

This is the most dangerous rule in the draft, because it guarantees an answer by inventing one.

**The September gas bill.** On 20 October Tomas asks: "Has anyone seen the September gas bill? I cannot find it." (line 20.) The bill is not in `data/`. Under the draft the store holds the last gas figure it ever saw and answers "gas in September was X" — a number from another month. The honest answer is "I do not have September gas yet", which the draft's own section 3 allows but section 2 overrides.

**The blank price cell.** `Price list 2026!D10` is empty for END-202-T while `Price update Dec!D9` gives 25.31 from 1 December. Keeping the last known price either back-dates a December price to April or reports April's blank as a price. Neither is in the document.

**The December sheet's instruction.** `Price update Dec!A2` says "Use these prices from now on and ignore the earlier list." Taken literally — and the replace rule invites exactly that — an October purchase would be priced at December rates, and the older list (valid to 31/03/2027 under agreement LM-2026-04, `Price list 2026!A3`) would vanish. Price depends on date, so the key must carry its validity period.

**Instead:** absence is a fact. Store `absent` with the empty slot as evidence and let the question fail honestly. Never carry a value across period boundaries.


## 3. "`date` is the date the file came in"

Arrival time is not the time the fact is about, and our files prove the difference.

**The October bill arriving in November.** `IMG_4471.jpg` is dated 05/11/2026 and was forwarded in chat on 5 November ("October electricity bill is in", line 33), but it is about **1–31 October**. The draft would date the electricity cost to 5 November and answer "what did we spend in November?" with October's money.

**The report's own date.** `scan_20261130_0912.pdf` is dated 30/11/2026, yet it measures a flow on **16 and 23 November** and a cooling job done on **20 July 2026**. Three periods in one document; a single filing date collapses all three into one.

**The chat clock is not reliable either.** On 26 October Nell warns that "the line B screen still shows summer time" (line 23), and clocks went back on 25 October. A message stamped 07:31 on 5 October is local summer time; the same reading after 25 October is a different instant. Time-of-day reasoning needs the offset recorded, not assumed.

**Instead:** a fact needs at least two dates — `stated_on` (when the source says it, or when a document was issued) and `period_start`/`period_end` (what it is about). Ingestion time belongs in an audit log, never in the fact.

## Smaller things I would change

- **`key` examples hide the unit.** `elec.bill.oct.total_usd` bakes the month and currency into the key, so a September fact needs a different key and the assistant cannot answer "show me monthly electricity". Prefer a stable key (`elec.bill.total_usd`) plus a period, and let the query pick the period. My table uses this shape.
- **`source` is only a file name.** It cannot be checked. The brief already asks for page, cell, row or message time; the spec should make that mandatory, not optional, or the assistant's "here is my source" is unverifiable. I added `source_place` to every row.
- **`stated_by` is missing.** Who said it changes what it is worth: a supplier price list, a finance lead's remark in chat and a maintenance measurement are not the same evidence. I add the column.
- **`unit` list is closed.** `A/E/R`, `m3/h`, `per 1,000`, `date range` and `text` all occur in our files. Open the list, and require a unit before a number may be summed.
- **No rule for numbers that must reconcile.** A bill's total equals its charges; the report's 368,659 kWh equals day + night on the October bill. The draft has no place for a check that can veto a value. `needs_review` belongs in the status vocabulary, and a failed check must block a value from being reported as `documented`.
- **"A person drops files" assumes nobody repeats a file.** The same export dropped twice must not double the total. Deduplicate on file content and keep both source places for identical rows.

## What I would keep

"One clean answer for each question" is the right *goal* and the wrong *mechanism*. Keep the goal, replace the mechanism: keep observations, resolve them per question, always show the source, and say "I do not have this yet" when evidence is missing. The draft's own section 3 asks for the last of these; sections 1 and 2 contradict it.
