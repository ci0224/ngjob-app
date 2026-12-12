import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

def setup_logger(
    name: str,
    log_file: str = "logs/app.log",
    console_level: int = logging.INFO,
    file_level: int = logging.DEBUG
) -> logging.Logger:
    """
    Set up logger with both file and console handlers
    
    Args:
        name: Logger name (usually __name__ from calling module)
        log_file: Path to log file
        console_level: Logging level for console output
        file_level: Logging level for file output
    """
    # Check if running in AWS Lambda
    is_lambda = os.environ.get('AWS_LAMBDA_FUNCTION_NAME') is not None
    
    logger = logging.getLogger(name)
    logger.setLevel(min(console_level, file_level))

    # Prevent adding handlers multiple times
    if logger.handlers:
        return logger

    if is_lambda:
        # In Lambda, just use a basic StreamHandler which will send logs to CloudWatch
        handler = logging.StreamHandler()
        handler.setLevel(file_level)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    else:
        # Non-Lambda environment: use file and console handlers
        log_path = Path(log_file)
        if log_path.parent != Path("."):
            log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # File Handler
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=1024 * 1024,  # 1MB
            backupCount=5
        )
        file_handler.setLevel(file_level)
        file_format = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)
        
        # Console Handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(console_level)
        console_format = logging.Formatter('%(levelname)s: %(message)s')
        console_handler.setFormatter(console_format)

        # Add handlers
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger 

def setup_summary_logger() -> logging.Logger:
    """
    Set up a separate logger for search summaries when running locally.
    This logger will write to logs/summary.log with timestamps.
    
    Returns:
        logging.Logger: Configured logger for summaries
    """
    # Check if running in AWS Lambda
    is_lambda = os.environ.get('AWS_LAMBDA_FUNCTION_NAME') is not None
    
    # If running in Lambda, return None as we don't need summary logging
    if is_lambda:
        return None
        
    summary_logger = logging.getLogger('summary_logger')
    summary_logger.setLevel(logging.INFO)
    
    # Prevent adding handlers multiple times
    if summary_logger.handlers:
        return summary_logger
    
    # Create logs directory if it doesn't exist
    os.makedirs('logs', exist_ok=True)
    
    # Setup file handler with timestamp format
    file_handler = RotatingFileHandler(
        'logs/summary.log',
        maxBytes=1024 * 1024,  # 1MB
        backupCount=5
    )
    file_handler.setLevel(logging.INFO)
    formatter = logging.Formatter(
        '%(asctime)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    
    summary_logger.addHandler(file_handler)
    return summary_logger 