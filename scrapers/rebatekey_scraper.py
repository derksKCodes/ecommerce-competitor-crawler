from .base_scraper import BaseScraper
from urllib.parse import urljoin
import re


class RebateKeyScraper(BaseScraper):
    def __init__(self, config):
        super().__init__(config, 'rebatekey')
    
    def extract_product_links(self, soup):
        """Extract product links from RebateKey listing page"""
        product_links = []
        selectors = self.site_config['selectors']
        
        list_container = soup.select_one(selectors['list_container'])
        if not list_container:
            return product_links
        
        product_cards = list_container.select(selectors['product_card'])
        for card in product_cards:
            link_element = card.select_one(selectors['product_link'])
            if link_element and link_element.get('href'):
                product_url = urljoin(self.site_config['base_url'], link_element['href'])
                product_links.append(product_url)
        
        return product_links
    
    def extract_product_data(self, soup, product_url):
        """Extract product data from RebateKey product page"""
        selectors = self.site_config['selectors']
        product_data = {
            'product_url': product_url,
            'amazon_link': None,
            'product_title': None,
            'old_price': None,
            'new_price': None,
            'rebate': None,
            'savings': None,
            'image_url': None
        }
        
        # Extract product title
        title_element = soup.select_one(selectors['product_title'])
        if title_element:
            product_data['product_title'] = title_element.get_text(strip=True)
        
        # Extract old price
        old_price_element = soup.select_one(selectors['old_price'])
        if old_price_element:
            product_data['old_price'] = self._extract_price(old_price_element.get_text(strip=True))
        
        # Extract new price
        new_price_element = soup.select_one(selectors['new_price'])
        if new_price_element:
            product_data['new_price'] = self._extract_price(new_price_element.get_text(strip=True))
        
        # Extract rebate
        rebate_element = soup.select_one(selectors['rebate'])
        if rebate_element:
            rebate_text = rebate_element.get_text(strip=True)
            product_data['rebate'] = self._extract_rebate(rebate_text)
        
        # Extract savings
        savings_element = soup.select_one(selectors['savings'])
        if savings_element:
            savings_text = savings_element.get_text(strip=True)
            product_data['savings'] = self._extract_price(savings_text)
        
        # Extract image URL
        image_element = soup.select_one(selectors['image'])
        if image_element and image_element.get('src'):
            product_data['image_url'] = image_element['src']
        
        # Extract Amazon link
        amazon_link_element = soup.select_one(selectors['amazon_link'])
        if amazon_link_element and amazon_link_element.get('href'):
            product_data['amazon_link'] = amazon_link_element['href']
        
        return product_data
    
    def _extract_price(self, text):
        """Extract price from text"""
        match = re.search(r'[\$£€]?[0-9,.]+', text)
        if match:
            return match.group(0)
        return text
    
    def _extract_rebate(self, text):
        """Extract rebate percentage from text"""
        match = re.search(r'(\d+)%', text)
        if match:
            return f"{match.group(1)}%"
        return text