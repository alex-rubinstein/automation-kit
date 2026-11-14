# Skill feedback

One line per problem met while using the skills, agents and code for real.
Format: `[source] what happened`. Source is skill, agent or code.

1. [code] `.claude/settings.json` denies `Read(./.env.*)`, which also blocks `.env.example`, a file the `critic` agent and the `handoff` skill are told to read.
2. [code] Per the Claude Code docs, `Write(...)` deny rules never match (Edit rules cover Write); kept anyway because the brief asked for them, harmless.
3. [code] `./.env` in a deny rule is relative to the folder Claude starts in, not the project root; started from a subfolder, the rule protects nothing. `/.env` anchors at the root.
4. [skill] build-automation step 1 says "ask for client_language and stop" if empty, but the kit's own `template/mission.toml` ships it empty, so building a reference automation inside the kit always stops there.
5. [skill] build-automation step 1 copies `automations/_template/`, which did not exist in the kit (the skill has a fallback, but DESIGN.md lists the folder as delivered).
