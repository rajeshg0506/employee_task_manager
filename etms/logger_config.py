"""Logging configuration for the Employee Task Management System."""

import logging
from pathlib import Path

from etms.constants import DEFAULT_LOGS_DIR


def setup_logger(
    name: str = "etms",
    log_dir: str | Path = DEFAULT_LOGS_DIR,
    level: int = logging.INFO,
) -> logging.Logger:
    """Configure and return an application logger writing to a log file."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(level)
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    file_handler = logging.FileHandler(log_path / "app.log", encoding="utf-8")
    file_handler.setLevel(level)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.propagate = False
    return logger
