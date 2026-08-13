"""Structured logging: JSON-lines to a rotating file + console (plan 07 D5.1).

Every record carries a session correlation id; callers add segment/agent/
game_frame/event_type extras as needed. Console goes to stderr so CLI
stdout stays machine-readable.
"""

import json
import logging
import logging.handlers
import sys
from datetime import datetime, timezone
from pathlib import Path

_EXTRA_KEYS = ("session_id", "segment_id", "agent", "game_frame", "event_type", "payload")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for key in _EXTRA_KEYS:
            if hasattr(record, key):
                entry[key] = getattr(record, key)
        if record.exc_info:
            entry["exc"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


def setup_logging(log_dir, session_id, level=logging.INFO, max_bytes=10_000_000, backup_count=5):
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("evn")
    logger.setLevel(level)
    if not logger.handlers:
        file_handler = logging.handlers.RotatingFileHandler(
            log_dir / f"{session_id}.jsonl",
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8",
        )
        file_handler.setFormatter(JsonFormatter())
        console = logging.StreamHandler(sys.stderr)
        console.setFormatter(JsonFormatter())
        logger.addHandler(file_handler)
        logger.addHandler(console)
    return logger


def emit(logger, level, msg, **extra):
    logger.log(level, msg, extra=extra)
