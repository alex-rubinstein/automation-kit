# Recipe: connect a new outside system

Example used below: a CRM. Read `integrations/README.md` and `integrations/mailbox.py`
first: every integration looks like that file.

## The six steps

1. **List what you need, and split it in two.** Functions that only read
   (`find_contact`, `list_new_deals`) and functions that act (`create_contact`,
   `update_deal`). Keep the list as short as possible.

2. **Write the interface and the fake first**, in `integrations/crm.py`: a `Crm`
   class describing the functions, and a `FakeCrm` that works from local JSON files
   and records what it was asked (`self.created`, `self.updated`). Give the fake a
   `fail_with` option to simulate an outage.

3. **Test the fake** in `tests/test_crm.py`: normal use, the outage, a broken file.

4. **Use it in the automation through the fake.** Reads go in `run()`. Each acting
   function becomes an action type: add it to `ACTION_TYPES` (approval required unless
   Alex agrees otherwise), build the `Action` in `process_item`, and call the acting
   function only inside `handlers()`. Write the integration fault tests listed in the
   `guardrails-evals` skill.

5. **Write the real class** with the same functions. Rules:
   - read credentials with `require_env(["CRM_API_KEY"])`; add the names (not the
     values) to `.env.example`;
   - use the system's official Python library if it has one, otherwise plain HTTPS
     calls; write a decision note for any new dependency;
   - set a timeout on every call; let errors rise as one clear exception
     (`CrmError`); never catch an error and carry on silently;
   - never log a key or a customer's data.

6. **Try the real class by hand, read-only first.** Call a read function from a small
   script against a test account. Try the acting functions only in the system's test or
   sandbox mode, never on the client's live data. Then run the automation in dry run.

## Before going live

- Ask the client for a dedicated key with the smallest rights that work.
- Check the system's rate limits and terms of use (some forbid automation).
- Write in the handoff document who owns the key and how to revoke it.
- Re-run `/guardrails-evals <name>`.
