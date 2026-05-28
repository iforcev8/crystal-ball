"""
Crystal Ball — 日志工具
"""

import logging
import os
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(__file__), "../../logs")


def _ensure_utf8_stdout():
    if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def setup_logger(name: str = "crystal_ball", level: int = logging.DEBUG) -> logging.Logger:
    os.makedirs(LOG_DIR, exist_ok=True)
    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.propagate = False

    if logger.handlers:
        return logger

    detailed = logging.Formatter(
        "[%(asctime)s] %(levelname)s [%(name)s.%(funcName)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    simple = logging.Formatter("[%(asctime)s] %(levelname)s: %(message)s", datefmt="%H:%M:%S")

    fh = RotatingFileHandler(
        os.path.join(LOG_DIR, datetime.now().strftime("%Y-%m-%d") + ".log"),
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(detailed)

    _ensure_utf8_stdout()
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(simple)

    logger.addHandler(fh)
    logger.addHandler(ch)
    return logger


def get_logger(name: str = "crystal_ball") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        parent = logging.getLogger(name.rsplit(".", 1)[0]) if "." in name else None
        if parent and parent.handlers:
            return logger
        setup_logger(name)
    return logger
