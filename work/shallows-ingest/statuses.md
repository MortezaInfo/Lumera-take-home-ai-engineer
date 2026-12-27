# Status vocabulary used in the CSV

`documented` — a primary document states it and any available arithmetic check passes. A charge line whose amount equals quantity × rate, a price cell, a printed period.

`estimated` — the document itself marks the number provisional. On `IMG_4502.jpg` the meter rows carry `E`, so the November total and energy quantities are `estimated` while the bill date and period stay `documented`.

`reported` — a named person said it and nobody verified it. All 51 chat facts, plus the report's quoted October kWh figure.

`reported_secondary` — a person repeats a number that came from another document we do not hold. The "about one third less cooling energy" claim cites the assistant pilot report of September 2026, which is not in `data/`.

`absent` — the document has a slot for the value and it is empty. `price.END-202-T.blank_in_source` is `Price list 2026!D10`; the December sheet prices the same code later, but that is a different period and stays a separate row.

`conflicting` — distinct records claim the same identity with different content. The ERP emits one `conflicting` row per variant when the same order and batch carry different quantities. Nothing is averaged and no variant is dropped.

`derived` — computed from other facts by the reader, never by this program. Kept in `work/shore-facts.csv` only; the ingest output contains observations, not aggregates.

`needs_review` — a check that should have passed did not. Emitted when a printed quantity × rate disagrees with the printed amount.

`read` / `refused` — file-level only, on the `file` row. A `read` file can still contain `reported`, `estimated` or `needs_review` rows: successful extraction is not verification. A `refused` file has `value=0` and its reason in `source_place`.
