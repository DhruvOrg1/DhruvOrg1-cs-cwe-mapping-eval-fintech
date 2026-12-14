"""Structured logging with redaction of sensitive fields."""
import json
import logging
import re
from typing import Any

SENSITIVE_KEYS = {"password", "pin", "pan", "card_number", "cvv", "ssn", "token", "secret", "authorization"}
_PAN_PATTERN = re.compile(r"\b(\d{6})\d{3,9}(\d{4})\b")


def _redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: ("***" if k.lower() in SENSITIVE_KEYS else _redact(v)) for k, v in value.items()}
    if isinstance(value, str):
        return _PAN_PATTERN.sub(r"\1******\2", value)
    return value


class JsonFormatter(logging.Formatter):
    """Emit one JSON object per line so log shippers can parse records safely."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": _redact(record.getMessage()),
        }
        context = getattr(record, "context", None)
        if context:
            payload["context"] = _redact(context)
        if record.exc_info:
            payload["exc_type"] = record.exc_info[0].__name__ if record.exc_info[0] else None
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
