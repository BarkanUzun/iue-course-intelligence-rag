"""
Logging utilities for the IUE RAG system
"""
import sys
from pathlib import Path
from loguru import logger
from config.settings import LOGS_PATH


def setup_logger(
    log_level: str = "INFO",
    file_log_level: str = "DEBUG",
    enqueue: bool = True,
):
    """
    Configure loguru logger with file and console output
    
    Args:
        log_level: Console logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        file_log_level: File logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        enqueue: Whether to queue logs for async writing
    """
    # Create logs directory
    Path(LOGS_PATH).mkdir(parents=True, exist_ok=True)
    
    # Remove default logger
    logger.remove()
    
    # Add console logger (keep it lightweight to avoid terminal freezes)
    logger.add(
        sys.stdout,
        format="{time:HH:mm:ss} | {level} | {message}",
        level=log_level,
        colorize=True,
        enqueue=enqueue,
        backtrace=False,
        diagnose=False
    )
    
    # Add file logger
    logger.add(
        f"{LOGS_PATH}/iue_rag_{{time}}.log",
        rotation="100 MB",
        retention="10 days",
        level=file_log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
        ,enqueue=enqueue
    )
    
    # Add separate error log
    logger.add(
        f"{LOGS_PATH}/errors_{{time}}.log",
        rotation="50 MB",
        retention="30 days",
        level="ERROR",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
        ,enqueue=enqueue
    )
    
    return logger


def get_logger(name: str):
    """
    Get a logger instance with a specific name
    
    Args:
        name: Logger name (usually __name__)
    
    Returns:
        Configured logger instance
    """
    return logger.bind(name=name)
