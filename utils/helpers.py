import re
import time
import random
import json
import os
from datetime import datetime
from urllib.parse import urljoin, urlparse, parse_qs
import pandas as pd
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import requests
from bs4 import BeautifulSoup

from .logger import logger


def extract_price(text):
    """
    Extract price from text using regex
    
    Args:
        text (str): Text containing price information
    
    Returns:
        str: Extracted price or original text if no price found
    """
    if not text:
        return None
    
    # Match various price formats: $12.99, £5.20, €49,99, 12.99, etc.
    price_pattern = r'[\$£€]?[0-9]{1,3}(?:[.,][0-9]{2,3})*(?:[.,][0-9]{2})?'
    match = re.search(price_pattern, text)
    
    if match:
        return match.group(0)
    return text


def extract_percentage(text):
    """
    Extract percentage from text using regex
    
    Args:
        text (str): Text containing percentage information
    
    Returns:
        str: Extracted percentage or original text if no percentage found
    """
    if not text:
        return None
    
    # Match percentage patterns: 60%, 50% OFF, etc.
    percentage_pattern = r'(\d+)%'
    match = re.search(percentage_pattern, text)
    
    if match:
        return f"{match.group(1)}%"
    return text


def clean_text(text):
    """
    Clean and normalize text by removing extra whitespace and special characters
    
    Args:
        text (str): Text to clean
    
    Returns:
        str: Cleaned text
    """
    if not text:
        return None
    
    # Remove extra whitespace and normalize
    cleaned = re.sub(r'\s+', ' ', text).strip()
    # Remove non-printable characters
    cleaned = re.sub(r'[^\x20-\x7E]', '', cleaned)
    
    return cleaned


def validate_url(url):
    """
    Validate URL format
    
    Args:
        url (str): URL to validate
    
    Returns:
        bool: True if URL is valid, False otherwise
    """
    if not url:
        return False
    
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except:
        return False


def normalize_url(url, base_url):
    """
    Normalize URL by joining with base URL if relative
    
    Args:
        url (str): URL to normalize
        base_url (str): Base URL for relative URLs
    
    Returns:
        str: Normalized absolute URL
    """
    if not url:
        return None
    
    if url.startswith(('http://', 'https://')):
        return url
    else:
        return urljoin(base_url, url)


def generate_filename(prefix, extension='xlsx'):
    """
    Generate filename with timestamp
    
    Args:
        prefix (str): Filename prefix
        extension (str): File extension
    
    Returns:
        str: Generated filename
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f"{prefix}_{timestamp}.{extension}"


def save_dataframe(df, filename, output_dir='outputs'):
    """
    Save DataFrame to both Excel and CSV formats
    
    Args:
        df (pd.DataFrame): DataFrame to save
        filename (str): Base filename without extension
        output_dir (str): Output directory
    
    Returns:
        tuple: Paths to saved files (excel_path, csv_path)
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Save to Excel
    excel_path = os.path.join(output_dir, f"{filename}.xlsx")
    df.to_excel(excel_path, index=False, engine='openpyxl')
    
    # Save to CSV
    csv_path = os.path.join(output_dir, f"{filename}.csv")
    df.to_csv(csv_path, index=False, encoding='utf-8')
    
    logger.info(f"Data saved to {excel_path} and {csv_path}")
    return excel_path, csv_path


def load_config(config_path='config/websites.json'):
    """
    Load configuration from JSON file
    
    Args:
        config_path (str): Path to configuration file
    
    Returns:
        dict: Configuration data
    """
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        logger.info(f"Configuration loaded from {config_path}")
        return config
    except Exception as e:
        logger.error(f"Error loading configuration: {e}")
        raise


def random_delay(min_delay, max_delay):
    """
    Add random delay between requests
    
    Args:
        min_delay (float): Minimum delay in seconds
        max_delay (float): Maximum delay in seconds
    """
    delay = random.uniform(min_delay, max_delay)
    logger.debug(f"Adding delay of {delay:.2f} seconds")
    time.sleep(delay)


def retry_on_failure(max_retries=3, delay=1, backoff=2):
    """
    Decorator for retrying functions on failure
    
    Args:
        max_retries (int): Maximum number of retries
        delay (float): Initial delay between retries
        backoff (float): Backoff multiplier
    
    Returns:
        function: Decorated function
    """
    def decorator(func):
        @retry(
            stop=stop_after_attempt(max_retries),
            wait=wait_exponential(multiplier=delay, exp_base=backoff),
            retry=retry_if_exception_type((requests.RequestException, ConnectionError))
        )
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        return wrapper
    return decorator


def extract_asin_from_amazon_url(url):
    """
    Extract ASIN from Amazon product URL
    
    Args:
        url (str): Amazon product URL
    
    Returns:
        str: ASIN or None if not found
    """
    if not url:
        return None
    
    try:
        parsed_url = urlparse(url)
        path_parts = parsed_url.path.split('/')
        
        # Look for ASIN in path (usually after /dp/ or /gp/product/)
        for i, part in enumerate(path_parts):
            if part in ['dp', 'gp', 'product'] and i + 1 < len(path_parts):
                asin = path_parts[i + 1]
                if len(asin) == 10 and asin.isalnum():
                    return asin
        
        # Look for ASIN in query parameters
        query_params = parse_qs(parsed_url.query)
        if 'asin' in query_params:
            return query_params['asin'][0]
        
        return None
    except:
        return None


def is_amazon_url(url):
    """
    Check if URL is an Amazon product URL
    
    Args:
        url (str): URL to check
    
    Returns:
        bool: True if Amazon URL, False otherwise
    """
    if not url:
        return False
    
    amazon_domains = [
        'amazon.com',
        'amazon.co.uk',
        'amazon.de',
        'amazon.fr',
        'amazon.it',
        'amazon.es',
        'amazon.ca',
        'amazon.com.mx',
        'amazon.com.au',
        'amazon.co.jp',
        'amazon.cn',
        'amazon.in'
    ]
    
    try:
        domain = urlparse(url).netloc.lower()
        return any(amazon_domain in domain for amazon_domain in amazon_domains)
    except:
        return False


def format_timestamp(timestamp=None, format='%Y-%m-%d %H:%M:%S'):
    """
    Format timestamp
    
    Args:
        timestamp: datetime object or None for current time
        format (str): Format string
    
    Returns:
        str: Formatted timestamp
    """
    if timestamp is None:
        timestamp = datetime.now()
    return timestamp.strftime(format)


def chunk_list(lst, chunk_size):
    """
    Split list into chunks of specified size
    
    Args:
        lst (list): List to split
        chunk_size (int): Size of each chunk
    
    Yields:
        list: Chunks of the original list
    """
    for i in range(0, len(lst), chunk_size):
        yield lst[i:i + chunk_size]