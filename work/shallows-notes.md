# Shallows notes — what the tests check, and what happens to a file it cannot read

## Scope of this build

One command from `work/shallows-ingest/`: `python ingest.py INPUT_FOLDER OUTPUT.csv`. It is offline, free, and stdlib-only for parsing; OCR uses the system `tesseract` / `pdftoppm` / `magick` binaries listed in `apt.txt`. Python 3.12 on Ubuntu 24.04 is the target; it was written and tested on Python 3.14 on macOS, and the version-sensitive features (`X | Y`, `Path.is_relative_to`) exist in 3.12.

## Design in one paragraph

Each file type has one adapter (`erp.py`, `prices.py`, `chat.py`, `bill.py`, `report.py`) behind a common `Fact` shape in `domain.py`; `ingest.py` is the composition root and the only place that knows which suffix reads which adapter. An adapter either returns facts or raises `Refused(reason)`; a refusal emits exactly one `file` row with the reason and no content rows. `ocr.py` is perception only: rasterise a PDF, choose the rotation with the most recognisable document labels, run `tesseract`, return positioned words grouped into lines. It never decides what a number means. No model, no network, no API key in the pipeline.

## What the tests check

22 tests, all passing (`python -m unittest -v`, 76.57 s on this machine) (`python -m unittest -v`, ~75 s, most of it OCR). They assert behaviour on the real files plus synthetic traps:

| Area | Test | What it proves |
|---|---|---|
| ERP | `test_exact_duplicate_retains_both_places` | rows 6 and 109 become one fact with `CSV lines 6, 109`; total not doubled |
| ERP | `test_conflicting_versions_not_overwritten` | same order+batch, different quantity → two `conflicting` rows, not a last-write-wins winner |
| ERP | `test_malformed_file_never_emits_partial_total` | a bad unit, impossible date or grouping comma refuses the whole file |
| ERP | `test_unrecognized_header`, `test_cannot_overwrite_input` | unknown schema refuses; output may not be written inside the input folder |
| Bill | `test_totals_are_proved_by_their_charge_lines` | 56,238.89 and 54,956.00 accepted only because a unique subset of the same column adds up to them |
| Bill | `test_estimated_reading_is_not_promoted_to_documented` | October `documented`; November `estimated` because meter rows say `E` |
| Bill | `test_period_comes_from_the_bill_not_the_file_date` | period from "Billing period", not the file name or arrival day |
| Bill | `test_quantity_times_rate_matches_printed_amount` | 299,808 × 0.138 = 41,373.50 and 68,851 × 0.088 = 6,058.89 |
| Bill | `test_rotated_photo_is_read` | the sideways November photo is rotated and read |
| Price | `test_float_artefact_is_rounded` | `96.40000000000001` → 96.4000; `99.34999999999999` → 99.3500 |
| Price | `test_december_price_does_not_replace_april_price` | BTL-G33 keeps 248.0000 for Apr–Mar and 270.3200 from December |
| Price | `test_blank_price_is_absent_not_zero` | `Price list 2026!D10` is `absent`, not 0 and not the December price |
| Price | `test_april_agreement_states_its_end_date` | 2026-04-01..2027-03-31 and 2026-12-01..open stay separate |
| Chat | `test_every_message_keeps_speaker_and_time`, `test_invalid_calendar_date_is_refused` | 51 facts, all `reported`, each with speaker and date; impossible dates are refused |
| Chat | `test_contradicting_policy_both_survive` | both glass statements are present |
| Cross-file | `test_report_kwh_equals_bill_day_plus_night` | report's 368,659 kWh equals 299,808 + 68,851 |
| Cross-file | `test_saving_claim_is_secondary_not_a_measurement` | "about one third" stays `reported_secondary` |
| Cross-file | `test_unreadable_file_is_refused_not_guessed` | a non-image `.jpg` becomes one `refused` row with a reason |
| All | `test_real_pack_repeatable` | two runs on `data/` are byte-identical |


## What happens to a file it cannot read

It is not skipped silently and it does not stop the run. `ingest.py` catches `Refused`, `UnicodeError`, `csv.Error`, `OSError`, `KeyError` and `ValueError` per file and writes:

`file,0,facts,,,refused,<name>,<reason>,,`

The run still exits 0 and still writes the other files' facts. That is deliberate: one bad photo must not cost the plant its ERP numbers. Consumers must therefore read the `file` rows, not just the exit code. Unhandled programming errors are *not* caught: they abort the run and leave the previous output in place (writes go to a temp file and are renamed at the end), because a crash in my own code should be loud.

Reasons seen in practice: `no installed adapter for this format`, `tesseract not installed`, `no electricity bill anchors found`, `0 different totals could be proved; refusing to guess`, `unsupported or duplicate ERP header`.

## Measured results on `data/`

| File | Facts | Status breakdown |
|---|---|---|
| ERP_export_packing_Nov2026.csv | 107 | 107 `documented` (5 duplicate pairs collapsed, both line numbers kept) |
| Halvorsen_price_list_2026.xlsx | 28 | 25 `documented`, 1 `absent`, 2 `documented` sheet periods |
| IMG_4471.jpg | 10 | 10 `documented` (incl. charge sum and two arithmetic checks) |
| IMG_4502.jpg | 10 | 7 `documented`, 3 `estimated` (total and both meter quantities) |
| scan_20261130_0912.pdf | 15 | 13 `documented`, 1 `reported`, 1 `reported_secondary` |
| shift-leads-group-chat.txt | 51 | 51 `reported` |
| **Total** | **221** | |

Hand-check of the fields that carry money or quantity: 31 of 31 agree with the papers — every total, every charge line, both meter quantities, both maximum-demand values, both bill numbers and dates, three workbook prices in each of two periods. The remaining fields are text (chat messages, work-order statuses), where the check is that the string equals the source line.

Two limits, stated rather than hidden:

- **OCR is the weakest link.** The bill reader survived real damage (`eee Demand charge`, `ey`, lower-cased `kwh`, a rotated page, two rows merged on one line), but it is anchored on a printed `Total due`-style column and a printed period. A bill with a different layout will be `refused`, not misread. On the November bill OCR merged two rows, putting the day quantity (293,600) on the line that starts "Night energy". The program therefore refuses to label that file day/night and reports both quantities by their printed rate (`energy_at_rate.0.138`, `energy_at_rate.0.088`), each proved by quantity × rate; a test asserts that no `night_energy` fact exists for that bill.
- **Cross-file reasoning is limited to what a test asserts.** The code does not yet reconcile ERP litres against the chat's "3 batches", nor check whether the report's 4.9 °C is the same event as the chat's 4.8 °C. Those belong to Deep water, not this build.

## Assumptions written down

1. A `/` date in the ERP export is day/month/year; the file mixes ISO and slash dates, and both are consistent with November 2026 ISO weeks 45–48.
2. An exact duplicate ERP row inside one delivery is an export artefact, not two postings; kept reversible by recording both line numbers.
3. ISO week numbers label the weekly aggregates, Monday–Sunday. The chat's clock warning does not change posting dates, which are calendar dates.
4. `open` as a period end on the December sheet means "no end date stated", not "forever".
