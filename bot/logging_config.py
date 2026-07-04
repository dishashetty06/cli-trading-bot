"""
bot/logging_config.py

Logging Setup Layer.

Single Responsibility:
    Configure a rotating file logger shared across the application. This
    module owns log formatting, rotation policy, and handler wiring. It
    does not, by itself, prevent callers from logging sensitive data --
    it is the responsibility of every other module (see client.py's
    `_redact` helper) to never pass raw API keys/secrets into log calls.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_FILE_PATH: Path = Path("bot.log")
MAX_BYTES: int = 5 * 1024 * 1024  # 5 MB per log file before rotation
BACKUP_COUNT: int = 3
LOG_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

_configured: bool = False


def _configure_root_logger() -> None:
    """Attach a rotating file handler and a console handler to the root logger.

    This is idempotent: it only wires up handlers once per process, even
    if `get_logger` is called from many modules.
    """
    global _configured
    if _configured:
        return

    formatter = logging.Formatter(LOG_FORMAT)

    file_handler = RotatingFileHandler(
        filename=LOG_FILE_PATH,
        maxBytes=MAX_BYTES,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.WARNING)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a module-scoped logger, configuring handlers on first use.

    Args:
        name: Typically `__name__` of the calling module.

    Returns:
        A configured `logging.Logger` instance that writes to `bot.log`
        (rotating) and to the console for warnings and above.
    """
    _configure_root_logger()
    return logging.getLogger(name)
