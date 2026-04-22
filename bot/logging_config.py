"""
Centralized logging configuration.

All API requests, responses, and errors are written to `logs/trading_bot.log`
(rotated at 1 MB, 3 backups) and also streamed to the console at INFO level.
"""
from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_FILE_FMT = (
    "%(asctime)s | %(levelname)-8s | %(name)s | "
    "%(filename)s:%(lineno)d | %(message)s"
)
_CONSOLE_FMT = "%(asctime)s | %(levelname)-8s | %(message)s"


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """
    Configure the root 'trading_bot' logger exactly once and return it.

    Subsequent calls are no-ops so the same handlers aren't attached twice
    when the function is imported from multiple modules.
    """
    os.makedirs(LOG_DIR, exist_ok=True)
    logger = logging.getLogger("trading_bot")

    if logger.handlers:
        return logger

    logger.setLevel(level)
    logger.propagate = False

    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(_FILE_FMT))

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(logging.Formatter(_CONSOLE_FMT))

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a child of the configured 'trading_bot' logger."""
    setup_logging()
    if name:
        return logging.getLogger(f"trading_bot.{name}")
    return logging.getLogger("trading_bot")
