# Deep water — the whole assistant on one page

```
                 ┌────────────────────────── CODE DECIDES ──────────────────────────┐
 files in  ──▶  │  sniff + adapter  ─▶  extract           ─▶ validate  ─▶  status   │ ──▶ facts.csv
 (folder)        │  (suffix + anchors)   (labels, positions)  (evidence,    (documented│
                 │                                                             / estimated
                 │                                                             / reported
                 │                                                             / absent
                 │                                                             / conflicting
                 │                                                             / needs_review)
                 └──────────────────────────────────┬───────────────────────────────┘
                                                    ▼
                                    ┌────────────── MEMORY (append-only) ─────────────┐
                                    │ observations + source place + period + stated_by │
                                    │ no single answer per key; no overwrite            │
                                    └──────────────┬───────────────────────────────────┘
                                                   ▼
                 ┌──────────────────────── CODE DECIDES ──────────────────────────────┐
                 │  pick rows by key+period ─▶ if one: answer with source             │
                 │  if many: compare periods ─▶ if conflict: show both, say so         │
                 │  if none / absent: "I do not have this yet"                         │
                 └──────────────────────────────────┬───────────────────────────────────┘
                                                    ▼
                                    ┌──── MODEL PHRASES ONLY ────┐
                                    │ turn the chosen rows into   │
                                    │ a sentence, never a number  │
                                    └────────────────────────────┘
```

**Where code decides and where a model decides.** Code decides everything that carries a number: which adapter runs, which amount is the total (proven by column arithmetic), what period a value belongs to, whether a value is `estimated`, whether a check failed, and what the assistant is allowed to answer. A model, if used at all, only rewrites an already-chosen set of rows into readable prose, and must print the source. It may not choose between conflicting rows, may not sum, may not fill an `absent` gap. Today there is no model in the pipeline at all.

**Memory.** A flat, append-only table of observations keyed by `(fact, period_start)`. A new file adds rows; it never updates one. Disagreement is data (`conflicting`), not an error to resolve silently.

**How each stage is tested, with our own results.**

| Stage | What would break a simple version | Test | Result on `data/` |
|---|---|---|---|
| **Ingest / adapter choice** | `IMG_4502.jpg` is stored rotated 90°; a naive reader returns garbage or nothing | rotate, score by document anchors, re-read | rotated photo read correctly; bill number 26-120-0388 |
| **Extraction (ERP)** | 5 order/batch pairs appear twice (rows 6/109, 89/110, 90/111, 96/112, 99/113); naive sum inflates litres | exact-duplicate collapse with both line numbers; conflict → two rows | 112 rows → 107 observations; November 1,521,652 L |
| **Extraction (prices)** | `Price list 2026!D10` is blank; `96.40000000000001` is a float artefact; December sheet says "ignore the earlier list" | blank → `absent`; round to 4 dp; two rows per code with different periods | 28 facts, 25 prices, 1 `absent`, 2 sheet periods |
| **Extraction (chat)** | two people contradict each other; the clock warns "line B screen still shows summer time" | keep speaker + timestamp on every message, never overwrite | 51 facts, all `reported`; both glass statements present |
| **Validation (bill)** | `eee Demand charge … ey $8,372.50` — OCR noise around a real amount; November meter rows marked `E` | total accepted only if a unique subset of its own column sums to it; `E` → `estimated` | October 56,238.89 `documented`; November 54,956.00 `estimated` |
| **Validation (arithmetic)** | a wrong pairing of quantity and rate on a merged line would pass silently | quantity × rate == printed amount, else `needs_review` | 299,808 × 0.138 = 41,373.50; 68,851 × 0.088 = 6,058.89; November 293,600 × 0.138 = 40,516.80 |
| **Cross-file** | the report claims 368,659 kWh "on the bill"; is that the same month? | compare against day + night from the October bill | 299,808 + 68,851 = 368,659 — agrees |
| **Provenance** | the report's "about one third less cooling energy" is cited from the assistant pilot report, not measured | status `reported_secondary` with the cited source named | kept as a claim, not a measurement |
| **Refusal** | a corrupt or unknown file must not poison the run | non-image `.jpg`, unknown header, bad date | one `refused` row each with a reason; other files still read |
| **Determinism** | running twice must not change the store | run `data/` twice, compare bytes | identical output |

**The one hard case, told plainly.** The November bill arrived sideways as a phone photo, with OCR noise, a merged charge row, and an `E` next to both meter reads. A simple version would have printed 54,956.00 as a normal, confirmed fact and 293,600 kWh on the wrong row. This design proves the total from the charge column, and because the merged rows made the day/night labels unreliable it refuses to use them: the two meter quantities are reported by their printed rate, each proved by quantity × rate. The period is marked `estimated` because the bill itself says so. If any proof had failed, the file would have been refused rather than reported.
