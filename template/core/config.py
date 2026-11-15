"""Project settings, read once at the start of a run.

Where values come from:
- secrets and switches: environment variables (loaded from the .env file if present)
- mission facts (languages): mission.toml

Safety rule: when a switch is missing or unreadable, the SAFE value wins
(dry run stays on, the model stays fake).
"""

from __future__ import annotations

import math
import os
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

_FALSE = {"0", "false", "no", "off"}
_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")


class ConfigError(Exception):
    """A setting is missing or has a value we cannot understand."""


@dataclass(frozen=True)
class Settings:
    project_root: Path
    dry_run: bool = True  # True = nothing is really sent, paid or deleted
    kill_switch: bool = False  # True = every run refuses to act
    approval_max_age_hours: float = 72.0  # an older approval must be given again
    llm_mode: str = "fake"  # "fake" (free, offline) or "live" (real API, costs money)
    llm_model: str = "claude-haiku-5-5"
    llm_budget_per_run_usd: float = 0.10  # small on purpose: raise it knowingly in .env
    llm_budget_per_month_usd: float = 5.0
    llm_timeout_s: float = 60.0
    llm_max_retries: int = 2
    llm_max_input_chars: int = 200_000
    anthropic_api_key: str | None = field(default=None, repr=False)  # never printed
    log_level: str = "INFO"  # DEBUG, INFO, WARNING or ERROR
    # Lets a TEST use the fake model with dry run off. Never read from .env.
    allow_fake_model_live: bool = False
    client_language: str = ""
    owner_language: str = "fr"

    @property
    def data_dir(self) -> Path:
        return self.project_root / "data"

    @property
    def logs_dir(self) -> Path:
        return self.project_root / "logs"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "state.db"

    @property
    def stop_file(self) -> Path:
        return self.project_root / "STOP"


def _number(env: Mapping[str, str], name: str, default: float) -> float:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        raise ConfigError(f"{name} must be a number, got {raw!r}") from None
    if not math.isfinite(value) or value < 0:  # "nan" or "inf" would switch a cap off
        raise ConfigError(f"{name} must be a finite number, zero or more, got {raw!r}")
    return value


def _approval_age(env: Mapping[str, str], default: float) -> float:
    hours = _number(env, "APPROVAL_MAX_AGE_HOURS", default)
    if not 0 < hours <= 720:  # an approval valid for more than 30 days is no approval
        raise ConfigError("APPROVAL_MAX_AGE_HOURS must be more than 0 and at most 720 (30 days)")
    return hours


def require_env(names: list[str], env: Mapping[str, str] | None = None) -> dict[str, str]:
    """Return the given variables, or stop with ONE message naming every missing one.

    Use it at the start of an integration:  require_env(["GMAIL_USER", "GMAIL_APP_PASSWORD"])
    """
    env = os.environ if env is None else env
    values = {name: env.get(name, "").strip() for name in names}
    missing = sorted(name for name, value in values.items() if not value)
    if missing:
        raise ConfigError(
            f"missing required variable(s): {', '.join(missing)}. Add them to the .env file."
        )
    return values


def load_settings(
    project_root: Path | str | None = None, env: Mapping[str, str] | None = None
) -> Settings:
    """Build the settings. Pass `env` in tests to avoid touching the real environment."""
    root = Path(project_root) if project_root else Path.cwd()
    if env is None:
        load_dotenv(root / ".env", override=False)
        env = os.environ

    def flag(name: str) -> str:
        return env.get(name, "").strip().lower()

    llm_mode = flag("LLM_MODE") or "fake"
    if llm_mode not in ("fake", "live"):
        raise ConfigError(f"LLM_MODE must be 'fake' or 'live', got {llm_mode!r}")

    if llm_mode == "live":
        require_env(["ANTHROPIC_API_KEY"], env)  # a live model cannot work without its key
    log_level = flag("LOG_LEVEL").upper() or "INFO"
    if log_level not in _LOG_LEVELS:
        raise ConfigError(f"LOG_LEVEL must be one of {_LOG_LEVELS}, got {log_level!r}")

    mission: dict = {}
    mission_file = root / "mission.toml"
    if mission_file.exists():
        mission = tomllib.loads(mission_file.read_text(encoding="utf-8")).get("mission", {})

    defaults = Settings(project_root=root)
    return Settings(
        project_root=root,
        # Only an explicit "false" turns dry run off. Anything else keeps it on.
        dry_run=flag("DRY_RUN") not in _FALSE,
        # Any value other than empty or an explicit "false" turns the kill switch on.
        kill_switch=flag("KILL_SWITCH") not in _FALSE | {""},
        approval_max_age_hours=_approval_age(env, defaults.approval_max_age_hours),
        llm_mode=llm_mode,
        llm_model=env.get("LLM_MODEL", "").strip() or defaults.llm_model,
        llm_budget_per_run_usd=_number(
            env, "LLM_BUDGET_PER_RUN_USD", defaults.llm_budget_per_run_usd
        ),
        llm_budget_per_month_usd=_number(
            env, "LLM_BUDGET_PER_MONTH_USD", defaults.llm_budget_per_month_usd
        ),
        llm_timeout_s=_number(env, "LLM_TIMEOUT_S", defaults.llm_timeout_s),
        llm_max_retries=int(_number(env, "LLM_MAX_RETRIES", defaults.llm_max_retries)),
        llm_max_input_chars=int(_number(env, "LLM_MAX_INPUT_CHARS", defaults.llm_max_input_chars)),
        anthropic_api_key=env.get("ANTHROPIC_API_KEY", "").strip() or None,
        log_level=log_level,
        # mission.toml is the normal place; the variable is for trying an example quickly.
        client_language=flag("CLIENT_LANGUAGE") or str(mission.get("client_language", "")),
        owner_language=str(mission.get("owner_language", "fr")),
    )
