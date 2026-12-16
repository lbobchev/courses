from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import TextIO

_RESERVED = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        # TODO(2): return one JSON object on one line: time, level, logger, message, the extra fields, exception.
        return record.getMessage()


def configure_logging(level: str, stream: TextIO | None = None, name: str = "app") -> logging.Logger:
    logger = logging.getLogger(name)
    logger.handlers.clear()
    handler = logging.StreamHandler(stream or sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False
    return logger
