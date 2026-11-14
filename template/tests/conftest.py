"""Shared test helpers. Every test gets its own empty folder and database."""

from __future__ import annotations

from dataclasses import replace

import pytest

from core.config import Settings
from core.store import Store


@pytest.fixture
def settings(tmp_path) -> Settings:
    """Default settings: dry run ON, fake model. The safe starting point."""
    return Settings(project_root=tmp_path)


@pytest.fixture
def live(settings) -> Settings:
    """Settings where actions really execute (dry run OFF)."""
    # Tests use the fake model on purpose, so they opt in explicitly.
    return replace(settings, dry_run=False, allow_fake_model_live=True)


@pytest.fixture
def store(settings) -> Store:
    db = Store(settings.db_path)
    yield db
    db.close()
