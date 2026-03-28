"""
Logging configuration using Loguru.

Loguru is the industry-standard logging library for Python.
It is the equivalent of Log4j/SLF4J in the Java world.

Key benefits over Python's built-in `logging` module:
- Single `from loguru import logger` import — no config classes needed
- Beautiful colored console output out of the box
- Structured log levels: TRACE, DEBUG, INFO, SUCCESS, WARNING, ERROR, CRITICAL
- Easy file rotation and retention
- Automatic exception formatting with tracebacks
"""

import sys
from loguru import logger


def setup_logging():
    """
    Configure Loguru for the application.
    Call this once at application startup (in main.py).
    """
    # Remove the default handler
    logger.remove()

    # Add a CONSOLE handler (colorized, human-readable)
    logger.add(
        sys.stdout,
        colorize=True,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        ),
        level="DEBUG",     # Show DEBUG and above in console
    )

    # Add a FILE handler (structured logs, auto-rotated)
    logger.add(
        "logs/app.log",
        rotation="10 MB",           # Create a new file when it hits 10MB
        retention="7 days",         # Keep logs for 7 days
        level="INFO",               # Only INFO and above in files
        format="{time} | {level} | {name}:{function}:{line} | {message}",
    )

    logger.info("✅ Logging configured successfully")
