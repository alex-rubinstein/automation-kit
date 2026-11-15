# data/

The local memory of the project: `state.db` (a SQLite file) holds the approval queue,
the list of what was already done, the audit trail and the cost of model calls.

It may contain personal data, so nothing here is saved in git except this note.
Old personal data is erased with `uv run python -m core purge --older-than <days> --confirm`
(without `--confirm` it only counts). Back this folder up on the machine that runs the automations. Deleting `state.db`
erases the memory: actions already done could be proposed again.
