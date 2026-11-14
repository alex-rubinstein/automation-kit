"""Run logs, one JSON object per line (logs/run-YYYYMMDD.jsonl and the terminal).

Each line has: ts, run_id, level, event, plus the fields given to log_event().

Rule: logs carry identifiers, not content. Write log_event("email_sorted", id="msg-12"),
never the text of the email. As a second net, every text field is passed through
redact() before it is written, which masks email addresses, phone numbers and IBANs.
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
_IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b")
_PHONE = re.compile(r"\+?\d[\d ().-]{7,}\d")


def redact(text: str) -> str:
    """Mask email addresses, IBANs and phone numbers in a text."""
    text = _EMAIL.sub("[email]", text)
    text = _IBAN.sub("[iban]", text)
    return _PHONE.sub("[phone]", text)


class JsonFormatter(logging.Formatter):
    """Turns one log record into one JSON line, with personal data masked."""

    def __init__(self, run_id: str = "") -> None:
        super().__init__()
        self.run_id = run_id

    def format(self, record: logging.LogRecord) -> str:
        fields = getattr(record, "fields", {})
        safe = {k: redact(v) if isinstance(v, str) else v for k, v in fields.items()}
        entry = {
            "ts": datetime.now(UTC).isoformat(timespec="seconds"),
            "run_id": self.run_id,
            "level": record.levelname,
            "event": redact(record.getMessage()),
            **safe,
        }
        return json.dumps(entry, ensure_ascii=False, default=str)


def setup_logging(settings: Settings, run_id: str) -> logging.Logger:
    """Start logging for one run. Safe to call again: old handlers are replaced."""
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(getattr(logging, settings.log_level, logging.INFO))
    for old in list(logger.handlers):
        logger.removeHandler(old)
        old.close()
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
