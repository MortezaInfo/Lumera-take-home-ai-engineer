Run from `work/shallows-ingest/`: `python ingest.py ../../data ../shallows-output.csv`; run tests with `python -m unittest -v` and replay with `python replay.py ../open-replay-log.csv`.

`shore-*` contains manually reviewed facts, statuses and the draft-spec critique. `shallows-*` contains the offline ingestion program, output and notes. `deep-design.md` describes the proposed assistant. `open-*` contains the memory policy and measured replay.
