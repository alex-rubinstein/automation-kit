"""Kill switch: one simple way to stop everything.

It is ON when either:
- a file named STOP exists at the project root, or
- the environment variable KILL_SWITCH is set (see core/config.py).

While it is on, core/actions.py executes nothing and core/llm.py calls no model.
The STOP file is checked every time, so it also stops a run that is in progress.
"""

from __future__ import annotations

from pathlib import Path

from core.config import Settings
from core.store import now


def is_on(settings: Settings) -> bool:
    if settings.kill_switch:
        return True
    try:
        return settings.stop_file.exists()
    except OSError:
        return True  # cannot check: assume we must stop


def stop(settings: Settings, reason: str = "") -> Path:
    """Turn the kill switch on by creating the STOP file."""
    settings.stop_file.write_text(f"Stopped at {now()}\nReason: {reason}\n", encoding="utf-8")
    return settings.stop_file


def resume(settings: Settings) -> bool:
    """Remove the STOP file. Returns True if runs are allowed again.

    A KILL_SWITCH environment variable cannot be undone from here:
    it must be removed where it was set (.env or the scheduler).
    """
    settings.stop_file.unlink(missing_ok=True)
    return not is_on(settings)
