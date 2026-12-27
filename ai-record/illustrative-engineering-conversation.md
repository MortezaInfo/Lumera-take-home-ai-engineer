
**Engineer:** I've read the brief. Before we touch code, give me a quick checklist of what the assessors actually asked for. Keep it tied to the brief.

**Assistant:** Sure. Shore needs sourced facts from every file in `data/`, status definitions, and a review of the draft fact-store spec. Shallows needs an offline command, `python ingest.py INPUT_FOLDER OUTPUT.csv`, with tests and a `file` row for each input. Deep needs a one-page system design with a hard case and results from these files. Open Sea needs a week-by-week replay with measured cost. Then there is the hand-over, owner note, and the actual AI chat record.

**Engineer:** That's my reading too. I'll look through the files myself first. I don't want to start with a generic chatbot design and then force the assignment into it.

---

**Engineer:** Here's what I found. The ERP export mixes date and decimal formats and has repeated rows. The price workbook has an April list and a December update; the update says to ignore the old list, which would mess up historical prices. One price cell is blank. The November bill photo is rotated and its meter readings are estimates. The chat has conflicting claims about glass stock and changeovers. What should I double-check by hand before coding?

**Assistant:** I'd check the repeated ERP rows field by field, not just by quantity. For the workbook, note the exact blank cell and the effective dates. For each bill, see whether the charge lines add to the total and whether quantity times rate matches the printed amount. I'd also compare the report's October kWh with the bill and keep the chat disagreements as two statements.

**Engineer:** Done. I've put together a small hand-checked Shore set. We'll use that as an independent check on the parser.

---

**Engineer:** I'm going with a small offline batch tool. One `Fact` shape, one adapter per file kind, and `ingest.py` to walk the folder and write the CSV. OCR only gives us positioned text; it doesn't decide what a number means. No model or database in the extraction path. If an adapter can't read a file safely, it says why. Any problem with that approach for this brief?

**Assistant:** It fits the command and the no-key rule. The trade-off is that a new document layout may get refused, even if a person could read it. That seems better than returning a plausible wrong amount here. One thing to make clear: a successful run can still contain refused files, so whoever uses the CSV has to check the `file` rows.

**Engineer:** Agreed. Let's keep the scope there. Start with `domain.py` and `ingest.py`. No bill or ERP logic in the command file. I want atomic output so a crash doesn't leave half a CSV behind.

**Assistant:** Got it. I'll put the column contract in `Fact`, use `Refused(reason)` for inputs the adapter can't interpret, write to a temporary file, and replace the output only when the run finishes. I'll catch known input errors per file and let programming errors fail loudly.

**Engineer:** Add a test that refuses an output path inside the input folder. And please put the “check the file rows” warning in the README.

---

**Engineer:** Next, the ERP adapter. The rule I want is: match columns by header name, accept litres only, accept ISO dates or explicit day/month/year dates, and reject number formats we can't interpret. If two rows are exactly the same posting, keep one fact but cite both CSV lines. If the same order and batch differ, keep both as conflicting. Don't sneak a monthly total into this parser.

**Assistant:** I'll validate the whole file before returning anything, so one bad line can't produce a partial result. I'll group by order and batch, keep distinct variants, and put both line numbers on an exact duplicate.

**Engineer:** Good. Test the duplicate, the conflict, bad date, bad unit, bad quantity and unknown header. Also write down that treating an exact duplicate as an export artefact is an assumption. We can't prove that from the CSV alone.

**Assistant:** Makes sense. Keeping both line numbers means someone can revisit that assumption later.

---

**Engineer:** Let's do the workbook. Keep April and December prices as separate observations. A December price must not get used for an October question. The blank earlier price stays blank. We also have those Excel float strings like `96.40000000000001`; four decimal places is enough for this list.

**Assistant:** I can read the XLSX as ZIP/XML with the standard library. For the table, I was going to find the header and then use the same cell position in each row.

**Engineer:** That last bit worries me. XLSX rows can be sparse. If a blank cell is omitted, position three in one row might be column E rather than D. Use the cell address, not the list position.

**Assistant:** You're right. I'll map the header to column letters and read each data row by its cell addresses. The blank `D10` will become an `absent` fact with `D10` in the source place, not zero and not a value shifted in from another column.

**Engineer:** Exactly. And validate the effective dates as real dates, not just strings that look like dates.

---

**Engineer:** For the chat, I want one observation per message, with speaker and time. Status is `reported`. Please don't turn Nell's later glass message into “current policy” in the parser. The two messages disagree; keep both.

