"""Run logs, one JSON object per line.

MINIMAL version: just enough for the safety core. See core/README.md ("To complete").

Rule: logs carry identifiers, not content. If a piece of content must appear,
pass it through redact() first.
"""

from __future__ import annotations

import json
import logging
import re
import sys
from datetime import UTC, datetime

from core.config import Settings

LOGGER_NAME = "automation"
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"\+?\d[\d ().-]{7,}\d")


def redact(text: str) -> str:
    """Mask email addresses and phone numbers."""
    return _PHONE.sub("[phone]", _EMAIL.sub("[email]", text))


class JsonFormatter(logging.Formatter):
    def __init__(self, run_id: str = "") -> None:
        super().__init__()
        self.run_id = run_id

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "ts": datetime.now(UTC).isoformat(timespec="seconds"),
            "run_id": self.run_id,
            "level": record.levelname,
            "event": record.getMessage(),
            **getattr(record, "fields", {}),
        }
        return json.dumps(entry, ensure_ascii=False, default=str)


def setup_logging(settings: Settings, run_id: str) -> logging.Logger:
    """Send events to logs/run-YYYYMMDD.jsonl and to the terminal."""
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    day = datetime.now(UTC).strftime("%Y%m%d")
    handlers = [
        logging.FileHandler(settings.logs_dir / f"run-{day}.jsonl", encoding="utf-8"),
        logging.StreamHandler(sys.stderr),
    ]
    for handler in handlers:
        handler.setFormatter(JsonFormatter(run_id))
        logger.addHandler(handler)
    return logger


def log_event(event: str, level: int = logging.INFO, **fields: object) -> None:
    """Record one event. `event` is a short fixed name; details go in fields."""
    logging.getLogger(LOGGER_NAME).log(level, event, extra={"fields": fields})
