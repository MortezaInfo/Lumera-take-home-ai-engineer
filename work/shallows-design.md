# Design decisions

**Decision: an offline batch program with one adapter per file type, an append-only fact table, and provenance on every row.**

## Why this shape

The brief fixes the boundary: a folder in, a CSV out, no API key, no paid model, and a program that must say so when it does not know. That rules out a service and a chatbot as the core, and it makes the interesting problem *refusal*, not conversation. `ingest.py` is the composition root: it walks the folder, chooses an adapter by suffix, and writes one atomically-replaced CSV. Each adapter owns one file type and its own traps: `erp.py` (duplicate and conflicting postings), `prices.py` (overlapping validity periods, blank cell, float artefacts), `chat.py` (speaker, timestamp, disagreement), `bill.py` (label-anchored candidates proved by arithmetic), `report.py` (OCR anchors, secondary claims). `ocr.py` is perception only.

## Patterns chosen, and what was rejected

| Pattern | Where | Why |
|---|---|---|
| **Strategy / Adapter per format** | one module per file type behind a common `Fact` | a new bill layout must not touch the ERP code |
| **Result with explicit refusal** (`Refused(reason)`) | every adapter | an unknown input becomes a `refused` row with a reason, never a guess |
| **Append-only reconciliation** | duplicate/conflict handling in `erp.py`, period keys in `prices.py` | last-write-wins invents history; both glass-cover messages and both price periods survive |
| **Specification by evidence** | "total must equal a unique subset of its own column" | a number is accepted because it is proved, not because it is first |
| **Separation of perception and decision** | `ocr.py` returns positioned words; `bill.py` decides | OCR noise (`eee`, `ey`) must not be able to change which number is the total |

Rejected on purpose: a database (a CSV is enough at 221 facts and the brief wants a file); a vector store (nobody asked a similarity question; the questions are exact key-and-period); a language model in the extraction path (it cannot be audited and is forbidden to cost money); "one row per key" from the draft spec (see `shore-spec-review.md`).

## External references I checked

- [Python 3.12 `csv`](https://docs.python.org/3.12/library/csv.html) — read with `newline=''`, and do not trust dialect sniffing: match named header columns instead.
- [Python 3.12 `decimal`](https://docs.python.org/3.12/library/decimal.html) — construct from validated strings, never from a binary float; explains `96.40000000000001`.
- [W3C PROV-DM](https://www.w3.org/TR/prov-dm/) — the idea that a value, the activity that produced it and the agent who stated it are separate things. This CSV borrows that separation (`source_file`, `source_place`, `stated_by`, `stated_on`); it is not a PROV serialization.

## The one assumption I would confirm with the ERP owner

An exact duplicate order/batch row inside one delivery is an export artefact, not two postings. If the plant has ever genuinely posted the same batch twice, the collapse is wrong and the rule must become `conflicting`. The mitigating design choice is that both line numbers are kept, so the assumption is visible and reversible.
