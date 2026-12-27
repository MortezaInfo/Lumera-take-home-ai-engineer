# Open sea — memory over months

## Rules

| Decision | Rule | Example from our files | Why |
|---|---|---|---|
| **Keep** | Keep every observation that carries money, quantity, a temperature or a stated commitment, forever, with its source place | `elec.bill.total_usd` 56,238.89 for October stays after November arrives | The plant will argue about October in January; a replaced number cannot be defended |
| **Compact** | Compact *presentation*, never evidence: weekly totals, monthly totals and the price per period are computed at read time from the observations | November 1,521,652 L is computed from 107 observations; if one posting is corrected, the total follows | A stored aggregate goes stale the moment a source is corrected; a computed one cannot |
| **Ask again** | When a value is `estimated`, `absent` or `conflicting`, ask the named owner instead of filling the gap | January: ask Tomas for the corrected November bill, because `IMG_4502.jpg` reads `E`; ask Nell which glass-cover rule applies | The document already says "we will correct your next bill" (bill footer) |
| **Forget** | Forget the raw text of a chat message once its facts are extracted; forget a file's bytes after its facts are stored; forget nothing that carries a value or a disagreement | The 28 Nov message text is dropped after extraction, but `chat.filler.speed` (60%, both fillers) stays | Storage and privacy: chat is personal speech; the fact is plant evidence |
| **Never merge across periods** | A price, a tariff or a policy is valid for a period; a new period creates a new row, never an update | April price 248.0000 and December price 270.3200 for BTL-G33 both stay | The December sheet says "ignore the earlier list"; following it would re-price October |
| **Supersede, do not delete** | A later statement on the same subject marks the earlier one `superseded` for *current* answers but keeps it in history | 14 Oct "Every product keeps two weeks of cover" vs 11 Nov "Glass has no cover target" | The planner needs the current rule; the auditor needs to know the rule changed |

## Replay, measured

`open-replay-log.csv` was regenerated with `python replay.py ../open-replay-log.csv` from `work/shallows-ingest/`. Chat observations enter in their message weeks. Each other document enters as one delivery in its known arrival week. Weeks without a file delivery still contain chat observations. The chat file is parsed once; its measured parse time is charged to the first message week. Storage counts the UTF-8 CSV bytes of every retained fact, including provenance and all columns; it does not include raw source files or a CSV header. The log records all nine calendar weeks, including quiet weeks.

| Measure | Observed result |
|---|---:|
| Span | 2026-W41 through 2026-W49 (9 weeks) |
| Files processed | 6 |
| Facts retained | 221 |
| Retained CSV row bytes | 36,608 |
| Extraction wall time on this machine | 25.68 seconds |
| Model tokens / dollars | 0 / $0 |

The replay is an evidence-store simulation, not a deployed memory service. It does not implement the retention rules above or answer questions. The arrival dates for the two bills and price workbook are inferred from the chat and the documents; the ERP export and report are assigned to 30 November. The exact source arrival timestamps are not all independently recorded.

## A year, and how I worked it out

A simple constant-rate extrapolation from this nine-week sample gives `221 / 9 × 52 ≈ 1,277` facts, `36,608 / 9 × 52 ≈ 211,500` CSV row bytes and `25.68 / 9 × 52 ≈ 148` seconds of extraction wall time. These are scenario figures, not forecasts: one large month-end ERP export dominates the sample, and the test machine is not the target Ubuntu machine. Raw photos, PDF files, backups, headers and review work are excluded from that storage figure. The implemented pipeline uses no model, so measured tokens and model dollars are zero. If a hosted phrasing model were later added, an illustrative assumption of 50 answers per week, 1,500 input tokens each and $0.15 per million input tokens gives about $0.59 per year for input tokens; output tokens and provider fees are additional and unmeasured.

## What breaks this if the plant grows

- A second bill layout: the current reader anchors on `Total due` and a printed period, so a new supplier is a `refused` file until an adapter exists — safe, but not useful.
- Chat in another language or format: `chat.py` refuses an unrecognised line rather than dropping it, so the file is refused whole. A multi-format chat needs a parser per export, not a smarter regex.
- Weekly volume ten times higher: the ERP adapter holds the whole file in memory; at 16 MiB cap it would refuse. Streaming by line is the fix, not a database.
- Months of history: the flat CSV is still fine at thousands of rows; past roughly a hundred thousand observations the read-time totals in a spreadsheet start to hurt and a small SQLite file is the next step. I would not add it before then.
