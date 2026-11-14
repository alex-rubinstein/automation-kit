# Skill feedback

One line per problem met while using the skills, agents and code for real.
Format: `[source] what happened`. Source is skill, agent or code.

1. [code] `.claude/settings.json` denies `Read(./.env.*)`, which also blocks `.env.example`, a file the `critic` agent and the `handoff` skill are told to read.
2. [code] Per the Claude Code docs, `Write(...)` deny rules never match (Edit rules cover Write); kept anyway because the brief asked for them, harmless.
3. [code] `./.env` in a deny rule is relative to the folder Claude starts in, not the project root; started from a subfolder, the rule protects nothing. `/.env` anchors at the root.
4. [skill] build-automation step 1 says "ask for client_language and stop" if empty, but the kit's own `template/mission.toml` ships it empty, so building a reference automation inside the kit always stops there.
5. [skill] build-automation step 1 copies `automations/_template/`, which did not exist in the kit (the skill has a fallback, but DESIGN.md lists the folder as delivered).
6. [skill] build-automation says "ask for client_language and stop" but not what to do when it is empty at build time and must stay empty (template, per-mission setting); Alex had to decide: the automation reads it at run time and refuses to run when empty.
7. [code] `core/__main__.py` `open_context` does not pass the automation's `FAKE_RESPONSES` to `build_context` (only `core/evals.py` does), so a CLI dry run with the fake model fails on any item that needs the model; worked around inside `run()` of the automation, a core fix is proposed.
8. [code] No standard way for an automation to choose between a real and a fake integration (`run(ctx)` receives only ctx); `get_mailbox(settings)` was invented in the spec for classify_emails.
9. [skill] spec template has no section for `handlers`, `run` and helper functions, so the contract for the parts tests need to reach (run, handlers, mailbox) had to be added as 3.6; the template also has no place for fixed texts per language.
10. [skill] spec template says "no TBD", but a filled spec for a 30-case automation is close to the 200-line limit for Markdown files (template itself is 146 lines).
11. [skill] build-automation says "wait for an explicit yes", but a spec of this size needed two review rounds (7 changes) and kept hitting the 200-line Markdown limit; the skill gives no advice to move tables of cases to a separate file.
12. [code] To check: a dry run stores its actions in the same database (status `ready`), so a later live run of the same item may execute the stale dry-run payload (what was stored is what runs). Core guard logic, not changed; see the final report.
13. [skill] build-automation step 3 wants tests that fail before the code, but the kit rule "pytest green before each commit" forbids committing them; tests and code had to go in one commit.
14. [agent] test-writer asked 6 questions (inbox file format, where MailboxError lives, Settings field names, row order); the spec was clarified in 3.6, the rest matched the code. It had to import its helper by full package path because tests/ is not on the path.
15. [code] Template cannot be dry-run as shipped: `client_language` is read only from mission.toml, which is empty, so a build-time dry run needs a copy with the language set.
