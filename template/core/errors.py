"""Errors raised by the model door (core/llm.py). Catch LLMError to catch them all."""

from __future__ import annotations


class LLMError(Exception):
    """The model call failed or was refused. Nothing else happened."""


class BudgetExceeded(LLMError):
    """The next call could go over the spending cap, so it was not made."""


class LLMOutputError(LLMError):
    """The model answered, but not in the expected shape."""
