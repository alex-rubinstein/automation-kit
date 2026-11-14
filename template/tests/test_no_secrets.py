"""No secret may sit in the code, the docs or the logs.

This test reads every project file EXCEPT .env files (which is where secrets
belong) and looks for the usual shapes of API keys and private keys.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".venv", ".git", "__pycache__", ".pytest_cache", ".ruff_cache", "node_modules"}
SECRET_SHAPES = [
    re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}"),  # Anthropic
    re.compile(r"sk-[A-Za-z0-9]{32,}"),  # OpenAI-style
    re.compile(r"AKIA[0-9A-Z]{16}"),  # AWS
    re.compile(r"ghp_[A-Za-z0-9]{36}"),  # GitHub
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),  # Slack
    re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]


def project_files():
    for path in ROOT.rglob("*"):
        if not path.is_file() or SKIP_DIRS & set(path.parts):
            continue
        if path.name.startswith(".env") and path.name != ".env.example":
            continue  # never open real .env files
        if path.suffix in {".db", ".lock"} or path.stat().st_size > 1_000_000:
            continue
        yield path


def test_no_secret_in_project_files():
    leaks = []
    for path in project_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        leaks += [f"{path.relative_to(ROOT)}: looks like a secret" for shape in SECRET_SHAPES
                  if shape.search(text)]
    assert leaks == []


def test_env_file_is_ignored_by_git():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()

    assert ".env" in ignored
