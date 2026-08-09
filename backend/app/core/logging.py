import sys
from loguru import logger


def setup_logging() -> None:
    """Configure Loguru for structured application logging."""
    logger.remove()  # Remove default logger handler
    
    # Add stdout handler with rich formatting
    logger.add(
        sys.stdout,
        enqueue=True,
        backtrace=True,
        level="INFO",
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
    )
    
    logger.info("Structured logging initialized via Loguru.")
