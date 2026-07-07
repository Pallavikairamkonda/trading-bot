"""
Centralized logging configuration.

All API requests, responses, and errors are written to a rotating log file
so the history of order activity is preserved without growing unbounded.
Console output is kept quiet (warnings and above) so normal runs aren't noisy;
the CLI layer prints its own clean human-readable summary separately.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

# Default location: <project_root>/logs/trading_bot.log
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_LOG_DIR = os.path.join(_PROJECT_ROOT, "logs")
DEFAULT_LOG_FILE = os.path.join(DEFAULT_LOG_DIR, "trading_bot.log")

_LOGGER_NAME = "trading_bot"


def setup_logging(log_file: str = None, level: int = logging.INFO) -> logging.Logger:
    """
    Configure and return the shared 'trading_bot' logger.

    Safe to call multiple times (e.g. in tests) - handlers are not duplicated.
    """
    log_file = log_file or DEFAULT_LOG_FILE
    os.makedirs(os.path.dirname(os.path.abspath(log_file)), exist_ok=True)

    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(level)

    # Avoid attaching duplicate handlers if setup_logging() is called again
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        log_file, maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.WARNING)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.propagate = False

    return logger
