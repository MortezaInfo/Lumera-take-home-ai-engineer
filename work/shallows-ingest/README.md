# shallows-ingest

Run from this folder:

```
python ingest.py ../../data ../shallows-output.csv
python -m unittest -v
```

Offline, free, no API key, no model download. Python 3.12+ standard library only for parsing. `apt.txt` lists the three OCR binaries (`tesseract-ocr`, `poppler-utils`, `imagemagick`) used by the two image/PDF adapters.

## Files

| File | Role |
|---|---|
| `domain.py` | `Fact` (one observation with a location) and `Refused`; the output columns live here |
| `ingest.py` | composition root: walks the folder, picks an adapter by suffix, writes one CSV atomically |
| `erp.py` | packing export: header by name, `;`/`,`/tab, litre quantities, duplicate and conflict handling |
| `prices.py` | Halvorsen workbook: reads the xlsx as a zip of XML, no openpyxl; one fact per code per effective period |
| `chat.py` | shift-leads chat: one fact per message with speaker and timestamp |
| `bill.py` | electricity bill photo: label-anchored candidates, proven by column arithmetic |
| `report.py` | scanned maintenance report: OCR-anchored measurements and work orders |
| `ocr.py` | perception only: rasterise, choose rotation, run tesseract, group words into lines |
| `test_ingest.py` | 22 tests |

## Output contract

Columns: `fact, value, unit, period_start, period_end, status, source_file, source_place, stated_by, stated_on`. Dates are `YYYY-MM-DD`; unknown is empty, never guessed. `source_place` is mandatory: page and line, sheet and cell, CSV line pair, or chat line with message time.

Every input file also gets exactly one `file` row: `value` is the number of facts read, `status` is `read` or `refused`, and the refusal reason sits in `source_place`. A refused file contributes no content rows.

## What it refuses rather than guesses

Unknown suffix; header with missing or duplicated ERP column; a non-litre unit; a quantity with a grouping comma; an impossible or unknown date format; a bill without a unique total that its own charge column can prove; a bill without a printed period; a report without recognised anchors; a chat line that matches no known pattern; a symlink or file over 16 MiB; a missing `tesseract`.

See `../shallows-notes.md` for measured results and limits, `statuses.md` for the vocabulary, and `../shallows-design.md` for why this shape.
