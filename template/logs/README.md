# logs/

Run logs, one file per day (`run-YYYYMMDD.jsonl`), one JSON object per line:
`ts`, `run_id`, `level`, `event`, plus a few identifiers. Email addresses, phone
numbers and IBANs are masked before a line is written.

Nothing here is saved in git except this note. Delete old files when the retention
period agreed with the client is over.
