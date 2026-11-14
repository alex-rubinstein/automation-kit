"""<automation_name>: one line saying what it does. Replace this text.

The contract is in automations/README.md. Fill in the four names below.
Nothing here may send, pay, delete or write directly: build an Action and give it
to ctx.gate.execute().
"""

from __future__ import annotations

# Action type -> does it need a human approval? Only a literal False removes it.
ACTION_TYPES: dict[str, bool] = {}


def process_item(item: dict, ctx) -> dict:
    """Decide what to do with ONE input. Calls no integration."""
    raise NotImplementedError("write the rules, then the model call if rules are not enough")


def handlers(settings) -> dict:
    """One function per action type: the real work. Only the gate calls them."""
    return {}


def run(ctx) -> list[dict]:
    """Read the inputs, call process_item for each, return the decisions."""
    raise NotImplementedError("fetch inputs through an integration, then loop")
