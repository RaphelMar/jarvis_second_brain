"""Standard logging configuration for the project.

The logger uses the log level defined in ``settings.LOG_LEVEL`` and emits a
human-readable timestamp, log level, module name and message.
"""

import logging

from src.config.settings import LOG_LEVEL

# Create a module-level logger
logger = logging.getLogger(__name__)

if not logger.handlers:
    # Configure the logger only once
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        fmt="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(LOG_LEVEL)
    logger.propagate = False

__all__ = ["logger"]