**Assistant:** I'll parse the messages and system events, check the dates and times, and keep the message text. If a line doesn't match a format I know, the file gets refused with a reason.

**Engineer:** Great. Resolving a policy is a later decision, probably with Nell. This stage just captures evidence.

---

**Engineer:** The bill photos are the risky bit. Let's get OCR words with their positions, then have a separate bill parser look for labels and amounts. The total has to be backed up by the charge lines in the same column. If we can't prove it, refuse the bill.

**Assistant:** My first pass was going to grab the first currency amount near “Total due.” It would be simpler.

**Engineer:** No. That's exactly the kind of shortcut Tomas won't trust. A damaged photo can put the wrong amount near the label. Find the charge candidates and accept a total only when there's a unique arithmetic match. Check quantity × rate on energy lines too.

**Assistant:** Fair. I changed that. There's another problem in the November OCR output: two rows seem to have merged. The day quantity appears on a line that starts with “Night energy.”

**Engineer:** Then we must not call that quantity night usage. If the printed rates let us identify and check both quantities, name the facts by rate. If they don't, refuse them. Also keep the `E` estimated marker all the way through to the bill total.

**Assistant:** Done. That's a useful example of where my first reading would have been confidently wrong.

**Engineer:** Yes. Put it in the AI-use note. It explains why the verification step matters.

---

**Engineer:** The maintenance report includes measurements, work orders and a claim that an earlier cooling job saved about a third. That saving comes from an assistant pilot report we don't have. Can you extract the visible measurements without promoting that claim to a measured result?

**Assistant:** Yes. The measurements get their page and section as the source place. The saving gets `reported_secondary`, with the attribution kept visible. I won't calculate a saving from a report we can't inspect.

**Engineer:** Add a cross-file check for October electricity. The report says 368,659 kWh; the bill's day and night quantities should add to that for the same month. Keep both sources even if they agree.

---

**Engineer:** I ran the tool on `data/`. It produced 221 facts and six `file` rows, all marked `read`. I also ran the tests. Look at the test coverage and tell me what's missing; don't add a test just because a function exists.

**Assistant:** The important behaviors are there: ERP duplicates and conflicts, all-or-nothing refusal, blank and period-specific prices, the rotated bill, estimated readings, bill arithmetic, chat provenance, the report comparison, a broken image, and repeatable output. I see one simple gap: a chat date could look right as text but be impossible on the calendar.

**Engineer:** Add a bad-date chat file test and make sure it becomes one refused `file` row. Check bill dates as well. Then I'll rerun the suite.

**Assistant:** Added. The full suite now reports 22 passing tests on this machine.

**Engineer:** Good. Please don't write “tested on Ubuntu/Python 3.12.” That's the target, but we only ran this on macOS with Python 3.14. Say exactly what we checked.

---

**Engineer:** Now the Open Sea replay. I want one row per calendar week. Chat messages should arrive in their message weeks. Other documents arrive as whole files when we know they became available. Count actual UTF-8 bytes of the retained CSV rows, including provenance. Measure wall time. No estimates dressed up as measurements.

**Assistant:** My first sketch put the entire chat in the week the export was read and counted only the lengths of `value` and `source_place`. That's not really a weekly replay or a storage measurement.

**Engineer:** Right. Fix both. Keep quiet weeks in the log. We can say where document arrival dates are inferred rather than independently recorded.

**Assistant:** The corrected replay spans nine weeks. It has 221 retained facts, 36,608 bytes of CSV fact rows, and 25.68 seconds of extraction wall time here. The model cost is zero because the program doesn't call one.

**Engineer:** For the year figure, show the arithmetic but label it a scenario. Nine weeks, with a large month-end ERP export, aren't enough for a reliable workload forecast.

---

**Engineer:** Last pass. Check the command, output columns, source places, refusal rows, tests, replay numbers, owner note and hand-over against the brief. What still blocks submission?

**Assistant:** The command and CSV contract are present. All six supplied files read, yielding 221 facts plus six summaries. The full suite has 22 passing tests. The hand-over says what the next seat can and cannot safely claim, and the owner note is under 200 words. The main technical limit is OCR coverage for these layouts. We also haven't run on the specified Ubuntu/Python 3.12 environment. The bigger submission blocker is that `ai-record/` still needs the actual complete AI conversations; an example like this one isn't that record.

**Engineer:** That's fair. I'll keep this as an example of the workflow, not as evidence that this exact chat happened. Before submitting, I'll export the real conversations and check the package in the target environment.
