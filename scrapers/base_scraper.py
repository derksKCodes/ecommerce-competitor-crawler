# scrapers/base_scraper.py (updated)
import time
import random
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from tenacity import retry, stop_after_attempt, wait_exponential

from utils.helpers import (
    extract_price, extract_percentage, clean_text, validate_url,
    normalize_url, random_delay, retry_on_failure, logger
)
from utils.logger import get_scraper_logger


class BaseScraper:
    def __init__(self, config, site_name):
        self.config = config
        self.site_name = site_name
        self.site_config = config[site_name]
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        self.logger = get_scraper_logger(site_name)
        
    @retry_on_failure(max_retries=3, delay=1, backoff=2)
    def fetch_page(self, url):
        """Fetch a page with retry logic"""
        try:
            self.logger.info(f"Fetching page: {url}")
            response = self.session.get(
                url, 
                timeout=self.site_config.get('timeout', 30),
                allow_redirects=True
            )
            response.raise_for_status()
            self.logger.debug(f"Successfully fetched page: {url}")
            return response.text
        except requests.RequestException as e:
            self.logger.error(f"Error fetching {url}: {e}")
            raise
    
    def parse_html(self, html_content):
        """Parse HTML content with BeautifulSoup"""
        try:
            soup = BeautifulSoup(html_content, 'lxml')
            self.logger.debug("HTML parsed successfully")
            return soup
        except Exception as e:
            self.logger.error(f"Error parsing HTML: {e}")
            raise
    
    def delay_request(self):
        """Add delay between requests to avoid being blocked"""
        delay = self.site_config.get('delay', 10)
        random_delay(delay - 2, delay + 2)
    
    def build_search_url(self, search_term):
        """Build search URL based on site configuration"""
        base_url = self.site_config['base_url']
        search_url = self.site_config['search_url']
        
        if self.site_name == 'rebatekey':
            return normalize_url(f"{search_url}{search_term}", base_url)
        elif self.site_name == 'vipon':
            return normalize_url(f"{search_url}{search_term}", base_url)
        elif self.site_name == 'slickdeals':
            return normalize_url(f"{search_url}{search_term}", base_url)
        
        return None
    
    def extract_product_links(self, soup):
        """Extract product links from listing page - to be implemented by child classes"""
        raise NotImplementedError("This method should be implemented by child classes")
    
    def extract_product_data(self, soup, product_url):
        """Extract product data from product page - to be implemented by child classes"""
        raise NotImplementedError("This method should be implemented by child classes")
    
    def scrape_search_term(self, search_term):
        """Scrape all products for a given search term"""
        search_url = self.build_search_url(search_term)
        self.logger.info(f"Scraping search term: {search_term} at {search_url}")
        
        try:
            html_content = self.fetch_page(search_url)
            self.delay_request()
            
            soup = self.parse_html(html_content)
            product_links = self.extract_product_links(soup)
            
            self.logger.info(f"Found {len(product_links)} products for search term: {search_term}")
            
            products_data = []
            for i, link in enumerate(product_links):
                try:
                    self.logger.debug(f"Scraping product {i+1}/{len(product_links)}: {link}")
                    product_data = self.scrape_product_page(link, search_term)
                    if product_data:
                        products_data.append(product_data)
                except Exception as e:
                    self.logger.error(f"Error scraping product {link}: {e}")
                    continue
            
            self.logger.info(f"Successfully scraped {len(products_data)} products for search term: {search_term}")
            return products_data
            
        except Exception as e:
            self.logger.error(f"Error scraping search term {search_term}: {e}")
            return []
    
    def scrape_product_page(self, product_url, search_term):
        """Scrape individual product page"""
        try:
            html_content = self.fetch_page(product_url)
            self.delay_request()
            
            soup = self.parse_html(html_content)
            product_data = self.extract_product_data(soup, product_url)
            
            if product_data:
                product_data['search_term'] = search_term
                product_data['source_site'] = self.site_name
                product_data['scrape_date'] = time.strftime('%Y-%m-%d %H:%M:%S')
            
            return product_data
            
        except Exception as e:
            self.logger.error(f"Error scraping product page {product_url}: {e}")
            return None
    
    def run(self):
        """Run the scraper for all search terms"""
        all_products = []
        search_terms = self.site_config['search_terms']
        
        self.logger.info(f"Starting scraper for {self.site_name} with {len(search_terms)} search terms")
        
        for i, search_term in enumerate(search_terms):
            self.logger.info(f"Processing search term {i+1}/{len(search_terms)}: {search_term}")
            products = self.scrape_search_term(search_term)
            all_products.extend(products)
            
        self.logger.info(f"Completed scraping for {self.site_name}. Total products: {len(all_products)}")
        return all_products