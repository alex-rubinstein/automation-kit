# scripts/

Checks on the kit itself. Run them from the kit folder after changing a skill, an agent or the template.

| Script | What it checks |
|---|---|
| `check_kit.sh` | Headers of skills and agents, file sizes, a README in every folder, no secret. Add `--full` to also run the template tests, the linter and the guard proofs. |
| `test_check_kit_env.sh` | Quick test of check 5 of `check_kit.sh` in a throwaway folder: an ignored fake `.env` does not fail, a fake `.env` that git does not ignore does, and a fake key is only looked for in what git tracks or would see. Run by `check_kit.sh --full`. |
| `check_guardrail_templates.py` | Builds a throwaway project with a toy automation, runs the guardrail test templates on it, then breaks the toy in five ways and checks each one is caught. Run from `template/`: `uv run python ../scripts/check_guardrail_templates.py <kit path>` |
