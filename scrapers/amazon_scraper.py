from .base_scraper import BaseScraper
from urllib.parse import urljoin
import re


class AmazonScraper(BaseScraper):
    def __init__(self, config):
        super().__init__(config, 'amazon')
    
    def scrape_amazon_page(self, amazon_url, product_data):
        """Scrape Amazon product page for seller information"""
        try:
            html_content = self.fetch_page(amazon_url)
            self.delay_request()
            
            soup = self.parse_html(html_content)
            
            # Extract seller information
            seller_name_element = soup.select_one(self.config['amazon']['selectors']['seller_name'])
            if seller_name_element:
                product_data['seller_name'] = seller_name_element.get_text(strip=True)
                product_data['seller_url'] = urljoin('https://www.amazon.com', seller_name_element.get('href', ''))
            
            # Extract reviews
            reviews_element = soup.select_one(self.config['amazon']['selectors']['reviews'])
            if reviews_element:
                product_data['reviews'] = reviews_element.get_text(strip=True)
            
            # Extract ratings
            ratings_element = soup.select_one(self.config['amazon']['selectors']['ratings'])
            if ratings_element:
                product_data['ratings'] = ratings_element.get_text(strip=True)
            
            # If we have a seller URL, try to get business information
            if 'seller_url' in product_data and product_data['seller_url']:
                self._scrape_seller_page(product_data)
            
            return product_data
            
        except Exception as e:
            print(f"Error scraping Amazon page {amazon_url}: {e}")
            return product_data
    
    def _scrape_seller_page(self, product_data):
        """Scrape seller page for business information"""
        try:
            html_content = self.fetch_page(product_data['seller_url'])
            self.delay_request()
            
            soup = self.parse_html(html_content)
            
            # Extract business name
            business_name_element = soup.select_one(self.config['amazon']['selectors']['business_name'])
            if business_name_element:
                product_data['business_name'] = business_name_element.get_text(strip=True)
            
            # Extract business address
            address_elements = soup.select(self.config['amazon']['selectors']['business_address'])
            if address_elements:
                address_parts = [elem.get_text(strip=True) for elem in address_elements]
                product_data['business_address'] = ', '.join(address_parts)
            
        except Exception as e:
            print(f"Error scraping seller page {product_data['seller_url']}: {e}")