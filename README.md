# Lumera Drinks — AI engineer take-home

**Where I stopped:** all four depths are attempted; Shallows is complete and tested, Deep and Open Sea are written against measured results. Nothing here is finished to production quality, and the limits are listed in `work/shallows-notes.md`.

## How to run

```
cd work/shallows-ingest
pip install -r requirements.txt          # nothing to install; documents the contract
# apt.txt lists tesseract-ocr, poppler-utils, imagemagick for the OCR adapters
python ingest.py ../../data ../shallows-output.csv
python -m unittest -v
```

## What is in each folder

| Path | What it is |
|---|---|
| `work/shore-facts.csv` | 71 hand-written facts from all six files: fact, value, unit, period, status, source file and place, who stated it, when |
| `work/shore-statuses.md` | the seven status words and the rule for choosing each |
| `work/shore-spec-review.md` | what I would change in the draft fact-store spec, with a file and a place for each criticism |
| `work/shallows-ingest/` | the program: one adapter per file type, tests, `README.md`, `statuses.md`, `requirements.txt`, `apt.txt` |
| `work/shallows-notes.md` | what the 22 tests check, what happens to a file it cannot read, measured results and limits |
| `work/README.md` | one-line command and work-folder map |
| `work/shallows-output.csv` | output of the program on `data/`: 221 facts plus one `file` row per input |
| `work/shallows-design.md` | why batch, adapters and evidence-first, and what I rejected |
| `work/deep-design.md` | one page: memory, where code decides, where a model would, tests per stage, and the hard case |
| `work/open-memory.md`, `work/open-replay-log.csv` | memory rules and a measured week-by-week replay with a year extrapolation |
| `hand-over/` | the hand-over for the next seat (interaction designer) |
| `owner-note.md` | one page for Dario, plain language, under 200 words |
| `ai-record/` | the AI chats used and how I worked |
| `your-ideas.md` | ideas for the plant and for this pack (not scored) |

## The short version

The assistant should be a careful clerk, not a chatbot. Every number keeps its source place; a bill's total is accepted only when its own charge lines add up to it; a price belongs to a period; an estimated meter read is labelled estimated; a missing value is missing, not last month's number. That is what makes Tomas able to trust it.

## Submission blocker

`ai-record/` does not yet contain the complete chat transcripts required by the brief. The candidate must export and add every AI conversation used for this assessment before submission. The existing summary is not a substitute for those transcripts.
