# Status words

Every status answers one question: *how much does this value deserve to be trusted?* The word is chosen by the kind of evidence, not by how confident I feel.

| Status | Meaning | Rule for using it | Example from our files |
|---|---|---|---|
| `documented` | A primary document states it, and a check passes | A printed field, cell or charge line. Where arithmetic exists, it must reconcile | `elec.bill.total_usd` 56,238.89 (IMG_4471) — equals the sum of its four charge lines and each line's quantity × rate |
| `estimated` | The document itself says the number is provisional | Only when the issuer marks the read as estimated, not because a number looks rounded | November bill 54,956.00; meter rows carry `E` |
| `reported` | A named person stated it; nobody verified it | Chat messages, or a figure quoted in passing | Tomas: "October electricity bill is in. $56,238.89" — agrees with the bill, but the bill is the source |
| `reported_secondary` | A person repeats a figure that came from another document we do not hold | Must name the original document in `source_place` | "about one third less cooling energy" — cited from the assistant pilot report, September 2026, which is not in `data/` |
| `derived` | We computed it from other facts | The input facts must be listed, and the arithmetic must be reproducible | October total 368,659 kWh = 299,808 day + 68,851 night; November 1,521,652 L = sum of 107 distinct ERP records |
| `conflicting` | Two sources, or two records, disagree and neither is authoritative | Both sides stay in the table; nothing is averaged or silently overwritten | Glass cover: "every product keeps two weeks of cover. Glass too." (14 Oct) vs "Glass has no cover target. It never had one." (11 Nov). Also the 5 duplicate ERP order/batch pairs |
| `absent` | A document has a slot for this value and the slot is empty | Distinguish "empty" from "zero". Never fill the gap from another period | `Price list 2026!D10` for END-202-T is blank; the December sheet later gives 25.31, which is a *different period's* price |

Two extra words are used only at file level, never on a value: `read` and `refused`. A file can be `read` and still contain `reported` or `conflicting` rows — successful extraction is not verification.

Rules I applied when two words seemed possible:

1. **The weaker word wins.** A number that appears in a bill *and* in chat is `documented` from the bill and `reported` from the chat. The chat row is not deleted, because it tells us who said it and when.
2. **Arithmetic outranks appearance.** An amount that does not reconcile with the printed charges is not promoted to `documented`, however clean it looks. A failed check emits `needs_review`.
3. **`estimated` travels with the period, not the file.** The November totals are `estimated`; its bill date and period are still `documented`, because those are certain even when the meter read is not.
4. **`absent` is a fact about the document, not a value.** `value` stays empty. Writing 0 would be a lie the assistant would later repeat.
5. **`derived` never replaces its inputs.** The 368,659 kWh row exists next to the day and night rows, not instead of them, so a reader can always re-do the sum.

Not used, deliberately: `verified` (nothing in this data set was checked against the physical meter), `final` (no document in this set declares a final version), `assumed` (an assumption belongs in a hand-over note, not in a fact row).
