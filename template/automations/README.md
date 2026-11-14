# automations/

One folder per automation, always with the same shape:

```
automations/<name>/
├── README.md      what it does, how to run it, its approvals, its cost
├── spec.md        the contract, written before the code (holds "Eval pass threshold: NN %")
├── main.py        ACTION_TYPES, process_item(item, ctx), handlers, run
├── prompts.py     prompt texts and answer schemas (only if a model is used)
├── tests/         pytest: deterministic, fake model, no network
├── evals/         cases.jsonl, injection files, results/
└── fixtures/      sample inputs (synthetic data only)
```

The exact contract of `main.py` is in `core/README.md` ("Contract of an automation").
Names are snake_case and start with a verb: `classify_emails`, `qualify_leads`.
