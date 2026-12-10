from __future__ import annotations

import logging
import sys

LOGGER_NAME = "starchart"
_LOG_FORMAT = "%(message)s"
_progress_visible = False


class _ConsoleHandler(logging.StreamHandler):
    def emit(self, record: logging.LogRecord) -> None:
        self.stream = sys.stderr
        super().emit(record)


def configure_logging(level: str = "INFO") -> logging.Logger:
    logger = logging.getLogger(LOGGER_NAME)
    numeric_level = getattr(logging, level.upper(), None)
    if not isinstance(numeric_level, int):
        raise ValueError(f"Unsupported log level: {level}")

    logger.setLevel(numeric_level)
    logger.propagate = False

    if not logger.handlers:
        logger.addHandler(_ConsoleHandler())

    formatter = logging.Formatter(_LOG_FORMAT)
    for handler in logger.handlers:
        handler.setLevel(numeric_level)
        handler.setFormatter(formatter)

    return logger


def _get_logger() -> logging.Logger:
    return logging.getLogger(LOGGER_NAME)


def _clear_progress_line() -> None:
    global _progress_visible

    if not _progress_visible:
        return

    sys.stderr.write("\n")
    sys.stderr.flush()
    _progress_visible = False


def console(text: str) -> None:
    _clear_progress_line()
    _get_logger().info(text)


def emit(text: str) -> None:
    sys.stdout.write(f"{text}\n")
    sys.stdout.flush()


def progress(runtime, value: int, maximum: int) -> None:
    global _progress_visible

    if maximum <= 0:
        return

    percent = int(value * 100 / maximum)
    percent = max(0, min(100, percent))
    if runtime is not None and runtime.progress_value == percent:
        return

    sys.stderr.write(f"\r{percent:4}%")
    sys.stderr.flush()
    _progress_visible = True

    if runtime is not None:
        runtime.progress_value = percent
