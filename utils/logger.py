import logging
import os
from datetime import datetime
import sys


def setup_logger(name, log_level=logging.INFO, log_to_file=True):
    """
    Set up a logger with both file and console handlers
    
    Args:
        name (str): Name of the logger
        log_level: Logging level (default: INFO)
        log_to_file (bool): Whether to log to file (default: True)
    
    Returns:
        logging.Logger: Configured logger instance
    """
    # Create logs directory if it doesn't exist
    os.makedirs('logs', exist_ok=True)
    
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(log_level)
    
    # Clear any existing handlers
    logger.handlers.clear()
    
    # Create formatters
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_formatter = logging.Formatter(
        '%(levelname)s - %(message)s'
    )
    
    # File handler
    if log_to_file:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_file = os.path.join('logs', f'scraper_{timestamp}.log')
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(log_level)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    return logger


def get_scraper_logger(scraper_name):
    """
    Get a logger for a specific scraper
    
    Args:
        scraper_name (str): Name of the scraper
    
    Returns:
        logging.Logger: Configured logger for the scraper
    """
    return setup_logger(f'scraper_{scraper_name}')


# Global logger instance
logger = setup_logger('amazon_deal_scraper')